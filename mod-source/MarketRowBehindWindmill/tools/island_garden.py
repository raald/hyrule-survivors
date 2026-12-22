"""The palm grove, rocky shores and submerged gardens of Outset Islet."""
from collections import Counter
import math
import random
import island_flowers


# Trunks and fronds are separate in the Colossus oasis. Preserve the
# authored lean and the shared pivot, without the second trunk's airwall.
PALMS = {1: (14784605303965389160, 10538779165298855845),
         2: (11736766398888868239, 17004647715057898518)}
FLOWER = island_flowers.YELLOW
SAND = 'PalmIsland_SeaSand'
SAND_SOURCE = 'Land_SpiritTemple_Sand_B_01'
SAND_HASH = 779799403203384002


def colossus_palms(rows, ground, tag, static, ids, raw, scene_path, api):
    """Place pairs from the same donor pivot on either coast."""
    from lake_details import place

    path = scene_path('DesertColossus_Adult', 'Dynamic')
    native = {a['Hash']: a for a in api.byml.loads(raw(path))['Actors']}
    trees = []
    for i, (variant, x, z, scale, yaw_deg) in enumerate(rows):
        trunk, leaves = (native[key] for key in PALMS[variant])
        if (trunk['Translate'], trunk['Rotate']) != (leaves['Translate'], leaves['Rotate']):
            raise ValueError('Mismatched Colossus crown')
        origin = [x, ground(x, z) - .15, z]
        # Rotate both halves around world up, retaining the native lean.
        _, rotation = api.transformed(trunk, trunk['Translate'], origin, math.radians(yaw_deg))
        pair = []
        for source, role in ((trunk, 'Trunk'), (leaves, 'Crown')):
            actor = f'PalmIsland_{role}{variant}'
            item = place(static, actor, tag + f'{role}{i}', origin, rotation, [scale] * 3, *ids, api)
            pair.append(dict(item, actor=actor, source_actor=source['Gyaml'], source_hash=source['Hash']))
        trees.append(dict(trunk=pair[0], crown=pair[1]))
    return trees


