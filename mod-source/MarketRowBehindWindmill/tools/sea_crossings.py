"""Walkable landmarks between Lake Hylia, Mirage Sea and Desert Province."""
from functools import lru_cache, partial
import math
from pathlib import Path
import struct

import character_talk as talk
import lake_cliff_bridge
import nowhere_terrace as terrace
import pedestal_quest as quest
import pond_round
import sky_course
import lake_cucco_companion as cucco
import waystone_travel as travel

RING = 'MirageSea_ToDunes'
BEACH = 'DesertProvince_ToMirageSea'
# Keep the shipped event key so existing installs replace this flow in place.
BRIDGE = 'MirageSea_ToGerudoValley'
LAKE_START = 'FromMirageSea'
FROM_LAKE = 'LakeArch'
LAKE_ARCHES = tuple((-117.8 + 1.2 * i, 170. + 12. * i) for i in range(5))
RIDGE = 'PalmRidge'
# Each approach has a player sensor and a short run through the landmark.
# The sea routes use dry sand above the water plane, away from Lantern Run.
# (sensor base, extents, run target) in world metres.
PASSAGES = {
    RING: ([17.6, 108., -181.], [4.1, 12., 2.8], [15., 109.63, -190.]),
    BEACH: ([353., 95., -26.], [2.4, 6., 3.8], [361., 96.95, -26.]),
    BRIDGE: ([-113.2, 108., 216.], [3.4, 13., 2.8], [-112.75, 110., 220.5]),
}
# Beyond the northern crest and the southern saddle, respectively.
VISTAS = {RING: (-79., -311.), BRIDGE: (-109.8, 250.)}
# The second opening on each trail is the crossing. Beyond it, shorten
# both the spacing and the scale. Follow the ridges above the sand.
TRAILS = {
    RING: ((25.5, -169.), (16.5, -183.), (12., -201.), (7., -218.), (-1., -233.),
           (-10., -248.), (-19., -263.), (-29., -277.), (-40., -289.), (-51., -299.),
           (-60., -305.), (-67., -308.), (-73., -309.5)),
    BEACH: ((340., -26.), (356., -26.), (370., -26.), (382., -28.), (392., -31.),
            (400., -35.), (407., -39.), (413., -43.), (418., -47.)),
}
GATE_SIZES = (1.5, 1.32, 1.13, .96, .81, .67, .54, .41, .29, .24, .20, .17, .14)
# Show both faces of the asymmetric stonework in a fixed, irregular order.
# Indices start at the nearest arch on each approach.
REVERSED_ARCHES = {RING: {1, 2, 5, 8, 9, 11}, BEACH: {0, 3, 4, 7}, BRIDGE: {0, 3}}
GUARD_RADIUS = {RING: 17.5, BRIDGE: 28.}
GROVE_LENGTH = 52.
LOGIC = {event: f'Logic/{event}.logic.module.ainb' for event in PASSAGES}
FINGERPOST = 'MirageSea_TrailSign'
KEEL = 'MirageSea_Skiff'
POST = 'MirageSea_HookPost'
TARGET = 'MirageSea_HookTarget'
HOOK_RADII = dict(calc=110., display=210., load=270.)
ISLET = 'MirageSea_HookIslet'
ISLET_BASE = 'MirageSea_HookIsletBase'
# Only the exposed landing needs the longer sightline. Keep physics
# activation unchanged and stream the rock before it comes into view.
ISLET_RADII = dict(HOOK_RADII, display=HOOK_RADII['display'] * 1.5, load=HOOK_RADII['load'] * 1.5)
# Two crossings, with a walk over the western palm ridge between them.
# Both ends of the long crossing are dry. Measure the seven intervals
# on the centre line before adding the alternating sideways offset.
HOOK_OFFSET = 2.5
ISLET_SCALE = .30
ISLET_DEPTH = 25.79 * ISLET_SCALE
LANDING_HALF_WIDTH = 3.2
RIDGE_XZ = (-99.4, 26.75)
BEAN_BEACH = (-110., 145.75)
LONGSHOT_LEGS = (
    ((-2., -54.), ((-17., -44.), (-32., -35.), (-47., -26.), (-62., -18.))),
    (RIDGE_XZ, tuple(tuple(a + (b - a) * i / 7 for a, b in zip(RIDGE_XZ, BEAN_BEACH)) for i in range(1, 8))),
)
FLOCK = 'EnvironmentalAnimal_Bird_Swarm_Water'
FLOCK_HASH = 18318738326855244943
# Both circles fit inside the cove even at their farthest resting points.
RESTS = ((2., -140., 5.5), (-7., -133., 5.5))
PLINTH = 'MirageSea_ShadowPlinth'
PILLAR = 'MirageSea_DistantPillar'
SCENERY = {
    PLINTH: ('ShadowTemple', 'Dynamic', 15559234777379318068, 'Land_ShadowTemple_Floor_C_02'),
    PILLAR: terrace.DONORS[terrace.TOWER],
}
# HyruleField_05 in SignboardWood is the right-pointing "Lake Hylia" post.
SIGNS = {RING: FINGERPOST, BRIDGE: 'MirageSea_LakeSign', BEACH: 'DesertProvince_SeaSign'}
GUIDE = (travel.ADULT, 'Static', 3734365673621498795, 'Obj_GuidePost_A_01',
         'Obj_Kokiri_GuidePost_A_01__Stick_Bottom_01')
