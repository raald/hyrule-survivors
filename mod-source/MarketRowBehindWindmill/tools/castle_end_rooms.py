"""Rehouse the complete Lake Laboratory at the end of the east gallery."""
import math

import castle_furnishings as furnishings
from lake_details import place


TAG = 'HyruleCastle_Inside'
LAKE = 'Banc/HyruleField/HyruleField_Adult_'
DYNAMIC = LAKE + 'Dynamic.bcett.byml.zs'
STATIC = LAKE + 'Static.bcett.byml.zs'
BENCH, BENCH_SOURCE, BENCH_SCENE, BENCH_HASH, _ = furnishings.REUSED['Table']
SHELL = TAG + '_LaboratoryShell'
VESSEL = TAG + '_LaboratoryVessel'
FLASK = TAG + '_LaboratoryFlask'
RACK = TAG + '_LaboratoryRack'
FIXTURE = TAG + '_LaboratoryFixture'
APPARATUS = TAG + '_LaboratoryApparatus'
DRAPES = TAG + '_LaboratoryDrapes'
AQUARIUM = TAG + '_LaboratoryAquarium'
WATER = 'Obj_LakeHrl_WaterPlane_A_08'
DOOR = 15284459180299991776
DRY_PAD = 10895120293112352541
SOURCES = {
    SHELL: ('Land_LakeHrl_HouseInside_A_01', (8469386701726312350,)),
    VESSEL: ('Land_LakeHrl_HouseInside_A_03', (14063292876601708691, 12461766646108437973, 14497998568103672767)),
    FLASK: ('Land_LakeHrl_HouseInside_A_04', (1819704238501411414, 17182571744723547584, 7058510864735271933)),
    RACK: ('Land_LakeHrl_HouseInside_A_05', (1042170781787925001, 170060596075918719)),
    FIXTURE: ('Land_LakeHrl_HouseInside_A_06', (807974435987256859,)),
    APPARATUS: ('Land_LakeHrl_HouseInside_A_07', (15096785840058999092,)),
    DRAPES: ('Land_LakeHrl_HouseInside_A_08', (12316181313588618508,)),
    AQUARIUM: ('Obj_LakeHrl_Aquarium_A_02', (14375259703086155555,)),
}
WATER_HASHES = (9832612368582559678, 16995707671702199101)
INDOOR_HASHES = (17547185088996909304, 12033708513983004503, 5847608656601063516,
                 18237195795083439166, 2542819313314329465)
PACK_ACTORS = tuple(SOURCES)


def prepare(maps, tables, resource, raw, api, radii):
    native = {a['Hash']: a for path in (DYNAMIC, STATIC) for a in api.byml.loads(raw(path))['Actors']}
    benches = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(BENCH_SCENE))['Actors']}
    if benches.get(BENCH_HASH) != BENCH_SOURCE or not any(
            row['__RowId'] == BENCH for row in tables[api.fmt.ACTORINFO]):
        raise ValueError(f'Missing community hall bench donor {BENCH}')
    assets = {BENCH: dict(actor=BENCH, source_actor=BENCH_SOURCE, source_scene=BENCH_SCENE,
                          source_hash=BENCH_HASH, physical=True)}
    for actor, (source, hashes) in SOURCES.items():
        if any(native[key]['Gyaml'] != source for key in hashes):
            raise ValueError(f'Unexpected Lake Laboratory donor {source}')
        # The complete native physical room includes the floor, reservoir
        # and built-in bench. The extra Airwall is not used as a door plug.
        output, item = api.static_props.make(actor, source, source + '__Physical',
                                             tables, resource, raw, api, radii=radii)
        maps.update(output)
        assets[actor] = dict(item, source_scene=DYNAMIC, source_hash=hashes[0], source_hashes=hashes)
    if native[DOOR]['Gyaml'] != 'Obj_LakeHrl_Door_A_01' or any(native[k]['Gyaml'] != WATER for k in WATER_HASHES):
        raise ValueError('Unexpected Laboratory door or water placement')
    assets[WATER] = dict(actor=WATER, source_actor=WATER, source_scene=STATIC,
                         source_hash=WATER_HASHES[0], source_hashes=WATER_HASHES)
    return native, assets


