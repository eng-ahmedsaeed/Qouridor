"""Plays games between computer players. Shared by all experiment scripts."""

import random

from quoridor.agents.players import Player
from quoridor.engine.position import Position
from quoridor.engine.rules import legal_moves, play

OPENING_PLIES = 4
MAX_PLIES = 300        # a game this long is counted as a draw


def random_opening(seed: int, plies: int = OPENING_PLIES) -> Position:
    """A start position made by a few random legal moves.

    Without this, players that always answer in the same way would repeat one
    game. The same seed gives the same opening, so both players can be given it
    once from each side.
    """
    rng = random.Random(seed)
    position = Position.initial()
    for _ in range(plies):
        position = play(position, rng.choice(legal_moves(position)))
    return position


def play_game(players: tuple[Player, Player], start: Position) -> dict:
    """Play to the end. Every move goes through the rules, so an illegal move raises."""
    position = start
    thoughts = ([], [])
    plies = 0
    while position.winner is None and plies < MAX_PLIES:
        side = position.turn
        move = players[side].choose(position)
        thoughts[side].append(players[side].thought)
        position = play(position, move)
        plies += 1
    return {"winner": position.winner, "plies": plies, "thoughts": thoughts}
