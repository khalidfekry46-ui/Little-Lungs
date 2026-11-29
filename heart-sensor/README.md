# Heart sensor pilot (MAX30100 on an Arduino UNO): data, methods and results

This folder holds everything needed to remake or extend the heart-sensor graphs. If you are an AI helping the
team draw graphs, read this page first: it says what every file contains, how it was recorded, what has
already been found, and which claims the data can and cannot support.

## 1. Setup

- Sensor: GY-MAX30100 (purple board), red + infrared LEDs, reflectance photoplethysmography (PPG) at the fingertip.
- Board: Arduino UNO, VIN -> 5V, GND, SDA -> A4, SCL -> A5. Sketch `arduino/2_raw_ppg` (library: oxullo
  MAX30100lib 1.2.1): SpO2 mode, 100 samples/s, 1600 us pulses (16-bit), both LEDs 27.1 mA.
- Recording: `scripts/logger.py` on the laptop (pyserial), Python 3: `py logger.py COM5 <seconds> <name>`.
- Participant: one person, code **P01** (a team member), seated, arm on the table, fingertip resting lightly on
  the sensor, room light partly blocked by a hand.
- Reference: a second person counted P01's radial pulse on the other wrist by hand, with a phone stopwatch,
  in 30-second windows. Stopwatch "go" was about 1 s after the first saved sample.

## 2. Data files (`data/`)

| File | Length | What happened |
| --- | --- | --- |
| `P01_rest.csv` | 60 s | Rest, no reference (first test) |
| `P01_rest2.csv` | 65 s | Rest, with hand count |
| `P01_paced.csv` | 64 s | Paced breathing, 4 s in / 4 s out, with hand count |
| `P01_exercise.csv` | 120 s | Right after 30 jumping jacks, with hand count |
| `hand_counts.csv` | | Hand counts per 30-s window (see below) |

Raw files have **no header row**. Columns: `t_ms, ir, red`
- `t_ms`: Arduino time in milliseconds (starts near 481 because the board restarts when the port opens). Use
  `(t_ms - first t_ms) / 1000` as seconds. Samples are every 10 ms (100 per second), none were lost.
- `ir`: infrared light reflected back (raw 16-bit units, about 21,000-25,600 here). Each heartbeat is a small
  **dip** (blood absorbs infrared), about 0.3-1.5% of the level.
- `red`: red light, same idea (about 40,000-47,000). Not used so far; needed only for SpO2.

`hand_counts.csv`: `recording, window, start_s, end_s, beats_in_window, cumulative_as_written, note`.
For paced and exercise the counter wrote a running total; `beats_in_window` is already the difference.
Beats in 30 s x 2 = beats per minute.

## 3. How the heart rate is computed (`scripts/graphs.py`, `scripts/analyze_p01.py`)

1. Band-pass filter 0.7-3.5 Hz (2nd-order Butterworth, zero-phase) on `ir`: keeps 42-210 bpm, removes slow
   drift (finger settling, breathing) and fast noise. The signal is flipped so beats are peaks.
2. Peaks at least 0.33 s apart and taller than half the signal's standard deviation = beats.
3. False extra beats: an interval under 0.45 s is dropped (split beat). Missed beats: intervals over 1.3 s
   are not turned into a heart rate.
4. Heart rate of each beat = 60 / (seconds since the previous beat).
5. The first 5 s of each recording are left out of beat-by-beat plots (finger settling: the light level is still falling).
6. Comparison with the hand count: sensor beats counted in the same 30-s window (window start = 1 s), x 2.

Note: `graphs.py` also removes beats more than 20% away from their neighbours (movement). During paced
breathing that rule wrongly removes real beats, because the real heart rate swings by 40 bpm; `analyze_p01.py`
does not use it.

## 4. Results so far (one participant, pilot)

**Rest (P01_rest, P01_rest2):** median about 86-87 bpm, beat-to-beat 72-97 bpm. Pulse size (perfusion index)
0.3-0.4%. A slow wave every ~15-20 s in the raw infrared is normal breathing changing finger blood volume.

