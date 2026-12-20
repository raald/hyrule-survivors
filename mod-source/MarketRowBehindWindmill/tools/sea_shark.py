"""The unanimated lab shark from the stern, on a tangent-facing sea patrol."""
import math

import sea_guay

NAME = 'MirageSea_Shark'
CAP = NAME + 'TailCap'
SOURCE = 'Animal_Shark'
SOURCE_HASH = 1207347876537855951
TAIL_DISTANCE = 3.
TAIL_SCALE = .6
CAP_OVERHANG = .58
CAP_DROP = .22
CAP_HEIGHT_FACTOR = 1.15
JAR = 'ApothecaryBulkJar'
# The far shore can be 456.5 m from the patrol centre, plus the 68 m
# orbit and the tail. Keep all three controllers active even if the
# engine scales the smaller fish's distances by its 0.6 placement scale.
PATROL_RADII = dict(calc=1000., display=330., load=1100.)


def belly(span, maps, resource, api):
    """Turn the castle milk jar into a forward-facing, closed white underside."""
    import bfres
    import castle_corridor_props as props
    import sheik_outfit_model as mesh

    project, source, marker, _ = props.DONORS['Medicine']
    asset = props.ASSETS / 'Medicine' / (JAR + '.bfres.zs')
    native = api.zsmod.unzs(asset.read_bytes(), {})[0]
    fres = bfres.Fres(native)
    model = fres.model()
    shape, = model.shapes
    vertices = mesh.ShapeVertices(model, shape)
    points = [vertices.get('_p0', i) for i in range(vertices.count)]
    lo, hi = mesh.bounds(points)
    cx, cz = [(lo[i] + hi[i]) / 2 for i in (0, 2)]
    # The base is open. Embed it in the main body, putting the rounded
    # closed lid aft. Bake the quarter turn so the rig only ever yaws.
    # Jar-local Z becomes vertical. Grow from the old underside so the
    # extra height closes the gap above the fins without lowering the belly.
    bottom = (lo[2] - cz) * 1.52
    sx, sy, sz = 1.55, span / (hi[1] - lo[1]), 1.52 * CAP_HEIGHT_FACTOR
    matrix = [[sx, 0., 0.], [0., 0., sz], [0., -sy, 0.]]
    normal = mesh.mat_t(mesh.inverse_matrix(matrix))
    for i, (x, y, z) in enumerate(points):
        vertices.set('_p0', i, ((x - cx) * sx, bottom + (z - lo[2]) * sz, (hi[1] - y) * sy))
        mesh.transform_direction(vertices, '_n0', i, normal)
        mesh.transform_direction(vertices, '_t0', i, matrix)
    points = [vertices.get('_p0', i) for i in range(vertices.count)]
    root, = mesh.rest_frames(model)
    mesh.write_shape_bounds(model, shape, points, [0], [[0]] * len(points), [[1.]] * len(points), [root.inv()])
    material = model.material_names[shape.material]
    model.replace_albedo(material, material.removeprefix('Mt_') + '_Alb', sea_guay.ALBEDO)
    fres.rename_model(CAP)
    path = f'Model/{project}.{CAP}.bfres.zs'
    maps[path] = fres.build()
    budget = resource.get(props.donor_path(project))
    resource.need(path, max(budget, len(maps[path]) + 163840))
    return dict(model_path=path, model_actor=CAP, source_actor=source, source_scene=props.SCENE,
                source_hash=marker, role=JAR, project=project, bounds=mesh.bounds(points))


