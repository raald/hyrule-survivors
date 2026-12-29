"""Sheik finds the Forgotten Codex on Duality Peak and undertakes the three fountain trials."""
from dataclasses import dataclass, replace
from functools import partial
import math
from pathlib import Path

import carpenter_flags as flags
import character_talk as talk
import mountain_book
import dusk_island as dusk
import outfit_state as outfit
import pedestal_quest as quest
import pond_prize
import pond_round
import shelter_replay
import waystone_travel as travel

TAG = 'HyruleCastle_PrincessPlan_'
BEGUN, LESSON, READY = (TAG + part for part in ('Started', 'ImpasLesson', 'TimeTravelReady'))
# Independent of the replayable dinner flags. Append at the end of the save table.
FINISHED_ONCE = TAG + 'FinishedOnce'
# Stored after the mountain entries. SAVED is a fixed block in older saves.
SENT = TAG + 'SentForChronicles'
HUNT, REPORT = 'PrincessPlanDuskIsland', 'PrincessPlanDuskCipher'
SEARCH, DECODE = 'PrincessPlanDualityPeak', 'PrincessPlanDecodeChronicles'
IMPA = TAG + 'Impa'
AT_HOME = TAG + 'ImpaAtHome'
MODEL = 'Dm_Npc_Hylia_Impa_Adult'
IMPA_IDLE = 'Act_Normal_Wait'
OPACITY = .85
STOCK_SONG_DISABLED = 'FairyFountain_OcarinaEventOff'
LINK_PAD = TAG + 'OriginalFairyPrompt'
SHORTCUT = TAG + 'KnifeAccepted'
KNIFE, KNIFE_CHECK = TAG + 'Knife', TAG + 'KnifeCheck'
KNIFE_ARRIVAL = TAG + 'KnifeArrival'
CASTLE_REPLAY = TAG + 'CastleReplay'
WALLMASTER_LOGIC = 'Logic/InsideGanonCastle_Level_Room_15_Prefab_3c3b.logic.module.ainb'
WALLMASTER_RETURN = TAG + 'WallmasterReturn'
CRATER_START = 'PrincessPlanCraterReturn'
DRY_FLOOR = 'RuinsLandingArea'
CHAMBER = 'RuinsChamber'
# Base_A_05 is 23.425 m down the aisle. Its stairs top out at local
# Z -7.195, 60 cm above the landing. Close the passage just beyond them.
FENCE_Z, FENCE_Y = 16.60, -1.10
FENCE_PANELS = 4
FENCE_HALF_WIDTH = 4.60
KNIGHT_Z, LANDING_Y = 14., -1.70
FENCE_PARTS = ('ExitBlock', *(f'ExitRail{i}' for i in range(FENCE_PANELS)))
# Overlap the two sensors so the gate stays open until a returning player
# is clear of its collision, and stays shut on the way out.
RUINS_AREAS = {CHAMBER: (32., -21., FENCE_Z + 1.25), DRY_FLOOR: (19., -2.25, FENCE_Z - 1.25)}
KAKARIKO_POSITION = (1.35, .610, -3.32)
SCORE = tuple(f'PrincessPlanFountains{i}' for i in range(3)) + ('PrincessPlanReturnToImpa',)
MEET, TRAVEL = 'PrincessPlanMeetImpa', 'PrincessPlanUseImpasBed'
RELICS = (dusk.CARRIED, mountain_book.CARRIED)
HANDOFF_STEPS = (MEET, HUNT, REPORT, SEARCH, DECODE)


@dataclass(frozen=True)
class Guardian:
    actor: str
    lateral: float
    forward: float
    delay: float = 0.
    height: float = .02

    @property
    def counter(self):
        return pond_round.defeat_flag(self.actor)


@dataclass(frozen=True)
class Trial:
    label: str
    area: str
    pad_hash: int
    native_pad: str
    source: str
    donor_scene: str
    donor_hash: int
    field: tuple[Guardian, ...]

    @property
    def prefix(self):
        return TAG + self.label

    @property
    def armed(self):
        return self.prefix + 'Armed'

    @property
    def clear(self):
        return self.prefix + 'Cleared'

    @property
    def available(self):
        return self.prefix + 'SongAvailable'

    @property
    def song(self):
        return self.prefix + 'Song'

    @property
    def result(self):
        return self.prefix + 'Victory'

    @property
    def reveal(self):
        return self.prefix + 'Reveal' if self.label in ('River', 'Desert') else None

    @property
    def former_guardian(self):
        return 'Enemy_IronKnuckle_PrincessPlan' + self.label

    @property
    def legacy_counter(self):
        if self.former_guardian not in {g.actor for g in self.field}:
            return pond_round.defeat_flag(self.former_guardian)
        return None

    @property
    def logic(self):
        return 'Logic/' + self.prefix + '.logic.module.ainb'


# Marks are relative to the stock seal with positive forward toward the
# passage. The Freezards face the center of the semicircle.
FREEZARD_ARC = tuple(Guardian(f'Enemy_Freezard_PrincessPlanRiver{i}', 5.2 * math.sin(angle),
                               .55 + 5.2 * math.cos(angle))
                     for i, angle in enumerate((-math.pi / 2, -math.pi / 4, 0., math.pi / 4, math.pi / 2), 1))
WALLMASTER_WAVE = tuple(Guardian(f'Enemy_Wallmaster_PrincessPlanRuins{i}', x, z, (i - 1) * 300., height=6.)
                        for i, (x, z) in enumerate(((-2.2, 4.35), (2.4, 4.7), (-4.05, 2.1), (4.15, 1.9)), 1))
# Delays in frames from the fourth defeat, at 60 fps.
WALLMASTER_REINFORCEMENTS = tuple(
    Guardian(f'Enemy_Wallmaster_PrincessPlanRuins{i}', x, z, delay=delay, height=6.)
    for i, (x, z, delay) in enumerate(((-3., 6.1, 60.), (0., 4.5, 180.), (3., 6.1, 300.)),
                                      len(WALLMASTER_WAVE) + 1))
TRIALS = (
    Trial('River', 'ZoraFountain_Adult', 13375999140519783515, 'Obj_TriForcePoint_A_03',
          'Enemy_Freezard', 'Banc/IceCavern/IceCavern_Static.bcett.byml.zs', 4194541240725322457, FREEZARD_ARC),
    Trial('Desert', 'DesertColossus_Adult', 13812028403709913537, 'Obj_TriForcePoint_A_05',
          'Enemy_IronKnuckle_Black', 'Banc/DreamWorld/IronKnuckleBlackStage_Static.bcett.byml.zs',
          13017744377029733350, (Guardian('Enemy_IronKnuckle_PrincessPlanDesert', 0., KNIGHT_Z,
                                        height=LANDING_Y + .05),)),
    # Keep the internal Ruins key for existing saves and defeat counters.
    Trial('Ruins', 'DeathMountainTrail_Adult', 15242597595648756116, 'Obj_TriForcePoint_A_02',
          'Enemy_Wallmaster', 'Banc/InsideGanonCastle/InsideGanonCastle_Static.bcett.byml.zs',
          8369463463599812559, WALLMASTER_WAVE + WALLMASTER_REINFORCEMENTS),
)
# Both ages share one quest, one set of event flows and three credits.
CHILD_TRIALS = tuple(replace(t, area=t.area.removesuffix('_Adult') + '_Child', pad_hash=pad)
                     for t, pad in zip(TRIALS, (12123246368653185977, 7931427287617294825,
                                               1296690888128037896), strict=True))
# Keep all three existing save slots in their original order.
DEFEAT_ACTORS = (*(trial.former_guardian for trial in TRIALS),
                 *(g.actor for trial in TRIALS if trial.legacy_counter for g in trial.field))
