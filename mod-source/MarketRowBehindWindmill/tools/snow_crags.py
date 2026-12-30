"""Private snow caps and fractured slate for the pass and the skyline."""
import math
import random

import hike_finish
import snow_models as art
import weathered_stone

ATLAS = 'SnowMountain_Blue_Slate_Frostcaps_Alb'


def paint(*, depth=None):
    """A continuous snow line with ice collecting on the lips of fissures."""
    rng = random.Random(907)
    noise = art.noise_field(rng)

    def texel(x, y):
        grit = rng.random()-.5
        chip = noise(.19*x, .17*y)
        fault = noise(.028*x, .019*y)
        warp = 10*fault + 2.5*chip + grit*1.6
        u, v = x + .24*y + warp, y - .18*x + warp
        # Intersect two families of joints. One edge is in shade, the
        # other collects powder. Coarse ledges interrupt the vertical run.
        a = noise(.027*u, .009*v) + .18*noise(.061*u, .029*v)
        b = noise(.011*u, .028*v) + .08*chip
        joint = min(abs(a), abs(b))
        shelf = noise(.011*x, .014*y)
        exposure = .35*shelf + .33*chip + .15*fault + .17*grit
        rim = max(0., 1.-abs(b-.064)*12.)
        crack = max(0., 1.-joint*21.)
        stone = 82 + 32*exposure + 14*a - 28*crack + 39*rim + 34*grit
        # The top of the panel lies across the crown. Isolated patches
        # below it collect along the same faults as the underlying rock.
        edge = 138 + 56*noise(.014*x, 0.) + 42*exposure + 18*fault
        powder = max((edge-y)/18., rim+.66*shelf+.35*chip+.16*grit-.88)
        amount = max(0., min(1., powder))
        if depth is not None:
            # Snow fills the same cracks whose lips catch the powder.
            slate = 2.8*fault + 2.3*shelf + .62*chip - 4.5*max(0., 1.-11*joint)**2
            depth[y][x] = slate*(1.-.86*amount) + 1.4*amount
        frost = 217 + 13*exposure + 14*grit - 7*crack
        return tuple(max(0, min(255, round(s*(1.-amount) + f*amount)))
                     for s,f in zip((stone*.79,stone*.91,stone+5), (frost-10,frost+3,frost+13)))

    return [[texel(x,y) for x in range(512)] for y in range(512)]


