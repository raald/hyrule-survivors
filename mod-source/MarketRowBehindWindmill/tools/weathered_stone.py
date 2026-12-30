"""Tileable stacked fieldstone with separate colour and relief."""
import math
import random


def shade_panel(colour, depth, normals, box, *, wrap=False):
    """Bake cavity colour and tangent normals from one isolated height panel.

    The lighthouse repeats in both directions. Clamp atlas panels instead,
    so a joint cannot shade the soil, or a carving bleed onto another slab.
    """
    def axis(start, stop):
        def at(i):
            if wrap:
                return start + (i-start) % (stop-start)
            return max(start, min(stop-1, i))

        return [(i, at(i-1), at(i+1), at(i-3), at(i+3), at(i-9), at(i+9))
                for i in range(start, stop)]

    left, top, right, bottom = box
    columns = axis(left, right)
    for y, ya, yb, yc, yd, ye, yf in axis(top, bottom):
        row = depth[y]
        for x, xa, xb, xc, xd, xe, xf in columns:
            # +U, -V tangent space. Fine chips and a wider bevel, limited to 66°.
            u = .35*(row[xa]-row[xb]) + .29*(row[xc]-row[xd])
            v = .35*(depth[yb][x]-depth[ya][x]) + .29*(depth[yd][x]-depth[yc][x])
            w = max(1., math.hypot(u,v)/2.25)
            k = 127.5/math.hypot(u,v,w)
            normals[y][x] = tuple(round(127.5+c*k) for c in (u,v,w))

            if colour is None:  # Existing painted caulking already supplies the cavity colour.
                continue
            # Opposing heights cancel planar slopes. Darken only the beds
            # and chips, leaving directional shading to the moving lights.
            cut = 0.
            for lo, hi, a, b, weight in ((xc, xd, yc, yd, .64), (xe, xf, ye, yf, .36)):
                for p, q in ((row[hi], row[lo]), (depth[b][x], depth[a][x]),
                             (depth[b][hi], depth[a][lo]), (depth[b][lo], depth[a][hi])):
                    cut += weight * max(0., (p+q)/2-row[x]-.18)/4
            shade = .72 + .28 / (1. + .65 * cut)
            colour[y][x] = tuple(round(c * shade) for c in colour[y][x])


def noise(rng, width, height, pitch):
    """Periodic value noise, including across both edges of a texture tile."""
    nx, ny = round(width/pitch), round(height/pitch)
    grid = [[rng.uniform(-1., 1.) for _ in range(nx)] for _ in range(ny)]

    def sample(x, y):
        u, v = x*nx/width, y*ny/height
        i, j = math.floor(u), math.floor(v)
        a, b = u-i, v-j
        a, b = a*a*(3-2*a), b*b*(3-2*b)
        p, q = grid[j%ny], grid[(j+1)%ny]
        return (1-b)*((1-a)*p[i%nx]+a*p[(i+1)%nx]) + b*((1-a)*q[i%nx]+a*q[(i+1)%nx])
    return sample


def courses(rng, width, rows, columns):
    """Stagger joints in a running bond, with room for uneven stone lengths."""
    stones = []
    pitch = width/columns
    for j in range(rows):
        offset = (.23 + .5*(j%2))*pitch
        cuts = [(i + rng.uniform(-.17, .17))*pitch for i in range(columns)]
        cuts.append(cuts[0]+width)
        # Each stone has its own worn corner radius, tone, warmth and relief.
        stones.append((offset+cuts[0], [(b-cuts[0], rng.uniform(4., 10.), rng.uniform(-16., 14.),
                                         rng.uniform(-6., 8.), rng.uniform(.78, 1.15))
                                        for b in cuts[1:]]))
    return stones


def masonry(seed, height=512, rows=12, columns=7):
    """Thin joints and gently rounded faces with chips, runoff and lichen."""
    rng = random.Random(seed)
    width = 512
    cloud, grain, chips, warp, seams = [noise(rng, width, height, k) for k in (64, 2, 6, 18, 30)]
    runoff = noise(rng, width, height//8, 12)
    stones = courses(rng, width, rows, columns)
    damp = noise(random.Random(seed+128), width, height/3, 32)
    dy = height/rows
    depth, colors = [], []

    for y in range(height):
        relief, pixels = [], []
        for x in range(width):
            broad, mid, nick, grit = cloud(x,y), warp(x,y), chips(x,y), grain(x,y)
            stain = runoff(x, y/8)
            v = y + .5*dy + 2.8*seams(x,y) + 1.1*warp(x+87,y) + .75*chips(x,y+47) + .48*grit
            offset, course = stones[math.floor(v/dy)%rows]
            u = (x + 3.2*mid + 1.3*nick + .62*grit - offset)%width
            left = 0.
            for right, radius, tone, warmth, rise in course:
                if u < right:
                    break
                left = right
            # Distance inside a rounded rectangle. Erode small nicks in
            # its lip without bending the whole course around each stone.
            a = radius - min(u-left, right-u)
            b = radius - min(v%dy, dy-v%dy)
            edge = radius - math.hypot(max(a, 0.), max(b, 0.)) - min(0., max(a, b))
            edge -= max(0., 2.8*nick + 1.5*mid + .75*grit - .8)
            rim = min(1., max(0., (edge-1.05)/4.3))
            bulge = math.sqrt(rim*(2.-rim))
            belly = min(1., max(0., edge/(.47*dy)))
            # Chipped ledges, mineral veins and salt pitting.
            vein = seams(x+135,y+41) + .27*nick + .12*grit
            split = max(0., 1.-abs(vein)*20)*max(0., -mid+.23)
            pit = max(0., -grit-.42*nick-.62)
            relief.append((4.4*bulge+2.6*belly)*rise + 1.45*mid + .91*nick
                          + .43*grit - 1.8*pit - 1.45*split)
            # Wide, soft green stains run down several courses. Let the
            # damp seams carry moss sideways, with finer streaks below.
            wet = .74*damp(x + 2.5*mid, y/3) + .6*broad + .47*stain + .2*mid + .09*nick
            moss = min(1.13, max(0., 1.55*(wet-.32) + .3*(1.-rim)))
            shade = (113 + 16*broad + 14*mid + 12*nick + 11*grit + rng.gauss(0, 6)
                     + (tone+22)*bulge + 9*belly - 38*pit - 30*split - 17*max(0., stain))
            pixels.append((shade, warmth*bulge, moss, bulge))
        depth.append(relief)
        colors.append(pixels)

    for y, row in enumerate(colors):
        row_height = depth[y]
        for x, (shade, warmth, moss, bulge) in enumerate(row):
            h = depth[y][x]
            # Darken sheltered joints equally from all directions. Leave
            # bevel lighting to the rotating sun, torches and lanterns.
            neighbours = (depth[y-5][x], depth[(y+5)%height][x], row_height[x-5],
                          row_height[(x+5)%width])
            recess = max(0., sum(neighbours)*.25-h)
            light = (.65 + .35*bulge) * (1.-min(.26, .046*recess))
            hue = (shade+warmth, shade-5, shade-17-warmth)
            row[x] = tuple(min(255, max(0, round(light*(k-moss*tint))))
                           for k, tint in zip(hue, (64, 23, 58)))
    return colors, depth
