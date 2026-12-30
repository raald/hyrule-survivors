"""The four watch courts and the remnants of their sea wall."""
import math
import random

import dusk_island as dusk
import hike_finish
import snow_models as art
import snow_relief as relief
import weathered_stone
from dusk_masonry import byte, quantize

ATLAS = 'DuskIsland_Forgotten_Watch_Stones_Alb'
NORMAL = ATLAS.removesuffix('_Alb') + '_Nrb'
ROSE = (256, 128, 370.)  # centre in texels and texels per metre
BAND = (256, 480, 105.)
MARKER = 'LightAges_WatchRemnant'

# Upright assemblies from the adult river. Each tuple shares one pivot
# in the source scene, including the broken top of each shorter column.
RIVER = 'ZoraRiver_Adult'
SETS = (
    (1795519723900671760, 785100856481660606, 16062299526245208562),
    (12700399052217629139, 14297171569629980072, 6965505812506088895),
    (11882063981778219105, 4495853611943636475, 8808300103115059594, 2352171968989443485),
    (17727414272900636648,),
)

# Bearing from local +Z, distance from centre, assembly, uniform scale.
PILLARS = (
    # The north-east crossing shares the column at 340° on the second island.
    ((24, 16.9, 1, .95), (227, 16.6, 3, 1.), (317, 17.4, 0, 1.)),
    ((83, 16.5, 0, .94), (193, 16.8, 3, 1.), (255, 17.2, 1, 1.), (340, 17., 2, .9)),
    ((72, 17.2, 2, .83), (159, 16.8, 0, 1.), (244, 17., 1, .95), (332, 17.2, 3, 1.)),
    ((60, 16.7, 3, 1.), (156, 17.1, 2, .86), (231, 16.8, 0, .91), (319, 17.2, 1, 1.)),
    (),
)
# The inner fragment is on the lip of the beach. The other lies in the
# shallows. Break the line of the old foundations on a different side each time.
WALLS = (
    ((99, 17.7), (278, 19.7)),
    ((228, 17.7), (54, 18.9)),
    ((32, 17.7), (289, 20.25)),
    ((359, 17.7), (106, 19.35)),
    ((29, 17.7), (257, 19.6)),
)


def relief_height(i, j):
    """Signed depth of the book's ring, four needles and shorter rays."""
    x = abs(i - 256)
    if j >= 448:
        # A low double fillet and undulating vine across the coping.
        y = abs(j - 480)
        edge = min(abs(y-21), abs(y-11*abs(math.sin(i*math.pi/45))))
        return max(0., min(1., (5.-edge)/4.))
    if j >= 256:
        return 0.
    y = abs(j - 128)
    r = math.hypot(x, y)
    if r >= 103:
        return 0.
    # A shallow moss trap at the rim, then a raised bead. The central
    # burst uses the same long needle profile as the Forgotten Codex.
    radius = abs(r - 81.)
    bead = max(0., min(1., (7.-radius)/4.))
    ray = min(x,y) + max(x,y)*.15
    spike = min((16.-ray)/4., (102.-r)/5.)
    fan = (36.-r*(.55+abs(math.sin(math.atan2(y,x)*12))))/6.
    return max(bead, min(1.35, max(spike, fan)), -.65, (r-103)/14.)


def paint():
    """Weathered limestone with chisel highlights and moss in the recesses."""
    rng = random.Random(1389)
    field = art.noise_field(rng)
    heights = [[0.] * 512 for _ in range(512)]

    def sample(i, j):
        grain = field(.30*i, .30*j)
        vein = field(.054*i, .056*j)
        cloud = field(.014*i, .017*j)
        drip = field(.115*i, .009*j)
        shade = 26*cloud + 14*vein + 11*grain + 12*drip + rng.gauss(0, 7)
        fissure = (i + .4*j + 19*cloud + 6*vein + 2*grain) % 103
        h = relief_height(i, j)
        # Keep the colour of the lichen separate from the relief. The
        # carved rose, fillets and chipped edges catch the current light.
        shade += 12*h
        heights[j][i] = 5.2*h + .75*vein + .62*grain + .44*cloud
        if fissure < 1.8 or grain < -.86:
            shade -= 54
            heights[j][i] -= 1.65
        elif fissure < 4:
            shade += 19
        # Small pits, light-catching flakes and short hairline branches.
        # Keep the rose and the carved band on their original atlas strips.
        if 256 <= j < 448:
            grit = field(.45*i, .53*j)
            shade += 7*grit + 5*field(.17*i, .41*j)
            if grit < -.81:
                shade -= 38
                heights[j][i] -= .86
            elif field(.45*i-.45, .53*j-.53) < -.81:
                shade += 31
            if 5 < fissure < 29 and abs(vein+.055*(fissure-13)+.18*grain) < .048:
                shade -= 25
                heights[j][i] -= .64
        moss = min(1., max(0., 2.6*(cloud + .38*vein + .25*grain + .24*drip - .53) - .84*h))
        return tuple(byte((1-moss)*k + moss*m + shade*(1-.46*moss))
                     for k, m in zip((127,129,122), (72, 86, 59)))

    color = [[sample(i, j) for i in range(512)] for j in range(512)]
    normals = [[None] * 512 for _ in range(512)]
    for top, bottom in ((0, 256), (256, 448), (448, 512)):
        weathered_stone.shade_panel(color, heights, normals, (0, top, 512, bottom))
    return color, normals


