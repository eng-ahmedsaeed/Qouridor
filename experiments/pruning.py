"""Nodes searched per move with and without alpha-beta, at the same depth.

    python -m experiments.pruning
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from experiments.arena import random_opening
from quoridor.agents.search import Search

POSITIONS = 30
DEPTHS = (2, 3, 4)
METHODS = {
    "minimax": dict(prune=False, order=False),
    "alpha-beta": dict(prune=True, order=False),
    "alpha-beta + ordering": dict(prune=True, order=True),
}
WORKERS = 8
RESULTS = Path(__file__).parent / "results" / "pruning.json"


def measure(seed: int) -> dict:
    """Search one position with every method; the value must not depend on the method."""
    # 4 to 13 random plies, so early and middle positions are both included.
    position = random_opening(seed, plies=4 + seed % 10)
    row = {"seed": seed}
    for depth in DEPTHS:
        values = set()
        for name, switches in METHODS.items():
            search = Search(**switches)
            values.add(search.best_moves(position, depth)[1])
            row[f"{name}/{depth}"] = search.nodes
        assert len(values) == 1, "pruning changed the result"
    return row


def main() -> None:
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(measure, range(POSITIONS)))
    averages = {f"{m}/{d}": mean(r[f"{m}/{d}"] for r in rows) for d in DEPTHS for m in METHODS}
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps({"positions": POSITIONS, "averages": averages, "rows": rows},
                                  indent=1))
    for key, value in averages.items():
        print(f"{key:28} {value:10.1f}")


if __name__ == "__main__":
    main()
