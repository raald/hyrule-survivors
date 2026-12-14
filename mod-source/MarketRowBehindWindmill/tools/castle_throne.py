"""A walkable masonry dais for the castle's east-side court alcove."""
import math

import castle_floor as floors
from castle_dressing import route_clearance
from lake_details import place


TAG = 'HyruleCastle_Inside/ThroneDais'
GATE_DONORS = (
    ('Obj_GanonCastle_CastleGate_A_01', 'Banc/GanonCastle/GanonCastle_Static.bcett.byml.zs', 9477344928400366627),
    ('Obj_GanonCastle_CastleGate_A_02', 'Banc/GanonCastle/CrumblingGanonCastle_Static.bcett.byml.zs', 7918344138537907636),
)
PACK_ACTORS = tuple(f'HyruleCastle_Inside_ThroneBackdrop{i}' for i in (1, 2))
BACKDROP_HEIGHT = 3.


def backdrop(scene, dais, throne_bounds, models, used, srts, maps, tables, resource, raw, api):
    """Sink two native gate models behind the chair as noninteractive scenery."""
    platform = dais['platform']['support']['bounds']
    left, right = platform['min'][2], platform['max'][2]
    widths = [models[source]['ModelAabbMax']['X'] - models[source]['ModelAabbMin']['X']
              for source, _, _ in GATE_DONORS]
    size = (right - left) / sum(widths)
    if not 0. < size < 1.:
        raise ValueError('The throne backdrop must be downsized')
    top = dais['deck_y'] + BACKDROP_HEIGHT
    rotation, scale = [0., -math.pi / 2, 0.], [size] * 3
    doors = []
    for actor, (source, path, source_hash), width in zip(PACK_ACTORS, GATE_DONORS, widths, strict=True):
        source_scene = api.byml.loads(raw(path))
        if not any(a['Hash'] == source_hash and a['Gyaml'] == source for a in source_scene['Actors']):
            raise ValueError(f'Unexpected throne gate donor {source}')
        output, item = api.static_props.make(actor, source, None, tables, resource, raw, api)
        maps.update(output)
        model = models[source]
        native = api.market_groups.bounds(model, rotation, scale, [0.] * 3, api)
        at = [platform['max'][0] - .07 - native['max'][0], top - native['max'][1], left - native['min'][2]]
        bounds = api.market_groups.bounds(model, rotation, scale, at, api)
        if bounds['min'][0] <= throne_bounds['max'][0] + .25 or bounds['min'][1] >= platform['min'][1]:
            raise ValueError('The throne gates must sit behind the chair and disappear below the floor')
        placed = place(scene, actor, f'{TAG}/{actor}', at, rotation, scale, used, srts, api)
        # Give each decorative leaf a fixed backing fitted to the visible
        # part. Do not copy the stock gates' hinged collision or animations.
        collision = floors.slab(scene, f'ThroneDais/Backdrop/{actor}', (bounds['min'][0], bounds['max'][0]),
                                 (bounds['min'][2], bounds['max'][2]), top, used, srts, api,
                                 thickness=BACKDROP_HEIGHT + .03)
        doors.append(dict(placed, **item, source_scene=path, source_hash=source_hash, bounds=bounds,
                          collision=collision))
        left += width * size
    return doors


