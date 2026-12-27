"""Two ascending Lake Hylia spans from the central island to the northwest rim."""
import math

import bridge_blueprint as bridges
from pedestal_quest import presence
import character_talk as talk
import valley_bean
import stone_passage as stone
import waystone_travel as travel

DEPART = 'LakeHylia_ToMirageSea'
SPAN = 'LakeHyliaHousing_RisingBridge'
PILE = 'LakeHyliaHousing_BridgePile'
BOARDS = 'LakeHyliaHousing_BridgeBoards'
UNDERSIDE = 'LakeHyliaHousing_BridgeUnderside'
OVERLAP = 1.65
BOARD_HASH = 13834188533265416452
TILE = 'LakeHyliaHousing_CliffBridge'
JUNCTION = 5498910122289412707
RIDGE_TREE = 5766182628515396558
GUIDE = (travel.ADULT, 'Static', 3734365673621498795, 'Obj_GuidePost_A_01',
         'Obj_Kokiri_GuidePost_A_01__Stick_Bottom_01')
SIGN = 'MirageSea_CliffGuide'
# Two backdrop trees and the two shallow outcrops flanking the path.
# Keep the deep A_01 cliff, distant scenery and horse boundaries.
CLEARING = {
    travel.ADULT: (RIDGE_TREE, 8078039403931543698, 11450304362227518626, 12572680543862920135),
    travel.CHILD: (18097600233406237306, 14638970925384755542, 7203942938448036963, 6578990833686764922),
}
DONORS = {
    SPAN: ('Land_LakeHrl_Bridge_A_02', 4449682179434113449),
    BOARDS: ('Land_LakeHrl_Bridge_A_03', BOARD_HASH),
    PILE: ('Land_LakeHrl_FarmPile_A_01', 16020891950610652735),
}
LADDER = 'LakeHyliaHousing_KakarikoLadder'
LADDER_SOURCE = 'Land_DodongoCave_Ladder_A_03'
LADDER_SCENE = 'Banc/DodongoCavern/DodongoCavern_Dynamic.bcett.byml.zs'
LADDER_MESH = LADDER_SOURCE + '__Physical'
LADDER_HASH = 6793595534642614182
LADDER_LIP = .10  # Visible rails above the upper tread.
TRIGGER_HALF_DEPTH = 3.
ARRIVAL_CLEARANCE = 2.
TILE_HASH = 3225366418172461643
FOREST = 'Banc/ForestTemple/ForestTemple_Dynamic.bcett.byml.zs'
# Local +Z runs uphill on the tree-island model, from its foot to the
# lip at the central island. Fit each deck between its own endpoints.
DECK_RUN = 39.


