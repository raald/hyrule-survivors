"""Package the manual patcher, offline walkthrough and fallback text guides."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from setup_common import DIST, MOD_SOURCE, SOURCE, stage_ainb, stage_source


PACKAGE = 'HyruleSurvivors-patch'
START_PAGE = 'START_HERE.html'
GUIDES = (
    '1_create_romfs_folder.txt',
    '2_patch_on_windows.txt',
    '2_patch_on_linux.txt',
    '2_patch_on_macos.txt',
    '3_install_finished_mod.txt',
)


def stage_guides(root):
    """Keep the HTML and text instructions together in the extracted folder."""
    version = json.loads((SOURCE / 'mod-info/mod.json').read_text(encoding='utf-8'))['version']
    page = (SOURCE / START_PAGE).read_text(encoding='utf-8')
    (root / START_PAGE).write_text(page.replace('{{MOD_VERSION}}', escape(version)), encoding='utf-8')
    for name in GUIDES:
        guide = (SOURCE / 'guides' / name).read_text(encoding='utf-8')
        heading = 'QUICK COMMANDS' if name.startswith('2_') else 'QUICK STEPS'
        if heading not in guide.splitlines()[:12]:
            raise ValueError(f'{name} needs a {heading} section near the top.')
        (root / name).write_text(guide, encoding='utf-8', newline='\r\n')


def build(output):
    output = output.resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('Choose a .zip filename for --out.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.patch-build-', dir=output.parent) as temp:
        work = Path(temp)
        root = work / PACKAGE
        tools = root / 'tools'
        tools.mkdir(parents=True)
        stage_guides(root)
        stage_source(tools, patch_only=True)
        stage_ainb(tools, work)
        shutil.copyfile(MOD_SOURCE.parent / 'LICENSE', tools / 'LICENSE')

        archive = work / output.name
        with ZipFile(archive, 'w', compression=ZIP_DEFLATED) as zipped:
            for path in sorted(root.rglob('*')):
                if not path.is_file():
                    continue
                if path != root / START_PAGE and path.name != 'LICENSE' and path.suffix not in {
                    '.py', '.typed', '.md', '.txt', '.json', '.toml', '.jpg', '.z',
                }:
                    raise ValueError(f'Unexpected file in patch ZIP - {path.relative_to(root)}')
                zipped.write(path, path.relative_to(work).as_posix())
        archive.replace(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DIST / f'{PACKAGE}.zip', help='Output ZIP path')
    try:
        print(f'Created {build(parser.parse_args().out)}')
    except (OSError, ValueError) as error:
        sys.exit(f'Patch ZIP build failed. {error}')
