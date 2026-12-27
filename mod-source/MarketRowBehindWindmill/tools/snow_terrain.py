"""Snow Mountain in metres. X is east, Z is south, Y is elevation."""
import math
import random

import snow_models as art
import snow_crags
import snow_details
import snow_relief as relief
import snow_scrub
import snow_village

FIELD = relief.FIELD
POST = 'SnowMountain_TrailFlag'
# Northward approach, then three traverses. Each gap between shelves
# is closed by an escarpment except where the two profiles meet.
HILLS = ((134,62),(111,62),(103,64),(87,72),(81,73),(74,71),
         (67,73),(51,81),(45,82),(41,81),(34,84),(24,89))
RIDGES = (
    (24,-22, ((-76,89),(-54,89),(-32,99),(-17,106),(-8,107),(6,113),
              (23,121),(31,121),(46,126),(57,130),(76,130))),
    (-22,-58, ((-76,157),(-52,157),(-34,148),(-17,139),(-7,136),(8,128),
               (23,121),(31,121),(45,128),(57,130),(76,130))),
    (-58,-92, ((-76,157),(-52,157),(-37,164),(-25,170),(-16,172),(2,181),(20,190),(76,190))),
    (-92,-119, ((-76,190),(76,190))),
)
# Flags follow the long route. Unmarked cuts reconnect to it at level
# saddles, so either direction is playable without jumps or climbing.
TRAIL = (
    (-30,118),(-27,109),(-13,102),(-6,92),(4,84),(21,81),(28,72),(23,63),
    (10,59),(-4,64),(-17,62),(-23,52),(-35,48),(-48,43),(-56,32),
    (-64,25),(-61,12),(-52,4),(-42,10),(-27,16),(-11,13),(2,15),(16,17),
    (33,11),(42,3),(55,-4),(63,-15),(65,-27),(57,-39),(48,-45),
    (38,-39),(28,-32),(15,-34),(3,-43),(-9,-47),(-21,-41),(-29,-32),
    (-41,-29),(-53,-37),(-62,-45),(-63,-59),(-55,-69),(-42,-79),
    (-30,-81),(-18,-74),(-7,-68),(6,-71),(14,-82),(25,-87),(34,-96),(29,-104),(19,-104),
)
# West portal, central chamber and east portal. Both halves share the
# central cross section. Widths below are half widths at shoulder level.
CAVE = ((-44,-5,6,8),(-40,-6,5.7,7.5),(-36,-8,5.6,8),(-32,-10,5.5,8.5),
        (-28,-11,5.4,8),(-24,-11,6.6,9),(-20,-10,8.1,11),(-16,-9,9,13),
        (-12,-8,10,14),(-8,-7,10,13.3),(-4,-6,8.8,11),(0,-5,7,9),
        (4,-5,5.7,8),(8,-6,5.4,7.6),(12,-7,5.6,8.1),(16,-9,5.9,8.7),
        (20,-10,6,8),(24,-10,6.3,8.6),(28,-9,6.6,9))
FORKS = {
    'fallen_tree_glen': ((-27,109),(-44,108),(-54,102),(-60,89),(-54,77),
                         (-41,73),(-34,65),(-35,55),(-35,48)),
    'frozen_spring': ((21,81),(34,85),(49,84),(56,74),(51,62),(39,56),(23,63)),
    'ice_tunnel': ((-52,4),(-48,-2),(-44,-5),(-36,-8),(-28,-11),(-22,-10),
                   (-16,-13),(-10,-13),(-4,-10),(2,-5),(8,-6),(16,-9),
                   (24,-10),(28,-9),(35,-4),(42,3)),
    'inner_gallery': ((-22,-10),(-16,-5),(-10,-3),(-5,-4),(2,-5)),
    'saddle': ((28,-9),(33,-15),(30,-20),(28,-22),(25,-26),(28,-32)),
    'high_balcony': ((-9,-47),(-22,-51),(-34,-50),(-46,-46),(-53,-37)),
    'last_spur': ((-30,-81),(-16,-85),(-3,-86),(7,-85),(14,-82)),
    'summit_ruin': ((34,-96),(44,-103),(56,-108),(64,-101),(60,-95)),
    'snow_pass': ((65,-27),(74,-27),(82,-29),(88,-26),(96,-16),(103,-14),
                  (111,-18),(119,-25),(127,-24),(134,-20)),
    'upper_hearth': ((134,-20),(144,-16),(152,-18),(160,-22)),
}

