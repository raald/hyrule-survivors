"""Wake a brief, cosmetic copy of the garden emitter when either Zelda attacks."""

from pathlib import Path

SOURCE = 'EftLoc_FinalBattleField_ZeldaMagic_00'
ACTOR = 'Housing_YoungZeldaSwingLight'
PACK = f'Pack/Actor/{ACTOR}.pack.zs'
HOLDER_KEY = 'YoungZeldaSwingLight'
SPIN_HOLDER_KEY = 'YoungZeldaSpinLight'
CHARGED_SPIN = 'Player.action.chargeattack.module'
NATIVE_CUE = 'Magic'
DUEL_MULTIPLIER = 1.5
SCALE = .30
FORWARD = .75
HEIGHT = .35
SPIN_SCALE = .975
SPIN_HEIGHT = -.40
DURATION = 18
FADE = 6


def build_emitter(raw, common, tables, resource, api):
    from light_temple_echo import actor_graph

    donor = raw(f'Pack/Actor/{SOURCE}.pack.zs')
    archive = api.zstool.Sarc(donor)
    files = {path: archive.read(path) for path in archive.names()}
    stock_actor = api.byml.loads(files.pop(api.fmt.actor_path(SOURCE)))
    components = stock_actor['Components']
    if 'AIInfoRef' in components:
        raise ValueError(f'Unexpected behavior on stock emitter {SOURCE}')

    # Leave the stock user and animation-free emitter intact. It plays Magic
    # as an Always trigger when awakened, with its own VSET resource loaded.
    # This root only retires the effect after the burst.
    graph = actor_graph(ACTOR, common)
    fade = graph.native('Common.event.root', 'OneShotXLinkFadeByKey',
                        KeyName=NATIVE_CUE, IsELink=True, IsSLink=False, IsKill=False)
    retire = graph.native('EquipmentCommon.event.root', 'OneShotGenericDeleteThisActor')
    graph.root(graph.sequence(graph.wait_frames(DURATION), fade, graph.wait_frames(FADE), retire))
    info = f'AI/AIInfo/{ACTOR}.engine__actor__AIInfo.bgyml'
    root = f'AI/{ACTOR}.root.ainb'
    components['AIInfoRef'] = '?' + info
    # A parent-owned emitter should not be activated by its distance from the
    # point where it was preloaded. Only the player's hold slot wakes it.
    components.pop('GameLifeConditionRef', None)
    actor_path = api.fmt.actor_path(ACTOR)
    files.update({actor_path: api.byml.dumps(stock_actor), root: graph.binary(),
                  info: api.byml.dumps({'RootAIRef': f'Work/AI/Root/{Path(root).stem}.ain'})})
    for path in (actor_path, root, info):
        resource.need(path, len(files[path]) + 8192)

    for path in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO):
        row, = (r for r in tables[path] if r['__RowId'] == SOURCE)
        entry = dict(row, __RowId=ACTOR)
        if path == api.fmt.ACTORINFO:
            # One live effect, with room for its small private lifetime graph.
            entry['InstanceHeapSize'] = type(row['InstanceHeapSize'])(row['InstanceHeapSize'] + 65536)
            if 'ActorName' in entry:
                entry['ActorName'] = ACTOR
        tables[path].append(entry)
    binary = api.zsmod.sarc_pack(files, like=donor)
    resource.need(PACK, len(binary) + 65536)
    return binary


def add_holder(pack, resource, api, player):
    actor = api.byml.loads(pack[api.fmt.actor_path(player)])['Components']
    path = actor['ActorHolderRef'][1:]
    holder = api.byml.loads(pack[path])
    shared = holder['$parent'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
    stock = api.byml.loads(pack[shared])['ActorHoldSettings']['Scrub_Business']
    if not stock['IsCreateFirstWithHolder'] or stock['IsEnableCancelSleepWithHolder']:
        raise ValueError('Expected a stock preloaded sleeping actor slot')
    settings = dict(stock, Actor=api.fmt.work(api.fmt.actor_path(ACTOR)), MaxActors=1,
                    IsEnableWaitCreateAndIgnition=False, IsSetInstanceNameHoldActor=False)
    settings.pop('InstanceNameForHoldActor', None)
    # A slash followed by a spin must not wait for the first burst to fade.
    # Both slots reuse the same small emitter pack.
    holder['ActorHoldSettings'].update({key: dict(settings) for key in (HOLDER_KEY, SPIN_HOLDER_KEY)})
    pack[path] = api.byml.dumps(holder)
    resource.need(path, len(pack[path]) + 8192)


def attack(raw, common, zelda_outfit, adult_outfits):
    """Add a finite visual action without owning the stock sword attack."""
    from ainb import AINB
    from light_temple_echo import Graph
    import sheik_blade
    import waystone_travel as travel

    data = AINB.from_binary(raw).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    native, = (node for node in data['Nodes'] if 'Is Root Node' in node['Flags'])
    if native['Node Type'] != 'Element_Simultaneous':
        raise ValueError(f'Unexpected sword attack root in {data["Filename"]}')
    graph = Graph(data, common)
    children = native['Plugs']['Child']
    idle = graph.dummy()
    position = graph.native('AISchedule.action.ReflectFlyMove.module', 'QueryActorGetPosition')
    rotation = graph.native('Common.action.smash.module', 'QueryActorGetMat33F')
    spin = data['Filename'] == CHARGED_SPIN
    # ChargeAttack is the release action. The existing Charge action owns
    # the wind-up. Keep the larger flash centered on Zelda as she spins.
    if spin:
        key, scale, offset = SPIN_HOLDER_KEY, SPIN_SCALE, (0., SPIN_HEIGHT, 0.)
    else:
        key, scale = HOLDER_KEY, SCALE
        offset = graph.native('DungeonBossCommon.event.root', 'QueryMathRotateMat33FAndVector3f',
                              Mat33F=rotation, Vector=(0., HEIGHT, FORWARD))
    point = graph.look_at(position, offset)
    def burst(size):
        return graph.native('CancelSleepFallingRock_3.module', 'OneShotActorHolderTryCancelSleepActor',
                            Index=0, Key=key, Pos=point, Rot=rotation, Scale=(size,) * 3)

    player = sheik_blade.PLAYER
    is_child = graph.native(player, 'QueryIsPlayerChild')
    sword = sheik_blade.current_sword(graph)
    head = graph.native(player, 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=0)
    torso = graph.native(player, 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=1)
    child = graph.select(sheik_blade.actor_is(graph, head, zelda_outfit), burst(scale), idle)
    adult = idle
    light = burst(scale * DUEL_MULTIPLIER)
    for outfit in adult_outfits:
        adult = graph.select(sheik_blade.actor_is(graph, torso, outfit), light, adult)
    flash = graph.select(graph.read(travel.ERA), graph.select(is_child, child, idle),
                         graph.select(is_child, idle, adult))
    era = idle
    for weapon in (*sheik_blade.SWORDS, *sheik_blade.ZELDA_BLADES.values(), *sheik_blade.DREAM_BLADES.values()):
        era = graph.select(sheik_blade.actor_is(graph, sword, weapon), flash, era)
    available = graph.select(graph.native('Area.root', 'QueryIsPlayingMainEvent'), idle, era)
    children.append({'Name': '', 'Node Index': available['Node Index']})
    return graph.binary()
