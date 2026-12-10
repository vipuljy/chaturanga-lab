"""Run the Chaturanga Lab self-play experiments with the C engine.

Usage (from the repo root):
    gcc -O2 -o engine/chat engine/chaturanga.c -lm
    python3 scripts/run_selfplay.py            # baseline + material-odds games, ~15 min on 2 cores

Writes results/selfplay_baseline.csv and results/selfplay_odds.csv.
Seeds match the published run, so the CSVs are reproduced exactly.
"""
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "engine", "chat")
HYP = {0: "alfil", 1: "silver", 2: "dabbaba"}
COLS = ["result", "reason", "plies", "ele_moves", "ele_caps", "caps", "ele_lost_w", "ele_lost_b", "mat"]
NODES_PER_MOVE = 20000
RANDOM_OPENING_PLIES = 4
WORKERS = os.cpu_count() or 2


def run_chunk(args):
    """Play n games for one hypothesis/condition. remove = comma list of squares to empty at setup, or '-'."""
    ele, seed, n, remove, cond = args
    out = subprocess.run(
        [BIN, "play", str(ele), str(n), str(seed), "64", str(NODES_PER_MOVE), str(RANDOM_OPENING_PLIES), remove],
        capture_output=True, text=True, check=True,
    ).stdout
    rows = []
    for line in out.strip().splitlines():
        v = line.split()
        r = dict(zip(COLS, [int(v[0]), v[1]] + [int(x) for x in v[2:]]))
        r.update(hyp=HYP[ele], cond=cond, seed=seed)
        rows.append(r)
    return rows


def run(jobs):
    with ThreadPoolExecutor(WORKERS) as ex:
        return pd.DataFrame([r for chunk in ex.map(run_chunk, jobs) for r in chunk])


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    # 1) Baseline: 200 games per hypothesis (8 chunks x 25)
    base_jobs = [(e, 1000 + 10 * e * 100 + k, 25, "-", "baseline") for e in HYP for k in range(8)]
    base = run(base_jobs)
    base.to_csv(os.path.join(ROOT, "results", "selfplay_baseline.csv"), index=False)
    print(len(base), "baseline games")

    # 2) Material odds: remove White's c1 elephant (2), Black's c8 elephant (58),
    #    White's d2 pawn (11) or Black's d7 pawn (51); 60 games each
    conds = {"no_W_elephant": "2", "no_B_elephant": "58", "no_W_pawn": "11", "no_B_pawn": "51"}
    odds_jobs = [(e, 5000 + 1000 * e + 100 * ci + k, 20, sq, c)
                 for e in HYP for ci, (c, sq) in enumerate(conds.items()) for k in range(3)]
    odds = run(odds_jobs)
    odds.to_csv(os.path.join(ROOT, "results", "selfplay_odds.csv"), index=False)
    print(len(odds), "odds games")
