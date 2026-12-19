"""The castle cook and three saved ingredients, independent of Link's trades."""
from copy import deepcopy
import math
from pathlib import Path

import castle_trial as trial
import character_talk as talk
from carpenter_prototype import BONFIRE, REWARD_MODEL
from community_hall import PLAYER_BARRIER, place_barrier
from lake_details import place
from lake_talk import make_speaker
import outfit_state as outfit
import pond_prize
import pond_round
import waystone_travel as travel

TAG = 'HyruleCastle_Inside'
COOK = TAG + '_Cook'
CAULDRON = BONFIRE
CAULDRON_DONOR = BONFIRE
CAULDRON_SCENE = 'Banc/GerudoValley/GerudoValley_Adult_Dynamic.bcett.byml.zs'
CAULDRON_HASH = 17033553374638243906
SPARE = TAG + '_Cauldron'
SPARE_DONOR = 'Land_Gerudo_FortressPotRoom_Cauldron_A_01'
SPARE_SCENE = 'Banc/GerudoFortress/GerudoFortress_Adult_Dynamic.bcett.byml.zs'
SPARE_HASH = 10301967572425986410
LID = TAG + '_CauldronLid'
LID_DONOR = 'Obj_GoronCity_LargePotLid_A_01'
LID_SCENE = 'Banc/GoronCity/GoronCity_Child_Static.bcett.byml.zs'
LID_HASH = 14870169061311182699
COOK_DONOR = 'Npc_Hylia_031_Child'
COOK_HASH = 9625513854061740615
COOK_SCENE = 'Banc/Market/Market_Child_Static.bcett.byml.zs'
IDLE = 'Act_Normal_Wait'
PACK_ACTORS = (COOK, SPARE, LID)
# Roles in castle_visitors, save slots, and actors used only for the item-get pose.
INGREDIENTS = {
    'Historian': ('Poison', 'Item_EyeDrop'),
    'Patron': ('DubiousRecipe', REWARD_MODEL),
    'Madam': ('FreshMeat', 'Item_PocketCucco'),
}
SAVE_FLAGS = tuple(TAG + '_Has' + key for key, _ in INGREDIENTS.values())
TEXT = {
    'en': (
        'Castle Cook', 'What shall we add to the soup?', 'Empty pockets, empty pot!\nAsk around. The guests might have something.', 'Not now',
        ('Poison', 'Dubious Recipe', 'Fresh Meat'),
        ('A strange bottle turned up beside the old shields.\nHere. Mind you don’t mistake it for cordial.',
         'I found this tucked into a book on royal banquets.\nThe ingredients are... unusual.',
         'I brought something fresh from the market.\nCould you take it to the cook, dear?'),
        ('In it goes! That bottle didn’t look like\nanything we stock in the pantry.',
         'Let’s see what this recipe says...\nOh. Is that a measurement or a warning?',
         'Fresh from the market!\nNow that smells like supper.')),
    'de': (
        'Schlosskoch', 'Was geben wir in die Suppe?', 'Leere Taschen, leerer Topf!\nFrag doch mal die Gäste.', 'Jetzt nicht',
        ('Gift', 'Dubioses Rezept', 'Frisches Fleisch'),
        ('Das Fläschchen lag bei den alten Schilden.\nHier. Nicht mit Sirup verwechseln!',
         'Das steckte in einem Buch über königliche Feste.\nDie Zutaten sind ... ungewöhnlich.',
         'Ich habe etwas Frisches vom Markt mitgebracht.\nBringst du es bitte dem Koch?'),
        ('Hinein damit! So eine Flasche gibt es\nin unserer Vorratskammer nicht.',
         'Sehen wir mal, was da steht ...\nIst das eine Mengenangabe oder eine Warnung?',
         'Frisch vom Markt!\nJetzt riecht es nach Abendessen!')),
    'fr': (
        'Cuisinier du château', 'Que met-on dans la soupe ?', 'Poches vides, marmite vide !\nVa donc demander aux invités.', 'Pas maintenant',
        ('Poison', 'Recette suspecte', 'Viande fraîche'),
        ('J’ai trouvé cette fiole près des boucliers.\nTiens. Ne la confonds pas avec du sirop !',
         'Cette recette était dans un livre sur\nles banquets royaux. Les ingrédients\nsont... surprenants.',
         'Je reviens du marché. Pourrais-tu porter\nceci au cuisinier, mon enfant ?'),
        ('Et hop ! Je n’ai jamais vu une bouteille\ncomme ça dans notre réserve.',
         'Voyons cette recette...\nC’est une dose ou un avertissement ?',
         'Tout droit du marché !\nÇa sent déjà bon le dîner.')),
    'es': (
        'Cocinero del castillo', '¿Qué le echamos a la sopa?', '¡Bolsillos vacíos, olla vacía!\nPregunta a los invitados.', 'Ahora no',
        ('Veneno', 'Receta sospechosa', 'Carne fresca'),
        ('Encontré este frasco junto a los escudos.\nToma. ¡No lo confundas con el jarabe!',
         'La encontré en un libro de banquetes\nreales. Los ingredientes son... curiosos.',
         'Traigo algo fresco del mercado.\n¿Se lo llevas al cocinero, cariño?'),
        ('¡A la olla! Nunca había visto un frasco\nasí en la despensa.',
         'Veamos qué dice la receta...\n¿Es una medida o una advertencia?',
         '¡Directo del mercado!\nEsto ya huele a cena.')),
    'it': (
        'Cuoco del castello', 'Cosa mettiamo nella zuppa?', 'Tasche vuote, pentola vuota!\nProva a chiedere agli ospiti.', 'Non ora',
        ('Veleno', 'Ricetta sospetta', 'Carne fresca'),
        ('Ho trovato questa boccetta vicino\nai vecchi scudi. Tieni. Non scambiarla\nper sciroppo!',
         'Era in un libro sui banchetti reali.\nGli ingredienti sono... insoliti.',
         'Ho preso una cosa fresca al mercato.\nLa porteresti al cuoco, per favore?'),
        ('Dentro! Non ho mai visto una bottiglia\ndel genere in dispensa.',
         'Vediamo cosa dice la ricetta...\nÈ una dose o un avvertimento?',
         'Direttamente dal mercato!\nOra sì che si sente profumo di cena.')),
}


