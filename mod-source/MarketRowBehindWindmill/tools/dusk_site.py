"""Install Dusk Island and the torch passage into the native sea build."""
import math
import field_scenes
import random
from collections import Counter
from functools import partial

import dusk_island as dusk
import dusk_masonry as stone
import dusk_ruins as ruins
import dusk_shore as coast
import field_guards
import dusk_landing as dock
import island_garden as grove
import mountain_trails as trails
import sea_crossings as routes
import sea_village as village
from lake_details import place
from pond_zora import add_presence


def actor(scene, ids, api, name, key, pos, *, yaw=0., pitch=0., size=(1.,1.,1.), params=None, live=False):
    item = place(scene,name,dusk.AREA+'/'+key,list(map(float,pos)),[float(pitch),float(yaw),0.],list(map(float,size)),*ids,api)
    obj = scene['Actors'][-1]
    if live:
        obj.pop('Bakeable')
    if params:
        obj['Dynamic'] = params
    return dict(item,actor=name)


def crossing(scene, ids, api, event, pos, size, maps, resource):
    import character_talk as talk
    sensor = actor(scene,ids,api,'Area',event+'/Area',pos,size=size,live=True)
    request = actor(scene,ids,api,'EventRequestActor',event+'/Prompt',pos,
                    params={'RequestEventName':talk.event_name(event)},live=True)
    logic = dusk.module(event)
    add_presence(scene,logic,[('Passage',sensor),('Ask',request)],ids[0],maps,resource,api)
    return dict(sensor=sensor,request=request,logic=logic)


def channel(shore, moving, ground, level, starts, template, maps, resource, api, raw, scene_path):
    import nowhere_terrace as terrace
    import flooded_wasteland as sea
    import palm_island
    from farore_well import identity, place_start

    ids = identity((shore,moving))
    tops = []
    for i,(x,z) in enumerate(dusk.BEACONS):
        key = f'Beacon{i}/'
        # The HookIslet physical mesh has its walkable top at local Y=0.
        y = level-.30
        floor = ground(x,z)
        if floor > level-1.6:
            raise ValueError('Dusk passage must be offshore')
        # Keep the islets narrow in plan. Extend the foot down through the
        # actual wasteland seabed so there are no suspended rocks underwater.
        reef = actor(shore,ids,api,dock.REEF,key+'Reef',(x,y,z),size=(.215,(y-floor+2.)/24.,.215))
        # Match the Gerudo torches by the Zora village, including the
        # solid inner stand and one metre of burial below the local bank.
        torch = terrace.sea_torch(moving, dusk.AREA+'/'+key+'Torch', [x,y-1.,z],
                                  routes.GATE_SIZES[0], ids, api)
        tops.append(dict(reef=reef,torch=torch,seabed=floor))
    x,z = dusk.SEA_XZ
    # The west wall follows the line of the torches. Give the skiff
    # room to reach the prompt before its forward clearance probe stops it.
    sensor = crossing(shore,ids,api,dusk.GO,(x+4.5,level-2.6,z),(4.5,11.,8.),maps,resource)
    # Use the same safe, dry quay used by the existing island. It works
    # without a deed and the skiff can be borrowed again from here.
    positions = starts[sea.AREA]
    quay = positions[palm_island.RETURN]
    arrival = place_start(positions,dusk.RETURN,dusk.AREA+'/Quay',shore,moving,
                          quay['Trans'],quay['Rot'],api,template=template)
    return dict(beacons=tops,crossing=sensor,arrival=arrival,landing=quay['Trans'],
                source=terrace.torch_source(raw,scene_path,api))


def sea_floor(level, dynamic, ids, api):
    import castle_floor
    import community_hall as hall
    import flooded_wasteland as sea
    import island_boat
    top = level-6.65
    tiles = []
    for i in range(-1,2):
        for j in range(-2,2):
            label = f'DuskIsland/Bed/{i}/{j}'
            x,z = i*62.,(j+.5)*62.
            floor = castle_floor.slab(dynamic,label,(x-31.1,x+31.1),(z-31.1,z+31.1),top,*ids,api,thickness=1.)
            camera = hall.place_barrier(dynamic,hall.CAMERA_BARRIER,label+'/Camera',
                                          ([x-31.1,top-1,z-31.1],[x+31.1,top+.08,z+31.1]),*ids,api)
            tiles.append(dict(floor=floor,camera=camera))
    outline = [[x*.79,z] for x,z in island_boat.island_outline({'swim_radius_m':106.})]
    return dict(tiles=tiles,boundary=sea.sea_boundary(dynamic,outline,*ids,api,label='DuskIsland'))


def arena_sites(index):
    """Leave a sheltered approach at the arrival cove and the neck of each arena."""
    cx,cz = dusk.CENTERS[index]
    # The first three bindings carry the trio and the last two the pair.
    # Interleave their bearings without changing defeat flags or the draw.
    # On closed rings, start two bearings around so both possible flyers
    # stay inside the rising camera's view, even at Bari drop height.
    for slot in (0, 2, 4, 1, 3) if not index else (2, 4, 1, 3, 0):
        angle = math.radians((76+52*slot) if not index else (37*index+72*slot))
        radius = (9.6,9.5,9.65,9.85,9.7)[slot]
        if index == 2 and slot == 3:
            radius -= .9  # A full-size Dodongo needs clearance from the leaning palm.
        yield cx+radius*math.sin(angle),cz+radius*math.cos(angle)


