"""Reusable eight-metre terrain profiles, graded and bent in their local frame."""

import itertools
import math
import random
import struct

import hike_finish as finish
import hike_layout as layout
import skiff_model as rigid
import snow_relief

LENGTH = layout.LENGTH
# Width from the centre and height at each connection. Include the two shoulders.
PROFILE = ((2.5, 0.0), (3.25, 0.0), (4.25, 0.859375), (5.75, 2.25), (7.5, 1.75))

# Offset across the tread, distance along this piece, half-width, half-depth and rise.
# Negative and positive offsets put large outcrops on alternate shoulders.
OUTCROPS = (
    (
        (-3.1, 1.0, 1.49, 1.53, 2.53),
        (3.25, 1.4, 1.62, 1.67, 2.05),
        (-2.87, 5.9, 1.18, 1.62, 1.42),
        (2.43, 6.8, 0.89, 0.93, 0.68),
    ),
    (
        (-3.24, 2.4, 1.7, 1.6, 1.94),
        (2.87, 4.0, 1.18, 1.72, 1.14),
        (-2.46, 6.27, 0.97, 1.2, 1.21),
        (2.11, 7.05, 0.82, 1.0, 0.63),
    ),
    (
        (2.65, 2.2, 1.41, 1.87, 2.67),
        (3.09, 3.4, 1.97, 1.86, 3.18),
        (-2.68, 4.4, 1.41, 1.68, 2.16),
        (-2.27, 6.58, 0.85, 0.82, 0.86),
    ),
    (
        (-3.22, 3.43, 1.74, 1.61, 1.94),
        (-3.1, 2.3, 1.55, 1.36, 0.62),
        (3.11, 4.7, 1.12, 1.87, 0.76),
        (2.62, 6.69, 0.75, 0.68, 0.49),
    ),
    (
        (-2.95, 1.59, 1.36, 1.4, 0.84),
        (2.63, 3.06, 1.33, 1.3, 2.23),
        (3.44, 4.87, 1.75, 1.82, 2.72),
        (-2.38, 6.13, 0.97, 1.19, 1.08),
    ),
    (
        (2.73, 1.62, 1.27, 1.73, 1.69),
        (-2.67, 3.1, 1.19, 1.41, 1.32),
        (3.23, 5.42, 1.68, 1.49, 2.51),
        (2.11, 6.45, 0.81, 0.92, 1.07),
    ),
    (
        (-2.65, 1.21, 1.21, 1.09, 1.72),
        (2.56, 2.86, 1.2, 1.04, 0.91),
        (-3.21, 6.87, 1.73, 1.68, 2.47),
        (3.17, 6.83, 1.61, 1.71, 2.29),
    ),
)
# Broken stone lips and sloping bedrock. Leave a line around their short ends.
LEDGES = (
    (
        (-0.87, 4.35, 0.61, 0.41),
        (-0.24, 4.04, 0.32, 0.28),
        (0.79, 5.76, 0.49, 0.42),
        (1.4, 6.04, 0.35, 0.28),
    ),
    (
        (-0.86, 1.37, 1.0, 0.45),
        (0.55, 1.55, 0.59, 0.37),
        (0.76, 3.33, 1.23, 0.41),
        (-1.1, 4.69, 0.82, 0.44),
        (0.07, 4.77, 0.51, 0.36),
        (-0.27, 6.49, 1.07, 0.42),
    ),
    (
        (0.94, 0.97, 0.8, 0.54),
        (-0.32, 2.5, 1.13, 0.66),
        (-0.98, 3.46, 0.76, 0.53),
        (0.56, 4.79, 0.93, 0.38),
        (-0.61, 4.99, 0.53, 0.28),
        (0.32, 6.41, 0.84, 0.38),
    ),
    ((1.85, 1.14, 0.55, 0.49), (-1.88, 5.34, 0.68, 0.43), (1.97, 6.18, 0.34, 0.45)),
    (
        (-0.8, 1.0, 0.89, 0.44),
        (0.43, 1.27, 0.44, 0.31),
        (0.49, 3.52, 1.04, 0.56),
        (-0.42, 4.03, 0.82, 0.57),
        (-0.92, 5.09, 0.61, 0.84),
        (0.68, 6.67, 0.88, 0.44),
    ),
    (
        (-0.78, 1.93, 0.89, 0.29),
        (0.42, 2.11, 0.53, 0.32),
        (0.89, 3.9, 0.51, 0.54),
        (-1.32, 5.94, 0.57, 0.46),
    ),
    (
        (0.31, 0.73, 0.77, 0.41),
        (-0.71, 2.59, 0.67, 0.4),
        (-1.58, 2.82, 0.38, 0.27),
        (1.18, 4.16, 0.63, 0.36),
    ),
)
# (bank, distance, drift, length). Each main root forks into two finer runners.
ROOTS = (
    ((-1, 3.18, 1.26, 3.66), (1, 7.35, -0.73, 2.44)),
    ((1, 5.92, -1.47, 3.03),),
    ((-1, 1.18, 0.82, 3.21),),
    (),
    ((1, 5.96, 0.79, 3.54),),
    ((-1, 3.08, 1.44, 3.79), (1, 6.42, -0.75, 2.99)),
    ((1, 3.96, -1.24, 3.22),),
)