**Paced breathing vs rest (strongest result):**
- Heart rate swung between about 57 and 97 bpm, rising on each breath in and falling on each breath out.
- Heart-rate standard deviation: 12.4 bpm paced vs 6.9 bpm at rest.
- Share of heart-rate variation at the paced breathing rhythm (0.10-0.16 Hz): **88% paced vs 27% at rest**.
  Strongest rhythm repeated every **8.1 s** (the pacing was 8 s per breath).
- Physiology: respiratory sinus arrhythmia. Breathing in reduces vagal (parasympathetic) braking of the heart's
  pacemaker, so the rate rises; breathing out restores it. Slow deep (diaphragmatic) breathing strengthens it.

**Sensor vs hand count (8 windows):**

| Recording | Window | Sensor bpm | Hand bpm | Difference |
| --- | --- | --- | --- | --- |
| rest2 | 0-30 s | 82 | 80 | +2 |
| rest2 | 30-60 s | 82 | 86 | -4 |
| paced | 0-30 s | 76 | 64 | +12 |
| paced | 30-60 s | 74 | 72 | +2 |
| exercise | 0-30 s | 90 | 72 | +18 |
| exercise | 30-60 s | 74 | 72 | +2 |
| exercise | 60-90 s | 78 | 66 | +12 |
| exercise | 90-120 s | 78 | 76 | +2 |

- All 8: mean difference +5.8 bpm, mean absolute 6.8 bpm, SD 7.4 bpm.
- 5 of 8 windows within 4 bpm. The 3 large differences are all sensor > hand, 2 of them in the first window of
  a recording (counter starting). Likely the hand count missed beats, but this cannot be proven with a hand count.
- (For P01_rest2 the sensor's raw first-window count was 42; after removing 2 split beats it was 40, equal to the hand count.)

**Exercise:** sensor about 95 bpm in the first 10 s, about 82 bpm at 100-120 s. The exercise was too light to
test a wide heart-rate range.

## 5. What the data can and cannot claim

- Can: the sensor records a clean pulse wave at 100 samples/s; heart rate clearly follows paced breathing
  (one participant); the sensor agreed with a hand count within 4 bpm in 5 of 8 windows.
- Cannot: a validated accuracy figure (needs a finger pulse oximeter as reference, several participants and a
  wider heart-rate range); anything about other people. Always label figures "pilot, one participant (P01)".
- Simulated files in `simulated/` are NOT results. They exist only to design graphs; every one says SIMULATED.
- `illustration/` holds made-up example numbers chosen by the team to show expected results to a mentor. Every
  file starts with `# ILLUSTRATION` and every figure is labelled "ILLUSTRATION - not measured data". Never use them
  as results, and never remove the labels.

## 6. Figures already made (`figures/`)

| Figure | Shows |
| --- | --- |
| `P01_paced_vs_rest.png` | Beat-by-beat heart rate, rest vs paced breathing (main poster figure) |
| `P01_breathing_rhythm.png` | Spectrum of heart-rate changes: 88% vs 27% at the breathing rhythm |
| `P01_agreement.png` | Sensor vs hand count (scatter + Bland-Altman) |
| `P01_exercise_recovery.png` | Heart rate after exercise with the hand counts |
| `P01_*_pulse.png` | Raw infrared, 10 s of filtered pulse with beats marked, beat-by-beat heart rate |

## 7. Remake everything

```
cd heart-sensor/data
py ../scripts/analyze_p01.py          # P01_agreement, P01_paced_vs_rest, P01_breathing_rhythm, P01_exercise_recovery
py ../scripts/graphs.py raw P01_paced.csv
```
Needs Python 3 with numpy, scipy, matplotlib.

## 8. Next recordings that would strengthen the result

1. A finger pulse oximeter on the other hand (film its screen) instead of hand counting.
2. Harder exercise (60 s fast jumping jacks or stairs), recording within 5 s of sitting down.
3. More participants (codes P02, P03 ...), same protocol.
4. `P01_press` (30 s light, 30 s pressing hard), `P01_move` (30 s still, 30 s moving), `P01_nofinger` (15 s).
