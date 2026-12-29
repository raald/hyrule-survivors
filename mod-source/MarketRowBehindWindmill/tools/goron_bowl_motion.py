"""Steering boundaries for the three snow shelves and the two automatic pushes."""
import math

import bean_ride
import character_idle
import character_talk as talk
import elevator_ai
import goron_bowling as bowl
import island_boat as boat
import mountain_roll as ride

SPEED = boat.SPEED
PUSH_SPEED = 1.9 * SPEED
ICE_SPEED = SPEED / 2  # Free ride cruise.
LENGTH, WIDE, TIP = 26., 15., 3.5
HALF_LANE = 9.5
FORK = 36.
# Inner limits along the bore, east to west. Start turning before the
# next pinch. The vault meshes extend a little beyond both portals.
BORE = ((16., -12., -6.), (11., -9.5, -5.), (-2., -8.7, -3.5),
        (-17., -11., -4.), (-32., -12., -8.), (-36., -10.5, -7.), (-46., -9., -4.))
OUTSIDE = (8., 19.)


def centerline(slope, x, z):
    if slope <= 2:
        return bowl.TURNS[slope-1][1]
    if x >= FORK:
        return bowl.TURNS[1][2]
    if z >= 1.:
        return sum(OUTSIDE)/2
    for edge, low, high in BORE:
        if x >= edge:
            return (low+high)/2
    return 3.


