"""One introduction per location, even when several roads lead there."""
from pathlib import Path

import castle_royal_entry as castle
import character_talk as talk
import dusk_island as dusk
import field_scenes as fields

# The order here is also the append order in GameData, after both peaks.
SHOWN = {
    fields.SEA: 'MirageSea_Introduced',
    fields.DESERT: 'DesertProvince_Introduced',
    dusk.AREA: 'DuskIsland_Introduced',
    castle.AREA: 'HyruleCastle_Inside_Introduced',
}

# The map and title share translated labels. The castle's story days all
# use its original base location. Keep the two dream scenes independent.
ROUTES = {
    fields.SEA: ('MirageSea_FromShelter', 'MirageSea_FromRidge', 'MirageSea_FromLake'),
    fields.DESERT: ('DesertProvince_SouthernView', 'DesertProvince_ColossusView', 'DesertProvince_CarpetView'),
    dusk.AREA: ('DuskIsland_FirstLight',),
    castle.AREA: ('RoyalResidence_GrandHall', 'RoyalResidence_WestGallery'),
}
FLOWS = tuple(name for group in ROUTES.values() for name in group)
LOGIC = {event: f'Logic/{event}.logic.module.ainb' for event in FLOWS}
DONORS = {talk.event_name(event): 'DeathMountainCrater_Arrive' for event in FLOWS}

SHELTER, RIDGE, LAKE = ROUTES[fields.SEA]
SOUTH, NORTHWEST, CARPET = ROUTES[fields.DESERT]
COVE, = ROUTES[dusk.AREA]
HALL, GALLERY = ROUTES[castle.AREA]

# 60 fps. Five seconds below the surface and five above, including the
# opening settle and one second to hold the final composition.
SETTLE, MOVE, HOLD = 18, 180, 210
SEA_VIEW, SEA_HOLD = 300, 60
VILLAGE = (([-224., 103.5, 34.], [-220., 94., 13.], 59.),
           ([-219.5, 97.4, 23.], [-218.5, 95.3, 11.], 57.))

# One right turn from the library into the west passage. Ease past the
# opening post, then let the twin thrones settle in the centre of frame.
CASTLE_STEP = 16
CASTLE_SAMPLES = 3
CASTLE_TRACK = (
    ([-20.85, 130.3, -254.85], [-23.55, 129.5, -263.45], 68.0),
    ([-20.60, 130.3, -255.05], [-21.55, 129.5, -264.05], 68.0),
    ([-19.90, 130.2, -255.55], [-17.15, 129.5, -264.05], 67.5),
    ([-18.70, 130.1, -256.15], [-12.30, 129.6, -262.30], 66.0),
    ([-17.05, 130.0, -256.70], [-8.85, 129.7, -260.20], 64.5),
    ([-15.20, 129.95, -257.20], [-6.65, 129.7, -259.90], 63.0),
    ([-13.20, 129.9, -258.35], [-3.45, 129.7, -261.15], 61.5),
    ([-11.15, 129.9, -260.05], [2.50, 129.7, -263.15], 60.0),
    ([-9.25, 129.9, -261.80], [11.00, 129.7, -265.45], 59.0),
    ([-8.35, 129.9, -262.70], [16.90, 129.7, -266.50], 58.5),
)
CASTLE_HOLD = 66


def castle_moves(track):
    """Sample a Catmull-Rom path. Linear playback avoids braking at every mark."""
    def sample(a, b, c, d, t):
        return b + .5*t*((c-a) + t*((2*a-5*b+4*c-d) + t*(3*(b-c)+d-a)))

    # Mirror the adjacent controls for zero initial and final speed.
    points = [track[1], *track, track[-2]]
    for i in range(len(track)-1):
        segment = points[i:i+4]
        for j in range(1, CASTLE_SAMPLES + 1):
            t = j / CASTLE_SAMPLES
            pose = [sample(*values, t) for values in
                    zip(*(eye + target + [fov] for eye, target, fov in segment))]
            yield pose[:3], pose[3:6], pose[6]


SHOTS = {
    # Sweep in from open water on the arrival side of the wreck.
    SHELTER: (([46., 114., 49.], [61., 110., 10.], 57.),
              ([65., 112., 54.], [79., 116., 25.], 55.)),
    RIDGE: (([113., 115., 3.], [98., 110., 42.], 57.),
            ([94., 112., -4.], [79., 116., 25.], 55.)),
    LAKE: (([83., 114., 64.], [58., 110., 32.], 57.),
           ([68., 112., 54.], [79., 116., 25.], 55.)),
    # Pull back and level out between the broken crown and the pillar ring.
    SOUTH: (([-75., 166., 167.], [-54., 124., 2.], 52.),
            ([-81., 143., 211.], [-54., 131., 2.], 54.)),
    NORTHWEST: (([-72., 168., -170.], [-45., 123., -3.], 52.),
                ([-80., 144., -214.], [-45., 131., -3.], 54.)),
    CARPET: (([-38., 165., 170.], [-33., 124., 2.], 52.),
             ([-39., 142., 214.], [-33., 131., 2.], 54.)),
    # Rise over the jetty and look down the avenue of palms.
    COVE: (([-9., 136., 95.], [-10., 125., 52.], 53.),
           ([-3., 141., 92.], [-8., 131., 49.], 51.)),
    **dict.fromkeys(ROUTES[castle.AREA], CASTLE_TRACK),
}

