"""Permanent, explorable Desert Province after the last Light Arrow."""
import math
from pathlib import Path
import struct

import heroes_call
import light_temple_finale as finale
import mansion_garden_sages as garden
import nowhere_terrace as terrace
import seal_rainbow
import sea_markers

TAG = 'DesertProvince_Seal'
CAPTIVE = TAG + '_Ganondorf'
SAGES = tuple(name.replace('MansionGarden', TAG) for name in garden.ACTORS)
RADII = {'calc': 150., 'display': 300., 'load': 400.}


FLYING = TAG + '_Recoil'
FALL, FRAME = 'Down_Fall_Lp', 8.
POSE = 'AS/' + TAG + '.root.asb'
STONE = TAG + '_Stone'
DONOR = 'Npc_Gerudo_GEU_Ganondorf_Child'
MODEL = f'Model/{DONOR}.{STONE}.bfres.zs'
ALBEDO = 'Mt_Body_Stone_King_Alb'
TEXTURE = f'Tex/{ALBEDO}.bntx.zs'
VISIBILITY = f'Logic/{TAG}.logic.module.ainb'
PIECES = 71
START = [37.95, 117.43, -4.6]
LAUNCH = [39.25, 118.07, -4.]
END = [44., 117.898, -4.]
GATE_LIFT = .30
BARRIER_HEIGHT = 60.
RISE_STEPS = 96
THROW_STEPS = 18
STARS = tuple(TAG + '_Light' + str(i) for i in range(len(SAGES)))
# Four-character keys fit the native particle resource and runtime slots.
HUES = tuple(sage.removeprefix('MansionGarden_')[:4] for sage in garden.ACTORS)
LANTERNS = {hue: 'EftLoc_SealOrb_' + hue for hue in HUES}
FLANKS = tuple(hue + side for hue in HUES for side in ('Left', 'Right'))
PARK = [44., 85., -4.]
TRACKS = (3, 5, 4)  # Approach from the open side of the gates.
MOVERS = {
    TAG + '_WestWing': ([44.679432, 115.196225 + GATE_LIFT, -5.26], [.377937] * 3, -90.),
    TAG + '_EastWing': ([44.679432, 115.196225 + GATE_LIFT, -2.74], [.377937] * 3, -90.),
    TAG + '_Deck': ([42.88063, 117.883, -4.], [1.3, .035433, 1.68], 0.),
}
# Feet, initial and final camera offsets in the sage's inward-facing frame,
# chest height, field of view and frames. Hold the hand gesture across cuts.
SHOTS = dict(zip(SAGES, (
    ([62.488, 138.091, -40.595], (-2.4, .45, 3.1), (-.8, 1., 2.6), 1.28, 40., 90),
    ([84.936, 138.091, -1.713], (2.1, 3.8, 2.9), (1.5, 1.35, 2.6), 1.45, 43., 83),
    ([66.449, 138.091, 30.308], (-2.8, 1.3, 1.4), (.2, .75, 2.5), 1.18, 45., 80),
    ([21.551, 138.091, 30.308], (.75, .3, 4.7), (2., .9, 3.), 1.62, 52., 76),
    ([3.064, 138.091, -1.713], (1.8, 1.8, 1.5), (-.7, .85, 2.), .81, 41., 73),
    ([25.512, 138.091, -40.595], (-1.6, .6, 3.8), (.2, 2.25, 3.), 1.35, 46., 96),
), strict=True))


