"""The south-pointing, walkable roof of Desert Province."""
import math

from lake_details import make_runtime_actor, place

RAMPART = 'HountedWasteland_Nowhere_Rampart'
RIGHT = RAMPART + '_Right'
STONE = 'HountedWasteland_Nowhere_Paving'
DOCK = 'MirageSea_Shelter_Paving'
SHADOW = 'MirageSea_ShadowPlinth'
SHADOW_SOURCE = ('ShadowTemple', 'Dynamic', 15559234777379318068, 'Land_ShadowTemple_Floor_C_02')
SCREEN = 'HountedWasteland_Province_Panel'
CREST = 'HountedWasteland_Nowhere_Triforce'
TORCH = 'Land_DesertColossus_Torch_A_01'
# Extra burial at unit scale to hide the Gerudo emblem at the tent and gates.
TORCH_SINK = .90
MIST = 'DesertProvince_PlateauMist'
MIST_PATH = f'System/GameGraphics/VolumeFogAreaParam/{MIST}.game__gfx__VolumeFogAreaParam.bgyml'
MIST_SOURCE = MIST_PATH.replace(MIST, 'KokiriForest_WetArea_01')
RADII = dict(calc=550., display=780., load=850.)
# In each wall's frame -X points out, +Z runs along the masonry.
NORTH, EAST, WEST = -math.pi / 2, 5 * math.pi / 6, math.pi / 6
SIDES = (NORTH, EAST, WEST)


def point(center, yaw, outward, along):
    x, z = center
    return [x - outward * math.cos(yaw) + along * math.sin(yaw),
            z + outward * math.sin(yaw) + along * math.cos(yaw)]


def walls(config, scene, used, srts, maps, tables, resource, raw, scene_path, api):
    path = scene_path('KakarikoVillage_Adult', 'Static')
    donor, = (a for a in api.byml.loads(raw(path))['Actors']
              if a['Hash'] == 11008969167686594196 and a['Gyaml'] == 'Land_Kakariko_WindmillWall_A_02')
    name = donor['Gyaml']
    model, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)
    lo, hi = model['ModelAabbMin'], model['ModelAabbMax']
    width = hi['Z'] - lo['Z']
    radius = config['inradius_m']
    half_side = math.sqrt(3) * radius
    # Scale the old 170 m inradius structure around its footprint. Keep
    # the off-centre masonry aligned with the collision in the new frame.
    factor = radius / 170.
    full = 370. * factor / width
    depth = config['rear_collision_m'] * full
    # Left/right as seen from outside looking in. Each half has its
    # own length, so give each a matching collider that still reaches
    # the original outer vertex and keep the central overlap unchanged.
    outside = half_side + math.sqrt(3) * depth
    inner = hi['X'] - config['collision_outward_m'] / full
    mid = (lo['Z'] + hi['Z']) / 2 + width * (12. / 242.)
    face = dict(ModelAabbMin=dict(X=inner, Y=lo['Y'], Z=mid),
                ModelAabbMax=dict(X=inner, Y=hi['Y'], Z=mid))
    bottom = config['wall_bottom_y']
    sections, shapes = [], {}
    for sign, end, actor in ((-1, 'left', RAMPART), (1, 'right', RIGHT)):
        trim = config['corner_trim_m'][end]
        panel_center = (half_side - trim) / 2
        span = half_side + 2 * math.sqrt(3) * depth + 4. * factor - trim
        scale = [full, full, span * (242. / 185.) / width]
        reach = (outside + .2 - panel_center) / scale[2]
        slab = dict(min=[inner - config['rear_collision_m'], lo['Y'], mid - reach],
                    max=[inner, hi['Y'], mid + reach])
        assets, shapes[actor], _ = make_runtime_actor(actor, name, None, tables, resource, raw, api,
                                                       RADII, slab_bounds=slab, instance_headroom=131072)
        maps.update(assets)
        for side, yaw in enumerate(SIDES):
            turn = [0., yaw, 0.]
            center = point(config['center_xz'], yaw, radius + .06 * sign, sign * panel_center)
            pos = api.static_props.fit(face, center, bottom, turn, scale, api)
            item = place(scene, actor, f'{RAMPART}/{side}/{sign}', pos, turn, scale, used, srts, api)
            sections.append(dict(item, actor=actor, end=end))
    return dict(actor=RAMPART, source_actor=name, source_hash=donor['Hash'], source_scene=path,
                collision_shapes=shapes, sections=sections, top_y=bottom + full * (hi['Y'] - lo['Y']),
                depth_m=depth, side_m=2 * half_side)


