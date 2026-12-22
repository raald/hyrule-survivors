"""Independent lakeside bridge project. Both chests use the native OpenState writer."""
import math
from pathlib import Path

import carpenter_flags as flags
import character_dialogue as dialogue
import character_talk as talk

KEY = 'MirageSea_LakesideKey'
PLAN = 'LakeHyliaHousing_BlueprintF'
BUILT = 'LakeHyliaHousing_BridgesBuilt'
KEY_CHEST, PLAN_CHEST = KEY + 'Chest', PLAN + 'Chest'
CHESTS = (KEY_CHEST, PLAN_CHEST)
REWARDS = ((KEY_CHEST, KEY, KEY), (PLAN_CHEST, PLAN, PLAN))
OFFER = {'OfferBridges': 'You unlocked that chest!\nI can build some bridges with\nthat blueprint. Shall I?'}
MESSAGES = {f'{reward}_{label}': value for reward, name, caption in (
    (KEY, 'Small Key', 'Lakeside chest'),
    (PLAN, 'Blueprint F', 'Show this to the carpenter at Lake Hylia.'),
) for label, value in {'Name': name, 'Caption': caption, 'GetMessage': f'You found {name}!',
                       'GetCaption': caption}.items()}
MESSAGES[KEY + '_GetMessage'] = b'You found a ' + dialogue.colored_text('small key', 3) + b'!'
MESSAGES[KEY + '_GetCaption'] = "It's tag says: Lakeside Chest."


def records():
    from windmill_elevator import fresh_id
    used = set()
    return [(int(fresh_id(instance, used)), flag) for instance, _, flag in REWARDS]


def place_chest(instance, transform, scene, ids, maps, tables, resource, raw, api):
    import carpenter_prototype as camp
    import fire_blueprint as fire
    import waystone_travel as travel
    from pedestal_quest import presence

    _, reward, flag = next(item for item in REWARDS if item[0] == instance)
    locked = instance == PLAN_CHEST
    # The key and its gold plate only exist at the adult shelter.
    gate = presence(flags.GERUDO_PASS) if locked else presence(travel.ERA, negated=True)
    models = {row['__RowId']: row for row in tables[api.fmt.ACTORINFO]}
    actor, group, report = camp.place_chest(instance, reward, transform, scene, models[camp.CHEST],
                                           gate, *ids, api)
    camp.add_chest_tile(scene, actor, report, models, *ids, api)
    scene.setdefault('AiGroups', []).append(group)
    scene['AiGroups'].sort(key=lambda g: g['Hash'])
    path = report['logic']
    maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
    camp.reserve(maps, resource, raw, path, fire.LOCK_DONOR if locked else camp.CHEST_LOGIC_DONOR)
    return dict(report, unlock_flag=flag, key_flag=KEY if locked else None)


def by_carpenter(field, report, scene, ids, maps, tables, resource, raw, api):
    carpenter = report['carpenter_prototype']['placements'][field]['carpenter']
    # Positive site X is left when approaching the carpenter from the step.
    # Measure from the edge of the seat so the entire plate clears the stone.
    nook = report['carpenter_nook']
    site, seat = nook['site'], nook['seat']
    side = seat['x_span'][1] + 1.
    x, y, z = api.local_offset(site['position'], site['rotation'], [side, 0., sum(seat['z_span']) / 2])
    transform = [x, y, z, math.degrees(carpenter['rotation'][1])]
    return place_chest(PLAN_CHEST, transform, scene, ids, maps, tables, resource, raw, api)
