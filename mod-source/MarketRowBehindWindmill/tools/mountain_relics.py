"""Mountain supplies, refillable summit flame and blue-fire chests."""
import math
import mountain_book as book
from pathlib import Path

import snow_terrain as mt

BLUE = 'Obj_BlueFire_A_01'
HEARTH = 'SnowMountain_BlueFireBasin'
BRAZIER = 'Obj_BlueFirePedestal_A_01'
ICE = 'Obj_RedIce_A_01'
BOX = 'Obj_TBox_A_02'
KEEP = 'DropKeepAwayArea_TBox_A_02'
LOGIC = 'Logic/LightAges_FrozenCache.logic.module.ainb'
GRASS_LOGIC = 'Logic/LightAges_MountainMagic.logic.module.ainb'
# Face the small supply chests toward their approach.
HIDING_PLACES = {
    'Rime': (39.5, -104.5, -.6),
    'Embers': (-44., 77.5, 1.6),
}
FLAME_GROUP = 'Logic/Module/Gimmick_BlueFire_A_01_Prefab/Gimmick_BlueFire_A_01_Prefab_e59a.logic.module.ain'
DONORS = {
    BLUE: ('IceCavern','Static',321528797119211780,None),
    BRAZIER: ('IceCavern','Dynamic',16666075115305256594,BRAZIER+'__Physical'),
    'DropKeepAwayArea': ('IceCavern','Dynamic',8187247216624630675,'DropKeepAwayArea'),
    ICE: ('IceCavern','Static',3200723622177405753,ICE+'__Physical'),
    BOX: ('IceCavern','Static',11498802739257120175,BOX+'__Body_0'),
    KEEP: ('IceCavern','Dynamic',10983022812050361582,KEEP),
}


def compile_cache(romfs, destination):
    """Use the room 7 chest and ice nodes without writing the dungeon's flags."""
    from fortress_visit import bind_bool
    from light_temple_finale import MapLogic, SUPPLY_REGROWTH_FRAMES
    from snow_mountain import THAWED, SUPPLIES, GALLERY_THAWED, treasure_ids, TREASURE

    compile_ice(romfs, destination, LOGIC, THAWED, chronicles=True)
    compile_ice(romfs, destination, ice_logic('Gallery'), GALLERY_THAWED,
                existing_chest=treasure_ids()[TREASURE.index('Gallery')])
    for caches in SUPPLIES.values():
        for key, (_, thawed) in caches.items():
            if thawed:
                compile_ice(romfs, destination, ice_logic(key), thawed)

    # Same absence timer as the garden, with no duel or story gate.
    logic = MapLogic(romfs, GRASS_LOGIC)
    bush = logic.node('ActorLogicSimpleActor', 'MagicBush')
    alive = logic.output(bush, 'Logic_Alive')
    _, absent = logic.gate(alive, alive)
    bind_bool(bush, 'RespawnTrigger', logic.delay(absent, SUPPLY_REGROWTH_FRAMES))
    logic.write(destination / Path(GRASS_LOGIC).name)


def ice_logic(key):
    return f'Logic/LightAges_Frozen{key}.logic.module.ainb'


def compile_ice(romfs, destination, path, thawed, *, chronicles=False, existing_chest=None):
    from ainb import AINB
    from fortress_visit import bind_bool
    from light_temple_finale import MapLogic

    logic = MapLogic(romfs, path)
    for donor in ('IceCavern_Level_Room_07_Prefab_fcb8', 'Gimmick_RedIce_Any_01_7042'):
        graph = AINB.from_binary((romfs / 'Logic' / (donor+'.logic.module.ainb')).read_bytes()).as_dict()
        logic.templates.update({n['Name']:n for n in graph['Nodes'] if n['Name']})
    melted = logic.flag(thawed)
    if existing_chest is not None:
        # A player who opened the tunnel chest before it was frozen
        # must never find an inaccessible block around an empty chest.
        from carpenter_flags import CHEST_OPEN
        melted = logic.gate(melted, logic.flag(f'{CHEST_OPEN}.{existing_chest}'), either=True)[0]
    ice = logic.node('ActorLogicRedIce','Ice')
    bind_bool(ice, 'Logic_Create', logic.gate(melted)[1])
    # The donor forwards Dead as MeltEnd. Wait for the ice to finish
    # breaking before enabling Open, even when the player is right there.
    write = logic.node('TriggerGameDataSetBoolTrue')
    write['Parameters']['Inputs']['String'][0]['Default Value'] = thawed
    bind_bool(write, 'IsDrive', logic.output(ice,'Dead'))
    chest = logic.node('ActorLogicTreasureBox','Chest')
    bind_bool(chest, 'Unlock', melted)
    if chronicles:
        carry = logic.node('TriggerGameDataSetBoolTrue')
        carry['Parameters']['Inputs']['String'][0]['Default Value'] = book.CARRIED
        bind_bool(carry, 'IsDrive', logic.output(chest,'OpenState'))
    logic.write(destination / Path(path).name)


