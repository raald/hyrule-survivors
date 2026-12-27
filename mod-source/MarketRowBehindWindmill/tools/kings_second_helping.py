"""The King's Second Helping, four saved castle visits and native dialogue."""
from functools import partial
from pathlib import Path
import struct
import textwrap

import carpenter_mission as mission
import castle_bed_glow as bed_glow
import castle_bedroom as bedroom
import character_talk as talk
import kings_second_helping_dialogue as copy
import kings_second_helping_dreams as dreams
import kings_second_helping_finale as finale
import kings_second_helping_intro as intro
import kings_second_helping_layout as layout
import kings_second_helping_patrols as patrols
import outfit_state as outfit
import princess_plan as plan
import princess_plan_localization as locale
import pedestal_quest
import pond_playarea as hall
import pond_prize
import pond_round
import waystone_travel as travel


TAG = 'HyruleCastle_KingsSecondHelping_'
TITLE = "The Princess's Plan"
TIME1, TIME2, TIME3, TIME4 = TIMES = tuple(f'LightAges_RoyalResidence_Time{i:02}' for i in range(2, 6))
CASTLE_BED = TAG + 'Bed'
KAKARIKO_BED = TAG + 'KakarikoSleep'
TENT_BED = TAG + 'TentBed'
QUEST_EXIT = TAG + 'CastleExit'
ZELDA_ARRIVAL = TAG + 'ZeldaArrival'
SHEIK_RETURN = TAG + 'SheikReturn'
EPILOGUE = TAG + 'Homecoming'
FUTURE_HINT = TAG + 'FutureHint'
ROOK_INTRO = TAG + 'BedroomExitIntro'
PASSAGE = TAG + 'ImpaPassage'
ASIDE_SEEN = TAG + 'ImpaConversationSeen'
PUMPKIN_CRATE = TAG + 'DeliveryCratePumpkin'
PUMPKIN_WINDOW = TAG + 'DeliveryPresence'
HEDGE_GATE_WINDOW = TAG + 'HedgeGatePresence'
QUEST_GROUNDS = TAG + 'QuestGroundsPresence'
DAY_ONE_DELIVERIES = TAG + 'DayOneDeliveriesPresence'
SEED_MODEL = 'Item_DekuSeed'
GIFT_MODELS = {'Pass': 'Item_ZeldaLetter', 'Spice': 'Item_OddPowder'}
FRUIT_CARDS = {
    'Mare1': 'This is where they found your father’s\nmare this morning, Zelda. Do you think\nshe was waiting for him?',
    'Search': 'Beneath the apples are a dozen pumpkins.\nEvery one of them looks sound.',
    'Scar': 'Not a scar on any of them.\nWhat was it Kit said about the cut?',
    'Cut': 'The first cut stays open. So does the\nsecond. On the third pumpkin, the skin\nknits itself together under your thumb.',
    'Seeds': 'You slip out a few seeds. By the time\nyou put the pumpkin back, there’s\nno trace of the cut.',
    'Find': 'You found Pumpkin Seeds!',
}
CRATES = (PUMPKIN_CRATE,)
KAKARIKO_VARIANTS = ('KakarikoVillage_Adult', 'KakarikoVillage_Adult_Alternative')
KAKARIKO_START = 'ReturnFromDreamWorld'
NATIVE_SLEEP = 'LinkSleepInBed_CommonBed'
OUTSIDE, ORGAN_RETURN = TAG + 'Outside', TAG + 'OrganReturn'

# Do not repack the original Boolean prefix or reuse old clue bits for new facts.
LEGACY_FLAGS = tuple(TAG + suffix for suffix in (
    'Started', 'FirstBellPreview', 'Outside', 'A1', 'A2', 'C1', 'C2', 'InquiryOpen',
    'InquiryReturned', 'MenuVisit', 'HobbIntroSeen', 'OrganReturn', 'B1', 'B2', 'B3',
    'D1', 'D2', 'D3', 'E1', 'E2', 'E3', 'CupNumber', 'Letter', 'Invitation',
    'BrinnaCredit', 'NeraCredit', 'Menu', 'MenuSigned', 'TastingVisit', 'DinnerVisit',
    'F1', 'F2', 'F3', 'BrinnaRays', 'TaviRays', 'Mirror', 'TartPrepared', 'G1', 'G2'))
REV4_FLAGS = tuple(TAG + 'Rev4' + suffix for suffix in (
    'Started', 'Midweek', 'Preparation', 'Feast', 'RookSeen', 'Kit', 'Plan', 'Basket',
    'Approval', 'Pass', 'Admitted', 'CookReady', 'Apple', 'HoldingApple', 'Cake',
    'Audience', 'Ate', 'Served', 'Done'))
(STARTED, BACKSTEP, PREPARATION, FEAST, ROOK_SEEN, PLAN, PUMPKIN, HOLDING_PUMPKIN,
 APPROVAL, PASS, ADMITTED, STEW, AUDIENCE, ATE, SERVED, DONE) = NEW_FLAGS = tuple(
    TAG + 'Rev5' + suffix for suffix in (
        'Started', 'Backstep', 'Preparation', 'Feast', 'RookSeen', 'Plan', 'Pumpkin', 'HoldingPumpkin',
        'Approval', 'Pass', 'Admitted', 'Stew', 'Audience', 'Ate', 'Served', 'Done'))
OLD_SAVED_FLAGS = (*LEGACY_FLAGS, bedroom.UNLOCKED, *REV4_FLAGS, *dreams.FLAGS, *patrols.OLD_FLAGS)
PUMPKIN_CLUE = TAG + 'Rev5PumpkinClue'
REPORTED_TO_MAE = TAG + 'Rev5ReportedToMae'
NEW_SAVED_FLAGS = (*NEW_FLAGS, patrols.SPICE, patrols.CAUGHT, PUMPKIN_CLUE, *bed_glow.SHOWN.values(),
                   *dreams.EXTRA_FLAGS, REPORTED_TO_MAE, *plan.SAVED, *dreams.REDEAD_EXTRA_FLAGS, patrols.WARNED,
                   bedroom.TRAVEL_READY, plan.SHORTCUT, ASIDE_SEEN)
SAVED_FLAGS = (*OLD_SAVED_FLAGS, *NEW_SAVED_FLAGS)
SYSTEM_FLOWS = (CASTLE_BED, KAKARIKO_BED, TENT_BED, QUEST_EXIT, ZELDA_ARRIVAL, SHEIK_RETURN, EPILOGUE, FUTURE_HINT, ROOK_INTRO, PASSAGE,
                *CRATES, *dreams.FLOWS, *plan.FLOWS,
                patrols.FLOW, bed_glow.REVEAL, bed_glow.RETURN_FLOW, patrols.WARNING)
