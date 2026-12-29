"""Rug'n'Soar on Mirage Sea. Only the timer belongs to the global minigame system."""
from functools import partial
import math
from pathlib import Path

import character_talk as talk
import host_balloons
import cucco_flight
import fortress_visit
import mirage_swim
import island_boat as ib
import lake_cucco_companion as cucco
import pond_round as rounds
import sea_markers as marks
import sea_shelter as shelter
import waystone_travel as travel

TITLE = "Rug'n'Soar"
SIGN = 'MirageSea_RugSign'
SIGN_TEXT = {
    'en': 'Talk to us. We will explain.',
    'de': 'Sprich uns an. Wir erklären es dir.',
    'es': 'Habla con nosotros. Te lo explicamos.',
    'fr': 'Parle-nous. On t’expliquera.',
    'it': 'Parlaci. Ti spiegheremo tutto.',
}
# The original prefix also identifies the saved race state.
PREFIX = 'MirageSea_LanternRun'
CHIME = PREFIX + 'Chime'
CHIME_USER = 'UI_PickUp_00'
CHIME_CUE = 'anim_IsNumVisible_play'
GLIDE_AFTER = 7
RESTING = PREFIX + 'RestingCarpet'
# Keep the former handoff slots in the save registry for existing players.
FLIGHT_FLAGS = (PREFIX + 'LeftBeach', PREFIX + 'OverSea')
HOST = PREFIX + 'Host'
FINISH = PREFIX + 'Finish'
MODULE = f'Logic/{PREFIX}.logic.module.ainb'
ACTIVE = PREFIX + 'Active'
# Retain the old failure bit in the save layout. No sensor sets or reads it.
EXPIRED = PREFIX + 'Expired'
RETURN = 'LanternBeach'
IDLE = 'Act_Normal_Wait'
DONOR = ('ZoraDomain_Adult', 'Npc_Zora_008_Adult', 1972721570433181041, 'Npc_Zora_ZN_cct_Standing')
FEE, PRIZE = 10, 50
LIMIT = 60 * 60
PLATFORMS = tuple(f'Carpet{i:02}' for i in range(1, 15))
CARPETS, TIME_TILES = PLATFORMS[:GLIDE_AFTER], PLATFORMS[GLIDE_AFTER:]
TILE_WIDTH, TILE_THICKNESS = 5., .33
DECK_LIFT = .7  # Native carpet's resting surface above its anchor.
GAPS = (3, 6, 9, 12)  # After these platforms.
LAMPS = tuple(f'Lantern{i:02}' for i in range(1, len(PLATFORMS) + len(GAPS) + 1))
PICKUPS = tuple(PREFIX + 'Got' + lamp for lamp in LAMPS)
REQUEST = 'CallResult'
STOCK = 'EventRequestActor'
HOST_CARDS = ('Invite', 'Offer', 'Instructions', 'Short', 'Busy', 'Retire')
RESULT_CARDS = ('Won', 'Lost', 'Sail')
TEXT = {
    'en': (f'Welcome to Mirage Sea, Hylian.\nA king? I’d have to let him win!\nFancy a round of {TITLE}?',
           'Catch all 18 lights in a minute\nor less. Entry is 10 rupees.\nWin a sail, then 50 rupees per win!',
           'Pick up Cucci and jump for the\nlights! From carpet seven, glide\nover to the next set.',
           'Come back with 10 rupees.', 'Finish your other timed game first.',
           'Call off the run? You’ll lose\nyour entry fee.',
           "Let's soar!", 'Leave.', 'Stop.', 'Keep going.',
           "All 18! You earned 50 rupees!\nI'll come pick you up!",
           'All 18! You took over a minute,\nthough. Try again!'),
    'de': (f'Willkommen am Meer der Trugbilder,\nHylianer! Einen König müsste ich\ngewinnen lassen. Lust auf {TITLE}?',
           'Fang alle 18 Lichter in höchstens\neiner Minute. Einsatz 10 Rubine.\nErst ein Segel, dann je 50 Rubine!',
           'Nimm Cucci mit. Gleite vom\nsiebten Teppich zur nächsten\nGruppe von Lichtern!',
           'Du brauchst 10 Rubine.', 'Beende erst dein anderes Zeitspiel.',
           'Aufgeben? Der Einsatz ist dann weg.',
           'Ab in die Luft!', 'Gehen.', 'Aufgeben.', 'Weitermachen.',
           'Alle 18! Du gewinnst 50 Rubine!\nIch hole dich ab!',
           'Alle 18! Aber über eine Minute.\nVersuch es noch mal!'),
    'es': (f'¡Te doy la bienvenida al Mar de los\nEspejismos, hyliano! A un rey tendría\nque dejarlo ganar. ¿Jugamos a {TITLE}?',
           'Atrapa las 18 luces en un minuto\no menos. Entrada 10 rupias.\n¡Gana una vela y luego 50 rupias!',
           'Recoge a Cucci en la playa.\nDesde la séptima alfombra, planea\nhasta el siguiente grupo de luces.',
           'Necesitas 10 rupias.', 'Termina primero el otro desafío.',
           '¿Abandonar? Perderás la entrada.',
           '¡A volar!', 'Salir.', 'Abandonar.', 'Seguir.',
           '¡Las 18! ¡Has ganado 50 rupias!\n¡Voy a buscarte!',
           '¡Las 18! Pero tardaste más de\nun minuto. ¡Prueba otra vez!'),
    'fr': (f'Bienvenue en mer des Mirages,\nHylien ! Un roi, il faudrait le\nlaisser gagner. On joue à {TITLE} ?',
           'Attrape les 18 feux en une minute\nou moins. Mise 10 rubis.\nUne voile, puis 50 rubis par victoire !',
           'Prends Cucci sur la plage.\nDu septième tapis, plane vers\nle groupe de feux suivant !',
           'Il te faut 10 rubis.', 'Finis ton autre défi chronométré.',
           'Abandonner ? Tu perdras ta mise.',
           'Envolons-nous !', 'Partir.', 'Abandonner.', 'Continuer.',
           'Les 18 ! Tu gagnes 50 rubis !\nJe viens te chercher !',
           'Les 18 ! Mais tu as dépassé\nune minute. Réessaie !'),
    'it': (f'Benvenuto nel Mare dei Miraggi,\nHyliano! Un re dovrei farlo vincere.\nTi va una partita a {TITLE}?',
           'Prendi le 18 luci in un minuto\no meno. Ingresso 10 rupie.\nVinci una vela, poi 50 rupie!',
           'Prendi Cucci sulla spiaggia.\nDal settimo tappeto plana verso\nil prossimo gruppo di luci!',
           'Ti servono 10 rupie.', 'Prima finisci l’altra sfida a tempo.',
           'Vuoi ritirarti? Perderai la quota.',
           'Voliamo!', 'Esci.', 'Ritirati.', 'Continua.',
           'Tutte e 18! Hai vinto 50 rupie!\nVengo a prenderti!',
           'Tutte e 18! Ma ci hai messo più\ndi un minuto. Riprova!'),
}


