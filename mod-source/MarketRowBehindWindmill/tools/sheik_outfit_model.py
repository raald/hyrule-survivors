"""Fit Sheik and both Zelda costumes to their respective player skeletons."""

import argparse
from functools import lru_cache
import math
from pathlib import Path
import re
import struct

import bfres
from bfres import Xf, euler_matrix, mat_t, mat_vec
from stock_models import read_model

NAME = 'Armor_Adult_SheikOutfit'
SHEIK_MODEL = 'Npc_Hylia_WU_Sheik'
LINK_MODEL = 'Player_Adult'
ADULT_ZELDA = 'Npc_Hylia_WU_Zelda_Adult'
DUEL_NAME = 'Armor_Adult_DuelZelda'
CHILD_NAME = 'Armor_Child_ZeldaOutfit'
ZELDA_MODEL = 'Npc_Hylia_WU_Zelda_Child'
CHILD_MODEL = 'Player_Child'
BYTE_FORMATS = {0x0201: 1, 0x0203: 1, 0x0901: 2, 0x0903: 2, 0x0B01: 4, 0x0B03: 4}


class ShapeVertices:
    def __init__(self, model, shape):
        fres = model.f
        data = fres.data
        vertex = fres.u64(shape.off + 0x10)
        if data[vertex:vertex + 4] != b'FVTX':
            raise ValueError(f'{shape.name}: invalid FVTX header')
        offset, attr_count, buffer_count, _, self.count = struct.unpack_from('<IBBHI', data, vertex + 0x48)
        sizes = fres.u64(vertex + 0x30)
        strides = fres.u64(vertex + 0x38)
        at = fres.sections[1]['pos'] + offset
        buffers = []
        for i in range(buffer_count):
            at = (at + 7) & ~7
            size = fres.u32(sizes + 16 * i)
            stride = fres.u32(strides + 16 * i)
            if size != stride * self.count:
                raise ValueError(f'{shape.name}: unexpected vertex buffer size')
            buffers.append((at, stride))
            at += size
        self.data = data
        self.attrs = {}
        attrs = fres.u64(vertex + 8)
        for i in range(attr_count):
            at = attrs + 16 * i
            name = fres.string(fres.u64(at))
            fmt, _, offset, buffer = struct.unpack_from('<HHHH', data, at + 8)
            start, stride = buffers[buffer]
            if name in ('_p0', '_n0', '_t0', '_i0', '_i1', '_w0', '_w1'):
                if name == '_p0' and fmt == 0x1805:
                    layout = '<3f'
                elif name == '_p0' and fmt == 0x1505:
                    layout = '<3e'
                elif name in ('_n0', '_t0') and fmt == 0x0E02:
                    layout = '<I'
                elif name[1] in 'iw' and fmt in BYTE_FORMATS:
                    layout = f'<{BYTE_FORMATS[fmt]}B'
                elif name[1] == 'i' and fmt in (0x0A03, 0x1503):
                    layout = '<H' if fmt == 0x0A03 else '<4H'
                else:
                    raise ValueError(f'{shape.name}: unsupported format {fmt:04x} for {name}')
                self.attrs[name] = start + offset, stride, struct.Struct(layout)
        self.index_names = [name for name in ('_i0', '_i1') if name in self.attrs]
        self.weight_names = [name for name in ('_w0', '_w1') if name in self.attrs]

    def get(self, name, vertex):
        start, stride, layout = self.attrs[name]
        return layout.unpack_from(self.data, start + vertex * stride)

    def set(self, name, vertex, values):
        start, stride, layout = self.attrs[name]
        layout.pack_into(self.data, start + vertex * stride, *values)

    def indices(self, vertex):
        return tuple(index for name in self.index_names for index in self.get(name, vertex))

    def write_channels(self, names, vertex, values):
        start = 0
        for name in names:
            original = self.get(name, vertex)
            part = values[start:start + len(original)]
            self.set(name, vertex, part + original[len(part):])
            start += len(original)

    def weights(self, vertex, count):
        if count == 1:
            return (255,)
        values = tuple(weight for name in self.weight_names for weight in self.get(name, vertex))
        return values[:count]


def inverse_matrix(matrix):
    def cross(u, v):
        return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])

    a, b, c = matrix
    cofactors = cross(b, c), cross(c, a), cross(a, b)
    det = sum(x * y for x, y in zip(a, cofactors[0]))
    return [[x / det for x in row] for row in mat_t(cofactors)]


