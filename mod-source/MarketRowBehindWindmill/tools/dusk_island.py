"""Dusk Island. Single-visit fights, passage choices and the two lighthouse locks."""
from pathlib import Path

AREA = 'LightAges_DuskIsland'
START = 'DuskCove'
SIGN = 'DuskIsland_LandingSign'
SIGN_CARDS = ('Warning', 'Tip')
WARNING = {
    'en': ('Dusk Island.\nChanged challenge with every tide.\nCome again, in case you survive.',
           'Light Arrows recommended.'),
    'de': ('Dämmerinsel.\nMit jeder Flut eine neue Prüfung.\nKomm wieder, falls du überlebst.',
           'Lichtpfeile empfohlen.'),
    'fr': ('Île du Crépuscule.\nÀ chaque marée, un nouveau défi.\nReviens si tu survis.',
           'Flèches de lumière conseillées.'),
    'es': ('Isla del Ocaso.\nCada marea trae un nuevo reto.\nVuelve si sobrevives.',
           'Se recomiendan flechas de luz.'),
    'it': ('Isola del Crepuscolo.\nA ogni marea, una nuova sfida.\nTorna, se sopravvivi.',
           'Si consigliano le frecce di luce.'),
}

RETURN = 'FromDuskIsland'
GO, BACK = TRIPS = 'MirageSea_ToDuskIsland', 'DuskIsland_ToMirageSea'
SEA_XZ = (-407., -51.)
BEACONS = tuple((SEA_XZ[0], SEA_XZ[1]+offset) for offset in (-10.,10.))
CHEST = AREA + '/Cipher'
CARRIED = 'HasDuskCipher'
ITEM = 'DuskIsland_DuskCipher'
VISITED = 'IsVisitLocation.' + AREA
# Centres follow a shallow S. The native Outset crowns meet at the
# waterline and overlap along a walkable neck between each pair.
CENTERS = ((-14., 65.), (8., 39.), (14., 5.), (-8., -21.), (-14., -55.))
TOWER = CENTERS[-1]
LAND = tuple(f'Grove{i+1}' for i in range(4))
FLIGHTS = ('Lower', 'Middle', 'Crown')
PARTIES = LAND + FLIGHTS
GATE = 'Gate'
PRIZE = 'Lantern'
# Preserve the order of every shipped record. The two former checkpoints
# and Grove5/6 are retired. Reuse one unsaved, otherwise idle bit as
# a barrier between the on-island draw and creating the first wave.
OLD_LAND = LAND + ('Grove5', 'Grove6')
SAVED = (VISITED, 'DuskIsland_GateOpened', 'DuskIsland_LanternCleared', CARRIED)
WAKES = {key: f'DuskIsland_{key}Awake' for key in FLIGHTS}
FALLEN = {key: tuple(f'DuskIsland_{key}_{i+1}Defeated' for i in range(5)) for key in (*OLD_LAND, *FLIGHTS)}
DRAWN = FALLEN['Grove5'][0]
BOX_SHUFFLE = 'Logic/MiniGame_SequentialChoiceTreasure_BoxShuffle_84ca.logic.module.ainb'
LEGACY = (*WAKES.values(), *(flag for group in FALLEN.values() for flag in group))
OPEN = 'DuskIsland_ShutterRaised'
CLEARED = 'DuskIsland_ChestRevealed'
FIRST = 'DuskIsland_FirstReward'
ASKED = 'DuskIsland_OfferedReturn'
ROLLS = {key: tuple(f'DuskIsland_{key}_{part}' for part in ('Captain', 'Partner', 'Split')) for key in LAND}
EXTRA = (OPEN, CLEARED, FIRST, *(name for group in ROLLS.values() for name in group))
# Append new transient bits after the shipped registry, never between saved entries.
MOORED = 'DuskIsland_ArrivedBySkiff'
HIGH = {key: (f'DuskIsland_{key}_ThirdHigh', f'DuskIsland_{key}_PairHigh') for key in LAND}
VISIT_FLAGS = (ASKED, MOORED, *(name for group in HIGH.values() for name in group))
# Reuse the remaining nine transient defeat bits from the two retired
# groves. For camera shots SHOWN acknowledges the cut. Only the three
# camera-free tower waves still use this flag to release their fighters.
STEPS = FALLEN['Grove5'][1]
REVEALS = {key: 'DuskIsland_Show' + key for key in (*PARTIES, PRIZE)}
SHOWN = dict(zip(REVEALS, (*FALLEN['Grove5'][2:], *FALLEN['Grove6']), strict=True))
WATER_Y = 104.35
BOMBS = 'DuskIsland_Bombs10'
REWARDS = {'Repeat': 'TBox_Rupee_Purple', 'Arrows': 'TBox_ArrowBundle_Large', 'Bombs': BOMBS}
# Five random bits still select 32 lineups per grove. Rotate the available
# species rather than reserving another five actors per species on every
# island. Indices 5..7 on the pair side are the only airborne choices.
POOLS = {
    'Grove1': (('Stalfos', 'Dekubaba', 'Dodongo', 'Dinolfos'),
               ('Tektite_Blue', 'Lizalfos', 'Gibdo', 'TorchSlug', 'ReDead', 'Bari', 'Guay_Fixed', 'Keese_Fire')),
    'Grove2': (('Tektite_Red', 'Wolfos', 'Gibdo', 'ReDead'),
               ('Stalfos', 'Dinolfos', 'Lizalfos', 'Dekubaba', 'TorchSlug', 'Bubble_Blue', 'Bari', 'Guay_Fixed')),
    'Grove3': (('Stalfos', 'Wolfos', 'Dekubaba', 'Dinolfos'),
               ('Dodongo', 'Tektite_Blue', 'Gibdo', 'ReDead', 'Tektite_Red', 'Bari', 'Bubble_Blue', 'Keese_Fire')),
    'Grove4': (('Dinolfos', 'ReDead', 'Gibdo', 'Dodongo'),
               ('Stalfos', 'Wolfos', 'Dekubaba', 'TorchSlug', 'Lizalfos', 'Bubble_Blue', 'Guay_Fixed', 'Keese_Fire')),
}


