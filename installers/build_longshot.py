"""Build a single native .lsmod package locally."""

import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from zipfile import ZipFile

import zstandard as zstd

from setup_common import DIST, GALLERY, MOD_SOURCE, SOURCE, stage_ainb, stage_source
from templates import install
from longshot_delta import HEADER, instructions, refine_patch
from longshot_sources import DECLARATION_LIMIT, Sources

sys.path.insert(0, str(MOD_SOURCE / 'LakeHyliaHousing' / 'tools'))
from vendor import zsmod


RELEASE_OWNER = 'hyraald'
RELEASE_LICENSE = 'GPL-3.0-only'
RELEASE_SOURCE = 'https://github.com/raald/hyrule-survivors'
LICENSE_FILE = MOD_SOURCE.parent / 'LICENSE'


def manifest(owner=None, version=None, license_id=None, source_code=None):
    info = tomllib.loads((SOURCE / 'mod-info/mod.toml').read_text(encoding='utf-8'))
    if version is not None and owner is None and license_id is None:
        owner, license_id = RELEASE_OWNER, RELEASE_LICENSE
    if any(value is not None for value in (owner, version, license_id, source_code)):
        if not (owner and version and license_id and license_id.strip()):
            raise ValueError('Supply --version for a release. '
                             'To override the defaults, pass --owner and --license together.')
        if (owner in ('local', 'longshot', 'system') or len(owner) > 64
                or not re.fullmatch(r'[a-z0-9]+(?:[._-][a-z0-9]+)*', owner)):
            raise ValueError('Use your lowercase MagicBean account or organization name for --owner.')
        if not re.fullmatch(r'(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}', version) or any(
                int(part) > 65535 for part in version.split('.')):
            raise ValueError('--version must have three numbers from 0 to 65535, such as 1.2.0.')
        info.update(id=f'{owner}/hyrulesurvivors', version=version, license=license_id)
        if owner == RELEASE_OWNER:
            info['author'] = RELEASE_OWNER
            info['sourceCode'] = RELEASE_SOURCE
        if source_code:
            if not re.fullmatch(r'https://[^/\s]+(?:/\S*)?', source_code):
                raise ValueError('--source-code must be a public HTTPS URL.')
            info['sourceCode'] = source_code
    info.update(api='0.1', runtime='js', multiplayer='all', content='src/content.ts',
                requires=['content.alias'], permissions=['content.add'],
                images=['preview.jpg'], longDescription='README.md')
    return info


def build_overlay(romfs, work):
    payload = work / 'installer'
    payload.mkdir()
    stage_source(payload)
    stage_ainb(payload, work)
    # The same entry point as the standalone script installer. Its only destination is temporary.
    subprocess.run([sys.executable, '-B', payload / 'install.py', '--romfs', romfs, '--output-dir', work],
                   check=True)
    return work / install.PACKAGE_NAME


def longshot(builder, profile, *args):
    command = [builder, '--profile', profile, '--output', 'json', *args]
    proc = subprocess.run(command, cwd=profile.parent, capture_output=True, encoding='utf-8', errors='replace')
    try:
        reply = json.loads(proc.stdout)
    except ValueError:
        raise ValueError(f'Longshot returned no JSON for {args[0]} {args[1]}. '
                         f'{proc.stderr or proc.stdout}') from None
    if proc.returncode or not reply.get('ok'):
        errors = [item['text'] for item in (reply.get('result') or {}).get('problems', [])
                  if item.get('severity') == 'error']
        errors.extend(item['error'] for item in (reply.get('result') or {}).get('tests', []) if item.get('error'))
        message = (reply.get('error') or {}).get('text') or proc.stderr
        raise ValueError(f'Longshot {args[0]} {args[1]} failed. {message} {" ".join(errors)}')
    return reply['result']


def fingerprint(stream):
    """Measure the actual file, including edits made after the build report was written."""
    digest = hashlib.sha256()
    length = 0
    while block := stream.read(1024 * 1024):
        length += len(block)
        digest.update(block)
    return length, digest.digest()


