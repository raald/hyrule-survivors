"""The old burial walk between the Mansion Garden gate and Duality Ash Peak."""

import math
import random

import community_hall as hall
import hike_forest
import hike_layout as layout
import mountain_book as book
import mountain_glow as glow
import snow_bank
import stone_passage as stone
from lake_details import place_points, point_template

GATE = stone.Portal(10.0, 51.765, 168.0, -math.pi / 2, stone.PASS.scale)
TOMB = 'Obj_Tombstone_A_01'
MARKER = 'BurntMountain_GraveMarker'
TREE = 'Land_Graveyard_Tree_A_02'
FENCE = 'Land_Graveyard_Fence_A_01'
# Base offset and full dimensions in the donor frame. Only the trunk
# blocks movement. The long axis of the native railing is local Z.
BLOCKERS = {
    TREE: ((0.0, -0.22, 0.0), (0.62, 2.85, 0.62)),
    FENCE: ((0.0, -0.18, -0.03), (0.38, 1.53, 11.22)),
}


class Procession(layout.Piece):
    @property
    def name(self):
        return 'BurntMountain_' + layout.NAMES[self.style] + ('Bend' if self.turn else 'Walk')


class Verge(snow_bank.Shelf):
    inside = 1
    springs = False

    def bank(self, d, side, rng):
        points = super().bank(d, side, rng)
        if side > 0 and self.index_on_path == 0:
            # Leave a level landing for the slider and its pull lane.
            for i, x in ((2, 4.25), (3, 5.75)):
                points[i] = (x, 0.0, 4 - d if d not in (3, 5) else 0.75 * (4 - d))
        if side > 0 and self.index_on_path == 1 and d == 0:
            points[2:4] = [(4.25, 0.0, 4.0), (5.75, 0.0, 4.0)]
        return points

    def ground_panel(self, d, col, cell, uv):
        if self.index_on_path or col != 7 or d not in (3, 4):
            return super().ground_panel(d, col, cell, uv)

        # Replace the two panels *under* the stone. A dark floor and four
        # battered sides, including a walk-out ramp toward the path. No warp.
        def lower(x, y, z):
            return (4.8125 if x < 5 else 5.625, -0.4375, z * 5 / 6)

        foot = [lower(*p) for p in cell]
        self.mesh.quad(*foot, None, uv=[(128 + 0.58 * (u - 128), v) for u, v in uv])
        self.banks.append(foot)
        for i, p in enumerate(cell):
            j = (i + 1) % 4
            if p[2] == cell[j][2] == 0.0:
                continue
            face = [p, cell[j], foot[j], foot[i]]
            self.mesh.quad(*face, None, uv=((268, 36), (346, 36), (346, 85), (268, 85)))
            self.cells.append(face)

    def stone(self, x, d, w, depth, h, detail):
        if not self.index_on_path and x > 0 and not detail:
            return
        super().stone(x, d, w, depth, h, detail)


