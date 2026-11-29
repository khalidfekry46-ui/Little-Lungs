"""
LITTLE LUNGS - ILLUSTRATION files (made-up example numbers, NOT measurements).

Writes heart-sensor/illustration/: P01_rest2.csv, P01_paced.csv, P01_exercise.csv (same format as the real
recordings, first line "# ILLUSTRATION ...") and hand_counts.csv, using the example heart rates the team
chose to show what the final results are expected to look like. analyze_p01.py then marks every figure
"ILLUSTRATION - not measured data". The real recordings in heart-sensor/data are not touched.

  cd heart-sensor/illustration && py ../scripts/make_illustration.py && py ../scripts/analyze_p01.py
"""
import numpy as np

rng = np.random.default_rng(7)
FS, START = 100, 1.0                     # 100 samples/s; counting windows start 1 s after the first sample
# example values (bpm per 30-s window) chosen by the team for the illustration
SENSOR = {"P01_rest2": [82, 84], "P01_paced": [74, 74], "P01_exercise": [94, 92, 90, 92]}
HAND = {"P01_rest2": [82, 84], "P01_paced": [74, 74], "P01_exercise": [98, 94, 92, 90]}
LENGTH = {"P01_rest2": 65, "P01_paced": 64, "P01_exercise": 122}


def beat_times(name):
    """Beat times with exactly bpm/2 beats in each 30-s counting window; paced breathing adds an 8-s swing."""
    out, t0 = [], 0.0
    windows = SENSOR[name]
    # before the first window: same rate as window 1
    for k, bpm in enumerate(windows):
        s, e, n = START + 30 * k, START + 30 * k + 30, bpm // 2
        tt = np.linspace(s, e, 3000, endpoint=False)
        if name == "P01_paced":
            rate = 1 + 0.27 * np.sin(2 * np.pi * (tt - 1.0) / 8.0) + 0.05 * np.sin(2 * np.pi * tt / 23)  # faster on each breath in
        else:
            rate = 1 + 0.04 * np.sin(2 * np.pi * tt / 17) + rng.normal(0, 0.02, tt.size).cumsum() * 0.002
        ph = np.cumsum(rate); ph = ph / ph[-1] * n                         # exactly n beats in the window
        for i in range(n):
            out.append(tt[np.searchsorted(ph, i + 0.5)])
    out = np.array(out)
    first = np.diff(out[:2])[0]
    pre = np.arange(out[0] - first, 0, -first)[::-1]
    post_n = int((LENGTH[name] - out[-1]) / first)
    post = out[-1] + first * np.arange(1, post_n + 1)
    return np.concatenate([pre, out, post])


def ppg(name, beats):
    t = np.arange(0, LENGTH[name], 1 / FS)
    idx = np.searchsorted(beats, t, side="right") - 1
    ok = (idx >= 0) & (idx < len(beats) - 1)
    ph = np.zeros_like(t)
    ph[ok] = (t[ok] - beats[idx[ok]]) / (beats[idx[ok] + 1] - beats[idx[ok]])
    shape = np.exp(-((ph - 0.18) / 0.07) ** 2) + 0.15 * np.exp(-((ph - 0.42) / 0.07) ** 2)
    shape[~ok] = 0
    breath = np.sin(2 * np.pi * t / (8.0 if name == "P01_paced" else 4.5))
    dc = 24000 + 120 * breath - 600 * np.exp(-t / 2)
    ir = dc - 260 * shape + rng.normal(0, 6, t.size)
    red = 44500 + 200 * breath - 330 * shape + rng.normal(0, 8, t.size)
    with open(name + ".csv", "w") as f:
        f.write("# ILLUSTRATION - made-up example data, not measured\n")
        for a, b, c in zip(t, ir, red):
            f.write(f"{int(481 + a * 1000)},{int(b)},{int(c)}\n")


for name in SENSOR:
    ppg(name, beat_times(name))
with open("hand_counts.csv", "w") as f:
    f.write("recording,window,start_s,end_s,beats_in_window,cumulative_as_written,note\n")
    for name, vals in HAND.items():
        for k, bpm in enumerate(vals):
            f.write(f"{name},{k + 1},{30 * k},{30 * k + 30},{bpm // 2},,ILLUSTRATION - example value, not counted\n")
print("Illustration files written (not measured data).")
