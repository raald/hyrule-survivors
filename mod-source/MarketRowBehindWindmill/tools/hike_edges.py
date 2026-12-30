"""Support the banks to the drop or to the solid foot of a cliff."""

import math

import community_hall as hall
import hike_layout as layout
import snow_relief
from lake_details import make_runtime_actor, place


def install(section, maps, tables, resource, raw, api):
    # The main body keeps the tread, roots and rocks. Give the banks their
    # own body so both stay within 64 hulls, including on tight turns.
    name = section.piece.name + '_Bank'
    bounds, shape = snow_relief.collision(section.banks, api, extra_solids=section.cliffs)
    if len(shape['Polytope']) > 64:
        raise ValueError(f'Too many bank hulls for {name}')
    for i, hull in enumerate(shape['Polytope']):
        hull['MaterialPresets'] = ['Material_Grass' if i < len(section.banks) else 'Material_Stone']
    assets, _, _ = make_runtime_actor(
        name,
        'Land_Zora_Snow_A_18',
        None,
        tables,
        resource,
        raw,
        api,
        {'calc': 105.0, 'display': 185.0, 'load': 205.0},
        slab_bounds=[bounds],
        instance_headroom=192 * 1024,
    )
    (path,) = assets
    pack = api.zstool.Sarc(assets[path])
    files = {k: pack.read(k) for k in pack.names()}
    keys = api.paths(name)
    actor = api.byml.loads(files[keys['actor']])
    hall.hide_model(actor, files, tables[api.fmt.ACTORINFO][-1])
    body = api.byml.loads(files[keys['body']])
    body.pop('EnableLayerHitMask', None)
    for key, data in (('actor', actor), ('body', body), ('shape', shape)):
        files[keys[key]] = api.byml.dumps(data)
        resource.need(keys[key], len(files[keys[key]]) + 8192)
    maps[path] = api.zsmod.sarc_pack(files, like=assets[path])
    resource.need(path, len(maps[path]) + 65536)
    return {'actor': name, 'pack': path, 'bounds': bounds, 'hulls': len(shape['Polytope'])}


def perimeter(section):
    """Cover every unpaired edge including the sides behind the two gate rocks."""
    if section.piece.clearing:
        for i, (port, _) in enumerate(section.ports):
            yield port[-1], section.ports[(i - 1) % 4][0][0]
        return
    # Straight banks drift by at most 13 cm. On the outside of a bend
    # a two-station chord deviates by at most 37 cm. The guard extends 45 cm
    # either side and overlaps its neighbours at both ends.
    step = 2 if section.piece.turn else layout.LENGTH
    for side in (0, -1):
        for d in range(0, layout.LENGTH, step):
            yield section.rows[d][side], section.rows[d + step][side]
    if section.piece.gate:
        row = section.rows[0 if section.piece.gate < 0 else -1]
        yield row[0], row[-1]


def protect(stamps, sections, static, dynamic, ids, api, *, area='TheHike'):
    banks, walls = [], []
    for stamp in stamps:
        label = area + '/Edge/' + stamp.label
        bank = stamp.piece.name + '_Bank'
        base = place(
            static,
            bank,
            label,
            list(map(float, stamp.origin)),
            stamp.rotation,
            [1.0] * 3,
            *ids,
            api,
        )
        banks.append(dict(base, actor=bank))
        if sections[stamp.piece].enclosed:
            continue
        for i, (a, b) in enumerate(perimeter(sections[stamp.piece])):
            x, y, z = stamp.world(a)
            u, h, v = stamp.world(b)
            span = math.hypot(u - x, v - z)
            # The stock air wall is a 4 m cube pivoted at its foot.
            # Put the end walls behind the walk sensors.
            depth = 0.50 if stamp.piece.gate and i == 2 else 0.90
            wall = place(
                dynamic,
                hall.PLAYER_BARRIER,
                f'{label}/{i}',
                [(x + u) * 0.5, min(y, h) - 5.0, (z + v) * 0.5],
                [0.0, math.atan2(z - v, u - x), 0.0],
                [(span + 0.60) / 4, 5.0, depth / 4],
                *ids,
                api,
            )
            walls.append(wall)
    return {'banks': banks, 'wall_actor': hall.PLAYER_BARRIER, 'walls': walls}
