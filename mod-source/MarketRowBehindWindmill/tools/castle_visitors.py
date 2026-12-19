"""Private Castle Town guests with repeatable conversations and no stock schedules."""
from functools import partial
import math
from pathlib import Path

import character_talk as talk
import castle_kitchen as kitchen
import castle_cat
from lake_details import place
from lake_talk import make_speaker
from pond_playarea import HOST_HASH, HOST_IDLE, HOST_SHAPE, HOST_SOURCE, host_name


TAG = 'HyruleCastle_Inside_Visitor'
SOURCE_SCENE = 'Banc/Market/Market_Child_Static.bcett.byml.zs'
LIBRARY_SHOPPER = 'Npc_Hylia_033_Child'
LIBRARY_SHOPPER_HASH = 3850671180205290443
# Donor, stock hash, body shape, idle, floor offset XZ, and where the guest looks.
GUESTS = {
    'Historian': (LIBRARY_SHOPPER, LIBRARY_SHOPPER_HASH, 'Npc_Hylia_MN_0XX_Tgt_0',
                  'Act_Normal_Wait', (-14.6, -37.5), (-11.6, -36.8)),
    'Patron': ('Npc_Hylia_064_Child', 11158873521410576753, 'Npc_Hylia_WO_cct_Standing',
               'Act_Normal_Wait', (-13.9, -32.4), (-11.8, -33.2)),
    # Match Lady Brinna's less familiar town model in the quest maps.
    'Madam': ('Npc_Hylia_062_Child', 16514655807344123642, 'Npc_Hylia_WN_cct_Standing',
              'Act_Normal_Wait', (14.2, -38.8), (14.4, -35.6)),
    'HammerHost': (HOST_SOURCE, HOST_HASH, HOST_SHAPE, HOST_IDLE, (15.8, -28.35), (13.8, -30.)),
}
def before_actor(role):
    return TAG + role + 'Before' if role in kitchen.INGREDIENTS else None


PACK_ACTORS = (castle_cat.CAT, *[TAG + role for role in GUESTS], *filter(None, map(before_actor, GUESTS)))
TEXT = {
    'en': (
        ('Castle Historian', 'The captain asked me to name the old shields.\nI’ve read about them since I was your height!',
         'See that nick in the rim?\nThe books say battle. I say he dropped it.'),
        ('Lady of the Book Guild', 'I’ve come to give the royal library some books.\nMy trademark is a ribbon on every spine.',
         'Now, which shelf did I put them on?\nOh dear. I may have to read them all again.'),
        ('Castle Town Madam', 'The steward asked me to choose the dishes\nfor tonight’s feast. I’m counting seats first.',
         'One plate for every guest, and one under\nmy chair. Don’t tell the steward, dear.'),
        (None, 'The captain invited me to show his knights\nhow we swing a hammer at Lake Hylia.',
         'I’m looking for somewhere to set the pots.\nNothing priceless! I learned that last time.'),
    ),
    'de': (
        ('Schlosshistoriker', 'Der Hauptmann möchte wissen, wem die\nalten Schilde gehörten. Ich kenne sie aus Büchern!',
         'Siehst du die Kerbe am Rand? Laut Buch\nwar’s eine Schlacht. Ich sag, er ließ ihn fallen.'),
        ('Dame der Büchergilde', 'Ich bringe der Schlossbibliothek ein paar Bücher.\nMeine erkennst du am Band auf dem Rücken.',
         'In welches Regal habe ich sie nur gestellt?\nAch je. Dann lese ich sie wohl alle noch mal.'),
        ('Dame aus Hyrule-Stadt', 'Der Haushofmeister bat mich, das Geschirr\nfürs Fest zu wählen. Erst zähle ich die Plätze.',
         'Ein Teller für jeden Gast und einer unter\nmeinem Stuhl. Verrat mich nicht, ja?'),
        (None, 'Der Hauptmann hat mich eingeladen. Ich soll\nden Rittern zeigen, wie wir am Hylia-See hämmern.',
         'Ich suche noch einen Platz für die Krüge.\nKeine kostbaren! Daraus hab ich gelernt.'),
    ),
    'fr': (
        ('Historien du château', 'Le capitaine veut identifier les vieux boucliers.\nJe lis à leur sujet depuis que j’ai ta taille !',
         'Tu vois cette encoche ? Le livre dit « bataille ».\nÀ mon avis, il l’a fait tomber.'),
        ('Dame de la guilde des livres', 'J’apporte des livres pour la bibliothèque royale.\nLes miens ont tous un ruban sur le dos.',
         'Sur quelle étagère les ai-je rangés ?\nZut. Il va falloir tous les relire.'),
        ('Dame de la cité d’Hyrule', 'L’intendant m’a chargée de choisir la vaisselle\ndu banquet. Je compte d’abord les places.',
         'Une assiette par invité et une sous ma chaise.\nPas un mot à l’intendant, mon petit.'),
        (None, 'Le capitaine veut que je montre à ses chevaliers\ncomment on manie le marteau au lac Hylia.',
         'Je cherche où poser les jarres.\nPas de pièces de valeur ! Une fois, ça suffit.'),
    ),
    'es': (
        ('Historiador del castillo', 'El capitán quiere que identifique los escudos.\n¡Leo sobre ellos desde que era de tu estatura!',
         '¿Ves la muesca? El libro dice que fue en batalla.\nYo digo que se le cayó.'),
        ('Dama del gremio de libreros', 'Traigo unos libros para la biblioteca real.\nLos míos tienen una cinta en el lomo.',
         '¿En qué estante los habré dejado?\nVaya. Me tocará leerlos todos otra vez.'),
        ('Dama de la Ciudadela', 'El mayordomo me pidió que eligiera la vajilla\ndel banquete. Primero cuento los asientos.',
         'Un plato por invitado y otro bajo mi silla.\nNo se lo digas al mayordomo, por favor.'),
        (None, 'El capitán quiere que enseñe a sus caballeros\ncómo usamos el martillo en el lago Hylia.',
         'Busco dónde poner las vasijas.\n¡Nada de porcelana fina! Ya aprendí la lección.'),
    ),
    'it': (
        ('Storico del castello', 'Il capitano mi ha chiesto di riconoscere\ni vecchi scudi. Li studio da quando ero alto come te!',
         'Vedi quella tacca? Il libro dice che fu in battaglia.\nPer me gli è caduto di mano.'),
        ('Dama della gilda dei libri', 'Porto qualche libro alla biblioteca reale.\nI miei hanno sempre un nastro sul dorso.',
         'Su quale scaffale li avrò lasciati?\nOh, li rileggerò tutti volentieri.'),
        ('Dama della città di Hyrule', 'Il maggiordomo mi ha chiesto di scegliere\ni piatti per il banchetto. Prima conto i posti.',
         'Un piatto per ospite e uno sotto la mia sedia.\nNon dirlo al maggiordomo, mi raccomando.'),
        (None, 'Il capitano vuole che insegni ai suoi cavalieri\ncome usiamo il martello al lago Hylia.',
         'Cerco un posto per le giare.\nNiente di prezioso! L’altra volta mi è bastata.'),
    ),
}


