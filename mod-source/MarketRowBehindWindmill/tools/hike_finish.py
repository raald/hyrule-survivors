"""One 512 px BC1 page per style. The left half spans the entire bank-to-bank surface."""

import math
import random
import struct

import bfres
import dusk_shader
import weathered_stone
from snow_models import noise_field

ROCK = (264, 8, 240, 240)
CAVE = (444, 265, 53, 55)
DARK = (448, 314, 28, 8)
BARK = (264, 418, 240, 86)
BLAZE = (448, 341, 48, 52)

# Shader/ExternalBinaryString.bfres.zs for the rigid flag material.
TRANSMISSION_RATE = 0x2170FF60BA951313
TRANSMISSION_SCATTERING = 0x2555F34DF2227CFB
EMISSION_INTENSITY = 0xF686DFDEF5207CB8


def opaque_terrain(data):
    """Keep the compiled shader and its normal sampler, but remove cloth backlighting."""
    f = bfres.Fres(data)
    model = f.model()
    (material,) = model.material_names
    for key in (TRANSMISSION_RATE, TRANSMISSION_SCATTERING, EMISSION_INTENSITY):
        offset = model.shader_param_offset(material, key, '<f')
        if offset is None:
            raise ValueError(f'Unexpected trail material {material}')
        struct.pack_into('<f', f.data, offset, 0.0)
    return f.build()


def outdoor_relief(maps, resource, path):
    """Use the lighthouse's outdoor pass on rigid meshes with a relief map."""
    maps[path] = dusk_shader.masonry(opaque_terrain(maps[path]))
    resource.need(path, len(maps[path]) + 65536)


def atlas(section, winter=False):
    # The final gate only occurs once. Keep its original asset name.
    surface = 'WinterTrail' if winter and section != 6 else 'ForestFloor'
    return f'TheHike_{section + 1:02}_Stone_Root_{surface}_Alb'


def normal_atlas(section, winter=False):
    # Keep the BNTX dictionary length and final branch bit of the colour template.
    return atlas(section, winter).removesuffix('_Alb') + '_Nrb'


def tread_uv(x, distance):
    # Put the long axis across the path. Both shoulders use the same
    # painting as the tread, all the way up to the tree line.
    return 16 + distance * 28, 256 - x * 30


def rgb(color):
    return tuple(min(255, max(0, round(c))) for c in color)


def normals(height, *, trail=True, strip=None):
    """Use a smoothed height gradient, in the flag shader's +U, -V tangent frame."""
    flat = (128, 128, 255)
    pixels = [[flat] * 512 for _ in range(512)]
    for y in range(2, 510):
        above, row, below = (strip or height)[y - 1 : y + 2]
        for x in range(0 if strip else 2, 510):
            if strip and x == 256:
                above, row, below = height[y - 1 : y + 2]
            # The paint mark and recessed exit are flat. Leave gutters between UV islands.
            if trail and x >= 436 and 256 <= y < 410:
                continue
            left = above[x - 1] + 2 * row[x - 1] + below[x - 1]
            right = above[x + 1] + 2 * row[x + 1] + below[x + 1]
            top = above[x - 1] + 2 * above[x] + above[x + 1]
            bottom = below[x - 1] + 2 * below[x] + below[x + 1]
            du, dv = (left - right) / 8, (bottom - top) / 8
            # Keep even deep crevices facing out of the surface.
            slope = max(1.0, math.hypot(du, dv) / 1.65)
            k = 127.5 / math.sqrt(slope * slope + du * du + dv * dv)
            pixels[y][x] = (
                round(127.5 + du * k),
                round(127.5 + dv * k),
                round(127.5 + slope * k),
            )
    return pixels


