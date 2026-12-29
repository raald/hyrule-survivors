"""Rebake only after editing the vectors. Preserve alpha for the board stencils."""
from pathlib import Path
import subprocess
import zlib


def bake(source, width, height=178, *, source_height=1080, stencil=False):
    png = subprocess.check_output(['inkscape', str(source), '--export-type=png',
                                   '-w', '1080', '-h', str(source_height), '-o', '-'])
    channels = 'rgba' if stencil else 'rgb'
    background = [] if stencil else ['-background', 'black', '-alpha', 'remove']
    pixels = subprocess.check_output(['convert', 'png:-', *background, '-resize', f'{width}x{height}!',
                                      '-depth', '8', channels + ':-'], input=png)
    if len(pixels) != height * width * len(channels):
        raise ValueError(f'Unexpected image dimensions for {source}')
    source.with_suffix('.' + channels + '.z').write_bytes(zlib.compress(pixels, 9))


if __name__ == '__main__':
    for name, width in [('Majora', 164), ('Twilight', 164), ('Diego', 188), ('Peaks', 188)]:
        bake(Path(__file__).with_name(name + '.svg'), width)
    bake(Path(__file__).with_name('Harbor.svg'), 384, 512, source_height=1440, stencil=True)
    bake(Path(__file__).with_name('Hall.svg'), 384, 316, source_height=889, stencil=True)
