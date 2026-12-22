"""A quiet visit to the Mirage Sea tent in the castle courtyard timeline."""
from functools import partial
import math
from pathlib import Path

import character_talk as talk
import light_temple_zelda as temple

ZELDA = 'MirageSea_YoungPrincess'
IMPA = 'MirageSea_CourtyardImpa'
VISITORS = (ZELDA, IMPA)
CAUTION = {'en': 'Be careful, child.', 'de': 'Sei vorsichtig, mein Kind.',
           'es': 'Ten cuidado, pequeña.', 'fr': 'Sois prudente, mon enfant.',
           'it': 'Fa’ attenzione, piccola.'}
TEXT = {
    'en': (
        ('Link! How did you find us so fast?\nIf you could do it... what if he\nfinds us, too?',
         'Please, go to the Temple of Time.\nPlay the Song of Time there on\nthe Ocarina I gave you.'),
        ('It was only yesterday that I saw\nyou in the castle courtyard.',
         'Look at me, Link.\nThose are not the eyes I saw\nin that courtyard.',
         'It feels like years have passed\nfor you. How many, I wonder?')),
    'de': (
        ('Link! Du hast uns so schnell\ngefunden! Was, wenn er uns\nauch findet?',
         'Bitte, geh zur Zitadelle der Zeit.\nSpiel dort die Hymne der Zeit\nauf meiner Okarina.'),
        ('Erst gestern habe ich dich\nim Schlosshof gesehen.',
         'Sieh mich an, Link.\nDas sind nicht die Augen, die\nich gestern dort gesehen habe.',
         'Wie viel Zeit ist für dich\nvergangen?')),
    'es': (
        ('¡Link! ¿Cómo nos encontraste tan\npronto? ¿Y si él también nos\nencuentra?',
         'Ve al Templo del Tiempo. Toca\nallí la Canción del Tiempo con\nla ocarina que te di.'),
        ('Apenas ayer te vi en el patio\ndel castillo.',
         'Mírame, Link. Esos no son los\nojos que vi en el patio.',
         '¿Cuánto tiempo ha pasado\npara ti?')),
    'fr': (
        ('Link ! Tu nous as déjà trouvées ?\nEt si lui aussi nous retrouvait\naussi vite ?',
         'Va au Temple du Temps. Joue le\nChant du Temps avec l’ocarina\nque je t’ai donné.'),
        ('Hier encore, je te voyais dans\nla cour du château.',
         'Regarde-moi, Link. Ce ne sont plus\nles yeux que j’ai vus dans la cour.',
         'Combien de temps s’est écoulé\npour toi ?')),
    'it': (
        ('Link! Ci hai già trovate?\nE se anche lui ci trovasse\ncosì in fretta?',
         'Va’ al Santuario del Tempo.\nSuona la Canzone del Tempo con\nl’ocarina che ti ho dato.'),
        ('Ti ho visto solo ieri nel\ncortile del castello.',
         'Guardami, Link. Questi non sono\ngli occhi che ho visto nel cortile.',
         'Quanto tempo è passato per te?')),
}


def messages(language):
    pages = {actor: talk.pages_table(lines) for actor, lines in zip(VISITORS, TEXT.get(language, TEXT['en']))}
    pages[IMPA]['Caution'] = CAUTION.get(language, CAUTION['en'])
    return pages


def impa_dialogue(chart):
    from evfl.util import make_index
    import outfit_state
    import waystone_travel as travel

    talk.keep_dialogue_pose(chart, temple.IDLE)
    link, caution = chart.events[0], chart.events[-1]
    chart.events[-2].data.nxt = make_index(None)
    event = travel.EventGraph(chart)
    for flag in (outfit_state.ACTIVE, outfit_state.PLAY_ZELDA):
        link = event.switch('Check_' + flag, 'GameDataActor', 'EventQueryIsGameDataBool',
                            {0: caution, 1: link}, {'GameDataName': flag, 'Index': -1})
    chart.entry_points[0].main_event = make_index(link)


def compile_assets(destination):
    for actor, pages in messages('en').items():
        configure = impa_dialogue if actor == IMPA else partial(talk.keep_dialogue_pose, command=temple.IDLE)
        talk.compile_assets(actor, destination, talk.message_file(actor), tuple(pages),
                            interaction=talk.interaction_graph(actor, actor, command=temple.IDLE),
                            configure=configure)


def place_visitors(tent, static, ids, maps, tables, resource, raw, api):
    from lake_details import place
    import kings_second_helping_layout as castle
    import lake_talk

    # These are ordinary living people. Do not bind the translucent adult
    # quest guide or reuse her event, trial state or homecoming dialogue.
    x, y, z = tent['center']
    for actor, source, shape, at, yaw in (
        (ZELDA, temple.DONORS[temple.CHILD][0], temple.SHAPES[temple.CHILD], [x + 1.65, y + .02, z - .9], -.45),
        (IMPA, castle.DONORS['Impa'][1], castle.CIVILIAN_BODIES['Impa'][0],
         [x - 3.2, y, z + 12.8], math.radians(46.)),
    ):
        compiled = {path: (talk.ASSETS / Path(path).name).read_bytes()
                    for path in (talk.flow_path(actor), f'AI/{actor}.root.ainb')}
        maps.update(lake_talk.make_speaker(actor, source, shape, temple.IDLE, compiled,
                                           tables, resource, raw, api, close_talk=True))
        item = place(static, actor, actor, at, [0., yaw, 0.], [1.] * 3, *ids, api)
        static['Actors'][-1]['Name'] = actor
        tent['story'][actor] = dict(item, actor=actor, source_actor=source, collision_shape=shape)
