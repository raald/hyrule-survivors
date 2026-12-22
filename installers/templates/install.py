"""Build and install HylianSurvivors from the player's own ROMFS."""
import argparse
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import traceback


HERE = Path(__file__).resolve().parent

# Isolated and embedded Python omit the script directory from sys.path.
sys.path.insert(0, str(HERE))
try:
    import run_generator
    from run_generator import (PACKAGE_NAME, REGISTRY_FILES, REQUIRED_ROMFS, check_build_assets,
                               check_package, filesystem_path, run_build_step, stock_event, validate_romfs)
finally:
    sys.path.pop(0)


LONGSHOT_PACKAGE_NAME = 'HyruleSurvivors'
LONGSHOT_MANUAL_PACKAGE_NAME = 'HyruleSurvivors-mod'
LONGSHOT_OUTPUT_NAMES = (LONGSHOT_PACKAGE_NAME, LONGSHOT_MANUAL_PACKAGE_NAME)
LONGSHOT_MOD_ID = 'local/hyrulesurvivors'
LEGACY_PACKAGES = ('MarketRowBehindWindmill-adult', 'LakeHyliaHousing-adult')


def build(romfs, work, progress=None):
    return run_generator.build(HERE, romfs, work, progress)


def describe_package(package, *, longshot):
    run_generator.describe_package(HERE, package, longshot=longshot)


class SetupProgress:
    """Keep the Windows console current while tools are quiet. Raw output goes to a log."""

    def __init__(self, stream):
        self.stream = stream
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.tick, daemon=True)
        self.phase = None
        self.started = None
        self.status = None

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.thread.join()

    def emit(self, event):
        print('HS_SETUP ' + json.dumps(event), file=self.stream, flush=True)

    def show(self, phase, text, percent=None):
        with self.lock:
            if self.phase != phase:
                self.phase = phase
                self.started = time.monotonic()
            self.status = {'type': 'progress', 'phase': phase, 'text': text, 'percent': percent}
            self.render()

    def render(self):
        if self.status is not None:
            self.emit(dict(self.status, seconds=int(time.monotonic() - self.started)))

    def tick(self):
        while not self.stop.wait(1):
            with self.lock:
                self.render()

    def notice(self, kind, text):
        with self.lock:
            self.emit({'type': kind, 'text': text})

    def complete(self, phase, text):
        with self.lock:
            self.emit({'type': 'complete', 'phase': phase, 'text': text,
                       'seconds': int(time.monotonic() - self.started)})
            self.status = None


def install(package, mods, *, keep_previous=True, standalone=False, output_name=PACKAGE_NAME):
    lock = mods / '.hylian-survivors-install.lock'
    try:
        handle = lock.open('x')
    except FileExistsError:
        raise ValueError(f'An install is already applying changes. If it has stopped, remove {lock} and retry.') from None

    saved = []
    backup = None
    destination = mods / output_name
    legacy = [] if standalone else [mods / name for name in LEGACY_PACKAGES]
    keep_backup = keep_previous
    try:
        targets = [destination, *legacy]
        for target in targets:
            if target.is_symlink() or target.is_junction() or (target.exists() and not target.is_dir()):
                raise ValueError(f'The destination must be a regular folder. Move {target} aside and retry.')

        previous = [target for target in targets if target.exists()]
        if previous:
            # Keep the first migration recoverable from any setup frontend.
            keep_backup = keep_backup or any(target in legacy for target in previous)
            if keep_backup:
                backups = mods / '.hylian-survivors-backups' if standalone else mods.parent / 'HylianSurvivors-backups'
                if backups.is_symlink() or backups.is_junction():
                    raise ValueError(f'The backup location must be a regular folder. Move {backups} aside and retry.')
                backups.mkdir(exist_ok=True)
                backup = Path(tempfile.mkdtemp(prefix='previous-', dir=backups))
                print(f'Saving previous installs in {backup}', flush=True)
            else:
                backup = Path(tempfile.mkdtemp(prefix='.hs-previous-', dir=mods))
                print(f'Replacing {destination}', flush=True)
            for target in previous:
                copy = backup / target.name
                target.rename(copy)
                saved.append((copy, target))

        package.rename(destination)
    except BaseException:
        for copy, target in reversed(saved):
            copy.rename(target)
        if backup is not None:
            backup.rmdir()
        raise
    else:
        if backup is not None and not keep_backup:
            try:
                shutil.rmtree(backup)
            except OSError:
                print(f'Could not delete the previous install in {backup}.', file=sys.stderr, flush=True)
    finally:
        handle.close()
        lock.unlink()