# A separate east-facing bowl with a dogleg entrance on the middle
# traverse. Keep the crags clear of the court, three homes and lookout.
# Site tuples are X, Z, clear radius.
PASS = ((76,130),(86,130),(96,134),(106,134),(118,137))
BASIN = ((118,137),(146,137),(155,141),(168,141))
SITES = {
    'court': (134,-20,9), 'north': (130,-39,6), 'south': (132,0,6),
    'east': (159,-34,4), 'lookout': (160,-22,4),
}


def height(profile, x):
    for (a,y), (b,h) in zip(profile,profile[1:]):
        if min(a,b) <= x <= max(a,b):
            return y+(x-a)*(h-y)/(b-a)
    raise ValueError(f'Outside mountain profile at {x}')


def terrain_sheets():
    slopes = [relief.Sheet(relief.WEST,24,134,lambda x,z:height(HILLS,z),uphill_z=True)]
    for south,north,profile in RIDGES:
        slopes.append(relief.Sheet(relief.WEST,north,south,lambda x,z:height(profile,x)))
    slopes.append(relief.Sheet(relief.EAST[:9],-39,-7,lambda x,z:height(PASS,x)))
    slopes.append(relief.Sheet(relief.EAST[8:],-54,14,lambda x,z:height(BASIN,x)))
    return relief.sculpt(slopes)


SHEETS = terrain_sheets()


def surface(x,z):
    for sheet in SHEETS:
        if sheet.xs[0]<=x<=sheet.xs[-1] and sheet.zs[0]<=z<=sheet.zs[-1]:
            return sheet.surface(x,z)
    raise ValueError(f'Outside Snow Mountain at {(x,z)}')


def trail_flags():
    # A sparse line of flags marks the outside route, leaving the
    # glen, spring, cave, high balcony and summit spires to discover.
    for i in range(1,len(TRAIL)-1,2):
        a,b = TRAIL[i-1],TRAIL[i+1]
        yaw = math.atan2(b[0]-a[0],b[1]-a[1])
        x,z = TRAIL[i]
        u,v = x+2.25*math.cos(yaw),z-2.25*math.sin(yaw)
        if abs(surface(u,v)-surface(x,z)) < 1.3:
            # A prevailing crosswind, with a little variation around the bends.
            yield u,v,.61+.22*math.sin(i*.65)


def paths():
    return (TRAIL, *FORKS.values())


