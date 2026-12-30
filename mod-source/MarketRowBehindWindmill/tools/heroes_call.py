"""The Heroes' Call. The two saved journals meet at the shelter and split at the feast."""
from pathlib import Path
from textwrap import fill
import math

import carpenter_mission as mission
import character_talk as talk
import outfit_state as outfit
import pond_round
import waystone_travel as travel

TAG = 'HeroesCall'
STARTED, RETURNING, RESCUING, STRUCK = (TAG + part for part in ('Started', 'Return', 'Rescue', 'Struck'))
FLAGS = (STARTED, RETURNING, RESCUING, STRUCK)
# Append lifetime unlocks separately to keep the original save slots stable.
TEMPLE_CLEARED = TAG + 'TempleCleared'
FINISHED_ONCE = TAG + 'FinishedOnce'
WON = TAG + 'WonThisRun'
VICTORY_FLAGS = (STRUCK, FINISHED_ONCE, WON)
TRAVEL_HINT_PENDING = TAG + 'TravelHintPending'
MIGRATION_BLOCKERS = (STARTED, TEMPLE_CLEARED, STRUCK, FINISHED_ONCE)
GARDEN, TEMPLE, SEA, PLAN, RETURN, DUEL, AIM = (
    'GardenDoor', 'TempleOfLight', 'MirageSea', 'PrincessPlan', 'SecondChance', 'DesertProvince', 'LightArrow')
JOURNAL = mission.Mission(TAG, "The Heroes' Call", .385, tuple(
    mission.Stage(step, objective, body, (), '') for step, objective, body in (
        (GARDEN, 'Restore the garden’s light.',
         'Enter the garden behind the windmill in Kakariko. Speak to all six sages to uncover the Triforce.'),
        (TEMPLE, 'Enter the Temple of Light.',
         'Your Light Arrow woke the Triforce. Check it and follow the sages to the Sacred Realm.'),
        (SEA, 'Speak to Sheik in Mirage Sea.',
         'Sheik pulled you out of the battle. Find her at the tent and hear her plan.'),
        (PLAN, 'Proceed with the Princess’s Plan.',
         'Follow The Princess’s Plan. Play the Song of Time to return to the shelter in Mirage Sea.'),
        (RETURN, 'Let Zelda and Link meet at Mirage Sea.',
         'Meet by the tent. As Link, speak to Zelda. As Sheik, speak to Link and choose “Share the plan.” Be ready to fight.'),
        (DUEL, 'Stand against Ganondorf.',
         'Zelda’s light has bought you one more chance. Face Ganondorf together in Desert Province.'),
        (AIM, 'Aim at Ganondorf.',
         'Ganondorf is suspended above the Triforce. Strike him with a Light Arrow.'),
    )), 'The sages keep watch over Ganondorf in Desert Province. Together, Link and Zelda have brought peace to Hyrule.', '')

WAKE = TAG + '_Wake'
IGNITE = TAG + '_Light'
MODULE = 'Logic/HeroesCall_Garden.logic.module.ainb'
GARDEN_LINK = 'HeroesCall_GardenLink'
FLOWS = (WAKE, IGNITE, GARDEN_LINK)
DONORS = {talk.event_name(WAKE): 'FaroreWindArrive', talk.event_name(IGNITE): 'ShadowTemple_Gimmick_Departure'}
AWAKENING = {
    'Link': 'Link? Oh, thank the goddesses. I was beginning to think I’d brought you back too late.',
    'Death': 'You died, Link. I could feel you through our bond... and then you were gone.',
    'Rage': 'In that same instant, I felt Ganondorf’s rage grow beyond all measure.',
    'Rescue': 'I reached back through time. I caught you just before the blow fell and brought you here.',
    'Hide': 'This is Mirage Sea. Impa and I spent most of our years in hiding here. She always left that lamp burning for me.',
    'Plan': 'If you face him again, he’ll do exactly what he did before. So I have to get to him first. And I know how.',
    'Song': 'Remember the Song of Time. Wherever you are, play it to come back here.',
    'Offer': 'Link... may I take over from here?',
}
REUNION = {
    'Continue': 'Shall I tell you about my plan?',
    'Prepare': 'I can send you back to that moment in the Temple of Light. Be ready to fight the instant you arrive.',
    'Different': 'I promise you, Link. This time will be different.',
    'Return': 'Shall I send you back?',
    'AsSheik': 'Link needs to be the one who goes back. Ask him to take over when you’re ready.',
}
CHOICES = {'0001': 'Yes.', '0002': 'Not yet.'}


