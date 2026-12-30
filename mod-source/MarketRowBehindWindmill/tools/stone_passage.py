"""Recessed masonry portals. Local +Z points away from the original wall."""
from dataclasses import dataclass
import math
from pathlib import Path


@dataclass(frozen=True)
class Portal:
    x: float
    y: float
    z: float
    yaw: float = 0.
    scale: float = 1.

    def local(self, x=0., y=0., z=0.):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return [self.x + self.scale * (x*c + z*s), self.y + self.scale*y,
                self.z + self.scale * (z*c - x*s)]

    def size(self, x=1., y=1., z=1.):
        return [self.scale*x, self.scale*y, self.scale*z]


# East shore beside the shared River Cliff E_02, facing down the bank.
# The path out angles south to land between the waterline and the small rocks.
FOUNTAIN = Portal(69.46, 101.74, 11.95, -.99)
PASS = Portal(-30., 62.14, 124.1, math.pi, 1.12)

ACTOR = 'LightAges_StonePassage'
ARCH = 'LightAges_StoneArchway'
PASS_OPEN = 'SnowMountain_FountainPassOpen'
WINDMILL_OPEN = 'MarketRowWindmill_GardenPassOpen'
ATLAS = 'LightAges_Weathered_Masonry_Stone_Alb'
NORMAL = ATLAS.removesuffix('_Alb') + '_Nrb'
SPRING = 1.94
THROAT = 1.54
DEPTH = 2.24
COUNT = 13
KEY_HEIGHT = 4.05
KEY_CENTRE = (448, 82)
KEY_PITCH = (204, 154)  # pixels per metre inside the 128 × 192 panel


def key_uv(point):
    # Project in the plane of the cut. Fitting the rectangle to the four
    # uneven corners would pinch the lower ray and skew the ring diagonally.
    x, y, _ = point
    return KEY_CENTRE[0]+KEY_PITCH[0]*x, KEY_CENTRE[1]-KEY_PITCH[1]*(y-KEY_HEIGHT)


def light_carving(x, y, grain, relief, fleck, crack):
    """Four long points through an old gilt rim, with shorter rays cut into the bed."""
    # The widest instances at sea are stretched vertically by about 15%.
    # Cut the light a little wider than tall to share it across the gates.
    u = abs(x+.5-KEY_CENTRE[0]) / (KEY_PITCH[0]*.190)
    v = abs(y+.5-KEY_CENTRE[1]) / (KEY_PITCH[1]*.181)
    r = math.hypot(u, v)
    long, short = max(u, v), min(u, v)
    angle = math.atan2(short, long)
    wear = max(0., .48*crack - .56*fleck - .012*grain)
    # Distances measured in the stone plane. Taper the arms to fine tips
    # and break the rim occasionally where a vein crosses the engraving.
    point = min(1.-long, .037+.34*max(0., 1.-long)**2.4-short)
    ring = .054-abs(r-.814)
    ray = min(.48+.15*math.cos(8*angle)-r, .049-abs(math.sin(8*angle))*r/8)
    cut = max(point, ring, ray) - .036*wear
    bevel = min(1., max(0., .48+cut*10))
    bed = min(1., max(0., (.955-r)*10))
    centre = max(0., 1.-r*3)
    depth = .68*relief - 3.8*bed + 4.8*bevel + 2.4*centre - 1.6*wear*bed
    gold = bevel*max(0., 1.-wear)
    value = 154 + .76*grain - 85*bed + 67*bevel + 48*centre
    color = (value+44*gold, value+15*gold, value+3-37*gold)
    return tuple(round(min(242, max(8, c))) for c in color), depth


