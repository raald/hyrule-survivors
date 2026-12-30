"""Small rigid winter scenery sharing one painted texture and all three draw distances."""
import math
import random

import skiff_model as rigid
from skiff_model import Mesh

# The stock HeavySnow:Terrain mapping selects Snow for sound and effects.
POWDER = 'Material_HeavySnow_Terrain'
SURFACE_LIFT = 3/64
ATLAS = 'SnowMountain_Windblown_Frost_Rock_Alb'
# BC1 panels, inset to leave room for the lower mip levels.
SNOW = (6, 6, 500, 244)
ROCK = (6, 262, 405, 244)
BARK = (420, 262, 32, 244)
OCHRE = (463, 262, 42, 244)


def noise_field(rng):
    grains = [[rng.uniform(-1.,1.) for _ in range(128)] for _ in range(128)]

    def noise(u,v):
        x,y = math.floor(u),math.floor(v)
        a,b = u-x,v-y
        a,b = a*a*(3.-2.*a),b*b*(3.-2.*b)
        row,next_row = grains[y%128],grains[(y+1)%128]
        return ((1.-b)*((1.-a)*row[x%128]+a*row[(x+1)%128]) +
                b*((1.-a)*next_row[x%128]+a*next_row[(x+1)%128]))

    return noise


def paint():
    """Wind ripples, cleaved blue slate, timber and saffron trail cloth."""
    rng = random.Random(391)

    # Irregular powder and exposed rock. A periodic sine pattern
    # turned into very visible stripes when viewed from the upper pass.
    noise = noise_field(rng)

    def pigment(x, y):
        grain = rng.random()-.5
        if y < 256:
            frost = noise(.045*x,.05*y)
            drift = noise(.013*x+.009*y,.026*y+.003*x+.26*frost)
            # Shallow, broken wind lips with blue shade on the lee side.
            bend = .073*y+.012*x+1.24*drift+.25*frost
            ridge = noise(.021*x,bend)
            lip = max(0.,1.-abs(ridge-.24)*6)-max(0.,1.-abs(ridge+.02)*7)
            value = grain*19 + 7.5*drift + 5.2*frost + 4*noise(x*.22,y*.26) + 10*lip
            return (int(211+value),int(223+value*.89),int(232+value*.74))
        if x < 416:
            seam = noise(x*.038,y*.033) + .21*noise(x*.16,y*.19)
            layer = noise(x*.025+.008*y,y*.083+seam*.51)
            value = 96+22*layer+13*noise(x*.08,y*.12)+grain*41-32*max(0.,1.-abs(seam)*11)
            return (int(value*.8),int(value*.91),int(value+5))
        elif x < 458:
            color = (95, 62, 42)
            shade = 1.+grain*.34+.21*math.sin(x*.99+math.sin(y*.081))
        else:
            # Dark edging and a pale split chevron read against white snow.
            edge = min(y-262,506-y)
            fold = abs(abs(y-384)-4.5*(x-471))
            color = (88,60,28) if edge < 15 else (235,173,29)
            if fold < 10 and edge > 21:
                color = (255,234,140)
            if 9 < edge < 14 and x%6 < 3:
                color = (245,199,66)
            shade = .97 + grain*.14 + .07*math.cos(x*.4)
        return tuple(min(255,round(c*shade)) for c in color)

    return [[pigment(i, j) for i in range(512)] for j in range(512)]


def face(mesh, a, b, c, d, panel, mirror=False):
    x, y, w, h = panel
    if mirror:
        x, w = x+w, -w
    mesh.quad(a, b, c, d, None, uv=((x, y+h), (x+w, y+h), (x+w, y), (x, y)))


def _between(a, b, c, d):
    """Catmull-Rom midpoint through two measured sections b and c."""
    return tuple((9*(u+v)-l-r)/16 for l,u,v,r in zip(a,b,c,d))


def _refine(points):
    out = []
    for i, (start, end) in enumerate(zip(points, points[1:])):
        out.extend((start, _between(points[max(i-1,0)], start, end, points[min(i+2,len(points)-1)])))
    return [*out, points[-1]]