def lines(cards):
    return {key: fill(text, 42, break_long_words=False) for key, text in cards.items()}


def messages():
    return {WAKE: lines(AWAKENING) | CHOICES, IGNITE: {'Unused': ' '}}


def step(event, stage, following=None):
    if stage in (SEA, PLAN):
        from princess_plan import checked_step
        return checked_step(event, 'HeroesCall' + stage, JOURNAL, stage, following)
    return event.action('HeroesCall' + stage, 'ChallengeSystemActor', 'EventTriggerProgressChallengeStep',
                        mission.progress_params(JOURNAL, stage), following)


def begin(event, following):
    from kings_second_helping import flag, set_flag
    from light_temple import FINISHED_ONCE
    from mansion_garden_sages import PORTAL_OPEN

    first = flag(event, 'RecognizeOldTriforce', PORTAL_OPEN, step(event, TEMPLE, following),
                 step(event, GARDEN, following))
    first = set_flag(event, 'HearTheCall', STARTED, first)
    resume = flag(event, 'AlreadyHeardTheCall', STARTED, following, first)
    return flag(event, 'AlreadyReachedTheRealm', FINISHED_ONCE, following, resume)


def white(event, name, direction, following):
    return event.action(name, 'UISystemActor', 'EventEventFade' + direction,
                        dict(Color=1, IsWaitEnd=True, IsNoPlayAnime=False, Length=2), following)


def configure_ignite(chart):
    import light_temple_realm_story as story
    from light_temple import set_flag
    from mansion_garden_sages import PORTAL_OPEN
    from light_temple_finale import PORTAL_HIT

    chart.events.clear()
    event = travel.EventGraph(chart)
    chime = event.action('TheLightReturns', 'SoundSystemActor', 'EventTriggerSoundReadRiddle',
                         {'BgmReadRiddleType': 0}, step(event, TEMPLE))
    light = set_flag(event, 'LightTheTriforce', PORTAL_OPEN, True, chime)
    story.finish(chart, set_flag(event, 'ConsumeTheArrow', PORTAL_HIT, False, light))


