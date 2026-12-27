"""
LITTLE LUNGS - Materials & Methods figures, drawn in a plain R / ggplot2 style
(Helvetica-like font, grey strips, thin dark lines, few colours, no gradients or shadows).

  cd training && python3 ../poster/methods_figs.py /path/to/session/zips  ->  poster/methods/*.png (+ .pdf)
"""
import os, sys, json, base64
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, Circle, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "training"))
OUT = os.path.join(HERE, "methods")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- R-like style
INK = "#1A1A1A"        # text and lines
MID = "#4D4D4D"        # box borders
GREY92 = "#EBEBEB"     # ggplot panel grey
GREY85 = "#D9D9D9"     # ggplot strip grey
GREY70 = "#B3B3B3"
# ggplot2's default hue palette, used sparingly
HUE = {"red": "#F8766D", "green": "#00BA38", "blue": "#619CFF", "olive": "#B79F00", "cyan": "#00BFC4", "pink": "#F564E3"}
plt.rcParams.update({
    "font.family": "FreeSans", "font.size": 11, "text.color": INK, "axes.edgecolor": MID,
    "axes.labelcolor": INK, "xtick.color": MID, "ytick.color": MID, "savefig.facecolor": "white",
    "figure.facecolor": "white", "pdf.fonttype": 42,
})
LABELS = {"empty": "Empty", "right_lung": "Right lung", "left_lung": "Left lung", "heart": "Heart",
          "trachea": "Windpipe", "diaphragm": "Diaphragm", "flipped": "Flipped", "upside_down": "Upside down",
          "partial": "Partial", "hand": "Hand"}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print("saved", name)


def title(fig, main, sub=None, y=0.995):
    """ggplot-style title: left aligned, plain; optional grey subtitle."""
    fig.text(0.01, y, main, ha="left", va="top", fontsize=14)
    if sub:
        fig.text(0.01, y - 0.045, sub, ha="left", va="top", fontsize=10.5, color=MID)


def box(ax, x, y, w, h, text, fill="white", fs=10, bold=False, ec=MID, lw=0.8, ha="center", r=0.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"square,pad=0" if r == 0 else f"round,pad=0,rounding_size={r}",
                                fc=fill, ec=ec, lw=lw))
    tx = x + w / 2 if ha == "center" else x + 0.1
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.25)