def join_soil(pixels, height):
    """Continue one band of real soil through every join, including reversed forks.

    Both colour and height must agree *before* generating normals and mipmaps.
    A full 16 texels on either side of the join are identical in all seven
    pages. Keep the two halves of the band in BC1 block alignment.
    """
    rng = random.Random(453)
    noise = noise_field(random.Random(501))
    for j in range(256):
        x = (255.5 - j) * 1.6
        for d in range(-39, 39):
            y = d * 2.0
            patches = noise(0.034 * x, 0.032 * y)
            small = noise(0.21 * x, 0.21 * y)
            soil = noise(x * 0.077, y * 0.064)
            dust = max(0.0, min(1.0, (82 - x) * 0.022 + 0.46 * patches + 0.23 * small))
            grain = rng.gauss(0.0, 11.0)
            value = grain * 1.53 + patches * 17 + small * 24 + soil * 14
            relief = 0.65 * small + 0.018 * grain + 1.6 * patches + 0.9 * soil
            color = (
                93 + 76 * dust + value,
                70 + 75 * dust + value,
                52 + 70 * dust + value,
            )
            if rng.random() < 0.086:
                color = rng.choice(((168, 126, 78), (192, 175, 148), (74, 57, 39), (120, 89, 63)))
                relief += 0.52
            weight = min(1.0, max(0.0, (abs(d + 0.5) - 17) / 21))
            weight = weight * weight * (3 - 2 * weight)
            for i in (16 + d, 240 + d):
                if 0 <= i < 256:
                    for row in (j, 511 - j):
                        pixels[row][i] = rgb(a + weight * (b - a) for a, b in zip(color, pixels[row][i]))
                        height[row][i] = relief + weight * (height[row][i] - relief)


def first_snow(section, pixels, height):
    """Continue a single windblown field over the last 24 m, including the mip gutters."""
    # Extra height samples at 256 and -1 let the gradient see beyond the
    # edge of the BC1 gutter. Carry the pattern across nonrepeating pages.
    strip = [row[:256] + [row[32], row[223]] for row in height]
    field = noise_field(random.Random(6249))
    for j in range(512):
        shoulder = min(1.0, abs(j - 255.5) / 158)
        for i in range(-1, 257):
            distance = (section - 4) * 224 + i - 16
            # The first join still opens to a dry clearing.
            if distance < 18:
                continue
            t = distance / 672
            curl = field(distance * 0.019, j * 0.024)
            drift = field(distance * 0.043 + 0.6 * curl, j * 0.038)
            grit = field(distance * 0.42, j * 0.37)
            # Snow catches on the banks early. Leave a warm, worn ribbon
            # visible between the stones almost to the last blaze.
            edge = t - 0.80 + 0.49 * shoulder + 0.28 * curl + 0.19 * drift + 0.10 * grit
            amount = max(0.0, min(1.0, edge * 5 + 0.42, (distance - 18) / 66))
            if amount:
                shade = 9 * curl + 6 * grit + 4 * drift
                if 0 <= i < 256:
                    base = pixels[j][i]
                    frost = (186, 202, 213)
                    pixels[j][i] = rgb(a + amount * (b + shade - a) for a, b in zip(base, frost))
                strip[j][i] = strip[j][i] * (1.0 - 0.86 * amount) + amount * (1.9 + 0.3 * grit + 0.4 * drift)
    # The crown of large boulders occupies the top of the stone panel.
    # Keep the cleft, hiking blaze and exposed wood clear.
    for j in range(256):
        for i in range(256, 512):
            gust = field(i * 0.031, j * 0.042)
            frost = min(0.91, max(0.0, (section - 4) * 0.42 + gust * 0.65 - j / 136))
            if frost:
                pixels[j][i] = rgb(
                    a + frost * (b + gust * 11 - a) for a, b in zip(pixels[j][i], (191, 205, 216))
                )
                height[j][i] *= 1.0 - 0.68 * frost
    return strip