def identify(path, dictionaries, sizes=None):
    """Match plain bytes even when the game and the generator used different zstd settings."""
    if path.suffix.lower() != '.zs':
        if sizes is not None and path.stat().st_size not in sizes:
            return None
        with path.open('rb') as stream:
            return fingerprint(stream)
    try:
        with path.open('rb') as stream:
            header = zstd.get_frame_parameters(stream.read(18))
            # Skip unrelated large assets without decompressing them. Unknown sizes still need a hash.
            if (sizes is not None and header.content_size != zstd.CONTENTSIZE_UNKNOWN
                    and header.content_size not in sizes):
                return None
            stream.seek(0)
            decoder = zstd.ZstdDecompressor(dict_data=dictionaries.get(header.dict_id))
            with decoder.stream_reader(stream) as plain:
                return fingerprint(plain)
    except zstd.ZstdError as error:
        raise ValueError(f'Cannot decode {path}. {error}') from error


def classify(romfs, overlay, outputs, dictionaries):
    """Return original file aliases, changed game paths, new files, and redundant same-path copies."""
    generated = {}
    for name in outputs:
        path = overlay / name
        if path.is_symlink() or not path.resolve().is_relative_to(overlay):
            raise ValueError(f'Expected a regular file inside the overlay. Check {name}.')
        generated[name] = identify(path, dictionaries)
    wanted = set(generated.values())
    sizes = {length for length, _ in wanted}
    originals = {}
    unchanged = set()
    for path in sorted(romfs.rglob('*')):
        if not path.is_file():
            continue
        key = identify(path, dictionaries, sizes)
        if key in wanted:
            name = path.relative_to(romfs).as_posix()
            originals.setdefault((key, path.suffix.lower() == '.zs'), name)
            if generated.get(name) == key:
                unchanged.add(name)

    aliases, changed, added = {}, [], []
    for name in sorted(generated.keys() - unchanged):
        target = (generated[name], name.lower().endswith('.zs'))
        if target in originals:
            aliases[name] = originals[target]
        elif (target[0], not target[1]) in originals:
            raise ValueError(f'Unmodified stock data at {name} has a different compression suffix. '
                             'Longshot cannot alias it.')
        elif (romfs / name).is_file():
            changed.append(name)
        else:
            added.append(name)
    return aliases, changed, added, sorted(unchanged)


def stage_mod(folder, info, aliases, imports=None, *, readme=None):
    folder.mkdir()
    shutil.copyfile(SOURCE / 'mod-info/preview.jpg', folder / 'preview.jpg')
    for image in GALLERY:
        if image in info['images']:
            shutil.copyfile(SOURCE.parent / 'gallery' / image, folder / image)
    if readme is None:
        shutil.copyfile(SOURCE / 'mod-info/README.md', folder / 'README.md')
    else:
        (folder / 'README.md').write_text(readme, encoding='utf-8', newline='\n')
    if info.get('license') == RELEASE_LICENSE:
        shutil.copyfile(LICENSE_FILE, folder / 'LICENSE')
        if info.get('author') == RELEASE_OWNER:
            with (folder / 'README.md').open('a', encoding='utf-8', newline='\n') as readme:
                readme.write(f'\n## License and source\n\n{RELEASE_OWNER} licenses the original mod work '
                             f'under [GNU GPL version 3 only]({RELEASE_SOURCE}/blob/main/LICENSE), without warranty. '
                             'Game assets and third-party material retain their own terms.\n\n'
                             f'[Source and build instructions]({info["sourceCode"]})\n')
    # These manifest fields are strings and arrays of strings. JSON quoting is valid TOML here.
    text = ''.join(f'{key} = {json.dumps(value, ensure_ascii=False)}\n' for key, value in info.items())
    (folder / 'mod.toml').write_text(text, encoding='utf-8', newline='\n')
    src = folder / 'src'
    src.mkdir()
    imports = imports or {}
    if len(aliases) + len(imports) > DECLARATION_LIMIT:
        raise ValueError(f'Longshot accepts at most {DECLARATION_LIMIT} content declarations per mod.')
    bindings = 'alias, changeActor' if imports else 'alias'
    lines = [f'import {{ {bindings} }} from "longshot/content";', '']
    for name, original in sorted(aliases.items()):
        lines.append(f'alias({{ from: {json.dumps(original)}, to: {json.dumps(name)} }});')
    for actor, additions in sorted(imports.items()):
        # Preserve the actor names baked into placements, event flows and AI graphs.
        lines.append(f'changeActor({{ actor: {json.dumps(actor)}, add: {json.dumps(additions)} }});')
    (src / 'content.ts').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