def strip(ax, x, y, w, h, text, fs=10):
    """A ggplot facet strip: grey band with dark text."""
    ax.add_patch(Rectangle((x, y), w, h, fc=GREY85, ec="none"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, x0, y0, x1, y1, text=None, fs=9, lw=0.9, style="-|>", color=INK, side="above", rad=0.0, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=10, lw=lw, color=color,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}", linestyle=ls))
    if text:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        ax.text(mx, my + (0.12 if side == "above" else -0.12), text, ha="center",
                va="bottom" if side == "above" else "top", fontsize=fs, color=MID)


def canvas(w, h, xlim, ylim):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 0.9])
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- data helpers
def head_probs(X):
    d = json.load(open(os.path.join(HERE, "..", "model", "zone-head.json")))
    def deq(w):
        q = np.frombuffer(base64.b64decode(w["data"]), np.int8).reshape(w["rows"], w["cols"]).astype(np.float32)
        return q * np.array(w["scale"], np.float32)[:, None]
    Z = (X - np.array(d["mu"], np.float32)) / np.array(d["sd"], np.float32)
    H = np.maximum(Z @ deq(d["W1"]).T + np.array(d["b1"], np.float32), 0)
    O = H @ deq(d["W2"]).T + np.array(d["b2"], np.float32)
    P = np.exp(O - O.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
    return d["classes"], P


def rgb(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


# ================================================================ Figure: the 10 categories
def fig_categories(photos):
    from common import ZONES
    want = ["empty", "right_lung", "left_lung", "heart", "trachea", "diaphragm", "flipped", "upside_down", "partial", "hand"]
    # prefer the final setup (sessions 4 and 5), then earlier sessions
    order = sorted(photos, key=lambda p: (-p["session"] if p["session"] < 90 else 99, p["id"]))
    pick = {}
    for c in want:
        for p in order:
            for z in ZONES:
                if p["labels"].get(z) == c and z in p["crops"] and c not in pick:
                    if c == "empty" and z not in ("heart", "llung"):
                        continue
                    pick[c] = (p["crops"][z], p["id"], z)
            if c in pick:
                break
    fig = plt.figure(figsize=(11, 5.4))
    title(fig, "The 10 categories the image classifier assigns to each zone",
          "One real zone image per category (224 × 224 pixels, grey padding keeps the shape unstretched)")
    n = len(want)
    for i, c in enumerate(want):
        r, k = divmod(i, 5)
        ax = fig.add_axes([0.01 + k * 0.198, 0.47 - r * 0.45, 0.185, 0.34])
        ax.imshow(pick[c][0]); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        sx = fig.add_axes([0.01 + k * 0.198, 0.47 - r * 0.45 + 0.34, 0.185, 0.05])
        sx.axis("off"); sx.set_xlim(0, 1); sx.set_ylim(0, 1)
        strip(sx, 0, 0, 1, 1, LABELS[c], fs=11)
        ax.text(0.98, 0.02, f"{pick[c][1]} · {pick[c][2]}", transform=ax.transAxes, ha="right", va="bottom",
                fontsize=7, color="white", bbox=dict(fc=MID, ec="none", pad=1.2, alpha=0.75))
    save(fig, "fig_m10_categories")


# ================================================================ Figure: image classification pipeline
def fig_pipeline(photos):
    from common import ZONES, find_markers, straighten, zone_rect_px, mnet_features, BOARD
    # a final-setup photo with all five pieces in place
    cand = [p for p in photos if p["session"] == 5 and p["frame"] is not None and len(p["crops"]) == 5]
    cand = [p for p in cand if len(find_markers(p["frame"])) == 4]
    good = [p for p in cand if all(p["labels"][z] == {"rlung": "right_lung", "llung": "left_lung", "heart": "heart", "windpipe": "trachea", "diaphragm": "diaphragm"}[z] for z in ZONES)]
    p = (good or cand)[0]
    frame = p["frame"]
    found = find_markers(frame)
    board = straighten(frame, found)
    crops = [p["crops"][z] for z in ZONES]
    classes, P = head_probs(mnet_features(crops))
    zi = ZONES.index("heart")
    probs = P[zi]

    fig = plt.figure(figsize=(14, 4.9))
    title(fig, "Image classification pipeline, from one camera frame to a verdict for each zone",
          f"Real frame {p['id']} from the final setup; the bars are the trained model's output for the heart zone")
    W = [0.005, 0.165, 0.325, 0.535, 0.79]
    PW = [0.15, 0.15, 0.2, 0.245, 0.205]
    heads = ["1  Camera frame", "2  Markers found", "3  Board straightened", "4  Five zone images", "5  MobileNetV2 + trained head"]
    for k, h in enumerate(heads):
        sx = fig.add_axes([W[k], 0.8, PW[k], 0.06]); sx.axis("off"); sx.set_xlim(0, 1); sx.set_ylim(0, 1)
        strip(sx, 0, 0, 1, 1, h, fs=10.5)
    # 1 frame
    ax = fig.add_axes([W[0], 0.12, PW[0], 0.66]); ax.imshow(rgb(frame)); ax.axis("off")
    # 2 markers
    ax = fig.add_axes([W[1], 0.12, PW[1], 0.66]); ax.imshow(rgb(frame)); ax.axis("off")
    for mid, c in found.items():
        ax.add_patch(Circle(c, radius=max(frame.shape) * 0.03, fill=False, ec=HUE["red"], lw=1.6))
        ax.text(c[0], c[1] - max(frame.shape) * 0.045, str(mid), color="white", fontsize=7.5, ha="center", va="bottom",
                bbox=dict(fc=INK, ec="none", pad=1))
    # 3 straightened with zones
    ax = fig.add_axes([W[2], 0.12, PW[2], 0.66]); ax.imshow(rgb(board)); ax.axis("off")
    for z in ZONES:
        x, y, w, h = zone_rect_px(z)
        ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=HUE["blue"], lw=1.1))
    ax.text(0.02, 0.01, "12 px per cm", transform=ax.transAxes, fontsize=7.5, color="white", va="bottom",
            bbox=dict(fc=INK, ec="none", pad=1))
    # 4 crops
    names = {"rlung": "right lung", "windpipe": "windpipe", "heart": "heart", "llung": "left lung", "diaphragm": "diaphragm"}
    for i, z in enumerate(ZONES):
        r, k = divmod(i, 3)
        ax = fig.add_axes([W[3] + 0.005 + k * 0.08, 0.45 - r * 0.33, 0.075, 0.27])
        ax.imshow(crops[i]); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_edgecolor(HUE["red"] if z == "heart" else GREY70); s.set_linewidth(1.6 if z == "heart" else 0.6)
        ax.set_title(names[z], fontsize=8, pad=2)
    # 5 model + probabilities
    ax = fig.add_axes([W[4], 0.12, PW[4], 0.66]); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    box(ax, 0.3, 8.0, 9.4, 1.5, "MobileNetV2 (frozen)\n224 × 224 image → 1,280 numbers", fill=GREY92, fs=8.5)
    arrow(ax, 5, 8.0, 5, 7.35)
    box(ax, 0.3, 5.85, 9.4, 1.5, "Trained head\n1,280 → 256 → 10", fill="white", fs=8.5)
    arrow(ax, 5, 5.85, 5, 5.2)
    bx = fig.add_axes([W[4] + 0.07, 0.13, 0.13, 0.33])
    order = np.argsort(probs)[::-1][:5][::-1]
    bx.barh(range(5), probs[order], color=GREY70, edgecolor="none", height=0.7)
    bx.barh(4, probs[order][-1], color=MID, height=0.7)
    bx.set_yticks(range(5)); bx.set_yticklabels([LABELS[classes[j]] for j in order], fontsize=8)
    bx.set_xlim(0, 1); bx.set_xticks([0, 0.5, 1]); bx.set_xticklabels(["0", "0.5", "1"], fontsize=7.5)
    bx.set_facecolor(GREY92); bx.grid(axis="x", color="white", lw=0.8); bx.set_axisbelow(True)
    for s in bx.spines.values():
        s.set_visible(False)
    bx.tick_params(length=2)
    bx.set_xlabel("probability", fontsize=8)
    # arrows between panels
    for k in range(4):
        fig.patches.append(FancyArrowPatch((W[k] + PW[k] + 0.001, 0.45), (W[k + 1] - 0.001, 0.45), transform=fig.transFigure,
                                           arrowstyle="-|>", mutation_scale=10, lw=0.9, color=INK))
    save(fig, "fig_m07_pipeline")
    return p["id"]