def _section(station, overhang):
    x,y,z,width,height = station
    def profile(outer):
        # The crown wanders across the rock instead of following the centreline.
        ridge = 1.3*math.sin(x*.29)+.5*math.sin(x*.88)
        if outer:
            points = [(-width-4.,-4.), (-width-4.45,2.), (-width-3.1,height*.85),
                      (-width+.3,height+2.35), (ridge,height+4.55+.58*math.cos(.51*x)),
                      (width-.2,height+2.55), (width+2.85,height*.89),
                      (width+4.4,2.), (width+4.65,-4.)]
        else:
            points = [(-width+.25,-3.), (-width,2.2), (-width+.05,height*.64),
                      (-width*.61,height*.9), (ridge*.44,height), (width*.58,height*.91),
                      (width-.34,height*.64), (width,2.), (width,-3.)]
        arc = []
        for j,(offset,rise) in enumerate(_refine(points)):
            # Flare the lips at each mouth. Keep all the detail away from
            # the walking line and use world X for the shared centre seam.
            crown = math.sin(math.pi*j/16)
            ripple = math.sin(.65*x+.84*j)+.36*math.cos(1.4*x-.95*j)
            reach = (1.42 if outer else .45)*crown + .31*math.sin(j*1.77)
            arc.append((x+overhang*reach, y+rise+.29*ripple*crown,
                        z+offset+.32*math.cos(x*.45+j*1.24)))
        return arc
    return profile(False), profile(True)


def vault_sections(stations, *, west=True, east=True):
    points = _refine(stations)
    for i, point in enumerate(points):
        lip = -1. if west and i == 0 else 1. if east and i == len(points)-1 else 0.
        yield point, _section(point, lip)


def vault(stations, *, west, both=False, flare=True):
    """Carve a rounded passage with a continuous snow crest and a rough soffit."""
    mesh = Mesh()
    boxes = []
    # Follow the curved walls in metre spans. Sink each end into the
    # next, including the meeting of the two independently drawn halves.
    for a,b in zip(stations,stations[1:]):
        for j in range(4):
            t = (j+.5)/4
            x,y,z,w,h = rigid.mix(a,b,t)
            half = (b[0]-a[0])/8+.045
            floor = min(a[1],b[1])-3.
            left,right = z-w+.25,z+w
            top = y+h+.136*((1.-t)*math.cos(.63*a[0])+t*math.cos(.63*b[0]))
            boxes.extend((slab((x-half,floor,left-3.5),(x+half,top+1.,left+.12)),
                          slab((x-half,floor,right-.12),(x+half,top+1.,right+3.5)),
                          slab((x-half,top-.7,left-.5),(x+half,top+3.7,right+.5))))

    rings = [ring for _, ring in vault_sections(stations, west=flare and west, east=flare and (both or not west))]
    end = len(rings)-1
    # Share vertices through the curves. The seam between stone and snow
    # needs separate UVs, but both materials have the same surface normals.
    def fold(i):
        return abs(i%8-4)/4
    edges = {}
    def strip(side, first, last, panel):
        u,v,w,h = panel
        grid = []
        for i,ring in enumerate(rings):
            row = []
            for j in range(first,last+1):
                along = rigid.sub(rings[min(end,i+1)][side][j],rings[max(0,i-1)][side][j])
                across = rigid.sub(ring[side][min(16,j+1)],ring[side][max(0,j-1)])
                normal = rigid.unit(rigid.cross(along,across) if not side else rigid.cross(across,along))
                row.append(len(mesh.vertices))
                tex = (u+w*fold(i),v+h*fold(j))
                mesh.vertices.append((ring[side][j],normal,rigid.unit(along),side,tex))
            grid.append(row)
        for j in (0,16):
            if first <= j <= last:
                edges[side,j] = [row[j-first] for row in grid]
        # Preserve every transverse sample on all three levels, including
        # the join between halves when one switches draw distance first.
        for indices,stride in zip(mesh.indices,(1,2,4)):
            for i in range(0,end,stride):
                a,b = grid[i],grid[min(i+stride,end)]
                if side:
                    a,b = b,a
                for j in range(last-first):
                    indices.extend((a[j],b[j],b[j+1],a[j],b[j+1],a[j+1]))
    strip(0,0,16,ROCK)
    strip(1,0,4,ROCK)
    strip(1,4,12,SNOW)
    strip(1,12,16,ROCK)
    # Close the two feet where the slope falls away beneath the vault.
    for j in (0,16):
        a,b = edges[0,j],edges[1,j]
        if j:
            a,b = b,a
        for indices,stride in zip(mesh.indices,(1,2,4)):
            for i in range(0,end,stride):
                k = min(i+stride,end)
                indices.extend((a[i],b[i],b[k],a[i],b[k],a[k]))
    for first in ((True, False) if both else (west,)):
        inner,outer = rings[0 if first else -1]
        for j in range(16):
            quad = (inner[j], inner[j+1], outer[j+1], outer[j])
            face(mesh, *(quad if first else quad[::-1]), ROCK)
    return mesh, boxes


