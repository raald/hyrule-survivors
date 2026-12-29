"""Connect Cucci's native carry state to adult Link's native jump action."""
from pathlib import Path

import fortress_visit as logic

RANCH = 'Logic/LonLonRanch_Child_NoTerrain_Prefab_72fc.logic.module.ainb'
PICKUP = 'Logic/LakeHyliaHousing_CucciPickup.logic.module.ainb'
PLAYER_PARAM = 'Player/PlayerGameParam/Player.game__player__PlayerGameParam.bgyml'
JUMP_MULTIPLIER = 20
EXTRA_HEIGHT_M = 5.
PLAYER_JUMP = 'AI/Player.action.jump.module.ainb'


def pickup_logic(romfs, actor, following, held):
    """Adapt Talon's per-Super-Cucco pickup pulse to the rental's lifetime."""
    from ainb import AINB

    donor = AINB.from_binary((romfs / RANCH).read_bytes()).as_dict()
    data = dict(donor, Filename=Path(PICKUP).stem, Nodes=[], Commands=[], Modules=[],
                Blackboard={'F32': []}, Expressions={})
    def clone(name):
        return logic.add_node(data, next(n for n in donor['Nodes'] if n['Name'] == name))

    bird = clone('ActorLogicAnimalCucco')
    bird['Properties']['String'][0]['Default Value'] = actor
    # IgnoreAttackReaction is tied to Talon's quest step in the original.
    bird.update(Queries=[], Plugs={})
    for pin in bird['Parameters']['Inputs']['Bool']:
        if pin['Node Index'] >= 0:
            pin.update({'Node Index': -1, 'Output Index': 0, 'Flags': ['Uses Default']})
    rental = clone('HoldGameDataGetBoolSimple')
    rental['Parameters']['Inputs']['String'][0]['Default Value'] = following
    attach_pickup(clone, bird, (rental['Node Index'], 0), held)
    binary = AINB.from_dict(data).to_binary()
    if AINB.from_binary(binary).to_binary() != binary:
        raise ValueError('The Cucci pickup graph failed its round trip')
    return binary


def attach_pickup(clone, bird, enabled, held):
    lifted, = [i for i, pin in enumerate(bird['Parameters']['Outputs']['Bool'])
               if pin['Name'] == 'IsLifted' and pin['Is Output']]
    pulse = clone('OperateANDPulse')
    sources = [(bird['Node Index'], lifted), enabled]
    pulse['Parameters']['Inputs']['Bool'][0]['Sources'] = [
        {'Node Index': i, 'Output Index': port, 'Flags': []} for i, port in sources]
    pulse['Queries'] = [i for i, _ in sources]
    pulse['Plugs']['Generic'] = [{'Name': 'BoolMulti', 'Node Index': bird['Node Index']}]
    for i, port in enumerate(pulse['Parameters']['Outputs']['Bool']):
        port['Is Output'] = True
        write = clone('TriggerGameDataSetBool' + port['Name'])
        write['Parameters']['Inputs']['String'][0]['Default Value'] = held
        logic.bind_bool(write, 'IsDrive', (pulse['Node Index'], i))


def carry_actions(common, actor, bound_flag):
    """Observe the enter and leave phases of this Cucco's bound wing action."""
    from ainb import AINB
    from light_temple_echo import Graph

    def private(name):
        data = AINB.from_binary(common.read('AI/' + name + '.ainb')).as_dict()
        data['Filename'] = name.replace('Kokko', actor, 1)
        data['Blackboard'] = data['Blackboard'] or {'F32': []}
        return Graph(data, common)

    root = private('Kokko.action.root')
    native = 'Kokko.action.interruptstruggle.module'
    wings = private(native)
    command, = [c for c in root.data['Commands'] if c['Name'] == 'InterruptStruggle']
    entry = root.nodes[command['Root Node Index']]
    module, = [m for m in root.data['Modules'] if m['Path'] == native + '.ainb']
    if entry['Name'] != native:
        raise ValueError('Unexpected stock Cucco wing action')
    entry['Name'] = wings.data['Filename']
    module['Path'] = entry['Name'] + '.ainb'
    phase, = [n for n in wings.nodes if n['Node Type'] == 'Element_SplitTiming']
    for port in phase['Plugs']['Child']:
        if port['Name'] in ('Enter', 'Leave'):
            native_action = wings.nodes[port['Node Index']]
            receipt = wings.write(bound_flag, port['Name'] == 'Enter')
            port['Node Index'] = wings.parallel(native_action, receipt)['Node Index']
    return root, wings


