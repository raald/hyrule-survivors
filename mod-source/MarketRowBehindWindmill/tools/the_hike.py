"""A trail through the rocks, reached from the first Lost Woods clearing."""

import math
from functools import partial
from pathlib import Path

import character_talk as talk
import field_scenes
import hike_edges
import hike_finish
import hike_forest
import hike_layout as layout
import hike_scenery
import hike_trail as trail
import lake_cucco_companion as cucco
import pond_prize
import pond_round
import sea_crossings
import snow_models
import stone_passage
import waystone_travel as travel

AREA = 'TheHike'
FLOOR = 'TheHike_ForestFloor'
WORK = field_scenes.work(AREA)
WORLD = f'WorldMgr/WorldParam/{AREA}.game__wm__WorldParam.bgyml'
CLOUDY = 'Work/WorldMgr/ResEnvPaletteTimeTable/MainField_Cloudy.game__wm__ResEnvPaletteTimeTable.gyml'
WOODS = ('LostWood_Child', 'LostWood_Adult')
RETURN_START = 'LostWood_Entrance'
START = 'Trailhead'
SIGN = 'TheHike_TrailSign'
POT = 'TheHike_TravelPot'
FROM_LAKE = 'TheHike_FromLake'
RETURN = 'TheHike_Return'
TEXT = {
    'en': ('The Hike', 'Follow the trail over the ridge?'),
    'de': ('Die Wanderung', 'Dem Weg über den Kamm folgen?'),
    'fr': ('La randonnée', 'Suivre le sentier de la crête ?'),
    'es': ('La caminata', '¿Seguir el sendero por la cresta?'),
    'it': ('La camminata', 'Vuoi seguire il sentiero sul crinale?'),
}


def title(language):
    return TEXT.get(language, TEXT['en'])[0]


def messages(language):
    import flooded_wasteland as sea

    _, yes, no, _ = sea.SEA_TRAVEL.get(language, sea.SEA_TRAVEL['en'])
    name, prompt = TEXT.get(language, TEXT['en'])
    return {
        actor: {
            'Travel': name + '\n' + prompt,
            '0001': talk.choice_period(yes),
            '0002': talk.choice_period(no),
        }
        for actor in (SIGN, POT)
    }


def enter(chart, *, from_lake):
    import flooded_wasteland as sea

    cucco.anonymous(chart)
    (offer,) = chart.events
    graph = travel.EventGraph(chart)
    route = pond_round.change_scene(graph, 'Hike', AREA, START, boot=talk.event_name(sea.ARRIVE))
    route = pond_prize.flag_event(graph, 'RememberEntrance', FROM_LAKE, from_lake, route)
    if from_lake:
        route = graph.switch(
            'AdultOnly',
            'GameDataActor',
            'EventQueryIsGameDataBool',
            {1: route},
            {'GameDataName': travel.ERA, 'Index': -1},
        )
    pond_round.choice(offer, graph, {0: route})


def leave(chart):
    import flooded_wasteland as sea
    from evfl.util import make_index

    chart.events.clear()
    graph = travel.EventGraph(chart)
    woods = sea_crossings.era_trip(graph, WOODS, RETURN_START, fade_out=True)
    lake = pond_round.change_scene(
        graph,
        'ReturnLake',
        travel.ADULT,
        travel.START,
        boot=talk.event_name(sea.ARRIVE),
    )
    lake = pond_prize.flag_event(graph, 'ClearEntrance', FROM_LAKE, False, lake)
    trip = pond_prize.check_flag(graph, 'FromLake', FROM_LAKE, lake, woods)
    chart.entry_points[0].main_event = make_index(trip)
    chart.actors.pop(0)


def compile_assets(destination):
    for actor in (SIGN, POT):
        cucco.compile_check(
            actor,
            actor,
            ('Travel',),
            partial(enter, from_lake=actor == POT),
            destination,
        )
    talk.compile_assets(RETURN, destination, talk.message_file(RETURN), ('Unused',), configure=leave)


