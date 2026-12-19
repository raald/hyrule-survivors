"""Three private copies of the fitted castle, between the four waking days."""
from copy import deepcopy
from dataclasses import dataclass
import math
from pathlib import Path

import castle_bedroom as bedroom
import character_talk as talk
from fortress_visit import bind_bool
from lake_details import place
import light_temple_encounters as enemies
import light_temple_realm_story as cinema
import outfit_state as outfit
import pond_round
import waystone_travel as travel

TAG = 'HyruleCastle_KingsSecondHelping_'
STAGES = ('Skeletons', 'Redeads', 'Memory')
AREAS = {stage: 'LightAges_RoyalResidence_Dream' + stage for stage in STAGES}
BY_DAY = dict(zip('BCD', STAGES, strict=True))
LABELS = dict(zip(AREAS.values(), ('Nightmare · The Rattle', 'Nightmare · The Silence', 'The Empty Castle'), strict=True))
NIGHT_STEPS = {stage: 'CastleDream' + stage for stage in STAGES}
FIND_KITCHEN = 'CastleDreamFindKitchen'


def journal_entries(visit):
    from textwrap import fill

    stage = BY_DAY[visit]
    title = LABELS[AREAS[stage]]
    objective, details = {
        'Skeletons': ('Silence the rattling bones.',
                      'Search the castle rooms and both covered walks beside the courtyard.'),
        'Redeads': ('Clear the castle of ReDeads.',
                    'The dead are watching from the halls, the side rooms and both covered walks by the courtyard.'),
        'Memory': ('Recall the people of the castle.',
                   'Visit each room, both galleries and the courtyard. The kitchen opens after the other memories.'),
    }[stage]
    yield NIGHT_STEPS[stage], objective, title + '\n' + fill(details, 44)
    if stage == 'Memory':
        yield FIND_KITCHEN, 'Return to the kitchen.', title + '\n' + fill(
            'The passage through the storeroom is open. One last memory waits by Toma’s cauldron.', 44)


ARRIVE = TAG + 'DreamArrival'
SKELETON_ARRIVE = TAG + 'SkeletonsArrival'
WAKE_ARRIVAL = TAG + 'DreamWakeArrival'
END = {stage: TAG + 'DreamEnd' + stage for stage in STAGES}
STALCHILD = enemies.STALCHILD_ACTOR
REDEAD = 'Enemy_ReDead'
NEXT_ACTOR = dict(Skeletons=STALCHILD, Redeads=REDEAD)
REDEAD_DONOR = REDEAD
REDEAD_SCENE = 'Banc/ShadowTemple/ShadowTemple_Static.bcett.byml.zs'
REDEAD_HASH = 8263563686320747770
COMBAT_ACTIVE = TAG + 'DreamLightArmed'
COMBAT_REVEAL = TAG + 'DreamThroneLightVisible'
COMBAT_START = TAG + 'StormBedroom'
THREEFOLD_LIGHT = 3
NO_BATTLE_MUSIC = 'Work/Component/BattlePresentationParam/EnemyNoBattleBgm.game__component__BattlePresentationParam.gyml'
BATTLE_OVERRIDE = 'BattlePresentation_OverriteBattlePresentation'
RAIN_COVER = 'IndoorAreaBox'
RAIN_CAMERA_COVER = 'IndoorAreaOutCameraBox'
WORLD = 'WorldMgr/WorldParam/' + TAG + 'Dream.game__wm__WorldParam.bgyml'
PALETTE = 'WorldMgr/ResEnvPaletteTimeTable/' + TAG + 'Dream.game__wm__ResEnvPaletteTimeTable.bgyml'
FOG_ACTOR = 'VolumeFogArea'
FOG_NAME = TAG + 'StormFloorMist'
FOG_PATH = f'System/GameGraphics/VolumeFogAreaParam/{FOG_NAME}.game__gfx__VolumeFogAreaParam.bgyml'
FOG_DONOR = FOG_PATH.replace(FOG_NAME, 'KokiriForest_WetArea_01')
FLOOR = 127.52830505
FLASH = 'WakeLight'
WHITE = 1
THRONE_LIGHT = (13.16, FLOOR - .65, -266.48)
THRONE_MARK = (8.36, FLOOR + .055, -267.05)
THRONE_WIDE = (7.68, FLOOR + 2.74, -263.7)
THRONE_DETAIL = (9.52, FLOOR + 2.04, -264.9)
THRONE_FOCUS = (14.1, FLOOR + 1.22, -266.47)
# Areas are centered on walkable paths, not furniture. X/Zs are the same in
# the day and dream versions. The last room is downstream of the real fence.
@dataclass(frozen=True)
class Room:
    gate: tuple
    size: tuple
    eye: tuple
    drift: tuple
    focus: tuple
    pages: tuple
    fighters: tuple

ROOMS = {
    'Bedroom': Room((-65.5, -261.75), (5.5, 5.2), (-65.1, -258.65), (-66.8, -258.9), (-67.65, -263.40), (
        'Before I could read, I knew how to be quiet. My tutors sent me here between lessons. They thought I was asleep.',
        'Sometimes I stayed very still, just to see how long they’d let me be nobody.'), ((-65.4, -261.16), (-63.6, -262.23))),
    'WestArmory': Room((-55.3, -261.35), (7.5, 5.3), (-50.8, -259.05), (-52.15, -258.4), (-57.3, -264.75), (
        'The captain let me hold a shield once. I was so small that he had to lift it off me.',
        'Years later, I watched a boy about that size pick one up off a dead soldier. I couldn’t think of anything to tell him.'), ((-57.8, -260.25), (-53.1, -262.1))),
    'Library': Room((-33.2, -268.50), (9.1, 5.9), (-36.4, -268.72), (-34.25, -268.8), (-25.5, -272.25), (
        'My tutor made me copy the names of all the kings of Hyrule. Eda used to slip a book about horses under the one I was copying.',
        'The night we fled, I rode with Impa. All the way through Hyrule Field, I kept thinking I’d never given that book back.'), ((-34.45, -269.1), (-29.45, -268.05), (-20.65, -265.75))),
    'WestGallery': Room((-28.65, -259.85), (8.2, 4.), (-32, -259.0), (-29.9, -260.1), (-23.45, -262.4), (
        'Find the stones. Open the door. I made it sound so simple. He believed every word.',
        'I never once asked him if he was frightened.'), ((-36.6, -261.33), (-22.65, -259.25))),
    'Entrance': Room((-6.6, -268.0), (7.5, 5.), (-8.2, -265.2), (-6.5, -264.8), (-11.55, -273.6), (
        'One winter a woman waited at this door till dark. I remember her boots. She had wrapped one in cloth to keep the snow out.',
        'I walked past her three times. Someone had told me there was a proper order for hearing petitions.'), ((-11.7, -267.45), (-5.85, -270.3))),
    'Throne': Room((10.4, -266.15), (6.6, 5.4), (7.45, -264.9), (8.5, -263.85), (15.25, -266.4), (
        'I wanted my father to believe me. When he didn’t, I stopped telling him what I was doing.',
        'Link opened the Door of Time because I asked him to. I had seven years to think of who else I could have asked for help.'), ((5.1, -269.7), (10.55, -264.9), (12.55, -268.1))),
    'Courtyard': Room((5.1, -247.5), (11.4, 9.0), (9.1, -248.4), (10.55, -246.8), (5.08, -242.9), (
        'Kit’s little sister could do the drawbridge chains perfectly. He’d stand there with his arms out, and lower them for her to cross.',
        'The day the castle fell I heard her doing it in the street. She kept stopping to listen for him.',
        'I stayed with her until dark.'), ((1.85, -248.55), (6.9, -247.3), (10.2, -247.9))),
    'EastGallery': Room((36.9, -260.9), (10.0, 4.0), (33.4, -259.65), (35.2, -260.5), (41.3, -263.4), (
        'Two short notes and a long one. Father always went flat on the last note when he called his mare.',
        'Seven years later, a man whistled like that in Kakariko. I ran the length of the village to see his face.'), ((31.15, -260.7), (38.2, -261.25), (47.5, -260.1))),
    'Ballroom': Room((40.2, -269.55), (11.8, 2.45), (43.15, -268.75), (42.68, -269.35), (35.2, -271.55), (
        'Bram always forgot to count himself. I’d point to the empty chair and he’d make a great show of being surprised.',
        'At the first supper in Kakariko, Mae laid a place for him. She left it there all winter.'), ((32.9, -269.65), (41.65, -268.87))),
    # Retain this identifier for the existing saved memory and defeat flags.
    'EastArmory': Room((61.5, -261.5), (7.4, 5.2), (60.05, -259.9), (61.8, -259.23), (65.2, -263.4), (
        'They stored winter blankets in here. I used to hide in a pile of them when I was meant to be at my lessons.',
        'Years later we had three for a whole room of people. I gave mine away and lay awake trying to remember what warm felt like.'), ((59.9, -261.2), (64.8, -262.3))),
    'Stores': Room((70.55, -261.35), (3.25, 3.6), (68.5, -260.82), (69.4, -261.12), (71.45, -263.3), (
        'Toma used to leave two biscuits out to cool. One for me to steal and one for him to catch me stealing.',
        'He knew. Of course he knew.'), ((68.0, -261.6), (70.85, -261.0))),
    'Kitchen': Room((75.95, -261.45), (4.4, 4.4), (74.55, -259.6), (75.75, -259.13), (77.9, -261.6), (
        'Last time, I sent Link. I can still see him waiting for me to tell him where to go.',
        'No one is asking me to do this. No one will tell me I did right.',
        'Somewhere in town a little girl is waiting for Kit to come home. This time he will.',
        'Tomorrow I’ll set a place for Ganondorf. I’ll be there when he eats.'), ((74.25, -261.0), (76.3, -263.35))),
}
MEMORIES = {name: TAG + 'Memory' + name for name in ROOMS}
MEMORY_FLAGS = {name: TAG + 'Heard' + name for name in ROOMS}
OPEN = TAG + 'MemoryKitchenOpen'
BEFORE_KITCHEN = tuple(key for room, key in MEMORY_FLAGS.items() if room != 'Kitchen')
# Keep the original numbered placements and save slots. New marks extend the
# fights into the alcoves and are activated by entering their own rooms.
ORIGINAL_SKELETONS = tuple((room, n, xz) for room, spec in ROOMS.items()
                           for n, xz in enumerate(spec.fighters, 1))