def inverse(frame):
    matrix = inverse_matrix(frame.r)
    return Xf(matrix, [-x for x in mat_vec(matrix, frame.t)])


def rest_frames(model):
    unscaled, full = [], []
    for bone in model.bones:
        frame = Xf(euler_matrix(bone.rotate), bone.translate)
        if bone.parent >= 0:
            parents = unscaled if bone.flags & (1 << 23) else full
            frame = parents[bone.parent] * frame
        unscaled.append(frame)
        full.append(Xf([[v * s for v, s in zip(row, bone.scale)] for row in frame.r], frame.t))
    return full


def descend_from(model, index, roots):
    while index >= 0:
        bone = model.bones[index]
        if bone.name in roots:
            return True
        index = bone.parent
    return False


def skin_plan(sheik, link, sheik_frames, link_frames):
    original = {bone.name: index for index, bone in enumerate(sheik.bones)}
    target = {bone.name: index for index, bone in enumerate(link.bones)}
    head = link_frames[target['Head_2']] * inverse(sheik_frames[original['Head']])
    ponytail_root = sheik_frames[original['Ph_Hair_Back_1']].t
    target_bones, bakes = [], []
    for index, bone in enumerate(sheik.bones):
        if descend_from(sheik, index, {'Head'}) or bone.name.startswith('Ph_Mask_'):
            name, bake = 'Head_2', head
            if bone.name in ('Eyeball_L', 'Eyeball_R'):
                name = bone.name
            if bone.name.startswith('Ph_Hair_Back_'):
                number = int(bone.name.rsplit('_', 1)[1])
                angle = math.radians({1: 0, 2: -17, 3: -28}.get(number, -35))
                matrix = euler_matrix((angle, 0, 0))
                translation = [a - b for a, b in zip(ponytail_root, mat_vec(matrix, ponytail_root))]
                bake = head * Xf(matrix, translation)
        else:
            landmark = bone
            if bone.name.startswith('Ph_Belt_'):
                landmark = sheik.bones[original['Waist']]
            while landmark.name not in target:
                landmark = sheik.bones[landmark.parent]
            name = landmark.name
            bake = link_frames[target[name]] * inverse(sheik_frames[original[name]])
        target_bones.append(target[name])
        bakes.append(bake)
    return target_bones, bakes


def zelda_skin_plan(zelda, link, zelda_frames, link_frames):
    source = {bone.name: index for index, bone in enumerate(zelda.bones)}
    target = {bone.name: index for index, bone in enumerate(link.bones)}
    head = link_frames[target['Head_2']] * inverse(zelda_frames[source['Head']])
    waist = link_frames[target['Waist']] * inverse(zelda_frames[source['Waist']])
    adult = zelda.name == ADULT_ZELDA
    if adult:
        # Keep the open hem just clear of the floor. A rigid waist shift
        # alone would put the dress 13 cm below Link's boots.
        y = zelda_frames[source['Waist']].t[1]
        height = (link_frames[target['Waist']].t[1] - .025) / y
        dress = Xf([[1., 0., 0.], [0., height, 0.], [0., 0., 1.]], [0., .025, 0.])
    target_bones, bakes = [], []
    for index, bone in enumerate(zelda.bones):
        skirt = re.fullmatch(r'Ph_Skirt_(\d+)_(.+)', bone.name)
        if adult and skirt:
            # Zelda has seven rings, Link has four and two diagonals
            # per quadrant. Use the outer diagonal nearest the side seam.
            segment = (1, 2, 3, 3, 4, 4, 4)[int(skirt[1]) - 1]
            side = re.sub(r'^(Front|Back)_([LR])$', r'\1_B_\2', skirt[2])
            name, bake = f'Ph_SkirtAdult_{segment}_{side}', dress
        elif adult and bone.name.startswith('Ph_Belt'):
            name, bake = 'Waist', waist
        elif skirt:
            segment = min(int(skirt[1]), 4)
            suffix = '_1' if segment == 3 else ''
            candidate = f'Ph_Skirt_{segment}_{skirt[2]}{suffix}'
            name, bake = (candidate if candidate in target else 'Waist'), waist
        elif descend_from(zelda, index, {'Head'}):
            name = bone.name if bone.name in ('Eyeball_L', 'Eyeball_R') else 'Head_2'
            bake = head
        else:
            landmark = bone
            while landmark.name not in target:
                landmark = zelda.bones[landmark.parent]
            name = landmark.name
            bake = link_frames[target[name]] * inverse(zelda_frames[source[name]])
        target_bones.append(target[name])
        bakes.append(bake)
    return target_bones, bakes


