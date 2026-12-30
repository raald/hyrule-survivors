"""Carved skiff, interchangeable cloths and their two display racks."""
import math
import struct

import bfres
import island_boat as ib
import skiff_finish as finish

PROJECT = 'Obj_Flag_A'
TEMPLATE = f'Model/{PROJECT}.{PROJECT}_01.bfres.zs'
MODEL = 'MirageSea_SunsetSkiff'
PATH = f'Model/{PROJECT}.{MODEL}.bfres.zs'
WIND_MODEL = 'MirageSea_WindSkiff'
WIND_PATH = f'Model/{PROJECT}.{WIND_MODEL}.bfres.zs'
RACK_MODEL = 'PalmIsland_SailLoft'


MODELS = {ib.DEFAULT: MODEL, ib.WIND_RIG: WIND_MODEL,
          **{rig: 'MirageSea_'+rig+'Skiff' for rig in ib.EXTRAS}}
RACK_MODELS = {ib.LEFT: RACK_MODEL, ib.RIGHT: 'PalmIsland_CatLoft'}


SAMPLE_MODELS = {rig: 'PalmIsland_' + rig + 'Cloth' for rig in ib.ITEMS}
RODS = (-1.52, -.46, .60)


def path_for(model):
    return f'Model/{PROJECT}.{model}.bfres.zs'


def atlas_for(model):
    if model in (MODELS[ib.PEAKS], SAMPLE_MODELS[ib.PEAKS]):
        return finish.PEAKS
    night = (RACK_MODEL, *(m[r] for m in (MODELS, SAMPLE_MODELS) for r in ib.LEFT))
    return finish.NIGHT if model in night else finish.ATLAS


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mix(a, b, t):
    return tuple(x + (y-x)*t for x, y in zip(a, b))


def unit(v):
    length = math.hypot(*v)
    return tuple(x/length for x in v)


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def align_tangents(mesh):
    """Align the tangent frame with the grain, including mirrored UVs."""
    directions = [[0.0] * 3 for _ in mesh.vertices]
    bitangents = [[0.0] * 3 for _ in mesh.vertices]
    # The nearest draw contains every face. The other draws reuse its vertices.
    indices = mesh.indices[0]
    for k in range(0, len(indices), 3):
        face = indices[k : k + 3]
        a, b, c = (mesh.vertices[i] for i in face)
        p, q = sub(b[0], a[0]), sub(c[0], a[0])
        u, v = sub(b[4], a[4])
        s, t = sub(c[4], a[4])
        det = u * t - s * v
        if abs(det) < 1e-8:
            raise ValueError('Degenerate rigid mesh UVs')
        du = unit([(x * t - y * v) / det for x, y in zip(p, q)])
        dv = unit([(y * u - x * s) / det for x, y in zip(p, q)])
        for i in face:
            for axis in range(3):
                directions[i][axis] += du[axis]
                bitangents[i][axis] += dv[axis]
    for i, (p, n, _, _, uv) in enumerate(mesh.vertices):
        tangent = unit(cross(cross(n, directions[i]), n))
        # Stock Obj_Flag_A uses packed W = -1 when cross(N,T) points toward +V.
        mirrored = sum(x * y for x, y in zip(cross(n, tangent), bitangents[i])) > 0
        mesh.vertices[i] = (p, n, tangent, int(mirrored), uv)