def entrance(maps, tables, resource, raw, scene_path, api):
    import harbor_signs as sign
    from farore_well import identity
    from lake_details import place

    pack, info, _ = cucco.check_prop(
        SIGN, sign.SOURCE, sign.SCENE, sign.PLACEMENT, 1.8, tables, resource, raw, api
    )
    maps[f'Pack/Actor/{SIGN}.pack.zs'] = pack
    boards = {}
    for area in WOODS:
        static, dynamic = [scene_path(area, layer) for layer in ('Static', 'Dynamic')]
        fixed, moving = [api.byml.loads(maps[p] if p in maps else raw(p)) for p in (static, dynamic)]
        ids = identity((fixed, moving))
        boards[area] = place(
            moving,
            SIGN,
            area + '/' + SIGN,
            [-2.35, 100.03, 2.38],
            [0.0, math.pi * 0.66, 0.0],
            [1.0] * 3,
            *ids,
            api,
        )
        maps[dynamic] = api.byml.dumps(moving)
    return dict(info, placements=boards)


def travel_pot(lake, stone, pottery, tables, resource, raw, scene_path, api):
    from farore_well import identity
    from lake_details import place
    from pedestal_quest import presence

    maps = lake['maps']
    source = pottery['source_actor']
    # Keep both Check fans separate, even where the player stands between them.
    radius = min(pottery['check_radius_m'], 1.3)
    pack, donor, _ = cucco.check_prop(
        POT,
        source,
        pottery['source_scene'],
        pottery['source_hash'],
        radius,
        tables,
        resource,
        raw,
        api,
        shape_name=pottery['shape'],
    )
    maps[f'Pack/Actor/{POT}.pack.zs'] = pack
    fixed, moving = (scene_path(travel.ADULT, layer) for layer in ('Static', 'Dynamic'))
    field = api.byml.loads(maps[moving])
    ids = identity((api.byml.loads(maps[fixed]), field))
    (model,) = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == source)
    x, z = stone['center_xz']
    rotation = [0.0, math.radians(stone['yaw_degrees']), 0.0]
    scale = [pottery['scale']] * 3
    # Reuse the old Snow Peak test pot's surveyed spot on the lake contour.
    position = api.static_props.fit(
        model, (x - 3.0, z + 0.15), stone['ground_y'] - 0.04, rotation, scale, api
    )
    placement = place(field, POT, travel.ADULT + '/' + POT, position, rotation, scale, *ids, api)
    field['Actors'][-1]['Presence'] = presence(travel.ERA, negated=True)
    maps[moving] = api.byml.dumps(field)
    next(entry for entry in lake['report']['scenes'][travel.ADULT] if entry['path'] == moving)['added'] += 1
    return dict(
        donor,
        **placement,
        scene=travel.ADULT,
        actor=POT,
        check_radius_m=radius,
        event=talk.event_name(POT),
    )


def install_piece(section, sections, tables, maps, resource, raw, api, *, material='Material_Stone', atlas=None):
    """Build a trail variant with a shared forest atlas or a supplied terrain page."""
    piece = section.piece
    finish = trail.rigid.finish
    name = piece.name
    i = piece.style
    atlas = atlas or hike_finish.atlas(i, piece.winter)
    normal_map = atlas.removesuffix('_Alb') + '_Nrb'
    path = f'Tex/{normal_map}.bntx.zs'
    if path not in maps:
        # Variants at the same season share a pair of textures. The clearing
        # can be placed before its source stretch in the route.
        original = sections.get(layout.ORIGINAL[i]) or trail.Section(layout.ORIGINAL[i])
        colour, normals = hike_finish.paint(i, original.shadows, winter=piece.winter)
        template = raw(finish.TEMPLATE)
        maps[path] = finish.encode_page(template, normal_map, normals, linear=True, normal_mips=True)
        maps.update(finish.encode(template, atlas, colour))
    for texture in (path, f'Tex/{atlas}.bntx.zs', f'Tex/{finish.MATTE}.bntx.zs'):
        resource.need(texture, max(resource.get(finish.TEMPLATE), len(maps[texture])) + 65536)
    bounds, shape = section.collision(api)
    info = snow_models.install(
        name,
        section.mesh,
        [bounds],
        maps,
        tables,
        resource,
        raw,
        api,
        terrain_shape=shape,
        material=material,
        atlas=atlas,
        normal_map=normal_map,
    )
    hike_finish.outdoor_relief(maps, resource, info['model'])
    return dict(
        info,
        normal_map=normal_map,
        style=layout.NAMES[i],
        bank=hike_edges.install(section, maps, tables, resource, raw, api),
        rise=piece.rise,
        turn=piece.turn,
        placements=[],
    )


