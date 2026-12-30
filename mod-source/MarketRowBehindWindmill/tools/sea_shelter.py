"""Water Temple landing, furnished Gerudo Valley tent and character handoff."""
import math
from pathlib import Path

import character_talk as talk
from farore_well import identity, place_start
from fortress_visit import work_path
from lake_details import place
import nowhere_terrace as terrace

# Reserve the retired unsaved slot to keep later Boolean indices stable.
# No event, actor or load sequence reads or writes this setting.
RETIRED_REFRESH = 'MirageSea_RefreshInProgress'
START = 'ShelterIsland'
SONG_START = 'ShelterTimeBlock'
CASTLE_START = 'ShelterFromCastle'
FLOOR = 'Land_Desert_SecondFloor_A_01'
STAIRS = 'Land_Desert_MainStairs_A_01'
TENT = 'Land_GerudoValley_Tent'
TENT_HASH = 6631324144490466290
BED = 13371941387969707161
LAMPS = (7184861134956451396, 2308587352949275210)
TAG = 'MirageSea_Shelter'
SHADE_ACTOR = 'EnvPaletteTimeTableChangeArea'
SHADE_MODULE = f'Logic/{TAG}Shade.logic.module.ainb'
SHADE_TABLE = f'WorldMgr/ResEnvPaletteTimeTable/{TAG}.game__wm__ResEnvPaletteTimeTable.bgyml'
SHADE_BINDING = 'EnvPaletteTimeTableChangeArea_6705'
SHADE_INNER = 4.2
SHADE_OUTER = 4.6
SHADE_SOURCE = 'Logic/HountedWasteland_Common_c69a.logic.module.ainb'
TIME_BLOCK = TAG + '_TimeBlock'
PORCH = (18.926424, 106.209564, -81.517063)  # Tent entrance shared by the outdoor speakers.
PORCH_YAW = -.9
# Centre of the 3.13 m stair landing, with Impa on the left and the
# resting companion on the right. Face straight down the steps.
PLAYER_MARK = (15.926424, 106.28, -81.05)


def centre_player(event, name, following):
    from light_temple_finale import warp_player
    return warp_player(event, name, list(PLAYER_MARK), 0., following)



TIME_BLOCK_TOP = (15.926424, 104.55, -70.802819)
TENT_TILE = (15.926424, 104.55, -74.236943)
DECK_FRONT_Z = -79.717063
STAIR_WIDTH = 3.130859
BLOCK_SIDE = 2.5  # Native cube, with its pivot at the bottom.


def compile_shade(romfs, destination, module=SHADE_MODULE, inner=SHADE_INNER):
    from ainb import AINB
    import area_intro
    import field_scenes
    import heroes_call
    from light_temple_finale import MapLogic

    # One independent radial blend from HountedWasteland_Adult, placement
    # 14220580166318210992. Its outer radius is the actor's uniform scale.
    graph = AINB.from_binary((romfs / SHADE_SOURCE).read_bytes()).as_dict()
    node = graph['Nodes'][0]
    if node['Properties']['String'][0]['Default Value'] != SHADE_BINDING or node['Plugs']:
        raise ValueError('Unexpected Wasteland lighting controller')
    # The palette blends around the player even when the camera travels
    # hundreds of metres away. Start the radial shade only after the sea
    # title closes, including when leaving the tent after the rescue.
    logic = MapLogic(romfs, module)
    logic.templates[node['Name']] = node
    # A checkpoint can also wake Link on a save that already saw the title.
    _, awake = logic.gate(logic.flag(heroes_call.RESCUING))
    enable, disable = logic.gate(logic.flag(area_intro.SHOWN[field_scenes.SEA]), awake)
    shade = logic.controller(SHADE_BINDING, enable, disable, template=node['Name'], respawn=True)
    inputs = shade['Parameters']['Inputs']
    inputs['String'][0]['Default Value'] = 'Work/' + SHADE_TABLE.removesuffix('.bgyml') + '.gyml'
    inputs['Float'][0]['Default Value'] = inner
    logic.write(destination / Path(module).name)


