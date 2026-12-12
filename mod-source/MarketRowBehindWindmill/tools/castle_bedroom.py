"""The Light treasury's native Lullaby point and Impa's upstairs bed."""
from copy import deepcopy
import json
import math

import castle_impa
import castle_trial as trial
import character_talk as talk
from lake_details import place
import outfit_state as outfit
import pedestal_quest as quest
import pond_playarea as hall
import pond_round
import waystone_travel as travel


TAG = 'HyruleCastle_Inside_'
TIME2 = TAG + 'Time02'
WAKE = TAG + 'WakeAtBed'
SLEEP = TAG + 'Sleep'
SONG = TAG + 'Lullaby'
READY = TAG + 'BedReady'
UNLOCKED = TAG + 'BedUnlocked'
SONG_GLOW = TAG + 'BedSongGlow'
TRAVEL_READY = TAG + 'VisitLullabyPlayed'
BED = TAG + 'Bed'
COVER = TAG + 'BedCover'
FLOWS = (SONG, SLEEP)
PACK_ACTORS = (SONG, SLEEP, BED, COVER)
SONG_DONOR = 'Obj_TriForcePoint_A_12'
SONG_HASH = 11576969353481302077
SONG_EVENT = 'InsideGanonCastle_Dungeon_Ocarina'
SONG_SCENE = 'Banc/InsideGanonCastle/InsideGanonCastle_Static.bcett.byml.zs'
ROOM_SCENE = SONG_SCENE.replace('_Static.', '_Dynamic.')
ROOM_HASH = 16932757158732193446
PLATFORM_HASH = 4733634471038136588  # stock chest centered on the west treasury's north dais
HOUSE = 'Land_Kakariko_House_A_01'
PROJECT = 'Land_Kakariko_Building_A'
HOUSE_HASH = 12917961458851605964
COVER_DONOR = 'Obj_Common_Bed_A_01'
COVER_HASH = 8033464540198568629
HOUSE_SCENE = 'Banc/KakarikoVillage/KakarikoVillage_Adult_Static.bcett.byml.zs'
ASSETS = castle_impa.ASSETS.parent / 'castle-bedroom'
SLEEP_MUSIC = 'BGM_SleepInBed'
# The frame and head/footboards occupy two material batches in the rigid
# shell. The green upper surface is a separate stock bed actor.
CUTS = (
    (6, (2.55, 3.56, -5.52), (4.59, 3.90, -2.35)),
    (18, (2.55, 3.76, -5.52), (4.59, 4.41, -2.35)),
)
TEXT = {
    'en': ('The Triforce bears a familiar mark.\nPlay your lullaby here, Princess.',
           'Zelda can travel through time here.\nShall she go?', 'Travel from here.', 'Stay here.'),
    'de': ('Das Triforce trägt ein vertrautes Zeichen.\nSpielt hier Euer Wiegenlied, Prinzessin.',
           'Zelda kann hier durch die Zeit reisen.\nSoll sie aufbrechen?', 'Von hier aufbrechen.', 'Hierbleiben.'),
    'fr': ('La Triforce porte un signe familier.\nJouez votre berceuse ici, Princesse.',
           'Zelda peut voyager dans le temps ici.\nDoit-elle partir ?', 'Partir d’ici.', 'Rester ici.'),
    'es': ('La Trifuerza lleva una marca familiar.\nTocad aquí vuestra nana, princesa.',
           'Zelda puede viajar en el tiempo aquí.\n¿Debe partir?', 'Viajar desde aquí.', 'Quedarse aquí.'),
    'it': ('La Triforza reca un segno familiare.\nSuonate qui la vostra ninna nanna, principessa.',
           'Zelda può viaggiare nel tempo qui.\nVuole partire?', 'Parti da qui.', 'Resta qui.'),
}


