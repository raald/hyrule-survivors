"""Castle-only walkable slabs below the original paving."""
from lake_details import make_runtime_actor, place


SUPPORT = 'HyruleCastle_Inside_FloorSupport'
PAVING = 'HyruleCastle_Inside_Paving'
PACK_ACTORS = (SUPPORT, PAVING)
UNIT = {'min': [-2., 0., -2.], 'max': [2., 4., 2.]}
THICKNESS = .22
CALC_RADIUS = 85.


def prepare(source, path, source_hash, maps, tables, resource, raw, api):
    radii = {'calc': CALC_RADIUS, 'display': 100., 'load': 125.}
    art, _ = api.static_props.make(PAVING, source, None, tables, resource, raw, api,
                                   radii=radii, instance_headroom=192 * 1024)
    output, _, _ = make_runtime_actor(SUPPORT, source, None, tables, resource, raw, api, radii,
                                      slab_bounds=UNIT, instance_headroom=192 * 1024)
    key, = output
    archive = api.zstool.Sarc(output[key])
    files = {path: archive.read(path) for path in archive.names()}
    paths = api.paths(SUPPORT)
    root = api.byml.loads(files[paths['actor']])
    files.pop(root['Components'].pop('ModelInfoRef')[1:])
    files[paths['actor']] = api.byml.dumps(root)
    shape = api.byml.loads(files[paths['shape']])
    shape['Box'][0]['MaterialPresets'] = ['Material_Stone']
    files[paths['shape']] = api.byml.dumps(shape)
    maps.update(art)
    maps[key] = api.zsmod.sarc_pack(files, like=output[key])
    resource.need(key, len(maps[key]) + 65536)
    for role in ('actor', 'shape'):
        path_key = paths[role]
        resource.need(path_key, len(files[path_key]) + 8192)

    info = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == SUPPORT)
    for key in ('FmdbName', 'ModelProjectName', 'ModelAabbMin', 'ModelAabbMax'):
        info.pop(key, None)
    if 'ActorName' in info:
        info['ActorName'] = SUPPORT
    desc = dict(source_actor=source, source_scene=path, source_hash=source_hash)
    return dict(support=dict(desc, actor=SUPPORT, collision_shape=paths['shape']),
                paving=dict(desc, actor=PAVING))


def slab(scene, label, bx, bz, top, used, srts, api, *, thickness=THICKNESS):
    lo = [bx[0], top - thickness, bz[0]]
    hi = [bx[1], top, bz[1]]
    scale = [(b - a) / 4. for a, b in zip(lo, hi, strict=True)]
    if min(scale) <= 0.:
        raise ValueError(f'Invalid floor slab for {label}')
    at = [(bx[0] + bx[1]) / 2, lo[1], (bz[0] + bz[1]) / 2]
    record = place(scene, SUPPORT, f'{SUPPORT}/{label}', at, [0.] * 3, scale, used, srts, api)
    return dict(record, actor=SUPPORT, bounds=dict(min=lo, max=hi))
