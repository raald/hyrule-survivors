"""The Lake Lab's Sightseeing Cucco rental with Castle Town's native dog chase."""
import argparse
import math
from pathlib import Path
import struct

from carpenter_flags import LAB_SPIRIT, name_hash
from character_dialogue import colored_text
import character_talk as talk
import cucco_flight
import fortress_visit
import prop_check
from light_temple_echo import FLAG_DONOR, Graph
import neighborhood
import pedestal_quest
import pond_round
from waystone_travel import EventGraph

ACTOR = 'LakeHyliaHousing_CuccoCompanion'
FOLLOWING = ACTOR + '_Following'
HELD = ACTOR + '_Held'
BOUND = ACTOR + '_WingBind'
BARREL_LOCK = ACTOR + '_BarrelCheckLocked'
JOINED = ACTOR + '_JoinedThisMap'
FIELD_PRESENCE = ACTOR + '_AtLakeOrRented_Exp'
ON_EPONA = ACTOR + '_OnEpona'
SEAT = ACTOR + '_RidingPosition'
RIDING_GEAR = ACTOR + '_RidingGear'
# Down from the mounted chest and behind Link. Only the charge needs
# 30 cm of extra lead to keep Cucci off Epona's tail at full speed.
RIDER_OFFSETS = ((0., -.56, -.88), (0., -.56, -.86), (0., -.57, -.83),
                 (0., -.58, -.80), (0., -.59, -.47))
STILL_SPEED_MPS = .05
SEAT_TOLERANCE_M = .20
SHORE_TOLERANCE_M = .05
# Reuse the retired double-jump queue slot for a transient, per-ride check.
# This retired, map-reset slot now tracks the stationary birds' wing bind.
DUNE_BOUND = ACTOR + '_BoostWindow'
DUNE_BIRD = 'HountedWasteland_Cucci'
RACE_BIRD = 'MirageSea_LanternRunCucci'
RACE_JOINED = RACE_BIRD + 'Joined'
SEAT_CHECKED = ACTOR + '_BoostQueued'
TRANSIENT_FLAGS = (HELD, BOUND, BARREL_LOCK, JOINED, ON_EPONA, DUNE_BOUND, SEAT_CHECKED)
CUCCO = 'Animal_Cucco'
CUCCI_MODEL = 'Cucci_Gold'
CUCCI_FILE = f'Model/{CUCCO}.{CUCCI_MODEL}.bfres.zs'
DOG = 'Animal_Dog_Base'
DOG_FOLLOW = 'Animal_Dog_Follow.actionseq.root'
DOG_MOVE = '_LocalModule_9aad75d7270f.module'
DIRECT_MOVE = 'Common.runandwalkmovetotarget.module'
BARREL = ACTOR + '_Barrel'
SIGN = 'LakeHyliaHousing_SightseeingCuccoSign'
SIGN_MODEL = 'Obj_SignBoard_A_01'
SIGN_SHAPE = 'Obj_Kokiri_Signboard_A_01__Stick_Bottom_01'
BRAIN = ACTOR + '.brain.root'
FOLLOW = ACTOR + '.actionseq.root'
PACK = f'Pack/Actor/{ACTOR}.pack.zs'
BARREL_PACK = f'Pack/Actor/{BARREL}.pack.zs'
SIGN_PACK = f'Pack/Actor/{SIGN}.pack.zs'
FLOW = talk.flow_path(ACTOR)
SIGN_FLOW = talk.flow_path(SIGN)
CLIENT = f'Attention/ClientParam/{BARREL}_Check.game__attention__ClientParam.bgyml'
GRAB = 'Attention/ClientParam/Animal_Kokko_Grab.game__attention__ClientParam.bgyml'
PRIVATE_GRAB = GRAB.replace('Animal_Kokko', ACTOR)
GRAB_SENDER = f'Component/AttentionSenderParam/{ACTOR}.game__component__AttentionSenderParam.bgyml'
GRAB_GATE_PACK = 'Pack/Actor/Animal_Epona_Child.pack.zs'
GRAB_GATE_DONOR = 'Attention/ClientParam/Animal_Horse_Ride.game__attention__ClientParam.bgyml'
DOG_CONTAINER = 'Game/BSA/ActionSeqContainer/Animal_Dog_Follow.game__bsa__ActionSeqContainer.bgyml'
CUCCO_SCHEDULER = 'BSA/SchedulerParam/Kokko.game__bsa__SchedulerParam.bgyml'
CUCCO_WAIT = 'Work/Game/BSA/ActionSeqContainer/Kokko_Wait.game__bsa__ActionSeqContainer.gyml'
CUCCO_BSA = f'Component/BSAParam/{CUCCO}.game__component__BSAParam.bgyml'
STOCK_CHECK_EVENT = talk.TABLET
EVENT_DONORS = {talk.event_name(actor): STOCK_CHECK_EVENT for actor in (ACTOR, SIGN)}
WAIT_BRAIN_VERB = 1  # Kokko.brain.root's default Wait branch
DOG_TARGET_SLOT = 1
PERCH_RADIUS_M = .8
PERCH_HEIGHT_TOLERANCE_M = .35
STEP_OFF_DISTANCE_M = 1.6
CATCHUP_DISTANCE_M = 15.
CATCHUP_BEHIND_M = 4.
CATCHUP_SEARCH_M = 5.  # The stock dog search also covers the height of a mounted rider.
FIELD_ROAM_M = 850.  # From the lake perch past the far side of the Kokiri approach.
RENTAL_FEE = 50
RENT, LEAVE, RETURN = 9998, 9999, 9997
# Offer, rent, leave, insufficient funds, return offer, return choice, held hint.
CHOICES = {
    'en': ('Rent Sightseeing Cucco for {fee} Rupees?', 'Rent.', 'Leave.',
           'You need {fee} Rupees to rent Cucci.', 'Return Cucci to the perch?', 'Return Cucci.',
           'Set Cucci down first, then check\nthe barrel again.'),
    'de': ('Sightseeing Cucco für {fee} Rubine ausleihen?', 'Ausleihen.', 'Gehen.',
           'Du brauchst {fee} Rubine für Cucci.', 'Cucci zurück auf das Fass setzen?', 'Cucci zurückbringen.',
           'Setz Cucci erst ab und sieh dir\ndann das Fass noch einmal an.'),
    'es': ('¿Alquilar a Sightseeing Cucco por {fee} rupias?', 'Alquilar.', 'Salir.',
           'Necesitas {fee} rupias para alquilar a Cucci.', '¿Devolver a Cucci al barril?', 'Devolver a Cucci.',
           'Deja a Cucci en el suelo y vuelve\na examinar el barril.'),
    'fr': ('Louer Sightseeing Cucco pour {fee} rubis ?', 'Louer.', 'Partir.',
           'Il te faut {fee} rubis pour louer Cucci.', 'Rendre Cucci à son perchoir ?', 'Rendre Cucci.',
           'Pose Cucci, puis examine de\nnouveau le tonneau.'),
    'it': ('Noleggiare Sightseeing Cucco per {fee} rupie?', 'Noleggia.', 'Esci.',
           'Ti servono {fee} rupie per Cucci.', 'Riportare Cucci sul barile?', 'Restituisci Cucci.',
           'Posa Cucci a terra, poi esamina\ndi nuovo il barile.'),
    'nl': ('Cucci huren voor {fee} rupees?', 'Huren', 'Weggaan',
           'Je hebt {fee} rupees nodig voor Cucci.', 'Cucci terug op het vat zetten?', 'Terugbrengen',
           'Zet Cucci eerst neer en bekijk\nhet vat daarna opnieuw.'),
    'pl': ('Wypożyczyć Cucci za {fee} rupii?', 'Wypożycz', 'Wyjdź',
           'Potrzebujesz {fee} rupii, by wypożyczyć Cucci.', 'Oddać Cucci na beczkę?', 'Oddaj Cucci',
           'Najpierw odłóż Cucci i ponownie\nsprawdź beczkę.'),
    'ru': ('Взять Куччи напрокат за {fee} рупий?', 'Арендовать', 'Уйти',
           'Для аренды Куччи нужно {fee} рупий.', 'Вернуть Куччи на бочку?', 'Вернуть Куччи',
           'Сперва опусти Куччи, а затем\nснова осмотри бочку.'),
    'ja': ('{fee}ルピーでクッチをレンタルしますか？', '借りる', 'やめる',
           'クッチを借りるには{fee}ルピー必要です。', 'クッチを止まり木に返しますか？', '返す',
           'クッチを下ろしてから\nもう一度タルを調べてください。'),
    'ko': ('{fee}루피에 쿠치를 빌릴까요?', '빌리기', '나가기',
           '쿠치를 빌리려면 {fee}루피가 필요해요.', '쿠치를 통 위로 돌려보낼까요?', '돌려주기',
           '쿠치를 내려놓고 통을 다시 조사하세요.'),
    'pt': ('Alugar Cucci por {fee} rúpias?', 'Alugar', 'Sair',
           'Você precisa de {fee} rúpias para alugar Cucci.', 'Devolver Cucci ao poleiro?', 'Devolver',
           'Ponha Cucci no chão e examine\no barril novamente.'),
    'zh': ('要花{fee}卢比租借库奇吗？', '租借', '离开',
           '租借库奇需要{fee}卢比。', '要让库奇回到桶上吗？', '归还库奇',
           '请先放下库奇，再查看木桶。'),
    'TWzh': ('要花{fee}盧比租借庫奇嗎？', '租借', '離開',
           '租借庫奇需要{fee}盧比。', '要讓庫奇回到桶上嗎？', '歸還庫奇',
           '請先放下庫奇，再查看木桶。'),
}
RENTAL_CARDS = ('Offer', 'NeedRupees', 'OfferReturn', 'PutCucciDown')
SIGN_PAGES = {
    'Title': colored_text('Sightseeing Cucco', 0) + b' - Rent it now!',
    'Viewpoints': 'This highly motivated cucco will\ntake you to viewpoints you never\neven dreamed of.',
    'HowItWorks': 'How does Cucci the Sightseeing Cucco\nwork? First, pay the very attractive\nfee to borrow it.',
    'Follow': (b'Cucci will ' + colored_text('follow you around', 0) +
               b"\nwherever you go. Please don't forget\nto return it here before it gets tired!"),
    'Soar': (colored_text('Pick up', 0) + b' Cucci and ' + colored_text('jump', 0) +
             b' to soar\nhigh above the land.'),
    'Glide': 'Steer as you glide down. Land and\njump again for another flight.',
    'Rules': 'It is strictly forbidden to use Cucci\nto gain access to unreachable areas.',
    'Trust': 'We trust in our customers, and we\nreally appreciate your cooperation\non this topic!',
    'Farewell': 'Now go forth, pay, and soar!',
}


