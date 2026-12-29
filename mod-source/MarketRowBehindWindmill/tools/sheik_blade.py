"""Give Sheik her cutscene dagger and control outfit-specific sword rendering."""

import waystone_travel as travel

ACTOR = 'Weapon_Sword_SheikKokiri'
PACK = f'Pack/Actor/{ACTOR}.pack.zs'
DAGGER = 'Dm_Item_Sheik_knife'
DAGGER_MODEL = f'Model/Npc_Hylia_WU_Sheik.{DAGGER}.bfres.zs'
SWORDS = (travel.MASTER_SWORD, travel.KOKIRI_SWORD)
BIGGORON = 'Weapon_Sword_Biggoron'
CHILD_BIGGORON = BIGGORON + '_HousingChild'
CHILD_BIGGORON_PACK = f'Pack/Actor/{CHILD_BIGGORON}.pack.zs'
GET_IN_EVENT = 'Event/EventFlow/Dm_SY_GetInEvent.bfevfl.zs'
REWARD_CHECK = 'BigGoronSword_GetAndEquipCheck'
ZELDA_BLADES = {stock: stock + '_HousingZelda' for stock in SWORDS}
ZELDA_PACKS = tuple(f'Pack/Actor/{name}.pack.zs' for name in ZELDA_BLADES.values())
DREAM_BLADES = {stock: stock + '_CastleDreamLight' for stock in SWORDS}
ATTACKS = tuple(f'AI/Player.action.{action}.module.ainb'
                for action in ('basicattack', 'chargeattack', 'dodgeattack', 'jumpattack'))
HIDDEN = 'Housing_YoungZeldaSwordHidden'
HIDE_MASTER_SHEATH = 'Housing_OutfitHideMasterSheath'
MASTER_SHEATH = 'Weapon_Sheath_070'
KOKIRI_SHEATH = 'Weapon_Sheath_Kokiri'
INVISIBLE_SHEATH = 'Weapon_Sheath_HousingHidden'
INVISIBLE_PACK = f'Pack/Actor/{INVISIBLE_SHEATH}.pack.zs'
SHEATHS = {name: f'Pack/Actor/{name}.pack.zs' for name in (MASTER_SHEATH,)}
PLAYER = 'Player.event.root'
SWORD_SLOT = 0  # Native dynamic-equipment slot for the melee weapon.
VISIBILITY_DONOR = 'PoeSisters.action.transformreturnfromdamage.module'
DRAWN_DONOR = 'Player.sub.action.hookshot.module'


