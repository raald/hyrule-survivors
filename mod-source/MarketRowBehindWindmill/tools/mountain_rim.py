"""Meet the original Snow cliffs with walkable ground and frame the Ash burial walk."""

import itertools
import math

import hike_finish as finish
import hike_layout as layout
import skiff_model as rigid


def crag(mesh, a, b, flip=False):
    """Two weathered ledges above a steep toe. Return a solid behind the visible face."""
    # The toe and the first ledge form the contact face. All points behind
    # them recede into the mountain, including around the tight inner turn.
    for band, (lo, hi) in enumerate(((246, 165), (165, 84), (84, 10))):
        u, v = a[-1], b[-1]
        mesh.quad(
            a[band],
            b[band],
            b[band + 1],
            a[band + 1],
            None,
            flip=flip,
            uv=((u, lo), (v, lo), (v, hi), (u, hi)),
        )
    points = []
    for row in (a, b):
        for x, y, z in row[:2]:
            dx, dz = row[-2]
            points.extend(((x, y, z), (x + dx, y, z + dz)))
    span = math.dist(a[0][::2], b[0][::2])
    return points, span * math.hypot(*a[-2]) * (a[1][1] - a[0][1])


def sides(section):
    """One solid for each metre station on both banks. No air walls."""
    solids = []
    for side, index in ((-1, 0), (1, -1)):
        profiles = []
        for d, row in enumerate(section.rows):
            x, y, z = row[index]
            station = section.index_on_path * layout.LENGTH + d
            angle = section.piece.turn * math.pi * d / (2 * layout.LENGTH)
            dx, dz = side * math.cos(angle), side * math.sin(angle)
            # Within the elbow the inside radius is only half a metre.
            inner = side == section.inside and 30 <= station <= 42
            scale = 0.06 if inner else min(1.0, 0.06 + 0.23 * min(abs(station - 30), abs(station - 42)))
            if side != section.inside:
                scale = 1.0
            ridge = math.sin(0.49 * station + side) + 0.43 * math.cos(1.37 * station)
            tooth = math.sin(2.12 * station + side)
            levels = (
                (0.0, 0.0),
                (0.72 + 0.26 * tooth, 4.5 + 0.52 * ridge),
                (1.29 + 0.61 * ridge, 6.8 + 0.73 * tooth),
                (3.4 + 0.71 * tooth, 10.1 + 1.8 * ridge + 0.93 * tooth),
            )
            profile = [(x + dx * w * scale, y + h, z + dz * w * scale) for w, h in levels]
            u = 268 + 58 * abs(station % 8 - 4)
            profiles.append((*profile, (dx * 0.62 * scale, dz * 0.62 * scale), u))
        for a, b in itertools.pairwise(profiles):
            solids.append(crag(section.mesh, a, b, flip=side > 0))
        # Return the cliff into the *back* of each doorway. The opening is
        # closed by the portal or vault, so no collision crosses either path.
        if section.index_on_path in (0, 7):
            start = section.index_on_path == 0
            sign = 1 if start else -1
            a = profiles[0 if start else -1]
            x, y, z = a[0]
            # Extend the toe only as far as the flat floor, then connect
            # to the solid side of the door behind its projecting stones.
            b = [
                (side * (2.55 if start else 3.05), h, z + sign * (0.0 if start else 2.85))
                for h in (-0.6, 4.9, 7.0, 8.5)
            ]
            # Both terminal profiles start at U=500. Traverse the full
            # stone panel, otherwise four texels cover the entire return.
            end = (*b, (0.0, 0.62 * sign), 268)
            section.rocks.append(crag(section.mesh, a, end, flip=(side > 0) == start))
    return solids


def toe(section, side, d):
    """Continue the dry ground under the existing Fountain bluffs and closed range cores."""
    station = section.index_on_path * layout.LENGTH + d
    if side < 0 and 24 <= station <= 48:
        # The inward normals of the turn meet at (-38, 160). Join the
        # straight runs along the same diagonal, then fan the final half
        # metre to the centre. Never extrude a bank through its neighbour.
        t = max(0, abs(station - 36) - 4)
        ox, oy, oz = section.stamp.origin
        x, z = layout.rotate(-38 - t - ox, 160 - t - oz, -section.stamp.heading)
        return x, 58.375 - t / 16 - oy, z
    # Distances measured to the far shore and the two straight cliffs.
    # Stay a little inside the stone even at the saddles between rocks.
    width = 16 if side < 0 else 23
    width -= max(0, station - 56) * (0.625 if side < 0 else 1.375)
    angle = section.piece.turn * math.pi * d / (2 * layout.LENGTH)
    x, y, z = section.point(0, d)
    if not section.piece.turn:
        x = 0.0
    h = y + 1.5
    if side < 0:
        # Blend toward the common seam over the two preceding slopes.
        # Limit the grade change where this ramp rejoins the bluffs.
        if station < 24:
            h = max(h, 57.875 - (24 - station) * 0.39 - section.stamp.origin[1])
        else:
            h = min(h, 57.875 + (station - 48) * 0.36 - section.stamp.origin[1])
    return (round((x + side * width * math.cos(angle)) * 64) / 64,
            round(h * 64) / 64, round((z + side * width * math.sin(angle)) * 64) / 64)


def backing(section, a, b):
    """Close the hidden edge inside the mountain, including gaps between adjacent hulls."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    length = math.hypot(dx, dz)
    nx, nz = -dz * 0.28 / length, dx * 0.28 / length
    points = [(x + sign * nx, y + h, z + sign * nz)
              for x, y, z in (a, b) for sign in (-1, 1) for h in (-3., 10.)]
    section.rocks.append((points, 0.56 * length * 13))


def foothills(section):
    """Use the former sixteen cliff hulls as soil, sharing the drawn upper diagonal."""
    section.toes = {}
    for side, index in ((-1, 0), (1, -1)):
        edge = section.toes[side] = [toe(section, side, d) for d in range(layout.LENGTH + 1)]
        for d, (a, b) in enumerate(itertools.pairwise(edge)):
            p, q = section.rows[d][index], section.rows[d + 1][index]
            cell = [a, p, q, b]
            uv = [finish.tread_uv(side * width, t)
                  for width, t in ((2.75, d), (7.5, d), (7.5, d + 1), (2.75, d + 1))]
            if a == b:
                # The inside corner is a fan of real triangles. A collapsed
                # quad would give the tangent generator a singular UV basis.
                normal = rigid.unit(rigid.cross(rigid.sub(p, a), rigid.sub(q, a)))
                uv[0] = finish.tread_uv(-7.0, 4)
                section.triangles([section.vertex(v, normal, (1., 0., 0.), tex)
                                   for v, tex in zip(cell[:3], uv[:3])])
                section.banks.append(cell[:3])
                continue
            if side > 0:
                cell.reverse()
                uv.reverse()
            n = rigid.cross(rigid.sub(cell[1], cell[0]), rigid.sub(cell[2], cell[0]))
            if sum(x * y for x, y in zip(n, rigid.sub(cell[3], cell[0]))) > 0:
                cell, uv = cell[1:] + cell[:1], uv[1:] + uv[:1]
            section.mesh.quad(*cell, None, uv=uv)
            section.banks.append(cell)
        if side > 0 or section.index_on_path not in (3, 4, 5):
            for d in range(0, layout.LENGTH, 2):
                backing(section, edge[d], edge[d + 2])
        if section.index_on_path in (0, 7):
            start = section.index_on_path == 0
            x, y, z = edge[0 if start else -1]
            backing(section, (side * (2.55 if start else 3.05), y, z), (x, y, z))
