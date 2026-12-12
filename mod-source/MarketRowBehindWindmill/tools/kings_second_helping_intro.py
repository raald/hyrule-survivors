"""Rook's one-time retiring room introductions on Days 2 and 3."""
from pathlib import Path

import castle_bedroom as bedroom
import character_talk as talk
from fortress_visit import bind_bool, work_path
from lake_details import place
import light_temple_realm_story as cinema
from light_temple_finale import MapLogic
import outfit_state as outfit
import waystone_travel as travel


MODULE = 'Logic/HyruleCastle_KingsSecondHelping_Intro.logic.module.ainb'
AREA = 'BedroomExit'
REQUEST = 'BedroomExitRequest'
FLOOR = 127.50330505371093
# The trigger starts on the war-room side of the treasury seam, one step
# beyond the jamb. Neither the bed nor the Lullaby mark lies in this box.
THRESHOLD = (-61.96, FLOOR + .12, -261.435)
TRIGGER_SIZE = (.74, 1.8, 1.65)
WALK_NEAR = (-60.20, FLOOR + .025, -261.48)


def above(x, height, z):
    return (x, FLOOR + height, z)


# All eyes sit inside the rotunda rather than behind the bedroom surround.
# Camera moves hold the same side of the walk while the look-at opens east.
SHOTS = {
    'DoorwayWide': (above(-57.88, 2.64, -260.29), above(-60.66, 1.19, -261.55), 0, 68.),
    'FollowIntoTheWarRoom': (above(-57.22, 2.52, -260.28), above(-59.77, 1.35, -261.80), 52, 65.),
    'TurnTowardTheGallery': (above(-55.61, 2.71, -258.70), above(-59.94, 1.38, -261.82), 62, 65.),
    'LeaveTheHallInView': (above(-55.96, 2.88, -259.22), above(-60.06, 1.38, -261.82), 38, 63.),
}


def configure(chart):
    from evfl.util import make_index
    from light_temple import wait
    import kings_second_helping as kings
    from kings_second_helping_dialogue import ROOK_INTRO

    cards = {card.data.params.data['MessageId'].rsplit(':', 1)[1]: card for card in chart.events}
    event = travel.EventGraph(chart)
    episodes = {'Opening': ROOK_INTRO}
    replies = kings.reply_slots(episodes)
    kings.named(chart, cards, kings.spoken_labels(kings.labels(episodes), replies))

    def walk(name, target, following, *, wait_end):
        return event.action(name, 'Player_Event', 'EventPlayerMove', {
            'WorldPos': list(target), 'MoveSpeed': 1.36, 'DecSpeedDistance': .26, 'IsSheathed': True,
            'ApplySlowMove': True, 'IsContinueMoveAnimeAfterFinish': False, 'IsWaitEnd': wait_end,
        }, following)

    def shot(name, following):
        eye, target, frames, fovy = SHOTS[name]
        return cinema.shot(event, name, list(eye), list(target), frames, fovy, following, wait_end=not frames)

    save = kings.save(event, 'SaveBedroomExitIntroduction')
    # Zelda has walked several metres. Follow her new position instead of
    # blending back to the saved camera on the other side of the door.
    restore = cinema.return_to_player(event, save)
    sequence = outfit.write_flag(event, 'KeepRookIntroSeen', kings.ROOK_SEEN, True, restore)
    for i in reversed(range(1, len(ROOK_INTRO) + 1)):
        sequence = kings.link_line(event, cards, replies, 'Opening', i, sequence)
        if i == 6:
            sequence = shot('LeaveTheHallInView', sequence)
        elif i == 3:
            sequence = shot('TurnTowardTheGallery', sequence)
    # A single blocking move ends just beyond the jamb. The camera tracks
    # Zelda while she walks, but neither a second move nor Talk restarts it.
    opening = shot('DoorwayWide', wait(event, 'SeeTheBedroomDoor', 10,
                   shot('FollowIntoTheWarRoom', walk('ZeldaWalksOut', WALK_NEAR, sequence, wait_end=True))))
    pending = kings.flag(event, 'IntroductionWasSeen', kings.ROOK_SEEN, None, opening)
    allowed = kings.flag(event, 'FirstDayStarted', kings.STARTED, pending, None)
    chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, allowed))


