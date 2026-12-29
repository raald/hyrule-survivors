"""Remember the chosen outfit across player creation and changes of age."""
import character_talk as talk
import sheik_blade
from sheik_outfit_model import DUEL_NAME as DUEL_MODEL
import sheik_voice
import waystone_travel as travel

ACTIVE = 'Housing_PlayAsSheik'
# Lifetime permission is independent of which body is currently equipped.
COMPANIONS = 'Housing_CompanionsUnlocked'
GORON = 'Housing_SheikGoronTunic'
ZORA = 'Housing_SheikZoraTunic'
SWAPPING = 'Housing_SheikOutfitSwapping'
TRACKING = 'Housing_OutfitTracking'
TRACKING_CHILD = 'Housing_OutfitTrackingChild'
GARDEN_OUTFIT_LOCK = 'LightTemple_FinaleOutfitLock'
HEAD_SELECTION = 'Housing_OutfitHeadSelection'
BOOT_SELECTION = 'Housing_OutfitBootSelection'
TUNIC_SELECTION = 'Housing_OutfitTunicSelection'
EQUIPPED_TUNIC = 'PlayerStatus.EquipArmor'
# Reuse the retired, unsaved menu marker. Map entry clears it even when
# the native loader has already replaced a hidden blade with Link's own.
LINK_GEAR_READY = 'Housing_OutfitReturnedFromGearMenu'
MASK_ACTIVE = 'PlayerStatus.IsActiveHeadArmor'
LENS_ACTIVE = 'PlayerStatus.IsActiveGlassTruth'
TRY_ZELDA = 'MirageSea_TryAdultZelda'  # Keep the old transient registry slot.
PLAY_ZELDA = 'MirageSea_PlayAdultZelda'
DUEL_GEAR_HIDDEN = 'DuelZeldaGearHidden'
# The Market pedestal requests these flows before the close-up animations.
# The first draw has its own request. Do not expose weapons in other scenes.
RETURN_SWORD = 'Market_Adult_Field_AdultToChild'
DRAW_SWORD = ('Market_Child_DoorOfTime_Draw', 'Market_Child_Field_ChildToAdult')
SWORD_EVENTS = (RETURN_SWORD, *DRAW_SWORD, 'Dm_TimeTemple_0030', 'Dm_TimeTemple_0070',
                'Dm_TimeTemple_0075', 'Dm_TimeTemple_0080', 'Dm_TimeTemple_0085')
# The player has six dynamic slots including melee, shield and ranged gear.
# Hide the attachments, never the projectile or the saved inventory.
DUEL_SLOTS = tuple(range(6))
ZELDA_YIELDED_HEAD = 'HousingZeldaYieldedHead'
SAVED_FLAGS = (ACTIVE, GORON, ZORA)
TRANSIENT_FLAGS = (SWAPPING, TRACKING, TRACKING_CHILD, sheik_blade.HIDDEN, LINK_GEAR_READY)
# Keep the first two registry entries in place for existing builds.
TRANSIENT_INTS = (HEAD_SELECTION, BOOT_SELECTION, TUNIC_SELECTION)
SHEIK_MODEL = 'Armor_Adult_SheikOutfit'
ZELDA_MODEL = 'Armor_Child_ZeldaOutfit'
ADULT_HEAD = 'Armor_Adult_Default_Head'
CHILD_HEAD = 'Armor_Child_Default_Head'
CHILD_TORSO = 'Armor_Child_OutfitEmptyTorso'
OUTFITS = {f'Armor_Adult_{tunic}': SHEIK_MODEL + ('' if tunic == 'Normal' else f'_{tunic}')
           for tunic in ('Normal', 'Goron', 'Zora')}
DRESSES = {tunic: outfit.replace(SHEIK_MODEL, DUEL_MODEL) for tunic, outfit in OUTFITS.items()}
SCHEDULER = 'AI/Player.scheduler.root.ainb'
EVENT_ROOT = 'Player.event.root'
TORSO = 1
HEAD = 0
PREVIEW_ACTOR = 'PouchPlayer_Child'
PREVIEW_PACK = f'Pack/Actor/{PREVIEW_ACTOR}.pack.zs'
PREVIEW_STOCK = 'AI/PouchPlayer.root.ainb'
PREVIEW_ROOT = 'HousingChildPouchPlayer.root'
# Only used to clear a lingering inventory preview from the removed trial.
LEGACY_BOOT_BODY = 'Armor_Child_ZeldaOutfit_BootBody'
EQUIP = 'EventTriggerEquipmentUserRequestCreateStaticEquipment'
WAIT = 'EventWaitCreationFinishedEquipment'
CHILD_ARRIVAL = 'Housing_ChildZeldaArrival'
ADULT_ARRIVAL = 'Housing_AdultSheikArrival'
ARRIVALS = (CHILD_ARRIVAL, ADULT_ARRIVAL)
CHILD_SONG_ARRIVAL = 'Housing_ChildLakesideSongArrival'
ADULT_SONG_ARRIVAL = 'Housing_AdultLakesideSongArrival'
SONG_ARRIVALS = (CHILD_SONG_ARRIVAL, ADULT_SONG_ARRIVAL)
OUTFIT_FADE = {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}


