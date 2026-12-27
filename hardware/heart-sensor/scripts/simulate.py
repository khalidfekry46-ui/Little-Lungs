"""
LITTLE LUNGS - SIMULATED data in the same formats as the real recordings.

Use it to build and check the graphs, the analysis and the poster layout before the prototype is finished.
Every file and figure it makes says SIMULATED. Never report these numbers as results: replace them with
real recordings (the same graphs.py commands work on both).

  python simulate.py           -> sim_*.csv files and sim_*.png figures in this folder

What is modelled, and why it looks real:
 - Pulse wave: a fast rise and slower fall each beat, plus a smaller second bump (the dicrotic notch),
   a slow wander with breathing, sensor noise, and two short movement spikes. Heart rate drifts
   around 74 bpm and speeds up slightly when breathing in (respiratory sinus arrhythmia).
 - Pulse oximeter: the true rate averaged over 5 beats, rounded to whole numbers, every 10 s.
 - Belts: paced breathing 4 s in / 4 s out. Diaphragmatic: belly moves much more than chest.
   Thoracic: chest moves more. Values as the Pico sends them (0-1000).
 - Slider calibration: a straight line with small reading noise (a linear potentiometer).
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rng = np.random.default_rng(29336)
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
FS = 100


def pulse_shape(ph):
    """One beat, phase 0-1: systolic peak and a small dicrotic bump."""
    return np.exp(-((ph - 0.18) / 0.07) ** 2) + 0.35 * np.exp(-((ph - 0.48) / 0.08) ** 2)


def ppg(seconds=120, base=74.0):
    t = np.arange(0, seconds, 1 / FS)
    resp = np.sin(2 * np.pi * t / 4.5)                         # breathing ~13 per minute
    drift = np.cumsum(rng.normal(0, 0.02, t.size))
    drift -= np.linspace(drift[0], drift[-1], t.size)
    hr = base + 3 * resp + 4 * np.sin(2 * np.pi * t / 60) + drift  # bpm, varies like a real heart
    phase = np.cumsum(hr / 60 / FS)
    beat = pulse_shape(phase % 1)
    dc = 42000 + 600 * resp + 300 * np.sin(2 * np.pi * t / 37)
    ir = dc - 420 * beat + rng.normal(0, 25, t.size)
    red = 0.62 * dc - 300 * beat + rng.normal(0, 25, t.size)
    for start in (37.0, 88.0):                                 # finger moved twice
        k = (t > start) & (t < start + 1.2)
        ir[k] += rng.normal(0, 2500, k.sum()); red[k] += rng.normal(0, 2000, k.sum())
    beats_t = t[np.where(np.diff(np.floor(phase)) > 0)[0] + 1]
    return t, ir, red, hr, beats_t


def save_raw():
    t, ir, red, hr, beats_t = ppg()
    with open("sim_raw_rest.csv", "w") as f:
        f.write("# SIMULATED\nt_ms,ir,red\n")
        for a, b, c in zip(t, ir, red):
            f.write(f"{int(a*1000)},{int(b)},{int(c)}\n")
    ibi = np.diff(beats_t)
    with open("sim_ref_rest.csv", "w") as f:                  # oximeter every 10 s
        f.write("# SIMULATED\ntime_s,ref_bpm\n")
        for tt in np.arange(10, 120, 10):
            last5 = ibi[beats_t[1:] <= tt][-5:]
            f.write(f"{tt},{round(60 / last5.mean())}\n")
    with open("sim_hr_rest.csv", "w") as f:                    # like sketch 3 (library output)
        f.write("# SIMULATED\nt_ms,bpm,spo2\n")
        for s in range(1, 120):
            true = np.interp(s, t, hr)
            lib = 0 if s < 6 else true + rng.normal(0, 2.5) + (8 if 37 <= s <= 40 or 88 <= s <= 91 else 0)
            f.write(f"{s*1000},{lib:.1f},{0 if s < 6 else int(97 + rng.integers(-1, 2))}\n")


def belts():
    t = np.arange(0, 64, 1 / 50)
    pace = 0.5 - 0.5 * np.cos(2 * np.pi * t / 8)              # 4 s in, 4 s out
    out = {}
    for kind, (c_amp, a_amp) in {"diaphragmatic": (18, 85), "thoracic": (80, 20)}.items():
        c = 420 + c_amp * pace + rng.normal(0, 2, t.size)
        a = 510 + a_amp * pace + rng.normal(0, 2, t.size)
        out[kind] = (c, a)
        with open(f"sim_belts_{kind}.csv", "w") as f:
            f.write("# SIMULATED\nt_ms,chest,abd\n")
            for tt, cc, aa in zip(t, c, a):
                f.write(f"{int(tt*1000)},{cc:.1f},{aa:.1f}\n")
    fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for i, kind in enumerate(out):
        c, a = out[kind]
        ax[i].plot(t, c - c[:200].min(), color="#c62828", label="chest belt")
        ax[i].plot(t, a - a[:200].min(), color="#1565c0", label="abdomen belt")
        cs = np.ptp(c[:400]); as_ = np.ptp(a[:400])
        ax[i].set(xlabel="time (s)", title=f"SIMULATED {kind}: abdomen share {as_/(as_+cs):.2f}")
        ax[i].set_ylim(-5, 125)
        ax[i].legend(frameon=False, loc="upper left", ncol=2)
    ax[0].set_ylabel("belt movement (Pico units)")
    fig.tight_layout(); fig.savefig("sim_belts.png", dpi=200); plt.close(fig)


def slider_calibration():
    mm = np.arange(0, 61, 5)
    adc = 650 + mm * 1060 + rng.normal(0, 180, mm.size)
    k, b0 = np.polyfit(mm, adc, 1)
    r2 = 1 - np.sum((adc - (k * mm + b0)) ** 2) / np.sum((adc - adc.mean()) ** 2)
    with open("sim_calib.csv", "w") as f:
        f.write("# SIMULATED\nmm,adc_mean,adc_sd\n")
        for m, v in zip(mm, adc):
            f.write(f"{m},{v:.1f},{abs(rng.normal(60, 15)):.1f}\n")
    fig, ax = plt.subplots(figsize=(6, 4.2))
    ax.plot(mm, adc, "o", color="#1565c0")
    ax.plot(mm, k * mm + b0, color="#555")
    ax.set(xlabel="slider position (mm)", ylabel="Pico reading (0-65535)",
           title=f"SIMULATED slider calibration: {k:.0f} per mm, R² = {r2:.4f}")
    fig.tight_layout(); fig.savefig("sim_calibration.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    save_raw(); belts(); slider_calibration()
    print("Made sim_raw_rest.csv, sim_ref_rest.csv, sim_hr_rest.csv, sim_belts_*.csv, sim_calib.csv and sim_*.png (all SIMULATED)")
