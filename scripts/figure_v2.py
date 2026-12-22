"""Draw docs/figure1.png from results/v2_summary.json (run analyze_v2.py first)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "results", "v2_summary.json")))
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "axes.titlelocation": "left", "legend.frameon": False,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False})
NAVY, PALE, RED, GREY = "#1C2A5E", "#7A86B8", "#B3261E", "#6B6B6B"
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.5), gridspec_kw=dict(wspace=0.42, width_ratios=[1, 1.05]))

pairs = [("silver", "alfil"), ("silver", "dabbaba"), ("dabbaba", "alfil")]
style = {"neutral": ("o", NAVY, "Both valued the same"), "v1": ("s", PALE, "First-listed valued higher"),
         "reversed": ("^", RED, "First-listed valued lower")}
for i, (x, y) in enumerate(pairs):
    for off, v in zip((-.22, 0, .22), style):
        h = next(q for q in S["head_to_head"] if (q["x"], q["y"], q["values"]) == (x, y, v))
        m, c, lab = style[v]
        a.errorbar(100 * h["score"], i + off, xerr=[[100 * (h["score"] - h["lo"])], [100 * (h["hi"] - h["score"])]],
                   fmt=m, color=c, ms=5, lw=1.3, label=lab if i == 0 else None)
a.plot([50, 50], [2.6, -.45], color=GREY, lw=.8, ls=(0, (4, 3)))
a.set_yticks(range(3), [f"{x.capitalize()} v\n{y}" for x, y in pairs])
a.set_ylim(2.6, -1.35)
a.set_xlim(43, 90)
a.set_xlabel("Score of the first-listed army (%)")
a.set_title("The silver wins at every value setting")
a.legend(loc="upper left", handletextpad=.4, labelspacing=.25)

pieces = {"mantri": ("o", GREY, "Counsellor (mantri)"), "elephant": ("D", RED, "Elephant"), "horse": ("^", NAVY, "Horse")}
for i, k in enumerate(["alfil", "dabbaba_corner", "silver"]):
    for off, (p, (m, c, lab)) in zip((-.22, 0, .22), pieces.items()):
        q = next(z for z in S["piece_values"] if z["game"] == k and z["piece"] == p)
        b.errorbar(i + off, q["effect"], yerr=[[q["effect"] - q["lo"]], [q["hi"] - q["effect"]]], fmt=m, color=c, ms=5, lw=1.3,
                   label=lab if i == 0 else None)
b.set_xticks(range(3), ["Alfil", "Dabbaba\n(corner)", "Silver"])
b.set_xlim(-.5, 2.5)
b.set_ylim(0, 1.05)
b.set_xlabel("Elephant used by both armies")
b.set_ylabel("Drop in result when the piece is missing")
b.set_title("Only the silver elephant nears the horse")
b.legend(loc="upper left", handletextpad=.4, labelspacing=.25)
for ax, letter, dx in ((a, "a", -.3), (b, "b", -.18)):
    ax.text(dx, 1.03, letter, transform=ax.transAxes, fontsize=10, fontweight="bold")
fig.savefig(os.path.join(ROOT, "docs", "figure1.png"), dpi=300, bbox_inches="tight")
