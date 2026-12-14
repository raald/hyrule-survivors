"""Private courtyard actors, quiet royal sentries and local guard beats."""
from pathlib import Path
import math

import character_idle as idle
import character_patrol as patrol
import character_talk as talk
import light_temple_echo as echo
import light_temple_zelda as zelda
from lake_details import make_runtime_actor, place
from lake_talk import make_speaker


TAG = 'HyruleCastle_Inside'
STOCK = 'Banc/HyruleCastle/HyruleCastle_Static.bcett.byml.zs'
GANON = TAG + '_KneelingGanondorf'
LINK = TAG + '_CourtChildLink'
ZELDA = TAG + '_CourtChildZelda'
SENTRY = TAG + '_SpearSentry'
PATROLS = (TAG + '_WestPatrol', TAG + '_EastPatrol')
PACK_ACTORS = (GANON, LINK, ZELDA, SENTRY, *PATROLS)
GANON_SOURCE = 'Dm_Npc_Gerudo_Ganondorf'
GANON_PROJECT = 'Dm_HrlCastle_0050_Npc_Gerudo_GEU_Ganondorf_Child'
GANON_AS = f'AS/{GANON_PROJECT}.root.asb'
# Retain the fitted footprints and keep the top beyond ledge-grab height.
GANON_STOP_HEIGHT = 4.5
GANON_BODY = {'min': [-.47, -.025, -.39], 'max': [.47, GANON_STOP_HEIGHT, .69]}
SENTRY_SOURCE = 'Npc_Hylia_ImperialSoldier_002_Child'
SENTRY_DONORS = (6076453621581164151, 1678082309675993460)
PATROL_DONORS = (('Npc_Hylia_Soldier_021_Child', 13791255551109006406),
                ('Npc_Hylia_Soldier_024_Child', 5205105443331230277))
ACTOR_IDLE = {GANON: 'C06-B', LINK: echo.IDLES[1], ZELDA: zelda.IDLE, SENTRY: 'Wait'}
PATROL_SHA256 = ('85d2a8dc621cc8ed798f74633d851126869a4bb3fb04612524f69cfbec89e84e',
                 '18c83ed4edd3c485aaddfca4ee4b6cb9b6363be75dff1f03482499be8f71212b')
SOLDIER_IDLE = dict(node=87, name='Def_Wait_Garden')
SOLDIER_WALK = dict(node=22, name='Def_Move_Walk_Garden')
SOLDIER_SHAPE = 'Npc_Hylia_MS_cct_Standing'
CAST_STAIR = 1869481085214647979
CAST_ZELDA = 6486793333582114856
GUARD_ROOM = 'Model/Land_HrlCity_PotsRoom.Land_HrlCity_PotsRoom.bfres.zs'
GUARD_ROOM_MESHES = {'shield': 'ShieldA4__Mt_CmnTex_Map_CityPropsSet_HrlCity_ShopAnything_Inside_Iron',
                     'rack': 'SpearRack_3__Mt_Land_Gerudo_FortressArms_A_01',
                     'wall_rack': 'metal_003_low__Mt_CmnTex_Map_CityPropsSet_Land_Gerudo_FortressRoom_Hanger_A'}


def compile_assets(destination):
    from ainb import AINB
    import hashlib

    for actor in PACK_ACTORS:
        graph = patrol.graph(ambient_actor=actor) if actor in PATROLS else idle.graph(ACTOR_IDLE[actor])
        graph['Filename'] = actor + '.root'
        data = AINB.from_dict(graph).to_binary()
        if AINB.from_binary(data).to_binary() != data:
            raise ValueError(f'{actor} animation AI failed its round trip')
        (destination / (actor + '.root.ainb')).write_bytes(data)
        if actor in PATROLS:
            print(actor, hashlib.sha256(data).hexdigest())


def ai_path(actor):
    return f'AI/{actor}.root.ainb'