def dress_weights(link, *, child):
    """Share some of the long dress and the legs' motion with the waist."""
    waist = next(i for i, bone in enumerate(link.bones) if bone.name == 'Waist')
    share = {}
    skirt = 'Ph_Skirt_' if child else 'Ph_SkirtAdult_'
    for i, bone in enumerate(link.bones):
        if bone.name.startswith(skirt):
            # The last short tunic ring drives almost the whole hem. Ease
            # into the same restraint on the satin, trim and petticoat.
            ring = int(bone.name.split('_')[2])
            share[i] = (0., .12, .30, .45)[ring - 1]
        elif bone.name.startswith(('Leg_', 'Ankle_', 'Toe_', 'Ph_Ankle_', 'Ph_Calf_', 'Ph_Knee_')):
            # Keep the shoes, buckles and calves together on a high kick.
            share[i] = .46

    @lru_cache(maxsize=4096)
    def adjust(bones, weights):
        if not any(w and share.get(b) for b, w in zip(bones, weights)):
            return bones, weights
        # Several of Zelda's original rings can map to the same matrix.
        # Merge those first. Reserve one slot for the waist even on the
        # four-weight shin mesh, folding any tiny excess into that slot.
        merged = {}
        for bone, weight in zip(bones, weights):
            if weight and bone != waist:
                merged[bone] = merged.get(bone, 0) + weight
        kept = [(b, round(w * (1. - share.get(b, 0.)))) for b, w in merged.items()]
        kept.sort(key=lambda pair: pair[1], reverse=True)
        kept = kept[:len(weights) - 1]
        kept.append((waist, 255 - sum(w for _, w in kept)))
        kept.extend([(waist, 0)] * (len(weights) - len(kept)))
        return tuple(zip(*kept))

    return adjust


def fit_shape(shape, vertices, model, mapped, bakes, original_frames, target_frames, inverses, matrices,
              smooth_slots, adjust):
    @lru_cache(maxsize=4096)
    def transforms(bones, weights):
        if shape.weights == 1:
            bone, = bones
            transform = inverses[mapped[bone]] * bakes[bone] * original_frames[bone]
        else:
            weighted = [(bakes[bone], weight / 255.0) for bone, weight in zip(bones, weights) if weight]
            matrix = [[sum(frame.r[i][j] * w for frame, w in weighted) for j in range(3)] for i in range(3)]
            translation = [sum(frame.t[i] * w for frame, w in weighted) for i in range(3)]
            transform = Xf(matrix, translation)
        return transform, mat_t(inverse_matrix(transform.r))

    positions, influences, weights_by_vertex = [], [], []
    palette = set()
    for i in range(vertices.count):
        indices = vertices.indices(i)
        active = indices[:shape.weights]
        weights = vertices.weights(i, shape.weights)
        if len(active) != shape.weights or sum(weights) != 255:
            raise ValueError(f'{shape.name}: invalid skinning indices or weights')
        bones = tuple(model.m2b[index] for index in active)
        remapped = tuple(mapped[bone] for bone in bones)
        transform, normal = transforms(bones, weights)
        local = transform.point(vertices.get('_p0', i))
        vertices.set('_p0', i, local)
        transform_direction(vertices, '_n0', i, normal)
        if '_t0' in vertices.attrs:
            transform_direction(vertices, '_t0', i, transform.r)
        # Bake the original rest pose first. Only the fitted costume's
        # skin weights change, never the player bones or their animation.
        slots = tuple(matrices[index] for index in active)
        if adjust and shape.weights > 1:
            adjusted = adjust(remapped, weights)
            if adjusted != (remapped, weights):
                remapped, weights = adjusted
                slots = tuple(smooth_slots[bone] for bone in remapped)
                vertices.write_channels(vertices.weight_names, i, weights)
        vertices.write_channels(vertices.index_names, i, slots)
        palette.update(bone for bone, weight in zip(remapped, weights) if weight)
        positions.append(target_frames[remapped[0]].point(local) if shape.weights == 1 else local)
        influences.append(remapped)
        weights_by_vertex.append(weights)
    return positions, sorted(palette), influences, weights_by_vertex


