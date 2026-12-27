"""Lullaby and solved-visit light at Zelda's bed, with a local reveal shot."""
from pathlib import Path

import castle_bedroom as bedroom
import character_talk as talk
import light_temple_realm_story as cinema
from light_temple_zelda import place_magic

BINDING = 'BedReadyLight'
SEAL = 'TriforceReadyLight'
DEPTH = 1.8
VISITS = ('Default', 'A', 'B', 'C', 'D')
MODULES = {visit: f'Logic/{bedroom.TAG}BedLight{visit}.logic.module.ainb' for visit in VISITS}
TENT_MODULE = 'Logic/MirageSea_ShelterBedLight.logic.module.ainb'
HOUSE_MODULE = 'Logic/Kakariko_ImpaBedLight.logic.module.ainb'
REVEAL = bedroom.TAG + 'BedLightReveal'
SHOWN = {visit: REVEAL + visit + 'Seen' for visit in VISITS[1:]}
PRESENTING = REVEAL + 'Presenting'
RETURN_FLOW = REVEAL + 'Return'
RETURN_MARK = REVEAL + 'DeliveryLanding'
MAE_MARK = REVEAL + 'MaeLanding'
MAE_POS = (-9.0, 127.50330505, -261.15)
MAE_YAW = 2.45
PREVIEW_MARK = REVEAL + 'OffCamera'
SHOT = (-64.30, 130.30, -260.30)
LOOK_AT = (-66.55, 127.60, -263.75)
# Behind the fixed camera, on the clear side of the retiring room.
PREVIEW_POS = (-62.95, 127.50330505, -258.80)


def suspend(event, prefix, following, *, value=True):
    import outfit_state as outfit

    return outfit.write_flag(event, prefix + 'HoldBedLight', PRESENTING, value, following)


def scene(event, prefix, visit, after, *, already_dark=False):
    from light_temple import wait
    import kings_second_helping as q

    # Frame the seal and the bed together before lighting the seal.
    hold = wait(event, prefix + 'HoldOnTheLitSeal', 74, after)
    chime = bedroom.solution_jingle(event, prefix + 'PlaySolvedJingle', hold)
    light = suspend(event, prefix + 'Ignite', chime, value=False)
    seen = q.set_flag(event, prefix + 'MarkSeen', SHOWN[visit], light)
    pause = wait(event, prefix + 'BeforeIgnition', 20, seen)
    show = cinema.fade(event, prefix + 'ShowBed', 'In', pause)
    settle = wait(event, prefix + 'LoadBedView', 24, show)
    framed = cinema.shot(event, prefix + 'FrameBed', list(SHOT), list(LOOK_AT), 0, 56., settle)
    return framed if already_dark else cinema.fade(event, prefix + 'HidePlayerView', 'Out', framed)


def immediate(event, prefix, visit, after):
    import kings_second_helping as q

    # No player warp for indoor completions. Preserve the exact view the
    # player had when the objective finished, even at the opposite end.
    restore = event.action(prefix + 'RestoreZeldasView', 'EventCamera', 'EventMoveCameraToSavePoint',
                           {'IsWaitEnd': True, 'MoveFrame': 0, 'CollisionInterpolateSkip': True,
                            'ReviseMode': 0, 'IsRestoreDoF': True}, cinema.fade(event, prefix + 'ShowZelda', 'In', after))
    back = cinema.fade(event, prefix + 'HideBed', 'Out', restore)
    shot = scene(event, prefix, visit, back)
    begin = event.action(prefix + 'SaveZeldasView', 'EventCamera', 'EventTriggerCameraSavePoint', {}, shot)
    skip = suspend(event, prefix + 'Skip', after, value=False)
    return q.flag(event, prefix + 'AlreadySeen', SHOWN[visit], skip, begin)


def from_delivery(event):
    import kings_second_helping as q
    import pond_round

    return pond_round.change_scene(event, 'PreviewBedFromTheCrate', q.TIME1, PREVIEW_MARK,
                                   boot=talk.event_name(REVEAL))


def from_mae(event):
    import kings_second_helping as q
    import pond_round

    # Loading from a start position beside the bed also streams the scene at
    # low draw distances. A distant camera alone does not move the streamer.
    return pond_round.change_scene(event, 'PreviewBedAfterMae', q.TIME3, PREVIEW_MARK,
                                   boot=talk.event_name(REVEAL))


