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
    credits = (split.ls.SOURCE / 'mod-info/README.md').read_text(encoding='utf-8').partition('## Additional Credits\n')[2]
    install = (
        '## Installation\n\n'
        f'Use game version 1.1.1. Install both version {game["version"]} files in Longshot. '
        'Disable any older standalone edition before playing. Keep your save.\n\n'
        f'1. Enable Assets (`{split.package_filename(assets)}`).\n'
        f'2. Enable the main mod (`{split.package_filename(game)}`).\n\n'
        '## Additional Credits\n\n' + credits.lstrip()
    )
    overview = (
        'Take on two main quests, two side quests and new mini-games with three additional playable characters. '
        'Explore Mirage Sea and the Desert Province, step inside Hyrule Castle and discover the Temple of Light. '
        'Climb Duality Peak, buy an island and customize your boat with sails you find on your travels.\n\n'
        '## Where to start\n\n'
        'After freeing the carpenters, talk to the carpenter chief in Gerudo Valley. '
        'To revisit the story, use the knife on the table in Impa’s house in Kakariko and choose '
        'the “Link’s Awakening” checkpoint.\n\n'
        'You can also explore on your own. Sail or swim to Dusk Island from Mirage Sea, '
        'or use your hammer at Zora’s Fountain to reach Duality Peak. '
        'The sea, desert and mountains have their own map screens and mini-maps. '
        'Score 64 points in Goron Bowl Roll to earn the Peak’s Breeze sail.\n\n'
    )
    return (
        f'# {split.TITLE}\n\n' + overview + install,
        f'# {split.TITLE} — Assets\n\n{assets["description"]} '
        'Enable this package alongside the main mod.\n\n' + overview + install,
    )


def build_parser(default_build=None, *, require_builder=True):
    parser = argparse.ArgumentParser(
        description=f'Build The Light Between Ages {VERSION} as two matching archives for stable Longshot.')
    parser.add_argument('--builder', type=Path, required=require_builder, help='Longshot stable 4.3.1 executable')
    parser.add_argument('--romfs', type=Path, required=True, help='Original game 1.1.1 romfs directory')
    parser.add_argument('--from-build', type=Path, default=default_build,
                        help='Use a prebuilt native overlay instead of generating one from the game')
    parser.add_argument('--out-dir', type=Path, default=split.ls.DIST / 'longshot-split',
                        help='Scratch destination for the two archives and audit')
    return parser


def build(args):
    # Use the archived v1 packer and all of its native reconstruction,
    # dependency, headless content and ZIP checks. Bind the release-specific
    # strategies only in this CLI process, leaving the old builder intact.
    split.ls.Sources = SharedSources
    split.partition = partition
    split.descriptions = descriptions
    split.build(args.romfs.resolve(), args.builder.resolve(), split.ls.manifest(version=VERSION),
                args.out_dir.resolve(), args.from_build.resolve() if args.from_build else None,
                shared_outfits=True)


def main(default_build=None):
    build(build_parser(default_build).parse_args())


if __name__ == '__main__':
    main()