# Each pair gives the Area's bottom centre and native scale.
# Keep the tent, the scripted porch mark and the whole 4.6 m shade radius
# outside the shelter triggers. The west side also catches a leap
# towards the stern. Avoid both the race and the sleeping player's return.
ZONES = {
    SHELTER: (((16., 101., -71.5), (21., 13., 8.)),
              ((4., 101., -87.), (5.5, 13., 22.)),
              ((28., 101., -87.), (5.5, 13., 22.)),
              ((16., 101., -60.5), (22., 13., 15.))),
    RIDGE: (((25.5, 103., -164.), (15., 16., 12.)),),
    LAKE: (((-116., 105., 175.), (15., 17., 14.)),),
    SOUTH: (((6., 98., 249.), (19., 19., 16.)),),
    NORTHWEST: (((-156., 101., -361.), (11., 15., 6.5)),),
    CARPET: (((166., 107., -75.), (16., 16., 15.)),),
    # Keep clear of the return trip at Z 91.2 and the beach at Z 82.
    COVE: (((-14., 102., 86.), (7., 9., 3.)),),
    HALL: (((-6., 127., -266.), (14., 4., 12.)),
           ((-10., 127., -239.), (5., 4., 11.))),
    # Rook's bedroom event finishes at X -60.20. Leave the rotunda and
    # its conversations untouched, and open the title in the next hall.
    GALLERY: (((-42., 127., -261.5), (8., 4., 12.)),),
}


def sequence(graph, shots, flag, label, move, *, sea=False):
    from light_temple import set_flag, wait
    from light_temple_realm import camera_params

    def shot(name, pose, frames, after, *, linear=False):
        eye, target, fov = pose
        params = camera_params('', eye, target, frames, fov)
        params.update(PosVectorSetType=0, AtVectorSetType=0, CameraCollisionMode=0,
                      EnableCameraAlpha=False, IsLinearMove=linear)
        return graph.action(name, 'EventCamera', 'EventMoveToTargetPosCamera', params, after)

    start, finish = shots[0], shots[-1]
    restore = graph.action('ReturnToTrail', 'EventCamera', 'EventMoveCameraToSavePoint',
                           dict(IsWaitEnd=True, MoveFrame=0, CollisionInterpolateSkip=True,
                                ReviseMode=0, IsRestoreDoF=True))
    release = graph.action('ReleaseTitle', 'UISystemActor', 'EventTriggerSetIsOpenLocationInEvent',
                           {'IsOpenLocation': False}, restore)
    close = graph.action('CloseTitle', 'UISystemActor', 'EventTriggerForceCloseLocationIfNecessary',
                         {}, release)
    gallery = len(shots) > 2
    # Ash Peak uses this same bit to light its vent during the closing hold.
    if sea:
        # This bit also enables the tent's radial palette. Keep it off
        # until the very last frame of the sweep and hold.
        remember = wait(graph, 'HoldView', SEA_HOLD, set_flag(graph, 'RememberVisit', flag, True, close))
    else:
        hold = CASTLE_HOLD if gallery else HOLD
        remember = set_flag(graph, 'RememberVisit', flag, True, wait(graph, 'HoldView', hold, close))
    if gallery:
        pan = remember
        for i, pose in reversed(list(enumerate(castle_moves(shots)))):
            pan = shot(f'Gallery{i}', pose, CASTLE_STEP, pan, linear=True)
    elif sea:
        sweep = shot(move, finish, SEA_VIEW - SEA_HOLD, remember)
        cut = shot('Reframe', start, 0, sweep)
        start, first_end = VILLAGE
        pan = shot('FirstView', first_end, SEA_VIEW - SETTLE, cut)
    else:
        pan = shot(move, finish, MOVE, remember)
    title = graph.action('AreaTitle', 'UISystemActor', 'EventTriggerOpenLocationUI',
                         {'LocationName': label}, pan)
    establish = shot('Establish', start, 0, wait(graph, 'Settle', SETTLE, title))
    clear = graph.action('ClearPreviousTitle', 'UISystemActor', 'EventTriggerForceCloseLocationIfNecessary',
                         {}, establish)
    saved = graph.action('SaveView', 'EventCamera', 'EventTriggerCameraSavePoint', {}, clear)
    # An arrival event can own the camera while the player enters a zone.
    # Check again when a queued request actually starts.
    return graph.switch('AlreadyIntroduced', 'GameDataActor', 'EventQueryIsGameDataBool',
                        {1: saved}, {'GameDataName': flag, 'Index': -1})


