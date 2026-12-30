"""A flooded desert reached from Lake Hylia or by the Song of Time."""
from functools import partial
from itertools import accumulate
import math
from pathlib import Path
import struct

import bean_ride
import field_scenes
import valley_bean
import sea_markers
import sea_crossings
import sea_wreck
import sea_village
import palm_island as island
import dusk_island as dusk
import sea_refuge
import sea_shark
import sea_shelter as shelter
import sea_guay
import lake_cliff_bridge
import sky_course
import character_talk as talk
import lake_cucco_companion as cucco
import nowhere_terrace as terrace
import pond_playarea as hall
import pond_round
import waystone_travel as travel

# The game spells the region "Hounted" in its terrain and scene paths.
STOCK = 'HountedWasteland_Adult'
LEGACY_AREA = 'HountedWasteland_Flooded'
AREA = field_scenes.SEA
VISITED = f'IsVisitLocation.{LEGACY_AREA}'
LEGACY_NOWHERE = 'HountedWasteland_Nowhere'
NOWHERE = field_scenes.DESERT
NOWHERE_VISITED = f'IsVisitLocation.{LEGACY_NOWHERE}'
DUNE_START = 'Dunes'
RAMPART = terrace.RAMPART
REEF_LIGHT = 'System/GameGraphics/LocationalLightPointSetting/ReefAmber.game__gfx__LocationalLightPointSetting.bgyml'
TILE = LEGACY_AREA + '_CreekStone'
CARPET = 'Obj_Gerudo_FlyingCarpetFloor_A_01'
LAMP_PLANTS = {
    1: 6288048151554372894, 3: 9827390732219442584, 4: 10906514228729698114,
    5: 16031620025287948433, 7: 6864258715476316436, 8: 5889429080455946195,
    9: 13674182767492212030, 10: 933543018751849934, 11: 15681477845385204205,
}
WORK = field_scenes.work(AREA)
START = 'WestShore'
ARRIVE = LEGACY_AREA + '_Arrival'
CROSSINGS = (lake_cliff_bridge.DEPART, *sea_crossings.PASSAGES)
RIDE_SIGN = 'MirageSea_BeanSign'
RIDE_PAGES = {
    'Ride': 'Please enjoy a free ride!\nJust step on and look in the\ndirection you want to go.',
    'Return': 'No need to return it,\nit will grow back.',
}
CHECK_SIGNS = (RIDE_SIGN, dusk.SIGN, *sea_crossings.SIGNS.values(), *sea_crossings.CARPETS, sky_course.SIGN,
               lake_cliff_bridge.SIGN)
FLOWS = (ARRIVE, *dusk.TRIPS, *dusk.REVEALS.values(), island.WELCOME, island.SUNSET, *CROSSINGS, *CHECK_SIGNS)
WATER = 'Obj_LakeHrl_WaterPlane_A_05'
WATER_HASH = 2888466904342939283
SEA_ENEMIES = {'Enemy_ShellBlade': (858804030992817112, .12, 'Enemy_ShellBlade'),
               'Enemy_Spike': (12011346738677394211, 1.1, 'Enemy_Spike_Body_0')}
WEST_START = 7822070257779149527
PHYSICS = 'Phive/StaticCompoundBody/HountedWasteland'
GRID_SIZE = 8
WORLD = f'WorldMgr/WorldParam/{AREA}.game__wm__WorldParam.bgyml'
SUN = 'WorldMgr/ResWeatherInfluenceParam/Default.game__wm__ResWeatherInfluenceParam.bgyml'
CLEAR_SKY = 'Work/WorldMgr/ResEnvPaletteTimeTable/MainField_Bluesky.game__wm__ResEnvPaletteTimeTable.gyml'
SKY_TABLE = f'WorldMgr/ResEnvPaletteTimeTable/{AREA}.game__wm__ResEnvPaletteTimeTable.bgyml'
DAYLIGHT = {slot: f'WorldMgr/ResEnvPalette/{AREA}_{slot}.game__wm__ResEnvPalette.bgyml'
            for slot in ('Morning1', 'Morning2', 'Noon', 'Evening1', 'Evening2')}
DUEL_SKY = 'DesertProvince_Duel'
DUEL_WORLD = WORLD.replace(AREA, DUEL_SKY)
DUEL_TABLE = SKY_TABLE.replace(AREA, DUEL_SKY)
DUEL_INTRO = DUEL_SKY + '_Arrival'
INTRO_TABLE = SKY_TABLE.replace(AREA, DUEL_INTRO)
PHANTOM_SKY = 'WorldMgr/ResEnvPalette/ForestTemple_Boss.game__wm__ResEnvPalette.bgyml'
ZORA_MODEL = 'Npc_Zora_ZN_001'
SWIMMER = ('ZoraDomain_Child', 'Npc_Zora_006', 13919157098235691478, 'Npc_Zora_ZN_cct_Swimming', 'Swim_Wait')
SEATED = {'Roofer', 'Gardener'}
ZORA_SOURCE = f'Model/{ZORA_MODEL}.{ZORA_MODEL}.bfres.zs'
TINTS = {'Green': (.32, .78, .48), 'Red': (1., .045, .12)}
ZORA_COLORS = {'Green': 'Green', 'Red': 'Red', 'Diver': 'Red', 'Keeper': 'Green', 'Singer': 'Red',
               'Drummer': 'Green', 'Roofer': 'Red', 'Gardener': 'Green'}
ZORAS = {role: LEGACY_AREA + '_Zora' + role for role in ZORA_COLORS}
# The red mesas and their infill cliffs stream in visibly over the sea.
# Keep the three small rocks as offshore scenery and the submerged masonry.
SHORE_ROCK = sea_crossings.SHORE_ROCK
SCENERY = (SHORE_ROCK, 'Land_Desert_RuinBrick_')
EXCLUSION = 'ForbidAutoPlacementAreaBox'
EXCLUSION_HASH = 12030189241358814555
PALM = 'Obj_Gerudo_PalmTree_A_01'
FRUIT = 'Obj_Gerudo_PalmFruit_A_01'
PALM_DONORS = (13643357828974324733, 5779696087696113552, 18110212244699630337, 10997137311957688505)
SUPPLY = 'DropTable_ResourceSupply_02'
DESTINATIONS = {
    'en': ('Where would you like to go?', 'Mirage Sea'),
    'de': ('Wohin möchtest du reisen?', 'Meer der Trugbilder'),
    'fr': ('Où veux-tu aller ?', 'Mer des Mirages'),
    'es': ('¿Adónde quieres ir?', 'Mar de los Espejismos'),
    'it': ('Dove vuoi andare?', 'Mare dei Miraggi'),
}


