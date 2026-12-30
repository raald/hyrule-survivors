"""Build The Light Between Ages and its required Assets package from a single game dump."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

import zstandard as zstd

import build_longshot as ls
from longshot_sources import actor_path


TITLE = 'The Light Between Ages'
SLUG = 'the-light-between-ages'
ASSET_PATHS = ('Model/', 'Tex/', 'Phive/', 'Banc/', 'WorldMgr/', 'Game/LocationalLightAmplifierSetting/',
               'System/GameGraphics/', 'System/CombinationDataTableData/')


def manifests(info, has_imports, has_asset_imports=False):
    # Separate IDs keep the two-package release distinct from the original single .lsmod.
    owner = info['id'].split('/')[0]
    game_id = f'{owner}/{SLUG}'
    asset_id = game_id + '-assets'
    legacy = '! ' + info['id']
    assets = dict(info, id=asset_id, name=TITLE + ' — Assets', dependencies=[legacy],
                  description=f'Required models, textures, collision, maps, lighting and interactions for {TITLE}.')
    game = dict(info, id=game_id, name=TITLE,
                dependencies=[f"{asset_id} = {info['version']}", legacy])
    if info.get('author') == ls.RELEASE_OWNER:
        game.update(name=f'{TITLE} (Hyrule Survivors)',
                    description='Explore three new regions and Hyrule Castle, discover a new dungeon and play as '
                                'three additional characters. Includes two main quests, two side quests, '
                                'mini-games and a customizable boat.')
        assets['name'] = f'{TITLE} - Assets (Hyrule Survivors)'
    else:
        assets['description'] += ' Enable both packages at the same version.'
    if info.get('author') == ls.RELEASE_OWNER and info['version'] == '4.5.2':
        for part in (game, assets):
            part['images'] = [*info['images'], *ls.GALLERY]
        assets['description'] = (
            f'Models, textures, collision, maps, lighting and interactions for {TITLE}. '
            f'Requires the matching {info["version"]} main mod to play.')
    if has_imports:
        game['requires'] = [*info['requires'], 'content.changeActor']
    if has_asset_imports:
        assets['requires'] = [*info['requires'], 'content.changeActor']
    return game, assets


def package_filename(info):
    return info['id'].replace('/', '.') + '_' + info['version'] + '.lsmod'


def descriptions(game, assets):
    text = (ls.SOURCE / 'mod-info/README.md').read_text(encoding='utf-8')
    version = game['version']
    credits = '## Additional Credits\n' + text.partition('## Additional Credits\n')[2]
    # The index strips relative links. Only project releases have a known companion URL.
    if game.get('author') == ls.RELEASE_OWNER:
        release = f'{ls.RELEASE_SOURCE}/releases/tag/{version}'
        order = f'Enable **{TITLE} — Assets** first, then **{TITLE}**.'
        main_text = (
            f'# {TITLE}\n\n'
            'Explore Mirage Sea and the Desert Province, step inside Hyrule Castle and discover the Temple of '
            'Light. Take on two main quests, two side quests and new mini-games with three additional playable '
            f'characters. In version {version}, you can customize your boat with sails you find on your travels.\n\n'
            '## Installation\n\n'
            f'Use game version 1.1.1 and Longshot. You need both packages at version {version}.\n\n'
            f'1. Download [{TITLE} — Assets {version}]({release}). Choose `{package_filename(assets)}` '
            'on the release page.\n'
            '2. In Longshot, disable the old single-package edition of Hyrule Survivors if you have it. '
            'You can keep your save.\n'
            f'3. {order}\n\n'
            '## Where to start\n\n'
            'After freeing the carpenters, talk to the carpenter chief in Gerudo Valley. You can also start by '
            'exploring Kakariko Village or Lake Hylia.\n\n'
        )
        assets_text = (
            f'# {TITLE} — Assets\n\n'
            f'This package supplies the models, textures, maps, lighting, collision and interactions for {TITLE}.\n\n'
            f'Download the [main mod, {TITLE} {version}]({release}). Choose `{package_filename(game)}` '
            'on the release page. You need both packages to play.\n\n'
            f'{order} Use version {version} for both. If you played Hyrule Survivors, disable the old '
            'single-package edition before playing. You can keep your save.\n\n'
        )
        return main_text + credits, assets_text + credits

    instructions = (f"Install and enable **{assets['name']}** and **{game['name']}**, both version {version}. "
                    "Disable the old single-package edition before playing.\n\n")
    main_text = f"# {game['name']}\n\n{instructions}" + text.partition('\n')[2].lstrip()
    assets_text = f"# {assets['name']}\n\n{assets['description']}\n\n" + instructions + credits
    return main_text, assets_text


def partition(aliases, imports, asset_imports=None):
    """Keep each interaction actor, its helper packs and the changeActor declaration together."""
    asset_imports = asset_imports or {}
    interaction_paths = {actor_path(actor) for actor in asset_imports}
    interaction_paths.update(actor_path(edit['from']) for edits in asset_imports.values() for edit in edits)
    if missing := interaction_paths - aliases.keys():
        raise ValueError(f'Missing interaction aliases: {sorted(missing)[:3]}')
    if imports.keys() & asset_imports.keys():
        raise ValueError('Both packages would change the same actor.')
    assets = {k: v for k, v in aliases.items() if k.startswith(ASSET_PATHS) or k in interaction_paths}
    game = {k: v for k, v in aliases.items() if k not in assets}
    for name, count in (('Main', len(game) + len(imports)), ('Assets', len(assets) + len(asset_imports))):
        if count > ls.DECLARATION_LIMIT:
            raise ValueError(f'{name} needs {count} declarations. Longshot allows {ls.DECLARATION_LIMIT}.')
    return game, assets


def verify_dependency(builder, profile, main_id, asset_id, state):
    """Check Longshot's own loader in an isolated profile, without switching the user's mods."""
    switches = () if state == 'missing' else ('--off' if state == 'disabled' else '--on', asset_id)
    plan = ls.longshot(builder, profile, 'mod', 'resolve', '--on', main_id, *switches)
    if state == 'enabled':
        if [m for m in plan['order'] if m in (asset_id, main_id)] != [asset_id, main_id]:
            raise ValueError(f"Longshot did not load Assets before the main mod. {plan.get('off')}")
    elif main_id in plan['order'] or not any(
            row['id'] == main_id and row.get('other') == asset_id and row['reason'] == 'dependency-' + state
            for row in plan['off']):
        raise ValueError(f"Unexpected result with Assets {state}. {plan.get('off')}")


def install_pair(files, output, backup):
    """Replace only the named artifacts. Restore a previous pair on a failed move."""
    saved, written = [], []
    backup.mkdir()
    try:
        for path in files:
            dest = output / path.name
            if dest.is_symlink() or (dest.exists() and not (dest.is_file() if path.is_file() else dest.is_dir())):
                raise ValueError(f'Unexpected output type at {dest}.')
            if dest.exists():
                dest.replace(backup / path.name)
                saved.append(dest)
            path.replace(dest)
            written.append((dest, path))
    except (OSError, ValueError):
        for dest, path in written:
            dest.replace(path)
        for dest in saved:
            (backup / dest.name).replace(dest)
        raise


def build(romfs, builder, info, output, from_build=None, *, export_folders=False, shared_outfits=False):
    for source in (romfs, from_build):
        if source and output.is_relative_to(source):
            raise ValueError('Choose an output directory outside the game and build folders.')
    ls.validate_game(romfs)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.hs-longshot-', dir=output) as temp:
        work = Path(temp)
        profile, sources, aliases, changed, added, omitted = ls.prepare_inputs(
            work, romfs, builder, from_build, split=True)
        if shared_outfits:
            from longshot_outfits import share
            share(sources, aliases)
        main_imports = {k: v for k, v in sources.imports.items() if k not in sources.interactions}
        asset_imports = {k: sources.imports[k] for k in sources.interactions}
        main, assets = manifests(info, bool(main_imports), bool(asset_imports))
        main_text, asset_text = descriptions(main, assets)
        main_aliases, asset_aliases = partition(aliases, main_imports, asset_imports)
        if not asset_aliases:
            raise ValueError('No asset aliases were found. Check the build inputs.')
        mods = profile / 'mods'
        mods.mkdir()
        core, companion = mods / 'main', mods / 'assets'
        ls.stage_mod(core, main, main_aliases, main_imports, readme=main_text)
        verify_dependency(builder, profile, main['id'], assets['id'], 'missing')
        ls.stage_mod(companion, assets, asset_aliases, asset_imports, readme=asset_text)
        ls.check_content_plan(builder, profile, core, main_aliases, main_imports)
        ls.check_content_plan(builder, profile, companion, asset_aliases, asset_imports)
        for state in ('disabled', 'enabled'):
            verify_dependency(builder, profile, main['id'], assets['id'], state)
        print(f'Main uses {len(main_aliases) + len(main_imports)} declarations. '
              f'Assets uses {len(asset_aliases) + len(asset_imports)} including '
              f'{len(asset_imports)} interaction edits. Dependency verified.', flush=True)

        patches, counts = ls.write_assets(builder, profile, core, sources, changed, added, align_members=True)
        asset_patches = sorted(asset_aliases.keys() & sources.aliases.keys())
        main_patches = sorted(set(patches) - set(asset_patches))
        if (set(main_patches) | set(added) | set(main_aliases)) & asset_aliases.keys():
            raise ValueError('Main and Assets would both serve the same game path.')
        for name in asset_patches:
            path = Path('romfs') / (name + '.lspatch')
            (companion / path).parent.mkdir(parents=True, exist_ok=True)
            (core / path).rename(companion / path)

        report = dict(version=info['version'], shared_outfits=shared_outfits, packages={}, omitted=omitted, patch_bytes=counts,
                      component_imports=sources.imports, interactions=sources.interactions, whole_files=added,
                      whole_logic=[n for n in added if n.endswith(('.ainb', '.bfevfl'))],
                      whole_member_matches=sources.whole_member_matches,
                      additional_bytes_from_game=sum(v['original_literal'] - v['literal'] for v in counts.values()))
        outputs = []
        for folder, meta, group, edits, paths, whole in (
                (companion, assets, asset_aliases, asset_imports, asset_patches, []),
                (core, main, main_aliases, main_imports, main_patches, added)):
            filename = package_filename(meta)
            archive = work / filename
            result, diagnostics = ls.pack_checked(builder, profile, folder, archive, meta, paths, whole)
            report['packages'][folder.name] = dict(
                filename=filename, id=meta['id'], dependencies=meta['dependencies'], sha256=result['sha256'],
                declarations=len(group) + len(edits), changed_actors=sorted(edits),
                aliases=group, patches=paths, diagnostics=diagnostics)
            outputs.append(archive)
            print(f"{meta['name']} passed checks with {len(diagnostics)} diagnostics.", flush=True)

        audit = work / (outputs[-1].name + '.json')
        audit.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        staged = [*outputs, audit]
        if export_folders:
            for path, meta, role in zip(outputs, (assets, main), ('assets', 'main'), strict=True):
                ls.check_release_folder(output / role, meta)
                ls.export_release(path, work / role, meta)
                staged.append(work / role)
        install_pair(staged, output, work / 'backup')
    for path in outputs:
        print(f'Created {output / path.name}')
    print(f'Review game-derived content and remaining whole files in {output / audit.name} before sharing.')
    return report


def main():
    parser = ls.builder_parser(__doc__)
    parser.add_argument('--out-dir', type=Path, default=ls.DIST / 'longshot-split',
                        help='Directory for both .lsmod files and the local audit report')
    parser.add_argument('--export-folders', action='store_true',
                        help='Also export the verified mod folders under assets/ and main/ in the output directory')
    parser.add_argument('--shared-outfits', action='store_true',
                        help='Experimental. Share each adult outfit mesh across its three tunic colors.')
    args = parser.parse_args()
    info = ls.manifest(args.owner, args.version, args.license, args.source_code)
    build(args.romfs.resolve(), args.longshot_builder.resolve(), info, args.out_dir.resolve(),
          args.from_build.resolve() if args.from_build else None, export_folders=args.export_folders,
          shared_outfits=args.shared_outfits)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, zstd.ZstdError) as error:
        sys.exit(f'Longshot split build failed. {error}')