def messages(language):
    import palm_island as island
    text = TEXT.get(language, TEXT['en'])
    keys = (*HOST_CARDS, '0001', '0002', '0003', '0004')
    label = rounds.TEXT.get(language, rounds.TEXT['en'])[1]
    time = rounds.time_text(label, rounds.TIMER_RESULTS)
    results = {card: time + b'\n' + line.encode() for card, line in zip(RESULT_CARDS[:2], text[-2:], strict=True)}
    results['Sail'] = time + b'\n' + island.sail_card(ib.WIND_RIG, language)
    sign = TITLE + '\n' + SIGN_TEXT.get(language, SIGN_TEXT['en'])
    return {HOST: dict(zip(keys, text[:-2], strict=True)) | {host_balloons.LABEL: host_balloons.line(language, 1)}, FINISH: results, SIGN: {'Notice': sign}}


def flag(event, name, key, value, following=None):
    return event.action(name, 'GameDataActor', 'EventTriggerSetGameDataBool',
                        {'GameDataName': key, 'Value': value, 'Index': -1}, following)


def check(event, name, key, yes, no=None):
    cases = {0: yes}
    if no is not None:
        cases[1] = no
    return event.switch(name, 'GameDataActor', 'EventQueryIsGameDataBool', cases, {'GameDataName': key, 'Index': -1})


def wallet(event, amount, following, *, prefix=''):
    from pond_prize import capped_reward

    close = event.action(prefix + 'CloseWallet', 'UISystemActor', 'EventCloseRupeeDisplay', {'IsWaitEnd': True}, following)
    wait = event.action(prefix + 'WaitForWallet', 'UISystemActor', 'EventWaitStableNumDisplay', {'IsWaitEnd': True}, close)
    change = event.action(prefix + 'ChangeRupees', 'PouchSystemActor', 'EventTriggerIncreaseRupee', {'Value': amount}, wait)
    if amount > 0:
        change = capped_reward(event, amount, change, wait)
    return event.action(prefix + 'OpenWallet', 'UISystemActor', 'EventOpenRupeeDisplay',
                        {'IsWaitEnd': True, 'IsNeedMaxNum': False, 'IsWaitOpenAnim': True, 'IsWaitChoiceBtnIn': False}, change)


