"""Film the throne-room audience, then one unbroken dinner scene."""
from dataclasses import dataclass, replace
import math
import heroes_call
from textwrap import fill

import light_temple_realm_story as cinema
from light_temple import wait

FLOOR = 127.52830505371094
# X is the center of the clear courtyard window; Z bisects the two thrones.
THRONE_KING = (5.1126528168, FLOOR, -266.4574304199219)
THRONE_ZELDA = (4.17, FLOOR, -264.98)
# Opposite places on the two long sides, next to the empty head chair.
# The king faces the table with the approach from the aisle at his back.
KING = (41.36, FLOOR - .30, -270.83)
# The player's warp snaps to the seat support, not to the flagstones.
ZELDA = (41.28, FLOOR + .46, -274.37)
# The rolled pose runs from the boots toward -X. Keep the boots
# alongside Zelda and frame the spell over the near edge of his chest.
BOOTS = (41.08, FLOOR + .48, -268.35)
HEART = [BOOTS[0] - 1.25, FLOOR + .91, BOOTS[2]]
SPELL_ZELDA = (41.05, FLOOR + .05, -267.11)
SPELL_SOUND = cinema.MAGIC_SOUND_ACTOR
IMPA = (25.28, FLOOR, -255.08)
SPELL_IMPA = (40.93, FLOOR, -269.28)
ASIDE_ZELDA = (24.45, FLOOR, -256.33)


def facing(a, b):
    return math.atan2(b[0] - a[0], b[2] - a[2])


ZELDA_YAW = math.degrees(facing(ZELDA, KING))
# C10_00 frame zero, Root + Skl_Root in model space. The head sits
# above this mark. Only counter the horizontal part of the hip translation.
STANDING_ROOT = (3.2024, 0., -.9274)
# The folded-arm pose looks toward the head chair. Turn the pose toward
# Zelda and let the layout recompute the pivot around the fixed hip mark.
KING_PIVOT_YAW = math.remainder(facing(KING, ZELDA) - math.pi / 2 + math.radians(15), math.tau)


@dataclass(frozen=True)
class Shot:
    name: str
    xz: tuple[float, float]
    eye_height: float
    target: tuple[float, float, float]
    fovy: float
    frames: int = 0


def above(mark, height):
    return (mark[0], mark[1] + height, mark[2])


# A short answer belongs to the preceding speaker's card, so the shot
# stays up until the player chooses it. Only spoken cards have a camera.
# Look into the gallery from the clear space between its two posts.
# Leave the lower third clear for the dialogue box, especially on Zelda.
ASIDE_PAIR = (24.865, FLOOR + 1.08, -255.705)
ASIDE_SHOTS = {
    1: Shot('BackFromTheRiver', (27.40, -257.25), 1.60, ASIDE_PAIR, 44.),
    4: Shot('WaitingOnTheBank', (26.55, -256.33), 1.45, above(ASIDE_ZELDA, .82), 37.),
    5: Shot('IWasAlone', (25.27, -257.34), 1.38, above(IMPA, 1.54), 39.),
    6: Shot('TheThirdTime', (26.31, -256.27), 1.35, above(ASIDE_ZELDA, .82), 38.),
    7: Shot('SevenYearsApart', (25.40, -257.38), 1.36, above(IMPA, 1.54), 40.),
    11: Shot('AWellTaughtLie', (26.32, -256.26), 1.37, above(ASIDE_ZELDA, .82), 36.),
    12: Shot('LookAtMe', (25.32, -257.23), 1.46, above(IMPA, 1.54), 36.),
    13: Shot('TheChildren', (26.25, -256.22), 1.27, above(ASIDE_ZELDA, .82), 36.),
    14: Shot('WhoseChild', (25.27, -257.16), 1.51, above(IMPA, 1.54), 36.),
    15: Shot('TellMe', (26.22, -256.22), 1.23, above(ASIDE_ZELDA, .82), 35.),
    16: Shot('StillMyZelda', (25.27, -257.16), 1.51, above(IMPA, 1.54), 36.),
    17: Shot('OurOwnHistory', (27.23, -257.14), 1.44, ASIDE_PAIR, 45.),
}


