# main.py - Two Lungs
# Raspberry Pi Pico W, MicroPython 1.29
#
# What it does:
#   - reads the slide pot on GP26 (ADC0)
#   - reads the pulse-ox sensor on I2C0 (GP0 = SDA, GP1 = SCL).
#     It checks the chip ID and uses the MAX30100 or MAX30102 driver to match.
#   - works out the heart rate (BPM) while a finger is on the sensor, 0 when there is none
#   - moves the lung servo on GP15 with your breathing
#   - prints a status line 10 times a second. The numbers after PPG are the pulse signal:
#     two-lungs-live.html draws its heart rate and blood oxygen from them
#   - sends the belt and the heart rate to the tablet app over Bluetooth (name: LittleLungs).
#     If Bluetooth cannot start, everything else still works.
#
# Nothing in here blocks. Each job has its own timer and the main loop just
# checks which ones are due, so the servo, the slider and the sensor never
# wait on each other.

from machine import Pin, I2C, ADC, PWM
import time
import json

# ============================ TUNE ME ============================

# --- servo ---
SERVO_PIN = 15
SERVO_MODE = "follow"         # "follow" = slider drives it, "sweep" = gentle test wiggle, "off" = no pulses
SERVO_CENTER_US = 1500        # neutral pulse width
SERVO_SWEEP_US = 150          # +/- around center in sweep mode (bigger = wider wiggle)
SERVO_SWEEP_PERIOD_MS = 4000  # one full there-and-back
SERVO_UPDATE_MS = 20          # one update per 50 Hz frame
SERVO_HARD_MIN_US = 1000      # never go outside these, whatever the mode
SERVO_HARD_MAX_US = 2000
FOLLOW_MIN_US = 1000          # pulse when fully breathed out (follow mode)
FOLLOW_MAX_US = 2000          # pulse when fully breathed in  (follow mode)
FOLLOW_INVERT = False         # True if the balloon fills when you breathe OUT
SERVO_DEADBAND_PCT = 12.0     # ignore changes smaller than this (in % of the SERVO travel), stops buzzing
SERVO_MAX_STEP_US = 40        # biggest pulse change per 20 ms update, lower = slower and smoother

# --- breathing range (follow mode) ---
# The belt only moves the slider a little, so the code learns the lowest and highest
# points of your breathing and stretches that small range over the whole servo travel.
BREATH_MIN_SPAN_PCT = 1.0     # slider movement (in %) that is enough for FULL servo travel.
                              # lower = more sensitive, but too low and it reacts to noise
BREATH_FORGET_S = 8           # how fast an old big movement is forgotten (seconds)

# --- slider ---
POT_PIN = 26
POT_AVG_SAMPLES = 64          # reads averaged per update, smooths ADC noise
POT_PERIOD_MS = 20
POT_SMOOTH = 0.2              # 0 - 1, lower = smoother but a bit later

# --- pulse-ox sensor ---
I2C_ID = 0
SDA_PIN = 0
SCL_PIN = 1
I2C_FREQ = 100000             # slow and steady, breadboard jumpers are happier at 100 kHz
SENSOR_ADDR = 0x57            # same address for MAX30100 and MAX30102
SENSOR_POLL_MS = 10           # how often we check the FIFO
SENSOR_RETRY_MS = 2000        # wait between reconnect attempts if the sensor drops out

# MAX30100 (16-bit readings, 0 - 65535). This is the chip your board has.
LED_CURRENT_30100 = 0x6       # 0x0 - 0xF, 0x6 is about 21 mA. Raise it if the finger reading is weak.
FINGER_MIN_30100 = 10000      # IR above this = finger on the sensor. Measured on our board: 57 without, 20219 with.
SWAP_30100 = False            # some boards send red first. True swaps the two channels

# MAX30102 (18-bit readings, much bigger numbers)
LED_CURRENT_30102 = 0x24      # 0x00 - 0xFF, about 7 mA
FINGER_MIN_30102 = 50000

# --- output ---
PRINT_PERIOD_MS = 100         # 10 lines a second, so the graph on the web page looks smooth

# --- Bluetooth link to the tablet app ---
BLE_ON = True
BLE_NAME = "LittleLungs"      # the app looks for this name, so don't change it
BLE_PERIOD_MS = 100           # belt 10 times a second, heart rate twice a second
FW = "3.0-ble"

# =================================================================


def due(now, t):
    return time.ticks_diff(now, t) >= 0


