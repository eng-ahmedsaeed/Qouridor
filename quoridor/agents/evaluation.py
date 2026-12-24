"""The evaluation function: how good is a position for the player to move?

    score =  path  * (opponent distance - my distance)
           + walls * (my walls left - opponent walls left)
           + exits * (my shortest first steps - opponent's)
           + race  * (+1 or -1 when the running race is already decided)

See the report for the reason behind each feature and each weight.
"""

from typing import NamedTuple

from quoridor.engine.position import Position


class Weights(NamedTuple):
    path: int = 10
    walls: int = 12
    exits: int = 1
    race: int = 40


DEFAULT_WEIGHTS = Weights()


def race_result(my_distance: int, other_distance: int, my_walls: int, other_walls: int) -> int:
    """+1 / -1 when a player without walls to face will arrive first, else 0.

    A player with no walls left cannot slow the other one down. The player to
    move arrives first when the distances are equal.
    """
    if other_walls == 0 and my_distance <= other_distance:
        return 1
    if my_walls == 0 and other_distance < my_distance:
        return -1
    return 0


def evaluate(position: Position, weights: Weights = DEFAULT_WEIGHTS) -> int:
    me = position.turn
    my_distance, my_exits = position.measured(me)
    other_distance, other_exits = position.measured(1 - me)
    my_walls, other_walls = position.walls_left[me], position.walls_left[1 - me]
    return (
        weights.path * (other_distance - my_distance)
        + weights.walls * (my_walls - other_walls)
        + weights.exits * (my_exits - other_exits)
        + weights.race * race_result(my_distance, other_distance, my_walls, other_walls)
    )
