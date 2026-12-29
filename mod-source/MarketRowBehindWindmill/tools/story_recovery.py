"""Reconcile the two story journals before the native save-load challenge sync."""


def install(nodes, read, add, branch, boolean, end):
    import carpenter_mission as mission
    import heroes_call as call
    import kings_second_helping as q
    import light_temple as temple
    import mansion_garden_sages as sages
    import outfit_state as outfit
    import mountain_book

    plan = q.plan
    # Stock AfterLoadSaveData repairs the save first, then syncs the
    # challenges. Do this between them, without reserving a boot event.
    actions = nodes[22]['Plugs']['Child']
    if nodes[actions[0]['Node Index']]['Name'] != 'SeqOneShotChallengeSyncToGameData':
        raise ValueError('Missing native challenge sync')
    get, key, equal = read('Sequence/UnloadBanc.module.ainb')['Nodes'][23:26]
    if [node['Name'] for node in (get, key, equal, nodes[6])] != [
        'SeqQueryGetNonStructGameDataEnum', 'SeqQueryCalcStringHashMurMur3',
        'SeqQueryIsEqualU32', 'SeqOneShotSetNonStructGameDataEnum',
    ]:
        raise ValueError('Unexpected saved objective templates')

    def index(template, **params):
        return add(template, **params)['Node Index']

    def sequence(*children):
        node = add(nodes[22])
        node['Plugs']['Child'] = [{'Name': '', 'Node Index': child} for child in children]
        return node['Node Index']

    def enable(*keys, value=True):
        return sequence(*(index(nodes[4], GameDataFullName=name, Value=value) for name in keys))

    def when(name, yes, no=end):
        return branch(index(boolean, GameDataFullName=name, IsDirect=False), yes, no)

    def any_of(keys, yes, no=end):
        for name in reversed(keys):
            no = when(name, yes, no)
        return no

    def objective(journal, step, yes, no=end):
        saved = index(get, GameDataFullName=journal.step_flag)
        value = index(key, String=step)
        match = add(equal, queries=(saved, value))
        for pin, source in zip(match['Parameters']['Inputs']['Pointer'], (saved, value), strict=True):
            pin['Node Index'] = source
            nodes[source]['Plugs']['Generic'][0]['Node Index'] = match['Node Index']
        return branch(match['Node Index'], yes, no)

    def missing(journal, recover, existing=end):
        return objective(journal, mission.NOT_STARTED, recover, objective(journal, mission.READY, recover, existing))

    def write(journal, step):
        if step not in journal.step_values:
            raise ValueError(step)
        value = index(nodes[7], String=step)
        action = index(nodes[6], GameDataFullName=journal.step_flag, queries=(value,), replace=value)
        nodes[value]['Plugs']['Generic'][0]['Node Index'] = action
        return action

    def castle_step(day, mask, detail=''):
        return write(q.JOURNAL, q.step_name(day, mask, detail))

    # Visit order is Day 2, Day 1, Day 3, Day 4. Use the same intermediate
    # objectives as Kit, the kitchen guards and the dinner conversation.
    day2 = when(q.PLAN, castle_step('A', 3), when(q.PUMPKIN_CLUE, castle_step('A', 1), castle_step('A', 0)))
    day1 = when(q.PUMPKIN, castle_step('B', 1), castle_step('B', 0))
    kitchen = when(q.ADMITTED, when(q.patrols.SPICE, castle_step('C', 1, 'CStew'), castle_step('C', 1, 'CSpice')),
                   when(q.patrols.SPICE, castle_step('C', 1, 'CAdmit'), castle_step('C', 1)))
    day3 = when(q.PASS, kitchen, when(q.APPROVAL, castle_step('C', 0, 'CBram'), castle_step('C', 0)))
    day3 = when(q.REPORTED_TO_MAE, castle_step('C', 3), when(q.STEW, castle_step('C', 1, 'CReport'), day3))
    day4 = when(q.SERVED, castle_step('D', 3), when(q.AUDIENCE, castle_step('D', 1), castle_step('D', 0)))
    visit = when(q.FEAST, day4, when(q.PREPARATION, day3, when(q.BACKSTEP, day1, day2)))

    # Dreams are saved between visits, before the next day's bit changes.
    current = index(read('Sequence/ChangeBancOnEvent.module.ainb')['Nodes'][1], GameDataFullName='Sequence_CurrentBanc')
    choose = add(read('Sequence/OnLoadBancParam.module.ainb')['Nodes'][34], queries=(current,), replace=current)
    choose['Plugs']['String'][0]['Node Index'] = current
    rooms = []
    for stage, room in q.dreams.AREAS.items():
        step = write(q.JOURNAL, q.dreams.NIGHT_STEPS[stage])
        if stage == 'Memory':
            step = when(q.dreams.OPEN, write(q.JOURNAL, q.dreams.FIND_KITCHEN), step)
        rooms.append({'Condition': room, 'Node Index': step, 'Name': ''})
    choose['Plugs']['Child'] = [*rooms, {'Is Default': True, 'Node Index': visit, 'Name': ''}]

    clears = tuple(trial.clear for trial in plan.TRIALS)
    scores = [write(q.JOURNAL, step) for step in plan.SCORE]
    for clear in reversed(clears):
        scores = [when(clear, yes, no) for no, yes in zip(scores, scores[1:])]
    springs = sequence(enable(plan.LESSON), scores[0])
    book = when(mountain_book.CARRIED, write(q.JOURNAL, plan.DECODE), write(q.JOURNAL, plan.SEARCH))
    invited = when(plan.SENT, book, write(q.JOURNAL, plan.MEET))
    prologue = any_of((plan.LESSON, *clears), springs, invited)
    prologue = when(plan.READY, write(q.JOURNAL, plan.TRAVEL), prologue)
    unfinished = when(q.STARTED, choose['Node Index'], prologue)
    princess = when(q.DONE, write(q.JOURNAL, mission.COMPLETE), unfinished)

    # Recover surviving facts independently. Lifetime clears and the
    # garden handoff alone must never start a fresh run of the plan.
    finish = enable(q.DONE)
    began = enable(plan.BEGUN)
    story = [
        objective(q.JOURNAL, mission.COMPLETE, finish),
        objective(q.JOURNAL, plan.HUNT, began),
        objective(q.JOURNAL, plan.REPORT, began),
        objective(q.JOURNAL, plan.SEARCH, enable(plan.SENT)),
        objective(q.JOURNAL, plan.DECODE, enable(plan.SENT)),
        objective(q.JOURNAL, plan.TRAVEL, enable(plan.READY, plan.LESSON)),
        objective(call.JOURNAL, call.RETURN, finish, objective(call.JOURNAL, call.PLAN, began)),
        when(call.STRUCK, finish),
        any_of((*q.PHASES.values(), q.PUMPKIN_CLUE, q.PLAN), enable(q.STARTED)),
        any_of((q.STARTED, q.DONE, plan.READY, plan.LESSON, plan.SENT, *clears), began),
        missing(q.JOURNAL, end, began),
        # Older players already wearing the alternate outfit after Floor 7
        # had accepted the handoff. A current, declined rescue stays at SEA.
        any_of(temple.completion_flags(), when(outfit.ACTIVE, missing(call.JOURNAL, began))),
        when(plan.BEGUN, missing(q.JOURNAL, princess)),
        any_of((outfit.ACTIVE, plan.BEGUN, plan.FINISHED_ONCE), enable(outfit.COMPANIONS)),
    ]

    # Both relics are retained by some replay routes. An active early
    # journal is authoritative even if the previous feast still says Done.
    # Do this after the legacy inferences, before the native challenge sync.
    # Neither possession alone nor a completed journal may restart the plan.
    handoff = sequence(enable(plan.BEGUN, plan.SENT), write(q.JOURNAL, plan.DECODE))
    replay = sequence(enable(q.DONE, q.STARTED, call.STRUCK, call.WON, value=False),
                      write(call.JOURNAL, call.PLAN))
    repair = sequence(when(q.DONE, replay), handoff)
    early = end
    for step in reversed(plan.HANDOFF_STEPS):
        early = objective(q.JOURNAL, step, repair, early)
    story.append(when(plan.RELICS[0], when(plan.RELICS[1], early)))

    def resume(step):
        return sequence(enable(call.STARTED, call.TEMPLE_CLEARED, temple.FINISHED_ONCE, call.TRAVEL_HINT_PENDING),
                        write(call.JOURNAL, step))

    garden = when(sages.PORTAL_OPEN, write(call.JOURNAL, call.TEMPLE), write(call.JOURNAL, call.GARDEN))
    # A missing entry on an active garden replay should stay in the garden.
    earlier = when(call.STARTED, garden, when(call.TEMPLE_CLEARED, resume(call.SEA)))
    # A reset keeps the lifetime Floor 7 bit but clears the current run.
    rescue = when(temple.FINISHED_ONCE, resume(call.SEA), earlier)
    hero = when(call.STRUCK, write(call.JOURNAL, mission.COMPLETE),
                when(q.DONE, resume(call.RETURN), when(plan.BEGUN, resume(call.PLAN), rescue)))
    story.append(missing(call.JOURNAL, hero))
    actions.insert(0, {'Name': '', 'Node Index': sequence(*story)})
