"""Private coats and perches for the castle and community hall cats."""
import math
import struct
from pathlib import Path
from textwrap import fill

import character_talk as talk
from lake_details import place
from lake_talk import make_speaker

CAT = 'HyruleCastle_Inside_ThroneCat'
HALL_CAT = 'LakeHyliaHousing_HallCat'
SOURCE = 'Animal_Cat'
ALBEDO = 'Mt_Body_Animal_Cat_Alb'
GRAY_ALBEDO = 'Mt_Body_Diego_Gray_Alb'
WHITE_ALBEDO = 'Mt_Body_Hall_White_Alb'
STOCK_MODEL = f'Model/{SOURCE}.{SOURCE}.bfres.zs'
STOCK_TEXTURE = f'Tex/{ALBEDO}.bntx.zs'
MODEL = f'Model/{SOURCE}.{CAT}.bfres.zs'
TEXTURE = f'Tex/{GRAY_ALBEDO}.bntx.zs'
HALL_MODEL = f'Model/{SOURCE}.{HALL_CAT}.bfres.zs'
HALL_TEXTURE = f'Tex/{WHITE_ALBEDO}.bntx.zs'
SHOP = 'Banc/KakarikoVillage/KakarikoVillage_Adult_Static.bcett.byml.zs'
SELLER = 'Npc_Hylia_053_Adult'
SELLER_HASH = 10539403194818447006
# Each audience opens with the cat. The other two cards belong to Zelda.
# A is the first playable visit. B is the day before it.
TEXT = {
    'en': ('Castle Cat', {
        'Home': ('Mrrp?',
                 'You may sit there. But when I was little, I had to practise getting onto that seat without showing my knees.',
                 'You just put a leg over your head in front of the entire court.'),
        'A': ('Miaow!',
              'Diego, I know that smell. You’ve been sleeping in the delivery baskets again.',
              'Last winter Raald ordered twelve trout. Eleven arrived, along with one very heavy cat.'),
        'B': ('Prrrrr...',
              'Yesterday you had a smear of pumpkin on your nose. Oh! That’s tomorrow.',
              'If I wash it off now, will you still have it then?'),
        'C': ('Mrrrow?',
              'You can pretend you’re asleep, Diego. I know you’re watching that Gerudo on her rounds.',
              'Every time she turns, your head swings with her earrings. Both targets locked on, hm?'),
        'D': ('Mew.',
              'At a royal feast, the first serving goes to the guest of honour.',
              'You can stop putting your paw on the seating chart. I know where you sit.'),
    }),
    'de': ('Schlosskatze', {
        'Home': ('Mrrp?',
                 'Du darfst da sitzen. Als ich klein war, musste ich üben, auf den Thron zu klettern, ohne die Knie zu zeigen.',
                 'Und du streckst dir vor dem ganzen Hof ein Bein hinter den Kopf.'),
        'A': ('Miau!',
              'Diego, den Geruch kenne ich. Du hast wieder in den Lieferkörben geschlafen.',
              'Letzten Winter bestellte Raald zwölf Forellen. Es kamen elf Forellen und ein sehr schwerer Kater.'),
        'B': ('Schnurrr...',
              'Gestern hattest du Kürbis an der Nase. Ach! Das ist ja erst morgen.',
              'Wenn ich ihn jetzt wegwische, hast du ihn dann morgen noch?'),
        'C': ('Miauu?',
              'Tu nicht so, als würdest du schlafen, Diego. Du beobachtest doch die Gerudo auf ihrem Rundgang.',
              'Bei jeder Wende schwingt dein Kopf mit ihren Ohrringen mit. Beide fest im Visier, was?'),
        'D': ('Miau.',
              'Beim Festmahl bekommt der Ehrengast die erste Portion.',
              'Du kannst die Pfote vom Sitzplan nehmen. Ich weiß, wo du sitzt.'),
    }),
    'fr': ('Chat du château', {
        'Home': ('Mrrp ?',
                 'Tu peux rester là. Petite, j’ai dû apprendre à grimper sur ce trône sans montrer mes genoux.',
                 'Et toi, tu te passes la patte derrière la tête devant toute la cour.'),
        'A': ('Miaou !',
              'Diego, je reconnais cette odeur. Tu as encore dormi dans les paniers de provisions.',
              'L’hiver dernier, Raald a commandé douze truites. On lui en a livré onze et un chat très lourd.'),
        'B': ('Ronron...',
              'Hier, tu avais de la citrouille sur le nez. Oh ! C’est demain, ça.',
              'Si je te l’enlève maintenant, en auras-tu encore demain ?'),
        'C': ('Miaou ?',
              'Tu fais semblant de dormir, Diego. Je sais que tu guettes cette Gerudo qui fait sa ronde.',
              'Quand elle tourne, ta tête se balance au rythme de ses boucles d’oreilles. Les deux en vue, hein ?'),
        'D': ('Miaou.',
              'Au banquet royal, on sert en premier l’invité d’honneur.',
              'Tu peux retirer ta patte du plan de table. Je sais où tu es assis.'),
    }),
    'es': ('Gato del castillo', {
        'Home': ('¿Mrrp?',
                 'Puedes quedarte ahí. De pequeña tuve que practicar cómo subir al trono sin enseñar las rodillas.',
                 'Y tú te pones una pata detrás de la cabeza delante de toda la corte.'),
        'A': ('¡Miau!',
              'Diego, conozco ese olor. Has vuelto a dormir en las cestas de provisiones.',
              'El invierno pasado Raald pidió doce truchas. Llegaron once y un gato muy pesado.'),
        'B': ('Rrrrr...',
              'Ayer tenías calabaza en la nariz. ¡Ah! Eso es mañana.',
              'Si te la limpio ahora, ¿la tendrás mañana?'),
        'C': ('¿Miauu?',
              'No te hagas el dormido, Diego. Sé que estás mirando a esa gerudo mientras hace la ronda.',
              'Cada vez que gira, tu cabeza se mueve al compás de sus pendientes. ¿Los tienes en la mira?'),
        'D': ('Miau.',
              'En un banquete real se sirve primero al invitado de honor.',
              'Ya puedes quitar la pata del plano de la mesa. Sé dónde te sientas.'),
    }),
    'it': ('Gatto del castello', {
        'Home': ('Mrrp?',
                 'Puoi stare lì. Da piccola dovevo esercitarmi a salire sul trono senza mostrare le ginocchia.',
                 'E tu ti metti una zampa dietro la testa davanti a tutta la corte.'),
        'A': ('Miao!',
              'Diego, conosco questo odore. Hai dormito di nuovo nelle ceste delle provviste.',
              'Lo scorso inverno Raald ordinò dodici trote. Ne arrivarono undici e un gatto molto pesante.'),
        'B': ('Prrrr...',
              'Ieri avevi della zucca sul naso. Oh! Ma quello è domani.',
              'Se te la tolgo ora, ce l’avrai ancora domani?'),
        'C': ('Miaooo?',
              'Fingi pure di dormire, Diego. Lo so che stai guardando quella Gerudo di ronda.',
              'Ogni volta che si gira, la tua testa dondola con i suoi orecchini. Li hai nel mirino, eh?'),
        'D': ('Miao.',
              'Al banchetto reale si serve per primo l’ospite d’onore.',
              'Puoi togliere la zampa dal piano dei posti. So dove ti siedi.'),
    }),
}