def finish():
    """Sixteen split granite faces, a carved key, a dark reveal and long stone returns."""
    import random
    import weathered_stone
    from snow_models import noise_field

    rng = random.Random(217)
    noise = noise_field(rng)
    slate = [(rng.uniform(103, 155), rng.uniform(-5., 8.)) for _ in range(16)]
    depth = [[0.] * 512 for _ in range(512)]

    def grain(x, y):
        grit = rng.gauss(0., 8.)
        fleck = noise(x*.33, y*.31)
        seam = noise(x*.027, y*.031) + .13*noise(x*.11, y*.135)
        planes = noise(x*.036, .107*y+.44*seam-.019*x)
        k = grit + 21*planes + 14*fleck + 15*seam
        crack = max(0., 1.-abs(seam)*19)
        lip = max(0., 1.-abs(seam+.065)*18)
        k += 12*lip - 37*crack
        relief = 1.65*planes + .52*fleck + .013*grit + .46*lip - 2.45*crack
        if y >= 448:
            # A continuous strip for the deeper, exposed sides of the open arch.
            depth[y][x] = .83*relief
            base, warm = 97. + 10*noise(x*.012, 3.8), 1.
            k *= .8
        elif y >= 384:
            # Keep the fade into the closed passage independent of its stone grain.
            light = min(1., max(0., (x-42)/465))**1.45
            depth[y][x] = relief * light * .54
            v = 2 + light*(60+.76*k)
            return tuple(max(1, round(v*c)) for c in (.93, .97, 1.))
        elif x < 384:
            base, warm = slate[x//96+4*(y//96)]
            u, v = x%96-48, y%96-48
            chip = max(abs(u), abs(v)) + 3*fleck + 2*planes
            k -= min(55, max(0., chip-38)*7)
            relief -= min(5., .075 * max(0., chip-35)**2)
        elif y < 192:
            colour, depth[y][x] = light_carving(x, y, k, relief, fleck, crack)
            return colour
        else:
            base, warm = (72., 1.) if y < 288 else (33., 2.)
            k *= .65
            relief *= .75 if y < 288 else .35
        depth[y][x] = relief
        return tuple(max(8, min(242, round(base+k+c))) for c in (warm-4, 0, 4-warm))

    colour = [[grain(x,y) for x in range(512)] for y in range(512)]
    normals = [[None] * 512 for _ in range(512)]
    panels = [(x, y, x+96, y+96) for y in range(0,384,96) for x in range(0,384,96)]
    panels.extend(((384,0,512,192), (384,192,512,288), (384,288,512,384),
                   (0,384,512,448), (0,448,512,512)))
    for box in panels:
        weathered_stone.shade_panel(colour, depth, normals, box)
    return colour, normals


def install(maps, tables, resource, raw, api, *, through=False):
    """Both the freestanding arch and the recessed portal share one granite finish."""
    import hike_finish
    import snow_models as art

    if f'Tex/{NORMAL}.bntx.zs' not in maps:
        art.rigid.finish.install_relief(ATLAS, *finish(), maps, resource, raw)
    mesh, boxes = masonry(through=through)
    art.rigid.align_tangents(mesh)
    info = art.install(ARCH if through else ACTOR, mesh, boxes, maps, tables, resource, raw, api,
                       far=through, atlas=ATLAS, normal_map=NORMAL)
    hike_finish.outdoor_relief(maps, resource, info['model'])
    return dict(info, normal_map=NORMAL)


def masonry(*, through=False):
    import random
    from snow_models import Mesh, slab

    mesh = Mesh()
    rng = random.Random(702)
    cuts = random.Random(614)
    side = (392, 200, 112, 80)
    grout = (392, 296, 112, 80)

    def granite(i):
        return (96*(i%4)+5, 96*((i//4)%4)+5, 86, 86)

    def vault_panel(a, b):
        # Run the long axis through the opening. Stagger the cuts so the
        # same crack doesn't repeat all the way up the door jamb.
        height = min(50, round(80 * math.dist(a, b)))
        return (cuts.randrange(8, 304), cuts.randint(455, 505-height), 200, height)

    def quad(points, panel, detail=0):
        if panel is None:
            mesh.quad(*points, None, detail, uv=[key_uv(p) for p in points])
            return
        x, y, w, h = panel
        mesh.quad(*points, None, detail, uv=((x,y+h), (x+w,y+h), (x+w,y), (x,y)))

    def block(outline, z, panel, rim=.11, rear=DEPTH-.42, detail=0):
        # Corners of the hewn face recede unevenly into four sloping arrises.
        cx, cy = (sum(axis)/4 for axis in zip(*outline))
        bed = [(x,y,rear) for x,y in outline]
        edge = [(x,y,z-rng.uniform(.035,.081)) for x,y in outline]
        face = []
        for x,y in outline:
            t = rng.uniform(.72,1.31)*rim
            face.append((x+(cx-x)*t, y+(cy-y)*t, z))
        # On an open bridge both sides are seen at close range. Cut the
        # matching bevel into the back of each stone, sharing its sides.
        if through:
            bed = [(x,y,-.18-(zz-DEPTH+.21)) for x,y,zz in edge]
            back = [(x,y,-.18-(zz-DEPTH+.21)) for x,y,zz in face]
            quad(back[::-1], panel, detail)
        quad(face, panel, detail)
        for i in range(4):
            j = (i+1)%4
            # A narrow cut of granite on each rim keeps the grain in scale
            # and leaves the carved light on the two broad faces only.
            x, y, w, _ = granite(rng.randrange(16))
            strip = (x, y+36, w, 14)
            if through:
                quad((bed[j],bed[i],back[i],back[j]), strip, 1)
            quad((edge[i],edge[j],face[j],face[i]), strip, detail)
            if through:
                quad((bed[j],edge[j],edge[i],bed[i]), vault_panel(bed[i], bed[j]), 1)
            else:
                quad((bed[i],bed[j],edge[j],edge[i]), side, max(detail,1))

    def arch(angle, radius):
        return radius*math.cos(angle), SPRING+radius*math.sin(angle)

    def section(angle):
        return [arch(angle, THROAT), arch(angle, 2.37)]

    # A closed shell under the blocks, including the intrados and rear.
    # This still reads as a complete vault at the longest draw distance.
    bottom = -1.35 if through else -.47
    rows = [[(THROAT,bottom),(2.37,bottom)]]
    rows.extend(section(math.pi*i/COUNT) for i in range(COUNT+1))
    rows.append([(-THROAT,bottom),(-2.37,bottom)])
    for (a,b),(d,c) in zip(rows,rows[1:]):
        quad([(*p,DEPTH-.21) for p in (a,b,c,d)], grout)
        quad([(*p,-.18) for p in (d,c,b,a)], grout if through else side)
        quad([(*b,-.18),(*c,-.18),(*c,DEPTH-.21),(*b,DEPTH-.21)], granite(rng.randrange(16)))
        lining = vault_panel(a, d) if through else (9,392,493,48)
        quad([(*a,-.18),(*a,DEPTH-.21),(*d,DEPTH-.21),(*d,-.18)], lining)
    # Seal the rear from either side. Turn the light falloff upright for
    # a faint reflection from the path at the bottom of the dark reveal.
    for sign, offset in (() if through else ((1.,.026),(-1.,-.16))):
        quad([(-sign*1.57,SPRING+1.6,offset),(-sign*1.57,-.47,offset),
              (sign*1.57,-.47,offset),(sign*1.57,SPRING+1.6,offset)], (8,393,239,45))
    # Each voussoir has its own pitch, radius, reveal and projection.
    for i in range(COUNT):
        lo, hi = math.pi*i/COUNT+.004, math.pi*(i+1)/COUNT-.004
        is_key = i == COUNT//2
        outer = 2.68 if is_key else rng.uniform(2.40,2.52)
        inner = 1.36 if is_key else rng.uniform(1.46,1.54)
        ring = [arch(lo, inner),arch(lo, outer),arch(hi, outer),arch(hi, inner)]
        block(ring[3:]+ring[:3] if is_key else ring, 2.49 if is_key else rng.uniform(2.24,2.36),
              None if is_key else granite(i*7), .17)
    for sign in (-1.,1.):
        for i, (low, high, inner, outer, depth) in enumerate((
                (-.46,.33,1.39,2.67,2.51),(.35,.76,1.5,2.51,2.32),
                (.78,1.25,1.51,2.44,2.27),(1.27,1.68,1.49,2.47,2.31),
                (1.70,1.93,1.37,2.64,2.48))):
            if through and i == 0:
                low = bottom
            a,b = sorted((sign*inner, sign*(outer+rng.uniform(-.05,.05))))
            block([(a,low),(b,low),(b,high),(a,high)],depth,granite(rng.randrange(16)),.15)
        if through:
            continue
        # Stagger the returns where the freestanding face meets the bank.
        for j in range(4):
            y = j*.482
            joint = .78 + .46*(j%2)
            for u,v in ((-.17,joint-.01),(joint+.01,2.1)):
                # Sink each beveled edge directly into the continuous shell.
                def course(r, inset):
                    a,b = (v,u) if sign > 0 else (u,v)
                    return [(sign*r, y+h, z) for z,h in (
                        (a+sign*inset,inset),(b-sign*inset,inset),
                        (b-sign*inset,.47-inset),(a+sign*inset,.47-inset))]
                rim, bed = course(2.42+rng.uniform(.01,.08),.035), course(2.365,0.)
                level = 1 if j else 2
                quad(rim,granite(rng.randrange(16)),level)
                for k in range(4):
                    quad((bed[k-1],bed[k],rim[k],rim[k-1]),side,level)
        # Loose broken stones run into the bank at the foot of each jamb.
        for j in range(4):
            x = sign*(2.46+.25*j)
            y = (.32,.43,.27,.12)[j]
            lo,hi = sorted((x-sign*.28,x+sign*.25))
            block([(lo-.08,-.29),(hi+.07,-.29),(hi-.03,y*rng.uniform(.47,1.)),(lo+.14,y)],
                  (2.40,2.14,1.66,1.92)[j], granite(rng.randrange(16)),.46, .06, 1)
    if through:
        # Centre the vault on the route marker. No threshold, trigger,
        # black reveal or invisible wall across the opening.
        mid = (DEPTH-.21-.18)/2
        mesh.vertices = [((x,y,z-mid),*data) for (x,y,z),*data in mesh.vertices]
        return mesh, [slab((-2.45,bottom,-1.23),(-1.49,3.35,1.23)),
                      slab((1.49,bottom,-1.23),(2.45,3.35,1.23)),
                      slab((-1.49,3.35,-1.23),(1.49,4.35,1.23))]
    boxes = [slab((-2.42,-.45,-.16),(-1.49,3.35,2.31)),
             slab((1.49,-.45,-.16),(2.42,3.35,2.31)),
             slab((-1.49,3.35,-.16),(1.49,4.2,2.31)),
             slab((-1.49,-.45,-.16),(1.49,3.35,.02))]
    return mesh, boxes


# Keep the six Goron City boulders and the Fire Temple originals intact.
# The gate has its own one-hit life, target and map-local respawn policy.
WALL = 'LightAges_IronSeal'
WALL_DONOR = 'Obj_BrokenRock_A_02'
WALL_SOURCE = 'Banc/GoronCity/GoronCity_Adult_Dynamic.bcett.byml.zs'
WALL_HASH = 2214331431043654664
COLOSSUS_WALL_HASH = 8191645511991490894
BREAK_LOGIC = 'Logic/Gimmick_Bomb_Destruction_02_71ee.logic.module.ainb'
ROUTE_LOGIC = 'Logic/LightAges_FountainPass.logic.module.ainb'
FOUNTAIN_WALK = 'Logic/LightAges_FountainWalk.logic.module.ainb'
GARDEN_LOGIC = 'Logic/LightAges_WindmillPass.logic.module.ainb'
DESERT_LOGIC = 'Logic/LightAges_ColossusPass.logic.module.ainb'
DESERT_OPEN = 'DesertProvince_ColossusPassOpen'
BURNT_LOGIC = 'Logic/LightAges_BurntPass.logic.module.ainb'
BURNT_OPEN = 'BurntMountain_GardenPassOpen'
RETURN_LOGIC = 'Logic/LightAges_WindmillReturn.logic.module.ainb'
LOCKS = {ROUTE_LOGIC: PASS_OPEN, GARDEN_LOGIC: WINDMILL_OPEN, DESERT_LOGIC: DESERT_OPEN, BURNT_LOGIC: BURNT_OPEN}


def compile_locks(romfs, destination):
    """Reuse the Desert Colossus death latch, solved sound and autosave."""
    from ainb import AINB
    import carpenter_flags
    from fortress_visit import bind_bool
    import kings_second_helping_dreams as sensors

    source = AINB.from_binary((romfs / BREAK_LOGIC).read_bytes()).as_dict()
    templates = {node['Name']: node for node in source['Nodes']}
    for path, key in LOCKS.items():
        logic = sensors.map_logic(romfs, path)
        logic.templates.update(templates)
        opened = logic.flag(key)
        hide = [opened]
        if path == GARDEN_LOGIC:
            # Construction replaces this entrance, even if nobody broke it.
            houses = logic.flag(carpenter_flags.LOADED['B'])
            hide.append(houses)
        absent, present = logic.gate(*hide, either=True)
        def remember(signal):
            latch = logic.node('OperateORFixInputTrue')
            bind_bool(latch, 'BoolMulti', signal)
            return logic.output(latch, 'True')

        near = sensors.threshold(logic, 'FootOfPass')
        rock = logic.controller('Barrier', present, absent)
        # A missing actor may report Dead. Only a rock observed alive
        # at this arch may unlock it, and only while the player is here.
        seen = remember(logic.gate(present, near, logic.output(rock, 'Logic_Alive'))[0])
        fractured = logic.output(rock, 'Dead')
        smashed = remember(logic.gate(present, near, seen, fractured)[0])
        # Do not delete the actor on the hit frame. Give the engine's
        # fracture, metal shards and sound a chance to start.
        solved = remember(logic.delay(smashed, 15))
        sensors.persist(logic, key, solved)
        bind_bool(logic.node('TriggerRequestAutoSave'), 'IsDrive', solved)
        # Let the stone break first, then sound the discovery before the
        # walking transition can take the player out of this scene.
        sound = logic.node('TriggerGeneralStartReadRiddle')
        bind_bool(sound, 'IsDrive', logic.delay(solved, 12))
        if path == ROUTE_LOGIC:
            # The actor can be absent on a return visit. Give the player
            # sensor its own group with no dependence on that actor loading.
            logic.write(destination / Path(path).name)
            path = FOUNTAIN_WALK
            logic = sensors.map_logic(romfs, path)
            opened = logic.flag(key)
        inside = sensors.threshold(logic, 'Approach')
        ready = logic.delay(opened, 24 if path == FOUNTAIN_WALK else 48)
        if path == GARDEN_LOGIC:
            ready = logic.gate(ready, logic.gate(houses, either=True)[1])[0]
        request = logic.node('ActorLogicEventRequestActor', 'Crossing')
        bind_bool(request, 'EventRequestTrigger', logic.gate(inside, ready)[0])
        logic.write(destination / Path(path).name)

    # The courtyard can also be reached from the mountain before the
    # windmill is opened. Its outward walk must not strand that player.
    logic = sensors.map_logic(romfs, RETURN_LOGIC)
    bare = logic.gate(logic.flag(carpenter_flags.LOADED['B']), either=True)[1]
    inside = sensors.threshold(logic, 'Approach')
    request = logic.node('ActorLogicEventRequestActor', 'Crossing')
    bind_bool(request, 'EventRequestTrigger', logic.gate(inside, bare)[0])
    logic.write(destination / Path(RETURN_LOGIC).name)


def install_boulder(maps, tables, resource, raw, api):
    """Keep the original fracture model, destruction physics, sounds and damage sensor."""
    import carpenter_flags
    from encounters import clone_pack, set_damage_rate

    donor, = (a for a in api.byml.loads(raw(WALL_SOURCE))['Actors'] if a['Hash'] == WALL_HASH)
    if donor['Gyaml'] != WALL_DONOR or not donor['Bakeable']:
        raise ValueError('Unexpected Goron City hammer barrier')

    def hammer_only(data):
        table = api.zstool.Byml(data).root['ExternalDamageParameters']
        hammer = carpenter_flags.name_hash('Hammer')
        if table['ExternalDamageExceptionDefines'] or table['DamageRates'][hex(hammer)] <= 0:
            raise ValueError('Unexpected hammer damage rules')
        for key, rate in table['DamageRates'].items():
            if rate and int(key, 16) != hammer:
                data = set_damage_rate(data, hammer, int(key, 16), 0., api.byml)
        return data

    def target(shape):
        # The old hit box ended behind the leading facets. Enlarge only
        # the native attack hull, leaving the solid metal footprint alone.
        factor = 1.18
        for part in shape['Polytope']:
            for v in part['Vertices']:
                for axis in 'XZ':
                    v[axis] *= factor
        auto = shape['AutoCalc']
        for field in ('Center', 'Min', 'Max'):
            for axis in 'XZ':
                auto[field][axis] *= factor
        auto['Volume'] *= factor**2
        tensor = auto['Tensor']
        for axis in 'XZ':
            tensor[axis] += .5 * tensor['Y'] * (factor**2 - 1)
        tensor['Y'] *= factor**2

    def edit(source, components, param, private):
        # The map latch owns persistence, even on a trip from the other side.
        components['ActorGameDataSetting'] = (
            '?Component/ActorGameDataSetting/BancResetNoItemWarp.game__component__ActorGameDataSetting.bgyml')

        def life(data):
            for field, change, fork in (('DamageParameters', hammer_only, private),
                                        ('LifeParameters', lambda value: value.update(MaxLife=1), param)):
                old = data[field].removeprefix('Work/').removesuffix('.gyml')+'.bgyml'
                path = Path(old)
                unique = str(path.with_name(source + path.name[path.name.index('.'):]))
                data[field] = api.fmt.work(fork(unique, change, donor=old))

        life_path = components['LifeRef'][1:]
        components['LifeRef'] = '?' + param(life_path.replace('WallCrack', source), life, donor=life_path)

        # Keep the game's fracture and sound links, but don't spawn a
        # baked WallCrack (its parent also brings in a NavMeshCut body
        # and a landmark lifetime). Use the same live body as the arch.
        parent = api.byml.loads(native.read(api.fmt.actor_path('WallCrack')))['Components']
        shell = api.byml.loads(fixed[paths['actor']])['Components']
        for key in ('ActorGameDataSetting', 'DestructionRef', 'ELinkRef', 'SLinkRef', 'XLinkRef',
                    'LifeRef', 'ModelBindRef', 'ReactionRef', 'SensorHitRef', 'WorldInfoRef'):
            shell[key] = components[key]
        for key in ('AffiliationRef', 'BlackboardRef', 'EventPerformerRef'):
            shell[key] = parent[key]
        death = parent['DeathRef'][1:]
        shell['DeathRef'] = '?' + param(death.replace('CrackObjectCommon', source),
                                        lambda data: data.update(IfNotAffiliationAIGroup=False), donor=death)
        components.clear()
        components.update(shell)

        # The damage volume must follow the runtime body. The stock
        # static-world sensor has no baked placement on these maps.
        ctrl = api.byml.loads(fixed[paths['controller']])
        stock = api.byml.loads(native.read('Phive/ControllerSetParam/Ptm_WallCrack_01.phive__ControllerSetParam.bgyml'))
        for key in ('CColSensorNamePathAry', 'ControllerSensorNamePathAry', 'RigidBodySensorNamePathAry'):
            ctrl[key] = stock[key]
        sensor, = ctrl['RigidBodySensorNamePathAry']
        original = sensor['FilePath'].removeprefix('Work/').removesuffix('.gyml')+'.bgyml'
        body = api.byml.loads(fixed[paths['body']])
        def moving(data):
            data.update(MotionType=body['MotionType'], EnableLayerHitMask='ObjectReceipt')
        sensor['FilePath'] = api.fmt.work(param(original.replace('Ptm_WallCrack_00', source), moving, donor=original))
        hit = param(f'Phive/ShapeParam/{source}__Tgt.phive__ShapeParam.bgyml', target)
        ctrl['ShapeNamePathAry'].append(dict(Name='Tgt', FilePath=api.fmt.work(hit)))
        fixed[paths['controller']] = api.byml.dumps(ctrl)

    stock = raw(f'Pack/Actor/{WALL_DONOR}.pack.zs')
    native = api.zstool.Sarc(stock)
    paths = api.paths(WALL)
    _, fixed, _ = api.make_pack(WALL, WALL_DONOR, stock, raw(f'Pack/Actor/{api.fmt.FLAG}.pack.zs'),
                                WALL_DONOR+'__Physical')
    path, data = clone_pack(WALL_DONOR, resource, tables, raw, api, edit, name=WALL)
    archive = api.zstool.Sarc(data)
    files = {k:archive.read(k) for k in archive.names()}
    fixed[paths['actor']] = api.byml.dumps({'Components':api.byml.loads(files[paths['actor']])['Components']})
    for key, value in fixed.items():
        resource.need(key, len(value)+16384)
    files.update(fixed)
    maps[path] = api.zsmod.sarc_pack(files, like=data)
    resource.need(path, len(maps[path])+65536)
    info, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == WALL)
    info.pop('PreActorRenderInfoHeapSize', None)
    heap = info['InstanceHeapSize']
    info.update(IsFarActor=False, UsePreActorRenderer=False, IsNotTurnToActor=False,
                IsSinglePreActorRender=False, CalcRadius=80., DisplayRadius=140., LoadRadius=200.,
                InstanceHeapSize=type(heap)(heap+192*1024))
    game, = (r for r in tables[api.fmt.GAMEACTORINFO] if r['__RowId'] == WALL)
    game.update(MaxLife=1, IsBakeCaster=False)


def barrier(scene, label, portal, ids, api, *, logic):
    from lake_details import place

    # A stone at full depth pokes out through the portal. Compress only
    # the depth and recess the village one farther for the return spawn.
    depth = .34 if logic == GARDEN_LOGIC else .71
    turn = [0., portal.yaw, 0.]
    record = place(scene, WALL, label+'/BreakableIron', portal.local(y=-.19, z=depth), turn,
                   portal.size(1.07, .97, .72), *ids, api)
    scene['Actors'][-1].pop('Bakeable')
    near = place(scene, 'Area', label+'/FootOfPass', portal.local(y=-1., z=6.), turn,
                 portal.size(17., 7., 13.), *ids, api)
    scene['Actors'][-1].pop('Bakeable')
    return dict(record, actor=WALL, source_actor=WALL_DONOR, source_scene=WALL_SOURCE, source_hash=WALL_HASH,
                shape=WALL_DONOR+'__Physical', unlock=LOCKS[logic], near=near)


def walk_through(graph, mouth, trip):
    from light_temple import wait

    fade = graph.action('CrossFade', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}, trip)
    # Begin fading in stride, without waiting on pathfinding at the back wall.
    return graph.action('CrossThreshold', 'Player_Event', 'EventPlayerMove', {
        'WorldPos': mouth.local(z=.5), 'MoveSpeed': 3.3, 'DecSpeedDistance': .3, 'IsSheathed': True,
        'ApplySlowMove': False, 'IsContinueMoveAnimeAfterFinish': False, 'IsWaitEnd': False,
    }, wait(graph, 'UnderArch', 10, fade))


def crossing(area, portal, event, static, ids, maps, resource, api, *, logic=ROUTE_LOGIC, bank=None, seal=None,
             approach=None):
    from lake_details import place

    label = area+'/'+event
    turn = [0., portal.yaw, 0.]
    door = place(static, ACTOR, label+'/Arch', portal.local(), turn, portal.size(), *ids, api)
    plug = seal or barrier(static, label, portal, ids, api, logic=logic)
    trigger = walk_sensor(static, label, portal, event, logic, ids, maps, resource, api,
                          barrier_record=None if seal else plug, approach=approach)
    backing = seat_bank(label, portal, bank, static, ids, api) if bank else []
    return dict(door, **trigger, barrier=plug, backing=backing)


def walk_sensor(static, label, portal, event, logic, ids, maps, resource, api, *,
                barrier_record=None, approach=None):
    from lake_details import place
    import character_talk as talk
    import pond_zora

    turn = [0., portal.yaw, 0.]
    # Reach past the lip on the thawed bank. The return start is at
    # local Z 4.9, safely outside the new threshold at 3.05.
    lock = None
    bindings = []
    if barrier_record:
        bindings = [('Barrier', barrier_record), ('FootOfPass', barrier_record['near'])]
    if logic == ROUTE_LOGIC:
        lock = logic
        pond_zora.add_presence(static, lock, bindings, ids[0], maps, resource, api)
        bindings = []
        logic = FOUNTAIN_WALK
        if portal == FOUNTAIN:
            approach = (portal.local(y=1., z=1.65), 1.34, 1.4)
    center, width, depth = approach or (portal.local(y=1., z=1.31), 1.34*portal.scale, 1.11*portal.scale)
    # Keep the event and map anchor at the original position. The Area
    # starts just below the sill and only needs to catch a walking player.
    foot = [center[0], portal.y - .20, center[2]]
    sensor = place(static, 'Area', label+'/Approach', foot, turn, [width, 1.5, depth], *ids, api)
    static['Actors'][-1].pop('Bakeable')
    request = place(static, 'EventRequestActor', label+'/Crossing', center, turn, [1.]*3, *ids, api)
    static['Actors'][-1].pop('Bakeable')
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
    refs = [*bindings, ('Approach', sensor), ('Crossing', request)]
    pond_zora.add_presence(static, logic, refs, ids[0], maps, resource, api)
    result = dict(approach=sensor, request=request, event=event, logic=logic)
    if lock:
        result['lock'] = lock
    return result


def seat_bank(label, portal, bank, static, ids, api):
    from lake_details import place

    turn = [0., portal.yaw, 0.]
    # Seat the freestanding portals into the bank. The low shoulders stay
    # outside the opening and the high cap is behind the dark reveal.
    backing = []
    # Ash copies the snow masses in landscape(). Extend both shoulders
    # into the south rim. Keep the near face behind the tunnel lining,
    # with a deeper, offset crest visible from the upper switchbacks.
    ridge = ((-.65,-2.0,-6.92,4.2,5.6,3.10),
             (-8.55,-2.1,-4.32,3.05,4.2,2.52),
             (8.05,-1.7,-4.48,2.86,3.6,2.7),
             (-3.9,-2.45,-12.1,5.65,7.75,4.4),
             (7.4,-2.2,-11.65,4.48,5.95,4.24),
             (-4.65,-1.34,-.81,1.31,2.88,1.38),
             (4.38,-1.05,-.76,1.16,2.29,1.28))
    banks = (
            (-.12,-.87,-3.39,2.52,2.64,1.52),
            (-4.2,-.68,-.54,1.10,1.62,1.21),
            (4.11,-.54,-.27,1.08,1.31,1.12))
    for i, (x, y, z, width, height, depth) in enumerate(ridge if portal == PASS else banks):
        if portal == FOUNTAIN and i == 1:
            # The rock origin is at its base. Sink the toe 1.65 m toward
            # the water and raise the 2.8 m donor's crown another metre.
            y -= 1.65
            height += 2.65/2.8
            depth += .32
        backing.append(place(static, bank, label+'/Bank'+str(i),
                             portal.local(x,y,z), turn, portal.size(width,height,depth), *ids, api))
    return backing


def windmill(village, scene_path, resource, api):
    """Use a short automatic threshold, clear of the return point and house handle."""
    from farore_well import identity
    import mansion_garden as garden

    for area, check in village['report']['middle_door_checks'].items():
        original = check['original']
        path = scene_path(area, 'Static')
        scene = api.byml.loads(village['maps'][path])
        leaf, = (r for r in scene['Actors'] if r['Hash'] == original['hash'])
        if not leaf['Presence']['IsNegation'] or leaf['Gyaml'] != 'MarketRowWindmill_MiddleDoor':
            raise ValueError(f'Unexpected wall door in {area}')
        # A door leaf is hinged at its edge. Center the arch on the Check.
        position = [*original['position'][:2], check['position'][2]]
        position[1] -= .30  # Bury the downhill jamb without moving the built door.
        leaf.update(Gyaml=ACTOR, Translate=position, Scale=[.82]*3)
        portal = Portal(*position, leaf['Rotate'][1], leaf['Scale'][0])
        ids = identity((scene, api.byml.loads(village['maps'][scene_path(area, 'Dynamic')])))
        plug = barrier(scene, area+'/WallDoor', portal, ids, api, logic=GARDEN_LOGIC)
        trigger = walk_sensor(scene, area+'/WallDoor', portal, garden.ENTRY, GARDEN_LOGIC,
                              ids, village['maps'], resource, api, barrier_record=plug,
                              approach=(portal.local(y=1.5,z=.44), 1.04, .61))
        original.update(actor=ACTOR, position=position, scale=leaf['Scale'], barrier=plug, **trigger)
        next(layer for layer in village['report']['scenes'][area] if layer['path'] == path)['added'] += 6
        village['maps'][path] = api.byml.dumps(scene)
