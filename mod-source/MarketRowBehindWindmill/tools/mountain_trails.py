"""Exploration, crossings and encounters on the two faces of the mountain."""
import math
from pathlib import Path

import snow_terrain as mt
import field_guards
import dusk_ruins
import mountain_ice as ice
import mountain_relics as relics
import mountain_glow as glow
import mountain_book as book
from island_hut import LAMP

# Scene, layer, placement and primary shape. Only the chest payload
# crosses over from the donor. In particular there are no temple room
# gates, event-only spawns, thaw switches or inherited territory names.
CRATER = 'DeathMountainCrater_Adult'
DOMAIN = 'ZoraDomain_Adult'
FORT = 'GerudoFortress_Adult'
WATER = ice.WATER
AURORA = 'EftLoc_IceCavern_Aurora'
SKY = 'EftLoc_SnowMountain_DistantAurora'
ICE = ice.FLOE
HOT = 'BurntMountain_Melt'
FLAME = 'Obj_FireWall_A_01'
SLOPE_FLAME = 'BurntMountain_SlopeFlame'
INFERNO = 'Obj_FireWall_A_03'
LAVA = 'Land_FireTemple_06_Lava_A_01'
SHORE = 'Land_Kokiri_WaterSideProp_A_04'
FERNS = 'Land_Kokiri_Plant_G_01'
CHEST = 'Obj_TBox_A_01'
KEEP = 'DropKeepAwayArea_TBox_A_01'
GUARD_LOGIC = 'Logic/LightAges_WolfosHollows.logic.module.ainb'
BATTLE = 'BattlePresentation_OverriteBattlePresentation'
# Player volumes around the remote chests. The lane through the valley
# and the summit landing lie outside both volumes.
HOLLOWS = {'Glen': (-59,90,16,19), 'Crown': (-33,-102,18,16)}
TORCH = 'Obj_CandleStick_A_01'
EFFIGY = 'Mountain_PassStatue'
STATUE = 'Obj_Goron_Statue_A_01'
DONORS = {
    TORCH: ('GoronCity_Adult','Dynamic',15948909266875784980,TORCH+'__Physical'),
    STATUE: ('GoronCity_Adult','Static',13522164356793321429,'DgnObj_BoxStone_A_Body_0'),
    **relics.DONORS,
    LAMP: (FORT,'Dynamic',12808501875041141229,LAMP+'__Physical'),
    glow.MARKER: ('Graveyard_Adult','Static',15342827664555099022,glow.MARKER+'__Physical'),
    'VolumeFogArea': ('KokiriForest_Adult','Static',4257193655579314606,None),
    FLAME: ('GerudoTrainingGround','Static',4146386290712660933,FLAME+'__Atk'),
    INFERNO: ('FireTemple','Static',105984061677815231,INFERNO+'__Atk'),
    LAVA: ('FireTemple','Dynamic',16023811641807314541,None),
    SHORE: (DOMAIN,'Dynamic',2946810090749634228,SHORE+'__Physical'),
    FERNS: ('ForestTemple','Dynamic',4012152163825394053,'Land_Kokiri_FernOsmund_A_01__Physical'),
    'EftLoc_IceCavern_StartPoint_Smoke_00': ('IceCavern','Dynamic',10893293620459137577,None),
    'EftLoc_IceCavern_Aurora': ('IceCavern','Dynamic',11691757365092605924,None),
    'EftLoc_ZoraFountain_DryIce': ('ZoraFountain_Adult','Dynamic',6194617765127042491,None),
    CHEST: (FORT,'Static',16619432200060282313,CHEST+'__Body_0'),
    KEEP: (FORT,'Static',9895515670435549135,KEEP),
    'Enemy_Tektite_Blue': ('ZoraFountain_Adult','Dynamic',11561101734474091547,'Enemy_Tektite_Red_Body'),
    'Enemy_Keese_Ice': ('IceCavern','Dynamic',9497964135832024334,'Keese_cct_Standing'),
    'Enemy_Freezard_Fixed': ('IceCavern','Static',4350068369424404996,'Enemy_Freezard_cct_Standing'),
    'Enemy_Wolfos_White': ('GerudoTrainingGround','Static',16971004441720339738,'Enemy_Wolfos_Body_0'),
    'Enemy_Tektite_Red': ('HyruleField_Adult','Dynamic',16167994198961272345,'Enemy_Tektite_Red_Body'),
    'Enemy_Poe': ('Graveyard_Adult','Dynamic',10855179075575350661,'Enemy_Poe_Standing'),
    'Enemy_Keese_Fire': ('FireTemple','Static',4532648543287515622,'Keese_cct_Standing'),
    'Enemy_TorchSlug': ('FireTemple','Static',5930553965653627978,'Enemy_TorchSlug_Standing'),
}

