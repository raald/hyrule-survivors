"""The western boat village and the two outlying homes in Mirage Sea."""
from collections import Counter
import math
import random

import lake_cliff_bridge
import neighborhood
import nowhere_terrace as terrace
import sea_crossings as routes

ROOF = 'MirageSea_BoatRoof'
WEIGHT = 'MirageSea_Ballast'
STONE = 'MirageSea_StoneSeat'
FERN = 'MirageSea_Fiddlehead'
LEAVES = 'MirageSea_Rosette'
POT = 'HousingScenery_CookingPot'
IVY = 'HousingScenery_IvyClimbCorner'
FLOWER = 'HousingScenery_Wisteria'
PILE = lake_cliff_bridge.PILE
LAMP = 'Land_Kokiri_LampPlant_A_04'
# The crossing and the furnishing use the same stone housing. Only the
# crossing has a separate hookable bullseye. Foliage has no grass AI or hits.
DONORS = {
    ROOF: routes.DONORS[routes.KEEL],
    STONE: routes.DONORS[routes.POST],
    WEIGHT: ('ZoraFountain_Child', 'Dynamic', 8572487807104998212,
             'Land_ZoraFountain_Rock_B_01', 'Land_ZoraFountain_Rock_B_01__Physical'),
}
for alias, prop in ((FERN, 'FiddleheadFern'), (LEAVES, 'LeafRosette')):
    scene, actor, key, _ = neighborhood.DONORS[prop]
    DONORS[alias] = (*scene, key, actor, None)

# Centre relative to the table, heading along the hull, XYZ scale, height
# of the inverted boat's origin and signed side of the open front.
HOUSES = {
    'Drummer': ((-8., 1.5), 10., [2.35, 1.48, 1.68], 3.95, 1),
    'Roofer': ((3., -8.), 109., [2.1, 1.35, 1.47], 3.65, -1),
    'Gardener': ((6.1, 5.9), -43., [2.55, 1.64, 1.8], 4.22, -1),
}


# A second, shallower shelf on the way in from the lake. Both doors
# face the open stretch of sand leading up to the lower clearing.
SHELF_OFFSET = (-12., 23.)
SHELF_HOUSES = {
    'West': ((-7., -2.), -14., [2.26, 1.44, 1.58], 3.82, 1),
    'South': ((1.5, 7.), 80., [2.49, 1.54, 1.74], 3.96, 1),
}
BALLAST = {
    'Drummer': (-.98, -.13, .72, 1.35),
    'Roofer': (-.94, .08, 1.13),
    'Gardener': (-1.36, -.66, .05, .86, 1.45),
    'West': (-1.04, .03, 1.04),
    'South': (-1.31, -.55, .56, 1.3),
}


def add_treasure(spots, center, scene, dynamic, ground, ids, raw, scene_path, api):
    """Keep the fortress chest and its drop exclusion together. The crate resets on entry."""
    from lake_details import place

    paths = {layer: scene_path('GerudoFortress_Adult', layer) for layer in ('Static', 'Dynamic')}
    donors = {layer: {a['Hash']: a for a in api.byml.loads(raw(path))['Actors']} for layer, path in paths.items()}

    def donor(layer, key, name, shape, label, position, yaw, reward=None):
        original = donors[layer][key]
        if original['Gyaml'] != name:
            raise ValueError(f'Expected {name} in {paths[layer]} at {key}')
        target = scene if layer == 'Static' else dynamic
        item = place(target, name, 'MirageSea/Mountain/' + label, position, [0., yaw, 0.], [1.] * 3, *ids, api)
        item.update(actor=name, source_scene=paths[layer], source_hash=key, collision_shape=shape)
        if reward:
            target['Actors'][-1]['Dynamic'] = dict(original['Dynamic'], Drop__DropActor=reward)
            item['reward'] = reward
        return item

    x, z = spots['plateau_xz']
    plateau = [x, ground(x, z), z]
    facing = math.atan2(center[0] - x, center[1] - z)
    chest = donor('Static', 16619432200060282313, 'Obj_TBox_A_01', 'Obj_TBox_A_01__Body_0',
                  'Plateau', plateau, facing, 'TBox_Rupee_Red')
    keepaway = donor('Static', 9895515670435549135, 'DropKeepAwayArea_TBox_A_01', 'DropKeepAwayArea_TBox_A_01',
                     'PlateauKeepAway', plateau, facing)

    # Preserve the three size parameters on the roll-breakable box above the cell.
    x, z = spots['cave_xz']
    crate = donor('Dynamic', 2817669269036620933, 'Obj_BrokenBox_A_01', 'Obj_BrokenBox_A_04__Physical',
                  'Cave', [x, ground(x, z), z], 0., 'Obj_Rupee_Red')
    return dict(plateau=chest, keepaway=keepaway, cave=crate)