def transform_direction(vertices, name, vertex, matrix):
    raw, = vertices.get(name, vertex)
    shifts = (0, 10, 20)
    fields = [(raw >> shift) & 1023 for shift in shifts]
    direction = [max((value if value < 512 else value - 1024) / 511.0, -1.0) for value in fields]
    rotated = mat_vec(matrix, direction)
    length = max(math.sqrt(sum(v * v for v in rotated)), 1e-12)
    packed = raw & 0xC0000000
    for value, shift in zip(rotated, shifts):
        packed |= (round(max(-1.0, min(1.0, value / length)) * 511) & 1023) << shift
    vertices.set(name, vertex, (packed,))


def bounds(points):
    axes = list(zip(*points))
    return tuple(map(min, axes)), tuple(map(max, axes))


def write_shape_bounds(model, shape, points, palette, influences, weights, inverses):
    fres = model.f
    data = fres.data
    weighted = {bone: [] for bone in palette}
    local_min, local_max = [], []
    for point, bones, amounts in zip(points, influences, weights):
        local = {bone: inverses[bone].point(point) for bone in set(bones)}
        low, high = bounds(local.values())
        local_min.append(low)
        local_max.append(high)
        for bone in {bone for bone, amount in zip(bones, amounts) if amount}:
            weighted[bone].append(local[bone])
    sphere_at = fres.u64(shape.off + 0x40)
    for slot, bone in enumerate(palette):
        local = weighted[bone]
        low, high = bounds(local)
        center = [(a + b) / 2 for a, b in zip(low, high)]
        radius = max(math.dist(point, center) for point in local) + 0.001
        struct.pack_into('<4f', data, sphere_at + 16 * slot, *center, radius)

    mesh_at = fres.u64(shape.off + 0x18)
    box_at = fres.u64(shape.off + 0x38)
    base = fres.sections[1]['pos']
    for slot in range(shape.meshes):
        mesh = mesh_at + 0x38 * slot
        offset, primitive, index_format, count, first = struct.unpack_from('<5I', data, mesh + 0x20)
        submesh_count = struct.unpack_from('<H', data, mesh + 0x34)[0]
        if primitive != 3 or index_format not in (1, 2):
            raise ValueError(f'{shape.name}: unsupported mesh index format')
        item = 'H' if index_format == 1 else 'I'
        item_size = struct.calcsize('<' + item)
        indices = [index + first for index in struct.unpack_from(f'<{count}{item}', data, base + offset)]
        if submesh_count != 1:
            raise ValueError(f'{shape.name}: expected a single complete submesh per stock mesh')
        submeshes = fres.u64(mesh)
        start, size = struct.unpack_from('<2I', data, submeshes)
        if start // item_size != 0 or size != count:
            raise ValueError(f'{shape.name}: expected a single complete submesh per stock mesh')
        lo, _ = bounds(local_min[index] for index in indices)
        _, hi = bounds(local_max[index] for index in indices)
        for _ in range(2):  # mesh and its complete submesh have separate stock bounds
            stock = struct.unpack_from('<6f', data, box_at)
            low = [min(c - e, v - 0.001) for c, e, v in zip(stock[:3], stock[3:], lo)]
            high = [max(c + e, v + 0.001) for c, e, v in zip(stock[:3], stock[3:], hi)]
            center = [(a + b) / 2 for a, b in zip(low, high)]
            extent = [(b - a) / 2 for a, b in zip(low, high)]
            struct.pack_into('<6f', data, box_at, *center, *extent)
            box_at += 24


