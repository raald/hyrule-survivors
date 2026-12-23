"""Prepare private copies for the Longshot 4.2 content stage. Never edit the input overlay."""

from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import re
import struct
import sys

from setup_common import MOD_SOURCE

sys.path[:0] = [str(MOD_SOURCE / name / 'tools') for name in ('LakeHyliaHousing', 'MarketRowBehindWindmill')]
import game_formats as fmt
import light_temple_motion as motion
from bfres import Fres
from bfres_project import BfresProject


DECLARATION_LIMIT = 1024  # content::plan::DECLS in 4.2.0
RECOVERY = 'LightTemple_Ganondorf_Animation'
RUN = 'LightTemple_GanondorfRun_Animation'
PHANTOM = 'Enemy_DungeonBoss_PhantomGanon'
BOSSES = ('LightTemple_GroundedPhantomGanon', 'LightTemple_GardenGanondorf')
BOATS = tuple(site + sail for site in ('MirageSea_IslandBoat', 'PalmIsland_ReturnBoat')
              for sail in ('Free', 'Wind', 'Twilight', 'Majora', 'Diego', 'Bare'))
BOARDS = ('MirageSea_IslandBoat', 'MirageSea_RugSign', 'LakeHyliaHousing_SightseeingCuccoSign')
TABLET = 'Obj_LakeHrl_StoneTablet_A_01'

# Audited single-client packs whose normal donor left stock interaction data in
# their patch. Each keeps its original primary donor for every other component.
INTERACTIONS = {
    f'{prefix}_{suffix}': verb
    for verb, prefix, names in (
        ('Talk', 'HountedWasteland_Flooded',
            'ZoraDiver ZoraDrummer ZoraGardener ZoraGreen ZoraKeeper ZoraRed ZoraRoofer ZoraSinger'),
        ('Talk', 'HousingEncounter', 'ArcheryHost'),
        ('Talk', 'HyruleCastle_Inside',
            'Cook VisitorHammerHost VisitorHistorian VisitorHistorianBefore VisitorMadam VisitorMadamBefore '
            'VisitorPatron VisitorPatronBefore'),
        ('Talk', 'HyruleCastle_KingsSecondHelping',
            'Audience Bram BramSeated Eda GateGuard Holt Impa Kit Len Lysa Mae MaeSeated Mare Noll Orla Pell '
            'Rook Scientist Sela Tess Toma Vara VaraPatrolling'),
        ('Talk', 'LakeHyliaHousing',
            'Carpenter DaruniaJr GerudoCampGuest GerudoEntranceGuard GerudoHallGuard HallGuest_ForestBoy '
            'HallGuest_ForestGirl HallGuest_GoronCook HallGuest_GoronGuest HallGuest_MarketMan '
            'HallGuest_MarketWoman MaskHintMan Mido PlayAreaHost SilverTowerKokiri'),
        ('Talk', 'LightTemple',
            'FinalAdultLink FinalChildLink GoronMemory001 GoronMemory003 GoronMemory004 GoronMemory005 '
            'GoronMemory011_Shop GuestDampe GuestIngo GuestMalon GuestMalonAdult GuestRunningMan GuestTalon '
            'KokiriMemory003 KokiriMemory012 KokiriMemoryFado KokiriMemoryMido KokiriMemorySprout Memory001 '
            'Memory005 Memory007 Memory008 Memory012 Sheik ZeldaAdult ZeldaChild'),
        ('Talk', 'MansionGarden',
            'Darunia Nabooru Ruto Saria TrueDarunia TrueImpa TrueNabooru TrueRuto TrueSaria'),
        ('Talk', 'MarketRowWindmill',
            'FortressCaptainChild GoronNeighbor GoronVisitor PostgameLink PostgameSheik PrototypeCarpenter '
            'TreasureOwner ZeldaGuide'),
        ('Talk', 'MirageSea', 'CourtyardImpa IslandSeller LanternRunHost YoungPrincess'),
        ('Check', 'DesertProvince', 'PassCarpet SeaSign'),
        ('Check', 'HyruleCastle_KingsSecondHelping', 'KakarikoSleep'),
        ('Check', 'InsideGanonCastle', 'OrganRoomExplore_ReturnPot'),
        ('Check', 'LakeHyliaHousing', 'CuccoCompanion_Barrel FairyWaystone SilverTowerExitDoor'),
        ('Check', 'LightTemple', '02_TravelPot 03_TravelPot 04_TravelPot Cauldron SagePortraitHint'),
        ('Check', 'MansionGarden', 'ResetPot'),
        ('Check', 'MirageDesert', 'ReturnCarpet'),
        ('Check', 'MirageSea', 'BeanSign CliffGuide LakeSign TrailSign'),
        ('Check', 'PalmIsland', 'Bed CatRack SailRack'),
    )
    for suffix in names.split()
}