DIALOGUE = {
    'en': {
        'Green': ("Welcome to Mirage Sea, Hylian.\nEver made the long jump down\nto Lake Hylia?",
                  "I go every summer. Takes me\nabout a year to forget\nthe climb back up."),
        'Red': ("My cousins bow to their king.\nI tried it once and went\nright over.",
                "I can do six somersaults in a row\nnow. The kid says he’s done seven."),
        'Diver': ("Seven? I said I could do seven.",
                  "Was he watching just now?"),
        'Keeper': ("My neighbor’s older than any\nof us. He swims before dawn.\nSays he likes the quiet.",
                   "I beat him here this morning.\nHe swam right past me."),
        'Singer': ("On calm evenings I can hear\nthe drums all the way out here.\nSometimes I sing along.",
                   "When I’m short of breath,\nthe beat slows down a little."),
        'Drummer': ("I used to play a lot faster.\nYou could hear it from the\nother end of the village.",
                    "Shh. Hear that singing?\nHere comes the long verse."),
        'Roofer': ("Took us three days to fix\nthat boat.",
                   "Stays down now."),
        'Gardener': ("See that gap in the ferns?\nMy neighbor cut it so we could\ntalk without getting up.",
                     "Best idea he’s had in years."),
    },
    'de': {
        'Green': ("Willkommen am Meer der Trugbilder!\nBist du schon mal von hier\nzum Hylia-See gesprungen?",
                  "Ich mach das jeden Sommer.\nSo lange dauert’s, bis ich den\nAufstieg wieder vergessen hab."),
        'Red': ("Meine Vettern verbeugen sich\nvor ihrem König. Beim ersten\nVersuch hab ich mich überschlagen.",
                "Heute schaff ich sechs Saltos\nam Stück. Der Kleine sagt,\ner hat schon sieben geschafft."),
        'Diver': ("Sieben? Ich hab gesagt, ich\nkönnte sieben schaffen.",
                  "Hat er gerade zugeschaut?"),
        'Keeper': ("Mein Nachbar ist älter als wir\nalle. Er kommt vor Sonnenaufgang.\nWegen der Ruhe, sagt er.",
                   "Heute war ich vor ihm da.\nEr ist einfach an mir\nvorbeigeschwommen."),
        'Singer': ("An stillen Abenden hör ich die\nTrommeln bis hierher. Manchmal\nsing ich mit.",
                   "Wenn mir die Puste ausgeht,\nwird der Takt etwas langsamer."),
        'Drummer': ("Früher hab ich viel schneller\ngespielt. Das hat man bis ans\nandere Ende des Dorfes gehört.",
                    "Psst. Hörst du den Gesang?\nJetzt kommt die lange Strophe."),
        'Roofer': ("Drei Tage haben wir gebraucht,\num das Boot zu reparieren.",
                   "Jetzt bleibt’s unten."),
        'Gardener': ("Siehst du die Lücke im Farn?\nDie hat mein Nachbar geschnitten.\nSo können wir im Sitzen plaudern.",
                     "Seine beste Idee seit Jahren."),
    },
    'fr': {
        'Green': ("Bienvenue en mer des Mirages !\nTu as déjà fait le grand saut\nd’ici jusqu’au lac Hylia ?",
                  "J’y vais tous les étés. Il me\nfaut bien un an pour oublier\nla remontée."),
        'Red': ("Mes cousins s’inclinent devant\nleur roi. La première fois que\nj’ai essayé, j’ai fait un salto.",
                "Maintenant, j’en fais six de\nsuite. Le petit dit qu’il\nen a fait sept."),
        'Diver': ("Sept ? J’ai dit que je pourrais\nen faire sept.",
                  "Il regardait, là ?"),
        'Keeper': ("Mon voisin est le plus âgé du\nvillage. Il nage avant l’aube.\nPour le calme, à ce qu’il dit.",
                   "Ce matin, je l’ai devancé.\nIl est passé devant moi\nsans s’arrêter."),
        'Singer': ("Les soirs de calme, j’entends\nles tambours jusqu’ici. Parfois,\nje chante en rythme.",
                   "Quand je manque de souffle,\nle rythme ralentit un peu."),
        'Drummer': ("Avant, je jouais bien plus vite.\nOn m’entendait à l’autre bout\ndu village.",
                    "Chut. Tu entends cette voix ?\nVoilà le long couplet."),
        'Roofer': ("On a mis trois jours\nà réparer cette barque.",
                   "Elle reste au fond, maintenant."),
        'Gardener': ("Tu vois ce trou dans les fougères ?\nMon voisin l’a fait pour qu’on\npuisse parler sans se lever.",
                     "Sa meilleure idée depuis des années."),
    },
    'es': {
        'Green': ("¡Te doy la bienvenida al\nMar de los Espejismos! ¿Has saltado\ndesde aquí hasta el lago Hylia?",
                  "Voy cada verano. Tardo un año\nen olvidarme de lo que cuesta\nvolver a subir."),
        'Red': ("Mis primos se inclinan ante\nsu rey. La primera vez que lo\nintenté, di una voltereta.",
                "Ya me salen seis seguidas.\nEl chico dice que ha hecho siete."),
        'Diver': ("¿Siete? Dije que podría\nhacer siete.",
                  "¿Estaba mirando hace un momento?"),
        'Keeper': ("Mi vecino es el de más edad.\nViene antes del amanecer.\nDice que le gusta la calma.",
                   "Hoy llegué antes que él.\nPasó de largo sin mirarme."),
        'Singer': ("En las noches tranquilas oigo\nlos tambores desde aquí. A veces\nlos acompaño cantando.",
                   "Cuando me falta el aire,\nel ritmo se vuelve más lento."),
        'Drummer': ("Antes tocaba mucho más rápido.\nSe me oía desde la otra punta\ndel pueblo.",
                    "Chis. ¿Oyes esa voz?\nAhora viene la estrofa larga."),
        'Roofer': ("Tardamos tres días\nen arreglar esa barca.",
                   "Ahora se queda en el fondo."),
        'Gardener': ("¿Ves ese hueco entre los helechos?\nLo hizo mi vecino para poder\ncharlar sin levantarnos.",
                     "Su mejor idea en años."),
    },
    'it': {
        'Green': ("Benvenuto nel Mare dei Miraggi!\nHai mai fatto il gran salto\nda qui al lago Hylia?",
                  "Ci vado ogni estate. Mi ci vuole\nun anno per dimenticare la fatica\ndi risalire."),
        'Red': ("I miei cugini si inchinano al re.\nLa prima volta che ci ho provato\nho fatto una capriola.",
                "Ora ne faccio sei di fila.\nIl ragazzino dice di averne\nfatte sette."),
        'Diver': ("Sette? Ho detto che potrei\nfarne sette.",
                  "Stava guardando poco fa?"),
        'Keeper': ("Il mio vicino ha più anni di\ntutti. Viene prima dell’alba.\nDice che gli piace la quiete.",
                   "Stamattina l’ho battuto sul tempo.\nMi è passato accanto senza fermarsi."),
        'Singer': ("Le sere in cui il mare è calmo\nsento i tamburi fin qui. A volte\ncanto a tempo.",
                   "Quando mi manca il fiato,\nil ritmo rallenta un po’."),
        'Drummer': ("Una volta suonavo molto più\nin fretta. Mi sentivano fino\nin fondo al villaggio.",
                    "Ssh. Senti quella voce?\nArriva la strofa lunga."),
        'Roofer': ("Ci sono voluti tre giorni\nper riparare quella barca.",
                   "Ora resta sul fondo."),
        'Gardener': ("Vedi quel varco tra le felci?\nL’ha aperto il mio vicino per\nparlare senza doverci alzare.",
                     "La sua idea migliore da anni."),
    },
}


# Only these conversations offer an optional third card. The last
# button and Cancel both end the chat without changing any flags.
FOLLOW_UPS = {
    'en': {
        'Diver': ("How many, then?", "Six. I scraped my nose on\nthe bottom trying for seven."),
        'Keeper': ("Is that so?", "He came back later to ask\nwhat time I’d got here.\nJust curious, he said."),
        'Gardener': ("What do you talk about?", "Mostly whose turn it is\nto trim the ferns."),
    },
    'de': {
        'Diver': ("Wie viele waren’s?", "Sechs. Beim siebten hab ich\nmir am Grund die Nase\naufgeschürft."),
        'Keeper': ("Ach ja?", "Später kam er zurück und fragte,\nwann ich hier war.\nNur so aus Neugier, meinte er."),
        'Gardener': ("Worüber denn?", "Meistens darüber, wer mit dem\nFarnschneiden dran ist."),
    },
    'fr': {
        'Diver': ("Combien, alors ?", "Six. Au septième, je me suis\nécorché le nez sur le fond."),
        'Keeper': ("Ah bon ?", "Il est revenu me demander\nà quelle heure j’étais arrivé.\nPar curiosité, paraît-il."),
        'Gardener': ("Vous parlez de quoi ?", "Surtout de qui doit tailler\nles fougères cette fois-ci."),
    },
    'es': {
        'Diver': ("¿Cuántas, entonces?", "Seis. Al intentar la séptima\nme raspé la nariz contra el fondo."),
        'Keeper': ("¿Ah, sí?", "Luego volvió para preguntarme\na qué hora había llegado.\nPor curiosidad, según él."),
        'Gardener': ("¿De qué habláis?", "Casi siempre de a quién le toca\nrecortar los helechos."),
    },
    'it': {
        'Diver': ("Quante, allora?", "Sei. Alla settima mi sono\ngraffiato il naso sul fondo."),
        'Keeper': ("Ah sì?", "Poi è tornato a chiedermi\na che ora fossi arrivato.\nPer curiosità, ha detto."),
        'Gardener': ("Di cosa parlate?", "Di solito di chi è di turno\nper potare le felci."),
    },
}
FAREWELL = {'en': 'See you.', 'de': 'Bis dann.', 'fr': 'À bientôt.', 'es': 'Hasta luego.', 'it': 'A presto.'}


SEA_TRAVEL = {
    'en': ('Travel to Mirage Sea?', 'Yes', 'No', 'Desert Province'),
    'de': ('Zum Meer der Trugbilder reisen?', 'Ja', 'Nein', 'Wüstenprovinz'),
    'fr': ('Aller à la mer des Mirages ?', 'Oui', 'Non', 'Province du désert'),
    'es': ('¿Viajar al Mar de los Espejismos?', 'Sí', 'No', 'Provincia del desierto'),
    'it': ('Vuoi andare al Mare dei Miraggi?', 'Sì', 'No', 'Provincia del deserto'),
}


def nowhere_title(language):
    return SEA_TRAVEL.get(language, SEA_TRAVEL['en'])[3]


def messages(language):
    prompt, yes, no, _ = SEA_TRAVEL.get(language, SEA_TRAVEL['en'])
    menu = {'Destinations': prompt, f'{travel.YES:04d}': talk.choice_period(yes),
            f'{travel.NO:04d}': talk.choice_period(no)}
    lines = DIALOGUE.get(language, DIALOGUE['en'])
    conversations = {actor: talk.pages_table(lines[role]) for role, actor in ZORAS.items()}
    for role, (ask, reply) in FOLLOW_UPS.get(language, FOLLOW_UPS['en']).items():
        conversations[ZORAS[role]].update({'Talk_03': reply, '0001': ask, '0002': FAREWELL.get(language, FAREWELL['en'])})
    lake = {'de': 'Hylia-See', 'es': 'Lago Hylia', 'it': 'Lago Hylia', 'fr': 'Lac Hylia'}
    signs = sea_crossings.SIGNS
    sea_name = DESTINATIONS.get(language, DESTINATIONS['en'])[1]
    return {**dusk.messages(language, yes, no), **sky_course.messages(language), **island.messages(language), **sea_refuge.messages(language),
            ARRIVE: menu, RIDE_SIGN: RIDE_PAGES,
            **sea_crossings.carpet_messages(language, yes, no),
            signs[sea_crossings.RING]: {'Destination': nowhere_title(language)},
            signs[sea_crossings.BRIDGE]: {'Destination': lake.get(language, 'Lake Hylia')},
            signs[sea_crossings.BEACH]: {'Destination': sea_name},
            lake_cliff_bridge.SIGN: {'Destination': sea_name},
            **conversations}


def morning_trip(graph, prefix, area, start):
    load = pond_round.change_scene(graph, prefix, area, start, boot=talk.event_name(ARRIVE), fade_out=False)
    return graph.action(prefix + 'SunnyMorning', 'EventWorldManagerController', 'EventTrigger_SetTime',
                        {'TimeHour': 9, 'TimeMin': 0}, load)


def zora_donor(role):
    from housing_residents import LAB_SEATED_DONOR
    return LAB_SEATED_DONOR if role in SEATED else SWIMMER