# ================================================================ Figure: labelled board photo (camera view)
def fig_board_photo(photos):
    from common import ZONES, find_markers, zone_rect_px
    cand = [p for p in photos if p["session"] == 5 and p["frame"] is not None]
    cand = [p for p in cand if all(p["labels"].get(z) not in ("empty", "hand", "partial") for z in ZONES)] or cand
    p = cand[0]
    frame = p["frame"]; found = find_markers(frame)
    fig = plt.figure(figsize=(7.2, 8.4))
    title(fig, "The organ board as the tablet camera sees it",
          f"Real frame {p['id']}, final setup. 1 ArUco markers  2 organ pieces  3 decoy magnets  4 board", y=0.995)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.86]); ax.imshow(rgb(frame)); ax.axis("off")
    for mid, c in found.items():
        ax.add_patch(Circle(c, radius=max(frame.shape) * 0.03, fill=False, ec="white", lw=1.4))
        ax.text(c[0] + max(frame.shape) * 0.035, c[1], "1", fontsize=10, color=INK, ha="left", va="center",
                bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=INK, lw=0.8))
    save(fig, "fig_m01_board_photo_DRAFT")
    return p["id"]


if __name__ == "__main__" and len(sys.argv) == 2:
    from train import load
    zdir = sys.argv[1]
    photos = load(zdir)
    fig_categories(photos)
    fig_pipeline(photos)


