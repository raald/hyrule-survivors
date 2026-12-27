"""Small patches of wind-bent grass and bare wood at sheltered edges."""
import math
import random

import snow_models as art
import snow_village

GRASS = 'SnowMountain_WinterGrass'
BRUSH = 'SnowMountain_Scrub'


def tuft():
    rng = random.Random(672)
    mesh = art.Mesh()
    # Bent double-sided ribbons in little fans with a few taller seed heads.
    for i in range(39):
        angle = i*2.4+rng.uniform(-.36,.36)
        c,s = math.cos(angle),math.sin(angle)
        radius = rng.uniform(.03,.31)
        length = rng.uniform(.48,.96)-radius
        width = rng.uniform(.014,.036)
        bend = rng.uniform(.08,.39)
        offset = 211+(i*13)%70
        def blade(t, side):
            x = radius+bend*t*t
            w = side*width*(1.12-t)
            return (x*c-w*s+.16*t*t, -.16+length*t, x*s+w*c)

        for j in range(3):
            a,b = j/3,(j+1)/3
            points = (blade(a,-1),blade(a,1),blade(b,1),blade(b,-1))
            uv = [(offset+x,497-76*t) for x,t in ((0,a),(8,a),(8,b),(0,b))]
            for back in (False,True):
                mesh.quad(*points,None,int(i>=22),uv=uv,flip=back)
    return mesh


def shrub():
    rng = random.Random(237)
    mesh = art.Mesh()
    rigid = art.rigid

    def branch(a,b,width,tip,detail):
        direction = rigid.unit(rigid.sub(b,a))
        first = rigid.unit(rigid.cross(direction,(0.,0.,1.)))
        second = rigid.cross(direction,first)
        def point(end,r,t):
            return tuple(v+r*(math.cos(t)*i+math.sin(t)*j) for v,i,j in zip(end,first,second))
        for i in range(4):
            t,u = i*math.pi/2,(i+1)*math.pi/2
            # Snow collects on the upper side of the spreading branches.
            frost = (math.cos(t+.78)*first[1]+math.sin(t+.78)*second[1])>.47
            x,y,w,h = art.SNOW if frost else art.BARK
            mesh.quad(point(a,width,t),point(a,width,u),point(b,tip,u),point(b,tip,t),
                      None,detail,uv=((x,y+h),(x+w,y+h),(x+w,y),(x,y)))

    for i in range(9):
        angle = i*2.4
        reach = rng.uniform(.38,.93)
        height = rng.uniform(1.,1.75)-.4*reach
        def stem(t,extra=0.,twist=0.):
            r = reach*t+extra
            return (.15*t+r*math.cos(angle+twist),height*t-.16,r*math.sin(angle+twist))
        foot,knot,fork,tip = stem(0.),stem(.36,.03,.17),stem(.68,-.08,-.13),stem(1.,.04,.12)
        branch(foot,knot,.05,.035,0)
        branch(knot,fork,.035,.025,0)
        branch(fork,tip,.025,.006,0)
        branch(fork,stem(.91,.18,-.36),.022,.004,0)
        branch(knot,stem(.67,.14,.53),.025,.006,1)
        branch(rigid.mix(fork,tip,.55),stem(1.09,-.13,-.12),.014,.003,1)
    return mesh


def plant(install, put, surface, clearance, scree):
    install(GRASS,tuft(),atlas=snow_village.ATLAS,painter=snow_village.paint)
    install(BRUSH,shrub())
    rng = random.Random(6241)
    # Tuck the fuller groups against the banks, away from cave mouths,
    # flags, houses and the middle of the snow runs. Thin out above 155 m.
    for x,z in ((-38,113),(-22,110),(-55,96),(-8,97),(14,87),(-33,79),
                (34,77),(-61,70),(-9,69),(5,57),(29,60),(-32,53),(-51,38),
                (-59,28),(-42,29),(-19,28),(22,28),(51,28),(-55,8),
                (-29,9),(16,12),(37,4),(55,1),(67,-11),(37,-18),
                (-33,-17),(-53,-17),(6,-18),(16,-39),(43,-43),(-41,-34),
                (79,-32),(93,-13),(107,-20),(120,-29),(141,-9),(150,-26),
                (-58,-54),(-37,-54),(-13,-54),(35,-54),(54,-54),
                (-48,-74),(-29,-87),(0,-87),(23,-77),(45,-110)):
        exposed = surface(x,z)>155
        count = 2 if exposed else rng.randint(3,5)
        for i in range(count):
            u,v = x+rng.uniform(-1.6,1.6),z+rng.uniform(-1.4,1.4)
            if clearance(u,v)<1.9:
                continue
            size = rng.uniform(.66,1.27)*(.72 if exposed else 1.)
            plant = BRUSH if i==0 and not exposed else GRASS
            put(plant,(u,surface(u,v)-.025,v),(size,)*3,(0.,rng.uniform(-math.pi,math.pi),0.))
        if exposed or rng.random()<.54:
            for i in range(3):
                u,v = x+rng.uniform(-1.45,1.45),z+rng.uniform(-1.,1.)
                if clearance(u,v)>2.35:
                    size = rng.uniform(.09,.32)
                    scree(u,v,size,rng.random()*math.tau)


