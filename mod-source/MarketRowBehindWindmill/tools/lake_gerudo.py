"""Place the Lake Lab's Gerudo visitor and the settlement's entrance guard."""
import argparse
from functools import partial
import json
import math
from pathlib import Path

import carpenter_flags as flags
import character_dialogue as dialogue
import character_talk as talk
import fortress_visit
import pedestal_quest

CAMP = 'LakeHyliaHousing_GerudoCampGuest'
GUARD = 'LakeHyliaHousing_GerudoEntranceGuard'
PARTNER = 'LakeHyliaHousing_GerudoHallGuard'
ACTORS = (CAMP, GUARD, PARTNER)
STOCK = 'Npc_Gerudo_002_Adult'
STOCK_SCENE = 'GerudoFortress_Adult'
STOCK_HASH = 2061516251459750561
WARRIOR = 'Enemy_MiddleBoss_GerudoThief'
WARRIOR_HASH = 3350876166368957251
STOCK_AS = 'AS/Npc_Gerudo_GEN_020.root.asb'
SPEAR = 'Npc_Equipment_005'
EQUIPMENT = 'Component/EquipmentUserParam/Npc_Gerudo_Soldier_Spear.game__component__EquipmentUserParam.bgyml'
SITTING = ('Rest', 'Npc_Gerudo_GEN_cct_Sitting')
STANDING = ('Wait', 'Npc_Gerudo_GEN_cct_Standing')
POSES = {CAMP: SITTING, GUARD: STANDING, PARTNER: SITTING}
EVENT_DONORS = {talk.event_name(actor): fortress_visit.TALK_DONOR for actor in ACTORS}
SETTINGS = Path(__file__).resolve().parents[2] / 'LakeHyliaHousing/housing.json'
LANDING_RAY = 'QueryPhysicsRayCastDistanceToGroundFromPosition'
GROUND_DELAYS = (8, 16, 24)
CREATE_SPEAR = 'OneShotEquipmentUserRequestCreateStaticEquipment'


def pages(settings):
    camp = settings[CAMP]
    named, color = camp['highlight']
    emphasis = dialogue.colored_text(named, color)
    return {
        CAMP: [line.encode().replace(named.encode(), emphasis) for line in camp['speech_pages']],
        GUARD: settings[GUARD]['speech_pages'],
        PARTNER: settings[PARTNER]['speech_pages'],
    }


def guard_interaction(common):
    from light_temple_echo import Graph

    data = talk.interaction_graph(GUARD, GUARD, command=STANDING[0])
    graph = Graph(data, common)
    position = graph.native('AISchedule.action.ReflectFlyMove.module', 'QueryActorGetPosition')
    rotation = graph.native('AISchedule.action.ReflectFlyMove.module', 'QueryActorGetMat33F')
    floor = graph.native('Kokko.action.interruptdrown.module', LANDING_RAY, Position=position, RayLength=8.,
                         YOffset=3., IsIncludeWater=False, IsNoHitGroundObject=True)
    stop_on_floor = graph.native('Player.event.root', 'OneshotWarpToTargetPosAndRot',
                                 Position=(floor, 1), Rotation=rotation, UseRayCheck=False)
    # This fixed-body actor cannot settle under gravity. Sample the live
    # terrain after map streaming and stop retrying at the first ground hit.
    retry = graph.dummy()
    for delay in reversed(GROUND_DELAYS):
        retry = graph.sequence(graph.wait_frames(delay), graph.select(floor, stop_on_floor, retry, output=1, hold=True))
    # EquipmentUser alone describes the mount. Ask for the actual stock
    # spear when entering idle, including when a conversation ends. Let
    # EquipmentUser find its own Accessory1 slot by the configured name.
    equip = graph.native('NpcCommon.event.root', CREATE_SPEAR, EquipmentName=SPEAR,
                         IsActive=True, IsSearchEquipmentSlot=True)
    wait = graph.native('ActorCommon.ExecuteSimpleCctTurn.module', 'ExecuteGenericSetResultBusy')
    hold_spear = graph.sequence(equip, wait)
    in_dialogue = graph.native('Area.root', 'QueryIsPlayingMainEvent')
    keep_spear = graph.select(in_dialogue, graph.dummy(), hold_spear)
    data['Nodes'][0]['Plugs']['Child'].extend({'Name': '', 'Node Index': node['Node Index']}
                                            for node in (retry, keep_spear))
    return data


def compile_assets(romfs):
    import build_row as api

    raw = romfs / 'Pack/AI.Global.Product.111.pack.zs'
    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    common = api.zstool.Sarc(api.zsmod.unzs(raw.read_bytes(), dictionaries)[0])
    settings = json.loads(SETTINGS.read_text())['neighborhood']['gerudo']
    for actor, lines in pages(settings).items():
        interaction = (guard_interaction(common) if actor == GUARD else
                       talk.interaction_graph(actor, actor, command=SITTING[0]))
        talk.compile_assets(actor, talk.ASSETS, talk.message_file(actor), tuple(talk.pages_table(lines)),
                            interaction=interaction,
                            configure=partial(talk.keep_dialogue_pose, command=POSES[actor][0]))


