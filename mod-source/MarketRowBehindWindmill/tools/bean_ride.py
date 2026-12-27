"""Rideable adult beans and Mirage Sea’s runtime palm trunks."""
import copy
import json
import math
from pathlib import Path

import elevator_ai

LEAF = 'Obj_Plant_MagicBeanLeaf_A_02'
LEAF_HASH = 2294720604866970638
RIDE = 'HountedWasteland_Flooded_BeanRide'
TRUNK = 'HountedWasteland_Flooded_Palm'
# ExecutePlayerMove handles normal running internally. Use the player's
# 5.5 m/s unboosted glide cap as a tunable estimate for a full-stick run.
RUN_MPS = 5.5
LIFT_M = 3.
LIFT_MPS = 1.8
BACK_MPS = 5.
BACK_FRAMES = 36.
LAND_DROP = .10
WATER_CLEARANCE = -.70
SLOTS = dict(ceiling=40404., parked=20202.)


def navigation(node, inp, value, player):
    """Common facing, collision probes and map limits for rider-driven platforms."""
    zero = [0., 0., 0.]

    def query(name, inputs, outputs, *, options=(), snapshot=False):
        sources = dict.fromkeys(p['Node Index'] for ports in inputs.values() for p in ports if p['Node Index'] >= 0)
        return node('UserDefined', 'Query' + name, inputs=inputs, outputs=outputs, queries=sources,
                    props={'Bool': [value(key, False) for key in options] + [value('OutputOnlyOnEnter', snapshot)]})

    def output(name, used=True):
        return {'Name': name, 'Is Output': used}

    def vector(name, source):
        return inp(name, zero, source)

    def scale(direction, metres, *, snapshot=False):
        return query('MathMulF32AndVector3f', {'Float': [inp('F32', metres)],
                                              'Vector3F': [vector('Vector', direction)]},
                     {'Vector3F': [output('Vector')]}, snapshot=snapshot)

    # The player's local +Z basis is facing, independent of camera or stick.
    forward = query('MathMatrix33fGetBase', {
        'Int': [inp('Axis', 2)], 'Pointer': [inp('Matrix33f', None, player, 0, 'const sead::Matrix33f')]},
        {'Vector3F': [output('Vector3f')]}, options=('IsNormalize',))
    flat = query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', forward)]},
                 {'Vector3F': [output('Vector')]})
    heading = query('MathNormalizeVector', {'Vector3F': [vector('Vector3f', flat)]},
                    {'Float': [output('Magnitude', False)], 'Vector3F': [output('Vector3f')]})

    def choose(condition, yes, no):
        def arg(key, v):
            return inp(key, v) if isinstance(v, list) else vector(key, v)
        return query('SelectVector3fByBool', {'Bool': [inp('Bool', False, condition)],
                                             'Vector3F': [arg('A', yes), arg('B', no)]},
                     {'Vector3F': [output('Vector')]})

    def below(source, limit, axis=0):
        return query('MathLessF32', {'Float': [inp('F32', 0., source, axis), inp('F32Base', limit)]},
                     {'Bool': [output('Bool')]})

    def combine(op, left, right):
        return query('Logical' + op, {'Bool': [inp('ValueA', False, left), inp('ValueB', False, right)]},
                     {'Bool': [output('Result')]})

    def ahead(origin, distance, direction=heading):
        return query('MathAddVector3f', {'Vector3F': [vector('InputA', origin),
                                                     vector('InputB', scale(direction, distance))]},
                     {'Vector3F': [output('Result')]})

    def obstruction(origin, start, end, *, direction=heading):
        return query('PhysicsRayCastEntity', {
            'Int': [inp('LayerHitMask', 0), inp('SelfLayer', 4), inp('SelfSubLayer', 44), inp('SubLayerHitMask', 0)],
            'Bool': [inp('IsSetEnableHitOverlap', False), inp('IsSetSelfLayer', False)],
            'Vector3F': [vector('EndPos', ahead(origin, end, direction)), vector('StartPos', ahead(origin, start, direction))]},
            {'Int': [output('HitMaterial', False)], 'Bool': [output('IsHit')], 'Float': [output('Distance', False)],
             'Vector3F': [output('Normal', False), output('Position', False)]}, options=('DebugDraw',))

    def perimeter(point, outline):
        def within(target, radius):
            dist = query('MathCalcVectorDistance', {'Vector3F': [vector('FromVector', point), target]},
                         {'Float': [output('F32')]}, options=('IsCalcSquareDistance', 'IsCalcXZDistance'))
            return below(dist, radius)

        def wall(a, b):
            x, z = a
            u, v = b
            foot = query('CalcClosestPointToLine', {
                'Vector3F': [inp('LineA', [x, 0., z]), inp('LineB', [u, 0., v]), vector('Point', point)]},
                {'Vector3F': [output('Vector')]})
            # Cap each line at its own ends, including the concave bays.
            mid = inp('ToVector', [(x + u) / 2, 0., (z + v) / 2])
            return combine('Conjunction', within(mid, math.dist(a, b) / 2 + 1.45), within(vector('ToVector', foot), 1.45))

        def any_wall(edges):
            if len(edges) == 1:
                return edges[0]
            half = len(edges) // 2
            return combine('Disjunction', any_wall(edges[:half]), any_wall(edges[half:]))

        return any_wall([wall(a, b) for a, b in zip(outline, outline[1:] + outline[:1])])

    return heading, query, output, vector, scale, choose, below, combine, ahead, obstruction, perimeter