SAVED = (BEGUN, LESSON, READY, *(trial.clear for trial in TRIALS))
FLOWS = (KNIFE_CHECK, KNIFE_ARRIVAL, CASTLE_REPLAY, WALLMASTER_RETURN,
         *(flow for trial in TRIALS for flow in (trial.song, trial.result, trial.reveal) if flow))
GLOW, ABSORB = TAG + 'SealLight', TAG + 'SheikLight'
REVEAL_DUE = TAG + 'RevealDue'
RESUMMON = TAG + 'Resummon'
TRANSIENT = (*(trial.armed for trial in TRIALS), GLOW, ABSORB, REVEAL_DUE, RESUMMON)
CLEANSED = {
    'Cleansed1': 'One fountain cleansed.',
    'Cleansed2': 'Two fountains cleansed.',
    'Cleansed3': 'Three fountains cleansed.\nReturn to Impa.',
}
CARD_TEXT = {
    'Link': 'I must speak with Zelda alone. I’ll wait here.',
    'Beacon': 'Link, when we fled the castle, I left something of Zelda’s with a lighthouse keeper. Will you help me recover it?',
    'Watch': 'You’ve checked the shore twice, Zelda, and your hand’s still on your knife. Who taught you that?',
    '0001': 'You taught me.',
    'Vow': 'So I did. For seven years I taught you to hide the light in your hands. Even a flicker might have given us away.',
    'Plate': 'Now it’s time to wake that light. You’ll need what I left with a lighthouse keeper the night we fled the castle.',
    'Boat': 'West of the village, by the open sea, a Zora rents boats. Mind what you sign. He sells land, too.',
    'Course': 'The two torches on the open sea mark the way to Dusk Island. I need an ancient code hidden there.',
    '0004': 'I’ll go there.',
    'Guards': 'You’ll find the code on a black disc atop the ruined lighthouse. Bring it back to me here at the tent.',
    '0005': 'Understood.',
    'BookOnly': 'I know those stitches. I bound that book myself. To read it, we’ll need what’s hidden in the lighthouse.',
    'Both': 'The Dusk Cipher and the book... I had little hope of seeing them together again. Thank you, Link.',
    'Thanks': 'The Dusk Cipher... I feared it was lost when the beacon went dark. Thank you, Link.',
    'Private': 'Will you send Zelda to me? What I have to say is for her ears alone.',
    'Read': 'Zelda, hold the Dusk Cipher to the light. Where have you seen those stars?',
    '0002': 'Above my bed.',
    'Lampshade': 'I never quite got the holes in that lampshade right. You’d sit up in bed and point to the missing star.',
    'Disc': 'One missing star here would cost us a word. We’ll need this disc to read a page I hid for you.',
    'Peak': 'I sewed the page into a book my people hid on Duality Peak. It tells how to wake the light in your hands.',
    'Climb': 'Start at Zora’s Fountain. Climb the snowy side of Duality Peak, then follow the ash down the far side.',
    'Depart': 'Find the book on Duality Peak and bring it to my house in Kakariko, Zelda. We’ll read it together.',
    'Found': 'You’ve found the book, too. See that loose thread on the cover? I sewed the page in there myself.',
    'Meet': 'Bring both to my house in Kakariko. We’ll read the page together. Tonight I’ll take the first watch, Zelda.',
    'FindBook': 'Climb Duality Peak from Zora’s Fountain. Look for the book at the foot of the ash slope and bring it back here.',
    'Decode': 'Hold the page still, Zelda. Let me turn the disc... There. Read me the first line.',
    '0003': 'Three sacred springs.',
    'First1': 'The fairy fountains, Zelda. Gather the light of all three and it can carry you into the past.',
    'First2': 'One is at Zora’s Fountain. Another lies at the Desert Colossus, beyond the wasteland.',
    'First3': 'The third lies high above Kakariko, on Death Mountain’s windy summit.',
    'First4': 'Be sure to wear Link’s tunics. The Goron Tunic shields you from heat. The Zora Tunic lets you breathe underwater.',
    'First5': 'Remember the lullaby we used to hum together, Zelda. Visit the three springs and bring their light home to Kakariko.',
    'Waiting': 'The river’s source, the far desert and Death Mountain’s windy summit. I’ll be here when you return.',
    'River': 'You came back from the river with both boots on this time. I never did find the other one.',
    'Desert': 'You once asked me where the sand ended. When I said I didn’t know, you packed us both a lunch.',
    'Ruins': 'And the mountain... You used to climb onto my shoulders so you could see the smoke over the roofs.',
    'Missing1': 'The Desert Colossus and Death Mountain’s windy summit are still waiting.',
    'Missing2': 'Two springs left. The source of the river, and Death Mountain’s windy summit.',
    'Missing3': 'One more. Climb to Death Mountain’s windy summit. You can see it from the village.',
    'Missing4': 'Go to the source of the river and the far side of the wasteland, at the Desert Colossus.',
    'Missing5': 'Just the Desert Colossus now. Mind the sand in your boots.',
    'Missing6': 'Follow the river to its source, beyond Zora’s Domain. That’s the last one.',
    'Learn1': 'Look at your hands. When you used to hum yourself to sleep, I could see that light under your door.',
    'Learn2': 'Rest in my bed here in Kakariko. Think of a morning at the castle. Let the light carry you back to that day.',
    'Learn3': 'You needn’t tell me what you mean to do. But you can come home whenever you need to.',
    'Ready': 'My bed is ready. When you’re ready, let the light take you back.',
    'RematchLink': 'Link, Zelda is waiting outside the tent. Speak to her when you’re ready to face Ganondorf again.',
    'RematchSheik': 'You’ve done all you can in the past, Zelda. Go to Link. Tell him how you’ll bring him back to the Temple of Light.',
    'Returned': 'There’s still tea in the pot, if you’d like some.',
}
BED_HINT = 'Sheik needs Impa’s guidance first.'
BED_TRIALS = 'Sheik still needs the light of\nall three fountains.'
BED_RETURN = 'Speak to Impa here as Sheik.'


def stages():
    from carpenter_mission import Stage
    from textwrap import fill

    yield Stage(MEET, 'Speak to Impa at Mirage Sea.',
                fill('Find Impa by the tent at Mirage Sea as adult Link or Sheik.', 44), RELICS, '')
    yield Stage(HUNT, 'Recover the ancient code.',
                fill('Two torches west of the sea Zoras mark the way to Dusk Island. '
                     'Find the black disc at the top of the ruined lighthouse.', 44), (dusk.CARRIED,), '')
    yield Stage(REPORT, 'Show Impa the cipher as Sheik.',
                fill('Return to the tent at Mirage Sea. Impa wishes to speak to Zelda alone.', 44), RELICS, '')
    yield Stage(SEARCH, 'Find the hidden book.',
                fill('Enter Duality Peak from Zora’s Fountain. Climb the snowy slope and descend the scorched '
                     'side to find the book.', 44), (mountain_book.CARRIED,), '')
    yield Stage(DECODE, 'Bring the Codex to Impa.',
                fill('As Sheik, take the Forgotten Codex and Dusk Cipher to Impa’s house in Kakariko.', 44), (), '')
    details = ('Impa needs the light of the springs at Zora’s Fountain, the Desert Colossus '
               'and Death Mountain’s windy summit.')
    for i, objective in enumerate(('Visit the three springs.', 'Visit the two remaining springs.',
                                   'Visit the last spring.')):
        yield Stage(SCORE[i], objective, f'Fountains cleansed · {i}/3\n' + fill(details, 44), (), '')
    yield Stage(SCORE[3], 'Bring the light to Impa.',
                'Fountains cleansed · 3/3\n' + fill('Sheik carries the light of all three springs. Return to Impa’s house in Kakariko.', 44), (), '')
    yield Stage(TRAVEL, 'Travel back to Hyrule Castle.',
                fill('Impa showed Sheik how to reach the past. As Sheik, rest in her bed in Kakariko.', 44), (), '')


