"""Private item-get model, captions and ownership of the Forgotten Codex."""
import math
import random

ITEM = 'Mountain_SheikahChronicles'
CARRIED = 'HasSheikahChronicles'
MODEL = 'Mountain_Chronicles'
ATLAS = 'Mountain_Chronicles_Brown_Leather_Alb'

# In inscription order, from the first trailhead to the far side.
FOOT, PEAK, ASH, VERSE = STONES = (
    'SnowMountain_FootStone', 'SnowMountain_SummitStone', 'BurntMountain_FlameStone', 'BurntMountain_BurialStone'
)
TEXT = {
    'en': ('Forgotten Codex', 'You found the {}!', 'Show it to Impa. She’ll know how to read it.',
           'You are just one climb and one\ndescent away from finding all\nyour answers.',
           'The fiery needle of the lake will\nopen the way. Carry a flame over\nto the other side.',
           'Join the blue flame and the\nscorched soil.'),
    'de': ('Vergessener Kodex', 'Du hast den {} gefunden!', 'Zeig ihn Impa. Sie kann ihn lesen.',
           'Nur ein Aufstieg und ein Abstieg\ntrennen dich noch von all deinen\nAntworten.',
           'Die feurige Nadel des Sees wird\nden Weg öffnen. Trage eine Flamme\nauf die andere Seite.',
           'Vereine die blaue Flamme mit\nder verbrannten Erde.'),
    'fr': ('Codex oublié', 'Tu as trouvé le {} !', 'Montre-le à Impa. Elle saura le lire.',
           'Une ascension et une descente\nte séparent de toutes les réponses\nque tu cherches.',
           'L’aiguille de feu du lac ouvrira\nla voie. Emporte une flamme\nde l’autre côté.',
           'Unis la flamme bleue à la terre\ncalcinée.'),
    'es': ('Códice olvidado', '¡Has encontrado el {}!', 'Enséñaselo a Impa. Sabrá leerlo.',
           'Solo una subida y una bajada\nte separan de todas las respuestas\nque buscas.',
           'La aguja de fuego del lago abrirá\nel camino. Lleva una llama al\notro lado.',
           'Une la llama azul con la tierra\nabrasada.'),
    'it': ('Codice dimenticato', 'Hai trovato il {}!', 'Mostralo a Impa. Saprà leggerlo.',
           'Solo una salita e una discesa\nti separano da tutte le risposte\nche cerchi.',
           'L’ago di fuoco del lago aprirà\nla via. Porta una fiamma\ndall’altra parte.',
           'Unisci la fiamma blu alla terra\nbruciata.'),
    'nl': ('Vergeten Codex', 'Je hebt de {} gevonden!', 'Laat hem aan Impa zien. Zij kan hem lezen.',
           'Nog één klim en één afdaling\nen je vindt alle antwoorden\ndie je zoekt.',
           'De vurige naald van het meer\nzal de weg openen. Draag een vlam\nnaar de andere kant.',
           'Verenig de blauwe vlam met\nde verschroeide aarde.'),
    'pl': ('Zapomniany kodeks', 'Oto {}!', 'Pokaż go Impie. Ona go odczyta.',
           'Tylko jedno wejście i jedno\nzejście dzielą cię od wszystkich\nodpowiedzi.',
           'Ognista igła jeziora otworzy\ndrogę. Zanieś płomień\nna drugą stronę.',
           'Połącz błękitny płomień\nze spaloną ziemią.'),
    'ru': ('Забытый кодекс', 'Найден {}!', 'Покажи его Импе. Она его прочтёт.',
           'Всего один подъём и один спуск\nотделяют тебя от ответов\nна все вопросы.',
           'Огненная игла озера откроет\nпуть. Перенеси пламя\nна другую сторону.',
           'Соедини синее пламя\nс выжженной землёй.'),
    'ja': ('忘れられた古文書', '「{}」を見つけた！', 'インパに見せよう。読み方を知っているはずだ。',
           'ひとたび登り　ひとたび下れば\nすべての答えが見つかる。',
           '湖の炎の針が道を開く。\n炎を向こう側へ運べ。', '青い炎と焦げた大地を結べ。'),
    'ko': ('잊힌 고문서', '{} 획득!', '임파에게 보여 주자. 읽을 수 있을 것이다.',
           '한 번 오르고 한 번 내려가면\n모든 답을 찾을 수 있다.',
           '호수의 불타는 바늘이 길을 연다.\n불꽃을 반대편으로 옮겨라.', '푸른 불꽃과 불탄 땅을 하나로 이으라.'),
    'zh': ('失落的古籍', '你找到了《{}》！', '拿给英帕看看吧。她一定读得懂。',
           '只要上山一次，再下山一次，\n就能找到所有的答案。',
           '湖中的火焰之针将开辟道路。\n把火焰带到另一边。', '让蓝色火焰与焦土相遇。'),
    'pt': ('Códice Esquecido', 'Você encontrou o {}!', 'Mostre-o a Impa. Ela saberá lê-lo.',
           'Só uma subida e uma descida\nseparam você de todas\nas respostas que procura.',
           'A agulha de fogo do lago abrirá\no caminho. Leve uma chama\npara o outro lado.',
           'Una a chama azul à terra\nqueimada.'),
}