HEATH = 'SnowMountain_WinterHeath'
JUNIPER = 'SnowMountain_Juniper'
FOLIAGE = 'SnowMountain_Rowans_Spruce_Lichen_Alb'


def foliage():
    """Silver needles, dark undersides, snow on the leaf tips and winter fruit."""
    rng = random.Random(1837)
    def texel(x,y):
        grain = rng.random()-.5
        if x>448:
            return (int(175+30*grain),int(53+23*grain),int(27+18*grain))
        t = x%224
        green = (43,73,71) if x<224 else (76,99,82)
        thread = 13*math.cos(.23*y+t*.31)+grain*37
        edge = 160+76*math.cos(.044*t)+56*math.sin(.068*t+.5)+grain*67
        cover = max(0.,min(1.,(edge-y)/52.))
        return tuple(round((1.-cover)*(v+thread)+cover*(c+grain*21))
                     for v,c in zip(green,(194,211,219)))
    return [[texel(x,y) for x in range(512)] for y in range(512)]


def fronds(low):
    mesh = art.Mesh()
    rng = random.Random(618 if low else 14)
    for i in range(18):
        t = 2.4*i
        c,s = math.cos(t),math.sin(t)
        reach = rng.uniform(.56,1.05) if low else rng.uniform(.75,1.36)
        peak = rng.uniform(.25,.68) if low else .88+i*.045
        def blade(u,edge):
            width = edge*(.094 if low else .26)*math.sin(.23+2.86*u)
            length = u*reach
            h = -.23+peak*(1.55*u-.56*u*u)-abs(width)*.72
            return (c*length-s*width,h,s*length+c*width)
        for j in range(3):
            a,b = j/3,(j+1)/3
            for side in (-1,1):
                points = (blade(a,0),blade(a,side),blade(b,side),blade(b,0))
                x = 237 if low else 12
                uv = ((x,500-a*490),(x+186,500-a*490),(x+186,500-b*490),(x,500-b*490))
                for flip in (False,True):
                    mesh.quad(*points,None,int(i>=10),uv=uv,flip=flip)
        if not low and i%3==0:
            # Seat each berry on the actual triangulated frond, including
            # the broader outer leaves. Cull fruit and its parent together.
            for u,side in ((.54,-1),(.62,1),(.71,0)):
                a = int(u*3)
                p = art.rigid.mix(blade(a/3,0),blade((a+1)/3,0),u*3-a)
                x,y,z = p[0]-.028*s*side,p[1]+.018,p[2]+.028*c*side
                ring = [(x+.046*math.cos(k*math.pi/2),y,z-.046*math.sin(k*math.pi/2)) for k in range(4)]
                for k in (0,2):
                    for h in (-.048,.048):
                        points = [(x,y+h,z),ring[k],ring[k+1],ring[(k+2)%4]]
                        mesh.quad(*(points if h>0 else points[::-1]),None,int(i>=10),
                                  uv=((458,320),(466,419),(493,430),(496,344)))
    return mesh


def understory(install, put, surface, clearance):
    for name in (HEATH,JUNIPER):
        install(name,fronds(name==HEATH),atlas=FOLIAGE,painter=foliage)
    # Group low growth in the lee of logs and beside the main switchbacks.
    # A few isolated plants reach the upper shelf. Leave the last ridge bare.
    rng = random.Random(20561)
    for x,z in ((-34,113),(-22,105),(-9,100),(-57,101),(-49,81),(-57,76),
                (-36,71),(-9,87),(8,86),(23,87),(32,78),(42,87),(53,78),
                (43,60),(20,61),(7,63),(-13,59),(-25,58),(-31,49),(-47,39),
                (-58,36),(-63,22),(-56,10),(-46,0),(-34,16),(-20,11),
                (-3,18),(22,18),(35,5),(49,3),(58,-13),(69,-29),(88,-24),
                (110,-21),(122,-26),(140,-9),(152,-13),(52,-42),(21,-36),
                (-5,-43),(-27,-35),(-44,-32),(-59,-47),(-57,-64),(-27,-77)):
        high = surface(x,z)>146.
        for j in range(2 if high else 4):
            u,v = x+rng.uniform(-1.65,1.65),z+rng.uniform(-1.65,1.65)
            if clearance(u,v)<1.9 or surface(u,v)<surface(x,z)-1.2:
                continue
            size = rng.uniform(.59,1.14)*(.65 if high else 1.)
            name = HEATH if j>0 else JUNIPER
            put(name,(u,surface(u,v),v),(size,)*3,(0.,rng.uniform(-math.pi,math.pi),0.))
