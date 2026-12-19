"""Young Zelda's private entrance from the original child-era Hyrule Castle."""
from copy import deepcopy
from functools import partial
import math
from pathlib import Path

import carpenter_flags as flags
import character_talk as talk
import forest_temple_warp as forest
import fortress_visit as fortress
from lake_details import place
import outfit_state as outfit
import pedestal_quest as quest
import pond_playarea as hall
import pond_round
import waystone_travel as travel


LEGACY_AREA = 'HyruleCastle_Inside'
AREA = 'LightAges_RoyalResidence'
STOCK = 'HyruleCastle'
COURTYARD_ZELDA = 13027585550451396507
COURTYARD_STORY = 'DoorOfTime_IsAfter_Step2_2_Exp'
HIDE_COURTYARD_ZELDA = LEGACY_AREA + '_HideCourtyardZelda_Exp'
PRESENCE = LEGACY_AREA + '_IsYoungZelda_Exp'
# The original castle already forces the map's era. Its childhood-only
# guards and placed prompts can read the saved character switch directly.
OUTDOOR_PRESENCE = outfit.ACTIVE
GATE = LEGACY_AREA + '_RoyalGate'
BACK = LEGACY_AREA + '_RoyalCorridorDoor'
SPEAKER = LEGACY_AREA + '_RoyalGreeting'
ESCORT = LEGACY_AREA + '_RoyalEscort'
OUTER_ENTER = LEGACY_AREA + '_RoyalOuterGateEnter'
OUTER_EXIT = LEGACY_AREA + '_RoyalOuterGateExit'
NORTH_ENTER = LEGACY_AREA + '_RoyalNorthGateEnter'
NORTH_EXIT = LEGACY_AREA + '_RoyalNorthGateExit'
PACK_ACTORS = (GATE, BACK, OUTER_ENTER, OUTER_EXIT, NORTH_ENTER, NORTH_EXIT)
FLOWS = (*PACK_ACTORS, SPEAKER, ESCORT)
START_INSIDE = LEGACY_AREA + '_GuardPost'
START_BOSS = LEGACY_AREA + '_BossDoorLanding'
START_OUTSIDE = LEGACY_AREA + '_RoyalGateReturn'
OUTER_GATE = ('Obj_HrlCastle_SwitchShutter_A_01', 8371233441195837107)
GATE_FRAME = ('Land_HrlCastle_Gate_A_01', 16586982061788855908)
NORTH_GUARDS = (5849184516331461612, 4190347007581537023)
NORTH_FLAGS = (6780063268751678848, 12060786929632437878)
MAIN_TORCHES = (2802341156358343321, 6745848249203942020)
GATE_LANDING = 2759706333998427883  # stock Player_BackFromCastle, on the inner approach
ESCORT_GUARD = 'Npc_Hylia_Soldier_009_Child'
ESCORT_HASH = 7238753400714067764
ESCORT_STORY = 'DoorOfTime_IsAfter_Step03_Exp'
ESCORT_LINK = LEGACY_AREA + '_EscortStockStory_Exp'
SECURITY = {'ca9c': 8, '6b19': 5}
SCRIPT = {'76cf': 2, '6d27': 2, '66df': 1, '941f': 1}
MODULES = {f'Logic/HyruleCastle_Prefab_{suffix}.logic.module.ainb': security
           for codes, security in ((SECURITY, True), (SCRIPT, False)) for suffix in codes}
GUARDS = (*(f'Npc_Hylia_Soldier_{i:03d}_Child' for i in (9, 10, 11, 12, 13, 15, 16, 17, 18, 21, 23, 24, 25, 26, 27)),
          *(f'Npc_Hylia_ImperialSoldier_{i:03d}_Child' for i in (1, 2, 3)))
