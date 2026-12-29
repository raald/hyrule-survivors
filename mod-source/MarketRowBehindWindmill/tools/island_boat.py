"""Fishing pond skiffs. Each hull and its walkable deck move as one."""
import math

import character_talk as talk

HULL = 'Land_LakeHrl_Boat_A_01'
PLACEMENT = 2482659198698162712
# The pond stairs are baked into the donor. Use a narrower three-piece
# wood deck around the physical hull instead of bringing its stairs to sea.
DECK = [
    dict(min=[-4.1, -2.35, .02], max=[-.85, -.6, 2.2]),
    dict(min=[-4.94, -1.85, .42], max=[-4.1, -.6, 1.8]),
    dict(min=[-.85, -1.85, .42], max=[-.04, -.6, 1.8]),
]
# A centred, level collision deck on the rope-free Lake Hylia farm boat.
# Its longitudinal axis is local Z. The deck stays walkable when parked.
SKIFF = 'Land_LakeHrl_FarmBoat_A_01'
SKIFF_HASH = 6417215892983515617
SKIFF_SCALE = [.88, .80, .88]
DECK_Y = .64 + .10 / SKIFF_SCALE[1]
GUARD_X = .87 - .15 / SKIFF_SCALE[0]
# The 35 cm player prism and the tracking body can be one 30 Hz tick
# apart at full speed. Allow that travel inside the wall's inner face.
GUARD_Z = .78 / SKIFF_SCALE[2]
SEA_REACH_BONUS = .5
SKIFF_DECK = [
    dict(min=[-.94, -.50, -1.65], max=[.94, DECK_Y, 1.65]),
    dict(min=[-.56, -.10, 1.65], max=[.56, DECK_Y, 2.45]),
    dict(min=[-.56, -.10, -2.45], max=[.56, DECK_Y, -1.65]),
]
DRAFT = .33
SWELL = .18
ROLL = math.radians(5.5)
SWELL_KEY = 'SkiffWaveOffset'
COURSE_KEY = 'SkiffTravel'
TURN_KEY = 'SkiffYaw'
SWELL_STEPS = 12
SWELL_FRAMES = 114  # 3.8 seconds at the native 30 Hz counter rate
HULL_CLEARANCE = 2.35  # includes the bow corners during a turn
MOORED_SWELL = .065
MOORED_PERIOD = 5.4
GUARD = 'RiderGuard'
GUARD_HEIGHT = 3.
RENTED = 'MirageSea_SkiffRented'
RIDING = 'MirageSea_SkiffUnderWay'
THROTTLE = 'MirageSea_SkiffThrottle'
ON_MOORING = 'MirageSea_OnMooredDeck'
ON_SECOND = 'MirageSea_OnSecondDeck'
TIED = {'MirageSea_TiedBoat': ON_MOORING, 'MirageSea_SecondBoat': ON_SECOND}
POWERED = 'MirageSea_SkiffPowered'
CRUISE_CUE = 'SkiffCruise'
FAST_CUE = 'SkiffDash'
MIN_STROKE_FRAMES = 60  # protect the entire first two seconds at 30 Hz
BEAN_BERTH = 'MirageSea_SkiffAtBean'
TENT_BERTH = 'MirageSea_SkiffAtTent'
BERTHS = {BEAN_BERTH: 'bean_berth', TENT_BERTH: 'tent_berth'}
TRANSIENTS = (ON_SECOND, POWERED, *BERTHS)
ON_SKIFF = 'MirageSea_OnSkiffDeck'
FOOTSTEPS_MUTED = 'MutedBoatFootsteps'
PLAYER_WALK = 'AI/Player.action.walk.module.ainb'
PLAYER_WAIT = 'AI/Player.action.wait.module.ainb'
LAUNCHED = 'MirageSea_SkiffLaunched'
WIND = 'PalmIsland_WindSail'
DEFAULT_OUT = 'MirageSea_SunsetSkiffOut'
WIND_OUT = 'MirageSea_WindSkiffOut'
# Keep the original flags and actor IDs so the Wind rig survives an upgrade.
DEFAULT, WIND_RIG, TWILIGHT, MAJORA, DIEGO, PEAKS = 'Default', 'Wind', 'Twilight', 'Majora', 'Diego', 'Peaks'
LEFT = (WIND_RIG, TWILIGHT, MAJORA)
RIGHT = (DEFAULT, DIEGO, PEAKS)
EXTRAS = (TWILIGHT, MAJORA, DIEGO, PEAKS)
UNLOCKS = {rig: f'PalmIsland_Found{rig}' for rig in (*LEFT, DIEGO, PEAKS)}
ITEMS = {rig: f'PalmIsland_Cloth{rig}' for rig in UNLOCKS}
PREFERENCES = {WIND_RIG: WIND, **{rig: f'PalmIsland_{rig}Sail' for rig in EXTRAS}}
OUT = {DEFAULT: DEFAULT_OUT, WIND_RIG: WIND_OUT, **{rig: f'MirageSea_{rig}SkiffOut' for rig in EXTRAS}}
LENT = 'MirageSea_ZoraLentSkiff'
FEE = 5
MIDSHIPS = [-2.49, -.36, 1.11]
SPEED = 7.15 * 1.3  # full speed in m/s, cruise uses half
STICK_THRESHOLD = .15
ROAM_M = 850.


def original_sail_flags(transient):
    # Keep both retired Bare records in their original slots. The selector
    # ignores them, so an old bare skiff gets Default Cloth on next entry.
    for rig in (TWILIGHT, MAJORA, DIEGO):
        yield PREFERENCES[rig], None
        yield OUT[rig], transient
    yield 'PalmIsland_BareSail', None
    yield 'MirageSea_BareSkiffOut', transient
    for rig in (*LEFT, DIEGO):
        yield UNLOCKS[rig], None