def messages(locale):
    offer, rent, leave, need, return_offer, return_cucci, held = (
        line.format(fee=RENTAL_FEE) for line in CHOICES.get(locale, CHOICES.get(locale[-2:], CHOICES['en'])))
    return {'Offer': offer, 'NeedRupees': need, 'OfferReturn': return_offer, 'PutCucciDown': held,
            str(RENT): rent, str(LEAVE): leave, str(RETURN): return_cucci}


def anonymous(chart):
    for card in chart.events:
        card.data.params.data.update(IsAnonymous=True, IsNotBecomeSpeaker=True)


def configure_offer(chart):
    from evfl.util import make_index

    anonymous(chart)
    offer, need, offer_return, held = chart.events
    for card in chart.events:
        card.data.nxt = make_index(None)
    graph = EventGraph(chart)

    def set_rental(name, active):
        return graph.action(name, 'GameDataActor', 'EventTriggerSetGameDataBool',
                            {'GameDataName': FOLLOWING, 'Index': -1, 'Value': active})

    follow = set_rental('FollowLink', True)
    close = graph.action('CloseWallet', 'UISystemActor', 'EventCloseRupeeDisplay', {'IsWaitEnd': True}, follow)
    count = graph.action('CountRupeesDown', 'UISystemActor', 'EventWaitStableNumDisplay', {'IsWaitEnd': True}, close)
    lock = graph.action('SuppressBarrelCheck', 'GameDataActor', 'EventTriggerSetGameDataBool',
                        {'GameDataName': BARREL_LOCK, 'Index': -1, 'Value': True}, count)
    pay = graph.action('PayRental', 'PouchSystemActor', 'EventTriggerIncreaseRupee', {'Value': -RENTAL_FEE}, lock)
    wallet = graph.action('OpenWallet', 'UISystemActor', 'EventOpenRupeeDisplay', {
        'IsWaitEnd': True, 'IsNeedMaxNum': False, 'IsWaitOpenAnim': True, 'IsWaitChoiceBtnIn': False,
    }, pay)
    # Stock PouchSystemActor spells this HasRuppe. It compares the price
    # with PlayerStatus.CurrentRupee and accepts both equal and greater.
    funds = graph.switch('CanAffordRental', 'PouchSystemActor', 'EventQueryHasRuppe',
                         {0: wallet, 1: need}, {'Value': RENTAL_FEE})
    # Leave and B both end the event without spending anything.
    pond_round.choice(offer, graph, {0: funds}, labels=(RENT, LEAVE), default=1)
    pond_round.choice(offer_return, graph, {0: set_rental('ReturnCucci', False)},
                      labels=(RETURN, LEAVE), default=1, name='ReturnAnswer')
    # EventQueryIsGameDataBool's stock branches are 0=True and 1=False.
    return_or_put_down = graph.switch('HoldingCucci', 'GameDataActor', 'EventQueryIsGameDataBool',
                                     {0: held, 1: offer_return}, {'GameDataName': HELD, 'Index': -1})
    chart.entry_points[0].main_event = make_index(graph.switch(
        'AlreadyRented', 'GameDataActor', 'EventQueryIsGameDataBool',
        {0: return_or_put_down, 1: offer}, {'GameDataName': FOLLOWING, 'Index': -1}))