def paint(section, shadows, *, winter=False, terrain=None):
    """Continue the worn centre across pages. Save some bare earth between stones."""
    rng = random.Random(3910 + section)
    noise = noise_field(random.Random(501))
    pixels = []
    height = [[0.0] * 512 for _ in range(512)]
    for j in range(512):
        row = []
        for i in range(512):
            grain = rng.gauss(0.0, 11.0)
            if i < 256 or 256 <= j < 409:
                # The small second panel covers the valleys without a worn path.
                x, y = ((255.5 - j) * 1.6, (i + 224 * section) * 2.0) if i < 256 else (i - 110, j)
                patches = noise(0.034 * x, 0.032 * y)
                small = noise(0.21 * x, 0.21 * y)
                worn = abs(x + 27 * noise(0.0, y * 0.011) + 13 * patches)
                dust = max(0.0, min(1.0, (89 - worn) * 0.022 + 0.46 * patches + 0.23 * small))
                soil = noise(x * 0.077, y * 0.064)
                value = grain * 1.53 + patches * 17 + small * 24 + soil * 14
                color = (
                    93 + 76 * dust + value,
                    70 + 75 * dust + value,
                    52 + 70 * dust + value * 0.92,
                )
                # Moss, humus and leaf litter extend continuously onto the banks.
                moss = min(1.0, max(0.0, (abs(x) - 108) / 95)) * max(0, 0.48 - soil)
                color = (
                    color[0] - 25 * moss,
                    color[1] + 8 * moss,
                    color[2] - 14 * moss,
                )
                height[j][i] = 0.65 * small + 0.018 * grain + 1.6 * patches + 0.9 * soil
            elif j < 256:
                # Warm grey fractured rock, pale lichen and a little moss in fissures.
                x, y = i, j + 61 * section
                vein = noise(0.019 * x, 0.026 * y) + 0.17 * noise(0.073 * x, 0.088 * y)
                strata = noise(0.019 * x, 0.074 * y + 0.019 * x + 0.62 * vein)
                edge = abs(vein + 0.036 * noise(0.23 * x, 0.23 * y))
                fleck = noise(0.35 * x, 0.33 * y)
                joint = max(0.0, 1 - 6 * edge)
                value = (
                    114
                    + grain * 1.25
                    + 23 * fleck
                    + 33 * strata
                    + 31 * vein
                    - 54 * max(0.0, 1 - edge * 19)
                    - 32 * joint**2
                    + 17 * max(0.0, 1 - abs(edge - 0.085) * 23)
                )
                lichen = noise(x * 0.057, y * 0.061) + 0.38 * fleck + 0.16 * strata
                if lichen > 0.65:
                    value += 53
                moss = min(1.0, max(0.0, (-lichen - 0.52) * 4))
                color = (
                    value - 40 * moss,
                    value + 1 - 22 * moss,
                    value - 4 - 67 * moss,
                )
                # Cut into the stone at the same fractures as the colour pass.
                # Lichen changes colour without raising a false ledge.
                # Wide fractured plates survive minification from the chase camera.
                height[j][i] = 3.2 * strata + 2.8 * vein + 0.54 * fleck - 4.6 * joint**2
            else:
                x, y = i - 256, j - 410
                flow = y + 3 * noise(x * 0.023, y * 0.07) + 2 * math.sin(x * 0.038)
                line = noise(0.018 * x, 0.36 * flow)
                value = grain * 0.64 + line * 36 + 13 * math.sin(1.7 * flow)
                value -= 50 * abs(y / 48 - 1) ** 2
                color = (131 + value, 101 + value * 0.91, 81 + value * 0.82)
                height[j][i] = 1.25 * line + 0.29 * math.sin(1.7 * flow) + 1.5 * noise(x * 0.014, 0.11 * flow)
            row.append(rgb(color))
        pixels.append(row)

    # Chips, pine needles and folded leaves with a fine contact edge.
    for _ in range(8550):
        i, j = rng.randrange(3, 505), rng.randrange(4, 506)
        if i >= 256 and not 260 < j < 403:
            continue
        shoulder = abs(j - 256) > rng.uniform(30.0, 78.0)
        angle = rng.uniform(-math.pi, math.pi)
        a, b = math.cos(angle), math.sin(angle)
        leaf = shoulder and rng.random() < 0.43
        length = rng.randrange(4, 13) if leaf else rng.choice([1, 1, 1, 2, 3])
        base = (
            rng.choice([(146, 73, 28), (171, 111, 56), (96, 58, 27), (199, 148, 82)])
            if leaf
            else (rng.choice([(214, 194, 163), (103, 91, 77), (185, 170, 149), (219, 210, 191)]))
        )
        for k in range(length):
            for t in range(-1, 2) if leaf and 1 < k < length - 1 and length > 6 else (0,):
                x, y = round(i + k * a - t * b), round(j + k * b + t * a)
                if 0 <= x < 511 and 0 <= y < 511:
                    pixels[y + 1][x + 1] = (67, 48, 35)
                    pixels[y][x] = rgb(c * (1 + 0.2 * t) for c in base)
                    height[y][x] += 0.18 if leaf else 0.45
    # Larger embedded gravel with angular sunlit edges.
    for _ in range(1350):
        x, y = rng.randrange(4, 426), rng.randrange(5, 507)
        if x >= 256 and not 261 < y < 402:
            continue
        r = rng.choice((1, 1, 1, 2, 2, 2, 3))
        tone = rng.uniform(109, 211)
        for v in range(-r, r + 1):
            for u in range(-r, r + 1):
                if u * u + v * v * 1.46 < r * r * rng.uniform(0.71, 1.31):
                    c = tone + 22 * v / r + 16 * u / r
                    pixels[y + v + 1][x + u + 1] = (92, 75, 60)
                    pixels[y + v][x + u] = rgb((c + 9, c, c - 13))
                    height[y + v][x + u] += 1.1 * (1 - 0.68 * (u * u + v * v) / (r * r))
    # Shadows are projected from the same footprints as the stone and root meshes.
    # The level overlook also clothes both clearings, where no outcrop
    # should leave a phantom shadow at the corner of each path.
    for x, d, rx, rd, strength in shadows if section != 3 else ():
        u, v = tread_uv(x, d)
        w, h = rd * 28, rx * 30
        for j in range(max(0, int(v - h)), min(512, int(v + h) + 1)):
            for i in range(max(0, int(u - w)), min(256, int(u + w) + 1)):
                fade = max(0.0, 1 - ((u - i) / w) ** 2 - ((v - j) / h) ** 2)
                pixels[j][i] = rgb(c * (1 - strength * fade) for c in pixels[j][i])
    join_soil(pixels, height)
    # Deep shade where the trail leaves the daylight.
    for j in range(256, 329):
        for i in range(436, 512):
            k = min(1.0, max(0.0, (313 - j) / 53)) ** 1.5
            pixels[j][i] = rgb(7 + c * k for c in pixels[j - 206][i - 44])
    # Red and white hiking blaze, isolated from the bank UVs.
    for j in range(334, 401):
        for i in range(440, 505):
            pixels[j][i] = (182, 52, 29) if 357 <= j <= 377 else (240, 226, 194)
    strip = first_snow(section, pixels, height) if winter else None
    if terrain:
        # The Fountain has its own continuous shoreline, including the two
        # extra height samples needed for the normal on each page boundary.
        strip = terrain(pixels)
    normal = normals(height, strip=strip)
    # All outcrops, ledges and loose scree use this quadrant, including
    # the eight Snow and Ash pages. Bake after frost softens the crowns.
    weathered_stone.shade_panel(pixels, height, normal, (256, 0, 512, 256))
    if not winter and not terrain:
        # The dry strips repeat. Copy the three samples where the
        # gradient would touch the border or the neighbouring rock panel.
        for row in normal:
            row[:2] = row[224:226]
            row[255] = row[31]
    return pixels, normal


