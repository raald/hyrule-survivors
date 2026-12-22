"""The green rupee crest on the dune across the western pond."""
import math

ACTOR = 'MirageSea_ShieldRupee'
SOURCE = 'Obj_OrnamentalRupee_Green_MiniGame'
COMPLETE = 'MirageSea_ShieldCrestBuilt'
ON_SAND = 'MirageSea_CrestOnSand'
# Keep the retired display slot in the shared flag table for existing installs.
ON_WATER = 'MirageSea_CrestOnWater'
PRICE = 640
# The far wingtip is 131 m from the seller.
RADII = dict(calc=133., display=135., load=145.)

# From the left wingtip to the centreline of the supplied shield design.
# Reflect each row without doubling the centre. Each # is one fixed gem.
HALF = """
#.........................
.###......................
.#####...................#
..#######..........#.....#
..#########.......#.....##
...##########....##....###
.....#############....####
........##########....####
................##....#.##
....##..........##.......#
.....#############........
.....##############.......
......#########.#######..#
........##.....########..#
............######.####.##
.........########.####..##
...........####...##...###
.............#...###...###
.................##....###
................##......##
......................#..#
......................#..#
.....................#..##
.................######..#
..................#..#...#
..................#.#....#
""".split()
ROWS = tuple(row + row[-2::-1] for row in HALF)
COUNT = sum(row.count('#') for row in ROWS)
REFUND = PRICE - COUNT

TEXT = {
    'en': ('I saw that cool bird on your shield!\nYou’re such a chill person.\nI wanted to make you smile!',
           f'Oh, and here are your {REFUND} leftover\nrupees! Turns out, I only needed\n{COUNT} for the symbol.',
           'Want another look at your bird\non the dune?', 'Show me!'),
    'de': ('Den Vogel hab ich auf deinem Schild\ngesehen! Du bist so entspannt.\nIch wollte dich lächeln sehen.',
           f'Oh, hier sind deine übrigen {REFUND}\nRubine! Für das Wappen brauchte\nich nur {COUNT}.',
           'Willst du deinen Vogel noch mal\nauf der Düne sehen?', 'Zeig mal!'),
    'es': ('¡Vi esa ave en tu escudo!\n¡Qué buena onda tienes! Quería\nsacarte una sonrisa.',
           f'¡Ah, aquí tienes las {REFUND} rupias\nque sobraron! Solo necesité\n{COUNT} para el símbolo.',
           '¿Quieres volver a ver tu ave\nen la duna?', '¡Enséñamela!'),
    'it': ('Ho visto quel volatile sul tuo scudo!\nSei una persona così tranquilla.\nVolevo strapparti un sorriso.',
           f'Ah, ecco le tue {REFUND} rupie avanzate!\nPer lo stemma me ne sono\nbastate {COUNT}.',
           'Vuoi rivedere il tuo stemma\nsulla duna?', 'Fammi vedere!'),
    'fr': ('J’ai vu cet oiseau sur ton bouclier !\nTu es tellement cool. Je voulais\nte faire sourire.',
           f'Oh, voilà tes {REFUND} rubis restants !\nIl ne m’en a fallu que {COUNT}\npour l’emblème.',
           'Tu veux revoir ton oiseau\nsur la dune ?', 'Montre-moi !'),
}


def messages(language):
    smile, refund, again, show = TEXT.get(language, TEXT['en'])
    greetings = {
        'en': ('To be honest, I don’t care about\nthe value of your rupees. Nobody\nhere does.', 'Look what I did!'),
        'de': ('Ehrlich gesagt ist mir egal, wie\nviel deine Rubine wert sind. Das\nist hier allen egal.', 'Schau, was ich gemacht habe!'),
        'es': ('La verdad, me da igual cuánto\nvalgan tus rupias. Aquí a nadie\nle importa.', '¡Mira lo que hice!'),
        'it': ('A dire il vero, non mi importa\nquanto valgono le tue rupie.\nQui non importa a nessuno.', 'Guarda cosa ho fatto!'),
        'fr': ('À vrai dire, la valeur de tes\nrubis m’est égale. Ici, tout le\nmonde s’en fiche.', 'Regarde ce que j’ai fait !'),
    }
    welcome, look = greetings.get(language, greetings['en'])
    return {'Welcome': welcome, 'Look': look, 'Shield': smile,
            'Change': refund, 'Again': again, '0004': show}