@contextmanager
def extraction_folder(path):
    """Own only a freshly created extraction directory, never a pre-existing one."""
    path.mkdir()
    try:
        yield path
    finally:
        try:
            shutil.rmtree(path)
        except OSError as error:
            print(f'Could not remove temporary RomFS at {path}: {error}', file=sys.stderr, flush=True)


def extract_nup(nup, builder, extraction, progress=None):
    print(f'Extracting your .nup into {extraction / "romfs"}', flush=True)
    command = [builder, 'extract-romfs', '--game', nup, '--out', extraction, '--output']
    if progress is None:
        run_build_step(builder, [*command, 'text'])
    else:
        run_build_step(builder, [*command, 'json'], on_line=lambda line: report_extraction(line, progress))
    romfs = extraction / 'romfs'
    if not romfs.is_dir():
        raise ValueError('Longshot did not create an extracted romfs folder.')
    return romfs


def report_extraction(line, progress):
    try:
        event = json.loads(line)
    except ValueError:
        return line  # Keep a readable error from a builder that could not start JSON output.
    if not isinstance(event, dict):
        return line
    kind = event.get('type')
    if kind == 'progress':
        fraction = event.get('fraction')
        # JSON may come from an older builder. Ignore unknown or invalid fields.
        if isinstance(fraction, (int, float)) and 0 <= fraction <= 1:
            progress.show('extract', 'Extracting RomFS from your game image', int(fraction * 100))
    elif kind == 'warning':
        progress.notice('warning', event.get('text') or 'Longshot reported a warning during extraction.')
    elif kind == 'error':
        return event.get('text') or 'Longshot could not extract the game image.'
    return None