class Mesh:
    def __init__(self):
        self.vertices = []
        self.wind = {}  # Optional flag shader weights, indexed by cloth vertex.
        self.indices = [[], [], []]

    def quad(self, p, q, r, s, fabric, detail=0, *, uv=None, flip=False):
        # The far view keeps the hull, rug and rig. The nearer views add trim
        # and then bindings. Every level addresses the same vertex buffer.
        if uv is None:
            x, y, w, h = finish.PANELS[fabric]
            uv = ((x, y), (x+w, y), (x+w, y+h), (x, y+h))
            if fabric in ('planks', 'red'):
                uv = (uv[0], uv[3], uv[2], uv[1])
        normal = unit(cross(sub(r, p), sub(s, q)))
        if flip:
            normal = tuple(-x for x in normal)
        tangent = unit(sub(q, p))
        offset = len(self.vertices)
        self.vertices.extend((point, normal, tangent, int(flip), tex)
                             for point, tex in zip((p, q, r, s), uv))
        for lod in self.indices[:3-detail]:
            lod.extend(offset + i for i in ((0, 2, 1, 0, 3, 2) if flip else (0, 1, 2, 0, 2, 3)))

    def spar(self, a, b, radius, finish_name, detail=0, sides=6, *, caps=True):
        axis = unit(sub(b, a))
        u = unit(cross(axis, (1, 0, 0) if abs(axis[0]) < .9 else (0, 0, 1)))
        v = cross(axis, u)

        def rim(end, i):
            angle = math.tau*i/sides
            return tuple(x + radius*(math.cos(angle)*y + math.sin(angle)*z) for x, y, z in zip(end, u, v))

        for i in range(sides):
            self.quad(rim(a, i), rim(a, i+1), rim(b, i+1), rim(b, i), finish_name, detail)
        # Close both ends with fans of quads.
        for end in ((a, b) if caps else ()):
            for i in range(0, sides, 2):
                self.quad(end, rim(end, i), rim(end, i+1), rim(end, i+2), finish_name, detail, flip=end == a)


def hull(mesh, deck):
    # Sections from transom to stem. The centre sections leave the
    # rider's whole guarded footprint on a flat deck, clear of the gunwales.
    # Twelve contiguous strips per side. The distant mesh skips alternate
    # stations, sharing the same vertices and continuous wood grain.
    stations = [(-2.51, .42, .39), (-2.33, .595, .24), (-2.05, .75, .135),
                (-1.72, .87, .073), (-1.36, .96, .035), (-.70, 1.023, .008),
                (0., 1.04, 0.), (.70, 1.023, .012), (1.32, .96, .050),
                (1.72, .854, .106), (2.03, .698, .19), (2.36, .439, .34), (2.65, .075, .57)]
    # Height, half beam, finish on the strip to the next point.
    section = [(-.22, .21, 'keel'), (.31, .75, 'teal'), (.48, .90, 'gold'),
               (.515, .91, 'planks'), (.93, 1., 'ivory'), (1.04, 1.015, 'ivory'),
               (1.04, .88, 'cedar'), (deck-.04, .87, None)]

    def edge(station, j, side):
        z, width, lift = station
        y, beam, _ = section[j]
        return side*beam*width, y + lift, z

    def strip(pairs, color, side=1):
        start = len(mesh.vertices)
        for i, (p, q) in enumerate(pairs):
            fore, aft = pairs[min(i+1, len(pairs)-1)], pairs[max(i-1, 0)]
            direction = sub(mix(*fore, .5), mix(*aft, .5))
            normal = unit(cross(sub(q, p), direction))
            for j, point in enumerate((p, q)):
                x, _, z = point
                if color == 'boards':
                    uv = (448-61*x, 128+44*z)
                else:
                    u, v, w, h = finish.PANELS[color]
                    length = (z-stations[0][0]) / (stations[-1][0]-stations[0][0])
                    uv = (u+length*w, v+j*h) if color == 'planks' else (u+j*w, v+length*h)
                mesh.vertices.append((point, tuple(side*k for k in normal), unit(sub(q, p)), int(side < 0), uv))
        for lod, indices in enumerate(mesh.indices):
            step = 2 if lod == 2 else 1
            for i in range(0, len(pairs)-1, step):
                a = start + i*2
                b = a + step*2
                indices.extend((a, a+1, b+1, a, b+1, b) if side > 0 else (a, b+1, a+1, a, b, b+1))

    for side in (-1, 1):
        for j, (_, _, color) in enumerate(section[:-1]):
            strip([(edge(k, j, side), edge(k, j+1, side)) for k in stations], color, side)
    strip([(edge(k, 0, -1), edge(k, 0, 1)) for k in stations], 'keel')
    strip([(edge(k, -1, 1), edge(k, -1, -1)) for k in stations], 'boards')
    for end in (stations[0], stations[-1]):
        for j in range(5):
            color = section[j][2]
            x, y, w, h = finish.PANELS[color]
            mesh.quad(edge(end, j, -1), edge(end, j, 1), edge(end, j+1, 1),
                      edge(end, j+1, -1), color, flip=end[0] < 0,
                      uv=[(x, y), (x+w, y), (x+w, y+h), (x, y+h)])
        # Inner face of the transom and the cap over its end grain.
        z, w, lift = end
        y = 1.04 + lift
        dz = .105 if z < 0 else -.10
        mesh.quad((-w, y, z), (w, y, z), (w, y, z+dz), (-w, y, z+dz), 'ivory', flip=dz > 0)
        mesh.quad((-w, deck+lift-.04, z+dz), (w, deck+lift-.04, z+dz),
                  (w, y, z+dz), (-w, y, z+dz), 'cedar', flip=dz < 0)
    # The rug sits on the existing foot plane between the lashing blocks.
    mesh.quad((-.715, deck, 1.13), (.715, deck, 1.13),
              (.715, deck, -1.13), (-.715, deck, -1.13), 'rug')
    for side in (-1, 1):
        for z in (-1.53, 1.50):
            mesh.spar((side*.83, .78, z), (side*.88, 1.16, z), .059, 'cedar', 2, 4)
            mesh.spar((side*.872, 1.075, z), (side*.878, 1.125, z), .07, 'gold', 2, 4, caps=False)
    mesh.spar((-.43, 1.415, -2.47), (.43, 1.415, -2.47), .066, 'ivory', 2, 4)


