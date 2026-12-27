"""A separate, two-sided cracked pass between the Colossus and the Province."""
import math

import stone_passage as stone

FIELDS = ('DesertColossus_Child', 'DesertColossus_Adult')
TO_DUNES = 'DesertColossus_ToDesertProvince'
TO_TEMPLE = 'DesertProvince_ToDesertColossus'
GATES = (TO_DUNES, TO_TEMPLE)
DUNES_START = 'FromDesertColossus'
TEMPLE_START = 'FromDesertProvince'
# Bring the reveal 15 cm forward of the seam on the eastern jamb.
TEMPLE = stone.Portal(-136.7, 94.93, 63.40, math.pi)
# Looking from the ruins toward the western boundary, Mirage Desert is
# on the right at (-357,-357). Follow the wall south to a level saddle.
DUNES = stone.Portal(-369., 101.94, 149., math.pi/2)
ROCK = 'DesertProvince_PassRock'

# Local x, z, height, XYZ scale and extra yaw.
SHOULDERS = (
    (0., -5.6, 2.45, (.37,)*3, .02),
    (-5.85, -.6, .64, (.19,)*3, -.19),
    (5.35, .1, .95, (.17,)*3, .12),
)
# The arch sits at the base of a continuous cliff. Dimensions are
# non-uniform so a 20 m crown doesn't push the collision into the door.
RIDGE = (
    (0., -17., 4., (1.72,2.38,1.12), .0),
    (-16., -5., 3., (.76,1.88,.96), -.04),
    (17., -6., 4., (.76,2.46,1.08), .08),
    (-37., -12., 9., (1.25,2.25,1.45), -.19),
    (39., -13., 7., (1.42,3.10,1.24), .18),
    (-29., 6., 6., (.81,1.12,.52), -.17),
    (27., 5., 3., (.74,1.05,.60), .21),
    (-5.85, -.6, .94, (.19,.61,.27), -.11),
    (5.95, .15, .95, (.17,.8,.29), .10),
    (0., -5.6, 2.5, (.37,.86,.37), .02),
    # Carry the ridge west from the back of the door to the two horizon
    # mesas at (-521,144) and (-540,-25). Sink the broadest pieces into
    # those mountains so the saddle still joins up from either flank.
    (-8., -38., 8., (2.31,2.95,2.00), -.08),
    (29., -46., 11., (2.75,3.55,2.32), .14),
    (-48., -65., 9., (2.85,3.16,2.79), -.21),
    (-12., -82., 16., (3.53,4.52,3.68), .18),
    (53., -91., 16., (3.68,4.04,3.33), -.18),
    (98., -116., 18., (3.40,5.75,4.40), .14),
    (-32., -131., 20., (3.71,5.51,4.36), -.12),
    (24., -143., 22., (4.11,6.20,4.51), .16),
)


# The donor's broad bounds include a lot of empty space near its base.
# Fit the last few metres to the masonry itself, in portal coordinates.
CUT = 'DesertProvince_SandstoneReveal'
SAND = 'DesertProvince_Cuts_Red_Sandstone_Alb'


def sandstone():
    import random
    from snow_models import noise_field
    rng = random.Random(217)
    noise = noise_field(rng)

    def texel(x,y):
        grain = noise(x*.021,y*.029)
        level = y*.018+.48*grain+.17*noise(x*.063,y*.061)
        seam = max(0.,1.-abs(noise(.003*x,level*.57))*14)
        light = (23*grain+32*noise(.008*x,level)+15*noise(x*.08,y*.1)
                 +25*(rng.random()-.5)-32*seam)
        return tuple(max(0,min(255,round(value))) for value in (154+light,78+.72*light,46+.55*light))

    return [[texel(x,y) for x in range(512)] for y in range(512)]