WORDS = {
    'en': ('Dusk Island', 'Dusk Cipher', 'Visit Dusk Island?', 'Return to Mirage Sea?',
           'You found the {}!', 'Hold it to the light. The holes form\na pattern. Show it to Impa at sea.'),
    'de': ('Dämmerinsel', 'Dämmerchiffre', 'Zur Dämmerinsel reisen?', 'Zurück zum Meer der Trugbilder?',
           'Du hast die {} gefunden!', 'Im Licht bilden die Löcher ein Muster.\nZeig sie Impa am Meer.'),
    'fr': ('Île du Crépuscule', 'Disque du crépuscule', 'Aller sur l’île du Crépuscule ?', 'Retourner à la mer des Mirages ?',
           'Tu as trouvé le {} !', 'À la lumière, les trous forment un motif.\nMontre-le à Impa près de la mer.'),
    'es': ('Isla del Ocaso', 'Disco del ocaso', '¿Ir a la Isla del Ocaso?', '¿Volver al Mar de los Espejismos?',
           '¡Has hallado el {}!', 'Los agujeros forman un dibujo a la luz.\nEnséñaselo a Impa junto al mar.'),
    'it': ('Isola del Crepuscolo', 'Disco del crepuscolo', 'Vuoi andare sull’Isola del Crepuscolo?', 'Tornare al Mare dei Miraggi?',
           'Hai trovato il {}!', 'Alla luce i fori formano un disegno.\nMostralo a Impa al mare.'),
}


def chest_id(label='Cipher'):
    from windmill_elevator import fresh_id
    return int(fresh_id(AREA + '/' + label, set()))


def supply_ids():
    return tuple(chest_id(label) for label in REWARDS)


def attempt():
    from carpenter_flags import CHEST_OPEN
    return (DRAWN, STEPS, *SHOWN.values(), *WAKES.values(), *(name for group in PARTIES for name in FALLEN[group]),
            *EXTRA, *(f'{CHEST_OPEN}.{key}' for key in supply_ids()), *VISIT_FLAGS)


def draw(key):
    return (*ROLLS[key], *HIGH[key])


def grove_choices(logic, key):
    """Cap flying pairs at two per crossing, using only the visit's original draw."""
    bits = [logic.flag(name) for name in draw(key)]
    earlier = LAND[:LAND.index(key)]
    if len(earlier) >= 2:
        # A previous pair rolled a flyer iff its high bit and at least one
        # low bit are set. Count raw rolls because only the first two win.
        air = []
        for previous in earlier:
            _, low, middle, _, high = draw(previous)
            nonzero = logic.gate(logic.flag(low), logic.flag(middle), either=True)[0]
            air.append(logic.gate(logic.flag(high), nonzero)[0])
        full = logic.gate(air[0], air[1])[0]
        if len(air) == 3:
            another = logic.gate(air[0], air[1], either=True)[0]
            full = logic.gate(full, logic.gate(another, air[2])[0], either=True)[0]
        # Map 5/6/7 to grounded variants 1/2/3. Keep variant 4 intact.
        low_set = logic.gate(bits[1], bits[2], either=True)[0]
        allowed = logic.gate(full, low_set)[1]
        bits[4] = logic.gate(bits[4], allowed)[0]
    return [(logic.gate(bit, bit)[1], bit) for bit in bits]


