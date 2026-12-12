"""Hang guard-room cutouts and fit solid weapon racks in the private castle."""
import argparse
import json
import math
from pathlib import Path

from castle_impa import crop_static_prop, prepare_extracted
import community_hall as hall
from lake_details import place


TAG = 'HyruleCastle_Inside_Armory'
SOURCE = 'Land_HrlCity_PotsRoom'
SOURCE_SCENE = 'Banc/Market/Market_Child_Dynamic.bcett.byml.zs'
SOURCE_HASH = 158984422747356183
ASSETS = Path(__file__).with_name('assets') / 'castle-armory'
CUTS = {
    'Shield': ((5, (-.77, 1.52, -6.63), (-.58, 2.48, -5.66)),),
    'Rack': ((6, (-11.07, -.005, -1.285), (-10.55, 1.79, .124)),
             (5, (-11.21, .16, -1.38), (-10.85, 3.30, .036))),
    'WallRack': ((19, None, None),
                 (5, (-8.39, 1.795, 1.685), (-4.92, 2.51, 1.81))),
}
# In the stock guard room the shield faces -X. The rack on the opposite
# wall faces +X. Turn these native directions into the chosen wall normal.
FRONT_YAW = {'Shield': -math.pi / 2, 'Rack': math.pi / 2, 'WallRack': math.pi, 'BazaarIronDisplay': 0.}
PACK_ACTORS = tuple(TAG + role for role in CUTS)
GAP = .168