def dress_warrior(actor, output, rows, resource, raw, api):
    """Use the cell warrior's outfit with the on-duty or off-duty pose."""
    def actor_pack(name):
        return api.zstool.Sarc(raw(f'Pack/Actor/{name}.pack.zs'))

    def model(pack, actor):
        root = api.byml.loads(pack.read(api.fmt.actor_path(actor)))
        return api.byml.loads(pack.read(root['Components']['ModelInfoRef'][1:]))

    warrior = model(actor_pack(WARRIOR), WARRIOR)
    # The fortress leader uses this project's NPC visibility frame. Keep the
    # cell fighter's mesh and color while the NPC equips her separate spear.
    leader = model(actor_pack('Npc_Gerudo_001'), 'Npc_Gerudo_001')
    visibility, = [v for v in leader['ModelVariationAnims'] if v['Fmab'].endswith('.fvbb')]
    variation, = [v for v in warrior['ModelVariationAnims'] if v['Fmab'] == visibility['Fmab']]
    variation['Frame'] = visibility['Frame']

    path = f'Pack/Actor/{actor}.pack.zs'
    pack = api.zstool.Sarc(output[path])
    files = {entry: pack.read(entry) for entry in pack.names()}
    keys = api.paths(actor)
    files[keys['model']] = api.byml.dumps(warrior)
    root = api.byml.loads(files[keys['actor']])
    animation = root['Components']['AnimationRef'][1:]
    if actor == GUARD:
        # Keep the stock spear idle/talk banks without the former uniform's color bank.
        del files[animation]
        animation = 'Component/AnimationParam/Npc_Gerudo_GEN_020.engine__component__AnimationParam.bgyml'
        files[animation] = actor_pack('Npc_Gerudo_011').read(animation)
        root['Components']['AnimationRef'] = '?' + animation
    else:
        seated = api.byml.loads(files[animation])
        seated['AnimationResources'] = [bank for bank in seated['AnimationResources']
                                        if bank['ModelProjectName'] != 'CmnTex_Chara_Npc_Gerudo_GEN_001']
        files[animation] = api.byml.dumps(seated)
    files[keys['actor']] = api.byml.dumps(root)
    for entry in (keys['model'], keys['actor'], animation):
        resource.need(entry, len(files[entry]) + 8192)
    output[path] = api.zsmod.sarc_pack(files)
    resource.need(path, len(output[path]) + 65536)

    guard = next(row for row in rows if row['__RowId'] == actor)
    fighter = next(row for row in rows if row['__RowId'] == WARRIOR)
    for key in ('FmdbName', 'ModelProjectName', 'ModelVariationFmabName', 'ModelAabbMin', 'ModelAabbMax'):
        guard[key] = fighter[key]
    guard['AnimationResources'] = api.byml.loads(files[animation])['AnimationResources']


def add(edition, settings, field, shared, resource, raw, scene_path, api):
    from farore_well import identity
    from lake_details import place
    from lake_talk import TREE_SEAT, make_speaker

    byml = api.byml
    maps, report = edition['maps'], edition['report']
    static_path, dynamic_path = (scene_path(field, layer) for layer in ('Static', 'Dynamic'))
    static, dynamic = [byml.loads(maps[path]) for path in (static_path, dynamic_path)]
    used, srts = identity((static, dynamic))
    source_path = scene_path(STOCK_SCENE, 'Static')
    stock, = [a for a in byml.loads(raw(source_path))['Actors'] if a['Hash'] == STOCK_HASH]
    if stock['Gyaml'] != STOCK:
        raise ValueError(f'Unexpected Gerudo model donor in {source_path}')
    registries = (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO)
    tables = {path: byml.loads(shared[path]) for path in registries}
    placements = report['gerudo'] = {}
    for actor, spec in settings.items():
        command, shape = POSES[actor]
        paths = (talk.flow_path(actor), f'AI/{actor}.root.ainb')
        compiled = {path: (talk.ASSETS / Path(path).name).read_bytes() for path in paths}
        keep_spear = actor == GUARD
        maps.update(make_speaker(actor, STOCK, shape, command, compiled, tables, resource, raw, api,
                                 keep_equipment=keep_spear, close_talk=True,
                                 ground_seat=None if keep_spear else TREE_SEAT))
        if actor in (GUARD, PARTNER):
            dress_warrior(actor, maps, tables[api.fmt.ACTORINFO], resource, raw, api)
        if actor == PARTNER:
            continue  # The hall builder places her after fitting the beds.
        pose = place(dynamic, actor, f'{field}/{actor}', spec['position'], [0., math.radians(spec['yaw_degrees']), 0.],
                     [1., 1., 1.], used, srts, api)
        dynamic['Actors'][-1]['Presence'] = pedestal_quest.presence(flags.LAB_SPIRIT)
        placements[actor] = dict(pose, source_actor=STOCK, source_scene=source_path, source_hash=STOCK_HASH,
                                 presence_flag=flags.LAB_SPIRIT, shape=shape, pose=command,
                                 animation_donor=STOCK_AS if keep_spear else f'AS/{actor}.root.asb', event=talk.event_name(actor))
        if keep_spear:
            placements[actor].update(model_actor=WARRIOR, model_source_scene=source_path, model_source_hash=WARRIOR_HASH,
                                     equipment_actor=SPEAR, floor_snap='terrain raycast on spawn',
                                     hill_guide=spec['hill_guide'])
        else:
            placements[actor].update(animation_actor=TREE_SEAT[0], animation_command=TREE_SEAT[1])

    for path, rows in tables.items():
        original_size = len(shared[path])
        shared[path] = byml.dumps(sorted(rows, key=lambda row: row['__RowId']))
        resource.need(path, resource.get(path) + len(shared[path]) - original_size)
    maps[dynamic_path] = byml.dumps(dynamic)
    scene, = [entry for entry in report['scenes'][field] if entry['path'] == dynamic_path]
    scene['added'] += len(placements)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, required=True)
    compile_assets(parser.parse_args().romfs)
