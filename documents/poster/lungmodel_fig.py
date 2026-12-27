"""fig_b02: (A) the bell-jar balloon lung model, out-breath vs in-breath; (B) black-and-white sketch of the belt sensor:
the cord pulls the slider when the belly expands, and one rubber band pulls it back."""
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Ellipse, Rectangle, FancyBboxPatch, FancyArrowPatch, PathPatch
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "FreeSans", "font.size": 13, "pdf.fonttype": 42})
INK, SOFT = "#222222", "#555555"
GLASS, GLASS_EDGE = "#EAF3FB", "#7FA7C9"
LUNG, LUNG_EDGE = "#F08AA2", "#C2385A"
SHEET = "#E7A24A"
AIR = "#2F6FDB"

fig = plt.figure(figsize=(13, 12.5))
fig.text(0.03, 0.975, "From the balloon model to the belt", fontsize=20, fontweight="bold", color=INK, va="top")

# ================= A: bell-jar model =================
ax = fig.add_axes([0.03, 0.47, 0.94, 0.46]); ax.set_xlim(0, 13); ax.set_ylim(-1.6, 6.6); ax.axis("off"); ax.set_aspect("equal")
ax.text(0, 6.45, "A", fontsize=18, fontweight="bold", color=INK, va="top")


def jar(cx, inhale):
    # bottle: neck, shoulders, body; open at the bottom where the rubber sheet is
    W, top, neck = 1.45, 3.7, 0.38
    body = [(cx - W, 0.55), (cx - W, top), (cx - neck, top + 0.75), (cx - neck, 4.95), (cx + neck, 4.95), (cx + neck, top + 0.75),
            (cx + W, top), (cx + W, 0.55)]
    ax.add_patch(Polygon(body, closed=False, fc=GLASS, ec=GLASS_EDGE, lw=2.4, joinstyle="round", zorder=1))
    ax.add_patch(Rectangle((cx - W, 0.55), 2 * W, 0.12, fc=GLASS, ec="none", zorder=1))
    # stopper
    ax.add_patch(FancyBboxPatch((cx - neck - 0.06, 4.55), 2 * neck + 0.12, 0.55, boxstyle="round,pad=0,rounding_size=0.06", fc="#3B3B3B", ec="none", zorder=4))
    # tube and Y split
    tc = "#8C8C8C"
    ax.plot([cx, cx], [5.75, 3.55], color=tc, lw=5, solid_capstyle="butt", zorder=3)
    for s in (-1, 1):
        ax.plot([cx, cx + s * 0.62], [3.58, 3.05], color=tc, lw=4.2, solid_capstyle="round", zorder=3)
    # balloons
    w, h = (1.0, 1.55) if inhale else (0.52, 0.95)
    for s in (-1, 1):
        bx = cx + s * 0.66
        ax.add_patch(Ellipse((bx, 3.05 - h / 2 + 0.05), w, h, fc=LUNG, ec=LUNG_EDGE, lw=2, zorder=2))
        ax.add_patch(Ellipse((bx - s * w * 0.18, 3.05 - h * 0.32), w * 0.22, h * 0.28, fc="white", ec="none", alpha=0.45, zorder=2))
    # rubber sheet (diaphragm)
    xs = np.linspace(cx - W, cx + W, 80)
    if inhale:
        ys = 0.55 - 1.0 * (1 - ((xs - cx) / W) ** 2)
        ax.plot([cx, cx], [ys.min(), ys.min() - 0.35], color="#7A4A10", lw=3, zorder=5)
        ax.add_patch(Ellipse((cx, ys.min() - 0.42), 0.26, 0.18, fc="#7A4A10", ec="none", zorder=5))
    else:
        ys = 0.55 + 0.75 * (1 - ((xs - cx) / W) ** 2)
    ax.fill_between(xs, ys, 0.55, color=SHEET, alpha=0.35, lw=0, zorder=1)
    ax.plot(xs, ys, color=SHEET, lw=4.5, solid_capstyle="round", zorder=5)
    # movement and air arrows
    if inhale:
        ax.add_artist(FancyArrowPatch((cx + 0.9, -0.05), (cx + 0.9, -1.05), arrowstyle="-|>", mutation_scale=24, lw=3, color=SHEET))
        ax.add_artist(FancyArrowPatch((cx, 6.55), (cx, 5.85), arrowstyle="-|>", mutation_scale=22, lw=3, color=AIR))
        ax.text(cx + 0.25, 6.3, "air in", color=AIR, fontsize=13, fontweight="bold", va="center")
    else:
        ax.add_artist(FancyArrowPatch((cx, -0.75), (cx, 0.25), arrowstyle="-|>", mutation_scale=24, lw=3, color=SHEET))
        ax.add_artist(FancyArrowPatch((cx, 5.85), (cx, 6.55), arrowstyle="-|>", mutation_scale=22, lw=3, color=AIR))
        ax.text(cx + 0.25, 6.3, "air out", color=AIR, fontsize=13, fontweight="bold", va="center")


jar(2.3, inhale=False)
jar(7.0, inhale=True)
ax.text(2.3, -1.45, "Breathing out: sheet pushed up,\nspace shrinks, balloons empty", ha="center", va="center", fontsize=12.5, color=INK)
ax.text(7.0, -1.45, "Breathing in: sheet pulled down,\nspace grows, pressure drops, balloons fill", ha="center", va="center", fontsize=12.5, color=INK)
# labels on the in-breath jar (model part = body part)
for (x, y), (tx, ty), text, col in [((7.0, 5.4), (9.45, 5.45), "Tube = windpipe", "#6B6B6B"),
                                    ((7.95, 2.6), (9.45, 3.55), "Balloon = lung", LUNG_EDGE),
                                    ((8.45, 1.6), (9.45, 2.05), "Bottle = chest cavity", GLASS_EDGE),
                                    ((8.0, 0.1), (9.45, 0.45), "Rubber sheet = diaphragm", "#B9771F")]:
    ax.plot([x, tx - 0.1], [y, ty], color="#9AA3B5", lw=1.1, zorder=6)
    ax.text(tx, ty, text, fontsize=14, color=col, fontweight="bold", va="center")

