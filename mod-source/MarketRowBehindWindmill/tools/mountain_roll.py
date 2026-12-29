"""One rolling Goron per visit, steered with the player's skiff controls."""
import math

import character_talk as talk
import host_balloons
import island_boat as boat

NAME = 'Mountain_GoronRide'
# Keep the two existing session slots in place. The former dismiss-summit
# bit now selects a single Snow placement at load time, before AI starts.
AT_FOOT = 'MountainRide_DismissSummit'
PLACEMENT_FLAGS = (AT_FOOT, 'MountainRide_DismissFoot')
SOURCE = 'Npc_Goron_009_Child'
TRAIL = 'DeathMountainTrail_Child'
DONOR = 12073146686458436967
# The trail actor's Rolling_Middle sphere has a 0.6 m radius and centre height.
TOP = 1.20
OFFER_CARDS = ('Offer', 'Invite')
TEXT = {
    'en': ("Hop on, brother! You steer, I roll.\nJump to get off. Ready?", "Let's roll", "I'll walk"),
    'de': ("Steig auf, Bruder! Du lenkst, ich rolle.\nZum Absteigen springst du. Bereit?", 'Los geht’s', 'Ich laufe'),
    'fr': ("Tu diriges, je roule !\nSaute pour descendre. On y va ?", 'On roule', 'Je marche'),
    'es': ("¡Tú guías y yo ruedo!\nSalta para bajar. ¿Vamos?", 'A rodar', 'Voy a pie'),
    'it': ("Tu guidi, io rotolo!\nSalta per scendere. Andiamo?", 'Andiamo', 'Vado a piedi'),
    'pt': ("Você guia, eu rolo!\nPule pra descer. Vamos?", 'Vamos lá', 'Vou a pé'),
    'nl': ("Jij stuurt, ik rol!\nSpring om af te stappen. Kom je?", 'Daar gaan we', 'Ik loop wel'),
    'pl': ("Ty sterujesz, ja się toczę!\nZeskocz, żeby zsiąść. Ruszamy?", 'Ruszajmy', 'Pójdę pieszo'),
    'ru': ("Ты рулишь, я качусь!\nЧтобы слезть, прыгай. Поехали?", 'Катим', 'Я пешком'),
    'ko': ("방향은 네가 정해! 내릴 땐 뛰어내려!\n태워 줄까, 형제?", '출발', '걸어갈래'),
    'ja': ("オレが転がるから 方向は任せたゴロ！\n降りる時は ジャンプ！ 乗るゴロ？", '乗る', '歩く'),
    'zh': ("你指路，我来滚！想下去就跳！\n兄弟，要我背你一程吗？", '出发', '我走路'),
}


def messages(language):
    offer, yes, no = TEXT.get(language, TEXT['en'])
    return {'Offer': offer, host_balloons.LABEL: host_balloons.line(language, 0),
            '0001': talk.choice_period(yes), '0002': talk.choice_period(no)}


def configure(chart):
    from light_temple_realm_story import fade
    import pond_round
    import sky_course as race
    import waystone_travel as travel

    import goron_bowling as bowl
    offer, invite = chart.events
    event = travel.EventGraph(chart)
    # The starter may have stopped anywhere on the trail. Warp relative to it.
    from light_temple import wait
    # The talk starter still owns its pose until the event ends. Start
    # its ball animation under cover and let the blend finish in black.
    reveal = fade(event, 'Reveal', 'In')
    roll = event.action('CurlUnderCover', talk.STARTER, 'EventTriggerPlayAS',
                        dict(ASName=ROLL, SlotIdx=0, IsIgnoreSame=False),
                        wait(event, 'SettleRide', 12, reveal))
    start = race.flag(event, 'Roll', boat.RIDING, True, roll)
    warp = event.action('Mount', 'Player_Event', 'EventPlayerWarpToTargetActor', {
        'ActorName': talk.STARTER, 'InstanceName': '', 'TargetActorKind': 0, 'OffsetBase': 1,
        'PositionOffset': [0., TOP + .14, 0.], 'YAngle': 0.,
        'IsWaitEnd': True, 'UseDemoWait': True, 'ASCommand': 'EvtWait'}, wait(event, 'SeatRider', 4, start))
    reset = race.flag(event, 'Coast', boat.THROTTLE, False, warp)
    quiet = race.flag(event, 'NoWake', boat.POWERED, False, reset)
    game = pond_round.change_scene(event, 'Bowl', bowl.AREA, bowl.TOP, boot=talk.event_name(bowl.START))
    pond_round.choice(invite, event, {0: game}, labels=(4, 2), name='Confirm')
    pond_round.choice(offer, event, {0: fade(event, 'Cover', 'Out', quiet), 1: invite},
                      labels=(1, 3, 2), name='Accept')