def return_messages(language):
    return {k: v for k, v in messages(language).items() if k not in ('Again', '0004')}


def settings():
    import build_row
    import json
    return json.loads((build_row.MOD.parent / 'LakeHyliaHousing/housing.json').read_text())['flooded_wasteland']


def reveal(event, sea, prefix, following, *, build=False):
    from light_temple import wait
    import light_temple_realm_story as cinema
    import sky_course

    island = sea['palm_island']
    dune, camera = (island['crest'][k] for k in ('dune', 'camera'))
    sx, sz = island['seller_xz']
    x, z = dune['center_xz']
    level = sea['water_center'][1]
    # Stay on the pond side of the player's landing sight line. Fly over
    # the seller's shoulder to the eye point used to project the design.
    back = event.action(prefix + 'Restore', 'EventCamera', 'EventMoveCameraToSavePoint',
                        {'IsWaitEnd': True, 'MoveFrame': 0, 'CollisionInterpolateSkip': True,
                         'ReviseMode': 0, 'IsRestoreDoF': True}, cinema.fade(event, prefix + 'Return', 'In', following))
    hide = cinema.fade(event, prefix + 'Close', 'Out', back)
    hold = wait(event, prefix + 'Admire', camera['hold_frames'], hide)
    flight = cinema.shot(event, prefix + 'FlyToDune', dune['view_xyz'], [x, camera['target_y'], z],
                         camera['flight_frames'], camera['fovy'], hold)
    start = cinema.shot(event, prefix + 'Seller', [sx + 1.65, level + 3.85, sz - 3.5],
                        [sx, level + 2.65, sz], 0, 48., flight)
    if build:
        show = sky_course.flag(event, prefix + 'Show', ON_SAND, True, start)
        start = sky_course.flag(event, 'PlaceCrest', COMPLETE, True, show)
    return event.action(prefix + 'Save', 'EventCamera', 'EventTriggerCameraSavePoint', {}, start)


def surprise(event, cards):
    from evfl.util import make_index
    import sky_course as race

    sea = settings()
    cards['Change'].data.nxt = make_index(race.wallet(event, REFUND, None, prefix='Refund'))
    cards['Shield'].data.nxt = make_index(cards['Change'])
    cards['Look'].data.nxt = make_index(reveal(event, sea, 'Crest', cards['Shield'], build=True))
    cards['Welcome'].data.nxt = make_index(cards['Look'])
    return cards['Welcome']


def configure_return(chart):
    """Boot only on the return crossing. Ordinary sea arrivals stay independent."""
    from evfl.common import ActorIdentifier
    from evfl.util import make_index
    from light_temple import wait_for_loading
    import light_temple_realm_story as cinema
    import palm_island
    import sky_course as race
    import waystone_travel as travel

    # No boat or event starter crosses maps. Bind the resident at the landing.
    zora, = chart.actors
    zora.identifier = ActorIdentifier(palm_island.SELLER)
    del zora.params.data['ExceptionalBindType']
    cards = {card.name: card for card in chart.events}
    event = travel.EventGraph(chart)
    # Advance the clock under the arrival fade only for the first reveal.
    normal = cinema.fade(event, 'ReturnShore', 'In')
    show = cinema.fade(event, 'RevealShore', 'In', surprise(event, cards))
    dusk = event.action('SetDusk', 'EventWorldManagerController', 'EventTrigger_SetTime',
                        {'TimeHour': 19, 'TimeMin': 30}, show)
    first = race.check(event, 'OwnsIsland', palm_island.OWNED, dusk, normal)
    returned = race.check(event, 'AlreadyMade', COMPLETE, normal, first)
    reset = event.action('RestoreFreeCamera', 'EventCamera',
                         'EventTriggerSendReserveCameraResetMessageToPlayerCamera', {'CameraResetPolicy': 1}, returned)
    chart.entry_points[0].main_event = make_index(wait_for_loading(event, reset))
    zora.params.data['IsBindNearestActor'] = True