def add(scene, plan, gallery, config, models, stone, used, srts, api):
    from castle_corridors import BALLROOM_TILE, BRICK, DONORS, RELIEF
    from kings_second_helping_layout import MARKET, RAIL, RAIL_HASH, RAIL_SOURCE

    ox, floor, oz = plan['origin']
    _, tz = config['throne']
    data = config['throne_dais']
    left, right = [ox + x for x in data['platform_x']]
    center = oz + tz
    half = data['half_width']
    north, south = center - half, center + half
    riser, tread = data['step_height'], data['tread_depth']
    ground = floor - .018
    deck_y = floor + 3 * riser
    footprints = []
    models_by_actor = {stone: models[DONORS[BRICK][0]], BALLROOM_TILE: models[DONORS[BALLROOM_TILE][0]]}

    def art(actor, label, lo, hi, yaw=0.):
        model = models_by_actor[actor]
        spans = [b - a for a, b in zip(lo, hi, strict=True)]
        if abs(math.sin(yaw)) > .5:
            spans[0], spans[2] = spans[2], spans[0]
        scale = [span / (model['ModelAabbMax'][v] - model['ModelAabbMin'][v])
                 for v, span in zip('XYZ', spans, strict=True)]
        rotation = [0., yaw, 0.]
        unplaced = api.market_groups.bounds(model, rotation, scale, [0.] * 3, api)['min']
        origin = [a - b for a, b in zip(lo, unplaced, strict=True)]
        piece = place(scene, actor, f'{TAG}/{label}', origin, rotation, scale, used, srts, api)
        return dict(piece, actor=actor, bounds=api.market_groups.bounds(model, rotation, scale, origin, api))

    def block(label, x0, x1, z0, z1, y0, y1, *, grid=None, back=True, front_base=None):
        support = floors.slab(scene, f'ThroneDais/{label}', (x0, x1), (z0, z1), y1,
                              used, srts, api, thickness=y1 - y0)
        footprints.append(support['bounds'])
        # Give each corner to one face. The stone stops at the underside
        # of the tile, and the long sides fit between the two end faces.
        film = .008
        rim = y1 - RELIEF if grid else y1
        end = x1 - film if back else x1
        faces = [art(stone, label + '/North', [x0 + film, y0, z0], [end, rim, z0 + film], math.pi),
                 art(stone, label + '/South', [x0 + film, y0, z1 - film], [end, rim, z1])]
        # Start each riser above the preceding tread. The platform has
        # full-height front faces only to the left and right of the steps.
        for i, (a, b, base) in enumerate(front_base or [(z0, z1, y0)]):
            faces.append(art(stone, f'{label}/Front/{i}', [x0, base, a], [x0 + film, rim, b], -math.pi / 2))
        if back:
            faces.append(art(stone, label + '/Back', [end, y0, z0], [x1, rim, z1], math.pi / 2))

        tops = []
        if grid:
            nx, nz = grid
            xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
            zs = [z0 + (z1 - z0) * i / nz for i in range(nz + 1)]
            for i, (a, b) in enumerate(zip(xs, xs[1:])):
                for j, (c, d) in enumerate(zip(zs, zs[1:])):
                    tops.append(art(BALLROOM_TILE, f'{label}/Top/{i}/{j}', [a, rim, c], [b, y1, d]))
        return dict(support=support, faces=faces, tops=tops)

    width = data['tread_width'] / 2
    low, high = center - width, center + width
    platform = block('Platform', left, right, north, south, ground, deck_y, grid=(2, 2),
                     front_base=[(north, low, ground), (low, high, floor + 2 * riser), (high, south, ground)])
    steps = [block(f'Step{i}', left - (3 - i) * tread, left - (2 - i) * tread,
                   low, high, ground, floor + i * riser, grid=(1, 6), back=False,
                   front_base=[(low, high, ground if i == 1 else floor + riser)])
             for i in (1, 2)]
    side_walls = {}
    side_width = data['wall_thickness']
    rail_model = models[RAIL_SOURCE]
    for side, z0, z1 in (('North', north + .06, north + .06 + side_width),
                         ('South', south - .06 - side_width, south - .06)):
        x0, x1 = left + .22, right - .08
        wall_top = deck_y + data['wall_height']
        wall = block(side + '/Wall', x0, x1, z0, z1, deck_y, wall_top)
        cap_top = wall_top + data['cap_height']
        cap = block(side + '/Coping', x0 - .06, x1 + .06, z0 - .05, z1 + .05, wall_top, cap_top, grid=(8, 1))
        # Reuse the quest fence without its gating logic or stretched axes.
        # The small reveal at each end lets the posts sit on the coping.
        scale = [data['rail_scale']] * 3
        rot = [0.] * 3
        at = api.static_props.fit(rail_model, [(x0 + x1) / 2, (z0 + z1) / 2], cap_top, rot, scale, api)
        bounds = api.market_groups.bounds(rail_model, rot, scale, at, api)
        cap_bounds = cap['support']['bounds']
        if not all(cap_bounds['min'][i] + .05 <= bounds['min'][i] < bounds['max'][i] <= cap_bounds['max'][i] - .05
                   for i in (0, 2)):
            raise ValueError(f'The {side} throne rail overhangs its coping')
        rail = place(scene, RAIL, f'{TAG}/{side}/Rail', at, rot, scale, used, srts, api)
        # The reusable rail actor is visual-only. Back it with a fixed
        # collision body rather than turning it into another quest gate.
        lo, hi = bounds['min'], bounds['max']
        solid = floors.slab(scene, f'ThroneDais/{side}/Rail', (lo[0], hi[0]), (lo[2], hi[2]), hi[1],
                            used, srts, api, thickness=hi[1] - cap_top)
        footprints.append(solid['bounds'])
        side_walls[side] = dict(wall=wall, cap=cap,
                               rail=dict(rail, actor=RAIL, bounds=bounds, collision=solid,
                                         source_actor=RAIL_SOURCE, source_scene=MARKET, source_hash=RAIL_HASH))

    main = gallery['floors']['Middle'][0]['bounds']
    routes = [gallery['walking_route_xz'], *plan['routes_xz'].values()]
    for box in footprints:
        if not all(main['min'][i] < box['min'][i] < box['max'][i] < main['max'][i] for i in (0, 2)):
            raise ValueError('Throne masonry crosses the hall floor edge')
        if any(route_clearance(box, a, b) < .75 for path in routes for a, b in zip(path, path[1:])):
            raise ValueError('Throne masonry blocks a castle walkway')
    carpet = plan['furniture']['audience']['East'][0]
    if not all(lo <= carpet['bounds']['min'][i] <= carpet['bounds']['max'][i] <= hi
               for i, lo, hi in ((0, left, right), (2, north + .11 + side_width, south - .11 - side_width))):
        raise ValueError('The throne carpet overlaps a side wall or the platform edge')
    return dict(platform=platform, steps=steps, side_walls=side_walls, footprints=footprints,
                stone_source=DONORS[BRICK][0], carpet=carpet['hash'], deck_y=deck_y)