def clearance(x,z):
    def distance(a,b):
        dx,dz = b[0]-a[0], b[1]-a[1]
        f = max(0.,min(1., ((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz)))
        return math.hypot(x-a[0]-dx*f, z-a[1]-dz*f)
    lane = min(distance(a,b) for path in paths() for a,b in zip(path,path[1:]))
    site = min(math.hypot(x-u,z-v)-radius for u,v,radius in SITES.values())
    return min(lane,site)


def solid_sections(name,mesh,rows,install,api):
    """Match the sloping top edge from station to station, with no rails."""
    pieces = []
    for a,b in zip(rows,rows[1:]):
        points = a+b
        w,h,d = (max(ax)-min(ax) for ax in zip(*points))
        pieces.append((points,w*h*d*.78))
    bounds,shape = relief.solids(pieces,api)
    install(name,mesh,[bounds],terrain_shape=shape,far=True)


def vault_bank(tunnel,install,put,api):
    """Fill the blind trench between the north wall and the back of the tunnel."""
    mesh = art.Mesh()
    rows = []
    # The shoulder dies into the east portal before the saddle opens.
    # Carry the front edge into the solid vault wall, clear of its bore.
    for x,y,z,w,h in art._refine(tunnel[:-1]):
        back,front = -22.68,z-w+.08
        height = y+h+3.68
        base = min(y,surface(x,-22)-108.)-5.
        row = [(x,base,front),(x,height-.13,front),
               (x,height+.24*math.sin(x*.65),front-(front-back)*.46),
               (x,height+.34+.31*math.sin(x*.36),back),
               (x,base,back)]
        if rows:
            prev = rows[-1]
            for i in range(len(row)):
                j = (i+1)%len(row)
                art.face(mesh,prev[i],row[i],row[j],prev[j],art.SNOW if i in (1,2) else art.ROCK)
        rows.append(row)
    for row in (rows[0],rows[-1][::-1]):
        midpoint = art.rigid.mix(row[0],row[4],.5)
        art.face(mesh,midpoint,row[0],row[1],row[2],art.ROCK)
        art.face(mesh,midpoint,row[2],row[3],row[4],art.ROCK)
    name = 'SnowMountain_VaultBank'
    solid_sections(name,mesh,rows,install,api)
    put(name,(0.,108.,0.))


def form(install, put, dynamic, api, material=art.POWDER):
    """Both faces of the mountain share the walkable surface and tunnel."""
    import community_hall as hall
    # The snow itself bears weight. A second collider on top would make
    # the material underfoot alternate at joints or when walking uphill.
    for i,(center,mesh,cells) in enumerate(relief.patches(SHEETS)):
        name = FIELD if i==0 else f'{FIELD}{i:02}'
        bounds,shape = relief.collision(cells,api)
        install(name, mesh, [bounds], far=True, material=material, terrain_shape=shape)
        put(name,center)

    # Carry the actual snow edge around the exposed sides of the pass.
    approach, basin = SHEETS[-2:]
    outline = [(x,surface(x,z),z) for xs,z in ((approach.xs,-7),(basin.xs,14),
                                              (basin.xs[::-1],-54),(approach.xs[::-1],-39)) for x in xs]
    ledge = 'SnowMountain_BasinWall'
    install(ledge, art.foundation([(x-120,y-130,z+20) for x,y,z in outline]),far=True)
    put(ledge,(120.,130.,-20.))

    def guard(x0,z0,x1,z1,y):
        height = 42.
        for actor in (hall.PLAYER_BARRIER,hall.CAMERA_BARRIER):
            put(actor,((x0+x1)/2,y,(z0+z1)/2),((x1-x0)/4,height,(z1-z0)/4),scene=dynamic)

    # Separate runs matter where a pass cuts through the middle of
    # a ridge. Spanning the full width would put a wall in the saddle.
    for k,(south,_,_) in enumerate(RIDGES):
        lower,upper = SHEETS[k:k+2]
        xs = relief.WEST
        sections = []
        for a,b in zip(xs,xs[1:]):
            if all(upper.heights[x,south]-lower.heights[x,south]<.01 for x in (a,b)):
                continue
            if not sections or sections[-1][-1] != a:
                sections.append([a])
            sections[-1].append(b)
        for i,stations in enumerate(sections):
            # Centre on the upper edge. Its 1/64 m steps must survive
            # half-float packing or the snow separates from the cliff.
            lip = [upper.heights[x,south] for x in stations]
            origin = round((min(lip)+max(lip))*.5)
            wall = [(x,lower.heights[x,south]-origin,upper.heights[x,south]-origin) for x in stations]
            # Only the outside perimeter needs barriers. At internal drops
            # the cliff itself supports the lip and blocks the lower side.
            rows = []
            name = f'SnowMountain_Escarpment{k}' + ('East' if i else '')
            solid_sections(name,art.cliff(wall,k+5,rows),rows,install,api)
            put(name,(0.,origin,south))

    # Clip both sets of boundary walls at the mouth of the pass.
    # X=76, Z=-39..-7 shares its edge heights with the old east turn.
    for z in (-87.,-26.,35.,96.):
        y = min(surface(-73,max(-119,z-31)),surface(-73,min(134,z+31)))-25.
        guard(-75,z-34,-71,z+34,y)
    for z0,z1,y in [(-119,-65,133),(-66,-36,105),(-10,52,55),(51,132,38)]:
        guard(71,z0,75,z1,y)
    for z,base in ((-116.,166.),(131.,42.)):
        guard(-76,z-2,76,z+2,base)
    for bounds in [(71,-39,122,-36),(71,-10,122,-7),
                   (118,-54,122,-36),(118,-10,122,14),
                   (118,-54,168,-50),(118,10,168,14),(164,-54,168,14)]:
        guard(*bounds,108.)

    # The upper and lower mouths are always open. Inside the wide part
    # players can pass either side of the ice spire and see the other exit.
    tunnel = [(x,surface(x,z)-108.,z,w,h) for x,z,w,h in CAVE]
    for west, part in ((True,tunnel[:10]),(False,tunnel[9:])):
        name = 'SnowMountain_Grotto' + ('West' if west else 'East')
        mesh, boxes = art.vault(part, west=west)
        install(name, mesh, boxes, far=True)
        put(name,(0.,108.,0.))

    vault_bank(tunnel,install,put,api)
    return tunnel


def build(static, dynamic, ids, maps, tables, resource, raw, scene_path, api):
    from lake_details import place
    rng = random.Random(80103)
    models, placements = {}, {}

    def install(name, mesh, boxes=None, **options):
        models[name] = art.install(name, mesh, boxes, maps, tables, resource, raw, api, **options)

    def put(name, center, size=(1.,1.,1.), angles=(0.,0.,0.), *, scene=static):
        records = placements.setdefault(name, [])
        label = f'SnowMountain/{name}/{len(records)}'
        item = place(scene, name, label, list(map(float,center)), list(map(float,angles)), list(map(float,size)),
                     *ids, api)
        records.append(item)
        return item

    tunnel = form(install, put, dynamic, api)
    # Only the fixed timber stops the player. The windblown pennant is free.
    install(POST, art.marker(), [art.slab((-.095,-.26,-.095),(.095,2.25,.095))],
            material='Material_Wood')
    # Preserve native bodies on untouched scenery. Fit custom hulls to
    # replacement rocks. Leave thaw switches in the source scene.
    scenes = {}
    catalog = {row['__RowId']:row for row in tables[api.fmt.ACTORINFO]}

    def native(label, source, area='ZoraFountain_Adult', *, shape=None, solid=True,
               layer='Dynamic', far=False, frost=None):
        path = scene_path(area,layer)
        if path not in scenes:
            scenes[path] = api.byml.loads(raw(path))['Actors']
        donor = next(r for r in scenes[path] if r['Gyaml']==source)
        shape = (shape or source+'__Physical') if solid else None
        radii = (dict(calc=255.,display=490.,load=530.) if far else
                 dict(calc=78.,display=138.,load=164.))
        name = 'SnowMountain_'+label
        if frost is not None and (not label.startswith('Range') or label=='RangeCore'):
            info = snow_crags.install_mass(name,source,catalog[source],frost,maps,tables,resource,raw,api,
                                           atlas=snow_crags.ATLAS,painter=snow_crags.paint)
            models[name] = dict(info,source_scene=path,source_hash=donor['Hash'])
            return name
        assets, info = api.static_props.make(name, source, shape, tables, resource, raw, api,
                                              instance_headroom=128*1024, radii=radii)
        if frost is None:
            maps.update(assets)
        else:
            pack_path, = assets
            pack = api.zstool.Sarc(assets[pack_path])
            files = {k: pack.read(k) for k in pack.names()}
            mesh = snow_crags.skyline(catalog[source], frost)
            info.update(art.dress(name, mesh, snow_crags.ATLAS, snow_crags.paint, pack_path,
                                  assets[pack_path], files, maps, tables, resource, raw, api))
        models[name] = dict(info,source_scene=path,source_hash=donor['Hash'])
        return name

    fountain = 'Land_ZoraFountain_'
    tree = native('FrostTree',fountain+'Tree_A_05')
    log = native('FallenTree',fountain+'deadTree_A_01')
    crags = {i:native('Bluff'+str(i),fountain+f'Cliff_A_{i:02}',
                    shape=fountain+f'Cliff_H_{i:02}__Physical',far=True) for i in (2,4,5,6)}
    peaks = [native('Range'+str(i),fountain+f'Cliff_B_{i:02}',solid=False,layer='Static',far=True,frost=970+i)
             for i in (2,3,4,5)]
    rock = native('Boulder',fountain+'Rock_A_01',frost=41)
    shelf = native('Outcrop','Land_Zora_Rock_B_04','ZoraDomain_Adult',frost=42)
    ice = native('BlueIce','Land_IceCave_IceBlock_A_04','IceCavern')
    spire = native('IceSpire','Land_IceCave_IceBlock_A_05','IceCavern')
    teeth = native('Icicles','Land_IceCave_Icicles_D_02',solid=False)

    def place_at(name, x, z, bottom, scale, yaw, *, pitch=0., roll=0., seat=None):
        size = (scale,)*3 if isinstance(scale,(int,float)) else scale
        angles = [pitch,yaw,roll]
        model = catalog[models[name]['source_actor']]
        if seat is not None:
            # Fit the bottom centre in the slope's frame. Using the lowest
            # world AABB corner after tilting would lift the downhill edge.
            lo,hi = ([model['ModelAabb'+tag][k] for k in 'XYZ'] for tag in ('Min','Max'))
            radius = min(1.75,max(.3,(hi[0]-lo[0])*size[0]*.35))
            dx = (ground(x+radius,z)-ground(x-radius,z))/(2*radius)
            dz = (ground(x,z+radius)-ground(x,z-radius))/(2*radius)
            lean = math.atan(dx)
            tilt = api.euler_matrix([-math.atan(dz*math.cos(lean)),0.,lean])
            axes = api.matmul(tilt,api.euler_matrix(angles))
            pivot = [(lo[0]+hi[0])*.5,lo[1]+seat,(lo[2]+hi[2])*.5]
            origin = [base-sum(v*s*c for v,s,c in zip(pivot,size,row))
                      for base,row in zip((x,bottom,z),axes)]
            return put(name,origin,size,api.matrix_euler(axes))
        origin = api.static_props.fit(model,(x,z),bottom,angles,size,api)
        return put(name,origin,size,angles)

    # Fountain cliff faces are open on the back. Keep the facades beyond
    # the perimeter and fill the space behind them with a solid rock.
    blocks = (native('Granite',fountain+'Rock_C_02','ZoraDomain_Adult',far=True,frost=11),
              native('BoulderSnow',fountain+'Rock_A_02',far=True,frost=23))
    distant = native('RangeCore',fountain+'Rock_C_02','ZoraDomain_Adult',far=True,frost=39)

    def outcrop(name,x,z,bottom,width,depth,high,yaw):
        model = catalog[models[name]['source_actor']]
        dims = [model['ModelAabbMax'][k]-model['ModelAabbMin'][k] for k in 'XYZ']
        place_at(name,x,z,bottom,tuple(v/d for v,d in zip((width,high,depth),dims)),yaw)

    # Move the eastern skyline beyond the new bowl. The range is visual
    # only. A second mass behind the snow ridgeline closes distant gaps.
    for i in range(16):
        angle = math.tau*i/16+.11
        x,z = 202*math.sin(angle), 243*math.cos(angle)
        x += 92*max(0.,math.sin(angle))
        size = (1.72,rng.uniform(2.6,3.8)-z*.002,1.42)
        # The original scenery is an open sheet that only faces one
        # camera direction. The closed forms overlap at both shoulders.
        outcrop(peaks[i%4],x,z,14.-z*.16,156+16*math.cos(i*2.1),104,
                86+size[1]*36,angle+math.pi)
        a = angle+math.pi/16
        outcrop(peaks[(i+1)%4],249*math.sin(a)+96*max(0.,math.sin(a)),286*math.cos(a),
                5.,184,106,210+32*math.sin(i*1.77)-41*math.cos(a),a)
        outcrop(distant,x+13*math.sin(angle),z+13*math.cos(angle),-30.,
                118,88,49+size[1]*46,angle)

    def ground(x,z):
        if x>76 and -39<=z<=-7:
            return surface(min(168,x),z)
        if x>=118 and -54<=z<=14:
            return surface(min(168,x),z)
        return surface(max(-76,min(76,x)),max(-119,min(134,z)))

    def bluff(kind,x,z,scale,yaw,burial=.23,*,rim=False):
        name = crags[kind]
        model = catalog[models[name]['source_actor']]
        lo,hi = model['ModelAabbMin'],model['ModelAabbMax']
        w,h,d = (hi[k]-lo[k] for k in 'XYZ')
        width = min(scale, (clearance(x,z)-2.4)/(.5*math.hypot(w,d)))
        if width < .24:
            return
        y = ground(x,z)
        if rim:
            scale = min(scale,2.95*min(w,d)*width/h)
            # The narrow approach can be seen end-on and from above.
            # Use just the closed mass here. Otherwise the thin ice facade
            # shears through the shoulder and exposes slivers of both.
            if 75<x<118 and -42<=z<=-7:
                outcrop(distant,x,z,y-h*scale*.43,w*width,d*width,h*scale*1.12,yaw)
                return
            place_at(name,x,z,y-burial*h*scale,(width,scale,width),yaw)
            # Shift away from the player, keeping the visible snowy face.
            x -= d*width*.19*math.sin(yaw)
            z -= d*width*.19*math.cos(yaw)
        # Keep narrow outcrops in proportion even when they flank two
        # nearby paths. Bury the base sufficiently on the steep traverses.
        if rim:
            # Back the detailed near faces all the way to their top edge.
            outcrop(distant,x-d*width*.34*math.sin(yaw),z-d*width*.34*math.cos(yaw),
                    y-h*scale*.43,w*width*1.48,d*width*1.42,h*scale*1.12,yaw)
        height_m = h*scale if rim else min(h*scale,2.1*min(w,d)*width)
        main, shoulder = blocks if kind in (2,6) else blocks[::-1]
        outcrop(main,x,z,y-height_m*.32,w*width,d*width,height_m,yaw)
        if not rim and width*min(w,d)>5.:
            # A lower shoulder breaks up the repeated silhouette without
            # extending beyond the first rock's path clearance.
            dx = .24*w*width
            outcrop(shoulder,x+dx*math.cos(yaw),z-dx*math.sin(yaw),
                    y-height_m*.23,w*width*.53,d*width*.84,height_m*.62,yaw)

    # Leave only the pass open in the old east rim. Keep the same random
    # sequence for the other locations when trimming the two panels.
    for sign in (-1,1):
        for i,z in enumerate((-107,-91,-75,-57,-40,-24,-10,8,24,46,68,84,104,121)):
            kind = (4,5,2,6,4)[i%5]
            x = sign*rng.uniform(76,80)
            size = rng.uniform(1.05,1.8)
            yaw = -sign*math.pi/2+rng.uniform(-.45,.45)
            if sign>0 and -40<z<=-10:
                continue
            bluff(kind,x,z,size,yaw,.34,rim=True)
    # Viewed from the high traverse, stagger the lower skyline in depth
    # as well as height. A low saddle sits directly above the pass.
    south = ((5,136,1.23,.38,.26), (2,139,1.04,-.31,.38), (4,136,.86,.04,.35),
             (6,133,1.43,-.29,.21), (5,139,1.95,.49,.30), (4,134,1.36,-.46,.24),
             (2,138,.96,.17,.31), (6,133,1.60,-.33,.24))
    for i,x in enumerate((-67,-50,-32,-14,5,24,45,65)):
        kind,z,height,turn,sink = south[i]
        # Retain the two draws so the rest of the landscape stays put.
        bluff(kind,x,z,height*rng.uniform(.94,1.06),math.pi+turn+rng.uniform(-.1,.1),sink,rim=True)
        bluff((2,4,6)[i%3],x,-121,rng.uniform(.72,1.58),rng.uniform(-.4,.4),rim=True)

    # Interlocking walls shape three low valleys, a forest saddle, two
    # portals, a narrow exposed ledge and a winding final crest.
    for row in (
        (6,-44,124,1.,.6),(5,-12,117,1.1,-.7),(4,-30,94,1.4,.15),
        (6,-41,90,1.25,-.6),(2,-24,83,1.18,.64),(5,-13,76,.78,-.3),
        (4,-58,60,1.57,.5),(6,-48,55,1.2,.3),(5,-30,36,1.18,.82),
        (4,-9,45,1.37,-.29),(6,2,46,1.1,.4),(2,9,47,1.29,-.15),
        (4,19,101,1.8,-.4),(6,38,103,1.25,.78),(5,47,95,.95,.5),
        (4,42,72,1.,-.9),(6,35,67,.76,.35),(5,62,54,1.25,-.3),
        (4,37,35,1.55,-.25),(2,48,37,1.47,.5),(5,21,34,.97,.7),
        (4,-65,53,1.1,-.2),(6,-44,26,.88,.3),(2,-61,-11,1.02,.37),
        (5,-45,-18,.9,.51),(6,-41,3,1.,-.87),(4,-27,2,1.2,.05),
        (5,-8,6,1.05,.34),(4,9,6,1.13,.14),(6,25,2,1.05,-.51),
        (2,42,-12,1.2,.18),(4,60,13,1.5,-.4),(6,54,-26,.98,-.25),
        (5,43,-30,.71,.64),(2,29,-48,1.,.75),(6,13,-50,1.18,.3),
        (4,-3,-29,.94,-.5),(5,-16,-30,.77,-.18),(6,-34,-40,.81,.65),
        (5,-48,-54,.81,.28),(2,-48,-64,1.18,-.8),(6,-30,-66,.82,.22),
        (5,-10,-79,.73,.01),(4,9,-62,.96,-.73),(6,25,-74,1.24,.15),
        (2,41,-85,1.08,-.32),(4,58,-67,.95,.4),(6,43,-111,.87,.9),
        (5,-1,-104,.8,.2),(4,-21,-102,1.05,.64),(2,-49,-102,1.47,-.7)):
        bluff(*row)

    def pine(x,z,s):
        # The crown is considerably broader than the trunk.
        put(tree,(x,ground(x,z)-.48*s,z),(s,)*3,(0.,rng.uniform(-math.pi,math.pi),0.))

    for x,z,count in ((-40,114,4),(-16,104,3),(-50,83,5),(-65,75,5),(-43,62,4),
                      (5,95,6),(26,88,4),(25,49,6),(64,78,4),(-8,55,4),(-61,38,4),
                      (-42,38,4),(-51,-12,3),(46,14,4),(61,-30,3),(-13,-31,3),
                      (-54,-51,3),(-36,-67,2),(22,-77,2)):
        for _ in range(count):
            u,v = x+rng.uniform(-6,6),z+rng.uniform(-6,6)
            if clearance(u,v)>4.4 and abs(u-22)+abs(v+102)>7:
                # The final bend is flanked by the solid crag at (25,-74).
                # Keep the draw sequence stable for later trees and scree.
                if (x,z)==(22,-77):
                    u,v = (28,-83) if v < -78 else (15,-74)
                pine(u,v,rng.uniform(.46,.93))
    pine(11,-105,1.17)

    # At the glen, a fallen trunk points into the side path. On the east
    # loop the player finds a frozen spring below a cluster of blue ice.
    place_at(log,-45,79,ground(-45,79)-.9,.85,-.13)
    place_at(log,37,91,ground(37,91)-.9,.76,-.28)
    for x,z,s in [(46,70,1.28),(49,68,1.21),(46,63,.9),(50,58,.81)]:
        place_at(ice,x,z,ground(x,z)-.63*s,s,rng.random()*math.tau)
    for x,z,s in [(49,69,1.7),(47,67,.9),(51,56,1.2),(57,55,1.)]:
        place_at(spire,x,z,ground(x,z)-.55,s,rng.random()*math.tau)

    # Ice pinnacles identify the optional summit spur.
    for x,z,s in ((47,-97,1.48),(56,-102,1.26),(49,-109,.73),(66,-111,.95),
                  (27,-111,1.3),(14,-111,.8),(-42,-86,1.48),(-47,-85,.87)):
        place_at(spire,x,z,ground(x,z)-.45,s,rng.uniform(-.6,.6))

    # Bury both cut ends of the vault in broken rock. Leave daylight
    # through the centre so the mouths are visible from the forks.
    for x,z,size,yaw in [(-44,-13,1.14,.6),(-44,3,.94,-.7),(28,-17,.75,.22),(28,.2,1.12,-.55)]:
        size = min(size, (clearance(x,z)-1.9)/6.4)
        if size>.29:
            place_at(shelf,x,z,ground(x,z)-1.3*size,(size,size*2.15,size),yaw)
    # Two passages around a floor-to-ceiling piece of blue ice. Short
    # teeth hang at the mouths, longer ones along the vaulted chamber.
    for x,z,s in ((-12,-8,1.23),(-14,-8,.75),(-10,-8,.65)):
        place_at(ice,x,z,ground(x,z)-.48*s,s,.5*x)
    place_at(spire,-12,-8,ground(-12,-8)-.6,(1.8,3.8,1.8),.64)
    for i,(x,z,w,h) in enumerate(CAVE):
        side = 1 if i%2 else -1
        size = rng.uniform(.53,.98)
        y = ground(x,z)
        put(teeth,(x,y+h-.45,z+side*w*.58),(size,)*3,(0.,rng.uniform(-.8,.8),0.))
        if i%3==1:
            edge = z-side*(w-.58)
            place_at(ice,x,edge,ground(x,edge),.86,.27*i,seat=.85)

    # Two opposed spurs hide the basin from the main trail. The upper
    # plateau overlooks an open court with room for a hearth and homes.
    for i,(x,z,w,d,h,yaw) in enumerate((
        (78,-10,13,14,18,.32),(88,-15,11,9,10,.14),
        (96,-35,16,15,21,-.35),(110,-33,11,12,16,.23),
        (114,-7,15,12,24,-.24),(124,-9,10,9,12,.64),
        (121,-44,11,15,26,-.5),(120,3,14,16,18,.24),
        (144,-32,7,9,10,.65),(156,1,13,17,24,.25))):
        radius = .5*math.hypot(w,d)
        scale = min(1.,(clearance(x,z)-2.)/radius)
        if scale > .25:
            high = h*min(1.,scale+.2)
            outcrop(blocks[i%2],x,z,ground(x,z)-high*.27,w*scale,d*scale,high,yaw)

    # Face the stock escarpments into the bowl. Restrict its openings
    # to the approach, with deeper rock under the exposed outer edges.
    for i,x in enumerate((84,103,123,142,160)):
        for side in (-1,1):
            z = -23+side*16 if x<118 else -20+side*34
            bluff((4,2,4,5,4)[i],x,z,1.3+.16*(i%2),0. if side<0 else math.pi,.38,rim=True)
    for i,z in enumerate((-45,-28,-10,6)):
        bluff((4,6,2,4)[i],168,z,1.22+i*.08,-math.pi/2,.36,rim=True)

    for x,z,s in [(74,-19,.68),(82,-21,.54),(87,-32,.68),(98,-10,.45),
                  (116,-15,.67),(120,-33,.6),(123,-32,.70),(145,-42,.81),
                  (147,-39,.67),(123,5,.82),(143,5,.68),(157,-6,.62),(160,-9,.72)]:
        pine(x,z,s)

    # Scree fans mark the outer corners. Vary their size and burial
    # while keeping a clear lane for the player on each approach.
    for x,z in [(-19,117),(-55,83),(8,76),(54,89),(-12,54),(-48,33),(-59,2),
                (35,-11),(60,-28),(8,-36),(-42,-39),(-50,-74),(1,-63),(38,-106)]:
        for i in range(4):
            u,v = x+rng.uniform(-4,4),z+rng.uniform(-4,4)
            radius = 6.4 if i==0 else 3.
            size = min(rng.uniform(.36,1.08),(clearance(u,v)-1.8)/radius)
            if size > .22:
                place_at(shelf if i==0 else rock,u,v,ground(u,v)-size*(1.9 if i==0 else .82),
                         size,rng.uniform(-math.pi,math.pi))

    for x,z,yaw in trail_flags():
        put(POST,(x,surface(x,z),z),(.87,)*3,(0.,yaw,0.))

    def scree(x,z,size,yaw):
        place_at(rock,x,z,surface(x,z),size,yaw,seat=1.65)

    snow_scrub.plant(install, put, surface, clearance, scree)
    home = snow_village.HOME
    mesh, boxes = snow_village.house()
    install(home, mesh, boxes, atlas=snow_village.ATLAS, painter=snow_village.paint)
    city = scene_path('GoronCity_Adult','Dynamic')
    scenes[city] = api.byml.loads(raw(city))['Actors']
    snow_village.settle(SITES, surface, put, native, place_at, scenes[city])

    snow_details.cavern(native, place_at, surface, tunnel)
    snow_details.drifts(native, put, surface, clearance, paths(), SHEETS, catalog, api)

    snow_scrub.understory(install, put, surface, clearance)
    snow_village.fields(put, native, place_at, surface)

    # At the east end of the high traverse the upper rim sits 60 m above
    # the village approach. Join its six exposed rock bases to the cliff
    # below the pass. Append these so existing placement IDs stay fixed.
    outcrop(distant,88.,-73.,18.,50.,58.,185.,.14)
    outcrop(blocks[0],84.,-99.,25.,50.,70.,184.,-.2)

    def route(points):
        return [[x,surface(x,z),z] for x,z in points]
    return dict(models=models, placements=placements, base=HILLS, ridges=RIDGES,
                trail=route(TRAIL), forks={k:route(v) for k,v in FORKS.items()}, cave=CAVE,
                snow_goron_basin=dict(pass_profile=PASS, basin_profile=BASIN, sites=SITES),
                graphics_source=art.rigid.TEMPLATE, texture_source=art.rigid.finish.TEMPLATE,
                body_source=api.fmt.FLAG)