def messages(language):
    from princess_plan_localization import localize

    hint, rest, yes, no = TEXT.get(language, TEXT['en'])
    locked = localize(language, 'Sleep', {'Locked': 'This bed is quiet. Sheik’s journey starts in Kakariko.'}, width=43)
    return {SLEEP: {'Hint': hint, 'Rest': rest, **locked,
                    '0001': talk.choice_period(yes), '0002': talk.choice_period(no)}}


def extract(source):
    model, details = castle_impa.crop_static_prop(source, BED, (HOUSE, 40), CUTS)
    import zstandard

    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / 'Bed.bfres.zs').write_bytes(zstandard.ZstdCompressor(level=10).compress(model))
    (ASSETS / 'models.json').write_text(json.dumps({'Bed': details}, indent=2) + '\n')


def royal_branch(event, allowed):
    active = event.switch('PlayingAsZelda', 'GameDataActor', 'EventQueryIsGameDataBool', {0: allowed},
                          {'GameDataName': outfit.ACTIVE, 'Index': -1})
    dressed = event.switch('WearingZeldaOutfit', 'Player_Event', 'EventQueryPlayerIsEquipArmor',
                           {0: allowed, 1: active}, {'ArmorSlot': outfit.HEAD, 'ArmorName': outfit.ZELDA_MODEL})
    return event.switch('IsYoung', 'Player_Event', 'EventQueryPlayerIsChild', {0: dressed})


def solution_jingle(event, name, following=None):
    return event.action(name, 'SoundSystemActor', 'EventTriggerSoundReadRiddle',
                        {'BgmReadRiddleType': 0}, following)


def configure_song(chart):
    from evfl.util import make_index
    import kings_second_helping as q

    event = travel.EventGraph(chart)
    # The stock ocarina query returns 0 for Zelda's Lullaby. Require both
    # native success results so cancelling or playing another tune does not
    # arm the bed, even if a previous song was Zelda's Lullaby.
    save = event.action('SaveBedUnlock', 'GameSystemActor', 'EventTriggerRequestAutoSave', {})
    glow = outfit.write_flag(event, 'GlowFromLullaby', SONG_GLOW, True, None)
    chime = solution_jingle(event, 'PlaySecretJingle', save)
    first_glow = outfit.write_flag(event, 'GlowOnFirstLullaby', SONG_GLOW, True, chime)
    unlock = outfit.write_flag(event, 'UnlockTheBed', UNLOCKED, True, first_glow)
    first = event.switch('BedIsAlreadyUnlocked', 'GameDataActor', 'EventQueryIsGameDataBool', {0: glow, 1: unlock},
                         {'GameDataName': UNLOCKED, 'Index': -1})
    # A previous visit may already have unlocked the original bed. Require a
    # fresh successful performance after this date's objective, even on old saves.
    enable = q.set_flag(event, 'LightTheMattress', TRAVEL_READY, chime)
    once = q.flag(event, 'AlreadyPlayedToday', TRAVEL_READY, None, enable)
    visits = {day: q.completed(event, 'SongAfter' + day, day, once, None) for day in q.VISITS}
    quest = royal_branch(event, q.visit_select(event, 'SongOn', visits))
    result = q.flag(event, 'DuringCastleVisit', q.STARTED, q.in_default_castle(event, first, quest), first)
    song = event.switch('WasZeldasLullaby', 'GameSystemActor', 'EventQueryMelodyTypeForNormal', {0: result})
    recommended = event.switch('PlayedTheRequestedTune', 'GameSystemActor',
                               'EventQueryIsRecommendedMelody', {0: song})
    play = event.call('PlayAtTheTriforce', 'Dm_SY_Ocarina', 'PlayOcarinaSequence',
                      {'MelodyType': 0}, recommended)
    chart.entry_points[0].main_event = make_index(play)
    chart.actors.pop(0)