def add(config, water_y, static, used, srts, maps, tables, resource, raw, api):
    from lake_details import place
    from waystone_travel import ADULT

    scene_path = f'Banc/HyruleField/{ADULT}_Static.bcett.byml.zs'
    donor, = (a for a in api.byml.loads(raw(scene_path))['Actors'] if a['Hash'] == SOURCE_HASH)
    if donor['Gyaml'] != SOURCE:
        raise ValueError('Unexpected lab shark donor')
    # Keep the ship version's bind pose. Importing the lab's Wait AS
    # would bring back the tank pose. No scare AI, trailing fish or stern.
    shape = 'Npc_Animal_Base_Physical'
    assets, info = api.static_props.make(NAME, SOURCE, shape, tables, resource, raw, api,
                                         body_layer='Character', radii=PATROL_RADII)
    path, = assets
    pack = api.zstool.Sarc(assets[path])
    files = {key: pack.read(key) for key in pack.names()}
    actor = api.byml.loads(files[api.paths(NAME)['actor']])
    x, z = config['center_xz']
    center = [x, water_y - config['depth_m'], z]
    radius, speed = config['radius_m'], config['speed_mps']
    binary = sea_guay.compiled_patrol(NAME, center, radius, speed)
    sea_guay.drive_patrol(NAME, binary, assets, files, actor, maps, resource, raw, api)
    # Give both pieces the same speed, correction and yaw rate. A fixed
    # chord along the patrol keeps the rear fin three metres back on turns.
    def segment(label, angle, scale):
        pos = [x - radius * math.cos(angle), center[1], z + radius * math.sin(angle)]
        item = place(static, NAME, label, pos, [0., angle, 0.], [scale] * 3, used, srts, api)
        static['Actors'][-1]['MoveRadius'] = 2 * radius + 5.
        return item

    item = segment(NAME, 0., 1.)
    tail = segment(NAME + '/Tail', -2. * math.asin(TAIL_DISTANCE / (2. * radius)), TAIL_SCALE)
    models = {a['__RowId']: a for a in tables[api.fmt.ACTORINFO]}
    length = -models[SOURCE]['ModelAabbMin']['Z']
    aft = length * TAIL_SCALE + CAP_OVERHANG
    yaw = tail['rotation'][1]
    forward = [math.sin(yaw), 0., math.cos(yaw)]
    base = [v - aft * f for v, f in zip(tail['position'], forward)]
    span = math.dist(item['position'], base) - length + .24
    base[1] -= CAP_DROP
    cap = place(static, CAP, CAP, base, [0., yaw, 0.], [1.] * 3, used, srts, api)
    static['Actors'][-1]['MoveRadius'] = 2 * radius + aft + 5.
    # Only use the fitted geometry. The cap runs on the same upright
    # animal controller as both fish, with no pottery or castle physics.
    source = belly(span, maps, resource, api)
    assets, rig = api.static_props.make(CAP, SOURCE, shape, tables, resource, raw, api,
                                       body_layer='Character', radii=PATROL_RADII)
    path, = assets
    pack = api.zstool.Sarc(assets[path])
    files = {k: pack.read(k) for k in pack.names()}
    keys = api.paths(CAP)
    actor = api.byml.loads(files[keys['actor']])
    info = api.byml.loads(files[keys['model']])
    info.update(FmdbName=CAP, ModelProjectName=source['project'])
    files[keys['model']] = api.byml.dumps(info)
    row, = (a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == CAP)
    lo, hi = source['bounds']
    row.update(FmdbName=CAP, ModelProjectName=source['project'],
               ModelAabbMin=dict(zip('XYZ', lo)), ModelAabbMax=dict(zip('XYZ', hi)))
    binary = sea_guay.compiled_patrol(CAP, [x, base[1], z], radius, speed, trailing=aft)
    sea_guay.drive_patrol(CAP, binary, assets, files, actor, maps, resource, raw, api)
    cap.update(rig)
    cap.update(source, aft_m=aft, length_m=span,
               overhang_m=CAP_OVERHANG, drop_m=CAP_DROP)
    return dict(info, **item, tail=tail, cap=cap, source_scene=scene_path, source_hash=SOURCE_HASH, center=center,
                radius_m=radius, speed_mps=speed, period_s=math.tau * radius / speed)