def riding_passenger(graph, position_pack):
    """Publish the animated passenger seat from the adult rider's own scheduler."""
    from lake_cucco_companion import FOLLOWING, ON_EPONA, RIDING_GEAR, SEAT
    from lake_epona import ADULT
    from light_temple_echo import POSITION_AI

    chest = graph.native('Bubble.action.interruptrepelled.module', 'QueryModelGetBoneMatrix34f')
    chest['Properties']['String'][0]['Default Value'] = 'Spine_2'
    transform = graph.native('Bubble.action.interruptrepelled.module', 'QueryMathMtx34fToVec3fMat33f',
                             Matrix34f=chest)
    # Send the pose relative to Link. Cucci samples his world position in her own update.
    relative = graph.native('AISchedule.decideRoamTarget.module', 'QueryMathSubVector3f',
                            InputA=transform, InputB=graph.player_position())
    publish = graph.native(POSITION_AI, 'OneShotSetNonStructGameDataVector3', archive=position_pack,
                           GameDataFullName=SEAT, GameDataIndex=-1, Value=relative)
    publish['Properties']['Bool'][0]['Default Value'] = True  # ExecuteEveryFrame
    quadruped = graph.native('NpcCommon.event.root', 'QueryRiderGetRidingTargetInfoAsQuadruped')
    index, = [i for i, pin in enumerate(quadruped['Parameters']['Outputs']['Int']) if pin['Name'] == 'CurrentGear']
    gait = graph.native('NpcCommon.event.root', 'OneShotSetNonStructGameDataInt',
                        GameDataFullName=RIDING_GEAR, GameDataIndex=-1, Value=(quadruped, index))
    gait['Properties']['Bool'][0]['Default Value'] = True
    idle = graph.dummy()
    mounted = graph.read(ON_EPONA)
    stop = graph.select(mounted, graph.write(ON_EPONA, False), idle)
    ride = graph.parallel(publish, gait, graph.select(mounted, idle, graph.write(ON_EPONA, True)))
    horse = graph.native('Player.event.root', 'SelectorEventQueryPlayerCheckRideHorse',
                         ActorFileName=ADULT, IsRidingAny=False)
    horse['Plugs']['Child'] = [
        {'Name': 'True', 'Node Index': graph.select(chest, ride, stop)['Node Index']},
        {'Name': 'False', 'Node Index': stop['Node Index']},
    ]
    adult = graph.select(graph.native('Kokko.action.getangry.module', 'QueryIsPlayerChild'), stop,
                         graph.select(quadruped, horse, stop))
    return graph.select(graph.read(FOLLOWING), adult, stop)


