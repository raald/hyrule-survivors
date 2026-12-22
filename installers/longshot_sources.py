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


def actor_path(name):
    return f'Pack/Actor/{name}.pack.zs'


def animation(project):
    return f'Model/{project}.anim.bfres.zs'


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
        self.overrides = {}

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
            donor = f'HS_Part{i}_{actor}'
            target = actor_path(donor)
            if (self.overlay / target).exists():
                raise ValueError(f'Duplicate helper pack {target}.')
            components = {ref: data['Components'].pop(ref) for ref in refs}
            pieces = {}
            for ref, pointer in components.items():
                dependencies(files, pointer.removeprefix('?'), pieces)
                additions.append({'ref': ref, 'from': donor})
            selected = {k: base.pop(k) for k in pieces if not keep(k)}
            selected[fmt.actor_path(donor)] = fmt.byml.dumps({'Components': components})
            self.use(target, actor_path(stock))
            self.put(target, fmt.zsmod.sarc_pack(selected))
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
        source = 'Obj_LakeHrl_SignBoard_A_01' if sign else 'Land_LakeHrl_FarmBoat_A_01'
        groups = [
            ('Obj_Flag_A_01', ['PhysicsRef'], lambda p: sign and p.startswith('Phive/ShapeParam/')),
            ('Obj_LakeHrl_StoneTablet_A_01', ['AttentionSenderRef', 'EventPerformerRef'], lambda p: False),
        ]
        if not sign:
            groups.append(('EnvironmentalAnimal_Bird_Single', ['LODRef'], lambda p: False))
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

    def actor_bases(self, names, slots):
        """Spend remaining declarations on the packs with the most unchanged member bytes."""
        wanted = defaultdict(list)
        for name in names:
            counts = Counter(hashlib.sha256(v).digest() for v in members(self.raw(self.overlay / name)).values())
            for digest, count in counts.items():
                wanted[digest].append((name, count))
        if not wanted or not slots:
            return
        # A common parameter file may appear in thousands of packs. Only keep each
        # candidate's score while reading it, and each target's best match to date.
        best = {}
        for path in sorted((self.romfs / 'Pack/Actor').glob('*.pack.zs')):
            score = Counter()
            payloads = {hashlib.sha256(v).digest(): len(v) for v in members(self.raw(path)).values()}
            for digest, size in payloads.items():
                for name, count in wanted.get(digest, ()):
                    score[name] += size * count
            for name, size in score.items():
                if size > best.get(name, (0,))[0]:
                    best[name] = (size, 'Pack/Actor/' + path.name)
        for name in sorted(best, key=lambda n: (-best[n][0], n))[:slots]:
            self.use(name, best[name][1])

    def prepare(self, added, exact):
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
        remaining = DECLARATION_LIMIT - len(exact) - len(self.aliases) - len(self.imports)
        if remaining < 0:
            raise ValueError(f'This build exceeds Longshot’s {DECLARATION_LIMIT} content declarations.')
        self.actor_bases(sorted(n for n in names - self.aliases.keys() if n.startswith('Pack/Actor/')), remaining)
