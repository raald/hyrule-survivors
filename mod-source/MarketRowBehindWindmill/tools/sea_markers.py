"""Private Farore’s Wind lights for the Lantern Run and the six sages."""
from struct import pack, pack_into, unpack_from
from zlib import crc32

from combat_xlink import BankEdit
from garden_organ import append_user

ORB_SCALE = 2.0
SOURCE = 'FaroreWindWarpPoint'
CUE = b'Farore_WarpMarker'
RUNTIME = 'Ply_Magic_FaroreWind_Marker_02'
# Use the same ActorOnly locator as the collectible lights. A ConstPassive
# scenery proxy can be drawn without creating the effect's runtime actor.
LOCATOR = 'EftLoc_FinalBattleField_ZeldaMagic_00'
BANK = 'ELink2/elink2.Product.110.belnk.zs'
INFO = 'Effect/EffectFileInfo.Product.110.Nin_Ounce_NVN2.byml.zs'
PARTICLES = 'Effect/{}.Nin_Ounce_NVN2.vsetb.byml.zs'
ACTORS = {hue: 'EftLoc_SeaMark_' + hue for hue in ('Pink', 'Aqua', 'Gold')}


def runtime(hue):
    return RUNTIME.replace('_Marker_', '_Mk' + hue + '_')


def tinted_particles(source, hue, rgb, *, actor=None):
    """Edit just the looping set's five RGB vectors in the aligned VFX3 blob."""
    actor = actor or ACTORS[hue]
    if len(actor) != len(SOURCE) or len(runtime(hue)) != len(RUNTIME):
        raise ValueError('Marker resource names must fit their original string slots')
    # The BYML contains an aligned PtclBin (0xa2). Preserve its offsets,
    # texture GUIDs, animation channels, meshes and native renderer settings.
    data = bytearray(source)
    blob = data.index(b'BFFH')
    name = data.index(RUNTIME.encode() + b'\0', blob)
    ref = data.index(pack('<Q', name - blob), blob)
    emitters, count = unpack_from('<QI', data, ref + 8)
    expected = {'bg_smoke_Copy1': (.4, 1., .1), 'scale': (.4, 1., .1), 'Infinity': (.4, 1., .1),
                'glow': (1., 2., .6), 'pl_B': (.4, 1., .2)}
    if count != len(expected):
        raise ValueError('Unexpected number of Farore bookmark emitters')
    for offset in unpack_from('<5Q', data, blob + emitters):
        label, fields, size = unpack_from('<QQI', data, blob + offset)
        start = blob + label
        original = expected.pop(data[start:data.index(0, start)].decode())
        # 0xc0d marks the vector property. The glow uses twice the
        # brightness of the smoke, mesh and light, including after tinting.
        signature = pack('<I3f', 0xc0d, *original)
        start = blob + fields
        end = start + size * 24
        if data.count(signature, start, end) != 1:
            raise ValueError('Missing or ambiguous Farore marker colour')
        pack_into('<3f', data, data.index(signature, start, end) + 4, *(v * max(original) for v in rgb))

    # Keep the BYML set table and the binary's string pool in agreement.
    # No name collides with another hue or with the player's actual warp.
    for old, new in ((SOURCE, actor), ('_Marker_', '_Mk' + hue + '_')):
        if data.count(old.encode()) != (2 if old == SOURCE else 6):
            raise ValueError(f'Unexpected marker resource layout for {old}')
        data = data.replace(old.encode(), new.encode())
    return bytes(data)


