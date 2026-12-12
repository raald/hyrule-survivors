"""Small, inert Castle Town furnishings for the two castle side corridors."""
import argparse
import json
import math
from pathlib import Path
import struct

from bfres import Fres, SHAPE_SIZE, resdic_build
from castle_impa import prepare_extracted
from lake_details import place


TAG = 'HyruleCastle_Inside_Corridor'
ASSETS = Path(__file__).with_name('assets') / 'castle-corridor-props'
SCENE = 'Banc/Market/Market_Child_Dynamic.bcett.byml.zs'
# Model project, dynamic room actor, scene placement and native FSHP count.
DONORS = {
    'HouseE': ('Land_HrlCity_House_E_Inside', 'Land_HrlCity_House_Inside_E', 2054662232142037544, 52),
    'Medicine': ('Land_HrlCity_ShopMedicine_Inside', 'Land_HrlCity_Shop_Inside_C', 4732946360105644198, 34),
    'Bazaar': ('Land_HrlCity_ShopAnything_Inside', 'Land_HrlCity_Shop_Inside_D', 4728556775002779595, 37),
}
CHAIR = ((-5.31, -3.4, -5.27), (-4.32, -2.02, -4.29))
BANANAS = ((-5.01, -2.44, -6.71), (-4.09, -2.07, -5.87))
SHELF_CONTENTS = ((-3.63, .17, -3.06), (-2.61, 2.45, -.69))
BOTTLE_HUTCH = ((.95, -.07, -8.19), (3.23, 3.16, -6.94))
TEA_TABLE = ((-4.92, -3.42, -4.43), (-3.22, -1.78, -2.71))
WORKTABLE_TOP = ((-3.64, .931, -.11), (-1.06, 1.98, 1.65))
GREENERY = (18, ((-3.43, 1.08, .356), (-2.77, 1.98, .97)))
SHOWROOM_CUTS = {
    'BazaarPolearms': ('Bazaar', ((0, ((4.57, .33, -3.86), (4.84, 3.71, -2.06))),)),
    'BazaarAxeDisplay': ('Bazaar', ((0, ((-4.70, .02, -3.60), (-3.59, 3.50, -2.54))),)),
    'BazaarIronDisplay': ('Bazaar', ((0, ((-4.62, 3.06, -7.33), (-2.34, 3.99, -7.20))),)),
    'ApothecaryHutch': ('Medicine', ((27, BOTTLE_HUTCH),)),
    'ApothecaryWorktable': ('Medicine', ((28, None), (10, ((-3.64, -.04, -.11), (-1.06, .95, 1.65))))),
    'HouseTeaTable': ('HouseE', ((37, None), (38, TEA_TABLE), (3, TEA_TABLE))),
}
CUTS = {
    'CushionedChair': ('HouseE', ((26, CHAIR), (38, CHAIR))),
    'FruitCrateStack': ('HouseE', ((0, None), (9, None), (14, BANANAS), (15, BANANAS),
                                    (20, None), (21, None), (34, None))),
    'ApothecaryShelf': ('Medicine', ((25, None), (8, SHELF_CONTENTS), (9, SHELF_CONTENTS),
                                     (17, SHELF_CONTENTS))),
    'RoundShield': ('Bazaar', ((0, ((2.13, 3.04, -7.33), (3.13, 4.01, -7.16))),)),
    'SupplyCases': ('Bazaar', ((23, None),)),
    'ProvisionBarrel': ('Bazaar', ((1, ((-4.52, .17, -5.87), (-3.52, 1.33, -4.88))),)),
    'ApothecaryStudySet': ('Medicine', tuple((i, WORKTABLE_TOP) for i in (5, 6, 8, 17, 18))),
    # The tall vase and its own foliage share draw calls with a smaller vase
    # and loose herbs on the same table. Keep the two matching regions only.
    'ApothecaryFlowerVase': ('Medicine', (
        (6, ((-3.34, .94, .429), (-2.98, 1.52, .78))),
        GREENERY,
    )),
    # Keep the stems and leaves without lifting a second rim out of the soil.
    'ApothecaryGreenery': ('Medicine', (GREENERY,)),
    # The clay floor pot between the stocked shelf and the tall woven
    # basket. The red blooms seen in the shop are not in this room mesh.
    'ApothecaryFloorPlanter': ('Medicine', ((6, ((2.58, -.04, -.43), (3.54, .83, .53))),)),
    # Native floor jar with its wooden lid and the fittings atop that lid.
    'ApothecaryBulkJar': ('Medicine', ((17, ((2.79, -.04, -5.04), (3.99, 1.28, -3.849))),)),
    # Tall glazed jar from the bay counter, including its little stopper.
    'ApothecaryGlazedJar': ('Medicine', ((17, ((2.654, .98, 1.88), (3.17, 2.02, 2.40))),)),
} | SHOWROOM_CUTS
UNPLACED_ROLES = {'BazaarPolearms', 'ApothecaryHutch', 'HouseTeaTable', 'ApothecaryFlowerVase'}
INSTALLED_ROLES = CUTS.keys() - UNPLACED_ROLES
PACK_ACTORS = tuple(TAG + role for role in CUTS if role in INSTALLED_ROLES)
SOLID_ROLES = INSTALLED_ROLES - {'RoundShield', 'BazaarIronDisplay', 'ApothecaryStudySet', 'ApothecaryGreenery'}
# Layout rows store role, label, metres before the end door, wall inset to
# the closest edge, yaw, uniform scale, and rise above the corridor floor.
AISLE_WIDTH = 2.55
DOOR_CLEARANCE = 2.15