def configure_sleep(chart):
    from evfl.util import make_index
    from kings_second_helping import STARTED, flag, from_time_zero

    pond_round.system_speaker(chart)
    event = travel.EventGraph(chart)
    hint, rest, locked = chart.events
    hint.data.nxt = make_index(None)
    locked.data.nxt = make_index(None)
    cue = from_time_zero(event)
    pond_round.choice(rest, event, {0: cue}, default=1)
    ready = event.switch('HasUnlockedBed', 'GameDataActor', 'EventQueryIsGameDataBool', {0: rest, 1: hint},
                         {'GameDataName': UNLOCKED, 'Index': -1})
    chart.entry_points[0].main_event = make_index(royal_branch(event, flag(event, 'HasCastleVisit', STARTED, ready, locked)))


def compile_assets(destination):
    talk.compile_assets(SONG, destination, talk.message_file(SONG), (), configure=configure_song)
    hall.compile_door(SLEEP, destination, ('Hint', 'Rest', 'Locked'), configure_sleep, action=talk.CHECK_ACTION)


def register_event_dependencies(name, row, donor, path):
    if path == talk.SETTINGS:
        return
    if name == talk.event_name(SONG):
        row['SubFlowList'] = donor['SubFlowList']
    elif name == talk.event_name(SLEEP):
        row['BgmNameList'] = [SLEEP_MUSIC]


def prepare_song(tables, resource, raw, api, *, donor=SONG_DONOR, actor=SONG):
    from encounters import clone_pack

    def redirect(_, components, param, private):
        def set_event(settings):
            settings['EventName'] = 'Work/Event/EventSetting/' + talk.event_name(actor) + '.engine__event__EventSettingParam.gyml'
            settings.pop('InvalidGameData', None)
            settings.pop('InvalidGameDataHash', None)
            settings['UseInvalidCondition'] = False

        def set_replacement(table):
            local = table['Components']
            local['ReplaceEventParam'] = '?' + param(local['ReplaceEventParam'][1:], set_event)

        key = 'GameParameterTableRef'
        components[key] = '?' + param(components[key][1:], set_replacement)

    return clone_pack(donor, resource, tables, raw, api, redirect, name=actor)