def panel(scene, model, label, center, bottom, width, height, yaw, used, srts, api, *, quarter_turn=False):
    # Rotating the tile upright sends the curved underside (-Y) out
    # along (-sin(yaw), 0, -cos(yaw)). Fit the full rim under the roof.
    lo, hi = model['ModelAabbMin'], model['ModelAabbMax']
    turn = [math.pi / 2, yaw, 0.]
    depth = 1.65
    dimensions = (width, depth, height)
    if quarter_turn:
        # Roll in the panel plane around the tile's local Y axis. Local X
        # now runs up, Z runs jamb-to-jamb and -Y still faces outside.
        turn = [math.pi / 2 + yaw, 0., math.pi / 2]
        dimensions = (height, depth, width)
    scale = [n / (hi[k] - lo[k]) for k, n in zip('XYZ', dimensions)]
    pos = api.static_props.fit(model, center, bottom, turn, scale, api)
    return place(scene, SCREEN, SCREEN + '/' + label, pos, turn, scale, used, srts, api)


def paving(config, rampart, scene, used, srts, maps, tables, resource, raw, scene_path, api):
    path = scene_path('WaterTemple', 'Static')
    donor, = (a for a in api.byml.loads(raw(path))['Actors']
              if a['Hash'] == 3684490420112875169 and a['Gyaml'] == 'Obj_WaterTemple_FloatFloor_A_02')
    assets, _ = api.static_props.make(DOCK, donor['Gyaml'], 'Obj_WaterTemple_FloatBlock_A_02_Top',
                                           tables, resource, raw, api, radii=RADII, instance_headroom=131072)
    maps.update(assets)
    # Keep the luminous model on the upper colonnade and shelter only.
    assets, panels = api.static_props.make(SCREEN, donor['Gyaml'], donor['Gyaml'] + '__Physical',
                                           tables, resource, raw, api, radii=RADII, instance_headroom=131072)
    maps.update(assets)
    panels.update(source_scene=path, source_hash=donor['Hash'])

    from castle_corridors import GANON_FLOOR
    floor_source, path, floor_hash = GANON_FLOOR
    donor, = (a for a in api.byml.loads(raw(path))['Actors']
              if a['Hash'] == floor_hash and a['Gyaml'] == floor_source)
    floor, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == floor_source)
    slab = {label: [floor['ModelAabb' + label.title()][k] for k in 'XYZ'] for label in ('min', 'max')}
    dx, dy, dz = [b - a for a, b in zip(slab['min'], slab['max'])]
    assets, shape, _ = make_runtime_actor(STONE, floor_source, None, tables, resource, raw, api,
                                          RADII, slab_bounds=slab, instance_headroom=131072)
    maps.update(assets)
    report = dict(actor=STONE, source_actor=floor_source, physical=True, collision_shape=shape)
    radius = config['inradius_m']
    level = rampart['top_y']
    courses = config['floor_courses']
    edge = radius + .2
    run = edge / courses
    pitch = 2 * math.sqrt(3) * run / 3
    tiles = []

    def tile(along, width, depth, parity, *, pillar=False, full=False):
        center = point(config['center_xz'], yaw, outer - depth / 2, along)
        # One small step inward per course. Break ties between the three
        # faces and between immediate neighbours on the same face as well.
        y = level + .018 * course + .006 * side + .003 * (parity % 2)
        # The upside-down stone has finished sides. Grow it down from
        # the walking surface, keeping the collision on the same transform.
        if pillar:
            y += 1.5
        # The south corner rests on sandstone. A full-height end tile
        # stretches the edge of the paving into a striped 40 m column.
        south = center[1] > config['center_xz'][1] + radius
        thickness = y - config['wall_bottom_y'] if pillar and not south else 3.
        size = [1.02 * depth, 1.02 * width]
        scale = [size[0] / dx, thickness / dy, size[1] / dz]
        turn = [math.pi, yaw, 0.]
        pos = api.static_props.fit(floor, center, y - thickness, turn, scale, api)
        item = place(scene, STONE, f'{STONE}/Roof/{len(tiles)}', pos, turn, scale, used, srts, api)
        tiles.append(dict(item, side=side, course=course, center_xz=center, size_xz=size, surface_y=y,
                          pillar=pillar, rim=full and course == 0))

    # Each course is three trapezoids. Full stones fit the shorter,
    # inner edge. Fill the wedge at each end with progressively shallower
    # stones so only a small lip projects at the actual triangle vertex.
    for course in range(courses):
        outer = (courses - course) * run
        count = 3 * (courses - course - 1)
        for side, yaw in enumerate(SIDES):
            for i in range(count):
                tile((i + .5 - count / 2) * pitch, pitch, run, i, full=True)
            for sign in (-1, 1):
                along = count * pitch / 2
                for j, (a, b) in enumerate(((0., .4), (.4, .7), (.7, .9), (.9, 1.))):
                    width = math.sqrt(3) * run * (b - a)
                    tile(sign * (along + width / 2), width, (1 - a) * run,
                         count + j if sign > 0 else j + 1, pillar=course == 0 and j >= 2)
                    along += width

    shadow, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == SHADOW_SOURCE[3])
    screens = backing(config, rampart, shadow, scene, used, srts, api)
    return dict(report, source_scene=path, source_hash=donor['Hash'], level_y=level, tiles=tiles,
                panels=panels, screens=screens)


