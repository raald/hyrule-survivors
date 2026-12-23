"""Experimental split build using one fitted model per adult traveler."""

import struct

from longshot_sources import BfresProject, Fres, actor_path, animation, fmt, members
from bfres import MATERIAL_SIZE
import sheik_textures as cloth


def model_path(actor):
    return f'Model/{actor}.{actor}.bfres.zs'


def color_project(source, project, clips):
    """Emit one constant texture-pattern animation per outfit. No geometry or motion data."""
    out = BfresProject(source)
    headers = out.append(bytes(0x70 * len(clips)))
    out.point(0x68, headers)
    out.point(0x70, out.dictionary(list(clips)))
    struct.pack_into('<H', out.data, 0xE4, len(clips))
    for index, (clip, bindings) in enumerate(clips.items()):
        h = headers + index * 0x70
        out.data[h:h+4] = b'FMAA'
        out.string(h + 8, clip)
        out.string(h + 16, '')
        textures = sorted(set(bindings.values()))
        count, total = len(bindings), len(textures)
        out.point(h + 0x20, out.append(b'\xff\xff' * count))
        tracks = out.append(bytes(64 * count))
        out.point(h + 0x28, tracks)
        out.point(h + 0x30, out.append(bytes(8 * total)))
        names = out.append(bytes(8 * total))
        out.point(h + 0x38, names)
        out.point(h + 0x50, out.append(b'\xff' * (8 * total)))
        # One frame, one pattern per material, no curves, shader or visibility tracks.
        struct.pack_into('<II8H', out.data, h + 0x58, 1, 0, 0, count, 0, 0, count, 0, total, 0)
        for i, texture in enumerate(textures):
            out.string(names + i * 8, texture)
        for i, (material, texture) in enumerate(sorted(bindings.items())):
            t = tracks + i * 64
            out.string(t, material)
            # PatternAnimInfo refers to a local constant instead of a curve.
            pattern = out.append(struct.pack('<QhHB3x', 0, -1, 0, 255))
            out.point(t + 0x10, pattern)
            out.string(pattern, '_a0')
            out.point(t + 0x20, out.append(struct.pack('<II', 0, textures.index(texture))))
            struct.pack_into('<5h4H', out.data, t + 40, -1, i, -1, -1, -1, 0, 1, 1, 0)
    return out.finish(project + '.anim')


def bindings_for(normal, variant, name, materials):
    """Fail closed if a subsequent outfit revision needs its own mesh or albedo slot."""
    for section in (1, 2):
        def buffer(f):
            s = f.sections[section]
            return f.data[s['pos']:s['pos'] + s['size']]
        if buffer(normal) != buffer(variant):
            raise ValueError(f'Cannot share different geometry for {name}.')
    bindings = {}
    for part, targets in materials.items():
        for material in targets:
            for f, outfit in ((normal, None), (variant, name)):
                model = f.model()
                pos = f.u64(model.off + 0x38) + model.material_names.index(material) * MATERIAL_SIZE
                if f.string(f.u64(f.u64(pos + 0x20))) != cloth.albedo(part, outfit):
                    raise ValueError(f'Unexpected albedo for {name} / {material}.')
            bindings[material] = cloth.albedo(part, name)
    return bindings


def bind_actor(sources, budget, row, base, project, clip):
    actor = row['__RowId']
    path = actor_path(actor)
    raw = sources.raw(sources.file(path))
    files = members(raw)
    root = fmt.actor_path(actor)
    obj = fmt.byml.loads(files[root])
    refs = obj['Components']
    model_path = refs['ModelInfoRef'].removeprefix('?')
    model = fmt.byml.loads(files[model_path])
    anim = fmt.byml.loads(files[refs['AnimationRef'].removeprefix('?')])
    resources = anim['AnimationResources']
    if (model.get('FmdbName') != actor or model.get('ModelProjectName') != actor or
            row['AnimationResources'] != resources or 'ModelVariationAnims' in model):
        raise ValueError(f'Unexpected outfit settings for {actor}.')
    # Never edit Upper_Common. Link, other tunics and the normal form share it.
    private = f'Component/AnimationParam/{actor}.engine__component__AnimationParam.bgyml'
    refs['AnimationRef'] = '?' + private
    resources.append({'ModelProjectName': project})
    model.update(FmdbName=base, ModelProjectName=base,
                 ModelVariationAnims=[{'Fmab': f'Work/Model/Armor/{project}/output/{clip}.fmab'}])
    row.update(FmdbName=base, ModelProjectName=base, AnimationResources=resources, ModelVariationFmabName=clip)
    for member, value in ((root, obj), (model_path, model), (private, anim)):
        files[member] = fmt.byml.dumps(value)
        budget.need(member, len(files[member]) + 8192)
    packed = fmt.zsmod.sarc_pack(files, like=raw)
    budget.need(path, len(packed) + 65536)
    sources.put(path, packed)


def share(sources, aliases):
    """Modify only the scratch overlay. Keep all seven equipment IDs and eight albedos."""
    def read(name):
        return sources.raw(sources.file(name))

    original = read(fmt.ACTORINFO)
    table = fmt.byml.loads(original)
    rows = {r['__RowId']: r for r in table}
    budget = fmt.ResourceTable(read(fmt.RESTBL))
    template = animation('Enemy_Guay_Animation')
    source = Fres(sources.raw(sources.romfs / sources.original(template)))
    sheik = {part: ('Mt_' + part,) for part in cloth.PALETTE}
    for base, variants, materials in ((cloth.suit.NAME, cloth.VARIANTS, sheik),
                                      (cloth.suit.DUEL_NAME, cloth.DRESSES, cloth.DRESS_MATERIALS)):
        normal = Fres(read(model_path(base)))
        project = base + '_Animation'
        clips = {}
        for actor in variants:
            path = model_path(actor)
            if path not in sources.aliases or any(cloth.texture_path(part, actor) not in sources.aliases
                                                  for part in materials):
                raise ValueError(f'Shared outfits require the full texture build for {actor}.')
            clip = actor + '_Color'
            clips[clip] = bindings_for(normal, Fres(read(path)), actor, materials)
            bind_actor(sources, budget, rows[actor], base, project, clip)
            del sources.aliases[path], aliases[path]
        name = animation(project)
        data = color_project(source, project, clips)
        sources.put(name, data)
        sources.use(name, template)
        aliases[name] = template
        budget.need(name, len(data) + 65536)
    updated = fmt.byml.dumps(table)
    budget.need(fmt.ACTORINFO, budget.get(fmt.ACTORINFO) + len(updated) - len(original))
    sources.put(fmt.ACTORINFO, updated)
    sources.put(fmt.RESTBL, budget.dumps())