def build_weapon(raw, tables, resources, api, *, stock=travel.KOKIRI_SWORD, name=ACTOR):
    import kings_second_helping_dreams as dreams

    native = raw(f'Pack/Actor/{stock}.pack.zs')
    donor = api.zstool.Sarc(native)
    files = {path: donor.read(path) for path in donor.names()}
    actor_path = api.fmt.actor_path(name)
    actor = api.byml.loads(files.pop(api.fmt.actor_path(stock)))
    components = actor['Components']
    tracked = [actor_path]
    if name == ACTOR:
        knife = api.zstool.Sarc(raw(f'Pack/Actor/{DAGGER}.pack.zs'))
        appearance = api.byml.loads(knife.read(api.fmt.actor_path(DAGGER)))['Components']['ModelInfoRef']
        model_data = knife.read(appearance[1:])
        model = api.byml.loads(model_data)
        if model != {'FmdbName': DAGGER, 'ModelProjectName': 'Npc_Hylia_WU_Sheik'} or not resources.get(DAGGER_MODEL):
            raise ValueError('The stock Sheik cutscene knife model is not registered in this ROMFS')
        model_path = f'Component/ModelInfo/{name}.engine__component__ModelInfo.bgyml'
        files.pop(components['ModelInfoRef'][1:])
        components['ModelInfoRef'] = '?' + model_path
        files[model_path] = model_data
        tracked.append(model_path)
    else:
        if name not in (*ZELDA_BLADES.values(), *DREAM_BLADES.values()) or stock != travel.MASTER_SWORD:
            raise ValueError(f'Unexpected Zelda magic weapon donor: {name} from {stock}')
        # AtSound dispatches the swing to the weapon actor's SLink user.
        # The private magic actors need no sword whoosh. Leave both retail
        # weapons and the player's shared audio bank untouched.
        files.pop(components['SLinkRef'][1:])
        components['SLinkRef'] = ''

    # An empty reference is treated as a fallback by the equipment binder.
    # Give all three routes an explicit sheath actor with no visible model.
    weapon = api.byml.loads(files.pop(components['WeaponRef'][1:]))
    if name in DREAM_BLADES.values():
        # Match the ordinary young Zelda proxy's reach and bite, but
        # triple the real attack instead of speeding up damage animations.
        weapon['BaseAttack'] = type(weapon['BaseAttack'])(weapon['BaseAttack'] * dreams.THREEFOLD_LIGHT)
    hidden = api.fmt.work(api.fmt.actor_path(INVISIBLE_SHEATH))
    weapon.update(SheathName=hidden, ReplaceSheathName=hidden, ReplaceSheathNameBindZ=hidden)
    weapon_path = f'Component/WeaponParam/{name}.game__component__WeaponParam.bgyml'
    components['WeaponRef'] = '?' + weapon_path
    files[weapon_path] = api.byml.dumps(weapon)
    tracked.append(weapon_path)
    files[actor_path] = api.byml.dumps(actor)
    binary = api.zsmod.sarc_pack(files, like=native)
    for path in tracked:
        resources.need(path, len(files[path]) + 8192)
    resources.need(f'Pack/Actor/{name}.pack.zs', max(resources.get(f'Pack/Actor/{stock}.pack.zs'), len(binary)) + 65536)
    for path, rows in tables.items():
        source, = [row for row in rows if row['__RowId'] == stock]
        row = dict(source, __RowId=name)
        if path == api.fmt.ACTORINFO:
            row['ActorName'] = name
            if name == ACTOR:
                cutscene, = (entry for entry in rows if entry['__RowId'] == DAGGER)
                row.update(**model, ModelAabbMin=cutscene['ModelAabbMin'], ModelAabbMax=cutscene['ModelAabbMax'],
                           InstanceHeapSize=max(source['InstanceHeapSize'], cutscene['InstanceHeapSize']),
                           PreActorRenderInfoHeapSize=max(source['PreActorRenderInfoHeapSize'],
                                                          cutscene['PreActorRenderInfoHeapSize']))
            else:
                row.pop('SLinkUserName', None)
        if 'PouchCategory' in row:
            row.update(IsAutoSaveAfterGet=False, PouchSpecialDeal='NotPushToPouch')
        rows.append(row)
    return binary