def compile_flow(destination):
    talk.compile_assets(NAME, destination, talk.message_file(NAME), OFFER_CARDS, configure=configure)


STAND, CURL, ROLL, DASH = 'Act_Normal_Wait', 'Ball_Wait', 'Run_GoronRoll_01', 'Run_GoronRoll_02'
LOOKAHEAD = .90
MAX_STEP = .69
# The seat's corner is .778 m from the pivot. Keep a little over one
# sprint frame at the perimeter, without the old second 35 cm inset.
CLEARANCE = .94
# Start outside the rotating seat and its guard even on diagonals.
PROBE_START = .87
# Sweep at least one full frame even at sprint speed so a narrow obstacle
# cannot fall between consecutive rays. The perimeter is checked separately.
PROBE_END = PROBE_START + boat.SPEED / 30 + .02
# Inside faces of the player-only walls in snow_terrain.form. The overlaps
# at the pass let the centre of the ball cross the two sheet boundaries.
RIDE_ZONES = ((-71., -114., 71., 129.), (69., -36., 124., -10.), (122., -50., 164., 10.))
SEAT = dict(min=[-.55, 1., -.55], max=[.55, TOP, .55])


LIFE = 'RiderLife'
DRY = 'LastDryFooting'
# Room for the 60 cm ball and the rider to approach it again.
HEAT_MARGIN = 1.25


def ground_probe(query, inp, vector, output, position):
    # Cast from below our own seat. Both maps use GroundObject for the
    # mountain itself, so the skiff's ground exclusion cannot be used.
    return query('PhysicsRayCastDistanceToGroundFromPosition', {
        'Bool': [inp('IsIncludeWater', False), inp('IsNoHitGroundObject', False),
                 inp('IsOnlyGroundAndObjectAndWater', True)],
        'Float': [inp('RayLength', 1.86), inp('YOffset', .88)],
        'Vector3F': [vector('Position', position)]},
        {'Int': [output('HitMaterial', False)],
         'Bool': [output('IsLastMotionStatic', False), output('IsRayHitGround')],
         'Float': [output('DistanceToGround', False), output('GroundHeight', False)],
         'Vector3F': [output('GroundHitNormal', False), output('GroundHitPos')]}, options=('CalcOnce',))