def add(static, plan, gallery, used, srts, maps, tables, resource, raw, api, *, corridor_models, corridor_assets):
    models, assets = prepare_extracted(maps, tables, resource, raw, api, TAG, SOURCE, SOURCE, SOURCE_SCENE,
                                       SOURCE_HASH, ASSETS, solid_roles={'Rack', 'WallRack'})
    prop_models = models | corridor_models
    prop_assets = assets | corridor_assets
    door_model = next(m for m in tables[api.fmt.ACTORINFO] if m['__RowId'] == hall.TREASURE_SOURCE)
    x, floor, z = plan['origin']
    displays, doors, standing = {}, {}, {}

    def prop(role, label, center, rise, yaw, unit):
        model = prop_models[role]
        rotation, scale = [0., yaw - FRONT_YAW[role], 0.], [unit] * 3
        at = api.static_props.fit(model, center, floor + rise, rotation, scale, api)
        actor = prop_assets[role]['actor']
        item = place(static, actor, f'{TAG}/{label}', at, rotation, scale, used, srts, api)
        return dict(item, role=role, actor=actor, bounds=api.market_groups.bounds(model, rotation, scale, at, api))

    for side, sign in (('West', -1), ('East', 1)):
        # The old door was on the checkerboard-side backing. Use the existing
        # dead-end wall at the other end of the original parquet instead.
        end = gallery['camera_walls']['South' + side]['bounds']
        edge = end['min'][2]
        outer = plan['camera_walls'][f'{side}/TapestryWallBack']['bounds']['max' if sign < 0 else 'min'][0]
        inner = plan['enclosure']['sides'][side]['wood_edge']
        midpoint = (outer + inner) / 2
        doors[side] = []
        for leaf, width, height, depth, air in (('Frame', 1.66, 2.86, .20, .007), ('Leaf', 1.53, 2.77, .14, .086)):
            rot = [0., math.pi, 0.]
            scale = [size / (door_model['ModelAabbMax'][a] - door_model['ModelAabbMin'][a])
                     for a, size in zip('XYZ', (width, height, depth), strict=True)]
            at = api.static_props.fit(door_model, [midpoint, edge - air - depth / 2], floor + .018, rot, scale, api)
            item = place(static, hall.TREASURE_LEAF, f'{TAG}/{side}/DecorativeDoor/{leaf}', at, rot, scale, used, srts, api)
            doors[side].append(dict(item, role=leaf, support='South' + side, actor=hall.TREASURE_LEAF, wall_plane=edge,
                                    corridor_edges=[inner, outer],
                                    bounds=api.market_groups.bounds(door_model, rot, scale, at, api)))

        # The thin custom wall backs this native side wall. Its camera box
        # identifies the run, but the native hull gives the inward stone lip.
        guide = f'{side}/MainOpeningBack'
        frame = plan['camera_walls'][guide]['bounds']
        native = plan['enclosure']['stock_collision']['Physical']['bounds']
        plane = x + native['max' if sign > 0 else 'min'][0]
        low, high = (frame[k][2] for k in ('min', 'max'))
        yaw = -sign * math.pi / 2
        mounts, bench_marks = [], []
        rack_centers = [low + (high - low) * t for t in (.32, .73)]

        def wall_mount(role, label, z_mid, rise, size, group):
            rot = [0., yaw - FRONT_YAW[role], 0.]
            span = api.market_groups.bounds(prop_models[role], rot, [size] * 3, [0.] * 3, api)
            depth = span['max'][0] - span['min'][0]
            mount = prop(role, f'{side}/Wall/{label}', [plane - sign * (GAP + depth / 2), z_mid], rise, yaw, size)
            bounds = mount['bounds']
            if not low <= bounds['min'][2] < bounds['max'][2] <= high:
                raise ValueError(f'Armory piece overhangs its support at {guide}')
            mounts.append(dict(mount, group=group))

        for group, midpoint in enumerate(rack_centers):
            for i, (role, offset, rise, size) in enumerate((('Shield', -1.82, 2.23, .95),
                                                            ('WallRack', 0., 2.34, .72),
                                                            ('Shield', 1.82, 2.23, .95))):
                at = midpoint + offset
                if role == 'Shield':
                    bench_marks.append(at)
                    if (group, i) in ((0, 2), (1, 0)):
                        continue
                wall_mount(role, f'{group}/{i}', at, rise, size, group)
        wall_mount('BazaarIronDisplay', 'CenterShieldTrio', sum(rack_centers) / 2, 2.23, 1.04, 'Center')
        mounts.sort(key=lambda p: p['bounds']['min'][2])
        for first, last in zip(mounts, mounts[1:]):
            if first['bounds']['max'][2] + .10 > last['bounds']['min'][2]:
                raise ValueError(f'Armory wall display at {guide} overlaps')
        displays[side] = dict(support=guide, face_axis=0, face_direction=-sign, plane=plane, mounts=mounts,
                              bench_marks=bench_marks)

        # These are the footed spear stands, not the shallower wall hangers.
        # Keep them toward the ends of the wing foyers, out of the doorway.
        standing[side] = prop('Rack', f'{side}/Standing', [x + sign * 18.9, z - 39.52], .02,
                              -sign * math.pi / 4, .84 * 1.20)
    return dict(assets=assets, displays=displays, standing_racks=standing, doors=doors)


def compile_assets():
    import build_row as api

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model', type=Path)
    p.add_argument('--dict-pack', type=Path)
    args = p.parse_args()
    native = args.model.read_bytes()
    if not native.startswith(b'FRES'):
        dictionaries = api.zsmod.dicts_by_id(args.dict_pack) if args.dict_pack else {}
        native, _ = api.zsmod.unzs(native, dictionaries)
    extract(native)


def extract(native):
    import zstandard as zstd

    ASSETS.mkdir(parents=True, exist_ok=True)
    models = {}
    for role, cuts in CUTS.items():
        data, models[role] = crop_static_prop(native, TAG + role, (SOURCE, 28), cuts)
        (ASSETS / f'{role}.bfres.zs').write_bytes(zstd.ZstdCompressor(level=10).compress(data))
    (ASSETS / 'models.json').write_text(json.dumps(models, indent=2) + '\n')


if __name__ == '__main__':
    compile_assets()