def marker_user(stock, hue, rgb, *, actor=None):
    actor = actor or ACTORS[hue]
    bank = BankEdit(stock, SOURCE, 36)
    # Retain only the Always trigger for the persistent marker. Neither
    # the Set nor the Arrive cue is needed for a purely decorative light.
    if (bank.keys[0] != CUE or bank.prefix_count or bank.table_end != bank.user_triggers
            or unpack_from('<7I', stock, bank.start + 16) != (0, 0, 0, 0, 0, 0, 1)
            or unpack_from('<Q', stock, bank.user_triggers + 8)[0] != 0):
        raise ValueError('Unexpected Farore marker trigger layout')
    call = bank.records[0]
    params = bank.params(call)
    if bank.string(bank.names + (params[b'RuntimeAssetName'] & 0xffffff)) != RUNTIME.encode():
        raise ValueError('Unexpected Farore marker runtime key')
    params[b'RuntimeAssetName'] = 0x01000000 | bank.name(runtime(hue))
    # Modulate the final emitter too. The unmodulated smoke and
    # highlights washed out the particle tint in bright daylight.
    for field, channel in zip((b'Red', b'Green', b'Blue'), rgb, strict=True):
        params[field] = bank.direct(.74 * channel)
    params[b'Alpha'] = bank.direct(.85)
    # Set the size on the effect call itself. Actor scale alone need
    # not propagate to the persistent emitter.
    params[b'Scale'] = bank.direct(ORB_SCALE)
    _, ref = bank.add_asset(params)
    pack_into('<I', call, 20, crc32(actor.encode() + b'/' + CUE))
    pack_into('<Q', call, 32, ref)
    clone = bytearray(stock[bank.start:bank.prefix])
    pack_into('<2I', clone, 8, 1, 1)
    clone.extend(bytes(4))  # Single sorted index 0 and alignment.
    clone.extend(call)
    pack_into('<Q', clone, 48, len(clone))
    clone.extend(stock[bank.user_triggers:bank.end])
    return append_user(stock, actor, clone, bank.new_assets, bank.new_direct, bank.extra_params, bank.extra_assets,
                       new_names=bank.new_names)


def add_locator(actor, maps, tables, resource, raw, api, *, radii=None):
    """Use an active, soundless effect actor without the donor's physics."""
    byml, fmt = api.byml, api.fmt
    donor = api.zstool.Sarc(raw(f'Pack/Actor/{LOCATOR}.pack.zs'))
    locator = byml.loads(donor.read(fmt.actor_path(LOCATOR)))
    components = dict(locator['Components'])
    del components['SLinkRef']
    model, = (row for row in tables[fmt.ACTORINFO] if row['__RowId'] == LOCATOR)
    model = dict(model)
    del model['SLinkUserName']
    if radii:
        model.update(CalcRadius=radii['calc'], DisplayRadius=radii['display'], LoadRadius=radii['load'])
    link = f'Component/ELink/{actor}.engine__component__ELinkParam.bgyml'
    files = {fmt.actor_path(actor): byml.dumps(dict(locator, Components=dict(components, ELinkRef='?' + link))),
             link: byml.dumps({'UserName': actor})}
    path = f'Pack/Actor/{actor}.pack.zs'
    maps[path] = api.zsmod.sarc_pack(files)
    for name, data in files.items():
        resource.need(name, len(data) + 8192)
    resource.need(path, len(maps[path]) + 65536)
    tables[fmt.ACTORINFO].append(dict(model, __RowId=actor, ELinkUserName=actor))
    tables[fmt.GAMEACTORINFO].append({'__RowId': actor})


def install(config, maps, tables, resource, raw, api, *, actors=ACTORS, radii=None):
    byml = api.byml
    # The seal adds its own tints after the carpet markers are registered.
    info = byml.loads(maps[INFO] if INFO in maps else raw(INFO))
    bank = maps[BANK] if BANK in maps else raw(BANK)
    source_path = PARTICLES.format(SOURCE)
    particles = raw(source_path)
    if info['BinaryDict'][SOURCE] != SOURCE or SOURCE not in info['EsetbList'] or set(config) != set(actors):
        raise ValueError('Unexpected Farore marker configuration')
    variants = []
    for hue, actor in actors.items():
        if actor in info['BinaryDict']:
            raise ValueError(f'Duplicate marker resource {actor}')
        rgb = config[hue]
        bank = marker_user(bank, hue, rgb, actor=actor)
        # Match the native one-user / one-file convention. The former
        # hall experiment only aliased a new user to the original file.
        info['BinaryDict'][actor] = actor
        info['EsetbList'].append(actor)
        path = PARTICLES.format(actor)
        maps[path] = tinted_particles(particles, hue, rgb, actor=actor)
        resource.need(path, max(resource.get(source_path), len(maps[path])) + 65536)

        add_locator(actor, maps, tables, resource, raw, api, radii=radii)
        variants.append(dict(actor=actor, effect=SOURCE, source_actor=LOCATOR,
                             source_scene='Banc/GanonCastle/FinalBattleField_Static.bcett.byml.zs',
                             source_hash=18414257531123946238, collision_shape=None,
                             hue=hue, rgb=rgb, scale=ORB_SCALE))
    for path, data in ((BANK, bank), (INFO, byml.dumps(info))):
        previous = maps[path] if path in maps else raw(path)
        resource.need(path, max(resource.get(path) - len(previous), 0) + len(data) + 65536)
        maps[path] = data
    return variants