def marker():
    mesh = Mesh()

    def rim(n, r, h):
        return [(r*math.cos(math.tau*i/n), h, r*math.sin(math.tau*i/n)) for i in range(n)]

    def ring(mesh, lower, upper, panel):
        for i in range(len(lower)):
            j = (i+1) % len(lower)
            face(mesh, lower[j], lower[i], upper[i], upper[j], panel, i%2)

    ring(mesh, rim(8,.095,-.26), rim(8,.066,2.25), BARK)
    ring(mesh, rim(8,.073,1.33), rim(8,.074,2.17), OCHRE)
    ring(mesh, rim(8,.105,2.20), rim(8,.008,2.33), SNOW)
    # Match the desert flag material's two wind channels. The free tip
    # follows the gust and the lower hem curls away from the top edge.
    def cloth(u, v):
        return (.05+1.23*u, 2.145-.46*v-.085*u+.034*u*math.sin(7*u),
                .09*u*math.sin(9*u+v*.85))
    left, top, width, height = OCHRE
    for i in range(13):
        for j in range(6):
            panel = [(i/13,j/6),((i+1)/13,j/6),((i+1)/13,(j+1)/6),(i/13,(j+1)/6)]
            for side in (panel,panel[::-1]):
                start = len(mesh.vertices)
                mesh.quad(*(cloth(u,v) for u,v in side),None,
                          uv=[(left+width*u,top+height*v) for u,v in side])
                for k,(u,v) in enumerate(side):
                    ease = u*u*(3-2*u)
                    mesh.wind[start+k] = (ease, min(u*5.,1.)*v**4, 0., 1.)
    return mesh


def foundation(outline):
    """Cover exposed sides of the eastern shelf below the playable plane."""
    mesh = Mesh()
    for (x,y,z),(u,v,w) in zip(outline,outline[1:]):
        levels = (0.,3.,15.,38.,70.,110.)
        for k,(a,b) in enumerate(zip(levels,levels[1:])):
            face(mesh,(x,y-b,z),(u,v-b,w),(u,v-a,w),(x,y-a,z),SNOW if not k else ROCK,k%2)
    return mesh


def cliff(stations, seed, sections):
    """Solid rock between shelves, including the rear, underside and both ends."""
    mesh = Mesh()
    rng = random.Random(seed)
    previous = None
    for x, low, high in stations:
        span = high-low
        # Meet the upper sheet at its exact vertex. Roll the snow down
        # the face, tapering the whole lip to a buried toe in the saddle.
        rise = min(1., max(0., span/3.))
        jut = rng.uniform(.46,1.12)*rise
        row = [(x,low-2.,jut+.62), (x,low+.09*span-.48,jut+.38),
               (x,low+.49*span-.32,jut+.19), (x,high-.19*span-.22,jut+.12),
               (x,high-.14*rise-.035,jut*.75+.06), (x,high,0.), (x,high-.55,-.56),
               (x,low-2.,-.56)]
        # Only the rendered skin sits above the walkable surface. The
        # collision row must meet the contact plane, including at a jump.
        sections.append(row)
        row = [(u,y+SURFACE_LIFT,v) for u,y,v in row]
        if previous:
            shallow = max(span, previous[5][1]-previous[0][1]-2.) <= 3.
            for i in range(len(row)):
                j = (i+1)%len(row)
                face(mesh, previous[i],row[i],row[j],previous[j],
                     SNOW if shallow or i in (0,3,4,5) else ROCK, i%2)
        if x in (stations[0][0],stations[-1][0]):
            # Strip from the front to the back, with opposite winding at
            # the two ends. Keep the caps in the far index buffer too.
            for i in range(3):
                quad = (row[i],row[i+1],row[-i-2],row[-i-1])
                face(mesh, *(quad if x == stations[0][0] else quad[::-1]), SNOW if span<=3. else ROCK)
        previous = row
    return mesh


