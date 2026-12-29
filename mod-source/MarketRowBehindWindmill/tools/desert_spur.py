"""Sandstone shelves joining the southern dune to the Province roof."""
import math

import snow_models
import snow_relief
from lake_details import place

LEDGE = 'DesertProvince_SandstoneShelf'
TREAD = 'DesertProvince_ClimbingShelf'

# X, Z, crown, width, depth, thickness and yaw. Keep every other shelf.
# Run the long axis of the tread into the next landing so that even the
# chipped, receding edges of the real rock have room to overlap.
CLIMB = (
    (34.8, 209.7, 96.2, 12., 12., 6., -.57),
    (40., 204.4, 98.6, 11., 12., 6.4, -.81),
    (45.5, 199.6, 101., 12.4, 11.4, 7.6, math.pi-.58),
    (47., 193.8, 103.4, 14.6, 10.4, 8.4, .11),
    (43., 188.6, 105.8, 12.7, 11.4, 9.6, .76-math.pi),
    (37.5, 183.8, 108.2, 13., 11.2, 9.8, .66),
    (36., 177.9, 110.6, 14.4, 10.4, 9.1, -.23),
    (40.3, 172.7, 113., 11., 11.2, 7.8, math.pi-.78),
    (45.8, 168.2, 115.4, 11., 11.6, 7., -.41),
    # Leave the corner paving itself as the last climb, 0.95 m above the rock.
    (44., 161.35, 117.82, 13.6, 10.4, 9.2, .22),
)

# Overlapping strata below the route. The two high shoulders wrap the
# underside of the paving on both faces without projecting above it.
STRATA = (
    (45., 194., 97.2, 20., 18., 12.7, .31),
    (38., 184., 95.8, 26., 20., 17., math.pi-.19),
    (47., 177., 97.1, 27., 19., 16., .18),
    (40., 163., 99., 32., 24., 16., .09),
    (58., 160., 99.8, 25., 19., 15., -.35),
    (41., 186., 101.6, 21., 14.5, 12.4, .26),
    (36., 175., 104.7, 20., 20., 14.5, math.pi-.21),
    (49., 171., 106., 21., 16., 13.8, -.22),
    (44., 159., 108., 31., 18., 14., .05),
    (46., 167., 110.15, 17., 11., 9., .12),
    (37., 156., 114., 15., 18., 11., .55),
    (53., 156., 114.7, 15., 18., 11., -.59),
    (44., 158., 116.95, 20., 13., 12., -.04),
    (42., 172., 108.85, 16., 11.5, 11.4, math.pi-.28),
    (35., 151., 117.12, 12.5, 17., 9., .53),
    (53., 151., 117.06, 13., 16., 12.5, -.59),
)


def landing(center, size, api):
    """Level grab lip with upright sides, clipped inside the model's corners."""
    cx, top, cz = center
    width, height, depth = size
    x, z = .46*width, .46*depth
    cut = .14*min(width, depth)
    ring = [(-x, -z+cut), (-x, z-cut), (-x+cut, z), (x-cut, z),
            (x, z-cut), (x, -z+cut), (x-cut, -z), (-x+cut, -z)]
    points = [(cx+u, y, cz+v) for y in (top-height, top) for u, v in ring]
    volume = (4*x*z - 2*cut*cut)*height
    _, shape = snow_relief.solids([(points, volume)], api)
    shape['Polytope'][0]['MaterialPresets'] = ['Material_Stone']
    return shape


def build(area, static, ids, maps, tables, resource, raw, api, scene_path):
    import sea_crossings

    # Use the same native model and materials as the flanking rocks.
    # Its origin is below the crown and off centre on both horizontal axes.
    scene, layer, donor, source = sea_crossings.SHORE_ROCK_DONOR
    donor_path = scene_path(scene, layer)
    if not any(a['Hash'] == donor and a['Gyaml'] == source for a in api.byml.loads(raw(donor_path))['Actors']):
        raise ValueError(f'Unexpected sandstone donor in {donor_path}')
    info = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == source)
    lo, hi = info['ModelAabbMin'], info['ModelAabbMax']
    center = ((lo['X']+hi['X'])/2, hi['Y'], (lo['Z']+hi['Z'])/2)
    size = [hi[k]-lo[k] for k in 'XYZ']
    # Keep the native lip at the foot of the climb and on the backing
    # rocks. Higher up, its sloping triangles interrupt the ledge grab.
    models = {}
    for name in (LEDGE, TREAD):
        output, model = api.static_props.make(
            name, source, source+'__Physical', tables, resource, raw, api,
            radii=dict(calc=460., display=520., load=550.), instance_headroom=192*1024)
        key = api.paths(name)['shape']
        if name == TREAD:
            path, = output
            pack = api.zstool.Sarc(output[path])
            files = {k: pack.read(k) for k in pack.names()}
            files[key] = api.byml.dumps(landing(center, size, api))
            output[path] = api.zsmod.sarc_pack(files, like=output[path])
            resource.need(key, len(files[key])+8192)
            resource.need(path, len(output[path])+65536)
            model.update(collision_shape=key, native_mesh_dependencies=[])
        maps.update(output)
        row = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == name)
        row['ApplyScaleType'] = 'Ignore'
        models[name] = dict(model, source_scene=donor_path, source_hash=donor, shape=key)
    snow_models.camera_collision(models, maps, resource, api)

    def put(group, i, spec):
        x, z, y, w, d, h, yaw = spec
        scale = [extent/length for extent, length in zip((w, h, d), size)]
        rotation = [0., yaw, 0.]
        pos = api.local_offset([x, y, z], rotation, [-c*s for c, s in zip(center, scale)])
        name = TREAD if group == 'Step' and i != 1 else LEDGE
        item = place(static, name, f'{area}/SouthSpur/{group}{i}', pos, rotation, scale, *ids, api)
        return dict(item, actor=name, crown=[x, y, z])

    return dict(models=models, beds=[put('Bed', i, b) for i, b in enumerate(STRATA)],
                # Keep the surviving placement IDs from the twenty-step route.
                steps=[put('Step', 2*i+1, b) for i, b in enumerate(CLIMB)])
