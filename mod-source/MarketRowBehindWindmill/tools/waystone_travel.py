"""Build waystone, Scarecrow’s Song and Song of Time travel."""
import io
from pathlib import Path

ADULT = 'HyruleField_Adult'
CHILD = 'HyruleField_Child'
START = 'FairyWaystone'
FOREST_COMPLETE = 'SageOfForest_IsCompleted_Exp'
ERA = 'Sequence_IsChildhood'
FIRST_RETURN = 'Market_Adult_Firsttime_GobacktoChild'
EQUIPPED_SWORD = 'PlayerStatus.EquipWeapon'
KOKIRI_SWORD = 'Weapon_Sword_Kokiri'
MASTER_SWORD = 'Weapon_Sword_Master'
SONG_FLOW = 'Event/EventFlow/Dm_SY_Ocarina.bfevfl'
SONG_CARD = 'Lakeside'
TIME_SONG = 4
SCARECROW = 12
YES, NO = 2, 1
LINK_TRAVELER, ZELDA_TRAVELER, SHEIK_TRAVELER = 3, 4, 5
TRAVELERS = {LINK_TRAVELER: 'Link', ZELDA_TRAVELER: 'Zelda', SHEIK_TRAVELER: 'Sheik'}


def select_era(graph, name, child, adult):
    return graph.switch(name, 'GameDataActor', 'EventQueryIsGameDataBool', {0: child, 1: adult},
                        {'GameDataName': ERA, 'Index': -1})


def song_file(romfs):
    for path in (SONG_FLOW + '.zs', SONG_FLOW):
        if (romfs / path).is_file():
            return path
    return None


class EventGraph:
    def __init__(self, chart):
        self.chart = chart

    def actor(self, name):
        from evfl.actor import Actor
        from evfl.common import ActorIdentifier
        from evfl.container import Container

        existing = next((a for a in self.chart.actors if a.identifier.name == name), None)
        if existing is not None:
            return existing
        actor = Actor()
        actor.identifier = ActorIdentifier(name)
        actor.concurrent_clips = 1
        actor.params = Container()
        actor.params.data = {key: val for key, val in self.chart.actors[0].params.data.items()
                             if key != 'ExceptionalBindType'}
        if name == 'Player_Event':
            actor.params.data.update(ExceptionalBindType=4, BindTargetActorNameComponent='Player')
        self.chart.actors.append(actor)
        return actor

    def append(self, name, data, params=None):
        from evfl.container import Container
        from evfl.event import Event

        if params:
            data.params = Container()
            data.params.data = params
        event = Event()
        event.name, event.data = name, data
        self.chart.events.append(event)
        return event

    def command(self, actor_name, command, commands):
        from evfl.common import StringHolder
        from evfl.util import make_rindex

        actor = self.actor(actor_name)
        values = getattr(actor, commands)
        index = next((v for v in values if v.v == command), None)
        if index is None:
            index = StringHolder(command)
            values.append(index)
        return make_rindex(actor), make_rindex(index)

    def action(self, name, actor, command, params, following=None):
        from evfl.event import ActionEvent
        from evfl.util import make_index

        data = ActionEvent()
        data.actor, data.actor_action = self.command(actor, command, 'actions')
        data.nxt = make_index(following)
        return self.append(name, data, params)

    def switch(self, name, actor, command, cases, params=None):
        from evfl.event import SwitchEvent
        from evfl.util import make_rindex

        data = SwitchEvent()
        data.actor, data.actor_query = self.command(actor, command, 'queries')
        data.cases = {value: make_rindex(event) for value, event in cases.items()}
        return self.append(name, data, params)

    def call(self, name, chart, entry, params=None, following=None):
        from evfl.event import SubFlowEvent
        from evfl.util import make_index

        data = SubFlowEvent()
        data.res_flowchart_name, data.entry_point_name = chart, entry
        data.nxt = make_index(following)
        return self.append(name, data, params)


def cover_arrival(event, ready, *, white=False):
    """Keep the event layer opaque while the independent loading overlay closes."""
    from light_temple import keep_screen_black, wait_for_loading

    loaded = wait_for_loading(event, ready)
    if white:
        return event.action('KeepScreenWhite', 'UISystemActor', 'EventEventFadeOut',
                            dict(Color=1, IsWaitEnd=True, IsNoPlayAnime=True, Length=0), loaded)
    return keep_screen_black(event, loaded)


