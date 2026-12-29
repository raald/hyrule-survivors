"""The western headland, a one-time island deed and a private grassy island."""
import math
import field_scenes
from itertools import combinations
from pathlib import Path

import character_dialogue as dialogue
import character_talk as talk
import island_barrels
import island_boat
import island_flowers
import island_garden
import island_hut
import island_crest

SOUND_SCENE = 'ZoraFountain_Child'
AREA = 'LightAges_PalmIsland'
VISITED = 'IsVisitLocation.' + AREA
START = 'PalmBeach'
RETURN = 'FromPalmIsland'
WELCOME = 'MirageSea_IslandWelcome'
SUNSET = 'PalmIsland_FirstLandfall'
SELLER = 'MirageSea_IslandSeller'
BOAT = 'MirageSea_IslandBoat'
HOME_BOAT = 'PalmIsland_ReturnBoat'
BED = 'PalmIsland_Bed'
RACK = 'PalmIsland_SailRack'
RIGHT_RACK = 'PalmIsland_CatRack'
RACKS = {RACK: island_boat.LEFT, RIGHT_RACK: island_boat.RIGHT}
SAIL_CHEST = 'DesertProvince_TwilightChest'
HILL = 'PalmIsland_Hill'
DEED = 'MirageSea_IslandDeed'
OWNED = 'MirageSea_OwnPalmIsland'
PRICE = island_crest.PRICE
SKIFFS = (island_boat.skiff_name(BOAT), island_boat.skiff_name(HOME_BOAT))
CHECKS = (BOAT, HOME_BOAT, BED, *SKIFFS, *RACKS)
HILL_SOURCE = 'Land_LakeHrl_Island_B_01'
HILL_HASH = 11047021134779933265
HILL_PLAYER = 8246620832798888846
BLUE = 'PalmIsland_BlueRupee'
BLUE_HASH = 5620885265123329978
VIOLET = 'System/GameGraphics/LocationalLightPointSetting/IslandViolet.game__gfx__LocationalLightPointSetting.bgyml'

TITLE = 'Outset Islet'
TEXT = {
    'en': (TITLE, TITLE + ' Deed',
           'Tall palms, soft grass, and the\nwhole sea to yourself. Buy my\nisland for 640 rupees?',
           'Buy the island.', 'No, thanks.',
           'A little short! Come back when\nyou have 640 rupees.',
           'I built your hut from driftwood!\nCheck the sailboat sign up north.\nHop aboard by the pier to come back.',
           'Ask the red Zora about this boat.',
           'Yes.', 'Not yet.'),
    'de': (TITLE, 'Inselurkunde',
           'Hohe Palmen, weiches Gras und das\nMeer ganz für dich. Kaufst du meine\nInsel für 640 Rubine?',
           'Insel kaufen.', 'Nein, danke.',
           'Das reicht noch nicht. Komm mit\n640 Rubinen wieder.',
           'Die Hütte ist aus Strandgut! Prüfe\ndas Bootsschild im Norden. Zurück\ngeht’s vom Boot am Steg.',
           'Frag den roten Zora nach dem Boot.',
           'Ja.', 'Noch nicht.'),
    'es': (TITLE, 'Escritura de la isla',
           'Palmeras, hierba verde y el mar\npara ti. ¿Me compras la isla por\n640 rupias?',
           'Comprar la isla.', 'No, gracias.',
           'Te faltan rupias. Vuelve cuando\ntengas 640.',
           'Hice tu cabaña con restos del mar.\nMira el cartel del velero al norte.\nVuelve en la barca del muelle.',
           'Pregunta al zora rojo por la barca.',
           'Sí.', 'Aún no.'),
    'it': (TITLE, 'Atto di proprietà',
           'Palme, erba soffice e il mare\ntutto per te. Vuoi comprare la mia\nisola per 640 rupie?',
           'Compra l’isola.', 'No, grazie.',
           'Non bastano. Torna quando\navrai 640 rupie.',
           'Ho usato dei relitti per la capanna!\nGuarda il cartello a vela a nord.\nPer tornare, sali su quella al molo.',
           'Chiedi della barca allo Zora rosso.',
           'Sì.', 'Non ancora.'),
    'fr': (TITLE, 'Titre de propriété',
           'Des palmiers, de l’herbe tendre et la\nmer pour toi. Tu achètes mon île\npour 640 rubis ?',
           'Acheter l’île.', 'Non merci.',
           'Il te manque des rubis. Reviens\nquand tu en auras 640.',
           'Ta cabane est en bois flotté !\nVois le panneau au voilier au nord.\nPour rentrer, monte à bord au quai.',
           'Parle de la barque au Zora rouge.',
           'Oui.', 'Pas encore.'),
}
REST = {
    'en': 'Rest here and refill your hearts?',
    'de': 'Ausruhen und deine Herzen auffüllen?',
    'es': '¿Descansar y recuperar corazones?',
    'it': 'Vuoi riposare e recuperare i cuori?',
    'fr': 'Te reposer et récupérer tes cœurs ?',
}


def title(language):
    return TEXT.get(language, TEXT['en'])[0]


def deed_labels(language):
    island, deed = TEXT.get(language, TEXT['en'])[:2]
    cards = {
        'en': ('You got the {}!', 'The island is yours.'),
        'de': ('Du hast die {} erhalten!', 'Die Insel gehört dir.'),
        'es': ('¡Recibiste la {}!', 'La isla es tuya.'),
        'it': ('Hai ricevuto l’{}!', 'L’isola è tua.'),
        'fr': ('Tu as reçu le {} !', 'L’île est à toi.'),
    }
    line, caption = cards.get(language, cards['en'])
    message = line.encode().replace(b'{}', dialogue.colored_text(deed, 3))
    return {f'{DEED}_{key}': value for key, value in (
        ('Name', deed), ('Caption', island), ('GetMessage', message), ('GetCaption', caption))}