def install_finish(maps, resource, raw):
    finish = art.rigid.finish
    if f'Tex/{NORMAL}.bntx.zs' in maps:
        return
    template = raw(finish.TEMPLATE)
    for name, pixels in zip((ATLAS, NORMAL), paint()):
        path = f'Tex/{name}.bntx.zs'
        maps[path] = finish.encode_page(template, name, pixels, linear=name == NORMAL, normal_mips=name == NORMAL)
        resource.need(path, max(resource.get(finish.TEMPLATE), len(maps[path])) + 65536)


def dress_wall(mesh):
    art.rigid.align_tangents(mesh)
    return mesh


def frame(degrees, radius):
    angle = math.radians(degrees)
    s, c = math.sin(angle), math.cos(angle)

    def at(x, y, z):
        # Local +Z faces the court, +X runs along the shore.
        return quantize((s*(radius-z)-c*x, y, c*(radius-z)+s*x))
    return at


def slate(rng, width=145, height=156):
    return rng.randint(6, 505-width), rng.randint(262, 442-height), width, height


def face(mesh, a, b, c, d, panel, detail=0):
    if panel in (ROSE, BAND):
        # Project onto the finished stone (including cuts and tilt). The
        # horizontal and vertical axes have the same physical texel size.
        u,v,pitch = panel
        angle = math.atan2(b[2]-a[2], b[0]-a[0])
        coords = [(x*math.cos(angle)+z*math.sin(angle),y) for x,y,z in (a,b,c,d)]
        cx,cy = (sum(axis)/4 for axis in zip(*coords))
        if panel == BAND:
            pitch = min(pitch, 26/max(abs(y-cy) for _,y in coords))
        uv = [(u+pitch*(x-cx),v-pitch*(y-cy)) for x,y in coords]
        mesh.quad(a,b,c,d,None,detail=detail,uv=uv)
        return
    x, y, w, h = panel
    mesh.quad(a, b, c, d, None, detail=detail, uv=((x,y+h), (x+w,y+h), (x+w,y), (x,y)))


def pillars(scene_path, raw, maps, tables, resource, api):
    """Reference the game's river models and their matching collision meshes."""
    path = scene_path(RIVER, 'Dynamic')
    actors = {a['Hash']:a for a in api.byml.loads(raw(path))['Actors']}
    parts, registered = {}, {}
    for group in SETS:
        root = actors[group[0]]
        for key in group:
            native = actors[key]
            name = native['Gyaml']
            if (not name.startswith('Land_Zora_Pillar_') or
                    math.dist(native['Translate'],root['Translate']) > .01 or
                    native['Rotate'] != root['Rotate']):
                raise ValueError(f'Unexpected river pillar assembly at {key}')
            runtime = name.replace('Land_Zora_Pillar_', 'DuskIsland_RiverPillar_')
            # Several columns use the same foot or shaft. Register it once.
            if runtime not in registered:
                pack = api.zstool.Sarc(raw(f'Pack/Actor/{name}.pack.zs'))
                shape, = (k.split('/')[-1].split('.')[0] for k in pack.names() if '__Physical.' in k)
                output, registered[runtime] = api.static_props.make(
                    runtime, name, shape, tables, resource, raw, api, instance_headroom=128*1024)
                maps.update(output)
            parts[key] = dict(registered[runtime], source_hash=key, source_scene=path)
    art.camera_collision(list(registered), maps, resource, api)
    return parts


def pillar_sites(i):
    for bearing, radius, group, scale in PILLARS[i]:
        yield frame(bearing, radius)(0., -.32, 0.), math.radians(bearing), group, scale


