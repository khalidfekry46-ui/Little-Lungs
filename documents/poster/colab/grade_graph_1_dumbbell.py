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

# ---------- 3. Graph 1: dumbbell chart ----------
# One row per grade. Two dots: students who had studied the respiratory system before and those who had not.
# The line between them = how much prior study helped in that grade. Dot size = number of students.
fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), sharey=True)
for ax, (col, name) in zip(axes, MEASURES):
    for y, g in enumerate(GRADES):
        pts = {}
        for s in ["Not studied", "Studied before"]:
            v = d[(d.grade == g) & (d.studied == s)][col]
            if len(v): pts[s] = (v.mean(), len(v))
        if len(pts) == 2:
            ax.plot([pts["Not studied"][0], pts["Studied before"][0]], [y, y], color="#BDBDBD", lw=3, zorder=1)
        for s, (m, n) in pts.items():
            ax.scatter(m, y, s=60 + 35 * n, color=COL[s], edgecolor="white", lw=1.2, zorder=2)
        ns = [f"{pts[s][1]}" if s in pts else "0" for s in ["Not studied", "Studied before"]]
        ax.text(107, y, ns[0], color=COL["Not studied"], fontsize=9, va="center", ha="left", fontweight="bold")
        ax.text(113, y, ns[1], color=COL["Studied before"], fontsize=9, va="center", ha="left", fontweight="bold")
    ax.text(110, len(GRADES) - 0.45, "n", ha="center", fontsize=9, color=SOFT)
    ax.set_title(name, fontsize=12, color=INK, loc="left", fontweight="bold")
    ax.set_xlim(0, 118); ax.set_xticks(range(0, 101, 20)); ax.set_xlabel("mean score (%)")
    ax.set_yticks(range(len(GRADES))); ax.set_yticklabels(GRADES)
    ax.set_ylim(-0.6, len(GRADES) - 0.3)
for s, c in COL.items():
    axes[0].scatter([], [], s=90, color=c, label=s)
fig.legend(loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(0.99, 1.0))
fig.suptitle("Scores by grade and prior study", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig)
fig.savefig("grade_dumbbell.png", dpi=300, facecolor="white"); plt.show()
