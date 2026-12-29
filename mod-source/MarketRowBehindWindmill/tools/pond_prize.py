"""Hammer Hall prizes, item presentation, and compatibility with old bag bonuses."""
from pathlib import Path

import carpenter_flags as flags
import fortress_visit as logic
import island_boat as ib


OWNED = ib.UNLOCKS[ib.MAJORA]
ITEM = ib.ITEMS[ib.MAJORA]
# Retain the old save slots. Only migration and interrupted payouts read them.
CLAIMED = 'LakeHyliaHousing_PondBombBonus'
BAG_DUE = 'LakeHyliaHousing_PondBagPresentationDue'
RESET_USED = 'LakeHyliaHousing_PondRewardResetUsed'
SAVED_FLAGS = (CLAIMED, BAG_DUE, RESET_USED)
CAPACITY = 'PouchContentMaxNum.Bomb'
STOCK = 'PouchData.Item_Bomb.StockNum'
PENDING = 'LakeHyliaHousing_PondPendingReward'
SAIL, RUPEES = 1, 2
TIERS = (('Small', 20), ('Medium', 30), ('Large', 40))
MINUTES = 1
PAYOUT_RUPEES = 20
RUPEES_HELD = 'PlayerStatus.CurrentRupee'
WALLET = 'PouchContentMaxNum.Rupee'
WALLET_LIMITS = (200, 500, 1000)
MAX_RUPEES = max(WALLET_LIMITS)
NO_RECORD = 99
BEST = tuple(f'LakeHyliaHousing_PondBest{part}' for part in ('Minutes', 'Seconds', 'Milliseconds'))
SAVED_BEST = tuple(zip(BEST, (NO_RECORD, 0, 0)))
SAVED_INTS = (*SAVED_BEST, (PENDING, 0))
SEQUENCES = ('Sequence/AfterEvent.module.ainb', 'Sequence/AfterLoadSaveData.module.ainb')
RED_RUPEE = 'Obj_Rupee_Red'
RED_TEXT = {
    'en': 'You got a Red Rupee!\nIt’s worth 20 rupees.',
    'de': 'Du hast einen roten Rubin erhalten!\nEr ist 20 Rubine wert.',
    'es': '¡Has recibido una rupia roja!\nVale 20 rupias.',
    'it': 'Hai ricevuto una rupia rossa!\nVale 20 rupie.',
    'fr': 'Tu as reçu un rubis rouge !\nIl vaut 20 rubis.',
}


def bag_flag(tier):
    return 'IsGet.Item_BombBag_' + tier


def set_int(event, name, key, value, after):
    return event.action(name, 'GameDataActor', 'EventTriggerSetGameDataInt',
                        {'GameDataName': key, 'Index': -1, 'Value': value}, after)


def compared(event, name, key, value, cases):
    return event.switch(name, 'GameDataActor', 'EventQueryIsGameDataInt', cases,
                        {'GameDataName': key, 'Index': -1, 'Value': value})


def capped_reward(event, amount, grant, after):
    """Keep the original payout for a full prize. Only fill the space left for a partial one."""
    from evfl.util import make_index

    if not 0 < amount <= MAX_RUPEES:
        raise ValueError(f'Unexpected rupee prize: {amount}')
    fill = event.action('FillWallet', 'GameDataActor', 'EventTriggerCopyGameDataInt',
                        {'SrcGameDataName': WALLET, 'SrcGameDataIndex': -1,
                         'DstGameDataName': RUPEES_HELD, 'DstGameDataIndex': -1}, after)
    # Check the result as well for imported saves with nonstandard limits.
    grant.data.nxt = make_index(event.switch('CheckPrizeBalance', 'GameDataActor', 'EventQueryCompareGameDataInt',
                                            {0: fill, 1: after},
                                            dict(GameDataA=WALLET, GameDataB=RUPEES_HELD, Operator=4)))
    # For every stock tier, prevent even a momentary overflow before the HUD updates.
    pay = grant
    for limit in WALLET_LIMITS:
        fits = fill if amount >= limit else compared(
            event, f'PrizeFits{limit}', RUPEES_HELD, limit - amount, {0: grant, 1: grant, 2: fill})
        pay = compared(event, f'WalletSize{limit}', WALLET, limit, {0: pay, 1: fits, 2: pay})
    room = event.switch('WalletHasRoom', 'GameDataActor', 'EventQueryCompareGameDataInt',
                        {0: pay, 1: after}, dict(GameDataA=RUPEES_HELD, GameDataB=WALLET, Operator=4))
    # Never debit an already overfull save. Repair only its capacity.
    repair = set_int(event, 'LimitWallet', WALLET, MAX_RUPEES, room)
    return compared(event, 'CheckWalletLimit', WALLET, MAX_RUPEES, {0: room, 1: room, 2: repair})


