"""The window and the main loop. It shows one screen at a time."""

import pygame

from quoridor.engine.match import Match
from quoridor.engine.storage import BadSaveFile, load_match
from quoridor.gui import files, theme
from quoridor.gui.game_screen import GameScreen
from quoridor.gui.menu_screen import MenuScreen

FRAMES_PER_SECOND = 30


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Quoridor")
        self.window = pygame.display.set_mode(theme.WINDOW)
        self.menu = MenuScreen(self)
        self.screen = self.menu
        self.running = True

    def show_menu(self) -> None:
        self.menu.message = ""
        self.screen = self.menu

    def show_game(self, match: Match) -> None:
        self.screen = GameScreen(self, match)

    def load(self) -> None:
        """Open a saved game. A bad file leaves the current screen as it was."""
        path = files.ask_open_path()
        if not path:
            return
        try:
            match = load_match(path)
        except BadSaveFile as error:
            if self.screen is self.menu:
                self.menu.message = "This file is not a valid saved game."
            else:
                self.screen.say(str(error).capitalize(), error=True)
            return
        self.show_game(match)
        self.screen.say("Game loaded.")

    def step(self) -> None:
        """One frame: read the input, update, draw."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            else:
                self.screen.handle(event)
        self.screen.update()
        self.screen.draw(self.window)
        pygame.display.flip()

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            self.step()
            clock.tick(FRAMES_PER_SECOND)
        pygame.quit()


def run() -> None:
    App().run()