DONORS = {
    **dict.fromkeys(SIGNS.values(), GUIDE),
    POST: ('DeathMountainCrater_Adult', 'Dynamic', 2768125135360870370, 'Obj_HookShotTarget_A_03',
           'Obj_HookShotTarget_A_03__Physical'),
    TARGET: ('DeathMountainCrater_Adult', 'Dynamic', 13542924634949659798, 'Obj_HookShotTarget_A_01',
             'Obj_HookShotTarget_A_01__Physical'),
    **dict.fromkeys((ISLET, ISLET_BASE), (travel.ADULT, 'Dynamic', lake_cliff_bridge.JUNCTION,
                                          'Land_LakeHrl_Island_F_01', 'Land_LakeHrl_Island_F_01__Physical')),
    KEEL: (travel.ADULT, 'Dynamic', 6417215892983515617, 'Land_LakeHrl_FarmBoat_A_01',
           'Land_LakeHrl_FarmBoat_A_01__Physical'),
}

LAKE_TREE = 'MirageSea_LakeTree'
FIELD_TREE = 'MirageSea_FieldTree'
ROCK = 'MirageSea_BankRock'
GRASS = 'MirageSea_BankGrass'
FOLIAGE_RADII = dict(calc=70., display=120., load=155.)
# Use only the models at this distance. In particular the grass should
# have no cutting, item drops or collision outside the playable boundary.
BANK = {
    LAKE_TREE: (quest.CHILD_VALLEY, 'Dynamic', 16490084555116981141, 'Land_LakeHrl_Tree_B_01'),
    FIELD_TREE: (travel.ADULT, 'Dynamic', 8499228276936035094, 'Land_HrlField_Tree_A_01'),
    ROCK: (travel.ADULT, 'Dynamic', 9516798959278589788, 'Land_HrlField_Rock_C_04'),
    GRASS: (travel.ADULT, 'Static', 1415353695595294309, 'Obj_Plant_Grass_A_01'),
}


def distant_model(name, source, tables, resource, raw, api):
    """Keep these small silhouettes visible across the entire approach."""
    assets, info = api.static_props.make(name, source, None, tables, resource, raw, api,
                                         radii=dict(calc=800., display=900., load=950.), instance_headroom=131072)
    keep_visible(name, assets, resource, raw, api, 6.25 if name == PILLAR else 2.)
    return assets, info


