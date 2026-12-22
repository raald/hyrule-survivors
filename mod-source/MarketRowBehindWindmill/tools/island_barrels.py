"""Non-solid floats and their once-per-visit green rupees behind the islet hut."""
import math

import character_talk as talk
import island_boat
import island_crest

BARREL = 'PalmIsland_FloatingBarrel'
RUPEE = 'PalmIsland_BarrelRupee'
ACTORS = (BARREL, RUPEE)
FREEBOARD = .34
GAP = .40
DIP = .50
# The rider is amidships. Start the dip at the bow, allowing for the
# cask's radius and two physics ticks of forward travel at full speed.
REACH = island_boat.HULL_CLEARANCE + .45 + 2 * island_boat.SPEED / 30.
SCALE = 1.15
# Local +Y is the axis of the cask. Its pivot is at one end.
HALF_LENGTH = .495 * SCALE


def float_root(name, common):
    from light_temple_echo import actor_graph
    import sky_course

    g = actor_graph(name, common)
    no_hit = g.native('EnemyCommon.OneShotAppearOrDisappear.module', 'OneshotChangeForceNoHitMode',
                      IsNoHit=True, IgnoreCharactorCtrl=False, IgnoreExternal=False)
    transform = 'AISchedule.action.ReflectFlyMove.module'
    home = g.native('BassWander.actionseq.root', 'QueryActorGetHomePosition')
    pivot = g.native(transform, 'QueryActorGetPosition')
    center = home
    if name == BARREL:
        orientation = g.native(transform, 'QueryActorGetMat33F')
        shift = g.native('DungeonBossCommon.event.root', 'QueryMathRotateMat33FAndVector3f',
                         Vector=(0., HALF_LENGTH, 0.), Mat33F=orientation)
        center = g.native('ActorCommon.ExecuteSimpleCctTurn.module', 'QueryMathAddVector3f',
                          InputA=home, InputB=shift)
    distance = g.native(transform, 'QueryMathCalcVectorDistance', FromVector=g.player_position(), ToVector=center)
    near = g.native('AmosMoveToTarget.actionseq.root', 'QueryMathLessF32', F32=distance, F32Base=REACH)
    crossing = g.native('Amos.brain.landbattle.module', 'QueryLogicalConjunction',
                        ValueA=g.read(island_boat.RIDING), ValueB=near)

    # Both actors use the moorings' 5.4 s wave. The pressure offset is
    # independent of its phase, so the barrel never restarts or drifts.
    timer = g.native('AmosMoveToTarget.actionseq.root', 'ExecuteGenericCounter')
    # Amos binds BaseFrameTime to its own blackboard slot 2. Neither
    # float has a blackboard, so changing just the default leaves a null read.
    timer['Properties']['Float'] = [talk.prop('BaseFrameTime', 30. * island_boat.MOORED_PERIOD),
                                    talk.prop('RandomTimeMax', 0.)]
    angle = g.native('Animal_Epona.CheckChangeToMoveTo.module', 'QueryMathMulF32',
                     InputA=(timer, 1), InputB=math.tau)
    angle['Queries'].clear()  # PercentComplete is an action output, not a query.
    sine = g.native('Enemy_Poe_LandBattle.actionseq.root', 'QueryMathSinF32', Input=angle)
    wave = g.native(transform, 'QueryMathMulF32AndVector3f', F32=sine, Vector=(0., island_boat.MOORED_SWELL, 0.))
    offset = g.native('ActorCommon.interruptseq.module', 'QuerySelectVector3fByBool', Bool=crossing,
                      A=(0., -DIP, 0.), B=(0., 0., 0.))
    rest = g.native('ActorCommon.ExecuteSimpleCctTurn.module', 'QueryMathAddVector3f', InputA=home, InputB=offset)
    aim = g.native('ActorCommon.ExecuteSimpleCctTurn.module', 'QueryMathAddVector3f', InputA=rest, InputB=wave)
    error = g.native('AISchedule.decideRoamTarget.module', 'QueryMathSubVector3f', InputA=aim, InputB=pivot)
    speed = g.native(transform, 'QueryMathMulF32AndVector3f', Vector=error, F32=12.)
    move = g.native('Capstan.module', 'ExecutePhysicsRigidBodySetVelocityMps',
                    AngularVelocity=(0., 0., 0.), LinearVelocity=speed)
    # As in elevator_ai.stage, let the counter finish the parallel stage.
    drive = g.parallel(g.add('UserDefined', 'ExecuteGenericSetResultSuccess'), move, result_policy=1)
    bob = g.sequence(g.parallel(timer, drive), loop=True)
    if name == RUPEE:
        wait = g.add('UserDefined', 'ExecuteGenericBoolForceResult', queries=[crossing['Node Index']],
                     inputs={'Bool': [talk.input_value('Bool', False, crossing['Node Index'])]},
                     props={'Int': [talk.prop('FalseResult', 0), talk.prop('TrueResult', 2)]})
        grant = g.add('UserDefined', 'OneshotIncreaseRupee', inputs={'Int': [talk.input_value('Value', 1)]},
                      props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})
        chime = sky_course.pickup_chime(g)
        # Keep the spent actor hidden and resident until the map unloads.
        # No save slots, pickups in the water or repeated awards on a second lap.
        hide = g.native('DoorShutter.event.root', 'OneShotSetModelVisible', Bool=False)
        spent = g.native('ActorCommon.ExecuteSimpleCctTurn.module', 'ExecuteGenericSetResultBusy')
        # Use the flight game's always-audible listener. Give the sound
        # system a tick to emit before the gem's model is switched off.
        receipt = g.sequence(wait, grant, chime, g.wait_frames(1), hide, spent)
        keep = g.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter')
        bob = g.sequence(sky_course.allow_pickup_audio(g), g.parallel(keep, bob, receipt))
    g.root(g.sequence(no_hit, bob))
    return g.binary()