def chipped_edge(mesh, lower, shoulder, upper, finish, bevel, detail):
    """Chip a short stretch of one bevel, leaving both corners and the cap intact."""
    # The placement RNG also controls the physical blocks and scattered
    # rubble. Derive the cut from the edge itself to leave those unchanged.
    seed = sum(round(32*c)*w for c,w in zip(shoulder[0], (101, 29, 71)))
    wear = random.Random(seed)
    start = wear.uniform(.12, .65)
    stops = (0., start, start+wear.uniform(.11, .23), 1.)

    def samples(edge):
        a,b = edge
        return [tuple(x+(y-x)*t for x,y in zip(a,b)) for t in stops]

    foot, rim, cap = map(samples, (lower, shoulder, upper))
    for j in (1, 2):
        # Break into the upper lip, a little deeper on one side. The
        # solid retains the old walkable outline to avoid catching feet.
        x,y,z = rim[j]
        dx,_,dz = cap[j]
        cut = wear.uniform(.28, .76)
        rim[j] = (x+(dx-x)*cut, y-wear.uniform(.035, .105), z+(dz-z)*cut)

    for bottom, top, panel in ((foot,rim,finish), (rim,cap,bevel)):
        first = len(mesh.vertices)
        u,v,w,h = panel
        for k, (a,b) in enumerate(zip(stops, stops[1:])):
            face(mesh, bottom[k], bottom[k+1], top[k+1], top[k],
                 (u+w*a, v, w*(b-a), h), max(1,detail))
        if detail == 0:
            # At long range draw the original quad with the two ends of
            # this strip. This also keeps the far basin in its index budget.
            mesh.indices[2].extend(first+i for i in (0,9,10,0,10,3))


def fragment(mesh, bodies, rng, bearing, radius, side, *, drowned, basin):
    """Build individual staggered courses. No collision stretches across a breach."""
    at = frame(bearing, radius)
    low = -1.65
    step = rng.uniform(-.51, -.25) if drowned else rng.uniform(.38, .56)
    corners = ((-1,1), (1,1), (1,-1), (-1,-1))

    def block(x, z, bottom, top, width, depth, *, detail=0, tilt=0., panel=None):
        def row(y, inset, slope):
            return [at(side*x + u*(width/2-inset), y+u*slope, z+v*(depth/2-inset))
                    for u,v in corners]
        lower = row(bottom, 0., 0.)
        # The chipped arris catches light on a narrow ring above the joints.
        inset = rng.uniform(.01,.036)
        shoulder = row(top-.062, inset, tilt)
        upper = row(top, inset+.065, tilt)
        for k in range(4):
            finish = panel if k==0 and panel else slate(rng, 176, 113)
            nxt = (k+1)%4
            bevel = slate(rng,150,22)
            if k == (1 if panel else 0):
                chipped_edge(mesh, (lower[k],lower[nxt]), (shoulder[k],shoulder[nxt]),
                             (upper[k],upper[nxt]), finish, bevel, detail)
            else:
                face(mesh, lower[k], lower[nxt], shoulder[nxt], shoulder[k], finish, detail)
                face(mesh, shoulder[k], shoulder[nxt], upper[nxt], upper[k], bevel, detail)
        if bottom > low:
            face(mesh, *lower[::-1], slate(rng), detail)
        face(mesh, *upper, slate(rng), detail)
        bodies.append((lower+shoulder+upper, width*depth*(top-bottom)))

    # Stack courses off-centre, losing a few capstones to the sea.
    for i, x in enumerate((-1.55, -.5, .58, 1.7)):
        block(x, rng.uniform(-.07,.07), low, step, 1.065, .91, tilt=.12 if i==3 else 0.)
    # A worn mark survives on the short end blocks of the sea wall.
    block(-1.38, .03, step-.015, step+.64, 1.24, .81, panel=ROSE)
    block(-.19, -.04, step-.015, step+.64, 1.12, .77, detail=1)
    if not drowned or side > 0:
        block(rng.uniform(-1.34, -.62), .02, step+.62, step+rng.uniform(1., 1.38),
              rng.uniform(.91, 1.43), .72, tilt=.12*side, panel=BAND, detail=1)
    if drowned:
        # A half-submerged return and a dislodged mooring stone.
        block(-1.61, -.94, low, .03, .76, 1.02, detail=1, tilt=.13)
        block(-1.7, -2.27, low, -.27, .7, .83, detail=1, tilt=-.21)
        block(2.81, .97, low, -.09, .93, .69, detail=1, tilt=.18)
    elif basin:
        # Turned stone, outward flutes, two carved collars and a
        # recessed cup. The far mesh retains the unbroken silhouette.
        x = side*1.22
        count = 14
        def rim(w,y,flute=0.):
            return [at(x+(w+flute*(k%2))*math.sin(k*math.tau/count),y,
                       1.42+(w+flute*(k%2))*math.cos(k*math.tau/count)) for k in range(count)]
        rings = [rim(.49,low),rim(.49,.11),rim(.35,.22),rim(.32,.33),
                 rim(.54,.42,.045),rim(.71,.7,.04),rim(.77,.74),rim(.76,.843),
                 rim(.61,.85),rim(.56,.73),rim(.36,.54)]
        for band,(a,b) in enumerate(zip(rings,rings[1:])):
            for k in range(count):
                panel = BAND if band in (1,6) else slate(rng,92,80)
                face(mesh,a[k-1],a[k],b[k],b[k-1],panel,1 if band>=8 else 0)
        bed = rings[-1]
        for k in range(0,count,2):
            face(mesh,at(x,.54,1.42),bed[k],bed[k+1],bed[(k+2)%count],slate(rng),1)
        bodies.append((rings[0][::2]+rings[7][::2],2.4))
    else:
        # A flight of steps left behind when the landing collapsed.
        for n in range(3):
            block(.7-.09*n, .76+.55*n, low, .32-.15*n, 1.46-.11*n, .57, detail=1)

    # Weather-split ballast. Each rock narrows to a differently pitched
    # crown and runs right down through the submerged shelf.
    stones = [(-2.51,.3,.57), (2.24,-.64,.52)]
    if not drowned:
        stones.append((-2.96,1.07,.42))
    for x,z,w in stones:
        w *= rng.uniform(.71, 1.07)
        def ring(y, scale):
            return [at(side*x + u*w*scale, y+rng.uniform(-.17,.17), z+v*w*scale)
                    for u,v in corners]
        base = ring(low, .79)
        middle = ring(step-.09, 1.)
        cap = ring(step+rng.uniform(.25,.55), rng.uniform(.31,.71))
        for a,b in ((base,middle),(middle,cap)):
            for k in range(4):
                face(mesh, a[k-1], a[k], b[k], b[k-1], slate(rng), 2)
        face(mesh, *cap, slate(rng), 2)
        bodies.append((base+middle+cap, 2.8*w*w*(step+.44-low)))
    return dict(base=at(0.,0.,0.), remnant='quay' if drowned else 'basin' if basin else 'steps')


