"""One state of the game. A Position never changes; a move creates a new one."""

from quoridor.engine.board import HORIZONTAL, PAWN, Board, Move, board_of_size
from quoridor.engine.paths import NO_PATH, measure, shortest_path


class Position:
    """Pawns, walls, walls left and whose turn it is (player 0 or player 1)."""

    __slots__ = ("board", "pawns", "walls_left", "turn", "south", "east",
                 "h_walls", "v_walls", "_measured")

    def __init__(self, board: Board, pawns, walls_left, turn,
                 south, east, h_walls, v_walls, measured=(None, None)):
        self.board = board
        self.pawns = pawns              # (square of player 0, square of player 1)
        self.walls_left = walls_left    # (player 0, player 1)
        self.turn = turn
        self.south = south              # squares with an open lower edge
        self.east = east                # squares with an open right edge
        self.h_walls = h_walls          # set of squares where horizontal walls start
        self.v_walls = v_walls          # set of squares where vertical walls start
        self._measured = measured       # path results, filled in when first needed

    @classmethod
    def initial(cls, size: int = 9, walls: int = 10) -> "Position":
        if walls < 0:
            raise ValueError("wall count cannot be negative")
        board = board_of_size(size)
        return cls(board, board.start_squares, (walls, walls), 0,
                   board.open_south, board.open_east, 0, 0)

    # -- questions about the position ------------------------------------------

    @property
    def winner(self) -> int | None:
        for player in (0, 1):
            if self.board.goal_sets[player] >> self.pawns[player] & 1:
                return player
        return None

    def measured(self, player: int) -> tuple[int, int]:
        """(distance to goal, number of shortest first steps), computed once."""
        result = self._measured[player]
        if result is None:
            result = measure(1 << self.pawns[player], self.board.goal_sets[player],
                             self.south, self.east, self.board.size)
            mine = self._measured
            self._measured = (result, mine[1]) if player == 0 else (mine[0], result)
        return result

    def distance(self, player: int) -> int:
        return self.measured(player)[0]

    def path(self, player: int) -> list[int]:
        return shortest_path(1 << self.pawns[player], self.board.goal_sets[player],
                             self.south, self.east, self.board.size)

    def someone_is_trapped(self) -> bool:
        return self.distance(0) == NO_PATH or self.distance(1) == NO_PATH

    def walls(self) -> list[Move]:
        """Walls on the board."""
        return [w for w in self.board.all_walls
                if (self.h_walls if w.kind == HORIZONTAL else self.v_walls) >> w.square & 1]

    # -- making the next position -------------------------------------------------

    def after(self, move: Move) -> "Position":
        """The position after `move`. Does NOT check the rules; see rules.play."""
        me = self.turn
        kind, square = move
        if kind == PAWN:
            # Walls are unchanged, so the opponent's path result is still right.
            if me == 0:
                pawns, measured = (square, self.pawns[1]), (None, self._measured[1])
            else:
                pawns, measured = (self.pawns[0], square), (self._measured[0], None)
            return Position(self.board, pawns, self.walls_left, 1 - me,
                            self.south, self.east, self.h_walls, self.v_walls, measured)

        mine, theirs = self.walls_left[me] - 1, self.walls_left[1 - me]
        left = (mine, theirs) if me == 0 else (theirs, mine)
        start = 1 << square
        south, east, h_walls, v_walls = self.south, self.east, self.h_walls, self.v_walls
        if kind == HORIZONTAL:
            south &= ~(start | start << 1)
            h_walls |= start
        else:
            east &= ~(start | start << self.board.size)
            v_walls |= start
        return Position(self.board, self.pawns, left, 1 - me, south, east, h_walls, v_walls)