def zora_conversation(chart, command):
    talk.keep_dialogue_pose(chart, command)
    if len(chart.events) == 3:
        _, offer, answer = chart.events
        pond_round.choice(offer, travel.EventGraph(chart), {0: answer})


def compile_assets(romfs, destination):
    island.compile_assets(romfs, destination)
    dusk.compile_assets(romfs, destination)
    sea_refuge.compile_assets(destination)
    bean_ride.compile_assets(destination)
    sea_guay.compile_assets(destination)
    crossing = lake_cliff_bridge.DEPART
    talk.compile_assets(crossing, destination, talk.message_file(crossing), ('Unused',),
                        configure=partial(valley_bean.departure, start=sea_crossings.FROM_LAKE))
    for sign in CHECK_SIGNS:
        if sign == dusk.SIGN:  # compiled with the island
            continue
        if sign in sea_crossings.CARPETS:
            cucco.compile_check(sign, sign, ('Travel',), partial(sea_crossings.carpet_trip, event=sign), destination)
        else:
            cucco.compile_check(sign, sign, tuple(messages('en')[sign]), cucco.anonymous, destination)
    for role, actor in ZORAS.items():
        command = zora_donor(role)[-1]
        cards = tuple(label for label in messages('en')[actor] if not label.isnumeric())
        talk.compile_assets(actor, destination, talk.message_file(actor), cards,
                            interaction=talk.interaction_graph(actor, actor, command=command),
                            configure=partial(zora_conversation, command=command))
    talk.compile_assets(ARRIVE, destination, talk.message_file(ARRIVE), ('Unused',),
                        configure=partial(travel.configure_arrival, reveal_name='RevealShore'))


def collision_grid(area):
    folder = 'Phive/StaticCompoundBody/' + area.split('_')[0]
    return [f'{folder}/{area}_X{x}_Z{z}.Nin_Ounce_NVN2.bphsc.zs'
            for x in range(GRID_SIZE) for z in range(GRID_SIZE)]


def write_collision(package, raw, dictionaries, resource, api):
    import light_temple_finale as finale
    return {path: info for area in (AREA, NOWHERE, finale.AREA)
            for path, info in write_grid(area, package, raw, dictionaries, resource, api).items()}


# The removed Colossus cliffs in X3/Z3 extend into the next row and
# column. X3/Z4 holds the large missing rock (5144955530647382442).
# The values count the two kinds of compound blocks in the v2.2 files.
WEST_COMPOUNDS = {
    f'{PHYSICS}/{STOCK}_X3_Z3.Nin_Ounce_NVN2.bphsc.zs': (4, 2),
    f'{PHYSICS}/{STOCK}_X3_Z4.Nin_Ounce_NVN2.bphsc.zs': (1, 0),
}
SHELTER_TILE = f'{PHYSICS}/{STOCK}_X4_Z3.Nin_Ounce_NVN2.bphsc.zs'
# Only these four tiles have baked object instances. In the province
# the terrace walls enclose the old cellar and quicksand openings.
PROVINCE_COMPOUNDS = {
    **WEST_COMPOUNDS,
    SHELTER_TILE: (4, 3),
    f'{PHYSICS}/{STOCK}_X4_Z4.Nin_Ounce_NVN2.bphsc.zs': (4, 3),
}


def clear_shelter(data):
    """Retire only the old ruin and basement from the mixed X4/Z3 compounds."""
    import zlib

    # The v2.2 placement and shape tables identify each instance by the
    # slot stored after its scale. Guard that mapping before using the IDs.
    offsets = struct.unpack_from('<20I', data, 0x10)
    if (struct.unpack_from('<8I', data, 0xc510) != (63, 27, 4, 3, 128, 90, 55, 55)
            or zlib.crc32(data[offsets[0]:offsets[6]]) != 0xf48d7733):
        raise ValueError('Unexpected desert shelter placement table')

    # Keep 55–57, the physical top, slope and treads of the visible
    # tabletStepFloor (2706870077164187371) under the Lakeside chest.
    # 26 is the cellar camera zone. 0 and 87–89 cover the chest and tablet.
    # Seven of the flags stand around the ruin. Keep the distant ones.
    targets = {0, *range(26, 55), *range(58, 75), 76, 77, 79, 82, 83, 86, 87, 88, 89}
    for start, count in zip(offsets[10:17], (38, 5, 5, 15, 1, 25, 1), strict=True):
        if (data[start + 4:start + 8] != b'TAG0' or data[start + 28:start + 32] != b'DATA'
                or struct.unpack_from('<QI', data, start + 32 + 56) != (136, count)):
            raise ValueError('Unexpected shelter compound array')
        # A shape instance is a quaternion, translation, scale and shape
        # reference. Keep shared shapes and indices intact. Only sink the
        # obsolete instances below the map, leaving the other actors alone.
        for i in range(count):
            instance = start + 32 + 56 + 136 + 64 * i
            slot, = struct.unpack_from('<H', data, instance + 44)
            if slot in targets:
                x, y, z = struct.unpack_from('<3f', data, instance + 16)
                if not (0 < x < 32 and 85 < y < 108 and -101 < z < -71):
                    raise ValueError(f'Unexpected shelter collision position for {slot}')
                struct.pack_into('<f', data, instance + 20, y - 256.)
                targets.remove(slot)
    if targets:
        raise ValueError(f'Missing shelter collision instances {sorted(targets)}')
    return data


def terrain_only(data, counts):
    """Keep the original dune surface and discard the baked object layer."""
    # Six placement/lookup sections precede four terrain sections. The
    # individual compound blocks follow, then the terrain transform and
    # mesh. The offsets within that final mesh are relative to its start.
    count = 12 + sum(counts)
    offsets = struct.unpack_from(f'<{count + 1}I', data, 0x10)
    sizes = struct.unpack_from(f'<{count}I', data, 0x290)
    if (offsets[0] != 0xcfc0 or offsets[-1] != len(data)
            or any(b - a != size for a, b, size in zip(offsets, offsets[1:], sizes))
            or struct.unpack_from('<2I', data, 0xc518) != counts
            or sizes[6:10] != (80, 8388608, 2097152, 192) or sizes[-2] != 48
            or any(data[p + 4:p + 8] != b'TAG0' for p in offsets[10:-3])
            or data[offsets[-2]:offsets[-2] + 8] != b'Phive\x00\x01\x00'):
        raise ValueError('Unexpected Wasteland collision layout')

    # Match the unused six-byte slots and zero counts of the adjacent
    # X2 and X5 tiles. Preserve this tile's own name, position and ground data.
    result = bytearray(data[:offsets[0]])
    for start, n in zip((0x510, 0x6510), counts):
        result[start:start + 6 * n] = bytes.fromhex('000000ffff00') * n
    result[0xc510:0xc530] = bytes(32)
    new_sizes = (0,) * 6 + sizes[6:10] + sizes[-2:]
    # Offsets include a final end pointer. Clear the slots vacated by
    # the removed sections in both directory tables.
    new_offsets = tuple(accumulate(new_sizes, initial=len(result)))
    empty = (0,) * sum(counts)
    struct.pack_into(f'<{count + 1}I', result, 0x10, *new_offsets, *empty)
    struct.pack_into(f'<{count}I', result, 0x290, *new_sizes, *empty)
    result.extend(data[offsets[6]:offsets[10]])
    result.extend(data[offsets[-3]:])
    return result


def collision_tile(area, source, target, raw):
    data = bytearray(raw(source))
    original = Path(source).name.split('.')[0].encode()
    label = Path(target).name.split('.')[0].encode()
    # Check the padding of the fixed name field before extending it.
    start = 0xcf30
    end = start + max(len(original), len(label)) + 1
    if data[:8] != b'Phive\x00\x02\x02' or data[start:end] != original.ljust(end - start, b'\0'):
        raise ValueError(f'Unexpected Wasteland collision tile: {source}')
    data[start:end] = label.ljust(end - start, b'\0')
    if area == NOWHERE and source in PROVINCE_COMPOUNDS:
        return terrain_only(data, PROVINCE_COMPOUNDS[source])
    if area == AREA and source in WEST_COMPOUNDS:
        return terrain_only(data, WEST_COMPOUNDS[source])
    if area == AREA and source == SHELTER_TILE:
        return clear_shelter(data)
    return data


def write_grid(area, package, raw, dictionaries, resource, api):
    # Stream tiles individually to avoid holding the entire grid in memory.
    output = {}
    folder = package / 'romfs'
    (folder / collision_grid(area)[0]).parent.mkdir(parents=True, exist_ok=True)
    for source, target in zip(collision_grid(STOCK), collision_grid(area)):
        data = collision_tile(area, source, target, raw)
        (folder / target).write_bytes(api.zsmod.zs(data, 1, dictionaries, level=9))
        resource.need(target, max(resource.get(source), len(data) + 65536))
        output[target] = {'uncompressed_bytes': len(data)}
    return output