def figurehead(mesh):
    """A rising wave with swept locks and a gilded tip, carved in relief."""
    def curl(points, color, detail=0):
        # The keel and its inlays all have diamond sections. Turn the ridges
        # along each stroke, narrowing to a knife edge where the wood curls.
        last = None
        for i, (x, y, z, width, depth) in enumerate(points):
            dy, dz = unit(sub(points[min(i+1, len(points)-1)][1:3], points[max(i-1, 0)][1:3]))
            ring = [(x+width,y,z), (x,y+depth*dz,z-depth*dy),
                    (x-width,y,z), (x,y-depth*dz,z+depth*dy)]
            if last:
                for j in range(4):
                    mesh.quad(last[j-1], last[j], ring[j], ring[j-1], color, detail)
            last = ring

    curl([(0,.34,2.52,.04,.05), (0,1.10,2.56,.19,.16), (0,1.57,2.58,.22,.21),
          (0,1.94,2.73,.19,.18), (0,2.20,2.70,.14,.15), (0,2.37,2.50,.08,.105),
          (0,2.40,2.23,.003,.003)], 'red')
    curl([(0,1.48,2.75,.05,.034), (0,1.95,2.88,.085,.064), (0,2.24,2.83,.078,.079),
          (0,2.46,2.56,.070,.075), (0,2.48,2.28,.056,.055), (0,2.35,2.08,.04,.047),
          (0,2.20,2.05,.003,.003)], 'gold', 1)
    for sign in (-1, 1):
        def lock(points, color, detail=1):
            curl([(sign*x,y,z,w,d) for x,y,z,w,d in points], color, detail)

        lock([(.10,1.23,2.50,.08,.065), (.18,1.62,2.49,.12,.17),
              (.23,1.93,2.41,.10,.135), (.28,2.11,2.20,.065,.09),
              (.32,2.17,1.92,.004,.004)], 'ivory')
        lock([(.12,1.41,2.58,.08,.06), (.28,1.63,2.36,.077,.11),
              (.39,1.76,2.11,.064,.108), (.51,1.74,1.82,.003,.003)], 'ivory')
        lock([(.13,1.40,2.58,.10,.075), (.37,1.45,2.35,.067,.088),
              (.60,1.41,2.12,.052,.061), (.79,1.24,1.83,.003,.003)], 'gold')
        lock([(.264,1.685,2.468,.002,.003), (.291,1.81,2.424,.019,.037),
              (.313,1.99,2.29,.022,.042), (.32,2.14,2.04,.002,.002)], 'teal', 2)
        lock([(.13,1.30,2.63,.02,.02), (.23,1.61,2.60,.045,.055),
              (.20,1.95,2.74,.043,.06), (.14,2.22,2.68,.022,.035),
              (.06,2.38,2.44,.002,.002)], 'gold', 2)


