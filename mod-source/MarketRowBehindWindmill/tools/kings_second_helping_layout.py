"""Castle staging for revision 5, using the existing fitted rooms and doors."""
import math
from pathlib import Path

import castle_court as court
from castle_visitors import LIBRARY_SHOPPER, LIBRARY_SHOPPER_HASH
import character_talk as talk
from lake_details import place
from lake_talk import make_speaker
import pedestal_quest
import pond_playarea as hall


MARKET = 'Banc/Market/Market_Child_Static.bcett.byml.zs'
FORTRESS = 'Banc/GerudoFortress/GerudoFortress_Adult_Static.bcett.byml.zs'
LAKESIDE_LAB = 'Banc/HyruleField/HyruleField_Child_Static.bcett.byml.zs'
RANCH = 'Banc/HyruleField/HyruleField_Child_Static.bcett.byml.zs'
TALON_HASH = 5439531180495276262
DELIVERY_BOX = 'Obj_LonLonRanch_MovableBox_A_01'
DELIVERY_HASHES = (11300427473732780976, 16605064529628782428)
DONORS = {
    'Impa': (court.STOCK, 'Npc_Hylia_Impa_Child', 8233992157277836195, 'Act_Normal_Wait'),
    'Mare': (RANCH, 'Animal_Horse', 4726731908058142319, 'WaitStable'),
    # Six named guard posts, with the original bedroom guard unchanged.
    'Rook': (court.STOCK, 'Npc_Hylia_ImperialSoldier_001_Child', 15328378072339030767, 'Wait'),
    'Kit': (court.STOCK, 'Npc_Hylia_Soldier_021_Child', 13791255551109006406, 'Wait'),
    'Holt': (court.STOCK, 'Npc_Hylia_Soldier_013_Child', 5849184516331461612, 'Wait'),
    'GateGuard': (court.STOCK, 'Npc_Hylia_Soldier_017_Child', 4190347007581537023, 'Wait'),
    'HallGuard': (court.STOCK, 'Npc_Hylia_Soldier_024_Child', 5205105443331230277, 'Wait'),
    'PantryGuard': (court.STOCK, 'Npc_Hylia_Soldier_025_Child', 498294987750346090, 'Wait'),
    'Scientist': (LAKESIDE_LAB, 'Npc_Hylia_045_Child', 12047889013970795649, 'Act_Normal_Wait'),
    'Eda': (MARKET, 'Npc_Hylia_064_Child', 11158873521410576753, 'Act_Normal_Wait'),
    'Bram': (MARKET, 'Npc_Hylia_036_Child', 15060586324509820153, 'Act_Think_Wait'),
    'Mae': (MARKET, 'Npc_Hylia_062_Child', 16514655807344123642, 'Act_Normal_Wait'),
    'Len': (MARKET, 'Npc_Hylia_040_Child', 15570091230253756214, 'Act_Normal_Wait'),
    'Tess': (MARKET, hall.HOST_SOURCE, hall.HOST_HASH, hall.HOST_IDLE),
    'Toma': (MARKET, 'Npc_Hylia_031_Child', 9625513854061740615, 'Act_Normal_Wait'),
    'Lysa': (MARKET, 'Npc_Hylia_063_Child', 497698841158818475, 'Act_Itchy'),
    'Pell': (MARKET, 'Npc_Hylia_042_Child', 16138303853469229070, 'Act_Hipster_Wait'),
    'Orla': (MARKET, 'Npc_Hylia_056_Child', 13634581422549968716, 'Act_Joy_Wait'),
    'Noll': (MARKET, LIBRARY_SHOPPER, LIBRARY_SHOPPER_HASH, 'Act_Normal_Wait'),
    'Sela': (MARKET, 'Npc_Hylia_059_Child', 7363927325478168077, 'Act_Joy_Wait'),
    'Vara': (FORTRESS, 'Npc_Gerudo_001', 5366118530918270672, 'Act_Normal_Wait'),
    'Zali': (FORTRESS, 'Npc_Gerudo_004', 6439249586905623628, 'Act_Normal_Wait'),
    'Nima': (FORTRESS, 'Npc_Gerudo_005', 14511624818594946139, 'Act_Normal_Wait'),
    'Suri': (FORTRESS, 'Npc_Gerudo_006', 6405189521526170752, 'Act_Normal_Wait'),
}
# Mae and Bram face each other at the far end. Leave the King's chair empty.
DINNER_SEATS = dict(Mae=(0, .11), Bram=(1, -.08))
LEAD_CHAIRS = {'Zelda': 12, 'Ganondorf': 13}
CHAIR_IDLE = 'Act_SitChair_Wait'
# Direct full-body wait leaves in the corresponding NPCs' own AS graphs.
CHAIR_NODES = dict(Mae=448, Bram=453)
CHAIR_RISE = .18
TALK_SCALE = .53
CIVILIAN_BODIES = {
    'Impa': ('Npc_Hylia_WN_cct_Standing',),
    'Mare': ('EngineRom_Horse_Link_Body_0',),
    'Scientist': ('Npc_Hylia_MU_004_cct_Standing',),
    'Eda': ('Npc_Hylia_WO_cct_Standing',),
    'Bram': ('Npc_Hylia_MN_0XX_Tgt_0', 'Npc_Hylia_MN_0XX_cct_Sitting'),
    'Mae': ('Npc_Hylia_WN_cct_Standing', 'Npc_Hylia_WN_cct_Sitting'),
    'Len': ('Npc_Hylia_MO_cct_Standing',),
    'Tess': ('Npc_Hylia_WF_cct_Standing',),
    'Toma': ('Npc_Hylia_MN_0XX_Tgt_0',),
    'Lysa': ('Npc_Hylia_WN_cct_Standing',),
    'Pell': ('Npc_Hylia_MN_0XX_Tgt_0',),
    'Orla': ('Npc_Hylia_WF_cct_Standing',),
    'Noll': ('Npc_Hylia_MN_0XX_Tgt_0',),
    'Sela': ('Npc_Hylia_WN_cct_Standing',),
    'Vara': ('Npc_Gerudo_GEN_cct_Standing',),
    'Zali': ('Npc_Gerudo_GEN_cct_Standing',),
    'Nima': ('Npc_Gerudo_GEN_cct_Standing',),
    'Suri': ('Npc_Gerudo_GEN_cct_Standing',),
}
KING_BODY = {'min': [-.44, -.025, -.37], 'max': [.44, court.GANON_STOP_HEIGHT, .45]}
KNEEL = court.ACTOR_IDLE[court.GANON]
ROOK_POSITION = (-59.6, 127.528305, -262.75)
RAIL = 'HyruleCastle_KingsSecondHelping_PrepRail'
RAIL_SOURCE = 'Land_HrlCity_Shop_Inside_E_Fence'
RAIL_HASH = 11328407950441148751
PASS_LANDING = 'HyruleCastle_KingsSecondHelping_PassLanding'
# In the aisle on Zelda's side of the fence, well away from its guard.
PASS_POSITION = (71.15, 127.50330505, -261.32)
PASS_YAW = 1.57
FEAST_MAP = 'Logic/HyruleCastle_KingsSecondHelping_Feast.logic.module.ainb'
# EastGallery seals the mouth before either festive alcove or the service
# corridor. Its ends overlap the backing pier and the side-wall return.
FESTIVE_WING_GATE = 'EastGallery'
FESTIVE_WING_X = 26.20
GATE_SPANS = {
    FESTIVE_WING_GATE: ((FESTIVE_WING_X, -259.22), (26.67, -252.63), 3),
    'Kitchen': ((72.38, -262.43), (72.69, -260.48), 1),
}
PASSAGE_AREA = 'GalleryCrossing'
PASSAGE_REQUEST = 'ImpaRequest'
DINNER_POSE = 'HyruleCastle_KingsSecondHelping_DinnerPose'
# Relative to the interaction point at the table edge.
DINNER_TALK_AREA = ((-2.46, -1.74, -2.22), (2.46, 1.74, 2.52))
FEAST_BINDINGS = dict(Audience=False, VaraThrone=False, AudienceLink=False, Ganondorf=True,
                      DinnerTalk=True, VaraDinner=True)


