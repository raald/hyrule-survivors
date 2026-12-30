"""Snow Mountain. Stone passages, winter world and native mountain scene."""
from functools import partial
import math
import mountain_book as book
import mountain_stories
import mountain_roll
import winter_colors
import goron_bowling as bowl
from pathlib import Path

import character_talk as talk
import waystone_travel as travel
import stone_passage as stone
import snow_approach
import desert_passage as desert
import burnt_mountain as burnt
import peak_intro
import field_scenes

AREA = field_scenes.SNOW
WORK = field_scenes.work(AREA)
WORLD = f'WorldMgr/WorldParam/{AREA}.game__wm__WorldParam.bgyml'
FOUNTAIN = 'ZoraFountain_Adult'
WINTER_MUSIC = 'ZoraDomain_Adult'
HALF_VOLUME = 'Area_InsideGanonCastle_ElevatorHall_1F'
START = 'SnowPass'
ARRIVE = 'SnowMountain_Arrival'
# Native donor, idle, footing and point to face. Keep the two approaches clear.
RESIDENTS = {
    'SnowMountain_Goron01': ('GoronCity_Adult', 'Npc_Goron_002_Adult', 3628207858756517055,
                             'Act_Normal_Wait', (126., -29.), (122., -25.)),
    'SnowMountain_Goron02': ('FireTemple', 'Npc_Goron_004_Adult_FireTemple', 14145775382200751338,
                             'Rest', (138., -27.), (134., -20.)),
    'SnowMountain_Goron03': ('FireTemple', 'Npc_Goron_005_Adult_FireTemple', 7258907813583462787,
                             'Rest', (129.5, -11.8), (133., -17.)),
    'SnowMountain_Goron04': ('GoronCity_Adult', 'Npc_Goron_003_Adult', 5549927805299096657,
                             'Act_Normal_Wait', (158., -26.), (160., -22.)),
}
FOUNTAIN_AGES = ('ZoraFountain_Child', FOUNTAIN)
ASCEND = 'ZoraFountain_ToSnowMountain'
DESCEND = 'SnowMountain_ToZoraFountain'
GATE_START = 'FromSnowMountain'
GATES = (ASCEND, DESCEND)
PASSAGE_FLAGS = tuple(stone.LOCKS.values())
# Save indices are append-only. Preserve the three original locks.
SAVE_FLAGS = (stone.PASS_OPEN, stone.WINDMILL_OPEN, stone.DESERT_OPEN,
              'IsVisitLocation.'+field_scenes.PREVIOUS[burnt.AREA], stone.BURNT_OPEN)
# Save order is independent of coordinates and encounter iteration.
TREASURE = ('Glen', 'Gallery', 'Crown')
ASH_TREASURE = ('Lookout', 'Balcony', 'Spring', 'Chronicles')
THAWED = 'BurntMountain_RedIceMelted'
GALLERY_THAWED = 'SnowMountain_GalleryThawed'
# Keep the summit marker for ordinary visits. The first title uses the
# separate post-tunnel trigger in peak_intro.
SUMMIT_VOLUME = ([0., 187., -104.], [156., 16., 30.])
HIGH_WIND = 'SoundLocator_HighPlaceWind'
# Pick up the wind on the uphill side of the saddle after the tunnel.
# Split the middle slope by elevation and meet the upper trail at Z -58.
WIND_ZONES = {
    'Ascent': ((-3., 135., -40.), (50., 34., 36.)),
    'WestBend': ((-52., 152., -40.), (48., 30., 36.)),
    'Traverse': ((-33., 173., -75.), (86., 40., 34.)),
    'Crest': ((40., 190., -75.), (60., 22., 34.)),
    'Summit': ((0., 190., -106.), (152., 22., 28.)),
}


# Keep the Chronicles and retired test chest at their original save indices.
# These caches and their separate blue-fire unlocks follow the story flags.
SUPPLIES = {
    AREA: {'Rime': ('TBox_ArrowBundle_Large', 'SnowMountain_RimeThawed')},
    burnt.AREA: {'Embers': ('TBox_Rupee_Red', 'BurntMountain_EmbersThawed')},
}


def retired_arrows():
    # Keep the removed summit chest's original save slot ahead of Rime.
    from windmill_elevator import fresh_id
    return int(fresh_id(AREA+'/Cache/Arrows', set()))


def supply_saves():
    from windmill_elevator import fresh_id
    current = ((int(fresh_id(f'{area}/Cache/{key}', set())), thawed)
               for area, caches in SUPPLIES.items() for key, (_, thawed) in caches.items())
    return ((retired_arrows(), None), *current)