# ================================================================ Figure: system architecture
def fig_architecture():
    fig, ax = canvas(13, 6.6, (0, 26), (0, 13))
    title(fig, "System architecture: what each part does and how data moves",
          "Arrows show data; the camera path never leaves the tablet. Values are as built in the prototype.")
    # group panels (ggplot facet look)
    groups = [(0.3, 0.6, 8.2, 10.9, "Breathing station (Raspberry Pi Pico W)"),
              (9.4, 0.6, 9.0, 10.9, "Huawei MatePad 11.5 (web app, works offline)"),
              (19.3, 0.6, 6.4, 10.9, "Cloud")]
    for x, y, w, h, t in groups:
        ax.add_patch(Rectangle((x, y), w, h, fc=GREY92, ec="none"))
        strip(ax, x, y + h, w, 0.9, t, fs=11)
    # Pico side
    box(ax, 0.8, 9.2, 3.4, 1.5, "Chest belt\nslide pot → GP26")
    box(ax, 0.8, 7.2, 3.4, 1.5, "Abdomen belt\nslide pot → GP27")
    box(ax, 0.8, 5.2, 3.4, 1.5, "MAX30100\nheart-rate sensor (I²C)")
    box(ax, 0.8, 3.2, 3.4, 1.5, "MG995 servo\nlung model ← GP15")
    box(ax, 0.8, 1.0, 3.4, 1.6, "3 × 18650 cells\n→ LM2596, 5 V", fill=GREY85)
    box(ax, 5.2, 4.2, 2.9, 5.4, "Pico W\nMicroPython\n\nbelts 50 /s\nheart 100 /s\nbreath labels\nheart beats", fill="white", bold=False)
    arrow(ax, 4.2, 9.95, 5.2, 8.9); arrow(ax, 4.2, 7.95, 5.2, 7.6); arrow(ax, 4.2, 5.95, 5.2, 6.0)
    arrow(ax, 5.2, 4.8, 4.2, 3.95)
    ax.plot([4.2, 6.65, 6.65], [1.8, 1.8, 4.2], color=HUE["red"], lw=1.0); ax.text(4.5, 2.0, "5 V power", fontsize=8.5, color=HUE["red"])
    # BLE link
    arrow(ax, 8.1, 7.6, 10.0, 7.6, style="<|-|>")
    ax.text(9.05, 8.0, "Bluetooth LE", ha="center", fontsize=9.5)
    ax.text(9.05, 6.45, "readings →\n← pace, mode,\nservo", ha="center", fontsize=8, color=MID, va="top")
    # tablet side
    box(ax, 10.0, 8.8, 3.6, 1.7, "Rear camera\n4 frames per second")
    box(ax, 14.4, 8.8, 3.6, 1.7, "Image classifier\nMobileNetV2 + head\n(ONNX Runtime Web)", fs=9)
    arrow(ax, 13.6, 9.65, 14.4, 9.65)
    box(ax, 10.0, 5.6, 8.0, 2.4, "Test app (Task 1, Task 2, questions, usability)\nvoice and text instructions, scoring, operator controls", fs=9.5)
    arrow(ax, 16.2, 8.8, 16.2, 8.0); ax.text(16.4, 8.4, "verdicts", fontsize=8.5, color=MID, va="center")
    box(ax, 10.0, 2.2, 8.0, 2.4, "Local storage (IndexedDB)\nevery tap, answer and reading saved first;\nkept when offline", fill="white", fs=9.5)
    arrow(ax, 14.0, 5.6, 14.0, 4.6)
    # cloud
    box(ax, 19.8, 2.6, 5.4, 2.4, "Google Apps Script\nchecks the key, writes rows", fs=9.5)
    box(ax, 19.8, 6.4, 5.4, 2.4, "Google Sheet\n11 tabs: Sessions, Placements,\nBreaths, Sensors, Usability \u2026", fs=9.5)
    arrow(ax, 18.0, 3.4, 19.8, 3.4)
    ax.text(22.5, 1.55, "HTTPS over Wi-Fi: new rows every 10 s,\nfull upload at the end of the session", fontsize=8, color=MID, ha="center", va="center")
    arrow(ax, 22.5, 5.0, 22.5, 6.4)
    save(fig, "fig_m04_architecture")


