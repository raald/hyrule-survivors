"""The old lava slide, reached with Fire Arrows at the snow summit."""
from functools import partial
import math
from pathlib import Path

import character_talk as talk
import stone_passage as stone

AREA = 'LightAges_BurntMountain'
WORK = f'Work/Banc/Scene/LightAges/{AREA}.bcett.json'
WORLD = f'WorldMgr/WorldParam/{AREA}.game__wm__WorldParam.bgyml'
SUMMIT = 'AshSummit'
FOOT = 'FromMansionGarden'
GARDEN_START = 'FromBurntMountain'
WALK_IN = 'MansionGarden_LaneArrival'
ARRIVING = 'MansionGarden_RunningFromMountain'
# Keep the arch fixed. The original mansion's roof overhangs the north
# walk. The physical wall ends at Z -92.26, the facing masonry at -94.69.
GARDEN = stone.Portal(42.6, 114.11, -92.04, -math.pi/2, .92)
LANE_Z = -93.32
LANE_MOUTH = 24.9
GARDEN_LANDING = [38.4, GARDEN.y + .08, LANE_Z]
GARDEN_EXIT = [23.15, GARDEN.y, LANE_Z]
# Approach the opening slightly left of centre, clear of the house
# and the jamb. The camera fades as the player passes the front stones.
GARDEN_TARGET = GARDEN.local(x=-.87, z=1.65)
SEAL = 'BurntMountain_Limestone'
GARDEN_LOGIC = 'Logic/LightAges_GardenReturn.logic.module.ainb'
EYE_LOGIC = 'Logic/LightAges_ElementalEye.logic.module.ainb'
THAW = 'SnowMountain_Thaw'
FREEZE = 'BurntMountain_Freeze'
FLASH = 'BurntMountain_Reveal'
TO_GARDEN = 'BurntMountain_ToGarden'
FROM_GARDEN = 'MansionGarden_ToBurntMountain'
FLOWS = (THAW, FREEZE, FLASH, TO_GARDEN, FROM_GARDEN, WALK_IN)
TITLES = dict(en='Duality Ash Peak', de='Zwiespaltgipfel – Asche', es='Pico de la Dualidad – Ceniza',
              fr='Pic de la Dualité – Cendres', it='Picco della Dualità – Cenere', pt='Pico da Dualidade – Cinzas',
              nl='Dualiteitspiek – As', pl='Szczyt Dwoistości – Popiół', ru='Пик Двойственности – Пепел',
              ja='双相の峰・灰', ko='양면의 봉우리 · 재', zh='双相峰·灰烬')


def title(language):
    return TITLES.get(language, TITLES['en'])