SKIFF_TEXT = {
    'en': ('I’ve got a boat for rent and\nan island for sale. A rental is\n5 rupees for this visit.',
           'Rent boat.', 'Buy island.', 'Cancel.', 'You’ll need 5 rupees to rent it.',
           'It’s yours until you leave the sea!\nCheck the sailboat sign just\nup the beach to the north.',
           'You’ve already got the boat for\nthis visit. Want your own island?',
           'What would you like to do?', 'Ride the boat.', 'Visit my island.', 'Return to Mirage Sea.',
           'Stop here.', 'Face the way you want to go.\nCheck again to stop. Watch out\nfor shallow water!'),
    'de': ('Boot mieten oder Insel kaufen?\nDie Miete kostet 5 Rubine für\ndiesen Besuch.',
           'Boot mieten.', 'Insel kaufen.', 'Abbrechen.', 'Du brauchst 5 Rubine für die Miete.',
           'Das Boot gehört dir, bis du das\nMeer verlässt! Prüfe das Schild mit\ndem Segelboot am Nordstrand.',
           'Du hast das Boot schon gemietet.\nWillst du deine eigene Insel?',
           'Was möchtest du tun?', 'Boot fahren.', 'Zu meiner Insel.', 'Zurück zum Meer.', 'Hier anhalten.',
           'Schau in die gewünschte Richtung.\nPrüfe das Boot, um anzuhalten.\nMeide flaches Wasser!'),
    'fr': ('Je loue une barque et je vends\nune île. La location coûte 5 rubis\npour cette visite.',
           'Louer la barque.', 'Acheter l’île.', 'Annuler.', 'Il faut 5 rubis pour la louer.',
           'À toi la barque pour cette visite !\nExamine le panneau au voilier\nau nord de la plage.',
           'Tu as déjà loué la barque.\nVeux-tu ta propre île ?',
           'Que veux-tu faire ?', 'Naviguer.', 'Aller sur mon île.', 'Revenir en mer.', 'S’arrêter ici.',
           'Regarde où tu veux aller. Examine\nla barque pour t’arrêter. Évite\nles eaux peu profondes !'),
    'es': ('Alquilo una barca y vendo una isla.\nEl alquiler cuesta 5 rupias por\nesta visita.',
           'Alquilar barca.', 'Comprar isla.', 'Cancelar.', 'Necesitas 5 rupias para alquilarla.',
           '¡La barca es tuya hasta que te vayas!\nExamina el cartel del velero\nal norte de la playa.',
           'Ya tienes la barca alquilada.\n¿Quieres tu propia isla?',
           '¿Qué quieres hacer?', 'Navegar.', 'Visitar mi isla.', 'Volver al mar.', 'Parar aquí.',
           'Mira hacia donde quieras ir.\nExamina la barca para parar.\n¡Evita las aguas poco profundas!'),
    'it': ('Affitto una barca e vendo un’isola.\nL’affitto costa 5 rupie per\nquesta visita.',
           'Affitta barca.', 'Compra isola.', 'Annulla.', 'Ti servono 5 rupie per affittarla.',
           'La barca è tua finché resti qui!\nEsamina il cartello con la barca\na vela a nord della spiaggia.',
           'Hai già affittato la barca.\nVuoi un’isola tutta tua?',
           'Cosa vuoi fare?', 'Naviga.', 'Visita la mia isola.', 'Torna al mare.', 'Fermati qui.',
           'Guarda dove vuoi andare. Esamina\nla barca per fermarti. Evita\nle acque poco profonde!'),
}


LEND = {
    'en': 'I can lend you mine!',
    'de': 'Ich kann dir meins leihen!',
    'es': '¡Te presto la mía!',
    'fr': 'Je te prête la mienne !',
    'it': 'Ti presto la mia!',
}


SAILS = {
    'en': ("Which rig should we use?\nYour boat will return to the pier.", "Wind's Sail", 'Twilight Stitch',
           "Majora's Swath", 'Default Cloth', "Diego's Delight", "Peak's Breeze"),
    'de': ('Welche Takelung möchtest du?\nDein Boot kehrt zum Steg zurück.', 'Windsegel', 'Dämmerstich',
           'Majoras Tuch', 'Standardtuch', 'Diegos Freude', 'Gipfelbrise'),
    'fr': ('Quelle voile choisir ?\nLa barque reviendra au ponton.', 'Voile du vent', 'Point du crépuscule',
           'Étoffe de Majora', 'Toile classique', 'Joie de Diego', 'Brise du sommet'),
    'es': ('¿Cómo quieres navegar?\nTu barca volverá al muelle.', 'Vela del viento', 'Punto crepuscular',
           'Manto de Majora', 'Lona original', 'Delicia de Diego', 'Brisa de la cima'),
    'it': ('Come vuoi navigare?\nLa barca tornerà al molo.', 'Vela del vento', 'Punto crepuscolo',
           'Drappo di Majora', 'Tela originale', 'Gioia di Diego', 'Brezza di vetta'),
}


def sail_labels(language):
    words = {
        'en': ('You got {}!', 'Choose it at the racks on Outset Islet.'),
        'de': ('Du hast {} erhalten!', 'Wähle es am Segelständer auf Outset Islet.'),
        'fr': ('Tu as reçu {} !', 'Choisis cette voile sur Outset Islet.'),
        'es': ('¡Has conseguido {}!', 'Elige esta vela en Outset Islet.'),
        'it': ('Hai ottenuto {}!', 'Scegli questa vela a Outset Islet.'),
    }
    message, caption = words.get(language, words['en'])
    names = dict(zip((*island_boat.LEFT, *island_boat.RIGHT), SAILS.get(language, SAILS['en'])[1:], strict=True))
    labels = {}
    for rig, item in island_boat.ITEMS.items():
        text = message.encode().replace(b'{}', dialogue.colored_text(names[rig], 3))
        labels.update({item + '_Name': names[rig], item + '_Caption': caption,
                       item + '_GetMessage': text, item + '_GetCaption': caption})
    return labels


def sail_card(rig, language):
    item = island_boat.ITEMS[rig]
    labels = sail_labels(language)
    return labels[item + '_GetMessage'] + b'\n' + labels[item + '_GetCaption'].encode()


def rack_options(rigs):
    gated = [r for r in rigs if r in island_boat.UNLOCKS]
    for count in range(len(gated)+1):
        for owned in combinations(gated, count):
            yield 'Rig' + ''.join(r[0] for r in owned), tuple(r for r in rigs if r not in gated or r in owned)


def messages(language):
    _, _, offer, buy, no, short, owned, locked, yes, stay = TEXT.get(language, TEXT['en'])
    labels = deed_labels(language)
    deed = labels[DEED + '_GetMessage'] + b'\n' + labels[DEED + '_GetCaption'].encode()
    menu, rent, purchase, cancel, poor, ready, hired, prompt, ride, visit, back, stop, tip = (
        SKIFF_TEXT.get(language, SKIFF_TEXT['en']))
    boat = {'Sail': prompt, 'Steer': tip, '0001': ride, '0003': cancel, '0004': stop}
    beach = {**boat, 'Locked': locked, 'Lend': LEND.get(language, LEND['en']), '0002': visit}
    question, *names = SAILS.get(language, SAILS['en'])
    labels = dict(zip((*island_boat.LEFT, *island_boat.RIGHT), names, strict=True))
    hints = {
        'en': 'Explore the world to find more\ndesigns, then pick your favorite\none here.',
        'de': 'Erkunde die Welt und finde weitere\nMuster. Wähle hier deinen Favoriten.',
        'fr': 'Explore le monde pour trouver des\nmotifs, puis choisis ton préféré ici.',
        'es': 'Explora el mundo para encontrar más\ndiseños y elige aquí tu favorito.',
        'it': 'Esplora il mondo in cerca di altri\nmotivi e scegli qui il tuo preferito.',
    }
    racks = {}
    for name, rigs in RACKS.items():
        pages = {key: hints.get(language, hints['en']) if len(options) <= 1 else question
                 for key, options in rack_options(rigs)}
        racks[name] = {**pages, '0004': cancel, **{f'{i:04d}': labels[r] for i, r in enumerate(rigs, 1)}}
    return {SELLER: {'Offer': offer, 'Short': short, 'Deed': deed, 'Owned': owned,
                     'Services': menu, 'RentShort': poor, 'Rented': ready, 'AlreadyRented': hired,
                     '0001': buy, '0002': no, '0005': rent, '0006': purchase, '0007': cancel,
                     **island_crest.messages(language)},
            WELCOME: island_crest.return_messages(language),
            BOAT: beach,
            HOME_BOAT: {**boat, '0002': back},
            SKIFFS[0]: {**boat, 'Locked': locked, '0002': visit}, SKIFFS[1]: {**boat, '0002': back},
            BED: {'Rest': REST.get(language, REST['en']), '0001': yes, '0002': stay},
            **racks,
            island_hut.DIEGO: island_hut.cat_pages(language)}


