"""Walkable landmarks between Lake Hylia, Mirage Sea and Desert Province."""
from functools import lru_cache, partial
import math
from pathlib import Path
import random
import struct

import character_talk as talk
import lake_cliff_bridge
import stone_passage as stone
import nowhere_terrace as terrace
import pedestal_quest as quest
import pond_round
import sky_course
import lake_cucco_companion as cucco
import waystone_travel as travel

RING = 'MirageSea_ToDunes'
BEACH = 'DesertProvince_ToMirageSea'
PASS = 'DesertProvince_ToWasteland'
PASS_START = 'FromDesertProvince'
CARPETS_OPEN = 'DesertProvince_CarpetsUnlocked'
CARPET_START = 'FromMirageDesert'
TO_PROVINCE = 'MirageDesert_ReturnCarpet'
TO_DESERT = 'DesertProvince_PassCarpet'
CARPETS = (TO_PROVINCE, TO_DESERT)
CARPET_SCALES = {TO_PROVINCE: .4, TO_DESERT: 1.}
WASTELANDS = ('HountedWasteland_Child', 'HountedWasteland_Adult')
PROVINCE_ROUTES = (BEACH, PASS)
# Keep the shipped event key so existing installs replace this flow in place.
BRIDGE = 'MirageSea_ToGerudoValley'
LAKE_START = 'FromMirageSea'
FROM_LAKE = 'LakeArch'
# Leave the downhill view clear. The last pair frame the strip of dry
# sand between the two tree lines, just before the water at Z ~260.
ARCH_HEIGHT = 1.22
LAKE_ARCHES = tuple((-117.8 + (z - 170.) / 10., z) for z in (182., 194., 206., 244., 255.))
RIDGE = 'PalmRidge'
# Each approach has a player sensor and a short run through the landmark.
# The sea routes use dry sand above the water plane, away from Lantern Run.
# (sensor base, extents, run target) in world metres.
PASSAGES = {
    # Start just in front of the second opening and overlap the outer
    # wall. A player approaching from either flank also meets the sensor.
    RING: ([11.5, 107., -182.], [6.5, 10.25, 7.], [9., 114., -181.]),
    BEACH: ([12., 93., 306.], [10., 5.75, 11.], [12., 105.3, 311.]),
    # Start the stride 4 m sooner, keep the far edge at the barrier
    # and aim at the sand 2.3 m inside it, even if the fade runs late.
    BRIDGE: ([-113.5, 108., 211.], [3.4, 5.5, 4.8], [-113.45, 114.0, 213.5]),
    # North rim, looking straight at the distant fortress.
    PASS: ([345., 87., -363.], [25., 27., 25.], [353., 97.46, -373.]),
}
# Beyond the northern crest and the southern saddle, respectively.
VISTAS = {RING: (-79., -311.), BRIDGE: (-109.8, 250.)}
# The second opening on each trail is the crossing. Beyond it, shorten
# both the spacing and the scale. Bend left through the dry hollow.
TRAILS = {
    RING: ((25.5, -169.), (13., -179.), (6., -196.), (0., -213.), (-6.5, -229.),
           (-13., -243.), (-24., -256.), (-37., -267.), (-49., -277.), (-62., -285.),
           (-71., -293.), (-75., -300.), (-77., -305.)),
    # Looking south, the left shoulder runs east around the dune.
    # Leave the walk-through opening and its return sensor in place.
    BEACH: ((10., 289.), (12., 304.), (16., 322.), (21., 328.), (26., 332.),
            (30., 336.), (32., 341.), (33., 346.), (33., 351.), (32., 356.), (32., 361.),
            # Beyond the last torches, curl back west up the far side of
            # the hollow. The final opening slips behind the sand ridge.
            (30.4, 365.3), (27.7, 368.4), (24.7, 370.5), (21.5, 371.5),
            (18.6, 371.6), (16., 371.1), (13.7, 370.2), (11.8, 369.1)),
}
LIT_GATES = {RING: len(TRAILS[RING]), BEACH: 11}
GATE_SIZES = (1.5, 1.32, 1.13, .96, .81, .67, .54, .41, .29, .24, .20, .17, .14,
              .125, .11, .096, .083, .071, .06)
