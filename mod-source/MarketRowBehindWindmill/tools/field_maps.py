"""Install local maps. Repack edited PNGs as an artwork-only overlay with this CLI."""
import argparse
from math import ceil
from pathlib import Path
import struct
import zlib

import build_row as api
import adult_world
import field_scenes as fields
from castle_cat import rename_albedo
from sheik_textures import image_info, payload

MENU = 'Game/MapMenuInfo/MapMenuInfo.game__ui__MapMenuInfo.bgyml'
CAPTURE = 'Game/MapCaptureInfo/MapCaptureInfo.game__MapCaptureInfo.bgyml'
PARAMS = 'Banc/BancBasedResource/MapParam.byml.zs'
ALTERNATE = 'AoC1/'

FOLDER = 'UI/CustomTex/Map/Field/'
TEMPLATE = 'HyruleField_Adult_00'
# PNG stem, private texture, centre X/Z, vertical field span, entrance starts.
# Preserve the stock dictionary key length and final byte, including Mini_.
# Keep both southern bends on the shared sheet. Each scene draws its
# own arrow at its live outer gate, including on the alternate map.
PEAKS = ('DualityPeaks', 'TwinPeaks_Overlay_00', 46., 29.5, 336.)
FIELDS = {
    fields.SEA: ('MirageSea', 'MirageSea_Overlay_00', -33.5, -4.15, 600.,
                            ('PalmRidge', 'LakeArch', 'FromPalmIsland')),
    fields.DESERT: ('DesertProvince', 'SandDunes_Overlay_00', 0., 0., 840.,
                                 ('Dunes', 'FromDesertColossus', 'FromMirageDesert')),
    fields.SNOW: (*PEAKS, ('FountainTrail', None)),
    fields.ASH: (*PEAKS, (None, 'BurialWalk')),
}


def artwork():
    # Build each distinct map once, even when two scenes share a sheet.
    return tuple(dict.fromkeys((stem, name) for stem, name, *_ in FIELDS.values()))


# The world layout has a fixed set of pin types. Share geographical pins
# without replacing their field names, local views, visit flags or warp data.
REGIONS = {
    fields.SEA: 'GerudoValley_Adult',
    fields.DESERT: 'DesertColossus_Adult',
    fields.SNOW: 'ZoraFountain_Adult',
    fields.ASH: 'DeathMountainCrater_Adult',
}


def register(settings, marker, scene, raw):
    region = api.byml.loads(raw(adult_world.banc_path(REGIONS[scene])))
    location = f'Work/Location/{fields.label(scene)}.game__location__Location.gyml'
    settings.update(AreaIndex=region['AreaIndex'], BaseLocation=location,
                    WorldMapLocationType=region['WorldMapLocationType'])
    marker['Dynamic']['Location'] = fields.label(scene)
    return location