# ================================================================ Figure: circuit
def fig_circuit():
    fig, ax = canvas(12.5, 7.6, (0, 25), (0, 15.2))
    title(fig, "Circuit of the breathing station",
          "Physical pin numbers of the Pico W in brackets. Supply symbols with the same name are connected; all grounds are common.")
    PWR, GND, SIG = HUE["red"], INK, "#3B6FB6"

    def wire(pts, c=SIG, lw=1.3):
        xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="butt")

    def dot(x, y, c=SIG):
        ax.add_patch(Circle((x, y), 0.11, fc=c, ec=c))

    def vflag(x, y, name, up=True):
        """Supply symbol: a short bar with its name (up) or a ground symbol (down)."""
        if name == "GND":
            wire([(x, y), (x, y - 0.5)], GND)
            for k, w in enumerate([0.55, 0.36, 0.17]):
                ax.plot([x - w, x + w], [y - 0.5 - k * 0.17] * 2, color=GND, lw=1.2)
        elif up:
            wire([(x, y), (x, y + 0.5)], PWR)
            ax.plot([x - 0.45, x + 0.45], [y + 0.5] * 2, color=PWR, lw=1.6)
            ax.text(x, y + 0.65, name, ha="center", va="bottom", fontsize=8.5, color=PWR)
        else:
            wire([(x, y), (x, y - 0.5)], PWR)
            ax.plot([x - 0.45, x + 0.45], [y - 0.5] * 2, color=PWR, lw=1.6)
            ax.text(x, y - 0.65, name, ha="center", va="top", fontsize=8.5, color=PWR)

    def resistor(x, y0, y1, label):
        h = y1 - y0
        wire([(x, y0), (x, y0 + h * 0.25)], PWR if False else SIG)
        ax.add_patch(Rectangle((x - 0.2, y0 + h * 0.25), 0.4, h * 0.5, fc="white", ec=INK, lw=0.9))
        wire([(x, y0 + h * 0.75), (x, y1)], PWR)
        ax.text(x + 0.3, y0 + h / 2, label, fontsize=7.5, va="center", color=MID)

    # Pico W
    ax.add_patch(Rectangle((10.0, 2.2), 4.8, 9.6, fc="white", ec=MID, lw=1.0))
    ax.text(12.4, 7.0, "Raspberry Pi\nPico W", ha="center", va="center", fontsize=12)
    left = {"GP4 / SDA (6)": 10.2, "GP5 / SCL (7)": 9.2, "GP15 (20)": 3.6}
    right = {"VSYS (39)": 11.0, "3V3 OUT (36)": 10.0, "GND (38)": 9.0, "GP26 / ADC0 (31)": 6.0, "GP27 / ADC1 (32)": 3.6}
    for t, y in left.items():
        ax.text(10.15, y, t, va="center", fontsize=8.5)
    for t, y in right.items():
        ax.text(14.65, y, t, va="center", ha="right", fontsize=8.5)
    # Pico supply pins -> flags
    wire([(14.8, 11.0), (16.0, 11.0)], PWR); vflag(16.0, 11.0, "+5 V")
    wire([(14.8, 10.0), (17.2, 10.0)], PWR); vflag(17.2, 10.0, "+3.3 V")
    wire([(14.8, 9.0), (18.2, 9.0)], GND); vflag(18.2, 9.0, "GND")

    # heart sensor (left top)
    box(ax, 0.6, 8.4, 3.4, 2.8, "GY-MAX30100\nheart-rate\nsensor", fs=9.5)
    wire([(4.0, 10.2), (10.0, 10.2)]); wire([(4.0, 9.2), (10.0, 9.2)])
    ax.text(4.15, 10.35, "SDA", fontsize=7.5, color=SIG); ax.text(4.15, 9.35, "SCL", fontsize=7.5, color=SIG)
    dot(6.4, 10.2); resistor(6.4, 10.2, 12.6, "4.7 k\u03a9"); vflag(6.4, 12.6, "+3.3 V")
    dot(8.0, 9.2); wire([(8.0, 9.2), (8.0, 8.6)]); ax.add_patch(Rectangle((7.8, 7.4), 0.4, 1.2, fc="white", ec=INK, lw=0.9))
    wire([(8.0, 7.4), (8.0, 6.8)], PWR); vflag(8.0, 6.8, "+3.3 V", up=False); ax.text(8.3, 8.0, "4.7 k\u03a9", fontsize=7.5, va="center", color=MID)
    wire([(1.4, 11.2), (1.4, 12.6)], PWR); vflag(1.4, 12.6, "+3.3 V"); ax.text(1.55, 11.4, "VIN", fontsize=7.5, color=PWR)
    wire([(3.0, 8.4), (3.0, 7.7)], GND); vflag(3.0, 7.7, "GND"); ax.text(3.15, 8.2, "GND", fontsize=7.5)

    # servo (left bottom)
    box(ax, 0.6, 2.6, 3.4, 2.0, "MG995 servo\n(lung model)", fs=9.5)
    wire([(4.0, 3.6), (10.0, 3.6)]); ax.text(4.2, 3.75, "signal, 1.0\u20132.0 ms pulses at 50 Hz", fontsize=7.5, color=SIG)
    wire([(1.4, 4.6), (1.4, 5.6)], PWR); vflag(1.4, 5.6, "+5 V")
    wire([(3.0, 2.6), (3.0, 1.9)], GND); vflag(3.0, 1.9, "GND")

    # belts (right)
    for (name, y, yb) in [("Chest belt\nHW-233 slide pot", 6.0, 5.8), ("Abdomen belt\nHW-233 slide pot", 3.6, 2.6)]:
        box(ax, 19.6, yb - 0.2, 3.4, 2.0, name, fs=9)
        wire([(14.8, y), (19.6, y)])
        ax.text(19.45, y + 0.15, "OTA", fontsize=7.5, color=SIG, ha="right")
        wire([(23.0, yb + 1.3), (23.8, yb + 1.3)], PWR); vflag(23.8, yb + 1.3, "+3.3 V")
        wire([(23.0, yb + 0.3), (23.8, yb + 0.3)], GND); vflag(23.8, yb + 0.3, "GND")

    # power supply (top right)
    box(ax, 19.6, 12.6, 3.4, 1.6, "3 \u00d7 18650 cells\nin series", fill=GREY92, fs=9)
    box(ax, 19.6, 9.6, 3.4, 2.0, "LM2596 step-down\nset to 5.0 V", fill=GREY92, fs=9)
    wire([(20.6, 12.6), (20.6, 11.6)], PWR); wire([(22.0, 12.6), (22.0, 11.6)], GND)
    ax.text(20.45, 12.1, "+", color=PWR, ha="right", fontsize=10); ax.text(22.15, 12.1, "\u2212", fontsize=10)
    wire([(23.0, 11.0), (23.8, 11.0)], PWR); vflag(23.8, 11.0, "+5 V")
    wire([(23.0, 10.0), (23.8, 10.0)], GND); vflag(23.8, 10.0, "GND")
    ax.text(12.4, 0.6, "Before connecting the Pico W to a computer by USB, the +5 V wire to VSYS is unplugged.", ha="center", fontsize=8.5, color=MID)
    save(fig, "fig_m05_circuit")


