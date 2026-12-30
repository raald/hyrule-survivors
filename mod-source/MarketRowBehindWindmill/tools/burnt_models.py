"""Dark clinker, basalt shelves and a pair of opposed elemental eyes."""
import math
import random

import snow_models as art

CINDERS = 'BurntMountain_Charred_Cinder_Soil_Alb'
BASALT = 'BurntMountain_Smoldering_LavaRock_Alb'
EYES = 'BurntMountain_Elemental_Stone_Eye_Alb'


def rgb(*channels):
    return tuple(max(0, min(255, round(v))) for v in channels)


def ash(floor=True, *, depth=None):
    rng = random.Random(7363)
    noise = art.noise_field(rng)

    def texel(x, y):
        grit = rng.random()-.5
        crumb = noise(.17*x, .17*y)
        fault = noise(.022*x, .029*y)
        warp = 3*crumb + 12*fault
        flow = noise(.013*x, .044*y+.008*x+.04*warp)
        a = noise(.021*(x+warp), .009*y) + .17*crumb
        b = noise(.009*x, .026*(y-warp)) + .07*crumb
        seam = min(abs(a), abs(b))
        shade = 19*crumb+17*flow+14*fault+39*grit-27*max(0.,1.-17*seam)
        if floor and y < 256:
            # Soot and pale streaks of ash collect between the flows.
            grey = 82 + shade + 16*noise(.06*x,.05*y)
            rust = max(0., flow+.4*fault-.12)*43
            return rgb(grey+rust+9, grey+.22*rust, grey-.12*rust-1)
        if depth is not None:
            # Follow the same cooling joints as the red seams. A glow
            # within the joint is not a raised edge.
            depth[y][x] = 3.2*flow + 2.4*fault + .75*crumb - 4.2*max(0., 1.-10*seam)**2
        basalt = 60+shade+27*max(0.,1.-abs(b-.064)*12.)
        hot = max(0.,1.-abs(a)*32)*max(0.,min(1.,flow*1.6-.32))
        return rgb(basalt+9+hot*158, basalt+hot*36, basalt+5-hot*12)
    return [[texel(x,y) for x in range(512)] for y in range(512)]


def eyes():
    rng = random.Random(691)
    noise = art.noise_field(rng)

    def texel(x, y):
        cut = noise(.11*x,.16*y)
        v = 60+25*cut+18*noise(.021*x,.059*y)+34*(rng.random()-.5)
        stone = rgb(v+3,v+1,v+7)
        if y >= 256:
            if x < 384:
                # Spalled basalt, hairline joints and old mineral stains.
                seam = abs(noise(.025*x+.12*cut,.036*y))
                vein = 37*max(0.,1.-seam*18)
                stain = noise(x*.031,y*.008)
                return rgb(v+8+stain*24-vein,v+2+stain*11-vein,v-2-vein)
            return rgb(128+v,72+v,17+v*.8)
        frost = x < 256
        u,w = ((x%256)-127.5)/116, (y-127.5)/116
        r = math.hypot(u,w)
        theta = math.atan2(w,u)
        rays = math.cos(8*theta)
        light = (117,241,255) if frost else (255,125,24)
        pale = (225,255,255) if frost else (255,236,133)
        ink = (8,21,34) if frost else (39,8,7)
        # Retain the legible pupil. Chipped enamel and broken inlay follow
        # different fault lines on the two relics.
        worn = noise(.045*x,.051*y)+.26*cut
        drift = .015*cut+.029*math.cos(3*theta)
        radius = r+drift
        if radius>.47:
            seam = min(abs(math.sin(4*theta+r*.62+.14*cut+(0 if frost else .73))),
                       abs(math.sin(3*theta-r*1.3+.21*cut)))
            if seam<.043 or worn<-.52 or radius>1.:
                return rgb(*(c*(.5 if seam<.043 else 1.12) for c in stone))
            if radius>.88:
                if radius<.916 or (radius>.961 and worn>.16):
                    return rgb(84+v,54+v,19+v*.78)
                return rgb(v*.63,v*.98,v*1.09) if frost else rgb(v*1.31,v*.74,v*.58)
            if radius>.84:
                return ink
        corona = .64+.14*rays+.025*cut if frost else .63+.11*math.sin(13*theta+7*r)-.12*w
        lid = abs(w)+.54*u*u+.15*abs(u)
        if lid < .48:
            if r < .34:
                if math.hypot(u+.12,w+.13)<.056:
                    return (255,255,255)
                if math.hypot(2.6*u,w)<.29 or r>.306:
                    return ink
                strength = .78+.18*math.sin(33*theta)+.18*cut
                return rgb(*(c*strength for c in light))
            return rgb(*(c*(.86+.13*worn) for c in pale))
        if lid < .57:
            return ink
        if r < corona or (frost and abs(math.sin(theta*4)) < .044):
            return rgb(*(c*(.87+.10*cut) for c in light))
        return rgb(*(c+.34*v for c in ink))
    return [[texel(x,y) for x in range(512)] for y in range(512)]