def sail_width(u, rig):
    if rig == ib.DEFAULT:
        return 1-u
    if rig == ib.WIND_RIG:
        return finish.wind_width(u)
    # Match the raked head and long straight edge of the embroidered prints.
    return 1-.2*u/.76 if u <= .76 else .8*(1-u)/.24


def sail_uv(u, v, rig):
    x, y, w, h = finish.PRINTS[rig]
    t = (v-.5)*(1-u)+.5 if rig == ib.DEFAULT else v*sail_width(u, rig)
    return x + u*w, y + t*h


def rack(rigs):
    """Bamboo rods tied to the native timber rails. Collectibles hang on separate, gated actors."""
    mesh = Mesh()
    for rig, x in zip(rigs, RODS, strict=True):
        mesh.spar((x, .435, .19), (x, 1.94, .19), .029, 'cedar')
        for y in (.49, 1.86):
            mesh.spar((x, y, -.08), (x, y, .21), .027, 'keel', 1, 4)
            for d in (-.03, .028):
                mesh.spar((x, y+d-.023, .19), (x, y+d+.023, .19), .043, 'line', 1, caps=False)
        if rig == ib.DEFAULT:
            add_cloth(mesh, x, rig)
    return mesh


def sail_panel(mesh, rig, panel, sway, curl):
    """Keep both skins together and pin the rod, upper tie and lower spar."""
    for i in range(5):
        for j in range(3):
            u, v = i*.19, j/3
            corners = [(u, v), (u+.19, v), (u+.19, v+1/3), (u, v+1/3)]
            for back in (False, True):
                start = len(mesh.vertices)
                mesh.quad(*(panel(*p, back) for p in corners), 'sail',
                          uv=[sail_uv(*p, rig) for p in corners], flip=back)
                for k, (height, span) in enumerate(corners):
                    t = min(height/.95, 1.)
                    free = 4*t*(1-t) * span**2 * (3-2*span)
                    mesh.wind[start+k] = (sway*free, curl*free*span**2, 0., 1.)


def add_cloth(mesh, x, rig):
    mesh.spar((x-.04, .60, .19), (x+.97, .60, .19), .024, 'gold')
    mesh.spar((x, .56, .19), (x, .64, .19), .041, 'line', 1, caps=False)

    def panel(u, v, back):
        width = sail_width(u, rig)
        return x + v*width*.94, .60 + 1.23*u, .19 + .041*math.sin(math.pi*v) + (.006 if back else 0.)

    sail_panel(mesh, rig, panel, sway=.06, curl=.02)


def sample(rig):
    """The same small, centred model is held overhead and hung at 3x scale."""
    mesh = Mesh()
    add_cloth(mesh, -.47, rig)
    mesh.vertices = [((x/3, (y-1.20)/3, (z-.19)/3), *attributes)
                     for (x, y, z), *attributes in mesh.vertices]
    return mesh


def pennant(mesh):
    """Keep the swallowtail and both skins on one wind field with a fixed hoist."""
    # Five cross sections share their centre row. The centre tip stops
    # at the notch, so its wind weight follows its shorter span.
    for back in (False, True):
        start = len(mesh.vertices)
        dx = -.004 if back else .004
        for i in range(5):
            u = i/4
            for j in (-1, 0, 1):
                tip = (-1., 4.37+j*.115, 1.04) if j else (-.92, 4.38, 1.28)
                root = (-.8, 4.36+j*.09, 1.57)
                x, y, z = mix(root, tip, u)
                uv = (8 + u*(176 if j else 97), 464 + j*(30+7*u))
                tangent = unit(sub(tip, root))
                normal = unit(cross(tangent, (0., -1. if back else 1., 0.)))
                span = (1.57-z)/.53
                # Same two channels as the yellow mountain flags. Ease
                # into the gust and let the lower tail curl independently.
                mesh.wind[len(mesh.vertices)] = (span**2*(3-2*span), min(5*span, 1.)*((1-j)/2)**4, 0., 1.)
                mesh.vertices.append(((x+dx,y,z), normal, tangent, int(back), uv))
        for indices, step in zip(mesh.indices[:2], (1, 2)):
            for i in range(0, 4, step):
                for j in (0, 1):
                    a = start + i*3 + j
                    b = a + step*3
                    indices.extend((a,b,b+1,a,b+1,a+1) if not back else (a,b+1,b,a,a+1,b+1))