def configure(chart, *, scene, event):
    from evfl.util import make_index
    from waystone_travel import EventGraph
    chart.events.clear()
    label = fields.label(scene) if scene in fields.FIELD_ALIASES else scene
    entry = sequence(EventGraph(chart), SHOTS[event], SHOWN[scene], label, 'Pan',
                     sea=scene == fields.SEA)
    chart.entry_points[0].main_event = make_index(entry)
    chart.actors.pop(0)


def compile_assets(romfs, destination):
    from functools import partial
    from fortress_visit import bind_bool
    import kings_second_helping_dreams as sensors
    import sky_course

    for scene, events in ROUTES.items():
        for event in events:
            talk.compile_assets(event, destination, talk.message_file(event), ('Unused',),
                                configure=partial(configure, scene=scene, event=event))
            logic = sensors.map_logic(romfs, LOGIC[event])
            inside = [sensors.threshold(logic, f'View{i}') for i in range(len(ZONES[event]))]
            blocked = [logic.flag(SHOWN[scene])]
            if scene == fields.SEA:
                blocked.append(logic.flag(sky_course.ACTIVE))
            ready = logic.gate(logic.gate(*inside, either=True)[0], logic.gate(*blocked, either=True)[1])[0]
            # Require both a settled contact and a live one. Never fire a
            # stale request after leaving the view or starting the race.
            request = logic.node('ActorLogicEventRequestActor', 'Reveal')
            bind_bool(request, 'EventRequestTrigger', logic.gate(ready, logic.delay(ready, 6))[0])
            logic.write(destination / Path(LOGIC[event]).name)


def framed_titles(maps, locations, resource, api):
    """Use the first-visit layout without changing map categories or labels."""
    from community_hall import LOCATION_INFO

    original = maps[LOCATION_INFO]
    rows = api.byml.loads(original)
    index = {row['__RowId']: row for row in rows}
    tree = index['Work/Location/InsideTheDekuTree.game__location__Location.gyml']
    for location in locations:
        for key in ('DisplayType', 'IsShowLocationUIFirstTimeInDemo'):
            index[location][key] = tree[key]
    maps[LOCATION_INFO] = api.byml.dumps(rows)
    resource.need(LOCATION_INFO, resource.get(LOCATION_INFO) + len(maps[LOCATION_INFO]) - len(original))


def install(lake, resource, scene_path, api):
    from farore_well import identity
    from lake_details import place
    from pond_zora import add_presence
    import inside_hyrule_castle as inside

    maps = lake['maps']
    for event in FLOWS:
        path = talk.flow_path(event)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)

    names = {fields.SEA: 'flooded_wasteland', fields.DESERT: 'nowhere',
             dusk.AREA: 'dusk_island', castle.AREA: 'inside_hyrule_castle'}
    sites = ('snow_mountain', 'burnt_mountain', *names.values())
    framed_titles(maps, [lake['report'][key]['location']['location'] for key in sites], resource, api)
    for base, events in ROUTES.items():
        report = lake['report'][names[base]]
        versions = inside.AREAS if base == castle.AREA else (base,)
        intro = dict(flag=SHOWN[base], location=report['location']['label'], routes={})
        for scene in versions:
            path = scene_path(scene, 'Static')
            static = api.byml.loads(maps[path])
            ids = identity((static, api.byml.loads(maps[scene_path(scene, 'Dynamic')])))

            def live(kind, key, position, size):
                placed = place(static, kind, key, list(position), [0.] * 3, list(size), *ids, api)
                static['Actors'][-1].pop('Bakeable')
                return placed

            routes = {}
            for event in events:
                zones = [(f'View{i}', live('Area', f'{event}/View{i}', pos, size))
                         for i, (pos, size) in enumerate(ZONES[event])]
                request = live('EventRequestActor', event + '/Reveal', ZONES[event][0][0], (1.,) * 3)
                static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
                add_presence(static, LOGIC[event], [*zones, ('Reveal', request)], ids[0], maps, resource, api)
                routes[event] = dict(logic=LOGIC[event], sensors=[zone['hash'] for _, zone in zones],
                                     request=request['hash'])
            intro['routes'][scene] = routes
            maps[path] = api.byml.dumps(static)
        report['intro'] = intro


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--romfs', type=Path, required=True)
    compile_assets(parser.parse_args().romfs, talk.ASSETS)
