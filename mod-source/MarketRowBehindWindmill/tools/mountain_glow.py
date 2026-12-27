"""Mineral colours along the two trails and the haunted garden approach."""
import math
import random

import mountain_book as book
import burnt_models
import snow_terrain as mt

QUARTZ = 'Mountain_Quartz_Veins_and_Crystal_Alb'
# Each 128 x 256 panel has a saturated body and a pale fracture at its tip.
TINTS = {
    'Orange': (243,111,39), 'Gold': (248,200,62), 'Opal': (185,241,212),
    'Cyan': (73,205,247), 'Blue': (61,115,253), 'Rose': (227,139,143),
    'Lilac': (175,122,232), 'Violet': (123,64,214),
}
# In walking order. The three blades behind the village form a single vein.
VEIN = ((141.6,-39.,.78),(141.,-42.,1.32),(142.6,-40.2,.92))
ASCENT = ((20.,69.,.85,'Orange'),(-51.,-7.,.93,'Gold'),*((x,z,s,'Opal') for x,z,s in VEIN),
          (-26.,-88.,.89,'Cyan'),(12.,-101.,1.06,'Blue'))
DESCENT = ((12.,-101.,1.06,'Gold'),*((x,z,s,'Rose') for x,z,s in VEIN),
           (-16.,1.,1.3,'Lilac'),(20.,69.,.85,'Violet'),(-17.,110.,.91,'Violet'))
POINT = 'System/GameGraphics/LocationalLightPointSetting/Mountain_{}.game__gfx__LocationalLightPointSetting.bgyml'


def stone(tone):
    return 'Mountain_Sunstone' if tone=='Gold' else 'Mountain_Quartz'+tone


