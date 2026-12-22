"""Create a Hyrule Survivors mod folder using your own extracted game files."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import run_generator as generator


HERE = Path(__file__).resolve().parent
MOD_FOLDER = 'HyruleSurvivors-mod'


def patch(romfs, output):
    romfs = romfs.expanduser().resolve()
    output = output.expanduser().resolve()
    if output.is_relative_to(romfs):
        raise ValueError('Choose a mod output folder outside your game romfs.')
    game = generator.filesystem_path(romfs)
    if not game.is_dir():
        raise ValueError('The romfs folder was not found. See step 1 in START_HERE.html or 1_create_romfs_folder.txt.')
    generator.validate_romfs(game)
    parent = generator.filesystem_path(output)
    if not parent.is_dir():
        raise ValueError('Create the mod output folder first, then use its full path.')
    destination = parent / MOD_FOLDER
    if destination.exists() or destination.is_symlink() or destination.is_junction():
        raise ValueError(f'{output / MOD_FOLDER} already exists. Choose a fresh output folder.')
    libraries = HERE / 'deps'
    if not libraries.is_dir():
        raise ValueError('Run the pip command in step 3 of START_HERE.html or the 2_patch_on file for your system.')

    print('Building Hyrule Survivors. This can take several minutes.', flush=True)
    with tempfile.TemporaryDirectory(prefix='.hs-build-', dir=parent) as temp:
        package = generator.build(HERE, game, Path(temp), libraries=libraries)
        generator.check_package(package)
        generator.describe_package(HERE, package, longshot=True)
        package.rename(destination)
    print(f'Created {output / MOD_FOLDER}')
    print('Next, follow step 5 in START_HERE.html or open 3_install_finished_mod.txt.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    version = json.loads((HERE / 'mod-info/mod.json').read_text(encoding='utf-8'))['version']
    parser.add_argument('--version', action='version', version=f'Hyrule Survivors {version}')
    parser.add_argument('--romfs', type=Path, required=True, help='Complete unmodified romfs folder')
    parser.add_argument('--output-dir', type=Path, required=True, help=f'Existing folder for {MOD_FOLDER}')
    args = parser.parse_args()
    if sys.version_info < (3, 12):
        parser.error('Use Python 3.12 or 3.13 for all three commands.')
    patch(args.romfs, args.output_dir)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f'Patch failed. {error}')
