"""Place the adult carpenter camps and their saved blueprint chests."""
import math
from pathlib import Path
from functools import partial
import uuid
import zlib

import carpenter_construction as construction
import carpenter_flags as flags
import carpenter_mission as mission
import character_talk as talk

ACTOR = talk.PREFIX + 'PrototypeCarpenter'
LAKE_ACTOR = 'LakeHyliaHousing_Carpenter'
CAMP_ACTORS = {'kakariko': ACTOR, 'lake': LAKE_ACTOR}
SOURCE = 'Npc_Hylia_015_Adult'
POSE = 'Act_Rest_B'
SHAPE = 'Npc_Hylia_MF_cct_Sitting'
BONFIRE = 'Land_GerudoValley_Tent_Interior_A_30'
BONFIRE_POT = 'LakeHyliaHousing_LabKokiriPot'
BONFIRE_POT_PACK = f'Pack/Actor/{BONFIRE_POT}.pack.zs'
CHEST = 'Obj_TBox_A_01'
TILE_HEIGHT = .20
TILE_BURIAL = .10
TILE_EXTRA_WIDTH = .25  # 12.5 cm beyond each end of the chest's width.
CHESTS = {
    'A': (talk.PREFIX + 'BlueprintChest', talk.PREFIX + 'BlueprintReward', flags.BLUEPRINT),
    'B': (talk.PREFIX + 'BlueprintChestB', talk.PREFIX + 'BlueprintRewardB', flags.BLUEPRINT_B),
    'C': ('LakeHyliaHousing_BlueprintChestC', 'LakeHyliaHousing_BlueprintRewardC', flags.FOUND['C']),
    'D': ('LakeHyliaHousing_BlueprintChestD', 'LakeHyliaHousing_BlueprintRewardD', flags.FOUND['D']),
}
REWARD_MODEL = 'Item_Prescription'
REWARD_PRESENTATION = 'Item_Dungeon_BossKey'
POUCH_ACTOR_INFO = 'RSDB/PouchActorInfo.Product.111.rstbl.byml.zs'
REWARD_ICONS = ('UI/Tex/Icon/{}.bntx.zs', 'UI/Tex/IconSh/{}_Sh.bntx.zs')
REWARD_CAPTIONS = {'A': 'Blueprint A shows plans for the Kakariko lift and walkways.',
                   'B': 'Blueprint B shows plans for the Kakariko houses.',
                   'C': 'Blueprint C shows plans for\nMorning Light Housing.',
                   'D': 'Blueprint D shows plans for\nEvening Light Housing.'}
REWARD_MESSAGES = {f'{reward}_{key}': value for letter, (_, reward, _) in CHESTS.items()
                   for key, value in {'Name': f'Blueprint {letter}', 'Caption': REWARD_CAPTIONS[letter],
                                      'GetMessage': 'You found a blueprint!' if letter == 'A' else f'You found blueprint {letter}!',
                                      'GetCaption': REWARD_CAPTIONS[letter]}.items()}
CHEST_LOGIC_DONOR = 'Logic/FireTemple_Level_Room_16_Prefab_c89f.logic.module.ainb'
GAME_DATA = flags.PATH
PACK = f'Pack/Actor/{ACTOR}.pack.zs'
FLOW = talk.flow_path(ACTOR)
PAGES = {
    'NeedPlan': 'Bring me a blueprint and I can get to work.',
    'ChoosePlan': 'Wanna have a look at blueprint A or B?',
    'OfferA': 'Want me to build an easy way to reach\nthe upper level?',
    'OfferB': 'Want me to build proper houses\nfor people to live in?',
    'Decline': "All right. I'll be here.",
    'AwaitReturn': "I'm on it, come back later.\nReally! Leave, and come back.",
    'NeedRemainingPlan': "There's one more blueprint out there.\nI'd like to get my hands on it.",
    'Proud': "I'm pretty proud of myself.",
    'ShootingGallery': 'It took 6 years to finish the shooting gallery.',
    'Blink': 'And now I did this in a blink of an eye.',
}
BUILD_CHOICES = (9998, 9999)
PLAN_CHOICES = (9995, 9996, 9997)
CHOICES = {'9998': 'Yes', '9999': 'No', '9995': 'Blueprint A', '9996': 'Blueprint B', '9997': 'Cancel'}
LAKE_PAGES = {('OfferC' if label == 'OfferA' else 'OfferD' if label == 'OfferB' else label): text
              for label, text in PAGES.items()}