SPOKEN = tuple(label for label in CARD_TEXT if not label.isnumeric())


def messages():
    from textwrap import fill

    impa = {key: fill(text, width=43, break_long_words=False) for key, text in CARD_TEXT.items()}
    return {IMPA: impa, KNIFE_CHECK: shelter_replay.PAGES, **{trial.result: CLEANSED for trial in TRIALS}}


def highlight_impa(language, cards):
    """Apply native colour tags after wrapping, including names split across lines."""
    import re
    from character_dialogue import colored_text

    lang = language if language in ('de', 'fr', 'es', 'it') else 'en'
    places = {
        'en': ('Duality Peak', 'Zora’s Fountain', 'Desert Colossus', 'Death Mountain', 'Kakariko'),
        'de': ('Zwiespaltgipfel', 'Quelle der Zoras', 'Wüstenkoloss', 'Todesbergs', 'Kakariko'),
        'fr': ('pic de la Dualité', 'fontaine Zora', 'colosse de la Déesse maléfique', 'montagne de la Mort', 'Cocorico'),
        'es': ('Pico de la Dualidad', 'Fuente Zora', 'Coloso del desierto', 'Montaña de la Muerte', 'Kakariko'),
        'it': ('Picco della Dualità', 'sorgente Zora', 'colosso del deserto', 'Monte Morte', 'Calbarico'),
    }
    island, cipher = dusk.words(lang)[:2]
    items = (cipher, mountain_book.TEXT[lang][0], 'Vergessene Kodex', 'Vergessenen Kodex')
    code = {'en':'ancient code', 'de':'uralten Code', 'fr':'code ancien',
            'it':'codice antico', 'es':'código antiguo'}
    names = (*items, island, code[lang], *places[lang])
    pattern = re.compile('|'.join(r'\s+'.join(map(re.escape, name.split())) for name in names))
    for label, line in cards.items():
        matches = list(pattern.finditer(line))
        if not matches:
            continue
        data = bytearray()
        start = 0
        for match in matches:
            data.extend(line[start:match.start()].encode())
            data.extend(colored_text(match[0], 0))
            start = match.end()
        cards[label] = bytes(data) + line[start:].encode()


def expressions():
    from kings_second_helping import DONE, STARTED

    def read(key):
        return (0, flags.name_hash(key))

    hero = read(outfit.ACTIVE)  # Sheik and her younger self share the outfit state.
    return {
        AT_HOME: [read(SENT), read(LESSON), (4,), read(READY), (4,), read(STARTED), (4,), read(DONE), (4,),
                  read(BEGUN), read(dusk.CARRIED), (3,), read(mountain_book.CARRIED), (3,), (4,)],
        LINK_PAD: [hero, (5,), read(STOCK_SONG_DISABLED), (5,), (3,)],
        **{trial.available: [hero, read(LESSON), (3,), read(trial.clear), (5,), (3,)]
           for trial in TRIALS},
    }


def event_donors():
    from castle_bedroom import SONG_EVENT

    return {talk.event_name(flow): 'FaroreWindArrive' for flow in FLOWS} | {
        talk.event_name(WALLMASTER_RETURN): 'Enemy_Wallmaster_ReturnToEntrance'} | {
        talk.event_name(trial.song): SONG_EVENT for trial in TRIALS}


def log(event, step, following=None, *, marker=''):
    from carpenter_mission import progress_params
    from kings_second_helping import JOURNAL

    return event.action('Log' + step + marker, 'ChallengeSystemActor', 'EventTriggerProgressChallengeStep',
                        progress_params(JOURNAL, step), following)


def at_objective(event, name, steps, yes, no):
    from kings_second_helping import JOURNAL

    for step in reversed(steps):
        no = event.switch(name + step, 'GameDataActor', 'EventQueryIsGameDataEnum', {0: yes, 1: no},
                          {'GameDataName': JOURNAL.step_flag, 'Value': step, 'Index': -1})
    return no


def restore_lesson(event, following):
    # The original quest could reach the bed before the shelter and its
    # flags existed. Never infer a completed trial from the earlier steps.
    repair = shelter_replay.ensure_flags(event, 'RestoreImpasLesson',
                                         {BEGUN: True, LESSON: True, READY: True}, following)
    begun = shelter_replay.ensure_flags(event, 'RestorePlan', {BEGUN: True}, following)
    asked = shelter_replay.ensure_flags(event, 'RestoreChronicles', {BEGUN: True, SENT: True}, following)
    earlier = at_objective(event, 'Restore', (SEARCH, DECODE), asked, following)
    earlier = at_objective(event, 'Restore', (MEET, HUNT, REPORT, *SCORE), begun, earlier)
    return at_objective(event, 'Restore', (TRAVEL,), repair, earlier)


def begin(event, following, *, prefix=''):
    from kings_second_helping import DONE, STARTED, JOURNAL, flag

    objective = checked_step(event, prefix + 'MeetImpa', JOURNAL, MEET, following, notify=True)
    entry = shelter_replay.ensure_flags(event, prefix + 'StartPrincessPlan', {BEGUN: True}, objective)
    entry = flag(event, prefix + 'HasPrincessPlan', BEGUN, following, entry)
    entry = flag(event, prefix + 'CastleVisitAlreadyStarted', STARTED, following, entry)
    return flag(event, prefix + 'FeastAlreadyFinished', DONE, following, entry)


def adult_sheik(event, name, yes, no=None):
    from kings_second_helping import flag

    active = flag(event, name + 'Outfit', outfit.ACTIVE, yes, no)
    cases = {i: target for i, target in enumerate((no, active)) if target is not None}
    return event.switch(name + 'Era', 'Player_Event', 'EventQueryPlayerIsChild', cases)


def require_clears(event, name, yes, no):
    from kings_second_helping import flag

    for trial in reversed(TRIALS):
        yes = flag(event, name + trial.label, trial.clear, yes, no)
    return yes


def verify_step(event, name, journal, step, following):
    from light_temple import wait

    # Read the saved step after the challenge system has had a chance to
    # commit. Bound the fallback so a failed update cannot strand a fade.
    params = {'GameDataName': journal.step_flag, 'Index': -1, 'Value': step}
    repair = event.action(name + 'Repair', 'GameDataActor', 'EventTriggerSetGameDataEnum',
                          params, wait(event, name + 'CommitRepair', 2, following))
    check = event.switch(name + 'Committed', 'GameDataActor', 'EventQueryIsGameDataEnum',
                         {0: following, 1: repair}, params)
    return wait(event, name + 'Settle', 2, check)


def checked_step(event, name, journal, step, following, *, notify=False):
    from carpenter_mission import progress_params

    params = progress_params(journal, step) | {'IsWaitEnd': True, 'IsIgnoreCompletedChallenge': True,
                                               'IsIgnoreChallengeProgressUI': not notify}
    return event.action(name + 'Progress', 'ChallengeSystemActor', 'EventExecuteProgressChallengeStep',
                        params, verify_step(event, name, journal, step, following))


def rewind_journal(event, journal, target, prefix=''):
    import carpenter_mission as mission

    # Roll back through the native system, then hide the journal until
    # the checkpoint or a fresh handoff gives it a new objective.
    clear = verify_step(event, prefix + 'Rewind', journal, mission.NOT_STARTED, target)
    rollback = event.action(prefix + 'ReopenJournal', 'ChallengeSystemActor', 'EventExecuteRollbackChallengeStep',
                            {'ChallengeName': journal.name, 'ChallengeStep': mission.READY,
                             'IsIgnoreChallengeProgressUI': True, 'IsIgnoreCompletedChallenge': True,
                             'IsWaitEnd': True}, clear)
    return event.switch(prefix + 'HasNoPreviousStep', 'GameDataActor', 'EventQueryIsGameDataEnum',
                        {0: target, 1: rollback},
                        {'GameDataName': journal.step_flag, 'Index': -1, 'Value': mission.NOT_STARTED})


