"""Desert Province showdown. Keep the old internal scene and save IDs."""
from functools import partial
from pathlib import Path
import copy
import math
from textwrap import fill

import character_talk as talk
import heroes_call
import light_temple_realm_story as story
import outfit_state
import pond_round
from waystone_travel import EventGraph


AREA = 'LightTemple_GardenFinale'
START = 'LightTempleGardenLanding'
ESCAPE = 'LightTemple_RealmEscape'
ARRIVE = 'LightTemple_GardenFinaleArrival'
BREACH = 'LightTemple_GardenFinaleBreach'
BANISH = 'LightTemple_GardenFinaleBanish'
RESOLVE = 'LightTemple_GardenFinaleResolve'
REVEAL = 'DesertProvince_SealReveal'
SEAL_START = 'SagesSeal'
BATTLE_HOUR, BATTLE_MINUTE = 19, 30
RETRY = 'LightTemple_GardenFinaleRetry'
RECOVER = 'LightTemple_GardenFinaleSaveRecovery'
ZELDA = 'LightTemple_GardenZelda'
ZELDA_HINT = 'LightTemple_GardenZeldaHint'
FLOWS = (ESCAPE, ARRIVE, BREACH, BANISH, RESOLVE, REVEAL, RETRY, RECOVER, ZELDA_HINT)
EVENT_DONORS = {talk.event_name(flow): ('FaroreWindArrive' if flow in (ARRIVE, RECOVER, REVEAL) else 'ShadowTemple_Gimmick_Departure')
                for flow in FLOWS if flow != ZELDA_HINT}
EVENT_DONORS[talk.event_name(ESCAPE)] = 'Dm_SY_BancChangeGo'
EVENT_DONORS[talk.event_name(RETRY)] = 'DreamWorld_GameOver'
GAME_OVER_LIST = 'GameParameter/GameOverEventList/Default.game__player__GameOverEventList.bgyml'

# The original Failed slot now marks Zelda's round.
ESCAPING, AIM_FIRST, BREACHED, BOSS_PRESENT, BATTLING, WOUNDED, FIRST_SEAL_FAILED, AIM_SEAL, PORTAL_HIT, SEALED = FLAGS = tuple(
    'LightTemple_Finale' + name for name in ('Escaping', 'AimFirst', 'Breached', 'BossPresent', 'Battling',
                                            'Wounded', 'Failed', 'AimSeal', 'PortalHit', 'Sealed'))
BOSS = 'LightTemple_GardenGanondorf'
ZELDA_SOURCE = 'Npc_Hylia_Zelda_Adult'
ZELDA_FOOT_CLEARANCE = .035
ZELDA_GASP = 'SurpriseM'
STANDING_LINK = 'LightTemple_GardenStandingLink'
CREDITS_ACTOR = 'LightTemple_SealCredits'
CREDITS_LOOP_FRAMES = (2 * 60 + 37) * 60
HANDOFF_EFFECT = 'ZeldaHandoffLight'
HANDOFF_EFFECT_HEIGHT = .09
HANDOFF_FLASH = 'LightTemple_FinaleHandoffFlash'
HANDOFF_FLASH_FRAMES = 90
# Reuse the retired Sheik flash's transient slot, including its reset paths.
CREDITS_PLAYING = 'LightTemple_FinaleSheikSpellShown'
WARDROBE_FLAGS = (outfit_state.GARDEN_OUTFIT_LOCK, HANDOFF_FLASH, CREDITS_PLAYING)
PORTAL = 'LightTemple_FinalePortal'
SEALED_PORTAL = 'LightTemple_FinaleSealedTriforce'
HAND_MARK = 'LightTemple_FinaleHandMark'
HAND_CAMERA_OFFSET = (1.01, .98, .51)
HAND_AIM_OFFSET = (.48, .72, .18)
HAND_MARK_SCREEN_RIGHT_M = .06
HAND_MARK_SCREEN_UP_M = .04
HAND_MARK_ROLL_DEGREES = 60.
SEAL_BACKLIGHT = ('System/GameGraphics/LocationalLightPointSetting/'
                  'LightTemple_FinaleSealRim.game__gfx__LocationalLightPointSetting.bgyml')
HAND_BACKLIGHT = SEAL_BACKLIGHT.replace('SealRim', 'HandRim')
MARK_BACKLIGHT = SEAL_BACKLIGHT.replace('SealRim', 'HandMarkRim')
ORGAN_ACTOR = 'LightTemple_FinaleOrgan'
ORGAN_SLINK_SOURCE = 'BGM_GanonTower'
ORGAN_SLINK_USER = ORGAN_ACTOR
# The tower's procedural BGM has no SLink call matching its controller name.
ORGAN_CUE = 'BGM_GanonTower_Organ_03'
RETURN_ORGAN_CUE = 'BGM_GanonTower_Organ_04'
ORGAN_GAIN = 1.08
RETURN_ORGAN_GAIN = ORGAN_GAIN * 1.05
PRELUDE_ACTOR = 'LightTemple_FinalePrelude'
PRELUDE_SLINK_USER = 'Ocarina'
PRELUDE_CUE = 'ExampleMelody_LightPrelude'
BEAMS = ('AbovePortal', 'BelowPortal')
TARGET = 'LightTemple_FinaleArrowTarget'
SECOND_TARGET = TARGET + 'Closing'
# Core 1252859229918294827 in InsideGanonCastle_Static, with a flat Tgt receipt shape.
TARGET_SOURCE = 'Obj_InsideGanonCastle_Core_A_01'
SEAL_LOGIC = 'Logic/Gimmick_ArrowLight_BarrierRemove_01_ed01.logic.module.ainb'
TARGET_HALF_EXTENTS = (1.65, .13, 1.5)
TARGET_LIFE = 1000  # Keep the target alive so it can report and consume a hit.
SEAL_WINDOW = 7 * 60
VALLEY_SCORE = 'BGM_GerudoFortress'  # Sound/Scenery/GerudoValley in Bootup
# IncomingWind includes a second emitter (debriSS) that draws long
# streaks across the camera. Use only the smoke/cloud set on the rim.
SAND_FOG = 'EftLoc_DesertColossus_EnvFx_Fog_00'
SAND_SOURCE = 11681970483678556192  # DesertColossus_Adult_Static
# Align the four banks with inner torches, outside the 31 m player limit.
# Angle on the ring, height above the paving, emitter yaw and scale.
SAND_DRIFTS = (
    (-76., .30, -90., .18), (16., .22, -82., .20),
    (95., .46, -104., .17), (183., .20, -74., .19),
)
PUSH_STEPS = 24
SINK_STEPS = 18
SUPPLY_DONOR_SCENE = 'InsideTheDekuTree'
# Both donor placements are connected to Gohma's room respawn logic.
# Keep enough room between the live bush colliders and the courtyard wall
# for Ganondorf's one-metre-wide controller to pass either bush.
SUPPLY_BUSHES = {'MagicBush': ('Obj_MagicJar_Small', (6.2, 2.1), 13412951694392781478),
                 'ArrowBush': ('Obj_ArrowBundle_Medium', (7.6, 3.8), 2794401671936016215)}
# These offsets apply only to the desert duel. The garden keeps its
# original pair beside the tree. Leave the pillar bases and exits clear.
PILLAR_SUPPLIES = {'MagicBush': (-25.5, -27.), 'ArrowBush': (25.5, -27.)}
SUPPLY_REGROWTH_FRAMES = 480
GARDEN_TREE = 1779045507264709660
ZELDA_MAGIC = 'EftLoc_FinalBattleField_ZeldaMagic_00'
ZELDA_MAGIC_Y_OFFSET = -1.1
ESCAPE_FALLING = 'LightTemple_FinaleEscapeFalling'
FAIRY_SLOTS = {f'PlayerStatus.AssignableItem.BottleInfo.Bottle{slot}.BottleItem':
               f'LightTemple_FinaleRetryFairy{slot}' for slot in 'ABCDE'}
AMMO_NAMES = ('DekuStick', 'DekuNut', 'DekuSeed', 'Arrow_Normal', 'Bomb', 'Bombchu')
AMMO_STOCK = {f'PouchData.Item_{item}.StockNum': f'LightTemple_FinaleRetry{item}' for item in AMMO_NAMES}
EXTRA_TRANSIENT_FLAGS = (ESCAPE_FALLING, story.MAGIC_SOUND_PENDING, *FAIRY_SLOTS.values())
HEDGE_WAVE = 'LightTemple_FinaleHedgeWave'
OPENING_SHOUT = 'Ganondorf_AttackL'
MODULE = f'Logic/{AREA}.logic.module.ainb'
SUPPLY_MODULE = f'Logic/{AREA}_Supplies.logic.module.ainb'
ESCAPE_CAST_DELAY = 120
JUMP_DELAY = 120
GARDEN_FALL_HEIGHT = 40.
GARDEN_FALL_FRAMES = 120
GARDEN_FADE_LENGTH = 3
SEAL_WINDOW = 7 * 60
REQUIRED_HITS = 20
ZELDA_REQUIRED_HITS = 30
ZELDA_TELEPORT_HITS = 4
RETRY_LIFE = 40
BOTTLED_FAIRY_LIFE = 32

RETRY_TEXT = {
    'en': ('Try the battle again?', 'Try again', 'Return to Mirage Sea'),
    'de': ('Erneut kämpfen?', 'Nochmal', 'Zum Meer der Trugbilder'),
    'fr': ('Recommencer le combat ?', 'Réessayer', 'Mer des Mirages'),
    'es': ('¿Repetir el combate?', 'Reintentar', 'Mar de los Espejismos'),
    'it': ('Riprovare lo scontro?', 'Riprova', 'Mare dei Miraggi'),
}


ENDING = {
    'Mistake': 'Link, I made a mistake. I thought we’d be safe if we sealed Ganondorf in the Sacred Realm.',
    'Realm': 'But the very place we chose to imprison him was full of power. And he could draw on it.',
    'Cost': 'That’s how he became strong enough to kill you.',
    'Feast': 'I had to put it right. I went back seven years. At the feast, I planted a part of my own Light inside him.',
    'Hiding': 'For seven years, while Impa and I were in hiding, I came here almost every day.',
    'Prayers': 'I’d stand right here, between these pillars, and pray to the goddesses.',
    'Bond': 'In time, my Light became bound to this place. Even the part of it I’d left inside him.',
    'Escape': 'So when he broke free of the Sacred Realm, that Light drew him here.',
    'Weakened': 'It had already weakened him in the Realm. Here, where my Light is strongest, it took even more of his strength.',
    'Victory': 'And this time, together, we beat him.',
    'Watch': 'The sages will keep watch over him. Out here, in our world.',
    'Safety': 'It might feel more dangerous, keeping him so close. But it’s the safest way to keep this monster in check.',
    'Peace': 'We did it, Link. We achieved peace.',
    'Tomorrow': 'What are we going to do now?',
}
CLOSING = {
    'Thanks': 'Thank you so much for playing The Light Between Ages. I hope you enjoyed it.',
    'Hyraald': 'Let me know what you think\nand share your experience with others.\n- Hyraald.',
    'Congratulations': 'Congratulations, you finished the quest!',
}