LAKE_PAGES.update(ChoosePlan='Wanna have a look at blueprint C or D?',
                  OfferC='Want me to build Morning Light Housing?',
                  OfferD='Want me to build Evening Light Housing?')
CAMP_PAGES = {'kakariko': PAGES, 'lake': LAKE_PAGES}
ADULT_CAMP_PAGES = {
    'kakariko': {k: v for k, v in PAGES.items() if k != 'AwaitReturn'},
    'lake': {
        'NeedPlan': "Find me a set of plans and I'll get\nthese lakeside houses started.",
        'ChoosePlan': 'Which set of plans should we look at?\nC or D?',
        'OfferC': 'Shall I put up Morning Light Housing\nby the lab?',
        'OfferD': 'Ready for Evening Light Housing\nby the fishing pond?',
        'Decline': "Whenever you're ready.\nYou know where to find me.",
        'NeedRemainingPlan': "We've still got one more job to do.\nKeep an eye out for those plans.",
        'Proud': "People are coming back to Hyrule\nalready! Thanks to us.\nWe should be proud.",
        'RooftopTerrace': 'Now where can I build myself\na rooftop terrace here?',
    },
}
CAMP_CHOICES = {'kakariko': CHOICES, 'lake': {**CHOICES, '9995': 'Blueprint C', '9996': 'Blueprint D'}}
# Each boot event is reserved only by the corresponding accepted offer.
# World-space camera eye, focus and vertical FOV at the two ends of the pan.
REVEALS = {letter: f'Housing_Build{letter}' for letter in 'ABCDEF'}
SHOTS = {
    # Follow the lift from its lower stop up to the landing.
    'A': (([-12., 109., 64.], [-9.5, 105., 76.], 52.), ([-18., 126., 84.], [-4., 114., 73.], 54.)),
    # Track the west-facing row from the gate, staying clear of the windmill.
    'B': (([0., 132., 73.], [18., 121., 66.], 53.), ([8., 127., 66.], [18., 121., 54.], 55.)),
    # Look back from the lake across the lab and fishing pond terraces.
    'C': (([-157., 152., 433.], [-143., 138., 406.], 49.), ([-98., 150., 426.], [-119., 137., 399.], 50.)),
    'D': (([-120., 151., 442.], [-93., 135., 453.], 46.), ([-100., 149., 424.], [-80., 134., 447.], 48.)),
    # Trace the water from the well to the two cascades.
    'E': (([-16., 112., 55.], [-25., 100., 44.], 46.), ([-51., 109., 53.], [-40., 98., 44.], 49.)),
    # Pull back over the water to reveal the turn and the climb to the cliff.
    'F': (([-206., 161., 490.], [-227., 141., 466.], 54.),
          ([-208., 182., 420.], [-247., 147., 458.], 59.)),
}


def configure_reveal(chart, *, letter):
    import light_temple as temple
    import light_temple_realm_story as story
    import waystone_travel as travel

    chart.events.clear()
    event = travel.EventGraph(chart)
    (eye, focus, fov), (end, target, wide) = SHOTS[letter]
    resume = story.return_to_player(event, temple.wait(event, 'SettleCamera', 5,
                                    story.fade(event, 'BackAtCamp', 'In')))
    hold = temple.wait(event, 'HoldView', 24, story.fade(event, 'LeaveView', 'Out', resume))
    pan = story.shot(event, 'SurveyBuild', end, target, 152 if letter == 'F' else 114, wide, hold)
    show = story.fade(event, 'ShowBuild', 'In', temple.wait(event, 'Establish', 12, pan))
    view = story.shot(event, 'FrameBuild', eye, focus, 0, fov, show)
    load = event.action('LoadWorksite', 'GameSystemActor', 'EventTraverseAroundAndWaitCreateActor',
                        {'IsFastLoad': True, 'IsWaitEnd': True}, temple.wait(event, 'SettleBuild', 12, view))
    story.finish(chart, temple.keep_screen_black(event, temple.wait_for_loading(event, load)))