BEDROCK = 'DuskIsland_Bedrock'
# Radii and heights below the crown. The middle ring overlaps the next
# island above the waterline. The outer lip ends under the wading shelf.
RINGS = ((14.5, -.035), (18.65, -.26), (21.5, -1.32), (21.5, -2.35))


def bedrock(maps, tables, resource, raw, api):
    """One seamless convex ground body per island, independent of the visible shore."""
    import palm_island as palm
    from lake_details import make_runtime_actor
    from snow_relief import solids

    count = 24
    arc = math.tau / count
    vertices = [(r*math.sin(i*arc), y, r*math.cos(i*arc)) for r,y in RINGS for i in range(count)]
    volume = sum((y-v)*(r*r+r*t+t*t) for (r,y),(t,v) in zip(RINGS, RINGS[1:]))
    bounds, shape = solids([(vertices, volume*count*math.sin(arc)/6.)], api)
    shape['Polytope'][0]['MaterialPresets'] = ['Material_Grass']
    # Drops use HitOnlyGroundAndObject. Supply real ground in addition
    # to the GroundObject core, even when the island mesh is culled.
    output, _, _ = make_runtime_actor(BEDROCK, palm.HILL_SOURCE, None, tables, resource, raw, api,
                                      dict(calc=225.,display=240.,load=270.),
                                      slab_bounds=bounds, instance_headroom=128*1024)
    path, = output
    pack = api.zstool.Sarc(output[path])
    files = {k:pack.read(k) for k in pack.names()}
    keys = api.paths(BEDROCK)
    actor = api.byml.loads(files[keys['actor']])
    files.pop(actor['Components'].pop('ModelInfoRef')[1:])
    body = api.byml.loads(files[keys['body']])
    body.update(LayerEntity='GroundHighRes')
    body.pop('EnableLayerHitMask', None)
    for role, value in (('actor', actor), ('body', body), ('shape', shape)):
        k = keys[role]
        files[k] = api.byml.dumps(value)
        resource.need(k, len(files[k])+8192)
    maps[path] = api.zsmod.sarc_pack(files, like=output[path])
    resource.need(path, len(maps[path])+65536)
    info, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId']==BEDROCK)
    for k in ('FmdbName', 'ModelProjectName', 'ModelAabbMin', 'ModelAabbMax'):
        info.pop(k, None)
    game, = (r for r in tables[api.fmt.GAMEACTORINFO] if r['__RowId']==BEDROCK)
    game['MainRigidBodyLayer'] = body['LayerEntity']


def islands(config, level, scene, dynamic, ids, raw, scene_path, api):
    import castle_floor
    import palm_island as palm

    def anchor(layer, key):
        data = api.byml.loads(raw(scene_path('HyruleField_Adult',layer)))
        return next(a for a in data['Actors'] if a['Hash']==key)

    donor = anchor('Dynamic',palm.HILL_HASH)
    surface = anchor('Static',palm.HILL_PLAYER)['Translate'][1]-donor['Translate'][1]
    # The same grassy plateau and solid core as the player's island. Stagger
    # their heights slightly where the beaches overlap to avoid depth flicker.
    half = config['foundation_width_m']/2
    forms = []
    for i,((x,z),offset) in enumerate(zip(dusk.CENTERS,(.06,-.05,.08,-.04,0.),strict=True)):
        top = level+stone.BASE+offset
        yaw = donor['Rotate'][1]-math.pi/2 + i*1.35
        key = f'Island{i+1}/'
        scale = config['hill_scale']
        crown = actor(scene,ids,api,palm.HILL,key+'Crown',(x,top-surface*scale[1],z),yaw=yaw,size=scale)
        slab = castle_floor.slab(dynamic,dusk.AREA+'/'+key+'Foundation',(x-half,x+half),(z-half,z+half),
                                 top,*ids,api,thickness=2.)
        support = actor(dynamic,ids,api,BEDROCK,key+'Bedrock',(x,top,z))
        form = dict(crown=crown,foundation=slab,top=top,bedrock=support)
        if i<len(dusk.LAND):
            # The knoll and its collision share a single presence switch.
            form['hill'] = actor(scene,ids,api,stone.KNOLL,key+'Hill',(x,top,z),yaw=yaw+1.2,live=True)
        form['shelf'] = actor(scene,ids,api,stone.SHELF,key+'Shelf',(x,level,z),yaw=yaw)
        forms.append(form)
    return forms


def supply_sites(index):
    """In the gaps between the guard positions, clear of either hill."""
    x,z = dusk.CENTERS[index]
    for degrees in ((102,258) if not index else (37*index+36,37*index+180)):
        angle = math.radians(degrees)
        yield x+9.22*math.sin(angle),z+9.22*math.cos(angle)


def deck_pots(scene, ids, forms, raw, api):
    from light_temple_encounters import SUPPLY_POT, POT_COLLISION

    pot,path,key = SUPPLY_POT
    # The Shadow Temple fairy pot drops Obj_Fairy. The green
    # Obj_FairySpirit effect cannot be collected in a bottle.
    source = 'Banc/ShadowTemple/ShadowTemple_Dynamic.bcett.byml.zs'
    fairy, = (a for a in api.byml.loads(raw(source))['Actors'] if a['Hash']==3756369741882798824)
    if fairy['Gyaml']!=pot or fairy['Dynamic']['Drop__DropActor']!='Obj_Fairy':
        raise ValueError('Missing fairy pot in Shadow Temple')
    pots = []
    def place_pot(label, position, *, magic=True):
        drop = 'Obj_MagicJar_Large' if magic else 'Obj_Fairy'
        item = actor(scene,ids,api,pot,'Pots/'+label,position,params={'Drop__DropActor':drop},live=True)
        pots.append(dict(item,drop=drop,source_scene=path if magic else source,
                         source_hash=key if magic else fairy['Hash'],collision_shape=POT_COLLISION))

    tx,tz = dusk.TOWER
    for side in (-1,1):
        place_pot('Magic' if side<0 else 'Fairy', (tx+side*3.6,forms[-1]['top']+stone.DECK+.02,tz+.55),
                  magic=side<0)
    return pots