# The ground beyond the trail uses a mirrored strip of leaf litter, a
# continuous snow line and a second mirrored strip of windblown snow.
VALLEY = 'TheHike_Forest_Autumn_Winter_Soil_Alb'
VALLEY_NORMAL = VALLEY[:-3] + 'Nrb'


def valley_uv(x, z):
    if z >= -56:
        v = 108 - 100 * ((z // 4) % 2)
    elif z <= -80:
        v = 404 + 100 * ((z // 4) % 2)
    else:
        v = 108 + (-56 - z) * 296 / 24
    return 256 + 124 * (abs(x // 4 % 4 - 2) - 1), v


def valley():
    field = noise_field(random.Random(884))
    rng = random.Random(305)
    pixels, height = [], []
    for j in range(512):
        row, relief = [], []
        for i in range(512):
            swell = field(i * 0.031, j * 0.025)
            moss = field(i * 0.062, j * 0.078)
            grit = field(i * 0.23, j * 0.31)
            grain = rng.gauss(0.0, 1.0)
            leaf = max(0.0, min(1.0, 0.6 + 1.4 * moss - 1.6 * swell))
            tone = 13 * swell + 16 * moss + 14 * grit + 13 * grain
            soil = (66 + 43 * leaf, 84 - 8 * leaf, 41 + 4 * leaf)
            frost = max(
                0.0,
                min(1.0, (j - 214) / 132 + 0.54 * swell + 0.24 * moss + 0.15 * grit),
            )
            row.append(
                rgb(
                    (color + tone) * (1.0 - frost) + (snow + tone * 0.29) * frost
                    for color, snow in zip(soil, (177, 193, 206))
                )
            )
            relief.append(1.7 * swell + 1.1 * moss + (0.6 * grit + 0.29 * grain) * (1.0 - 0.84 * frost))
        pixels.append(row)
        height.append(relief)
    return pixels, normals(height, trail=False)
