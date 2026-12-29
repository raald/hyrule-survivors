"""Private alpine Goron and Tektite skins, with stock skeletons and animations."""
from functools import lru_cache

from castle_cat import bind_model, rename_albedo
from sheik_textures import recolor_astc

GORON = 'Npc_Goron_GON_001'
BLUE = 'Enemy_Tektite_Blue'
WHITE = 'Enemy_Tektite_White'
PALE = 'Npc_Goron_Snow'
PARTS = {GORON: ('Skin', 'Face', 'Rock'), BLUE: ('Body',)}
MODELS = {GORON: PALE, BLUE: WHITE}


def albedo(source, part, winter=False):
    if source == BLUE:
        suffix = 'Snow' if winter else 'Blue'
        return f'Mt_Body_Enemy_Tektite_{suffix}_Alb'
    tag = 'ICE' if winter else 'GON'
    return f'CmnTex_Chara_Mt_{part}_Npc_Goron_{tag}_001_Alb'


def assets(source, winter=False):
    name = MODELS[source] if winter else source
    return [f'Model/{source}.{name}.bfres.zs',
            *(f'Tex/{albedo(source, part, winter)}.bntx.zs' for part in PARTS[source])]


def palette(part):
    """Match the skin across both UV sets. Preserve creases, markings and mouth."""
    @lru_cache(maxsize=65536)
    def color(r, g, b):
        if part == 'Body':
            # Blue shell and green joints turn to ice. Keep the red sockets,
            # gold trim and the model's separate crystal and eye materials.
            amount = min(1., max(b-r, g-r)/24., (max(b, g)-20)/38.)
            light = max(b, g) / 255
            ice = 255 * (1 - (1 - light)**1.85)
            target = (.91*ice, .975*ice, ice)
        elif part == 'Rock':
            amount = .54
            target = tuple(min(255, g * c) for c in (1.86, 1.83, 1.77))
        else:
            amount = .57 * min(1., (g-b-3)/22., (g-25)/38.)
            target = tuple(min(255, r*c) for c in (1.20, 1.18, 1.11))
        original = (r, g, b)
        if amount <= 0:
            return bytes(original)
        return bytes(round(a + (c-a)*amount) for a, c in zip(original, target))
    return color


def generate(source, raw):
    import bfres

    model, *textures = assets(source)
    renamed, *outputs = assets(source, True)
    data = raw(model)
    result = {}
    for part, src, dst in zip(PARTS[source], textures, outputs):
        before, after = albedo(source, part), albedo(source, part, True)
        data = rename_albedo(data, after, before)
        (_, result[dst]), = recolor_astc(raw(src), before, [(part, after, palette(part))])
    fres = bfres.Fres(data)
    if fres.model().name != source:
        raise ValueError(f'Unexpected model in {model}')
    fres.rename_model(MODELS[source])
    result[renamed] = fres.build()
    return result


def install(maps, tables, resource, raw, api, romfs):
    import adult_world
    import encounters
    import snow_mountain as snow

    # Fork the four active enemies too. Their normal combat, graphics project
    # and shared animation bank stay intact. Keep the three-point targets in their native blue.
    def fork_model(source, components, param, private):
        components['ModelInfoRef'] = '?' + param(components['ModelInfoRef'][1:], lambda _: None)

    path, maps_data = encounters.clone_pack(BLUE, resource, tables, raw, api, fork_model, name=WHITE)
    maps[path] = maps_data
    actors = {GORON: [*snow.RESIDENTS, *snow.HOT_RESIDENTS, snow.mountain_roll.NAME, snow.bowl.HELPER, snow.bowl.CARRIER],
              BLUE: [WHITE, snow.bowl.WHITE]}
    report = {}
    for source, names in actors.items():
        donors, paths = assets(source), assets(source, True)
        if all((romfs / p).is_file() for p in donors):
            maps.update(generate(source, raw))
        else:
            # The lightweight reference excludes these models. As with other
            # authored art, use only the finished private assets in this case.
            ready = api.REPO / adult_world.SNAPSHOT_PATH / 'romfs'
            dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
            for path in paths:
                maps[path] = api.zsmod.unzs((ready / path).read_bytes(), dictionaries)[0]
        for donor, path in zip(donors, paths):
            resource.need(path, max(resource.get(donor), len(maps[path])) + 8192)
        for actor in names:
            bind_model(actor, MODELS[source], maps, tables, resource, api, project=source, source=source)
        report[source] = dict(actors=names, donors=donors, files=paths)
    return report