TEXT = {
    'en': ('My respects, Your Highness.\nAll is peaceful at the castle.',),
    'de': ('Seid gegrüßt, Eure Hoheit.\nIm Schloss ist alles ruhig.',),
    'fr': ('Mes respects, Votre Altesse.\nTout est calme au château.',),
    'es': ('Mis respetos, Alteza.\nTodo está tranquilo en el castillo.',),
    'it': ('I miei omaggi, Altezza.\nAl castello regna la pace.',),
}
ESCORT_TEXT = {
    'en': ('May I escort you to the gate?', 'Yes, please', 'Not now'),
    'de': ('Darf ich Euch zum Tor geleiten?', 'Ja, bitte', 'Nicht jetzt'),
    'fr': ('Puis-je vous escorter jusqu’à la grille ?', 'Oui, merci', 'Pas maintenant'),
    'es': ('¿Puedo escoltaros hasta la verja?', 'Sí, por favor', 'Ahora no'),
    'it': ('Posso scortarvi fino al cancello?', 'Sì, grazie', 'Non ora'),
}


def messages(language):
    prompt, accept, decline = ESCORT_TEXT.get(language, ESCORT_TEXT['en'])
    greeting, = TEXT.get(language, TEXT['en'])
    return {SPEAKER: talk.pages_table((greeting,)),
            ESCORT: {'Greeting': greeting, 'Prompt': prompt, '0001': talk.choice_period(accept), '0002': talk.choice_period(decline)}}


def expression():
    return [(0, flags.name_hash(quest.CHILD)), (0, flags.name_hash(outfit.ACTIVE)), (3,)]


def hide_courtyard_zelda_expression():
    # Keep the story's original cutoff. The NPC must also hide when Zelda is the player.
    return [(10, flags.name_hash(COURTYARD_STORY)), (0, flags.name_hash(outfit.ACTIVE)), (4,)]


def gate_courtyard_zelda(static):
    npc, = (a for a in static['Actors'] if a['Hash'] == COURTYARD_ZELDA)
    if npc['Gyaml'] != 'Npc_Hylia_Zelda_Child' or npc.get('Presence') != quest.presence(COURTYARD_STORY, negated=True):
        raise ValueError('Unexpected courtyard Zelda or story condition')
    npc['Presence'] = quest.presence(HIDE_COURTYARD_ZELDA, negated=True)


def escort_story_expression():
    return [(10, flags.name_hash(ESCORT_STORY)), (0, flags.name_hash(outfit.ACTIVE)), (5,), (3,)]


def survey(stock_static, stock_dynamic, api):
    by_id = {a['Hash']: a for a in stock_static['Actors'] + stock_dynamic['Actors']}
    shutter = by_id[OUTER_GATE[1]]
    if shutter['Gyaml'] != OUTER_GATE[0] or by_id[GATE_FRAME[1]]['Gyaml'] != GATE_FRAME[0]:
        raise ValueError('Unexpected stock outer castle gate')
    if by_id[GATE_LANDING].get('Name') != 'Player_BackFromCastle' or by_id[ESCORT_HASH]['Gyaml'] != ESCORT_GUARD:
        raise ValueError('Unexpected stock escort position')
    toward_castle = shutter['Rotate'][1]
    outward = toward_castle + math.pi
    origin = list(shutter['Translate'])
    origin[1] = by_id[GATE_LANDING]['Translate'][1]

    def at(depth, rise):
        return api.local_offset(origin, [0., toward_castle, 0.], [0., rise, depth])

    def center(ids, prefix):
        pair = [by_id[h] for h in ids]
        if not all(a['Gyaml'].startswith(prefix) for a in pair):
            raise ValueError(f'Unexpected castle entrance landmark {prefix}')
        return [sum(a['Translate'][axis] for a in pair) / 2 for axis in range(3)]

    # The flag pair straddles the green-marked gate at the garden stairs.
    # The sentries farther up the lane reference its upper walking height,
    # not its gate plane. The matching wall torches flank the blue arch.
    _, ny, _ = center(NORTH_GUARDS, 'Npc_Hylia_Soldier_')
    nx, _, nz = center(NORTH_FLAGS, 'CmnTex_Map_CityPropsSet_RoyalFlag_')
    mx, _, mz = center(MAIN_TORCHES, 'Land_HrlCastle_CandleStick_A_01')
    # Keep the landings on either side of the original threshold plane.
    # Place the two approach prompts farther out, clear of the gate faces.
    nz -= 2.
    mz -= 2.
    return dict(court=dict(position=at(3.95, .08), yaw=toward_castle),
                road=dict(position=at(-3.85, .08), yaw=outward),
                north_inside=dict(position=[nx, ny + .06, nz - 1.80], yaw=math.pi),
                north_outside=dict(position=[nx, ny + .06, nz + 1.80], yaw=0.),
                bridge=dict(position=[mx, ny + .08, mz + 4.40], yaw=0.),
                prompts={OUTER_ENTER: (at(-.22, .95), outward), OUTER_EXIT: (at(.22, .95), toward_castle),
                         NORTH_ENTER: ([nx, ny + .95, nz + .22 + 1.50], 0.),
                         NORTH_EXIT: ([nx, ny + .95, nz - .22], math.pi),
                         GATE: ([mx, ny + 1.0, mz + .45 + 1.35], 0.)})