def configure_seller(chart):
    from copy import deepcopy
    from evfl.common import ActorIdentifier
    from evfl.util import make_index, make_rindex
    import pond_prize
    import pond_round
    import sky_course as race
    import waystone_travel as travel

    offer, short, deed, owned, menu, poor, rented, already, *surprise = chart.events
    # This Zora has no named NPC header. Only the item card belongs to
    # SystemTextNPC. The other lines use the live speaker like the race host.
    system = deepcopy(chart.actors[0])
    system.identifier = ActorIdentifier('SystemTextNPC')
    del system.params.data['ExceptionalBindType']
    chart.actors.append(system)
    deed.data.actor = make_rindex(system)
    deed.data.actor_action = make_rindex(system.actions[0])
    event = travel.EventGraph(chart)
    short.data.nxt = make_index(None)
    owned.data.nxt = make_index(None)
    followup = island_crest.configure(event, {card.name: card for card in surprise}, VISITED, owned)
    reveal = pond_prize.present(event, deed, DEED, 'IslandDeed', owned)
    bought = race.flag(event, 'SignDeed', OWNED, True, reveal)
    funds = event.switch('CanAffordIsland', 'PouchSystemActor', 'EventQueryHasRuppe',
                         {0: race.wallet(event, -PRICE, bought), 1: short}, {'Value': PRICE})
    pond_round.choice(offer, event, {0: funds}, default=1)
    # A rental covers every outing during this map visit. Buying still
    # requires the separate, explicit 640-rupee deed confirmation.
    for card in (poor, rented):
        card.data.nxt = make_index(None)
    hired = race.flag(event, 'StartRental', island_boat.RENTED, True, rented)
    pay = race.wallet(event, -island_boat.FEE, hired, prefix='Rental')
    rent = event.switch('CanRent', 'PouchSystemActor', 'EventQueryHasRuppe',
                        {0: pay, 1: poor}, {'Value': island_boat.FEE})
    pond_round.choice(menu, event, {0: rent, 1: offer}, labels=(5, 6, 7), default=2, name='ServicesChoice')
    pond_round.choice(already, event, {0: offer}, labels=(6, 7), default=1, name='BuyAfterRenting')
    shop = race.check(event, 'HasRental', island_boat.RENTED, already, menu)
    chart.entry_points[0].main_event = make_index(race.check(event, 'HasDeed', OWNED, followup, shop))


def ready_skiff(event, dock, following):
    """Recreate one full physics actor. A rack change leaves the player beside the rack."""
    import sky_course as race
    from light_temple import wait
    from light_temple_realm_story import fade

    ready = event.action('LoadSkiff', 'GameSystemActor', 'EventTraverseAroundAndWaitCreateActor',
                         {'IsFastLoad': True, 'IsWaitEnd': True}, following)

    def request(rig):
        skiff = island_boat.skiff_name(dock, rig)
        name = 'Skiff' if rig == island_boat.DEFAULT else rig
        gate = island_boat.OUT[rig]
        create = event.action('Request' + name, 'GameSystemActor', 'EventWaitForActorPresence',
                              {'ActorName': skiff, 'InstanceName': skiff, 'IsActorCreateRequest': True,
                               'IsWaitEnd': False}, ready)
        return race.flag(event, 'Place' + name, gate, True, create)

    select = request(island_boat.DEFAULT)
    for rig, preference in reversed(island_boat.PREFERENCES.items()):
        launch = request(rig)
        if rig in island_boat.UNLOCKS:
            launch = race.check(event, 'Has' + rig, island_boat.UNLOCKS[rig], launch, select)
        select = race.check(event, 'Use' + rig + 'Sail', preference, launch, select)
    launch = race.flag(event, 'CastOff', island_boat.LAUNCHED, True, select)
    clear = wait(event, 'RecallDelay', 25, launch)
    for key in (island_boat.ON_SKIFF, *island_boat.OUT.values()):
        clear = race.flag(event, 'Clear' + key, key, False, clear)
    recall = race.flag(event, 'DropSkiff', island_boat.LAUNCHED, False, clear)
    ready = race.check(event, 'WasOut', island_boat.LAUNCHED, recall, launch)
    leave = race.flag(event, 'Disengage', island_boat.RIDING, False, ready)
    return fade(event, 'LaunchFade', 'Out', leave)


def configure_rack(chart):
    from evfl.util import make_index
    import lake_cucco_companion as cucco
    import pond_round
    import sky_course as race
    import waystone_travel as travel
    from light_temple_realm_story import fade

    cucco.anonymous(chart)
    event = travel.EventGraph(chart)

    rigs = RACKS[chart.name]
    cards = {card.name: card for card in chart.events}
    restore = ready_skiff(event, HOME_BOAT, fade(event, 'ShowBerth', 'In'))
    saves = {}
    for rig in rigs:
        save = restore
        for other, flag in island_boat.PREFERENCES.items():
            save = race.flag(event, rig + 'Set' + other, flag, other == rig, save)
        saves[rig] = save
    for key, options in rack_options(rigs):
        cards[key].data.nxt = make_index(None)
        if options:
            labels = tuple(rigs.index(r)+1 for r in options) + (4,)
            pond_round.choice(cards[key], event, {i: saves[r] for i, r in enumerate(options)},
                              labels=labels, default=len(options), name='Pick' + key)

    def visit(remaining, key):
        if not remaining:
            return cards[key]
        rig, *tail = remaining
        return race.check(event, 'Found' + rig + key, island_boat.UNLOCKS[rig],
                          visit(tail, key + rig[0]), visit(tail, key))

    chart.entry_points[0].main_event = make_index(visit([r for r in rigs if r in island_boat.UNLOCKS], 'Rig'))