def messages(language):
    pages = {castle_cat.CAT: castle_cat.pages(language)}
    for role, (_, *cards) in zip(GUESTS, TEXT.get(language, TEXT['en']), strict=True):
        base = talk.pages_table(cards)
        before = before_actor(role)
        pages[TAG + role] = base | (kitchen.guest_messages(role, language) if before else {})
        if before:
            pages[before] = base
    return pages


def names(language):
    names = {castle_cat.CAT + '_Name': castle_cat.TEXT.get(language, castle_cat.TEXT['en'])[0]}
    for role, (name, *_) in zip(GUESTS, TEXT.get(language, TEXT['en']), strict=True):
        names[TAG + role + '_Name'] = name or host_name(language)
        if before := before_actor(role):
            names[before + '_Name'] = name or host_name(language)
    return names


def compile_assets(destination):
    castle_cat.compile_assets(destination)
    english = messages('en')
    for role, (_, _, _, idle, _, _) in GUESTS.items():
        actor = TAG + role
        talk.compile_assets(actor, destination, talk.message_file(actor), tuple(english[actor]),
                            interaction=talk.interaction_graph(actor, actor, command=idle),
                            configure=partial(kitchen.configure_guest, actor=actor, role=role))
        if before := before_actor(role):
            talk.compile_assets(before, destination, talk.message_file(before), tuple(english[before]),
                                interaction=talk.interaction_graph(before, before, command=idle),
                                configure=partial(talk.name_dialogue, speaker=before))


def add(dynamic, origin, used, srts, maps, tables, resource, raw, api):
    stock = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(SOURCE_SCENE))['Actors']}
    guests = {}
    for role, (native, marker, shape, idle, (x, z), (fx, fz)) in GUESTS.items():
        actor = TAG + role
        if stock.get(marker) != native:
            raise ValueError(f'Unexpected Castle Town visitor donor {native}')
        for variant in filter(None, (actor, before_actor(role))):
            compiled = {path: (talk.ASSETS / Path(path).name).read_bytes()
                        for path in (f'AI/{variant}.root.ainb', talk.flow_path(variant))}
            maps.update(make_speaker(variant, native, shape, idle, compiled, tables, resource, raw, api,
                                     front_talk=True, tight_talk=True, talk_radius_scale=.72))
        yaw = math.atan2(fx - x, fz - z)
        position = [origin[0] + x, origin[1] + .025, origin[2] + z]
        guest = place(dynamic, actor, f'{TAG}/{role}', position, [0., yaw, 0.], [1.] * 3, used, srts, api)
        guests[role] = dict(guest, actor=actor, source_actor=native, source_hash=marker, source_scene=SOURCE_SCENE,
                            collision_shape=shape, idle=idle, event=talk.event_name(actor),
                            message_file=talk.message_file(actor) + '.msbt')
    return guests
