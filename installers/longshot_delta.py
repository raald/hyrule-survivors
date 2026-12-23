"""Leave unchanged fields in the player's RomFS, including short interleaved model fields.

Longshot's v1 writer looks for 16-byte blocks. Keep its copies and look *inside*
the intervening literals at the original offsets and the two adjacent alignments.
The stock Longshot reader verifies the final result before packaging.
See Longshot docs/modding/lspatch.md for the two streams and their bounds.
"""

import hashlib
import io
import re
import struct

import zstandard as zstd


HEADER = struct.Struct('<8sIQQ32s32sQ')
MAX_FILE = 256 << 20


def read_int(stream):
    value = 0
    for shift in range(0, 64, 7):
        byte = stream.read(1)
        if not byte or (shift == 63 and byte[0] > 1):
            raise ValueError('Invalid Longshot patch integer.')
        value |= (byte[0] & 127) << shift
        if byte[0] < 128:
            return value


def write_int(out, value):
    while value >= 128:
        out.append(128 | (value & 127))
        value >>= 7
    out.append(value)


def instructions(body, size):
    with zstd.ZstdDecompressor(max_window_size=8 << 20).stream_reader(body) as stream:
        length = read_int(stream)
        if length > size + 64:
            raise ValueError('Oversized Longshot operation stream.')
        ops = stream.read(length)
        literals = stream.read(size + 1)
    if len(ops) != length or len(literals) > size:
        raise ValueError('Invalid Longshot patch streams.')
    return ops, literals


def matches(base, data, offset, pattern):
    """Ranges equal to the original at this alignment, including unaligned fields."""
    start = max(0, -offset)
    end = min(len(data), len(base) - offset)
    if start >= end:
        return []
    # XOR in bulk so the loop runs per unchanged span, not per vertex byte.
    diff = int.from_bytes(data[start:end], 'little') ^ int.from_bytes(base[offset+start:offset+end], 'little')
    return [(start + m.start(), start + m.end()) for m in pattern.finditer(diff.to_bytes(end - start, 'little'))]


def refine(base, size, ops, literals, minimum, members=()):
    """Split literal spans into additions and copies. Rebase relative copy steps."""
    source = io.BytesIO(ops)
    new_ops, added = bytearray(), bytearray()
    pattern = re.compile(b'\x00{%d,}' % minimum)
    shifted = re.compile(b'\x00{%d,}' % max(minimum, 4))
    result_pos = literal_pos = old_end = new_end = 0
    member = 0

    def emit(chunk, pos, count):
        nonlocal new_end
        if not chunk and not count:
            return
        write_int(new_ops, len(chunk))
        write_int(new_ops, count)
        if count:
            step = pos - new_end
            write_int(new_ops, (step << 1) ^ (step >> 63))
            new_end = pos + count
        added.extend(chunk)

    while source.tell() < len(ops):
        add, copy = read_int(source), read_int(source)
        pos = old_end
        if copy:
            step = read_int(source)
            pos += (step >> 1) ^ -(step & 1)
        if (not add and not copy or pos < 0 or pos + copy > len(base)
                or literal_pos + add > len(literals) or result_pos + add + copy > size):
            raise ValueError('Invalid Longshot copy or addition.')
        data = literals[literal_pos:literal_pos+add]
        cursor = 0
        if add >= minimum:
            best = matches(base, data, result_pos, pattern)
            offset = result_pos
            if add >= 4:
                # Inserted/removed records can shift a whole table.
                other = []
                if old_end and old_end != result_pos:
                    other.append(old_end)
                if copy and pos - add not in (result_pos, old_end):
                    other.append(pos - add)
                # A changed earlier member shifts the start of subsequent
                # scripts even where there is no adjacent copy to anchor them.
                while member < len(members) and members[member][1] <= result_pos:
                    member += 1
                if member < len(members):
                    start, end, delta = members[member]
                    if start <= result_pos and result_pos + add <= end and result_pos + delta not in other:
                        other.append(result_pos + delta)
                if other:
                    score = sum(b - a for a, b in best)
                    for candidate in other:
                        spans = matches(base, data, candidate, shifted)
                        total = sum(b - a for a, b in spans)
                        if total > score:
                            best, offset, score = spans, candidate, total
            for start, end in best:
                emit(data[cursor:start], offset + start, end - start)
                cursor = end
        emit(data[cursor:], pos, copy)
        old_end = pos + copy
        result_pos += add + copy
        literal_pos += add
    if literal_pos != len(literals) or result_pos != size:
        raise ValueError('Inconsistent Longshot result length.')
    return new_ops, added


def refine_patch(path, base, members=()):
    """Return original and final literal counts. Operate only on a temporary builder output."""
    with path.open('rb') as stream:
        raw = stream.read(HEADER.size)
        if len(raw) != HEADER.size:
            raise ValueError(f'Truncated Longshot patch: {path}')
        magic, version, original, size, before, after, body = HEADER.unpack(raw)
        if (magic != b'LSPATCH\0' or version != 1 or max(original, size) > MAX_FILE
                or body != path.stat().st_size - HEADER.size):
            raise ValueError(f'Expected a Longshot v1 patch for {path}.')
        if len(base) != original or hashlib.sha256(base).digest() != before:
            raise ValueError(f'Longshot patch source mismatch for {path}.')
        ops, literals = instructions(stream, size)
    # Large outfit deltas benefit from a deeper match search. Cap the
    # window at the v1 reader limit even for a very large input model.
    outfit = path.name.startswith(('Npc_Hylia_WU_Sheik.', 'Npc_Hylia_WU_Zelda_Adult.',
                                   'Npc_Hylia_WU_Zelda_Child.')) or (
        '_Npc_Hylia_WU_' in path.name and path.name.endswith('_Alb.bntx.zs.lspatch'))
    # A heavily interleaved result can hit v1's operation limit. Retry with
    # longer spans, falling back to the original patch without losing any copies.
    for minimum in (1, 2, 4, 8):
        new_ops, added = refine(base, size, ops, literals, minimum, members)
        if len(added) >= len(literals):
            if not outfit:
                break
            new_ops, added = ops, literals
        if len(new_ops) > size + 64:
            continue
        payload = bytearray()
        write_int(payload, len(new_ops))
        payload.extend(new_ops)
        payload.extend(added)
        frame = zstd.ZstdCompressor(level=5).compress(payload)
        if outfit:
            params = zstd.ZstdCompressionParameters.from_level(19, window_log=23)
            dense = zstd.ZstdCompressor(compression_params=params).compress(payload)
            frame = min(frame, dense, key=len)
            if len(added) == len(literals) and len(frame) >= body:
                break
        path.write_bytes(HEADER.pack(magic, version, original, size, before, after, len(frame)) + frame)
        return len(literals), len(added)
    return len(literals), len(literals)
