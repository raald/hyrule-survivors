"""Goron Bowl Roll. A fresh copy of the snowy traverses for each run."""
import math
import field_scenes

import character_talk as talk
import island_boat as boat
import mountain_roll as ride
import goron_bowl_text as words

AREA = 'LightAges_GoronBowlRoll'
PREFIX = 'GoronBowl_'
START, FINISH = PREFIX + 'Start', PREFIX + 'Finish'
REBOUND = PREFIX + 'Rebound'
RESULTS = PREFIX + 'Summit'
TOP, RETURN = 'BowlStart', 'BowlReturn'
ACTIVE, SECOND, THIRD = (PREFIX + tag for tag in ('Active', 'Second', 'Third'))
FLAGS = (ACTIVE, SECOND, THIRD)
SCORE = PREFIX + 'Points'
CARRIER, HELPER, LINE = (PREFIX + tag for tag in ('Carrier', 'Helper', 'Line'))
WHITE, BLUE = PREFIX + 'White', PREFIX + 'Blue'
POINTS = {WHITE: 1, BLUE: 3}
MODULE = 'Logic/GoronBowl.logic.module.ainb'
CONTACTS = 'Logic/GoronBowlHits.logic.module.ainb'
ENDED = PREFIX + 'Ended'
KICKS = (PREFIX + 'KickNorth', PREFIX + 'KickSouth')
TRANSIENT = (ENDED, *KICKS)
LIMIT_SECONDS = 60
TARGET = 64
SAIL = boat.ITEMS[boat.PEAKS]
EARNED = boat.UNLOCKS[boat.PEAKS]
REPEAT_PRIZE = 50
HITS = {color: color + 'Count' for color in POINTS}
BONUS, STATUS = PREFIX + 'SecondsLeft', PREFIX + 'Result'
ROUND_INTS = (SCORE, *HITS.values(), BONUS, STATUS)
FINISHED, TIMEOUT = 1, 2
FENCE = 'SnowMountain_FarmFence'
LAUNCH = (28., -75.)
# Contact X, incoming and outgoing lane centres, incoming X sign.
TURNS = ((-72., -75., -40., -1.), (74., -40., -1., 1.))
GOAL = -52.
STRIPE = (-14, 22)
RADIUS = 1.35
ICE = PREFIX + 'IceSpire'
ICE_SOURCE = 'Obj_BrokenIcePillar_A_02'
ICE_HASH = 9210445307482204523
DEFLECTION = 20.
ICE_FRAMES = 15  # Half a second on the native 30 Hz counter.
# Leave room between the slalom gates and each takeoff. The final set
# covers both the open shelf and the narrower tunnel.
SPIKES = (
    ((22., -78.), (12., -73.), (1., -74.), (-10., -77.), (-21., -73.),
     (-32., -76.), (-43., -79.)),
    ((-46., -43.), (-41., -40.), (-30., -38.), (-18., -42.), (-6., -39.),
     (6., -41.), (18., -38.), (30., -42.), (40., -39.)),
    ((47., 2.), (44., -3.), (35., -7.), (23., -10.), (13., -7.), (1., -5.),
     (-9., -8.), (-21., -9.), (-30.5, -9.6), (-42., -5.),
     (29., 11.5), (15., 15.), (0., 12.), (-16., 14.5), (-31., 12.), (-44., 15.)),
)
# A cross-lane choice at alternate gates. Leave the automatic launch
# clear and offer a set of pins on each side of the final fork.
def row(x, z, side):
    return ((x, z-5*side, WHITE), (x, z, WHITE), (x, z+5*side, BLUE))


PINS = (
    ((17, -76, WHITE), *row(6, -75, 1), (-5, -77, BLUE), *row(-16, -75, -1),
     (-27, -79, WHITE), *row(-38, -75, 1)),
    (*row(-36, -40, -1), (-24, -39, WHITE), *row(-12, -40, 1),
     (0, -37, BLUE), *row(12, -40, -1), (24, -37, WHITE), *row(35, -40, 1), (46, -38, WHITE)),
    ((39, -3, BLUE), (29, -8, WHITE), (18, -10, BLUE), (7, -6, WHITE), (-4, -7, WHITE),
     (-15, -5, BLUE), (-26, -10, WHITE), (-37, -8, BLUE), (-46, -6, WHITE),
     (30, 15, WHITE), (20, 12, BLUE), (9, 15, WHITE), (-8, 12, BLUE), (-23, 16, WHITE), (-38, 13, BLUE)),
)
PIN_POINTS = sum(POINTS[color] for leg in PINS for _, _, color in leg)