def steering(node, inp, value, player, body, contact, height, stage, gate, velocity):
    zero = [0., 0., 0.]
    heading, query, output, vector, scale, choose, below, combine, ahead, obstruction, perimeter = navigation(
        node, inp, value, player)
    # Probe just above deck height, starting beyond the rider. At an
    # obstruction keep sampling facing so turning away releases the brake.
    origin = query('MathAddVector3f', {'Vector3F': [vector('InputA', player), inp('InputB', [0., .35, 0.])]},
                   {'Vector3F': [output('Result')]})

    hit = obstruction(origin, .55, 2.35)
    # Contact alone can start the lift, even on the sloping tips.
    # Use the same short-range fallback as the windmill boarding pad.
    center = query('ActorGetPosition', {}, {'Vector3F': [output('Position')]})
    distance = query('MathCalcVectorDistance',
                     {'Vector3F': [vector('FromVector', player), vector('ToVector', center)]},
                     {'Float': [output('F32')]}, options=('IsCalcSquareDistance', 'IsCalcXZDistance'))
    nearby = below(distance, 1.45)
    aboard = combine('Disjunction', contact, nearby)
    empty = query('InvertBool', {'Bool': [inp('Bool', False, aboard)]}, {'Bool': [output('Bool')]})

    # The perimeter is HitOnlyPlayer. A physics ray from a platform
    # can miss it entirely. Probe the same closed XZ polyline as the
    # collision builder, ahead of the rider at any altitude.
    point = query('MathMakeXZVector3f', {'Vector3F': [vector('Vector', ahead(origin, 1.7))]},
                  {'Vector3F': [output('Vector')]})

    settings = Path(__file__).resolve().parents[2] / 'LakeHyliaHousing/housing.json'
    outline = json.loads(settings.read_text())['flooded_wasteland']['perimeter_xz']
    boundary = perimeter(point, outline)

    # The short ray starts above the hull and excludes GroundObject
    # (the leaf itself). Shorten the probe to settle closer to sand.
    # Ignore the water hit so the deck can sink to the swim-on depth.
    ground = query('PhysicsRayCastDistanceToGroundFromPosition', {
        'Bool': [inp('IsIncludeWater', False), inp('IsNoHitGroundObject', True),
                 inp('IsOnlyGroundAndObjectAndWater', True)],
        'Float': [inp('RayLength', .86 - LAND_DROP), inp('YOffset', 1.)], 'Vector3F': [vector('Position', center)]},
        {'Int': [output('HitMaterial', False)], 'Bool': [output('IsLastMotionStatic', False), output('IsRayHitGround')],
         'Float': [output('DistanceToGround', False), output('GroundHeight', False)],
         'Vector3F': [output('GroundHitNormal', False), output('GroundHitPos', False)]}, options=('CalcOnce',))
    water = below(height, SLOTS['parked'], 1)
    landed = query('LogicalDisjunction', {'Bool': [inp('ValueA', False, water), inp('ValueB', False, ground, 1)]},
                   {'Bool': [output('Result')]})
    park = combine('Disjunction', aboard, landed)
    low = below(height, SLOTS['ceiling'], 1)
    high = query('InvertBool', {'Bool': [inp('Bool', False, low)]}, {'Bool': [output('Bool')]})

    def drive(motion):
        return node('UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps', queries=[motion],
                    inputs={'Vector3F': [inp('AngularVelocity', zero), vector('LinearVelocity', motion)]})

    cruise = choose(hit, zero, scale(heading, 2 * RUN_MPS))
    # Back away along the incoming heading for three metres. A
    # dismount cuts propulsion and reboarding cancels the descent.
    reverse = choose(empty, zero, scale(heading, -BACK_MPS, snapshot=True))
    timer = node('UserDefined', 'ExecuteGenericCounter',
                 props={'Int': [value('ResultBeforeFinish', 0), value('ResultOnFinish', 2)],
                        'Float': [value('BaseFrameTime', BACK_FRAMES), value('RandomTimeMax', 0.)]},
                 outputs={'Float': [output(port, False) for port in
                                    ('ElapsedFrameTime', 'PercentComplete', 'RemainingFrameTime')]})
    descent = choose(park, zero, [0., -LIFT_MPS, 0.])
    return (stage(velocity(), gate(aboard)),
            stage(velocity(LIFT_MPS), gate(combine('Disjunction', high, empty))),
            stage(drive(cruise), gate(combine('Disjunction', empty, boundary))), velocity(once=True),
            stage(drive(reverse), timer), velocity(once=True),
            stage(drive(descent), gate(park)), velocity(once=True))