def configure(chart, *, event):
    from evfl.util import make_index
    from light_temple import wait_for_loading, set_flag
    import heroes_call
    import mansion_garden as garden
    import pond_round
    import snow_mountain as snow
    import waystone_travel as travel

    chart.events.clear()
    graph = travel.EventGraph(chart)
    boot = talk.event_name(snow.ARRIVE)
    def run(name, target, following, *, complete):
        return graph.action(name, 'Player_Event', 'EventPlayerMove', {
            'WorldPos': target, 'MoveSpeed': 4.8, 'DecSpeedDistance': .3, 'IsSheathed': True,
            'ApplySlowMove': False, 'IsContinueMoveAnimeAfterFinish': False, 'IsWaitEnd': complete,
        }, following)

    if event == WALK_IN:
        from light_temple_realm_story import fade
        # The arrival crosses the outgoing sensor. Keep it disarmed until
        # the player has cleared the corner under event control.
        free = set_flag(graph, 'ReleaseLane', ARRIVING, False)
        emerge = run('RunOutOfAlley', GARDEN_EXIT, free, complete=True)
        reveal = fade(graph, 'RevealLane', 'In', emerge)
        reset = graph.action('LookDownLane', 'EventCamera',
                             'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                             {'CameraResetPolicy': 1}, reveal)
        # Reassert the alley pose after the garden restores its entrance
        # camera and saved position, while the screen is still black.
        mark = graph.action('StartInAlley', 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                            {'Position': GARDEN_LANDING, 'YAngle': math.degrees(GARDEN.yaw),
                             'EnableInAir': False, 'UseDemoWait': False, 'ASCommand': '',
                             'ClothWarpMode': 0, 'IsWaitEnd': True}, reset)
        root = set_flag(graph, 'ReserveLane', ARRIVING, True, wait_for_loading(graph, mark))
    elif event == FLASH:
        reveal = heroes_call.white(graph, 'AshToDaylight', 'In', None)
        reset = graph.action('ResetCamera', 'EventCamera',
                             'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                             {'CameraResetPolicy': 1}, reveal)
        root = wait_for_loading(graph, reset)
    elif event in (THAW, FREEZE):
        area, start = (AREA, SUMMIT) if event == THAW else (snow.AREA, snow.START)
        trip = pond_round.change_scene(graph, 'ChangeSeason', area, start,
                                       boot=talk.event_name(FLASH), fade_out=False)
        root = heroes_call.white(graph, 'ElementalFlash', 'Out', trip)
    elif event == FROM_GARDEN:
        trip = pond_round.change_scene(graph, 'BackToCinders', AREA, FOOT, boot=boot, fade_out=False)
        from light_temple import wait
        from light_temple_realm_story import fade
        dark = fade(graph, 'CrossFade', 'Out', trip)
        root = run('RunDownAlley', GARDEN_TARGET, wait(graph, 'UnderBanner', 91, dark), complete=False)
    else:
        def destination(label, area):
            return pond_round.change_scene(graph, label, area, GARDEN_START,
                                           boot=talk.event_name(WALK_IN), fade_out=False)
        # Match the windmill's story routing and first-visit setup. Never
        # bypass the sages, set their flags or drop into the battle map.
        trip = garden.choose_garden_state(graph, destination('Garden', garden.AREA),
                                          destination('SealedGarden', garden.epilogue.AREA))
        trip = heroes_call.begin(graph, set_flag(graph, 'ClearStrayArrow', garden.finale.PORTAL_HIT, False, trip))
        root = stone.walk_through(graph, stone.PASS, trip)
    chart.entry_points[0].main_event = make_index(root)
    chart.actors.pop(0)


def compile_assets(romfs, destination):
    from fortress_visit import bind_bool
    import kings_second_helping_dreams as sensors
    for event in FLOWS:
        talk.compile_assets(event, destination, talk.message_file(event), ('Unused',),
                            configure=partial(configure, event=event))

    # Use the core's native life-zero signal directly. No save flag or
    # village-wide attack polling. Each eye resets when its map is loaded.
    eye = sensors.map_logic(romfs, EYE_LOGIC)
    core = eye.node('ActorLogicInsideGanonCastleCore', 'Receiver')
    request = eye.node('ActorLogicEventRequestActor', 'Crossing')
    bind_bool(request, 'EventRequestTrigger', eye.output(core, 'IsLifeZero'))
    eye.write(destination / Path(EYE_LOGIC).name)

    # Read-only on this side. There is deliberately no damageable object.
    gate = sensors.map_logic(romfs, GARDEN_LOGIC)
    opened = gate.flag(stone.BURNT_OPEN)
    inside = sensors.threshold(gate, 'Approach')
    request = gate.node('ActorLogicEventRequestActor', 'Crossing')
    available = gate.gate(gate.flag(ARRIVING), either=True)[1]
    bind_bool(request, 'EventRequestTrigger', gate.gate(inside, opened, available)[0])
    gate.write(destination / Path(GARDEN_LOGIC).name)


FIRE = 1305706849
ICE = 2817341698
LIGHT = 3346875365
SOUND = 'DeathMountainCrater_Adult'


def receiver(name, element, maps, tables, resource, raw, api):
    """Use the native one-life core and its IsLifeZero output, with a private damage whitelist."""
    from encounters import clone_pack, set_damage_rate
    import light_temple_finale as finale
    import struct

    def restrict(data):
        # The three arrow variants share the Arrow damage type. Replace
        # only the Light element in the core's existing exception rule.
        params = api.zstool.Byml(data).root['ExternalDamageParameters']
        rule, = params['ExternalDamageExceptionDefines']
        match, = rule['Elements']
        light = struct.pack('<I', LIGHT)
        if match['DamageElements'] != [LIGHT] or data.count(light) != 1:
            raise ValueError('Unexpected elemental receiver rule')
        data = set_damage_rate(data, 0x59663556, 0xcc71a021, 0., api.byml)
        return data.replace(light, struct.pack('<I', element))

    def edit(source, components, param, private):
        def life(data):
            path = data['DamageParameters'].removeprefix('Work/').removesuffix('.gyml')+'.bgyml'
            data['DamageParameters'] = api.fmt.work(private(path, restrict))
        components['LifeRef'] = '?' + param(components['LifeRef'][1:], life)
        finale.receiver_body(source, components, param, api, (.87, .78, .23))

    path, data = clone_pack(finale.TARGET_SOURCE, resource, tables, raw, api, edit, name=name)
    maps[path] = data
    finale.hide_receiver(tables, api, name)


def eye(static, dynamic, ids, maps, tables, resource, raw, api, *, frost):
    import burnt_models as art
    import snow_models as models
    import snow_terrain as mt
    import pond_zora
    from lake_details import place

    name, event, element, x, z, yaw = (
        ('SnowMountain_IceEye', THAW, FIRE, 50.5, -103.8, -1.52) if frost else
        ('BurntMountain_FlameEye', FREEZE, ICE, -38., 117., 1.53))
    target = name+'Receiver'
    receiver(target, element, maps, tables, resource, raw, api)
    info = models.install(name, *art.shrine(frost), maps, tables, resource, raw, api,
                          atlas=art.EYES, painter=art.eyes)
    site = stone.Portal(x, mt.surface(x,z), z, yaw)
    rot = [0., yaw, 0.]
    stand = place(static, name, name+'/Stand', site.local(), rot, site.size(), *ids, api)
    # The Forest Temple's frozen target is two coincident models.
    # Only the existing single-arrow receiver should handle hits. Giving
    # the shell its stock physics would consume the arrow before the eye.
    overlays = {}
    pieces = [('Switch', 'Obj_EyeSwitch_A_02', 18179844149316132602 if frost else 10626901571824694765)]
    if frost:
        pieces.append(('Shell', 'Obj_Ice_A_01', 7118340232435063374))
    source_scene = 'ForestTemple' if frost else 'FireTemple'
    for suffix, source, key in pieces:
        actor = name+suffix
        output, donor = api.static_props.make(actor, source, None, tables, resource, raw, api,
                                              instance_headroom=128*1024)
        maps.update(output)
        face = place(static, actor, name+'/'+suffix, site.local(y=art.HEIGHT, z=.57),
                     rot, site.size(1.24,1.24,.79), *ids, api)
        overlays[actor] = dict(face, **donor, source_hash=key, source_scene=source_scene)
    pos = site.local(y=art.HEIGHT, z=.58)
    hit = place(dynamic, target, name+'/Receiver', pos, rot, site.size(), *ids, api)
    dynamic['Actors'][-1].pop('Bakeable')
    request = place(dynamic, 'EventRequestActor', name+'/Crossing', pos, rot, site.size(), *ids, api)
    dynamic['Actors'][-1].pop('Bakeable')
    dynamic['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
    pond_zora.add_presence(dynamic, EYE_LOGIC, [('Receiver',hit), ('Crossing',request)],
                           ids[0], maps, resource, api)
    return dict(stand, actor=name, model=info, event=event, receiver=dict(hit, actor=target),
                request=request, element=element, overlays=overlays)


def garden_pass(starts, maps, tables, resource, raw, scene_path, api):
    from farore_well import identity, place_start
    from lake_details import place, make_runtime_actor
    import mansion_garden as garden
    import pedestal_quest as quest
    import snow_models as art

    from hall_furnishings import tile_wall
    import pond_playarea

    # Only this inert limestone closes the garden side. Never place a
    # second stop at the alley mouth or connect the plug to a damage node.
    source = 'Land_Zora_LimeStone_Wall_A_03'
    model, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == source)
    bounds = art.slab(*([model['ModelAabb'+side][k] for k in 'XYZ'] for side in ('Min','Max')))
    output, _, _ = make_runtime_actor(SEAL, source, None, tables, resource, raw, api,
                                     dict(calc=86.,display=148.,load=170.), slab_bounds=[bounds],
                                     instance_headroom=128*1024)
    maps.update(output)
    turn = [0.,GARDEN.yaw,0.]
    size = GARDEN.size(.79,.58,.41)
    x,y,z = GARDEN.local(y=-.22,z=1.38)
    pos = api.static_props.fit(model, (x,z), y, turn, size, api)
    # Reuse the unmodified woodland rock, independent of the sages' seal.
    rock = garden.ROCK_SOURCE
    stone_model, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == rock)
    tile, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == pond_playarea.FLOOR_SOURCE)
    gates = {}
    for area in (garden.AREA, garden.epilogue.AREA):
        paths = [scene_path(area,l) for l in ('Static','Dynamic')]
        static, dynamic = (api.byml.loads(maps[p]) for p in paths)
        donor, = (r for r in dynamic['Actors'] if r.get('Name') == garden.ARRIVAL and r['Gyaml']=='StartPos')
        start = place_start(starts[area], GARDEN_START, area+'/'+GARDEN_START, static, dynamic,
                            GARDEN_LANDING, [0.,GARDEN.yaw,0.], api, template=donor)
        ids = identity((static, dynamic))
        # Continue just the two courses behind the house. Stretching both
        # courtyard walls to reach the rocks also changes their height and
        # moves the return wall. Keep the main panels at their original size.
        end = GARDEN.x + .55
        apron = tile_wall(dynamic, area+'/LaneWall', (34.78, end), -95., GARDEN.y, 2,
                          tile, ids, api, pitch=math.pi/2)
        low, high = GARDEN.y-.4, GARDEN.y+9.
        outer = {'PassBack': ([end, low, -95.2], [end+.14, high, -89.5]),
                 'LaneWall': ([34.7, low, -95.2], [end+.14, high, -94.69]),
                 'LaneReturn': ([34.4, low, -89.75], [end+.14, high, -89.5])}
        limits = [garden.place_player_block(dynamic, label, box, *ids, api)
                  for label, box in outer.items()]
        cameras = garden.hall.place_camera_walls(dynamic, outer, *ids, api, scene=area)
        backing = []
        for i,(dx,dz,yaw,scale) in enumerate((
                (9., .4, .18, [3.6,4.6,4.8]),
                (2.7,-5.7,-.36, [1.9,2.95,1.6]),
                (2.3, 5.3, .42, [1.8,2.4,1.5]))):
            angles = [0., yaw, 0.]
            point = api.static_props.fit(stone_model,(GARDEN.x+dx,GARDEN.z+dz),GARDEN.y-1.6,angles,scale,api)
            item = place(static, rock, f'{area}/MountainShoulder{i}', point, angles, scale, *ids, api)
            backing.append(dict(item, actor=rock, source_actor=rock, source_hash=garden.ROCK_SOURCE_HASH,
                                source_scene=scene_path('KokiriForest_Child','Dynamic'),
                                collision_shape=rock+'__Physical',
                                bounds=api.market_groups.bounds(stone_model, angles, scale, point, api)))
        seal = place(static, SEAL, area+'/Limestone', pos, turn, size, *ids, api)
        static['Actors'][-1]['Presence'] = quest.presence(stone.BURNT_OPEN, negated=True)
        door = stone.crossing(area, GARDEN, FROM_GARDEN, static, ids, maps, resource, api,
                              logic=GARDEN_LOGIC, seal=dict(seal, actor=SEAL, source_actor=source),
                              approach=([LANE_MOUTH+1.35,GARDEN.y+1.,LANE_Z], [1.58,2.4,1.35]))
        door.update(backing=backing, camera=cameras['PassBack'], lane_walls=apron,
                    player_limits=limits, camera_walls=cameras)
        gates[area] = dict(door, landing=start, release=GARDEN_EXIT)
        for path, scene in zip(paths, (static, dynamic)):
            data = api.byml.dumps(scene)
            resource.need(path, max(len(data)+65536, resource.get(path)+len(data)-len(maps[path])+8192))
            maps[path] = data
    return gates


