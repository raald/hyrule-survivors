"""Dusk Island hollow lighthouse and its spiral stone walk."""
import math
import random

import snow_models as art
import snow_relief as relief

LIME = 'DuskIsland_Old_Lighthouse_Masonry_Alb'
SEAL = 'DuskIsland_Shutter'
BASE = .72
DECK = 28.
STEPS = 32
BELTS = (4.8, 14.82, 24.82)
REAR_BLOCK = 16
BELT_THICKNESS = .42


def byte(v):
    return min(255,max(0,round(v)))


def limestone():
    """Coursed stone with chipped mortar, damp patches, and lichen."""
    rng = random.Random(1422)
    field = art.noise_field(rng)
    tones = [[rng.uniform(-20.,16.) for _ in range(6)] for _ in range(12)]
    # Hairline cracks cross courses. Deeper missing corners expose dark
    # mortar, and vertical runoff streaks form under the chipped edges.
    cuts = [(rng.randrange(512),rng.randrange(430),rng.randrange(44,118)) for _ in range(24)]
    cracks = [set() for _ in range(512)]
    for x,y,n in cuts:
        drift = rng.uniform(-.72,.72)
        for k in range(n):
            x += drift+rng.choice((-1,0,0,1))
            cracks[(y+k)%512].add(round(x)%512)
    def sample(i,j):
        vein = field(i*.056,j*.056)
        pock = field(i*.24,j*.24)
        broad = field(i*.012,j*.017)
        stain = field(i*.087,j*.009)
        y = j + 2.8*vein+1.1*pock
        row = math.floor(y*12/512)
        x = i+row*43+4.1*vein+1.7*pock
        a,b = x%(512/6),y%(512/12)
        edge = min(a,512/6-a,b,512/12-b)
        shade = 139 + tones[row%12][math.floor(x*6/512)%6]+19*broad+16*vein+12*pock+rng.gauss(0,7)
        chip = edge - max(0.,2.8*pock+2.2*vein+.8*stain)
        if chip<1.6:
            shade *= .41
        elif chip<4.2:
            shade += 24 if min(a,b)<4.2 else -28
        if i in cracks[j] or pock<-.81:
            shade *= .46
        elif (i+1)%512 in cracks[j]:
            shade += 20
        moss = max(0.,broad+.39*vein+.23*pock+.42*stain-.18)*60
        shade -= max(0.,stain)*24
        return byte(shade-moss),byte(shade*.95-.4*moss),byte(shade*.83-.76*moss)
    return [[sample(i,j) for i in range(512)] for j in range(512)]


def quantize(point):
    # Both the half-float vertices and the physics hulls use this grid.
    return tuple(round(v*32)/32 for v in point)



KNOLL = 'DuskIsland_GroveKnoll'
SHELF = 'DuskIsland_Shoal'
TURF = 'DuskIsland_Jungle_CanopyFloor_Mat_Alb'


def canopy_floor():
    """Mottled leaf litter, contrasting blade tips and rippled wet sand."""
    rng = random.Random(127)
    field = art.noise_field(rng)

    def sample(i, j):
        broad = field(i*.019, j*.019)
        grain = field(i*.27, j*.17)
        grain += .48*rng.gauss(0.,1.)
        if j>365:
            crest = math.sin(j*.68+1.6*broad+.8*grain)
            sand = 12*broad+7*crest+7*grain
            color = (181+sand,153+sand,101+sand)
        elif j>295:
            blade = (j-296)/69
            vein = 13*math.cos(i*.28)+7*grain
            color = (27+63*blade+vein,63+75*blade+vein,30+17*blade+vein)
        else:
            light = 16*broad+12*field(i*.055,j*.067)+10*grain
            moss = field(i*.017+9,j*.009)
            color = (73+light+15*moss,108+light,44+.59*light)
        return tuple(map(byte,color))
    image = [[sample(i,j) for i in range(512)] for j in range(512)]
    for _ in range(950):
        x,y = rng.randrange(6,506),rng.randrange(6,290)
        a = rng.uniform(-math.pi,math.pi)
        shade = rng.choice((-26,18,26))
        for t in range(-4,5):
            u,v = round(x+t*math.cos(a)),round(y+t*math.sin(a))
            image[v][u] = tuple(byte(k+shade) for k in image[v][u])
    return image


