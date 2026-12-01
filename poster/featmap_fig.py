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
from methods_figs import INK, MID, GREY85, title
from common import read_session_zip, MNET_PATH, MNET_MEAN, MNET_STD

ZIPS = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/ll-data/zips"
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


EDGE_F, COLOUR_F = 3, 30   # layer-1 filters shown: one edge detector and one colour/brightness detector


def main():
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
    E = [edges(img) for _, img, _ in ex]
    n = len(ex)

    # Block 3: one filter, the same for every organ (early filters are general: they fire on every piece)
    import cv2
    B3 = np.stack(acts["342"])                          # organs x filters x 56 x 56
    pad = np.stack([cv2.resize((np.abs(img.astype(int) - 128).sum(2) < 3).astype(np.uint8), (56, 56), interpolation=cv2.INTER_NEAREST) > 0 for _, img, _ in ex])
    inside = np.stack([B3[i][:, ~pad[i]].mean(1) for i in range(n)])
    outside = np.stack([B3[i][:, pad[i]].mean(1) if pad[i].any() else np.zeros(B3.shape[1]) for i in range(n)])
    f3 = int(np.argmax((inside - outside).min(0)))      # fires on every piece, not on the grey border
    # Block 10 and the last layer: for each organ, the filter that prefers that organ most over the others
    def specific(t):
        M = np.stack(acts[t]).mean(axis=(2, 3))         # organs x filters
        top = M.max(0) + 1e-6
        out = []
        for i in range(n):
            other = np.delete(M, i, 0).max(0)
            sc = (M[i] - other) / top * (M[i] > np.percentile(M, 50))
            out.append(int(np.argmax(sc)))
        return out
    f10, flast = specific("406"), specific("463")

    # the 1,280 numbers: each number scaled by its largest value over the five organs, then grouped by the organ
    # that turns it on most, so each organ's own group shows up as a bright band
    V = np.clip(np.stack(vecs), 0, None)
    R = V / (V.max(0) + 1e-6)
    pref = R.argmax(0); strength = R.max(0) - np.sort(R, 0)[-2]
    order = np.lexsort((-strength, pref))
    groups = [int((pref == i).sum()) for i in range(n)]

    cols = [("Zone picture", "224 x 224, colour"), ("Hand-made edges", "brightness change"),
            ("Layer 1: edge filter", "#%d of 32, 112 x 112" % EDGE_F), ("Layer 1: colour filter", "#%d of 32, 112 x 112" % COLOUR_F),
            ("Block 3", "#%d of 144, 56 x 56" % f3), ("Block 10", "this organ's filter, 14 x 14"),
            ("Last layer", "this organ's filter, 7 x 7"), ("1,280 numbers", "grouped by preferred organ")]
    nc = len(cols)
    H = 2.0 * n + 1.9
    fig = plt.figure(figsize=(14.5, H))
    title(fig, "What the camera AI sees at each depth of MobileNetV2",
          None, y=0.995)
    fig.text(0.01, 1 - 0.62 / H, "One real Session 5 picture per organ. White = strong response, black = none. "
             "Early filters fire on every piece (general edges and colours); deep filters fire for one organ only.",
             ha="left", va="top", fontsize=10.5, color=MID)
    top, left, cw, gap = 1 - 1.55 / H, 0.075, 0.918 / nc, 0.005
    rh = (top - 0.35 / H) / n
    for j, (c, sub) in enumerate(cols):
        sx = fig.add_axes([left + j * cw + gap / 2, top + 0.002, cw - gap, 0.42 / H])
        sx.axis("off"); sx.add_patch(plt.Rectangle((0, 0), 1, 1, fc=GREY85, ec="none", transform=sx.transAxes))
        sx.text(0.5, 0.65, c, ha="center", va="center", fontsize=9.3, color=INK, transform=sx.transAxes)
        sx.text(0.5, 0.24, sub, ha="center", va="center", fontsize=7, color=MID, transform=sx.transAxes)
    rng = lambda arr, q=99.5: (np.percentile(arr, 100 - q), np.percentile(arr, q))
    L1 = np.stack(acts["317"])
    e_lo, e_hi = rng(L1[:, EDGE_F]); c_lo, c_hi = rng(L1[:, COLOUR_F])
    b3_hi = np.percentile(np.stack(acts["342"])[:, f3], 99.5)
    ehi = np.percentile(np.stack(E), 99.5)
    for i, (name, img, photo) in enumerate(ex):
        y = top - (i + 1) * rh
        fig.text(left - 0.006, y + rh / 2, name, ha="right", va="center", fontsize=10.5, color=INK)
        a10, al = acts["406"][i][f10[i]], acts["463"][i][flast[i]]
        panels = [(img, None, None, None), (E[i], 0, ehi, None),
                  (L1[i, EDGE_F], e_lo, e_hi, None), (L1[i, COLOUR_F], c_lo, c_hi, None),
                  (acts["342"][i][f3], 0, b3_hi, None),
                  (a10, 0, max(np.stack(acts["406"])[:, f10[i]].max(), 1e-6), "#%d" % f10[i]),
                  (al, 0, max(np.stack(acts["463"])[:, flast[i]].max(), 1e-6), "#%d" % flast[i]),
                  (np.concatenate([R[i][order], np.full(36 * 36 - R.shape[1], np.nan)]).reshape(36, 36), 0, 1, None)]
        for j, (p, lo, h, tag) in enumerate(panels):
            ax = fig.add_axes([left + j * cw + gap / 2, y + gap, cw - gap, rh - 2 * gap])
            if lo is None: ax.imshow(p)
            else: ax.imshow(p, cmap="gray", vmin=lo, vmax=h, interpolation="nearest")
            if tag: ax.text(0.04, 0.95, tag, transform=ax.transAxes, ha="left", va="top", fontsize=7.5, color="white")
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values(): sp.set_color(MID); sp.set_linewidth(0.5)
            ax.set_aspect("equal")
    fig.text(0.01, 0.006, "Block 10 and last layer: for each organ, the filter that fires most for it compared with the other four (filter number in the corner), "
             "on the same scale in every row. 1,280 numbers: the last layer averaged over its 7 x 7 grid; "
             "each number scaled to its largest value over the five organs, then sorted by the organ it prefers (36 x 36 grid, last 16 cells empty).",
             fontsize=7.3, color=MID, wrap=True)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig_a04_what_the_ai_sees.{ext}"), dpi=300, facecolor="white")
    plt.close(fig)
    Vn = np.stack(vecs); Vn = Vn / np.linalg.norm(Vn, axis=1, keepdims=True)
    print("photos:", [p for _, _, p in ex]); print("block3", f3, "block10", f10, "last", flast, "groups", groups)
    print("cosine similarity between organs:\n", np.round(Vn @ Vn.T, 2))


if __name__ == "__main__":
    main()