def clear_path(area, static, dynamic, report, api):
    """Continue the bridge line on the rim in both eras, even before construction."""
    from farore_well import identity
    from lake_details import place

    ids = CLEARING[area]
    used, srts = identity((static, dynamic))
    bridge = report['cliff_bridge']
    span = bridge['spans'][1]
    expected = dict(zip(ids, ('Land_LakeHrl_Tree_B_02',) * 2 + ('Land_HrlField_Middle_Cliff_A_02',) * 2, strict=True))
    removed = {}
    for scene, layer, keys in ((dynamic, 'Dynamic', ids[:3]), (static, 'Static', ids[3:])):
        found = {a['Hash']: a for a in scene['Actors'] if a['Hash'] in keys}
        if found.keys() != set(keys):
            raise ValueError(f'Missing rim scenery in {area} {layer}')
        for key, actor in found.items():
            if actor['Gyaml'] != expected[key] or math.dist(actor['Translate'], span['end']) > 20.:
                raise ValueError(f'Unexpected Lake Hylia rim placement {key}')
        removed.update(found)
        scene['Actors'] = [a for a in scene['Actors'] if a['Hash'] not in found]
        if area == travel.ADULT:
            entry, = (row for row in report['scenes'][area] if row['path'].endswith(f'_{layer}.bcett.byml.zs'))
            entry['removed_stock_actor_hashes'].extend(keys)
            if layer == 'Dynamic':
                entry['added'] += 3
    ground = removed[ids[0]]['Translate'][1]
    if area == travel.ADULT:
        # Local +X continues the first span. Stand 65 cm inside the far
        # edge of the lower platform, clear of the ladder and its approach.
        foot = api.local_offset(bridge['landings'][0]['position'], span['rotation'], [3.35, 0., -.6])
        foot[1] = bridge['landing_heights'][0]
    else:
        # There is no switchback platform in the child era.
        foot = api.local_offset(span['end'], span['rotation'], [2.85, 0., 7.])
        foot[1] = ground + 2.05
    angle = span['rotation'][1] - math.pi / 2
    sign = place(dynamic, SIGN, area + '/' + SIGN, foot, [0., angle, 0.], [1.15] * 3, used, srts, api)
    dynamic['Actors'][-1].pop('Bakeable', None)
    if area == travel.ADULT:
        dynamic['Actors'][-1]['Presence'] = presence(bridges.BUILT)
    # A smaller second opening carries the sightline beyond the crest.
    def arch(label, distance, size, lift=0.):
        x, _, z = api.local_offset(span['end'], span['rotation'], [0., 0., distance])
        return place(dynamic, stone.ARCH, area + '/' + label, [x, ground + 2.35 + lift, z],
                     span['rotation'], size, used, srts, api)
    bridge['path'][area] = dict(sign=sign, removed=ids,
                                arch=arch('CliffArch', 8., [1.18, 1.17, .56]),
                                far_arch=arch('CliffArchFar', 17., [1.01, 1.02, .48], lift=.30))