def grove_crates(scene, ids, forms, raw, api):
    """Two roll-breakable supplies per grove."""
    source = 'Banc/GerudoFortress/GerudoFortress_Adult_Dynamic.bcett.byml.zs'
    donor, = (a for a in api.byml.loads(raw(source))['Actors'] if a['Hash']==2817669269036620933)
    if donor['Gyaml'] != 'Obj_BrokenBox_A_01':
        raise ValueError('Missing Mirage Sea crate donor')
    # Use the same native size controls as the cave crate, at unit size
    # to fit the gaps between palms.
    params = {f'GameModelController_GeneralInstanceParam{i}': 1.0 for i in range(3)}
    drops = ('Obj_ArrowBundle_Medium', 'Obj_MagicJar_Large')
    crates = []
    for i in range(len(dusk.LAND)):
        y = forms[i]['top'] + .03
        for (x,z),drop in zip(supply_sites(i), drops, strict=True):
            item = actor(scene, ids, api, donor['Gyaml'], f'Supplies/{i}/{drop}', (x,y,z),
                         params=dict(params, Drop__DropActor=drop))
            crates.append(dict(item, drop=drop, source_scene=source, source_hash=int(donor['Hash']),
                               collision_shape='Obj_BrokenBox_A_04__Physical'))
    return crates


# Preserve the tested outward-facing grove independently of changes to the
# random planting in the four arenas. Bearings are measured from local +Z.
LIGHTHOUSE_RING = (
    42.148571204281, 98.006427857353, -53.283024179592, 56.771961054612,
    -116.20434153253, 149.448468527384, -68.744970901284, 71.914127399974,
    -129.046306204103, -172.70110682994, -31.063882467522, -81.22159433018,
    167.635578434267, 136.311876899703,
)


def tower_palms(trunks, models, raw, scene_path, api):
    """Aim each overhanging crown away from the masonry, including its lean."""
    from itertools import product
    tx,tz = dusk.TOWER
    donor, = (a for a in api.byml.loads(raw(scene_path('DesertColossus_Adult','Dynamic')))['Actors']
              if a['Hash']==grove.PALMS[1][0])
    # Compute the innermost reach of BOTH parts in the direction of
    # the wall. The first oasis palm grows mostly along its local -Z.
    corners = []
    for role in ('Trunk1','Crown1'):
        model = models['PalmIsland_'+role]
        for vertex in product(*[(model['ModelAabbMin'][k],model['ModelAabbMax'][k]) for k in 'XYZ']):
            corners.append(api.local_offset([0.]*3,donor['Rotate'],vertex))
    def reach(deg):
        a = math.radians(deg)
        return max(u*math.sin(a)-v*math.cos(a) for u,_,v in corners)
    turn = min(range(360),key=reach)
    for variant,x,z,scale,yaw in trunks:
        radius = math.hypot(x-tx,z-tz)
        if radius>27.:
            yield variant,x,z,scale,yaw
            continue
        angle = math.atan2(x-tx,z-tz)
        # A tangent outside the outermost stones also clears the upper
        # windows. Leave the doorway and its lamp pair on their own lane.
        radius = max(radius,14.4)
        scale = min(scale,(radius-11.65)/reach(turn))
        yield 1,tx+radius*math.sin(angle),tz+radius*math.cos(angle),scale,turn+math.degrees(angle)
    # Double both halves of the palm. Offset the root against the lean
    # to centre the larger canopy in the shaft, clear of the spiral.
    crown = models['PalmIsland_Crown1']
    mid = [(crown['ModelAabbMin'][k]+crown['ModelAabbMax'][k])*.30 for k in 'XYZ']
    _, rotation = api.transformed(donor, donor['Translate'], [0.]*3, math.pi)
    dx,_,dz = api.local_offset([0.]*3, rotation, mid)
    yield 1,tx-dx,tz-dz,.60,180.


# Palm numbers follow the fixed planting order (the same index used for
# the trunk and crown IDs). Turn the fronds out of the three rising camera
# arcs. Three overhanging trees also need a shorter trunk and crown. Keep
# the roots, the tower ring and all subsequent vegetation draws fixed.
# Values are a world yaw offset in degrees and uniform scale multiplier.
REVEAL_PALMS = {
    17: (110, .55), 19: (-145, .80), 23: (125, 1.), 26: (-175, 1.),
    31: (-105, .90), 32: (-150, 1.), 34: (85, 1.), 41: (135, 1.),
    39: (75, 1.), 43: (55, 1.), 47: (165, 1.), 48: (-120, 1.), 51: (130, 1.),
}