# Play, confirm and start choices.
TEXT = {
    'en': ('Play a game.', "I'm in!", 'Start!'),
    'de': ('Ein Spiel spielen.', 'Ich bin dabei!', 'Start!'),
    'es': ('Jugar.', '¡Vamos!', '¡Ya!'),
    'fr': ('Jouer.', 'Oui !', 'Départ !'),
    'it': ('Giochiamo.', 'Ci sto!', 'Via!'),
    'pt': ('Jogar.', 'Vamos!', 'Já!'),
    'nl': ('Een spel spelen.', 'Ja!', 'Start!'),
    'pl': ('Zagrajmy.', 'Tak!', 'Start!'),
    'ru': ('Сыграем.', 'Да!', 'Старт!'),
    'ko': ('게임을 할래.', '좋아!', '시작!'),
    'ja': ('ゲームする。', 'やる！', 'スタート！'),
    'zh': ('玩游戏。', '好！', '开始！'),
}


BROTHERS = {
    'en': 'My brothers will push you in the right\ndirection. They like it when you bounce\ninto them with full speed.',
    'de': 'Meine Brüder schubsen dich in die richtige\nRichtung. Sie lieben es, wenn du mit\nvollem Tempo gegen sie prallst!',
    'es': 'Mis hermanos te empujarán en la dirección\ncorrecta. ¡Les encanta que rebotes\ncontra ellos a toda velocidad!',
    'fr': 'Mes frères te pousseront dans la bonne\ndirection. Ils adorent quand tu leur\nfonces dessus à toute vitesse !',
    'it': 'I miei fratelli ti spingeranno nella giusta\ndirezione. Adorano quando gli rimbalzi\naddosso a tutta velocità!',
    'pt': 'Meus irmãos vão te empurrar na direção\ncerta. Eles adoram quando você bate\nneles a toda velocidade!',
    'nl': 'Mijn broers duwen je de goede kant op.\nZe vinden het geweldig als je op volle\nsnelheid tegen ze aan knalt!',
    'pl': 'Moi bracia popchną cię we właściwą\nstronę. Uwielbiają, gdy wpadasz\nna nich z pełną prędkością!',
    'ru': 'Мои братья подтолкнут тебя куда надо.\nОни обожают, когда в них врезаются\nна полном ходу!',
    'ko': '내 형제들이 갈 방향으로 밀어 줄 거야.\n전속력으로 부딪쳐 주면 아주 좋아해!',
    'ja': '兄弟たちが 正しい方向に押してくれるゴロ！\n全速力で ぶつかってやると\nみんな大喜びするゴロ！',
    'zh': '我的兄弟们会把你推向正确的方向。\n他们最喜欢你全速撞过来了！',
}


def messages(language):
    import palm_island
    import pond_round
    play, yes, start = TEXT.get(language, TEXT['en'])
    _, invite, rules, back, tally, win, again, accept, decline, late = words.line(language)
    # Interleave the same native integer tags used by the race timer.
    import string
    values = dict(w=HITS[WHITE], b=HITS[BLUE], t=BONUS, p=SCORE)
    result = b''.join(literal.encode() + (pond_round.time_tag(values[key]) if key else b'')
                      for literal, key, _, _ in string.Formatter().parse(tally))
    menu = ride.messages(language)
    menu.update({'0003': play, 'Invite': invite, '0004': yes})
    return {ride.NAME: menu, START: {'Brothers': BROTHERS.get(language, BROTHERS['en']), 'Rules': rules, '0001': start},
            FINISH: {'Return': back},
            RESULTS: {'Score': result, 'Win': win, 'Sail': palm_island.sail_card(boat.PEAKS, language),
                      'Repeat': words.REPEAT.get(language, words.REPEAT['en']),
                      'Again': again, 'TimeUp': late, '0001': accept, '0002': decline}}


def summit():
    from snow_terrain import surface
    x, z = LAUNCH
    return [x, surface(x, z), z]


def helper_position(turn):
    x, z, landing, sign = turn
    return x + sign*1.65, (z+landing)/2


