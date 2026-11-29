# ILLUSTRATION ONLY: example numbers, not measurements

Everything in this folder is **made up** to show what the final heart-sensor results are expected to look like.
No sensor recorded these numbers and no one counted these pulses. Every data file starts with
`# ILLUSTRATION`, and every figure carries an "ILLUSTRATION - not measured data" label.

The real measurements are in `../data/` and their figures in `../figures/` (see `../README.md`).

Example values chosen by the team (bpm per 30-s window):

| Recording | Example "sensor" | Example "hand count" |
| --- | --- | --- |
| Rest | 82, 84 | 82, 84 |
| Paced breathing | 74, 74 | 74, 74 |
| After exercise | 94, 92, 90, 92 | 98, 94, 92, 90 |

Remake: `cd heart-sensor/illustration && py ../scripts/make_illustration.py && py ../scripts/analyze_p01.py`
