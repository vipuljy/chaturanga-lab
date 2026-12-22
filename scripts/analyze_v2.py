"""Analyse the version 2 games (see PROTOCOL_V2.md).

Usage (from the repo root):  python3 scripts/analyze_v2.py
Reads results/v2_games.csv and prints every number quoted in the README and the paper.
Writes results/v2_summary.json, v2_head_to_head.csv, v2_piece_values.csv, v2_baseline.csv, v2_reach.csv.
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal, norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
SETUPS = {"alfil": ("alfil", 0), "silver": ("silver", 0), "dabbaba_cf": ("dabbaba", 0), "dabbaba_corner": ("dabbaba", 1)}
PAIRS = [("silver", "alfil"), ("dabbaba", "alfil"), ("silver", "dabbaba")]
BOOT = 10000
rng = np.random.default_rng(20261222)


def ci(x):
    return np.percentile(x, 2.5), np.percentile(x, 97.5)


def boot_mean(a):
    """Bootstrap distribution of the mean of a +1/0/-1 sample (multinomial draws)."""
    a = np.asarray(a)
    k = np.array([(a == v).sum() for v in (1, 0, -1)])
    d = rng.multinomial(len(a), k / len(a), BOOT)
    return (d[:, 0] - d[:, 2]) / len(a)


def effect(d):
    """Half the gap in White's mean result between 'Black lacks it' and 'White lacks it'. Returns value, bootstrap, n.
    Squares are averaged within a colour with equal weight (all cells of a block have equal size)."""
    white = d.removed.str[1].astype(int) <= 2
    e = (d.result[~white].mean() - d.result[white].mean()) / 2
    return e, (boot_mean(d.result[~white]) - boot_mean(d.result[white])) / 2, len(d)


def reach_table():
    step = {"alfil": [(2, 2), (2, -2), (-2, 2), (-2, -2)], "dabbaba": [(2, 0), (-2, 0), (0, 2), (0, -2)],
            "silver": [(0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1)]}
    marks = {(f, r) for f in (0, 3, 4, 7) for r in (0, 3, 4, 7)}   # Murray 1913, p. 41
    rows = []
    for key, (ele, corner) in SETUPS.items():
        files = (0, 7) if corner else (2, 5)
        sets = {}
        for colour, sign, rank in (("w", 1, 0), ("b", -1, 7)):
            for f0 in files:
                seen, todo = {(f0, rank)}, [(f0, rank)]
                while todo:
                    f, r = todo.pop()
                    for df, dr in step[ele]:
                        t = (f + df, r + dr * sign)
                        if 0 <= t[0] < 8 and 0 <= t[1] < 8 and t not in seen:
                            seen.add(t)
                            todo.append(t)
                sets[colour + str(f0)] = seen
        allsq = set().union(*sets.values())
        meet = any(sets[a] & sets[b] for a in sets for b in sets if a[0] == "w" and b[0] == "b")
        rows.append(dict(game=key, squares_per_elephant=len(next(iter(sets.values()))), squares_any=len(allsq),
                         marked_reached=len(allsq & marks), enemy_elephants_can_meet=meet))
    return pd.DataFrame(rows)


def main():
    g = pd.read_csv(os.path.join(RES, "v2_games.csv"), keep_default_na=False)
    out = {"games": int(len(g))}
    print("games per block:\n", g.block.value_counts().sort_index().to_string())
    sel = lambda block, key: g[(g.block == block) & (g.white == SETUPS[key][0]) & (g.corner == SETUPS[key][1])]

    # 1. Head to head -------------------------------------------------------------
    rows = []
    d = g[g.block == "D_head_to_head"]
    for x, y in PAIRS:
        for v in ["neutral", "v1", "reversed"]:
            q = d[(d["values"] == v) & (((d.white == x) & (d.black == y)) | ((d.white == y) & (d.black == x)))]
            s = np.where(q.white == x, q.result, -q.result)
            pts = (s + 1) / 2
            m, se = pts.mean(), pts.std(ddof=1) / np.sqrt(len(pts))
            rows.append(dict(x=x, y=y, values=v, n=len(q), wins=int((s == 1).sum()), draws=int((s == 0).sum()),
                             losses=int((s == -1).sum()), score=m, lo=m - 1.96 * se, hi=m + 1.96 * se,
                             p=2 * norm.sf(abs(m - 0.5) / se), elo=400 * np.log10(m / (1 - m)) if 0 < m < 1 else np.nan))
    h = pd.DataFrame(rows)
    prim = h[h["values"] == "neutral"].sort_values("p")
    run = 0
    for i, (ix, r) in enumerate(prim.iterrows()):
        run = max(run, min(1, r.p * (len(prim) - i)))
        h.loc[ix, "p_holm"] = run
    h.to_csv(os.path.join(RES, "v2_head_to_head.csv"), index=False)
    print("\nHEAD TO HEAD (score of x against y)\n", h.round(4).to_string(index=False))
    out["head_to_head"] = h.to_dict("records")

    # 2. Piece values -------------------------------------------------------------
    pawn_e, pawn_b, pawn_n = effect(g[g.block == "C_no_pawn"])
    print(f"\npawn effect, pooled: {pawn_e:.3f}, 95% CI {ci(pawn_b)[0]:.3f} to {ci(pawn_b)[1]:.3f}, n={pawn_n}")
    rows, boots = [], {}
    for block, piece in [("B_no_elephant", "elephant"), ("F_no_mantri", "mantri"), ("F_no_horse", "horse")]:
        for key in SETUPS:
            q = sel(block, key)
            if not len(q):
                continue
            e, b, n = effect(q)
            boots[key, piece] = (e, b)
            lo, hi = ci(b)
            plo, phi = ci(b / pawn_b)
            rows.append(dict(game=key, piece=piece, n=n, effect=e, lo=lo, hi=hi, pawns=e / pawn_e, pawns_lo=plo, pawns_hi=phi))
    v = pd.DataFrame(rows)
    v.to_csv(os.path.join(RES, "v2_piece_values.csv"), index=False)
    print("\nPIECE VALUES\n", v.round(3).to_string(index=False))
    out["pawn_effect"] = dict(effect=pawn_e, lo=ci(pawn_b)[0], hi=ci(pawn_b)[1], n=pawn_n)
    out["piece_values"] = v.to_dict("records")

    comps = []
    def compare(name, a, b):
        diff, bd = a[0] - b[0], a[1] - b[1]
        lo, hi = ci(bd)
        comps.append(dict(comparison=name, difference=diff, lo=lo, hi=hi))
    for a, b in [("silver", "alfil"), ("dabbaba_cf", "alfil"), ("dabbaba_corner", "alfil"), ("silver", "dabbaba_corner"),
                 ("dabbaba_corner", "dabbaba_cf")]:
        compare(f"elephant: {a} - {b}", boots[a, "elephant"], boots[b, "elephant"])
    if ("silver", "mantri") in boots:
        for key in ["alfil", "silver", "dabbaba_corner"]:
            for piece in ["mantri", "horse"]:
                compare(f"{key} game: elephant - {piece}", boots[key, "elephant"], boots[key, piece])
    c = pd.DataFrame(comps)
    print("\nDIFFERENCES IN EFFECT\n", c.round(3).to_string(index=False))
    out["differences"] = c.to_dict("records")

    # 3. Baseline games -----------------------------------------------------------
    a = g[g.block.isin(["A_baseline", "E_al_adli"])].copy()
    a["key"] = np.where(a.adli == 1, "al_adli_full", np.where(a.white == "dabbaba", np.where(a.corner == 1, "dabbaba_corner", "dabbaba_cf"), a.white))
    b = a.groupby("key").apply(lambda q: pd.Series(dict(
        n=len(q), white_win=100 * (q.result == 1).mean(), draw=100 * (q.result == 0).mean(), black_win=100 * (q.result == -1).mean(),
        plies=q.plies.mean(), ele_move_share=100 * q.ele_moves.sum() / q.plies.sum(), ele_caps=q.ele_caps.mean(),
        bare_king=100 * (q.reason == "bare_king").mean(), checkmate=100 * (q.reason == "checkmate").mean(),
        stalemate=100 * (q.reason == "stalemate").mean())), include_groups=False)
    b.to_csv(os.path.join(RES, "v2_baseline.csv"))
    print("\nBASELINE\n", b.round(1).T.to_string())
    out["baseline"] = b.reset_index().to_dict("records")
    base = a[a.adli == 0]
    ct = pd.crosstab(base.key, base.result)
    out["tests"] = dict(
        outcome_chi2_p=chi2_contingency(ct)[1],
        length_kw_p=kruskal(*[q.plies for _, q in base.groupby("key")]).pvalue,
        ele_caps_kw_p=kruskal(*[q.ele_caps for _, q in base.groupby("key")]).pvalue,
        adli_vs_corner_chi2_p=chi2_contingency(pd.crosstab(a[a.corner == 1].key, a[a.corner == 1].result))[1])
    print("\ntests:", {k: float(f"{x:.3g}") for k, x in out["tests"].items()})

    # 4. Exact board geometry -------------------------------------------------------
    t = reach_table()
    t.to_csv(os.path.join(RES, "v2_reach.csv"), index=False)
    print("\nREACH\n", t.to_string(index=False))
    out["reach"] = t.to_dict("records")
    with open(os.path.join(RES, "v2_summary.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=float)


if __name__ == "__main__":
    main()
