# R figures (real data, pilot P01)

Open `little_lungs_plots.R` in RStudio, Session > Set Working Directory > To Source File Location, run all.
It makes:

- `fig_paced_vs_normal.png`: every heartbeat as a dot, normal vs paced breathing (main figure)
- `fig_pulse_every_reading.png`: 2,000 raw sensor readings (20 s) with each heartbeat in red
- `fig_sensor_vs_hand.png`: sensor vs hand-counted pulse, one dot per 30-s window
- `fig_bland_altman.png` and `accuracy_table.csv`: accuracy against the hand count (bias, 95% CI, limits of agreement, MAE, RMSE, MAPE, % within 5 bpm, r), for all 8 windows and without the first windows
- `fig_slider_calibration.png`: only when `calib_1.csv` (slide-pot calibration from `logger.py`, MODE = "calibrate") is in this folder

The CSV files here were made from the real recordings in `../data` with the same beat detection as
`../scripts/analyze_p01.py`. In `beats.csv`, `artifact = TRUE` marks beat-timing errors (a split or merged beat:
a jump of over 25 bpm straight back, or at rest a beat more than 20% from its neighbours); they are drawn as grey
crosses and not used.
