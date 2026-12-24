"""Breadth-first search (BFS) on sets of squares.

Normal BFS takes squares from a queue one at a time. Here a whole BFS level is
one integer (see board.py), so each loop turn moves every square of the level
to its neighbours at once. The order of discovery, and so the distance, is the
same as in the queue version.

`south` holds the squares whose lower edge is open, `east` the squares whose
right edge is open. Edges at the border and edges under a wall are not open,
so a set can never leave the board or pass through a wall.
"""

from quoridor.engine.board import Move

NO_PATH = -1


def neighbours(squares: int, south: int, east: int, size: int) -> int:
    """All squares one open step away from any square in the set."""
    return (
        ((squares >> size) & south)      # up: the square above must be open below
        | ((squares & south) << size)    # down
        | ((squares >> 1) & east)        # left: the square on the left must be open
        | ((squares & east) << 1)        # right
    )


def measure(pawn: int, goal: int, south: int, east: int, size: int) -> tuple[int, int]:
    """Search from the goal row back to the pawn.

    Returns (distance, exits). `exits` is how many first steps begin a shortest
    path. Returns (NO_PATH, 0) when the pawn cannot reach its goal row.
    """
    level = seen = goal
    previous = 0
    distance = 0
    while not level & pawn:
        previous = level
        level = neighbours(level, south, east, size) & ~seen
        if not level:
            return NO_PATH, 0
        seen |= level
        distance += 1
    exits = neighbours(pawn, south, east, size) & previous
    return distance, exits.bit_count()


def shortest_path(pawn: int, goal: int, south: int, east: int, size: int) -> list[int]:
    """One shortest path as a list of squares, pawn first. Empty if there is none."""
    levels = [goal]
    seen = goal
    while not levels[-1] & pawn:
        level = neighbours(levels[-1], south, east, size) & ~seen
        if not level:
            return []
        seen |= level
        levels.append(level)

    # Walk back: from the pawn, always step into the next level closer to the goal.
    here = pawn
    path = [here.bit_length() - 1]
    for level in reversed(levels[:-1]):
        options = neighbours(here, south, east, size) & level
        here = options & -options        # keep only the lowest set bit
        path.append(here.bit_length() - 1)
    return path


def walls_across(board, path: list[int]) -> list[Move]:
    """Every wall position that cuts at least one step of the path."""
    walls = []
    for a, b in zip(path, path[1:]):
        first = min(a, b)
        table = board.walls_below if abs(a - b) == board.size else board.walls_right
        walls.extend(table[first])
    return list(dict.fromkeys(walls))    # remove repeats, keep the order