def check_content_plan(builder, profile, folder, aliases, imports):
    """Run the actual content module in Longshot's headless test engine before making patches."""
    test = folder / 'test' / 'content.test.ts'
    test.parent.mkdir()
    script = r'''
import type { Tests } from "longshot/testing";
export default {
  "resolve all aliases and actor imports": { fake: true, run: async (game, assert) => {
    await game.start();
    const plan = game.content;
    if (!plan) throw new Error("Missing content plan");
    assert.equal(plan.error, null);
    assert.deepEqual(plan.problems, []);
    assert.equal(plan.results.length, aliases.length + actors.length);
    for (const [name, source] of aliases) {
      const output = plan.outputs["romfs/" + name];
      if (!output || typeof output === "string") throw new Error("Missing alias " + name);
      assert.equal(output.from, "game:" + source, name);
    }
    for (const [name, additions] of actors) {
      const spec = plan.outputs["packs/" + name + ".txt"];
      if (typeof spec !== "string") throw new Error("Missing pack " + name);
      const lines = spec.split("\n");
      for (const line of ["name " + name, "from " + name, ...additions])
        assert.equal(lines.includes(line), true, name + " missing " + line);
    }
  } },
} satisfies Tests;
'''
    actors = [[name, [f"add-from {item['ref']} {item['from']}" for item in additions]]
              for name, additions in sorted(imports.items())]
    script += f'const aliases: string[][] = {json.dumps(sorted(aliases.items()))};\n'
    script += f'const actors: [string, string[]][] = {json.dumps(actors)};\n'
    test.write_text(script, encoding='utf-8', newline='\n')
    try:
        result = longshot(builder, profile, 'mod', 'test', folder)
        if result.get('passed') != 1:
            raise ValueError('Longshot did not run the content plan test.')
    finally:
        test.unlink()
        test.parent.rmdir()


def member_offsets(base, target):
    """Map unchanged relative offsets inside moved SARC members, bounded by both member sizes."""
    original = zsmod.zstool.Sarc(base).files
    ranges = []
    for name, (start, end) in zsmod.zstool.Sarc(target).files.items():
        if name in original:
            old, limit = original[name]
            if old != start:
                ranges.append((start, min(end, start + limit - old), old - start))
    return sorted(ranges)


def make_patches(builder, profile, folder, changed, overlay, dictionaries, *, romfs, overrides=None, align_members=False):
    counts = {}
    if not changed:
        return counts
    # Longshot checks that extracted-assets is untracked before it reconstructs the files.
    # Give this scratch mod its own empty repository, even when building from a source ZIP.
    if shutil.which('git'):
        subprocess.run(['git', 'init', '--quiet', folder], check=True)

    def asset(action, *paths):
        return longshot(builder, profile, 'mod', 'asset', action, *paths, '--mod', folder)['files']

    # Stay below Windows' command-line limit as the list grows.
    for start in range(0, len(changed), 32):
        batch = changed[start:start + 32]
        asset('to-patch', *batch)
        for name in batch:
            data = (romfs / name).read_bytes()
            if name.endswith('.zs'):
                data = zsmod.unzs(data, dictionaries)[0]
            offsets = ()
            if align_members and data.startswith(b'SARC') and name.endswith('.zs'):
                target = (overrides or {}).get(name, overlay / name)
                offsets = member_offsets(data, zsmod.unzs(target.read_bytes(), dictionaries)[0])
            counts[name] = refine_patch(folder / 'romfs' / (name + '.lspatch'), data, offsets)
            del data
        # Ask the official reader to reconstruct the refined patch, including
        # when the alias destination differs from the original's name.
        asset('edit', *batch)
        for name in batch:
            original = (overrides or {}).get(name, overlay / name)
            rebuilt = folder / 'extracted-assets' / name.removesuffix('.zs')
            with rebuilt.open('rb') as stream:
                if fingerprint(stream) != identify(original, dictionaries):
                    raise ValueError(f'The reconstructed file differs from the mod. Check {name}.')
    statuses = {row['path']: row['state'] for row in asset('status') if row['path'].endswith('.lspatch')}
    for name in changed:
        if statuses.get(f'romfs/{name}.lspatch') != 'patch: matches your game':
            raise ValueError(f'Longshot could not verify the patch for {name}.')
    return counts