def compile_assets(destination):
    from ainb import AINB

    graph = elevator_ai.graph(steering=steering)
    graph['Filename'] = RIDE + '.root'
    AINB.from_dict(graph).save_ainb(str(destination), RIDE + '.root.ainb')


def rider_contact(controller, body, unit):
    """Collect player contacts on the kinematic deck used by beans and boats."""
    body.update(EnableLayerHitMask='FilterGroundAndWater', Mass=100000., MotionProperty='NoGravity')
    controller['CColEntityNamePathAry'] = [{
        'Name': 'Physical', 'FilePath': 'Work/Phive/ContactCollectionEntityParam/'
        'HitToCharacterAndObject.phive__ContactCollectionEntityParam.gyml'}]
    unit['RigidBodyControllerUnitAry'][0].update(ContactCollectionName='Physical', IsSkipTrackingWhenNoHit=False)


def private_pack(name, source, tables, resource, raw, api, *, assets=None, deck_y=None, water_y=None, ride_ai=None):
    """Reuse the donor's visual bindings, with private physics and AI paths."""
    byml, fmt = api.byml, api.fmt
    paths = api.paths(name)
    original = raw(f'Pack/Actor/{source}.pack.zs')
    native = api.zstool.Sarc(original)

    def component(path):
        return byml.loads(native.read(path.removeprefix('Work/').removesuffix('.gyml') + '.bgyml'))

    files = {path: native.read(path) for path in native.names()}
    root = byml.loads(files[fmt.actor_path(source)])
    components = root['Components']
    physics = byml.loads(files[components['PhysicsRef'].lstrip('?')])
    controller = component(physics['ControllerSetPath'])
    components['PhysicsRef'] = '?' + paths['physics']
    physics['ControllerSetPath'] = fmt.work(paths['controller'])

    if name == TRUNK:
        # The Colossus supplies a baked body through Ptm_FldObjStatic.
        # Keep the native Tgt sensor, ObjectReceipt, bone modifier and
        # Obj_PalmTree AI together on the same actor as the new live body.
        controller.pop('$parent')
        flag = api.zstool.Sarc(raw(f'Pack/Actor/{fmt.FLAG}.pack.zs'))
        ref = api.paths(fmt.FLAG)
        live = byml.loads(flag.read(ref['controller']))
        for key in ('ControllerEntityNamePathAry', 'RigidBodyEntityNamePathAry'):
            controller[key] = live[key]
        body = byml.loads(flag.read(ref['body']))
        unit = byml.loads(flag.read(ref['body_controller']))
    elif source == LEAF:
        # Remove the rail position calculator and the ground slider. Use the
        # native kinematic, gravity-free leaf and its original rideable hull.
        components.pop('ActorPositionCalculatorRef')
        controller.pop('ConstraintControllerPath')
        body = component(controller['RigidBodyEntityNamePathAry'][0]['FilePath'])
        unit = component(controller['ControllerEntityNamePathAry'][0]['FilePath'])
        info = f'AI/AIInfo/{name}.engine__actor__AIInfo.bgyml'
        components['AIInfoRef'] = '?' + info
        files[info] = byml.dumps({'RootAIRef': f'Work/AI/Root/{name}.root.ain'})
        # Keep the leaf animation purely visual. Bind the hull to the
        # actor's main body, without the rail's skeleton feedback.
        controller.pop('PathBoneModifier')
        unit['RigidBodyControllerUnitAry'][0]['TrackingBoneName'] = ''
        rider_contact(controller, body, unit)
        if ride_ai is None:
            hull = component(controller['ShapeNamePathAry'][0]['FilePath'])
            deck = hull['AutoCalc']['Max']['Y']
            parked = deck_y - deck
            values = dict(ceiling=parked + LIFT_M, parked=water_y - deck + WATER_CLEARANCE)
            template = (assets / (name + '.root.ainb')).read_bytes()
            ride_ai = elevator_ai.patch_constants(
                template, elevator_ai.graph(steering=steering), values, SLOTS)
        files[f'AI/{name}.root.ainb'] = ride_ai
    else:
        raise ValueError(name)
    unit['RigidBodyControllerUnitAry'][0]['IsSkipTrackingWhenNoHit'] = False
    controller['ControllerEntityNamePathAry'][0]['FilePath'] = fmt.work(paths['body_controller'])
    controller['RigidBodyEntityNamePathAry'][0]['FilePath'] = fmt.work(paths['body'])
    for key, data in [('actor', root), ('physics', physics), ('controller', controller),
                      ('body', body), ('body_controller', unit)]:
        files[paths[key]] = byml.dumps(data)
    for path in files.keys() - set(native.names()):
        resource.need(path, len(files[path]) + 65536)
    path = f'Pack/Actor/{name}.pack.zs'
    data = api.zsmod.sarc_pack(files, like=original)
    resource.need(path, max(resource.get(f'Pack/Actor/{source}.pack.zs'), len(data)) + 65536)

    for table in (fmt.ACTORINFO, fmt.GAMEACTORINFO):
        row = copy.deepcopy(next(a for a in tables[table] if a['__RowId'] == source))
        row['__RowId'] = name
        if table == fmt.ACTORINFO:
            row.pop('PreActorRenderInfoHeapSize', None)
            row.update(UsePreActorRenderer=False, IsNotTurnToActor=False, IsSinglePreActorRender=False)
            row['InstanceHeapSize'] = type(row['InstanceHeapSize'])(row['InstanceHeapSize'] + 262144)
            if source == LEAF:
                row['InstanceHeapSize'] = type(row['InstanceHeapSize'])(row['InstanceHeapSize'] + 1048576)
                row.update(CalcRadius=750., DisplayRadius=760., LoadRadius=800.)
        else:
            row.update(IsBakeCaster=False, MainRigidBodyLayer=body['LayerEntity'])
        tables[table].append(row)
    return {path: data}