EVENT_DONORS = {
    talk.event_name(KAKARIKO_BED): NATIVE_SLEEP,
    talk.event_name(TENT_BED): 'FaroreWindArrive',
    **{talk.event_name(key): 'FaroreWindArrive' for key in (QUEST_EXIT, ZELDA_ARRIVAL, SHEIK_RETURN, EPILOGUE, FUTURE_HINT, ROOK_INTRO, PASSAGE)},
    **dreams.EVENT_DONORS,
    **plan.event_donors(),
    **{talk.event_name(key): 'FaroreWindArrive' for key in (bed_glow.REVEAL, bed_glow.RETURN_FLOW)},
    talk.event_name(patrols.FLOW): 'FaroreWindArrive',
    talk.event_name(patrols.WARNING): 'FaroreWindArrive',
}
PHASES = dict(B=BACKSTEP, C=PREPARATION, D=FEAST)
DAY_LABELS = dict(zip(TIMES, ('Day 1 · Deliveries', 'Day 2 · The Warning',
                             'Day 3 · Preparations', 'Day 4 · The Feast'), strict=True))
MAP_LABELS = DAY_LABELS | dreams.LABELS
VISITS = dict(A=(TIME2, (PUMPKIN_CLUE, PLAN)), B=(TIME1, (PUMPKIN,)), C=(TIME3, (PASS, STEW)),
              D=(TIME4, (AUDIENCE, SERVED, DONE)))
NEXT = dict(A='B', B='C', C='D')

# Rook knows the household and the schedule, not Zelda's plan.
GUIDANCE = {
    'AKit': ('Kit saw something strange in Toma’s kitchen. He’s waiting at the library entrance, past the armory.',
             'Straight through the armory, Princess. Kit’s at the entrance to the library. He wants to talk to you about Toma’s pumpkin.'),
    'AScientist': ('The scientist is by the library sofa. Tell him what happened to the cut in Toma’s pumpkin.',
                   'The scientist’s by the library sofa. Eda’s forbidden him to do any more experiments near her books.'),
    'ADone': ('The fruit arrived yesterday morning. The bed in the retiring room can take you back to the delivery.',
              'The fruit arrived yesterday morning. Are you going to lie down a while? I’ll wake you if we hear anything about your father.'),
    'BCrates': ('Go out the main doors of the throne room. Check the fruit round the corner by the wall.',
                'Impa’s out looking for your father. His mare is by the fruit crates, round the corner outside the main doors.'),
    'BDone': ('You have the seeds. Rest in the retiring room to reach the day before the feast.',
              'Still no sign of the King. You should rest a bit, Princess. I’ll listen for him.'),
    'CMae': ('Ask Mae on the library side of the throne room about receiving Ganondorf.',
             'Mae’s on the library side of the throne room. She’s had a letter from Ganondorf. I think you’d better hear what it says.'),
    'CBram': ('Get the Kitchen Pass from Bram by the grand doors in the throne room.',
              'Bram’s by the grand doors. If Mae’s sent you, he’ll have a pass for you.'),
    'CEntry': ('Get the spices from Kit between the library shelves. Then show your pass at the kitchen door.',
               'I’d stop by the library for Kit’s parcel first, Princess. It’s a long way back from the kitchen.'),
    'CSpice': ('Find Kit between the library shelves. Keep the spices out of the Gerudo’s sight on the way back.',
               'Kit’s between the library shelves. Once you’ve got that packet, keep out of sight of the Gerudo.'),
    'CAdmit': ('Slip past the Gerudo. Show your pass at the kitchen door beyond the festive hall and storeroom.',
               'Still got the packet? Wait until they turn away. Through the festive hall, then the storeroom. Show your pass at the kitchen.'),
    'CStew': ('Take the seeds and spices to Toma in the kitchen. Stay out of the Gerudo’s sight.',
              'No need to go back to Kit. Keep that packet out of sight till you’re past the festive hall. Toma’s through the storeroom.'),
    'CReport': ('Tell Mae on the library side of the throne room that the stew is ready.',
                'Mae’s still in the throne room, Princess. If you’re done in the kitchen, she’ll want to know.'),
    'CDone': ('The meal is ready. Rest in the retiring room until Ganondorf arrives.',
              'They’ll come to the throne room first tomorrow. I’ll be here if you need me.'),
    'DWelcome': ('The King is still missing. Ganondorf awaits an audience at the empty throne.',
                 'No news of your father yet. Ganondorf’s at the throne. I can make him wait a little longer, if you like.'),
    'DServe': ('Follow the east gallery to the festive hall. Your place is across from Ganondorf.',
               'Through the east gallery to the festive hall. He’s at the near side of the table. I’ll be here when you come back.'),
    'DEnd': ('Ganondorf has tasted the stew. Stay at the table in the festive hall to hear his answer.',
             'Your place is still there, Princess. Right across from him.'),
    'DQuiet': ('Return to Kakariko.', 'Off to bed, Princess? I’ll be right here. Same as always.'),
}
OBJECTIVES = {
    'AKit': 'Ask Kit about the pumpkin.',
    'AScientist': 'Consult the scientist.',
    'ADone': 'Travel back to Day 1.',
    'BCrates': 'Search the fruit delivery.',
    'BDone': 'Travel to Day 3.',
    'CMae': 'Speak to Mae.',
    'CBram': 'Collect the Kitchen Pass.',
    'CEntry': 'Gather the spices and enter the kitchen.',
    'CSpice': 'Collect Kit’s spices.',
    'CAdmit': 'Reach the kitchen unseen.',
    'CStew': 'Help Toma prepare the stew.',
    'CReport': 'Report back to Mae.',
    'CDone': 'Travel to Day 4.',
    'DWelcome': 'Receive Ganondorf.',
    'DServe': 'Join the feast.',
    'DEnd': 'Finish dinner with Ganondorf.',
}
JOURNAL_STATES = {
    'A': {0: 'AKit', 1: 'AScientist', 3: 'ADone'},
    'B': {0: 'BCrates', 1: 'BDone'},
    'C': {0: 'CMae', 1: 'CEntry', 3: 'CDone'},
    'D': {0: 'DWelcome', 1: 'DServe', 3: 'DEnd'},
}
SUBSTEPS = {'C': ((0, 'CBram'), (1, 'CSpice'), (1, 'CAdmit'), (1, 'CStew'), (1, 'CReport'))}


def step_name(visit, mask, detail=''):
    if visit == 'A':
        if mask == 0:
            return mission.START
        if mask == 3:
            return 'CastleRev5ADone1'  # Preserve the journal key in existing Day 2 saves.
    return f'CastleRev5{detail or JOURNAL_STATES[visit][mask]}{mask}'