def field_settings(raw, banc_path, api, reference):
    def settings(name):
        return api.byml.loads(raw(banc_path(name)))

    # Flatten the parent so it cannot reintroduce the storm room, Leever
    # spawner, drifting-sand restart or preloads of the two adjoining maps.
    desert = settings('HountedWasteland_Child') | settings(STOCK)
    field = settings(travel.CHILD) | settings(travel.ADULT)
    result = {key: desert[key] for key in (
        'StaticCompoundMode', 'BakeUSD', 'TerrainSceneName', 'TerrainSceneCategoryForBake',
        'WorldAabbMin', 'WorldAabbMax', 'RenderingMode',
        'IsPlayerCameraWideMode', 'IsUsePlayerBodyForElasticBody')}
    result['SoundSceneryName'] = reference['SoundSceneryName']
    result['HeightMapParam'] = settings('HountedWasteland_Child')['HeightMapParam'] | desert['HeightMapParam']
    result.update({key: field[key] for key in (
        'WorldMgrName', 'EnvSetName', 'EnvEffectType', 'CloudEnvType',
        'EnableWaterFogOffset', 'OverwriteWaterFogParam')})
    result.update(Banc={'Main': WORK}, IsEnableBakeAO=False, IsEnableBakeLight=False,
                  IsEnableBakeLightResource=False, IsEnableBakeTextureLOD=False, IsGenerateAutogenGameData=False,
                  IsForceSwitchChildOrAdult=False, IsChildWhenChangeBanc=False, IsChildWhenInitializingScene=False,
                  IsRestartPosUpdateDriftingSand=False)
    return result


def duel_palettes(members, floor_y, api):
    """Use Phantom Ganon's two height-based fog layers over the existing sunset."""
    boss = api.byml.loads(members[PHANTOM_SKY])
    # Forest Temple room 29 has its floor at Y=75. Its first layer
    # reaches five metres above that floor, the second rolls along it.
    fog = {key: value for key, value in boss.items() if key.startswith('VolumeFog')}
    if not all(fog[key] for key in ('VolumeFogIsEnabled', 'VolumeFogEnableFog1', 'VolumeFogEnableFog2')):
        raise ValueError('Missing Forest Temple boss fog')
    for layer in ('VolumeFogParams1', 'VolumeFogParams2'):
        params = fog[layer]
        if params['UseHeightMap']:
            raise ValueError('Expected absolute Forest Temple boss fog heights')
        params['EHFYOffset'] += floor_y - 75.
    # Matching sunsets keep the breach from changing the light or weather.
    clear = dict(VolumeFogIsEnabled=False, VolumeFogEnableFog1=False, VolumeFogEnableFog2=False)
    paths = []
    for label, timetable, settings in ((DUEL_INTRO, INTRO_TABLE, clear), (DUEL_SKY, DUEL_TABLE, fog)):
        table = api.byml.loads(members[SKY_TABLE])
        table['Name'] = label
        paths.append(timetable)
        for slot in table['TimeTableArray']:
            source = slot['EnvPalette'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
            sky = api.byml.loads(members[source])
            name = f"{label}_{slot['Name']}"
            path = f'WorldMgr/ResEnvPalette/{name}.game__wm__ResEnvPalette.bgyml'
            sky.update(settings, Name=name)
            members[path] = api.byml.dumps(sky)
            slot['EnvPalette'] = api.fmt.work(path)
            paths.append(path)
        members[timetable] = api.byml.dumps(table)
    return paths


def sunny_weather(settings, maps, resource, api):
    from mansion_garden import PALETTE_PACK

    # Extend the already edited pack, keeping all other locations intact.
    native = maps[PALETTE_PACK]
    palette = api.zstool.Sarc(native)
    sky = CLEAR_SKY.removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
    if sky not in palette.names() or api.byml.loads(palette.read(SUN)).get('IsRain'):
        raise ValueError('Expected clear field weather and the daytime sky palette')
    timetable = api.byml.loads(palette.read(sky))
    slots = {slot['Name']: slot for slot in timetable['TimeTableArray']}

    def lighting(name):
        path = slots[name]['EnvPalette'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
        return api.byml.loads(palette.read(path))

    # Caustics alone did not tame the glare on the water. Subdue the
    # reflected sun and bloom during the day without changing night or dusk.
    members = {name: palette.read(name) for name in palette.names()}
    for slot, path in DAYLIGHT.items():
        day = lighting(slot)
        day.update(Name=f'{AREA}_{slot}', CausticsIntensity=2500., CausticsReflectionIntensity=0.,
                   SpecularIntensity=.06, AddSpecLightIntensity=0., BloomIntensity=.015,
                   SkySunColorIntensity=day['SkySunColorIntensity'] * .25,
                   BgDifIntensity=day['BgDifIntensity'] * .65)
        members[path] = api.byml.dumps(day)
        slots[slot]['EnvPalette'] = api.fmt.work(path)
    members[SKY_TABLE] = api.byml.dumps(dict(timetable, Name=AREA))
    shade = shelter.shade_palettes(members, SKY_TABLE, api)
    from heroes_call import battle_layout
    duel = duel_palettes(members, battle_layout()['floor_y'], api)
    maps[PALETTE_PACK] = api.zsmod.sarc_pack(members, like=native)
    resource.need(PALETTE_PACK, resource.get(PALETTE_PACK) + len(maps[PALETTE_PACK]) - len(native) + 8192)
    for name in (*DAYLIGHT.values(), SKY_TABLE, *shade, *duel):
        resource.need(name, len(members[name]) + 8192)
    # Keep the normal day/night cycle, but remove field story overrides.
    data = dict(Name=AREA, BasePalette_Bluesky=api.fmt.work(SKY_TABLE), BasePalette_Cloudy=api.fmt.work(SKY_TABLE),
                ConditionEnvTimePalette=[], WeatherData={'WeatherFileName': api.fmt.work(SUN)})
    data['$parent'] = settings['WorldMgrName']
    maps[WORLD] = api.byml.dumps(data)
    resource.need(WORLD, len(maps[WORLD]) + 65536)
    settings['WorldMgrName'] = api.fmt.work(WORLD)
    arena = dict(data, Name=DUEL_SKY, BasePalette_Bluesky=api.fmt.work(INTRO_TABLE),
                 BasePalette_Cloudy=api.fmt.work(INTRO_TABLE))
    maps[DUEL_WORLD] = api.byml.dumps(arena)
    resource.need(DUEL_WORLD, len(maps[DUEL_WORLD]) + 65536)


def zora_model_path(actor):
    return f'Model/{ZORA_MODEL}.{actor}.bfres.zs'


def zora_albedo(part, color=None):
    variant = {None: 'ZN', 'Green': 'GN', 'Red': 'RD'}[color]
    return f'Mt_{part}_Npc_Zora_{variant}_001_Alb.00'


def tint_albedo(part, color, maps, resource, raw):
    from castle_cat import map_albedo

    source = zora_albedo(part)
    target = zora_albedo(part, color)
    native = f'Tex/{source}.bntx.zs'
    path = f'Tex/{target}.bntx.zs'
    try:
        texture = raw(native)
    except FileNotFoundError:
        texture = raw(native.removesuffix('.zs'))
    # Use the teal markings' G-R contrast for both variants. Where G and
    # R are equal the skin remains neutral, even with the stronger red tint.
    rgb = {'Green': (2, 3, 2), 'Red': (3, 2, 2)}[color]
    maps[path] = map_albedo(texture, source, target, rgb)
    resource.need(path, max(resource.get(native), len(texture)) + 8192)
    return path


def add_zoras(dynamic, config, ground, used, srts, maps, tables, resource, raw, api):
    import bfres
    import lake_talk
    from lake_details import place

    try:
        stock = raw(ZORA_SOURCE)
    except FileNotFoundError:
        stock = raw(ZORA_SOURCE.removesuffix('.zs'))

    def make_model(color):
        actor = ZORAS[color]
        # Face and body share the blue ns_param_color0. The iris uses color1.
        # Preserve alpha, eye whites, teeth, shadows and the original skeleton.
        fres = bfres.Fres(stock)
        model = fres.model()
        if model.name != ZORA_MODEL:
            raise ValueError('Expected the common Zora model')
        for material, key in (('Mt_Skin', 0x68E131E72BCD91AD), ('Mt_Face', 0x68E131E72BCD91AD),
                              ('Mt_Eye_Inner', 0xE647277D46E8C1D8)):
            offset = model.shader_param_offset(material, key, '<3f')
            if offset is None:
                raise ValueError(f'Missing Zora color control for {material}')
            struct.pack_into('<3f', fres.data, offset, *TINTS[color])
        textures = {}
        for part in ('Skin', 'Face'):
            textures[part] = tint_albedo(part, color, maps, resource, raw)
            model.replace_albedo('Mt_' + part, zora_albedo(part), zora_albedo(part, color))
        fres.rename_model(actor)
        path = zora_model_path(actor)
        maps[path] = fres.build()
        resource.need(path, max(resource.get(ZORA_SOURCE), len(maps[path])) + 65536)
        return path, textures

    models = {color: make_model(color) for color in TINTS}
    result = {}
    for role, actor in ZORAS.items():
        spec = config['sea_zoras'][role]
        scene, donor, source_hash, shape, command = zora_donor(role)
        color = ZORA_COLORS[role]
        path, textures = models[color]
        paths = (talk.flow_path(actor), f'AI/{actor}.root.ainb')
        compiled = {key: (talk.ASSETS / Path(key).name).read_bytes() for key in paths}
        # Match the seated lab neighbor through both conversation cards.
        # Fixed swimmers have no schedule to set their InWater switch.
        pose = (dict(ground_seat=lake_talk.TREE_SEAT) if role in SEATED else
                dict(ambient_clip=dict(node=1990, name='Swiming_Wait')))
        maps.update(lake_talk.make_speaker(actor, donor, shape, command, compiled, tables, resource, raw, api,
                                           **pose))

        bind_zora_model(actor, color, maps, tables, resource, api)
        # The drummer hovers while the seated pair rest directly on the sand.
        if 'village_offset_xz' in spec:
            x, z = (p + d for p, d in zip(config['boat_village_xz'], spec['village_offset_xz'], strict=True))
            y = ground(x, z) + spec['above_sand']
        else:
            x, z = spec['xz']
            y = config['water_center'][1] - 1.2
        item = place(dynamic, actor, f'{AREA}/{role}', [x, y, z],
                     [0., math.radians(spec['yaw_degrees']), 0.], [1.] * 3, used, srts, api)
        result[role] = dict(item, actor=actor, color=color, source_scene=scene, source_actor=donor, source_hash=source_hash,
                             collision_shape=shape, animation_command=command, model_path=path, textures=textures, tint=TINTS[color])
    return result


def bind_zora_model(actor, color, maps, tables, resource, api):
    # The donor's color animation would override the new material values.
    pack_path = f'Pack/Actor/{actor}.pack.zs'
    archive = api.zstool.Sarc(maps[pack_path])
    files = {key: archive.read(key) for key in archive.names()}
    key = api.paths(actor)['model']
    info = api.byml.loads(files[key])
    if info['FmdbName'] != ZORA_MODEL:
        raise ValueError('Unexpected Zora model binding')
    info['FmdbName'] = ZORAS[color]
    info.pop('ModelVariationAnims', None)
    files[key] = api.byml.dumps(info)
    maps[pack_path] = api.zsmod.sarc_pack(files, like=maps[pack_path])
    resource.need(key, len(files[key]) + 8192)
    resource.need(pack_path, len(maps[pack_path]) + 65536)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == actor)
    row['FmdbName'] = ZORAS[color]
    # From LakeArch every resident was outside the default 150 m update
    # radius. Include even the farthest swimmer (447 m) on the first frame,
    # as well as the race host. Leave their draw distance alone.
    row.update(CalcRadius=500., LoadRadius=550.)
    row.pop('ModelVariationFmabName', None)
    row.pop('ModelVariationFmabFrame', None)


def add_palms(static, positions, used, srts, raw, scene_path, api, *, area=AREA):
    from lake_details import place

    path = scene_path('DesertColossus_Adult', 'Static')
    native = {a['Hash']: a for a in api.byml.loads(raw(path))['Actors']}
    trees = []
    for index, spot in enumerate(positions):
        tree = native[PALM_DONORS[index % len(PALM_DONORS)]]
        if tree['Gyaml'] != PALM or len(tree['Links']) != 2:
            raise ValueError('Expected a two-fruit Colossus palm')
        label = f'{area}/Palm/{index}'
        item = place(static, bean_ride.TRUNK, label, spot, tree['Rotate'], [1.] * 3, used, srts, api)
        trunk = static['Actors'][-1]
        del trunk['Bakeable']
        trunk['Links'] = []
        ids = [trunk['Hash']]
        for slot, link in enumerate(tree['Links']):
            fruit = native[link['Dst']]
            if fruit['Gyaml'] != FRUIT or link['Gyaml'] != 'Reference':
                raise ValueError('Unexpected Colossus fruit link')
            # Keep the original rotation, stem offset and binding bone as a unit.
            at = [p + f - t for p, f, t in zip(spot, fruit['Translate'], tree['Translate'])]
            place(static, FRUIT, f'{label}/Fruit/{slot}', at, fruit['Rotate'], [1.] * 3, used, srts, api)
            drop = static['Actors'][-1]
            drop['Dynamic'] = dict(fruit.get('Dynamic', {}), Drop__DropTable=SUPPLY)
            trunk['Links'].append(dict(link, Src=trunk['Hash'], Dst=drop['Hash']))
            ids.append(drop['Hash'])
        for key in ('FarDeleteGroups', 'SimultaneousGroups'):
            static.setdefault(key, []).append(sorted(ids))
        trees.append(dict(item, actor=bean_ride.TRUNK, source_actor=PALM, source_scene=path,
                          source_hash=tree['Hash'], fruit=ids[1:], collision_shape=PALM + '__Physical'))
    return trees


def forbid_enemies(static, source, bounds, used, srts, api, area=AREA):
    from lake_details import place

    donor, = (a for a in source['Actors'] if a['Hash'] == EXCLUSION_HASH and a['Gyaml'] == EXCLUSION)
    x0, x1, z0, z1 = bounds
    # The stock exclusion box is one metre across before scaling. Extend it
    # past the walls and below the water as well as over the high dunes.
    barrier = place(static, EXCLUSION, area + '/NoEnemies', [(x0 + x1) / 2, 100., (z0 + z1) / 2],
                    [0.] * 3, [x1 - x0 + 40., 120., z1 - z0 + 40.], used, srts, api)
    placed = static['Actors'][-1]
    del placed['Bakeable']
    placed['Dynamic'] = dict(donor['Dynamic'], ForbiddenAll=False, ForbiddenGeneratingEnemy=True,
                             ForbiddenGeneratingEnemyLeeverBig=True)
    if area == AREA:
        # Keep the stock Leever spawner off without suppressing target search.
        placed['Dynamic']['NonEnemySearch'] = False
    return dict(barrier, actor=EXCLUSION, source_scene=STOCK, source_hash=EXCLUSION_HASH, collision_shape=EXCLUSION)


def scenery(source, config):
    actors = [dict(a, Bakeable=False) for a in source['Actors'] if a['Gyaml'].startswith(SCENERY)]
    # Keep the three native offshore actors and their original orientations
    # independent of the tiny replicas alongside the trail.
    for actor in actors:
        if actor['Gyaml'] == SHORE_ROCK:
            x, z = config['offshore_rocks_xz'][str(actor['Hash'])]
            actor['Translate'] = [x, actor['Translate'][1] - config['offshore_rock_drop_m'], z]
    return dict(Actors=actors, FilePath=WORK)


def register_location(settings, static, maps, resource, api, area=AREA, *, title=None, volume=None, raw=None):
    import field_maps
    from community_hall import LOCATION_AREAS, LOCATION_INFO, unmapped_location

    marker, = (a for a in static['Actors'] if a['Gyaml'] == 'LocationArea')
    marker.update(Dynamic={}, Translate=[12., 75., -22.], Scale=[300., 100., 300.])
    if area == AREA:
        marker.update(Translate=[-33.5, 100., -4.15], Scale=[800., 220., 560.])
    if area == NOWHERE:
        marker.update(Translate=[0., 100., 0.], Scale=[810., 200., 810.])
    if volume:
        marker.update(Translate=volume[0], Scale=volume[1])
    old_info, old_areas = maps[LOCATION_INFO], maps[LOCATION_AREAS]
    areas = api.byml.loads(old_areas)
    zone, = areas[STOCK]['Zone']
    point, = zone['PointDataList']
    if point['InstanceID'] != marker['Hash']:
        raise ValueError('Wasteland location marker does not match the zone')
    location = (field_maps.register(settings, marker, area, raw) if area in field_maps.FIELDS
                else unmapped_location(settings, marker, area))
    areas[area] = dict(areas[STOCK], Zone=[dict(zone, LocationName=location,
                                              PointDataList=[dict(point, Trans=marker['Translate'])])])
    info = api.byml.loads(old_info)
    donor, = (row for row in info if row['__RowId'] == zone['LocationName'])
    row = dict(donor, __RowId=location)
    info.append(row)
    maps[LOCATION_INFO] = api.byml.dumps(sorted(info, key=lambda row: row['__RowId']))
    maps[LOCATION_AREAS] = api.byml.dumps(areas)
    for path, old in ((LOCATION_INFO, old_info), (LOCATION_AREAS, old_areas)):
        resource.need(path, resource.get(path) + len(maps[path]) - len(old) + 8192)
    names = {AREA: DESTINATIONS['en'][1], NOWHERE: nowhere_title('en'), island.AREA: island.title('en')}
    return dict(name=title or names[area],
                label=marker['Dynamic']['Location'], location=location)


def add_reef(dynamic, config, tables, used, srts, raw, scene_path, api):
    from lake_details import place

    path = scene_path('KokiriForest_Adult', 'Dynamic')
    native = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(path))['Actors']}
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    reef = []
    # Seat each variant by its lowest rotated point, including hanging plants.
    sites = config['reef'] + config['boundary_plants']
    for index, (variant, x, y, z, yaw, size, inverted) in enumerate(sites):
        donor = LAMP_PLANTS[variant]
        name = native[donor]
        rotation = [math.pi if inverted else 0., math.radians(yaw), 0.]
        scale = [size] * 3
        bounds = api.market_groups.bounds(models[name], rotation, scale, [0.] * 3, api)
        pivot = y - bounds['min'][1] - .12
        if name != f'Land_Kokiri_LampPlant_A_{variant:02d}' or (
                index < len(config['reef']) and pivot + bounds['max'][1] > config['water_center'][1] - 3.):
            raise ValueError(f'Unexpected lamp plant or shallow reef site at {x}, {z}')
        item = place(dynamic, name, f'{AREA}/Reef/{index}', [x, pivot, z], rotation, scale, used, srts, api)
        reef.append(dict(item, actor=name, source_scene=path, source_hash=donor, sand_y=y,
                         collision_shape=name + '__Physical' if variant <= 5 else None))
    return reef


