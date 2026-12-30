"""One native field title per season, with cameras in Duality Peak coordinates."""
from functools import partial
from pathlib import Path
import math

import character_talk as talk
import field_scenes as fields

SNOW = 'SnowMountain_FirstAscent'
ASH = 'BurntMountain_FirstAscent'
SUMMIT = 'BurntMountain_FirstDescent'
WALKS = {fields.SNOW: SNOW, fields.ASH: ASH}
FLOWS = (SNOW, ASH, SUMMIT)
# A title can be seen during a map lookup or a previous beta. Neither
# should consume a camera sequence. Both Ash entrances share one bit.
SHOWN = {fields.SNOW: 'SnowMountain_Introduced', fields.ASH: 'BurntMountain_Introduced'}
LOGIC = {scene: f'Logic/{event}.logic.module.ainb' for scene, event in WALKS.items()}
# A player-relative loading centre and no pre-recorded camera or movie.
DONORS = {talk.event_name(event): 'DeathMountainCrater_Arrive' for event in FLOWS}

# Start at the upper lava pool. Look along the fissures down the long
# eastbound descent, well before the bend into the village pass.
FIRE_SLOPE = (([-62., 168., -32.5], [-53.6, 156.5, -33.4], 58.),
              ([-39., 164., -43.], [0., 135., -36.], 56.))
SHOTS = {
    SNOW: (([-31., 68.4, 118.5], [-27., 70.8, 103.3], 52.),
           ([-26., 87.5, 106.], [-22.3, 96., 91.], 50.)),
    SUMMIT: FIRE_SLOPE,
    ASH: FIRE_SLOPE,
}
# The two player-side vents still ignite on the first visit.
VENTS = {SUMMIT: (22., -99.), ASH: (-28.54, 107.36)}


def sequence(graph, event):
    import area_intro
    scene = fields.SNOW if event == SNOW else fields.ASH
    move = 'LiftToSummit' if event == SNOW else 'FollowFissures'
    return area_intro.sequence(graph, SHOTS[event], SHOWN[scene], fields.label(scene), move)


def configure(chart, *, event):
    from evfl.util import make_index
    from waystone_travel import EventGraph
    chart.events.clear()
    chart.entry_points[0].main_event = make_index(sequence(EventGraph(chart), event))
    chart.actors.pop(0)


def compile_assets(romfs, destination):
    from fortress_visit import bind_bool
    import kings_second_helping_dreams as sensors

    for scene, event in WALKS.items():
        talk.compile_assets(event, destination, talk.message_file(event), ('Unused',),
                            configure=partial(configure, event=event))
        logic = sensors.map_logic(romfs, LOGIC[scene])
        entered = sensors.threshold(logic, 'BeyondArch')
        unseen = logic.gate(logic.flag(SHOWN[scene]), either=True)[1]
        request = logic.node('ActorLogicEventRequestActor', 'Reveal')
        bind_bool(request, 'EventRequestTrigger', logic.gate(entered, unseen)[0])
        logic.write(destination / Path(LOGIC[scene]).name)


def place_intro(scene, static, ids, maps, resource, api):
    from lake_details import place
    from pedestal_quest import presence
    import mountain_trails
    import pond_zora

    # End the walk-in volume short of the arch at Z 124.1. The shelf
    # starts at Y 62 and the crown of the arch is well above the sensor.
    event = WALKS[scene]
    turn = [0.] * 3
    sensor = place(static, 'Area', event + '/BeyondArch', [-30., 61.6, 119.5],
                   turn, [10., 3.2, 4.], *ids, api)
    static['Actors'][-1].pop('Bakeable')
    request = place(static, 'EventRequestActor', event + '/Reveal', [-30., 63., 119.5],
                    turn, [1.] * 3, *ids, api)
    static['Actors'][-1].pop('Bakeable')
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
    pond_zora.add_presence(static, LOGIC[scene], [('BeyondArch', sensor), ('Reveal', request)],
                           ids[0], maps, resource, api)
    result = dict(event=event, flag=SHOWN[scene], location=fields.label(scene),
                  sensor=sensor, request=request, logic=LOGIC[scene])
    if scene == fields.ASH:
        result.update(summit_event=SUMMIT, vents={})
        for shot, point in VENTS.items():
            vent, = (a for a in static['Actors'] if a['Gyaml'] == mountain_trails.FLAME
                     and math.dist(a['Translate'][::2], point) < .02)
            vent['Presence'] = presence(SHOWN[scene])
            result['vents'][shot] = int(vent['Hash'])
    return result