def add(config, static, dynamic, lake, tables, resource, raw, path, api):
    from farore_well import identity
    import lake_cucco_companion as cucco
    from lake_details import make_runtime_actor, place
    from pond_zora import add_presence

    import snow_models
    maps, report = lake['maps'], lake['report']
    archway = snow_models.install(stone.ARCH, *stone.masonry(through=True), maps, tables, resource, raw, api,
                                  atlas=stone.ATLAS, painter=stone.paint, far=True)
    snow_models.camera_collision((stone.ARCH,), maps, resource, api)
    used, srts = identity((static, dynamic))
    placements = []

    def put(name, label, pos, rotation, scale):
        item = place(static, name, SPAN + '/' + label, pos, rotation, scale, used, srts, api)
        static['Actors'][-1]['Presence'] = presence(bridges.BUILT)
        placements.append(item['hash'])
        return item

    def donor(scene, key, name):
        actor, = (a for a in scene['Actors'] if a['Hash'] == key and a['Gyaml'] == name)
        return actor

    sources = {}
    radii = dict(calc=180., display=350., load=450.)
    for name, (source, key) in DONORS.items():
        donor(dynamic, key, source)
        assets, info = api.static_props.make(name, source, source + '__Physical', tables, resource, raw, api,
                                             radii=radii, instance_headroom=131072)
        maps.update(assets)
        sources[name] = dict(info, source_scene=travel.ADULT + '_Dynamic', source_hash=key)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    tile = donor(api.byml.loads(raw(FOREST)), TILE_HASH, 'Land_ForestTemple_TBoxPedestal_A_01')['Gyaml']
    high = models[tile]['ModelAabbMax']['Y']
    slab = dict(min=[-1.5, 0., -1.5], max=[1.5, high, 1.5])
    assets, _, _ = make_runtime_actor(TILE, tile, None, tables, resource, raw, api, radii, slab_bounds=slab)
    maps.update(assets)
    sources[TILE] = dict(source_actor=tile, source_hash=TILE_HASH, source_scene=FOREST, collision_shape=slab)

    # The pedestal has an open underside. Face a visual-only twin down
    # beneath each landing, keeping the top slab as the single floor.
    assets, info = api.static_props.make(UNDERSIDE, tile, None, tables, resource, raw, api,
                                         radii=radii, instance_headroom=131072)
    maps.update(assets)
    sources[UNDERSIDE] = dict(info, source_hash=TILE_HASH, source_scene=FOREST)

    # Match the stock A_02/A_03 pair. The old boxes started at -6 cm,
    # above even the highest part of the actual plank mesh (-68 cm).
    boards = donor(dynamic, BOARD_HASH, DONORS[BOARDS][0])
    native_span = donor(dynamic, DONORS[SPAN][1], DONORS[SPAN][0])
    if any(boards[k] != native_span[k] for k in ('Translate', 'Rotate')):
        raise ValueError('Lake Hylia bridge entrance no longer shares the span origin')

    _, _, key, source, shape = GUIDE
    maps[f'Pack/Actor/{SIGN}.pack.zs'], sources[SIGN], _ = cucco.check_prop(
        SIGN, source, path, key, 2.1, tables, resource, raw, api, shape_name=shape)

    island = donor(dynamic, JUNCTION, 'Land_LakeHrl_Island_F_01')['Translate']
    tree = donor(dynamic, RIDGE_TREE, 'Land_LakeHrl_Tree_B_02')['Translate']
    rise = island[1] - native_span['Translate'][1]
    # Establish the original bridge pitches and fixed landing heights
    # before applying the separate deck lifts.
    west_y = island[1] + 1.
    lower = west_y + rise - .20 - .50
    # This earlier lift includes the upper platform and ladder lip.
    upper = tree[1] + .12 - rise - .80 + config['upper_lift_m']
    cliff_y = tree[1] + .12 + .20 + config['upper_lift_m']
    if not 3. < upper - lower < 5.:
        raise ValueError('Lake switchback needs a climbable gap between landings')
    bx, bz = config['turn_xz']
    first_yaw = math.atan2(bx - island[0], bz - island[2])
    yaw = first_yaw - math.pi / 2
    turn = [0., yaw, 0.]

    def point(side, y, forward):
        return api.local_offset([bx, y, bz], turn, [side, 0., forward])

    def span(label, foot, heading, run, end_y, lift):
        # Stretch toward the lower bank only, keeping the high end's XZ.
        angle = [0., heading, 0.]
        foot = api.local_offset(foot, angle, [0., 0., -OVERLAP])
        run += OVERLAP
        climb = end_y - foot[1]
        scale = [1., climb / rise, run / DECK_RUN]
        # Translate the paired native meshes together, preserving their
        # pitch, overlap and the independent switchback platforms.
        foot[1] += lift
        deck = put(SPAN, label, foot, angle, scale)
        entrance = put(BOARDS, label + 'Boards', foot, angle, scale)
        return dict(deck, run=run, end=api.local_offset(foot, angle, [0., climb, run]), boards=entrance)

    # Back the bridge ends into the flat treads a little. Leave the
    # tombstone, grotto and both original bridge approaches unobstructed.
    start = api.local_offset(island, [0., first_yaw, 0.], [0., 0., 4.5])
    start[1] = west_y
    west_lift, north_lift = config['deck_lifts_m']
    first = span('West', start, first_yaw, math.dist(start[::2], [bx, bz]) - 3.75, lower, west_lift)
    second = span('North', point(0., upper, 6.7), yaw, config['north_run_m'], cliff_y, north_lift)
    landings = [put(TILE, 'Lower', point(0., lower - high, 0.), turn, [8/3, 1., 8/3]),
                put(TILE, 'Upper', point(0., upper - high, 5.2), turn, [2., 1., 1.2])]
    for label, landing in zip(('LowerBack', 'UpperBack'), landings):
        landing['underside'] = put(UNDERSIDE, label, landing['position'], [math.pi, yaw, 0.], landing['scale'])
    # The 4.625 m climb mesh extends past the 4.24 m visible ladder.
    # Fitting the mesh alone stops the rungs short of the dismount.
    donor(api.byml.loads(raw(LADDER_SCENE)), LADDER_HASH, LADDER_SOURCE)
    assets, info = api.static_props.make(LADDER, LADDER_SOURCE, LADDER_MESH, tables, resource,
                                         raw, api, radii=radii, body_layer='GroundHighRes')
    maps.update(assets)
    sources[LADDER] = dict(info, source_scene=LADDER_SCENE, source_hash=LADDER_HASH)
    native = models[LADDER_SOURCE]['ModelAabbMax']['Y']
    base = lower - .04
    ladder = put(LADDER, 'Ladder', point(0., base, 3.31),
                 [0., yaw + math.pi, 0.], [1., (upper + LADDER_LIP - base) / native, 1.])
    # Set the wooden faces behind the climb mesh and tuck their ends
    # inside the landings. Separate the open backs by 1 cm so even the
    # bevels cannot share a plane. Only the front needs a solid body.
    def width(model):
        return model['ModelAabbMax']['X'] - model['ModelAabbMin']['X']

    scale = [3. * width(models[LADDER_SOURCE]) / width(models[tile]), .32,
             (upper - .42 - base) / width(models[tile])]
    mid = (base + upper - .42) / 2
    ladder['front'] = put(TILE, 'LadderFront', point(0., mid, 3.55), [-math.pi / 2, yaw, 0.], scale)
    ladder['back'] = put(UNDERSIDE, 'LadderBack', point(0., mid, 3.56), [math.pi / 2, yaw, 0.], scale)
    piles = []
    for z, top, half in ((-3.35, lower, 3.35), (3.3, lower, 3.35), (4., upper, 2.55), (6.4, upper, 2.55)):
        for side in (-half, half):
            # Extend below the dry lake bed as well as the full-water surface.
            height = top - high - config['pile_bottom_y']
            piles.append(put(PILE, f'Pile{len(piles)}', point(side, top - high, z), turn,
                             [2.4, height / -models[PILE]['ModelAabbMin']['Y'], 2.4]))

    # Cross on the last third over the lake. A broad upright volume
    # spans both rails and the sag of the suspended deck, clear of the cliff.
    setback = config['trigger_setback_m']
    if not 8. <= setback < second['run'] / 2:
        raise ValueError('Keep the sea crossing over open water on the upper span')
    t = 1. - setback / second['run']
    x, y, z = [a + (b - a) * t for a, b in zip(second['position'], second['end'])]
    y -= north_lift - 1.
    # Include the low point of the sag even after steepening the span.
    sensor = put('Area', 'Approach', [x, min(y - 4., upper - .5), z], turn, [3., 9., TRIGGER_HALF_DEPTH])
    # Both ages face downhill on return. Leave a short walk before a
    # player turning around can enter the near face of the trigger.
    along = second['run'] - setback - TRIGGER_HALF_DEPTH - ARRIVAL_CLEARANCE
    height = along / second['run'] * (second['end'][1] - second['position'][1])
    return_pos = api.local_offset(second['position'], turn, [0., height, along])
    request = put('EventRequestActor', 'Crossing', [x, y, z], turn, [1.] * 3)
    event = talk.event_name(DEPART)
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': event}
    add_presence(static, valley_bean.LOGIC, [('Waterfall', sensor), ('Crossing', request)], used, maps, resource, api)
    chest = bridges.by_carpenter(travel.ADULT, report, static, (used, srts), maps, tables, resource, raw, api)
    maps[path] = api.byml.dumps(static)
    layer, = (row for row in report['scenes'][travel.ADULT] if row['path'] == path)
    layer['added'] += len(placements) + 2
    report['cliff_bridge'] = dict(blueprint_chest=chest, built_flag=bridges.BUILT,
                                  junction=JUNCTION, ridge_tree=RIDGE_TREE, path={}, archway=archway, sources=sources, placements=placements,
                                  spans=[first, second], rise_m=rise, landing_heights=[lower, upper],
                                  landings=landings, ladder=ladder, piles=piles, sensor=sensor, request=request,
                                  event=event, logic=valley_bean.LOGIC)
    return return_pos, [0., yaw + math.pi, 0.]