def configure_wake(chart):
    import kakariko_zelda as guide
    import light_temple_finale as finale
    import light_temple_realm_story as story
    import princess_plan as plan
    from kings_second_helping import set_flag
    from light_temple import wait, wait_for_loading

    cards = dict(zip(AWAKENING, chart.events, strict=True))
    pond_round.system_speaker(chart)
    talk.name_dialogue(chart, guide.SOURCE)
    event = travel.EventGraph(chart)
    finish = plan.shelter_replay.finish_replay(event, SEA)
    back = story.return_to_player(event, story.fade(event, 'RevealTheShelter', 'In', finish))
    back = set_flag(event, 'EndRescue', RESCUING, back, value=False)
    after_swap = set_flag(event, 'ResetRescuedOutfit', outfit.TRACKING, back, value=False)
    after_swap = set_flag(event, 'RescuedOutfitReady', outfit.SWAPPING, after_swap, value=False)
    accept = plan.begin(event, step(event, PLAN, after_swap))
    accept = set_flag(event, 'UnlockCompanionTravel', outfit.COMPANIONS, accept)
    accept = set_flag(event, 'TakeOverAsSheik', outfit.ACTIVE, accept)
    accept = outfit.adult_torso(event, 'WearSheiksTunic', outfit.OUTFITS.values(), accept)
    accept = outfit.remember_adult_tunic(event, 'RememberTheRescuedTunic', accept)
    accept = set_flag(event, 'RescuedOutfitChanging', outfit.SWAPPING, accept)
    # Both replies end on the dry side of the tent entrance. Declining
    # leaves the same Sheik available for the ordinary, repeatable handoff.
    def leave(name, following):
        from sea_shelter import centre_player
        move = centre_player(event, name + 'StepOutside', following)
        return story.fade(event, name + 'Cover', 'Out', move)

    pond_round.choice(cards['Offer'], event, {0: leave('Accept', accept), 1: leave('Wait', step(event, SEA, back))},
                      labels=(1, 2), default=1, name='LetSheikTakeOver')
    two = story.shot(event, 'TheShelterBed', [17.6, 107.75, -96.55], [15.7, 107.53, -96.25], 0, 62.,
                     white(event, 'BackThroughTime', 'In', cards['Link']))
    # The shelter group owns the single stationary bedside placement. Do
    # not also bind and warp an event double during the scene change.
    place = wait(event, 'LetTheBedsideSettle', 20, two)
    place = outfit.write_flag(event, 'RescuedLinkReady', outfit.SWAPPING, False, place)
    place = outfit.adult_torso(event, 'WakeAsLink', outfit.OUTFITS, place)
    from kings_second_helping import DONE, STARTED as CASTLE_STARTED
    fresh = dict.fromkeys((CASTLE_STARTED, DONE, *plan.SAVED, plan.SENT, *RESCUE_CLEAR), False)
    fresh.update({RESCUING: True, outfit.SWAPPING: True})
    place = plan.shelter_replay.ensure_flags(event, 'FreshRescue', fresh, place)
    place = plan.shelter_replay.verify_arrival(event, SEA, place)
    story.finish(chart, white(event, 'HoldRescueWhite', 'Out', wait_for_loading(event, place)))


def compile_assets(romfs, destination):
    import kakariko_zelda as guide
    from playable_sheik import configure_garden_link
    from light_temple import FINISHED_ONCE
    import light_temple_finale as finale
    from mansion_garden_sages import PORTAL_OPEN, ROCK, UNCOVERED
    for flow, cards, configure in ((WAKE, tuple(AWAKENING), configure_wake), (IGNITE, ('Unused',), configure_ignite)):
        talk.compile_assets(flow, destination, talk.message_file(flow), cards, configure=configure)
    talk.compile_assets(GARDEN_LINK, destination, talk.message_file(guide.LINK), ('Restore',),
                        configure=configure_garden_link)
    logic = finale.MapLogic(romfs, MODULE)
    lit = logic.flag(PORTAL_OPEN)
    _, dark = logic.gate(lit, lit)
    _, adult = logic.gate(logic.flag(travel.ERA))
    arrows = logic.flag(guide.LIGHT_ARROWS)
    uncovered = logic.flag(UNCOVERED)
    logic.controller(ROCK, *logic.gate(dark, logic.gate(uncovered)[1]), respawn=True)
    waiting, _ = logic.gate(adult, dark, uncovered)
    ready, hidden = logic.gate(waiting, arrows)
    # While playing as Link, Sheik gives the hint. As Sheik, check the seal.
    sheik = logic.flag(outfit.ACTIVE)
    logic.controller(guide.STUCK, *logic.gate(ready, sheik), respawn=True)
    logic.controller(finale.TARGET, ready, hidden, template='ActorLogicInsideGanonCastleCore', respawn=True)
    logic.request(IGNITE, logic.gate(ready, logic.flag(finale.PORTAL_HIT))[0])

    # The swap warps both actors before committing ACTIVE. Keep the
    # incoming speaker available under the fade, just like at the tent.
    swapping = logic.flag(outfit.SWAPPING)
    offer, _ = logic.gate(logic.gate(sheik)[1], swapping, either=True)
    companion, _ = logic.gate(sheik, swapping, either=True)
    logic.controller(guide.SHEIK, *logic.gate(waiting, offer), respawn=True)
    # Sheik can collect the arrows or light the portal while exploring.
    # Preserve the route back to Link until the temple rescue takes over.
    _, before_rescue = logic.gate(logic.flag(FINISHED_ONCE))
    logic.controller(guide.LINK, *logic.gate(adult, before_rescue, companion), respawn=True)
    logic.write(destination / Path(MODULE).name)


