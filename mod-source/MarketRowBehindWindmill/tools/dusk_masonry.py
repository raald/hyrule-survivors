"""Dusk Island hollow lighthouse and its spiral stone walk."""
import math
import random

import snow_models as art
import snow_relief as relief
import weathered_stone

LIME = 'DuskIsland_Old_Lighthouse_Masonry_Alb'
NORMAL = LIME.removesuffix('_Alb') + '_Nrb'
BASE = .72
DECK = 28.
STEPS = 32
BELTS = (4.8, 14.82, 24.82)
REAR_BLOCK = 16
BELT_THICKNESS = .42
# Exterior actors share the tower pivot and can stand alone on other maps.
SHELL = ('Base', *(f'{part}{i}' for i in range(1, 6) for part in ('Wall', 'Windows')),
         *(f'Stringcourse{i}' for i in range(len(BELTS))), 'BrokenCrown', 'Pier0', 'Pier1')


def byte(v):
    return min(255,max(0,round(v)))


def limestone():
    """Give the mortar a broad bevel that still reads at a distance."""
    colour, depth = weathered_stone.masonry(1422)
    normals = [[None] * 512 for _ in range(512)]
    weathered_stone.shade_panel(colour, depth, normals, (0, 0, 512, 512), wrap=True)
    return colour, normals


def install_finish(maps, resource, raw):
    finish = art.rigid.finish
    template = raw(finish.TEMPLATE)
    for name, pixels in zip((LIME, NORMAL), limestone(), strict=True):
        path = f'Tex/{name}.bntx.zs'
        maps[path] = finish.encode_page(template, name, pixels, linear=name != LIME, normal_mips=name == NORMAL)
        resource.need(path, max(resource.get(finish.TEMPLATE), len(maps[path])) + 65536)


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


def curved_face(mesh, a, b, c, d, panel, sign):
    # Smooth only the curved faces. Radial cuts at the doorway,
    # windows and broken parapet retain their hard shadow lines.
    art.face(mesh, a, b, c, d, panel, mirror=sign<0)
    for k in range(len(mesh.vertices)-4, len(mesh.vertices)):
        p, _, _, flip, tex = mesh.vertices[k]
        x, z = sign*p[0], sign*p[2]
        length = math.hypot(x,z)
        normal = (x/length, 0., z/length)
        tangent = (normal[2], 0., -normal[0])
        mesh.vertices[k] = (p, normal, tangent, flip, tex)


def course(mesh, bodies, i, start, end, inner, outer, *, step=1., rise=0.):
    # Positive rotation walks from south toward east. Each annular block
    # has a closed underside and a real inner face for the climb.
    ring = [(i,inner),(i,outer),(i+step,outer),(i+step,inner)]
    def layer(y):
        return [polar(t,r,y+(rise if n>1 else 0.)) for n,(t,r) in enumerate(ring)]
    lower,upper = layer(start),layer(end)
    # Unroll the cylinder onto a periodic tile. Each pair of wedges
    # spans one tile, including the narrow jambs on either side of a slit.
    # A window and its neighbours use the very same height datum.
    span = 256. if outer > 9. else 128.
    width = min(512., step*span)
    # Put the texture seam between the piers, which straddle even wedges.
    u = min(512.-width, ((i+1)*span)%512)
    height = min(512., (end-start)*512/5)
    v = min(512.-height, (-end%5)*512/5)
    thickness = min(512., (outer-inner)*102.)
    panel = (min(u, 512.-thickness), v, thickness, height)
    for n in (1, 3):
        art.face(mesh, lower[n-1], lower[n], upper[n], upper[n-1], panel)
    curved_face(mesh, lower[3], lower[0], upper[0], upper[3], (u,v,width,height), -1)

    # A projecting belt can cross the five-metre texture boundary
    # halfway up its face. Split the UVs there, keeping one solid body.
    a,b = lower[1:3]
    seam = 5*(math.floor(start/5)+1)
    if not rise and start < seam < end and end-start <= 5.:
        c,d = ((b[0],seam,b[2]), (a[0],seam,a[2]))
        curved_face(mesh, a,b,c,d, (u,0.,width,(seam-start)*512/5), 1)
        a,b = d,c
        height = (end-seam)*512/5
        v = 512.-height
    curved_face(mesh, a,b,upper[2],upper[1], (u,v,width,height), 1)

    # Carry the pattern around the spiral, with the same radial distance
    # on the broken treads as on their neighbours.
    edge = 9.94 if 4.65 <= inner < 8. and outer <= 9.94 else outer
    uv = [(u+(width if n>1 else 0.), (edge-r)*94.) for n, (_,r) in enumerate(ring)]
    mesh.quad(*upper, None, uv=uv)
    mesh.quad(*lower[::-1], None, uv=uv[::-1])
    if bodies is not None:
        volume = .5*(outer**2-inner**2)*math.sin(step*math.tau/STEPS)*(end-start)
        bodies.append((lower+upper,volume))


