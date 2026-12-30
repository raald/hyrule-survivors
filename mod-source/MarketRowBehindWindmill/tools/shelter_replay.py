"""Shared story checkpoints for the Kakariko knife and Mirage Sea pot."""
import heroes_call as call
import outfit_state as outfit
import pond_round
import character_talk as talk
import waystone_travel as travel

CARDS = ('Prompt', 'Temple', 'Castle', 'Sea', 'Hint', 'Busy', 'Rematch')
PAGES = {
    'Prompt': 'Which moment would you like to revisit?',
    'Temple': 'Return to the garden as Link?\nThis restarts The Heroes’ Call and\nclears The Princess’s Plan.',
    'Castle': 'Wake up as Zelda on Day 2?\nThis restarts the castle story.',
    'Sea': 'Wake up as Link at Mirage Sea?\nZelda will explain the Song of Time.\nThis resets The Princess’s Plan.',
    'Hint': 'A door behind the windmill might be\nworth checking out.',
    'Busy': "Finish Rug'n'Soar first.",
    'Rematch': 'Replay final battle?',
    '0001': 'Restart Light Temple.', '0002': 'Restart Hyrule Castle.', "0003": "Link's Awakening.",
    '0004': 'Cancel', '0005': 'Restart', '0006': 'Yes.', '0007': 'No.',
}

PENDING = 'HeroesCall_VerifyCheckpoint'
# Only the confirmed selection survives the shared cleanup. Never use
# saved quest progress as a temporary destination selector.
TO_CASTLE, TO_SEA = SELECTORS = ('HeroesCall_ReplayCastle', 'HeroesCall_ReplaySea')


def ensure_flags(event, name, values, following):
    """Commit a group, read it back, and retry each missed write once."""
    import kings_second_helping as q
    import light_temple as temple

    done = temple.wait(event, name + 'Settled', 2, following)
    for i, (key, value) in enumerate(values.items()):
        retry = q.set_flag(event, name + 'Retry' + str(i), key, done, value=value)
        yes, no = (done, retry) if value else (retry, done)
        done = q.flag(event, name + 'Check' + str(i), key, yes, no)
    return temple.echo.set_flags(event, name + 'Write', values.items(), temple.wait(event, name + 'Read', 2, done))


def checkpoint_flags(stage):
    import kings_second_helping as q
    import light_temple as temple
    import mansion_garden as garden

    past = stage != call.GARDEN
    castle = stage == call.PLAN
    rescue = stage == call.SEA
    # All three checkpoints are earned after the first Floor 7 visit.
    # Reassert the lifetime unlock even if a departure write was lost.
    flags = {call.STARTED: True, call.TEMPLE_CLEARED: True, call.TRAVEL_HINT_PENDING: False,
             garden.sages.PORTAL_OPEN: past, temple.REACHED: past,
             temple.FINISHED_ONCE: past, travel.ERA: castle, outfit.ACTIVE: castle,
             outfit.PLAY_ZELDA: False, outfit.SWAPPING: False, outfit.TRACKING: False, outfit.TRACKING_CHILD: False,
             call.RETURNING: False, call.RESCUING: rescue, call.STRUCK: False, call.WON: False,
             q.bedroom.TRAVEL_READY: False, q.HOLDING_PUMPKIN: False, q.plan.SHORTCUT: False}
    if rescue:
        import carpenter_flags as storage
        import snow_mountain as snow
        # Both item presentations use NotPushToPouch. Ownership is stored
        # in these two flags and reasserted by each chest's OpenState.
        # Clear both sources on departure and again on checkpoint arrival.
        flags.update(dict.fromkeys((q.plan.dusk.CARRIED, q.plan.mountain_book.CARRIED,
                                    f'{storage.CHEST_OPEN}.{q.plan.dusk.chest_id()}',
                                    f'{storage.CHEST_OPEN}.{snow.treasure_ids()[-1]}', snow.THAWED), False))
    flags[garden.sages.UNCOVERED] = past
    if not past:
        # Verify the six meetings again at garden arrival. Owning the arrows
        # on a replay must never solve the boulder on its own.
        flags.update(dict.fromkeys((*garden.sages.READY, *garden.epilogue.SUMMONED,
                                    garden.finale.PORTAL_HIT), False))
    # Day 2 is visit A. Credit the fountains, but leave the warning,
    # deliveries, later phases and the conversation with Rook unplayed.
    flags.update(dict.fromkeys((*q.plan.SAVED, q.plan.SENT, q.bedroom.UNLOCKED, q.STARTED), castle))
    flags.update(dict.fromkeys((*q.PHASES.values(), q.ROOK_SEEN, q.PUMPKIN_CLUE, q.PLAN, q.PUMPKIN,
                                q.APPROVAL, q.PASS, q.ADMITTED, q.STEW, q.REPORTED_TO_MAE,
                                *(q.bed_glow.SHOWN[v] for v in 'ABC'), *q.VISITS['D'][1], q.ATE,
                                q.ASIDE_SEEN), False))
    return flags