def mark_channel(banks, dynamic, ground, ids, raw, scene_path, api):
    """Frame the swim from the lake landing with the burning Desert Province trail torches."""
    source = terrace.torch_source(raw, scene_path, api)
    size = routes.GATE_SIZES[0]
    lights = []
    for bank, (x, z) in banks.items():
        # Sink the Gerudo emblem and its matching solid stand into the bank.
        y = min(ground(x + dx, z + dz) for dx in (-.5, .5) for dz in (-.5, .5)) - 1.
        lights.append(terrace.sea_torch(dynamic, 'MirageSea/Village/Torch/' + bank, [x, y, z], size, ids, api))
    return dict(source, placements=lights)


def add(config, drummer, scene, dynamic, ground, maps, tables, resource, raw, scene_path, api):
    from farore_well import identity
    from lake_details import place

    ids = identity((scene, dynamic))
    sources = {}
    for alias, (area, layer, key, source, shape) in DONORS.items():
        path = scene_path(area, layer)
        if not any(a['Hash'] == key and a['Gyaml'] == source for a in api.byml.loads(raw(path))['Actors']):
            raise ValueError(f'Unexpected village donor {source} at {path} / {key}')
        files, info = api.static_props.make(alias, source, shape, tables, resource, raw, api,
                                            radii=routes.FOLIAGE_RADII, instance_headroom=131072 if shape else 65536)
        maps.update(files)
        sources[alias] = dict(info, source_scene=path, source_hash=key)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    center = config['boat_village_xz']
    level = config['water_center'][1]
    cx, cz = center
    rng = random.Random(731)
    counts = Counter()

    def put(actor, x, y, z, yaw, size, invert=False, fit=False):
        turn = [math.pi if invert else 0., yaw, 0.]
        scale = size if isinstance(size, list) else [size] * 3
        pos = api.static_props.fit(models[actor], [x, z], y, turn, scale, api) if fit else [x, y, z]
        label = f'MirageSea/Village/{actor}/{counts[actor]}'
        counts[actor] += 1
        return place(scene, actor, label, pos, turn, scale, *ids, api)

    def foliage(x, z, size):
        # The fern's leaves are asymmetric. Keep the root at the sample
        # rather than centring the bounding box over it.
        yaw = rng.random() * math.tau
        put(FERN, x, ground(x, z) - .035, z, yaw, size)
        for side in (-1, 1):
            angle = yaw + side * rng.uniform(.7, 2.2)
            px, pz = x + .56 * size * math.cos(angle), z + .56 * size * math.sin(angle)
            put(LEAVES, px, ground(px, pz) - .045, pz, angle, size * rng.uniform(.63, .93))

    lights = []
    houses = {}

    def shelter(role, origin, layout, *, template=None):
        (dx, dz), heading, scale, height, front = layout
        yaw = math.radians(heading)
        c, s = math.cos(yaw), math.sin(yaw)
        x, z = origin[0] + dx, origin[1] + dz
        y = ground(x, z) + height
        width, rise, length = scale

        def local(side, along):
            return x + c * side + s * along, z - s * side + c * along

        roof = put(ROOF, x, y, z, yaw, scale, invert=True)
        # Set the front pair 5 cm in from the rim and sink them an extra
        # 60 cm so their tips disappear inside the inverted hull.
        posts = []
        for side in (-front, front):
            inset = .05 if side == front else 0.
            single = (template or role) in ('Roofer', 'West') and side != front
            ends = (0.,) if single else (-1.24, 1.24)
            for end in ends:
                px, pz = local(side * (.63 * width - inset), end * length)
                top = y - .12 * rise
                depth = top - ground(px, pz) + .36
                girth = rng.uniform(1.05, 1.43)
                posts.append(put(PILE, px, top - (.60 if side == front else 0.), pz, rng.random() * math.tau,
                                 [girth, depth / -models[PILE]['ModelAabbMin']['Y'], girth]))
        ballast = []
        keel = y - models[ROOF]['ModelAabbMin']['Y'] * rise
        for along in BALLAST[template or role]:
            px, pz = local(rng.uniform(-.24, .24), along * length)
            size = rng.uniform(.87, 1.32)
            ballast.append(put(WEIGHT, px, keel - .23 * size, pz, rng.random() * math.tau, size, fit=True))
        if keel + 1. > level - 3.:
            raise ValueError(f'Shallow boat shelter at {x}, {z}')
        houses[role] = dict(roof=roof, posts=posts, ballast=ballast)

        # Trailing vines at the back, two low lights by the entrances.
        for end in (-1, 1):
            px, pz = local(-front * width * .8, end * .86 * length)
            put(IVY, px, y - .64 * rise, pz, yaw + front * math.pi / 2, .78)
            px, pz = local(front * width * .66, end * 1.78 * length)
            sand = ground(px, pz)
            put(LAMP, px, sand - .1, pz, yaw, 2.15, fit=True)
            lights.append(dict(name=f'MirageSea/{role}/Lamp/{end}', position=[px, sand + .7, pz]))
        # Dense crescents behind each boat, tapering into the clearing at
        # either end. Leave the open face clear for conversations.
        for i in range(18):
            angle = math.radians(-24. + i * 228. / 17 + rng.uniform(-3., 3.))
            px, pz = local(-front * (width + rng.uniform(.1, 1.3)) * math.sin(angle),
                           (2.66 * length + rng.uniform(0., .9)) * math.cos(angle))
            foliage(px, pz, rng.uniform(1.12, 1.96))
            if i % 3 == 1:
                put(FLOWER, px + .3, ground(px + .3, pz) - .04, pz, angle, 1.16, invert=True, fit=True)

    for role, layout in HOUSES.items():
        if role == 'Roofer':
            roofer_pattern = rng.getstate()
        shelter(role, center, layout)

    # Break up the view through the gaps without enclosing the common.
    for dx, dz in ((-10., -5.), (-8., -6.4), (-6.6, -6.9), (-1., -6.4), (7.5, -4.5),
                   (8.5, -3.1), (10., -2.), (11., -.6), (11.4, 1.), (1., 10.), (-.6, 9.),
                   (-2., 8.), (-2.6, 7.), (-5.8, 6.1), (-6.5, 7.6)):
        foliage(cx + dx, cz + dz, rng.uniform(1.15, 1.92))

    # Keep the arc centred on the drummer as he moves between clearings.
    drums = []
    dx, _, dz = drummer['position']
    c, s = math.cos(drummer['rotation'][1]), math.sin(drummer['rotation'][1])
    for side, reach, size, yaw in ((.8, 1.17, 1.2, .3), (0., 1.44, 1.64, -.6), (-.8, 1.17, 1.34, 1.7)):
        x, z = dx + s * reach + c * side, dz + c * reach - s * side
        drums.append(put(POT, x, ground(x, z) - .045, z, yaw, size, invert=True, fit=True))

    def stone(x, z, yaw, size, exposed):
        top = ground(x, z) + exposed
        return put(STONE, x, top - size * models[STONE]['ModelAabbMax']['Y'], z, yaw, size)

    table = stone(cx, cz, .19, 1., .74)
    seats = []
    for degrees in (9, 81, 146, 216, 296):
        angle = math.radians(degrees)
        distance = rng.uniform(1.46, 1.71)
        seats.append(stone(cx + distance * math.sin(angle), cz + distance * math.cos(angle),
                           angle + math.pi + rng.uniform(-.31, .31), rng.uniform(.5, .6), rng.uniform(.36, .44)))

    # At the lake exit soften the bare sand beneath the front row of
    # trees, with a much smaller version of the same low planting.
    undergrowth = []
    trunks = [a['Translate'] for a in scene['Actors'] if a['Gyaml'] in (routes.FIELD_TREE, routes.LAKE_TREE)]
    for tx, _, tz in trunks:
        if tz > 240. or abs(tx - routes.VISTAS[routes.BRIDGE][0]) < 5.:
            continue
        x, z = tx + rng.uniform(-1., 1.), tz - rng.uniform(1.1, 2.4)
        if ground(x, z) > level + .3:
            foliage(x, z, rng.uniform(.46, .74))
            undergrowth.append([x, z])
    # Add the shelf last to keep the pots, seats, plants and lakeside
    # undergrowth independent of the additional houses.
    sx, sz = cx + SHELF_OFFSET[0], cz + SHELF_OFFSET[1]
    for name, layout in SHELF_HOUSES.items():
        shelter(name, (sx, sz), layout)
    # Flank the slope between the two clearings, leaving a lane down
    # the middle. Low stones face the view down towards the table.
    for dx, dz in ((-.4, -5.), (.6, -7.), (1.8, -9.), (2.5, -11.),
                   (5.8, -4.), (6.6, -6.5), (8., -8.), (9.5, -11.),
                   (-5., 4.7), (-6.7, 5.6), (-4.2, 6.9), (6.5, 2.8)):
        foliage(sx + dx, sz + dz, rng.uniform(.98, 1.57))
    bench = [stone(sx + dx, sz + dz, angle, size, .4)
             for dx, dz, angle, size in ((1.2, -2.1, 2.37, .57), (3.3, -1.4, 2.91, .52))]
    # Replay the roofer's exact ballast, post widths and planting. Sample
    # the local sand again for each foot and root at the two new sites.
    for role, origin in config['outlying_boats_xz'].items():
        rng.setstate(roofer_pattern)
        shelter(role, origin, ((0., 0.), *HOUSES['Roofer'][1:]), template='Roofer')
    treasure = add_treasure(config['mountain_treasure'], center, scene, dynamic, ground, ids, raw, scene_path, api)
    torches = mark_channel(config['village_torches_xz'], dynamic, ground, ids, raw, scene_path, api)
    return dict(center_xz=center, shelf_xz=[sx, sz], shelf_seats=bench, treasure=treasure,
                torches=torches, sources=sources, houses=houses, table=table, seats=seats, drums=drums,
                lights=lights, shore_clumps=undergrowth, counts=dict(counts))
