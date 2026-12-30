"""Between the trails, and on the two wooded horizons of The Hike."""

import itertools
import math
import random

import dusk_masonry
import dusk_ruins
import hike_finish
import hike_forest
import snow_crags
import snow_models
from lake_details import place

GREEN = 'TheHike_Eastern_Forest_High_Range_Alb'
# The open pockets between the hollow and the two longer loops. Leave
# clear sight lines between the paired knolls toward the other routes.
GROVES = (
    (-16.0, -20.0, 1.07, 1.70, 0.4),
    (-16.0, -36.0, 0.94, 1.85, 2.7),
    (12.0, -18.0, 0.58, 1.35, 1.3),
    (16.0, -34.0, 1.04, 1.72, 2.3),
    (27.0, -37.0, 0.87, 1.34, -0.6),
)
WALLS = ((0, -1.65), (1, 1.32), (3, 1.83), (4, -0.35))


def meadow(x, z, height):
    """Level the soil under the turf, stopping short of every trail bank."""
    if -24 <= x <= -8 and -44 <= z <= -12:
        return 105.0
    if 8 <= x <= 16 and -44 <= z <= -12 or 16 < x <= 32 and -44 <= z <= -28:
        return 104.0
    return height


def green_range():
    """Sunlit fern ridges, dark spruce-filled gullies and exposed slate."""
    noise = snow_models.noise_field(random.Random(148))

    def sample(i, j):
        ridge = noise(0.029 * i, 0.009 * j)
        fold = noise(0.071 * i + 1.7 * ridge, 0.022 * j)
        canopy = noise(0.26 * i, 0.16 * j)
        slate = max(0.0, min(1.0, 0.42 + fold + 0.45 * ridge - j / 156))
        tone = 18 * ridge + 14 * fold + 13 * canopy - 19 * j / 512
        return hike_finish.rgb(v + tone for v in (61 + 42 * slate, 98 + 13 * slate, 57 + 44 * slate))

    return [[sample(i, j) for i in range(512)] for j in range(512)]


