"""Check the release entry point with synthetic inputs and the packaged artwork."""
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import build_longshot_452 as current
import longshot_scenery as scenery


class ReleaseTests(unittest.TestCase):
    def test_count_and_pack_use_the_same_isolated_stage(self):
        ls = current.release.split.ls
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            native, game = root / 'native', root / 'romfs'
            for count, options in ((True, ['--count-only']),
                                   (False, ['--from-build', str(native), '--builder', 'longshot-builder'])):
                argv = ['build_longshot_452.py', '--romfs', str(game), *options]
                with (self.subTest(count=count), patch.object(sys, 'argv', argv),
                      patch.object(current, 'configure'), patch.object(ls, 'validate_game'),
                      patch.object(ls, 'build_overlay', return_value=native) as generate,
                      patch.object(current, 'stage', return_value=227) as stage,
                      patch.object(current, 'count_pair') as report,
                      patch.object(current.release, 'build') as build):
                    current.main()
                    self.assertEqual(generate.called, count)
                    staged = stage.call_args.args[2]
                    self.assertNotEqual(staged, native)
                    stage.assert_called_once_with(game, native, staged, omit_hike_pot=True)
                    if count:
                        report.assert_called_once_with(game, staged)
                        build.assert_not_called()
                    else:
                        self.assertEqual(build.call_args.args[0].from_build, staged)
                        report.assert_not_called()

    def test_pot_filter_only_changes_the_expected_placement(self):
        other = {'Gyaml': 'LakePot', 'Hash': 31}
        pot = {'Gyaml': 'TheHike_TravelPot', 'Hash': 32}
        scene = {'Actors': [other, pot]}
        with self.assertRaises(ValueError):
            scenery.remove_hike_pot(scene, {'hash': 31})
        self.assertTrue(scenery.remove_hike_pot(scene, {'hash': 32}))
        self.assertEqual(scene['Actors'], [other])
        self.assertFalse(scenery.remove_hike_pot(scene, None))

    def test_both_listings_include_the_cover_and_gallery(self):
        ls = current.release.split.ls
        main, assets = current.release.split.manifests(ls.manifest(version=current.VERSION), True, True)
        self.assertIn(f"{assets['id']} = 4.5.2", main['dependencies'])
        with tempfile.TemporaryDirectory() as temp:
            for info, text in zip((main, assets), current.release.descriptions(main, assets)):
                folder = Path(temp) / info['id'].split('/')[1]
                ls.stage_mod(folder, info, {}, readme=text)
                metadata = tomllib.loads((folder / 'mod.toml').read_text(encoding='utf-8'))
                self.assertEqual(metadata['images'], ['preview.jpg', *ls.GALLERY])
                for name in metadata['images']:
                    self.assertTrue((folder / name).is_file())
                self.assertIn('## Additional Credits', text)
                self.assertIn('game version 1.1.1', text)
                self.assertIn('snaildev99', text)
                self.assertIn('z3ph0s', text)
