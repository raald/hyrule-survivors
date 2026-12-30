"""Small offshore silhouettes, a short-range reef, and the Dusk landing."""
import math
import random

import dusk_island as dusk
import dusk_masonry as stone
import island_boat
import lake_cliff_bridge as bridge
import sea_crossings as routes
from lake_details import make_runtime_actor, place, shed_transform
from pedestal_quest import presence

REEF = 'DuskIsland_BeaconReef'
SKIFF = 'DuskIsland_MooredSkiff'
SOCKET = 'DuskIsland_BrazierTile'
ISLE = 'DuskIsland_DistantCay'
REEF_RADII = dict(calc=44., display=54., load=64.)
TORCH_X = 3.2


def beacon_reef(tables, maps, resource, raw, api, scene_path):
    # The nine hookshot landings have to remain visible along their route.
    # Only the two submerged rocks use this near-field version. Their
    # torches are independent actors in the dynamic scene.
    area, layer, key, donor, shape = routes.DONORS[routes.ISLET]
    assets, info = api.static_props.make(REEF, donor, shape, tables, resource, raw, api,
                                         radii=REEF_RADII, instance_headroom=131072)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == REEF)
    row['ApplyScaleType'] = 'Ignore'
    maps.update(assets)
    return dict(info, source_scene=scene_path(area, layer), source_hash=key, radii_m=REEF_RADII)


def jetty(scene, ids, top, level, walk, tables, maps, resource, raw, api, scene_path):
    """Match the fishing pond roof walk, from the surf up to the fire braziers."""
    x,z = dusk.CENTERS[0]
    models = {r['__RowId']:r for r in tables[api.fmt.ACTORINFO]}
    def put(name, key, pos, rot, scale):
        placed = place(scene,name,dusk.AREA+'/Pier/'+key,list(pos),list(rot),list(scale),*ids,api)
        return dict(placed,actor=name)

    # Rise clear of the grassy lip, then taper down to the waiting skiff.
    points = [(12.6,top-.025), (17.2,top+.35), (22.2,top+.31), (27.2,level+.34)]
    runs, posts = [], []
    width = 4.25
    for i,((a,lo),(b,hi)) in enumerate(zip(points,points[1:])):
        start, end = [x,lo,z+a], [x,hi,z+b+.065]
        pos,rot,scale,fit = shed_transform(walk['collision_bounds'],walk['roof_profile'],
                                          start,end,0.,end[2]-start[2],width,.61,.012,api)
        section = put(walk['actor'],f'Walk{i}',pos,rot,scale)
        runs.append(dict(section,start=[x,fit['roof_start_y'],z+a],end=end))
    for j,(u,h) in enumerate(points[1:]):
        length = (h-.15-(level-7.)) / -models[bridge.PILE]['ModelAabbMin']['Y']
        for sign in (-1,1):
            posts.append(put(bridge.PILE,f'Post{j}/{sign}',(x+sign*1.78,h-.15,z+u-.33),
                             (0.,0.,0.),(2.4,length,2.4)))

    # Forest Temple pedestal tiles. Put the finished face out on all
    # four sides. The fifth tile caps the joint and supports the torch.
    bases = []
    thickness = models[bridge.TILE]['ModelAabbMax']['Y']
    # A single small slab needs none of the bridge's large actor reserve.
    tile = 'Land_ForestTemple_TBoxPedestal_A_01'
    slab = dict(min=[-1.5,0.,-1.5],max=[1.5,thickness,1.5])
    assets,_,_ = make_runtime_actor(SOCKET,tile,None,tables,resource,raw,api,
                                    dict(calc=54.,display=100.,load=125.),
                                    slab_bounds=slab,instance_headroom=131072)
    maps.update(assets)
    for side in (-1,1):
        cx,cz = x+side*TORCH_X,z+13.25
        base = [put(SOCKET,f'Cap{side}',(cx,top+.61-thickness,cz),(0.,0.,0.),(.59,1.,.59))]
        for k in range(4):
            yaw = k*math.pi/2
            r = .84-thickness*.48
            base.append(put(SOCKET,f'Face{side}/{k}',
                            (cx+r*math.sin(yaw),top+.015,cz+r*math.cos(yaw)),
                            (math.pi/2,yaw,0.),(.55,.48,.32)))
        bases.append(base)

    # A moored hull has no steering graph, rental prompt or skiff state.
    # It only appears for a crossing which started at the helm.
    path = scene_path('HyruleField_Adult','Dynamic')
    donor = island_boat.SKIFF
    if not any(a['Gyaml']==donor and a['Hash']==island_boat.SKIFF_HASH
               for a in api.byml.loads(raw(path))['Actors']):
        raise ValueError('Missing farm skiff')
    assets,_,_ = make_runtime_actor(SKIFF,donor,None,tables,resource,raw,api,
                                    dict(calc=55.,display=92.,load=110.),
                                    slab_bounds=island_boat.SKIFF_DECK,instance_headroom=131072)
    maps.update(assets)
    hull = put(SKIFF,'Moored',(x,level-island_boat.DRAFT,z+30.05),(0.,math.pi,0.),island_boat.SKIFF_SCALE)
    scene['Actors'][-1]['Presence'] = presence(dusk.MOORED)
    hull.update(source_scene=path,source_hash=island_boat.SKIFF_HASH,source_actor=donor,
                collision_shape=island_boat.SKIFF_DECK)
    socket = dict(actor=SOCKET,source_scene=bridge.FOREST,source_hash=bridge.TILE_HASH,
                  source_actor=tile,collision_shape=slab)
    return dict(runs=runs,posts=posts,bases=bases,socket=socket,boat=hull)


