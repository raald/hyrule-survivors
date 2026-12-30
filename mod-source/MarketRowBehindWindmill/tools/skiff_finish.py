"""Each skiff and its reward sample use one shared 512 px BC1 page."""
import functools
import math
from pathlib import Path
import struct
import zlib

import island_boat as ib
import weathered_stone
from castle_cat import rename_albedo
from island_flowers import ALBEDO
from sheik_textures import image_info

ATLAS = 'MirageSea_Skiff_Timber_Linen_Trim_Alb'
NIGHT = 'MirageSea_Skiff_Indigo_Linen_Trim_Alb'
PEAKS = 'MirageSea_Skiff_Summit_Linen_Trim_Alb'
MATTE = 'MirageSea_Skiff_Timber_Linen_Flat_Nrb'
TIMBER = 'MirageSea_Skiff_Timber_Grain_Wood_Nrb'
TEMPLATE = f'Tex/{ALBEDO}.bntx.zs'
# Leave gutters for the mip filters. U runs up the sail and across the carpet.
WOOD = {'keel': (59, 39, 32), 'teal': (14, 81, 83), 'gold': (225, 160, 65),
        'cedar': (129, 62, 36), 'ink': (39, 39, 42), 'ivory': (237, 222, 186),
        'line': (215, 187, 137), 'mast': (25, 106, 79)}
PANELS = {'rug': (6, 102, 180, 308), 'sail': (199, 10, 178, 292),
          'planks': (6, 6, 180, 52), 'red': (6, 69, 180, 17)}
PRINTS = {ib.PEAKS: (199, 10, 178, 188), ib.DEFAULT: PANELS['sail'], ib.DIEGO: (199, 317, 178, 188),
          ib.WIND_RIG: (199, 6, 178, 146), ib.TWILIGHT: (199, 164, 178, 164),
          ib.MAJORA: (199, 341, 178, 164)}
PANELS.update({name: (388 + 16*i, 270, 8, 228) for i, name in enumerate(WOOD)})
CREAM, SUN, RUST = (246, 224, 168), (250, 174, 53), (197, 78, 40)
NAVY, SEA, AQUA = (20, 46, 74), (13, 114, 139), (84, 192, 178)
GOLD, JADE, PINE = (255, 201, 72), (18, 137, 83), (6, 70, 50)


def pennant(x, y):
    # Both tails share a gold hem.
    h = abs(y-464)
    if h >= 24 + .04*x or x < 15:
        return GOLD
    return PINE if h >= 20 + .04*x or x < 19 else JADE


