# ---------- 1. Load the data (Google Colab) ----------
# Run this cell, then choose the Excel file when the upload button appears.
# Later, for real data, upload a file with the same columns (sheet "Synthetic_41_Students" or change SHEET below).
import numpy as np, pandas as pd, matplotlib.pyplot as plt
try:
    from google.colab import files
    up = files.upload()
    FILE = list(up.keys())[0]
except ImportError:                      # not in Colab: put the file name here
    FILE = "Little_Lungs_Synthetic_Demo_41.xlsx"
SHEET = "Synthetic_41_Students"
DEMO = True                              # set to False when the data are real students

d = pd.read_excel(FILE, sheet_name=SHEET, header=1)          # row 1 is a title, row 2 holds the column names
d["anatomy_pct"] = d["anatomy_score_out_of_5"] / 5 * 100
d["reading_pct"] = d["reading_correct_out_of_10"] / 10 * 100
d["graph_pct"] = d["graph_correct_out_of_3"] / 3 * 100
d["studied"] = d["prior_study_self_report"].str.strip().str.lower().map({"yes": "Studied before", "no": "Not studied"})
GRADES = [g for g in ["G8", "G9", "G10", "G11", "G12"] if g in set(d["grade"])]
MEASURES = [("anatomy_pct", "Anatomy assembly"), ("reading_pct", "Reading questions"), ("graph_pct", "Heart-rate graph questions")]

# ---------- 2. R-style look (like ggplot2 theme_minimal) ----------
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False, "axes.grid": True, "grid.color": "#E5E5E5",
                     "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
                     "xtick.color": "#555555", "ytick.color": "#555555", "axes.labelcolor": "#222222"})
COL = {"Not studied": "#D95F02", "Studied before": "#1B9E77"}   # RColorBrewer "Dark2"
INK, SOFT = "#222222", "#555555"
def stamp(fig):
    if DEMO:
        fig.text(0.99, 0.01, "SYNTHETIC DEMO DATA - not real students", ha="right", fontsize=9, color="#B22222", style="italic")

# ---------- 3. Graph 2: every student + mean with 95% confidence interval ----------
# Each dot is one student. The black point and bar = the group mean and its 95% confidence interval.
# Grades on the x-axis; within each grade, "not studied" on the left and "studied before" on the right.
from scipy import stats
rng = np.random.default_rng(1)
fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), sharey=True)
for ax, (col, name) in zip(axes, MEASURES):
    for x, g in enumerate(GRADES):
        for k, s in enumerate(["Not studied", "Studied before"]):
            v = d[(d.grade == g) & (d.studied == s)][col].dropna().values
            if not len(v): continue
            xc = x + (-0.18 if k == 0 else 0.18)
            ax.scatter(xc + rng.uniform(-0.07, 0.07, len(v)), v + rng.uniform(-1.2, 1.2, len(v)),
                       s=28, color=COL[s], alpha=0.75, edgecolor="white", lw=0.5, zorder=2)
            m = v.mean()
            if len(v) >= 3:                                   # a CI from 1-2 students means nothing, so only the mean is drawn
                h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
                lo, hi = max(0, m - h), min(100, m + h)
                ax.errorbar(xc + 0.13, m, yerr=[[m - lo], [hi - m]], fmt="o", color=INK, ms=5, capsize=3, lw=1.3, zorder=3)
            else:
                ax.plot(xc + 0.13, m, "o", color=INK, ms=5, zorder=3)
    ax.set_title(name, fontsize=12, color=INK, loc="left", fontweight="bold")
    ax.set_xticks(range(len(GRADES))); ax.set_xticklabels(GRADES)
    ax.set_ylim(-8, 108); ax.grid(axis="x", visible=False)
axes[0].set_ylabel("score (%)")
for s, c in COL.items():
    axes[0].scatter([], [], s=40, color=c, label=s)
axes[0].errorbar([], [], yerr=[], fmt="o", color=INK, label="mean and 95% CI (groups of 3 or more)")
fig.legend(loc="upper right", ncol=3, frameon=False, bbox_to_anchor=(0.99, 1.0))
fig.suptitle("Every student's score by grade", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig)
fig.savefig("grade_dots_ci.png", dpi=300, facecolor="white"); plt.show()
