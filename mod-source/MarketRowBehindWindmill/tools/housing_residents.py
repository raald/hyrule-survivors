"""Add residents to the completed housing complexes."""
from functools import partial
import math
from pathlib import Path

import carpenter_flags as flags
import carpenter_mission as mission
import character_dialogue as dialogue
import character_talk as talk
from housing_localization import GORON_SPEAKER
import pedestal_quest
import pond_zora

DONORS = {
    'kakariko': ('FireTemple', 'Npc_Goron_004_Adult_FireTemple', 14145775382200751338,
                 'Npc_Goron_GON_cct_Sitting', 'Rest'),
    'lake': ('ZoraDomain_Adult', 'Npc_Zora_008_Adult', 1972721570433181041,
             'Npc_Zora_ZN_cct_Standing', 'Wait'),
}
LAB_ZORA = 'LakeHyliaHousing_ZoraLabNeighbor'
MIDO = 'LakeHyliaHousing_Mido'
GORON = GORON_SPEAKER
# The lake Zora is copied rather than relocated from Zora's Domain.
LAB_SEATED_DONOR = (*DONORS['lake'][:3], 'Npc_Zora_ZN_cct_Sitting', 'Rest')
LAB_DONORS = {
    MIDO: ('LostWood_Adult', 'Npc_Kokiri_Mido_Adult', 3238167124153724978,
           'Npc_Kokiri_MC_cct_Standing', 'Act_Angry_Wait'),
    GORON: ('GoronCity_Adult', 'Npc_Goron_DaruniaJr_Adult', 9398851766599695705,
            'Npc_Goron_GOU_DaruniaJr_cct_Standing', 'Act_Normal_Wait'),
}
LAB_GATES = {LAB_ZORA: flags.LAB_WATER, MIDO: flags.LAB_FIRE, GORON: flags.LAB_FIRE}


def donor(site, actor):
    if actor == LAB_ZORA:
        return LAB_SEATED_DONOR
    return LAB_DONORS.get(actor, DONORS[site])


def colored_pages(settings):
    pages = settings['speech_pages']
    if 'highlight' not in settings:
        return pages
    name, color = settings['highlight']
    plain = name.encode('utf-8')
    colored = dialogue.colored_text(name, color)
    return [page.encode('utf-8').replace(plain, colored) for page in pages]


def pages(*neighborhoods):
    return {actor: colored_pages(settings) for config in neighborhoods for actor, settings in config['residents'].items()}


def compile_assets(configs):
    for site, config in configs.items():
        for actor, line in pages(config).items():
            command = donor(site, actor)[-1]
            hold_pose = partial(talk.keep_dialogue_pose, command=command) if actor == LAB_ZORA else None
            talk.compile_assets(actor, talk.ASSETS, talk.message_file(actor), tuple(talk.pages_table(line)),
                                interaction=talk.interaction_graph(actor, actor, command=command),
                                configure=hold_pose)