def make_alias_patches(builder, profile, folder, sources, *, align_members=False):
    """Run the official tools at the original names, then move verified diffs to alias destinations."""
    queues = defaultdict(deque)
    counts = {}
    for target, original in sorted(sources.aliases.items()):
        queues[sources.original(original)].append(target)
    # A source can have many independent variants. Never overwrite another variant,
    # a same-path change or a previous round's extracted file.
    done = 0
    while queues:
        batch = {name: q.popleft() for name, q in queues.items()}
        queues = {name: q for name, q in queues.items() if q}
        with tempfile.TemporaryDirectory(dir=profile.parent) as temp:
            scratch = Path(temp) / 'mod'
            stage_mod(scratch, manifest(), {})
            targets = {}
            for name, dest in batch.items():
                path = scratch / 'romfs' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                targets[name] = sources.file(dest)
                shutil.copyfile(targets[name], path)
            verified = make_patches(builder, profile, scratch, list(batch), sources.overlay, sources.dictionaries,
                                    romfs=sources.romfs, overrides=targets, align_members=align_members)
            for name, dest in batch.items():
                counts[dest] = verified[name]
                patch = folder / 'romfs' / (dest + '.lspatch')
                patch.parent.mkdir(parents=True, exist_ok=True)
                if patch.exists():
                    raise ValueError(f'Duplicate patch at {dest}.')
                (scratch / 'romfs' / (name + '.lspatch')).rename(patch)
        done += len(batch)
        if not queues or done // 100 != (done - len(batch)) // 100:
            print(f'Verified {done} of {len(sources.aliases)} patches for new paths.', flush=True)
    return counts


def patch_bytes(folder, paths, sources, verified):
    """Audit the final alias mapping and count bytes the v1 diffs supply themselves."""
    counts, originals = {}, {}
    for name in paths:
        original = sources.aliases.get(name, name)
        if original not in originals:
            originals[original] = identify(sources.romfs / sources.original(original), sources.dictionaries)
        path = folder / 'romfs' / (name + '.lspatch')
        with path.open('rb') as stream:
            magic, version, base, size, before, after, body = HEADER.unpack(stream.read(HEADER.size))
            if magic != b'LSPATCH\0' or version != 1 or body != path.stat().st_size - HEADER.size:
                raise ValueError(f'Expected a Longshot v1 patch for {name}.')
            if ((base, before) != originals[original] or
                    (size, after) != identify(sources.file(name), sources.dictionaries)):
                raise ValueError(f'Patch at {name} does not match the intended source and output.')
            literal = len(instructions(stream, size)[1])
            initial, final = verified[name]
            if literal != final or final > initial:
                raise ValueError(f'Unexpected literal count for {name}.')
            counts[name] = {'result': size, 'literal': literal, 'original_literal': initial}
    return counts


def verify_archive(path, result, info, changed, added):
    """Allow only the metadata, license, source and expected overlay, never extracted game data."""
    expected = {'README.md', 'preview.jpg', 'mod.toml', 'src/content.ts'}
    expected.update(info['images'])
    if info.get('license') == RELEASE_LICENSE:
        expected.add('LICENSE')
    expected.update('romfs/' + name for name in added)
    expected.update('romfs/' + name + '.lspatch' for name in changed)
    if (result['id'], result['version']) != (info['id'], info['version']):
        raise ValueError('Longshot packed a different mod ID or version.')
    # The index hashes sorted path/digest pairs, independently of ZIP compression or timestamps.
    tree = hashlib.sha256()
    with ZipFile(path) as archive:
        actual = archive.namelist()
        if len(actual) != len(expected) or set(actual) != expected:
            raise ValueError(f'Unexpected package contents. Check {sorted(set(actual) ^ expected)[:4]}.')
        if 'LICENSE' in expected and archive.read('LICENSE') != LICENSE_FILE.read_bytes():
            raise ValueError('The packed license differs from the source license.')
        for name in sorted(expected):
            with archive.open(name) as stream:
                checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
            tree.update(f'{name}\n{checksum}\n'.encode())
    if tree.hexdigest() != result['sha256']:
        raise ValueError('The archive content hash does not match Longshot.')


