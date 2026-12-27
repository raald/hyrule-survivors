"""Private snow caps and fractured slate for the pass and the skyline."""
import math
import random

import snow_models as art

ATLAS = 'SnowMountain_Blue_Slate_Frostcaps_Alb'


def paint():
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
    info = art.install(name,mesh,[bounds],maps,tables,resource,raw,api,far=True,
                       terrain_shape=shape,atlas=atlas,painter=painter)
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