def peaks_flags(transient):
    return ((UNLOCKS[PEAKS], None), (PREFERENCES[PEAKS], None), (OUT[PEAKS], transient))


def publish_live(graph, flag, query):
    publish = graph.write(flag, query)
    repeat, = (p for p in publish['Properties']['Bool'] if p['Name'] == 'ExecuteEveryFrame')
    repeat['Default Value'] = True
    return publish


def stick_active(graph, player_pack):
    return graph.native('Player.action.grabpushpull.module', 'QueryPlayerCheckLeftStickLength',
                        archive=player_pack, Threshold=STICK_THRESHOLD)


def player_throttle(graph, player_pack):
    """Read the stick on its owning player, even while pushing against a wall."""
    stick = stick_active(graph, player_pack)
    return graph.select(graph.read(RIDING), publish_live(graph, THROTTLE, stick), graph.dummy())


def rider_yaw(graph, player_pack, degrees):
    # Use the player's hookshot turn control alongside its speed control.
    turn = graph.native('Player.action.hookshotshoot.module', 'ExecutePlayerUpdateAngularVelocity',
                        archive=player_pack, AngularVelocity=(0., math.radians(degrees), 0.))
    turn['Properties']['Bool'] = [talk.prop('IsRadianPerFrame', True)]
    return turn


def helm_turn(graph, player_pack):
    """Steer from the player's own eight-way input relative to their facing."""
    direction = graph.native('Player.action.grabpushpull.module', 'QueryPlayerCalcActorRelativeDigitalInput',
                             archive=player_pack)
    index = direction['Node Index']

    def yaw(degrees):
        return rider_yaw(graph, player_pack, degrees)

    # As in grabpushpull, 7/0/1 are forward and 3/4/5 backward.
    # Ease off in the two forward diagonals. Commit to one side for a
    # straight reversal until the stick falls in a neighbouring sector.
    straight = yaw(0.)
    port, starboard = yaw(2.8), yaw(-2.8)
    turns = (straight, yaw(1.6), port, port, port, starboard, starboard, yaw(-1.6))
    select = graph.add('Element_S32Selector', queries=[index],
                       inputs={'Int': [talk.input_value('Input', 0, index)]},
                       props={'Int': [talk.prop('CalculateTiming', 0), talk.prop('InputValue', 0)],
                              'Bool': [talk.prop('ChildFrameSync', False), talk.prop('IsNoSelectIfSameInstance', False),
                                       talk.prop('IsNoSelectWhenChildBusy', False)]})
    select['Plugs'] = {
        'Int': [{'Node Index': index, 'Name': 'Input', 'Unknown': 0, 'Default Value': 0}],
        'Child': [{'Node Index': turn['Node Index'], 'Name': '', 'Condition': sector}
                  for sector, turn in enumerate(turns)]
                 + [{'Node Index': straight['Node Index'], 'Name': '', 'Is Default': True}],
    }
    ordinary = graph.select(stick_active(graph, player_pack), select, straight)
    # On a bowling handoff, turn with the ball before the next downhill
    # input. The regular skiff and free mountain ride keep the same helm.
    import goron_bowl_motion
    return goron_bowl_motion.turn_rider(graph, yaw, ordinary)


def steady_rider(player_pack, common):
    """Keep the stick and facing live without walking into the moving bow guard."""
    from ainb import AINB
    from light_temple_echo import Graph

    data = AINB.from_binary(player_pack.read(PLAYER_WALK)).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    graph = Graph(data, common)
    root = graph.nodes[data['Commands'][0]['Root Node Index']]
    children = root['Plugs']['Child']
    move = graph.nodes[children[-1]['Node Index']]
    if root['Node Type'] != 'Element_Simultaneous' or move['Name'] != 'ExecutePlayerMove':
        raise ValueError('Unexpected player walk action')
    # Run the native standing action instead of competing with Move's
    # animation every frame. Keep the deck's velocity separate from ours.
    stand = graph.native('Player.action.wait.module', 'ExecutePlayerWait', archive=player_pack)
    steady = graph.native('Player.action.hookshotshoot.module', 'ExecutePlayerUpdateForwardSpeed',
                          archive=player_pack, SpeedMpf=0.)
    helm = graph.parallel(stand, steady, helm_turn(graph, player_pack))
    steering = graph.native('Amos.brain.landbattle.module', 'QueryLogicalConjunction',
                            ValueA=graph.read(RIDING), ValueB=graph.read(ON_SKIFF))
    children[-1]['Node Index'] = graph.select(steering, helm, move)['Node Index']
    return graph.binary()


def player_footsteps(graph, muted, remember):
    """Release our own suppression once on leaving, then leave ordinary audio alone."""
    def change(silent):
        sound = graph.native('Common.event.root', 'OneShotSoundChangeForbidEmitFootStep', IsForbid=silent)
        return graph.parallel(sound, remember(silent, FOOTSTEPS_MUTED))

    idle = graph.dummy()
    board = graph.select(muted, idle, change(True))
    leave = graph.select(muted, change(False), idle)
    # The sea skiff is visible before rental. Recall clears ON_SKIFF
    # explicitly, so contact can mute footsteps even before cast-off.
    skiff = graph.select(graph.read(ON_SKIFF), board, leave)
    return graph.select(graph.read(ON_MOORING), board, graph.select(graph.read(ON_SECOND), board, skiff))


