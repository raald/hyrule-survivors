"""Mirage Sea vertical swimming controls, scoped to the player's Swim command."""
import character_talk as talk
from light_temple_echo import Graph


ROOT = 'AI/Player.action.root.ainb'
STOCK = 'AI/Player.action.swim.module.ainb'
MODULE = 'Player.action.miragesea.module'
ACTION = 'AI/' + MODULE + '.ainb'
ANCHOR = 'MirageHeldPosition'
DIVE_KEY = 4
ASCENT_KEYS = (2, 6)
HOLDING = 'MirageDepthControl'
RISING = 'MirageAscending'
DOWN_MPS = 2.1
UP_MPS = 1.8
BOOTS = 2


DIVE_SCHEDULER = 'AI/Player.scheduler.waterdive.module.ainb'


# Set from the incoming Banc before player actors initialize, including reloads.
IN_SEA = 'MirageSea_FreeSwim'


def when_swimming(graph, sea, stock):
    equipped = graph.native('Player.event.root', 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=BOOTS)
    heavy = graph.native('Player.event.root', 'QueryCheckActorFileName', Actor=equipped, ActorFileName='Armor_Adult_HeavyBoot')
    event = graph.native('Area.root', 'QueryIsPlayingMainEvent')
    bypass = graph.native('Amos.brain.landbattle.module', 'QueryLogicalDisjunction', ValueA=event, ValueB=heavy)
    return graph.select(bypass, stock, sea)


def dispatch(raw, common):
    """Route the main Swim command, retaining the stock module for all other maps."""
    from ainb import AINB

    data = AINB.from_binary(raw).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    graph = Graph(data, common)
    command, = (c for c in data['Commands'] if c['Name'] == 'Swim')
    stock = graph.nodes[command['Root Node Index']]
    if 'AI/' + stock['Name'] + '.ainb' != STOCK or 'Is Module' not in stock['Flags']:
        raise ValueError('Unexpected main Swim command')
    stock['Flags'].remove('Is Root Node')
    sea = graph.add('UserDefined', MODULE)
    sea['Flags'] = ['Is Module']
    data['Modules'].append({'Path': MODULE + '.ainb', 'Category': 'AI', 'Instance Count': 1})
    entry = graph.select(graph.read(IN_SEA), when_swimming(graph, sea, stock), stock)
    entry['Flags'].append('Is Root Node')
    command['Root Node Index'] = entry['Node Index']
    return graph.binary()


def dive_scheduler(raw, common):
    # A plunge has its own action verb. Hand control to Swim as soon
    # as the character is in the water, but leave the airborne arc,
    # landing and fall decisions alone.
    from ainb import AINB

    data = AINB.from_binary(raw).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    graph = Graph(data, common)
    root = graph.nodes[data['Commands'][0]['Root Node Index']]
    if root['Name'] != 'SelectorPlayerSchedulerWaterDive':
        raise ValueError('Unexpected WaterDive scheduler')
    plugs = {pin['Name']: pin for pin in root['Plugs']['Child']}
    plunge, swim = (graph.nodes[plugs[k]['Node Index']] for k in ('WaterDive', 'Swim'))
    wet = graph.native('_LocalModule_13b3ce5e77eb.module', 'QueryPhysicsCctIsModelUnderWaterSurface')
    handoff = when_swimming(graph, graph.select(wet, swim, plunge), plunge)
    plugs['WaterDive']['Node Index'] = graph.select(graph.read(IN_SEA), handoff, plunge)['Node Index']
    return graph.binary()


