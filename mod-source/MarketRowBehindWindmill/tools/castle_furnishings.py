"""Castle-only furnishings with native breakable jars among the fixed props."""
import math
import random

import castle_impa as impa
from lake_details import place


TAG = 'HyruleCastle_Inside'
GERUDO = 'Banc/GerudoFortress/GerudoFortress_Adult_Dynamic.bcett.byml.zs'
SOURCES = {
    'CouncilChair': ('Land_Gerudo_FortressChair_B_01', GERUDO, 1002059513902486399, None),
    'AudienceRug': ('Land_GerudoTraining_Carpet_A_01',
                    'Banc/GerudoTrainingGround/GerudoTrainingGround_Dynamic.bcett.byml.zs', 1203839962183949199, None),
    'Crate': ('Obj_BrokenBox_A_01', GERUDO, 4127942712380630686, 'Obj_BrokenBox_A_04__Physical'),
}
POT = 'Obj_Pot_A_07'
POT_DROP = 'Obj_Heart'
POT_SCENE = 'Banc/ShadowTemple/ShadowTemple_Static.bcett.byml.zs'
POT_HASH = 942717339458442898
POT_SHAPE = 'TwnObj_Village_SheikerPot_A_S_Act_01__Collision'


def place_pot(dynamic, name, at, rot, scale, used, srts, api):
    item = place(dynamic, POT, name, at, rot, scale, used, srts, api)
    dynamic['Actors'][-1].update(IsPhysicsStable=True, Dynamic={'Drop__DropActor': POT_DROP})
    return item


REUSED = {
    'Candelabrum': ('Land_HrlCastle_CandleStick_B_01', 'Land_HrlCastle_CandleStick_B_01',
                   'Banc/HyruleCastle/HyruleCastle_Dynamic.bcett.byml.zs', 12079742619981528620, True),
    'Table': ('LakeHyliaHousing_Furnishing_Land_LonLon_Interior_A_01', 'Land_LonLon_Interior_A_01',
              'Banc/HyruleField/HyruleField_Child_Dynamic.bcett.byml.zs', 10993044544121308815, True),
    'Barrel': ('LakeHyliaHousing_Furnishing_Land_LonLon_FieldProp_A_10', 'Land_LonLon_FieldProp_A_10',
               'Banc/HyruleField/HyruleField_Adult_Dynamic.bcett.byml.zs', 2211369033632364960, True),
    'Banner': ('MarketRowWindmill_LookoutBanner', 'Land_HyruleCastle_Courtyard_BlueFlag_A_02',
               'Banc/HyruleCastle/HyruleCastle_Dynamic.bcett.byml.zs', 12871382752846742828, False),
    'Sconce': ('Land_HrlCastle_CandleStick_A_01', 'Land_HrlCastle_CandleStick_A_01',
               'Banc/HyruleCastle/HyruleCastle_Dynamic.bcett.byml.zs', 9502226559518446597, False),
}
REUSED.update({
    'Stove': ('LakeHyliaHousing_Furnishing_Land_Kakariko_CookingStove_A_01', 'Land_Kakariko_CookingStove_A_01',
              'Banc/KakarikoVillage/KakarikoVillage_Adult_Dynamic.bcett.byml.zs', 1483754374354264417, True),
    'FlagLine': ('LakeHyliaHousing_PondHouseFlag', 'Land_HrlCity_House_F_Flag_01',
                 'Banc/Market/Market_Child_Dynamic.bcett.byml.zs', 14540297459985668347, False),
    'SmallPan': ('LakeHyliaHousing_Furnishing_Obj_Kakariko_CookingPot_A_01', 'Obj_Kakariko_CookingPot_A_01',
                 'Banc/KakarikoVillage/KakarikoVillage_Adult_Dynamic.bcett.byml.zs', 4927118430336731671, False),
    'LargePan': ('LakeHyliaHousing_Furnishing_Obj_Kakariko_CookingPot_A_02', 'Obj_Kakariko_CookingPot_A_02',
                 'Banc/KakarikoVillage/KakarikoVillage_Adult_Dynamic.bcett.byml.zs', 17687901753934213446, False),
})
FIRE = 'Land_Graveyard_Interior_A_01'
KAKARIKO_STOVE_SCENE = 'Banc/KakarikoVillage/KakarikoVillage_Adult_Dynamic.bcett.byml.zs'
STOVE_FIRES = (5653982337323639513, 8815294759347689634)
PACK_ACTORS = tuple(f'{TAG}_{role}' for role in SOURCES)
SOLID_MADAM = ('Bookcase', 'Hearth', 'Sofa', 'TeaTable')
TEA_CHAIR_GAP = .10
SEAT_DROP = .05
PADDED_SEAT_RISE = .013


