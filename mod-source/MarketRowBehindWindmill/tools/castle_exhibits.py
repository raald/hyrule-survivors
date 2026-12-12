"""Small stock architecture exhibits for the private castle galleries."""
import math

from lake_details import place


TAG = 'HyruleCastle_Inside'
SPIRIT = 'Banc/SpiritTemple/SpiritTemple'
STATUE = TAG + '_SpiritAlcoveStatue'
GUARDHOUSE_MODEL = 'Model/Land_HrlCity_PotsRoom.Land_HrlCity_PotsRoom.bfres.zs'
PACK_ACTORS = (STATUE,)
STATUE_DONOR = 'Land_SpiritTemple_Statue_B_01'
FRAME_DONOR = 'Land_SpiritTemple_Frame_C_01'
# Use the stock frame only as an alignment reference for each statue.
POCKETS = ((14527570262529056843, 15794120761057272424),
           (9792928454709768093, 11113209347931391745))


def add(static, rotunda, floor, config, used, srts, maps, tables, resource, raw, api):
    from light_temple_decor import REPEATED_PROP_HEADROOM

    x, _, z = [(rotunda['bounds']['min'][i] + rotunda['bounds']['max'][i]) / 2 for i in range(3)]
    radii = {'calc': 85., 'display': 100., 'load': 125.}
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    stock = {}
    for layer in ('Static', 'Dynamic'):
        path = f'{SPIRIT}_{layer}.bcett.byml.zs'
        stock.update({a['Hash']: (a, path) for a in api.byml.loads(raw(path))['Actors']})

    def donor(marker, source):
        row, path = stock[marker]
        if row['Gyaml'] != source:
            raise ValueError(f'Unexpected exhibit donor {source} at {marker}')
        return row, path

    assets = {}
    marker = POCKETS[0][1]
    _, path = donor(marker, STATUE_DONOR)
    output, details = api.static_props.make(STATUE, STATUE_DONOR, STATUE_DONOR + '__Physical', tables,
                                            resource, raw, api, radii=radii, instance_headroom=REPEATED_PROP_HEADROOM)
    maps.update(output)
    assets[STATUE] = dict(details, source_scene=path, source_actor=STATUE_DONOR, source_hash=marker)

    def record(actor, source, tag, center, rot, scale, **fields):
        placed = place(static, actor, f'{TAG}/Exhibit/{tag}', center, rot, scale, used, srts, api)
        return dict(placed, actor=actor, bounds=api.market_groups.bounds(models[source], rot, scale, center, api),
                    **fields)

    def moved(actor, source, marker, tag, origin, destination, turn, scale):
        row, path = donor(marker, source)
        delta = [(p - o) * scale for p, o in zip(row['Translate'], origin, strict=True)]
        rot = api.matrix_euler(api.matmul(api.euler_matrix(turn), api.euler_matrix(row.get('Rotate', [0.] * 3))))
        center = api.local_offset(destination, turn, delta)
        return record(actor, source, tag, center, rot, [scale] * 3, source_scene=path, source_hash=marker)

    display = config['spirit']
    scale = display['scale']
    pockets = {}
    for index, (frame_hash, statue_hash) in enumerate(POCKETS):
        frame, _ = donor(frame_hash, FRAME_DONOR)
        sign = -1 if index == 0 else 1
        center = [x, floor + .012, z + sign * display['round_offset_m']]
        face = 0. if sign < 0 else math.pi
        turn = [0., face - frame['Rotate'][1], 0.]
        origin = frame['Translate']
        tag = f'Spirit/{index}'
        statue = moved(STATUE, STATUE_DONOR, statue_hash, tag + '/Statue', origin, center, turn, scale)
        pockets[str(index)] = dict(statue=statue)

    return dict(assets=assets, spirit=dict(wing='West/LightTrial', pockets=pockets), guardhouse_model=GUARDHOUSE_MODEL)
