"""Fit the entrance benches, reading area, service shelves and war room."""
import math

import castle_armory as armory
import castle_impa as impa
import castle_trial as trial
import island_flowers
from castle_dressing import route_clearance
from castle_furnishings import PADDED_SEAT_RISE, SEAT_DROP, dot_xz, footprint_axes, footprint_reach
from lake_details import place


TAG = 'HyruleCastle_Inside'
IMPA_ROLES = ('PlanningTable', 'Stool', 'Cupboard', 'Books', 'Bench', 'Jug', 'Rug')
SOLID = {'PlanningTable', 'Stool', 'Cupboard', 'Bench'}


def overlap(first, second, padding=.0):
    return all(first['min'][i] < second['max'][i] + padding and first['max'][i] > second['min'][i] - padding
               for i in (0, 2))


def add(static, plan, gallery, court, armory_plan, dressing, throne, war, used, srts, maps, tables, resource, raw, api, radii,
        *, corridor_assets):
    _, pieces = impa.prepare(maps, tables, resource, raw, api, roles=IMPA_ROLES, solid_roles=SOLID)
    furniture = plan['furniture']
    furniture['assets'].update({"Impa" + role: item for role, item in pieces.items()})
    furniture['assets'].update(corridor_assets)
    assets = furniture['assets'] | armory_plan['assets']
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    x, floor, z = plan['origin']

    def fit(role, name, center, ground, rotation, size, group):
        asset = assets[role]
        key = asset.get('model_actor', asset['source_actor'])
        model = models[key]
        scale = [size] * 3 if isinstance(size, (int, float)) else list(size)
        at = api.static_props.fit(model, center, ground, rotation, scale, api)
        record = place(static, asset['actor'], f'{TAG}/{group}/{name}', at, rotation, scale, used, srts, api)
        bounds = api.market_groups.bounds(model, rotation, scale, at, api)
        return dict(record, role=role, name=name, actor=asset['actor'], bounds=bounds)

    guard_feet = [
        dict(min=[item['position'][0] - .36, floor, item['position'][2] - .36],
             max=[item['position'][0] + .36, floor + 1.8, item['position'][2] + .36])
        for item in court['sentries']
    ]
    obstacles = [('guard', b) for b in guard_feet]
    obstacles += [(p['role'], p['bounds']) for entries in furniture['audience'].values()
                  for p in entries if p['role'] != 'AudienceRug']
    obstacles += [('spear rack', p['bounds']) for p in armory_plan['standing_racks'].values()]
    obstacles += [('throne stone', b) for b in furniture['rooms']['throne_dais']['footprints']]
    routes = [gallery['walking_route_xz'], *plan['routes_xz'].values()]
    halls = []
    def hall_prop(item, support, collection=halls):
        box = item['bounds']
        name, role = item['name'], item['role']
        if not any(all(b['min'][i] <= box['min'][i] < box['max'][i] <= b['max'][i] for i in (0, 2)) for b in support):
            raise ValueError(f'Royal furnishing {name} extends past the hall floor')
        if role != 'ImpaRug':
            for other, shape in obstacles:
                if overlap(box, shape, .09):
                    raise ValueError(f'Royal furnishing {name} touches {other}')
            if any(route_clearance(box, a, b) < .75 for route in routes for a, b in zip(route, route[1:])):
                raise ValueError(f'Royal furnishing {name} blocks an aisle')
            obstacles.append((name, box))
        collection.append(item)

    west = armory_plan['displays']['West']
    bench_model = models[assets['ImpaBench']['model_actor']]
    seat = throne['benches']
    half = .5 * seat['scale'] * (bench_model['ModelAabbMax']['X'] - bench_model['ModelAabbMin']['X'])
    corridor_floor = [p['bounds'] for p in plan['wings']['West']['floors']]
    for i, (index, (dz, angle, scale)) in enumerate(zip(seat['shield_positions'], seat['chairs'], strict=True)):
        z_mid = west['bench_marks'][index]
        item = fit('ImpaBench', f'ShieldBench{i}', [west['plane'] + half + seat['wall_gap_m'], z_mid],
                   floor + .025 - SEAT_DROP, [0.] * 3, seat['scale'], 'RoyalRooms')
        hall_prop(dict(item, wall_post=index), corridor_floor)
        bench_box = item['bounds']
        chair_x = (bench_box['min'][0] + bench_box['max'][0]) / 2
        chair = fit('CushionedChair', f'BenchChair{i}', [chair_x, z_mid + dz], floor + PADDED_SEAT_RISE,
                    [0., math.radians(angle), 0.], scale, 'RoyalRooms')
        hall_prop(dict(chair, beside_bench=item['hash']), corridor_floor)

    def center(item):
        box = item['bounds']
        return [(box['min'][i] + box['max'][i]) / 2 for i in (0, 2)]

    def supported(item, floors):
        return any(all(box['min'][i] <= item['bounds']['min'][i] <= item['bounds']['max'][i] <= box['max'][i]
                       for i in (0, 2)) for box in floors)

    reading = furniture['parlors']['West/South']
    table, = (p for p in reading if p['role'] == 'ApothecaryWorktable')
    original_chair, = (p for p in reading if p['role'] == 'CushionedChair')
    dx, dz, angle, size = throne['reading_chair']
    chair = fit('CushionedChair', 'ReadingChair', [x + dx, z + dz], floor + PADDED_SEAT_RISE,
                [0., math.radians(angle), 0.], size, 'Library')
    if any(overlap(chair['bounds'], p['bounds'], .10) for p in reading) or any(
            route_clearance(chair['bounds'], a, b) < .75 for route in routes for a, b in zip(route, route[1:])):
        raise ValueError('The angled reading chair does not leave enough room')
    reading.append(chair)
    cx, cz = center(table)
    rug = fit('ImpaRug', 'RoyalRug', [cx - .07, cz], floor + .008, [0.] * 3, throne['reading_rug_scale'], 'RoyalRooms')
    if not all(supported(item, corridor_floor) for item in (table, chair, rug)):
        raise ValueError('The reading furniture extends beyond its floor')
    # These are the contents of this exact worktable in the donor shop.
    # Sharing its transform keeps the books, vessels and herbs on the cloth.
    study = assets['ApothecaryStudySet']
    at, rotation, scale = (table[k] for k in ('position', 'rotation', 'scale'))
    item = place(static, study['actor'], f'{TAG}/Library/StudySet', at, rotation, scale, used, srts, api)
    bounds = api.market_groups.bounds(models[study['model_actor']], rotation, scale, at, api)
    if not supported(dict(bounds=bounds), [table['bounds']]) or abs(bounds['min'][1] - table['bounds']['max'][1]) > .012:
        raise ValueError('The apothecary study set does not fit the cloth table')
    reading_group = dict(table=table, seats=[original_chair, chair], rug=rug,
                         study_set=dict(item, role='ApothecaryStudySet', actor=study['actor'], bounds=bounds,
                                        support=table['hash']))

    throne_flowers = []
    royal_floor = [p['bounds'] for p in gallery['floors']['Middle']]
    door = plan['arch']['bounds']
    obstacles.append(('entrance arch', door))
    obstacles.append(('entrance candelabrum', plan['gate_candelabrum']['bounds']))

    def planter(label, cx, cz, angle, support, collection, outer_size=.92):
        rotation = [0., math.radians(angle), 0.]
        outer = fit('ApothecaryFloorPlanter', label, [cx, cz], floor + .009, rotation, outer_size, 'RoyalRooms')
        # Use the donor vessel's original rim as a reference but place only
        # the leaves and stems. The stems still start below the large pot's soil.
        asset = assets['ApothecaryGreenery']
        model = models[asset['model_actor']]
        ratio = outer_size / .92
        size = throne['flower_vase_scale'] * ratio
        lift = throne['planter_green_lift_m'] * ratio
        scale = [size] * 3
        vessel_rim = [-3.162, 1.505, .6035]
        soil = outer['bounds']['max'][1] - .080 * outer_size
        anchor_y = soil - .009 + lift
        local = api.local_offset([0.] * 3, rotation, [v * size for v in vessel_rim])
        at = [cx - local[0], anchor_y - local[1], cz - local[2]]
        nested = place(static, asset['actor'], f'{TAG}/RoyalRooms/{label}/Greenery', at, rotation, scale, used, srts, api)
        bounds = api.market_groups.bounds(model, rotation, scale, at, api)
        if not outer['bounds']['min'][1] < bounds['min'][1] <= soil < outer['bounds']['max'][1] < bounds['max'][1]:
            raise ValueError(f'The foliage is not rooted in its floor planter at {label}')
        greenery = dict(nested, role='ApothecaryGreenery', actor=asset['actor'], bounds=bounds,
                        anchor=[cx, anchor_y, cz], lift_m=lift, support=outer['hash'])
        hall_prop(dict(outer, greenery=greenery, soil_y=soil), support, collection)

    for label, cx, cz, angle in (
            ('EntryLeft', door['min'][0] - .70, door['max'][2] + .84, 12.),
            ('EntryRight', door['max'][0] + .70, door['max'][2] + 1.90, -11.),
            *((label, x + dx, z + dz, angle) for label, dx, dz, angle in throne['flowers_at_dais'])):
        planter(label, cx, cz, angle, royal_floor, throne_flowers)

    # Continue each existing planter line down the carpet, retaining the
    # pot-to-foliage ratio and the clear central approach to the steps.
    for label, dx, dz, angle in throne['flowers_at_dais']:
        for i in range(1, 4):
            planter(f'Aisle{label}{i}', x + dx - 1.8 * i, z + dz, angle,
                    royal_floor, throne_flowers, outer_size=.92 * .60)

    wing_flowers = []
    obstacles.extend((p['role'], p['bounds']) for family in ('parlors', 'clutter')
                     for group in furniture[family].values() for p in group if p['role'] != 'AudienceRug')
    obstacles.extend(('wall', p['bounds']) for p in plan['camera_walls'].values()
                     if p['bounds']['min'][1] < floor + .80)
    obstacles.extend(('pot', p['bounds']) for p in dressing['pots'])
    obstacles.extend(('library case', p['case']['bounds']) for p in furniture['rooms']['impa_shelves'])
    for label, wing, dx, dz, angle, *size in throne['flowers_in_wings']:
        support = [p['bounds'] for p in plan['wings'][wing]['floors']]
        planter(label, x + dx, z + dz, angle, support, wing_flowers, *size)

    library_planters = []
    ends = throne['library_planters']
    for index, label, angle in zip(ends['rows'], ('LibraryRowOuter', 'LibraryRowInner'), (8., -8.), strict=True):
        row = furniture['rooms']['library'][index]
        cx = (min(p['bounds']['min'][0] for p in row) + max(p['bounds']['max'][0] for p in row)) / 2
        front = max(p['bounds']['max'][2] for p in row)
        planter(label, cx, front + ends['distance_m'], angle, corridor_floor, library_planters, ends['scale'])
        pot = library_planters[-1]
        pot['flowers'] = []
        base = pot['bounds']['max'][1] + ends['rose_lift_m']
        model = models[island_flowers.WHITE]
        for side, dx, dz, turn, size in (('Left', -.145, .055, -.32, .64), ('Right', .16, -.045, .79, .59)):
            rot = [0., math.radians(angle) + turn, 0.]
            scale = [size] * 3
            rose_xz = [cx + dx, front + ends['distance_m'] + dz]
            pos = api.static_props.fit(model, rose_xz, base, rot, scale, api)
            rose = place(static, island_flowers.WHITE, f'{TAG}/RoyalRooms/{label}/{side}', pos, rot, scale, used, srts, api)
            pot['flowers'].append(dict(rose, actor=island_flowers.WHITE,
                                       bounds=api.market_groups.bounds(model, rot, scale, pos, api)))

    milk_jars = []
    for label, role, wing, dx, dz, angle, scale in throne['milk_jars']:
        support = royal_floor if wing == 'Main' else [p['bounds'] for p in plan['wings'][wing]['floors']]
        item = fit(role, label, [x + dx, z + dz], floor + .009,
                   [0., math.radians(angle), 0.], scale, 'RoyalRooms')
        hall_prop(item, support, milk_jars)

    middle = [group for group in furniture['rooms']['tea_groups'] if group['room'] == 'East/Middle']
    east_floor = [p['bounds'] for p in plan['wings']['East']['floors']]
    for i, group in enumerate(middle):
        rug = fit('ImpaRug', f'MiddleRug{i}', center(group['table']), floor + .008, [0.] * 3,
                  throne['middle_rug_scale'] * (1.10 if i == 1 else 1.), 'Tea')
        if not supported(rug, east_floor):
            raise ValueError('A tea rug overhangs its floor')
        group['rug'] = rug

    storage_room = plan['wings']['East']['trial']['rooms'][trial.ROUND]
    storage_cx, _, storage_cz = storage_room['position']
    service_aisle = plan['routes_xz']['East/LightTrial']
    cabinets, supplies, stacked = [], [], []

    def half_sizes(item):
        asset = assets[item['role']]
        model = models[asset.get('model_actor', asset['source_actor'])]
        return [(model['ModelAabbMax'][axis] - model['ModelAabbMin'][axis]) * item['scale'][i] / 2
                for i, axis in ((0, 'X'), (2, 'Z'))]

    def footprint(item):
        return center(item), footprint_axes(item['rotation'][1]), half_sizes(item)

    def floor_props_overlap(a, b):
        ac, aa, ah = footprint(a)
        bc, ba, bh = footprint(b)
        delta = [p - q for p, q in zip(ac, bc, strict=True)]
        return all(abs(dot_xz(delta, axis)) < footprint_reach(ah, aa, axis)
                   + footprint_reach(bh, ba, axis) + .11 for axis in (*aa, *ba))

    # The two octagonal rotundas share this stock geometry. Fit the rear edge
    # against the masonry and keep the east/west door faces clear.
    face_axes = {degree: footprint_axes(math.radians(degree)) for degree in range(0, 360, 45)}
    def wall_fit(center_xz, wall_plane, layout, height, group, min_gap):
        name, role, bearing, along, gap, front, size = layout
        if bearing in (90, 270) or not min_gap <= gap <= .80:
            raise ValueError(f'Invalid wall gap or doorway face for {name}')
        tangent, normal = face_axes[bearing]
        angle = math.remainder(math.radians(bearing + 180 - front), math.tau)
        axes = footprint_axes(angle)
        asset = assets[role]
        model = models[asset.get('model_actor', asset['source_actor'])]
        half = [(model['ModelAabbMax'][v] - model['ModelAabbMin'][v]) * size / 2 for v in 'XZ']
        depth = footprint_reach(half, axes, normal)
        shift = [a * along + b * (wall_plane - gap - depth) for a, b in zip(tangent, normal, strict=True)]
        if any(dot_xz(shift, outward) + footprint_reach(half, axes, outward) > wall_plane - clearance + 1.e-6
               for face, (_, outward) in face_axes.items()
               for clearance in (min_gap if face == bearing else .12,)):
            raise ValueError(f'{group} furnishing {name} extends past the angled wall')
        center = [a + b for a, b in zip(center_xz, shift, strict=True)]
        item = fit(role, name, center, height, [0., angle, 0.], size, group)
        return dict(item, wall_face=bearing, wall_gap_m=gap)

    wall_plane = throne['storage_wall_plane_m']
    for layout, located in ((throne['storage'], cabinets), (throne['storage_supplies'], supplies)):
        for mount in layout:
            item = wall_fit([storage_cx, storage_cz], wall_plane, mount, floor + .025, 'RoyalRooms', .16)
            name = item['name']
            if any(route_clearance(item['bounds'], a, b) < 1.05 for a, b in zip(service_aisle, service_aisle[1:])):
                raise ValueError(f'Storage furnishing {name} blocks the route to the kitchen')
            if any(floor_props_overlap(item, other) for other in (*cabinets, *supplies)):
                raise ValueError(f'Storage furnishing {name} touches another floor prop')
            located.append(item)

    cabinet = next(p for p in cabinets if p['name'] == 'PresentationCabinet')
    turn = cabinet['rotation'][1] - math.pi / 2  # retain the jug and books' old arrangement
    top = []
    def on_top(support, name, role, dx, dz, angle, scale, turn):
        cx, cz = center(support)
        at = api.local_offset([cx, 0., cz], [0., turn, 0.], [dx, 0., dz])
        item = fit(role, name, at[::2], support['bounds']['max'][1] + .008,
                   [0., math.radians(angle) + turn, 0.], scale, 'RoyalRooms')
        pc, pa, ph = footprint(item)
        cc, ca, ch = footprint(support)
        offset = [a - b for a, b in zip(pc, cc, strict=True)]
        if any(abs(dot_xz(offset, axis)) + footprint_reach(ph, pa, axis) > half
               for axis, half in zip(ca, ch, strict=True)):
            raise ValueError(f'Storage furnishing {name} overhangs its support')
        return dict(item, support=support['hash'])

    for args in throne['on_cabinet']:
        top.append(on_top(cabinet, *args, turn))
    for support_name, name, dx, dz, angle, size in throne['crate_lids']:
        support = next(p for p in supplies if p['name'] == support_name)
        stacked.append(on_top(support, name, 'Crate', dx, dz, angle, size, support['rotation'][1]))

    room = plan['wings']['West']['trial']['rooms'][trial.ROUND]
    box = room['bounds']
    rx, rz = [(box['min'][i] + box['max'][i]) / 2 for i in (0, 2)]
    pockets = plan['exhibits']['spirit']['pockets']
    route = [p for p in plan['routes_xz']['West/LightTrial'] if abs(p[0] - rx) <= 11.]
    standing = []

    def floor_prop(role, name, dx, dz, angle, size):
        drop = {'ImpaPlanningTable': war['table_drop_m'], 'ImpaStool': SEAT_DROP}.get(role, 0.)
        ground = floor + .023 - drop
        item = fit(role, name, [rx + dx, rz + dz], ground, [0., math.radians(angle), 0.], size, 'WarRoom')
        bounds = item['bounds']
        if any(math.hypot(px - rx, pz - rz) > 6.1 for px in (bounds['min'][0], bounds['max'][0])
               for pz in (bounds['min'][2], bounds['max'][2])):
            raise ValueError(f'War room {name} crosses the rotunda floor edge')
        if any(route_clearance(bounds, a, b) < 1.05 for a, b in zip(route, route[1:])):
            raise ValueError(f'War room {name} blocks the route to the treasury')
        if any(overlap(bounds, p['bounds'], .12) for p in standing) or any(
                overlap(bounds, p['statue']['bounds'], .12) for p in pockets.values()):
            raise ValueError(f'War room {name} hits another floor prop')
        standing.append(item)
        return item

    floor_prop('ImpaPlanningTable', 'PlanningTable', *war['table'])
    for i, layout in enumerate(war['stools']):
        floor_prop('ImpaStool', f'TableStool{i}', *layout)
    crates = [floor_prop('Crate', f'ArmoryCrate{i}', *layout) for i, layout in enumerate(war['crates'])]

    stand = war['bazaar_stand']
    cases = floor_prop('SupplyCases', 'BazaarSupplyCases', *stand['crate'])
    barrel = floor_prop('ProvisionBarrel', 'BazaarBarrel', *stand['barrel'])
    # The open case is built at a 14° angle inside the stock model. Align
    # the submerged weapons to its rim, not the broad world-space box.
    cavity_yaw = cases['rotation'][1] + math.radians(14)
    spears = fit('BazaarAxeDisplay', 'BazaarCratedSpears', center(cases), floor + .023 - stand['spear_sink_m'],
                 [0., cavity_yaw, 0.], stand['spear_scale'], 'WarRoom')
    _, axes, half = footprint(spears)
    for axis, width in zip(footprint_axes(cavity_yaw), (.84, 1.24), strict=True):
        if footprint_reach(half, axes, axis) > width * cases['scale'][0] / 2 - .025:
            raise ValueError('The crated spear group intersects the stock crate rim')
    if spears['bounds']['max'][1] <= cases['bounds']['max'][1] + .45:
        raise ValueError('The spear heads disappear inside their crate')

    # Four diagonal faces carry the floor racks. Recess the displays against
    # the stock stone faces, with no props in front of either doorway.
    wall_plane = war['wall_plane_m']
    for i, (face, along, gap) in enumerate(war['racks']):
        mount = (f'SpearStand{i}', 'Rack', face, along, gap,
                 math.degrees(armory.FRONT_YAW['Rack']), war['rack_scale'])
        rack = wall_fit([rx, rz], wall_plane, mount, floor + .023, 'WarRoom', .16)
        box = rack['bounds']
        if (any(route_clearance(box, a, b) < 1.05 for a, b in zip(route, route[1:]))
                or any(floor_props_overlap(rack, other) for other in standing)
                or any(overlap(box, p['statue']['bounds'], .12) for p in pockets.values())):
            raise ValueError(f'War room {rack["name"]} blocks the route or another floor prop')
        standing.append(rack)

    displays = []
    for i, (role, bearing, along, gap, rise, scale) in enumerate(war['shield_wall']):
        name = f'GuardShield{i}' if role == 'Shield' else f'ThreeShieldSet{i}'
        mount = (name, role, bearing, along, gap, math.degrees(armory.FRONT_YAW[role]), scale)
        item = wall_fit([rx, rz], wall_plane, mount, floor + rise, 'WarRoom', .02)
        if any(overlap(item['bounds'], p['bounds'], .10)
               and p['bounds']['max'][1] > item['bounds']['min'][1] - .14 for p in standing):
            raise ValueError(f'War room shield display {name} intersects a floor prop')
        displays.append(dict(item, support=room['hash']))

    crate = crates[2]
    crate_box = crate['bounds']
    lid = [(crate_box['min'][i] + crate_box['max'][i]) / 2 for i in (0, 2)]
    item = fit('Shield', 'CrateShield', lid, crate_box['max'][1] + .006,
               [0., 0., -math.pi / 2], .67, 'WarRoom')
    if not all(crate_box['min'][i] <= item['bounds']['min'][i] < item['bounds']['max'][i] <= crate_box['max'][i]
               for i in (0, 2)):
        raise ValueError('The loose shield overhangs its crate')
    displays.append(dict(item, support=crate['hash']))
    return dict(throne_room=halls, throne_flowers=throne_flowers, wing_flowers=wing_flowers, library_planters=library_planters,
                milk_jars=milk_jars, library_reading=reading_group,
                service_storage=dict(room=storage_room['hash'], center=[storage_cx, floor, storage_cz],
                                     wall_plane_m=wall_plane, cabinets=cabinets, cabinet_top=top,
                                     supplies=supplies, stacked=stacked),
                war_room=dict(center=[rx, floor, rz], wall_plane_m=wall_plane, furniture=standing, displays=displays,
                              bazaar_stand=dict(cases=cases, barrel=barrel, spears=spears,
                                                 sink_m=stand['spear_sink_m'])))
