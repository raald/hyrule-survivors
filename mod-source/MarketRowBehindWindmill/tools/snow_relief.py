"""Wind-shaped snow. Each visible patch and its supporting solid share four corners."""
from bisect import bisect_right
from collections import defaultdict
import math

import snow_models as art

# Keep grid lines in common at the open ends of shelves and the east pass.
WEST = (-76,-70,-64,-59,-54,-48,-42,-37,-33,-27,-22,-17,-12,-7,-2,3,8,14,19,23,27,31,37,42,46,51,57,63,69,76)
EAST = (76,81,86,91,96,101,106,112,118,123,128,134,140,146,151,155,161,168)
ROWS = (-119,-113,-106,-100,-96,-92,-87,-81,-75,-69,-63,-58,-54,-49,-44,-39,-33,-28,-22,-16,-11,
        -7,-2,4,9,14,19,24,29,34,41,45,51,56,62,67,74,81,87,92,98,103,107,111,116,121,127,134)
FIELD = 'SnowMountain_Snowfield'


def interval(keys, value):
    if not keys[0] <= value <= keys[-1]:
        raise ValueError(f'Outside snow grid at {value}')
    i = min(len(keys)-2, bisect_right(keys,value)-1)
    return keys[i],keys[i+1]


def footing(x,z):
    # Level ground at the foot and summit, the three doors and the seats. The court,
    # lookout and the paths between the buildings still rise and fall.
    return ((-33<=x<=-22 and 116<=z<=121) or (19<=x<=27 and -106<=z<=-100) or
            (14<=x<=19 and -113<=z<=-100) or  # blue-fire pedestal and bottle approach
            (123<=x<=140 and (-44<=z<=-33 or -7<=z<=9)) or
            (155<=x<=168 and -39<=z<=-28) or
            (134<=x<=140 and -28<=z<=-22) or (128<=x<=134 and -16<=z<=-11))


def drift(x,z):
    if footing(x,z):
        return 0.
    # A long swell crossed by two shorter wind ridges. The pass is
    # sheltered. Let some of the long waves reach the village court.
    scale = .42 if x>=118 else .83 if x>=76 else 1.
    return scale*(1.46*math.sin(.149*x+.064*z+.63*math.cos(.11*z))
                  + 1.18*math.cos(.182*z-.061*x+.45*math.sin(.17*x))
                  + .56*math.sin(.27*x+.223*z) + .29*math.cos(.386*z-.19*x))


class Sheet:
    def __init__(self, xs, north, south, base, *, uphill_z=False):
        self.xs = xs
        self.zs = tuple(z for z in ROWS if north <= z <= south)
        self.base = {(x,z):base(x,z) for x in xs for z in self.zs}
        self.uphill_z = uphill_z

    def edges(self):
        for i,x in enumerate(self.xs):
            for j,z in enumerate(self.zs):
                if i:
                    yield (self.xs[i-1],z), (x,z), .26 if self.uphill_z else .54
                if j:
                    yield (x,self.zs[j-1]), (x,z), .54 if self.uphill_z else .26

    def cell(self, x, z):
        a,b = interval(self.xs,x)
        c,d = interval(self.zs,z)
        points = [(a,c),(a,d),(b,d),(b,c)]
        # A convex hull connects the higher of the two opposite pairs.
        # Rotate the visible quad so its triangles use that same diagonal.
        if self.heights[a,c]+self.heights[b,d] < self.heights[a,d]+self.heights[b,c]:
            points = points[1:]+points[:1]
        return [(u,self.heights[u,v],v) for u,v in points]

    def surface(self,x,z):
        p,q,r,s = self.cell(x,z)
        u = (x-p[0])/(r[0]-p[0])
        v = (z-p[2])/(r[2]-p[2])
        along_x,along_z = (q,s) if p[0]!=q[0] else (s,q)
        edge = along_x if u>v else along_z
        return p[1]*(1.-max(u,v)) + edge[1]*abs(u-v) + r[1]*min(u,v)

    def cells(self,xs,zs):
        for x in xs[:-1]:
            for z in zs[:-1]:
                yield self.cell(x,z)


# First and last low vertex, row and floor elevation. A pair of
# vertices cuts an elongated pool, a single one a pocket in the slope.
POOLS = {
    'Brook': (-17,-12,98,64.9),
    'Glen': (-54,-48,107,63.25),
    'Spring': (46,46,81,71.45),
    'Fork': (-27,-22,62,76.8),
    'Gallery': (-17,-12,9,104.),
    'Bend': (46,51,-49,128.),
    'Balcony': (-54,-54,-33,154.5),
    'Spur': (-42,-42,-75,161.75),
    'Crown': (51,51,-100,189.75),
}


def bank(sheets, offsets):
    """Anchor a low bed and a ring of dry vertices before relaxing the slopes."""
    fixed = {p for p in offsets if footing(*p)}
    # Short terraces on the western loops and a shelf in the summit cleft give
    # the chests and frozen eye a level footing.
    for sheet,xs,zs,y in ((sheets[0],(-64,-59),(87,92),69.25),
                          (sheets[2],(-48,-42),(-49,-44),154.5),
                          (sheets[-3],(37,42),(-106,-100),189.25)):
        for x in xs:
            for z in zs:
                offsets[x,z] = y - sheet.base[x,z]
                fixed.add((x,z))
    for left,right,z,y in POOLS.values():
        sheet, = (s for s in sheets if (left,z) in s.base)
        i,j,k = WEST.index(left), WEST.index(right), ROWS.index(z)
        for x in WEST[i-1:j+2]:
            for v in ROWS[k-1:k+2]:
                p = (x,v)
                bed = v==z and left<=x<=right
                lip = min(1.22, .26*math.hypot(x-max(left,min(x,right)), v-z))
                offsets[p] = y - sheet.base[p] + (0. if bed else lip*(.89+.10*math.sin(x+v)))
                fixed.add(p)
    return fixed