def donor_path(project):
    return f'Model/{project}.{project}.bfres.zs'


def compact_cut(raw, name, project, shape_count, cuts):
    """Retain native materials, but pack only the selected vertices and triangles.

    These rigid v10 room models have one interleaved buffer per shape. Keep
    the stock metadata and skin, and rebuild the shape/vertex arrays using
    native record layouts. Unused room geometry never enters the GPU pool.
    """
    f = Fres(raw)
    model = f.model()
    if (f.version, model.name, model.shape_count, len(model.bones)) != (0x000A0400, project, shape_count, 1):
        raise ValueError(f'Unexpected model layout for {project}')
    gpu = f.sections[1]['pos']
    pool = f.sections[4]['pos']
    gpu_info = f.u64(0xb0)
    old_rlt = f.rlt_off
    pointers = list(f.pointers())
    if (f.u64(gpu_info + 8) != gpu or f.u32(gpu_info + 4) != pool - gpu
            or f.sections[2]['pos'] + f.sections[2]['size'] != pool
            or any(slot >= gpu or (gpu <= f.u64(slot) < pool and (section, slot) != (1, gpu_info + 8))
                   for section, slot in pointers)):
        raise ValueError(f'Unexpected relocation layout for {project}')

    def aligned(buffer, alignment):
        buffer.extend(bytes(-len(buffer) % alignment))
        return len(buffer)

    indices, vertices = bytearray(), bytearray()
    moved = []
    position_records = []
    for i, (shape_index, region) in enumerate(cuts):
        shape = model.shapes[shape_index]
        vtx, mesh = (f.u64(shape.off + offset) for offset in (0x10, 0x18))
        stride = f.u32(f.u64(vtx + 0x38))
        attr = f.u64(vtx + 8)
        fmt, _, offset, buffer_index = struct.unpack_from('<HHHH', raw, attr + 8)
        layout = {0x1805: '<3f', 0x1505: '<3e'}.get(fmt)
        size_at = f.u64(vtx + 0x30)
        vcount = f.u32(vtx + 0x50)
        start = gpu + f.u32(vtx + 0x48)
        icount = f.u32(mesh + 0x2c)
        width = {1: 'H', 2: 'I'}.get(f.u32(mesh + 0x28))
        if (shape.weights or raw[vtx + 0x4d] != 1 or f.string(f.u64(attr)) != '_p0'
                or not layout or buffer_index or f.u32(size_at) != stride * vcount
                or not width or f.u32(mesh + 0x24) != 3 or f.u32(mesh + 0x30) or icount % 3):
            raise ValueError(f'Unsupported rigid mesh {shape.name}')
        source_indices = struct.unpack_from(f'<{icount}{width}', raw, gpu + f.u32(mesh + 0x20))
        pts = {v: struct.unpack_from(layout, raw, start + stride * v + offset) for v in set(source_indices)}
        allowed = set(pts) if region is None else {
            v for v, pt in pts.items() if all(a <= p <= b for a, p, b in zip(region[0], pt, region[1], strict=True))
        }
        kept = [v for tri in zip(source_indices[::3], source_indices[1::3], source_indices[2::3], strict=True)
                if all(v in allowed for v in tri) for v in tri]
        if not kept:
            raise ValueError(f'Empty extraction {name}/{shape.name}')
        selected = sorted(set(kept))
        if len(selected) > 65536:
            raise ValueError(f'Too many corridor-prop vertices in {shape.name}')
        remap = {v: j for j, v in enumerate(selected)}
        vb_offset = aligned(vertices, 0x100)
        for v in selected:
            at = start + stride * v
            vertices.extend(raw[at:at + stride])
        ib_offset = aligned(indices, 0x100)
        indices.extend(struct.pack(f'<{len(kept)}H', *(remap[v] for v in kept)))
        position_records.extend(pts[v] for v in selected)
        moved.append((shape, vtx, mesh, size_at, stride, vb_offset, len(selected), ib_offset, len(kept)))

    index_size = aligned(indices, 0x100)
    new_pool = (gpu + index_size + len(vertices) + 0xfff) & ~0xfff
    f.data = f.data[:gpu] + indices + vertices + bytes(new_pool - gpu - index_size - len(vertices)) + f.data[pool:old_rlt]
    f.rlt_off = len(f.data)
    sec1, sec2, sec3, sec4, sec5 = f.sections[1:]
    sec1['size'] = index_size
    sec2.update(pos=gpu + index_size, size=new_pool - gpu - index_size)
    sec3['pos'] = sec4['pos'] = new_pool
    sec5['pos'] = f.rlt_off
    d = f.data
    struct.pack_into('<I', d, gpu_info + 4, new_pool - gpu)
    for section, slot in pointers:
        target = f.u64(slot)
        if target >= pool:
            struct.pack_into('<Q', d, slot, new_pool + target - pool)

    def transfer_reloc(old, size, new):
        for section, slot in pointers:
            if old <= slot < old + size:
                f.sections[section]['entries'].append([new + slot - old, 1, 1, 0])

    fvtx_size = 0x58
    arr_vtx = f.alloc(bytes(fvtx_size * len(moved)))
    arr_shape = f.alloc(bytes(SHAPE_SIZE * len(moved)))
    shape_names, strings = [], [f.u64(f.u64(model.off + 0x30) + 16)]
    for i, (shape, vtx, mesh, size_at, stride, vb, vc, ib, ic) in enumerate(moved):
        # Patch the native descriptors of the referenced index / vertex
        # slices. All other attributes, material and sampler data are kept.
        struct.pack_into('<I', d, size_at, stride * vc)
        struct.pack_into('<I', d, f.u64(mesh + 0x18), 2 * ic)
        struct.pack_into('<II', d, f.u64(mesh), 0, ic)
        struct.pack_into('<I', d, mesh + 0x20, ib)
        struct.pack_into('<II', d, mesh + 0x28, 1, ic)
        struct.pack_into('<H', d, mesh + 0x34, 1)
        vo, so = arr_vtx + i * fvtx_size, arr_shape + i * SHAPE_SIZE
        vr, sr = bytearray(d[vtx:vtx + fvtx_size]), bytearray(d[shape.off:shape.off + SHAPE_SIZE])
        struct.pack_into('<I', vr, 0x48, index_size + vb)
        struct.pack_into('<I', vr, 0x50, vc)
        struct.pack_into('<Q', sr, 0x10, vo)
        struct.pack_into('<H', sr, 0x50, i)
        struct.pack_into('<H', sr, 0x56, i)
        sr[0x5b] = 1
        f.new[vo - f.rlt_off:vo - f.rlt_off + fvtx_size] = vr
        f.new[so - f.rlt_off:so - f.rlt_off + SHAPE_SIZE] = sr
        transfer_reloc(vtx, fvtx_size, vo)
        transfer_reloc(shape.off, SHAPE_SIZE, so)
        shape_names.append(shape.name)
        strings.append(f.u64(shape.off + 8))

    dictionary = resdic_build([label.encode() for label in shape_names])
    dic = f.alloc(struct.pack('<Ii', 0, len(shape_names)) + b''.join(
        struct.pack('<iHHQ', *node, offset) for node, offset in zip(dictionary, strings, strict=True)))
    f.add_reloc(dic + 16, len(strings), 1, 1)
    f.rename_model(name)
    struct.pack_into('<QQQ', d, model.off + 0x20, arr_vtx, arr_shape, dic)
    struct.pack_into('<HH', d, model.off + 0x68, len(moved), len(moved))
    output = f.build()
    parsed = Fres(output).model()
    if parsed.name != name or [s.name for s in parsed.shapes] != shape_names or len(output) >= len(raw):
        raise ValueError(f'Corridor prop failed verification: {name}')
    bounds = {edge: [op(values) for values in zip(*position_records)] for edge, op in (('min', min), ('max', max))}
    return output, dict(bounds=bounds, shapes=shape_names, source=project, source_bytes=len(raw))


