"""A private, walkable copy of the galleries behind Zelda's courtyard windows."""
from copy import deepcopy
import math
from pathlib import Path

import castle_armory as armory
import castle_bedroom as bedroom
import castle_bed_glow as bed_glow
import castle_corridor_props as side_props
import castle_corridors as corridors
import castle_camera
import castle_cat
import castle_court as court
import castle_floor as floors
import castle_dressing as dressing
import castle_kitchen as kitchen
import castle_library as library
from castle_end_rooms import PACK_ACTORS as LAB_PACK_ACTORS
import castle_rooms as rooms
import castle_throne as throne
import castle_royal_entry as royal_entry
import castle_visitors as visitors
import character_talk as talk
import community_hall as castle
import kings_second_helping as kings
import pond_playarea as hall
import waystone_travel as travel


LEGACY_AREA = royal_entry.LEGACY_AREA
AREA = royal_entry.AREA
WORK = f'Work/Banc/Scene/LightAges/{AREA}.bcett.json'
START = royal_entry.START_INSIDE
TIME1, TIME2, TIME3, TIME4 = kings.TIMES
AREAS = (AREA, *kings.TIMES)
QUEST_WORKS = {area: WORK.replace(f'/{AREA}.', f'/{area}.') for area in kings.TIMES}
WORK_TIME1, WORK_TIME2, WORK_TIME3, WORK_TIME4 = QUEST_WORKS.values()
ARRIVE = LEGACY_AREA + '_Arrival'
VISITED = f'IsVisitLocation.{LEGACY_AREA}'
FLOWS = (ARRIVE, corridors.HANDLE, *bedroom.FLOWS)
EVENT_DONORS = {talk.event_name(name): 'FaroreWindArrive' for name in (ARRIVE, *royal_entry.PACK_ACTORS)}
EVENT_DONORS.update({talk.event_name(bedroom.SONG): bedroom.SONG_EVENT,
                     talk.event_name(bedroom.SLEEP): 'LinkSleepInBed_CommonBed'})
EVENT_DONORS.update(kings.EVENT_DONORS)
GUARD = 'Npc_Hylia_ImperialSoldier_001_Child'
GUARD_HASH = 15328378072339030767
GUARD_ENTRY_HASH = 9905510838829222913
GUARD_EVENT_HASH = 7837077974401555963
GUARD_EVENT = 'HyruleCastle_ImperialSoldier_Retaliation'
TOWER = LEGACY_AREA + '_Tower'
GARDEN = LEGACY_AREA + '_Garden'
TAPESTRY = LEGACY_AREA + '_Tapestry'
CEILING_CAP = LEGACY_AREA + '_CeilingCap'
CEILING_TILE = LEGACY_AREA + '_CeilingTile'
BRIDGE_SHADE = LEGACY_AREA + '_DrawbridgeShade'
SHADE_SOURCE = 'Land_HrlField_DrawBridge_A_01'
SHADE_HASH = 10233645194156655880
FEAST_MUSIC = TIME4 + '_Music'
FEAST_SOUND_USER = 'Event_Dm_StaffCredit_0000'
FEAST_CUE = 'SoundTrack'
FEAST_PLAY_FRAMES = (4 * 60 + 20) * 60  # Begin fading at 4:20, before the 6:15 credits finish.
FEAST_FADE_FRAMES = 2 * 60
CREDITS_RESET_FRAMES = 1
BRIDGE_SCENE = 'Banc/HyruleField/HyruleField_Child_Static.bcett.byml.zs'
PACK_ACTORS = (*bedroom.PACK_ACTORS, *library.PACK_ACTORS, TOWER, GARDEN, TAPESTRY, CEILING_CAP, CEILING_TILE, *corridors.PACK_ACTORS,
               *court.PACK_ACTORS, *floors.PACK_ACTORS, *armory.PACK_ACTORS, *visitors.PACK_ACTORS,
               *royal_entry.PACK_ACTORS, *kitchen.PACK_ACTORS, *kings.PACK_ACTORS, *side_props.PACK_ACTORS,
               *throne.PACK_ACTORS, *kings.dreams.SKELETON_ACTORS.values(), BRIDGE_SHADE, FEAST_MUSIC)
TAPESTRY_SOURCE = 'Obj_TapestryChallengeMenu_Static'
TAPESTRY_HASH = 15676191893630674613
SCONCE = 'Land_HrlCastle_CandleStick_A_01'
SCONCE_HASH = 9502226559518446597
BASIN = 'Obj_WaterPlane_Field_A_01'
BASIN_HASH = 17019586035442938106
PALETTE_PACK = 'Pack/EnvPalette.pack.zs'
WORLD = f'WorldMgr/WorldParam/{AREA}.game__wm__WorldParam.bgyml'
POINT = (f'System/GameGraphics/LocationalLightPointSetting/'
         f'{AREA}.game__gfx__LocationalLightPointSetting.bgyml')
SCONCE_POINT = POINT.replace(AREA, AREA + '_Sconce')
ROYAL_POINT = POINT.replace(AREA, AREA + '_RoyalCandle')
TEXT = {
    'en': 'Inside Hyrule Castle',
    'de': 'Im Schloss Hyrule',
    'fr': 'Intérieur du château d’Hyrule',
    'es': 'Interior del castillo de Hyrule',
    'it': 'Interno del castello di Hyrule',
}
TITLE = TEXT['en']
SCENERY = ('Land_HrlCastle_', 'Land_HyruleCastle_Courtyard_', 'Land_ShadowTemple_CandleStick_',
           'Land_Plant_', 'Land_LakeHrl_Tree_', 'Obj_WaterPlane_', 'EftLoc_HrlCastle_WaterFall_')
BACKDROP = ('Land_HrlField_MiddleMountain_', 'Land_HrlField_FarMountain_')


def visit_pack_actors(visit):
    plan = visit['corridors']
    return (*PACK_ACTORS, *(LAB_PACK_ACTORS if plan['lab_enabled'] else ()),
            *(prop['actor'] for prop in plan['furniture']['assets'].values() if 'model_path' in prop))