def keep_visible(name, assets, resource, raw, api, scale):
    # Large actor-table radii alone still let the engine skip small scaled
    # meshes. Use the game's explicit no-skip enum for the landmarks and crossing.
    player = api.zstool.Sarc(raw('Pack/Actor/Player_Base.pack.zs'))
    native = api.byml.loads(player.read('Component/LODParam/Player.engine__component__LODParam.bgyml'))
    keys = ('EnableCalcSkip', 'EnableDrawSkip')
    lod = {k: native[k] for k in keys}
    lod.update({'$parent': 'Work/Component/LODParam/Default.engine__component__LODParam.gyml',
                'ActorRadiusScale': scale})
    path, = assets
    base = api.zstool.Sarc(assets[path])
    files = {k: base.read(k) for k in base.names()}
    key = api.fmt.actor_path(name)
    actor = api.byml.loads(files[key])
    private = f'Component/LODParam/{name}.engine__component__LODParam.bgyml'
    actor['Components']['LODRef'] = '?' + private
    files[private] = api.byml.dumps(lod)
    files[key] = api.byml.dumps(actor)
    assets[path] = api.zsmod.sarc_pack(files, like=assets[path])
    resource.need(private, len(files[private]) + 8192)
    resource.need(path, len(assets[path]) + 65536)


def miniature(put, ground, models, api):
    cx, cz = VISTAS[RING]
    heights = [ground(cx + dx, cz + dz) for dx in range(-3, 4) for dz in range(-3, 4)]
    top, bottom = max(heights) + 2.65, min(heights) - .25
    # Cap and four outward-facing sides. The Shadow Temple slab's pivot
    # is on a corner, so fit each surface by its transformed bounds.
    model = models[PLINTH]
    width, thickness, depth = [model['ModelAabbMax'][k] - model['ModelAabbMin'][k] for k in 'XYZ']
    span = 5.75
    scale = [span / width, 1., span / depth]
    cap = api.static_props.fit(model, [cx, cz], top - thickness, [0.] * 3, scale, api)
    put(RING, PLINTH, cap, [0.] * 3, scale)
    for i in range(4):
        angle = math.pi / 2 * i
        reach = .5 * (span - thickness)
        center = [cx + reach * math.sin(angle), cz + reach * math.cos(angle)]
        turn = [math.pi / 2, angle, 0.]
        scale = [span / width, 1., (top - bottom - .04) / depth]
        put(RING, PLINTH, api.static_props.fit(model, center, bottom, turn, scale, api), turn, scale)
    for i in range(12):
        theta = math.tau * i / 12
        center = [cx + 1.85 * math.sin(theta), cz + 1.85 * math.cos(theta)]
        turn, scale = [0., theta, 0.], [.16] * 3
        pos = api.static_props.fit(models[PILLAR], center, top - 1.14, turn, scale, api)
        put(RING, PILLAR, pos, turn, scale)


def plant_banks(stand, ground, level):
    x, z = VISTAS[BRIDGE]
    trunks = []

    def tree(actor, px, pz, yaw, scale, bury):
        trunks.append((px, pz))
        stand(BRIDGE, actor, px, pz, yaw, scale, bury)

    # Facing south, left is east (+X). Step the additional banks back
    # along the shoreline and alternate their silhouettes across the slope.
    for i, (offset, depth) in enumerate(((0., 0.), (26., -2.), (GROVE_LENGTH, -5.))):
        def plant(event, actor, px, pz, yaw, scale, bury):
            if i:
                dx = px - x
                px = x + offset + (-dx if i == 1 else dx) + .65 * math.sin(pz)
                pz += depth + 1.4 * math.cos(.53 * dx + i)
                yaw += i * .81
            if actor in (FIELD_TREE, LAKE_TREE):
                tree(actor, px, pz, yaw, scale, bury)
            else:
                stand(event, actor, px, pz, yaw, scale, bury)
        plant_bank(plant, x, z)

    # Stagger the new rows from the near slopes around both ends of
    # the cove. Keep the view down the arch axis and stop at the water.
    for row in range(9):
        for i in range(24):
            phase = row * 2.4 + i * 1.7
            dx = -24. + 4.3 * i + 2.15 * (row % 2) + .8 * math.sin(phase)
            dz = -16. + 4.4 * row + 4. * math.cos(.09 * dx) + math.sin(phase * 2.)
            px, pz = x + dx, z + dz
            edge = max(0., -dx, dx - GROVE_LENGTH)
            # The ridge hides trunks east of X -37 from the approach.
            if px > -37. or abs(dx) < 4.5 or math.hypot(edge, dz) > GUARD_RADIUS[BRIDGE] - 1.:
                continue
            if ground(px, pz) < level + .25 or any(math.hypot(px - a, pz - b) < 3.35 for a, b in trunks):
                continue
            size = .51 + .095 * math.cos(phase * 1.5)
            tree(FIELD_TREE if (row + i) % 3 else LAKE_TREE, px, pz,
                 phase % math.tau, [size] * 3, size * 1.65)