CROSSINGS = {OUTER_ENTER: 'court', OUTER_EXIT: 'road', NORTH_ENTER: 'north_inside', NORTH_EXIT: 'north_outside'}


def cross_gate(event, name, target):
    reveal = event.action(name + 'Reveal', 'UISystemActor', 'EventEventFadeIn', dict(outfit.OUTFIT_FADE))
    reset = event.action(name + 'Camera', 'EventCamera', 'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                         {'CameraResetPolicy': 1}, reveal)
    warp = event.action(name + 'Land', 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                        {'IsWaitEnd': True, 'Position': target['position'], 'YAngle': math.degrees(target['yaw']),
                         'EnableInAir': False, 'UseDemoWait': False, 'ASCommand': '', 'ClothWarpMode': 0}, reset)
    return event.action(name + 'Fade', 'UISystemActor', 'EventEventFadeOut', dict(outfit.OUTFIT_FADE), warp)


def configure(chart, actor, outdoor):
    from evfl.util import make_index

    event = travel.EventGraph(chart)
    if actor == SPEAKER:
        allowed, = chart.events
    elif actor == ESCORT:
        allowed, prompt = chart.events
        pond_round.choice(prompt, event, {0: cross_gate(event, 'GuardEscort', outdoor['north_inside'])}, default=1)
    else:
        chart.events.clear()
        if actor in CROSSINGS:
            allowed = cross_gate(event, 'CrossGate', outdoor[CROSSINGS[actor]])
        else:
            dest = (AREA, START_BOSS) if actor == GATE else (STOCK, START_OUTSIDE)
            allowed = pond_round.change_scene(event, 'RoyalPassage', *dest, boot=talk.event_name(LEGACY_AREA + '_Arrival'))
            if actor == GATE:
                from kings_second_helping import outside_gate

                allowed = outside_gate(event, allowed)
    # Check the player again after the interaction is reserved. The saved
    # choice still works if Zelda has put on a mask over her usual outfit.
    selected = event.switch('PlayingAsZelda', 'GameDataActor', 'EventQueryIsGameDataBool', {0: allowed},
                            {'GameDataName': outfit.ACTIVE, 'Index': -1})
    dressed = event.switch('WearingZeldaOutfit', 'Player_Event', 'EventQueryPlayerIsEquipArmor',
                           {0: allowed, 1: selected}, {'ArmorSlot': outfit.HEAD, 'ArmorName': outfit.ZELDA_MODEL})
    child = event.switch('IsYoung', 'Player_Event', 'EventQueryPlayerIsChild', {0: dressed})
    chart.entry_points[0].main_event = make_index(child)


def compile_assets(romfs, destination):
    from ainb import AINB
    import adult_world as adult
    import build_row as api

    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    outdoor = survey(*(api.byml.loads(api.zsmod.unzs((romfs / adult.scene_path(STOCK, layer)).read_bytes(),
                                                    dictionaries)[0]) for layer in ('Static', 'Dynamic')), api)

    for actor in PACK_ACTORS:
        hall.compile_door(actor, destination, ('Unused',), partial(configure, actor=actor, outdoor=outdoor),
                          action=talk.OPEN_ACTION)
    for actor, labels in ((SPEAKER, tuple(messages('en')[SPEAKER])), (ESCORT, ('Greeting', 'Prompt'))):
        talk.compile_assets(actor, destination, talk.message_file(actor), labels,
                            configure=partial(configure, actor=actor, outdoor=outdoor))

    def read(path):
        return AINB.from_binary((romfs / path).read_bytes()).as_dict()

    native = read(forest.FLAG_GATE_DONOR)['Nodes']
    reader, both, age = native[1], native[2], native[4]
    invert, = [node for node in read(forest.INVERT_BOOL_DONOR)['Nodes'] if node['Name'] == 'OperateInvertBool']
    if (reader['Name'], both['Name'], age['Name']) != ('HoldGameDataGetBoolSimple', 'OperateAND', 'HoldIsChildhoodOrAdulthood'):
        raise ValueError('Unexpected Young Zelda gate donors')
    for path, is_security in MODULES.items():
        graph = read(path)
        stock = list(graph['Nodes'])
        flag = fortress.add_node(graph, reader)
        flag['Parameters']['Inputs']['String'][0]['Default Value'] = outfit.ACTIVE
        flag['Parameters']['Inputs']['Int'][0]['Default Value'] = -1
        age_query = fortress.add_node(graph, age)
        royal, _ = fortress.bool_gate(graph, both, (flag['Node Index'], 0),
                                     (age_query['Node Index'], forest.AGE_PORTS['child']))
        not_royal = fortress.add_node(graph, invert)
        fortress.bind_bool(not_royal, 'Bool', (royal, 1))
        link = not_royal['Node Index'], 0
        kind, key = ('ActorLogicNpcSecurityGuard', 'EnableSecurityGuard') if is_security else (
            'ActorLogicEventRequestActor', 'EventRequestTrigger')
        targets = [n for n in stock if n['Name'] == kind]
        code = Path(path).name.split('.')[0].rsplit('_', 1)[1]
        if len(targets) != (SECURITY if is_security else SCRIPT)[code]:
            raise ValueError(f'Unexpected stock security graph {path}')
        for node in targets:
            pin, = (v for v in node['Parameters']['Inputs']['Bool'] if v['Name'] == key)
            if is_security:
                if pin['Node Index'] != -1 or not pin['Default Value']:
                    raise ValueError(f'Unexpected native detection switch in {path}')
                enabled = link
            else:
                if pin['Node Index'] < 0:
                    raise ValueError(f'Unexpected disconnected native event in {path}')
                enabled = fortress.bool_gate(graph, both, (pin['Node Index'], pin['Output Index']), link)
            fortress.bind_bool(node, key, enabled)
        binary = AINB.from_dict(dict(graph, Blackboard=graph['Blackboard'] or {'F32': []})).to_binary()
        if AINB.from_binary(binary).as_dict()['Nodes'] != graph['Nodes']:
            raise ValueError(f'Young Zelda security graph failed round-trip for {path}')
        (destination / Path(path).name).write_bytes(binary)


def friendly_schedules(maps, stock_static, resource, raw, api):
    from carpenter_prototype import reserve

    guards = {a['Gyaml']: a for a in stock_static['Actors'] if a['Gyaml'] in GUARDS}
    if guards.keys() != set(GUARDS):
        raise ValueError('Unexpected stock castle guard roster')
    hook = fortress.talk_hook('Npc_Hylia_Soldier_010_Child')
    result = {}
    for name in GUARDS:
        path = fortress.schedule_path(name)
        native = api.byml.loads(raw(path))
        parent = fortress.inherited_schedule(native, raw, api)
        baseline = dict(parent.get('DefaultSchedule', {}), **native['DefaultSchedule'])
        # Put the Royal schedule first. Only the event hooks change. All
        # stock guard movement, and all Link conditions, remain available.
        event = talk.event_name(ESCORT if name == ESCORT_GUARD else SPEAKER)
        named_hook = dict(hook, EventName=f'Work/Event/EventSetting/{event}.engine__event__EventSettingParam.gyml')
        zelda = dict(baseline, ConditionFlag=OUTDOOR_PRESENCE, IsReverseCondition=False, EventEntry=[named_hook])
        other = native.get('ConditionalSchedule', parent.get('ConditionalSchedule', ()))
        if name == ESCORT_GUARD:
            story, = other
            if story['ConditionFlag'] != ESCORT_STORY or story.get('IsReverseCondition'):
                raise ValueError('Unexpected late-story escort guard schedule')
            other = [dict(story, ConditionFlag=ESCORT_LINK)]
        maps[path] = api.byml.dumps(dict(native, ConditionalSchedule=[zelda, *other]))
        reserve(maps, resource, raw, path, path)
        result[name] = dict(path=path, source_hash=guards[name]['Hash'], event=event, presence=OUTDOOR_PRESENCE)
    return result


def add(static, dynamic, source_static, source_dynamic, starts, leaf, floor, maps, tables, resource, raw, api,
        radii, scene_path):
    from carpenter_prototype import reserve
    from farore_well import identity, place_start

    source_map = deepcopy((source_static, source_dynamic))
    outdoor_static, outdoor_dynamic = source_map
    survey_result = survey(outdoor_static, outdoor_dynamic, api)
    center = sum(leaf['bounds'][k][0] for k in ('min', 'max')) / 2
    face = leaf['bounds']['min'][2]
    inside = [center, floor, face - 3.]
    door_prompt = [center, floor + .98, face - .12]
    anchors = {}
    for actor in PACK_ACTORS:
        in_rooms = actor == BACK
        pair = (static, dynamic) if in_rooms else source_map
        scene = pair[1]
        at, yaw = (door_prompt, math.pi) if in_rooms else survey_result['prompts'][actor]
        used, srts = identity(pair)
        marker = place(scene, actor, actor, at, [0., yaw, 0.], [1.] * 3, used, srts, api)
        condition = PRESENCE if in_rooms else OUTDOOR_PRESENCE
        scene['Actors'][-1]['Presence'] = quest.presence(condition)
        area = AREA if in_rooms else STOCK
        landmarks = ((leaf['hash'],) if in_rooms else MAIN_TORCHES if actor == GATE else
                     NORTH_FLAGS if actor in (NORTH_ENTER, NORTH_EXIT) else (OUTER_GATE[1],))
        anchors[actor] = dict(marker, actor=actor, area=area, presence=condition, landmarks=landmarks)
        if actor in (GATE, BACK):
            if in_rooms:
                start, target, target_yaw = START_INSIDE, inside, math.pi
            else:
                bridge = survey_result['bridge']
                start, target, target_yaw = START_OUTSIDE, bridge['position'], bridge['yaw']
            template, = (a for a in outdoor_dynamic['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == 'EntrancePos')
            anchor = place_start(starts.setdefault(area, {}), start, start, *pair, target, [0., target_yaw, 0.], api,
                                 template=template)
            anchors[actor].update(start=start, start_hash=anchor, start_pos=target)
        # Iron bars can intercept the interaction ray. Give each side a
        # one-sided box and ignore the physical gate for that ray only.
        open_area = None if in_rooms else ((-2.15, -1.35, 0.), (2.15, 1.35, 2.45))
        if actor == GATE:
            open_area = tuple(tuple(value * 1.15 for value in corner) for corner in open_area)
        if actor in (NORTH_ENTER, NORTH_EXIT):
            open_area = ((-2.15, -2.05, 0.), (2.15, 1.45, 3.10))
        maps.update(hall.door_pack(actor, tables, resource, raw, api, radii, open_box=True, open_area=open_area))
    output = scene_path(STOCK, 'Dynamic')
    maps[output] = api.byml.dumps(outdoor_dynamic)
    reserve(maps, resource, raw, output, output)
    for path in MODULES:
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        reserve(maps, resource, raw, path, path)
    schedules = friendly_schedules(maps, outdoor_static, resource, raw, api)
    for actor in FLOWS:
        path = talk.flow_path(actor)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, max(resource.get(talk.STOCK_TALK_FLOW), len(maps[path]) + 8192))
    return dict(doors=anchors, guard_schedules=schedules, logic=list(MODULES), presence=PRESENCE,
                outdoor_presence=OUTDOOR_PRESENCE,
                outside_scene=output, greeting=talk.event_name(SPEAKER), escort=talk.event_name(ESCORT),
                outdoor_landings={key: value for key, value in survey_result.items() if key != 'prompts'})