def fit_ceiling_patches(static, plan, gallery, config, models, used, srts, maps, tables, resource, raw, api):
    from lake_details import place

    kinds = {CEILING_CAP: corridors.DONORS[corridors.BRICK][0], CEILING_TILE: hall.FLOOR_SOURCE,
             BRIDGE_SHADE: SHADE_SOURCE}
    for actor, source in kinds.items():
        # A visual cover does not need the old overscaled collision box.
        output, _ = api.static_props.make(actor, source, None, tables, resource, raw, api,
                                          radii={'calc': 75., 'display': 105., 'load': 120.},
                                          instance_headroom=512 * 1024)
        maps.update(output)
    settings = config['courtyard_ceiling_patches']
    patches = []

    def fitted(name, lo, hi, actor, rot):
        model = models[kinds[actor]]
        spans = [b - a for a, b in zip(lo, hi, strict=True)]
        if min(spans) <= 0.:
            raise ValueError(f'Invalid courtyard ceiling patch {name}')
        scale = [width / (model['ModelAabbMax'][axis] - model['ModelAabbMin'][axis])
                 for width, axis in zip(spans, 'XYZ', strict=True)]
        low = api.market_groups.bounds(model, rot, scale, [0.] * 3, api)['min']
        at = [target - edge for target, edge in zip(lo, low, strict=True)]
        patch = place(static, actor, f'{AREA}/CeilingPatch/{name}', at, rot, scale, used, srts, api)
        bounds = api.market_groups.bounds(model, rot, scale, at, api)
        if any(all(bounds['min'][i] < other['bounds']['max'][i] - .001 and
                   bounds['max'][i] > other['bounds']['min'][i] + .001 for i in range(3)) for other in patches):
            raise ValueError(f'Overlapping courtyard ceiling patch {name}')
        patch = dict(patch, actor=actor, source_actor=kinds[actor], name=name, bounds=bounds)
        patches.append(patch)
        return patch

    # Keep the soffit's front edge and the gallery tile mounting line fixed.
    # Stand the vertical cap on top, 5 cm back from the lip, so its lower
    # edge no longer shares the visible underside or end face of the tile.
    head = plan['camera_walls'][plan['enclosure']['central']['head']]['bounds']
    join = head['min'][2] + settings['panel_depth']
    cap_front = join + .05
    high = plan['origin'][1] + settings['vault_top_y']

    def shade(name, x0, x1, z0, z1, roof):
        # The courtyard is +Z. Hold the boss-door edge back while extending
        # the opposite edge over the approach from the yard.
        inset = settings['shade_side_inset_m']
        rear = settings['shade_rear_inset_m']
        yard = settings['shade_yard_extension_m']
        # Turn only the two main roofs about world Y. Keep the chains up
        # and refit the off-center model pivot to the same footprint.
        yaw = math.pi if name in ('Library', 'FestiveHall') else 0.
        panel = fitted(name + 'DaylightShade', [x0 + inset, roof + .24, z0 + rear],
                       [x1 - inset, roof + .70, z1 + yard], BRIDGE_SHADE, [math.pi, yaw, 0.])
        panel.update(room=name, room_bounds_xz=[[x0, z0], [x1, z1]],
                     source_scene=BRIDGE_SCENE, source_hash=SHADE_HASH, collision_shape=None)

    for side, sign in (('West', -1), ('East', 1)):
        wing = plan['wings'][side]
        roof = wing['roof_bounds']
        bottom, top, edge = roof['min'][1], roof['max'][1], roof['max'][2]
        far = join + (edge - join) * 2.
        if side == 'West':
            lo, hi = roof['max'][0], head['min'][0]
        else:
            lo, hi = head['max'][0], roof['min'][0]
        fitted(side + 'ArchFace', [lo, top, cap_front], [hi, high, cap_front + settings['panel_depth']],
               CEILING_CAP, [0., math.pi, 0.])
        banner = plan['camera_walls'][plan['enclosure']['sides'][side]['banner']]
        # Follow the hall-side lip of the diagonal wall. Successive short
        # bands step away from the courtyard instead of spanning it in one slab.
        wall_z = banner['local_bounds']['min' if sign > 0 else 'max'][2]
        start, end = [api.local_offset(banner['origin'], banner['rotation'], [u, 0., wall_z])
                      for u in (0., 1.)]
        slope = (end[0] - start[0]) / (end[2] - start[2])
        edges = [join + (far - join) * i / 4 for i in range(5)]
        # Finish over the full straight passage below, not just the gap
        # beside the diagonal. Keep the existing trim on the courtyard side.
        passage, = gallery['floors']['Left' if side == 'West' else 'Right']
        sides = passage['bounds']
        edges[-1] = sides['max'][2]
        outer = lo if sign < 0 else hi
        for i, (a, b) in enumerate(zip(edges, edges[1:])):
            # At the leading edge the hall is widest. Fitting there keeps
            # the full band over the hall without a triangular light gap.
            inner = start[0] + slope * (a - start[2]) - sign * .10
            left, right = sorted((outer, inner))
            if i == 3 and not left <= sides['min'][0] < sides['max'][0] <= right:
                raise ValueError(f'The last {side} ceiling tile does not cover its side hallway')
            fitted(side + 'Soffit' + (f'/{i + 1}' if i else ''), [left, bottom, a], [right, top, b],
                   CEILING_TILE, [math.pi, 0., 0.])

        # Shade both wings from above, independently of their ceiling finishes.
        chamber = min((p['bounds'] for p in wing['floors']), key=lambda b: b['min'][2])
        widen = settings['shade_hall_widen_m']
        shade('Library' if side == 'West' else 'FestiveHall',
              chamber['min'][0] - widen, chamber['max'][0] + widen, chamber['min'][2], edge, top)

        for kind, west, east in ((corridors.trial.ROUND, 'WarRoom', 'Storage'),
                                 (corridors.trial.CHEST_ROOM, 'Bedroom', 'Kitchen')):
            room = wing['trial']['rooms'].get(kind)
            if room is None:  # The optional laboratory replaces the end room.
                continue
            lo, hi = room['bounds']['min'], room['bounds']['max']
            shade(west if side == 'West' else east, lo[0], hi[0], lo[2], hi[2], hi[1])
    return patches


def title(language):
    return TEXT.get(language, TEXT['en'])


def fit_gallery_tiles(static, plan, sentries, models, used, srts, api):
    """Hang a row of square panels under each soffit, facing the throne room."""
    from lake_details import place

    actor = corridors.BALLROOM_TILE
    model = models[corridors.DONORS[actor][0]]
    width, thickness, length = (model['ModelAabbMax'][a] - model['ModelAabbMin'][a] for a in 'XYZ')
    patches = {patch['name']: patch for patch in plan['ceiling_patches']}
    x = plan['origin'][0]
    depth = .40
    rotation = [math.pi / 2, 0., 0.]  # Gold underside faces -Z, toward the throne.
    results = {}
    for side, sign in (('West', -1), ('East', 1)):
        guards = [g for g in sentries if (g['previous_x'] - x) * sign > 0.]
        if len(guards) != 2:
            raise ValueError(f'Cannot locate the {side} gallery opening')
        end = sum(g['previous_x'] for g in guards) / len(guards) - sign * .50
        roof = patches[side + 'Soffit']['bounds']
        outer = roof['max' if sign > 0 else 'min'][0]
        left, right = sorted((end, outer))
        top = roof['min'][1]
        front = roof['min'][2] + .025
        # Keep the five original gold panels at their existing size when
        # the masonry behind them is raised.
        wall = plan['walls'][f'{side}/GalleryEnd']
        gap = top - max(p['visual_bounds']['max'][1] for p in wall)
        count = 5
        pitch = (right - left) / count
        if not 0. < gap <= pitch or front + depth > roof['max'][2]:
            raise ValueError(f'Cannot fit tiles under the {side} soffit')
        scale = [pitch / width, depth / thickness, pitch / length]
        tiles = []
        for i in range(count):
            center = [left + (i + .5) * pitch, front + depth / 2]
            position = api.static_props.fit(model, center, top - pitch, rotation, scale, api)
            item = place(static, actor, f'{AREA}/GalleryTile/{side}/{i}', position, rotation, scale, used, srts, api)
            bounds = api.market_groups.bounds(model, rotation, scale, position, api)
            tiles.append(dict(item, actor=actor, bounds=bounds))
        results[side] = dict(tiles=tiles, roof=side + 'Soffit', wall=f'{side}/GalleryEnd',
                             sentries=[g['hash'] for g in guards])
    return results


SHELF_ANCHORS = {'West': (2422546952293046202, 9703700998507165761),
                 'East': (13078221442964338713, 16866115331684064293)}
SHELF_POT = 'LakeHyliaHousing_LabKokiriSmallPot'


