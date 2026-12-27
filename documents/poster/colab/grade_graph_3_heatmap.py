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

# ---------- 3. Graph 3: heatmap ----------
# Rows = grade (split by prior study), columns = test part. Colour and number = mean score (%).
# Shows at a glance which part each group found hardest. n = students in the row.
import matplotlib.colors as mcolors
rows, labels = [], []
for g in GRADES:
    for s in ["Not studied", "Studied before"]:
        sub = d[(d.grade == g) & (d.studied == s)]
        if len(sub):
            rows.append([sub[c].mean() for c, _ in MEASURES]); labels.append((g, s, len(sub)))
M = np.array(rows)
cmap = mcolors.LinearSegmentedColormap.from_list("r", ["#F7FBFF", "#9ECAE1", "#2171B5", "#08306B"])   # like scale_fill_distiller("Blues")
fig, ax = plt.subplots(figsize=(8.5, 0.55 * len(rows) + 1.8))
im = ax.imshow(M, cmap=cmap, vmin=0, vmax=100, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        ax.text(j, i, f"{M[i, j]:.0f}%", ha="center", va="center", fontsize=10.5, color="white" if M[i, j] > 60 else INK)
ax.set_xticks(range(len(MEASURES))); ax.set_xticklabels([n.replace(" questions", "\nquestions") for _, n in MEASURES])
ax.set_yticks(range(len(rows))); ax.set_yticklabels([f"{g}  {s.lower()}  (n={n})" for g, s, n in labels])
ax.xaxis.tick_top(); ax.grid(False)
for i in range(1, len(rows)):
    if labels[i][0] != labels[i - 1][0]:
        ax.axhline(i - 0.5, color="white", lw=4)                         # gap between grades
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03); cb.set_label("mean score (%)"); cb.outline.set_visible(False)
fig.suptitle("Where each group did well and struggled", x=0.01, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig)
fig.savefig("grade_heatmap.png", dpi=300, facecolor="white"); plt.show()