HEIGHT = 2.45


def shrine(frost):
    """Eroded basalt stela with a fractured nimbus around an intact target."""
    mesh = art.Mesh()
    rock, gold = (8,267,361,236), (395,264,104,240)
    rng = random.Random(483 if frost else 941)
    lean = 1 if frost else -1

    def shaft(y, w, d):
        return [(x*w+rng.uniform(-.067,.067)+lean*(y-1.6)*.092,
                 y+.035*math.cos(i*1.4)+.036*x,z*d+rng.uniform(-.026,.026))
                for i,(x,z) in enumerate(((-.7,1),(.7,1),(1,.65),(1,-.65),
                                         (.7,-1),(-.7,-1),(-1,-.65),(-1,.65)))]

    def join(a,b,panel):
        for i in range(len(a)):
            art.face(mesh,a[i-1],a[i],b[i],b[i-1],panel)

    base = shaft(-.66,1.21,.84)
    for y,width,depth,panel in [(.22,1.,.72,rock),(.4,.83,.57,rock),(.46,.79,.53,gold),
                                (.61,.72,.44,rock),(1.54,.59,.32,rock),(1.74,.7,.33,rock),
                                (2.68,.56,.27,rock)]:
        edge = shaft(y,width,depth)
        join(base,edge,panel)
        base = edge

    # Cracked silhouette, a missing shoulder and a long broken crown.
    # The disk stays concentric inside the scoring area of the arrow sensor.
    n = 20
    worn = (1.29,1.18,1.45,1.56,1.22,1.83,1.61,1.44,1.08,1.19,
            1.48,1.42,1.16,1.23,1.12,1.39,1.36,1.21,1.14,1.28)
    angles = [i*math.tau/n+rng.uniform(-.062,.062) for i in range(n)]
    radii = [worn[i if frost else (9-i)%n] for i in range(n)]
    def disc(radius,depth,wear=0.):
        ring = []
        for t,outer in zip(angles,radii):
            r = radius+wear*(outer-1.3)
            ring.append((r*math.cos(t),HEIGHT+r*math.sin(t),depth+wear*.107*math.sin(t*7)))
        return ring

    ring = disc(.01,-.53)
    for radius,z,wear in [(1.13,-.46,.69),(1.3,-.24,1.),(1.29,.21,1.),
                          (1.14,.36,.63),(.975,.43,.27)]:
        edge = disc(radius,z,wear)
        join(ring,edge,rock)
        ring = edge
    # Short remnants of the original bronze clamps still bridge some joints.
    for i in ((1,4,7,10,14,18) if frost else (0,3,8,11,15,17)):
        t = angles[i]
        def point(r,a,z):
            return r*math.cos(a),HEIGHT+r*math.sin(a),z
        for a,b,lo,hi in ((.91,1.09,.476,.446),(1.09,1.17,.446,.317)):
            mesh.quad(point(a,t-.055,lo),point(b,t-.052,hi),
                      point(b,t+.044,hi),point(a,t+.055,lo),None,1,
                      uv=((398,489),(495,489),(495,272),(398,272)))

    def uv(p):
        return (128 if frost else 384)+p[0]*110.,128-(p[1]-HEIGHT)*110.
    for radius,z in [(.64,.50),(.23,.54)]:
        edge = disc(radius,z)
        for i in range(n):
            quad = ring[i-1],ring[i],edge[i],edge[i-1]
            mesh.quad(*quad,None,uv=tuple(map(uv,quad)))
        ring = edge
    for i in range(0,n,2):
        quad = (0.,HEIGHT,.56),ring[i],ring[i+1],ring[(i+2)%n]
        mesh.quad(*quad,None,uv=tuple(map(uv,quad)))
    return mesh, [art.slab((-.84,-.45,-.58),(.84,.5,.58)),
                  art.slab((-.54,.5,-.32),(.54,1.65,.32)),
                  art.slab((-.98,1.65,-.38),(.98,3.3,.36))]


