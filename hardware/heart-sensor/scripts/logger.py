"""
LITTLE LUNGS - save what the Arduino sends to a CSV file on the laptop.

  pip install pyserial            (once)
  python logger.py COM5 60 rest_khalid
      port, seconds, name  ->  saves rest_khalid.csv next to this script

Close Arduino's Serial Monitor and Serial Plotter first: only one program can use the port.
Lines starting with # are notes from the Arduino and are printed, not saved.
"""
from __future__ import print_function, division
import sys, time, serial

port = sys.argv[1] if len(sys.argv) > 1 else "COM5"
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 60
name = sys.argv[3] if len(sys.argv) > 3 else "recording"

ser = serial.Serial(port, 115200, timeout=1)
time.sleep(2)                      # opening the port restarts the Arduino; give it 2 s
ser.reset_input_buffer()
rows = 0
t0 = time.time()
with open(name + ".csv", "w") as f:
    while time.time() - t0 < secs:
        line = ser.readline().decode(errors="ignore").strip()
        if not line:
            continue
        if line.startswith("#"):
            print(line)
            continue
        f.write(line + "\n")
        rows += 1
        if rows % 100 == 0:
            print("{:5.1f} s  {} lines  last: {}".format(time.time() - t0, rows, line))
ser.close()
print("Saved {}.csv ({} lines in {:.0f} s)".format(name, rows, secs))