# x,z, facing in radians, clearance above ground. The two directions
# have different ambushes. Leave both sets of starts, the eyes, the
# inhabited bowl and the lower part of the main trail peaceful.
ASCENT = (
    ('Spring','Tektite_Blue',51,83,-1.45,.08),
    ('Ford','Tektite_Blue',1,63,1.4,.08),
    ('Switchback','Keese_Ice',-35,48,1.2,3.4),
    ('Gully','Tektite_Blue',-58,17,-.65,.08),
    ('Tunnel','Keese_Ice',14,-8,-1.4,3.35),
    ('Mouth','Keese_Ice',36,9,-.9,3.45),
    ('Bend','Freezard_Fixed',56,-41,.48,.06),
    ('BendWest','Freezard_Fixed',50,-38,1.42,.06),
    ('Glen','Wolfos_White',-57,91,-.43,.04),
    ('Traverse','Keese_Ice',-39,-29,1.8,3.4),
    ('HighPass','Keese_Ice',-39,-76,-1.3,3.55),
    ('Spur','Freezard_Fixed',-17,-84,-1.15,.06),
    ('SpurSouth','Freezard_Fixed',-16,-77,-1.87,.06),
    ('Scree','Tektite_Blue',4,-76,-.85,.08),
    ('Crown','Wolfos_White',-29,-104,1.57,.04),
)
DESCENT = (
    ('Crown','Keese_Fire',49,-105,-1.35,3.),
    ('Spur','TorchSlug',5,-72,2.25,.06),
    ('Traverse','Keese_Fire',-52,-70,2.3,3.4),
    ('Balcony','TorchSlug',-35,-48,-1.45,.06),
    ('Bend','Keese_Fire',38,-39,-.9,3.2),
    ('Ruins','Poe',145,-17,-1.8,.32),
    ('Tunnel','Keese_Fire',-27,-10,1.6,3.1),
    ('HighPass','Keese_Fire',-26,-83,.68,3.55),
    ('Crags','TorchSlug',12,-35,-1.3,.06),
    ('Cinders','Keese_Fire',28,13,1.35,3.65),
    ('Orchard','Poe',-54,36,2.1,.38),
    ('Thicket','Poe',12,87,-.84,.32),
    ('Spring','Tektite_Red',54,72,-.78,.08),
)
# Face out onto the approach with room for Link to stand and open the lid.
WINTER_CACHES = {
    'Glen': (-62,89,1.57,'Red'), 'Gallery': (-9,-2.,-3.,'Red'), 'Crown': (-33.,-101.,math.pi,'Purple'),
}
ASH_CACHES = {
    'Lookout': (160,-21,-1.17,'Purple'), 'Balcony': (-44,-45,-2.36,'Red'), 'Spring': (51,77,0.,'Red'),
}


def compile_hollows(romfs, destination):
    import kings_second_helping_dreams as sensors
    from fortress_visit import bind_bool
    from light_temple_encounters import STALFOS_LOGIC

    # As in the castle ambushes, entering enables creation. Keep Delete
    # and RespawnTrigger off so backing out cannot erase a living fighter.
    logic = sensors.map_logic(romfs, GUARD_LOGIC, STALFOS_LOGIC)
    for key in HOLLOWS:
        entered = sensors.threshold(logic, key+'Area')
        wolf = logic.node('ActorLogicSimpleEnemy', key+'Guard')
        bind_bool(wolf, 'Logic_Create', entered)
    logic.write(destination / Path(GUARD_LOGIC).name)