def plant_bank(stand, x, z):
    # PassageTrees includes roots meant to hang from the forest ceiling.
    # Give the rear row individual trunks rooted in the sand instead.
    for i, dx in enumerate((-16., -11., -7., 7., 10., 15.)):
        size = .5 + .055 * (i % 3)
        stand(BRIDGE, FIELD_TREE, x + dx, z + 10. + 1.6 * math.cos(i * 2.),
              i * 1.7, [size] * 3, size * 1.65)
    # Two irregular banks curve inward behind the crossing. Set each
    # trunk separately on the sand, especially along the steeper west bank.
    for i, (dx, dz, size) in enumerate((
            (-13., -6., .49), (-10., -4., .57), (-14., -1., .50), (-9., 2., .48),
            (-12., 5., .60), (-6.5, 6., .56), (-4., 8., .43), (-5., -.5, .48),
            (12., -5., .54), (9., -2., .48), (15., -.5, .61), (11., 2., .54),
            (14., 5., .51), (8., 5., .58), (4.5, 7.5, .44), (5.5, 1.5, .52))):
        tree = FIELD_TREE if i % 3 == 1 else LAKE_TREE
        stand(BRIDGE, tree, x + dx, z + dz, (2.4 * i) % math.tau, [size] * 3, size * 1.65)
    for i, (dx, dz) in enumerate(((-11., -6.), (-7., -3.), (-9., 1.), (-4., 5.), (-4.2, -2.),
                                  (6.8, -3.), (11., -6.), (9., 2.), (5., 5.), (4.1, -.5))):
        scale = .42 + .08 * (i % 3)
        stand(BRIDGE, ROCK, x + dx, z + dz, i * .79, [scale] * 3, 2.8 * scale)
        for j in range(4):
            gx = x + dx + (j - 1.5) * .79
            gz = z + dz - 1.75 - .52 * math.sin(i + j * 2.3)
            stand(BRIDGE, GRASS, gx, gz, j + i * .32, [1.1, .84 + .12 * (j % 3), 1.1], .1)


def configure(chart, *, event):
    from evfl.util import make_index
    import flooded_wasteland as sea
    from light_temple import wait

    chart.events.clear()
    graph = travel.EventGraph(chart)
    if event == BRIDGE:
        def lake(age, area):
            return pond_round.change_scene(graph, 'Return' + age, area, LAKE_START,
                                           boot=talk.event_name(sea.ARRIVE), fade_out=False)
        trip = travel.select_era(graph, 'ReturnEra', lake('Child', travel.CHILD),
                                 lake('Adult', travel.ADULT))
    elif event == RING:
        trip = sea.morning_trip(graph, 'ThroughRing', sea.NOWHERE, sea.DUNE_START)
    else:
        trip = sea.morning_trip(graph, 'ThroughPalms', sea.AREA, RIDGE)
    fade = graph.action('CrossFade', 'UISystemActor', 'EventEventFadeOut',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1}, trip)
    # Fade during the stride. Never wait for pathfinding to finish on a
    # sloping approach, or for a mounted rider to reach a precise point.
    run = graph.action('CrossThreshold', 'Player_Event', 'EventPlayerMove', {
        'WorldPos': PASSAGES[event][2], 'MoveSpeed': 4.8, 'DecSpeedDistance': .3, 'IsSheathed': True,
        'ApplySlowMove': False, 'IsContinueMoveAnimeAfterFinish': False, 'IsWaitEnd': False,
    }, wait(graph, 'RunIntoDistance', 24, fade))
    chart.entry_points[0].main_event = make_index(run)
    chart.actors.pop(0)