def journal_stages():
    for visit, (area, points) in VISITS.items():
        matches = [(m, step, '') for m, step in JOURNAL_STATES[visit].items()]
        matches += [(m, dt, dt) for m, dt in SUBSTEPS.get(visit, ())]
        for mask, detail, step_detail in sorted(matches, key=lambda args: (args[0].bit_count(),
                                                                           tuple(GUIDANCE).index(args[1]))):
            progress = f'{MAP_LABELS[area]} · {mask.bit_count()}/{len(points)}'
            description = progress + '\n' + textwrap.fill(GUIDANCE[detail][0], width=44)
            yield mission.Stage(step_name(visit, mask, step_detail), OBJECTIVES[detail], description, (), '')
        if visit in NEXT:
            for step, objective, details in dreams.journal_entries(NEXT[visit]):
                yield mission.Stage(step, objective, details, (), '')


JOURNAL = mission.Mission(TAG.rstrip('_'), TITLE, .285, (*plan.stages(), *journal_stages()), 'Day 4 · The Feast · 3/3 · Complete', '')
CHOICES = {
    'Scientist': {101: 'It grew back together.', 102: 'The cut stayed open.'},
    'Toma': {101: 'Add the seeds.', 102: 'Not yet.'},
    'Ganondorf': {101: 'Return to Kakariko.'},
}


def actor(role):
    return TAG + role


def seated_actor(role):
    return actor(role) + 'Seated'


EPISODES = dict(copy.EPISODES, Rook={
    key: (('Rook', line),) for key, (_, line) in GUIDANCE.items()
})
for role, greeting in copy.HOME.items():
    EPISODES[role] = dict(EPISODES[role], Home=((role, greeting),))
SEATED = layout.DINNER_SEATS
SPEAKERS = (*map(actor, layout.DONORS), actor('Audience'), actor('Ganondorf'), *map(seated_actor, SEATED))
PACK_ACTORS = (*SPEAKERS, layout.DINNER_POSE, CASTLE_BED, QUEST_EXIT, *CRATES, layout.RAIL)


def labels(episodes):
    return {f'{sequence}{i}': (speaker, line) for sequence, lines in episodes.items()
            for i, (speaker, line) in enumerate(lines, 1)}
def reply_slots(episodes):
    keys = [f'{sequence}{i + 1}' for sequence, lines in episodes.items()
            for i, (speaker, line) in enumerate(lines)
            if speaker == 'Zelda' and i > 0 and lines[i - 1][0] not in (None, 'Zelda') and len(line.split()) <= 4]
    return {key: i for i, key in enumerate(keys, 1)}


def script_pages(episodes):
    replies = reply_slots(episodes)
    return {(f'{replies[key]:04d}' if key in replies else key): textwrap.fill(
        talk.choice_period(line) if key in replies and not line.endswith('?') else line,
        width=43, break_long_words=False, break_on_hyphens=False)
        for key, (_, line) in labels(episodes).items()}


def spoken_labels(pages, replies):
    return {key: line for key, line in pages.items() if key not in replies}


def link_line(event, cards, replies, sequence, index, following):
    key, answer = f'{sequence}{index}', f'{sequence}{index + 1}'
    if key in replies:
        return following
    card = cards[key]
    if answer not in replies:
        return link(card, following)
    close = event.action('CloseReply' + answer, 'GameSystemActor', 'EventCloseMessageDialog',
                         {'IsWaitEnd': True}, following)
    pond_round.choice(card, event, {0: close}, labels=(replies[answer],), name='ChooseReply' + answer)
    return card


def link(card, following=None):
    from evfl.util import make_index

    card.data.nxt = make_index(following)
    return card


def named(chart, cards, speakers):
    # SystemTextNPC is the fallback for nameless notices. Named cards use
    # native speaker headers even when the speaker is Zelda or off-camera.
    from evfl.common import ActorIdentifier

    root = chart.actors[0]
    root.identifier = ActorIdentifier('SystemTextNPC')
    root.params.data.pop('ExceptionalBindType', None)
    for key, (speaker, _) in speakers.items():
        if speaker == 'Navi':
            bind_navi(travel.EventGraph(chart), cards[key])
        elif speaker is not None:
            talk.name_dialogue(chart, actor(speaker), cards=[cards[key]])



def seated_episodes(role):
    keys = ('Feast', 'Expecting') if role == 'Bram' else ('Feast',)
    return {key: EPISODES[role][key] for key in keys}


def messages(language):
    pages = {actor(role): script_pages(episodes) for role, episodes in EPISODES.items()}
    dinner = pages[actor('Ganondorf')]
    dinner['Dinner3'] = textwrap.fill(dinner['Dinner3'], width=32)
    compliment = f'Dinner{finale.BITE}'
    dinner[compliment] = ' '.join(dinner[compliment].split()).replace('. ', '.\n')
    for role, choices in CHOICES.items():
        pages[actor(role)].update({f'{index:04}': text for index, text in choices.items()})
    pages[ROOK_INTRO] = script_pages({'Opening': copy.ROOK_INTRO})
    pages[patrols.WARNING] = script_pages({'Warning': copy.ROOK_WARNING})
    for role in SEATED:
        pages[seated_actor(role)] = script_pages(seated_episodes(role))
    destinations = {f'{i:04}': f'Day {i - 2}.' for i, _ in enumerate(TIMES, 3)}
    opening = script_pages({'Opening': copy.OPENING})
    # The first opening's one answer occupies label 1 in the Kakariko flow.
    pages[TENT_BED] = dict(ChildCozy='Looks cozy.', Cozy='Looks cozy.\nLet Sheik handle this mission.',
                           RematchLink='Zelda is waiting outside the tent.\nSpeak to her when you’re ready.',
                           RematchSheik='Your work at the castle is done.\nShare the plan with Link outside\nthe tent.')
    pages[KAKARIKO_BED] = dict(opening, Resume='Which day should Zelda return to?',
                               Locked=plan.BED_HINT, Trials=plan.BED_TRIALS, TalkToImpa=plan.BED_RETURN, **{
        '0002': 'Stay in Kakariko.', **destinations,
    })
    pages[CASTLE_BED] = {
        'Hint': 'Play Zelda’s Lullaby at the Triforce\nto open the way, Princess.',
        'Leave': 'Zelda can travel through time here.\nWhere should she go?',
        'Wait': 'Zelda can travel through time here.\nThere’s still something to do today.',
        '0001': 'Return to Kakariko.', '0002': 'Cancel.', **destinations,
    }
    pages |= dreams.wrap_pages() | plan.messages() | {
        patrols.FLOW: patrols.CARDS,
        PUMPKIN_CRATE: FRUIT_CARDS | {'0001': 'Look for a scar.', '0002': 'Make a small cut.',
                                      '0003': 'Leave them alone.', '0004': 'I’m still waiting, too.'},
        EPILOGUE: finale.HOMECOMING,
    }

    pages = locale.dialogue(language, pages)
    plan.highlight_impa(language, pages[plan.IMPA])
    # Stock MSBT size tag (group 0, type 2). Only Sela's aside is whispered.
    aside = pages[actor('Sela')]
    words = aside['Feast1'] if locale.catalog(language) else textwrap.fill(aside['Feast1'], width=38)
    aside['Feast1'] = struct.pack('<BHHHH', 0x0e, 0, 2, 2, 80) + words.encode('utf-8')
    return pages