def greenery(forms, scene, ids, tables, raw, scene_path, api):
    rng = random.Random(51219)
    models = {r['__RowId']:r for r in tables[api.fmt.ACTORINFO]}
    counts = Counter()
    guards = [pt for i in range(len(dusk.LAND)) for pt in arena_sites(i)]
    trunks,rocks = [],[]
    supplies_xz = [p for i in range(len(dusk.LAND)) for p in supply_sites(i)]
    roots = [(x,z,1.05) for x,z in supplies_xz]
    # Reserve the crossings and the full footprint of the old sea wall
    # before planting. All solid scenery belongs outside the fighting ring.
    for i,(cx,cz) in enumerate(dusk.CENTERS):
        for (x,_,z), *_ in ruins.pillar_sites(i):
            roots.append((cx+x,cz+z,1.12))
        for bearing, radius in ruins.WALLS[i]:
            at = ruins.frame(bearing,radius)
            for rail in (-2.45,0.,2.15):
                x,_,z = at(rail,0.,.42)
                roots.append((cx+x,cz+z,1.85))
    cx,cz = dusk.CENTERS[0]
    # Keep the freed pillar footprint clear of trunks and boulders. This
    # also keeps the planting sequence identical on all five islands.
    u,_,v = ruins.frame(122,17.)(0.,-.32,0.)
    roots.append((cx+u,cz+v,1.12))
    roots.extend((cx+dx,cz+13.25,1.35) for dx in (-4.85,4.85))
    boulder = models[village.WEIGHT]
    dims = [boulder['ModelAabbMax'][k]-boulder['ModelAabbMin'][k] for k in 'XYZ']

    def height(x,z):
        nearest = min(range(len(forms)),key=lambda i:math.dist((x,z),dusk.CENTERS[i]))
        radius = math.dist((x,z),dusk.CENTERS[nearest])
        return forms[nearest]['top'] - .045*max(0.,radius-14.4)

    def rooted(name,x,z,scale,sink):
        if name!=village.WEIGHT and any(math.hypot(u-x,v-z)<1.02 for u,v in supplies_xz):
            return
        angle = rng.uniform(-math.pi,math.pi)
        pos = api.static_props.fit(models[name],(x,z),height(x,z)-sink,[0.,angle,0.],scale,api)
        counts[name] += 1
        return actor(scene,ids,api,name,f'{name}/{counts[name]}',pos,yaw=angle,size=scale)

    for i,(cx,cz) in enumerate(dusk.CENTERS):
        # Keep a generous lane through each saddle, from the arrival beach
        # and up to the lighthouse door. The other edges shelter palm groves.
        edges = [p for p in (dusk.CENTERS[max(i-1,0)],*dusk.CENTERS[i+1:i+2]) if p!=(cx,cz)]
        if i==0 or i==len(forms)-1:
            edges.append((cx,cz+26.))
        def lane(x,z,width):
            for u,v in edges:
                dx,dz = u-cx,v-cz
                if (x-cx)*dx+(z-cz)*dz>0 and abs((x-cx)*dz-(z-cz)*dx)<width*math.hypot(dx,dz):
                    return True
            return False

        def point(r):
            theta = rng.uniform(0.,math.tau)
            return cx+r*math.sin(theta),cz+r*math.cos(theta)

        tower = i==len(forms)-1
        # Stagger the tall silhouettes along the last four metres of land.
        # Leave space for the larger fighters even on a flat visit.
        first = len(trunks)
        if tower:
            for degrees in LIGHTHOUSE_RING:
                angle = math.radians(degrees)
                x,z = cx+14.4*math.sin(angle),cz+14.4*math.cos(angle)
                trunks.append((1,x,z,1.,degrees))
                roots.append((x,z,1.24))
        for radius,goal in (((1.05, 4),) if tower else ((1.24, 15), (1.05, 4))):
            added = 0
            for _ in range(300):
                x,z = point(rng.uniform(15.15,18.55))
                if (lane(x,z,3.8+radius) or any(math.dist((x,z),p)<5.2 for p in guards)
                    or any(math.hypot(x-u,z-v)<radius+r for u,v,r in roots)):
                    continue
                roots.append((x,z,radius))
                if radius>1.1:
                    # Face the longer fronds away from the arena.
                    facing = math.degrees(math.atan2(x-cx,z-cz))
                    trunks.append((rng.choice((1,2)),x,z,rng.uniform(.7,1.14),
                                   facing+180.+rng.uniform(-32.,32.)))
                else:
                    size = rng.uniform(1.05,1.84)
                    scale = [size/dims[0],size*rng.uniform(.6,1.28)/dims[1],size*.85/dims[2]]
                    sink = .33*size
                    if i == 2 and x < cx:
                        # Keep the seaward bearing of the old quay, but move
                        # its stone onto the bank and preserve its natural shape.
                        bearing = math.radians(ruins.WALLS[i][1][0])
                        x,z = cx+17.25*math.sin(bearing),cz+17.25*math.cos(bearing)
                        scale, sink = [1.]*3, .12
                    rocks.append(rooted(village.WEIGHT,x,z,scale,sink))
                added += 1
                if added==goal:
                    break

        def patch(x,z,count,*,tall):
            for _ in range(count):
                u,v = x+rng.gauss(0,.84),z+rng.gauss(0,.84)
                distance = math.hypot(u-cx,v-cz)
                if distance>18.75 or (tower and distance<12.6):
                    continue
                if distance > min(math.dist((u,v),p) for p in dusk.CENTERS)+.01:
                    continue
                if not i and (math.hypot(u-cx-2.55,v-cz-7.6)<1.25 or math.hypot(u-cx,v-cz-8.)<1.2):
                    continue
                if tall:
                    if distance<14.25 or lane(u,v,3.5):
                        continue
                    kind = rng.choices((village.FERN,village.LEAVES,grove.FLOWER,routes.GRASS),
                                       (7,2,1,2))[0]
                    scale = rng.uniform(1.22,1.93)
                else:
                    # No rigid bodies in the meadow. Keep readable sightlines
                    # through the saddles and under either optional knoll.
                    if lane(u,v,1.75):
                        continue
                    kind = rng.choices((routes.GRASS,routes.TUFT,grove.FLOWER),(5,6,2))[0]
                    scale = rng.uniform(1.22,1.95)
                rooted(kind,u,v,[scale]*3,.07)

        for _,x,z,_,_ in trunks[first:]:
            patch(x,z,6,tall=True)
        for _ in range(12):
            patch(*point(rng.uniform(14.55,18.35)),8,tall=True)
        for _ in range(8 if tower else 18):
            patch(*point(rng.uniform(13. if tower else 2.,15.4)),7,tall=False)
        if tower:
            # Meadow strips between the familiar row of trunks and the sea.
            for j in range(17):
                theta = (j+.5)*math.tau/17.
                radius = rng.uniform(16.1,17.9)
                patch(cx+radius*math.sin(theta),cz+radius*math.cos(theta),6,tall=False)
    trunks = list(tower_palms(trunks,models,raw,scene_path,api))
    for index,(turn,factor) in REVEAL_PALMS.items():
        variant,x,z,scale,yaw = trunks[index]
        trunks[index] = variant,x,z,scale*factor,yaw+turn
    palms = grove.colossus_palms(trunks,height,dusk.AREA+'/Palm/',scene,ids,raw,scene_path,api)
    return dict(palms=palms,rocks=rocks,counts=counts,islands=forms)