AUDIENCE_SHOTS = {
    1: Shot('EmptyThroneAndAudience', (1.64, -263.72), 2.85, (10.20, FLOOR + 1.12, -266.35), 67.),
    2: Shot('TermsOfTheOath', (3.27, -265.47), 1.46, above(THRONE_KING, 1.17), 46.),
    4: Shot('SoItIs', (3.48, -265.78), 1.40, above(THRONE_KING, 1.20), 41.),
    5: Shot('WhoToldHim', (5.49, -265.04), 1.46, above(THRONE_ZELDA, .86), 52.),
    # Sightline through the narrow center opening. Both courtyard children
    # are still present until the audience is credited at the very end.
    6: Shot('BothSidesOfTheWindow', (5.38, -260.95), 1.77, (5.16, FLOOR + 1.59, -257.27), 32.),
    8: Shot('TheBoyInGreen', (3.27, -265.47), 1.46, above(THRONE_KING, 1.17), 46.),
    10: Shot('HeFindsHerFear', (5.65, -264.92), 1.42, above(THRONE_ZELDA, .86), 46.),
    11: Shot('SheLetsHimRise', (2.35, -263.97), 2.16, (5.27, FLOOR + 1.30, -265.93), 57., 26),
}
# Look past Zelda's shoulder. The table masks the far chair and the
# foreground crop keeps her feet out of the three choice shots.
MID = (41.32, FLOOR + 1.45, -273.55)
DANCE = (35.78, FLOOR, -264.65)
DISMISSAL = 39
BITE = 40
VERDICT = 47
LAST_WORDS = 48


def dinner_shot(name, eye, height, target, lens, frames=0):
    # Dolly in on the floor plane so the lift is independent of shot pitch.
    dx, dz = target[0] - eye[0], target[2] - eye[1]
    step = .05 / math.hypot(dx, dz)
    closer = (eye[0] + dx * step, eye[1] + dz * step)
    return Shot(name, closer, height + .20, target, lens, frames)


def portrait(name, eye, height, mark, waist, top, frames):
    # Set the two vertical frame edges in world space. A fixed pitch or
    # lens would reveal the chairs again as the speaking distance changes.
    shot = dinner_shot(name, eye, height, mark, 0., frames)
    distance = math.dist(shot.xz, mark[::2])
    low, high = (math.atan2(y - shot.eye_height, distance) for y in (waist, top))
    aim = shot.eye_height + distance * math.tan((low + high) / 2)
    return replace(shot, target=(mark[0], FLOOR + aim, mark[2]), fovy=math.degrees(high - low))


def king(name, eye, height, frames=0):
    return portrait(name, eye, height, KING, 1.08, 2.70, frames)


def princess(name, eye, height, frames=0):
    return portrait(name, eye, height, ZELDA, 1.04, 1.81, frames)


def pair(name):
    return Shot(name, (42.32, -275.38), 1.43, MID, 31.5)


CREST = dinner_shot('TheRoyalCrest', (37.72, -262.92), 3.32, (38.59, FLOOR + 3.90, -265.83), 47.)
KING_BOWL = dinner_shot('HisServing', (42.10, -271.80), 2.21, (KING[0], FLOOR + 1.135, -271.80), 36., 120)