def standing_collision():
    import kings_second_helping_finale as cinema

    # The frozen standing clip displaces the mesh by over three metres.
    dx, _, dz = cinema.STANDING_ROOT
    return {edge: [x + dx, y, z + dz] for edge, (x, y, z) in KING_BODY.items()}


def install_cast(maps, tables, resource, raw, api, radii):
    import kings_second_helping as q
    from light_temple_phantom import STANDING_AS, STANDING_PROJECT, prepare_pose_actor
    from kings_second_helping_patrols import ACTORS, pack as patrol_pack

    native = {}
    for role, (source, donor, marker, idle) in DONORS.items():
        if source not in native:
            native[source] = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(source))['Actors']}
        if native[source].get(marker) != donor:
            raise ValueError(f'Unexpected donor for {role}: {donor}')
        for pose in (False, True) if role in DINNER_SEATS else (False,):
            speaker, command = (q.seated_actor(role), CHAIR_IDLE) if pose else (q.actor(role), idle)
            if ACTORS.get(role) == speaker:
                continue  # Inspector only. The patrol pack below owns this name.
            root = f'AI/{speaker}.root.ainb'
            compiled = {root: (talk.ASSETS / Path(root).name).read_bytes(),
                        talk.flow_path(speaker): maps[talk.flow_path(speaker)]}
            guard = source == court.STOCK and role != 'Impa'
            body = court.SOLDIER_SHAPE if guard else CIVILIAN_BODIES[role][int(pose)]
            maps.update(make_speaker(speaker, donor, body, command, compiled, tables, resource, raw, api,
                                     close_talk=True, talk_radius_scale=.90 if role == 'Mare' else TALK_SCALE, tight_talk=True,
                                     seat_clip=(donor, CHAIR_NODES[role], CHAIR_IDLE) if pose else None,
                                     ambient_clip=court.SOLDIER_IDLE if guard else None, keep_equipment=guard))
        if role in ACTORS:
            event = q.actor(role)
            patrol_pack(ACTORS[role], maps, tables, resource, raw, api, role=role, model=donor,
                        shape=CIVILIAN_BODIES[role][0], stock_event=event, event_blob=maps[talk.flow_path(event)])

    audience = q.actor('Audience')
    prepare_pose_actor(audience, court.GANON_AS, [{'ModelProjectName': court.GANON_PROJECT}], 1.,
                       maps, tables, resource, raw, api,
                       talk_root=(talk.ASSETS / f'{audience}.root.ainb').read_bytes(),
                       collision_bounds=court.GANON_BODY, tight_talk=True, talk_radius_scale=TALK_SCALE)

    prepare_pose_actor(DINNER_POSE, STANDING_AS, [{'ModelProjectName': STANDING_PROJECT}], 0.,
                       maps, tables, resource, raw, api, collision_bounds=standing_collision(), voiced=True)
    maps.update(hall.door_pack(q.actor('Ganondorf'), tables, resource, raw, api, radii,
                               invisible=True, talk_area=DINNER_TALK_AREA))

    railing, = (a for a in api.byml.loads(raw(MARKET))['Actors'] if a['Hash'] == RAIL_HASH)
    if railing['Gyaml'] != RAIL_SOURCE:
        raise ValueError('The preparation rail donor changed')
    output, _ = api.static_props.make(RAIL, RAIL_SOURCE, None, tables, resource, raw, api, radii=radii)
    maps.update(output)
    for crate in q.CRATES:
        maps.update(hall.door_pack(crate, tables, resource, raw, api, radii, check=True, invisible=True,
                                   check_distance=1.1))
    maps.update(hall.door_pack(q.CASTLE_BED, tables, resource, raw, api, radii, check=True, invisible=True))
    maps.update(hall.door_pack(q.QUEST_EXIT, tables, resource, raw, api, radii, open_box=True,
                               open_area=((-1.77, -1.35, 0.), (1.77, 1.35, 2.45))))