def build_child_biggoron(raw, tables, resources, api):
    """The children need the complete small-sword actor hierarchy and animation defaults."""
    small = raw(f'Pack/Actor/{travel.KOKIRI_SWORD}.pack.zs')
    large = raw(f'Pack/Actor/{BIGGORON}.pack.zs')
    kokiri, big = map(api.zstool.Sarc, (small, large))
    files = {path: kokiri.read(path) for path in kokiri.names() if not path.startswith('Phive/')}
    actor = api.byml.loads(files.pop(api.fmt.actor_path(travel.KOKIRI_SWORD)))
    components = actor['Components']
    donor = api.byml.loads(big.read(api.fmt.actor_path(BIGGORON)))['Components']

    # Keep the contact shape and visible scabbard aligned with the full-sized model.
    for ref in ('ModelInfoRef', 'PhysicsRef'):
        files.pop(components[ref][1:])
        components[ref] = donor[ref]
        path = donor[ref][1:]
        files[path] = big.read(path)
    files.update({p: big.read(p) for p in big.names() if p.startswith('Phive/')})
    params = api.byml.loads(files.pop(components['WeaponRef'][1:]))
    original = api.byml.loads(big.read(donor['WeaponRef'][1:]))
    for key in ('BaseAttack', 'Range', 'SheathName', 'SheathRotateOffset', 'SheathTransOffset',
                'ReplaceSheathName', 'ReplaceSheathNameBindZ'):
        params[key] = original[key]
    private = f'Component/WeaponParam/{CHILD_BIGGORON}.game__component__WeaponParam.bgyml'
    components['WeaponRef'] = '?' + private
    root = api.fmt.actor_path(CHILD_BIGGORON)
    files[root] = api.byml.dumps(actor)
    files[private] = api.byml.dumps(params)
    for path in (root, private):
        resources.need(path, len(files[path]) + 8192)
    binary = api.zsmod.sarc_pack(files, like=small)
    resources.need(CHILD_BIGGORON_PACK, max(len(binary), resources.get(f'Pack/Actor/{BIGGORON}.pack.zs')) + 65536)

    for path, rows in tables.items():
        small_row, = (row for row in rows if row['__RowId'] == travel.KOKIRI_SWORD)
        big_row, = (row for row in rows if row['__RowId'] == BIGGORON)
        row = dict(small_row, __RowId=CHILD_BIGGORON)
        if path == api.fmt.ACTORINFO:
            row['ActorName'] = CHILD_BIGGORON
            for key in ('ModelProjectName', 'FmdbName', 'ModelAabbMin', 'ModelAabbMax', 'ModelVariationFmabName'):
                row[key] = big_row[key]
            for key in ('InstanceHeapSize', 'PreActorRenderInfoHeapSize'):
                row[key] = max(small_row[key], big_row[key])
        elif path == api.fmt.GAMEACTORINFO:
            row['ModelVariationAnims'] = big_row['ModelVariationAnims']
        elif 'PouchCategory' in row:
            row.update(IsAutoSaveAfterGet=False, PouchSpecialDeal='NotPushToPouch',
                       WeaponSheathName=big_row['WeaponSheathName'], EquipmentPerformance=big_row['EquipmentPerformance'])
        rows.append(row)
    return binary


def patch_biggoron_reward(stock):
    """The reward must not wait on a private blade while its event suspends swaps."""
    import io
    from evfl import EventFlow
    from evfl.event import SwitchEvent
    from evfl.util import make_index

    flow = EventFlow()
    flow.read(stock)
    chart = flow.flowchart
    check, = (entry for entry in chart.entry_points if entry.name == REWARD_CHECK)
    master = check.main_event.v
    query = 'EventQueryPlayerIsEquipWeapon'
    if (chart.name != 'Dm_SY_GetInEvent' or not isinstance(master.data, SwitchEvent)
            or master.data.actor_query.v.v != query or master.data.actor.v.identifier.name != 'Player_Event'
            or master.data.params.data != {'ArmorName': travel.MASTER_SWORD, 'WeaponSlot': SWORD_SLOT}
            or set(master.data.cases) != {1}):
        raise ValueError('Unexpected Biggoron reward equipment check')
    # A match (case zero) returns from this subflow. Keep the two original
    # equipment checks and the one-frame retry unchanged for everyone else.
    event = travel.EventGraph(chart)
    gate = master
    for blade in (ACTOR, *ZELDA_BLADES.values()):
        gate = event.switch('Keep' + blade, 'Player_Event', query, {1: gate},
                            {'ArmorName': blade, 'WeaponSlot': SWORD_SLOT})
    check.main_event = make_index(gate)
    result = io.BytesIO()
    if not flow.write(result):
        raise ValueError('Could not write the Biggoron reward equipment check')
    EventFlow().read(result.getvalue())
    return result.getvalue()