EXTRA_MARKS = {
    'Bedroom': ((-64.5, -259.8),),
    'WestArmory': ((-55.7, -257.65), (-51.4, -261.6)),
    'Library': ((-34.85, -272.35), (-26.9, -273.1)),
    'WestGallery': ((-32.0, -258.0), (-19.4, -259.8)),
    'Entrance': ((-9.2, -271.1), (-2.2, -267.5)),
    'Throne': ((7.25, -269.1), (12.7, -261.6)),
    'EastGallery': ((34.6, -259.0), (50.0, -258.8)),
    'Ballroom': ((33.65, -274.55), (44.0, -274.0)),
    'EastArmory': ((58.5, -260.6), (61.8, -264.5)),
    'Stores': ((70.7, -259.1),),
    'Kitchen': ((75.1, -259.4),),
    'SouthLibrary': ((-33.8, -253.9), (-28.0, -253.8)),
    'SouthBallroom': ((34.0, -252.2), (42.5, -252.4)),
    'WestAlcove': ((-14.8, -271.1), (-14.4, -272.8)),
    'EastAlcove': ((24.65, -270.9), (24.65, -272.7)),
}
SIDE_GATES = {
    'SouthLibrary': ((-30.5, -252.7), (10.4, 4.8)),
    'SouthBallroom': ((38., -252.15), (10.4, 5.1)),
    'WestAlcove': ((-14.4, -270.9), (3.8, 4.4)),
    'EastAlcove': ((24.6, -270.9), (3.8, 4.4)),
}
WAVE_GATES = {room: (spec.gate, spec.size) for room, spec in ROOMS.items()} | SIDE_GATES
# The labels belong to the save, not the room. Keep every previously
# shipped defeat ID even when its fighter moves to the public side.
def fit_marks(groups):
    return {binding: (lane, position) for lane, entries in groups.items() for binding, position in entries}


# The old mark at (-55.55, -255.83) was inside the south statue on both
# nights. Use the open strip between the planning table and the other wave.
ARMORY_AISLE = (-55.3, -261.1)
RELOCATED_SKELETONS = fit_marks({
    'Throne': (
        ('Throne5', (6.85, -263.3)), ('Ballroom1', (3.15, -265.8)), ('Ballroom2', (9.5, -267.5)),
        ('Entrance1', (-7.3, -269.1)), ('Entrance2', (-3.9, -268.7)), ('Entrance3', (-1.3, -267.03)),
        ('Entrance4', (1.05, -269.35)), ('Courtyard2', (1.8, -262.7)), ('Courtyard3', (-2.44, -263.37)),
    ),
    'WestArmory': (
        ('WestArmory3', (-55.95, -257.22)),
        ('EastArmory1', (-58.15, -262.95)), ('EastArmory2', (-55.6, -263.3)),
        ('EastArmory3', (-53.02, -264.25)), ('EastArmory4', ARMORY_AISLE),
    ),
    'Library': (
        # One ambush across the through aisle. Keep the two open ends
        # of the stacks, but no isolated fighters behind cases or pots.
        ('Library1', (-34.4, -264.4)), ('Library2', (-28.45, -264.0)),
        ('Library4', (-39.25, -259.95)), ('Library5', (-26.9, -259.4)),
        ('Ballroom3', (-36.6, -265.1)), ('Ballroom4', (-37.45, -263.2)),
        ('Courtyard1', (-20.25, -261.6)), ('SouthLibrary1', (-34.9, -259.1)),
        ('SouthLibrary2', (-23.3, -258.8)),
    ),
    'WestGallery': (
        ('WestGallery1', (-9.45, -253.65)), ('WestGallery2', (-9.92, -251.4)),
        ('WestGallery3', (-10.0, -249.2)), ('WestGallery4', (-10.15, -247)),
        ('SouthBallroom1', (-9.38, -245.1)), ('SouthBallroom2', (-9.85, -243.27)),
        ('WestAlcove1', (-10.03, -241.36)), ('WestAlcove2', (-10.15, -239.46)),
        ('Stores1', (-10.0, -237.9)), ('Stores2', (-10.0, -236.1)), ('Stores3', (-9.6, -234.4)),
    ),
    'EastGallery': (
        ('EastGallery1', (19.65, -253.55)), ('EastGallery2', (20.13, -251.23)),
        ('EastGallery3', (19.55, -249.05)), ('EastGallery4', (20.4, -247.18)),
        ('EastGallery5', (19.7, -245.28)), ('EastAlcove1', (20.36, -243.27)),
        ('EastAlcove2', (19.55, -241.22)), ('Kitchen1', (20.01, -239.44)),
        ('Kitchen2', (19.48, -237.55)), ('Kitchen3', (20., -235.1)),
    ),
})
# Keep the save bindings and lane timing independent of the formations.
REDEAD_LINES = {
    'WestArmory': (
        ('Reinforcement1', ARMORY_AISLE), ('WestArmory1', (-57.8, -260.25)),
        ('Reinforcement2', (-58.15, -262.95)), ('EastArmory1', (-55.6, -263.3)),
        ('Reinforcement3', (-53.02, -264.25)), ('Stores1', (-51.4, -261.6)),
    ),
    'Library': (
        ('Reinforcement4', (-36.6, -265.1)), ('Library1', (-34.45, -268.70)),
        ('Reinforcement5', (-33.0, -267.0)), ('Courtyard1', (-33.0, -272.25)),
    ),
    'SouthLibrary': (('Kitchen1', (-26.48, -250.78)), ('Reinforcement6', (-24.13, -251.30))),
    'Throne': (
        ('Entrance1', (-3.9, -268.7)), ('Reinforcement7', (.75, -269.5)),
        ('Reinforcement8', (1.6, -265.1)), ('Throne1', (5.5, -269.1)),
        ('Reinforcement9', (6.85, -263.3)), ('Throne2', (10.55, -264.9)),
    ),
    'WestGallery': (
        ('WestGallery1', (-9.24, -252.7)), ('Reinforcement10', (-10.68, -249.81)),
        ('Reinforcement11', (-9.4, -247.43)), ('Bedroom1', (-9.36, -244.1)),
        ('Reinforcement12', (-10.25, -241.36)), ('Courtyard2', (-9.5, -237.81)),
    ),
    'EastGallery': (
        ('EastGallery1', (19.38, -252.6)), ('Reinforcement13', (20.55, -249.05)),
        ('EastGallery2', (19.44, -246.35)), ('Reinforcement14', (20.36, -243.27)),
        ('Reinforcement15', (19.25, -240.38)), ('Ballroom1', (20.38, -237.34)),
    ),
}
REDEAD_MARKS = fit_marks(REDEAD_LINES)
REDEAD_AIMS = {}
for lane, line in REDEAD_LINES.items():
    # Pairs in the small rooms. In open space each triangle watches the
    # next fighter, with the far triangle facing the other way down the hall.
    size = 3 if lane in ('Throne', 'WestGallery', 'EastGallery') else 2
    for offset in range(0, len(line), size):
        group = [name for name, _ in line[offset:offset + size]]
        if offset:
            group.reverse()
        REDEAD_AIMS.update(zip(group, group[1:] + group[:1], strict=True))