# ================================================================ Figure: transfer learning
def fig_transfer():
    fig, ax = canvas(12.5, 5.2, (0, 25), (0, 10))
    title(fig, "Transfer learning: reuse a network trained on 1.2 million photos, train only a small head",
          "MobileNetV2 already turns any photo into 1,280 numbers that describe shapes, edges and colours; only the last part was trained by the team")
    ax.add_patch(Rectangle((0.3, 0.5), 15.4, 7.6, fc=GREY92, ec="none")); strip(ax, 0.3, 8.1, 15.4, 0.9, "Reused unchanged (frozen): MobileNetV2 trained on ImageNet", fs=10.5)
    ax.add_patch(Rectangle((16.4, 0.5), 8.3, 7.6, fc=GREY92, ec="none")); strip(ax, 16.4, 8.1, 8.3, 0.9, "Trained by the team on zone images", fs=10.5)
    # input
    box(ax, 0.8, 3.0, 2.2, 2.6, "zone image\n224 × 224\n× 3 colours", fs=8.5)
    # conv stack as narrowing blocks
    xs = [3.8, 5.6, 7.3, 8.9, 10.4, 11.8]
    hs = [4.4, 3.8, 3.2, 2.6, 2.0, 1.4]
    labs = ["112 × 112", "56 × 56", "28 × 28", "14 × 14", "7 × 7", ""]
    for x, h, l in zip(xs, hs, labs):
        ax.add_patch(Rectangle((x, 4.3 - h / 2), 1.1, h, fc="white", ec=MID, lw=0.8))
        if l:
            ax.text(x + 0.55, 4.3 - h / 2 - 0.25, l, ha="center", va="top", fontsize=7.5, color=MID)
    ax.text(7.9, 7.2, "17 bottleneck blocks of convolutions (about 2.2 million weights)", ha="center", fontsize=9)
    arrow(ax, 3.0, 4.3, 3.8, 4.3)
    box(ax, 13.4, 3.4, 1.9, 1.8, "1,280\nnumbers", fs=9, fill=GREY85)
    arrow(ax, 12.9, 4.3, 13.4, 4.3)
    # removed ImageNet classifier
    box(ax, 13.1, 5.9, 2.5, 1.5, "1,000 ImageNet\nclasses (removed)", fs=8, ec=GREY70)
    ax.plot([13.1, 15.6], [5.9, 7.4], color=GREY70, lw=0.8); ax.plot([13.1, 15.6], [7.4, 5.9], color=GREY70, lw=0.8)
    arrow(ax, 14.35, 5.2, 14.35, 5.9, color=GREY70, ls="--")
    # head
    arrow(ax, 15.3, 4.3, 17.0, 4.3)
    box(ax, 17.0, 3.2, 2.2, 2.2, "256\nneurons\n(ReLU)", fs=9)
    arrow(ax, 19.2, 4.3, 20.0, 4.3)
    box(ax, 20.0, 3.2, 2.2, 2.2, "10\noutputs\n(softmax)", fs=9)
    arrow(ax, 22.2, 4.3, 23.0, 4.3)
    ax.text(23.1, 4.3, "category\n+ how\nsure", fontsize=8.5, va="center")
    ax.text(20.5, 1.6, "330,000 weights learned from\n11,704 images (1,467 real + 10,237 extra)\nstored as 8-bit numbers: 490 KB", ha="center", fontsize=8.5, color=MID)
    ax.text(0.8, 1.0, "Weights kept exactly as published (Sandler et al., 2018); 8.8 MB file, runs on the tablet's graphics chip",
            ha="left", fontsize=8.5, color=MID)
    save(fig, "fig_m09_transfer_learning")