def centrepieces(put, forms, flame):
    """Match the two possible floors to the same centred object."""
    sockets = {}
    for i, key in enumerate(dusk.LAND):
        x,z = dusk.CENTERS[i]
        # The knoll summit is slightly off centre. The mesh at x=z=0
        # lies at +2.05 m. Sink the foot a few cm into the slope.
        for suffix, rise in (('Flat',0.), ('High',2.07)):
            pos = x,forms[i]['top']+rise-.045,z
            name = key+'Torch'+suffix
            sockets[name] = put(coast.TORCH,name,pos,size=(1.34,)*3,params=flame,live=True)
            if key == dusk.LAND[-1]:
                name = 'Beamos'+suffix
                sockets[name] = put('Enemy_Beamos',name,pos,live=True,
                                    params={trails.BATTLE:'EnemyCommon','Drop__DropTable':'None'})
    return sockets


GATE_LEAVES = ('DuskIsland_GateLeft', 'DuskIsland_GateRight')


def lighthouse_gate(put, base, maps, tables, resource, raw, api):
    """Fit the desert seal's paired doors across the original 3.8 m opening."""
    from castle_throne import GATE_DONORS
    from lake_details import make_runtime_actor

    x,z = dusk.TOWER
    scale = .318
    leaves = {}
    for key, name, (source, scene, donor), side in zip(
            ('Seal', 'SealRight'), GATE_LEAVES, GATE_DONORS, (-1, 1), strict=True):
        model, = (a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == source)
        half = (model['ModelAabbMax']['X'] - model['ModelAabbMin']['X']) / 2
        # A smooth face runs from below the sill into the lintel. Extend
        # past the jambs and overlap at the join so there is no grab edge.
        slab = dict(min=[-half-.25, -.45, -.8], max=[half+.25, 15.3, .8])
        output, _, _ = make_runtime_actor(name, source, None, tables, resource, raw, api,
                                           dict(calc=460., display=520., load=550.),
                                           slab_bounds=slab, instance_headroom=192*1024)
        path, = output
        pack = api.zstool.Sarc(output[path])
        files = {k: pack.read(k) for k in pack.names()}
        shape = api.paths(name)['shape']
        data = api.byml.loads(files[shape])
        data['Box'][0]['MaterialPresets'] = ['Material_Metal']
        files[shape] = api.byml.dumps(data)
        maps[path] = api.zsmod.sarc_pack(files, like=output[path])
        pos = (x + side*half*scale, base-.1, z+10.24)
        leaf = put(name, key, pos, size=(scale,)*3, live=True)
        leaves[key] = dict(leaf, source_actor=source, source_scene=scene, source_hash=donor, shape=slab)
    stone.art.camera_collision(GATE_LEAVES, maps, resource, api)
    return leaves


