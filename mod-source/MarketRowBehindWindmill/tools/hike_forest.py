"""Non-interactive trees beyond the two shoulders of The Hike."""

import math
import random

import hike_layout as layout
import sea_crossings as crossing
import waystone_travel as travel

# The two taller, model-only actors are already registered by the sea crossing.
FIELD = crossing.FIELD_TREE
LAKE = crossing.LAKE_TREE
KOKIRI = 'TheHike_KokiriTree'
YOUNG = 'TheHike_YoungBroadleafTree'
DONORS = {
    KOKIRI: (17030614178156186108, 'Land_Kokiri_Tree_A_01'),
    YOUNG: (6262455718435625697, 'Land_Tree_GenericBroadleaf_A_02'),
}


def install(maps, tables, resource, raw, scene_path, api):
    path = scene_path(travel.ADULT, 'Dynamic')
    field = {a['Hash']: a['Gyaml'] for a in api.byml.loads(raw(path))['Actors']}
    sources = {}
    for actor, (key, name) in DONORS.items():
        if field.get(key) != name:
            raise ValueError(f'Unexpected tree at {key} in {path}')
        assets, info = api.static_props.make(
            actor, name, None, tables, resource, raw, api, instance_headroom=131072
        )
        maps.update(assets)
        sources[actor] = dict(info, source_scene=path, source_hash=key)
    for actor in (FIELD, LAKE):
        area, layer, key, name = crossing.BANK[actor]
        sources[actor] = {
            'actor': actor,
            'source_scene': scene_path(area, layer),
            'source_hash': key,
            'source_actor': name,
            'collision_shape': None,
            'physical': False,
        }
    return sources


# Radius of the ground footprint around each stock origin, before scaling.
ROOT_RADIUS = {FIELD: 0.88, LAKE: 0.78, KOKIRI: 0.69, YOUNG: 0.46}


def footing(section, point, radius):
    """Sink the whole collar into the lowest part of its patch of bank."""
    heights = [point[1]]
    for i in range(12):
        angle = math.tau * i / 12
        x = point[0] + radius * math.cos(angle)
        z = point[2] + radius * math.sin(angle)
        height = section.surface(x, z)
        if height is None:
            return None
        heights.append(height)
    return min(heights) - 0.15


def plant(stamps, sections, scene, ids, api):
    """Stagger trees by trail distance, keeping both openings of every bend clear."""
    from lake_details import place

    placements = []

    def tree(stamp, label, point, actor, scale, rng):
        radius = ROOT_RADIUS[actor] * scale
        y = footing(sections[stamp.piece], point, radius)
        if y is None:
            return
        pos = stamp.world((point[0], y, point[2]))
        if any(math.dist(pos[::2], t['position'][::2]) < 2.7 for t in placements):
            return
        turn = [0.0, rng.uniform(-math.pi, math.pi), 0.0]
        item = place(scene, actor, 'TheHike/Trees/' + label, pos, turn, [scale] * 3, *ids, api)
        placements.append(dict(item, actor=actor))

    for stamp in stamps:
        rng = random.Random(stamp.label)
        section = sections[stamp.piece]
        if stamp.piece.clearing:
            for corner in range(4):
                x, z = layout.rotate(5.75, 5.75, corner)
                actor = FIELD if stamp.label == 'SouthFork' else KOKIRI
                tree(stamp, f'{stamp.label}/{corner}', (x, 2.25, z), actor, rng.uniform(0.82, 1.1), rng)
            continue
        for side in (-1, 1):
            # One tree on the tight inside of a bend, several on its long outside arc.
            stations = {1: (4,), 0: (1, 4, 7), -1: (1, 3, 5, 7)}[side * stamp.piece.turn]
            for d in stations:
                if stamp.piece == layout.ORIGINAL[3] and side == 1 and d < 7:
                    continue
                width = rng.uniform(5.3, 6.85)
                point = section.bank_point(d, side * width)
                actor = rng.choice((KOKIRI, YOUNG, LAKE) if width < 6 else (FIELD, LAKE, FIELD))
                tree(stamp, f'{stamp.label}/{side}/{d}', point, actor, rng.uniform(0.76, 1.14), rng)
    return placements
