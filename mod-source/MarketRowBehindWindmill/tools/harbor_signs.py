"""Painted planks on the islet hut's posts, with the pond sign's Check and collision."""
import math
from pathlib import Path
import zlib

import hike_finish
import skiff_model as art
import weathered_stone

SOURCE = 'Obj_LakeHrl_SignBoard_A_01'
SCENE = 'Banc/HyruleField/HyruleField_Adult_Dynamic.bcett.byml.zs'
PLACEMENT = 1421777352075326477
RENTAL, FLIGHT = 'Harbor_RentalBoard', 'Harbor_CucciBoard'
ATLAS = 'Harbor_Weathered_Wooden_SignBoard_Alb'
# The native feet run well below the sand. The board sits above the pivot.
RISE = .57
WIDTH_SCALE = .90
POST_X = .62 * WIDTH_SCALE
POST_BOTTOM = -1.604
POST_TOP = 1.12


def paint(stencil='Harbor', height=512, *, depth=None):
    raw = zlib.decompress(Path(__file__).with_name('sail_art').joinpath(stencil + '.rgba.z').read_bytes())
    if len(raw) != 384*height*4:
        raise ValueError(f'Bad board print for {stencil}')

    def pigment(x, y):
        noise = (x*11563 + y*8191 + x*y*521) % 31 - 15
        grain = math.sin(2.6*y + 2*math.sin(x*.038 + y*.13)) + math.sin(y*.57 + x*.017)
        shade = 1 + .06*grain + .004*noise
        if x < 384:
            # Keep the timber continuous under the stencils. Bend the
            # grain around a knot in a different place on each plank.
            plank, row = divmod((y % 256 if stencil == 'Harbor' else y) - 8, 60)
            dx = (x - (301, 55, 330, 88)[plank % 4]) * .38
            dy = row - (37, 23, 42, 17)[plank % 4]
            knot = math.hypot(dx, dy)
            rings = math.sin(row*.43 + x*.019 + 4*math.exp(-knot*.08))
            shade += .085*rings + (.035, -.055, .065, -.025)[plank % 4]
            if knot < 10:
                shade -= (1-knot*.1) * (.36 + .23*math.cos(2*knot))
            start = 4*(384*min(y, height-1)+x)
            ink = raw[start+3]/255
            edge = min(row, 59-row, x-6, 378-x)
            if depth is not None:
                # The stencil follows the wood. Neither dark ink nor a bright
                # highlight should turn into a ridge across the planks.
                seam = max(0., 1.-max(0., edge)/4)
                depth[y][x] = (.19*grain + .46*rings - 1.35*max(0., 1.-knot/10)
                               - 1.6*seam**2)
            if edge < 1.5 + grain + .09*noise or (grain > 1.89 and noise > 8):
                ink = 0.
            color = tuple(board + ink*(raw[start+i]-board) for i, board in enumerate((112, 75, 48)))
        elif x < 464:
            color = (90, 62, 43)
            fibres = math.sin(y*.15 + math.sin(x*.08))
            shade += .12*fibres
            if depth is not None:
                depth[y][x] = .45*fibres + .17*grain
        elif x < 488:
            color = (172, 136, 83)
        else:
            color = (137, 108, 72)
            twist = math.sin(.65*x + y)
            shade += .18*twist
            if depth is not None:
                depth[y][x] = .38*twist
        return tuple(max(0, min(255, round(c*shade))) for c in color)

    return [[pigment(x, y) for x in range(512)] for y in range(512)]


def bind(actor, model, mesh, maps, tables, files, resource, raw, api, *, atlas=ATLAS, stencil='Harbor', height=512):
    """Use one timber relief for both harbour boards and one for the shorter hall print."""
    finish = art.finish
    normal = atlas[:-3] + 'Nrb'
    path = f'Tex/{normal}.bntx.zs'
    if path not in maps:
        depth = [[0.] * 512 for _ in range(512)]
        colour = paint(stencil, height, depth=depth)
        normals = [[(128, 128, 255)] * 512 for _ in range(512)]
        for box in ((0, 0, 384, height), (384, 0, 464, 512), (488, 0, 512, 512)):
            weathered_stone.shade_panel(colour, depth, normals, box)
        finish.install_relief(atlas, colour, normals, maps, resource, raw)

    path = art.path_for(model)
    new = path not in maps
    art.align_tangents(mesh)
    art.bind_model(actor, model, mesh, maps, tables, files, resource, raw, api, atlas=atlas, normal_map=normal)
    if new:
        hike_finish.outdoor_relief(maps, resource, path)