# ================================================================ Figure: train / test split
def fig_split():
    src = [("Session 1", 125, "train", "phone, first layout"), ("Session 2", 205, "train", "second phone"),
           ("Session 3", 198, "train", "desk lamp, tilted camera"), ("Session 4", 200, "train", "final setup, flipped and upside-down focus"),
           ("Hand video 1 (bare hand)", 1059, "train", "only 1 in 10 zones showing a hand kept"), ("Hand video 2 (sleeve)", 722, "train", "only 1 in 10 zones showing a hand kept"),
           ("Session 5", 200, "test", "final setup, never used for training")]
    fig = plt.figure(figsize=(11, 4.8))
    title(fig, "Where the zone images came from and how they were split",
          "Zone images collected per source (5 per photo or video frame). Session 5 was kept apart to test the model on images it had never seen.")
    ax = fig.add_axes([0.2, 0.13, 0.5, 0.66])
    y = np.arange(len(src))[::-1]
    col = {"train": "#7F7F7F", "test": HUE["blue"]}
    ax.barh(y, [s[1] for s in src], color=[col[s[2]] for s in src], height=0.68)
    ax.set_yticks(y); ax.set_yticklabels([s[0] for s in src], fontsize=10)
    ax.set_facecolor(GREY92); ax.grid(axis="x", color="white", lw=1); ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=3, colors=MID)
    ax.set_xlabel("zone images collected", fontsize=10)
    for yy, s in zip(y, src):
        ax.text(s[1] + 15, yy, f"{s[1]:,}   ({s[3]})", va="center", fontsize=8.5, color=MID)
    ax.set_xlim(0, 1700)
    # legend like ggplot
    lx = fig.add_axes([0.73, 0.5, 0.26, 0.29]); lx.axis("off"); lx.set_xlim(0, 10); lx.set_ylim(0, 10)
    lx.text(0, 9.3, "use", fontsize=10.5)
    lx.add_patch(Rectangle((0, 6.6), 0.9, 1.3, fc=col["train"])); lx.text(1.3, 7.25, "training", va="center", fontsize=10)
    lx.add_patch(Rectangle((0, 4.6), 0.9, 1.3, fc=col["test"])); lx.text(1.3, 5.25, "final test only", va="center", fontsize=10)
    tx = fig.add_axes([0.73, 0.1, 0.26, 0.38]); tx.axis("off"); tx.set_xlim(0, 10); tx.set_ylim(0, 10)
    tx.text(0, 9.5, "Training set\n1,467 real zone images\n+ 10,237 extra images made\n   from them\n= 11,704 images\n\nTest set\n200 zone images (40 photos)",
            fontsize=9.5, va="top", linespacing=1.35)
    save(fig, "fig_m14_split")


# ================================================================ Figure: decision flow
def fig_decision():
    fig, ax = canvas(11, 9.6, (0, 22), (0, 19.2))
    title(fig, "Decision rules the station follows before judging a placement",
          "Checked on every camera frame (4 per second) while the student works on a piece")
    def diamond(cx, cy, w, h, text):
        ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)], closed=True, fc="white", ec=MID, lw=0.9))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=9.5, linespacing=1.2)
    cx = 7.0
    box(ax, cx - 3.0, 17.0, 6.0, 1.3, "New camera frame (every 250 ms)", fill=GREY85, fs=10)
    steps = [(14.9, "All 4 corner\nmarkers visible?", "After 3 s: “Keep all 4 corner squares\nuncovered”; the clock stops"),
             (11.9, "Board still for 1.5 s?\n(≤ 1.5% of 2-cm squares\nchanged)", "Wait: the student is still\nplacing or adjusting"),
             (8.9, "No hand in view?", "Wait; after 5 s: “Move your\nhand away from the board”")]
    arrow(ax, cx, 17.0, cx, 15.95)
    for i, (y, q, wait) in enumerate(steps):
        diamond(cx, y, 6.2, 2.1, q)
        arrow(ax, cx + 3.1, y, 13.0, y); ax.text(11.0, y + 0.2, "no", fontsize=9, color=MID)
        box(ax, 13.0, y - 0.95, 8.4, 1.9, wait, fs=9, fill=GREY92)
        arrow(ax, cx, y - 1.05, cx, y - 1.95 if i < 2 else 6.95)
        ax.text(cx + 0.2, y - 1.5, "yes", fontsize=9, color=MID)
    # classifier
    box(ax, cx - 3.0, 5.65, 6.0, 1.3, "Image classifier: P = how sure\nthe correct piece is in place", fs=9.5)
    arrow(ax, cx, 5.65, cx, 4.9)
    outs = [(cx - 5.4, "P ≥ 0.80\nCorrect", HUE["green"]), (cx - 1.6, "0.20 < P < 0.80\nAsk the operator", HUE["olive"]), (cx + 2.2, "P ≤ 0.20\nWrong → hint", HUE["red"])]
    ax.plot([cx - 3.8, cx + 3.8], [4.9, 4.9], color=INK, lw=0.9)
    for x, t, c in outs:
        arrow(ax, x + 1.6, 4.9, x + 1.6, 3.9)
        box(ax, x, 2.2, 3.2, 1.7, t, fs=9.5, ec=c, lw=1.4)
    ax.text(0.4, 0.8, "A piece left half outside its zone for 4 s is judged as placed in the wrong position. Partial and hand zones are never marked correct.",
            fontsize=8.5, color=MID)
    save(fig, "fig_m15_decision_flow")


