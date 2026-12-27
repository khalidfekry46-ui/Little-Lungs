"""Analysis figures (R/ggplot style) from the real results in results.json."""
import json, os, sys, colorsys
import numpy as np
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from methods_figs import INK, MID, GREY92, GREY85, HUE, title

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "analysis")
R = json.load(open(os.path.join(HERE, "results.json")))
NAMES = {"empty": "Empty zone", "right_lung": "Right lung", "left_lung": "Left lung", "heart": "Heart",
         "trachea": "Trachea", "diaphragm": "Diaphragm", "flipped": "Flipped", "upside_down": "Upside down",
         "partial": "Partly outside", "hand": "Hand"}
CATS = ["empty", "right_lung", "left_lung", "heart", "trachea", "diaphragm", "flipped", "upside_down", "partial", "hand"]
MN, HM = HUE["blue"], HUE["red"]   # MobileNetV2, hand-made features

def hue_pal(n):  # ggplot2 scales::hue_pal()(n): h from 15 to 375, l = 65, c = 100 (approximated in HLS)
    from matplotlib.colors import to_hex
    import colorsys
    hs = np.linspace(15, 375, n + 1)[:-1]
    out = []
    for h in hs:
        # convert HCL(h, 100, 65) via a simple Lab->sRGB path
        L, C = 65, 100; a = C * np.cos(np.radians(h)); b = C * np.sin(np.radians(h))
        fy = (L + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
        def finv(t): return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787
        X, Y, Z = 0.95047 * finv(fx), 1.0 * finv(fy), 1.08883 * finv(fz)
        r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z; g = -0.9689 * X + 1.8758 * Y + 0.0415 * Z; bb = 0.0557 * X - 0.2040 * Y + 1.0570 * Z
        def gam(u): u = min(max(u, 0), 1); return 12.92 * u if u <= 0.0031308 else 1.055 * u ** (1 / 2.4) - 0.055
        out.append(to_hex((gam(r), gam(g), gam(bb))))
    return out

def gg(ax, grid="both"):
    ax.set_facecolor(GREY92); ax.grid(color="white", lw=1, axis=grid); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=3, colors=MID, labelcolor="#333333", labelsize=9)

def strip(fig, ax, text):
    p = ax.get_position()
    s = fig.add_axes([p.x0, p.y1, p.width, 0.055]); s.set_xlim(0, 1); s.set_ylim(0, 1); s.axis("off")
    s.add_patch(plt.Rectangle((0, 0), 1, 1, fc=GREY85, ec="none"))
    s.text(0.5, 0.5, text, ha="center", va="center", fontsize=10, color=INK)

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

def pt(ax, x, y, col, marker="o"):
    ax.plot(x, y, marker, ms=6.5, mfc=col, mec="white", mew=0.8, ls="none")

def legend(ax, items, loc="lower right"):
    h = [plt.Line2D([], [], color=c, marker=m, mfc=c, mec="white", ls="-" if line else "none", label=l) for l, c, m, line in items]
    ax.legend(handles=h, loc=loc, frameon=False, fontsize=8.5)

def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), dpi=300, facecolor="white")
    plt.close(fig); print("saved", name)

# ---------------------------------------------------------------- A1: transfer learning vs hand-made features
def fig_learning():
    fig = plt.figure(figsize=(12, 5.4))
    title(fig, "Pretrained features were more accurate in most comparisons",
          "Exact category accuracy. Each model was retrained from scratch for this comparison.")
    L = R["learning"]; x = [l["sessions"] for l in L]
    ax = fig.add_axes([0.07, 0.17, 0.4, 0.6]); gg(ax)
    for key, col, m in (("mnet_exact", MN, "o"), ("hand_exact", HM, "s")):
        y = [l[key] * 100 for l in L]
        ax.plot(x, y, "-", color=col, lw=1); pt(ax, x, y, col, m)
    for xi, l in zip(x, L):
        up = l["mnet_exact"] >= l["hand_exact"]
        ax.text(xi, l["mnet_exact"] * 100 + (1.3 if up else -1.6),  f"{l['mnet_exact']*100:.1f}", ha="center", va="bottom" if up else "top", fontsize=8, color=MID)
    ax.set_xticks(x); ax.set_xticklabels([f"{s}\n({l['pictures']:,})" for s, l in zip(x, L)])
    ax.set_xlim(0.6, 4.4); ax.set_ylim(70, 100)
    ax.set_xlabel("training sessions used (training images)", fontsize=9.5); ax.set_ylabel("accuracy on Session 5 (%)", fontsize=9.5)
    legend(ax, [("MobileNetV2 features", MN, "o", True), ("hand-made features", HM, "s", True)])
    strip(fig, ax, "A  Unseen Session 5, by amount of training data")

    H = R["heldout"]; ss = ["1", "2", "3", "4"]
    LBL = {"1": "1  phone,\nfirst layout", "2": "2  second\nphone", "3": "3  desk lamp,\ntilted camera", "4": "4  final\nset-up"}
    bx = fig.add_axes([0.57, 0.17, 0.4, 0.6]); gg(bx)
    for k, s in enumerate(ss):
        for dx, key, col, m in ((-0.12, "mnet", MN, "o"), (0.12, "hand", HM, "s")):
            v = H[s][key]; n = v["n"]; kk = round(v["exact"] * n); lo, hi = wilson(kk, n)
            bx.plot([k + dx, k + dx], [lo * 100, hi * 100], color=MID, lw=0.9)
            pt(bx, k + dx, v["exact"] * 100, col, m)
    bx.set_xticks(range(4)); bx.set_xticklabels([LBL[s] for s in ss], fontsize=8.5)
    bx.set_xlim(-0.5, 3.5); bx.set_ylim(70, 100); bx.set_ylabel("accuracy on the held-out session (%)", fontsize=9.5)
    bx.set_xlabel("session left out of training", fontsize=9.5)
    legend(bx, [("MobileNetV2 features", MN, "o", False), ("hand-made features", HM, "s", False)])
    strip(fig, bx, "B  Each photo session held out in turn (95% CI)")
    fig.text(0.02, 0.015, "Hand-made features: colour and edge statistics designed by the team. MobileNetV2 features: learned from 1.2 million ImageNet photos.",
             fontsize=8.5, color=MID)
    save(fig, "fig_a01_transfer_vs_handmade")