def highlight_name(line):
    from character_dialogue import colored_text
    if 'Diego' not in line:
        return line
    return line.encode('utf-8').replace(b'Diego', colored_text('Diego', 0))


def pages(language):
    return {f'{visit}{i}': highlight_name(fill(line, 38, break_on_hyphens=False))
            for visit, lines in TEXT.get(language, TEXT['en'])[1].items()
            for i, line in enumerate(lines, 1)}


def configure(chart):
    from evfl.util import make_index
    from carpenter_construction import CURRENT_BANC
    import kings_second_helping as story

    cards = {card.name: card for card in chart.events}
    for visit in TEXT['en'][1]:
        turn = [cards[f'{visit}{i}'] for i in range(1, 4)]
        talk.name_dialogue(chart, CAT, cards=turn[:1])
        talk.name_dialogue(chart, story.actor('Zelda'), cards=turn[1:])
        turn[-1].data.nxt = make_index(None)
    event = story.travel.EventGraph(chart)
    entry = cards['Home1']
    for visit, (area, _) in story.VISITS.items():
        entry = event.switch('InCastle' + visit, 'GameDataActor', 'EventQueryIsGameDataString64',
                             {0: cards[visit + '1'], 1: entry},
                             {'GameDataName': CURRENT_BANC, 'Index': -1, 'Value': area})
    chart.entry_points[0].main_event = make_index(entry)


def compile_assets(destination):
    talk.compile_assets(CAT, destination, talk.message_file(CAT), tuple(pages('en')),
                        interaction=talk.interaction_graph(CAT, CAT, command='Wait'), configure=configure)


