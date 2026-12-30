"""The twin approaches below Duality Peak, with opposed curves and a shared rock tunnel."""

import itertools
import math
import random

import ash_approach
import community_hall as hall
import hike_edges
import hike_forest
import hike_layout as layout
import hike_trail
import island_flowers
import snow_bank
import snow_crags
import snow_models as art
import snow_relief
import stone_passage as stone
from lake_details import place

START = 'FountainTrail'
GATE = stone.Portal(-70.0, 51.765, 168.0, math.pi / 2, stone.PASS.scale)
MOUTH = (-30.0, 61.625, 136.0)
BORE = 'SnowMountain_EntryVault'
SILL = 'SnowMountain_EntrySill'
PINE = 'Land_ZoraFountain_Tree_A_04'
TIMBER = {
    PINE: 'SnowMountain_BankPine',
    'Land_ZoraRiver_FallenTree_A_04': 'SnowMountain_RiverLog',
    'Land_LakeHrl_FallenTree_A_02': 'SnowMountain_LakeLog',
    'Land_ZoraRiver_TreeDebris_A_01': 'SnowMountain_RiverBranch',
    'Land_ZoraRiver_TreeDebris_A_02': 'SnowMountain_LakeBranch',
}


def route(winter=True):
    gate = GATE if winter else ash_approach.GATE
    pieces = (
        snow_bank.Brook(3, 0),
        snow_bank.Brook(0, 1),
        snow_bank.Brook(1, 2.75),
        snow_bank.Brook(2, 2.5),
        layout.Piece(3, 0, -1),
        layout.Piece(4, 1.25, winter=True),
        layout.Piece(5, 1.5, winter=True),
        layout.Piece(6, 1, winter=True),
    )
    if not winter:
        pieces = tuple(ash_approach.Procession(p.style, p.rise, -p.turn) for p in pieces)
    stamps, end, heading = layout.stitch(
        'FountainTrail' if winter else 'BurialWalk',
        (gate.x, 51.625, gate.z),
        layout.EAST if winter else layout.WEST,
        pieces,
    )
    if end != MOUTH or heading != layout.NORTH:
        raise ValueError(f'The approach missed the tunnel at {end}')
    return stamps


def move_gate(door, actors, gate):
    """Turn a complete passage, including both sensors, the hammer seal and the seven backing stones."""
    turn = 1 if gate == GATE else -1
    backing = {rock['hash'] for rock in door['backing']}
    for item in (
        door,
        door['barrier'],
        door['barrier']['near'],
        door['approach'],
        door['request'],
        *door['backing'],
    ):
        x, y, z = item['position']
        # Pull the collar back and out from the carved arch stones. In
        # gate coordinates the relief extends nearly four metres sideways.
        if item['hash'] in backing:
            z += 1.65
            if abs(x - stone.PASS.x) > 2.0:
                x += math.copysign(2.1, x - stone.PASS.x)
        pos = [
            gate.x - turn * (z - stone.PASS.z),
            gate.y + y - stone.PASS.y,
            gate.z + turn * (x - stone.PASS.x),
        ]
        angles = [0.0, gate.yaw, 0.0]
        actors[item['hash']].update(Translate=pos, Rotate=angles)
        item.update(position=pos, rotation=angles)


def open_ridge(terrain, static, actors, put, winter):
    """Part the old south rim for the new bore and keep the summit intact."""
    prefix = 'SnowMountain_' if winter else 'BurntMountain_'

    def find(name, x, z):
        (record,) = (
            r
            for r in terrain['placements'][prefix + name]
            if abs(r['position'][0] - x) < 1 and abs(r['position'][2] - z) < 1
        )
        return record

    def shift(name, x, z, delta):
        record = find(name, x, z)
        record['position'] = [v + d for v, d in zip(record['position'], delta)]
        actors[record['hash']]['Translate'] = record['position']

    shift('BoulderSnow', -32, 138, (-13.0, -1.0, 0.0))
    shift('RangeCore', -16, 140, (10.0, 0.0, -5.0))
    if winter:
        # Replace the overhead boulder and two single-sided cliff sheets
        # with a continuous two-ended spur wrapping the passage.
        for name, x, z in (('RangeCore', -32, 141), ('Bluff4', -32, 136), ('Bluff6', -14, 135)):
            record = find(name, x, z)
            terrain['placements'][prefix + name].remove(record)
            static['Actors'].remove(actors.pop(record['hash']))
        shift('RangeCore', -137, 203, (-36.0, 0.0, 12.0))
        for name, x, z in [('Range4', -126, 190), ('Range5', -97, 259), ('Range5', -73, 232)]:
            shift(name, x, z, (0.0, 0.0, 48.0))
    else:
        shift('RangeCore', -32, 141, (2.0, 14.0, -12.0))
        shift('RangeCore', 9, 146, (10.0, 0.0, -12.0))
        shift('RangeCore', 20, 141, (6.0, 0.0, -5.0))

    # Split the pre-existing guard embedded in the old field at the
    # tunnel. The new trails are bounded entirely by visible stone.
    for face in (hall.PLAYER_BARRIER, hall.CAMERA_BARRIER):
        (guard,) = (g for g in terrain['placements'][face] if g['position'] == [0.0, 42.0, 131.0])
        guard.update(position=[-55.0, 42.0, 131.0], scale=[10.5, 42.0, 1.0])
        actors[guard['hash']].update(Translate=guard['position'], Scale=guard['scale'])
        put(face, (25.0, 42.0, 131.0), (25.5, 42.0, 1.0), moving=True)