def follow_on_land(graph, player, action, idle):
    """Compare the water surface with solid ground under Link, including while hovering."""
    from young_epona_retreat_target import RAY, WATER_DONOR

    def below(include_water):
        return graph.native(WATER_DONOR, RAY, Position=player, IsIncludeWater=include_water,
                            IsOnlyGroundAndObjectAndWater=True, YOffset=2.5, RayLength=8.)

    surface, ground = below(True), below(False)
    # Float output 1 is GroundHeight. A surface without a reachable bed is
    # deep water. Wait for a solid landing if both probes miss during a dive.
    depth = graph.native('ActorCommon.QueryMathWhichSideIsTargetOn.module', 'QueryMathSubF32',
                         InputA=(surface, 1), InputB=(ground, 1))
    dry = graph.select(graph.less_equal(depth, SHORE_TOLERANCE_M), action, idle)
    return graph.select(surface, graph.select(ground, dry, idle, output=1), idle, output=1)


def rider_seats(graph, link, cucco):
    # Use the live rider for horizontal position and orientation, even if his
    # scheduler last published the chest pose before a turn or gallop step.
    chest = graph.xyz(graph.get_vector(SEAT))
    lift = graph.native('Animal_Cucco.action.Stop.module', 'QueryMathMakeVector3fFromXYZ',
                         X=0., Y=(chest, 1), Z=0.)
    base = graph.native('DungeonBossCommon.event.root', 'QueryMathAddVector3f', InputA=link, InputB=lift)
    gear = graph.native('NpcCommon.event.root', 'QueryGetNonStructGameDataInt', GameDataFullName=RIDING_GEAR)

    def seat_position(offset):
        rear = graph.native('DungeonBossCommon.event.root', 'QueryMathRotateMat33FAndVector3f', Mat33F=link,
                             Vector=offset)
        return graph.native('DungeonBossCommon.event.root', 'QueryMathAddVector3f', InputA=base, InputB=rear)

    def follow_rider(target, *, continuous):
        warp = graph.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=cucco,
                             Position=target, Rotation=link, OffsetPos=(0., 0., 0.), UseRayCheck=False)
        warp['Properties']['Bool'][0]['Default Value'] = continuous
        return warp

    return gear, seat_position, follow_rider


def check_first_stride(brain, link, cucco, following):
    """Recover a missed mount even if the regular passenger action hasn't started."""
    checked = brain.read(SEAT_CHECKED)
    idle = brain.dummy()
    reset = brain.select(checked, brain.write(SEAT_CHECKED, False), idle)
    done = brain.write(SEAT_CHECKED, True)
    gear, seat_position, follow_rider = rider_seats(brain, link, cucco)
    origin = brain.native('AISchedule.action.ReflectFlyMove.module', 'QueryActorGetPosition')
    restart = brain.native('Kokko.brain.root', 'OneShotBSASetBrainVerbByPlug',
                           BrainVerb=WAIT_BRAIN_VERB, ForceActionSequenceChange=True)

    # Gear zero and unavailable readings leave the check armed. A moving
    # mount or map arrival can skip straight to any of the four gaits.
    check = idle
    for index, offset in enumerate(RIDER_OFFSETS[1:], 1):
        active = brain.native('Animal_Cucco.action.Stop.module', 'QueryMathEqualS32', S32=index, S32Base=gear)
        seat = seat_position(offset)
        drift = brain.native('AISchedule.brain.priorityVeryClose.module', 'QueryMathCalcVectorDistance',
                             FromVector=origin, ToVector=seat)
        recover = brain.parallel(follow_rider(seat, continuous=False), restart, done)
        check = brain.select(active, brain.select(brain.less_equal(drift, SEAT_TOLERANCE_M), done, recover), check)
    mounted = brain.select(brain.read(ON_EPONA), brain.select(checked, idle, check), reset)
    return brain.select(following, mounted, reset)