def dress_angled_wall_shelves(static, source_dynamic, models, used, srts, api, floor):
    """Seat the lake terrace's small vase and wisteria on the native brackets."""
    from adult_changes import VASE_WISTERIA
    from lake_details import place

    source = {a['Hash']: a for a in source_dynamic['Actors']}

    def fitted(actor, label, center, base, rotation, size):
        scale = [size] * 3
        at = api.static_props.fit(models[actor], center, base, rotation, scale, api)
        item = place(static, actor, f'{AREA}/Shelf/{label}', at, rotation, scale, used, srts, api)
        return dict(item, actor=actor, bounds=api.market_groups.bounds(models[actor], rotation, scale, at, api))

    shelves, crests = {}, {}
    emblem = models[corridors.DRESSING[corridors.CREST]]
    models[corridors.CREST] = emblem
    half_height = (emblem['ModelAabbMax']['Y'] - emblem['ModelAabbMin']['Y']) * .468 / 2
    for side, anchors in SHELF_ANCHORS.items():
        shelves[side] = []
        for label, h, turn in zip(('Vault', 'Door'), anchors, (-.19, .23), strict=True):
            anchor = source[h]
            if anchor['Gyaml'] != 'Land_HrlCastle_WaterFall_A_04':
                raise ValueError(f'Unexpected courtyard bracket alignment marker {h}')
            # The stock spout roots line up with the brackets in the shell.
            # Offset to the hall side and use their top-level seating plane.
            yaw = anchor['Rotate'][1]
            seat = api.local_offset(anchor['Translate'], [0., yaw, 0.], [0., .004, -.49])
            angle = yaw + math.pi + turn
            pot = fitted(SHELF_POT, f'{side}/{label}/Pot', seat[::2], seat[1], [0., angle, 0.], .82)
            flower = fitted(VASE_WISTERIA, f'{side}/{label}/Flower', seat[::2], pot['bounds']['max'][1] - .07,
                            [math.pi, angle, 0.], .47)
            shelves[side].append(dict(source_hash=h, seat=seat, pot=pot, flower=flower))
        a, b = (item['seat'] for item in shelves[side])
        midpoint = [(a[i] + b[i]) / 2 for i in (0, 2)]
        crests[side] = fitted(corridors.CREST, f'{side}/Crest', midpoint, floor + 3. - half_height,
                              [0., yaw + math.pi, 0.], .468)
    return shelves, crests


def messages(language):
    return ({kitchen.COOK: kitchen.cook_messages(language)} | bedroom.messages(language)
            | visitors.messages(language) | royal_entry.messages(language) | kings.messages(language))


def configure_arrival(chart):
    from evfl.util import make_index
    from light_temple import wait_for_loading

    chart.events.clear()
    event = travel.EventGraph(chart)
    fade = event.action('RevealCastleVisit', 'UISystemActor', 'EventEventFadeIn',
                        {'Color': 0, 'IsWaitEnd': True, 'IsNoPlayAnime': False, 'Length': 1})
    camera = event.action('RestoreFreeCamera', 'EventCamera',
                          'EventTriggerSendReserveCameraResetMessageToPlayerCamera', {'CameraResetPolicy': 1}, fade)
    chart.entry_points[0].main_event = make_index(wait_for_loading(event, camera))
    chart.actors.pop(0)


def compile_assets(destination, romfs=None):
    bedroom.compile_assets(destination)
    kings.compile_assets(destination)
    if romfs is not None:
        kings.intro.compile_logic(romfs, destination)
        kings.layout.compile_logic(romfs, destination)
        kings.plan.compile_assets(romfs, destination)
        kings.dreams.compile_assets(romfs, destination)
        kings.patrols.compile_assets(romfs, destination)
        bed_glow.compile_assets(romfs, destination)
    talk.compile_assets(ARRIVE, destination, talk.message_file(ARRIVE), ('Unused',), configure=configure_arrival)
    corridors.compile_assets(destination)
    court.compile_assets(destination)
    visitors.compile_assets(destination)
    kitchen.compile_assets(destination)


def guard_entry(actors):
    guard, start, event = (actors[hash_] for hash_ in (GUARD_HASH, GUARD_ENTRY_HASH, GUARD_EVENT_HASH))
    if (guard['Gyaml'], start['Gyaml'], start.get('Name'), event['Dynamic']['RequestEventName']) != (
            GUARD, 'AnchorAction2', 'EventStartPos', GUARD_EVENT):
        raise ValueError('Unexpected scripted courtyard guard')
    if any(GUARD_ENTRY_HASH not in {link['Dst'] for link in actor['Links']} for actor in (guard, event)):
        raise ValueError('The courtyard guard no longer uses EventStartPos')
    return start


def keep_scenery(actor):
    name = actor['Gyaml']
    if name.startswith(BACKDROP) or (name == 'LocationArea' and actor['Dynamic']['Location'] == castle.CASTLE):
        return True
    x, y, z = actor.get('Translate', [0.] * 3)
    return (-21. <= x <= 31. and 121. <= y <= 145. and -276. <= z <= -214.
            and (name.startswith(SCENERY) or name == TAPESTRY_SOURCE)
            and not name.startswith(('Land_HrlCastle_Airwall_', 'Land_HrlCastle_InnerMesh_',
                                     'Land_HrlCastle_CandleStick_D_', 'Land_ShadowTemple_CandleStick_',
                                     'Land_HrlCastle_WaterFall_', 'EftLoc_HrlCastle_WaterFall_')))


