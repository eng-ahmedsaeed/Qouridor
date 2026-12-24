"""The computer players: Random, Easy (greedy), Medium and Hard."""

import random
import time
from dataclasses import dataclass

from quoridor.agents.evaluation import DEFAULT_WEIGHTS, Weights
from quoridor.agents.search import WIN, OutOfTime, Search
from quoridor.engine.board import PAWN, Move
from quoridor.engine.position import Position
from quoridor.engine.rules import legal_moves, pawn_targets


@dataclass
class Thought:
    """What the player did for its last move. Used by the experiments."""

    depth: int = 0
    nodes: int = 0
    seconds: float = 0.0


class Player:
    """Base class. A subclass only has to write `_decide`."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.thought = Thought()

    def choose(self, position: Position) -> Move:
        """Pick a legal move. The game must not be over."""
        if position.winner is not None:
            raise ValueError("the game is over")
        started = time.perf_counter()
        self.thought = Thought()
        move = self._decide(position, started)
        self.thought.seconds = time.perf_counter() - started
        return move

    def _decide(self, position: Position, started: float) -> Move:
        raise NotImplementedError


class RandomPlayer(Player):
    """Any legal move, all with the same chance. Used only in the experiments."""

    def _decide(self, position, started):
        return self.rng.choice(legal_moves(position))


class EasyPlayer(Player):
    """Greedy: take the step that leaves the shortest path. Never places walls."""

    def _decide(self, position, started):
        me = position.turn
        distance = {s: position.after(Move(PAWN, s)).distance(me)
                    for s in pawn_targets(position)}
        shortest = min(distance.values())
        return Move(PAWN, self.rng.choice([s for s, d in distance.items() if d == shortest]))


class MediumPlayer(Player):
    """Plain minimax to a fixed depth, without pruning."""

    def __init__(self, depth: int = 3, weights: Weights = DEFAULT_WEIGHTS, rng=None):
        super().__init__(rng)
        self.depth = depth
        self.weights = weights

    def _decide(self, position, started):
        search = Search(self.weights, prune=False)
        moves, _ = search.best_moves(position, self.depth)
        self.thought.depth, self.thought.nodes = self.depth, search.nodes
        return self.rng.choice(moves)


class HardPlayer(Player):
    """Alpha-beta with iterative deepening inside a time limit.

    It searches depth 1, then 2, then 3 and so on until time runs out, and plays
    the result of the last depth that was finished. The search stops a little
    before the limit so the move is returned inside it.
    """

    def __init__(self, time_limit: float = 2.0, weights: Weights = DEFAULT_WEIGHTS,
                 rng=None, max_depth: int = 40):
        super().__init__(rng)
        self.time_limit = time_limit
        self.weights = weights
        self.max_depth = max_depth

    def _decide(self, position, started):
        # A legal answer exists before the search starts, whatever happens later.
        best = Move(PAWN, pawn_targets(position)[0])
        search = Search(self.weights, deadline=started + 0.9 * self.time_limit)
        try:
            for depth in range(1, self.max_depth + 1):
                moves, value = search.best_moves(position, depth, first=best)
                best = moves[0]
                self.thought.depth = depth
                if abs(value) > WIN // 2:     # a forced win or loss: deeper adds nothing
                    break
        except OutOfTime:
            pass
        self.thought.nodes = search.nodes
        return best


def make_player(level: str) -> Player:
    """The player for a level name used in the menu."""
    return {"easy": EasyPlayer, "medium": MediumPlayer, "hard": HardPlayer}[level]()
