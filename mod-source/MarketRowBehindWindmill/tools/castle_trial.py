"""Preserve the native doorway and stair geometry of the two Light Trial rooms."""
import math

import castle_end_rooms as end_rooms


TAG = 'HyruleCastle_Inside'
ROUND = TAG + '_TrialRotunda'
CHEST_ROOM = TAG + '_TrialTreasury'
CHEST_MARK = 15320975652699461295
SHUTTER = TAG + '_TreasuryEndDoor'
SCENE = 'Banc/InsideGanonCastle/InsideGanonCastle_Dynamic.bcett.byml.zs'
DONORS = {
    ROUND: ('Land_InsideGanonCastle_Room12_A_01', 12790785033005531865, True),
    CHEST_ROOM: ('Land_InsideGanonCastle_Room13_A_01', 16932757158732193446, True),
    SHUTTER: ('Obj_InsideGanonCastle_SwitchShutter_A_01', 2559901135200913892, False),
}
FRONT = 936558425084482814
JOIN = 17308395020688077841
PACK_ACTORS = tuple(DONORS)


def prepare(maps, tables, resource, raw, api, radii, *, lab_enabled):
    from light_temple import add_shell

    originals = {path: api.byml.loads(raw(path))['Actors'] for path in (SCENE, SCENE.replace('_Dynamic', '_Static'))}
    original = {a['Hash']: a for actors in originals.values() for a in actors}
    source_scenes = {a['Hash']: path for path, actors in originals.items() for a in actors}
    assets = {}
    for actor, (source, marker, solid) in DONORS.items():
        native = original[marker]
        if native['Gyaml'] != source or native.get('Scale', [1.] * 3) != [1.] * 3:
            raise ValueError(f'Unexpected Light Trial actor {marker}')
        if actor == CHEST_ROOM:
            output, details = add_shell(actor, source, tables, resource, raw, api, radii)
        else:
            shape = source + '__Physical' if solid else None
            if actor == SHUTTER:
                shape = 'Obj_Base_SwitchShutter_A_01__Physical'
            output, details = api.static_props.make(actor, source, shape, tables, resource, raw, api, radii=radii)
        maps.update(output)
        assets[actor] = dict(details, actor=actor, source_actor=source, source_scene=source_scenes[marker], source_hash=marker)
    lab_native = None
    if lab_enabled:
        lab_native, end_assets = end_rooms.prepare(maps, tables, resource, raw, api, radii)
        assets.update(end_assets)
    return (original, lab_native), assets


def add(static, dynamic, label, sign, landing, stock, models, used, srts, api, *, lab_water):
    from lake_details import place

    stock, lab_native = stock
    install_lab = label == 'East' and lab_native is not None
    front = stock[FRONT]['Translate']
    rotation = [0., math.pi if sign > 0 else 0., 0.]
    turn = api.euler_matrix(rotation)

    def transfer(position):
        delta = [p - o for p, o in zip(position, front, strict=True)]
        return api.local_offset(landing, rotation, delta)

    rooms = {}
    for actor, (source, marker, _) in DONORS.items():
        if install_lab and actor != ROUND:
            continue
        native = stock[marker]
        orientation = api.matrix_euler(api.matmul(turn, api.euler_matrix(native['Rotate'])))
        # These full-scale shells have runtime collision and do not belong
        # to a baked compound in the castle. Use the runtime layer instead
        # of queueing them with the repeated static construction pieces.
        placed = place(dynamic, actor, f'{TAG}/Trial/{label}/{actor}', transfer(native['Translate']),
                       orientation, [1.] * 3, used, srts, api)
        bounds = api.market_groups.bounds(models[source], orientation, placed['scale'], placed['position'], api)
        rooms[actor] = dict(placed, actor=actor, bounds=bounds)

    join = transfer(stock[JOIN]['Translate'])
    chest = transfer(stock[CHEST_MARK]['Translate'])
    if install_lab:
        interior = end_rooms.add(static, label, lab_native, models, rooms[ROUND], chest, join, used, srts, api,
                                 include_water=lab_water)
        stop = interior['dry_pad']
    else:
        interior = dict(kind='NativeEndRoom', chest_anchor=chest, pieces=[])
        stop = rooms[SHUTTER]['position']
    return dict(rooms=rooms, landing=landing, join=join, stop=stop,
                chest_source_hash=CHEST_MARK, interior=interior)