def landform(shoal):
    """Use the same quantized diagonal for every draw and physics triangle."""
    mesh, cells = art.Mesh(), []
    rings = ((12.,-.22),(17.,-.30),(21.,-.44),(24.,-.85),(28.,-2.8),(33.,-6.75)) if shoal else (
        (0.,2.14),(1.4,2.01),(2.6,1.66),(3.8,1.13),(5.,.53),(6.1,.19),(6.85,-.16))
    sectors = 24

    def point(band, i):
        a = math.tau*i/sectors
        r,h = rings[band]
        if shoal:
            h += .075*math.sin(5*a+band*.6)
        else:
            r *= 1+.079*math.cos(3*a+.3)+.043*math.sin(5*a+band*.28)
            h += .105*math.sin(3*a+band*.34)*math.sin(math.pi*band/6)
        x = r*math.sin(a) + (0 if shoal else -.8+.13*r)
        z = r*math.cos(a) * (1 if shoal else .88)
        return quantize((x,h,z))

    for j in range(len(rings)-1):
        for i in range(sectors):
            a,b,c,d = point(j,i),point(j+1,i),point(j+1,i+1),point(j,i+1)
            cells.append([a,b,c])
            if a!=d:
                cells.append([a,c,d])
            if shoal:
                u = 8+((117*i+35*j)%280)
                uv = ((u,377),(u,499),(u+182,499),(u+182,377))
            else:
                uv = tuple((256+29*x,147+20*z) for x,_,z in (a,b,c,d))
            mesh.quad(a,b,c,d,None,uv=uv)
    if not shoal:
        # Tie each spray to the actual triangle so that even the lowest
        # leaves disappear together with their hill on the alternate visit.
        rng = random.Random(448)
        for tri in rng.sample(cells[:-sectors*2], 44):
            x,y,z = [sum(v)/3 for v in zip(*tri)]
            turn = rng.uniform(0, math.tau)
            for k in range(3):
                a = turn+math.tau*k/3
                u,v = math.sin(a),math.cos(a)
                w = rng.uniform(.048,.12)
                h = rng.uniform(.25,.68)
                leaf = ((x-w*v,y-.12,z+w*u),(x+w*v,y-.12,z-w*u),
                        (x+.31*u+.04*v,y+h,z+.31*v-.04*u),(x+.31*u-.04*v,y+h,z+.31*v+.04*u))
                for flip in (False,True):
                    mesh.quad(*leaf,None,detail=1,uv=((20,303),(44,303),(39,358),(25,358)),flip=flip)
    return mesh, cells


def landforms(models,maps,tables,resource,raw,api):
    for name in (KNOLL,SHELF):
        mesh,cells = landform(name==SHELF)
        bounds,shape = relief.collision(cells,api)
        models[name] = art.install(name,mesh,[bounds],maps,tables,resource,raw,api,far=True,
                                   atlas=TURF,painter=canopy_floor,terrain_shape=shape,
                                   material='Material_Grass' if name==KNOLL else 'Material_Sand')


def polar(i,r,y):
    angle = i*math.tau/STEPS
    return quantize((r*math.sin(angle),y,r*math.cos(angle)))


def course(mesh, bodies, i, start, end, inner, outer, *, step=1., rise=0., brick=1.):
    # Positive rotation walks from south toward east. Each annular block
    # has a closed underside and a real inner face for the climb.
    ring = [(i,inner),(i,outer),(i+step,outer),(i+step,inner)]
    def layer(y):
        return [polar(t,r,y+(rise if n>1 else 0.)) for n,(t,r) in enumerate(ring)]
    lower,upper = layer(start),layer(end)
    u = (int(i*47)+int(start*53))%228
    panel = (u+6,8,252,min(496,round(124*brick*(end-start))))
    for n in range(4):
        art.face(mesh,lower[n-1],lower[n],upper[n],upper[n-1],panel)
    art.face(mesh,*upper,(u+6,24,237,381))
    art.face(mesh,*lower[::-1],(u+6,24,237,381))
    if bodies is not None:
        volume = .5*(outer**2-inner**2)*math.sin(step*math.tau/STEPS)*(end-start)
        bodies.append((lower+upper,volume))


def flight(index):
    """Keep the seven spawn bindings but roll a pair alongside each trio."""
    bat = ('Keese', 'Keese_Ice', 'Keese_Fire')[index]
    deck = ('Bubble_Blue', 'Guay_Fixed', bat)
    trio = (deck[index],)
    pair = tuple(kind for kind in deck if kind != trio[0])
    for slot,types in enumerate((trio,trio,trio,pair,pair)):
        for variant,kind in enumerate(types):
            yield f'Guard{slot}_{variant}', slot, variant if len(types)>1 else None, kind


def elevation(step):
    # Four level wedges for a fight, one for a broken tread. All three
    # runs have the same total rise and meet the lantern floor exactly.
    band, tick = divmod(step,24)
    climb = tick - min(max(tick-3,0),4) - min(max(tick-16,0),1)
    return DECK/3*(band+climb/19)