def map_labels(language):
    labels = locale.localize(language, 'Map', {area.split('_')[-1]: name for area, name in MAP_LABELS.items()})
    return {area: labels[area.split('_')[-1]] for area in MAP_LABELS}


def journal_messages(language):
    from housing_localization import journal_text

    messages = locale.localize(language, 'Journal', JOURNAL.messages())
    return {key: journal_text(key, text) for key, text in messages.items()}


def names(language='en'):
    overrides = dict(PantryGuard='Pantry Guard', HallGuard='Hall Guard', GateGuard='Gate Guard', Audience='Ganondorf', Scientist='Lakeside Scientist')
    overrides['Mare'] = {'de': 'Stute', 'fr': 'Jument', 'it': 'Giumenta', 'es': 'Yegua'}.get(language, 'Mare')
    overrides.update(locale.catalog(language).get('Names', {}))
    return {actor(key) + '_Name': overrides.get(key, key) for key in (*EPISODES, 'Zelda')}


def flag(event, name, key, yes, no=None):
    return event.switch(name, 'GameDataActor', 'EventQueryIsGameDataBool',
                        {i: dest for i, dest in enumerate((yes, no)) if dest is not None},
                        {'GameDataName': key, 'Index': -1})


def set_flag(event, name, key, following=None, *, value=True):
    return outfit.write_flag(event, name, key, value, following)


def log(event, visit, mask, following=None, *, detail='', force=False):
    step = mission.COMPLETE if visit == 'D' and mask == 7 else step_name(visit, mask, detail)
    return event.action(f'Log{step}', 'ChallengeSystemActor', 'EventTriggerProgressChallengeStep',
                        mission.progress_params(JOURNAL, step) | {'IsIgnoreCompletedChallenge': force}, following)


def visit_select(event, prefix, routes):
    entry = routes['A']
    for visit, key in PHASES.items():
        entry = flag(event, prefix + visit, key, routes[visit], entry)
    return entry


def completed(event, prefix, visit, yes, no):
    for point in reversed(completion_flags(visit)):
        yes = flag(event, prefix + point.removeprefix(TAG), point, yes, no)
    return yes


def completion_flags(visit):
    # Day 2's old saves may already have the scientist's warning. On a
    # fresh game only the deduction can set PLAN, and it requires Kit.
    if visit == 'C':
        return (*VISITS[visit][1], REPORTED_TO_MAE)
    return (PLAN,) if visit == 'A' else VISITS[visit][1]


def save(event, name):
    return event.action(name, 'GameSystemActor', 'EventTriggerRequestAutoSave', {})


def credit_with_reveal(event, prefix, key, visit, mask, after):
    shot = bed_glow.immediate(event, prefix, visit, after)
    progress = set_flag(event, 'Credit' + prefix, key, log(event, visit, mask, shot))
    return bed_glow.suspend(event, prefix, progress)


def start(event, following):
    return set_flag(event, 'StartRevision5', STARTED, log(event, 'A', 0, following, force=True))


def bind_navi(event, card):
    # The fairy's own event performer owns this card, including its stock
    # dialog style. Don't put a "Navi" name on an NPC or SystemTextNPC box.
    from light_temple_realm_story import bind_nearest

    if not any(a.identifier.name == 'Npc_Navi' for a in event.chart.actors):
        bind_nearest(event, 'Npc_Navi')
    card.data.actor, card.data.actor_action = event.command('Npc_Navi', talk.ACTION, 'actions')


def opening(event, cards, after):
    return link_line(event, cards, reply_slots({'Opening': copy.OPENING}), 'Opening', 1, after)


def chart_scenes(chart, episodes):
    cards = {card.data.params.data['MessageId'].rsplit(':', 1)[1]: card for card in chart.events}
    event = travel.EventGraph(chart)
    replies = reply_slots(episodes)
    named(chart, cards, spoken_labels(labels(episodes), replies))

    def scene(sequence, then=None, *, start=1, stop=None):
        for i in reversed(range(start, (stop or len(episodes[sequence])) + 1)):
            then = link_line(event, cards, replies, sequence, i, then)
        return then

    return event, cards, scene


def preparation_log(event, prefix, after, *, has_admission=False, has_spice=False):
    if has_admission:
        return flag(event, prefix + 'SpiceForLog', patrols.SPICE,
                    log(event, 'C', 1, after, detail='CStew'),
                    log(event, 'C', 1, after, detail='CSpice'))
    if has_spice:
        return flag(event, prefix + 'AdmissionForLog', ADMITTED,
                    log(event, 'C', 1, after, detail='CStew'),
                    log(event, 'C', 1, after, detail='CAdmit'))
    raise ValueError('Preparation log requires a new admission or spice packet')


def in_default_castle(event, home, dated):
    from carpenter_construction import CURRENT_BANC
    from castle_royal_entry import AREA

    return event.switch('InDefaultCastle', 'GameDataActor', 'EventQueryIsGameDataString64',
                        {0: home, 1: dated}, {'GameDataName': CURRENT_BANC, 'Index': -1, 'Value': AREA})