def write_skeleton(model, link, mapped, inverses):
    fres = model.f
    data = fres.data
    matrix_targets = [mapped[bone] for bone in model.m2b]
    smooth = sorted(set(matrix_targets[:model.smooth_count]))
    rigid = sorted(set(matrix_targets[model.smooth_count:]))
    matrix_slots = {index: i for i, index in enumerate(smooth)}
    rigid_slots = {index: i + len(smooth) for i, index in enumerate(rigid)}
    if len(smooth) + len(rigid) > 256:
        raise ValueError('the resulting costume needs more than 256 skinning matrix slots')
    remap = [matrix_slots[x] for x in matrix_targets[:model.smooth_count]] + [
        rigid_slots[x] for x in matrix_targets[model.smooth_count:]]
    names = [bone.name for bone in link.bones]
    pointers = [model.name_ptr[name] if name in model.name_ptr else fres.add_string(name) for name in names]
    bones = [bone.copy(smooth=matrix_slots.get(i, -1), rigid=rigid_slots.get(i, -1)) for i, bone in enumerate(link.bones)]
    arr = fres.alloc(b''.join(bone.pack(i, pointers[i]) for i, bone in enumerate(bones)))
    fres.add_reloc(arr, len(bones), 3, 8)
    root_key = fres.u64(model.dict_off + 0x10)
    nodes = bfres.resdic_build([name.encode() for name in names])
    dictionary = struct.pack('<Ii', 0, len(bones)) + b''.join(
        struct.pack('<iHHQ', *node, pointer) for node, pointer in zip(nodes, [root_key, *pointers]))
    dictionary_at = fres.alloc(dictionary)
    fres.add_reloc(dictionary_at + 16, len(bones) + 1, 1, 1)
    m2b = fres.alloc(struct.pack(f'<{len(smooth) + len(rigid)}H', *smooth, *rigid))
    bind_matrices = bytearray()
    for bone in smooth:
        frame = inverses[bone]
        for row, translation in zip(frame.r, frame.t):
            bind_matrices.extend(struct.pack('<4f', *row, translation))
    inverse_at = fres.alloc(bind_matrices, align=16)
    struct.pack_into('<4Q', data, model.skl + 8, dictionary_at, arr, m2b, inverse_at)
    struct.pack_into('<3H', data, model.skl + 0x38, len(bones), len(smooth), len(rigid))
    return remap, matrix_slots


def model_from(raw, expected):
    model = bfres.Fres(raw).model()
    if model.name != expected or not model.shapes:
        raise ValueError(f'Expected the stock {expected} mesh')
    return model


# Linear RGB for the suit's cloth scattering. Normal uses the unmodified model.
# Keys from Shader/ExternalBinaryString.bfres.zs for this game build.
CLOTH_COLOR = 0x68E131E72BCD91AD  # ns_param_color0
CLOTH_BLEND = 0xE647277D46E8C1D8  # ns_param_color1
CLOTH_MIX = 0x5562B90784066738  # ns_param_scalar0
SCATTER_DISTANCE = 0xC32C09050B3BC32A  # ns_soft_diffuse_scatter_distance
SCATTER_COEFF = 0xCDEF843527E773D5  # ns_soft_diffuse_scatter_coeff