def configure_start(chart):
    from evfl.util import make_index
    from light_temple import wait_for_loading
    from light_temple_finale import warp_player
    from snow_terrain import surface
    import pond_prize
    import pond_round
    import sky_course as race
    import waystone_travel

    pond_round.system_speaker(chart)
    hint, card = chart.events
    event = waystone_travel.EventGraph(chart)
    go = race.flag(event, 'StartRoll', ACTIVE, True, race.flag(event, 'Ride', boat.RIDING, True))
    go = pond_round.start_round(event, go)
    pond_round.choice(card, event, {0: go, 1: go}, labels=(1,))
    x, y, z = summit()
    seat = y + ride.TOP + .14
    u, v = helper_position(TURNS[0])
    # A straight line from the V to the seat clips the crest. Rise over
    # the last part of the slope before settling behind the rider.
    eye_x, eye_z = u+40., v-6.
    camera = pond_round.course_preview(
        event, hint, ([eye_x, surface(eye_x, eye_z)+12., eye_z], [u, surface(u, v)+1.2, v], 55.),
        [('ClearTheCrest', [x-16., y+8., z], [x-36., surface(x-36., z)+2., z], 88, 59.),
         ('BehindTheRider', [x+5.4, seat+3.1, z], [x-4., seat+.5, z], 42, 55.)], card)
    # Also reseat manual reloads that were halfway down the course.
    mount = warp_player(event, 'Board', [x, seat, z], -90., camera)
    mount = event.action('WaitForGoron', 'GameSystemActor', 'EventWaitForActorPresence',
                         dict(ActorName=CARRIER, InstanceName=CARRIER, IsActorCreateRequest=True, IsWaitEnd=True), mount)
    reset = mount
    for key in ROUND_INTS:
        reset = pond_prize.set_int(event, 'Clear' + key.removeprefix(PREFIX), key, 0, reset)
    for i, key in enumerate((*FLAGS, *TRANSIENT, boat.POWERED, boat.THROTTLE, boat.RIDING, boat.ON_SKIFF)):
        reset = race.flag(event, f'Reset{i}', key, False, reset)
    chart.entry_points[0].main_event = make_index(wait_for_loading(event, reset))


def configure_rebound(chart):
    """Place the eye behind the launch vector even if the mount still faces uphill."""
    from evfl.util import make_index
    from goron_bowl_motion import LENGTH
    from light_temple_realm_story import shot
    from sky_course import check
    import waystone_travel

    event = waystone_travel.EventGraph(chart)
    keep = event.action('KeepExitView', 'EventCamera', 'EventTriggerSendKeepStateMessageToPlayerCamera',
                        dict(ChangeToManualModeAfterEvent=False, IsKeepWithRelativePos=True,
                             AfterKeepEndInterpolateCountScale=0., KeepManualModeFrame=0.))

    def face(name, turn):
        _, entry, landing, sign = turn
        # The carrier aims one metre past the fence mouth during the push.
        dx, dz = -sign*(LENGTH+1.), (landing-entry)/2
        length = math.hypot(dx, dz)
        vx, vz = dx/length, dz/length
        # Keep the eye on the snow sheet at the west wall, even when
        # the last incoming frame carries the rider slightly past the tip.
        return shot(event, name, [-3.8*vx, 2.65, -3.8*vz], [3.*vx, .8, 3.*vz],
                    1, 55., keep, actor='Player_Event')

    choice = check(event, 'WhichExit', THIRD, face('ExitToCave', TURNS[1]), face('ExitToVillage', TURNS[0]))
    chart.entry_points[0].main_event = make_index(choice)


def configure_finish(chart):
    from evfl.util import make_index
    import pond_prize as prize
    import pond_round
    import sky_course as race
    import snow_mountain as snow
    import waystone_travel

    pond_round.system_speaker(chart)
    card, = chart.events
    event = waystone_travel.EventGraph(chart)
    card.data.nxt = make_index(pond_round.change_scene(event, 'Return', snow.AREA, RETURN,
                                                        boot=talk.event_name(RESULTS)))

    # EVFL arithmetic uses literal operands. A balanced selection keeps
    # the number of comparisons low even on a last-second finish.
    def select_value(key, label, entries):
        if len(entries) == 1:
            return entries[0][1]
        mid = len(entries)//2
        value, exact = entries[mid]
        below = select_value(key, label, entries[:mid])
        above = select_value(key, label, entries[mid+1:]) if mid+1 < len(entries) else exact
        return prize.compared(event, label + str(value), key, value, {0: below, 1: exact, 2: above})

    def add(name, key, amount, after):
        return event.action(name, 'GameDataActor', 'EventTriggerAddOrSubGameDataInt',
                            dict(GameDataName=key, Index=-1, Value=amount), after)

    def copy(name, source, target, after):
        return event.action(name, 'GameDataActor', 'EventTriggerCopyGameDataInt',
                            dict(SrcGameDataName=source, SrcGameDataIndex=-1,
                                 DstGameDataName=target, DstGameDataIndex=-1), after)

    banner = event.action('FinishSignal', 'UISystemActor', 'EventShowFinish',
                          dict(IsWaitEnd=True, IsNewRecords=False, Type=0, MiniGameType=0), card)
    blues = sum(color == BLUE for leg in PINS for _, _, color in leg)
    total = select_value(HITS[BLUE], 'BlueCount', [(i, add(f'Blue{i}', SCORE, POINTS[BLUE]*i, banner))
                                                   for i in range(blues+1)])
    cleanup = pond_round.stop_round(event, total)
    for key in (*FLAGS, *TRANSIENT, boat.RIDING, boat.ON_SKIFF, boat.THROTTLE):
        cleanup = race.flag(event, 'Clear' + key, key, False, cleanup)
    timed_out = prize.set_int(event, 'NoTimeLeft', BONUS, 0,
                              prize.set_int(event, 'OutOfTime', STATUS, TIMEOUT, cleanup))
    finished = prize.set_int(event, 'CrossedLine', STATUS, FINISHED, cleanup)

    # ChallengeSystemActor compares Time to the live count-up clock in
    # seconds. Query it before teardown, without using the cached minute,
    # second and fraction fields or writing back into the clock itself.
    def reached(label, seconds, yes, no):
        return event.switch(label, pond_round.CLOCK, 'EventQueryMiniGameTimeProgress',
                            {0: yes, 1: no}, dict(Time=float(seconds)))

    def award(low, high):
        if low == high:
            left = LIMIT_SECONDS-low
            score = add(f'Bonus{left}', SCORE, left, finished) if left else finished
            return prize.set_int(event, f'SecondsLeft{left}', BONUS, left, score)
        mid = (low+high)//2
        # The clock advances in frames. Put the threshold just after the
        # exact second so even one more frame costs a full bonus point.
        return reached(f'Past{mid}', mid+.005, award(mid+1, high), award(low, mid))

    # A missing clock reading must never award all sixty bonus points.
    valid = reached('ClockAdvanced', .005, award(1, LIMIT_SECONDS), timed_out)
    clock = reached('TimeLimit', LIMIT_SECONDS, timed_out, valid)
    finish = copy('WhiteCount', HITS[WHITE], SCORE, clock)
    chart.entry_points[0].main_event = make_index(race.check(event, 'StillPlaying', ACTIVE, finish))