def configure_flow(chart, letters, *, secret_site=None, fire_trial=False):
    from evfl.actor import Actor
    from evfl.common import ActorIdentifier, StringHolder
    from evfl.container import Container
    from evfl.event import ActionEvent, Event, SwitchEvent
    from evfl.util import make_index, make_rindex

    def system_actor(name, queries, actions=()):
        actor = Actor()
        actor.identifier = ActorIdentifier(name)
        actor.concurrent_clips = 1
        actor.queries = [StringHolder(query) for query in queries]
        actor.actions = [StringHolder(action) for action in actions]
        actor.params = Container()
        actor.params.data = dict(chart.actors[0].params.data)
        del actor.params.data['ExceptionalBindType']
        chart.actors.append(actor)
        return actor

    def switch(name, actor, query, cases, params=None):
        event = Event()
        event.name = name
        event.data = SwitchEvent()
        event.data.actor = make_rindex(actor)
        event.data.actor_query = make_rindex(actor.queries[query])
        event.data.cases = {case: make_rindex(next_event) for case, next_event in cases.items()}
        if params is not None:
            event.data.params = Container()
            event.data.params.data = params
        chart.events.append(event)
        return event

    cards = {card.name: card for card in chart.events}
    for card in cards.values():
        card.data.nxt = make_index(None)
    closing = ('Proud', 'RooftopTerrace') if 'RooftopTerrace' in cards else ('Proud', 'ShootingGallery', 'Blink')
    for before, after in zip(closing, closing[1:]):
        cards[before].data.nxt = make_index(cards[after])
    game_queries = ('EventQueryIsGameDataBool',)
    if secret_site:
        game_queries += ('EventQueryIsGameDataEnum',)
    game_data = system_actor('GameDataActor', game_queries, ('EventTriggerSetGameDataBool',))
    reserve_action = ('EventReserveBancChange',) if secret_site else ()
    system = system_actor('GameSystemActor', ('EventQueryTalkChoice2', 'EventQueryTalkChoice3'), reserve_action)

    def check(name, flag, yes, no):
        return switch(name, game_data, 0, {0: yes, 1: no}, {'GameDataName': flag, 'Index': -1})

    def menu(card, labels, cases):
        # The stock choice defaults map the cancel button to the last slot.
        card.data.params.data['ChoiceNumber'] = len(labels)
        for i, label in enumerate(labels, 1):
            card.data.params.data[f'ChoiceLabel{i}'] = label
        card.data.nxt = make_index(switch(card.name + 'Answer', system, len(labels) - 2, cases))

    def action(name, actor, values, after=None):
        event = Event()
        event.name = name
        event.data = ActionEvent()
        event.data.actor = make_rindex(actor)
        event.data.actor_action = make_rindex(actor.actions[0])
        event.data.params = Container()
        event.data.params.data = values
        event.data.nxt = make_index(after)
        chart.events.append(event)
        return event

    def set_flag(name, flag, after=None):
        return action(name, game_data, {'GameDataName': flag, 'Index': -1, 'Value': True}, after)

    reveal = {}
    if secret_site:
        import pedestal_quest as quest

        ui = system_actor('UISystemActor', (), ('EventEventFadeOut',))

        def reload(letter, name, bank, start):
            return action(name + letter, system, {
                'IsWaitEnd': True, 'NextPosition': [0., 0., 0.], 'NextStartRot': [0., 0., 0.],
                'NextBanc': bank, 'NextStartPos': start, 'BootEventName': talk.event_name(REVEALS[letter]),
                'FadePattern': 1, 'IsStartOnEvent': False, 'EventStarterName': '', 'IsItemWarp': False,
            })

        for letter in (*letters, 'E' if fire_trial else 'F'):
            if secret_site == 'kakariko':
                _, normal, burned = quest.RETURN_SITES['Kakariko']
                target = check('BuildInBurnedVillage' + letter, quest.KAKARIKO_ALTERNATIVE,
                               reload(letter, 'ReloadBurnedVillage', burned, quest.TEST_START),
                               reload(letter, 'ReloadVillage', normal, quest.TEST_START))
            else:
                target = reload(letter, 'ReloadLakeCamp', mission.LAKE_BANC, mission.LAKE_START)
            reveal[letter] = action('FadeForConstruction' + letter, ui, {
                'Color': 0, 'Length': 1, 'IsNoPlayAnime': False, 'IsWaitEnd': True}, target)
    else:
        # The standalone placement prototype has no adult reload events.
        reveal = dict.fromkeys(letters, cards['AwaitReturn'])

    offers = {}
    for letter in letters:
        accept = set_flag('Commission' + letter, flags.AWAIT_RELOAD[letter], reveal[letter])
        offer = cards['Offer' + letter]
        menu(offer, BUILD_CHOICES, {0: accept, 1: cards['Decline']})
        offers[letter] = offer

    first, second = letters
    a, b = offers[first], offers[second]
    picker = cards['ChoosePlan']
    # The third result has no continuation, so Cancel simply closes the conversation.
    menu(picker, PLAN_CHOICES, {0: a, 1: b})
    missing, remaining = cards['NeedPlan'], cards['NeedRemainingPlan']
    found_a, found_b = (flags.FOUND[letter] for letter in letters)
    a_available = check('BothPlansAvailable', found_b, picker, a)
    a_missing = check('OnlyPlanBAvailable', found_b, b, missing)
    unbuilt = check(f'AnyPlan{first}Found', found_a, a_available, a_missing)
    proud = cards['Proud']
    complete = proud
    if fire_trial:
        import fire_blueprint as fire
        import pedestal_quest as quest

        key = cards['FireChestKey']
        cards['Blink'].data.nxt = make_index(key)
        key.data.nxt = make_index(set_flag('ReceiveFireChestKey', flags.FIRE_CHEST_KEY))
        commission = set_flag('CommissionDrain', flags.DRAIN_PENDING, reveal['E'])
        menu(cards['OfferDrain'], BUILD_CHOICES, {0: commission, 1: cards['DrainDeclined']})
        for before, after in zip(fire.RESTORED_CARDS, fire.RESTORED_CARDS[1:]):
            cards[before].data.nxt = make_index(cards[after])
        travel = check('FireWaypointKnown', quest.FIRE_FLAG,
                       cards['FireTempleReminder'], cards['FireChestReminder'])
        offer = check('HaveBlueprintE', flags.BLUEPRINT_E, cards['OfferDrain'], travel)
        pending = check('DrainAwaitingReturn', flags.DRAIN_PENDING, reveal['E'], offer)
        repaired = check('DrainIsFlowing', flags.DRAIN_FLOWING, cards['DrainRestored'], pending)
        complete = check('HaveFireChestKey', flags.FIRE_CHEST_KEY, repaired, proud)
    a_built = check('BothProjectsLoaded', flags.LOADED[second], complete,
                    check(f'RemainingPlan{second}', found_b, b, remaining))
    a_unbuilt = check(f'OnlyProject{second}Loaded', flags.LOADED[second],
                      check(f'RemainingPlan{first}', found_a, a, remaining), unbuilt)
    finished = check(f'Project{first}Loaded', flags.LOADED[first], a_built, a_unbuilt)
    pending_b = check(f'AwaitingProject{second}', flags.AWAIT_RELOAD[second], reveal[second], finished)
    start = check(f'AwaitingProject{first}', flags.AWAIT_RELOAD[first], reveal[first], pending_b)
    if secret_site is not None:
        import pedestal_quest as quest

        secret = quest.SECRETS[secret_site]
        journal = mission.MISSIONS[secret_site]
        challenge = system_actor('ChallengeSystemActor', (), ('EventTriggerProgressChallengeStep',))

        def start_journal(name, after=None):
            begin = action(name, challenge, mission.progress_params(journal, mission.START), after)

            def at_step(suffix, step, otherwise):
                cases = {0: begin}
                if otherwise is not None:
                    cases[1] = otherwise
                return switch(name + suffix, game_data, 1, cases,
                              {'GameDataName': journal.step_flag, 'Index': -1, 'Value': step})

            ready = at_step('Ready', mission.READY, after)
            return at_step('Unstarted', mission.NOT_STARTED, ready)

        # If plans are already in the pouch, offer the job on this visit.
        plans = check('BroughtFirstPlan', found_a, start, check('BroughtOtherPlan', found_b, start, cards['NeedPlan']))
        remember = set_flag('RememberPedestalSecret', secret, start_journal('StartJournalAfterClue', plans))
        clues = [cards[label] for label in quest.CLUES[secret_site]]
        for card, following in zip(clues, [*clues[1:], remember], strict=True):
            card.data.nxt = make_index(following)
        teach = check('AlreadyKnowsPedestalSecret', secret, start_journal('StartJournalIfMissing', start), clues[0])
        start = check('HasFaroresWind', quest.FARORE, teach, start)
    if fire_trial:
        give_key = check('FirstTalkAfterBothProjects', flags.FIRE_CHEST_KEY, start, proud)
        both = check('KakarikoHousesReadyForKey', flags.LOADED[second], give_key, start)
        start = check('KakarikoAccessReadyForKey', flags.LOADED[first], both, start)
    if secret_site == 'lake':
        import bridge_blueprint as bridges

        build = set_flag('CommissionBridges', bridges.BUILT, reveal['F'])
        menu(cards['OfferBridges'], BUILD_CHOICES, {0: build, 1: start})
        offer = check('AlreadyBuiltBridges', bridges.BUILT, start, cards['OfferBridges'])
        start = check('HaveBlueprintF', bridges.PLAN, offer, start)
    chart.entry_points[0].main_event = make_index(start)