def check_release_folder(destination, info):
    if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
        raise ValueError(f'Expected a regular release directory at {destination}.')
    if destination.exists() and any(destination.iterdir()):
        manifest_path = destination / 'mod.toml'
        previous = tomllib.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.is_file() else {}
        if (previous.get('id') != info['id'] or previous.get('content') != 'src/content.ts'
                or not (destination / 'src/content.ts').is_file()):
            raise ValueError(f'Refusing to replace an unrelated folder at {destination}.')
        # A refresh drops obsolete patches. Protect other files beside the generated tree.
        allowed = {'mod.toml', 'README.md', 'LICENSE', 'preview.jpg', 'src', 'src/content.ts', 'romfs'}
        for path in destination.rglob('*'):
            name = path.relative_to(destination).as_posix()
            if path.is_symlink() or (name not in allowed and not name.startswith('romfs/')):
                raise ValueError(f'Unexpected file in the release folder: {path}')


def export_release(archive, destination, info):
    """Export the verified package only. The scratch mod also has Git and extracted game files."""
    check_release_folder(destination, info)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.hs-longshot-') as tmp:
        staged = Path(tmp) / 'new'
        backup = Path(tmp) / 'previous'
        with ZipFile(archive) as package:
            package.extractall(staged)
        if destination.exists():
            destination.rename(backup)
        try:
            staged.rename(destination)
        except OSError:
            if backup.exists():
                backup.rename(destination)
            raise


def validate_game(romfs):
    if romfs.name.lower() != 'romfs':
        raise ValueError('Longshot reads a dump folder containing romfs/. Supply that romfs folder.')
    install.validate_romfs(romfs)


def prepare_inputs(work, romfs, builder, from_build, *, split=False):
    """Build and classify the native overlay once, even when producing two mods."""
    profile = work / 'profile'
    profile.mkdir()
    (profile / 'profile.json').write_text(json.dumps({'game': str(romfs.parent)}), encoding='utf-8')
    version = longshot(builder, profile, 'modpack', 'version-info')
    if 'content.alias' not in version.get('features', ()):
        raise ValueError('Use a newer Longshot builder with content.alias and mod asset to-patch.')
    if 'content.changeActor' not in version['features']:
        raise ValueError('The builder needs content.changeActor. Use Longshot 4.2.0 or later.')
    package = from_build or build_overlay(romfs, work)
    install.check_package(package)
    overlay = package / 'romfs'
    outputs = json.loads((package / 'BUILD.json').read_text(encoding='utf-8'))['outputs']
    dictionaries = zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    print('Checking for unchanged game files and aliases...', flush=True)
    aliases, changed, added, omitted = classify(romfs, overlay, outputs, dictionaries)
    sources = Sources(romfs, overlay, work / 'prepared', dictionaries)
    print('Preparing multi-source assets and checking component imports...', flush=True)
    sources.prepare(added, aliases, split=split)
    aliases.update(sources.aliases)
    added = sorted(set(added) - sources.aliases.keys())
    return profile, sources, aliases, changed, added, omitted


def write_assets(builder, profile, folder, sources, changed, added, *, align_members=False):
    """Write all assets to one staging area and verify every patch before partitioning."""
    for name in changed + added:
        target = folder / 'romfs' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sources.file(name), target)
    patches = sorted(changed + list(sources.aliases))
    print(f'{len(added)} whole files. Creating and verifying {len(patches)} patches...', flush=True)
    verified = make_patches(builder, profile, folder, changed, sources.overlay, sources.dictionaries,
                            romfs=sources.romfs, overrides=sources.overrides, align_members=align_members)
    verified.update(make_alias_patches(builder, profile, folder, sources, align_members=align_members))
    counts = patch_bytes(folder, patches, sources, verified)
    return patches, counts


def pack_checked(builder, profile, folder, archive, info, patches, added):
    checked = longshot(builder, profile, 'mod', 'check', folder)
    diagnostics = checked.get('problems', [])
    result = longshot(builder, profile, 'mod', 'pack', folder, '--out', archive)
    verify_archive(archive, result, info, patches, added)
    return result, diagnostics