ORIGINAL_REDEADS = tuple((room, n, xz) for room, spec in ROOMS.items()
                         for n, xz in enumerate(spec.fighters[:2 if room in ('Throne', 'Courtyard', 'EastGallery')
                                                              else 1], 1))
REDEAD_RESERVES = tuple(('Reinforcement', i, REDEAD_MARKS[f'Reinforcement{i}'][1]) for i in range(1, 16))
COMBAT_HEADINGS = WAVE_GATES | {
    'Throne': ((1.85, -265.35), (24., 10.)),
    'WestGallery': ((-9.85, -244.7), (4.0, 21.6)),
    'EastGallery': ((20.0, -244.7), (4.0, 21.6)),
}
SKELETON_GATES = COMBAT_HEADINGS | {
    # Keep each full-room trigger clear of the doorway and adjoining hall.
    # The library still covers the central route between the shelves.
    'WestArmory': ((-55.3, -261.), (9., 9.)),
    'Library': ((-29.75, -261.4), (21., 11.)),
    'Throne': ((2.55, -265.8), (21.2, 12.4)),
    'WestGallery': ((-9.85, -244.7), (4., 22.)),
    'EastGallery': ((20., -244.7), (4., 22.)),
}
# Retain the old entrance bits in the registry so removing timed reserves
# does not move saved IDs. They no longer arm any skeletons.
WAVE_ENTERED = {room: TAG + 'SkeletonsEntered' + room for room in WAVE_GATES if room != 'Bedroom'}
COMBAT_ROSTERS = {
    'Skeletons': (*ORIGINAL_SKELETONS, *((room, n, xz) for room, marks in EXTRA_MARKS.items()
                    for n, xz in enumerate(marks, len(ROOMS[room].fighters) + 1 if room in ROOMS else 1))),
    'Redeads': (*ORIGINAL_REDEADS, *REDEAD_RESERVES),
}


SKELETON_MARKS = {f'{room}{n}': RELOCATED_SKELETONS.get(f'{room}{n}', (room, mark))
                  for room, n, mark in COMBAT_ROSTERS['Skeletons']}
SKELETON_LANES = {lane for lane, _ in SKELETON_MARKS.values()}
SKELETON_ACTORS = {binding: TAG + 'NightOne_' + binding for binding in SKELETON_MARKS}


def counter(binding):
    return pond_round.defeat_flag(SKELETON_ACTORS[binding])


def prepare_skeletons(maps, tables, resource, api):
    """Keep the original combat pack, with a native death counter per spawn."""
    from carpenter_flags import name_hash

    source_path = f'Pack/Actor/{STALCHILD}.pack.zs'
    source = maps[source_path]
    archive = api.zstool.Sarc(source)
    shared = {path: archive.read(path) for path in archive.names()}
    root_path = api.fmt.actor_path(STALCHILD)
    root = api.byml.loads(shared[root_path])
    game_path = root['Components']['GameParameterTableRef'][1:]
    game = api.byml.loads(shared[game_path])
    common_path = game['Components']['EnemyCommonParam'][1:]
    for binding, actor in SKELETON_ACTORS.items():
        files = dict(shared)
        paths = {path: path.replace('Enemy_Stalchild', actor) for path in (game_path, common_path)}
        actor_path = api.fmt.actor_path(actor)
        native = api.byml.loads(shared[common_path])
        flag = counter(binding)
        native.update(DefeatedNumActorName=api.fmt.work(actor_path),
                      DefeatedNumGameDataName='Work/GameData/Entity/DefeatedEnemyNum.gmdentity.json?' + flag,
                      DefeatedNumGameDataHash=api.byml.U32(name_hash(flag)), IsIncrementDefeatedNumOnDeath=True)
        files[paths[common_path]] = api.byml.dumps(native)
        files[paths[game_path]] = api.byml.dumps(dict(game, Components=dict(
            game['Components'], EnemyCommonParam='?' + paths[common_path])))
        files[actor_path] = api.byml.dumps(dict(root, Components=dict(
            root['Components'], GameParameterTableRef='?' + paths[game_path])))
        pack_path = f'Pack/Actor/{actor}.pack.zs'
        maps[pack_path] = api.zsmod.sarc_pack(files, like=source)
        resource.need(pack_path, len(maps[pack_path]) + 65536)
        for path in (*paths.values(), actor_path):
            resource.need(path, len(files[path]) + 8192)
        for table in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO):
            donor, = (r for r in tables[table] if r['__RowId'] == STALCHILD)
            row = dict(donor, __RowId=actor)
            if row.get('ActorName') == STALCHILD:
                row['ActorName'] = actor
            tables[table].append(row)
DEFEATS = {stage: {f'{room}{n}': TAG + f'{stage}Down{room}{n}' for room, n, _ in roster}
           for stage, roster in COMBAT_ROSTERS.items()}
