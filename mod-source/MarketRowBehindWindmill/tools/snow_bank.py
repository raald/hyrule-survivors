"""Low mossy banks, two spring pools and the snow line on the Fountain approach."""

import math
import random

import hike_finish as finish
import hike_layout as layout
import hike_trail as trail
import mountain_ice as ice
import mountain_rim
import snow_models as art
import snow_scrub as scrub

# Centre, width and depth. The bed stays on the same collision mesh as the path.
POOLS = (((-62.0, 51.5, 174.5), 15.8, 8.6), ((-30.725, 57.75, 167.275), 12.15, 12.15))
WATER = 'SnowMountain_Spring'
SURFACE = 'Land_ShallowWaterPlane_A_02'


class Brook(layout.Piece):
    """Private versions of the four stamps also used by the forest map."""

    @property
    def name(self):
        return 'SnowMountain_Spring' + layout.NAMES[self.style]


# Shared contact row at the foot of the arch, including both shoulders.
APRON = ((2.5, 0.0), (3.25, 0.0), (4.25, 0.125), (5.75, 0.375), (7.5, 0.75))


class Shelf(trail.Section):
    enclosed = True
    inside = -1
    springs = True

    def __init__(self, stamp, index):
        self.stamp = stamp
        self.index_on_path = index
        super().__init__(stamp.piece)

    def bank(self, d, side, rng):
        station = self.index_on_path * layout.LENGTH + d
        # The two straight runs widen gradually away from the inside of
        # the elbow. Ease both back onto the cut stone sill at the top.
        room = clamp((64 - station) / 9)
        if side == self.inside:
            room *= clamp((abs(station - 36) - 8) / 10)
        points = []
        for i, (width, h) in enumerate(APRON):
            x, y, z = self.point(side * width, d)
            if i > 1:
                wave = math.sin(0.49 * station + i) + 0.43 * math.sin(1.41 * station - i)
                base = (0.12, 0.39, 0.87)[i - 2]
                h += min(1.0, (64 - station) / 5) * (base + 0.095 * wave - h)
                reach = (4.85, 7.25, 11.0)[i - 2]
                if i == 4 and not self.springs:
                    reach += 0.58 * wave
                a = self.piece.turn * math.pi * d / (2 * layout.LENGTH)
                x += side * room * (reach - width) * math.cos(a)
                z += side * room * (reach - width) * math.sin(a)
                if self.springs and side > 0:
                    if station <= 40:
                        h = base + 0.17 * wave
                    along = station if station <= 16 else station - 32
                    if 0 < station < 16 or 32 < station < 40:
                        pool = int(station > 32)
                        level = POOLS[pool][0][1]
                        t = along / (8 if pool else 16)
                        channel = math.sin(math.pi * t)
                        if i < 4:
                            # Keep the whole water rectangle just under its
                            # lip, even outside the sweep of the bend.
                            cut = (channel - 0.24 + 0.12 * wave) * (0.65 if i == 2 else 0.53)
                            h = level - self.stamp.origin[1] - y - min(0.46, cut)
                            if pool and (along in (1, 7) or (i == 3 and along in (2, 6))):
                                h = 0.56 + 0.08 * wave
                            if pool and i == 3 and along in (3, 5):
                                h = 0.03 + 0.055 * wave
                            if not pool and along > 12:
                                h += 0.26 * (along - 12)
            if self.springs and i > 1 and not (side > 0 and station <= 40):
                # Ease the dry shoulders, keeping the spring lips, tunnel
                # apron and the Ash cemetery at their original elevations.
                blend = min(clamp((64 - station) / 5), clamp((station - 40) / 5) if side > 0 else 1)
                h += blend * ((0.09, 0.26, 0.5)[i - 2] - h)
            if d in (0, layout.LENGTH):
                h = round(64 * h) / 64
            points.append((x, y + h, z))
        return points

    def ground(self):
        super().ground()
        if not self.springs:
            self.cliffs = mountain_rim.sides(self)

    def smooth_ground(self):
        if self.springs:
            mountain_rim.foothills(self)
        super().smooth_ground(skirt=not self.springs)

    def stone(self, x, d, w, depth, h, detail):
        if self.springs and self.index_on_path == 0:
            # The carved plinth projects 2.81 m into this stamp. Keep
            # the paired outcrop and its loose scree in front of it.
            if not detail and x < 0:
                if h < 1:
                    x -= 0.72
                d = max(d, 3.03 + depth)
            elif detail == 2 and d < 3.0:
                d += 2.6
        if self.springs and self.index_on_path == 7 and detail == 2 and d > 6.0:
            d -= 1.4
        if self.index_on_path == 7 and not detail and d > 6:
            # Tuck just the right snow outcrop into the foot of the
            # arch. The ash approach uses the same stamp in a wider gap.
            d = 5.50 if self.springs and x > 0 else 4.82
            w, depth, h = w * 0.74, depth * 0.64, h * 0.71
        if self.springs and x > 0 and not detail and self.index_on_path in (0, 1, 3, 4):
            # Leave sightlines across the water. Retain low, walkable lips.
            w, depth, h = 0.73 * w, 0.78 * depth, min(0.42, h * 0.26)
            x = min(2.84, x)
        super().stone(x, d, w, depth, h, detail)


