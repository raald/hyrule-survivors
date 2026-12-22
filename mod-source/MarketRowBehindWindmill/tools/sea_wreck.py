"""Static, partially submerged paddle ship for Mirage Sea. Leave the ferry intact."""
import math
import struct

from bfres import Fres, world_matrices
from lake_details import place
import shadow_ferry

PROJECT = 'Obj_ShadowTemple_PaddleShip_A'
SOURCE = PROJECT + '_01'
NAME = 'MirageSea_Wreck'
SOURCE_MODEL = f'Model/{PROJECT}.{SOURCE}.bfres.zs'
MODEL = f'Model/{PROJECT}.{NAME}.bfres.zs'
SOURCE_SHAPE = f'Phive/Shape/Dcc/{SOURCE}__Physical.Nin_Ounce_NVN2.bphsh.zs'
SHAPE = SOURCE_SHAPE.replace(SOURCE, NAME)
DECK = 6.96
# Entire draws for the skull, canvas, two bells and the attachment rings.
STRIP = ('_ShipMast_A', '_ShipFace_A', '_SkullPot_B', '_Assets_B', '_Assets_C',
         '_ShipMast_B', 'pCube9432_5__Mt_CmnTex_Metal_ShadowTemple_ShipBell_A',
         'Bell_L_1__Mt_CmnTex_Metal_ShadowTemple_ShipBell_A',
         'Bell_L__Mt_CmnTex_Metal_ShadowTemple_ShipBell_A')
SHARED = ('_ShipDeckIron_A', '_ShipSideDeck_A', '_ShipSideDeckIron_A', '_ShipBell_A', '_Sheikah_A')


def bow_vertices(fres, shape, bone):
    """Select the hand frames, bindings and chains without cutting the hull or mast."""
    vertex = fres.u64(shape.off + 16)
    attr = fres.u64(vertex + 8)
    fmt, _, offset, buffer = struct.unpack_from('<4H', fres.data, attr + 8)
    if shape.weights or fres.string(fres.u64(attr)) != '_p0' or fmt != 0x1505 or buffer:
        raise ValueError(f'Unexpected vertex layout for {shape.name}')
    start = fres.sections[1]['pos'] + fres.u32(vertex + 72) + offset
    stride = fres.u32(fres.u64(vertex + 56))
    fittings = set()
    for i in range(fres.u32(vertex + 80)):
        x, y, z = bone.point(struct.unpack_from('<3e', fres.data, start + stride * i))
        skull = x < -20 and abs(z) < 2 and y > 8
        # The hands fan out either side of the central prow. Their chains
        # reach all the way in to the stem and share metal with aft fittings.
        hand = x < -11.5 and y > 10.9 and (abs(z) > 1.65 or shape.name.endswith('_ShipBell_A'))
        if skull or hand:
            fittings.add(i)
    return fittings


def bare_hull(data):
    fres = Fres(data)
    model = fres.model()
    if model.name != SOURCE or any(sum(s.name.endswith(key) for s in model.shapes) != 1 for key in STRIP):
        raise ValueError('Unexpected paddle ship materials')
    pool = fres.sections[1]['pos']
    bones = world_matrices(model.bones)
    for shape in model.shapes:
        strip_all = shape.name.endswith(STRIP)
        if not strip_all:
            if not shape.name.endswith(SHARED):
                continue
            fittings = bow_vertices(fres, shape, bones[shape.bone])
            if not fittings:
                continue
        for lod in range(shape.meshes):
            mesh = fres.u64(shape.off + 24) + lod * 56
            off, mode, kind, count, base = struct.unpack_from('<5I', data, mesh + 32)
            if (mode, kind) != (3, 1) or count % 3:
                raise ValueError('Unexpected ship triangle format')
            first = pool + off
            # Keep draw ranges, submeshes, LODs and relocation offsets stable.
            if not strip_all:
                # Each LOD indexes its own range of the shared vertex buffer.
                local = {i - base for i in fittings if i >= base}
                for pos in range(first, first + count * 2, 6):
                    if not local.isdisjoint(struct.unpack_from('<3H', data, pos)):
                        fres.data[pos:pos + 6] = bytes(6)
            else:
                fres.data[first:first + count * 2] = bytes(count * 2)
    fres.rename_model(NAME)
    return fres.build()