def place_gallery(static, dynamic, source, floor_y, models, config, used, srts, api):
    """Fit dry, level crossings around the native courtyard corners."""
    from lake_details import place

    x, _, z = source['Translate']
    outer, inner = config['side_offsets_x']
    west, east = x - outer, x + outer
    left, right = x - inner, x + inner
    north, hall_front, south = (z + offset for offset in config['gallery_edges_z'])
    bend = z + config['corner_start_z']
    inner_end = config['corner_inner_x']
    if not north < hall_front < bend < south or not 0. < inner_end < inner < outer:
        raise ValueError('The castle gallery needs two open corners and an intact central room')
    top = floor_y - .025  # Supply collision just under the native checkerboard and side floors.
    wall_bottom, wall_top = top - .19, top + 6.
    thickness = .24

    def fitted(actor, label, center, rotation, size):
        model = models[actor]
        native = [model['ModelAabbMax'][axis] - model['ModelAabbMin'][axis] for axis in 'XYZ']
        scale = [a / b for a, b in zip(size, native, strict=True)]
        base = api.market_groups.bounds(model, rotation, scale, [0.] * 3, api)
        position = [value - (a + b) / 2 for value, a, b in zip(center, base['min'], base['max'], strict=True)]
        transform = place(static, actor, f'{AREA}/{label}', position, rotation, scale, used, srts, api)
        return dict(transform, actor=actor, bounds=api.market_groups.bounds(model, rotation, scale, position, api))

    def bands(low, high, width=3.2):
        count = math.ceil((high - low) / width)
        edges = [low + (high - low) * i / count for i in range(count + 1)]
        return zip(edges, edges[1:])

    def flat(label, x0, x1, z0, z1, *, recess=0.):
        return fitted(floors.PAVING, f'Floor/{label}', [(x0 + x1) / 2, top - .095 - recess, (z0 + z1) / 2],
                      [0.] * 3, [x1 - x0, .19, z1 - z0])

    def support(label, x0, x1, z0, z1):
        return floors.slab(static, f'Gallery/{label}', (x0, x1), (z0, z1), top, used, srts, api, thickness=.19)

    def indoor(label, x0, x1, z0, z1):
        place(static, 'IndoorAreaBox', f'{AREA}/Shade/{label}',
              [(x0 + x1) / 2, top - .15, (z0 + z1) / 2], [0.] * 3, [x1 - x0, 5.5, z1 - z0], used, srts, api)

    slabs, paving = {}, {}
    for name, (x0, x1, z0, z1) in {'Left': (west, left, hall_front, south),
                                    'Middle': (west, east, north, hall_front),
                                    'Right': (right, east, hall_front, south)}.items():
        slabs[name] = [support(name, x0, x1, z0, z1)]
        # The checkerboard middle already has a native visible surface.
        # Recess the stone under the square entrance grid. The fourth band
        # straddles the join under the native parquet.
        paving[name] = ([] if name == 'Middle' else
                        [flat(f'{name}/{i}/{j}', a, b, c, d, recess=.06 if j < 4 else 0.)
                         for i, (a, b) in enumerate(bands(x0, x1)) for j, (c, d) in enumerate(bands(z0, z1))])
        indoor(name, x0, x1, z0 - .18, z1 + .18)

    # A single full-width underlay hides the water at the checkerboard lip.
    # Recess it below the existing parquet so the overlapped tile edges do not flicker.
    seam = (west, east, hall_front - .18, hall_front + .63)
    slabs['WindowSeal'] = [support('WindowSeal', *seam)]
    paving['WindowSeal'] = [flat('WindowSeal', *seam, recess=.018)]

    # Fill the wet diagonal gap visible beside each corner pier. The broad bands come below
    # the rail and native arch, while the level landing joins the north checkerboard at its lip.
    def edge(z_at):
        return inner_end + (inner - inner_end) * (z_at - hall_front) / (bend - hall_front)

    for name, side in (('LeftThreshold', -1), ('RightThreshold', 1)):
        slabs[name], paving[name] = [], []
        bands_n = config['threshold_floor_bands']
        cuts = [hall_front + (bend - hall_front) * i / bands_n for i in range(bands_n + 1)]
        for i, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
            # Cover the full width of the diagonal band. Excess beneath the
            # native stone is harmless and keeps the stepped lip dry.
            a, b = sorted((x + side * inner, x + side * (edge(lo) - .025)))
            slabs[name].append(support(f'{name}/{i}', a, b, lo, hi))
            # Back the square corner finish below its relief, as in the ballroom.
            paving[name].append(flat(f'{name}/{i}', a, b, lo, hi, recess=.06))
            indoor(f'{name}/{i}', a, b, lo - .12, hi + .12)

    # Keep invisible stops at the stock ends so removing the visible
    # tiles doesn't let the player walk off the supported interior.
    entry_min, entry_max = (z + offset for offset in config['hall_prototype']['entry_z'])
    if not north < entry_min < hall_front < entry_max < bend:
        raise ValueError('Side wing doors must open onto the supported hall and gallery threshold')
    boundary = {'North': ([west, wall_bottom, north - .10], [east, wall_top, north])}
    for name, a, b in (('SouthWest', west, left + .18), ('SouthEast', right - .18, east)):
        boundary[name] = ([a, wall_bottom, south], [b, wall_top, south + thickness])
    collision = {name: castle.place_barrier(dynamic, castle.PLAYER_BARRIER, f'{AREA}/Collision/{name}',
                                           box, used, srts, api) for name, box in boundary.items()}
    cameras = castle.place_camera_walls(dynamic, boundary, used, srts, api, scene=AREA)

    # The rail line is now the survey line for the stone surrounds. The
    # panes have local invisible collision, with no rails across them.
    edges = [(left, south), (left, bend), (x - inner_end, hall_front),
             (x + inner_end, hall_front), (right, bend), (right, south)]

    # Follow the direct path through both new thresholds, then step into the checkerboard room.
    rz = (bend + hall_front) / 2
    half = edge(rz) + 2.4
    # Round the side pier before cutting diagonally, and clear the centre pier before turning in.
    route = [[right + 2.9, z - 12.4], [right + 2.9, bend - 2.65], [x + half, rz],
             [x + inner_end + 6., hall_front - 1.9], [x, hall_front - 2.8], [x, hall_front - 3.15],
             [x - inner_end - 6., hall_front - 1.9], [x - half, rz], [left - 2.9, bend - 2.65],
             [left - 2.9, z - 12.4]]
    return dict(floors=slabs, paving=paving, walls={}, player_walls=collision, camera_walls=cameras,
                courtyard_edge=edges, walking_route_xz=route, floor_y=top)


def add_climate(settings, maps, resource, raw, api):
    """Keep the castle's daylight cycle without the caustic projection visible from the back."""
    def path(ref):
        return ref.removeprefix('Work/').removesuffix('.gyml') + '.bgyml'

    byml, fmt = api.byml, api.fmt
    native = maps[PALETTE_PACK]
    pack = api.zstool.Sarc(native)
    members = {member: pack.read(member) for member in pack.names()}
    world = byml.loads(raw(path(settings['WorldMgrName'])))
    parent = byml.loads(raw(path(world['$parent'])))
    caustics = {'CausticsIntensity': 0., 'CausticsReflectionIntensity': 0.}

    def private(ref, edits):
        original = path(ref)
        directory, filename = original.rsplit('/', 1)
        copy = f'{directory}/{AREA}_{filename}'
        data = byml.loads(members[original])
        members[copy] = byml.dumps(edits(data))
        resource.need(copy, max(resource.get(original), len(members[copy]) + 8192))
        return fmt.work(copy)

    def dry(palette):
        return dict(palette, **caustics)

    def time_table(table):
        slots = [dict(slot, EnvPalette=private(slot['EnvPalette'], dry)) for slot in table['TimeTableArray']]
        return dict(table, TimeTableArray=slots)

    def interior(palette):
        # The stock indoor palette expects a baked lightmap, which the copy has no room to load.
        return dict(palette, **caustics, ExposureValue=8.3, ExposureBakeLightCorrect=0.)

    refs = {key: private(world.get(key, parent.get(key)), time_table)
            for key in ('BasePalette_Bluesky', 'BasePalette_Cloudy')}
    refs['DefaultEnvPalette'] = private(world['DefaultEnvPalette'], dry)
    refs['IndoorFixedEnvPalette'] = private(world['IndoorFixedEnvPalette'], interior)
    maps[PALETTE_PACK] = api.zsmod.sarc_pack(members, like=native)
    resource.need(PALETTE_PACK, resource.get(PALETTE_PACK) + max(0, len(maps[PALETTE_PACK]) - len(native)) + 8192)
    maps[WORLD] = byml.dumps(dict(world, **refs) | {'Name': TITLE})
    resource.need(WORLD, len(maps[WORLD]) + 8192)
    settings['WorldMgrName'] = fmt.work(WORLD)
    settings.pop('OverwriteWaterFogParam', None)
    return dict(world=WORLD, palettes=refs)


def clear_gate_candelabrum(candle, door, models, api):
    """Move the one stand that would intersect the relocated right jamb."""
    at = candle['Translate']
    model = models[candle['Gyaml']]
    rot = candle.get('Rotate', [0.] * 3)
    scale = candle.get('Scale', [1.] * 3)
    before = api.market_groups.bounds(model, rot, scale, at, api)
    shift = max(0., door['bounds']['max'][0] - before['min'][0] + .20)
    candle['Translate'] = [at[0] + shift, *at[1:]]
    return dict(hash=candle['Hash'], previous_position=at, position=candle['Translate'], shift_x=shift,
                bounds=api.market_groups.bounds(model, rot, scale, candle['Translate'], api))