def lineup(key):
    for slot in range(5):
        side = int(slot >= 3)
        for variant, kind in enumerate(POOLS[key][side]):
            yield f'Guard{slot}_{side}_{variant}', slot, side, variant, kind


def words(language):
    return WORDS.get(language, WORDS['en'])


def labels(language):
    from character_dialogue import colored_text
    _, name, _, _, line, hint = words(language)
    message = line.encode().replace(b'{}', colored_text(name, 3))
    return {ITEM+'_Name': name, ITEM+'_Caption': hint, ITEM+'_GetMessage': message, ITEM+'_GetCaption': hint}


def messages(language, yes, no):
    import character_talk as talk
    pages = {flow: {'Ask': prompt, '0001': talk.choice_period(yes), '0002': talk.choice_period(no)}
            for flow, prompt in zip(TRIPS, words(language)[2:4], strict=True)}
    pages[SIGN] = dict(zip(SIGN_CARDS, WARNING.get(language, WARNING['en']), strict=True))
    return pages


def module(key):
    return f'Logic/{key if key in TRIPS else "DuskIsland_" + key}.logic.module.ainb'


def paired_gate():
    """Give the second leaf the same create and delete signals as the first."""
    from ainb import AINB
    import character_talk
    from fortress_visit import add_node

    template = character_talk.ASSETS / Path(module(GATE)).name
    graph = AINB.from_binary(template.read_bytes()).as_dict()
    seal, = (n for n in graph['Nodes'] if n['Name'] == 'ActorLogicSimpleActor'
             and n['Properties']['String'][0]['Default Value'] == 'Seal')
    second = add_node(graph, seal)
    second['Properties']['String'][0]['Default Value'] = 'SealRight'
    data = AINB.from_dict(dict(graph, Blackboard=graph['Blackboard'] or {'F32': []})).to_binary()
    if AINB.from_binary(data).to_binary() != data:
        raise ValueError('Dusk gate failed to round-trip')
    return data


def sunset(event, following):
    return event.action('SetSunset', 'EventWorldManagerController', 'EventTrigger_SetTime',
                        {'TimeHour': 19, 'TimeMin': 0}, following)


# The first bearing is relative to the arriving player, measured from the
# grove centre back towards the jetty or the previous island. Each row gives
# a fixed vertical FOV and a rising arc through the palms. Keys are
# (bearing offset, horizontal radius, height above grass, down tilt, frames).
# Keep the longer hold after the move so the group can be read at a glance.
GROVE_ARCS = (
    (55., (
        (-14, 18., 6.6, 16, 0), (-12, 16.9, 9., 21, 20),
        (-9, 15.4, 11.35, 26, 17), (-2, 14.2, 12.6, 31, 16),
        (5, 13.2, 13.6, 36, 14), (13, 12.6, 14.3, 40, 13),
        (21, 12.3, 14.8, 44, 13), (29, 12.4, 15., 46, 15),
    )),
    (61., (
        (9, 18., 6.2, 21, 0), (7, 16.5, 7.6, 29, 16),
        (3, 15., 9., 37, 13), (-3, 13.5, 10.4, 44, 13),
        (-11, 12.2, 11.6, 49, 13), (-21, 11.3, 12.7, 52, 13),
        (-32, 10.9, 13.6, 54, 12), (-43, 11.2, 14.2, 55, 12),
        (-53, 12., 14.6, 55, 16),
    )),
    (65., (
        (-5, 17., 6.3, 21, 0), (-4, 15., 7.8, 30, 16),
        (-1, 13.3, 9.2, 40, 13), (5, 11.8, 10.6, 49.5, 13),
        (14, 10.7, 11.9, 56.5, 13), (25, 10.3, 13., 58, 13),
        (37, 10.5, 13.9, 57, 12), (49, 11., 14.5, 54.5, 12),
        (59, 12., 14.9, 52, 16),
    )),
    (64., (
        (4, 17., 6.2, 22, 0), (5, 15.2, 7.8, 31, 15),
        (6, 13.4, 9.5, 41, 12), (10, 11.7, 11.2, 50.5, 12),
        (17, 10.5, 12.7, 56.5, 11), (28, 10.1, 13.9, 58, 11),
        (40, 10.4, 14.7, 58, 11), (51, 11., 15.1, 57, 11),
        (61, 12., 15.3, 55, 11), (69, 13.2, 15.4, 52, 14),
    )),
)


