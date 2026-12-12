"""Castle story translations keyed by native message labels, independent of flow order."""
from functools import cache
import json
from pathlib import Path
import textwrap


@cache
def catalog(language):
    if language not in ('de', 'fr', 'es', 'it'):
        return {}
    path = Path(__file__).with_name('princess_plan_text') / (language + '.json')
    return json.loads(path.read_text(encoding='utf-8'))


def localize(language, section, source, *, width=None):
    translations = catalog(language)
    if not translations:
        return source
    table = translations[section]
    if table.keys() != source.keys():
        raise ValueError(f'{language}/{section} message labels differ: {table.keys() ^ source.keys()}')
    if not width:
        return table
    return {key: '\n'.join(textwrap.fill(line, width=width, break_long_words=False, break_on_hyphens=False)
                           for line in text.split('\n')) for key, text in table.items()}


def dialogue(language, pages):
    if not catalog(language):
        return pages
    result = {}
    for actor, source in pages.items():
        key = actor.removeprefix('HyruleCastle_KingsSecondHelping_').replace('HyruleCastle_PrincessPlan_', 'Plan.')
        result[actor] = localize(language, key, source, width=43)
    return result
