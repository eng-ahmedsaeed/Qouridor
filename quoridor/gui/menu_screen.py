"""The first screen: game mode, level, board size and wall count."""

import pygame

from quoridor.engine.match import BOARD_SIZES, LEVELS, WALL_COUNTS, Match, Settings
from quoridor.gui import theme
from quoridor.gui.button import Button

LEFT = 250
WIDTH = 500
LEVEL_NOTES = {
    "easy": "Greedy: always follows its own shortest path.",
    "medium": "Minimax, three moves deep.",
    "hard": "Alpha-beta with iterative deepening, up to 2 seconds per move.",
}


class MenuScreen:
    def __init__(self, app):
        self.app = app
        self.versus_computer = True
        self.level = "medium"
        self.size = 9
        self.walls = 10
        self.message = ""
        self.buttons = (
            self._row(170, [("Human vs Human", "versus_computer", False),
                            ("Human vs Computer", "versus_computer", True)])
            + self._row(265, [(n.capitalize(), "level", n) for n in LEVELS],
                        enabled=lambda: self.versus_computer)
            + self._row(390, [(f"{n} x {n}", "size", n) for n in BOARD_SIZES])
            + [
                Button((LEFT, 485, 60, 42), "-", lambda: self._change_walls(-1),
                       enabled=lambda: self.walls > WALL_COUNTS[0]),
                Button((LEFT + 160, 485, 60, 42), "+", lambda: self._change_walls(1),
                       enabled=lambda: self.walls < WALL_COUNTS[-1]),
                Button((LEFT, 565, 320, 54), "Start game", self.start, chosen=lambda: True),
                Button((LEFT + 335, 565, 165, 54), "Load game", self.app.load),
            ]
        )

    def _row(self, y, options, enabled=lambda: True) -> list[Button]:
        """Buttons side by side. A click stores its value in the named attribute."""
        width = (WIDTH - 10 * (len(options) - 1)) / len(options)
        return [
            Button((LEFT + i * (width + 10), y, width, 42), label,
                   lambda name=name, value=value: setattr(self, name, value),
                   chosen=lambda name=name, value=value: getattr(self, name) == value,
                   enabled=enabled)
            for i, (label, name, value) in enumerate(options)
        ]

    def _change_walls(self, step: int) -> None:
        self.walls += step

    def start(self) -> None:
        level = self.level if self.versus_computer else None
        self.app.show_game(Match(Settings(self.size, self.walls, level)))

    # -- called by the app -------------------------------------------------------

    def handle(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            any(button.click(event.pos) for button in self.buttons)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.start()

    def update(self) -> None:
        pass

    def draw(self, surface) -> None:
        surface.fill(theme.BACKGROUND)
        theme.write(surface, "Quoridor", (500, 65), 52, bold=True, centre=True)
        theme.write(surface, "Reach the opposite side first. Move, or place a wall.",
                    (500, 110), 18, theme.TEXT_SOFT, centre=True)
        for y, label in ((146, "Mode"), (241, "Computer level"), (366, "Board size"),
                         (461, "Walls for each player")):
            theme.write(surface, label, (LEFT, y), 16, theme.TEXT_SOFT)
        if self.versus_computer:
            theme.write(surface, LEVEL_NOTES[self.level], (LEFT, 316), 16, theme.TEXT_SOFT)
        theme.write(surface, str(self.walls), (LEFT + 110, 506), 24, bold=True, centre=True)
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.draw(surface, mouse)
        theme.write(surface, self.message, (500, 655), 17, theme.ERROR, centre=True)