def sculpt(sheets):
    # Limit the *combined* grade. Applying noise after setting the slopes
    # can make a short stretch of an otherwise walkable hill impassable.
    offsets = {p:drift(*p) for sheet in sheets for p in sheet.base}
    fixed = bank(sheets, offsets)
    edges = [(p,q,math.dist(p,q)*grade, sheet.base[q]-sheet.base[p])
             for sheet in sheets for p,q,grade in sheet.edges()]
    for _ in range(256):
        worst = 0.
        for p,q,limit,rise in edges:
            delta = rise + offsets[q]-offsets[p]
            error = delta-max(-limit,min(limit,delta))
            if abs(error)<.0001:
                continue
            worst = max(worst,abs(error))
            if p in fixed and q in fixed:
                raise ValueError(f"Incompatible mountain landings at {p} and {q}")
            share = 0. if p in fixed else 1. if q in fixed else .5
            offsets[p] += error*share
            offsets[q] -= error*(1.-share)
        if worst<.0001:
            break
    # Half-precision graphics positions are exact at this resolution
    # within each patch. Physics and graphics therefore meet at seams.
    for sheet in sheets:
        sheet.heights = {p:round((base+offsets[p])*64)/64 for p,base in sheet.base.items()}
        for p,q,limit in sheet.edges():
            if abs(sheet.heights[q]-sheet.heights[p])>math.dist(p,q)*limit+.02:
                raise ValueError(f'Snow grade at {p} to {q} exceeds {limit}')
    return sheets


def patches(sheets):
    # Smooth the lighting even across actor seams. Separate heights on
    # opposite sides of a cliff deliberately produce separate normals.
    rigid = art.rigid
    sums = defaultdict(list)
    for sheet in sheets:
        for cell in sheet.cells(sheet.xs,sheet.zs):
            a,b,c,d = cell
            normal = rigid.unit(rigid.cross(rigid.sub(c,a),rigid.sub(d,b)))
            for point in cell:
                sums[point].append(normal)
    normals = {p:rigid.unit([sum(axis) for axis in zip(*values)]) for p,values in sums.items()}
    uv = {(x,z):(6+250*abs(i%4-2),6+244*(j%2)) for i,x in enumerate(WEST+EAST[1:])
          for j,z in enumerate(ROWS)}

    def groups(coords):
        # Balance adjacent bodies, keeping at most 8 x 8 hulls together.
        n = len(coords)-1
        count = math.ceil(n/8)
        for k in range(count):
            yield coords[k*n//count:(k+1)*n//count+1]

    for sheet in sheets:
        for xs in groups(sheet.xs):
            for zs in groups(sheet.zs):
                origin = xs[len(xs)//2],round(sheet.surface(xs[len(xs)//2],zs[len(zs)//2])),zs[len(zs)//2]
                mesh = art.Mesh()
                cells = []
                for points in sheet.cells(xs,zs):
                    local = [rigid.sub(p,origin) for p in points]
                    cells.append(local)
                    # A dusting of powder covers the contact plane, including
                    # the seams. Keep a single solid under each snow patch.
                    visible = [(x,y+art.SURFACE_LIFT,z) for x,y,z in local]
                    mesh.quad(*visible,None,uv=[uv[x,z] for x,y,z in points])
                    for j,p in enumerate(points):
                        pos,_,tangent,sign,tex = mesh.vertices[j-4]
                        mesh.vertices[j-4] = (pos,normals[p],tangent,sign,tex)
                yield origin,mesh,cells


def solids(pieces, api):
    """Fixed convex bodies, with one combined bounding box for broad phase."""
    vector = api.fmt.f3
    zero = vector((0.,0.,0.))

    def bounds(vertices):
        axes = list(zip(*vertices))
        return art.slab([min(axis) for axis in axes],[max(axis) for axis in axes])

    def auto(box, volume):
        center = art.rigid.mix(box['min'],box['max'],.5)
        w,h,d = art.rigid.sub(box['max'],box['min'])
        return dict(Min=vector(box['min']),Max=vector(box['max']),Center=vector(center),Axis=zero,
                    Tensor=vector(((h*h+d*d)/12.,(w*w+d*d)/12.,(w*w+h*h)/12.)),Volume=volume)

    hulls = []
    for vertices,volume in pieces:
        box = bounds(vertices)
        hulls.append(dict(Vertices=[vector(v) for v in vertices],AutoCalc=auto(box,volume),
                          OffsetTranslation=zero,OffsetRotation=zero,MassDistributionFactor=1.,
                          NameHash=api.byml.U32(0),MaterialPresets=[art.POWDER]))
    box = bounds([p for vertices,_ in pieces for p in vertices])
    return box,dict(Polytope=hulls,AutoCalc=auto(box,sum(h['AutoCalc']['Volume'] for h in hulls)))


def collision(cells, api, *, extra_solids=()):
    """A metre of support under each triangle, quad or clipped patch."""
    pieces = []
    for cell in cells:
        # Planar clipped sheets have unit depth. A non-planar snow
        # quad gains a small volume along the raised diagonal.
        volume = .5*abs(sum(p[0]*q[2]-p[2]*q[0] for p,q in zip(cell,cell[1:]+cell[:1])))
        if len(cell)==4:
            a,b,c,e = (p[1] for p in cell)
            volume *= 1.+abs(a+c-b-e)/6.
        if volume<.00001:
            raise ValueError(f'Degenerate terrain patch {cell}')
        pieces.append((cell+[(x,y-1.,z) for x,y,z in cell],volume))
    return solids(pieces + list(extra_solids),api)