def light_reef(reef, indices, tent, settings, maps, resource, raw, api, village_lights, boat_lights):
    from lake_details import place_points, point_template
    from mansion_garden import outdoor_light_base

    # Luminous materials alone leave no warm pool of light on the seabed.
    scene = outdoor_light_base(maps, api)
    path = api.LIGHT_SCENE.format(AREA)
    maps[REEF_LIGHT] = api.byml.dumps(dict(Name='ReefAmber', Color=dict(R=1., G=.24, B=.025, A=1.),
                                           Intensity=12., SourceRadius=.38, SourceAttenuationDistance=4.4,
                                           IsEnableExposure=False, IsUseColorTemperature=False))
    lights = []
    for index in indices:
        plant = reef[index]
        x, _, z = plant['position']
        lights.append(dict(name=f'{AREA}/Amber/{index}', position=[x, plant['sand_y'] + .78, z]))
    group = dict(setting=REEF_LIGHT, lights=lights + village_lights)
    tent['fill'] = shelter.fill_lights(tent['center'], maps, resource, api)
    place_points(scene, [group, tent['fill'], boat_lights], point_template(raw, api), raw, api)
    maps[path] = api.byml.dumps(scene)
    for key in (REEF_LIGHT, path):
        resource.need(key, len(maps[key]) + 65536)
    settings['LocationalLightScenePlacement'] = api.fmt.work(path)
    return dict(group, scene=path)