def slab(low,high):
    return dict(min=list(low),max=list(high))


def install(name, mesh, boxes, maps, tables, resource, raw, api, *, far=False, material='Material_Stone',
            atlas=ATLAS, painter=paint, terrain_shape=None, normal_map=rigid.finish.MATTE):
    from lake_details import make_runtime_actor
    # Use the same fixed-body construction as the castle floor. The flag
    # template supplies the rigid vertex format only. Every surface is new.
    source = 'Land_Zora_Snow_A_18'
    radii = dict(calc=460., display=520., load=550.) if far else dict(calc=105., display=185., load=205.)
    if boxes:
        output, _, _ = make_runtime_actor(name, source, None, tables, resource, raw, api, radii,
                                          slab_bounds=boxes, instance_headroom=192*1024)
    else:
        output, _ = api.static_props.make(name, source, None, tables, resource, raw, api,
                                           radii=radii, instance_headroom=128*1024)
    path, = output
    pack = api.zstool.Sarc(output[path])
    files = {key: pack.read(key) for key in pack.names()}
    if boxes:
        key = api.paths(name)['shape']
        shape = terrain_shape or api.byml.loads(files[key])
        for box in (*shape.get('Box', ()), *shape.get('Polytope', ())):
            box['MaterialPresets'] = [material] if isinstance(material,str) else list(material)
        files[key] = api.byml.dumps(shape)
        resource.need(key, len(files[key])+8192)
    info = dress(name, mesh, atlas, painter, path, output[path], files, maps, tables, resource, raw, api,
                 normal_map=normal_map)
    if terrain_shape:
        return dict(info, bounds=boxes, hulls=len(terrain_shape['Polytope']), material=material)
    return dict(info, collision=boxes, material=material if boxes else None)


def dress(name, mesh, atlas, painter, path, template, files, maps, tables, resource, raw, api, *,
          normal_map=rigid.finish.MATTE):
    rigid.bind_model(name, name, mesh, maps, tables, files, resource, raw, api, atlas=atlas, paint=painter,
                     normal_map=normal_map)
    maps[path] = api.zsmod.sarc_pack(files, like=template)
    resource.need(path, len(maps[path])+65536)
    return dict(model=rigid.path_for(name), template=rigid.TEMPLATE, texture=atlas,
                vertices=len(mesh.vertices), triangles=[len(lod)//3 for lod in mesh.indices])


def camera_collision(models, maps, resource, api):
    """Let camera probes hit the same mountain bodies as the player."""
    # As on the lab row, our fixed-body donor opts out of camera tests.
    # Keep every player shape, transform and material unchanged. Decorative
    # meshes, stock actors and non-mountain users of the donor stay untouched.
    enabled = []
    for name in models:
        path = f'Pack/Actor/{name}.pack.zs'
        key = api.paths(name)['body']
        pack = api.zstool.Sarc(maps[path])
        if key not in pack.names():
            continue
        body = api.byml.loads(pack.read(key))
        if body.get('EnableLayerHitMask') != 'FilterCamera':
            continue
        del body['EnableLayerHitMask']
        files = {k:pack.read(k) for k in pack.names()}
        files[key] = api.byml.dumps(body)
        maps[path] = api.zsmod.sarc_pack(files, like=maps[path])
        resource.need(path, len(maps[path])+65536)
        enabled.append(name)
    return enabled
