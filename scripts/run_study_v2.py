"""Run the version 2 experiments described in PROTOCOL_V2.md.

Usage (from the repo root):
    gcc -O3 -march=native -o engine/chat engine/chaturanga.c -lm
    python3 scripts/run_study_v2.py              # all 7,400 games, about 1 hour on 2 cores
    python3 scripts/run_study_v2.py --quick      # 1 game per chunk, to check your setup (separate file)

    python3 scripts/run_study_v2.py --blocks=F   # only blocks starting with F, to results/v2_games_F.csv

Writes results/v2_games.csv. Seeds are fixed, so the file is reproduced exactly.
"""
import csv
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "engine", "chat")
NODES, RANDOM_PLIES, NEUTRAL = 20000, 4, 180
ELE = {"alfil": 0, "silver": 1, "dabbaba": 2}
V1 = {"alfil": 130, "silver": 250, "dabbaba": 140}
SETUPS = {"alfil": ("alfil", 0), "silver": ("silver", 0), "dabbaba_cf": ("dabbaba", 0), "dabbaba_corner": ("dabbaba", 1)}
COLS = ["result", "reason", "plies", "ele_moves", "ele_caps", "caps", "ele_lost_w", "ele_lost_b", "mat",
        "ele_moves_w", "ele_caps_w"]
META = ["block", "white", "black", "corner", "adli", "values", "evw", "evb", "removed", "seed", "game"]


def sq(name):
    return (int(name[1]) - 1) * 8 + "abcdefgh".index(name[0])


def build():
    """One dict per cell of the design; 'n' is the number of games."""
    cells = []

    def add(block, w, b, n, corner=0, adli=0, values="neutral", evw=NEUTRAL, evb=NEUTRAL, removed=""):
        cells.append(dict(block=block, white=w, black=b, n=n, corner=corner, adli=adli, values=values,
                          evw=evw, evb=evb, removed=removed))

    for ele, corner in SETUPS.values():
        add("A_baseline", ele, ele, 200, corner)
        for s in (["a1", "h1", "a8", "h8"] if corner else ["c1", "f1", "c8", "f8"]):
            add("B_no_elephant", ele, ele, 100, corner, removed=s)
        for s in ["d2", "e2", "d7", "e7"]:
            add("C_no_pawn", ele, ele, 75, corner, removed=s)
    # (lower-ranked in version 1, higher-ranked in version 1)
    for lo, hi in [("alfil", "silver"), ("alfil", "dabbaba"), ("dabbaba", "silver")]:
        for values, ev in [("neutral", {lo: NEUTRAL, hi: NEUTRAL}), ("v1", V1), ("reversed", {lo: 250, hi: 130})]:
            for w, b in [(lo, hi), (hi, lo)]:
                add("D_head_to_head", w, b, 100, values=values, evw=ev[w], evb=ev[b])
    add("E_al_adli", "dabbaba", "dabbaba", 200, corner=1, adli=1)
    # Block F was added while A-E were running, before any result was seen (see PROTOCOL_V2.md)
    for key in ["alfil", "silver", "dabbaba_corner"]:
        ele, corner = SETUPS[key]
        for s in ["d1", "e8"]:
            add("F_no_mantri", ele, ele, 150, corner, removed=s)
        for s in ["b1", "g1", "b8", "g8"]:
            add("F_no_horse", ele, ele, 75, corner, removed=s)
    return cells


def run_chunk(job):
    c, seed, n = job
    cmd = [BIN, "play", ELE[c["white"]], n, seed, 64, NODES, RANDOM_PLIES, sq(c["removed"]) if c["removed"] else "-",
           f"black={ELE[c['black']]}", f"evw={c['evw']}", f"evb={c['evb']}", f"corner={c['corner']}", f"adli={c['adli']}"]
    out = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, check=True).stdout
    rows = []
    for g, line in enumerate(out.strip().splitlines()):
        rows.append({**{k: c[k] for k in META if k in c}, "seed": seed, "game": g, **dict(zip(COLS, line.split()))})
    assert len(rows) == n
    return rows


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    jobs = []
    only = next((a.split("=")[1] for a in sys.argv if a.startswith("--blocks=")), "")
    for i, c in enumerate(build()):
        if not c["block"].startswith(only):
            continue
        for k in range(c["n"] // 25):
            jobs.append((c, 200000 + 100 * i + k, 1 if quick else 25))
    t0, rows, done = time.time(), [], 0
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for f in as_completed([ex.submit(run_chunk, j) for j in jobs]):
            rows += f.result()
            done += 1
            if done % 16 == 0:
                print(f"{done}/{len(jobs)} chunks, {time.time() - t0:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["seed"], r["game"]))
    path = os.path.join(ROOT, "results", "v2_quick_check.csv" if quick else f"v2_games_{only}.csv" if only else "v2_games.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, META + COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "games written to", path, f"in {time.time() - t0:.0f} s")