def launch_skiff(event, dock, home, deck, start_ride, lend):
    """Recall the single map-local skiff without removing the crossing boat."""
    from evfl.util import make_index
    import sky_course as race
    from light_temple_finale import warp_player
    from light_temple_realm_story import bind_nearest, fade, return_to_player, shot

    settings = island_crest.settings()
    start_pos, yaw = island_boat.launch_site(settings['palm_island'], settings['water_center'][1], home)
    start_pos[1] += deck + .14
    reveal = return_to_player(event, fade(event, 'RevealSkiff', 'In', start_ride))
    board = warp_player(event, 'Board', start_pos, yaw, reveal)
    embark = ready_skiff(event, dock, board)
    if home:
        return embark

    # Actor binding happens when the check starts, even on Cancel. Only
    # the shore sign can safely ask for the seller and frame his loan.
    if lend is None:
        return race.flag(event, 'LentOnce', island_boat.LENT, True, embark)
    bind_nearest(event, SELLER)
    lend.data.actor, lend.data.actor_action = event.command(SELLER, talk.ACTION, 'actions')
    lend.data.nxt = make_index(race.flag(event, 'LentOnce', island_boat.LENT, True, embark))
    offer = shot(event, 'ShowZora', [3., 1.8, -1.28], [0., 1.35, 0.], 0, 41., lend, actor=SELLER)
    return race.check(event, 'AlreadyBorrowed', island_boat.LENT, embark, offer)


def configure_trip(chart):
    from copy import deepcopy
    from evfl.util import make_index, make_rindex
    import flooded_wasteland as sea
    import lake_cucco_companion as cucco
    import pond_round
    import sky_course as race
    import waystone_travel as travel
    from light_temple_realm_story import fade

    cucco.anonymous(chart)
    event = travel.EventGraph(chart)
    home = chart.name in (HOME_BOAT, SKIFFS[1])
    free = chart.name in SKIFFS
    prompt, tip, *locked = chart.events
    for card in chart.events:
        card.data.nxt = make_index(None)
    area, start, boot = (sea.AREA, RETURN, WELCOME) if home else (AREA, START, SUNSET)
    trip = pond_round.change_scene(event, 'Sail', area, start, boot=talk.event_name(boot))
    if not home:
        # The map marks itself visited on load. Branch on the departure
        # side, then change the clock under black on that first crossing.
        first = pond_round.change_scene(event, 'First', area, start, boot=talk.event_name(SUNSET), fade_out=False)
        dusk = event.action('SetSunset', 'EventWorldManagerController', 'EventTrigger_SetTime',
                            {'TimeHour': 19, 'TimeMin': 0}, first)
        trip = race.check(event, 'BeenHere', VISITED, trip, fade(event, 'FirstFade', 'Out', dusk))
    start_ride = race.flag(event, 'TakeHelm', island_boat.RIDING, True)
    deck = island_boat.DECK_Y * island_boat.SKIFF_SCALE[1]
    if free:
        stop = race.flag(event, 'StopBoat', island_boat.RIDING, False)
        ride = event.action('Reboard', 'Player_Event', 'EventPlayerWarpToTargetActor', {
            'ActorName': talk.STARTER, 'InstanceName': '', 'TargetActorKind': 0, 'OffsetBase': 1,
            'PositionOffset': [0., deck + .14, 0.], 'YAngle': 0.,
            'IsWaitEnd': True, 'UseDemoWait': True, 'ASCommand': 'EvtWait'}, start_ride)
        if not home:
            # Start the same loan as the sign, but never recall a skiff
            # that the player is boarding out on the water.
            launch = launch_skiff(event, BOAT, False, deck, start_ride, None)
            ride = race.check(event, 'AlreadyAfloat', island_boat.LAUNCHED, ride, launch)
    else:
        ride = launch_skiff(event, chart.name, home, deck, start_ride, None if home else locked[1])
    tip.data.nxt = make_index(ride)

    def options(prefix, owner):
        menus = []
        for moving in ((False, True) if free else (False,)):
            card = deepcopy(prompt)
            card.name = prefix + ('Moving' if moving else 'Moored')
            # Keep the original speaker and action objects in the flowchart.
            card.data.actor = make_rindex(prompt.data.actor.v)
            card.data.actor_action = make_rindex(prompt.data.actor_action.v)
            chart.events.append(card)
            cases = {0: stop if moving else tip}
            if owner:
                cases[1] = trip
            labels = (4 if moving else 1,) + ((2, 3) if owner else (3,))
            pond_round.choice(card, event, cases, labels=labels, default=len(labels)-1, name=card.name + 'Choice')
            menus.append(card)
        if not free:
            return menus[0]
        return race.check(event, prefix + 'UnderWay', island_boat.RIDING, menus[1], menus[0])

    entry = options('Owner', True)
    if not home:
        rental = race.check(event, 'HasRental', island_boat.RENTED, options('Rental', False), locked[0])
        entry = race.check(event, 'HasDeed', OWNED, entry, rental)
    chart.events.remove(prompt)
    chart.entry_points[0].main_event = make_index(entry)


def configure_sunset(chart):
    from evfl.util import make_index
    from light_temple import wait_for_loading, wait
    from light_temple_realm_story import fade
    from light_temple_finale import resume
    import waystone_travel as travel

    chart.events.clear()
    event = travel.EventGraph(chart)
    # Use the same lens throughout. Settle the gameplay camera behind
    # the player and stream the pier before revealing the sunset.
    reveal = fade(event, 'RevealHome', 'In', length=2)
    ready = event.action('LoadPier', 'GameSystemActor', 'EventTraverseAroundAndWaitCreateActor',
                         {'IsFastLoad': True, 'IsWaitEnd': True}, wait(event, 'SettlePier', 6, reveal))
    # As at the castle, the loading overlay and the event fade are independent.
    # Hold black underneath the overlay on every visit until the pier is ready.
    hold = event.action('HoldLandingBlack', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': True, 'Length': 0},
                        wait_for_loading(event, resume(event, 'Landing', ready)))
    chart.entry_points[0].main_event = make_index(hold)
    chart.actors.pop(0)


def configure_rest(chart):
    import lake_cucco_companion as cucco
    import pond_round
    import waystone_travel as travel
    from light_temple import wait
    from light_temple_realm_story import fade

    # Keep the island's bed local. The tent owns all dream and castle travel.
    cucco.anonymous(chart)
    event = travel.EventGraph(chart)
    wake = fade(event, 'WakeAtHome', 'In', length=2)
    heal = event.action('RefillHearts', 'Player_Event', 'EventTriggerHealLifeMax', {}, wake)
    rest = fade(event, 'CloseEyes', 'Out', wait(event, 'RestAtHome', 75, heal), length=2)
    pond_round.choice(chart.events[0], event, {0: rest}, default=1)