def grove_arc(index, y):
    import math

    x, z = CENTERS[index]
    # The jetty runs straight south from the first clearing.
    entrance = 0.
    if index:
        u, v = CENTERS[index - 1]
        entrance = math.atan2(u - x, v - z)
    fov, keys = GROVE_ARCS[index]
    for turn, radius, height, tilt, frames in keys:
        angle = entrance + math.radians(turn)
        # Aim through a plane at chest height. Bias the framing toward the
        # nearest fighter as the camera rises past the outer ring.
        def point(r, h):
            return [x + r * math.sin(angle), y + h, z + r * math.cos(angle)]

        look = radius - (height - 1.) / math.tan(math.radians(tilt))
        yield point(radius, height), point(look, 1.), fov, frames


def configure_reveal(chart, *, key):
    """The map has already assembled the cast before requesting a shot."""
    from evfl.util import make_index
    import dusk_masonry as stone
    from light_temple import set_flag, wait
    from light_temple_realm import camera_params
    from waystone_travel import EventGraph

    chart.events.clear()
    event = EventGraph(chart)
    if key in FLIGHTS:
        # Keep the spiral under player control, including its jumping gaps.
        start = sunset(event, set_flag(event, 'StartFlight', SHOWN[key], True))
    else:
        def shot(name, eye, aim, fov, frames, following, **movement):
            params = camera_params('', eye, aim, frames, fov)
            params.update(PosVectorSetType=0, AtVectorSetType=0, CameraCollisionMode=0,
                          EnableCameraAlpha=False, **movement)
            return event.action(name, 'EventCamera', 'EventMoveToTargetPosCamera', params, following)

        # Do not request a fast traversal during a shot. The loading
        # screen interrupts the camera, and creation can wait for gameplay.
        end = event.action('Restore', 'EventCamera', 'EventMoveCameraToSavePoint',
                           {'IsWaitEnd': True, 'MoveFrame': 0, 'CollisionInterpolateSkip': True,
                            'ReviseMode': 0, 'IsRestoreDoF': True})
        y = WATER_Y + stone.BASE
        if key == PRIZE:
            x,z = TOWER
            y += stone.DECK
            # From north of the lighthouse, follow the string of groves
            # back to the lantern. Stay above the parapet on the descent.
            deck = shot('Lantern', [x-3.8,y+5.9,z-7.9], [x,y+.6,z-1.25], 46., 96,
                        wait(event, 'Treasure', 88, end))
            tower = shot('OverTheParapet', [x-13.,y+23.,z-20.], [x+3.,y-2.,z+10.], 54., 96, deck)
            focus = shot('TowerAndIslands', [x-26.,y+38.,z-34.], [x+8.,y-11.,z+33.],
                         56., 0, wait(event, 'Vista', 14, tower))
        else:
            arrival, *arc = grove_arc(LAND.index(key), y)
            focus = wait(event, 'SeeGuards', 42, end)
            # Camera.event.root applies an ease at both ends by default.
            # Ease only into the first move and out of the last, with
            # unit-slope tangents where the legs meet. Never pause mid-arc.
            for j in reversed(range(len(arc))):
                first, last = j == 0, j == len(arc) - 1
                focus = shot(f'Circle{j+1}', *arc[j], focus,
                             IsLinearMove=not (first or last),
                             StartAccelerateRate=0. if first else 1./3.,
                             EndRecelerateRate=0. if last else 1./3.)
            focus = shot('Entrance', *arrival, wait(event, 'Establish', 6, focus))
        start = event.action('Save', 'EventCamera', 'EventTriggerCameraSavePoint', {},
                             sunset(event, set_flag(event, 'Acknowledge', SHOWN[key], True, focus)))
    chart.entry_points[0].main_event = make_index(start)
    chart.actors.pop(0)


def bomb_bundle(tables, files, registry, resource, raw, api):
    """Use a get-item presentation with the shop's ten-bomb quantity."""
    from carpenter_prototype import POUCH_ACTOR_INFO
    from encounters import clone_pack

    def edit(source, components, param, private):
        def ten(pouch):
            if pouch['BundleActorNum'] != 5 or '/Item_Bomb.' not in pouch['BundleActor']:
                raise ValueError('Unexpected get-item bomb supply')
            pouch.update(BundleActorNum=10, BundleIsUseUniqueName=False)
        components['PouchContentRef'] = '?' + param(components['PouchContentRef'][1:], ten)

    # Keep the original ActorName, Item_GetDemo and model binding, as the
    # native TBox arrow bundle does. Only the private item gives ten.
    donor = 'Item_BombBundle_Small'
    path, data = clone_pack(donor, resource, tables, raw, api, edit, name=BOMBS)
    files[path] = data
    rows = api.byml.loads(registry)
    row, = (r for r in rows if r['__RowId'] == donor)
    rows.append(dict(row, __RowId=BOMBS, BundleActorNum=10))
    result = api.byml.dumps(sorted(rows, key=lambda r: r['__RowId']))
    resource.need(POUCH_ACTOR_INFO, resource.get(POUCH_ACTOR_INFO) + len(result) - len(registry))
    return result