def reset_story(event, quest):
    """Clear the story and its journal before applying checkpoint progress."""
    import kings_second_helping as q
    import navi_balloon as navi

    # Clear the old Iron Knuckles too. Their counters still count as wins
    # for migrated saves and would immediately credit a replayed fountain.
    for i, actor in enumerate(DEFEAT_ACTORS):
        quest = event.action(f'ResetGuardian{i}', 'GameDataActor', 'EventTriggerSetGameDataInt',
                             {'GameDataName': pond_round.defeat_flag(actor), 'Index': -1, 'Value': 0}, quest)
    for i, key in enumerate((q.bedroom.UNLOCKED, LESSON, READY, *(trial.clear for trial in TRIALS), SENT)):
        quest = q.set_flag(event, f'ReplayFountains{i}', key, quest, value=False)

    # Only the Day 2 restart credits the prologue after both journals rewind.
    target = q.set_flag(event, 'ClearPrincessPlan', BEGUN, quest, value=False)
    target = rewind_journal(event, q.JOURNAL, target)
    # Only this story owns these flags. Never reset shared enemy totals,
    # garden completion, the current village variant, or unrelated hints.
    keep = {q.STARTED, SHORTCUT, q.bedroom.UNLOCKED, *SAVED, q.dreams.COMBAT_ACTIVE}
    flags = [key for key in q.SAVED_FLAGS if key not in keep]
    flags.extend((*TRANSIENT, q.bed_glow.PRESENTING, q.dreams.COMBAT_REVEAL, q.bedroom.READY))
    # A previous run may have missed the hint. Suppress stale requests
    # until the next homecoming has finished and clears the read bit.
    target = q.set_flag(event, 'DeferFutureHint', navi.read_flag(navi.FUTURE), target)
    flags.extend(navi.read_flag(key) for key in navi.CASTLE_HINTS)
    for i, key in enumerate(flags):
        target = q.set_flag(event, f'ClearCastle{i}', key, target, value=False)
    for i, binding in enumerate(q.dreams.SKELETON_ACTORS):
        target = event.action(f'ResetSkeleton{i}', 'GameDataActor', 'EventTriggerSetGameDataInt',
                              {'GameDataName': q.dreams.counter(binding), 'Index': -1, 'Value': 0}, target)
    target = q.set_flag(event, 'DisarmNight', q.dreams.COMBAT_ACTIVE, target, value=False)
    return q.time_transition(event, 'Restart', target)


# Keep both legacy arrival events for saves that already reserved one.
def restore_objective(event, step, following):
    """Reopen Threads of Time after the scene loads and verify the new step."""
    from kings_second_helping import JOURNAL

    return checked_step(event, 'RestartQuest', JOURNAL, step, following)


def restart_castle_journal(event, reveal):
    import kings_second_helping as q

    return q.start_morning(event, restore_objective(event, q.step_name('A', 0), reveal))


def restart_journal(event, reveal):
    # A new rescue puts Impa at the shelter before the invitation, so
    # binding a village actor here would stall the journal restart.
    save = event.action('SaveAtImpasBed', 'GameSystemActor', 'EventTriggerRequestAutoSave', {}, reveal)
    return restore_objective(event, MEET, save)


def configure_impa(chart):
    from evfl.util import make_index
    from kings_second_helping import DONE, JOURNAL, flag, link, save, set_flag
    from castle_bedroom import solution_jingle

    event = travel.EventGraph(chart)
    from pond_round import choice
    cards = dict(zip(SPOKEN, chart.events, strict=True))
    talk.name_dialogue(chart, 'Npc_Hylia_Impa_Child')

    def reply(prompt, answer, label, following):
        card = cards[prompt]
        close = event.action('CloseReply'+answer, 'GameSystemActor', 'EventCloseMessageDialog',
                             {'IsWaitEnd': True}, following)
        choice(card, event, {0: close}, labels=(label,), name='ChooseReply'+answer)
        return card

    for label in ('Link', 'Waiting', 'Ready', 'Returned', 'RematchLink', 'RematchSheik',
                  *(f'Missing{i}' for i in range(1, 7))):
        link(cards[label])
    lesson = set_flag(event, 'StartTheFountainTrials', LESSON, log(event, SCORE[0], save(event, 'SaveImpasLesson')))
    grant = set_flag(event, 'LearnToTravelThroughTime', READY,
                     log(event, TRAVEL, solution_jingle(event, 'PowerOfTheFountains', save(event, 'SaveTimeTravel'))))
    for prefix, total, ending in (('First', 5, lesson), ('Learn', 3, grant)):
        for i in reversed(range(1, total + 1)):
            ending = link(cards[f'{prefix}{i}'], ending)
    # Keep the memories together, so even a single visit after all three
    # trials gets the whole conversation. Earlier visits give directions.
    memories = link(cards['River'], link(cards['Desert'], link(cards['Ruins'], cards['Learn1'])))

    def report(i, mask):
        if i < len(TRIALS):
            trial = TRIALS[i]
            return flag(event, f'Report{trial.label}{mask}', trial.clear,
                        report(i + 1, mask | (1 << i)), report(i + 1, mask))
        if not mask:
            return cards['Waiting']
        if mask == 7:
            return learned
        return cards[f'Missing{mask}']

    learned = flag(event, 'AlreadyLearnedTimeTravel', READY, cards['Ready'], memories)
    work = report(0, 0)
    # Impa leaves the shelter after the invitation. The book can already
    # be in the player's possession, including at the start of a replay.
    hand_in = flag(event, 'BroughtChronicles', mountain_book.CARRIED,
                   reply('Decode', 'Springs', 3, cards['First1']), reply('FindBook', 'Reminder', 5, None))
    saved = save(event, 'SaveInvitation')
    next_step = flag(event, 'HasBookAtSea', mountain_book.CARRIED,
                     log(event, DECODE, saved), log(event, SEARCH, saved))
    invited = set_flag(event, 'MeetInKakariko', SENT, next_step)
    depart = reply('Depart', 'Journey', 4, invited)
    offer = flag(event, 'FoundBookEarly', mountain_book.CARRIED, link(cards['Found'], link(cards['Meet'], invited)),
                 link(cards['Peak'], reply('Climb', 'Mountain', 5, depart)))
    # Link may take and complete the island errand. Only Sheik hears
    # what the plate is for and receives the invitation to Kakariko.
    asked = log(event, HUNT, save(event, 'SaveIslandErrand'))
    finish = at_objective(event, 'AlreadySearching', (HUNT,), save(event, 'KeepIslandErrand'), asked)
    lighthouse = reply('Guards', 'Cipher', 5, finish)
    hint = link(cards['Boat'], reply('Course', 'Sail', 4, lighthouse))
    # Both introductions establish the lighthouse before Impa connects it
    # to an early book. A repeat visit can go straight to that connection.
    hint = flag(event, 'RecogniseSeal', mountain_book.CARRIED, link(cards['BookOnly'], hint), hint)
    watch = reply('Watch', 'Answer', 1, link(cards['Vow'], link(cards['Plate'], hint)))
    route = flag(event, 'WhoNeedsTheCipher', outfit.ACTIVE, watch, link(cards['Beacon'], hint))
    ask = at_objective(event, 'KnowsTheRoute', (HUNT,), hint, route)
    reported = at_objective(event, 'AlreadyReported', (REPORT,), save(event, 'KeepCipherReport'),
                            log(event, REPORT, save(event, 'SaveCipherReport')))
    private = link(cards['Private'], reported)
    thanks = flag(event, 'LinkHasBoth', mountain_book.CARRIED,
                  link(cards['Both'], private), link(cards['Thanks'], private))
    read = reply('Read', 'Stars', 2, link(cards['Lampshade'], link(cards['Disc'], offer)))
    report = flag(event, 'ShowsCipherAsSheik', outfit.ACTIVE, read, thanks)
    errand = flag(event, 'FoundDuskCipher', dusk.CARRIED, report, ask)
    adult = flag(event, 'WearingRoyalDress', outfit.PLAY_ZELDA, cards['Link'], errand)
    island = event.switch('IslandEra', 'Player_Event', 'EventQueryPlayerIsChild', {0: cards['Link'], 1: adult})
    # Grandfather the invitation on older saves even without an island visit.
    lesson_path = adult_sheik(event, 'WhoIsAtImpasHouse', work, cards['Link'])
    invited = adult_sheik(event, 'BringTheBook', hand_in, cards['Link'])
    entry = flag(event, 'HeardTheLesson', LESSON, lesson_path, flag(event, 'WasInvited', SENT, invited, island))
    entry = flag(event, 'AlreadyReturnedFromTheFeast', DONE, cards['Returned'], entry)
    import heroes_call
    reunion = flag(event, 'ImpasAdvice', outfit.ACTIVE, cards['RematchSheik'], cards['RematchLink'])
    entry = heroes_call.at_reunion(event, reunion, begin(event, entry))
    # During a replay the old feast verdict can still be set. Prioritize a
    # live handoff over tea without reopening an actually completed plan.
    # This also handles collecting both items without a save/reload.
    home = shelter_replay.ensure_flags(event, 'AcceptRelics', {BEGUN: True, SENT: True, DONE: False}, invited)
    home = at_objective(event, 'AlreadyAtHome', (DECODE,), home, checked_step(
        event, 'BringBothHome', JOURNAL, DECODE, home))
    for key in RELICS:
        home = flag(event, 'Brought' + key, key, home, entry)
    chart.entry_points[0].main_event = make_index(at_objective(event, 'ActiveHandoff', HANDOFF_STEPS, home, entry))