def board(model):
    mesh = art.Mesh()
    offset = {RENTAL: 0, FLIGHT: 256}[model]
    wood = ((390, 8), (458, 8), (458, 116), (390, 116))
    brass = ((468, 8), (484, 8), (484, 24), (468, 24))
    rope = ((492, 8), (508, 8), (508, 64), (492, 64))

    def timber(x0, x1, y0, y1, z0, z1, uv=wood, detail=0, face=None):
        a, b, c, d = (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)
        e, f, g, h = (x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0)
        mesh.quad(a, b, c, d, None, detail, uv=face or uv)
        for corners in ((f,e,h,g), (b,f,g,c), (e,a,d,h), (d,c,g,h), (e,f,b,a)):
            mesh.quad(*corners, None, detail, uv=uv)

    # Cut the painted face across four slightly uneven planks. Keep the
    # stencil registered across their seams, including at the far LOD.
    for i, (left, right) in enumerate(((.797,.811), (.835,.82), (.821,.84), (.809,.80))):
        y = .012+i*.259
        v = offset+248-i*60
        u0, u1 = 192-222*left, 192+222*right
        face = ((u0,v), (u1,v), (u1,v-59), (u0,v-59))
        # Narrow the timber after mapping the complete painted face.
        timber(-left*WIDTH_SCALE, right*WIDTH_SCALE, y, y+.253, -.129, .014, face=face)
    for x in (-POST_X, POST_X):
        for y in (.14, .92):
            # Paired lashings across the outside ends. Inset square bronze pegs.
            for d in (-.025, .025):
                t = x*1.225+d
                timber(t-.018, t+.018, y-.119, y+.119, -.155, .039, rope, 1)
            timber(x-.022, x+.022, y-.022, y+.022, .012, .038, brass, 2)
    return mesh


def make(name, model, radius, maps, tables, resource, raw, api):
    from lake_cucco_companion import check_prop

    binary, info, shape = check_prop(name, SOURCE, SCENE, PLACEMENT, radius, tables, resource, raw, api)
    pack = api.zstool.Sarc(binary)
    files = {path: pack.read(path) for path in pack.names()}
    bind(name, model, board(model), maps, tables, files, resource, raw, api)
    path = f'Pack/Actor/{name}.pack.zs'
    maps[path] = api.zsmod.sarc_pack(files, like=binary)
    resource.need(path, len(maps[path])+65536)
    info.update(model_path=art.path_for(model), graphics_template=art.TEMPLATE,
                atlas=f'Tex/{ATLAS}.bntx.zs', texture_template=art.finish.TEMPLATE)
    return info, shape


def add_posts(name, board, dynamic, ids, tables, api, *, presence=None):
    import lake_cliff_bridge as lake
    from lake_details import place

    # Lake rental is built before the bridge pack. Fit its stock donor,
    # which has the same bounds and a pivot at the top of the log.
    source, _ = lake.DONORS[lake.PILE]
    model = next(row for row in tables[api.fmt.ACTORINFO] if row['__RowId'] == source)
    size = (.19, POST_TOP-POST_BOTTOM, .19)
    scale = [v*s / (model['ModelAabbMax'][k]-model['ModelAabbMin'][k])
             for v, s, k in zip(size, board['scale'], 'XYZ')]
    posts = []
    for side, x in (('Left', -POST_X), ('Right', POST_X)):
        local = [v*s for v, s in zip((x, POST_BOTTOM, -.21), board['scale'])]
        turn = board['rotation']
        foot = api.local_offset(board['position'], turn, local)
        pivot = api.static_props.fit(model, foot[::2], foot[1], turn, scale, api)
        post = place(dynamic, lake.PILE, name + '/' + side, pivot, turn, scale, *ids, api)
        if presence is not None:
            dynamic['Actors'][-1]['Presence'] = presence
        posts.append(dict(post, actor=lake.PILE))
    board['posts'] = posts


def place_board(name, model, position, facing, dynamic, ids, maps, tables, resource, raw, api, *, turn_degrees=0.):
    from lake_details import place

    info, _ = make(name, model, 1.8, maps, tables, resource, raw, api)
    x, y, z = position
    yaw = math.atan2(facing[0]-x, facing[2]-z) + math.radians(turn_degrees)
    item = place(dynamic, name, name, [x, y+RISE, z], [0., yaw, 0.], [1.]*3, *ids, api)
    add_posts(name, item, dynamic, ids, tables, api)
    return dict(info, **item, ground_y=y)