def preference(tunic):
    return ((GORON, tunic.endswith('_Goron')), (ZORA, tunic.endswith('_Zora')))


def write_flag(event, name, flag, value, following=None):
    return event.action(name, 'GameDataActor', 'EventTriggerSetGameDataBool',
                        {'GameDataName': flag, 'Index': -1, 'Value': value}, following)


def remember(event, name, tunic, following):
    for flag, value in reversed(preference(tunic)):
        following = write_flag(event, name + flag, flag, value, following)
    return following


def equip(event, name, armor, following):
    return event.action(name, 'Player_Event', EQUIP,
                        {'EquipmentActorName': armor, 'IsActive': True, 'DynamicEquipmentState': 0}, following)


def current_adult_tunic(event, name, actions, *, as_sheik=False):
    # A handoff can run before the equipment observer sees a menu change.
    # Treat the gear slot as authoritative, including its private variants.
    # If the slot is unavailable, fall back to Link's physical armor or
    # Sheik's saved preference (her torso is a replacement model).
    choice = actions['Armor_Adult_Normal']
    for kind, flag in (('Goron', GORON), ('Zora', ZORA)):
        tunic = 'Armor_Adult_' + kind
        cases = {0: actions[tunic], 1: choice}
        if as_sheik:
            choice = event.switch(name + 'Remembered' + kind, 'GameDataActor', 'EventQueryIsGameDataBool',
                                  cases, {'GameDataName': flag, 'Index': -1})
        else:
            choice = event.switch(name + 'Has' + kind, 'Player_Event', 'EventQueryPlayerIsEquipArmor',
                                  cases, {'ArmorSlot': TORSO, 'ArmorName': tunic})
    for tunic, variant in OUTFITS.items():
        for armor in (tunic, variant, DRESSES[tunic]):
            choice = event.switch(name + 'Selected' + armor, 'GameDataActor', 'EventQueryIsGameDataString64',
                                  {0: actions[tunic], 1: choice},
                                  {'GameDataName': EQUIPPED_TUNIC, 'Index': -1, 'Value': armor})
    return choice


def remember_adult_tunic(event, name, following, *, as_sheik=False):
    save = {tunic: remember(event, name + tunic, tunic, following) for tunic in OUTFITS}
    return current_adult_tunic(event, name, save, as_sheik=as_sheik)


def remember_traveler_tunic(event, name, following):
    # The menu selection wins. If it is unavailable a replacement torso
    # needs the saved tunic effect, while Link can read his equipped armor.
    from kings_second_helping import flag

    saved = remember_adult_tunic(event, name + 'Costume', following, as_sheik=True)
    physical = remember_adult_tunic(event, name, following)
    link = flag(event, name + 'WearsDress', PLAY_ZELDA, saved, physical)
    return flag(event, name + 'WearsSheik', ACTIVE, saved, link)


def adult_torso(event, name, armors, following):
    finished = event.action(name + 'WaitForOutfit', 'Player_Event', WAIT, {}, following)
    normal, goron, zora = (equip(event, name + armor, armor, finished) for armor in armors)
    zora_or_normal = event.switch(name + 'WasWearingZora', 'GameDataActor', 'EventQueryIsGameDataBool',
                                  {0: zora, 1: normal}, {'GameDataName': ZORA, 'Index': -1})
    return event.switch(name + 'WasWearingGoron', 'GameDataActor', 'EventQueryIsGameDataBool',
                        {0: goron, 1: zora_or_normal}, {'GameDataName': GORON, 'Index': -1})


def change_under_black(event, name, *, is_child, active, following):
    hold = event.action(name + 'HoldBlack', 'GameSystemActor', 'EventWait',
                        {'Frames': 60, 'IsWaitEnd': True}, following)
    end = write_flag(event, name + 'Finish', SWAPPING, False, hold)
    track = write_flag(event, name + 'TrackNewOutfit', TRACKING, False, end)
    selected = write_flag(event, name + 'SetOutfit', ACTIVE, active, track)
    selected = write_flag(event, name + 'LeaveAdultZelda', PLAY_ZELDA, False, selected)
    if is_child:
        finished = event.action(name + 'WaitForHead', 'Player_Event', WAIT, {}, selected)
        change = equip(event, name + 'WearHead', ZELDA_MODEL if active else CHILD_HEAD, finished)
    else:
        change = adult_torso(event, name, OUTFITS.values() if active else OUTFITS, selected)
        change = remember_traveler_tunic(event, name, change)
    return write_flag(event, name + 'Begin', SWAPPING, True, change)


