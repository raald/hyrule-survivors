"""A walk-in shelter built from a fallen span, a beached hull and recovered timber."""
import math
from pathlib import Path

ROOF = 'PalmIsland_BridgeRoof'
PLANK = 'PalmIsland_SalvagedBoard'
PANEL = 'PalmIsland_Barricade'
LAMP = 'Land_Gerudo_FortressExteriorLamp_A_02'
TABLE_LAMP = 'MirageSea_Shelter_Baggage07'
DIEGO = 'PalmIsland_Diego'
PILLOW = 'Land_Kakariko_Pillow_A_01'
FLAT = (-math.pi / 2, 0., 0.)
DONORS = {
    ROOF: ('GerudoValley_Child', 'Dynamic', 6123670836720586990, 'Obj_GerudoValley_Bridge_A_03'),
    PLANK: ('GerudoFortress_Adult', 'Dynamic', 11942055326493999409, 'Land_Gerudo_FortressAbandonWood_A_05'),
    PANEL: ('GerudoFortress_Adult', 'Dynamic', 2079799994457759490, 'Land_GerudoValley_Barricade_A_01'),
    TABLE_LAMP: ('HountedWasteland_Adult', 'Static', 731999260795302545, 'Land_Desert_MerchantBaggage_A_07'),
}


def cat_pages(language):
    from textwrap import fill
    from castle_cat import highlight_name
    lines = {
        'en': ("Diego! Did you follow me all the way to the sea? You're the best!",
               "How did you end up out here? I'm so glad you're okay. Let's find you a fish!"),
        'de': ('Diego! Bist du mir bis ans Meer gefolgt? Du bist der Beste!',
               'Wie bist du bloß hergekommen? Gut, dass es dir gut geht! Suchen wir dir einen Fisch!'),
        'fr': ('Diego ! Tu m’as suivie jusqu’à la mer ? Tu es le meilleur !',
               'Comment es-tu arrivé ici ? Je suis si contente que tu ailles bien ! Allons te trouver un poisson !'),
        'es': ('¡Diego! ¿Me seguiste hasta el mar? ¡Eres el mejor!',
               '¿Cómo llegaste hasta aquí? ¡Me alegro de que estés bien! ¡Vamos a buscarte un pez!'),
        'it': ('Diego! Mi hai seguita fino al mare? Sei il migliore!',
               'Come sei arrivato fin qui? Sono così felice che tu stia bene! Cerchiamo un pesce per te!'),
    }
    import island_boat as ib
    from palm_island import sail_card

    offers = {
        'en': ('Diego sleeps on something that might be useful for the boat. Take it?', 'Yes.', 'No.', 'Diego is fast asleep.'),
        'de': ('Diego schläft auf etwas, das fürs Boot nützlich sein könnte. Mitnehmen?', 'Ja.', 'Nein.', 'Diego schläft tief und fest.'),
        'es': ('Diego duerme sobre algo que podría servir para el barco. ¿Te lo llevas?', 'Sí.', 'No.', 'Diego duerme a pierna suelta.'),
        'it': ('Diego dorme su qualcosa di utile per la barca. Lo prendi?', 'Sì.', 'No.', 'Diego dorme profondamente.'),
        'fr': ('Diego dort sur quelque chose qui pourrait servir au bateau. Le prendre ?', 'Oui.', 'Non.', 'Diego dort à poings fermés.'),
    }
    question, yes, no, sleep = offers.get(language, offers['en'])
    pages = {key: highlight_name(fill(line, 38, break_on_hyphens=False))
             for key, line in zip(('FoundYou', 'Fish'), lines.get(language, lines['en']))}
    return {**pages, 'Take': highlight_name(fill(question, 38)), 'Got': sail_card(ib.DIEGO, language),
            'Asleep': highlight_name(sleep), '0001': yes, '0002': no}