def messages(language):
    retry, yes, no = RETRY_TEXT.get(language, RETRY_TEXT['en'])
    return {
        ARRIVE: heroes_call.lines({
            'Worked': 'Link, you’re still here. It worked! We changed what happened.',
            'Stew': 'That night at the feast, while Ganondorf lay helpless, I hid a little of my light inside him.',
            'Blow': 'I made it wait until the instant he wanted you dead more than anything in the world.',
            'Burst': 'When he raised his hand to finish you, the light burst free.',
            'Chance': 'He’ll follow us here. But he’ll be weak, Link. This is our chance to finish him for good.',
        }),
        ZELDA_HINT: dict(SealHint='Aim at Ganondorf himself.'),
        BREACH: dict(YouTwo='You two! You thought you could escape me?'),
        BANISH: heroes_call.lines({
            'Light': 'My light set this in motion.',
            'TakeOver': 'Link, leave the rest to me.',
            'End': 'And my light will put an end to it.',
            'Triforce': 'Link, quickly! Shoot the Triforce with a Light Arrow before he escapes!',
            'Target': 'Not the portal. The monster itself.',
        }),
        RESOLVE: {**heroes_call.lines(ENDING | CLOSING), 'Hyraald': CLOSING['Hyraald'], '0001': 'Thanks.'},
        RETRY: {'Retry': retry, '0001': yes, '0002': no},
    }


def reset(event, following):
    from light_temple import set_flag

    # The departure event still owns the player until the next scene loads.
    # Leave the chosen outfit to the normal player scheduler on arrival.
    for flag in reversed((*FLAGS, *EXTRA_TRANSIENT_FLAGS, *WARDROBE_FLAGS)):
        following = set_flag(event, 'Clear' + flag, flag, False, following)
    leave = outfit_state.write_flag(event, 'RefreshOutfitAfterGarden', outfit_state.TRACKING, False, following)
    return check_flag(event, 'WasUsingGardenWardrobe', outfit_state.GARDEN_OUTFIT_LOCK, leave, following)


def check_flag(event, name, flag, yes, no):
    return event.switch(name, 'GameDataActor', 'EventQueryIsGameDataBool',
                        {0: yes, 1: no}, {'GameDataName': flag, 'Index': -1})


def show_zelda(event, name, position, yaw, following):
    show = event.action(name + 'ShowZelda', ZELDA, 'EventTriggerSetModelAlpha', {'Alpha': 1.}, following)
    return event.action(name + 'PlaceZelda', ZELDA, 'EventTriggerWarpToTargetPosAndRot',
                        {'Position': position, 'YAngle': yaw, 'ClothWarpMode': 0}, show)


