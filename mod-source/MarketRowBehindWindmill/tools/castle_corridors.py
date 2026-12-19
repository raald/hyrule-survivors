"""Grand side galleries, stone dividers and royal alcoves for the private castle."""
import math
import struct

import castle_exhibits as exhibits
import castle_furnishings as furnishings
import castle_trial as trial
import castle_floor as floor_asset
import character_talk as talk
import castle_royal_entry as royal
import pond_playarea as hall
import pond_round
from light_temple_decor import ACTORS as TEMPLE_DECOR
import waystone_travel as travel


TAG = 'HyruleCastle_Inside'
PANEL = TAG + '_StonePanel'
BRICK = TAG + '_BrickPanel'
FRAME = TAG + '_OrganArch'
DOOR = TAG + '_OrganDoor'
HANDLE = TAG + '_OpenCastleDoor'
DECK = TAG + '_WingDeck'
COLUMN = TAG + '_GalleryColumn'
COLUMN_PLANTER = TAG + '_ColumnPlanter'
COLUMN_MODEL = f'Model/Land_HrlCity_ShopMedicine_Inside.{COLUMN_PLANTER}.bfres.zs'
COLUMN_ALBEDO = 'Mt_Body_Stone_Trim_Alb'
COLUMN_TEXTURE = f'Tex/{COLUMN_ALBEDO}.bntx.zs'
COLUMN_RGB = (185, 178, 165)  # Warm stone, near the previous sRGB 178 luminance
COLUMN_VASE = 'CmnTex_Map_CityPropsSet_Land_HrlCity_ShopMedicine_inside_vase'
COLUMN_LOD = 1
LAMP = TEMPLE_DECOR['Chandelier']
COLUMN_SOURCE = 'Land_GreatFairyFountain_Pillar_A_01'
LAMP_SOURCE = 'Land_ForestTemple_Lamp_C_01'
# The room finishes are visual only. Keep the floor slabs, window seals
# and solid roof decks independent of the shapes of the decorative models.
FOREST_ARCH = TAG + '_ForestArch'
BALLROOM_TILE = TAG + '_GanonTile'
BALLROOM_CEILING = TAG + '_GanonCeiling'
WOOD_PANEL = TAG + '_ForestPedestal'
FINISHES = (FOREST_ARCH, BALLROOM_TILE, BALLROOM_CEILING, WOOD_PANEL)
RELIEF = .035
DECK_THICKNESS = .22
PACK_ACTORS = (PANEL, BRICK, FRAME, DOOR, HANDLE, DECK, COLUMN, COLUMN_PLANTER, *FINISHES, *trial.PACK_ACTORS,
               *furnishings.PACK_ACTORS, *exhibits.PACK_ACTORS)
GANON_FLOOR = ('Obj_InsideGanonCastle_BrokenFloor_A_01',
               'Banc/InsideGanonCastle/InsideGanonCastle_Static.bcett.byml.zs', 12725936198988656586)
DONORS = {
    FOREST_ARCH: ('Land_ForestTemple_Arch_A_02', 'Banc/ForestTemple/ForestTemple_Dynamic.bcett.byml.zs',
                  11870182210203191235),
    BALLROOM_TILE: GANON_FLOOR,
    BALLROOM_CEILING: GANON_FLOOR,
    WOOD_PANEL: ('Land_ForestTemple_TBoxPedestal_A_01', 'Banc/ForestTemple/ForestTemple_Dynamic.bcett.byml.zs',
                 3225366418172461643),
    BRICK: ('Land_WaterTemple_DecoBrickWall_A_01', 'Banc/WaterTemple/WaterTemple_Dynamic.bcett.byml.zs',
            16814221437361620631),
    DECK: (hall.FLOOR_SOURCE, 'Banc/ShadowTemple/ShadowTemple_Dynamic.bcett.byml.zs', hall.FLOOR_HASH),
    PANEL: ('Land_SpiritTemple_ModuleWall_B_01', 'Banc/SpiritTemple/SpiritTemple_Dynamic.bcett.byml.zs',
            14869488769093919149),
    FRAME: ('Land_ForestTemple_DoorFrame_C_01', 'Banc/ForestTemple/ForestTemple_Dynamic.bcett.byml.zs',
            8183890276968571378),
    DOOR: ('Obj_ForestTemple_SwitchShutter_A_04', 'Banc/ForestTemple/ForestTemple_Static.bcett.byml.zs',
           11429592239509371885),
}
BANNER = 'MarketRowWindmill_LookoutBanner'
CREST = 'LakeHyliaHousing_LabEmblem'
CANDLE = 'Land_HrlCastle_CandleStick_A_01'
DRESSING = {
    BANNER: 'Land_HyruleCastle_Courtyard_BlueFlag_A_02',
    CREST: 'Land_HrlField_Emblem_A_01',
    CANDLE: CANDLE,
}


def configure_entry(chart):
    from evfl.util import make_index

    event = travel.EventGraph(chart)
    departure = pond_round.change_scene(event, 'ExitToCastleGrounds', royal.STOCK, royal.START_OUTSIDE,
                                        boot=talk.event_name(TAG + '_Arrival'))
    chart.entry_points[0].main_event = make_index(departure)
    chart.actors.pop(0)


def compile_assets(destination):
    # This is the Forest Temple door's appearance, not its boss-key or dungeon-room logic.
    hall.compile_door(HANDLE, destination, (), configure_entry, action=talk.OPEN_ACTION)


def attach_prop_ai(output, name, binary, resource, api):
    """Attach a private display adjustment to a castle prop without editing its donor."""
    path = f'Pack/Actor/{name}.pack.zs'
    pack = api.zstool.Sarc(output[path])
    members = {key: pack.read(key) for key in pack.names()}
    actor = api.paths(name)['actor']
    root = api.byml.loads(members[actor])
    ai = f'AI/{name}.root.ainb'
    info = f'AI/AIInfo/{name}.engine__actor__AIInfo.bgyml'
    members[ai] = binary
    members[info] = api.byml.dumps({'RootAIRef': f'Work/AI/Root/{name}.root.ain'})
    root['Components']['AIInfoRef'] = '?' + info
    members[actor] = api.byml.dumps(root)
    output[path] = api.zsmod.sarc_pack(members)
    for key in (actor, ai, info):
        resource.need(key, len(members[key]) + 8192)
    resource.need(path, len(output[path]) + 65536)


