"""Castle-only Gerudo oversight and the Day 3 ingredient checkpoint."""
import math
from pathlib import Path

import character_patrol as patrol
import character_idle as idle
import character_talk as talk
from fortress_visit import bind_bool
from lake_details import place
import light_temple_realm_story as cinema
import pond_round
import waystone_travel as travel

TAG = 'HyruleCastle_KingsSecondHelping_'
OLD_FLAGS = (TAG + 'CarryingSpice', TAG + 'CaughtWithSpice')
SPICE = TAG + 'Rev5CarryingSpice'
CAUGHT = TAG + 'Rev5CaughtWithSpice'
FLOW = TAG + 'CaughtOnInspection'
MODULE = f'Logic/{TAG}Inspection.logic.module.ainb'
FLOOR = 127.52830505
WARNING = TAG + 'InspectionWarning'
WARNED = TAG + 'InspectionWarningSeen'
# The library crossing, both approaches to the throne hall and the last
# stretch past the tea tables. Keep Kit and the pass handoff out of sight.
ROUTES = dict(
    Zali=((-39.1, -261.8), (-33.15, -261.55), (-36.45, -265.1)),
    Nima=((-12.7, -259.5), (-3.35, -261.55), (-10.85, -268.65)),
    Suri=((24.6, -265.6), (18.8, -261.65), (24.85, -258.65)),
    Vara=((51.85, -260.65), (43.85, -261.1), (43.65, -262.65)),
)
ROOM = dict(Zali='Library', Nima='West approach', Suri='Festive wing entrance', Vara='Ballroom')
# Only the two dinner guests also need a separate stationary actor.
ACTORS = {name: TAG + name + ('Patrolling' if name in ('Zali', 'Vara') else '') for name in ROUTES}
SIGHT_RANGE = 7.5
SIGHT_ANGLE = 94.
ALERT_RANGE = 10.
SIGHT_FRAMES = 72
SPEEDS = dict(Zali=1.18, Nima=1.38, Suri=1.26, Vara=1.12)
SECURITY_DONOR = 'Npc_Gerudo_001'
WALK_CLIP = (136, 'Def_Move_Walk')
WAIT_CLIP = (1655, 'Def_Normal_Talk_Wait')
FILTER = 'NpcCommon.QueryGetPerceptionPlayerInfo.module'
CARDS = {'SentBack': 'Princess! I saw that parcel. Take it back\nto the retiring room, please. Those are\nthe captain’s orders.'}