def configure_talk(chart, role, seated=False):
    from evfl.util import make_index

    episodes = seated_episodes(role) if seated else EPISODES[role]
    event, cards, scene = chart_scenes(chart, episodes)
    routes = {visit: None for visit in VISITS}

    def credit(key, visit, mask, *, detail=''):
        name = key.removeprefix(TAG)
        following = save(event, 'Save' + name)
        if key == PLAN:
            return credit_with_reveal(event, name, key, visit, mask, following)
        return set_flag(event, 'Credit' + name, key, log(event, visit, mask, following, detail=detail))

    def give(item, afterwards):
        return pond_prize.present(event, scene('Got' + item), GIFT_MODELS[item], item, afterwards)

    if 'Feast' in episodes:
        routes['D'] = scene('Feast')
    if role == 'Kit':
        collect = scene('Spice', give('Spice', set_flag(event, 'CarryTheSpice', patrols.SPICE,
                        preparation_log(event, 'Kit', save(event, 'SaveSpice'), has_spice=True))))
        spice = flag(event, 'StewAlreadyMade', STEW, scene('Delivered'),
                     flag(event, 'AlreadyHasSpice', patrols.SPICE, scene('SpiceAgain'), collect))
        no_pass = flag(event, 'HasMaesApproval', APPROVAL, scene('NeedBram'), scene('NeedPass'))
        witness = scene('Warning', credit(PUMPKIN_CLUE, 'A', 1))
        routes.update(A=flag(event, 'WarnedAlready', PLAN, scene('Safe'),
                             flag(event, 'HeardKitAlready', PUMPKIN_CLUE, scene('WarningAgain'), witness)),
                      B=scene('Library'),
                      C=flag(event, 'KitchenPassFirst', PASS, spice, no_pass))
    elif role == 'Scientist':
        question = cards['Deduction1']
        wrong = scene('Wrong', question)
        right = scene('Warning', credit(PLAN, 'A', 3))
        pond_round.choice(question, event, {0: right, 1: wrong},
                          labels=(101, 102), name='ChooseDeduction', default=1)
        routes['A'] = flag(event, 'HeardTheWarning', PLAN, scene('Repeat'),
                           flag(event, 'HeardFromKit', PUMPKIN_CLUE, question, scene('Early')))
    elif role == 'Eda' and not seated:
        routes.update(A=scene('Warning'), B=scene('Deliveries'))
    elif role == 'Len' and not seated:
        routes.update(B=scene('Deliveries'), C=scene('Squeak'))
    elif role == 'Tess' and not seated:
        routes.update(B=scene('Call'), C=scene('Watch'))
    elif role == 'Mae' and not seated:
        routes['A'] = scene('History')
        routes['B'] = flag(event, 'FoundTheFruit', PUMPKIN, scene('Found'), scene('Mare'))
        seen = set_flag(event, 'AllowFreshBedReveal', bed_glow.SHOWN['C'], bed_glow.from_mae(event), value=False)
        finished = set_flag(event, 'ReportedToMae', REPORTED_TO_MAE, log(event, 'C', 3, seen))
        report = scene('Report', bed_glow.suspend(event, 'Mae', finished))
        now = flag(event, 'CollectedSpice', patrols.SPICE, scene('Carrying'), scene('PassIssued'))
        approved = flag(event, 'HasKitchenPass', PASS, now, scene('ApprovalAgain'))
        negotiate = flag(event, 'HasApproval', APPROVAL, approved,
                         scene('Approval', credit(APPROVAL, 'C', 0, detail='CBram')))
        routes['C'] = flag(event, 'StewIsReady', STEW,
                           flag(event, 'AlreadyReported', REPORTED_TO_MAE, scene('Reported'), report), negotiate)
    elif role == 'Bram':
        if seated:
            routes['D'] = flag(event, 'KingReceived', AUDIENCE, routes['D'], scene('Expecting'))
        else:
            get = scene('Pass', give('Pass', credit(PASS, 'C', 1)))
            before = flag(event, 'MaeAgreed', APPROVAL, get, scene('Early'))
            gate = flag(event, 'PassShown', ADMITTED, scene('Admitted'), scene('PassAgain'))
            kitchen = flag(event, 'FetchedSpices', patrols.SPICE, gate, scene('FetchFirst'))
            ready = flag(event, 'MaeKnows', REPORTED_TO_MAE, scene('Finished'), scene('Ready'))
            routes.update(A=scene('First'), C=flag(event, 'SupperReady', STEW, ready,
                                                   flag(event, 'HasPass', PASS, kitchen, before)))
    elif role == 'PantryGuard':
        # Reload at the kitchen post so collision and art go away together.
        open_ = castle_load(event, 'OpenTheKitchen', TIME3, start_pos=layout.PASS_LANDING)
        admit = set_flag(event, 'CreditPassPresentation', ADMITTED,
                         preparation_log(event, 'Guard', open_, has_admission=True))
        inside = flag(event, 'FinishedCooking', STEW, scene('Admitted'),
                      flag(event, 'HasSpices', patrols.SPICE, scene('Admitted'), scene('GetSpice')))
        routes.update(A=scene('Closed'), C=flag(event, 'AdmittedToService', ADMITTED, inside,
                                               flag(event, 'ShowPass', PASS, scene('Admit', admit), scene('NoPass'))))
    elif role == 'HallGuard':
        routes.update(A=scene('First'), B=scene('Deliveries'),
                      C=flag(event, 'AdmittedToService', ADMITTED, scene('AtStores'), scene('Prep')),
                      D=flag(event, 'DinnerOver', DONE, scene('Quiet'),
                             flag(event, 'HasReceived', AUDIENCE, scene('Dinner'), scene('Feast'))))
    elif role == 'Toma':
        consume = scene('Commit', set_flag(event, 'UsePumpkin', HOLDING_PUMPKIN,
                        set_flag(event, 'UseSpice', patrols.SPICE, credit(STEW, 'C', 1, detail='CReport'), value=False), value=False))
        prepare_now = cards['Private1']
        pond_round.choice(prepare_now, event, {0: consume}, labels=(101, 102), name='ChooseStew', default=1)
        covered = flag(event, 'MaeKnows', REPORTED_TO_MAE, scene('Covered'), scene('KeepStew'))
        prepare = flag(event, 'StewAlreadyMade', STEW, covered,
                       flag(event, 'StillHasPumpkin', HOLDING_PUMPKIN,
                            flag(event, 'HasSpicePacket', patrols.SPICE, scene('Agree', prepare_now), scene('FindSpice')),
                            scene('FindPumpkin')))
        routes.update(A=scene('First'), C=flag(event, 'PantryGuardAdmittedZelda', ADMITTED, prepare),
                      D=flag(event, 'HasServed', SERVED, scene('Feast'), scene('BeforeServing')))
    elif role in patrols.ACTORS:
        routes['C'] = scene('Inspection')
        if role == 'Vara':
            routes['D'] = flag(event, 'HasReceived', AUDIENCE, scene('Feast'), scene('Audience'))
    elif role == 'Mare':
        routes['B'] = scene('Comfort')
    elif role in ('Holt', 'GateGuard'):
        outing = visit_select(event, 'Watch', dict(A=scene('Search'), B=scene('Deliveries'),
                                                    C=scene('Inspection'), D=scene('Feast')))
        greeting = scene('Greeting')
        lines = flag(event, 'OnCastleVisit', OUTSIDE, flag(event, 'DatedGarden', STARTED, outing, greeting), greeting)
        chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, lines))
        return
    elif role == 'Rook':
        guide = {key: scene(key) for key in GUIDANCE}
        c_after_pass = flag(event, 'SpiceCarried', patrols.SPICE,
                            flag(event, 'CanEnterWithSpice', ADMITTED, guide['CStew'], guide['CAdmit']),
                            flag(event, 'CanEnterWithoutSpice', ADMITTED, guide['CSpice'], guide['CEntry']))
        routes = {
            'A': flag(event, 'PlanReady', PLAN, guide['ADone'],
                      flag(event, 'HeardPumpkinClue', PUMPKIN_CLUE, guide['AScientist'], guide['AKit'])),
            'B': flag(event, 'FoundPumpkin', PUMPKIN, guide['BDone'], guide['BCrates']),
            'C': flag(event, 'StewReady', STEW,
                      flag(event, 'ReportedToMae', REPORTED_TO_MAE, guide['CDone'], guide['CReport']),
                      flag(event, 'HasPass', PASS, c_after_pass,
                           flag(event, 'MaeAnswered', APPROVAL, guide['CBram'], guide['CMae']))),
            'D': flag(event, 'FeastDone', DONE, guide['DQuiet'],
                      flag(event, 'FirstServing', SERVED, guide['DEnd'],
                           flag(event, 'ReceivedKing', AUDIENCE, guide['DServe'], guide['DWelcome']))),
        }
    entry = visit_select(event, 'Talk', routes)
    entry = flag(event, 'OnThisQuest', STARTED, entry)
    if 'Home' in episodes:
        entry = in_default_castle(event, scene('Home'), entry)
    chart.entry_points[0].main_event = make_index(entry)