def after_guardians(event, trial, cleared):
    # EventQueryIsGameDataInt returns 0/1/2 for less/equal/greater.
    # Match the map's A_Bigger comparison, including for migrated kills.
    check = cleared
    for guardian in reversed(trial.field):
        check = pond_prize.compared(event, 'BeforeCredit' + guardian.actor, guardian.counter, 0, {2: check})
    if trial.legacy_counter:
        check = pond_prize.compared(event, 'BeforeCreditPreviousBuild', trial.legacy_counter, 0,
                                    {0: check, 1: check, 2: cleared})
    return check


def configure_song(chart, trial):
    from evfl.util import make_index
    from kings_second_helping import flag, set_flag
    import navi_balloon as navi

    event = travel.EventGraph(chart)
    # Open the instrument immediately. Check eligibility after the song.
    arm = set_flag(event, 'CallTheFountainGuardian', trial.armed)
    if trial.reveal:
        arm = set_flag(event, 'QueueTheTurn', REVEAL_DUE, arm)
    if trial.label == 'Desert':
        arm = set_flag(event, 'OncePerDesertFight', navi.read_flag(navi.DESERT_GUARDIAN), arm, value=False)
    # The song point stays usable until victory. A second correct song must
    # reach the map even if the autosave restored an already armed fight.
    retry = flag(event, 'LastSummon', RESUMMON,
                 set_flag(event, 'RecallEven', RESUMMON, value=False),
                 set_flag(event, 'RecallOdd', RESUMMON))
    arm = flag(event, 'AlreadyPlayingTheTrial', trial.armed, retry, arm)
    arm = flag(event, 'AlreadyClearedTheFountain', trial.clear, None, arm)
    arm = flag(event, 'LearnedImpasLesson', LESSON, arm)
    arm = flag(event, 'AtTheFountain', outfit.ACTIVE, arm)
    melody = event.switch('WasZeldasLullaby', 'GameSystemActor', 'EventQueryMelodyTypeForNormal', {0: arm})
    valid = event.switch('PlayedTheRequestedTune', 'GameSystemActor', 'EventQueryIsRecommendedMelody', {0: melody})
    play = event.call('PlayAtTheTriforce', 'Dm_SY_Ocarina', 'PlayOcarinaSequence', {'MelodyType': 0}, valid)
    chart.entry_points[0].main_event = make_index(play)
    chart.actors.pop(0)


def fountain_frame(scene, trial):
    """Local positive Z leads from the seal toward the dry passage."""
    pad, = [a for a in scene['Actors'] if a['Hash'] == trial.pad_hash and a['Gyaml'] == trial.native_pad]
    hall, = [a for a in scene['Actors'] if a['Gyaml'] == 'Land_GreatFairyFountain_Base_A_05']
    at = pad['Translate']
    dx, dz = hall['Translate'][0] - at[0], hall['Translate'][2] - at[2]
    length = math.hypot(dx, dz)
    dx, dz = dx / length, dz / length

    def local(x, z, y):
        return [at[0] + dx * z - dz * x, at[1] + y, at[2] + dz * z + dx * x]

    return pad, local, math.degrees(math.atan2(-dx, -dz))


LIGHTS = {GLOW: ('FountainLight', 0., -.55), ABSORB: ('SheikLight', 1.8, -.15)}


def configure_reveal(chart, trial, frame):
    import light_temple_realm_story as cinema
    from kings_second_helping import flag, set_flag
    from light_temple import wait

    _, local, _ = frame
    event = travel.EventGraph(chart)
    # Keep the new heading when control returns, with the attackers in view.
    keep = event.action('FaceTheGuardians', 'EventCamera', 'EventTriggerSendKeepStateMessageToPlayerCamera',
                        {'ChangeToManualModeAfterEvent': True, 'IsKeepWithRelativePos': True,
                         'AfterKeepEndInterpolateCountScale': 1., 'KeepManualModeFrame': 30.})
    hold = wait(event, 'SeeTheGuardians', 36, keep)
    if trial.label == 'River':
        # A high, wide view from the pool includes the two ends of the arc.
        eye, focus, fovy = local(0., -5.35, 3.65), local(0., 2.45, .55), 65.
    else:
        knight, = trial.field
        eye = local(-1.35, -.15, 1.6)
        focus, fovy = local(0., knight.forward, knight.height + 1.55), 22.
    reveal = cinema.shot(event, 'RevealGuardians', eye, focus, 30, fovy, hold)
    # Orbit around the player instead of passing through her on a 180° cut.
    turn = cinema.shot(event, 'TurnFromSpring', local(-3.65, .25, 2.35), local(0., .9, 1.), 22, 57., reveal)
    start = set_flag(event, 'TurnOnce', REVEAL_DUE, turn, value=False)
    start = flag(event, 'AwaitingGuardians', REVEAL_DUE, start)
    start = flag(event, 'FightInProgress', trial.armed, start)
    cinema.finish(chart, flag(event, 'ShowGuardians', outfit.ACTIVE, start))


def announce_light(event, trial, cards, following):
    from kings_second_helping import flag, link

    # One count drives both the text box and the journal in every visit order.
    endings = {n: link(card, log(event, SCORE[n], following)) for n, card in enumerate(cards, 1)}
    a, b = [other for other in TRIALS if other != trial]
    one = flag(event, 'Count' + b.label + 'WithOne', b.clear, endings[3], endings[2])
    zero = flag(event, 'Count' + b.label + 'OnItsOwn', b.clear, endings[2], endings[1])
    return flag(event, 'Count' + a.label, a.clear, one, zero)


