"""The rules of Quoridor: which moves are legal, and why a move is not."""

from quoridor.engine.board import HORIZONTAL, PAWN, Move
from quoridor.engine.position import Position


class IllegalMove(ValueError):
    """Raised by `play`. The text is shown to the user."""


def _open_steps(position: Position, square: int) -> dict[int, int]:
    """{direction: next square} for each open edge. Pawns are ignored here."""
    size = position.board.size
    steps = {}
    if square >= size and position.south >> (square - size) & 1:
        steps[-size] = square - size
    if position.south >> square & 1:
        steps[size] = square + size
    if square and position.east >> (square - 1) & 1:
        steps[-1] = square - 1
    if position.east >> square & 1:
        steps[1] = square + 1
    return steps


def pawn_targets(position: Position) -> list[int]:
    """Squares the player to move may move the pawn to."""
    me, other = position.pawns[position.turn], position.pawns[1 - position.turn]
    targets = []
    for direction, square in _open_steps(position, me).items():
        if square != other:
            targets.append(square)
            continue
        # The opponent is next to us: jump straight over, or go around when the
        # square behind is closed by a wall or by the edge of the board.
        beyond = _open_steps(position, other)
        if direction in beyond:
            targets.append(beyond[direction])
        else:
            targets.extend(s for d, s in beyond.items() if d != -direction)
    return targets


def wall_fits(position: Position, wall: Move) -> bool:
    """True if the wall neither overlaps nor crosses another wall."""
    start = 1 << wall.square
    if wall.kind == HORIZONTAL:
        edges, open_edges, crossing = start | start << 1, position.south, position.v_walls
    else:
        edges, open_edges = start | start << position.board.size, position.east
        crossing = position.h_walls
    return open_edges & edges == edges and not crossing & start


def why_illegal(position: Position, move: Move) -> str | None:
    """None if the move is legal, otherwise the reason in plain words."""
    if position.winner is not None:
        return "the game is over"
    if move.kind == PAWN:
        if move.square in pawn_targets(position):
            return None
        return "the pawn cannot go to that square"
    if move not in position.board.all_walls:
        return "the wall is outside the board"
    if position.walls_left[position.turn] == 0:
        return "no walls left"
    if not wall_fits(position, move):
        return "the wall overlaps or crosses another wall"
    if position.after(move).someone_is_trapped():
        return "the wall would block the last path to a goal"
    return None


def legal_walls(position: Position) -> list[Move]:
    if position.winner is not None or position.walls_left[position.turn] == 0:
        return []
    return [w for w in position.board.all_walls
            if wall_fits(position, w) and not position.after(w).someone_is_trapped()]


def legal_moves(position: Position) -> list[Move]:
    """Every legal move: pawn moves first, then walls."""
    if position.winner is not None:
        return []
    return [Move(PAWN, s) for s in pawn_targets(position)] + legal_walls(position)


def play(position: Position, move: Move) -> Position:
    """Check the move, then return the next position. Raises IllegalMove."""
    problem = why_illegal(position, move)
    if problem:
        raise IllegalMove(problem)
    return position.after(move)