def configure_results(chart):
    """Only the return to the Snow Peak host may redeem this run."""
    from evfl.util import make_index
    from light_temple import wait_for_loading
    import pond_prize as prize
    import pond_round
    import sky_course as race
    import waystone_travel

    pond_round.system_speaker(chart)
    tally, won, sail, repeat, again, late = chart.events
    event = waystone_travel.EventGraph(chart)
    replay = pond_round.change_scene(event, 'Retry', AREA, TOP, boot=talk.event_name(START))
    pond_round.choice(again, event, {0: replay})
    # The first win adds a rack sample without changing the equipped sail.
    credit = race.flag(event, 'ClaimPeaks', EARNED, True)
    won.data.nxt = make_index(prize.present(event, sail, SAIL, boat.PEAKS, credit))
    repeat.data.nxt = make_index(race.wallet(event, REPEAT_PRIZE, None))
    award = race.check(event, 'PeaksEarned', EARNED, repeat, won)
    # Consume the receipt before either prize or a retry.
    pay = prize.set_int(event, 'ClaimPrize', STATUS, 0, award)
    retry = prize.set_int(event, 'CloseRound', STATUS, 0, again)
    late.data.nxt = make_index(retry)
    result = prize.compared(event, 'ReachedGoal', SCORE, TARGET, {0: retry, 1: pay, 2: pay})
    tally.data.nxt = make_index(prize.compared(event, 'CheckTime', STATUS, FINISHED, {1: result, 2: late}))
    valid = prize.compared(event, 'Pending', STATUS, 0, {2: tally})
    reveal = event.action('RevealSummit', 'UISystemActor', 'EventEventFadeIn',
                          dict(Color=0, IsWaitEnd=True, IsNoPlayAnime=False, Length=1), valid)
    camera = event.action('FaceHost', 'EventCamera', 'EventTriggerSendReserveCameraResetMessageToPlayerCamera',
                          dict(CameraResetPolicy=1), reveal)
    host = event.action('WaitForHost', 'GameSystemActor', 'EventWaitForActorPresence',
                        dict(ActorName=ride.NAME, InstanceName=ride.NAME, IsActorCreateRequest=True, IsWaitEnd=True),
                        camera)
    chart.entry_points[0].main_event = make_index(wait_for_loading(event, host))
    talk.name_dialogue(chart, ride.NAME, cards=(tally, won, repeat, again, late))


def flows():
    from evfl import EventFlow

    for name, labels, configure in ((ride.NAME, ride.OFFER_CARDS, ride.configure),
                                    (START, ('Brothers', 'Rules'), configure_start),
                                    (REBOUND, (), configure_rebound), (FINISH, ('Return',), configure_finish),
                                    (RESULTS, ('Score', 'Win', 'Sail', 'Repeat', 'Again', 'TimeUp'), configure_results)):
        binary = talk.flowchart(name, talk.message_file(name), labels, configure=configure)
        EventFlow().read(binary)
        yield talk.flow_path(name), binary