def ride_graph(common, cucco, rock):
    import bean_ride
    import character_idle
    import elevator_ai
    from light_temple_echo import Graph

    ports = {}

    def steering(node, inp, value, player, body, contact, height, stage, gate, velocity):
        heading, query, output, vector, scale, choose, below, combine, ahead, obstruction, _ = (
            bean_ride.navigation(node, inp, value, player))
        zero = [0.] * 3

        def read(flag):
            return query('GetNonStructGameDataBool', {
                'Int': [inp('GameDataIndex', -1)], 'String': [inp('GameDataFullName', flag)],
                'Bool': [inp('IsDirect', False)]}, {'Bool': [output('Value')]}, options=('DispError',))

        def invert(flag, index=0):
            return query('InvertBool', {'Bool': [inp('Bool', False, flag, index)]}, {'Bool': [output('Bool')]})

        def either(*flags):
            result = flags[0]
            for other in flags[1:]:
                result = combine('Disjunction', result, other)
            return result

        def plus(a, b):
            offset = inp('InputB', b) if isinstance(b, list) else vector('InputB', b)
            return query('MathAddVector3f', {'Vector3F': [vector('InputA', a), offset]},
                         {'Vector3F': [output('Result')]})

        def minus(a, b, i=0, j=0):
            return query('MathSubVector3f', {'Vector3F': [inp('InputA', zero, a, i), inp('InputB', zero, b, j)]},
                         {'Vector3F': [output('Result')]})

        def flat(v):
            return query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', v)]},
                         {'Vector3F': [output('Vector')]})

        def vertical(v):
            return minus(v, flat(v))

        def axes(v, active='Y'):
            return query('MathVector3fGetElements', {'Vector3F': [vector('Vector', v)]},
                         {'Float': [output('f32_' + k, k in active) for k in 'XYZ']})

        def ground(position):
            return ground_probe(query, inp, vector, output, position)

        pivot = query('ActorGetPosition', {}, {'Vector3F': [output('Position')]})
        requested = read(boat.RIDING)
        delta = minus(player, plus(pivot, [0., TOP, 0.]))
        dy = axes(delta)
        radius = query('MathGetVectorLengthXZ', {'Vector3F': [vector('Vector', delta)]}, {'Float': [output('F32')]})
        # Tolerate one lost contact on a crest. The height gate still releases
        # the rider on jumping, even with a stale contact on the moving pad.
        off = either(below(dy, -.65, 1), invert(below(dy, .75, 1)),
                     invert(either(contact, below(radius, 1.05))))
        # Match GameSystemActor's player link and read Now, not Max. Let
        # normal combat resolve the hit (including tunic and invulnerability)
        # before dropping the seat guard. Never inflict a second hit here.
        link = 'game::actor::ActorLinkBase'
        actor = query('ActorSearchByName', {
            'Bool': [inp(k, False) for k in ('IsCheckAttached', 'IsCheckEquippedEnemy', 'IsCheckEquippedNPC')],
            'String': [inp('ActorName', 'Player')]}, {'Pointer': [dict(output('Actor'), Classname=link)]})
        life = query('LifeGetLifeByActor', {'Pointer': [inp('Actor', None, actor, 0, link)]},
                     {'Int': [output('Max', False), output('Now')]})
        previous = node('UserDefined', 'QueryBlackboardGetS32', outputs={'Int': [output('S32')]},
                        props={'Int': [value('BlackboardType', 0)], 'String': [value('BlackboardKey', LIFE)],
                               'Bool': [value('OutputOnlyOnEnter', False)]})
        hurt = query('MathLessS32', {'Int': [inp('S32', 0, life, 1), inp('S32Base', 0, previous)]},
                     {'Bool': [output('Bool')]})
        release = either(off, hurt)
        riding = combine('Conjunction', requested, invert(release))
        ports.update(riding=riding, stop=combine('Conjunction', requested, release),
                     life=life, pivot=pivot, player=player, requested=requested)

        # The player already owns the skiff's eight-way helm. Turn the model
        # to follow it, including a definite direction for a 180 degree turn.
        forward = flat(query('ActorGetForwardDir', {}, {'Vector3F': [output('Forward')]}))
        pair = {'Vector3F': [vector('FromVector', forward), vector('ToVector', heading)]}
        cross = query('MathCrossVector', pair, {'Vector3F': [output('Vector')]})
        dot = query('MathDotVector', pair, {'Float': [output('F32')]})
        reverse = choose(below(axes(cross), -.01, 1), [0., -2.4, 0.], [0., 2.4, 0.])
        yaw = choose(below(dot, 0.), reverse, scale(cross, 2.4))

        # Track the current floor and add the slope of the next wheel-length
        # to the travel direction. A drop, steep lip, or obstacle at either
        # body height parks the ride without locking the steering.
        here, there = ground(pivot), ground(ahead(pivot, LOOKAHEAD))
        drop = invert(here, 1)
        # A miss directly under the pivot used to strand the ball even
        # on reboarding. Bridge a seam only with two supported samples
        # ahead, both within a legal step of the current wheel height.
        near = ground(ahead(pivot, .30))
        lip = axes(vertical(minus(near, pivot, 1)))
        unsupported = combine('Conjunction', drop, either(invert(near, 1),
                              below(lip, -MAX_STEP, 1), invert(below(lip, MAX_STEP, 1))))
        slope = vertical(choose(drop, minus(there, pivot, 1), minus(there, here, 1, 1)))
        rise = axes(slope)
        # Physics rays can miss HitOnlyPlayer. Check the wheel's course
        # independently, including while sprinting along the summit wall.
        probe = axes(ahead(pivot, CLEARANCE), 'XZ')

        def inside(point, left, north, right, south):
            def between(axis, low, high):
                return combine('Conjunction', invert(below(point, low, axis)),
                               below(point, high, axis))
            return combine('Conjunction', between(0, left, right), between(2, north, south))

        outside = invert(either(*(inside(probe, *zone) for zone in RIDE_ZONES)))
        # Only Ash has lava.
        import burnt_mountain
        import mountain_trails as trails
        from carpenter_construction import CURRENT_BANC

        current = query('GetNonStructGameDataString64', {
            'Int': [inp('GameDataIndex', -1)], 'String': [inp('GameDataFullName', CURRENT_BANC)],
            'Bool': [inp('IsDirect', False)]}, {'String': [output('Value')]}, options=('DispError',))
        burnt = query('StringIsEqual', {'String': [inp('StringA', '', current), inp('StringB', burnt_mountain.AREA)]},
                      {'Bool': [output('IsEqual')]})

        def heat(point, *, locate=False):
            footprint = axes(point, 'XZ')
            centre = flat(point)
            hot = []
            for _, name, x, _, z in trails.fire_sites():
                reach = 1.7 if name == trails.INFERNO else .8
                distance = query('MathCalcVectorDistance', {
                    'Vector3F': [vector('FromVector', centre), inp('ToVector', [float(x), 0., float(z)])]},
                    {'Float': [output('F32')]}, options=('IsCalcSquareDistance', 'IsCalcXZDistance'))
                hot.append((below(distance, reach + HEAT_MARGIN), x, z))
            # Heat only selects a safe place for the empty Goron to stand.
            # Test his actual footprint, independent of the player's steering.
            for _, upper, (x, _, z), w, d in trails.pools():
                if upper:
                    dx, dz = w/2 + HEAT_MARGIN, d/2 + HEAT_MARGIN
                    hot.append((inside(footprint, x-dx, z-dz, x+dx, z+dz), x, z))
            if locate:
                # Reuse the footprint tests. A flame on a lava bank takes
                # priority over the pool beneath it.
                source = zero
                for hit, x, z in reversed(hot):
                    source = choose(hit, [float(x), 0., float(z)], source)
                ports['hazard'] = source
            return combine('Conjunction', burnt, either(*(hit for hit, _, _ in hot)))

        ports['hot'] = heat(pivot, locate=True)

        # On release move the empty carrier off the landing line, never the
        # player. Try both sides of the jump in the rider's frame. Reject a
        # cliff, a wall, or a landing already occupied by the rider.
        lateral = query('MathCrossVector', {'Vector3F': [vector('FromVector', heading),
                                                         inp('ToVector', [0., 1., 0.])]},
                        {'Vector3F': [output('Vector')]})

        def parking(sign):
            def offset(d):
                return plus(pivot, scale(lateral, d*sign))
            target = offset(1.7)
            ray = ground(target)
            lift = vertical(minus(ray, pivot, 1))
            step = axes(lift)
            distance = query('MathGetVectorLengthXZ', {'Vector3F': [vector('Vector', minus(target, player))]},
                             {'Float': [output('F32')]})
            # Leave clearance for the square seat, including at the summit.
            edge = axes(offset(2.5), 'XZ')
            room = either(*(inside(edge, *zone) for zone in RIDE_ZONES))
            wall = obstruction(plus(pivot, [0., .9, 0.]), PROBE_START*sign, 2.15*sign, direction=lateral)
            invalid = either(invert(room), wall, invert(ray, 1), below(distance, 1.4),
                             below(step, -.6, 1), invert(below(step, .6, 1)))
            return invert(invalid), plus(target, lift)

        left, a = parking(1.)
        right, b = parking(-1.)
        park = choose(left, a, b)
        ports['park'] = park
        ports['aside'] = invert(either(invert(below(radius, 1.38)), invert(either(left, right)), heat(park)))
        unsafe = either(outside, unsupported, invert(there, 1), below(rise, -MAX_STEP, 1),
                        invert(below(rise, MAX_STEP, 1)), below(dot, .55),
                        obstruction(plus(pivot, [0., 1.08, 0.]), PROBE_START, PROBE_END),
                        obstruction(plus(pivot, [0., 2.45, 0.]), PROBE_START, PROBE_END))
        moving = combine('Conjunction', riding, invert(unsafe))
        fast = combine('Conjunction', moving, read(boat.THROTTLE))
        ports.update(moving=moving, fast=fast, talk=invert(requested))
        course = plus(heading, scale(slope, 1. / LOOKAHEAD))
        pace = choose(fast, scale(course, boat.SPEED), scale(course, boat.SPEED / 2))
        settle = scale(vertical(minus(here, pivot, 1)), 12.)
        follow = choose(drop, zero, settle)
        travel = choose(riding, plus(follow, choose(moving, pace, zero)), zero)
        turn = choose(riding, yaw, zero)
        drive = node('UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps', queries=[turn, travel],
                     inputs={'Vector3F': [vector('AngularVelocity', turn), vector('LinearVelocity', travel)]})
        return (drive,)

    data = elevator_ai.graph(steering=steering)
    data['Filename'] = NAME + '.root'
    graph = Graph(data, common)
    nodes = graph.nodes
    drive, = nodes[0]['Plugs']['Child']
    nodes[0] = talk.node(NAME, 0, 'Element_Simultaneous', children=(drive['Node Index'],),
                         props={'Int': [talk.prop('EndPolicy', 0), talk.prop('ResultPolicy', 0)]})
    talk.add_interaction(data, NAME)
    selector, = (n for n in nodes if n['Node Type'] == 'Element_BoolSelector')
    signals = {k: nodes[i] for k, i in ports.items()}
    data['Blackboard'].update({
        kind: [{'Name': key, 'Blackboard Index': 0, 'Notes': '', 'Inherit Mode': 'DontInherit',
                'Default Value': default}]
        for kind, key, default in [('S32', LIFE, 0), ('Vec3f', DRY, (0., 0., 0.))]})

    def local(action, key, *, once=False):
        for pins in action['Properties'].values():
            for pin in pins:
                if pin['Name'] in ('ExecuteOnce', 'OutputOnlyOnEnter'):
                    pin['Default Value'] = once
                elif pin['Name'] == 'BlackboardKey':
                    pin['Default Value'] = key
                elif pin['Name'] == 'BlackboardType':
                    pin['Default Value'] = 0
        return action

    # Update the comparison baseline last. Both samples live on this
    # carrier alone, so reloads, age changes and boat trips share no history.
    remember_life = local(graph.native('Camera.event.root', 'ExecuteBlackboardSetS32',
                                       S32=(signals['life'], 1)), LIFE)
    reset_life = local(graph.native('Camera.event.root', 'ExecuteBlackboardSetS32', S32=0), LIFE, once=True)
    remember_ground = local(graph.native('Camera.event.root', 'ExecuteBlackboardSetVec3fToBlackBoard',
                                         Vector=signals['pivot']), DRY)
    dry = local(graph.native('_LocalModule_8c2f0ee2e805.module', 'QueryBlackboardGetVec3f'), DRY)
    # Mount uses the carrier's local +Z. Point it from the fire toward
    # the last safe footing, even if the rider hit the fire side-on.
    away = graph.native('AISchedule.decideRoamTarget.module', 'QueryMathSubVector3f',
                        InputA=dry, InputB=signals['hazard'])
    axes = graph.native('ActorCommon.OnInterruptActionEnter.module', 'QueryMathVector3fGetElements', Vector=away)
    yaw = graph.native('ActorCommon.QueryMathWhichSideIsTargetOn.module', 'QueryMathAtan2F32',
                       InputA=(axes, 0), InputB=(axes, 2))
    upright = graph.native('Enemy_Beamos.root', 'QueryMathGetIdentityMat33f')
    facing = graph.native('Dekubaba.action.turn.module', 'QueryMathRotateAxisMat33f',
                          Mat33f=upright, RotateAxis=[0., 1., 0.], RotAmountRad=yaw)
    retreat = graph.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=cucco,
                           Position=dry, Rotation=facing, UseRayCheck=False)
    step = graph.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=cucco,
                        Position=signals['park'], Rotation=signals['player'], UseRayCheck=False)
    on_release = graph.select(signals['hot'], retreat, graph.select(signals['aside'], step, graph.dummy()))
    recovery = graph.select(signals['stop'], on_release,
                            graph.select(signals['hot'], graph.dummy(), remember_ground))
    dismount = graph.select(signals['stop'], graph.write(boat.RIDING, False), graph.dummy())
    watch = graph.select(signals['requested'], graph.parallel(recovery, dismount, remember_life), reset_life)
    enable = graph.native('DoorChainLock.root', 'OneShotAttentionSenderChangeClientValid',
                          DoActionType=talk.TALK_ACTION, Bool=signals['talk'])
    request, = (n for n in nodes if n['Name'] == talk.REQUEST_ACTION)
    yes, = (p for p in selector['Plugs']['Child'] if p['Name'] == 'True')
    yes['Node Index'] = graph.select(signals['talk'], request, graph.dummy())['Node Index']

    def play(command):
        action, = character_idle.graph(command)['Nodes']
        return graph.add('UserDefined', action['Name'], inputs=action['Parameters']['Inputs'])

    # Only the skeletal animation spins. The rider's support stays level.
    rolling = graph.select(signals['fast'], play(DASH), play(ROLL))
    waiting = graph.select(signals['riding'], play(CURL), play(STAND))
    pose = graph.select(signals['moving'], rolling, waiting)
    effects = ride_effects(graph, signals['riding'], signals['moving'], rock=rock)
    actions = (pose, *effects,
               watch,
               graph.native('ElevatorLiftMove.module', 'ExecuteLODHoldDisableCounter'),
               graph.native('NpcMusician.utility.root', 'ExecuteLODForbidModelOnlyLODForAI'))
    children = nodes[0]['Plugs']['Child']
    children.insert(0, {'Name': '', 'Node Index': enable['Node Index']})
    children.extend({'Name': '', 'Node Index': n['Node Index']} for n in actions)
    host_balloons.attach(graph, NAME, disabled=signals['riding'])
    return graph.binary()


