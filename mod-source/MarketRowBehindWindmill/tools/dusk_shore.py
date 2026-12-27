"""Dusk Island's positional wind, surf and burning braziers."""
import character_talk as talk
import garden_organ
import island_boat
import mountain_trails as trails

TORCH = 'DuskIsland_Brazier'
FOAM = 'DuskIsland_Breaker'
WIND = 'SoundLocator_HighPlaceWind'
WASH = 'SoundLocator_ZoraRiverWaterSplash'


def soundscape(data):
    """Use a private environmental mixer for the fire and both skiff speeds."""
    from combat_xlink import BankEdit

    data = garden_organ.with_cue_gains(data, trails.TORCH, TORCH,
                                      {'Chemical_Fire': 1.65, 'Chemical_FireStart': 1.3})
    bank = BankEdit(data, TORCH, 34)
    # Copy the four surface leaves, including their native pitch variation
    # and cruise/dash gains. The player has dozens of unrelated action
    # triggers. Only these manual calls belong to the shoreline.
    env = bank.params(bank.records[bank.keys.index(b'Chemical_Fire')])[b'GroupName']
    for speed in (island_boat.CRUISE_CUE, island_boat.FAST_CUE):
        for take in ('00', '01'):
            cue = f'{speed}_{take}'
            sample = bank.native_call('Player_Adult', cue)
            params = bank.params(sample)
            params[b'GroupName'] = env
            asset, ref = bank.add_asset(params)
            bank.add_call(sample, cue, asset=asset, ref=ref)
    return bank.build()


def compile_breaker(romfs, destination):
    """Vary the timing and strength of each incoming set along the coast."""
    from light_temple_echo import actor_graph
    import build_row as api

    archive = romfs/'Pack/AI.Global.Product.111.pack.zs'
    data, _ = api.zsmod.unzs(archive.read_bytes(), api.zsmod.dicts_by_id(romfs/'Pack/ZsDic.pack.zs'))
    graph = actor_graph(FOAM, api.zstool.Sarc(data))

    def vary(*actions):
        node = graph.add('Element_RandomSelector', children=[n['Node Index'] for n in actions],
                         props={'Int': [talk.prop('JudgeTiming', 0), talk.prop('NumHistory', 0),
                                        talk.prop('NumSharedHistory', 0)],
                                'Bool': [talk.prop('ChildFrameSync', False),
                                         talk.prop('IsNoSelectWhenChildBusy', True)]})
        for branch in node['Plugs']['Child']:
            branch['Weight'] = 1.
        return node

    def splash(speed):
        calls = []
        for take in ('00', '01'):
            call = graph.native('Common.event.root', 'OneShotXLinkSearchAndEmit',
                                ELinkCall=False, SLinkCall=True, XLinkKeyName=f'{speed}_{take}')
            call['Parameters']['Outputs']['Pointer'][0]['Is Output'] = False
            calls.append(call)
        return vary(*calls)

    # A quiet lead, breaking crest, then backwash. Independent pauses keep
    # the nearby headlands out of phase, including on the arrival frame.
    wait = graph.wait_frames
    soft, loud = island_boat.CRUISE_CUE, island_boat.FAST_CUE
    tide = graph.sequence(vary(wait(27), wait(49), wait(77), wait(106)),
                          splash(soft), wait(14), splash(loud), wait(20),
                          vary(splash(soft), graph.sequence(splash(loud), wait(17), splash(soft))),
                          loop=True)
    graph.root(tide)
    (destination / f'{FOAM}.root.ainb').write_bytes(graph.binary())


def install(maps, tables, resource, raw, api):
    from encounters import clone_pack
    from light_temple_finale import write_actor
    from sea_markers import LOCATOR

    original = maps[garden_organ.BANK]
    maps[garden_organ.BANK] = bank = soundscape(original)
    resource.need(garden_organ.BANK, len(bank) + max(resource.get(garden_organ.BANK)-len(original), 65536))

    def edit(source, components, param, private):
        link = components['SLinkRef'][1:]
        components['SLinkRef'] = '?' + param(link, lambda p: p.update(UserName=TORCH))

    path, maps_data = clone_pack(trails.TORCH, resource, tables, raw, api, edit, name=TORCH)
    maps[path] = maps_data
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == TORCH)
    row['SLinkUserName'] = TORCH

    # As on the carpet course, let an otherwise empty actor own the audio
    # loop. It has no body, graphics, or condition tied to the player's state.
    source = api.zstool.Sarc(raw(f'Pack/Actor/{LOCATOR}.pack.zs'))
    actor = api.byml.loads(source.read(api.fmt.actor_path(LOCATOR)))
    components = actor['Components']
    del components['ELinkRef'], components['GameLifeConditionRef']
    sound = f'Component/SLink/{FOAM}.engine__component__SLinkParam.bgyml'
    components['SLinkRef'] = '?' + sound
    files = {sound: api.byml.dumps({'UserName': TORCH})}
    resource.need(sound, len(files[sound]) + 8192)
    root = (talk.ASSETS / f'{FOAM}.root.ainb').read_bytes()
    write_actor(FOAM, LOCATOR, files, actor, root, maps, tables, resource, api)
    row, = (r for r in tables[api.fmt.ACTORINFO] if r['__RowId'] == FOAM)
    row.pop('ELinkUserName', None)
    row.update(SLinkUserName=TORCH, CalcRadius=35., DisplayRadius=40., LoadRadius=65.)
    row['InstanceHeapSize'] = type(row['InstanceHeapSize'])(row['InstanceHeapSize']+131072)


def coast(put, centers, water):
    # The high pass wind includes its own irregular gusts. Meet the wind
    # boxes at the island necks, with a second layer over the lantern.
    wind, surf, wash = [], [], []
    for i, (x,z) in enumerate(centers):
        wind.append(put(WIND, f'Wind{i}', (x,water+4.,z), size=(42.,15.,35.), live=True))
        for side in (-1,1):
            surf.append(put(FOAM, f'Surf{i}/{side}', (x+side*19.,water+.16,z), live=True))
    x,z = centers[-1]
    wind.append(put(WIND, 'WindLantern', (x,water+24.,z), size=(26.,25.,26.), live=True))
    # A continuous wash at the jetty and the exposed north wall under
    # the ledge. The waterline on the flanks gets distinct sets of waves.
    for i,(x,z) in enumerate((centers[0],centers[-1])):
        z += 19. if not i else -19.
        surf.append(put(FOAM, f'Break{i}', (x,water+.16,z), live=True))
        wash.append(put(WASH, f'Wash{i}', (x,water,z), size=(9.,1.,1.), live=True))
    return dict(wind=wind, surf=surf, wash=wash)