def prepare_ganondorf(maps, tables, resource, raw, api, ai):
    # The stock demo actor uses a dummy animation bank until the cutscene
    # attaches its performance. Bind only the first kneeling loop here.
    st = raw(GANON_AS + '.zs')
    if idle.direct_clip(st, 'C06-B', 9, 'C06-Npc_Gerudo_GEU_Ganondorf_Child-A-Lp') != st:
        raise ValueError('The kneeling command no longer points at the stock loop')
    output, _, _ = make_runtime_actor(GANON, GANON_SOURCE, None, tables, resource, raw, api,
                                      {'calc': 85., 'display': 100., 'load': 120.}, slab_bounds=GANON_BODY,
                                      instance_headroom=512 * 1024)
    path = f'Pack/Actor/{GANON}.pack.zs'
    pack = api.zstool.Sarc(output[path])
    files = {name: pack.read(name) for name in pack.names()}
    actor_path = api.fmt.actor_path(GANON)
    actor = api.byml.loads(files[actor_path])
    animation = f'Component/AnimationParam/{GANON}.engine__component__AnimationParam.bgyml'
    app = f'AI/AIInfo/{GANON}.engine__actor__AIInfo.bgyml'
    banks = [{'ModelProjectName': GANON_PROJECT}]
    actor['Components'].update(ASRef='?' + GANON_AS, AnimationRef='?' + animation, AIInfoRef='?' + app)
    files[animation] = api.byml.dumps({'AnimationResources': banks})
    files[actor_path] = api.byml.dumps(actor)
    files[app] = api.byml.dumps({'RootAIRef': f'Work/AI/Root/{GANON}.root.ain'})
    files[ai_path(GANON)] = ai
    output[path] = api.zsmod.sarc_pack(files)
    maps.update(output)
    for name in (actor_path, animation, app, ai_path(GANON)):
        resource.need(name, len(files[name]) + 8192)
    resource.need(path, len(output[path]) + 65536)
    row = next(r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == GANON)
    row['AnimationResources'] = banks


def make_guard(maps, tables, resource, raw, api, actor, donor, ai, *, walking):
    output = make_speaker(actor, donor, SOLDIER_SHAPE, 'Wait', {ai_path(actor): ai},
                          tables, resource, raw, api, passive=True, ambient_clip=SOLDIER_IDLE, keep_equipment=True)
    pack_path = f'Pack/Actor/{actor}.pack.zs'
    archive = api.zstool.Sarc(output[pack_path])
    files = {name: archive.read(name) for name in archive.names()}
    paths = api.paths(actor)
    body = files.get(paths['body_controller'])
    if walking:
        as_path = f'AS/{actor}.root.asb.zs'
        output[as_path] = idle.direct_clip(output[as_path], 'Walk', **SOLDIER_WALK)
    # Give standing and walking guards the same tested kinematic body.
    # Do not copy the stock schedule, chase AI, or perception components.
    ctr = api.byml.loads(body)
    for unit in ctr['RigidBodyControllerUnitAry']:
        unit['IsSkipTrackingWhenNoHit'] = False
    files[paths['body_controller']] = api.byml.dumps(ctr)
    shape = api.byml.loads(files[paths['shape']])
    prism, = shape['Prism']
    radius, height = .36, prism['HeightHead']
    auto = shape['AutoCalc']
    auto.update(Min=api.fmt.f3([-radius, 0., -radius]), Max=api.fmt.f3([radius, height, radius]),
                Center=api.fmt.f3([0., height / 2, 0.]), Tensor=api.fmt.f3([0., 0., 0.]),
                Volume=math.pi * radius ** 2 * (height - 2 * radius) + 4 * math.pi * radius ** 3 / 3)
    files[paths['shape']] = api.byml.dumps({'AutoCalc': auto, 'Capsule': [{
        'CenterA': api.fmt.f3([0., radius, 0.]), 'CenterB': api.fmt.f3([0., height - radius, 0.]),
        'Radius': radius, 'MaterialPresets': ['Material_Character']}]})

    output[pack_path] = api.zsmod.sarc_pack(files)
    maps.update(output)
    resource.need(pack_path, len(output[pack_path]) + 65536)
    for name in (paths['body_controller'], paths['shape']):
        resource.need(name, len(files[name]) + 8192)


def candelabra(dynamic):
    lights = sorted((actor for actor in dynamic['Actors']
                     if actor['Gyaml'] == 'Land_HrlCastle_CandleStick_C_01'
                     and -274. < actor['Translate'][2] < -272.), key=lambda a: a['Translate'][0])
    if len(lights) != 4:
        raise ValueError('Expected four gold candelabras along the audience wall')
    return lights


def sentry_lines(lights):
    a, b, c, d = (item['Translate'][0] for item in lights)
    return (a - 3., (a + b) / 2, (c + d) / 2, d + 3.)