def runner(x, y):
    # A darker green ground and worn yellow thread echo the pennant.
    fir, jade, leaf = (8, 41, 32), (14, 86, 57), (82, 126, 67)
    moss, ochre, flax = (58, 76, 35), (194, 139, 43), (222, 187, 101)
    x, y = abs(x-96), abs(y-256)
    edge = min(90-x, 154-y)
    if edge < 3:
        return flax if (x+y) % 6 < 4 else moss
    if edge < 6 or 16 <= edge < 19:
        return ochre
    if edge < 16:
        return flax if abs(edge-11) + abs((x+y) % 16-8) < 5 else moss
    if edge < 25:
        return leaf if edge < 22 else fir
    # Stepped diamonds, crossed thread and gold tips at both ends.
    d = x + (y//4)*2
    if d < 12:
        return ochre
    if d < 20:
        return moss
    if d < 24 or 49 <= d < 53:
        return flax
    if d < 46:
        return leaf if abs(x-y*.5) < 5 or x < 4 or y < 5 else jade
    if d < 57:
        return ochre
    if abs(x-44) + abs(y-95) < 19:
        return flax if abs(x-44) + abs(y-95) < 9 else moss
    return fir


def canvas(x, y):
    # The foot of the sail runs along the boom. Inset the sunset from
    # the three hems so the rays survive the taper near the masthead.
    u, v = (x-199)/178, (y-256)/292
    edge = min(u, .5*(1-u)-abs(v), .95-u)
    if edge < .018:
        return NAVY
    if edge < .034:
        return GOLD
    if edge < .052:
        return SEA
    wave = u + .025*math.cos(27*v) - .009*math.sin(54*v)
    if wave < .135:
        return SEA if wave > .105 else NAVY
    if wave < .165:
        return AQUA
    if wave < .186:
        return CREAM
    if wave < .222:
        return SEA
    if wave < .253:
        return NAVY
    if wave < .275:
        return CREAM
    # Compensate for the slant of the mast relative to the boom.
    dx, dy = v - .20*(u-.31), .90*(u-.31)
    radius = math.hypot(dx, dy)
    if radius < .14:
        if radius > .119:
            return RUST
        return GOLD if dy > .015 else SUN
    if .157 < radius < .23 and dy > .04:
        angle = math.atan2(dy, dx) * 8 / math.pi
        if abs(angle-round(angle)) < .29 - 3*(radius-.157):
            return RUST if radius < .18 else SUN
    # Two gulls in the open linen above the sun.
    for cx, cy, width in ((-.036, .62, .061), (.023, .716, .046)):
        t = abs((v-cx)/width)
        if t < 1 and abs(u-cy-width*(1.9*t-1.42*t*t)) < .015*(1-t*t):
            return NAVY
    return CREAM


def wind_print():
    """Scan-convert the two curved brush strokes once, in sail coordinates."""
    paths = [
        [(102, 119), (67, 117, 61, 156, 94, 164), (127, 174, 151, 155, 134, 136),
         (121, 160, 74, 139, 102, 119)],
        [(144, 139), (199, 181, 148, 193, 124, 201), (101, 209, 94, 224, 111, 223),
         (116, 222, 116, 217, 110, 216), (132, 212, 125, 232, 104, 231),
         (74, 231, 66, 197, 117, 184), (149, 176, 157, 157, 144, 139)],
        [(99, 174), (9, 176, 37, 285, 116, 235), (61, 250, 49, 193, 99, 174)],
    ]
    ink = set()
    for start, *curves in paths:
        points = [start]
        for bx, by, cx, cy, dx, dy in curves:
            ax, ay = points[-1]
            for step in range(1, 21):
                t = step/20
                s = 1-t
                points.append((s**3*ax + 3*s*t*(s*bx+t*cx) + t**3*dx,
                               s**3*ay + 3*s*t*(s*by+t*cy) + t**3*dy))
        for row in range(178):
            height = 269 - row*262/178
            cuts = sorted(14 + (a-14 + (b-a)*(height-p)/(q-p))*188/196
                          for (a, p), (b, q) in zip(points, points[1:]) if min(p, q) <= height < max(p, q))
            for lo, hi in zip(cuts[::2], cuts[1::2]):
                ink.update((row, i) for i in range(math.ceil(lo-14), math.ceil(hi-14)))
    return ink


WIND_PRINT = wind_print()


def wind_width(u):
    return 1 - .3*u/.76 if u <= .76 else .7*(1-u)/.24


def wind_canvas(x, y):
    row, col = x-199, y-317
    u, v = row/178, col/188
    edge = min(u, v, (wind_width(u)-v)*(.32 if u > .76 else .9))
    for a, b in ((.04, .04), (.04, .945), (.75, .665), (.92, .055)):
        d = math.hypot(u-a, v-b)
        if d < .021:
            return GOLD if d > .009 else PINE
        if d < .055:
            return RUST if d > .044 else (104, 54, 35)
    if edge < .014:
        return PINE
    if edge < .024:
        return (198, 148, 71)
    if (row, col) in WIND_PRINT:
        return (20, 86, 74)
    if abs(u-.76) < .006 or (edge < .04 and (row+col)%5 == 0):
        return (191, 165, 121)
    return (235, 222, 190)


@functools.cache
def print_pixels(rig):
    source = Path(__file__).with_name('sail_art') / (rig + '.rgb.z')
    pixels = zlib.decompress(source.read_bytes())
    _, _, height, width = PRINTS[rig]
    if len(pixels) != height*width*3:
        raise ValueError(f'Wrong size for {source}')
    return pixels


def linen(x, y, atlas):
    # The original two pages are full. Give the Peaks print its own page
    # so the sunset and tabby retain their original resolution and UVs.
    if atlas == PEAKS:
        rig = ib.PEAKS
    elif atlas == NIGHT:
        if y < 158:
            return wind_canvas(x, 317 + round((y-6)*188/146))
        rig = ib.TWILIGHT if y < 335 else ib.MAJORA
    elif y < 310:
        return canvas(x, y+100)
    else:
        rig = ib.DIEGO
    # Rotate the vector print into the atlas and bleed its edges into the gutters.
    x0, y0, height, width = PRINTS[rig]
    col = min(max(y-y0, 0), width-1)
    row = min(max(height-1-(x-x0), 0), height-1)
    start = 3*(row*width + col)
    return print_pixels(rig)[start:start+3]


def strake_grain(x, y):
    return math.sin(y*2.7 + math.sin(x*.065+y*.13)) + .7*math.sin(y*.34 + x*.025)


def timber_ring(x, y):
    return x + math.sin(y*.038) + .4*math.cos(x*.17+y*.12)


def install_relief(atlas, colour, normals, maps, resource, raw):
    """Register a matched paint and relief pair with the shared roughness texture."""
    template = raw(TEMPLATE)
    name = atlas.removesuffix('_Alb') + '_Nrb'
    pages = encode(template, atlas, colour)
    pages[f'Tex/{name}.bntx.zs'] = encode_page(template, name, normals, linear=True, normal_mips=True)
    for path, data in pages.items():
        maps[path] = data
        resource.need(path, max(resource.get(TEMPLATE), len(data)) + 65536)


def install_timber(maps, resource, raw):
    """One relief map for all six hulls. Leave the cloth, trim and rug neutral."""
    path = f'Tex/{TIMBER}.bntx.zs'
    if path in maps:
        return
    depth = [[0.] * 512 for _ in range(512)]
    normals = [[(128, 128, 255)] * 512 for _ in range(512)]
    for y in range(64):
        joint = (y-5) % 18
        for x in range(192):
            cut = max(0., 1 - min(joint, 18-joint)/3)
            nail = min(abs(x-14), abs(x-178))**2 + (joint-9)**2 < 5
            depth[y][x] = .25*strake_grain(x, y) - 1.65*cut + .76*nail
    for y in range(256):
        for x in range(384, 512):
            seam = (x-376) % 16
            ring = timber_ring(x, y)
            nail = (seam-4)**2 + (y % 39-19)**2 <= 2
            depth[y][x] = .27*math.sin(.47*ring) - 1.3*(seam < 2) - .68*nail
    for panel in ((0, 0, 192, 64), (384, 0, 512, 256)):
        weathered_stone.shade_panel(None, depth, normals, panel)
    maps[path] = encode_page(raw(TEMPLATE), TIMBER, normals, linear=True, normal_mips=True)
    resource.need(path, max(resource.get(TEMPLATE), len(maps[path])) + 65536)


def pigment(x, y, atlas=ATLAS):
    noise = ((x*11563 + y*8191 + x*y*521) % 31) - 15
    if x < 192 and y < 94:
        # Oxide red strakes with dark caulking, dry edges and bronze nail heads.
        joint = (y-5) % 18
        grain = strake_grain(x, y)
        base = (151, 41, 27) if y < 64 else (139, 37, 25)
        shade = 1 + .085*grain + .004*noise
        if y < 64:
            if joint == 0:
                return (72, 28, 20)
            if joint == 1:
                return (216, 112, 64)
            if (min(abs(x-14), abs(x-178)))**2 + (joint-9)**2 < 5:
                return (200, 132, 62)
        color = base
    elif x < 384:
        if x >= 192:
            color = linen(x, y, atlas)
        else:
            color = pennant(x, y) if y >= 420 else runner(x, y)
        shade = 1. + (.004*noise) - (.07 if (x+y) % 4 == 0 else 0.)
        # Weather the sun, tabby, peaks and mask prints with the same dye wash
        # across the weave. Leave Wind and Twilight at their original values.
        if x >= 192 and (atlas != NIGHT or y >= 335):
            shade *= .86 + .018*math.sin(x*.17 + math.sin(y*.08)) + .001*noise
    else:
        if y < 256:
            board, grain = divmod(x-376, 16)
            color = (51, 30, 21) if grain < 2 else (138 + 11*(board % 3), 77 + 5*(board % 3), 42)
            if (grain-4)**2 + (y % 39-19)**2 <= 2:
                color = (72, 39, 25)
        else:
            color = tuple(WOOD.values())[(x-384)//16]
            if abs(x-455.5) + abs((y-270) % 38 - 19)*.40 < 2.8:
                color = SUN
        ring = timber_ring(x, y)
        shade = .98 + .095*math.sin(1.7*ring) + .075*math.sin(.47*ring) + .003*noise
    return tuple(min(255, round(v*shade)) for v in color)


def block(pixels):
    """Fit the four opaque BC1 colours along the greatest channel spread."""
    axis = max(range(3), key=lambda k: max(c[k] for c in pixels) - min(c[k] for c in pixels))
    low, high = min(pixels, key=lambda p: p[axis]), max(pixels, key=lambda p: p[axis])

    def rgb565(c):
        return (c[0] >> 3) << 11 | (c[1] >> 2) << 5 | (c[2] >> 3)

    a, b = rgb565(high), rgb565(low)
    if a == b:
        return struct.pack('<HHI', a, b, 0)
    palette = (1, 3, 2, 0) if a > b else (0, 2, 3, 1)
    step = 3 / (high[axis]-low[axis])
    indices = sum(palette[round((p[axis]-low[axis])*step)] << (2*i) for i, p in enumerate(pixels))
    return struct.pack('<HHI', max(a, b), min(a, b), indices)


def tiled_offset(x, y, width, height):
    # This Ounc/NVN2 BNTX stores 8 x 8 BC1 blocks per 512-byte GOB.
    # Within it the block index bits are x0 y0 y1 x1 y2 x2 (low to high).
    # The older Tegra layout reverses y1 and x1 and scrambles the artwork.
    stack = min(16, 1 << (max(0, (height-1).bit_length()-3)))
    row, col = divmod(y, 8*stack)
    group = row*((width+7)//8)*stack + (x//8)*stack + col//8
    return group*512 + (x&4)*64 + (y&4)*32 + (x&2)*32 + (y&3)*16 + (x&1)*8


def textures(template, *, atlas=ATLAS):
    pixels = [[pigment(x, y, atlas) for x in range(512)] for y in range(512)]
    return encode(template, atlas, pixels)


def _normal_average(a, b, c, d):
    # Filter unit vectors, then renormalize so opposing bevels cancel to
    # a flat outward normal in distant mips, even across deep mortar.
    vector = tuple(sum(ch)-510 for ch in zip(a,b,c,d))
    length = math.hypot(*vector)
    return tuple(round(127.5 + 127.5*v/length) for v in vector) if length else (128,128,255)


def encode_page(template, atlas, pixels, *, linear=False, normal_mips=False):
    # Only the container layout is reused. Replace all levels and padding.
    info, fmt = image_info(template, ALBEDO)
    if (template[32:36], fmt, struct.unpack_from('<II', template, info+36), template[info+22],
            template[info+52]) != (b'Ounc', 0x1a06, (512, 512), 10, 4):
        raise ValueError('Unexpected skiff texture template')
    table, = struct.unpack_from('<Q', template, info+112)
    levels = struct.unpack_from('<10Q', template, table)
    size, = struct.unpack_from('<I', template, info+80)
    data = bytearray(rename_albedo(template, atlas, ALBEDO))
    if linear:
        struct.pack_into('<I', data, info+28, 0x1a01)  # linear UNORM
    data[levels[0]:levels[0]+size] = bytes(size)
    for start in levels:
        n = len(pixels)
        width = max(1, n//4)
        for y in range(width):
            for x in range(width):
                p = start + tiled_offset(x, y, width, width)
                data[p:p+8] = block([pixels[(y*4+j) % n][(x*4+i) % n] for j in range(4) for i in range(4)])
        if normal_mips:
            pixels = [[_normal_average(*pixels[j][i:i+2], *pixels[j+1][i:i+2])
                       for i in range(0,n,2)] for j in range(0,n-1,2)]
            continue
        pixels = [[tuple(sum(ch)//4 for ch in zip(*pixels[j][i:i+2], *pixels[j+1][i:i+2]))
                   for i in range(0, n, 2)] for j in range(0, n-1, 2)]
    return bytes(data)


def encode(template, atlas, pixels):
    data = encode_page(template, atlas, pixels)
    # A neutral tangent normal with a mid-grey red channel for roughness.
    info, _ = image_info(template, ALBEDO)
    table, = struct.unpack_from('<Q', template, info+112)
    start, = struct.unpack_from('<Q', template, table)
    size, = struct.unpack_from('<I', template, info+80)
    matte = bytearray(rename_albedo(template, MATTE, ALBEDO))
    struct.pack_into('<I', matte, info+28, 0x1a01)  # linear UNORM
    matte[start:start+size] = struct.pack('<HHI', 0x841f, 0x7bff, 0xaaaaaaaa)*(size//8)
    return {f'Tex/{atlas}.bntx.zs': data, f'Tex/{MATTE}.bntx.zs': bytes(matte)}
