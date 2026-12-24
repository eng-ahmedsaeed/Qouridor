"""Compares sets of evaluation weights by playing them against a base set.

    python -m experiments.tune_weights 1      (or 2, the second round)

Every set plays the base set from the same random openings, once from each
side, with alpha-beta at a fixed depth so that the result can be repeated.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.arena import play_game, random_opening
from quoridor.agents.evaluation import Weights
from quoridor.agents.players import Player
from quoridor.agents.search import Search

FIRST_GUESS = Weights(path=10, walls=4, exits=1, race=40)
BETTER = FIRST_GUESS._replace(walls=12)       # the clear winner of round 1
# round number: (base set, {label: set that plays against the base})
ROUNDS = {
    1: (FIRST_GUESS, {
        "base": FIRST_GUESS,
        "walls 0": FIRST_GUESS._replace(walls=0),
        "walls 2": FIRST_GUESS._replace(walls=2),
        "walls 7": FIRST_GUESS._replace(walls=7),
        "walls 12": FIRST_GUESS._replace(walls=12),
        "exits 0": FIRST_GUESS._replace(exits=0),
        "exits 3": FIRST_GUESS._replace(exits=3),
        "exits 6": FIRST_GUESS._replace(exits=6),
        "race 0": FIRST_GUESS._replace(race=0),
        "race 100": FIRST_GUESS._replace(race=100),
    }),
    2: (BETTER, {
        "walls 9": BETTER._replace(walls=9),
        "walls 15": BETTER._replace(walls=15),
        "walls 20": BETTER._replace(walls=20),
        "walls 30": BETTER._replace(walls=30),
        "exits 3": BETTER._replace(exits=3),
        "race 0": BETTER._replace(race=0),
    }),
}
OPENINGS = 50
DEPTH = 3
WORKERS = 8
RESULTS = Path(__file__).parent / "results"


class FixedDepthPlayer(Player):
    def __init__(self, weights: Weights):
        super().__init__()
        self.weights = weights

    def _decide(self, position, started):
        return Search(self.weights).best_moves(position, DEPTH)[0][0]


def score_of(job: tuple[int, str, int]) -> tuple[str, float]:
    """Points (win 1, draw 0.5) of a trial set in the two games of one opening."""
    round_number, name, seed = job
    base_weights, trials = ROUNDS[round_number]
    start = random_opening(seed)
    points = 0.0
    for side in (0, 1):
        trial, base = FixedDepthPlayer(trials[name]), FixedDepthPlayer(base_weights)
        players = (trial, base) if side == 0 else (base, trial)
        winner = play_game(players, start)["winner"]
        points += 0.5 if winner is None else float(winner == side)
    return name, points


def main() -> None:
    round_number = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    base, trials = ROUNDS[round_number]
    jobs = [(round_number, name, seed) for name in trials for seed in range(OPENINGS)]
    totals = dict.fromkeys(trials, 0.0)
    with ProcessPoolExecutor(WORKERS) as pool:
        for name, points in pool.map(score_of, jobs, chunksize=5):
            totals[name] += points
    games = 2 * OPENINGS
    for name, points in totals.items():
        print(f"{name:10} {trials[name]}  {points}/{games}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"weights_round{round_number}.json").write_text(json.dumps(
        {"games": games, "depth": DEPTH, "base": base._asdict(),
         "trials": {name: {"weights": trials[name]._asdict(), "points": points}
                    for name, points in totals.items()}}, indent=2))


if __name__ == "__main__":
    main()