def cook_messages(language):
    _, prompt, empty, cancel, names, _, replies = TEXT.get(language, TEXT['en'])
    return {'Empty': empty, **{f'Menu{mask}': prompt for mask in range(1, 8)},
            **{f'Used{i}': card for i, card in enumerate(replies)},
            **{f'{i:04d}': talk.choice_period(name) for i, name in enumerate((*names, cancel), 1)}}


def guest_messages(role, language):
    index = tuple(INGREDIENTS).index(role)
    *_, names, intros, _ = TEXT.get(language, TEXT['en'])
    opening = '¡' if language == 'es' else ''
    space = '\u00a0' if language == 'fr' else ''
    return {'Gift': intros[index], 'Received': f'{opening}{names[index]}{space}!'}


def configure_guest(chart, role, actor):
    from evfl.common import ActorIdentifier
    from evfl.util import make_index, make_rindex

    if role not in INGREDIENTS:
        return talk.name_dialogue(chart, actor)
    card, received = chart.events[-2:]
    chart.events[-3].data.nxt = make_index(None)
    greeting = chart.events[0]
    event = travel.EventGraph(chart)
    key, model = INGREDIENTS[role]
    flag = TAG + '_Has' + key
    save = event.action('SaveGift' + key, 'GameSystemActor', 'EventTriggerRequestAutoSave', {})
    granted = outfit.write_flag(event, 'Keep' + key, flag, True, save)
    presentation = pond_prize.present(event, received, model, key, granted)
    card.data.nxt = make_index(presentation)
    branch = event.switch('AlreadyHave' + key, 'GameDataActor', 'EventQueryIsGameDataBool',
                          {0: greeting, 1: card}, {'GameDataName': flag, 'Index': -1})
    chart.entry_points[0].main_event = make_index(branch)
    talk.name_dialogue(chart, actor, cards=[e for e in chart.events if e is not received])
    system = deepcopy(chart.actors[0])
    system.identifier = ActorIdentifier('SystemTextNPC')
    del system.params.data['ExceptionalBindType']
    chart.actors.append(system)
    received.data.actor = make_rindex(system)
    received.data.actor_action = make_rindex(system.actions[0])