def coat_texture(texture, albedo, channel):
    """Route one BNTX source to RGB, retaining alpha and every mip."""
    return map_albedo(texture, ALBEDO, albedo, (channel,) * 3)


def map_albedo(texture, source, target, rgb):
    """Remap the color channels of one private BNTX, preserving alpha and mip data."""
    if texture[:4] != b'BNTX' or struct.unpack_from('<I', texture, 0x24)[0] != 1:
        raise ValueError('Expected one albedo texture')
    table, = struct.unpack_from('<Q', texture, 0x28)
    info, = struct.unpack_from('<Q', texture, table)
    if texture[info:info + 4] != b'BRTI' or texture[info + 0x58:info + 0x5c] != bytes((2, 3, 4, 5)):
        raise ValueError('Unexpected albedo channel mapping')
    result = bytearray(rename_albedo(texture, target, source))
    result[info + 0x58:info + 0x5b] = bytes(rgb)
    return bytes(result)


def rename_albedo(data, albedo, original=ALBEDO):
    # The equal-length names share the same final byte, so the single-key
    # BNTX dictionary keeps its branch bit and all string offsets stay valid.
    source, target = original.encode() + b'\0', albedo.encode() + b'\0'
    if len(source) != len(target) or source[-2] != target[-2] or data.count(source) != 1:
        raise ValueError('Unexpected texture name table')
    return data.replace(source, target)


def install_coat(actor, model_path, texture_path, albedo, channel, maps, tables, resource, raw, api):
    import bfres

    def stock(path):
        try:
            return raw(path)
        except FileNotFoundError:
            return raw(path.removesuffix('.zs'))

    model = bfres.Fres(rename_albedo(stock(STOCK_MODEL), albedo))
    if model.model().name != SOURCE:
        raise ValueError('Unexpected cat model')
    model.rename_model(actor)
    maps[model_path] = model.build()
    maps[texture_path] = coat_texture(stock(STOCK_TEXTURE), albedo, channel)
    for own, donor in ((model_path, STOCK_MODEL), (texture_path, STOCK_TEXTURE)):
        resource.need(own, max(resource.get(donor), len(maps[own])) + 65536)

    bind_model(actor, actor, maps, tables, resource, api)


def bind_model(actor, model, maps, tables, resource, api, *, project=SOURCE, source=SOURCE):
    """Bind a private model in the same project in both the pack and actor registry."""
    path = f'Pack/Actor/{actor}.pack.zs'
    pack = api.zstool.Sarc(maps[path])
    files = {key: pack.read(key) for key in pack.names()}
    key = api.paths(actor)['model']
    info = api.byml.loads(files[key])
    if (info['ModelProjectName'], info['FmdbName']) != (project, source):
        raise ValueError(f'Expected the {project}.{source} model')
    info['FmdbName'] = model
    files[key] = api.byml.dumps(info)
    maps[path] = api.zsmod.sarc_pack(files, like=maps[path])
    resource.need(key, len(files[key]) + 8192)
    resource.need(path, len(maps[path]) + 65536)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == actor)
    row['FmdbName'] = model


def resting_cat(name, maps, tables, resource, raw, api):
    from ainb import AINB
    import character_idle

    idle = character_idle.graph('Wait')
    idle['Filename'] = name + '.root'
    compiled = {f'AI/{name}.root.ainb': AINB.from_dict(idle).to_binary()}
    maps.update(make_speaker(name, SOURCE, None, 'Wait', compiled, tables, resource, raw, api, passive=True))


def install_hall_cat(maps, tables, resource, raw, api):
    resting_cat(HALL_CAT, maps, tables, resource, raw, api)
    # BNTX channel 1 is constant one. Leave the alpha mask in charge of the fur outline.
    install_coat(HALL_CAT, HALL_MODEL, HALL_TEXTURE, WHITE_ALBEDO, 1, maps, tables, resource, raw, api)


def place_hall_cat(dynamic, bed, model, used, srts, api):
    if bed['source_actor'] != 'Obj_Kakariko_Bed_A_01':
        raise ValueError('Check the first hall bed before fitting the cat')
    # The headboard sets the bounding-box height. The matching pillow on
    # the donor bed sits 45 cm above its origin, at the opposite end.
    center = api.local_offset(bed['position'], bed['rotation'], [.13, .45, .54])
    rotation = [0., bed['rotation'][1] + math.radians(26.), 0.]
    scale = [1.2] * 3
    at = api.static_props.fit(model, center[::2], center[1], rotation, scale, api)
    item = place(dynamic, HALL_CAT, 'LakeHyliaHousing/FirstBedCat', at, rotation, scale, used, srts, api)
    return dict(item, actor=HALL_CAT, source_actor=SOURCE, support_hash=bed['hash'], collision_shape=None,
                model_path=HALL_MODEL, texture_path=HALL_TEXTURE)


