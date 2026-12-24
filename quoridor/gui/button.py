"""A clickable button."""

from collections.abc import Callable

import pygame

from quoridor.gui import theme


class Button:
    def __init__(self, rect, label: str, action: Callable[[], None],
                 chosen: Callable[[], bool] = lambda: False,
                 enabled: Callable[[], bool] = lambda: True):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.chosen = chosen        # drawn in green when this returns True
        self.enabled = enabled      # drawn grey and ignored when this returns False

    def click(self, point) -> bool:
        """Run the action if the point is on the button. True if it was used."""
        if self.rect.collidepoint(point) and self.enabled():
            self.action()
            return True
        return False

    def draw(self, surface, mouse) -> None:
        fill, ink = theme.BUTTON, theme.TEXT
        if not self.enabled():
            ink = theme.LINE
        elif self.chosen():
            fill, ink = theme.BUTTON_CHOSEN, theme.BUTTON_CHOSEN_TEXT
        elif self.rect.collidepoint(mouse):
            fill = theme.BUTTON_HOVER
        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        theme.write(surface, self.label, self.rect.center, 17, ink, bold=True, centre=True)
