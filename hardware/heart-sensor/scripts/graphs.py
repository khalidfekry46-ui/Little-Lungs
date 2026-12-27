"""
LITTLE LUNGS - graphs from the recordings (also works on the simulated files).

  pip install numpy scipy matplotlib     (once)
  python graphs.py raw rest_khalid.csv                   pulse wave + heart rate from the raw light signal
  python graphs.py raw rest_khalid.csv ref_khalid.csv    ... and compare with a pulse oximeter
  python graphs.py hr  hr_khalid.csv ref_khalid.csv      the library's bpm vs the pulse oximeter

ref file: two columns  time_s,ref_bpm  (oximeter number written down every 10 s, time from the start).
Each run saves PNG figures and prints the numbers for the poster.

How the heart rate is found from the raw light (the same idea as the Pico firmware):
 1. Blood in the fingertip absorbs infrared light, so every heart beat makes a small dip in the light.
 2. A band-pass filter (0.7-3.5 Hz = 42-210 bpm) removes the slow drift and fast noise.
 3. Each dip (flipped into a peak) at least 0.33 s after the last one is a beat.
 4. 60 / (time between two beats) = beats per minute for that beat.
 5. A beat more than 20% away from its neighbours is a movement error and is dropped.
"""
from __future__ import print_function, division
import sys, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def read(path, ncol=None):
    """Numbers only; skips the header, notes and "beat,..." lines. ncol keeps rows with that many columns."""
    rows = []
    with open(path) as f:
        for r in csv.reader(f):
            try:
                v = [float(x) for x in r]
            except ValueError:
                continue
            if v and (ncol is None or len(v) == ncol):
                rows.append(v)
    return np.array(rows)


def ref_at(ref, t):
    return np.interp(t, ref[:, 0], ref[:, 1]) if ref is not None else None


def compare(t, bpm, ref, name, label, sim=""):
    """Bland-Altman: for each reference reading, the sensor's bpm at that time."""
    tr, rr = ref[:, 0], ref[:, 1]
    ok = (tr >= t.min()) & (tr <= t.max())
    tr, rr = tr[ok], rr[ok]
    sv = np.interp(tr, t, bpm)
    d = sv - rr
    mean_d, sd = d.mean(), d.std(ddof=1) if len(d) > 1 else 0.0
    mae = np.abs(d).mean()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(t, bpm, color="#1565c0", label=label)
    ax[0].plot(tr, rr, "o", color="#c62828", label="pulse oximeter")
    ax[0].set(xlabel="time (s)", ylabel="heart rate (bpm)", title=sim + "Sensor vs reference")
    ax[0].legend(frameon=False)
    m = (sv + rr) / 2
    ax[1].scatter(m, d, color="#1565c0")
    for y, s in [(mean_d, "-"), (mean_d + 1.96 * sd, "--"), (mean_d - 1.96 * sd, "--")]:
        ax[1].axhline(y, ls=s, color="#555")
    ax[1].set(xlabel="mean of the two (bpm)", ylabel="sensor - oximeter (bpm)", title=sim + "Agreement (Bland-Altman)")
    fig.tight_layout(); fig.savefig(name + "_vs_oximeter.png", dpi=200); plt.close(fig)
    print("Compared with the reference at {} times: mean error {:+.1f} bpm, mean absolute error {:.1f} bpm, "
          "95% limits {:+.1f} to {:+.1f} bpm".format(len(d), mean_d, mae, mean_d - 1.96 * sd, mean_d + 1.96 * sd))


def tag(path):
    """Simulated files say so on every figure."""
    with open(path) as f:
        head = f.read(200)
    if "ILLUSTRATION" in head:
        return "ILLUSTRATION (not measured) "
    return "SIMULATED " if "SIMULATED" in head else ""