# Short answers share a shot with the preceding line. The banner holds
# through Zelda's judgment of her father and the stew pan carries the praise.
DINNER_SHOTS = {
    1: pair('HisEmptyPlace'),
    3: king('HisOffer', (43.05, -273.82), 1.61),
    4: princess('WhereToSendMine', (42.08, -272.73), 1.51),
    5: king('TheWalkForWater', (43.05, -273.73), 1.68),
    6: king('TwoDays', (43.05, -273.67), 1.71, 65),
    7: king('TheFountain', (42.79, -273.88), 1.64),
    8: princess('WalnutBoats', (42.19, -272.87), 1.44),
    9: king('TheWell', (42.88, -273.83), 1.73),
    10: king('TheToast', (42.79, -273.75), 1.72, 76),
    11: CREST,
    12: king('LittleQueen', (43.05, -273.59), 1.56),
    13: princess('SafePassage', (41.98, -272.76), 1.39),
    14: king('IWantTheRiver', (42.67, -273.72), 1.63),
    15: king('TheChildrenOfHyrule', (42.62, -273.67), 1.66, 82),
    16: princess('WhatWouldHeGiveThem', (42.21, -272.95), 1.50),
    17: king('HeKeptTheCup', (42.73, -273.59), 1.72),
    18: king('TheMusicCarries', (43.05, -273.71), 1.59),
    19: king('AcrossThePass', (43.05, -273.67), 1.62, 68),
    20: princess('SeeThemDance', (42.20, -272.78), 1.48),
    21: princess('TheRider', (42.23, -272.89), 1.45),
    22: princess('SheThrewTheRope', (42.14, -272.87), 1.45, 72),
    23: princess('TheOtherEnd', (41.91, -272.74), 1.45),
    24: princess('WhatPeaceGaveThem', (41.87, -272.81), 1.41, 66),
    25: king('ThePriceOfKindness', (43.02, -273.83), 1.68),
    26: princess('SheKnowsTheCost', (41.97, -272.76), 1.43),
    27: king('HeAsksHerPrice', (42.79, -273.75), 1.63),
    28: princess('TheWindowAgain', (42.30, -272.86), 1.46),
    29: king('WhatOfHim', (43.05, -273.61), 1.69),
    30: princess('HisNameIsLink', (42.12, -272.80), 1.46),
    31: princess('SevenYears', (42.02, -272.83), 1.42, 90),
    32: princess('HisHands', (41.93, -272.87), 1.38, 76),
    33: pair('TheyBothSawHim'),
    35: princess('OneDayAtATime', (41.88, -272.73), 1.39),
    36: king('LikeYourFather', (42.78, -273.71), 1.71),
    37: princess('SheAskedHim', (42.14, -272.88), 1.45),
    38: princess('NeverAgain', (42.05, -272.88), 1.42, 68),
    DISMISSAL: king('HeShrugsItOff', (42.79, -273.75), 1.63),
    BITE: KING_BOWL,
    41: princess('HerOwnRecipe', (42.09, -272.81), 1.51),
    42: pair('HeCallsHerAChild'),
    44: king('IsThatSo', (42.78, -273.65), 1.66),
    45: princess('SheNamesHim', (41.96, -272.75), 1.43),
    46: king('TheMaskSlips', (42.67, -273.63), 1.64),
    VERDICT: princess('TheReignEnds', (41.87, -272.81), 1.40),
    LAST_WORDS: princess('BeforeItBegan', (41.80, -272.86), 1.36, 76),
}
DANCERS = dinner_shot('TheTwoDancers', (36.62, -268.84), 1.65, above(DANCE, 1.04), 39.)
PLATES = dinner_shot('TwoServings', (42.54, -272.72), 2.54, (MID[0], FLOOR + 1., -272.73), 36.)
REACTION = princess('SheWatchesHimEat', (41.99, -272.72), 1.43)
LAST_WIDE = pair('LeaveThemAtTheTable')


# Silence after cutting to a face, before that character speaks.
PAUSES = {
    3: ('HeStudiesHer', 35), 5: ('HeChangesTheSubject', 64), 8: ('SheRemembers', 35),
    11: ('NoDefenceForHerFather', 44), 14: ('HeTurnsDownTheWell', 48),
    17: ('TheAnswer', 72), 18: ('LetTheCupSinkIn', 60), 20: ('SheSeesTheCouple', 43),
    24: ('OnTheBank', 54), 26: ('ThisIsPersonal', 48), 28: ('SheDecidesToTellHim', 92),
    30: ('SheNamesLink', 60), 32: ('TheMemoryReturns', 72), 33: ('HeDoesTheReckoning', 59),
    35: ('SheFindsTheWords', 68), 36: ('HeTurnsItOnHer', 54), 37: ('SheTakesTheBlame', 96),
    38: ('ThePromise', 80), 44: ('HeIsAmused', 38), 45: ('SheHoldsHisGaze', 62),
}