def stone_model(maps, resource, raw):
    """Private gray stone with separate values for skin, cloth, hair and metal."""
    import bfres
    import castle_cat
    import sheik_textures
    from stock_models import read_model

    try:
        stock = raw(castle_cat.STOCK_TEXTURE)
    except FileNotFoundError:
        stock = raw(castle_cat.STOCK_TEXTURE.removesuffix('.zs'))
    start, size, _, srgb = sheik_textures.payload(stock, castle_cat.ALBEDO)
    if not srgb or size % 16:
        raise ValueError('Expected an ASTC color texture')
    texture = bytearray(castle_cat.rename_albedo(stock, ALBEDO))
    texture[start:start + size] = bytes.fromhex('fcfdffffffffffffffffffffffffffff') * (size // 16)
    maps[TEXTURE] = bytes(texture)
    native = f'{DONOR}.{DONOR}.bfres'
    fres = bfres.Fres(read_model(raw, native))
    model = fres.model()
    tones = dict(Arm=.25, Body=.24, EyeShadow=.09, Eye=.47, Eyelashes=0., Face=.38, Hair=.14,
                 Hand=.38, HeadAC=.42, Mant=.12, Parts=.34, Stone=.21, Teeth=.54, Under=.17, Upper=.23)
    for index, name in enumerate(model.material_names):
        material = fres.u64(model.off + 0x38) + index * bfres.MATERIAL_SIZE
        slot = fres.u64(material + 0x20)
        current = fres.string(fres.u64(slot))
        # Eyelashes already use black and their own opacity mask.
        if name != 'Mt_Eyelashes':
            model.replace_albedo(name, current, ALBEDO)
        tint = model.shader_param_offset(name, 0xE647277D46E8C1D8, '<3f')
        struct.pack_into('<3f', fres.data, tint, *([tones[name.split('_')[1]]] * 3))
    fres.rename_model(STONE)
    maps[MODEL] = fres.build()
    for path, donor in ((MODEL, f'Model/{native}.zs'), (TEXTURE, castle_cat.STOCK_TEXTURE)):
        resource.need(path, max(resource.get(donor), len(maps[path])) + 65536)


def moving_parts(maps, tables, resource, raw, api):
    from castle_throne import GATE_DONORS
    from castle_corridors import GANON_FLOOR
    from light_temple import EVENT_NPC, SAGES as speakers

    performer = api.zstool.Sarc(raw(f'Pack/Actor/{speakers[0][1]}.pack.zs')).read(EVENT_NPC)
    # Use six independent event performers so the highlights can move
    # together, without also starting six copies of the spell sound.
    source = finale.ZELDA_MAGIC
    archive = api.zstool.Sarc(raw(f'Pack/Actor/{source}.pack.zs'))
    locator = api.byml.loads(archive.read(api.fmt.actor_path(source)))
    components = locator['Components']
    components.pop('SLinkRef')
    components.pop('GameLifeConditionRef')
    components['EventPerformerRef'] = '?' + EVENT_NPC
    elink = components['ELinkRef'].removeprefix('?')
    for name in STARS:
        finale.write_actor(name, source, {EVENT_NPC: performer, elink: archive.read(elink)},
                           locator, None, maps, tables, resource, api)
        row = tables[api.fmt.ACTORINFO][-1]
        row.pop('SLinkUserName')
        row.update(CalcRadius=RADII['calc'], DisplayRadius=RADII['display'], LoadRadius=RADII['load'],
                   InstanceHeapSize=row['InstanceHeapSize'] + 65536)
    for name, donor in zip(MOVERS, (*GATE_DONORS, GANON_FLOOR), strict=True):
        packs, _ = api.static_props.make(name, donor[0], None, tables, resource, raw, api, radii=RADII)
        path, data = next(iter(packs.items()))
        stock = api.zstool.Sarc(data)
        files = {entry: stock.read(entry) for entry in stock.names()}
        key = api.fmt.actor_path(name)
        actor = api.byml.loads(files[key])
        actor['Components']['EventPerformerRef'] = '?' + EVENT_NPC
        files[key] = api.byml.dumps(actor)
        files[EVENT_NPC] = performer
        maps[path] = api.zsmod.sarc_pack(files, like=data)
        resource.need(key, len(files[key]) + 8192)
        resource.need(path, len(maps[path]) + 65536)


def compile_visibility(romfs, destination):
    from waystone_travel import ERA

    logic = finale.MapLogic(romfs, VISIBILITY)
    # Presence keeps the original story phase. Also guard every actor
    # and physical support by age without clearing adult progress.
    _, adult = logic.gate(logic.flag(ERA))
    struck = logic.flag(heroes_call.STRUCK)
    epilogue, free_play = logic.gate(logic.flag(heroes_call.EPILOGUE))
    for flag, names in (
        (heroes_call.RISING, [f'Stone{i}' for i in range(PIECES)]),
        (heroes_call.IN_COLOR, ['Prisoner']),
        (heroes_call.INVOKING, [f'Ray{i}' for i in range(len(SAGES))]),
    ):
        pending = logic.flag(flag)
        ready = logic.gate(pending)[1]
        show, hide = logic.gate(struck, ready, adult)
        if flag != heroes_call.INVOKING:
            # Switch the entire stage under the existing credits blackout.
            # The six beams share the centre and do not need a second set.
            visible = show
            show, hide = logic.gate(visible, epilogue)
            permanent = logic.gate(visible, free_play)
            for name in names:
                logic.controller('Final' + name, *permanent)
        for name in names:
            logic.controller(name, show, hide)
    # The great emblem is also present on peaceful and child visits.
    calling = logic.flag(heroes_call.INVOKING)
    logic.controller('GreatTriforce', logic.gate(calling)[1], calling, respawn=True)
    for flag, names in (
        (heroes_call.STRUCK, (*SAGES, *FLANKS)),
        (heroes_call.RISING, MOVERS),
        (heroes_call.IN_COLOR, (FLYING, *STARS)),
        (heroes_call.EPILOGUE, (finale.ZELDA, finale.story.MAGIC_SOUND_ACTOR,
                                finale.PRELUDE_ACTOR)),
    ):
        show, hide = logic.gate(adult, struck if flag == heroes_call.STRUCK else logic.flag(flag))
        for name in names:
            logic.controller(name, show, hide)
    playing, quiet = logic.gate(adult, logic.flag(heroes_call.EPILOGUE), logic.flag(finale.CREDITS_PLAYING))
    logic.controller(finale.CREDITS_ACTOR, playing, quiet, respawn=True)
    logic.write(destination / Path(VISIBILITY).name)


def lowered(position, t):
    x, y, z = position
    return [x, y - 4.2 * (1. - t) ** 2 * (1. + 2. * t), z]


def ray_point(index, t):
    """Sample a particular ribbon from the king (0) to the sage (1)."""
    seat = SHOTS[SAGES[index]][0]
    dx, dz = seat[0] - END[0], seat[2] - END[2]
    base = END[1] + 1.72
    height = seal_rainbow.height(t, math.hypot(dx, dz), seat[1] + .85 - base)
    return [END[0] + t * dx, base + height, END[2] + t * dz]


def track(event, index, following):
    from light_temple_realm_story import shot

    x, _, z = ray_point(index, 1.)
    angle = math.atan2(x - END[0], z - END[2])
    ux, uz = math.sin(angle), math.cos(angle)
    # Begin beside the sage. Clear the rim before diving and come to
    # rest on the open side of the dais, looking along the light.
    for i in reversed(range(7)):
        t = 1. - i / 6
        x, y, z = ray_point(index, t)
        back = 4.8 - 3.7 * t
        side = 2.7 if index != 5 else -2.7
        eye = [x + back * ux + side * uz, y + 2.9 + 1.1 * t, z + back * uz - side * ux]
        following = shot(event, f'RideRay{index}Leg{i}', eye, ray_point(index, max(0., t - .13)),
                         5 if i else 0, 60., following)
    return following


# Move from the prison to the horizon, circle the pillars, then come
# back down to eye level. Each pan runs while its own card is readable.
PORTRAIT = [37.53, 118.79, -5.08]
PANELS = {
    'Mistake': ([31., 122., 4.], [34., 120., 2.], [40., 119., -4.], 47.),
    'Realm': ([38., 120., -1.], [39.5, 120.8, -5.6], [44., 119.66, -4.], 46.),
    'Cost': ([39., 119.1, -2.4], [38.9, 119.07, -2.95], [38.65, 118.84, -4.9], 36.),
    'Feast': ([37.84, 119., -3.4], [38.02, 118.93, -3.86], [36.5, 118.85, -5.3], 37.),
    'Hiding': ([25., 149., 6.], [15., 147., -2.], [-65., 132., -48.], 58.),
    'Prayers': ([13., 144., 17.], [23., 141., 19.], [39., 121., -5.], 58.),
    'Bond': ([49., 171., -17.], [38., 167., -18.], [44., 117.5, -4.], 72.),
    'Escape': ([29., 134., -28.], [34., 128., -21.], [44., 120., -4.], 50.),
    'Weakened': ([41., 121.4, -6.5], [40., 119., -4.8], [44., 119.55, -4.], 52.),
    'Victory': ([32., 119.4, -2.], [33., 119.2, -3.5], [39.6, 119., -4.5], 46.),
    'Watch': ([11., 141., -9.], [10., 140., 2.], [3.064, 139., -1.713], 53.),
    'Safety': ([24., 155., 33.], [15., 151., 25.], [44., 131., -4.], 69.),
    'Peace': ([37.55, 119.1, -1.2], [37.55, 118.96, -2.05], PORTRAIT, 45.),
    'Tomorrow': ([37.58, 118.96, -2.05], [37.49, 118.9, -2.35], PORTRAIT, 45.),
}


def epilogue(event, lines, following):
    from light_temple import wait
    from light_temple_realm_story import after, shot

    for key, card in reversed(tuple(zip(finale.ENDING, lines, strict=True))):
        opening, closing, focus, fov = PANELS[key]
        pause = {'Cost': 60, 'Safety': 180, 'Peace': 300, 'Tomorrow': 480}.get(key, 18)
        card.data.params.data['IsCloseDialog'] = True
        after(card, wait(event, 'PauseAfter' + key, pause, following))
        pan = shot(event, 'Pan' + key, closing, focus, 135, fov, card, wait_end=False)
        following = shot(event, 'Frame' + key, opening, focus, 0, fov, pan)
    return following


def sequence(event, completed):
    from light_temple import wait
    from shelter_replay import ensure_flags
    from light_temple_realm_story import bind_nearest, magic_sound, shot

    def lift(name, actor, position, yaw, following):
        bind_nearest(event, actor)
        return event.action(name, actor, 'EventTriggerWarpToTargetPosAndRot',
                            dict(Position=position, YAngle=yaw, ClothWarpMode=0), following)

    def gesture(name, actor, command, following):
        bind_nearest(event, actor)
        return event.action(name, actor, 'EventTriggerPlayAS',
                            dict(ASName=command, SlotIdx=0, IsIgnoreSame=False), following)

    # Flash directly on the third arrival. Meet the stone face first,
    # then draw back along the open side to reveal the converging bands.
    chest = ray_point(0, 0.)
    wide = shot(event, 'AboveTheKing', [24., 136., 7.], [44., 122.8, -4.], 205, 62.,
                wait(event, 'SeeTheStone', 100, completed))
    stone = heroes_call.white(event, 'RevealTheStone', 'In', wait(event, 'HoldHisFace', 42, wide))
    close = shot(event, 'TheSealedKing', [41.25, 119.86, -2.95], chest, 0, 45.,
                 wait(event, 'SettleStonePose', 36, stone))
    link = finale.warp_player(event, 'BesideZelda', [38.65, 117.38, -4.9], -100., close)
    rest = gesture('LowerHerHands', finale.ZELDA, 'Wait', link)
    freeze = ensure_flags(event, 'DrainTheColor', {heroes_call.IN_COLOR: False}, rest)
    face = heroes_call.white(event, 'BindingFlash', 'Out', freeze)
    # Reuse the moving star from each tracked ribbon. Its emitter is
    # above its origin, so anchor the glow itself to the chest. Let the
    # final pulse carry into white, then IN_COLOR removes all six stars.
    impact = chest.copy()
    impact[1] += finale.ZELDA_MAGIC_Y_OFFSET
    for index in reversed(TRACKS):
        if index != TRACKS[-1]:
            face = lift(f'ClearImpact{index}', STARS[index], PARK, 0., face)
        face = wait(event, f'HoldImpact{index}', 10, face)
        face = magic_sound(event, f'HearImpact{index}', face)
        face = lift(f'RayImpact{index}', STARS[index], impact, 0., face)
        face = track(event, index, face)

    # Six highlights set out together and follow the actual bridge curves.
    # Hold the high shot until the last highlight reaches his chest.
    crane = shot(event, 'TheSagesHold', [22., 206., 20.], [48., 133., 5.], 48, 73.,
                 wait(event, 'TakeInTheSeal', 18, face))
    for index, actor in enumerate(STARS):
        crane = lift(f'Quench{index}', actor, PARK, 0., crane)
    motion = wait(event, 'WatchTheRaysMeet', 16, crane)
    for step in reversed(range(37)):
        motion = wait(event, f'LightStep{step}', 2, motion)
        for index, actor in enumerate(STARS):
            pos = ray_point(index, 1. - step / 36)
            pos[1] += finale.ZELDA_MAGIC_Y_OFFSET
            motion = lift(f'Ray{index}Pulse{step}', actor, pos, 0., motion)
    lights = ensure_flags(event, 'SixLights', {heroes_call.INVOKING: False},
                          wait(event, 'LightTheCircle', 8, motion))
    lights = magic_sound(event, 'HearTheBinding', lights)
    following = shot(event, 'AboveTheSix', [28., 210., 14.], [48., 133., 5.], 0, 73.,
                     wait(event, 'OneBreath', 60, lights))
    for actor, (seat, opening, closing, height, fov, frames) in reversed(SHOTS.items()):
        x, y, z = seat
        yaw = math.atan2(END[0] - x, END[2] - z)
        def camera(offset):
            side, up, forward = offset
            return [x + math.cos(yaw) * side + math.sin(yaw) * forward, y + up,
                    z - math.sin(yaw) * side + math.cos(yaw) * forward]
        name = actor.split('_')[-1]
        aim = [x, y + height, z]
        motion = 'Rauru-loopC' if actor == SAGES[-1] else 'Act_Stretch_Wait'
        frames += 42
        hands = gesture('Invoke' + name, actor, motion, wait(event, 'Hold' + name, frames + 12, following))
        move = shot(event, 'Follow' + name, camera(closing), aim, frames, fov,
                    wait(event, 'Find' + name, 32, hands), wait_end=False)
        following = shot(event, 'Meet' + name, camera(opening), aim, 0, fov, move)

    # Only the moving masonry changes at impact. Recoil keeps the same
    # rig, pose and color through the individual invocation shots.
    held = shot(event, 'HeldAtTheGates', [40.7, 118.55, -2.35], [44., 119.47, -4.], 0, 52.,
                wait(event, 'SeeTheCaptive', 104, following))
    stage = ensure_flags(event, 'StrikeTheWall', {heroes_call.RISING: False}, held)
    impact = event.action('HitTheGates', 'EventCamera', 'EventTriggerRequestCameraShake',
                          dict(ApplyType=0, LoopEndCount=1, Pattern=0, IsRumbleController=True, Power=1.65), stage)
    following = magic_sound(event, 'HearTheImpact', impact)
    for i in reversed(range(1, THROW_STEPS + 1)):
        t = i / THROW_STEPS
        pos = [a + (b - a) * t ** 1.65 for a, b in zip(LAUNCH, END, strict=True)]
        pos[1] += .2 * math.sin(t * math.pi)
        following = lift(f'Throw{i}', FLYING, pos, -90., wait(event, f'Flight{i}', 1, following))
    following = finale.cast(event, 'CryOnRelease', FLYING, '', finale.story.FINAL_CRY, following)
    # The king and masonry share a clock. Cut to the side and cue
    # Zelda's thrust during the last part of the push, never parking
    # him in midair between the rise and the original 18-frame throw.
    for i in reversed(range(1, RISE_STEPS + 1)):
        t = i / RISE_STEPS
        following = wait(event, f'Rise{i}', 3, following)
        pos = [a + (b - a) * t for a, b in zip(START, LAUNCH, strict=True)]
        following = lift(f'Push{i}', FLYING, pos, -90., following)
        for part, (pos, _, yaw) in MOVERS.items():
            following = lift(f'Lift{part.split("_")[-1]}{i}', part, lowered(pos, t), yaw, following)
        if i == RISE_STEPS - 14:
            following = gesture('DirectTheKing', finale.ZELDA, 'Act_Magic_St', following)
        if i == RISE_STEPS - 24:
            following = shot(event, 'AgainstTheGates', [39.1, 119.56, 4.4], [40.6, 118.98, -4.35],
                             0, 57., following)
    rising = shot(event, 'RiseWithTheThrone', [34.5, 119.64, 2.4], [40.2, 119.16, -4.55],
                  (RISE_STEPS - 25) * 3, 54., following, wait_end=False)
    cast = gesture('RaiseTheThrone', finale.ZELDA, 'Act_Magic_St', magic_sound(event, 'HearTheThrone', rising))
    reveal = heroes_call.white(event, 'RevealTheSeal', 'In', cast)
    # Frame only Zelda until her gesture sets him in motion.
    return shot(event, 'FindZelda', [37.46, 118.89, -3.48], [36.5, 118.76, -5.3], 0, 44.,
                wait(event, 'SettleBehindWhite', 48, reveal))


def masonry(dais):
    """Reuse the actual throne platform, stairs and two fixed gate leaves."""
    def block(part):
        yield part['support']
        yield from part['faces']
        yield from part['tops']

    yield from block(dais['platform'])
    for step in dais['steps']:
        yield from block(step)
    for side in dais['side_walls'].values():
        yield from block(side['wall'])
        yield from block(side['cap'])
    for gate in dais['backdrop']:
        yield gate
        yield gate['collision']


def permanent_throne(stone, captive, spawn, api):
    """Face the paired gates on the one wall reached by the sand crest."""
    # The wall's outward normal is local -X. The captive faces local +Z.
    facing = terrace.EAST - math.pi / 2
    delta = facing - captive['rotation'][1]
    pivot = captive['position']
    pieces = []
    for i, part in enumerate(stone):
        source = dict(Translate=part['position'], Rotate=part['rotation'])
        position, rotation = api.transformed(source, pivot, pivot, delta)
        name = f'FinalStone{i}'
        copy = spawn(part['actor'], name, position, rotation, part['scale'], control=name)
        pieces.append(dict(copy, source_hash=part['source_hash']))
    prisoner = spawn(CAPTIVE, 'FinalPrisoner', pivot, [0., facing, 0.], control='FinalPrisoner')
    return dict(captive=prisoner, masonry=pieces)


def performers(maps, tables, resource, raw, api):
    from ainb import AINB
    import character_idle
    from lake_talk import make_speaker
    import light_temple_phantom as phantom

    # Pin a single recoil frame in the same rig on both sides of the impact.
    native = f'AS/{phantom.SOURCE}.root.asb'
    clip = character_idle.direct_clip(raw(native + '.zs'), 'Wait', 109, 'Wait', replacement=FALL)
    maps[POSE + '.zs'] = character_idle.hold_wait_frame(clip, FRAME)
    resource.need(POSE, max(resource.get(native), len(clip)) + 8192)
    animation = [{'ModelProjectName': phantom.SOURCE + '_Animation'}]
    stone_model(maps, resource, raw)
    phantom.prepare_pose_actor(CAPTIVE, POSE, animation, 0., maps, tables, resource, raw, api,
                               collision_bounds={'min': [-.9, 0., -.48], 'max': [.9, BARRIER_HEIGHT, .48]},
                               model_name=STONE, radii=RADII)
    phantom.prepare_pose_actor(FLYING, POSE, animation, 0., maps, tables, resource, raw, api,
                               voiced=True, radii=RADII)
    moving_parts(maps, tables, resource, raw, api)
    for actor, original, (model, _, idle) in zip(SAGES, garden.ACTORS, garden.STOCK_ACTORS, strict=True):
        command = garden.idle_command(original, idle)
        graph = garden.spirit_graph(actor, command, interactive=False)
        root = f'AI/{actor}.root.ainb'
        compiled = {root: AINB.from_dict(graph).to_binary()}
        animation = (garden.RAURU_AS, garden.RAURU_PROJECT) if command == garden.RAURU_IDLE else None
        maps.update(make_speaker(actor, model, None, command, compiled, tables, resource, raw, api,
                                 passive=True, animation_override=animation))


def add(lake, shared, resource, raw, scene_path, api):
    from farore_well import identity, place_start, START_POSITIONS
    from flooded_wasteland import NOWHERE, DUNE_START
    from fortress_visit import work_path
    from lake_details import place
    from pedestal_quest import presence

    maps, report = lake['maps'], lake['report']
    province = report['nowhere']
    castle = report['inside_hyrule_castle']
    tables = {path: api.byml.loads(shared[path]) for path in (api.fmt.ACTORINFO, api.fmt.GAMEACTORINFO)}
    performers(maps, tables, resource, raw, api)
    paths = [scene_path(NOWHERE, layer) for layer in ('Static', 'Dynamic')]
    static, dynamic = [api.byml.loads(maps[path]) for path in paths]
    used, srts = identity((static, dynamic))

    crest, = (a for a in static['Actors'] if a['Gyaml'] == terrace.CREST)
    static['Actors'].remove(crest)
    crest['Presence'] = presence(heroes_call.INVOKING, negated=True)
    dynamic['Actors'].append(crest)
    references = [dict(Id='GreatTriforce', Path='GreatTriforce', Reference=crest['Hash'])]

    def spawn(actor, name, position, rotation, scale=(1., 1., 1.), *, flag=heroes_call.STRUCK, hidden_during=None, control=None):
        placed = place(dynamic, actor, TAG + '/' + name, position, rotation, list(scale), used, srts, api)
        # Block eager creation at the placement as well as in the logic
        # graph. A bridge locator starts its Always effect on creation.
        dynamic['Actors'][-1]['Presence'] = presence(hidden_during, negated=True) if hidden_during else presence(flag)
        binding = control or actor
        references.append(dict(Id=binding, Path=binding, Reference=api.byml.U64(placed['hash'])))
        return dict(placed, actor=actor)

    layout = heroes_call.battle_layout()
    cx, cz = province['triforce']['centroid_xz']
    if [cx, cz] != layout['portal_xz']:
        raise ValueError('The captive must replace the smaller Triforce')
    plan = castle['corridors']
    dais = plan['furniture']['rooms']['throne_dais']
    platform = dais['platform']['support']['bounds']
    gate_x = min(g['bounds']['min'][0] for g in dais['backdrop'])
    # Gates face west. Pin the hip mark to the old target, leaving room
    # for the back of the cape between him and the masonry.
    delta = [cx + .57 - gate_x, layout['floor_y'] - plan['origin'][1],
             cz - (platform['min'][2] + platform['max'][2]) / 2]
    stone = []
    gates = {part['hash'] for gate in dais['backdrop'] for part in (gate, gate['collision'])}
    for index, part in enumerate(masonry(dais)):
        position = [a + b for a, b in zip(part['position'], delta, strict=True)]
        if part['hash'] in gates:
            position[1] += GATE_LIFT
        copy = spawn(part['actor'], str(part['hash']), position, part['rotation'], part['scale'],
                     hidden_during=heroes_call.RISING, control=f'Stone{index}')
        stone.append(dict(copy, source_hash=part['hash']))

    feet = [cx, dais['deck_y'] + delta[1] + .015, cz]
    turn = [0., -math.pi / 2, 0.]
    captive = spawn(CAPTIVE, 'Captive', feet, turn, hidden_during=heroes_call.IN_COLOR, control='Prisoner')
    # The moving stage has no collision. Swap to the walkable steps, walls
    # and identical-size deck at impact. Check the authored camera marks.
    if len(stone) != PIECES or math.dist(feet, END) > .005:
        raise ValueError('Recheck the throne motion against the castle dais')
    for actor, part in zip(tuple(MOVERS)[:2], stone[-4::2], strict=True):
        if math.dist(part['position'], MOVERS[actor][0]) > .005:
            raise ValueError('Gate no longer matches the rising stage')
    for actor, (pos, scale, yaw) in MOVERS.items():
        spawn(actor, actor, lowered(pos, 0.), [0., math.radians(yaw), 0.], scale, flag=heroes_call.RISING)
    spawn(FLYING, 'Recoil', START, turn, flag=heroes_call.IN_COLOR)
    for star in STARS:
        spawn(star, star, PARK, [0.] * 3, [.75] * 3, flag=heroes_call.IN_COLOR)
    spawn(finale.ZELDA, 'Caster', [36.5, layout['floor_y'] + .035, -5.3], [0., 1.32, 0.],
          flag=heroes_call.EPILOGUE)
    spawn(finale.story.MAGIC_SOUND_ACTOR, 'Chime', feet, turn, flag=heroes_call.EPILOGUE)
    spawn(finale.CREDITS_ACTOR, 'Credits', PORTRAIT, turn, flag=heroes_call.EPILOGUE)
    spawn(finale.PRELUDE_ACTOR, 'Prelude', PORTRAIT, turn, flag=heroes_call.EPILOGUE)
    chest = [cx, feet[1] + 1.72, cz]
    rings = province['roof']['rings']
    pillars = [a for a in rings['sections'] if a['actor'] == terrace.TOWER and a['ring'] == 'inner']
    # Five pillars between each pair of portals. Use the two outer
    # caps of each arc to give the six rays nearly equal spacing.
    outer = [a for a in rings['sections'] if a['actor'] == terrace.TOWER and a['ring'] == 'outer']
    if len(pillars) != 15 or len(outer) != 18:
        raise ValueError('Expected three arcs of five inner and six outer columns')
    from mansion_garden import SAGE_COLORS
    colors = {hue: SAGE_COLORS[sage.removeprefix('MansionGarden_')]
              for hue, sage in zip(HUES, garden.ACTORS, strict=True)}
    lanterns = sea_markers.install(colors, maps, tables, resource, raw, api, actors=LANTERNS, radii=RADII)
    chosen = [p for i, p in enumerate(pillars) if i % 5 in (0, 4)]
    model, = (m for m in tables[api.fmt.ACTORINFO] if m['__RowId'] == terrace.TOWER)

    def cap(post, up):
        bounds = api.market_groups.bounds(model, post['rotation'], post['scale'], post['position'], api)
        x, z = [(bounds['min'][i] + bounds['max'][i]) / 2 for i in (0, 2)]
        return [x, bounds['max'][1] + up, z]

    bindings = []
    for actor, sage, hue, post in zip(SAGES, garden.ACTORS, HUES, chosen, strict=True):
        seat = cap(post, .035)
        x, _, z = seat
        facing = [0., math.atan2(cx - x, cz - z), 0.]
        spirit = spawn(actor, sage, seat, facing)
        # Native bridge geometry starts at local zero and runs down -Z.
        # Its +Z axis and the sage both face the centre.
        if math.dist(seat, SHOTS[actor][0]) > .01:
            raise ValueError('Sage is outside the camera mark: ' + actor)
        beam = spawn(seal_rainbow.ACTOR, sage + '/Light', chest, facing,
                     hidden_during=heroes_call.INVOKING, control='Ray' + str(len(bindings)))
        target = [x, seat[1] + .85, z]
        dimensions = (math.hypot(x - cx, z - cz), target[1] - chest[1])
        if not bindings:
            span, rise = dimensions
        elif math.dist((span, rise), dimensions) > .01:
            raise ValueError('The six streams must meet the same inner ring')
        # On the doorway side the next inner cap already holds a sage.
        # The outer arc starts a little closer to the arch on each side.
        sector, end = divmod(len(bindings), 2)
        sides = ((outer[sector * 6], pillars[sector * 5 + 1]) if end == 0 else
                 (pillars[sector * 5 + 3], outer[sector * 6 + 5]))
        lamps = []
        for side, column in zip(('Left', 'Right'), sides, strict=True):
            key = hue + side
            lamp = spawn(LANTERNS[hue], key, cap(column, 1.15), [0.] * 3, control=key)
            lamps.append(dict(lamp, pillar=column['hash'], side=side))
        bindings.append(dict(pillar=post['hash'], garden_actor=sage, sage=spirit, stream=beam, target=target,
                             lamps=lamps))
    effect = seal_rainbow.install(span, rise, maps, tables, resource, raw, api, RADII)

    permanent = permanent_throne(stone, captive, spawn, api)
    dynamic.setdefault('AiGroups', []).append(dict(Hash=api.windmill_elevator.fresh_id(TAG + '/Curtain', used),
                                                   Logic=work_path(VISIBILITY), References=references))
    maps[VISIBILITY] = (finale.talk.ASSETS / Path(VISIBILITY).name).read_bytes()
    resource.need(VISIBILITY, len(maps[VISIBILITY]) + 65536)

    # Keep the ordinary sand entrance and dune exit. Only the finishing
    # blow and save recovery from the former ending arrive on the roof.
    starts = api.byml.loads(shared[START_POSITIONS])
    template, = (a for a in dynamic['Actors'] if a.get('Name') == DUNE_START)
    landing = [cx - 11., layout['floor_y'] + .15, cz + 2.4]
    start = place_start(starts[NOWHERE], finale.SEAL_START, TAG + '/Arrival', static, dynamic,
                        landing, [0., finale.facing(landing, feet), 0.], api, template=template)
    for path, scene in zip(paths, (static, dynamic), strict=True):
        maps[path] = api.byml.dumps(scene)
        resource.need(path, len(maps[path]) + 65536)
    for path, data in (*tables.items(), (START_POSITIONS, starts)):
        before = shared[path]
        shared[path] = api.byml.dumps(sorted(data, key=lambda a: a['__RowId']) if isinstance(data, list) else data)
        resource.need(path, resource.get(path) + max(0, len(shared[path]) - len(before)) + 8192)
    province['seal'] = dict(flag=heroes_call.STRUCK, start=start, feet=feet, captive=captive, bindings=bindings,
                            effect=effect, lanterns=lanterns, masonry=stone, permanent=permanent,
                            source_scene=scene_path(castle['area'], 'Static'))