# ================================================================ Figure: belt mechanism
def fig_belt():
    fig = plt.figure(figsize=(12, 6.4))
    title(fig, "Breathing belt: how chest or abdomen movement moves the slide potentiometer",
          "Top view of the sensing part of one belt. The strap does not stretch, so all of the body's expansion moves the knob.")
    for k, (lab, kx, note) in enumerate([("Breathed out", 18.6, "band short: knob 5–10 mm from the fixed end"),
                                         ("Breathed in", 11.2, "body larger: strap B pulls the knob along the slot")]):
        sx = fig.add_axes([0.02, 0.78 - k * 0.38, 0.96, 0.06]); sx.axis("off"); sx.set_xlim(0, 1); sx.set_ylim(0, 1)
        strip(sx, 0, 0, 1, 1, lab, fs=11)
        ax = fig.add_axes([0.02, 0.47 - k * 0.38, 0.96, 0.31]); ax.set_xlim(0, 30); ax.set_ylim(0, 6); ax.axis("off")
        ax.add_patch(Rectangle((0, 0), 30, 6, fc=GREY92, ec="none"))
        # base
        ax.add_patch(Rectangle((6.0, 1.4), 16.0, 3.2, fc="white", ec=MID, lw=0.9))
        # pot body and slot
        ax.add_patch(Rectangle((7.0, 2.3), 14.0, 1.4, fc=GREY85, ec=MID, lw=0.8))
        ax.plot([7.6, 20.4], [3.0, 3.0], color="#A6A6A6", lw=3.2, solid_capstyle="butt")  # slot
        ax.text(7.8, 2.0, "slide pot (slot)", fontsize=8, color=MID, va="top")
        # knob
        ax.add_patch(Rectangle((kx - 0.45, 2.1), 0.9, 1.8, fc=MID, ec=INK, lw=0.8))
        # strap A (fixed, right) and strap B (left)
        ax.add_patch(Rectangle((22.0, 2.5), 7.8, 1.0, fc="#595959", ec="none"))
        ax.add_patch(Rectangle((0.2, 2.5), 3.6, 1.0, fc="#595959", ec="none"))
        ax.text(25.9, 3.95, "strap end A, fixed to the base", ha="center", fontsize=9)
        ax.text(2.0, 3.95, "strap end B", ha="center", fontsize=9)
        # cord from B through guide to knob
        ax.plot([3.8, 6.4, kx - 0.45], [3.0, 3.0, 3.0], color=INK, lw=0.9, ls=(0, (4, 2)))
        ax.add_patch(Circle((6.4, 3.0), 0.28, fc="white", ec=INK, lw=0.9))
        ax.text(6.4, 1.0, "guide loop", ha="center", fontsize=8.5, color=MID)
        ax.text(4.9, 3.25, "cord", ha="center", fontsize=8.5, color=MID)
        # return band knob -> right end (zigzag)
        xs = np.linspace(kx + 0.45, 21.4, 400); ys = 3.0 + 0.22 * np.sin(np.linspace(0, 12 * np.pi, 400))
        ax.plot(xs, ys, color=INK, lw=0.8)
        ax.add_patch(Circle((21.4, 3.0), 0.16, fc=INK, ec=INK))  # band anchor
        ax.text((kx + 21.6) / 2, 4.05, "return rubber band", ha="center", fontsize=8.5, color=MID)
        ax.text(14.0, 0.45, note, ha="center", fontsize=9.5)
        ax.text(kx, 1.75, "knob", ha="center", va="top", fontsize=8.5)
        if k == 1:
            arrow(ax, 17.2, 5.3, 12.2, 5.3, "knob travel", fs=8.5)
    fig.text(0.02, 0.02, "Pins: OTA → GP26 (chest) or GP27 (abdomen), VCC → 3.3 V, GND → GND. The reading must rise on breathing in (swap VCC and GND if not).",
             fontsize=9, color=MID)
    save(fig, "fig_m17_belt")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "diagrams":
    fig_architecture(); fig_circuit(); fig_transfer(); fig_split(); fig_decision(); fig_belt()