def fire_sites():
    """The same attack centres drive placement and the carrier's brake."""
    for i,(x,z,_) in enumerate(mt.trail_flags()):
        if i%5 not in (1,3):
            yield 'Fissure', FLAME, x,mt.surface(x,z)-.06,z
    for i,(x,z) in enumerate(((29,-109),(22,-99),(16,-88),(14,-77),(-18,-79),(-35,-72))):
        yield 'Ridge', INFERNO if i in (0,2,4,5) else FLAME, x,mt.surface(x,z)-.06,z
    for key,upper,(x,y,z),w,d in pools():
        if upper:
            yield key, FLAME, x,y-.14,z


def distant_landmark(source, name, maps, tables, resource, raw, api):
    """Give only the peak's copy the longer actor lifetime."""
    import encounters as packs

    def distant(source, components, param, private):
        components['GameLifeConditionRef'] = '?ActorSystem/GameLifeCondition/Landmark300m.game__actor__LifeCondition.bgyml'

    path, data = packs.clone_pack(source, resource, tables, raw, api, distant, name=name)
    maps[path] = data
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == name)
    return row


def extend_slope_fires(static, fires, maps, tables, resource, raw, api):
    """Keep the descent alight while the player is still at either entrance."""
    row = distant_landmark(FLAME, SLOPE_FLAME, maps, tables, resource, raw, api)
    row.update(CalcRadius=240., DisplayRadius=260., LoadRadius=300.)
    actors = {a['Hash']: a for a in static['Actors']}
    for fire in fires:
        x, _, z = fire['position']
        if fire['actor'] == FLAME and -52 <= z <= -27 and x >= -55:
            actors[fire['hash']]['Gyaml'] = fire['actor'] = SLOPE_FLAME


def pools():
    """Size the planes to end inside the banks, even on an asymmetric grid."""
    xs,zs = mt.relief.WEST, mt.relief.ROWS
    for name,(a,b,z,y) in mt.relief.POOLS.items():
        i,j,k = xs.index(a), xs.index(b), zs.index(z)
        west = a+.84*(xs[i-1]-a)
        east = b+.84*(xs[j+1]-b)
        north = z+.84*(zs[k-1]-z)
        south = z+.84*(zs[k+1]-z)
        upper = z < 0
        level = y+.61
        yield name, upper, ((west+east)/2,level,(north+south)/2), east-west, south-north


def lights(area, groups, settings, maps, resource, raw, api):
    from lake_details import place_points, point_template
    from mansion_garden import outdoor_light_base
    path = api.LIGHT_SCENE.format(area)
    # The descent already has route embers, an eye light and a fire in the ruins.
    scene = api.byml.loads(maps[path]) if path in maps else outdoor_light_base(maps,api)
    place_points(scene,groups,point_template(raw,api),raw,api)
    maps[path] = api.byml.dumps(scene)
    resource.need(path,len(maps[path])+65536)
    settings['LocationalLightScenePlacement'] = api.fmt.work(path)
    return path


