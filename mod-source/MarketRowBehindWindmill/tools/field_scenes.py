"""Give each custom field its own map prefix without changing persistent IDs."""

# The map selector matches a stock name inside the scene ID. The camera
# finds our location first, before the dungeon rows. Snow and Ash can
# share the field image because both use the same mountain terrain.
SEA = 'MirageSea_IceCavern'
DESERT = 'DesertProvinceFireTemple'
SNOW, ASH = 'SnowMountain_WaterTemple', 'BurntMountain_WaterTemple'
FIELD_ALIASES = {SEA: 'IceCavern', DESERT: 'FireTemple', SNOW: 'WaterTemple', ASH: 'WaterTemple'}


# Each shared menu row matches a substring of its dungeon, Master Quest
# and the custom field IDs. Keep these private labels separate from the
# native location text and saved dungeon visit flags.
MENU_KEYS = {dungeon: dungeon[:-1] for dungeon in FIELD_ALIASES.values()}


def menu_title(dungeon):
    return 'FieldTitle_' + dungeon


def label(scene):
    return 'DesertProvince' if scene == DESERT else scene.split('_')[0]


def work(scene):
    # Banc and physics directories use the actual first scene component.
    return f'Work/Banc/Scene/{scene.split("_")[0]}/{scene}.bcett.json'


PREVIOUS = {scene: 'LightAges_' + label(scene) for scene in (SEA, DESERT, SNOW, ASH)}
MIGRATIONS = {old: new for new, old in PREVIOUS.items()}
MIGRATIONS['MirageSea_LightAges'] = SEA
MIGRATIONS['DesertProvince_LightAges'] = DESERT
MIGRATIONS['SnowMountain_LightAges'] = SNOW
MIGRATIONS['BurntMountain_LightAges'] = ASH


def placement_key(name):
    """Keep existing chest flags, physics IDs and baked actor references."""
    area, slash, key = name.partition('/')
    return PREVIOUS.get(area, area) + slash + key


def destinations(data):
    """Update the checked-in events' scene strings without changing string offsets."""
    for old, new in MIGRATIONS.items():
        # Both event and AI string pools terminate names with a NUL.
        source = old.encode() + b'\0'
        if source not in data:
            continue
        if len(old) != len(new):
            raise ValueError(f'Rebuild the graph targeting {old} to fit {new}')
        data = data.replace(source, new.encode() + b'\0')
    return data
