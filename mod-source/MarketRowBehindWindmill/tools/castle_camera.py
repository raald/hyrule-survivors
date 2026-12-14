"""Camera-only bodies for the castle's imported rooms and solid furniture."""
import math

import castle_trial as trial
from community_hall import CAMERA_BARRIER, place_barrier


def add(dynamic, plan, gallery, armory, used, srts, api):
    rooms = plan['furniture']['rooms']
    floor = gallery['floor_y']
    added = {}

    def panel(name, lo, hi, frame=None):
        record = place_barrier(dynamic, CAMERA_BARRIER, 'HyruleCastle_Inside/Camera/' + name,
                               (lo, hi), used, srts, api, frame=frame)
        if frame:
            record['origin'] = frame[0]
            record['local_bounds'] = record['bounds']
            model = {'ModelAabb' + edge.title(): dict(zip('XYZ', v, strict=True))
                     for edge, v in record['bounds'].items()}
            record['bounds'] = api.market_groups.bounds(model, frame[1], [1.] * 3, frame[0], api)
        added[name] = record

    def cover(name, pieces):
        lo = [min(p['bounds']['min'][i] for p in pieces) for i in range(3)]
        hi = [max(p['bounds']['max'][i] for p in pieces) for i in range(3)]
        panel(name, lo, hi)

    # One box per continuous bank closes the narrow joints between cases
    # without spanning the aisles or filling in the shorter middle bank.
    for i, bank in enumerate(rooms['library']):
        cover(f'Stacks/{i}', bank)
    for i, item in enumerate(rooms['impa_shelves']):
        cover(f'BackShelf/{i}', [item['case']])
    for zone, pieces in (plan['furniture']['parlors'] | plan['side_corridor_props']).items():
        if zone == 'West/North':
            continue  # Covered by the continuous banks.
        for i, item in enumerate(pieces):
            if item['role'] in ('Bookcase', 'DishCupboard', 'ApothecaryShelf', 'Hearth', 'FruitCrateStack'):
                cover(f'{zone}/Furniture/{i}', [item])
    storage = rooms['service_storage']
    for i, item in enumerate(storage['cabinets'] + storage['supplies'] + rooms['war_room']['furniture']):
        if item['bounds']['max'][1] > floor + 1.35:
            cover(f'Furniture/{i}', [item])
    for side, stand in armory['standing_racks'].items():
        cover(side + '/Stand', [stand])
    for name, pocket in plan['exhibits']['spirit']['pockets'].items():
        cover('Statue/' + name, [pocket['statue']])

    # The long north stop is only ten centimetres thick. Back the full
    # rear wall up to the vault, including the corners and boss door.
    west = plan['camera_walls']['West/CornerRear']['bounds']['min']
    east = plan['camera_walls']['East/CornerRear']['bounds']['max']
    panel('ThroneBack', [west[0], floor - .2, east[2] - .55],
          [east[0], floor + plan['enclosure']['vault']['height'], east[2] + .04])
    cover('BossDoor', [plan['door']])

    for side, wing in plan['wings'].items():
        end = wing['trial']
        rotunda = end['rooms'][trial.ROUND]['bounds']
        cx, cz = [(rotunda['min'][i] + rotunda['max'][i]) / 2 for i in (0, 2)]
        layout = rooms['war_room' if side == 'West' else 'service_storage']
        radius = layout['wall_plane_m']
        height = rotunda['max'][1] - floor
        # Tangent boxes overlap at the corners. The east and west panels
        # split around the walking line through both doorways.
        half = radius * math.tan(math.pi / 12) + .17
        for i in range(12):
            yaw = i * math.pi / 6
            frame = ([cx, floor, cz], [0., yaw, 0.])
            strips = [(-half, half, -.15)]
            if i in (3, 9):
                strips = [(-half, -.94, -.15), (.94, half, -.15), (-.94, .94, 2.85)]
            for j, (left, right, base) in enumerate(strips):
                panel(f'{side}/Rotunda/{i}/{j}', [left, base, radius], [right, height, radius + .68], frame)

        if trial.CHEST_ROOM not in end['rooms']:
            continue
        # The kitchen and bedroom are mirrored. Keep a gap on the rotunda
        # side only. Both far shutters are permanently closed.
        room = end['rooms'][trial.CHEST_ROOM]['bounds']
        x0, _, z0 = room['min']
        x1, top, z1 = room['max']
        for name, z in (('North', z0), ('South', z1)):
            panel(f'{side}/{name}', [x0 - .2, floor - .2, z - .26], [x1 + .2, top, z + .26])
        far = end['stop'][0]
        panel(side + '/EndDoor', [far - .33, floor - .2, z0], [far + .33, top, z1])
        x, _, z = end['join']
        for name, a, b in (('Left', z0, z - .94), ('Right', z + .94, z1)):
            panel(f'{side}/Jamb{name}', [x - .35, floor - .2, a], [x + .35, top, b])
        panel(side + '/Lintel', [x - .35, floor + 2.85, z - .94], [x + .35, top, z + .94])
    return added