def track_fall_distance(graph):
    """Refresh Link's fall reference at the moving seat until dismount."""
    import field_scenes
    import goron_bowling as bowl
    from light_temple_spell import CURRENT_SCENE

    # This player action takes the current player position on every
    # update, including the last mounted one before a jump or forced stop.
    sync = graph.native('Player.event.root', 'OneshotEventPlayerRequestUpdateFallDistancePos')
    sync['Properties']['Bool'][0]['Default Value'] = True
    idle = graph.dummy()
    current = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                           GameDataFullName=CURRENT_SCENE)
    areas = (field_scenes.SNOW, field_scenes.ASH, bowl.AREA)
    local = graph.select_text(current, [(area, sync) for area in areas], idle)
    # The skiff shares the helm bits. Don't refresh ordinary falls at sea.
    return graph.select(graph.read(boat.RIDING), graph.select(graph.read(boat.ON_SKIFF), local, idle), idle)


def ride_effects(graph, riding, moving, *, rock=None):
    donor = 'DgnObj_MovableBox.root'
    guard = graph.native(donor, 'QueryPhysicsGetRigidBodyByControllerAndBodyName',
                         ControllerName='Body', RigidBodyName=boat.GUARD)
    on = graph.native(donor, 'OneShotPhysicsRigidBodyRequestAddToWorldByInput', RigidBody=guard)
    off = graph.native(donor, 'OneShotPhysicsRigidBodyRequestRemoveFromWorldByInput', RigidBody=guard)
    # One continuous native loop across both speeds. The selector leaves
    # (and fades the sound) on a blocked wheel, dismount or unload.
    rumble = graph.native('Player.event.root', 'ExecuteXLinkXlinkSearchAndEmit', String='GoronRoll')
    settings = dict(IsCalcUpdate=False, IsFadeOnLeave=True, IsUseElink=False, IsUseSlink=True)
    for pin in rumble['Properties']['Bool']:
        pin['Default Value'] = settings[pin['Name']]
    launch = graph.native('Common.event.root', 'OneShotXLinkSearchAndEmit',
                          ELinkCall=False, SLinkCall=True, XLinkKeyName='GoronRoll_Start')
    attack = ()
    if rock is not None:
        strike = graph.native('Obj_FallingRock_A_01.root', 'ExecuteSensorHitSetupAttack', archive=rock, AttackType=1)
        attack = (graph.select(moving, strike, graph.dummy()),)
    return (*attack, graph.select(moving, rumble, graph.dummy()), graph.select(riding, launch, graph.dummy()),
            graph.select(riding, on, off), boat.publish_live(graph, boat.ON_SKIFF, riding))