class Servo:
    def __init__(self, pin):
        self.pwm = PWM(Pin(pin))
        self.pwm.freq(50)
        self.pwm.duty_ns(0)
        self.us = 0

    def set_us(self, us):
        us = max(SERVO_HARD_MIN_US, min(SERVO_HARD_MAX_US, int(us)))
        self.us = us
        self.pwm.duty_ns(us * 1000)

    def off(self):
        self.us = 0
        self.pwm.duty_ns(0)


class Slider:
    def __init__(self, pin):
        self.adc = ADC(Pin(pin))
        self.raw = 0
        self.pct = None               # smoothed position, set by the first update

    def update(self):
        total = 0
        for _ in range(POT_AVG_SAMPLES):
            total += self.adc.read_u16()
        self.raw = total // POT_AVG_SAMPLES
        new = self.raw * 100 / 65535
        if self.pct is None:
            self.pct = new
        else:
            self.pct += (new - self.pct) * POT_SMOOTH


class BreathRange:
    """Turns the small slider movement of a breath into 0 - 100% of the servo travel."""

    def __init__(self):
        self.lo = None
        self.hi = None
        self.pos = 0.0

    def update(self, pct):
        if self.lo is None:
            self.lo = pct             # start from "breathed out"
            self.hi = pct + BREATH_MIN_SPAN_PCT

        # Forget slowly: pull both ends toward the slider, but never closer than the minimum
        # span. Both shrink by the same ratio, so holding your breath doesn't move the servo.
        if self.hi - self.lo > BREATH_MIN_SPAN_PCT:
            k = POT_PERIOD_MS / (BREATH_FORGET_S * 1000)
            self.lo += (pct - self.lo) * k
            self.hi += (pct - self.hi) * k

        # Moved past an end? Shift that end right away.
        if pct < self.lo:
            self.lo = pct
        if pct > self.hi:
            self.hi = pct

        self.pos = (pct - self.lo) * 100 / (self.hi - self.lo)


class PulseOx:
    """Shared plumbing for the two sensor chips."""
    name = "?"
    finger_min = 0

    def __init__(self, i2c, addr=SENSOR_ADDR):
        self.i2c = i2c
        self.addr = addr

    def _w(self, reg, val):
        self.i2c.writeto_mem(self.addr, reg, bytes([val]))

    def _r(self, reg):
        return self.i2c.readfrom_mem(self.addr, reg, 1)[0]


class MAX30100(PulseOx):
    name = "MAX30100"
    finger_min = FINGER_MIN_30100

    def begin(self):
        self._w(0x06, 0x40)          # reset
        time.sleep_ms(50)            # only blocks on startup / reconnect
        self._w(0x06, 0x03)          # SpO2 mode (red + IR LEDs)
        self._w(0x07, 0x47)          # 16-bit hi-res, 100 sps, 1600 us pulse
        self._w(0x09, (LED_CURRENT_30100 << 4) | LED_CURRENT_30100)  # red | IR current
        self._w(0x02, 0)             # clear FIFO pointers
        self._w(0x03, 0)
        self._w(0x04, 0)

    def read_samples(self):
        """Every new (red, ir) pair since the last call, oldest first. Also says if some were lost."""
        lost = self._r(0x03) & 0x0F  # counts samples dropped because the FIFO was full
        wr = self._r(0x02) & 0x0F
        rd = self._r(0x04) & 0x0F
        n = 16 if lost else (wr - rd) & 0x0F
        if n == 0:
            return [], False
        d = self.i2c.readfrom_mem(self.addr, 0x05, n * 4)
        out = []
        for i in range(0, n * 4, 4):
            ir = (d[i] << 8) | d[i + 1]      # this chip sends IR first, then red
            red = (d[i + 2] << 8) | d[i + 3]
            out.append((ir, red) if SWAP_30100 else (red, ir))
        return out, lost > 0