def furnish(lake, shared, scene_path, api):
    """Reuse the installed physical furnishings once the castle has been built."""
    from farore_well import identity

    site = lake['report']['dusk_island']
    assets = dict(lake['report']['inside_hyrule_castle']['corridors']['furniture']['assets'],
                  SimpleBed=lake['report']['community_hall']['bedroom']['beds'][0])
    catalog = {row['__RowId']: row for row in api.byml.loads(shared[api.fmt.ACTORINFO])}
    path = scene_path(dusk.AREA, 'Static')
    scene = api.byml.loads(lake['maps'][path])
    ids = identity((scene, api.byml.loads(lake['maps'][scene_path(dusk.AREA, 'Dynamic')])))
    tx,tz = dusk.TOWER
    base = site['garden']['islands'][-1]['top']
    site['furnishings'] = {}

    def put(label, role, x, z, degrees, size, floor=stone.DECK, *, pitch=0.):
        asset = assets[role]
        name = asset['actor']
        rotation, scale = [math.radians(pitch),math.radians(degrees),0.], [size]*3
        pos = api.static_props.fit(catalog[name], (tx+x,tz+z), base+floor+.01, rotation, scale, api)
        record = actor(scene,ids,api,name,'Keeper/'+label,pos,pitch=rotation[0],yaw=rotation[1],size=scale)
        bounds = api.market_groups.bounds(catalog[name],rotation,scale,pos,api)
        site['furnishings'][label] = dict(record,role=role,bounds=bounds,collision_shape=asset['collision_shape'])

    # Keep both groups on the full width of the deck behind the braziers,
    # leaving the centreline clear for the reveal and the last turn of the stair.
    put('Cask', 'ProvisionBarrel', -6.22, -4.32, 13., .90)
    put('WindowChair', 'CouncilChair', -7.60, -3.96, 112., .93)
    put('InnerChair', 'CouncilChair', -5.85, -5.75, -26., .93)
    put('EmptyCrate', 'Crate', 6.83, -4.84, 19., .86)
    # The west wall has headroom beneath the rising stair. The shelf opens
    # into the room and the chair has tipped backwards away from the table.
    put('SheikahTable', 'ImpaPlanningTable', -8.23, -.50, -5., 1., floor=0.)
    put('Shelf', 'ApothecaryShelf', -8.43, 1.96, 13., .67, floor=0.)
    put('Bed', 'SimpleBed', -6.60, -3.60, 61., 1., floor=0.)
    put('FallenChair', 'CouncilChair', -6.50, -.48, -102., .93, floor=0., pitch=-90.)
    lake['maps'][path] = api.byml.dumps(scene)


def chest_pose(key, y):
    # Centre both mutually exclusive rewards on the square keystone.
    # The reveal looks south. Fan the two small locks toward its lens.
    tx,tz = dusk.TOWER
    side = {'Arrows':-1,'Bombs':1}.get(key,0)
    return ((tx+side*2.15, y+stone.DECK+.025, tz-.40*abs(side)),
            -side*math.radians(158) if side else math.pi)


def combat(static, ids, level, forms, shutter, sockets, maps, resource, api):
    """Each arena has five positions. Only selected enemies are created."""
    import character_talk as talk
    guards,landings,reveals = {},{},{}

    def show(key, pos):
        name = dusk.REVEALS[key]
        request = actor(static, ids, api, 'EventRequestActor', name, pos,
                        params={'RequestEventName':talk.event_name(name)}, live=True)
        reveals[key] = request
        return 'Reveal',request

    # Start five metres along the jetty. The sensor spans the whole
    # first grove so swimmers can trigger the fight from either shore.
    x,z = dusk.CENTERS[0]
    beach = actor(static,ids,api,'Area','Beach',(x,level-2.,z-1.),
                  size=(19.,9.,18.),live=True)
    for j,party in enumerate(dusk.LAND):
        cx,cz = dusk.CENTERS[j]
        sites = list(arena_sites(j))
        bindings = []
        for name,slot,_,_,kind in dusk.lineup(party):
            x,z = sites[slot]
            params = {trails.BATTLE:'EnemyCommon'}
            lift = .075
            anchor = None
            if kind in ('Guay_Fixed', 'Keese_Fire'):
                lift = 2.45
                params.update(FlyingUser_WandarMaxRange=4., FlyingUser_IsMoveConsiderGround=True)
            elif kind=='Bubble_Blue':
                lift = 1.12
                params.update(BubbleBase_IsEschewAbyss=True,Bubble_WanderRange=3.)
            elif kind=='ReDead':
                params['Enemy_Redead_IsInitialStateCrouching'] = False
            elif kind=='Bari':
                # Jabu-Jabu room 14 uses one CeilHeight reference 2.5 m
                # below each Bari. Its entrance and shock AI both read it.
                lift = 3.55
                params.update(AttackRange=.7, isRightRotate=bool(slot%2))
                anchor = actor(static,ids,api,'DestinationAnchor',f'{party}/{name}/CeilHeight',
                               (x,forms[j]['top']+lift-2.5,z),live=True)
                static['Actors'][-1]['Name'] = 'CeilHeight'
            pos = x,forms[j]['top']+lift,z
            fighter = field_guards.prepare(kind, params, grove=True)
            # Keep native scale, including the Baba's bone-driven lunge.
            guard = actor(static,ids,api,fighter,f'{party}/{name}',pos,yaw=math.atan2(cx-x,cz-z),
                          params=params)
            if anchor:
                row = static['Actors'][-1]
                row['Links'] = [dict(Gyaml='Reference', Name='Reference', Src=row['Hash'],
                                     Dst=api.byml.U64(anchor['hash']))]
            bindings.append((name,guard))
        guards[party] = dict(bindings)
        controls = [show(party,(cx,forms[j]['top'],cz))]
        if not j:
            controls.append(('Beach',beach))
        add_presence(static,dusk.module(party),[*controls,*bindings],ids[0],maps,resource,api)
    hills = [(key+'Hill', forms[i]['hill']) for i,key in enumerate(dusk.LAND)]
    add_presence(static, dusk.module(dusk.GATE), [*shutter.items(), *hills, *sockets.items()],
                 ids[0], maps, resource, api, binary=dusk.paired_gate())

    tx,tz = dusk.TOWER
    y = level+stone.BASE
    for j,key in enumerate(dusk.FLIGHTS):
        # Across the ramp, four wedges into each stage. An axis-aligned
        # box covering the entire well would reach through the tower at
        # the corners and wake the first flight from the beach.
        entry = 24*j+4
        x,h,z = stone.polar(entry,7.23,stone.elevation(entry)+1.4)
        zone = actor(static,ids,api,'Area',key+'/Landing',(tx+x,y+h,tz+z),
                     yaw=math.tau*entry/stone.STEPS,size=(3.65,4.35,2.7),live=True)
        landings[key] = zone
        bindings = []
        for name,slot,_,kind in stone.flight(j):
            # The first enemy hovers over the level part. The other four enter
            # from either end of the landing, well below the next turn.
            step = 24*j+(5,2,8,11,13)[slot]
            x,h,z = stone.polar(step,7.35,stone.elevation(step)+(1.12 if kind=='Bubble_Blue' else 2.4))
            params = {trails.BATTLE:'EnemyCommon'}
            if kind=='Bubble_Blue':
                params.update(BubbleBase_IsEschewAbyss=True,Bubble_WanderRange=2.)
            else:
                params['FlyingUser_WandarMaxRange'] = 2.
                if kind=='Guay_Fixed':
                    params['FlyingUser_IsMoveConsiderGround'] = True
            fighter = actor(static,ids,api,'Enemy_'+kind,f'{key}/{name}',(tx+x,y+h,tz+z),
                            yaw=math.atan2(-x,-z),params=params)
            bindings.append((name,fighter))
        guards[key] = dict(bindings)
        add_presence(static,dusk.module(key),[('Landing',zone),show(key,zone['position']),*bindings],ids[0],maps,resource,api)
    x,h,z = stone.polar(stone.REAR_BLOCK+.5,11.59,stone.BELTS[1]+stone.BELT_THICKNESS)
    ledge = actor(static,ids,api,'Obj_Rupee_Red','RearLedge',(tx+x,y+h+.08,tz+z),live=True)
    chests,keep = {},[]
    for key,drop in {'Cipher':dusk.ITEM,**dusk.REWARDS}.items():
        pos,yaw = chest_pose(key, y)
        kind = 'Obj_TBox_A_01' if key in ('Arrows','Bombs') else trails.relics.BOX
        chests[key] = actor(static,ids,api,kind,key,pos,yaw=yaw,
                            params={'Drop__DropActor':drop},live=True)
        if chests[key]['hash'] != dusk.chest_id(key):
            raise ValueError(f'Dusk {key} chest ID changed')
        if key!='Repeat':
            keep.append(actor(static,ids,api,trails.relics.KEEP,'Clear'+key,pos,yaw=yaw))
    offer = actor(static, ids, api, 'EventRequestActor', 'RewardReturn', chests['Cipher']['position'],
                  params={'RequestEventName':talk.event_name(dusk.BACK)}, live=True)
    controls = [('Return',offer), show(dusk.PRIZE,chests['Cipher']['position'])]
    add_presence(static,dusk.module(dusk.PRIZE),[*chests.items(),*controls],ids[0],maps,resource,api)
    return dict(guards=guards,landings=landings,gate=shutter,chests=chests,keepaway=keep,offer=offer,
                beach=beach,reveals=reveals,centres=sockets,ledge=ledge)