def configure(event, cards, visited, directions):
    import pond_round
    import sky_course as race

    sea = settings()
    again = reveal(event, sea, 'Revisit', None)
    pond_round.choice(cards['Again'], event, {0: again}, labels=(4, 2), default=1, name='ReplayChoice')
    # Also handle owners who travelled back by another route.
    returned = race.check(event, 'VisitedIsland', visited, surprise(event, cards), directions)
    return race.check(event, 'AlreadyMade', COMPLETE, cards['Again'], returned)


def dune_layout(dune, ground, model, api):
    """Project a vertical picture from the pond onto the rising sand beyond it."""
    # Interpolate the four neighbouring samples. A nearest-cell lookup
    # would leave a different gap under each stone on the steep slope.
    step = 250. / 1024

    def sand(u, v):
        x, z = (math.floor(q / step) * step for q in (u, v))
        fx, fz = (u - x) / step, (v - z) / step

        def row(at):
            return (1. - fx) * ground(x, at) + fx * ground(x + step, at)

        return (1. - fz) * row(z) + fz * row(z + step)

    cx, cz = dune['center_xz']
    cy = sand(cx, cz)
    ex, ey, ez = dune['view_xyz']
    center = [(model['ModelAabbMin'][k] + model['ModelAabbMax'][k]) / 2 for k in 'XYZ']
    # The gem's local +Z face points into the slope.
    center[2] = model['ModelAabbMax']['Z']

    def pose(col, row):
        # Looking south, screen right is -X. Cast through each pixel so
        # the high, distant rows are farther apart and the wings read level.
        dx = cx - ex - col * dune['pitch_m']
        dy = cy - ey + row * dune['pitch_m']
        dz = cz - ez
        lo, hi = .75, 1.4
        for _ in range(16):
            t = (lo + hi) / 2
            u, v = ex + t * dx, ez + t * dz
            h = sand(u, v)
            if h > ey + t * dy:
                hi = t
            else:
                lo = t
        if abs(h - ey - t * dy) > .005:
            raise ValueError(f'Crest ray misses the dune at {col}, {row}')
        sx = (sand(u + step, v) - sand(u - step, v)) / (2 * step)
        sz = (sand(u, v + step) - sand(u, v - step)) / (2 * step)
        tilt = [math.atan2(math.hypot(1., sx), sz), 0., math.atan(sx)]
        pivot = api.local_offset([u, h + .015, v], tilt, [-q for q in center])
        return pivot, tilt

    return [cx, cy, cz], pose


def add(config, level, ground, static, ids, maps, tables, resource, raw, api):
    from lake_details import place
    from pedestal_quest import presence

    # Keep the green material, without spin, collision or pickup.
    files, asset = api.static_props.make(ACTOR, SOURCE, None, tables, resource, raw, api,
                                         instance_headroom=0, radii=RADII)
    maps.update(files)
    model = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == ACTOR)
    scale = [1.] * 3
    center, pose = dune_layout(config['dune'], ground, model, api)
    if abs(center[1] - config['camera']['target_y']) > .01:
        raise ValueError('Aim the crest camera at the new dune centre')
    for j, row in enumerate(ROWS):
        for i, pixel in enumerate(row):
            if pixel != '#':
                continue
            col, up = i - len(row) // 2, (len(ROWS) - 1) / 2 - j
            pos, tilt = pose(col, up)
            place(static, ACTOR, f'{ACTOR}/{j}/{i}', pos, tilt, scale, *ids, api)
            static['Actors'][-1]['Presence'] = presence(ON_SAND)
    return dict(asset=asset, count=COUNT, refund=REFUND, flag=COMPLETE,
                center=center, dune=config['dune'], camera=config['camera'])