def cast_spell(event, cards, following):
    import kings_second_helping as q
    import light_temple_finale as battle
    promise = wait(event, 'ZeldaConsidersTheFuture', 45, q.link(cards['Spell3'], following))
    reply = wait(event, 'ZeldaConsidersHerAnswer', 84, q.link(cards['Spell2'], promise))
    zelda_shot = cinema.shot(event, 'ZeldaAnswersImpa', [40.05, FLOOR + 1.22, -268.97],
                             list(above(SPELL_ZELDA, .88)), 0, 34., reply)
    question = wait(event, 'ImpaLooksForAChange', 48, q.link(cards['Spell1'], zelda_shot))
    words = cinema.shot(event, 'ImpaStudiesHim', [40.44, FLOOR + 1.40, -267.34],
                        list(above(SPELL_IMPA, 1.43)), 0, 32., question)
    listen = cinema.player_animation(event, 'LowerHerHands', 'Wait', words)
    fade = heroes_call.light(event, wait(event, 'WatchForAResponse', 114, listen), expand=False)
    magic = cinema.magic_sound(event, 'PlantLight', fade)
    cast = cinema.player_animation(event, 'RaiseHerHands', 'DemoGetLoop', magic, hold=True)
    reveal = cinema.fade(event, 'InTheAisle', 'In', wait(event, 'SeeHimStill', 120, cast))
    frame = cinema.shot(event, 'LightOverHisHeart', [38.96, FLOOR + 1.89, -269.39],
                        [41.23, FLOOR + .97, -268.05], 0, 50., reveal)
    # Binding a distant Impa here can spawn her on the dinner Talk
    # target as soon as the event opens. SPELL switches the aisle cast.
    zelda = battle.warp_player(event, 'ZeldaInTheAisle', list(SPELL_ZELDA),
                               math.degrees(facing(SPELL_ZELDA, HEART)), frame)
    fall = q.set_flag(event, 'TakenIll', heroes_call.SPELL, wait(event, 'ExchangePoses', 12, zelda))
    # The seated actor is still present until the blackout swaps him for the floor pose.
    cinema.bind_nearest(event, q.layout.DINNER_POSE)
    black = cinema.fade(event, 'TheSpoonFalls', 'Out', fall)
    cry = battle.cast(event, 'GanondorfCriesAtDinner', q.layout.DINNER_POSE, '', cinema.LIGHT_CRY,
                      wait(event, 'BeforeTheSpoonFalls', 30, black))
    return wait(event, 'BothAtTheTable', 60, cry)