def perches(plan, api):
    from castle_impa import SOFA_SEAT_Y

    furniture = plan['furniture']
    rooms = furniture['rooms']
    library = furniture['parlors']['West/South']
    seat = max((p['seat'] for p in rooms['throne_seats']), key=lambda p: p['bounds']['max'][2])
    hearth, = (p for p in library if p['role'] == 'Hearth')
    rug = rooms['library_reading']['rug']
    barrel, = (p for p in plan['side_corridor_props']['East'] if p['role'] == 'ProvisionBarrel')
    bench, = (p for p in rooms['throne_room'] if p['name'] == 'ShieldBench1')
    sofa, = (p for p in library if p['role'] == 'Sofa')

    def top(prop, dx=0., dz=0.):
        lo, hi = prop['bounds']['min'], prop['bounds']['max']
        return [(lo[0] + hi[0]) / 2 + dx, hi[1], (lo[2] + hi[2]) / 2 + dz]

    # The barrel lid sits 36 mm below the rim. Use the center of the lid
    # and keep the cat between the two throw pillows on the sofa.
    lid = top(barrel)
    lid[1] -= .036
    warm = [top(hearth)[0] - .39, rug['bounds']['max'][1], rug['bounds']['max'][2] - .46]
    cushion = api.local_offset(sofa['position'], sofa['rotation'],
                               [a * b for a, b in zip((6.19, SOFA_SEAT_Y, -7.10), sofa['scale'])])
    return {
        'Home': (seat, top(seat, dx=-.10), -72.),
        'B': (rug, warm, 112.),
        'A': (barrel, lid, -105.),
        'C': (bench, top(bench, dz=-.30), 34.),
        'D': (sofa, cushion, 58.),
    }


def install(versions, plan, maps, tables, resource, raw, api):
    import kings_second_helping as story
    from farore_well import identity

    seller, = (a for a in api.byml.loads(raw(SHOP))['Actors'] if a['Hash'] == SELLER_HASH)
    shop = api.zstool.Sarc(raw(f'Pack/Actor/{SELLER}.pack.zs'))
    holder = api.byml.loads(shop.read(api.fmt.actor_path(SELLER)))['Components']['ActorHolderRef'][1:]
    pet = api.byml.loads(shop.read(holder))['ActorHoldSettings']['Cat']
    if seller['Gyaml'] != SELLER or pet['Actor'] != api.fmt.work(api.fmt.actor_path(SOURCE)):
        raise ValueError('Unexpected cat in the Kakariko potion shop')
    compiled = {p: (talk.ASSETS / Path(p).name).read_bytes() for p in (f'AI/{CAT}.root.ainb', talk.flow_path(CAT))}
    maps.update(make_speaker(CAT, SOURCE, None, 'Wait', compiled, tables, resource, raw, api,
                             tight_talk=True, close_talk=True))
    # BNTX channel 3 samples green as luminance for Diego.
    install_coat(CAT, MODEL, TEXTURE, GRAY_ALBEDO, 3, maps, tables, resource, raw, api)
    spots = perches(plan, api)
    visits = {area: label for label, (area, _) in story.VISITS.items()}
    model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == CAT)
    placements = {}
    for area, _, layers in versions:
        used, srts = identity(layers)
        support, (x, y, z), yaw = spots[visits.get(area, 'Home')]
        rot, scale = [0., math.radians(yaw), 0.], [1.2] * 3
        # The tail extends behind the actor origin. Center the rotated
        # model footprint on the support and put its lowest point on top.
        at = api.static_props.fit(model, (x, z), y, rot, scale, api)
        piece = place(layers[1], CAT, area + '/ThroneCat', at, rot, scale, used, srts, api)
        placements[area] = dict(piece, support_hash=support['hash'])
    return dict(actor=CAT, source_actor=SOURCE, source_scene=SHOP, source_hash=SELLER_HASH,
                holder=SELLER, collision_shape=None, model_path=MODEL, texture_path=TEXTURE,
                seat_hash=spots['Home'][0]['hash'], placements=placements)
