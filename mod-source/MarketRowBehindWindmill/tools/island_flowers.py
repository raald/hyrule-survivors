"""Private petal colours for the Great Fairy Fountain rose."""
import struct

import bfres
import castle_cat
import sheik_textures

PROJECT = 'Land_GreatFairyFountain_Flower_A'
SOURCE = PROJECT + '_01'
PLACEMENT = 15739096261501947142
ALBEDO = 'Plant_GreatFairyFountain_Flower_A_Alb'
WHITE = 'HousingScenery_WhiteRose'
YELLOW = 'HousingScenery_YellowRose'
# Unique one-letter texture suffix, then RGB at the brightest petal.
COLORS = {WHITE: ('W', (255, 255, 255)), YELLOW: ('Y', (255, 209, 44))}


def recolor(data, name, color):
    """Retint pink BC1 endpoints, keeping the leaf green and the cutout mask."""
    info, fmt = sheik_textures.image_info(data, ALBEDO)
    levels, = struct.unpack_from('<Q', data, info + 0x70)
    start, = struct.unpack_from('<Q', data, levels)
    size, = struct.unpack_from('<I', data, info + 0x50)
    if fmt != 0x1a06 or size % 8 or not info < start < start + size <= len(data):
        raise ValueError('Expected the BC1 sRGB flower texture')
    result = bytearray(castle_cat.rename_albedo(data, name, ALBEDO))

    def dye(c):
        r, g, b = c >> 11, (c >> 5) & 63, c & 31
        if r * 2 <= g or b * 2 <= g:
            return c
        # The red channel carries the rose folds. Mix in some green to
        # distinguish highlights even where the original red saturated.
        light = min(1., .87 * r / 31 + .13 * g / 63 + .075)
        red, green, blue = (v * light / 255 for v in color)
        return round(red * 31) << 11 | round(green * 63) << 5 | round(blue * 31)

    for offset in range(start, start + size, 8):
        a, b, indices = struct.unpack_from('<HHI', data, offset)
        u, v = dye(a), dye(b)
        if (a > b) != (u > v):
            # BC1 uses endpoint order to select opaque vs. cutout mode.
            # Reverse the palette indices too, preserving transparent 3s.
            if u == v:
                indices = 0  # opaque block has become one solid colour
            else:
                u, v = v, u
                indices ^= 0x55555555 if a > b else (~(indices >> 1) & 0x55555555)
        struct.pack_into('<HHI', result, offset, u, v, indices)
    return bytes(result)


def install(maps, tables, resource, raw, scene_path, api):
    scene = scene_path('DeathMountainCrater_Adult', 'Dynamic')
    if not any(a['Hash'] == PLACEMENT and a['Gyaml'] == SOURCE for a in api.byml.loads(raw(scene))['Actors']):
        raise ValueError('Missing Great Fairy Fountain rose')
    source = f'Model/{PROJECT}.{SOURCE}.bfres.zs'
    texture = f'Tex/{ALBEDO}.bntx.zs'
    assets = {}
    for actor, (suffix, color) in COLORS.items():
        name = ALBEDO.replace('Flower_A', 'Petals_' + suffix)
        model = bfres.Fres(raw(source))
        rose = model.model()
        material, = rose.material_names
        rose.replace_albedo(material, ALBEDO, name)
        model.rename_model(actor)
        path, tex = f'Model/{PROJECT}.{actor}.bfres.zs', f'Tex/{name}.bntx.zs'
        maps[path] = model.build()
        maps[tex] = recolor(raw(texture), name, color)
        for key, donor in ((path, source), (tex, texture)):
            resource.need(key, max(resource.get(donor), len(maps[key])) + 65536)
        files, part = api.static_props.make(actor, SOURCE, None, tables, resource, raw, api,
                                            instance_headroom=8192, radii=dict(calc=35., display=65., load=95.))
        maps.update(files)
        castle_cat.bind_model(actor, actor, maps, tables, resource, api, project=PROJECT, source=SOURCE)
        assets[actor] = dict(part, source_scene=scene, source_hash=PLACEMENT, model_path=path, texture_path=tex)
    return assets