def cay():
    """Sand lip, windward bluff, low thickets and two bent palms in one mesh."""
    mesh = stone.art.Mesh()
    rng = random.Random(782)
    def face(a,b,c,d,band):
        v,w = ((376,495),(24,262),(299,351),(369,409))[band]
        mesh.quad(a,b,c,d,None,uv=((12,v),(214,v),(214,w),(12,w)))

    def mound(x,z,rx,rz,rings,n):
        angles = [k*math.tau/n for k in range(n)]
        shore = [rng.uniform(.84,1.14) for a in angles]
        last = None
        for radius,y,band in rings:
            rim = [(x+rx*radius*s*math.sin(a),y+.095*radius*math.cos(3*a),z+rz*radius*s*math.cos(a))
                   for s,a in zip(shore,angles)]
            if last:
                for k in range(n):
                    face(last[k-1],last[k],rim[k],rim[k-1],band)
            last = rim
        for k in range(0,n,2):
            face((x,y+.065,z),rim[k],rim[k+1],rim[(k+2)%n],band)

    mound(0.,0.,6.,4.7,[(1.18,-1.,0),(1.,.29,0),(.79,.6,0),(.52,1.15,1),(.26,1.34,1)],16)
    for x,z,w,h in [(-2.,.4,1.65,2.21),(1.,-.66,1.84,2.48),(2.6,.24,1.14,1.82),(-.46,1.6,1.03,1.74)]:
        mound(x,z,w,w*.8,[(1.,.59,1),(.93,h*.72,1),(.52,h,2)],6)
    for x,z,h,lean in [(-1.,-.1,5.25,-.82),(1.6,.48,4.35,.67)]:
        tx = x+lean
        foot = [(x+.23*math.sin(k*math.pi/3),1.,z+.23*math.cos(k*math.pi/3)) for k in range(6)]
        crown = [(tx+.12*math.sin(k*math.pi/3),h,z+.12*math.cos(k*math.pi/3)) for k in range(6)]
        for k in range(6):
            face(foot[k-1],foot[k],crown[k],crown[k-1],3)
        for k in range(7):
            a = k*math.tau/7 + x
            def leaf(r,y,w):
                return tx+r*math.sin(a)+w*math.cos(a), h+y, z+r*math.cos(a)-w*math.sin(a)
            rise = rng.uniform(.26,.86)
            tip = leaf(rng.uniform(1.48,2.26),rise-.93,0.)
            for side in (-.39,.39):
                points = leaf(0.,-.13,0.), leaf(.83,rise,0.),tip,leaf(.93,rise-.26,side)
                face(*points,2)
                face(*points[::-1],2)
    return mesh


def horizon(shore, moving, island, ids, level, maps, tables, resource, raw, api, scene_path):
    from farore_well import identity
    import palm_island as home

    model = stone.art.install(ISLE,cay(),[],maps,tables,resource,raw,api,far=True,
                              atlas=stone.TURF,painter=stone.canopy_floor)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId']==ISLE)
    row.update(ApplyScaleType='Ignore',CalcRadius=940.,DisplayRadius=980.,LoadRadius=1020.)
    path = f'Pack/Actor/{ISLE}.pack.zs'
    pack = {path:maps[path]}
    routes.keep_visible(ISLE,pack,resource,raw,api,1.)
    maps.update(pack)
    def add(scene, used, key, x,z, scale, angle):
        return place(scene,ISLE,dusk.AREA+'/View/'+key,[x,level,z],[0.,angle,0.],[scale]*3,*used,api)

    west = identity((shore,moving))
    # Continue the sightline from the sea Zoras through the beacon midpoint.
    sea = add(shore,west,'Dusk',-746.,-164.55,.60,.14)
    # Looking along the last two arches (+Z), +X is screen left.
    # The old cay at Z=339 was behind the mountain backdrop. Keep
    # these knolls in the inlet, with the headland rooted in the bank.
    lake = {}
    for key,x,z,scale,yaw in (
            ('Near',-106.1,277.,(.58,.68,.53),.52),
            ('Far',-109.7,292.,(.34,.45,.32),-1.07),
            ('Headland',-55.,296.,(3.9,1.9,2.44),-.33)):
        lake[key] = place(shore,stone.KNOLL,dusk.AREA+'/View/Lake/'+key,
                          [x,level-.08,z],[0.,yaw,0.],list(scale),*west,api)
    # From either pier, face out to sea (+Z). Left is +X.
    other = add(island,ids,'Home',278.,504.,.76,-.44)
    static,dynamic = [scene_path(home.AREA,k) for k in ('Static','Dynamic')]
    beach = api.byml.loads(maps[static])
    distant = add(beach,identity((beach,api.byml.loads(maps[dynamic]))),'Watch',-261.,440.,.73,.57)
    maps[static] = api.byml.dumps(beach)
    return dict(model=model,sea=sea,lake=lake,from_dusk=other,from_home=distant)