def configure(chart, role, *, passage=False):
    from evfl.util import make_index
    import kings_second_helping as q

    episodes = q.EPISODES[role]
    replies = q.reply_slots(episodes)
    if passage:
        episodes = {'Aside': episodes['Aside']}
    event, cards, _ = q.chart_scenes(chart, episodes)
    scene, shots = ('Welcome', AUDIENCE_SHOTS) if role == 'Audience' else ('Dinner', DINNER_SHOTS)
    spoken = [i for i in range(1, len(episodes.get(scene, ())) + 1) if f'{scene}{i}' not in replies]
    if not passage and set(spoken) != shots.keys():
        raise ValueError(f'Check {scene} camera cues against the current spoken lines')

    def camera(spec, after, *, finish_move=False):
        return cinema.shot(event, spec.name, [spec.xz[0], FLOOR + spec.eye_height, spec.xz[1]],
                           list(spec.target), spec.frames, spec.fovy, after, wait_end=finish_move or not spec.frames)

    def praise_during_pan(card, following):
        from evfl.event import ForkEvent, JoinEvent
        from evfl.util import make_rindex

        # A quick button press cannot cut the movement short, and the
        # camera stays on the bowl until the player finishes reading.
        pan = camera(KING_BOWL, wait(event, 'HoldHisServing', 60, None), finish_move=True)
        join = JoinEvent()
        join.nxt = make_index(following)
        fork = ForkEvent()
        fork.forks = [make_rindex(pan), make_rindex(q.link(card))]
        fork.join = make_rindex(event.append('PraiseFinished', join))
        return event.append('PraiseDuringPan', fork)

    def open_shot(name, spec, mark, other, after):
        reveal = camera(spec, cinema.fade(event, name + 'Show', 'In', after))
        place = event.action(name + 'ZeldaMark', 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                             {'Position': list(mark), 'YAngle': math.degrees(facing(mark, other)),
                              'EnableInAir': False, 'UseDemoWait': False, 'ASCommand': '',
                              'ClothWarpMode': 0, 'IsWaitEnd': True}, reveal)
        return cinema.fade(event, name + 'Black', 'Out', place)

    def aside(after):
        debut = q.set_flag(event, 'RememberImpa', q.ASIDE_SEEN, after)
        for i in reversed(range(1, len(episodes['Aside']) + 1)):
            debut = q.link_line(event, cards, replies, 'Aside', i, debut)
            if i in (5, 10, 14, 16):
                debut = wait(event, f'ImpaPause{i}', 58, debut)
            if i in ASIDE_SHOTS and i != 1:
                debut = camera(ASIDE_SHOTS[i], debut)
        debut = open_shot('Aside', ASIDE_SHOTS[1], ASIDE_ZELDA, IMPA, debut)
        return debut

    if passage:
        restore = cinema.return_to_player(event, q.save(event, 'SaveImpaConversation'))
        pending = aside(restore)
        for key in (q.DONE, q.ATE, q.SERVED, q.ASIDE_SEEN):
            pending = q.flag(event, 'Skip' + key.removeprefix(q.TAG), key, None, pending)
        route = q.flag(event, 'AudienceWasHeld', q.AUDIENCE, pending)
    elif role == 'Audience':
        credit = q.log(event, 'D', 1, q.save(event, 'AudienceSaveProgress'))
        # Cover the three-frame delay before the throne group retires,
        # including Link, and reset the player camera while still dark.
        reveal = cinema.fade(event, 'RevealFeastHall', 'In', credit)
        restore = cinema.return_to_player(event, wait(event, 'SettleDinnerCast', 12, reveal))
        swap = q.set_flag(event, 'AudienceCredit', q.AUDIENCE, restore)
        after = cinema.fade(event, 'EndAudience', 'Out', swap)
        for i in reversed(spoken):
            after = q.link_line(event, cards, replies, 'Welcome', i, after)
            if i == 2:
                after = wait(event, 'TheConditionOfHisOath', 42, after)
            elif i == 6:
                after = wait(event, 'RecognizeTheWindow', 48, after)
            elif i == 11:
                after = wait(event, 'SheTakesHerTime', 34, after)
            if i != 1:
                after = camera(AUDIENCE_SHOTS[i], after)
        opening = open_shot('Audience', AUDIENCE_SHOTS[1], THRONE_ZELDA, THRONE_KING, after)
        route = q.flag(event, 'AudienceAlreadyPlayed', q.AUDIENCE, None, opening)
    else:
        # Set the world state before loading the house. The journal and
        # autosave wait for the end of the boot event, with no free-roam gap.
        home = q.set_flag(event, 'RememberDinner', q.DONE, q.to_kakariko(event, boot=q.EPILOGUE))
        home = q.set_flag(event, 'LeaveTheFeast', heroes_call.SPELL, home, value=False)
        close = event.action('CloseReturnPrompt', 'GameSystemActor', 'EventCloseMessageDialog',
                             {'IsWaitEnd': True}, q.time_transition(event, 'Home', home))
        q.pond_round.choice(cards['Return1'], event, {0: close}, labels=(101,), name='ConfirmReturn')
        complete = wait(event, 'BeforePlanComplete', 150, cards['Return1'])
        spell = cast_spell(event, cards, complete)
        end = camera(LAST_WIDE, spell)
        continuation = wait(event, 'StayWithZelda', 98, end)
        q.link(cards['After1'])
        for i in reversed(spoken[1:]):
            line = q.link_line(event, cards, replies, 'Dinner', i, continuation)
            if i == LAST_WORDS:
                # The slow push happens in silence between Zelda's two cards.
                line = wait(event, 'SheSeesHisHandShake', 112, line)
            elif i == VERDICT:
                line = wait(event, 'LetHimFinish', 42, line)
            elif i == BITE + 1:
                line = wait(event, 'SheTellsHim', 38, line)
            elif i in PAUSES:
                name, frames = PAUSES[i]
                line = wait(event, name, frames, line)
            if i == BITE:
                praise = praise_during_pan(line, continuation)
                served = q.set_flag(event, 'CreditFirstBowl', q.SERVED, q.log(event, 'D', 3, praise))
                eaten = q.set_flag(event, 'RecordBite', q.ATE, served)
                plates = camera(PLATES, eaten)
                continuation = camera(REACTION, wait(event, 'LetTheBiteHappenOffscreen', 89, plates))
                # Interrupted meals keep their credit and rejoin at the pan.
                resume = open_shot('ResumeOldDinner', replace(PLATES, name='ReturnToTheTable'),
                                   ZELDA, KING, praise)
                confirm = open_shot('ConfirmOldBite', replace(PLATES, name='ReturnToTheServing'), ZELDA, KING, served)
                continue
            cut = camera(DINNER_SHOTS[i], line)
            if i == 21:
                cut = camera(DANCERS, wait(event, 'WatchThemDance', 144, cut))
            elif i == DISMISSAL:
                cut = wait(event, 'HeLetsHerWordsPass', 62, cut)
            elif i == VERDICT - 1:
                cut = wait(event, 'HeHearsTheInsult', 45, cut)
            continuation = cut
        first = q.link_line(event, cards, replies, 'Dinner', 1, continuation)
        debut = open_shot('Dinner', DINNER_SHOTS[1], ZELDA, KING, first)
        # A save already in the ballroom can miss the passage trigger.
        debut = q.flag(event, 'MetImpaInGallery', q.ASIDE_SEEN, debut, aside(debut))
        route = q.flag(event, 'AlreadyFinished', q.DONE, cards['After1'],
                       q.flag(event, 'ResumeEarlierServing', q.SERVED, resume,
                              q.flag(event, 'BiteAcknowledged', q.ATE, confirm, debut)))
        route = q.flag(event, 'AudienceWasHeld', q.AUDIENCE, route)
    chart.entry_points[0].main_event = make_index(q.flag(event, 'AtTheFeast', q.FEAST, route))