# ================= B: belt sensor, black and white =================
bx = fig.add_axes([0.03, 0.04, 0.94, 0.38]); bx.set_xlim(-0.8, 13); bx.set_ylim(-2.6, 3.4); bx.axis("off"); bx.set_aspect("equal")
bx.text(-0.8, 3.3, "B", fontsize=18, fontweight="bold", color=INK, va="top")
K = "#1A1A1A"
# board and track
bx.add_patch(FancyBboxPatch((1.2, -0.45), 7.6, 0.9, boxstyle="round,pad=0,rounding_size=0.12", fc="#6E6E6E", ec=K, lw=1.6, zorder=1))
bx.add_patch(Rectangle((1.9, -0.07), 6.2, 0.14, fc=K, ec=K, zorder=2))
for x in (1.45, 8.55):
    bx.add_patch(plt.Circle((x, 0), 0.09, fc="white", ec=K, lw=1, zorder=2))
# pins and wires (unlabelled)
# 3-pin header on the board's lower edge near the left end, wires going down
bx.add_patch(Rectangle((1.75, -0.62), 0.62, 0.17, fc="#2B2B2B", ec=K, lw=0.8, zorder=2))
for i, px in enumerate((1.86, 2.06, 2.26)):
    bx.add_patch(Rectangle((px - 0.035, -0.75), 0.07, 0.14, fc="#BDBDBD", ec=K, lw=0.6, zorder=2))
    bx.plot([px, px, px - 0.25 + 0.1 * i], [-0.75, -1.0, -1.3], color=["#4D4D4D", "#8C8C8C", "#BDBDBD"][i], lw=2.4, zorder=1)
# first strap end, fixed to the left end of the board (the belt goes round the belly to the second end on the right)
bx.add_patch(Rectangle((-0.6, -0.3), 1.95, 0.6, fc="#4D4D4D", ec=K, lw=1.2, zorder=0))
# slider knob
KX = 4.6
bx.add_patch(FancyBboxPatch((KX - 0.38, -0.15), 0.76, 1.15, boxstyle="round,pad=0,rounding_size=0.1", fc="#D9D9D9", ec=K, lw=1.8, zorder=4))
for gx in (-0.18, 0, 0.18):
    bx.plot([KX + gx, KX + gx], [0.08, 0.85], color="#8C8C8C", lw=1.2, zorder=5)
# cord: knob to the strap on the right
bx.plot([KX + 0.38, 10.6], [0.55, 0.55], color=K, lw=2, zorder=3)
bx.add_patch(Rectangle((10.6, 0.25), 2.0, 0.6, fc="#4D4D4D", ec=K, lw=1.2, zorder=2))   # strap end (not labelled)
bx.plot([10.6, 10.6], [0.25, 0.85], color=K, lw=2.5, zorder=3)
# rubber band: a loop from the slider to the left end of the board, in line with the cord, wrapped round the board's end
ORANGE = "#E07B24"
ax_y = 0.55
band = Path([(KX - 0.38, ax_y + 0.07), (1.2, ax_y + 0.07), (1.05, ax_y + 0.07), (1.05, ax_y - 0.1), (1.05, -0.32), (1.05, -0.5), (1.2, -0.5),
             (1.2, -0.36), (1.12, -0.36), (1.12, ax_y - 0.07), (1.2, ax_y - 0.07), (KX - 0.38, ax_y - 0.07)],
            [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CURVE3, Path.CURVE3,
             Path.MOVETO, Path.LINETO, Path.LINETO, Path.LINETO, Path.LINETO])
bx.add_patch(PathPatch(band, fc="none", ec=ORANGE, lw=3.4, capstyle="round", joinstyle="round", zorder=3))
# motion arrows
bx.add_artist(FancyArrowPatch((6.0, 1.45), (8.4, 1.45), arrowstyle="-|>", mutation_scale=20, lw=2.2, color=K))
bx.text(7.2, 1.75, "belly expands: cord pulls the slider", ha="center", fontsize=12.5, color=INK)
bx.add_artist(FancyArrowPatch((3.9, 1.45), (1.6, 1.45), arrowstyle="-|>", mutation_scale=20, lw=2.2, color=ORANGE))
bx.text(2.75, 1.75, "breath out: band pulls it back", ha="center", fontsize=12.5, color=ORANGE)
# labels
for (x, y), (tx, ty), text in [((KX, -0.2), (6.9, -1.55), "Slider"), ((9.6, 0.55), (9.6, -1.0), "Cord"),
                               ((3.0, ax_y - 0.07), (3.6, -1.55), "Rubber band (resets the slider)")]:
    bx.plot([x, tx], [y, ty + 0.22], color="#9AA3B5", lw=1.1, zorder=6)
    bx.text(tx, ty, text, fontsize=14, fontweight="bold", color=INK, ha="center", va="top")
bx.text(6.5, -2.45, "The slider's position along its track becomes a voltage the Arduino reads 50 times a second.",
        ha="center", fontsize=12, color=SOFT)

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, "analysis", f"fig_b02_lung_model_belt.{ext}"), dpi=300, facecolor="white")
print("ok")