def labels(language):
    from character_dialogue import colored_text
    title, message, caption = TEXT.get(language, TEXT['en'])[:3]
    # German uses the accusative after the article in the pickup text.
    pickup = 'Vergessenen Kodex' if language == 'de' else title
    text = message.encode().replace(b'{}', colored_text(pickup, 3))
    return {ITEM+'_Name': title, ITEM+'_Caption': caption, ITEM+'_GetMessage': text, ITEM+'_GetCaption': caption}


def inscriptions(language):
    from character_talk import pages_table
    lines = (*TEXT.get(language, TEXT['en'])[3:], 'One I seek, One I know,\nOne I see, One I call.')
    return {name: pages_table((line,)) for name, line in zip(STONES, lines, strict=True)}


def compile_stones(destination):
    from lake_cucco_companion import compile_check, anonymous
    for name, cards in inscriptions('en').items():
        compile_check(name, name, tuple(cards), anonymous, destination)


def paint():
    from snow_models import noise_field
    rng = random.Random(420)
    grain = noise_field(rng)

    def pixel(i,j):
        # The right margin contains the cut paper, leather edge and brass.
        x, y = abs(i-186), abs(j-256)
        speck = 19*(rng.random()-.5)
        if i >= 464:
            g = 35*math.cos((i-475)*.13)
            return 203+g, 140+g, 51+.5*g
        if i >= 416:
            f = 13*math.cos(j*1.35)+grain(i*.02,j*2.5)*30
            return 213+f, 179+f, 122+f
        hide = 14*grain(i*.033,j*.033)+12*grain(i*.29,j*.29)
        edge = min(180-x,249-y)
        r = math.hypot(x,y)
        ring = abs(r-127)
        if i<372 and (ring < 6 or 14 < edge < 17 or 22 < edge < 24):
            g = 38*math.cos(ring*.64) + 10*math.sin(i*.14+j*.13)
            return 213+g,152+g,53+.55*g
        ray = min(x,y) + max(x,y)*.15
        angle = math.atan2(y,x)
        if r < 160 and (ray<24 or (r<110 and r*(.55+abs(math.sin(angle*12)))<54)):
            f = min(1., (24-ray)*.068 + 35/(r+4))
            return 255, 190+65*f, 36+217*f
        halo = max(0.,1.-r/128.)**2*155
        return 95+hide+halo+speck, 43+.65*hide+.68*halo, 24+hide*.53

    return [[tuple(max(0,min(255,round(v))) for v in pixel(i,j)) for i in range(512)] for j in range(512)]


def volume():
    from snow_models import Mesh, face
    mesh = Mesh()
    board, skin, paper, gilt = (6,7,360,498), (375,14,32,476), (419,8,40,490), (469,8,38,472)

    def block(x,y,z,w,h,d,panel,cover=None):
        a,b = x-w/2,x+w/2
        l,t = y-h/2,y+h/2
        u,v = z-d/2,z+d/2
        for p,q in (((a,u),(a,v)), ((a,v),(b,v)), ((b,v),(b,u)), ((b,u),(a,u))):
            face(mesh,(p[0],l,p[1]),(q[0],l,q[1]),(q[0],t,q[1]),(p[0],t,p[1]),
                 cover if cover and p[1]==q[1] else panel)
        for k,r,s in ((t,v,u),(l,u,v)):
            face(mesh,(a,k,r),(b,k,r),(b,k,s),(a,k,s),panel)

    block(0,0,0,.276,.387,.058,paper)
    for sign in (-1,1):
        block(0,0,.035*sign,.30,.414,.013,skin,board)
        for y in (-.193,.193):
            for x in (-.133,.133):
                block(x,y,.043*sign,.036,.03,.005,gilt)
    block(-.144,0,0,.033,.414,.088,skin)
    for y in (-.177,-.108,.108,.177):
        block(-.145,y,0,.036,.012,.094,gilt)
    block(.143,0,0,.028,.043,.09,gilt)
    return mesh