def footprint_axes(yaw):
    return ((math.cos(yaw), -math.sin(yaw)), (math.sin(yaw), math.cos(yaw)))


def dot_xz(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def footprint_reach(half_size, axes, direction):
    return sum(half * abs(dot_xz(axis, direction)) for half, axis in zip(half_size, axes, strict=True))


def tucked_chair_radius(table_half, table_yaw, chair_half, angle):
    """Place the facing seat at first contact of the two OBBs, plus a small gap."""
    table_axes, chair_axes = footprint_axes(table_yaw), footprint_axes(angle + math.pi)
    radial = footprint_axes(angle)[1]
    return min((footprint_reach(table_half, table_axes, axis) + footprint_reach(chair_half, chair_axes, axis)
                + TEA_CHAIR_GAP) / projection for axis in (*table_axes, *chair_axes)
               if (projection := abs(dot_xz(radial, axis))) > 1e-8)


def add(scene, dynamic, pivot, outer, layout, walls, columns, used, srts, maps, tables, resource, raw, api, radii, *, support,
        blockers, routes, treasury, corridor_assets):
    from light_temple_decor import REPEATED_PROP_HEADROOM

    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    assets = {role: corridor_assets[role] for role in ('CushionedChair', 'ApothecaryShelf', 'ApothecaryWorktable')}
    scenes = {}

    def check(source, path, source_hash):
        if path not in scenes:
            scenes[path] = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(path))['Actors']}
        if scenes[path].get(source_hash) != source:
            raise ValueError(f'Unexpected castle furnishing {source}')

    for role, (source, path, source_hash, shape) in SOURCES.items():
        name = f'{TAG}_{role}'
        check(source, path, source_hash)
        output, item = api.static_props.make(name, source, shape or source + '__Physical', tables, resource, raw, api,
                                            radii=radii, instance_headroom=REPEATED_PROP_HEADROOM)
        maps.update(output)
        assets[role] = dict(item, source_scene=path, source_hash=source_hash)
    for role, (actor, source, path, source_hash, physical) in REUSED.items():
        if actor not in models:
            raise ValueError(f'{actor} must be prepared before the castle')
        check(source, path, source_hash)
        assets[role] = dict(actor=actor, source_actor=source, source_scene=path, source_hash=source_hash,
                            physical=physical)

    check(POT, POT_SCENE, POT_HASH)
    assets['WhitePot'] = dict(actor=POT, source_actor=POT, source_scene=POT_SCENE, source_hash=POT_HASH,
                              physical=True, breakable=True, collision_shape=POT_SHAPE)
    custom_models, market = impa.prepare(maps, tables, resource, raw, api, market=True,
                                         roles=impa.MARKET_INSTALLED, solid_roles=SOLID_MADAM)
    assets.update(market)
    models.update({m['__RowId']: m for m in custom_models.values()})
    candle = 'Land_ShadowTemple_CandleStick_A_01'
    assets['SmallCandle'] = dict(actor=candle, source_actor=candle, physical=False)

    def fitted(role, x, z, *, yaw=0., rise=.023, scale=1.):
        item = assets[role]
        model = models[item.get('model_actor', item['source_actor'])]
        rot = [0., yaw, 0.]
        srt = [scale] * 3 if isinstance(scale, (int, float)) else scale
        at = api.static_props.fit(model, [pivot[0] + x, pivot[2] + z], pivot[1] + rise, rot, srt, api)
        return at, rot, srt, api.market_groups.bounds(model, rot, srt, at, api)

    def put(group, role, number, x, z, **fit):
        item = assets[role]
        if role in ('TeaTable', 'CouncilChair'):
            fit['scale'] = fit.get('scale', 1.) * (1.10 if role == 'TeaTable' else 1.20)
        if role == 'CouncilChair':
            fit['rise'] = fit.get('rise', .023) - SEAT_DROP
        if role == 'CushionedChair':
            fit['rise'] = PADDED_SEAT_RISE
        at, rot, srt, bounds = fitted(role, x, z, **fit)
        label = f'{TAG}/Furnishing/{group}/{role}/{number}'
        if role == 'WhitePot':
            placed = place_pot(dynamic, label, at, rot, srt, used, srts, api)
        else:
            # The stock stand inherits the always-lit burn actor. The
            # old scenery-only clone removed its ELink flame entirely.
            layer = dynamic if role == 'Candelabrum' else scene
            placed = place(layer, item['actor'], label, at, rot, srt, used, srts, api)
        return dict(placed, role=role, actor=item['actor'], floor_y=pivot[1], bounds=bounds)

    def mount(group, role, n, wall, axis, direction, fraction, height, scale):
        # Find the actual outward face of the thin skins. Hang the mount just
        # in front and center it on the portion of the wall chosen for it.
        edge = 'max' if direction > 0 else 'min'
        guide = {e: [extreme(p.get('visual_bounds', p['bounds'])[e][i] for p in walls[wall]) for i in range(3)]
                 for e, extreme in (('min', min), ('max', max))}
        across = 2 if axis == 0 else 0
        zface = guide[edge][axis]
        along = guide['min'][across] + (guide['max'][across] - guide['min'][across]) * fraction
        model = models[assets[role]['source_actor']]
        depth = scale * (model['ModelAabbMax']['Z'] - model['ModelAabbMin']['Z'])
        gap = .035 if role == 'Sconce' else .095
        normal = zface + direction * (depth / 2 + gap)
        x, z = (normal, along) if axis == 0 else (along, normal)
        yaw = direction * math.pi / 2 if axis == 0 else (0. if direction > 0 else math.pi)
        item = put(group, role, n, x - pivot[0], z - pivot[2], yaw=yaw, rise=height, scale=scale)
        return dict(item, support=wall, clearance_m=gap, face_axis=axis, face_direction=direction, plane=zface)

    audience, parlors, banners, additional_banners, sconces, candlelight = {}, {}, {}, {}, {}, []
    layout = layout['furnishing']
    throne_x, throne_z = layout['throne']
    podium = 3 * layout['throne_dais']['step_height']
    carpet = put('East/Throne', 'AudienceRug', 0, throne_x, throne_z, rise=podium, scale=[1.57, 1., 1.68])
    on_carpet = carpet['bounds']['max'][1] - pivot[1]
    throne_layout = layout['throne_dais']
    thrones = []
    for i, side in enumerate((-1, 1)):
        chair_z = throne_z + side * throne_layout['chair_offset_m']
        frame = put('East/Throne', 'CouncilChair', i, throne_x, chair_z, rise=on_carpet + .03,
                    yaw=-math.pi / 2, scale=throne_layout['frame_scale'] / 1.20)
        parts = {'frame': frame}
        for part, role in (('back', 'ThroneBack'), ('seat', 'ThroneSeat')):
            upholstery = assets[role]
            box, anchor = upholstery['upright_bounds'], upholstery['upholstery_bounds']
            match = (frame['bounds']['max'][2] - frame['bounds']['min'][2]) / upholstery['full_chair_width_m']
            previous_size = 1.10 * match
            size = previous_size * throne_layout['cushion_scale']
            # Recover each cushion's fitted center in the previous shared
            # frame. Turning around its own center keeps the back upright
            # and leaves the seat's 15 cm setback in place.
            setback = throne_layout['seat_setback_m'] if part == 'seat' else 0.
            across_x = pivot[0] + throne_x - throne_layout['upholstery_forward_m'] + setback
            anchor_x, anchor_z = [(anchor['min'][j] + anchor['max'][j]) / 2 for j in (0, 2)]
            local_x, local_y, local_z = [(box['min'][j] + box['max'][j]) / 2 for j in range(3)]
            lower = frame['bounds']['min'][1] + throne_layout['upholstery_seat_m'] * frame['scale'][0]
            center = [
                across_x + previous_size * (anchor_z - local_z),
                lower + previous_size * (local_y - anchor['min'][1]) + throne_layout['cushion_lift_m'],
                pivot[2] + chair_z + previous_size * (local_x - anchor_x),
            ]
            pos = [center[0] - size * local_z, center[1] - size * local_y, center[2] + size * local_x]
            rot, srt = [0., math.pi / 2 - impa.THRONE_YAW, 0.], [size] * 3
            cut = place(scene, upholstery['actor'], f'{TAG}/Furnishing/East/Throne/{i}/{role}',
                        pos, rot, srt, used, srts, api)
            bounds = {edge: [pos[0] + size * box[edge][2], pos[1] + size * box[edge][1],
                             pos[2] - size * box[opposite][0]]
                      for edge, opposite in (('min', 'max'), ('max', 'min'))}
            if bounds['max'][0] > frame['bounds']['max'][0] + .02:
                raise ValueError(f'The {role} extends behind the wood frame')
            parts[part] = dict(cut, role=role, actor=upholstery['actor'], bounds=bounds, frame=frame['hash'],
                               matched_scale=match, floor_y=pivot[1])
        thrones.append(parts)
    north, south = ([chair['frame']['bounds'] for chair in thrones])
    if south['min'][2] - north['max'][2] < .30 or not all(
            carpet['bounds']['min'][j] < box['min'][j] < box['max'][j] < carpet['bounds']['max'][j]
            for box in (north, south) for j in (0, 2)):
        raise ValueError('The two throne frames need a gap and must both fit on the dais carpet')
    pair = {edge: [op(north[edge][j], south[edge][j]) for j in range(3)]
            for edge, op in (('min', min), ('max', max))}
    audience['East'] = [
        carpet, *(chair['frame'] for chair in thrones),
        *(put('East/Throne', 'Candelabrum', i, dx, dz, rise=.009)
          for i, (dx, dz) in enumerate(throne_layout['floor_torches_xz'])),
    ]

    dining_x, dining_z = layout['dining']
    feast = put('East/Banquet', 'Table', 0, dining_x, dining_z, scale=[1.95, 1., 1.52])
    seats = []
    for i, u in enumerate((-3.15, -2.10, -1.05, 0., 1.05, 2.10, 3.15)):
        for side in (-1, 1):
            v = side * 1.80
            seats.append(put('East/Banquet', 'CouncilChair', f'Side/{i}/{side}', dining_x + u, dining_z + v,
                             yaw=0. if side < 0 else math.pi, scale=.92))
    seats.append(put('East/Banquet', 'CouncilChair', 'Head', dining_x + 4.52, dining_z, yaw=-math.pi / 2, scale=.96))
    seats.append(put('East/Banquet', 'CouncilChair', 'Foot', dining_x - 4.59, dining_z, yaw=math.pi / 2, scale=.90))
    parlors['East/North'] = [feast, *(dict(chair, table=feast['hash']) for chair in seats)]

    # Three double-sided stacks. Separate the backs by 8 cm and the adjacent
    # cases by 12 cm. Leave an aisle behind the ends as well as between rows.
    case = models[assets['Bookcase']['model_actor']]
    case_scale = layout['library_scale']
    depth = (case['ModelAabbMax']['Z'] - case['ModelAabbMin']['Z']) * case_scale
    width = (case['ModelAabbMax']['X'] - case['ModelAabbMin']['X']) * case_scale
    library = []
    for i, x in enumerate(layout['library_rows']):
        row = []
        for j, side in enumerate((-1, 1)):
            # Continue both faces of the outside stacks into the hall. The
            # middle stack stops short of the center pillar.
            for k in range(2 if i == 1 else 4):
                piece = put('West/Stacks', 'Bookcase', f'{i}/{j}/{k}', x + side * (depth + .08) / 2,
                            layout['library_center_z'] + (k - .5) * (width + .12),
                            yaw=side * math.pi / 2, scale=case_scale)
                row.append(piece)
        library.append(row)
    parlors['West/North'] = [p for row in library for p in row]

    # Seat groups and the casegoods are deliberately offset from the axial
    # walkways. Heights for objects on other objects come from the fitted top.
    for room, pieces in layout['room_pieces'].items():
        for i, (role, x, z, yaw, scale) in enumerate(pieces):
            if role == 'Bookcase':
                scale *= case_scale
            parlors.setdefault(room, []).append(put(room, role, i, x, z, yaw=math.radians(yaw), scale=scale))

    tea_groups = []

    def half_footprint(role, scale):
        asset = assets[role]
        model = models[asset.get('model_actor', asset['source_actor'])]
        return tuple((model['ModelAabbMax'][axis] - model['ModelAabbMin'][axis]) * scale / 2 for axis in 'XZ')

    table_half = half_footprint('TeaTable', .90 * 1.10)
    chair_half = half_footprint('CouncilChair', .78 * 1.20)
    for i, (room, x, z, count) in enumerate(layout['tea_groups']):
        table_yaw = .17 * (i % 3 - 1)
        table = put(room + '/Tea', 'TeaTable', i, x, z, yaw=table_yaw, scale=.90)
        chairs = []
        for seat in range(count):
            angle = 2 * math.pi * seat / count + .20 * (i % 3 - 1)
            radius = tucked_chair_radius(table_half, table_yaw, chair_half, angle) if room == 'East/Middle' else 1.48
            chairs.append(put(room + '/Tea', 'CouncilChair', f'{i}/{seat}',
                              x + radius * math.sin(angle), z + radius * math.cos(angle),
                              yaw=angle + math.pi, scale=.78))
        parlors.setdefault(room, []).extend([table, *(dict(chair, table=table['hash']) for chair in chairs)])
        tea_groups.append(dict(room=room, table=table, seats=chairs))

    width_flags = models[assets['FlagLine']['source_actor']]
    stock_span = width_flags['ModelAabbMax']['X'] - width_flags['ModelAabbMin']['X']
    flag_lines = []
    for row, parity in (('North', 0), ('South', 1)):
        names = [f'East/Colonnade/{i}' for i in range(parity, 8, 2)]
        for i, (first, last, rise) in enumerate(zip(names[:-1], names[1:], layout['pennant_heights'][row], strict=True)):
            a, _, az = columns[first][0]['position']
            b, _, bz = columns[last][0]['position']
            if not math.isclose(az, bz, abs_tol=.001):
                raise ValueError(f'Festive {row} pennants must follow their pillar row')
            flag = put(f'East/FeastFlags/{row}', 'FlagLine', i, (a + b) / 2 - pivot[0], az - pivot[2],
                       rise=rise, scale=[(b - a - .16) / stock_span, .9, .88])
            flag_lines.append(dict(flag, row=row, supports=[first, last]))
    pillar_banners = []
    for i, name in enumerate(('East/Colonnade/0', 'East/Colonnade/2', 'East/Colonnade/4')):
        stones = columns[name]
        face = max(p['bounds']['max'][2] for p in stones)
        cx = stones[0]['position'][0]
        stock = models[assets['Banner']['source_actor']]
        size = .40
        depth_z = size * (stock['ModelAabbMax']['Z'] - stock['ModelAabbMin']['Z'])
        banner = put('East/FeastPillars', 'Banner', i, cx - pivot[0], face + depth_z / 2 + .05 - pivot[2],
                     rise=2.76 if i == 1 else 3.15, scale=size)
        pillar_banners.append(dict(banner, support=name, plane=face))

    # Preserve the route down the center of the far east treasury. The stove
    # is centered over the stock chest anchor, not over the shutter or stairs.
    chest = treasury['interior']['chest_anchor']
    stove = put('East/Treasury', 'Stove', 0, chest[0] - pivot[0], chest[2] - pivot[2],
                rise=chest[1] - pivot[1] - .12, scale=[.89, 1., 1.22])
    pots = [put('East/Treasury/Stovetop', role, i, chest[0] - pivot[0] + dx, chest[2] - pivot[2] - .04,
                rise=stove['bounds']['min'][1] - pivot[1] + height, yaw=yaw, scale=.88)
            for i, (role, dx, height, yaw) in enumerate((
                ('SmallPan', .53, .757, 0.), ('LargePan', -.27, .814, math.radians(79.))))]
    fires = []
    for i, (source_hash, pan) in enumerate(zip(STOVE_FIRES, pots, strict=True)):
        check(FIRE, KAKARIKO_STOVE_SCENE, source_hash)
        at = [(pan['bounds']['min'][0] + pan['bounds']['max'][0]) / 2,
              stove['bounds']['min'][1] + .15, chest[2] + .09]
        fire = place(dynamic, FIRE, f'{TAG}/StoveFire/{i}', at, [0.] * 3, [.88] * 3, used, srts, api)
        fires.append(dict(fire, actor=FIRE, source_hash=source_hash, source_scene=KAKARIKO_STOVE_SCENE))
    candlelight.append(dict(name=f'{TAG}_StoveGlow', position=[chest[0], stove['bounds']['min'][1] + .43, chest[2] + .48]))
    end_storage = []
    for i, (role, dx, dz, yaw, scale) in enumerate(layout['treasury_storage']):
        end_storage.append(put('East/Treasury/Storage', role, i, chest[0] - pivot[0] + dx, chest[2] - pivot[2] + dz,
                               yaw=math.radians(yaw), scale=scale, rise=chest[1] - pivot[1] - .09))
    accent_candles = []
    for i, (room, x, z, yaw) in enumerate(layout['barrel_tables']):
        barrel = put(room + '/SideTable', 'Barrel', i, x, z, yaw=math.radians(yaw), scale=.90)
        parlors.setdefault(room, []).append(barrel)
        accent_candles.append(put(room + '/SideTable', 'SmallCandle', i, x + .08, z - .07,
                                  rise=barrel['bounds']['max'][1] - pivot[1] + .006, scale=.9))
    candlelight += [dict(name=f'{TAG}_RoomCandle_{i}',
                         position=[sum(p['bounds'][k][0] for k in ('min','max')) / 2, p['bounds']['max'][1] + .025,
                                   sum(p['bounds'][k][2] for k in ('min','max')) / 2])
                    for i,p in enumerate(accent_candles)]
    screens = dict(library=library, banquet=feast, banquet_seats=seats, flag_lines=flag_lines,
                   tea_groups=tea_groups, pillar_banners=pillar_banners,
                   treasury=dict(stove=stove, pots=pots, fire=fires, storage=end_storage, chest_anchor=chest),
                   accent_candles=accent_candles)

    for label, sign in (('West', -1), ('East', 1)):
        # The thin stone skin sits at the front of the fitted shoulder.
        # Nothing projects into the Trial door.
        banners[label] = []
        model = models[assets['Banner']['source_actor']]
        size = .43
        half = size * (model['ModelAabbMax']['Z'] - model['ModelAabbMin']['Z']) / 2
        for n, shoulder in enumerate(('NorthTrialShoulder', 'SouthTrialShoulder')):
            name = f'{label}/{shoulder}'
            run = walls[name]
            face = (min(p['bounds']['min'][0] for p in run) if sign > 0 else
                    max(p['bounds']['max'][0] for p in run))
            lo = min(p['bounds']['min'][2] for p in run)
            hi = max(p['bounds']['max'][2] for p in run)
            result = put(f'{label}/Trial', 'Banner', n, face - pivot[0] - sign * (half + .10),
                         (lo + hi) / 2 - pivot[2], yaw=-sign * math.pi / 2, rise=2.8, scale=size)
            banners[label].append(dict(result, support=name, clearance_m=.10))

        group = f'{label}/Mounted'
        # Seen from the reading nook, the low-X side is to the right of
        # the sconce. Use that open stone rather than the top of the case.
        back_fraction = layout['library_banner_wall_fraction'] if label == 'West' else .79
        mounts = (('SouthFrontWall', -1, .46), ('SouthBack', -1, back_fraction))
        if label == 'East':
            mounts += (('NorthBack', 1, .12), ('NorthBack', 1, .86))
        additional_banners[label] = [mount(group, 'Banner', n, f'{label}/{wall}', 2, direction, f, 3.3, .46)
                                     for n, (wall, direction, f) in enumerate(mounts)]
        sconces[label] = []
        for wall, axis, direction, fractions in (
            ('NorthFrontWall', 2, 1, (.55,)), ('SouthFrontWall', 2, -1, (.17, .81)),
            ('NorthRearWall', 2, 1, (.20, .58, .85)), ('SouthRearWall', 2, -1, (.24, .65)),
            ('NorthSideFar', 0, -sign, (.43, .76)), ('SouthSideFar', 0, -sign, (.38, .69)),
            ('SouthBack', 2, -1, (.53, .93)),
        ):
            for i, fraction in enumerate(fractions):
                sconce = mount(group, 'Sconce', f'{wall}/{i}', f'{label}/{wall}', axis, direction, fraction, 2.6, .96)
                sconces[label].append(sconce)
                box = sconce['bounds']
                point = [(a + b) / 2 for a, b in zip(box['min'], box['max'], strict=True)]
                point[axis] += direction * .22
                point[1] = box['max'][1] + .02
                candlelight.append(dict(name=f'{TAG}_WingSconce_{label}_{wall}_{i}', position=point))

    # Seeded scatter keeps the groups irregular, repeatable and out of the
    # main paths. Floor coverage and the measured bodies veto every sample.
    occupied = list(blockers)
    occupied += [piece['bounds'] for groups in (audience, parlors) for group in groups.values()
                 for piece in group if piece['role'] != 'AudienceRug']
    segments = [(a, b) for route in routes for a, b in zip(route, route[1:])]
    clutter = {}

    def segment_distance(x, z, a, b):
        px, pz = a
        dx, dz = b[0] - px, b[1] - pz
        plane = (dx * (x - px) + dz * (z - pz)) / (dx * dx + dz * dz) if dx or dz else 0.
        t = min(1., max(0., plane))
        return math.hypot(x - px - dx * t, z - pz - dz * t)

    def is_open(bounds):
        lo, hi = bounds['min'], bounds['max']
        for x in (lo[0], hi[0]):
            for z in (lo[2], hi[2]):
                if not any(b['min'][0] <= x <= b['max'][0] and b['min'][2] <= z <= b['max'][2] for b in support):
                    return False
        if any(all(lo[i] < b['max'][i] + .12 and hi[i] > b['min'][i] - .12 for i in (0, 2)) for b in occupied):
            return False
        radius = math.hypot(hi[0] - lo[0], hi[2] - lo[2]) / 2
        x, z = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        return all(segment_distance(x, z, a, b) > .84 + radius for a, b in segments)

    kinds = {'p': 'WhitePot', 'b': 'Barrel', 'c': 'Crate'}
    for zone, clusters in layout['clutter_clusters'].items():
        rng = random.Random(TAG + '/Clutter/' + zone)
        clutter[zone] = []
        for i, (offset, z, composition) in enumerate(clusters):
            sign = -1 if zone.startswith('West/') else 1
            x = offset if zone.endswith('/Main') else sign * (outer + offset)
            for j, kind in enumerate(composition):
                for _ in range(32):
                    px, pz = x + rng.uniform(-1.35, 1.35), z + rng.uniform(-1.2, 1.2)
                    role = kinds[kind]
                    scale = rng.uniform(.72, 1.11)
                    yaw = rng.uniform(-math.pi, math.pi)
                    bounds = fitted(role, px, pz, yaw=yaw, scale=scale)[3]
                    if not is_open(bounds):
                        continue
                    clutter[zone].append(put(f'{zone}/Clutter', role, f'{i}/{j}', px, pz, yaw=yaw, scale=scale))
                    occupied.append(bounds)
                    break
    screens['throne_seats'] = thrones
    screens['throne_pair_bounds'] = pair
    return dict(assets=assets, audience=audience, parlors=parlors, banners=banners, additional_banners=additional_banners,
                sconces=sconces, candlelight=candlelight, clutter=clutter, rooms=screens)
