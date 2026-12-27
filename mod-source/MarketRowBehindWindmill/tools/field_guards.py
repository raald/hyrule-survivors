"""Local enemy settings for outdoor fights on custom terrain."""

# These fighters can be out of range when the previous grove is cleared.
# Only their outdoor placements use the longer ranges. Keep tower flyers
# and all stock settings intact.
SHORT_RANGE = ('TorchSlug', 'Bubble_Blue', 'Guay_Fixed', 'Keese_Fire', 'Bari', 'Dekubaba')

FIGHTERS = {
    **{kind: 'Enemy_Dusk_'+kind for kind in SHORT_RANGE},
    'Stalfos': 'Enemy_Dusk_Stalfos',
    'Wolfos': 'Enemy_Dusk_Wolfos',
    'Wolfos_White': 'Enemy_Duality_Wolfos_White',
}


def install(kind, maps, tables, resource, raw, api):
    from encounters import clone_pack

    name = FIGHTERS[kind]

    def pursuit(data):
        # Preserve the actor's own attack selection, obstacle checks,
        # gravity and retreat. Only a failed path may be ignored.
        data.update(ForceAccessibleEvenIfPathFailed=True, IsReturnToHomePosition=False,
                    KeepBattleDistance=19. if kind == 'Wolfos_White' else 26.)

    def edit(source, components, param, private):
        if kind in SHORT_RANGE:
            return  # Only the local ActorInfo distances differ.

        def tune(table):
            settings = table['Components']
            settings['EnemyCommonParam'] = '?' + param(settings['EnemyCommonParam'][1:], pursuit)
        components['GameParameterTableRef'] = '?' + param(components['GameParameterTableRef'][1:], tune)

    path, data = clone_pack('Enemy_'+kind, resource, tables, raw, api, edit, name=name)
    maps[path] = data
    if kind == 'Stalfos' or kind in SHORT_RANGE:
        # The next grove can be over 50 m away at the reveal. The native
        # radii can be as short as 20 m. Match the outdoor Gibdo here.
        rows = tables[api.fmt.ACTORINFO]
        local, = (r for r in rows if r['__RowId'] == name)
        gibdo, = (r for r in rows if r['__RowId'] == 'Enemy_Gibdo')
        for key in ('CalcRadius', 'DisplayRadius', 'LoadRadius'):
            local[key] = max(local[key], gibdo[key])


def prepare(kind, params, *, grove=False):
    if kind in SHORT_RANGE:
        return FIGHTERS[kind] if grove else 'Enemy_'+kind
    if kind not in FIGHTERS:
        return 'Enemy_'+kind
    # The hollow and wave logic already control when combat starts. There
    # are no dungeon room indices on either overworld map.
    params['IsDungeonRoomCheckDisable'] = True
    # Stalfos must complete their own LandBattle_Appear sequence. Only
    # the wolves enter battle directly on initialization.
    if kind != 'Stalfos':
        params.update(IsStartForceBattle=True, IsEnterLandBattleOnInitialization=True)
    return FIGHTERS[kind]
