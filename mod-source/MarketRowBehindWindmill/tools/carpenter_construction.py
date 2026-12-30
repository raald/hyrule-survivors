"""Stage the adult Kakariko and Lake Hylia projects on map entry."""
import copy
from pathlib import Path
import uuid

import carpenter_flags as flags
import character_talk as talk

ON_LOAD = 'Sequence/OnLoadBancParam.module.ainb'
AUTOSAVE_BLOCKED = 'Housing_CustomMapAutoSaveBlocked'
CURRENT_BANC = 'Sequence_CurrentBanc'
LIGHT_SCENE = 'System/GameGraphics/LocationalLightScenePlacement/{}.game__gfx__LocationalLightScenePlacement.bgyml'
STOCK_LIGHTS = LIGHT_SCENE.format('KakarikoVillage_Adult')
LIGHT_SCENES = {state: LIGHT_SCENE.format(f'{talk.PREFIX}Blueprint{state}') for state in ('A', 'B', 'AB')}
LAKE_LIGHT_SCENES = {state: LIGHT_SCENE.format(f'LakeHyliaHousing_Blueprint{state}') for state in ('C', 'D', 'CD')}
UNBUILT_SCENES = {'kakariko': LIGHT_SCENE.format(f'{talk.PREFIX}Unbuilt'),
                  'lake': LIGHT_SCENE.format('HyruleField_Adult')}
BUILT_SCENES = {'kakariko': LIGHT_SCENES, 'lake': LAKE_LIGHT_SCENES}
PLACEMENT_FLAGS = {**flags.LOADED, 'A': flags.ELEVATOR_VISIBLE, 'C': flags.LAB_VISIBLE, 'Shared': flags.LANDING_VISIBLE}


def layout(parts, lift, steps, closure, experiments, torches, housing_props):
    """Keep the boarding route and houses independent on their shared decks."""
    houses = {'Doorstep', 'HouseAlleyFloor', 'BalconyLadder', 'Character'}
    shared = {'Terrace', 'PlazaFoundation', 'HouseDeckUnderside', 'UpperDeckFoundation', 'IntermediateFoundation',
              'Table'}
    names = {part['target_actor']: 'B' for part in parts if part['enabled']}
    names[lift['actor']] = 'A'
    if torches.get('enabled'):
        names[torches['actor']] = 'A'
    placements = {p['hash']: 'Shared' for p in steps['placements']}
    placements.update({p['hash']: 'B' for p in (*closure['placements'], *housing_props)})
    for p in experiments['placements']:
        role = p['role']
        placements[p['hash']] = 'B' if role in houses else 'Shared' if role in shared else 'A'
    return names, placements


def presence(project, *, negated=False):
    return {'FlagName': PLACEMENT_FLAGS[project], 'IsCheckLazy': False, 'IsNegation': negated}


def light_sets(site, stock_path, combined, project_for, resource, raw, api, *, overhead_floor=0):
    """Keep stock emitters in every scene and select only completed project emitters."""
    original = raw(stock_path)
    stock = api.byml.loads(original)
    projects = {}
    for name, group in combined['GroupSetting'].items():
        originals = stock['GroupSetting'][name].get('PlacementSetting', {})
        for emitter in group.get('PlacementSetting', {}).keys() - originals.keys():
            projects[emitter] = project_for(emitter)
    base = UNBUILT_SCENES[site]
    output, report = {base: original}, {'unbuilt': {'path': base, 'added': 0}}
    overhead = max(resource.get(stock_path) - len(original) + 65536, overhead_floor)
    resource.need(base, len(original) + overhead)
    for state, path in BUILT_SCENES[site].items():
        scene = copy.deepcopy(combined)
        for group in scene['GroupSetting'].values():
            if 'PlacementSetting' in group:
                group['PlacementSetting'] = {name: item for name, item in group['PlacementSetting'].items()
                                             if name not in projects or projects[name] in state}
        output[path] = api.byml.dumps(scene)
        resource.need(path, len(output[path]) + overhead)
        report[state] = {'path': path, 'added': sum(project in state for project in projects.values())}
    return output, report