# Show both faces of the asymmetric stonework in a fixed, irregular order.
# Indices start at the nearest arch on each approach.
REVERSED_ARCHES = {RING: {1, 2, 5, 8, 9, 11}, BEACH: {0, 3, 4, 7, 11, 14, 15, 17}, BRIDGE: {0, 3}}
GUARD_RADIUS = {RING: 17.5, BRIDGE: 28.}
GROVE_LENGTH = 52.
LOGIC = {event: f'Logic/{event}.logic.module.ainb' for event in PASSAGES}
FINGERPOST = 'MirageSea_TrailSign'
KEEL = 'MirageSea_Skiff'
POST = 'MirageSea_HookPost'
TARGET = 'MirageSea_HookTarget'
# Give the upper rocks and posts longer sight lines. Keep the same
# preloading margin and leave nearby physics and target ranges alone.
HOOK_RADII = dict(calc=68., display=86., load=105.)
POST_RADII = dict(HOOK_RADII, display=186., load=205.)
ISLET_RADII = dict(HOOK_RADII, display=286., load=305.)
ISLET = 'MirageSea_HookIslet'
ISLET_BASE = 'MirageSea_HookIsletBase'
# Two crossings, with a walk over the western palm ridge between them.
# Both ends of the long crossing are dry. Measure the seven intervals
# on the centre line before adding the alternating sideways offset.
HOOK_OFFSET = 2.5
ISLET_SCALE = .30
ISLET_DEPTH = 25.79 * ISLET_SCALE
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
PLINTH = terrace.SHADOW
PILLAR = 'MirageSea_DistantPillar'
SHORE_ROCK = 'Land_DesertColossus_Rock_A_01'
SHORE_ROCK_DONOR = ('HountedWasteland_Adult', 'Dynamic', 10809191797849258513, SHORE_ROCK)
MESA = 'DesertProvince_Mesa'
FORTRESS = 'DesertProvince_FortressBackdrop'
POINT_PATH = 'System/GameGraphics/LocationalLightPointSetting/{}.game__gfx__LocationalLightPointSetting.bgyml'
FORTRESS_LIGHT = POINT_PATH.format(FORTRESS)
MOUNTAIN = 'MirageSea_FarMountain'
BACKGROUND = 'Land_GerudoValley_Background_F_01'
SCENERY = {
    PLINTH: terrace.SHADOW_SOURCE,
    PILLAR: terrace.DONORS[terrace.TOWER],
    FORTRESS: ('HountedWasteland_Adult', 'Static', 2008683064666520724, 'Land_Desert_GerudoWall_A_01'),
    MESA: ('HountedWasteland_Adult', 'Dynamic', 11841817769268444115, 'Land_GerudoValley_Landscape_Cliff_I_04'),
    MOUNTAIN: (travel.ADULT, 'Dynamic', 2360555775373883650, 'Land_HrlField_MiddleMountain_A_01'),
}
# HyruleField_05 in SignboardWood is the right-pointing "Lake Hylia" post.
SIGNS = {RING: FINGERPOST, BRIDGE: 'MirageSea_LakeSign', BEACH: 'DesertProvince_SeaSign'}
GUIDE = lake_cliff_bridge.GUIDE
DONORS = {
    **dict.fromkeys(SIGNS.values(), GUIDE),
    POST: ('DeathMountainCrater_Adult', 'Dynamic', 2768125135360870370, 'Obj_HookShotTarget_A_03',
           'Obj_HookShotTarget_A_03__Physical'),
    TARGET: ('DeathMountainCrater_Adult', 'Dynamic', 13542924634949659798, 'Obj_HookShotTarget_A_01',
             'Obj_HookShotTarget_A_01__Physical'),
    ISLET: (travel.ADULT, 'Dynamic', lake_cliff_bridge.JUNCTION,
            'Land_LakeHrl_Island_F_01', 'Land_LakeHrl_Island_F_01__Physical'),
    # Only the long crossing needs an inverted extension down to the seabed.
    # Give every landing one solid rock, even where the two visuals overlap.
    ISLET_BASE: (travel.ADULT, 'Dynamic', lake_cliff_bridge.JUNCTION, 'Land_LakeHrl_Island_F_01', None),
    KEEL: (travel.ADULT, 'Dynamic', 6417215892983515617, 'Land_LakeHrl_FarmBoat_A_01',
           'Land_LakeHrl_FarmBoat_A_01__Physical'),
}

LAKE_TREE = 'MirageSea_LakeTree'
FIELD_TREE = 'MirageSea_FieldTree'
ROCK = 'MirageSea_BankRock'
GRASS = 'MirageSea_BankGrass'
TUFT = 'MirageSea_BankTuft'
FOLIAGE_RADII = dict(calc=45., display=65., load=85.)
# Use only the models at this distance. In particular the grass should
# have no cutting, item drops or collision outside the playable boundary.
BANK = {
    LAKE_TREE: (quest.CHILD_VALLEY, 'Dynamic', 16490084555116981141, 'Land_LakeHrl_Tree_B_01'),
    FIELD_TREE: (travel.ADULT, 'Dynamic', 8499228276936035094, 'Land_HrlField_Tree_A_01'),
    ROCK: (travel.ADULT, 'Dynamic', 9516798959278589788, 'Land_HrlField_Rock_C_04'),
    GRASS: (travel.ADULT, 'Static', 3930871707125668826, 'Obj_Plant_Grass_A_04'),
    TUFT: ('InsideJabuJabuBelly', 'Dynamic', 10684617772506796839, 'Land_InsideJabu_Jabu_Grass_B_05'),
}


def approach_bounds(event, position, size):
    # Unlike a level sill, the sand rises across these crossings. Cover
    # the whole slope up to the boundary while leaving the arch tops free.
    x, y, z = position
    width, height, depth = size
    # The north wall angles away from the second arch. Extend the back of
    # the trigger by 5 m without moving the approach, sign or event actor.
    if event == RING:
        return [x, y, z - 2.5], [width, height, depth + 2.5]
    if event == BEACH:
        return [x, 104., z], size
    if event == BRIDGE:
        return [x, 112.5, z], size
    return position, size