def configure_trip(chart):
    import character_talk as talk
    import flooded_wasteland as sea
    import island_boat
    import lake_cucco_companion
    import pond_round
    import shelter_replay
    from waystone_travel import EventGraph
    event = EventGraph(chart)
    card, = chart.events
    lake_cucco_companion.anonymous(chart)
    # A swimmer has no NPC event starter. Use the same system speaker as
    # the song's warp confirmation, including the native Cancel choice.
    card.data.actor, card.data.actor_action = event.command('SystemTextNPC', talk.ACTION, 'actions')
    chart.actors.pop(0)
    outbound = chart.name == GO
    area, start = (AREA, START) if outbound else (sea.AREA, RETURN)
    trip = pond_round.change_scene(event, 'Cross', area, start, boot=talk.event_name(sea.ARRIVE))
    if outbound:
        # Land on the beach. Never carry the moving-deck state into a map
        # without the skiff or change anything when the player declines.
        import kings_second_helping as q
        # Clear the draw along with the wave counters. Randomness is
        # sampled after loading, never carried across the scene change.
        reset = dict.fromkeys((island_boat.RIDING, island_boat.LAUNCHED, *attempt()), False)
        del reset[MOORED]
        land = shelter_replay.ensure_flags(event, 'Land', reset, sunset(event, trip))
        trip = q.flag(event, 'Sailing', island_boat.RIDING,
                      q.set_flag(event, 'TieUp', MOORED, land),
                      q.set_flag(event, 'Swam', MOORED, land, value=False))
    pond_round.choice(card, event, {0: trip}, default=1)
    if not outbound:
        from evfl.util import make_index
        import carpenter_flags
        import kings_second_helping as q
        # The beach uses this same question. Declining there before the
        # reward must leave the summit offer available.
        ack = q.set_flag(event, 'OfferedReturn', ASKED, card)
        first = q.flag(event, 'ReceivedCipher', CARRIED, ack, card)
        repeat = q.flag(event, 'ReceivedRupees', f'{carpenter_flags.CHEST_OPEN}.{chest_id("Repeat")}', ack, card)
        reward = q.flag(event, 'FirstVisitReward', FIRST, first, repeat)
        chart.entry_points[0].main_event = make_index(q.flag(event, 'LanternCleared', CLEARED, reward, card))