def rigging(mesh, rig):
    # Local +Z points forward. The small bowed panel projects outboard
    # from one rail, leaving the view from the helm down the centre open.
    foot, head = (-.726, .76, 1.43), (-.80, 4.47, 1.57)
    # Lower both corners of the foot ten centimetres in world space.
    # Slide the tack and its lashing down the sloping mast together.
    drop = .10 / ib.SKIFF_SCALE[1]
    lash = .255 - drop / (head[1] - foot[1])
    tack, peak, clew = mix(foot, head, lash), mix(foot, head, .91), (-1.37, 2.00-drop, .30)
    # The last cloth row is just below the peak at 95% of the original hoist.
    top = mix(foot, head, .255 + .95 * (.91 - .255))
    mesh.spar(foot, head, .061, 'mast')
    mesh.spar(mix(tack, clew, -.07), mix(tack, clew, 1.05), .034, 'gold', sides=4)
    mesh.spar(mix(foot, head, .97), mix(foot, head, 1.02), .089, 'gold', 1, 4)
    for t in (.09, lash, .913):
        mesh.spar(mix(foot, head, t-.016), mix(foot, head, t+.022), .087, 'line', 2, 4, caps=False)
    # Leave a gap below the pennant. Both sides carry the same print.
    def cloth(u, v, back):
        a = mix(tack, top, u/.95)
        b = tuple(c+(e-d)*sail_width(u, rig) for c, d, e in zip(a, tack, clew))
        x, y, z = mix(a, b, v)
        # Bring the lower edge flush to its spar while keeping a shallow belly.
        camber = math.sin(math.pi*v) * (1.-u) * (.11 + .13*math.sin(math.pi*u)) * min(1., u/.19)
        # Separate the two faces slightly to prevent coplanar flicker.
        return x - camber + (.004 if back else -.004), y, z + camber*.52

    sail_panel(mesh, rig, cloth, sway=.14, curl=.05)
    mesh.spar(peak, (-.095, 1.4, 2.49), .012, 'line', 1, 4, caps=False)
    mesh.spar(clew, (-.91, 1.06, -1.53), .012, 'line', 1, 4, caps=False)
    # Keep the gold hem just below the mast cap.
    pennant(mesh)


def geometry(deck, rig=ib.DEFAULT):
    mesh = Mesh()
    hull(mesh, deck)
    align_tangents(mesh)
    figurehead(mesh)
    rigging(mesh, rig)
    return mesh


def bounds(points):
    axes = list(zip(*points))
    lo, hi = [min(a)-.003 for a in axes], [max(a)+.003 for a in axes]
    return lo, hi


def packed(direction, sign=1):
    return sign << 30 | sum((round(x*511) & 1023) << (10*i) for i, x in enumerate(direction))