def sill():
    """Two metres of apron between the final trail row and the original snowfield."""
    import snow_terrain as mt

    mesh, cells = art.Mesh(), []
    # The field uses a 3/64 m powder layer over its contact plane.
    # Split the apron at both sets of edge vertices to avoid T-junction gaps.
    row = sorted({0.0, 3.0, 7.0, *(x for x, _ in snow_bank.APRON)})
    row = [-x for x in row[:0:-1]] + row

    def vertex(x, field):
        if field:
            return x, mt.surface(MOUTH[0] + x, 134) - MOUTH[1], -2.0
        return x, mt.height(((0.0, 0.0), *snow_bank.APRON), abs(x)), 0.0

    for l, r in itertools.pairwise(row):
        points = [vertex(l, False), vertex(r, False), vertex(r, True), vertex(l, True)]
        a, b, c, d = points
        if a[1] + c[1] < b[1] + d[1]:
            points = points[1:] + points[:1]
        cells.append(points)
        mesh.quad(
            *[(x, y - z * art.SURFACE_LIFT / 2, z) for x, y, z in points],
            None,
            uv=[(256 + 31 * x, 230 + 100 * z) for x, y, z in points],
        )
    return mesh, cells


def tunnel(put, models, maps, tables, resource, raw, api, winter):
    import burnt_models

    prefix = 'SnowMountain_' if winter else 'BurntMountain_'
    sill_name, bore_name = (SILL, BORE) if winter else (prefix + 'EntrySill', prefix + 'EntryVault')
    atlas = art.ATLAS if winter else burnt_models.CINDERS
    mesh, cells = sill()
    bounds, shape = snow_relief.collision(cells, api)
    models[sill_name] = art.install(
        sill_name,
        mesh,
        [bounds],
        maps,
        tables,
        resource,
        raw,
        api,
        terrain_shape=shape,
        material=art.POWDER if winter else 'Material_Stone',
        atlas=atlas,
    )
    put(sill_name, MOUTH)
    # The existing cave builder runs along X. Rotate into the old northbound
    # path. Both ends are open and capped, with no transition volume inside.
    stations = [
        (-5.0, 0.53, 0.0, 2.84, 5.52),
        (-2.5, 0.7, -0.12, 2.88, 5.75),
        (0.0, 0.26, 0.05, 3.04, 5.45),
        (2.5, -0.05, 0.14, 2.84, 5.36),
        (4.65, -0.4, 0.0, 2.84, 5.52),
    ]
    # A flared cave lip can stick through the projecting voussoirs.
    # Terminate the tunnel inside the rear 40 cm of each arch.
    mesh, boxes = art.vault(stations, west=True, both=True, flare=False)
    models[bore_name] = art.install(
        bore_name, mesh, boxes, maps, tables, resource, raw, api, far=True, atlas=atlas
    )
    put(bore_name, (-30.0, 62.0, 130.0), angles=(0.0, -math.pi / 2, 0.0))
    # Use the open arch from the lake bridge, never the sealed rear wall
    # of the scene-change portal.
    for z, y, yaw in ((135.5, 61.65, 0.0), (124.1, 62.52, math.pi)):
        put(stone.ARCH, (-30.0, y, z), (1.45, 1.48, 0.78), (0.0, yaw, 0.0))
    for side in (-1, 1):
        for z, y, scale in [(125.0, 60.0, 1.48), (130.0, 59.0, 2.22), (135.0, 59.5, 1.74)]:
            x = -30.0 + side * (4.44 + 2.18 * scale)
            put(prefix + 'BoulderSnow', (x, y, z), (scale, scale * 1.94, scale))
    if not winter:
        return
    name = snow_crags.PASS_RIDGE
    mesh, pieces = snow_crags.pass_ridge()
    bounds, shape = snow_relief.solids(pieces, api)
    models[name] = snow_crags.install_crag(
        name, mesh, bounds, shape, maps, tables, resource, raw, api,
        atlas=snow_crags.ATLAS, painter=snow_crags.paint,
    )
    put(name, (-30.0, 62.0, 129.8))
    # Recess the smaller opening behind the arrival arch's dressed face.
    put(name, (GATE.x - 4.1, GATE.y, GATE.z), (0.82, 0.83, 0.88), (0.0, GATE.yaw, 0.0))
    put('SnowMountain_Icicles', (-28.36, 67.18, 130.3), (0.55,) * 3)
    put('SnowMountain_Icicles', (-31.66, 66.58, 132.7), (0.41,) * 3)