def refit_lighting(static, dynamic, source, source_dynamic, config, floor, used, srts, maps, resource, raw, api,
                   *, wing_fills, royal_lights, wing_sconces, gate_candle):
    from lake_details import place, place_points, point_template
    from light_temple import add_lighting

    x, _, z = source['Translate']
    outer, inner = config['side_offsets_x']
    donor, = (actor for actor in source_dynamic['Actors'] if actor['Hash'] == SCONCE_HASH and actor['Gyaml'] == SCONCE)
    stands = [actor for actor in source_dynamic['Actors'] if actor['Gyaml'] == 'Land_HrlCastle_CandleStick_D_01'
              and -255. < actor['Translate'][2] < -233.]
    fills, sconces, candles = [], [], []
    for i, stand in enumerate(sorted(stands, key=lambda actor: actor['Hash'])):
        px, _, pz = stand['Translate']
        side = -1 if px < x else 1
        wall_mount = [x + side * (outer - .19), floor + 2.45, pz]
        placed = place(dynamic, SCONCE, f'{AREA}/Sconce/{i}', wall_mount, [0., -side * math.pi / 2, 0.],
                       [1.] * 3, used, srts, api)
        sconces.append(dict(placed, source_hash=SCONCE_HASH, removed_stand=stand['Hash']))
        candles.append(dict(name=f'{AREA}_WallGlow_{i}', position=[wall_mount[0] - side * .43, floor + 2.7, pz]))
        if pz < z - 2.1:
            fills.append([x + side * ((outer + inner) / 2), floor + 3.2, pz])
    hall_front = z + config['gallery_edges_z'][1]
    north = z + config['gallery_edges_z'][0]
    fills.extend([x + dx, floor + 3.8, pz] for dx in (-8., 0., 8.) for pz in (hall_front - 2.3, north + 4.3))
    fills.extend([x + dx, floor + 3.1, hall_front + 2.2] for dx in (-8., 8.))

    fills.extend(wing_fills)

    scene = add_lighting(AREA, POINT, 4700., fills, maps, resource, raw, api, intensity=17., radius=1.4)
    glow = SCONCE_POINT
    maps[glow] = api.byml.dumps(dict(Name=AREA + '_Sconce', Intensity=16., SourceRadius=.6, IsEnableExposure=False,
                                    IsUseColorTemperature=True, ColorTemperature=3450.))
    resource.need(glow, len(maps[glow]) + 8192)
    maps[ROYAL_POINT] = api.byml.dumps(dict(Name=AREA + '_RoyalCandle', Intensity=4., SourceRadius=.24,
                                           IsEnableExposure=False, IsUseColorTemperature=True,
                                           ColorTemperature=3180.))
    resource.need(ROYAL_POINT, len(maps[ROYAL_POINT]) + 8192)
    stock_lights = api.byml.loads(raw(api.LIGHT_SCENE.format(castle.CASTLE)))
    lights = api.byml.loads(maps[scene])
    # Keep the gold candelabras lighting the real hall, but not the old floor-standing side emitters.
    lights['GroupSetting']['02'] = stock_lights['GroupSetting']['02']
    native = lights['GroupSetting']['02']['PlacementSetting']
    old_x = gate_candle['previous_position'][0]
    name = min(native, key=lambda key: abs(native[key]['Position']['X'] - old_x))
    point = native[name]['Position']
    if abs(point['X'] - old_x) > .10:
        raise ValueError('Could not match the gate candelabrum to its stock light')
    point['X'] += gate_candle['shift_x']
    gate_candle['light'] = name
    place_points(lights, ({'setting': glow, 'lights': candles + wing_sconces}, {'setting': ROYAL_POINT, 'lights': royal_lights}),
                 point_template(raw, api), raw, api)
    maps[scene] = api.byml.dumps(lights)
    resource.need(scene, len(maps[scene]) + 32768)
    return dict(scene=scene, fills=fills, sconces=sconces, glow=glow, royal_glow=ROYAL_POINT, source_actor=donor['Gyaml'])


def credits_music_ai(name, play_frames, common, sounds):
    from light_temple_echo import actor_graph

    graph = actor_graph(name, common)
    musician = 'NpcMusician.action.PlayMusic.module'
    play = graph.native(musician, 'OneShotXLinkSearchAndEmit',
                        ELinkCall=False, SLinkCall=True, XLinkKeyName=FEAST_CUE)
    play['Parameters']['Outputs']['Pointer'][0]['Is Output'] = False
    # The credits handle can stay valid after the music ends. Give the
    # sound system a fixed fade window, then release any remaining voice
    # on this emitter before requesting the same key again.
    fade = graph.native('SoundSystemActor.event.root', 'OneShotSoundStopSound', archive=sounds,
                        GroupName='DemoDefault', SLinkKey=FEAST_CUE, FadeFrame=FEAST_FADE_FRAMES)
    release = graph.native('Common.event.root', 'OneShotXLinkFadeByKey',
                           KeyName=FEAST_CUE, IsELink=False, IsSLink=True, IsKill=True)
    repeat = graph.sequence(play, graph.wait_frames(play_frames), fade,
                            graph.wait_frames(FEAST_FADE_FRAMES), release, graph.wait_frames(CREDITS_RESET_FRAMES), loop=True)
    # Keep the one timer advancing when the throne room is out of view.
    hold = graph.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter')
    update = graph.parallel(hold, repeat)
    enter = graph.native(musician, 'OneshotDoNothing')
    stop = graph.native('Common.event.root', 'OneShotXLinkFadeByKey',
                        KeyName=FEAST_CUE, IsELink=False, IsSLink=True, IsKill=False)
    scope = graph.add('Element_SplitTiming', props={'Int': [talk.prop('ChildStateSyncPolicy', 0)]})
    scope['Plugs']['Child'] = [{'Name': phase, 'Node Index': node['Node Index']}
                               for phase, node in (('Enter', enter), ('Update', update), ('Leave', stop))]
    graph.root(scope)
    return graph.binary()


def write_credits_actor(name, play_frames, maps, tables, resource, raw, api):
    """Use only the first credits sound cue, without starting its movie or event."""
    import light_temple_finale as garden

    source = garden.PRELUDE_ACTOR
    pack = api.zstool.Sarc(maps[f'Pack/Actor/{source}.pack.zs'])
    actor = api.byml.loads(pack.read(api.fmt.actor_path(source)))
    components = actor['Components']
    components.pop('EventPerformerRef')
    sound = f'Component/SLink/{name}.engine__component__SLinkParam.bgyml'
    components['SLinkRef'] = '?' + sound
    # An ordinary prop can stop ticking during dialogue or in a distant
    # corridor. Follow the area's BGM actor across events and room changes.
    bgm = api.zstool.Sarc(raw('Pack/Actor/BGM_Silence.pack.zs'))
    base = api.byml.loads(bgm.read(api.fmt.actor_path('AreaBgmBase')))['Components']
    files = {sound: api.byml.dumps({'UserName': FEAST_SOUND_USER})}
    for key in ('EventMemberRef', 'LODRef'):
        source_path = base[key][1:]
        directory, filename = source_path.rsplit('/', 1)
        path = f'{directory}/{name}.{filename.split(".", 1)[1]}'
        params = api.byml.loads(bgm.read(source_path))
        if key == 'LODRef':
            params['EnableXLinkSkip'] = False
        files[path] = api.byml.dumps(params)
        components[key] = '?' + path
    for path, data in files.items():
        resource.need(path, len(data) + 8192)
    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    sounds = api.zstool.Sarc(raw('Pack/Actor/SoundSystemActor.pack.zs'))
    garden.write_actor(name, source, files, actor, credits_music_ai(name, play_frames, common, sounds),
                       maps, tables, resource, api)
    info, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == name)
    info.update(ActorName=name, SLinkUserName=FEAST_SOUND_USER)
    return info