def distant_model(name, source, tables, resource, raw, api):
    """Keep the landmarks in view without the donors' baked collision or short draw range."""
    background = None
    radii = dict(calc=800., display=900., load=950.)
    if name in (MESA, MOUNTAIN, FORTRESS):
        # Borrow the skyline's range, but keep the same independent actors
        # as the arches. The passive backdrop uses single pre-actor rendering.
        background = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == BACKGROUND)
        radii = dict(calc=3000., display=background['DisplayRadius'], load=background['LoadRadius'])
    assets, info = api.static_props.make(name, source, None, tables, resource, raw, api,
                                         radii=radii, instance_headroom=131072)
    if background:
        model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)
        model['ApplyScaleType'] = 'Ignore'
    radius_scale = 6.25 if name == PILLAR else 2.
    keep_visible(name, assets, resource, raw, api, radius_scale, background=background)
    return assets, info


def keep_visible(name, assets, resource, raw, api, scale, *, background=None):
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
    if background:
        source = background['__RowId']
        pack = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
        components = api.byml.loads(pack.read(api.fmt.actor_path(source)))['Components']
        actor['Components']['GameLifeConditionRef'] = components['GameLifeConditionRef']
    private = f'Component/LODParam/{name}.engine__component__LODParam.bgyml'
    actor['Components']['LODRef'] = '?' + private
    files[private] = api.byml.dumps(lod)
    files[key] = api.byml.dumps(actor)
    assets[path] = api.zsmod.sarc_pack(files, like=assets[path])
    if background:
        resource.need(key, resource.get(key) + len(files[key]) - len(base.read(key)))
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


def clockwise(position, *, shift=0.):
    """Turn the former west and north horizons into the north and east rows."""
    x, y, z = position
    return [shift-z, y, x]


# Keep the distant rock cluster left of the last bend beyond the pass.
SEA_SHIFT = -11.


def rock_rotation(piece, api, turn=0.):
    # Turn around world Y after tilting the stone, preserving its lean.
    pitch, roll = map(math.radians, piece['tilt_xz_deg'])
    yaw = math.radians(piece['yaw_deg']) + turn
    return api.matrix_euler(api.matmul(api.euler_matrix([0., yaw, 0.]), api.euler_matrix([pitch, 0., roll])))


def fortress_shelf(dunes, fortress, ids, api):
    from lake_details import place

    # Carry the original broad, slightly tilted shelf with the gate.
    # Lift the shelf 20 cm relative to the sill to close the daylight gap.
    foot = api.local_offset(fortress['position'], fortress['rotation'], [-6., -13.55, -12.])
    turn = rock_rotation(dict(yaw_deg=180., tilt_xz_deg=[0., -1.5]), api, fortress['rotation'][1])
    return place(dunes, MESA, FORTRESS + '/Shelf', foot, turn, [31., 2.4, 12.5], *ids, api)


def fortress_light(fortress, settings, maps, resource, raw, api):
    """Light the gate recess and the shelf with one broad, flickering torch."""
    import flooded_wasteland as sea
    from lake_details import place_points, point_template
    from mansion_garden import outdoor_light_base

    source = POINT_PATH.format('26030215_MWXLWEDB')
    torch = api.byml.loads(raw(source))
    torch.update(Name=FORTRESS, Intensity=720., SourceRadius=5., SourceAttenuationDistance=48.)
    # Local +Z faces the pass. Tuck the glow into the recess so the
    # near dune stays outside the light even from the eastern approach.
    position = api.local_offset(fortress['position'], fortress['rotation'], [0., 5., 8.])
    group = dict(setting=FORTRESS_LIGHT, lights=[dict(name=FORTRESS, position=position)])
    scene = outdoor_light_base(maps, api)
    place_points(scene, [group], point_template(raw, api), raw, api)
    path = api.LIGHT_SCENE.format(sea.NOWHERE)
    for key, data in ((FORTRESS_LIGHT, torch), (path, scene)):
        maps[key] = api.byml.dumps(data)
        resource.need(key, len(maps[key]) + 8192)
    settings['LocationalLightScenePlacement'] = api.fmt.work(path)
    return dict(group, scene=path, source=source)


def grass_patch(stand, ground, level, rng, event, x, z, size, count):
    # Only the skiff mixes the two colours on land. Thin out the green
    # patches so the reef can reuse the displaced tufts' placement budget.
    if event == BRIDGE:
        count = 1 + int(count > 1 and rng.random() < .28)
        first = GRASS
    else:
        first = rng.choice((GRASS, TUFT))
    for i in range(count):
        angle = rng.uniform(0., math.tau)
        reach = 0. if not i else rng.uniform(.45, 1.35) * size
        px, pz = x + reach * math.cos(angle), z + reach * math.sin(angle)
        if ground(px, pz) < level + .14:
            continue
        actor = first if i == 0 or event == BRIDGE else (TUFT if first == GRASS else GRASS)
        width = size * rng.uniform(.88, 1.12) if not i else size * rng.uniform(.54, .87)
        height = width * rng.uniform(1.4, 1.9) if event == BRIDGE else width * rng.uniform(1.05, 1.45)
        stand(event, actor, px, pz, rng.uniform(-math.pi, math.pi), [width, height, width], .028 * width)


