"""Colours, sizes and fonts."""

import pygame

WINDOW = (1000, 720)
BOARD_AREA = pygame.Rect(30, 40, 640, 640)
PANEL_AREA = pygame.Rect(700, 40, 270, 640)
GAP_RATIO = 0.24            # gap between squares, as a part of the square size

BACKGROUND = (244, 239, 230)
BOARD = (122, 84, 56)
SQUARE = (224, 196, 158)
SQUARE_HOVER = (238, 217, 186)
GOAL_ROW = (205, 190, 168)
TARGET = (76, 140, 74)
WALL = (250, 244, 226)
WALL_GOOD = (120, 200, 110)
WALL_BAD = (214, 66, 56)
PAWNS = ((250, 250, 250), (38, 38, 42))
PAWN_EDGE = (60, 45, 32)
CARD = (255, 252, 246)
CARD_ACTIVE = (76, 140, 74)
LINE = (200, 188, 170)
TEXT = (48, 38, 30)
TEXT_SOFT = (122, 108, 94)
ERROR = (184, 44, 36)
BUTTON = (226, 214, 196)
BUTTON_HOVER = (212, 197, 174)
BUTTON_CHOSEN = (76, 140, 74)
BUTTON_CHOSEN_TEXT = (255, 255, 255)

_fonts: dict[tuple[int, bool], pygame.font.Font] = {}


def font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load each font once."""
    if (size, bold) not in _fonts:
        _fonts[size, bold] = pygame.font.SysFont("arial", size, bold=bold)
    return _fonts[size, bold]


def write(surface, text, position, size=18, colour=TEXT, bold=False, centre=False) -> pygame.Rect:
    """Draw one line of text. `position` is its top-left corner, or its centre."""
    image = font(size, bold).render(text, True, colour)
    rect = image.get_rect(center=position) if centre else image.get_rect(topleft=position)
    surface.blit(image, rect)
    return rect


def write_wrapped(surface, text, rect, size=17, colour=TEXT, bold=False) -> None:
    """Draw text inside a rectangle, starting a new line when one is full."""
    line, y = "", rect.top
    for word in text.split() + [""]:
        longer = f"{line} {word}".strip()
        if word and font(size, bold).size(longer)[0] <= rect.width:
            line = longer
            continue
        write(surface, line, (rect.left, y), size, colour, bold)
        y += font(size, bold).get_linesize()
        line = word