def actor_path(name):
    return f'Pack/Actor/{name}.pack.zs'


def animation(project):
    return f'Model/{project}.anim.bfres.zs'


def logic_template(name):
    """Original graphs retained by shadow_ferry, sea_shelter and the field entrance builders."""
    suffix = '.logic.module.ainb'
    if not name.startswith('Logic/') or not name.endswith(suffix):
        return None
    stem = name[6:-len(suffix)]
    source = {
        'MarketRowWindmill_ShadowFerryShip': 'ShadowTemple_Level_Room_B3FB4F_J_Prefab_0d87',
        'MarketRowWindmill_ShadowFerryBlock': 'ShadowTemple_Level_Room_B3FB4F_J_Prefab_8554',
        'MirageSea_ShelterShade': 'HountedWasteland_Common_c69a',
    }.get(stem)
    if stem in {
        'GerudoFortress_DesertExit', 'GerudoFortress_TrainingEntrance', 'GerudoFortress_ValleyExit',
        'GerudoValley_ChildFortressEntrance', 'LakeHyliaHousing_SpiritPedestalKnown',
        'MarketRowWindmill_ForestPedestalKnown', 'MarketRowWindmill_TestPedestal',
    } or re.fullmatch(r'MarketRowWindmill_Farore(?:FireUnlocked|(?:Shadow|Spirit)Unlocked_(?:Adult|Child)'
                      r'|(?:Deku|Well)Unlocked_Adult)', stem):
        source = 'Common_FieldDungeonEntranceSet_bad1'
    return 'Logic/' + source + suffix if source else None


# Same format, same layer, from scenes used in the map generators.
# Synthetic layouts (including the Temple) keep their own placements.
SPLIT_LAYERS = {
    'InsideGanonCastle_OrganRoomExplore': ('InsideGanonCastle', 'InsideGanonCastle'),
    'LakeHyliaHousing_PlayArea': ('Market/Market_Child', 'HyruleField/HyruleField_Adult'),
    'LakeHyliaHousing_SilverTower': ('ShadowTemple', 'HyruleField/HyruleField_Adult'),
    'LightAges_DesertProvince': (None, 'HountedWasteland/HountedWasteland_Adult'),
    'LightAges_PalmIsland': (None, 'HyruleField/HyruleField_Adult'),
    'LightTemple_GardenFinale': (None, 'HountedWasteland/HountedWasteland_Adult'),
    'LightTemple_SacredRealm': ('SageRoom', 'SageRoom'),
}


def layer_or_light_template(name):
    p = Path(name)
    if name.startswith('Banc/') and name.endswith('.bcett.byml.zs'):
        scene, _, layer = p.name.removesuffix('.bcett.byml.zs').rpartition('_')
        if layer not in ('Dynamic', 'Static'):
            return
        if re.fullmatch('LightTemple_0[1-6]', scene):
            base = 'ForestTemple'
        elif scene in SPLIT_LAYERS:
            base = SPLIT_LAYERS[scene][layer == 'Dynamic']
        else:
            return
        if not base:
            return
        if '/' not in base:
            base += '/' + base
        return 'Banc/' + base + '_' + layer + '.bcett.byml.zs'
    if name.startswith('System/GameGraphics/'):
        # Reuse the game's point-light keys and DoorLight group structure.
        # The patch supplies each fixture's private settings and placement data.
        label, sep, suffix = p.name.partition('.')
        if suffix == 'game__gfx__LocationalLightPointSetting.bgyml' and label in (
                'IslandViolet', 'MansionGarden_HedgeLeaf', 'MirageSea_TentFill', 'ReefAmber'):
            return str(p.with_name('26030215_MWXLWEDB.' + suffix))
        if suffix == 'game__gfx__LocationalLightScenePlacement.bgyml' and label == 'LightTemple_GardenFinale':
            return str(p.with_name('Market_Adult.' + suffix))