def chest_graph(source, instance, flag, *, unlock=None):
    """Reuse Fire Temple's native OpenState-to-saved-flag logic."""
    import ainb

    graph = ainb.AINB.from_binary(source).as_dict()
    chest, write, *conditions = graph['Nodes']
    if (chest['Name'], write['Name']) != ('ActorLogicTreasureBox', 'TriggerGameDataSetBoolTrue'):
        raise ValueError('Unexpected chest flag template')
    module = instance + '.logic.module'
    graph.update(Filename=module, Blackboard={'F32': []})
    graph['Blackboard ID'] = zlib.crc32(module.encode())
    chest['Properties']['String'][0]['Default Value'] = instance
    write['Parameters']['Inputs']['String'][0]['Default Value'] = flag
    if unlock is not None:
        read, = conditions
        binding, = [value for value in chest['Parameters']['Inputs']['Bool'] if value['Name'] == 'Unlock']
        if read['Name'] != 'HoldGameDataGetBoolSimple' or binding['Node Index'] != read['Node Index']:
            raise ValueError('Unexpected stock lock binding')
        read['Parameters']['Inputs']['String'][0]['Default Value'] = unlock
    for node in graph['Nodes']:
        node['GUID'] = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{module}/{node["Name"]}'))
    return graph


def add_chest_rewards(tables, resource, raw, api, *, reward_models=None, pouch_registry=None):
    byml = api.byml
    presentation = api.zstool.Sarc(raw(f'Pack/Actor/{REWARD_PRESENTATION}.pack.zs'))
    pouch = 'Component/PouchContentParam/{}.game__component__PouchContentParam.bgyml'
    pouch_param = byml.loads(presentation.read(pouch.format(REWARD_PRESENTATION)))
    pouch_param['IsNotOpenStockNumDisplay'] = True
    discard_prefixes = ('Component/CaptureParam/', 'GameParameter/', 'Component/PouchContentParam/')
    original_pouch_table = raw(POUCH_ACTOR_INFO) if pouch_registry is None else pouch_registry
    pouch_rows = byml.loads(original_pouch_table)
    row = next(row for row in pouch_rows if row['__RowId'] == REWARD_PRESENTATION)
    if reward_models is None:
        reward_models = {letter: (reward, REWARD_MODEL) for letter, (_, reward, _) in CHESTS.items()}
    rewards = {}
    for key, (reward, model) in reward_models.items():
        output = rewards[key] = {}
        model_pack = raw(f'Pack/Actor/{model}.pack.zs')
        source = api.zstool.Sarc(model_pack)
        template_path = api.paths(model)['actor']
        actor = byml.loads(source.read(template_path))
        components = actor['Components']
        # Keep the model and animation. The Boss Key's display-only pouch
        # behavior keeps the donor item's inventory and ability state separate.
        components['ActorNameRef'] = components['ActorNameRef'].replace(model, reward)
        components['PouchContentRef'] = '?' + pouch.format(reward)
        del components['CaptureRef']
        components.pop('GameParameterTableRef', None)  # Small keys have no parameter table.
        actor_path = api.paths(reward)['actor']
        files = {path: source.read(path) for path in source.names()
                 if path != template_path and not path.startswith(discard_prefixes)}
        files[actor_path] = byml.dumps(actor)
        files[pouch.format(reward)] = byml.dumps(pouch_param)
        for path in (actor_path, pouch.format(reward)):
            resource.need(path, len(files[path]) + 8192)

        for path in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO):
            donor = next(row for row in tables[path] if row['__RowId'] == model)
            entry = dict(donor, __RowId=reward)
            if path == api.fmt.ACTORINFO:
                entry['ActorName'] = reward
            tables[path].append(entry)
        pouch_rows.append(dict(row, __RowId=reward, IsNotOpenStockNumDisplay=True))
        path = f'Pack/Actor/{reward}.pack.zs'
        output[path] = api.zsmod.sarc_pack(files, like=model_pack)
        resource.need(path, len(output[path]) + 65536)
        for icon in REWARD_ICONS:
            path, donor = icon.format(reward), icon.format(model)
            output[path] = raw(donor)
            reserve(output, resource, raw, path, donor)

    pouch_rows.sort(key=lambda row: row['__RowId'])
    registry = byml.dumps(pouch_rows)
    resource.need(POUCH_ACTOR_INFO, max(resource.get(POUCH_ACTOR_INFO) - len(original_pouch_table), 65536)
                  + len(registry))
    return rewards, registry