def ai_graphs(global_ai, dog, cucco):
    def graph(name):
        data = talk.graph(f'AI/{name}.ainb', 'Root')
        data['Commands'].clear()
        data['Nodes'] = []
        return Graph(data, global_ai)

    brain = graph(BRAIN)
    wait = brain.native('Kokko.brain.root', 'OneShotBSASetBrainVerbByPlug', BrainVerb=WAIT_BRAIN_VERB)
    is_waiting = brain.native('Kokko.brain.root', 'QueryBSAIsBrainVerb', BrainBerb=WAIT_BRAIN_VERB)
    link = brain.player_position()
    target = brain.native('Kokko.action.root', 'OneShotTargetSetFromPosAndRot', TargetSlot=DOG_TARGET_SLOT,
                          TargetPos=link, TargetVelocity=(link, 1), TargetRot=link)
    # The dog's movement container expects a live target in slot 1. Fill it
    # directly from Link rather than depending on Castle Town's dog perception.
    target['Properties']['Bool'][0]['Default Value'] = True
    held = brain.native('Kokko.utility.root', 'QueryLiftableIsBindState')
    # Keep the native chase ticking when a galloping rider outruns the bird's
    # usual model-only update range. Release the LOD hold on return or pickup.
    active_chase = brain.parallel(target, brain.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter'))
    following = brain.read(FOLLOWING)
    backup = check_first_stride(brain, link, cucco, following)
    normal = brain.parallel(brain.select(is_waiting, backup, wait),
                            brain.select(following, active_chase, brain.dummy()))
    brain.root(brain.select(held, brain.dummy(), normal))

    follow = graph(FOLLOW)
    idle = follow.native('Kokko_Wait.actionseq.root', 'ExecuteBSASetActionVerb', archive=cucco)
    link = follow.player_position()
    nav = follow.native(DOG_FOLLOW, 'QueryGetClosestNavMeshPoint', archive=dog, Pos=link)
    origin = follow.native('_LocalModule_e02901150738.module', 'QueryActorGetPosition', archive=dog)
    def distance(to):
        return follow.native('Enemy_BubbleBase.action.root', 'QueryMathCalcDirAndDistToTarget',
                             StartPosition=origin, TargetPosition=to)

    delta = distance(link)
    height = follow.native('_LocalModule_e02901150738.module', 'QueryMathAbsF32', archive=dog, Input=(delta, 1))
    # This is the dog's actual approach module. It handles stopping without
    # chatter, switching Walk/Run and using the engine's ground pathfinding.
    chase = follow.native(DOG_FOLLOW, DOG_MOVE, archive=dog, TargetPos=nav, UseNavMeshCharacterAvoidance=True,
                          TargetDistance=delta, TargetDeltaHeight=height)

    # The barrel top isn't walkable navmesh. Take a short step toward Link
    # at the bird's own height and let stock Cucco physics handle the drop.
    # Only use the direct move while still within the perch's footprint.
    home = follow.native('BassWander.actionseq.root', 'QueryActorGetHomePosition')
    from_perch = distance(home)
    height_from_perch = follow.native('_LocalModule_e02901150738.module', 'QueryMathAbsF32', archive=dog,
                                     Input=(from_perch, 1))
    link_xyz, bird_xyz = follow.xyz(link), follow.xyz(origin)
    level_target = follow.native('Animal_Cucco.action.Stop.module', 'QueryMathMakeVector3fFromXYZ',
                                 X=(link_xyz, 0), Y=(bird_xyz, 1), Z=(link_xyz, 2))
    step_off = follow.native(DOG_MOVE, DIRECT_MOVE, UsePathFinding=False,
                             Target=delta, TargetPos=level_target, WalkRange=100.)
    for action in (chase, step_off):
        action['Flags'].append('Is Module')
    follow.data['Modules'] = [{'Path': module + '.ainb', 'Category': 'AI', 'Instance Count': 1}
                              for module in (DOG_MOVE, DIRECT_MOVE)]
    ground_chase = follow.select(nav, chase, idle)
    leave = follow.select(follow.less_equal(delta, STEP_OFF_DISTANCE_M), idle, step_off)
    move = follow.select(follow.less_equal(from_perch, PERCH_RADIUS_M),
                         follow.select(follow.less_equal(height_from_perch, PERCH_HEIGHT_TOLERANCE_M),
                                       leave, ground_chase),
                         ground_chase)
    grounded = follow.native('Kokko.action.interruptthrown.module', 'QueryPhysicsCctIsOnGround')
    held = follow.native('Kokko.utility.root', 'QueryLiftableIsBindState')
    walk = follow.select(grounded, move, follow.dummy())
    rear_offset = follow.native('DungeonBossCommon.event.root', 'QueryMathRotateMat33FAndVector3f',
                                Mat33F=link, Vector=(0., 0., -CATCHUP_BEHIND_M))
    behind = follow.native('DungeonBossCommon.event.root', 'QueryMathAddVector3f',
                           InputA=link, InputB=rear_offset)
    landing = follow.native(DOG_FOLLOW, 'QueryGetClosestNavMeshPoint', archive=dog,
                            Pos=behind, radius=CATCHUP_SEARCH_M)
    def warp_to(point):
        return follow.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=cucco,
                             Position=point, Rotation=link, OffsetPos=(0., .05, 0.), UseRayCheck=False)

    warp = warp_to(landing)
    distance_to_link = follow.native('AISchedule.brain.priorityVeryClose.module', 'QueryMathCalcVectorDistance',
                                     FromVector=origin, ToVector=link)
    nearby = follow.less_equal(distance_to_link, CATCHUP_DISTANCE_M)
    # Don't warp blindly through a cliff, over the lake, or into the player.
    # Keep walking if there is no walkable landing at the rear offset.
    catch_up = follow.select(nearby, walk, follow.select(landing, warp, walk))
    # On a fresh map, join even if the authored spawn is within 15 m.
    # A narrow doorway may have no ground behind Link. Try his nearest
    # walkable point, or keep looking while he is over water or in the air.
    joined = follow.write(JOINED, True)
    arrival = follow.select(landing, follow.sequence(warp, joined),
                            follow.select(nav, follow.sequence(warp_to(nav), joined), idle))
    # Pause the whole ground route, including both ways to warp to Link.
    # The copied sea terrain and new decks have no baked field navigation.
    # Reuse the direct step from the barrel and join only on dry ground.
    import mirage_swim
    sea_walk = follow.select(grounded, leave, idle)
    sea_join = follow.sequence(warp_to(link), joined)
    sea_follow = follow.select(follow.read(JOINED), follow.select(nearby, sea_walk, sea_join), sea_join)
    normal_follow = follow.select(follow.read(JOINED), catch_up, arrival)
    rented = follow_on_land(follow, link, follow.select(follow.read(mirage_swim.IN_SEA), sea_follow, normal_follow), idle)
    home_rotation = follow.native('Skulltula_InterruptGuardAttack.module', 'QueryActorGetHomeRotation')
    return_home = follow.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=cucco,
                                 Position=home, Rotation=home_rotation, UseRayCheck=False)
    # The static Cucco can start its controller before the dynamic barrel
    # has a usable contact surface. Don't free-fall and recover in a loop.
    # Arrival and return use the same staged home pose, maintained by the
    # native Cucco position action until the rental releases the perch.
    suspend_gravity = follow.native('Enemy_ShellBlade.action.enablegravity.module',
                                   'OneShotPhysicsCctSetGravityScale', GravityScale=0.)
    restore_gravity = follow.native('Enemy_ShellBlade.action.enablegravity.module',
                                   'OneShotPhysicsCctSetGravityScale', GravityScale=1.)
    hold_home = follow.native('Animal_Cucco.action.Stop.module', 'OneShotPhysicsCctChangePosition',
                              TargetPos=home)
    stop = follow.native('Enemy_BubbleBase.action.root', 'ExecutePhysicsCctSetLinearVelocityMps',
                         LinearVelocity=(0., 0., 0.))
    suppress_fall = follow.native('Kokko.action.forcereturnhome.module',
                                  'ExecuteBSAForbidInterruptFallAndFallDamage')
    perch = follow.add('Element_SplitTiming', props={'Int': [talk.prop('ChildStateSyncPolicy', 0)]})
    perch['Plugs']['Child'] = [
        {'Name': phase, 'Node Index': node['Node Index']}
        for phase, node in (
            ('Enter', follow.parallel(return_home, suspend_gravity, follow.write(JOINED, True))),
            ('Update', follow.parallel(suppress_fall, stop, hold_home, idle)),
            ('Leave', restore_gravity),
        )
    ]
    gear, seat_position, follow_rider = rider_seats(follow, link, cucco)
    resting = seat_position(RIDER_OFFSETS[0])
    seat = follow_rider(resting, continuous=True)
    for index, offset in enumerate(RIDER_OFFSETS[1:], 1):
        # Recheck gear during the ride so a charge can start and end without stopping.
        active = follow.native('Animal_Cucco.action.Stop.module', 'QueryMathEqualS32', S32=index, S32Base=gear)
        seat = follow.select(active, follow_rider(seat_position(offset), continuous=True), seat)
    match_speed = follow.native('Enemy_BubbleBase.action.root', 'ExecutePhysicsCctSetLinearVelocityMps',
                                LinearVelocity=(link, 1))
    # Do not chase the rider's breathing animation with a warp every frame.
    # Still seat a newly mounted bird and correct a turn in place.
    horizontal = follow.native('ActorCommon.QueryMathWhichSideIsTargetOnDotAndCross.module',
                               'QueryXYZVectorToXZVector', Input=(link, 1))
    speed = follow.native('AISchedule.brain.priorityVeryClose.module', 'QueryMathCalcVectorDistance',
                          FromVector=horizontal, ToVector=(0., 0., 0.))
    drift = follow.native('AISchedule.brain.priorityVeryClose.module', 'QueryMathCalcVectorDistance',
                          FromVector=origin, ToVector=resting)
    settle = follow.select(follow.less_equal(drift, SEAT_TOLERANCE_M), follow.dummy(),
                           follow_rider(resting, continuous=False))
    passenger = follow.select(follow.less_equal(speed, STILL_SPEED_MPS),
                              follow.parallel(stop, settle), follow.parallel(match_speed, seat))

    def passenger_collision(no_hit):
        mode = follow.native('EnemyCommon.brain.waitbeforeforcebattle.module', 'OneshotChangeForceNoHitMode',
                             IsNoHit=no_hit, IgnoreCharactorCtrl=False)
        next(p for p in mode['Properties']['Bool'] if p['Name'] == 'IsChangeSensor')['Default Value'] = False
        return mode

    riding = follow.add('Element_SplitTiming', props={'Int': [talk.prop('ChildStateSyncPolicy', 0)]})
    riding['Plugs']['Child'] = [
        {'Name': 'Enter', 'Node Index': follow.parallel(suspend_gravity, passenger_collision(True))['Node Index']},
        {'Name': 'Update', 'Node Index': follow.parallel(suppress_fall, passenger, idle)['Node Index']},
        # Reuse the map-arrival landing search when Link gets off the horse.
        {'Name': 'Leave', 'Node Index': follow.parallel(stop, restore_gravity, passenger_collision(False),
                                                      follow.write(JOINED, False))['Node Index']},
    ]
    rented = follow.select(follow.read(ON_EPONA), riding, rented)
    # No movement commands while Link is carrying the bird or while a
    # recruited bird is in the air, apart from a valid long-distance catch-up.
    follow.root(follow.select(held, follow.dummy(),
                             follow.select(follow.read(FOLLOWING), rented, perch)))

    return brain, follow


