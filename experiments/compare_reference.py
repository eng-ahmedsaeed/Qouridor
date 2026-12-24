"""Checks the rules against another implementation on the same positions.

    python -m experiments.compare_reference <folder with the other project's src>

The other project is imported unchanged. For each random position the script
compares legal pawn moves, legal walls and both distances. All must be equal.
"""

import contextlib
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from quoridor.engine.rules import legal_walls, pawn_targets
from tests.helpers import adjacent_position, random_position

POSITIONS = 1000
WORKERS = 8
RESULTS = Path(__file__).parent / "results" / "reference.json"


def compare(job: tuple[str, int]) -> dict:
    source, seed = job
    if source not in sys.path:
        sys.path.insert(0, source)
        sys.dont_write_bytecode = True
    from ai.pathfinding import a_star_distance, bfs_distance
    from game.board import Board as OtherBoard
    from game.player import Player as OtherPlayer
    from game.wall import Wall

    # Half of the positions have the pawns side by side, to test the jump rules.
    p = (adjacent_position(seed) if seed % 2 else None) or random_position(seed)
    other = OtherBoard()
    for wall in p.walls():
        other.add_wall(Wall(wall.kind, *divmod(wall.square, 9)))
    pawns = [OtherPlayer(i, *divmod(p.pawns[i], 9), p.walls_left[i]) for i in (0, 1)]

    mine_moves = {divmod(s, 9) for s in pawn_targets(p)}
    other_moves = set(other.get_valid_moves(pawns[p.turn], pawns[1 - p.turn]))
    mine_walls = {(w.kind, *divmod(w.square, 9)) for w in legal_walls(p)}
    with contextlib.redirect_stdout(io.StringIO()):     # the other project prints a lot
        other_walls = {
            (kind, r, c) for kind in "HV" for r in range(9) for c in range(9)
            if p.walls_left[p.turn] and
            other.is_wall_placement_valid(Wall(kind, r, c), pawns)[0]
        }
    jump = abs(p.pawns[0] - p.pawns[1]) in (1, 9)
    return {
        "moves": mine_moves == other_moves,
        "walls": mine_walls == other_walls,
        "distances": all(p.distance(i) == bfs_distance(other, pawns[i])
                         == a_star_distance(other, pawns[i]) for i in (0, 1)),
        "pawns_adjacent": jump,
        "wall_answers": 162 if p.walls_left[p.turn] else 0,
    }


def main() -> None:
    source = str(Path(sys.argv[1]).resolve())
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(compare, [(source, s) for s in range(POSITIONS)], chunksize=10))
    total = {key: sum(row[key] for row in rows) for key in rows[0]}
    total["positions"] = len(rows)
    print(total)
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(total, indent=2))


if __name__ == "__main__":
    main()