def princess_step(stage):
    import kings_second_helping as q

    return {call.GARDEN: q.mission.NOT_STARTED, call.SEA: q.mission.NOT_STARTED,
            call.PLAN: q.step_name('A', 0)}[stage]


def journal_resets():
    """Distinguish confirmed replays from ordinary visits using the same arrival."""
    import kings_second_helping as q
    import mansion_garden as garden

    for boot, stage in ((garden.SAVE_RETURN, call.GARDEN), (call.WAKE, call.SEA), (q.ZELDA_ARRIVAL, call.PLAN)):
        guards = {PENDING: True, TO_SEA: stage == call.SEA, TO_CASTLE: stage == call.PLAN}
        yield talk.event_name(boot), guards, ((call.JOURNAL, stage), (q.JOURNAL, princess_step(stage)))


def on_checkpoint(event, stage, match, following, *, prefix=''):
    """Only the reserved destination may consume a confirmed replay."""
    import kings_second_helping as q

    if stage == call.GARDEN:
        match = q.flag(event, prefix + 'ExpectCastle', TO_CASTLE, following, match)
        match = q.flag(event, prefix + 'ExpectSea', TO_SEA, following, match)
    else:
        selector = TO_CASTLE if stage == call.PLAN else TO_SEA
        match = q.flag(event, prefix + 'ExpectedCheckpoint', selector, match, following)
    return q.flag(event, prefix + 'IsCheckpointArrival', PENDING, match, following)


def finish_replay(event, stage):
    """Request the current objective once the player can see the HUD again."""
    show = event.action('ShowRestartedHeroes', 'ChallengeSystemActor', 'EventTriggerShowChallengeProgressUI',
                        {'ChallengeName': call.JOURNAL.name, 'IsFirstStep': True})
    done = ensure_flags(event, 'Verified', dict.fromkeys((PENDING, *SELECTORS), False), show)
    return on_checkpoint(event, stage, done, None, prefix='Reveal')


def verify_arrival(event, stage, following):
    """Repair both journals only on the reserved checkpoint's arrival."""
    import kings_second_helping as q

    # Map entry has already synced the two saved steps into the live log.
    # Never roll a freshly restored objective back to Ready a second time.
    done = following
    if stage == call.PLAN:
        done = ensure_flags(event, 'Verified', dict.fromkeys((PENDING, *SELECTORS), False), following)
    for journal, step in ((q.JOURNAL, princess_step(stage)), (call.JOURNAL, stage)):
        name = 'Arrival' + journal.name
        repair = q.plan.checked_step(event, name, journal, step, done)
        done = event.switch(name + 'Matches', 'GameDataActor', 'EventQueryIsGameDataEnum',
                            {0: done, 1: repair}, {'GameDataName': journal.step_flag, 'Value': step, 'Index': -1})
    check = ensure_flags(event, 'Arrival', checkpoint_flags(stage), done)
    return on_checkpoint(event, stage, check, following)