def compile_assets(romfs, destination):
    import build_row
    import lake_cucco_companion as cucco
    import sky_course as race

    import ainb
    import carpenter_prototype as camp

    graph = camp.chest_graph((romfs / camp.CHEST_LOGIC_DONOR).read_bytes(), SAIL_CHEST,
                             island_boat.UNLOCKS[island_boat.TWILIGHT])
    binary = ainb.AINB.from_dict(graph).to_binary()
    if ainb.AINB.from_binary(binary).as_dict()['Nodes'] != graph['Nodes']:
        raise ValueError(f'{SAIL_CHEST} failed its round-trip check')
    (destination / f'{SAIL_CHEST}.logic.module.ainb').write_bytes(binary)
    pack = romfs / 'Pack'
    dictionaries = build_row.zsmod.dicts_by_id(pack / 'ZsDic.pack.zs')
    data = build_row.zsmod.unzs((pack / 'AI.Global.Product.111.pack.zs').read_bytes(), dictionaries)[0]
    common = build_row.zstool.Sarc(data)
    settings = island_crest.settings()
    island_barrels.compile_assets(destination, common)
    talk.compile_assets(SUNSET, destination, talk.message_file(SUNSET), ('Unused',), configure=configure_sunset)
    for hull in island_boat.TIED:
        root = island_boat.rocking_root(hull, settings, common, home=False, launched=False)
        binary = ainb.AINB.from_dict(root).to_binary()
        if ainb.AINB.from_binary(binary).to_binary() != binary:
            raise ValueError(f'{hull} failed its round trip')
        (destination / f'{hull}.root.ainb').write_bytes(binary)
    for actor, pages in messages('en').items():
        cards = tuple(k for k in pages if not k.isnumeric())
        if actor == island_hut.DIEGO:
            island_hut.compile_cat(destination, common)
        elif actor == WELCOME:
            talk.compile_assets(actor, destination, talk.message_file(actor), cards,
                                configure=island_crest.configure_return)
        elif actor == BOAT:
            cucco.compile_check(actor, actor, cards, configure_trip, destination)
        elif actor in (HOME_BOAT, *SKIFFS):
            home = actor in (HOME_BOAT, SKIFFS[1])
            root = island_boat.rocking_root(HOME_BOAT if home else BOAT, settings, common,
                                            home=home, launched=actor in SKIFFS)
            talk.compile_assets(actor, destination, talk.message_file(actor), cards,
                                interaction=root, configure=configure_trip)
        elif actor == BED:
            cucco.compile_check(actor, actor, cards, configure_rest, destination)
        elif actor in RACKS:
            cucco.compile_check(actor, actor, cards, configure_rack, destination)
        else:
            talk.compile_assets(actor, destination, talk.message_file(actor), cards,
                                interaction=talk.interaction_graph(actor, actor, command=race.IDLE),
                                configure=configure_seller)


def sail_chest_id():
    from windmill_elevator import fresh_id
    return int(fresh_id(SAIL_CHEST, set()))


def place_sail_chest(transform, scene, ids, maps, tables, resource, raw, api):
    import carpenter_prototype as camp
    import waystone_travel as travel
    from pedestal_quest import presence

    model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == camp.CHEST)
    item = island_boat.ITEMS[island_boat.TWILIGHT]
    _, group, report = camp.place_chest(SAIL_CHEST, item, transform, scene, model, presence(travel.ERA), *ids, api)
    scene.setdefault('AiGroups', []).append(group)
    path = report['logic']
    maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
    camp.reserve(maps, resource, raw, path, camp.CHEST_LOGIC_DONOR)
    return dict(report, unlock_flag=island_boat.UNLOCKS[island_boat.TWILIGHT])


def shore(config, level, static, dynamic, starts, template, ground, maps, tables, resource, raw, scene_path, api):
    from farore_well import identity, place_start
    from lake_details import place
    from lake_talk import make_speaker
    import flooded_wasteland as sea
    import sea_crossings as routes
    import sky_course as race

    ids = identity((static, dynamic))
    area, native, key, shape = race.DONOR
    source = scene_path(area, 'Static')
    if not any(a['Gyaml'] == native and a['Hash'] == key for a in api.byml.loads(raw(source))['Actors']):
        raise ValueError('Missing standing Zora donor')
    compiled = {p: (talk.ASSETS / Path(p).name).read_bytes()
                for p in (talk.flow_path(SELLER), f'AI/{SELLER}.root.ainb')}
    maps.update(make_speaker(SELLER, native, shape, race.IDLE, compiled, tables, resource, raw, api,
                             close_talk=True, tight_talk=True, talk_radius_scale=1.5 / 2.4))
    sea.bind_zora_model(SELLER, 'Red', maps, tables, resource, api)
    sx, sz = config['seller_xz']
    bx, bz = config['boat_xz']
    x, z = config['return_xz']
    if min(ground(sx, sz), ground(x, z)) < level + .5 or ground(bx, bz) > level - .60:
        raise ValueError('The seller and return need dry ground beside a floating boat')
    face = math.atan2(x - sx, z - sz)
    seller = place(dynamic, SELLER, SELLER, [sx, ground(sx, sz), sz], [0., face, 0.], [1.] * 3, *ids, api)
    seller.update(actor=SELLER, source_scene=source, source_actor=native, source_hash=key,
                  collision_shape=shape, color='Red', model_path=sea.zora_model_path(sea.ZORAS['Red']))
    import harbor_signs
    start, yaw = island_boat.launch_site(config, level, False)
    bow = api.local_offset(start, [0., math.radians(yaw), 0.], [0., 0., 3.])
    if ground(*bow[::2]) > level - .85 or ground(*start[::2]) >= level:
        raise ValueError('The beached stern must leave the bow in navigable water')
    rx, rz = config['rental_sign_xz']
    sign = harbor_signs.place_board(BOAT, harbor_signs.RENTAL, (rx, ground(rx, rz), rz),
                                    (sx, 0., sz), dynamic, ids, maps, tables, resource, raw, api,
                                    turn_degrees=config['rental_sign_turn_degrees'])
    island_boat.install_wake_sounds(maps, resource)
    boat = island_boat.moor(BOAT, config, level, dynamic, ids, maps, tables, resource, raw, scene_path, api, home=False)
    boat['owner_berths'] = {}
    for flag, position, degrees in island_boat.owner_berths(config, level):
        rotation = [0., math.radians(degrees), 0.]
        probe = api.local_offset(position, rotation, [0., 0., 3.])
        if ground(*probe[::2]) > level - .85 or ground(*position[::2]) >= level:
            raise ValueError(f'Owner skiff cannot launch at {flag}')
        boat['owner_berths'][flag] = dict(position=position, rotation=rotation)
    for actor in CHECKS:
        path = talk.flow_path(actor)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 65536)

    # Reuse the two collision-free bankside grasses. Give the pink Jabu
    # tufts a violet light at the roots without recolouring the whole reef.
    models = {r['__RowId']: r for r in tables[api.fmt.ACTORINFO]}
    grass, lights = [], []
    for i, (cx, cz) in enumerate(config['grass_clumps_xz']):
        angle = i * 2.4
        for actor, offset, width in ((routes.TUFT, 0., 1.65), (routes.GRASS, .66, 1.04),
                                     (routes.GRASS, -.6, .83), (routes.TUFT, .35, 1.12)):
            u, v = cx + offset * math.cos(angle), cz + offset * math.sin(angle)
            size = [width, width * 1.36, width]
            turn = [0., angle + offset * 3., 0.]
            pos = api.static_props.fit(models[actor], [u, v], ground(u, v) - .055, turn, size, api)
            plant = place(static, actor, f'{BOAT}/Grass/{len(grass)}', pos, turn, size, *ids, api)
            grass.append(dict(plant, actor=actor))
        lights.append(dict(name=f'{BOAT}/Violet/{i}', position=[cx, ground(cx, cz) + .58, cz]))
    maps[VIOLET] = api.byml.dumps(dict(Name='IslandViolet', Color=dict(R=.28, G=.035, B=1., A=1.),
                                       Intensity=4.8, SourceRadius=.22, SourceAttenuationDistance=1.35,
                                       IsEnableExposure=False, IsUseColorTemperature=False))
    resource.need(VIOLET, len(maps[VIOLET]) + 8192)
    landing = [x, ground(x, z) + .12, z]
    arrival = place_start(starts, RETURN, BOAT + '/Return', static, dynamic, landing,
                          [0., math.atan2(sx - x, sz - z), 0.], api, template=template)
    crest = island_crest.add(config['crest'], level, ground, static, ids, maps, tables, resource, raw, api)
    return dict(boat=boat, rental_sign=sign, seller=seller, price=PRICE, deed=DEED, owned=OWNED, grass=grass,
                lighting=dict(setting=VIOLET, lights=lights), arrival=arrival, landing=landing, crest=crest)


