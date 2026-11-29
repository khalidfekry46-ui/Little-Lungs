"""LITTLE LUNGS - P01 heart-sensor pilot: agreement with manual pulse counts, paced breathing, exercise recovery.

Run inside a folder that has P01_rest2.csv, P01_paced.csv, P01_exercise.csv and hand_counts.csv
(heart-sensor/data = real measurements, heart-sensor/illustration = made-up example numbers).
If the data files start with "# ILLUSTRATION", every figure is marked as an illustration, not measured data.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
OFF = 1.0   # stopwatch "go" ~1 s after the first saved sample

def load(f):
    a = np.loadtxt(f, delimiter=",", comments=("t", "#")); t = (a[:, 0] - a[0, 0]) / 1000; ir = a[:, 1]
    b, c = butter(2, [0.7 / 50, 3.5 / 50], btype="band"); x = -filtfilt(b, c, ir)
    pk, _ = find_peaks(x, distance=33, prominence=np.std(x) * 0.5)
    tb = t[pk]
    # split beats: an interval under 0.45 s (above 133 bpm, impossible at rest here) is a false extra beat
    keep = np.ones(len(tb), bool)
    for i in range(1, len(tb)):
        if tb[i] - tb[np.where(keep[:i])[0][-1]] < 0.45: keep[i] = False
    tb = tb[keep]
    ibi = np.diff(tb); tt = tb[1:]
    ok = (ibi > 0.45) & (ibi < 1.3)   # missed beats (gaps > 1.3 s) are not turned into a fake slow rate
    return t, tb, tt[ok], 60 / ibi[ok]

import csv
counts = {}
with open("hand_counts.csv") as fh:
    for r in csv.DictReader(fh):
        counts.setdefault(r["recording"], []).append(int(r["beats_in_window"]))
rec = {"rest": ("P01_rest2.csv", counts["P01_rest2"]), "paced": ("P01_paced.csv", counts["P01_paced"]),
       "exercise": ("P01_exercise.csv", counts["P01_exercise"])}
with open("P01_paced.csv") as fh:
    ILLU = fh.readline().startswith("# ILLUSTRATION")
TAG = "ILLUSTRATION (not measured data): " if ILLU else ""


def mark(fig):
    """Illustration figures get a large label so they can never be mistaken for measurements."""
    if ILLU:
        fig.text(0.5, 0.5, "ILLUSTRATION\nnot measured data", ha="center", va="center", fontsize=40,
                 color="#c62828", alpha=0.18, rotation=20, fontweight="bold")
        fig.text(0.99, 0.005, "Illustration of expected results only. Not real sensor readings.", ha="right",
                 va="bottom", fontsize=9, color="#c62828")

rows = []
for name, (f, ref) in rec.items():
    t, tb, tt, hr = load(f)
    for k, r in enumerate(ref):
        s = OFF + 30 * k
        n = ((tb >= s) & (tb < s + 30)).sum()
        rows.append((name, k, 2 * n, 2 * r))
print("window  sensor_bpm  counted_bpm  diff")
for r in rows: print(f"{r[0]:9s} {r[1]*30:3d}-{r[1]*30+30:3d}s  {r[2]:4d}  {r[3]:4d}  {r[2]-r[3]:+d}")
S = np.array([r[2] for r in rows]); R = np.array([r[3] for r in rows]); first = np.array([r[1] == 0 for r in rows])
for lab, m in [("all 8 windows", np.ones(len(S), bool)), ("without the first window of each recording", ~first)]:
    d = S[m] - R[m]
    print(f"{lab}: mean diff {d.mean():+.1f} bpm, mean abs {np.abs(d).mean():.1f}, SD {d.std(ddof=1):.1f}, n={m.sum()}")

# Figure 1: agreement
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.6))
col = {"rest": "#1565c0", "paced": "#2e7d32", "exercise": "#c62828"}
for (name, k, s, r) in rows:
    ax[0].scatter(r, s, s=70, color=col[name], marker="o" if k else "s", edgecolor="k", lw=0.5,
                  label=None)
lim = [60, 100]
ax[0].plot(lim, lim, color="#555", lw=1); ax[0].set(xlim=lim, ylim=lim, xlabel="pulse counted by hand (bpm)",
              ylabel="MAX30100 sensor (bpm)", title="Sensor vs hand count, 30-s windows")
for n, c in col.items(): ax[0].scatter([], [], color=c, label=n)
ax[0].scatter([], [], marker="s", color="w", edgecolor="k", label="first window (counter starting)")
ax[0].legend(frameon=False, fontsize=9, loc="upper left")
m = (S + R) / 2; d = S - R
ax[1].scatter(m[~first], d[~first], s=70, color="#555", edgecolor="k", lw=0.5, label="later windows")
ax[1].scatter(m[first], d[first], s=70, marker="s", color="w", edgecolor="k", label="first windows")
md, sd = d[~first].mean(), d[~first].std(ddof=1)
for y, ls in [(md, "-"), (md + 1.96 * sd, "--"), (md - 1.96 * sd, "--")]: ax[1].axhline(y, ls=ls, color="#555", lw=1)
ax[1].set(xlabel="mean of the two (bpm)", ylabel="sensor - hand count (bpm)",
          title="Agreement (Bland-Altman, lines from later windows)"); ax[1].legend(frameon=False, fontsize=9)
fig.suptitle(TAG + ("Example: sensor vs manual pulse count" if ILLU else "Pilot, one participant (P01): sensor vs manual radial pulse count"), fontsize=12, color="#c62828" if ILLU else "k")
fig.tight_layout(); mark(fig); fig.savefig("P01_agreement.png", dpi=200); plt.close(fig)

# Figure 2: heart rate follows the breathing during paced breathing
fig, ax = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
for i, (name, lab) in enumerate([("rest", "normal breathing (rest)"), ("paced", "paced breathing, 4 s in / 4 s out")]):
    t, tb, tt, hr = load(rec[name][0]); w = tt >= 5
    ax[i].plot(tt[w], hr[w], ".-", color=col[name]); ax[i].set(ylabel="heart rate (bpm)", title=TAG + lab, ylim=(55, 105))
ax[1].set_xlabel("time (s)")
fig.tight_layout(); mark(fig); fig.savefig("P01_paced_vs_rest.png", dpi=200); plt.close(fig)

# spectrum: share of heart-rate variation at the breathing rhythm
def spec(name):
    t, tb, tt, hr = load(rec[name][0]); tg = np.arange(6, t[-1] - 1, 0.25)
    h = np.interp(tg, tt, hr); h -= h.mean(); F = np.fft.rfftfreq(len(h), 0.25)
    P = np.abs(np.fft.rfft(h * np.hanning(len(h)))) ** 2
    band = (F >= 0.10) & (F < 0.16); tot = (F > 0.03) & (F < 0.5)
    return F, P, P[band].sum() / P[tot].sum(), h.std(), F[tot][np.argmax(P[tot])]
fig, ax = plt.subplots(figsize=(7.5, 4))
for name in ["rest", "paced"]:
    F, P, share, sdv, pkf = spec(name)
    ax.plot(F, P / P[(F > 0.03)].max(), color=col[name], label=f"{name}: {100*share:.0f}% at the paced rhythm, peak every {1/pkf:.1f} s")
    print(f"{name}: heart-rate SD {sdv:.1f} bpm, {100*share:.0f}% of variation at 0.10-0.16 Hz, peak period {1/pkf:.1f} s")
ax.axvspan(0.10, 0.16, color="#2e7d32", alpha=0.1)
ax.set(xlim=(0, 0.5), xlabel="rhythm of the heart-rate change (cycles per second)", ylabel="relative strength",
       title=TAG + "Paced breathing makes the heart rate swing with each breath"); ax.legend(frameon=False, fontsize=9)
fig.tight_layout(); mark(fig); fig.savefig("P01_breathing_rhythm.png", dpi=200); plt.close(fig)

# Figure 3: after exercise
t, tb, tt, hr = load(rec["exercise"][0])
fig, ax = plt.subplots(figsize=(11, 4))
ax.plot(tt, hr, ".", color="#c62828", alpha=0.5, label="sensor, beat by beat")
sm = np.convolve(hr, np.ones(9) / 9, mode="same"); ax.plot(tt[4:-4], sm[4:-4], color="#c62828", lw=2, label="sensor, 9-beat average")
for k, r in enumerate(rec["exercise"][1]):
    ax.plot([OFF + 30 * k, OFF + 30 * k + 30], [2 * r] * 2, color="k", lw=3, label="hand count (30 s)" if k == 0 else None)
ax.set(xlabel="time after starting to record (s)", ylabel="heart rate (bpm)", title=TAG + ("After exercise (example)" if ILLU else "After 30 jumping jacks (P01)"))
ax.legend(frameon=False); fig.tight_layout(); mark(fig); fig.savefig("P01_exercise_recovery.png", dpi=200); plt.close(fig)
print("first 10 s sensor bpm:", round(np.median(hr[tt < 11]), 1), " 100-120 s:", round(np.median(hr[tt > 100]), 1))
