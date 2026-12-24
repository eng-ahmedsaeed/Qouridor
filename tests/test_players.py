import random
import time

import pytest

from quoridor.agents.evaluation import Weights, evaluate, race_result
from quoridor.agents.players import (EasyPlayer, HardPlayer, MediumPlayer, RandomPlayer,
                                     make_player)
from quoridor.agents.search import WIN, Search
from quoridor.engine.position import Position
from quoridor.engine.rules import legal_moves, legal_walls, why_illegal
from tests.helpers import placed, position_from, random_position


@pytest.mark.parametrize("make", [RandomPlayer, EasyPlayer, MediumPlayer,
                                  lambda: HardPlayer(time_limit=0.15)])
def test_moves_are_always_legal(make):
    for seed in range(25):
        p = random_position(seed)
        assert why_illegal(p, make().choose(p)) is None


@pytest.mark.parametrize("size", [5, 7, 11])
def test_other_board_sizes(size):
    for seed in range(4):
        p = random_position(seed, size=size, walls=6)
        for player in (EasyPlayer(), MediumPlayer(), HardPlayer(time_limit=0.2)):
            assert why_illegal(p, player.choose(p)) is None


def test_finished_game_is_refused():
    p = position_from("e2", "e8", "e3", "e7", "e4", "e6", "e5", "e4", "e6", "e3", "e7", "e2",
                      "e8", "e1")
    assert p.winner == 1
    with pytest.raises(ValueError):
        EasyPlayer().choose(p)


def test_pruning_and_ordering_do_not_change_the_value():
    for seed in range(12):
        p = random_position(seed)
        plain = Search(prune=False, order=False)
        _, expected = plain.best_moves(p, 3)
        for order in (False, True):
            pruned = Search(prune=True, order=order)
            moves, value = pruned.best_moves(p, 3)
            assert value == expected
            assert moves[0] in Search(prune=False).best_moves(p, 3)[0]
            assert pruned.nodes <= plain.nodes


def test_walls_not_searched_cannot_slow_the_opponent():
    """The reason for the short wall list: every other wall leaves the distance alone."""
    for seed in range(15):
        p = random_position(seed)
        kept = set(Search().candidates(p))
        for wall in legal_walls(p):
            if wall not in kept:
                assert p.after(wall).distance(1 - p.turn) == p.distance(1 - p.turn)


def test_takes_an_immediate_win():
    p = placed("c8", "e5")
    for player in (EasyPlayer(), MediumPlayer(), HardPlayer()):
        assert p.board.name_of(player.choose(p)) == "c9"


def test_stops_an_immediate_loss_with_a_wall():
    p = placed("a3", "e2", turn=0)
    for player in (MediumPlayer(), HardPlayer(time_limit=0.5)):
        assert player.choose(p).kind != "P"


def test_medium_depth_is_at_least_three():
    player = MediumPlayer()
    player.choose(Position.initial())
    assert player.thought.depth >= 3


def test_hard_stays_inside_two_seconds():
    for seed in (1, 5, 9):
        player = HardPlayer()
        started = time.perf_counter()
        player.choose(random_position(seed, max_plies=25))
        assert time.perf_counter() - started < 2.0
        assert player.thought.depth >= 1


def test_hard_answers_even_without_time():
    p = Position.initial()
    assert HardPlayer(time_limit=0.0).choose(p) in legal_moves(p)


def test_evaluation_is_zero_sum_and_uses_each_feature():
    start = Position.initial()
    assert evaluate(start) == 0
    for seed in range(40):
        p = random_position(seed)
        me, other = p.turn, 1 - p.turn
        gap = p.distance(other) - p.distance(me)
        assert evaluate(p, Weights(1, 0, 0, 0)) == gap
        assert evaluate(p, Weights(0, 1, 0, 0)) == p.walls_left[me] - p.walls_left[other]
        assert abs(evaluate(p)) < WIN // 2


def test_race_result():
    assert race_result(3, 3, 0, 0) == 1      # equal distance: the player to move wins
    assert race_result(4, 3, 0, 0) == -1
    assert race_result(4, 3, 2, 0) == 0      # I can still place walls
    assert race_result(3, 4, 0, 1) == 0


def test_level_names():
    assert isinstance(make_player("easy"), EasyPlayer)
    assert isinstance(make_player("medium"), MediumPlayer)
    assert isinstance(make_player("hard"), HardPlayer)