def sail_pier(config, top, floor_y, static, ids, models, api):
    import lake_cliff_bridge as lake
    from lake_details import place

    left, right = config['side_x']
    z, width = config['landing_z'], config['side_width_m']
    panel = island_hut.PANEL
    deck, piles = [], []
    length = (right-left)/2
    for i in range(2):
        fit = island_hut.fit_panel(models[panel], left + (i+.5)*length, top, z, length,
                                   width, config['landing_thickness_m'], api)
        deck.append(place(static, panel, AREA + f'/Pier/Side{i}', *fit, *ids, api))
    for x in (left+.55, right-1.25):
        for side in (-1, 1):
            height = (top-.13-floor_y) / -models[lake.PILE]['ModelAabbMin']['Y']
            piles.append(place(static, lake.PILE, AREA + f'/Pier/SidePile{len(piles)}',
                               [x, top-.13, z+side*(width/2-.38)], [0.]*3, [1.55, height, 1.55], *ids, api))

    return dict(deck=deck, piles=piles)


def sail_racks(sites, beach, static, dynamic, ids, models, maps, tables, resource, raw, api):
    """Fit the sample rods between two native bridge piles with salvaged rails."""
    import lake_cliff_bridge as lake
    import prop_check
    import skiff_model
    from lake_details import make_runtime_actor, place
    from pedestal_quest import presence

    racks = {}
    for (actor, rigs), (x, z, degrees) in zip(RACKS.items(), sites, strict=True):
        origin = [x, beach, z]
        angle = math.radians(degrees)
        turn = [0., angle, 0.]
        tag = AREA + '/' + actor
        timber = []

        def timber_part(name, offset, size, lean=0.):
            model = models[name]
            scale = [v / (model['ModelAabbMax'][k]-model['ModelAabbMin'][k]) for v, k in zip(size, 'XYZ')]
            center = api.local_offset(origin, turn, offset)
            rotation = [0., angle, lean]
            pivot = api.static_props.fit(model, center[::2], center[1], rotation, scale, api)
            part = place(static, name, tag + f'/Frame{len(timber)}', pivot, rotation, scale, *ids, api)
            timber.append(dict(part, actor=name))

        for side in (-1, 1):
            timber_part(lake.PILE, [1.73*side, -.21, 0.], [.245, 2.34+.05*side, .245])
            timber_part(island_hut.PLANK, [1.53*side, -.06, -.135], [.18, .83, .105], side*.63)
        timber_part(island_hut.PLANK, [0., 1.74, .025], [3.99, .245, .135])
        timber_part(island_hut.PLANK, [0., .41, -.045], [3.86, .17, .125])
        bounds = {'min': [-1.69, 0., -.10], 'max': [1.69, 1.98, .17]}
        output, _, _ = make_runtime_actor(actor, island_boat.SKIFF, None, tables, resource, raw, api,
                                          dict(calc=90., display=110., load=130.), slab_bounds=bounds)
        path, = output
        archive = api.zstool.Sarc(output[path])
        files = {k: archive.read(k) for k in archive.names()}
        model = skiff_model.RACK_MODELS[rigs]
        skiff_model.bind_model(actor, model, skiff_model.rack(rigs), maps, tables, files, resource, raw, api)
        packed = api.zsmod.sarc_pack(files, like=output[path])
        maps[path], shape = prop_check.bind_check(actor, packed, 2.4, resource, raw, api)
        rack = place(dynamic, actor, tag, origin, turn, [1.]*3, *ids, api)
        samples = {}
        for rig, rod in zip(rigs, skiff_model.RODS, strict=True):
            if rig not in island_boat.UNLOCKS:
                continue
            name = skiff_model.SAMPLE_MODELS[rig]
            assets, _ = api.static_props.make(name, island_boat.SKIFF, None, tables, resource, raw, api,
                                               radii=dict(calc=90., display=110., load=130.), instance_headroom=131072)
            path, = assets
            archive = api.zstool.Sarc(assets[path])
            files = {k: archive.read(k) for k in archive.names()}
            skiff_model.bind_model(name, name, skiff_model.sample(rig), maps, tables, files, resource, raw, api)
            maps[path] = api.zsmod.sarc_pack(files, like=assets[path])
            pos = api.local_offset(origin, turn, [rod+.47, 1.20, .19])
            samples[rig] = place(dynamic, name, tag + '/' + rig, pos, turn, [3.]*3, *ids, api)
            dynamic['Actors'][-1].update(Name=name, Presence=presence(island_boat.UNLOCKS[rig]))
        racks[actor] = dict(rack, actor=actor, collision_shape=shape, frame=timber, slots=rigs, samples=samples)
    return racks