def tread(i):
    """The middle breach is a short level jump. The other two retain a ledge."""
    band,step = divmod(i,24)
    if step==16 and band==1:
        return None
    inner,outer = 4.65,9.94
    if step in (15,16,17):
        if band==2:
            outer = (9.,7.1,8.35)[step-15]
        else:
            inner = (5.7,7.22,5.25)[step-15]
    return inner,outer


def tower(install,api):
    def masonry(name,build):
        mesh,bodies = art.Mesh(),[]
        build(mesh,bodies)
        box,shape = relief.solids(bodies,api)
        install(name,mesh,[box],LIME,limestone,terrain_shape=shape)
    # The first ring has a 3.75 m side opening at grade. No stock
    # windmill cap, timber pieces, external stairs or balcony.
    def foot(m,b):
        for i in range(1,31):
            course(m,b,i,-.28,5.,9.85,11.02,brick=.72)
        course(m,b,-1,4.35,5.,9.85,11.02,step=2.)
    masonry('Base',foot)
    for ring in range(1,6):
        def wall(m,b):
            y = ring*5.
            for i in range(STEPS):
                if (i-ring*3)%8==0:
                    continue
                # Broken outer faces and uneven projections catch sunlight.
                wear = .065*((13*i+7*ring)%5)
                course(m,b,i,y,y+5.,9.85,11.02-.055*ring-wear,brick=.79)
        def slits(m,b):
            y = ring*5.
            for i in range(ring*3%8,STEPS,8):
                course(m,b,i,y,y+1.55,9.85,10.96)
                course(m,b,i,y+3.65,y+5.,9.85,10.96)
                for side in (0.,.67):
                    course(m,b,i+side,y+1.55,y+3.65,9.85,10.96,step=.33)
        masonry('Wall'+str(ring),wall)
        masonry('Windows'+str(ring),slits)
    # Two and a quarter circuits, then a flat fan leading onto the
    # lantern floor. The inside edge overlooks an open central well.
    for band in range(3):
        def walk(m,b):
            for i in range(24*band,24*(band+1)):
                edge = tread(i)
                if edge:
                    y = elevation(i)
                    course(m,b,i,y-.58,y,*edge,rise=elevation(i+1)-y)
        masonry('Ascent'+str(band),walk)
    def lantern(m,b):
        for i in range(8,25):
            course(m,b,i,DECK-.68,DECK,4.65,9.94)
    masonry('Lantern',lantern)
    def dais(m,b):
        for i in range(32):
            course(m,b,i,DECK-.68,DECK,.58,4.65)
        # One solid keystone fully closes the centre of the well.
        square = [(-.62,DECK+.02,-.62),(-.62,DECK+.02,.62),(.62,DECK+.02,.62),(.62,DECK+.02,-.62)]
        art.face(m,*square,(14,14,244,244))
        b.append((square+[(x,y-.68,z) for x,y,z in square],1.04))
    masonry('Keystone',dais)
    # A low stone kerb on the exposed turns leaves the full outer
    # fighting lane open. Stop before the lantern-room floor.
    for band in range(3):
        def rim(m,b):
            for i in range(24*band,24*(band+1)):
                edge = tread(i)
                if edge and edge[0]==4.65:
                    y = elevation(i)
                    course(m,b,i,y-.38,y+.41,4.42,4.81,rise=elevation(i+1)-y)
        masonry('Coping'+str(band),rim)
    for j in range(3):
        def belt(m,b):
            y = BELTS[j]
            for i in range(32):
                if (i+j*7)%13 not in (2,3):
                    # Keep a full projecting stone under the middle pickup.
                    # Its solid and its visible top share these four corners.
                    outer = 11.38-.105*j-.085*(i%3)
                    if j == 1 and i == REAR_BLOCK:
                        outer = 12.35
                    course(m,b,i,y,y+BELT_THICKNESS,10.38,outer)
        masonry('Stringcourse'+str(j),belt)
    def parapet(m,b):
        for i in range(32):
            h = (.64,1.32,1.08,.38,.26,.38,1.51,1.63)[i%8]
            if i in (4,5,13,20,21,28):
                h += 2.7
            course(m,b,i,30.,30.+h,9.7,10.84)
    masonry('BrokenCrown',parapet)
    # Offset lower courses and raised buttresses catch grazing light.
    for level in range(2):
        def piers(m,b):
            for i in range(2,32,4):
                for part in range(3):
                    y = level*13.8+part*4.6
                    course(m,b,i-.36,y-.15,y+4.46,10.5,12.-.017*y,step=.72)
        masonry('Pier'+str(level),piers)
    def seal(m,b):
        for j in range(6):
            course(m,b,-1.02,j*.75-.04,(j+1)*.75,9.96,10.72,step=2.04)
    masonry('Shutter',seal)
