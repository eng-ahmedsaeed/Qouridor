"""Shared by the tests."""

import random
from collections import deque

from quoridor.engine.board import PAWN, Move
from quoridor.engine.position import Position
from quoridor.engine.rules import pawn_targets, play, why_illegal


def position_from(*names: str, size: int = 9, walls: int = 10) -> Position:
    """Play moves given by name, for example position_from("e2", "e8", "a1h")."""
    position = Position.initial(size, walls)
    for name in names:
        position = play(position, position.board.parse(name))
    return position


def placed(white: str, black: str, *wall_names: str, turn: int = 0, size: int = 9) -> Position:
    """A position with the pawns and walls put down directly."""
    position = Position.initial(size, 10)
    for name in wall_names:
        position = position.after(position.board.parse(name))
    parse = position.board.parse
    return Position(position.board, (parse(white).square, parse(black).square), (10, 10),
                    turn, position.south, position.east, position.h_walls, position.v_walls)


def random_position(seed: int, max_plies: int = 60, size: int = 9, walls: int = 10) -> Position:
    """A position reached by legal random play that is not finished."""
    rng = random.Random(seed)
    position = Position.initial(size, walls)
    for _ in range(rng.randrange(max_plies)):
        move = Move(PAWN, rng.choice(pawn_targets(position)))
        if rng.random() < 0.6:
            # Try one random wall; keep the pawn move if the wall is not legal.
            wall = rng.choice(position.board.all_walls)
            if why_illegal(position, wall) is None:
                move = wall
        following = play(position, move)
        if following.winner is not None:
            break
        position = following
    return position


def adjacent_position(seed: int) -> Position | None:
    """A random wall layout with the pawns side by side, or None if one is trapped."""
    rng = random.Random(seed)
    base = random_position(seed)
    size = base.board.size
    row, col = rng.randrange(size), rng.randrange(size)
    r2, c2 = rng.choice([(row + 1, col), (row, col + 1)])
    if r2 == size or c2 == size:
        return None
    pawns = [row * size + col, r2 * size + c2]
    rng.shuffle(pawns)
    position = Position(base.board, tuple(pawns), base.walls_left, rng.randrange(2),
                        base.south, base.east, base.h_walls, base.v_walls)
    if position.winner is not None or position.someone_is_trapped():
        return None
    return position


def queue_bfs(position: Position, player: int) -> int:
    """Ordinary BFS with a queue, written separately to check the fast one."""
    size = position.board.size
    h, v = set(), set()
    for wall in position.walls():
        (h if wall.kind == "H" else v).add(divmod(wall.square, size))

    def blocked(r, c, nr, nc):
        if r == nr:
            left = min(c, nc)
            return (r, left) in v or (r - 1, left) in v
        top = min(r, nr)
        return (top, c) in h or (top, c - 1) in h

    start = divmod(position.pawns[player], size)
    goal = 0 if player == 0 else size - 1
    queue, seen = deque([(start, 0)]), {start}
    while queue:
        (r, c), d = queue.popleft()
        if r == goal:
            return d
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if (0 <= nr < size and 0 <= nc < size and (nr, nc) not in seen
                    and not blocked(r, c, nr, nc)):
                seen.add((nr, nc))
                queue.append(((nr, nc), d + 1))
    return -1