def place_chest(instance, reward, transform, scene, model, presence, used, srts, api):
    from lake_details import place

    x, y, z, yaw = transform
    rotation, scale = [0., math.radians(yaw), 0.], [1., 1., 1.]
    pos = api.static_props.fit(model, [x, z], y, rotation, scale, api)
    chest = place(scene, CHEST, instance, pos, rotation, scale, used, srts, api)
    actor = scene['Actors'][-1]
    actor['Dynamic'] = {'Drop__DropActor': reward}
    actor['Presence'] = presence
    module = instance + '.logic.module'
    group = {
        'Hash': api.windmill_elevator.fresh_id(f'{instance}/logic', used),
        'Logic': f'Logic/Module/{instance}/{module}.ain',
        'References': [{'Id': instance, 'Path': instance, 'Reference': actor['Hash']}],
    }
    return actor, group, dict(chest, actor=CHEST, reward=reward, logic=f'Logic/{module}.ainb',
                              group_hash=int(group['Hash']))


def add_chest_tile(scene, actor, report, models, used, srts, api):
    """Seat a quest chest on the ballroom's gold face at its final location."""
    import castle_corridors as corridors
    from lake_details import place

    # Measure width before yaw, but center on the rotated model. The chest's
    # pivot is a little behind its center, including on the diagonal dais.
    model = models[CHEST]
    side = (model['ModelAabbMax']['X'] - model['ModelAabbMin']['X']) * actor['Scale'][0] + TILE_EXTRA_WIDTH
    box = api.market_groups.bounds(model, actor['Rotate'], actor['Scale'], actor['Translate'], api)
    center = [(box['min'][i] + box['max'][i]) / 2 for i in (0, 2)]
    bottom = box['min'][1] - TILE_BURIAL
    # The castle registers the visual-only tile later in the combined build.
    tile = models[corridors.GANON_FLOOR[0]]
    rotation = [math.pi, actor['Rotate'][1], 0.]
    scale = [span / (tile['ModelAabbMax'][axis] - tile['ModelAabbMin'][axis])
             for axis, span in zip('XYZ', (side, TILE_HEIGHT, side), strict=True)]
    position = api.static_props.fit(tile, center, bottom, rotation, scale, api)
    label = f'QuestChest/{actor["Hash"]}/Tile'
    marker = place(scene, corridors.BALLROOM_TILE, label, position, rotation, scale, used, srts, api)
    placed = scene['Actors'][-1]
    if 'Presence' in actor:
        placed['Presence'] = actor['Presence']
    if 'DefaultDungeonRoomIndex' in actor['Dynamic']:
        placed['Dynamic'] = {'DefaultDungeonRoomIndex': actor['Dynamic']['DefaultDungeonRoomIndex']}

    x, y, z = actor['Translate']
    actor['Translate'] = [x, y + TILE_HEIGHT - TILE_BURIAL, z]
    report.update(position=actor['Translate'], tile=dict(marker, actor=corridors.BALLROOM_TILE,
                                                        side_m=side, bottom_y=bottom, top_y=bottom + TILE_HEIGHT))
    return placed