def woods(put, stamps, sections, raw, scene_path, api, maps, tables, resource, models):
    """Graduate from the unfrozen Fountain's wood to frosted pines and ice."""
    path = scene_path('ZoraFountain_Child', 'Dynamic')
    donors = {r['Gyaml']: r for r in api.byml.loads(raw(path))['Actors']}
    sources = {}
    rng = random.Random(305)

    def fountain(name, pos, size=1.0, slope=None, *, yaw=None):
        donor = donors[name]
        sources[name] = {'source_actor': name, 'source_scene': path, 'source_hash': int(donor['Hash'])}
        # The Fountain bakes these bodies into its own scene. Bind their
        # local meshes to fixed actors here, including both sloping logs.
        if name in TIMBER:
            actor = TIMBER[name]
            if actor not in models:
                files, info = api.static_props.make(
                    actor, name, name + '__Physical', tables, resource, raw, api,
                    instance_headroom=128 * 1024, radii=dict(calc=78., display=138., load=164.))
                maps.update(files)
                models[actor] = info | sources[name]
            name = actor
        angles = (0.0, rng.uniform(-math.pi, math.pi) if yaw is None else yaw, 0.0)
        if slope is not None:
            angles = api.matrix_euler(api.matmul(api.euler_matrix(slope), api.euler_matrix(angles)))
        put(name, pos, (size,) * 3, angles, moving=True)

    for i, stamp in enumerate(stamps):
        section = sections[stamp.piece]

        def ground(side, station, width, radius=0.0, stamp=stamp, section=section):
            p = section.bank_point(station, side * width)
            height = hike_forest.footing(section, p, radius) if radius else p[1]
            return stamp.world((p[0], height, p[2]))

        for side in (-1, 1):
            # Leave the inner bank of the tight turn open for the camera.
            if side == stamp.piece.turn:
                continue
            waterside = side > 0 and i in (0, 1, 4)
            for d in (2, 6):
                size = rng.uniform(0.53, 0.87)
                width = rng.uniform(6.7, 7.0) if waterside else rng.uniform(5.25, 6.35)
                if (i, side, d) == (0, 1, 2):
                    rng.uniform(-math.pi, math.pi)  # Keep the other trees' rotations and spacing.
                    continue
                # The first pine on the right facing the arrival gate
                # stands in the recess beyond the rock rib.
                station = d
                if (i, side, d) == (0, -1, 2):
                    station, width = 3, 6.65
                if (i, side, d) == (1, 1, 6):
                    # The outcrop runs along the trail. Clear the bark as
                    # well as advancing the original fourth pine by 50 cm.
                    x, _, z = section.bank_point(d, width)
                    x -= .65
                    z -= .5
                    y = hike_forest.footing(section, (x, section.surface(x, z), z), .63 * size)
                    point = stamp.world((x, y, z))
                else:
                    point = ground(side, station, width, 0.63 * size)
                if i < 5 or (i == 5 and side < 0 and d == 2):
                    fountain(PINE, point, size)
                else:
                    yaw = rng.uniform(-math.pi, math.pi)
                    if i == 7 or (side < 0 and i == 6):
                        continue
                    put(
                        'SnowMountain_FrostTree',
                        point,
                        (size,) * 3,
                        (0.0, yaw, 0.0),
                    )
            if i < 6:
                for d in (1, 5) if waterside else (1, 3, 5, 7):
                    point = ground(side, d, 6.66 if waterside else rng.uniform(3.35, 4.85))
                    point[1] -= 0.045
                    size = rng.uniform(0.8, 1.54)
                    put(island_flowers.WHITE, point, (size,) * 3, (0.0, rng.uniform(-math.pi, math.pi), 0.0))
                for d in (2, 5):
                    # Moss spans the slope. Fit a plane across the patch before
                    # spinning it about the surface normal, including on the bend.
                    x, y, z = section.bank_point(d, side * (6.54 if waterside else rng.uniform(4.65, 5.3)))
                    size = rng.uniform(0.7, 1.15)
                    radius = 0.8 * size
                    dx = (section.surface(x + radius, z) - section.surface(x - radius, z)) / (2 * radius)
                    dz = (section.surface(x, z + radius) - section.surface(x, z - radius)) / (2 * radius)
                    dx, dz = layout.rotate(dx, dz, stamp.heading)
                    roll = math.atan(dx)
                    slope = (-math.atan(dz * math.cos(roll)), 0.0, roll)
                    point = stamp.world((x, y - 0.13 * size, z))
                    fountain('Land_Zora_MossDetailParts_A_01', point, size, slope)
            if i in (0, 2, 4):
                point = ground(side, 4, 3.6)
                point[1] += 0.76
                fountain('EftLoc_HrlField_Firefly_02' if side > 0 else 'EftLoc_Insects_Fly_00', point)
            if i >= 4:
                point = ground(side, 5 if i == 7 else 4, 6.45 if waterside else 5.3)
                point[1] -= 0.48
                size = (0.38, 0.51, 0.73, 0.68)[i - 4]
                put('SnowMountain_BlueIce', point, (size,) * 3, (0.0, 0.46 * side, 0.0))
    # Two smaller pines frame the snowy mouth. Offset along the trail
    # to leave the last ice outcrops and the carved jambs clear.
    last = stamps[-1]
    bank = sections[last.piece]
    for d, offset, size in ((2, -5.25, 0.36), (1, 3.85, 0.41)):
        x, y, z = bank.bank_point(d, offset)
        y = hike_forest.footing(bank, (x, y, z), 0.63 * size)
        put('SnowMountain_FrostTree', last.world((x, y, z)), (size,) * 3)
    water = snow_bank.springs(put, fountain, stamps, sections, maps, tables, resource, raw, api)
    return sources, water