def configure_cook(chart):
    from evfl.util import make_index

    cards = {card.name: card for card in chart.events}
    event = travel.EventGraph(chart)
    answers = []
    for i, flag in enumerate(SAVE_FLAGS):
        save = event.action(f'SaveSoup{i}', 'GameSystemActor', 'EventTriggerRequestAutoSave', {}, cards[f'Used{i}'])
        answers.append(outfit.write_flag(event, f'UseIngredient{i}', flag, False, save))
        cards[f'Used{i}'].data.nxt = make_index(None)

    for mask in range(1, 8):
        picked = [i for i in range(3) if mask & (1 << i)]
        pond_round.choice(cards[f'Menu{mask}'], event, {slot: answers[i] for slot, i in enumerate(picked)},
                          labels=tuple(i + 1 for i in picked) + (4,), default=len(picked), name=f'Choose{mask}')
    cards['Empty'].data.nxt = make_index(None)

    def offer(index, mask):
        if index == len(SAVE_FLAGS):
            return cards[f'Menu{mask}'] if mask else cards['Empty']
        return event.switch(f'CheckIngredient{index}_{mask}', 'GameDataActor', 'EventQueryIsGameDataBool',
                            {0: offer(index + 1, mask | (1 << index)), 1: offer(index + 1, mask)},
                            {'GameDataName': SAVE_FLAGS[index], 'Index': -1})

    chart.entry_points[0].main_event = make_index(offer(0, 0))
    talk.name_dialogue(chart, COOK)


def compile_assets(destination):
    messages = cook_messages('en')
    cards = tuple(k for k in messages if not k.isdecimal())
    talk.compile_assets(COOK, destination, talk.message_file(COOK), cards,
                        interaction=talk.interaction_graph(COOK, COOK, command=IDLE), configure=configure_cook)