def build(romfs, builder, info, output, from_build=None, *, release_folder=None):
    if output.suffix.lower() != '.lsmod':
        raise ValueError('Choose a .lsmod filename for --out.')
    report_path = output.with_suffix('.lsmod.json')
    if output.is_relative_to(romfs) or (from_build and output.is_relative_to(from_build)):
        raise ValueError('Choose an output path outside the game and build folders.')
    if release_folder is not None:
        for path in (romfs, from_build, output):
            if path and (release_folder.is_relative_to(path) or path.is_relative_to(release_folder)):
                raise ValueError('Keep the Git release folder separate from the game, build and package.')
    validate_game(romfs)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.hs-longshot-', dir=output.parent) as temp:
        work = Path(temp)
        profile, sources, aliases, changed, added, omitted = prepare_inputs(work, romfs, builder, from_build)
        if sources.imports:
            info = dict(info, requires=[*info['requires'], 'content.changeActor'])
        folder = work / 'mod'
        stage_mod(folder, info, aliases, sources.imports)
        check_content_plan(builder, profile, folder, aliases, sources.imports)
        print('Content plan verified by Longshot in its headless test engine.', flush=True)
        patches, counts = write_assets(builder, profile, folder, sources, changed, added)
        archive = work / 'package.lsmod'
        result, diagnostics = pack_checked(builder, profile, folder, archive, info, patches, added)
        audit = dict(id=info['id'], version=info['version'], sha256=result['sha256'],
                     patches=patches, aliases=aliases, omitted=omitted, whole_files=added, diagnostics=diagnostics,
                     multi_source=True, patched_aliases=sources.aliases, component_imports=sources.imports,
                     declarations=len(aliases) + len(sources.imports))
        audit['patch_bytes'] = counts
        audit['additional_bytes_from_game'] = sum(row['original_literal'] - row['literal'] for row in counts.values())
        audit['whole_logic'] = [name for name in added if name.endswith(('.ainb', '.bfevfl'))]
        audit['whole_member_matches'] = sources.whole_member_matches
        audit['deferred_aliases'] = sources.deferred_aliases
        audit['declarations_with_deferred_aliases'] = audit['declarations'] + len(sources.deferred_aliases)
        audit.update({key: info[key] for key in ('author', 'license', 'sourceCode') if key in info})
        report = work / 'report.json'
        report.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        if release_folder is not None:
            export_release(archive, release_folder, info)
        report.replace(report_path)
        archive.replace(output)
    print(f'Created {output}\nContent SHA-256 {result["sha256"]}')
    if release_folder is not None:
        print(f'Generated Git release folder {release_folder}')
    print(f"Copied {audit['additional_bytes_from_game']:,} additional bytes from the player's game.")
    if sources.deferred_aliases:
        print(f"{len(sources.deferred_aliases)} more aliases would require "
              f"{audit['declarations_with_deferred_aliases']:,} declarations in total.")
    print(f'Review the whole files, component matches and {len(diagnostics)} Longshot diagnostics in {report_path}.')
    print('For a source ZIP without generated assets or patches, run installers/build_source.py.')
    print('Check component imports in-game. Patches can still contain game-derived data.')
    if 'license' not in info:
        print('Local test build only. No public owner or license was specified.')
    elif info.get('author') == RELEASE_OWNER:
        print(f'Before publishing, verify that {info["sourceCode"]} provides the matching source.')


def builder_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--romfs', type=Path, required=True, help='Complete unmodified romfs folder')
    parser.add_argument('--longshot-builder', type=Path, required=True, help='Longshot builder executable')
    parser.add_argument('--from-build', type=Path, help='Reuse a trusted build with BUILD.json for this RomFS')
    release = parser.add_argument_group('release metadata (omit for a local test build)')
    release.add_argument('--version', help=f'Build a release for {RELEASE_OWNER} under {RELEASE_LICENSE}')
    release.add_argument('--owner', help='Override the MagicBean owner together with --license')
    release.add_argument('--license', help='Override the SPDX license together with --owner')
    release.add_argument('--source-code', help='Public HTTPS source repository URL')
    return parser


def main():
    parser = builder_parser(__doc__)
    parser.add_argument('--multi-source', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--out', type=Path, help='Output .lsmod path (defaults to dist/)')
    parser.add_argument('--package-only', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    info = manifest(args.owner, args.version, args.license, args.source_code)
    suffix = '_multi-source' if args.multi_source else ''
    output = args.out or DIST / f'{info["id"].replace("/", ".")}_{info["version"]}{suffix}.lsmod'
    build(args.romfs.resolve(), args.longshot_builder.resolve(), info, output.resolve(),
          args.from_build.resolve() if args.from_build else None)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, zstd.ZstdError) as error:
        sys.exit(f'Longshot build failed. {error}')
