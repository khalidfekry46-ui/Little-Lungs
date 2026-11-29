"""Recommendations figure (R/ggplot style) from real Session 5 results in results.json."""
import json, os, sys
import numpy as np
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
from methods_figs import INK, MID, GREY92, GREY85, HUE, title

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "results.json")))

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

NAMES = {"empty": "Empty zone", "right_lung": "Right lung", "left_lung": "Left lung", "heart": "Heart",
         "trachea": "Trachea", "diaphragm": "Diaphragm", "flipped": "Flipped piece", "upside_down": "Upside-down piece",
         "partial": "Partly outside zone", "hand": "Hand in view"}

def gg(ax):
    ax.set_facecolor(GREY92); ax.grid(color="white", lw=1); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=3, colors=MID, labelcolor="#333333")

def strip(fig, rect, text):
    s = fig.add_axes(rect); s.set_xlim(0, 1); s.set_ylim(0, 1); s.axis("off")
    s.add_patch(plt.Rectangle((0, 0), 1, 1, fc=GREY85, ec="none"))
    s.text(0.5, 0.5, text, ha="center", va="center", fontsize=10.5, color=INK)

fig = plt.figure(figsize=(12, 5.6))
title(fig, "Where the image classifier needs more work",
      "Held-out test, Session 5: 200 zone images (40 photos) never used for training. MobileNetV2 model.")

# A: recall per category
rec = d["s5_recall"]
rows = sorted(rec.items(), key=lambda kv: kv[1][0] / kv[1][1])
A = [0.16, 0.18, 0.38, 0.60]
strip(fig, [A[0], A[1] + A[3], A[2], 0.06], "A  Share recognised correctly, by category")
ax = fig.add_axes(A); gg(ax)
for i, (c, (k, n)) in enumerate(rows):
    lo, hi = wilson(k, n); p = k / n
    weak = p < 0.9
    ax.plot([lo * 100, hi * 100], [i, i], color=MID, lw=1)
    ax.plot(p * 100, i, "o", ms=6.5, mfc=HUE["red"] if weak else "#7F7F7F", mec="white", mew=0.8)
    ax.text(101.5, i, f"{k}/{n}", va="center", fontsize=8.5, color=MID)
ax.axvline(90, color=INK, lw=0.8, ls=(0, (4, 2)))
ax.text(89, len(rows) - 0.45, "90% target", ha="right", fontsize=8.5, color=MID)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([NAMES[c] for c, _ in rows], fontsize=9.5)
ax.set_xlim(0, 108); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_ylim(-0.6, len(rows) - 0.2)
ax.set_xlabel("recognised correctly (%), with 95% confidence interval", fontsize=9.5)

# B: learning curve
L = d["learning"]
B = [0.64, 0.18, 0.34, 0.60]
strip(fig, [B[0], B[1] + B[3], B[2], 0.06], "B  Accuracy kept rising as photo sessions were added")
bx = fig.add_axes(B); gg(bx)
x = [r["sessions"] for r in L]; ex = [r["mnet_exact"] * 100 for r in L]; cw = [r["mnet_cw"] * 100 for r in L]
bx.plot(x, cw, "-", color=HUE["blue"], lw=1); bx.plot(x, cw, "o", ms=6.5, mfc=HUE["blue"], mec="white", mew=0.8)
bx.plot(x, ex, "-", color=HUE["red"], lw=1); bx.plot(x, ex, "s", ms=6, mfc=HUE["red"], mec="white", mew=0.8)
for xi, a, b in zip(x, ex, cw):
    bx.text(xi, a - 2.3, f"{a:.1f}", ha="center", va="top", fontsize=8, color=MID)
    bx.text(xi, b + 1.2, f"{b:.1f}", ha="center", va="bottom", fontsize=8, color=MID)
bx.set_xticks(x); bx.set_xticklabels([f"{s}\n({r['pictures']:,})" for s, r in zip(x, L)], fontsize=8.5)
bx.set_xlim(0.6, 4.4); bx.set_ylim(70, 103)
bx.set_xlabel("training sessions used (training images incl. extra ones)", fontsize=9.5)
bx.set_ylabel("Session 5 accuracy (%)", fontsize=9.5)
lg = [plt.Line2D([], [], color=HUE["blue"], marker="o", mec="white", label="correct vs wrong"),
      plt.Line2D([], [], color=HUE["red"], marker="s", mec="white", label="exact category")]
bx.legend(handles=lg, loc="lower right", frameon=False, fontsize=8.5)

fig.text(0.02, 0.012, "Red dots: categories below 90%. Partly-outside pieces (n = 5) and hands (n = 19) were the weakest and rarest; "
         "the curve had not levelled off after 4 sessions.", fontsize=8.5, color=MID)
out = os.path.join(HERE, "recommendations")
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, f"fig_r01_classifier_gaps.{ext}"), dpi=300, facecolor="white")
print("saved")
