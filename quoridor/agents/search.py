"""Minimax search, with alpha-beta pruning and move ordering as switches.

Medium, Hard and the experiments all use this one class, so the comparison
"with and without pruning" compares the same code.

The search is written in negamax form. Quoridor is zero-sum: a score that is
good for one player is equally bad for the other. So instead of one function
that maximises and one that minimises, each level maximises for the player to
move and flips the sign of the score that comes back from the level below.
"""

import time

from quoridor.agents.evaluation import DEFAULT_WEIGHTS, Weights, evaluate
from quoridor.engine.board import PAWN, Move
from quoridor.engine.paths import walls_across
from quoridor.engine.position import Position
from quoridor.engine.rules import pawn_targets, wall_fits

INFINITY = 1_000_000
WIN = 100_000              # a win found n moves deep scores WIN - n, so faster is better
CLOCK_INTERVAL = 32        # look at the clock once every 32 positions


class OutOfTime(Exception):
    """The deadline passed in the middle of a search."""


class Search:
    def __init__(self, weights: Weights = DEFAULT_WEIGHTS, prune: bool = True,
                 order: bool = True, deadline: float | None = None):
        self.weights = weights
        self.prune = prune
        self.order = order
        self.deadline = deadline        # a time.perf_counter() value, or None
        self.nodes = 0                  # positions visited
        self._refuted_by: dict[int, Move] = {}   # level -> last move that caused a cut

    # -- which moves are searched ---------------------------------------------------

    def candidates(self, position: Position, level: int = 0) -> list[Move]:
        """All pawn moves, plus the walls that can slow the opponent down.

        A wall that does not cut the opponent's shortest path leaves that path
        open, so it cannot make the distance longer. Only walls across the path
        are kept: about 15 instead of about 128.
        """
        me = position.turn
        pawn_moves = [Move(PAWN, s) for s in pawn_targets(position)]
        walls = []
        if position.walls_left[me]:
            path = position.path(1 - me)
            walls = [w for w in walls_across(position.board, path) if wall_fits(position, w)]
        if not self.order:
            return walls + pawn_moves

        # Ordering: steps toward the goal first, then walls (nearest to the
        # opponent first), then the other steps.
        now = position.distance(me)
        closer, other = [], []
        for move in pawn_moves:
            improves = position.after(move).distance(me) < now
            (closer if improves else other).append(move)
        moves = closer + walls + other
        # A move that caused a cut in a sister position often does so again.
        killer = self._refuted_by.get(level)
        if killer in moves:
            moves.remove(killer)
            moves.insert(0, killer)
        return moves

    @staticmethod
    def next_position(position: Position, move: Move) -> Position | None:
        """The position after the move, or None if a wall breaks the path rule."""
        following = position.after(move)
        if move.kind != PAWN and following.someone_is_trapped():
            return None
        return following

    # -- the search ---------------------------------------------------------------

    def value(self, position: Position, depth: int, alpha: int = -INFINITY,
              beta: int = INFINITY, level: int = 0) -> int:
        """Minimax value of the position for the player to move."""
        self.nodes += 1
        if (self.deadline is not None and self.nodes % CLOCK_INTERVAL == 0
                and time.perf_counter() >= self.deadline):
            raise OutOfTime
        if position.winner is not None:
            return level - WIN          # the opponent has just reached the goal
        if depth == 0:
            return evaluate(position, self.weights)

        best = -INFINITY
        for move in self.candidates(position, level):
            following = self.next_position(position, move)
            if following is None:
                continue
            score = -self.value(following, depth - 1, -beta, -alpha, level + 1)
            best = max(best, score)
            if self.prune:
                alpha = max(alpha, score)
                if alpha >= beta:       # the opponent will never allow this position
                    self._refuted_by[level] = move
                    break
        return best

    def best_moves(self, position: Position, depth: int,
                   first: Move | None = None) -> tuple[list[Move], int]:
        """The best move(s) for the player to move, and their value.

        Without pruning every value is exact, so all equal best moves are
        returned. With pruning only the first best move is known to be best.
        `first` is searched before the others (used by iterative deepening).
        """
        self.nodes += 1
        moves = self.candidates(position)
        if first in moves:
            moves.remove(first)
            moves.insert(0, first)
        best, chosen = -INFINITY, []
        for move in moves:
            following = self.next_position(position, move)
            if following is None:
                continue
            alpha = best if self.prune else -INFINITY
            score = -self.value(following, depth - 1, -INFINITY, -alpha, 1)
            if score > best:
                best, chosen = score, [move]
            elif score == best and not self.prune:
                chosen.append(move)
        return chosen, best