def add(scene, side, native, models, rotunda, chest, join, used, srts, api, *, include_water):
    def put(role, actor, model, position, rotation, scale):
        placed = place(scene, actor, f'{TAG}/EndRoom/{side}/{role}', position, rotation, scale, used, srts, api)
        return dict(placed, role=role, actor=actor, bounds=api.market_groups.bounds(model, rotation, scale, position, api))

    def fit(role, actor, x, y, z, *, yaw=0., scale=1.):
        source = BENCH_SOURCE if actor == BENCH else SOURCES[actor][0]
        model = models[source]
        scale = [scale] * 3 if isinstance(scale, (int, float)) else scale
        rotation = [0., yaw, 0.]
        position = api.static_props.fit(model, [x, z], y, rotation, scale, api)
        return put(role, actor, model, position, rotation, scale)

    # Align the center of the original door leaf, not its off-center hinge.
    # Omit the swinging leaf and use the native opening for the stone link.
    door = native[DOOR]
    model = models[door['Gyaml']]
    offset = sum(model['ModelAabb' + edge]['X'] for edge in ('Min', 'Max')) / 2
    source_door = api.local_offset(door['Translate'], door['Rotate'], [offset, 0., 0.])
    doorway = [join[0] + 4.66, join[1] + .006, join[2]]
    theta = math.remainder(-math.pi / 2 - door['Rotate'][1], math.tau)
    turn = [0., theta, 0.]
    matrix = api.euler_matrix(turn)

    def transfer(position):
        return api.local_offset(doorway, turn, [p - o for p, o in zip(position, source_door, strict=True)])

    def transform(marker):
        position = transfer(marker['Translate'])
        rotation = api.matrix_euler(api.matmul(matrix, api.euler_matrix(marker['Rotate'])))
        return position, rotation, marker.get('Scale', [1.] * 3)

    def original(actor, key):
        marker = native[key]
        return dict(put(str(key), actor, models[marker['Gyaml']], *transform(marker)), source_hash=key)

    parts = {actor: [original(actor, key) for key in keys] for actor, (_, keys) in SOURCES.items()}
    shell, = parts.pop(SHELL)
    pieces = [p for cluster in parts.values() for p in cluster]
    # Keep the stock room and all fixtures for the entry-stall A/B test.
    # Only the two native water actors change between the wet and dry builds.
    if include_water:
        pieces.extend(original(WATER, key) for key in WATER_HASHES)
    indoor = [place(scene, 'IndoorAreaBox', f'{TAG}/EndRoom/{side}/Indoor/{key}',
                    *transform(native[key]), used, srts, api) for key in INDOOR_HASHES]

    # The spare instruments and table belong to the preceding rotunda,
    # against its north side and clear of the straight entry/exit aisle.
    bx, y, bz = rotunda['position']
    bx, bz = bx + .59, bz - 4.08
    y += .022
    table = fit('Worktable', BENCH, bx, y, bz, scale=[.86, 1., .86])
    top = y + 1.02
    worktable = [
        table,
        fit('Rack', RACK, bx - 1.06, top, bz - .23, yaw=.17, scale=1.12),
        fit('LargeFlask', FLASK, bx + .63, top, bz - .18, yaw=-.24, scale=1.22),
        fit('SmallFlask', FLASK, bx + 1.16, top, bz + .12, yaw=.39, scale=.83),
        fit('Vessel', VESSEL, bx - .24, top, bz + .19, yaw=.51),
    ]
    return dict(kind='Laboratory', chest_anchor=chest, shell=shell, pieces=pieces, indoor=indoor, water_enabled=include_water,
                source_door_hash=DOOR, doorway=doorway, source_door=source_door,
                dry_pad=transfer(native[DRY_PAD]['Translate']), worktable=worktable, worktop_y=top)