def reveal():
    """A continuous arch-shaped return, buried through both jambs and the ridge."""
    import random
    from snow_models import Mesh, slab
    mesh = Mesh()
    rng = random.Random(1573)
    spans = [(1.,y) for y in (-1.6,-.85,-.37)]
    spans += [(math.cos(i*math.pi/16),math.sin(i*math.pi/16)) for i in range(17)]
    spans += [(-1.,y) for y in (-.37,-.85,-1.6)]
    strips = []
    for i,(u,v) in enumerate(spans):
        row = []
        rough = .53*math.cos(1.7*i)+.28*math.sin(3.1*i)
        for width,height,depth,wear in ((2.13,2.14,1.56,.09),(2.81,2.77,1.37,.19),
                (3.47,3.54,1.97,.38),(5.4,4.7,1.39,.69),(7.7,6.1,.66,1.04),
                (8.5,6.7,-2.8,.89),(8.2,6.5,-11.,.7)):
            r = wear*(rough+rng.uniform(-.42,.42))
            row.append((u*(width+r),stone.SPRING+v*(height+r),depth+r))
        strips.append(row)

    for i,(row,other) in enumerate(zip(strips,strips[1:])):
        for j in range(len(row)-1):
            points = (row[j],row[j+1],other[j+1],other[j])
            # Project horizontal strata across adjoining faces, changing
            # projection on top to retain texture depth above the crown.
            def uv(p):
                x,y,z = p
                return 256+24*x+2*z,309-19*y+9*z if 6<=i<=15 else 260-20*y+3*z
            mesh.quad(*points,None,uv=[uv(p) for p in points])
        # Return the cliff into the dark back of the tunnel. Keep it
        # behind the black plane, including below the sand.
        a,b = row[0],other[0]
        c,d = (a[0],a[1],-.48),(b[0],b[1],-.48)
        mesh.quad(a,b,d,c,None,uv=((5,8),(98,8),(98,139),(5,139)))
        if 3<=i<19:
            mesh.quad(c,d,(d[0],-2.,-.48),(c[0],-2.,-.48),None,
                      uv=((5,8),(98,8),(98,280),(5,280)))
    boxes = [slab((-7.7,-2.,-10.),(7.7,7.8,-.52)),slab((-4.8,4.31,-.54),(4.8,6.12,1.25))]
    for lo,hi in ((-7.5,-2.29),(2.29,7.5)):
        boxes.append(slab((lo,-2.,-.54),(hi,4.31,1.22)))
    return mesh,boxes


def rampart_supports(area, static, ids, api):
    """Support the exposed ends of the old windmill wall at the southern dune."""
    from lake_details import place
    import nowhere_terrace as terrace

    # Wall-local X/Z and crown height, then rock scale and relative yaw.
    # The source wall's outer masonry descends in steps. Keep the low
    # course visible, with the highest stones tucked against the wall.
    # Leave the carpet landing at west (0.4,21.8) clear.
    beds = (
        (terrace.RIGHT, terrace.WEST, (
            (7.5,35.,96.,(.74,1.22,1.34),.09),
            (3.,34.8,92.4,(.81,1.01,1.33),-.12),
            (-1.6,34.2,89.3,(.76,.86,1.04),.26),
            (5.7,29.3,93.1,(.54,.9,.72),-.2))),
        (terrace.RAMPART, terrace.EAST, (
            (8.3,-17.1,95.3,(.59,1.17,1.04),-.07),
            (4.4,-15.8,94.2,(.66,.97,1.12),.22),
            (2.1,-13.1,92.5,(.63,.78,.88),-.16))),
    )
    supports = []
    for actor, yaw, shelves in beds:
        wall, = (r for r in static['Actors'] if r['Gyaml']==actor and abs(r['Rotate'][1]-yaw)<.001)
        sx,_,sz = wall['Scale']
        for x,z,top,scale,turn in shelves:
            pos = api.local_offset(wall['Translate'],wall['Rotate'],[sx*x,0.,sz*z])
            pos[1] = top - 6.49*scale[1]  # highest point of the Colossus red rock
            rock = place(static,ROCK,f'{area}/RampartBed/{len(supports)}',pos,[0.,yaw+turn,0.],
                         list(scale),*ids,api)
            supports.append(dict(rock,wall=wall['Hash']))
    return supports