def configure_delivery_reveal(chart):
    from evfl.util import make_index
    from castle_royal_entry import STOCK
    from light_temple import keep_screen_black, wait_for_loading
    import kings_second_helping as q
    import pond_round

    chart.events.clear()
    event = q.travel.EventGraph(chart)
    back = pond_round.change_scene(event, 'BackToTheDeliveryNook', STOCK, RETURN_MARK,
                                  boot=talk.event_name(RETURN_FLOW))
    near_mae = pond_round.change_scene(event, 'BackToMaeInTheMainHall', q.TIME3, MAE_MARK,
                                       boot=talk.event_name(RETURN_FLOW))
    routes = {}
    for visit, name, return_to in (('B', 'Delivery', back), ('C', 'Mae', near_mae)):
        shot = scene(event, name, visit, return_to, already_dark=True)
        in_black = suspend(event, name, shot)
        skip = suspend(event, name + 'Skip', return_to, value=False)
        routes[visit] = q.flag(event, name + 'AlreadySeen', SHOWN[visit], skip, in_black)
    ready = q.flag(event, 'DayThreePreview', q.PREPARATION, routes['C'], routes['B'])
    chart.entry_points[0].main_event = make_index(keep_screen_black(event, wait_for_loading(event, ready)))
    chart.actors.pop(0)


def configure_delivery_return(chart):
    from evfl.util import make_index
    from light_temple import wait_for_loading
    import kings_second_helping as q

    chart.events.clear()
    event = q.travel.EventGraph(chart)
    ready = cinema.fade(event, 'RevealTheRestoredLocation', 'In', q.save(event, 'SaveAfterBedCue'))
    camera = cinema.return_to_player(event, ready)
    chart.entry_points[0].main_event = make_index(wait_for_loading(event, camera))
    chart.actors.pop(0)


def compile_flow(destination):
    for flow, configure in ((REVEAL, configure_delivery_reveal), (RETURN_FLOW, configure_delivery_return)):
        talk.compile_assets(flow, destination, talk.message_file(flow), (), configure=configure)


def compile_assets(romfs, destination):
    import kings_second_helping as q
    from light_temple_finale import MapLogic

    for visit, path in MODULES.items():
        logic = MapLogic(romfs, path)
        if visit == 'Default':
            unlocked = logic.flag(bedroom.UNLOCKED)
            ready, hidden = logic.gate(unlocked, unlocked)
        else:
            complete, _ = logic.gate(*(logic.flag(key) for key in q.completion_flags(visit)))
            presenting = logic.flag(PRESENTING)
            _, show = logic.gate(presenting, presenting)
            played = logic.flag(bedroom.TRAVEL_READY)
            visible = logic.gate(complete, show)[0]
            unplayed = logic.gate(played, played)[1]
            logic.controller(SEAL, *logic.gate(visible, unplayed), respawn=True)
            ready, hidden = logic.gate(visible, played)
        logic.controller(BINDING, ready, hidden, respawn=visit != 'Default')
        logic.write(destination / Path(path).name)
    compile_tent(romfs, destination)


def compile_tent(romfs, destination):
    import heroes_call
    import kings_second_helping as q
    from light_temple_finale import MapLogic

    logic = MapLogic(romfs, TENT_MODULE)
    logic.controller(BINDING, *logic.gate(logic.flag(heroes_call.RESCUING)), respawn=True)
    logic.write(destination / Path(TENT_MODULE).name)

    # READY covers the first visit and STARTED covers older castle saves.
    logic = MapLogic(romfs, HOUSE_MODULE)
    opened, _ = logic.gate(logic.flag(q.plan.READY), logic.flag(q.STARTED), either=True)
    _, allowed = logic.gate(*(logic.flag(key) for key in (
        q.DONE, q.travel.ERA, q.outfit.PLAY_ZELDA, q.outfit.SWAPPING)), either=True)
    visible = logic.gate(opened, allowed, logic.flag(q.outfit.ACTIVE))
    logic.controller(BINDING, *visible, respawn=True)
    logic.write(destination / Path(HOUSE_MODULE).name)


def at_mattress(scene, plan, used, srts, api, *, binding=BINDING):
    return place_glow(scene, plan['bed']['bounds'], used, srts, api, binding=binding)


def place_glow(scene, box, used, srts, api, *, binding=BINDING):
    lo, hi = box['min'], box['max']
    at = [(lo[0] + hi[0]) / 2., hi[1] - DEPTH, (lo[2] + hi[2]) / 2.]
    glow = place_magic(scene, bedroom.TAG, binding, at, [0.] * 3, used, srts, api)
    scene['Actors'][-1]['Name'] = binding
    return dict(glow, depth_from_bed_top_m=DEPTH)


def install(visit, layers, plan, maps, resource, api):
    from farore_well import identity
    from pond_zora import add_presence

    _, dynamic = layers
    used, srts = identity(layers)
    glow = at_mattress(dynamic, plan, used, srts, api)
    path = MODULES[visit]
    bindings = [(BINDING, glow)]
    if visit != 'Default':
        x, _, z = plan['lullaby']['position']
        at = [x, glow['position'][1] - .50, z]
        seal = place_magic(dynamic, bedroom.TAG, SEAL, at, [0.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Name'] = SEAL
        glow['triforce'] = seal
        bindings.append((SEAL, seal))
    add_presence(dynamic, path, bindings, used, maps, resource, api)
    return dict(glow, logic=path)