def change_here(event, name, *, is_child, active, following=None, centre_at_sea=False):
    reveal = event.action(name + 'Reveal', 'UISystemActor', 'EventEventFadeIn', OUTFIT_FADE.copy(), following)
    if centre_at_sea:
        import mirage_swim
        from sea_shelter import centre_player
        from kings_second_helping import flag
        reveal = flag(event, name+'AtSea', mirage_swim.IN_SEA, centre_player(event, name+'OnDeck', reveal), reveal)
    start = change_under_black(event, name, is_child=is_child, active=active, following=reveal)
    blackout = event.action(name + 'Fade', 'UISystemActor', 'EventEventFadeOut', OUTFIT_FADE.copy(), start)
    # Choosing the character already in play preserves its current equipment.
    cases = {int(active): blackout}
    if following is not None:
        cases[int(not active)] = following
    current = event.switch(name + 'NeedsChange', 'GameDataActor', 'EventQueryIsGameDataBool',
                           cases, {'GameDataName': ACTIVE, 'Index': -1})
    if is_child or active:
        return current
    return event.switch(name + 'LeavingZelda', 'GameDataActor', 'EventQueryIsGameDataBool',
                        {0: blackout, 1: current}, {'GameDataName': PLAY_ZELDA, 'Index': -1})


def select_adult_zelda(event, name, following):
    finish = write_flag(event, name + 'TravelAsZelda', PLAY_ZELDA, True, following)
    finish = write_flag(event, name + 'TrackZelda', TRACKING, False, finish)
    return write_flag(event, name + 'LeaveSheik', ACTIVE, False, finish)


def travel_as_zelda(event, *, at_stone=False):
    """Use the adult dress without changing the child Zelda / Sheik toggle."""
    from light_temple import wait

    reveal = event.action('ZeldaReveal', 'UISystemActor', 'EventEventFadeIn', OUTFIT_FADE.copy())
    finish = write_flag(event, 'ZeldaFinish', SWAPPING, False, wait(event, 'ZeldaHoldBlack', 60, reveal))
    wear = adult_torso(event, 'WearZelda', DRESSES.values(), select_adult_zelda(event, '', finish))
    dress = remember_traveler_tunic(event, 'FromTraveler', wear)
    begin = write_flag(event, 'ZeldaBegin', SWAPPING, True, dress)
    if not at_stone:
        begin = event.action('HideStandingZelda', talk.STARTER, 'EventTriggerSetModelAlpha', {'Alpha': 0.}, begin)
    fade = event.action('ZeldaFade', 'UISystemActor', 'EventEventFadeOut', OUTFIT_FADE.copy(), begin)
    if at_stone:
        return event.switch('ZeldaNeedsChange', 'GameDataActor', 'EventQueryIsGameDataBool',
                            {1: fade}, {'GameDataName': PLAY_ZELDA, 'Index': -1})
    return fade


def clear_departing_costume(event, name, *, is_child, following):
    if is_child:
        finished = event.action(name + 'WaitForChildHead', 'Player_Event', WAIT, {}, following)
        clear = equip(event, name + 'RestoreChildHead', CHILD_HEAD, finished)
    else:
        clear = adult_torso(event, name, OUTFITS, following)
        leave = write_flag(event, name + 'LeaveAdultZelda', PLAY_ZELDA, False, clear)
        following = event.switch(name + 'TravelsAsZelda', 'GameDataActor', 'EventQueryIsGameDataBool',
                                 {0: leave, 1: following}, {'GameDataName': PLAY_ZELDA, 'Index': -1})
    return event.switch(name + 'HasTravelCostume', 'GameDataActor', 'EventQueryIsGameDataBool',
                        {0: clear, 1: following}, {'GameDataName': ACTIVE, 'Index': -1})


def dress_child(event, following=None):
    finished = event.action('WaitForChildZeldasOutfit', 'Player_Event', WAIT, {}, following)
    wear = equip(event, 'WearChildZeldasOutfit', ZELDA_MODEL, finished)
    skip = {1: following} if following is not None else {}
    active = event.switch('KeepSheiksOutfitAsAChild', 'GameDataActor', 'EventQueryIsGameDataBool',
                          {0: wear, **skip}, {'GameDataName': ACTIVE, 'Index': -1})
    return event.switch('HasChildPlayerLoaded', 'Player_Event', 'EventQueryPlayerIsChild',
                        {0: active, **skip})