def receive_light(event, frame, trial, cards, following):
    import light_temple_realm_story as cinema
    from castle_bedroom import solution_jingle
    from kings_second_helping import set_flag
    from kings_second_helping_dreams import white_fade
    from light_temple import wait

    _, local, yaw = frame
    restore = cinema.return_to_player(event, following)
    rest = cinema.player_animation(event, 'LowerHands', 'EvtWait', wait(event, 'KeepTheLight', 45, restore))
    notice = announce_light(event, trial, cards, rest)
    clear = set_flag(event, 'LightWithin', ABSORB, white_fade(event, 'AfterTheFlash', 'In', notice), value=False)
    pulse = white_fade(event, 'LightFillsTheRoom', 'Out', clear)
    sound = solution_jingle(event, 'LetTheLightAnswer', wait(event, 'AbsorbTheLight', 56, pulse))
    draw = set_flag(event, 'DrawLightToSheik', ABSORB, set_flag(event, 'EmptySeal', GLOW, sound, value=False))
    reach = cinema.player_animation(event, 'ReachForLight', 'DemoGetLoop', wait(event, 'HandsUp', 40, draw), hold=True)
    push = cinema.shot(event, 'FollowTheLight', local(2.15, .55, 1.48), local(0., 1.65, 1.24),
                       84, 43., reach, wait_end=False)
    light = set_flag(event, 'TheSealAnswers', GLOW, wait(event, 'LetTheSealShine', 58, push))
    reveal = cinema.fade(event, 'ShowTheSeal', 'In', light)
    wide = cinema.shot(event, 'FaceTheSpring', local(3.2, .4, 1.67), local(0., .9, .92), 0, 51., reveal)
    mark = event.action('SheikAtTheSeal', 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                        {'Position': local(0., 1.8, .02), 'YAngle': yaw, 'EnableInAir': False,
                         'UseDemoWait': False, 'ASCommand': 'EvtWait', 'ClothWarpMode': 0, 'IsWaitEnd': True}, wide)
    return cinema.fade(event, 'EndTheTrial', 'Out', mark)


def configure_victory(chart, trial, frame):
    from evfl.util import make_index
    from kings_second_helping import flag, save, set_flag

    pond_round.system_speaker(chart)
    cards = tuple(chart.events)
    event = travel.EventGraph(chart)
    finish = save(event, 'SaveThisFountain')
    light = receive_light(event, frame, trial, cards, finish)
    # Credit first so neither the song point nor the retry can fire while
    # the fight is disarmed. Only the victory belongs to the save.
    disarm = set_flag(event, 'EndTheFountainFight', trial.armed, light, value=False)
    remember = set_flag(event, 'RememberThisGuardian', trial.clear, disarm)
    confirm = after_guardians(event, trial, remember)
    confirm = flag(event, 'AlreadyCreditedThisTrial', trial.clear, None, confirm)
    confirm = flag(event, 'ImpaAskedForTheseTrials', LESSON, confirm)
    chart.entry_points[0].main_event = make_index(flag(event, 'CreditTrial', outfit.ACTIVE, confirm))


def compile_trial(romfs, destination, trial):
    from ainb import AINB
    import light_temple_encounters as enemies
    import navi_balloon as navi
    from fortress_visit import bind_bool
    from kings_second_helping_dreams import map_logic, native_counter, threshold

    graph = map_logic(romfs, trial.logic, enemies.STALFOS_LOGIC)
    donor = AINB.from_binary((romfs / pond_round.INT_DONOR).read_bytes()).as_dict()['Nodes']
    graph.templates.update({node['Name']: node for node in (donor[7], donor[8])})
    credited = graph.flag(trial.clear)
    _, uncredited = graph.gate(credited, credited)
    sheik = graph.flag(outfit.ACTIVE)
    lesson = graph.flag(LESSON)
    active = graph.gate(sheik, lesson)[0]
    armed = graph.flag(trial.armed)
    pending = graph.gate(active, armed, uncredited)[0]
    legacy = native_counter(graph, trial.legacy_counter) if trial.legacy_counter else None
    if legacy is not None:
        pending = graph.gate(pending, graph.gate(legacy, legacy)[1])[0]
    if trial.label == 'Ruins':
        # A grab can return Sheik outside the chamber. Leave the way in open
        # until she crosses back onto the fountain side of the fence.
        chamber = threshold(graph, CHAMBER)
        landing = threshold(graph, DRY_FLOOR)
        closed = graph.gate(pending, landing)[0]
        opened = graph.gate(pending, chamber)[1]
        stock = AINB.from_binary((romfs / WALLMASTER_LOGIC).read_bytes()).as_dict()
        graph.templates['ActorLogicWallmaster'] = next(n for n in stock['Nodes'] if n['Name'] == 'ActorLogicWallmaster')
    else:
        closed, opened = graph.gate(pending, pending)
    for binding in FENCE_PARTS:
        graph.controller(binding, closed, opened, respawn=trial.label == 'Ruins')
    # A pulse for each change of the retry bit works even when the map
    # doesn't tick during the ocarina event. Keep one controller per actor.
    retry = graph.flag(RESUMMON)
    phases = graph.gate(retry, retry)
    kills = {g.actor: native_counter(graph, g.counter) for g in trial.field}
    if trial.label == 'Ruins':
        first_wave_dead = graph.gate(*(kills[g.actor] for g in WALLMASTER_WAVE))[0]
        second_wave = graph.gate(pending, first_wave_dead)[0]
    present = []
    for guardian in trial.field:
        killed = kills[guardian.actor]
        _, alive = graph.gate(killed, killed)
        wave = second_wave if guardian in WALLMASTER_REINFORCEMENTS else pending
        time = graph.delay(wave, guardian.delay) if guardian.delay else wave
        spawn = graph.gate(time, alive)[0]
        pulses = []
        for phase in phases:
            pulse = graph.node('OperateANDPulse')
            bind_bool(pulse, 'BoolMulti', graph.gate(spawn, phase)[0])
            pulses.append(graph.output(pulse, 'True'))
        if trial.label == 'Ruins':
            enemy = graph.node('ActorLogicWallmaster', guardian.actor)
            bind_bool(enemy, 'IsActive', graph.gate(spawn, landing)[0])
        else:
            enemy = graph.node('ActorLogicSimpleEnemy', guardian.actor)
            present.append(graph.output(enemy, 'Logic_Alive'))
        bind_bool(enemy, 'Logic_Create', spawn)
        bind_bool(enemy, 'RespawnTrigger', graph.gate(*pulses, either=True)[0])
    if trial.reveal:
        # Wait for the last actor to load, not a guessed song duration.
        if len(present) > 4:
            present = [graph.gate(*present[:4])[0], *present[4:]]
        live = graph.gate(pending, *present)[0]
        due = graph.flag(REVEAL_DUE)
        graph.request(trial.reveal, graph.delay(graph.gate(live, due)[0], 4.))
        if trial.label == 'Desert':
            seen = graph.flag(navi.read_flag(navi.DESERT_GUARDIAN))
            ready = graph.gate(live, graph.gate(seen, due, either=True)[1])[0]
            navi.logic_request(graph.graph, romfs, navi.DESERT_GUARDIAN, graph.delay(ready, 24.))
    defeated = list(kills.values())
    while len(defeated) > 4:
        defeated = [graph.gate(*defeated[i:i+4])[0] for i in range(0, len(defeated), 4)]
    cleaned = graph.gate(*defeated)[0] if len(defeated) > 1 else defeated[0]
    if legacy is not None:
        cleaned = graph.gate(cleaned, legacy, either=True)[0]
    ready = graph.gate(active, cleaned, uncredited)[0]
    graph.request(trial.result, graph.delay(ready, 20.))
    retry = graph.node('ActorLogicEventRequestActor', trial.result + 'Retry')
    bind_bool(retry, 'EventRequestTrigger', graph.gate(graph.delay(ready, 145.), uncredited)[0])
    for key, (binding, _, _) in LIGHTS.items():
        graph.controller(binding, *graph.gate(active, credited, graph.flag(key)))
    graph.write(destination / Path(trial.logic).name)