def compile_assets(romfs, destination):
    import fortress_visit
    import kings_second_helping_dreams as sensors

    for event, path in LOGIC.items():
        talk.compile_assets(event, destination, talk.message_file(event), ('Unused',),
                            configure=partial(configure, event=event))
        logic = sensors.map_logic(romfs, path)
        hit = sensors.threshold(logic, 'Approach')
        if event != BEACH:
            idle = logic.gate(logic.flag(sky_course.ACTIVE))[1]
            hit = logic.gate(idle, hit)[0]
        request = logic.node('ActorLogicEventRequestActor', 'Crossing')
        fortress_visit.bind_bool(request, 'EventRequestTrigger', hit)
        logic.write(destination / Path(path).name)


def hook_route(shore, ids, ground, level, api):
    """Stagger the landings on either side of each leg and face the targets back toward its centre."""
    import castle_floor
    from lake_details import place

    legs = []
    for (sx, sz), path in LONGSHOT_LEGS:
        start = [sx, ground(sx, sz), sz]
        if start[1] <= level:
            raise ValueError('Longshot crossing must start on dry land')
        previous = start
        stops = []
        last_x, last_z = sx, sz
        for index, (cx, cz) in enumerate(path):
            # Use the original segment for the normal so the offsets never accumulate.
            dx, dz = cx - last_x, cz - last_z
            last_x, last_z = cx, cz
            side = (HOOK_OFFSET if index % 2 == 0 else -HOOK_OFFSET) / math.hypot(dx, dz)
            x, z = cx - dz * side, cz + dx * side
            i = f'{len(legs)}/{len(stops)}'
            bed = ground(x, z)
            y = bed
            islet = foot = support = None
            if bed < level:
                y = level + 1.1 + .2 * math.sin(z)
                yaw = z % math.tau
                islet = place(shore, ISLET, f'{ISLET}/{i}', [x, y, z], [0., yaw, 0.],
                              [ISLET_SCALE] * 3, *ids, api)
                # Back the junction rock's socket and both landing lanes with
                # an independent fixed stone box, just beneath the flat top.
                w = LANDING_HALF_WIDTH
                support = castle_floor.slab(shore, f'{ISLET}/{i}', (x - w, x + w), (z - w, z + w),
                                            y - .02, *ids, api, thickness=.45)
                if y - ISLET_DEPTH >= bed:
                    # Keep the seabed copy inverted. Oppose the uneven lips
                    # around world Y and nest the two shells by 2.7 m.
                    bottom = y - ISLET_DEPTH - 21. * ISLET_SCALE + 2.7
                    foot = place(shore, ISLET_BASE, f'{ISLET}/{i}/Foot', [x, bottom, z],
                                 [math.pi, math.remainder(yaw + math.pi, math.tau), 0.],
                                 [ISLET_SCALE] * 3, *ids, api)
            facing = math.atan2(cx - x, cz - z)
            post = place(shore, POST, f'{POST}/{i}', [x, y - .12, z], [0., facing, 0.], [1.] * 3, *ids, api)
            # The crater uses a separate bullseye in the empty socket. Keep
            # its original 315 mm forward offset and hookable metal box.
            pos = [x + .315 * math.sin(facing), y - .12 + 2.043663, z + .315 * math.cos(facing)]
            target = place(shore, TARGET, f'{TARGET}/{i}', pos, [0., facing, 0.], [1.] * 3, *ids, api)
            landing = [x, y, z]
            shots = [(previous, pos)]
            if stops:
                shots.append((landing, stops[-1]['target']['position']))
            for origin, aim in shots:
                if math.dist([origin[0], origin[1] + 1., origin[2]], aim) >= 20.:
                    raise ValueError(f'Longshot cannot reach Mirage Sea post {i}')
            stops.append(dict(landing=landing, ground=bed, post=post, target=target,
                              islet=islet, foot=foot, support=support))
            previous = landing
        legs.append(dict(start=start, stops=stops))
    return legs


