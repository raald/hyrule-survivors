"""Mountain water, frozen pools and slippery ice draped over the trail."""
import math
import random

import snow_models as art
import snow_relief as relief

ATLAS = 'Mountain_Frazil_Rime_Water_IceBed_Alb'
BED = 'Mountain_MeltwaterBed'
FLOE = 'SnowMountain_Floe'
SLIP = ('Material_Ice','Floor_Slip')
# x,z, major and minor radii, heading in the XZ plane. Leave the chamber,
# both portals, the village, all chests and both summit switches on snow.
RUNS = {
    'WestVault': (-32.,-10.,6.4,2.65,-.26),
    'EastVault': (12.,-7.,6.7,2.8,-.28),
    'Ledge': (-20.,14.6,5.1,2.1,-.17),
    'Turn': (35.,-37.,4.7,2.05,-.51),
    'Traverse': (-54.,-70.,5.3,2.55,-.77),
    'Scree': (0.,-70.,6.6,2.45,-.22),
    'Crest': (43.,-102.,4.2,1.92,-.53),
}


def paint():
    """Trapped bubbles, fractures and white wind crust above a deep teal bed."""
    rng = random.Random(12207)
    noise = art.noise_field(rng)
    pixels = []
    for y in range(512):
        row = []
        for x in range(512):
            u,v = (x-256)/244, (y%256-128)/120
            grain = rng.random()-.5
            w = noise(x*.021,y*.032)
            grit = noise(x*.129,y*.17)
            rim = min(1.,max(0.,(math.hypot(u,v)-.67+.08*w)*3.9))
            if y < 256:
                # Broad milky strata cross fine dark blue fractures.
                vein = abs(noise(.024*x+.085*w,.037*y))
                shade = w*14+grit*6+grain*13+noise(x*.007,y*.023)*21
                shade += 31*max(0.,1.-abs(vein-.07)*19)-42*max(0.,1.-vein*35)
                if grain>.488:
                    shade += 42
                color = (98+shade,163+shade*.85,187+shade*.68)
                lit = (211,230,241)
            else:
                streak = noise(x*.033,y*.37+.74*w)
                shade = w*22+streak*14+grit*7+grain*9+55*max(0.,streak-.48)
                color = (29+shade*.52,96+shade,111+shade*.91)
                lit = (101,167,163)
            row.append(tuple(max(0,min(255,round(k*(1-rim)+(l+grit*12)*rim))) for k,l in zip(color,lit)))
        pixels.append(row)
    return pixels


def fan(mesh, points, uv):
    # Subdivide each convex polygon into quads. Retain the same shore
    # outline at all three draw distances, including the edge of a floe.
    mix = art.rigid.mix
    center = tuple(sum(axis)/len(points) for axis in zip(*points))
    for i,p in enumerate(points):
        corners = (p,mix(p,points[(i+1)%len(points)],.5),center,mix(p,points[i-1],.5))
        mesh.quad(*corners,None,uv=[uv(q) for q in corners])


def install(name, mesh, faces, models, maps, tables, resource, raw, api):
    options = dict(atlas=ATLAS,painter=paint)
    boxes = None
    if faces:
        bounds,shape = relief.collision(faces,api)
        boxes = [bounds]
        options.update(terrain_shape=shape,material=SLIP)
    models[name] = art.install(name,mesh,boxes,maps,tables,resource,raw,api,**options)


def plates(models, maps, tables, resource, raw, api, *, winter):
    # Lower the decorative bed to the deepest part of the pond. Terrain masks its
    # perimeter. The ice sheet lies under the lip of the sculpted bank.
    name = FLOE if winter else BED
    mesh = art.Mesh()
    rim = []
    for i in range(24):
        angle = -i*math.tau/24
        r = 1.+.085*math.sin(3*angle)+.059*math.cos(5*angle) if winter else 1.16
        rim.append((math.cos(angle)*r,0.,math.sin(angle)*r))
    def uv(p):
        return (256+212*p[0],(128 if winter else 384)+101*p[2])
    faces = []
    for i,p in enumerate(rim):
        q = rim[(i+1)%len(rim)]
        if winter:
            # Solid bevels disappear into the water or the snowbank.
            def lower(v):
                return (v[0]*.91,-.21,v[2]*.91)
            art.face(mesh,lower(p),lower(q),q,p,(48,72,48,74))
        # Two adjacent sectors share one convex contact where possible.
        if i%2==0:
            facet = [(0.,0.,0.),p,q,rim[(i+2)%len(rim)]]
            mesh.quad(*facet,None,uv=[uv(v) for v in facet])
            if winter:
                faces.append(facet)
    install(name,mesh,faces,models,maps,tables,resource,raw,api)


def clip(points,a,b):
    """Clip the ice outline to a terrain triangle, interpolating in XZ."""
    def side(p):
        return (p[0]-a[0])*(b[2]-a[2])-(p[1]-a[2])*(b[0]-a[0])
    out = []
    for p,q in zip(points,points[1:]+points[:1]):
        start,finish = side(p),side(q)
        if start>=0:
            out.append(p)
        if start*finish<0:
            out.append(art.rigid.mix(p,q,start/(start-finish)))
    return out