def treasure_ids():
    from windmill_elevator import fresh_id
    return tuple(int(fresh_id(f'{area}/Cache/{key}', set()))
                 for area, names in ((AREA, TREASURE), (burnt.AREA, ASH_TREASURE))
                 for key in names)


def original_chests():
    # Keep the retired rupee cache's bit before THAWED in existing saves.
    # An already opened test chest must not suppress the new book.
    from windmill_elevator import fresh_id
    return (*treasure_ids()[:-1], int(fresh_id(burnt.AREA+'/Cache/Frost', set())))


RESIDENTS['SnowMountain_Goron05'] = (*RESIDENTS['SnowMountain_Goron01'][:4], (69., -23.), (64., -27.))
HOT_RESIDENTS = {name.replace('SnowMountain_', 'BurntMountain_'): config for name, config in RESIDENTS.items()}
FLOWS = (ARRIVE, *RESIDENTS, *HOT_RESIDENTS, *GATES, *desert.GATES, *burnt.FLOWS, *peak_intro.WALKS.values(), *book.STONES,
         mountain_roll.NAME, bowl.START, bowl.REBOUND, bowl.FINISH, bowl.RESULTS)
TITLES = {
    'en': 'Duality Snow Peak',
    'de': 'Zwiespaltgipfel – Schnee',
    'fr': 'Pic de la Dualité – Neige',
    'es': 'Pico de la Dualidad – Nieve',
    'it': 'Picco della Dualità – Neve',
}


def title(language):
    return TITLES.get(language, TITLES['en'])


def messages(language):
    prompts = {}
    for actor in (*RESIDENTS, *HOT_RESIDENTS):
        prompts[actor] = talk.pages_table(mountain_stories.pages(actor, language))
    prompts.update(bowl.messages(language))
    return prompts | book.inscriptions(language)


def compile_residents(destination):
    for actor, (_, _, _, idle, _, _) in (RESIDENTS | HOT_RESIDENTS).items():
        talk.compile_assets(actor, destination, talk.message_file(actor), tuple(messages('en')[actor]),
                            interaction=talk.interaction_graph(actor, actor, command=idle),
                            configure=partial(talk.keep_dialogue_pose, command=idle) if idle == 'Rest' else None)


def configure_gate(chart, *, event):
    from evfl.util import make_index
    import pond_round

    chart.events.clear()
    graph = travel.EventGraph(chart)
    if event in GATES:
        mouth, outward = stone.FOUNTAIN, event == ASCEND
        destination, start, arrival = AREA, snow_approach.START, ARRIVE
        returning, landing, fields = snow_approach.GATE, GATE_START, FOUNTAIN_AGES
    else:
        import flooded_wasteland as sea
        mouth, outward = desert.TEMPLE, event == desert.TO_DUNES
        destination, start, arrival = sea.NOWHERE, desert.DUNES_START, sea.ARRIVE
        returning, landing, fields = desert.DUNES, desert.TEMPLE_START, desert.FIELDS

    boot = talk.event_name(arrival)
    if outward:
        trip = pond_round.change_scene(graph, 'Climb', destination, start, boot=boot, fade_out=False)
    else:
        mouth = returning
        routes = [pond_round.change_scene(graph, 'Return'+era, area, landing, boot=boot, fade_out=False)
                  for era, area in zip(('Child', 'Adult'), fields)]
        trip = travel.select_era(graph, 'SameEra', *routes)
    chart.entry_points[0].main_event = make_index(stone.walk_through(graph, mouth, trip))
    chart.actors.pop(0)


def compile_gates(destination):
    for event in (*GATES, *desert.GATES):
        talk.compile_assets(event, destination, talk.message_file(event), ('Unused',),
                            configure=partial(configure_gate, event=event))


def compile_assets(romfs, destination):
    import mountain_trails
    mountain_trails.compile_hollows(romfs, destination)
    import mountain_relics
    mountain_relics.compile_cache(romfs, destination)
    book.compile_stones(destination)
    stone.compile_locks(romfs, destination)
    burnt.compile_assets(romfs, destination)
    peak_intro.compile_assets(romfs, destination)
    compile_gates(destination)
    compile_residents(destination)
    mountain_roll.compile_assets(romfs, destination)
    talk.compile_assets(ARRIVE, destination, talk.message_file(ARRIVE), ('Unused',),
                        configure=partial(travel.configure_arrival, reveal_name='RevealSnowPass'))


