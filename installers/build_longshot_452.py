"""Build the 4.5.2 pair from a game dump or an existing native overlay."""
from pathlib import Path
import tempfile

from build_longshot_451 import configure, count_pair, release, stock_source
from longshot_scenery import stage

VERSION = '4.5.2'


def main(default_build=None):
    configure(VERSION)
    parser = release.build_parser(default_build, require_builder=False)
    parser.add_argument('--count-only', action='store_true',
                        help='Check the staged declaration counts without creating archives')
    args = parser.parse_args()
    if not args.count_only and not args.builder:
        parser.error('Supply --builder to create the pair, or use --count-only.')
    romfs = args.romfs.resolve()
    ls = release.split.ls
    ls.validate_game(romfs)
    if args.from_build and args.out_dir.resolve().is_relative_to(args.from_build.resolve()):
        parser.error('Choose an output directory outside the native overlay.')

    # Both modes need exactly the same scenery bindings and lake placement.
    with tempfile.TemporaryDirectory(prefix='hs-pair-') as tmp:
        work = Path(tmp)
        native = args.from_build.resolve() if args.from_build else ls.build_overlay(romfs, work)
        args.from_build = work / 'staged'
        shared = stage(romfs, native, args.from_build, omit_hike_pot=True)
        print(f'Shared resident physics in {shared} scenery packs. Lake test entrance omitted.', flush=True)
        if args.count_only:
            count_pair(romfs, args.from_build)
        else:
            release.build(args)


if __name__ == '__main__':
    main()