def dress_adult(event, following):
    outfit = adult_torso(event, 'Arrival', OUTFITS.values(), following)
    dress = adult_torso(event, 'ArrivalZelda', DRESSES.values(), following)
    other = event.switch('KeepAdultZeldasDress', 'GameDataActor', 'EventQueryIsGameDataBool',
                         {0: dress, 1: following}, {'GameDataName': PLAY_ZELDA, 'Index': -1})
    active = event.switch('KeepSheiksOutfitAsAnAdult', 'GameDataActor', 'EventQueryIsGameDataBool',
                          {0: outfit, 1: other}, {'GameDataName': ACTIVE, 'Index': -1})
    return event.switch('HasAdultPlayerLoaded', 'Player_Event', 'EventQueryPlayerIsChild',
                        {0: following, 1: active})


def arrival_flow(actor, dress, *, before_reveal=None):
    from evfl import EventFlow
    from evfl.util import make_index
    from light_temple import keep_screen_black, wait_for_loading

    def configure(chart):
        chart.events.clear()
        event = travel.EventGraph(chart)
        reveal = event.action('RevealLakesideArrival', 'UISystemActor', 'EventEventFadeIn',
                              {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1})
        following = before_reveal(event, reveal) if before_reveal is not None else reveal
        arrival = wait_for_loading(event, dress(event, following))
        chart.entry_points[0].main_event = make_index(keep_screen_black(event, arrival))
        del chart.actors[0]

    binary = talk.flowchart(actor, talk.message_file(actor), ('Unused',), configure=configure)
    EventFlow().read(binary)
    return binary


def compile_arrival(destination):
    for actor, dress in zip(ARRIVALS, (dress_child, dress_adult), strict=True):
        (destination / f'{actor}.bfevfl').write_bytes(arrival_flow(actor, dress))


def child_preview(raw, common):
    """Clear a stale Zelda attachment from the inventory's separate child actor."""
    from ainb import AINB
    from light_temple_echo import Graph

    data = AINB.from_binary(raw).as_dict()
    root = data['Nodes'][data['Commands'][0]['Root Node Index']]
    update, = (plug for plug in root['Plugs']['Child'] if plug['Name'] == 'Update')
    parallel = data['Nodes'][update['Node Index']]
    if parallel['Node Type'] != 'Element_Simultaneous':
        raise ValueError(f'Unexpected inventory preview in {PREVIEW_STOCK}')
    data['Filename'] = PREVIEW_ROOT
    graph = Graph(data, common)
    idle = graph.dummy()

    def clear(slot, name, replacement=None):
        equipped = graph.native(EVENT_ROOT, 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=slot)
        stale = graph.native(EVENT_ROOT, 'QueryCheckActorFileName', Actor=equipped, ActorFileName=name)
        if replacement is None:
            fix = graph.add('UserDefined', 'OneShotEquipmentUserRemoveStaticEquipment',
                            inputs={'Int': [talk.input_value('EquipmentSlot', slot)]},
                            props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})
        else:
            fix = graph.native(EVENT_ROOT, 'OneShotEquipmentUserRequestCreateStaticEquipment',
                               IsActive=True, EquipmentSlot=slot, IsSearchEquipmentSlot=(slot == HEAD),
                               EquipmentName=replacement)
        settled = graph.native(EVENT_ROOT, 'ExecuteEquipmentUserWaitCreationFinishedAll')
        return graph.select(stale, graph.sequence(fix, settled), idle, hold=True)

    repair = graph.sequence(clear(HEAD, ZELDA_MODEL, CHILD_HEAD), clear(TORSO, ZELDA_MODEL, CHILD_TORSO),
                            clear(2, LEGACY_BOOT_BODY))
    repair = graph.select(graph.read(travel.ERA), repair, idle, hold=True)
    for flag in (ACTIVE, SWAPPING, 'Sequence_IsLoadingBanc', 'System_IsSaveLoading'):
        repair = graph.select(graph.read(flag), idle, repair, hold=True)
    # The menu can create its mirror equipment after preview AI starts.
    refresh = graph.sequence(repair, graph.wait_frames(6), loop=True)
    parallel['Plugs']['Child'].append({'Name': '', 'Node Index': refresh['Node Index']})
    return graph.binary()


