"""Drives the real window code with mouse and key events, without a visible window."""

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

from quoridor.engine.board import Move
from quoridor.engine.match import Match, Settings
from quoridor.engine.position import Position
from quoridor.gui import files
from quoridor.gui.app import App
from quoridor.gui.board_view import BoardView
from quoridor.engine.board import board_of_size


@pytest.fixture
def app():
    return App()


def click(app, point):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point))
    app.step()


def press(app, key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    app.step()


def button(app, label):
    return next(b for b in app.screen.buttons if b.label.startswith(label)).rect.center


def spot(app, name):
    view, move = app.screen.view, app.screen.match.position.board.parse(name)
    return view.square_rect(move.square).center if move.kind == "P" else view.wall_rect(move).center


def play(app, *names):
    for name in names:
        click(app, spot(app, name))


def wait_for_computer(app, limit=5.0):
    end = time.perf_counter() + limit
    app.step()
    while app.screen.match.computer_to_move:
        assert time.perf_counter() < end, "the computer did not move"
        app.step()
        time.sleep(0.02)


@pytest.mark.parametrize("size", [5, 7, 9, 11])
def test_every_square_and_wall_can_be_pointed_at(app, size):
    board = board_of_size(size)
    view = BoardView(board)
    for square in range(size * size):
        assert view.move_at(view.square_rect(square).center) == Move("P", square)
    for wall in board.all_walls:
        row, col = divmod(wall.square, size)
        x, y = view.wall_rect(wall).center
        # The exact centre is the crossing of two gaps, so point a little to the side.
        shift = view.gap
        point = (x + shift, y) if wall.kind == "H" else (x, y + shift)
        assert view.move_at(point) == wall
    assert view.move_at((5, 5)) is None


def test_human_vs_human_with_errors_undo_and_reset(app):
    click(app, button(app, "Human vs Human"))
    click(app, button(app, "Start"))
    screen = app.screen
    assert screen.status() == "White's turn"
    play(app, "e2")
    assert screen.status() == "Black's turn"
    play(app, "e5")
    assert screen.notice.startswith("Invalid move") and screen.notice_is_error
    x, y = spot(app, "a2h")
    click(app, (x + screen.view.gap, y))
    assert screen.match.position.walls_left == (10, 9)
    click(app, (x + screen.view.gap, y))
    assert "overlaps" in screen.notice
    press(app, pygame.K_u)
    assert screen.match.position.walls_left == (10, 10)
    click(app, button(app, "Redo"))
    assert screen.match.position.walls_left == (10, 9)
    click(app, button(app, "Reset"))
    assert screen.match.moves == [] and screen.status() == "White's turn"
    press(app, pygame.K_ESCAPE)
    assert app.screen is app.menu


def test_winner_message(app):
    app.show_game(Match(Settings(size=5, walls=0)))
    play(app, "c2", "b5", "c3", "a5", "c4", "b5", "c5")
    assert app.screen.status() == "White wins!"
    play(app, "a1")
    assert "over" in app.screen.notice


@pytest.mark.parametrize("level", ["easy", "medium", "hard"])
def test_human_vs_computer(app, level):
    click(app, button(app, "Human vs Computer"))
    click(app, button(app, level.capitalize()))
    click(app, button(app, "Start"))
    play(app, "e2")
    assert app.screen.status() == "The computer is thinking..."
    play(app, "e3")
    assert "Wait" in app.screen.notice
    wait_for_computer(app)
    assert len(app.screen.match.moves) == 2 and app.screen.status() == "Your turn"


def test_undo_and_reset_while_thinking_drop_the_old_answer(app):
    app.show_game(Match(Settings(level="hard")))
    play(app, "e2")
    press(app, pygame.K_u)
    assert app.screen.match.moves == []
    play(app, "d1")
    press(app, pygame.K_r)
    end = time.perf_counter() + 2.2
    while time.perf_counter() < end:
        app.step()
        time.sleep(0.02)
    assert app.screen.match.moves == []


def test_menu_board_size_and_walls(app):
    click(app, button(app, "Human vs Human"))
    click(app, button(app, "7 x 7"))
    for _ in range(30):
        click(app, button(app, "-"))
    assert app.menu.walls == 0
    for _ in range(30):
        click(app, button(app, "+"))
    assert app.menu.walls == 20
    click(app, button(app, "Start"))
    position = app.screen.match.position
    assert position.board.size == 7 and position.walls_left == (20, 20)


def test_save_and_load_through_the_window(app, tmp_path, monkeypatch):
    path = tmp_path / "game.json"
    monkeypatch.setattr(files, "ask_save_path", lambda: str(path))
    monkeypatch.setattr(files, "ask_open_path", lambda: str(path))
    app.show_game(Match(Settings()))
    play(app, "e2", "e8")
    press(app, pygame.K_s)
    press(app, pygame.K_r)
    press(app, pygame.K_l)
    assert len(app.screen.match.moves) == 2 and app.screen.notice == "Game loaded."
    path.write_text("broken")
    current = app.screen
    press(app, pygame.K_l)
    assert app.screen is current and current.notice_is_error
    app.show_menu()
    click(app, button(app, "Load"))
    assert app.screen is app.menu and app.menu.message


def test_cancelled_file_windows_do_nothing(app, monkeypatch):
    monkeypatch.setattr(files, "ask_save_path", lambda: "")
    monkeypatch.setattr(files, "ask_open_path", lambda: "")
    app.show_game(Match(Settings()))
    screen = app.screen
    press(app, pygame.K_s)
    press(app, pygame.K_l)
    assert app.screen is screen and screen.notice == ""


def test_quit(app):
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    app.step()
    assert not app.running