def winter_music(static, ids, raw, scene_path, api):
    """Use a volume-only sound area. No new cue, global mixer or shared edits."""
    import carpenter_mission
    from lake_details import place

    boot = api.zstool.Sarc(raw(carpenter_mission.BOOTUP))

    def scenery(name):
        return api.byml.loads(boot.read(f'Sound/Scenery/{name}.game__sound__SceneryParam.bgyml'))

    frozen = scenery(WINTER_MUSIC)
    mix = scenery(HALF_VOLUME)
    if (frozen['BgmName'] != 'BGM_ZoraDomain_Frozen' or mix['BgmVolume'] != .5
            or set(mix) != {'BgmVolume', '$parent', 'Label'}):
        raise ValueError('Expected the frozen Domain cue and a volume-only sound area')
    source = scene_path('InsideGanonCastle', 'Static')
    donor, = (r for r in api.byml.loads(raw(source))['Actors'] if r['Hash'] == 16846297905336050673)
    if donor['Gyaml'] != 'SoundSettingActor' or donor['Dynamic']['SceneryName'] != HALF_VOLUME:
        raise ValueError(source)
    # Use the default box as in the Water Temple. Extend below the lower arch
    # and above the summit to avoid retriggering fades along the trail.
    zone = place(static, 'Area', AREA+'/MixArea', [44., 35., 0.], [0.]*3, [352., 380., 360.], *ids, api)
    static['Actors'][-1].pop('Bakeable')
    track = place(static, donor['Gyaml'], AREA+'/Mix', [44., 126., 0.], [0.]*3, [1.]*3, *ids, api)
    controller = static['Actors'][-1]
    controller.pop('Bakeable')
    link, = donor['Links']
    controller.update(Dynamic=donor['Dynamic'],
                      Links=[dict(link, Src=controller['Hash'], Dst=api.byml.U64(zone['hash']))])
    return dict(cue=frozen['BgmName'], gain=mix['BgmVolume'], preset=HALF_VOLUME, area=zone,
                controller=track, source_scene=source, source_hash=donor['Hash'])


def residents(dynamic, ids, maps, tables, resource, raw, scene_path, api, *, winter=True):
    import lake_talk
    from lake_details import place
    from snow_terrain import surface

    result = {}
    scene, actors = (AREA, RESIDENTS) if winter else (burnt.AREA, HOT_RESIDENTS)
    for actor, (area, native, key, idle, (x,z), (tx,tz)) in actors.items():
        path = scene_path(area, 'Static')
        donor, = (r for r in api.byml.loads(raw(path))['Actors'] if r['Hash'] == key)
        if donor['Gyaml'] != native:
            raise ValueError(f'Unexpected Goron donor in {path}')
        shape = 'Npc_Goron_GON_cct_Sitting' if idle == 'Rest' else 'Npc_Goron_GON_cct_Standing'
        ai = f'AI/{actor}.root.ainb'
        flow = talk.flow_path(actor)
        templates = {flow: maps[flow], ai: (talk.ASSETS / Path(ai).name).read_bytes()}
        maps.update(lake_talk.make_speaker(actor, native, shape, idle, templates, tables, resource, raw, api))
        record = place(dynamic, actor, scene+'/'+actor, [x, surface(x,z), z],
                       [0., math.atan2(tx-x,tz-z), 0.], [1.]*3, *ids, api)
        result[actor] = dict(record, source_actor=native, source_scene=path, source_hash=key,
                             pose=idle, shape=shape, event=talk.event_name(actor))
    return result


def add_gates(village, static, ids, starts, maps, tables, resource, raw, scene_path, api):
    from farore_well import identity, place_start

    model = stone.install(maps, tables, resource, raw, api)
    stone.install_boulder(maps, tables, resource, raw, api)
    stone.windmill(village, scene_path, resource, api)
    crossing = partial(stone.crossing, maps=maps, resource=resource, api=api, bank='SnowMountain_BoulderSnow')
    passages = {AREA: crossing(AREA, stone.PASS, DESCEND, static, ids)}
    for area in FOUNTAIN_AGES:
        fixed, moving = (scene_path(area, layer) for layer in ('Static', 'Dynamic'))
        field, props = (api.byml.loads(maps[path] if path in maps else raw(path)) for path in (fixed, moving))
        landing = place_start(starts[area], GATE_START, area+'/'+GATE_START, field, props,
                              stone.FOUNTAIN.local(y=.13, z=4.9), [0.,stone.FOUNTAIN.yaw,0.], api)
        door = crossing(area, stone.FOUNTAIN, ASCEND, field, identity((field, props)))
        passages[area] = dict(door, start=landing)
        maps[fixed], maps[moving] = api.byml.dumps(field), api.byml.dumps(props)
    return dict(model=model, routes=passages)


