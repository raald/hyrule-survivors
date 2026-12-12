"""Two crosswise Impa bookcases with a single stocked shelf each."""
import json
import math

import castle_impa as impa
from lake_details import place


TAG = impa.TAG
CABINET = TAG + 'LibraryCase'
BOOKS = TAG + 'LibraryRow'
PACK_ACTORS = (CABINET, BOOKS)
FURNITURE_ASSETS = impa.ASSETS.with_name('castle-library')
FRAME_ASSETS = FURNITURE_ASSETS / 'frame'
ROW_ASSETS = FURNITURE_ASSETS / 'books'
# The frame and backing belong to the house, while the books are in the
# separate Impa props model. Both cuts use the same local origin.
FRAME_CUTS = tuple((index, (3.70, .56, .55), (4.65, 3.66, 6.14)) for index in (8, 28))
ROW_CUTS = ((23, (3.86, 2.315, .78), (4.38, 2.825, 3.29)),)


def extract(house, props):
    import zstandard
    from castle_bedroom import HOUSE

    for role, source, expected, cuts, directory in (
        ('LibraryCase', house, (HOUSE, 40), FRAME_CUTS, FRAME_ASSETS),
        ('LibraryRow', props, (impa.SOURCE, 34), ROW_CUTS, ROW_ASSETS),
    ):
        model, details = impa.crop_static_prop(source, TAG + role, expected, cuts)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f'{role}.bfres.zs').write_bytes(zstandard.ZstdCompressor(level=10).compress(model))
        (directory / 'models.json').write_text(json.dumps({role: details}, indent=2) + '\n')


def add(static, plan, used, srts, maps, tables, resource, raw, api):
    from castle_bedroom import HOUSE, HOUSE_HASH, HOUSE_SCENE

    frame, frame_assets = impa.prepare_extracted(
        maps, tables, resource, raw, api, TAG, HOUSE, impa.PROJECT, HOUSE_SCENE,
        HOUSE_HASH, FRAME_ASSETS, solid_roles={'LibraryCase'})
    row, row_assets = impa.prepare_extracted(
        maps, tables, resource, raw, api, TAG, impa.SOURCE, impa.PROJECT, impa.SCENE,
        impa.MARKER, ROW_ASSETS, visual_only=True)
    shelves = []
    rotation = [0., math.pi / 2, 0.]
    scale = [1.] * 3
    x, y, z = plan['origin']
    for i, (offset, book_bay) in enumerate(((-37.34, 0.), (-30.72, 2.63))):
        position = api.static_props.fit(frame['LibraryCase'], [x + offset, z - 44.05], y + .025,
                                        rotation, scale, api)
        bounds = api.market_groups.bounds(frame['LibraryCase'], rotation, scale, position, api)
        case = place(static, CABINET, f'{CABINET}/{i}', position, rotation, scale, used, srts, api)
        books_at = api.local_offset(position, rotation, [0., .008, book_bay])
        books = place(static, BOOKS, f'{CABINET}/{i}/Books', books_at, rotation, scale, used, srts, api)
        book_bounds = api.market_groups.bounds(row['LibraryRow'], rotation, scale, books_at, api)
        shelves.append(dict(case=dict(case, **frame_assets['LibraryCase'], bounds=bounds),
                            books=dict(books, **row_assets['LibraryRow'], bounds=book_bounds)))
    return shelves
