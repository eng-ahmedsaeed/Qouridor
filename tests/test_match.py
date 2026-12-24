import json

import pytest

from quoridor.engine.match import Match, Settings
from quoridor.engine.rules import IllegalMove
from quoridor.engine.storage import BadSaveFile, load_match, save_match


def start(*names, **settings):
    match = Match(Settings(**settings))
    for name in names:
        match.play(match.position.board.parse(name))
    return match


def names(match):
    return [match.position.board.name_of(m) for m in match.moves]


def test_undo_redo_human_vs_human():
    m = start("e2", "e8", "a2h")
    assert m.position.walls_left == (9, 10)
    assert m.undo() and m.position.walls_left == (10, 10) and m.position.walls() == []
    assert m.undo() and m.undo() and not m.undo()
    assert names(m) == []
    assert m.redo() and m.redo() and m.redo() and not m.redo()
    assert names(m) == ["e2", "e8", "a2h"]


def test_new_move_clears_redo():
    m = start("e2", "e8")
    m.undo()
    m.play(m.position.board.parse("d9"))
    assert not m.redo() and names(m) == ["e2", "d9"]


def test_undo_against_computer_returns_to_human_turn():
    m = start("e2", "e8", "e3", "e7", level="easy")
    assert m.undo() and m.position.turn == 0 and names(m) == ["e2", "e8"]
    assert m.redo() and names(m) == ["e2", "e8", "e3", "e7"]
    assert m.undo() and m.undo() and not m.undo()


def test_undo_while_computer_is_thinking():
    m = start("e2", "e8", "e3", level="hard")
    assert m.computer_to_move
    assert m.undo() and names(m) == ["e2", "e8"]


def test_undo_and_redo_of_a_human_win():
    m = start("e2", "a9v", "e3", "a7v", "e4", "e8", "f4", "e7", level="easy", size=9)
    for name in ("f5", "e6", "f6", "e5", "f7", "e4", "f8", "e3", "f9"):
        m.play(m.position.board.parse(name))
    assert m.position.winner == 0 and not m.computer_to_move
    assert m.undo() and m.position.winner is None and m.position.turn == 0
    assert m.redo() and m.position.winner == 0


def test_illegal_move_changes_nothing():
    m = start("e2")
    before = m.position
    with pytest.raises(IllegalMove):
        m.play(m.position.board.parse("e5"))
    assert m.position is before and names(m) == ["e2"]


def test_reset():
    m = start("a2h", size=7, walls=5)
    m.reset()
    assert m.position.walls_left == (5, 5) and names(m) == [] and not m.undo()


@pytest.mark.parametrize("bad", [dict(size=8), dict(size=True), dict(size=9.0), dict(walls=-1),
                                 dict(walls=21), dict(walls="3"), dict(level="expert")])
def test_bad_settings(bad):
    with pytest.raises(ValueError):
        Settings(**bad)


def test_save_and_load(tmp_path):
    m = start("d2", "a2h", "d3", size=7, walls=3, level="medium")
    m.undo()
    save_match(m, tmp_path / "new folder" / "game.json")
    copy = load_match(tmp_path / "new folder" / "game.json")
    assert copy.settings == m.settings and copy.moves == m.moves
    assert copy.position.pawns == m.position.pawns
    assert copy.position.walls_left == m.position.walls_left


GOOD = {"format": "quoridor-match-1", "size": 9, "walls": 10, "level": None, "moves": ["e2"]}


@pytest.mark.parametrize("change", [
    {"format": "other"}, {"size": 4}, {"size": None}, {"walls": 99}, {"level": "x"}, {"level": []},
    {"moves": ["e5"]}, {"moves": ["zz"]}, {"moves": [""]}, {"moves": [5]}, {"moves": 7},
    {"moves": ["i9h"]}, {"moves": ["e2", "e2h", "e2h"]}, {"moves": ["e\u00b2"]},
])
def test_damaged_files_are_refused(tmp_path, change):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(GOOD | change), encoding="utf-8")
    with pytest.raises(BadSaveFile):
        load_match(path)


def test_not_json_missing_and_binary(tmp_path):
    (tmp_path / "a.json").write_text("{oops")
    (tmp_path / "b.json").write_bytes(b"\xff\xfe\x00\x99")
    (tmp_path / "c.json").write_text("[]")
    for name in ("a.json", "b.json", "c.json", "missing.json"):
        with pytest.raises(BadSaveFile):
            load_match(tmp_path / name)