def reef_grass(reef, scene, ids, ground, level, model, api):
    """Seat small fans and occasional large plumes beside existing lamp plants."""
    from lake_details import place

    rng = random.Random(783)
    clumps = []
    for i, (_, x, _, z, *_) in enumerate(reef):
        if i % 3 == 2:
            continue
        width = rng.uniform(3.35, 4.65) if i % 9 == 0 else rng.uniform(.84, 2.45)
        scale = [width, width * rng.uniform(1., 1.4), width]
        turn = [0., rng.uniform(-math.pi, math.pi), 0.]
        for _ in range(6):
            angle = rng.uniform(0., math.tau)
            distance = rng.uniform(1.25, 2.15) + .21 * width
            u, w = x + distance * math.cos(angle), z + distance * math.sin(angle)
            y = ground(u, w)
            if y > level - 3. or any(math.dist((u, w), p['position'][::2]) < 1.5 for p in clumps):
                continue
            pos = api.static_props.fit(model, [u, w], y - .045 * width, turn, scale, api)
            clumps.append(place(scene, TUFT, f'MirageSea/ReefGrass/{i}', pos, turn, scale, *ids, api))
            break
    return clumps


def scattered_grass(seabed, legs, scene, ids, ground, model, api):
    """Keep the village clearings and the front of each hook target open."""
    from lake_details import place

    def tuft(label, x, y, z, width, yaw):
        scale = [width, 1.28 * width, width]
        turn = [0., yaw, 0.]
        pos = api.static_props.fit(model, [x, z], y - .045 * width, turn, scale, api)
        return place(scene, TUFT, f'MirageSea/{label}', pos, turn, scale, *ids, api)

    rng = random.Random(1279)
    village = [tuft(f'VillageGrass/{i}', x, ground(x, z), z, rng.uniform(1.05, 2.45), rng.uniform(-math.pi, math.pi))
               for i, (x, z) in enumerate(seabed)]
    islands = []
    # Keep the tufts near the centre of each rock, clear of the post.
    for leg, stop, dx, dz, width in (
            (0, 1, 1.05, 1.16, 1.28), (1, 0, -1.20, 1.08, .95),
            (1, 3, 1.12, -1.04, 1.42), (1, 5, -1.10, -1.17, 1.13)):
        island = legs[leg]['stops'][stop]
        x, y, z = island['landing']
        islands.append(tuft(f'IsletGrass/{leg}/{stop}', x + dx, y - .02,
                            z + dz, width, math.atan2(dx, dz)))
    return village, islands


def plant_banks(stand, ground, level):
    x, z = VISTAS[BRIDGE]
    sites = []
    patch = partial(grass_patch, stand, ground, level, random.Random(127), BRIDGE)

    def tree(actor, px, pz, yaw, scale, bury):
        # Reserve even the thinned sites so the next row cannot fill them
        # with another tree. Leave singles and occasional pairs at the rim.
        sites.append((px, pz))
        edge = math.hypot(max(0., x - px, px - x - GROVE_LENGTH), pz - z)
        if edge > 15. + 4. * math.sin(yaw + px) or pz < z - 11. + 3. * math.cos(px):
            patch(px, pz, .69 + .21 * math.cos(yaw + pz), 1 + int(math.sin(px + pz) > -.2))
            return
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
                # The cliff pieces have an open back. Face their textured
                # +Z sides toward the arch path and the eastern slope.
                facing = math.radians((173., 212., 144.)[i])
                quarter = math.pi / 2
                turn = yaw + round((facing - yaw) / quarter) * quarter
                stand(event, actor, px, pz, turn, scale, bury)
                patch(px + math.sin(yaw), pz - 1.6, .95 + .19 * math.cos(px), 2 + int(math.cos(pz) > 0.))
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
            if ground(px, pz) < level + .25 or any(math.hypot(px - a, pz - b) < 3.35 for a, b in sites):
                continue
            size = .51 + .095 * math.cos(phase * 1.5)
            tree(FIELD_TREE if (row + i) % 3 else LAKE_TREE, px, pz,
                 phase % math.tau, [size] * 3, size * 1.65)

    # Looking towards the lake, the left bank slopes down to the east.
    # Trace the dry folds, leaving stretches of bare sand between groups.
    for px, pz, size, count in (
            (-73., 229., .99, 3), (-68., 232., .88, 2), (-65., 226., .78, 3), (-61., 222., .59, 1),
            (-58., 232., .96, 3), (-54., 226., .83, 3), (-51., 224., .65, 2), (-48., 219., .51, 1),
            (-47., 233., .89, 3), (-44., 230., .82, 2), (-41., 225., .71, 2), (-39., 217., .44, 1),
            (-39., 237., .83, 3), (-35., 230., .62, 2), (-33., 229., .49, 1), (-32., 221., .45, 1),
            (-33., 244., .65, 2), (-28., 237., .53, 2), (-24., 230., .45, 1), (-21., 242., .38, 1)):
        patch(px, pz, size, count)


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