def on_load_graph(source, *, arrival_rooms=(), drain_repair=False, hall_light=None, no_autosave=(),
                  reset_flags=(), map_flags=(), mark_on_entry=None, clear_on_entry=None, course_active=None,
                  copy_on_entry=(), map_variants=(), arrival_flags=(), journal_resets=()):
    """Select project lighting and initialize the private dungeon arrivals."""
    import ainb

    graph = ainb.AINB.from_binary(source).as_dict()
    nodes = graph['Nodes']
    before_presence, query, apply = (nodes[i] for i in (7, 78, 79))
    if (graph['Category'] != 'Sequence'
            or nodes[before_presence['Plugs']['Child'][0]['Node Index']]['Name'] != 'SeqExecuteInitializeActorPresenceJudge'
            or query['Parameters']['Inputs']['String'][0]['Default Value'] != 'LocationalLightScenePlacement'
            or apply['Name'] != 'SeqExecuteApplyLocationalLightScenePlacement'
            or nodes[57]['Plugs']['Child'][2]['Node Index'] != apply['Node Index']):
        raise ValueError('Unexpected sequence for carpenter construction staging')

    def append(kind, name='', **kwargs):
        index = len(nodes)
        nodes.append(talk.node(ON_LOAD, index, kind, name, **kwargs))
        return index

    def sequence(*children):
        return append('Element_Sequential', children=children, props=talk.sequence(False))

    def clone(template):
        node = copy.deepcopy(nodes[template])
        index = len(nodes)
        node['Node Index'] = index
        node['GUID'] = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{ON_LOAD}/Blueprint/{index}'))
        nodes.append(node)
        return node

    def read_flag(name):
        node = clone(101)
        node['Parameters']['Inputs']['String'][0]['Default Value'] = name
        return node['Node Index']

    def write_flag(name, value):
        node = clone(62)
        node['Parameters']['Inputs']['String'][0]['Default Value'] = name
        node['Parameters']['Inputs']['Bool'][0]['Default Value'] = value
        return node['Node Index']

    def by_bool(source, on, off):
        node = clone(81)
        node['Queries'] = [source]
        node['Parameters']['Inputs']['Bool'][0]['Node Index'] = source
        node['Plugs']['Generic'][0]['Node Index'] = source
        node['Plugs']['Child'][0]['Node Index'] = on
        node['Plugs']['Child'][1]['Node Index'] = off
        return node['Node Index']

    def by_flag(flag, on, off):
        return by_bool(read_flag(flag), on, off)

    for flag in reset_flags:
        before_presence['Plugs']['Child'].insert(0, {'Node Index': write_flag(flag, False), 'Name': ''})
    for saved, transient in copy_on_entry:
        restore = by_flag(saved, write_flag(transient, True), write_flag(transient, False))
        before_presence['Plugs']['Child'].insert(0, {'Node Index': restore, 'Name': ''})

    def by_string(source, routes, otherwise):
        node = clone(34)
        node['Queries'] = [source]
        node['Parameters']['Inputs']['String'][0]['Node Index'] = source
        node['Plugs']['String'][0]['Node Index'] = source
        node['Plugs']['Child'] = [{'Node Index': target, 'Name': '', 'Condition': key}
                                  for key, target in routes.items()]
        node['Plugs']['Child'].append({'Node Index': otherwise, 'Name': '', 'Is Default': True})
        return node['Node Index']

    # This runs after the destination BancParam is loaded and before its
    # actor Presence judge initializes. It also runs when loading a save here.
    no_change = append('UserDefined', 'SeqOneShotEnd', props=nodes[82]['Properties'])
    activation, lights = {}, {}
    for site, (first, second) in flags.SITES.items():
        ready = []
        for letter in (first, second):
            pending = flags.AWAIT_RELOAD[letter]
            commit = [write_flag(flags.LOADED[letter], True)]
            if site == 'kakariko':
                commit.append(write_flag(flags.SHARED_LANDING, True))
            commit.append(write_flag(pending, False))
            ready.append(by_flag(pending, sequence(*commit), no_change))
        if drain_repair and site == 'kakariko':
            restore = sequence(write_flag(flags.DRAIN_FLOWING, True), write_flag(flags.DRAIN_PENDING, False))
            ready.append(by_flag(flags.DRAIN_PENDING, restore, no_change))
        activation[site] = sequence(*ready)

        # Before any project loads, the unbuilt base still uses the native
        # loader and the destination-param binding, just like unaffected maps.
        a, b, both = [append('UserDefined', apply['Name'], inputs={
            'String': [talk.input_value('LocationalLightScenePlacement', work(path))]
        }) for path in BUILT_SCENES[site].values()]
        after_first = by_flag(flags.LOADED[second], both, a)
        without_first = by_flag(flags.LOADED[second], b, apply['Node Index'])
        toggle = 'Elevator' if site == 'kakariko' else 'Lab'
        after_first = by_flag(flags.HIDE_PROJECT[toggle], without_first, after_first)
        lights[site] = by_flag(flags.LOADED[first], after_first, without_first)
    selector = by_string(query['Node Index'], {work(UNBUILT_SCENES[site]): target
                                              for site, target in activation.items()}, no_change)
    before_presence['Plugs']['Child'].insert(0, {'Node Index': selector, 'Name': ''})
    nodes[57]['Plugs']['Child'][2]['Node Index'] = by_string(
        query['Node Index'], {work(UNBUILT_SCENES[site]): target for site, target in lights.items()}, apply['Node Index'])

    for course in course_active or ():
        # A warp, death or reload forfeits this run. Leave other games' timers alone.
        stop = sequence(write_flag('MiniGame_IsTimerCounting', False),
                        write_flag('MiniGame_IsTimerCountDown', False), write_flag(course, False))
        before_presence['Plugs']['Child'].insert(0, {'Node Index': by_flag(course, stop, no_change), 'Name': ''})

    if no_autosave or mark_on_entry or clear_on_entry or map_flags or map_variants or arrival_flags:
        current = append('UserDefined', 'SeqQueryGetNonStructGameDataString64', inputs={
            'Bool': [dict(talk.input_value('IsDirect', False), Flags=['Uses Default', 'Is Output'])],
            'Int': [talk.input_value('GameDataIndex', -1)],
            'String': [talk.input_value('GameDataFullName', CURRENT_BANC)],
        }, outputs={'String': [{'Name': 'Value', 'Is Output': True}]},
                         props={'Bool': [talk.prop('OutputOnlyOnEnter', False)]})
        nodes[current]['Flags'].append('Is Query')

    # Choose the destination before player actions or scene actors start.
    # Always write both ways so a reload cannot inherit the last map.
    for area, flag in map_flags:
        route = by_string(current, {area: write_flag(flag, True)}, write_flag(flag, False))
        before_presence['Plugs']['Child'].insert(0, {'Node Index': route, 'Name': ''})

    # Route a one-time placement by the same destination start as the
    # dungeon room selector. Clear it on every other map and entrance.
    for area, required, starts, flag, on_match in arrival_flags:
        start = nodes[129]
        if start['Properties']['String'][0]['Default Value'] != 'OverrideTraverseStartPosName':
            raise ValueError('Unexpected map entry start selector')
        off = write_flag(flag, False)
        on = write_flag(flag, True)
        match, default = (on, off) if on_match else (off, on)
        pick = by_string(start['Node Index'], dict.fromkeys(starts, match), default)
        route = by_string(current, {area: by_flag(required, pick, off)}, off)
        before_presence['Plugs']['Child'].insert(0, {'Node Index': route, 'Name': ''})

    # Resolve mutually exclusive placements before the Presence judge runs.
    for areas, normal, variants in map_variants:
        # Clear the last map's hulls first. Select just one even on a
        # save with conflicting options, in the same order as the dock.
        select = write_flag(normal, True)
        for preference, placement, unlock in reversed(variants):
            equip = write_flag(placement, True)
            if unlock:
                equip = by_flag(unlock, equip, select)
            select = by_flag(preference, equip, select)
        route = by_string(current, dict.fromkeys(areas, select), no_change)
        clear = [write_flag(flag, False) for flag in (normal, *(v for _, v, _ in variants))]
        before_presence['Plugs']['Child'].insert(0, {'Node Index': sequence(*clear, route), 'Name': ''})

    def write_enum(key, step):
        value = append('UserDefined', 'SeqQueryCalcStringHashMurMur3',
                       inputs={'String': [talk.input_value('String', step)]},
                       outputs={'Pointer': [{'Name': 'MurMur3Hash', 'Classname': 'const u32', 'Is Output': True}]},
                       props={'Bool': [talk.prop('IsCalcHashOnInit', False), talk.prop('OutputOnlyOnEnter', False)]})
        nodes[value]['Flags'].append('Is Query')
        show = append('UserDefined', 'SeqOneShotSetNonStructGameDataEnum', queries=[value], inputs={
            'Int': [dict(talk.input_value('GameDataIndex', -1), Flags=['Uses Default', 'Is Output'])],
            'String': [talk.input_value('GameDataFullName', key)],
            'Pointer': [dict(talk.input_value('Value', None, value), Classname='const u32')]},
            props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})
        nodes[value]['Plugs']['Generic'] = [{'Node Index': show, 'Name': 'MurMur3Hash'}]
        return show

    if journal_resets:
        # Both event commands refuse to move a live Complete step. Use the
        # save loader's sync after the reserved replay has written its pair.
        boot = nodes[30]
        if boot['Parameters']['Inputs']['String'][0]['Default Value'] != 'Sequence_ReservedBootEventName':
            raise ValueError('Unexpected reserved boot event selector')
        sync = append('UserDefined', 'SeqOneShotChallengeSyncToGameData',
                      props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})
        routes = {}
        for event, guards, objectives in journal_resets:
            route = sequence(*(write_enum(j.step_flag, step) for j, step in objectives), sync)
            for flag, required in reversed(guards.items()):
                route = by_flag(flag, route, no_change) if required else by_flag(flag, no_change, route)
            routes[event] = route
        refresh = by_string(boot['Node Index'], routes, no_change)
        before_presence['Plugs']['Child'].insert(0, {'Node Index': refresh, 'Name': ''})

    if mark_on_entry:
        import area_intro
        import field_scenes
        import peak_intro
        # A previous unmapped location can leave the minus screen on
        # MapInvisible. Select the local view only for these four fields.
        # Leave the player's independent minimap toggle alone.
        show = write_enum('UI_CurrentMapType', 'Field')
        introductions = peak_intro.SHOWN | area_intro.SHOWN
        routes = {}
        for area, flag in mark_on_entry.items():
            # Map discovery is immediate. LocationArea reads the short key
            # before the camera starts, and would queue its small label if
            # we marked the location introduced on arrival.
            key = 'IsVisitLocation.' + field_scenes.label(area)
            visit = write_flag(key, True)
            if area in introductions:
                visit = by_flag(introductions[area], visit, write_flag(key, False))
            routes[area] = sequence(write_flag(flag, True), visit, show)
        before_presence['Plugs']['Child'].insert(0, {'Node Index': by_string(current, routes, no_change), 'Name': ''})

        # The title and visit check share a menu key. Set both before
        # actor initialization on entry and save loads. For every other
        # scene, restore the original dungeon name and discovery state.
        def title(dungeon, label):
            return append('UserDefined', 'SeqOneShotSetNonStructGameDataString64', inputs={
                'Int': [talk.input_value('GameDataIndex', -1)],
                'String': [talk.input_value('GameDataFullName', field_scenes.menu_title(dungeon)),
                           talk.input_value('Value', label)]},
                props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})

        for dungeon, menu_key in field_scenes.MENU_KEYS.items():
            visited = write_flag('IsVisitLocation.' + menu_key, True)
            hidden = write_flag('IsVisitLocation.' + menu_key, False)
            routes = {area: sequence(title(dungeon, field_scenes.label(area)), visited)
                      for area, owner in field_scenes.FIELD_ALIASES.items() if owner == dungeon}
            original = title(dungeon, dungeon)
            # Native discovery may run later on the first dungeon entry.
            routes[dungeon] = routes[dungeon + '_MQ'] = sequence(original, visited)
            other = sequence(original, by_flag('IsVisitLocation.' + dungeon, visited, hidden))
            before_presence['Plugs']['Child'].insert(0, {'Node Index': by_string(current, routes, other), 'Name': ''})

    if clear_on_entry:
        routes = {area: write_flag(flag, False) for area, flag in clear_on_entry.items()}
        before_presence['Plugs']['Child'].insert(0, {'Node Index': by_string(current, routes, no_change), 'Name': ''})

    if no_autosave:
        def set_autosave(valid):
            return append('UserDefined', 'SeqOneShotSetValidAutoSave',
                          inputs={'Bool': [talk.input_value('IsValid', valid)]},
                          props={'Bool': [talk.prop('ExecuteEveryFrame', False)]})

        block = sequence(set_autosave(False), write_flag(AUTOSAVE_BLOCKED, True))
        restore = by_flag(AUTOSAVE_BLOCKED,
                          sequence(set_autosave(True), write_flag(AUTOSAVE_BLOCKED, False)), no_change)
        save_policy = by_string(current, dict.fromkeys(no_autosave, block), restore)
        # LoadBancParam has recorded the destination. Set the policy before
        # the actors appear and before AfterChangeBanc can request a save.
        before_presence['Plugs']['Child'].insert(0, {'Node Index': save_policy, 'Name': ''})

    if hall_light:
        import hall_clock

        shift = hall_clock.append_shift(append, nodes, by_bool)
        flag = flags.HALL_CLOCK_SHIFTED
        entering = by_flag(flag, no_change, sequence(shift, write_flag(flag, True)))
        leaving = by_flag(flag, sequence(shift, write_flag(flag, False)), no_change)
        switch = by_string(query['Node Index'], {work(hall_light): entering}, leaving)
        # Run once after WorldMgr has adopted the destination's palette and saved clock.
        world_init = nodes[68]['Plugs']['Child']
        if nodes[world_init[1]['Node Index']]['Name'] != 'SeqOneShotInitializeWorldMgr':
            raise ValueError('Unexpected world initialization for the hall clock')
        world_init.insert(2, {'Node Index': switch, 'Name': ''})

    if not arrival_rooms:
        return graph
    room_setup, start_name = nodes[70], nodes[129]
    if (room_setup['Name'] != 'SeqOneShotSetFieldID'
            or start_name['Properties']['String'][0]['Default Value'] != 'OverrideTraverseStartPosName'):
        raise ValueError('Unexpected dungeon arrival setup')
    room_routes = {}
    for name, room_id in arrival_rooms:
        node = clone(room_setup['Node Index'])
        parameter = node['Parameters']['Inputs']['Int'][0]
        node['Queries'].remove(parameter['Node Index'])
        del node['Plugs']['Int']
        parameter.update({'Node Index': -1, 'Default Value': room_id, 'Flags': ['Uses Default']})
        room_routes[name] = node['Node Index']
    room_selector = by_string(start_name['Node Index'], room_routes, room_setup['Node Index'])
    step, = [step for step in before_presence['Plugs']['Child'] if step['Node Index'] == room_setup['Node Index']]
    step['Node Index'] = room_selector
    return graph