def add(scene, dynamic, source, plan, maps, tables, resource, raw, api, used, srts, *, stations):
    stock = {a['Hash']: a for a in source['Actors']}
    rails = {r['Hash']: r for r in source['Rails']}
    x, y, z = plan['origin']

    def enter(actor, key, at, yaw, *, layer=scene):
        record = place(layer, actor, f'{TAG}/Court/{key}', at, [0., yaw, 0.], [1.] * 3, used, srts, api)
        return dict(record, actor=actor)

    def ai(actor):
        return (talk.ASSETS / Path(ai_path(actor)).name).read_bytes()

    prepare_ganondorf(maps, tables, resource, raw, api, ai(GANON))
    for actor, donor, shape in ((LINK, echo.MODELS[1], 'Player_Capsule_Child'),
                                (ZELDA, zelda.DONORS[zelda.CHILD][0], 'Npc_Kokiri_WC_cct_Standing')):
        maps.update(make_speaker(actor, donor, shape, ACTOR_IDLE[actor], {ai_path(actor): ai(actor)},
                                 tables, resource, raw, api, passive=True))
    made = {}
    link_x, link_y, link_z = stock[CAST_STAIR]['Translate']
    zelda_x, zelda_y, zelda_z = stock[CAST_ZELDA]['Translate']
    # Keep both faces inside the asymmetric center reveal from the hall.
    a = [link_x - .48, link_y, link_z]
    b = [zelda_x - .33, zelda_y, zelda_z + .62]
    made['link'] = dict(enter(LINK, 'Link', a, math.atan2(b[0]-a[0], b[2]-a[2])), source_hash=CAST_STAIR)
    made['zelda'] = dict(enter(ZELDA, 'Zelda', b, math.atan2(a[0]-b[0], a[2]-b[2])), source_hash=CAST_ZELDA)

    guards = [stock[h] for h in SENTRY_DONORS]
    if [g['Name'] for g in guards] != ['Soldier_L', 'Soldier_R'] or guards[1]['Gyaml'] != SENTRY_SOURCE:
        raise ValueError('Unexpected guards flanking the audience cutscene')
    audience_x = sum(g['Translate'][0] for g in guards) / 2
    audience_z = guards[1]['Translate'][2]
    # Kneel on the throne's centerline, retaining the native court's central X.
    throne = plan['furniture']['rooms']['throne_pair_bounds']
    throne_x, _, throne_z = [(lo + hi) / 2 for lo, hi in zip(throne['min'], throne['max'], strict=True)]
    made['ganondorf'] = dict(enter(GANON, 'Ganondorf', [audience_x, y + .025, throne_z],
                                  math.atan2(throne_x - audience_x, 0.)),
                            source_actor=GANON_SOURCE, donor_guards=list(SENTRY_DONORS),
                            animation=GANON_AS, command=ACTOR_IDLE[GANON], collision=GANON_BODY)

    make_guard(maps, tables, resource, raw, api, SENTRY, SENTRY_SOURCE, ai(SENTRY), walking=False)
    made['sentries'] = [
        dict(enter(SENTRY, f'Sentry/{i}', [plan['door']['previous_x'] if i == 0 else px,
                                          y + .025, audience_z + .05], 0.),
             previous_x=px, source_hash=SENTRY_DONORS[int(i >= 2)], source_actor=SENTRY_SOURCE,
             collision_shape=api.paths(SENTRY)['shape'])
        for i, px in enumerate(stations)
    ]

    made['patrols'] = {}
    # Refit the native two-anchor patrols to level walking strips through
    # the wings. A narrow third leg gives each soldier space to turn around
    # without using the vanilla garden navmesh or detecting the player.
    for actor, (donor, source_hash), digest, side, endpoints in zip(
            PATROLS, PATROL_DONORS, PATROL_SHA256, ('West', 'East'),
            ([[-25.1, -28.35], [-43.9, -28.35]], [[30.45, -27.10], [45.25, -27.10]]), strict=True):
        native = stock[source_hash]
        rail = rails[native['Rails'][0]['Dst']]
        assert native['Gyaml'] == donor and rail['Name'] == 'Guide' and len(rail['Points']) == 2
        a, b = endpoints
        turn_z = -27.15 if side == 'West' else -26.05
        waypoints = [[x + px, y + .055, z + pz] for px, pz in (a, b, [(a[0] + b[0]) / 2, turn_z])]
        speed = 1.03 if side == 'West' else 1.10
        behavior = patrol.render(waypoints, speed, template=talk.ASSETS / Path(ai_path(actor)).name, digest=digest)
        make_guard(maps, tables, resource, raw, api, actor, donor, behavior, walking=True)
        yaw = math.atan2(b[0] - a[0], b[1] - a[1])
        made['patrols'][side] = dict(enter(actor, side + 'Patrol', waypoints[0], yaw),
                                     source_hash=source_hash, source_actor=donor, source_rail=rail['Hash'],
                                     waypoints=waypoints, speed_mps=speed)

    return dict(made, source_scene=STOCK, guard_room=dict(model=GUARD_ROOM, meshes=GUARD_ROOM_MESHES))
