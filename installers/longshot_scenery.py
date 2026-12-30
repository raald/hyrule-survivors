"""Stage the stable pair in a copy, preserving the original native overlay."""

import json
from pathlib import Path
import shutil

from templates.install import check_package
from longshot_sources import actor_path, fmt, members

SCENERY = ('SnowMountain_', 'BurntMountain_', 'DuskIsland_', 'TheHike_')
STATIC = 'Phive/RigidBodyControllerEntityParam/Ptm_FldObjStatic_01_StaticBody.phive__RigidBodyControllerEntityParam.bgyml'
PHYSICAL = 'Phive/RigidBodyEntityParam/Ptm_FldObjStatic_00_Physical.phive__RigidBodyEntityParam.bgyml'


def compact(name, files, resident):
    """Share stock static physics only on generated, single-body terrain."""
    if not name.startswith(SCENERY):
        return None
    controller = fmt.controller_path(name)
    unit = f'Phive/RigidBodyControllerEntityParam/{name}_Body.phive__RigidBodyControllerEntityParam.bgyml'
    body = f'Phive/RigidBodyEntityParam/{name}_Physical.phive__RigidBodyEntityParam.bgyml'
    shape = fmt.shape_path(name)
    model = f'Component/ModelInfo/{name}.engine__component__ModelInfo.bgyml'
    expected = {fmt.actor_path(name), fmt.physics_path(name), controller, unit, body, shape}
    if not name.endswith('_Bank'):
        expected.add(model)
    if files.keys() != expected or files[unit] != resident[STATIC]:
        return None
    if model in files and fmt.byml.loads(files[model]) != {'FmdbName': name, 'ModelProjectName': 'Obj_Flag_A'}:
        return None
    if set(fmt.byml.loads(files[shape])) != {'AutoCalc', 'Polytope'}:
        return None

    bindings = fmt.byml.loads(files[controller])
    if bindings != {
        'ControllerEntityNamePathAry': [{'FilePath': fmt.work(unit), 'Name': 'Body'}],
        'RigidBodyEntityNamePathAry': [{'FilePath': fmt.work(body), 'Name': 'Physical'}],
        'ShapeNamePathAry': [{'FilePath': fmt.work(shape), 'Name': 'Physical'}],
    }:
        return None
    params = fmt.byml.loads(files[body])
    if params != {'LayerEntity': 'GroundObject', 'MotionType': 4269567940, 'ShapeName': 'Physical'}:
        return None

    # As in stock field props, inherit only the shape name. The collision
    # geometry, ground layer and fixed motion still belong to this actor.
    bindings['ControllerEntityNamePathAry'][0]['FilePath'] = fmt.work(STATIC)
    overrides = {'$parent': fmt.work(PHYSICAL), 'LayerEntity': params['LayerEntity'], 'MotionType': params['MotionType']}
    result = dict(files)
    del result[unit]
    result[controller] = fmt.byml.dumps(bindings)
    result[body] = fmt.byml.dumps(overrides)
    resolved = fmt.byml.loads(result[body])
    resolved.pop('$parent')
    if fmt.byml.dumps({**fmt.byml.loads(resident[PHYSICAL]), **resolved}) != files[body]:
        raise ValueError(f'{name} would change its physical parameters')
    return result


def remove_hike_pot(field, placement):
    """Leave other travel pots, return flows and the native test map intact."""
    pots = [a for a in field['Actors'] if a['Gyaml'] == 'TheHike_TravelPot']
    if not pots and placement is None:
        return False  # A previous staging pass already removed the pot.
    if placement is None or len(pots) != 1 or pots[0]['Hash'] != placement['hash']:
        raise ValueError('Expected exactly the surveyed adult lake travel pot')
    field['Actors'].remove(pots[0])
    return True


def stage(romfs, source, output, *, omit_hike_pot=False):
    if output.is_relative_to(source) or output.is_relative_to(romfs):
        raise ValueError('Choose a fresh output directory outside both inputs')
    check_package(source)
    dictionaries = fmt.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')

    def raw(path):
        return fmt.zsmod.unzs(path.read_bytes(), dictionaries)[0]

    resident = members(raw(romfs / 'Pack/ResidentCommon.pack.zs'))
    budgets = fmt.ResourceTable(raw(source / 'romfs' / fmt.RESTBL))
    manifest = json.loads((source / 'BUILD.json').read_text(encoding='utf-8'))
    if omit_hike_pot and 'the_hike' not in manifest['sites']['lake']:
        raise ValueError('Use a current native overlay with the mountain approaches or omit --from-build.')
    shutil.copytree(source, output)
    if omit_hike_pot:
        lake = manifest['sites']['lake']
        placement = lake['the_hike'].pop('travel_pot', None)
        key = 'Banc/HyruleField/HyruleField_Adult_Dynamic.bcett.byml.zs'
        path = output / 'romfs' / key
        field = fmt.byml.loads(raw(path))
        if remove_hike_pot(field, placement):
            data = fmt.byml.dumps(field)
            if len(data) > budgets.get(key):
                raise ValueError(f'Insufficient resource budget for {key}')
            path.write_bytes(fmt.zsmod.zs(data, 0, {}, level=1))
            manifest['outputs'][key]['uncompressed_bytes'] = len(data)
            next(s for s in lake['scenes'][placement['scene']] if s['path'] == key)['added'] -= 1
    changed = 0
    for key, info in manifest['outputs'].items():
        if not key.startswith('Pack/Actor/') or not key.endswith('.pack.zs'):
            continue
        name = Path(key).name.removesuffix('.pack.zs')
        if key != actor_path(name) or not name.startswith(SCENERY) or (romfs / key).exists():
            continue
        path = output / 'romfs' / key
        original = raw(path)
        files = compact(name, members(original), resident)
        if files is None:
            continue
        packed = fmt.zsmod.sarc_pack(files, like=original)
        if members(packed) != files:
            raise ValueError(f'Could not round-trip {key}')
        for resource, data in [(key, packed), *files.items()]:
            if len(data) > budgets.get(resource):
                raise ValueError(f'Insufficient resource budget for {resource}')
        path.write_bytes(fmt.zsmod.zs(packed, 0, {}, level=1))
        info['uncompressed_bytes'] = len(packed)
        changed += 1
    (output / 'BUILD.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    check_package(output)
    return changed