def compile_assets(romfs):
    import build_row as api

    dictionaries = api.zsmod.dicts_by_id(romfs / 'Pack/ZsDic.pack.zs')

    def pack(path):
        return api.zstool.Sarc(api.zsmod.unzs((romfs / path).read_bytes(), dictionaries)[0])

    common = pack('Pack/AI.Global.Product.111.pack.zs')
    graphs = ai_graphs(common, pack(f'Pack/Actor/{DOG}.pack.zs'), pack(f'Pack/Actor/{CUCCO}.pack.zs'))
    for graph in (*graphs, *cucco_flight.carry_actions(common, ACTOR, BOUND)):
        (talk.ASSETS / (graph.data['Filename'] + '.ainb')).write_bytes(graph.binary())
    (talk.ASSETS / Path(cucco_flight.PICKUP).name).write_bytes(cucco_flight.pickup_logic(romfs, ACTOR, FOLLOWING, HELD))
    compile_check(BARREL, ACTOR, RENTAL_CARDS, configure_offer, talk.ASSETS)
    compile_check(SIGN, SIGN, tuple(SIGN_PAGES), anonymous, talk.ASSETS)


def compile_check(prop, event, cards, configure, destination):
    name = prop + '.root'
    prompt = talk.graph(f'AI/{name}.ainb', 'Root')
    prompt['Nodes'] = [talk.node(name, 0, 'Element_Simultaneous', children=(1,),
                                 props={'Int': [talk.prop('EndPolicy', 0), talk.prop('ResultPolicy', 0)]}),
                       talk.node(name, 1, 'UserDefined', 'ExecuteGenericDummyAction')]
    talk.compile_assets(event, destination, talk.message_file(event), cards,
                        interaction=talk.add_interaction(prompt, event, action=talk.CHECK_ACTION),
                        configure=configure)


def check_prop(name, source, source_scene, source_hash, radius, tables, resource, raw, api, *, shape_name=None):
    donor, = [a for a in api.byml.loads(raw(source_scene))['Actors'] if a['Hash'] == source_hash]
    if donor['Gyaml'] != source:
        raise ValueError(f'Unexpected model donor for {name}')
    shape_name = shape_name or source + '__Physical'
    output, report = api.static_props.make(name, source, shape_name, tables, resource, raw, api)
    pack_path = f'Pack/Actor/{name}.pack.zs'
    binary, shape = prop_check.bind_check(name, output[pack_path], radius, resource, raw, api,
                                         hide_when=BARREL_LOCK if name == BARREL else None)
    return binary, dict(report, source_scene=source_scene, source_hash=source_hash), shape


def bind_bird(scene, placed, anchor, home_link, presence, used, group_label, api):
    """Attach the native Cucco home link and the pickup listener to this scene's one bird."""
    placed.update(Name=ACTOR, Presence=presence, MoveRadius=FIELD_ROAM_M, Dynamic={'IsReturnToHomePosWhenDrown': True},
                  Links=[dict(home_link, Src=placed['Hash'], Dst=anchor['Hash'])])
    group_id = api.windmill_elevator.fresh_id(group_label, used)
    scene.setdefault('AiGroups', []).append({
        'Hash': group_id, 'Logic': fortress_visit.work_path(cucco_flight.PICKUP),
        'References': [{'Id': ACTOR, 'Path': ACTOR, 'Reference': placed['Hash']}],
    })
    scene['AiGroups'].sort(key=lambda group: group['Hash'])
    return int(group_id)


def return_beside_player(brain, pack, *, race_start=False):
    """Put Cucci on a supported shoulder, or just in front during a glide."""
    from young_epona_retreat_target import RAY, WATER_DONOR

    player = brain.player_position()

    def beside(x, z):
        offset = brain.native('DungeonBossCommon.event.root', 'QueryMathRotateMat33FAndVector3f',
                              Mat33F=player, Vector=(x, .25, z))
        return brain.look_at(player, offset)

    def warp(target):
        return brain.native('Animal_Cucco.event.root', 'OneshotWarpToTargetPosAndRot', archive=pack,
                            Position=target, Rotation=player, OffsetPos=(0., 0., 0.), UseRayCheck=False)

    if race_start:
        # The host stands ahead of the player during the countdown.
        return warp(beside(.95, 0.))
    # Try both shoulders at the edge of a carpet. If Link is airborne,
    # return at his height instead of snapping to the seabed.
    move = warp(beside(0., .8))
    for side in (-.9, .9):
        spot = beside(side, 0.)
        surface = brain.native(WATER_DONOR, RAY, Position=spot, IsIncludeWater=False,
                               IsOnlyGroundAndObjectAndWater=True, YOffset=.5, RayLength=1.6)
        move = brain.select(surface, warp(spot), move, output=1)
    return move