def hull_collision(data):
    """Filter the private Phive mesh without moving its tree or reordering shape keys."""
    if data[:5] != b'Phive' or data[0x34:0x38] != b'TAG0' or struct.unpack_from('<3f', data, 0x90) != (512.,)*3:
        raise ValueError('Unexpected paddle ship collision format')
    delta, sections = struct.unpack_from('<II', data, 0xd8)
    if sections != 19:
        raise ValueError('Unexpected paddle ship sections')
    result = bytearray(data)
    wheel_faces = [0, 0]
    for i in range(sections):
        sec = 0xd8 + delta + i * 64
        index, count, vertices, size = struct.unpack_from('<4I', data, sec + 8)
        first = sec + 8 + index
        base = sec + 16 + vertices
        origin = struct.unpack_from('<3i', data, sec + 32)
        points = [tuple((a + b) / 512 for a, b in zip(origin, struct.unpack_from('<3H', data, base + j)))
                  for j in range(0, size - 5, 6)]
        for pos in range(first, first + 4 * count, 4):
            x, y, z = zip(*(points[k] for k in data[pos:pos + 4]))
            skull = min(x) < -20 and max(map(abs, z)) < 2.3 and min(y) < 13.65
            sail = min(x) > 4 and min(y) > 12 and max(y) - min(y) > 2 and max(z) - min(z) > 1
            # The central stem remains solid. Remove both elevated wings,
            # including the simplified bell shapes at Z +/-5.4 m.
            hands = max(x) < -11.5 and max(y) > 10.9 and max(map(abs, z)) > 1.65
            # Each paddle has a tall collision shell with two ridge
            # vertices shared by six faces. Remove just these shells on
            # the wreck, keeping the side decks and submerged blades.
            wheel = any(abs(px - 11.592) < .002 and abs(py - 13.203) < .002 and abs(pz) > 2.5
                        for px, py, pz in zip(x, y, z))
            if wheel:
                wheel_faces[z[0] > 0] += 1
            if skull or sail or hands or wheel:
                # A zero-area primitive stays within its original bounding box.
                result[pos:pos + 4] = data[pos:pos + 1] * 4
    if wheel_faces != [6, 6]:
        raise ValueError('Unexpected port or starboard paddle collision')
    return bytes(result)


def add(config, water_y, static, used, srts, maps, tables, resource, raw, api):
    assets, _ = api.static_props.make(NAME, SOURCE, SOURCE + '__Physical', tables, resource, raw, api,
                                      radii=dict(calc=300., display=500., load=600.))
    path, = assets
    archive = api.zstool.Sarc(assets[path])
    entries = {k: archive.read(k) for k in archive.names()}
    keys = api.paths(NAME)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    models[NAME]['FmdbName'] = NAME
    model = api.byml.loads(entries[keys['model']])
    model['FmdbName'] = NAME
    entries[keys['model']] = api.byml.dumps(model)
    shape = api.byml.loads(entries[keys['shape']])
    mesh, = shape['PhshMesh']
    mesh['PhshMeshPath'] = f'Work/Phive/Shape/Dcc/{NAME}__Physical.phsh'
    entries[keys['shape']] = api.byml.dumps(shape)
    maps[path] = api.zsmod.sarc_pack(entries, like=assets[path])
    resource.need(path, len(maps[path]) + 65536)
    maps[MODEL] = bare_hull(raw(SOURCE_MODEL))
    maps[SHAPE] = hull_collision(raw(SOURCE_SHAPE))
    for target, source in ((MODEL, SOURCE_MODEL), (SHAPE, SOURCE_SHAPE)):
        resource.need(target, max(resource.get(source), len(maps[target])) + 131072)

    yaw, heel, pitch = (math.radians(config[k + '_degrees']) for k in ('yaw', 'list', 'pitch'))
    rotation = api.matrix_euler(api.matmul(api.euler_matrix([0., yaw, 0.]), api.euler_matrix([heel, 0., pitch])))
    x, z = config['xz']
    center = [x, water_y + config['deck_offset_m'], z]
    pos = api.local_offset(center, rotation, [0., -DECK, 0.])
    hull = place(static, NAME, NAME, pos, rotation, [1.] * 3, used, srts, api)
    return dict(hull=hull, source_actor=SOURCE, source_scene='ShadowTemple_Static',
                source_hash=shadow_ferry.SHIP, model=MODEL, collision=SHAPE, deck=center)