def sections(stamps, shelf=Shelf):
    return {s.piece: shelf(s, i) for i, s in enumerate(stamps)}


def clamp(value):
    return min(1.0, max(0.0, value))


def paint(index, sections, maps, raw):
    """Carry one continuous bed of slate gravel, moss and snow through all eight stamps."""
    section = list(sections.values())[index]
    prefix = 'SnowWay' if section.springs else 'AshWalk'
    atlas = f'{prefix}_{index + 1:02}_Stone_Root_AlpineShore_Alb'
    field = art.noise_field(random.Random(4651))

    def shoreline(pixels):
        # The first 256 columns of each page hold the ground. Adjacent pages
        # overlap by 32 texels, with matching BC1 blocks and relief gradients.
        heights = [[0.0] * 258 for _ in range(512)]
        for i in range(-1, 257):
            u = index * 224 + i - 16
            rng = random.Random(7000 + u)
            s = u / 28
            bend = 12 * field(0.012 * u, 40.0)
            for j in range(512):
                v = 255.5 - j
                cloud = field(0.026 * u, 0.019 * v)
                strata = field(0.057 * u + 0.22 * cloud, 0.092 * v)
                grit = field(0.27 * u, 0.31 * v)
                grain = rng.gauss(0.0, 1.0)
                fleck = 1.0 if grain > 1.63 else 0.0
                edge = abs(v + bend + 8 * cloud)
                worn = clamp((80 - edge) / 42 + 0.33 * strata)
                moss = clamp((edge - 50) / 61 + 0.61 * cloud + 0.37 * strata - 0.17 * grit)
                wet = clamp((v - 65) / 46) * max(clamp((8 - abs(s - 8)) / 2), clamp((4 - abs(s - 36)) / 1.5))
                # Wet stone is blue-grey. Moss collects on shelves and
                # submerged gravel. Pale broken snow starts on the shaded bank.
                shade = 14 * cloud + 14 * strata + 11 * grit + 8 * grain + 21 * fleck
                soil = (83 + 58 * worn - 27 * moss, 86 + 53 * worn + 1 * moss, 84 + 45 * worn - 32 * moss)
                onset = 49 - 12 * clamp((edge - 32) / 92) - (4 if v < 0 else 0)
                drift = 0.75 * cloud + 0.44 * strata + 0.22 * grit + 0.065 * grain
                # Snow lingers in shaded pockets long before it covers
                # the trail. Keep the centre clear down by the gate.
                pockets = clamp((edge - 68) / 49) * clamp(0.82 + 1.48 * drift - 0.006 * (40 - s))
                frost = max(clamp((s - onset) / 10 + drift + 0.28), pockets * (0.61 + 0.008 * s))
                frost = max(frost, clamp((s - 55) / 6)) * (1.0 - 0.94 * wet)
                relief = 1.3 * cloud + 0.76 * strata + 0.47 * grit + 0.13 * grain + 0.54 * fleck
                # Split slate veins, iron flecks and wind-scoured patches.
                # Preserve patches of bare rock above the frost line.
                bank = clamp((edge - 70) / 55)
                flake = bank * clamp(1.15 - abs(strata + 0.28 * cloud + 0.1 * grit) * 11)
                relief += 0.71 * flake + 0.28 * bank * grit
                shade += 27 * flake + bank * (10 * grain + 13 * grit)
                if section.springs:
                    frost *= 1 - bank * clamp(0.21 - 0.49 * strata - 0.64 * cloud)
                else:
                    # Thin ochre dust over cooler basalt, lichen at the margins.
                    wet = frost = 0.0
                    soot = clamp((s - 23) / 37 + 0.31 * cloud)
                    soil = (
                        91 + 39 * worn - 21 * moss - 22 * soot,
                        77 + 32 * worn + 7 * moss - 27 * soot,
                        69 + 29 * worn - 24 * moss - 21 * soot,
                    )
                    if abs(s - 4) < 0.74 and 4.23 < v / 30 < 5.77:
                        soil, shade = (20, 15, 23), 0.22 * shade
                heights[j][i] = relief * (1.0 - 0.78 * frost) + 0.66 * frost * drift
                if 0 <= i < 256:
                    pixels[j][i] = finish.rgb(
                        (c + shade - wet * k) * (1.0 - frost) + (snow + shade * 0.28) * frost
                        for c, k, snow in zip(soil, (34, 20, 12), (195, 211, 222))
                    )
        # Carry contact shading from the actual stones through the gutters.
        for n, other in enumerate(sections.values()):
            if abs(n - index) > 1:
                continue
            for x, d, rx, rd, strength in other.shadows:
                u, v = finish.tread_uv(x, d + (n - index) * 8)
                for j in range(max(0, int(v - rx * 30)), min(512, int(v + rx * 30) + 1)):
                    for i in range(max(0, int(u - rd * 28)), min(256, int(u + rd * 28) + 1)):
                        weight = max(0.0, 1 - ((u - i) / (rd * 28)) ** 2 - ((v - j) / (rx * 30)) ** 2)
                        pixels[j][i] = finish.rgb(c * (1 - strength * weight) for c in pixels[j][i])
        return heights

    colour, normal = finish.paint(section.index, (), winter=section.piece.winter, terrain=shoreline)
    writer = trail.rigid.finish
    template = raw(writer.TEMPLATE)
    for name, pixels in ((atlas, colour), (atlas[:-3] + 'Nrb', normal)):
        maps[f'Tex/{name}.bntx.zs'] = writer.encode_page(template, name, pixels, linear=name != atlas, normal_mips=name != atlas)
    return atlas