def prepare(site, config, scenes, tables, resource, raw, api, used, srts):
    import lake_details
    import lake_talk

    carpenter = CAMP_ACTORS[site]
    native = config.get('source_actor', SOURCE)
    if 'source_scene' in config:
        stock = api.byml.loads(raw(config['source_scene']))['Actors']
        donor, = [a for a in stock if a['Hash'] == config['source_hash']]
        if donor['Gyaml'].removesuffix('_Escaped') != native:
            raise ValueError(f'Unexpected carpenter donor for {site}')
    model_info = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    files = {p: (talk.ASSETS / Path(p).name).read_bytes()
             for p in (talk.flow_path(carpenter), f'AI/{carpenter}.root.ainb')}
    output = lake_talk.make_speaker(carpenter, native, SHAPE, POSE, files, tables, resource, raw, api)

    first_static = next(iter(scenes.values()))['Static']
    presence = {'FlagName': flags.FOREST, 'IsCheckLazy': False, 'IsNegation': False}
    chest_actors, chest_groups, chests = [], [], {}
    for letter in flags.SITES[site]:
        instance, reward, flag = CHESTS[letter]
        actor, group, chest = place_chest(instance, reward, config['chests'][letter], first_static,
                                          model_info[CHEST], presence, used, srts, api)
        chest_actors.append(actor)
        chest_groups.append(group)
        logic = chest['logic']
        output[logic] = (talk.ASSETS / Path(logic).name).read_bytes()
        reserve(output, resource, raw, logic, CHEST_LOGIC_DONOR)
        chests[letter] = dict(chest, reward_model=REWARD_MODEL, blueprint_flag=flag,
                              pickup_text=REWARD_MESSAGES[f'{reward}_GetMessage'])

    x, y, z, yaw = config['bonfire']
    pot_transform = [x, y - .08, z, yaw]
    report = {}
    for variant, layers in scenes.items():
        # Match the native shared opened state across both adult well maps.
        static = layers['Static']
        if static is not first_static:
            static['Actors'].extend(chest_actors)
        static['AiGroups'].extend(chest_groups)
        static['AiGroups'].sort(key=lambda group: group['Hash'])
        scene = layers['Dynamic']
        added = {}
        for label, actor, source, transform, uniform_scale in (
            ('carpenter', carpenter, native, config['carpenter'], 1.),
            ('bonfire', BONFIRE, BONFIRE, config['bonfire'], config['bonfire_scale']),
            ('bonfire_pot', BONFIRE_POT, BONFIRE_POT, pot_transform, 2.),
        ):
            x, y, z, yaw = transform
            rotation = [0., math.radians(yaw), 0.]
            scale = [uniform_scale] * 3
            position = api.static_props.fit(model_info[source], [x, z], y, rotation, scale, api)
            placement = lake_details.place(scene, actor, f'{carpenter}_{variant}_{label}', position, rotation, scale,
                                           used, srts, api)
            scene['Actors'][-1]['Presence'] = presence
            added[label] = dict(placement, actor=actor, flag=flags.FOREST)
        report[variant] = added

    source = {key: config[key] for key in ('source_scene', 'source_hash') if key in config}
    return output, {'placements': report, 'animation': POSE, 'source_actor': native, 'collision_shape': SHAPE,
                    **source, 'dialogue': CAMP_PAGES[site], 'choices': CAMP_CHOICES[site], 'chests': chests}