def build_invisible_sheath(raw, tables, resources, api):
    source_path = f'Pack/Actor/{KOKIRI_SHEATH}.pack.zs'
    original = raw(source_path)
    pack = api.zstool.Sarc(original)
    files = {path: pack.read(path) for path in pack.names()}
    actor = api.byml.loads(files.pop(api.fmt.actor_path(KOKIRI_SHEATH)))
    components = actor['Components']
    native_model = components.pop('ModelInfoRef')[1:]
    files.pop(native_model)
    path = api.fmt.actor_path(INVISIBLE_SHEATH)
    files[path] = api.byml.dumps(actor)
    resources.need(path, len(files[path]) + 8192)
    binary = api.zsmod.sarc_pack(files, like=original)
    resources.need(INVISIBLE_PACK, max(resources.get(source_path), len(binary)) + 65536)
    for path in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO):
        source, = (r for r in tables[path] if r['__RowId'] == KOKIRI_SHEATH)
        row = dict(source, __RowId=INVISIBLE_SHEATH)
        if path == api.fmt.ACTORINFO:
            row.update(ActorName=INVISIBLE_SHEATH, FmdbName='', ModelProjectName='')
            row.pop('PreActorRenderInfoHeapSize', None)
        tables[path].append(row)
    return binary


def current_sword(graph):
    return graph.native(PLAYER, 'QueryEquipmentUserGetDynamicEquipmentActorLink', DynamicEquipmentSlot=SWORD_SLOT)


def sword_drawn(graph, player_pack):
    return graph.native(DRAWN_DONOR, 'QueryEquipmentUserIsStateDrawnDynamicEquipmentSlot',
                        archive=player_pack, DynamicEquipmentSlot=SWORD_SLOT)


def actor_is(graph, actor, name):
    return graph.native(PLAYER, 'QueryCheckActorFileName', Actor=actor, ActorFileName=name)


def with_blade_selected(graph, yes, no):
    # The temporary actor never becomes the selected inventory item in the save.
    selected = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                            GameDataFullName=travel.EQUIPPED_SWORD)
    return graph.select_text(selected, tuple((name, yes) for name in SWORDS), no)


def with_adult_sheik(graph, outfits, yes, no):
    torso = graph.native(PLAYER, 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=1)
    outfit = no
    for name in outfits:
        outfit = graph.select(actor_is(graph, torso, name), yes, outfit, hold=True)
    adult_only = graph.select(graph.native(PLAYER, 'QueryIsPlayerChild'), no, outfit, hold=True)
    return graph.select(graph.read(travel.ERA), no, adult_only, hold=True)


def sword_visible(graph, visible):
    return graph.native(VISIBILITY_DONOR, 'OneShotEquipmentUserRequestSetVisible',
                        DynamicEquipmentSlot=SWORD_SLOT, IsVisible=visible)


def pedestal(graph, remove):
    """Yield the melee slot to the real Master Sword for the native ceremony."""
    idle = graph.dummy()
    show = graph.sequence(sword_visible(graph, True), graph.write(HIDDEN, False))
    # The draw can replace a hidden Kokiri sword partway through the event.
    # Leave that sword, the two-handed sword and empty slots to the game.
    selected = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                            GameDataFullName=travel.EQUIPPED_SWORD)
    release_proxy = graph.select_text(selected, [(travel.MASTER_SWORD, remove)], idle)
    master = actor_is(graph, current_sword(graph), travel.MASTER_SWORD)
    return graph.select(master, show, release_proxy)