# Some generated props and locators rename every member, so exact member
# matching cannot find their stock template. Limit this to our own recipes.
PROJECT_BASES = {
    'Land_GreatFairyFountain_Flower_A': 'Land_GreatFairyFountain_Flower_A_01',
    'Land_HrlCity_PotsRoom': 'Land_HrlCity_PotsRoom',
    'Land_HrlCity_ShopMedicine_Inside': 'Land_HrlCity_Shop_Inside_C',
    'Land_HrlCity_ShopAnything_Inside': 'Land_HrlCity_Shop_Inside_D',
    'Land_Kakariko_Building_A': 'Land_Kakariko_ImpaProp_A_01',
    'Land_HrlCity_madamHouse_Inside': 'Land_HrlCity_House_Inside_G',
    'Obj_Flag_A': 'Obj_Flag_A_01',
}


def map_template(name):
    """Keep the original static/dynamic layer for maps that retain stock placements."""
    if not name.startswith('Banc/') or not name.endswith('.bcett.byml.zs'):
        return None
    scene, _, layer = Path(name).name.removesuffix('.bcett.byml.zs').rpartition('_')
    if layer not in ('Static', 'Dynamic'):
        return None
    if (scene in ('LightAges_CommunityHall', 'LightAges_MansionGarden', 'LightAges_MansionGardenSealed')
            or scene.startswith('LightAges_RoyalResidence')):
        return f'Banc/HyruleCastle/HyruleCastle_{layer}.bcett.byml.zs'
    if scene == 'LightAges_MirageSea' or (layer == 'Static' and scene in (
            'LightAges_PalmIsland', 'LightAges_DesertProvince', 'LightTemple_GardenFinale')):
        return f'Banc/HountedWasteland/HountedWasteland_Adult_{layer}.bcett.byml.zs'
    return None


def template(name):
    """Original paths used by the generator for assets stored under new names."""
    project = Path(name).name.split('.')[0]
    if name.startswith('Model/') and name.endswith('.bfres.zs'):
        if name.endswith('.anim.bfres.zs'):
            return {RECOVERY: animation(PHANTOM + '_Animation'),
                    RUN: animation('Enemy_MiddleBoss_GerudoThief_Animation'),
                    'Player_Child_02_H_Animation': animation('Player_Adult_02_H_Animation')}.get(project)
        if re.fullmatch(r'Armor_Adult_SheikOutfit(?:_Goron|_Zora)?', project):
            project = 'Npc_Hylia_WU_Sheik'
        elif re.fullmatch(r'Armor_Adult_DuelZelda(?:_Goron|_Zora)?', project):
            project = 'Npc_Hylia_WU_Zelda_Adult'
        elif project == 'Armor_Child_ZeldaOutfit':
            project = 'Npc_Hylia_WU_Zelda_Child'
        elif project == 'KakarikoLink':
            project = 'Player_Adult'
        if project == 'Land_Kakariko_Building_A':
            model = ('Land_Kakariko_House_A_01' if 'LibraryCase' in name or '_Bed.' in name
                     else 'Land_Kakariko_ImpaProp_A_01')
        elif project in ('Obj_Flag_A', 'Land_GreatFairyFountain_Flower_A', 'Obj_ShadowTemple_PaddleShip_A'):
            model = project + '_01'
        elif project in ('Animal_Cat', 'Animal_Cucco', 'Enemy_Guay', 'Player_Adult', 'Npc_Zora_ZN_001',
                         'Npc_Gerudo_GEU_Ganondorf_Child', 'Npc_Hylia_WU_Sheik', 'Npc_Hylia_WU_Zelda_Adult',
                         'Npc_Hylia_WU_Zelda_Child', 'Land_HrlCity_House_E_Inside', 'Land_HrlCity_PotsRoom',
                         'Land_HrlCity_ShopAnything_Inside', 'Land_HrlCity_ShopMedicine_Inside',
                         'Land_HrlCity_madamHouse_Inside'):
            model = project
        else:
            return None
        return f'Model/{project}.{model}.bfres.zs'
    if name.startswith('Tex/'):
        if project.startswith(('Harbor_', 'MirageSea_Skiff_', 'LakeHyliaHall_', 'Plant_GreatFairyFountain_Petals_')):
            return 'Tex/Plant_GreatFairyFountain_Flower_A_Alb.bntx.zs'
        if project.startswith(('Mt_Body_Stone_', 'Mt_Body_Diego_', 'Mt_Body_Hall_', 'Mt_Body_White_Guay')):
            return 'Tex/Mt_Body_Animal_Cat_Alb.bntx.zs'
        if re.search(r'_Npc_Zora_(GN|RD)_', project):
            return re.sub(r'_Zora_(GN|RD)_', '_Zora_ZN_', name)
        if re.search(r'_Npc_Hylia_[SZ][GZ]_', project):
            return re.sub(r'_Hylia_[SZ][GZ]_', '_Hylia_WU_', name)
    if name.startswith('Phive/StaticCompoundBody/') and project.startswith(
            ('LightAges_MirageSea_X', 'LightAges_DesertProvince_X', 'LightTemple_GardenFinale_X')):
        return 'Phive/StaticCompoundBody/HountedWasteland/HountedWasteland_Adult_X' + name.split('_X', 1)[1]
    if name.startswith('Phive/Shape/Dcc/MirageSea_Wreck__'):
        return name.replace('MirageSea_Wreck', 'Obj_ShadowTemple_PaddleShip_A_01')
    if name.startswith(('Effect/EftLoc_DesertSeal_Stream_', 'Effect/EftLoc_SeaMark_', 'Effect/EftLoc_SealOrb_')):
        source = 'Obj_GanonCastle_Bridge_A_01' if 'DesertSeal_Stream' in name else 'FaroreWindWarpPoint'
        return 'Effect/' + source + name[name.index('.'):]