def helper_graph(common):
    import character_idle
    from light_temple_echo import actor_graph

    g = actor_graph(HELPER, common)
    pivot = g.native('AISchedule.action.ReflectFlyMove.module', 'QueryActorGetPosition')
    distance = g.native('AISchedule.action.ReflectFlyMove.module', 'QueryMathCalcVectorDistance',
                        FromVector=pivot, ToVector=g.player_position())
    for pin in distance['Properties']['Bool']:
        pin['Default Value'] = pin['Name'] == 'IsCalcXZDistance'
    hit = g.less_equal(distance, 3.)

    def play(command):
        action, = character_idle.graph(command)['Nodes']
        return g.add('UserDefined', action['Name'], inputs=action['Parameters']['Inputs'])

    keep = g.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter')
    g.root(g.parallel(keep, g.select(hit, play('GuardHitWait'), play(ride.STAND))))
    return g.binary()


def station(name, source, common, maps, tables, resource, raw, api):
    import character_idle
    import fairy_waystone
    import sea_guay

    output, info = api.static_props.make(name, source, None, tables, resource, raw, api,
                                         radii=dict(calc=180., display=190., load=200.),
                                         instance_headroom=192*1024)
    path, = output
    pack = api.zstool.Sarc(output[path])
    files = {key: pack.read(key) for key in pack.names()}
    native = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
    bindings = api.byml.loads(native.read(api.fmt.actor_path(source)))['Components']
    actor_path = api.fmt.actor_path(name)
    actor = api.byml.loads(files[actor_path])
    components = actor['Components']
    components.update(ASRef=bindings['ASRef'], AnimationRef=bindings['AnimationRef'])
    bank = components['AnimationRef'][1:]
    files[bank] = native.read(bank)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == name)
    row['AnimationResources'] = api.byml.loads(files[bank])['AnimationResources']
    commands = {ride.STAND, 'GuardHitWait'}
    if not commands <= character_idle.command_roots(raw(components['ASRef'][1:] + '.zs')).keys():
        raise ValueError(f'Missing bowling animation for {source}')
    sea_guay.keep_active(name, files, components, raw, api)
    fairy_waystone.bind_root(name, files, components, resource, api, binary=helper_graph(common))
    files[actor_path] = api.byml.dumps(actor)
    for key, data in files.items():
        resource.need(key, len(data) + 8192)
    maps[path] = api.zsmod.sarc_pack(files, like=output[path])
    resource.need(path, len(maps[path]) + 65536)
    return dict(info, animations=sorted(commands))


def finish_mesh():
    """Two rows of slate and white checks, draped over both exit lanes."""
    import snow_models as art
    from snow_terrain import surface
    mesh = art.Mesh()
    for i in range(2):
        for j in range(*STRIPE):
            def corner(u, v):
                x, z = GOAL + u - 1., float(v)
                return x-GOAL, surface(x, z)-90. + .11, z
            tile = art.SNOW if (i+j) % 2 else art.ROCK
            art.face(mesh, corner(i,j), corner(i,j+1), corner(i+1,j+1), corner(i+1,j), tile)
    return mesh


def live_actor(name, source, maps, tables, resource, raw, api):
    """Keep the original controller, damage handling, AI, death and effects."""
    import encounters

    def edit(source, components, param, private):
        if name == ICE:
            return

        def no_credit(enemy):
            enemy.update(IsIncrementDefeatedNumOnDeath=False, DefeatedNumGameDataName='',
                         DefeatedNumGameDataHash=api.byml.U32(0))

        def parameters(table):
            parts = table['Components']
            parts['EnemyCommonParam'] = '?' + param(parts['EnemyCommonParam'][1:], no_credit)

        def one_hit(life):
            hp = life['LifeParameters'].removeprefix('Work/').replace('.gyml', '.bgyml')
            life['LifeParameters'] = api.fmt.work(param(hp, lambda v: v.update(MaxLife=1)))

        components['LifeRef'] = '?' + param(components['LifeRef'][1:], one_hit)
        components['GameParameterTableRef'] = '?' + param(components['GameParameterTableRef'][1:], parameters)
        components['DropRef'] = '?Component/DropParam/Drop_Default.game__component__DropParam.bgyml'
        if name == WHITE:
            components['ModelInfoRef'] = '?' + param(components['ModelInfoRef'][1:], lambda _: None)

    path, maps_data = encounters.clone_pack(source, resource, tables, raw, api, edit, name=name)
    maps[path] = maps_data
    return dict(source_actor=source, pack=path)


def binary(logic):
    from ainb import AINB

    data = AINB.from_dict(logic.graph).to_binary()
    if AINB.from_binary(data).to_binary() != data:
        raise ValueError('Goron Bowl Roll controller failed round trip')
    return data