def runs(sheets, models, maps, tables, resource, raw, api, put):
    placed = {}
    for key,(x,z,w,d,yaw) in RUNS.items():
        sheet, = (s for s in sheets if s.xs[0]<x<s.xs[-1] and s.zs[0]<z<s.zs[-1])
        y = round(sheet.surface(x,z))
        c,s = math.cos(yaw), math.sin(yaw)
        def uv(p):
            u,v = (c*p[0]+s*p[2])/w, (c*p[2]-s*p[0])/d
            return (256+225*u,128+110*v)
        outline = []
        for i in range(24):
            theta = -i*math.tau/24
            radius = 1+.058*math.cos(3*theta+.27*x)+.03*math.sin(2*theta+.5*z)
            u,v = w*radius*math.cos(theta),d*radius*math.sin(theta)
            outline.append((x+u*c-v*s,z+v*c+u*s))
        mesh,faces = art.Mesh(),[]
        # Matching the actual diagonal keeps the whole patch in contact on
        # a banked turn. Never span a fold with a single flat ice collider.
        for cell in sheet.cells(sheet.xs,sheet.zs):
            if min(math.hypot(p[0]-x,p[2]-z) for p in cell)>w+7:
                continue
            for tri in (cell[:3], [cell[2],cell[3],cell[0]]):
                points = outline
                for a,b in zip(tri,tri[1:]+tri[:1]):
                    points = clip(points,a,b)
                if len(points)<3:
                    continue
                face = [(u-x,sheet.surface(u,v)-y+.0625,v-z) for u,v in points]
                faces.append(face)
                fan(mesh,face,uv)
        name = 'SnowMountain_Glaze'+key
        install(name,mesh,faces,models,maps,tables,resource,raw,api)
        placed[key] = put(name,'Glaze/'+key,(x,y,z))
    return placed


def shore(key, center, width, depth, surface, models, maps, tables, resource, raw, api, *, winter, melt=None):
    """Sculpt a continuous bank over the coarse terrain around each pool."""
    import burnt_models
    x,y,z = center
    n = 20
    # Trace the wet contour on the actual triangular floor. Soften the
    # corners, pull alternate bays inward and bury the skirt on dry land.
    directions = [(width*math.cos(-i*math.tau/n),depth*math.sin(-i*math.tau/n)) for i in range(n)]
    radii = []
    for u,v in directions:
        lo,hi = 0.,.49
        for _ in range(10):
            t = (lo+hi)*.5
            if surface(x+t*u,z+t*v)+.046875 < y:
                lo = t
            else:
                hi = t
        radii.append(lo)
    rows = []
    for i,(u,v) in enumerate(directions):
        t = i*math.tau/n
        mean = (radii[i-1]+radii[i]+radii[(i+1)%n])/3.
        reach = min(.347, .5*(mean+radii[i]))*(.87+.081*math.cos(3*t+x)+.051*math.sin(5*t+z))
        if melt:
            # Expose the hot centre as far as the actual contour allows,
            # without a square hazard underneath the dry approaches.
            reach = min(.418, radii[i], mean+.029)*(.98+.019*math.sin(5*t+z))
        rim = .044+.018*math.sin(t*4+.3*x)
        lip = .122+.054*math.sin(t*3+.4*z)
        outer = min(.09,surface(x+.49*u,z+.49*v)-y-.04)
        rows.append([(u*r,h,v*r) for r,h in ((reach-.076,-.121),(reach,rim),
                                              (reach+.062,lip),(.49,outer))])
    if melt:
        # Keep the contact surface and visible molten rock on the same
        # footprint. End each wedge under the sloped lip. Narrow channels
        # dip below the animated temple surface that runs through them.
        pool, cells = art.Mesh(), []
        for i,row in enumerate(rows):
            def at(strip):
                u,_,v = strip[1]
                return (u,0.,v)
            a,b = at(rows[i-1]), at(row)
            center_point = (0.,0.,0.)
            cells.append([center_point,a,b])
            def uv(p):
                return 256+550*p[0]/width,256+550*p[2]/depth
            inner = .33+.18*math.cos(3*i+x)
            outer = .33+.18*math.cos(3*((i+1)%n)+x)
            def crease(p,r):
                return p[0]*r,-.025,p[2]*r
            c,e = crease(a,inner), crease(b,outer)
            fan(pool,[(0.,.016,0.),c,e],uv)
            points = (c,(a[0],.024,a[2]),(b[0],.024,b[2]),e)
            pool.quad(*points,None,uv=list(map(uv,points)))
        bounds,shape = relief.collision(cells,api)
        models[melt] = art.install(melt,pool,[bounds],maps,tables,resource,raw,api,terrain_shape=shape,
                                   atlas=burnt_models.MELT,painter=burnt_models.molten,material='Material_Lava')
    # A straight chord between dry endpoints can still bridge a crease.
    # Bury both ends where the slope dips below it, including on ash.
    for i,row in enumerate(rows):
        prev = rows[i-1]
        def gap(t):
            u,h,v = art.rigid.mix(prev[-1],row[-1],t)
            return y+h-surface(x+u,z+v)
        sink = max(gap(j/24) for j in range(25))+.025
        if sink>0.:
            for strip in (prev,row):
                u,h,v = strip[-1]
                strip[-1] = (u,h-sink,v)
    mesh,faces = art.Mesh(),[]
    for i,row in enumerate(rows):
        prev = rows[i-1]
        for j in range(3):
            # A clockwise outer ring faces up in game coordinates.
            points = [prev[j],prev[j+1],row[j+1],row[j]]
            if points[0][1]+points[2][1]<points[1][1]+points[3][1]:
                points = points[1:]+points[:1]
            faces.append(points)
            base = 384 if not winter and j==0 else 128
            mesh.quad(*points,None,uv=[(204+392*u/width,base+236*v/depth) for u,_,v in points])
    name = ('SnowMountain_' if winter else 'BurntMountain_')+'Bank'+key
    bounds,shape = relief.collision(faces,api)
    texture = {} if winter else dict(atlas=burnt_models.CINDERS,painter=burnt_models.ash)
    models[name] = art.install(name,mesh,[bounds],maps,tables,resource,raw,api,terrain_shape=shape,
                               material=art.POWDER if winter else 'Material_Stone',**texture)
    return name