def compile_logic(romfs, destination):
    from ainb import AINB
    import kings_second_helping as q
    from light_temple_finale import MapLogic
    from pond_zora import TIME_DONOR

    npc, *_ = AINB.from_binary((romfs / TIME_DONOR).read_bytes()).as_dict()['Nodes']
    graph = MapLogic(romfs, FEAST_MAP)
    graph.templates['ActorLogicNpc'] = npc
    state = graph.flag(q.AUDIENCE)
    ready, initial = graph.gate(state, state)
    import heroes_call
    retire = graph.delay(ready, 3.)
    spell = graph.flag(heroes_call.SPELL)
    seated, gone = graph.gate(ready, graph.gate(spell, spell)[1])
    for name, enabled in FEAST_BINDINGS.items():
        template = 'ActorLogicNpc' if name.startswith('Vara') or name == 'AudienceLink' else 'ActorLogicSimpleActor'
        if name in ('Ganondorf', 'DinnerTalk'):
            graph.controller(name, seated, gone, template=template, respawn=True)
            continue
        graph.controller(name, ready if enabled else initial, initial if enabled else retire,
                         template=template, respawn=enabled)
    from fortress_visit import bind_bool
    crossing = q.intro.exit_trigger(graph, romfs, q.ASIDE_SEEN, q.AUDIENCE, area_name=PASSAGE_AREA)
    _, fresh = graph.gate(graph.flag(q.ATE), graph.flag(q.SERVED), graph.flag(q.DONE), either=True)
    trigger, _ = graph.gate(crossing, fresh, graph.flag(q.FEAST))
    request = graph.node('ActorLogicEventRequestActor', PASSAGE_REQUEST)
    bind_bool(request, 'EventRequestTrigger', trigger)
    graph.write(destination / Path(FEAST_MAP).name)



def install_group(dynamic, path, records, used, maps, resource, api):
    from pond_zora import add_presence

    add_presence(dynamic, path, records.items(), used, maps, resource, api)
    return dict(path=path, bindings={name: record['hash'] for name, record in records.items()})


def gate(dynamic, name, y, rail_model, used, srts, api):
    from community_hall import PLAYER_BARRIER, place_barrier

    (x0, z0), (x1, z1), _ = GATE_SPANS[name]
    if name == FESTIVE_WING_GATE:
        from castle_floor import slab

        # A solid floor-to-ceiling backing also blocks monsters. The
        # player-only quest rails elsewhere would let pursuit spill inside.
        blocker = slab(dynamic, f'{name}/QuestCollision', (x0, x1), (z0, z1), y + 7.55, used, srts, api,
                       thickness=7.575)
    else:
        blocker = place_barrier(dynamic, PLAYER_BARRIER, name + '/QuestCollision',
                                ([x0, y - .025, z0], [x1, y + 2.6, z1]), used, srts, api)
    dynamic['Actors'][-1]['Name'] = name + 'Block'
    rails = rail_panels(dynamic, name, y, rail_model, used, srts, api, GATE_SPANS[name])
    return {name + 'Block': blocker, **rails}


def rail_panels(dynamic, name, y, rail_model, used, srts, api, span, *, frame=None):
    (x0, z0), (x1, z1), panels = span
    result = {}
    along_x = x1 - x0 > z1 - z0
    size = [rail_model['ModelAabbMax'][axis] - rail_model['ModelAabbMin'][axis] for axis in 'XYZ']
    along = 0 if size[0] > size[2] else 2
    rotation = [0., (0. if along == 0 else math.pi / 2) + (0. if along_x else math.pi / 2), 0.]
    if frame:
        rotation[1] += frame[1][1]
    length = max(x1 - x0, z1 - z0)
    for i in range(panels):
        fraction = (i + .5) / panels
        center = [x0 + (x1 - x0) * (fraction if along_x else .5),
                  z0 + (z1 - z0) * (.5 if along_x else fraction)]
        if frame:
            center = api.local_offset(*frame, [center[0], 0., center[1]])[::2]
        scale = [min(1.05, .40 / max(dim, .01)) for dim in size]
        scale[along], scale[1] = length / panels / size[along], 1.10 / size[1]
        point = api.static_props.fit(rail_model, center, y + .02, rotation, scale, api)
        label = f'{name}Rail{i}'
        placed = place(dynamic, RAIL, name + '/' + label, point, rotation, scale, used, srts, api)
        dynamic['Actors'][-1]['Name'] = label
        result[label] = dict(placed, source_actor=RAIL_SOURCE, source_scene=MARKET, source_hash=RAIL_HASH,
                             bounds=api.market_groups.bounds(rail_model, rotation, scale, point, api))
    return result