def landscape(static, ash, props, ids, terrain, settings, maps, tables, resource, raw, api):
    from encounters import clone_pack
    from lake_details import place, place_points, point_template
    from mansion_garden import outdoor_light_base
    import burnt_models as art
    import snow_crags
    import snow_models as models
    import snow_terrain as mt

    catalog = {r['__RowId']:r for r in tables[api.fmt.ACTORINFO]}
    assets, placements = {}, {}

    def put(name, center, size=(1.,1.,1.), angles=(0.,0.,0.), *, scene=ash):
        name = name.replace('SnowMountain_', 'BurntMountain_')
        records = placements.setdefault(name, [])
        record = place(scene, name, f'{AREA}/{name}/{len(records)}', list(map(float,center)),
                       list(map(float,angles)), list(map(float,size)), *ids, api)
        records.append(record)
        return record

    def install(name, mesh, boxes=None, **options):
        name = name.replace('SnowMountain_', 'BurntMountain_')
        assets[name] = models.install(name, mesh, boxes, maps, tables, resource, raw, api,
                                      atlas=art.CINDERS, painter=art.ash, **options)

    mt.form(install, put, props, api, material='Material_Stone')

    # Match the silhouettes down to the individual boulders. Keep the
    # closed cores behind the old ice facades and discard those facades.
    for kind, seed in (('Granite',11), ('BoulderSnow',23), ('RangeCore',39), ('Boulder',41), ('Outcrop',42)):
        old = 'SnowMountain_'+kind
        name = 'BurntMountain_'+kind
        donor = terrain['models'][old]
        source = donor['source_actor']
        assets[name] = snow_crags.install_mass(name,source,catalog[source],seed,maps,tables,resource,raw,
                                               api,atlas=art.BASALT,painter=partial(art.ash,False))
        for r in static['Actors']:
            if r['Gyaml'] == old:
                put(name, r['Translate'], r['Scale'], r['Rotate'])

    def prop(name, source, shape):
        output, assets[name] = api.static_props.make(name, source, shape, tables, resource, raw, api,
                                                      instance_headroom=128*1024,
                                                      radii=dict(calc=95.,display=155.,load=185.))
        maps.update(output)

    def rooted(name, x, z, scale, yaw, depth):
        turn, size = [0.,yaw,0.], [scale]*3
        model = catalog[assets[name]['source_actor']]
        origin = api.static_props.fit(model, (x,z), mt.surface(x,z)-depth, turn, size, api)
        put(name, origin, size, turn)

    tree = 'BurntMountain_Snag'
    prop(tree, 'Land_Graveyard_Tree_A_02', 'Land_Graveyard_Tree_A_02__Physical')
    for i, stem in enumerate(terrain['placements']['SnowMountain_FrostTree']):
        x,_,z = stem['position']
        if i%4 == 2 or math.hypot(x+38,z-117)<6 or mt.clearance(x,z)<4.:
            continue
        rooted(tree,x,z,min(.97,stem['scale'][0]*1.21),stem['rotation'][1],.47)

    # Match the silhouettes, door angles and hearths of the winter village.
    import snow_village as village
    ruin, walls = village.house(winter=False)
    assets[village.RUIN] = models.install(village.RUIN, ruin, walls, maps, tables, resource, raw, api,
                                           atlas=village.CHARRED, painter=partial(village.paint,winter=False))
    for site,(yaw,scale) in village.HOMES.items():
        x,z,_ = mt.SITES[site]
        put(village.RUIN,(x,mt.surface(x,z),z),(scale,)*3,(0.,yaw,0.))
    # Use the same Goron City furnishings and composed bowls. No
    # Kakariko scaffolding across the porches or scripted pickups.
    for source_name, donor in terrain['models'].items():
        if not source_name.startswith(('SnowMountain_GoronProp','SnowMountain_GoronBowl','SnowMountain_RockSirloin')):
            continue
        name = source_name.replace('SnowMountain_','BurntMountain_')
        prop(name, donor['source_actor'], donor['collision_shape'])
        assets[name].update(source_scene=donor['source_scene'], source_hash=donor['source_hash'])
        for item in terrain['placements'][source_name]:
            put(name,item['position'],item['scale'],item['rotation'])
    put('EftLoc_KakarikoVillage_BurnedSmoke_00',(133.,mt.surface(133,-33),-33.))
    ash['Actors'][-1].pop('Bakeable')

    # A private copy keeps camera ash active across the entire descent.
    source = 'EftLoc_CameraEnv_DeathMtCrater_EnvEffect'
    weather = 'BurntMountain_AirborneAsh'
    path, maps_data = clone_pack(source, resource, tables, raw, api, lambda *_:None, name=weather)
    maps[path] = maps_data
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId']==weather)
    row.update(CalcRadius=235.,DisplayRadius=250.,LoadRadius=270.)
    put(weather,(0.,126.,0.),(340.,300.,400.))
    ash['Actors'][-1].pop('Bakeable')

    # The former trail markers lead the eye downhill. Break up the line
    # into small groups of lit fissures with a few still-smoking pockets.
    vent = 'BurntMountain_Fumarole'
    assets[vent] = models.install(vent, art.vent(), None, maps, tables, resource, raw, api,
                                  atlas=art.EYES, painter=art.eyes)
    points = []
    for i, mark in enumerate(terrain['placements'][mt.POST]):
        if i%5 in (1,3):
            continue
        x,_,z = mark['position']
        y = mt.surface(x,z)
        size = .66+.09*(i%4)
        put(vent, (x,y,z), (size,1.,size), mark['rotation'])
        # Keep the coals hot but let the low grove go violet.
        if y >= 76.:
            points.append(dict(name=f'{AREA}/Vent{i}', position=[x,y+.64,z]))
        if i in (0,7,12,20,24):
            put('EftLoc_DeathMtCrater_Smoke_0'+str(i%2), (x,y-.35,z), (.46,)*3)
            ash['Actors'][-1].pop('Bakeable')
    for label, point in [('Eye',[-36.6,64.7,117.]),('Tunnel',[-12.,111.,-7.]),('Ruins',[133.,139.,-33.])]:
        points.append(dict(name=AREA+'/'+label, position=point))
    glow = 'System/GameGraphics/LocationalLightPointSetting/BurntMountain_Coals.game__gfx__LocationalLightPointSetting.bgyml'
    maps[glow] = api.byml.dumps(dict(Name='Hot embers', Color=dict(R=1.,G=.19,B=.038,A=1.),
                                     Intensity=11., IsEnableExposure=False, IsUseColorTemperature=False,
                                     SourceAttenuationDistance=5.8, SourceRadius=.58))
    resource.need(glow,len(maps[glow])+8192)
    lights = outdoor_light_base(maps,api)
    place_points(lights,[dict(setting=glow,lights=points)],point_template(raw,api),raw,api)
    path = api.LIGHT_SCENE.format(AREA)
    maps[path] = api.byml.dumps(lights)
    resource.need(path,len(maps[path])+65536)
    settings['LocationalLightScenePlacement'] = api.fmt.work(path)
    return dict(models=assets, placements=placements, lights=path, glow=glow, weather=source)


