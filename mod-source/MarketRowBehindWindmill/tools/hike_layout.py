"""Snap eight-metre trail stamps to each other or to a level four-way clearing."""

import math
from dataclasses import dataclass, replace

BASE = 100.0
LENGTH = 8
NAMES = (
    'Trailhead',
    'BrokenSteps',
    'TheNotch',
    'Overlook',
    'RockShelf',
    'RootRun',
    'LowerGate',
)
NORTH, EAST, SOUTH, WEST = range(4)


def rotate(x, z, heading):
    # Positive quarter turns go clockwise on the map. Engine yaw has the opposite sign.
    return ((x, z), (-z, x), (-x, -z), (z, -x))[heading % 4]


@dataclass(frozen=True)
class Piece:
    style: int
    rise: float
    turn: int = 0
    gate: int = 0
    clearing: bool = False
    winter: bool = False

    def __post_init__(self):
        if not 0 <= self.style < len(NAMES) or abs(self.rise) > 3 or self.turn not in (-1, 0, 1):
            raise ValueError(f'Unsupported trail grade or bend {self}')
        if self.winter and self.style < 4:
            raise ValueError('Snow follows the RockShelf, RootRun and LowerGate UVs')
        if self.clearing and (self.gate or self.rise or self.turn):
            raise ValueError('A clearing needs four level entrances')
        if self.gate and (self.gate not in (-1, 1) or self.turn):
            raise ValueError('The return gate needs a straight approach')

    @property
    def name(self):
        stem = 'TheHike_' + NAMES[self.style]
        if self.winter and self.style != 6:
            stem += '_Winter'
        if self == ORIGINAL[self.style]:
            return stem
        if self.clearing:
            return stem + '_Crossing'
        direction = ('Straight', 'Right', 'Left')[self.turn]
        grade = format(self.rise, 'g').replace('-', 'Down').replace('.', 'p')
        gate = ('', '_Exit', '_Entrance')[self.gate]
        return f'{stem}_{direction}{grade}{gate}'

    @property
    def length(self):
        return LENGTH * (math.pi / 2 if self.turn else 1)


@dataclass(frozen=True)
class Stamp:
    piece: Piece
    origin: tuple
    heading: int
    label: str

    def world(self, point):
        x, y, z = point
        dx, dz = rotate(x, z, self.heading)
        a, b, c = self.origin
        return [a + dx, b + y, c + dz]

    @property
    def rotation(self):
        return [0.0, math.remainder(-self.heading * math.pi / 2, math.tau), 0.0]


def stitch(label, start, heading, pieces):
    """Advance the outlet by the actual bend, run and rise of each piece."""
    x, y, z = start
    stamps = []
    for i, piece in enumerate(pieces):
        if piece.clearing:
            raise ValueError('Connect to a clearing at one of its four edges')
        dx, dz = rotate(0, -LENGTH / 2, heading)
        origin = (x + dx, y, z + dz)
        stamp = Stamp(piece, origin, heading, f'{label}/{i}')
        stamps.append(stamp)
        x, y, z = stamp.world((piece.turn * LENGTH, piece.rise, -LENGTH / 2))
        heading = (heading + piece.turn) % 4
    return stamps, (x, y, z), heading


# A piece keeps its stones, roots and two texture pages when its grade or bend changes.
ORIGINAL = (
    Piece(0, 1.25, gate=-1),
    Piece(1, 2.75),
    Piece(2, 2.5),
    Piece(3, 0),
    Piece(4, -2.5),
    Piece(5, -2.75),
    Piece(6, -1.25, gate=1, winter=True),
)
CROSSING = Piece(3, 0, clearing=True)
START = (0.0, BASE, 28.0)
END = (0.0, BASE, -84.0)
SOUTH_FORK = (0.0, BASE + 6.5, -4.0)
NORTH_FORK = (0.0, BASE + 6.5, -52.0)


def layout():
    head, steps, notch, overlook, shelf, roots, gate = ORIGINAL
    # The outer trails start and finish on the side openings. Both climb
    # above the short hollow between the clearings, on different grades.
    routes = {
        'Approach': (START, NORTH, (head, steps, notch)),
        'Hollow': ((0, 106.5, -12), NORTH, (shelf, Piece(5, -1), Piece(0, 1), notch)),
        'WestRidge': (
            (-8, 106.5, -4),
            WEST,
            (
                notch,
                steps,
                Piece(2, 1, 1),
                overlook,
                Piece(5, -1),
                shelf,
                Piece(0, 1),
                Piece(4, -1, 1),
                roots,
                overlook,
            ),
        ),
        'EastWood': (
            (8, 106.5, -4),
            EAST,
            (
                roots,
                Piece(5, -1, -1),
                Piece(2, 1, 1),
                Piece(1, 2, -1),
                steps,
                overlook,
                Piece(4, -1, -1),
                Piece(5, -1),
                Piece(0, 1),
                Piece(5, -1),
            ),
        ),
        'Descent': (
            (0, 106.5, -60),
            NORTH,
            (replace(shelf, winter=True), replace(roots, winter=True), gate),
        ),
    }
    stamps = [
        Stamp(CROSSING, fork, NORTH, label)
        for fork, label in ((SOUTH_FORK, 'SouthFork'), (NORTH_FORK, 'NorthFork'))
    ]
    for label, (start, heading, pieces) in routes.items():
        path, end, facing = stitch(label, start, heading, pieces)
        expected = END if label == 'Descent' else (SOUTH_FORK if label == 'Approach' else NORTH_FORK)
        if label != 'Descent':
            dx, dz = rotate(0, -LENGTH, facing)
            end = (end[0] + dx, end[1], end[2] + dz)
        if end != expected:
            raise ValueError(f'{label} misses its destination at {end}, expected {expected}')
        stamps.extend(path)
    return stamps