def _resize_buffers(f, shape, mesh):
    """Repack the flag's three index buffers and single interleaved vertex stream."""
    v = f.u64(shape.off+16)
    headers = [f.u64(shape.off+24) + lod*56 for lod in range(3)]
    if len(mesh.vertices) <= f.u32(v+80) and all(
            len(indices) <= f.u32(h+44) for indices, h in zip(mesh.indices, headers)):
        return
    _, index, vertex, empty, pool, end = f.sections
    info = f.u64(0xb0)
    if (len(mesh.vertices) > 65535 or f.u64(info+8) != index['pos']
            or f.u32(info+4) != index['size'] + vertex['size'] or vertex['entries']
            or pool['pos'] != empty['pos'] or end['pos'] != f.rlt_off):
        raise ValueError('Unexpected rigid memory pool layout')
    offset = 0
    for header, indices in zip(headers, mesh.indices):
        size = len(indices)*2
        struct.pack_into('<I', f.data, header+32, offset)
        struct.pack_into('<I', f.data, header+44, len(indices))
        struct.pack_into('<I', f.data, f.u64(header+24), size)
        offset += (size+511) & ~511
    size = len(mesh.vertices)*28
    struct.pack_into('<I', f.data, v+72, offset)
    struct.pack_into('<I', f.data, v+80, len(mesh.vertices))
    struct.pack_into('<I', f.data, f.u64(v+48), size)
    total = (offset+size+4095) & ~4095
    delta = total - f.u32(info+4)
    struct.pack_into('<I', f.data, info+4, total)
    f.data[index['pos']:pool['pos']] = bytes(total)
    index['size'] = offset
    vertex.update(pos=index['pos']+offset, size=total-offset)
    for section, loc in f.pointers():
        if section == 4:
            struct.pack_into('<Q', f.data, loc, f.u64(loc)+delta)
    for section in (empty, pool, end):
        section['pos'] += delta
    # Fres.build writes the updated section table after the new material strings.
    f.rlt_off += delta


