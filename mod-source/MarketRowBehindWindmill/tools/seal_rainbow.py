"""A collision-free, tapered version of the native Ganon's Castle bridge effect."""
import math
from struct import pack, pack_into, unpack_from
from zlib import crc32

from combat_xlink import BankEdit
from garden_organ import append_user
import sea_markers as effects

SOURCE = 'Obj_GanonCastle_Bridge_A_01'
RUNTIME = 'Obj_GanonCastle_Bridge_00'
ACTOR = 'EftLoc_DesertSeal_Stream_00'
STREAM = 'Obj_DesertSeal_Rainbow_00'
MESH = b'Dm_Shape_Ganoncastle_Bridge_00'
TIP_WIDTH, FAN_WIDTH = .20, 3.2


def geometry(data):
    """Locate the two rainbow layers and their shared XYZ buffer inside aligned VFX3."""
    blob = data.index(b'BFFH')

    def descriptor(name):
        text = data.index(name + b'\0', blob)
        return data.index(pack('<Q', text - blob), blob)

    effect = descriptor(RUNTIME.encode())
    emitters, count = unpack_from('<QI', data, effect + 8)
    if count != 8:
        raise ValueError('Unexpected bridge emitter layout')
    for offset, label in zip(unpack_from('<QQ', data, blob + emitters), (b'Base_RYG', b'Base_OBV')):
        name, = unpack_from('<Q', data, blob + offset)
        if not data.startswith(label + b'\0', blob + name):
            raise ValueError('Missing rainbow bridge colour layer')

    mesh = descriptor(MESH)
    vertices, indices, attributes = unpack_from('<IIQ', data, mesh + 16)
    position_name, = unpack_from('<Q', data, blob + attributes)
    points, floats, stride = unpack_from('<QII', data, mesh + 72)
    if ((vertices, indices, floats, stride) != (587, 3072, 3 * vertices, 4)
            or not data.startswith(b'NnVfx3VertexAttrPosition0\0', blob + position_name)):
        raise ValueError('Unexpected rainbow mesh layout')
    return effect, blob + points, vertices


def height(t, span, rise):
    """Arc used by the mesh, the descending light and the tracking cameras."""
    return rise * t * (2 - t) + 1.8 * (1 - math.exp(-3 * t * span)) * (1 - t)


def particles(source, span, rise):
    data = bytearray(source)
    effect, points, count = geometry(data)
    # The rail emitters have fixed +/-3 m offsets and the sparks use a
    # separate, road-wide emission surface. Keep only the two colour passes.
    pack_into('<I', data, effect + 16, 2)
    vertices = [unpack_from('<3f', data, points + 12 * i) for i in range(count)]
    width = max(x for x, _, _ in vertices) - min(x for x, _, _ in vertices)
    near = max(z for _, _, z in vertices)
    far = min(z for _, _, z in vertices)
    if not (6.8 < width < 7 and 63 < near - far < 64):
        raise ValueError('Unexpected bridge dimensions')
    for i, (x, _, z) in enumerate(vertices):
        # The bridge runs along local -Z. Lift the narrow end steeply
        # enough to clear the gate, then flatten out over the column cap.
        t = (near - z) / (near - far)
        distance = t * span
        y = height(t, span, rise)
        across = x * (TIP_WIDTH + t * (FAN_WIDTH - TIP_WIDTH)) / width
        pack_into('<3f', data, points + 12 * i, across, y, -distance)
    # Preserve the aligned BYML/PtclBin offsets and stock texture bindings.
    for original, private in ((SOURCE, ACTOR), (RUNTIME, STREAM)):
        if len(original) != len(private) or data.count(original.encode()) != 2:
            raise ValueError(f'Unexpected bridge string slots for {original}')
        data = data.replace(original.encode(), private.encode())
    return bytes(data)


def stream_user(stock):
    # The bridge's Always call has no user trigger. Give our passive
    # scenery the locator's automatic trigger, independent of castle events.
    bank = BankEdit(stock, effects.LOCATOR, 36)
    if (bank.keys != [b'Magic'] or bank.table_end != bank.user_triggers
            or unpack_from('<7I', stock, bank.start + 16) != (0, 0, 0, 0, 0, 0, 1)
            or unpack_from('<Q', stock, bank.user_triggers + 8)[0] != 0):
        raise ValueError('Unexpected Zelda magic locator trigger')
    call = bytearray(bank.native_call(SOURCE, 'Always'))
    params = bank.params(call)
    if bank.string(bank.names + (params[b'RuntimeAssetName'] & 0xffffff)) != RUNTIME.encode():
        raise ValueError('Unexpected Ganon bridge runtime asset')
    params[b'RuntimeAssetName'] = 0x01000000 | bank.name(STREAM)
    _, ref = bank.add_asset(params)
    pack_into('<I', call, 20, crc32(ACTOR.encode() + b'/Always'))
    pack_into('<Q', call, 32, ref)
    clone = stock[bank.start:bank.table_end - len(call)] + call + stock[bank.user_triggers:bank.end]
    return append_user(stock, ACTOR, clone, bank.new_assets, bank.new_direct, bank.extra_params,
                       bank.extra_assets, new_names=bank.new_names)


def install(span, rise, maps, tables, resource, raw, api, radii):
    scene = 'Banc/GanonCastle/GanonCastle_Static.bcett.byml.zs'
    donor, = (a for a in api.byml.loads(raw(scene))['Actors']
              if a['Gyaml'] == SOURCE and a['Hash'] == 1547942254099841648)
    original = effects.PARTICLES.format(SOURCE)
    path = effects.PARTICLES.format(ACTOR)
    maps[path] = particles(raw(original), span, rise)
    resource.need(path, max(resource.get(original), len(maps[path])) + 65536)
    # Extend the bank and file list already containing the Lantern Run lights.
    info = api.byml.loads(maps[effects.INFO])
    if info['BinaryDict'][SOURCE] != SOURCE or ACTOR in info['BinaryDict']:
        raise ValueError('Missing castle bridge or duplicate seal effect')
    info['BinaryDict'][ACTOR] = ACTOR
    info['EsetbList'].append(ACTOR)
    for key, data in ((effects.INFO, api.byml.dumps(info)), (effects.BANK, stream_user(maps[effects.BANK]))):
        resource.need(key, resource.get(key) + len(data) - len(maps[key]) + 8192)
        maps[key] = data
    effects.add_locator(ACTOR, maps, tables, resource, raw, api, radii=radii)
    return dict(actor=ACTOR, source_actor=SOURCE, source_scene=scene, source_hash=donor['Hash'],
                collision_shape=None, span_m=span, rise_m=rise, widths_m=[TIP_WIDTH, FAN_WIDTH])
