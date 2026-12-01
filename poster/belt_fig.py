"""fig_b01: diaphragmatic breathing (diagram, adapted) beside the abdomen belt's real signal, with cued belly and chest breaths.
Usage: python3 poster/belt_fig.py <belt-raw-*.csv> [diagram.png] [cue order, e.g. BCCBCBBCBCBC]
The cue order is the 'Asked for' column of the belt page's result (B = belly, C = chest)."""
import sys, csv, os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = sys.argv[1]
DIAG = sys.argv[2] if len(sys.argv) > 2 else None
CUES = (sys.argv[3] if len(sys.argv) > 3 else "BCCBCBBCBCBC").upper()
READY, IN_S, OUT_S, SHARE = 1.5, 3.0, 3.0, 0.4
PER = READY + IN_S + OUT_S
SHOW = 6                                    # breaths shown (the first 6 of the 12)
plt.rcParams.update({"font.family": "FreeSans", "font.size": 13, "pdf.fonttype": 42})
INK, SOFT = "#222222", "#555555"
BELLY, CHEST = "#1B9E77", "#D95F02"

rows = list(csv.DictReader(open(CSV)))
t = np.array([float(r["time_s"]) for r in rows]); s = np.array([float(r["smoothed"]) for r in rows]); part = np.array([r["part"] for r in rows])
t0 = t[part == "label"][0]
# per-student threshold, exactly as the page does: 40% of the practice belly breaths' median rise
cal0 = t[part == "calib"][0]
def rise(a, b):
    w = s[(t >= a) & (t <= b)]
    return float(np.max(w - np.minimum.accumulate(w))) if len(w) else 0.0
practice = np.median([rise(cal0 + i * PER + READY - 0.3, cal0 + i * PER + READY + IN_S + 0.8) for i in range(3)])
thr = max(SHARE * practice, 0.5)

fig = plt.figure(figsize=(15, 6.2))
fig.text(0.015, 0.965, "A belly breath moves the belt; a chest breath does not", fontsize=19, fontweight="bold", color=INK, va="top")
fig.text(0.015, 0.905, "Left: the diaphragm contracts down on the in-breath, so the belly rises. Right: the abdomen belt's slider during "
         "6 cued breaths of one test.", fontsize=12, color=SOFT, va="top")

# ---- diagram
if DIAG:
    im = Image.open(DIAG).convert("RGB").crop((0, 0, 660, 589))
    axd = fig.add_axes([0.0, 0.05, 0.36, 0.8]); axd.imshow(im); axd.axis("off")
    for x0, x1 in ((42, 238), (386, 580)):           # where the belt sits, on both bodies
        axd.add_patch(Rectangle((x0, 457), x1 - x0, 17, fc=BELLY, ec="none", alpha=0.45))
    axd.text(38, 465, "belt", color=BELLY, fontsize=11, fontweight="bold", ha="right", va="center")
    axd.text(5, 586, "Diagram adapted from [source]; green band = position of the project's belt.", fontsize=9, color=SOFT, va="top")

# ---- signal
ax = fig.add_axes([0.42, 0.16, 0.555, 0.64])
end = t0 + SHOW * PER
m = (t >= t0 - 1) & (t <= end + 0.5)
base = np.median(s[(t >= t0) & (t <= end)])
y = s[m] - base
top = y.max()
for i, c in enumerate(CUES[:SHOW]):
    a = t0 + i * PER - t0
    col = BELLY if c == "B" else CHEST
    ax.axvspan(a + READY, a + READY + IN_S, color=col, alpha=0.10, lw=0)
    ax.text(a + READY + IN_S / 2, top + 0.62, "Belly" if c == "B" else "Chest", ha="center", fontsize=12, color=col, fontweight="bold")
    st = s[(t >= t0 + a + READY - 0.3)][0] - base   # where the in-breath started
    ax.plot([a + READY, a + READY + IN_S], [st + thr] * 2, color=SOFT, lw=1.1, ls=(0, (3, 2)))
ax.plot(t[m] - t0, y, color="#2B3A55", lw=2.2)
ax.plot([], [], color=SOFT, lw=1.1, ls=(0, (3, 2)), label=f"rise needed to count as belly ({thr:.2f}%)")
ax.legend(loc="lower right", frameon=False, fontsize=10.5)
# arrows
ib = CUES.index("B")
# the chest breath with the flattest surroundings (not on the slow return of a belly breath)
ic = min((i for i, c in enumerate(CUES[:SHOW]) if c == "C"), key=lambda i: np.ptp(s[(t >= t0 + i * PER - 1) & (t <= t0 + (i + 1) * PER)]))
for i, text, col in ((ib, "Diaphragmatic breath\ndetected", BELLY), (ic, "Chest breath:\nno rise", CHEST)):
    a = i * PER + READY
    w = (t - t0 >= a) & (t - t0 <= a + IN_S + 0.8)
    k = np.argmax(s[w]) if col == BELLY else len(s[w]) // 2
    px, py = (t[w] - t0)[k], s[w][k] - base
    ax.annotate(text, xy=(px, py), xytext=(px + (3.2 if col == BELLY else -4.8), py + (0.15 if col == BELLY else 1.0)),
                fontsize=12, color=col, fontweight="bold", va="center",
                arrowprops=dict(arrowstyle="-|>", color=col, lw=1.8, shrinkB=4))
ax.set_xlim(-0.5, SHOW * PER + 0.3); ax.set_ylim(min(y.min(), 0) - 0.35, top + 1.0)
ax.set_xlabel("time (s)", color=INK); ax.set_ylabel("slider movement (% of travel)", color=INK)
ax.grid(color="#E5E5E5", lw=0.8); ax.set_axisbelow(True)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0, colors=SOFT)
out = os.path.join(HERE, "analysis", "fig_b01_belt_breaths")
for ext in ("png", "pdf"):
    fig.savefig(out + "." + ext, dpi=300, facecolor="white")
print("practice rise", round(practice, 2), "threshold", round(thr, 2), "max", round(float(s.max()), 2))
