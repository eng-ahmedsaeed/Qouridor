"""A game in progress: settings, the list of positions, undo and redo."""

from dataclasses import dataclass

from quoridor.engine.board import Move
from quoridor.engine.position import Position
from quoridor.engine.rules import play

HUMAN = 0       # in Human vs Computer the human is always player 0 and moves first
COMPUTER = 1
BOARD_SIZES = (5, 7, 9, 11)
WALL_COUNTS = tuple(range(0, 21))
LEVELS = ("easy", "medium", "hard")


@dataclass(frozen=True)
class Settings:
    """What the players chose in the menu. `level` is None for Human vs Human."""

    size: int = 9
    walls: int = 10
    level: str | None = None

    def __post_init__(self):
        # `type(...) is int` also refuses True/False and 9.0 from a save file.
        if type(self.size) is not int or self.size not in BOARD_SIZES:
            raise ValueError(f"board size must be one of {BOARD_SIZES}")
        if type(self.walls) is not int or self.walls not in WALL_COUNTS:
            raise ValueError("walls must be a whole number from 0 to 20")
        if self.level is not None and self.level not in LEVELS:
            raise ValueError(f"level must be one of {LEVELS}")


class Match:
    """Keeps every position, so undo and redo only move an index."""

    def __init__(self, settings: Settings = Settings()):
        self.settings = settings
        self.reset()

    def reset(self) -> None:
        self._positions = [Position.initial(self.settings.size, self.settings.walls)]
        self._moves: list[Move] = []
        self._now = 0

    @property
    def position(self) -> Position:
        return self._positions[self._now]

    @property
    def moves(self) -> list[Move]:
        """Moves played up to the current position (undone moves are not included)."""
        return self._moves[:self._now]

    @property
    def computer_to_move(self) -> bool:
        return (self.settings.level is not None
                and self.position.turn == COMPUTER and self.position.winner is None)

    def play(self, move: Move) -> None:
        """Play a legal move. Raises IllegalMove and changes nothing otherwise."""
        following = play(self.position, move)
        del self._positions[self._now + 1:]     # a new move ends the redo list
        del self._moves[self._now:]
        self._positions.append(following)
        self._moves.append(move)
        self._now += 1

    def undo(self) -> bool:
        return self._travel(-1)

    def redo(self) -> bool:
        return self._travel(+1)

    def _travel(self, step: int) -> bool:
        """Go one move back or forward; against the computer, to a human turn."""
        target = self._now + step
        if self.settings.level is not None:
            while (0 <= target < len(self._positions)
                   and self._positions[target].turn == COMPUTER
                   and self._positions[target].winner is None):
                target += step
        if not 0 <= target < len(self._positions):
            return False
        self._now = target
        return True