def configure_wallmaster_return(chart):
    from light_temple_realm_story import finish

    event = travel.EventGraph(chart)
    child, adult = (pond_round.change_scene(event, 'Return' + age, 'DeathMountainCrater_' + age, CRATER_START)
                    for age in ('Child', 'Adult'))
    finish(chart, travel.select_era(event, 'CraterEra', child, adult))


def compile_assets(romfs, destination):
    import build_row as api
    from adult_world import scene_path
    from mansion_garden_sages import spirit_graph
    from pond_playarea import compile_door

    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')

    def raw(path):
        return api.zsmod.unzs((romfs / path).read_bytes(), dictionaries)[0]

    talk.compile_assets(WALLMASTER_RETURN, destination, '', (), configure=configure_wallmaster_return)
    compile_door(KNIFE_CHECK, destination, shelter_replay.CARDS, shelter_replay.configure, check=True)
    (destination / Path(talk.flow_path(CASTLE_REPLAY)).name).write_bytes(
        outfit.arrival_flow(CASTLE_REPLAY, outfit.dress_child, before_reveal=restart_castle_journal))
    (destination / Path(talk.flow_path(KNIFE_ARRIVAL)).name).write_bytes(
        outfit.arrival_flow(KNIFE_ARRIVAL, outfit.dress_adult, before_reveal=restart_journal))
    spirit = spirit_graph(IMPA, IMPA_IDLE, opacity=OPACITY)
    talk.compile_assets(IMPA, destination, talk.message_file(IMPA), SPOKEN,
                        configure=configure_impa, interaction=spirit)
    for trial in TRIALS:
        scene = api.byml.loads(raw(scene_path(trial.area, 'Dynamic')))
        frame = fountain_frame(scene, trial)
        talk.compile_assets(trial.song, destination, talk.message_file(trial.song), (),
                            configure=partial(configure_song, trial=trial))
        if trial.reveal:
            talk.compile_assets(trial.reveal, destination, talk.message_file(trial.reveal), (),
                                configure=partial(configure_reveal, trial=trial, frame=frame))
        talk.compile_assets(trial.result, destination, talk.message_file(trial.result), tuple(CLEANSED),
                            configure=partial(configure_victory, trial=trial, frame=frame))
        compile_trial(romfs, destination, trial)


def prepare_enemy(trial, guardian, tables, resource, raw, api):
    from encounters import clone_pack

    def change(_, components, param, private):
        def change_table(table):
            local = table['Components']

            def counter(common):
                types = api.fmt
                common.update(DefeatedNumActorName=types.work(types.actor_path(guardian.actor)),
                              DefeatedNumGameDataName=('Work/GameData/Entity/DefeatedEnemyNum.gmdentity.json?'
                                                       + guardian.counter),
                              DefeatedNumGameDataHash=api.byml.U32(flags.name_hash(guardian.counter)),
                              IsIncrementDefeatedNumOnDeath=True)

            local['EnemyCommonParam'] = '?' + param(local['EnemyCommonParam'][1:], counter)

        components['GameParameterTableRef'] = '?' + param(components['GameParameterTableRef'][1:], change_table)

    packed = clone_pack(trial.source, resource, tables, raw, api, change, name=guardian.actor)
    for name in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO):
        row = tables[name][-1]
        if row.get('ActorName') == trial.source:
            row['ActorName'] = guardian.actor
    return packed


def exit_fence(scene, trial, local, yaw, rail_model, used, srts, api):
    from castle_floor import SUPPORT
    from community_hall import place_barrier
    from kings_second_helping_layout import rail_panels

    # Cross the full corridor collision mesh (X +/-4.504 m), including
    # both walls. The chamber is wider than the old gap between pillars.
    origin = local(0., FENCE_Z, FENCE_Y)
    frame = (origin, [0., math.radians(yaw), 0.])
    block = place_barrier(scene, SUPPORT, trial.prefix + '/ExitBlock',
                          ([-4.85, -.8, -.2], [4.85, 5.6, .2]), used, srts, api, frame=frame)
    scene['Actors'][-1]['Name'] = 'ExitBlock'
    rails = rail_panels(scene, 'Exit', origin[1], rail_model, used, srts, api,
                        ((-FENCE_HALF_WIDTH, 0.), (FENCE_HALF_WIDTH, 0.), FENCE_PANELS), frame=frame)
    return {'ExitBlock': block, **rails}