WATER = 'Mountain_Meltwater'
SHALLOW = 'Land_ShallowWaterPlane_A_01'
CHANNEL = 'Obj_HrlCity_WaterPlane_A_02'


def meltwater(maps, tables, resource, raw, api, *, name=WATER, surface=SHALLOW,
              scene='HyruleField_Adult', source_hash=14395640785682301109, rounded=True):
    """Give the animated shallows a live Water body."""
    from encounters import clone_pack
    from lake_epona_shore import water_samples

    # The shallow patches in Hyrule Field and the Fountain have material
    # animation but no body. Import the model and both animation components
    # together. The canal supplies real depth under the irregular banks.
    field = api.zstool.Sarc(raw(f'Pack/Actor/{surface}.pack.zs'))
    components = api.byml.loads(field.read(api.paths(surface)['actor']))['Components']
    visuals = {k:components[k] for k in ('ASInfoRef','AnimationRef','ModelInfoRef')}

    def round_pool(binary):
        # Retain the native resolution, depth, normals and metadata. Mask
        # the corners outside the ellipse, leaving a margin under the bank.
        import struct
        width, depth, high, low, dx, dz = struct.unpack_from('<2I4f', binary, 20)
        if (width,depth,high,low,dx,dz) != (23,23,0.,-1.,5.5,5.5):
            raise ValueError('Unexpected market canal heightfield')
        water_samples(binary)
        if not rounded:
            # The stock canal already has a dry border around its 10 m square.
            return binary
        field = bytearray(binary)
        dry = binary[48:56]
        for j in range(depth):
            for i in range(width):
                if math.hypot((i-11)/10., (j-11)/9.5) > .98:
                    k = 48+8*(j*width+i)
                    field[k:k+8] = dry
        return bytes(field)

    def fork(source, components, param, private):
        def replace(ref, field, change):
            original = ref[field]
            path = original.removeprefix('Work/').removesuffix('.gyml')+'.bgyml'
            ref[field] = api.fmt.work(param(path,change))

        def shape(data):
            layer, = data['HeightField']
            layer['Path'] = 'Work/'+private(layer['Path'].removeprefix('Work/'),round_pool)

        def controller(data):
            physical, = data['ShapeNamePathAry']
            replace(physical,'FilePath',shape)

        def physics(data):
            replace(data,'ControllerSetPath',controller)

        components['PhysicsRef'] = '?'+param(components['PhysicsRef'][1:],physics)
        components.update(visuals)

    path, data = clone_pack(CHANNEL,resource,tables,raw,api,fork,name=name)
    packed = api.zstool.Sarc(data)
    files = {p:packed.read(p) for p in packed.names()}
    for ref in visuals.values():
        key = ref.lstrip('?')
        files[key] = field.read(key)
        resource.need(key,len(files[key])+8192)
    maps[path] = api.zsmod.sarc_pack(files,like=data)
    resource.need(path,len(maps[path])+65536)
    catalog = {r['__RowId']:r for r in tables[api.fmt.ACTORINFO]}
    row = catalog[name]
    for key in ('FmdbName','ModelProjectName','ModelAabbMin','ModelAabbMax',
                'ASInfoAutoPlayMaterials','AnimationResources'):
        row[key] = catalog[surface][key]
    # Unlike a stock baked canal, these pools have no static compound.
    # Instantiate the heightfield at runtime as on the field's lake shore.
    row.update(IsNotTurnToActor=False, UsePreActorRenderer=False, IsSinglePreActorRender=False,
               CalcRadius=90., InstanceHeapSize=type(row['InstanceHeapSize'])(131072))
    row.pop('PreActorRenderInfoHeapSize',None)
    return dict(actor=name,source_actor=CHANNEL,source_scene='Market_Child',source_hash=7558733214499555087,
                collision_shape=f'Phive/ModelHeightField/{name}.bphhf',surface=surface,
                surface_scene=scene,surface_hash=source_hash)