def court(index):
    rng = random.Random(364+index)
    mesh, bodies = art.Mesh(), []
    beach, quay = WALLS[index]
    walls = [fragment(mesh, bodies, rng, *beach, -1 if index == 4 else 1,
                      drowned=False, basin=index in (1,3))]
    # Leave the third grove's west shore to a single native stone. Keep
    # the old footprint reserved in the planting pass for a clear view.
    if index != 2:
        walls.append(fragment(mesh, bodies, rng, *quay, (-1)**(index+1), drowned=True, basin=False))
    return mesh, bodies, dict(pillars=[], walls=walls)


def build(install, forms, level, api, parts, place):
    # Keep loose stones in the shoreline mesh, separate from the native columns.
    records = {}
    for i, ((x,z),form) in enumerate(zip(dusk.CENTERS, forms, strict=True)):
        mesh, bodies, plan = court(i)
        bounds, shape = relief.solids(bodies, api)
        label = f'WatchCourt{i+1}'
        install(label, dress_wall(mesh), [bounds], ATLAS, None, normal_map=NORMAL,
                center=(x,form['top']-level,z), terrain_shape=shape)
        for j, (base, yaw, group, scale) in enumerate(pillar_sites(i)):
            slot = j+1 if i == 0 and j >= 1 else j
            u, y, v = base
            origin = (x+u, form['top']+y, z+v)
            stack = []
            for n, key in enumerate(SETS[group]):
                part = parts[key]
                record = place(part['actor'], f'{label}/RiverPillar{slot}/{n}', origin,
                               yaw=yaw, size=(scale,)*3)
                stack.append(dict(record, **part))
            plan['pillars'].append(dict(base=base, parts=stack))
        records[label] = plan
    return records

def pass_markers(winter, put, surface, maps, tables, resource, raw, api):
    """One shared fragment, facing the trail from two verges on each slope."""
    if f'Pack/Actor/{MARKER}.pack.zs' not in maps:
        mesh, pieces = art.Mesh(), []
        fragment(mesh, pieces, random.Random(731), 0., 0., 1, drowned=False, basin=False)
        bounds, shape = relief.solids(pieces, api)
        install_finish(maps, resource, raw)
        info = art.install(MARKER, dress_wall(mesh), [bounds], maps, tables, resource, raw, api,
                           atlas=ATLAS, normal_map=NORMAL, terrain_shape=shape)
        hike_finish.outdoor_relief(maps, resource, info['model'])
        art.camera_collision([MARKER], maps, resource, api)
    # Local -Z faces the viewer. Keep the end stones off the rolling lane.
    sites = ((-65,-66,-2.31,.91), (-22,-85,2.7,1.)) if winter else (
        (-3,82,-2.4,.94), (-4,101,.94,1.07))
    return [put(MARKER, f'Watch/{i}', (x,surface(x,z)-.06,z), yaw, (scale,)*3)
            for i,(x,z,yaw,scale) in enumerate(sites)]