def ridge(north):
    """Two connected slopes per skyline, viewed from the positive local Z side."""
    mesh = snow_models.Mesh()
    # The rear range has a higher, more broken crest. Fold the ridge
    # toward and away from the trail rather than repeating one peak.
    noise = snow_models.noise_field(random.Random(461 if north else 112))
    if north:
        profiles = (
            (32, 57, 38, 77, 43, 59, 48, 71, 36, 55, 34, 41, 20),
            (38, 27, 42, 21, 30, 18, 40, 28, 34, 23, 37, 29, 17),
        )
    else:
        profiles = (
            (27, 43, 30, 46, 24, 49, 32, 55, 38, 44, 31, 34, 19),
            (22, 19, 30, 14, 24, 15, 28, 18, 15, 26, 17, 20, 12),
        )
    for layer, heights in enumerate(profiles):
        rows = []
        steps = 96
        for j in range(13):
            row = []
            t = j / 12
            for i in range(steps + 1):
                f = min(i // 8, 11)
                u = (i - f * 8) / 8
                if not north:
                    u = u * u * (3 - 2 * u)
                peak = heights[f] * (1 - u) + heights[f + 1] * u
                fold = noise(i * 0.30, t * 2 + layer * 7)
                spur = noise(i * 0.065, t * 3 + layer * 11)
                rough = noise(i * 0.72, t * 9 + layer * 14)
                x = (i - 48) * (2.55 if north else 2.26) + 1.8 * spur
                # Both feet extend into the forest floor. Overlapping
                # spurs and saddles break up the line between layers.
                z = 46 + 30 * layer - t * (62 - 13 * layer) + 9 * spur + 6 * fold + 2 * rough
                y = -24 + t * (peak + 24) + t * (4 * fold + (2.4 if north else 1.75) * rough)
                tex = (
                    8 + 31 * abs(i % 32 - 16),
                    8 + (1.0 - t) * (286 if north else 492),
                )
                row.append(((x, y, z), tex))
            rows.append(row)
        for low, high in itertools.pairwise(rows):
            for i in range(steps):
                points, uv = zip(low[i], low[i + 1], high[i + 1], high[i])
                mesh.quad(*points, None, uv=uv)
    # Share surface normals across the reflected strips.
    normals = {}
    for p, n, *_ in mesh.vertices:
        normals.setdefault(p, []).append(n)
    mesh.vertices = [
        (p, snow_models.rigid.unit(tuple(map(sum, zip(*normals[p])))), t, flip, uv)
        for p, _, t, flip, uv in mesh.vertices
    ]
    return mesh


def horizons(put, models, tables, maps, resource, raw, api):
    ranges = {}
    for side, pos, yaw, atlas, painter in (
        ('North', (50.0, 100.0, -178.0), 0.0, snow_crags.ATLAS, snow_crags.paint),
        ('East', (131.0, 100.0, -46.0), -math.pi / 2, GREEN, green_range),
    ):
        name = f'TheHike_{side}Range'
        info = snow_models.install(
            name,
            ridge(side == 'North'),
            [],
            maps,
            tables,
            resource,
            raw,
            api,
            far=True,
            atlas=atlas,
            painter=painter,
        )
        maps[info['model']] = hike_finish.opaque_terrain(maps[info['model']])
        item = put(name, pos, (1.0,) * 3, (0.0, yaw, 0.0))
        models[name] = dict(
            info,
            style=side + 'Range',
            normal_map=snow_models.rigid.finish.MATTE,
            placements=[item],
        )
        ranges[side.lower()] = item
    return ranges


def height_on(triangles, x, z):
    """Vertical hit on an exact triangle, including the uneven rim of a knoll."""
    for (a, y, b), (c, h, d), (e, k, f) in triangles:
        det = (c - a) * (f - b) - (e - a) * (d - b)
        if abs(det) < 1e-8:
            continue
        u = ((x - a) * (f - b) - (z - b) * (e - a)) / det
        v = ((z - b) * (c - a) - (x - a) * (d - b)) / det
        if min(u, v, 1 - u - v) >= -1e-6:
            return y + u * (h - y) + v * (k - y)
    return -math.inf


def groves(put, trees, api):
    # Reuse the same Dusk Island hill mesh and the physical, stair-ended
    # version of its short carved wall from the pass.
    _, cells = dusk_masonry.landform(False)
    hills, walls, forest = [], [], []
    for x, z, width, rise, yaw in GROVES:
        pos = [x, meadow(x, z, 0.0) - 0.06, z]
        size = [width, rise, width]
        hills.append(put(dusk_masonry.KNOLL, pos, size, (0.0, yaw, 0.0)))
        forest.append(
            [
                [
                    api.local_offset(pos, [0.0, yaw, 0.0], [v * s for v, s in zip(point, size)])
                    for point in tri
                ]
                for tri in cells
            ]
        )

    for index, yaw in WALLS:
        x, z, *_ = GROVES[index]
        # Sink the deep foundation of the remnant in the crest. Keep
        # the rose on the short course facing the nearest loop.
        walls.append(
            put(
                dusk_ruins.MARKER,
                (x, height_on(forest[index], x, z) - 0.13, z),
                (1.04,) * 3,
                (0.0, yaw, 0.0),
            )
        )

    def ground(x, z):
        y = meadow(x, z, -math.inf)
        for (u, v, *_), hill in zip(GROVES, forest):
            if abs(x - u) < 8 and abs(z - v) < 8:
                y = max(y, height_on(hill, x, z))
        return y

    rng = random.Random(1992)
    for x0, x1, z0, z1, count in (
        (-23, -9, -43, -13, 28),
        (9, 15, -26, -13, 7),
        (9, 31, -43, -29, 24),
    ):
        accepted = 0
        for _ in range(450):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if any(math.dist((x, z), t['position'][::2]) < 3.12 for t in trees):
                continue
            if any(math.dist((x, z), wall['position'][::2]) < 4.2 for wall in walls):
                continue
            actor = rng.choice(
                (
                    hike_forest.FIELD,
                    hike_forest.KOKIRI,
                    hike_forest.LAKE,
                    hike_forest.YOUNG,
                )
            )
            scale = rng.uniform(0.87, 1.26)
            radius = hike_forest.ROOT_RADIUS[actor] * scale
            y = min(
                ground(
                    x + radius * math.cos(i * math.tau / 24),
                    z + radius * math.sin(i * math.tau / 24),
                )
                for i in range(24)
            )
            if not math.isfinite(y):
                continue
            item = put(
                actor,
                (x, min(y, ground(x, z)) - 0.18, z),
                (scale,) * 3,
                (0.0, rng.uniform(-math.pi, math.pi), 0.0),
                tree=True,
            )
            trees.append(item)
            accepted += 1
            if accepted == count:
                break
    return {'hills': hills, 'walls': walls}


def snowdrifts(put, stamps, sections, tables, api, *, frame_arch=False):
    """Lean Snow Peak's small solid drifts into three increasingly snowy banks."""
    catalog = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    deposits = (
        ((2, -4.35, 19, 0.43), (6, 4.2, 19, 0.59)),
        (
            (2, -4.2, 17, 0.39),
            (3, 4.25, 19, 0.70),
            (6, -4.1, 19, 0.72),
            (6, 4.45, 17, 0.43),
        ),
        (
            (3, 4.35, 19, 0.76) if frame_arch else (2, 4.25, 19, 0.82),
            (2, -4.0, 18, 0.35) if frame_arch else (2, -4.3, 18, 0.40),
            (5, -4.2, 17, 0.47),
            (5, 4.27, 19, 0.84),
            (7, -3.85, 19, 0.57),
        ),
    )
    drifts = []
    descent = [s for s in stamps if s.piece.winter]
    for stamp, sites in zip(descent, deposits, strict=True):
        section = sections[stamp.piece]
        for station, offset, variant, scale in sites:
            name = 'SnowMountain_Drift' + str(variant)
            bank = catalog[name]
            x, y, z = section.bank_point(station, offset)
            w, d = [scale * max(abs(bank['ModelAabbMin'][k]), bank['ModelAabbMax'][k]) for k in 'XZ']
            slope = (section.surface(x + w, z) - section.surface(x - w, z)) / (2 * w)
            grade = (section.surface(x, z + d) - section.surface(x, z - d)) / (2 * d)
            roll = math.atan(slope)
            tilt = [-math.atan(grade * math.cos(roll)), 0.0, roll]
            # Bury the downhill edge too. Avoid balancing the centre of
            # the mound on an abrupt change of slope.
            for i in range(24):
                angle = math.tau * i / 24
                u, v, q = api.local_offset(
                    [0.0, 0.0, 0.0],
                    tilt,
                    [w * math.cos(angle), 0.0, d * math.sin(angle)],
                )
                y = min(y, section.surface(x + u, z + q) - v)
            drifts.append(put(name, stamp.world((x, y - 0.10 * scale, z)), (scale,) * 3, tilt))
    return drifts


def winter(put, stamps, sections, static, tables, api):
    drifts = snowdrifts(put, stamps, sections, tables, api)
    # The retained snow effect follows the camera inside its local volume.
    # Limit it to the last part of the descent, beyond the four-way fork.
    effect = put('SnowMountain_CameraSnow', (0.0, 105.0, -81.0), (28.0, 28.0, 34.0))
    weather = static['Actors'][-1]
    weather.pop('Bakeable')
    weather['Dynamic'] = {'RigidBodyShapeType': 3}
    return {'drifts': drifts, 'snowfall': effect}


def add(
    stamps,
    sections,
    trees,
    static,
    dynamic,
    ids,
    models,
    tables,
    maps,
    resource,
    raw,
    api,
):
    counts = {}

    def put(actor, center, size, angles=(0.0, 0.0, 0.0), *, tree=False):
        counts[actor] = counts.get(actor, 0) + 1
        label = f'TheHike/Forest/{actor}/{counts[actor]}'
        item = place(
            dynamic if tree else static,
            actor,
            label,
            list(map(float, center)),
            list(map(float, angles)),
            list(map(float, size)),
            *ids,
            api,
        )
        return dict(item, actor=actor)

    return {
        'groves': groves(put, trees, api),
        'horizons': horizons(put, models, tables, maps, resource, raw, api),
        'winter': winter(put, stamps, sections, static, tables, api),
    }
