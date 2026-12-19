"""Two ascending Lake Hylia spans from the central island to the northwest rim."""
import math

import bridge_blueprint as bridges
from pedestal_quest import presence
import character_talk as talk
import valley_bean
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
DONORS = {
    SPAN: ('Land_LakeHrl_Bridge_A_02', 4449682179434113449),
    PILE: ('Land_LakeHrl_FarmPile_A_01', 16020891950610652735),
}
LADDER = 'LakeHyliaHousing_KakarikoLadder'
LADDER_SOURCE = 'Land_Kakariko_Ladder_A_05'
LADDER_MESH = LADDER_SOURCE + '__Physical'
LADDER_HASH = 13381688342155873792
LADDER_LIP = .15
TILE_HASH = 3225366418172461643
FOREST = 'Banc/ForestTemple/ForestTemple_Dynamic.bcett.byml.zs'
# Local +Z runs uphill on the tree-island model, from its foot to the
# lip at the central island. Fit each deck between its own endpoints.
DECK_RUN = 39.


def add(config, static, dynamic, lake, tables, resource, raw, path, api):
    from farore_well import identity
    from lake_details import make_runtime_actor, place
    from pond_zora import add_presence

    maps, report = lake['maps'], lake['report']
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

    # A_03 supplies the first six metres of planks on the original A_02
    # suspension span. Its own native mesh filters for the camera only.
    # Support the dip below the planks with short overlapping wood treads.
    boards = donor(dynamic, BOARD_HASH, 'Land_LakeHrl_Bridge_A_03')
    native_span = donor(dynamic, DONORS[SPAN][1], DONORS[SPAN][0])
    if any(boards[k] != native_span[k] for k in ('Translate', 'Rotate')):
        raise ValueError('Lake Hylia bridge entrance no longer shares the span origin')
    length = models[boards['Gyaml']]['ModelAabbMax']['Z']
    treads = []
    for i in range(10):
        top = -.06 - .09 * i
        treads.append(dict(min=[-1.42, top - .24, i * length / 10 - .03],
                           max=[1.42, top, (i + 1) * length / 10 + .03]))
    assets, _, _ = make_runtime_actor(BOARDS, boards['Gyaml'], None, tables, resource, raw, api,
                                      radii, slab_bounds=treads)
    maps.update(assets)
    sources[BOARDS] = dict(source_actor=boards['Gyaml'], source_scene=travel.ADULT + '_Dynamic',
                           source_hash=BOARD_HASH, collision_shape=treads)

    island = donor(dynamic, JUNCTION, 'Land_LakeHrl_Island_F_01')['Translate']
    tree = donor(dynamic, RIDGE_TREE, 'Land_LakeHrl_Tree_B_02')['Translate']
    rise = island[1] - native_span['Translate'][1]
    # Keep the island foot fixed. Lower the turn by 50 cm and bring the
    # bridge's high end down with it, eliminating the old 20 cm overlap step.
    west_y = island[1] + 1.
    lower = west_y + rise - .20 - .50
    upper = tree[1] + .12 - rise - .80
    cliff_y = tree[1] + .12 + .20
    if not 3. < upper - lower < 5.:
        raise ValueError('Lake switchback needs a climbable gap between landings')
    bx, bz = config['turn_xz']
    first_yaw = math.atan2(bx - island[0], bz - island[2])
    yaw = first_yaw - math.pi / 2
    turn = [0., yaw, 0.]

    def point(side, y, forward):
        return api.local_offset([bx, y, bz], turn, [side, 0., forward])

    def span(label, foot, heading, run, end_y):
        # Stretch toward the lower bank only. Keep the high end, ladder
        # and horizontal position of the crossing fixed.
        angle = [0., heading, 0.]
        foot = api.local_offset(foot, angle, [0., 0., -OVERLAP])
        run += OVERLAP
        climb = end_y - foot[1]
        scale = [1., climb / rise, run / DECK_RUN]
        deck = put(SPAN, label, foot, angle, scale)
        entrance = put(BOARDS, label + 'Boards', foot, angle, scale)
        return dict(deck, run=run, end=api.local_offset(foot, angle, [0., climb, run]), boards=entrance)

    # Back the bridge ends into the flat treads a little. Leave the
    # tombstone, grotto and both original bridge approaches unobstructed.
    start = api.local_offset(island, [0., first_yaw, 0.], [0., 0., 4.5])
    start[1] = west_y
    first = span('West', start, first_yaw, math.dist(start[::2], [bx, bz]) - 3.75, lower)
    second = span('North', point(0., upper, 6.7), yaw, config['north_run_m'], cliff_y)
    # Move the return mark three metres farther toward the cliff on
    # the centreline. This clears the entrance boards, so use the last
    # tread and give the player a little drop onto the native bridge.
    along = .65 * length * second['scale'][2] + 3.
    height = treads[-1]['max'][1] * second['scale'][1] + .45
    return_pos = api.local_offset(second['position'], turn, [0., height, along])
    landings = [put(TILE, 'Lower', point(0., lower - high, 0.), turn, [8/3, 1., 8/3]),
                put(TILE, 'Upper', point(0., upper - high, 5.2), turn, [2., 1., 1.2])]
    for label, landing in zip(('LowerBack', 'UpperBack'), landings):
        landing['underside'] = put(UNDERSIDE, label, landing['position'], [math.pi, yaw, 0.], landing['scale'])
    # The lookout's vertical ladder faces local +Z. Its climb mesh
    # extends 11 cm behind the rungs and meets the upper tile's near edge.
    donor(api.byml.loads(raw(api.fmt.STATIC)), LADDER_HASH, LADDER_SOURCE)
    assets, info = api.static_props.make(LADDER, LADDER_SOURCE, LADDER_MESH, tables, resource,
                                         raw, api, radii=radii, body_layer='GroundHighRes')
    maps.update(assets)
    sources[LADDER] = dict(info, source_scene=api.fmt.STATIC, source_hash=LADDER_HASH)
    native = models[LADDER_SOURCE]['ModelAabbMax']['Y']
    base = lower - .04
    ladder = put(LADDER, 'Ladder', point(0., base, 3.30),
                 [0., yaw + math.pi, 0.], [1., (upper + LADDER_LIP - base) / native, 1.])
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
    # Include the low point of the sag even after steepening the span.
    sensor = put('Area', 'Approach', [x, min(y - 4., upper - .5), z], turn, [3., 9., 3.])
    request = put('EventRequestActor', 'Crossing', [x, y, z], turn, [1.] * 3)
    event = talk.event_name(DEPART)
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': event}
    add_presence(static, valley_bean.LOGIC, [('Waterfall', sensor), ('Crossing', request)], used, maps, resource, api)
    chest = bridges.by_carpenter(travel.ADULT, report, static, (used, srts), maps, tables, resource, raw, api)
    maps[path] = api.byml.dumps(static)
    layer, = (row for row in report['scenes'][travel.ADULT] if row['path'] == path)
    layer['added'] += len(placements) + 2
    report['cliff_bridge'] = dict(blueprint_chest=chest, built_flag=bridges.BUILT,
                                  junction=JUNCTION, ridge_tree=RIDGE_TREE, sources=sources, placements=placements,
                                  spans=[first, second], rise_m=rise, landing_heights=[lower, upper],
                                  landings=landings, ladder=ladder, piles=piles, sensor=sensor, request=request,
                                  event=event, logic=valley_bean.LOGIC)
    return return_pos, [0., yaw + math.pi, 0.]