def springs(put, fountain, stamps, sections, maps, tables, resource, raw, api):
    water = ice.meltwater(
        maps,
        tables,
        resource,
        raw,
        api,
        name=WATER,
        surface=SURFACE,
        scene='ZoraFountain_Child',
        source_hash=1885743132671087174,
        rounded=False,
    )
    for center, w, d in POOLS:
        put(WATER, center, (w / 10, 1.0, d / 10), moving=True)

    def bed(x, z):
        for stamp in stamps:
            ox, oy, oz = stamp.origin
            u, v = layout.rotate(x - ox, z - oz, -stamp.heading)
            height = sections[stamp.piece].surface(u, v)
            if height is not None:
                return oy + height
        raise ValueError(f'Outside spring bank at {(x, z)}')

    # Short, partly buried snags run diagonally into the pools. Keep the
    # centre tread and the chase camera clear on the inside of the bend.
    for name, x, z, size, yaw in (
        ('Land_ZoraRiver_FallenTree_A_04', -60.7, 175.5, 0.61, 0.38),
        ('Land_ZoraRiver_TreeDebris_A_02', -66.3, 172.3, 0.86, -0.72),
        ('Land_LakeHrl_FallenTree_A_02', -27.1, 170.6, 0.59, 0.87),
        ('Land_ZoraRiver_TreeDebris_A_01', -33.7, 172.3, 0.81, 0.21),
    ):
        fountain(name, (x, bed(x, z) - 0.05 * size, z), size, yaw=yaw)

    def seat(x, z, radius):
        # Fit a tangent to the bank, then sink the downhill rim into the
        # lowest part of the footprint. A centre sample alone leaves air
        # under broad shelves where the path curves away from the pool.
        dx = (bed(x + radius, z) - bed(x - radius, z)) / (2 * radius)
        dz = (bed(x, z + radius) - bed(x, z - radius)) / (2 * radius)
        roll = math.atan(dx)
        y = bed(x, z)
        for i in range(8):
            u = radius * math.cos(i * math.pi / 4)
            v = radius * math.sin(i * math.pi / 4)
            y = min(y, bed(x + u, z + v) - dx * u - dz * v)
        return y, (-math.atan(dz * math.cos(roll)), 0.0, roll)

    # Stepping shelves and smaller chips sit on the bed, including under
    # the water. Position plants relative to the surface as in the Fountain.
    rng = random.Random(427)
    for x, z, size in (
        (-67.0, 173.0, 1.12),
        (-65.1, 173.7, 0.61),
        (-64.6, 175.3, 0.86),
        (-61.8, 172.18, 0.73),
        (-59.4, 176.35, 1.18),
        (-57.3, 174.35, 0.91),
        (-35.35, 171.2, 1.04),
        (-32.8, 171.95, 0.65),
        (-29.45, 169.1, 0.86),
        (-24.95, 164.7, 0.73),
        (-25.6, 161.5, 0.97),
        (-24.4, 168.1, 1.13),
    ):
        for i in range(3):
            u = x if not i else x + rng.uniform(-1.3, 1.3)
            v = z if not i else z + rng.uniform(-0.95, 0.95)
            name = 'Land_ZoraRiver_SmallRock_A_04' if i else 'Land_ZoraRiver_SmallRock_A_02'
            scale = size * (rng.uniform(0.45, 0.82) if i else 1.0)
            if x < -40:
                y, slope = bed(u, v) - 0.086 * scale, None
            else:
                y, slope = seat(u, v, (0.57 if i else 1.06) * scale)
                y -= (0.08 if i else 0.13) * scale
            fountain(name, (u, y, v), scale, slope)
            if not i:
                moss = (x, y + 0.216 * size, z), slope
        pos, slope = moss
        fountain('Land_Zora_MossDetailParts_A_06', pos, 0.78 * size, slope)

    for i, (x, z) in enumerate(
        (
            (-65.0, 174.2),
            (-63.3, 172.85),
            (-62.0, 174.4),
            (-61.1, 173.45),
            (-60.0, 173.7),
            (-58.9, 172.65),
            (-32.5, 171.4),
            (-31.0, 170.6),
            (-28.9, 169.0),
            (-27.4, 167.6),
            (-26.2, 164.9),
        )
    ):
        level = POOLS[int(x > -40)][0][1]
        for j in range(5):
            u, v = x + rng.uniform(-0.65, 0.65), z + rng.uniform(-0.54, 0.54)
            if bed(u, v) < level - 0.18:
                fountain(f'Land_Plant_D_0{1 + (i + j) % 2}', (u, level, v), rng.uniform(0.72, 1.16))
    # A broken fringe of low juniper and frosted heath. Leave gaps along
    # the near lip, particularly in front of the second, narrower spring.
    for x, z in (
        (-66.0, 176.7),
        (-62.0, 177.3),
        (-58.2, 176.5),
        (-55.4, 172.6),
        (-53.6, 164.0),
        (-48.2, 175.0),
        (-44.0, 172.9),
        (-42.0, 163.6),
        (-39.0, 174.8),
        (-35.8, 173.9),
        (-29.6, 174.0),
        (-25.0, 171.2),
        (-23.0, 166.7),
        (-24.1, 161.1),
        (-34.8, 155.3),
        (-25.0, 154.0),
    ):
        for j in range(4):
            u, v = x + rng.uniform(-0.79, 0.79), z + rng.uniform(-0.71, 0.71)
            size = rng.uniform(0.58, 0.92)
            name = scrub.HEATH if j else scrub.JUNIPER
            put(name, (u, bed(u, v) - 0.06, v), (size,) * 3, (0.0, rng.uniform(-math.pi, math.pi), 0.0))
    # Carry the green verge around the inside corner at the arrival gate.
    for x, z in ((-67.6, 162.1), (-66.3, 159.6), (-64.6, 158.3), (-62.3, 160.7),
                 (-60.9, 162.9), (-58.2, 160.2), (-56.7, 162.5)):
        for j in range(7):
            u, v = x + rng.uniform(-1.14, 1.14), z + rng.uniform(-1.05, 1.05)
            size = rng.uniform(0.69, 1.13)
            name = scrub.GRASS if j else scrub.HEATH
            put(name, (u, bed(u, v) - 0.04, v), (size,) * 3, (0.0, rng.uniform(-math.pi, math.pi), 0.0))
    return water