def settle_arrival(event, reveal, *, camera='RestoreFreeCamera'):
    """Finish the outgoing stride and settle the follow camera under cover."""
    from light_temple import wait

    follow = event.action('FollowLanding', 'EventCamera', 'EventChangeTemporarilyToPlayerCamera',
                          {'IsWaitEnd': False, 'EnableControle': False}, wait(event, 'SettleLanding', 8, reveal))
    reset = event.action(camera, 'EventCamera', 'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                         {'CameraResetPolicy': 1, 'CameraResetInterpolateCountScale': 0.}, follow)
    idle = event.action('StandAtLanding', 'Player_Event', 'EventPlayerWait', {'IsWaitEnd': False}, reset)
    return event.action('LoadLanding', 'GameSystemActor', 'EventTraverseAroundAndWaitCreateActor',
                        {'IsFastLoad': True, 'IsWaitEnd': True}, idle)


def configure_arrival(chart, *, reveal_name):
    from evfl.util import make_index
    from light_temple_realm_story import fade

    chart.events.clear()
    event = EventGraph(chart)
    ready = settle_arrival(event, fade(event, reveal_name, 'In'))
    chart.entry_points[0].main_event = make_index(cover_arrival(event, ready))
    chart.actors.pop(0)


def offer_time_travel(graph, cards):
    from evfl.util import make_index
    import character_talk as talk
    from kings_second_helping import flag
    from light_temple import wait
    import outfit_state
    import pond_round
    import kings_second_helping as castle

    def offer_character(name, card, fallback=None):
        # The garden can unlock both forms long before the princess quest.
        # Old saves may still have the outfit or quest but no lifetime bit.
        for key, suffix in ((outfit_state.COMPANIONS, 'Companions'), (outfit_state.ACTIVE, 'WearingCostume'),
                            (castle.plan.FINISHED_ONCE, 'PastPlan'), (castle.STARTED, 'CastleStarted'),
                            (castle.plan.READY, 'LearnedTravel'), (castle.plan.BEGUN, 'PrincessPlanStarted'),
                            (castle.DONE, 'FinishedPlan')):
            fallback = flag(graph, name + suffix, key, card, fallback)
        return fallback

    def character_choice(label, is_child, as_link, as_companion, as_zelda=None):
        import heroes_call

        card = cards[label]
        cases = {0: as_link, 1: as_companion}
        labels = (LINK_TRAVELER, ZELDA_TRAVELER if is_child else SHEIK_TRAVELER)
        pond_round.choice(card, graph, cases, name=label + 'Answer', labels=labels)
        card.data.params.data['ChoiceCancelNo'] = -1
        if is_child:
            return card

        # Use the same localized prompt and the same final seal as the
        # resting princess at sea. Never add an adult option to a child card.
        final = graph.action(label + 'WithZelda', talk.STARTER, talk.ACTION, dict(card.data.params.data))
        pond_round.choice(final, graph, {**cases, 2: as_zelda}, name=label + 'FinalAnswer',
                          labels=(*labels, ZELDA_TRAVELER))
        final.data.params.data['ChoiceCancelNo'] = -1
        return flag(graph, label + 'Sealed', heroes_call.STRUCK, final, card)

    def departure(target):
        to_child = target == CHILD
        name = 'ToChild' if to_child else 'ToAdult'
        boot = outfit_state.CHILD_ARRIVAL if to_child else outfit_state.ADULT_ARRIVAL
        traveler = 'Zelda' if to_child else 'Sheik'
        reserve = graph.action(name + 'Reload', 'GameSystemActor', 'EventReserveBancChange', {
            'IsWaitEnd': True, 'IsStartOnEvent': False, 'NextBanc': target, 'NextStartPos': START,
            'FadePattern': 1, 'BootEventName': talk.event_name(boot), 'EventStarterName': '', 'IsItemWarp': False,
            'NextPosition': [0., 0., 0.], 'NextStartRot': [0., 0., 0.],
        })
        # The next player and field are selected from the committed era.
        reserve = wait(graph, name + 'CommitEra', 2, reserve)
        if to_child:
            reserve = graph.action(name + 'RememberReturn', 'GameDataActor', 'EventTriggerSetGameDataBool',
                                   {'GameDataName': FIRST_RETURN, 'Index': -1, 'Value': True}, reserve)
        set_era = graph.action(name + 'Age', 'GameDataActor', 'EventTriggerSetGameDataBool',
                               {'GameDataName': ERA, 'Index': -1, 'Value': to_child}, reserve)

        def leave(prefix, following):
            clear = outfit_state.clear_departing_costume(graph, prefix, is_child=not to_child, following=following)
            return graph.action(prefix + 'Fade', 'UISystemActor', 'EventEventFadeOut',
                                {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}, clear)

        as_link = outfit_state.write_flag(graph, name + 'SelectLink', outfit_state.ACTIVE, False, set_era)
        companion_prefix = name + 'As' + traveler
        companion = outfit_state.write_flag(graph, name + 'Select' + traveler, outfit_state.ACTIVE, True, set_era)
        as_zelda = None
        if not to_child:
            # Remove the child head before committing the new identity. All
            # three adults share the same era, clock, spawn and arrival event.
            select = outfit_state.select_adult_zelda(graph, name, set_era)
            as_zelda = leave(name + 'AsZelda', select)
        age = 'Child' if to_child else 'Adult'
        card = character_choice(f'Choose{age}Traveler', to_child,
                                leave(name + 'AsLink', as_link), leave(companion_prefix, companion), as_zelda)
        depart = offer_character(name, card, leave(name, set_era))
        if not to_child:
            return depart
        # Child Link can return as Sheik too. Save adult Link's live tunic
        # for either choice, leaving Sheik's own menu selection intact.
        remember = outfit_state.remember_traveler_tunic(graph, name, depart)
        depart = flag(graph, 'AlreadyTravelingAsSheik', outfit_state.ACTIVE, depart, remember)
        timer = graph.switch('TimeTravelTimerIdle', 'ChallengeSystemActor', 'EventQueryMiniGameTimerIsCounting',
                             {1: depart})
        return graph.action('TimeTravelWarnTimedTrade', 'EventSystemActor', 'EventTransition', {
            'IsWaitEnd': True, 'SpecialEventActionType': 1, 'FadeInTypeEventEnd': 2,
            'EventName': 'SubEvent_TimerCheck_ToChild',
        }, timer)

    here_cards = {}

    def stay(is_child):
        age = 'Child' if is_child else 'Adult'
        as_link = outfit_state.change_here(graph, f'Stay{age}AsLink', is_child=is_child, active=False)
        as_companion = outfit_state.change_here(graph, f'Stay{age}InCostume', is_child=is_child, active=True)
        as_zelda = None if is_child else outfit_state.travel_as_zelda(graph, at_stone=True)
        card = character_choice(f'Choose{age}Here', is_child, as_link, as_companion, as_zelda)
        here_cards[is_child] = card
        return offer_character(f'Stay{age}', card)

    for card, target in (('BecomeChild', CHILD), ('BecomeAdult', ADULT)):
        choice = cards[card].data
        choice.params.data.update(ChoiceNumber=2, ChoiceLabel1=YES, ChoiceLabel2=NO,
                                  ChoiceDefaultNo=1, ChoiceCancelNo=1, EndDialogOption=2)
        choice.nxt = make_index(graph.switch(card + 'Answer', 'GameSystemActor', 'EventQueryTalkChoice2',
                                             {0: departure(target), 1: stay(is_child=target == ADULT)}))
    # Before the Forest Temple, allow a same-age change only.
    here = select_era(graph, 'LockedCurrentEra', here_cards[True], here_cards[False])
    cards['TimeLocked'].data.nxt = make_index(offer_character('Locked', here))
    select_age = select_era(graph, 'CurrentEra', cards['BecomeAdult'], cards['BecomeChild'])
    return graph.switch('TimeTravelUnlocked', 'GameDataActor', 'EventQueryIsGameDataBoolExp',
                        {0: select_age, 1: cards['TimeLocked']}, {'GameDataName': FOREST_COMPLETE})


def scripted_replay(chart):
    from evfl.event import ActionEvent, SubFlowEvent, SwitchEvent

    # Free play and NPC lessons also replay songs with PlayAuto. Only the
    # scripted ocarina spots dispatch on the recommended melody immediately after it.
    calls = [event.data for event in chart.events if isinstance(event.data, SubFlowEvent)
             and event.data.res_flowchart_name in ('', chart.name) and event.data.entry_point_name == 'PlayAuto'
             and event.data.nxt.v is not None and isinstance(event.data.nxt.v.data, SwitchEvent)
             and event.data.nxt.v.data.actor_query.v.v == 'EventQueryIsRecommendedMelody']
    if len(calls) != 1 or calls[0].nxt.v.data.cases.keys() != {0, 1}:
        raise ValueError('Expected the scripted ocarina replay and its two result branches')
    play_auto, = calls
    cleanup = {}
    for case, result in play_auto.nxt.v.data.cases.items():
        data = result.v.data
        if (not isinstance(data, SwitchEvent) or data.actor_query.v.v != 'EventQueryMelodyTypeForNormal'
                or SCARECROW not in data.cases):
            raise ValueError('Expected a scripted Scarecrow’s Song result')
        replay = data.cases[SCARECROW].v.data
        if (not isinstance(replay, ActionEvent) or replay.actor_action.v.v not in ('EventWait', 'EventWaitFrameOrSkip')
                or replay.params.data.get('Frames') != 80 or replay.nxt.v is None):
            raise ValueError('Expected the native Scarecrow’s Song replay and cleanup')
        following = replay.nxt.v
        if isinstance(following.data, ActionEvent) and following.data.actor_action.v.v == 'EventCloseMessageDialog':
            following = following.data.nxt.v
        cleanup[case] = following
    return play_auto, cleanup


def unused_time_replay(free, scripted):
    """Find the shared unrequested Song of Time replay, never the puzzle result."""
    from evfl.event import ActionEvent

    unused = free.cases[1].v
    if unused is not scripted.cases[1].v:
        raise ValueError('Expected the same unused-song dispatch in free and scripted play')
    wait = unused.data.cases[TIME_SONG].v
    for branch in (free, scripted):
        if branch.cases[0].v.data.cases[TIME_SONG].v is wait:
            raise ValueError('Song of Time must have a separate recommended result')
    replay = wait.data
    if (not isinstance(replay, ActionEvent) or replay.actor_action.v.v != 'EventWaitFrameOrSkip'
            or replay.params.data.get('Frames') != 360):
        raise ValueError('Expected the native Song of Time replay')
    close = replay.nxt.v.data
    if (not isinstance(close, ActionEvent) or close.actor_action.v.v != 'EventCloseMessageDialog'
            or close.nxt.v.data.actor_action.v.v != 'EventTriggerShortFadeOcarinaMelodyHandle'):
        raise ValueError('Unexpected Song of Time cleanup')
    return close


def patch_song(stock, message, *, child_arrival_event='', adult_arrival_event=''):
    from evfl import EventFlow
    from evfl.enums import Version
    from evfl.event import ActionEvent, SubFlowSwitchEvent, SwitchEvent
    from evfl.util import make_index, make_rindex

    flow = EventFlow()
    flow.read(stock)
    chart = flow.flowchart
    if flow.version != Version.V4 or chart is None or chart.name != Path(SONG_FLOW).stem:
        raise ValueError('Expected the stock V4 Dm_SY_Ocarina flow')
    routes = [event for event in chart.events if isinstance(event.data, SwitchEvent)
              and event.data.actor_query.v.v == 'EventQueryCheckContactAreaCanCallPierre'
              and event.data.cases.keys() == set(range(17))]
    if len(routes) != 1:
        raise ValueError('Expected one Scarecrow’s Song branch with a no-contact case')
    route, = routes
    unmatched = route.data.cases[0].v.data
    if not isinstance(unmatched, SwitchEvent) or unmatched.actor_query.v.v != 'EventQueryIsRecommendedMelody':
        raise ValueError('Unexpected no-contact Scarecrow’s Song branch')
    parents = [event for event in chart.events if isinstance(event.data, SwitchEvent)
               and event.data.actor_query.v.v == 'EventQueryMelodyTypeForNormal'
               and SCARECROW in event.data.cases and event.data.cases[SCARECROW].v is route]
    if len(parents) != 1:
        raise ValueError('Expected the no-contact check under the Scarecrow’s Song result')
    sequence, sequence_cleanup = scripted_replay(chart)
    time_close = unused_time_replay(unmatched, sequence.nxt.v.data)
    graph = EventGraph(chart)
    cleanup = route.data.cases[0].v
    prompt_donors = [event.data.params.data for event in chart.events if isinstance(event.data, ActionEvent)
                     and event.data.actor.v.identifier.name == 'SystemTextNPC'
                     and event.data.actor_action.v.v == 'EventTalk'
                     and event.data.params.data.get('ChoiceNumber') == 2
                     and event.data.params.data.get('ChoiceLabel1') == YES]
    if len(prompt_donors) != 1:
        raise ValueError('Expected the stock song warp confirmation card')
    prompt_params, = prompt_donors

    save = graph.action('LakesideSongSave', 'GameSystemActor', 'EventTriggerRequestAutoSave', {})

    def arrive(age, target, sword, other_sword):
        boot = adult_arrival_event if target == ADULT else child_arrival_event
        reserve = graph.action(f'LakesideSongArrive{age}', 'GameSystemActor', 'EventReserveBancChange', {
            'IsWaitEnd': True, 'NextPosition': [0., 0., 0.], 'NextStartRot': [0., 0., 0.],
            'NextBanc': target, 'NextStartPos': START, 'IsStartOnEvent': False,
            'EventStarterName': '', 'BootEventName': boot, 'IsItemWarp': not boot, 'FadePattern': 1,
        }, save)
        equipped = graph.action(f'LakesideSongEquip{age}', 'GameDataActor', 'EventTriggerSetGameDataString64',
                                {'GameDataName': EQUIPPED_SWORD, 'Index': -1, 'Value': sword}, reserve)
        owns_sword = graph.switch(f'LakesideSongOwnsSword{age}', 'PouchSystemActor', 'EventQueryIsExistInPouch',
                                  {0: equipped, 1: reserve}, {'Actor': sword, 'Num': 1})
        return graph.switch(f'LakesideSongCarryingSword{age}', 'GameDataActor', 'EventQueryIsGameDataString64',
                            {0: owns_sword, 1: reserve},
                            {'GameDataName': EQUIPPED_SWORD, 'Index': -1, 'Value': other_sword})

    # Use the same persistent era that controls the field’s actor presence.
    age = select_era(graph, 'LakesideSongAge', arrive('Child', CHILD, KOKIRI_SWORD, MASTER_SWORD),
                     arrive('Adult', ADULT, MASTER_SWORD, KOKIRI_SWORD))
    fade = graph.action('LakesideSongFade', 'UISystemActor', 'EventEventFadeOut',
                        {'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Color': 0, 'Length': 1}, age)
    lights = graph.call('LakesideSongLightOff', '', 'LightOff', following=fade)
    fade_melody = graph.action('LakesideSongFadeMelody', 'GameSystemActor', 'EventTriggerFadeOcarinaMelodyHandle',
                               {}, lights)
    # Keep the native trade and horse-race prompts. The temple songs' ability
    # check and departure cutscene are tied to their own melody results.
    warp_checks = []
    for scene, entry in (('Get_Epona', 'SubEvent_AfterWonGambleRace_OcarinaWarp'),
                         ('SubEvent_GetSwordBigGoron', 'SubEvent_TimerCheck_Warp')):
        donor, = [event.data for event in chart.events if isinstance(event.data, SubFlowSwitchEvent)
                  and (event.data.res_flowchart_name, event.data.entry_point_name) == (scene, entry)]
        warp_checks.append(donor)

    def checked_warp(prefix, departure, cleanup):
        for donor in warp_checks:
            check = SubFlowSwitchEvent()
            check.res_flowchart_name, check.entry_point_name = donor.res_flowchart_name, donor.entry_point_name
            check.cases = {1303515621: make_rindex(departure), 184981848: make_rindex(cleanup)}
            departure = graph.append(prefix + 'Check' + donor.res_flowchart_name, check,
                                     donor.params.data if donor.params else None)
        return departure

    def confirm(prefix, departure, cleanup, params):
        answer = graph.switch(prefix + 'Answer', 'GameSystemActor', 'EventQueryTalkChoice2',
                              {0: checked_warp(prefix, departure, cleanup), 1: cleanup})
        return graph.action(prefix + 'Prompt', 'SystemTextNPC', 'EventTalk', params, answer)

    def offer(prefix, cleanup, close_replay=False):
        params = dict(prompt_params, MessageId=f'{message}:{SONG_CARD}', ChoiceDefaultNo=0, ChoiceCancelNo=1)
        prompt = confirm(prefix, fade_melody, cleanup, params)
        if close_replay:
            prompt = graph.action(prefix + 'CloseReplay', 'GameSystemActor', 'EventCloseMessageDialog',
                                  {'IsWaitEnd': True}, prompt)
        return graph.action(prefix + 'Replay', 'GameSystemActor', 'EventWaitFrameOrSkip',
                            {'IsWaitEnd': True, 'Frames': 80}, prompt)

    route.data.cases[0] = make_rindex(offer('LakesideSong', cleanup))

    # Leave the original result switches intact. Free play shares a result
    # branch with scripted play when it cleans up a cancelled prompt.
    prefix = 'LakesideScriptedSong'
    dispatch = sequence.nxt.v
    scripted_cleanup = graph.switch(prefix + 'Cleanup', 'GameSystemActor',
                                    'EventQueryIsRecommendedMelody', sequence_cleanup)
    scripted_offer = offer(prefix, scripted_cleanup, close_replay=True)
    contact = graph.switch(prefix + 'Contact', 'GameSystemActor', 'EventQueryCheckContactAreaCanCallPierre',
                           {0: scripted_offer, **dict.fromkeys(range(1, 17), dispatch)})
    sequence.nxt = make_index(graph.switch(prefix + 'Result', 'GameSystemActor', 'EventQueryMelodyTypeForNormal',
                                          {**dict.fromkeys(range(SCARECROW), dispatch), SCARECROW: contact}))
    # The stock block/sign replacement events and both recommended-song
    # branches keep priority. Only the unused time replay closes this dialog.
    # Cancel and declined warp checks resume its original cleanup immediately.
    import character_talk as talk
    import flooded_wasteland as oasis

    resume = time_close.nxt.v

    # Share the Lake Hylia entrance and its seaward heading in both eras.
    trip = oasis.morning_trip(graph, 'TimeSong', oasis.AREA, oasis.sea_crossings.FROM_LAKE)
    fade = graph.action('TimeSongFade', 'UISystemActor', 'EventEventFadeOut',
                        {'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Color': 0, 'Length': 1}, trip)
    lights = graph.call('TimeSongLightOff', '', 'LightOff', following=fade)
    import kings_second_helping as castle

    # Only repair the old lesson after the player accepts and the warp
    # checks succeed. Declining a trip leaves the save untouched.
    depart = graph.action('TimeSongFadeMelody', 'GameSystemActor', 'EventTriggerFadeOcarinaMelodyHandle', {},
                          castle.plan.restore_lesson(graph, lights))
    params = dict(prompt_params, MessageId=talk.message_file(oasis.ARRIVE) + ':Destinations',
                  ChoiceNumber=2, ChoiceLabel1=YES, ChoiceLabel2=NO, ChoiceDefaultNo=0, ChoiceCancelNo=1)

    prompt = confirm('TimeSong', depart, resume, params)
    # Zelda teaches the return at the rescue, before Sheik accepts the plan.
    from light_temple import FINISHED_ONCE
    # Earlier releases started The Princess's Plan before the rescue
    # existed. The saved objective alone is enough, even before Day 2.
    plan = castle.plan
    objectives = plan.at_objective(graph, 'TimeSong', (plan.TRAVEL, plan.MEET, plan.HUNT, plan.REPORT, plan.SEARCH, plan.DECODE, *plan.SCORE,
                                                        castle.mission.COMPLETE), prompt, resume)
    lesson = castle.flag(graph, 'TimeSongLesson', plan.READY, prompt, objectives)
    begun = castle.flag(graph, 'TimeSongPlan', plan.BEGUN, prompt, lesson)
    completed = castle.flag(graph, 'TimeSongDinnerDone', castle.DONE, prompt, begun)
    active = castle.flag(graph, 'TimeSongCastleActive', castle.STARTED, prompt, completed)
    legacy = castle.flag(graph, 'TimeSongUnlocked', castle.plan.FINISHED_ONCE, prompt, active)
    time_close.nxt = make_index(castle.flag(graph, 'TimeSongRescue', FINISHED_ONCE, prompt, legacy))
    output = io.BytesIO()
    if not flow.write(output):
        raise ValueError('The patched ocarina flow could not be serialized')
    binary = output.getvalue()
    EventFlow().read(binary)
    return binary
