"""Runs a computer player in the background so the window does not freeze."""

import threading
import time

from quoridor.agents.players import make_player
from quoridor.engine.board import Move
from quoridor.engine.position import Position

SHORTEST_WAIT = 0.4     # seconds; an instant answer would be hard to follow


class Thinking:
    """One computer turn, for one position."""

    def __init__(self, level: str, position: Position):
        self.position = position
        self._ready_at = time.perf_counter() + SHORTEST_WAIT
        self._move: Move | None = None
        self._error: Exception | None = None
        self._player = make_player(level)
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self) -> None:
        try:
            self._move = self._player.choose(self.position)
        except Exception as error:      # shown by `result`, in the main thread
            self._error = error

    def result(self) -> Move | None:
        """The move when it is ready, None while the player is still thinking."""
        if self._error is not None:
            raise self._error
        if time.perf_counter() < self._ready_at:
            return None
        return self._move
