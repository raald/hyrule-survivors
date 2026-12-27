"""Check the manual ZIP and its player commands without game files or downloads."""
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import build_patch


class PatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name) / 'Patch Test'
        with patch.object(build_patch, 'stage_ainb') as stage:
            output = build_patch.build(cls.work / 'release.zip')
            stage.assert_called_once()
        with ZipFile(output) as archive:
            archive.extractall(cls.work)
        cls.root = cls.work / build_patch.PACKAGE
        cls.tools = cls.root / 'tools'

    def test_patch_contents(self):
        self.assertEqual({p.name for p in self.root.iterdir()}, {'tools', 'START_HERE.html', *build_patch.GUIDES})
        self.assertEqual(len(build_patch.GUIDES), 5)
        self.assertFalse((self.tools / 'install.py').exists())
        self.assertFalse(any(p.suffix.lower() in {'.cmd', '.bat', '.ps1', '.exe', '.nup', '.zs'}
                             for p in self.root.rglob('*')))
        for path in ('LICENSE', 'patch.py', 'run_generator.py', 'requirements.txt', 'mod-info/mod.toml',
                     *json.loads((self.tools / 'build-assets.json').read_text(encoding='utf-8'))):
            self.assertTrue((self.tools / path).is_file(), path)

    def test_offline_guide(self):
        page = (self.root / 'START_HERE.html').read_text(encoding='utf-8')
        version = json.loads((self.tools / 'mod-info/mod.json').read_text(encoding='utf-8'))['version']
        self.assertIn(f'Mod {version}', page)
        self.assertNotIn('{{MOD_VERSION}}', page)
        self.assertIn('1.1.1', page)
        self.assertNotIn('exefs', page.lower())
        self.assertNotRegex(page, r'(?i)<(?:script|link|img|iframe)\b[^>]*\b(?:src|href)=')
        for name in build_patch.GUIDES:
            self.assertIn(f'href="{name}"', page)
        for command in ('-m pip --version', '-m pip install --only-binary=:all: --target tools/deps '
                        '-r tools/requirements.txt', 'tools/patch.py --romfs', '--output-dir'):
            self.assertIn(command, page)

    def test_quick_steps_cover_export_through_install(self):
        guides = {}
        for name in build_patch.GUIDES:
            guide = (self.root / name).read_text(encoding='utf-8')
            self.assertIn(f'PART {name[0]} OF 3', guide.splitlines()[0])
            self.assertIn('1.1.1', '\n'.join(guide.splitlines()[:6]), name)
            self.assertNotIn('exefs', guide.lower())
            self.assertNotIn('updated game', guide.lower())
            guides[name] = guide
        first = guides['1_create_romfs_folder.txt']
        last = guides['3_install_finished_mod.txt']
        for name in build_patch.GUIDES:
            if name.startswith('2_'):
                self.assertIn(name, first)
        for action in ('Extract game RomFS', 'Dump NUP', 'Dump RomFS', 'Full'):
            self.assertIn(action, first)
        for folder in ('romfs', 'Event', 'Model', 'Pack', 'RSDB', 'Mod Output'):
            self.assertIn(folder, first)
        for action in ('Add a folder', 'Open Mod Data Location', 'HyruleSurvivors-mod'):
            self.assertIn(action, last)
        windows = guides['2_patch_on_windows.txt']
        self.assertIn('winget install --id Python.Python.3.13', windows)
        self.assertIn('https://www.python.org/downloads/windows/', windows)

    def test_guides_and_commands(self):
        missing_game = self.work / 'missing romfs'
        for name in ('windows', 'linux', 'macos'):
            with self.subTest(system=name):
                guide = (self.root / f'2_patch_on_{name}.txt').read_text(encoding='utf-8')
                quick, separator, setup = guide.partition('\nINSTALL PYTHON')
                self.assertTrue(separator and setup.strip())
                commands = [shlex.split(line) for line in quick.splitlines()
                            if line.startswith(('py ', 'python3 ', 'python3.13 '))]
                check, download, generate = commands
                python = check[:-3]
                self.assertEqual(check, [*python, '-m', 'pip', '--version'])
                self.assertEqual(download, [*python, '-m', 'pip', 'install', '--only-binary=:all:',
                                            '--target', 'tools/deps', '-r', 'tools/requirements.txt'])
                self.assertEqual(generate, [*python, 'tools/patch.py', '--romfs', 'PATH 1',
                                            '--output-dir', 'PATH 2'])
                self.assertIn('--romfs "PATH 1" --output-dir "PATH 2"', quick)
                self.assertIn('Mod Output', quick)
                self.assertIn('Created', quick)
                self.assertIn('3_install_finished_mod.txt', quick)
                if sys.version_info >= (3, 12):
                    # Edit the text exactly as a player would, keeping the quotes around paths.
                    line = next(s for s in quick.splitlines() if 'tools/patch.py --romfs' in s)
                    edited = line.replace('PATH 1', str(missing_game)).replace('PATH 2', str(self.work))
                    result = self.run_patch(*shlex.split(edited)[len(python) + 1:])
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('1_create_romfs_folder.txt', result.stderr)

    def run_patch(self, *args):
        return subprocess.run([sys.executable, '-B', 'tools/patch.py', *args],
                              cwd=self.root, capture_output=True, text=True)

    @unittest.skipUnless(sys.version_info >= (3, 12), 'The patcher runs on Python 3.12 or newer')
    def test_no_automatic_install_or_overwrite(self):
        game = self.work / 'Game' / 'romfs'
        output = self.work / 'Mod Output'
        existing = output / 'HyruleSurvivors-mod'
        existing.mkdir(parents=True)
        (existing / 'keep').write_text('old')
        for path in ('Pack/ZsDic.pack.zs', 'GameData/GameDataList.Product.110.byml.zs',
                     'RSDB/ActorInfo.Product.111.rstbl.byml.zs', 'RSDB/GameActorInfo.Product.111.rstbl.byml.zs',
                     'System/Resource/ResourceSizeTable.Product.111.Nin_Ounce_NVN2.rsizetable.zs',
                     'Event/EventFlow/WarpEvent.bfevfl', 'Event/EventFlow/Dm_SY_Ocarina.bfevfl',
                     'Event/EventFlow/Dm_SY_GetInEvent.bfevfl'):
            (game / path).parent.mkdir(parents=True, exist_ok=True)
            (game / path).touch()
        self.assertNotEqual(self.run_patch().returncode, 0)
        for folder, message in ((game, 'outside'), (output, 'already exists'), (self.work, 'pip command')):
            result = self.run_patch('--romfs', game, '--output-dir', folder)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
        self.assertEqual((existing / 'keep').read_text(), 'old')
        self.assertFalse((game / 'HyruleSurvivors-mod').exists())

    def test_patch_cli_has_no_profile_or_install_options(self):
        help_text = self.run_patch('--help')
        self.assertEqual(help_text.returncode, 0, help_text.stderr)
        for option in ('--romfs', '--output-dir'):
            self.assertIn(option, help_text.stdout)
        for option in ('--mods', '--longshot-profile', '--nup', '--create-mods'):
            self.assertNotIn(option, help_text.stdout)

    def test_unexpected_files_stop_packaging(self):
        def unexpected(tools, work):
            (tools / 'unexpected.ps1').touch()

        with patch.object(build_patch, 'stage_ainb', unexpected), self.assertRaisesRegex(ValueError, 'unexpected.ps1'):
            build_patch.build(self.work / 'bad.zip')
        self.assertFalse((self.work / 'bad.zip').exists())


if __name__ == '__main__':
    unittest.main()
