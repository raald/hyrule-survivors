"""Regression tests for the two Longshot packages, with synthetic game data only."""

import json
import os
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import zstandard as zstd

import build_longshot as ls
import build_longshot_split as split
import longshot_delta
from longshot_sources import TABLET, Sources, actor_path, fmt, join_actor, logic_template, map_template, members


class SplitTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.game = self.root / 'game/romfs'
        self.overlay = self.root / 'built/romfs'
        self.out = self.root / 'test output'
        for folder in (self.game, self.overlay, self.out):
            folder.mkdir(parents=True)
        self.sources = Sources(self.game, self.overlay, self.root / 'parts', {})

    @staticmethod
    def write(root, name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(zstd.ZstdCompressor().compress(data) if name.endswith('.zs') else data)

    def test_shared_outfit_clips_bind_each_albedo_at_frame_zero(self):
        import struct
        from types import SimpleNamespace
        from longshot_outfits import color_project, Fres

        # A minimal BFRES signature and version, without any retail resources.
        source = SimpleNamespace(data=bytearray(struct.pack('<8sIHH', b'FRES    ', 0x000A0400, 0xFEFF, 3)))
        clips = {name: {'Mt_Satin': name + '_Shine', 'Mt_Cloth': name, 'Mt_Velvet': name}
                 for name in ('Red', 'Blue')}
        f = Fres(color_project(source, 'Dress_Animation', clips))
        self.assertEqual(struct.unpack_from('<H', f.data, 0xE4)[0], len(clips))
        for i, (name, expected) in enumerate(clips.items()):
            h = f.u64(0x68) + i * 0x70
            self.assertEqual(f.data[h:h+4], b'FMAA')
            self.assertEqual(f.string(f.u64(h + 8)), name)
            self.assertEqual(f.string(f.u64(f.u64(0x70) + 32 + i * 16)), name)
            self.assertEqual(struct.unpack_from('<II8H', f.data, h + 0x58), (1, 0, 0, 3, 0, 0, 3, 0, 2, 0))
            tracks = {}
            for j in range(len(expected)):
                t = f.u64(h + 0x28) + j * 64
                pattern = f.u64(t + 0x10)
                self.assertEqual(f.string(f.u64(pattern)), '_a0')
                self.assertEqual(struct.unpack_from('<hH', f.data, pattern + 8), (-1, 0))
                index = f.u32(f.u64(t + 0x20) + 4)
                tracks[f.string(f.u64(t))] = f.string(f.u64(f.u64(h + 0x38) + index * 8))
            self.assertEqual(tracks, expected)

    def test_release_and_fork_have_distinct_ids_and_an_exact_dependency(self):
        for info in (ls.manifest(), ls.manifest(version='4.3.1'), ls.manifest('test-org', '1.0.2', 'MIT')):
            game, assets = split.manifests(info, True)
            if info.get('author') != ls.RELEASE_OWNER:
                self.assertEqual(game['name'], 'The Light Between Ages')
                self.assertEqual(assets['name'], 'The Light Between Ages — Assets')
                for text in split.descriptions(game, assets):
                    self.assertNotIn('/releases/tag/', text)
            self.assertEqual(game['dependencies'][0], assets['id'] + ' = ' + info['version'])
            self.assertEqual(len({game['id'], assets['id'], info['id']}), 3)
            self.assertIn('content.changeActor', game['requires'])
            self.assertNotIn('content.changeActor', assets['requires'])
            for meta in game, assets:
                self.assertEqual(meta['version'], info['version'])
                self.assertEqual(meta['id'].split('/')[0], info['id'].split('/')[0])
                self.assertIn('! ' + info['id'], meta['dependencies'])

    def test_project_listings_link_to_the_matching_companion_and_license(self):
        game, assets = split.manifests(ls.manifest(version='4.3.2'), True, True)
        self.assertEqual(game['name'], 'The Light Between Ages (Hyrule Survivors)')
        self.assertEqual(assets['name'], 'The Light Between Ages - Assets (Hyrule Survivors)')
        self.assertIn('customizable boat', game['description'])
        for info, other, text in zip((game, assets), (assets, game), split.descriptions(game, assets)):
            folder = self.root / info['id'].split('/')[1]
            ls.stage_mod(folder, info, {}, readme=text)
            metadata = tomllib.loads((folder / 'mod.toml').read_text(encoding='utf-8'))
            readme = (folder / metadata['longDescription']).read_text(encoding='utf-8')
            self.assertIn('](https://github.com/raald/hyrule-survivors/blob/main/LICENSE)', readme)
            self.assertIn('](https://github.com/raald/hyrule-survivors/releases/tag/4.3.2)', readme)
            self.assertIn(other['id'].replace('/', '.') + '_4.3.2.lsmod', readme)
            self.assertNotIn('4.3.1', readme)
            self.assertNotIn('](LICENSE)', readme)
            self.assertNotIn('![', readme)
            self.assertEqual(metadata['images'], ['preview.jpg'])

    def test_each_cap_includes_its_own_imports(self):
        aliases = {'Model/Test': 'X', 'Phive/Tree': 'Y', 'Pack/Actor/Sail': 'Z'}
        with patch.object(ls, 'DECLARATION_LIMIT', 2):
            core, companion = split.partition(aliases, {'Sail': []})
            self.assertEqual(core, {'Pack/Actor/Sail': 'Z'})
            self.assertEqual(companion, {'Model/Test': 'X', 'Phive/Tree': 'Y'})
            with self.assertRaisesRegex(ValueError, 'Assets needs 3'):
                split.partition(dict(aliases, **{'Tex/T': 'T'}), {})
            with self.assertRaisesRegex(ValueError, 'Main needs 3'):
                split.partition(aliases, {'Sail': [], 'Flag': []})

    def make_prompt(self, actor, verb):
        sender = f'Component/AttentionSenderParam/{actor}.game__component__AttentionSenderParam.bgyml'
        client = f'Attention/ClientParam/{actor}_{verb}.game__attention__ClientParam.bgyml'
        files = {
            fmt.actor_path(actor): fmt.byml.dumps({'Components': {'AttentionSenderRef': '?' + sender}}),
            sender: fmt.byml.dumps({'ClientList': [fmt.work(client)]}),
            client: fmt.byml.dumps({'ClientName': verb, 'AttentionFanRadius': 1.5}),
            'AI/Choice.ainb': b'custom choice logic',
            'Shared.bgyml': b'common',
        }
        for donor, key in [('Original', 'Shared.bgyml'), (TABLET, 'StockClient.bgyml')]:
            self.write(self.game, actor_path(donor), fmt.zsmod.sarc_pack({key: b'common'}))
        self.write(self.overlay, actor_path(actor), fmt.zsmod.sarc_pack(files))
        return files

    def test_interactions_keep_native_client_and_event_logic(self):
        plans = self.sources
        expected = {'MirageSea_IslandSeller': 'Talk', 'PalmIsland_SailRack': 'Check'}
        originals = {actor: self.make_prompt(actor, verb) for actor, verb in expected.items()}
        names = [actor_path(a) for a in expected]
        plans.prepare(names, {}, split=True)
        self.assertEqual(plans.interactions, expected)
        self.assertEqual(len(plans.aliases), 4)
        for actor, files in originals.items():
            edit, = plans.imports[actor]
            self.assertEqual(edit['ref'], 'AttentionSenderRef')
            donor = actor_path(edit['from'])
            self.assertEqual(plans.aliases[donor], actor_path(TABLET))
            base = members(plans.raw(plans.file(actor_path(actor))))
            self.assertIn('AI/Choice.ainb', base)
            self.assertFalse(any(k.startswith('Attention/') for k in base))
            parts = {edit['from']: members(plans.raw(plans.file(donor)))}
            self.assertEqual(join_actor(actor, base, parts, [edit]), files)
        single = Sources(self.game, self.overlay, self.root / 'single', {})
        single.prepare(names, {})
        self.assertFalse(single.imports)
        self.assertEqual(set(single.aliases), set(names))

    def test_interaction_rejects_unexpected_client(self):
        actor = 'MirageSea_IslandSeller'
        self.make_prompt(actor, 'Open')
        with self.assertRaisesRegex(ValueError, 'Unexpected Talk client'):
            self.sources.prepare([actor_path(actor)], {}, split=True)

    def test_assets_own_both_interaction_aliases_and_the_edit(self):
        edits = {'Person': [{'ref': 'AttentionSenderRef', 'from': 'Part'}]}
        aliases = {actor_path('Person'): 'Original', actor_path('Part'): 'Tablet'}
        with patch.object(ls, 'DECLARATION_LIMIT', 2):
            with self.assertRaisesRegex(ValueError, 'Assets needs 3'):
                split.partition(aliases, {}, edits)
        with self.assertRaisesRegex(ValueError, 'Missing interaction aliases'):
            split.partition({actor_path('Person'): 'Original'}, {}, edits)
        self.assertEqual(split.partition(aliases, {}, edits), ({}, aliases))
        main, assets = split.manifests(ls.manifest(), False, True)
        self.assertIn('content.changeActor', assets['requires'])
        self.assertNotIn('content.changeActor', main['requires'])

    def test_map_and_behavior_bases(self):
        self.assertEqual(map_template('Banc/LightAges/LightAges_MansionGardenSealed_Static.bcett.byml.zs'),
                         'Banc/HyruleCastle/HyruleCastle_Static.bcett.byml.zs')
        self.assertEqual(map_template('Banc/LightAges/LightAges_MirageSea_Dynamic.bcett.byml.zs'),
                         'Banc/HountedWasteland/HountedWasteland_Adult_Dynamic.bcett.byml.zs')
        self.assertIsNone(map_template('Banc/LightAges/LightAges_PalmIsland_Dynamic.bcett.byml.zs'))
        self.assertTrue(logic_template('Logic/MarketRowWindmill_ShadowFerryBlock.logic.module.ainb')
                        .endswith('_8554.logic.module.ainb'))
        self.assertIsNone(logic_template('Logic/MyStory.logic.module.ainb'))

    def test_settings_need_same_type_and_meaningful_matches(self):
        prefix = 'System/GameGraphics/VolumeFogAreaParam/'
        source = prefix + 'Old.fog.bgyml'
        edited = prefix + 'New.fog.bgyml'
        blank = prefix + 'Empty.fog.bgyml'
        data = bytes(range(128))
        self.write(self.game, prefix + 'Earlier.light.bgyml', data)
        self.write(self.game, source, data)
        self.write(self.game, prefix + 'Padding.fog.bgyml', bytes(256))
        self.write(self.overlay, edited, data[:-1] + b'?')
        self.write(self.overlay, blank, bytes(160))
        self.sources.setting_bases([edited, blank])
        self.assertEqual(self.sources.aliases, {edited: source})

    def test_split_rebuilds_generated_layers_lighting_and_props_without_changing_other_maps(self):
        lights = 'System/GameGraphics/LocationalLightPointSetting/'
        suffix = '.game__gfx__LocationalLightPointSetting.bgyml'
        expected = {
            'Banc/LightTemple/LightTemple_06_Static.bcett.byml.zs':
                'Banc/ForestTemple/ForestTemple_Static.bcett.byml.zs',
            'Banc/LightAges/LightAges_PalmIsland_Dynamic.bcett.byml.zs':
                'Banc/HyruleField/HyruleField_Adult_Dynamic.bcett.byml.zs',
            lights + 'ReefAmber' + suffix: lights + '26030215_MWXLWEDB' + suffix,
            actor_path('EftLoc_SeaMark_Gold'): actor_path('EftLoc_FinalBattleField_ZeldaMagic_00'),
            actor_path('HousingScenery_WhiteRose'): actor_path('Land_GreatFairyFountain_Flower_A_01'),
        }
        unrelated = 'Banc/Custom/Custom_Dynamic.bcett.byml.zs'
        for folder, paths in ((self.game, expected.values()), (self.overlay, [*expected, unrelated])):
            for name in paths:
                data = fmt.byml.dumps({'Name': name})
                if name.startswith('Pack/Actor/'):
                    data = fmt.zsmod.sarc_pack({'Component/ModelInfo/Test.bgyml': fmt.byml.dumps({
                        'Name': name, 'ModelProjectName': 'Land_GreatFairyFountain_Flower_A'})})
                self.write(folder, name, data)
        self.sources.prepare([*expected, unrelated], {}, split=True)
        self.assertEqual(self.sources.aliases, expected)

    def test_moved_member_alignment_and_boundaries(self):
        original = b'12345678ABCDEFGH'
        _, literals = longshot_delta.refine(original, 8, bytes([8, 0]), b'ABCD!FGH', 1, [(0, 8, 8)])
        self.assertEqual(literals, b'!FGH')
        _, literals = longshot_delta.refine(original, 8, bytes([8, 0]), b'ABCD!FGH', 1, [(0, 4, 8)])
        self.assertEqual(literals, b'ABCD!FGH')

    def test_no_mixed_pair_on_output_failure(self):
        one, two = self.root / 'one.lsmod', self.root / 'two.lsmod'
        one.write_bytes(b'new')
        two.write_bytes(b'new')
        (self.out / one.name).write_bytes(b'previous')
        (self.out / two.name).mkdir()
        with self.assertRaisesRegex(ValueError, 'Unexpected output'):
            split.install_pair([one, two], self.out, self.root / 'backup')
        self.assertEqual((self.out / one.name).read_bytes(), b'previous')
        self.assertTrue((self.out / two.name).is_dir())

    @unittest.skipUnless(os.getenv('LONGSHOT_BUILDER'), 'Set LONGSHOT_BUILDER for the resolver')
    def test_resolver_rejects_mismatched_asset_version(self):
        builder = Path(os.environ['LONGSHOT_BUILDER']).resolve()
        profile = self.root / 'profile'
        mods = profile / 'mods'
        mods.mkdir(parents=True)
        (profile / 'profile.json').write_text('{}')
        game, assets = split.manifests(ls.manifest(version='4.3.1'), False)
        ls.stage_mod(mods / 'primary', game, {})
        ls.stage_mod(mods / 'assets', dict(assets, version='4.3.0'), {})
        split.verify_dependency(builder, profile, game['id'], assets['id'], 'version')

    @unittest.skipUnless(os.getenv('LONGSHOT_BUILDER'), 'Set LONGSHOT_BUILDER for the official reader')
    def test_pair_from_one_overlay_with_real_builder(self):
        builder = Path(os.environ['LONGSHOT_BUILDER']).resolve()
        source = 'Banc/HyruleCastle/HyruleCastle_Static.bcett.byml.zs'
        scene = 'Banc/LightAges/LightAges_CommunityHall_Static.bcett.byml.zs'
        graph = 'Logic/MarketRowWindmill_ShadowFerryShip.logic.module.ainb'
        self.write(self.game, source, b'castle' * 40)
        self.write(self.game, logic_template(graph), b'ferry' * 40)
        self.write(self.overlay, scene, b'castle' * 39 + b'hall')
        self.write(self.overlay, graph, b'ferry' * 39 + b'ship')
        self.write(self.overlay, 'Event/EventFlow/Custom.bfevfl', b'custom')
        data = {'outputs': [scene, graph, 'Event/EventFlow/Custom.bfevfl']}
        (self.overlay.parent / 'BUILD.json').write_text(json.dumps(data))
        with (patch.object(ls.install, 'validate_romfs'), patch.object(ls.install, 'check_package'),
              patch.object(ls.zsmod, 'dicts_by_id', return_value={})):
            result = split.build(self.game, builder, ls.manifest(version='4.3.1'), self.out,
                                 self.overlay.parent, export_folders=True)
        self.assertEqual(len(list(self.out.glob('*.lsmod'))), 2)
        for role, name in [('main', graph), ('assets', scene)]:
            pkg = result['packages'][role]
            self.assertEqual(pkg['patches'], [name])
            self.assertEqual(pkg['declarations'], 1)
            with ZipFile(self.out / pkg['filename']) as archive:
                self.assertIn('romfs/' + name + '.lspatch', archive.namelist())
                self.assertEqual(tomllib.loads(archive.read('mod.toml').decode())['id'], pkg['id'])
                self.assertEqual(archive.read('mod.toml'), (self.out / role / 'mod.toml').read_bytes())
                self.assertNotIn('BUILD.json', archive.namelist())
                self.assertFalse(any('extracted-assets' in p for p in archive.namelist()))
        self.assertEqual(result['whole_files'], ['Event/EventFlow/Custom.bfevfl'])
        # Exercise package discovery in a fresh player profile, independent of the staged folders.
        profile = self.root / 'player'
        (profile / 'mods').mkdir(parents=True)
        (profile / 'profile.json').write_text('{}')
        main, assets = (result['packages'][key] for key in ('main', 'assets'))
        for package in (main, assets):
            name = package['filename']
            (profile / 'mods' / name).write_bytes((self.out / name).read_bytes())
        split.verify_dependency(builder, profile, main['id'], assets['id'], 'enabled')