def install_wake_sounds(maps, resource):
    """Give each rider two gains for the surface stroke. Leave swimming untouched."""
    from struct import pack, unpack_from
    from combat_xlink import BankEdit
    from garden_organ import BANK

    original = data = maps[BANK]
    for user in ('Player_Adult', 'Player_Child'):
        bank = BankEdit(data, user, 34)
        # SwimDash switches between underwater and surface sounds. Keep
        # just the two surface samples and their native random weights.
        surface = bank.keys.index(b'SwimDash_Water')
        row = bank.records[surface]
        offset, = unpack_from('<Q', row, 32)
        kind, first, last = unpack_from('<Iii', data, bank.table_end + offset)
        if kind != 2 or bank.keys[first:last+1] != [b'SwimDash_00', b'SwimDash_01']:
            raise ValueError(f'Unexpected surface stroke group for {user}')
        values = unpack_from(f'<{bank.num_direct}f', data, bank.direct_end - 4*bank.num_direct)
        for cue, gain in ((CRUISE_CUE, .25), (FAST_CUE, .75)):
            volume = values.index(gain)
            ref = bank.user_triggers - bank.table_end + len(bank.new_containers)
            parent = bank.add_call(row, cue, asset=-1, ref=ref)
            bank.new_containers.extend(pack('<Iii4x', kind, parent+1, parent+2))
            for i, leaf in enumerate(bank.records[first:last+1]):
                params = bank.params(leaf)
                if b'Volume' in params or unpack_from('<i', leaf, 16)[0] != surface:
                    raise ValueError(f'Unexpected stroke gain or parent for {user}')
                params[b'Volume'] = volume
                asset, ref = bank.add_asset(params)
                weight, = unpack_from('<Q', leaf, 40)
                bank.add_call(leaf, f'{cue}_{i:02}', asset=asset, ref=ref, parent=parent, condition=weight)
        data = bank.build()
    maps[BANK] = data
    resource.need(BANK, len(data) + max(resource.get(BANK) - len(original), 65536))