def cemetery(put, stamps, sections, maps, tables, resource, raw, scene_path, api):
    from burnt_mountain import AREA
    from island_hut import LAMP
    from lake_cucco_companion import check_prop

    donors = {}
    for layer in ('Static', 'Dynamic'):
        path = scene_path('Graveyard_Adult', layer)
        for actor in api.byml.loads(raw(path))['Actors']:
            donors.setdefault(actor['Gyaml'], (path, actor))
    sources, lights = {}, {}
    rng = random.Random(1861)

    def site(i, d, offset, radius=0.0):
        stamp = stamps[i]
        section = sections[stamp.piece]
        x, y, z = section.bank_point(d, offset)
        if radius:
            y = hike_forest.footing(section, (x, y, z), radius)
        return stamp.world((x, y, z))

    def native(name, pos, size=1.0, yaw=0.0, *, tilt=0.0, roll=0.0):
        path, donor = donors[name]
        if name not in sources:
            pack = api.zstool.Sarc(raw(f'Pack/Actor/{name}.pack.zs'))
            shapes = [k for k in pack.names() if k.startswith('Phive/ShapeParam/') and '__Physical.' in k]
            sources[name] = dict(
                source_actor=name,
                source_scene=path,
                source_hash=int(donor['Hash']),
                collision_shape=next((k for k in shapes if '/' + name + '__' in k), None),
            )
        angles = (tilt, yaw, roll)
        item = put(name, pos, (size,) * 3, angles, moving=True)
        if name in BLOCKERS:
            offset, dims = BLOCKERS[name]
            base = api.local_offset(pos, angles, [v * size for v in offset])
            # Native player blockers are four-metre boxes, pivoted at the foot.
            put(hall.PLAYER_BARRIER, base, [v * size / 4 for v in dims], angles, moving=True)
        return item

    # Preserve the physical stone, dropping the Graveyard signboard and
    # its message routing. Only the lit bend marker gets a new Check.
    output, marker = api.static_props.make(
        MARKER,
        glow.MARKER,
        glow.MARKER + '__Physical',
        tables,
        resource,
        raw,
        api,
        instance_headroom=128 * 1024,
        radii=dict(calc=95.0, display=155.0, load=185.0),
    )
    maps.update(output)
    path, donor = donors[glow.MARKER]
    sources[MARKER] = dict(marker, source_scene=path, source_hash=int(donor['Hash']))

    pack, sources[book.VERSE], _ = check_prop(
        book.VERSE, glow.MARKER, path, int(donor['Hash']), 3.0, tables, resource, raw, api
    )
    maps[f'Pack/Actor/{book.VERSE}.pack.zs'] = pack

    # Face the path. This is the normal grab-and-slide tomb, with no grave
    # management actor, treasure, map event, or royal tomb flags attached.
    tomb = native(TOMB, [6.0, 51.625, 163.0])
    # Broken lengths of railing flank small family plots. The middle of
    # the bend and the entrances stay open. Follow the grade of each span.
    for i, side, d, scale in (
        (0, -1, 4, 0.63),
        (1, 1, 4, 0.5),
        (2, -1, 4, 0.48),
        (3, 1, 4, 0.52),
        (5, -1, 4, 0.55),
        (6, 1, 4, 0.55),
    ):
        pos = site(i, d, side * 6.28)
        pos[1] -= 0.16
        pitch = math.atan((site(i, d + 3, side * 6.28)[1] - site(i, d - 3, side * 6.28)[1]) / 6.0)
        native(FENCE, pos, scale, stamps[i].rotation[1], tilt=pitch)

    for i, d, side, tilt in (
        (0, 3, -1, 0.12),
        (0, 6, -1, -0.07),
        (1, 4, 1, -0.2),
        (2, 4, -1, 0.24),
        (3, 2, 1, -0.05),
        (3, 5, 1, 0.09),
        (4, 4, -1, -0.21),
        (5, 4, -1, 0.13),
        (6, 4, 1, -0.19),
    ):
        pos = site(i, d, side * 5.15, 0.55)
        pos[1] -= 0.08
        yaw = stamps[i].rotation[1] - side * math.pi / 2 + rng.uniform(-0.24, 0.24)
        roll = rng.uniform(-0.18, 0.18)
        if i == 4:
            # At the midpoint of the right turn, face back across the path.
            verse = put(book.VERSE, pos, (0.62,) * 3, (tilt, yaw - math.pi / 4, roll), moving=True)
        else:
            put(MARKER, pos, (0.62,) * 3, (tilt, yaw, roll))
    for i, d, side in (
        (0, 6, -1),
        (1, 2, -1),
        (1, 5, 1),
        (2, 6, -1),
        (3, 2, -1),
        (4, 1, -1),
        (4, 5, -1),
        (5, 3, -1),
        (6, 4, 1),
        (6, 6, -1),
    ):
        pos = site(i, d, side * 6.92, 0.48)
        pos[1] -= 0.11
        native(TREE, pos, rng.uniform(0.72, 1.08), rng.uniform(-math.pi, math.pi))
    for i in range(7):
        for side in (-1, 1):
            if side > 0 and i in (0, 4):
                continue
            for d in (1, 2, 4, 5, 6, 7):
                pos = site(i, d, side * rng.uniform(3.9, 6.52))
                pos[1] -= 0.08
                native(
                    'Land_Graveyard_Plants_A_' + rng.choice(('08', '09', '09', '10')),
                    pos,
                    rng.uniform(0.67, 1.1),
                    rng.uniform(-math.pi, math.pi),
                )
    for n, (i, d, offset, tone) in enumerate(
        (
            (0, 4, 4.0, 'Shade'),
            (1, 3, -3.9, 'Silver'),
            (2, 6, 3.8, 'Dusk'),
            (4, 4, -4.5, 'Shade'),
            (5, 4, 4.0, 'Silver'),
            (7, 2, -3.8, 'Dusk'),
        )
    ):
        x, y, z = site(i, d, offset)
        glow.light(lights, tone, f'{AREA}/Procession/{n}', [x, y + 0.91, z])
        if n in (1, 3, 4):
            native('EftLoc_Graveyard_Fog_00', [x, y + 0.05, z], 0.37)
    x, y, z = site(4, 4, 3.65)
    glow.light(lights, 'Silver', f'{AREA}/InsideBend', [x, y + 1.32, z])
    # Keep the bend light beside its grave. On the final straight, set
    # the lantern and its light beyond the projecting side of the outcrop.
    for i, d, offset in ((0, 6, 4.35), (3, 6, 4.15), (6, 2, -4.5)):
        x, y, z = site(i, d, offset)
        put(LAMP, (x, y - 0.05, z), (1.85,) * 3, moving=True)
        glow.light(lights, 'Hearth', f'{AREA}/Votive/{i}', [x, y + 0.54, z])

    path = api.LIGHT_SCENE.format(AREA)
    scene = api.byml.loads(maps[path])
    place_points(scene, glow.profiles(lights, maps, resource, api), point_template(raw, api), raw, api)
    maps[path] = api.byml.dumps(scene)
    resource.need(path, len(maps[path]) + 65536)
    return dict(sources=sources, tomb=tomb, lights=lights, inscription=verse)


def ridge(put, tables, api):
    """Frame the graveyard gate and the outer arc with closed basalt masses."""
    catalog = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    name = 'BurntMountain_RangeCore'
    row = catalog[name]
    for x, z, w, h, d, yaw in (
        (34, 168, 38, 72, 49, 0.0),
        (26, 147, 25, 48, 29, -0.16),
        (27, 186, 26, 43, 35, 0.18),
        (0, 193, 34, 41, 20, -0.26),
        (-23, 195, 37, 62, 20, 0.14),
        (-48, 182, 21, 49, 28, 0.32),
        (-56, 159, 23, 36, 39, -0.27),
        (-9, 149, 18, 29, 13, 0.1),
    ):
        size = [v / (row['ModelAabbMax'][k] - row['ModelAabbMin'][k]) for v, k in zip((w, h, d), 'XYZ')]
        angles = (0.0, yaw, 0.0)
        put(name, api.static_props.fit(row, (x, z), 37.0, angles, size, api), size, angles)