def sand_height(raw):
    """Return the height sampler shared by both crossings and the sea village."""
    import flooded_wasteland as sea

    grid = sea.collision_grid(sea.STOCK)

    @lru_cache(maxsize=3)
    def tile(index):
        data = raw(grid[index])
        return data, struct.unpack_from('<I', data, 0x2c)[0]

    def ground(x, z):
        # Both maps retain the stock 8 x 8 grid of 250 m sand tiles.
        data, offset = tile((math.floor(x / 250) + 4) * 8 + math.floor(z / 250) + 4)
        ix, iz = (math.floor((q % 250) * 1024 / 250) for q in (x, z))
        sample, = struct.unpack_from('<h', data, offset + 8 * (1024 * iz + ix))
        return sample * 800 / 65536

    return ground


def add(shore, shore_dynamic, starts, template, maps, tables, resource, raw, scene_path, api, ground):
    import flooded_wasteland as sea
    from farore_well import identity, place_start
    from fortress_visit import clone_placement
    from lake_details import place
    from pond_zora import add_presence

    dry_paths = [scene_path(sea.NOWHERE, layer) for layer in ('Static', 'Dynamic')]
    dunes, dunes_dynamic = [api.byml.loads(maps[path]) for path in dry_paths]
    sources = {}
    for actor, (area, layer, key, name, shape) in DONORS.items():
        path = scene_path(area, layer)
        donor, = (a for a in api.byml.loads(raw(path))['Actors'] if a['Hash'] == key)
        if donor['Gyaml'] != name:
            raise ValueError(f'Unexpected landmark in {path}')
        if actor in SIGNS.values():
            maps[f'Pack/Actor/{actor}.pack.zs'], info, _ = cucco.check_prop(
                actor, name, path, key, 2.1, tables, resource, raw, api, shape_name=shape)
        else:
            crossing = actor in (POST, TARGET, ISLET, ISLET_BASE)
            radii = HOOK_RADII if crossing else terrace.RADII
            if actor == ISLET:
                radii = ISLET_RADII
            assets, info = api.static_props.make(actor, name, shape, tables, resource, raw, api,
                                                radii=radii, instance_headroom=131072)
            if crossing:
                keep_visible(actor, assets, resource, raw, api, 4. if actor in (ISLET, ISLET_BASE) else 2.)
            maps.update(assets)
        sources[actor] = dict(info, source_scene=path, source_hash=key)
    for actor, (area, layer, key, name) in (BANK | SCENERY).items():
        path = scene_path(area, layer)
        if not any(a['Hash'] == key and a['Gyaml'] == name for a in api.byml.loads(raw(path))['Actors']):
            raise ValueError(f'Unexpected shoreline scenery in {path}')
        if actor in SCENERY:
            assets, info = distant_model(actor, name, tables, resource, raw, api)
        else:
            # Keep the skyline at long range. Only the ground cover needs local updates.
            assets, info = api.static_props.make(
                actor, name, None, tables, resource, raw, api,
                radii=FOLIAGE_RADII if actor == GRASS else terrace.RADII,
                instance_headroom=65536 if actor == GRASS else 131072)
        maps.update(assets)
        sources[actor] = dict(info, source_scene=path, source_hash=key)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    # Return under the first gate, looking down the slope toward the sea.
    ax, az = TRAILS[RING][0]
    start = [ax, ground(ax, az) + .09, az]
    arrival = place_start(starts[sea.AREA], RIDGE, RIDGE, shore, shore_dynamic,
                          start, [0.] * 3, api, template=template)
    # Step out just inside the second arch looking past the bean to the
    # open sea. Preserve the original WestShore marker for existing saves.
    ax, az = LAKE_ARCHES[1]
    ax, az = ax - .12, az - 1.2
    lake_entry = place_start(starts[sea.AREA], FROM_LAKE, FROM_LAKE, shore, shore_dynamic,
                             [ax, ground(ax, az) + .09, az], [0., math.radians(160.), 0.], api, template=template)
    sea_ids = identity((shore, shore_dynamic))
    dune_ids = identity((dunes, dunes_dynamic))
    pieces, crossings = [], {}

    def put(event, actor, pos, rotation, scale):
        scene, ids = (dunes, dune_ids) if event == BEACH else (shore, sea_ids)
        if actor == terrace.TORCH or actor in SIGNS.values():
            # Keep the native flame effects and sign Check prompts active.
            scene = dunes_dynamic if event == BEACH else shore_dynamic
        item = place(scene, actor, f'{event}/Landmark/{len(pieces)}', pos, rotation, scale, *ids, api)
        pieces.append(dict(item, actor=actor, route=event))

    def stand(event, actor, x, z, yaw, scale, bury):
        turn = [0., yaw, 0.]
        pos = api.static_props.fit(models[actor], [x, z], ground(x, z) - bury, turn, scale, api)
        put(event, actor, pos, turn, scale)

    # Aim each row of arches along the run, with both feet in the sand
    # even where the dune slopes sideways. The walk-through gate stays
    # well inside the playable region, separate from the distant model.
    def arch(event, index, x, z, scale, dx, dz):
        yaw = math.atan2(dx, dz) % math.pi
        if index in REVERSED_ARCHES[event]:
            yaw -= math.pi
        side = 2.85 * scale[0]
        foot = min(ground(x + d * math.cos(yaw), z - d * math.sin(yaw)) for d in (-side, side))
        stand(event, terrace.ARCH, x, z, yaw, scale, ground(x, z) - foot + min(.32, .26 * scale[1]))

    for event, path in TRAILS.items():
        for i, ((x, z), size) in enumerate(zip(path, GATE_SIZES[:len(path)], strict=True)):
            # Use the local tangent so the next opening is visible on the bend.
            px, pz = path[max(i - 1, 0)]
            nx, nz = path[min(i + 1, len(path) - 1)]
            arch(event, i, x, z, [size, .92 * size, .88 * size], nx - px, nz - pz)
            if i == len(path) - 1:
                break
            # One pair per gap. Sample each foot independently on the slope.
            dx, dz = nx - x, nz - z
            offset = 2.5 * size / math.hypot(dx, dz)
            # Scale the extra drop with the shrinking arches so even the
            # smallest flame stays clear of the sand.
            depth = (.07 + terrace.TORCH_SINK) * size
            for side in (-offset, offset):
                tx, tz = (x + nx) / 2 + side * dz, (z + nz) / 2 - side * dx
                put(event, terrace.TORCH, [tx, ground(tx, tz) - depth, tz], [0.] * 3, [size] * 3)

    palms = sea.add_palms(dunes, [[357., ground(357., z), z] for z in (-33., -19.)],
                          *dune_ids, raw, scene_path, api, area=sea.NOWHERE)
    stand(RING, KEEL, 13.7, -146.5, -1.12, [1.25] * 3, .78)

    # Keep Lake Hylia's water landing and startle logic on both flocks.
    field = scene_path(travel.ADULT, 'Dynamic')
    stock, = (a for a in api.byml.loads(raw(field))['Actors'] if a['Hash'] == FLOCK_HASH)
    if stock['Gyaml'] != FLOCK or stock['Presence']['FlagName'] != 'HavePlayedEvent.Dm_LakeHrl_0020':
        raise ValueError('Unexpected Lake Hylia water flock')
    water, = (a for a in shore_dynamic['Actors'] if a['Gyaml'] == sea.WATER)
    level = water['Translate'][1]
    flocks = []
    for i, (x, z, radius) in enumerate(RESTS):
        flock = clone_placement(stock, f'{RING}/{FLOCK}/{i}', *sea_ids, api)
        flock.pop('Presence')
        flock['Translate'] = [x, level, z]
        flock['Dynamic'] = dict(stock['Dynamic'], RestingPosMaxRadius=radius)
        shore_dynamic['Actors'].append(flock)
        flocks.append(dict(source_scene=field, source_actor=FLOCK, source_hash=FLOCK_HASH,
                           hash=int(flock['Hash']), position=flock['Translate'], radius=radius))

    miniature(put, ground, models, api)

    # The bean is at the wide opening, the lake arrival at the second.
    for i, width in enumerate((3.75, 2.5, 1.95, 1.48, 1.12)):
        arch(BRIDGE, i, *LAKE_ARCHES[i], [width, 1.84 - .24 * i, 1.4 - .13 * i], 1.2, 12.)

    guards = {}
    for event, (x, z) in VISTAS.items():
        # Round the ends of the woodland guard and run its long sides
        # along both banks. Keep the final approach inside the walkable area.
        radius = GUARD_RADIUS[event]
        length = GROVE_LENGTH if event == BRIDGE else 0.
        outline = [[x + offset + radius * math.cos(math.radians(degrees)),
                    z + radius * math.sin(math.radians(degrees))]
                   for offset, start in ((length, -90), (0., 90))
                   for degrees in range(start, start + (181 if length else 180), 10)]
        guards[event] = sea.sea_boundary(shore_dynamic, outline, *sea_ids, api, label=event)

    # Offset from each approach to the walker's left. The arrow follows
    # local +X and the readable face (+Z) looks across the path.
    for event, x, z in ((RING, 22., -174.5), (BEACH, 338., -26.), (BRIDGE, -116., 188.)):
        tx, _, tz = PASSAGES[event][0]
        dx, dz = tx - x, tz - z
        # The lake arrival is just before this sign, between two wide arches.
        offset = (4.35 if event == BRIDGE else 2.35) / math.hypot(dx, dz)
        stand(event, SIGNS[event], x + offset * dz, z - offset * dx,
              math.atan2(-dz, dx), [1.15] * 3, .11)

    for event, (pos, size, target) in PASSAGES.items():
        scene, (used, srts) = (dunes, dune_ids) if event == BEACH else (shore, sea_ids)
        sensor = place(scene, 'Area', event + '/Approach', pos, [0.] * 3, size, used, srts, api)
        scene['Actors'][-1].pop('Bakeable')
        request = place(scene, 'EventRequestActor', event + '/Crossing', pos, [0.] * 3, [1.] * 3, used, srts, api)
        scene['Actors'][-1].pop('Bakeable')
        scene['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
        add_presence(scene, LOGIC[event], [('Approach', sensor), ('Crossing', request)], used, maps, resource, api)
        crossings[event] = dict(triggers={"Approach": sensor}, request=request, run_to=target, logic=LOGIC[event])
    plant_banks(stand, ground, level)
    legs = hook_route(shore, sea_ids, ground, level, api)
    for path, scene in zip(dry_paths, (dunes, dunes_dynamic)):
        maps[path] = api.byml.dumps(scene)
    return dict(passages=crossings, landmarks=pieces, guards=guards, sources=sources,
                palms=palms, hook_route=legs, ridge_start=arrival, lake_entry=lake_entry, flocks=flocks)