def configure_cat(chart):
    from evfl.util import make_index
    import island_boat as ib
    import lake_cucco_companion as cucco
    import outfit_state as state
    import pond_prize
    import pond_round
    import sky_course as race
    import waystone_travel as travel

    cucco.anonymous(chart)
    cards = {card.name: card for card in chart.events}
    event = travel.EventGraph(chart)
    for key in ('Fish', 'Asleep'):
        cards[key].data.nxt = make_index(None)
    old = cards['FoundYou']
    zelda = race.check(event, 'Zelda', state.PLAY_ZELDA, old, cards['Asleep'])
    greeting = race.check(event, 'Sheik', state.ACTIVE, old, zelda)
    owned = ib.UNLOCKS[ib.DIEGO]
    # Diego's is the one unlock that can happen while its rack is loaded.
    import skiff_model
    sample = skiff_model.SAMPLE_MODELS[ib.DIEGO]
    display = event.action('HangCloth', 'GameSystemActor', 'EventWaitForActorPresence',
                           {'ActorName': sample, 'InstanceName': sample, 'IsActorCreateRequest': True,
                            'IsWaitEnd': False}, greeting)
    credit = race.flag(event, 'TakeCloth', owned, True, display)
    receive = pond_prize.present(event, cards['Got'], ib.ITEMS[ib.DIEGO], 'Diego', credit)
    pond_round.choice(cards['Take'], event, {0: receive, 1: greeting}, default=1)
    chart.entry_points[0].main_event = make_index(race.check(event, 'HasCloth', owned, greeting, cards['Take']))


def compile_cat(destination, common):
    import character_talk as talk
    import waystone_travel as travel
    import outfit_state as state
    from light_temple_echo import Graph

    data = talk.interaction_graph(DIEGO, DIEGO, command='Wait')
    graph = Graph(data, common)
    adult = graph.native('BabyDodongo.brain.landbattle.module', 'QueryInvertBool', Bool=graph.read(travel.ERA))
    settled = graph.native('BabyDodongo.brain.landbattle.module', 'QueryInvertBool', Bool=graph.read(state.SWAPPING))
    allowed = graph.native('Amos.brain.landbattle.module', 'QueryLogicalConjunction', ValueA=adult, ValueB=settled)
    valid = graph.native('DoorChainLock.root', 'OneShotAttentionSenderChangeClientValid',
                         DoActionType=talk.TALK_ACTION, Bool=allowed)
    graph.nodes[0]['Plugs']['Child'].insert(0, {'Name': '', 'Node Index': valid['Node Index']})
    request, = (n for n in graph.nodes if n['Name'] == talk.REQUEST_ACTION)
    selector, = (n for n in graph.nodes if n['Node Type'] == 'Element_BoolSelector')
    yes, = (p for p in selector['Plugs']['Child'] if p['Name'] == 'True')
    yes['Node Index'] = graph.select(allowed, request, graph.dummy())['Node Index']
    talk.compile_assets(DIEGO, destination, talk.message_file(DIEGO), tuple(k for k in cat_pages('en') if not k.isnumeric()),
                        interaction=data, configure=configure_cat)


def fit_panel(model, x, top, z, width, depth, thickness, api, *, upright=False):
    # The banded face is local +Z. Keep the two braces underneath the floor.
    rotation = [0., 0., math.pi] if upright else list(FLAT)
    size = [width, depth, thickness]
    scale = [length / (model['ModelAabbMax'][k] - model['ModelAabbMin'][k]) for length, k in zip(size, 'XYZ')]
    bottom = top - (depth if upright else thickness)
    pos = api.static_props.fit(model, [x, z], bottom, rotation, scale, api)
    return pos, rotation, scale


