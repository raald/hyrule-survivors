"""Build the native overlay as a stable pair, or check its declaration budget."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import build_longshot_440 as release
import longshot_shared
import longshot_sources as sources

VERSION = '4.5.1'
PEAKS = ('MirageSea_IslandBoatPeaks', 'PalmIsland_ReturnBoatPeaks')
FIELDS = {'MirageSea/MirageSea_IceCavern': 'LightAges_MirageSea',
          'DesertProvinceFireTemple/DesertProvinceFireTemple': 'LightAges_DesertProvince'}
WINTER = {
    'Model/Enemy_Tektite_Blue.Enemy_Tektite_White.bfres.zs': 'Model/Enemy_Tektite_Blue.Enemy_Tektite_Blue.bfres.zs',
    'Model/Npc_Goron_GON_001.Npc_Goron_Snow.bfres.zs': 'Model/Npc_Goron_GON_001.Npc_Goron_GON_001.bfres.zs',
    'Tex/Mt_Body_Enemy_Tektite_Snow_Alb.bntx.zs': 'Tex/Mt_Body_Enemy_Tektite_Blue_Alb.bntx.zs',
    **{f'Tex/CmnTex_Chara_Mt_{part}_Npc_Goron_ICE_001_Alb.bntx.zs':
       f'Tex/CmnTex_Chara_Mt_{part}_Npc_Goron_GON_001_Alb.bntx.zs' for part in ('Skin', 'Face', 'Rock')},
    sources.actor_path('GoronBowl_Line'): sources.actor_path('Land_Zora_Snow_A_18'),
}


def stock_source(name):
    """Keep the original terrain and collision patch sources across field renames."""
    for current, previous in FIELDS.items():
        for folder in ('Banc/', 'Phive/StaticCompoundBody/'):
            if name.startswith(folder + current + '_'):
                old = name.replace(current, 'LightAges/' + previous, 1)
                return sources.template(old) or sources.map_template(old) or sources.layer_or_light_template(old)
    return WINTER.get(name)


class LocalSources(longshot_shared.SharedSources):
    def prepare(self, added, exact, *, split=False):
        super().prepare(added, exact, split=split)
        for name in sorted(set(added) - self.aliases.keys()):
            if source := stock_source(name):
                self.use(name, source)


def count_pair(romfs, package):
    """Run the same classification, component sharing and partition as the packer."""
    from longshot_outfits import share

    ls = release.split.ls
    ls.install.check_package(package)
    overlay = package / 'romfs'
    outputs = json.loads((package / 'BUILD.json').read_text(encoding='utf-8'))['outputs']
    dictionaries = ls.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')
    aliases, _, added, _ = ls.classify(romfs, overlay, outputs, dictionaries)
    with tempfile.TemporaryDirectory() as work:
        prepared = LocalSources(romfs, overlay, Path(work) / 'prepared', dictionaries)
        prepared.prepare(added, aliases, split=True)
        aliases.update(prepared.aliases)
        share(prepared, aliases)
        edits = {k: v for k, v in prepared.imports.items() if k not in prepared.interactions}
        interactions = {k: prepared.imports[k] for k in prepared.interactions}
        main, assets = release.partition(aliases, edits, interactions)
        for part, group, changes in (('Main', main, edits), ('Assets', assets, interactions)):
            total = len(group) + len(changes)
            print(f'{part}   {len(group)} aliases + {len(changes)} actor edits = {total}/{sources.DECLARATION_LIMIT}')


def configure(version):
    # Both archived modules bind BOATS by name. Keep the older variants available
    # when checking a previous release against the current build.
    sources.BOATS = longshot_shared.BOATS = tuple(dict.fromkeys(sources.BOATS + PEAKS))
    release.SharedSources = LocalSources
    release.VERSION = version


def main(default_build=None, *, version=VERSION):
    configure(version)
    if '--count-only' in sys.argv:
        parser = argparse.ArgumentParser(description=count_pair.__doc__)
        parser.add_argument('--count-only', action='store_true')
        parser.add_argument('--romfs', type=Path, required=True)
        parser.add_argument('--from-build', type=Path, default=default_build, required=default_build is None)
        args = parser.parse_args()
        count_pair(args.romfs.resolve(), args.from_build.resolve())
    else:
        release.main(default_build=default_build)


if __name__ == '__main__':
    main()
