"""Build and verify a local mod folder from a player's own RomFS."""
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import runpy
import shutil
import subprocess
import sys


PACKAGE_NAME = 'HylianSurvivors'
REGISTRY_FILES = (
    'RSDB/ActorInfo.Product.111.rstbl.byml.zs',
    'RSDB/GameActorInfo.Product.111.rstbl.byml.zs',
    'System/Resource/ResourceSizeTable.Product.111.Nin_Ounce_NVN2.rsizetable.zs',
)
REQUIRED_ROMFS = ('Pack/ZsDic.pack.zs', 'GameData/GameDataList.Product.110.byml.zs', *REGISTRY_FILES)


def stock_event(romfs, name):
    for suffix in ('.bfevfl.zs', '.bfevfl'):
        path = romfs / 'Event' / 'EventFlow' / (name + suffix)
        if path.is_file():
            return path
    raise ValueError(f'Missing {name} in Event/EventFlow. Select the complete, unmodified game romfs.')


def filesystem_path(path):
    """Use extended Win32 paths for resolved Windows filesystem locations."""
    if not isinstance(path, PureWindowsPath):
        return path
    text = str(path)
    if text.startswith(('\\\\?\\', '\\\\.\\')):
        return path
    if text.startswith('\\\\'):
        return type(path)('\\\\?\\UNC\\' + text[2:])
    return type(path)('\\\\?\\' + text)


def run_build_step(script, command, *, on_line=None, **options):
    print(f'Running {script.name}', flush=True)
    detail = ''
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf-8', errors='replace', **options) as process:
        for line in process.stdout:
            print(line, end='', flush=True)
            if line.strip():
                detail = (on_line(line.strip()) or detail) if on_line else line.strip()
        code = process.wait()
    if code:
        message = f'{script.name} failed with exit code {code}.'
        raise ValueError(f'{message} {detail}' if detail else message)


def check_build_assets(payload):
    manifest = payload / 'build-assets.json'
    if not manifest.is_file():
        raise ValueError('The package is missing build-assets.json. Extract the entire download again.')
    for name in json.loads(manifest.read_text(encoding='utf-8')):
        if not (payload / name).is_file():
            raise ValueError(f'The package is missing {name}. Extract the entire download again.')


def build(payload, romfs, work, progress=None, *, libraries=None):
    check_build_assets(payload)
    warp = stock_event(romfs, 'WarpEvent')
    stock_event(romfs, 'Dm_SY_Ocarina')
    stock_event(romfs, 'Dm_SY_GetInEvent')
    source = work / 'mod-source'
    shutil.copytree(payload / 'mod-source', source)
    row = source / 'MarketRowBehindWindmill' / 'tools'
    lake = source / 'LakeHyliaHousing' / 'tools'
    for folder in (row, lake):
        (folder / 'assets').mkdir()

    # Load the complete pinned AINB source, including its expression compiler.
    paths = (payload / 'third-party' / 'AINB', row, lake)
    env = dict(os.environ, PYTHONPATH=str(libraries) if libraries else '', PYTHONNOUSERSITE='1', PYTHONHASHSEED='0',
               TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    out = work / 'built'
    steps = (
        (row / 'elevator_ai.py', '--compile'),
        (row / 'character_idle.py',),
        (row / 'character_patrol.py',),
        (row / 'character_talk.py',),
        (row / 'fairy_waystone.py',),
        (lake / 'lake_talk.py',),
        (row / 'lake_cucco_companion.py', '--romfs', romfs),
        (row / 'carpenter_prototype.py', '--romfs', romfs),
        (row / 'farore_well_flow.py', '--romfs', romfs, '--warp', warp),
        # The encounter compiler reads the generated warp flow and supplies the boss templates.
        (row / 'encounters.py', '--romfs', romfs),
        (row / 'castle_models.py', '--romfs', romfs),
        (row / 'adult_world.py', '--romfs', romfs, '--out', out, '--require-lakeside-song'),
    )
    for index, (script, *args) in enumerate(steps):
        if progress and index in (0, 7, 11):
            progress.show('build', {
                0: 'Preparing character and dialogue assets',
                7: 'Building quests and encounters',
                11: 'Assembling mod files',
            }[index])
        command = [sys.executable, '-X', 'utf8', '-B', '-u', payload / 'run_generator.py', *paths, script, *args]
        # Windows can use extended paths in the absolute arguments without
        # requiring CreateProcess to adopt a potentially long current directory.
        run_build_step(script, command, cwd=None if os.name == 'nt' else work, env=env, creationflags=creationflags)
    return out / PACKAGE_NAME


def check_package(package):
    report = json.loads((package / 'BUILD.json').read_text(encoding='utf-8'))
    if report.get('package') != PACKAGE_NAME:
        raise ValueError(f'The build did not produce {PACKAGE_NAME}')
    romfs = package / 'romfs'
    files = {p.relative_to(romfs).as_posix() for p in romfs.rglob('*') if p.is_file()}
    expected = set(report['outputs'])
    if not files:
        raise ValueError(f'The build produced no ROMFS files for {PACKAGE_NAME}')
    if files != expected:
        missing, unexpected = expected - files, files - expected
        sample = min(missing or unexpected)
        raise ValueError(f'Build output is incomplete for {PACKAGE_NAME} '
                         f'({len(missing)} missing, {len(unexpected)} unexpected). Check {sample}.')
    for path in REGISTRY_FILES:
        if path not in files or hashlib.sha256((romfs / path).read_bytes()).hexdigest() != report['shared_registry_sha256'].get(path):
            raise ValueError(f'Build registry failed verification: {path}')


def validate_romfs(romfs):
    for path in REQUIRED_ROMFS:
        if not (romfs / path).is_file():
            raise ValueError(f'Missing {path}. Select the complete, unmodified game with Product.111 actor tables.')
    for name in ('WarpEvent', 'Dm_SY_Ocarina', 'Dm_SY_GetInEvent'):
        stock_event(romfs, name)


def describe_package(payload, package, *, longshot):
    # Keep display metadata outside RomFS. Longshot 4 uses TOML; older tools use JSON.
    for name in ('README.md', 'preview.jpg', 'mod.toml' if longshot else 'mod.json'):
        shutil.copyfile(payload / 'mod-info' / name, package / name)


if __name__ == '__main__':
    # Embeddable Python uses a ._pth file and ignores PYTHONPATH.
    sys.path[:0] = sys.argv[1:4]
    sys.argv = sys.argv[4:]
    runpy.run_path(sys.argv[0], run_name='__main__')