def fixed_columns(tables, resource, raw, api, radii, headroom):
    from light_temple_echo import Graph

    output, asset = api.static_props.make(COLUMN, COLUMN_SOURCE, COLUMN_SOURCE + '__Physical',
                                          tables, resource, raw, api, radii=radii, instance_headroom=headroom)
    graph = Graph(talk.graph(f'AI/{COLUMN}.root.ainb', 'Root'), api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs')))
    graph.nodes.clear()
    graph.native('Common.event.root', 'OneShotEventActorSetModelLodManual', LodLevel=COLUMN_LOD)
    attach_prop_ai(output, COLUMN, graph.binary(), resource, api)
    return output, dict(asset, lod_level=COLUMN_LOD, source_scene='Banc/HyruleCastle/HyruleCastle_Dynamic.bcett.byml.zs',
                        source_hash=9562142530894117644)


def column_texture(texture):
    """Fill an existing single-image ASTC layout with opaque warm stone."""
    import castle_cat

    # Use just the layout of the known 8x8 sRGB texture. A constant-color
    # ASTC block works at every mip, regardless of the console's tile order.
    data = bytearray(castle_cat.map_albedo(texture, castle_cat.ALBEDO, COLUMN_ALBEDO, (2, 3, 4)))
    table, = struct.unpack_from('<Q', data, 0x28)
    info, = struct.unpack_from('<Q', data, table)
    fmt, = struct.unpack_from('<I', data, info + 0x1c)
    size, = struct.unpack_from('<I', data, info + 0x50)
    levels, = struct.unpack_from('<Q', data, info + 0x70)
    start, = struct.unpack_from('<Q', data, levels)
    # BRTD also includes padding up to the relocation table.
    reloc, = struct.unpack_from('<I', data, 0x18)
    if (fmt != 0x3406 or not size or size % 16 or data[start - 16:start - 12] != b'BRTD'
            or start + size > reloc or data[reloc:reloc + 4] != b'_RLT'):
        raise ValueError('Unexpected column texture layout')
    # LDR void-extent block, followed by four unsigned 16-bit components.
    rgb = [channel * 257 for channel in COLUMN_RGB]
    block = bytes.fromhex('fc fd ff ff ff ff ff ff') + struct.pack('<4H', *rgb, 65535)
    data[start:start + size] = block * (size // 16)
    return bytes(data)


def install_column_trim(pot, maps, tables, resource, raw, api):
    import bfres
    import castle_cat

    try:
        template = raw(castle_cat.STOCK_TEXTURE)
    except FileNotFoundError:
        template = raw(castle_cat.STOCK_TEXTURE.removesuffix('.zs'))
    maps[COLUMN_TEXTURE] = column_texture(template)
    resource.need(COLUMN_TEXTURE, len(template) + 65536)

    # Keep the vase normal map, relief, material and geometry.
    fres = bfres.Fres(maps[pot['model_path']])
    model = fres.model()
    if model.name != pot['model_actor']:
        raise ValueError('Unexpected apothecary planter model')
    model.replace_albedo('Mt_' + COLUMN_VASE, COLUMN_VASE + '_Alb', COLUMN_ALBEDO)
    fres.rename_model(COLUMN_PLANTER)
    maps[COLUMN_MODEL] = fres.build()
    resource.need(COLUMN_MODEL, max(resource.get(pot['model_path']), len(maps[COLUMN_MODEL]) + 65536))

    path = f'Pack/Actor/{COLUMN_PLANTER}.pack.zs'
    pack = api.zstool.Sarc(maps[path])
    files = {key: pack.read(key) for key in pack.names()}
    key = api.paths(COLUMN_PLANTER)['model']
    binding = api.byml.loads(files[key])
    files[key] = api.byml.dumps(dict(binding, FmdbName=COLUMN_PLANTER))
    maps[path] = api.zsmod.sarc_pack(files, like=maps[path])
    resource.need(key, len(files[key]) + 8192)
    resource.need(path, len(maps[path]) + 65536)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == COLUMN_PLANTER)
    row['FmdbName'] = COLUMN_PLANTER


def prepare(maps, tables, resource, raw, api, *, lab_enabled, surface_depth):
    from lake_details import make_runtime_actor
    from light_temple_decor import REPEATED_PROP_HEADROOM

    byml, fmt = api.byml, api.fmt
    models = {entry['__RowId']: entry for entry in tables[fmt.ACTORINFO]}
    radii = {'calc': 85., 'display': 100., 'load': 125.}
    original, assets = {}, {}
    fixed, assets[COLUMN] = fixed_columns(tables, resource, raw, api, radii, REPEATED_PROP_HEADROOM)
    maps.update(fixed)
    for actor, (source, path, source_hash) in DONORS.items():
        marker, = [a for a in byml.loads(raw(path))['Actors'] if a['Hash'] == source_hash and a['Gyaml'] == source]
        original[actor] = marker
        if actor in (PANEL, BRICK, DECK):
            # A fitted rectangular body keeps the pilasters and corner joins solid when retiled.
            model = models[source]
            slab = {edge: [model[f'ModelAabb{edge.title()}'][axis] for axis in 'XYZ'] for edge in ('min', 'max')}
            if actor == BRICK:
                # The instance squeezes local Z, including physics. Grow
                # the local collision box behind the same front plane by
                # the inverse factor so its world-space depth stays solid.
                face = slab['max'][2]
                slab['min'][2] = face + (slab['min'][2] - face) / surface_depth
            output, _, _ = make_runtime_actor(actor, source, None, tables, resource, raw, api, radii, slab_bounds=slab,
                                               instance_headroom=REPEATED_PROP_HEADROOM)
            pack_path, = output
            native = api.zstool.Sarc(output[pack_path])
            members = {name: native.read(name) for name in native.names()}
            shape_path = api.paths(actor)['shape']
            box = byml.loads(members[shape_path])
            box['Box'][0]['MaterialPresets'] = ['Material_Stone']
            members[shape_path] = byml.dumps(box)
            output[pack_path] = api.zsmod.sarc_pack(members, like=output[pack_path])
            resource.need(shape_path, len(members[shape_path]) + 8192)
            resource.need(pack_path, len(output[pack_path]) + 65536)
            item = dict(actor=actor, source_actor=source, collision_shape=shape_path,
                        physical=True, native_bounds=slab)
        elif actor in FINISHES:
            output, item = api.static_props.make(actor, source, None, tables, resource, raw, api,
                                                 radii=radii, instance_headroom=REPEATED_PROP_HEADROOM,
                                                 disable_depth_shadow=actor == BALLROOM_CEILING)
        else:
            output, item = api.static_props.make(actor, source, source + '__Physical',
                                                 tables, resource, raw, api, radii=radii)
        maps.update(output)
        assets[actor] = dict(item, source_scene=path, source_hash=source_hash)
    maps.update(hall.door_pack(HANDLE, tables, resource, raw, api, radii, open_box=True))
    trial_stock, trial_assets = trial.prepare(maps, tables, resource, raw, api, radii, lab_enabled=lab_enabled)
    return models, original, assets | trial_assets, trial_stock


def native_collision_bounds(source, resource, raw, api):
    """Read the bounds exposed by the stock shape headers, not guessed mesh vertices."""
    pack = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
    native = {}
    for kind in ('Physical', 'Airwall', 'StairSlope'):
        path = f'Phive/ShapeParam/{source}__{kind}.phive__ShapeParam.bgyml'
        shape = api.byml.loads(pack.read(path))
        mesh, = shape['PhshMesh']
        mesh = mesh['PhshMeshPath'].removeprefix('Work/').removesuffix('.phsh') + '.Nin_Ounce_NVN2.bphsh'
        if resource.get(mesh) <= 0:
            raise ValueError(f'Unregistered stock castle physics mesh {mesh}')
        native[kind] = dict(shape=path, mesh=mesh, bounds={
            edge: [shape['AutoCalc'][edge.title()][axis] for axis in 'XYZ'] for edge in ('min', 'max')
        })
    return native


def add(static, dynamic, source, floor, layout, stack, used, srts, maps, tables, resource, raw, api, *,
        gallery, gate_x, corridor_assets):
    from community_hall import CAMERA_BARRIER, PLAYER_BARRIER, place_barrier, place_camera_walls
    from lake_details import place

    config = layout['hall_prototype']
    dock = config['trial_landing']
    lab_enabled = dock['lab_enabled']
    finish = config['water_temple_finish']
    surface_depth = finish['surface_depth_ratio']
    if not 0. < surface_depth <= 1.:
        raise ValueError('Water Temple face depth must be positive and no larger than the collision depth')
    models, original, assets, trial_stock = prepare(maps, tables, resource, raw, api, lab_enabled=lab_enabled,
                                                   surface_depth=surface_depth)
    # Reuse the apothecary pot's model without its solid floor box. The
    # foliage is a separate actor and is never placed on these capitals.
    pot = corridor_assets['ApothecaryFloorPlanter']
    pot_model = models[pot['model_actor']]
    visual, trim = api.static_props.make(
        COLUMN_PLANTER, pot['actor'], None, tables, resource,
        lambda path: maps[path] if path in maps else raw(path), api,
        radii={'calc': 85., 'display': 100., 'load': 125.}, instance_headroom=0)
    maps.update(visual)
    install_column_trim(pot, maps, tables, resource, raw, api)
    assets[COLUMN_PLANTER] = dict(trim, model_path=COLUMN_MODEL, texture_path=COLUMN_TEXTURE,
                                  source_scene=pot['source_scene'],
                                  source_hash=pot['source_hash'])
    column_planters = {}
    x, _, z = source['Translate']
    pivot = [x, floor, z]
    outer, inner = layout['side_offsets_x']
    back_v, hall_front, end_v = layout['gallery_edges_z']
    height = config['wall_height']
    depth = config['wing_depth']
    setback = config['wall_setback_m']
    wing_min, wing_max = config['wing_z']
    entry_min, entry_max = config['entry_z']
    center_v = (wing_min + wing_max) / 2
    cap = config['gallery_cap']
    alcove = config['alcoves']
    bay_a, bay_b = alcove['span_u']
    mouth_a, mouth_b = alcove['mouth_u']

    def at(local):
        return [a + b for a, b in zip(pivot, local, strict=True)]

    def size(model):
        return [model['ModelAabbMax'][axis] - model['ModelAabbMin'][axis] for axis in 'XYZ']

    def fit(scene, actor, label, model, spot, rotation, scale):
        position = api.static_props.fit(model, spot[::2], spot[1], rotation, scale, api)
        placed = place(scene, actor, f'{TAG}/Corridors/{label}', position, rotation, scale, used, srts, api)
        return dict(placed, actor=actor, bounds=api.market_groups.bounds(model, rotation, scale, position, api))

    def extent(items):
        return ([min(p['bounds']['min'][axis] for p in items) for axis in range(3)],
                [max(p['bounds']['max'][axis] for p in items) for axis in range(3)])

    walls, camera_boxes, turned_camera, columns = {}, {}, {}, {}

    def wall(label, a, b, *, actor=BRICK, faces=(-1, 1), h=None, thickness=None, base=0., original_span=None,
             sink_to_fit=False, panel_count=None):
        dx, dz = (end - start for start, end in zip(a, b, strict=True))
        length = math.hypot(dx, dz)
        if length <= 0.:
            raise ValueError(f'Zero-length wall run for {label}')
        model = models[DONORS[actor][0]]
        # Refitting a window scales the original panels without creating
        # or dropping actors if the new span crosses a brick-pitch boundary.
        span = abs(original_span) if original_span is not None else length
        steps = panel_count or (math.ceil(span / config['brick_pitch']) if actor == BRICK else 1)
        pitch = length / steps
        thickness = config['wall_depth'] if thickness is None else thickness
        yaw = math.atan2(-dz, dx)
        normal = (-dz / length, dx / length)
        brick = actor == BRICK
        wall_h = height if h is None else h
        leaf_depth = thickness / len(faces)
        depth_ratio = surface_depth if brick else 1.
        scale = [dest / native for dest, native in zip((pitch, wall_h, leaf_depth * depth_ratio),
                                                       size(model), strict=True)]
        if sink_to_fit:
            # Keep each brick face at its native aspect. Bury the excess
            # below the floor while keeping the top at its intended height.
            scale[1] = scale[0]
            base += wall_h - size(model)[1] * scale[1]
            if base > 0.:
                raise ValueError(f'Natural brick panel stops above the floor at {label}')
        offsets = {side: side * (leaf_depth / 2 if len(faces) == 2 else 0.) for side in faces}
        collision_model = {f'ModelAabb{edge.title()}': dict(zip('XYZ', v, strict=True))
                           for edge, v in assets[actor]['native_bounds'].items()}
        panels = walls[label] = []
        for i in range(steps):
            u = (i + .5) / steps
            for side in faces:
                # Keep the thin, upright face at the original lip plane
                # without shifting the full-depth wall behind it.
                offset = offsets[side] + side * leaf_depth * (1. - depth_ratio) / 2
                center = at([a[0] + dx * u + normal[0] * offset, base, a[1] + dz * u + normal[1] * offset])
                face_yaw = yaw if side == 1 else yaw + math.pi
                rotation = [0., face_yaw, 0.]
                panel = fit(static, actor, f'Wall/{label}/{i}/{side}', model, center, rotation, scale)
                if brick:
                    panel['visual_bounds'] = panel['bounds']
                    panel['bounds'] = api.market_groups.bounds(collision_model, rotation, scale, panel['position'], api)
                panels.append(panel)
        if dx and dz:
            # One existing camera box continues to cover both skins,
            # including the wall volume between their facing surfaces.
            spot = at([(a[0] + b[0]) / 2, base, (a[1] + b[1]) / 2])
            box = ([-length / 2, 0., min(offsets.values()) - leaf_depth / 2],
                   [length / 2, wall_h, max(offsets.values()) + leaf_depth / 2])
            camera = place_barrier(dynamic, CAMERA_BARRIER, f'{TAG}/Corridors/Camera/{label}',
                                   box, used, srts, api, frame=(spot, [0., yaw, 0.]))
            # Report both the true oriented box and its broad world bounds.
            local_model = {f'ModelAabb{edge}': dict(zip('XYZ', v, strict=True))
                           for edge, v in zip(('Min', 'Max'), box, strict=True)}
            turned_camera[label] = dict(camera, local_bounds=camera['bounds'], origin=spot,
                                        bounds=api.market_groups.bounds(local_model, camera['rotation'],
                                                                         [1.] * 3, spot, api))
        else:
            camera_boxes[label] = extent(panels)
            if sink_to_fit:
                camera_boxes[label][0][1] = floor
        return panels

    def bands(low, high, *, pitch_multiplier=1.):
        count = math.ceil((high - low) / (config['roof_floor_pitch'] * pitch_multiplier))
        edges = [low + (high - low) * i / count for i in range(count + 1)]
        return zip(edges, edges[1:])

    def tile(actor, label, bx, bz, bottom, thickness, *, inverted=False):
        model = models[hall.FLOOR_SOURCE if actor == floor_asset.PAVING else DONORS[actor][0]]
        span = (bx[1] - bx[0], thickness, bz[1] - bz[0])
        scale = [v / native for v, native in zip(span, size(model), strict=True)]
        return fit(static, actor, label, model, at([sum(bx) / 2, bottom, sum(bz) / 2]),
                   [math.pi if inverted else 0., 0., 0.], scale)

    def tiles(label, bounds_x, bounds_z, *, roof=None, top=0., finish=None):
        layer = 'Ceiling' if roof is not None else 'Floor'
        actor = DECK if roof is not None else finish or floor_asset.PAVING
        thickness = RELIEF if finish else DECK_THICKNESS
        bottom = roof if roof is not None else top - thickness
        inverted = roof is not None or finish == BALLROOM_TILE
        return [tile(actor, f'{layer}/{label}/{i}/{j}', bx, bz, bottom, thickness, inverted=inverted)
                for i, bx in enumerate(bands(*bounds_x)) for j, bz in enumerate(bands(*bounds_z))]

    def library_ceiling(decks):
        # Mount the decorative faces 6 mm below the original solid deck.
        panels = []
        for i, deck in enumerate(decks):
            lo, hi = (deck['bounds'][edge] for edge in ('min', 'max'))
            bx, bz = (lo[0] - x, hi[0] - x), (lo[2] - z, hi[2] - z)
            if wing_min < sum(bz) / 2 < wing_max:
                # The chandeliers hang on the middle seam. Move just the
                # interior edges toward the shelves, keeping the alcoves fixed.
                shift = (bz[1] - bz[0]) / 2
                bz = (max(wing_min, bz[0] - shift),
                      wing_max if math.isclose(bz[1], wing_max) else bz[1] - shift)
            panels.append(tile(WOOD_PANEL, f'CeilingFinish/West/{i}', bx, bz, height - RELIEF - .006, RELIEF,
                               inverted=True))
        return panels

    def ballroom_grid(start):
        # Match the six columns of the original solid roof. Use their
        # width on both axes, with a row centered on the chandelier line
        # instead of a seam. The two outside half rows run under the walls.
        columns = list(bands(start, depth))
        pitch = columns[0][1] - start
        half_rows = math.ceil((wing_max - center_v) / pitch - .5)
        reach = math.ceil((wing_max - center_v + alcove['depth']) / pitch - .5)
        for i, (a, b) in enumerate(columns):
            # Continue the same grid through the alcove mouths, without
            # laying a second surface over the back and front rows.
            rows = reach if a < bay_b and b > bay_a else half_rows
            for j in range(-rows, rows + 1):
                bz = center_v + (j - .5) * pitch, center_v + (j + .5) * pitch
                yield f'{i}/{j}', (outer + a, outer + b), bz

    def entrance_grid(sign, start):
        # Four half-ballroom squares span the two stones along the gallery
        # wall and the crossing into the wing. Work back from the jamb so
        # that the motifs meet at the same seam on either side of the post.
        a, b = next(bands(start, depth))
        pitch = (b - a) / 2
        edge = outer + start
        join = edge - 4 * pitch
        side = 'Left' if sign < 0 else 'Right'
        corner, stones = [], []

        def square(i, j, actor):
            u, v = join - i * pitch, hall_front + j * pitch
            bx = sorted((sign * (u - pitch), sign * u))
            label = f'Floor/{side}Threshold/{i}/{j}'
            return tile(actor, label, bx, (v, v + pitch), -RELIEF, RELIEF)

        # Keep the last cell below the center window. On later rows that
        # cell sat entirely in the yard. Continue the pattern one column
        # into the parquet instead, past the gallery post.
        rows = round((layout['corner_start_z'] - hall_front) / pitch)
        for j in range(rows):
            first, stop = (0, rows + 1) if j == 0 else (-1, rows - j)
            corner.extend(square(i, j, BALLROOM_TILE) for i in range(first, stop))

        # Carry the two stones along the gallery wall across the opening.
        # Extra rows run under the checkerboard lip and the far wall.
        back_rows = round((hall_front - wing_min) / pitch)
        front_rows = math.ceil((wing_max - hall_front) / pitch)
        for j in range(-back_rows, front_rows):
            stones.extend(square(i, j, floor_asset.PAVING) for i in (-4, -3))
        stones.append(square(-1, 0, floor_asset.PAVING))
        stones.extend(square(-2, j, floor_asset.PAVING) for j in range(rows))
        return corner, stones, hall_front - back_rows * pitch

    def column(label, spot, diameter, top):
        model = models[COLUMN_SOURCE]
        width, model_height, model_depth = size(model)
        offsets = stack['offset_fractions']
        visible = offsets[-1] + 1. - stack['concealed_top_fraction']
        scale = [diameter / width, top / (model_height * visible), diameter / model_depth]
        parts = columns[label] = []
        for i, offset in enumerate(offsets):
            level = [spot[0], offset * model_height * scale[1], spot[1]]
            parts.append(fit(static, COLUMN, f'Column/{label}/{i}', model, at(level),
                             [math.pi if i % 2 else 0., 0., 0.], scale))
        # The full pillar bounds include the flared marble socket. The
        # patterned face is about 77% as wide in the castle reference.
        # Expose the rounded belly at the center of each face, clear of the corners.
        trim = config['column_planters']
        span = diameter * trim['face_fraction'] + 2 * trim['projection_m']
        # The wider, freestanding shafts expose both outside tips of the carving.
        if '/Colonnade/' in label:
            span += 2 * trim['colonnade_extra_projection_m']
        pots = column_planters[label] = []
        pw, ph, pd = size(pot_model)
        for i in range(0, len(parts) - 1, 2):
            lo = parts[i + 1]['bounds']['min'][1]
            hi = parts[i]['bounds']['max'][1]
            middle = (lo + hi) / 2
            # Keep the rims under the edges of the white band. The narrow
            # bases disappear inside the shaft beyond the brown patches.
            gap = (hi - lo) * trim['socket_fraction'] / 2 - trim['toward_joint_m']
            rise = (hi - lo) * trim['height_fraction'] + trim['extra_height_m']
            for side, angle in enumerate((0., math.pi)):
                bottom = middle - gap - rise if side == 0 else middle + gap
                center = [spot[0] + x, bottom, spot[1] + z]
                pots.append(fit(static, COLUMN_PLANTER, f'ColumnTrim/{label}/{i}/{side}', pot_model,
                                center, [angle, 0., 0.], [span / pw, rise / ph, span / pd]))
        # The capital is tucked through the ceiling, as in the Temple of Light.
        lo, hi = extent(parts)
        camera_boxes[label] = lo, [hi[0], floor + top, hi[2]]
        return label

    def shade(label, bx, bz, h):
        return place(static, 'IndoorAreaBox', f'{TAG}/Corridors/Shade/{label}',
                     at([sum(bx) / 2, -.15, sum(bz) / 2]), [0.] * 3,
                     [bx[1] - bx[0], h + .37, bz[1] - bz[0]], used, srts, api)

    def dress(label, face):
        lo, hi = (face['bounds'][edge] for edge in ('min', 'max'))
        face_x, face_z = (lo[0] + hi[0]) / 2, hi[2]
        face_width = hi[0] - lo[0]
        result = dict(wall=label, face=face['hash'], banners=[], candles=[], crests=[], lights=[])

        def mount(actor, role, nx, y, scale, standoff):
            model = models[DRESSING[actor]]
            depth_z = size(model)[2] * scale
            return fit(static, actor, f'Royal/{label}/{role}', model,
                       [face_x + nx * face_width, floor + y, face_z + depth_z / 2 + standoff],
                       [0.] * 3, [scale] * 3)

        for i, side in enumerate((-1, 1)):
            result['banners'].append(mount(BANNER, f'Banner/{i}', side * .256, .68, .525, .016))
            candle = mount(CANDLE, f'Candle/{i}', side * .081, 1.37, .44, -.045)
            result['candles'].append(candle)
            bot, top = (candle['bounds'][edge] for edge in ('min', 'max'))
            result['lights'].append(dict(name=f'{TAG}_RoyalCandle_{label.replace("/", "_")}_{i}',
                                         position=[(bot[0] + top[0]) / 2, top[1] + .045, top[2] + .07]))
            result['crests'].append(mount(CREST, f'Crest/{i}', side * .081, 2.36, .468, -.045))
        return result

    # Use the stock Airwall envelope for the pane height and depth. Its
    # collision mesh is registered but is not part of the local lookup dump.
    native = native_collision_bounds(source['Gyaml'], resource, raw, api)
    air = native['Airwall']['bounds']
    air_y = source['Translate'][1] - floor
    sill, head = air_y + air['min'][1], air_y + air['max'][1]
    enclosure = config['courtyard_enclosure']
    stone = enclosure['stone_depth']
    edge_x = layout['corner_inner_x']
    bend_v = layout['corner_start_z']
    window, = (a for scene in (static, dynamic) for a in scene['Actors']
               if a['Gyaml'] == 'Land_HrlCastle_GardenInside_B')
    window_box = api.market_groups.bounds(models[window['Gyaml']], window.get('Rotate', [0.] * 3),
                                          window.get('Scale', [1.] * 3), window['Translate'], api)
    window_lo, window_hi = (window_box[side] for side in ('min', 'max'))
    window_v = window_lo[2] - z
    verge_v = window_v + stone / 2
    old_wood_edge = inner + enclosure['side_wood_edge_offset']
    old_wood_center = old_wood_edge - stone / 2
    dx, dz = old_wood_center - edge_x, bend_v - verge_v
    diagonal_length = math.hypot(dx, dz)
    diagonal_shift = -enclosure['diagonal_yardward_m']
    # Match the hall-facing skin at the end of each shifted diagonal, not
    # the floor edge. Carry the masonry back to the native window frame.
    skin_offset = diagonal_shift + stone / 2
    join_v = verge_v - dx / diagonal_length * skin_offset
    join_x = edge_x + dz / diagonal_length * skin_offset
    frame_back = window_hi[2] - z
    vault_y = enclosure['arch_wall_height'] + .045
    vault_rim = max(abs(native['Physical']['bounds'][edge][0]) for edge in ('min', 'max')) + cap['backing_depth'] + .16

    def seal(name, bounds):
        return place_barrier(dynamic, PLAYER_BARRIER, f'{TAG}/Window/{name}',
                             bounds, used, srts, api)

    def arch(name, span, center, halves, project, thickness, top, *, original_span,
             arch_head=head, straight_inset=(0., 0.), arch_inset=(0., 0.)):
        # Fit cheeks tightly around the real arch outline, not the rectangular
        # bounds of the loose ornaments surrounding its mesh.
        left, right = span
        left_half, right_half = halves
        if not left < center - left_half < center + right_half < right or not 0. < sill < arch_head < top:
            raise ValueError(f'Invalid arch reveal {name}')
        sides, arch_tiles = [], {}
        lower, upper = f'{name}/Sill', f'{name}/Head'
        # Full-height jambs and a narrow sill preserve the natural brick
        # proportions. Only the space inside the jambs needs short courses.
        jamb_l = center - left_half + straight_inset[0]
        jamb_r = center + right_half - straight_inset[1]
        wall(lower, project(jamb_l), project(jamb_r), h=sill, thickness=thickness, sink_to_fit=True)
        wall(upper, project(left), project(right), h=top - arch_head, base=arch_head, thickness=thickness,
             original_span=original_span[1] - original_span[0])
        aperture = [[jamb_l, jamb_r]]
        for side, a, b in (('Left', left, jamb_l), ('Right', jamb_r, right)):
            tag = f'{name}/{side}/0'
            wall(tag, project(a), project(b), h=arch_head, thickness=thickness, sink_to_fit=True)
            sides.append(tag)
        ranges = [(.61, .73, .94), (.73, .83, .82), (.83, .91, .66),
                  (.91, .965, .48), (.965, 1., .28)]
        # Rotate the Shadow Temple face upright. Its local X and Z span
        # just the exposed step, with no surplus behind the jamb or header.
        model = models[hall.FLOOR_SOURCE]
        width, depth, rise = size(model)
        front = project(center)[1] - thickness / 2
        for row, (lower_y, upper_y, fraction) in enumerate(ranges, 1):
            y = sill + lower_y * (arch_head - sill)
            h = (upper_y - lower_y) * (arch_head - sill)
            wall_left = center - left_half * fraction + arch_inset[0]
            wall_right = center + right_half * fraction - arch_inset[1]
            if not jamb_l < wall_left < wall_right < jamb_r:
                raise ValueError(f'Window course {row} has no usable opening in {name}')
            aperture.append([wall_left, wall_right])
            for side, a, b in (('Left', jamb_l, wall_left), ('Right', wall_right, jamb_r)):
                tag = f'{name}/{side}/{row}'
                panel = fit(static, floor_asset.PAVING, f'Wall/{tag}/Tile', model,
                            at([(a + b) / 2, y, front + depth / 2]), [-math.pi / 2, 0., 0.],
                            [(b - a) / width, 1., h / rise])
                # Retain just the room-side collision and the full camera stop.
                solid = floor_asset.slab(static, f'Window/{tag}', (x + a, x + b),
                                         (z + front, z + front + thickness / 2), floor + y + h,
                                         used, srts, api, thickness=h)
                camera_boxes[tag] = (at([a, y, front]), at([b, y + h, front + thickness]))
                arch_tiles[tag] = dict(tile=panel, support=solid)
                sides.append(tag)
        return dict(sill=lower, head=upper, cheeks=sides, aperture=aperture, arch_tiles=arch_tiles,
                    clear_width=aperture[0][1] - aperture[0][0], opening_y=[floor + sill, floor + arch_head])

    center_x = (window_hi[0] + window_lo[0]) / 2 - x
    center_halves = enclosure['central_window_halves_m']
    extent_x = max(edge_x + enclosure['central_end_overlap_m'], join_x + .02)
    extent_x -= enclosure['central_end_trim_m']
    shift = enclosure['central_roomward_m']
    central = arch('Courtyard/CenterWindow', (-extent_x, extent_x), center_x, center_halves,
                   lambda t: [t, (join_v + frame_back) / 2 - shift], frame_back - join_v,
                   enclosure['arch_wall_height'], original_span=(-edge_x, edge_x),
                   arch_head=head - enclosure['central_head_drop_m'],
                   straight_inset=enclosure['central_straight_inset_m'], arch_inset=enclosure['central_arch_inset_m'])
    # +Z looks into the yard, which already has its original stone surface.
    central['yard_faces'] = [p['hash'] for name in (central['sill'], central['head'], *central['cheeks'][:2])
                             for p in walls[name] if math.cos(p['rotation'][1]) > 0.]
    central_plane = z + air['min'][2]
    # Block the approach to the sill itself, including the climb from below.
    # This player-only volume leaves the courtyard sightline clear.
    lower_runs = [central['sill'], *central['cheeks'][:2]]
    sill_min, sill_max = extent([p for run in lower_runs for p in walls[run]])
    center_seal = seal('Center', ([sill_min[0] - .06, floor - .10, sill_min[2] - .16],
                                  [sill_max[0] + .06, floor + vault_y, central_plane + .09]))
    closure = dict(window=window['Hash'], opening=window_box, central=central, stock_collision=native,
                   seals={'Center': center_seal}, sides={})

    # Close the sky above the native vault, not in front of it. Rotating a
    # thin stone face makes an unpatterned soffit above the visible ribs.
    cover = []
    slab = models[DONORS[BRICK][0]]

    def vault_panel(label, a, b, c, d):
        srt = [target / native_size for target, native_size in zip((b - a, d - c, .004), size(slab), strict=True)]
        return fit(static, BRICK, f'Vault/Cover/{label}', slab, at([(a + b) / 2, vault_y, (c + d) / 2]),
                   [math.pi / 2, 0., 0.], srt)

    for i, (a, b) in enumerate(bands(-vault_rim, vault_rim, pitch_multiplier=2.)):
        for j, (c, d) in enumerate(bands(back_v, frame_back, pitch_multiplier=2.)):
            cover.append(vault_panel(f'{i}/{j}', a, b, c, d))
    # Continue only the two transition strips past the central window.
    # Do not extend the overhead stone across the open courtyard.
    cover.extend([vault_panel('WestEntry', -vault_rim, -outer, frame_back, wing_max),
                  vault_panel('EastEntry', outer, vault_rim, frame_back, wing_max)])
    closure['vault'] = dict(cover=cover, height=vault_y, front_z=z + frame_back)

    flags = sorted((a for scene in (static, dynamic) for a in scene['Actors']
                    if a['Gyaml'] == 'Land_HyruleCastle_Courtyard_BlueFlag_A_01'),
                   key=lambda a: a['Translate'][0])
    if len(flags) != 2:
        raise ValueError('Expected the pair of native banners on the diagonal walls')

    def pane_wall(label, a, b, flag, sign):
        # Preserve the diagonal as a whole. Inset the one panel directly
        # behind the cloth, and finish the two short exposed returns.
        dx, dz = (end - start for start, end in zip(a, b, strict=True))
        length = math.hypot(dx, dz)
        tangent = (dx / length, dz / length)
        inward = (sign * dz / length, -abs(dx) / length)
        model = models[flag['Gyaml']]
        bounds = [model[f'ModelAabb{side}'] for side in ('Min', 'Max')]
        projections = []
        # Transform the eight model corners, not the looser world AABB.
        for bx in bounds:
            for by in bounds:
                for bz in bounds:
                    px, _, pz = api.local_offset(flag['Translate'], flag['Rotate'], [bx['X'], by['Y'], bz['Z']])
                    delta = (px - x - a[0], pz - z - a[1])
                    projections.append((sum(i * j for i, j in zip(tangent, delta, strict=True)),
                                        sum(i * j for i, j in zip(inward, delta, strict=True))))
        before = min(p[0] for p in projections) - .24
        after = max(p[0] for p in projections) + .24
        panel_depth = enclosure['banner_panel_depth']
        clearance = .11
        # Refitting the masonry must not push the banner backing through the
        # cloth. Hold the recess independently of the two outer runs.
        offset = max(p[1] for p in projections) + clearance + panel_depth / 2 - diagonal_shift

        def point(u, v):
            return [p + u * t + (v + diagonal_shift) * i for p, t, i in zip(a, tangent, inward, strict=True)]

        # A visible leaf is at the lip of each slab, not the centerline.
        # Let the short returns cross both actual leaves at their mitres.
        mitre = .105
        h = enclosure['pier_wall_height']
        # Both ends of the shifted diagonal must actually land inside stone.
        # Change the existing sections at their free ends and leave the
        # banner recess and its short returns exactly where they are.
        seam = enclosure['diagonal_end_overlap_m']
        wall(label, point(-seam, 0.), point(before + mitre, 0.), h=h, thickness=stone, original_span=before)
        wing_seam = enclosure['diagonal_wing_overlap_m']
        wall(label + '/After', point(after - mitre, 0.), point(length + wing_seam, 0.), h=h, thickness=stone,
             original_span=length - after)
        wall(label + '/Inset', point(before - mitre, offset), point(after + mitre, offset), h=h, thickness=panel_depth,
             original_span=after - before)
        for name, end in (('NearReturn', before), ('FarReturn', after)):
            start_return = point(end, -stone / 2 - .012)
            end_return = point(end, offset + panel_depth / 2 + .012)
            if name == 'FarReturn':
                start_return, end_return = end_return, start_return
            wall(label + '/' + name, start_return, end_return, h=h, thickness=.19, original_span=offset)
        return dict(panel=label + '/Inset', banner_hash=flag['Hash'], clearance=clearance, offset=offset,
                    end_overlap=seam, wing_overlap=wing_seam,
                    returns=[label + '/NearReturn', label + '/FarReturn'])

    wings, routes, fills, royals, corner_stops = {}, {}, [], {}, {}
    for name, sign in (('West', -1), ('East', 1)):
        def point(u, v):
            return [sign * (outer + u), v]

        def xspan(u0, u1):
            return sorted((point(u0, 0.)[0], point(u1, 0.)[0]))

        def run(role, a, b, *, inside=None, **options):
            label = f'{name}/{role}'
            wall(label, point(*a), point(*b), faces=(-1, 1) if inside is None else (inside * sign,), **options)
            return label

        def post(role, u, v, diameter, top=height):
            return column(f'{name}/{role}', point(u, v), diameter, top)

        # The parquet side already has a native end wall. Keep just the
        # stone face that backs it from the checkerboard side.
        cap_inner = inner - outer + cap['post_wingward_m']
        cap_v = cap['z'] + cap['wall_tapestryward_m']
        gallery_end = run('GalleryEnd', (cap_inner, cap_v), (-cap['corner_wall_trim_m'], cap_v),
                          inside=-1, h=cap['height'], thickness=cap['wall_depth'])
        gallery_post = post('GalleryEndPost', cap_inner, cap['z'], cap['post_diameter'])
        # Offset both jambs of the checkerboard passage toward the hall
        # and away from the boss door. Keep the adjoining wall skins fixed.
        inset = .03
        corner_post = post('GalleryEndOuterPost', cap['corner_post_wingward_m'] - inset, cap['z'] + inset,
                           cap['post_diameter'])

        # Follow the marked longitudinal checkerboard edge. A single
        # outward face backs the stock wall, instead of crossing the carpet.
        old_back_u = cap['backing_depth'] / 2
        physical_x = native['Physical']['bounds']['max' if sign > 0 else 'min'][0]
        shift_v = cap['backing_south_m']
        back_u = abs(physical_x) - outer + old_back_u + cap['backing_clearance_m']
        stop_v = cap['backing_end_z'] + shift_v
        landing_back = run('MainOpeningBack', (back_u, back_v + shift_v), (back_u, stop_v),
                           inside=-1, h=height, thickness=cap['backing_depth'])
        landing_post = post('MainOpeningPost', back_u - inset, stop_v + inset, cap['post_diameter'], height)
        wing_edge = back_u + cap['backing_depth'] / 2
        corner_faces, entry_faces, entry_back = entrance_grid(sign, wing_edge)
        gallery.setdefault('corner_tiles', {})[name] = corner_faces
        gallery.setdefault('entry_tiles', {})[name] = entry_faces
        throat_v = cap['z'] - 1.30
        corner_u = max(2.80, back_u + cap['backing_depth'] / 2 + .12)
        # The castle already shows its native rear wall here. Continue the
        # gallery's invisible boundary along it without another stone skin.
        corner_x = xspan(0., corner_u)
        role = f'{name}/CornerRear'
        rear_box = (at([corner_x[0], -.19, back_v - .10]), at([corner_x[1], height, back_v]))
        camera_boxes[role] = rear_box
        corner_stops[role] = place_barrier(dynamic, PLAYER_BARRIER, f'{TAG}/Corridors/Collision/{role}',
                                           rear_box, used, srts, api)
        boundary = [
            run('TapestryWallBack', (old_back_u, entry_max + cap['corner_return_trim_m']), (old_back_u, end_v), inside=-1,
                thickness=cap['backing_depth']),
            run('CornerOuter', (corner_u, back_v), (corner_u, wing_min), inside=1),
        ]
        high_side = run('VaultSide', (back_u, back_v), (back_u, wing_max),
                        h=vault_y - height + .02, base=height, thickness=cap['backing_depth'])
        high_return = run('VaultFrontReturn', (0., wing_max), (wing_edge + .025, wing_max),
                          h=vault_y - height + .02, base=height, thickness=.38)
        boundary += [high_side, high_return]

        banner = f'Courtyard/{name}/BannerBack'
        banner_report = pane_wall(banner, [sign * edge_x, verge_v], [sign * old_wood_center, bend_v],
                                  flags[0 if sign < 0 else 1], sign)
        side_roomward = enclosure['side_roomward_m']
        wood_center = old_wood_center + side_roomward / 2
        side_depth = stone + side_roomward
        wood_edge = old_wood_edge + side_roomward

        front_z, rear_z = enclosure['side_window_z']
        side_center = (front_z + rear_z) / 2
        side_half = enclosure['side_window_half_m'] - enclosure['side_window_edge_inset_m']
        lo, hi = side_center - side_half, side_center + side_half
        opening_head = head - enclosure['side_window_head_drop_m']
        # Drop the infill, arch and side masonry together. Keep the sill at
        # the native window base so the stone meets the frame.
        drop = enclosure['side_panel_drop_m']
        spring = sill + .61 * (opening_head - sill)
        wood_base = spring + .10
        top = enclosure['side_wood_top_m']
        if not bend_v < lo < hi < end_v or not 0 <= drop < spring - sill or not spring < wood_base < top:
            raise ValueError(f'Invalid side window dimensions for {name}')
        prefix = f'Courtyard/{name}/SideWindow'
        near, far, lower = (f'{prefix}/{part}' for part in ('Near', 'Far', 'Sill'))
        wood = models[DONORS[WOOD_PANEL][0]]

        def wood_panel(label, a, b, base, face, depth, *, cap_y=top):
            # Turn the pedestal's decorated top toward the corridor.
            span = (cap_y - base, depth, b - a)
            scale = [v / native for v, native in zip(span, size(wood), strict=True)]
            return fit(static, WOOD_PANEL, label, wood, at([sign * (face - depth / 2), base, (a + b) / 2]),
                       [0., 0., -sign * math.pi / 2], scale)

        for label, a, b in ((near, bend_v, lo), (far, hi, end_v), (lower, lo, hi)):
            is_sill = label == lower
            wall(label, [sign * wood_center, a], [sign * wood_center, b], faces=(-sign,),
                 base=0. if is_sill else -drop, h=sill if is_sill else wood_base, thickness=side_depth,
                 sink_to_fit=is_sill, panel_count=2 if label == far else 1)
            if is_sill:
                continue
            camera_boxes[label][0][1] = floor
            camera_boxes[label][1][1] = floor + top

        # A continuous rail spans the three panels, both posts and the arch.
        beam_depth = .15
        beam_base = top - (top - wood_base) / 4
        beam_face = wood_edge + beam_depth
        beam = wood_panel(far + '/Beam', bend_v, end_v, beam_base, beam_face, beam_depth)
        post_v = enclosure['side_wood_post_z']
        half_post = enclosure['side_wood_post_width_m'] / 2
        extension = enclosure['side_wood_post_extension_m']
        entry_end = bend_v + enclosure['side_wood_entry_width_m']
        post_start, post_end = post_v - half_post, post_v + half_post
        # The carved feet widen with the arch. Seat them over the stone
        # jambs without changing the window, its sill or the camera stops.
        overhang = enclosure['side_arch_overhang_m']
        arch_lo, arch_hi = lo - overhang, hi + overhang
        if not bend_v < entry_end < arch_lo <= lo < hi <= arch_hi < post_start < post_end < end_v:
            raise ValueError(f'Invalid timber spans for {name}')

        def timber_post(label, a, b):
            # Recess the overlapping tops behind the beam to avoid flicker.
            return wood_panel(label + '/Post', a, b, -extension, beam_face - .01, beam_depth,
                              cap_y=beam_base + extension)

        entry_post = timber_post(near, bend_v, entry_end)
        wood_post = timber_post(far, post_start, post_end)

        def infill(label, a, b):
            return wood_panel(label, a, b, wood_base - drop, wood_edge, RELIEF, cap_y=top - drop)

        panels = [
            infill(near + '/Wood', entry_end, arch_lo),
            infill(far + '/Wood', arch_hi, post_start),
            infill(far + '/DoorWood', post_end, end_v),
        ]

        arch_model = models[DONORS[FOREST_ARCH][0]]
        # The visible ends of the carved arch stop above its bounding box.
        arch_base = wood_base - enclosure['side_arch_drop_m'] - drop
        span = (arch_hi - arch_lo, top + enclosure['side_arch_rise_m'] - wood_base, .10)
        scale = [v / native for v, native in zip(span, size(arch_model), strict=True)]
        wood_trim = fit(static, FOREST_ARCH, f'Courtyard/{name}/ArchTrim', arch_model,
                        at([sign * (wood_edge - span[2] / 2), arch_base, side_center]),
                        [0., sign * math.pi / 2, 0.], scale)
        # Preserve the camera stop above the opening without visible masonry.
        header = prefix + '/Header'
        x0, x1 = sorted((sign * (wood_edge - side_depth), sign * wood_edge))
        low_y, high_y = floor + sill, floor + opening_head - drop
        camera_boxes[header] = (at([x0, opening_head - drop, lo]), at([x1, top, hi]))
        profile = dict(sill=lower, head=header, clear_width=hi - lo, opening_y=[low_y, high_y],
                       wood_trim=wood_trim, wood_panels=panels, wood_beam=beam,
                       wood_entry_post=entry_post, wood_post=wood_post)
        pane_x = x + sign * air['max'][0]
        closure['seals'][name] = seal(name, ([pane_x - .09, low_y - .06, z + side_center - side_half - .06],
                                             [pane_x + .09, floor + head + .06, z + side_center + side_half + .06]))
        closure['sides'][name] = dict(profile, near=near, far=far, banner=banner, banner_panel=banner_report,
                                       wood_edge=x + sign * wood_edge,
                                       opening_z=[z + side_center - side_half, z + side_center + side_half])

        floors, paving, backings = [], [], []

        ballroom = name == 'East'

        def support(label, bx, bz, *, top=0.):
            floors.append(floor_asset.slab(static, f'Wing/{label}', (x + bx[0], x + bx[1]),
                                           (z + bz[0], z + bz[1]), floor + top, used, srts, api))

        def backing(label, bx, bz, top=0.):
            backings.append(tile(floor_asset.PAVING, f'FloorBacking/{label}', bx, bz, top - .10, .04))

        def paved_floor(label, bx, bz, *, top=0.):
            support(label, bx, bz, top=top)
            paving.extend(tiles(label, bx, bz, top=top))

        main_z = (wing_min, wing_max)
        support(name, xspan(0., depth), main_z)
        # Fit the adjoining soffit to the wall envelope even where there
        # is no solid deck. The festive hall has only its patterned faces.
        roof_x = xspan(wing_edge, depth)
        roof_bounds = dict(min=at([roof_x[0], height, wing_min]),
                           max=at([roof_x[1], height + DECK_THICKNESS, wing_max]))
        if ballroom:
            ceiling = []
            backing(name, roof_x, main_z)
            finished_ceiling = []
            for key, bx, bz in ballroom_grid(wing_edge):
                # The gold underside faces up on the floor and the red pattern faces down overhead.
                paving.append(tile(BALLROOM_TILE, f'Floor/East/{key}', bx, bz, -RELIEF, RELIEF, inverted=True))
                finished_ceiling.append(tile(BALLROOM_CEILING, f'CeilingFinish/East/{key}', bx, bz,
                                             height - RELIEF - .006, RELIEF, inverted=True))
        else:
            ceiling = tiles(name, roof_x, main_z, roof=height)
            paving.extend(tiles(name, roof_x, main_z))

        # End the corner face at the first square under the jamb. Leave
        # the small overlap of the solid supports inside the wall.
        corner = name + '/OpenCorner'
        support(corner, xspan(0., corner_u), (back_v, wing_min))
        paving.extend(tiles(corner, xspan(0., wing_edge), (back_v, entry_back),
                            finish=BALLROOM_TILE if ballroom else None))
        if ballroom:
            backing(corner, xspan(0., corner_u), (back_v, wing_min))
        shades = [shade(name, xspan(0., depth), (wing_min, wing_max), height),
                  shade(name + '/OpenCorner', xspan(0., corner_u), (back_v, wing_min), height)]
        corner_path = [point(u, v) for u, v in ((-3.1, -39.5), (-1.3, -39.5), (-1.3, -32.5), (-3.1, -32.5))]
        # The two posts are now on different axes. Cross the parquet cap
        # first and then curve south of the checkerboard backing post.
        around_v = stop_v + 1.29
        approach = [(-3., center_v), (-1.40, throat_v), (1.35, throat_v), (back_u - 1.24, around_v),
                    (back_u + 1.40, around_v), (back_u + 1.55, center_v)]
        routes[f'{name}/OpenCorner'] = [[x + px, z + pz] for px, pz in corner_path]
        colonnade = []
        for u in config['colonnade']['u']:
            for direction in (-1, 1):
                colonnade.append(post(f'Colonnade/{len(colonnade)}', u,
                                      center_v + direction * config['colonnade']['offset_z'],
                                      config['colonnade']['diameter']))

        for side, v, direction in (('North', wing_min, -1), ('South', wing_max, 1)):
            outer_v = v + direction * alcove['depth']
            wall_v = v + direction * setback
            bz = sorted((outer_v, v))
            # Recess the south wall end behind the native corridor wallpaper.
            front_u = corner_u if direction < 0 else config['corridor_wall_trim_m']
            boundary += [
                run(side + 'FrontWall', (front_u, wall_v), (bay_a, wall_v), inside=-direction),
                run(side + 'RearWall', (bay_b, wall_v), (depth, wall_v), inside=-direction),
                run(side + 'SideNear', (bay_a, wall_v), (bay_a, outer_v), inside=-direction),
                run(side + 'SideFar', (bay_b, wall_v), (bay_b, outer_v), inside=direction),
                run(side + 'Back', (bay_a, outer_v), (bay_b, outer_v), inside=-direction),
                # Close the short exterior shoulders beside the mouth.
                run(side + 'MouthNearReturn', (bay_a, wall_v), (mouth_a, wall_v)),
                run(side + 'MouthFarReturn', (mouth_b, wall_v), (bay_b, wall_v)),
            ]
            if ballroom:
                support(name + '/' + side, xspan(bay_a, bay_b), bz)
                backing(name + '/' + side, xspan(bay_a, bay_b), bz)
            else:
                paved_floor(name + '/' + side, xspan(bay_a, bay_b), bz)
                ceiling += tiles(name + '/' + side, xspan(bay_a, bay_b), bz, roof=height)
            shades.append(shade(name + '/' + side, xspan(bay_a, bay_b), bz, height))
            for i, u in enumerate((mouth_a, mouth_b)):
                colonnade.append(post(f'{side}Mouth/{i}', u, v, 1.0))
            for u in (11.7, 20.3):
                px, pz = point(u, outer_v - direction * 2.4)
                fills.append(at([px, 3.75, pz]))
            path = approach + [(12.8, center_v)] + [(12.8, v), (15.9, outer_v - direction * 2.0)]
            routes[f'{name}/{side}Alcove'] = [[x + px, z + pz] for px, pz in (point(*p) for p in path)]

        if not ballroom:
            finished_ceiling = library_ceiling(ceiling)

        # Keep the sandstone only in the festive wing. Shift it and all its
        # mounts together, leaving the bookcases against plain stone in the west.
        if name == 'East':
            label = f'{name}/RoyalAlcove'
            pw, ph, pd = size(models[DONORS[PANEL][0]])
            center_u = (bay_a + bay_b) / 2
            backdrop = wing_min - alcove['depth']
            a, b = sorted(xspan(center_u - pw / 2, center_u + pw / 2))
            panel_v = backdrop + config['wall_depth'] / 2 + pd / 2 - .325
            face, = wall(label, [a, panel_v], [b, panel_v], actor=PANEL, faces=(1,), h=ph, thickness=pd)
            royals[name] = dress(label, face)

        dock_u = dock['door_u']
        dock_w = dock['connector_width'] / 2
        dock_z = [center_v - dock_w, center_v + dock_w]
        trial_plan = trial.add(static, dynamic, name, sign, at([point(dock_u, center_v)[0], 0., center_v]),
                               trial_stock, models, used, srts, api, lab_water=dock['lab_water'])
        root = dock['ceiling_height']
        clear_w, clear_h = dock['portal_clear']
        clear_z = [center_v - clear_w / 2, center_v + clear_w / 2]
        half_depth = config['wall_depth'] / 2
        seam = .04
        start_u = depth - half_depth - seam
        finish_u = dock_u + 1.20
        tile_w = dock_w + half_depth + seam
        tile_z = [center_v - tile_w, center_v + tile_w]
        # Carry the sleeve behind the hall facade on all sides. Extend the
        # deep jambs and soffit into the rotunda without resizing the opening.
        head_overlap = .16
        jamb_u, jamb_depth = dock_u - .26, .80
        reveal_start, reveal_end = jamb_u - jamb_depth / 2 - seam, dock_u + .48
        trim = []
        for side, v, end, aperture, edge in (('North', dock_z[0], wing_min, clear_z[0], tile_z[0]),
                                             ('South', dock_z[1], wing_max, clear_z[1], tile_z[1])):
            d = -1 if side == 'North' else 1
            shoulder_tip = v - d * (half_depth + seam)
            boundary.append(run(f'{side}TrialShoulder', (depth, end), (depth, shoulder_tip), inside=-d))
            boundary.append(run(f'{side}TrialLink', (start_u, v), (finish_u, v), h=root + head_overlap))
            trim.append(run(f'{side}RotundaJamb', (jamb_u, edge), (jamb_u, aperture), h=root + head_overlap,
                            thickness=jamb_depth))
            reveal_edge = aperture + d * .06
            trim.append(run(f'{side}RotundaReveal', (reveal_start, reveal_edge),
                            (reveal_end, reveal_edge), inside=-d, h=clear_h + seam, thickness=.12))
        # Slightly offset the coplanar faces at the small overlaps to avoid
        # stone flicker where the lintel and header tuck into their jambs.
        lintel_u = depth - .012
        boundary.append(run('TrialLintel', (lintel_u, dock_z[0] + half_depth),
                            (lintel_u, dock_z[1] - half_depth), inside=1,
                            h=height - root + head_overlap, base=root - head_overlap))
        trim.append(run('RotundaHeader', (jamb_u - .012, clear_z[0] - seam), (jamb_u - .012, clear_z[1] + seam),
                        h=root - clear_h + head_overlap, base=clear_h, thickness=jamb_depth))
        paved_floor(name + '/Link', xspan(start_u, finish_u), tile_z, top=-.014)
        link_roof = tiles(name + '/Link', xspan(start_u, finish_u), tile_z, roof=root)
        ceiling += link_roof
        soffit = tiles(name + '/RotundaSoffit', xspan(reveal_start, reveal_end), clear_z, roof=clear_h)
        ceiling += soffit
        shades.append(shade(name + '/Link', xspan(start_u, finish_u), tile_z, root))
        trial_plan['portal'] = dict(trim=trim, soffit=soffit, link_roof=link_roof, clear_width=clear_w, clear_height=clear_h,
                                    floor_end=x + point(finish_u, center_v)[0])
        painted = [trial_plan['rooms'][actor] for actor in (trial.ROUND, trial.CHEST_ROOM)
                   if actor in trial_plan['rooms']]
        for marker in painted:
            box = marker['bounds']
            bx = [box[edge][0] - x for edge in ('min', 'max')]
            bz = [box[edge][2] - z for edge in ('min', 'max')]
            shades.append(shade(name + '/' + marker['actor'], bx, bz, box['max'][1] - floor))
        dock_path = [point(u, v) for u, v in approach + [(depth - 1., center_v), (dock_u, center_v)]]
        arrival = [[x + px, z + pz] for px, pz in dock_path] + [
            trial_plan['rooms'][trial.ROUND]['position'][::2], trial_plan['join'][::2],
        ]
        stop = trial_plan['stop']
        if name == 'East' and lab_enabled:
            lab = trial_plan['interior']
            door_x, _, door_z = lab['doorway']
            lab_u = door_x - x - outer
            start_u = trial_plan['join'][0] - x - outer
            # The rotunda's rear doorway is straight. Match it to the
            # original lab opening with an enclosed, level stone passage.
            span = center_v - .725, center_v + .725
            link_h, lip = 3.75, .24
            for room_side, edge, direction in (('North', span[0], -1), ('South', span[1], 1)):
                v = edge + direction * lip / 2
                boundary.append(run(f'{room_side}LabLink', (start_u - .09, v), (lab_u + .045, v),
                                    h=link_h, thickness=lip))
            boundary.append(run('LabHeader', (lab_u - .11, span[0] - lip), (lab_u - .11, span[1] + lip),
                                h=link_h - 2.45, base=2.45, thickness=.28))
            deck = xspan(start_u - .28, lab_u + .28)
            shoulder = span[0] - lip, span[1] + lip
            paved_floor(name + '/LabThreshold', deck, shoulder, top=-.014)
            ceiling += tiles(name + '/LabThreshold', deck, shoulder, roof=link_h)
            shades.append(shade(name + '/LabThreshold', deck, shoulder, link_h))
            lab['link'] = dict(width=span[1] - span[0], models_floor=deck,
                               entry_height=2.45, from_rotunda=trial_plan['join'])
            arrival += [[door_x, door_z], [door_x + 1.45, door_z], stop[::2]]
            fills.extend([[door_x - 2.30, floor + 2.65, door_z],
                          [stop[0], floor + 2.72, stop[2]],
                          [door_x + 7.15, floor + 3.75, door_z + 1.50]])
        else:
            arrival.append([stop[0] - sign * 2., stop[2]])
        routes[f'{name}/LightTrial'] = arrival

        fixtures = []
        lamp_model = models[LAMP_SOURCE]
        lamps = (5.5, 15.8, 26.4)
        # Both ceiling finishes use the same columns. Keep the middle
        # fitting and bring the outer pair and their lights to tile centers.
        centers = [sum(band) / 2 for band in bands(wing_edge, depth)]
        lamps = (min(c for c in centers if c > lamps[0]), lamps[1],
                 max(c for c in centers if c < lamps[2]))
        for i, u in enumerate(lamps):
            px, pz = point(u, center_v)
            y = height - size(lamp_model)[1] * 1.04 + .025
            fixtures.append(fit(static, LAMP, f'Chandelier/{name}/{i}', lamp_model, at([px, y, pz]),
                                [0.] * 3, [1.32, 1.04, 1.32]))
            fills.append(at([px, y + .08, pz]))
        for marker in painted:
            lo, hi = (marker['bounds'][edge] for edge in ('min', 'max'))
            fills.extend([[(lo[0] + hi[0]) / 2, floor + 3.8, (lo[2] + hi[2]) / 2 + off]
                          for off in (-2.05, 2.05)])
        fills.append(at([point(2.1, center_v)[0], 3.45, center_v]))

        wings[name] = dict(floors=floors, paving=paving, ceiling=ceiling, shades=shades, boundary=boundary,
                           floor_backings=backings, ceiling_finish=finished_ceiling,
                           gallery_end=gallery_end, gallery_post=gallery_post, gallery_outer_post=corner_post,
                           landing_back=landing_back, landing_post=landing_post, columns=colonnade,
                           roof_bounds=roof_bounds, vault_walls=[high_side, high_return],
                           opening_x=x + sign * outer, opening_z=[z + stop_v, z + entry_max],
                           lamps=fixtures, trial=trial_plan)

    cameras = place_camera_walls(dynamic, camera_boxes, used, srts, api, scene=TAG + '/Corridors') | turned_camera

    # Resize the entire door surround at the old face plane. Both lower
    # edges retain their original height, and the leaf opening takes the
    # old sentry's X without moving the wall, floor, or corridor exit.
    frame_model, leaf_model = (models[DONORS[actor][0]] for actor in (FRAME, DOOR))
    frame_rot, leaf_rot = [0.] * 3, [0., math.pi, 0.]
    frame_scale, leaf_scale = config['frame_scale'], config['door_scale']
    frame_at = api.static_props.fit(frame_model, [x, z + config['door_z']], floor, frame_rot, frame_scale, api)
    relative = [b - a for a, b in zip(original[FRAME]['Translate'], original[DOOR]['Translate'], strict=True)]
    leaf_at = [a + b * s for a, b, s in zip(frame_at, relative, frame_scale, strict=True)]
    old_leaf = api.market_groups.bounds(leaf_model, leaf_rot, leaf_scale, leaf_at, api)
    old_x = sum(old_leaf[key][0] for key in ('min', 'max')) / 2
    face = old_leaf['max'][2]
    factor = config['door_refit']['scale']

    def shrink(actor, label, model, rot, scale, position):
        original_bounds = api.market_groups.bounds(model, rot, scale, position, api)
        sill = original_bounds['min'][1]
        point = [gate_x + (position[0] - old_x) * factor,
                 sill + (position[1] - sill) * factor,
                 face + (position[2] - face) * factor]
        scale = [value * factor for value in scale]
        record = place(static, actor, f'{TAG}/Corridors/{label}', point, rot, scale, used, srts, api)
        return dict(record, actor=actor, bounds=api.market_groups.bounds(model, rot, scale, point, api),
                    previous_bounds=original_bounds)

    arch = shrink(FRAME, 'OrganArch', frame_model, frame_rot, frame_scale, frame_at)
    leaf = shrink(DOOR, 'OrganLeaf', leaf_model, leaf_rot, leaf_scale, leaf_at)
    # Set the rear frame directly from the front pivot. The frame bounds include carvings
    # projecting beyond the uprights, and the shutter has a different depth.
    reverse = [0., math.pi, 0.]
    rear_scale = [*arch['scale'][:2], 2. * arch['scale'][2]]
    rear_at = list(arch['position'])
    rear_at[2] -= config['door_refit']['rear_frame_setback_m']
    rear = place(static, FRAME, f'{TAG}/Corridors/OrganArchBack', rear_at, reverse, rear_scale, used, srts, api)
    rear_arch = dict(rear, actor=FRAME,
                     bounds=api.market_groups.bounds(frame_model, reverse, rear_scale, rear_at, api))
    marker = [gate_x, floor + 1.10, leaf['bounds']['max'][2] + .17]
    handle = place(dynamic, HANDLE, f'{TAG}/Corridors/OrganHandle', marker, [0.] * 3, [1.] * 3, used, srts, api)

    # Cover the full stone ledge through both corner returns. Leave the
    # shutter recessed so the Open prompt stays in front of the player stop.
    north = gallery['player_walls']['North']['bounds']
    back = north['max'][2]
    lip = back + config['door_refit']['wall_extension_m']
    ledge_stops = {}
    for side, edge in (('West', 'min'), ('East', 'max')):
        end = corner_stops[side + '/CornerRear']['bounds'][edge][0]
        left, right = sorted((end, leaf['bounds'][edge][0]))
        ledge_stops[side] = place_barrier(dynamic, PLAYER_BARRIER, f'{TAG}/Collision/Ledge/{side}',
                                          ([left, north['min'][1], back], [right, north['max'][1], lip]),
                                          used, srts, api)

    routes['GrandHall'] = [[x, z + config['door_route'][0]], [gate_x, z + config['door_route'][1]],
                           [gate_x, z + config['door_route'][2]]]
    display = exhibits.add(static, wings['West']['trial']['rooms'][trial.ROUND], floor, config['exhibits'],
                           used, srts, maps, tables, resource, raw, api)
    for wing, room, aisle, stop in (('East', 'North', 28.10, -41.0), ('West', 'North', -28.92, -43.0),
                                      ('East', 'South', 32.0, -18.1), ('West', 'South', -31.2, -17.8)):
        key = f'{wing}/{room}Alcove'
        mouth = wing_min if room == 'North' else wing_max
        waypoints = [[aisle, center_v], [aisle, mouth], [aisle, stop]]
        if key == 'East/NorthAlcove':
            # Clear the colonnade and the mouth pillar before turning
            # west into the service aisle around the banquet's foot chair.
            waypoints = [[29.15, center_v], [29.15, -36.1], [28.35, mouth],
                         [28.30, -39.35], [27.5, -39.78], [27.5, stop]]
        elif key == 'East/SouthAlcove':
            waypoints[:1] = [[25., -27.15], [aisle, -27.15]]
        routes[key] = routes[key][:-3] + [[x + a, z + b] for a, b in waypoints]
    # The moved center dining table now sits across the old axial route.
    # Bend the east walk around its south side before rejoining the far door.
    routes['East/LightTrial'][6:6] = [[x + a, z + b] for a, b in ((25., -27.15), (44.8, -27.15), (47.2, -29.6))]
    support = [item['bounds'] for wing in wings.values() for item in wing['floors']]
    support += [item['bounds'] for layer in gallery['floors'].values() for item in layer]
    blockers = [p['bounds'] for p in cameras.values() if p['bounds']['min'][1] < floor + 1.2]
    blockers += [p['bounds'] for pocket in display['spirit']['pockets'].values() for p in pocket.values()]
    walkways = [gallery['walking_route_xz'], *routes.values()]
    for wing in ('West', 'East'):
        corner = routes[f'{wing}/OpenCorner']
        walkways.append([[x, z - 41.], [corner[0][0], z - 41.], *corner])
    furniture = furnishings.add(static, dynamic, pivot, outer, config, walls, columns, used, srts, maps, tables, resource, raw, api,
                                radii={'calc': 85., 'display': 100., 'load': 125.}, support=support,
                                blockers=blockers, routes=walkways, treasury=wings['East']['trial'],
                                corridor_assets=corridor_assets)
    return dict(origin=pivot, assets=assets, walls=walls, camera_walls=cameras, corner_stops=corner_stops,
                ledge_stops=ledge_stops, lab_enabled=lab_enabled,
                water_temple_finish=finish,
                arch=arch, rear_arch=rear_arch, door=dict(leaf, previous_x=old_x),
                handle=dict(handle, event=talk.event_name(HANDLE)),
                destination=dict(area=royal.STOCK, start=royal.START_OUTSIDE, arrival=talk.event_name(TAG + '_Arrival')),
                wings=wings, enclosure=closure, royal=royals, furniture=furniture, exhibits=display,
                columns=columns, column_planters=column_planters, fills=fills, routes_xz=routes)
