"""Export the builders and their inputs without any generated RomFS or Longshot output."""

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from setup_common import DIST, GALLERY, MOD_SOURCE


ROOT = MOD_SOURCE.parent
ROW = 'mod-source/MarketRowBehindWindmill'
LAKE = 'mod-source/LakeHyliaHousing'
TEMPLATES = 'installers/templates'
ART = f'{ROW}/tools/sail_art'
IMAGES = {f'{TEMPLATES}/mod-info/preview.jpg', f'{TEMPLATES}/hylian-survivors-setup.png'}
IMAGES.update(f'installers/gallery/{name}' for name in GALLERY)
STENCILS = {f'{ART}/{name}.rgb.z' for name in ('Diego', 'Majora', 'Twilight', 'Peaks')} | {
    f'{ART}/{name}.rgba.z' for name in ('Hall', 'Harbor')} | {
    f'{ROW}/tools/field_art/{prefix}{stem}.astc.z' for prefix in ('', 'Mini_')
    for stem in ('MirageSea', 'DesertProvince', 'DualityPeaks')}


def sources(root):
    # Never walk the release tree recursively. A checkout can also contain
    # dumps, test builds, extracted-assets, a virtual environment and caches.
    fixed = {
        '.gitignore', 'BUILDING.md', 'LICENSE', 'README.md', f'{ROW}/row.json', f'{LAKE}/housing.json',
        f'{ROW}/requirements.txt', f'{LAKE}/requirements.txt', f'{ROW}/tools/BFRES-LICENSE.txt',
        f'{LAKE}/tools/vendor/LICENSE', f'{LAKE}/tools/vendor/ORIGIN.md',
        f'{TEMPLATES}/mod-info/mod.json', f'{TEMPLATES}/mod-info/mod.toml', f'{TEMPLATES}/mod-info/README.md',
        f'{TEMPLATES}/build-assets.json', f'{TEMPLATES}/requirements.txt', f'{TEMPLATES}/README-win.md',
        f'{TEMPLATES}/START_HERE.html', *IMAGES, *STENCILS,
    }
    patterns = [
        'installers/*.py', f'{ROW}/tools/*.py', f'{LAKE}/tools/*.py', f'{LAKE}/tools/vendor/*.py',
        f'{ART}/bake.py', f'{ART}/*.svg', f'{ROW}/tools/princess_plan_text/*.json',
        f'{TEMPLATES}/guides/*.txt',
        *(f'{TEMPLATES}/*.{ext}' for ext in ('cmd', 'cs', 'ps1', 'py', 'swift')),
    ]
    names = fixed | {p.relative_to(root).as_posix() for pattern in patterns for p in root.glob(pattern)}
    for name in sorted(names):
        path = root / name
        if not path.is_file() or path.resolve() != path or path.is_symlink():
            raise ValueError(f'Expected a regular source file at {name}.')
        data = path.read_bytes()
        if name not in IMAGES and name not in STENCILS:
            data.decode('utf-8')
            if b'\0' in data:
                raise ValueError(f'Unexpected binary data in {name}.')
        if name == '.gitignore' and b'/longshot/' not in data.splitlines():
            # A local rebuild in a source-only Git checkout stays local.
            data += b'\n# Local Longshot outputs\n/longshot/\n'
        yield name, data


def build(output, root=ROOT):
    if output.suffix.lower() != '.zip':
        raise ValueError('Choose a .zip filename for --out.')
    version = json.loads((root / TEMPLATES / 'mod-info/mod.json').read_text(encoding='utf-8'))['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Expected a three-part version.')
    prefix = f'The-Light-Between-Ages-{version}/'
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        archive = Path(temp) / 'source.zip'
        with ZipFile(archive, 'w', compression=ZIP_DEFLATED) as package:
            for name, data in sources(root):
                package.writestr(prefix + name, data)
        archive.replace(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DIST / 'The-Light-Between-Ages-source.zip')
    try:
        print(f'Created {build(parser.parse_args().out)}')
    except (OSError, ValueError) as error:
        sys.exit(f'Source ZIP build failed. {error}')