def contacts(romfs, targets, ice):
    """One live shelf at a time. Never score a cleanup or a held Dead output twice."""
    from ainb import AINB
    import fortress_visit
    import goron_bowl_motion as motion
    import kings_second_helping_dreams as sensors

    logic = sensors.map_logic(romfs, CONTACTS)
    for path, kind in (('Logic/WaterTemple_Level_Room_10_Prefab_5812.logic.module.ainb', 'ActorLogicEnemyTektite'),
                       ('Logic/BottomOfTheWell_Level_Room_10_Prefab_67f9.logic.module.ainb', 'TriggerGameDataAddInt')):
        nodes = AINB.from_binary((romfs / path).read_bytes()).as_dict()['Nodes']
        logic.templates[kind] = next(n for n in nodes if n['Name'] == kind)

    active, second, third = map(logic.flag, FLAGS)
    first, middle = logic.gate(second, second)[1], logic.gate(third, third)[1]
    phases = (logic.gate(active, first), logic.gate(active, second, middle), logic.gate(active, third))
    bindings = []
    for i, record in enumerate(targets + ice):
        name = f'Hit{i:02}'
        bindings.append((name, record))
        live, remove = phases[record['slope']-1]
        spire = record['actor'] == ICE
        kind = 'ActorLogicSimpleActor' if spire else 'ActorLogicEnemyTektite'
        actor = logic.controller(name, live, remove, template=kind)
        pulse = logic.node('OperateANDPulse')
        fortress_visit.bind_bool(pulse, 'BoolMulti', logic.gate(live, logic.output(actor, 'Dead'))[0])
        hit = logic.output(pulse, 'True')
        if spire:
            x, _, z = record['position']
            center = motion.centerline(record['slope'], x, z)
            sensors.persist(logic, KICKS[int(z >= center)], hit)
        else:
            score = logic.node('TriggerGameDataAddInt')
            args = score['Parameters']['Inputs']
            args['String'][0]['Default Value'] = HITS[record['actor']]
            args['Int'][0]['Default Value'] = 1
            args['Int'][1]['Default Value'] = -1
            fortress_visit.bind_bool(score, 'IsDrive', hit)
    return bindings, binary(logic)


def finish_logic(romfs):
    import fortress_visit
    import kings_second_helping_dreams as sensors

    logic = sensors.map_logic(romfs, MODULE)
    active, ended = logic.flag(ACTIVE), logic.flag(ENDED)
    done, running = logic.gate(active, ended)
    # A handoff bit stays set until results. Pulse each camera request
    # only on its rising edge and suppress both during cleanup or timeout.
    for i, key in enumerate((SECOND, THIRD)):
        hit = logic.gate(active, running, logic.flag(key))[0]
        pulse = logic.node('OperateANDPulse')
        fortress_visit.bind_bool(pulse, 'BoolMulti', hit)
        view = logic.node('ActorLogicEventRequestActor', f'Turn{i}')
        fortress_visit.bind_bool(view, 'EventRequestTrigger', logic.output(pulse, 'True'))
    request = logic.node('ActorLogicEventRequestActor', 'Results')
    fortress_visit.bind_bool(request, 'EventRequestTrigger', done)
    return binary(logic)