def carpet_messages(language, yes, no):
    prompts = {
        'en': ('Travel to Desert Province?', 'Travel to Mirage Desert?'),
        'de': ('Zur Wüstenprovinz reisen?', 'Zur Gespensterwüste reisen?'),
        'fr': ('Aller dans la province du désert ?', 'Aller au désert hanté ?'),
        'es': ('¿Viajar a la provincia del desierto?', '¿Viajar al Desierto Encantado?'),
        'it': ('Vuoi andare nella provincia del deserto?', 'Vuoi andare nel Deserto Infestato?'),
    }
    return {name: {'Travel': text, '0001': talk.choice_period(yes), '0002': talk.choice_period(no)}
            for name, text in zip(CARPETS, prompts.get(language, prompts['en']), strict=True)}


def era_trip(graph, areas, start, *, fade_out):
    import flooded_wasteland as sea

    def arrival(age, area):
        return pond_round.change_scene(graph, 'Return' + age, area, start,
                                       boot=talk.event_name(sea.ARRIVE), fade_out=fade_out)

    return travel.select_era(graph, 'ReturnEra', arrival('Child', areas[0]), arrival('Adult', areas[1]))


def carpet_trip(chart, *, event):
    import flooded_wasteland as sea

    cucco.anonymous(chart)
    offer, = chart.events
    graph = travel.EventGraph(chart)
    if event == TO_PROVINCE:
        trip = pond_round.change_scene(graph, 'BackToProvince', sea.NOWHERE, CARPET_START,
                                       boot=talk.event_name(sea.ARRIVE))
    else:
        trip = era_trip(graph, WASTELANDS, PASS_START, fade_out=True)
    pond_round.choice(offer, graph, {0: trip})


def configure(chart, *, event):
    from evfl.util import make_index
    import flooded_wasteland as sea
    from light_temple import wait

    chart.events.clear()
    graph = travel.EventGraph(chart)
    if event == PASS:
        from shelter_replay import ensure_flags
        # Only the walk through the pass unlocks both stops. Commit the
        # saved bit before the destination map evaluates actor presence.
        trip = era_trip(graph, WASTELANDS, PASS_START, fade_out=False)
        trip = ensure_flags(graph, 'OpenCarpets', {CARPETS_OPEN: True}, trip)
    elif event == BRIDGE:
        trip = era_trip(graph, (travel.CHILD, travel.ADULT), LAKE_START, fade_out=False)
    elif event == RING:
        # Only the finale sets dusk. Keep the current clock on foot.
        trip = pond_round.change_scene(graph, 'ThroughRing', sea.NOWHERE, sea.DUNE_START,
                                       boot=talk.event_name(sea.ARRIVE), fade_out=False)
    else:
        trip = sea.morning_trip(graph, 'ThroughPalms', sea.AREA, RIDGE)
    if event not in PROVINCE_ROUTES:
        # Keep the chosen destination when walking out during Rug'n'Soar.
        clear = sky_course.flag(graph, 'CloseCourse', sky_course.ACTIVE, False, trip)
        trip = sky_course.check(graph, 'LeavingDuringRace', sky_course.ACTIVE, pond_round.stop_round(graph, clear), trip)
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
        request = logic.node('ActorLogicEventRequestActor', 'Crossing')
        fortress_visit.bind_bool(request, 'EventRequestTrigger', hit)
        logic.write(destination / Path(path).name)


def hook_landings(start, path):
    """Share the staggered post centres between placement and boat navigation."""
    for index, ((px, pz), (cx, cz)) in enumerate(zip((start, *path), path)):
        dx, dz = cx - px, cz - pz
        side = (HOOK_OFFSET if index % 2 == 0 else -HOOK_OFFSET) / math.hypot(dx, dz)
        x, z = cx - dz * side, cz + dx * side
        yield x, z, math.atan2(cx - x, cz - z)


def hook_route(shore, ids, ground, level, api):
    """Stagger the landings on either side of each leg and face the targets back toward its centre."""
    from lake_details import place

    legs = []
    for (sx, sz), path in LONGSHOT_LEGS:
        start = [sx, ground(sx, sz), sz]
        if start[1] <= level:
            raise ValueError('Longshot crossing must start on dry land')
        previous = start
        stops = []
        for x, z, facing in hook_landings((sx, sz), path):
            i = f'{len(legs)}/{len(stops)}'
            bed = ground(x, z)
            y = bed
            islet = foot = None
            if bed < level:
                y = level + 1.1 + .2 * math.sin(z)
                yaw = z % math.tau
                islet = place(shore, ISLET, f'{ISLET}/{i}', [x, y, z], [0., yaw, 0.],
                              [ISLET_SCALE] * 3, *ids, api)
                # The junction rock already carries its own PhshMesh. A
                # separate square floor extends over water at the corners.
                if y - ISLET_DEPTH >= bed:
                    # Keep the visual-only seabed copy inverted. Oppose the uneven lips
                    # around world Y and nest the two shells by 2.7 m.
                    bottom = y - ISLET_DEPTH - 21. * ISLET_SCALE + 2.7
                    foot = place(shore, ISLET_BASE, f'{ISLET}/{i}/Foot', [x, bottom, z],
                                 [math.pi, math.remainder(yaw + math.pi, math.tau), 0.],
                                 [ISLET_SCALE] * 3, *ids, api)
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
                              islet=islet, foot=foot))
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


