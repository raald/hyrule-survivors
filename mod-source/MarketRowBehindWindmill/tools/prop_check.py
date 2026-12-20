"""Distance-limited Check interactions for solid props."""
import character_talk as talk
import fairy_waystone


def bind_check(name, original, radius, resource, raw, api, *, hide_when=None):
    """Give a solid prop a distance-limited Check without changing its body."""
    byml, fmt = api.byml, api.fmt
    pack_path = f'Pack/Actor/{name}.pack.zs'
    pack = api.zstool.Sarc(original)
    files = {path: pack.read(path) for path in pack.names()}
    actor_path = fmt.actor_path(name)
    actor = byml.loads(files[actor_path])
    client_path = f'Attention/ClientParam/{name}_Check.game__attention__ClientParam.bgyml'
    talk.bind_actor(name, files, actor, resource, raw, api, check=True)
    stock_client = files[client_path]
    client = byml.loads(stock_client)
    for probe in client['CheckList']:
        fan = probe['CheckTypeAreaFan']
        fan['AttentionFanRadius'] = min(fan['AttentionFanRadius'], radius)
    files[client_path] = byml.dumps(client)
    resource.need(client_path, resource.get(client_path) + len(files[client_path]) - len(stock_client))
    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    prompt = (talk.ASSETS / f'{name}.root.ainb').read_bytes()
    binary = fairy_waystone.near_check_root(prompt, common, radius, hide_when=hide_when,
                                           rearm_on_exit=hide_when is not None)
    fairy_waystone.bind_root(name, files, actor['Components'], resource, api, binary=binary)
    files[actor_path] = byml.dumps(actor)
    resource.need(actor_path, len(files[actor_path]) + 8192)
    binary = api.zsmod.sarc_pack(files, like=original)
    resource.need(pack_path, len(binary) + 65536)
    shape = byml.loads(files[api.paths(name)['shape']])['AutoCalc']
    return binary, shape