def dancing_couple(layers, raw, api):
    """Keep the native linked partner, dance schedule, collision and Talk."""
    from farore_well import identity
    import kings_second_helping_finale as cinema

    stock = {a['Hash']: a for a in api.byml.loads(raw(MARKET))['Actors']}
    couple = stock[17509873667496595155]
    reference, = couple['Links']
    anchor = stock[reference['Dst']]
    if (couple['Gyaml'], reference['Name'], anchor['Gyaml']) != ('Npc_Hylia_008_Child', 'Reference', 'AnchorAction1'):
        raise ValueError('Castle Town dancing couple or their anchor changed')
    used, srts = identity(layers)
    scene = layers[0]
    result = {}
    for role, src in (('couple', couple), ('anchor', anchor)):
        # Both start on the level dance floor. Keep the Market's horizontal
        # approach to the anchor and preserve the original movement radius.
        pos = [x + a - b for x, a, b in zip(cinema.DANCE, src['Translate'], anchor['Translate'], strict=True)]
        pos[1] = cinema.FLOOR
        mark = place(scene, src['Gyaml'], 'Feast/Dance/' + role, pos, [0.] * 3, [1.] * 3, used, srts, api)
        result[role] = dict(mark, actor=src['Gyaml'], source_scene=MARKET, source_hash=src['Hash'])
    pair, target = scene['Actors'][-2:]
    pair.update(MoveRadius=couple['MoveRadius'], Links=[dict(reference, Src=pair['Hash'], Dst=target['Hash'])])
    return result


def lay_supper(layers, plan, models, api):
    """Dress only the feast, using the same shallow pan as the castle stove."""
    import kings_second_helping_finale as cinema
    from farore_well import identity

    used, srts = identity(layers)
    furniture = plan['furniture']
    table = furniture['rooms']['banquet']
    pan = furniture['assets']['SmallPan']
    model = models[pan['source_actor']]
    # Same Lon Lon table as hall_furnishings.serving.surfaces.Table.
    # The model bounds include the inkwell and quill above the cloth.
    top = table['bounds']['min'][1] + 1.02 * table['scale'][1] - .05
    dishes = {}
    for role, mark, edge, inset, yaw in (
            ('Ganondorf', cinema.KING, 'max', -.31, .12),
            ('Zelda', cinema.ZELDA, 'min', .40, math.pi - .09)):
        center = [mark[0], table['bounds'][edge][2] + inset]
        # Fit from the base after scaling so the smaller bowl sits flush too.
        rotation = [0., yaw, 0.]
        scale = [.78 * (.90 if role == 'Zelda' else 1.)] * 3
        point = api.static_props.fit(model, center, top, rotation, scale, api)
        dish = place(layers[0], pan['actor'], f'Feast/Stew/{role}', point, rotation, scale, used, srts, api)
        dishes[role] = dict(dish, **pan, support_hash=table['hash'], surface_y=top,
                            bounds=api.market_groups.bounds(model, rotation, scale, point, api))
    return dishes


def welcome_home(layers, plan, guests, kitchen, api):
    """Dress only the Time 0 copy. The four town visitors share staff models."""
    import kings_second_helping as q
    from castle_royal_entry import PRESENCE
    from farore_well import identity

    _, dynamic = layers
    visitors = {guest['hash'] for guest in guests.values()}
    for actor in dynamic['Actors']:
        if actor['Hash'] in visitors:
            actor['Presence'] = pedestal_quest.presence(PRESENCE, negated=True)
    pot = kitchen['cauldron']['bounds']
    pot_x = (pot['min'][0] + pot['max'][0]) / 2
    # Only the regular household is on duty outside the four story visits.
    posts = {
        'Rook': ('Retiring room door', ROOK_POSITION[0], ROOK_POSITION[2], -.66),
        'Len': ('War room table', -55.94, -257.55, 2.48),
        'Kit': ('Library entrance', -34.70, -263.85, 1.12),
        'Eda': ('Library shelves', -22.55, -273.72, -.63),
        'Mae': ('Throne room, west aisle', -7.65, -262.77, -1.02),
        'HallGuard': ('Main doors', -.65, -270.70, .63),
        'Tess': ('East gallery', 20.89, -260.18, -2.32),
        'Bram': ('Storeroom aisle', 65.85, -260.05, -math.pi / 2),
        'PantryGuard': ('Kitchen door', 71.24, -262.23, -1.02),
        'Toma': ('Kitchen hearth', pot_x - .38, pot['min'][2] - .67, -1.18),
    }
    if posts.keys() != q.copy.HOME.keys():
        raise ValueError('Every household member needs a Time 0 greeting and a post')
    used, srts = identity(layers)
    staff = {}
    for role, (room, x, z, yaw) in posts.items():
        source, donor, marker, idle = DONORS[role]
        at = [x, plan['origin'][1] + .025, z]
        record = place(dynamic, q.actor(role), q.TAG + '/Home/' + role, at, [0., yaw, 0.],
                       [1.] * 3, used, srts, api)
        dynamic['Actors'][-1].update(Name=role, Presence=pedestal_quest.presence(PRESENCE))
        staff[role] = dict(record, room=room, actor=q.actor(role), source_actor=donor,
                           source_scene=source, source_hash=marker, idle=idle)
    return staff