def add(lake, shared, resource, raw, scene_path, api):
    # Landscape cloned the seven pass rocks into the ash terrain. Match
    # those records while both ridges still use the original coordinates.
    import snow_mountain as snow

    report = lake['report']
    ash = report['burnt_mountain']
    original = report['snow_mountain']['gates']['routes'][snow.AREA]['backing']
    stones = ash['terrain']['placements']['BurntMountain_BoulderSnow']
    for source in original:
        (rock,) = (r for r in stones if r['position'] == source['position'])
        ash['door']['backing'].append(rock)
    for winter in (True, False):
        lower_trail(lake, shared, resource, raw, scene_path, api, winter)


def lower_trail(lake, shared, resource, raw, scene_path, api, winter):
    import burnt_mountain as ash
    import farore_well
    import hike_finish
    import hike_scenery
    import snow_mountain as snow
    import the_hike

    maps, report = lake['maps'], lake['report']
    area = snow.AREA if winter else ash.AREA
    peak = report['snow_mountain' if winter else 'burnt_mountain']
    terrain = peak['terrain']
    paths = [scene_path(area, layer) for layer in ('Static', 'Dynamic')]
    static, dynamic = [api.byml.loads(maps[path]) for path in paths]
    actors = {a['Hash']: a for scene in (static, dynamic) for a in scene['Actors']}
    starts = api.byml.loads(shared[farore_well.START_POSITIONS])
    tables = {k: api.byml.loads(shared[k]) for k in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO)}

    # Preserve the summit and the eye's arrival, moving only the two
    # external entrances and their existing seal / transition logic.
    gate = GATE if winter else ash_approach.GATE
    move_gate(peak['gates']['routes'][area] if winter else peak['door'], actors, gate)
    stamps = route(winter)
    # The first section is level on both trails. Use the same height as its collision.
    pos = [gate.x + (5.6 if winter else -5.6), stamps[0].origin[1], gate.z]
    angles = [0.0, gate.yaw, 0.0]
    # Keep the original inner starts for the lower ride. External travel
    # and the map arrows use the new starts at the outer gates.
    start = START if winter else ash.BURIAL_WALK
    if winter:
        template = actors[peak['arrival']]
    else:
        (template,) = (a for a in dynamic['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == ash.FOOT)
    arrival = farore_well.place_start(
        starts[area], start, area + '/' + start, static, dynamic, pos, angles, api, template=template
    )
    if winter:
        starts[area][''] = dict(starts[area][START])
    ids = farore_well.identity((static, dynamic))
    placements, models = {}, {}

    def put(name, center, size=(1.0,) * 3, angles=(0.0,) * 3, *, moving=False):
        items = placements.setdefault(name, [])
        scene = dynamic if moving else static
        record = place(
            scene,
            name,
            f'{area}/Trail/{name}/{len(items)}',
            list(map(float, center)),
            list(map(float, angles)),
            list(map(float, size)),
            *ids,
            api,
        )
        if moving and name not in (hall.CAMERA_BARRIER, hall.PLAYER_BARRIER):
            scene['Actors'][-1].pop('Bakeable')
        if name == snow_bank.WATER:
            scene['Actors'][-1]['Dynamic'] = {'WaterFogType': 2}
        items.append(record)
        return dict(record, actor=name)

    open_ridge(terrain, static, actors, put, winter)
    sections = snow_bank.sections(stamps, snow_bank.Shelf if winter else ash_approach.Verge)
    for i, stamp in enumerate(stamps):
        piece = stamp.piece
        atlas = snow_bank.paint(i, sections, maps, raw)
        models[piece.name] = the_hike.install_piece(
            sections[piece],
            sections,
            tables,
            maps,
            resource,
            raw,
            api,
            atlas=atlas,
            material=art.POWDER if winter and piece.style == 6 else 'Material_Stone',
        )
        put(piece.name, stamp.origin, angles=stamp.rotation)
    edges = hike_edges.protect(stamps, sections, static, dynamic, ids, api, area=area)
    tunnel(put, models, maps, tables, resource, raw, api, winter)
    if winter:
        # Lower the hollow to clear the wider spring beds and both banks.
        # Keep the exposed floor on the snowy portion of the valley texture.
        floor = 'SnowMountain_EntryWood'
        mesh, origin = hike_trail.forest_floor(
            stamps, sections, lambda x, z, y: min(55.0, y - 2.25), snow_origin=256
        )
        models[floor] = art.install(
            floor,
            mesh,
            [],
            maps,
            tables,
            resource,
            raw,
            api,
            far=True,
            atlas=hike_finish.VALLEY,
            normal_map=hike_finish.VALLEY_NORMAL,
        )
        path = models[floor]['model']
        maps[path] = hike_finish.opaque_terrain(maps[path])
        put(floor, origin)
        sources, water = woods(put, stamps, sections, raw, scene_path, api, maps, tables, resource, models)
        snow_bank.ridge(put, tables, api)
        drifts = hike_scenery.snowdrifts(put, stamps, sections, tables, api, frame_arch=True)
        # Keep the north edge of the snow volume at -200. Flakes start
        # past the elbow, leaving the green entry and the insects clear.
        weather = peak['ambience'][0]
        if weather['actor'] != 'SnowMountain_CameraSnow':
            raise ValueError('Missing snow volume')
        weather.update(position=[0.0, 126.0, -24.0], scale=[340.0, 300.0, 352.0])
        actors[weather['hash']].update(Translate=weather['position'], Scale=weather['scale'])
        details = dict(sources=sources, water=water, drifts=drifts)
    else:
        details = ash_approach.cemetery(put, stamps, sections, maps, tables, resource, raw, scene_path, api)
        peak['trails']['inscriptions'][snow.book.VERSE] = details['inscription']
        ash_approach.ridge(put, tables, api)
    peak['approach'] = {
        'arrival': arrival,
        'landing': starts[area][start],
        'models': models,
        'placements': placements,
        **details,
        'edges': edges,
        'length_m': sum(s.piece.length for s in stamps),
        'camera_bodies': art.camera_collision(models, maps, resource, api),
    }
    peak['intro'] = snow.peak_intro.place_intro(area, static, ids, maps, resource, api)
    for path, scene in zip(paths, (static, dynamic)):
        maps[path] = api.byml.dumps(scene)
    for path, rows in (*tables.items(), (farore_well.START_POSITIONS, starts)):
        if isinstance(rows, list):
            rows.sort(key=lambda r: r['__RowId'])
        old = shared[path]
        shared[path] = api.byml.dumps(rows)
        resource.need(path, resource.get(path) + max(0, len(shared[path]) - len(old)) + 8192)