def backing(config, rampart, model, scene, used, srts, api):
    # Reuse the dry, model-only Shadow Temple plinth from the sea crossing.
    # The rampart supplies the collision. Keep the screen inside each tip.
    width, thickness, depth = [model['ModelAabbMax'][k] - model['ModelAabbMin'][k] for k in 'XYZ']
    span = rampart['side_m'] - 2 * 1.5
    bottom = config['wall_bottom_y'] - .05
    height = rampart['top_y'] - .05 - bottom
    scale = [span / width, 1.65 / thickness, height / depth]
    screens = []
    for side, yaw in enumerate(SIDES):
        # The textured top (+Y) faces out. The model pivot is at a corner.
        turn = [math.pi / 2, yaw - math.pi / 2, 0.]
        center = point(config['center_xz'], yaw, config['inradius_m'] - 3., 0.)
        pos = api.static_props.fit(model, center, bottom, turn, scale, api)
        item = place(scene, SHADOW, f'{SHADOW}/Backing/{side}', pos, turn, scale, used, srts, api)
        screens.append(dict(item, actor=SHADOW, side=side))
    return screens


def floor_mist(config, floor, scene, used, srts, maps, resource, raw, scene_path, api):
    from heroes_call import STRUCK
    from pedestal_quest import presence

    # A local box uses the field's clear-sky fog pass. Do not sample the
    # height map of the dunes or carry the mist up to the sage seats.
    path = scene_path('KokiriForest_Adult', 'Static')
    donor, = (a for a in api.byml.loads(raw(path))['Actors'] if a['Hash'] == 4257193655579314606)
    if donor['Gyaml'] != 'VolumeFogArea' or donor['Dynamic']['FogParams'] != 'KokiriForest_WetArea_01':
        raise ValueError('Unexpected Kokiri Forest fog donor')
    fog = api.byml.loads(raw(MIST_SOURCE))
    # Match the forest's local Fog1 pass. Height is relative to the box
    # centre. Keep the densest mist up to knee height above the paving.
    rise = 1.65
    fog['Fog1Params'].update(EnableHeightDecreasingDensity=True, HeightYOffset=.55 - rise, HeightFalloff=1.15,
                             UseHeightMap=False, NearDensity=2.1, NearFadeStart=.25, NearFadeEnd=2.5,
                             FarDensity=4.8, FarFadeStart=4., FarFadeEnd=26., NoiseStrength=.76,
                             EmissionRate={'R': .68, 'G': .57, 'B': .46, 'A': .16})
    fog.update(EnableFog1=True, EnableFog2=False, ShapeGradientWidth=.30, OverwriteNoiseParam=True,
               NoiseParams={'Noise1Scale': {'X': .36, 'Y': .6, 'Z': .36},
                            'Noise1Velocity': {'X': .12, 'Y': 0., 'Z': -.045}, 'WindScale': .15})
    maps[MIST_PATH] = api.byml.dumps(fog)
    resource.need(MIST_PATH, len(maps[MIST_PATH]) + 8192)

    cx, cz = config['center_xz']
    # Reach beyond the outer ring while keeping the sunset openings
    # (5.5 m) and the upper portions of the streams above the haze.
    mark = place(scene, donor['Gyaml'], MIST, [cx, floor['level_y'] + rise, cz], [0.] * 3,
                 [156., 5.1, 156.], used, srts, api)
    scene['Actors'][-1].update(Dynamic={'FogParams': MIST}, Presence=presence(STRUCK))
    return dict(mark, actor=donor['Gyaml'], source_scene=path, source_hash=donor['Hash'],
                source_params=MIST_SOURCE, params=MIST_PATH, after=STRUCK)