def build_trail(static, dynamic, ids, tables, maps, resource, raw, api):
    """Bake a draw and convex collision once per distinct style, turn and grade."""
    from lake_details import place

    stamps = layout.layout()
    sections = {piece: trail.Section(piece) for piece in dict.fromkeys(s.piece for s in stamps)}
    models = {}
    finish = trail.rigid.finish
    for piece, section in sections.items():
        models[piece.name] = install_piece(section, sections, tables, maps, resource, raw, api)

    for stamp in stamps:
        name = stamp.piece.name
        # A grid coordinate like -52 must be a BYML float even on the
        # stationary axis. An integer entry can leave a transform at zero.
        placement = place(
            static,
            name,
            AREA + '/' + stamp.label,
            list(map(float, stamp.origin)),
            stamp.rotation,
            [1.0] * 3,
            *ids,
            api,
        )
        models[name]['placements'].append(dict(placement, route=stamp.label))
    camera = snow_models.camera_collision(models, maps, resource, api)
    # The outer valleys are scenery. The supporting solids live on the paths above.
    mesh, origin = trail.forest_floor(stamps, sections, hike_scenery.meadow)
    normal_map = hike_finish.VALLEY_NORMAL
    if f'Tex/{normal_map}.bntx.zs' not in maps:
        for name, pixels in zip((hike_finish.VALLEY, normal_map), hike_finish.valley()):
            path = f'Tex/{name}.bntx.zs'
            maps[path] = finish.encode_page(raw(finish.TEMPLATE), name, pixels, linear=name == normal_map)
            resource.need(path, max(resource.get(finish.TEMPLATE), len(maps[path])) + 65536)
    info = snow_models.install(
        FLOOR,
        mesh,
        [],
        maps,
        tables,
        resource,
        raw,
        api,
        far=True,
        atlas=hike_finish.VALLEY,
        normal_map=normal_map,
    )
    maps[info['model']] = hike_finish.opaque_terrain(maps[info['model']])
    floor = place(static, FLOOR, AREA + '/ForestFloor', origin, [0.0] * 3, [1.0] * 3, *ids, api)
    models[FLOOR] = dict(info, normal_map=normal_map, style='ForestFloor', placements=[floor])
    trees = hike_forest.plant(stamps, sections, dynamic, ids, api)
    edges = hike_edges.protect(stamps, sections, static, dynamic, ids, api)
    scenery = hike_scenery.add(
        stamps,
        sections,
        trees,
        static,
        dynamic,
        ids,
        models,
        tables,
        maps,
        resource,
        raw,
        api,
    )
    return models, camera, trees, edges, scenery