def summit(static, ids, put, raw, scene_path, api):
    """Translate the whole stock refill station, including its seven named anchors."""
    source = api.byml.loads(raw(scene_path('IceCavern','Static')))
    actors = {a['Hash']:a for a in source['Actors']}
    flame = actors[DONORS[BLUE][2]]
    x,z = 17.,-107.
    y = mt.surface(x,z)-.06
    base = put(HEARTH,'Brazier/Stone',(x,y,z),-math.pi/2)
    keep = put('DropKeepAwayArea','Brazier/Keep',(x,y+.6,z),-math.pi*5/12,(1.2,)*3)
    fire = put(BLUE,'Brazier/Flame',(x,y+.5,z),flame['Rotate'][1])
    obj = static['Actors'][-1]
    obj.pop('Bakeable')
    obj['Links'] = []
    anchors = []
    for link in flame['Links']:
        donor = actors[link['Dst']]
        dst = obj
        if donor is not flame:
            if donor['Gyaml'] != 'DestinationAnchor':
                raise ValueError('Unexpected summit blue-fire link')
            pos = [a+b-c for a,b,c in zip(fire['position'],donor['Translate'],flame['Translate'])]
            label = donor['Name']
            entry = put('DestinationAnchor','Brazier/Anchor'+label,pos,donor['Rotate'][1])
            anchors.append(dict(entry,source_hash=int(link['Dst']),name=label))
            dst = static['Actors'][-1]
            dst.pop('Bakeable')
            dst.update(Name=label,Rotate=donor['Rotate'])
        obj['Links'].append(dict(link,Src=obj['Hash'],Dst=dst['Hash']))
    group, = (g for g in source['AiGroups'] if g['Logic']==FLAME_GROUP and
              any(r['Reference']==flame['Hash'] for r in g['References']))
    ref, = group['References']
    static.setdefault('AiGroups',[]).append(dict(group,Hash=api.windmill_elevator.fresh_id(FLAME_GROUP,ids[0]),
                                                 References=[dict(ref,Reference=obj['Hash'])]))
    static['AiGroups'].sort(key=lambda g:g['Hash'])
    return dict(fire,base=base,keepaway=keep,anchors=anchors,logic=FLAME_GROUP)


def cache(static, ids, put, maps, resource, api):
    import pond_zora
    from snow_mountain import THAWED

    # Looking at the garden arch (+Z), east is on the player's left.
    x,z,yaw = -25.95,119.35,-2.62
    y = mt.surface(x,z)+.035
    reward = book.ITEM
    chest = put(BOX,'Cache/Chronicles',(x,y,z),yaw,params={'Drop__DropActor':reward})
    box = static['Actors'][-1]
    box.pop('Bakeable')
    keep = put(KEEP,'KeepAway/Frost',(x,y,z),yaw)
    # Room 7's slightly deeper block encloses the lid and the use point.
    block = put(ICE,'Cache/RedIce',(x,y-.063,z-.19),yaw+.26)
    ice = static['Actors'][-1]
    ice['Links'] = [dict(Gyaml='FrozenInIce',Name='FrozenInIce',Src=ice['Hash'],Dst=box['Hash'])]
    pond_zora.add_presence(static,LOGIC,[('Ice',block),('Chest',chest)],ids[0],maps,resource,api)
    return dict(chest,reward=reward,keepaway=keep,ice=block,logic=LOGIC,thawed=THAWED,carried=book.CARRIED)


def freeze_small(key, chest, thawed, static, ids, put, maps, resource, api):
    """Wrap the small chest in a reduced Ice Cavern block with a private thaw."""
    import pond_zora

    x,y,z = chest['position']
    yaw = chest['rotation'][1]
    box = static['Actors'][-1]
    box.pop('Bakeable')
    # The small lid reaches 66 cm above the ground. Leave ice on all
    # sides and sink the base slightly through the sloping terrain.
    block = put(ICE, 'Cache/'+key+'Ice', (x,y-.13,z), yaw+.26, (.63,)*3)
    ice = static['Actors'][-1]
    ice['Links'] = [dict(Gyaml='FrozenInIce', Name='FrozenInIce', Src=ice['Hash'], Dst=box['Hash'])]
    path = ice_logic(key)
    pond_zora.add_presence(static, path, [('Ice',block),('Chest',chest)], ids[0], maps, resource, api)
    chest.update(ice=block, logic=path, thawed=thawed)


def magic_bush(area, static, ids, maps, resource, raw, scene_path, api):
    from adult_world import copy_placement
    from light_temple_finale import SUPPLY_BUSHES, SUPPLY_DONOR_SCENE
    import pond_zora

    # Both maps have the same flat shelf off the path beside the arch.
    x,z = -26.,116.
    pos = [x,mt.surface(x,z)+.02,z]
    drop, _, donor_id = SUPPLY_BUSHES['MagicBush']
    path = scene_path(SUPPLY_DONOR_SCENE, 'Static')
    source = {a['Hash']:a for a in api.byml.loads(raw(path))['Actors']}
    donor = source[donor_id]
    link, = donor['Links']
    bush = copy_placement(donor, area+'/MagicBush', *ids, api)
    stump = copy_placement(source[link['Dst']], area+'/MagicBushStump', *ids, api)
    bush.update(Translate=pos, Rotate=[0.]*3, Dynamic={'Drop__DropActor':drop},
                Links=[dict(link, Src=bush['Hash'], Dst=stump['Hash'])])
    stump.update(Translate=pos, Rotate=[0.]*3, SRTHash=bush['SRTHash'])
    stump.pop('Dynamic', None)
    static['Actors'].extend((bush, stump))
    record = dict(hash=int(bush['Hash']), actor=bush['Gyaml'], stump=int(stump['Hash']),
                  source_scene=path, source_hash=donor_id, stump_source_hash=int(link['Dst']),
                  position=pos, drop=drop, logic=GRASS_LOGIC)
    pond_zora.add_presence(static, GRASS_LOGIC, [('MagicBush',record)], ids[0], maps, resource, api)
    return record
