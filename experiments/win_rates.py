"""Win rates and search depth.

    python -m experiments.win_rates

Each pair plays 50 games: 25 random openings, each played once from both sides.
Hard uses its real time limit of 2 seconds. This takes several minutes.
"""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from experiments.arena import play_game, random_opening
from quoridor.agents.players import EasyPlayer, HardPlayer, MediumPlayer, RandomPlayer

MAKERS = {"Random": RandomPlayer, "Easy": EasyPlayer, "Medium": MediumPlayer, "Hard": HardPlayer}
# Easy is the greedy player, so "Hard against Easy" is also the greedy target.
PAIRS = [("Medium", "Easy"), ("Hard", "Random"), ("Hard", "Easy"), ("Hard", "Medium")]
OPENINGS = 25
WORKERS = 8         # half of the 16 processor threads, so games do not slow each other much
RESULTS = Path(__file__).parent / "results" / "win_rates.json"


def one_game(job: tuple[str, str, int, int]) -> dict:
    """`side` is the side (0 moves first) of the first named player."""
    first, second, seed, side = job
    names = (first, second) if side == 0 else (second, first)
    rng = random.Random(f"{first}-{second}-{seed}-{side}")
    players = tuple(MAKERS[name](rng=rng) for name in names)
    game = play_game(players, random_opening(seed))
    row = {"pair": f"{first} vs {second}", "seed": seed, "side": side, "plies": game["plies"],
           "winner": None if game["winner"] is None else names[game["winner"]]}
    if "Hard" in names:
        thoughts = game["thoughts"][names.index("Hard")]
        row["hard_depths"] = [t.depth for t in thoughts]
        row["hard_nodes"] = [t.nodes for t in thoughts]
        row["hard_seconds"] = [round(t.seconds, 4) for t in thoughts]
    return row


def main() -> None:
    jobs = [(a, b, seed, side) for a, b in PAIRS for seed in range(OPENINGS) for side in (0, 1)]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(one_game, jobs))
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(rows, indent=1))
    for a, b in PAIRS:
        games = [r for r in rows if r["pair"] == f"{a} vs {b}"]
        wins = [sum(r["winner"] == name for r in games) for name in (a, b)]
        print(f"{a} vs {b}: {wins[0]}-{wins[1]}, draws {len(games) - sum(wins)}, "
              f"average length {mean(r['plies'] for r in games):.1f}")
    depths = [d for r in rows for d in r.get("hard_depths", [])]
    seconds = [s for r in rows for s in r.get("hard_seconds", [])]
    print(f"Hard: {len(depths)} moves, average depth {mean(depths):.2f}, "
          f"longest move {max(seconds):.3f} s")


if __name__ == "__main__":
    main()