def dress(area, static, dynamic, ids, settings, terrain, maps, tables, resource, raw, scene_path, api, *, winter):
    from lake_details import place
    from sea_shelter import FILL
    import winter_colors

    # Both maps use the same custom water actor.
    water = None if winter else ice.meltwater(maps,tables,resource,raw,api)
    catalog = {r['__RowId']:r for r in tables[api.fmt.ACTORINFO]}
    donors, sources = {}, {}

    def put(name, label, position, yaw=0., size=(1.,1.,1.), *, params=None):
        target = dynamic if name in (WATER, winter_colors.WHITE, SKY) or name in book.STONES else static
        if name in DONORS:
            source,layer,key,shape = DONORS[name]
            path = scene_path(source,layer)
            if path not in donors:
                donors[path] = {r['Hash']:r for r in api.byml.loads(raw(path))['Actors']}
            donor = donors[path][key]
            if donor['Gyaml'] != name:
                raise ValueError(f'Expected {name} at {key} in {path}')
            sources[name] = dict(scene=path,source_hash=key,collision_shape=shape)
            if layer=='Dynamic':
                target = dynamic
            if name==TORCH:
                params = donor['Dynamic']
            if name==CHEST:
                params = dict(donor['Dynamic'],**params)
        record = place(target,name,f'{area}/{label}',list(map(float,position)),[0.,float(yaw),0.],
                       list(map(float,size)),*ids,api)
        if name in (*book.STONES,WATER,FLAME,INFERNO,TORCH) or name.startswith('EftLoc_'):
            target['Actors'][-1].pop('Bakeable')
        if params:
            target['Actors'][-1]['Dynamic'] = params
        return dict(record,actor=name)

    def plant(label, name, x, z, size, angle):
        turn,scale = [0.,angle,0.],[size]*3
        pos = api.static_props.fit(catalog[name], (x,z), mt.surface(x,z)-.06,turn,scale,api)
        return put(name,label,pos,angle,scale)

    ice.plates(terrain['models'],maps,tables,resource,raw,api,winter=winter)
    glaze = ice.runs(mt.SHEETS,terrain['models'],maps,tables,resource,raw,api,put) if winter else {}
    basins, banks, heat, growth = {}, {}, [], []
    for key,upper,center,w,d in pools():
        x,y,z = center
        prefix = 'Pool/'+key
        melt = HOT+key if upper and not winter else None
        bank = ice.shore(key,center,w,d,mt.surface,terrain['models'],maps,tables,resource,raw,api,
                         winter=winter,melt=melt)
        banks[key] = put(bank,prefix+'/Shore',center)
        if not upper:
            parts = [put(WATER,prefix,center,size=(w/10,1.,d/10),params={'WaterFogType':2}),
                     put(ice.BED,prefix+'/Bed',(x,y-.57,z),size=(w*.47,1.,d*.47))]
            if not winter:
                for i,side in enumerate((-1,1)):
                    growth.append(plant(f'{prefix}/Bank{i}',SHORE,x+w*.24*side,z+d*.33*side,.68+i*.2,side*.75))
                    # Cuttable shoots at the water's edge. Keep one side of
                    # the bank short and cluster the taller fronds opposite.
                    growth.append(plant(f'{prefix}/Fern{i}',FERNS,x+w*.13*side,z+d*.38*side,.53+i*.16,side*.42))
                growth.append(plant(prefix+'/Shoot',FERNS,x+w*.07,z+d*.41,.38,-1.23))
        elif winter:
            parts = [put(ICE,prefix,center,size=(w*.48,1.,d*.48))]
        else:
            # The temple's animated surface sits half a metre below
            # its pivot. Recess it into the channels in the custom bed.
            parts = [put(LAVA,prefix,(x,y+.5,z),size=(w/14.48,1.,d/14.95)),
                     put(melt,prefix+'/Body',center)]
            heat.append(dict(name=f'{area}/{prefix}',position=[x,y+.66,z]))
        basins[key] = parts
    if not winter:
        for i,(x,z) in enumerate(((126,-35),(130,-33),(138,-4),(141,-2),(154,-28),(93,-20))):
            growth.append(plant(f'Regrowth/{i}',FERNS,x,z,.52+.13*(i%3),i*1.14))

    fires = []
    if not winter:
        # Both stock walls start alight, with a fire-element attack sensor.
        # Avoid the room switches and door links of the temple puzzle.
        counts = {}
        for group,name,x,y,z in fire_sites():
            i = counts.get(group,0)
            counts[group] = i+1
            label = group+str(i) if group in ('Fissure','Ridge') else group
            fires.append(put(name,'Fire/'+label,(x,y,z)))
        extend_slope_fires(static, fires, maps, tables, resource, raw, api)
    mist = []
    if winter:
        for i,(name,x,z,rise,scale) in enumerate((
                ('EftLoc_ZoraFountain_DryIce',46,81,.32,.28),
                ('EftLoc_IceCavern_StartPoint_Smoke_00',-43,-6,.12,.58),
                ('EftLoc_IceCavern_StartPoint_Smoke_00',26,-10,.12,.46),
                (AURORA,-12,-8,5.6,.72))):
            mist.append(put(name,f'Mist/{i}',(x,mt.surface(x,z)+rise,z),size=(scale,)*3))

    if winter:
        # Keep the native cave radius local. Only the entrance curtain
        # needs to stay active when viewed from the far summit.
        sky = distant_landmark(AURORA, SKY, maps, tables, resource, raw, api)
        sky.update(ApplyScaleType='Ignore', CalcRadius=285., DisplayRadius=300., LoadRadius=350.)
        mist.append(put(SKY, 'Aurora/0', (-30., 268., 118.), -.25, (2.55,)*3))
    else:
        mist.append(put(AURORA, 'Aurora/0', (-34., mt.surface(-34, 108)+4.8, 108.), .68, (.68,)*3))

    if winter:
        field_guards.install('Wolfos_White', maps, tables, resource, raw, api)
    ruins = dusk_ruins.pass_markers(winter, put, mt.surface, maps, tables, resource, raw, api)
    encounters, chests = {}, {}
    for key,enemy,x,z,yaw,height in ASCENT if winter else DESCENT:
        # The white variant normally requests BGM_MiddleBoss. The
        # training ground uses this short override to select field combat.
        params = {BATTLE:'EnemyCommon'}
        if enemy.startswith('Keese'):
            params['FlyingUser_WandarMaxRange'] = 3.
        kind = field_guards.prepare(enemy, params)
        if winter and kind == 'Enemy_Tektite_Blue':
            kind = winter_colors.WHITE
        if kind != 'Enemy_'+enemy:
            # Keep the original survey entry for the private pack.
            source, layer, donor, shape = DONORS['Enemy_'+enemy]
            path = scene_path(source, layer)
            if not any(r['Hash']==donor and r['Gyaml']=='Enemy_'+enemy for r in api.byml.loads(raw(path))['Actors']):
                raise ValueError(f'Unexpected enemy at {donor}')
            sources[kind] = dict(scene=path,source_hash=donor,collision_shape=shape,source_actor='Enemy_'+enemy)
        encounters[key] = put(kind,'Encounter/'+key,(x,mt.surface(x,z)+height,z),yaw,params=params)
    hollows = {}
    if winter:
        import pond_zora
        bindings = []
        for key,(x,z,w,d) in HOLLOWS.items():
            zone = put('Area','Ambush/'+key,(x,mt.surface(x,z)-.65,z),size=(w,9.,d))
            static['Actors'][-1].pop('Bakeable')
            bindings.extend([(key+'Area',zone),(key+'Guard',encounters[key])])
            hollows[key] = zone
        pond_zora.add_presence(static,GUARD_LOGIC,bindings,ids[0],maps,resource,api)
    from snow_mountain import GALLERY_THAWED, SUPPLIES
    caches = WINTER_CACHES if winter else ASH_CACHES
    rewards = {key: ('TBox_Rupee_'+color, None) for key, (*_, color) in caches.items()}
    if winter:
        rewards['Gallery'] = rewards['Gallery'][0], GALLERY_THAWED
    for key, (reward, thawed) in (rewards | SUPPLIES[area]).items():
        x,z,yaw = caches[key][:3] if key in caches else relics.HIDING_PLACES[key]
        pos = (x,mt.surface(x,z)+.035,z)
        box = put(CHEST,'Cache/'+key,pos,yaw,params=dict(Drop__DropActor=reward))
        entry = chests[key] = dict(box,reward=reward)
        if thawed:
            relics.freeze_small(key, entry, thawed, static, ids, put, maps, resource, api)
        entry['keepaway'] = put(KEEP,'KeepAway/'+key,pos,yaw)
    magic = relics.magic_bush(area, static, ids, maps, resource, raw, scene_path, api)

    # Give only the three inscribed stones a Check. The final inscription
    # takes the place of the old half-buried slab in the haunted hollow.
    import lake_cucco_companion
    source,layer,key,shape = DONORS[glow.MARKER]
    inscriptions = {}
    for name in ((book.FOOT,book.PEAK) if winter else (book.ASH,)):
        binary, donor, _ = lake_cucco_companion.check_prop(
            name,glow.MARKER,scene_path(source,layer),key,3.,tables,resource,raw,api)
        maps[f'Pack/Actor/{name}.pack.zs'] = binary
        sources[name] = dict(scene=donor['source_scene'],source_hash=key,collision_shape=shape,
                             source_actor=glow.MARKER)
        if winter:
            x,z,yaw = (-34.,112.,1.45) if name==book.FOOT else (22.,-110.,.12)
            pos = api.static_props.fit(catalog[glow.MARKER],(x,z),mt.surface(x,z)-.14,[0.,yaw,0.],[.74]*3,api)
            inscriptions[name] = put(name,'Memorial/'+name,pos,yaw,(.74,)*3)
    points = {}
    glow.hearths(area,points,api)
    # Reuse the City pair's spacing, live flame and material parameters.
    # Freeze the pushable statue as scenery, without the city puzzle links.
    source,layer,key,shape = DONORS[STATUE]
    path = scene_path(source,layer)
    if not any(r['Hash']==key and r['Gyaml']==STATUE for r in api.byml.loads(raw(path))['Actors']):
        raise ValueError(f'Missing pass statue in {path}')
    if f'Pack/Actor/{EFFIGY}.pack.zs' not in maps:
        assets, info = api.static_props.make(EFFIGY, STATUE, shape, tables, resource, raw, api,
                                             instance_headroom=131072)
        maps.update(assets)
        terrain['models'][EFFIGY] = dict(info,source_scene=path,source_hash=key)
    sources[EFFIGY] = dict(scene=path,source_hash=key,source_actor=STATUE,collision_shape=shape)
    statue = put(EFFIGY,'Village/Statue',(72.,mt.surface(72.,-32.3)-.08,-32.3),-math.pi/2,(.44,)*3)
    torches = []
    for side,z in enumerate((-30.6,-23.4)):
        x,y = 72.,mt.surface(72.,z)
        torch = put(TORCH,f'Village/Torch{side}',(x,y-.035,z))
        torches.append(torch)
        glow.light(points,'Gold',f'{area}/VillageTorch{side}',[x,y+1.6,z])
    entrance = dict(torches=torches,statue=statue)
    stones = glow.crystals(area,winter,put,terrain,maps,tables,resource,raw,api,points)
    flame = hollow = None
    if winter:
        # A stock baked pedestal has no compound in this map. Retain
        # the physical rim, without the dungeon-only camera airwall.
        packs,info = api.static_props.make(relics.HEARTH,relics.BRAZIER,relics.BRAZIER+'__Physical',
                                           tables,resource,raw,api,instance_headroom=131072)
        maps.update(packs)
        terrain['models'][relics.HEARTH] = dict(info,source_scene=scene_path('IceCavern','Dynamic'),
                                                source_hash=DONORS[relics.BRAZIER][2])
        flame = relics.summit(static,ids,put,raw,scene_path,api)
        x,y,z = flame['position']
        glow.light(points,'Blue',area+'/Brazier',[x,y+.56,z])
    else:
        chest = chests['Chronicles'] = relics.cache(static,ids,put,maps,resource,api)
        x,y,z = chest['position']
        glow.light(points,'Lilac',area+'/FrozenCache',[x-.64,y+1.6,z-1.42])
        hollow = glow.hollow(area,terrain,static,dynamic,put,catalog,points,ids,api)
        inscriptions[book.ASH] = hollow['markers'][-1]
    groups = glow.profiles(points,maps,resource,api)
    profiles = [group['setting'] for group in groups]
    if hollow:
        x,y,z = hollow['lantern']['position']
        groups.append(dict(setting=FILL,lights=[dict(name=area+'/GardenLantern',position=[x,y+1.,z])]))
    if heat:
        groups.append(dict(setting=terrain['glow'],lights=heat))
    path = lights(area,groups,settings,maps,resource,raw,api)
    return dict(ruins=ruins,pools=basins,banks=banks,fires=fires,glaze=glaze,mist=mist,enemies=encounters,hollows=hollows,
                chests=chests,magic_bush=magic,regrowth=growth,crystals=stones,lights=path,profiles=profiles,sources=sources,
                blue_fire=flame,haunted=hollow,water=water,inscriptions=inscriptions,entrance=entrance)