def panel(rect, u, v):
    x, y, w, h = rect
    return x + u * w, y + v * h


class Section:
    enclosed = False

    def __init__(self, piece):
        self.piece = piece
        self.index = index = piece.style
        self.mesh = rigid.Mesh()
        self.rng = random.Random(4809 + index)
        self.cells, self.rocks, self.shadows = [], [], []
        self.banks = []
        self.cliffs = []
        self.rows = []
        if piece.clearing:
            self.clearing()
            rigid.align_tangents(self.mesh)
            return
        self.ground()
        for rock in OUTCROPS[index]:
            self.stone(*rock, detail=0)
        for x, d, w, r in LEDGES[index]:
            self.stone(x, d, w, r, 0.125, detail=1)
        for args in ROOTS[index]:
            self.root(*args)
        if piece.gate:
            self.gate()
        # Smaller scree and chips collect outside the most worn strip.
        for n in range(6 if index == 0 else 8):
            x = (-1 if n % 2 else 1) * self.rng.uniform(2.06, 2.67)
            d = 0.76 + (n // 2) * 2 + self.rng.uniform(-0.31, 0.41)
            r = self.rng.uniform(0.28, 0.65)
            self.stone(x, d, r, r * 0.78, r * self.rng.uniform(0.43, 0.86), detail=2)
        for n in range(36):
            x = self.rng.choice((-1, 1)) * self.rng.uniform(0.24 if index != 3 else 1.8, 2.43)
            d = self.rng.uniform(0.23, 7.77)
            size = self.rng.uniform(0.044, 0.17) * (0.68 if abs(x) < 1.25 else 1.4)
            self.chip(x, d, size)
        rigid.align_tangents(self.mesh)

    def point(self, x, d, rise=0.0):
        """Bend in plan and grade in elevation. Every exposed end uses the same profile."""
        turn = self.piece.turn
        t = d / LENGTH
        if self.piece.gate == -1:
            t = max(0.0, (d - 3) / 5)
        elif self.piece.gate == 1:
            t = min(1.0, d / 5)
        y = rise + self.piece.rise * (t - 0.022 * math.sin(math.tau * t))
        if turn:
            angle = turn * math.pi * d / (2 * LENGTH)
            u = x - turn * LENGTH
            return turn * LENGTH + u * math.cos(angle), y, 4 + u * math.sin(angle)
        drift = (0.0, 0.95, -0.84, 0.42, 0.95, -1.05, 0.0)[self.index]
        sway = drift * math.sin(math.pi * d / LENGTH) ** 2 * (1 - (x / 8) ** 2)
        return x + sway, y, 4 - d

    def collision(self, api):
        return snow_relief.collision(self.cells, api, extra_solids=self.rocks)

    def vertex(self, p, normal, tangent, uv):
        self.mesh.vertices.append((p, normal, tangent, 0, uv))
        return len(self.mesh.vertices) - 1

    def triangles(self, indices, detail=0):
        for lod in self.mesh.indices[: 3 - detail]:
            lod.extend(indices)

    def bank(self, d, side, rng):
        # The outer edge stays half a metre short of the turn radius.
        points = []
        for width, h in PROFILE:
            if width > 3.25 and 0 < d < LENGTH:
                h += math.sin(math.pi * d / LENGTH) * (
                    rng.uniform(-0.25, 0.42) + 0.55 * math.sin(self.index + side)
                )
            points.append(self.point(side * width, d, h))
        return points

    def bank_point(self, d, offset):
        """Sample the exact edge between bank vertices on a metre station."""
        for i, ((lo, _), (hi, _)) in enumerate(itertools.pairwise(PROFILE)):
            if lo <= abs(offset) <= hi:
                row = self.rows[d]
                a, b = (row[5 + i], row[6 + i]) if offset > 0 else (row[4 - i], row[3 - i])
                return rigid.mix(a, b, (abs(offset) - lo) / (hi - lo))
        raise ValueError(f'Tree outside bank at {offset} m')

    def surface(self, x, z):
        """Vertical intersection with the drawn ground, excluding props."""
        for j in range(0, len(self.ground_indices), 3):
            a, b, c = (self.mesh.vertices[i][0] for i in self.ground_indices[j : j + 3])
            u, v = rigid.sub(b, a), rigid.sub(c, a)
            det = u[0] * v[2] - u[2] * v[0]
            s = ((x - a[0]) * v[2] - (z - a[2]) * v[0]) / det
            t = ((z - a[2]) * u[0] - (x - a[0]) * u[2]) / det
            if min(s, t, 1 - s - t) >= -1e-6:
                return a[1] + s * u[1] + t * v[1]
        return None

    def ground(self):
        for d in range(LENGTH + 1):
            rng = random.Random(971 + self.index * LENGTH + d)
            row = self.bank(d, -1, rng)[::-1] + self.bank(d, 1, rng)
            # BFRES stores positions as half floats. Match that grid before
            # choosing collision diagonals, especially on the steep inner bends.
            self.rows.append([struct.unpack('<3e', struct.pack('<3e', *p)) for p in row])
        xs = [x for x, _ in PROFILE]
        xs = [-x for x in reversed(xs)] + xs
        for d, (a, b) in enumerate(itertools.pairwise(self.rows)):
            for col, (x0, x1) in enumerate(itertools.pairwise(xs)):
                cell = [a[col], a[col + 1], b[col + 1], b[col]]
                uv = [finish.tread_uv(x, t) for x, t in ((x0, d), (x1, d), (x1, d + 1), (x0, d + 1))]
                # On a graded bend the diagonal from the longer side at
                # the lower station to the shorter side at the higher one
                # follows the upper skin of the convex collision panel.
                # Pick the upper diagonal on the irregular banks too.
                a0, b0, c0, d0 = cell
                n = rigid.cross(rigid.sub(b0, a0), rigid.sub(c0, a0))
                if sum(x * y for x, y in zip(n, rigid.sub(d0, a0))) > 1e-8:
                    cell = cell[1:] + cell[:1]
                    uv = uv[1:] + uv[:1]
                self.ground_panel(d, col, cell, uv)
        self.ports = [(self.rows[0], 0), (self.rows[-1], self.piece.turn)]
        self.smooth_ground()

    def ground_panel(self, d, col, cell, uv):
        self.mesh.quad(*cell, None, uv=uv)
        if col in (3, 4, 5):
            self.cells.append(cell)
        else:
            self.banks.append(cell)

    def smooth_ground(self, *, skirt=True):
        """Share lighting across panels. Ports use a common ungraded normal."""
        self.ground_indices = self.mesh.indices[0].copy()
        groups = {}
        for j, (point, *_) in enumerate(self.mesh.vertices):
            groups.setdefault(point, []).append(j)
        for indices in groups.values():
            normal = rigid.unit(tuple(sum(self.mesh.vertices[j][1][k] for j in indices) for k in range(3)))
            for j in indices:
                p, _, t, sign, uv = self.mesh.vertices[j]
                self.mesh.vertices[j] = p, normal, t, sign, uv
        # Identical local slopes on both sides of each connection. At a bend
        # the end profile is rotated through a quarter turn.
        for points, heading in self.ports:
            for i, p in enumerate(points):
                a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
                dx, dz = layout.rotate(a[1] - b[1], 0, heading)
                normal = rigid.unit((dx, math.dist(a[::2], b[::2]), dz))
                for j in groups[p]:
                    _, _, t, sign, uv = self.mesh.vertices[j]
                    self.mesh.vertices[j] = p, normal, t, sign, uv

        if not skirt:
            return

        # Extend only unpaired side edges down into the surrounding forest
        # floor. Never put a skirt across an open connection.
        edges = {}
        for j in range(0, len(self.ground_indices), 3):
            a, b, c = (self.mesh.vertices[i][0] for i in self.ground_indices[j : j + 3])
            for start, end in ((a, b), (b, c), (c, a)):
                if edges.pop((end, start), None) is None:
                    edges[start, end] = True
        for port, _ in self.ports:
            for a, b in itertools.pairwise(port):
                edges.pop((a, b), None)
                edges.pop((b, a), None)
        # Roll the exposed side down to the clearing in two courses.
        # The inside of a tight bend has only half a metre of clearance
        # and a fork's remaining corners are already backed by its arms.
        rim = {}
        for d, row in enumerate(self.rows):
            angle = self.piece.turn * math.pi * d / (2 * LENGTH)
            for side, index in ((-1, 0), (1, -1)):
                if side == self.piece.turn:
                    continue
                x, y, z = row[index]
                bulge = math.sin(math.pi * d / LENGTH) * math.cos(1.7 * d + self.index)
                ledge, foot = [
                    (
                        x + width * side * math.cos(angle),
                        y - drop,
                        z + width * side * math.sin(angle),
                    )
                    for width, drop in (
                        (3.35 + 0.53 * bulge, 3.8 + 0.48 * bulge),
                        (5.5, 12),
                    )
                ]
                rim[row[index]] = ledge, foot, d
        for a, b in edges:
            if a in rim and b in rim:
                ledge, foot, steps = zip(rim[a], rim[b])
                u, v = (268 + 58 * abs(j % 8 - 4) for j in steps)
                for (p, q), (r, s), top, base in (
                    ((a, b), ledge, 10, 128),
                    (ledge, foot, 128, 245),
                ):
                    self.mesh.quad(q, p, r, s, None, uv=((v, top), (u, top), (u, base), (v, base)))
            else:
                foot = [(x, y - 12, z) for x, y, z in (a, b)]
                self.mesh.quad(b, a, *foot, None, uv=((326, 8), (268, 8), (268, 247), (326, 247)))

    def clearing(self):
        """Fold the same strip in from all four edges, with continuous UVs on the diagonals."""
        self.ports = []
        edge = PROFILE[1][0]
        self.cells.append(
            [
                (-edge, 0.0, edge),
                (edge, 0.0, edge),
                (edge, 0.0, -edge),
                (-edge, 0.0, -edge),
            ]
        )
        for heading in range(4):

            def corner(x, z, y=0.0, heading=heading):
                dx, dz = layout.rotate(x, z, heading)
                return dx, y, dz

            side = [x for x, _ in PROFILE]
            profile = [(-x, h) for x, h in reversed(PROFILE)] + list(PROFILE)
            self.ports.append(([corner(x, LENGTH, h) for x, h in profile], heading))
            self.cells.append([corner(x, z) for x, z in ((-edge, 8), (edge, 8), (edge, edge), (-edge, edge))])
            # A corner rises with min(x,z). Each side of the diagonal
            # is planar all the way to its port, including the flat lip.
            for (lo, y), (hi, h) in itertools.pairwise(PROFILE[1:]):
                self.banks.extend(
                    (
                        [
                            corner(lo, lo, y),
                            corner(8, lo, y),
                            corner(8, hi, h),
                            corner(hi, hi, h),
                        ],
                        [
                            corner(lo, lo, y),
                            corner(hi, hi, h),
                            corner(hi, 8, h),
                            corner(lo, 8, y),
                        ],
                    )
                )

            # Alternating reflection makes both sides of every diagonal
            # sample the exact same texels. The port band is symmetric.
            flip = -1 if heading % 2 else 1

            def tile(coords, flip=flip, corner=corner):
                points = [corner(x, z, h) for x, z, h in coords]
                uv = [finish.tread_uv(flip * x, LENGTH - z) for x, z, _ in coords]
                if len(points) == 4:
                    self.mesh.quad(*points, None, uv=uv)
                else:
                    n = rigid.unit(
                        rigid.cross(
                            rigid.sub(points[1], points[0]),
                            rigid.sub(points[2], points[0]),
                        )
                    )
                    self.triangles([self.vertex(p, n, (1.0, 0.0, 0.0), tex) for p, tex in zip(points, uv)])

            for (x0, h0), (x1, h1) in itertools.pairwise(profile):
                tile(
                    [
                        (x0, LENGTH, h0),
                        (x1, LENGTH, h1),
                        (x1, side[-1], h1),
                        (x0, side[-1], h0),
                    ]
                )
            tile([(-side[0], side[0], 0.0), (side[0], side[0], 0.0), (0.0, 0.0, 0.0)])
            for i, (z0, z1) in enumerate(itertools.pairwise(side)):
                # Match all ten vertices of a path end, including the two
                # placed at the edges of the worn tread.
                row = [(-x, h) for x, h in reversed(PROFILE[: i + 1])] + list(PROFILE[: i + 1])
                for (x0, h0), (x1, h1) in itertools.pairwise(row):
                    tile([(x0, z1, h0), (x1, z1, h1), (x1, z0, h1), (x0, z0, h0)])
                h0, h1 = PROFILE[i][1], PROFILE[i + 1][1]
                tile([(-z1, z1, h1), (-z0, z1, h0), (-z0, z0, h0)])
                tile([(z0, z1, h0), (z1, z1, h1), (z0, z0, h0)])
        self.smooth_ground()

    def stone(self, x, d, w, depth, h, detail):
        """Eroded shoulders, a chipped seam and an uneven crown with shared surface normals."""
        rng = self.rng
        n = (24, 16, 12)[detail]
        phase, bedding = rng.uniform(-math.pi, math.pi), rng.uniform(-0.2, 0.2)
        lean = rng.uniform(-0.19, 0.19)
        slope = rng.uniform(-0.16, 0.16)
        # Side profile from buried skirt to crown. The recess just above
        # the waist breaks up vertical faces even under flat ambient light.
        profile = (
            (0.82, -0.84),
            (0.98, -0.22),
            (1.0, 0.08),
            (1.04, 0.25),
            (1.00, 0.39),
            (0.94, 0.44),
            (1.01, 0.50),
            (0.97, 0.64),
            (0.84, 0.80),
            (0.69, 0.90),
            (0.46, 0.965),
            (0.23, 1.0),
        )
        if detail:
            profile = (
                profile[0],
                profile[1],
                profile[3],
                profile[6],
                profile[8],
                profile[9],
                profile[10],
                profile[11],
            )

        def point(u, v, y):
            if detail:
                return self.point(x + u * w, d + v * depth, y * h)
            # Turn the rock with the bank without stretching its uphill edge.
            angle = self.piece.turn * math.pi * d / (2 * LENGTH)
            a, b, c = self.point(x, d, y * h)
            return (
                a + u * w * math.cos(angle) + v * depth * math.sin(angle),
                b,
                c + u * w * math.sin(angle) - v * depth * math.cos(angle),
            )

        angles = [math.tau * i / n + phase for i in range(n)]
        rings = []
        for j, (radius, elevation) in enumerate(profile):
            ring = []
            for t in angles:
                # Broad sheared planes with smaller fractured edges. Perturb
                # each ring independently but keep the same fault directions.
                r = radius * (
                    1
                    + 0.085 * math.cos(3 * t + phase)
                    - 0.067 * math.cos(4 * t - 0.4 * elevation)
                    + 0.049 * math.sin(7 * t + 1.4 * elevation)
                    + rng.uniform(-0.035, 0.035)
                )
                u, v = r * math.cos(t), r * math.sin(t)
                y = (
                    elevation
                    + u * slope
                    + v * bedding
                    + radius * (0.056 * math.cos(3 * t - phase + elevation) + rng.uniform(-0.026, 0.026))
                )
                ring.append(point(u + lean * elevation, v + u * bedding, y))
            rings.append(ring)
        summit = point(lean, 0.0, 1.026)
        cap = len(profile) - 4
        # Flat stones use a radial projection. The tall outcrops use
        # two reflected strips that meet at the same texels all the way
        # from skirt to summit, avoiding a separate cut around the cap.
        spans = (0.50, 0.485, 0.46, 0.41, 0.34, 0.26, 0.17, 0.085)
        levels = (
            1.0,
            0.94,
            0.80,
            0.68,
            0.60,
            0.56,
            0.52,
            0.43,
            0.32,
            0.22,
            0.14,
            0.067,
        )
        width = n if detail else n // 2
        for start in range(0, n, width):
            rows = []
            for j, ring in enumerate(rings):
                row = []
                for k in range(width + 1):
                    i = (start + k) % n
                    across = rigid.sub(ring[(i + 1) % n], ring[i - 1])
                    above = rings[j + 1][i] if j + 1 < len(rings) else summit
                    up = rigid.sub(above, rings[max(j - 1, 0)][i])
                    normal = rigid.unit(rigid.cross(across, up))
                    if detail:
                        uv = panel(
                            finish.ROCK,
                            0.5 + spans[j] * math.cos(angles[i]),
                            0.5 + spans[j] * math.sin(angles[i]),
                        )
                    else:
                        u = (k / width - 0.5) * min(1.0, profile[j][0] * 1.3)
                        uv = panel(finish.ROCK, 0.5 + (-u if start else u), levels[j])
                    row.append(self.vertex(ring[i], normal, (1.0, 0.0, 0.0), uv))
                rows.append(row)
            peak = self.vertex(
                summit,
                (0.0, 1.0, 0.0),
                (1.0, 0.0, 0.0),
                panel(finish.ROCK, 0.5, 0.5 if detail else 0.0),
            )
            for lod, indices in enumerate(self.mesh.indices):
                step = 1 << lod
                if detail and lod == 2:
                    continue
                for lower, upper in itertools.pairwise(rows[::step]):
                    for i in range(0, width, step):
                        k = i + step
                        indices.extend((lower[i], lower[k], upper[k], lower[i], upper[k], upper[i]))
                crown = rows[::step][-1]
                for i in range(0, width, step):
                    indices.extend((peak, crown[i], crown[i + step]))

        # Keep a lean convex physical proxy, sampling the actual visible skin.
        hull = [p for j in (0, 2, cap, cap + 2) for p in rings[j][:: max(2, n // 8)]]
        self.rocks.append((hull + [summit], w * depth * h * 3.0))
        self.shadows.append((x, d, w * 1.45, depth * 1.55, 0.78))

    def chip(self, x, d, radius):
        # A low, chipped pyramid with an off-centre peak.
        rng = self.rng
        a = rng.uniform(0.0, math.tau)
        start = self.vertex(
            self.point(x, d, radius * 0.46),
            (0.0, 1.0, 0.0),
            (1.0, 0.0, 0.0),
            (362, 136),
        )
        for i in range(5):
            angle = a + math.tau * i / 5
            u, v = math.cos(angle), math.sin(angle)
            p = self.point(x + radius * u, d + 0.74 * radius * v, -0.018)
            self.vertex(
                p,
                (0.8 * u, 0.6, -0.8 * v),
                (1.0, 0.0, 0.0),
                (362 + 65 * u, 136 + 65 * v),
            )
        for i in range(5):
            self.triangles([start, start + 1 + i, start + 1 + (i + 1) % 5], 2)
        self.shadows.append((x, d, radius * 1.5, radius * 1.27, 0.63))

    def root(self, side, d, drift, length):
        def runner(start, end, radius, count, detail):
            points = []
            for i in range(count + 1):
                t = i / count
                x, s = rigid.mix(start, end, t)
                x += 0.061 * math.sin(11 * t)
                s += (0.15 * math.sin(6 * t) + 0.095 * math.sin(14 * t)) * side
                r = radius * (1.0 - t * 0.77) * self.rng.uniform(0.8, 1.19)
                y = r * (0.24 * math.sin(10 * t) - 0.18)
                if i == count or (not i and detail == 1):
                    y -= r * 1.54
                points.append((x, s, r, self.point(x, s, y)))
                self.shadows.append((x, s, r * 1.62 + 0.115, r * 1.72 + 0.05, 0.68))
            rows = []
            for i, (_, _, r, p) in enumerate(points):
                tangent = rigid.unit(rigid.sub(points[min(i + 1, count)][3], points[max(i - 1, 0)][3]))
                lateral = rigid.unit(rigid.cross(tangent, (0.0, 1.0, 0.0)))
                up = rigid.cross(lateral, tangent)
                row = []
                for j in range(9):
                    a = (j / 8 - 0.5) * math.pi * 1.35
                    normal = tuple(u * math.cos(a) + v * math.sin(a) for u, v in zip(up, lateral))
                    q = tuple(c + r * k for c, k in zip(p, normal))
                    row.append(self.vertex(q, normal, tangent, panel(finish.BARK, i / count, j / 8)))
                if rows:
                    for k in range(8):
                        a, b = rows[-1][k : k + 2]
                        e, c = row[k : k + 2]
                        self.triangles([a, b, c, a, c, e], detail)
                rows.append(row)
            if detail == 1:
                for k in range(0, count, 2):
                    hull = [self.mesh.vertices[i][0] for row in rows[k : k + 3] for i in row]
                    self.rocks.append((hull, math.prod(max(v) - min(v) for v in zip(*hull)) * 0.5))
            return points

        path = runner((2.71 * side, d), ((2.4 - length) * side, d + drift), 0.174, 12, 1)
        for i, direction in ((4, -1), (8, 1)):
            x, s, r, _ = path[i]
            runner((x, s), (x - 0.84 * side, s + direction * 0.75), r * 0.62, 6, 2)

    def gate(self):
        # The exit sensor is just in front of this shaded fissure.
        end = self.piece.gate == 1
        d = 8 if end else 0
        sign = 1 if end else -1

        def point(x, y, depth):
            return self.point(x, d + sign * depth, y)

        lip = [
            (-1.32, 0.0),
            (-1.05, 1.52),
            (-0.83, 2.35),
            (-0.36, 2.47),
            (0.53, 2.31),
            (0.98, 1.82),
            (1.19, 0.67),
            (1.23, 0.0),
        ]
        outer = [
            (-5.0, -0.46),
            (-4.3, 2.48),
            (-2.87, 3.92),
            (-1.17, 4.52),
            (0.81, 4.04),
            (2.28, 3.94),
            (4.5, 2.63),
            (5.0, -0.5),
        ]
        front = [point(x, y, 0.0) for x, y in lip]
        ridge = [point(x, y, -self.rng.uniform(0.1, 0.94)) for x, y in outer]
        back = [point(x * 0.91 + 0.39, y, 3.1) for x, y in lip]

        def face(points, rect):
            uv = [panel(rect, u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
            self.mesh.quad(*points, None, uv=uv, flip=not end)

        for i in range(7):
            j = i + 1
            face((front[i], front[j], ridge[j], ridge[i]), finish.ROCK)
            face((front[j], front[i], back[i], back[j]), finish.CAVE)
        face((front[0], front[-1], back[-1], back[0]), finish.CAVE)
        face(
            [point(x, y, 3.12) for x, y in ((-2.0, -0.8), (2.0, -0.8), (2.0, 3.0), (-2.0, 3.0))],
            finish.DARK,
        )
        # One painted trail blaze on a standing stone at the mouth.
        face(
            [point(x, y, -0.55) for x, y in ((1.08, -0.1), (1.7, -0.1), (1.62, 1.81), (1.12, 1.97))],
            finish.ROCK,
        )
        face(
            [point(x, y, -0.57) for x, y in ((1.19, 1.23), (1.54, 1.23), (1.54, 1.5), (1.19, 1.5))],
            finish.BLAZE,
        )


def forest_floor(stamps, sections, meadow, *, snow_origin=0):
    """Continuous scenery in the hollows between trails and beyond the crest.

    Each sampled station limits how high the background can rise toward
    the trail. The skirt of every bank extends below this visual surface.
    """
    spine = []
    for stamp in stamps:
        if stamp.piece.clearing:
            spine.append(stamp.origin)
        else:
            section = sections[stamp.piece]
            spine.extend(stamp.world(section.point(0, d)) for d in range(LENGTH + 1))

    def axis(k):
        values = [p[k] for p in spine]
        return range(4 * math.floor(min(values) / 4) - 36, 4 * math.ceil(max(values) / 4) + 37, 4)

    xs, zs = axis(0), axis(2)
    origin = [(xs[0] + xs[-1]) * 0.5, layout.BASE, (zs[0] + zs[-1]) * 0.5]
    mesh = rigid.Mesh()
    points = {}
    for x in xs:
        for z in zs:
            ceiling = min(h + 0.52 * math.hypot(x - u, z - v) for u, h, v in spine)
            swell = math.sin(0.15 * x + 0.21 * z) + 0.6 * math.cos(0.36 * x - 0.09 * z)
            height = min(ceiling - 5.25, layout.BASE + 12.0 + 2.0 * swell)
            points[x, z] = rigid.sub((x, meadow(x, z, height), z), origin)
    for x, u in itertools.pairwise(xs):
        for z, v in itertools.pairwise(zs):
            keys = [(x, v), (u, v), (u, z), (x, z)]
            uv = [finish.valley_uv(a, b - snow_origin) for a, b in keys]
            mesh.quad(*(points[k] for k in keys), None, uv=uv)
    rigid.align_tangents(mesh)
    return mesh, origin