def flag_event(event, name, key, value, after):
    return event.action(name, 'GameDataActor', 'EventTriggerSetGameDataBool',
                        {'GameDataName': key, 'Index': -1, 'Value': value}, after)


def check_flag(event, name, key, yes, no):
    return event.switch(name, 'GameDataActor', 'EventQueryIsGameDataBool', {0: yes, 1: no},
                        {'GameDataName': key, 'Index': -1})


def queue(event, timer, result, prize):
    save = event.action('SaveQualifiedRun', 'GameSystemActor', 'EventTriggerRequestAutoSave', {}, prize)
    sail = set_int(event, 'QueueSail', PENDING, SAIL, save)
    money = set_int(event, 'QueueRupees', PENDING, RUPEES, save)

    def qualify(name, otherwise):
        first = check_flag(event, name + 'AlreadyEarnedSail', OWNED, otherwise, sail)
        return compared(event, name + 'UnderTargetTime', timer[0], MINUTES, {0: first, 1: otherwise, 2: otherwise})

    finish = qualify('Clear', result)
    new_record = qualify('Record', money)
    return personal_best(event, timer, new_record, finish)


def present(event, card, item, label, after):
    from evfl.util import make_index

    restore = event.action('Restore' + label + 'Camera', 'EventCamera', 'EventMoveCameraToSavePoint',
                           {'IsWaitEnd': True, 'MoveFrame': 0, 'CollisionInterpolateSkip': False,
                            'ReviseMode': 0, 'IsRestoreDoF': True}, after)
    remove = event.action('Hide' + label, 'Player_Event', 'EventDeleteShowItem',
                          {'IsWaitEnd': True, 'IsFadeOut': False, 'IsScaleOut': False,
                           'ChangeVisibleOffWithRequestDelete': False}, restore)
    end = event.action('Stop' + label + 'Effect', 'EventEffectEmitter', 'EventEffectStopGetItem', {}, remove)
    card.data.nxt = make_index(end)
    flash = event.action(label + 'Effect', 'EventEffectEmitter', 'EventEffectStartGetItem',
                         {'GameDataName': '', 'ActorName': item, 'IsBottleDemo': False}, card)
    fanfare = event.action(label + 'Fanfare', 'SoundSystemActor', 'EventTriggerSoundStartFanfare',
                           {'GameDataName': '', 'IsEnableIntro': False, 'ActorName': item}, flash)
    show = event.action('Show' + label, 'Player_Event', 'EventIgnitionShowItem', {
        'IsWaitEnd': True, 'ItemPos': [0., 0., 0.], 'IsScale': False, 'CreateTime': 0.,
        'IsInvalidateShadow': True, 'IsAsPlay': True, 'ASCommand': 'Rotate_GetDemo',
    }, fanfare)
    pose = event.action('Hold' + label, 'Player_Event', 'EventPlayerPlayASForFlowchart', {
        'IsAllSlot': True, 'ForceFadeFrame': 0., 'KeepOneTimeAnm': False, 'ASCommand': 'DemoGet',
        'UseAnmDriven': False, 'IsWaitEnd': False, 'ClothWarpMode': -1,
    }, show)
    import waystone_travel as travel
    angle = check_flag(event, label + 'Young', travel.ERA,
                       item_camera(event, label + 'Child', pose, child=True),
                       item_camera(event, label + 'Adult', pose, child=False))
    # Keep the item-specific focus setup, then take the in-event high shot.
    camera = angle if item == RED_RUPEE else event.call(
        label + 'ItemCamera', 'Dm_SY_Get', 'Dm_SY_Get_Camera', {'ActorName': item}, angle)
    model = event.action('Create' + label, 'Player_Event', 'EventCreateShowItemFromActorFileName',
                         {'IsWaitEnd': True, 'Actor': item}, camera)
    return event.action('Save' + label + 'Camera', 'EventCamera', 'EventTriggerCameraSavePoint', {}, model)