def configure_crate(chart):
    from evfl.util import make_index

    event = travel.EventGraph(chart)
    cards = dict(zip(FRUIT_CARDS, chart.events, strict=True))
    pond_round.system_speaker(chart)
    cue = bed_glow.from_delivery(event)
    credit = set_flag(event, 'FoundPumpkin', PUMPKIN,
                      set_flag(event, 'CarryPumpkin', HOLDING_PUMPKIN, log(event, 'B', 1, cue)))
    credit = bed_glow.suspend(event, 'Pumpkin', credit)
    gift = pond_prize.present(event, cards['Find'], SEED_MODEL, 'PumpkinSeeds', credit)
    test = link(cards['Cut'], link(cards['Seeds'], gift))
    retry = link(cards['Scar'], cards['Search'])
    pond_round.choice(cards['Search'], event, {0: retry, 1: test}, labels=(1, 2, 3), default=2,
                      name='InspectThePumpkins')
    # Keep the conversation outside the retry loop. Slots 1–3 belong to the fruit puzzle.
    bind_navi(event, cards['Mare1'])
    opening = link_line(event, cards, {'Mare2': 4}, 'Mare', 1, cards['Search'])
    search = flag(event, 'AlreadySearched', PUMPKIN, None, opening)
    search = flag(event, 'DeliveredEarlier', BACKSTEP,
                  flag(event, 'NotYetPreparing', PREPARATION, None, search))
    chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, search))


def time_transition(event, name, following):
    from light_temple import wait

    dark = wait(event, name + 'TimePasses', 45, following)
    fade = event.action(name + 'TimeVeil', 'UISystemActor', 'EventEventFadeOut',
                        dict(outfit.OUTFIT_FADE, Length=2), dark)
    return set_flag(event, name + 'ClearBedSongGlow', bedroom.SONG_GLOW, fade, value=False)


def castle_load(event, name, target, *, start_pos=bedroom.WAKE, dresser=False, fade_out=True):
    arrival = ZELDA_ARRIVAL if dresser else bedroom.TAG + 'Arrival'
    return pond_round.change_scene(event, name, target, start_pos, boot=talk.event_name(arrival), fade_out=fade_out)


def start_morning(event, following):
    # Set the clock behind the fade, only on day arrivals and nightmare wakes.
    return event.action('StartCastleMorning', 'EventWorldManagerController', 'EventTrigger_SetTime',
                        {'TimeHour': 9, 'TimeMin': 0}, following)


def from_time_zero(event):
    """The original Time 0 bed still looks and works like the original bed."""
    landing = visit_select(event, 'TimeZero', {
        visit: castle_load(event, 'WakeAt' + visit, area, dresser=True, fade_out=False)
        for visit, (area, _) in VISITS.items()
    })
    clear = outfit.write_flag(event, 'ClearOldExteriorReturn', OUTSIDE, False, landing)
    clear = outfit.write_flag(event, 'ClearOldOrganReturn', ORGAN_RETURN, False, clear)
    return flag(event, 'ReturnToAnActiveVisit', STARTED, time_transition(event, 'Quest', clear))


def to_kakariko(event, *, boot=SHEIK_RETURN, from_adult=False):
    from light_temple import wait

    routes = [pond_round.change_scene(event, f'ReturnToKakariko{i}', scene, KAKARIKO_START,
                                     boot=talk.event_name(boot), fade_out=False)
              for i, scene in enumerate(KAKARIKO_VARIANTS)]
    village = flag(event, 'KakarikoVariant', pedestal_quest.KAKARIKO_ALTERNATIVE, routes[1], routes[0])
    age = outfit.write_flag(event, 'BecomeAdult', travel.ERA, False, wait(event, 'CommitAdultAge', 2, village))
    as_sheik = outfit.write_flag(event, 'BecomeSheik', outfit.ACTIVE, True, age)
    if from_adult:
        # The knife is checked as Link or Sheik, never as young Zelda.
        remember = outfit.remember_adult_tunic(event, 'RememberLinksTunic', as_sheik)
        clear = flag(event, 'AlreadySheik', outfit.ACTIVE, as_sheik, remember)
    else:
        clear = outfit.clear_departing_costume(event, 'LeaveAsZelda', is_child=True, following=as_sheik)
    clear = outfit.write_flag(event, 'ClearOrganReturn', ORGAN_RETURN, False, clear)
    return outfit.write_flag(event, 'ClearExteriorReturn', OUTSIDE, False, clear)


def advance(event, prefix, visit, following):
    enter = set_flag(event, prefix + 'Enter' + visit, PHASES[visit], log(event, visit, 0, following))
    return set_flag(event, prefix + 'ResetVisitSong', bedroom.TRAVEL_READY, enter, value=False)


def option_number(visit):
    return TIMES.index(VISITS[visit][0]) + 3