HOMECOMING_LINES = {
    'Home': ('Impa', 'You’re home, child.'),
    'Reply': ('Sheik', 'I am.'),
    'Spoon': ('Sheik', 'All the way back, I could hear his spoon tapping the bowl.'),
    'EmptyChair': ('Impa', 'After all he put you through, you sat down across from him. With your father’s chair empty beside you.'),
    'LittleGirl': ('Sheik', 'He thought he was humoring a little girl.'),
    'Outwitted': ('Impa', 'And you let him. You outwitted him, Zelda. I could have taken lessons from you.'),
    'Trembling': ('Sheik', 'I had to hide my hands under the table. I couldn’t stop them shaking.'),
    'Strength': ('Impa', 'I know what it cost you to stay in that chair. I’ve never seen such strength.'),
    'Hands': ('Sheik', 'I keep thinking of how small Link’s hands were. Hopefully soon he can watch them grow.'),
    'Peace': ('Sheik', 'And maybe soon there’s a little peace for us, too.'),
    'Remember': ('Impa', 'I’ll remember what you did, Zelda. You and I were going to write our own history, weren’t we?'),
    'Stay': ('Sheik', 'Impa... could I stay here a while?'),
    'Always': ('Impa', 'Of course.'),
}
HOMECOMING = {key: fill(line, 43) for key, (_, line) in HOMECOMING_LINES.items()}