INNER_TORCH_RADIUS = 34.5


def torch_source(raw, scene_path, api):
    path = scene_path('DesertColossus_Adult', 'Dynamic')
    donor, = (a for a in api.byml.loads(raw(path))['Actors']
              if a['Hash'] == 10824315533992102426 and a['Gyaml'] == TORCH)
    return dict(actor=TORCH, source_scene=path, source_hash=donor['Hash'], collision_shape=TORCH + '__Physical')


def sea_torch(scene, label, position, size, ids, api, *, barrier_height=None):
    """Keep the live flame and fit a solid stone core inside its stand."""
    import castle_floor

    torch = place(scene, TORCH, label, position, [0.] * 3, [size] * 3, *ids, api)
    # The donor is a bake caster. Its original collision stays in the
    # Colossus map. Normally end at the lip of the bowl. At the three
    # plateau tips the same core extends above Cucci's reach.
    x, y, z = position
    half, height = .32 * size, barrier_height or 1.79 * size
    torch['support'] = castle_floor.slab(scene, label, (x - half, x + half), (z - half, z + half),
                                         y + height, *ids, api, thickness=height)
    return torch


def surface_y(floor, x, z):
    """Top of the highest overlapping slab, independent of the model pivot."""
    def beneath(tile):
        u, v = tile['center_xz']
        yaw = tile['rotation'][1]
        c, s = math.cos(yaw), math.sin(yaw)
        dx, dz = x - u, z - v
        return (abs(dx * c - dz * s) <= tile['size_xz'][0] / 2 and
                abs(dx * s + dz * c) <= tile['size_xz'][1] / 2)

    return max(t['surface_y'] for t in floor['tiles'] if beneath(t))