def install_feast_music(layers, music, maps, tables, resource, raw, api):
    from farore_well import identity
    from lake_details import place
    from light_temple_finale import PRELUDE_ACTOR

    write_credits_actor(FEAST_MUSIC, FEAST_PLAY_FRAMES, maps, tables, resource, raw, api)
    # SoundTrack is a separate SLink sound. Removing the garden music
    # altogether lets the field theme take over. Keep the area controller
    # active with the stock castle silence cue throughout this visit.
    static, _ = layers
    point, = (a for a in static['Actors'] if a['Hash'] == music['hash'])
    point['Gyaml'] = 'BGM_Silence'
    zone, = (a for a in static['Actors'] if a['Hash'] == point['Links'][0]['Dst'])
    zone['Scale'][2] = 90.  # Include the back of the library and banquet room.
    used, srts = identity(layers)
    track = place(static, FEAST_MUSIC, FEAST_MUSIC, music['position'], [0.] * 3, [1.] * 3, used, srts, api)
    return dict(track, actor=FEAST_MUSIC, slink_user=FEAST_SOUND_USER, cue=FEAST_CUE, donor=PRELUDE_ACTOR,
                silence=music['hash'], music_area=int(zone['Hash']))


def add(lake, config, radii, shared, resource, raw, scene_path, banc_path, api, *, column_stack):
    from farore_well import START_POSITIONS, identity, place_start
    from lake_details import place
    import kings_second_helping_finale as finale

    byml, fmt = api.byml, api.fmt
    maps, report = lake['maps'], lake['report']
    tables = {path: byml.loads(shared[path]) for path in (fmt.ACTORINFO, fmt.GAMEACTORINFO)}
    models = {row['__RowId']: row for row in tables[fmt.ACTORINFO]}
    for actor in FLOWS:
        path = talk.flow_path(actor)
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)

    source_paths = [scene_path(castle.CASTLE, layer) for layer in ('Static', 'Dynamic')]
    source_static, source_dynamic = (byml.loads(raw(path)) for path in source_paths)
    source_actors = {a['Hash']: a for a in source_static['Actors']}
    start = guard_entry(source_actors)
    scenes = [dict(Actors=[], FilePath=WORK, PhiveHeader=source_static['PhiveHeader']), dict(Actors=[], FilePath=WORK)]
    static, dynamic = scenes
    castle_model, castle_hash = castle.WALKABLE_SHELLS['Garden']
    donor = source_actors[castle_hash]
    if donor['Gyaml'] != castle_model:
        raise ValueError('Unexpected courtyard shell')
    # The stock mesh includes the unplayable backs of the arches. Keep its rendering only and
    # provide fitted bodies where Link can walk, instead of carrying the hidden blocking geometry.
    shell, shell_asset = api.static_props.make(GARDEN, castle_model, None, tables, resource, raw, api, radii=radii)
    tower_source = 'Land_HrlCastle_Tower_E_01'
    tower, tower_asset = api.static_props.make(TOWER, tower_source, tower_source + '__Physical',
                                              tables, resource, raw, api, radii=radii)
    tapestry, = (actor for actor in source_dynamic['Actors'] if actor['Hash'] == TAPESTRY_HASH
                 and actor['Gyaml'] == TAPESTRY_SOURCE)
    textile, textile_asset = api.static_props.make(TAPESTRY, TAPESTRY_SOURCE, None,
                                                   tables, resource, raw, api, radii=radii)
    maps.update(shell | tower | textile)
    floor_assets = floors.prepare(hall.FLOOR_SOURCE, scene_path('ShadowTemple', 'Dynamic'), hall.FLOOR_HASH,
                                  maps, tables, resource, raw, api)
    models.update((r['__RowId'], r) for r in tables[fmt.ACTORINFO] if r['__RowId'] == floors.PAVING)
    basin = source_actors[BASIN_HASH]
    if basin['Gyaml'] != BASIN:
        raise ValueError('Unexpected courtyard basin')
    basin_model = models[BASIN]
    basin_size = [basin_model['ModelAabbMax'][axis] - basin_model['ModelAabbMin'][axis] for axis in 'XZ']
    retired_scenery = []
    for scene, source, source_path in zip(scenes, (source_static, source_dynamic), source_paths, strict=True):
        for native in source['Actors']:
            if not keep_scenery(native):
                continue
            kind = native['Gyaml']
            if kind.startswith((*BACKDROP, 'Land_HrlCastle_Small_Rock_')):
                retired_scenery.append(dict(hash=native['Hash'], actor=kind, source_scene=source_path))
                continue
            # Do not bring stock event, bake, presence or AI bindings into the visit.
            item = {key: value for key, value in native.items() if key not in ('Links', 'Presence', 'Name')}
            item['Bakeable'] = False
            if item['Hash'] == castle_hash:
                item['Gyaml'] = GARDEN
            if item['Gyaml'] == tower_source:
                item['Gyaml'] = TOWER
            if item['Hash'] == tapestry['Hash']:
                item['Gyaml'] = TAPESTRY
            if item['Hash'] == BASIN_HASH:
                sx, sz = [size / native for size, native in zip(config['basin_size_xz'], basin_size, strict=True)]
                item['Scale'] = [sx, item['Scale'][1], sz]
                basin_report = dict(hash=BASIN_HASH, bounds=api.market_groups.bounds(
                    basin_model, [0.] * 3, item['Scale'], item['Translate'], api))
            scene['Actors'].append(item)
    used, srts = identity(scenes)
    y = start['Translate'][1]
    gallery = place_gallery(static, dynamic, donor, y, models, config, used, srts, api)
    candelabra = court.candelabra(dynamic)
    stations = court.sentry_lines(candelabra)
    corridor_models, corridor_assets = side_props.prepare(maps, tables, resource, raw, api)
    plan = corridors.add(static, dynamic, donor, gallery['floor_y'], config,
                         column_stack, used, srts, maps, tables, resource, raw, api, gallery=gallery,
                         gate_x=stations[0], corridor_assets=corridor_assets)
    plan['gate_candelabrum'] = clear_gate_candelabrum(candelabra[0], plan['arch'], models, api)
    # Fit player-only air walls after the gate stand has moved. The stock
    # gold stands have no runtime body here. Avoid a climbable solid base.
    plan['audience_candles'] = []
    for stand in candelabra:
        bounds = api.market_groups.bounds(models[stand['Gyaml']], stand.get('Rotate', [0.] * 3),
                                         stand.get('Scale', [1.] * 3), stand['Translate'], api)
        stop = dressing.torch_base(dynamic, f"Audience/{stand['Hash']}", bounds, 4., used, srts, api)
        plan['audience_candles'].append(dict(hash=stand['Hash'], bounds=bounds, collision=stop))
    plan['ceiling_patches'] = fit_ceiling_patches(static, plan, gallery, config, models, used, srts,
                                                 maps, tables, resource, raw, api)
    dais = plan['furniture']['rooms']['throne_dais'] = throne.add(
        static, plan, gallery, config['hall_prototype']['furnishing'], models, CEILING_CAP, used, srts, api)
    dais['backdrop'] = throne.backdrop(static, dais, plan['furniture']['rooms']['throne_pair_bounds'],
                                       models, used, srts, maps, tables, resource, raw, api)
    court_plan = court.add(static, dynamic, source_static, plan, maps, tables, resource, raw, api, used, srts, stations=stations)
    plan['gallery_tiles'] = fit_gallery_tiles(static, plan, court_plan['sentries'], models, used, srts, api)
    plan['shelf_flowers'], plan['shelf_crests'] = dress_angled_wall_shelves(
        static, source_dynamic, models, used, srts, api, plan['origin'][1])
    armory_plan = armory.add(static, plan, gallery, used, srts, maps, tables, resource, raw, api,
                             corridor_models=corridor_models, corridor_assets=corridor_assets)
    guest_plan = visitors.add(dynamic, plan['origin'], used, srts, maps, tables, resource, raw, api)
    kitchen_plan = kitchen.add(static, dynamic, plan, config['treasury_kitchen'], used, srts, maps, tables, resource, raw, api, radii)
    plan['furniture']['rooms']['impa_shelves'] = library.add(
        static, plan, used, srts, maps, tables, resource, raw, api)
    bedroom_plan = bedroom.add(static, plan, config['treasury_bedroom'], used, srts, maps, tables, resource, raw, api, radii)
    plan['floor_dressing'] = dressing.add(dynamic, plan, gallery, config['floor_dressing'], used, srts, tables, api)
    plan['furniture']['rooms'].update(rooms.add(
        static, plan, gallery, court_plan, armory_plan, plan['floor_dressing'],
        config['throne_room'], config['war_room'], used, srts, maps, tables, resource, raw, api, radii,
        corridor_assets=corridor_assets))
    plan['side_corridor_props'] = side_props.add(
        static, plan, gallery, armory_plan, config['side_corridor_props'], used, srts,
        corridor_models, corridor_assets, api)
    plan['room_camera_walls'] = castle_camera.add(dynamic, plan, gallery, armory_plan, used, srts, api)
    # Give the structural actors the first records in each layer. They are
    # independent of the decoration lists and retain their original masks.
    critical_rooms = {p['hash'] for wing in plan['wings'].values() for p in wing['trial']['rooms'].values()}
    static['Actors'].sort(key=lambda actor: actor['Gyaml'] != floors.SUPPORT)
    dynamic['Actors'].sort(key=lambda actor: actor['Hash'] not in critical_rooms)
    # Keep the gardens' music on the foot route all the way through both wings.
    reach = max(abs(wing['trial']['stop'][0] - plan['origin'][0]) for wing in plan['wings'].values())
    area = place(static, 'Area', f'{AREA}/MusicArea', [plan['origin'][0], y - 2., -245.],
                 [0.] * 3, [2. * reach + 6., 16., 70.], used, srts, api)
    music = place(static, 'BGM_ZeldaGarden', f'{AREA}/Music', [5.1, y + 2., -245.], [0.] * 3, [1.] * 3, used, srts, api)
    static['Actors'][-1]['Links'] = [{'Name': 'Reference', 'Gyaml': 'Reference',
                                    'Src': byml.U64(music['hash']), 'Dst': byml.U64(area['hash'])}]
    leaf = armory_plan['doors']['West'][-1]
    starts = byml.loads(shared[START_POSITIONS])
    starts[AREA] = {}
    royal_entry_plan = royal_entry.add(static, dynamic, source_static, source_dynamic, starts, leaf, gallery['floor_y'],
                                       maps, tables, resource, raw, api, radii, scene_path)
    arrival = royal_entry_plan['doors'][royal_entry.BACK]
    starts[AREA][''] = dict(starts[AREA][START])
    settings = byml.loads(raw(banc_path(castle.CASTLE)))
    location = castle.set_location(settings, settings['BaseLocation'], static, maps, resource, raw, api,
                                   scene=AREA, title=TITLE)
    lighting = refit_lighting(static, dynamic, donor, source_dynamic, config, y, used, srts, maps, resource, raw, api,
                              wing_fills=plan['fills'],
                              royal_lights=[light for wall in plan['royal'].values() for light in wall['lights']],
                              wing_sconces=[*plan['furniture']['candlelight'], kitchen_plan['glow'], *plan['floor_dressing']['lights']],
                              gate_candle=plan['gate_candelabrum'])
    climate = add_climate(settings, maps, resource, raw, api)

    for key in ('StaticCompoundMode', 'StaticCompoundUnitSize', 'SceneBakeType', 'OptimizeChangeBancUnits',
                'FoliageScene', 'SariaSongPlaceMessageChild'):
        settings.pop(key, None)
    settings.update(Banc={'Main': WORK}, IsForceSwitchChildOrAdult=False, IsGenerateAutogenGameData=False,
                    IsEnableBakeAO=False, IsEnableBakeLight=False, IsEnableBakeLightResource=False,
                    IsEnableBakeTextureLOD=False, LocationalLightScenePlacement=fmt.work(lighting['scene']))
    location_areas = castle.LOCATION_AREAS
    old_areas = maps[location_areas]
    areas = byml.loads(old_areas)
    dream_areas = kings.dreams.AREAS
    for area in (*kings.TIMES, *dream_areas.values()):
        areas[area] = deepcopy(areas[AREA])
    maps[location_areas] = byml.dumps(areas)
    resource.need(location_areas, resource.get(location_areas) + len(maps[location_areas]) - len(old_areas))
    first, _, cast_delta = bedroom.later_cast(
        static, dynamic, guest_plan, court_plan, kitchen_plan, bedroom_plan, WORK, WORK_TIME1)
    kings.load_flows(maps, resource)
    kings.layout.install_cast(maps, tables, resource, raw, api, radii)
    cast_delta['household'] = kings.layout.welcome_home(first, plan, guest_plan, kitchen_plan, api)
    kings.dreams.prepare_skeletons(maps, tables, resource, api)
    exterior = kings.layout.add_exterior(maps, royal_entry_plan['outside_scene'], source_static, starts, resource, raw, api,
                                        plan=plan, tables=tables, royal=royal_entry_plan)
    delivery_return = exterior.pop(bed_glow.RETURN_MARK)
    plan['delivery_dressing'] = exterior.pop('dressing')
    plan['delivery_mare'] = exterior.pop('mare')
    exterior_locks = exterior.pop('confinement')
    delivery_crates = {crate: exterior.pop(crate) for crate in kings.CRATES}
    rail_model = models[kings.layout.RAIL_SOURCE]
    wake = bedroom_plan['wake']
    template, = (a for a in source_dynamic['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == 'EntrancePos')
    gate = plan['handle']
    dx, dz = config['hall_prototype']['door_refit']['arrival_offset_xz']
    from_gate = [gate['position'][0] + dx, gallery['floor_y'], gate['position'][2] + dz]
    throne_box = plan['furniture']['rooms']['throne_pair_bounds']
    turn = math.copysign(math.pi / 4, throne_box['min'][0] - from_gate[0])
    gate_rot = [0., gate['rotation'][1] + turn, 0.]
    royal_entry_plan['boss_landing'] = dict(
        start=royal_entry.START_BOSS, position=from_gate, rotation=gate_rot,
        start_hash=place_start(starts[AREA], royal_entry.START_BOSS, royal_entry.START_BOSS, *first,
                               from_gate, gate_rot, api, template=template))
    versions = [(AREA, WORK, first)]
    bedroom_plan['glows'] = {AREA: bed_glow.install('Default', first, bedroom_plan, maps, resource, api)}
    by_area = {area: visit for visit, (area, _) in kings.VISITS.items()}
    quest_cast, quest_doors, quest_gates, quest_logic, first_day_intro = {}, {}, {}, {}, None
    for area, work in QUEST_WORKS.items():
        layers = deepcopy(scenes)
        for scene in layers:
            scene['FilePath'] = work
        cast, quest_gates[area], quest_logic[area] = kings.layout.dress_visit(
            layers, plan, bedroom_plan, royal_entry_plan, guest_plan, court_plan, kitchen_plan, api,
            area=area, rail_model=rail_model, maps=maps, resource=resource)
        if area == TIME4:
            party_music = install_feast_music(layers, music, maps, tables, resource, raw, api)
            dishes = kings.layout.lay_supper(layers, plan, models, api)
            dancers = kings.layout.dancing_couple(layers, raw, api)
        if area == kings.VISITS['A'][0]:
            intro_used, intro_srts = identity(layers)
            first_day_intro = kings.intro.install(layers[0], intro_used, intro_srts, maps, resource, api,
                                                flow=kings.ROOK_INTRO, plan=plan)
        old = royal_entry_plan['doors'][royal_entry.BACK]
        layers[1]['Actors'] = [a for a in layers[1]['Actors'] if a['Hash'] != old['start_hash']]
        starts[area] = {}
        gate_spawn = place_start(starts[area], royal_entry.START_BOSS, royal_entry.START_BOSS, *layers,
                                 from_gate, gate_rot, api, template=template)
        wake['hash'] = place_start(starts[area], wake['name'], wake['name'], *layers, wake['position'],
                                  wake['rotation'], api, template=template)
        if area in (TIME1, TIME3):
            place_start(starts[area], bed_glow.PREVIEW_MARK, bed_glow.PREVIEW_MARK, *layers,
                        list(bed_glow.PREVIEW_POS), [0., 0., 0.], api, template=template)
        if area == TIME3:
            place_start(starts[area], bed_glow.MAE_MARK, bed_glow.MAE_MARK, *layers,
                        list(bed_glow.MAE_POS), [0., bed_glow.MAE_YAW, 0.], api, template=template)
            place_start(starts[area], kings.layout.PASS_LANDING, kings.layout.PASS_LANDING, *layers,
                        list(kings.layout.PASS_POSITION), [0., kings.layout.PASS_YAW, 0.], api, template=template)
        bedroom_plan['glows'][area] = bed_glow.install(by_area[area], layers, bedroom_plan, maps, resource, api)
        starts[area][''] = dict(starts[area][wake['name']])
        quest_cast[area] = dict(cast, **exterior)
        quest_doors[area] = dict(
            exterior=dict(prompt=gate['hash'], start=royal_entry.START_BOSS, start_hash=gate_spawn,
                          position=from_gate, rotation=gate_rot))
        versions.append((area, work, layers))
    plan['throne_cat'] = castle_cat.install(versions, plan, maps, tables, resource, raw, api)
    dream_weather = kings.dreams.add_climate(maps, resource, raw, api)
    dream_report = {}
    for stage, area in dream_areas.items():
        work = WORK.replace(f'/{AREA}.', f'/{area}.')
        layers, details = kings.dreams.install(stage, scenes, work, plan, gallery, bedroom_plan,
                                              court_plan, guest_plan, kitchen_plan, rail_model, maps, resource, api)
        starts[area] = {}
        marker = wake['name'] if stage == 'Memory' else kings.dreams.COMBAT_START
        landing = place_start(starts[area], marker, marker, *layers, wake['position'],
                              wake['rotation'], api, template=template)
        starts[area][''] = dict(starts[area][marker])
        dream_report[area] = dict(details, stage=stage, landing=landing)
        versions.append((area, work, layers))
    omitted_bricks = set(plan['enclosure']['central']['yard_faces'])
    if config.get('diagnostic_omit_brick_walls', False):
        omitted_bricks.update(p['hash'] for run in plan['walls'].values() for p in run if p['actor'] == corridors.BRICK)
    if config.get('omit_courtyard_vault_bricks', False):
        omitted_bricks.update(p['hash'] for p in plan['enclosure']['vault']['cover'])
        omitted_bricks.update(p['hash'] for wing in plan['wings'].values() for face in wing['vault_walls']
                              for p in plan['walls'][face])
    for banc, work, layers in versions:
        path = banc_path(banc)
        storm = dream_weather if banc in dream_report else {}
        maps[path] = byml.dumps(dict(settings, Banc={'Main': work}) | storm)
        resource.need(path, len(maps[path]) + 65536)
        for layer, scene in zip(('Static', 'Dynamic'), layers, strict=True):
            path = scene_path(banc, layer)
            normal = byml.dumps(scene)
            resource.need(path, len(normal) + 65536)
            if layer == 'Static' and omitted_bricks:
                # The shared fit still supplies the original spans to collision and lighting.
                removed = {a['Hash']: a['Gyaml'] for a in scene['Actors'] if a['Hash'] in omitted_bricks}
                if removed.keys() != omitted_bricks or set(removed.values()) != {corridors.BRICK}:
                    raise ValueError('The castle omission must only remove the specified brick actors')
                normal = byml.dumps(dict(scene, Actors=[a for a in scene['Actors'] if a['Hash'] not in omitted_bricks]))
            maps[path] = normal
    registry = byml.loads(shared[hall.BANC_INFO])
    castle_row, = (row for row in registry if row['__RowId'] == castle.CASTLE)
    registry.extend(dict(castle_row, __RowId=area, BancMain=work, IsEnabledTimeSound=False)
                    | ({'SoundSceneryName': dream_weather['SoundSceneryName']} if area in dream_report else {})
                    for area, work, _ in versions)
    for path, data in (*tables.items(), (hall.BANC_INFO, registry), (START_POSITIONS, starts)):
        before = shared[path]
        shared[path] = byml.dumps(sorted(data, key=lambda row: row['__RowId']) if isinstance(data, list) else data)
        resource.need(path, resource.get(path) + max(0, len(shared[path]) - len(before)) + 8192)

    report['inside_hyrule_castle'] = dict(
        area=AREA, location=location, lighting=lighting, climate=climate, gallery=gallery, corridors=plan,
        basin=basin_report, dreams=dict(areas=dream_report, climate=dream_weather, light_multiplier=kings.dreams.THREEFOLD_LIGHT),
        times=dict(default=AREA, first_day=TIME1, midweek=TIME2, before_feast=TIME3, feast=TIME4,
                   visit_order=tuple(area for area, _ in kings.VISITS.values()), delivery_crates=delivery_crates,
                   delivery_return=delivery_return, exterior_confinement=exterior_locks,
                   bedroom=bedroom_plan, cast=cast_delta, quest_cast=quest_cast, quest_doors=quest_doors,
                   quest_gates=quest_gates, quest_logic=quest_logic, first_day_intro=first_day_intro,
                   party_music=party_music,
                   dinner_marks=dict(zelda=finale.ZELDA, ganondorf=finale.KING, zelda_yaw=finale.ZELDA_YAW,
                                     dishes=dishes, dancers=dancers),
                   audience_marks=dict(zelda=finale.THRONE_ZELDA, ganondorf=finale.THRONE_KING)),
        court=court_plan, armory=armory_plan, visitors=guest_plan, kitchen=kitchen_plan, royal_entry=royal_entry_plan,
        arrival=dict(hash=arrival['start_hash'], name=START, position=arrival['start_pos'], rotation=[0., math.pi, 0.],
                                         source_scene=source_paths[0], source_hash=GUARD_ENTRY_HASH,
                                         guard_hash=GUARD_HASH, event_hash=GUARD_EVENT_HASH),
        floor_assets=floor_assets, retired_scenery=retired_scenery,
        shell=dict(shell_asset, source_hash=castle_hash, source_scene=source_paths[0]),
        tapestry=dict(textile_asset, source_hash=TAPESTRY_HASH, source_scene=source_paths[1]),
        tower=tower_asset, music=music)
    if omitted_bricks:
        report['inside_hyrule_castle']['omitted_brick_placements'] = sorted(omitted_bricks)
