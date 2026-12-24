"""The screen where the game is played."""

import pygame

from quoridor.engine.board import PAWN
from quoridor.engine.match import COMPUTER, HUMAN, Match
from quoridor.engine.rules import IllegalMove, pawn_targets, why_illegal
from quoridor.engine.storage import save_match
from quoridor.gui import files, theme
from quoridor.gui.board_view import BoardView
from quoridor.gui.button import Button
from quoridor.gui.thinking import Thinking

HELP = ("Click a marked square to move. Point at a gap between squares and click "
        "to place a wall.")


class GameScreen:
    def __init__(self, app, match: Match):
        self.app = app
        self.match = match
        self.view = BoardView(match.position.board)
        self.thinking: Thinking | None = None
        self.notice = ""                # last message about an error or a file
        self.notice_is_error = False

        left, top = theme.PANEL_AREA.left, theme.PANEL_AREA.top + 440
        half, height, step = 130, 40, 50
        self.buttons = [
            Button((left, top, half, height), "Undo (U)", self.undo),
            Button((left + 140, top, half, height), "Redo (Y)", self.redo),
            Button((left, top + step, half, height), "Save (S)", self.save),
            Button((left + 140, top + step, half, height), "Load (L)", self.app.load),
            Button((left, top + 2 * step, half, height), "Reset (R)", self.reset),
            Button((left + 140, top + 2 * step, half, height), "Menu (Esc)", self.app.show_menu),
        ]
        self.keys = {
            pygame.K_u: self.undo, pygame.K_y: self.redo, pygame.K_s: self.save,
            pygame.K_l: self.app.load, pygame.K_r: self.reset,
            pygame.K_ESCAPE: self.app.show_menu,
        }

    # -- actions ----------------------------------------------------------------

    def say(self, text: str, error: bool = False) -> None:
        self.notice, self.notice_is_error = text, error

    def undo(self) -> None:
        self.say("Move undone." if self.match.undo() else "Nothing to undo.")

    def redo(self) -> None:
        self.say("Move played again." if self.match.redo() else "Nothing to redo.")

    def reset(self) -> None:
        self.match.reset()
        self.say("New game started.")

    def save(self) -> None:
        path = files.ask_save_path()
        if not path:
            return
        try:
            save_match(self.match, path)
            self.say("Game saved.")
        except OSError as error:
            self.say(f"The game was not saved: {error}", error=True)

    def play_at(self, point) -> None:
        """A click on the board by a human."""
        move = self.view.move_at(point)
        if move is None:
            return
        if self.match.position.winner is not None:
            self.say("The game is over. Press Reset to play again.")
        elif self.match.computer_to_move:
            self.say("Wait for the computer to move.")
        else:
            try:
                self.match.play(move)
                self.say("")
            except IllegalMove as problem:
                self.say(f"Invalid move: {problem}.", error=True)

    # -- called by the app -------------------------------------------------------

    def handle(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not any(button.click(event.pos) for button in self.buttons):
                self.play_at(event.pos)
        elif event.type == pygame.KEYDOWN and event.key in self.keys:
            self.keys[event.key]()

    def update(self) -> None:
        """Start the computer's turn, or play its move when it is ready."""
        position = self.match.position
        if not self.match.computer_to_move:
            self.thinking = None
            return
        # After undo, reset or load the old answer belongs to another position.
        if self.thinking is None or self.thinking.position is not position:
            self.thinking = Thinking(self.match.settings.level, position)
        move = self.thinking.result()
        if move is not None:
            self.match.play(move)
            self.thinking = None

    # -- drawing ------------------------------------------------------------------

    def name_of(self, player: int) -> str:
        if self.match.settings.level is None:
            return ("White", "Black")[player]
        return "You" if player == HUMAN else f"Computer ({self.match.settings.level})"

    def status(self) -> str:
        position = self.match.position
        winner = position.winner
        if winner is not None:
            return "You win!" if self.name_of(winner) == "You" else f"{self.name_of(winner)} wins!"
        if self.match.computer_to_move:
            return "The computer is thinking..."
        name = self.name_of(position.turn)
        return "Your turn" if name == "You" else f"{name}'s turn"

    def draw(self, surface) -> None:
        surface.fill(theme.BACKGROUND)
        position = self.match.position
        human_turn = position.winner is None and not self.match.computer_to_move
        targets, hovered, allowed = [], None, False
        if human_turn:
            targets = pawn_targets(position)
            hovered = self.view.move_at(pygame.mouse.get_pos())
            if hovered is not None:
                allowed = (hovered.square in targets if hovered.kind == PAWN
                           else why_illegal(position, hovered) is None)
        self.view.draw(surface, position, targets, hovered, allowed)
        self._draw_panel(surface, position)
        if position.winner is not None:
            self._draw_winner(surface)

    def _draw_panel(self, surface, position) -> None:
        area = theme.PANEL_AREA
        theme.write(surface, self.status(), (area.left, area.top - 6), 25, bold=True)
        for row, player in enumerate((COMPUTER, HUMAN)):     # black is at the top
            card = pygame.Rect(area.left, area.top + 40 + row * 112, area.width, 100)
            active = position.winner is None and position.turn == player
            pygame.draw.rect(surface, theme.CARD, card, border_radius=10)
            pygame.draw.rect(surface, theme.CARD_ACTIVE if active else theme.LINE, card,
                             width=4 if active else 1, border_radius=10)
            centre = (card.left + 32, card.top + 32)
            pygame.draw.circle(surface, theme.PAWN_EDGE, centre, 16)
            pygame.draw.circle(surface, theme.PAWNS[player], centre, 14)
            theme.write(surface, self.name_of(player), (card.left + 60, card.top + 12), 18,
                        bold=True)
            left = position.walls_left[player]
            theme.write(surface, f"Walls left: {left}", (card.left + 60, card.top + 36), 17)
            for i in range(left):
                pygame.draw.rect(surface, theme.BOARD, (card.left + 18 + i * 12, card.top + 66, 6, 22),
                                 border_radius=2)
        text_box = pygame.Rect(area.left, area.top + 280, area.width, 150)
        colour = theme.ERROR if self.notice_is_error else theme.TEXT
        theme.write_wrapped(surface, self.notice or HELP, text_box, 17,
                            colour if self.notice else theme.TEXT_SOFT)
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.draw(surface, mouse)

    def _draw_winner(self, surface) -> None:
        banner = pygame.Rect(0, 0, 420, 120)
        banner.center = theme.BOARD_AREA.center
        pygame.draw.rect(surface, theme.CARD, banner, border_radius=14)
        pygame.draw.rect(surface, theme.CARD_ACTIVE, banner, width=4, border_radius=14)
        theme.write(surface, self.status(), (banner.centerx, banner.top + 46), 32, bold=True,
                    centre=True)
        theme.write(surface, "Press Reset to play again", (banner.centerx, banner.top + 88), 17,
                    theme.TEXT_SOFT, centre=True)