def work(path):
    return 'Work/' + path.removesuffix('.bgyml') + '.gyml'


def compile_asset(romfs, destination, *, asset_name=Path(ON_LOAD).name, arrival_rooms=(), drain_repair=False,
                  hall_light=None, no_autosave=(), reset_flags=(), map_flags=(), mark_on_entry=None,
                  clear_on_entry=None, course_active=None, copy_on_entry=(), map_variants=(), arrival_flags=(),
                  journal_resets=()):
    import ainb

    graph = on_load_graph((romfs / ON_LOAD).read_bytes(), arrival_rooms=arrival_rooms, drain_repair=drain_repair,
                          hall_light=hall_light, no_autosave=no_autosave, reset_flags=reset_flags, map_flags=map_flags,
                          mark_on_entry=mark_on_entry, clear_on_entry=clear_on_entry,
                          course_active=course_active, copy_on_entry=copy_on_entry,
                          map_variants=map_variants, arrival_flags=arrival_flags, journal_resets=journal_resets)
    # AINB 0x408 reserves a 0x38-byte blackboard header even when empty.
    # An explicit empty F32 group makes the writer emit that full header.
    serializable = dict(graph, Blackboard=graph['Blackboard'] or {'F32': []})
    binary = ainb.AINB.from_dict(serializable).to_binary()
    decoded = ainb.AINB.from_binary(binary).as_dict()
    if decoded != graph:
        raise ValueError('The construction map entry sequence failed its round-trip check')
    if destination is not None:
        (destination / asset_name).write_bytes(binary)
    return binary
