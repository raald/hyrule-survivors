"""Build The Light Between Ages 4.4.0 as two matching archives for stable Longshot."""
import argparse
from pathlib import Path

import build_longshot_split as split
from longshot_shared import SharedSources
from longshot_sources import actor_path, DECLARATION_LIMIT

VERSION = '4.4.0'
SCENERY = ('DuskIsland_', 'SnowMountain_', 'BurntMountain_', 'HousingScenery_')


def actor_group(edits):
    return ({actor_path(actor) for actor in edits}
            | {actor_path(edit['from']) for group in edits.values() for edit in group})


def partition(aliases, imports, asset_imports):
    """Keep edits with their private donors. Move only independent actor packs."""
    pinned = actor_group(asset_imports)
    if missing := pinned - aliases.keys():
        raise ValueError(f'Missing interaction packs: {sorted(missing)[:3]}')
    # Main also imports components directly from stock actors. They do
    # not need aliases, and their paths must never be reassigned.
    main = actor_group(imports)
    if main & pinned:
        raise ValueError('Both packages need the same private actor pack.')
    assets = pinned | {path for path in aliases if path.startswith(split.ASSET_PATHS)}
    total = len(aliases) + len(imports) + len(asset_imports)
    if total > 2 * DECLARATION_LIMIT:
        raise ValueError(f'{total} declarations exceed the stable pair limit of {2 * DECLARATION_LIMIT}.')
    count = total // 2 - len(asset_imports) - len(assets)
    if count > 0:
        candidates = [p for p in aliases.keys() - assets - main if p.startswith('Pack/Actor/')]
        candidates.sort(key=lambda p: (not Path(p).name.startswith(SCENERY), p))
        assets.update(candidates[:count])
    game = {k: v for k, v in aliases.items() if k not in assets}
    companion = {k: v for k, v in aliases.items() if k in assets}
    for group, edits in ((game, imports), (companion, asset_imports)):
        if len(group) + len(edits) > DECLARATION_LIMIT:
            raise ValueError('Cannot balance these packages without separating an actor and its edits.')
    return game, companion


def descriptions(game, assets):
    """Keep the original project credits and give instructions for a local pair."""
    credits = (split.ls.SOURCE / 'mod-info/README.md').read_text(encoding='utf-8').partition('## Credits\n')[2]
    install = (
        '## Installation\n\n'
        f'Use Ocarina of Time 1.1.1. Install both version {game["version"]} files in Longshot. '
        'Disable any older standalone edition before playing. Keep your save.\n\n'
        f'1. Enable Assets (`{split.package_filename(assets)}`).\n'
        f'2. Enable the main mod (`{split.package_filename(game)}`).\n\n'
        '## Credits\n\n' + credits.lstrip()
    )
    return (
        f'# {split.TITLE}\n\nExplore Duality Peak and Dusk Island. '
        'Visit the tent at Mirage Sea to speak with Impa. '
        'If you are starting fresh, talk to the carpenter chief in Gerudo Valley after freeing the carpenters.\n\n' + install,
        f'# {split.TITLE} — Assets\n\n{assets["description"]}\n\n' + install,
    )


def main(default_build=None):
    parser = argparse.ArgumentParser(
        description=f'Build The Light Between Ages {VERSION} as two matching archives for stable Longshot.')
    parser.add_argument('--builder', type=Path, required=True, help='Longshot stable 4.3.1 executable')
    parser.add_argument('--romfs', type=Path, required=True, help='Original game 1.1.1 romfs directory')
    parser.add_argument('--from-build', type=Path, default=default_build,
                        help='Use a prebuilt native overlay instead of generating one from the game')
    parser.add_argument('--out-dir', type=Path, default=split.ls.DIST / 'longshot-split',
                        help='Scratch destination for the two archives and audit')
    args = parser.parse_args()
    # Use the archived v1 packer and all of its native reconstruction,
    # dependency, headless content and ZIP checks. Bind the release-specific
    # strategies only in this CLI process, leaving the old builder intact.
    split.ls.Sources = SharedSources
    split.partition = partition
    split.descriptions = descriptions
    split.build(args.romfs.resolve(), args.builder.resolve(), split.ls.manifest(version=VERSION),
                args.out_dir.resolve(), args.from_build.resolve() if args.from_build else None,
                shared_outfits=True)


if __name__ == '__main__':
    main()