ORIGINAL_DEFEATS = tuple(DEFEATS['Skeletons'][f'{room}{n}'] for room, n, _ in ORIGINAL_SKELETONS)
ORIGINAL_REDEAD_FLAGS = tuple(DEFEATS['Redeads'][f'{room}{n}'] for room, n, _ in ORIGINAL_REDEADS)
REDEAD_EXTRA_FLAGS = tuple(DEFEATS['Redeads'][f'{room}{n}'] for room, n, _ in REDEAD_RESERVES)
FLAGS = (COMBAT_ACTIVE, OPEN, *MEMORY_FLAGS.values(), *ORIGINAL_DEFEATS, *ORIGINAL_REDEAD_FLAGS)
EXTRA_FLAGS = (*[flag for flag in DEFEATS['Skeletons'].values() if flag not in ORIGINAL_DEFEATS], *WAVE_ENTERED.values())
FLOWS = (ARRIVE, SKELETON_ARRIVE, WAKE_ARRIVAL, *END.values(), *MEMORIES.values())
EVENT_DONORS = dict.fromkeys(map(talk.event_name, FLOWS), 'FaroreWindArrive')
MODULES = {stage: f'Logic/{TAG}Dream{stage}.logic.module.ainb' for stage in STAGES}
REDEAD_RISE_DELAYS = {lane: 52. + 28. * i for i, lane in enumerate(REDEAD_LINES)}
WAKE_SETTLE = 12.
WAKE_RETRY = 240.
WAKE_REQUEST_XZ = (0., -264.)
SKELETON_TARGET = 53  # Allow two of the 55 room placements to miss their defeat credit.
TIME_LIMIT = 10 * 60 * 60  # Ten minutes of gameplay at 60 frames per second.
TIMEOUT_MODULE = f'Logic/{TAG}DreamTimeout.logic.module.ainb'
TIMEOUT_REQUEST = 'NightmareTimeout'
ADD_DONOR = 'Logic/MiniGame_HitTarget_e499.logic.module.ainb'
LATCH_SOURCE = 'Logic/BottomOfTheWell_Level_Room_10_Prefab_c648.logic.module.ainb'


def retry_binding(stage):
    return cinema.request_actor(END[stage]) + 'Retry'


def wrap_pages():
    from textwrap import fill

    pages = {MEMORIES[name]: {f'Thought{i}': fill(page, 43) for i, page in enumerate(room.pages, 1)}
             for name, room in ROOMS.items()}
    return pages


def start(event, prefix, visit):
    from light_temple import wait
    import navi_balloon as navi
    import princess_plan

    stage = BY_DAY[visit]
    landing = bedroom.WAKE if stage == 'Memory' else COMBAT_START
    boot = SKELETON_ARRIVE if stage == 'Skeletons' else ARRIVE
    target = pond_round.change_scene(event, prefix, AREAS[stage], landing, boot=talk.event_name(boot),
                                     fade_out=False)
    # A previous quest revision may already have written these saved
    # flags. Reset only on setting out, never when loading a storm save.
    facts = tuple(DEFEATS[stage].values()) if stage in DEFEATS else (*MEMORY_FLAGS.values(), OPEN)
    if stage == 'Skeletons':
        facts += (*WAVE_ENTERED.values(), navi.read_flag(navi.CASTLE_NIGHTMARE))
    for i, key in enumerate(reversed(tuple(facts))):
        target = outfit.write_flag(event, f'{prefix}Reset{stage}{i}', key, False, target)
    target = princess_plan.log(event, NIGHT_STEPS[stage], target, marker=prefix)
    if stage != 'Memory':
        return outfit.write_flag(event, prefix + 'SettleBeforeCombat', COMBAT_ACTIVE, False, target)
    adult = outfit.write_flag(event, prefix + 'Adult', travel.ERA, False, wait(event, prefix + 'CommitEra', 2, target))
    sheik = outfit.write_flag(event, prefix + 'Sheik', outfit.ACTIVE, True, adult)
    return outfit.clear_departing_costume(event, prefix + 'DepartZelda', is_child=True, following=sheik)


def white_fade(event, name, direction, following):
    return event.action(name, 'UISystemActor', 'EventEventFade' + direction,
                        {'Color': WHITE, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 2}, following)


def configure_arrival(chart, *, reset_skeletons=False):
    from evfl.util import make_index
    from light_temple import keep_screen_black, wait_for_loading
    import kings_second_helping as q

    chart.events.clear()
    event = travel.EventGraph(chart)
    armed = q.set_flag(event, 'ArmCombatAfterArrival', COMBAT_ACTIVE)
    if reset_skeletons:
        for i, binding in enumerate(SKELETON_ACTORS):
            armed = event.action(f'ResetNativeDefeat{i}', 'GameDataActor', 'EventTriggerSetGameDataInt',
                                 {'GameDataName': counter(binding), 'Index': -1, 'Value': 0}, armed)
    intro = event.switch('DreamingAsZelda', 'Player_Event', 'EventQueryPlayerIsChild', {0: armed})
    intro = outfit.write_flag(event, 'KeepTheThroneDark', COMBAT_REVEAL, False, intro)
    reveal = cinema.fade(event, 'OpenEyesInTheRain', 'In', intro, length=2)
    dressed = outfit.dress_child(event, reveal)
    entry = wait_for_loading(event, dressed)
    chart.entry_points[0].main_event = make_index(keep_screen_black(event, entry))
    del chart.actors[0]


def configure_waking(chart):
    from evfl.util import make_index
    from light_temple import wait_for_loading
    import kings_second_helping as q

    chart.events.clear()
    event = travel.EventGraph(chart)
    final = outfit.write_flag(event, 'LeaveTheThroneDark', COMBAT_REVEAL, False,
                             cinema.return_to_player(
                                 event, white_fade(event, 'WakeInDaylight', 'In', q.save(event, 'KeepTheNewDay'))))
    fitted = event.action('WaitForZeldasDress', 'Player_Event', outfit.WAIT, {}, q.start_morning(event, final))
    wear = outfit.equip(event, 'WakeWearingZeldasDress', outfit.ZELDA_MODEL, fitted)
    # The loading overlay closes independently of the event fade. Hold the
    # departure white underneath it until the outfit, clock and camera settle.
    hold = event.action('HoldMorningWhite', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': WHITE, 'IsWaitEnd': True, 'IsNoPlayAnime': True, 'Length': 0},
                        wait_for_loading(event, wear))
    chart.entry_points[0].main_event = make_index(hold)
    del chart.actors[0]


def wake(event, stage):
    from light_temple import wait
    import kings_second_helping as q

    visit, = (day for day, key in BY_DAY.items() if key == stage)
    go = pond_round.change_scene(event, 'BackToZeldasBed', q.VISITS[visit][0], bedroom.WAKE,
                                 boot=talk.event_name(WAKE_ARRIVAL), fade_out=False)
    go = q.advance(event, 'Dream', visit, go)
    go = outfit.write_flag(event, 'LeaveTheLightBehind', COMBAT_ACTIVE, False, go)
    if stage == 'Memory':
        age = outfit.write_flag(event, 'ReturnToChildhood', travel.ERA, True, wait(event, 'CommitChildAge', 2, go))
        # This shared costume switch means Zelda as a child and Sheik as an
        # adult. Keep it on so waking doesn't silently turn her into Link.
        zelda = outfit.write_flag(event, 'ReturnAsZelda', outfit.ACTIVE, True, age)
        go = outfit.clear_departing_costume(event, 'DepartAsSheik', is_child=False, following=zelda)
    return white_fade(event, 'FadeToTheMorning', 'Out', go)


def require(event, flags, following, otherwise=None):
    import kings_second_helping as q

    for index, key in reversed(list(enumerate(flags))):
        following = q.flag(event, f'RequireDreamFact{index}', key, following, otherwise)
    return following


def memory_wake(event):
    from light_temple import wait

    # Play locally beside the cauldron, without asking another actor to
    # interrupt the memory flow that just ended.
    finish = wake(event, 'Memory')
    hold = wait(event, 'LetTheKitchenLightFillTheRoom', 78, finish)
    chime = bedroom.solution_jingle(event, 'NightCompleteSolution', hold)
    return cinema.shot(event, 'LightAtTheCauldron', [74.60, FLOOR + 2.45, -259.48],
                       [77.8, FLOOR + 1.15, -261.40], 47, 53., chime, wait_end=False)