def carrier(common, rock):
    from light_temple_echo import Graph

    ports = {}

    def steering(node, inp, value, player, body, contact, height, stage, gate, velocity):
        heading, query, output, vector, scale, choose, below, combine, ahead, _, _ = (
            bean_ride.navigation(node, inp, value, player))
        zero = [0.] * 3

        def flag(key):
            return query('GetNonStructGameDataBool', {
                'Int': [inp('GameDataIndex', -1)], 'String': [inp('GameDataFullName', key)],
                'Bool': [inp('IsDirect', False)]}, {'Bool': [output('Value')]}, options=('DispError',))

        def invert(src, port=0):
            return query('InvertBool', {'Bool': [inp('Bool', False, src, port)]}, {'Bool': [output('Bool')]})

        def both(a, b):
            return combine('Conjunction', a, b)

        def axes(v, active):
            return query('MathVector3fGetElements', {'Vector3F': [vector('Vector', v)]},
                         {'Float': [output('f32_' + k, k in active) for k in 'XYZ']})

        def lower_z(z):
            return below(pos, z, 2)

        def norm(v):
            return query('MathNormalizeVector', {'Vector3F': [vector('Vector3f', v)]},
                         {'Float': [output('Magnitude', False)], 'Vector3F': [output('Vector3f')]})

        pivot = query('ActorGetPosition', {}, {'Vector3F': [output('Position')]})
        pos, stick = axes(pivot, 'XZ'), axes(heading, 'XZ')
        active, second, third = map(flag, bowl.FLAGS)
        throttle = flag(boat.THROTTLE)

        flat = query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', pivot)]},
                     {'Vector3F': [output('Vector')]})

        # Some ice pillars never report Dead. Test the rolling footprint
        # on the same update as velocity, independently of height or attack
        # events. Group by outward direction and keep the query trees shallow.
        def either(a, b):
            return combine('Disjunction', a, b)

        def any_hit(items):
            if len(items) == 1:
                return items[0]
            mid = len(items)//2
            return either(any_hit(items[:mid]), any_hit(items[mid:]))

        def toward(x, z):
            return query('MathSubVector3f', {'Vector3F': [inp('InputA', [x, 0., z]), vector('InputB', flat)]},
                         {'Vector3F': [output('Result')]})

        contacts = [[], []]
        for slope, spikes in enumerate(bowl.SPIKES, 1):
            for x, z in spikes:
                # Use the same native horizontal length check as the
                # free ride's seat, with no ground or break dependency.
                distance = query('MathGetVectorLengthXZ', {'Vector3F': [vector('Vector', toward(x, z))]},
                                 {'Float': [output('F32')]})
                contacts[int(z >= centerline(slope, x, z))].append(below(distance, bowl.RADIUS))
        slips = []
        for key, hits in zip(bowl.KICKS, contacts, strict=True):
            touch = any_hit(hits)
            ports[key] = both(active, touch)
            slips.append(either(touch, flag(key)))

        def aim(sign):
            # Player facing comes from the eight-way helm. Clip the uphill
            # half-plane to its lateral edge. A tiny downhill bias prevents
            # a permanently held side input from stalling the round.
            straight = [sign, 0., 0.]
            side = choose(below(stick, -.08, 2), [.08*sign, 0., -.997],
                          choose(below(stick, .08, 2), straight, [.08*sign, 0., .997]))
            uphill = below(stick, .08) if sign > 0 else invert(below(stick, -.08))
            direction = choose(throttle, choose(uphill, side, heading), straight)
            # Apply a single offset to the requested heading while the
            # slip lasts, including coasting with a neutral stick.
            theta = math.radians(bowl.DEFLECTION)
            lateral = query('MathCrossVector', {'Vector3F': [
                vector('FromVector', direction), inp('ToVector', [0., sign, 0.])]},
                {'Vector3F': [output('Vector')]})
            along = scale(direction, math.cos(theta))

            def kick(s):
                rotated = ahead(along, s*math.sin(theta), lateral)
                x = axes(rotated, 'X')
                backward = below(x, .08) if sign > 0 else invert(below(x, -.08))
                return choose(backward, [.08*sign, 0., s*.997], rotated)

            return choose(slips[0], kick(-1.), choose(slips[1], kick(1.), direction))

        west, east = aim(-1.), aim(1.)

        def band(direction, low, high, sign=-1.):
            # Project out-of-lane motion inward. The ride is driven by
            # velocity and ignores player-only physics barriers.
            return choose(lower_z(low), [.45*sign, 0., .893],
                          choose(lower_z(high), direction, [.45*sign, 0., -.893]))

        def bend(turn, direction):
            x, z, landing, sign = turn
            far = x-sign*LENGTH
            inside = below(pos, far) if sign < 0 else invert(below(pos, far))
            at_tip = below(pos, x+.35) if sign < 0 else invert(below(pos, x-.35))
            straight = band(direction, z-HALF_LANE, z+HALF_LANE, sign)
            incoming = choose(inside, toward(x, (z+landing)/2), straight)
            # Aim slightly past the mouth. The vector stays nonzero as
            # the actor crosses the release plane, even on a short frame.
            return incoming, at_tip, inside, toward(far-sign, landing)

        first, hit1, near1, out1 = bend(bowl.TURNS[0], west)
        middle, hit2, near2, out2 = bend(bowl.TURNS[1], east)
        # Z separates the branches once the player commits. The two
        # projections lead away from the split and never cross it again.
        cave = band(west, -13., 19.)
        for edge, low, high in reversed(BORE):
            cave = choose(below(pos, edge), cave, band(west, low, high))
        route = choose(lower_z(1.), cave, band(west, *OUTSIDE))
        last = choose(below(pos, FORK), route, band(west, -13., 17.))
        # Change direction at contact. Neither switchback has an
        # intermediate sideways leg or a second turn at the far rail.
        leg2 = both(second, invert(third))
        ports[bowl.SECOND] = both(active, both(invert(second), hit1))
        ports[bowl.THIRD] = both(active, both(leg2, hit2))
        middle = choose(near1, out1, middle)
        last = choose(near2, out2, last)
        pushing = combine('Disjunction', both(leg2, near1), both(third, near2))
        direction = norm(choose(third, last, choose(second, middle, first)))
        # Use the graveyard race shutter's native seconds comparison. It
        # follows the displayed minigame timer, including pauses.
        expired = query('MiniGameTimer', {'Int': [inp('LimitSec', bowl.LIMIT_SECONDS)]},
                        {'Int': [output('TimerSec', False)], 'Bool': [output('IsPassedLimit')]})
        # The chequered strip spans GOAL +/- 1 m. Latch its near edge
        # even if the rider leads the deck or moves during dismount.
        edge = bowl.GOAL + 1.
        crossed = both(third, either(below(pos, edge), below(axes(player, 'X'), edge)))
        finished = either(flag(bowl.ENDED), either(crossed, expired))
        ports[bowl.ENDED] = both(active, finished)
        moving = both(active, invert(finished))
        ports.update(moving=moving, seat=body)

        def ground(point):
            return ride.ground_probe(query, inp, vector, output, point)

        def lift(ray, base, index):
            rise = query('MathSubVector3f', {'Vector3F': [inp('InputA', zero, ray, 1),
                                                          inp('InputB', zero, base, index)]},
                         {'Vector3F': [output('Result')]})
            horizontal = query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', rise)]},
                               {'Vector3F': [output('Vector')]})
            return query('MathSubVector3f', {'Vector3F': [vector('InputA', rise), vector('InputB', horizontal)]},
                         {'Vector3F': [output('Result')]})

        here, there = ground(pivot), ground(ahead(pivot, ride.LOOKAHEAD, direction))
        slope = choose(invert(there, 1), zero, lift(there, here, 1))
        course = ahead(direction, 1. / ride.LOOKAHEAD, slope)
        # Cap propulsion after steering, even with full stick or a missed
        # ground ray. Keep the vertical correction at its normal strength.
        slipping = either(*slips)
        ports['slipping'] = slipping

        def pace(path):
            speed = choose(pushing, scale(path, PUSH_SPEED), scale(path, SPEED))
            return choose(slipping, scale(path, ICE_SPEED), speed)

        settle = ahead(pace(course), 12., lift(here, pivot, 0))
        travel = choose(moving, choose(invert(here, 1), pace(direction), settle), zero)
        forward = query('ActorGetForwardDir', {}, {'Vector3F': [output('Forward')]})
        cross = query('MathCrossVector', {'Vector3F': [vector('FromVector', forward), vector('ToVector', direction)]},
                      {'Vector3F': [output('Vector')]})
        turn = choose(moving, scale(cross, 5.), zero)
        return (node('UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps', queries=[turn, travel],
                     inputs={'Vector3F': [vector('AngularVelocity', turn), vector('LinearVelocity', travel)]}),)

    data = elevator_ai.graph(steering=steering)
    data['Filename'] = bowl.CARRIER + '.root'
    g = Graph(data, common)
    nodes = g.nodes
    drive, = nodes[0]['Plugs']['Child']
    signals = {k: nodes[i] for k, i in ports.items()}
    moving = signals['moving']

    def pose(command):
        action, = character_idle.graph(command)['Nodes']
        return g.add('UserDefined', action['Name'], inputs=action['Parameters']['Inputs'])

    # The map controller uses these same edges to run the rebound shot.
    gates = [g.select(signals[key], g.write(key, True), g.dummy()) for key in (bowl.SECOND, bowl.THIRD)]
    # End the walk override and release both the guard and the moving
    # seat before requesting results. Otherwise the player stays in the
    # mounted action until a manual jump interrupts it.
    drop = g.native('DgnObj_MovableBox.root', 'OneShotPhysicsRigidBodyRequestRemoveFromWorldByInput',
                    RigidBody=signals['seat'])
    dismount = g.parallel(g.write(boat.RIDING, False), g.write(boat.THROTTLE, False), drop)
    gates.append(g.select(signals[bowl.ENDED], g.sequence(dismount, g.write(bowl.ENDED, True)), g.dummy()))
    for key in bowl.KICKS:
        gates.append(g.select(signals[key], g.write(key, True), g.dummy()))
        clear = g.sequence(g.wait_frames(bowl.ICE_FRAMES), g.write(key, False))
        gates.append(g.select(g.read(key), clear, g.dummy()))
    rolling = g.select(signals['slipping'], pose(ride.ROLL), pose(ride.DASH))
    actions = [g.select(moving, rolling, pose(ride.CURL)),
               *ride.ride_effects(g, moving, moving, rock=rock), *gates,
               g.native('ElevatorLiftMove.module', 'ExecuteLODHoldDisableCounter'),
               g.native('NpcMusician.utility.root', 'ExecuteLODForbidModelOnlyLODForAI')]
    nodes[0] = talk.node(bowl.CARRIER, 0, 'Element_Simultaneous',
                         children=[drive['Node Index'], *(a['Node Index'] for a in actions)],
                         props={'Int': [talk.prop('EndPolicy', 0), talk.prop('ResultPolicy', 0)]})
    return g.binary()