def carpet_stop(area, name, static, dynamic, x, y, z, yaw, api):
    import flooded_wasteland as sea
    from farore_well import identity
    from lake_details import place

    # The interactive floor needs its stock actor and post-sensor AI.
    # Give Check a separate, unscaled target even while the deck moves.
    ids = identity((static, dynamic))
    label = area + '/' + name
    turn = [0., yaw, 0.]
    size = CARPET_SCALES[name]
    deck = place(dynamic, sea.CARPET, label + '/Floor', [x, y, z], turn, [size] * 3, *ids, api)
    stop = place(dynamic, name, label, [x, y + sky_course.DECK_LIFT * size, z], turn, [1.] * 3, *ids, api)
    for actor in dynamic['Actors'][-2:]:
        actor.pop('Bakeable')
        actor['Presence'] = quest.presence(CARPETS_OPEN)
    dynamic['Actors'][-1]['Name'] = name
    return dict(stop, actor=name, floor=dict(deck, actor=sea.CARPET))


def carpet_route(starts, template, maps, tables, resource, raw, scene_path, ground, api, dunes, dune_dynamic, roof):
    """Keep both stock entrances and restart anchors. Share the pass landing with the carpet."""
    import flooded_wasteland as sea
    from farore_well import place_start
    from pond_playarea import door_pack

    for name in CARPETS:
        half = 2.5 * CARPET_SCALES[name]
        reach = half + .4
        maps.update(door_pack(name, tables, resource, raw, api, dict(calc=80., display=120., load=150.),
                              check=True, invisible=True, talk_area=((-reach, -1.25, -reach), (reach, 1.35, half + 1.1))))

    # The fortress lies northeast of the terrace. Mirror the shortcut
    # across its north wall, leaving the Colossus ascent at the west end.
    x, z = 170.6, -77.3
    yaw = -math.pi / 3
    # Raise the riding surface from 48 to 58 cm. The full-size floor
    # already floats 70 cm above its origin, versus 28 cm at 40% scale.
    size = CARPET_SCALES[TO_DESERT]
    base = terrace.surface_y(roof, x, z) + .58 - sky_course.DECK_LIFT * size
    stops = {sea.NOWHERE: carpet_stop(sea.NOWHERE, TO_DESERT, dunes, dune_dynamic, x, base, z, yaw, api)}
    step_off = 2.5 * size + 1.5
    x, z = x + step_off * math.sin(yaw), z + step_off * math.cos(yaw)
    landing = place_start(starts[sea.NOWHERE], CARPET_START, sea.NOWHERE + '/' + CARPET_START,
                          dunes, dune_dynamic, [x, terrace.surface_y(roof, x, z) + .09, z],
                          [0., yaw, 0.], api, template=template)

    # Left of the fortress approach, on the dry lip above the larger child
    # restart area. Advance toward the gap, then turn partway to the gate.
    x, z = 104., 55.
    yaw = math.atan2(78.6 - x, 32.4 - z)
    x, z = x + 1.5 * math.sin(yaw), z + 1.5 * math.cos(yaw)
    position = [x, ground(x, z) + .09, z]
    gate = math.atan2(120.6 - x, 56.3 - z)
    turn = [0., yaw + .45 * math.remainder(gate - yaw, math.tau), 0.]
    arrivals = {}
    for area in WASTELANDS:
        path = scene_path(area, 'Dynamic')
        static = api.byml.loads(raw(scene_path(area, 'Static')))
        dynamic = api.byml.loads(maps[path] if path in maps else raw(path))
        arrivals[area] = place_start(starts[area], PASS_START, area + '/' + PASS_START, static, dynamic,
                                     position, turn, api, template=template)
        # Beside the arrival, on the dry bank above the child restart
        # volume and just short of the diagonal reset line in both eras.
        cx, cz = 101.55, 56.15
        stops[area] = carpet_stop(area, TO_PROVINCE, static, dynamic, cx, ground(cx, cz), cz,
                                  math.atan2(x - cx, z - cz), api)
        maps[path] = api.byml.dumps(dynamic)
    return arrivals, dict(unlock=CARPETS_OPEN, landing=landing, stops=stops)


