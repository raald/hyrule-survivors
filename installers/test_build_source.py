"""Verify that a player can rebuild from a source export without exporting local outputs."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import build_source


class SourceTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name).resolve()
        with ZipFile(build_source.build(self.work / 'first.zip')) as package:
            package.extractall(self.work)
        self.root, = self.work.glob('The-Light-Between-Ages-*')

    def test_round_trip_excludes_patches_builds_and_game_files(self):
        for name in ('longshot/mod.toml', 'longshot/romfs/actor.pack.zs.lspatch', 'dist/local.lsmod',
                     'dist/longshot-split/main/mod.toml', 'dist/longshot-split/assets/romfs/a.zs.lspatch',
                     'romfs/event.bfevfl', 'installers/templates/script.ainb', 'installers/local.bgyml',
                     'installers/extracted-assets/secret.py', 'mod-source/LakeHyliaHousing/tools/test.zs'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'local game data')
        with ZipFile(self.work / 'first.zip') as first, ZipFile(
                build_source.build(self.work / 'next.zip', self.root)) as second:
            self.assertEqual(first.namelist(), second.namelist())
            for name in first.namelist():
                self.assertEqual(first.read(name), second.read(name))
                self.assertNotIn(Path(name).suffix, {'.bfevfl', '.ainb', '.bgyml', '.lspatch', '.lsmod', '.zs'})
            self.assertIn('/longshot/', (self.root / '.gitignore').read_text().splitlines())
            for script in ('build_source.py', 'build_longshot.py', 'build_longshot_split.py',
                           'build_longshot_440.py', 'longshot_shared.py',
                           'longshot_delta.py', 'longshot_sources.py', 'longshot_outfits.py'):
                self.assertTrue((self.root / 'installers' / script).is_file())

    def test_binary_in_text_path_cannot_replace_previous_source_zip(self):
        output = self.work / 'existing.zip'
        output.write_bytes(b'keep')
        (self.root / 'installers' / 'mistake.py').write_bytes(b'LSPATCH\0')
        with self.assertRaisesRegex(ValueError, 'binary data'):
            build_source.build(output, self.root)
        self.assertEqual(output.read_bytes(), b'keep')

    def test_sources_reject_symlinked_inputs(self):
        try:
            (self.root / 'installers' / 'stray.py').symlink_to(self.root / 'LICENSE')
        except OSError:
            self.skipTest('Creating symlinks requires additional permissions here')
        with self.assertRaisesRegex(ValueError, 'regular source file'):
            build_source.build(self.work / 'unsafe.zip', self.root)