def add_to_longshot_profile(builder, profile, package):
    # Let Longshot copy/register the file-only mod and update the profile's enabled list.
    command = [builder, '--profile', profile, '--output', 'text', 'mod']
    try:
        run_build_step(builder, [*command, 'add', package, '--replace'])
        # Replacing an existing import preserves its switch state, even if it was off.
        run_build_step(builder, [*command, 'enable', LONGSHOT_MOD_ID])
    except (OSError, ValueError) as error:
        raise ValueError(f'Could not install into the selected profile. {error} '
                         f'The finished mod is still in {package}. Use Add a folder on the Launcher Mods page.') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version='Hyrule Survivors Setup 4.3.1')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--romfs', type=Path, help='Complete, unmodified game romfs folder')
    source.add_argument('--nup', type=Path, help='Your own supported game .nup image')
    parser.add_argument('--longshot-builder', type=Path, help='Installed Longshot builder, required for --nup')
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument('--mods', type=Path, help=f'Mods folder where {PACKAGE_NAME} will be installed')
    destination.add_argument('--output-dir', type=Path, help=f'Existing folder in which to create {PACKAGE_NAME} only')
    parser.add_argument('--output-name', choices=(PACKAGE_NAME, *LONGSHOT_OUTPUT_NAMES), default=PACKAGE_NAME,
                        help='Folder name for --output-dir')
    parser.add_argument('--extract-dir', type=Path, help='New temporary folder beside the standalone mod, for --nup')
    parser.add_argument('--longshot-profile', type=Path, help='Also install the result into this Longshot profile')
    parser.add_argument('--setup-log', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--create-mods', action='store_true', help='Create the selected mods folder if needed')
    args = parser.parse_args()
    if args.setup_log is None:
        return run_installer(parser, args)
    with (args.setup_log.open('x', encoding='utf-8', buffering=1) as log,
          SetupProgress(sys.stdout) as progress, redirect_stdout(log), redirect_stderr(log)):
        try:
            run_installer(parser, args, progress)
        except Exception as error:
            traceback.print_exc()
            progress.notice('error', str(error))
            return 1


def run_installer(parser, args, progress=None):
    supplied_source = args.romfs or args.nup
    supplied_destination = args.mods or args.output_dir
    if (supplied_source is None) != (supplied_destination is None):
        parser.error('Supply --romfs or --nup together with --mods or --output-dir.')
    if (args.nup is None) != (args.longshot_builder is None):
        parser.error('Supply --longshot-builder with --nup only.')
    if args.create_mods and args.mods is None:
        parser.error('--create-mods requires --mods.')
    standalone = args.output_dir is not None
    if args.output_name != PACKAGE_NAME and not standalone:
        parser.error('--output-name requires --output-dir.')
    if args.extract_dir is not None and (not standalone or args.nup is None):
        parser.error('--extract-dir requires --nup and --output-dir.')
    profile = None
    if args.longshot_profile is not None:
        if not standalone or args.nup is None:
            parser.error('--longshot-profile requires --nup and --output-dir.')
        profile = filesystem_path(args.longshot_profile.resolve())
        if not (profile / 'profile.json').is_file():
            raise ValueError('The selected Longshot profile is missing profile.json.')
        profile_mods = profile / 'mods'
        if profile_mods.exists() and not profile_mods.is_dir():
            raise ValueError('The selected profile has a file named mods. Choose a different profile or move the file.')
    nup = builder = None
    extraction = None
    if supplied_source is None:
        installer = HERE.parent if HERE.name.casefold() == 'install-scripts' else HERE
        mods = installer.parent
        romfs = mods.parent / 'romfs'
        if mods.name.casefold() != 'mods' or not filesystem_path(romfs).is_dir():
            raise ValueError('Put the entire installer folder inside mods, next to the game romfs folder.')
    else:
        selected = supplied_source.resolve()
        mods = supplied_destination.resolve()
        if not filesystem_path(mods).is_dir() and (not args.create_mods or filesystem_path(mods).exists()):
            raise ValueError('Choose an existing output folder.')
        targets = (args.output_name,) if standalone else (PACKAGE_NAME, *LEGACY_PACKAGES)
        if any(selected.is_relative_to((mods / name).resolve()) for name in targets):
            raise ValueError('The selected game source is inside a folder this setup would replace. Move it first.')
        romfs = None
        if args.nup is not None:
            nup = filesystem_path(selected)
            builder = filesystem_path(args.longshot_builder.resolve())
            if selected.suffix.casefold() != '.nup' or not nup.is_file():
                raise ValueError('Choose an existing .nup image.')
            if not builder.is_file():
                raise ValueError('Choose an installed Longshot builder that supports extract-romfs.')
            if args.extract_dir is not None:
                # Resolve the parent, but don't follow or replace an existing target.
                folder = args.extract_dir
                if folder.parent.resolve() != mods or folder.name.casefold() == args.output_name.casefold():
                    raise ValueError('The temporary RomFS folder must be a new folder beside the mod.')
                extraction = filesystem_path(mods / folder.name)
        else:
            romfs = selected
            if mods.is_relative_to(romfs):
                raise ValueError('The output folder is inside the stock romfs. Choose a separate output folder.')
    display_mods = mods
    mods = filesystem_path(mods)
    if romfs is not None:
        romfs = filesystem_path(romfs)
        validate_romfs(romfs)
    if args.create_mods:
        mods.mkdir(exist_ok=True)
    # Stage on the destination volume so publication is a rename.
    with tempfile.TemporaryDirectory(prefix='.hs-build-', dir=mods) as temp:
        work = Path(temp)
        build_options = {'progress': progress} if progress else {}
        if nup is None:
            if progress:
                progress.show('build', 'Preparing files for the mod')
            print(f'Building {args.output_name} from your RomFS folder.', flush=True)
            package = build(romfs, work, **build_options)
        else:
            with extraction_folder(extraction or work / 'source') as folder:
                if progress:
                    progress.show('extract', 'Opening your game image', 0)
                    romfs = extract_nup(nup, builder, folder, progress)
                else:
                    romfs = extract_nup(nup, builder, folder)
                validate_romfs(romfs)
                if progress:
                    progress.complete('extract', 'RomFS extracted')
                    progress.show('build', 'Preparing files for the mod')
                print(f'Building {args.output_name} from the extracted RomFS.', flush=True)
                package = build(romfs, work, **build_options)
                if progress:
                    progress.show('build', 'Removing temporary RomFS')
        if progress:
            progress.show('build', 'Verifying and saving mod files')
        check_package(package)
        describe_package(package, longshot=(profile is not None or args.output_name in LONGSHOT_OUTPUT_NAMES))
        install(package, mods, keep_previous=args.mods is None, standalone=standalone, output_name=args.output_name)
    if progress:
        progress.complete('build', 'Mod built and verified')
    if profile is not None:
        if progress:
            progress.show('install', 'Copying and enabling the mod for your profile')
        add_to_longshot_profile(builder, profile, mods / args.output_name)
        if progress:
            progress.complete('install', 'Mod installed into Longshot')
    print(f'{"Created" if standalone else "Installed"} {display_mods / args.output_name}')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f'Installation failed. {error}', file=sys.stderr)
        sys.exit(1)