def player_wake(graph):
    """Choose the level at the start of each stroke and let its tail finish."""
    def play(key):
        return graph.native('Common.event.root', 'OneShotXLinkSearchAndEmit',
                            ELinkCall=False, SLinkCall=True, XLinkKeyName=key)

    # The opposite roll starts at frame 57 and lasts one swell step.
    # Either catch its tail or sit it out. Choose once per fast stroke,
    # so a skipped beat can't reroll every tick while the hull leans.
    rest = graph.add('Element_RandomSelector',
                     children=[graph.wait_frames(frames)['Node Index']
                               for frames in (MIN_STROKE_FRAMES, SWELL_FRAMES * 3 // 4)],
                     props={'Int': [talk.prop('JudgeTiming', 0), talk.prop('NumHistory', 0),
                                    talk.prop('NumSharedHistory', 0)],
                            'Bool': [talk.prop('ChildFrameSync', False),
                                     talk.prop('IsNoSelectWhenChildBusy', True)]})
    for branch, weight in zip(rest['Plugs']['Child'], (3., 2.), strict=True):
        branch['Weight'] = weight
    dash = graph.sequence(play(FAST_CUE), rest)
    cruise = graph.sequence(play(CRUISE_CUE), graph.wait_frames(MIN_STROKE_FRAMES))
    beat = graph.select(graph.read(THROTTLE), dash, cruise, hold=True)
    moving = graph.select(graph.read(POWERED), beat, graph.wait_frames(1), hold=True)
    return graph.select(graph.read(RIDING), graph.sequence(moving, loop=True), graph.dummy())


def skiff_name(boat, rig=DEFAULT):
    return boat + ('Free' if rig == DEFAULT else rig)


def launch_site(config, level, home):
    # At home the stern faces straight down the short western pier.
    x, z = config['home_launch_xz' if home else 'launch_xz']
    degrees = config['home_launch_yaw_degrees'] if home else config['launch_yaw_degrees']
    return [x, level - DRAFT, z], degrees


def arrival_flags():
    import flooded_wasteland as sea
    import palm_island
    import sea_crossings as routes
    import sea_shelter as tent
    import sky_course

    return ((sea.AREA, palm_island.OWNED, (routes.FROM_LAKE, sea.START), BEAN_BERTH, True),
            (sea.AREA, palm_island.OWNED, (routes.RIDGE, tent.CASTLE_START, tent.START, tent.SONG_START,
                                         'ReturnFromDreamWorld', sky_course.RETURN), TENT_BERTH, True))


def owner_berths(config, level):
    for flag, key in BERTHS.items():
        x, z = config[key]['xz']
        yield flag, (x, level-DRAFT, z), config[key]['yaw_degrees']


def berth_on_entry(graph, config, level):
    # Move the already selected rig once, before the arrival fade clears.
    # The beach sign can still recall it at its original placement.
    idle = graph.dummy()
    choose = idle
    for flag, position, yaw in owner_berths(config, level):
        angle = math.radians(yaw)
        heading = graph.native('Player.event.root', 'QueryMathCalcRotTowardTarget',
                               FromPos=(0., 0., 0.), TargetPos=(math.sin(angle), 0., math.cos(angle)),
                               UpVec=(0., 1., 0.))
        warp = graph.native('Player.event.root', 'OneshotWarpToTargetPosAndRot',
                            Position=position, Rotation=heading, UseRayCheck=False)
        # Mark it afloat so Check boards at this spot, even on a first ride.
        berth = graph.sequence(warp, graph.write(LAUNCHED, True), graph.write(flag, False))
        choose = graph.select(graph.read(flag), berth, choose, hold=True)
    return choose


def island_outline(patch):
    radius = patch['swim_radius_m']
    return [[radius * math.sin(i * math.tau / 16), radius * math.cos(i * math.tau / 16)] for i in range(16)]


def mooring_height(config, name, home):
    if home:
        return config['home_boat_height_m']
    return config['second_boat_height_m' if TIED.get(name) == ON_SECOND else 'boat_height_m']


def rocking_root(name, settings, common, *, home, launched):
    """Only the home mooring and the free skiff carry a Check menu."""
    import bean_ride
    import build_row
    import elevator_ai
    from light_temple_echo import Graph

    patch = settings['palm_island']
    level = settings['water_center'][1]
    outline = island_outline(patch) if home else settings['perimeter_xz']
    prefix = 'home_' if home else ''
    rest = level + (-DRAFT if launched else mooring_height(patch, name, home))
    rotation = [0., math.radians(patch[prefix + 'boat_yaw_degrees']), 0.]
    ports = {}

    def waves(node, inp, value, player, body, contact, height, stage, gate, velocity):
        heading, query, output, vector, scale, choose, below, combine, ahead, obstruction, perimeter = (
            bean_ride.navigation(node, inp, value, player))
        zero = [0.] * 3

        def add(source, offset):
            return query('MathAddVector3f', {'Vector3F': [vector('InputA', source), inp('InputB', offset)]},
                         {'Vector3F': [output('Result')]})

        def xz(source):
            return query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', source)]},
                         {'Vector3F': [output('Vector')]})

        def difference(a, b):
            return query('MathSubVector3f', {'Vector3F': [vector('InputA', a), vector('InputB', b)]},
                         {'Vector3F': [output('Result')]})

        def cross_product(a, b):
            return query('MathCrossVector', {'Vector3F': [vector('FromVector', a), vector('ToVector', b)]},
                         {'Vector3F': [output('Vector')]})

        def near(point, target, distance):
            length = query('MathCalcVectorDistance', {'Vector3F': [vector('FromVector', point), target]},
                           {'Float': [output('F32')]}, options=('IsCalcSquareDistance', 'IsCalcXZDistance'))
            return below(length, distance)

        pivot = query('ActorGetPosition', {}, {'Vector3F': [output('Position')]})
        offset = [0., SKIFF_DECK[0]['max'][1] * SKIFF_SCALE[1], 0.] if launched else (
            build_row.local_offset(zero, rotation, MIDSHIPS))
        deck = add(pivot, offset)
        reach = near(player, vector('ToVector', deck), (3.25 if launched else 3.45) + (0. if home else SEA_REACH_BONUS))
        if launched or home:
            ports['check'] = combine('Disjunction', contact, reach)
        # A nearby Check prompt is not a footfall. Require top contact
        # with this deck, including when parked. Each hull owns its flag.
        ports['deck'] = combine('Conjunction', contact, reach)

        def steer():
            forward = query('ActorGetForwardDir', {}, {'Vector3F': [output('Forward')]})

            def read(flag):
                return query('GetNonStructGameDataBool', {
                    'Int': [inp('GameDataIndex', -1)], 'String': [inp('GameDataFullName', flag)],
                    'Bool': [inp('IsDirect', False)]}, {'Bool': [output('Value')]}, options=('DispError',))

            def invert(flag):
                return query('InvertBool', {'Bool': [inp('Bool', False, flag)]}, {'Bool': [output('Bool')]})

            # Jump clears RIDING at takeoff. A brief loss of support or a
            # step up at a shoal mustn't also release the moving guard.
            # Allow for one full tick of travel at the guard corners and
            # keep the height check independent of horizontal separation.
            requested = read(RIDING)
            delta = difference(player, deck)
            axes = query('MathVector3fGetElements', {'Vector3F': [vector('Vector', delta)]},
                         {'Float': [output('f32_' + k, k == 'Y') for k in 'XYZ']})
            close = near(xz(delta), inp('ToVector', zero), 1.35)
            aboard = combine('Disjunction', ports['deck'], close)
            off_deck = combine('Disjunction', invert(below(axes, .75, 1)), below(axes, -.65, 1))
            dismount = combine('Disjunction', off_deck, invert(aboard))
            ports['stop'] = combine('Conjunction', requested, dismount)
            ports['riding'] = combine('Conjunction', requested, invert(dismount))
            ports['deck'] = combine('Disjunction', ports['deck'], ports['riding'])
            driving = ports['riding']
            # Probe at a constant draft. A moving probe can switch the
            # brakes on and off as the hull rises and falls.
            datum = add(xz(pivot), [0., rest, 0.])
            probe_deck = add(datum, offset)
            bow = ahead(probe_deck, 3.)
            point = xz(bow)
            blocked = combine('Disjunction', perimeter(point, outline), obstruction(probe_deck, 2.6, 3.6))
            ground = query('PhysicsRayCastDistanceToGroundFromPosition', {
                'Bool': [inp('IsIncludeWater', False), inp('IsNoHitGroundObject', True),
                         inp('IsOnlyGroundAndObjectAndWater', True)],
                'Float': [inp('RayLength', 1.09), inp('YOffset', 0.)], 'Vector3F': [vector('Position', bow)]},
                {'Int': [output('HitMaterial', False)], 'Bool': [output('IsLastMotionStatic', False), output('IsRayHitGround')],
                 'Float': [output('DistanceToGround', False), output('GroundHeight', False)],
                 'Vector3F': [output('GroundHitNormal', False), output('GroundHitPos', False)]}, options=('CalcOnce',))
            blocked = query('LogicalDisjunction', {'Bool': [inp('ValueA', False, blocked),
                                                           inp('ValueB', False, ground, 1)]}, {'Bool': [output('Result')]})
            # A single bow ray misses a glancing pass or an overhanging
            # ledge. Test the turning hull around the next centre as well.
            # Leave steering active when blocked so the rider can turn out.
            probe = xz(ahead(pivot, .65))
            mx, mz = patch[prefix + 'boat_xz']
            banks = [(mx, mz, 3.1)]
            if home:
                end = patch['pier']['landing_z']
                banks += [(0., 0., 16.)] + [(*p['center_xz'], 5.1) for p in patch['islets']]
                banks += [(0., z, 2.65) for z in range(14, int(end), 2)] + [(0., end, 3.8)]
                left, right = patch['pier']['side_x']
                width = patch['pier']['side_width_m']
                banks += [(left + (i+.5)*(right-left)/4, end, math.hypot(width/2, (right-left)/8))
                          for i in range(4)]
            else:
                import sea_crossings
                import dusk_island
                import sea_shelter

                banks.append((*patch['second_boat_xz'], 3.1))
                banks += [(x, z, 3.8) for x, z in dusk_island.BEACONS]
                banks += [(x, z, 2.4) for leg in sea_crossings.LONGSHOT_LEGS
                          for x, z, _ in sea_crossings.hook_landings(*leg)]
                coords = query('MathVector3fGetElements', {'Vector3F': [vector('Vector', probe)]},
                               {'Float': [output('f32_' + k, k != 'Y') for k in 'XYZ']})

                def inside(span, axis):
                    return combine('Conjunction', invert(below(coords, span[0] - HULL_CLEARANCE, axis)),
                                   below(coords, span[1] + HULL_CLEARANCE, axis))

                for bx, bz in sea_shelter.footprints(settings['shelter']):
                    blocked = combine('Disjunction', blocked, combine('Conjunction', inside(bx, 0), inside(bz, 2)))

            for x, z, radius in banks:
                bank = near(probe, inp('ToVector', [x, 0., z]), radius + HULL_CLEARANCE)
                blocked = combine('Disjunction', blocked, bank)

            # World yaw rate from the signed error between the bow and the
            # rider. At 180 degrees the cross product vanishes, so commit
            # to a turn until the bow is back in the forward hemisphere.
            flat = xz(forward)
            pair = {'Vector3F': [vector('FromVector', flat), vector('ToVector', heading)]}
            cross = cross_product(flat, heading)
            dot = query('MathDotVector', pair, {'Float': [output('F32')]})
            error = query('MathVector3fGetElements', {'Vector3F': [vector('Vector', cross)]},
                          {'Float': [output('f32_' + k, k == 'Y') for k in 'XYZ']})
            reverse = choose(below(error, -.01, 1), [0., -2.4, 0.], [0., 2.4, 0.])
            turn = choose(below(dot, 0.), reverse, scale(cross, 2.4))
            # Ignore small changes in the rider's facing on a
            # straight course. Keep both travel and yaw on the same axis.
            aligned = invert(below(dot, math.cos(math.radians(1.5))))
            direction = choose(aligned, flat, heading)
            turn = choose(aligned, zero, turn)
            # The tiller stays live while braking. Turn in place before
            # moving off so a reversal cannot sweep the hull across a bank.
            brake = combine('Disjunction', blocked, below(dot, .55))
            sailing = combine('Conjunction', driving, invert(brake))
            throttle = read(THROTTLE)
            if not home:
                import palm_island
                # The sign stays available for directions and recalls.
                access = combine('Disjunction', read(RENTED), read(palm_island.OWNED))
                ports['check'] = combine('Conjunction', access, ports['check'])
            cruise = choose(throttle, scale(direction, SPEED), scale(direction, SPEED / 2))

            def remembered(key):
                return node('UserDefined', 'QueryBlackboardGetVec3f', outputs={'Vector3F': [output('Vector')]},
                            props={'Int': [value('BlackboardType', 0)], 'String': [value('BlackboardKey', key)],
                                   'Bool': [value('OutputOnlyOnEnter', False)]})

            # Roll about the keel at speed. Keep the centre height fixed
            # through coast-down.
            previous = remembered(COURSE_KEY)
            speed = query('MathGetVectorLengthXZ', {'Vector3F': [vector('Vector', previous)]},
                          {'Float': [output('F32')]})
            fast = combine('Conjunction', sailing, combine('Disjunction', throttle,
                                                           invert(below(speed, SPEED / 2 + .1))))
            # Use the roll's fast state so a blocked skiff can still be stopped.
            ports['check'] = combine('Conjunction', ports['check'], invert(fast))
            wave = remembered(SWELL_KEY)
            # The deck follows the swell with a lag. At cruise, wait for
            # actual downward travel in the upper half of the wave. At
            # speed the deck stays level in Y, so use both roll extremes.
            def axes_of(source):
                return query('MathVector3fGetElements', {'Vector3F': [vector('Vector', source)]},
                             {'Float': [output('f32_' + k, k == 'Y') for k in 'XYZ']})

            swell = axes_of(wave)
            falling = combine('Conjunction', below(axes_of(previous), -.05, 1),
                              invert(below(swell, -.25 * SWELL, 1)))
            bank = combine('Disjunction', below(swell, -.95 * SWELL, 1),
                           invert(below(swell, .95 * SWELL, 1)))
            pulse = combine('Disjunction', combine('Conjunction', throttle, bank),
                            combine('Conjunction', invert(throttle), falling))
            ports['powered'] = combine('Conjunction', sailing, pulse)
            matrix = 'const sead::Matrix33f'
            rotation = query('ActorGetMat33F', {}, {'Pointer': [dict(output('Mat33F'), Classname=matrix)]})
            up = query('MathRotateMat33FAndVector3f',
                       {'Pointer': [inp('Mat33F', None, rotation, 0, matrix)],
                        'Vector3F': [inp('Vector', [0., 1., 0.])]}, {'Vector3F': [output('Vector')]})
            lean = scale(cross_product(flat, wave), math.tan(ROLL) / SWELL)
            target_up = add(choose(fast, lean, zero), [0., 1., 0.])
            # Correct against actual hull orientation so turns, jumps and
            # stopping mid-wave can't leave the deck permanently tilted.
            roll = scale(xz(cross_product(up, target_up)), 2.8)
            angular = query('MathAddVector3f', {'Vector3F': [vector('InputA', turn), vector('InputB', roll)]},
                            {'Vector3F': [output('Result')]})
            lift = scale(difference(wave, difference(pivot, datum)), 2.8)
            target = query('MathAddVector3f', {'Vector3F': [vector('InputA', cruise), vector('InputB', lift)]},
                           {'Vector3F': [output('Result')]})

            def ease(current, desired):
                return node('UserDefined', 'QueryMathApproachVector3', queries=[current, desired],
                            inputs={'Vector3F': [vector('Current', current), vector('Target', desired)]},
                            outputs={'Vector3F': [output('Result')]},
                            props={'Bool': [value('IsNormalized', False), value('OutputOnlyOnEnter', False)],
                                   'Float': [value('Ratio', .22)]})

            def remember(key, source):
                return node('UserDefined', 'ExecuteBlackboardSetVec3fToBlackBoard', queries=[source],
                            inputs={'Vector3F': [vector('Vector', source)]},
                            props={'Int': [value('BlackboardType', 0)], 'String': [value('BlackboardKey', key)],
                                   'Bool': [value('ExecuteOnce', False), value('IsIgnoreNotExistsError', False)]})

            motion = ease(previous, target)
            spin = ease(remembered(TURN_KEY), angular)
            # Stop and jump cancel horizontal motion and yaw immediately.
            horizontal = xz(motion)
            travel = choose(sailing, choose(fast, horizontal, motion), difference(motion, horizontal))
            rotation_rate = choose(driving, spin, xz(spin))
            ports['history'] = (remember(COURSE_KEY, travel), remember(TURN_KEY, rotation_rate))
            return node('UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps', queries=[rotation_rate, travel],
                        inputs={'Vector3F': [vector('AngularVelocity', rotation_rate), vector('LinearVelocity', travel)]})

        if launched:
            ports['drive'] = steer()
            # A private clock only supplies local Y offsets. No change of
            # phase restarts the helm or depends on the rider's contacts.
            steps = []
            for i in range(SWELL_STEPS):
                y = SWELL * math.sin(math.tau * i / SWELL_STEPS)
                write = node('UserDefined', 'ExecuteBlackboardSetVec3fToBlackBoard',
                             inputs={'Vector3F': [inp('Vector', [0., y, 0.])]},
                             props={'Int': [value('BlackboardType', 0)], 'String': [value('BlackboardKey', SWELL_KEY)],
                                    'Bool': [value('ExecuteOnce', True), value('IsIgnoreNotExistsError', False)]})
                wait = node('UserDefined', 'ExecuteGenericCounter',
                            props={'Int': [value('ResultBeforeFinish', 0), value('ResultOnFinish', 2)],
                                   'Float': [value('BaseFrameTime', SWELL_FRAMES / SWELL_STEPS), value('RandomTimeMax', 0.)]},
                            outputs={'Float': [output(k, False) for k in
                                               ('ElapsedFrameTime', 'PercentComplete', 'RemainingFrameTime')]})
                steps.append(stage(write, wait))
            return steps
        steps = []
        # Sample one sine wave in equal time intervals, using absolute
        # heights at the ends. There is no upward drift after a long ride.
        slices = 12
        amplitude, period = MOORED_SWELL, MOORED_PERIOD
        for i in range(slices):
            lo = -amplitude * math.cos(math.tau * i / slices)
            hi = -amplitude * math.cos(math.tau * (i + 1) / slices)
            y = rest + hi
            limits = [inp('F32', y), inp('F32Base', 0., height, 1)] if hi > lo else [
                inp('F32', 0., height, 1), inp('F32Base', y)]
            reached = node('UserDefined', 'QueryMathLessOrEqualF32', inputs={'Float': limits},
                           outputs={'Bool': [output('Bool')]}, queries=[height],
                           props={'Bool': [value('OutputOnlyOnEnter', False)]})
            v = (hi - lo) * slices / period
            args = [inp('AngularVelocity', [0., 0., .24 * v]), inp('LinearVelocity', [0., v, 0.])]
            move = node('UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps', inputs={'Vector3F': args})
            steps.append(stage(move, gate(reached)))
        return steps

    data = elevator_ai.graph(steering=waves)
    data['Filename'] = (skiff_name(name) if launched else name) + '.root'
    graph = Graph(data, common)
    root = graph.nodes[0]
    cycle = graph.add('Element_Sequential', props=root['Properties'])
    cycle['Plugs'] = root['Plugs']
    graph.nodes[0] = talk.node(name, 0, 'Element_Simultaneous', children=(cycle['Node Index'],),
                               props={'Int': [talk.prop('EndPolicy', 0), talk.prop('ResultPolicy', 0)]})
    children = graph.nodes[0]['Plugs']['Child']
    if launched or home:
        talk.add_interaction(data, skiff_name(name) if launched else name, action=talk.CHECK_ACTION)
        check = graph.nodes[ports['check']]
        enable = graph.native('DoorChainLock.root', 'OneShotAttentionSenderChangeClientValid',
                              DoActionType=talk.CHECK_ACTION, Bool=check)
        children.insert(0, {'Name': '', 'Node Index': enable['Node Index']})
        request, = (n for n in graph.nodes if n['Name'] == talk.REQUEST_ACTION)
        selector, = (n for n in graph.nodes if n['Node Type'] == 'Element_BoolSelector')
        yes, = (p for p in selector['Plugs']['Child'] if p['Name'] == 'True')
        yes['Node Index'] = graph.select(check, request, graph.dummy())['Node Index']
    contact = publish_live(graph, ON_SKIFF if launched else TIED.get(name, ON_MOORING), graph.nodes[ports['deck']])
    children.append({'Name': '', 'Node Index': contact['Node Index']})
    if launched:
        # A visible model alone cannot carry the rider or answer Check.
        # Hold the lift's LOD lock for the whole voyage, even when parked.
        hold = graph.native('ElevatorLiftMove.module', 'ExecuteLODHoldDisableCounter')
        active = graph.native('NpcMusician.utility.root', 'ExecuteLODForbidModelOnlyLODForAI')
        children.extend({'Name': '', 'Node Index': n['Node Index']} for n in (hold, active))
        if not home:
            berth = berth_on_entry(graph, patch, level)
            children.insert(0, {'Name': '', 'Node Index': berth['Node Index']})
        data['Blackboard']['Vec3f'] = [dict(Name=key, Notes='', **{
            'Blackboard Index': i, 'Inherit Mode': 'DontInherit', 'Default Value': (0., 0., 0.)})
            for i, key in enumerate((SWELL_KEY, COURSE_KEY, TURN_KEY))]
        children.extend({'Name': '', 'Node Index': idx} for idx in (ports['drive'], *ports['history']))
        spray = publish_live(graph, POWERED, graph.nodes[ports['powered']])
        children.append({'Name': '', 'Node Index': spray['Node Index']})
        # Like the Shadow Temple ferry, only add the tracking air wall
        # while sailing. Stopping leaves the moving wooden deck intact.
        donor = 'DgnObj_MovableBox.root'
        guard = graph.native(donor, 'QueryPhysicsGetRigidBodyByControllerAndBodyName',
                             ControllerName='Body', RigidBodyName=GUARD)
        enable = graph.native(donor, 'OneShotPhysicsRigidBodyRequestAddToWorldByInput', RigidBody=guard)
        disable = graph.native(donor, 'OneShotPhysicsRigidBodyRequestRemoveFromWorldByInput', RigidBody=guard)
        children.append({'Name': '', 'Node Index': graph.select(graph.nodes[ports['riding']], enable, disable)['Node Index']})
        clear = graph.select(graph.nodes[ports['stop']], graph.write(RIDING, False), graph.dummy())
        children.append({'Name': '', 'Node Index': clear['Node Index']})
    return data


def add_guard(name, controller, body, unit, files, raw, resource, api, *,
              half_x=GUARD_X, half_z=GUARD_Z, top=DECK_Y, height=GUARD_HEIGHT / SKIFF_SCALE[1]):
    """Open-topped sides in local space, tracked by a single secondary body."""
    import ferry_witches

    physical, = unit['RigidBodyControllerUnitAry']
    unit['RigidBodyControllerUnitAry'].append(dict(
        physical, Name=GUARD, ShapeName=GUARD, ContactCollectionName='',
        IsAddToWorldOnReset=False, IsTrackingActor=True, IsSkipTrackingWhenNoHit=False))
    guard = dict(body, ShapeName=GUARD, SubLayerEntity='AirWall', EnableLayerHitMask='HitOnlyPlayer')
    donor = api.zstool.Sarc(raw(f'Pack/Actor/{ferry_witches.WALL_DONOR}.pack.zs'))
    shape = api.byml.loads(donor.read(ferry_witches.WALL_SHAPE))
    panel, = shape['Box']
    w, d, rim = half_x, half_z, .075
    h = height / 2
    y = top + h
    f3 = api.fmt.f3
    shape['Box'] = [dict(panel, OffsetTranslation=f3(at), HalfExtents=f3(half),
                         MaterialPresets=panel['MaterialPresets'] + ['Unridable'])
                    for sign in (-1, 1) for at, half in (
                        ([sign*w, y, 0.], [rim, h, d+rim]), ([0., y, sign*d], [w-rim, h, rim]))]
    # Subtract the open centre from a box for the frame's inertia.
    outer, inner = (w+rim)*(d+rim), (w-rim)*(d-rim)
    def moment(half):
        return (outer * (half+rim)**2 - inner * (half-rim)**2) / (3 * (outer-inner))

    xx, yy, zz = moment(w), h*h/3, moment(d)
    shape['AutoCalc'].update(Min=f3([-w-rim, top, -d-rim]), Max=f3([w+rim, y+h, d+rim]),
                             Center=f3([0., y, 0.]), Volume=8 * h * (outer-inner),
                             Tensor=f3([yy+zz, xx+zz, xx+yy]))
    for kind, data in (('RigidBodyEntity', guard), ('Shape', shape)):
        path = f'Phive/{kind}Param/{name}_{GUARD}.phive__{kind}Param.bgyml'
        controller[kind + 'NamePathAry'].append(dict(Name=GUARD, FilePath=api.fmt.work(path)))
        files[path] = api.byml.dumps(data)
        resource.need(path, len(files[path]) + 8192)


def moor(name, config, level, dynamic, ids, maps, tables, resource, raw, scene_path, api, *, home):
    import bean_ride
    import fairy_waystone
    import skiff_model
    from lake_details import make_runtime_actor, place
    from pedestal_quest import presence

    path = scene_path('HyruleField_Adult', 'Dynamic')
    native = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(path))['Actors']}

    def vessel(actor_name, source, key, slabs, pos, degrees, scale, *, rig=None):
        launched = rig is not None
        if native[key] != source:
            raise ValueError(f'Missing boat donor {source}')
        output, _, _ = make_runtime_actor(actor_name, source, None, tables, resource, raw, api,
                                          dict(calc=ROAM_M, display=860., load=900.), slab_bounds=slabs)
        if launched and not home:
            # Use the stock paddle ship's creation tier without changing
            # when the helm and player physics run relative to each other.
            game = next(row for row in tables[api.fmt.GAMEACTORINFO] if row['__RowId'] == actor_name)
            game['CreatePriority'] = 'High'
        archive, = output
        pack = api.zstool.Sarc(output[archive])
        files = {k: pack.read(k) for k in pack.names()}
        keys = api.paths(actor_name)
        actor = api.byml.loads(files[keys['actor']])
        if launched or home:
            talk.bind_actor(actor_name, files, actor, resource, raw, api, check=True)
            client = f'Attention/ClientParam/{actor_name}_Check.game__attention__ClientParam.bgyml'
            params = api.byml.loads(files[client])
            if launched:
                from carpenter_flags import name_hash
                # The tablet's sight line ends inside the hull when swimming.
                # Keep both attention fans and the live distance check.
                params['CheckList'] = [p for p in params['CheckList'] if p['CheckType'] != name_hash('Line')]
            for probe in params['CheckList']:
                fan = probe['CheckTypeAreaFan']
                if fan['AttentionFanRadius']:
                    radius = (3.5 if launched else 6.5) + (0. if home else SEA_REACH_BONUS)
                    fan.update(AttentionFanRadius=radius, AttentionFanAngle=180.)
            files[client] = api.byml.dumps(params)
            resource.need(client, len(files[client]) + 8192)
        controller, body, unit = (api.byml.loads(files[keys[k]]) for k in ('controller', 'body', 'body_controller'))
        controller['AliasEntityList'] = [dict(AliasEntity='Main', ControllerName='Body',
                                              IsCharacterController=False, RigidBodyName='Physical')]
        bean_ride.rider_contact(controller, body, unit)
        if launched:
            import sea_guay
            skiff_model.bind(actor_name, DECK_Y, maps, tables, files, resource, raw, api, rig=rig)
            lod = sea_guay.keep_active(actor_name, files, actor['Components'], raw, api)
            # A skiff can sail hundreds of metres away from its placement.
            policy = api.byml.loads(files[lod])
            policy.update(EnableRescueDistanceLimit=False, UseActiveAsMoving=True)
            files[lod] = api.byml.dumps(policy)
            resource.need(lod, len(files[lod]) + 8192)
            add_guard(actor_name, controller, body, unit, files, raw, resource, api)
        # All sail variants use the exact same navigation and Check event.
        # Reboard targets the event starter, so it follows the actual hull.
        root = skiff_name(name) if launched else actor_name
        fairy_waystone.bind_root(root, files, actor['Components'], resource, api)
        for k, data in ((keys['actor'], actor), (keys['body'], body),
                        (keys['controller'], controller), (keys['body_controller'], unit)):
            files[k] = api.byml.dumps(data)
            resource.need(k, len(files[k]) + 8192)
        maps[archive] = api.zsmod.sarc_pack(files, like=output[archive])
        resource.need(archive, len(maps[archive]) + 65536)
        item = place(dynamic, actor_name, actor_name, pos, [0., math.radians(degrees), 0.], scale, *ids, api)
        placed = dynamic['Actors'][-1]
        placed.pop('Bakeable')
        placed['Name'] = actor_name
        if launched:
            placed['Presence'] = presence(OUT[rig])
            if not home:
                # The sea skiff can cross the entire map from its mooring.
                placed['MoveRadius'] = ROAM_M
        return dict(item, actor=actor_name, source_actor=source, source_scene=path, source_hash=key,
                    collision_shape=slabs, swell_m=SWELL if launched else MOORED_SWELL)

    prefix = 'home_' if home else ''
    degrees = config[prefix + 'boat_yaw_degrees']

    def tied(actor, center):
        x, z = center
        y = level + mooring_height(config, actor, home)
        pivot = api.local_offset([x, y, z], [0., math.radians(degrees), 0.], [2.49, 0., -1.11])
        hull = vessel(actor, HULL, PLACEMENT, DECK, pivot, degrees, [1., .60, 1.])
        return dict(hull, center_xz=center)

    if home:
        dock = tied(name, config['home_boat_xz'])
    else:
        first, second = TIED
        dock = tied(first, config['boat_xz'])
        dock['second'] = tied(second, config['second_boat_xz'])
    start, yaw = launch_site(config, level, home)
    fleet = {}
    for rig in OUT:
        ride = vessel(skiff_name(name, rig), SKIFF, SKIFF_HASH, SKIFF_DECK, start, yaw, SKIFF_SCALE, rig=rig)
        fleet[rig] = dict(ride, model=skiff_model.path_for(skiff_model.MODELS[rig]))
    return dict(dock, rigs=fleet,
                skiff=dict(fleet[DEFAULT], speed_mps=SPEED, idle_speed_mps=SPEED / 2,
                           guard_height_m=GUARD_HEIGHT,
                           guard_half_span_m=[GUARD_X * SKIFF_SCALE[0], GUARD_Z * SKIFF_SCALE[2]]))
