"""Save a match to a JSON file and load it again.

The file stores the settings and the list of moves, not the board. Loading
plays the moves again through the rules, so a damaged or edited file with an
illegal move is refused.
"""

import json
from pathlib import Path

from quoridor.engine.match import Match, Settings

FORMAT = "quoridor-match-1"


class BadSaveFile(ValueError):
    """The file is not a valid saved match."""


def save_match(match: Match, path: str | Path) -> None:
    board = match.position.board
    data = {
        "format": FORMAT,
        "size": match.settings.size,
        "walls": match.settings.walls,
        "level": match.settings.level,
        "moves": [board.name_of(move) for move in match.moves],
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_match(path: str | Path) -> Match:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data["format"] != FORMAT:
            raise ValueError("unknown file format")
        match = Match(Settings(data["size"], data["walls"], data["level"]))
        for name in data["moves"]:
            match.play(match.position.board.parse(name))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise BadSaveFile(f"cannot load this file: {error}") from error
    return match