def race_recall(brain, action, pack):
    # The stock drown interrupt takes control away from the brain. Give
    # only the race bird an immediate recovery instead of the hop home.
    command, = (c for c in action.data['Commands'] if c['Name'] == 'InterruptDrown')
    entry = action.nodes[command['Root Node Index']]
    if entry['Name'] != 'Kokko.action.interruptdrown.module':
        raise ValueError('Unexpected Cucco water interrupt')
    module, = (m for m in action.data['Modules'] if m['Path'] == entry['Name'] + '.ainb')
    action.data['Modules'].remove(module)
    recovery = return_beside_player(action, pack)
    if action.nodes.pop() is not recovery:
        raise ValueError('Expected water recovery at the end of the action graph')
    recovery.update({'Flags': ['Is Root Node'], 'GUID': entry['GUID'], 'Node Index': entry['Node Index']})
    action.nodes[entry['Node Index']] = recovery

    donor = 'AISchedule.action.ReflectFlyMove.module'
    here = brain.native(donor, 'QueryActorGetPosition')
    distance = brain.native(donor, 'QueryMathCalcVectorDistance', FromVector=here, ToVector=brain.player_position())
    for prop in distance['Properties']['Bool']:
        if prop['Name'] in ('IsCalcXZDistance', 'IsCalcSquareDistance'):
            prop['Default Value'] = False
    close = brain.less_equal(distance, 5.)
    move = return_beside_player(brain, pack)
    delayed = brain.sequence(brain.wait_frames(120), move, loop=True)
    # Surface contact may precede the drown interrupt. Never make her
    # wait out the delay on water, even directly under the same carpet.
    wet = brain.native('Enemy_DungeonBoss_Morpha.action.turn_around.module', 'QueryChemicalContactWater')
    return brain.select(wet, move, brain.select(close, brain.dummy(), delayed))


def golden_combs(raw):
    """Sample the middle of the upper beak on just the two red UV islands."""
    import bfres
    from sheik_outfit_model import ShapeVertices
    from stock_models import read_model

    fres = bfres.Fres(read_model(raw, f'{CUCCO}.{CUCCO}.bfres'))
    model = fres.model()
    if model.name != CUCCO:
        raise ValueError('Expected the original Cucco model')
    # The crest shares its shape with the feet and the wattle with the
    # eyes. Include the unweighted roots and all ten levels of detail.
    for name, count in (('Body__Mt_Body_PBR', 667), ('Eye__Mt_Body_PBR', 466)):
        shape, = (s for s in model.shapes if s.name == name)
        vertices = ShapeVertices(model, shape)
        vertex = fres.u64(shape.off + 0x10)
        attrs = fres.u64(vertex + 8)
        uv, = (a for a in range(attrs, attrs + 16 * fres.data[vertex + 0x4c], 16)
               if fres.string(fres.u64(a)) == '_u0')
        fmt, _, offset, buffer = struct.unpack_from('<4H', fres.data, uv + 8)
        if (fmt, buffer) != (0x1201, 0) or model.material_names[shape.material] != 'Mt_Body_PBR':
            raise ValueError(f'Unexpected Cucco texture coordinates on {name}')
        start = fres.sections[1]['pos'] + fres.u32(vertex + 0x48) + offset
        stride = fres.u32(fres.u64(vertex + 0x38))
        changed = 0
        for i in range(vertices.count):
            at = start + i * stride
            u, v = (n / 65535 for n in struct.unpack_from('<2H', fres.data, at))
            if name.startswith('Body'):
                if v <= .22 or vertices.get('_p0', i)[1] <= .60:
                    continue
                # The two sides of the crest are mirrored across the atlas.
                du, dv = min(u, 1. - u) - .117, v - .284
            else:
                if v <= .19:
                    continue
                du, dv = u - .510, v - .261
            # Retain variation across the surface and room for mip filtering.
            struct.pack_into('<2H', fres.data, at, round((.471 + .24 * du) * 65535),
                             round((.065 + .24 * dv) * 65535))
            changed += 1
        if changed != count:
            raise ValueError(f'Unexpected Cucco comb layout on {name}')
    fres.rename_model(CUCCI_MODEL)
    return fres.build()


def bind_cucci_model(name, files, components, resource, api):
    original = components['ModelInfoRef'][1:]
    private = api.paths(name)['model']
    info = api.byml.loads(files[original])
    if info['FmdbName'] != CUCCO or info['ModelProjectName'] != CUCCO:
        raise ValueError('Expected the stock Cucco model binding')
    files[private] = api.byml.dumps(dict(info, FmdbName=CUCCI_MODEL))
    components['ModelInfoRef'] = '?' + private
    resource.need(private, max(resource.get(original), len(files[private])) + 8192)


def prepare_dune_bird(maps, tables, resource, raw, api, *, name=DUNE_BIRD):
    """Wait in place with normal pickup. Keep rental and passenger state separate."""
    fmt, byml = api.fmt, api.byml
    common = api.zstool.Sarc(raw('Pack/AI.Global.Product.111.pack.zs'))
    data = talk.graph(f'AI/{name}.brain.root.ainb', 'Root')
    data.update(Commands=[], Nodes=[])
    brain = Graph(data, common)
    held = brain.native('Kokko.utility.root', 'QueryLiftableIsBindState')
    waiting = brain.native('Kokko.brain.root', 'QueryBSAIsBrainVerb', BrainBerb=WAIT_BRAIN_VERB)
    wait = brain.native('Kokko.brain.root', 'OneShotBSASetBrainVerbByPlug', BrainVerb=WAIT_BRAIN_VERB)
    idle = brain.select(waiting, brain.dummy(), wait)
    action, wings = cucco_flight.carry_actions(common, name, DUNE_BOUND)
    source = f'Pack/Actor/{CUCCO}.pack.zs'
    stock = raw(source)
    pack = api.zstool.Sarc(stock)
    if name == RACE_BIRD:
        # Interrupt the whole countdown on pickup. Dropping Cucci starts
        # a new two seconds, even if the previous wait was almost over.
        recall = race_recall(brain, action, pack)
        ready = brain.parallel(idle, recall, brain.native('Kokko.utility.root', 'ExecuteLODHoldDisableCounter'))
        arrive = brain.sequence(return_beside_player(brain, pack, race_start=True), brain.write(RACE_JOINED, True))
        idle = brain.select(brain.read(RACE_JOINED), ready, arrive)
    brain.root(brain.select(held, brain.dummy(), idle))
    files = {path: pack.read(path) for path in pack.names()}
    for graph in (brain, action, wings):
        files['AI/' + graph.data['Filename'] + '.ainb'] = graph.binary()
    # Keep Kokko_Wait and the native unrestricted grab client.
    bsa = byml.loads(files[CUCCO_BSA])
    bsa.update(BrainAinPath=f'Work/AI/Root/{name}.brain.root.ain',
               ActionSlotMainAin=f'Work/AI/Root/{name}.action.root.ain')
    path = CUCCO_BSA.replace(CUCCO, name)
    files[path] = byml.dumps(bsa)
    actor = byml.loads(files[fmt.actor_path(CUCCO)])
    actor['Components']['BSARef'] = '?' + path
    bind_cucci_model(name, files, actor['Components'], resource, api)
    files[fmt.actor_path(name)] = byml.dumps(actor)
    for path in files.keys() - set(pack.names()):
        resource.need(path, len(files[path]) + 65536)
    target = f'Pack/Actor/{name}.pack.zs'
    maps[target] = api.zsmod.sarc_pack(files, like=stock)
    resource.need(target, max(resource.get(source), len(maps[target])) + 65536)
    for rows in tables.values():
        donor, = (row for row in rows if row['__RowId'] == ACTOR)
        rows.append(dict(donor, __RowId=name))