def shade_palettes(members, sky, api):
    # Preserve the sea's time of day, weather and sky at the door. Raise
    # photographic EV inside the canvas and suppress automatic shadow lift.
    table = api.byml.loads(members[sky])
    table['Name'] = TAG
    added = [SHADE_TABLE]
    for slot in table['TimeTableArray']:
        source = slot['EnvPalette'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
        shade = api.byml.loads(members[source])
        # Midnight inherits both controls from the preceding night palette.
        base = shade
        while 'ExposureValue' not in base:
            parent = base['$parent'].removeprefix('Work/').removesuffix('.gyml') + '.bgyml'
            base = api.byml.loads(members[parent])
        name = f"{TAG}_{slot['Name']}"
        path = f'WorldMgr/ResEnvPalette/{name}.game__wm__ResEnvPalette.bgyml'
        shade.update(Name=name, ExposureValue=base['ExposureValue'] + .75,
                     ExposureShadowCorrect=0., ExposureBakeLightCorrect=0.,
                     BloomIntensity=min(base['BloomIntensity'], .005))
        members[path] = api.byml.dumps(shade)
        slot['EnvPalette'] = api.fmt.work(path)
        added.append(path)
    members[SHADE_TABLE] = api.byml.dumps(table)
    return added


def add_shade(center, static, ids, maps, resource, api):
    maps[SHADE_MODULE] = (talk.ASSETS / Path(SHADE_MODULE).name).read_bytes()
    resource.need(SHADE_MODULE, len(maps[SHADE_MODULE]) + 65536)
    x, y, z = center
    # Between the bed and castle return, with the entire fade inside
    # the side walls (4.65 m) and the two ends of the tent (5.64 m).
    area = place(static, SHADE_ACTOR, TAG + '/Shade', [x, y + .85, z - .32], [0.] * 3, [SHADE_OUTER] * 3, *ids, api)
    ref = dict(Id=SHADE_BINDING, Path=SHADE_BINDING, Reference=api.byml.U64(area['hash']))
    group = api.windmill_elevator.fresh_id(TAG + '/ShadeGroup', ids[0])
    static.setdefault('AiGroups', []).append(dict(Hash=group, Logic=work_path(SHADE_MODULE), References=[ref]))
    return dict(area, group=group, palette=SHADE_TABLE, logic=SHADE_MODULE)


FILL = 'System/GameGraphics/LocationalLightPointSetting/MirageSea_TentFill.game__gfx__LocationalLightPointSetting.bgyml'


def fill_lights(center, maps, resource, api):
    # Four short throws below the canvas. Keep exposure independent of
    # the sky and leave the darker interior palette in control of bloom.
    maps[FILL] = api.byml.dumps(dict(Name='Mirage Sea Tent Fill', Color=dict(R=1., G=.85, B=.68, A=1.),
                                     Intensity=8., SourceRadius=1.15, SourceAttenuationDistance=6.4,
                                     IsEnableExposure=False, IsUseColorTemperature=False))
    resource.need(FILL, len(maps[FILL]) + 8192)
    offsets = dict(Left=(-3.15, 2.45, -.75), Right=(3.15, 2.45, -.75),
                   Door=(0., 2.7, 3.45), Back=(0., 2.55, -3.9))
    return dict(setting=FILL, lights=[dict(name=TAG + '/Fill/' + side,
                                          position=[a + b for a, b in zip(center, delta)])
                                      for side, delta in offsets.items()])


def footprints(config):
    """Horizontal extents shared by the shelter supports and skiff probes."""
    x = TIME_BLOCK_TOP[0]
    nx, nz = config['deck_tiles_xz']
    return (((x - 1.5 * nx, x + 1.5 * nx), (DECK_FRONT_Z - 3 * nz, DECK_FRONT_Z)),
            ((x - STAIR_WIDTH / 2, x + STAIR_WIDTH / 2), (DECK_FRONT_Z, config['causeway_end_z'])))


def platform(config, desert, static, ids, maps, tables, resource, raw, scene_path, api, sea_level):
    import castle_floor

    # The source floor and stairs share an origin at the foot of the stairs.
    # Work from the physical surfaces rather than the overhanging trim.
    def bounds(name, key, shape):
        actor, = (a for a in desert['Actors'] if a['Hash'] == key and a['Gyaml'] == name)
        native = api.zstool.Sarc(raw(f'Pack/Actor/{name}.pack.zs'))
        path = f'Phive/ShapeParam/{name}__{shape}.phive__ShapeParam.bgyml'
        return actor, api.byml.loads(native.read(path))['AutoCalc']

    floor, slab = bounds(FLOOR, 4199544874092478934, 'Physical')
    stair, run = bounds(STAIRS, 13220915265896891422, 'StairSlope')
    if floor['Translate'] != stair['Translate'] or stair.get('Rotate') or stair.get('Scale'):
        raise ValueError('Expected the original aligned desert landing')
    ox, oy, oz = stair['Translate']
    x = ox + .5 * (run['Min']['X'] + run['Max']['X'])
    width = run['Max']['X'] - run['Min']['X']
    y, front = oy + slab['Max']['Y'], oz + run['Min']['Z']
    nx, nz = config['deck_tiles_xz']

    def stone(label, pos, w, d, thickness):
        return place(static, terrace.DOCK, TAG + '/' + label, pos, [0.] * 3,
                     [w / 3., thickness, d / 3.], *ids, api)

    deck = [stone(f'Plate/{i}/{j}', [x + 3 * (i - (nx - 1) / 2), y, front - 3 * (j + .5)], 3., 3., 1.1)
            for i in range(nx) for j in range(nz)]
    length = run['Max']['Z'] - run['Min']['Z']
    rise = run['Max']['Y'] - run['Min']['Y']
    count = round(rise / .20)
    depth = length / count
    level = config['causeway_y']
    treads = []
    for i in range(count):
        step_y = oy + run['Max']['Y'] - (i + .5) * rise / count
        if step_y < level:
            break
        treads.append(stone(f'Stair/{i}', [x, step_y, front + (i + .5) * depth], width, depth, .29))
    # Fit the two outer slabs to the shore and last tread, keeping the
    # Block of Time square and its physical top flush with both neighbors.
    start = front + len(treads) * depth
    end = config['causeway_end_z']
    side = (end - start - width) / 2
    if not treads or side <= 0 or treads[-1]['position'][1] - level > .21:
        raise ValueError('Unreachable shelter steps')
    middle = [x, level, (start + end) / 2]
    donor_path = scene_path('GerudoTrainingGround', 'Static')
    donor, = (a for a in api.byml.loads(raw(donor_path))['Actors']
              if a['Hash'] == 5952412939597589656 and a['Gyaml'] == 'Obj_SongOfTimeBlock_A_01')
    # The dungeon's song sensor would let the landing disappear underfoot.
    source = donor['Gyaml']
    files, block = api.static_props.make(TIME_BLOCK, source, source + '__Physical', tables, resource, raw, api,
                                         instance_headroom=131072)
    maps.update(files)
    block.update(source_scene=donor_path, source_hash=donor['Hash'], top=middle)
    path = [
        stone('Walk/0', [x, level, start + side / 2], width, side, .15),
        place(static, TIME_BLOCK, TAG + '/TimeBlock', [x, level - width, middle[2]], [0.] * 3,
              [width / BLOCK_SIDE] * 3, *ids, api),
        stone('Walk/2', [x, level, end - side / 2], width, side, .15),
    ]
    # The reunion flow is compiled before the terrain. Check both marks
    # against the emitted walkable surfaces, including the cube's height.
    if math.dist(middle, TIME_BLOCK_TOP) > .001 or math.dist(path[0]['position'], TENT_TILE) > .001:
        raise ValueError('Update the reunion marks for the new shelter causeway')
    if abs(front - DECK_FRONT_Z) > .001 or abs(width - STAIR_WIDTH) > .001:
        raise ValueError('Update the shelter footprints for the new landing')
    # The Water Temple tiles only have a top. Fill their sides down past
    # the waterline without introducing a second coplanar walking surface.
    def support(label, bx, bz, surface):
        top = surface - .01
        return castle_floor.slab(static, TAG + '/' + label, bx, bz, top, *ids, api,
                                 thickness=top - sea_level + .35)

    terrace_box, (stair_x, _) = footprints(config)
    supports = [support('Terrace', *terrace_box, y), support('Causeway', stair_x, (start, end), level)]
    for i, tread in enumerate(treads):
        span = front + i * depth, front + (i + 1) * depth
        supports.append(support(f'Tread/{i}', stair_x, span, tread['position'][1]))
    # The terrain mesh has an actual hole under the deck where the ladder
    # used to be. Cover only that opening, flush with the 100.07–100.10 m rim.
    cover = stone('CellarCover', [16.25, 100.08, -85.65], 6.4, 5.4, .3)
    return dict(front=[x, y, front], deck=deck, steps=treads, causeway=path, supports=supports,
                time_block=block, cellar_cover=cover,
                floor_hash=floor['Hash'], stairs_hash=stair['Hash'], source_scene='HountedWasteland_Adult_Dynamic',
                source_actor=terrace.DOCK, collision_shape='Obj_WaterTemple_FloatBlock_A_02_Top')


def furnish(center, static, ids, starts, dynamic, maps, tables, resource, raw, scene_path, api):
    import kings_second_helping as quest
    import pond_playarea
    from pond_zora import add_presence

    # Keep the walk-in furnishings at their original offsets. Leave the
    # valley's indoor exposure volume and native sleep setup in the valley.
    paths = [scene_path('GerudoValley_Adult', layer) for layer in ('Static', 'Dynamic')]
    fixed, moving = [api.byml.loads(raw(p)) for p in paths]
    parts = {a['Hash']: a for a in moving['Actors']}
    tent = parts[TENT_HASH]
    if tent['Gyaml'] != TENT + '_A_01':
        raise ValueError('Unexpected tent donor')
    undo = [0., -tent['Rotate'][1], 0.]

    def relocate(a):
        vector = [v - base for v, base in zip(a['Translate'], tent['Translate'], strict=True)]
        pos = api.local_offset(center, undo, vector)
        rot = api.matrix_euler(api.matmul(api.euler_matrix(undo), api.euler_matrix(a.get('Rotate', [0.] * 3))))
        return pos, rot

    def transfer(a, name):
        return place(static, name, f"{TAG}/{a['Hash']}", *relocate(a), a.get('Scale', [1.] * 3), *ids, api)

    assets, pieces = {}, []
    for a in moving['Actors']:
        source = a['Gyaml']
        if not source.startswith((TENT + '_A_', TENT + '_Interior_')):
            continue
        actor = TAG + source.removeprefix(TENT)
        if actor not in assets:
            # Baked valley colliders don't travel with the model.
            native = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
            shape = source + '__Physical'
            if f'Phive/ShapeParam/{shape}.phive__ShapeParam.bgyml' not in native.names():
                shape = None
            files, report = api.static_props.make(actor, source, shape, tables, resource, raw, api,
                                                   instance_headroom=131072)
            maps.update(files)
            assets[actor] = dict(report, source_scene=paths[1], source_hash=a['Hash'])
        pieces.append(dict(transfer(a, actor), actor=actor, source_hash=a['Hash']))
    # Both lanterns are scenery. Keep the two burning torches out in the courtyard.
    outside, inside = (parts[key] for key in LAMPS)
    stock = {a['Hash']: a for a in fixed['Actors']}
    mattress = stock[BED]

    def prop(actor, donor, path, shape=None):
        data, report = api.static_props.make(actor, donor['Gyaml'], shape, tables, resource, raw, api,
                                              instance_headroom=131072)
        maps.update(data)
        assets[actor] = dict(report, source_scene=path, source_hash=donor['Hash'])
        return dict(transfer(donor, actor), source_hash=donor['Hash'])

    if outside['Gyaml'] != inside['Gyaml']:
        raise ValueError('Expected matching lanterns at the shelter')
    interior = prop(TAG + '_Lantern', inside, paths[1])
    lamps = [dict(transfer(outside, TAG + '_Lantern'), source_hash=outside['Hash']), interior]
    bed = prop(TAG + '_Bed', mattress, paths[0], mattress['Gyaml'] + '__Physical')
    model = next(a for a in tables[api.fmt.ACTORINFO] if a['__RowId'] == TAG + '_Bed')
    bounds = api.market_groups.bounds(model, bed['rotation'], bed['scale'], bed['position'], api)
    light = quest.bed_glow
    glow = light.place_glow(static, bounds, *ids, api)
    add_presence(static, light.TENT_MODULE, [(light.BINDING, glow)], ids[0], maps, resource, api)
    # A single Check target owns the whole interaction, including Link's
    # one-line reply. Never run ActorLogicBed or request the sleep event.
    check = quest.TENT_BED
    maps.update(pond_playarea.door_pack(check, tables, resource, raw, api, dict(calc=60., display=50., load=85.),
                                        check=True, invisible=True,
                                        talk_area=((-1.65, -1., -.9), (1.65, 1., 1.35))))
    pos = api.local_offset(bed['position'], bed['rotation'], [0., .7, .65])
    prompt = place(static, check, TAG + '/BedCheck', pos, bed['rotation'], [1.] * 3, *ids, api)
    spawn, = (a for a in fixed['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == 'ReturnFromDreamWorld')
    wake = place_start(starts, spawn['Name'], TAG + '/Wake', static, dynamic, *relocate(spawn), api, template=spawn)
    # Leave the rescue beside the bed. On the castle return, give the
    # follow camera room inside the rear wall, past the central furniture.
    x, y, z = center
    castle = place_start(starts, CASTLE_START, TAG + '/CastleReturn', static, dynamic,
                         [x, y + .05, z + 3.75], [0.] * 3, api, template=spawn)
    return dict(center=center, assets=assets, pieces=pieces, lamps=lamps, bed=bed['hash'], check=prompt['hash'],
                bed_glow=dict(glow, logic=light.TENT_MODULE),
                wake=wake, castle_return=castle, bed_source=paths[0], bed_source_hash=BED)


def courtyard(config, pot, landing, desert, static, dynamic, ids, maps, tables, resource, raw, scene_path, api):
    import bridge_blueprint as bridges
    import mansion_garden as garden

    x, y, front = landing['front']
    models = {r['__RowId']: r for r in tables[api.fmt.ACTORINFO]}
    # The stock shaft reaches from Z -79.13 to -87.83. Bury all four
    # panels in sand, overlapping at the corners and under the stair head.
    panels = []
    near, far, side = front + .05, front - 10.1, 6.85
    for label, center, width, angle in (
        ('Front', [x, near], 2 * side + 1.65, math.pi),
        ('Back', [x, far], 2 * side + 1.65, 0.),
        ('Left', [x - side, (near + far) / 2], near - far + 1.65, math.pi / 2),
        ('Right', [x + side, (near + far) / 2], near - far + 1.65, -math.pi / 2),
    ):
        panels.append(terrace.panel(static, models[terrace.SCREEN], 'Shelter' + label, center,
                                    y - 6.6, width, 6.03, angle, *ids, api))

    # Restore the tablet dais over its existing baked treads. Adding a
    # second physical copy would duplicate the collision under the gold tile.
    dais, = (a for a in desert['Actors'] if a['Hash'] == 2706870077164187371
             and a['Gyaml'] == 'Land_Desert_tabletStepFloor_A_01')
    name = TAG + '_Steps'
    files, donor = api.static_props.make(name, dais['Gyaml'], None, tables, resource, raw, api,
                                         instance_headroom=65536)
    maps.update(files)
    steps = place(static, name, name, dais['Translate'], [0.] * 3, [1.] * 3, *ids, api)
    steps.update(donor, source_hash=dais['Hash'], source_scene=landing['source_scene'])
    top = dais['Translate'][1] + models[dais['Gyaml']]['ModelAabbMax']['Y']
    chest = bridges.place_chest(bridges.KEY_CHEST, [x, top, -85.18, 0.], static, ids, maps, tables,
                                 resource, raw, api)
    torches = [terrace.sea_torch(static, TAG + '/Torch' + str(sign),
                                 [x + sign * 4.12, y - terrace.TORCH_SINK, front - 1.32], 1., ids, api)
               for sign in (-1, 1)]
    # Use the same private Check actor previously prepared by the garden.
    turn, scale = [0.] * 3, [pot['scale']] * 3
    pos = api.static_props.fit(models[pot['source_actor']], config['reset_pot_xz'], y, turn, scale, api)
    reset = place(dynamic, garden.RESET_POT, TAG + '/Replay', pos, turn, scale, *ids, api)
    reset.update(pot, actor=garden.RESET_POT, event=talk.event_name(garden.RESET_POT), scale=scale)

    # Keep one loose pile on the left. The front lamp went to Outset Islet.
    path = scene_path('HountedWasteland_Adult', 'Static')
    stock = {a['Hash']: a for a in api.byml.loads(raw(path))['Actors']}
    baggage = []
    for key, offset, z, yaw in (
        (5892304212581515948, -7.65, -85.8, .45),
        (15252764118181787373, -6.68, -85.31, .2),
        (3874834076148202626, -8.37, -86.67, -.83),
        (10111529850573941795, -7.10, -87.10, .18),
    ):
        source = stock[key]['Gyaml']
        if not source.startswith('Land_Desert_MerchantBaggage_A_'):
            raise ValueError('Unexpected carpet seller prop')
        name = TAG + '_Baggage' + source[-2:]
        files, donor = api.static_props.make(name, source, source + '__Physical', tables, resource, raw, api,
                                             instance_headroom=65536)
        maps.update(files)
        item = place(static, name, name, [x + offset, y, z], [0., yaw, 0.], [1.] * 3, *ids, api)
        baggage.append(dict(item, **donor, source_hash=key, source_scene=path))
    return dict(walls=panels, dais=steps, key_chest=chest, torches=torches, reset_pot=reset, baggage=baggage)


def add(config, pot, desert, static, dynamic, starts, template, maps, tables, resource, raw, scene_path, api, *, sea_level):
    import kakariko_zelda as guide
    import community_hall as hall

    ids = identity((static, dynamic))
    landing = platform(config, desert, static, ids, maps, tables, resource, raw, scene_path, api, sea_level)
    x, y, z = landing['front']
    center = [x, y + .05, z - config['tent_setback_m']]
    court = courtyard(config, pot, landing, desert, static, dynamic, ids, maps, tables, resource, raw, scene_path, api)
    tent = furnish(center, static, ids, starts, dynamic, maps, tables, resource, raw, scene_path, api)
    tent['shade'] = add_shade(center, static, ids, maps, resource, api)
    # Follow the valley's 9.5 x 11.5 m indoor footprint, not the ropes
    # and long awning in the model bounds. Leave the +Z doorway clear.
    tent['camera_walls'] = hall.place_camera_walls(dynamic, {
        'Back': ([-4.95, -.2, -5.95], [4.95, 4.65, -5.64]),
        'West': ([-4.95, -.2, -5.95], [-4.65, 4.65, 5.95]),
        'East': ([4.65, -.2, -5.95], [4.95, 4.65, 5.95]),
        'FrontWest': ([-4.95, -.2, 5.65], [-1.6, 4.65, 5.95]),
        'FrontEast': ([1.6, -.2, 5.65], [4.95, 4.65, 5.95]),
        'Lintel': ([-1.6, 3.4, 5.65], [1.6, 4.65, 5.95]),
    }, *ids, api, scene=TAG, frame=(center, [0.] * 3))
    # Reuse the actual Kakariko outfits and Talk events, with a separate
    # local presence group. Leave the stairs and the tent opening clear.
    path = guide.SHELTER_MODULE
    maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
    resource.need(path, len(maps[path]) + 65536)
    speakers = {}
    refs = []
    if math.dist(PORCH, [x + 3., y, z - 1.8]) > .001:
        raise ValueError('The outdoor speakers must line up with the tent entrance')
    for actor in (guide.SHEIK, guide.LINK, guide.ACTOR):
        item = place(static, actor, TAG + '/' + actor, [x + 3., y, z - 1.8], [0., PORCH_YAW, 0.],
                     [1.] * 3, *ids, api)
        static['Actors'][-1]['Name'] = actor
        speakers[actor] = item
        refs.append(dict(Id=actor, Path=actor, Reference=api.byml.U64(item['hash'])))
    # Leave the saved reunion anchor unchanged. After the seal, move
    # Zelda opposite the replay pot and just ahead of the merchant sacks.
    px, pz = config['reset_pot_xz']
    rest = place(static, guide.ACTOR, TAG + '/' + guide.REST, [2 * x - px, y, pz + 1.8],
                 [0., .9, 0.], [1.] * 3, *ids, api)
    static['Actors'][-1]['Name'] = guide.REST
    speakers[guide.REST] = rest
    refs.append(dict(Id=guide.REST, Path=guide.REST, Reference=api.byml.U64(rest['hash'])))
    import heroes_call
    import sea_refuge
    heroes_call.stage_shelter(static, ids, tent, x, y, z, api)
    sea_refuge.place_visitors(tent, static, ids, maps, tables, resource, raw, api)
    for actor, item in tent['story'].items():
        refs.append(dict(Id=actor, Path=actor, Reference=api.byml.U64(item['hash'])))
    group = api.windmill_elevator.fresh_id(TAG + '/Talk', ids[0])
    static.setdefault('AiGroups', []).append(dict(Hash=group, Logic=work_path(path), References=refs))
    static['AiGroups'].sort(key=lambda g: g['Hash'])

    ax, ay, az = config['arrival']
    yaw = math.atan2(ax - x, az - center[2])
    arrival = place_start(starts, START, TAG + '/Arrival', static, dynamic,
                          [ax, ay, az], [0., yaw, 0.], api, template=template)
    # Preserve the old blue-block start for existing saves. New Song of
    # Time warps share the Lake Hylia entrance in sea_crossings.
    sx, sy, sz = landing['time_block']['top']
    song = place_start(starts, SONG_START, TAG + '/Song', static, dynamic,
                       [sx, sy + .05, sz], [0., math.pi / 2., 0.], api, template=template)
    return dict(landing=landing, courtyard=court, tent=tent, speakers=speakers, group=group, arrival=arrival,
                song_arrival=song)