def build_model(template, mesh, model_name=MODEL, *, atlas=None, normal_map=finish.MATTE):
    """Reuse the flag's single rigid draw and three levels of detail."""
    f = bfres.Fres(template)
    model = f.model()
    shape, = model.shapes
    v = f.u64(shape.off+16)
    if (model.name, shape.weights, shape.meshes, f.u32(f.u64(v+56)), f.u32(v+80)) != (
            PROJECT+'_01', 0, 3, 28, 1779):
        raise ValueError('Skiff does not fit the rigid flag template')
    _resize_buffers(f, shape, mesh)
    # Keep the zero wind weights of the pole everywhere except marked cloth.
    pool = f.sections[1]['pos']
    start = pool + f.u32(v+72)
    f.data[start:start+28*f.u32(v+80)] = bytes(28*f.u32(v+80))
    for i, (point, normal, tangent, flip, tex) in enumerate(mesh.vertices):
        struct.pack_into('<8eIIHH', f.data, start+28*i, *point, 1., *mesh.wind.get(i, (0., 0., 0., 1.)),
                         packed(normal), packed(tangent, 3 if flip else 1),
                         *(round(c/512*65535) for c in tex))
    # Replace the submesh ranges and their culling boxes at every distance.
    # Smaller draws retain zero padding through the end of their buffer.
    box = f.u64(shape.off+56)
    for lod, indices in enumerate(mesh.indices):
        header = f.u64(shape.off+24) + lod*56
        offset, mode, kind, capacity, _, count = struct.unpack_from('<6I', f.data, header+32)
        if (mode, kind) != (3, 1) or len(indices) > capacity:
            raise ValueError(f'Skiff exceeds LOD {lod} buffer')
        f.data[pool+offset:pool+offset+2*capacity] = struct.pack(
            f'<{len(indices)}H', *indices).ljust(2*capacity, b'\0')
        struct.pack_into('<II', f.data, header+44, len(indices), 0)
        cuts = [i*(len(indices)//6)//count*6 for i in range(count+1)]
        for i in range(count+1):
            if i < count:
                a, b = cuts[i:i+2]
                struct.pack_into('<II', f.data, f.u64(header)+8*i, a*2, b-a)
            else:
                a, b = 0, len(indices)
            lo, hi = bounds(mesh.vertices[j][0] for j in indices[a:b])
            struct.pack_into('<6f', f.data, box, *mix(lo, hi, .5), *(x*.5 for x in sub(hi, lo)))
            box += 24
    if box != f.u64(shape.off+64):
        raise ValueError('Skiff bounding box count differs from template')
    lo, hi = bounds(v[0] for v in mesh.vertices)
    struct.pack_into('<4f', f.data, box, *mix(lo, hi, .5), math.dist(lo, hi)*.5)
    slots = f.u64(f.u64(model.off+56)+32)
    atlas = atlas or atlas_for(model_name)
    for i, (suffix, name) in enumerate((('Alb', atlas), ('Nrm', normal_map), ('Rgh', finish.MATTE))):
        if f.string(f.u64(slots+i*8)) != model.name + '_' + suffix:
            raise ValueError('Unexpected flag surface material')
        struct.pack_into('<Q', f.data, slots+i*8, f.add_string(name))
    f.rename_model(model_name)
    return f.build()


def bind(actor, deck, maps, tables, files, resource, raw, api, *, rig=ib.DEFAULT):
    # The sail and hull share a draw. Keep the flag shader and wind sampler.
    finish.install_timber(maps, resource, raw)
    bind_model(actor, MODELS[rig], geometry(deck, rig), maps, tables, files, resource, raw, api,
               normal_map=finish.TIMBER)


def bind_model(actor, model_name, mesh, maps, tables, files, resource, raw, api, *, atlas=None, paint=None,
               normal_map=finish.MATTE):
    atlas = atlas or atlas_for(model_name)
    path = path_for(model_name)
    if path not in maps:
        maps[path] = build_model(raw(TEMPLATE), mesh, model_name, atlas=atlas, normal_map=normal_map)
        resource.need(path, max(resource.get(TEMPLATE), len(maps[path])) + 65536)
    if f'Tex/{atlas}.bntx.zs' not in maps:
        if paint:
            textures = finish.encode(raw(finish.TEMPLATE), atlas, paint())
        else:
            textures = finish.textures(raw(finish.TEMPLATE), atlas=atlas)
        for key, data in textures.items():
            maps[key] = data
            resource.need(key, max(resource.get(finish.TEMPLATE), len(data)) + 65536)
    bind_info(actor, model_name, mesh, tables, files, resource, api)


def bind_rewards(rewards, tables, resource, api):
    # Keep the native item animation and pouch components. Only the model
    # changes. The rack samples register the shared geometry and textures.
    for rig, actor in ib.ITEMS.items():
        bind_item(actor, rewards[actor], SAMPLE_MODELS[rig], sample(rig), tables, resource, api)


def bind_item(actor, output, model_name, mesh, tables, resource, api, *, raw=None, atlas=None, paint=None):
    """Sails share their rack models. Standalone rewards install their own art."""
    path = f'Pack/Actor/{actor}.pack.zs'
    packed = output[path]
    archive = api.zstool.Sarc(packed)
    files = {k: archive.read(k) for k in archive.names()}
    key = api.paths(actor)['actor']
    data = api.byml.loads(files[key])
    model = api.paths(actor)['model']
    files[model] = files.pop(data['Components']['ModelInfoRef'].lstrip('?'))
    data['Components']['ModelInfoRef'] = '?' + model
    files[key] = api.byml.dumps(data)
    resource.need(key, len(files[key])+8192)
    if raw is None:
        bind_info(actor, model_name, mesh, tables, files, resource, api)
    else:
        bind_model(actor, model_name, mesh, output, tables, files, resource, raw, api, atlas=atlas, paint=paint)
    output[path] = api.zsmod.sarc_pack(files, like=packed)
    resource.need(path, len(output[path])+65536)


def bind_info(actor, model_name, mesh, tables, files, resource, api):
    key = api.paths(actor)['model']
    model = api.byml.loads(files[key])
    model.update(FmdbName=model_name, ModelProjectName=PROJECT)
    files[key] = api.byml.dumps(model)
    resource.need(key, len(files[key])+8192)
    row = next(item for item in tables[api.fmt.ACTORINFO] if item['__RowId'] == actor)
    lo, hi = bounds(v[0] for v in mesh.vertices)
    row.update(FmdbName=model_name, ModelProjectName=PROJECT,
               ModelAabbMin=api.fmt.f3(lo), ModelAabbMax=api.fmt.f3(hi))