def add(config, beach, static, dynamic, ids, settings, maps, tables, resource, raw, scene_path, api):
    import castle_furnishings as kitchen
    import castle_cat
    import character_talk as talk
    import lake_talk
    from pedestal_quest import presence
    from waystone_travel import ERA
    import community_hall as hall
    import lake_cliff_bridge as lake
    import lake_cucco_companion as cucco
    import palm_island as island
    import sea_shelter as tent
    import sea_village as village
    import nowhere_terrace as terrace
    from lake_details import make_runtime_actor, place, place_points, point_template
    from mansion_garden import outdoor_light_base

    assets = {}
    for actor, (area, layer, key, source) in DONORS.items():
        path = scene_path(area, layer)
        if not any(a['Hash'] == key and a['Gyaml'] == source for a in api.byml.loads(raw(path))['Actors']):
            raise ValueError(f'Unexpected shelter donor {source} at {key}')
        if actor == PANEL:
            # Use a continuous wooden body in place of the gaps and feet of
            # the standing barricade. The adjacent panels meet edge to edge.
            model = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == source)
            box = {end.lower(): [model['ModelAabb' + end][k] for k in 'XYZ'] for end in ('Min', 'Max')}
            files, _, _ = make_runtime_actor(actor, source, None, tables, resource, raw, api,
                                              dict(calc=100., display=120., load=145.),
                                              slab_bounds=box, instance_headroom=131072)
            asset = dict(actor=actor, source_actor=source, collision_shape=box, physical=True)
        else:
            files, asset = api.static_props.make(actor, source, source + '__Physical', tables, resource, raw, api,
                                                 instance_headroom=131072)
        maps.update(files)
        assets[actor] = dict(asset, source_scene=path, source_hash=key)

    maps[f'Pack/Actor/{island.BED}.pack.zs'], assets[island.BED], _ = cucco.check_prop(
        island.BED, 'Obj_Common_Bed_A_01', scene_path('GerudoValley_Adult', 'Static'), tent.BED,
        2.15, tables, resource, raw, api)
    # Share Diego's grey coat, without the castle visit dialogue.
    compiled = {p: (talk.ASSETS / Path(p).name).read_bytes() for p in (f'AI/{DIEGO}.root.ainb', talk.flow_path(DIEGO))}
    maps.update(lake_talk.make_speaker(DIEGO, castle_cat.SOURCE, None, 'Wait', compiled, tables, resource, raw, api,
                                       tight_talk=True, close_talk=True, talk_radius_scale=.78))
    castle_cat.bind_model(DIEGO, castle_cat.CAT, maps, tables, resource, api)
    assets[DIEGO] = dict(source_actor=castle_cat.SOURCE, source_scene=castle_cat.SHOP,
                         source_hash=castle_cat.SELLER_HASH, model_path=castle_cat.MODEL, collision_shape=None)
    models = {v['__RowId']: v for v in tables[api.fmt.ACTORINFO]}
    cx, cz = config['center_xz']
    tag = island.AREA + '/Hut'
    quarter = math.pi / 2
    upright = (0., 0., 0.)
    pieces = {}
    deck = config['deck']
    height = deck['height_m']
    floor = beach + height
    left = deck['left_x']
    right = left + deck['width_m']
    depth = deck['depth_m']
    front = cz + depth / 2
    if height <= 0. or height > .44 or left > -8. or right < 5.7 or front > 10.:
        raise ValueError('Island deck must support the kitchen and join the pier on dry ground')

    def put(label, actor, x, bottom, z, rotation=upright, *, size=None, scale=1., layer=static):
        # Size in world axes after quarter turns. Fit the actual rotated
        # bounds because the bridge, hull and salvage all have offset pivots.
        model = models[actor]
        if size:
            matrix = api.euler_matrix(rotation)
            scale = [sum(abs(matrix[j][i]) * size[j] for j in range(3)) /
                     (model['ModelAabbMax'][k] - model['ModelAabbMin'][k]) for i, k in enumerate('XYZ')]
        else:
            scale = list(scale) if isinstance(scale, tuple) else [scale] * 3
        pos = api.static_props.fit(model, [cx + x, cz + z], floor + bottom, rotation, scale, api)
        item = place(layer, actor, f'{tag}/{label}', pos, list(rotation), scale, *ids, api)
        pieces[label] = dict(item, actor=actor)
        return item

    def panel(label, x, top, z, width, length, thickness):
        transform = fit_panel(models[PANEL], x, top, z, width, length, thickness, api)
        item = place(static, PANEL, f'{tag}/{label}', *transform, *ids, api)
        pieces[label] = dict(item, actor=PANEL)

    rows = deck['row_widths_m']
    dz = depth / len(rows)
    span = models[terrace.CAP]['ModelAabbMax']['X'] - models[terrace.CAP]['ModelAabbMin']['X']
    for j, widths in enumerate(rows):
        if not math.isclose(sum(widths), deck['width_m']) or min(widths) <= 0.:
            raise ValueError('Each row of salvaged panels must span the whole floor')
        edge = left
        z = front - (j + .5) * dz
        for i, dx in enumerate(widths):
            x = edge + dx / 2
            edge += dx
            panel(f'Deck{i}_{j}', x, floor - .003 * ((i + j) % 2), z, dx + .025, dz + .025, .16)
            # Vary the circular paving at the same joints. Keep overlapping
            # edges at different heights through the gaps in the floor.
            put(f'Paving{i}_{j}', terrace.CAP, x - cx, .022 - height + .002 * (i % 2 + 2 * (j % 2)),
                z - cz, (0., math.pi * ((i + j) % 2), 0.), scale=(1.42 * dx / span, 1., 1.42 * dz / span))
    # A shallow step at each back corner leads up from the grove. Keep a
    # metre of clear decking around the walls to reach the front veranda.
    for side, sign in (('West', -1), ('East', 1)):
        panel(side + 'Step', cx + sign * 4.7, beach + height / 2, front - depth - .43, 3., .91, height / 2)
        put(side + 'Skirt', PLANK, (left if sign < 0 else right) - cx, -height, 0.,
            (0., quarter, 0.), size=(.15, height - .04, depth))
    for sign, widths in ((-1, rows[-1]), (1, rows[0])):
        edge = left
        for i, dx in enumerate(widths):
            put(f'Rim{i}_{sign}', PLANK, edge + dx / 2 - cx, -height, sign * (depth / 2 - .05),
                size=(dx + .02, height - .05, .18))
            edge += dx

    # The long loose end skews the model bounds. Centre the suspended
    # run over the post using the stock span's airwall as a survey only.
    # Leave the separate decorated gates, signs and cloth in the valley.
    source = assets[ROOF]['source_actor']
    pack = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
    survey = api.byml.loads(pack.read(f'Phive/ShapeParam/{source}__Airwall.phive__ShapeParam.bgyml'))['AutoCalc']
    roof_size = config['roof_size_m']
    def offset(axis, length):
        lo, hi = (models[ROOF]['ModelAabb' + end][axis] for end in ('Min', 'Max'))
        return (lo + hi - survey['Min'][axis] - survey['Max'][axis]) * length / (2 * (hi - lo))

    # Roll the intact bridge over, burying its original upper third.
    buried = roof_size[1] / 3.
    put('Span', ROOF, offset('X', roof_size[0]), -buried, -offset('Z', roof_size[2]),
        (math.pi, 0., 0.), size=roof_size)
    # One heavy post under the crown. Seat its head in a short log across
    # the planks and bury the foot below the turf, like the outer posts.
    ridge = roof_size[1] - buried
    put('KingPost', lake.PILE, 0., -.38, 0., size=(.78, ridge + .16, .78))
    put('Saddle', lake.PILE, 0., ridge - .45, 0., (-quarter, 0., 0.), size=(.57, .41, 2.85))
    # Roll the beam of the fishing boat upright, bow to the east. Its
    # hollow side opens into the hut, with boards closing the tapered ends.
    put('Hull', village.ROOF, 0., .08, -3.08, (quarter, 0., quarter), size=(9.4, 3.48, 1.22))
    for i, height in enumerate((.02, .44, 2.94, 3.36)):
        for j, x in enumerate((-3., 0., 3.)):
            put(f'Back{i}_{j}', PLANK, x, height, -3.53 - .06 * (j % 2), size=(3.13, .45, .16))
    for side, sign in (('West', -1), ('East', 1)):
        x = sign * 4.45
        for i, z in enumerate((-2.95, 2.95)):
            put(f'{side}Post{i}', lake.PILE, x, -.35, z, size=(.68, 4.19, .68))
            # Box in the inverted ends with offcuts.
            for j in range(3):
                put(f'{side}Wrap{i}_{j}', PLANK, x, j * .44, z + (-.38 if i == 0 else .38),
                    size=(1.34 - .08 * j, .46, .18))
        put(side + 'Splice', lake.PILE, x, -.19, 0., size=(.41, 3.84, .41))
        put(side + 'Beam', lake.PILE, x, 3.47, 0., (-quarter, 0., 0.), size=(.39, .39, 6.86))
        # Mismatched lengths, reversed ends and a short panel at the
        # front leave a window on each side under the eaves.
        for bay, z in enumerate((-1.49, 1.49)):
            for row in range(7 if not bay else 4):
                turn = quarter if (row + bay) % 2 else -quarter
                length = 3.08 + .055 * ((row + bay) % 3)
                put(f'{side}Bay{bay}Board{row}', PLANK, x + sign * .07, .435 * row, z,
                    (0., turn, 0.), size=(.19, .45, length))
        put(side + 'Cloth', 'HousingScenery_RanchCloth', x, 2.58, -1.48,
            (0., -sign * quarter, 0.), size=(.36, 1.11, 3.13))
        for i in range(2):
            put(f'{side}Patch{i}', PLANK, sign * (4.18 - .44 * i), .08, -3.37, (0., 0., quarter),
                size=(.48, 3.53 - .17 * i, .2))
    for i, z in enumerate((-2.95, 2.95)):
        put(f'Crossbeam{i}', lake.PILE, 0., 3.45, z, (0., 0., quarter), size=(9.74, .41, .41))

    # The folded mattress rests on a raised wooden pallet. The barrel table
    # uses the same planks as the walls, turned flat across both barrels.
    bx, bz = config['bed_xz']
    # The barricade has slanted braces. Box in the raised bed with
    # straight wall planks laid in horizontal courses and a level top.
    for i in range(2):
        for sign in (-1, 1):
            put(f'BedRail{i}_{sign}', PLANK, bx, i * .235, bz + sign * .99,
                size=(3.43, .245, .12))
            put(f'BedEnd{i}_{sign}', PLANK, bx + sign * 1.64, i * .235, bz,
                (0., quarter, 0.), size=(.13, .245, 1.9))
    put('Pallet', PLANK, bx, .47, bz, FLAT, size=(3.47, .11, 2.16))
    put('Mattress', island.BED, bx, .58, bz)
    # A low berth by the window, away from the stove and the bed prompt.
    dx, dz = config['cat_xz']
    put('CatBerth', PANEL, dx, .01, dz, FLAT, size=(1.56, .15, 1.14))
    put('CatPillow', PILLOW, dx, .16, dz, scale=(1.5, 1.1, 1.45))
    put('CatBolster', PILLOW, dx - .54, .19, dz, (0., quarter, -.35), scale=(1.16, 1.38, .68))
    put('Diego', DIEGO, dx + .08, .355, dz, (0., .62, 0.), scale=1.2, layer=dynamic)
    dynamic['Actors'][-1]['Presence'] = presence(ERA, negated=True)
    inward = 1. - .05 / math.hypot(.61, .34)
    put('CatFlower', island.island_flowers.YELLOW, dx + .61 * inward, .36, dz - .34 * inward, scale=.53)
    tx, tz = config['table_xz']
    for i, sign in enumerate((-1, 1)):
        put(f'Barrel{i}', 'LakeHyliaHousing_PondBarrel', tx + sign * .63, -.04, tz, size=(.75, .91, .75))
        put(f'Tabletop{i}', PLANK, tx, .855, tz + sign * .26, (quarter, 0., 0.), size=(2.18, .115, .535))
        put(f'Seat{i}', village.WEIGHT, tx + sign * .36, -.09, tz + sign * 1.2,
            (0., sign * .73, 0.), scale=.88)
    put('Pot', village.POT, tx - .49, .968, tz + .06, scale=1.16)
    put('Bottle', 'MarketRowWindmill_StairBottle', tx + .46, .97, tz - .11, FLAT, scale=1.4)
    lx, lz = config['table_lamp_xz']
    put('TableLamp', TABLE_LAMP, lx, 0., lz, (0., -.32, 0.), scale=.76)

    # Keep the camera inside the three walls without obstructing the
    # open front. A warm pair of salvaged lamps marks the entrance.
    camera = hall.place_camera_walls(dynamic, {
        'Back': ([-4.92, -.48, -3.87], [4.92, 4.82, -2.43]),
        'West': ([-4.94, -.48, -3.87], [-4.06, 4.82, 3.64]),
        'East': ([4.06, -.48, -3.87], [4.94, 4.82, 3.64]),
        'Roof': ([-5.22, 3.42, -3.95], [5.22, 5.18, 3.95]),
        'FrontBeam': ([-4.94, 3.1, 2.64], [4.94, 3.68, 3.59]),
        'KitchenRoof': ([-8.37, 2.36, -2.1], [-4.28, 3.06, 3.13]),
        'KitchenBack': ([-8.32, -.3, -2.14], [-7.54, 2.85, 3.01]),
    }, *ids, api, scene=tag, frame=([cx, floor, cz], list(upright)))
    lamps = []
    for side, sign in (('West', -1), ('East', 1)):
        # The scenery-only tent clone drops the native ELink flame.
        lamp = put(side + 'Lamp', LAMP, sign * 3.3, 2.50, 2.95, scale=1.27, layer=dynamic)
        x, y, z = lamp['position']
        lamps.append(dict(name=f'{tag}/{side}Lamp', position=[x, y + .34, z]))
    # Cook against the barricade attached to the west end of the bridge.
    # Face the two Kakariko burners into the aisle and leave both ends open.
    stove_x, stove_z = -6.66, .10
    put('Stove', kitchen.REUSED['Stove'][0], stove_x, 0., stove_z, (0., quarter, 0.), size=(1.34, .93, 2.08))
    fires = []
    for i, (role, dx, rise, yaw) in enumerate((('SmallPan', .53, .757, 0.), ('LargePan', -.27, .814, 1.38))):
        put(role, kitchen.REUSED[role][0], stove_x - .04, rise, stove_z - dx, (0., quarter + yaw, 0.), scale=.88)
        at = [cx + stove_x + .09, floor + .15, cz + stove_z - dx]
        fire = place(dynamic, kitchen.FIRE, f'{tag}/Fire{i}', at, [0.] * 3, [.88] * 3, *ids, api)
        fires.append(dict(fire, source_scene=kitchen.KAKARIKO_STOVE_SCENE, source_hash=kitchen.STOVE_FIRES[i]))
    lamps.append(dict(name=tag + '/StoveGlow', position=[cx + stove_x + .48, floor + .43, cz + stove_z]))
    put('PrepBarrel', 'LakeHyliaHousing_PondBarrel', stove_x, -.03, 1.86, size=(.86, .9, .88))
    put('PrepCounter', PANEL, stove_x, .86, 1.86, FLAT, size=(1.19, .13, 1.31))
    put('PrepBottle', 'MarketRowWindmill_StairBottle', stove_x - .23, .99, 2.06, FLAT, scale=1.25)
    for i, z in enumerate((-1.53, 2.55)):
        put(f'KitchenPost{i}', lake.PILE, -8., -.2, z, size=(.33, 2.94, .33))
        put(f'Rafter{i}', lake.PILE, -6.33, 2.49, z, (0., 0., quarter + .12), scale=(.68, .84, .68))
    for i in range(10):
        put(f'Awning{i}', PLANK, -6.38, 2.67, .5 + (i - 4.5) * .49, (quarter, 0., .12),
            scale=(2.35, 1.52, 1.6))
    torches = [terrace.sea_torch(dynamic, f'{tag}/Torch{sign}', [sign * 2.68, floor - .67, front - .45],
                                 .83, ids, api) for sign in (-1, 1)]
    lights = outdoor_light_base(maps, api)
    path = api.LIGHT_SCENE.format(island.AREA)
    place_points(lights, [dict(setting=tent.FILL, lights=lamps)], point_template(raw, api), raw, api)
    maps[path] = api.byml.dumps(lights)
    resource.need(path, len(maps[path]) + 65536)
    settings['LocationalLightScenePlacement'] = api.fmt.work(path)
    return dict(assets=assets, pieces=pieces, camera=camera, lighting=path, fires=fires, torches=torches,
                deck=dict(top=floor, front=front, back=front-depth, left=left, right=right))
