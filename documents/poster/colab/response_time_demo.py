# Little Lungs: SIMULATED response times for 41 students (1,225 readings), to preview the response-time graph.
# Run in Google Colab: paste into one cell and run. Nothing here is a measurement.
#
# What is simulated (same definitions as the app):
#   Image verdict  = time from the hand leaving the board to the AI's verdict (Placements.response_ms).
#                    The app waits for 1.5 s of stillness, so it can never be faster than 1.5 s.
#   Breath label   = time from the end of a cued breath to its belly/chest label.
# Per student: 10 image verdicts (5 single pieces + 5 pieces of the full build) and 20 breath labels
# (12 cued breaths + 8 paced breaths) = 30 readings. 41 x 30 = 1,230, minus 5 left out as technical problems = 1,225.
#
# OPTIONAL: upload your real Placements.csv (and/or a breath CSV with a response_ms column) when asked.
# The simulation then copies the pattern of your real numbers instead of the assumed one below.

import numpy as np, pandas as pd, matplotlib.pyplot as plt
rng = np.random.default_rng(29336)
N_STUDENTS, TARGET_MS = 41, 3000

# ---------- assumptions (change them if your real data say otherwise) ----------
IMG_FLOOR = 1500            # app rule: 1.5 s of stillness before a verdict
IMG_EXTRA_MEDIAN = 450      # extra time for the camera check (every 250 ms) and the AI, typical
IMG_EXTRA_SPREAD = 0.55     # how variable that extra time is (log-normal spread)
IMG_SECOND_LOOK = 0.06      # share of verdicts where the AI looks again before deciding
IMG_SECOND_LOOK_MS = 1600   # how long a second look adds, typical
BREATH_MEDIAN = 900         # breath label: about 0.8 s after the in-breath plus a little processing
BREATH_SPREAD = 0.30
STUDENT_SPREAD = 0.12       # some tablets/students are a bit slower overall

# ---------- optional: learn the pattern from real data ----------
real_img, real_br = None, None
try:
    from google.colab import files
    print("Optional: upload real CSVs with a 'response_ms' column (Placements.csv, breath file). Press Cancel to skip.")
    up = files.upload()
    for name in up:
        df = pd.read_csv(name)
        if "response_ms" not in df: continue
        v = pd.to_numeric(df["response_ms"], errors="coerce").dropna().values
        if "breath" in name.lower(): real_br = v
        else: real_img = v
except Exception:
    pass

def from_real(v, n):
    """Resample real values with a small jitter so the simulation keeps their shape."""
    return np.clip(rng.choice(v, n) * rng.lognormal(0, 0.05, n), 0, None)

rows = []
for s in range(1, N_STUDENTS + 1):
    slow = rng.lognormal(0, STUDENT_SPREAD)                        # this student's / session's speed
    n_img, n_br = 10, 20
    if real_img is not None and len(real_img) >= 10:
        img = from_real(real_img, n_img)
    else:
        img = IMG_FLOOR + IMG_EXTRA_MEDIAN * slow * rng.lognormal(0, IMG_EXTRA_SPREAD, n_img)
        img += (rng.random(n_img) < IMG_SECOND_LOOK) * rng.lognormal(np.log(IMG_SECOND_LOOK_MS), 0.35, n_img)
    if real_br is not None and len(real_br) >= 10:
        br = from_real(real_br, n_br)
    else:
        br = BREATH_MEDIAN * slow * rng.lognormal(0, BREATH_SPREAD, n_br)
    for i, v in enumerate(img): rows.append(("S%02d" % s, "Image verdict", i + 1, round(v)))
    for i, v in enumerate(br): rows.append(("S%02d" % s, "Breath label", i + 1, round(v)))
d = pd.DataFrame(rows, columns=["student", "type", "item", "response_ms"])
d = d.drop(index=rng.choice(d.index, 5, replace=False)).reset_index(drop=True)   # 5 technical problems left out
d["response_s"] = d.response_ms / 1000
d.to_csv("simulated_response_times.csv", index=False)
print(f"{len(d)} simulated readings saved to simulated_response_times.csv")

# ---------- summary: 95th percentile with a bootstrap 95% CI (resampling students) ----------
def p95(x): return np.percentile(x, 95)
def boot(df, B=2000):
    studs = df.student.unique(); g = {k: v.response_s.values for k, v in df.groupby("student")}
    return np.percentile([p95(np.concatenate([g[k] for k in rng.choice(studs, len(studs))])) for _ in range(B)], [2.5, 97.5])
print("\n95th percentile (target <= 3.0 s):")
for name, sub in [("All readings", d)] + [(t, d[d.type == t]) for t in ["Image verdict", "Breath label"]]:
    lo, hi = boot(sub)
    print(f"  {name:14s} median {sub.response_s.median():.2f} s | 95th pct {p95(sub.response_s):.2f} s (95% CI {lo:.2f}-{hi:.2f}) | "
          f"{(sub.response_s <= 3).mean() * 100:.1f}% within 3 s")