def mass(model, seed, *, sections=None):
    """Build a closed, asymmetric rock within the donor's local extents.

    The body stays in the original coordinates for fitting to the terrain.
    Successive courses share vertices even across the two reflected UV seams.
    """
    rng = random.Random(seed)
    n = 20
    # height, width, texture row
    profile = ((0.,.61,509), (.09,.86,459), (.32,.99,380), (.48,.96,321),
               (.53,.89,294), (.69,.87,228), (.79,.79,172), (.84,.71,132),
               (.91,.55,87), (.97,.31,41))
    rings = [[] for _ in profile]
    slant = rng.uniform(-.26,.26)
    phase = rng.uniform(-math.pi,math.pi)
    for i in range(n):
        theta = math.tau*(i+rng.uniform(-.17,.17))/n
        fin = .085*math.sin(3*theta+phase) + rng.uniform(-.095,.095)
        rise = rng.uniform(-.05,.05) + .07*math.cos(2*theta+phase)
        for j,(level,radius,_) in enumerate(profile):
            t = theta + .073*math.sin(5*level+phase)
            r = radius*(1+fin+rng.uniform(-.046,.046))
            h = level + (rise+rng.uniform(-.016,.016))*min(1.,level*4,(1.-level)*6)
            rings[j].append((r*math.cos(t) + slant*level,h,-r*math.sin(t)))

    lo, hi = model['ModelAabbMin'], model['ModelAabbMax']
    axes = list(zip(*(p for ring in rings for p in ring)))
    ranges = [(min(a),max(a)) for a in axes]
    def fit(point):
        return tuple(lo[k]+(v-l)/(h-l)*(hi[k]-lo[k]) for k,v,(l,h) in zip('XYZ',point,ranges))

    if sections is not None:
        sections.extend([fit(p) for p in ring] for ring in rings)
        sections.append([fit((slant,1.,0.))])

    mesh = art.Mesh()
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            k = (i+1)%n
            x, u = (3+50.6*abs(t-n//2) for t in (i,i+1))
            y,v = profile[j][2],profile[j+1][2]
            mesh.quad(*map(fit,(a[i],a[k],b[k],b[i])),None,uv=((x,y),(u,y),(u,v),(x,v)))
    for top, ring in enumerate((rings[0],rings[-1])):
        center = (slant*top, float(top), 0.)
        for i in range(0,n,2):
            cap = (center,ring[i],ring[i+1],ring[(i+2)%n])
            art.face(mesh, *map(fit,cap if top else cap[::-1]), (121,5 if top else 431,200,70))
    return mesh


def install_crag(name, mesh, bounds, shape, maps, tables, resource, raw, api, *, atlas, painter):
    """Use the same relief on both sides of the pass and on its freestanding rocks."""
    finish = art.rigid.finish
    normal = atlas.removesuffix('_Alb') + '_Nrb'
    path = f'Tex/{normal}.bntx.zs'
    if path not in maps:
        depth = [[0.] * 512 for _ in range(512)]
        colour = painter(depth=depth)
        normals = [[None] * 512 for _ in range(512)]
        weathered_stone.shade_panel(colour, depth, normals, (0, 0, 512, 512))
        finish.install_relief(atlas, colour, normals, maps, resource, raw)

    art.rigid.align_tangents(mesh)
    info = art.install(name, mesh, [bounds], maps, tables, resource, raw, api, far=True,
                       terrain_shape=shape, atlas=atlas, normal_map=normal)
    hike_finish.outdoor_relief(maps, resource, info['model'])
    return dict(info, normal_map=normal)


def install_mass(name, source, model, seed, maps, tables, resource, raw, api, *, atlas, painter):
    """Fit the rock in its own coordinates before applying the placement scale."""
    import snow_relief as relief

    sections = []
    mesh = mass(model,seed,sections=sections)
    # Use the actual rings of the exported rock. The old stock shape can
    # miss a whole face after stretching the rock to the height of a cliff.
    # A separate crown stops the lower hull bridging the sloping shoulders.
    pieces = []
    for first in range(0,len(sections)-1,2):
        points = [p for ring in sections[first:first+3] for p in ring]
        w,h,d = (max(ax)-min(ax) for ax in zip(*points))
        pieces.append((points,w*h*d*.6))
    bounds,shape = relief.solids(pieces,api)
    info = install_crag(name, mesh, bounds, shape, maps, tables, resource, raw, api,
                        atlas=atlas, painter=painter)
    return dict(info,actor=name,source_actor=source,physical=True)


def skyline(model, seed):
    """Broad, closed, wind-scoured ridge with an off-centre pair of shoulders."""
    mesh = art.Mesh()
    rng = random.Random(seed)
    phase = rng.uniform(-math.pi,math.pi)
    lean = rng.uniform(-.24,.24)
    # Two rows of ridges share the same four meshes. Fluting
    # runs down the full height. Keep the snow line independent of the crest.
    profile = ((0.,1.02,508),(.24,1.,440),(.47,.92,352),(.68,.81,251),
               (.79,.73,188),(.89,.59,128),(.96,.41,73),(.99,.23,28))
    n = 24
    rings = [[] for _ in profile]
    for i in range(n):
        t = i*math.tau/n
        fluting = .048*math.cos(7*t+phase)+.055*math.sin(4*t)+rng.uniform(-.046,.046)
        spur = .12*math.sin(2*t+phase)+.064*math.cos(3*t-.6)
        for j,(h,r,_) in enumerate(profile):
            a = t+.07*math.sin(5*h+phase)
            radius = r*(1.+fluting+spur*.52)
            height = h+min(h*2.5,1.,(1.-h)*5.)*(spur*.86+fluting*.5)
            rings[j].append((radius*math.cos(a)+lean*h, height, -radius*math.sin(a)+.11*h))
    lo,hi = model['ModelAabbMin'],model['ModelAabbMax']
    axes = list(zip(*(p for ring in rings for p in ring)))
    def fit(p):
        return tuple(lo[k]+(v-min(axis))/(max(axis)-min(axis))*(hi[k]-lo[k])
                     for k,axis,v in zip('XYZ',axes,p))
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            k = (i+1)%n
            x,u = (4+84*abs(v%12-6) for v in (i,i+1))
            y,v = profile[j][2],profile[j+1][2]
            mesh.quad(*map(fit,(a[i],a[k],b[k],b[i])),None,uv=((x,y),(u,y),(u,v),(x,v)))
    for top,ring in enumerate((rings[0],rings[-1])):
        for i in range(0,n,2):
            cap = ((lean*top,float(top),.11*top),ring[i],ring[i+1],ring[(i+2)%n])
            art.face(mesh,*map(fit,cap if top else cap[::-1]),(135,5 if top else 431,200,74))

    # Average the lighting across UV boundaries, including the snow cap.
    shared = {}
    for p,normal,*_ in mesh.vertices:
        shared.setdefault(p,[]).append(normal)
    smooth = {p:art.rigid.unit(tuple(map(sum,zip(*values)))) for p,values in shared.items()}
    mesh.vertices = [(p,smooth[p],t,sign,uv) for p,_,t,sign,uv in mesh.vertices]
    return mesh


PASS_RIDGE = 'SnowMountain_PassRidge'


def pass_ridge():
    """A closed slate spur with a through-cut for the two stone portals."""
    mesh, pieces = art.Mesh(), []
    steps = 12
    spans = 32
    rng = random.Random(642)

    def column(i, side):
        # The first course is buried in the arch surround. The two
        # spring lines follow the incline of the existing vault.
        angle = math.pi * max(-10, min(i, 10)) / 20
        sin, cos = math.sin(angle), math.cos(angle)
        leg = max(0, abs(i) - 10) / 6
        inner = 2.84 + 2.9 * cos - 0.43 * side
        crest = 9 + 12 * cos + 2.4 * math.sin(0.57 * i - 1) + 1.1 * math.sin(1.7 * i)
        points = []
        for k in range(steps + 1):
            t = k / steps
            relief = math.sin(math.pi * t)
            x = (2.88 + 15.12 * t) * sin + 1.6 * t * cos
            y = (inner + (crest - inner) * t) * (1 - leg) - 6 * leg
            # Flute the rock vertically across courses so the grain
            # continues past the arch instead of radiating from it.
            x += relief * rng.uniform(-0.34, 0.34) * sin
            y += relief * rng.uniform(-0.44, 0.44) * cos
            rib = 0.93 * math.sin(0.84 * x + 0.14 * y + side)
            ledge = 0.54 * math.cos(1.56 * y - 0.26 * x)
            z = 5.55 - 4.77 * t ** 2 + relief * (
                2.98 * sin ** 2 + rib + ledge + rng.uniform(-0.38, 0.38)
            )
            points.append((x, y, side * z))
        return points

    front, back = (
        [column(i - spans // 2, side) for i in range(spans + 1)] for side in (1, -1)
    )
    for i in range(spans):
        u, v = (6 + 62 * abs(j % 16 - 8) for j in (i, i + 1))
        for face in (front, back):
            for k in range(steps):
                a, b = face[i], face[i + 1]
                panel = a[k], b[k], b[k + 1], a[k + 1]
                uv = [(256 + 13.4 * x, 398 - 16 * y) for x, y, _ in panel]
                mesh.quad(*panel, None, flip=face is back, uv=uv)
        # Connect the two faces across the snow line and inside the bore.
        for k, s, t in ((steps, 20, 72), (0, 500, 198)):
            mesh.quad(front[i][k], front[i + 1][k], back[i + 1][k], back[i][k],
                      None, flip=k == 0, uv=((u, s), (v, s), (v, t), (u, t)))
    for i in (0, spans):
        for k in range(steps):
            mesh.quad(front[i][k], front[i][k + 1], back[i][k + 1], back[i][k],
                      None, flip=i == spans, uv=((6, 480), (60, 480), (60, 205), (6, 205)))

    # Soften the broad faces, keeping some edge light on broken rock.
    normals = {}
    for p, n, *_ in mesh.vertices:
        normals.setdefault(p, []).append(n)
    mean = {p: art.rigid.unit(tuple(map(sum, zip(*ns)))) for p, ns in normals.items()}
    mesh.vertices = [
        (p, art.rigid.unit(art.rigid.mix(n, mean[p], 0.58)), tangent, sign, uv)
        for p, n, tangent, sign, uv in mesh.vertices
    ]

    # Split the solid around the opening. A single hull would seal the tunnel.
    for i in range(0, spans, 2):
        for lo, hi in ((0, 3), (3, 7), (7, steps)):
            pts = [p for face in (front, back) for col in face[i:i + 3] for p in col[lo:hi + 1]]
            volume = math.prod(max(axis) - min(axis) for axis in zip(*pts))
            pieces.append((pts, 0.6 * volume))
    return mesh, pieces