def configure_end(chart, stage):
    from evfl.util import make_index
    from light_temple import wait
    import kings_second_helping as q

    chart.events.clear()
    event = travel.EventGraph(chart)
    if stage == 'Memory':
        finish = memory_wake(event)
    else:
        finish = wait(event, 'LetTheLightFillTheRoom', 78, wake(event, stage))
        finish = cinema.shot(event, 'DriftTowardTheThroneLight', list(THRONE_DETAIL), list(THRONE_FOCUS),
                             76, 49., finish, wait_end=False)
        finish = bedroom.solution_jingle(event, 'NightCompleteSolution', finish)
        finish = q.set_flag(event, 'IgniteTheThroneLight', COMBAT_REVEAL, finish)
        show = cinema.fade(event, 'RevealTheThroneRoom', 'In', wait(event, 'HoldOnTheDarkThrone', 18, finish),
                           length=2)
        settle = wait(event, 'LoadTheThroneRoom', 28, show)
        shot = cinema.shot(event, 'FrameTheDarkThrone', list(THRONE_WIDE), list(THRONE_FOCUS), 0, 60., settle)
        stage_zelda = event.action('BringZeldaToTheThroneUnderBlack', 'Player_Event',
                                   'EventPlayerWarpToTargetPosAndRot',
                                   {'Position': list(THRONE_MARK), 'YAngle': 97., 'EnableInAir': False,
                                    'UseDemoWait': False, 'ASCommand': '', 'ClothWarpMode': 0, 'IsWaitEnd': True}, shot)
        finish = cinema.fade(event, 'CutFromTheLastBattle', 'Out', stage_zelda, length=2)
    # Both combat maps can also request this ending on timeout, with no kills.
    # Keep the new-day guard below so simultaneous requests only advance once.
    route = require(event, MEMORY_FLAGS.values(), finish) if stage == 'Memory' else finish
    chart.entry_points[0].main_event = make_index(q.flag(event, 'WakeOnlyFromThisDream',
                                                         q.PHASES[next(day for day, key in BY_DAY.items() if key == stage)],
                                                         None, route))
    del chart.actors[0]


def configure_memory(chart, name):
    from evfl.util import make_index
    from light_temple import wait
    import kings_second_helping as q

    pond_round.system_speaker(chart)
    event = travel.EventGraph(chart)
    spec = ROOMS[name]

    def position(xz, height):
        return [float(xz[0]), FLOOR + height, float(xz[1])]

    target = position(spec.focus, 1.15)
    if name == 'Kitchen':
        after = memory_wake(event)
    else:
        resume = cinema.return_to_player(event, q.save(event, 'KeepThisMemory'))
        unlock = q.set_flag(event, 'OpenTheKitchen', OPEN, q.plan.log(event, FIND_KITCHEN, resume))
        after = require(event, BEFORE_KITCHEN, unlock, resume)
    after = q.set_flag(event, 'RememberThisRoom', MEMORY_FLAGS[name], after)
    after = wait(event, 'LeaveTheRoomQuiet', 36, after)
    for card in reversed(tuple(chart.events[:len(spec.pages)])):
        after = q.link(card, after)
    pan = cinema.shot(event, 'DriftThroughTheRoom', position(spec.drift, 2.55), target,
                      145, 58., after, wait_end=False)
    opening = cinema.shot(event, 'SeeTheEmptyRoom', position(spec.eye, 2.7), target, 0, 59.,
                          wait(event, 'HearTheRainFirst', 28, pan))
    if name == 'Kitchen':
        opening = require(event, BEFORE_KITCHEN, opening)
    entry = q.flag(event, 'AlreadyHeardThisRoom', MEMORY_FLAGS[name], None, opening)
    chart.entry_points[0].main_event = make_index(entry)


def compile_assets(romfs, destination):
    from functools import partial

    texts = wrap_pages()
    for flow, configure in ((ARRIVE, configure_arrival),
                            (SKELETON_ARRIVE, partial(configure_arrival, reset_skeletons=True)),
                            (WAKE_ARRIVAL, configure_waking),
                            *((flow, partial(configure_end, stage=stage)) for stage, flow in END.items()),
                            *((flow, partial(configure_memory, name=name)) for name, flow in MEMORIES.items())):
        talk.compile_assets(flow, destination, talk.message_file(flow), tuple(texts.get(flow, ())),
                            configure=configure)
    for stage in STAGES:
        compile_map(romfs, destination, stage)
    compile_timeout(romfs, destination)


def map_logic(romfs, path, *donors):
    from ainb import AINB
    from light_temple_finale import MapLogic
    from light_temple_puzzle import FOREST_SWITCH
    from pond_round import FIRE_DOORS

    def stock(path):
        return AINB.from_binary((romfs / path).read_bytes()).as_dict()['Nodes']

    logic = MapLogic(romfs, path)
    for donor in (FOREST_SWITCH, FIRE_DOORS, *donors):
        logic.templates.update({node['Name']: node for node in stock(donor)
                                if node['Name'] in ('ActorLogicSimpleEnemy', 'TriggerGameDataSetBoolTrue',
                                                    'ActorLogicAreaActor', 'HoldActorObserverBySensorHitInfo')})
    return logic


def persist(logic, key, drive):
    node = logic.node('TriggerGameDataSetBoolTrue')
    node['Parameters']['Inputs']['String'][0]['Default Value'] = key
    node['Parameters']['Inputs']['Int'][0]['Default Value'] = -1
    bind_bool(node, 'IsDrive', drive)


def threshold(logic, name):
    area = logic.node('ActorLogicAreaActor', name)
    observer = logic.node('HoldActorObserverBySensorHitInfo')
    observer['Parameters']['Inputs']['Pointer'][0]['Node Index'] = area['Node Index']
    observer['Queries'] = [area['Node Index']]
    area['Plugs']['Generic'] = [{'Node Index': observer['Node Index'], 'Name': 'SensorHitInfo'}]
    return logic.output(observer, 'IsHit')


def native_defeat(logic, binding):
    return native_counter(logic, counter(binding))


def native_counter(logic, name):
    count = logic.node('HoldGameDataGetIntSimple')
    count['Parameters']['Inputs']['String'][0]['Default Value'] = name
    count['Parameters']['Inputs']['Int'][0]['Default Value'] = -1
    test = logic.node('OperateCompareInt')
    value, zero = test['Parameters']['Inputs']['Int']
    value['Node Index'] = count['Node Index']
    zero['Default Value'] = 0
    test['Queries'] = [count['Node Index']]
    test['Plugs']['Int'] = [{'Name': value['Name'], 'Node Index': count['Node Index']}]
    return logic.output(test, 'A_Bigger')


def skeleton_target_reached(logic, romfs, credits):
    """Count each placement once, even when both its save bit and death signal are set."""
    from ainb import AINB
    from light_temple_puzzle import BOOL_COUNT_DONOR

    for source, kind in ((BOOL_COUNT_DONOR, 'OperateBoolCount'), (ADD_DONOR, 'OperateAddInt')):
        nodes = AINB.from_binary((romfs / source).read_bytes()).as_dict()['Nodes']
        logic.templates[kind] = next(n for n in nodes if n['Name'] == kind)

    # Keep BoolMulti within the widths used by the stock game. Combine
    # the partial counts with the shooting gallery's native integer adder.
    total = None
    for start in range(0, len(credits), 8):
        batch = credits[start:start + 8]
        count = logic.node('OperateBoolCount')
        count['Parameters']['Inputs']['Bool'][0]['Sources'] = [
            {'Node Index': index, 'Output Index': port, 'Flags': []} for index, port in batch]
        count['Queries'] = [index for index, _ in batch]
        count['Plugs']['Generic'] = [{'Name': 'BoolMulti', 'Node Index': batch[0][0]}]
        if total is None:
            total = count
            continue
        add = logic.node('OperateAddInt')
        for pin, source in zip(add['Parameters']['Inputs']['Int'], (total, count), strict=True):
            pin.update({'Node Index': source['Node Index'], 'Output Index': 0, 'Flags': []})
            add['Queries'].append(source['Node Index'])
            add['Plugs'].setdefault('Int', []).append({'Name': pin['Name'], 'Node Index': source['Node Index']})
        total = add
    test = logic.node('OperateCompareInt')
    value, target = test['Parameters']['Inputs']['Int']
    value['Node Index'] = total['Node Index']
    target['Default Value'] = SKELETON_TARGET - 1
    test['Queries'] = [total['Node Index']]
    test['Plugs']['Int'] = [{'Name': value['Name'], 'Node Index': total['Node Index']}]
    return logic.output(test, 'A_Bigger')