def raw(path, refpath=None):
    a = read(path, 3)
    t = (a[:, 0] - a[0, 0]) / 1000.0
    ir = a[:, 1]
    fs = 1 / np.median(np.diff(t))
    # The first seconds are the finger settling onto the sensor (light level still falling): leave out 5 s
    keep0 = t >= 5
    t, ir = t[keep0], ir[keep0]
    pi = None
    if np.median(ir) < 5000:
        print("Note: infrared is low; is a finger on the sensor?")
    b, c = butter(2, [0.7 / (fs / 2), 3.5 / (fs / 2)], btype="band")
    x = -filtfilt(b, c, ir)                         # dips become peaks
    pk, _ = find_peaks(x, distance=int(0.33 * fs), prominence=np.std(x) * 0.5)
    tb = t[pk]
    ibi = np.diff(tb)
    keep = (ibi > 0.33) & (ibi < 1.5)
    bpm_t, bpm = tb[1:][keep], 60 / ibi[keep]
    # 5. Movement makes false beats: drop any beat more than 20% away from the median of its 9 neighbours
    med = np.array([np.median(bpm[max(0, i - 4):i + 5]) for i in range(len(bpm))])
    good = np.abs(bpm - med) <= 0.2 * med
    print("Removed {} of {} beats as movement".format(np.sum(~good), len(bpm)))
    bpm_t, bpm = bpm_t[good], bpm[good]
    name = path.rsplit(".", 1)[0]

    fig, ax = plt.subplots(3, 1, figsize=(11, 8), sharex=False)
    ax[0].plot(t, ir, color="#555", lw=0.8)
    ax[0].set(ylabel="infrared (raw)", title="{}{}: raw infrared light ({:.0f} samples/s)".format(tag(path), name, fs))
    w = (t >= t[0] + 5) & (t <= t[0] + 15)
    ax[1].plot(t[w], x[w], color="#1565c0")
    ax[1].plot(t[pk][(t[pk] >= t[0] + 5) & (t[pk] <= t[0] + 15)], x[pk][(t[pk] >= t[0] + 5) & (t[pk] <= t[0] + 15)], "v", color="#c62828")
    ax[1].set(ylabel="filtered pulse wave", title="10 s of pulse wave after filtering, beats marked")
    ax[2].plot(bpm_t, bpm, ".-", color="#2e7d32")
    ax[2].set(xlabel="time (s)", ylabel="bpm", title="heart rate, beat by beat")
    fig.tight_layout(); fig.savefig(name + "_pulse.png", dpi=200); plt.close(fig)
    pi = 100 * np.percentile(x, 95) * 2 / np.median(ir)
    print("{}: {} beats in {:.0f} s (first 5 s left out), median {:.1f} bpm (range {:.0f}-{:.0f}); "
          "pulse size {:.2f}% of the light (perfusion index); saved {}_pulse.png".format(
          name, len(pk), t[-1] - t[0], np.median(bpm), bpm.min(), bpm.max(), pi, name))
    with open(name + "_beats.csv", "w") as f:
        f.write("time_s,bpm\n")
        for tt, bb in zip(bpm_t, bpm):
            f.write("{:.2f},{:.1f}\n".format(tt, bb))
    if refpath:
        sm = np.convolve(bpm, np.ones(5) / 5, mode="same")   # 5-beat average, like a pulse oximeter
        compare(bpm_t, sm, read(refpath, 2), name, "sensor (5-beat average)", tag(path))


def hr(path, refpath=None):
    a = read(path, 3)
    a = a[a[:, 1] > 0]                 # 0 = no beat found yet
    t = (a[:, 0] - a[0, 0]) / 1000.0
    name = path.rsplit(".", 1)[0]
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.plot(t, a[:, 1], color="#1565c0", label="heart rate (bpm)")
    ax.plot(t, a[:, 2], color="#2e7d32", label="SpO2 (%)")
    ax.set(xlabel="time (s)", title="{}{}: library output, once a second".format(tag(path), name)); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(name + "_hr.png", dpi=200); plt.close(fig)
    print("{}: median {:.1f} bpm, SpO2 median {:.0f}%".format(name, np.median(a[:, 1]), np.median(a[:, 2])))
    if refpath:
        compare(t, a[:, 1], read(refpath, 2), name, "MAX30100 library", tag(path))


if __name__ == "__main__":
    kind, path = sys.argv[1], sys.argv[2]
    ref = sys.argv[3] if len(sys.argv) > 3 else None
    (raw if kind == "raw" else hr)(path, ref)
