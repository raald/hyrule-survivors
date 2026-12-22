"""Passive white Guays around the island, shore and shipwreck."""
import math
from pathlib import Path
import struct

import bfres
import castle_cat
import character_talk as talk
import elevator_ai
import fairy_waystone
import sheik_textures

SOURCE = 'Enemy_Guay'
FIELD_HASH = 3360655752014642337
SHAPE = 'Enemy_Guay_Cct_Standing'
MODEL = 'MirageSea_WhiteGuay'
ACTORS = (MODEL, MODEL + 'Shore', MODEL + 'Wreck')
ISLAND_ACTORS = tuple('PalmIsland_WhiteGuay' + coast for coast in ('Pier', 'West', 'East'))
NATIVE = f'Model/{SOURCE}.{SOURCE}.bfres.zs'
FEATHERS = f'Model/{SOURCE}.{MODEL}.bfres.zs'
ALBEDO = 'Mt_Body_White_Guay_Alb'
TEXTURE = f'Tex/{ALBEDO}.bntx.zs'


def plumage(maps, resource, raw):
    def stock(path):
        try:
            return raw(path)
        except FileNotFoundError:
            return raw(path.removesuffix('.zs'))

    # Use an existing single-image BNTX as a container only. Replace every
    # mip with opaque, cool white ASTC constant-color blocks. The bird still
    # supplies the feather normals, roughness and occlusion, beak and eyes.
    data = stock(castle_cat.STOCK_TEXTURE)
    start, size, _, srgb = sheik_textures.payload(data, castle_cat.ALBEDO)
    if not srgb:
        raise ValueError('Expected an sRGB texture container')
    texture = bytearray(castle_cat.rename_albedo(data, ALBEDO))
    block = bytes.fromhex('fcfdffffffffffff') + struct.pack('<4H', *(c * 257 for c in (235, 241, 245, 255)))
    texture[start:start + size] = block * (size // 16)
    maps[TEXTURE] = bytes(texture)

    fres = bfres.Fres(stock(NATIVE))
    model = fres.model()
    if model.name != SOURCE:
        raise ValueError('Expected Guay model')
    model.replace_albedo('Mt_Body', 'Mt_Body_Enemy_Guay_Alb.0', ALBEDO)
    tint = model.shader_param_offset('Mt_Body', 0xE647277D46E8C1D8, '<3f')
    struct.pack_into('<3f', fres.data, tint, .89, .94, 1.)
    fres.rename_model(MODEL)
    maps[FEATHERS] = fres.build()
    for path, donor in ((FEATHERS, NATIVE), (TEXTURE, castle_cat.STOCK_TEXTURE)):
        resource.need(path, max(resource.get(donor), len(maps[path])) + 65536)


SLOTS = dict(x=176001., y=176002., z=176003., radius=176004., speed=176005., yaw_rate=176006.)


def patrol(actor):
    """Follow a horizontal circle with a one-second correction for displacement."""
    path = f'AI/{actor}.root.ainb'
    graph = talk.graph(path, 'Root')
    nodes = graph['Nodes']
    nodes.clear()
    inp = talk.input_value
    zero = [0.] * 3

    def query(name, output, **inputs):
        sources = [v['Node Index'] for group in inputs.values() for v in group if v['Node Index'] >= 0]
        index = len(nodes)
        nodes.append(talk.node(path, index, 'UserDefined', 'Query' + name, inputs=inputs, queries=sources,
                               outputs={'Vector3F': [{'Name': output, 'Is Output': True}]},
                               props={'Bool': [talk.prop('OutputOnlyOnEnter', False)]}))
        return index

    def scale(direction, amount):
        return query('MathMulF32AndVector3f', 'Vector', Float=[inp('F32', amount)],
                     Vector3F=[inp('Vector', zero, direction)])

    def add(a, b):
        return query('MathAddVector3f', 'Result', Vector3F=[inp('InputA', zero, a), inp('InputB', zero, b)])

    nodes.append(talk.node(path, 0, 'UserDefined', 'ExecutePhysicsRigidBodySetVelocityMps'))
    forward = query('ActorGetForwardDir', 'Forward')
    radial = query('MathCrossVector', 'Vector', Vector3F=[inp('FromVector', zero, forward),
                                                         inp('ToVector', [0., 1., 0.])])
    position = query('ActorGetPosition', 'Position')
    center = [SLOTS[k] for k in 'xyz']
    home = query('MathSubVector3f', 'Result', Vector3F=[inp('InputA', center), inp('InputB', zero, position)])
    error = add(home, scale(radial, SLOTS['radius']))
    velocity = add(scale(forward, SLOTS['speed']), error)
    nodes[0]['Queries'] = [velocity]
    nodes[0]['Parameters']['Inputs'] = {'Vector3F': [inp('AngularVelocity', [0., SLOTS['yaw_rate'], 0.]),
                                                   inp('LinearVelocity', zero, velocity)]}
    return graph


def compile_assets(destination):
    from ainb import AINB
    import sea_shark
    for actor in (*ACTORS, *ISLAND_ACTORS, sea_shark.NAME, sea_shark.CAP):
        graph = patrol(actor)
        binary = AINB.from_dict(graph).to_binary()
        assert len(AINB.from_binary(binary).nodes) == len(graph['Nodes'])
        (destination / f'{actor}.root.ainb').write_bytes(binary)


def add(routes, static, dynamic, maps, tables, resource, raw, scene_path, api, *, actors=ACTORS):
    from farore_well import identity
    from lake_details import place
    from waystone_travel import ADULT

    scene = scene_path(ADULT, 'Dynamic')
    donor, = (a for a in api.byml.loads(raw(scene))['Actors'] if a['Hash'] == FIELD_HASH)
    if donor['Gyaml'] != SOURCE + '_Fixed':
        raise ValueError('Unexpected field Guay')
    if FEATHERS not in maps:
        plumage(maps, resource, raw)
    ids = identity((static, dynamic))
    result = []
    for actor, route in zip(actors, routes, strict=True):
        x, y, z = route['center']
        radius, speed = route['radius_m'], route['speed_mps']
        binary = compiled_patrol(actor, route['center'], radius, speed)
        make_bird(actor, binary, maps, tables, resource, raw, api)
        birds = []
        for i, angle in enumerate(route['bearings']):
            yaw = math.radians(angle)
            pos = [x - radius * math.cos(yaw), y, z + radius * math.sin(yaw)]
            birds.append(place(static, actor, f'{actor}/{i}', pos, [0., yaw, 0.], [1.] * 3, *ids, api))
            static['Actors'][-1]['MoveRadius'] = 2 * radius + 5.
        result.append(dict(route, actor=actor, source_scene=scene, source_hash=FIELD_HASH, source_actor=SOURCE,
                           collision_shape=SHAPE, model=FEATHERS, albedo=TEXTURE, birds=birds))
    return result


def make_bird(name, binary, maps, tables, resource, raw, api):
    # A GameActor with a gravity-free animal body, no enemy logic, attacks,
    # lock-on, damage receiver or item drops. Only the flight AS is inherited.
    assets, _ = api.static_props.make(name, SOURCE, SHAPE, tables, resource, raw, api,
                                      body_layer='Character', radii=dict(calc=330., display=280., load=380.))
    path, = assets
    native = api.zstool.Sarc(raw(f'Pack/Actor/{SOURCE}.pack.zs'))
    base = api.zstool.Sarc(assets[path])
    files = {k: base.read(k) for k in base.names()}
    keys = api.paths(name)
    actor = api.byml.loads(files[keys['actor']])
    components = actor['Components']
    donor = api.byml.loads(native.read(api.fmt.actor_path(SOURCE)))
    original = donor['Components']
    components['ASRef'] = original['ASRef']
    # The original inherits EnemyCommon AS settings from Keese.
    parent = donor['$parent'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
    common = api.byml.loads(native.read(parent))['Components']['ASInfoRef'][1:]
    animation = original['AnimationRef'][1:]
    for key, old in (('ASInfoRef', common), ('AnimationRef', animation)):
        new = Path(old).with_name(name + '.' + Path(old).name.split('.', 1)[1]).as_posix()
        data = api.byml.loads(native.read(old))
        if key == 'ASInfoRef':
            data['AutoPlayASName'] = 'Walk'
        files[new] = api.byml.dumps(data)
        components[key] = '?' + new
    info = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    info[name]['AnimationResources'] = info[SOURCE]['AnimationResources']
    settings = api.byml.loads(files[keys['model']])
    settings.pop('ModelVariationAnims', None)
    files[keys['model']] = api.byml.dumps(dict(settings, FmdbName=MODEL))
    info[name]['FmdbName'] = MODEL
    info[name].pop('ModelVariationFmabName', None)
    info[name].pop('ModelVariationFmabFrame', None)
    drive_patrol(name, binary, assets, files, actor, maps, resource, raw, api)


def compiled_patrol(name, center, radius, speed, *, trailing=0.):
    x, y, z = center
    omega = speed / radius
    # A point L behind a turning fish travels outward by L*omega and
    # its position correction aims L metres behind the tangent origin.
    radius, speed = radius + trailing * omega, speed - trailing
    values = dict(x=x, y=y, z=z, radius=radius, speed=speed, yaw_rate=omega)
    return elevator_ai.patch_constants((talk.ASSETS / f'{name}.root.ainb').read_bytes(),
                                       patrol(name), values, SLOTS)


def keep_active(name, files, components, raw, api):
    """Keep long-distance movers simulating after they leave their starting area."""
    # Hyrule Field's individual birds keep ticking even at a distance.
    # Their private LOD policy is independent of the enemy flock manager.
    single = api.zstool.Sarc(raw('Pack/Actor/EnvironmentalAnimal_Bird_Single.pack.zs'))
    policy = 'Component/LODParam/DisableForbidPushJob_NoCalcSkip.engine__component__LODParam.bgyml'
    private = f'Component/LODParam/{name}.engine__component__LODParam.bgyml'
    lod = api.byml.loads(single.read(policy))
    # The field birds are tiny and only drawn within 50 m. The patrols
    # cover a larger area, so also prohibit off-area rigid body pauses.
    lod.update(UsePhysicsPause=lod['EnableCalcSkip'], UseAreaJudge=False,
               EnableDrawSkip=lod['EnableCalcSkip'], ActorRadiusScale=4.)
    files[private] = api.byml.dumps(lod)
    components['LODRef'] = '?' + private
    return private


def drive_patrol(name, binary, assets, files, actor, maps, resource, raw, api):
    path, = assets
    keys = api.paths(name)
    components = actor['Components']
    animal_pack = api.zstool.Sarc(raw('Pack/Actor/Animal_Shark.pack.zs'))
    keep_active(name, files, components, raw, api)
    fairy_waystone.bind_root(name, files, components, resource, api, binary=binary)

    controller = api.byml.loads(files[keys['controller']])
    animal = api.byml.loads(animal_pack.read('Phive/ControllerSetParam/Npc_Animal_Base.phive__ControllerSetParam.bgyml'))
    controller['CColEntityNamePathAry'] = animal['CColEntityNamePathAry']
    controller['AliasEntityList'] = [dict(AliasEntity='Main', ControllerName='Body',
                                          IsCharacterController=False, RigidBodyName='Physical')]
    unit = api.byml.loads(animal_pack.read('Phive/RigidBodyControllerEntityParam/Npc_Animal_Base_Body.phive__RigidBodyControllerEntityParam.bgyml'))
    unit['RigidBodyControllerUnitAry'][0]['IsSkipTrackingWhenNoHit'] = False
    body = api.byml.loads(animal_pack.read('Phive/RigidBodyEntityParam/Npc_Animal_Base_Physical.phive__RigidBodyEntityParam.bgyml'))
    body.update(MotionProperty='NoGravity', ShapeName='Physical')
    for key, data in [('actor', actor), ('body', body), ('controller', controller), ('body_controller', unit)]:
        files[keys[key]] = api.byml.dumps(data)
    for key, contents in files.items():
        resource.need(key, len(contents) + 8192)
    maps[path] = api.zsmod.sarc_pack(files, like=assets[path])
    resource.need(path, len(maps[path]) + 65536)
