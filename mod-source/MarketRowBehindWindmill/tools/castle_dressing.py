"""Castle floor accents fitted inside rooms and off the protected walkways."""
import math

from castle_furnishings import POT, place_pot
from castle_trial import CHEST_ROOM
from community_hall import PLAYER_BARRIER, place_barrier


TAG = 'HyruleCastle_Inside'
TORCH = 'Obj_CandleStick_A_01'


def segment_distance(x, z, a, b):
    px, pz = a
    dx, dz = b[0] - px, b[1] - pz
    distance2 = dx * dx + dz * dz
    t = ((x - px) * dx + (z - pz) * dz) / distance2 if distance2 else 0.
    t = min(1., max(0., t))
    return math.hypot(x - px - dx * t, z - pz - dz * t)



def route_clearance(bounds, a, b):
    """Minimum distance between the fitted footprint and a route segment."""
    lo, hi = ([bounds[edge][i] for i in (0, 2)] for edge in ('min', 'max'))
    # Clip the segment against the footprint before looking for the closest corner.
    start, end = 0., 1.
    for j in range(2):
        delta = b[j] - a[j]
        if delta:
            near, far = sorted(((lo[j] - a[j]) / delta, (hi[j] - a[j]) / delta))
            start, end = max(start, near), min(end, far)
        elif not lo[j] <= a[j] <= hi[j]:
            start, end = 1., 0.
    if start <= end:
        return 0.
    corners = [segment_distance(x, z, a, b) for x in (lo[0], hi[0]) for z in (lo[1], hi[1])]
    ends = [math.hypot(*(max(lo[i] - p[i], p[i] - hi[i], 0.) for i in range(2))) for p in (a, b)]
    return min(*corners, *ends)


def torch_base(dynamic, name, bounds, height, used, srts, api):
    lo, hi = bounds['min'], bounds['max']
    base = ([lo[0] + .02, lo[1], lo[2] + .02], [hi[0] - .02, lo[1] + height, hi[2] - .02])
    return place_barrier(dynamic, PLAYER_BARRIER, f'{TAG}/TorchBase/{name}', base, used, srts, api)

def add(dynamic, plan, gallery, layout, used, srts, tables, api):
    pot_model, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == POT)
    x, floor, z = plan['origin']
    furniture = plan['furniture']
    support = [item['bounds'] for wing in plan['wings'].values() for item in wing['floors']]
    support.append(plan['wings']['West']['trial']['rooms'][CHEST_ROOM]['bounds'])
    support += [item['bounds'] for layer in gallery['floors'].values() for item in layer]
    occupied = [(name, item['bounds']) for name, item in plan['camera_walls'].items()
                if item['bounds']['min'][1] < floor + 1.2]
    occupied += [(p['role'], p['bounds']) for family in ('audience', 'parlors', 'clutter')
                 for props in furniture[family].values() for p in props if p['role'] != 'AudienceRug']
    occupied += [('library case', p['case']['bounds']) for p in furniture['rooms']['impa_shelves']]
    occupied += [('throne stone', b) for b in furniture['rooms']['throne_dais']['footprints']]
    routes = [gallery['walking_route_xz'], *plan['routes_xz'].values()]
    segments = [(a, b) for route in routes for a, b in zip(route, route[1:])]

    def fitted(name, dx, dz, unit):
        center = [x + dx, z + dz]
        rot = [0.] * 3
        scale = [unit] * 3
        at = api.static_props.fit(pot_model, center, floor + .009, rot, scale, api)
        bounds = api.market_groups.bounds(pot_model, rot, scale, at, api)
        lo, hi = bounds['min'], bounds['max']
        if not all(any(b['min'][0] <= px <= b['max'][0] and b['min'][2] <= pz <= b['max'][2] for b in support)
                   for px in (lo[0], hi[0]) for pz in (lo[2], hi[2])):
            raise ValueError(f'Castle dressing {name} has no fitted floor under it')
        for other, box in occupied:
            if all(lo[i] < box['max'][i] + .10 and hi[i] > box['min'][i] - .10 for i in (0, 2)):
                raise ValueError(f'Castle dressing {name} touches {other}')
        if any(route_clearance(bounds, a, b) <= .84 for a, b in segments):
            raise ValueError(f'Castle dressing {name} blocks a protected room route')
        occupied.append((name, bounds))
        return at, rot, scale, bounds

    pots, glows = [], []
    for name, dx, dz, size in layout['pots']:
        at, rot, scale, bounds = fitted(name, dx, dz, size)
        pot = place_pot(dynamic, f'{TAG}/Pot/{name}', at, rot, scale, used, srts, api)
        pots.append(dict(pot, name=name, bounds=bounds, **furniture['assets']['WhitePot']))
    candelabras = []
    for i, stand in enumerate(p for p in furniture['audience']['East'] if p['role'] == 'Candelabrum'):
        name = f'OldThroneStand{i}'
        bounds = stand['bounds']
        if any(all(bounds['min'][j] < b['max'][j] + .10 and bounds['max'][j] > b['min'][j] - .10
                   for j in (0, 2)) for b in furniture['rooms']['throne_dais']['footprints']):
            raise ValueError(f'{name} must stand off the dais and its rails')
        if any(route_clearance(bounds, a, b) <= .75 for a, b in segments):
            raise ValueError(f'{name} blocks an aisle outside the dais')
        candelabras.append(dict(hash=stand['hash'],
                                collision=torch_base(dynamic, name, bounds, 1.2, used, srts, api)))
        at = stand['position']
        glows.append(dict(name=f'{TAG}_{name}Glow', position=[at[0], at[1] + 2.35, at[2]]))
    return dict(pots=pots, candelabras=candelabras, lights=glows)