def add(static, dynamic, ids, starts, registry, settings, terrain, maps, tables, resource, raw,
        scene_path, banc_path, api):
    from farore_well import identity, place_start
    import snow_mountain as snow
    import flooded_wasteland as sea

    if AREA in starts or any(r['__RowId']==AREA for r in registry):
        raise ValueError(f'{AREA} already registered')
    summit = eye(static, dynamic, ids, maps, tables, resource, raw, api, frost=True)
    gates = garden_pass(starts, maps, tables, resource, raw, scene_path, api)
    marker, = (r for r in static['Actors'] if r['Gyaml']=='LocationArea')
    ash = dict(Actors=[dict(marker)], PhiveHeader={'PlacementGroups':[]}, FilePath=WORK)
    props = dict(Actors=[],FilePath=WORK)
    starts[AREA] = {}
    donor, = (r for r in dynamic['Actors'] if r['Gyaml']=='StartPos' and r.get('Name')==snow.START)
    for key, pos, yaw in [(SUMMIT,[24.,190.1,-104.],1.18),(FOOT,[-30.,62.06,118.],math.pi)]:
        place_start(starts[AREA], key, AREA+'/'+key, ash, props, pos, [0.,yaw,0.], api, template=donor)
    starts[AREA][''] = dict(starts[AREA][SUMMIT])
    ids = identity((ash,props))
    reference, = (r for r in registry if r['__RowId']==snow.FOUNTAIN)
    sound, = (r['SoundSceneryName'] for r in registry if r['__RowId']==SOUND)
    registry.append(dict(reference, BancMain=WORK, __RowId=AREA, SoundSceneryName=sound))
    # The adult scene inherits its environment and world from the child
    # scene. Use only its atmosphere, never the crater's heat timer areas.
    crater = api.byml.loads(raw(banc_path('DeathMountainCrater_Child')))
    settings = dict(settings, Banc={'Main':WORK}, WorldMgrName=api.fmt.work(WORLD), SoundSceneryName=sound)
    for key in ('EnvSetName','CloudEnvType','EnvEffectType'):
        if key in crater:
            settings[key] = crater[key]
        else:
            settings.pop(key, None)
    world = api.byml.loads(raw(crater['WorldMgrName'].removeprefix('Work/').removesuffix('.gyml')+'.bgyml'))
    world['Name'] = AREA
    maps[WORLD] = api.byml.dumps(world)
    resource.need(WORLD, len(maps[WORLD])+65536)
    location = sea.register_location(settings, ash, maps, resource, api, AREA, title=title('en'),
                                     volume=([0.,126.,0.],[360.,300.,400.]))
    foot = eye(ash, props, ids, maps, tables, resource, raw, api, frost=False)
    door = stone.crossing(AREA, stone.PASS, TO_GARDEN, ash, ids, maps, resource, api, logic=stone.BURNT_LOGIC)
    land = landscape(static, ash, props, ids, terrain, settings, maps, tables, resource, raw, api)
    neighbors = snow.residents(props, ids, maps, tables, resource, raw, scene_path, api, winter=False)
    ride = snow.mountain_roll.place_ride(AREA, props, ids, api, winter=False)
    import mountain_trails
    trails = mountain_trails.dress(AREA, ash, props, ids, settings, land, maps, tables, resource,
                                   raw, scene_path, api, winter=False)
    maps[banc_path(AREA)] = api.byml.dumps(settings)
    for layer,scene in [('Static',ash),('Dynamic',props)]:
        path = scene_path(AREA,layer)
        maps[path] = api.byml.dumps(scene)
        resource.need(path,len(maps[path])+65536)
    return dict(area=AREA, location=location, world=WORLD, sound_scene=SOUND, summit=summit,
                foot=foot, door=door, gardens=gates, terrain=land, residents=neighbors, ride=ride, trails=trails)