def tint_cloth(raw, original, name, colors, sheik, *, trim=None):
    """Apply Sheik's fabric expression to fitted garments, preserving their samplers."""
    model = model_from(raw, original)
    f = model.f

    def shader(mesh, material):
        table = mesh.f.u64(mesh.off + 0x38)
        return mesh.f.u64(table + mesh.material_names.index(material) * bfres.MATERIAL_SIZE + 0x10)

    # Sheik can reuse the complete native fabric table in this file. Zelda
    # has a different option dictionary and needs both directions remapped.
    if original == NAME:
        sheik = model
    source = sheik.f
    donor = shader(sheik, 'Mt_Fabric')
    flags, total = struct.unpack_from('<HH', source.data, donor + 0x46)
    table = source.u64(source.u64(donor) + 0x40)
    slots = struct.unpack_from(f'<{total}H', source.data, source.u64(donor + 0x38))
    keys = [source.u64(table + 32 + 16 * slot) for slot in slots]
    choices = list(struct.unpack_from(f'<{total - flags}Q', source.data, source.u64(donor + 0x30)))
    roughness = 0x5B8EDF6ADDD11E41  # ns_roughness_select
    rough = keys.index(roughness) - flags
    target = shader(model, 'Mt_Body' if source is f else 'Mt_Cloth')
    table = f.u64(f.u64(target) + 0x40)
    count, = struct.unpack_from('<I', f.data, table + 4)
    indices = {f.u64(table + 32 + i * 16): i for i in range(count)}
    if source is f:
        if f.u64(f.u64(donor) + 0x40) != table:
            raise ValueError('Sheik suit and fabric shader reflections differ')
        mapped = f.u64(donor + 0x38)
        # Use the suit's roughness string and the fabric's other strings.
        nflags, nopts = struct.unpack_from('<HH', f.data, target + 0x46)
        body = struct.unpack_from(f'<{nopts}H', f.data, f.u64(target + 0x38))
        index = body.index(indices[roughness]) - nflags
        choices[rough] = f.u64(f.u64(target + 0x30) + 8 * index)
    else:
        active = [indices[key] for key in keys]
        # BFRES stores an inverse map immediately after the active slots.
        # Every unused dictionary entry must resolve to -1.
        reverse = [-1] * count
        for index, slot in enumerate(active):
            reverse[slot] = index
        mapped = f.alloc(struct.pack(f'<{total}H{count}h', *active, *reverse))
        choices = [f.add_string('2' if i == rough else source.string(ptr)) for i, ptr in enumerate(choices)]
    values = f.alloc(struct.pack(f'<{len(choices)}Q', *choices))
    f.add_reloc(values, 1, len(choices), 0)
    bits = source.u64(source.u64(donor + 0x28))
    # Keep the petticoat's cutout. The other garments use opaque fabric.
    opaque = bits & ~(1 << keys.index(0xB8BA8FCF6F964ED9)) & ~(1 << keys.index(0xF0442D453BF6F60A))

    def parameter(material, key, *components):
        fmt = f'<{len(components)}f'
        offset = model.shader_param_offset(material, key, fmt)
        if offset is None:
            raise ValueError(f'Missing {original} {material} parameter {key:#x}')
        struct.pack_into(fmt, f.data, offset, *components)

    # The fabric expression blends the texture with color1 using its alpha.
    # Leaving that input white dilutes the hue from the color0 scatter path.
    strength = .95
    option_bits = {}
    for material, tint in colors.items():
        target = shader(model, material)
        if f.u64(f.u64(target) + 0x40) != table:
            raise ValueError(f'Unexpected shader reflection for {material}')
        toggles = opaque
        if material == 'Mt_Metal':
            # The four-weight shoulder caps use the alpha-enabled variant.
            toggles |= 1 << keys.index(0xB8BA8FCF6F964ED9)
        elif material == 'Mt_Petticoat':
            toggles = bits
        if toggles not in option_bits:
            option_bits[toggles] = f.alloc(struct.pack('<Q', toggles))
        struct.pack_into('<3Q', f.data, target + 0x28, option_bits[toggles], values, mapped)
        struct.pack_into('<HH', f.data, target + 0x46, flags, total)
        parameter(material, CLOTH_COLOR, *tint)
        parameter(material, CLOTH_BLEND, *tint, strength)
        parameter(material, CLOTH_MIX, strength)
        parameter(material, SCATTER_DISTANCE, .55)
        parameter(material, SCATTER_COEFF, 2.)

    if trim is not None:
        # Keep the original trim expressions, blend alpha and mix factor.
        for material in ('Mt_Fabric', 'Mt_Fabric_Fur'):
            parameter(material, CLOTH_COLOR, *trim)
            parameter(material, CLOTH_BLEND, *trim)
            parameter(material, SCATTER_DISTANCE, .55)
            parameter(material, SCATTER_COEFF, 2.)

    rename_costume(f, name)
    return f.build()


def rename_costume(fres, name):
    fres.rename_model(name)
    internal_path = fres.add_string(f'{name}.{name}')
    struct.pack_into('<Q', fres.data, 0x20, internal_path)
    struct.pack_into('<I', fres.data, 0x10, internal_path + 2)


def build(sheik, link, *, name=NAME, plan=skin_plan):
    source_frames, target_frames = rest_frames(sheik), rest_frames(link)
    inverses = [inverse(frame) for frame in target_frames]
    mapped, bakes = plan(sheik, link, source_frames, target_frames)
    matrices, smooth_slots = write_skeleton(sheik, link, mapped, inverses)
    adjust = None
    if sheik.name in (ADULT_ZELDA, ZELDA_MODEL):
        adjust = dress_weights(link, child=sheik.name == ZELDA_MODEL)
    shape_bounds = []
    for shape in sheik.shapes:
        vertices = ShapeVertices(sheik, shape)
        world, palette, influences, weights = fit_shape(shape, vertices, sheik, mapped, bakes, source_frames,
                                                        target_frames, inverses, matrices, smooth_slots, adjust)
        if len(palette) > shape.skin_count:
            raise ValueError(f'{shape.name}: remapped palette does not fit its stock storage')
        write_shape_bounds(sheik, shape, world, palette, influences, weights, inverses)
        data = sheik.f.data
        struct.pack_into('<H', data, shape.off + 0x54, mapped[shape.bone])
        struct.pack_into('<H', data, shape.off + 0x58, len(palette))
        struct.pack_into(f'<{len(palette)}H', data, shape.skin_ptr, *palette)
        shape_bounds.extend(bounds(world))
    fres = sheik.f
    rename_costume(fres, name)
    return fres.build(), *bounds(shape_bounds)