def compile_assets(romfs, destination):
    from ainb import AINB
    import character_talk as talk
    import dusk_masonry as stone
    import dusk_shore
    import kings_second_helping_dreams as sensors
    from fortress_visit import bind_bool
    from light_temple_encounters import STALFOS_LOGIC
    from light_temple_puzzle import SHORT_CUE_DONOR
    import sky_course

    def graph(key):
        return sensors.map_logic(romfs, module(key), STALFOS_LOGIC)

    def store(key):
        logic.write(destination / Path(module(key)).name)

    def save(name, signal):
        writer = logic.node('TriggerGameDataSetBoolTrue')
        writer['Parameters']['Inputs']['String'][0]['Default Value'] = name
        bind_bool(writer, 'IsDrive', signal)

    def all_dead(groups):
        # Keep each native multi-input gate within four inputs.
        bits = [logic.flag(name) for key in groups for name in FALLEN[key]]
        while len(bits) > 4:
            bits = [logic.gate(*bits[i:i+4])[0] if len(bits[i:i+4])>1 else bits[i]
                    for i in range(0,len(bits),4)]
        return logic.gate(*bits)

    def template(path, name):
        nodes = AINB.from_binary((romfs / path).read_bytes()).as_dict()['Nodes']
        logic.templates[name] = next(n for n in nodes if n['Name']==name)

    def coin(drive):
        # The same two-way draw as the Castle Town chest game.
        roll = logic.node('TriggerGeneralCreateRandomF32')
        bind_bool(roll, 'IsDrive', drive)
        compare = logic.node('OperateCompareF32')
        a, b = compare['Parameters']['Inputs']['Float']
        if b['Default Value'] != .5 or b['Node Index'] != -1:
            raise ValueError('Unexpected Castle Town chest shuffle threshold')
        a.update({'Node Index': roll['Node Index'], 'Output Index': 0, 'Flags': []})
        compare['Queries'] = [roll['Node Index']]
        compare['Plugs']['Generic'] = [{'Node Index': roll['Node Index'], 'Name': 'F32_A'}]
        return logic.output(compare, 'A_Smaller')

    def chime(signal):
        template(SHORT_CUE_DONOR, 'TriggerGeneralStartReadRiddle')
        bind_bool(logic.node('TriggerGeneralStartReadRiddle'), 'IsDrive', signal)

    def request_reveal(shown, eligible):
        # A busy item or travel event may delay the shot. Hold the
        # request until the event acknowledges this specific wave.
        request = logic.node('ActorLogicEventRequestActor', 'Reveal')
        bind_bool(request, 'EventRequestTrigger', logic.gate(eligible, logic.gate(shown)[1])[0])

    def any_signal(signals):
        # The two partner slots each have eight possible variants.
        # Native multi-input operators take at most four sources.
        if len(signals) > 4:
            signals = [logic.gate(*signals[k:k+4], either=True)[0] for k in (0, 4)]
        return logic.gate(*signals, either=True)[0]

    def show_when_ready(key, present, frames):
        # Check both ends of the delay. A cleared wave must not get a late
        # cut, and a slow load must never time out into an empty shot.
        settled = logic.gate(present, logic.delay(present, frames))[0]
        request_reveal(logic.flag(SHOWN[key]), settled)

    from functools import partial
    for key, name in REVEALS.items():
        talk.compile_assets(name, destination, talk.message_file(name), ('Unused',),
                            configure=partial(configure_reveal, key=key))

    import lake_cucco_companion as cucco
    dusk_shore.compile_breaker(romfs, destination)
    cucco.compile_check(SIGN, SIGN, SIGN_CARDS, cucco.anonymous, destination)
    for key in TRIPS:
        talk.compile_assets(key, destination, talk.message_file(key), ('Ask',), configure=configure_trip)
        logic = graph(key)
        inside = sensors.threshold(logic, 'Passage')
        if key == GO:
            race = logic.flag(sky_course.ACTIVE)
            inside = logic.gate(inside, logic.gate(race, race)[1])[0]
        pulse = logic.node('OperateANDPulse')
        bind_bool(pulse, 'BoolMulti', inside)
        request = logic.node('ActorLogicEventRequestActor', 'Ask')
        bind_bool(request, 'EventRequestTrigger', logic.output(pulse, 'True'))
        store(key)

    for key in PARTIES:
        logic = graph(key)
        flying = key in FLIGHTS
        stage = logic.flag(CLEARED if flying else OPEN)
        running = logic.gate(stage, stage)[1]
        if flying:
            # Latch each landing during this visit. Returning downstairs
            # during the fight or passing a landing early can't skip a wave.
            i = FLIGHTS.index(key)
            cleared = logic.flag(OPEN) if i == 0 else all_dead((FLIGHTS[i-1],))[0]
            high = sensors.threshold(logic, 'Landing')
            awake = logic.flag(WAKES[key])
            save(WAKES[key], logic.gate(high, running, logic.flag(OPEN), logic.gate(awake, awake)[1])[0])
            running = logic.gate(running, awake, cleared)[0]
            flight = list(stone.flight(i))
            mix = logic.flag(ROLLS[LAND[i]][2])
            patterns = (logic.gate(mix, mix)[1], mix)

        def enemy(binding, condition, kind=None):
            # Match the additional native controllers. In particular Bari
            # has no IsBattle pins and ReDead has a delayed death output.
            node = {'ReDead': 'ActorLogicEnemyReDead', 'Bari': 'ActorLogicSimpleActor'}
            fighter = logic.node(node.get(kind, 'ActorLogicSimpleEnemy'), binding)
            bind_bool(fighter, 'Logic_Create', condition)
            return fighter

        if not flying:
            template('Logic/BottomOfTheWell_Level_Room_03Prefab_c5fb.logic.module.ainb', 'ActorLogicEnemyReDead')
            drawn = logic.flag(DRAWN)
            if key == LAND[0]:
                # Castle Town holds IsShuffle during Ready and reads the
                # comparator separately. Don't drive, read and commit all
                # twenty draws in the same map-load frame. Begin on the
                # player's first approach and sample one grove at a time.
                template(BOX_SHUFFLE, 'TriggerGeneralCreateRandomF32')
                template(BOX_SHUFFLE, 'OperateCompareF32')
                entered = logic.flag(STEPS)
                save(STEPS, logic.gate(sensors.threshold(logic, 'Beach'), logic.gate(entered)[1])[0])
                pending = logic.gate(entered, logic.gate(drawn)[1])[0]
                for i, group in enumerate(LAND):
                    drive = logic.delay(pending, 1 + 3*i)
                    read = logic.delay(drive, 2)
                    # Only the first settled frame may set the five bits.
                    sample = logic.gate(read, logic.gate(logic.delay(read, 1))[1], pending)[0]
                    for name in draw(group):
                        save(name, logic.gate(sample, coin(drive))[0])
                save(DRAWN, logic.gate(pending, logic.delay(read, 2))[0])
            running = logic.gate(running, drawn)[0]
            index = LAND.index(key)
            if index:
                running = logic.gate(running, all_dead((LAND[index-1],))[0])[0]
            else:
                running = logic.gate(running, entered)[0]
            choices = grove_choices(logic, key)
            present = []
        else:
            shown = logic.flag(SHOWN[key])
            request_reveal(shown, running)
            running = logic.gate(running, shown)[0]
        for i, flag in enumerate(FALLEN[key]):
            dead = logic.flag(flag)
            pending = logic.gate(running, logic.gate(dead, dead)[1])[0]
            if flying:
                outcomes = []
                for name, slot, variant, _ in flight:
                    if slot==i:
                        active = pending if variant is None else logic.gate(pending, patterns[variant])[0]
                        fighter = enemy(name, active)
                        outcomes.append(logic.gate(active, logic.output(fighter, 'Dead'))[0])
                save(flag, outcomes[0] if len(outcomes)==1 else logic.gate(*outcomes, either=True)[0])
                continue
            # One bit per physical position, regardless of which variant
            # won the roll. An unselected enemy cannot supply death credit.
            outcomes = []
            alive = []
            for name, slot, side, variant, kind in lineup(key):
                if slot != i:
                    continue
                # Start every selected fighter in gameplay. Enemies created
                # during a main event can remain hidden until it ends.
                indices = (0,3) if side == 0 else (1,2,4)
                selected = [choices[b][(variant >> bit) & 1] for bit,b in enumerate(indices)]
                enabled = logic.gate(pending, *selected)[0]
                fighter = enemy(name, enabled, kind)
                defeated = logic.output(fighter, 'Dead')
                if kind == 'ReDead':
                    # The stock Hiding Hole counts a fallen ReDead even
                    # during the interval when its companions mourn it.
                    defeated = logic.gate(defeated, logic.output(fighter, 'IsDeadNotDelay'), either=True)[0]
                outcomes.append(logic.gate(enabled, defeated)[0])
                alive.append(logic.gate(enabled, logic.output(fighter, 'Logic_Alive'))[0])
            save(flag, any_signal(outcomes))
            present.append(any_signal(alive))
        if not flying:
            # Account for the native Stalfos 8 + 10 frame entrance. Only
            # the cut waits. The fight and defeat counter are independent.
            assembled = logic.gate(logic.gate(*present[:4])[0], present[4])[0]
            show_when_ready(key, assembled, 24)
        store(key)

    def finish(name, pending, groups, *extra):
        # Sample the sentry latch even while the other guards are alive.
        complete = logic.gate(pending, *extra, all_dead(groups)[0])[0]
        save(name, complete)
        chime(complete)

    logic = graph(GATE)
    clear = logic.flag(OPEN)
    blocked = logic.gate(clear)[1]
    logic.controller('Seal', blocked, clear)

    # Roll the two hills together during map initialization, while the
    # crossing fades in. Keep these decisions local to this scene. The
    # approach, the enemy shuffle and the gate opening cannot change them.
    from stone_passage import BREAK_LOGIC
    template(BOX_SHUFFLE, 'TriggerGeneralCreateRandomF32')
    template(BOX_SHUFFLE, 'OperateCompareF32')
    template(BREAK_LOGIC, 'OperateORFixInputTrue')
    loaded = logic.gate(clear, blocked, either=True)[0]
    settled = logic.delay(loaded, 3)
    sample = logic.gate(settled, logic.gate(logic.delay(settled, 1))[1])[0]
    ready = logic.delay(settled, 2)
    heights = {}
    for first, second in ((LAND[0], LAND[1]), (LAND[2], LAND[3])):
        latch = logic.node('OperateORFixInputTrue')
        bind_bool(latch, 'BoolMulti', logic.gate(sample, coin(logic.gate(ready)[1]))[0])
        high, low = logic.output(latch, 'True'), logic.output(latch, 'False')
        left, right = logic.gate(ready, low)[0], logic.gate(ready, high)[0]
        logic.controller(first+'Hill', left, right)
        logic.controller(second+'Hill', right, left)
        heights[first] = (right, left)
        heights[second] = (left, right)

    # Each centre has one terrain-dependent socket. Use a single choice
    # for hill, flame and sentry so a change of height never leaves a
    # floating actor or a second collider inside the mound.
    template('Logic/ForestTemple_Level_Room_14_Prefab_f8c5.logic.module.ainb', 'ActorLogicBurnControlActor')
    drawn = logic.flag(DRAWN)
    sentry_deaths = []
    for i, key in enumerate(LAND):
        previous = all_dead((LAND[i-1],))[0] if i else logic.flag(STEPS)
        start = logic.gate(drawn, previous)[0]
        final = key == LAND[-1]
        for suffix, ground in zip(('Flat', 'High'), heights[key], strict=True):
            if final:
                active = logic.gate(ground, start, blocked)[0]
                sentry = logic.node('ActorLogicSimpleActor', 'Beamos'+suffix)
                bind_bool(sentry, 'Logic_Create', active)
                bind_bool(sentry, 'Logic_Delete', clear)
                sentry_deaths.append(logic.gate(active, logic.output(sentry, 'Dead'))[0])
            visible = logic.gate(ground, clear)[0] if final else ground
            lamp = logic.controller(key+'Torch'+suffix, visible, logic.gate(visible)[1],
                                    template='ActorLogicBurnControlActor')
            bind_bool(lamp, 'Burn', clear if final else start)
            # Forest Temple's forced Burn input keeps a dormant torch dark
            # until its wave, even if the player shoots a fire arrow.
            force, = (p for p in lamp['Parameters']['Inputs']['Bool'] if p['Name']=='ForceControl')
            if not force['Default Value']:
                raise ValueError('Expected a logic-controlled torch')
    # The Beamos may fall before any of the roving guards. Keep its defeat
    # for this visit only, without adding or reordering GameData records.
    fallen = logic.node('OperateORFixInputTrue')
    bind_bool(fallen, 'BoolMulti', logic.gate(*sentry_deaths, either=True)[0])
    finish(OPEN, blocked, LAND, logic.output(fallen, 'True'))
    store(GATE)
    logic = graph(PRIZE)
    # The actual reward and both supplies must be present on the deck
    # before the camera starts. Opening a chest never depends on the shot.
    ready = logic.flag(CLEARED)
    finish(CLEARED, logic.gate(ready, ready)[1], FLIGHTS)
    template('Logic/IceCavern_Level_Room_07_Prefab_fcb8.logic.module.ainb', 'ActorLogicTreasureBox')
    # Latch the original reward before it can open. Obtaining the
    # Cipher must not replace the first chest with a second one mid-visit.
    has = logic.flag(CARRIED)
    first = logic.flag(FIRST)
    save(FIRST, logic.gate(ready, logic.gate(has, has)[1], logic.gate(first, first)[1])[0])
    repeat = logic.gate(ready, has, logic.gate(first, first)[1])[0]

    def treasure(binding, visible):
        chest = logic.node('ActorLogicTreasureBox', binding)
        bind_bool(chest, 'Logic_Create', visible)
        bind_bool(chest, 'Unlock', visible)
        opened = logic.gate(visible, logic.output(chest, 'OpenState'))[0]
        present = logic.gate(visible, logic.output(chest, 'Logic_Alive'))[0]
        return opened, present

    found, cipher = treasure('Cipher', logic.gate(ready, first)[0])
    save(CARRIED, found)
    paid, coins = treasure('Repeat', repeat)
    # Only the centre chest offers the return. Keep the request live until
    # the prompt actually starts, even if the item-get scene is still busy.
    collected = logic.gate(logic.gate(found, has)[0], paid, either=True)[0]
    asked = logic.flag(ASKED)
    ask = logic.gate(logic.delay(collected, 18), logic.gate(asked)[1])[0]
    request = logic.node('ActorLogicEventRequestActor', 'Return')
    bind_bool(request, 'EventRequestTrigger', ask)
    _, arrows = treasure('Arrows', ready)
    _, bombs = treasure('Bombs', ready)
    centre = logic.gate(cipher, coins, either=True)[0]
    deck = logic.gate(centre, arrows, bombs, logic.gate(collected)[1])[0]
    show_when_ready(PRIZE, deck, 12)
    store(PRIZE)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--romfs', type=Path, required=True)
    compile_assets(parser.parse_args().romfs, Path(__file__).with_name('assets'))
