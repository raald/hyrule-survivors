"""A wordless, wall-mounted toast for the Lake Hylia Hall gable."""
import harbor_signs
import skiff_model as art

ACTOR = 'LakeHyliaHousing_HallSign'
MODEL = 'LakeHyliaHall_Toast'
ATLAS = 'LakeHyliaHall_Toasting_Mugs_Plank_Alb'


def carving():
    # Pixel coordinates double as the cutting pattern. The back is flush
    # to the old mount at Z=0, with the printed face towards local +Z.
    mesh = art.Mesh()
    wood = ((390, 8), (458, 8), (458, 116), (390, 116))
    brass = ((468, 8), (484, 8), (484, 24), (468, 24))

    def point(u, v, depth):
        return ((u-192)*.006, (158-v)*.006, depth)

    widths = (54, 117, 146, 165, 181, 184, 177, 166, 146, 105, 43)
    for i, (upper, lower) in enumerate(zip(widths, widths[1:])):
        # Each pair of cuts makes one plank. A narrow bevel catches
        # the eave light around the silhouette and along the seams.
        top = 8 + 30*i
        bottom = top + 30
        first, last = i % 2 == 0, i % 2 == 1
        face_y = top + int(first), bottom - int(last)
        depth = (.124, .129, .126, .130, .125)[i//2]
        uv = [(192-lower, face_y[1]), (192+lower, face_y[1]),
              (192+upper, face_y[0]), (192-upper, face_y[0])]
        outer = [(192-lower-3, bottom), (192+lower+3, bottom),
                 (192+upper+3, top), (192-upper-3, top)]
        front = [point(u, v, depth) for u, v in uv]
        rim = [point(u, v, depth-.017) for u, v in outer]
        back = [point(u, v, 0.) for u, v in outer]
        mesh.quad(*front, None, uv=uv)
        mesh.quad(*reversed(back), None, uv=wood)
        for j in (0, 1, 2, 3):
            if (j == 0 and not last) or (j == 2 and not first):
                continue
            k = (j+1) % 4
            mesh.quad(rim[j], rim[k], front[k], front[j], None, uv=wood)
            if j in (1, 3) or (j == 0 and i == 9) or (j == 2 and i == 0):
                mesh.quad(back[j], back[k], rim[k], rim[j], None, uv=wood)
    # Faceted bronze nail heads, omitted at the most distant LOD.
    for u, v in ((80, 90), (169, 152), (86, 248)):
        for side in (-1, 1):
            x = 192 + side*u
            head = [point(x+a, v+b, .155) for a, b in ((-3, 0), (0, 3), (3, 0), (0, -3))]
            base = [point(x+a, v+b, .112) for a, b in ((-6, 0), (0, 6), (6, 0), (0, -6))]
            mesh.quad(*head, None, 1, uv=brass)
            for j in range(4):
                mesh.quad(base[j-1], base[j], head[j], head[j-1], None, 1, uv=brass)
    return mesh


def make(donor, radii, maps, tables, resource, raw, api):
    output, report = api.static_props.make(ACTOR, donor['source_actor'], None, tables, resource, raw, api,
                                           radii=radii)
    path, = output
    pack = api.zstool.Sarc(output[path])
    files = {key: pack.read(key) for key in pack.names()}
    art.bind_model(ACTOR, MODEL, carving(), maps, tables, files, resource, raw, api,
                   atlas=ATLAS, paint=lambda: harbor_signs.paint('Hall', 316))
    maps[path] = api.zsmod.sarc_pack(files, like=output[path])
    resource.need(path, len(maps[path]) + 65536)
    return dict(report, source_scene=donor['source_scene'], source_hash=donor['source_hash'], placements=[],
                model_path=art.path_for(MODEL), graphics_template=art.TEMPLATE,
                atlas=f'Tex/{ATLAS}.bntx.zs', texture_template=art.finish.TEMPLATE)
