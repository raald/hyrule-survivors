"""Private display props extracted from the two-floor stock Impa furnishings model."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import struct

from bfres import Fres, SHAPE_SIZE, resdic_build
from lake_details import place


TAG = 'HyruleCastle_Inside_Impa'
SOURCE = 'Land_Kakariko_ImpaProp_A_01'
PROJECT = 'Land_Kakariko_Building_A'
SCENE = 'Banc/KakarikoVillage/KakarikoVillage_Adult_Static.bcett.byml.zs'
MARKER = 9357916702861719025
ASSETS = Path(__file__).with_name('assets') / 'castle-impa'
MARKET_TAG = 'HyruleCastle_Inside_Madam'
MARKET_SOURCE = 'Land_HrlCity_House_Inside_G'
MARKET_PROJECT = 'Land_HrlCity_madamHouse_Inside'
MARKET_SCENE = 'Banc/Market/Market_Child_Dynamic.bcett.byml.zs'
MARKET_MARKER = 6666930542957293016
MARKET_ASSETS = ASSETS.with_name('castle-madam')
THRONE_YAW = math.radians(62.)
# Each cut keeps whole triangles from the identified prop. The source's
# shape and material grouping puts several unrelated objects in one draw.
CUTS = {
    'Cupboard': ((20, (-4.26, .54, -2.50), (-3.38, 1.84, -1.60)),),
    'Books': ((23, (3.85, 2.30, 2.12), (4.38, 2.93, 3.30)),),
    'Stool': ((4, None, None), (5, None, None)),
    'Chair': ((9, (3.50, .52, 5.96), (4.50, 1.52, 7.10)),),
    'Jug': ((2, None, None),),
    'Basket': ((21, (3.90, .54, -4.58), (4.61, 1.45, -3.84)),),
    'Rug': ((33, None, None),),
    # The legs, end rails, and tabletop share a draw with two benches.
    # Keep the three separate table regions without picking up bench legs.
    'PlanningTable': ((6, (.02, 1.31, 1.27), (1.18, 1.44, 3.325),
                          ((.02, .59, 1.34), (1.12, 1.40, 1.54)),
                          ((.02, .59, 3.065), (1.12, 1.40, 3.27))),
                      (16, None, None)),
    'Bench': ((6, (-.217, .615, 1.55), (.380, 1.108, 3.04)),
              (17, (-.220, 1.075, 1.55), (.380, 1.132, 3.04)),
              (18, (-.175, 1.10, 1.67), (.336, 1.169, 2.851))),
}
MARKET_CUTS = {
    'Bookcase': tuple((i, (4.98, .45, -9.18), (7.24, 3.44, -8.48)) for i in (12, 16)),
    'TeaTable': tuple((i, (2.30, .45, -7.60), (4.05, 2.65, -5.78)) for i in (10, 11, 24)),
    'Sofa': ((10, (5.70, .46, -8.47), (7.31, 2.40, -5.29)),),
    # The single upholstered armchair by the tea table shares the sofa draw.
    'ThroneChair': ((10, (.81, .49, -7.80), (1.96, 1.91, -6.67)),),
    'ThroneBack': ((10, (.81, .49, -7.80), (1.96, 1.91, -6.67)),),
    'ThroneSeat': ((10, (.81, .49, -7.80), (1.96, 1.91, -6.67)),),
    'Hearth': tuple((i, (1.49, .44, -9.28), (3.85, 2.13, -8.03)) for i in (5, 12)),
    'DishCupboard': ((19, (6.14, .47, -2.24), (7.24, 3.45, .065)),
                     (11, (6.22, 1.62, -2.17), (7.10, 3.10, -.10))),
}
PACK_ACTORS = tuple(TAG + role for role in CUTS)
MARKET_INSTALLED = MARKET_CUTS.keys() - {'ThroneChair'}
MARKET_ACTORS = tuple(MARKET_TAG + role for role in MARKET_CUTS if role in MARKET_INSTALLED)
PLACEMENTS = (
    ('Rug', 14.82, -17.46, 0., .80),
    ('Cupboard', 14.66, -16.20, 90., 1.),
    ('Books', 14.66, -16.20, -90., .69),
    ('Stool', 13.36, -18.27, 16., 1.),
    ('Chair', 16.20, -18.00, -13., 1.),
    ('Jug', 15.58, -16.87, 30., 1.),
    ('Basket', 13.44, -16.31, -22., 1.),
    ('Jug', 14.48, -18.30, -27., .79),
    ('Stool', 16.19, -15.90, -11., .89),
)
MARKET_PLACEMENTS = (('Bookcase', -10.52, -42.54, 0., 1.), ('TeaTable', 25.78, -25.7, -17., 1.))


def crop_model(source, role, *, market=False):
    expected = (MARKET_PROJECT, 27) if market else (SOURCE, 34)
    cuts = MARKET_CUTS if market else CUTS
    name = (MARKET_TAG if market else TAG) + role
    part = {'ThroneBack': 160, 'ThroneSeat': 240}.get(role) if market else None
    return crop_static_prop(source, name, expected, cuts[role], throne_part=part,
                            upright_yaw=THRONE_YAW if market and role.startswith('Throne') else None)


def upholstery_faces(points, faces):
    """Keep the original seat and back cushions without any arms or legs."""
    at = {i: tuple(round(x, 3) for x in points[i]) for face in faces for i in face}
    adjacent = defaultdict(list)
    for i, face in enumerate(faces):
        for index in face:
            adjacent[at[index]].append(i)
    unseen = set(range(len(faces)))
    selected = {}
    while unseen:
        seed = unseen.pop()
        stack, group = [seed], [seed]
        while stack:
            for index in faces[stack.pop()]:
                for other in adjacent.pop(at[index], ()):
                    if other in unseen:
                        unseen.remove(other)
                        stack.append(other)
                        group.append(other)
        if len(group) in (160, 240):
            low = min(points[v][1] for i in group for v in faces[i])
            if len(group) in selected or not (.94 < low < .97 if len(group) == 240 else 1.11 < low < 1.13):
                raise ValueError('Madame armchair cushion geometry changed')
            selected[len(group)] = group
    if set(selected) != {160, 240}:
        raise ValueError('Madame armchair is missing its seat or back cushion')
    return {part: [faces[i] for i in sorted(indices)] for part, indices in selected.items()}


def crop_static_prop(source, name, expected, cuts, *, throne_part=None, upright_yaw=None):
    """Keep the selected triangles and native materials of a rigid room prop."""
    f = Fres(source)
    model = f.model()
    if f.version != 0x000A0400 or (model.name, model.shape_count) != expected or len(model.bones) != 1:
        raise ValueError(f'This extractor expects stock v10 {expected[0]} furnishings')
    d = f.data
    gpu = f.sections[1]['pos']
    gpu_end = f.sections[2]['pos'] + f.sections[2]['size']
    d[gpu:gpu_end] = bytes(gpu_end - gpu)
    pointer_list = list(f.pointers())
    shape_names, records, positions, chair_positions, cushion_positions = [], [], [], [], []
    for i, (shape_index, lo, hi, *other_regions) in enumerate(cuts):
        s = model.shapes[shape_index]
        v = f.u64(s.off + 0x10)
        stride = f.u32(f.u64(v + 0x38))
        attrs = f.read_dict(f.u64(v + 0x10))[0]
        if attrs[0] != '_p0' or s.weights or d[v + 0x4d] != 1:
            raise ValueError(f'Unsupported vertex format in {s.name}')
        attr = f.u64(v + 8)
        fmt, _, offset, buffer = struct.unpack_from('<HHHH', d, attr + 8)
        layout = {0x1805: '<3f', 0x1505: '<3e'}.get(fmt)
        if not layout or buffer or f.string(f.u64(attr)) != '_p0':
            raise ValueError(f'Unsupported positions in {s.name}: {fmt:#x}')
        start = gpu + f.u32(v + 0x48)
        length = f.u32(v + 0x50)
        points = [struct.unpack_from(layout, source, start + k * stride + offset) for k in range(length)]
        mesh = f.u64(s.off + 0x18)
        index_pos = gpu + f.u32(mesh + 0x20)
        index_count = f.u32(mesh + 0x2c)
        width = {1: 'H', 2: 'I'}.get(f.u32(mesh + 0x28))
        if not width or index_count % 3 or f.u32(mesh + 0x24) != 3:
            raise ValueError(f'Unsupported triangle list in {s.name}')
        ids = struct.unpack_from(f'<{index_count}{width}', source, index_pos)
        regions = [set(range(length))] if lo is None else [
            {k for k, pt in enumerate(points) if all(a <= p <= b for a, p, b in zip(low, pt, high, strict=True))}
            for low, high in ((lo, hi), *other_regions)]
        faces = [triangle for triangle in zip(ids[::3], ids[1::3], ids[2::3], strict=True)
                 if any(all(k in region for k in triangle) for region in regions)]
        if throne_part is not None:
            chair_positions.extend(points[k] for tri in faces for k in tri)
            cushions = upholstery_faces(points, faces)
            cushion_positions.extend(points[k] for group in cushions.values() for tri in group for k in tri)
            faces = cushions[throne_part]
        new_ids = [k for face in faces for k in face]
        if not new_ids:
            raise ValueError(f'Empty model cut {name}/{s.name}')
        for k in set(new_ids):
            at = start + stride * k
            d[at:at + stride] = source[at:at + stride]
            positions.append(points[k])
        struct.pack_into(f'<{len(new_ids)}{width}', d, index_pos, *new_ids)
        struct.pack_into('<I', d, mesh + 0x2c, len(new_ids))
        # One submesh draws the filtered list. Native bound arrays can stay
        # conservative, while the placement and collision use exact bounds.
        sub = f.u64(mesh)
        struct.pack_into('<II', d, sub, 0, len(new_ids))
        struct.pack_into('<H', d, mesh + 0x34, 1)
        record = bytearray(d[s.off:s.off + SHAPE_SIZE])
        struct.pack_into('<H', record, 0x50, i)
        # `weights` and `mesh_count` are the two bytes immediately after
        # the five u16 fields in the shape header.
        record[0x5b] = 1
        records.append((s, record))
        shape_names.append(s.name)
    shape_array = f.alloc(b''.join(record for _, record in records))
    for i, (s, _) in enumerate(records):
        for section, old in pointer_list:
            if s.off <= old < s.off + SHAPE_SIZE:
                if section != 0:
                    raise ValueError('Unexpected relocated FSHP GPU pointer')
                f.add_reloc(shape_array + i * SHAPE_SIZE + old - s.off, 1, 1, 0)
    nodes = resdic_build([name.encode() for name in shape_names])
    native_dict = f.u64(model.off + 0x30)
    strings = [f.u64(native_dict + 16)] + [f.u64(s.off + 8) for s, _ in records]
    dic = f.alloc(struct.pack('<Ii', 0, len(shape_names)) + b''.join(
        struct.pack('<iHHQ', *node, offset) for node, offset in zip(nodes, strings, strict=True)))
    f.add_reloc(dic + 16, len(strings), 1, 1)
    f.rename_model(name)
    struct.pack_into('<QQ', d, model.off + 0x28, shape_array, dic)
    struct.pack_into('<H', d, model.off + 0x6a, len(records))
    result = f.build()
    check = Fres(result).model()
    assert check.name == name and [s.name for s in check.shapes] == shape_names and all(s.meshes == 1 for s in check.shapes)
    def bounds(vertices):
        return {edge: [op(values) for values in zip(*vertices)] for edge, op in (('min', min), ('max', max))}

    record = dict(bounds=bounds(positions), shapes=shape_names, source=expected[0])
    if upright_yaw is not None:
        c, s = math.cos(upright_yaw), math.sin(upright_yaw)
        def upright(vertices):
            return bounds([(x*c - z*s, y, x*s + z*c) for x, y, z in vertices])

        record['upright_bounds'] = upright(positions)
        if chair_positions:
            full = upright(chair_positions)
            record['full_chair_width_m'] = full['max'][0] - full['min'][0]
            record['upholstery_bounds'] = upright(cushion_positions)
    return result, record


# Local coordinates of the cut madam-house sofa. X runs from the front
# edge to the back. The crown rises above the upholstered backrest.
SOFA_SEAT_Y = 1.135


def sofa_boxes(bounds):
    x, y, z = bounds['min']
    end, _, far = bounds['max']
    split = 6.68
    return (dict(min=[x, y, z], max=[split, SOFA_SEAT_Y, far]),
            dict(min=[split, y, z + .05], max=[end, 2.05, far - .05]))


def prepare(maps, tables, resource, raw, api, *, market=False, roles=None, visual_only=False, solid_roles=None):
    tag, source, project, path_stock, marker = (MARKET_TAG, MARKET_SOURCE, MARKET_PROJECT, MARKET_SCENE, MARKET_MARKER
                                                ) if market else (TAG, SOURCE, PROJECT, SCENE, MARKER)
    assets = MARKET_ASSETS if market else ASSETS
    return prepare_extracted(maps, tables, resource, raw, api, tag, source, project, path_stock, marker, assets,
                             roles=roles, visual_only=visual_only, solid_roles=solid_roles)


def prepare_extracted(maps, tables, resource, raw, api, tag, source, project, path_stock, marker, assets, *,
                      roles=None, visual_only=False, solid_roles=None):
    from lake_details import make_runtime_actor
    from light_temple_decor import REPEATED_PROP_HEADROOM

    desc = json.loads((assets / 'models.json').read_text())
    stock, = [a for a in api.byml.loads(raw(path_stock))['Actors'] if a['Hash'] == marker]
    if stock['Gyaml'] != source:
        raise ValueError('Unexpected stock furniture actor')
    models = {}
    props = {}
    radii = {'calc': 85., 'display': 100., 'load': 125.}
    for role, details in desc.items():
        if roles is not None and role not in roles:
            continue
        name = tag + role
        bounds = details['bounds']
        physical = role in solid_roles if solid_roles is not None else not visual_only and role not in ('Books', 'Rug')
        if not physical:
            output, item = api.static_props.make(name, source, None, tables, resource, raw, api, radii=radii,
                                              instance_headroom=REPEATED_PROP_HEADROOM)
        else:
            slabs = sofa_boxes(bounds) if name == MARKET_TAG + 'Sofa' else bounds
            output, _, _ = make_runtime_actor(name, source, None, tables, resource, raw, api, radii,
                                               slab_bounds=slabs, instance_headroom=REPEATED_PROP_HEADROOM)
            item = dict(actor=name, source_actor=source, physical=True, collision_shape=api.paths(name)['shape'])
        pack_path, = output
        pack = api.zstool.Sarc(output[pack_path])
        entries = {key: pack.read(key) for key in pack.names()}
        model_path = api.paths(name)['model']
        info = api.byml.loads(entries[model_path])
        info.update(FmdbName=name, ModelProjectName=project)
        entries[model_path] = api.byml.dumps(info)
        maps[pack_path] = api.zsmod.sarc_pack(entries, like=output[pack_path])
        resource.need(pack_path, len(maps[pack_path]) + 65536)
        resource.need(model_path, len(entries[model_path]) + 8192)
        model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)
        model.update({f'ModelAabb{edge.title()}': dict(zip('XYZ', v, strict=True)) for edge, v in bounds.items()})
        if 'ActorName' in model:
            model['ActorName'] = name
        models[role] = model
        path = f'Model/{project}.{name}.bfres.zs'
        asset_path = assets / f'{role}.bfres.zs'
        maps[path], _ = api.zsmod.unzs(asset_path.read_bytes(), {})
        # A cut still has the room's material and object tables. Keep the
        # donor heap with a margin for the new records. Only compact cuts
        # discard the original geometry buffers. Their former flat 160 KiB
        # allowance ran out loading the outdoor fruit stack from a save.
        budget = resource.get(f'Model/{project}.{details["source"]}.bfres.zs')
        if 'source_bytes' in details:
            budget += len(maps[path]) - details['source_bytes']
        resource.need(path, max(len(maps[path]) + 163840, budget + 65536))
        props[role] = dict(item, model_path=path, model_actor=name, source_scene=path_stock,
                           source_hash=marker, shapes=details['shapes'])
        for key in ('upright_bounds', 'full_chair_width_m', 'upholstery_bounds'):
            if key in details:
                props[role][key] = details[key]
    return models, props


def add(scene, pivot, outer, used, srts, maps, tables, resource, raw, api, *, market=False, roles=None, visual_only=False):
    models, props = prepare(maps, tables, resource, raw, api, market=market, roles=roles, visual_only=visual_only)
    tag = MARKET_TAG if market else TAG
    placed = []
    cupboard_top = None
    for i, (role, u, v, yaw, unit) in enumerate(MARKET_PLACEMENTS if market else PLACEMENTS):
        if role not in models:
            continue
        model = models[role]
        rotation = [0., math.radians(yaw), 0.]
        scale = [unit] * 3
        ground = cupboard_top + .009 if role == 'Books' else pivot[1] + (.012 if role == 'Rug' else .032)
        center = [pivot[0] + outer + u, pivot[2] + v]
        pos = api.static_props.fit(model, center, ground, rotation, scale, api)
        actor = tag + role
        piece = place(scene, actor, f'{tag}/Display/{role}/{i}', pos, rotation, scale, used, srts, api)
        bounds = api.market_groups.bounds(model, rotation, scale, pos, api)
        if role == 'Cupboard':
            cupboard_top = bounds['max'][1]
        prop = props[role]
        placed.append(dict(piece, role=role, actor=actor, bounds=bounds, source_scene=prop['source_scene'],
                           source_hash=prop['source_hash'], shapes=prop['shapes']))
    return placed


def compile_assets():
    import zstandard as zstd
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path, help='Stock furnishings file (.bfres or .bfres.zs)')
    parser.add_argument('--market', action='store_true', help="Extract the furnishings from Madame's house")
    parser.add_argument('--dict-pack', type=Path, help='Stock ZsDic.pack.zs for dictionary-compressed assets')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    stock = args.model.read_bytes()
    if not stock.startswith(b'FRES'):
        if args.dict_pack:
            import build_row as api
            stock, _ = api.zsmod.unzs(stock, api.zsmod.dicts_by_id(args.dict_pack))
        else:
            stock = zstd.ZstdDecompressor().decompress(stock)
    out = args.out or (MARKET_ASSETS if args.market else ASSETS)
    extract(stock, out, market=args.market)


def extract(stock, out, *, market=False):
    import zstandard as zstd

    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for role in (MARKET_CUTS if market else CUTS):
        asset, manifest[role] = crop_model(stock, role, market=market)
        (out / f'{role}.bfres.zs').write_bytes(zstd.ZstdCompressor(level=10).compress(asset))
    (out / 'models.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    compile_assets()