def pack(root, maps, tables, resource, raw, api, *, role, model, shape, stock_event, event_blob):
    from ainb import AINB
    from lake_talk import make_speaker
    from light_temple_echo import Graph
    import navi_balloon as navi

    donor_pack = api.zstool.Sarc(raw(f'Pack/Actor/{SECURITY_DONOR}.pack.zs'))
    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    generated = patrol.graph(ambient_actor=root)
    generated = talk.add_interaction(generated, stock_event)
    markers = {patrol.SPEED_SLOT: SPEEDS[role]}
    points = ROUTES[role]
    for i, point in enumerate((*points[1:], points[0])):
        markers.update(zip(patrol.TARGET_SLOTS[i], point, strict=True))
    for node in generated['Nodes']:
        for slots in node['Parameters']['Inputs'].values():
            for pin in slots:
                value = pin['Default Value']
                if isinstance(value, float) and value in markers:
                    pin['Default Value'] = markers[value]
                elif isinstance(value, (tuple, list)):
                    pin['Default Value'] = tuple(markers.get(component, component) for component in value)

    graph = Graph(generated, common)
    # Copy the game's perception queries but request sight only. Type 0
    # asks for every sense, which would let footsteps through a closed wall.
    sight = graph.native(FILTER, 'QueryPerceptionMakePerceiveDataList', PerceptionSenseType=1)
    player = graph.native(FILTER, 'QueryPerceptionFilterAffinity', PerceptionEmitAffinity=3, PerceiveDataList=sight)
    seen = graph.native(FILTER, 'QueryPerceptionGetPerceiveDataFromList', PerceiveDataList=player)
    no = graph.dummy()
    # The outer alert cone gives Zelda time to duck behind cover. Only
    # a current, unobstructed sighting in the inner cone can send her back.
    position = next(n for n in graph.nodes if n['Name'] == 'QueryPhysicsGetRigidBodyPosition')
    offset = graph.native('AISchedule.decideRoamTarget.module', 'QueryMathSubVector3f',
                          InputA=graph.player_position(), InputB=position)
    flat = graph.native('AISchedule.decideRoamTarget.module', 'QueryMathMakeXZVector3f', Vector=offset)
    distance = graph.native('AISchedule.action.ReflectFlyMove.module', 'QueryMathNormalizeVector', Vector3f=flat)
    close = graph.less_equal(distance, SIGHT_RANGE)
    caught = graph.select(close, graph.write(CAUGHT, True), no)
    confirm = graph.select(seen, caught, no)
    confirm = graph.select(graph.read(SPICE), confirm, no)
    confirm = graph.select(graph.native('Area.root', 'QueryIsPlayingMainEvent'), no, confirm)
    # Like the native Meg balloon, issue the warning only on entry. The
    # timer belongs to continuous sight, so breaking sight cancels it and
    # the next encounter (including the other patrol) gets a fresh warning.
    warn = graph.sequence(graph.write(navi.read_flag(navi.CASTLE_ALERT), False),
                          navi.ai_request(graph, navi.CASTLE_ALERT))
    observe = graph.sequence(graph.wait_frames(SIGHT_FRAMES), confirm, loop=True)
    suspect = graph.add('Element_SplitTiming', props={'Int': [talk.prop('ChildStateSyncPolicy', 0)]})
    suspect['Plugs'] = {'Child': [{'Node Index': n['Node Index'], 'Name': phase}
                                  for n, phase in ((warn, 'Enter'), (observe, 'Update'), (graph.dummy(), 'Leave'))]}
    watch = graph.select(seen, suspect, no)
    watch = graph.select(graph.read(SPICE), watch, no)
    watch = graph.select(graph.native('Area.root', 'QueryIsPlayingMainEvent'), no, watch)
    loop = graph.sequence(watch, graph.wait_frames(3), loop=True)
    generated['Nodes'][0]['Plugs']['Child'].append({'Name': '', 'Node Index': loop['Node Index']})

    ai_root = f'AI/{root}.root.ainb'
    binary = AINB.from_dict(generated).to_binary()
    alias = talk.flow_path(root)
    built = make_speaker(root, model, shape, 'Walk', {ai_root: binary, alias: event_blob},
                         tables, resource, raw, api, close_talk=True, tight_talk=True, talk_radius_scale=.53)
    # Both the stationary feast guest and the inspector use one event.
    del built[alias]
    path = f'Pack/Actor/{root}.pack.zs'
    archive = api.zstool.Sarc(built[path])
    files = {path: archive.read(path) for path in archive.names()}
    native = api.byml.loads(donor_pack.read(api.fmt.actor_path(SECURITY_DONOR)))['Components']
    perception = api.byml.loads(donor_pack.read(native['PerceptionReceiverRef'][1:]))
    eyes = dict(perception['CustomSightParam']['SecurityGuard'], DiscoverHorizontalRange=SIGHT_RANGE,
                DiscoverAngle=SIGHT_ANGLE, IsAlertEnabled=True, AlertHorizontalRange=ALERT_RANGE,
                AlertAngle=SIGHT_ANGLE, AlertVerticalRangeMin=-2.2, AlertVerticalRangeMax=1.5, IsTrackEnabled=False,
                IsTrackBone=False, IsTrackPosition=True, IsTrackRotation=True,
                TrackOffset=api.fmt.f3([0., 1.58, 0.]),
                DiscoverVerticalRangeMin=-2.2, DiscoverVerticalRangeMax=1.5)
    perception.update(UseHearing=False, UseSight=True, UseIntuition=False, UseSensor=False, UseTerror=False,
                      ForceSystemRange=ALERT_RANGE, SightParam=eyes, CustomSightParam={})
    ref = native['PerceptionReceiverRef'][1:].replace(SECURITY_DONOR, root)
    files[ref] = api.byml.dumps(perception)
    current = api.fmt.actor_path(root)
    actor = api.byml.loads(files[current])
    animation = actor['Components']['ASRef'][1:]
    private_as = f'AS/{root}.root.asb'
    # Kinematic patrols don't populate the stock BSA movement-state inputs.
    # Use the real forward walking and standing leaves, not its selectors.
    motion = idle.direct_clip(raw(animation + '.zs'), 'Walk', *WALK_CLIP)
    motion = idle.direct_clip(motion, 'Wait', *WAIT_CLIP)
    built[private_as + '.zs'] = motion
    resource.need(private_as, max(resource.get(animation), len(motion)) + 8192)
    actor['Components'].update(PerceptionReceiverRef='?' + ref, ASRef='?' + private_as)
    files[current] = api.byml.dumps(actor)
    controller = api.paths(root)['body_controller']
    body = api.byml.loads(files[controller])
    for unit in body['RigidBodyControllerUnitAry']:
        unit['IsSkipTrackingWhenNoHit'] = False
    files[controller] = api.byml.dumps(body)
    for entry in (ref, current, controller):
        resource.need(entry, len(files[entry]) + 8192)
    built[path] = api.zsmod.sarc_pack(files)
    resource.need(path, len(built[path]) + 65536)
    maps.update(built)