def pave_creek(static, profile, used, srts, maps, tables, resource, raw, api):
    from lake_details import place

    # Only the patterned stone and its 3 m square top box, without the
    # Water Temple's floating-platform behaviour. The box top is local Y=0.
    assets, report = api.static_props.make(
        TILE, 'Obj_WaterTemple_FloatFloor_A_02', 'Obj_WaterTemple_FloatBlock_A_02_Top',
        tables, resource, raw, api, radii={'calc': 220., 'display': 400., 'load': 480.},
        instance_headroom=128 * 1024)
    maps.update(assets)
    slabs = []

    def slab(center, width, length, pitch=0., roll=0.):
        scale = [width / (3 * math.cos(roll)), .55, length / (3 * math.cos(pitch))]
        slabs.append(place(static, TILE, f'{AREA}/Creek/{len(slabs)}', center,
                           [pitch, 0., roll], scale, used, srts, api))

    # Overlap both banks of QuickSand_A_01. The wider
    # A_05 mask extends onto the dunes. Each station gives Z and the bank
    # height at X=0. A shared cross slope keeps adjoining edges flush.
    slope = profile['slope_x']
    roll = math.atan(slope)
    stations = profile['stations_zy']
    for (z0, h0), (z1, h1), (left, right) in zip(stations[:-1], stations[1:], profile['spans_x'], strict=True):
        # The final rows follow the south bend. On the other rows move
        # the midpoint east along the slope so the west edge stays put.
        if len(slabs) >= len(profile['spans_x']) - profile['south_rows']:
            left -= profile['south_bank_extra_m']
            right += profile['south_bank_extra_m']
        else:
            right += profile['east_extra_m']
        # Extend only the two outer edges along their existing slopes.
        if not slabs:
            extra = profile['north_tip_extra_m']
            h0 -= extra * (h1 - h0) / (z1 - z0)
            z0 -= extra
        if len(slabs) == len(profile['spans_x']) - 1:
            extra = profile['south_tip_extra_m']
            h1 += extra * (h1 - h0) / (z1 - z0)
            z1 += extra
        x = (left + right) / 2
        y = (h0 + h1) / 2 + slope * x + .04
        pitch = -math.atan((h1 - h0) * math.cos(roll) / (z1 - z0))
        slab([x, y, (z0 + z1) / 2], right - left + 2 * profile['bank_extension_m'], z1 - z0, pitch, roll)

    return dict(report, slabs=slabs)


def add_sea_enemies(static, pairs, used, srts, raw, scene_path, api):
    from lake_details import place

    path = scene_path('WaterTemple', 'Static')
    native = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(path))['Actors']}
    encounters = []
    # Keep surviving shoals' placement hashes stable when a pair is removed.
    for i, (kind, first, second) in pairs.items():
        donor, lift, shape = SEA_ENEMIES[kind]
        if native[donor] != kind:
            raise ValueError(f'Unexpected Water Temple donor for {kind}')
        members = []
        for j, (x, sand, z) in enumerate((first, second)):
            # Use explicit spawns without dungeon room checks, links or
            # switch dependencies. The automatic desert spawner stays off.
            item = place(static, kind, f'{AREA}/Shoal/{i}/{j}', [x, sand + lift, z],
                         [0., math.atan2(-x, -z), 0.], [1.] * 3, used, srts, api)
            del static['Actors'][-1]['Bakeable']
            static['Actors'][-1]['Dynamic'] = {'IsDungeonRoomCheckDisable': True}
            members.append(dict(item, sand_y=sand))
        encounters.append(dict(actor=kind, source_scene=path, source_hash=donor,
                               collision_shape=shape, members=members))
    return encounters


def sea_boundary(dynamic, outline, used, srts, api, *, label='Shore'):
    from community_hall import CAMERA_BARRIER, PLAYER_BARRIER, place_barrier

    # Keep both collision layers on the same expanded shoreline.
    # Stock air walls require baked physics. Use the hall's runtime bodies.
    sections = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        distance = math.hypot(dx, dz)
        count = math.ceil(distance / 30.)
        half = distance / (2 * count) + .65
        rotation = [0., math.atan2(-dz, dx), 0.]
        for i in range(count):
            t = (i + .5) / count
            origin = [a[0] + dx * t, 0., a[1] + dz * t]
            box = ([-half, 40., -.75], [half, 180., .75])
            for actor in (PLAYER_BARRIER, CAMERA_BARRIER):
                # Frame-relative bounds are shared by both collision layers.
                placed = place_barrier(dynamic, actor, f'{AREA}/{label}/{len(sections)}', box,
                                       used, srts, api, frame=(origin, rotation))
                sections.append(placed)
    return dict(outline=outline, sections=sections)


def horse_anchors(config, static, dynamic, used, srts, raw, scene_path, api):
    from lake_details import place

    # Copy the village entrance's three complementary markers. Leave
    # ownership, age and the player's riding state to the native song.
    result = []
    x, _, z = config['landing']
    for layer, actor, key, field in (
        ('Static', 'HorseAnchor', 7099147504993374927, 'horse_home'),
        ('Dynamic', 'OwnedHorseWarpOutsideViewMatrixAnchor', 15084489278729125873, 'horse_warp'),
        ('Dynamic', 'OwnedHorseOverwriteCurrentPositionAnchor', 8483475912635461075, 'horse_entry'),
    ):
        path = scene_path('KakarikoVillage_Adult', layer)
        donor, = (v for v in api.byml.loads(raw(path))['Actors'] if v['Hash'] == key and v['Gyaml'] == actor)
        scene = static if layer == 'Static' else dynamic
        spot = config[field]
        turn = [0., math.atan2(x - spot[0], z - spot[2]), 0.]
        item = place(scene, actor, NOWHERE + '/' + actor, spot, turn, [1.] * 3, used, srts, api)
        placed = scene['Actors'][-1]
        for prop in ('Bakeable', 'Scale'):
            if prop not in donor:
                del placed[prop]
        result.append(dict(item, actor=actor, source_scene=path, source_hash=key))
    return result


def add_nowhere(config, source, marker, west, starts, registry, reference, maps, tables,
                resource, raw, scene_path, banc_path, api):
    from farore_well import identity, place_start
    from lake_details import place
    from community_hall import PLAYER_BARRIER
    from lake_epona_shore import BLOCKER

    # Terrain and the compound grid provide the outer dunes. Leave the
    # flooded field's lake, ruins, triggers and actors out of this scene.
    work = field_scenes.work(NOWHERE)
    static = dict(Actors=[dict(marker)], PhiveHeader=source['PhiveHeader'], FilePath=work)
    dynamic = dict(Actors=[], FilePath=work)
    if NOWHERE in starts or any(row['__RowId'] == NOWHERE for row in registry):
        raise ValueError(f'{NOWHERE} already registered')
    starts[NOWHERE] = {}
    # Come in below the saddle. The horse waits off the east flank
    # of the first arch, clear of the return trigger.
    ground = sea_crossings.sand_height(raw)

    def above_sand(x, z):
        return [x, ground(x, z) + .1, z]

    # The north dune is about ten metres higher than the former takeoff.
    # Retain all six separate floors and the last 1.2 m step to the roof.
    arc = config['carpet_arc']
    rim = arc['drops_m'][-1]
    drops = [rim + 2.2*i for i in reversed(range(len(arc['drops_m'])))]
    config = dict(config, landing=above_sand(6., 255.), horse_home=above_sand(16., 261.),
                  horse_warp=above_sand(16., 265.), horse_entry=above_sand(15., 269.),
                  cucci=above_sand(-62., -117.5), carpet_arc=dict(arc, along_wall_m=106., drops_m=drops))
    landing = config['landing']
    rotation = [0., math.pi, 0.]
    arrival = place_start(starts[NOWHERE], DUNE_START, NOWHERE + '/Arrival', static, dynamic,
                          landing, rotation, api, template=west)
    starts[NOWHERE][''] = dict(starts[NOWHERE][DUNE_START])
    registry.append(dict(reference, __RowId=NOWHERE, BancMain=work))
    used, srts = identity((static, dynamic))
    bird = cucco.place_dune_bird(static, NOWHERE, config, used, srts, raw, scene_path, api)
    horses = horse_anchors(config, static, dynamic, used, srts, raw, scene_path, api)
    limit = config['outer_limit_m']
    cx, cz = config['center_xz']
    tip = 2 * config['inradius_m']
    if tip + 20 >= limit - max(abs(cx), abs(cz)):
        raise ValueError('The terrace needs clearance from the outer dunes')
    args = (static, used, srts, maps, tables, resource, raw, scene_path, api)
    rampart = terrace.walls(config, *args)
    # Check against the three faces, including landings beside a wall.
    distance = max(-(landing[0] - cx) * math.cos(yaw) + (landing[2] - cz) * math.sin(yaw)
                   for yaw in terrace.SIDES)
    if distance <= config['inradius_m'] + rampart['depth_m'] + 5 or max(map(abs, landing[::2])) >= limit - 5:
        raise ValueError('Desert Province must start in the outer dunes')
    quiet = forbid_enemies(static, source, [-limit, limit, -limit, limit], used, srts, api, NOWHERE)
    roof = terrace.paving(config, rampart, *args)
    carpet, = (a for a in source['Actors'] if a['Gyaml'] == CARPET)
    roof['carpets'] = terrace.approach(config, rampart, carpet, static, used, srts, api)
    triforce = terrace.emblem(config, roof, *args)
    roof['rings'] = terrace.masonry(config, roof, *args)
    roof['mist'] = terrace.floor_mist(config, roof, static, used, srts, maps, resource, raw, scene_path, api)
    roof['torches'] = terrace.torches(config, roof, dynamic, used, srts, raw, scene_path, api)
    # Trim 5% of the original width from the west only. Run the entire
    # south wall through the backstop, inside the sea crossing sensor.
    (_, _, gate_z), (_, _, depth), target = sea_crossings.PASSAGES[sea_crossings.BEACH]
    west, east = -limit + .05 * (2 * limit), limit
    north, south = -limit, gate_z + depth - 4.
    if not gate_z < target[2] < south - 1.:
        raise ValueError('The sea crossing needs room to finish before the wall')
    boundary, horse_rim = [], []
    for axis, sides, low, high in ((0, (west, east), north, south), (2, (north, south), west, east)):
        # Overlap adjacent 4 m donor boxes by a metre, including the corners.
        pieces = math.ceil((high - low) / 32.)
        length = (high - low) / pieces
        for sign, edge in zip((-1, 1), sides):
            for i in range(pieces):
                pos, size = [edge, 40., edge], [.5, 35., .5]
                pos[2 - axis] = low + (i + .5) * length
                size[2 - axis] = (length + 1.) / 4
                boundary.append(place(dynamic, PLAYER_BARRIER, f'{NOWHERE}/Edge/{axis}/{sign}/{i}',
                                      pos, [0.] * 3, size, used, srts, api))
                horse_rim.append(place(dynamic, BLOCKER, f'{NOWHERE}/HorseEdge/{axis}/{sign}/{i}',
                                       pos, [0.] * 3, size, used, srts, api))
                del dynamic['Actors'][-1]['Bakeable']

    settings = field_settings(raw, banc_path, api, reference)
    settings.update(Banc={'Main': work}, WorldMgrName=api.fmt.work(WORLD), IsEnableRide=True)
    location = register_location(settings, static, maps, resource, api, NOWHERE, raw=raw)
    maps[banc_path(NOWHERE)] = api.byml.dumps(settings)
    for layer, scene in (('Static', static), ('Dynamic', dynamic)):
        maps[scene_path(NOWHERE, layer)] = api.byml.dumps(scene)
    return dict(area=NOWHERE, source=STOCK, location=location, arrival=arrival, landing=landing, cucci=bird,
                collision=dict(source=STOCK, folder=PHYSICS, tiles=GRID_SIZE ** 2),
                rampart=rampart, roof=roof, triforce=triforce, horse_anchors=horses,
                boundary=dict(actor=PLAYER_BARRIER, limit=limit, sections=boundary, horse_sections=horse_rim,
                              bounds_xz=[west, east, north, south]),
                enemy_exclusion=quiet)