def compile_assets(romfs):
    import build_row as api
    import zstandard as zstd

    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    ASSETS.mkdir(parents=True, exist_ok=True)
    for donor, (project, _, _, count) in DONORS.items():
        native, _ = api.zsmod.unzs((romfs / donor_path(project)).read_bytes(), dictionaries)
        dest = ASSETS / donor
        dest.mkdir(exist_ok=True)
        models = {}
        for role, (source_donor, cuts) in CUTS.items():
            if source_donor == donor:
                data, models[role] = compact_cut(native, TAG + role, project, count, cuts)
                (dest / f'{role}.bfres.zs').write_bytes(zstd.ZstdCompressor(level=10).compress(data))
        (dest / 'models.json').write_text(json.dumps(models, indent=2) + '\n')


def prepare(maps, tables, resource, raw, api):
    models, data = {}, {}
    for donor, (project, actor, marker, _) in DONORS.items():
        rows, assets = prepare_extracted(maps, tables, resource, raw, api, TAG, actor, project, SCENE, marker,
                                         ASSETS / donor, roles=INSTALLED_ROLES, solid_roles=SOLID_ROLES)
        models.update(rows)
        data.update(assets)
    return models, data


def add(static, plan, gallery, armory, layout, used, srts, models, data, api):
    ground = plan['origin'][1]
    result = {}
    for side, sign in (('West', -1), ('East', 1)):
        door = armory['doors'][side][0]
        inner, outer = door['corridor_edges']
        end = door['wall_plane']
        floor_group = gallery['floors']['Left' if side == 'West' else 'Right']
        floor_start = min(rec['bounds']['min'][2] for rec in floor_group)
        entries = []
        for role, label, from_end, inset, yaw, scale_xyz, rise in layout[side.lower()]:
            if inset <= 0. or scale_xyz <= 0. or rise < 0.:
                raise ValueError(f'Invalid fitting for {side} corridor prop {label}')
            model = models[role]
            rotation, scale = [0., math.radians(yaw), 0.], [scale_xyz] * 3
            relative = api.market_groups.bounds(model, rotation, scale, [0.] * 3, api)
            depth = relative['max'][0] - relative['min'][0]
            x = outer - sign * (inset + depth / 2)
            xyz = api.static_props.fit(model, [x, end - from_end], ground + .013 + rise, rotation, scale, api)
            bounds = api.market_groups.bounds(model, rotation, scale, xyz, api)
            lo, hi = bounds['min'], bounds['max']
            free_width = sign * ((lo[0] if sign > 0 else hi[0]) - inner)
            if free_width < AISLE_WIDTH or hi[2] > end - DOOR_CLEARANCE or lo[2] < floor_start:
                raise ValueError(f'Prop {label} crowds the {side} castle corridor')
            if any(all(lo[i] < p['bounds']['max'][i] + .06 and hi[i] > p['bounds']['min'][i] - .06
                       for i in range(3)) for p in entries):
                raise ValueError(f'Prop {label} overlaps another display in {side} corridor')
            actor = TAG + role
            piece = place(static, actor, f'{TAG}/{side}/{label}', xyz, rotation, scale, used, srts, api)
            report = dict(piece, label=label, role=role, side=side, bounds=bounds, aisle_width=free_width,
                          model_source=donor_path(DONORS[CUTS[role][0]][0]), **data[role])
            entries.append(report)
        result[side] = entries
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, default=Path('lookup-src/romfs'))
    compile_assets(parser.parse_args().romfs)