def compile_timeout(romfs, destination):
    # This group has no enemy or room references. Even a failed combat
    # controller or a lost wake request cannot consume the timer's trigger.
    logic = map_logic(romfs, TIMEOUT_MODULE)
    armed = logic.flag(COMBAT_ACTIVE)
    light = logic.flag(COMBAT_REVEAL)
    dark = logic.gate(light, light)[1]
    expired = logic.delay(armed, TIME_LIMIT)
    for suffix, signal in (('', expired), ('Retry', logic.delay(expired, WAKE_RETRY))):
        request = logic.node('ActorLogicEventRequestActor', TIMEOUT_REQUEST + suffix)
        bind_bool(request, 'EventRequestTrigger', logic.gate(armed, dark, signal)[0])
    logic.write(destination / Path(TIMEOUT_MODULE).name)


def compile_map(romfs, destination, stage):
    import castle_bed_glow
    import navi_balloon as navi

    path = MODULES[stage]
    logic = map_logic(romfs, path, enemies.STALFOS_LOGIC)
    if stage in COMBAT_ROSTERS:
        armed = logic.flag(COMBAT_ACTIVE)
        defeated = {binding: logic.flag(key) for binding, key in DEFEATS[stage].items()}
        rooms = {}
        if stage == 'Skeletons':
            from ainb import AINB
            from fortress_visit import bool_gate

            donor = AINB.from_binary((romfs / pond_round.INT_DONOR).read_bytes()).as_dict()['Nodes']
            logic.templates.update({node['Name']: node for node in (donor[7], donor[8])})
            latch, = (n for n in AINB.from_binary((romfs / LATCH_SOURCE).read_bytes()).as_dict()['Nodes']
                      if n['Name'] == 'OperateORFixInputTrue')
            for room in sorted(SKELETON_LANES):
                hit = threshold(logic, room + 'Ambush')
                rooms[room] = logic.gate(armed, hit)[0]
        waves = {}
        pending = []
        first_room = []
        for room, n, _ in COMBAT_ROSTERS[stage]:
            binding = f'{room}{n}'
            flag = DEFEATS[stage][binding]
            if rooms:
                # All unfinished enemies in this lane share its live
                # threshold. Earlier kills cannot block another appearance.
                lane, _ = SKELETON_MARKS[binding]
                spawn = rooms[lane]
            else:
                lane, _ = REDEAD_MARKS[binding]
                if lane not in waves:
                    waves[lane] = logic.delay(armed, REDEAD_RISE_DELAYS[lane])
                spawn = waves[lane]
            down = defeated[binding]
            if rooms:
                native = native_defeat(logic, binding)
                _, alive = logic.gate(down, native, either=True)
            else:
                _, alive = logic.gate(down, down)
            create, _ = logic.gate(spawn, alive)
            fighter = logic.node('ActorLogicSimpleEnemy', binding)
            bind_bool(fighter, 'Logic_Create', create)
            # Use the same native enemy lifecycle as the original wake
            # cutscene build. Do not delete living or dying actors at a
            # threshold, or race native creation with a respawn command.
            native_dead = logic.output(fighter, 'Dead')
            if rooms:
                # Dead can last a single frame. Hold it independently of
                # both the native counter and the asynchronous save write.
                killed = bool_gate(logic.graph, latch, native_dead, native)
                complete = logic.gate(down, killed, either=True)[0]
                persist(logic, flag, killed)
            else:
                persist(logic, flag, native_dead)
                complete = down
            pending.append(complete)
            if lane == 'Bedroom':
                first_room.append(complete)
        if first_room:
            seen = logic.flag(navi.read_flag(navi.CASTLE_NIGHTMARE))
            _, unseen = logic.gate(seen, seen)
            active = logic.gate(armed, unseen)[0]
            navi.logic_request(logic.graph, romfs, navi.CASTLE_NIGHTMARE, logic.gate(active, *first_room)[0])
            cleared = skeleton_target_reached(logic, romfs, pending)
        else:
            # Night 2 still requires every ReDead for an early wake.
            while len(pending) > 4:
                pending = [logic.gate(*pending[i:i + 4])[0] for i in range(0, len(pending), 4)]
            cleared = logic.gate(*pending)[0]
        ready = logic.gate(armed, cleared)[0]
    else:
        reads = {name: logic.flag(flag) for name, flag in MEMORY_FLAGS.items()}
        # Load saves whose last memory predated the EVFL unlock. Keep the
        # native selectors inside their supported Boolean input budget.
        remaining = [read for name, read in reads.items() if name != 'Kitchen']
        while len(remaining) > 4:
            remaining = [logic.gate(*remaining[i:i + 4])[0] for i in range(0, len(remaining), 4)]
        resolved = logic.gate(*remaining)[0]
        open_, fenced = logic.gate(resolved, logic.flag(OPEN), either=True)
        persist(logic, OPEN, resolved)
        for name, read in reads.items():
            _, unread = logic.gate(read, read)
            inside = threshold(logic, name + 'Area')
            conditions = (inside, unread, open_) if name == 'Kitchen' else (inside, unread)
            logic.request(MEMORIES[name], logic.gate(*conditions)[0])
        for name in ('KitchenBlock', 'KitchenRail0'):
            logic.controller(name, fenced, open_)
        ready, waiting = logic.gate(open_, reads['Kitchen'])
    if stage == 'Memory':
        logic.controller(FLASH + 'Kitchen', ready, waiting)
        logic.controller(castle_bed_glow.BINDING, ready, waiting)
    else:
        light = logic.flag(COMBAT_REVEAL)
        dark = logic.gate(light, light)[1]
        logic.controller(FLASH + 'Throne', light, dark)
        # If the first request lands during an active event, try again
        # from a second request actor. Only the running scene lights the
        # throne. The independent timer owns a separate pair of requesters.
        retry = logic.node('ActorLogicEventRequestActor', retry_binding(stage))
        bind_bool(retry, 'EventRequestTrigger', logic.gate(logic.delay(ready, WAKE_RETRY), dark)[0])
    # Read the saved defeat bits, not an ephemeral last-enemy pulse, so
    # loading an already-cleared fight can also wake Zelda.
    # In a new playthrough the final memory owns the ending. This delayed
    # local request is a recovery path for an already-complete older save.
    settle = 180. if stage == 'Memory' else WAKE_SETTLE
    logic.request(END[stage], logic.delay(ready, settle))
    logic.write(destination / Path(path).name)