def compile_assets(romfs, destination):
    import build_row
    pack = romfs / 'Pack'
    dictionaries = build_row.zsmod.dicts_by_id(pack / 'ZsDic.pack.zs')

    def archive(path):
        return build_row.zstool.Sarc(build_row.zsmod.unzs((pack / path).read_bytes(), dictionaries)[0])

    graph = ride_graph(archive('AI.Global.Product.111.pack.zs'), archive('Actor/Animal_Cucco.pack.zs'),
                       archive('Actor/Obj_FallingRock_A_01.pack.zs'))
    (destination / f'{NAME}.root.ainb').write_bytes(graph)
    compile_flow(destination)


def contact_attack(files, components, controller, native, resource, raw, api, name, radius):
    """Epona's body hit, with a player attack sensor on a rolling object."""
    from carpenter_flags import name_hash
    fmt, byml = api.fmt, api.byml
    horse = api.zstool.Sarc(raw('Pack/Actor/Animal_Epona_Adult.pack.zs'))
    rider = api.zstool.Sarc(raw('Pack/Actor/Player_Adult.pack.zs'))

    def emit(key, data):
        files[key] = data if isinstance(data, bytes) else byml.dumps(data)
        resource.need(key, len(files[key])+8192)
        return key

    def stock(archive, path):
        return byml.loads(archive.read(path))

    def sensor(kind, tag, role, data):
        path = f'Phive/{kind}Param/{name}_Roll.phive__{kind}Param.bgyml'
        controller[tag+'NamePathAry'] = [dict(Name=role, FilePath=fmt.work(emit(path, data)))]

    for key, archive, path in (
            ('AffiliationRef', rider, 'Component/AffiliationParam/Player.game__component__AffiliationParam.bgyml'),
            ('SensorHitRef', horse, 'Component/SensorHitParam/Horse.game__component__SensorHitParam.bgyml')):
        components[key] = '?' + emit(path, archive.read(path))

    attack = stock(horse, 'GameBalance/AttackParam/Animal_Horse.game__gamebalance__AttackParam.bgyml')
    body, = (a for a in attack['AttackParams'] if a['AtSensors']==[name_hash('Body')])
    body['AttackType'] = byml.U32(name_hash('Default'))
    if radius is not None:
        # The dungeon spires are immune to the horse's Body damage. Both
        # the ice and the Tektites accept a hammer impact.
        body['DamageType'] = byml.U32(name_hash('Hammer'))
    attack['AttackParams'] = [body]
    path = emit(f'GameBalance/AttackParam/{name}.game__gamebalance__AttackParam.bgyml', attack)
    table = dict(Category='GameParameterTableDefault', Components={'gamebalance_AttackParam': '?'+path})
    path = emit(f'GameParameter/GameParameterTable/{name}.engine__actor__GameParameterTable.bgyml', table)
    components['GameParameterTableRef'] = '?'+path

    # Keep the trail Goron's tracking controller, with no HitToPlayer filter.
    unit = stock(native, 'Phive/RigidBodyControllerSensorParam/Npc_Goron_GON_Rolling_Atk.phive__RigidBodyControllerSensorParam.bgyml')
    part, = unit['RigidBodyControllerUnitAry']
    part.update(Name='Body', ShapeName='RollHit', ContactCollectionName='Atk', IsSkipTrackingWhenNoHit=False)
    sensor('RigidBodyControllerSensor', 'ControllerSensor', 'Atk', unit)
    hit = stock(horse, 'Phive/RigidBodySensorParam/EngineRom_Horse_Link_Atk_0.phive__RigidBodySensorParam.bgyml')
    hit.update(LayerSensor='PlayerAttack', ShapeName='RollHit')
    sensor('RigidBodySensor', 'RigidBodySensor', 'Body', hit)
    receipt = 'Phive/ContactCollectionSensorParam/PlayerAttackReceipt.phive__ContactCollectionSensorParam.bgyml'
    sensor('ContactCollectionSensor', 'CColSensor', 'Atk', rider.read(receipt))
    shape = stock(horse, 'Phive/ShapeParam/Animal_Horse_Atk.phive__ShapeParam.bgyml')
    sphere, = shape['Sphere']
    if radius is not None:
        sphere['Radius'] = radius
        shape['AutoCalc'].update(Tensor=fmt.f3([.4 * radius**2]*3), Volume=4*math.pi*radius**3/3)
    center = (0., .9 if radius else .67, .15)
    sphere['Center'] = fmt.f3(center)
    for k, shift in (('Center', 0.), ('Min', -sphere['Radius']), ('Max', sphere['Radius'])):
        shape['AutoCalc'][k] = fmt.f3([v+shift for v in center])
    path = emit(f'Phive/ShapeParam/{name}_Roll.phive__ShapeParam.bgyml', shape)
    controller['ShapeNamePathAry'].append(dict(Name='RollHit', FilePath=fmt.work(path)))