def torches(config, floor, scene, used, srts, raw, scene_path, api):
    source = torch_source(raw, scene_path, api)
    placements = []
    sink = .50

    def stand(row, xz):
        x, z = xz
        y = surface_y(floor, x, z) - sink
        item = place(scene, TORCH, f'{STONE}/Torch/{len(placements)}', [x, y, z], [0.] * 3,
                     [1.] * 3, used, srts, api)
        placements.append(dict(item, row=row))

    center = config['center_xz']
    for tile in floor['tiles']:
        if tile['rim']:
            stand('rim', tile['center_xz'])
    for yaw in SIDES:
        # Frame the paired doors, leaving the gate axes and carpet approach clear.
        for sign in (-1, 1):
            stand('gate', point(center, yaw, 63., sign * 13.))
            stand('between', point(center, yaw + sign * math.pi / 6, 48.5, 0.))
    # Inside the 41 m ring, leave a clear lane through every double
    # arch and a gap in front of each of the two supply bushes.
    for yaw in SIDES:
        for degrees in (14, 23, 33, 44, 55, 65, 76, 87, 97, 106):
            stand('inner', point(center, yaw + math.radians(degrees), INNER_TORCH_RADIUS, 0.))

    # The adjacent walls' two sets of end stones meet at one pillar.
    # Double both the regular stand and its buried base at the three tips.
    size = 2.
    corners = []
    for side, yaw in enumerate(SIDES):
        tip = point(center, yaw + math.pi / 3, 2 * config['inradius_m'], 0.)
        pair = sorted((t for t in floor['tiles'] if t['pillar']),
                      key=lambda t: math.dist(tip, t['center_xz']))[2:4]
        x, z = [(a + b) / 2 for a, b in zip(*(t['center_xz'] for t in pair))]
        y = surface_y(floor, x, z) - size * sink
        corners.append(sea_torch(scene, f'{STONE}/Corner/{side}', [x, y, z], size,
                                 (used, srts), api, barrier_height=60.))
    return dict(source, placements=placements, corners=dict(source, placements=corners))


def approach(config, rampart, carpet, scene, used, srts, api):
    # Keep the merchant's native 5 m interactive floors at unit scale.
    # Leave space for a vertical takeoff beside each one, including the rim.
    outer = config['inradius_m'] + rampart['depth_m']
    arc = config['carpet_arc']
    radius = arc['radius_m']
    start, end = map(math.radians, arc['angles_deg'])
    # Approach the northwest corner from the Colossus side of the north wall.
    steps = []
    for i, drop in enumerate(arc['drops_m']):
        theta = start + (end - start) * i / (len(arc['drops_m']) - 1)
        outward = arc['rim_distance_m'] + radius * (math.cos(theta) - math.cos(end))
        # On the diagonal, the two 5 m squares would overlap at their
        # nearest corners. Leave room for Cucci's vertical takeoff.
        if i < 3:
            outward += 1.
        along = arc['along_wall_m'] + radius * (math.sin(theta) - math.sin(start))
        x, z = point(config['center_xz'], NORTH, outer + outward, along)
        pos = [x, rampart['top_y'] - drop, z]
        steps.append(place(scene, carpet['Gyaml'], f'{RAMPART}/Carpet/{i - 1}', pos,
                           [0., NORTH, 0.], [1.] * 3, used, srts, api))
        del scene['Actors'][-1]['Bakeable']
    return dict(actor=carpet['Gyaml'], source_hash=carpet['Hash'], steps=steps)