def blocks(width, height, stack):
    """Ounc ASTC 5x5. Offsets in the payload, in logical row-major order."""
    nx, ny = ceil(width / 5), ceil(height / 5)
    groups = ceil(nx / 4)
    for y in range(ny):
        slab, within = divmod(y, 8 * stack)
        for x in range(nx):
            group = (slab * groups + x // 4) * stack + within // 8
            yield group * 512 + (x & 2)*128 + (y & 4)*32 + (x & 1)*64 + (y & 3)*16


def encode(data, name, pixels, size):
    """Replace the entire image, clearing all alignment padding from the template."""
    import astc_encoder as ae

    donor = ('Mini_' if name.startswith('Mini_') else '') + TEMPLATE
    info, fmt = image_info(data, donor)
    width, height = struct.unpack_from('<II', data, info + 0x24)
    levels, = struct.unpack_from('<H', data, info + 0x16)
    if (size != (width, height) or len(pixels) != width*height*4 or levels != 1
            or data[0x20:0x24] != b'Ounc' or fmt != 0x2f06 or data[info+52] != 4):
        raise ValueError(f'Expected an Ounc {width} x {height} RGBA field image for {name}')
    start, length, _, _ = payload(data, donor)
    config = ae.ASTCConfig(ae.ASTCProfile.LDR_SRGB, 5, 5, 1, 35.)
    config.cw_a_weight = 2.
    ctx = ae.ASTCContext(config, threads=2)
    image = ae.ASTCImage(ae.ASTCType.U8, width, height, 1, pixels)
    linear = ctx.compress(image, ae.ASTCSwizzle.from_str('RGBA'))
    tiled = bytearray(length)
    for src, dst in zip(range(0, len(linear), 16), blocks(width, height, 16), strict=True):
        if dst + 16 > length:
            raise ValueError('Field image exceeds template')
        tiled[dst:dst+16] = linear[src:src+16]
    out = bytearray(rename_albedo(data, name, donor))
    out[start:start+length] = tiled
    return bytes(out)


def field_alias(data, name, alias):
    """Shorten the single BNTX key in place, keeping all image offsets."""
    source = name.encode('ascii')
    target = alias.encode('ascii')
    start, = struct.unpack_from('<I', data, 0x10)
    table, = struct.unpack_from('<Q', data, 0x38)
    if (not 0 < len(target) < len(source) or image_info(data, name)[1] != 0x2f06
            or data[start:start+len(source)+1] != source + b'\0'
            or struct.unpack_from('<H', data, start-2)[0] != len(source)
            or data[table:table+8] != b'_DIC\x01\0\0\0'
            or struct.unpack_from('<IIQ', data, table+24) != (4, 65536, start-2)):
        raise ValueError(f'Unexpected field texture layout for {name}')
    result = bytearray(data)
    struct.pack_into('<H', result, start-2, len(target))
    result[start:start+len(source)] = target.ljust(len(source), b'\0')
    # A single-key dictionary branches on the final byte's lowest set bit.
    bit = (target[-1] & -target[-1]).bit_length() - 1
    struct.pack_into('<I', result, table+24, bit)
    return bytes(result)


def variants(name, data):
    """The regional map loader can advance both field images from 00 to 01."""
    yield FOLDER + name + '.bntx.zs', data
    # The field loader requests the matched type's texture key at both ages.
    # The original floor-specific images live in Dungeon/ instead.
    aliases = {}
    for scene, key in fields.FIELD_ALIASES.items():
        source = FIELDS[scene][1]
        if aliases.setdefault(key, source) != source:
            raise ValueError(f'Conflicting artwork for field alias {key}')
    for key, source in aliases.items():
        if name in (source, 'Mini_' + source):
            alias = name.removesuffix(source) + key
            yield FOLDER + alias + '.bntx.zs', field_alias(data, name, alias)
    # The single-texture Ounc dictionary branches on the lowest set bit
    # of the name's final byte. '0' uses bit four, '1' uses bit zero.
    key = name.encode() + b'\0'
    offset = data.index(key)
    table = data.index(b'_DIC')
    if (not name.endswith('_00') or data.count(key) != 1
            or struct.unpack_from('<I', data, table+4)[0] != 1
            or struct.unpack_from('<IIQ', data, table+24) != (4, 65536, offset-2)):
        raise ValueError(f'Unexpected field texture dictionary for {name}')
    variant = bytearray(data)
    variant[offset+len(name)-1] = ord('1')
    struct.pack_into('<I', variant, table+24, 0)
    yield FOLDER + name[:-1] + '1.bntx.zs', bytes(variant)


def entrance_anchors(scene, entrances, ready):
    # Preserve the return IDs, but place arrows at the crossings (the
    # desert carpet is 330 m from its gate). One-way switches have no
    # matching start at their end of the mountain, so use the switch ID.
    import burnt_mountain as ash
    import character_talk
    import desert_passage
    import dusk_island
    import mansion_garden
    import sea_crossings as travel
    import flooded_wasteland as sea
    import snow_mountain as snow

    # Location is a LocationMsg/Location key. Match the Lake Hylia sign
    # on the sea bridge and the original spelling of HountedWasteland.
    exits = {
        # Use the original visit/message key so a crossing recorded before
        # the field map was added also reveals its destination.
        fields.SEA: ((travel.RING, 0, sea.LEGACY_NOWHERE),
                     (travel.BRIDGE, 180, 'LakeHylia'), (dusk_island.GO, 90, dusk_island.AREA)),
        fields.DESERT: ((travel.BEACH, 180, fields.label(fields.SEA)),
                        (desert_passage.TO_TEMPLE, 0, 'DesertColossus'),
                        (travel.PASS, 0, 'HountedWasteland')),
        # Native field arrows measure counterclockwise from north.
        fields.SNOW: ((snow.DESCEND, 90, 'ZoraFountain'), (ash.THAW, 0, fields.label(fields.ASH))),
        fields.ASH: ((ash.FREEZE, 90, fields.label(fields.SNOW)), (ash.TO_GARDEN, 270, mansion_garden.AREA)),
    }
    actors = [a for layer in ('Dynamic', 'Static')
              for a in api.byml.loads(ready(adult_world.scene_path(scene, layer)))['Actors']]
    starts = {a['Name']: a['Hash'] for a in actors if a['Gyaml'] == 'StartPos' and 'Name' in a}
    requests = {a['Dynamic']['RequestEventName']: a for a in actors
                if a['Gyaml'] == 'EventRequestActor' and 'RequestEventName' in a.get('Dynamic', {})}
    anchors = []
    for start, (flow, angle, location) in zip(entrances, exits[scene], strict=True):
        actor = requests[character_talk.event_name(flow)]
        anchor = starts[start] if start else actor['Hash']
        anchors.append(dict(IconRotate=angle, IconType=0, InstanceID=anchor, IsVisible=True,
                            Location=location, Trans=actor['Translate']))
    return anchors


def tables(stock, ready):
    """Preserve the original slot order, camera records and entrance references."""
    menu, capture, params = (api.byml.loads(stock(p)) for p in (MENU, CAPTURE, PARAMS))
    rows = menu['MapMenuParamArray']
    views = capture['MapCaptureParamArray']
    # Match the native field run. Rows after the dungeon block include
    # the special, minimap-disabled Ganon Castle entry. Insert paired
    # records together, retaining the relative order of all other maps.
    index = next(i for i, view in enumerate(views) if view.get('IsDungeon'))
    if rows[index]['LocationName'] != 'InsideTheDekuTree':
        raise ValueError('Unexpected field/dungeon boundary')
    for scene, key in fields.FIELD_ALIASES.items():
        donor, = (i for i, row in enumerate(rows) if row['LocationName'] == key)
        if (key not in scene or not views[donor].get('IsDungeon')
                or rows[donor]['TextureName'][:2] != [key, key]):
            raise ValueError(f'Unexpected dungeon map keys for {scene}')
    for scene, (_, name, x, z, height, entrances) in FIELDS.items():
        settings = api.byml.loads(ready(adult_world.banc_path(scene)))
        if scene in params or any(scene.startswith(row['LocationName']) for row in rows):
            raise ValueError(f'Map already registered for {scene}')
        rows.insert(index, dict(BancName=[scene, scene], Location=settings['BaseLocation'],
                                LocationName=fields.label(scene), WorldMapLocationType=settings['WorldMapLocationType'],
                                TextureName=[name, name, '']))
        # The game projects both views on the square minimap canvas.
        # The full artwork is its central 1440 px, at the same scale.
        view = dict(CameraPos=dict(X=x, Y=300., Z=z), Height=height * 2000 / 1440, IsDungeon=False,
                    CaptureParamData={'00': dict(MapCaptureParam=dict(Far=500., Near=0.))},
                    LightParamData={'00': {}})
        views.insert(index, view)
        index += 1
        params[scene] = dict(MapMode=0, EntranceAnchor=entrance_anchors(scene, entrances, ready))
    # Only alias the menu title. Dungeon capture paths, texture names,
    # entrance anchors and world types stay native.
    for dungeon, menu_key in fields.MENU_KEYS.items():
        shared, = (row for row in rows if row['LocationName'] == dungeon)
        shared['LocationName'] = menu_key
    from community_hall import LOCATION_AREAS

    files = {MENU: api.byml.dumps(menu), CAPTURE: api.byml.dumps(capture), PARAMS: api.byml.dumps(params)}
    # Master Quest ships complete, independent copies of both tables.
    # Preserve its alternate rooms, entrances and locations.
    for path, base in ((PARAMS, params), (LOCATION_AREAS, api.byml.loads(ready(LOCATION_AREAS)))):
        alternate = api.byml.loads(stock(ALTERNATE + path))
        for scene in FIELDS:
            alternate[scene] = base[scene]
        files[ALTERNATE + path] = api.byml.dumps(alternate)
    return files


def install(lake, resources, stock, dictionaries):
    maps = lake['maps']
    files = tables(stock, maps.__getitem__)
    for path, data in files.items():
        overhead = max(0, resources.get(path) - len(stock(path)))
        resources.need(path, len(data) + overhead + 65536)
    # Only the authored, tiled pixels ship with the generator. Use the
    # player's field sheet for the container, texture metadata and padding.
    art = Path(__file__).with_name('field_art')
    for prefix in ('', 'Mini_'):
        source = prefix + TEMPLATE
        template = FOLDER + source + '.bntx.zs'
        donor = stock(template)
        start, length, _, _ = payload(donor, source)
        for stem, name in artwork():
            pixels = zlib.decompress((art / f'{prefix}{stem}.astc.z').read_bytes())
            if len(pixels) != length or image_info(donor, source)[1] != 0x2f06:
                raise ValueError(f'Unexpected field texture layout for {prefix}{stem}')
            data = bytearray(rename_albedo(donor, prefix + name, source))
            data[start:start+length] = pixels
            for output, image in variants(prefix + name, bytes(data)):
                files[output] = image
                resources.need(output, max(resources.get(template), len(image)) + 8192)
    maps.update(files)
    lake['report']['field_maps'] = {scene: dict(region=REGIONS[scene], texture=name)
                                    for scene, (_, name, *_) in FIELDS.items()}
    for scene, key in fields.FIELD_ALIASES.items():
        lake['report']['field_maps'][scene]['field_alias'] = key


def build(romfs, png, out):
    """Export both progression variants of each map and minimap."""
    from PIL import Image

    if out.exists() and any(out.iterdir()):
        raise ValueError('Use an empty output directory separate from the installed mod')
    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    files = {}
    for prefix in ('', 'Mini_'):
        template = FOLDER + prefix + TEMPLATE + '.bntx.zs'
        base = api.zsmod.unzs((romfs / template).read_bytes(), dictionaries)[0]
        for stem, texture in artwork():
            name = prefix + texture
            with Image.open(png / (prefix + stem + '.png')) as image:
                files.update(variants(name, encode(base, name, image.convert('RGBA').tobytes(), image.size)))
    api.write_romfs(out, files, dictionaries)


def preview(ready, selected):
    """Build a separate test overlay for selected fields. Never install it by default.

    Local views select the first registered field for a given world pin.
    The original field at each borrowed pin loses its local view in this
    overlay. Keep the primary build and all existing warps independent.
    """
    menu, capture = (api.byml.loads(ready(path)) for path in (MENU, CAPTURE))
    rows, views = menu['MapMenuParamArray'], capture['MapCaptureParamArray']
    for area, (label, texture, *_) in FIELDS.items():
        if label not in selected:
            continue
        donor, = (i for i, row in enumerate(rows) if REGIONS[area] in row['BancName'])
        index, = (i for i, row in enumerate(rows) if area in row['BancName'])
        if rows[donor]['WorldMapLocationType'] != rows[index]['WorldMapLocationType']:
            raise ValueError(f'Unexpected regional assignment for {area}')
        for table in (rows, views):
            table[donor], table[index] = table[index], table[donor]
        if area == fields.DESERT:
            rows[donor]['TextureName'][2] = texture

    data = {MENU: menu, CAPTURE: capture}
    files = {path: api.byml.dumps(table) for path, table in data.items()}
    budgets = api.fmt.ResourceTable(ready(api.fmt.RESTBL))
    for path, binary in files.items():
        if budgets.get(path) <= len(binary):
            raise ValueError(f'Insufficient map budget for {path}')
    return files


def write_preview(romfs, out, selected):
    base = api.REPO / adult_world.SNAPSHOT_PATH / 'romfs'
    if out.exists() and any(out.iterdir()):
        raise ValueError('Use an empty output directory separate from the installed mod')
    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')

    def ready(path):
        return api.zsmod.unzs((base / path).read_bytes(), dictionaries)[0]

    for area, (label, *_) in FIELDS.items():
        if label in selected:
            print(f'{label} temporarily replaces the local map for {REGIONS[area].split("_")[0]}')
    api.write_romfs(out, preview(ready, selected), dictionaries)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, default=api.REPO / 'lookup-src/romfs')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--png', type=Path)
    mode.add_argument('--preview', nargs='+', choices=[stem for stem, _ in artwork()],
                      help='Separate playtest overlay. Temporarily displaces the shared original maps.')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.preview:
        write_preview(args.romfs, args.out, args.preview)
    else:
        build(args.romfs, args.png, args.out)