def refresh(graph, outfits, zelda_head, duel_worn, player_pack):
    """Fit the live melee slot to the outfit and restore the pouch selection on exit."""
    from carpenter_construction import CURRENT_BANC
    import kings_second_helping_dreams as dreams

    sword = current_sword(graph)
    idle = graph.dummy()
    settled = graph.native(PLAYER, 'ExecuteEquipmentUserWaitCreationFinishedAll')
    state = graph.native('Bokoblin.action.strafe.module', 'QueryEquipmentUserGetCurrentEquipmentState',
                         DynamicEquipmentSlot=SWORD_SLOT)

    def equip(name, initial=state):
        request = graph.native(PLAYER, 'OneShotEquipmentUserRequestCreateDynamicEquipment',
                               EquipmentSlot=SWORD_SLOT, EquipmentState=initial, IsNoRelationPouch=True,
                               EquipmentName=name)
        return graph.sequence(request, settled)

    restore = graph.native(PLAYER, 'OneShotPlayerEquipDynamicEquipmentFromGameData', EquipmentSlot=SWORD_SLOT)
    restore_stock = graph.sequence(restore, settled, sword_visible(graph, True), graph.write(HIDDEN, False))
    remove = idle
    for name in (ACTOR, CHILD_BIGGORON, *ZELDA_BLADES.values(), *DREAM_BLADES.values()):
        remove = graph.select(actor_is(graph, sword, name), restore_stock, remove, hold=True)
    substitute = equip(ACTOR)
    install = graph.select(actor_is(graph, sword, ACTOR), idle, remove, hold=True)
    # At the Lake Stone the two adults can exchange proxy weapons
    # directly. Restoring Link's blade first would show it for one tick.
    for name in (*SWORDS, *ZELDA_BLADES.values()):
        install = graph.select(actor_is(graph, sword, name), substitute, install, hold=True)
    if_sheik = with_adult_sheik(graph, outfits, with_blade_selected(graph, install, remove), remove)

    selected = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                            GameDataFullName=travel.EQUIPPED_SWORD)
    # Only replace an actual equipped adult model, never a missing slot or
    # a temporary quest prop. The saved selection remains the original item.
    # A proxy created already sheathed can follow the player's root instead
    # of the back socket. Bind it in hand first, then use the same slot-only
    # stow request as Dm_SY_GetInEvent/Event632. Never start an attack.
    drawn = sword_drawn(graph, player_pack)
    stow = graph.native(PLAYER, 'OneShotEquipmentUserRequestChangeState',
                        DynamicEquipmentSlot=SWORD_SLOT, EquipmentState=2)
    # Check the live slot again after creation so a menu swap can't stow a
    # different weapon. An already drawn sword must stay drawn.
    finish = graph.select(actor_is(graph, current_sword(graph), CHILD_BIGGORON), stow, idle, hold=True)
    in_hand = equip(CHILD_BIGGORON, initial=1)
    create_big = graph.select(drawn, in_hand, graph.sequence(in_hand, graph.wait_frames(1), finish), hold=True)
    fit_big = graph.select(actor_is(graph, sword, BIGGORON), create_big, remove, hold=True)
    keep_big = graph.select(actor_is(graph, sword, CHILD_BIGGORON), idle, fit_big, hold=True)
    young_link = graph.select_text(selected, [(BIGGORON, keep_big)], remove)
    ordinary_cases, dream_cases = [], []
    for stock, name in ZELDA_BLADES.items():
        dream = DREAM_BLADES[stock]
        fit = remove
        replacement = equip(name)
        for previous in (stock, dream, ACTOR):
            fit = graph.select(actor_is(graph, sword, previous), replacement, fit, hold=True)
        ordinary = graph.select(actor_is(graph, sword, name), idle, fit, hold=True)
        dream_fit = graph.select(actor_is(graph, sword, dream), idle, equip(dream), hold=True)
        ordinary_cases.append((stock, ordinary))
        dream_cases.append((stock, dream_fit))
    # Give a borrowed move-set even if the player entered without a sword.
    fallback = DREAM_BLADES[travel.KOKIRI_SWORD]
    loan = graph.select(actor_is(graph, sword, fallback), idle, equip(fallback), hold=True)
    ordinary = graph.select_text(selected, [(BIGGORON, keep_big), *ordinary_cases], remove)
    dream_gear = graph.select_text(selected, [(BIGGORON, keep_big), *dream_cases], loan)
    current_banc = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                                GameDataFullName=CURRENT_BANC)
    combat_night = graph.select_text(current_banc,
                    [(dreams.AREAS[name], dream_gear) for name in dreams.COMBAT_ROSTERS], ordinary)
    mode = graph.select(graph.read(dreams.COMBAT_ACTIVE), combat_night, ordinary, hold=True)
    if_zelda = graph.select(zelda_head, mode, young_link, hold=True)
    # Both private blades use Master Sword damage. The adult keeps the
    # retail two-handed sword, never the child's animation adapter.
    duel = graph.select_text(selected, ordinary_cases, remove)
    adult = graph.select(duel_worn, duel, if_sheik, hold=True)
    child = graph.select(graph.native(PLAYER, 'QueryIsPlayerChild'), if_zelda, adult, hold=True)
    return child, remove