def swimming_pier(config, platform, level, floor_y, walk, bridge, static, ids, models, api):
    """Run the lake's shed walkway seaward to its switchback ladder and upper landing."""
    import lake_cliff_bridge as lake
    from lake_details import place, shed_transform

    def put(actor, label, position, rotation, scale):
        return place(static, actor, AREA + '/Pier/' + label, position, rotation, scale, *ids, api)

    # Move the whole upper assembly as one piece, preserving the extra
    # climb height and the gap between the rungs and their timber backing.
    landing = bridge['landings'][1]
    ladder = bridge['ladder']
    turn = -ladder['rotation'][1]  # Face swimmers coming from +Z.
    top = level + config['deck_above_water_m']
    center = [0., top, config['landing_z']]
    origin = [landing['position'][0], bridge['landing_heights'][1], landing['position'][2]]

    def copy_part(actor, label, part):
        offset = [v - base for v, base in zip(part['position'], origin)]
        position = api.local_offset(center, [0., turn, 0.], offset)
        pitch, yaw, roll = part['rotation']
        return put(actor, label, position, [pitch, yaw + turn, roll], part['scale'])

    # Keep the working Lake Hylia ladder transform and lip. Refit the
    # landing downwards and the backing inwards, away from the rungs.
    half_width = 1.5 * landing['scale'][0]
    half_depth = 1.5 * landing['scale'][2]
    panel = island_hut.PANEL
    deck = [put(panel, f'Landing{side}', *island_hut.fit_panel(
        models[panel], side * half_width / 2, top, center[2], half_width, 2 * half_depth,
        config['landing_thickness_m'], api))
            for side in (-1, 1)]
    # The shed covers the points in the middle. Cap the two narrow
    # shoulders outside its width with the same timber as the hut walls.
    board = island_hut.PLANK
    trim = []
    width = half_width - walk['width'] / 2 + .08
    size = [width, config['shed_overlap_m'], .13]
    scale = [v / (models[board]['ModelAabbMax'][k] - models[board]['ModelAabbMin'][k])
             for v, k in zip(size, 'XYZ')]
    for sign in (-1, 1):
        xz = [sign * (half_width - width / 2), center[2] - half_depth + size[1] / 2]
        flat = list(island_hut.FLAT)
        pos = api.static_props.fit(models[board], xz, top - .105, flat, scale, api)
        trim.append(put(board, f'Trim{sign}', pos, flat, scale))
    climb = copy_part(lake.LADDER, 'Ladder', ladder)
    base = climb['position'][1]
    backing = config['backing_thickness_m']
    face = climb['position'][2] - .15
    climb['back'] = put(panel, 'Back', *island_hut.fit_panel(
        models[panel], 0., top - .27, face - backing / 2, 2.86, top - .27 - base, backing, api, upright=True))
    piles = []

    def supports(z, y, half_width):
        length = (y - floor_y) / -models[lake.PILE]['ModelAabbMin']['Y']
        for side in (-half_width, half_width):
            piles.append(put(lake.PILE, f'Pile{len(piles)}', [side, y, z], [0.] * 3, [2.4, length, 2.4]))

    for dz in (-half_depth + .6, half_depth - .6):
        supports(center[2] + dz, top - .13, half_width - .45)

    # Lap the first shed directly under the veranda, then each roof in turn.
    start = platform['front'] - .08
    count = config['shed_count']
    end = center[2] - half_depth + config['shed_overlap_m'] - .08
    if not 0 < start < end or count < 1:
        raise ValueError('Pier must connect the hut to the offshore landing')
    step = (end - start) / count
    rise = (top + config['shed_above_landing_m'] - platform['top']) / count
    sheds = []
    for i in range(count):
        low = [0., platform['top'] + i * rise, start + i * step]
        high = [0., platform['top'] + (i + 1) * rise, low[2] + step + .08]
        pos, rot, scale, fit = shed_transform(walk['collision_bounds'], walk['roof_profile'], low, high,
                                              0., step + .08, walk['width'], .65, .012, api)
        piece = put(walk['actor'], f'Shed{i}', pos, rot, scale)
        low[1] = fit['roof_start_y']
        sheds.append(dict(piece, start=low, end=high))
        if i:
            supports(low[2], low[1] - .15, walk['width'] / 2 - .35)
    return dict(sheds=sheds, piles=piles, landing=deck, trim=trim, ladder=climb, deck_y=top)