def return_to_beach(event):
    import flooded_wasteland as sea

    # Fade before removing a carpet from under the player. A fresh start
    # also detaches a carried bird and restores her ordinary island home.
    load = rounds.change_scene(event, 'Return', sea.AREA, RETURN, boot=talk.event_name(sea.ARRIVE), fade_out=False)
    clear = flag(event, 'CloseCourse', ACTIVE, False, load)
    return event.action('FadeToShore', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}, clear)


def configure_host(chart, *, config, decks):
    from evfl.util import make_index
    from light_temple import wait
    from light_temple_finale import warp_player
    from light_temple_realm_story import fade

    invite, offer, instructions, short, busy, retire = chart.events
    event = travel.EventGraph(chart)
    short.data.nxt = busy.data.nxt = make_index(None)

    # Look across the glide from carpet seven to the first stone deck.
    # Finish over the right shoulder so Link doesn't obscure Cucci.
    left, right = decks[GLIDE_AFTER-1:GLIDE_AFTER+1]
    gap = [(a+b)/2 for a, b in zip(left, right, strict=True)]
    x, y, z = config['landing']
    bx, by, bz = config['cucci']
    preview = rounds.course_preview(
        event, instructions, ([x+4., left[1]+11., z-25.], gap, 60.),
        [('OverTheCarpets', [x-5., y+18., z-10.], decks[2], 56, 59.),
         ('BehindCucci', [x+2.6, y+3.65, z-5.], [bx, by+1.5, bz], 40, 55.)],
        rounds.start_round(event, None))
    # The course controller creates both the bird and the decks on
    # ACTIVE. Show them during the preview, before starting the timer.
    ready = wait(event, 'SettleCourse', 8, preview)
    ready = flag(event, 'OpenCourse', ACTIVE, True, ready)
    ready = warp_player(event, 'FaceCucci', config['landing'], math.degrees(math.atan2(bx-x, bz-z)), ready)
    ready = fade(event, 'LeaveHost', 'Out', ready)
    for i, key in enumerate((*PICKUPS, *FLIGHT_FLAGS, cucco.RACE_JOINED, EXPIRED)):
        ready = flag(event, f'Reset{i}', key, False, ready)
    funds = event.switch('EntryFee', 'PouchSystemActor', 'EventQueryHasRuppe',
                         {0: wallet(event, -FEE, ready), 1: short}, {'Value': FEE})
    rounds.choice(offer, event, {0: funds}, default=1)
    rounds.choice(retire, event, {0: rounds.stop_round(event, return_to_beach(event))},
                  labels=(3, 4), default=1, name='RetireAnswer')
    free = event.switch('OtherTimer', rounds.CLOCK, 'EventQueryMiniGameTimerIsCounting', {0: busy, 1: invite})
    chart.entry_points[0].main_event = make_index(check(event, 'InFlight', ACTIVE, retire, free))


