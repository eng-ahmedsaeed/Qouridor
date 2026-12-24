"""Draws the board and finds which move the mouse is pointing at."""

import pygame

from quoridor.engine.board import HORIZONTAL, PAWN, VERTICAL, Board, Move
from quoridor.engine.position import Position
from quoridor.gui import theme


class BoardView:
    def __init__(self, board: Board):
        self.board = board
        size = board.size
        area = theme.BOARD_AREA
        self.square = area.width / (size + (size - 1) * theme.GAP_RATIO)
        self.gap = self.square * theme.GAP_RATIO
        self.pitch = self.square + self.gap      # from one square to the next

    # -- geometry -------------------------------------------------------------

    def square_rect(self, square: int) -> pygame.Rect:
        row, col = divmod(square, self.board.size)
        left = theme.BOARD_AREA.left + col * self.pitch
        top = theme.BOARD_AREA.top + row * self.pitch
        return pygame.Rect(round(left), round(top), round(self.square), round(self.square))

    def wall_rect(self, wall: Move) -> pygame.Rect:
        first = self.square_rect(wall.square)
        length, width = round(2 * self.square + self.gap), round(self.gap)
        if wall.kind == HORIZONTAL:
            return pygame.Rect(first.left, first.bottom, length, width)
        return pygame.Rect(first.right, first.top, width, length)

    def move_at(self, point) -> Move | None:
        """A square gives a pawn move; a gap between squares gives a wall."""
        if not theme.BOARD_AREA.collidepoint(point):
            return None
        x, y = point[0] - theme.BOARD_AREA.left, point[1] - theme.BOARD_AREA.top
        last = self.board.size - 1
        col, row = min(int(x // self.pitch), last), min(int(y // self.pitch), last)
        in_col = col == last or x - col * self.pitch <= self.square
        in_row = row == last or y - row * self.pitch <= self.square
        if in_col and in_row:
            return Move(PAWN, row * self.board.size + col)
        # The middle of the wall snaps to the nearest crossing of two gaps.
        if in_col:
            return Move(HORIZONTAL, row * self.board.size + self._crossing(x))
        return Move(VERTICAL, self._crossing(y) * self.board.size + col)

    def _crossing(self, along: float) -> int:
        nearest = round((along + self.gap / 2) / self.pitch) - 1
        return max(0, min(nearest, self.board.size - 2))

    # -- drawing ----------------------------------------------------------------

    def draw(self, surface, position: Position, targets, hovered: Move | None,
             hovered_ok: bool) -> None:
        pygame.draw.rect(surface, theme.BOARD, theme.BOARD_AREA.inflate(20, 20), border_radius=10)
        size = self.board.size
        for square in range(size * size):
            row = square // size
            colour = theme.GOAL_ROW if row in (0, size - 1) else theme.SQUARE
            if hovered == Move(PAWN, square) and hovered_ok:
                colour = theme.SQUARE_HOVER
            pygame.draw.rect(surface, colour, self.square_rect(square), border_radius=5)
        self._draw_names(surface)

        for square in targets:
            rect = self.square_rect(square)
            pygame.draw.rect(surface, theme.TARGET, rect, width=3, border_radius=5)
            pygame.draw.circle(surface, theme.TARGET, rect.center, self.square * 0.13)
        for wall in position.walls():
            pygame.draw.rect(surface, theme.WALL, self.wall_rect(wall), border_radius=4)
        for player, square in enumerate(position.pawns):
            centre = self.square_rect(square).center
            pygame.draw.circle(surface, theme.PAWN_EDGE, centre, self.square * 0.36)
            pygame.draw.circle(surface, theme.PAWNS[player], centre, self.square * 0.32)
        if hovered is not None and hovered.kind != PAWN:
            colour = theme.WALL_GOOD if hovered_ok else theme.WALL_BAD
            pygame.draw.rect(surface, colour, self.wall_rect(hovered), border_radius=4)

    def _draw_names(self, surface) -> None:
        """Column letters under the board and row numbers on its left."""
        area, size = theme.BOARD_AREA, self.board.size
        for i in range(size):
            middle = i * self.pitch + self.square / 2
            theme.write(surface, chr(ord("a") + i), (area.left + middle, area.bottom + 21),
                        14, theme.TEXT_SOFT, centre=True)
            theme.write(surface, str(size - i), (area.left - 20, area.top + middle),
                        14, theme.TEXT_SOFT, centre=True)