def add(village, lake, shared, resource, raw, scene_path, banc_path, api, romfs):
    from farore_well import START_POSITIONS, identity, place_start
    from lake_details import place
    import pond_playarea
    import flooded_wasteland as sea
    import snow_terrain

    maps, report = lake['maps'], lake['report']
    byml, fmt = api.byml, api.fmt
    tables = {p: byml.loads(shared[p]) for p in (fmt.ACTORINFO, fmt.GAMEACTORINFO)}
    starts = byml.loads(shared[START_POSITIONS])
    registry = byml.loads(shared[pond_playarea.BANC_INFO])
    if AREA in starts or any(r['__RowId'] == AREA for r in registry):
        raise ValueError(f'{AREA} already registered')
    reference, = (r for r in registry if r['__RowId'] == FOUNTAIN)
    music_label, = (r['SoundSceneryName'] for r in registry if r['__RowId'] == WINTER_MUSIC)
    registry.append(dict(reference, BancMain=WORK, __RowId=AREA, SoundSceneryName=music_label))
    generated = dict(bowl.flows())
    # The north pass needs new walk targets. Re-emit peak destinations
    # too, since the longer scene names no longer fit the old string pools.
    for event, configure in ((desert.TO_TEMPLE, configure_gate), (ASCEND, configure_gate), (DESCEND, configure_gate),
                             (burnt.THAW, burnt.configure), (burnt.FREEZE, burnt.configure),
                             (burnt.FROM_GARDEN, burnt.configure), (burnt.WALK_IN, burnt.configure)):
        generated[talk.flow_path(event)] = talk.flowchart(
            event, talk.message_file(event), ('Unused',), configure=partial(configure, event=event))
    for actor in FLOWS:
        path = talk.flow_path(actor)
        maps[path] = generated.get(path) or (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)

    source = byml.loads(raw(scene_path(sea.STOCK, 'Static')))
    marker, = (a for a in source['Actors'] if a['Gyaml'] == 'LocationArea')
    west, = (a for a in source['Actors'] if a['Hash'] == sea.WEST_START)
    static = dict(Actors=[dict(marker)], PhiveHeader={'PlacementGroups': []}, FilePath=WORK)
    dynamic = dict(Actors=[], FilePath=WORK)
    starts[AREA] = {}
    arrival = place_start(starts[AREA], START, AREA + '/Start', static, dynamic,
                          [-30., 62., 118.], [0., math.pi, 0.], api, template=west)
    starts[AREA][''] = dict(starts[AREA][START])
    ids = identity((static, dynamic))
    # Copy only the outdoor scene settings and native sound reference. Leave
    # story-dependent thawing, water, dungeon and baked data in the Fountain.
    settings = sea.field_settings(raw, banc_path, api, reference)
    for key in ('StaticCompoundMode', 'TerrainSceneName', 'TerrainSceneCategoryForBake', 'BakeUSD',
                'HeightMapParam', 'EnableWaterFogOffset', 'OverwriteWaterFogParam'):
        settings.pop(key, None)
    parent = byml.loads(raw(banc_path('ZoraFountain_Child')))
    adult = byml.loads(raw(banc_path(FOUNTAIN)))
    settings.update(Banc={'Main': WORK}, IsEnableRide=False, WorldMgrName=fmt.work(WORLD),
                    SoundSceneryName=music_label, EnvSetName=parent['EnvSetName'], CloudEnvType=parent['CloudEnvType'],
                    EnvEffectType=adult['EnvEffectType'])
    winter = byml.loads(raw(WORLD.replace(AREA, FOUNTAIN)))
    winter['Name'] = AREA
    del winter['WeatherData']['WeatherWorldSetting']
    maps[WORLD] = byml.dumps(winter)
    resource.need(WORLD, len(maps[WORLD]) + 65536)
    location = sea.register_location(settings, static, maps, resource, api, AREA, raw=raw, title=title('en'),
                                     volume=SUMMIT_VOLUME)

    fountain = scene_path(FOUNTAIN, 'Static')
    donors = {r['Hash']: r for r in byml.loads(raw(fountain))['Actors']}
    ambience = []
    for key, name, center, size in [
        (12494941750548106895, 'EftLoc_CameraEnvSnowEffect', [0., 126., 0.], [340., 300., 400.]),
        (6701953182127904802, 'SoundLocator_ZoraFountainAdultCold', [13., 191., -95.], [8., 4., 19.]),
    ]:
        donor = donors[key]
        if donor['Gyaml'] != name:
            raise ValueError(name)
        entry = place(static, name, AREA + '/' + name, center, [0.] * 3, size, *ids, api)
        placed = static['Actors'][-1]
        placed.pop('Bakeable')
        if 'Dynamic' in donor:
            placed['Dynamic'] = donor['Dynamic']
        ambience.append(dict(entry, actor=name, source_scene=fountain, source_hash=key))
    from encounters import clone_pack

    # The stock effect stops calculating at 80 m. The pass and summit are
    # both farther away. Keep its camera-area physics and ELink name local.
    weather, = (r for r in static['Actors'] if r['Gyaml'] == 'EftLoc_CameraEnvSnowEffect')
    pack, data = clone_pack(weather['Gyaml'], resource, tables, raw, api, lambda *_: None,
                            name='SnowMountain_CameraSnow')
    maps[pack] = data
    weather['Gyaml'] = 'SnowMountain_CameraSnow'
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == weather['Gyaml'])
    row.update(CalcRadius=235., DisplayRadius=250., LoadRadius=270.)
    ambience[0].update(source_actor=ambience[0]['actor'], actor=weather['Gyaml'])
    music = winter_music(static, ids, raw, scene_path, api)
    neighbors = residents(dynamic, ids, maps, tables, resource, raw, scene_path, api)
    mountain_roll.install(maps, tables, resource, raw, scene_path, api)
    ride = mountain_roll.place_ride(AREA, dynamic, ids, api, winter=True)
    gates = add_gates(village, static, ids, starts, maps, tables, resource, raw, scene_path, api)
    report['nowhere']['colossus_pass'] = desert.add(starts, maps, tables, resource, raw, scene_path, api)
    terrain = snow_terrain.build(static, dynamic, ids, maps, tables, resource, raw, scene_path, api)
    import mountain_trails
    report['burnt_mountain'] = burnt.add(static, dynamic, ids, starts, registry, settings, terrain,
                                         maps, tables, resource, raw, scene_path, banc_path, api)
    # Add live sound locators after the ash copy, without changing the mix.
    wind_scene = scene_path('DeathMountainTrail_Adult', 'Static')
    wind_id = 14287632280801232964
    wind, = (a for a in byml.loads(raw(wind_scene))['Actors'] if a['Hash'] == wind_id)
    if wind['Gyaml'] != HIGH_WIND:
        raise ValueError('Unexpected summit wind donor')
    for key, (center, size) in WIND_ZONES.items():
        entry = place(static, HIGH_WIND, AREA + '/Wind/' + key, list(center), [0.] * 3, list(size), *ids, api)
        static['Actors'][-1].pop('Bakeable')
        ambience.append(dict(entry, actor=HIGH_WIND, source_scene=wind_scene, source_hash=wind_id))
    trails = mountain_trails.dress(AREA, static, dynamic, ids, settings, terrain, maps, tables, resource,
                                   raw, scene_path, api, winter=True)
    report['goron_bowling'] = bowl.add(static, dynamic, starts, registry, settings, maps, tables,
                                        resource, raw, scene_path, banc_path, api, romfs)
    report['winter_colors'] = winter_colors.install(maps, tables, resource, raw, api, romfs)
    maps[banc_path(AREA)] = byml.dumps(settings)
    for layer, scene in (('Static', static), ('Dynamic', dynamic)):
        maps[scene_path(AREA, layer)] = byml.dumps(scene)
    burnt_data = report['burnt_mountain']
    for ground, target in ((terrain, burnt_data['summit']), (burnt_data['terrain'], burnt_data['foot'])):
        ground['camera_bodies'] = snow_terrain.art.camera_collision(
            (*ground['models'],target['actor']), maps, resource, api)
    for path, data in ((START_POSITIONS, starts), (pond_playarea.BANC_INFO, registry), *tables.items()):
        if isinstance(data, list):
            data.sort(key=lambda row: row['__RowId'])
        old = shared[path]
        shared[path] = byml.dumps(data)
        resource.need(path, resource.get(path) + max(0, len(shared[path])-len(old)) + 8192)
    report['snow_mountain'] = dict(area=AREA, location=location, world=WORLD, sound_scene=WINTER_MUSIC,
                                   music=music, residents=neighbors, ride=ride, gates=gates, trails=trails,
                                   ambience=ambience, arrival=arrival, landing=starts[AREA][START],
                                   terrain=terrain)