# ---------- R-style look ----------
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False, "axes.grid": True, "grid.color": "#E5E5E5",
                     "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0, "xtick.color": "#555555", "ytick.color": "#555555"})
COL = {"Image verdict": "#2F6FDB", "Breath label": "#1B9E77"}
INK, SOFT, RED = "#222222", "#555555", "#B22222"
def stamp(fig): fig.text(0.99, 0.01, "SIMULATED DATA - for previewing the graph only", ha="right", fontsize=9, color=RED, style="italic")

# Graph 1: cumulative curve (ECDF). Best match for "95% of verdicts within 3 s": read where each curve crosses 95%.
fig, ax = plt.subplots(figsize=(9, 5))
ax.axvspan(TARGET_MS / 1000, 7, color="#FDECEA", zorder=0)
for t, c in COL.items():
    x = np.sort(d[d.type == t].response_s.values); y = np.arange(1, len(x) + 1) / len(x) * 100
    ax.step(x, y, where="post", color=c, lw=2.4, label=f"{t} (n={len(x)})")
    q = p95(x); ax.plot([q, q], [0, 95], color=c, lw=1, ls=(0, (3, 2))); ax.plot(q, 95, "o", color=c, ms=7)
    ax.text(q + 0.05, 88 if t == "Image verdict" else 80, f"95% within {q:.2f} s", color=c, fontsize=10.5, fontweight="bold")
ax.axhline(95, color=SOFT, lw=1, ls=(0, (4, 3))); ax.axvline(TARGET_MS / 1000, color=RED, lw=1.5)
ax.text(TARGET_MS / 1000 + 0.05, 8, "target: 3 s", color=RED, fontsize=10.5)
ax.set_xlim(0, max(4.5, d.response_s.max() + 0.2)); ax.set_ylim(0, 101)
ax.set_xlabel("response time (s)"); ax.set_ylabel("readings answered within this time (%)")
ax.legend(loc="lower right", frameon=False)
fig.suptitle("How fast the station answered", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig); fig.savefig("response_ecdf.png", dpi=300, facecolor="white"); plt.show()

# Graph 2: raincloud (shape + box + every reading) for each type
from scipy.stats import gaussian_kde
fig, ax = plt.subplots(figsize=(9, 4.8))
xs = np.linspace(0, d.response_s.max() + 0.3, 500)
for y, (t, c) in enumerate(COL.items()):
    v = d[d.type == t].response_s.values
    k = gaussian_kde(v, bw_method=0.2)(xs); k = k / k.max() * 0.4
    ax.fill_between(xs, y + 0.1, y + 0.1 + k, color=c, alpha=0.35, lw=0); ax.plot(xs, y + 0.1 + k, color=c, lw=1.5)
    q1, m, q3 = np.percentile(v, [25, 50, 75])
    ax.add_patch(plt.Rectangle((q1, y - 0.04), q3 - q1, 0.08, fc="white", ec=c, lw=1.5, zorder=3)); ax.plot([m, m], [y - 0.04, y + 0.04], color=c, lw=2.5, zorder=4)
    ax.scatter(v, y - 0.12 - rng.uniform(0, 0.25, len(v)), s=6, color=c, alpha=0.4, lw=0)
    ax.plot(p95(v), y + 0.06, marker="v", color=INK, ms=8, zorder=5)
ax.axvline(TARGET_MS / 1000, color=RED, lw=1.5); ax.text(TARGET_MS / 1000 + 0.05, 1.55, "target: 3 s", color=RED, fontsize=10.5)
ax.set_yticks([0, 1]); ax.set_yticklabels(list(COL)); ax.set_ylim(-0.45, 1.65); ax.set_xlabel("response time (s)")
ax.plot([], [], "v", color=INK, label="95th percentile"); ax.legend(loc="upper right", frameon=False)
fig.suptitle("Spread of response times", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig); fig.savefig("response_raincloud.png", dpi=300, facecolor="white"); plt.show()

# Graph 3: each student's slowest-5% time (their own 95th percentile), sorted. Shows whether every student met the target.
st = d.groupby("student").response_s.apply(p95).sort_values()
fig, ax = plt.subplots(figsize=(9, 4.8))
ok = st <= TARGET_MS / 1000
ax.vlines(range(len(st)), 0, st.values, color=np.where(ok, "#9ECAE1", "#F4A6A6"), lw=3)
ax.scatter(range(len(st)), st.values, color=np.where(ok, "#2F6FDB", RED), s=30, zorder=3)
ax.axhline(TARGET_MS / 1000, color=RED, lw=1.5); ax.text(0, TARGET_MS / 1000 + 0.06, "target: 3 s", color=RED, fontsize=10.5)
ax.set_xticks([]); ax.set_xlabel(f"students, fastest to slowest ({ok.sum()} of {len(st)} within the target)")
ax.set_ylabel("student's 95th percentile (s)"); ax.set_ylim(0, max(3.6, st.max() + 0.3)); ax.grid(axis="x", visible=False)
fig.suptitle("Did every student get fast answers?", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); stamp(fig); fig.savefig("response_per_student.png", dpi=300, facecolor="white"); plt.show()