def add(static, plan, layout, used, srts, maps, tables, resource, raw, api, radii):
    from castle_royal_entry import PRESENCE

    models, extracted = castle_impa.prepare_extracted(
        maps, tables, resource, raw, api, TAG, HOUSE, PROJECT, HOUSE_SCENE, HOUSE_HASH, ASSETS,
        solid_roles={'Bed'})
    stock = {a['Hash']: a for a in api.byml.loads(raw(HOUSE_SCENE))['Actors']}
    house, cover = stock[HOUSE_HASH], stock[COVER_HASH]
    if cover['Gyaml'] != COVER_DONOR:
        raise ValueError('The upstairs bed cover donor has changed')
    # Convert the cover from its exact native world placement back to the
    # house's local frame, then carry it with the extracted head/footboards.
    matrix = api.euler_matrix(house['Rotate'])
    inverse = list(zip(*matrix))
    delta = [p - q for p, q in zip(cover['Translate'], house['Translate'], strict=True)]
    cover_local = [sum(a*b for a, b in zip(row, delta, strict=True)) for row in inverse]
    cover_rot = api.matrix_euler(api.matmul(inverse, api.euler_matrix(cover['Rotate'])))
    output, cover_asset = api.static_props.make(COVER, COVER_DONOR, None, tables, resource, raw, api, radii=radii)
    maps.update(output)

    west = plan['wings']['West']['trial']['rooms'][trial.CHEST_ROOM]
    room, = [a for a in api.byml.loads(raw(ROOM_SCENE))['Actors'] if a['Hash'] == ROOM_HASH]
    statics = {a['Hash']: a for a in api.byml.loads(raw(SONG_SCENE))['Actors']}
    point, platform = statics[SONG_HASH], statics[PLATFORM_HASH]
    if (point['Gyaml'], platform['Gyaml'], room['Gyaml']) != (
            SONG_DONOR, 'Obj_TBox_A_01_NoBake', 'Land_InsideGanonCastle_Room13_A_01'):
        raise ValueError('The treasury Triforce or raised platform donors have changed')

    def transfer(actor):
        return [a - b + c for a, b, c in zip(actor['Translate'], room['Translate'], west['position'], strict=True)]

    xyz = transfer(point)
    platform_center = transfer(platform)
    floor = west['position'][1]
    # The chest and its destination marker sit on the raised stone.
    # Give the head/footboards extra room off the wall trim.
    center_xz = [platform_center[0], platform_center[2] + layout['platform_inset_m']]
    rot = [0., math.pi / 2, 0.]
    scale = [layout['bed_scale']] * 3
    frame = api.static_props.fit(models['Bed'], center_xz, platform_center[1], rot, scale, api)
    bounds = api.market_groups.bounds(models['Bed'], rot, scale, frame, api)
    if any(not west['bounds']['min'][i] < bounds['min'][i] < bounds['max'][i] < west['bounds']['max'][i]
           for i in (0, 2)):
        raise ValueError('Castle bed does not fit its treasury')
    bed = place(static, BED, BED, frame, rot, scale, used, srts, api)
    at = api.local_offset(frame, rot, [p * s for p, s in zip(cover_local, scale, strict=True)])
    rotation = api.matrix_euler(api.matmul(api.euler_matrix(rot), api.euler_matrix(cover_rot)))
    sheet = place(static, COVER, COVER, at, rotation, scale, used, srts, api)

    path, data = prepare_song(tables, resource, raw, api)
    maps[path] = data
    maps.update(hall.door_pack(SLEEP, tables, resource, raw, api, radii, check=True, invisible=True))
    song = place(static, SONG, SONG, xyz, point['Rotate'], [1.] * 3, used, srts, api)
    static['Actors'][-1]['Presence'] = quest.presence(PRESENCE)
    prompt_at = [center_xz[0], floor + .72, bounds['max'][2] + .10]
    sleep = place(static, SLEEP, SLEEP, prompt_at, [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1]['Presence'] = quest.presence(PRESENCE)
    return dict(platform=dict(source_scene=SONG_SCENE, source_hash=PLATFORM_HASH, position=platform_center),
                bed=dict(bed, **extracted['Bed'], bounds=bounds),
                cover=dict(sheet, **cover_asset, source_hash=COVER_HASH, source_scene=HOUSE_SCENE),
                lullaby=dict(song, actor=SONG, source_hash=SONG_HASH, source_scene=SONG_SCENE),
                sleep=dict(sleep, actor=SLEEP, ready=UNLOCKED),
                wake=dict(name=WAKE, position=[center_xz[0], floor, bounds['max'][2] + .80],
                          rotation=[0., math.pi / 2, 0.]))


def later_cast(static, dynamic, guest_plan, court_plan, kitchen_plan, bedroom_plan, default_work, later_work):
    from castle_visitors import before_actor

    earlier = deepcopy((static, dynamic))
    later = deepcopy((static, dynamic))
    removals = {layer: [] for layer in ('Static', 'Dynamic')}
    later_only = {court_plan[role]['hash'] for role in ('ganondorf', 'link', 'zelda')} | {kitchen_plan['cook']['hash']}
    early_only = {bedroom_plan['lullaby']['hash'], bedroom_plan['sleep']['hash']}
    before = {guest['hash']: before_actor(role) for role, guest in guest_plan.items() if before_actor(role)}
    for index, layer in enumerate(('Static', 'Dynamic')):
        first, second = earlier[index], later[index]
        first['FilePath'], second['FilePath'] = default_work, later_work
        first['Actors'] = [a for a in first['Actors'] if a['Hash'] not in later_only]
        second['Actors'] = [a for a in second['Actors'] if a['Hash'] not in early_only]
        for actor in first['Actors']:
            if actor['Hash'] in before:
                actor['Gyaml'] = before[actor['Hash']]
        removals[layer] = [a['Hash'] for a in second['Actors'] if a['Hash'] in later_only]
    return earlier, later, dict(guests=before, absent=removals)
