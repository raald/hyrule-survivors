"""Build Sheik and adult Zelda garment albedos from the player’s own textures."""
from functools import lru_cache
import os
import struct

from castle_cat import rename_albedo
import sheik_outfit_model as suit


# (reference brightness, Goron, Zora) in sRGB bytes. The cap, scarf,
# shoulder trim and metal all keep the original model's texture bindings.
PALETTE = {
    'Body':    (70, (137, 39, 45), (31, 84, 127)),
    'Leather': (74, ( 94, 32, 39), (28, 65,  96)),
}
VARIANTS = {suit.NAME + '_Goron': 'SG', suit.NAME + '_Zora': 'SZ'}
DRESSES = {suit.DUEL_NAME + '_Goron': 'ZG', suit.DUEL_NAME + '_Zora': 'ZZ'}
DRESS_MATERIALS = {'Cloth': ('Mt_Cloth', 'Mt_Cloth_Velvet', 'Mt_Petticoat'), 'Satin': ('Mt_Satin',)}
ASTC = ((4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (8, 5), (8, 6),
        (8, 8), (10, 5), (10, 6), (10, 8), (10, 10), (12, 10), (12, 12))


def albedo(part, variant=None):
    if part in DRESS_MATERIALS:
        tag = 'WU' if variant is None else DRESSES[variant]
        return f'Mt_{part}_Npc_Hylia_{tag}_Zelda_Adult_Alb'
    tag = 'WU' if variant is None else VARIANTS[variant]
    return f'Mt_{part}_Npc_Hylia_{tag}_Sheik_Alb'


def texture_path(part, variant=None):
    return f'Tex/{albedo(part, variant)}.bntx.zs'


def swatch(part, variant):
    middle, red, blue = PALETTE[part]
    return middle, red if VARIANTS[variant] == 'SG' else blue


def fallback_colors(variant):
    """The fallback shader takes linear RGB instead of texture bytes."""
    def linear(channel):
        x = channel / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4

    return {'Mt_' + part: tuple(map(linear, swatch(part, variant)[1])) for part in PALETTE}


def color_map(part, variant):
    """Keep the original folds and glints, protect the red crest and warm details."""
    middle, target = swatch(part, variant)

    def shade(value, channel):
        if value <= middle:
            return round(channel * (value / middle) ** .86)
        t = (value - middle) / (255 - middle)
        return round(channel + (255 - channel) * t ** 1.45)

    ramp = [bytes(shade(i, c) for c in target) for i in range(256)]

    @lru_cache(maxsize=65536)
    def color(r, g, b):
        # Leave red cords, the eye, its ivory backing and brown straps alone.
        if b <= r:
            return bytes((r, g, b))
        # The indigo panels have a wider blue/green separation than the
        # charcoal insets. Give both suits the same midnight blue underlayer.
        if part == 'Body':
            amount = (b - g - 4) / 6
            base = (round(.75 * r), round(.86 * g), min(255, round(1.2 * b)))
        else:
            amount = (b - r) / 10
            base = (r, g, b)
        if amount <= 0:
            return bytes(base)
        dyed = ramp[max(r, g, b)]
        if amount >= 1:
            return dyed
        return bytes(round(a + (c - a) * amount) for a, c in zip(base, dyed))

    return color


def dress_color(variant):
    """Dye the rose velvet and lavender satin, retaining ivory panels and gold thread."""
    # The two albedos share the same colours. Map the darker velvet to
    # saturated tunic colours and the lighter silk to their pastel highlights.
    dark, light = (((146, 36, 34), (215, 120, 97)) if DRESSES[variant] == 'ZG'
                   else ((28, 83, 145), (94, 163, 205)))

    @lru_cache(maxsize=65536)
    def color(r, g, b):
        amount = min(1., (b - g - 2) / 13., (r - g - 1) / 12.)
        if amount <= 0:
            return bytes((r, g, b))
        blend = min(1., max(0., (g - 65) / 60.))
        # Keep folds and embroidery visible even on the deepest shadows.
        brightness = (.42 * r + .38 * g + .20 * b) / (94 + 50 * blend)
        return bytes(max(0, min(255, round(src + amount * (((1 - blend) * lo + blend * hi)
                                                           * brightness - src))))
                     for src, lo, hi in zip((r, g, b), dark, light))

    return color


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


def recolor(data, part):
    dress = part in DRESS_MATERIALS
    variants = ((variant, albedo(part, variant), dress_color(variant) if dress else color_map(part, variant))
                for variant in (DRESSES if dress else VARIANTS))
    yield from recolor_astc(data, albedo(part), variants)


def recolor_astc(data, name, variants):
    # As in snaildev99's OoT Character Select, each ASTC block is independent.
    # Decode a temporary grid in physical order, including all mip levels.
    # Repacking in that same order preserves the console's tiled layout.
    import astc_encoder as ae

    start, size, (bw, bh), srgb = payload(data, name)
    count = size // 16
    cols = min(128, count)
    rows = (count + cols - 1) // cols
    width, height = cols * bw, rows * bh
    blocks = data[start:start + size].ljust(rows * cols * 16, b'\0')
    profile = ae.ASTCProfile.LDR_SRGB if srgb else ae.ASTCProfile.LDR
    config = ae.ASTCConfig(profile, bw, bh, 1, 80.)
    config.cw_a_weight = 2.
    ctx = ae.ASTCContext(config, threads=min(8, os.cpu_count() or 1))
    swizzle = ae.ASTCSwizzle.from_str('RGBA')
    original = ctx.decompress(blocks, ae.ASTCImage(ae.ASTCType.U8, width, height), swizzle).data

    for variant, target, color in variants:
        pixels = bytearray(original)
        for i, (r, g, b) in enumerate(struct.iter_unpack('BBBx', original)):
            pixels[i * 4:i * 4 + 3] = color(r, g, b)
        color.cache_clear()
        encoded = ctx.compress(ae.ASTCImage(ae.ASTCType.U8, width, height, 1, bytes(pixels)), swizzle)
        result = bytearray(rename_albedo(data, target, name))
        # Keep padding and protected blocks byte-for-byte, avoiding a second
        # lossy pass over areas such as the crest.
        for block in range(count):
            offset = block * 16
            if blocks[offset:offset + 16] == bytes(16):
                continue
            y, x = divmod(block, cols)
            first = (y * bh * width + x * bw) * 4
            if any(original[j:j + bw * 4] != pixels[j:j + bw * 4]
                   for j in range(first, first + bh * width * 4, width * 4)):
                result[start + offset:start + offset + 16] = encoded[offset:offset + 16]
        yield variant, bytes(result)


def sources(raw, garments=PALETTE):
    """Require a complete set of garment textures before starting the encoder."""
    parts = {}
    for part in garments:
        source = texture_path(part)
        try:
            texture = raw(source)
        except FileNotFoundError:
            try:
                texture = raw(source.removesuffix('.zs'))
            except FileNotFoundError:
                continue
        parts[part] = texture
    missing = [texture_path(p) for p in garments if p not in parts]
    if missing and (parts or garments is DRESS_MATERIALS):
        owner = 'Zelda' if garments is DRESS_MATERIALS else 'Sheik'
        raise FileNotFoundError(f'Incomplete {owner} textures. Select a full RomFS containing {", ".join(missing)}.')
    return parts


def install(normal, raw, output, resources, *, dress=False):
    """Build both private sets once. Never edit an NPC or Normal texture."""
    parts = sources(raw, DRESS_MATERIALS if dress else PALETTE)
    if not parts:
        # The lightweight reference checkout can omit Sheik's entire Tex set.
        print("Sheik albedos unavailable. Using shader tints for the suit and leather.", flush=True)
        return {name: suit.tint_cloth(normal, suit.NAME, name, fallback_colors(name), None) for name in VARIANTS}

    for part, texture in parts.items():
        for variant, data in recolor(texture, part):
            path = texture_path(part, variant)
            output[path] = data
            resources.need(path, max(resources.get(texture_path(part)), len(data)) + 8192)

    # Keep the original shaders and the shared fabric and armor textures.
    models = {}
    for variant in (DRESSES if dress else VARIANTS):
        model = suit.model_from(normal, suit.DUEL_NAME if dress else suit.NAME)
        for part in parts:
            for material in DRESS_MATERIALS[part] if dress else ('Mt_' + part,):
                model.replace_albedo(material, albedo(part), albedo(part, variant))
        suit.rename_costume(model.f, variant)
        models[variant] = model.f.build()
    return models
