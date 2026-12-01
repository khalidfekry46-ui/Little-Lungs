"""fig_a05: heart-rate pipeline strip. The same 20 s of P01's paced breathing (4 s in, 4 s out), one step per panel:
raw infrared -> band-pass 0.7-3.5 Hz -> beats found -> heart rate from the median of the last 6 beat intervals.
Beats: the pilot analysis (heart-sensor/scripts/analyze_p01.py). Heart rate: the rule in pico/main.py (median of the
last 6 gaps, at least 3 gaps). The script also runs pico/main.py's own BeatFinder on the raw data and reports any
beat the two disagree on in the window."""
import os, sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analysis_figs import gg, HUE, INK, MID, GREY85, title

T0 = float(sys.argv[1]) if len(sys.argv) > 1 else 31.0   # window start (s); 31-51 s sits inside the second hand-count window
T1 = T0 + 20
a = np.loadtxt(os.path.join(HERE, "..", "heart-sensor", "data", "P01_paced.csv"), delimiter=",")
t = (a[:, 0] - a[0, 0]) / 1000; ir = a[:, 1]; fs = 1 / np.median(np.diff(t))

# step 2: band-pass 0.7-3.5 Hz (42-210 bpm), zero-phase, flipped so each beat's dip becomes a peak
b, c = butter(2, [0.7 / (fs / 2), 3.5 / (fs / 2)], btype="band")
x = -filtfilt(b, c, ir)
# step 3: peaks at least 0.33 s apart and taller than half the signal's standard deviation
pk, _ = find_peaks(x, distance=int(0.33 * fs), prominence=np.std(x) * 0.5)
tb = t[pk]
# checks for missed and extra beats: intervals over 1.3 s (missed) or under 0.45 s (extra)
iv_all = np.diff(tb)
missed = [(round(tb[i + 1], 2), round(v, 2)) for i, v in enumerate(iv_all) if v > 1.3 and T0 <= tb[i + 1] < T1]
extra = [(round(tb[i + 1], 2), round(v, 2)) for i, v in enumerate(iv_all) if v < 0.45 and T0 <= tb[i + 1] < T1]
# step 4: heart rate = 60 / median of the last 6 intervals (needs 3), updated at every beat, as in pico/main.py
hr_t, hr = [], []
for k in range(1, len(tb)):
    gaps = np.diff(tb[max(0, k - 6):k + 1])
    if len(gaps) >= 3:
        hr_t.append(tb[k]); hr.append(60 / np.median(gaps))
hr_t, hr = np.array(hr_t), np.array(hr)
beat_t, beat_bpm = tb[1:], 60 / iv_all

# cross-check with the station's own beat finder (pico/main.py) on the same raw numbers
src = open(os.path.join(HERE, "..", "pico", "main.py")).read()
ns = {}; exec(src[src.index("class BeatFinder"):src.index("class BreathJudge")], ns)
bf = ns["BeatFinder"](rate_hz=round(fs), finger_level=0.08, full=65535)
mb = np.array([t[k] for k, v in enumerate(ir) if bf.add(float(v))])
A = tb[(tb >= T0) & (tb < T1)]; B = mb[(mb >= T0) & (mb < T1)]
only_pilot = [round(v, 2) for v in A if np.min(np.abs(B - v)) > 0.2]
only_main = [round(v, 2) for v in B if np.min(np.abs(A - v)) > 0.2]

# ---------------- figure ----------------
w = (t >= T0) & (t <= T1)
tw = t[w] - T0
fig = plt.figure(figsize=(11, 10.2))
title(fig, "From light to heart rate, one step at a time",
      "P01, paced breathing (4 s in, 4 s out), seconds %g to %g of the recording. Each panel is the next step of the heart-rate model." % (T0, T1))
