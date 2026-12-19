"""Garment material tints and helpers for reading the other custom actors' textures."""
import struct

import sheik_outfit_model as suit


# Linear shader inputs. These are the original 3.0.3 Sheik swatches.
VARIANTS = {suit.NAME + '_Goron': (1., .005, .36), suit.NAME + '_Zora': (.005, .95, 1.)}
TRIM = {suit.NAME + '_Goron': (.258183, .005182, .023153), suit.NAME + '_Zora': (.008568, .031896, .258183)}
LEATHER = {suit.NAME + '_Goron': (.85, .018, .055), suit.NAME + '_Zora': (.025, .14, .95)}
METAL = {suit.NAME + '_Goron': (1., .055, .09), suit.NAME + '_Zora': LEATHER[suit.NAME + '_Zora']}
DRESSES = {suit.DUEL_NAME + '_Goron': (1., .045, .025), suit.DUEL_NAME + '_Zora': (.025, .32, 1.)}
DRESS_MATERIALS = ('Mt_Cloth', 'Mt_Cloth_Velvet', 'Mt_Petticoat', 'Mt_Satin')
ASTC = ((4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (8, 5), (8, 6),
        (8, 8), (10, 5), (10, 6), (10, 8), (10, 10), (12, 10), (12, 12))


def outfits(sheik, zelda):
    """Reuse the fitted Sheik fabric shader without generating any textures."""
    donor = suit.model_from(sheik, suit.NAME)
    for name, color in VARIANTS.items():
        colors = {'Mt_Body': color, 'Mt_Leather': LEATHER[name], 'Mt_Metal': METAL[name]}
        yield name, suit.tint_cloth(sheik, suit.NAME, name, colors, donor, trim=TRIM[name])
    for name, color in DRESSES.items():
        yield name, suit.tint_cloth(zelda, suit.DUEL_NAME, name, dict.fromkeys(DRESS_MATERIALS, color), donor)


def image_info(data, name):
    """Find the single image record via the BNTX texture pointer table."""
    if data[:4] != b'BNTX' or struct.unpack_from('<I', data, 0x24)[0] != 1:
        raise ValueError(f'Expected a single texture for {name}')
    table, = struct.unpack_from('<Q', data, 0x28)
    info, = struct.unpack_from('<Q', data, table)
    if data[info:info + 4] != b'BRTI':
        raise ValueError(f'Expected BRTI for {name}')
    pos = struct.unpack_from('<Q', data, info + 0x60)[0] + 2
    if data[pos:pos + len(name) + 1] != name.encode() + b'\0':
        raise ValueError(f'Expected {name} in the texture name table')
    fmt, = struct.unpack_from('<I', data, info + 0x1c)
    return info, fmt


def payload(data, name):
    """Validate the albedo format and bound the complete mip chain."""
    info, fmt = image_info(data, name)
    if data[info + 0x58:info + 0x5b] != bytes((2, 3, 4)):
        raise ValueError(f'Unexpected RGB mapping for {name}')
    if not 0x2d <= fmt >> 8 <= 0x3a or fmt & 255 not in (1, 6):
        raise ValueError(f'Expected an ASTC albedo for {name}, got {fmt:#x}')
    levels, = struct.unpack_from('<Q', data, info + 0x70)
    start, = struct.unpack_from('<Q', data, levels)
    size, = struct.unpack_from('<I', data, info + 0x50)
    reloc, = struct.unpack_from('<I', data, 0x18)
    if not (info < start < start + size <= reloc and data[reloc:reloc + 4] == b'_RLT' and size % 16 == 0):
        raise ValueError(f'Invalid ASTC payload for {name}')
    return start, size, ASTC[(fmt >> 8) - 0x2d], (fmt & 255) == 6
