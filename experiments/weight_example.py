"""Finds positions where one changed weight changes the chosen move.

    python -m experiments.weight_example
"""

import json
from pathlib import Path

from experiments.arena import random_opening
from quoridor.agents.evaluation import DEFAULT_WEIGHTS
from quoridor.agents.search import Search
from quoridor.engine.board import PAWN, Move

DEPTH = 3
POSITIONS = 40
CHANGED = {"walls 0": DEFAULT_WEIGHTS._replace(walls=0),
           "walls 30": DEFAULT_WEIGHTS._replace(walls=30)}
RESULTS = Path(__file__).parent / "results" / "weight_example.json"


def main() -> None:
    examples = []
    for seed in range(POSITIONS):
        # Seed 0 is the plain start position; the others are random openings.
        position = random_opening(seed, plies=0 if seed == 0 else 6)
        names = {}
        for label, weights in {"default": DEFAULT_WEIGHTS, **CHANGED}.items():
            moves, value = Search(weights, prune=False).best_moves(position, DEPTH)
            names[label] = ([position.board.name_of(m) for m in moves], value)
        base = set(names["default"][0])
        for label in CHANGED:
            if base.isdisjoint(names[label][0]):    # no tie can explain the difference
                examples.append({
                    "seed": seed, "turn": position.turn, "changed": label,
                    "default_moves": names["default"], "changed_moves": names[label],
                    "pawns": [position.board.name_of(Move(PAWN, s)) for s in position.pawns],
                    "walls": [position.board.name_of(w) for w in position.walls()],
                    "walls_left": position.walls_left,
                    "distances": [position.distance(0), position.distance(1)],
                })
    print(f"{len(examples)} decisions changed in {2 * POSITIONS} comparisons")
    for example in examples[:6]:
        print(example)
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(examples, indent=1))


if __name__ == "__main__":
    main()