def add(config, source, marker, template, water, starts, registry, reference, maps, tables, resource,
        raw, scene_path, banc_path, api, *, shed_walk, bridge):
    import castle_floor
    from encounters import clone_pack
    import sea_crossings as routes
    from farore_well import identity, place_start
    from lake_details import place
    import flooded_wasteland as sea
    import waystone_travel as travel
    from community_hall import CAMERA_BARRIER, place_barrier

    work = field_scenes.work(AREA)
    static = dict(Actors=[dict(marker)], PhiveHeader={'PlacementGroups': []}, FilePath=work)
    dynamic = dict(Actors=[], FilePath=work)
    ids = identity((static, dynamic))
    if AREA in starts or any(r['__RowId'] == AREA for r in registry):
        raise ValueError(f'{AREA} already registered')
    registry.append(dict(reference, __RowId=AREA, BancMain=work))
    # Keep the lake mesh and its native water heightfield together. A fresh
    # map needs neither the wasteland terrain nor its baked collision grid.
    level = water['Translate'][1]
    # The lake has a shoreline cut into the model. Centre this map on
    # local (0, 14), with 56 m of continuous water before scaling.
    ocean = place(dynamic, sea.WATER, AREA + '/Ocean', [0., level, config['ocean_origin_z']],
                  [0.] * 3, [config['ocean_scale']] * 3, *ids, api)
    dynamic['Actors'][-1].update(Name=AREA, Dynamic=water['Dynamic'])
    del dynamic['Actors'][-1]['Bakeable']
    ocean.update(actor=sea.WATER, source_scene=travel.ADULT, source_hash=sea.WATER_HASH,
                 collision_shape=f'Phive/ModelHeightField/{sea.WATER}.bphhf')

    # Lake Hylia's Gossip Stone and its player marker sit on the same
    # grassy plateau. Use the actual walkable height, not the mesh bounds.
    path = scene_path(travel.ADULT, 'Dynamic')
    donors = {a['Hash']: a for a in api.byml.loads(raw(path))['Actors']}
    donor = donors[HILL_HASH]
    coin = donors[BLUE_HASH]['Gyaml']
    if coin != 'Obj_Rupee_Blue':
        raise ValueError('Missing field blue rupee')

    # Keep the stock auto-pickup and five-rupee bundle. Use the same
    # per-map reset as the pond challenges, only for these two pickups.
    def reset_on_visit(source, components, param, private):
        components['ActorGameDataSetting'] = (
            '?Component/ActorGameDataSetting/BancResetNoItemWarp.game__component__ActorGameDataSetting.bgyml')

    pack, data = clone_pack(coin, resource, tables, raw, api, reset_on_visit, name=BLUE)
    maps[pack] = data
    field = api.byml.loads(raw(scene_path(travel.ADULT, 'Static')))['Actors']
    player, = (a for a in field if a['Hash'] == HILL_PLAYER)
    if donor['Gyaml'] != HILL_SOURCE or player['Name'] != 'PlayerPos':
        raise ValueError('Unexpected Lake Hylia island or player anchor')
    assets, hill = api.static_props.make(HILL, HILL_SOURCE, HILL_SOURCE + '__Physical', tables, resource,
                                         raw, api, body_layer='GroundHighResSmooth')
    maps.update(assets)
    surface = player['Translate'][1] - donor['Translate'][1]

    def landform(label, x, z, top, scale, yaw, half_width):
        # Back the grassy plateau with a solid box that needs no mesh streaming.
        center = [x, top - surface * scale[1], z]
        shape = place(static, HILL, label + '/Crown', center, [0., yaw, 0.], scale, *ids, api)
        slab = castle_floor.slab(dynamic, label + '/Foundation', (x - half_width, x + half_width),
                                 (z - half_width, z + half_width), top, *ids, api, thickness=2.)
        return shape, slab

    beach = level + config['ground_above_water_m']
    half = config['foundation_width_m'] / 2
    if max(map(abs, config['palm_xz'])) + 1 > half:
        raise ValueError('Outset Islet fruit palm must be on the foundation')
    crown, foundation = landform(AREA, 0., 0., beach, config['hill_scale'], donor['Rotate'][1] - math.pi / 2, half)
    hill.update(source_scene=path, source_hash=HILL_HASH, player_anchor=HILL_PLAYER, **crown)
    islets = []
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    grass = models[routes.GRASS]
    # Meet the bottom of the visible hill with a few centimetres of
    # overlap. The two islets keep their original shore and grass heights.
    bottom = models[HILL]['ModelAabbMin']['Y']
    bed_y = crown['position'][1] + bottom * crown['scale'][1] + .04
    for i, site in enumerate(config['islets']):
        label = f'{AREA}/Islet/{i}'
        x, z = site['center_xz']
        scale = list(site['scale'])
        yaw = math.radians(site['yaw_degrees'])
        top = level + site['height_m']
        scale[1] = (top - bed_y + .04) / (surface - bottom)
        land, support = landform(label, x, z, top, scale, yaw, 2.5 * min(scale[0], scale[2]))
        tufts = []
        for j, (dx, dz) in enumerate(((-1.3, -.65), (-.8, -.4), (1.1, .9))):
            at = [x + dx * math.cos(yaw) + dz * math.sin(yaw), z + dz * math.cos(yaw) - dx * math.sin(yaw)]
            rotation = [0., yaw + j, 0.]
            size = [1. - j * .12] * 3
            pos = api.static_props.fit(grass, at, top - .055, rotation, size, api)
            tufts.append(place(static, routes.GRASS, f'{label}/Grass/{j}', pos, rotation, size, *ids, api))
        pickup = place(dynamic, BLUE, label + '/Blue', [x, top + .14, z], [0., yaw, 0.], [1.] * 3, *ids, api)
        dynamic['Actors'][-1].pop('Bakeable')
        pickup.update(actor=BLUE, source_actor=coin, source_scene=path, source_hash=BLUE_HASH,
                      collision_shape='Rupee_Body_0', pickup_shape='Rupee_Tgt_0')
        islets.append(dict(hill=land, foundation=support, grass=tufts, rupee=pickup))
    limit = config['swim_radius_m']
    # Give Iron Boots a real walkable surface and the follow camera its
    # own stop. Both extend under the perimeter to close the outside seam.
    # These bodies have fixed simulation radii (85 m and 150 m). Tile
    # the seabed so even the far corners stay live near the swimmer.
    def seabed(kind, label, top):
        radius = limit + 2.
        # Castle actors are registered later in the combined build.
        reach = castle_floor.CALC_RADIUS if kind == castle_floor.SUPPORT else models[kind]['CalcRadius']
        n = math.ceil(radius * math.sqrt(2.) / (reach - 12.))
        step = 2. * radius / n
        spans = [(-radius + i*step - .1, -radius + (i+1)*step + .1) for i in range(n)]
        tiles = []
        for bx in spans:
            for bz in spans:
                key = f'{AREA}/{label}/{len(tiles)}'
                if kind == castle_floor.SUPPORT:
                    tile = castle_floor.slab(dynamic, key, bx, bz, top, *ids, api, thickness=1.)
                else:
                    tile = place_barrier(dynamic, kind, key,
                                         ([bx[0], bed_y - 1., bz[0]], [bx[1], top, bz[1]]), *ids, api)
                tiles.append(tile)
        return dict(tiles=tiles, bounds=dict(min=tiles[0]['bounds']['min'], max=tiles[-1]['bounds']['max']))

    floor = seabed(castle_floor.SUPPORT, 'Floor', bed_y)
    camera = seabed(CAMERA_BARRIER, 'CameraFloor', bed_y + .12)
    outline = island_boat.island_outline(config)
    boundary = sea.sea_boundary(dynamic, outline, *ids, api, label='PalmIsland')
    quiet = sea.forbid_enemies(static, source, [-limit, limit, -limit, limit], *ids, api, area=AREA)

    px, pz = config['palm_xz']
    palm, = sea.add_palms(static, [[px, beach - .12, pz]], *ids, raw, scene_path, api, area=AREA)
    vessel = island_boat.moor(HOME_BOAT, config, level, dynamic, ids, maps, tables, resource, raw, scene_path, api, home=True)
    barrels = island_barrels.add(config['barrels_xz_yaw_deg'], level, dynamic, ids, maps, tables, resource, raw, api)

    settings = sea.field_settings(raw, banc_path, api, reference)
    for key in ('StaticCompoundMode', 'TerrainSceneName', 'TerrainSceneCategoryForBake', 'BakeUSD', 'HeightMapParam'):
        del settings[key]
    settings.update(Banc={'Main': work}, WorldMgrName=api.fmt.work(sea.WORLD), IsEnableRide=False)
    hut = island_hut.add(config['hut'], beach, static, dynamic, ids, settings, maps, tables, resource,
                         raw, scene_path, api)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    pier = swimming_pier(config['pier'], hut['deck'], level, bed_y, shed_walk, bridge, static, ids, models, api)
    pier['side'] = sail_pier(config['pier'], pier['deck_y'], bed_y, static, ids, models, api)
    racks = sail_racks(config['rack_xz_yaw_deg'], beach, static, dynamic, ids, models, maps, tables, resource, raw, api)
    # Land on the flat offshore platform between the shed and the
    # ladder lip, facing down the full length of the pier.
    x, z = config['landing_xz']
    if not pier['sheds'][-1]['end'][2] + .5 < z < pier['ladder']['position'][2] - .8:
        raise ValueError('Keep the arrival clear of the last shed and the ladder')
    landing = [x, pier['deck_y'] + .01, z]
    starts[AREA] = {}
    arrival = place_start(starts[AREA], START, AREA + '/Start', static, dynamic, landing,
                          [0., math.pi, 0.], api, template=template)
    starts[AREA][''] = dict(starts[AREA][START])
    garden = island_garden.add(config, beach, level, bed_y, islets, static, dynamic, ids, maps, tables, resource,
                               raw, scene_path, api)
    gulls = sea.sea_guay.add(config['white_guays'], static, dynamic, maps, tables, resource, raw, scene_path, api,
                             actors=sea.sea_guay.ISLAND_ACTORS)
    location = sea.register_location(settings, static, maps, resource, api, AREA)
    maps[banc_path(AREA)] = api.byml.dumps(settings)
    for layer, scene in (('Static', static), ('Dynamic', dynamic)):
        maps[scene_path(AREA, layer)] = api.byml.dumps(scene)
    return dict(area=AREA, sound_scene=SOUND_SCENE, location=location, landing=landing,
                arrival=arrival, hill=hill, foundation=foundation,
                islets=islets, pier=pier, sail_racks=racks, hut=hut, palm=palm, boat=vessel, barrels=barrels, garden=garden,
                water=ocean, floor=floor, camera_floor=camera, boundary=boundary, enemy_exclusion=quiet,
                white_guays=gulls)