def configure_finish(chart):
    from evfl.util import make_index

    rounds.system_speaker(chart)
    won, lost, sail = chart.events
    event = travel.EventGraph(chart)
    back = return_to_beach(event)
    lost.data.nxt = make_index(back)
    won.data.nxt = make_index(wallet(event, PRIZE, back))
    from pond_prize import compared, present

    owned = ib.UNLOCKS[ib.WIND_RIG]
    credit = flag(event, 'ClaimWind', owned, True, back)
    first = present(event, sail, ib.ITEMS[ib.WIND_RIG], 'Wind', credit)
    won = check(event, 'WindEarned', owned, won, first)

    # As in Hammer Hall, read the results after stopping the clock.
    # An exact 1:00.00 qualifies. Even a late runner can finish.
    minute, second, fraction = rounds.TIMER_RESULTS
    tie = compared(event, 'Fraction', fraction, 0, {0: won, 1: won, 2: lost})
    same = compared(event, 'Second', second, 0, {0: won, 1: tie, 2: lost})
    result = compared(event, 'Minute', minute, LIMIT // 3600, {0: won, 1: same, 2: lost})
    banner = event.action('FinishSignal', 'UISystemActor', 'EventShowFinish',
                          {'IsWaitEnd': True, 'IsNewRecords': False, 'Type': 0, 'MiniGameType': 0}, result)
    chart.entry_points[0].main_event = make_index(check(event, 'StillPlaying', ACTIVE, rounds.stop_round(event, banner)))


def compile_assets(romfs, destination, sea):
    from ainb import AINB
    import kings_second_helping_dreams as sensors

    config = sea['lantern_run']
    decks, _ = course(config, sea['water_center'][1])
    talk.compile_assets(HOST, destination, talk.message_file(HOST), HOST_CARDS,
                        interaction=talk.interaction_graph(HOST, HOST, command=IDLE),
                        configure=partial(configure_host, config=config, decks=decks))
    talk.compile_assets(FINISH, destination, talk.message_file(FINISH), RESULT_CARDS, configure=configure_finish)
    logic = sensors.map_logic(romfs, MODULE)
    ranch = AINB.from_binary((romfs / cucco_flight.RANCH).read_bytes()).as_dict()
    bird = next(n for n in ranch['Nodes'] if n['Name'] == 'ActorLogicAnimalCucco')
    logic.templates[bird['Name']] = bird
    active = logic.flag(ACTIVE)
    inactive = logic.gate(active)[1]
    # One controller owns both the rental's lifetime and native lift pulses.
    # Removing a held rental must also end its boost, without cancelling the rental.
    rented, away = logic.gate(inactive, logic.flag(cucco.FOLLOWING))
    companion = logic.controller('IslandBird', rented, away, template=bird['Name'])

    def clone(name):
        return fortress_visit.add_node(logic.graph, next(n for n in ranch['Nodes'] if n['Name'] == name))

    cucco_flight.attach_pickup(clone, companion, rented, cucco.HELD)
    logic.controller('CourseBird', active, inactive, template=bird['Name'])
    logic.controller('Audio', active, inactive)
    # Allocate the two native grids only around the rider. The same
    # player sensors that collect lanterns work at any height and in
    # either direction. A distant stop keeps a solid, visible copy.
    for name in CARPETS:
        near = sensors.threshold(logic, name + 'Near')
        live, parked = logic.gate(active, near)
        logic.controller(name, live, parked)
        logic.controller(name + 'Rest', *logic.gate(active, parked))
    for name in TIME_TILES:
        logic.controller(name, active, inactive)
    receipts = []
    for lamp, key in zip(LAMPS, PICKUPS, strict=True):
        inside = sensors.threshold(logic, lamp + 'Area')
        sensors.persist(logic, key, logic.gate(active, inside)[0])
        got = logic.flag(key)
        receipts.append(got)
        hidden, visible = logic.gate(inactive, got, either=True)
        logic.controller(lamp, visible, hidden)
    groups = [logic.gate(*receipts[i:i + 6])[0] for i in range(0, len(receipts), 6)]
    request = logic.node('ActorLogicEventRequestActor', REQUEST)
    # Only the last light can request a finish. Leaving the map cancels
    # the round in the departure flow without sending the player back here.
    fortress_visit.bind_bool(request, 'EventRequestTrigger', logic.gate(active, *groups)[0])
    logic.write(destination / Path(MODULE).name)


def course(config, water_y):
    # At the first summit, glide out to the water for a second climb.
    # Leave the crossing free of pickups so runners can choose their arc.
    decks = []
    x, y, z = config['cucci']
    for i, heading in enumerate(config['headings_deg']):
        angle = math.radians(heading)
        step = config['glide_m'] if i == GLIDE_AFTER else config['stride_m']
        x += step * math.sin(angle)
        z += step * math.cos(angle)
        if i == GLIDE_AFTER:
            y = water_y + config['sea_clearance_m']
        else:
            y += config['rise_m'] if i else config['first_rise_m']
        decks.append([round(x, 3), round(y, 3), round(z, 3)])
    if len(decks) != len(PLATFORMS):
        raise ValueError('Each platform needs one heading')
    lights = []
    for i, (x, y, z) in enumerate(decks, 1):
        lights.append(dict(position=[x, y + .95, z], deck=i))
        if i in GAPS:
            u, _, v = decks[i]
            lights.append(dict(position=[(x + u) / 2, y + 7., (z + v) / 2], after=i))
    return decks, lights


def allow_pickup_audio(graph):
    # A pickup can be below the hull or outside the view when it sounds.
    return graph.native('Common.event.root', 'OneShotSoundChangeForbidEmitIfOutsideView',
                        IsEnabled=False, IsGeneral=True, IsIgnoreLODResult=True)


def pickup_chime(graph):
    # The same non-positional pickup call as the normal rupee display.
    play = graph.native('Common.event.root', 'OneShotXLinkSearchAndEmit',
                        ELinkCall=False, SLinkCall=True, XLinkKeyName=CHIME_CUE)
    play['Parameters']['Outputs']['Pointer'][0]['Is Output'] = False
    return play


def install_chime(maps, tables, resource, raw, api):
    """Keep one UI sound listener alive from the start until the finish."""
    from light_temple_echo import actor_graph
    from light_temple_finale import write_actor

    graph = actor_graph(CHIME, api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs')))
    allow = allow_pickup_audio(graph)
    listeners = []
    for key in PICKUPS:
        play = pickup_chime(graph)
        # The receipt stays true. Park this branch after its first note.
        # The course and its listener are destroyed on exit or a restart.
        listeners.append(graph.select(graph.read(key), graph.sequence(play, graph.dummy()), graph.dummy()))
    keep = graph.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter')
    graph.root(graph.sequence(allow, graph.parallel(keep, *listeners)))

    donor = api.zstool.Sarc(raw(f'Pack/Actor/{marks.LOCATOR}.pack.zs'))
    actor = api.byml.loads(donor.read(api.fmt.actor_path(marks.LOCATOR)))
    link = f'Component/SLink/{CHIME}.engine__component__SLinkParam.bgyml'
    del actor['Components']['ELinkRef'], actor['Components']['GameLifeConditionRef']
    actor['Components']['SLinkRef'] = '?' + link
    files = {link: api.byml.dumps({'UserName': CHIME_USER})}
    resource.need(link, len(files[link]) + 8192)
    write_actor(CHIME, marks.LOCATOR, files, actor, graph.binary(), maps, tables, resource, api)
    row = next(r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == CHIME)
    row.pop('ELinkUserName', None)
    row.update(SLinkUserName=CHIME_USER, CalcRadius=700., DisplayRadius=700., LoadRadius=800.)
    row['InstanceHeapSize'] = type(row['InstanceHeapSize'])(row['InstanceHeapSize'] + 131072)


def add(config, static, dynamic, starts, start_template, original_bird, carpet, used, srts,
        maps, tables, resource, raw, scene_path, api, *, water_y):
    from farore_well import place_start
    from lake_details import make_runtime_actor, place
    from lake_talk import make_speaker
    from pond_zora import add_presence

    area, donor, key, shape = DONOR
    source = scene_path(area, 'Static')
    if not any(a['Gyaml'] == donor and a['Hash'] == key for a in api.byml.loads(raw(source))['Actors']):
        raise ValueError('Missing standing Zora host')
    decks, lights = course(config, water_y)
    brain = f'AI/{HOST}.root.ainb'
    compiled = {brain: host_balloons.stationary(HOST, IDLE, raw, api, busy=ACTIVE),
                talk.flow_path(HOST): talk.flowchart(HOST, talk.message_file(HOST), HOST_CARDS,
                                                     configure=partial(configure_host, config=config, decks=decks))}
    maps.update(make_speaker(HOST, donor, shape, IDLE, compiled, tables, resource, raw, api))
    finish = talk.flow_path(FINISH)
    maps[finish] = (talk.ASSETS / Path(finish).name).read_bytes()
    resource.need(finish, len(maps[finish]) + 65536)
    host = place(dynamic, HOST, HOST, config['host'], [0., math.pi / 2, 0.], [1.] * 3, used, srts, api)
    host.update(actor=HOST, source_scene=source, source_actor=donor, source_hash=key, collision_shape=shape)
    cucco.prepare_dune_bird(maps, tables, resource, raw, api, name=cucco.RACE_BIRD)
    bird = cucco.place_dune_bird(static, PREFIX, config, used, srts, raw, scene_path, api, name=cucco.RACE_BIRD)
    static['Actors'][-1]['Name'] = 'LanternCucci'
    refs = {'IslandBird': original_bird, 'CourseBird': bird}
    install_chime(maps, tables, resource, raw, api)
    # The stock SimulationCarpet rests .7 m above its base. Match it
    # with a thin walkable box and the same model while it is far away.
    assets, shape, _ = make_runtime_actor(
        RESTING, carpet['Gyaml'], None, tables, resource, raw, api,
        dict(calc=150., display=200., load=250.),
        slab_bounds=dict(min=[-2.5, -.08, -2.5], max=[2.5, 0., 2.5]), instance_headroom=65536)
    maps.update(assets)
    for i, (name, pos) in enumerate(zip(PLATFORMS, decks, strict=True)):
        heading = config['headings_deg'][min(i + 1, len(decks) - 1)]
        x, y, z = pos
        turn = [0., math.radians(heading), 0.]
        if name in TIME_TILES:
            # Race-only, with no song sensor or near/far actor swap. Keep
            # the carpet footprint and the walkable surface under the light.
            scale = [v / shelter.BLOCK_SIDE for v in (TILE_WIDTH, TILE_THICKNESS, TILE_WIDTH)]
            refs[name] = place(static, shelter.TIME_BLOCK, PREFIX + name, [x, y + DECK_LIFT - TILE_THICKNESS, z],
                               turn, scale, used, srts, api)
            del static['Actors'][-1]['Bakeable']
            continue
        # Include the jump arc so simulation starts before deck contact.
        sensor = name + 'Near'
        refs[sensor] = place(static, 'Area', PREFIX + sensor, [x, y - 11., z], [0.] * 3,
                             [12., 27., 12.], used, srts, api)
        del static['Actors'][-1]['Bakeable']
        for key, actor, center in ((name, carpet['Gyaml'], pos), (name + 'Rest', RESTING, [x, y + DECK_LIFT, z])):
            refs[key] = place(static, actor, PREFIX + key, center, turn,
                              [1.] * 3, used, srts, api)
            del static['Actors'][-1]['Bakeable']
    hues = tuple(marks.ACTORS)
    for i, (name, light, flag_name) in enumerate(zip(LAMPS, lights, PICKUPS, strict=True)):
        hue = hues[i % len(hues)]
        actor = marks.ACTORS[hue]
        # Glow and illumination belong to the same particle set (pl_B).
        # A map point light would survive collection and even race exit.
        item = place(static, actor, PREFIX + name, light['position'], [0.] * 3, [1.] * 3, used, srts, api)
        item.update(light, pickup=flag_name, actor=actor, hue=hue, collision_shape=None)
        refs[name] = item
        # Use the same player sensors as the Castle thresholds. A long
        # jump can cross a gap far above the visible light.
        x, y, z = light['position']
        # Straddle the visible orb and Link's feet at contact. Keep the
        # tall catch above a gap without lifting its bottom past the light.
        radius, below, height = (2.35, 1.65, 4.) if 'deck' in light else (2.15, 3.5, 14.)
        center = [x, y - below, z]
        sensor = name + 'Area'
        refs[sensor] = place(static, 'Area', PREFIX + sensor, center, [0.] * 3,
                             [radius, height, radius], used, srts, api)
        static['Actors'][-1].pop('Bakeable', None)
        item['sensor'] = refs[sensor]
    middle = [(a + b) / 2 for a, b in zip(decks[GLIDE_AFTER - 1], decks[GLIDE_AFTER], strict=True)]
    refs['Audio'] = place(static, CHIME, PREFIX + '/Audio', middle, [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1].pop('Bakeable', None)
    refs[REQUEST] = place(static, STOCK, PREFIX + REQUEST, middle,
                          [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1].pop('Bakeable', None)
    static['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(FINISH)}
    add_presence(static, MODULE, refs.items(), used, maps, resource, api)
    arrival = place_start(starts, RETURN, PREFIX + '/Beach', static, dynamic, config['landing'],
                          [0., -math.pi / 2, 0.], api, template=start_template)
    return dict(host=host, bird=bird, arrival=arrival, return_position=config['landing'], logic=MODULE,
                judge=refs[REQUEST],
                entry_rupees=FEE, first_reward=ib.ITEMS[ib.WIND_RIG], reward_rupees=PRIZE, limit_frames=LIMIT,
                audio=refs['Audio'], chime_user=CHIME_USER, chime_cue=CHIME_CUE, glide_after=GLIDE_AFTER,
                carpet_actor=carpet['Gyaml'], carpet_source_hash=carpet['Hash'],
                resting=dict(actor=RESTING, collision_shape=shape, sensors=[refs[name + 'Near'] for name in CARPETS],
                             carpets=[refs[name + 'Rest'] for name in CARPETS]),
                carpets=[refs[name] for name in CARPETS], tile_actor=shelter.TIME_BLOCK,
                time_tiles=[refs[name] for name in TIME_TILES], lights=[refs[name] for name in LAMPS])