def catch(chart):
    from evfl.util import make_index
    import kings_second_helping as q

    pond_round.system_speaker(chart)
    event = travel.EventGraph(chart)
    # Keep the parcel and pass and reset only the catch.
    restart = q.castle_load(event, 'ReturnToTheBedroom', q.TIME3)
    restart = q.set_flag(event, 'ResetGuardAttention', CAUGHT, restart, value=False)
    return_if_spice = q.flag(event, 'StillCarryingTheParcel', SPICE, q.link(chart.events[0], restart),
                            q.set_flag(event, 'ClearStaleAttention', CAUGHT, value=False))
    chart.entry_points[0].main_event = make_index(q.flag(event, 'AnInspectorSawZelda', CAUGHT, return_if_spice))


def compile_assets(romfs, destination):
    from light_temple_finale import MapLogic
    import kings_second_helping as q

    talk.compile_assets(FLOW, destination, talk.message_file(FLOW), tuple(CARDS), configure=catch)
    warning = {'Warning': q.copy.ROOK_WARNING}
    talk.compile_assets(WARNING, destination, talk.message_file(WARNING),
                        tuple(q.spoken_labels(q.labels(warning), q.reply_slots(warning))),
                        configure=q.intro.configure_warning)
    graph = MapLogic(romfs, MODULE)
    graph.request(FLOW, graph.gate(graph.flag(CAUGHT), graph.flag(SPICE))[0])
    door = q.intro.exit_trigger(graph, romfs, WARNED, q.PREPARATION)
    _, clear = graph.gate(graph.flag(CAUGHT), graph.flag(q.STEW), either=True)
    graph.request(WARNING, graph.gate(door, clear)[0])
    graph.write(destination / Path(MODULE).name)


def install(static, used, srts, maps, resource, api):
    from pond_zora import add_presence
    import kings_second_helping_intro as intro

    request = cinema.request_actor(FLOW)
    obj = place(static, 'EventRequestActor', FLOW, [20., FLOOR, -263.], [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1].update(Name=request, Dynamic={'RequestEventName': talk.event_name(FLOW)})
    area = place(static, 'Area', WARNING + '/Exit', list(intro.THRESHOLD), [0.] * 3,
                 list(intro.TRIGGER_SIZE), used, srts, api)
    static['Actors'][-1]['Name'] = intro.AREA
    warning = place(static, 'EventRequestActor', WARNING, list(intro.THRESHOLD), [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1].update(Name=cinema.request_actor(WARNING),
                                Dynamic={'RequestEventName': talk.event_name(WARNING)})
    add_presence(static, MODULE, ((request, obj), (intro.AREA, area), (cinema.request_actor(WARNING), warning)),
                 used, maps, resource, api)
    return dict(obj, logic=MODULE, event=talk.event_name(FLOW), exit=area, warning=warning, routes=ROUTES)
