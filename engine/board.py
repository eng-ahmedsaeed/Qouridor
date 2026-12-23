"""Fixed facts about a board of a given size.

Squares are numbered row by row from the top-left corner, so on a 9x9 board
square 0 is the top-left corner and square 80 the bottom-right corner:

    square = row * size + column

A *set of squares* is stored in one Python integer: bit number s is 1 when
square s is in the set. This makes the path search fast, because one shift or
one AND works on the whole set at once.
"""

from functools import lru_cache
from typing import NamedTuple

PAWN = "P"         
HORIZONTAL = "H"  
VERTICAL = "V"     


class Move(NamedTuple):
    """One turn. For walls, `square` is the top-left of the four squares touched."""

    kind: str
    square: int


class Board:
    """Lookup tables for one board size. Use `board_of_size` to get one."""

    def __init__(self, size: int):
        if size < 3 or size % 2 == 0:
            raise ValueError("board size must be an odd number, 3 or more")
        self.size = size
        last = size - 1
        middle = size // 2

       
        self.start_squares = (last * size + middle, middle)
        top_row = (1 << size) - 1
        self.goal_sets = (top_row, top_row << (last * size))

      
        self.open_south = (1 << (last * size)) - 1
        self.open_east = sum(
            1 << (r * size + c) for r in range(size) for c in range(last)
        )

       
        self.wall_squares = [r * size + c for r in range(last) for c in range(last)]
        self.all_walls = [
            Move(kind, s) for kind in (HORIZONTAL, VERTICAL) for s in self.wall_squares
        ]
       
        self.walls_below = [self._covering(HORIZONTAL, s, 1) for s in range(size * size)]
        self.walls_right = [self._covering(VERTICAL, s, size) for s in range(size * size)]

    def _covering(self, kind: str, square: int, step: int) -> list[Move]:
        """The one or two wall positions of `kind` that cover one edge of `square`."""
        found = []
        for start in (square, square - step):
            row, col = divmod(start, self.size)
            same_line = kind == VERTICAL or row == square // self.size
            if start >= 0 and same_line and row < self.size - 1 and col < self.size - 1:
                found.append(Move(kind, start))
        return found

   

    def name_of(self, move: Move) -> str:
        row, col = divmod(move.square, self.size)
        name = f"{chr(ord('a') + col)}{self.size - row}"
        return name if move.kind == PAWN else name + move.kind.lower()

    def parse(self, text: str) -> Move:
        """Read a name written by `name_of`. Raises ValueError if it is malformed."""
        kind = PAWN
        body = text
        if text[-1:] in ("h", "v"):
            kind, body = text[-1].upper(), text[:-1]
        if len(body) < 2 or not body[1:].isascii() or not body[1:].isdigit():
            raise ValueError(f"cannot read move {text!r}")
        col, row = ord(body[0]) - ord("a"), self.size - int(body[1:])
        limit = self.size if kind == PAWN else self.size - 1
        if not (0 <= col < limit and 0 <= row < limit):
            raise ValueError(f"move {text!r} is outside the board")
        return Move(kind, row * self.size + col)


@lru_cache(maxsize=None)
def board_of_size(size: int) -> Board:
    """Build each board size once and reuse it."""
    return Board(size)
