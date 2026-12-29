"""Short, non-blocking invitations from the three minigame hosts."""

import character_talk as talk

LABEL = 'Passing'
RANGE = 6.
DURATION = 105.
# Mountain, sea and Hammer Hall.
LINES = {
    'en': ("Let's play a game.", 'Try your luck in the air.', 'Bring your hammer.'),
    'de': ('Lass uns spielen.', 'Versuch dein Glück in der Luft.', 'Bring deinen Hammer mit.'),
    'es': ('¡Vamos a jugar!', 'Prueba suerte en el aire.', 'Trae tu martillo.'),
    'fr': ('On fait une partie ?', 'Tente ta chance dans les airs.', 'Apporte ta masse.'),
    'it': ('Facciamo un gioco!', 'Tenta la fortuna in volo.', 'Porta il martello.'),
    'pt': ('Vamos jogar!', 'Tente a sorte no ar.', 'Traga seu martelo.'),
    'nl': ('Zullen we spelen?', 'Waag je kans in de lucht.', 'Neem je hamer mee.'),
    'pl': ('Zagrajmy!', 'Spróbuj szczęścia w powietrzu.', 'Weź swój młot.'),
    'ru': ('Давай сыграем!', 'Испытай удачу в воздухе!', 'Захвати молот.'),
    'ja': ('遊ぼうゴロ！', '空で運試ししない？', 'ハンマーを持ってきてね。'),
    'ko': ('한판 놀자!', '하늘에서 운을 시험해 봐.', '망치를 가져와.'),
    'zh': ('一起玩游戏吧！', '来空中试试运气吧。', '记得带上锤子。'),
}


def line(language, index):
    return LINES.get(language, LINES['en'])[index]


def attach(graph, host, *, disabled=None):
    """Run beside Talk. Leaving the radius rearms the invitation."""
    motion = 'AISchedule.action.ReflectFlyMove.module'
    here = graph.native(motion, 'QueryActorGetPosition')
    distance = graph.native(motion, 'QueryMathCalcVectorDistance',
                            FromVector=here, ToVector=graph.player_position())
    for pin in distance['Properties']['Bool']:
        if pin['Name'] == 'IsCalcXZDistance':
            pin['Default Value'] = False
    # The hosts have custom roots and no AISchedule. Use the same
    # independent label and table inputs as the surprised Deku Scrub.
    show = graph.native('Scrub_Deku.action.surprise.module', 'OneShotRequestBalloonMessageWithoutAISchedule',
                        DisplayFrame=DURATION, Label=LABEL, Mstxt=talk.message_file(host))
    near = graph.select(graph.less_equal(distance, RANGE),
                        graph.sequence(graph.wait_frames(6), show, graph.wait_frames(450)), graph.dummy())
    if disabled is not None:
        near = graph.select(disabled, graph.dummy(), near)
    graph.nodes[0]['Plugs']['Child'].append({'Name': '', 'Node Index': near['Node Index']})


def stationary(host, idle, raw, api, *, busy):
    from light_temple_echo import Graph

    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    graph = Graph(talk.interaction_graph(host, host, command=idle), common)
    attach(graph, host, disabled=graph.read(busy))
    return graph.binary()