def dress_visit(layers, plan, bedroom_plan, royal, guests, court_plan, kitchen, api, *, area, rail_model,
                maps, resource):
    import kings_second_helping as q
    import kings_second_helping_finale as cinema
    from castle_royal_entry import BACK
    from farore_well import identity

    static, dynamic = layers
    prototype = {g['hash'] for g in guests.values()}
    prototype.add(court_plan['ganondorf']['hash'])
    if area != q.TIME4:
        prototype.update(court_plan[npc]['hash'] for npc in ('link', 'zelda'))
    prototype.add(kitchen['cook']['hash'])
    # The west corridor stays decorative. Exit by the throne-room door.
    prototype.add(royal['doors'][BACK]['hash'])
    repoint = {
        bedroom_plan['sleep']['hash']: q.CASTLE_BED,
        plan['handle']['hash']: q.QUEST_EXIT,
    }
    for scene in layers:
        scene['Actors'] = [a for a in scene['Actors'] if a['Hash'] not in prototype]
        for instance in scene['Actors']:
            if instance['Hash'] in repoint:
                instance['Gyaml'] = repoint[instance['Hash']]
                if instance['Gyaml'] == q.QUEST_EXIT:
                    instance['Presence'] = pedestal_quest.presence(royal['presence'])

    # X/Z marks sit on the shared floor. Seated actors use the fitted chair
    # rather than the table or a guessed seat offset.
    _, y, _ = plan['origin']
    placements = {'Rook': ('Outside the retiring room', ROOK_POSITION[0], ROOK_POSITION[2], -.66)}
    library = {'Kit': ('Library entrance', -34.70, -263.85, 1.12)}
    eda = ('Library, reading aisle', -22.55, -273.72, -.63)
    seats = {}
    gates, modifiers = {}, {}
    pantry = ('Festive hall entrance', 42.96, -268.14, -.80)
    if area == q.TIME1:
        placements.update(library, Eda=eda,
                          Len=('Armory, planning table', -55.94, -257.55, 2.48),
                          Mae=('Throne room, beside the main doors', -4.10, -269.60, -1.08),
                          Tess=('Throne room, west side of the courtyard window', 3.35, -260.70, .52),
                          HallGuard=('Library wing boundary', -19.25, -255.55, -1.18))
    elif area == q.TIME2:
        end = max(plan['furniture']['rooms']['library_planters'], key=lambda p: p['greenery']['anchor'][0])
        planter_x, _, planter_z = end['greenery']['anchor']
        # Face the last bookcase on the right, leaving the rear cross-aisle clear.
        shelves = plan['furniture']['rooms']['library']
        case = max((book['bounds'] for row in shelves for book in row),
                   key=lambda b: (b['max'][0], -b['min'][2]))
        placements.update(library,
                          Mae=('Library, back-right bookcase', case['max'][0] + 1.05, case['min'][2] + .55, -math.pi / 2),
                          Eda=('Library, across from Kit beside the planter row', planter_x + 1.65, planter_z, -3 * math.pi / 4),
                          Scientist=('Library, open side of the sitting area', -26.19, -249.25, -2.52),
                          Toma=('Throne hall, west side', -8.45, -267.45, .82),
                          Bram=('Throne hall, west side', -4.98, -269.28, -1.07),
                          HallGuard=('Throne hall, courtyard-side post', 17.70, -260.65, -1.99),
                          PantryGuard=('Outside the festive wing gate', 24.65, -256.06, -2.13))
    elif area == q.TIME3:
        pot = kitchen['cauldron']['bounds']
        pot_x = (pot['min'][0] + pot['max'][0]) / 2
        # Stand at the aisle end of the library sofa, facing Rook's post.
        sofa, = (p['bounds'] for p in plan['furniture']['parlors']['West/South'] if p['role'] == 'Sofa')
        cobbler = (sofa['max'][0] + .60, y, sofa['min'][2] - 1.65)
        placements.update(library,
                          Len=('Library, beside the sofa', cobbler[0], cobbler[2], cinema.facing(cobbler, ROOK_POSITION)),
                          Mae=('Main hall, west side', -7.65, -262.77, -1.02),
                          Bram=('Main hall, grand doors', -1.84, -268.39, -.75),
                          Tess=('Throne room, east side of the courtyard window', 6.90, -260.55, -.79),
                          HallGuard=('Storeroom, facing the hall', 65.85, -260.05, -math.pi / 2),
                          PantryGuard=('Kitchen threshold, storeroom side', 71.24, -262.23, -1.02),
                          Toma=('Kitchen, left of the cauldron from the entry aisle', pot_x - .38, pot['min'][2] - .67, -1.18))
    else:
        pose_origin = api.local_offset(cinema.KING, [0., cinema.KING_PIVOT_YAW, 0.],
                                       [-x for x in cinema.STANDING_ROOT])
        placements.update(
            HallGuard=('Entrance wall, clear of the audience', -.65, -270.70, .63),
            Audience=('On the central window and twin thrones’ axes', cinema.THRONE_KING[0], cinema.THRONE_KING[2], math.pi / 2),
            Ganondorf=('Aisle side of the banquet table, animation-corrected pivot',
                       pose_origin[0], pose_origin[2], cinema.KING_PIVOT_YAW),
            VaraThrone=('Throne side, clear of the north planters', 11.83, -271.18, -.46),
            Impa=('In the passage from the throne room to the ballroom', cinema.IMPA[0], cinema.IMPA[2],
                  cinema.facing(cinema.IMPA, cinema.ASIDE_ZELDA)),
            VaraDinner=('Far corner of the festive hall, beside her king', 44.37, -274.16, -.72),
            Kit=('Festive hall door, west post', 33.13, -268.70, 1.22),
            Zali=('Festive hall door, east post', 44.39, -268.23, -1.21),
            Toma=('Festive hall, serving aisle', 44.69, -272.88, -1.30),
            Lysa=('West edge of the dance floor', 33.02, -264.47, 1.64),
            Pell=('Beside the musicians’ tables, watching the dancers', 37.93, -264.72, -1.44),
            Sela=('Apart from the dancers, looking toward Ganondorf', 37.62, -260.10, 2.81),
            Eda=('West of the third tea table', 45.32, -263.53, 1.55),
            Len=('Southwest of the third tea table', 46.60, -261.90, 2.50),
            Tess=('Southeast of the third tea table', 48.45, -261.94, -2.62),
            Noll=('By the banquet table', 37.89, -269.75, 2.21),
            PantryGuard=pantry,
        )
        _, lx, lz, _ = placements['Lysa']
        ox, oz = 34.78, -269.36
        placements['Orla'] = ('Beside Kit, watching Lysa', ox, oz, math.atan2(lx - ox, lz - oz))
        chairs = plan['furniture']['rooms']['banquet_seats']
        seats = {role: chairs[index] for role, (index, _) in DINNER_SEATS.items()}
        # Keep the entire chair row. Only the two leads have custom marks.
        for role, index in LEAD_CHAIRS.items():
            seat = chairs[index]
            placed, = (a for a in static['Actors'] if a['Hash'] == seat['hash'])
            x, _, z = cinema.ZELDA if role == 'Zelda' else cinema.KING
            placed['Translate'] = [x, seat['position'][1], z + (-.10 if role == 'Zelda' else .32)]
        for role, seat in seats.items():
            forward = .40 if role == 'Bram' else .30
            pos = api.local_offset(seat['position'], seat['rotation'], [0., 0., forward])
            placements[role] = ('Banquet table', pos[0], pos[2], seat['rotation'][1] + DINNER_SEATS[role][1])

    if area == q.TIME3:
        placements['Kit'] = ('Back of the library, between the stacks', -33.85, -272.25, .48)
        for role, route in q.patrols.ROUTES.items():
            x, z = route[0]
            finish = route[1]
            yaw = math.atan2(finish[0] - x, finish[1] - z) - .14
            placements[role] = (q.patrols.ROOM[role] + ' inspection', x, z, yaw)
    used, srts = identity(layers)
    records = {}
    for binding, (room, px, pz, yaw) in placements.items():
        role = ('PantryGuard' if binding.startswith('Pantry') else
                'Vara' if binding.startswith('Vara') else binding)
        seat = seats.get(role)
        speaker = q.seated_actor(role) if seat else q.actor(role)
        if area == q.TIME3:
            speaker = q.patrols.ACTORS.get(role, speaker)
        if role in ('Audience', 'Ganondorf'):
            source, donor, donor_hash = court.STOCK, court.GANON_SOURCE, None
            idle = KNEEL if role == 'Audience' else 'Wait'
        else:
            source, donor, donor_hash, idle = DONORS[role]
        py = seat['bounds']['min'][1] + CHAIR_RISE if seat else y + .025
        if binding == 'Ganondorf':
            speaker = DINNER_POSE
            py = cinema.KING[1]
        scale = [1.] * 3
        loc = place(dynamic, speaker, f'{q.TAG}/{binding}', [px, py, pz], [0., yaw, 0.], scale, used, srts, api)
        dynamic['Actors'][-1]['Name'] = binding
        records[binding] = dict(loc, actor=speaker, role=role, room=room, source_actor=donor,
                                source_scene=source, source_hash=donor_hash, idle=CHAIR_IDLE if seat else idle)
        if seat:
            records[binding]['chair'] = seat['hash']

    for name in {q.TIME1: (FESTIVE_WING_GATE,), q.TIME2: (FESTIVE_WING_GATE,),
                 q.TIME3: ('Kitchen',), q.TIME4: ()}[area]:
        group = gate(static, name, y, rail_model, used, srts, api)
        gates.update(group)
        if area == q.TIME3:
            # Resolve the closed collision and rails at Banc creation, even
            # on a fresh game where no map-logic controller has run yet.
            for instance in static['Actors'][-len(group):]:
                instance['Presence'] = pedestal_quest.presence(q.ADMITTED, negated=True)
    if area == q.TIME4:
        link = court_plan['link']
        # Native presence covers a game loaded after the audience. The
        # feast module also retires him immediately when Ganondorf moves.
        owner, instance = next((scene, a) for scene in layers for a in scene['Actors'] if a['Hash'] == link['hash'])
        instance['Presence'] = pedestal_quest.presence(q.AUDIENCE, negated=True)
        instance['Name'] = 'AudienceLink'
        if owner is static:
            static['Actors'].remove(instance)
            dynamic['Actors'].append(instance)
        # Both the model and its Talk target appear on audience completion,
        # including a load straight into the feast after the audience.
        import heroes_call
        import light_temple_phantom as phantom
        # Change marks under the fade. Neither NPC should be bound to
        # the dinner event's invisible Talk target before the spell.
        guard = (42.96, cinema.FLOOR, -267.77)
        for role, mark, yaw in (
            ('Impa', cinema.SPELL_IMPA, math.radians(-28.)),
            ('PantryGuard', guard, cinema.facing(guard, records['Zali']['position'])),
        ):
            before, = (a for a in dynamic['Actors'] if a['Hash'] == records[role]['hash'])
            before['Presence'] = pedestal_quest.presence(heroes_call.SPELL, negated=True)
            name = 'Spell' + role
            modifiers[name] = place(dynamic, q.actor(role), q.TAG + '/' + name, list(mark),
                                    [0., yaw, 0.], [1.] * 3, used, srts, api)
            dynamic['Actors'][-1].update(Name=name, Presence=pedestal_quest.presence(heroes_call.SPELL))
        # The folded-arm clip faces +X. Roll it onto its back behind the
        # chair, compensating for the animation's off-centre root.
        roll = [0., 0., math.pi / 2]
        pivot = api.local_offset(cinema.BOOTS, roll, [-v for v in cinema.STANDING_ROOT])
        place(dynamic, phantom.STANDING_ACTOR, q.TAG + '/Unconscious', pivot, roll, [1.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Presence'] = pedestal_quest.presence(heroes_call.SPELL)
        place(dynamic, cinema.SPELL_SOUND, q.TAG + '/SpellSound', cinema.HEART,
              [0.] * 3, [1.] * 3, used, srts, api)
        heroes_call.place_light(dynamic, cinema.HEART, used, srts, api)
        x, _, z = cinema.KING
        target = place(dynamic, q.actor('Ganondorf'), q.TAG + '/DinnerTalk',
                       [x, cinema.FLOOR + .95, z - .72], [0.] * 3, [1.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Name'] = 'DinnerTalk'
        modifiers['dinner_talk'] = dict(target, actor=q.actor('Ganondorf'), area=DINNER_TALK_AREA)
        available = dict(records, AudienceLink=link, DinnerTalk=target)
        controls = {key: available[key] for key in FEAST_BINDINGS}
        from castle_floor import slab
        x, y, z = cinema.ZELDA
        modifiers['seat'] = slab(dynamic, 'ZeldaDinnerSeat', (x - .35, x + .35), (z - .36, z + .26),
                                 y - .025, used, srts, api, thickness=.46)
        # Span the same wall-to-wall crossing as the earlier festival gate.
        (x0, z0), (x1, z1), _ = GATE_SPANS[FESTIVE_WING_GATE]
        center = [(x0 + x1) / 2, cinema.FLOOR + .35, (z0 + z1) / 2]
        for name, kind, size in ((PASSAGE_AREA, 'Area', [1.6, 2.8, z1 - z0]),
                                 (PASSAGE_REQUEST, 'EventRequestActor', [1.] * 3)):
            controls[name] = place(dynamic, kind, q.PASSAGE + '/' + name, center, [0.] * 3, size, used, srts, api)
            dynamic['Actors'][-1]['Name'] = name
            if name == PASSAGE_REQUEST:
                dynamic['Actors'][-1]['Dynamic'] = {'RequestEventName': talk.event_name(q.PASSAGE)}
        modifiers.update(install_group(dynamic, FEAST_MAP, controls, used, maps, resource, api))
    if area == q.TIME3:
        modifiers['inspection'] = q.patrols.install(static, used, srts, maps, resource, api)
    return records, gates, modifiers


def add_exterior(maps, path, source_static, starts, resource, raw, api, *, plan, tables, royal):
    import kings_second_helping as q
    from castle_bed_glow import RETURN_MARK
    from castle_royal_entry import NORTH_ENTER, NORTH_EXIT, OUTER_ENTER, OUTER_EXIT, PRESENCE, STOCK, gate_courtyard_zelda
    from castle_floor import slab
    from farore_well import identity, place_start

    static_path = path.replace('_Dynamic.', '_Static.')
    static_raw = maps.get(static_path) or raw(static_path)
    static, dynamic = api.byml.loads(static_raw), api.byml.loads(maps[path])
    gate_courtyard_zelda(static)
    used, srts = identity((static, dynamic))
    result = {}
    for role, yaw in (('Holt', 2.83), ('GateGuard', -2.63)):
        source, donor, marker, idle = DONORS[role]
        native, = (a for a in static['Actors'] if a['Hash'] == marker and a['Gyaml'] == donor)
        original = next(a for a in source_static['Actors'] if a['Hash'] == marker)
        if native.get('Presence'):
            # Preserve a stock presence rule rather than overriding it.
            raise ValueError(f'{role} already has a stock presence condition')
        native['Presence'] = pedestal_quest.presence(PRESENCE, negated=True)
        binding = q.actor(role)
        record = place(dynamic, binding, q.TAG + '/Exterior' + role, original['Translate'],
                       [0., yaw, 0.], [1.] * 3, used, srts, api)
        dynamic['Actors'][-1]['Presence'] = pedestal_quest.presence(PRESENCE)
        result[role] = dict(record, room='Exterior north gate', actor=binding, source_actor=donor,
                            source_scene=source, source_hash=marker, idle=idle)
    originals = {a['Hash']: a for a in source_static['Actors']}
    if originals[TALON_HASH]['Gyaml'] != 'Npc_Hylia_Talon_Child':
        raise ValueError('The delivery nook no longer has the sleeping Talon landmark')
    for actor in (NORTH_ENTER, NORTH_EXIT, OUTER_ENTER, OUTER_EXIT):
        record, = (a for a in dynamic['Actors'] if a['Hash'] == royal['doors'][actor]['hash'])
        record['Presence'] = pedestal_quest.presence(q.HEDGE_GATE_WINDOW)
    for box_hash in DELIVERY_HASHES:
        # Keep the original crates and their links in the stock timeline only.
        original, = (a for a in static['Actors'] if a['Hash'] == box_hash and a['Gyaml'] == DELIVERY_BOX)
        if original.get('Presence'):
            raise ValueError('The stock delivery crate gained an unexpected condition')
        original['Presence'] = pedestal_quest.presence(q.QUEST_GROUNDS, negated=True)
    _, ground, _ = originals[DELIVERY_HASHES[0]]['Translate']
    assets = plan['furniture']['assets']
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    dressing = {}

    def prop(name, role, x, z, degrees, size, base):
        cut = assets[role]
        model = models[cut.get('model_actor', cut['source_actor'])]
        rotation, scale = [0., math.radians(degrees), 0.], [size] * 3
        at = api.static_props.fit(model, [x, z], base, rotation, scale, api)
        placed = place(static, cut['actor'], q.TAG + '/Deliveries/' + name, at, rotation, scale, used, srts, api)
        static['Actors'][-1]['Presence'] = pedestal_quest.presence(q.DAY_ONE_DELIVERIES)
        bounds = api.market_groups.bounds(model, rotation, scale, at, api)
        dressing[name] = dict(placed, role=role, actor=cut['actor'], bounds=bounds)
        return bounds

    y = ground + .007
    fruit = prop('FruitDelivery', 'FruitCrateStack', 31.52, -145.80, 7., .64, y)
    prop('SouthernCases', 'SupplyCases', 31.65, -147.37, -8., .65, y)
    base = prop('WallCrate', 'Crate', 31.82, -144.30, 12., .72, y)
    prop('SmallStackTop', 'Crate', 31.87, -144.24, -12., .43, base['max'][1])
    prop('BackCrate', 'Crate', 32.47, -145.00, -13., .59, y)
    prop('NorthCrate', 'Crate', 31.92, -143.40, 4., .63, y)
    prop('FarCrate', 'Crate', 32.04, -148.30, 13., .64, y)
    actor = q.PUMPKIN_CRATE
    mid_z = (fruit['min'][2] + fruit['max'][2]) / 2
    at = [fruit['min'][0] - .18, ground + .75, mid_z]
    record = place(dynamic, actor, q.TAG + '/FruitDeliveryCheck', at,
                   [0., -math.pi / 2, 0.], [1.] * 3, used, srts, api)
    instance = dynamic['Actors'][-1]
    instance['Name'] = actor
    instance['Presence'] = pedestal_quest.presence(q.PUMPKIN_WINDOW)
    result[actor] = dict(record, room='Exterior delivery nook beside Talon', actor=actor,
                         support=dressing['FruitDelivery']['hash'])
    result['dressing'] = dressing
    # Face the courtyard (+Z) with the tail tucked into the rock behind her.
    source, donor, marker, idle = DONORS['Mare']
    mare = place(dynamic, q.actor('Mare'), q.TAG + '/DeliveryMare', [28.58, y, -147.97],
                 [0.] * 3, [1.] * 3, used, srts, api)
    dynamic['Actors'][-1].update(Name='Mare', Presence=pedestal_quest.presence(q.DAY_ONE_DELIVERIES))
    result['mare'] = dict(mare, actor=q.actor('Mare'), source_actor=donor, source_scene=source,
                          source_hash=marker, idle=idle, shape=CIVILIAN_BODIES['Mare'][0])
    # The west jump-off square is the raised Gossip Stone platform. Span
    # both lips and overlap the outer wall and the north approach. The
    # crawl hole by Talon's deliveries is a separate escape on the east.
    exits = {
        'CornerTerrace': ((-29.50, -16.20), (-103.35, -89.05), 135.0, 23.0),
        'CrawlHole': ((17.10, 23.45), (-141.65, -139.55), 132.0, 17.0),
        'HedgeStairs': ((-5.0, 3.4), (-104.60, -103.52), 130.0, 16.0),
        'MarketPassage': ((2.5, 24.0), (-16.45, -15.25), 122.0, 22.0),
    }
    locks = {}
    for key, (bx, bz, top, height) in exits.items():
        locks[key] = slab(static, 'QuestExterior/' + key, bx, bz, top, used, srts, api, thickness=height)
        static['Actors'][-1]['Presence'] = pedestal_quest.presence(q.QUEST_GROUNDS)
    result['confinement'] = locks
    pos, rot = [fruit['min'][0] - .98, ground + .030, mid_z], [0., math.pi / 2, 0.]
    template, = (a for a in dynamic['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == 'EntrancePos')
    marker = place_start(starts[STOCK], RETURN_MARK, RETURN_MARK, static, dynamic, pos, rot, api,
                         template=template)
    result[RETURN_MARK] = dict(start=RETURN_MARK, hash=marker, position=pos, rotation=rot)
    for dest, old, layer in ((path, maps[path], dynamic), (static_path, static_raw, static)):
        binary = api.byml.dumps(layer)
        resource.need(dest, resource.get(dest) + max(0, len(binary) - len(old)) + 8192)
        maps[dest] = binary
    return result