def emblem(config, floor, scene, used, srts, maps, tables, resource, raw, scene_path, api):
    from ainb import AINB
    from fairy_waystone import bind_root
    from mansion_garden import RELIEF, RELIEF_HASH
    from mansion_garden_sages import spirit_graph

    # Same relief as the garden, with no Check action, puzzle flag or warp.
    path = scene_path('Market_Adult', 'Static')
    donor, = (a for a in api.byml.loads(raw(path))['Actors']
              if a['Hash'] == RELIEF_HASH and a['Gyaml'] == RELIEF)
    assets, report = api.static_props.make(CREST, RELIEF, None, tables, resource, raw, api, radii=RADII)
    # Give only the 58 m relief the native translucent draw pass. The
    # small, shootable Triforce shares its donor but keeps its own pack.
    path_pack, = assets
    pack = api.zstool.Sarc(assets[path_pack])
    files = {f: pack.read(f) for f in pack.names()}
    key = api.fmt.actor_path(CREST)
    root = api.byml.loads(files[key])
    report['opacity'] = .15
    graph = spirit_graph(CREST, None, opacity=report['opacity'], interactive=False)
    bind_root(CREST, files, root['Components'], resource, api, binary=AINB.from_dict(graph).to_binary())
    files[key] = api.byml.dumps(root)
    maps[path_pack] = api.zsmod.sarc_pack(files, like=assets[path_pack])
    resource.need(key, len(files[key]) + 8192)
    resource.need(path_pack, len(maps[path_pack]) + 65536)
    model, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == RELIEF)
    lo, hi = model['ModelAabbMin'], model['ModelAabbMax']
    size = config['triforce_width_m'] / (hi['X'] - lo['X'])
    # Point south like the walls. Place the centroid one third of the
    # height from the base. Keep the relief thin enough to walk across.
    cx, cz = config['center_xz']
    center = [cx, cz + size * (hi['Y'] - lo['Y']) / 6]
    turn, scale = [-math.pi / 2, math.pi, 0.], [size, size, 1.]
    pos = api.static_props.fit(model, center, floor['level_y'] + .10, turn, scale, api)
    item = place(scene, CREST, CREST, pos, turn, scale, used, srts, api)
    return dict(report, **item, source_scene=path, source_hash=donor['Hash'], centroid_xz=config['center_xz'])


# Reuse solid masonry with the original mesh collision, including the
# clearance under each arch. The model origins vary from cap to base.
ARCH = 'HountedWasteland_Province_Arch'
TOWER = 'HountedWasteland_Province_Tower'
CAP = TOWER + 'Cap'
FENCE = 'HountedWasteland_Province_Fence'
DONORS = {
    FENCE: ('ForestTemple', 'Dynamic', 10338889946883653399, 'Land_ForestTemple_BossFence_A_01'),
    ARCH: ('GerudoValley_Child', 'Dynamic', 368647418581320494, 'Land_GerudoValley_RuinArch_A_01'),
    TOWER: ('GerudoTrainingGround', 'Static', 14271461313205978204, 'Land_GerudoTraining_Pillar_C_01'),
}


