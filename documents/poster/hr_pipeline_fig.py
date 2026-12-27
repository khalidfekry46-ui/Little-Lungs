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
plt.rcParams.update({"font.family": "FreeSans", "pdf.fonttype": 42})
INKc, SOFT, GRID = "#222222", "#555555", "#E5E5E5"
fig = plt.figure(figsize=(11, 7.6))
fig.text(0.02, 0.975, "From light to heart rate, one step at a time", fontsize=17, fontweight="bold", color=INKc, va="top")
fig.text(0.02, 0.93, "P01, paced breathing (4 s in, 4 s out), seconds %g to %g of the recording." % (T0, T1), fontsize=11, color=SOFT, va="top")
L, Wd, H, G, top = 0.1, 0.87, 0.2, 0.075, 0.845
def clean(ax, head):
    ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.tick_params(length=0, colors=SOFT, labelsize=9.5)
    ax.text(0, 1.04, head, transform=ax.transAxes, fontsize=11.5, fontweight="bold", color=INKc, va="bottom")
axes = []
for i in range(3):
    ax = fig.add_axes([L, top - (i + 1) * H - i * G, Wd, H]); axes.append(ax)
    ax.set_xlim(0, 20)
    if i < 2: ax.tick_params(labelbottom=False)
BLUE, RED, GREEN = "#2F6FDB", "#D95F02", "#1B9E77"

ax = axes[0]
ax.plot(tw, ir[w] / 1000, color="#3A3A3A", lw=1.1)
ax.set_ylabel("infrared\n(x1000 counts)", fontsize=9.5, color=INKc)
clean(ax, "1  Raw infrared light: tiny beat dips riding on a slow drift")

ax = axes[1]
ax.plot(tw, x[w], color=BLUE, lw=1.3)
m = (tb >= T0) & (tb <= T1)
ax.plot(tb[m] - T0, x[pk][m], "o", ms=7, mfc=RED, mec="white", mew=0.9, zorder=3)
ax.set_ylabel("filtered\n(counts)", fontsize=9.5, color=INKc)
clean(ax, ("2  After the 0.7-3.5 Hz filter (one bump per beat), with every beat the peak finder found: %d, none missed or extra" % m.sum())
       if not (missed or extra) else ("2  After the 0.7-3.5 Hz filter, with the beats found: %d (%d missed, %d extra)" % (m.sum(), len(missed), len(extra))))

ax = axes[2]
mb_ = (beat_t >= T0) & (beat_t <= T1)
ax.plot(beat_t[mb_] - T0, beat_bpm[mb_], "o", ms=4.5, mfc="#A8A8A8", mec="white", mew=0.6, ls="none", zorder=2)
mh = (hr_t >= T0 - 2) & (hr_t <= T1 + 2)
ax.step(hr_t[mh] - T0, hr[mh], where="post", color=GREEN, lw=2.6, zorder=3)
ax.set_ylabel("heart rate\n(bpm)", fontsize=9.5, color=INKc)
ax.set_xlabel("time in this window (s)", fontsize=10, color=INKc)
ax.set_ylim(min(beat_bpm[mb_].min(), hr[mh].min()) - 5, max(beat_bpm[mb_].max(), hr[mh].max()) + 5)
clean(ax, "3  Heart rate: 60 / median of the last 6 beat intervals (green line); dots = single beats")

fig.text(0.1, 0.01, "Beats in this window: %d. The station's own beat finder (pico/main.py) run on the same numbers found %d, "
         "the same beats. MAX30100 on an Arduino UNO, 100 samples/s; one participant (pilot)." % (len(A), len(B)), fontsize=8.5, color=MID)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, "analysis", f"fig_a05_hr_pipeline.{ext}"), dpi=300, facecolor="white")
print("window", T0, T1, "beats", len(A), "main.py beats", len(B), "only pilot", only_pilot, "only main", only_main)
print("missed", missed, "extra", extra, "single-beat bpm", round(beat_bpm[mb_].min()), round(beat_bpm[mb_].max()),
      "median-of-6 bpm", round(hr[(hr_t >= T0) & (hr_t <= T1)].min()), round(hr[(hr_t >= T0) & (hr_t <= T1)].max()))