def biggoron_visible(graph, sword, show, otherwise):
    # The adult actor can occupy the child's slot for a frame before the
    # full-sized child adapter binds. Neither owes its visibility to a flag.
    for name in (BIGGORON, CHILD_BIGGORON):
        otherwise = graph.select(actor_is(graph, sword, name), show, otherwise)
    return otherwise


def outfit_visibility(graph, when_sheik, zelda_worn, player_pack):
    """Render the live melee actor independently of the slower equipment poll."""
    idle = graph.dummy()
    hidden = graph.read(HIDDEN)
    show = graph.sequence(sword_visible(graph, True), graph.select(hidden, graph.write(HIDDEN, False), idle))
    hide = graph.sequence(sword_visible(graph, False), graph.select(hidden, idle, graph.write(HIDDEN, True)))
    restore = graph.select(hidden, show, idle)
    sword = current_sword(graph)
    # A native menu swap can put the real sword back before the next
    # equipment poll. Keep it covered until the replacement finishes.
    blades = restore
    for name in (*SWORDS, *ZELDA_BLADES.values(), *DREAM_BLADES.values()):
        blades = graph.select(actor_is(graph, sword, name), hide, blades)
    blades = biggoron_visible(graph, sword, show, blades)
    knife = actor_is(graph, sword, ACTOR)
    # The costume already has a knife at the hip. Only the drawn
    # Kokiri/Master proxy needs a separate visible model.
    in_hand = graph.select(sword_drawn(graph, player_pack), show, hide)
    sheik = when_sheik(graph.select(knife, in_hand, blades), restore)
    zelda = graph.select(zelda_worn, graph.select(knife, hide, blades), restore)
    return zelda, sheik


def build_sheath(sheath, raw, common, resources, api):
    """Hide a separate scabbard without changing either weapon or its socket."""
    import character_idle
    from light_temple_echo import Graph

    pack_path = SHEATHS[sheath]
    original = raw(pack_path)
    pack = api.zstool.Sarc(original)
    files = {path: pack.read(path) for path in pack.names()}
    actor_path = api.fmt.actor_path(sheath)
    actor = api.byml.loads(files[actor_path])
    components = actor['Components']
    if 'AIInfoRef' in components:
        raise ValueError(f'Unexpected stock AI for {sheath}')
    name = f'{sheath}.root'
    info_path = f'AI/AIInfo/{sheath}.engine__actor__AIInfo.bgyml'
    ai_path = f'AI/{name}.ainb'
    components['AIInfoRef'] = '?' + info_path

    data = character_idle.graph()
    data.update(Filename=name, Nodes=[], Commands=[])
    graph = Graph(data, common)
    hidden = graph.read(HIDE_MASTER_SHEATH)
    wait_ai = '_LocalModule_a8365e20ba42.module'
    wait_hide = graph.native(wait_ai, 'ExecuteWaitInputTrue', Input=hidden)
    show_condition = graph.native('BabyDodongo.brain.landbattle.module', 'QueryInvertBool', Bool=hidden)
    wait_show = graph.native(wait_ai, 'ExecuteWaitInputTrue', Input=show_condition)
    fade_type = 'OneShotGameModelControllerSetVisible'
    hide = graph.native('Common.event.root', fade_type, IsVisible=False)
    show = graph.native('Common.event.root', fade_type, IsVisible=True)
    graph.root(graph.sequence(wait_hide, hide, wait_show, show, loop=True))
    files.update({actor_path: api.byml.dumps(actor), ai_path: graph.binary(),
                  info_path: api.byml.dumps({'RootAIRef': f'Work/AI/Root/{name}.ain'})})
    for path in (actor_path, ai_path, info_path):
        resources.need(path, len(files[path]) + 8192)
    binary = api.zsmod.sarc_pack(files, like=original)
    resources.need(pack_path, max(resources.get(pack_path), len(binary)) + 65536)
    return binary