def prioritize_residents(static, dynamic, camp):
    # Keep the original hashes, group references and order within each cast.
    # Put speakers before the hundreds of individual props in each layer.
    speakers = {*camp['speakers'], *camp['tent']['story']}
    swimmers = {*ZORAS.values(), sky_course.HOST, island.SELLER}
    static['Actors'].sort(key=lambda actor: actor.get('Name') not in speakers)
    dynamic['Actors'].sort(key=lambda actor: actor['Gyaml'] not in swimmers)


def add(village, lake, config, pot, shared, resource, raw, scene_path, banc_path, api, *, shed_walk):
    from farore_well import START_POSITIONS, identity, place_start
    from lake_details import place

    byml, fmt = api.byml, api.fmt
    maps = lake['maps']
    tables = {path: byml.loads(shared[path]) for path in (fmt.ACTORINFO, fmt.GAMEACTORINFO)}
    starts = byml.loads(shared[START_POSITIONS])
    valley_starts = valley_bean.legacy_starts(village, lake, starts, scene_path, api)
    for actor in FLOWS:
        path = talk.flow_path(actor)
        if actor in sea_crossings.PROVINCE_ROUTES:
            maps[path] = talk.flowchart(actor, talk.message_file(actor), ('Unused',),
                                        configure=partial(sea_crossings.configure, event=actor))
        else:
            maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 65536)

    layers = ('Static', 'Dynamic')
    field_paths = [scene_path(travel.ADULT, layer) for layer in layers]
    field_static, field_dynamic = (byml.loads(maps[path]) for path in field_paths)
    # The return marker stays active even if the second span is missing.
    spawn, facing = lake_cliff_bridge.add(config['lake_cliff_bridge'], field_static, field_dynamic, lake,
                                         tables, resource, raw, field_paths[0], api)
    lake_starts = {}
    for area in (travel.ADULT, travel.CHILD):
        paths = [scene_path(area, layer) for layer in layers]
        fixed, moving = (byml.loads(maps[path]) for path in paths)
        lake_cliff_bridge.clear_path(area, fixed, moving, lake['report'], api)
        lake_starts[area] = place_start(starts[area], sea_crossings.LAKE_START, area + '/FromMirageSea',
                                        fixed, moving, spawn, facing, api)
        for path, scene in zip(paths, (fixed, moving)):
            maps[path] = byml.dumps(scene)
            if path in village['maps']:
                village['maps'][path] = maps[path]
    source = [byml.loads(raw(scene_path(STOCK, layer))) for layer in layers]
    static, dynamic = (scenery(layer, config) for layer in source)
    marker, = (actor for actor in source[0]['Actors'] if actor['Gyaml'] == 'LocationArea')
    static['Actors'].append(dict(marker))
    # Both courses still use the merchant's carpet as a donor.
    carpet, = (actor for actor in source[0]['Actors'] if actor['Gyaml'] == CARPET)
    static['PhiveHeader'] = source[0]['PhiveHeader']
    used, srts = identity((static, dynamic))
    creek = pave_creek(static, config['creek'], used, srts, maps, tables, resource, raw, api)
    outline = config['perimeter_xz']
    xs, zs = zip(*outline)
    bounds = [min(xs), max(xs), min(zs), max(zs)]
    quiet = forbid_enemies(static, source[0], bounds, used, srts, api)
    wreck = sea_wreck.add(config['shipwreck'], config['water_center'][1], static, used, srts,
                          maps, tables, resource, raw, api)
    shark = sea_shark.add(config['shark'], config['water_center'][1], static, used, srts,
                          maps, tables, resource, raw, api)
    enemies = add_sea_enemies(static, config['enemy_pairs'], used, srts, raw, scene_path, api)
    maps.update(bean_ride.private_pack(bean_ride.TRUNK, PALM, tables, resource, raw, api))
    maps.update(bean_ride.private_pack(bean_ride.RIDE, bean_ride.LEAF, tables, resource, raw, api,
                                           assets=talk.ASSETS, deck_y=config['landing'][1],
                                           water_y=config['water_center'][1]))
    cucco.prepare_dune_bird(maps, tables, resource, raw, api)
    bird = cucco.place_dune_bird(static, AREA, config, used, srts, raw, scene_path, api, name=cucco.ACTOR)
    bird.update(flag=cucco.FOLLOWING, suspended_by=sky_course.ACTIVE)
    palms = add_palms(static, config['palms'], used, srts, raw, scene_path, api)
    leaf_path = scene_path('DesertColossus_Adult', 'Static')
    leaf, = (a for a in byml.loads(raw(leaf_path))['Actors'] if a['Hash'] == bean_ride.LEAF_HASH)
    if leaf['Gyaml'] != bean_ride.LEAF or not leaf.get('Rails'):
        raise ValueError('Expected the adult Desert Colossus bean platform')
    # Lower the launch deck with the other landings, keeping the same cruise altitude.
    heading = math.radians(config['landing_yaw_degrees'])
    dx = config['bean_distance_m'] * math.sin(heading)
    dz = config['bean_distance_m'] * math.cos(heading)
    x, y, z = config['landing']
    pack = api.zstool.Sarc(raw(f'Pack/Actor/{bean_ride.LEAF}.pack.zs'))
    hull = 'Obj_Plant_MagicBeanLeaf_A_01__Physical'
    shape = byml.loads(pack.read(f'Phive/ShapeParam/{hull}.phive__ShapeParam.bgyml'))
    deck = shape['AutoCalc']['Max']['Y']
    ride = place(dynamic, bean_ride.RIDE, AREA + '/Bean', [x + dx, y - deck - bean_ride.LAND_DROP, z + dz],
                 [0.] * 3, [1.] * 3, used, srts, api)
    ride.update(actor=bean_ride.RIDE, source_actor=bean_ride.LEAF, source_scene=leaf_path,
                source_hash=leaf['Hash'], collision_shape=hull, deck_y=y - bean_ride.LAND_DROP,
                cruise_y=y + bean_ride.LIFT_M, water_deck_y=config['water_center'][1] + bean_ride.WATER_CLEARANCE,
                speed_mps=2 * bean_ride.RUN_MPS)
    # Each board has its own Check event, independent of the Lake Hylia rental.
    def board(name, position, facing, *, scene=dynamic, ids=(used,srts)):
        import harbor_signs
        if name == sky_course.SIGN:
            return harbor_signs.place_board(name, harbor_signs.FLIGHT, position, facing, dynamic,
                                             (used, srts), maps, tables, resource, raw, api)
        donor = config['bean_sign_donor']
        maps[f'Pack/Actor/{name}.pack.zs'], info, shape = cucco.check_prop(
            name, cucco.SIGN_MODEL, donor['source_scene'], donor['source_hash'], 1.8,
            tables, resource, raw, api, shape_name=cucco.SIGN_SHAPE)
        model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)
        sx, sy, sz = position
        foot = min(model['ModelAabbMin']['Y'], shape['Min']['Y'])
        yaw = math.atan2(facing[0] - sx, facing[2] - sz)
        sign = place(scene, name, name, [sx, sy - foot, sz], [0., yaw, 0.], [1.] * 3, *ids, api)
        return dict(info, **sign, ground_y=sy)

    ride['sign'] = board(RIDE_SIGN, config['bean_sign'], config['landing'])
    plants = add_reef(dynamic, config, tables, used, srts, raw, scene_path, api)
    ground = sea_crossings.sand_height(raw)
    tall_palms = island.island_garden.colossus_palms(config['colossus_palms'], ground, AREA + '/Oasis/',
                                                     static, (used, srts), raw, scene_path, api)
    visitors = add_zoras(dynamic, config, ground, used, srts, maps, tables, resource, raw, api)
    # A single full-lake surface carries its own water collision heightfield.
    # The northern notch leaves the sandy walk east of the palms dry,
    # even where its low point dips below the level of the sea.
    # The ridge west of the Keeper's basin hides the mesh and swim edge.
    donor, = (a for a in field_dynamic['Actors'] + field_static['Actors'] if a['Hash'] == WATER_HASH)
    if donor['Gyaml'] != WATER:
        raise ValueError('Unexpected Lake Hylia water donor')
    water_turn = [0., math.radians(config['water_yaw_degrees']), 0.]
    water = place(dynamic, WATER, AREA + '/Lake', config['water_center'], water_turn,
                  [config['water_scale']] * 3, used, srts, api)
    dynamic['Actors'][-1]['Name'] = AREA
    dynamic['Actors'][-1]['Dynamic'] = donor['Dynamic']
    del dynamic['Actors'][-1]['Bakeable']
    ocean = dynamic['Actors'][-1]

    boundary = sea_boundary(dynamic, outline, used, srts, api)

    registry = byml.loads(shared[hall.BANC_INFO])
    if AREA in starts or any(row['__RowId'] == AREA for row in registry):
        raise ValueError(f'{AREA} already registered')
    west, = (a for a in source[0]['Actors'] if a['Hash'] == WEST_START and a['Gyaml'] == 'StartPos')
    # Keep the original start name and ID for existing travel and saves.
    # Face across the sea from the southwestern island.
    position = config['landing']
    rotation = [0., math.radians(config['landing_yaw_degrees']), 0.]
    if position[1] <= config['water_center'][1]:
        raise ValueError('The landing must stay above the water')
    starts[AREA] = {}
    arrival = place_start(starts[AREA], START, AREA + '/West', static, dynamic,
                          position, rotation, api, template=west)
    starts[AREA][''] = dict(starts[AREA][START])
    race = sky_course.add(config['lantern_run'], static, dynamic, starts[AREA], west, bird, carpet,
                          used, srts, maps, tables, resource, raw, scene_path, api, water_y=config['water_center'][1])
    # Stand behind the east-facing host, clear of the bird and the jump to carpet one.
    sx, _, sz = race['host']['position']
    sx -= config['lantern_run']['sign_west_m']
    race['sign'] = board(sky_course.SIGN, (sx, ground(sx, sz), sz), config['lantern_run']['cucci'])
    bind_zora_model(sky_course.HOST, 'Green', maps, tables, resource, api)
    race['host'].update(color='Green', model_path=zora_model_path(ZORAS['Green']))
    bookmarks = sea_markers.install(config['lantern_run']['colors'], maps, tables, resource, raw, api)
    # Use the unfrozen village for the sea, even on adult visits.
    reference, = (row for row in registry if row['__RowId'] == 'ZoraDomain_Child')
    # Keep the Gerudo score in the explorable province, without the
    # time-of-day sounds during the seal. The duel has its own mix.
    valley, = (row for row in registry if row['__RowId'] == 'GerudoValley_Adult')
    colossus, = (row for row in registry if row['__RowId'] == 'DesertColossus_Adult')
    province = dict(valley, SoundSceneryName=colossus['SoundSceneryName'], IsEnabledTimeSound=False)
    registry.append(dict(reference, __RowId=AREA, BancMain=WORK))
    lake['report']['nowhere'] = add_nowhere(config['nowhere'], source[0], marker, west, starts, registry,
                                            province, maps, tables, resource, raw, scene_path, banc_path, api)
    camp = shelter.add(config['shelter'], pot, source[1], static, dynamic, starts[AREA], west, maps, tables,
                       resource, raw, scene_path, api, sea_level=config['water_center'][1])
    import heroes_call
    import light_temple_finale as finale
    garden = village['report']['mansion_garden']
    desert = [byml.loads(maps[scene_path(NOWHERE, layer)]) for layer in ('Static', 'Dynamic')]
    garden['finale'] = finale.add_scene(
        heroes_call.battle_layout(), *desert, settings=byml.loads(maps[banc_path(NOWHERE)]),
        registry=registry, starts=starts, start_template=west, portal=garden['portal'],
        maps=maps, tables=tables, resource=resource, raw=raw, api=api, scene_path=scene_path, banc_path=banc_path)
    guays = sea_guay.add(config['white_guays'], static, dynamic, maps, tables, resource, raw, scene_path, api)
    crossings = sea_crossings.add(static, dynamic, starts, west, maps, tables, resource, raw,
                                 scene_path, api, ground, config, lake['report']['nowhere']['roof'])
    province_settings = byml.loads(maps[banc_path(NOWHERE)])
    crossings['fortress_light'] = sea_crossings.fortress_light(
        crossings['fortress'], province_settings, maps, resource, raw, api)
    maps[banc_path(NOWHERE)] = byml.dumps(province_settings)
    village_site = sea_village.add(config, visitors['Drummer'], static, dynamic, ground,
                                   maps, tables, resource, raw, scene_path, api)
    pier = island.shore(config['palm_island'], config['water_center'][1], static, dynamic, starts[AREA],
                        west, ground, maps, tables, resource, raw, scene_path, api)
    # Match the outdoor child fountain by Jabu-Jabu on both islands.
    # Preserve the sea's world settings and its own Zora's Domain audio.
    fountain, = (r for r in registry if r['__RowId'] == island.SOUND_SCENE)
    island_ref = dict(reference, SoundSceneryName=fountain['SoundSceneryName'],
                      IsEnabledTimeSound=fountain['IsEnabledTimeSound'])
    lake['report']['palm_island'] = island.add(config['palm_island'], source[0], marker, west, ocean, starts,
                                               registry, island_ref, maps, tables, resource, raw, scene_path, banc_path, api,
                                               shed_walk=shed_walk, bridge=lake['report']['cliff_bridge'])
    import dusk_site
    lake['report']['dusk_island'] = dusk_site.add(config['palm_island'], static, dynamic, ground, source[0], marker,
                                             west, ocean, starts, registry, island_ref, maps, tables,
                                             resource, raw, scene_path, banc_path, api, board=board, shed_walk=shed_walk)
    crossings['lake_starts'] = lake_starts
    for path, data in ((START_POSITIONS, starts), (hall.BANC_INFO, registry), *tables.items()):
        if isinstance(data, list):
            data.sort(key=lambda row: row['__RowId'])
        old = shared[path]
        shared[path] = byml.dumps(data)
        resource.need(path, resource.get(path) + max(0, len(shared[path]) - len(old)) + 8192)

    settings = field_settings(raw, banc_path, api, reference)
    location = register_location(settings, static, maps, resource, api, raw=raw)
    split = len(config['reef'])
    markers = plants[split:]
    points = [(p['position'][0], p['sand_y'], p['position'][2]) for p in markers]
    # The southern forest and the Desert Province arches mark the two
    # unlit stretches of the perimeter.
    def marked(a, b):
        if min(a[2], b[2]) >= 185.:
            return True
        x, z = sea_crossings.TRAILS[sea_crossings.RING][0]
        return a[0] > x > b[0] and max(a[2], b[2]) < z + 10. and math.dist(a, b) < 100.

    if not points or any(math.dist(a, b) > 50 and not marked(a, b)
                         for a, b in zip(points, points[1:] + points[:1])):
        raise ValueError('Mirage Sea needs boundary lights outside the forest crossing')
    indices = config['reef_light_indices'] + list(range(split, len(plants)))
    lights = light_reef(plants, indices, camp['tent'], settings, maps, resource, raw, api, village_site['lights'],
                        pier['lighting'])
    sunny_weather(settings, maps, resource, api)
    maps[banc_path(AREA)] = byml.dumps(settings)
    prioritize_residents(static, dynamic, camp)
    for layer, scene in zip(layers, (static, dynamic)):
        maps[scene_path(AREA, layer)] = byml.dumps(scene)
    lake['report']['flooded_wasteland'] = dict(
        area=AREA, source=STOCK, lantern_run=race, arrival=arrival, shelter=camp, white_guays=guays,
        collision=dict(source=STOCK, folder=PHYSICS, tiles=GRID_SIZE ** 2),
        location=location, creek=creek, crossings=crossings, wreck=wreck, shark=shark,
        reef=plants[:split], reef_lights=lights, bookmarks=bookmarks,
        palms=palms, colossus_palms=tall_palms, bean=ride, legacy_valley_starts=valley_starts,
        cucci=bird, enemy_exclusion=quiet,
        weather=WORLD, sea_zoras=visitors, boat_village=village_site, island_boat=pier,
        water=dict(water, actor=WATER, source_scene=travel.ADULT, source_hash=WATER_HASH,
                   collision_shape=f'Phive/ModelHeightField/{WATER}.bphhf'),
        boundary=dict(boundary, bounds_xz=bounds, plants=markers), enemy_pairs=enemies)