def lantern(area, dynamic, ids, maps, resource, raw, api):
    from island_hut import LAMP
    from sea_shelter import FILL
    from lake_details import place, place_points, point_template
    # Same Gerudo lantern as the islet hut, on the right of the approach.
    tag = area+'/ColossusPass/Lantern'
    pos = DUNES.local(5., .25, 5.)
    lamp = place(dynamic, LAMP, tag, pos, [0.,DUNES.yaw,0.], [2.4]*3, *ids, api)
    path = api.LIGHT_SCENE.format(area)
    lights = api.byml.loads(maps[path])
    point = dict(name=tag, position=DUNES.local(5.,1.16,5.))
    place_points(lights, [dict(setting=FILL, lights=[point])], point_template(raw, api), raw, api)
    maps[path] = api.byml.dumps(lights)
    resource.need(path, len(maps[path])+65536)
    return dict(lamp, actor=LAMP, light=point)


def add(starts, maps, tables, resource, raw, scene_path, api):
    from farore_well import identity, place_start
    from lake_details import place
    import flooded_wasteland as sea
    import sea_crossings

    source = sea_crossings.SHORE_ROCK
    packs, model = api.static_props.make(ROCK, source, source+'__Physical', tables, resource, raw, api,
                                        radii=dict(calc=490.,display=610.,load=650.), instance_headroom=131072)
    maps.update(packs)
    # Small copies otherwise pop in right beside the player.
    next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == ROCK)['ApplyScaleType'] = 'Ignore'

    routes = {}
    for area in (*FIELDS, sea.NOWHERE):
        province = area == sea.NOWHERE
        if province:
            mouth, event, start, height = DUNES, TO_TEMPLE, DUNES_START, .48
        else:
            mouth, event, start, height = TEMPLE, TO_DUNES, TEMPLE_START, 1.2
        fixed, moving = (scene_path(area, layer) for layer in ('Static', 'Dynamic'))
        static, dynamic = (api.byml.loads(maps[p] if p in maps else raw(p)) for p in (fixed, moving))
        template = next(a for a in dynamic['Actors'] if a['Gyaml'] == 'StartPos'
                        and a.get('Name') == (sea.DUNE_START if province else 'SpiritRequiem'))
        landing = place_start(starts[area], start, area+'/'+start, static, dynamic,
                              mouth.local(y=height, z=5.25), [0., mouth.yaw, 0.], api, template=template)
        ids = identity((static, dynamic))
        door = stone.crossing(area, mouth, event, static, ids, maps, resource, api, logic=stone.DESERT_LOGIC)
        if province:
            import snow_models
            collar = snow_models.install(CUT,*reveal(),maps,tables,resource,raw,api,atlas=SAND,painter=sandstone)
            seat = place(static,CUT,area+'/ColossusPass/Reveal',mouth.local(),[0.,mouth.yaw,0.],
                         mouth.size(),*ids,api)
            door['reveal'] = dict(seat,**collar)
            door['rampart_supports'] = rampart_supports(area, static, ids, api)
            door['lantern'] = lantern(area, dynamic, ids, maps, resource, raw, api)
        for i, (x, z, rise, scale, angle) in enumerate(RIDGE if province else SHOULDERS):
            pos = mouth.local(x, rise, z)
            rock = place(static, ROCK, f'{area}/ColossusPass/Rock{i}', pos, [0., mouth.yaw+angle, 0.],
                         list(scale), *ids, api)
            door['backing'].append(rock)
        routes[area] = dict(door, start=landing)
        maps[fixed], maps[moving] = api.byml.dumps(static), api.byml.dumps(dynamic)
    return dict(model=model, routes=routes)