def install(maps, tables, resource, raw, scene_path, api, *, name=NAME, course_ai=None, radius=None):
    """Use the trail model and animations without the patrol, damage or quest AI."""
    import bean_ride
    import character_idle
    import fairy_waystone
    import sea_guay
    from carpenter_flags import name_hash
    from lake_details import make_runtime_actor

    byml, fmt = api.byml, api.fmt
    donor, = (r for r in byml.loads(raw(scene_path(TRAIL, 'Static')))['Actors'] if r['Hash'] == DONOR)
    if donor['Gyaml'] != SOURCE:
        raise ValueError('Unexpected rolling Goron on Death Mountain Trail')
    native = api.zstool.Sarc(raw(f'Pack/Actor/{SOURCE}.pack.zs'))
    bindings = byml.loads(native.read(fmt.actor_path(SOURCE)))['Components']
    commands = character_idle.command_roots(raw(bindings['ASRef'][1:] + '.zs'))
    if not {STAND, CURL, ROLL, DASH} <= commands.keys():
        raise ValueError('Missing trail Goron motion')
    output, _, _ = make_runtime_actor(name, SOURCE, None, tables, resource, raw, api,
                                      dict(calc=400., display=425., load=450.), slab_bounds=[SEAT])
    archive, = output
    pack = api.zstool.Sarc(output[archive])
    files = {k: pack.read(k) for k in pack.names()}
    keys = api.paths(name)
    actor = byml.loads(files[keys['actor']])
    components = actor['Components']
    components.update(ASRef=bindings['ASRef'], AnimationRef=bindings['AnimationRef'],
                      SLinkRef=bindings['SLinkRef'],
                      XLinkRef='?Component/XLink/ActorBasic.engine__component__XLinkParam.bgyml')
    sound = components['SLinkRef'][1:]
    files[sound] = native.read(sound)
    resource.need(sound, len(files[sound]) + 8192)
    bank = components['AnimationRef'][1:]
    files[bank] = native.read(bank)
    row, = (r for r in tables[fmt.ACTORINFO] if r['__RowId'] == name)
    row['AnimationResources'] = byml.loads(files[bank])['AnimationResources']
    resource.need(bank, len(files[bank]) + 8192)

    if course_ai is None:
        talk.bind_actor(name, files, actor, resource, raw, api, close_talk=True)
        client = f'Attention/ClientParam/{name}_Talk.game__attention__ClientParam.bgyml'
        params = byml.loads(files[client])
        # The seated rider is directly over the speaker and inside the guard.
        params['CheckList'] = [p for p in params['CheckList'] if p['CheckType'] != name_hash('Line')]
        for check in params['CheckList']:
            fan = check['CheckTypeAreaFan']
            if fan['AttentionFanRadius']:
                fan.update(AttentionFanAngle=180.)
        files[client] = byml.dumps(params)
        resource.need(client, len(files[client]) + 8192)
    lod = sea_guay.keep_active(name, files, components, raw, api)
    policy = byml.loads(files[lod])
    policy.update(EnableRescueDistanceLimit=False, UseActiveAsMoving=True)
    controller, body, unit, shape = (byml.loads(files[keys[k]])
                                     for k in ('controller', 'body', 'body_controller', 'shape'))
    controller['AliasEntityList'] = [dict(AliasEntity='Main', ControllerName='Body',
                                          IsCharacterController=False, RigidBodyName='Physical')]
    shape['Box'][0]['MaterialPresets'] = ['Material_Character']
    bean_ride.rider_contact(controller, body, unit)
    boat.add_guard(name, controller, body, unit, files, raw, resource, api,
                   half_x=.53, half_z=.53, top=TOP, height=2.4)
    contact_attack(files, components, controller, native, resource, raw, api, name, radius)
    if course_ai is None:
        course_ai = ride_graph(api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs')),
                               api.zstool.Sarc(raw('Pack/Actor/Animal_Cucco.pack.zs')),
                               api.zstool.Sarc(raw('Pack/Actor/Obj_FallingRock_A_01.pack.zs')))
    fairy_waystone.bind_root(name, files, components, resource, api, binary=course_ai)
    for path, data in ((lod, policy), (keys['actor'], actor), (keys['body'], body),
                       (keys['controller'], controller), (keys['body_controller'], unit), (keys['shape'], shape)):
        files[path] = byml.dumps(data)
        resource.need(path, len(files[path]) + 8192)
    maps[archive] = api.zsmod.sarc_pack(files, like=output[archive])
    resource.need(archive, len(maps[archive]) + 65536)