def configure(chart):
    from evfl.util import make_index
    import kings_second_helping as q
    import light_temple as temple
    import light_temple_realm as realm
    import light_temple_phantom as phantom
    import mansion_garden as garden
    import pond_prize
    import sky_course

    pond_round.system_speaker(chart)
    event = travel.EventGraph(chart)
    menu, first, castle, shore, hint, busy, rematch = chart.events
    q.link(busy)
    q.link(hint, q.flag(event, 'PlanAlreadyStarted', q.plan.BEGUN, None, call.begin(event, None)))

    def checkpoint(stage, enter):
        done = ensure_flags(event, stage + 'Travel', {PENDING: True}, enter)
        if stage == call.PLAN:
            done = q.plan.checked_step(event, stage + 'Plan', q.JOURNAL, princess_step(stage), done)
        done = q.plan.checked_step(event, stage + 'Heroes', call.JOURNAL, stage, done)
        return ensure_flags(event, stage, checkpoint_flags(stage), done)

    garden_start = pond_round.change_scene(event, 'Garden', garden.AREA, garden.ARRIVAL,
                                            boot=talk.event_name(garden.SAVE_RETURN), fade_out=False)
    first_visit = garden.reset_progress(event, checkpoint(call.GARDEN, garden_start))
    morning = checkpoint(call.PLAN, q.castle_load(event, 'CastleMorning', q.TIME2, dresser=True, fade_out=False))
    awakening = checkpoint(call.SEA, call.wake_at_sea(event, 'Awakening'))
    route = q.flag(event, 'CastleCheckpoint', TO_CASTLE, morning, first_visit)
    route = q.flag(event, 'SeaCheckpoint', TO_SEA, awakening, route)
    route = q.plan.rewind_journal(event, call.JOURNAL, route, 'Heroes')
    # Clear the outgoing costume before changing age, including when
    # restarting from a child visit to the sea.
    route = temple.wait(event, 'CommitAdultLink', 2, route)
    clear = (call.RESCUING, call.RETURNING, call.STRUCK, call.WON, *call.TRANSIENT, *realm.FLAGS,
             q.STARTED, q.plan.SHORTCUT, outfit.ACTIVE, outfit.PLAY_ZELDA, outfit.SWAPPING,
             outfit.TRACKING, outfit.TRACKING_CHILD)
    route = temple.echo.set_flags(event, 'Checkpoint', dict.fromkeys(clear, False).items(), route)
    for i, counter in enumerate((phantom.WOUND_COUNT, phantom.HIT_STREAK)):
        route = pond_prize.set_int(event, 'ClearDuelCounter' + str(i), counter, 0, route)
    route = garden.clear_visit(event, route)

    def leave_as_link(name, following):
        adult = outfit.clear_departing_costume(event, name + 'LeaveSheik', is_child=False, following=following)
        remember = outfit.remember_adult_tunic(event, name + 'BeforeCheckpoint', following)
        # Adult Zelda uses a separate selection flag. Restore her torso
        # just as we do for Sheik before changing the era or the quest.
        link = q.flag(event, name + 'LeaveAdultZelda', outfit.PLAY_ZELDA, adult, remember)
        adult = q.flag(event, name + 'RememberTravelTunic', outfit.ACTIVE, adult, link)
        child = outfit.clear_departing_costume(event, name + 'LeaveZelda', is_child=True, following=following)
        return event.switch(name + 'LeavingAsChild', 'Player_Event', 'EventQueryPlayerIsChild', {0: child, 1: adult})

    reset = q.plan.reset_story(event, leave_as_link('', route))

    # Preserve earned options on pre-update saves before clearing the
    # current run. Looking at the menu or declining must never edit a save.
    def unlocked(name, keys, yes, no):
        for i, key in enumerate(keys):
            no = q.flag(event, name + str(i), key, yes, no)
        return no

    victory = (call.FINISHED_ONCE, call.STRUCK, call.WON)
    feast = (q.plan.FINISHED_ONCE, q.DONE)
    rescued = temple.completion_flags()
    legacy_seal = ensure_flags(event, 'RememberSeal', {call.FINISHED_ONCE: True,
                               q.plan.FINISHED_ONCE: True}, reset)
    legacy_feast = ensure_flags(event, 'RememberFeast', {q.plan.FINISHED_ONCE: True}, reset)
    archive = unlocked('SaveSeal', victory, legacy_seal, unlocked('SaveFeast', feast, legacy_feast, reset))
    confirmations = (first, shore, castle)
    for i, card in enumerate(confirmations):
        selected = ensure_flags(event, f'Select{i}', {call.TEMPLE_CLEARED: True,
                                TO_CASTLE: card is castle, TO_SEA: card is shore}, archive)
        pond_round.choice(card, event, {0: selected}, labels=(5, 4), default=1, name=f'Confirm{i}')

    # Only the full menu offers the fight. Keep the castle journal and
    # earned unlocks, including on saves predating the lifetime flags.
    # Both routes build the same reset steps in this flow. Keep their event names distinct.
    start = len(chart.events)
    battle = call.rematch(event)
    for node in chart.events[start:]:
        node.name = 'Replay' + node.name
    battle = q.plan.checked_step(event, 'RematchObjective', call.JOURNAL, call.RETURN, battle)
    battle = q.plan.rewind_journal(event, call.JOURNAL, battle, 'Rematch')
    clear = (call.RESCUING, call.STRUCK, call.WON, *call.TRANSIENT, PENDING, *SELECTORS,
             travel.ERA, outfit.ACTIVE, outfit.PLAY_ZELDA, outfit.SWAPPING, outfit.TRACKING,
             outfit.TRACKING_CHILD, call.TRAVEL_HINT_PENDING)
    ready = dict.fromkeys(clear, False)
    ready.update(dict.fromkeys((call.STARTED, call.TEMPLE_CLEARED, temple.FINISHED_ONCE,
                                q.plan.FINISHED_ONCE), True))
    battle = ensure_flags(event, 'PrepareRematch', ready, battle)
    preserve = ensure_flags(event, 'RememberVictory', {call.FINISHED_ONCE: True}, battle)
    battle = leave_as_link('Rematch', unlocked('PreviousVictory', victory, preserve, battle))
    pond_round.choice(rematch, event, {0: battle}, labels=(6, 7), default=1, name='ReplayBattle')

    # Floor 7 opens both sides of the rescue. Preserve the message IDs
    # while putting the three checkpoints in story order.
    early = event.action('Menu2', 'SystemTextNPC', talk.ACTION, dict(menu.data.params.data))
    pond_round.choice(early, event, dict(enumerate(confirmations[:2])),
                      labels=(1, 3, 4), default=2, name='Answer2')
    pond_round.choice(menu, event, dict(enumerate((*confirmations, rematch))),
                      labels=(1, 3, 2, 4), default=3, name='Answer3')
    show = unlocked('HasRescue', rescued, early, hint)
    show = unlocked('HasFeast', (*feast, *victory), menu, show)
    chart.entry_points[0].main_event = make_index(q.flag(event, 'InLanternRun', sky_course.ACTIVE, busy, show))