def scheduler(raw, common, temple_cutscenes, player_pack, *, recovery_slots=None, passenger_pack=None):
    from ainb import AINB
    from light_temple_echo import Graph
    from light_temple_finale import FIRST_SEAL_FAILED
    from island_boat import FOOTSTEPS_MUTED, player_footsteps, player_throttle, player_wake

    data = AINB.from_binary(raw).as_dict()
    data['Blackboard'] = data['Blackboard'] or {'F32': []}
    root, = [node for node in data['Nodes'] if 'Is Root Node' in node['Flags']]
    if root['Node Type'] != 'Element_Simultaneous':
        raise ValueError(f'Unexpected player scheduler root in {SCHEDULER}')
    graph = Graph(data, common)
    current = {slot: graph.native(EVENT_ROOT, 'QueryEquipmentUserGetStaticEquipmentGameActorLink', Slot=slot)
               for slot in (TORSO, HEAD)}
    idle = graph.dummy()

    def equipped(outfit, slot=TORSO):
        return graph.native(EVENT_ROOT, 'QueryCheckActorFileName', Actor=current[slot], ActorFileName=outfit)

    def replace(outfit, slot):
        request = graph.native(EVENT_ROOT, 'OneShotEquipmentUserRequestCreateStaticEquipment',
                               IsActive=True, EquipmentSlot=slot, IsSearchEquipmentSlot=(slot == HEAD),
                               EquipmentName=outfit)
        return graph.sequence(request, graph.native(EVENT_ROOT, 'ExecuteEquipmentUserWaitCreationFinishedAll'))

    def when_sheik(on, off):
        for outfit in OUTFITS.values():
            off = graph.select(equipped(outfit), on, off, hold=True)
        return off

    def by_tunic(actions):
        normal, goron, zora = actions
        return graph.select(graph.read(GORON), goron, graph.select(graph.read(ZORA), zora, normal), hold=True)

    restore_tunic = by_tunic(replace(tunic, TORSO) for tunic in OUTFITS)
    zelda_worn = equipped(ZELDA_MODEL, HEAD)
    duel_worn = equipped(DUEL_MODEL)
    for dress in tuple(DRESSES.values())[1:]:
        duel_worn = graph.native('Amos.brain.landbattle.module', 'QueryLogicalDisjunction',
                                 ValueA=duel_worn, ValueB=equipped(dress))
    old_zelda_torso = equipped(ZELDA_MODEL)
    restore_adult = graph.select(old_zelda_torso, restore_tunic, when_sheik(restore_tunic, idle), hold=True)
    restore_adult = graph.select(duel_worn, restore_tunic, restore_adult, hold=True)
    clear_adult_head = graph.select(zelda_worn, replace(ADULT_HEAD, HEAD), idle, hold=True)
    clear_child_head = graph.select(zelda_worn, replace(CHILD_HEAD, HEAD), idle, hold=True)
    empty_torso = replace(CHILD_TORSO, TORSO)
    clear_child_torso = graph.select(old_zelda_torso, empty_torso, when_sheik(empty_torso, idle), hold=True)

    clear_child_torso = graph.select(duel_worn, empty_torso, clear_child_torso, hold=True)

    # Resynchronizing boots/headgear and finishing a save load can recreate
    # the stock torso without any change to the inventory tunic. Look at the
    # save-backed selection before changing the remembered Sheik variant.
    selected = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataString64',
                            GameDataFullName=EQUIPPED_TUNIC)
    previous = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataInt',
                            GameDataFullName=TUNIC_SELECTION)
    tunics = tuple(enumerate(OUTFITS.items(), 1))

    def store(index):
        return graph.native('NpcCommon.event.root', 'OneShotSetNonStructGameDataInt',
                            GameDataFullName=TUNIC_SELECTION, Value=index)

    def same_selection(index):
        return graph.native('AmosMoveToTarget.actionseq.root', 'QueryMathEqualS32',
                            S32=index, S32Base=previous)

    def local(node, key):
        for pins in node['Properties'].values():
            for pin in pins:
                if pin['Name'] in ('BlackboardType', 'BlackboardKey'):
                    pin['Default Value'] = 0 if pin['Name'] == 'BlackboardType' else key
        return node

    # First fit after loading or changing age uses the saved preference.
    # A native resync may recreate the torso before its selection is current.
    # Snapshot that initial selection so it cannot overwrite an older save.
    remembered = {i: store(i) for i, _ in tunics}
    selections = tuple((actor, remembered[i]) for i, (tunic, suit) in tunics
                       for actor in (tunic, suit, DRESSES[tunic]))
    # An empty selection is the native default. Include it in the first
    # snapshot so a stale value on load cannot erase a saved special tunic.
    selections += (('', remembered[1]),)
    marked = graph.write(TRACKING, True)
    def wardrobe(garments):
        # The saved tunic effect is shared, but each character has its own
        # three models. Restoring a torso never writes a head or boot slot.
        first, fits, changes = [], [], []
        for index, (tunic, _) in tunics:
            garment = garments[tunic]
            create = replace(garment, TORSO)
            fit = graph.select(equipped(garment), idle, create, hold=True)
            fits.append(fit)
            snapshot = graph.select_text(selected, selections, remembered[index])
            first.append(graph.sequence(snapshot, fit, graph.write(TRACKING_CHILD, False), marked))
            changes.append(graph.sequence(*(graph.write(flag, value) for flag, value in preference(tunic)),
                                          remembered[index], create if index == 1 else fit))
        refit = by_tunic(fits)
        watch = []
        for (index, (tunic, suit)), change in zip(tunics, changes, strict=True):
            # Special tunics wait for the physical change. The default may
            # reset only the menu selection, without spawning a stock torso.
            confirm = change if index == 1 else graph.select(equipped(tunic), change, refit, hold=True)
            route = graph.select(same_selection(index), refit, confirm, hold=True)
            watch.append((tunic, route))
            direct = graph.select(same_selection(index), refit, change, hold=True)
            watch.extend(((suit, direct), (DRESSES[tunic], direct)))
            if index == 1:
                watch.append(('', route))
        return by_tunic(first), graph.select_text(selected, watch, refit), refit

    dress_adult, watch_adult, _ = wardrobe(OUTFITS)
    dress_zelda, watch_zelda, refit_duel = wardrobe(DRESSES)

    # The child uses the head attachment for the fitted Zelda body. A
    # valid head actor can survive unequip, so only the native active
    # flags should let a mask or the Lens hold the slot indefinitely.
    entries = data['Blackboard'].setdefault('Bool', [])
    entries.append({'Blackboard Index': len(entries), 'Name': ZELDA_YIELDED_HEAD, 'Notes': '',
                    'Inherit Mode': 'DontInherit', 'Default Value': False})
    yielded = local(graph.native('Animal_Cucco.action.Stop.module', 'QueryBlackboardGetBool'), ZELDA_YIELDED_HEAD)

    def remember_yield(value, key=ZELDA_YIELDED_HEAD):
        node = local(graph.native('AISchedule.DoTerrorReaction.module', 'ExecuteBlackboardSetBool', Bool=value),
                     key)
        next(pin for pin in node['Properties']['Bool'] if pin['Name'] == 'ExecuteOnce')['Default Value'] = True
        return node

    reset_yield = remember_yield(False)
    yield_head = graph.select(yielded, idle, remember_yield(True), hold=True)
    wear_zelda = replace(ZELDA_MODEL, HEAD)
    resume = graph.select(yielded, graph.sequence(wear_zelda, reset_yield),
                          graph.select(zelda_worn, idle, wear_zelda, hold=True), hold=True)
    # The stock EventQueryPlayerIsEquipMask takes 0 and 1 as "no mask".
    # Track Lens use separately, since it has an independent active flag.
    selected_head = graph.native(EVENT_ROOT, 'QueryPlayerGetSelectedHeadArmor')
    stock_mask = graph.native('Enemy_Lizalfos_LandBattle.actionseq.root', 'QueryMathLessOrEqualS32',
                              S32=2, S32Base=selected_head)
    mask = graph.select(graph.read(MASK_ACTIVE), graph.select(stock_mask, yield_head, resume, hold=True),
                        resume, hold=True)
    fit_kid = graph.select(graph.read(LENS_ACTIVE), yield_head, mask, hold=True)
    dress_kid = graph.sequence(fit_kid, graph.write(TRACKING_CHILD, True), marked)
    clean_kid = graph.sequence(clear_child_head, graph.select(yielded, reset_yield, idle, hold=True))

    def dress_or_watch(first, monitor, clean, *, is_child):
        branches = (monitor, first) if is_child else (first, monitor)
        described_age = graph.select(graph.read(TRACKING_CHILD), *branches, hold=True)
        equipped_age = graph.select(graph.read(TRACKING), described_age, first, hold=True)
        return graph.select(graph.read(ACTIVE), equipped_age, clean, hold=True)

    settled = graph.native(EVENT_ROOT, 'ExecuteEquipmentUserWaitCreationFinishedAll')
    # Clear only a stale costume, never a real head item.
    regular = dress_or_watch(dress_adult, watch_adult, restore_adult, is_child=False)

    # Keep the temporary battle handoff separate from the saved character.
    import heroes_call
    tracked = graph.select(graph.read(TRACKING_CHILD), dress_zelda, watch_zelda, hold=True)
    zelda = graph.select(graph.read(TRACKING), tracked, dress_zelda, hold=True)
    clear_zelda = graph.write(PLAY_ZELDA, False)
    retire = graph.sequence(clear_zelda, regular)
    zelda = graph.select(graph.read(heroes_call.STRUCK), zelda, retire, hold=True)
    zelda = graph.select(graph.read(ACTIVE), retire, zelda, hold=True)
    adult = graph.sequence(settled, clear_adult_head, graph.select(graph.read(PLAY_ZELDA), zelda, regular, hold=True))
    end_zelda = graph.select(graph.read(PLAY_ZELDA), clear_zelda, idle, hold=True)
    child = graph.sequence(settled, end_zelda, clear_child_torso,
                           dress_or_watch(dress_kid, fit_kid, clean_kid, is_child=True))
    # Travel can write the destination era before the old player is gone.
    # Suspend both costume and weapon changes until the native age agrees.
    player_child = graph.native(EVENT_ROOT, 'QueryIsPlayerChild')
    saved_child = graph.read(travel.ERA)

    def when_loaded(child_action, adult_action):
        return graph.select(saved_child, graph.select(player_child, child_action, idle, hold=True),
                            graph.select(player_child, idle, adult_action, hold=True), hold=True)

    age = when_loaded(child, adult)
    # A save made inside the temple can bypass the garden handoff. Repair
    # only a first-run companion, preserving the age used by each puzzle.
    import light_temple as temple
    release = graph.sequence(graph.write(ACTIVE, False), clear_zelda,
                             graph.write(TRACKING, False), graph.write(TRACKING_CHILD, False), age)
    first_visit = temple.spell.in_temple(graph, release, age, areas=(*temple.AREAS, temple.realm.AREA))
    for flag in reversed(temple.completion_flags()):
        first_visit = graph.select(graph.read(flag), age, first_visit, hold=True)
    companion = graph.native('Amos.brain.landbattle.module', 'QueryLogicalDisjunction',
                             ValueA=graph.read(ACTIVE), ValueB=graph.read(PLAY_ZELDA))
    age = graph.select(companion, first_visit, age, hold=True)
    event = graph.native('Area.root', 'QueryIsPlayingMainEvent')
    # Native sword events can remove head armor without changing the saved
    # outfit, and the player can change age without going through a mod warp.
    # Refit after the event even when its equipment changes happen at the same age.
    reset = graph.write(TRACKING, False)
    temple_events = dict.fromkeys((*temple_cutscenes, *SWORD_EVENTS), reset)
    # Adult Zelda is a separate choice. Young Zelda and Sheik already
    # share ACTIVE. Transfer the choice before the child clears PLAY_ZELDA,
    # even if the native event has already stripped the dress.
    inherit = graph.sequence(graph.write(ACTIVE, True), clear_zelda, reset)
    returning = graph.select(graph.read(PLAY_ZELDA), inherit, reset, hold=True)
    for name in (RETURN_SWORD, 'Dm_TimeTemple_0070', 'Dm_TimeTemple_0085'):
        temple_events[name] = returning
    in_event = graph.select_text(event, temple_events.items(), idle, output=0)
    stable = graph.select(event, in_event, age, hold=True)
    # A gear-menu resync can replace the temporary torso mid-round.
    # The handoff itself is directed by the event, never by the save flag.
    duel = graph.select(graph.read(FIRST_SEAL_FAILED), refit_duel, idle, hold=True)
    locked = graph.sequence(end_zelda, graph.select(event, idle, when_loaded(idle, duel), hold=True))
    available = graph.select(graph.read(GARDEN_OUTFIT_LOCK), locked, stable, hold=True)

    def slots(visible):
        requests = [graph.native(sheik_blade.VISIBILITY_DONOR, 'OneShotEquipmentUserRequestSetVisible',
                                 DynamicEquipmentSlot=slot, IsVisible=visible) for slot in DUEL_SLOTS]
        if not visible:
            # A menu change may replace the actor before the next outfit tick.
            melee = sheik_blade.SWORD_SLOT
            requests[melee] = sheik_blade.biggoron_visible(
                graph, sheik_blade.current_sword(graph), sheik_blade.sword_visible(graph, True), requests[melee])
        return requests

    # Only ordinary switches may fit the new sword during an event.
    # Story events (especially the reunion) retain control of the slots.
    import fairy_waystone
    import kakariko_zelda
    fit, remove = sheik_blade.refresh(graph, OUTFITS.values(), zelda_worn, duel_worn, player_pack)
    stone = graph.select_text(event, [(talk.event_name(name), fit)
                                      for name in (fairy_waystone.STONE, ADULT_ARRIVAL)], idle)
    equipment = graph.select(event, stone, fit, hold=True)
    equipment = when_loaded(equipment, equipment)

    # Release the slots once, after creation, even if a map load discarded
    # both the old actor and its local visibility marker. Never force them
    # visible on subsequent frames belonging to stock Link actions.
    ready = graph.read(LINK_GEAR_READY)
    arm = graph.select(ready, graph.write(LINK_GEAR_READY, False), idle, hold=True)
    release = graph.sequence(settled, *slots(True), graph.write(sheik_blade.HIDDEN, False),
                             graph.write(LINK_GEAR_READY, True))
    restore_gear = graph.sequence(remove, release)
    handoff = graph.select_text(event, [(talk.event_name(speaker), restore_gear)
                                        for speaker in (kakariko_zelda.LINK, heroes_call.GARDEN_LINK)], idle, output=0)
    repair = graph.select(ready, idle, graph.select(event, handoff, release, hold=True), hold=True)
    repair = graph.select(companion, idle, repair, hold=True)
    sheath_flag = graph.read(sheik_blade.HIDE_MASTER_SHEATH)
    hide_sheath = graph.select(sheath_flag, idle, graph.write(sheik_blade.HIDE_MASTER_SHEATH, True), hold=True)
    show_sheath = graph.select(sheath_flag, graph.write(sheik_blade.HIDE_MASTER_SHEATH, False), idle, hold=True)
    alternate = graph.sequence(arm, hide_sheath)
    link = graph.sequence(show_sheath, repair)
    sheath = when_loaded(graph.select(zelda_worn, alternate, link, hold=True),
                         graph.select(duel_worn, alternate, when_sheik(alternate, link), hold=True))
    load_flags = ('Sequence_IsLoadingBanc', 'System_IsSaveLoading', SWAPPING)
    for flag in load_flags:
        loaded = graph.read(flag)
        available = graph.select(loaded, idle, available, hold=True)
        equipment = graph.select(loaded, idle, equipment, hold=True)
        sheath = graph.select(loaded, idle, sheath, hold=True)
    refresh = graph.sequence(available, equipment, sheath, graph.wait_frames(6), loop=True)
    import mountain_roll
    fall = mountain_roll.track_fall_distance(graph)
    root['Plugs']['Child'].append({'Name': '', 'Node Index': fall['Node Index']})
    throttle = player_throttle(graph, player_pack)
    root['Plugs']['Child'].append({'Name': '', 'Node Index': throttle['Node Index']})
    entries.append({'Blackboard Index': len(entries), 'Name': FOOTSTEPS_MUTED, 'Notes': '',
                    'Inherit Mode': 'DontInherit', 'Default Value': False})
    muted = local(graph.native('Animal_Cucco.action.Stop.module', 'QueryBlackboardGetBool'), FOOTSTEPS_MUTED)
    footsteps = player_footsteps(graph, muted, remember_yield)
    root['Plugs']['Child'].append({'Name': '', 'Node Index': footsteps['Node Index']})
    root['Plugs']['Child'].append({'Name': '', 'Node Index': player_wake(graph)['Node Index']})
    if passenger_pack is not None:
        from cucco_flight import riding_passenger

        passenger = riding_passenger(graph, passenger_pack)
        root['Plugs']['Child'].append({'Name': '', 'Node Index': passenger['Node Index']})
    # Re-apply visibility every update, including during the handoff and
    # while drawing the bow. Release once on changing back, even on retry.
    entries.append({'Blackboard Index': len(entries), 'Name': DUEL_GEAR_HIDDEN, 'Notes': '',
                    'Inherit Mode': 'DontInherit', 'Default Value': False})
    hidden = local(graph.native('Animal_Cucco.action.Stop.module', 'QueryBlackboardGetBool'), DUEL_GEAR_HIDDEN)

    def gear(visible):
        mark = remember_yield(not visible, DUEL_GEAR_HIDDEN)
        return graph.sequence(*slots(visible), mark)

    restore = graph.select(hidden, gear(True), idle)
    # A menu or outfit change can replace the melee slot between polls.
    # Release the dress's other slots once, then apply the new outfit's
    # melee rule on this same frame, including when the knife is stowed.
    young, sheik = sheik_blade.outfit_visibility(graph, when_sheik, zelda_worn, player_pack)
    visibility = when_loaded(graph.sequence(restore, young),
                             graph.select(duel_worn, gear(False), graph.sequence(restore, sheik)))
    # Respond on the event's first frame, independent of the six-frame
    # outfit poll. The stone owns the child's blade until the native draw.
    # Release the live proxy without ever changing the saved selection.
    ceremony = sheik_blade.pedestal(graph, remove)
    at_stone = graph.select(companion, ceremony, visibility)
    sword_scene = graph.select_text(event, dict.fromkeys(SWORD_EVENTS, at_stone).items(), visibility)
    visibility = graph.select(event, sword_scene, visibility)
    for flag in load_flags:
        visibility = graph.select(graph.read(flag), idle, visibility)
    root['Plugs']['Child'].append({'Name': '', 'Node Index': visibility['Node Index']})
    voice = sheik_voice.observer(graph, OUTFITS.values(), ZELDA_MODEL, duel_worn, load_flags)
    root['Plugs']['Child'].append({'Name': '', 'Node Index': voice['Node Index']})
    if recovery_slots is not None:
        import sheik_dagger_recovery

        observer = sheik_dagger_recovery.observer(graph, OUTFITS.values(), recovery_slots, load_flags, player_pack)
        root['Plugs']['Child'].append({'Name': '', 'Node Index': observer['Node Index']})
    root['Plugs']['Child'].append({'Name': '', 'Node Index': refresh['Node Index']})
    return graph.binary()