def add_climate(maps, resource, raw, api):
    import inside_hyrule_castle as inside
    import mansion_garden as garden
    from pond_playarea import BANC_INFO

    path = lambda ref: ref.removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
    native = maps[inside.PALETTE_PACK]
    pack = api.zstool.Sarc(native)
    members = {member: pack.read(member) for member in pack.names()}
    castle = api.byml.loads(maps[inside.WORLD])
    table_path = path(castle['BasePalette_Cloudy'])
    if (PALETTE.rsplit('/', 1)[0] != table_path.rsplit('/', 1)[0]
            or PALETTE.split('.', 1)[1] != table_path.split('.', 1)[1]):
        raise ValueError('The storm must use the native WorldMgr palette timetable resource type')
    table = api.byml.loads(members[table_path])
    night, = (slot['EnvPalette'] for slot in table['TimeTableArray'] if slot['Name'] == 'Night')
    ref = f'WorldMgr/ResEnvPalette/{TAG}StormNight.game__wm__ResEnvPalette.bgyml'
    palette = api.byml.loads(members[path(night)])
    palette.update(Name='Castle Storm Midnight', AmbientIntensity=.38, SkyLightAdhocScale=.25,
                   DirectionalLightBounceScale=.15, ExposureValue=8.6, ExposureBakeLightCorrect=0.,
                   VolumeFogProbeBounceLightScale=.35, VolumeFogProbeSkyLightScale=.33,
                   VolumeFogEnableFog1=False)
    # The castle's stock low fog uses its baked height map, including the
    # old walls and the void where we built the wings. Leave only the
    # aerial layer in the palette and fit the low fog as a local volume.
    palette['VolumeFogParams1'].update(CutoffAtHeightMapMin=False, NearDensity=0.)
    palette['VolumeFogParams2'].update(FarDensity=.40, MieDensity=.52, RayleighDensity=.60)
    members[ref] = api.byml.dumps(palette)
    night = api.fmt.work(ref)
    members[PALETTE] = api.byml.dumps(dict(table, Name='Castle Storm', TimeTableArray=[
        dict(slot, EnvPalette=night) for slot in table['TimeTableArray']]))
    if not api.byml.loads(members[garden.RAIN])['IsRain']:
        raise ValueError('The rainy Kakariko garden profile must emit rain')
    maps[inside.PALETTE_PACK] = api.zsmod.sarc_pack(members, like=native)
    resource.need(inside.PALETTE_PACK, resource.get(inside.PALETTE_PACK) + max(0, len(maps[inside.PALETTE_PACK]) - len(native)))
    for member in (ref, PALETTE):
        resource.need(member, len(members[member]) + 8192)
    world = dict(castle, Name='Castle Storm', DefaultEnvPalette=night,
                 BasePalette_Bluesky=api.fmt.work(PALETTE), BasePalette_Cloudy=api.fmt.work(PALETTE),
                 IndoorFixedEnvPalette=night, WeatherData={'WeatherFileName': api.fmt.work(garden.RAIN)})
    world.pop('AreaUniquePalette', None)
    maps[WORLD] = api.byml.dumps(world)
    resource.need(WORLD, len(maps[WORLD]) + 8192)
    # Use the stock rectangular mist schema and disable height sampling
    # explicitly. The short box supplies the density ceiling instead.
    fog = api.byml.loads(raw(FOG_DONOR))
    layer = fog.pop('Fog1Params')
    layer.update(EnableHeightDecreasingDensity=False, HeightYOffset=0., UseHeightMap=False,
                 NearDensity=.34, NearFadeStart=0., NearFadeEnd=5., FarDensity=.62,
                 FarFadeStart=2., FarFadeEnd=44., NoiseStrength=.54,
                 EmissionRate={'R': .40, 'G': .49, 'B': .61, 'A': .14})
    fog.update(EnableFog1=False, EnableFog2=True, Fog2Params=layer, ShapeGradientWidth=.24)
    maps[FOG_PATH] = api.byml.dumps(fog)
    resource.need(FOG_PATH, len(maps[FOG_PATH]) + 8192)
    rainy_banc = api.byml.loads(raw(f'Banc/GameBancParam/{garden.GRAVEYARD}.game__banc__GameBancParam.bgyml'))
    rainy_cloud = api.byml.loads(raw('Banc/GameBancParam/Graveyard_Child.game__banc__GameBancParam.bgyml'))
    sound, = (row['SoundSceneryName'] for row in api.byml.loads(raw(BANC_INFO)) if row['__RowId'] == garden.GRAVEYARD)
    return dict(WorldMgrName=api.fmt.work(WORLD), EnvEffectType=rainy_banc['EnvEffectType'],
                CloudEnvType=rainy_cloud['CloudEnvType'], SoundSceneryName=sound)



def covered_footprints(plan, gallery):
    boxes = {name: gallery['floors'][group][0]['bounds'] for name, group in
             (('MainHall', 'Middle'), ('WestWalk', 'Left'), ('EastWalk', 'Right'))}
    for side, wing in plan['wings'].items():
        boxes.update({f'{side}Wing{i}': floor['bounds'] for i, floor in enumerate(wing['floors'])})
        for room, piece in wing['trial']['rooms'].items():
            if room.endswith(('TrialRotunda', 'TrialTreasury')):
                boxes[side + room.removeprefix('HyruleCastle_Inside_Trial')] = piece['bounds']
    return boxes


def rain_cover(static, plan, gallery, used, srts, api):
    import castle_floor as floors

    floor = plan['origin'][1]
    result = {}
    for name, bounds in covered_footprints(plan, gallery).items():
        low, high = bounds['min'], bounds['max']
        # Overlap roof seams without covering the open garden. Both native
        # sensor materials are needed for the third-person camera at eaves.
        xmin, xmax = low[0] - .12, high[0] + .12
        zmin, zmax = low[2] - .12, high[2] + .12
        scale = [xmax - xmin, 11., zmax - zmin]
        y = floor - .25
        record = place(static, RAIN_COVER, f'{static["FilePath"]}/RainCover/{name}',
                       [(xmin + xmax) / 2, y, (zmin + zmax) / 2], [0.] * 3, scale, used, srts, api)
        camera = place(static, RAIN_CAMERA_COVER, f'{static["FilePath"]}/OutsideCamera/{name}',
                       [xmin, y, zmin], [0.] * 3, scale, used, srts, api)
        # The nonvisual body is an actual roof. Do not rely only on a
        # sensor or the ceiling's camera/render mesh to intercept rain.
        top = max(high[1] + .18, floor + (8.15 if name == 'MainHall' else 7.88))
        roof = floors.slab(static, f'{static["FilePath"]}/WeatherRoof/{name}', (xmin, xmax), (zmin, zmax),
                           top, used, srts, api, thickness=.34)
        result[name] = dict(record, bounds=bounds, outside_camera=camera, roof=roof)
    return result


def floor_mist(static, plan, gallery, used, srts, api):
    boxes = covered_footprints(plan, gallery).values()
    bounds = {
        'min': [min(p['min'][0] for p in boxes) - 3., plan['origin'][1] - .28,
                min(p['min'][2] for p in boxes) - 3.],
        'max': [max(p['max'][0] for p in boxes) + 3., plan['origin'][1] + 1.16,
                max(p['max'][2] for p in boxes) + 3.],
    }
    position = [(a + b) / 2 for a, b in zip(bounds['min'], bounds['max'], strict=True)]
    scale = [b - a for a, b in zip(bounds['min'], bounds['max'], strict=True)]
    record = place(static, FOG_ACTOR, f'{static["FilePath"]}/FloorMist', position, [0.] * 3, scale,
                   used, srts, api)
    static['Actors'][-1]['Dynamic'] = {'FogParams': FOG_NAME}
    return dict(record, bounds=bounds, params=FOG_PATH, source_params=FOG_DONOR)