def item_camera(event, label, pose, *, child):
    # Dm_SY_GetInEvent 269/397, expressed relative to Player_Event so
    # rewards need no transient Dm_Locator. The adult aims 2.10 m back
    # and 1.19 m down from the locator, the child directly at the player.
    return event.action(label + 'Angle', 'EventCamera', 'EventMoveToTargetPosCamera', {
        'IsWaitEnd': True, 'MoveTime': 0, 'PosVectorSetType': 3, 'AtVectorSetType': 4,
        'Actor1ActorName': 'Player_Event', 'Actor2ActorName': 'Player_Event',
        'Actor1InstanceName': '', 'Actor2InstanceName': '',
        'PosVector': [0., 1.96, 1.5] if child else [0., 2.65, 1.75],
        'AtVector': [0., 1.2, 0.] if child else [0., 1.46, -.35],
        'IsIgnorePosVectorReferenceActorRot': False, 'IsIgnoreAtVectorReferenceActorRot': False,
        'IsPosVectorReferenceActorPosOnce': True, 'IsAtVectorReferenceActorPosOnce': False,
        'TargetFovy': 50. if child else 41.7, 'FovySetType': 0, 'CameraCollisionMode': 1,
        'CameraCollisionLookAtActor': 0, 'CameraCollisionLookAtActorOffset': [0., 1.5, 0.],
        'LookAtDis': -1., 'MoveTotargetPosType': 0, 'MoveToTargetPosCalcMode': 0,
        'MoveTimeLater': 0, 'DelayLater': 0, 'StartAccelerateRate': 0., 'EndRecelerateRate': 0.,
        'IsLinearMove': False, 'LatShiftRange': 0., 'LongShiftRange': 0.,
        'EnableCameraAlpha': True, 'IsEnableRevertFast': False,
    }, pose)


def pending_reward(event, sail, rupees, otherwise=None):
    # Keep the switch table in native key order. At the porch the
    # ordinary no-prize case (0) must be reachable before either payout.
    cases = {0: otherwise} if otherwise is not None else {}
    cases.update({1: sail, 2: rupees})
    pending = compared(event, 'PendingReward', PENDING, SAIL, cases)
    return check_flag(event, 'LegacyPresentationDue', BAG_DUE, sail, pending)


def recover_reward(event, payout, otherwise):
    # Credit a qualifying run saved before the sail became the prize.
    sail = set_int(event, 'RecoverSail', PENDING, SAIL, payout)
    seconds = compared(event, 'SavedRecordHasSeconds', BEST[1], 0, {0: otherwise, 1: otherwise, 2: sail})
    fraction = compared(event, 'SavedRecordHasFraction', BEST[2], 0, {0: seconds, 1: seconds, 2: sail})
    fast = compared(event, 'SavedRecordUnderTarget', BEST[0], MINUTES, {0: fraction, 1: otherwise, 2: otherwise})
    return check_flag(event, 'AlreadyHasSail', OWNED, otherwise, fast)


def claim(event, cards):
    from evfl.util import make_index

    save = event.action('SavePayout', 'GameSystemActor', 'EventTriggerRequestAutoSave', {})
    wallet = event.action('CloseRupeeDisplay', 'UISystemActor', 'EventCloseRupeeDisplay', {'IsWaitEnd': True}, save)
    settled = event.action('WaitForWallet', 'UISystemActor', 'EventWaitStableNumDisplay', {'IsWaitEnd': True}, wallet)
    red = present(event, cards['RedRupee'], RED_RUPEE, 'RedRupee', settled)
    receive = event.action('ReceiveRedRupee', 'PouchSystemActor', 'EventTriggerAddOrRemovePouchContent', {
        'Actor': RED_RUPEE, 'Num': 1, 'IsEquipDIrect': False, 'IsSetMessageTargetActorName': True, 'IsGetEvent': True,
    }, red)
    receive = capped_reward(event, PAYOUT_RUPEES, receive, red)
    opened = event.action('OpenRupeeDisplay', 'UISystemActor', 'EventOpenRupeeDisplay', {
        'IsWaitEnd': True, 'IsNeedMaxNum': False, 'IsWaitOpenAnim': True, 'IsWaitChoiceBtnIn': False,
    }, receive)
    cards['Rupees'].data.nxt = make_index(set_int(event, 'ClearPendingRupees', PENDING, 0, opened))
    paid = set_int(event, 'ClearPendingSail', PENDING, 0, save)
    shown = flag_event(event, 'ClearLegacyPresentation', BAG_DUE, False, paid)
    grant = flag_event(event, 'ClaimSail', OWNED, True, shown)
    cards['Sail'].data.nxt = make_index(present(event, cards['Prize'], ITEM, 'Majora', grant))
    return pending_reward(event, cards['Sail'], cards['Rupees'])