def paint():
    rng = random.Random(1318)
    noise = mt.art.noise_field(rng)
    colors = list(TINTS.values())
    def pixel(x,y):
        tint = colors[(y//256)*4+x//128]
        u,v = x%128,y%256
        fracture = noise(.056*u,.097*v)
        band = abs(noise(.022*u+.146*fracture,.057*v))
        vein = max(0.,1.-band*20)
        facet = .93+.13*math.cos(u*.17)+.14*fracture+.08*(rng.random()-.5)
        pale = min(.91,.065+.32*vein+max(0.,1.-v/67.)*.81)
        return burnt_models.rgb(*(c*facet*(1-pale)+255*pale for c in tint))
    return [[pixel(x,y) for x in range(512)] for y in range(512)]


def crystals(area, winter, put, terrain, maps, tables, resource, raw, api, groups):
    for i,tone in enumerate(TINTS):
        if tone not in {site[3] for site in (ASCENT if winter else DESCENT)}:
            continue
        name = stone(tone)
        if f'Pack/Actor/{name}.pack.zs' not in maps:
            mesh = burnt_models.sunstone(128*(i%4),256*(i//4))
            terrain['models'][name] = mt.art.install(
                name,mesh,[mt.art.slab((-.31,-.5,-.31),(.31,2.18,.31))],maps,tables,resource,raw,api,
                atlas=QUARTZ,painter=paint)
    stones = []
    for i,(x,z,size,tone) in enumerate(ASCENT if winter else DESCENT):
        y = mt.surface(x,z)
        gem = put(stone(tone),f'Sunstone/{i}',(x,y,z),i*1.73,(size,)*3)
        tag = f'{area}/Quartz{i}'
        light(groups,tone,tag,[x,y+size*1.86,z])
        stones.append(dict(gem,tone=tone,light=tag))
    return stones


def light(groups,tone,tag,pos):
    groups.setdefault(tone,[]).append(dict(name=tag,position=pos))


def profiles(groups,maps,resource,api):
    # Pale edges on the first silhouettes, darker violet under the last
    # branches. Keep these pools wider and softer than the crystal lights.
    colors = {tone:tuple((v/255.)**1.5 for v in rgb) for tone,rgb in TINTS.items()}
    colors.update(Hearth=(1.,.43,.13),Silver=(.50,.50,.70),Dusk=(.47,.31,.74),Shade=(.46,.17,.89))
    result = []
    for tone,points in groups.items():
        path = POINT.format(stone(tone).removeprefix('Mountain_'))
        r,g,b = colors[tone]
        strength,reach,radius = {
            'Silver': (8.,8.5,1.3), 'Dusk': (11.,9.2,1.1), 'Shade': (14.,9.5,.95),
            'Hearth': (1.45,2.25,.25),
            'Rose': (6.,6.5,.65), 'Opal': (6.,6.5,.65),
        }.get(tone,(12.,7.4,.52))
        maps[path] = api.byml.dumps(dict(Name='Mountain '+tone, Color=dict(R=r,G=g,B=b,A=1.),
                                         Intensity=strength, IsEnableExposure=False, IsUseColorTemperature=False,
                                         SourceAttenuationDistance=reach, SourceRadius=radius))
        resource.need(path,len(maps[path])+8192)
        result.append(dict(setting=path,lights=points))
    return result


# Coordinates select specific surviving trees. Offset the light beyond
# the trunk, away from the approaching player. Always follow local grade.
GROVES = {
    'Silver': ((97,-10,1.,.8),(73,-17,.6,1.1),(49,20,-.9,1.),(-51,-12,-1.,-.7)),
    'Dusk': ((-64,36,-1.,1.),(-39,35,.6,-1.2),(-14,51,-.8,-1.),(21,50,.6,-1.),
             (-40,65,-.9,.8),(58,80,1.,-.5)),
    'Shade': ((-44,84,-1.,.9),(27,89,1.,.6),(8,89,-.7,1.),(10,99,.9,.7),(-12,109,-.6,1.)),
}
MARKER = 'Obj_Graveyard_Monument_A_01'


def hearths(area,groups,api):
    import snow_village as village
    for site,(yaw,size) in village.HOMES.items():
        x,z,_ = mt.SITES[site]
        for face in village.FISSURES:
            angle = math.tau*(face+.5)/12
            local = (4.38*math.cos(angle),1.85,-4.38*math.sin(angle))
            p = api.local_offset([x,mt.surface(x,z),z],[0.,yaw,0.],[v*size for v in local])
            light(groups,'Hearth',f'{area}/Hearth/{site}/{face}',p)


def hollow(area,terrain,static,dynamic,put,catalog,groups,ids,api):
    import community_hall as hall
    from island_hut import LAMP
    from nowhere_terrace import MIST

    snags = terrain['placements']['BurntMountain_Snag']
    roots = []
    for tone,grove in GROVES.items():
        for u,v,dx,dz in grove:
            def distance(tree):
                return math.dist(tree['position'][::2], (u,v))
            tree = min(snags,key=distance)
            if distance(tree)>1.:
                raise ValueError(f'Missing charred tree near {u},{v}')
            x,_,z = tree['position']
            tag = f'{area}/Afterglow{len(roots)}'
            pos = [x+dx,mt.surface(x+dx,z+dz)+.74,z+dz]
            light(groups,tone,tag,pos)
            roots.append(dict(tree=tree['hash'],light=tag,tone=tone))

    # A toppled memorial, then pairs of half-buried stones, with rags
    # of vapour between them. The original slab has no grave-pulling AI.
    stones, vapour = [], []
    for i,(x,z,scale,yaw,roll) in enumerate(((-42.,66.,.48,1.2,.38),(6.,94.,.55,-1.9,-.21),
            (-20.,110.,.67,2.8,.16),(-36.,111.,.5,.4,-.23),(-33.,112.,.72,1.45,.12))):
        rot = [.08,yaw,roll]
        pos = api.static_props.fit(catalog[MARKER],(x,z),mt.surface(x,z)-(.19 if i==4 else .29),rot,[scale]*3,api)
        item = put(book.ASH if i==4 else MARKER,'Memorial/'+str(i),pos,yaw,(scale,)*3)
        item['rotation'] = (dynamic if i==4 else static)['Actors'][-1]['Rotate'] = rot
        if i != 4:
            # Only the inscribed Check actor carries its own physical mesh.
            # Follow the tilt of each slab, including the buried portion.
            bounds = [[v*scale for v in end] for end in ((-1.51,0.,-.38),(1.51,1.72,.42))]
            item['collision'] = hall.place_barrier(dynamic,hall.PLAYER_BARRIER,
                f'{area}/Memorial/{i}/Stone',bounds,*ids,api,frame=(pos,rot))
        stones.append(item)
        if i>=2:
            light(groups,'Shade',f'{area}/Memorial{i}',[x+.6,mt.surface(x,z)+.48,z+.6])
    for i,(x,z,s) in enumerate(((-39.,66.,.31),(7.,92.,.4),(-12.,108.,.55),(-35.,113.,.61))):
        vapour.append(put('EftLoc_IceCavern_StartPoint_Smoke_00',f'Veil/{i}',
                          (x,mt.surface(x,z)+.02,z),size=(s,)*3))
    # Reuse the Desert Province battle profile itself, with no battle gate.
    # Its height offset sinks the dense layer to ~55 cm above the foot.
    fog = put('VolumeFogArea','GardenMist',(-30.,63.65,114.),size=(71.,5.1,34.),params={'FogParams':MIST})
    static['Actors'][-1].pop('Bakeable')
    lamp = put(LAMP,'GardenLantern',(-32.8,mt.surface(-32.8,120.),120.),math.pi,(2.4,)*3)
    return dict(roots=roots,markers=stones,vapour=vapour,fog=fog,lantern=lamp)