def validate(raw, sheik, link, *, name=NAME):
    output = bfres.Fres(raw).model()
    if (output.name != name or output.f.string(output.f.u64(0x20)) != f'{name}.{name}'
            or output.material_names != sheik.material_names):
        raise ValueError('model or stock material names did not round-trip')
    if [shape.name for shape in output.shapes] != [shape.name for shape in sheik.shapes]:
        raise ValueError('stock meshes did not round-trip')
    for bone, stock in zip(output.bones, link.bones, strict=True):
        if (bone.name, bone.parent, bone.flags, bone.scale, bone.rotate, bone.translate) != (
                stock.name, stock.parent, stock.flags, stock.scale, stock.rotate, stock.translate):
            raise ValueError(f'{bone.name}: output hierarchy or bind frame differs from the stock player')
    frames = rest_frames(link)
    for slot, bone in enumerate(output.m2b[:output.smooth_count]):
        matrix = output.inverse_bind_raw(slot)
        bind = Xf([matrix[i:i + 3] for i in (0, 4, 8)], matrix[3::4])
        rest = frames[bone] * bind
        if (any(abs(a - b) > 1e-6 for row, ref in zip(rest.r, bfres.IDENTITY) for a, b in zip(row, ref))
                or any(abs(a) > 1e-6 for a in rest.t)):
            raise ValueError(f'{output.bones[bone].name}: inverse bind does not cancel the Link rest frame')
    for shape in output.shapes:
        vertices = ShapeVertices(output, shape)
        active = {index for i in range(vertices.count)
                  for index, weight in zip(vertices.indices(i), vertices.weights(i, shape.weights)) if weight}
        allowed = (range(output.smooth_count, len(output.m2b)) if shape.weights == 1
                   else range(output.smooth_count))
        if not active.issubset(allowed) or {output.m2b[index] for index in active} != set(shape.skin_bones):
            raise ValueError(f'{shape.name}: remapped vertex skinning differs from the declared bone palette')


def build_duel_outfit(raw_model):
    outfit = model_from(read_model(raw_model, f'{ADULT_ZELDA}.{ADULT_ZELDA}.bfres'), ADULT_ZELDA)
    link = model_from(read_model(raw_model, f'{LINK_MODEL}.{LINK_MODEL}.bfres'), LINK_MODEL)
    raw, low, high = build(outfit, link, name=DUEL_NAME, plan=zelda_skin_plan)
    validate(raw, outfit, link, name=DUEL_NAME)
    return raw, low, high


def build_outfit(raw_model, *, child=False):
    costume = ZELDA_MODEL if child else SHEIK_MODEL
    player = CHILD_MODEL if child else LINK_MODEL
    name = CHILD_NAME if child else NAME
    outfit = model_from(read_model(raw_model, f'{costume}.{costume}.bfres'), costume)
    link = model_from(read_model(raw_model, f'{player}.{player}.bfres'), player)
    raw, low, high = build(outfit, link, name=name, plan=zelda_skin_plan if child else skin_plan)
    validate(raw, outfit, link, name=name)
    return raw, low, high


def main():
    import build_row as api

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, default=api.REPO / 'lookup-src/romfs')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--child-zelda', action='store_true')
    args = parser.parse_args()
    output = args.out
    if output.resolve().is_relative_to(args.romfs.resolve()):
        parser.error('Choose an output path separate from the stock ROMFS.')
    dictionaries = api.zsmod.dicts_by_id(args.romfs / 'Pack/ZsDic.pack.zs')

    def raw_model(path):
        return api.zsmod.unzs((args.romfs / path).read_bytes(), dictionaries)[0]

    raw, low, high = build_outfit(raw_model, child=args.child_zelda)
    output.write_bytes(api.zsmod.zs(raw, 0, dictionaries))
    print(f'Wrote the fitted model to {output} with bounds {low} to {high}.')


if __name__ == '__main__':
    main()