def split_motion(data):
    """Keep the original edits, names and root scales. Only recovery owns the damage animation."""
    src = Fres(data)
    clips = motion.records(src, motion.SKELETAL_ARRAY, motion.SKELETAL_DICT, motion.SKELETAL_SIZE)
    materials = motion.records(src, motion.MATERIAL_ARRAY, motion.MATERIAL_DICT, motion.MATERIAL_SIZE)
    flags = motion.records(src, motion.USER_ARRAY, motion.USER_DICT, motion.USER_SIZE)
    if (list(clips) != ['LightTemple_RecoveryWait', 'LightTemple_GanondorfRun']
            or list(materials) != ['Mta_Npc_DungeonBoss_PhantomGanon_Damage']
            or list(flags) != ['LoadAnimEventSet.flag']):
        raise ValueError('Unexpected Ganondorf animation layout. Check the build revision.')
    damage, = materials.values()
    flag, = flags.values()
    if any(src.data[flag:flag + motion.USER_SIZE]):
        raise ValueError('Unexpected data in the Ganondorf event flag.')
    damage_start = src.u64(damage + 0x20)
    starts = [src.u64(clip + 0x20) for clip in clips.values()] + [damage_start]
    for i, (name, clip) in enumerate(clips.items()):
        project = (RECOVERY, RUN)[i]
        out = BfresProject(src)
        slot = out.append(bytes(motion.SKELETAL_SIZE))
        if i == 0:
            mat = out.append(bytes(motion.MATERIAL_SIZE))
            user = out.append(bytes(motion.USER_SIZE))
        out.point(motion.SKELETAL_ARRAY, slot)
        out.point(motion.SKELETAL_DICT, out.dictionary([name]))
        if i == 0:
            out.point(motion.MATERIAL_ARRAY, mat)
            out.point(motion.MATERIAL_DICT, out.dictionary(list(materials)))
            out.point(motion.USER_ARRAY, user)
            out.point(motion.USER_DICT, out.dictionary(list(flags)))
        struct.pack_into('<7H', out.data, 0xE2, 1, 1 - i, 0, 0, 0, 1 - i, 0)
        out.move(src, starts[i], starts[i + 1], clip, motion.SKELETAL_SIZE, slot)
        if i == 0:
            out.move(src, damage_start, src.str_block, damage, motion.MATERIAL_SIZE, mat)
        yield animation(project), out.finish(project)


def members(raw):
    archive = fmt.zstool.Sarc(raw)
    return {path: archive.read(path) for path in archive.names()}


def work_file(path):
    if isinstance(path, str) and path.startswith('Work/') and path.endswith('.gyml'):
        return path[5:-5] + '.bgyml'