# ---------------------------------------------------------------- A2: confidence and the 0.80 threshold
def fig_threshold():
    fig = plt.figure(figsize=(12, 5.4))
    title(fig, "Mistakes came with lower confidence, which the 0.80 rule uses",
          "Session 5. A: full-precision MobileNetV2 model. B: the model as deployed on the tablet.")
    c = np.array(R["s5_conf"]["correct"]); w = np.array(R["s5_conf"]["wrong"])
    ax = fig.add_axes([0.07, 0.17, 0.4, 0.6]); gg(ax)
    rng = np.random.default_rng(1)
    for i, (v, col, lab) in enumerate(((c, "#7F7F7F", "right"), (w, HUE["red"], "wrong"))):
        y = i + rng.uniform(-0.22, 0.22, len(v))
        ax.plot(v * 100, y, "o", ms=4.2, mfc=col, mec="white", mew=0.5, alpha=0.9, ls="none")
        below = (v < 0.8).sum()
        ax.text(101, i, f"{below} of {len(v)}\nbelow 80%", va="center", fontsize=8.5, color=MID)
    ax.axvline(80, color=INK, lw=0.8, ls=(0, (4, 2)))
    ax.set_yticks([0, 1]); ax.set_yticklabels(["category\nnamed right", "category\nnamed wrong"], fontsize=9)
    ax.set_xlim(30, 112); ax.set_ylim(-0.6, 1.6); ax.set_xticks([40, 60, 80, 100])
    ax.set_xlabel("model confidence in its top category (%)", fontsize=9.5)
    strip(fig, ax, "A  Confidence of the 200 zone decisions")

    T = R["deployed_s5"]["threshold"]; th = np.array([t["thr"] for t in T])
    bx = fig.add_axes([0.57, 0.47, 0.4, 0.30]); gg(bx)
    acc = np.array([t["acc"] for t in T]) * 100; lo = np.array([t["ci"][0] for t in T]) * 100
    for xi, a, l in zip(th, acc, lo):
        bx.plot([xi, xi], [l, min(a, 100)], color=MID, lw=0.9)
    bx.plot(th, acc, "-", color=MN, lw=1); pt(bx, th, acc, MN)
    bx.axvline(0.8, color=INK, lw=0.8, ls=(0, (4, 2)))
    bx.set_ylim(95, 100.6); bx.set_xlim(0.47, 1.02); bx.set_xticklabels([])
    bx.set_ylabel("grading\naccuracy (%)", fontsize=9)
    strip(fig, bx, "B  Effect of the confidence needed before deciding alone")
    cx = fig.add_axes([0.57, 0.17, 0.4, 0.26]); gg(cx)
    ask = np.array([t["ask_rate"] for t in T]) * 100
    cx.bar(th, ask, width=0.025, color="#7F7F7F")
    for xi, a in zip(th, ask):
        cx.text(xi, a + 1, f"{a:.0f}", ha="center", fontsize=7.5, color=MID)
    cx.axvline(0.8, color=INK, lw=0.8, ls=(0, (4, 2))); cx.text(0.805, 22, "chosen: 0.80", fontsize=8.5, color=MID)
    cx.set_xlim(0.47, 1.02); cx.set_ylim(0, 34); cx.set_ylabel("sent to the\noperator (%)", fontsize=9)
    cx.set_xlabel("confidence threshold", fontsize=9.5)
    fig.text(0.02, 0.015, "B: vertical lines are lower 95% confidence limits. At 0.80, 176 of 176 decided zones were right and 6 of 182 (3%) went to the operator.",
             fontsize=8.5, color=MID)
    save(fig, "fig_a02_confidence_threshold")

# ---------------------------------------------------------------- A3: t-SNE of MobileNetV2 features
def fig_tsne():
    fig = plt.figure(figsize=(9.5, 6.6))
    title(fig, "MobileNetV2 features already separate the categories",
          "t-SNE map of the 1,280 features of each Session 5 zone image (200 points). Nearby points look alike to the model.")
    ts = R["tsne"]; xy = np.array(ts["xy"]); yy = np.array(ts["y"])
    ax = fig.add_axes([0.05, 0.08, 0.68, 0.76]); gg(ax)
    pal = hue_pal(10)
    for cat, col in zip(CATS, pal):
        m = yy == cat
        ax.plot(xy[m, 0], xy[m, 1], "o", ms=6, mfc=col, mec="white", mew=0.6, ls="none", label=f"{NAMES[cat]} ({m.sum()})")
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel("t-SNE 1", fontsize=9.5); ax.set_ylabel("t-SNE 2", fontsize=9.5)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, fontsize=9, title="category", title_fontsize=10, alignment="left")
    fig.text(0.02, 0.015, "t-SNE keeps neighbours close but distances between clusters have no fixed scale. Features were not trained on these images.",
             fontsize=8.5, color=MID)
    save(fig, "fig_a03_feature_map")

if __name__ == "__main__":
    fig_learning(); fig_threshold(); fig_tsne()