class MAX30102(PulseOx):
    name = "MAX30102"
    finger_min = FINGER_MIN_30102

    def begin(self):
        self._w(0x09, 0x40)          # reset
        time.sleep_ms(50)
        self._w(0x04, 0)             # clear FIFO pointers
        self._w(0x05, 0)
        self._w(0x06, 0)
        self._w(0x08, 0x00)          # every sample, no averaging, stop when full
        self._w(0x0A, 0x27)          # 4096 nA range, 100 sps, 411 us pulse (18-bit)
        self._w(0x0C, LED_CURRENT_30102)   # red LED
        self._w(0x0D, LED_CURRENT_30102)   # IR LED
        self._w(0x09, 0x03)          # SpO2 mode (red + IR)

    def read_samples(self):
        lost = self._r(0x05) & 0x1F
        wr = self._r(0x04) & 0x1F
        rd = self._r(0x06) & 0x1F
        n = 32 if lost else (wr - rd) & 0x1F
        if n == 0:
            return [], False
        d = self.i2c.readfrom_mem(self.addr, 0x07, n * 6)
        out = []
        for i in range(0, n * 6, 6):
            red = ((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]) & 0x3FFFF
            ir = ((d[i + 3] << 16) | (d[i + 4] << 8) | d[i + 5]) & 0x3FFFF
            out.append((red, ir))
        return out, lost > 0


class HeartRate:
    """Heart rate from the infrared light. Every heartbeat changes the light a little, so the
    signal is compared with itself shifted in time: the shift that matches best is one beat.
    The work is cut into small steps, one per main loop, so the servo never waits for it."""
    RATE = 25                          # samples per second used here
    KEEP = 150                         # 6 seconds of signal

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = []
        self.skip = 12                 # ignore the first half second, the finger is still settling
        self.pair = None
        self.results = []
        self.misses = 0
        self.fresh = 0
        self.job = None
        self.bpm = 0                   # 0 = nothing to show

    def add(self, v):                  # called 50 times a second
        if self.pair is None:
            self.pair = v
            return
        v += self.pair
        self.pair = None
        if self.skip:
            self.skip -= 1
            return
        self.x.append(v)
        if len(self.x) > self.KEEP:
            self.x.pop(0)
        self.fresh += 1

    def step(self):
        if self.job is None:
            if self.fresh >= self.RATE and len(self.x) >= 90:   # once a second
                self.fresh = 0
                self.job = self._work(self.x[:])
            return
        try:
            next(self.job)
        except StopIteration:
            self.job = None

    def _work(self, x):
        # 1. keep only the heartbeat: take away the slow part (average of about one second)
        n = len(x)
        base = x[0]
        c = [0]
        for v in x:
            c.append(c[-1] + v - base)
        yield
        y = []
        for i in range(13, n - 13):
            y.append((c[i + 3] - c[i - 2] + c[i + 2] - c[i - 1]) / 8 - (c[i + 13] - c[i - 12]) / 25)
        yield
        n = len(y)
        if max(y) - min(y) > base * 0.12:      # far too big for a heartbeat: the finger moved
            self._done(None)
            return

        # 2. compare the signal with itself, one shift per step
        lo = 7                                 # 25 * 60 / 7  = 214 BPM
        hi = min(38, int(n * 0.55))            # 25 * 60 / 38 = 39 BPM
        m = []
        for k in range(lo, hi + 1):
            xy = xx = yy = 0.0
            for i in range(n - k):
                a = y[i]
                b = y[i + k]
                xy += a * b
                xx += a * a
                yy += b * b
            m.append(xy / ((xx * yy) ** 0.5 or 1))
            yield

        # 3. the first strong peak is one beat
        peaks = [j for j in range(1, len(m) - 1) if m[j] >= m[j - 1] and m[j] > m[j + 1]]
        if not peaks:
            self._done(None)
            return
        best = max([m[j] for j in peaks])
        if best < (0.75 if n < 110 else 0.6):  # no clear repeating beat
            self._done(None)
            return
        for j in peaks:
            if m[j] > best * 0.85:
                break
        shift = lo + j + (m[j - 1] - m[j + 1]) / (2 * (m[j - 1] - 2 * m[j] + m[j + 1]))
        self._done(self.RATE * 60 / shift)

    def _done(self, bpm):
        if bpm is None:
            self.misses += 1
            if self.misses >= 4:
                self.results = []
                self.bpm = 0
            return
        self.misses = 0
        self.results = self.results[-4:] + [bpm]
        mid = sorted(self.results)[len(self.results) // 2]
        agree = len([v for v in self.results if abs(v - mid) < 6])
        if agree < 3 or agree < len(self.results) - 1:
            self.bpm = 0                       # results that jump around are noise, not a pulse
        elif abs(mid - self.bpm) >= 1.5:         # hold the number steady
            self.bpm = round(mid)


class TabletLink:
    """Bluetooth Low Energy (Nordic UART service). One JSON message per line, cut into small
    packets that the app joins again. Sending never waits, so the servo is not held up."""

    def __init__(self):
        import bluetooth
        uuid = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
        tx = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), 0x0002 | 0x0010)   # read, notify
        rx = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), 0x0004 | 0x0008)   # write
        self.conn = None
        self.chunk = 20
        self.hello = False
        self.pings = 0
        self.inbox = b""
        self.k = 0
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        try:
            self.ble.config(gap_name=BLE_NAME)
            self.ble.config(mtu=247)
        except Exception:
            pass
        ((self.tx, self.rx),) = self.ble.gatts_register_services(((uuid, (tx, rx)),))
        self.ble.gatts_set_buffer(self.rx, 256, True)
        self.ble.irq(self._irq)
        name = BLE_NAME.encode()
        self.adv = bytes([2, 0x01, 0x06, len(name) + 1, 0x09]) + name
        self.resp = bytes([17, 0x07]) + bytes(uuid)
        self._advertise()

    def _advertise(self):
        self.ble.gap_advertise(100000, adv_data=self.adv, resp_data=self.resp)

    def _irq(self, event, data):
        if event == 1:                         # tablet connected
            self.conn = data[0]
            self.chunk = 20
            self.hello = True
        elif event == 2:                       # tablet gone: be visible again
            self.conn = None
            self._advertise()
        elif event == 3:                       # message from the tablet
            self.inbox += self.ble.gatts_read(self.rx)
            while b"\n" in self.inbox:
                line, self.inbox = self.inbox.split(b"\n", 1)
                if b'"ping"' in line:          # the servo already follows the belt by itself,
                    self.pings += 1            # so ping is the only message that needs an answer
            if len(self.inbox) > 512:
                self.inbox = b""
        elif event == 21:                      # bigger packets agreed
            self.chunk = max(20, data[1] - 3)

    def send(self, obj):
        if self.conn is None:
            return
        data = (json.dumps(obj) + "\n").encode()
        try:
            for i in range(0, len(data), self.chunk):
                self.ble.gatts_notify(self.conn, self.tx, data[i:i + self.chunk])
        except OSError:
            pass                               # radio busy: skip this one, the next is 0.1 s away

    def update(self, pct, bpm, finger, sensor_ok):
        if self.conn is None:
            return
        if self.hello:
            self.hello = False
            self.k = 0
            self.send({"type": "hello", "fw": FW})
        if self.pings:
            self.pings = 0
            self.send({"type": "pong", "fw": FW})
        belt = round(pct * 10, 2)              # 0 - 1000, the app's scale
        self.send({"type": "belts", "c": 0, "a": belt})
        if self.k % 5 == 0:
            self.send({"type": "hr", "bpm": bpm, "q": 1 if bpm else 0})
        if self.k % 10 == 0:
            self.send({"type": "status", "hr_ok": sensor_ok, "finger": finger, "chest": 0, "abd": belt,
                       "belts_ok": 2 < pct < 98})
        self.k += 1


