"""Analyse the Chaturanga Lab self-play results.

Usage (from the repo root):  python3 scripts/analyze.py
Reads results/selfplay_baseline.csv and results/selfplay_odds.csv, writes
results/baseline_summary.csv, results/elephant_value.csv, results/ashtapada_reachability.csv
and prints the statistical tests quoted in the README.
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
ORDER = ["alfil", "silver", "dabbaba"]


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def summarise(d):
    n = len(d)
    dec = (d.result != 0).sum()
    lo, hi = wilson(dec, n)
    return pd.Series({
        "games": n,
        "white_win_%": 100 * (d.result == 1).mean(),
        "black_win_%": 100 * (d.result == -1).mean(),
        "draw_%": 100 * (d.result == 0).mean(),
        "decisive_%": 100 * dec / n,
        "decisive_95CI": f"{100 * lo:.0f}-{100 * hi:.0f}",
        "white_score_%": 100 * ((d.result == 1).sum() + 0.5 * (d.result == 0).sum()) / n,
        "avg_plies": d.plies.mean(),
        "elephant_move_share_%": 100 * d.ele_moves.sum() / d.plies.sum(),
        "elephant_captures_per_game": d.ele_caps.mean(),
        "captures_per_game": d.caps.mean(),
        "elephant_capture_share_%": 100 * d.ele_caps.sum() / d.caps.sum(),
    })


def effect(base, w_less, b_less):
    """Drop in the handicapped side's expected result (win=1, draw=0, loss=-1), averaged over both colours."""
    return ((base.mean() - w_less.mean()) + (b_less.mean() - base.mean())) / 2


def ashtapada():
    moves = {
        "alfil": {"w": [(2, 2), (2, -2), (-2, 2), (-2, -2)], "b": [(2, 2), (2, -2), (-2, 2), (-2, -2)]},
        "dabbaba": {"w": [(2, 0), (-2, 0), (0, 2), (0, -2)], "b": [(2, 0), (-2, 0), (0, 2), (0, -2)]},
        "silver": {"w": [(0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1)], "b": [(0, -1), (1, -1), (-1, -1), (1, 1), (-1, 1)]},
    }
    starts = {"w": [(2, 0), (5, 0)], "b": [(2, 7), (5, 7)]}  # c1 f1 / c8 f8

    def reach(s, ds):
        seen, todo = {s}, [s]
        while todo:
            f, r = todo.pop()
            for df, dr in ds:
                t = (f + df, r + dr)
                if 0 <= t[0] < 8 and 0 <= t[1] < 8 and t not in seen:
                    seen.add(t)
                    todo.append(t)
        return seen

    name = lambda sq: "abcdefgh"[sq[0]] + str(sq[1] + 1)
    marks = {(f, r) for f in (0, 3, 4, 7) for r in (0, 3, 4, 7)}  # assumed: corners of each 4x4 quarter
    rows = []
    for h, ms in moves.items():
        allr = set()
        for side in "wb":
            for s in starts[side]:
                allr |= reach(s, ms[side])
        hit = sorted(marks & allr)
        rows.append(dict(hypothesis=h, squares_reachable_by_any_gaja=len(allr), marked_squares=len(marks),
                         marked_reachable=len(hit), examples=" ".join(name(x) for x in hit[:6])))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    games = pd.read_csv(os.path.join(RES, "selfplay_baseline.csv"))
    odds = pd.read_csv(os.path.join(RES, "selfplay_odds.csv"))

    summary = games.groupby("hyp").apply(summarise).loc[ORDER]
    summary.to_csv(os.path.join(RES, "baseline_summary.csv"))
    print(summary.T.to_string())
    chi2, p, dof, _ = chi2_contingency(pd.crosstab(games.hyp, games.result))
    print(f"\nwin/draw/loss vs hypothesis: chi2={chi2:.2f} dof={dof} p={p:.3f}")
    for col, f in [("elephant move share", lambda d: d.ele_moves / d.plies),
                   ("elephant captures", lambda d: d.ele_caps), ("game length", lambda d: d.plies)]:
        print(f"{col}: Kruskal-Wallis p={kruskal(*[f(d) for _, d in games.groupby('hyp')]).pvalue:.2g}")

    rng = np.random.default_rng(42)
    conds = ["no_W_elephant", "no_B_elephant", "no_W_pawn", "no_B_pawn"]
    rows = []
    for h in ORDER:
        B = games[games.hyp == h].result.values
        o = {c: odds[(odds.hyp == h) & (odds.cond == c)].result.values for c in conds}
        e = effect(B, o["no_W_elephant"], o["no_B_elephant"])
        pw = effect(B, o["no_W_pawn"], o["no_B_pawn"])
        s = lambda a: rng.choice(a, len(a))
        bs = [effect(s(B), s(o["no_W_elephant"]), s(o["no_B_elephant"])) for _ in range(5000)]
        rows.append(dict(hypothesis=h, elephant_effect=e,
                         elephant_effect_95CI=f"{np.percentile(bs, 2.5):.2f} to {np.percentile(bs, 97.5):.2f}",
                         pawn_effect=pw))
    val = pd.DataFrame(rows)
    pooled_pawn = val.pawn_effect.mean()
    val["elephant_in_pawns"] = val.elephant_effect / pooled_pawn
    val.to_csv(os.path.join(RES, "elephant_value.csv"), index=False)
    print("\n" + val.round(2).to_string(index=False))

    ash = ashtapada()
    ash.to_csv(os.path.join(RES, "ashtapada_reachability.csv"), index=False)
    print("\n" + ash.to_string(index=False))