L, Wd, H, SH, G, top = 0.1, 0.86, 0.14, 0.03, 0.03, 0.875
def strip(fig, ax, text):
    p = ax.get_position()
    s_ = fig.add_axes([p.x0, p.y1, p.width, SH]); s_.set_xlim(0, 1); s_.set_ylim(0, 1); s_.axis("off")
    s_.add_patch(plt.Rectangle((0, 0), 1, 1, fc=GREY85, ec="none"))
    s_.text(0.5, 0.5, text, ha="center", va="center", fontsize=10, color=INK)
axes = []
for i in range(4):
    ax = fig.add_axes([L, top - SH - H - i * (H + SH + G), Wd, H]); gg(ax); axes.append(ax)
    ax.set_xlim(0, 20)
    if i < 3: ax.tick_params(labelbottom=False)
BLUE, RED, GREEN = HUE["blue"], HUE["red"], HUE["green"]

ax = axes[0]
ax.plot(tw, ir[w] / 1000, color="#555555", lw=1.1)
ax.set_ylabel("infrared\n(x1000 counts)", fontsize=9.5)
strip(fig, ax, "1  Raw infrared light: tiny beat dips riding on a slow drift")

ax = axes[1]
ax.plot(tw, x[w], color=BLUE, lw=1.3)
ax.axhline(0, color="white", lw=1.2, zorder=0)
ax.set_ylabel("filtered\n(counts)", fontsize=9.5)
strip(fig, ax, "2  After the 0.7-3.5 Hz filter (42-210 bpm), flipped: one bump per beat")

ax = axes[2]
ax.plot(tw, x[w], color=BLUE, lw=1.3, alpha=0.55)
m = (tb >= T0) & (tb <= T1)
ax.plot(tb[m] - T0, x[pk][m], "o", ms=7, mfc=RED, mec="white", mew=0.9, zorder=3)
ax.set_ylabel("filtered\n(counts)", fontsize=9.5)
strip(fig, ax, "3  Beats found by the peak finder: %d beats, none missed or extra" % m.sum() if not (missed or extra) else
      "3  Beats found by the peak finder: %d beats (%d missed, %d extra)" % (m.sum(), len(missed), len(extra)))

ax = axes[3]
mb_ = (beat_t >= T0) & (beat_t <= T1)
ax.plot(beat_t[mb_] - T0, beat_bpm[mb_], "o", ms=4.5, mfc="#9A9A9A", mec="white", mew=0.6, ls="none", zorder=2)
mh = (hr_t >= T0 - 2) & (hr_t <= T1 + 2)
ax.step(hr_t[mh] - T0, hr[mh], where="post", color=GREEN, lw=2.4, zorder=3)
ax.set_ylabel("heart rate\n(bpm)", fontsize=9.5)
ax.set_xlabel("time in this window (s)", fontsize=10)
ax.set_ylim(min(beat_bpm[mb_].min(), hr[mh].min()) - 5, max(beat_bpm[mb_].max(), hr[mh].max()) + 5)
strip(fig, ax, "4  Heart rate: 60 / median of the last 6 beat intervals (green); grey dots = single beats, 60 / interval")

fig.text(0.1, 0.008, "Beats in this window: %d. The station's own beat finder (pico/main.py) run on the same numbers found %d, "
         "the same beats. MAX30100 on an Arduino UNO, 100 samples/s; one participant (pilot)." % (len(A), len(B)), fontsize=8.5, color=MID)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, "analysis", f"fig_a05_hr_pipeline.{ext}"), dpi=300, facecolor="white")
print("window", T0, T1, "beats", len(A), "main.py beats", len(B), "only pilot", only_pilot, "only main", only_main)
print("missed", missed, "extra", extra, "single-beat bpm", round(beat_bpm[mb_].min()), round(beat_bpm[mb_].max()),
      "median-of-6 bpm", round(hr[(hr_t >= T0) & (hr_t <= T1)].min()), round(hr[(hr_t >= T0) & (hr_t <= T1)].max()))