def personal_best(event, timer, record, following, *, best=BEST):
    faster = record
    for index, (source, target) in reversed(tuple(enumerate(zip(timer, best, strict=True)))):
        faster = event.action(f'SaveFasterTime{index}', 'GameDataActor', 'EventTriggerCopyGameDataInt',
                              {'SrcGameDataName': source, 'SrcGameDataIndex': -1,
                               'DstGameDataName': target, 'DstGameDataIndex': -1}, faster)
    cursor = following
    for index, (source, target) in reversed(tuple(enumerate(zip(timer, best, strict=True)))):
        args = {'GameDataA': source, 'GameDataB': target}
        equal = following
        if index < len(best) - 1:
            equal = event.switch(f'EqualRecordPart{index}', 'GameDataActor', 'EventQueryCompareGameDataInt',
                                 {0: cursor, 1: following}, dict(args, Operator=0))
        cursor = event.switch(f'FasterRecordPart{index}', 'GameDataActor', 'EventQueryCompareGameDataInt',
                              {0: faster, 1: equal}, dict(args, Operator=4))
    return compared(event, 'HasRecordedTime', best[0], NO_RECORD, {0: cursor, 1: faster, 2: faster})


def sequences(romfs):
    from ainb import AINB
    from light_temple import AREAS, waypoints

    def read(path):
        return AINB.from_binary((romfs / path).read_bytes()).as_dict()

    after_event, after_load = map(read, SEQUENCES)
    retry = read('Sequence/Retry.module.ainb')['Nodes']
    boolean, dummy = (after_event['Nodes'][i] for i in (36, 39))
    parent, current, write, less, selector = (retry[i] for i in (7, 9, 10, 11, 12))
    if [n['Name'] for n in (boolean, dummy, parent, current, write, less)] != [
        'SeqQueryGetNonStructGameDataBool', 'SeqExecuteGenericDummyAction', 'SeqQueryGetNonStructGameDataStruct',
        'SeqQueryGetGameDataInt', 'SeqOneShotSetGameDataInt', 'SeqQueryMathLessS32',
    ]:
        raise ValueError('Unexpected native bomb-capacity sequence templates')

    for path, graph, root in zip(SEQUENCES, (after_event, after_load), (9, 15), strict=True):
        def add(template, *, queries=(), replace=None, **values):
            node = logic.add_node(graph, template)
            node['Flags'] = [f for f in node['Flags'] if f != 'Is Root Node']
            node['Queries'] = list(queries)
            for slots in node['Parameters']['Inputs'].values():
                for slot in slots:
                    if slot['Name'] in values:
                        slot['Default Value'] = values[slot['Name']]
                    if replace is not None and slot['Node Index'] >= 0:
                        slot['Node Index'] = replace
            return node

        def branch(query, yes, no):
            node = add(selector, queries=(query,), replace=query)
            node['Plugs']['Generic'][0]['Node Index'] = query
            node['Plugs']['Child'] = [{'Node Index': item, 'Name': case}
                                      for item, case in ((yes, 'True'), (no, 'False'))]
            return node['Node Index']

        end = add(dummy)['Node Index']
        struct_name, field = CAPACITY.split('.')
        group = add(parent, GameDataFullName=struct_name)
        group['Plugs'] = {}
        group_index = group['Node Index']
        node = graph['Nodes'][root]
        if node['Node Type'] != 'Element_Sequential':
            raise ValueError(f'Unexpected sequence root in {path}')
        # Chests and loose rupee bundles read this same pouch capacity.
        # Leave every valid wallet and the player's balance untouched.
        wallet = WALLET.split('.')[1]
        limit = add(current, queries=(group_index,), replace=group_index, GameDataName=wallet)['Node Index']
        valid = add(less, queries=(limit,), replace=limit, S32Base=MAX_RUPEES + 1)
        valid['Plugs']['Int'][0]['Node Index'] = limit
        clamp = add(write, queries=(group_index,), replace=group_index,
                    GameDataName=wallet, Value=MAX_RUPEES)['Node Index']
        guard = branch(valid['Node Index'], end, clamp)
        # Run after native save repair on load and before returning from an event.
        children = node['Plugs']['Child']
        children.insert(0 if path == SEQUENCES[0] else len(children), {'Node Index': guard, 'Name': ''})
        if path == SEQUENCES[1]:
            # Remove the retired Hammer Hall bonus once, after native save
            # repair. Prefer the largest owned bag, never refill spent bombs.
            stock_parent, stock_field = STOCK.rsplit('.', 1)
            pouch = add(parent, GameDataFullName=stock_parent)
            pouch['Plugs'] = {}
            bag = pouch['Node Index']
            count = add(current, queries=(bag,), replace=bag, GameDataName=stock_field)['Node Index']
            route = end
            for tier, capacity in TIERS:
                resize = add(write, queries=(group_index,), replace=group_index, GameDataName=field, Value=capacity)
                trim = add(write, queries=(bag,), replace=bag, GameDataName=stock_field, Value=capacity)
                fits = add(less, queries=(count,), replace=count, S32Base=capacity + 1)
                fits['Plugs']['Int'][0]['Node Index'] = count
                limit_stock = branch(fits['Node Index'], end, trim['Node Index'])
                repair = add(node)
                repair['Plugs'] = {'Child': [{'Node Index': i, 'Name': ''} for i in
                                             (resize['Node Index'], limit_stock)]}
                owns = add(boolean, GameDataFullName=bag_flag(tier), IsDirect=False)
                route = branch(owns['Node Index'], repair['Node Index'], route)
            clear = add(after_load['Nodes'][4], GameDataFullName=CLAIMED, Value=False)
            migrate = add(node)
            migrate['Plugs'] = {'Child': [{'Node Index': i, 'Name': ''} for i in (route, clear['Node Index'])]}
            old = add(boolean, GameDataFullName=CLAIMED, IsDirect=False)
            children.append({'Node Index': branch(old['Node Index'], migrate['Node Index'], end), 'Name': ''})
            # Earlier saves recorded the dinner verdict but had no permanent
            # travel unlock. Carry that credit forward before any quest replay.
            import kings_second_helping as kings

            completed = add(boolean, GameDataFullName=kings.DONE, IsDirect=False)['Node Index']
            unlock = add(after_load['Nodes'][4], GameDataFullName=kings.plan.FINISHED_ONCE, Value=True)
            if unlock['Name'] != 'SeqOneShotSetNonStructGameDataBool':
                raise ValueError('Unexpected save migration command')
            node['Plugs']['Child'].append({'Node Index': branch(completed, unlock['Node Index'], end), 'Name': ''})
            # Resolve pre-rename saves before native repair, journal sync and
            # boot-event selection. Preserve the start point and player position.
            import community_hall
            change = read('Sequence/ChangeBancOnEvent.module.ainb')['Nodes']
            select = read('Sequence/OnLoadBancParam.module.ainb')['Nodes'][34]
            if change[8]['Name'] != 'SeqOneShotSetNonStructGameDataString64':
                raise ValueError('Unexpected saved scene setter')
            for field in ('Sequence_CurrentBanc', 'Sequence_ReservedNextBanc'):
                getter = add(change[1], GameDataFullName=field)['Node Index']
                gate = add(select, queries=(getter,), replace=getter)
                gate['Plugs']['String'][0]['Node Index'] = getter
                routes = []
                for old, new in community_hall.scene_migrations().items():
                    setter = add(change[8], GameDataFullName=field, Value=new)
                    routes.append({'Condition': old, 'Node Index': setter['Node Index'], 'Name': ''})
                gate['Plugs']['Child'] = routes + [{'Node Index': end, 'Name': '', 'Is Default': True}]
                node['Plugs']['Child'].insert(0, {'Node Index': gate['Node Index'], 'Name': ''})
            import story_recovery
            story_recovery.install(graph['Nodes'], read, add, branch, boolean, end)
            waypoints.append_save_checks(graph, root, romfs, AREAS)
        binary = AINB.from_dict(dict(graph, Blackboard=graph['Blackboard'] or {'F32': []})).to_binary()
        if AINB.from_binary(binary).to_binary() != binary:
            raise ValueError(f'Could not round-trip {path}')
        yield path, binary


def compile_assets(romfs, destination):
    for path, binary in sequences(romfs):
        (destination / Path(path).name).write_bytes(binary)


def add_sequences(output, resource, raw, romfs, api):
    from carpenter_prototype import reserve

    stock = api.zstool.Byml(raw(flags.PATH)).root['Data']
    fields = {entry['Hash'] & 0xffffffff for entry in stock['Int']}
    for name in (CAPACITY, WALLET, RUPEES_HELD):
        if flags.name_hash(name) not in fields:
            raise ValueError(f'The stock GameData field {name} is missing')
    for path, binary in sequences(romfs):
        output[path] = binary
        reserve(output, resource, raw, path, path)