def add(static, dynamic, plan, layout, used, srts, maps, tables, resource, raw, api, radii):
    donor, = (a for a in api.byml.loads(raw(COOK_SCENE))['Actors'] if a['Hash'] == COOK_HASH)
    native, = (a for a in api.byml.loads(raw(CAULDRON_SCENE))['Actors'] if a['Hash'] == CAULDRON_HASH)
    if donor['Gyaml'] != COOK_DONOR or native['Gyaml'] != CAULDRON:
        raise ValueError('Unexpected cook or carpenter cauldron donor')
    compiled = {p: (talk.ASSETS / Path(p).name).read_bytes() for p in (f'AI/{COOK}.root.ainb', talk.flow_path(COOK))}
    maps.update(make_speaker(COOK, COOK_DONOR, 'Npc_Hylia_MN_0XX_Tgt_0', IDLE, compiled, tables, resource, raw, api,
                             front_talk=True, tight_talk=True, talk_radius_scale=.72))

    east = plan['wings']['East']['trial']['rooms'][trial.CHEST_ROOM]
    x, z = (sum(east['bounds'][k][i] for k in ('min', 'max')) / 2 for i in (0, 2))
    # The center tile is at the room origin. The dropped chest and
    # storage bays are higher than the tile the cook is standing on.
    floor = east['position'][1]
    # Transfer the native Triforce point with the east copy's half-turn.
    # This point is only a floor motif here. The west Lullaby stays intact.
    from castle_bedroom import ROOM_HASH, ROOM_SCENE, SONG_HASH, SONG_SCENE

    room, = (a for a in api.byml.loads(raw(ROOM_SCENE))['Actors'] if a['Hash'] == ROOM_HASH)
    mark, = (a for a in api.byml.loads(raw(SONG_SCENE))['Actors'] if a['Hash'] == SONG_HASH)
    delta = [a - b for a, b in zip(mark['Translate'], room['Translate'], strict=True)]
    motif = api.local_offset(east['position'], [0., east['rotation'][1] - room['Rotate'][1], 0.], delta)
    cx, cz = layout['cook_offset_from_mark_xz']
    cook = place(dynamic, COOK, COOK, [motif[0] + cx, floor + .006, motif[2] + cz],
                 [0., -math.pi / 2, 0.], [1.] * 3, used, srts, api)

    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    model = models[CAULDRON]
    scale = [layout['cauldron_scale']] * 3
    rot = [0.] * 3
    center = motif[::2]
    at = api.static_props.fit(model, center, floor + .006, rot, scale, api)
    pot = place(static, CAULDRON, TAG + '_WorkingCauldron', at, rot, scale, used, srts, api)
    bounds = api.market_groups.bounds(model, rot, scale, at, api)
    # Keep the native boiling actor and its effect/animation components.
    # As in the camp, put a small solid body wholly inside the bowl.
    body = ([center[0] - .48, floor + .17, center[1] - .48],
            [center[0] + .48, floor + .88, center[1] + .48])
    collision = place_barrier(dynamic, PLAYER_BARRIER, TAG + '/CauldronCollision', body, used, srts, api)
    def accessory(actor, source, scene, source_hash, xyz, scale, shape):
        donor, = (a for a in api.byml.loads(raw(scene))['Actors'] if a['Hash'] == source_hash)
        if donor['Gyaml'] != source:
            raise ValueError(f'Unexpected spare cauldron accessory {source}')
        output, asset = api.static_props.make(actor, source, shape, tables, resource, raw, api, radii=radii)
        maps.update(output)
        model = models[source]
        at = api.static_props.fit(model, xyz[::2], xyz[1], rot, scale, api)
        piece = place(static, actor, actor, at, rot, scale, used, srts, api)
        return dict(piece, **asset, bounds=api.market_groups.bounds(model, rot, scale, at, api),
                    source_scene=scene, source_hash=source_hash)

    # Reuse the now-empty previous model with no fire or effect actor.
    sx, sz = layout['spare_offset_xz']
    spare = accessory(SPARE, SPARE_DONOR, SPARE_SCENE, SPARE_HASH, [x + sx, floor + .006, z + sz],
                      [1.30] * 3, SPARE_DONOR + '__Physical')
    crate = max((p for p in plan['furniture']['rooms']['treasury']['storage'] if p['role'] == 'Crate'),
                key=lambda p: p['position'][0])
    crate_bounds = crate['bounds']
    lid_center = [(crate_bounds['min'][0] + crate_bounds['max'][0]) / 2, crate_bounds['max'][1] + .006,
                  (crate_bounds['min'][2] + crate_bounds['max'][2]) / 2]
    lid = accessory(LID, LID_DONOR, LID_SCENE, LID_HASH, lid_center, [.36, .44, .36], None)
    lid['support'] = crate['hash']

    glow = dict(name=TAG + '_CauldronGlow', position=[center[0], floor + .42, center[1]])
    return dict(cook=dict(cook, actor=COOK, source_actor=COOK_DONOR, source_scene=COOK_SCENE, source_hash=COOK_HASH),
                cauldron=dict(pot, actor=CAULDRON, source_actor=CAULDRON_DONOR, source_scene=CAULDRON_SCENE,
                              source_hash=CAULDRON_HASH, bounds=bounds, physical=True),
                floor_y=floor, triforce=dict(position=motif, source_scene=SONG_SCENE, source_hash=SONG_HASH),
                collision=collision, glow=glow, spare=spare, lid=lid,
                ingredients={role: dict(flag=flag, presentation=model)
                             for (role, (_, model)), flag in zip(INGREDIENTS.items(), SAVE_FLAGS, strict=True)})