def place_dune_bird(scene, area, config, used, srts, raw, scene_path, api, *, name=DUNE_BIRD):
    from lake_details import place

    source = scene_path(neighborhood.VILLAGE_ADULT[0], 'Static')
    donors = api.byml.loads(raw(source))['Actors']
    bird, = (a for a in donors if a['Hash'] == neighborhood.CUCCO_DONOR and a['Gyaml'] == neighborhood.CUCCO)
    anchors = {a['Hash'] for a in donors if a['Gyaml'] == 'AnchorAction1'}
    link, = (ref for ref in bird['Links'] if ref['Dst'] in anchors)
    label = area + '/Cucci'
    position = config['cucci']
    x, _, z = config['landing']
    turn = [0., math.atan2(x - position[0], z - position[2]), 0.]
    home = place(scene, 'AnchorAction1', label + '/Home', position, turn, [1.] * 3, used, srts, api)
    anchor = scene['Actors'][-1]
    item = place(scene, name, label, position, turn, [1.] * 3, used, srts, api)
    placed = scene['Actors'][-1]
    placed.update(Name=ACTOR if name == ACTOR else 'Cucci', MoveRadius=FIELD_ROAM_M, Dynamic={'IsReturnToHomePosWhenDrown': name != RACE_BIRD},
                  Links=[dict(link, Src=placed['Hash'], Dst=anchor['Hash'])])
    return dict(item, actor=name, home=home['hash'], source_scene=source, source_hash=bird['Hash'],
                source_actor=CUCCO, collision_shape='Animal_Cucco_cct_Standing')


def add_travel_bird(scene, area, start_name, entrances, home_link, api):
    from farore_well import identity
    from lake_details import place

    start, = [a for a in entrances['Actors'] if a['Gyaml'] == 'StartPos' and a.get('Name') == start_name]
    position, rotation = start['Translate'], start.get('Rotate', [0.] * 3)
    used, srts = identity((scene, entrances))
    label = f'{area}/{ACTOR}'
    presence = pedestal_quest.presence(FOLLOWING)
    home = place(scene, 'AnchorAction1', label + '/Home', position, rotation, [1.] * 3, used, srts, api)
    anchor = scene['Actors'][-1]
    anchor['Presence'] = presence
    bird = place(scene, ACTOR, label, position, rotation, [1.] * 3, used, srts, api)
    group = bind_bird(scene, scene['Actors'][-1], anchor, home_link, presence, used, label + '/Pickup', api)
    return dict(bird, home=home['hash'], group_hash=group, start=start_name)