def add(edition, site, variants, config, frames, shared, resource, raw, scene_path, api, *, pond_route=None):
    from farore_well import identity
    import lake_details
    import lake_talk

    byml = api.byml
    registries = (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO)
    tables = {path: byml.loads(shared[path]) for path in registries}
    journal = mission.MISSIONS[site]
    both_built = journal.gate(journal.stages[3])
    maps, report = edition['maps'], edition['report']
    placements = report['housing_residents'] = {}
    if site == 'lake':
        gathering = config['zones']['LabGathering']
        anchor, heading = frames[gathering['frame']]
        fire = api.local_offset(anchor, heading, gathering['items']['FireBasket']['at'])
    sources = {}
    for actor, spec in config['residents'].items():
        source_scene, native, source_hash, shape, command = donor(site, actor)
        ambient_clip = spec.get('ambient_clip')
        source_path = scene_path(source_scene, 'Static')
        source, = [item for item in byml.loads(raw(source_path))['Actors'] if item['Hash'] == source_hash]
        if source['Gyaml'] != native:
            raise ValueError(f'Unexpected {site} resident donor in {source_path}')
        flow = talk.flow_path(actor)
        templates = {flow: (talk.ASSETS / Path(flow).name).read_bytes()}
        if actor == pond_zora.ACTOR:
            maps.update(pond_zora.add_pack(pond_route, templates[flow], tables, resource, raw, api))
        else:
            path = f'AI/{actor}.root.ainb'
            templates[path] = (talk.ASSETS / Path(path).name).read_bytes()
            maps.update(lake_talk.make_speaker(actor, native, shape, command, templates, tables, resource, raw, api,
                                             ambient_clip=ambient_clip,
                                             ground_seat=lake_talk.TREE_SEAT if actor == LAB_ZORA else None))
        if actor == GORON:
            actor_info = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == actor)
            actor_info['ActorName'] = actor
            game_info = next(row for row in tables[api.fmt.GAMEACTORINFO] if row['__RowId'] == actor)
            game_info['HasSpeakerName'] = True
        gate = LAB_GATES.get(actor, both_built)
        sources[actor] = dict(source_actor=native, source_scene=source_path, source_hash=source_hash,
                              pose=command, shape=shape, presence_flag=gate)
        if actor == LAB_ZORA:
            sources[actor].update(animation_actor=lake_talk.TREE_SEAT[0], animation_command=lake_talk.TREE_SEAT[1])
        if ambient_clip:
            sources[actor]['ambient_clip'] = ambient_clip
    for path, table in tables.items():
        stock_size = len(shared[path])
        shared[path] = byml.dumps(sorted(table, key=lambda item: item['__RowId']))
        resource.need(path, resource.get(path) + len(shared[path]) - stock_size)

    for variant in variants:
        static_path, dynamic_path = (scene_path(variant, layer) for layer in ('Static', 'Dynamic'))
        static, dynamic = (byml.loads(maps[path]) for path in (static_path, dynamic_path))
        scenes = (static, dynamic)
        entries = placements[variant] = {}
        scene_reports = {layer['path']: layer for layer in report['scenes'][variant]}
        used, srts = identity(scenes)
        for actor, spec in config['residents'].items():
            anchor, heading = frames[spec['frame']]
            position = api.local_offset(anchor, heading, spec['at'])
            if actor in LAB_GATES:
                # The seats are deliberately irregular. Aim independently at
                # the fire, not the centroid of the occupied seats.
                yaw = math.atan2(fire[0] - position[0], fire[2] - position[2])
            else:
                yaw = heading[1] + math.radians(spec['yaw'])
            rotation = [0., yaw, 0.]
            source = sources[actor]
            if actor == pond_zora.ACTOR:
                placed = pond_zora.add_lake_route(pond_route, static, variant, (position, rotation),
                                                 source['presence_flag'], frames['pondFront'], used, srts, api)
                scene_reports[static_path]['added'] += 2 + len(placed['anchors']) + len(placed['morning_return']['anchors'])
            else:
                placed = lake_details.place(dynamic, actor, f'{variant}/{actor}', position, rotation,
                                            [1., 1., 1.], used, srts, api)
                dynamic['Actors'][-1]['Presence'] = pedestal_quest.presence(source['presence_flag'])
                scene_reports[dynamic_path]['added'] += 1
            entries[actor] = {**source, **placed}
        if site == 'lake':
            from lake_talk import ITCHY

            visitors = ((ITCHY, report['itchy_woman']), (pond_zora.ACTOR, entries[pond_zora.ACTOR]))
            morning = [(name + pond_zora.MORNING, resident['morning_return']) for name, resident in visitors]
            pond_zora.add_presence(static, pond_zora.FIELD_PRESENCE, (*visitors, *morning), used, maps, resource, api)
            maps[static_path] = byml.dumps(static)
        maps[dynamic_path] = byml.dumps(dynamic)