def resume(event, name, following):
    follow = event.action(name + 'PlayerCamera', 'EventCamera', 'EventChangeTemporarilyToPlayerCamera',
                          {'IsWaitEnd': False, 'EnableControle': False}, following)
    return event.action(name + 'ResetCamera', 'EventCamera', 'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                        {'CameraResetPolicy': 1, 'CameraResetInterpolateCountScale': 0.}, follow)


def resume_fight(event, layout, following, *, face='FaceTheReturningGanondorf'):
    centered = story.frame_battle_camera(event, following)
    return event.action(face, 'Player_Event', 'EventPlayerTurnAndLook',
                        {'Target': 3, 'ActorName': BOSS, 'InstanceName': '', 'WorldPos': world_point(layout, 'boss'),
                         'OffsetBase': 0, 'PosOffset': [0.] * 3, 'Direction': 0., 'TurnFaceControlType': 0,
                         'IgnoreTargetPosMove': True, 'IsDoNavi': False, 'KeepTalkWait': False, 'SlowTurn': False,
                         'UseNormalTurn': True, 'UpperASCommand': '', 'IsWaitEnd': True}, centered)


def configure_escape(chart):
    from light_temple import set_flag, wait

    chart.events.clear()
    event = EventGraph(chart)
    go = pond_round.change_scene(event, 'FallIntoTheGarden', AREA, START, boot=talk.event_name(ARRIVE), fade_out=False)
    go = story.fade(event, 'LoseSightOfTheRealm', 'Out', go, length=1)
    go = wait(event, 'LetLinkFallFromTheRealm', JUMP_DELAY, go)
    go = set_flag(event, 'FinishEscapingTheRealm', ESCAPING, False, go)
    # The falling action and the scene trigger can request this event together.
    story.finish(chart, event.switch('EscapeStillPending', 'GameDataActor', 'EventQueryIsGameDataBool',
                                    {0: go}, {'GameDataName': ESCAPING, 'Index': -1}))


def world_point(layout, name, up=0.):
    x, z = layout[name + '_xz']
    return [x, layout['floor_y'] + up, z]


def facing(source, target):
    return math.atan2(target[0] - source[0], target[2] - source[2])


def hand_shot(layout):
    from build_row import euler_matrix, local_offset, matmul, matrix_euler

    pos = world_point(layout, 'link')
    yaw = facing(pos, world_point(layout, 'zelda'))
    rotation = [0., yaw, 0.]
    eye = local_offset(pos, rotation, HAND_CAMERA_OFFSET)
    focus = local_offset(pos, rotation, HAND_AIM_OFFSET)
    # Camera-local -X projects to screen right. Use the tilted camera's up axis.
    pitch = math.atan2(eye[1] - focus[1], math.dist(eye[::2], focus[::2]))
    camera = [pitch, facing(eye, focus), 0.]
    mark = local_offset(focus, camera, [-HAND_MARK_SCREEN_RIGHT_M, HAND_MARK_SCREEN_UP_M, 0.])
    face = euler_matrix([0., facing(mark, eye), 0.])
    roll = euler_matrix([0., 0., math.radians(HAND_MARK_ROLL_DEGREES)])
    return eye, focus, mark, matrix_euler(matmul(face, roll))


def facing_shot(event, layout, name, subject, partner, eye, aim, frames, fov, following):
    from build_row import local_offset

    origin = world_point(layout, subject)
    yaw = facing(origin, world_point(layout, partner))
    rotation = [0., yaw, 0.]
    return story.shot(event, name, local_offset(origin, rotation, eye), local_offset(origin, rotation, aim),
                      frames, fov, following)


def group_shot(event, layout, name, subjects, eye_offset, height, frames, fov, following, *, wait_end=True):
    points = [world_point(layout, actor) for actor in subjects]
    center = [sum(values) / len(points) for values in zip(*points, strict=True)]
    eye = [value + offset for value, offset in zip(center, eye_offset, strict=True)]
    aim = [center[0], center[1] + height, center[2]]
    return story.shot(event, name, eye, aim, frames, fov, following, wait_end=wait_end)


def view(event, layout, name, eye, aim, frames, fov, following):
    origin = world_point(layout, 'portal')
    points = [[anchor + offset for anchor, offset in zip(origin, position, strict=True)] for position in (eye, aim)]
    return story.shot(event, name, *points, frames, fov, following)


def named_cards(event, cards):
    story.bind_nearest(event, ZELDA)
    # As in the epilogue, keep the nameplate but let the system own
    # the dialogue. Opening another page must not restart Zelda's AS.
    talk.name_dialogue(event.chart, ZELDA_SOURCE, cards=cards)


def cast(event, name, actor, key, sound, following):
    return event.action(name, actor, 'EventTriggerEmitXLink', {'ELinkKey': key, 'SLinkKey': sound}, following)


def start_organ(event, name, following, *, cue=ORGAN_CUE):
    story.bind_nearest(event, ORGAN_ACTOR)
    return cast(event, name, ORGAN_ACTOR, '', cue, following)


def stop_sound(event, name, actor, cue, following):
    story.bind_nearest(event, actor)
    return event.action(name, actor, 'EventTriggerXLinkFadeByKey',
                        {'ELinkKey': '', 'SLinkKey': cue, 'IsKill': True}, following)


def stop_organ(event, name, following):
    following = stop_sound(event, name + 'ReturnTrack', ORGAN_ACTOR, RETURN_ORGAN_CUE, following)
    return stop_sound(event, name, ORGAN_ACTOR, ORGAN_CUE, following)


def warp_player(event, name, position, yaw, following):
    return event.action(name, 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                        {'Position': position, 'YAngle': yaw, 'EnableInAir': False, 'UseDemoWait': True,
                         'ASCommand': 'EvtWait', 'ClothWarpMode': 0, 'IsWaitEnd': True}, following)


def battle_inventory(event, following, *, restore):
    from light_temple import set_flag

    mode = 'Restore' if restore else 'Record'
    for index, (stock, snapshot) in reversed(tuple(enumerate(AMMO_STOCK.items()))):
        source, destination = (snapshot, stock) if restore else (stock, snapshot)
        following = event.action(f'{mode}Ammo{index}', 'GameDataActor', 'EventTriggerCopyGameDataInt',
                                 {'SrcGameDataName': source, 'DstGameDataName': destination,
                                  'SrcGameDataIndex': -1, 'DstGameDataIndex': -1}, following)
    for slot, (bottle, snapshot) in reversed(tuple(zip('ABCDE', FAIRY_SLOTS.items(), strict=True))):
        if restore:
            fairy = event.action(f'RestoreBottledFairy{slot}', 'GameDataActor', 'EventTriggerSetGameDataEnum',
                                 {'GameDataName': bottle, 'Index': -1, 'Value': 'Fairy'}, following)
            following = event.switch(f'HadFairyInBottle{slot}', 'GameDataActor', 'EventQueryIsGameDataBool',
                                     {0: fairy, 1: following}, {'GameDataName': snapshot, 'Index': -1})
        else:
            yes = set_flag(event, f'RecordFairy{slot}', snapshot, True, following)
            no = set_flag(event, f'RecordNoFairy{slot}', snapshot, False, following)
            following = event.switch(f'CheckBottle{slot}', 'GameDataActor', 'EventQueryIsGameDataEnum',
                                     {0: yes, 1: no}, {'GameDataName': bottle, 'Index': -1, 'Value': 'Fairy'})
    return following


def return_to_shelter(event):
    import flooded_wasteland as sea
    from sea_shelter import START
    from light_temple import set_flag

    go = pond_round.change_scene(event, 'ReturnToShelter', sea.AREA, START, boot=talk.event_name(sea.ARRIVE),
                                 fade_out=False)
    go = heroes_call.step(event, heroes_call.RETURN, go)
    go = reset(event, set_flag(event, 'ResumeAsLink', outfit_state.ACTIVE, False, go))
    original = outfit_state.adult_torso(event, 'RestoreLinkAtShelter', outfit_state.OUTFITS, go)
    return check_flag(event, 'ReturnFromZeldasRound', FIRST_SEAL_FAILED, original, go)


def start_encounter(event):
    from light_temple import set_flag
    breach = set_flag(event, 'HeHasFollowedUs', AIM_FIRST, True)
    return set_flag(event, 'ClearPreviousArrow', PORTAL_HIT, False, breach)


def start_score(event, name, score, following):
    return event.action(name, 'SoundSystemActor', 'EventTriggerStartBgmSimple',
                        {'BGMName': score, 'CommandLife': 2, 'IsReleaseDucking': True}, following)


def configure_arrive(chart, layout):
    from light_temple import wait_for_loading, set_flag, wait

    pond_round.system_speaker(chart)
    worked, stew, blow, burst, chance = chart.events
    event = EventGraph(chart)
    named_cards(event, chart.events)
    battle = battle_inventory(event, start_encounter(event), restore=False)
    # The portal flares between the two shots. Restore the combat marks
    # behind the flash, leaving the central seal clear for Ganondorf.
    portal = world_point(layout, 'portal')
    link, zelda = world_point(layout, 'link', .02), world_point(layout, 'watch', ZELDA_FOOT_CLEARANCE)
    ready = heroes_call.white(event, 'FaceThePortal', 'In', wait(event, 'WatchThePortal', 72, battle))
    ready = view(event, layout, 'TheReturningThreat', [-9., 3., -5.], [-2., 1., 0.], 0, 54., ready)
    ready = show_zelda(event, 'Duel', zelda, math.degrees(facing(zelda, portal)), ready)
    ready = warp_player(event, 'TakeTheDuelLine', link, math.degrees(facing(link, portal)), ready)
    flash = heroes_call.white(event, 'LightBetweenThem', 'Out', ready)
    story.after(chance, wait(event, 'PrepareToFight', 84, flash))
    wide = group_shot(event, layout, 'TheSmallerTriforce', ('waiting', 'meeting', 'portal'),
                      [1., 5.5, -7.4], .75, 112, 60., wait(event, 'StudyTheSeal', 42, chance))
    story.after(burst, wait(event, 'AfterTheBurst', 42, wide))
    story.after(blow, wait(event, 'RecallTheBlow', 58, burst))
    story.after(stew, wait(event, 'LetTheSecretSinkIn', 58, blow))
    close = facing_shot(event, layout, 'TheHiddenLight', 'waiting', 'meeting',
                        [-1.12, 1.65, 2.45], [0., 1.45, 0.], 78, 42., wait(event, 'RememberTheFeast', 32, stew))
    story.after(worked, wait(event, 'LetLinkAnswerHerLook', 48, close))
    together = group_shot(event, layout, 'AliveTogether', ('waiting', 'meeting'),
                          [.48, 2.14, -4.65], 1.2, 96, 50., wait(event, 'MeetHerEyes', 65, worked))
    # Bound the walk so a blocked path cannot stall a boot event. Finish
    # at a precise grounded mark before cutting in to the conversation.
    meet = world_point(layout, 'meeting', .02)
    arrived = warp_player(event, 'StandBesideZelda', meet, 90., together)
    walk = event.action('WalkAcrossTheTriforce', 'Player_Event', 'EventPlayerMove', {
        'WorldPos': meet, 'MoveSpeed': 1.32, 'DecSpeedDistance': .3, 'IsSheathed': True,
        'ApplySlowMove': True, 'IsContinueMoveAnimeAfterFinish': False, 'IsWaitEnd': False,
    }, wait(event, 'CrossTheWhiteStone', 462, arrived))
    descend = group_shot(event, layout, 'FollowTheWalk', ('waiting', 'meeting'),
                         [-3., 10., -13.], .75, 450, 48., walk, wait_end=False)
    reveal = heroes_call.white(event, 'RevealDesertProvince', 'In', wait(event, 'TakeInTheCircle', 110, descend))
    reveal = start_score(event, 'StartDesertTheme', VALLEY_SCORE, reveal)
    landing = world_point(layout, 'arrival', .02)
    place = warp_player(event, 'FeetOnThePaving', landing, 90., wait(event, 'SettleOnThePaving', 18, reveal))
    wardrobe = set_flag(event, 'DirectBattleOutfits', outfit_state.GARDEN_OUTFIT_LOCK, True, place)
    dusk = event.action('DuskOnThePaving', 'EventWorldManagerController', 'EventTrigger_SetTime',
                        {'TimeHour': BATTLE_HOUR, 'TimeMin': BATTLE_MINUTE}, wardrobe)
    # Establish a world-space view immediately, before the loading fade
    # can expose a saved camera from below the elevated terrace.
    overhead = view(event, layout, 'AboveTheProvince', [0., 74., -29.], [0., 0., 0.], 0, 59.,
                    wait_for_loading(event, dusk))
    story.finish(chart, heroes_call.white(event, 'HoldTheWhiteout', 'Out', overhead))


def configure_recovery(chart):
    chart.events.clear()
    event = EventGraph(chart)
    # A save from the previous ending may already have the winning hit
    # recorded while still standing in the private combat scene.
    from shelter_replay import ensure_flags
    stage = ensure_flags(event, 'RestoreSeal', dict.fromkeys((*heroes_call.SEAL_CUES, *heroes_call.VICTORY_FLAGS), True),
                         enter_sealed_province(event))
    recover = check_flag(event, 'AlreadyStruck', heroes_call.STRUCK, stage, return_to_shelter(event))
    recover = check_flag(event, 'WonThisRun', heroes_call.WON, stage, recover)
    story.finish(chart, stop_organ(event, 'StopOrganBeforeRecovery', recover))


def clear_combat(event, following):
    from light_temple import set_flag
    from light_temple_phantom import WOUND_COUNT, HIT_STREAK
    from light_temple_realm import TELEPORT_DUE, PURSUING

    for flag in (WOUNDED, PORTAL_HIT, TELEPORT_DUE, PURSUING):
        following = set_flag(event, 'ResetCombat' + flag, flag, False, following)
    for name, counter in (('Wounds', WOUND_COUNT), ('HitStreak', HIT_STREAK)):
        following = event.action('ResetGarden' + name, 'GameDataActor', 'EventTriggerSetGameDataInt',
                                 {'GameDataName': counter, 'Index': -1, 'Value': 0}, following)
    return following


def silence_valley(event, name, following):
    return event.action(name, 'SoundSystemActor', 'EventTriggerSoundStopBgmWithFade',
                        {'BGMName': VALLEY_SCORE, 'FadeTime': .45}, following)


def configure_breach(chart, layout):
    from light_temple import DARK_MAGIC_BURST, DARK_WITNESS_MAGIC, set_flag, wait
    import light_temple_phantom as phantom

    entrance, = chart.events
    talk.name_dialogue(chart, story.GANONDORF)
    event = EventGraph(chart)
    story.bind_nearest(event, HEDGE_WAVE)
    story.bind_nearest(event, DARK_WITNESS_MAGIC)
    fight = resume_fight(event, layout, set_flag(event, 'BeginGardenBattle', BATTLING, True),
                         face='FaceGanondorfAtTheStart')
    return_camera = view(event, layout, 'DarknessRevealsTheGardenArena', [-6.2, 2.8, 2.8], [-1., .8, .55],
                         96, 60., fight)
    shake = event.action('HedgeShockwaveShake', 'EventCamera', 'EventTriggerRequestCameraShake',
                         {'ApplyType': 0, 'LoopEndCount': 1, 'Pattern': 0, 'IsRumbleController': True,
                          'Power': 1.45}, wait(event, 'AfterTheShockwave', 102, return_camera))
    erase = set_flag(event, 'RecordTheBreach', BREACHED, True, shake)
    wave = cast(event, 'BlastThroughTheGardenHedges', HEDGE_WAVE, phantom.IMPACT_EFFECT, story.MAGIC_BLAST, erase)
    origin = world_point(layout, 'portal', .6)
    for index, (dx, dz) in reversed(tuple(enumerate(((-2., 0.), (-5., -4.), (-5., 4.), (-9., 0.))))):
        pulse = cast(event, f'ShockwaveFront{index}', DARK_WITNESS_MAGIC, DARK_MAGIC_BURST, '',
                     wait(event, f'ShockwaveCrossesGarden{index}', 4, wave))
        wave = event.action(f'MoveShockwaveFront{index}', DARK_WITNESS_MAGIC, 'EventTriggerWarpToTargetPosAndRot',
                            {'Position': [origin[0] + dx, origin[1], origin[2] + dz],
                             'YAngle': 0., 'ClothWarpMode': 0}, pulse)
    charge = cast(event, 'GanondorfBreaksTheGate', HEDGE_WAVE, phantom.CHARGE_EFFECT, '',
                  wait(event, 'HoldBeforeTheGardenShockwave', 72, wave))
    story.after(entrance, charge)
    charge = wait(event, 'SeeGanondorfStepThrough', 70, entrance)
    charge = start_organ(event, 'StartOrganAtGanondorfsEntrance', charge)
    charge = silence_valley(event, 'SilenceValleyAtTheBreach', wait(event, 'LetTheValleyFade', 28, charge))
    charge = cast(event, 'HearGanondorfsEntranceBlast', HEDGE_WAVE, '', story.MAGIC_BLAST, charge)
    charge = set_flag(event, 'GanondorfEmergesFromThePortal', BOSS_PRESENT, True, charge)
    camera = group_shot(event, layout, 'GanondorfFollowsThem', ('boss', 'portal'),
                        [-2.6, 4.4, 4.45], .92, 0, 53., charge)
    story.finish(chart, set_flag(event, 'EndArrival', AIM_FIRST, False,
                                 clear_combat(event, story.stop_battle_music(event, 'ClearSacredRealmBattleMusic', camera))))


def zeldas_push(event, layout, following):
    from desert_seal import FLYING, PARK
    from light_temple import set_flag, wait
    import light_temple_phantom as phantom

    # The roaming boss can finish anywhere. Stage him on the line from
    # Zelda to the seal while the opening shot is tight on her face.
    zelda = world_point(layout, 'zelda', ZELDA_FOOT_CLEARANCE)
    seal = world_point(layout, 'portal')
    start = [(a + b) / 2 for a, b in zip(zelda, seal, strict=True)]
    start[1] = seal[1] + .03
    yaw = math.degrees(facing(seal, zelda))
    story.bind_nearest(event, FLYING)
    story.bind_nearest(event, HEDGE_WAVE)

    def place(name, actor, position, angle, next_event):
        return event.action(name, actor, 'EventTriggerWarpToTargetPosAndRot',
                            dict(Position=position, YAngle=angle, ClothWarpMode=0), next_event)

    # The colored recoil performer used at the throne has no controller
    # to catch on the paving. Return it under the stage on every attempt.
    pull = place('ClearTheSeal', FLYING, PARK, yaw, following)
    for i in reversed(range(1, SINK_STEPS + 1)):
        t = i / SINK_STEPS
        position = [seal[0], seal[1] + .55 - 4.55 * t * t, seal[2]]
        pull = place(f'SinkIntoTriforce{i:02}', FLYING, position, yaw,
                     wait(event, f'SinkFrame{i:02}', 2, pull))
    pull = cast(event, 'CollapseIntoTheSeal', HEDGE_WAVE, phantom.IMPACT_EFFECT, '',
                story.magic_sound(event, 'HearThePortalOpen', pull))
    for i in reversed(range(PUSH_STEPS + 1)):
        t = i / PUSH_STEPS
        eased = t * t * (3. - 2. * t)
        position = [a + (b - a) * eased for a, b in zip(start, seal, strict=True)]
        position[1] += .55 * eased + 1.05 * math.sin(math.pi * t)
        pull = place(f'PushGanondorfThroughTheGate{i:02}', FLYING, position, yaw,
                     wait(event, f'PushFrame{i:02}', 3, pull))
    # Keep Zelda and the start of the arc together, then pan with the
    # spell. Hold on the small Triforce as he goes through the floor.
    track = story.shot(event, 'FollowZeldasPush', [seal[0] - 2.4, seal[1] + 4.3, seal[2] + 5.3],
                       world_point(layout, 'portal', 1.25), 75, 49., pull, wait_end=False)
    swap = set_flag(event, 'DrawHimIntoTheTriforce', BOSS_PRESENT, False, track)
    # Keep both cries on the portal's voice actor through the boss swaps.
    swap = cast(event, 'CryAtZeldasGrasp', HEDGE_WAVE, '', story.LIGHT_CRY, swap)
    launch = cast(event, 'ZeldasSpellHits', BOSS, phantom.IMPACT_EFFECT, '', swap)
    magic = event.action('ZeldaOpensTheSeal', ZELDA, 'EventTriggerPlayAS',
                         {'ASName': 'Act_Magic_St', 'SlotIdx': 0, 'IsIgnoreSame': False},
                         wait(event, 'GatherTheLight', 40, launch))
    frame = group_shot(event, layout, 'ZeldaBanishesGanondorf', ('zelda', 'link', 'portal'),
                       [.5, 3.2, 8.5], 1.2, 0, 57., magic)
    stage = place('FaceZeldasSpell', BOSS, start, yaw, wait(event, 'SettleBeforeCast', 26, frame))
    stage = facing_shot(event, layout, 'ZeldaTakesAim', 'zelda', 'portal',
                        [-1.6, 1.6, 2.1], [0., 1.4, 0.], 0, 42., stage)
    return place('TurnZeldaTowardTheGate', ZELDA, zelda, math.degrees(facing(zelda, seal)), stage)


def configure_banish(chart, layout):
    from light_temple import set_flag, wait
    import light_temple_phantom as phantom

    pond_round.system_speaker(chart)
    triforce, target = chart.events
    event = EventGraph(chart)
    named_cards(event, (triforce, target))
    story.bind_nearest(event, BOSS)
    link = world_point(layout, 'link')
    portal = world_point(layout, 'portal', 1.25)
    turn = math.degrees(facing(link, portal))
    # A fresh receiver is enabled only after Ganondorf is in position.
    aim = resume(event, 'AimAtGanondorf', heroes_call.step(event, heroes_call.AIM))
    ready = story.player_animation(event, 'ZeldaLowersHerHands', 'EvtWait', aim)
    story.after(target, ready)
    reveal = view(event, layout, 'HeldInTheLight', [-3.6, 2.3, 2.2], [0., 2.34, 0.], 35, 48., target)
    held = set_flag(event, 'HoldHimThere', AIM_SEAL, True, wait(event, 'HoldAboveTheTriforce', 24, reveal))
    remove = set_flag(event, 'ExchangeBossForCaptive', BOSS_PRESENT, False, held)
    remove = set_flag(event, 'DiscardPreviousArrow', PORTAL_HIT, False, remove)
    move = story.magic_sound(event, 'HearTheLight', remove)
    move = cast(event, 'CryAboveThePortal', HEDGE_WAVE, '', story.LIGHT_CRY, move)
    origin = world_point(layout, 'boss', .03)
    for step in range(12, -1, -1):
        t = step / 12.
        eased = t * t * (3. - 2. * t)
        position = [a + (b - a) * eased for a, b in zip(origin, portal, strict=True)]
        position[1] += .62 * math.sin(math.pi * t)
        move = event.action(f'RaiseGanondorf{step:02}', BOSS, 'EventTriggerWarpToTargetPosAndRot',
                            {'Position': position, 'YAngle': -90., 'ClothWarpMode': 0},
                            wait(event, f'HoldPortalPushFrame{step:02}', 3, move))
    move = cast(event, 'MagicGathersAroundGanondorf', BOSS, phantom.DARK_ENERGY_EFFECT, '', move)
    caster_shot = group_shot(event, layout, 'SuspendHimAboveTheTriforce', ('link', 'boss', 'portal'),
                       [-4., 2.8, 6.5], .95, 0, 60., wait(event, 'ZeldasMagicTakesHold', 44, move))
    caster_shot = story.player_animation(event, 'ZeldaRaisesBothHands', 'DemoGetLoop', caster_shot, hold=True)
    caster_shot = warp_player(event, 'ZeldaFacesTheSeal', link, turn, caster_shot)
    # Link has the old seven-second window, starting after the prompt.
    # Only Zelda can pin him above the seal for the untimed body shot.
    # Pass the glow from the banishment to the armed window without a
    # dark frame. The hit receiver and countdown never run during the card.
    opened = set_flag(event, 'OpenLinksWindow', AIM_SEAL, True,
                      set_flag(event, 'EndLinkPreview', WOUNDED, False))
    ready = set_flag(event, 'ClearLinksArrow', PORTAL_HIT, False, opened)
    story.after(triforce, resume(event, 'AimAtTheTriforce', ready))
    sight = view(event, layout, 'TheOpenTriforce', [-3.6, 2.6, 2.1], [0., .18, 0.], 32, 48.,
                 wait(event, 'SeeTheTriforceLit', 30, triforce))
    first = warp_player(event, 'LinkFacesTheTriforce', link, turn, zeldas_push(event, layout, sight))
    caster = check_flag(event, 'IsItZeldasRound', FIRST_SEAL_FAILED, caster_shot, first)
    story.finish(chart, set_flag(event, 'PauseTheDuel', BATTLING, False, caster))


def enter_sealed_province(event):
    from flooded_wasteland import NOWHERE

    return pond_round.change_scene(event, 'EnterSealedProvince', NOWHERE, SEAL_START,
                                   boot=talk.event_name(REVEAL), fade_out=False)


def configure_resolve(chart, layout):
    from light_temple import set_flag, wait
    from shelter_replay import ensure_flags
    import light_temple_phantom as phantom

    pond_round.system_speaker(chart)
    persistence, takeover, challenge = chart.events
    event = EventGraph(chart)
    named_cards(event, (persistence, takeover, challenge))
    story.bind_nearest(event, HEDGE_WAVE)
    zelda = world_point(layout, 'zelda', ZELDA_FOOT_CLEARANCE)
    turn = math.degrees(facing(world_point(layout, 'standing_link'), world_point(layout, 'portal')))
    fight = clear_combat(event, resume_fight(event, layout,
                         set_flag(event, 'GanondorfReturnsToBattle', BATTLING, True)))
    fight = silence_valley(event, 'KeepTheValleyQuiet', fight)
    fourth = start_organ(event, 'ZeldasOrganTheme', fight, cue=RETURN_ORGAN_CUE)
    story.after(challenge, stop_sound(event, 'FinishLinksTheme', ORGAN_ACTOR, ORGAN_CUE, fourth))
    reveal = wait(event, 'HoldOnZeldaAfterTheFlash', 48, challenge)
    reveal = set_flag(event, 'BeginZeldasRound', FIRST_SEAL_FAILED, True, reveal)
    lead_in = 24
    end_flash = set_flag(event, 'EndTheHandoffFlash', HANDOFF_FLASH, False, reveal)
    lit = wait(event, 'HoldTheLightAfterTheSwap', HANDOFF_FLASH_FRAMES - lead_in, end_flash)
    portal_turn = math.degrees(facing(zelda, world_point(layout, 'portal')))
    handoff = warp_player(event, 'ZeldaStepsForward', zelda, portal_turn, lit)
    parked = world_point(layout, 'zelda', -4.)
    handoff = event.action('MoveHiddenZeldaOutOfPlay', ZELDA, 'EventTriggerWarpToTargetPosAndRot',
                           {'Position': parked, 'YAngle': portal_turn, 'ClothWarpMode': 0}, handoff)
    handoff = event.action('HideZeldaDuringTheFlash', ZELDA, 'EventTriggerSetModelAlpha', {'Alpha': 0.}, handoff)
    handoff = set_flag(event, 'FlashAtZeldasFeet', HANDOFF_FLASH, True,
                       wait(event, 'LetTheFlashFillTheShot', lead_in, handoff))
    # A private live torso, independent of the persistent Sheik switch.
    outfit = outfit_state.adult_torso(event, 'DressForZeldasRound', outfit_state.DRESSES.values(), handoff)
    story.after(takeover, outfit_state.remember_adult_tunic(event, 'RememberLinksBattleTunic', outfit))
    story.after(persistence, takeover)
    decide = facing_shot(event, layout, 'ZeldaMakesHerChoice', 'zelda', 'portal',
                         [-.85, 1.68, 2.35], [0., 1.33, 0.], 0, 40., persistence)
    first = warp_player(event, 'LinkStepsBack', world_point(layout, 'standing_link'), turn, decide)

    # A timeout and a successful first seal both bring him back. Read the
    # hit before clearing the counters, and let the player see him return
    # before the successful branch changes the playable character.
    watch = world_point(layout, 'watch', ZELDA_FOOT_CLEARANCE)
    missed = show_zelda(event, 'MissedSeal', watch, math.degrees(facing(watch, world_point(layout, 'portal'))), fight)
    escaped = check_flag(event, 'DidLinkSealTheTriforce', PORTAL_HIT, first, missed)
    emerge = set_flag(event, 'GanondorfBreaksFree', BOSS_PRESENT, True, wait(event, 'SeeHimReturn', 64, escaped))
    emerge = cast(event, 'HearHimReturn', HEDGE_WAVE, phantom.CHARGE_EFFECT, phantom.MAGIC_VOICE, emerge)
    success = cast(event, 'LightStrikesTheSeal', HEDGE_WAVE, phantom.IMPACT_EFFECT, '',
                   story.magic_sound(event, 'HearTheFirstSeal', wait(event, 'TheSealHolds', 95, emerge)))
    stir = check_flag(event, 'DidLinkHitTheMark', PORTAL_HIT, success, emerge)
    stir = event.action('ZeldaReleasesHerSpell', ZELDA, 'EventTriggerPlayAS',
                        {'ASName': 'Act_Magic_Ed', 'SlotIdx': 0, 'IsIgnoreSame': False}, stir)
    stir = view(event, layout, 'TheSealReopens', [-3.8, 2., 3.2], [0., .95, 0.], 0, 52., stir)
    stir = set_flag(event, 'CloseLinksWindow', AIM_SEAL, False, stir)


    # Release the wardrobe lock before the sealed province reloads.
    leave = reset(event, enter_sealed_province(event))
    finish = ensure_flags(event, 'Seal', dict.fromkeys((*heroes_call.VICTORY_FLAGS, *heroes_call.SEAL_CUES), True), leave)
    finish = heroes_call.white(event, 'LightArrowFlash', 'Out', finish)
    finish = stop_organ(event, 'SilenceTheOrgan', finish)
    finish = set_flag(event, 'ConsumeTheArrow', PORTAL_HIT, False, finish)
    finish = set_flag(event, 'DisarmTheTarget', AIM_SEAL, False, finish)
    finish = set_flag(event, 'KeepHimSuspended', SEALED, True, finish)
    story.finish(chart, check_flag(event, 'IsTheBodyTargetArmed', FIRST_SEAL_FAILED, finish, stir))


def configure_reveal(chart):
    import desert_seal
    import nowhere_terrace as terrace
    from inside_hyrule_castle import FEAST_CUE
    from light_temple import set_flag
    from carpenter_mission import COMPLETE
    from light_temple import wait, wait_for_loading
    from princess_plan import checked_step
    from shelter_replay import ensure_flags

    pond_round.system_speaker(chart)
    *lines, thanks, signed, congratulations = chart.events
    talk.name_dialogue(chart, ZELDA_SOURCE, cards=lines)
    event = EventGraph(chart)
    # The permanent throne turns toward the sand gate under black. Put Link
    # on the center tile of the approach before restoring the player camera.
    x, z = terrace.point(desert_seal.END[::2], terrace.EAST, 24.7, 0.)
    mark = [x, heroes_call.battle_layout()['floor_y'] + .15, z]
    reveal = story.fade(event, 'StayOnThePlateau', 'In', None)
    camera = resume(event, 'Stay', wait(event, 'StaySettle', 20, reveal))
    place = warp_player(event, 'FaceTheSealedKing', mark, math.degrees(facing(mark, desert_seal.END)), camera)
    release = ensure_flags(event, 'StayEpilogue', {heroes_call.EPILOGUE: False}, place)
    end = stop_sound(event, 'StayEndPrelude', PRELUDE_ACTOR, PRELUDE_CUE, release)
    close = event.action('CloseCongratulations', 'GameSystemActor', 'EventCloseMessageDialog',
                         {'IsWaitEnd': True}, end)
    pond_round.choice(congratulations, event, {0: close}, labels=(1,), name='AcknowledgeQuest')
    story.after(signed, congratulations)
    story.after(thanks, signed)
    story.bind_nearest(event, PRELUDE_ACTOR)
    prelude = cast(event, 'PlayZeldasPreludeOfLight', PRELUDE_ACTOR, '', PRELUDE_CUE, thanks)
    credit = checked_step(event, 'CompleteHeroesCall', heroes_call.JOURNAL, COMPLETE, prelude, notify=True)
    release = set_flag(event, 'ReleaseCreditsTrack', CREDITS_PLAYING, False, credit)
    silence = event.action('FadeCreditsTrack', 'SoundSystemActor', 'EventTriggerSoundStopSound',
                           {'GroupName': 'DemoDefault', 'SLinkKey': FEAST_CUE, 'FadeFrame': 90},
                           wait(event, 'LetTheCreditsFade', 90, release))
    closing = desert_seal.epilogue(event, lines, story.fade(event, 'CloseOnTheDesert', 'Out', silence, length=3))
    reveal = desert_seal.sequence(event, closing)
    # The player fired the last shot as Zelda. Restore Link in his saved
    # tunic in the same blackout as the stage reset, also on recovery.
    dress = outfit_state.adult_torso(event, 'DressLinkForTheSeal', outfit_state.OUTFITS, reveal)
    stage = ensure_flags(event, 'StageTheSeal',
                         {**dict.fromkeys(heroes_call.SEAL_CUES, True), outfit_state.ACTIVE: False,
                          outfit_state.TRACKING: False}, dress)
    # The castle's musician owns the SLink handle. Start its AI only
    # after the field music has faded and retire it before the Prelude.
    stage = set_flag(event, 'PlayCreditsTrack', CREDITS_PLAYING, True, stage)
    stage = silence_valley(event, 'QuietTheProvince', wait(event, 'ClearTheDesertTheme', 30, stage))
    cover = event.action('CoverTheSealLoad', 'UISystemActor', 'EventEventFadeOut',
                         dict(Color=1, IsWaitEnd=True, IsNoPlayAnime=True, Length=1),
                         wait_for_loading(event, stage))
    story.finish(chart, cover)


def configure_retry(chart, layout):
    from light_temple import set_flag, wait
    from light_temple_echo import set_flags

    pond_round.system_speaker(chart)
    prompt, = chart.events
    event = EventGraph(chart)
    home = event.action('RestoreHealthAtShelter', 'Player_Event', 'EventTriggerHealLifeMax', {},
                        return_to_shelter(event))
    home = event.action('StandBehindClosingBlack', 'Player_Event', 'EventPlayerStandUp', {'IsWaitEnd': True}, home)
    home = event.action('ReleaseRagdollBeforeReturning', 'Player_Event', 'EventTriggerPlayerRagdollUnpause', {}, home)
    home = event.action('EndGameOverCueForShelter', 'SoundSystemActor', 'EventTriggerSoundStopBgmWithFade',
                        {'BGMName': story.GAME_OVER_SCORE, 'FadeTime': 1.}, home)
    accept = story.fade(event, 'ReturnToTheSea', 'Out', home, length=3)
    again = story.fade(event, 'ReturnForAnotherStand', 'In', resume(event, 'Retry', start_encounter(event)), length=1)
    link, portal = world_point(layout, 'link'), world_point(layout, 'portal')
    zelda = world_point(layout, 'watch', ZELDA_FOOT_CLEARANCE)
    story.bind_nearest(event, ZELDA)
    again = event.action('ZeldaWaitsForTheFirstShotAgain', ZELDA, 'EventTriggerPlayAS',
                         {'ASName': 'Wait', 'SlotIdx': 0, 'IsIgnoreSame': False}, again)
    again = show_zelda(event, 'Restart', zelda, math.degrees(facing(zelda, portal)), again)
    again = warp_player(event, 'RestartAtTheGardenDuelLine', link, math.degrees(facing(link, portal)), again)
    again = event.action('RestoreFullMagicForTheRetry', 'GameDataActor', 'EventTriggerCopyGameDataInt',
                         {'SrcGameDataName': 'PlayerStatus.MPMax', 'DstGameDataName': 'PlayerStatus.MP',
                          'SrcGameDataIndex': -1, 'DstGameDataIndex': -1}, again)
    again = battle_inventory(event, again, restore=True)
    again = event.action('StandForTheRematch', 'Player_Event', 'EventPlayerStandUp', {'IsWaitEnd': True}, again)
    again = event.action('ReleaseRetryRagdoll', 'Player_Event', 'EventTriggerPlayerRagdollUnpause', {}, again)
    again = event.action('SetRetryHealthToTenHearts', 'Player_Event', 'EventTriggerHealLife',
                         {'Value': RETRY_LIFE}, again)
    again = set_flag(event, 'RetryAsLink', outfit_state.ACTIVE, False, again)
    again = set_flags(event, 'ResetGardenOpening', ((flag, False) for flag in
                      (AIM_FIRST, AIM_SEAL, BREACHED, FIRST_SEAL_FAILED, SEALED,
                       HANDOFF_FLASH, CREDITS_PLAYING)), clear_combat(event, again))
    original = outfit_state.adult_torso(event, 'RestoreLinkForTheRetry', outfit_state.OUTFITS, again)
    again = check_flag(event, 'DidZeldaTakeOverBeforeDefeat', FIRST_SEAL_FAILED, original, again)
    again = event.action('EndGameOverCueBeforeRestart', 'SoundSystemActor', 'EventTriggerSoundStopBgmWithFade',
                         {'BGMName': story.GAME_OVER_SCORE, 'FadeTime': .7}, again)
    again = story.fade(event, 'CutToARestart', 'Out', again, length=1)
    pond_round.choice(prompt, event, {0: again, 1: accept}, name='ChooseWhetherToTryAgain')
    prompt.data.params.data['ChoiceCancelNo'] = -1
    cue = event.action('PlayGameOverCueForRetry', 'SoundSystemActor', 'EventTriggerStartBgmSimple',
                       {'BGMName': story.GAME_OVER_SCORE, 'CommandLife': 2, 'IsReleaseDucking': True}, prompt)
    body = story.shot(event, 'GardenDefeatFromLowBesideLink', [-2.2, 1.03, 1.5], [0., .24, 0.],
                      0, 43., wait(event, 'LetLinkReachTheGround', 84, cue), actor='Player_Event')
    fall = event.action('LinkFallsInTheGarden', 'Player_Event', 'EventPlayerImmediateRagdollDown',
                        {'IsWaitEnd': False}, body)
    end = set_flag(event, 'ClearGanondorfForTheRetry', BOSS_PRESENT, False,
                   stop_organ(event, 'StopOrganForGardenDefeat', fall))
    end = set_flag(event, 'EndTheFailedGardenRound', BATTLING, False, end)
    # This map has a custom game-over event. If it is reached with a
    # fairy still bottled, spend just that bottle and resume the same round.
    revive = event.action('StandAfterBottledFairy', 'Player_Event', 'EventPlayerStandUp',
                          {'IsWaitEnd': True}, resume(event, 'BottledFairy', None))
    revive = event.action('ReleaseBottledFairyRagdoll', 'Player_Event', 'EventTriggerPlayerRagdollUnpause',
                          {}, revive)
    revive = event.action('HealFromBottledFairy', 'Player_Event', 'EventTriggerHealLife',
                          {'Value': BOTTLED_FAIRY_LIFE}, revive)
    revive = cast(event, 'PlayBottledFairyHealing', 'Player_Event', 'Healing_HP_Full', 'Healing_HP_Full', revive)
    revive = event.action('ProtectLinkAfterBottledFairy', 'Player_Event',
                          'EventTriggerPlayerSetInvincibleAfterRevivalFairy', {}, revive)
    for slot, bottle in reversed(tuple(zip('ABCDE', FAIRY_SLOTS, strict=True))):
        consume = event.action('UseBottledFairy' + slot, 'GameDataActor', 'EventTriggerSetGameDataEnum',
                               {'GameDataName': bottle, 'Index': -1, 'Value': 'Empty'}, revive)
        end = event.switch('CanReviveFromBottle' + slot, 'GameDataActor', 'EventQueryIsGameDataEnum',
                           {0: consume, 1: end}, {'GameDataName': bottle, 'Index': -1, 'Value': 'Fairy'})
    story.finish(chart, set_flag(event, 'ClearNativeGameOverTrigger', 'IsGameOverTrig', False, end))


def configure_zelda_hint(chart):
    hint, = chart.events
    # Use the same named dialogue action as the Temple of Light Zelda guides.
    talk.name_dialogue(chart, ZELDA_SOURCE)
    event = EventGraph(chart)
    ready = event.switch('IsTheFirstLightArrowPending', 'GameDataActor', 'EventQueryIsGameDataBool',
                         {0: hint}, {'GameDataName': AIM_FIRST, 'Index': -1})
    story.finish(chart, ready)


def compile_events(destination, layout):
    import pond_playarea

    definitions = {
        ESCAPE: (('Unused',), configure_escape),
        ARRIVE: (tuple(messages('en')[ARRIVE]), partial(configure_arrive, layout=layout)),
        BREACH: (('YouTwo',), partial(configure_breach, layout=layout)),
        BANISH: (('Triforce', 'Target'), partial(configure_banish, layout=layout)),
        RESOLVE: (('Light', 'TakeOver', 'End'), partial(configure_resolve, layout=layout)),
        REVEAL: ((*ENDING, *CLOSING), configure_reveal),
        RETRY: (('Retry',),
                partial(configure_retry, layout=layout)),
        RECOVER: (('Unused',), configure_recovery),
    }
    for flow, (labels, configure) in definitions.items():
        # Keep the handoff's saved message IDs when it moves to the return event.
        message = talk.message_file({REVEAL: RESOLVE, RESOLVE: BANISH}.get(flow, flow))
        talk.compile_assets(flow, destination, message, labels, configure=configure)
    pond_playarea.compile_door(ZELDA_HINT, destination, ('SealHint',), configure_zelda_hint)


class MapLogic:
    """Private placement controllers, event requests and elapsed-frame gates."""

    def __init__(self, romfs, path):
        from ainb import AINB
        from forest_temple_warp import ENTRANCE_LOGIC
        from light_temple_puzzle import FOREST_SWITCH, SPIRIT_RELAY, SPIRIT_WALL

        def read(source):
            return AINB.from_binary((romfs / source).read_bytes()).as_dict()

        self.graph = read(SPIRIT_RELAY)
        donors = self.graph['Nodes'] + read(SPIRIT_WALL)['Nodes'] + read(FOREST_SWITCH)['Nodes']
        for source in (ENTRANCE_LOGIC, SEAL_LOGIC, 'Logic/Common_FrameTimer.module.ainb'):
            donors += read(source)['Nodes']
        self.templates = {node['Name']: node for node in reversed(donors)}
        self.graph.update(Filename=Path(path).stem, Nodes=[], Modules=[], Blackboard={'F32': []})

    def node(self, template, binding=None):
        from fortress_visit import add_node

        node = add_node(self.graph, self.templates[template])
        node.update(Queries=[], Plugs={})
        for slot in node['Parameters']['Inputs'].get('Bool', ()):
            if 'Node Index' in slot:
                slot.update({'Node Index': -1, 'Output Index': 0, 'Flags': ['Uses Default']})
        if binding:
            next(field for field in node['Properties']['String']
                 if field['Name'] == 'InstanceName')['Default Value'] = binding
        return node

    @staticmethod
    def output(node, name):
        i, field = next((i, p) for i, p in enumerate(node['Parameters']['Outputs']['Bool']) if p['Name'] == name)
        field['Is Output'] = True
        return node['Node Index'], i

    def flag(self, name):
        node = self.node('HoldGameDataGetBoolSimple')
        node['Parameters']['Inputs']['Int'][0]['Default Value'] = -1
        node['Parameters']['Inputs']['String'][0]['Default Value'] = name
        return self.output(node, 'Bool')

    def gate(self, *conditions, either=False):
        node = self.node('OperateOR' if either else 'OperateAND')
        pin = node['Parameters']['Inputs']['Bool'][0]
        pin['Sources'] = [{'Node Index': index, 'Output Index': port, 'Flags': []} for index, port in conditions]
        for key in ('Node Index', 'Output Index', 'Flags'):
            pin.pop(key, None)
        node['Queries'] = list(dict.fromkeys(index for index, _ in conditions))
        node['Plugs']['Generic'] = [{'Node Index': conditions[0][0], 'Name': 'BoolMulti'}]
        return self.output(node, 'True'), self.output(node, 'False')

    def delay(self, condition, frames):
        from fortress_visit import bind_bool

        node = self.node('HoldGeneralDelayBool')
        node['Parameters']['Inputs']['Float'][0]['Default Value'] = float(frames)
        bind_bool(node, 'Bool', condition)
        return self.output(node, 'Bool')

    def controller(self, name, create, delete, *, template='ActorLogicSimpleActor', respawn=False):
        from fortress_visit import bind_bool

        node = self.node(template, name)
        bind_bool(node, 'Logic_Create', create)
        bind_bool(node, 'Logic_Delete', delete)
        if respawn:
            pulse = self.node('OperateANDPulse')
            bind_bool(pulse, 'BoolMulti', create)
            bind_bool(node, 'RespawnTrigger', self.output(pulse, 'True'))
        return node

    def request(self, flow, condition):
        from fortress_visit import bind_bool

        node = self.node('ActorLogicEventRequestActor', story.request_actor(flow))
        bind_bool(node, 'EventRequestTrigger', condition)

    def write(self, path):
        from ainb import AINB

        binary = AINB.from_dict(self.graph).to_binary()
        if AINB.from_binary(binary).to_binary() != binary:
            raise ValueError(f'Logic failed round trip: {path.name}')
        path.write_bytes(binary)


def compile_map(romfs, destination):
    from ainb import AINB
    import sea_shelter
    from flooded_wasteland import DUEL_TABLE

    logic = MapLogic(romfs, MODULE)
    first, battle, wounded, sealing, hit, sealed, takeover = map(
        logic.flag, (AIM_FIRST, BATTLING, WOUNDED, AIM_SEAL, PORTAL_HIT, SEALED, FIRST_SEAL_FAILED))
    _, link = logic.gate(takeover, takeover)
    floor, no_floor = logic.gate(sealing, link)
    body, no_body = logic.gate(sealing, takeover)
    # DrawHimIntoTheTriforce removes the wounded boss before Zelda's
    # prompt. Light only the visual here, including on Link's retries.
    boss = logic.flag(BOSS_PRESENT)
    _, paused = logic.gate(battle)
    for index in range(len(SAND_DRIFTS)):
        logic.controller(f'SandDrift{index}', battle, paused, respawn=True)
    preview, _ = logic.gate(wounded, link, logic.gate(boss)[1], paused)
    breached = logic.flag(BREACHED)
    _, before = logic.gate(breached)
    logic.controller('GreatTriforce', before, breached, respawn=True)
    # Switch on the full arena palette on the exact edge that hides the
    # crest. BATTLING drops between rounds, but the fog should persist.
    kind = 'ActorLogicEnvPaletteTimeTableChangeArea'
    donor = AINB.from_binary((romfs / sea_shelter.SHADE_SOURCE).read_bytes()).as_dict()['Nodes'][0]
    if donor['Name'] != kind or donor['Plugs']:
        raise ValueError('Unexpected desert palette controller')
    logic.templates[kind] = donor
    fog = logic.controller('DuelMist', breached, before, template=kind, respawn=True)
    inputs = fog['Parameters']['Inputs']
    inputs['String'][0]['Default Value'] = 'Work/' + DUEL_TABLE.removesuffix('.bgyml') + '.gyml'
    inputs['Float'][0]['Default Value'] = 85.
    lit, dark = logic.gate(before, preview, floor, either=True)
    logic.controller(SEALED_PORTAL, dark, lit, respawn=True)
    for binding in (PORTAL, *BEAMS):
        logic.controller(binding, lit, dark, respawn=True)
    for binding, active, inactive in ((TARGET, floor, no_floor), (SECOND_TARGET, body, no_body)):
        logic.controller(binding, active, inactive, template='ActorLogicInsideGanonCastleCore', respawn=True)
    logic.controller(BOSS, boss, logic.gate(boss, boss)[1])
    held, free = logic.gate(body, sealed, either=True)
    logic.controller('Captive', held, free)
    logic.controller(ZELDA_MAGIC, held, free)
    logic.controller(STANDING_LINK, takeover, logic.gate(takeover, takeover)[1])
    flash = logic.flag(HANDOFF_FLASH)
    logic.controller(HANDOFF_EFFECT, flash, logic.gate(flash, flash)[1])
    logic.request(BREACH, first)
    logic.request(BANISH, logic.gate(battle, wounded)[0])
    timeout = logic.gate(floor, logic.delay(floor, SEAL_WINDOW))[0]
    logic.request(RESOLVE, logic.gate(logic.gate(sealing, hit)[0], timeout, either=True)[0])
    logic.write(destination / Path(MODULE).name)
    compile_supplies(romfs, destination)
    import desert_seal
    desert_seal.compile_visibility(romfs, destination)


def compile_supplies(romfs, destination):
    from fortress_visit import bind_bool

    logic = MapLogic(romfs, SUPPLY_MODULE)
    sealed = logic.flag(SEALED)
    _, open_ = logic.gate(sealed, sealed)
    for name in SUPPLY_BUSHES:
        bush = logic.controller(name, open_, sealed)
        alive = logic.output(bush, 'Logic_Alive')
        # The Deku Tree starts the timer while the actor is absent. Dead
        # signals the cut itself and does not hold through the wait.
        _, absent = logic.gate(alive, alive)
        elapsed = logic.delay(absent, SUPPLY_REGROWTH_FRAMES)
        ready, _ = logic.gate(open_, elapsed)
        bind_bool(bush, 'RespawnTrigger', ready)
    logic.write(destination / Path(SUPPLY_MODULE).name)


def write_actor(name, source, files, actor, binary, maps, tables, resource, api, *, stock_path=None):
    """Give a private actor its own root without altering the donor pack."""
    path = f'Pack/Actor/{name}.pack.zs'
    actor_path = api.fmt.actor_path(name)
    ai_info = f'AI/AIInfo/{name}.engine__actor__AIInfo.bgyml'
    root = f'AI/{name}.root.ainb'
    if binary is not None:
        actor['Components']['AIInfoRef'] = '?' + ai_info
        files = files | {ai_info: api.byml.dumps({'RootAIRef': f'Work/AI/Root/{name}.root.ain'}), root: binary}
    files = files | {actor_path: api.byml.dumps(actor)}
    for entry in (actor_path, ai_info, root):
        if entry in files:
            resource.need(entry, len(files[entry]) + 8192)
    maps[path] = api.zsmod.sarc_pack(files)
    resource.need(path, max(len(maps[path]), resource.get(stock_path or f'Pack/Actor/{source}.pack.zs')) + 65536)
    for table in tables.values():
        donor, = [row for row in table if row['__RowId'] == source]
        table.append(dict(donor, __RowId=name))
    return path


def prepare_arrow_target(maps, tables, resource, raw, api, common):
    from encounters import clone_pack
    from light_temple_echo import actor_graph

    # A defeated native core leaves a life-zero output on its map binding.
    # Read and consume new damage on the live target instead.
    graph = actor_graph(TARGET, common)
    life = graph.native('DungeonBossCommon.action.interruptchancetime.module', 'QueryActorLife')
    struck = graph.native('AmosMoveToTarget.actionseq.root', 'QueryMathLessS32', S32=(life, 1), S32Base=(life, 0))
    heal = graph.native('Player.event.root', 'OneShotLifeSetOwnLife', SetType=1)  # Stock heal-to-max.
    register = graph.sequence(heal, graph.write(PORTAL_HIT, True))
    watch = graph.select(struck, register, graph.dummy(), hold=True)
    monitor = graph.sequence(watch, graph.wait_frames(1), loop=True)
    graph.root(graph.sequence(graph.native('Player.event.root', 'OneShotLifeSetOwnLife', SetType=1), monitor))
    receiver = graph.binary()

    def edit(source, components, param, private):
        # Fork the health and AI; the stock Light Arrow damage filter stays in place.
        private(f'AI/{source}.root.ainb', lambda _: receiver, donor='AI/Obj_InsideGanonCastle_Core.root.ainb')
        ai_info = param(f'AI/AIInfo/{source}.engine__actor__AIInfo.bgyml',
                        lambda data: data.update(RootAIRef=f'Work/AI/Root/{TARGET}.root.ain'),
                        donor=components['AIInfoRef'][1:])
        components['AIInfoRef'] = '?' + ai_info

        def receiver_life(data):
            life_path = data['LifeParameters'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
            data['LifeParameters'] = api.fmt.work(param(life_path, lambda values: values.update(MaxLife=TARGET_LIFE)))

        components['LifeRef'] = '?' + param(components['LifeRef'][1:], receiver_life)
        receiver_body(source, components, param, api, TARGET_HALF_EXTENTS)

    path, pack = clone_pack(TARGET_SOURCE, resource, tables, raw, api, edit, name=TARGET)
    maps[path] = pack
    hide_receiver(tables, api, TARGET)


def receiver_body(source, components, param, api, extents):
    """Invisible, silent arrow receiver with the solid body behind the hit box."""
    def box(shape, half, y):
        def vector(values):
            return dict(zip('XYZ', values, strict=True))

        center = (0., y, 0.)
        zero = vector((0., 0., 0.))
        w, h, d = half
        shape.clear()
        shape.update(AutoCalc={
            'Axis': zero, 'Center': vector(center),
            'Min': vector(a - b for a, b in zip(center, half, strict=True)),
            'Max': vector(a + b for a, b in zip(center, half, strict=True)),
            'Tensor': vector(((h * h + d * d) / 3., (w * w + d * d) / 3., (w * w + h * h) / 3.)),
            'Volume': 8. * w * h * d,
        }, Box=[{
            'Center': zero, 'HalfExtents': vector(half), 'MassDistributionFactor': 1.,
            'MaterialPresets': ['Material_Stone'], 'NameHash': api.byml.U32(0),
            'OffsetRotation': zero, 'OffsetTranslation': vector(center),
        }])

    model = components['ModelInfoRef'][1:]
    flat_model = param(model, lambda data: data.update(ModelProjectName='', FmdbName=''))
    components.update(ModelInfoRef='?' + flat_model, ASRef='', ASInfoRef='', ELinkRef='', SLinkRef='')

    def controller(data):
        for entry in data['ShapeNamePathAry']:
            shape_path = entry['FilePath'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
            width, height, depth = extents
            if entry['Name'] == 'Tgt':
                shape = param(shape_path, lambda data: box(data, (width, height, depth), 0.))
            else:
                shape = param(shape_path, lambda data: box(data, (width, .035, depth), -.08))
            entry['FilePath'] = api.fmt.work(shape)

    def physics(data):
        ctrl = f'Phive/ControllerSetParam/{source}.phive__ControllerSetParam.bgyml'
        updated = param(ctrl, controller)
        key, = [key for key, value in data.items() if isinstance(value, str) and 'ControllerSetParam' in value]
        data[key] = api.fmt.work(updated)

    components['PhysicsRef'] = '?' + param(components['PhysicsRef'][1:], physics)


def hide_receiver(tables, api, name):
    target_row = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)
    target_row.update(ModelProjectName='', FmdbName='', AnimationResources=[])
    # The invisible receivers must not inherit Core_Loop or Core_Beat
    # through ActorInfo even though their component refs are already blank.
    target_row.pop('SLinkUserName', None)
    target_row.pop('ELinkUserName', None)


def prepare_actors(layout, maps, tables, resource, raw, api):
    import character_idle
    import garden_combat_watch
    import kakariko_zelda
    from encounters import clone_pack
    from lake_talk import make_speaker
    from light_temple_echo import actor_graph, Graph, IDLES, MODELS
    import light_temple_phantom as phantom
    from mansion_garden import RELIEF
    import pond_playarea

    def unpack(data):
        sarc = api.zstool.Sarc(data)
        return {item: sarc.read(item) for item in sarc.names()}

    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    native_path = f'Pack/Actor/{phantom.ACTOR}.pack.zs'
    files = unpack(maps[native_path])
    original = api.byml.loads(files[api.fmt.actor_path(phantom.ACTOR)])
    overrides = {f'AI/{name}.event.root.ainb': api.zstool.Sarc(raw(f'Pack/Actor/{name}.pack.zs'))
                 for name in ('GameSystemActor', 'GameDataActor', 'SoundSystemActor')}

    class Templates:
        def read(self, path):
            if path in overrides:
                return overrides[path].read(path)
            return files[path] if path in files else common.read(path)

    template = Templates()
    rematch = phantom.battle_graph(template, world_point(layout, 'arena'), garden_bounds=layout['garden_bounds'],
                                   garden_spawn=world_point(layout, 'boss', phantom.FOOT_CLEARANCE),
                                   garden_fallback=world_point(layout, 'link', phantom.FOOT_CLEARANCE))
    original['Components'].pop('DropRef', None)
    write_actor(BOSS, phantom.ACTOR, files, original, rematch, maps, tables, resource, api)
    prepare_arrow_target(maps, tables, resource, raw, api, common)

    # Use the same model-free event performer as the garden's spell effects.
    emitter = story.MAGIC_SOUND_ACTOR
    emitter_files = unpack(maps[f'Pack/Actor/{emitter}.pack.zs'])
    emitter_actor = api.byml.loads(emitter_files.pop(api.fmt.actor_path(emitter)))
    for reference in ('SLinkRef', 'AIInfoRef'):
        emitter_files.pop(emitter_actor['Components'][reference][1:])
    emitter_files.pop(f'AI/{emitter}.root.ainb')
    for name, user in ((ORGAN_ACTOR, ORGAN_SLINK_USER), (PRELUDE_ACTOR, PRELUDE_SLINK_USER)):
        sound = f'Component/SLink/{name}.engine__component__SLinkParam.bgyml'
        param = api.byml.dumps({'UserName': user})
        resource.need(sound, len(param) + 8192)
        actor = copy.deepcopy(emitter_actor)
        actor['Components']['SLinkRef'] = '?' + sound
        ai = actor_graph(name, template)
        if name == ORGAN_ACTOR:
            binary = garden_combat_watch.build(ai)
        else:
            ai.root(ai.dummy())
            binary = ai.binary()
        write_actor(name, emitter, emitter_files | {sound: param}, actor, binary, maps, tables, resource, api)
        info, = [row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name]
        info['SLinkUserName'] = user
        if name == ORGAN_ACTOR:
            info['CalcRadius'] = max(info['CalcRadius'], 90.)
            info['LoadRadius'] = max(info['LoadRadius'], 190.)

    # Include the fade and handle release in the 2:37 start-to-start interval.
    import inside_hyrule_castle as castle
    play = CREDITS_LOOP_FRAMES - castle.FEAST_FADE_FRAMES - castle.CREDITS_RESET_FRAMES
    info = castle.write_credits_actor(CREDITS_ACTOR, play, maps, tables, resource, raw, api)
    info['CalcRadius'] = max(info['CalcRadius'], 90.)
    info['LoadRadius'] = max(info['LoadRadius'], 190.)

    voice_path = f'Pack/Actor/{phantom.OPENING_VOICE}.pack.zs'
    voice_files = unpack(maps[voice_path])
    voice = api.byml.loads(voice_files[api.fmt.actor_path(phantom.OPENING_VOICE)])
    voice['Components']['ELinkRef'] = '?' + phantom.EFFECT_PARAM
    voice_files[phantom.EFFECT_PARAM] = files[phantom.EFFECT_PARAM]
    write_actor(HEDGE_WAVE, phantom.OPENING_VOICE, voice_files, voice, None, maps, tables, resource, api)

    maps.update(api.static_props.make(PORTAL, RELIEF, None, tables, resource, raw, api,
                                     radii={'calc': 45., 'display': 45., 'load': 60.})[0])
    from ainb import AINB

    zelda_files = unpack(raw(f'Pack/Actor/{ZELDA_SOURCE}.pack.zs'))
    zelda_actor = api.byml.loads(zelda_files[api.fmt.actor_path(ZELDA_SOURCE)])
    # The stationary story double inherits cloth, swish and footstep
    # events. Keep her voice and visuals, with spell audio on the separate
    # magic emitter. Leave the stock actor and its SLink bank unchanged.
    zelda_actor['Components'].update(AttentionSenderRef='', BeforehandLoadEventRef='',
                                     SLinkRef='', SoundFootStepRef='')
    stand = character_idle.graph('Wait')
    stand['Filename'] = ZELDA + '.root'
    write_actor(ZELDA, ZELDA_SOURCE, zelda_files, zelda_actor, AINB.from_dict(stand).to_binary(),
                maps, tables, resource, api)
    zelda_row, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == ZELDA)
    zelda_row.pop('SLinkUserName', None)
    # Zelda's cutscene-specific event performer and scheduler stay on her model.
    # A standard interaction actor owns the Talk reservation and event request.
    maps.update(pond_playarea.door_pack(ZELDA_HINT, tables, resource, raw, api,
                                      {'calc': 30., 'display': 30., 'load': 45.}, invisible=True))

    idle = character_idle.graph(IDLES[0])
    idle['Filename'] = STANDING_LINK + '.root'
    link_pack = make_speaker(STANDING_LINK, MODELS[0], kakariko_zelda.LINK_SHAPE, IDLES[0],
                             {f"AI/{idle['Filename']}.ainb": AINB.from_dict(idle).to_binary()},
                             tables, resource, raw, api, passive=True)
    # Keep both story actors loaded from the opposite side of the arena.
    for row in tables[api.fmt.ACTORINFO]:
        if row['__RowId'] in (ZELDA, STANDING_LINK):
            for key, radius in (('CalcRadius', 90.), ('DisplayRadius', 100.), ('LoadRadius', 125.)):
                row[key] = max(row[key], radius)
    path, = link_pack
    members = unpack(link_pack[path])
    kakariko_zelda.standing_link_cloth(STANDING_LINK, members, tables, resource, raw, api)
    maps[path] = api.zsmod.sarc_pack(members)
    resource.need(path, len(maps[path]) + 65536)

    relief = api.zstool.Sarc(raw(f'Pack/Actor/{RELIEF}.pack.zs'))
    material_as = api.byml.loads(relief.read(api.fmt.actor_path(RELIEF)))['Components']['ASRef']
    for name in (SEALED_PORTAL, HAND_MARK):
        packs, _ = api.static_props.make(name, RELIEF, None, tables, resource, raw, api,
                                         radii={'calc': 45., 'display': 45., 'load': 60.})
        path, data = next(iter(packs.items()))
        members = unpack(data)
        actor_path = api.fmt.actor_path(name)
        actor = api.byml.loads(members[actor_path])
        idle = character_idle.graph('Unlit')
        idle['Filename'] = name + '.root'
        ai_info = f'AI/AIInfo/{name}.engine__actor__AIInfo.bgyml'
        ai_path = f'AI/{name}.root.ainb'
        actor['Components'].update(AIInfoRef='?' + ai_info, ASRef=material_as)
        if name == HAND_MARK:
            actor['Components']['EventPerformerRef'] = voice['Components']['EventPerformerRef']
            event_performer = actor['Components']['EventPerformerRef'].removeprefix('?')
            members[event_performer] = voice_files[event_performer]
        members[actor_path] = api.byml.dumps(actor)
        members[ai_info] = api.byml.dumps({'RootAIRef': f'Work/AI/Root/{name}.root.ain'})
        members[ai_path] = AINB.from_dict(idle).to_binary()
        maps[path] = api.zsmod.sarc_pack(members)
        for new in (path, actor_path, ai_info, ai_path):
            resource.need(new, len(maps[path] if new == path else members[new]) + 65536)


def seal_lighting(maps, resource, api):
    import mansion_garden as garden

    # All local light now belongs to the switchable relief and its beams.
    light_path = api.LIGHT_SCENE.format(AREA)
    maps[light_path] = api.byml.dumps(garden.outdoor_light_base(maps, api))
    resource.need(light_path, len(maps[light_path]) + 65536)
    return light_path


def place_supplies(static, layout, used, srts, raw, api, scene_path, *, area=AREA):
    from adult_world import copy_placement
    from fortress_visit import work_path

    if area == AREA:
        x, z = layout['arena_xz']
    else:
        tree, = [actor for actor in static['Actors'] if actor['Hash'] == GARDEN_TREE]
        x, _, z = tree['Translate']
    source_path = scene_path(SUPPLY_DONOR_SCENE, 'Static')
    source = {actor['Hash']: actor for actor in api.byml.loads(raw(source_path))['Actors']}
    references = []
    report = []
    for name, (drop, (dx, dz), source_hash) in SUPPLY_BUSHES.items():
        if area == AREA:
            dx, dz = PILLAR_SUPPLIES[name]
        donor = source[source_hash]
        link, = donor['Links']
        stump = source[link['Dst']]
        position = [x + dx, layout['floor_y'] + .02, z + dz]
        bush = copy_placement(donor, f'{area}/{name}', used, srts, api)
        helper = copy_placement(stump, f'{area}/{name}Stump', used, srts, api)
        # Both stock actors share the same transform. Only the cuttable actor
        # belongs to the AI group, as in the Deku Tree.
        bush.update(Translate=position, Rotate=[0.] * 3, Dynamic={'Drop__DropActor': drop},
                    Links=[dict(link, Src=bush['Hash'], Dst=helper['Hash'])])
        helper.update(Translate=position, Rotate=[0.] * 3, SRTHash=bush['SRTHash'])
        helper.pop('Dynamic', None)
        static['Actors'].extend((bush, helper))
        references.append({'Id': name, 'Path': name, 'Reference': api.byml.U64(bush['Hash'])})
        report.append(dict(name=name, hash=int(bush['Hash']), stump=int(helper['Hash']), drop=drop,
                           position=position, source_scene=source_path, source_hash=source_hash))
    static['AiGroups'].append({'Hash': api.windmill_elevator.fresh_id(f'{area}/Supplies', used),
                               'Logic': work_path(SUPPLY_MODULE), 'References': references})
    return report


def add_scene(layout, static, dynamic, *, settings, registry, starts, start_template, portal,
              maps, tables, resource, raw, api, scene_path, banc_path):
    import garden_organ
    from carpenter_mission import BOOTUP
    from light_temple import DARK_WITNESS_MAGIC
    from farore_well import identity, place_start
    from fortress_visit import work_path
    from lake_details import place
    from kakariko_zelda import LINK_MODEL, LINK_SHAPE
    from light_temple_zelda import place_magic
    import mansion_garden as garden

    import sea_shelter
    from flooded_wasteland import NOWHERE, DUEL_WORLD, DUEL_TABLE, INTRO_TABLE, PHANTOM_SKY
    from community_hall import PLAYER_BARRIER
    from kings_second_helping_finale import STANDING_ROOT
    import light_temple_phantom as phantom
    bank = raw(garden_organ.BANK)
    maps[garden_organ.BANK] = garden_organ.with_cue_gains(
        bank, ORGAN_SLINK_SOURCE, ORGAN_SLINK_USER, {ORGAN_CUE: ORGAN_GAIN, RETURN_ORGAN_CUE: RETURN_ORGAN_GAIN})
    resource.need(garden_organ.BANK, len(maps[garden_organ.BANK])
                  + max(resource.get(garden_organ.BANK) - len(bank), 65536))
    # A private copy of Desert Province, before ordinary crossings are
    # installed. Keep the terrain, relief, both rings and physical paving.
    for scene in (static, dynamic):
        scene['Actors'] = [a for a in scene['Actors'] if a['Gyaml'] not in
                           ('StartPos', 'HountedWasteland_Cucci', 'AnchorAction1')]
        scene.setdefault('AiGroups', [])
    used, srts = identity((static, dynamic))
    references = []

    def spawn(actor, name, position, rotation=None, scale=None, *, controlled=False, params=None):
        info = place(dynamic, actor, f'{AREA}/{name}', position, rotation or [0.] * 3,
                     scale or [1.] * 3, used, srts, api)
        if params:
            dynamic['Actors'][-1]['Dynamic'] = params
        if controlled:
            references.append({'Id': name, 'Path': name, 'Reference': api.byml.U64(info['hash'])})
        return info

    starts[AREA] = {}
    landing = world_point(layout, 'arrival', .02)
    zelda = world_point(layout, 'waiting', ZELDA_FOOT_CLEARANCE)
    arrival = place_start(starts[AREA], START, f'{AREA}/{START}', static, dynamic, landing,
                          [0., facing(landing, zelda), 0.], api, template=start_template)
    starts[AREA][''] = dict(starts[AREA][START])
    zelda_yaw = [0., facing(zelda, landing), 0.]
    spawn(ZELDA, ZELDA, zelda, zelda_yaw)
    fountain = world_point(layout, 'portal')
    link_spot = world_point(layout, 'watch', .02)
    standing_link = spawn(STANDING_LINK, STANDING_LINK, link_spot,
                          [0., facing(link_spot, fountain), 0.], controlled=True)
    flash = place_magic(dynamic, AREA, HANDOFF_EFFECT, world_point(layout, 'zelda', HANDOFF_EFFECT_HEIGHT),
                        [0., facing(zelda, world_point(layout, 'portal')), 0.], used, srts, api)
    references.append({'Id': HANDOFF_EFFECT, 'Path': HANDOFF_EFFECT, 'Reference': api.byml.U64(flash['hash'])})
    seal = world_point(layout, 'portal')
    boss = spawn(BOSS, BOSS, world_point(layout, 'boss', .03), [0., -math.pi / 2, 0.], controlled=True)
    # The target is an upright, Light-Arrow-only receiver across his body.
    # Its bottom edge must clear the floor relief.
    captive = world_point(layout, 'portal', 1.25)
    rotation = [0., math.pi, 0.]
    pivot = api.local_offset(captive, rotation, [-v for v in STANDING_ROOT])
    spawn(phantom.STANDING_ACTOR, 'Captive', pivot, rotation, controlled=True)
    floor_target = spawn(TARGET, TARGET, world_point(layout, 'portal', .19), controlled=True)
    target = spawn(TARGET, SECOND_TARGET, [seal[0] - .25, seal[1] + 2.62, seal[2]],
                   [0., 0., math.pi / 2], [.83, 1., .57], controlled=True)
    model, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == garden.RELIEF)
    relief_rotation = [-math.pi / 2, math.pi, 0.]
    position = api.static_props.fit(model, seal[::2], seal[1] + .16, relief_rotation, portal['scale'], api)
    from desert_seal import FLYING, PARK
    spawn(FLYING, 'PortalRecoil', PARK)
    from nowhere_terrace import CREST, MIST, INNER_TORCH_RADIUS, point as rim_point
    # Remove the free-roam volume so the arrival stays clear and neither
    # of the two battle layers is overridden at the centre.
    mist, = (a for a in static['Actors'] if a['Gyaml'] == 'VolumeFogArea' and a['Dynamic']['FogParams'] == MIST)
    static['Actors'].remove(mist)
    crest, = (a for a in static['Actors'] if a['Gyaml'] == CREST)
    static['Actors'].remove(crest)
    dynamic['Actors'].append(crest)
    references.append(dict(Id='GreatTriforce', Path='GreatTriforce', Reference=crest['Hash']))
    for relief in (PORTAL, SEALED_PORTAL):
        spawn(relief, relief, position, relief_rotation, portal['scale'], controlled=True)
    for name, beam, height in zip(BEAMS, portal['beams'].values(), (5.6, -.10), strict=True):
        spawn(beam['actor'], name, world_point(layout, 'portal', height), beam['rotation'], beam['scale'], controlled=True)
    spawn(ZELDA_MAGIC, ZELDA_MAGIC, world_point(layout, 'portal', 2.62 + ZELDA_MAGIC_Y_OFFSET), controlled=True)
    # Confine this fight to the playable centre, including the passages
    # through the circle. Free exploration has no such inner barriers.
    for axis in (0, 2):
        for i, edge in enumerate(layout['garden_bounds'][axis // 2]):
            pos, size = list(seal), [16., 6., 16.]
            pos[axis], size[axis] = edge, .3
            spawn(PLAYER_BARRIER, f'DuelBoundary{axis}_{i}', pos, scale=size)
    spawn(HEDGE_WAVE, HEDGE_WAVE, world_point(layout, 'portal', .26), scale=[2.6] * 3)
    spawn(DARK_WITNESS_MAGIC, DARK_WITNESS_MAGIC, world_point(layout, 'portal', .26), scale=[2.6] * 3)
    spawn(story.MAGIC_SOUND_ACTOR, story.MAGIC_SOUND_ACTOR, world_point(layout, 'portal', 1.))
    organ = spawn(ORGAN_ACTOR, ORGAN_ACTOR, world_point(layout, 'arena', 1.))
    prelude = spawn(PRELUDE_ACTOR, PRELUDE_ACTOR, world_point(layout, 'portal', 1.))
    # Block eager creation on entry as well as turning every drift off
    # between rounds. Keep the visual-only stock effect out of free roam.
    from pedestal_quest import presence
    weather = spawn(sea_shelter.SHADE_ACTOR, 'DuelMist', seal, scale=[100.] * 3, controlled=True)
    dynamic['Actors'][-1]['Presence'] = presence(BREACHED)
    source_path = scene_path('DesertColossus_Adult', 'Static')
    fog, = (a for a in api.byml.loads(raw(source_path))['Actors']
             if a['Hash'] == SAND_SOURCE and a['Gyaml'] == SAND_FOG)
    drifts = []
    for index, (angle, up, yaw, scale) in enumerate(SAND_DRIFTS):
        x, z = rim_point(seal[::2], math.radians(angle), INNER_TORCH_RADIUS, 0.)
        point = [x, seal[1] + up, z]
        drifts.append(spawn(fog['Gyaml'], f'SandDrift{index}', point,
                            [0., math.radians(yaw), 0.], [scale] * 3, controlled=True))
        dynamic['Actors'][-1]['Presence'] = presence(BATTLING)
    supplies = place_supplies(static, layout, used, srts, raw, api, scene_path)
    for flow in (BREACH, BANISH, RESOLVE):
        spawn('EventRequestActor', story.request_actor(flow), seal, controlled=True,
              params={'RequestEventName': talk.event_name(flow)})

    work = f'Work/Banc/Scene/LightTemple/{AREA}.bcett.json'
    dynamic['AiGroups'].append({'Hash': api.windmill_elevator.fresh_id(f'{AREA}/Flow', used),
                               'Logic': work_path(MODULE), 'References': references})
    settings = copy.deepcopy(settings)
    # This separate arena does not share the province's field map.
    settings.update(AreaIndex=0)
    settings.pop('WorldMapLocationType', None)
    settings.update(Banc={'Main': work}, WorldMgrName=api.fmt.work(DUEL_WORLD), IsEnableBakeTextureLOD=False,
                    LocationalLightScenePlacement=api.fmt.work(seal_lighting(maps, resource, api)))
    # The valley and colossus share desert night sounds. Give the
    # private arena no ambient bed, and start its music in the event.
    quiet = api.zstool.Sarc(raw(BOOTUP)).read('Sound/Scenery/None.game__sound__SceneryParam.bgyml')
    settings['SoundSceneryName'] = api.byml.loads(quiet)['Label']
    for layer, data in zip(('Static', 'Dynamic'), (static, dynamic), strict=True):
        data['FilePath'] = work
        path = scene_path(AREA, layer)
        maps[path] = api.byml.dumps(data)
        resource.need(path, len(maps[path]) + 65536)
    path = banc_path(AREA)
    maps[path] = api.byml.dumps(settings)
    resource.need(path, len(maps[path]) + 8192)
    donor, = [r for r in registry if r['__RowId'] == NOWHERE]
    registry.append(dict(donor, __RowId=AREA, BancMain=work,
                         SoundSceneryName=settings['SoundSceneryName'], IsEnabledTimeSound=False))
    paths = (MODULE, SUPPLY_MODULE, *(talk.flow_path(flow) for flow in FLOWS if flow != ESCAPE))
    for path in paths:
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 65536)
    game_over = api.byml.loads(raw(GAME_OVER_LIST))
    game_over['GameOverEvents'].append({
        'BeforehandLoadGameData': BATTLING, 'PlayGameData': BATTLING,
        'EventName': f'Work/Event/EventSetting/{talk.event_name(RETRY)}.engine__event__EventSettingParam.gyml',
    })
    maps[GAME_OVER_LIST] = api.byml.dumps(game_over)
    resource.need(GAME_OVER_LIST, len(maps[GAME_OVER_LIST]) + 8192)
    return {'scene': AREA, 'arrival': int(arrival), 'portal': seal, 'boss': boss, 'source': NOWHERE,
            'standing_link': dict(standing_link, actor=STANDING_LINK, model=LINK_MODEL, collision_shape=LINK_SHAPE),
            'handoff_flash': dict(flash, visibility_flag=HANDOFF_FLASH, frames=HANDOFF_FLASH_FRAMES),
            'volume_fog': dict(world=DUEL_WORLD, intro_table=INTRO_TABLE, table=DUEL_TABLE, source=PHANTOM_SKY,
                               flag=BREACHED, area=weather, floor_y=layout['floor_y']),
            'sand_fog': dict(placements=drifts, actor=SAND_FOG, flag=BATTLING,
                              source_scene=source_path, source_hash=fog['Hash']),
            'supplies': supplies, 'captive': captive, 'arrow_target': target, 'triforce_target': floor_target,
            'organ': dict(organ, actor=ORGAN_ACTOR, slink_user=ORGAN_SLINK_USER, cue=ORGAN_CUE,
                          return_cue=RETURN_ORGAN_CUE, gain=ORGAN_GAIN, return_gain=RETURN_ORGAN_GAIN,
                          start_event=BREACH, stop_event=RESOLVE),
            'prelude': dict(prelude, actor=PRELUDE_ACTOR, slink_user=PRELUDE_SLINK_USER, cue=PRELUDE_CUE),
            'escape_grace_frames': ESCAPE_CAST_DELAY, 'escape_fall_frames': JUMP_DELAY,
            'duel_outfit': outfit_state.DUEL_MODEL,
            'required_hits': REQUIRED_HITS, 'zelda_required_hits': ZELDA_REQUIRED_HITS,
            'zelda_hits_per_teleport': ZELDA_TELEPORT_HITS, 'seal_frames': SEAL_WINDOW,
            'retry_hearts': RETRY_LIFE // 4, 'flows': {flow: talk.event_name(flow) for flow in FLOWS}}