def configure_warning(chart):
    from evfl.util import make_index
    from light_temple import wait
    import kings_second_helping as q
    from kings_second_helping_dialogue import ROOK_WARNING

    event, _, scene = q.chart_scenes(chart, {'Warning': ROOK_WARNING})
    # Keep Zali out of the event cast. Patrol actors stop to talk when
    # bound. Both ends of the pan frame her entire live circuit, including
    # the turn at the shelves, even if Zelda lingered at the bed.
    save = q.save(event, 'SaveInspectionWarning')
    end = q.set_flag(event, 'RememberInspectionWarning', q.patrols.WARNED, cinema.return_to_player(event, save))
    def shot(name, eye, target, frames, fovy, following):
        return cinema.shot(event, name, list(eye), list(target), frames, fovy, following)

    back = shot('BackToRook', *SHOTS['DoorwayWide'], scene('Warning', end, start=4))
    across = shot('AlongTheStacks', above(-35.8, 3.3, -255.95), above(-36.2, 1.1, -263.1),
                  210, 57., scene('Warning', back, start=2, stop=3))
    library = shot('WatchTheInspector', above(-37.65, 3.85, -255.35), above(-36.2, 1.1, -263.), 0, 60., across)
    opening = shot('RookStopsZelda', *SHOTS['DoorwayWide'],
                   wait(event, 'AtTheDoor', 12, scene('Warning', library, stop=1)))
    pending = q.flag(event, 'AlreadyWarned', q.patrols.WARNED, None, opening)
    pending = q.flag(event, 'StewAlreadyMade', q.STEW, None, pending)
    ready = q.flag(event, 'PreparingSupper', q.PREPARATION, pending)
    chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, ready))


def exit_trigger(logic, romfs, seen_flag, phase, *, area_name=AREA):
    from ainb import AINB
    from pond_round import FIRE_DOORS
    door = AINB.from_binary((romfs / FIRE_DOORS).read_bytes()).as_dict()['Nodes']
    logic.templates.update({node['Name']: node for node in (door[4], door[8])})
    area = logic.node('ActorLogicAreaActor', area_name)
    observer = logic.node('HoldActorObserverBySensorHitInfo')
    observer['Parameters']['Inputs']['Pointer'][0]['Node Index'] = area['Node Index']
    observer['Queries'] = [area['Node Index']]
    area['Plugs']['Generic'] = [{'Node Index': observer['Node Index'], 'Name': 'SensorHitInfo'}]
    hit = logic.output(observer, 'IsHit')
    seen = logic.flag(seen_flag)
    _, pending = logic.gate(seen, seen)
    trigger, _ = logic.gate(hit, pending, logic.flag(phase), logic.flag(outfit.ACTIVE))
    return trigger


def compile_logic(romfs, destination):
    import kings_second_helping as kings

    logic = MapLogic(romfs, MODULE)
    trigger = exit_trigger(logic, romfs, kings.ROOK_SEEN, kings.STARTED)
    request = logic.node('ActorLogicEventRequestActor', REQUEST)
    bind_bool(request, 'EventRequestTrigger', trigger)
    logic.write(destination / Path(MODULE).name)


def install(static, used, srts, maps, resource, api, *, flow, plan):
    seam = plan['wings']['West']['trial']['join']
    if not (seam[0] < THRESHOLD[0] - TRIGGER_SIZE[0] / 2 and abs(seam[2] - THRESHOLD[2]) < .02):
        raise ValueError('Rook’s threshold needs to be refitted at the bedroom door')
    binary = (talk.ASSETS / Path(MODULE).name).read_bytes()
    maps[MODULE] = binary
    resource.need(MODULE, len(binary) + 8192)
    records, refs = {}, []
    for name, actor, size in ((AREA, 'Area', TRIGGER_SIZE), (REQUEST, 'EventRequestActor', (1.,) * 3)):
        record = place(static, actor, f'{flow}/{name}', list(THRESHOLD), [0.] * 3, list(size), used, srts, api)
        static['Actors'][-1]['Name'] = name
        if name == REQUEST:
            static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(flow)}
        refs.append({'Id': name, 'Path': name, 'Reference': api.byml.U64(record['hash'])})
        records[name] = record
    static.setdefault('AiGroups', []).append({'Hash': api.windmill_elevator.fresh_id(flow + '/Logic', used),
                                              'Logic': work_path(MODULE), 'References': refs})
    return dict(records, path=MODULE, event=talk.event_name(flow), walk=(WALK_NEAR,))
