"""Package checks using tiny synthetic files. No game or private checkout required."""

import hashlib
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
import longshot_sources as sources
from longshot_sources import fmt


class LongshotBuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.stock = self.root / 'game' / 'romfs'
        self.overlay = self.root / 'build' / 'romfs'
        for directory in (self.stock, self.overlay):
            directory.mkdir(parents=True)
        self.outputs = {}

    def add(self, directory, name, data, *, level=1, size=True):
        if directory == self.overlay:
            self.outputs[name] = {'uncompressed_bytes': len(data)}
        if name.endswith('.zs'):
            data = zstd.ZstdCompressor(level=level, write_content_size=size).compress(data)
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_local_metadata_and_release_metadata_stay_separate(self):
        local = ls.manifest()
        self.assertEqual(local['id'], 'local/hyrulesurvivors')
        self.assertNotIn('license', local)
        release = ls.manifest('test-owner', '2.0.0', 'MIT', 'https://example.org/mod')
        folder = self.root / 'package'
        ls.stage_mod(folder, release, {'UI/Extra.zs': 'UI/Original.zs'})
        parsed = tomllib.loads((folder / 'mod.toml').read_text(encoding='utf-8'))
        self.assertEqual(parsed, release)
        self.assertEqual(parsed['id'], 'test-owner/hyrulesurvivors')
        self.assertNotIn('author', parsed)
        self.assertFalse((folder / 'LICENSE').exists())
        self.assertNotIn('hyraald', (folder / 'README.md').read_text(encoding='utf-8'))
        self.assertEqual(parsed['requires'], ['content.alias'])
        self.assertEqual(parsed['permissions'], ['content.add'])
        self.assertEqual(parsed['multiplayer'], 'all')
        self.assertIn('from: "UI/Original.zs", to: "UI/Extra.zs"',
                      (folder / parsed['content']).read_text(encoding='utf-8'))

    def test_version_selects_project_release_metadata(self):
        release = ls.manifest(version='1.0.0')
        self.assertEqual(release['id'], 'hyraald/hyrulesurvivors')
        self.assertEqual(release['author'], 'hyraald')
        self.assertEqual(release['license'], 'GPL-3.0-only')
        self.assertEqual(release['sourceCode'], 'https://github.com/raald/hyrule-survivors')
        self.assertEqual(release, ls.manifest('hyraald', '1.0.0', 'GPL-3.0-only'))
        folder = self.root / 'package'
        ls.stage_mod(folder, release, {})
        self.assertEqual(tomllib.loads((folder / 'mod.toml').read_text(encoding='utf-8')), release)
        readme = (folder / 'README.md').read_text(encoding='utf-8')
        self.assertIn('hyraald', readme)
        self.assertIn(release['sourceCode'], readme)
        self.assertIn('GNU GPL version 3 only', readme)
        self.assertIn('third-party', readme)
        self.assertIn('Version 3, 29 June 2007', (folder / 'LICENSE').read_text(encoding='utf-8'))

    def test_release_can_link_to_exact_source_revision(self):
        source = 'https://github.com/raald/hyrule-survivors/tree/v1.2.3'
        info = ls.manifest(version='1.2.3', source_code=source)
        self.assertEqual(info['sourceCode'], source)
        folder = self.root / 'package'
        ls.stage_mod(folder, info, {})
        self.assertIn(source, (folder / 'README.md').read_text(encoding='utf-8'))

    def test_invalid_or_partial_release_metadata_is_rejected(self):
        for args in [('test',), ('test', '1.0.0'), (None, '1.0.0', 'MIT'),
                     ('system', '1.0.0', 'MIT'), ('local', '1.0.0', 'MIT'),
                     ('../escape', '1.0.0', 'MIT'), ('test', '1.0.0-beta', 'MIT'),
                     ('test', '65536.0.0', 'MIT'), ('test', '1.0.0', 'MIT', 'http://example.org')]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                ls.manifest(*args)

    def test_aliases_compare_plain_bytes_and_preserve_distinct_edits(self):
        old = b'unchanged' * 40
        self.add(self.stock, 'UI/icon.zs', old, size=False)
        self.add(self.overlay, 'UI/reward.zs', old, level=8)
        self.add(self.overlay, 'UI/icon.zs', old)
        self.add(self.stock, 'another', b'modified since build')
        self.add(self.overlay, 'copy', b'modified since build')
        self.outputs['copy']['uncompressed_bytes'] = 1
        self.add(self.stock, 'map', b'old')
        self.add(self.overlay, 'map', b'new')
        self.add(self.overlay, 'scene', b'unique')
        result = ls.classify(self.stock, self.overlay, self.outputs, {})
        self.assertEqual(result, ({'UI/reward.zs': 'UI/icon.zs', 'copy': 'another'},
                                  ['map'], ['scene'], ['UI/icon.zs']))

    def test_a_copy_that_cannot_be_aliased_is_not_bundled(self):
        self.add(self.stock, 'source.zs', b'data')
        self.add(self.overlay, 'copy', b'data')
        with self.assertRaisesRegex(ValueError, 'compression suffix'):
            ls.classify(self.stock, self.overlay, self.outputs, {})

    def test_failed_patch_round_trip_stops_the_build(self):
        self.add(self.overlay, 'map.zs', b'new')
        folder = self.root / 'package'
        self.add(folder, 'extracted-assets/map', b'old')
        with (patch.object(ls, 'longshot', return_value={'files': []}),
              patch.object(ls.shutil, 'which', return_value=None)):
            with self.assertRaisesRegex(ValueError, 'reconstructed file differs'):
                ls.make_patches(None, None, folder, ['map.zs'], self.overlay, {})

    def test_verify_archive_checks_paths_and_content_hash(self):
        archive = self.root / 'test.lsmod'
        info = ls.manifest()
        names = ['mod.toml', 'README.md', 'preview.jpg', 'src/content.ts', 'romfs/a.lspatch', 'romfs/b']
        tree = hashlib.sha256()
        with ZipFile(archive, 'w') as package:
            for name in sorted(names):
                package.writestr(name, b'test')
                tree.update(f'{name}\n{hashlib.sha256(b"test").hexdigest()}\n'.encode())
        result = dict(info, sha256=tree.hexdigest())
        ls.verify_archive(archive, result, info, ['a'], ['b'])
        with self.assertRaisesRegex(ValueError, 'content hash'):
            ls.verify_archive(archive, dict(result, sha256='wrong'), info, ['a'], ['b'])
        with ZipFile(archive, 'a') as package:
            package.writestr('extracted-assets/a', b'private')
        with self.assertRaisesRegex(ValueError, 'Unexpected package contents'):
            ls.verify_archive(archive, result, info, ['a'], ['b'])

    def test_incompatible_builder_stops_before_generation_and_preserves_output(self):
        out = self.root / 'previous.lsmod'
        out.write_bytes(b'previous')
        with (patch.object(ls.install, 'validate_romfs'),
              patch.object(ls, 'longshot', return_value={'features': []}),
              patch.object(ls, 'build_overlay') as generate):
            with self.assertRaisesRegex(ValueError, 'content.alias'):
                ls.build(self.stock, None, ls.manifest(), out)
            generate.assert_not_called()
        self.assertEqual(out.read_bytes(), b'previous')
        self.assertEqual(list(self.root.glob('.hs-longshot-*')), [])

    def test_only_release_commands_refresh_the_git_folder(self):
        argv = ['build_longshot.py', '--romfs', str(self.stock), '--longshot-builder', 'builder']
        for extra, expected in (([], None), (['--version', '1.0.0'], ls.RELEASE_FOLDER),
                                (['--version', '1.0.0', '--package-only'], None)):
            with self.subTest(extra=extra), patch.object(ls.sys, 'argv', argv + extra), patch.object(ls, 'build') as run:
                ls.main()
                self.assertEqual(run.call_args.kwargs['release_folder'], expected)

    def test_release_refresh_removes_stale_patches_and_protects_unrelated_files(self):
        folder = self.root / 'longshot'
        info = ls.manifest(version='1.0.0')
        archive = self.root / 'release.lsmod'
        with ZipFile(archive, 'w') as package:
            package.writestr('mod.toml', 'id = "hyraald/hyrulesurvivors"\ncontent = "src/content.ts"\n')
            package.writestr('src/content.ts', 'export {};')
            package.writestr('romfs/new.lspatch', b'new')
        folder.mkdir()
        notes = folder / 'keep.txt'
        notes.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'unrelated'):
            ls.export_release(archive, folder, info)
        self.assertEqual(notes.read_bytes(), b'keep')
        notes.unlink()
        ls.export_release(archive, folder, info)
        stale = folder / 'romfs/stale.lspatch'
        stale.touch()
        ls.export_release(archive, folder, info)
        self.assertFalse(stale.exists())
        self.assertEqual((folder / 'romfs/new.lspatch').read_bytes(), b'new')
        notes.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'Unexpected file'):
            ls.export_release(archive, folder, info)
        self.assertEqual(notes.read_bytes(), b'keep')

    def test_release_folder_cannot_overlap_inputs_or_package(self):
        for target in (self.stock, self.overlay, self.root / 'dist'):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, 'separate'):
                ls.build(self.stock, None, ls.manifest(version='1.0.0'), self.root / 'dist/test.lsmod',
                         self.overlay.parent, release_folder=target)

    def test_multi_source_requires_actor_support_before_generation(self):
        with (patch.object(ls.install, 'validate_romfs'),
              patch.object(ls, 'longshot', return_value={'features': ['content.alias']}),
              patch.object(ls, 'build_overlay') as generate):
            with self.assertRaisesRegex(ValueError, 'content.changeActor'):
                ls.build(self.stock, None, ls.manifest(), self.root / 'out.lsmod', multi_source=True)
            generate.assert_not_called()

    def test_reserve_space_for_imports_and_reject_overflow(self):
        plans = sources.Sources(self.stock, self.overlay, self.root / 'tmp', {})
        plans.imports['Test'] = [{'from': 'Source', 'ref': 'PhysicsRef'}]
        aliases = {f'File{i}': 'Original' for i in range(ls.DECLARATION_LIMIT)}
        with self.assertRaisesRegex(ValueError, '1024'):
            plans.prepare([], aliases)
        with self.assertRaisesRegex(ValueError, '1024'):
            ls.stage_mod(self.root / 'mod', ls.manifest(), aliases, plans.imports)

    def test_component_import_follows_local_links_and_keeps_base_files(self):
        base = {fmt.actor_path('Boat'): fmt.byml.dumps({'Components': {}}),
                'Shared.bgyml': b'base'}
        donor = {fmt.actor_path('Source'): fmt.byml.dumps({'Components': {'PhysicsRef': '?Body.bgyml'}}),
                 'Body.bgyml': fmt.byml.dumps({'Files': ['Work/Shared.gyml', 'Work/Shape.gyml']}),
                 'Shape.bgyml': fmt.byml.dumps({'Parent': 'Work/Body.gyml'}),
                 'Shared.bgyml': b'other', 'Unused.bgyml': b'unused'}
        result = sources.join_actor('Boat', base, {'Source': donor}, [{'from': 'Source', 'ref': 'PhysicsRef'}])
        self.assertEqual(result['Shared.bgyml'], b'base')
        self.assertEqual(result['Shape.bgyml'], donor['Shape.bgyml'])
        self.assertNotIn('Unused.bgyml', result)
        self.assertEqual(fmt.byml.loads(result[fmt.actor_path('Boat')])['Components']['PhysicsRef'], '?Body.bgyml')
        self.assertEqual(fmt.byml.loads(base[fmt.actor_path('Boat')])['Components'], {})

    def test_private_paths_fail_closed(self):
        plans = sources.Sources(self.stock, self.overlay, self.root / 'tmp', {})
        with self.assertRaisesRegex(ValueError, 'Missing original'):
            plans.use('New', 'Source')
        self.add(self.stock, 'Source', b'unchanged')
        plans.use('New', 'Source')
        for path in ('New', 'Source'):
            with self.assertRaisesRegex(ValueError, 'private Longshot alias'):
                plans.use(path, 'Source')
        self.assertIsNone(sources.template('Model/OriginalWork.New.bfres.zs'))
        self.assertEqual(sources.template(sources.animation(sources.RUN)),
                         sources.animation('Enemy_MiddleBoss_GerudoThief_Animation'))

    @unittest.skipUnless(os.getenv('LONGSHOT_BUILDER'), 'Set LONGSHOT_BUILDER to run the official tools')
    def test_real_builder_shared_donor_and_component_imports(self):
        builder = Path(os.environ['LONGSHOT_BUILDER']).resolve()
        common = b'unchanged model material' * 40
        model = 'Model/Obj_Flag_A.Obj_Flag_A_01.bfres.zs'
        self.add(self.stock, model, common)
        self.add(self.overlay, model, common + b'edit at original name')
        variants = [f'Model/Obj_Flag_A.Skiff_{i}.bfres.zs' for i in range(2)]
        for i, path in enumerate(variants):
            self.add(self.overlay, path, common + bytes([i]))

        actor = sources.BOATS[0]
        refs = ('PhysicsRef', 'AttentionSenderRef', 'EventPerformerRef', 'LODRef', 'BeforehandLoadEventRef')
        files = {f'{ref}.bgyml': fmt.byml.dumps({'Name': ref}) for ref in refs}

        def pack(name, selected):
            components = {ref: f'?{ref}.bgyml' for ref in selected}
            params = {fmt.actor_path(name): fmt.byml.dumps({'Components': components})}
            return fmt.zsmod.sarc_pack({**params, **{v[1:]: files[v[1:]] for v in components.values()}})

        for name, selected in [('Land_LakeHrl_FarmBoat_A_01', []), ('Obj_Flag_A_01', refs[:1]),
                               ('Obj_LakeHrl_StoneTablet_A_01', refs[1:3]),
                               ('EnvironmentalAnimal_Bird_Single', refs[3:4]), ('EventRequestActor', refs[4:])]:
            self.add(self.stock, sources.actor_path(name), pack(name, selected))
        self.add(self.overlay, sources.actor_path(actor), pack(actor, refs))
        (self.overlay.parent / 'BUILD.json').write_text(json.dumps({'outputs': self.outputs}))
        before = {name: (self.overlay / name).read_bytes() for name in self.outputs}
        out = self.root / 'multi.lsmod'
        with (patch.object(ls.install, 'validate_romfs'), patch.object(ls.install, 'check_package'),
              patch.object(ls.zsmod, 'dicts_by_id', return_value={})):
            ls.build(self.stock, builder, ls.manifest(), out, self.overlay.parent, multi_source=True)
        report = json.loads(out.with_suffix('.lsmod.json').read_text(encoding='utf-8'))
        self.assertEqual(report['whole_files'], [])
        self.assertEqual(report['declarations'], 7)
        self.assertEqual([a['ref'] for a in report['component_imports'][actor]], list(refs))
        with ZipFile(out) as package:
            script = package.read('src/content.ts').decode()
            self.assertIn(f'changeActor({{ actor: "{actor}"', script)
            self.assertIn('content.changeActor', tomllib.loads(package.read('mod.toml').decode())['requires'])
            for name in variants:
                self.assertEqual(report['patched_aliases'][name], model)
                self.assertLess(report['patch_bytes'][name]['literal'], len(common))
                self.assertIn('romfs/' + name + '.lspatch', package.namelist())
            self.assertNotEqual(*[package.read('romfs/' + name + '.lspatch') for name in variants])
        self.assertEqual(before, {name: (self.overlay / name).read_bytes() for name in self.outputs})

    @unittest.skipUnless(os.getenv('LONGSHOT_BUILDER'), 'Set LONGSHOT_BUILDER to run the official tools')
    def test_real_builder_round_trip(self):
        builder = Path(os.environ['LONGSHOT_BUILDER']).resolve()
        self.add(self.stock, 'Test/map.bin', b'original' * 128)
        self.add(self.overlay, 'Test/map.bin', b'original' * 127 + b'modified')
        self.add(self.stock, 'Test/source.bin', b'alias source')
        self.add(self.overlay, 'Test/extra.bin', b'alias source')
        self.add(self.overlay, 'Test/new.bin', b'custom')
        (self.overlay.parent / 'BUILD.json').write_text(json.dumps({'outputs': self.outputs}))
        for info in (ls.manifest(), ls.manifest(version='1.0.0')):
            with self.subTest(mod_id=info['id']):
                self.check_round_trip(builder, info)

    def check_round_trip(self, builder, info):
        out = self.root / 'output directory' / 'test.lsmod'
        folder = self.root / 'longshot'
        # Only the game-specific input checks and the game's compression dictionary need fixtures.
        with (patch.object(ls.install, 'validate_romfs'), patch.object(ls.install, 'check_package'),
              patch.object(ls.zsmod, 'dicts_by_id', return_value={})):
            ls.build(self.stock, builder, info, out, self.overlay.parent,
                     release_folder=folder if 'license' in info else None)
        report = json.loads(out.with_suffix('.lsmod.json').read_text(encoding='utf-8'))
        with ZipFile(out) as package:
            packed = tomllib.loads(package.read('mod.toml').decode('utf-8'))
            self.assertEqual(packed, info)
            if 'license' in info:
                self.assertEqual(package.read('LICENSE'), ls.LICENSE_FILE.read_bytes())
                actual = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
                self.assertEqual(actual, {n: package.read(n) for n in package.namelist()})
            else:
                self.assertNotIn('LICENSE', package.namelist())
                self.assertFalse(folder.exists())
        for key in ('id', 'version', 'author', 'license', 'sourceCode'):
            self.assertEqual(report.get(key), packed.get(key))
        self.assertEqual(report['patches'], ['Test/map.bin'])
        self.assertEqual(report['aliases'], {'Test/extra.bin': 'Test/source.bin'})
        self.assertEqual(report['whole_files'], ['Test/new.bin'])
        self.assertEqual((self.stock / 'Test/map.bin').read_bytes(), b'original' * 128)
        self.assertTrue((self.overlay / 'Test/map.bin').is_file())


if __name__ == '__main__':
    unittest.main()