def configure_future_hint(chart):
    from evfl.util import make_index
    import kings_second_helping as q
    import navi_balloon as navi

    # Deliver the hint as a separate fairy dialogue after free play resumes.
    # Record it only once the player has actually dismissed the card.
    q.pond_round.system_speaker(chart)
    event = q.travel.EventGraph(chart)
    card, upgrade = chart.events
    q.bind_navi(event, card)
    q.bind_navi(event, upgrade)
    seen = navi.read_flag(navi.FUTURE)
    q.link(card, q.set_flag(event, 'ReadFutureHint', seen))
    unread = q.flag(event, 'AlreadyReadFutureHint', seen, None, card)
    ordinary = q.flag(event, 'StillFinished', q.DONE, unread)

    # Old garden and castle endings predate the second journal. Do not
    # reset a fountain, start a replay or replace an existing objective.
    import light_temple as temple
    import mansion_garden_epilogue as garden
    from shelter_replay import ensure_flags
    call = heroes_call
    done = ensure_flags(event, 'RememberLegacyTravel',
                        {seen: True, temple.FINISHED_ONCE: True, call.TEMPLE_CLEARED: True, call.STARTED: True}, None)

    def resume(step):
        return q.plan.checked_step(event, 'Resume' + step, call.JOURNAL, step, done, notify=True)

    helping = resume(call.PLAN)
    early = q.plan.at_objective(event, 'Legacy', (q.plan.MEET, q.plan.HUNT, q.plan.REPORT, q.plan.SEARCH, q.plan.DECODE, *q.plan.SCORE, q.plan.TRAVEL),
                                helping, resume(call.SEA))
    early = q.flag(event, 'LegacyLesson', q.plan.READY, helping, early)
    early = q.flag(event, 'LegacyCastleStarted', q.STARTED, helping, early)
    early = q.flag(event, 'LegacySheikTookOver', q.plan.BEGUN, helping, early)
    # The save loader can restore both journals in either era. The
    # reminder may arrive much later, so never reapply the old step here.
    acknowledged = ensure_flags(event, 'ReadTravelHint', {seen: True, call.TRAVEL_HINT_PENDING: False}, None)
    migrate = q.flag(event, 'LegacyFeastFinished', q.DONE, resume(call.RETURN), early)
    q.link(upgrade, q.flag(event, 'JournalRestoredOnLoad', call.TRAVEL_HINT_PENDING, acknowledged, migrate))
    # The additional objective check also covers interrupted updates with
    # a real journal entry but no Started bit. Retire only the old trigger.
    keep = q.set_flag(event, 'RecognizeCurrentJournal', call.STARTED, ordinary)
    empty = event.switch('MissingHeroesJournal', 'GameDataActor', 'EventQueryIsGameDataEnum',
                         {0: upgrade, 1: keep}, {'GameDataName': call.JOURNAL.step_flag,
                                                'Index': -1, 'Value': q.mission.NOT_STARTED})
    old_seal = q.flag(event, 'FinishedGarden', garden.COMPLETE, empty, ordinary)
    old_seal = q.flag(event, 'FinishedTemple', temple.FINISHED_ONCE, old_seal, ordinary)
    prior = q.flag(event, 'FoundOldPlan', q.plan.BEGUN, empty, old_seal)
    prior = q.flag(event, 'LearnedOldLesson', q.plan.READY, empty, prior)
    feast = q.flag(event, 'FinishedCastle', q.plan.FINISHED_ONCE, empty, prior)
    route = q.flag(event, 'LegacyHomecoming', q.DONE, feast, prior)
    for i, key in enumerate(call.MIGRATION_BLOCKERS):
        route = q.flag(event, f'CurrentStory{i}', key, ordinary, route)
    route = q.flag(event, 'DeferredTravelHint', call.TRAVEL_HINT_PENDING, upgrade, route)
    chart.entry_points[0].main_event = make_index(event.switch(
        'AdultVillage', 'Player_Event', 'EventQueryPlayerIsChild', {1: route}))