def vent():
    """Split clinker crust. The recessed hot seam uses the eye atlas's amber band."""
    rng = random.Random(1837)
    mesh = art.Mesh()
    sections = []
    for i in range(13):
        x = (i-6)*.31
        z = rng.uniform(-.31,.31)
        width = .09+.14*math.cos(x*.78)
        lip = rng.uniform(.26,.51)
        sections.append([(x,y,z+side) for side,y in
                         [(-1.1,-.82),(-.59,lip),(-width,.22),(width,.21),(.64,lip-.05),(1.2,-.81)]])
    for a,b in zip(sections,sections[1:]):
        for i in range(5):
            panel = (395,264,104,240) if i == 2 and abs(a[2][0]+b[2][0])<1.6 else (8,267,361,236)
            art.face(mesh,a[i+1],b[i+1],b[i],a[i],panel)
    for row in (sections[0],sections[-1][::-1]):
        for i in range(5):
            x,y,z = row[i]
            u,v,w = row[i+1]
            art.face(mesh,(u,-1.,w),(x,-1.,z),row[i],row[i+1],(8,267,361,236))
    return mesh


def sunstone(u,v):
    """Long quartz blades emerging directly from the drift or ash."""
    mesh = art.Mesh()
    amber, glint = (u+12,v+42,104,200), (u+39,v+9,38,19)
    for x,z,w,h,lean in [(0.,0.,.26,2.68,.11), (.31,.18,.18,1.64,.52),
                         (-.26,-.12,.21,1.92,-.53), (.04,-.29,.15,1.13,.14),
                         (.21,-.19,.10,.87,.41)]:
        def ring(r,y):
            return [(x+lean*y+w*r*math.cos(i*math.tau/6), y*h,
                     z+w*r*math.sin(i*math.tau/6)) for i in range(6)]
        rows = (ring(.94,-.77),ring(1.,.82),ring(.015,1.))
        for band,(a,b) in enumerate(zip(rows,rows[1:])):
            for i in range(6):
                j = (i+1)%6
                panel = glint if band or i%3==0 else amber
                art.face(mesh,a[j],a[i],b[i],b[j],panel)
        top = rows[-1]
        for k in (0,3):
            art.face(mesh,*(top[(k-i)%6] for i in range(4)),glint)
    return mesh


MELT = 'BurntMountain_Molten_Basalt_Flows_Alb'


def molten():
    """Braided golden seams and small rafts of cooling basalt."""
    rng = random.Random(427)
    noise = art.noise_field(rng)

    def texel(x,y):
        grain = rng.random()-.5
        a = noise(.021*x,.018*y)
        v = y + 23*a + 4*noise(.061*x,.054*y)
        u = x + 17*noise(.012*x,.018*v)
        ripple = noise(.018*u,.085*v)
        flow = noise(.012*u,.027*v) + .21*ripple
        fissure = min(abs(flow), abs(noise(.027*u,.018*v)+.14*ripple))
        heat = max(0.,1.-2.4*fissure)
        if heat<.23:
            b = 47+28*ripple+31*grain
            return rgb(b+58*heat,b*.64,b*.55)
        return rgb(207+heat*93+grain*21,16+172*heat**1.55+21*ripple,6+49*heat**5)
    return [[texel(x,y) for x in range(512)] for y in range(512)]