def add(snow_static, snow_dynamic, starts, registry, settings, maps, tables, resource,
        raw, scene_path, banc_path, api, romfs):
    import community_hall
    from farore_well import identity, place_start
    import goron_bowl_motion as motion
    from lake_details import place
    import mountain_trails
    import pond_zora
    import snow_mountain as snow
    from snow_terrain import POST, surface
    import snow_models

    work = field_scenes.work(AREA)
    reference, = (r for r in registry if r['__RowId'] == snow.AREA)
    registry.append(dict(reference, BancMain=work, __RowId=AREA))
    course = dict(settings, Banc={'Main': work}, AreaIndex=0)
    course.pop('WorldMapLocationType', None)
    maps[banc_path(AREA)] = api.byml.dumps(course)
    # The copied marker keeps its hash, location label and original visit bit.
    locations = community_hall.LOCATION_AREAS
    areas = api.byml.loads(maps[locations])
    areas[AREA] = areas[snow.AREA]
    old = len(maps[locations])
    maps[locations] = api.byml.dumps(areas)
    resource.need(locations, resource.get(locations) + len(maps[locations]) - old + 8192)

    # Keep the identical snow sheets, sky, village and tunnel. Clear the
    # course of ordinary encounters, chest puzzles, solid trees and portals.
    def keep(a):
        name = a['Gyaml']
        x, _, z = a['Translate']
        if name.startswith(('SnowMountain_Snowfield', 'SnowMountain_Escarpment', 'SnowMountain_Grotto',
                            'SnowMountain_Range', 'SnowMountain_SnowHouse', 'SnowMountain_GoronProp')):
            return True
        if name in ('LocationArea', 'SnowMountain_CameraSnow', snow.HIGH_WIND, 'SoundLocator_ZoraFountainAdultCold',
                    'SnowMountain_VaultBank', 'SnowMountain_BasinWall', 'SnowMountain_WinterGrass',
                    'SnowMountain_WinterHeath', 'SnowMountain_Scrub'):
            return True
        return (name in ('SnowMountain_FrostTree', 'SnowMountain_Boulder', 'SnowMountain_Outcrop',
                         'SnowMountain_Juniper', 'SnowMountain_FallenTree', 'SnowMountain_BlueIce')
                and (abs(x) > 80 or z < -90 or z > 26))

    static = dict(Actors=[a for a in snow_static['Actors'] if keep(a)], FilePath=work,
                  PhiveHeader={'PlacementGroups': []})
    dynamic = dict(Actors=[], FilePath=work)
    template, = (a for a in snow_dynamic['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == snow.START)
    starts[AREA] = {}
    x, y, z = summit()
    yaw = [0., -math.pi/2, 0.]
    place_start(starts[AREA], TOP, AREA+'/'+TOP, static, dynamic, [x, y+ride.TOP+.14, z], yaw, api, template=template)
    starts[AREA][''] = dict(starts[AREA][TOP])
    # Put the player within talking distance of the free-ride host for retries.
    place_start(starts[snow.AREA], RETURN, AREA+'/'+RETURN, snow_static, snow_dynamic,
                [25., surface(25., -100.5)+.1, -100.5], [0., math.atan2(2., -1.9), 0.], api, template=template)
    ids = identity((static, dynamic))
    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    rock = api.zstool.Sarc(raw('Pack/Actor/Obj_FallingRock_A_01.pack.zs'))
    ride.install(maps, tables, resource, raw, scene_path, api, name=CARRIER,
                 course_ai=motion.carrier(common, rock), radius=RADIUS)
    models = {}
    tektite = 'Enemy_Tektite_Blue'
    for actor, source, origin in (
            (HELPER, ride.SOURCE, (ride.TRAIL, 'Static', ride.DONOR, 'Npc_Goron_GON_Rolling_Middle')),
            (WHITE, tektite, mountain_trails.DONORS[tektite]),
            (BLUE, tektite, mountain_trails.DONORS[tektite]),
            (ICE, ICE_SOURCE, ('IceCavern', 'Static', ICE_HASH, ICE_SOURCE+'__Physical'))):
        area, layer, key, shape = origin
        path = scene_path(area, layer)
        donor, = (a for a in api.byml.loads(raw(path))['Actors'] if a['Hash'] == key)
        if donor['Gyaml'] != source:
            raise ValueError(f'Unexpected bowling donor in {path}')
        info = (station(actor, source, common, maps, tables, resource, raw, api) if actor == HELPER
                else live_actor(actor, source, maps, tables, resource, raw, api))
        models[actor] = dict(info, source_scene=path, source_hash=key, source_shape=shape)
    models[LINE] = snow_models.install(LINE, finish_mesh(), None, maps, tables, resource, raw, api)

    def put(actor, x, z, *, y=None, yaw=0., roll=0., size=(1., 1., 1.), scene=dynamic):
        label = f"{AREA}/{actor}/{len(scene['Actors'])}"
        point = [float(x), float(surface(x,z) if y is None else y), float(z)]
        rec = place(scene, actor, label, point, [0., yaw, roll], list(size), *ids, api)
        scene['Actors'][-1].pop('Bakeable')
        return dict(rec, actor=actor)

    carrier = put(CARRIER, *LAUNCH, yaw=yaw[1])
    dynamic['Actors'][-1].update(Name=CARRIER, MoveRadius=250.)
    targets = []
    for i, pins in enumerate(PINS):
        for x, z, color in pins:
            pin = put(color, x, z, yaw=(-1 if i == 1 else 1)*math.pi/2)
            dynamic['Actors'][-1]['Dynamic'] = {mountain_trails.BATTLE: 'EnemyCommon', 'Drop__DropTable': 'None'}
            targets.append(dict(pin, slope=i+1, points=POINTS[color]))

    ice = [dict(put(ICE, x, z, yaw=i * 2.4), slope=slope)
           for slope, leg in enumerate(SPIKES, 1) for i, (x, z) in enumerate(leg)]
    bindings, hits = contacts(romfs, targets, ice)
    pond_zora.add_presence(dynamic, CONTACTS, bindings, ids[0], maps, resource, api, binary=hits)
    walls = []

    def wall(x0, z0, x1, z1):
        # The stock HitOnlyPlayer barrier is four metres across at unit
        # scale. Match the physical backstop to the carrier's steering limit.
        x, z = (x0+x1)/2, (z0+z1)/2
        floor = min(surface(x0,z0), surface(x1,z1)) - 3.
        size = (math.hypot(x1-x0,z1-z0)/4 + .05, 54., .085)
        walls.append(put(community_hall.PLAYER_BARRIER, x, z, y=floor, size=size,
                         yaw=math.atan2(z0-z1, x1-x0)))

    def fence(u, v, dx, dz):
        rise = surface(u+dx, v+dz)-surface(u, v)
        length = math.hypot(dx, dz)
        return put(FENCE, u+dx/2, v+dz/2, yaw=math.atan2(-dz, dx),
                   roll=math.atan2(rise, length), size=(math.hypot(length, rise)/3.35, 2., 2.))

    # A native gameplay camera area also tracks the exit during the push.
    # This operates while riding even if the event camera cannot take control.
    camera_path = scene_path('InsideJabuJabuBelly', 'Static')
    donors = {a['Hash']: a for a in api.byml.loads(raw(camera_path))['Actors']}
    box = donors[14142930427995651291]
    link, = box['Links']
    target = donors[link['Dst']]
    if (box['Gyaml'], link['Gyaml'], target['Gyaml']) != ('CameraChangeAreaBox', 'Reference', 'ShowToCameraPoint'):
        raise ValueError(f'Unexpected turn camera in {camera_path}')

    def exit_camera(x, center, far, landing, sign):
        # Enter at the tip, outside the incoming lane. Stop just before
        # steering resumes. Native area boxes are anchored at the bottom.
        low = min(surface(x, center), surface(far, landing))-5.
        high = max(surface(x, center), surface(far, landing))+8.
        start, end = center-.28, landing+2.
        point = put(target['Gyaml'], far-sign*10., landing,
                    y=surface(far-sign*10., landing)+1.55, scene=static)
        dst = static['Actors'][-1]['Hash']
        zone = put(box['Gyaml'], (x+far)/2+sign*2., (start+end)/2, y=low,
                   size=(motion.LENGTH, high-low, end-start), scene=static)
        placed = static['Actors'][-1]
        placed.update(Dynamic=dict(box['Dynamic']), Links=[dict(link, Src=placed['Hash'], Dst=dst)])
        return dict(zone=zone, target=point, source_scene=camera_path, source_hash=box['Hash'],
                    target_hash=target['Hash'], source_shape='CameraChangeAreaBox_Shape_Area')

    relays = []
    for i, turn in enumerate(TURNS):
        x, z, landing, sign = turn
        helper_x, center = helper_position(turn)
        helper = put(HELPER, helper_x, center, yaw=-sign*math.pi/2)
        rails = []
        far = x-sign*motion.LENGTH
        # Grade each short section independently along the two arms.
        for side in (-1, 1):
            wide = z-motion.WIDE if side < 0 else landing+motion.WIDE
            narrow = center+side*motion.TIP
            wall(far, wide, x, narrow)
            dx, dz = (far-x)/4, (wide-narrow)/4
            rails.extend(fence(x+j*dx, narrow+j*dz, dx, dz) for j in range(4))
        # A straight divider at the mouth, leaving the last 11 m or
        # more open for the approach and the accelerated return.
        step = sign * 7.5
        guides = [fence(far+j*step, center, step, 0.) for j in range(i+1)]
        wall(x+sign*2., center-4., x+sign*2., center+4.)
        relays.append(dict(helper=helper, fences=rails, guides=guides, contact=[x,center], exit=[far,landing]))
    for left, right, z in ((-46., 30., -75.), (-46., 48., -40.)):
        for side in (-1, 1):
            wall(left, z+side*motion.WIDE, right, z+side*motion.WIDE)
    for z in (-16., 21.):
        wall(48., z, GOAL-2., z)
    line = put(LINE, GOAL, 0., y=90.)
    for z in STRIPE:
        put(POST, GOAL, z, size=(1.4,)*3, yaw=math.copysign(math.pi/2, z))
    request = put('EventRequestActor', GOAL, 4., scene=static)
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(FINISH)}
    bindings = [('Results', request)]
    for i, relay in enumerate(relays):
        view = put('EventRequestActor', *relay['contact'], scene=static)
        static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(REBOUND)}
        bindings.append((f'Turn{i}', view))
        relay['camera'] = view
    # Append the new areas after the existing event actors to preserve IDs.
    for relay, turn in zip(relays, TURNS, strict=True):
        relay['exit_camera'] = exit_camera(*relay['contact'], *relay['exit'], turn[3])
    pond_zora.add_presence(static, MODULE, bindings, ids[0], maps, resource, api, binary=finish_logic(romfs))
    for layer, scene in (('Static', static), ('Dynamic', dynamic)):
        maps[scene_path(AREA, layer)] = api.byml.dumps(scene)
    return dict(area=AREA, carrier=carrier, models=models, relays=relays, walls=walls, targets=targets,
                radius=RADIUS, icicles=ice, deflection_degrees=DEFLECTION, ice_frames=ICE_FRAMES,
                ice_speed_mps=motion.ICE_SPEED, pin_points=PIN_POINTS, target_points=TARGET,
                prize_sail=SAIL, unlock_flag=EARNED, repeat_prize_rupees=REPEAT_PRIZE,
                finish=line, results=RESULTS, counters=ROUND_INTS,
                time_limit_seconds=LIMIT_SECONDS,
                request=request, start=starts[AREA][TOP], return_to=starts[snow.AREA][RETURN])