def add(lake, shared, resource, raw, scene_path, banc_path, api, *, stone, pottery):
    import flooded_wasteland as sea
    import pond_playarea
    from farore_well import START_POSITIONS, identity, place_start

    maps, byml, fmt = lake['maps'], api.byml, api.fmt
    tables = {p: byml.loads(shared[p]) for p in (fmt.ACTORINFO, fmt.GAMEACTORINFO)}
    starts = byml.loads(shared[START_POSITIONS])
    registry = byml.loads(shared[pond_playarea.BANC_INFO])
    if AREA in starts or any(r['__RowId'] == AREA for r in registry):
        raise ValueError(f'{AREA} already registered')
    for actor in (SIGN, POT, RETURN):
        path = talk.flow_path(actor)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)
    sign = entrance(maps, tables, resource, raw, scene_path, api)
    pot = travel_pot(lake, stone, pottery, tables, resource, raw, scene_path, api)
    source = byml.loads(raw(scene_path(sea.STOCK, 'Static')))['Actors']
    (marker,) = (a for a in source if a['Gyaml'] == 'LocationArea')
    (west,) = (a for a in source if a['Hash'] == sea.WEST_START)
    static = {
        'Actors': [marker],
        'PhiveHeader': {'PlacementGroups': []},
        'FilePath': WORK,
    }
    dynamic = {'Actors': [], 'FilePath': WORK}
    starts[AREA] = {}
    arrival = place_start(
        starts[AREA],
        START,
        AREA + '/Start',
        static,
        dynamic,
        [0.0, layout.BASE, 25.6],
        [0.0, math.pi, 0.0],
        api,
        template=west,
    )
    starts[AREA][''] = dict(starts[AREA][START])
    ids = identity((static, dynamic))

    # Keep the forest soundscape. Kokiri's two fixed palettes assume baked
    # light and a closed canopy, and wash out the exposed sky on the ridge.
    forest = 'KokiriForest_Child'
    (reference,) = (r for r in registry if r['__RowId'] == forest)
    registry.append(dict(reference, BancMain=WORK, __RowId=AREA))
    settings = byml.loads(raw(banc_path(forest)))
    keep = (
        'WorldAabbMin',
        'WorldAabbMax',
        'RenderingMode',
        'IsPlayerCameraWideMode',
        'SoundSceneryName',
    )
    settings = {key: settings[key] for key in keep}
    field = byml.loads(raw(banc_path(travel.CHILD))) | byml.loads(raw(banc_path(travel.ADULT)))
    for key in ('CloudEnvType', 'EnvSetName', 'EnvEffectType'):
        settings[key] = field[key]
    settings.update(
        Banc={'Main': WORK},
        WorldMgrName=fmt.work(WORLD),
        IsEnableRide=False,
        IsEnableBakeAO=False,
        IsEnableBakeLight=False,
        IsEnableBakeLightResource=False,
        IsEnableBakeTextureLOD=False,
        IsGenerateAutogenGameData=False,
        IsForceSwitchChildOrAdult=False,
        IsChildWhenChangeBanc=False,
        IsChildWhenInitializingScene=False,
    )
    # The sea's low-bloom daylight table follows the field clock. Keep
    # overcast weather on the native cloudy table and omit story overrides.
    world = {
        '$parent': field['WorldMgrName'],
        'Name': AREA,
        'BasePalette_Bluesky': fmt.work(sea.SKY_TABLE),
        'BasePalette_Cloudy': CLOUDY,
        'ConditionEnvTimePalette': [],
        'WeatherData': {'WeatherFileName': fmt.work(sea.SUN)},
    }
    maps[WORLD] = byml.dumps(world)
    resource.need(WORLD, len(maps[WORLD]) + 65536)
    location = sea.register_location(
        settings,
        static,
        maps,
        resource,
        api,
        AREA,
        raw=raw,
        title=title('en'),
        volume=([4.0, 108.0, -28.0], [112.0, 56.0, 144.0]),
    )

    tree_sources = hike_forest.install(maps, tables, resource, raw, scene_path, api)
    models, camera, trees, edges, scenery = build_trail(
        static, dynamic, ids, tables, maps, resource, raw, api
    )
    exits = []
    # The sea crossing module only tests the player against Approach and
    # fires Crossing. Both ends point at the same age-aware return flow.
    for label, x, z, trigger in (
        ('South', layout.START[0], layout.START[2] - 0.55, sea_crossings.RING),
        ('North', layout.END[0], layout.END[2] + 0.55, sea_crossings.BEACH),
    ):
        portal = stone_passage.Portal(x, layout.BASE, z)
        exits.append(
            stone_passage.walk_sensor(
                static,
                AREA + '/' + label,
                portal,
                RETURN,
                sea_crossings.LOGIC[trigger],
                ids,
                maps,
                resource,
                api,
                approach=([x, layout.BASE + 1.0, z], 7.5, 1.4),
            )
        )
    maps[banc_path(AREA)] = byml.dumps(settings)
    for layer, scene in (('Static', static), ('Dynamic', dynamic)):
        maps[scene_path(AREA, layer)] = byml.dumps(scene)
    for path, data in (
        (START_POSITIONS, starts),
        (pond_playarea.BANC_INFO, registry),
        *tables.items(),
    ):
        if isinstance(data, list):
            data.sort(key=lambda row: row['__RowId'])
        old = shared[path]
        shared[path] = byml.dumps(data)
        resource.need(path, resource.get(path) + max(0, len(shared[path]) - len(old)) + 8192)
    lake['report']['the_hike'] = {
        'area': AREA,
        'world': WORLD,
        'tree_sources': tree_sources,
        'trees': trees,
        'edges': edges,
        'scenery': scenery,
        'location': location,
        'arrival': arrival,
        'landing': starts[AREA][START],
        'entrance': sign,
        'travel_pot': pot,
        'exits': exits,
        'models': models,
        'camera_bodies': camera,
        'actor_donor': {
            'scene': scene_path('ZoraDomain_Adult', 'Dynamic'),
            'actor': 'Land_Zora_Snow_A_18',
            'hash': 17785693460565338821,
            'shape': 'custom fixed polytopes',
        },
        'graphics_donor': {
            'scene': scene_path(sea.STOCK, 'Static'),
            'actor': 'Obj_Flag_A_01',
            'hash': 6644450856897532759,
        },
        'texture_template': trail.rigid.finish.TEMPLATE,
    }