def configure_homecoming(chart):
    """Boot downstairs in both adult villages, still in the dinner event chain."""
    from evfl.util import make_index
    from light_temple import keep_screen_black, wait_for_loading
    import kings_second_helping as q

    q.pond_round.system_speaker(chart)
    cards = dict(zip(HOMECOMING, chart.events, strict=True))
    for role, actor in (('Impa', 'Npc_Hylia_Impa_Child'), ('Sheik', 'Npc_Hylia_Sheik_Adult')):
        q.talk.name_dialogue(chart, actor, cards=[cards[k] for k, (who, _) in HOMECOMING_LINES.items() if who == role])
    event = q.travel.EventGraph(chart)
    cinema.bind_nearest(event, q.plan.IMPA)
    # House-local marks (1.35, -3.32) and (1.15, -2.16), clear of the
    # stair post. Film from the open aisle toward the two of them.
    sheik = [-45.183414, 105.36219, 101.700376]
    center = [-44.97132, 106.705, 102.24939]
    unlock = q.set_flag(event, 'UnlockFutureTravel', q.plan.FINISHED_ONCE, q.save(event, 'SaveHomecoming'))
    import navi_balloon as navi

    rearm = q.set_flag(event, 'OfferFutureHint', navi.read_flag(navi.FUTURE), unlock, value=False)
    finish = q.log(event, 'D', 7, heroes_call.step(event, heroes_call.RETURN, rearm))
    restore = cinema.return_to_player(event, cinema.fade(event, 'Morning', 'In', finish))
    fade = cinema.fade(event, 'EndTheVisit', 'Out', restore, length=2)
    linger = cinema.shot(event, 'StayTogether', [-42.17791, 106.71, 100.88029], center, 340, 46.,
                         wait(event, 'NoMoreWords', 150, fade))
    pauses = {'Reply': 48, 'Spoon': 78, 'Strength': 42, 'Hands': 55, 'Remember': 48, 'Stay': 70, 'Always': 63}
    following = linger
    for key, card in reversed(cards.items()):
        following = q.link(card, following)
        if key in pauses:
            following = wait(event, 'Before' + key, pauses[key], following)
    reveal = cinema.fade(event, 'BackInTheHouse', 'In', wait(event, 'RecognizeImpa', 95, following))
    frame = cinema.shot(event, 'HomeWithImpa', [-42.43562, 106.81, 101.32592], center, 0, 40., reveal)
    spirit = event.action('ImpaInTheMorning', q.plan.IMPA, 'EventTriggerSetModelAlpha', {'Alpha': q.plan.OPACITY}, frame)
    settle = event.action('SettleDownstairs', 'GameSystemActor', 'EventTraverseAroundAndWaitCreateActor',
                          {'IsFastLoad': True, 'IsWaitEnd': True}, spirit)
    mark = event.action('StandBesideImpa', 'Player_Event', 'EventPlayerWarpToTargetPosAndRot',
                        {'Position': sheik, 'YAngle': 52., 'EnableInAir': False, 'UseDemoWait': False,
                         'ASCommand': '', 'ClothWarpMode': 0, 'IsWaitEnd': True}, settle)
    start = wait_for_loading(event, q.outfit.dress_adult(event, mark))
    chart.entry_points[0].main_event = make_index(keep_screen_black(event, start))