def dependencies(files, path, result, depth=0):
    """Follow the same local Work/*.gyml references as the 4.2 add-from pack builder."""
    if path not in files or path in result:
        return
    result[path] = files[path]
    if depth >= 8 or files[path][:2] != b'YB' or b'Work/' not in files[path]:
        return
    pending = [fmt.byml.loads(files[path])]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
        elif ref := work_file(value):
            dependencies(files, ref, result, depth + 1)


def join_actor(name, base, donors, additions):
    """Rehearse the component imports before any patch is shipped."""
    result = dict(base)
    root = fmt.actor_path(name)
    data = fmt.byml.loads(result[root])
    for addition in additions:
        source, ref = addition['from'], addition['ref']
        pack = donors[source]
        actor = fmt.actor_path(source)
        for _ in range(16):
            donor = fmt.byml.loads(pack[actor])
            if ref in donor.get('Components', {}):
                break
            actor = work_file(donor.get('$parent'))
            if actor not in pack:
                raise ValueError(f'{source} lacks {ref} for {name}.')
        else:
            raise ValueError(f'Cannot resolve inherited {ref} from {source} for {name}.')
        path = donor['Components'][ref].removeprefix('?')
        if path not in pack:
            raise ValueError(f'{source} lacks {path} for {name}.')
        dependencies(pack, path, result)
        data['Components'][ref] = '?' + path
    result[root] = fmt.byml.dumps(data)
    return result