def rental_jump(raw, common, height):
    """Choose one launch on entry to Link's native Jump command, on any control layout."""
    from ainb import AINB
    from lake_cucco_companion import BOUND, DUNE_BOUND, FOLLOWING, HELD
    from light_temple_echo import Graph

    data = AINB.from_binary(raw).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    graph = Graph(data, common)
    root = graph.nodes[data['Commands'][0]['Root Node Index']]
    native, = [n for n in graph.nodes if n['Name'] == 'ExecutePlayerJump']
    launch, = [p for p in root['Plugs']['Child'] if p['Node Index'] == native['Node Index']]

    def both(left, right):
        return graph.native('Amos.brain.landbattle.module', 'QueryLogicalConjunction', ValueA=left, ValueB=right)

    def either(left, right):
        return graph.native('Amos.brain.landbattle.module', 'QueryLogicalDisjunction', ValueA=left, ValueB=right)

    from sky_course import ACTIVE as lantern_run

    child = graph.native('Kokko.action.getangry.module', 'QueryIsPlayerChild')
    outside_race = graph.native('Bokoblin.action.interruptfrozen.module', 'QueryInvertBool',
                               Bool=both(graph.read(lantern_run), graph.read(DUNE_BOUND)))
    unavailable = either(both(child, outside_race),
                         graph.native('Area.root', 'QueryIsPlayingMainEvent'))
    gameplay = graph.native('Bokoblin.action.interruptfrozen.module', 'QueryInvertBool', Bool=unavailable)
    hands = graph.native('ActorCommon.OnInterruptActionEnter.module', 'QueryLifterIsStateBindWithLiftable')
    cucci = either(graph.read(HELD), graph.read(BOUND))
    rented = both(graph.read(FOLLOWING), cucci)
    eligible = both(both(gameplay, hands), either(rented, graph.read(DUNE_BOUND)))

    # Apply the boost once. Give the controller two simulation frames to
    # move before testing displacement, which is still zero at takeoff.
    impulse = graph.native('Kokko.action.forcereturnhome.module', 'OneShotPhysicsCctJump', JumpHeight=height)
    pose = graph.native('Kokko.action.root', 'OneShotASPlay')
    command, = [pin for pin in pose['Properties']['String'] if pin['Name'] == 'ASCommand']
    command['Default Value'] = 'Jump'
    velocity = graph.native('Weapon_PoeCantera.root', 'QueryGetActorVelocityFromDisplacement')
    vertical = graph.xyz((velocity, 1))  # LinearVelocity, then its Y component
    apex = graph.less_equal((vertical, 1), 0.)
    released = graph.native('Bokoblin.action.interruptfrozen.module', 'QueryInvertBool', Bool=hands)
    handoff = graph.native('_LocalModule_a8365e20ba42.module', 'ExecuteWaitInputTrue', Input=either(apex, released))
    # A ceiling also ends the rise. Bound the wait even if motion samples stall.
    wait = graph.parallel(handoff, graph.wait_frames(90), result_policy=1)
    boosted = graph.sequence(graph.parallel(impulse, pose), graph.wait_frames(2), wait, native)

    # Sample eligibility only at takeoff. Changes in midair must not restart
    # the sequence or interrupt the stock jump after handoff.
    select = graph.native('Enemy_Stalfos_LandBattle.actionseq.root', 'SelectorGenericMultiBool', MultiBool=eligible)
    for pin in select['Properties']['Bool']:
        if pin['Name'] == 'SelectChildOnEnterOnly':
            pin['Default Value'] = True
    select['Parameters']['Inputs']['Bool'] = [{'Name': 'MultiBool', 'Default Value': False, 'Sources': [
        {'Node Index': eligible['Node Index'], 'Output Index': 0, 'Flags': []}]}]
    select['Plugs']['Child'] = [{'Name': 'True', 'Node Index': boosted['Node Index']},
                                {'Name': 'False', 'Node Index': native['Node Index']}]
    launch['Node Index'] = select['Node Index']
    # The native jump starts here on every control layout. Drop the
    # skiff's moving walls and propulsion exactly as Stop here does.
    from island_boat import RIDING
    stop = graph.select(graph.read(RIDING), graph.write(RIDING, False),
                        graph.native('DropItem.root', 'OneshotDoNothing'))
    root['Plugs']['Child'].append({'Name': '', 'Node Index': stop['Node Index']})
    # B must neither release the guard nor launch the player off the ball.
    # Bypass the whole Jump command, including both native and Cucci impulses.
    from goron_bowling import ACTIVE
    gate = graph.select(graph.read(ACTIVE), graph.native('DropItem.root', 'OneshotDoNothing'), root)
    root['Flags'].remove('Is Root Node')
    gate['Flags'].append('Is Root Node')
    data['Commands'][0]['Root Node Index'] = gate['Node Index']
    return graph.binary()
