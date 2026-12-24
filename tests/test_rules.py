import pytest

from quoridor.engine.board import Move
from quoridor.engine.position import Position
from quoridor.engine.rules import IllegalMove, legal_moves, pawn_targets, play, why_illegal
from tests.helpers import placed, position_from, queue_bfs, random_position


def targets(position):
    return {position.board.name_of(Move("P", s)) for s in pawn_targets(position)}


def problem(position, name):
    return why_illegal(position, position.board.parse(name))


def test_start():
    p = Position.initial()
    assert p.board.name_of(Move("P", p.pawns[0])) == "e1"
    assert p.board.name_of(Move("P", p.pawns[1])) == "e9"
    assert p.walls_left == (10, 10) and p.turn == 0 and p.winner is None
    assert p.distance(0) == p.distance(1) == 8
    assert len(legal_moves(p)) == 3 + 128


def test_steps_in_the_open_and_in_a_corner():
    assert targets(placed("e5", "a9")) == {"e6", "e4", "d5", "f5"}
    assert targets(placed("a1", "e9")) == {"a2", "b1"}


def test_walls_block_steps():
    assert targets(placed("e5", "a9", "e6h")) == {"e4", "d5", "f5"}    # wall above e5
    assert targets(placed("e5", "a9", "d6h")) == {"e4", "d5", "f5"}    # its second half
    assert targets(placed("e5", "a9", "e5v")) == {"e6", "e4", "d5"}    # wall right of e5
    assert targets(placed("e5", "a9", "e6v")) == {"e6", "e4", "d5"}    # its second half


def test_straight_jump_all_directions():
    for other, landing in (("e6", "e7"), ("e4", "e3"), ("d5", "c5"), ("f5", "g5")):
        found = targets(placed("e5", other))
        assert landing in found and other not in found and len(found) == 4


def test_diagonal_when_wall_behind_opponent():
    assert targets(placed("e5", "e6", "e7h")) == {"e4", "d5", "f5", "d6", "f6"}


def test_diagonal_when_board_edge_behind_opponent():
    assert targets(placed("a5", "a6", turn=0)) == {"a7", "a4", "b5"}
    assert targets(placed("b5", "a5")) == {"b6", "b4", "c5", "a6", "a4"}


def test_diagonal_side_closed_by_wall():
    assert targets(placed("e5", "e6", "e7h", "e6v")) == {"e4", "d5", "d6"}


def test_wall_between_pawns_stops_the_jump():
    assert targets(placed("e5", "e6", "e6h")) == {"e4", "d5", "f5"}


def test_wall_overlap_and_crossing():
    p = position_from("d5h")
    for name in ("d5h", "c5h", "e5h"):
        assert "overlaps" in problem(p, name)
    assert "crosses" in problem(p, "d5v")
    for name in ("b5h", "f5h", "c5v", "d6v", "d4v"):
        assert problem(p, name) is None
    q = position_from("d5v")
    for name in ("d5v", "d6v", "d4v"):
        assert "overlaps" in problem(q, name)
    assert problem(q, "d7v") is None and problem(q, "d3v") is None


def test_wall_outside_board():
    p = Position.initial()
    for square in (8, 72, 80, -1, 81):
        for kind in "HV":
            assert "outside" in why_illegal(p, Move(kind, square))


def test_path_rule_full_width_barrier():
    # Four walls close columns a to h between rows 1 and 2. Only i1-i2 is open.
    p = position_from("a2h", "c2h", "e2h", "g2h")
    assert p.distance(0) == queue_bfs(p, 0) == 12
    # h2v would close h1-i1, the only way to the gap: it traps player 0 (on e1).
    assert problem(p, "h2v") == "the wall would block the last path to a goal"
    # The same rule protects the opponent: trap player 1 behind the same barrier.
    q = placed("i5", "e2", "a3h", "c3h", "e3h", "g3h", turn=0)
    assert problem(q, "h3v") is None


def test_path_rule_protects_the_opponent():
    p = placed("e5", "e9", "d9h", "c9v")
    assert problem(p, "e9v") == "the wall would block the last path to a goal"


def test_path_rule_box_around_pawn():
    # d2h covers the top of d1-e1, c2v/e2v the two sides: the pawn on e1 is boxed in.
    p = placed("e1", "e9", "d2h", "c2v")
    assert "last path" in problem(p, "e2v")
    before = (p.south, p.east, p.walls_left)
    with pytest.raises(IllegalMove):
        play(p, p.board.parse("e2v"))
    assert (p.south, p.east, p.walls_left) == before


def test_no_walls_left():
    p = position_from("a2h", "e8", walls=1)
    assert p.walls_left == (0, 1)
    assert problem(p, "c2h") == "no walls left"
    assert all(m.kind == "P" for m in legal_moves(p))


def test_illegal_pawn_moves():
    p = Position.initial()
    for name in ("e1", "e3", "d2", "f2", "e9"):
        assert "cannot go" in problem(p, name)
    assert why_illegal(p, Move("P", -5)) and why_illegal(p, Move("P", 999))


@pytest.mark.parametrize("white,black,turn,move,winner",
                         [("a8", "e5", 0, "a9", 0), ("e5", "a2", 1, "a1", 1)])
def test_winning(white, black, turn, move, winner):
    p = play(placed(white, black, turn=turn), Position.initial().board.parse(move))
    assert p.winner == winner
    assert legal_moves(p) == []
    assert problem(p, "c3h") == "the game is over"


def test_win_by_jump():
    p = placed("e7", "e8")
    assert play(p, p.board.parse("e9")).winner == 0


def test_own_base_line_is_not_a_win():
    p = position_from("e2", "e8", "e1")
    assert p.winner is None


@pytest.mark.parametrize("size", [5, 7, 9, 11])
def test_fast_search_equals_queue_bfs(size):
    for seed in range(60):
        p = random_position(seed, size=size)
        for player in (0, 1):
            d = queue_bfs(p, player)
            assert p.distance(player) == d
            path = p.path(player)
            assert len(path) == d + 1 and path[0] == p.pawns[player]


def test_there_is_always_a_pawn_move():
    assert all(pawn_targets(random_position(seed)) for seed in range(300))


def test_board_sizes():
    for bad in (0, 1, 4, 8, -9):
        with pytest.raises(ValueError):
            Position.initial(bad)
    with pytest.raises(ValueError):
        Position.initial(9, -1)