def add(config, shore, moving, ground, source, marker, template, water, starts, registry, reference,
        maps, tables, resource, raw, scene_path, banc_path, api, *, board, shed_walk):
    import flooded_wasteland as sea
    import sea_shelter
    import stone_passage
    from farore_well import identity, place_start

    level = water['Translate'][1]
    work = field_scenes.work(dusk.AREA)
    if dusk.AREA in starts or any(r['__RowId']==dusk.AREA for r in registry):
        raise ValueError('Duplicate Dusk Island registration')
    import palm_island
    registry.append(dict(reference, __RowId=dusk.AREA, BancMain=work))
    static = dict(Actors=[dict(marker)], PhiveHeader={'PlacementGroups':[]}, FilePath=work)
    dynamic = dict(Actors=[],FilePath=work)
    ids = identity((static,dynamic))
    settings = sea.field_settings(raw,banc_path,api,reference)
    for k in ('StaticCompoundMode','TerrainSceneName','TerrainSceneCategoryForBake','BakeUSD','HeightMapParam'):
        del settings[k]
    settings.update(Banc={'Main':work},WorldMgrName=api.fmt.work(sea.WORLD), IsEnableRide=False)
    ocean = actor(dynamic,ids,api,sea.WATER,'Ocean',(0.,level,config['ocean_origin_z']),
                  size=(config['ocean_scale'],)*3,live=True,params=water['Dynamic'])
    dynamic['Actors'][-1]['Name'] = dusk.AREA
    floor = sea_floor(level,dynamic,ids,api)
    quiet = sea.forbid_enemies(static,source,[-88.,88.,-108.,108.],*ids,api,area=dusk.AREA)
    static["Actors"][-1]["Dynamic"]["NonEnemySearch"] = False
    source_area,layer,key,_ = trails.DONORS[trails.TORCH]
    torch_path = scene_path(source_area,layer)
    donor, = (r for r in api.byml.loads(raw(torch_path))['Actors'] if r['Hash']==key)
    if donor['Gyaml']!=trails.TORCH:
        raise ValueError('Missing Goron torch')
    flame = donor['Dynamic']
    route = channel(shore,moving,ground,level,starts,template,maps,resource,api,raw,scene_path)
    if abs(level-dusk.WATER_Y) > .001:
        raise ValueError('Recompile Dusk presentation cameras for the new water level')
    bedrock(maps,tables,resource,raw,api)
    forms = islands(config,level,static,dynamic,ids,raw,scene_path,api)
    cx,cz = dusk.CENTERS[0]
    route['reef'] = dock.beacon_reef(tables,maps,resource,raw,api,scene_path)
    route['pier'] = dock.jetty(static,ids,forms[0]['top'],level,shed_walk,tables,maps,resource,raw,api,scene_path)
    route['leave'] = crossing(static,ids,api,dusk.BACK,(cx,level-1.,cz+26.2),(2.2,6.,1.4),maps,resource)
    tx,tz = dusk.TOWER
    base = level+stone.BASE
    models, placements = {},{}
    def install(label,mesh,boxes,atlas,painter,*,center=(tx,stone.BASE,tz),**options):
        name = 'DuskIsland_'+label
        models[name] = stone.art.install(name,mesh,boxes,maps,tables,resource,raw,api,far=True,
                                         atlas=atlas,painter=painter,**options)
        if 'normal_map' in options:
            path = models[name]['model']
            ruins.hike_finish.outdoor_relief(maps, resource, path)
            models[name]['normal_map'] = options['normal_map']
        x,y,z = center
        placements[label] = actor(static,ids,api,name,label,(x,level+y,z))
    stone.install_finish(maps, resource, raw)
    stone.tower(install,api)
    stone.landforms(models,maps,tables,resource,raw,api)
    placements['Door'] = actor(static,ids,api,stone_passage.ARCH,'Door',(tx,base-.12,tz+10.98),
                               size=(1.25,1.31,1.2))
    coast.install(maps,tables,resource,raw,api)
    put = partial(actor,static,ids,api)
    gate = lighthouse_gate(put, base, maps, tables, resource, raw, api)
    shore_audio = coast.coast(put,dusk.CENTERS,level)
    sockets = centrepieces(put,forms,flame)
    torches,lights = [],[]
    def torch(x,y,z,scale):
        label = 'Lamp'+str(len(torches))
        torches.append(put(coast.TORCH,label,(x,y-.04,z),params=flame,live=True,size=(scale,)*3))
        lights.append(dict(name=dusk.AREA+'/'+label,position=[x,y+1.55*scale,z]))
    for side in (-1,1):
        torch(cx+side*dock.TORCH_X,forms[0]['top']+.61,cz+13.25,1.5)
        torch(tx+side*3.65,base,tz+12.,1.16)
        torch(tx+side*4.4,base+stone.DECK,tz-1.95,1.35)
    for step in (6,14,22,30,38,46,54,62,70):
        x,y,z = stone.polar(step,9.12,stone.elevation(step))
        torch(tx+x,base+y,tz+z,.92)
    # The low sun leaves the clearing in the palms' shadow. Use the same
    # warm fill as the jetty, high enough to light even airborne guards.
    # One per position covers every possible draw in that grove.
    for i, key in enumerate(dusk.LAND):
        for slot, (x,z) in enumerate(arena_sites(i)):
            lights.append(dict(name=f'{dusk.AREA}/{key}/Canopy{slot}',
                               position=[x,forms[i]['top']+4.4,z+1.35]))
    lights.append(dict(name=dusk.AREA+'/Lantern/Reward',
                       position=[tx,base+stone.DECK+4.2,tz-1.6]))
    light_scene = trails.lights(dusk.AREA,[dict(setting=sea_shelter.FILL,lights=lights)],settings,
                                maps,resource,raw,api)
    garden = greenery(forms,static,ids,tables,raw,scene_path,api)
    for kind in ('Wolfos', 'Stalfos', *field_guards.SHORT_RANGE):
        field_guards.install(kind, maps, tables, resource, raw, api)
    fight = combat(static,ids,level,forms,gate,sockets,maps,resource,api)
    starts[dusk.AREA] = {}
    route['horizon'] = dock.horizon(shore,moving,static,ids,level,maps,tables,resource,raw,api,scene_path)
    # The pier slopes. Interpolate the fitted walking edges, including the riser.
    z = cz + 22.
    run, = (span for span in route['pier']['runs'] if span['start'][2] <= z <= span['end'][2])
    start, end = run['start'], run['end']
    landing = [cx, start[1] + (end[1]-start[1]) * (z-start[2]) / (end[2]-start[2]), z]
    fight['pots'] = deck_pots(static, ids, forms, raw, api)
    fight['crates'] = grove_crates(dynamic, ids, forms, raw, api)
    route['sign'] = board(dusk.SIGN,(cx+1.47,forms[0]['top']+.34,cz+19.55),landing,scene=dynamic,ids=ids)
    arrival = place_start(starts[dusk.AREA],dusk.START,dusk.AREA+'/Start',static,dynamic,landing,
                          [0.,math.pi,0.],api,template=template)
    starts[dusk.AREA][''] = dict(starts[dusk.AREA][dusk.START])
    ruins.install_finish(maps, resource, raw)
    parts = ruins.pillars(scene_path, raw, maps, tables, resource, api)
    garden['ruins'] = ruins.build(install,forms,level,api,parts,partial(actor,static,ids,api))
    camera = stone.art.camera_collision(models,maps,resource,api)
    location = sea.register_location(settings,static,maps,resource,api,dusk.AREA,title=dusk.words('en')[0],
                                     volume=([0.,80.,0.],[205.,120.,235.]))
    maps[banc_path(dusk.AREA)] = api.byml.dumps(settings)
    for layer,scene in (('Static',static),('Dynamic',dynamic)):
        maps[scene_path(dusk.AREA,layer)] = api.byml.dumps(scene)
    return dict(area=dusk.AREA,sound_scene=palm_island.SOUND_SCENE,coast=shore_audio,location=location,
                arrival=arrival,landing=landing,route=route,water=ocean,
                floor=floor,models=models,camera=camera,placements=placements,torches=torches,lights=light_scene,
                enemy_exclusion=quiet,encounters=fight,garden=garden)
