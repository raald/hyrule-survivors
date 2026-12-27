"""Drystone snow houses and the Snow Gorons' courtyard."""
import math
import random

import snow_models as art

HOME = 'SnowMountain_SnowHouse'
RUIN = 'BurntMountain_Ruin'
CHARRED = 'BurntMountain_Cracked_Hearthstone_Alb'
ATLAS = 'SnowMountain_Goron_Village_Icehut_Alb'
# X, Z and clear radii come from snow_terrain.SITES. Local +Z points out the door.
HOMES = {'north': (.14, 1.), 'south': (math.pi, .92), 'east': (-.42, .78)}
CAP = (6, 5, 500, 76)
DOOR = (7, 265, 186, 239)
SLATE = (207, 265, 88, 139)
# Upper course, flanking the porch. Use the same faces for the lights.
FISSURES = {7: (309, 272, 94, 182), 10: (412, 272, 94, 182)}
GOLD = (316, 480, 178, 24)


def paint(*, winter=True):
    rng = random.Random(3917)
    noise = art.noise_field(rng)

    # Branches taper out before the edge of the stone. The warm core
    # and charred margins are on the block itself, with no second face.
    splits = (((0,105),(24,94),(37,101),(54,76),(62,79),(76,46),(94,40)),
              ((37,101),(43,118),(40,131),(52,152)),
              ((54,76),(49,58),(51,48),(38,33)))

    def fissure(x,y,base):
        u,v = (x-309,y-272) if x<408 else (506-x,454-y)
        u += 1.8*noise(.17*x,.23*y)
        v += 2.7*noise(.31*x,.19*y)
        d = 100.
        for i,line in enumerate(splits):
            for (a,b),(c,e) in zip(line,line[1:]):
                dx,dy = c-a,e-b
                t = max(0.,min(1.,((u-a)*dx+(v-b)*dy)/(dx*dx+dy*dy)))
                dist = math.hypot(u-a-dx*t,v-b-dy*t)
                d = min(d,dist*(1.+i*.6))
        if d<2.1:
            return (255,216,114)
        if d<3.6:
            return (245,123,42)
        if d<5.4:
            return (62,36,22)
        return tuple(a+(b-a)*.55*max(0.,1.-d/18.) for a,b in zip(base,(222,104,39)))

    def texel(x,y):
        grain = rng.random()-.5
        flake = noise(.105*x,.106*y)
        shade = 9*flake + 25*grain
        if y < 88:
            # Wind combs the ash into ripples. Powder is smoother and
            # gathers a blue shadow at the underside of the overhang.
            wind = noise(.017*x,.09*y+.4*flake)
            shade += 7*wind - max(0,y-57)*.86
            if winter:
                color = (211,228,237)
            else:
                color = (107,103,101)
                shade += 23*wind+13*grain-36*max(0.,flake)
        elif y < 256 or (x>=304 and y<470):
            crack = y>=256
            if crack:
                px,py = x,y
                x,y = int((x-304)%104*1.23),88+int((y-256)*.78)
            # Four split stone faces. Each block has a shadowed foot,
            # pale chipped arris, mineral veins and a little lichen or soot.
            u,v = x%128,y-88
            vein = noise(.04*x+.3*flake,.023*y)
            d = min(u,128-u,v,168-v)+4*vein+2*flake
            base = (118,100,131,109)[x//128]
            color = (base-8,base+4,base+13) if winter else (base-19,base-27,base-30)
            shade += 24*vein + 12*noise(.089*x,.062*y) + 10*grain
            shade -= 42*max(0.,1-d/8) + max(0.,v-121)*.58
            shade += 26*max(0.,1-abs(d-10)/4.)
            shade -= 38*max(0.,1-abs(vein)*24)*max(0.,flake+.2)
            if winter and v < 9 + 12*vein+6*flake:
                color = (181,202,214)
            if crack:
                color = fissure(px,py,color)
        elif x < 200:
            # Mismatched vertical boards, nails, a narrow iron latch and
            # sagging straps. Leave the centre free of heraldry.
            u,v = x-100,y-381
            wave = noise(.07*x,.015*y)
            u += 1.4*wave+.013*v
            board = sum(u>k for k in (-66,-37,-11,15,51,74))
            joint = min(abs(u-k) for k in (-66,-37,-11,15,51,74))
            color = (90,65,48) if winter else (52,39,34)
            shade += 20*noise(x*.31+.52*wave,y*.021)+8*wave+10*math.cos(board*7.9)
            shade -= max(0.,1.-joint*.42)*52
            if min(abs(v+57-.05*u),abs(v-72+.024*u))<6 or (u>44 and abs(v-13)<5):
                color = (43,47,50)
                if (u+6)%32<5 and min(abs(v+57-.05*u),abs(v-72+.024*u))<2.8:
                    color = (153,116,79)
            if not winter:
                shade -= .16*max(0.,v)+max(0.,.4-wave)*21
        elif x<304 and y>=414:
            # Faded lower blades and streaks of rime, shared by the tufts.
            buff = (133,114,80) if x%13<7 else (104,93,74)
            t = max(0.,min(1.,(454-y+17*flake+13*math.cos(x*.24))*.06))
            color = [a*(1-t)+b*t for a,b in zip(buff,(214,226,233))]
            shade += 13*math.cos(1.7*x)
        elif x<304:
            color = (70,79,89) if winter else (69,55,47)
            shade += 15*noise(.05*x,.05*y)+16*grain
            shade -= 22*max(0.,1-min(abs(x-207),abs(x-295))/6.)
        else:
            color = (99,83,65) if winter else (55,46,43)
        return tuple(max(0,min(255,round(c+shade))) for c in color)

    return [[texel(x,y) for x in range(512)] for y in range(512)]


def house(*, winter=True):
    """The same old corbelled masonry on both maps, with a wind-loaded winter cap."""
    mesh = art.Mesh()

    def panel(points, tex, detail=0):
        x,y,w,h = tex
        mesh.quad(*points,None,detail,uv=((x,y+h),(x+w,y+h),(x+w,y),(x,y)))

    def rim(x,z,h,r,n):
        return [(x+r*math.cos(math.tau*i/n),h,z-r*math.sin(math.tau*i/n)) for i in range(n)]

    def cap(row, center, tex, detail=0):
        for i in range(0,len(row),2):
            panel((center,row[i],row[i+1],row[(i+2)%len(row)]),tex,detail)

    # Four staggered courses of individual dressed boulders. Keep the
    # recessed backing continuous behind the joints, even at far LOD.
    rng = random.Random(7836)
    count = 12

    def stone(i):
        return (3+128*(i%4),92,122,158)

    def course(j,u):
        h,r = ((-.53,3.98),(.52,3.93),(1.38,3.83),(2.18,3.64),(2.9,3.22))[j]
        t = math.tau*u/count
        r += .075*math.cos(3*t-.6*j)
        h += .087*math.sin(3*t+.57*j) - .035*j*math.sin(t)
        return r*math.cos(t),h,-r*math.sin(t)

    for j in range(4):
        for i in range(count):
            panel((course(j,i),course(j,i+1),course(j+1,i+1),course(j+1,i)),stone(i+3*j))
            # Sink the portal into the masonry instead of drawing unseen
            # stones through the timber porch.
            if i in ((8,9) if j%2==0 else (8,)):
                continue
            u = i+.5*(j%2)
            def corner(row,t):
                x,y,z = course(row,t)
                return x*1.013,y,z*1.013
            back = [corner(j,u),corner(j,u+1),corner(j+1,u+1),corner(j+1,u)]
            front_stone = []
            reach = rng.uniform(.14,.28)
            for k,vertex in enumerate(back):
                p = art.rigid.mix(vertex,back[k^1],rng.uniform(.021,.065))
                x,y,z = art.rigid.mix(p,back[3-k],rng.uniform(.048,.12))
                swell = 1.+(reach+rng.uniform(-.041,.041))/math.hypot(x,z)
                front_stone.append((x*swell,y,z*swell))
            tex = FISSURES[i] if j==2 and i in FISSURES else stone(3*i+j)
            panel(front_stone,tex,1)
            for k in range(4):
                if j==0 and k==1:
                    continue  # underside below the footing
                panel((back[k-1],back[k],front_stone[k],front_stone[k-1]),
                      stone(i+j) if k==3 else SLATE,2 if k==3 else 1)

    # Roll a deep snow cornice over the last row. Ash clings much
    # closer to the same domed stone roof, broken away by the flue.
    prev = [course(4,i) for i in range(count)]
    for j,(r,h) in enumerate(((3.67,2.83),(3.55,3.21),(2.67,3.96),(1.55,4.42))):
        row = []
        for i in range(count):
            t = math.tau*i/count
            depth = .19+.095*math.cos(3*t-.36)+.11*math.sin(2*t+j)
            radius = r+(.15 if winter else -.08)+.12*math.sin(5*t+j)
            y = h+(.95 if winter else .4)*depth*(1.6 if j else -1.)-.18*math.cos(t-2.8)
            row.append((radius*math.cos(t)-.05*j,y,-radius*math.sin(t)+.05*j))
        for i in range(count):
            panel((prev[i-1],prev[i],row[i],row[i-1]),(4+123*(i%4),5,122,75))
        prev = row
    cap(prev,(-.29,4.98 if winter else 4.64,.13),CAP)

    # Crooked voussoirs and an overhanging drip edge above a recessed door.
    def arch(r,z):
        row = [(-r,-.52,z)]
        for i in range(9):
            t = i*math.pi/8
            wear = (0.,-.08,.075,-.11,.04,.055,-.095,.035,0.)[i]
            span = r + wear*(r-1.19)*1.8
            hood_snow = .26*math.sin(t)*(r-1.19) if winter else 0.
            row.append((-.09*math.sin(t)-span*math.cos(t),
                        1.41+span*math.sin(t)+hood_snow+.06*math.cos(t),z+wear))
        return row+[(r,-.52,z)]
    hood = [arch(r,z) for r,z in ((1.85,1.75),(1.76,5.08),(1.57,5.28),(1.19,5.28),(1.19,4.97))]
    for j,(a,b) in enumerate(zip(hood,hood[1:])):
        for i in range(10):
            panel((a[i],b[i],b[i+1],a[i+1]), CAP if j<2 and 1<i<8 else SLATE)
            if j==2 and 0<i<9:
                corners = (a[i],b[i],b[i+1],a[i+1])
                inset = []
                for k,p in enumerate(corners):
                    x,y,z = art.rigid.mix(p,corners[3-k],.052)
                    inset.append((x,y,z+.055+.08*(i%3)+.03*(k%2)))
                panel(inset,stone(i),1)
                for k in range(4):
                    panel((corners[k-1],corners[k],inset[k],inset[k-1]),SLATE,1)
    door = hood[-1]
    def front(points):
        mesh.quad(*points,None,uv=[(100+72*x,504-90*max(0.,y)) for x,y,z in points])

    front((door[0],door[-1],door[-2],door[1]))
    for i in (1,3,5,7):
        front(((0.,1.41,4.97),door[i+2],door[i+1],door[i]))

    # Tilted flue with a chipped collar and a collapsed rim on the burnt side.
    chimney = [rim(-1.5,-.83,y,r,6) for y,r in ((3.45,.54),(5.18,.43),(5.26,.59),
                                                 (5.49,.59),(5.58,.53))]
    for j,row in enumerate(chimney):
        for i,(x,y,z) in enumerate(row):
            broken = (0.,.1,.42,.55,.09,0.)[i] if not winter else -.05
            row[i] = x-.062*j, y-broken*max(0,j-2)/2, z+.032*j
    for j,(a,b) in enumerate(zip(chimney,chimney[1:])):
        for i in range(6):
            k = (i+1)%6
            panel((a[i],a[k],b[k],b[i]),(SLATE,GOLD,SLATE,CAP)[j])
    cap(chimney[-1],(-1.75,5.76 if winter else 5.08,-.70),CAP)

    # Inscribe the body in the round walls. Leave the sides of each porch
    # walkable and step the collision back above shoulder height.
    slab = art.slab
    boxes = [slab((-x,-.4,-z),(x,h,z)) for x,z,h in
             ((3.9,1.26,1.6),(3.42,2.3,1.84),(2.3,3.42,1.84),(1.26,3.9,1.6),
              (2.79,2.1,2.88),(2.1,2.79,2.88),(2.,2.,3.59),(1.24,1.24,4.37))]
    boxes.extend((slab((-1.66,-.4,2.),(1.66,1.96,5.17)),slab((-1.16,1.8,2.),(1.16,2.97,5.13))))
    return mesh, boxes


def settle(sites, surface, put, native, place_at, city):
    for site,(yaw,scale) in HOMES.items():
        x,z,_ = sites[site]
        put(HOME,(x,surface(x,z),z),(scale,)*3,(0.,yaw,0.))

    # Use small groups of the city's own furnishings by the thresholds.
    # Standalone fixed props have no story links, drops or break events.
    for number, group in (
        (14, [(134,-34,.84,.15),(128,-4,.79,2.8),(161,-30,.86,2.1)]),
        (16, [(135.3,-34.3,1.,.04),(129.1,-4.5,.87,2.9),(161.9,-31.2,.72,1.8)]),
        (20, [(126.1,-34.7,.93,.92),(136,-5,1.06,2.0),(153.5,-32,.96,-.3)]),
        (37, [(125.5,-36.4,.95,1.22),(138.1,-4,.86,-.8)]),
        (47, [(140.3,-26.,1.,.54),(127.9,-13.1,1.,.82),(155.9,-26.,1.,1.4)]),
    ):
        name = native(f'GoronProp{number}',f'Land_Goron_Prop_A_{number:02}','GoronCity_Adult')
        for x,z,scale,yaw in group:
            place_at(name,x,z,surface(x,z)-.06,scale,yaw)

    # Keep the native offsets and rotations of the five rock sirloins
    # heaped in and around a single bowl, including those lying on edge.
    vessel = native('GoronBowl','Land_Goron_Prop_A_24','GoronCity_Adult')
    food = native('RockSirloin','Obj_DodongoCave_MeatRock_A_01','GoronCity_Adult',solid=False)
    dish = next(r for r in city if r['Hash']==15671200439635562377)
    pieces = [r for r in city if r['Gyaml']=='Obj_DodongoCave_MeatRock_A_01'
              and math.dist(r['Translate'],dish['Translate']) < 1.]
    if dish['Gyaml'] != 'Land_Goron_Prop_A_24' or len(pieces)!=5:
        raise ValueError('Unexpected Goron City food arrangement')
    for x,z in ((136.25,-25.1),(131.75,-10.7)):
        center = (x,surface(x,z)+.035,z)
        put(vessel,center,angles=dish['Rotate'])
        for r in pieces:
            p = [a+b-c for a,b,c in zip(center,r['Translate'],dish['Translate'])]
            put(food,p,angles=r['Rotate'])


def fields(put, native, place_at, surface):
    """Small remnants of the scarecrow plots in two sheltered pockets."""
    import snow_scrub as scrub

    field = 'HyruleField_Adult'
    fence = native('FarmFence','Land_LakeHrl_FarmFence_A_01',field)
    stack = native('FarmStack','Land_LakeHrl_FarmProp_A_01',field)
    grass = native('FieldGrass','Obj_Plant_Grass_A_04',field,layer='Static',solid=False)
    rng = random.Random(4789)
    # The field props and rail were authored on a common origin. Sink
    # their feet into powder and follow the fall of the ground together.
    plots = ((-35.3,115.6,1.31,.84),(-19.8,109.9,.25,.78),
             (121.,-17.5,1.22,.84),(146.,-11.2,.23,.91),(146.,-24.8,-.4,.74))
    for i,(x,z,yaw,scale) in enumerate(plots):
        c,s = math.cos(yaw),math.sin(yaw)
        def local(dx,dz):
            return x+dx*c+dz*s,z-dx*s+dz*c
        rise = surface(*local(1.,0.))-surface(*local(-1.,0.))
        turn = (0.,yaw,max(-.22,min(.22,math.atan(.5*rise))))
        origin = x,surface(x,z)-.045,z
        put(fence,origin,(scale,)*3,turn)
        if i!=2:
            put(stack,origin,(scale,)*3,turn)
        # A broken, shorter return rail, with a gap between the plots.
        if i in (1,3):
            u,v = local(2.36,-.16)
            place_at(fence,u,v,surface(u,v)-.39,.72,yaw+.54)
        for j in range(18):
            u,v = local(rng.uniform(-2.2,2.17),rng.uniform(.57,2.52)*(-1 if i==4 else 1))
            amount = rng.uniform(.57,1.05)
            angle = rng.uniform(-math.pi,math.pi)
            if j%3:
                place_at(grass,u,v,surface(u,v)-.037,(amount,1.37*amount,amount),angle)
            else:
                plant = scrub.JUNIPER if j==3 else scrub.GRASS if j%2 else scrub.HEATH
                depth = .025 if plant==scrub.GRASS else 0.
                put(plant,(u,surface(u,v)-depth,v),(amount*.86,)*3,(0.,angle,0.))
