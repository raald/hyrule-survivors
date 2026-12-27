"""Windblown snow beside the trails and Ice Cavern details along the vault."""
import math
import random

import snow_models as art


def drifts(native, put, surface, clearance, paths, sheets, catalog, api):
    # These three low, irregular banks have complete solid shapes. Exclude
    # the Fountain's large crescent and the separate stair-edge strips.
    banks = {}
    for variant in (17,18,19):
        actor = f'Land_Zora_Snow_A_{variant}'
        name = native(f'Drift{variant}',actor,'ZoraDomain_Adult',
                      shape=f'Land_IceCave_Snow_A_{variant}__Physical')
        lo, hi = (catalog[actor]['ModelAabb'+key] for key in ('Min','Max'))
        banks[variant] = name, [(lo[k]+hi[k])/2 for k in 'XZ'], [(hi[k]-lo[k])/2 for k in 'XZ']

    rng = random.Random(14375)
    from mountain_trails import pools
    basins = tuple(pools())
    placed, displaced = [], []

    def deposit(x,z,kind,yaw, *, retry=False):
        name, (cx,cz), (w,d) = banks[kind]
        radius = math.hypot(w,d)
        scale = min(rng.uniform(.96,1.52),(clearance(x,z)-1.9)/radius)
        if scale<.71:
            return False
        reach = radius*scale
        # Do not straddle the cliff breaks, the two gates or the landings.
        if not any(s.xs[0]+reach<x<s.xs[-1]-reach and s.zs[0]+reach<z<s.zs[-1]-reach for s in sheets):
            return False
        if any(math.hypot(x-u,z-v)<reach+buffer for u,v,buffer in
               ((-30,122,6),(22,-102,6),(-44,-5,5),(28,-9,5))):
            return False
        if any(math.hypot(x-u,z-v)<.72*(reach+r) for u,v,r in placed):
            return False
        # Tilt both axes to follow the local snow sheet. Bury the high
        # edge where a convex roll would leave the ends above the snow.
        step = reach*.68
        dx = (surface(x+step,z)-surface(x-step,z))/(2*step)
        dz = (surface(x,z+step)-surface(x,z-step))/(2*step)
        roll = math.atan(dx)
        tilt = api.euler_matrix([-math.atan(dz*math.cos(roll)),0.,roll])
        axes = api.matmul(tilt, api.euler_matrix([0.,yaw,0.]))
        def offset(u,v):
            return [scale*(a*u+c*v) for a,_,c in axes]
        heights = []
        for i in range(12):
            angle = i*math.tau/12
            a,b,c = offset(w*math.cos(angle),d*math.sin(angle))
            heights.append(surface(x+a,z+c)-b)
        y = min(surface(x,z),min(heights))
        if surface(x,z)-y > .30*scale:
            return False
        pos = [a-b for a,b in zip((x,y-.14*scale,z),offset(cx,cz))]
        # Do not let a broad mound bridge the water with air underneath.
        # Move just these drifts after the pass to preserve the other banks.
        if any(math.hypot((x-u)/(.36*width+.72*reach),(z-v)/(.36*depth+.72*reach))<1.
               for _,_,(u,_,v),width,depth in basins):
            if retry:
                return False
            displaced.append((x,z,kind,yaw))
            placed.append((x,z,reach))
            return True
        put(name,pos,(scale,)*3,api.matrix_euler(axes))
        placed.append((x,z,reach))
        return True

    # Place long banks lengthwise against the trail shoulders. The smaller
    # lee-side mounds can sit closer to the path on tighter bends.
    for trail in paths:
        for i,((x,z),(u,v)) in enumerate(zip(trail,trail[1:])):
            if -44<=x<=28 and -19<z<3:
                continue
            yaw = math.atan2(u-x,v-z)
            for side in (-1,1):
                if rng.random()<.19:
                    continue
                kind = rng.choice((17,18,18,19))
                for trial in (kind,19):
                    offset = side*rng.uniform(3.9,6.6) if trial==19 else side*rng.uniform(6.6,10.6)
                    t = rng.uniform(.14,.86)
                    if deposit(x+(u-x)*t+offset*math.cos(yaw),z+(v-z)*t-offset*math.sin(yaw),
                               trial,yaw+rng.uniform(-.6,.6)+math.pi*(i%2)):
                        break

    for x,z,kind,yaw in displaced:
        for i in range(100):
            angle = i*2.4
            offset = 6.+.12*i
            if deposit(x+offset*math.cos(angle),z+offset*math.sin(angle),kind,yaw,retry=True):
                break


def cavern(native, place_at, surface, tunnel):
    rng = random.Random(982)
    def prop(name, source):
        return native(name,'Land_IceCave_'+source,'IceCavern',solid=False)
    long = prop('IceNeedles','Icicles_I_01')
    thin = prop('IceSpears','Icicles_H_04')
    cluster = prop('IceCluster','Icicles_C_03')
    fringe = prop('IceFringe','Icicles_D_03')
    # The low debris has a dedicated sloped walking mesh. Only hanging
    # icicles are purely decorative.
    shards = native('IceShards','Land_IceCave_Debris_A_05','IceCavern',
                    shape='Land_IceCave_Debris_A_05__StairSlope')
    ledge = native('IceLedge','Land_IceCave_IceBlock_A_06','IceCavern')

    # Use the same inner arc as the render mesh. Each root extends into
    # the roof. Leave at least 3.4 metres above the walking surface.
    def hang(point, actor, length, scale, yaw):
        x,y,z = point
        top = y+108.+min(.74,length*scale*.21)
        scale = min(scale,(top-surface(x,z)-3.4)/length)
        if scale>.24:
            place_at(actor,x,z,top-length*scale,scale,yaw)

    sections = list(art.vault_sections(tunnel))
    for i,(station,(ring,_)) in enumerate(sections):
        x,y,z,width,height = station
        mouth = min(i,len(sections)-i-1)
        if mouth==0:
            # Fractured cornice with two unequal curtains of teeth.
            for j in range(4,13):
                hang(ring[j], thin if j%3==0 else fringe, 3.98 if j%3==0 else 1.3,
                     rng.uniform(.62,1.26),1.48)
        if i%3==1 or mouth==2:
            hang(ring[6 if i%2 else 10],cluster,5.19,rng.uniform(.61,.9),rng.uniform(0,math.tau))
        if i%4!=3:
            j = rng.choice((5,6,10,11))
            hang(ring[j],thin,3.98,rng.uniform(.54,1.04),rng.uniform(0,math.tau))
            if height>9:
                hang(ring[16-j],long,7.21,rng.uniform(.64,1.05),1.4)
        if i%3==0:
            side = (-1 if i%2 else 1)
            edge = z+side*(width-.75)
            place_at(ledge,x,edge,surface(x,edge),rng.uniform(.65,1.),rng.uniform(-.18,.18),seat=1.04)
            toe = edge-side*1.12
            place_at(shards,x,toe,surface(x,toe),rng.uniform(.64,1.13),rng.uniform(0,math.tau),seat=.067)