class Sources:
    """Paths overridden only in the native build, plus its private aliases and component imports."""

    def __init__(self, romfs, overlay, scratch, dictionaries):
        self.romfs = romfs
        self.overlay = overlay
        self.scratch = scratch
        self.dictionaries = dictionaries
        self.aliases = {}
        self.imports = {}
        self.interactions = {}
        self.overrides = {}
        self.helpers = {}
        self.reused_helpers = 0
        self.whole_member_matches = {}
        self.deferred_aliases = {}

    def raw(self, path):
        return fmt.zsmod.unzs(path.read_bytes(), self.dictionaries)[0]

    def file(self, name):
        return self.overrides.get(name, self.overlay / name)

    def put(self, name, data):
        target = self.scratch / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(fmt.zsmod.zs(data, 0, {}, level=1))
        self.overrides[name] = target

    def original(self, source):
        # The generator also accepts a reference export with some BFRES files
        # in Models/. The alias in the player's game must still use Model/.
        if source.startswith('Model/') and not (self.romfs / source).is_file():
            return 'Models/' + source.removeprefix('Model/')
        return source

    def use(self, name, source):
        if not (self.romfs / self.original(source)).is_file():
            raise ValueError(f'Missing original {source} for {name}. Use a complete game RomFS.')
        if name in self.aliases or (self.romfs / name).exists() or source == name:
            raise ValueError(f'Cannot create a private Longshot alias at {name}.')
        self.aliases[name] = source

    def compose(self, actor, files, source, groups, direct):
        """Put the actor's edited components in private, individually patched donor packs."""
        base = dict(files)
        root = fmt.actor_path(actor)
        data = fmt.byml.loads(files[root])
        donors, additions = {}, []
        for i, (stock, refs, keep) in enumerate(groups):
            components = {ref: data['Components'].pop(ref) for ref in refs}
            pieces = {}
            for pointer in components.values():
                dependencies(files, pointer.removeprefix('?'), pieces)
            selected = {k: base.pop(k) for k in pieces if not keep(k)}
            root_data = fmt.byml.dumps({'Components': components})
            # The two boss fights use identical components. Share only if
            # every reference, dependency path and payload agrees.
            key = stock, root_data, tuple(sorted(selected.items()))
            donor = self.helpers.get(key)
            if donor is None:
                donor = f'HS_Part{i}_{actor}'
                target = actor_path(donor)
                if (self.overlay / target).exists():
                    raise ValueError(f'Duplicate helper pack {target}.')
                self.use(target, actor_path(stock))
                self.put(target, fmt.zsmod.sarc_pack({**selected, fmt.actor_path(donor): root_data}))
                self.helpers[key] = donor
            else:
                self.reused_helpers += 1
            additions.extend({'ref': ref, 'from': donor} for ref in refs)
            target = actor_path(donor)
            donors[donor] = members(self.raw(self.file(target)))
        for donor, refs in direct:
            donors[donor] = members(self.raw(self.romfs / actor_path(donor)))
            for ref in refs:
                base.pop(data['Components'].pop(ref).removeprefix('?'))
                additions.append({'ref': ref, 'from': donor})
        base[root] = fmt.byml.dumps(data)
        path = actor_path(actor)
        self.use(path, actor_path(source))
        self.put(path, fmt.zsmod.sarc_pack(base, like=self.raw(self.overlay / path)))
        rebuilt = join_actor(actor, members(self.raw(self.file(path))), donors, additions)
        if rebuilt != files:
            changed = [p for p in set(rebuilt) | set(files) if rebuilt.get(p) != files.get(p)]
            raise ValueError(f'Longshot component reconstruction failed for {actor}. Check {sorted(changed)[:3]}.')
        self.imports[actor] = additions

    def harbor(self, actor):
        sign = actor in BOARDS
        # Skiff geometry and behavior are custom. Keep the LOD component
        # in the base pack and patch against its actual source. A separate
        # farm-boat alias supplied no intact members of the finished pack.
        source = 'Obj_LakeHrl_SignBoard_A_01' if sign else 'EnvironmentalAnimal_Bird_Single'
        groups = [
            ('Obj_Flag_A_01', ['PhysicsRef'], lambda p: sign and p.startswith('Phive/ShapeParam/')),
            (TABLET, ['AttentionSenderRef', 'EventPerformerRef'], lambda p: False),
        ]
        self.compose(actor, members(self.raw(self.overlay / actor_path(actor))), source, groups,
                     [('EventRequestActor', ['BeforehandLoadEventRef'])])

    def bosses(self):
        original_table = self.raw(self.overlay / fmt.ACTORINFO)
        registry = fmt.byml.loads(original_table)
        rows = {r['__RowId']: r for r in registry}
        sizes = fmt.ResourceTable(self.raw(self.overlay / fmt.RESTBL))
        for name, data in split_motion(self.raw(self.overlay / animation(RECOVERY))):
            if name == animation(RUN) and (self.overlay / name).exists():
                raise ValueError(f'Animation already exists at {name}.')
            self.use(name, template(name))
            self.put(name, data)
            sizes.need(name, len(data) + 65536)
        for actor in BOSSES:
            path = actor_path(actor)
            files = members(self.raw(self.overlay / path))
            refs = fmt.byml.loads(files[fmt.actor_path(actor)])['Components']
            param = refs['AnimationRef'].removeprefix('?')
            settings = fmt.byml.loads(files[param])
            resources = settings['AnimationResources']
            if (rows[actor]['AnimationResources'] != resources or
                    [r['ModelProjectName'] for r in resources] != [PHANTOM + '_Animation', RECOVERY]):
                raise ValueError(f'Unexpected animation resources for {actor}.')
            resources.append({'ModelProjectName': RUN})
            rows[actor]['AnimationResources'] = resources
            files[param] = fmt.byml.dumps(settings)
            sizes.need(param, len(files[param]) + 8192)
            sizes.need(path, len(fmt.zsmod.sarc_pack(files)) + 65536)
            self.compose(actor, files, PHANTOM, [
                ('Dm_Npc_Gerudo_Ganondorf', ['PhysicsRef', 'ModelInfoRef'],
                 lambda p: not p.startswith(('Component/', 'Phive/ControllerSetParam/', 'Phive/HelperBoneParam/'))),
                ('Enemy_Lizalfos', ['LifeRef'], lambda p: p.startswith('Life/LifeParameters/')),
            ], [('Enemy_DungeonBoss_Ganondorf', ['VoiceRef', 'SLinkRef', 'ELinkRef', 'XLinkRef'])])
        table = fmt.byml.dumps(registry)
        sizes.need(fmt.ACTORINFO, sizes.get(fmt.ACTORINFO) + len(table) - len(original_table))
        self.put(fmt.ACTORINFO, table)
        self.put(fmt.RESTBL, sizes.dumps())

    def animation_bases(self, names):
        # AS edits replace commands in place. Compare the actual tables, including small edits
        # that retain their length. Keep one stock file in memory at a time.
        index = defaultdict(list)
        scores = defaultdict(Counter)
        for name in names:
            data = self.raw(self.overlay / name)
            for offset in range(0, len(data) - 64, 1024):
                index[offset, data[offset:offset+64]].append(name)
        if not index:
            return
        for path in sorted((self.romfs / 'AS').glob('*.root.asb.zs')):
            data = self.raw(path)
            for offset in range(0, len(data) - 64, 1024):
                for name in index.get((offset, data[offset:offset+64]), ()):
                    scores[name][path.name] += 1
        for name in names:
            if not scores[name]:
                raise ValueError(f'No original animation table found for {name}.')
            best, _ = scores[name].most_common(1)[0]
            self.use(name, 'AS/' + best)

    def interaction(self, actor, source, verb):
        """Only split off the native sender and its client. Keep event logic on the actor."""
        files = members(self.raw(self.overlay / actor_path(actor)))
        data = fmt.byml.loads(files[fmt.actor_path(actor)])
        sender = data.get('Components', {}).get('AttentionSenderRef', '').removeprefix('?')
        client = f'Attention/ClientParam/{actor}_{verb}.game__attention__ClientParam.bgyml'
        if (sender not in files or client not in files or
                fmt.byml.loads(files[sender]).get('ClientList') != [fmt.work(client)]):
            raise ValueError(f'Unexpected {verb} client for {actor}. Review the interaction recipe.')
        # compose also rehearses the import and compares every rebuilt member.
        self.compose(actor, files, source, [(TABLET, ['AttentionSenderRef'], lambda p: False)], [])
        self.interactions[actor] = verb

    def actor_bases(self, names, slots, *, split=False):
        """Spend remaining declarations on the packs with the most unchanged member bytes."""
        wanted = defaultdict(list)
        for name in names:
            for member, data in members(self.raw(self.overlay / name)).items():
                wanted[hashlib.sha256(data).digest()].append((name, member))
        if not wanted:
            return
        # A common parameter file may appear in thousands of packs. Only keep each
        # candidate's score while reading it, and each target's best match to date.
        best = {}
        matched = defaultdict(dict)
        for path in sorted((self.romfs / 'Pack/Actor').glob('*.pack.zs')):
            score = Counter()
            payloads = {hashlib.sha256(v).digest(): len(v) for v in members(self.raw(path)).values()}
            for digest, size in payloads.items():
                for name, member in wanted.get(digest, ()):
                    score[name] += size
                    matched[name].setdefault(member, {'bytes': size, 'example_source': path.name})
            for name, size in score.items():
                if size > best.get(name, (0,))[0]:
                    best[name] = (size, 'Pack/Actor/' + path.name)
        ranked = sorted(best, key=lambda n: (-best[n][0], n))
        for name in ranked[:slots]:
            source = best[name][1]
            actor = Path(name).name.removesuffix('.pack.zs')
            # The flag wins by whole-member bytes, but leaves most of
            # Sheik's partially edited physics data in the patch.
            if split and actor == 'MarketRowWindmill_PostgameSheik':
                sheik = actor_path('Npc_Hylia_Sheik_Adult')
                if (self.romfs / sheik).is_file():
                    source = sheik
            if split and actor in INTERACTIONS:
                self.interaction(actor, Path(source).name.removesuffix('.pack.zs'), INTERACTIONS[actor])
            elif split and actor in ('PalmIsland_FloatingBarrel', 'PalmIsland_BarrelRupee'):
                self.compose(actor, members(self.raw(self.file(name))), Path(source).name.removesuffix('.pack.zs'),
                             [('EnvironmentalAnimal_Bird_Single', ['LODRef'], lambda p: False),
                              ('Obj_Flag_A_01', ['PhysicsRef'], lambda p: False)], [])
            else:
                self.use(name, source)
        # A new actor name is not proof every component is original. Keep
        # the remaining exact matches visible in the local report only.
        self.whole_member_matches = {name: matched[name] for name in ranked[slots:]}
        self.deferred_aliases.update({name: best[name][1] for name in ranked[slots:]})

    def generated_props(self, names):
        for name in sorted(names):
            actor = Path(name).name.removesuffix('.pack.zs')
            if (actor.startswith(('EftLoc_DesertSeal_', 'EftLoc_SeaMark_', 'EftLoc_SealOrb_'))
                    or actor == 'MirageSea_LanternRunChime'):
                self.use(name, actor_path('EftLoc_FinalBattleField_ZeldaMagic_00'))
            elif (actor.startswith(('HousingScenery_', 'HyruleCastle_Inside_'))
                  or actor == 'LakeHyliaHousing_HallSign'
                  or (actor.startswith('PalmIsland_') and actor.endswith('Cloth'))):
                files = members(self.raw(self.file(name)))
                projects = [fmt.byml.loads(d).get('ModelProjectName') for k, d in files.items()
                            if k.startswith('Component/ModelInfo/')]
                if len(projects) == 1 and projects[0] in PROJECT_BASES:
                    self.use(name, actor_path(PROJECT_BASES[projects[0]]))

    def setting_bases(self, names):
        """Find shared data within the same BYML setting type. Leave new layouts alone."""
        groups = defaultdict(list)
        for name in names:
            if name.startswith(('Banc/GameBancParam/', 'WorldMgr/WorldParam/', 'System/GameGraphics/',
                                'System/CombinationDataTableData/', 'Game/LocationalLightAmplifierSetting/')):
                path = Path(name)
                if path.suffix == '.bgyml' and path.name.count('.') >= 2:
                    groups[path.parent, path.name.split('.', 1)[1]].append(name)

        def blocks(data, step):
            # Ignore the BYML header, repeated padding and very short coincidences.
            return {block for i in range(16, len(data) - 31, step)
                    if len(set(block := data[i:i+32])) >= 8}

        for (directory, suffix), targets in sorted(groups.items()):
            wanted = defaultdict(list)
            for name in targets:
                for block in blocks(self.file(name).read_bytes(), 16):
                    wanted[block].append(name)
            best = {}
            for path in sorted((self.romfs / directory).glob('*.' + suffix)):
                scores = Counter()
                for block in blocks(path.read_bytes(), 4):
                    scores.update(wanted.get(block, ()))
                for name, count in scores.items():
                    if count >= 3 and count > best.get(name, (0,))[0]:
                        best[name] = count, path.relative_to(self.romfs).as_posix()
            for name, (_, source) in sorted(best.items()):
                self.use(name, source)

    def prepare(self, added, exact, *, split=False):
        """Reserve aliases for all fixed recipes before matching extra actor packs."""
        names = set(added)
        for actor in BOATS + BOARDS:
            if actor_path(actor) in names:
                self.harbor(actor)
        if animation(RECOVERY) in names:
            self.bosses()
        for name in sorted(names - self.aliases.keys()):
            if source := template(name):
                self.use(name, source)
        self.animation_bases(sorted(n for n in names if n.startswith('AS/') and n.endswith('.root.asb.zs')))
        actors = sorted(n for n in names - self.aliases.keys() if n.startswith('Pack/Actor/'))
        suffix = '_ChildVisit.logic.module.ainb'
        visits = [n for n in names if n.startswith('Logic/') and n.endswith(suffix)]
        if split:
            # The split builder enforces the cap separately for each content module.
            self.actor_bases(actors, len(actors), split=True)
            for name in sorted(visits):
                self.use(name, name.removesuffix(suffix) + '.logic.module.ainb')
            for name in sorted(names - self.aliases.keys()):
                if source := logic_template(name) or map_template(name):
                    self.use(name, source)
            self.generated_props(set(actors) - self.aliases.keys())
            self.setting_bases(sorted(names - self.aliases.keys()))
            for name in sorted(names - self.aliases.keys()):
                if source := layer_or_light_template(name):
                    self.use(name, source)
            return
        remaining = DECLARATION_LIMIT - len(exact) - len(self.aliases) - len(self.imports)
        if remaining < 0:
            raise ValueError(f'This build exceeds Longshot’s {DECLARATION_LIMIT} content declarations.')
        # Spend recovered slots on the largest fortress_visit.guard_paths
        # clones first, without displacing existing actor dependencies.
        freed = self.reused_helpers + sum(actor in self.imports for actor in BOATS)
        visits.sort(key=lambda n: (-(self.overlay / n).stat().st_size, n))
        reserved = min(remaining, freed, len(visits))
        self.actor_bases(actors, remaining - reserved)
        available = DECLARATION_LIMIT - len(exact) - len(self.aliases) - len(self.imports)
        for i, name in enumerate(visits):
            source = name.removesuffix(suffix) + '.logic.module.ainb'
            if i < available:
                self.use(name, source)
            else:
                self.deferred_aliases[name] = source