def detect_sensor(i2c):
    """Read the chip ID and hand back the matching driver. Raises OSError if it's neither."""
    pid = i2c.readfrom_mem(SENSOR_ADDR, 0xFF, 1)[0]
    if pid == 0x11:
        return MAX30100(i2c)
    if pid == 0x15:
        return MAX30102(i2c)
    raise OSError("unknown part ID 0x%02x" % pid)


def sweep_us(elapsed_ms):
    # triangle wave, center -> one side -> other side -> center
    phase = elapsed_ms % SERVO_SWEEP_PERIOD_MS
    half = SERVO_SWEEP_PERIOD_MS // 2
    f = phase / half if phase < half else (SERVO_SWEEP_PERIOD_MS - phase) / half
    return SERVO_CENTER_US + (2 * f - 1) * SERVO_SWEEP_US


def main():
    led = Pin("LED", Pin.OUT)          # blinks with each print, so you can see the loop is alive
    slider = Slider(POT_PIN)
    breath = BreathRange()
    servo = Servo(SERVO_PIN)
    i2c = I2C(I2C_ID, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=I2C_FREQ)

    follow_pct = None                  # last breath position (0 - 100%) the servo accepted
    cur_us = None                      # where the servo pulse currently is

    sensor = None
    sensor_ok = False
    last_err = ""
    errors = 0
    red = ir = 0
    finger = False
    heart = HeartRate()
    half = None                        # first sample of a pair, waiting for the second
    ppg = []                           # pulse samples for the web page, 50 per second
    ppg_gap = True                     # tells the page that samples are missing before these

    tablet = None
    if BLE_ON:
        try:
            tablet = TabletLink()
            print("Bluetooth on, name:", BLE_NAME)
        except Exception as e:
            print("Bluetooth could not start:", e)

    start = time.ticks_ms()
    t_pot = t_servo = t_sensor = t_print = t_ble = start

    try:
        while True:
            now = time.ticks_ms()

            # --- slider ---
            if due(now, t_pot):
                slider.update()
                breath.update(slider.pct)
                t_pot = time.ticks_add(now, POT_PERIOD_MS)

            # --- servo ---
            if due(now, t_servo):
                if SERVO_MODE == "off":
                    servo.off()
                elif SERVO_MODE == "follow":
                    # only accept a new position once it has moved past the deadband,
                    # but always let it reach the two ends
                    pos = 100 - breath.pos if FOLLOW_INVERT else breath.pos
                    if (follow_pct is None or abs(pos - follow_pct) >= SERVO_DEADBAND_PCT
                            or pos <= 0 or pos >= 100):
                        follow_pct = pos
                    target = FOLLOW_MIN_US + (FOLLOW_MAX_US - FOLLOW_MIN_US) * follow_pct / 100
                    if cur_us is None:
                        cur_us = target
                    cur_us += max(-SERVO_MAX_STEP_US, min(SERVO_MAX_STEP_US, target - cur_us))
                    servo.set_us(cur_us)
                else:
                    servo.set_us(sweep_us(time.ticks_diff(now, start)))
                t_servo = time.ticks_add(now, SERVO_UPDATE_MS)

            # --- pulse-ox sensor ---
            if due(now, t_sensor):
                if sensor_ok:
                    try:
                        new, lost = sensor.read_samples()
                        if lost:
                            heart.reset()
                            ppg = []
                            half = None
                            ppg_gap = True
                        for red, ir in new:
                            if half is None:
                                half = (red, ir)
                            else:              # add two neighbours: 100 -> 50 per second, less noise
                                ppg.append("%d,%d" % (half[0] + red, half[1] + ir))
                                heart.add(half[1] + ir)
                                half = None
                        if new:
                            finger = ir >= sensor.finger_min
                            if not finger:
                                heart.reset()      # no finger: BPM goes back to 0
                        t_sensor = time.ticks_add(now, SENSOR_POLL_MS)
                    except OSError as e:
                        errors += 1
                        last_err = str(e)
                        sensor_ok = False
                        finger = False
                        heart.reset()
                        t_sensor = time.ticks_add(now, SENSOR_RETRY_MS)
                else:
                    try:
                        sensor = detect_sensor(i2c)
                        sensor.begin()
                        sensor_ok = True
                        ppg = []
                        half = None
                        ppg_gap = True
                        t_sensor = time.ticks_add(now, SENSOR_POLL_MS)
                    except OSError as e:
                        last_err = str(e)
                        t_sensor = time.ticks_add(now, SENSOR_RETRY_MS)

            heart.step()                   # one small piece of the heart rate work

            # --- Bluetooth to the tablet ---
            if tablet and due(now, t_ble):
                tablet.update(slider.pct, heart.bpm, finger, sensor_ok)
                t_ble = time.ticks_add(now, BLE_PERIOD_MS)

            # --- serial output ---
            if due(now, t_print):
                led.toggle()
                if sensor_ok:
                    sens = "%s RED %6d  IR %6d  %s" % (
                        sensor.name, red, ir, "finger" if finger else "no finger")
                else:
                    sens = "sensor setup failed: %s" % last_err
                servo_txt = "%4dus" % servo.us if servo.us else " off "
                print("POT %5d (%6.2f%%) | RANGE %4.1f-%4.1f%% | BREATH %3d%% | SERVO %s | %s | BPM %3d | read errs %d | PPG%s %s"
                      % (slider.raw, slider.pct, breath.lo, breath.hi, breath.pos, servo_txt, sens, heart.bpm, errors,
                         "!" if ppg_gap else "", ";".join(ppg)))
                ppg = []
                ppg_gap = False
                t_print = time.ticks_add(now, PRINT_PERIOD_MS)

            time.sleep_ms(1)           # tiny breather, keeps the loop from hammering the CPU
    finally:
        servo.off()                    # Ctrl-C or a crash stops the pulses


main()