def configure_castle_bed(chart):
    from evfl.util import make_index

    event = travel.EventGraph(chart)
    pond_round.system_speaker(chart)
    hint, leave, unfinished = chart.events

    def depart(name, destination):
        return time_transition(event, name, destination)
    back = depart('Back', to_kakariko(event))
    pond_round.choice(hint, event, {0: back}, labels=(1, 2), default=1, name='BeforeLullaby')
    pond_round.choice(leave, event, {0: back}, labels=(1, 2), default=1, name='LeaveChoice')
    pond_round.choice(unfinished, event, {0: back}, labels=(1, 2), default=1, name='UnfinishedChoice')
    routes = {}
    for here in VISITS:
        if here in NEXT:
            visit = NEXT[here]
            travel_to = time_transition(event, 'LeaveFor' + visit, dreams.start(event, 'DreamBefore' + visit, visit))
            offer = event.action('Offer' + visit, 'SystemTextNPC', talk.ACTION, dict(leave.data.params.data))
            pond_round.choice(offer, event, {0: back, 1: travel_to}, labels=(1, option_number(visit), 2),
                              default=2, name='Select' + visit)
        else:
            offer = leave
        if here in NEXT:
            offer = flag(event, 'PlayedFor' + here, bedroom.TRAVEL_READY, offer, hint)
        routes[here] = completed(event, 'Finished' + here, here, offer, unfinished)
    offer = visit_select(event, 'Bed', routes)
    # A reused castle map in an old save can send Zelda back, but it
    # cannot start the story before Sheik learns to travel from Impa.
    offer = flag(event, 'HasNewQuest', STARTED, offer, unfinished)
    ready = flag(event, 'HasUnlockedBed', bedroom.UNLOCKED, offer, hint)
    chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, ready))


def configure_kakariko_bed(chart):
    from evfl.util import make_index
    from light_temple import wait

    event = travel.EventGraph(chart)
    cards = {card.data.params.data['MessageId'].rsplit(':', 1)[1]: card for card in chart.events}
    native = event.call('OrdinaryBed', 'LinkSleepInBed', 'CommonBed', {})
    pond_round.system_speaker(chart)
    episodes = {'Opening': copy.OPENING}
    named(chart, cards, spoken_labels(labels(episodes), reply_slots(episodes)))

    def depart(name, visit, *, progressing=False):
        following = castle_load(event, name, VISITS[visit][0], dresser=True, fade_out=False)
        if progressing:
            following = dreams.start(event, name + 'Dream', visit)
        # The third dream takes place as adult Sheik. Don't briefly equip
        # or load a child actor when entering it directly from Kakariko.
        if not (progressing and visit == 'D'):
            following = wait(event, name + 'CommitEra', 2, following)
            following = outfit.write_flag(event, name + 'CommitChild', travel.ERA, True, following)
            following = outfit.clear_departing_costume(event, name, is_child=False, following=following)
        following = outfit.write_flag(event, name + 'ClearExteriorReturn', OUTSIDE, False, following)
        following = outfit.write_flag(event, name + 'ClearOrganReturn', ORGAN_RETURN, False, following)
        return time_transition(event, name, following)

    def choice(name, visit, target, card='Resume'):
        question = event.action(name, 'SystemTextNPC', talk.ACTION, dict(cards[card].data.params.data))
        pond_round.choice(question, event, {0: target}, labels=(option_number(visit), 2), default=1,
                          name=name + 'Choice')
        return question

    reentry = {}
    for here in VISITS:
        resume = depart('Resume' + here, here)
        current = choice('OfferCurrent' + here, here, resume)
        if here in NEXT:
            visit = NEXT[here]
            next_only = choice('OfferPending' + visit, visit, depart('Progress' + visit, visit, progressing=True))
            next_only = flag(event, 'PlayedBeforeLeaving' + here, bedroom.TRAVEL_READY, next_only, current)
        else:
            next_only = native
        reentry[here] = completed(event, 'BackFrom' + here, here, next_only, current)
    entered = start(event, depart('FirstVisit', 'A'))
    first = opening(event, cards, set_flag(event, 'BringImpasLightToTheCastle', bedroom.UNLOCKED, entered))
    resume = visit_select(event, 'Kakariko', reentry)
    for key in ('Locked', 'Trials', 'TalkToImpa'):
        link(cards[key])
    lesson = plan.require_clears(event, 'BeforeBed', cards['TalkToImpa'], cards['Trials'])
    learn = flag(event, 'HeardImpaYet', plan.LESSON, lesson, cards['Locked'])
    unlocked = flag(event, 'ImpaTaughtTimeTravel', plan.READY, first, learn)
    quest = flag(event, 'AlreadyHasVisit', STARTED, resume, unlocked)
    finished = flag(event, 'CompletedFeast', DONE, native, quest)
    adult = plan.adult_sheik(event, 'RequireAdultSheik', finished, native)
    chart.entry_points[0].main_event = make_index(adult)


def configure_tent_bed(chart):
    from evfl.util import make_index
    import heroes_call
    from light_temple import FINISHED_ONCE

    pond_round.system_speaker(chart)
    graph = travel.EventGraph(chart)
    cozy, child, link_hint, sheik_hint = map(link, chart.events)
    reunion = flag(graph, 'NextAtTheTent', outfit.ACTIVE, sheik_hint, link_hint)
    rest = flag(graph, 'SheikAtTent', outfit.ACTIVE, child, cozy)
    adult = heroes_call.at_reunion(graph, reunion, rest)
    # The desert crossing is open before the rescue. Match the outdoor
    # speakers and use the neutral bed line until they can appear.
    adult = flag(graph, 'RescuedAtSea', FINISHED_ONCE, adult,
                 flag(graph, 'AlreadyHasPlan', plan.BEGUN, adult, child))
    age = graph.switch('ShelterBedAge', 'Player_Event', 'EventQueryPlayerIsChild', {0: child, 1: adult})
    chart.entry_points[0].main_event = make_index(age)


def configure_exit(chart):
    from evfl.util import make_index
    import castle_royal_entry as royal

    event = travel.EventGraph(chart)
    outside = pond_round.change_scene(event, 'CastleGrounds', royal.STOCK, royal.START_OUTSIDE,
                                     boot=talk.event_name(bedroom.TAG + 'Arrival'))
    outside = outfit.write_flag(event, 'ReturnToThisVisit', OUTSIDE, True, outside)
    chart.entry_points[0].main_event = make_index(bedroom.royal_branch(event, outside))
    del chart.actors[0]


def outside_gate(event, default):
    from castle_royal_entry import START_BOSS

    routes = {visit: outfit.write_flag(event, 'Exterior' + visit + 'ClearReturn', OUTSIDE, False,
                                       castle_load(event, 'Exterior' + visit, area, start_pos=START_BOSS))
              for visit, (area, _) in VISITS.items()}
    outing = flag(event, 'ReturningFromDatedGarden', OUTSIDE, visit_select(event, 'Exterior', routes), default)
    return flag(event, 'ExteriorQuestStarted', STARTED, outing, default)