def ridge(put, tables, api):
    """Layer the Fountain's cliff faces over closed masses behind the gate and the far shore."""
    catalog = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}

    def rock(model, x, z, base, w, height, depth, yaw):
        name = 'SnowMountain_' + model
        row = catalog[name]
        size = [
            v / (row['ModelAabbMax'][k] - row['ModelAabbMin'][k]) for v, k in zip((w, height, depth), 'XYZ')
        ]
        angles = (0.0, yaw, 0.0)
        center = api.static_props.fit(row, (x, z), base, angles, size, api)
        put(name, center, size, angles)

    # The portal keeps its original seven collar stones. A full-height spine
    # behind them ties the cap to the skyline, with two offset buttresses.
    rock('Range4', -112, 166, 31, 92, 102, 62, 1.58)
    rock('RangeCore', -91, 166, 36, 36, 69, 45, 0.0)
    rock('RangeCore', -83, 148, 40, 23, 54, 29, -0.09)
    rock('RangeCore', -84, 184, 37, 26, 46, 34, 0.05)
    rock('Granite', -78, 151, 44, 18, 30, 13, 1.09)
    rock('Granite', -77, 188, 43, 21, 28, 12, 2.12)
    # Broken ledges tying the far shore to the foot of the scarps.
    for i, (x, z, base) in enumerate(
        (
            (-65, 182, 47),
            (-57, 181, 48),
            (-46, 182, 51),
            (-36, 182, 52),
            (-25, 178, 54),
            (-19, 171, 54),
            (-16, 161, 53),
            (-18, 150, 54),
        )
    ):
        rock('Outcrop', x, z, base, 10, (7, 9, 6)[i % 3], 8, 0.83 * i)
    # Stagger the skyline and the closer, sharply textured faces. Keep
    # the open faces looking inward, away from the back of the mountain.
    rock('Range3', -53, 211, 27, 81, 65, 38, math.pi)
    rock('Range5', -2, 198, 29, 66, 81, 37, -2.35)
    rock('Range4', 9, 149, 26, 64, 87, 43, -1.42)
    for i, (x, z, height, yaw) in enumerate(
        (
            (-61, 188, 18, 3.06),
            (-45, 190, 31, -3.09),
            (-28, 188, 21, -2.79),
            (-15, 179, 28, -2.31),
            (-10, 164, 23, -1.62),
            (-10, 149, 33, -1.29),
            (-61, 151, 24, 0.26),
            (-51, 151, 17, -0.21),
        )
    ):
        rock('RangeCore', x - 5 * math.sin(yaw), z - 5 * math.cos(yaw), 37, 25, height + 19, 19, yaw)
        rock(('Bluff5', 'Bluff4', 'Bluff6')[i % 3], x, z, 45, 19, height + 7, 12, yaw)
