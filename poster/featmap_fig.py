"""fig_a04: what the camera AI 'sees' at each depth of MobileNetV2, for one real zone picture of each organ.

The black-and-white pictures are activation maps: each one is a single filter of the network, drawn as
white where the filter responds strongly and black where it does not. Early filters respond to edges (like the
team's hand-made edge features); deeper filters respond to larger shapes; the last layer is pooled into the
1,280 numbers that the small classifier reads. Pictures come from Session 5 (the unseen test session).

Needs the session zips (default /home/claude/ll-data/zips) and onnxruntime. Run:  python3 poster/featmap_fig.py
"""
import os, sys, glob
import numpy as np
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "training"))
from common import read_session_zip, MNET_PATH, MNET_MEAN, MNET_STD

ZIPS = os.environ.get("LL_ZIPS", "/home/claude/ll-data/zips")
OUT = os.path.join(HERE, "analysis")
ORGANS = [("rlung", "right_lung", "Right lung"), ("llung", "left_lung", "Left lung"), ("heart", "heart", "Heart"),
          ("windpipe", "trachea", "Trachea"), ("diaphragm", "diaphragm", "Diaphragm")]
# tensors inside MobileNetV2 (names in the ONNX file) and what they are
TAPS = [("317", "Layer 1", "32 filters, 112 x 112"), ("342", "Block 3", "144 filters, 56 x 56"),
        ("406", "Block 10", "384 filters, 14 x 14"), ("463", "Last layer", "1,280 filters, 7 x 7")]