def gate_camp(edition, scene_path, api):
    from pedestal_quest import presence

    maps = edition['maps']
    for variant, camp in edition['report']['carpenter_prototype']['placements'].items():
        path = scene_path(variant, 'Dynamic')
        scene = api.byml.loads(maps[path])
        actors = {a['Hash']: a for a in scene['Actors']}
        for prop in camp.values():
            actors[prop['hash']]['Presence'] = presence(flags.GERUDO_PASS)
            prop['flag'] = flags.GERUDO_PASS
        maps[path] = api.byml.dumps(scene)


def shared_files(chests, registry, resource, raw):
    chest_ids = {letter: chest['hash'] for letter, chest in chests.items()}
    output = {GAME_DATA: flags.add(raw(GAME_DATA), chest_ids),
              construction.ON_LOAD: (talk.ASSETS / Path(construction.ON_LOAD).name).read_bytes(),
              POUCH_ACTOR_INFO: registry}
    for path in (GAME_DATA, construction.ON_LOAD):
        reserve(output, resource, raw, path, path)
    return output


def reserve(output, resource, raw, path, donor):
    budget = resource.get(donor)
    resource.need(path, len(output[path]) + max(budget - len(raw(donor)), 65536))


def compile_assets(romfs):
    import ainb

    for site, speaker in CAMP_ACTORS.items():
        talk.compile_assets(speaker, talk.ASSETS, talk.message_file(speaker), tuple(CAMP_PAGES[site]),
                            interaction=talk.interaction_graph(speaker, speaker, command=POSE),
                            configure=partial(configure_flow, letters=flags.SITES[site]))
    construction.compile_asset(romfs, talk.ASSETS)
    source = (romfs / CHEST_LOGIC_DONOR).read_bytes()
    for instance, _, flag in CHESTS.values():
        graph = chest_graph(source, instance, flag)
        binary = ainb.AINB.from_dict(graph).to_binary()
        decoded = ainb.AINB.from_binary(binary).as_dict()
        if decoded['Nodes'] != graph['Nodes']:
            raise ValueError(f'{instance} failed its round-trip check')
        (talk.ASSETS / f'{instance}.logic.module.ainb').write_bytes(binary)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', required=True, type=Path)
    compile_assets(parser.parse_args().romfs)