def masonry(config, floor, scene, used, srts, maps, tables, resource, raw, scene_path, api):
    import light_temple as temple

    models, sources = {}, {}
    for actor, (area, layer, key, name) in DONORS.items():
        path = scene_path(area, layer)
        donor, = (a for a in api.byml.loads(raw(path))['Actors'] if a['Hash'] == key)
        if donor['Gyaml'] != name:
            raise ValueError(f'Unexpected masonry donor in {path}')
        assets, info = api.static_props.make(actor, name, name + '__Physical', tables, resource, raw, api,
                                            radii=RADII, instance_headroom=131072)
        maps.update(assets)
        sources[actor] = dict(info, source_scene=path, source_hash=key)
        models[actor], = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == name)

    # Nabooru's round stone floor. Use a decorative copy here since
    # each tower already provides its own collision and sage mark.
    donor, = (a for a in api.byml.loads(raw(temple.FLOOR_SCENE))['Actors']
              if a['Hash'] == temple.FLOOR_HASH and a['Gyaml'] == temple.FLOOR_SOURCE)
    assets, info = api.static_props.make(CAP, donor['Gyaml'], None, tables, resource, raw, api,
                                         radii=RADII, instance_headroom=131072)
    maps.update(assets)
    sources[CAP] = dict(info, source_scene=temple.FLOOR_SCENE, source_hash=temple.FLOOR_HASH)
    models[CAP], = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == CAP)

    cx, cz = config['center_xz']
    level = floor['level_y']
    sections, caps = [], []
    # Each gate pair sits on a common tangent with a 3 cm center
    # joint. Scale the widths with radius so both passages line up.
    def add(actor, center, yaw, scale, sink):
        turn = [0., yaw, 0.]
        pos = api.static_props.fit(models[actor], center, level - sink, turn, scale, api)
        label = f'{actor}/{ring}/{len(sections)}'
        item = place(scene, actor, label, pos, turn, scale, used, srts, api)
        sections.append(dict(item, actor=actor, ring=ring))

    # The former gates rose 13.05 / 16.34 m and the pillars 25.24 m.
    # Measure visible height from the paving, excluding the buried base.
    height = config['masonry_height_m']
    def extent(actor, axis):
        return models[actor]['ModelAabbMax'][axis] - models[actor]['ModelAabbMin'][axis]

    post_y = (height + 5.) / models[TOWER]['ModelAabbMax']['Y']
    post_scale = [2.557315 * post_y / 1.85, post_y, 2. * post_y / 1.85]
    # These pillars have different X and Z scales. Match in their local
    # frame, keeping the disk just above the lip and below the sages.
    cap_scale = [extent(TOWER, 'X') * post_scale[0] / extent(CAP, 'X'), 1.,
                 extent(TOWER, 'Z') * post_scale[2] / extent(CAP, 'Z')]
    tile_model, = (row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == SCREEN)
    infill = []
    clearance = 5.5  # raise the lower edge 1.5 m, preserving the top
    post_sink = 4.2 - post_y * models[TOWER]['ModelAabbMin']['Y']
    for ring, radius, count in (('outer', 56., 6), ('inner', 41., 5)):
        pitch = math.tau / 3
        width = radius * .18
        arch_scale = [width / extent(ARCH, 'X'), (height + .13) / extent(ARCH, 'Y'), 1.5]

        def at(angle, shift=0.):
            return (cx + radius * math.sin(angle) + shift * math.cos(angle),
                    cz - radius * math.cos(angle) + shift * math.sin(angle))

        for sector in range(3):
            start = sector * pitch
            for sign in (-1, 1):
                # Fit again after rotating so the off-centre model origin
                # does not move the jamb or its collision across the seam.
                yaw = -start + (math.pi if sign > 0 else 0.)
                add(ARCH, at(start, sign * (width + .03) / 2), yaw, arch_scale, .13)
            # Run a chord between each pair of supports. Embed the ends
            # in the jambs and shafts, keeping both arch passages clear.
            pins = [at(start, width - .65)]
            edge = math.atan(width / radius)
            for i in range(1, count + 1):
                angle = start + edge + i * (pitch - 2 * edge) / (count + 1)
                center = at(angle)
                add(TOWER, center, -angle, post_scale, post_sink)
                tower = sections[-1]
                top = tower['position'][1] + post_y * models[TOWER]['ModelAabbMax']['Y']
                turn = tower['rotation']
                pos = api.static_props.fit(models[CAP], center, top + .015, turn, cap_scale, api)
                cap = place(scene, CAP, f'{CAP}/{tower["hash"]}', pos, turn, cap_scale, used, srts, api)
                caps.append(dict(cap, pillar=tower['hash'], ring=ring, actor=CAP))
                pins.append(center)
            pins.append(at(start + pitch, .65 - width))
            for (x, z), (u, v) in zip(pins, pins[1:]):
                span = math.hypot(u - x, v - z)
                add(FENCE, [(x + u) / 2, (z + v) / 2], -math.atan2(v - z, u - x),
                    [span / 12.6328125, 1.55, 1.5], .16)

                if ring == 'inner':
                    # Use the same jamb-to-shaft endpoints as the fence,
                    # never a chord through either half of a gate.
                    infill.append(panel(scene, tile_model, f'Inner/{len(infill)}',
                                        [(x + u) / 2, (z + v) / 2], level + clearance, span,
                                        height - clearance - .50,
                                        -math.atan2(v - z, u - x), used, srts, api, quarter_turn=True))

    return dict(sources=sources, sections=sections, caps=caps, height_m=height, infill=infill)
