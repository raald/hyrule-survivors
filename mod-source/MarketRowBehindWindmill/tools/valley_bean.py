"""Lake crossing sensor and legacy Gerudo Valley arrival positions."""
from pathlib import Path
import math

import fortress_visit
import pedestal_quest as quest

LEAF = 'GerudoValley_HeadwaterBean'
DEPART = 'GerudoValley_ToMirageSea'
RETURN = 'HeadwaterCliff'
LOGIC = f'Logic/{DEPART}.logic.module.ainb'
WALL = 'FldObj_AirWall_Player'
WALL_IDS = {quest.CHILD_VALLEY: 16974726261754708080, quest.ADULT_VALLEY: 7496567565178582293}


def departure(chart, *, start):
    from evfl.util import make_index
    import flooded_wasteland as sea

    chart.events.clear()
    graph = sea.travel.EventGraph(chart)
    load = sea.morning_trip(graph, 'Upstream', sea.AREA, start)
    fade = graph.action('UpstreamFade', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}, load)
    chart.entry_points[0].main_event = make_index(fade)
    chart.actors.pop(0)


def compile_assets(romfs, destination):
    import kings_second_helping_dreams as sensors

    # Lake Hylia still uses this sensor with its own event request.
    logic = sensors.map_logic(romfs, LOGIC)
    hit = sensors.threshold(logic, 'Waterfall')
    request = logic.node('ActorLogicEventRequestActor', 'Crossing')
    fortress_visit.bind_bool(request, 'EventRequestTrigger', hit)
    logic.write(destination / Path(LOGIC).name)


def legacy_starts(village, lake, starts, scene_path, api):
    # Keep save-compatible return markers without a ride or a crossing
    # trigger in either era. All new sea returns go to Lake Hylia.
    from farore_well import place_start

    maps = lake['maps']
    markers = {}
    for area in WALL_IDS:
        path = scene_path(area, 'Static')
        static = api.byml.loads(maps[path])
        dynamic_path = scene_path(area, 'Dynamic')
        dynamic = api.byml.loads(maps[dynamic_path])
        markers[area] = place_start(starts[area], RETURN, area + '/FromSea', static, dynamic,
                                    [16.75, 98.35, -5.45], [0., -math.pi / 2, 0.], api)
        for key, scene in ((path, static), (dynamic_path, dynamic)):
            maps[key] = api.byml.dumps(scene)
            if key in village['maps']:
                village['maps'][key] = maps[key]
    return markers