def build(raw, common, player, water_y, adult_height, child_height):
    from ainb import AINB

    data = AINB.from_binary(raw).as_dict()
    graph = Graph(data, common)
    command, = data['Commands']
    stock = graph.nodes[command['Root Node Index']]
    if stock['Name'] != 'SelectorPlayerSwimSelector' or data['Blackboard']:
        raise ValueError('Unexpected Swim command or local variables')
    data['Filename'] = MODULE
    stock['Flags'].remove('Is Root Node')
    states = {p['Name']: graph.nodes[p['Node Index']] for p in stock['Plugs']['Child']}

    def both(a, b):
        return graph.native('Amos.brain.landbattle.module', 'QueryLogicalConjunction', ValueA=a, ValueB=b)

    def either(a, b):
        return graph.native('Amos.brain.landbattle.module', 'QueryLogicalDisjunction', ValueA=a, ValueB=b)

    def invert(a):
        return graph.native('Bokoblin.action.interruptfrozen.module', 'QueryInvertBool', Bool=a)

    def choose(test, yes, no):
        return graph.native('ElevatorLiftMove.module', 'QuerySelectF32ByBool', Bool=test, A=yes, B=no)

    # These are action-local variables, never saved flags. Clear them on
    # every exit, including damage, boots, surfacing and scene changes.
    data['Blackboard']['Bool'] = [
        {'Name': key, 'Blackboard Index': i, 'Notes': '', 'Inherit Mode': 'DontInherit', 'Default Value': False}
        for i, key in enumerate((HOLDING, RISING))]

    data['Blackboard']['Vec3f'] = [
        {'Name': ANCHOR, 'Blackboard Index': 0, 'Notes': '', 'Inherit Mode': 'DontInherit',
         'Default Value': (0., 0., 0.)}]

    def local(key, **props):
        return {'Int': [talk.prop('BlackboardType', 0)], 'String': [talk.prop('BlackboardKey', key)],
                'Bool': [talk.prop(k, v) for k, v in props.items()]}

    def read(key):
        return graph.add('UserDefined', 'QueryBlackboardGetBool', props=local(key, OutputOnlyOnEnter=False),
                         outputs={'Bool': [{'Name': 'Bool', 'Is Output': True}]})

    def write(key, value, *, once=True):
        return graph.add('UserDefined', 'ExecuteBlackboardSetBool', inputs={'Bool': [talk.input_value('Bool', value)]},
                         props=local(key, ExecuteOnce=once, IsIgnoreNotExistsError=False))

    def flotation(enabled, *, repeat=False):
        # The player's surface velocity and the physics controller's
        # flotation are separate. Disable both after horizontal steering.
        cct = graph.native('Enemy_DungeonBoss_Morpha.action.turn_around.module', 'OnShotPhysicsCctEnableFloatWater',
                           Bool=enabled)
        surface = graph.native('Player.event.root', 'OneShotEventPlayerSetEnableSurfaceVelocity', Bool=enabled)
        for node in (cct, surface):
            for option in node['Properties']['Bool']:
                if option['Name'] == 'KeepCalculateFloat':
                    option['Default Value'] = True  # continue sensing water during a dive
                if option['Name'] == 'ExecuteEveryFrame':
                    option['Default Value'] = repeat
        return cct, surface

    # Virtual controls, not physical button IDs. Keep item buttons out of
    # the ascent mask. A wins over a simultaneous tap and cancels ascent.
    down = graph.native('Player.action.grabpushpull.module', 'QueryPlayerIsVirtualKeyHold',
                        archive=player, VirtualKey=DIVE_KEY)
    ascend = either(*(graph.native('Player.sub.action.hookshot.module', 'QueryPlayerIsVirtualKeyTrig',
                                   archive=player, VirtualKey=key) for key in ASCENT_KEYS))
    going_up = both(invert(down), either(ascend, read(RISING)))

    # Capture feet Y once on entering neutral, including after removing
    # heavy boots. Counter residual controller buoyancy without locking XZ
    # or teleporting through the bottom. Bound correction on moving floors.
    donor = 'AISchedule.action.ReflectFlyMove.module'
    position = graph.native(donor, 'QueryActorGetPosition')
    capture = graph.native('AISchedule.decideRoamTarget.module', 'ExecuteBlackboardSetVec3fToBlackBoard',
                           Vector=position)
    anchor = graph.native('_LocalModule_8c2f0ee2e805.module', 'QueryBlackboardGetVec3f')
    for node in (capture, anchor):
        node['Properties']['String'][0]['Default Value'] = ANCHOR
    error = graph.native('AISchedule.decideRoamTarget.module', 'QueryMathSubVector3f',
                         InputA=anchor, InputB=position)
    correction = (graph.xyz(graph.native(donor, 'QueryMathMulF32AndVector3f', F32=10., Vector=error)), 1)
    hold_speed = choose(graph.less_equal(correction, -DOWN_MPS), -DOWN_MPS,
                        choose(graph.less_equal(UP_MPS, correction), UP_MPS, correction))
    vertical = choose(down, -DOWN_MPS, choose(going_up, UP_MPS, hold_speed))
    neutral = graph.select(either(down, going_up), graph.dummy(), graph.sequence(capture, graph.dummy()))
    # While below the surface the stock Dive executor owns both the scale
    # limit and the return. Run native swimming for steering instead, then
    # replace only Y on the character controller, retaining X/Z and collision.
    stick = graph.native('Player.action.grabpushpull.module', 'QueryPlayerCheckLeftStickLength',
                         archive=player, Threshold=.15)

    def pose(command):
        action = graph.native('Kokko.action.root', 'OneShotASPlay')
        entry, = [pin for pin in action['Properties']['String'] if pin['Name'] == 'ASCommand']
        entry['Default Value'] = command
        return action

    # ExecutePlayerSwimWait is a surface action. At depth play just the
    # animation on a neutral stick so it cannot drive the player upward.
    animation = graph.select(down, pose('SwimDive'), graph.select(going_up, pose('SwimRise'), pose('SwimWait')))
    idle_common = graph.nodes[states['Wait']['Plugs']['Child'][0]['Node Index']]
    if idle_common['Name'] != 'Player.action.common.module':
        raise ValueError('Expected the common player status reset in SwimWait')
    steering = graph.select(stick, states['Move'], graph.parallel(idle_common, animation))
    velocity = graph.native('_LocalModule_c8d863272a00.module', 'QueryPhysicsCctGetLinearVelocity')
    axes = graph.xyz(velocity)
    target = graph.native('Player.action.rangedattack.module', 'QueryMathMakeVector3fFromXYZ', archive=player,
                          X=choose(stick, (axes, 0), 0.), Y=vertical, Z=choose(stick, (axes, 2), 0.))
    move = graph.native('Player.action.grabpushpull.module', 'ExecutePhysicsCctSetLinearVelocityMps',
                        archive=player, LinearVelocity=target)
    gravity = graph.native('Leever.action.Appear.module', 'ExecutePhysicsSetCharacterGravityScale', F32=0.)
    latch = graph.select(going_up, write(RISING, True, once=False), write(RISING, False, once=False))
    # The CCT's accumulated vertical displacement is independent of its
    # linear velocity. Clear it before supplying the manual velocity.
    cancel = graph.native('NpcCommon.event.root', 'ExecutePhysicsCctReduceVerticalGravityPositionVelocity',
                          Ratio=0., Gravity=(0., -1., 0.))
    update = graph.parallel(steering, *flotation(False, repeat=True), gravity, cancel, neutral, move, latch)
    # Releasing A just below the surface must hold there too. Hand back
    # to surface locomotion only when rising into the normal swim band.
    child = graph.native('Kokko.action.getangry.module', 'QueryIsPlayerChild')
    boundary = choose(child, water_y - child_height, water_y - adult_height)
    submerged = graph.less_equal((graph.xyz(position), 1), boundary)
    manual = either(down, either(submerged, both(read(HOLDING), invert(going_up))))

    # Underwater bypass both the scale-aware selector and the native
    # Dive executor. Keep ordinary ledge, damage and step-on at the surface.
    phases = graph.add('Element_SplitTiming', props={'Int': [talk.prop('ChildStateSyncPolicy', 0)]})
    phases['Plugs']['Child'] = [
        {'Name': name, 'Node Index': child['Node Index']} for name, child in (
            ('Enter', graph.parallel(*flotation(False), write(HOLDING, True))),
            ('Update', update),
            ('Leave', graph.parallel(*flotation(True), write(HOLDING, False), write(RISING, False))))]
    for plug in stock['Plugs']['Child']:
        if plug['Name'] in ('Dive', 'Sink'):
            plug['Node Index'] = phases['Node Index']
    root = graph.select(manual, phases, stock)
    root['Flags'].append('Is Root Node')
    command['Root Node Index'] = root['Node Index']
    return graph.binary()