# ---------- MobileNetV2 with its inner layers exposed as extra outputs (ONNX edited at the protobuf level) ----------
def _rv(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
def _parse(b):
    i, out = 0, []
    while i < len(b):
        k, i = _rv(b, i); f, w = k >> 3, k & 7
        if w == 0: v, i = _rv(b, i)
        elif w == 2: n, i = _rv(b, i); v = b[i:i + n]; i += n
        elif w == 5: v = b[i:i + 4]; i += 4
        elif w == 1: v = b[i:i + 8]; i += 8
        else: raise ValueError(w)
        out.append((f, w, v))
    return out
def _ev(n):
    o = bytearray()
    while True:
        c = n & 127; n >>= 7
        if n: o.append(c | 128)
        else: o.append(c); return bytes(o)
def _enc(fields):
    o = bytearray()
    for f, w, v in fields:
        o += _ev(f << 3 | w)
        o += _ev(v) if w == 0 else (_ev(len(v)) + v if w == 2 else v)
    return bytes(o)
def tapped_session(names):
    import onnxruntime as ort
    m = _parse(open(MNET_PATH, "rb").read())
    vi = lambda n: _enc([(1, 2, n.encode()), (2, 2, _enc([(1, 2, _enc([(1, 0, 1)]))]))])
    m = [(7, 2, _enc(_parse(v) + [(12, 2, vi(n)) for n in names])) if f == 7 else (f, w, v) for f, w, v in m]
    so = ort.SessionOptions(); so.log_severity_level = 3
    return ort.InferenceSession(_enc(m), so)


def pick_examples():
    path = [p for p in glob.glob(os.path.join(ZIPS, "*session05*.zip"))][0]
    rows, _, crops = read_session_zip(path)
    out = []
    for zone, cat, name in ORGANS:
        r = next(r for r in rows if r["zone"] == zone and r["category"] == cat and not r["also"] and (r["photo"], zone) in crops)
        out.append((name, crops[(r["photo"], zone)], r["photo"]))
    return out


def edges(rgb):
    a = rgb.astype(np.float32)
    g = (a[..., 0] * 77 + a[..., 1] * 150 + a[..., 2] * 29) / 256
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; gy[1:-1, :] = g[2:, :] - g[:-2, :]
    return np.hypot(gx, gy)


EDGE_F = 3   # a layer-1 edge filter (light-to-dark edges are red, dark-to-light blue)
SHOW = 0     # which organ to draw: 0 = right lung


def head_probs(vec):
    """The trained classifier (model/zone-head.json) on one 1,280-number vector, as the tablet runs it."""
    import json, base64
    d = json.load(open(os.path.join(HERE, "..", "model", "zone-head.json")))
    deq = lambda w: np.frombuffer(base64.b64decode(w["data"]), np.int8).reshape(w["rows"], w["cols"]).astype(np.float32) * np.array(w["scale"], np.float32)[:, None]
    z = (vec - np.array(d["mu"], np.float32)) / np.array(d["sd"], np.float32)
    h = np.maximum(deq(d["W1"]) @ z + np.array(d["b1"], np.float32), 0)
    o = deq(d["W2"]) @ h + np.array(d["b2"], np.float32)
    p = np.exp(o - o.max()); p /= p.sum()
    return dict(zip(d["classes"], p)), d


def main():
    import cv2
    from matplotlib.patches import FancyArrowPatch
    ex = pick_examples()
    S = tapped_session([t for t, _, _ in TAPS])
    names = [o.name for o in S.get_outputs()]
    m, s = np.float32(MNET_MEAN), np.float32(MNET_STD)
    acts = {t: [] for t, _, _ in TAPS}; vecs = []
    for _, img, _ in ex:
        x = ((img.astype(np.float32) / 255 - m) / s).transpose(2, 0, 1)[None]
        res = dict(zip(names, S.run(None, {"input": x})))
        vecs.append(res[names[0]].reshape(-1))
        for t, _, _ in TAPS: acts[t].append(res[t][0])
    n = len(ex)
    pads = [np.abs(img.astype(int) - 128).sum(2) < 3 for _, img, _ in ex]

    # Block 3: a filter that fires on every piece (general); deeper: the filter that prefers this organ most
    B3 = np.stack(acts["342"])
    pad56 = [cv2.resize(p.astype(np.uint8), (56, 56), interpolation=cv2.INTER_NEAREST) > 0 for p in pads]
    inside = np.stack([B3[i][:, ~pad56[i]].mean(1) for i in range(n)])
    outside = np.stack([B3[i][:, pad56[i]].mean(1) if pad56[i].any() else np.zeros(B3.shape[1]) for i in range(n)])
    f3 = int(np.argmax((inside - outside).min(0)))
    def specific(t, i):
        """A filter that prefers organ i over the other four AND lights up the piece itself (not its border)."""
        A = np.stack(acts[t]); g = A.shape[2]
        M = A.mean(axis=(2, 3))
        spec = (M[i] - np.delete(M, i, 0).max(0)) / (M.max(0) + 1e-6)
        piece = cv2.resize((~pads[i]).astype(np.uint8) * 255, (g, g), interpolation=cv2.INTER_AREA) > 200
        inner = A[i][:, piece].mean(1); outer = A[i][:, ~piece].mean(1) if (~piece).any() else np.zeros(A.shape[1])
        cover = (A[i][:, piece] > 0.25 * A[i].max(axis=(1, 2))[:, None] + 1e-6).mean(1)
        sc = np.clip(spec, 0, None) * cover * (inner > outer)
        return int(np.argmax(sc))
    i = SHOW
    name, img, photo = ex[i]
    f10, fl = specific("406", i), specific("463", i)
    probs, _ = head_probs(vecs[i])

    # crop everything to the piece's window (drop the grey border the app adds around a zone)
    ys, xs = np.where(~pads[i]); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    def crop(a, smooth=False):
        k = a.shape[0] / 224
        if smooth:
            a = cv2.resize(a.astype(np.float32), (224, 224), interpolation=cv2.INTER_CUBIC); k = 1
        return a[int(y0 * k):int(np.ceil(y1 * k)), int(x0 * k):int(np.ceil(x1 * k))]
    photo_c = crop(img)
    L1 = crop(acts["317"][i][EDGE_F]); B3c = crop(acts["342"][i][f3])
    B10 = crop(acts["406"][i][f10], smooth=True); LL = crop(acts["463"][i][fl], smooth=True)
    norm = lambda a: np.clip((a - np.percentile(a, 1)) / (np.percentile(a, 99.5) - np.percentile(a, 1) + 1e-6), 0, 1)

    INKc, SOFT = "#1d2433", "#5a6478"
    fig = plt.figure(figsize=(15, 7.6))
    fig.text(0.03, 0.955, "How the camera AI recognises the right lung", fontsize=20, fontweight="bold", color=INKc)
    fig.text(0.03, 0.912, "One real picture from the unseen test session, followed through MobileNetV2: "
             "each step builds on the one before, from simple edges to the whole organ.", fontsize=12.5, color=SOFT)
    W, gapx, x_start, y_b, h = 0.117, 0.03, 0.03, 0.2, 0.6
    aspect = photo_c.shape[0] / photo_c.shape[1]
    stages = [
        ("Camera picture", "straightened zone, in colour", None),
        ("Layer 1: edges", "filter %d of 32" % EDGE_F, "RdBu_r"),
        ("Block 3: textures", "filter %d of 144" % f3, "viridis"),
        ("Block 10: parts", "filter %d of 384" % f10, "magma"),
        ("Last layer: whole organ", "filter %d of 1,280" % fl, "inferno"),
    ]
    axes = []
    for k, (t1, t2, cmap) in enumerate(stages):
        x = x_start + k * (W + gapx)
        ax = fig.add_axes([x, y_b, W, h]); axes.append(ax)
        if k == 0: ax.imshow(photo_c)
        elif k == 1:
            c0 = L1 - np.median(L1); v = np.percentile(np.abs(c0), 99)
            ax.imshow(c0, cmap=cmap, vmin=-v, vmax=v, interpolation="bilinear")
        elif k == 2: ax.imshow(norm(B3c), cmap=cmap, interpolation="bilinear")
        else:
            ax.imshow((photo_c * 0.45).astype(np.uint8))
            heat = norm(B10 if k == 3 else LL)
            rgba = plt.get_cmap(cmap)(heat); rgba[..., 3] = 0.15 + 0.8 * heat
            ax.imshow(rgba, extent=(-0.5, photo_c.shape[1] - 0.5, photo_c.shape[0] - 0.5, -0.5))
        ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("auto")
        for sp in ax.spines.values(): sp.set_visible(False)
        fig.text(x + W / 2, y_b + h + 0.045, t1, ha="center", fontsize=12.5, fontweight="bold", color=INKc)
        fig.text(x + W / 2, y_b + h + 0.018, t2, ha="center", fontsize=10, color=SOFT)
        if k:
            fig.add_artist(FancyArrowPatch((x - gapx + 0.004, y_b + h / 2), (x - 0.004, y_b + h / 2), transform=fig.transFigure,
                                           arrowstyle="-|>", mutation_scale=16, lw=1.6, color="#8a93a6"))
    # the answer
    xa = x_start + 5 * (W + gapx)
    fig.add_artist(FancyArrowPatch((xa - gapx + 0.004, y_b + h / 2), (xa - 0.004, y_b + h / 2), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=16, lw=1.6, color="#8a93a6"))
    fig.text(xa + 0.1, y_b + h + 0.045, "The AI's answer", ha="center", fontsize=12.5, fontweight="bold", color=INKc)
    fig.text(xa + 0.1, y_b + h + 0.018, "from the 1,280 numbers", ha="center", fontsize=10, color=SOFT)
    top = sorted(probs.items(), key=lambda kv: -kv[1])[:4]
    ab = fig.add_axes([xa + 0.07, y_b + 0.14, 0.12, h - 0.28])
    labels = [NAMES_SHORT.get(c, c) for c, _ in top][::-1]; vals = [100 * p for _, p in top][::-1]
    cols = ["#c7cdd8"] * (len(top) - 1) + ["#2a9d8f"]
    ab.barh(labels, vals, color=cols, height=0.62)
    for yy, v in enumerate(vals):
        ab.text(v + 2, yy, ("%.1f%%" % v) if v >= 0.1 else "<0.1%", va="center", fontsize=11, color=INKc,
                fontweight="bold" if yy == len(vals) - 1 else "normal")
    ab.set_xlim(0, 125); ab.set_xticks([])
    for sp in ab.spines.values(): sp.set_visible(False)
    ab.tick_params(length=0, labelsize=11, colors=INKc)
    # what is borrowed and what was trained
    def bracket(xl, xr, text, col):
        yb = y_b - 0.045
        fig.add_artist(plt.Line2D([xl, xl, xr, xr], [yb + 0.018, yb, yb, yb + 0.018], transform=fig.transFigure, color=col, lw=2))
        fig.text((xl + xr) / 2, yb - 0.04, text, ha="center", va="center", fontsize=11.5, color=col, fontweight="bold")
    bracket(x_start + (W + gapx), x_start + 4 * (W + gapx) + W, "Borrowed: learned from 1.2 million everyday photos, kept frozen", "#3d5a98")
    bracket(xa + 0.0, xa + 0.2, "Trained on the team's\nboard pictures", "#2a9d8f")
    fig.text(0.03, 0.025, "Colour shows how strongly a filter responds (dark = weak, bright = strong; in Layer 1, red and blue are edges of opposite direction). "
             "\nDeep filters shown respond more to the right lung than to the other four organs. Session 5 photo %s; the AI never saw this session in training." % photo,
             fontsize=9, color=SOFT)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig_a04_what_the_ai_sees.{ext}"), dpi=300, facecolor="white")
    plt.close(fig)
    print("photo", photo, "filters", EDGE_F, f3, f10, fl, "top", [(c, round(float(p), 4)) for c, p in top])


NAMES_SHORT = {"right_lung": "Right lung", "left_lung": "Left lung", "heart": "Heart", "trachea": "Trachea", "diaphragm": "Diaphragm",
               "empty": "Empty", "flipped": "Flipped", "upside_down": "Upside down", "partial": "Partly out", "hand": "Hand"}


def main_bw(i=1, out="fig_a04b_left_lung_bw"):
    """Black-and-white version for one organ (default 1 = left lung): every step of the old 5-organ figure in one row."""
    import cv2
    from matplotlib.patches import FancyArrowPatch
    ex = pick_examples()
    S = tapped_session([t for t, _, _ in TAPS])
    names = [o.name for o in S.get_outputs()]
    m, s = np.float32(MNET_MEAN), np.float32(MNET_STD)
    acts = {t: [] for t, _, _ in TAPS}; vecs = []
    for _, img, _ in ex:
        x = ((img.astype(np.float32) / 255 - m) / s).transpose(2, 0, 1)[None]
        res = dict(zip(names, S.run(None, {"input": x})))
        vecs.append(res[names[0]].reshape(-1))
        for t, _, _ in TAPS: acts[t].append(res[t][0])
    n = len(ex)
    pads = [np.abs(img.astype(int) - 128).sum(2) < 3 for _, img, _ in ex]
    name, img, photo = ex[i]
    # same filter choices as the 5-organ figure
    B3 = np.stack(acts["342"])
    pad56 = [cv2.resize(p.astype(np.uint8), (56, 56), interpolation=cv2.INTER_NEAREST) > 0 for p in pads]
    inside = np.stack([B3[k][:, ~pad56[k]].mean(1) for k in range(n)])
    outside = np.stack([B3[k][:, pad56[k]].mean(1) if pad56[k].any() else np.zeros(B3.shape[1]) for k in range(n)])
    f3 = int(np.argmax((inside - outside).min(0)))
    def specific(t):
        M = np.stack(acts[t]).mean(axis=(2, 3))
        sc = (M[i] - np.delete(M, i, 0).max(0)) / (M.max(0) + 1e-6) * (M[i] > np.percentile(M, 50))
        return int(np.argmax(sc))
    f10, fl = specific("406"), specific("463")
    V = np.clip(np.stack(vecs), 0, None); R = V / (V.max(0) + 1e-6)
    pref = R.argmax(0); strength = R.max(0) - np.sort(R, 0)[-2]
    order = np.lexsort((-strength, pref)); own = int((pref == i).sum())
    probs, _ = head_probs(vecs[i])

    ys, xs = np.where(~pads[i]); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    def crop(a):
        k = a.shape[0] / 224
        return a[int(y0 * k):int(np.ceil(y1 * k)), int(x0 * k):int(np.ceil(x1 * k))]
    E = crop(edges(img)); L1 = np.stack(acts["317"])[i]
    pc = crop(img)
    panels = [
        ("Camera picture", "zone in colour", pc, None),
        ("Hand-made edges", "brightness change", E, (0, np.percentile(E, 99.5))),
        ("Layer 1: edges", "filter %d of 32" % EDGE_F, crop(L1[EDGE_F]), tuple(np.percentile(crop(L1[EDGE_F]), [0.5, 99.5]))),
        ("Layer 1: colour", "filter 30 of 32", crop(L1[30]), tuple(np.percentile(crop(L1[30]), [0.5, 99.5]))),
        ("Block 3: textures", "filter %d of 144" % f3, crop(acts["342"][i][f3]), (0, np.percentile(crop(acts["342"][i][f3]), 99.5))),
        ("Block 10: parts", "filter %d of 384" % f10, crop(acts["406"][i][f10]), (0, np.stack(acts["406"])[:, f10].max())),
        ("Last layer: organ", "filter %d of 1,280" % fl, crop(acts["463"][i][fl]), (0, np.stack(acts["463"])[:, fl].max())),
    ]
    INKc, SOFT = "#1d2433", "#5a6478"
    fig = plt.figure(figsize=(16, 7.4))
    fig.text(0.025, 0.955, "What the camera AI sees in the %s" % name.lower(), fontsize=20, fontweight="bold", color=INKc)
    fig.text(0.025, 0.912, "One real picture from the unseen test session. White = strong response, black = none. "
             "Early steps find edges and colours; deeper steps respond to the organ itself.", fontsize=12.5, color=SOFT)
    W, gx, xs0, yb, h = 0.072, 0.02, 0.025, 0.21, 0.6
    for k, (t1, t2, a, rng) in enumerate(panels):
        x = xs0 + k * (W + gx)
        ax = fig.add_axes([x, yb, W, h])
        if rng is None: ax.imshow(a)
        else: ax.imshow(a, cmap="gray", vmin=rng[0], vmax=rng[1], interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("auto")
        for sp in ax.spines.values(): sp.set_color("#c9ced8"); sp.set_linewidth(0.6)
        fig.text(x + W / 2, yb + h + 0.045, t1, ha="center", fontsize=11.5, fontweight="bold", color=INKc)
        fig.text(x + W / 2, yb + h + 0.018, t2, ha="center", fontsize=9.5, color=SOFT)
        if k >= 3 or k == 1:
            fig.add_artist(FancyArrowPatch((x - gx + 0.003, yb + h / 2), (x - 0.003, yb + h / 2), transform=fig.transFigure,
                                           arrowstyle="-|>", mutation_scale=13, lw=1.4, color="#8a93a6"))
    # 1,280 numbers, grouped by preferred organ
    x = xs0 + 7 * (W + gx) + 0.01
    fig.add_artist(FancyArrowPatch((x - gx - 0.007, yb + h / 2), (x - 0.003, yb + h / 2), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=13, lw=1.4, color="#8a93a6"))
    side = 0.12
    ax = fig.add_axes([x, yb + h / 2 - side * 16 / 7.4 / 2, side, side * 16 / 7.4])
    grid = np.concatenate([R[i][order], np.full(36 * 36 - R.shape[1], np.nan)]).reshape(36, 36)
    cm = plt.get_cmap("gray").copy(); cm.set_bad("white")
    ax.imshow(grid, cmap=cm, vmin=0, vmax=1, interpolation="nearest"); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_color("#c9ced8"); sp.set_linewidth(0.6)
    start = int((pref < i).sum())
    r0, r1 = start / 36, (start + own) / 36
    ax.annotate("", xy=(-0.04, r0 * 36 - 0.5), xytext=(-0.04, (r1 * 36) - 0.5), xycoords=("axes fraction", "data"),
                arrowprops=dict(arrowstyle="-", lw=3, color="#2a9d8f"))
    fig.text(x + side / 2, yb + h + 0.045, "1,280 numbers", ha="center", fontsize=11.5, fontweight="bold", color=INKc)
    fig.text(x + side / 2, yb + h + 0.018, "white band = %s numbers" % name.lower(), ha="center", fontsize=9.5, color=SOFT)
    # answer
    xa = x + side + 0.035
    fig.add_artist(FancyArrowPatch((xa - 0.03, yb + h / 2), (xa - 0.005, yb + h / 2), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=13, lw=1.4, color="#8a93a6"))
    top = sorted(probs.items(), key=lambda kv: -kv[1])[:3]
    fig.text(xa + 0.06, yb + h + 0.045, "The AI's answer", ha="center", fontsize=11.5, fontweight="bold", color=INKc)
    for k, (c, p) in enumerate(top):
        yy = yb + h / 2 + 0.06 - k * 0.07
        fig.text(xa, yy, NAMES_SHORT.get(c, c), fontsize=12 if k == 0 else 10.5, color=INKc if k == 0 else SOFT,
                 fontweight="bold" if k == 0 else "normal", va="center")
        fig.text(xa + 0.125, yy, ">99.9%" if p > 0.999 else ("%.1f%%" % (100 * p)) if p >= 0.001 else "<0.1%", fontsize=12 if k == 0 else 10.5,
                 color="#2a9d8f" if k == 0 else SOFT, fontweight="bold" if k == 0 else "normal", va="center", ha="right")
    def bracket(xl, xr, text, col):
        y = yb - 0.045
        fig.add_artist(plt.Line2D([xl, xl, xr, xr], [y + 0.018, y, y, y + 0.018], transform=fig.transFigure, color=col, lw=2))
        fig.text((xl + xr) / 2, y - 0.04, text, ha="center", va="center", fontsize=11, color=col, fontweight="bold")
    bracket(xs0 + (W + gx), xs0 + (W + gx) + W, "The team's\nhand-made method", "#9b5d2e")
    bracket(xs0 + 2 * (W + gx), xs0 + 6 * (W + gx) + W, "Borrowed: learned from 1.2 million everyday photos, kept frozen", "#3d5a98")
    bracket(x, xa + 0.13, "Trained on the team's board pictures", "#2a9d8f")
    fig.text(0.025, 0.025, "Deep filters shown respond more to the %s than to the other four organs. 1,280 numbers: each scaled to its largest value over the five organs "
             "and sorted by the organ that turns it on most (36 x 36 grid).\nSession 5 photo %s; this session was never used in training." % (name.lower(), photo),
             fontsize=9, color=SOFT)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{out}.{ext}"), dpi=300, facecolor="white")
    plt.close(fig)
    print(out, photo, "filters", EDGE_F, f3, f10, fl, "own numbers", own, "top", [(c, round(float(p), 4)) for c, p in top])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "bw":
        main_bw()
    else:
        main()