def add_garden(dynamic, portal, rock, floor, used, srts, maps, resource, api):
    from fortress_visit import work_path
    from lake_details import place
    import light_temple_finale as finale
    from light_temple_realm_story import request_actor
    from pedestal_quest import presence
    from mansion_garden_sages import PORTAL_OPEN, ROCK

    for path in (MODULE, *map(talk.flow_path, FLOWS)):
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 65536)
    x, z = portal['center_xz']
    dark = place(dynamic, finale.SEALED_PORTAL, TAG + '/Dark', portal['position'], portal['rotation'],
                 portal['scale'], used, srts, api)
    dynamic['Actors'][-1]['Presence'] = presence(PORTAL_OPEN, negated=True)
    import kakariko_zelda as guide
    check = place(dynamic, guide.STUCK, TAG + '/Check', [x, floor + .35, z], [0.] * 3, [1.] * 3, used, srts, api)
    dynamic['Actors'][-1]['Presence'] = presence(PORTAL_OPEN, negated=True)
    dark.update(check=check, light_arrows=guide.LIGHT_ARROWS, speakers={})
    refs = [dict(Id=key, Path=key, Reference=api.byml.U64(item['hash']))
            for key, item in ((guide.STUCK, check), (ROCK, rock))]
    # Keep the shot from the west entrance to the emblem unobstructed.
    for name in (guide.SHEIK, guide.LINK):
        speaker = place(dynamic, name, TAG + '/' + name, [x - 1., floor, z + 2.6],
                        [0., -math.pi / 2., 0.], [1.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Name'] = name
        dark['speakers'][name] = speaker
        refs.append(dict(Id=name, Path=name, Reference=api.byml.U64(speaker['hash'])))
    for actor, binding in ((finale.TARGET, finale.TARGET), ('EventRequestActor', request_actor(IGNITE))):
        item = place(dynamic, actor, TAG + '/' + binding, [x, floor + .19, z], [0., portal['rotation'][1], 0.],
                     [1.] * 3, used, srts, api)
        if actor == 'EventRequestActor':
            dynamic['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(IGNITE)}
        refs.append(dict(Id=binding, Path=binding, Reference=api.byml.U64(item['hash'])))
    dynamic.setdefault('AiGroups', []).append(dict(Hash=api.windmill_elevator.fresh_id(TAG, used),
                                                  Logic=work_path(MODULE), References=refs))
    portal['dark'] = dark
    portal['target'] = refs[0]['Reference']


def at_reunion(event, pending, otherwise):
    # Match the outdoor guide's offer. Both the bed and Impa also exist
    # outside this step, and Link shares his talk flow with Kakariko.
    import mirage_swim
    from kings_second_helping import DONE, flag

    unbeaten = flag(event, 'SealedInDesert', STRUCK, otherwise, pending)
    returned = flag(event, 'FinishedPrincessPlan', DONE, unbeaten, otherwise)
    adult = event.switch('ReunionAsAdult', 'Player_Event', 'EventQueryPlayerIsChild',
                         {0: otherwise, 1: returned})
    return flag(event, 'AtSeaShelter', mirage_swim.IN_SEA, adult, otherwise)


def rematch(event, *, fade_out=True):
    import light_temple_realm as realm
    import light_temple_finale as finale
    import pond_prize
    from light_temple_phantom import WOUND_COUNT, HIT_STREAK
    from kings_second_helping import set_flag
    from light_temple_realm_story import ensure_one_heart

    target = pond_round.change_scene(event, 'ReturnToTheFatalMoment', realm.AREA, realm.START,
                                     boot=talk.event_name(realm.ARRIVAL), fade_out=False)
    if fade_out:
        target = white(event, 'ReturnToTheFatalMomentFade', 'Out', target)
    target = ensure_one_heart(event, 'ReadyForTheDuel', target)
    for name in (WOUND_COUNT, HIT_STREAK):
        target = pond_prize.set_int(event, 'Reset' + name, name, 0, target)
    for flag in realm.FLAGS:
        target = set_flag(event, 'Reset' + flag, flag, target, value=False)
    return set_flag(event, 'SecondChance', RETURNING, finale.reset(event, target))


# A cleared temple permits companions on a replay. The first defeat
# still rescues Link, including when a legacy save skipped the entry warp.
RESCUE_CLEAR = (travel.ERA, outfit.ACTIVE, outfit.PLAY_ZELDA, outfit.TRACKING, outfit.TRACKING_CHILD)


def wake_at_sea(event, name):
    import flooded_wasteland as sea

    from shelter_replay import ensure_flags

    load = pond_round.change_scene(event, name, sea.AREA, 'ReturnFromDreamWorld',
                                   boot=talk.event_name(WAKE), fade_out=False)
    return ensure_flags(event, name + 'Departure', {
        **dict.fromkeys(RESCUE_CLEAR, False), RESCUING: True, outfit.SWAPPING: True,
    }, load)


def rescue(event, fallen, wake):
    import flooded_wasteland as sea
    import light_temple_realm_story as story
    from light_temple import FINISHED_ONCE, wait
    from mansion_garden_sages import PORTAL_OPEN
    from kings_second_helping import set_flag, bind_navi, flag
    from princess_plan import BEGUN
    from sea_shelter import START

    bind_navi(event, wake)
    load = wake_at_sea(event, 'SheikPullsLinkBack')
    # Returning through the ordinary floor menu can replay the defeat.
    # Never overwrite the active princess quest or bind a missing Sheik.
    replay = pond_round.change_scene(event, 'ReturnAfterReplay', sea.AREA, START,
                                     boot=talk.event_name(sea.ARRIVE), fade_out=False)
    # The reset pot already records the tunic before the checkpoint.
    # A natural defeat needs the same snapshot before changing maps.
    other = outfit.remember_adult_tunic(event, 'RescueCompanion', load, as_sheik=True)
    other = set_flag(event, 'KeepCompanionChoice', outfit.COMPANIONS, other)
    link = outfit.remember_adult_tunic(event, 'RescueLink', load)
    first = flag(event, 'FallenAsSheik', outfit.ACTIVE, other,
                 flag(event, 'FallenAsZelda', outfit.PLAY_ZELDA, other, link))
    load = flag(event, 'AlreadyHandedOver', BEGUN, replay, first)
    alive = story.ensure_one_heart(event, 'SaveLinksLife', load)
    release = event.action('ReleaseFallenLink', 'Player_Event', 'EventTriggerPlayerRagdollUnpause', {}, alive)
    story.after(wake, white(event, 'SheiksRescue', 'Out', release))
    camera = story.shot(event, 'NaviInTheDark', [-.72, .24, .92], [0., .02, 0.], 0, 42.,
                        story.fade(event, 'FindNavi', 'In', wait(event, 'NaviHovers', 32, wake)), actor='Npc_Navi')
    camera.data.params.data.update(IsAtVectorReferenceActorPosOnce=False, IsPosVectorReferenceActorPosOnce=False)
    stop = event.action('EndTheGameOverCue', 'SoundSystemActor', 'EventTriggerSoundStopBgmWithFade',
                        {'BGMName': story.GAME_OVER_SCORE, 'FadeTime': 1.3}, camera)
    rescue = set_flag(event, 'KeepTheGardenLit', PORTAL_OPEN, stop)
    from shelter_replay import ensure_flags
    rescue = ensure_flags(event, 'FloorSeven', {FINISHED_ONCE: True, TEMPLE_CLEARED: True}, rescue)
    story.after(fallen, wait(event, 'HoldOnTheFallenHero', 65, rescue))


def stage_shelter(static, ids, tent, x, y, z, api):
    from lake_details import place
    from pedestal_quest import presence
    import light_temple_finale as finale
    import kings_second_helping as q

    parts = {}
    for actor, position, yaw in (
        (finale.ZELDA, [15.79, 106.29, -95.45], -176.),
        (q.plan.IMPA, [x - 3.2, y + .05, z - 1.7], 46.),
    ):
        parts[actor] = place(static, actor, TAG + '/' + actor, position, [0., math.radians(yaw), 0.],
                             [1.] * 3, *ids, api)
        static['Actors'][-1]['Name'] = actor
        if actor == finale.ZELDA:
            static['Actors'][-1]['Presence'] = presence(RESCUING)
    tent.update(story=parts, bed_check=talk.event_name(q.TENT_BED))


# Reuse Zelda's native light at successively smaller radii at the feast,
# and run the same sequence in reverse at the fatal blow.
RADII = (.22, .39, .60, .88, 1.24, 1.7, 2.26, 3.)
LIGHTS = tuple(TAG + 'Glow' + str(i) for i in range(len(RADII)))
SPELL = TAG + 'Spell'
RISING, INVOKING = TAG + 'RaiseThrone', TAG + 'CallSages'
CASTLE_CUES = (*LIGHTS, SPELL)
IN_COLOR = TAG + 'KingInColor'
EPILOGUE = TAG + 'Epilogue'
SEAL_CUES = (RISING, INVOKING, IN_COLOR, EPILOGUE)
TRANSIENT = (*CASTLE_CUES, *SEAL_CUES)


def place_light(scene, center, used, srts, api):
    from lake_details import place
    from pedestal_quest import presence
    from light_temple_finale import ZELDA_MAGIC
    x, y, z = center
    for scale, flag in zip(RADII, LIGHTS, strict=True):
        # The effect's origin is below its bright core.
        place(scene, ZELDA_MAGIC, flag, [x, y - 1.1 * scale, z], [0.] * 3, [scale] * 3, used, srts, api)
        scene['Actors'][-1]['Presence'] = presence(flag)


def light(event, following, *, expand, cry=None, roar_source=None):
    import light_temple_phantom as phantom
    import light_temple_realm_story as story
    from light_temple import wait, set_flag
    order = LIGHTS if expand else LIGHTS[::-1]
    for i, flag in reversed(tuple(enumerate(order))):
        off = set_flag(event, flag + 'Off', flag, False, following)
        if cry is not None and flag == LIGHTS[5]:
            from light_temple_realm_story import after
            off = after(cry, wait(event, 'HoldHisReaction', 48, off))
        if expand and flag == LIGHTS[-1]:
            off = white(event, 'BlindedByTheLight', 'Out', off)
        if expand:
            # Linger at the first glimmer, then accelerate into the whiteout.
            duration = (42, 30, 24, 21, 18, 18, 15, 54)[i]
        else:
            duration = 32 if i == 0 else 14
        if roar_source is not None and flag == LIGHTS[-1]:
            # Split the existing hold. Carry the defeat cry into the whiteout.
            off = wait(event, 'HoldFinalBurst', 18, off)
            off = event.action('GanondorfsLastScream', phantom.OPENING_VOICE, 'EventTriggerEmitXLink',
                               {'ELinkKey': '', 'SLinkKey': story.FINAL_CRY}, off)
            off = event.action('BringFinalScreamForward', phantom.OPENING_VOICE, 'EventTriggerWarpToTargetPosAndRot',
                               {'Position': roar_source, 'YAngle': 0., 'ClothWarpMode': 0}, off)
            duration -= 18
        hold = wait(event, flag + 'Hold', duration, off)
        if cry is not None and flag == LIGHTS[3]:
            hold = event.action('GanondorfCriesOut', phantom.OPENING_VOICE, 'EventTriggerEmitXLink',
                                {'ELinkKey': '', 'SLinkKey': story.LIGHT_CRY}, hold)
        following = set_flag(event, flag + 'On', flag, True, hold)
    return following


def second_blow(event, taunt, cry, config):
    import light_temple_finale as finale
    import light_temple_phantom as phantom
    import light_temple_realm_story as story
    from light_temple import wait, set_flag
    from light_temple_realm import FLOOR_Y

    x, z = config['phantom_xz']
    story.bind_nearest(event, phantom.OPENING_VOICE)
    load = pond_round.change_scene(event, 'BreakThroughToDesertProvince', finale.AREA, finale.START,
                                   boot=talk.event_name(finale.ARRIVE), fade_out=False)
    load = set_flag(event, 'EndSecondVisit', RETURNING, False, step(event, DUEL, load))
    # Finish the knockdown under white, before loading a different floor.
    stand = event.action('StandInTheWhiteout', 'Player_Event', 'EventPlayerStandUp', {'IsWaitEnd': True}, load)
    release = event.action('ReleaseLinkInTheLight', 'Player_Event', 'EventTriggerPlayerRagdollUnpause', {},
                           story.ensure_one_heart(event, 'SurviveTheBlow', stand))
    # Keep the last burst visible through the whiteout.
    eye = [x - 5.2, FLOOR_Y + 2., z + 3.4]
    focus = [x, FLOOR_Y + 1.4, z]
    # As in the fairy banishment, bring just the sound toward the listener.
    source = [a + .12 * (b - a) for a, b in zip(eye, focus, strict=True)]
    burst = light(event, release, expand=True, cry=cry, roar_source=source)
    sound = story.magic_sound(event, 'TheLightBreaksFree', burst)
    # Start the four seconds when his laugh fires, independent of how
    # long the player reads the taunt. Pull back as the light expands.
    pull = story.shot(event, 'TheLightSpreads', eye, focus, 192, 53., sound, wait_end=False)
    laugh = event.action('OneLastLaugh', phantom.OPENING_VOICE, 'EventTriggerEmitXLink',
                         {'ELinkKey': '', 'SLinkKey': story.LAUGH}, wait(event, 'HisLaughBreaks', 240, pull))
    story.after(taunt, laugh)
    camera = story.shot(event, 'SomethingInsideHim', [x - 3.2, FLOOR_Y + 1.6, z + 2.1],
                        [x, FLOOR_Y + 1.32, z], 72, 47., wait(event, 'LookDownAtLink', 45, taunt))
    return story.stop_battle_music(event, 'SilenceTheDuel', camera)


def battle_layout():
    # Keep the authored cameras and the live actor graph in the same frame
    # as the centre of Desert Province's raised tile terrace.
    # The uppermost overlapping central course is at 117.343 m.
    return dict(floor_y=117.343, portal_xz=[44., -4.], link_xz=[38., -4.],
                arrival_xz=[33., -6.], meeting_xz=[42.5, -6.], waiting_xz=[45.5, -6.],
                zelda_xz=[35., -1.6], standing_link_xz=[38., -8.], boss_xz=[43., -4.],
                # Left north arch, inside the torch pair but behind the duel barrier.
                watch_xz=[40.3, -39.],
                arena_xz=[44., -4.], garden_bounds=([13., 75.], [-35., 27.]))