def add(shore, shore_dynamic, starts, template, maps, tables, resource, raw, scene_path, api, ground, config, roof):
    import flooded_wasteland as sea
    from farore_well import identity, place_start
    from fortress_visit import clone_placement
    from lake_details import place
    from pond_zora import add_presence

    rocks = config['red_rocks']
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
            elif actor == POST:
                radii = POST_RADII
            assets, info = api.static_props.make(actor, name, shape, tables, resource, raw, api,
                                                radii=radii, instance_headroom=131072)
            if actor in (ISLET, ISLET_BASE):
                # Both rock meshes are at 30%. Keep their range in world metres.
                row = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == actor)
                row['ApplyScaleType'] = 'Ignore'
            if crossing:
                keep_visible(actor, assets, resource, raw, api, 1.)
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
                radii=FOLIAGE_RADII if actor in (GRASS, TUFT) else terrace.RADII,
                instance_headroom=65536 if actor in (GRASS, TUFT) else 131072)
            if actor == TUFT:
                # Large underwater copies use the same local range as small ones.
                row = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == actor)
                row.update(ApplyScaleType='Ignore', CalcRadius=40., DisplayRadius=80., LoadRadius=105.)
        maps.update(assets)
        sources[actor] = dict(info, source_scene=path, source_hash=key)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    # Even the 6% arches need to be visible from the near side of the valley.
    models[terrace.ARCH]['ApplyScaleType'] = 'Ignore'
    # Return under the first gate, looking down the slope toward the sea.
    ax, az = TRAILS[RING][0]
    start = [ax, ground(ax, az) + .09, az]
    arrival = place_start(starts[sea.AREA], RIDGE, RIDGE, shore, shore_dynamic,
                          start, [0.] * 3, api, template=template)
    # Step out just inside the first arch looking past the bean to the
    # open sea. Preserve the original WestShore marker for existing saves.
    ax, az = LAKE_ARCHES[0]
    ax, az = ax - .12, az - 1.2
    lake_entry = place_start(starts[sea.AREA], FROM_LAKE, FROM_LAKE, shore, shore_dynamic,
                             [ax, ground(ax, az) + .09, az], [0., math.radians(160.), 0.], api, template=template)
    arrivals, carpets = carpet_route(starts, template, maps, tables, resource, raw, scene_path, ground, api,
                                    dunes, dunes_dynamic, roof)
    sea_ids = identity((shore, shore_dynamic))
    dune_ids = identity((dunes, dunes_dynamic))
    # Add this after the finale has copied the terrace. Only the normal
    # province should contain the chest or its saved-state controller.
    x, z = config['nowhere']['center_xz']
    center = (x, terrace.surface_y(roof, x, z), z, -90.)
    sail_chest = sea.island.place_sail_chest(center, dunes, dune_ids, maps, tables, resource, raw, api)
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
        if event == BRIDGE:
            # The custom arch has a central origin at grade and buried
            # foundations. Leave the arrival marker and travel volumes alone.
            # The bottom is 1.35 local metres below the origin. Stretch
            # about that plane, so neither foot moves through the dune.
            lift = 1.35 * (ARCH_HEIGHT - 1.) * scale[1]
            put(event, stone.ARCH, [x,ground(x,z)+lift,z], [0.,yaw,0.],
                [scale[0], scale[1]*ARCH_HEIGHT, scale[2]])
            return
        side = 2.85 * scale[0]
        foot = min(ground(x + d * math.cos(yaw), z - d * math.sin(yaw)) for d in (-side, side))
        stand(event, terrace.ARCH, x, z, yaw, scale, ground(x, z) - foot + min(.32, .26 * scale[1]))

    def trail_arch(event, i):
        path, size = TRAILS[event], GATE_SIZES[i]
        # Use the local tangent so the next opening is visible on the bend.
        px, pz = path[max(i - 1, 0)]
        nx, nz = path[min(i + 1, len(path) - 1)]
        arch(event, i, *path[i], [size, .92 * size, .88 * size], nx - px, nz - pz)

    for event, count in LIT_GATES.items():
        path = TRAILS[event]
        for i in range(count):
            trail_arch(event, i)
            if i == count - 1:
                break
            (x, z), (nx, nz) = path[i:i+2]
            size = GATE_SIZES[i]
            # One pair per gap. Sample each foot independently on the slope.
            dx, dz = nx - x, nz - z
            offset = 2.5 * size / math.hypot(dx, dz)
            # Scale the extra drop with the shrinking arches so even the
            # smallest flame stays clear of the sand.
            depth = (.07 + terrace.TORCH_SINK) * size
            for side in (-offset, offset):
                tx, tz = (x + nx) / 2 + side * dz, (z + nz) / 2 - side * dx
                put(event, terrace.TORCH, [tx, ground(tx, tz) - depth, tz], [0.] * 3, [size] * 3)

    gx, gz = TRAILS[BEACH][1]
    palms = sea.add_palms(dunes, [[x, ground(x, gz), gz] for x in (gx - 8., gx + 7.)],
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

    # Leave the bean in the open. The first arch frames the lake arrival.
    for i,(x,z) in enumerate(LAKE_ARCHES):
        scale = [1.275 - .065*i, 1.16 - .04*i, .585 - .035*i] if i < 3 else (
            [.76, .71, .35] if i == 3 else [.62, .57, .29])
        arch(BRIDGE, i, x, z, scale, 1.2, 12.)

    guards = {}
    for event, (x, z) in VISTAS.items():
        # Widen the woodland at the ends without bringing its near face
        # forward into the lake exit. Follow the dry bank on the far side.
        radius = GUARD_RADIUS[event]
        if event == BRIDGE:
            outline = [[x + GROVE_LENGTH + (radius + 2.) * math.cos(math.radians(d)),
                        z + radius * math.sin(math.radians(d))] for d in range(-90, 51, 10)]
            outline.extend([[-55., 267.], [-65., 262.], [-74., 253.], [-82., 252.],
                            [-91., 260.], [-103., 257.], [-120., 255.], [-136., 257.]])
            outline.extend([[x + (radius + 2.) * math.cos(math.radians(d)),
                             z + radius * math.sin(math.radians(d))] for d in range(170, 271, 10)])
        else:
            outline = [[x + radius * math.cos(math.radians(d)), z + radius * math.sin(math.radians(d))]
                       for d in range(-90, 270, 10)]
        guards[event] = sea.sea_boundary(shore_dynamic, outline, *sea_ids, api, label=event)

    # Offset from each approach to the walker's left. The arrow follows
    # local +X and the readable face (+Z) looks across the path.
    for event, x, z in ((RING, 20., -173.), (BEACH, 10., 284.), (BRIDGE, -116., 188.)):
        tx, _, tz = PASSAGES[event][0]
        dx, dz = tx - x, tz - z
        # The lake arrival is just before this sign, between two wide arches.
        offset = (4.35 if event == BRIDGE else 2.35) / math.hypot(dx, dz)
        stand(event, SIGNS[event], x + offset * dz, z - offset * dx,
              math.atan2(-dz, dx), [1.15] * 3, .11)

    for event, (pos, size, target) in PASSAGES.items():
        scene, (used, srts) = (dunes, dune_ids) if event in PROVINCE_ROUTES else (shore, sea_ids)
        center, extents = approach_bounds(event, pos, size)
        sensor = place(scene, 'Area', event + '/Approach', center, [0.] * 3, extents, used, srts, api)
        scene['Actors'][-1].pop('Bakeable')
        request = place(scene, 'EventRequestActor', event + '/Crossing', pos, [0.] * 3, [1.] * 3, used, srts, api)
        scene['Actors'][-1].pop('Bakeable')
        scene['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(event)}
        add_presence(scene, LOGIC[event], [('Approach', sensor), ('Crossing', request)], used, maps, resource, api)
        crossings[event] = dict(triggers={"Approach": sensor}, request=request, run_to=target, logic=LOGIC[event])
    plant_banks(stand, ground, level)
    # A few tufts tucked up against the hull, fading to singles on the
    # dry lip of the cove. Leave both bird landing circles undisturbed.
    skiff_grass = partial(grass_patch, stand, ground, level, random.Random(401), RING)
    for x, z, size, count in (
            (16.9, -143.3, .56, 3), (18.8, -146.65, .42, 1), (15.7, -148.7, .72, 2),
            (13.25, -151.6, .48, 1), (10.4, -150.3, .64, 3), (3.7, -153.8, .43, 1),
            (-4.2, -148.7, .52, 2), (-10.65, -146.6, .34, 1)):
        skiff_grass(x, z, size, count)
    plumes = reef_grass(config['reef'], shore, sea_ids, ground, level, models[TUFT], api)
    # Append distant scenery after the numbered landmarks to keep the
    # existing sign, skiff and shoreline placement IDs stable.
    for i in range(LIT_GATES[BEACH], len(TRAILS[BEACH])):
        trail_arch(BEACH, i)
    # One gap west along the horizon. Keep the original threefold
    # miniature and aim down the pass between the two displaced mesas.
    fortress = place(dunes, FORTRESS, FORTRESS, [351., 106.8, -520.],
                     [0., math.radians(-8.), 0.], [3.] * 3, *dune_ids, api)
    shelf = fortress_shelf(dunes, fortress, dune_ids, api)
    horizon = [place(dunes, MESA, f'{MESA}/{i}', clockwise(rock['position']),
                     rock_rotation(rock, api, -math.pi/2), rock['scale'], *dune_ids, api)
               for i, rock in enumerate(rocks['desert_horizon'])]
    # The lake mesh has one inlet. Screen the two distant water edges
    # with low, overlapping crests outside the sea, clear of the miniature.
    wings = [place(shore, MESA, f'MirageSea/Horizon/{i}', rock['position'], rock_rotation(rock, api),
                   rock['scale'], *sea_ids, api) for i, rock in enumerate(rocks['sea_horizon'])]
    # Follow the east horizon down to the lake forest. Leave the west
    # horizon beyond the boat village open to sea.
    # Hyrule Field's middle-distance hills show their -Z side to the player.
    mountains = [place(shore, MOUNTAIN, f'{MOUNTAIN}/{i}', rock['position'], rock_rotation(rock, api),
                       rock['scale'], *sea_ids, api) for i, rock in enumerate(config['field_mountains'])]
    legs = hook_route(shore, sea_ids, ground, level, api)
    village_grass, islet_grass = scattered_grass(config['village_grass_xz'], legs, shore, sea_ids,
                                                 ground, models[TUFT], api)
    for path, scene in zip(dry_paths, (dunes, dunes_dynamic)):
        maps[path] = api.byml.dumps(scene)
    report = dict(sail_chest=sail_chest, passages=crossings, wasteland_starts=arrivals, carpets=carpets, landmarks=pieces, reef_grass=plumes,
                  village_grass=village_grass, islet_grass=islet_grass,
                  fortress=fortress, fortress_shelf=shelf, desert_horizon=horizon, sea_horizon=wings,
                  field_mountains=mountains,
                  guards=guards, sources=sources,
                  palms=palms, hook_route=legs, ridge_start=arrival, lake_entry=lake_entry, flocks=flocks)
    return report