def register_event_dependencies(name, row, donor):
    import castle_visitors as visitors

    gifts = (PUMPKIN_CRATE, actor('Kit'), actor('Bram'), *(visitors.TAG + role for role in visitors.kitchen.INGREDIENTS))
    if name in {talk.event_name(gift) for gift in gifts}:
        row['SubFlowList'] = ['Dm_SY_Get']
    elif name in {talk.event_name(trial.song) for trial in plan.TRIALS}:
        row['SubFlowList'] = donor['SubFlowList']
    elif name == talk.event_name(KAKARIKO_BED):
        row['SubFlowList'] = ['LinkSleepInBed', *donor['SubFlowList']]
        row['BgmNameList'] = donor['BgmNameList']


def add_kakariko(village, scene_path, resource, api):
    # The stock Impa-house bed already has a reservation, bed anchors and
    # ReturnFromDreamWorld entry in both adult maps. Redirect only its
    # request; the new event delegates all ordinary sleep to the stock flow.
    placements = {}
    for area in KAKARIKO_VARIANTS:
        path = scene_path(area, 'Static')
        original = village['maps'][path]
        scene = api.byml.loads(original)
        requests = [item for item in scene['Actors'] if item['Gyaml'] == 'EventRequestActor'
                    and item.get('Dynamic', {}).get('RequestEventName') == NATIVE_SLEEP]
        request, = requests
        request['Dynamic']['RequestEventName'] = talk.event_name(KAKARIKO_BED)
        binary = api.byml.dumps(scene)
        village['maps'][path] = binary
        resource.need(path, resource.get(path) + max(0, len(binary) - len(original)) + 8192)
        placements[area] = dict(request_hash=request['Hash'], event=talk.event_name(KAKARIKO_BED),
                                start=KAKARIKO_START)
    village['report']['kings_second_helping_bed'] = placements



def compile_assets(destination):
    for role, (_, _, _, idle) in layout.DONORS.items():
        speaker = actor(role)
        episodes = EPISODES[role]
        talk.compile_assets(speaker, destination, talk.message_file(speaker),
                            tuple(spoken_labels(labels(episodes), reply_slots(episodes))),
                            interaction=None if patrols.ACTORS.get(role) == speaker else
                            talk.interaction_graph(speaker, speaker, command=idle),
                            configure=partial(configure_talk, role=role))
    for role in SEATED:
        speaker = seated_actor(role)
        episodes = seated_episodes(role)
        talk.compile_assets(speaker, destination, talk.message_file(speaker),
                            tuple(spoken_labels(labels(episodes), reply_slots(episodes))),
                            interaction=talk.interaction_graph(speaker, speaker, command=layout.CHAIR_IDLE),
                            configure=partial(configure_talk, role=role, seated=True))
    speaker = actor('Audience')
    episodes = EPISODES['Audience']
    talk.compile_assets(speaker, destination, talk.message_file(speaker),
                        tuple(spoken_labels(labels(episodes), reply_slots(episodes))),
                        interaction=talk.interaction_graph(speaker, speaker, command=layout.KNEEL),
                        configure=partial(finale.configure, role='Audience'))
    episodes = EPISODES['Ganondorf']
    hall.compile_door(actor('Ganondorf'), destination, tuple(spoken_labels(labels(episodes), reply_slots(episodes))),
                      partial(finale.configure, role='Ganondorf'), action=talk.TALK_ACTION)
    # Both the passage and the old-save fallback use the same cards and reply IDs.
    aside = {'Aside': EPISODES['Ganondorf']['Aside']}
    talk.compile_assets(PASSAGE, destination, talk.message_file(actor('Ganondorf')),
                        tuple(spoken_labels(labels(aside), reply_slots(aside))),
                        configure=partial(finale.configure, role='Ganondorf', passage=True))
    opening_pages = {'Opening': copy.ROOK_INTRO}
    talk.compile_assets(ROOK_INTRO, destination, talk.message_file(ROOK_INTRO),
                        tuple(spoken_labels(labels(opening_pages), reply_slots(opening_pages))),
                        configure=intro.configure)
    hall.compile_door(CASTLE_BED, destination, ('Hint', 'Leave', 'Wait'), configure_castle_bed, check=True)
    talk.compile_assets(KAKARIKO_BED, destination, talk.message_file(KAKARIKO_BED),
                        ('Resume', 'Opening1', 'Locked', 'Trials', 'TalkToImpa'), configure=configure_kakariko_bed)
    hall.compile_door(TENT_BED, destination, ('Cozy', 'ChildCozy', 'RematchLink', 'RematchSheik'),
                      configure_tent_bed, check=True)
    bed_glow.compile_flow(destination)
    hall.compile_door(PUMPKIN_CRATE, destination, tuple(FRUIT_CARDS), configure_crate, check=True)
    talk.compile_assets(EPILOGUE, destination, talk.message_file(EPILOGUE), tuple(finale.HOMECOMING),
                        configure=finale.configure_homecoming)
    import navi_balloon as navi
    talk.compile_assets(FUTURE_HINT, destination, navi.CHAT.removesuffix('.msbt'),
                        (navi.label(navi.FUTURE), navi.label(navi.LEGACY)),
                        configure=finale.configure_future_hint)
    hall.compile_door(QUEST_EXIT, destination, (), configure_exit, action=talk.OPEN_ACTION)
    def castle_arrival(event, reveal):
        import heroes_call
        return plan.shelter_replay.verify_arrival(event, heroes_call.PLAN, start_morning(event, reveal))

    (destination / Path(talk.flow_path(ZELDA_ARRIVAL)).name).write_bytes(
        outfit.arrival_flow(ZELDA_ARRIVAL, outfit.dress_child, before_reveal=castle_arrival))
    (destination / Path(talk.flow_path(SHEIK_RETURN)).name).write_bytes(
        outfit.arrival_flow(SHEIK_RETURN, outfit.dress_adult,
                            before_reveal=lambda event, reveal: event.action(
                                'SaveAtImpasBed', 'GameSystemActor', 'EventTriggerRequestAutoSave', {}, reveal)))


def load_flows(maps, resource):
    for speaker in (*SPEAKERS, *SYSTEM_FLOWS):
        path = talk.flow_path(speaker)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)


if __name__ == '__main__':
    import castle_royal_entry
    import navi_balloon
    import organ_room_explore

    romfs = Path('lookup-src/romfs')
    bedroom.compile_assets(talk.ASSETS)
    compile_assets(talk.ASSETS)
    intro.compile_logic(romfs, talk.ASSETS)
    layout.compile_logic(romfs, talk.ASSETS)
    dreams.compile_assets(romfs, talk.ASSETS)
    patrols.compile_assets(romfs, talk.ASSETS)
    bed_glow.compile_assets(romfs, talk.ASSETS)
    castle_royal_entry.compile_assets(romfs, talk.ASSETS)
    organ_room_explore.compile_assets(talk.ASSETS)
    navi_balloon.compile_scenes(romfs, talk.ASSETS)
