"""fig_a02b: confidence of the 200 Session 5 zone decisions made by the model deployed on the tablet,
as a raincloud plot (density + box + every zone as a dot), in a ggplot2 theme_minimal look."""
import json, os
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open("/home/claude/poster/data/results.json"))["deployed_s5"]
plt.rcParams.update({"font.family": "FreeSans", "font.size": 13, "pdf.fonttype": 42})
INK, SOFT, GRID = "#222222", "#555555", "#E5E5E5"
GROUPS = [("Named right", np.array(R["conf_correct"]) * 100, "#1B9E77"),
          ("Named wrong", np.array(R["conf_wrong"]) * 100, "#D95F02")]
CUT = 80

fig, ax = plt.subplots(figsize=(10, 5.6))
ax.axvspan(25, CUT, color="#FFF3EA", zorder=0)
ax.text(26.5, 1.55, "below 80%: the AI is less sure", fontsize=11.5, color="#B5651D", va="top", style="italic")
ax.axvline(CUT, color="#333333", ls=(0, (4, 3)), lw=1.2, zorder=1)
rng = np.random.default_rng(3)
xs = np.linspace(25, 100, 600)
for y, (name, v, col) in enumerate(GROUPS):
    # density (reflected at 100% so it does not spill past the maximum)
    k = gaussian_kde(np.concatenate([v, 200 - v]), bw_method=0.25)
    d = k(xs); d = d / d.max() * 0.42
    ax.fill_between(xs, y + 0.08, y + 0.08 + d, color=col, alpha=0.35, lw=0, zorder=2)
    ax.plot(xs, y + 0.08 + d, color=col, lw=1.6, zorder=3)
    # box
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    ax.add_patch(plt.Rectangle((q1, y - 0.04), q3 - q1, 0.08, fc="white", ec=col, lw=1.6, zorder=4))
    ax.plot([med, med], [y - 0.04, y + 0.04], color=col, lw=2.6, zorder=5)
    lo, hi = max(v.min(), q1 - 1.5 * (q3 - q1)), min(v.max(), q3 + 1.5 * (q3 - q1))
    ax.plot([lo, q1], [y, y], color=col, lw=1.4, zorder=4); ax.plot([q3, hi], [y, y], color=col, lw=1.4, zorder=4)
    # every zone
    jy = y - 0.12 - rng.uniform(0, 0.26, len(v))
    ax.scatter(v, jy, s=26, color=col, alpha=0.75, edgecolor="white", lw=0.5, zorder=3)
    below = int((v < CUT).sum())
    ax.text(101.5, y + 0.02, f"{below} of {len(v)}\nbelow 80%", fontsize=12.5, color=col, fontweight="bold", va="center")

ax.set_yticks([0, 1]); ax.set_yticklabels([g[0] for g in GROUPS], fontsize=13.5, color=INK)
ax.set_xlim(25, 112); ax.set_ylim(-0.48, 1.58)
ax.set_xticks(range(30, 101, 10)); ax.set_xlabel("AI confidence in its top category (%)", fontsize=13, color=INK, labelpad=8)
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0, colors=SOFT, labelsize=11.5)
ax.tick_params(axis="y", colors=INK, labelsize=13.5)
fig.text(0.02, 0.965, "Mistakes came with lower confidence", fontsize=18, fontweight="bold", color=INK, va="top")
fig.text(0.02, 0.9, "All 200 zone decisions in the unseen Session 5, by the model on the tablet.\n"
         "Shape = how decisions are spread; box = middle half; dots = single zones.", fontsize=11.5, color=SOFT, va="top")
fig.subplots_adjust(left=0.14, right=0.97, top=0.79, bottom=0.13)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, "analysis", f"fig_a02b_confidence.{ext}"), dpi=300, facecolor="white")
print({g[0]: (len(g[1]), int((g[1] < CUT).sum()), round(float(np.median(g[1])), 1)) for g in GROUPS})
