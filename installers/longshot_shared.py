"""Share equivalent v1 component donors within each stable Longshot package."""

from longshot_sources import BOATS, INTERACTIONS, Sources, actor_path, dependencies, fmt


def _redirect(files, paths):
    """Relocate local BYML members and their exact links, never arbitrary strings."""
    links = {'?' + old: '?' + new for old, new in paths.items()}
    links.update({fmt.work(old): fmt.work(new) for old, new in paths.items()})

    def replace(value):
        if isinstance(value, str):
            return links.get(value, value)
        if isinstance(value, dict):
            return {k: replace(v) for k, v in value.items()}
        if isinstance(value, list):
            return [replace(v) for v in value]
        return value

    result = {}
    needles = [key.encode() for key in links]
    for path, data in files.items():
        target = paths.get(path, path)
        if target in result:
            raise ValueError(f'Shared component path collision at {target}.')
        if any(key in data for key in needles):
            if not path.endswith('.bgyml'):
                raise ValueError(f'Unexpected component link outside BYML in {path}.')
            data = fmt.byml.dumps(replace(fmt.byml.loads(data)))
        result[target] = data
    return result


class SharedSources(Sources):
    """Reuse the first equivalent actor's existing, budgeted component paths."""

    def __init__(self, romfs, overlay, scratch, dictionaries):
        super().__init__(romfs, overlay, scratch, dictionaries)
        self._profiles = {}
        self._budgets = fmt.ResourceTable(self.raw(overlay / fmt.RESTBL))

    def compose(self, actor, files, source, groups, direct):
        if actor in BOATS:
            # Keep each sea's hull, Check action and event performer together.
            family = actor.split('_', 1)[0]
        elif actor in INTERACTIONS:
            family = INTERACTIONS[actor]
        else:
            return super().compose(actor, files, source, groups, direct)

        root = fmt.actor_path(actor)
        components = fmt.byml.loads(files[root])['Components']
        parts = {}
        for _, refs, _ in groups:
            for ref in refs:
                dependencies(files, components[ref].removeprefix('?'), parts)

        # Compare *all* client fields, geometry, controller settings and local
        # references. The placeholder is only a comparison key, never shipped.
        neutral = {path: path.replace('/' + actor, '/@owner') for path in parts}
        normalized = _redirect(parts, neutral)
        key = family, tuple(sorted(normalized.items()))
        if key not in self._profiles:
            self._profiles[key] = {token: path for path, token in neutral.items()}
            return super().compose(actor, files, source, groups, direct)

        owner = self._profiles[key]
        paths = {path: owner[token] for path, token in neutral.items()}
        shared = _redirect(files, paths)
        for path in files.keys() - parts.keys() - {root}:
            if shared[path] != files[path]:
                raise ValueError(f'{actor} uses a shared component outside its donor at {path}.')
        for path in (*paths.values(), root):
            if len(shared[path]) > self._budgets.get(path):
                raise ValueError(f'{actor} exceeds the resource budget for {path}.')
        if len(fmt.zsmod.sarc_pack(shared)) > self._budgets.get(actor_path(actor)):
            raise ValueError(f'Sharing exceeds the actor pack budget for {actor}.')

        # Sources.compose compares the actual reassembled members to "shared".
        # Undoing the relocation must also recover every original byte, including
        # the actor's own identity, Talk/Check client names and event references.
        super().compose(actor, shared, source, groups, direct)
        if _redirect(shared, {new: old for old, new in paths.items()}) != files:
            raise ValueError(f'Component sharing changed the contents of {actor}.')