def place_ride(area, dynamic, ids, api, *, winter):
    import math
    from lake_details import place
    from snow_terrain import surface

    def host(summit):
        x, z, tx, tz = (27., -102.4, 34., -96.) if summit else (-31., 114.8, -27., 109.)
        yaw = math.atan2(tx-x, tz-z) + (-math.pi/2 if summit else math.pi/2)
        label = NAME + ('_Codex' if winter and not summit else '')
        record = place(dynamic, NAME, area+'/'+label, [x, surface(x, z), z],
                       [0., yaw, 0.], [1.]*3, *ids, api)
        placed = dynamic['Actors'][-1]
        placed.pop('Bakeable')
        placed.update(Name=label, MoveRadius=400.)
        if winter:
            # Mutually exclusive for the entire visit, even if the player
            # opens the Codex chest while riding.
            placed['Presence'] = dict(FlagName=AT_FOOT, IsCheckLazy=False, IsNegation=summit)
        return record

    record = host(winter)
    if winter:
        record['codex_host'] = host(False)
    return dict(record, actor=NAME, event=talk.event_name(NAME), source_scene=TRAIL, source_layer='Static',
                source_hash=DONOR, source_actor=SOURCE, source_shape='Npc_Goron_GON_Rolling_Middle',
                seat=SEAT, guard=boat.GUARD, sounds=['GoronRoll_Start', 'GoronRoll'],
                animations=[STAND, CURL, ROLL, DASH],
                cruise_mps=boat.SPEED / 2, sprint_mps=boat.SPEED)
