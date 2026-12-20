"""Build an offline Hyrule Survivors setup executable for x64 Windows."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from setup_common import DIST, SOURCE, install_wheels, stage_ainb, stage_source, unpack

PYTHON_VERSION = '3.13.16'
PYTHON_ABI = 'cp313'
PYTHON_SHA256 = '97dae5274cc54867065e8d5a3226e48c35017ed332a0fdb0e27d5b5821961297'
WHEEL_SHA256 = {
    'archspec-0.2.9-py3-none-any.whl': '67351c3a1284f965d3c610ba0c1f793718c207ecb9b071779090372eb2884c6c',
    'astc_encoder_py-0.1.12-cp37-abi3-win_amd64.whl': 'a45d375fc6b0ff2cd3d772aab3eef19a6b7f3e067306e11fab37820ea9576121',
    'evfl-1.3.0-py3-none-any.whl': 'bcf1d7b86f7c2bbf23e06e2cccc3482fce5a714786e6e7ee416c8cc2f53e9097',
    'mmh3-5.3.1-cp313-cp313-win_amd64.whl': '6759c43a90729a963ab5503779e07cd000c372ebd2d80196f78da2bf2d4101f1',
    'zstandard-0.25.0-cp313-cp313-win_amd64.whl': '1f830a0dac88719af0ae43b8b2d6aef487d437036468ef3c2ea59c51f9d55fd5',
}


def create_bundle(work):
    payload = work / 'payload'
    payload.mkdir()
    stage_source(payload)
    stage_ainb(payload, work)

    print('Fetching the portable Windows Python runtime.', flush=True)
    runtime = payload / 'python'
    url = f'https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip'
    unpack(url, PYTHON_SHA256, runtime)
    locations = runtime / f'python{PYTHON_ABI.removeprefix("cp")}._pth'
    with locations.open('a', encoding='utf-8') as paths:
        paths.write('\nLib/site-packages\n')
    install_wheels(payload / 'requirements.txt', runtime / 'Lib' / 'site-packages',
                   abi=PYTHON_ABI, platforms=('win_amd64',), wheel_hashes=WHEEL_SHA256)

    bundle = work / 'HylianSurvivors.zip'
    with ZipFile(bundle, 'w', compression=ZIP_DEFLATED) as archive:
        for path in sorted(payload.rglob('*')):
            if path.is_file():
                if path.suffix.lower() in {'.cmd', '.bat', '.ps1', '.nup', '.bfres', '.bntx', '.zs', '.ainb', '.bfevfl'}:
                    raise ValueError(f'Unexpected file in Windows payload: {path.relative_to(payload)}')
                archive.write(path, path.relative_to(payload))
    return bundle


def compile_launcher(compiler, bundle, output):
    digest = bundle.with_suffix('.zip.sha256')
    digest.write_bytes(hashlib.sha256(bundle.read_bytes()).digest())
    subprocess.run([
        compiler, '/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/codepage:65001',
        '/reference:System.Core.dll', '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll',
        '/reference:System.IO.Compression.FileSystem.dll', '/reference:System.Web.Extensions.dll',
        f'/resource:{bundle},HylianSurvivors.zip',
        f'/resource:{digest},HylianSurvivors.zip.sha256', f'/out:{output}',
        *(SOURCE / name for name in ('Setup.cs', 'SetupPlan.cs', 'SetupRunner.cs')),
    ], check=True)


def certificate_thumbprint(value):
    thumbprint = ''.join(value.split()).upper()
    if not re.fullmatch('[0-9A-F]{40}', thumbprint):
        raise argparse.ArgumentTypeError('Expected the 40 hex digits of a code-signing certificate thumbprint.')
    return thumbprint


def build_executable(compiler, output, *, signtool=None, sign_cert=None):
    if (signtool is None) != (sign_cert is None):
        raise ValueError('Signing requires both --signtool and --sign-cert.')
    if signtool is not None and not (signtool.is_absolute() and signtool.is_file()
                                     and signtool.name.lower() == 'signtool.exe'):
        raise ValueError('Provide the full path to signtool.exe from the Windows SDK.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.installer-build-') as directory:
        work = Path(directory)
        bundle = create_bundle(work)
        staged = work / output.name
        compile_launcher(compiler, bundle, staged)
        if signtool is not None:
            # /sha1 selects the certificate in CurrentUser\My. Both digests use SHA-256.
            subprocess.run([signtool, 'sign', '/sha1', sign_cert, '/fd', 'SHA256',
                            '/tr', 'http://timestamp.digicert.com', '/td', 'SHA256',
                            '/d', 'Hyrule Survivors Setup', staged], check=True)
            subprocess.run([signtool, 'verify', '/pa', '/all', '/tw', '/v', staged], check=True)
        checksum = hashlib.sha256(staged.read_bytes()).hexdigest()
        staged.replace(output)
    status = 'Verified Authenticode signature' if signtool else 'Unsigned build'
    print(f'{status}  {output}\nSHA-256  {checksum}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DIST / 'HylianSurvivors-Setup.exe',
                        help='Where to save the setup executable')
    parser.add_argument('--sign-cert', type=certificate_thumbprint, metavar='THUMBPRINT',
                        help='Sign using a code-signing certificate in the current Windows user store')
    parser.add_argument('--signtool', type=Path, help='Full path to Windows SDK signtool.exe for signing')
    args = parser.parse_args()
    if os.name != 'nt':
        parser.error('Run this builder on Windows.')
    compiler = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
    if not compiler.is_file():
        parser.error('The Windows .NET Framework C# compiler was not found.')
    output = args.out.absolute()
    if output.suffix.lower() != '.exe':
        parser.error('Choose an .exe filename for --out.')
    build_executable(compiler, output, signtool=args.signtool, sign_cert=args.sign_cert)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f'Setup build failed. {error}')