def pier(mesh, bodies, i, y):
    """Clip both exposed corners, keeping the original solid behind the stonework."""
    radius = 12. - .017*y
    bevel = .125
    half = .36
    front = half - bevel * STEPS / (math.tau * radius)
    outline = [(-half, 10.5), (-half, radius-bevel), (-front, radius),
               (front, radius), (half, radius-bevel), (half, 10.5)]
    low, high = y-.15, y+4.46
    hull = [polar(i+t, r, h) for h in (low, high)
            for t, r in ((-half,10.5), (-half,radius), (half,radius), (half,10.5))]
    volume = .5*(radius**2-10.5**2)*math.sin(2*half*math.tau/STEPS)*(high-low)
    bodies.append((hull, volume))

    # Match the drum's angular coordinates across the front, then unfold
    # each chamfer and return at the same scale as the five-metre tile.
    bottom = [polar(i+t, r, low) for t, r in outline]
    top = [polar(i+t, r, high) for t, r in outline]
    scale = 512/5
    us = [256 + 256*t for t, _ in outline]
    for j in (1, 0, 4, 5):
        direction = -1 if j < 2 else 1
        k = j-direction
        us[j] = us[k] + direction * math.dist(bottom[j], bottom[k]) * scale

    # Split the entire perimeter at a wrap so no face interpolates from
    # the bottom of the texture back to its top or leaves a hanging vertex.
    seam = 5*(math.floor(low/5)+1)
    rows = [bottom]
    if low < seam < high:
        rows.append([(x, seam, z) for x, _, z in bottom])
    rows.append(top)
    for lower, upper in zip(rows, rows[1:]):
        v = (-upper[0][1] % 5) * scale
        height = (upper[0][1]-lower[0][1])*scale
        for j in range(6):
            k = (j+1) % 6
            a, b, c, d = lower[j], lower[k], upper[k], upper[j]
            panel = (us[j], v, us[k]-us[j], height)
            if j == 2:
                curved_face(mesh, a, b, c, d, panel, 1)
            elif j == 5:
                curved_face(mesh, a, b, c, d, (us[2], v, us[3]-us[2], height), -1)
            else:
                art.face(mesh, a, b, c, d, panel)

    # A broad cap and a narrow strip cover the six-sided section.
    uv = [(256 + r*math.sin(t*math.tau/STEPS)*scale, (12.2-r)*scale) for t, r in outline]
    for ids in ((0, 1, 4, 5), (1, 2, 3, 4)):
        for row, order in ((top, ids), (bottom, ids[::-1])):
            mesh.quad(*(row[k] for k in order), None, uv=[uv[k] for k in order])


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
        art.rigid.align_tangents(mesh)
        install(name,mesh,[box],LIME,None,terrain_shape=shape,normal_map=NORMAL)
    # The first ring has a 3.75 m side opening at grade. No stock
    # windmill cap, timber pieces, external stairs or balcony.
    def foot(m,b):
        for i in range(1,31):
            course(m,b,i,-.28,5.,9.85,11.02)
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
                course(m,b,i,y,y+5.,9.85,11.02-.055*ring-wear)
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
                    pier(m, b, i, level*13.8+part*4.6)
        masonry('Pier'+str(level),piers)