def add(village, lake, shared, resource, raw, scene_path, api):
    from castle_bedroom import SONG_DONOR, prepare_song
    from kings_second_helping_layout import RAIL_SOURCE
    import castle_bed_glow as light
    from farore_well import identity
    from lake_details import place
    from lake_talk import make_speaker
    from light_temple_realm_story import request_actor
    from light_temple_zelda import place_magic
    from pond_zora import add_presence
    from pond_playarea import door_pack
    from sheik_blade import DAGGER

    maps = lake['maps']
    tables = {path: api.byml.loads(shared[path]) for path in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO)}
    root, flow = f'AI/{IMPA}.root.ainb', talk.flow_path(IMPA)
    compiled = {p: (talk.ASSETS / Path(p).name).read_bytes() for p in (root, flow)}
    for path in (flow, *map(talk.flow_path, FLOWS)):
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)
    maps.update(make_speaker(IMPA, MODEL, None, IMPA_IDLE, compiled, tables, resource, raw, api,
                             close_talk=True, tight_talk=True, talk_radius_scale=.88))
    radii = {'calc': 40., 'display': 40., 'load': 60.}
    art, metadata = api.static_props.make(KNIFE, DAGGER, None, tables, resource, raw, api, radii=radii)
    maps.update(art)
    knife_model = tables[api.fmt.ACTORINFO][-1]
    maps.update(door_pack(KNIFE_CHECK, tables, resource, raw, api, radii, check=True, invisible=True,
                          check_distance=1.5))
    homes = {}
    for area in village['report']['kings_second_helping_bed']:
        path = scene_path(area, 'Static')
        old = village['maps'][path]
        scene = api.byml.loads(old)
        used, srts = identity((scene,))
        bed, = [a for a in scene['Actors'] if a['Gyaml'] == 'Obj_Common_Bed_A_01']
        model = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == bed['Gyaml'])
        bounds = api.market_groups.bounds(model, bed['Rotate'], bed.get('Scale', [1.] * 3), bed['Translate'], api)
        glow = light.place_glow(scene, bounds, used, srts, api)
        add_presence(scene, light.HOUSE_MODULE, [(light.BINDING, glow)], used, village['maps'], resource, api)
        village['report']['kings_second_helping_bed'][area]['glow'] = dict(glow, logic=light.HOUSE_MODULE)
        house, = [a for a in scene['Actors'] if a['Gyaml'] == 'Land_Kakariko_House_A_01']
        at = api.local_offset(house['Translate'], house['Rotate'], KAKARIKO_POSITION)
        door = api.local_offset(house['Translate'], house['Rotate'], [-2.5, .577, -4.0])
        # Compensate for the side-on idle seen from the front door.
        yaw = math.atan2(door[0] - at[0], door[2] - at[2]) + math.pi / 2
        entry = place(scene, IMPA, f'{area}/{IMPA}', at, [0., yaw, 0.], [1.] * 3, used, srts, api)
        scene['Actors'][-1]['Presence'] = quest.presence(AT_HOME)
        # The far short edge is at local Z 3.32. Keep the prop beyond the
        # tableware (ends at 2.754) and face Check out into the end aisle.
        props, = [a for a in scene['Actors'] if a['Gyaml'] == 'Land_Kakariko_ImpaProp_A_01']

        def local(x, y, z):
            return api.local_offset(props['Translate'], props['Rotate'], [x, y, z])

        center = local(.60, 1.45, 3.02)
        front = local(.60, 1.36, 3.39)
        heading = math.atan2(front[0] - center[0], front[2] - center[2])
        tilt = [0., heading + 2.45, 0.]
        point = api.static_props.fit(knife_model, center[::2], center[1], tilt, [1.] * 3, api)
        blade = place(scene, KNIFE, f'{area}/{KNIFE}', point, tilt, [1.] * 3, used, srts, api)
        check = place(scene, KNIFE_CHECK, f'{area}/{KNIFE_CHECK}', front, [0., heading, 0.], [1.] * 3, used, srts, api)
        village['maps'][path] = api.byml.dumps(scene)
        resource.need(path, resource.get(path) + max(0, len(village['maps'][path]) - len(old)) + 8192)
        homes[area] = dict(entry, actor=IMPA, donor=MODEL, opacity=OPACITY, homecoming_opacity=OPACITY,
                           knife=dict(blade, **metadata, table=props['Hash']), check=dict(check, actor=KNIFE_CHECK))
    village['report']['princess_plan_impa'] = homes

    reports = {}
    rail_model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == RAIL_SOURCE)
    for trial in TRIALS:
        # Keep the working castle ocarina point, independent of fairy summoning.
        key, pack = prepare_song(tables, resource, raw, api, actor=trial.song)
        maps[key] = pack
        donors = api.byml.loads(raw(trial.donor_scene))['Actors']
        if not any(a['Hash'] == trial.donor_hash and a['Gyaml'] == trial.source for a in donors):
            raise ValueError(f'The guardian reference changed at {trial.donor_scene}')
        for guardian in trial.field:
            key, pack = prepare_enemy(trial, guardian, tables, resource, raw, api)
            maps[key] = pack
    # Leave ordinary arrivals untouched. Walk three metres along the stock
    # entrance heading, then turn Sheik back toward the summit cave.
    for age in ('Child', 'Adult'):
        area = 'DeathMountainCrater_' + age
        path = scene_path(area, 'Dynamic')
        old = maps.get(path) or raw(path)
        scene = api.byml.loads(old)
        used, srts = identity((scene, api.byml.loads(raw(scene_path(area, 'Static')))))
        entry, = (a for a in scene['Actors'] if a.get('Name') == 'Crater_MountainTrailSide'
                  and a['Gyaml'] == 'StartPos')
        x, y, z = entry['Translate']
        # Stock rotation is (pi, angle, pi), equivalent to yaw pi - angle.
        yaw = -entry['Rotate'][1]
        position = [x - 3. * math.sin(yaw), y, z - 3. * math.cos(yaw)]
        place(scene, 'StartPos', CRATER_START, position, [0., yaw, 0.], [1.] * 3, used, srts, api)
        scene['Actors'][-1]['Name'] = CRATER_START
        maps[path] = api.byml.dumps(scene)
        resource.need(path, resource.get(path) + len(maps[path]) - len(old) + 8192)

    for trial in (*TRIALS, *CHILD_TRIALS):
        paths = {layer: scene_path(trial.area, layer) for layer in ('Static', 'Dynamic')}
        scenes = {layer: api.byml.loads(maps.get(path) or raw(path)) for layer, path in paths.items()}
        scene = scenes['Dynamic']
        used, srts = identity(scenes.values())
        pad, local, facing = fountain_frame(scene, trial)
        if pad.get('Presence') != quest.presence(STOCK_SONG_DISABLED, negated=True):
            raise ValueError(f'The retail fairy prompt condition changed at {trial.area}')
        pad['Presence'] = quest.presence(LINK_PAD)
        at = pad['Translate']
        song = place(scene, trial.song, trial.song, at, pad.get('Rotate', [0.] * 3),
                     pad.get('Scale', [1.] * 3), used, srts, api)
        scene['Actors'][-1]['Presence'] = quest.presence(trial.available)
        fighters = []
        for guardian in trial.field:
            x, z = guardian.lateral, guardian.forward
            enemy_at = local(x, z, guardian.height)
            yaw = math.atan2(at[0] - enemy_at[0], at[2] - enemy_at[2])
            fighter = place(scene, guardian.actor, guardian.actor, enemy_at, [0., yaw, 0.],
                            [1.] * 3, used, srts, api)
            native = scene['Actors'][-1]
            native['Name'] = guardian.actor
            native['Dynamic'] = {'Drop__DropTable': 'None'}
            if trial.label == 'Ruins':
                native['Dynamic']['Wallmaster_BootEventName'] = talk.event_name(WALLMASTER_RETURN)
            else:
                native['Dynamic'].update(IsStartForceBattle=True, BattlePresentation_OverriteBattlePresentation='EnemyCommon')
            fighters.append(dict(fighter, actor=guardian.actor, counter=guardian.counter,
                                 delay_frames=guardian.delay))
            if guardian in WALLMASTER_REINFORCEMENTS:
                fighters[-1]['after_defeats'] = [g.counter for g in WALLMASTER_WAVE]

        fence = exit_fence(scene, trial, local, facing, rail_model, used, srts, api)
        sensors = {}
        if trial.label == 'Ruins':
            # Cover the full chamber for the exit lock. Only the dry side
            # of the pool is a valid target for a descending hand.
            for name, (width, back, front) in RUINS_AREAS.items():
                sensors[name] = place(scene, 'Area', trial.prefix + '/' + name, local(0., (front + back) / 2, -2.),
                                      [0., math.radians(facing), 0.], [width, 8., front - back], used, srts, api)
                scene['Actors'][-1]['Name'] = name
        requests = {request_actor(trial.result): trial.result, trial.result + 'Retry': trial.result}
        if trial.reveal:
            requests[request_actor(trial.reveal)] = trial.reveal
        bindings = []
        for binding, event in requests.items():
            point = place(scene, 'EventRequestActor', binding, at, [0.] * 3, [1.] * 3, used, srts, api)
            scene['Actors'][-1]['Name'] = binding
            scene['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
            bindings.append((binding, point))
        lights = {}
        for binding, z, y in LIGHTS.values():
            lights[binding] = place_magic(scene, trial.area, binding, local(0., z, y), [0.] * 3, used, srts, api)
            scene['Actors'][-1]['Name'] = binding
        add_presence(scene, trial.logic, [*((p['actor'], p) for p in fighters), *bindings, *lights.items(),
                                         *fence.items(), *sensors.items()], used, maps, resource, api)
        path = paths['Dynamic']
        old = maps.get(path) or raw(path)
        maps[path] = api.byml.dumps(scene)
        resource.need(path, resource.get(path) + max(0, len(maps[path]) - len(old)) + 8192)
        reports[trial.area] = dict(retail_pad=trial.pad_hash, song=dict(song, actor=trial.song, donor=SONG_DONOR,
                                   event=talk.event_name(trial.song), collision_shape=None),
                                   guardians=fighters, lights=lights, exit_fence=fence, sensors=sensors,
                                   reveal=talk.event_name(trial.reveal) if trial.reveal else None,
                                   donor=trial.source, donor_scene=trial.donor_scene, donor_hash=trial.donor_hash,
                                   legacy_counter=trial.legacy_counter, flag=trial.clear, logic=trial.logic,
                                   victory=talk.event_name(trial.result))
    lake['report']['princess_plan_fountains'] = reports
    for path, rows in tables.items():
        old = shared[path]
        shared[path] = api.byml.dumps(sorted(rows, key=lambda row: row['__RowId']))
        resource.need(path, resource.get(path) + len(shared[path]) - len(old) + 8192)


if __name__ == '__main__':
    compile_assets(Path('lookup-src/romfs'), talk.ASSETS)