def compile_assets(destination, common):
    for name in ACTORS:
        (destination / f'{name}.root.ainb').write_bytes(float_root(name, common))


def make_float(name, source, maps, tables, resource, raw, api):
    from lake_details import make_runtime_actor
    import fairy_waystone
    import sea_guay
    import sky_course

    # A mover needs a physics body. Keep even its initialization shape
    # below the keel, before the first no-hit instruction runs.
    point = [0., 0., 2.5] if name == BARREL else [0., -3., 0.]
    slab = dict(min=[v-.03 for v in point], max=[v+.03 for v in point])
    output, _, _ = make_runtime_actor(name, source, None, tables, resource, raw, api,
                                      dict(calc=360., display=360., load=400.), slab_bounds=slab,
                                      instance_headroom=256*1024)
    path, = output
    pack = api.zstool.Sarc(output[path])
    files = {key: pack.read(key) for key in pack.names()}
    keys = api.paths(name)
    actor, controller, body, unit = (api.byml.loads(files[keys[k]]) for k in
                                     ('actor', 'controller', 'body', 'body_controller'))
    controller['AliasEntityList'] = [dict(AliasEntity='Main', ControllerName='Body',
                                          IsCharacterController=False, RigidBodyName='Physical')]
    unit['RigidBodyControllerUnitAry'][0]['IsSkipTrackingWhenNoHit'] = False
    body.update(MotionProperty='NoGravity', EnableLayerHitMask='FilterGroundAndWater')
    components = actor['Components']
    sea_guay.keep_active(name, files, components, raw, api)
    fairy_waystone.bind_root(name, files, components, resource, api)
    if name == RUPEE:
        link = f'Component/SLink/{name}.engine__component__SLinkParam.bgyml'
        # The ornamental rupee lacks the XLink component that dispatches
        # the flight course listener's SLink call.
        components.update(SLinkRef='?' + link,
                          XLinkRef='?Component/XLink/ActorBasic.engine__component__XLinkParam.bgyml')
        files[link] = api.byml.dumps({'UserName': sky_course.CHIME_USER})
        row = next(r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == name)
        row.update(SLinkUserName=sky_course.CHIME_USER)
    for k, data in [('actor', actor), ('body', body), ('controller', controller), ('body_controller', unit)]:
        files[keys[k]] = api.byml.dumps(data)
    for key, contents in files.items():
        resource.need(key, len(contents) + 8192)
    maps[path] = api.zsmod.sarc_pack(files, like=output[path])
    resource.need(path, len(maps[path]) + 65536)


def add(spots, level, dynamic, ids, maps, tables, resource, raw, api):
    from lake_details import place
    import neighborhood

    # The installer compiles Cucci while neighborhood is still loading.
    # Only the later placement pass needs the barrel donor.
    wood_scene, wood, wood_hash, _ = neighborhood.DONORS['Barrel']
    sources = {BARREL: wood, RUPEE: island_crest.SOURCE}
    for name, source in sources.items():
        make_float(name, source, maps, tables, resource, raw, api)
    models = {r['__RowId']: r for r in tables[api.fmt.ACTORINFO]}
    # At +90 degrees pitch the barrel's local -Z is its highest point.
    top = level + FREEBOARD
    pivot_y = top + models[BARREL]['ModelAabbMin']['Z'] * SCALE
    gem_y = top + GAP - models[RUPEE]['ModelAabbMin']['Y']
    floats = []
    for i, (x, z, degrees) in enumerate(spots):
        turn = [math.pi/2, math.radians(degrees), 0.]
        pivot = api.local_offset([x, pivot_y, z], turn, [0., -HALF_LENGTH, 0.])
        cask = place(dynamic, BARREL, f'{BARREL}/{i}', pivot, turn, [SCALE]*3, *ids, api)
        gem = place(dynamic, RUPEE, f'{RUPEE}/{i}', [x, gem_y, z], [0., 0., 0.], [1.]*3, *ids, api)
        floats.append(dict(barrel=cask, rupee=gem, center_xz=[x, z]))
    return dict(pairs=floats, sources=sources, gap_m=GAP, dip_m=DIP, reach_m=REACH,
                wood_scene=wood_scene, wood_hash=wood_hash, collision='NoHit')