def add(patch, beach, level, bed_y, islets, static, dynamic, ids, maps, tables, resource, raw, scene_path, api):
    from lake_details import place, place_points, point_template
    import flooded_wasteland as sea
    import sea_crossings as routes
    import sea_village as village
    import palm_island as island

    tag = island.AREA + '/Garden/'
    trees = colossus_palms(patch['grove']['large_palms'], lambda x, z: beach, tag, static, ids, raw, scene_path, api)
    assets = {}
    for tree in trees:
        for role, part in tree.items():
            actor, model = part['actor'], part['source_actor']
            if actor in assets:
                continue
            shape = model + '__Physical' if role == 'trunk' else None
            files, donor = api.static_props.make(actor, model, shape, tables, resource, raw, api,
                                                 instance_headroom=131072)
            maps.update(files)
            assets[actor] = dict(donor, source_scene=scene_path('DesertColossus_Adult', 'Dynamic'),
                                 source_hash=part['source_hash'])

    # Flat sand patches from the Wasteland. Stagger the overlapping
    # edges above the solid floor. These actors have no extra collision.
    source = scene_path('HountedWasteland_Adult', 'Dynamic')
    if not any(a['Hash'] == SAND_HASH and a['Gyaml'] == SAND_SOURCE for a in api.byml.loads(raw(source))['Actors']):
        raise ValueError('Missing flat Spirit Temple sand')
    files, donor = api.static_props.make(SAND, SAND_SOURCE, None, tables, resource, raw, api,
                                         instance_headroom=49152)
    maps.update(files)
    assets[SAND] = dict(donor, source_scene=source, source_hash=SAND_HASH)
    sand = []
    for i in range(-4, 5):
        for j in range(-4, 5):
            if math.hypot(i, j) > 5.15:
                continue
            at = [i * 17. + (j % 2) * 6., bed_y + .004 + .002 * (i % 3 + 3 * (j % 3)), j * 17.]
            turn = [0., ((i + j) % 4) * math.pi / 2, 0.]
            sand.append(place(static, SAND, tag + f'Sand{i}_{j}', at, turn, [8.6, 1., 8.6], *ids, api))

    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    counts = Counter()
    rng = random.Random(1351)

    def plant(actor, x, y, z, scale, sink=.03):
        turn = [0., rng.random() * math.tau, 0.]
        size = [scale] * 3 if isinstance(scale, (int, float)) else scale
        at = api.static_props.fit(models[actor], [x, z], y - sink, turn, size, api)
        label = tag + actor + '/' + str(counts[actor])
        counts[actor] += 1
        return place(static, actor, label, at, turn, size, *ids, api)

    # Fill the sunny spaces between taller clumps with low ground cover.
    # Work in the supported patch of each hill. Account for the full width
    # of each plant, even when rotated, along the veranda and at the steps.
    config = patch['grove']
    hut = patch['hut']
    deck = hut['deck']
    left = deck['left_x']
    back = hut['center_xz'][1] - deck['depth_m'] / 2
    palms = [patch['palm_xz'], *(p['trunk']['position'][::2] for p in trees)]
    excludes = [(left, back, left + deck['width_m'], back + deck['depth_m']),
                (-2.15, back + deck['depth_m'], 2.15, 11.)]
    for x in (-4.7, 4.7):
        excludes.append((x - 1.65, back - 1.65, x + 1.65, back))

    # Reuse the Fountain ballast with its own matching collision. The two
    # islet groups use local offsets. All other coordinates are world X/Z.
    rock = models[village.WEIGHT]
    height = rock['ModelAabbMax']['Y'] - rock['ModelAabbMin']['Y']
    rocks, footprints = [], []
    sites = {'main': (0., beach, 0.), 'back': (0., beach, 0.)}
    for key, site in zip(('west', 'east'), islets):
        x, _, z = site['hill']['position']
        sites[key] = (x, site['foundation']['bounds']['max'][1], z)
    for key, group in config['rocks'].items():
        cx, top, cz = sites[key]
        for i, (dx, dz, sx, sy, sz, yaw) in enumerate(group):
            x, z = cx + dx, cz + dz
            turn = [0., math.radians(yaw), 0.]
            size = [sx, sy, sz]
            at = api.static_props.fit(rock, [x, z], top - height * sy / 3, turn, size, api)
            part = place(static, village.WEIGHT, tag + f'Rock/{key}/{i}', at, turn, size, *ids, api)
            rocks.append(dict(part, actor=village.WEIGHT, site=key))
            footprints.append((x, z, max(.43 * sx, .51 * sz)))

    def clear(x, z, radius):
        return all(math.hypot(x-u, z-v) > r + radius * .5 for u, v, r in footprints)

    # Keep the original bed layout and sequence of rotations. Only transplant
    # plants inside the new stonework or the lip of the round paving below
    # the timber. The space between the back steps needs the widest margin.
    fringe = random.Random(681)
    planted = []
    greens = []

    def transplant(x, z, center, half, main, radius, tall, *, fixed=False):
        for i in range(1 if fixed else 160):
            if i:
                angle = fringe.random() * math.tau
                distance = .36 + .028 * i
                u, v = x + distance * math.cos(angle), z + distance * math.sin(angle)
            else:
                u, v = x, z
            if math.dist((u, v), center) > half * 1.43 or not clear(u, v, radius):
                continue
            if main:
                if left - .86 - radius < u < left + deck['width_m'] + .71 + radius and (
                        back - .65 - radius < v < back + deck['depth_m'] + .65 + radius):
                    continue
                if abs(u) < 6.4 + radius and back - 1.65 - radius < v < back:
                    continue
                if (abs(u) < 2.15 + radius and v > back or
                        min(math.dist((u, v), p) for p in palms) < (1.95 if tall else 1.32)):
                    continue
            elif math.dist((u, v), center) < .66:
                continue
            if not i or all(math.hypot(u-a, v-b) > .32 for a, b in planted):
                return u, v
        if not fixed:
            raise ValueError(f'No clear planting site near {x}, {z}')

    def meadow(center, half, top, beds, target):
        main = top == beach
        accepted = []
        species = (village.FERN, village.LEAVES, village.LEAVES, routes.GRASS, routes.GRASS,
                   routes.GRASS, routes.TUFT, routes.TUFT, FLOWER, FLOWER, FLOWER)
        for i in range(24 * target):
            if len(accepted) >= target:
                break
            if i < 16 * len(beds):
                x, z = beds[i % len(beds)]
                angle = rng.random() * math.tau
                radius = 1.24 * math.sqrt(rng.random())
                x, z = x + radius * math.sin(angle), z + radius * math.cos(angle)
                actor = species[(i // len(beds)) % len(species)]
            else:
                x, z = (v + rng.uniform(-half, half) for v in center)
                actor = rng.choice(species[1:])
            if max(abs(x - center[0]), abs(z - center[1])) > half - .12:
                continue
            size = rng.uniform(.72, 1.23)
            tall = actor in (village.FERN, village.LEAVES)
            if main and min(math.dist((x, z), p) for p in palms) < (1.95 if tall else 1.32):
                continue
            radius = size * (.87 if tall or actor == routes.GRASS else .44)
            if main and any(a - radius < x < c + radius and b - radius < z < d + radius
                            for a, b, c, d in excludes):
                continue
            if not main and (math.hypot(x - center[0], z - center[1]) < .66 or
                             (tall and abs(x - center[0]) > half - 1.)):
                continue
            spacing = .35 if tall else .195
            if any((x-u)**2 + (z-v)**2 < (spacing+r)**2 for u, v, r in accepted):
                continue
            accepted.append((x, z, spacing))
            x, z = transplant(x, z, center, half, main, radius, tall)
            planted.append((x, z))
            if actor == routes.GRASS:
                greens.append((x, z))
            plant(actor, x, top, z, size, .015 if actor == FLOWER else .045)
        return len(accepted)

    cover = [meadow([0., 0.], patch['foundation_width_m'] / 2, beach, config['beds'], 520)]
    for site in islets:
        x, _, z = site['hill']['position']
        bounds = site['foundation']['bounds']
        half = (bounds['max'][0] - bounds['min'][0]) / 2
        beds = [(x + 1.25 * math.cos(i), z + 1.25 * math.sin(i)) for i in (0., 2.1, 4.2)]
        cover.append(meadow([x, z], half, bounds['max'][1], beds, 70))

    # Feather the straight foundation edges into drifts on the native slope.
    # Keep the pier clear and leave gaps of open grass between larger clumps.
    def drift(center, top, half, target):
        cx, cz = center
        added = 0
        for i in range(target * 40):
            if i % 23 == 0:
                bearing = fringe.random() * math.tau
                reach = half * fringe.uniform(1.03, 1.48)
            angle = bearing + fringe.uniform(-.17, .17)
            distance = reach + half * fringe.uniform(-.17, .17)
            dx, dz = distance * math.cos(angle), distance * math.sin(angle)
            x, z = cx + dx, cz + dz
            if max(abs(dx), abs(dz)) < half - .12 or distance > half * 1.53:
                continue
            if top == beach and ((abs(x) < 3. and z > 0.) or
                                 (left - 2. < x < left + deck['width_m'] + 2. and
                                  back - 2. < z < back + deck['depth_m'] + 2.) or
                                 min(math.dist((x, z), p) for p in palms) < 1.95):
                continue
            size = fringe.uniform(.74, 1.29)
            if not clear(x, z, size) or any(math.hypot(x-u, z-v) < .49 for u, v in planted):
                continue
            actor = fringe.choices((routes.GRASS, village.LEAVES, village.FERN, routes.TUFT, FLOWER),
                                   weights=(50, 25, 16, 5, 4))[0]
            planted.append((x, z))
            if actor == routes.GRASS:
                greens.append((x, z))
            if actor == routes.GRASS and top == beach:
                # The native ground rises slightly around the plateau.
                plant(actor, x, top, z, [size, size * 1.55, size], .04)
            else:
                plant(actor, x, top, z, size, .018 if actor == FLOWER else .06)
            added += 1
            if added == target:
                break
        return added

    drifts = [drift((0., 0.), beach, patch['foundation_width_m'] / 2, 272)]
    for site in islets:
        bounds = site['foundation']['bounds']
        half = (bounds['max'][0] - bounds['min'][0]) / 2
        drifts.append(drift(site['hill']['position'][::2], bounds['max'][1], half, 19))

    # Root each colony in a broad ballast outcrop sunk into the seabed.
    # Leave the water on the pier axis open for the swim ladder and skiff.
    reef = []
    lights = []
    for i, (x, z, factor) in enumerate(config['reefs']):
        y = bed_y + factor * (.36, .57, .48)[i % 3]
        plant(village.WEIGHT, x, bed_y, z, [7. * factor, (y - bed_y + .23) / height, 6.5 * factor], .23)
        for j, variant in enumerate((11, 1, 7 + i % 4, 3, 4, 5)):
            angle = j * 2.4 + i
            u, v = x + factor * .32 * j * math.sin(angle), z + factor * .32 * j * math.cos(angle)
            model = models[f'Land_Kokiri_LampPlant_A_{variant:02d}']
            plant_height = model['ModelAabbMax']['Y'] - model['ModelAabbMin']['Y']
            base = max(bed_y, y - factor * .018 * j * j)
            size = min(factor * rng.uniform(.88, 1.28), (level - base - 3.) / plant_height)
            reef.append([variant, u, base, v, rng.randrange(360), size, False])
        for j in range(7):
            angle = j * math.tau / 7 + rng.uniform(-.28, .28)
            reach = factor * rng.uniform(1.1, 1.55)
            plant((routes.GRASS, routes.TUFT, village.LEAVES)[j % 3],
                  x + reach * math.cos(angle), y - .35 * factor, z + reach * math.sin(angle),
                  factor * rng.uniform(.87, 1.45))
        lights.append(dict(name=tag + f'Amber{i}', position=[x, y + .78, z]))
    plants = sea.add_reef(dynamic, dict(reef=reef, boundary_plants=[], water_center=[0., level, 0.]),
                          tables, *ids, raw, scene_path, api)
    # Scatter smaller shoots around the original clumps. Never seed from
    # the new shoots, which would let the meadow creep beyond three metres.
    shoots = []
    for hill, target in zip(('main', 'west', 'east'), (84, 9, 9), strict=True):
        cx, top, cz = sites[hill]
        half = patch['foundation_width_m'] / 2 if hill == 'main' else min(
            patch['islets'][0 if hill == 'west' else 1]['scale'][::2]) * 2.5
        sources = [(x, z) for x, z in greens if math.hypot(x-cx, z-cz) < 1.54 * half]
        for _ in range(35 * target):
            u, v = rng.choice(sources)
            angle, distance = rng.random() * math.tau, rng.uniform(.65, 3.)
            x, z = u + distance * math.cos(angle), v + distance * math.sin(angle)
            size = rng.uniform(.70, .90)
            if any(math.hypot(x-a, z-b) < .5 for a, b in planted):
                continue
            if not transplant(x, z, (cx, cz), half, hill == 'main', size * .87, False, fixed=True):
                continue
            planted.append((x, z))
            shoots.append(plant(routes.GRASS, x, top, z, size, .045))
            target -= 1
            if not target:
                break
    # The inland transplant limit deliberately stops short of the shore.
    # Seed this outer strip independently, leaving the pier approach open.
    strip = config['shore_grass']
    shore = []
    for i in range(40 * strip['clumps']):
        if i % 9 == 0:
            bearing = rng.random() * math.tau
            reach = rng.uniform(strip['inner_radius_m'], strip['outer_radius_m'])
        angle = bearing + rng.uniform(-.12, .12)
        distance = reach + rng.uniform(-1.1, 1.1)
        if not strip['inner_radius_m'] <= distance <= strip['outer_radius_m']:
            continue
        x, z = distance * math.cos(angle), distance * math.sin(angle)
        if (abs(x) < 3. and z > 0.) or not clear(x, z, .8):
            continue
        if any(math.hypot(x-a, z-b) < .64 for a, b in planted):
            continue
        planted.append((x, z))
        width = rng.uniform(.7, .9)
        shore.append(plant(routes.GRASS, x, beach, z, [width, rng.uniform(1.55, 1.95), width], .045))
        if len(shore) == strip['clumps']:
            break
    # The hill's outline is uneven. Use local rim estimates, including
    # the longer spur beside the pier. Keep each root just inland.
    def rim_group(cluster, actor, sink):
        group = []
        insets = cluster['insets_cm']
        for i, inset in enumerate(insets):
            radius = cluster['radius_m'] - inset / 100.
            angle = math.radians(cluster['bearing_deg']) + (i - (len(insets) - 1) / 2) * .68 / radius
            x, z = radius * math.cos(angle), radius * math.sin(angle)
            group.append(plant(actor, x, beach, z, rng.uniform(.86, 1.14), sink))
        return group

    ferns = [rim_group(c, village.FERN, .29) for c in config['edge_ferns']]
    # Give each rosette its own depth and bearing so the clumps have
    # room to spread inland between the low grasses.
    leaves = [[plant(village.LEAVES, radius * math.cos(math.radians(bearing)), beach,
                     radius * math.sin(math.radians(bearing)), rng.uniform(.86, 1.14), .045)
               for bearing, radius in group] for group in config['front_leaves']]
    front = []
    for bearing, radius in config['front_grass']:
        angle = math.radians(bearing)
        width = rng.uniform(.75, .95)
        front.append(plant(routes.GRASS, radius * math.cos(angle), beach, radius * math.sin(angle),
                           [width, rng.uniform(1.45, 1.75), width], .045))
    path = api.LIGHT_SCENE.format(island.AREA)
    scene = api.byml.loads(maps[path])
    place_points(scene, [dict(setting=sea.REEF_LIGHT, lights=lights)], point_template(raw, api), raw, api)
    maps[path] = api.byml.dumps(scene)
    resource.need(path, len(maps[path]) + 65536)
    return dict(assets=assets, palms=trees, meadow_counts=cover, ground_cover=dict(counts),
                drifts=drifts, shoots=shoots, shore_grass=shore, edge_ferns=ferns,
                front_leaves=leaves, front_grass=front,
                rocks=rocks, sand=sand, reef=plants, lights=lights)