def install(stage, scenes, work, plan, gallery, bedroom_plan, court, guests, kitchen, rail_model, maps, resource, api):
    import castle_bed_glow
    import castle_furnishings as furnishings
    import inside_hyrule_castle as inside
    import kings_second_helping_layout as layout
    import pedestal_quest
    from farore_well import identity
    from light_temple_zelda import place_magic
    from pond_zora import add_presence

    # Start with the shared pre-dressing plan, retaining floor, ceiling,
    # furniture, actual physical doors, and light placements. No Hylian,
    # Gerudo, prompt, song marker, ambient music source or daytime goal.
    deny = set(inside.court.PACK_ACTORS)
    deny.update((inside.kitchen.COOK, inside.bedroom.SLEEP, inside.bedroom.SONG, inside.ARRIVE, 'EventRequestActor'))
    deny.update(a for a in inside.royal_entry.PACK_ACTORS)
    hidden = {plan['handle']['hash'], bedroom_plan['sleep']['hash'], *(n['hash'] for n in guests.values()),
              kitchen['cook']['hash'], *(n['hash'] for n in (court['link'], court['zelda'], court['ganondorf']))}
    clean = deepcopy(scenes)
    for scene in clean:
        scene['FilePath'] = work
        scene['AiGroups'] = []
        scene['Actors'] = [a for a in scene['Actors'] if a['Hash'] not in hidden and not a['Gyaml'].startswith(
            ('Npc_', 'Dm_Npc_', 'Enemy_', 'BGM_', 'Animal_')) and a['Gyaml'] not in deny and a['Gyaml'] != 'StartPos']
    static, dynamic = clean
    used, srts = identity(clean)
    records, report = {}, {'rain_cover': rain_cover(static, plan, gallery, used, srts, api),
                           'floor_mist': floor_mist(static, plan, gallery, used, srts, api)}

    def instance(name, actor, position, *, angle=0., scale=(1., 1., 1.), controlled=True, params=None):
        record = place(dynamic, actor, f'{AREAS[stage]}/{name}', list(position), [0., angle, 0.],
                       list(scale), used, srts, api)
        dynamic['Actors'][-1]['Name'] = name
        if params:
            dynamic['Actors'][-1]['Dynamic'] = dict(params)
        if controlled:
            records[name] = record
        return dict(record, actor=actor)

    def request(flow, position):
        name = cinema.request_actor(flow)
        return instance(name, 'EventRequestActor', position, params={'RequestEventName': talk.event_name(flow)})

    if stage in COMBAT_ROSTERS:
        report['festive_wing_gate'] = layout.gate(static, layout.FESTIVE_WING_GATE, plan['origin'][1],
                                                 rail_model, used, srts, api)
        report['fighters'] = {}
        for room, n, _ in COMBAT_ROSTERS[stage]:
            name = f'{room}{n}'
            # Initial headings look into the rooms instead of away into walls.
            lane, (x, z) = SKELETON_MARKS[name] if stage == 'Skeletons' else REDEAD_MARKS[name]
            if x >= layout.FESTIVE_WING_X:
                raise ValueError(f'{name} is beyond the closed festive wing gate')
            (gx, gz), (width, depth) = SKELETON_GATES[lane]
            if stage == 'Skeletons' and not (abs(x - gx) < width / 2 and abs(z - gz) < depth / 2):
                raise ValueError(f'{name} needs a spawn mark within its ambush room')
            aim = (gx, gz) if stage == 'Skeletons' else REDEAD_MARKS[REDEAD_AIMS[name]][1]
            aim_x, aim_z = aim
            angle = math.atan2(aim_x - x, aim_z - z)
            if stage == 'Skeletons':
                angle += .17
            actor = SKELETON_ACTORS[name] if stage == 'Skeletons' else NEXT_ACTOR[stage]
            params = {'Drop__DropTable': 'None', BATTLE_OVERRIDE: NO_BATTLE_MUSIC}
            if stage == 'Skeletons':
                params['IsStartForceBattle'] = True
            else:
                params['Enemy_Redead_IsDisableLookIKHighPos'] = True
            donor = (dict(source_actor=enemies.STALCHILD, source_scene=enemies.FIELD)
                     if stage == 'Skeletons' else dict(source_actor=REDEAD_DONOR, source_scene=REDEAD_SCENE,
                                                     source_hash=REDEAD_HASH))
            fighter = instance(name, actor, (x, FLOOR + .02, z), angle=angle, params=params)
            report['fighters'][name] = dict(fighter, room=lane, defeat=DEFEATS[stage][name], **donor)
            if stage == 'Redeads':
                report['fighters'][name].update(watches=REDEAD_AIMS[name], delay_frames=REDEAD_RISE_DELAYS[lane])
        if stage == 'Skeletons':
            report['ambushes'] = {}
            for room in sorted(SKELETON_LANES):
                (x, z), (sx, sz) = SKELETON_GATES[room]
                record = instance(room + 'Ambush', 'Area', (x, FLOOR + .10, z), scale=(sx, 1.8, sz))
                report['ambushes'][room] = record
            for key, x in (('West', -45.), ('Center', 4.), ('East', 52.)):
                instance('AboveGround' + key, enemies.NO_DIVING, (x, FLOOR + 2.5, -256.),
                         scale=(55., 12., 52.), controlled=False)
    else:
        report['memories'] = {}
        for name, spec in ROOMS.items():
            x, z = spec.gate
            at = (x, FLOOR + .10, z)
            area = instance(name + 'Area', 'Area', at, scale=(spec.size[0], 1.8, spec.size[1]))
            request(MEMORIES[name], at)
            report['memories'][name] = dict(area, flag=MEMORY_FLAGS[name], camera=[spec.eye, spec.drift, spec.focus],
                                             event=talk.event_name(MEMORIES[name]))
        # Put the physically blocking rails on the same doorway as Day 3.
        stage_rails = layout.gate(dynamic, 'Kitchen', plan['origin'][1], rail_model, used, srts, api)
        for rail in dynamic['Actors'][-len(stage_rails):]:
            rail['Presence'] = pedestal_quest.presence(OPEN, negated=True)
        records.update(stage_rails)
        report['kitchen_fence'] = stage_rails

    # Native rotator glow, framed by the combat ending shot. The memory
    # ending still belongs at the cauldron.
    spots = {'Kitchen': (76.4, FLOOR - 1.1, -261.4)} if stage == 'Memory' else {'Throne': THRONE_LIGHT}
    for room, position in spots.items():
        name = FLASH + room
        records[name] = place_magic(dynamic, AREAS[stage], name, list(position), [0.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Name'] = name
    if stage == 'Memory':
        records[castle_bed_glow.BINDING] = castle_bed_glow.at_mattress(dynamic, bedroom_plan, used, srts, api)
        report['bed_glow'] = records[castle_bed_glow.BINDING]
    at = [76.4, FLOOR, -261.4] if stage == 'Memory' else [WAKE_REQUEST_XZ[0], FLOOR, WAKE_REQUEST_XZ[1]]
    request(END[stage], at)
    if stage != 'Memory':
        report['wake_retry'] = instance(retry_binding(stage), 'EventRequestActor', at,
                                        params={'RequestEventName': talk.event_name(END[stage])})
        timers = {}
        for suffix in ('', 'Retry'):
            name = TIMEOUT_REQUEST + suffix
            timers[name] = instance(name, 'EventRequestActor', at, controlled=False,
                                    params={'RequestEventName': talk.event_name(END[stage])})
        add_presence(dynamic, TIMEOUT_MODULE, timers.items(), used, maps, resource, api)
        report.update(wake_timeout_frames=TIME_LIMIT, wake_timer=timers,
                      wake_defeats=SKELETON_TARGET if stage == 'Skeletons' else len(DEFEATS[stage]))
    add_presence(dynamic, MODULES[stage], records.items(), used, maps, resource, api)
    report.update(logic=MODULES[stage], wake_event=talk.event_name(END[stage]),
                  heart_pots=[int(a['Hash']) for a in dynamic['Actors'] if a['Gyaml'] == furnishings.POT],
                  return_lights={room: records[FLASH + room] for room in spots})
    return clean, report