def coasting_rider(player_pack, common):
    """Keep automatic turns when releasing the stick switches Walk to Wait."""
    from ainb import AINB
    from light_temple_echo import Graph

    data = AINB.from_binary(player_pack.read(boat.PLAYER_WAIT)).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    graph = Graph(data, common)
    root = graph.nodes[data['Commands'][0]['Root Node Index']]
    children = root['Plugs']['Child']
    if root['Node Type'] != 'Element_Simultaneous' or graph.nodes[children[-1]['Node Index']]['Name'] != 'ExecutePlayerWait':
        raise ValueError('Unexpected player wait action')

    def yaw(degrees):
        return boat.rider_yaw(graph, player_pack, degrees)

    # Keep both native wait actions. Only the bowling handoff supplies
    # angular velocity while idle, and it stops as soon as the seat drops.
    idle = graph.dummy()
    turn = graph.select(graph.read(boat.RIDING), turn_rider(graph, yaw, idle), idle)
    children.append({'Name': '', 'Node Index': turn['Node Index']})
    return graph.binary()


def turn_rider(graph, yaw, ordinary):
    """Turn the rider through the switchback while the helper has control."""
    forward = graph.native('ActorCommon.QueryMathCalcTargetIsInFront.module', 'QueryActorGetForwardDir')
    facing = graph.xyz(forward)
    x = (graph.xyz(graph.player_position()), 0)
    positive_z = graph.less_equal(0., (facing, 2))

    def orient(east):
        aligned = (graph.less_equal(.999, (facing, 0)) if east
                   else graph.less_equal((facing, 0), -.999))
        speed = 5. if east else -5.
        turn = graph.select(positive_z, yaw(speed), yaw(-speed))
        return graph.select(aligned, yaw(0.), turn)

    # Align during the approach, before the carrier issues its camera
    # reset, then keep the helm locked just through the accelerated exit.
    # At full speed, 11 m provides at least 36 updates at 30 Hz, enough
    # for the worst-case 180° reversal. Avoid looking back too early.
    left, right = (turn[0] for turn in bowl.TURNS)
    east, west = orient(True), orient(False)
    first = graph.select(graph.less_equal(x, left+11.), east, ordinary)
    approach = graph.select(graph.less_equal(right-11., x), west, ordinary)
    second = graph.select(graph.less_equal(x, left+LENGTH), east, approach)
    third = graph.select(graph.less_equal(right-LENGTH, x), west, ordinary)
    course = graph.select(graph.read(bowl.THIRD), third, graph.select(graph.read(bowl.SECOND), second, first))
    return graph.select(graph.read(bowl.ACTIVE), course, ordinary)