def add(edition, village, config, field, kakariko, shared, resource, raw, scene_path, api):
    from farore_well import identity
    from lake_adult import DRESSING
    from lake_details import place

    byml, fmt = api.byml, api.fmt
    maps, report = edition['maps'], edition['report']
    stock_pack = f'Pack/Actor/{CUCCO}.pack.zs'
    stock = raw(stock_pack)
    cucco = api.zstool.Sarc(stock)
    files = {path: cucco.read(path) for path in cucco.names()}
    actor = byml.loads(files[fmt.actor_path(CUCCO)])
    components = actor['Components']
    def put(path, data, donor=None):
        files[path] = data
        resource.need(path, len(data) + max(resource.get(donor or path) - len(data), 8192))
        return path

    def work(path):
        return f'Work/AI/Root/{path}.ain'

    # Preserve the native Grab action, pickup checks and lifting physics.
    # Only the companion's copy of the Grab client requires recruitment.
    sender_path = components['AttentionSenderRef'][1:]
    sender = byml.loads(files[sender_path])
    grab = byml.loads(files[GRAB])
    pony = api.zstool.Sarc(raw(GRAB_GATE_PACK))
    gate, = [probe for probe in byml.loads(pony.read(GRAB_GATE_DONOR))['CheckList']
             if probe['CheckType'] == name_hash('GameData')]
    gate['CheckGameData']['GameDataPath'] = FOLLOWING
    grab['CheckList'].insert(0, gate)
    # The recruitment gate makes this a five-check client, like the horse's
    # Ride prompt. The extra check needs parsed objects as well as BYML bytes.
    # Allow the same headroom as the custom Talk clients.
    files[PRIVATE_GRAB] = byml.dumps(grab)
    resource.need(PRIVATE_GRAB, max(resource.get(GRAB), resource.get(GRAB_GATE_DONOR)) + 8192)
    sender['ClientList'] = [fmt.work(PRIVATE_GRAB) if client == fmt.work(GRAB) else client
                            for client in sender['ClientList']]
    components['AttentionSenderRef'] = '?' + put(GRAB_SENDER, byml.dumps(sender), sender_path)

    for name in (BRAIN, FOLLOW, ACTOR + '.action.root', ACTOR + '.action.interruptstruggle.module'):
        binary = (talk.ASSETS / f'{name}.ainb').read_bytes()
        put(f'AI/{name}.ainb', binary)
    dog = api.zstool.Sarc(raw(f'Pack/Actor/{DOG}.pack.zs'))
    dog_container = byml.loads(dog.read(DOG_CONTAINER))
    move = dog_container['ActionSeqs'][0]
    if move['AinPath'] != work(DOG_FOLLOW):
        raise ValueError('Unexpected Castle Town dog follow action sequence')
    move['AinPath'] = work(FOLLOW)
    dog_container['ActionSeqs'] = [move]
    container_path = put(DOG_CONTAINER.replace('Animal_Dog_Follow', ACTOR), byml.dumps(dog_container), DOG_CONTAINER)
    scheduler = byml.loads(files[CUCCO_SCHEDULER])
    wait, = [verb for verb in scheduler['BrainVerbs'] if verb['ActionSeqContainer'] == CUCCO_WAIT]
    wait['ActionSeqContainer'] = fmt.work(container_path)
    scheduler_path = put(CUCCO_SCHEDULER.replace('Kokko', ACTOR), byml.dumps(scheduler), CUCCO_SCHEDULER)
    bsa = byml.loads(files[CUCCO_BSA])
    bsa.update(BrainAinPath=work(BRAIN), SchedulerParamPath=fmt.work(scheduler_path),
               ActionSlotMainAin=work(ACTOR + '.action.root'))
    components['BSARef'] = '?' + put(CUCCO_BSA.replace(CUCCO, ACTOR), byml.dumps(bsa), CUCCO_BSA)
    maps[CUCCI_FILE] = golden_combs(raw)
    resource.need(CUCCI_FILE, max(resource.get(f'Model/{CUCCO}.{CUCCO}.bfres.zs'), len(maps[CUCCI_FILE])) + 65536)
    bind_cucci_model(ACTOR, files, components, resource, api)
    put(fmt.actor_path(ACTOR), byml.dumps(actor), fmt.actor_path(CUCCO))
    maps[PACK] = api.zsmod.sarc_pack(files, like=stock)
    resource.need(PACK, len(maps[PACK]) + max(resource.get(stock_pack) - len(stock), 65536))
    tables = {path: byml.loads(shared[path]) for path in (fmt.ACTORINFO, fmt.GAMEACTORINFO)}
    location, barrel_model, barrel_hash, _ = neighborhood.DONORS['Barrel']
    maps[BARREL_PACK], barrel_report, shape = check_prop(
        BARREL, barrel_model, scene_path(*location), barrel_hash, config['check_radius_m'],
        tables, resource, raw, api)
    sign_config = config['sign']
    maps[SIGN_PACK], sign_report, sign_shape = check_prop(
        SIGN, SIGN_MODEL, sign_config['source_scene'], sign_config['source_hash'],
        sign_config['check_radius_m'], tables, resource, raw, api, shape_name=SIGN_SHAPE)
    for path, rows in tables.items():
        original = shared[path]
        base, = [row for row in rows if row['__RowId'] == CUCCO]
        private_row = dict(base, __RowId=ACTOR)
        if path == fmt.ACTORINFO:
            private_row.update(FmdbName=CUCCI_MODEL, CalcRadius=FIELD_ROAM_M, DisplayRadius=FIELD_ROAM_M,
                               LoadRadius=FIELD_ROAM_M + base['LoadRadius'] - base['DisplayRadius'])
            heap = base['InstanceHeapSize']
            private_row['InstanceHeapSize'] = type(heap)(heap + 8192)
        rows.append(private_row)
        shared[path] = byml.dumps(sorted(rows, key=lambda row: row['__RowId']))
        resource.need(path, resource.get(path) + len(shared[path]) - len(original))
    for path in (FLOW, SIGN_FLOW):
        maps[path] = (talk.ASSETS / Path(path).name).read_bytes()
        resource.need(path, len(maps[path]) + 8192)

    static_path, dynamic_path = (scene_path(field, layer) for layer in ('Static', 'Dynamic'))
    static, dynamic = (byml.loads(maps[path]) for path in (static_path, dynamic_path))
    used, srts = identity((static, dynamic))
    shed, = [a for a in dynamic['Actors'] if a['Gyaml'] == DRESSING['shed']]
    rotation = [0., math.radians(config['yaw_degrees']), 0.]
    presence = pedestal_quest.presence(LAB_SPIRIT)
    scale = config['barrel_scale']
    # Offsets are measured from the shed in the house-front approach, where
    # negative X is to the left and positive Z is toward the approach path.
    x, y, z = [origin + offset for origin, offset in zip(shed['Translate'], config['barrel_offset'], strict=True)]
    barrel_position = [x, y - scale * shape['Min']['Y'], z]
    barrel = place(dynamic, BARREL, BARREL, barrel_position, rotation, [scale] * 3, used, srts, api)
    dynamic['Actors'][-1]['Presence'] = presence
    sign_position = [origin + offset for origin, offset in zip(shed['Translate'], sign_config['floor_offset'], strict=True)]
    sign_scale = [sign_config['scale']] * 3
    sign_floor = sign_position[1]
    sign_model, = [row for row in tables[fmt.ACTORINFO] if row['__RowId'] == SIGN]
    model_min = sign_model['ModelAabbMin']['Y']
    shape_min = sign_shape['Min']['Y']
    # The ground datum is the sign's foot, not its actor pivot. Account for
    # both the visible stake and its native solid mesh before translating.
    sign_position[1] -= sign_scale[1] * min(model_min, shape_min)
    sign = place(dynamic, SIGN, SIGN, sign_position, [0., math.radians(sign_config['yaw_degrees']), 0.],
                 sign_scale, used, srts, api)
    dynamic['Actors'][-1]['Presence'] = presence
    top = barrel_position[1] + scale * shape['Max']['Y']
    position = [x, top + .025, z]
    anchor = place(static, 'AnchorAction1', ACTOR + '/Home', position, rotation, [1.] * 3, used, srts, api)
    home_actor = static['Actors'][-1]
    home_actor['Presence'] = pedestal_quest.presence(FIELD_PRESENCE)
    bird = place(static, ACTOR, ACTOR, position, rotation, [1.] * 3, used, srts, api)
    source_scene = scene_path(neighborhood.VILLAGE_ADULT[0], 'Static')
    donors = byml.loads(raw(source_scene))['Actors']
    source, = [a for a in donors
               if a['Hash'] == neighborhood.CUCCO_DONOR and a['Gyaml'] == neighborhood.CUCCO]
    anchors = {a['Hash'] for a in donors if a['Gyaml'] == 'AnchorAction1'}
    home, = [link for link in source['Links'] if link['Dst'] in anchors]
    pickup = cucco_flight.PICKUP
    bind_bird(static, static['Actors'][-1], home_actor, home, home_actor['Presence'], used, pickup, api)
    maps[pickup] = (talk.ASSETS / Path(pickup).name).read_bytes()
    resource.need(pickup, len(maps[pickup]) + 8192)
    maps[static_path] = byml.dumps(static)
    maps[dynamic_path] = byml.dumps(dynamic)
    next(scene for scene in report['scenes'][field] if scene['path'] == static_path)['added'] += 2
    next(scene for scene in report['scenes'][field] if scene['path'] == dynamic_path)['added'] += 2
    travel = {}
    for area in (*kakariko, pedestal_quest.ADULT_VALLEY):
        # Place the bird and its pickup logic in Static, like the Super
        # Cuccos and the working lake bird. Entry markers live in Dynamic.
        path = scene_path(area, 'Static')
        valley = area == pedestal_quest.ADULT_VALLEY
        scenes = maps if valley else village['maps']
        static = byml.loads(scenes[path] if path in scenes else raw(path))
        entrances = byml.loads(scenes[scene_path(area, 'Dynamic')])
        start = 'GerudoValley_Entrance' if valley else 'KakarikoVillage_Entrance'
        travel[area] = add_travel_bird(static, area, start, entrances, home, api)
        scenes[path] = byml.dumps(static)
        if not valley:
            next(layer for layer in village['report']['scenes'][area] if layer['path'] == path)['added'] += 2
    report['cucco_companion'] = dict(bird, actor=ACTOR, home=anchor['hash'], project='C', presence_flag=LAB_SPIRIT,
                                     flag=FOLLOWING, travel=travel, field_bird_presence=FIELD_PRESENCE,
                                     shed_hash=shed['Hash'], rental_fee=RENTAL_FEE, catchup_distance_m=CATCHUP_DISTANCE_M,
                                     barrel=dict(barrel_report, **barrel, ground_y=y, collision_top_y=top),
                                     sign=dict(sign_report, **sign, ground_y=sign_floor,
                                               model_bottom_y=sign_position[1] + sign_scale[1] * model_min,
                                               collision_bottom_y=sign_position[1] + sign_scale[1] * shape_min),
                                     jump=dict(height_multiplier=cucco_flight.JUMP_MULTIPLIER, extra_height_m=cucco_flight.EXTRA_HEIGHT_M,
                                               action='Jump'),
                                     source_actor=neighborhood.CUCCO, model_actor=CUCCO, model_file=CUCCI_FILE, source_pack=stock_pack,
                                     source_scene=source_scene, source_hash=neighborhood.CUCCO_DONOR,
                                     collision_shape=neighborhood.CUCCO_SHAPE, follow_donor=DOG_FOLLOW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--romfs', type=Path, required=True)
    compile_assets(parser.parse_args().romfs)
