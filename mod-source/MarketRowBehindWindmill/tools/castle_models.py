"""Generate castle furniture in the installer's temporary source tree."""
import argparse
from pathlib import Path

import build_row as api
import castle_armory as armory
import castle_bedroom as bedroom
import castle_corridor_props as corridors
import castle_impa as impa
import castle_library as library


def compile_assets(romfs):
    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')

    def model(project, name):
        path = romfs / 'Model' / f'{project}.{name}.bfres.zs'
        return api.zsmod.unzs(path.read_bytes(), dictionaries)[0]

    props = model(impa.PROJECT, impa.SOURCE)
    house = model(bedroom.PROJECT, bedroom.HOUSE)
    impa.extract(props, impa.ASSETS)
    impa.extract(model(impa.MARKET_PROJECT, impa.MARKET_PROJECT), impa.MARKET_ASSETS, market=True)
    bedroom.extract(house)
    library.extract(house, props)
    corridors.compile_assets(romfs)
    armory.extract(model(armory.SOURCE, armory.SOURCE))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, required=True)
    compile_assets(parser.parse_args().romfs)
