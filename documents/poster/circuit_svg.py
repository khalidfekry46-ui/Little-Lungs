"""Little Lungs circuit diagram for the poster (SVG), with more realistic parts.
Wiring (unchanged, checked against the team's list):
  3 x 3.7 V cells -> switch -> XL4015 IN+ ; holder - -> XL4015 IN-
  XL4015 OUT+ (~5 V) -> servo red, Pico W VSYS (pin 39)      OUT- -> servo brown, Pico W GND (pin 38)
  servo orange -> GP15 (pin 20)
  Pico 3V3 OUT (pin 36) -> 3V3 rail ; AGND (pin 33) -> GND rail
  slide pot: VCC -> 3V3 rail, GND -> GND rail, OTA -> GP26/ADC0 (pin 31)
  MAX30102: VIN -> 3V3 rail, GND -> GND rail, SDA -> GP0 (pin 1), SCL -> GP1 (pin 2), INT open
Usage: python3 poster/circuit_svg.py <original.svg> <out.svg>"""
import sys, re

src = open(sys.argv[1]).read()
# keep the team's wire routes and labels exactly (everything from the first wire to the end)
wires = src[src.index('<polyline points="244,153 278,153"'):src.rindex('</svg>')]
F = 'font-family="DejaVu Sans, Arial, sans-serif"'
INK = "#1a3241"
out = []
add = out.append


def text(x, y, s, size=14, weight=700, fill=INK, anchor="start", extra=""):
    add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" {F} font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{s}</text>')


def box3d(x, y, w, h, d, top, side, face, rx=3, shadow=True):
    """A flat board seen slightly from above: face + top edge + right edge, with a soft shadow."""
    if shadow:
        add(f'<rect x="{x + 6}" y="{y + 8}" width="{w + d}" height="{h}" rx="{rx + 2}" fill="#000" opacity="0.13" filter="url(#blur)"/>')
    add(f'<polygon points="{x},{y} {x + d},{y - d} {x + w + d},{y - d} {x + w},{y}" fill="{top}"/>')
    add(f'<polygon points="{x + w},{y} {x + w + d},{y - d} {x + w + d},{y + h - d} {x + w},{y + h}" fill="{side}"/>')
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{face}"/>')


def hole(cx, cy, r=5):
    add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#gold)"/><circle cx="{cx}" cy="{cy}" r="{r * 0.5:.1f}" fill="#1c2a33"/>')


defs = f'''<defs>
<filter id="blur" x="-10%" y="-10%" width="130%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>
<linearGradient id="cell" x1="0" x2="1"><stop offset="0" stop-color="#6e0f19"/><stop offset=".22" stop-color="#d8333b"/><stop offset=".38" stop-color="#f26a6c"/><stop offset=".55" stop-color="#c62531"/><stop offset="1" stop-color="#5a0c15"/></linearGradient>
<linearGradient id="wrapband" x1="0" x2="1"><stop offset="0" stop-color="#7d8790"/><stop offset=".4" stop-color="#e9edf0"/><stop offset="1" stop-color="#6b757e"/></linearGradient>
<linearGradient id="metal" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#f3f6f7"/><stop offset=".5" stop-color="#b3bec5"/><stop offset="1" stop-color="#7c8b95"/></linearGradient>
<linearGradient id="metalH" x1="0" x2="1"><stop offset="0" stop-color="#8d9aa3"/><stop offset=".45" stop-color="#f1f4f5"/><stop offset="1" stop-color="#8592a0"/></linearGradient>
<radialGradient id="gold" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#fff1b8"/><stop offset=".55" stop-color="#d9b55a"/><stop offset="1" stop-color="#a07c2c"/></radialGradient>
<linearGradient id="capBody" x1="0" x2="1"><stop offset="0" stop-color="#0d0d10"/><stop offset=".35" stop-color="#3b3d44"/><stop offset=".6" stop-color="#1b1c21"/><stop offset="1" stop-color="#050506"/></linearGradient>
<radialGradient id="capTop" cx=".4" cy=".4" r=".7"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#c5ccd2"/><stop offset="1" stop-color="#8a959e"/></radialGradient>
<linearGradient id="knob" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff59a"/><stop offset=".5" stop-color="#f2d21b"/><stop offset="1" stop-color="#b99a07"/></linearGradient>
<linearGradient id="core" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#f0b24a"/><stop offset="1" stop-color="#b26a12"/></linearGradient>
<linearGradient id="pcbBlue" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2c74a8"/><stop offset="1" stop-color="#1d5683"/></linearGradient>
<linearGradient id="pcbGreen" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2f8a67"/><stop offset="1" stop-color="#1f6a4e"/></linearGradient>
<linearGradient id="pcbRed" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#d9452f"/><stop offset="1" stop-color="#a92a1e"/></linearGradient>
<linearGradient id="pcbPurple" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#6a4a93"/><stop offset="1" stop-color="#4a3270"/></linearGradient>
<linearGradient id="servoBody" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#3a3f47"/><stop offset="1" stop-color="#16191e"/></linearGradient>
<linearGradient id="board" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fbfaf5"/><stop offset="1" stop-color="#e7e5dc"/></linearGradient>
</defs>'''
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="1380" height="790" viewBox="0 0 1380 790">')
add(defs)
add('<rect width="1380" height="790" fill="white"/>')

# ---------------- battery holder: 3 x 18650 cells (as in the photo) ----------------
text(44, 46, "Three-cell holder", 25)
text(44, 71, "3 × 3.7 V Li-ion (18650)", 17, 500)
box3d(44, 104, 200, 160, 12, "#3a3f45", "#0f1418", "#1d2329", rx=6)
for i, cx in enumerate((83, 146, 209)):
    add(f'<rect x="{cx - 27}" y="112" width="54" height="144" rx="7" fill="#0b0f12"/>')       # slot
    add(f'<rect x="{cx - 23}" y="119" width="46" height="130" rx="9" fill="url(#cell)"/>')    # red cell
    add(f'<rect x="{cx - 23}" y="150" width="46" height="13" fill="url(#wrapband)" opacity=".55"/>')
    up = i != 1                                                                            # cells alternate, as in the holder
    ty = 118 if up else 243
    add(f'<rect x="{cx - 10}" y="{ty}" width="20" height="8" rx="3" fill="url(#metal)"/>')  # + button
    sy = 252 if up else 113
    for k in range(4):                                                                    # spring on the - end
        add(f'<line x1="{cx - 11}" y1="{sy + k * 1.6 - 2}" x2="{cx + 11}" y2="{sy + k * 1.6}" stroke="#c9d1d6" stroke-width="1.3"/>')
    text(cx, 200, "3.7 V", 12, 700, "#fff", "middle")
    text(cx, 141 if up else 236, "+", 14, 700, "#fff", "middle")

# ---------------- toggle switch ----------------
text(301, 98, "Switch", 18, anchor="middle")
box3d(278, 144, 45, 26, 6, "#5b666d", "#1c262c", "#2a343b")
add('<rect x="292" y="136" width="18" height="10" rx="2" fill="url(#metalH)"/>')             # threaded collar
add('<line x1="301" y1="140" x2="312" y2="112" stroke="url(#metalH)" stroke-width="7" stroke-linecap="round"/>')
add('<circle cx="312" cy="112" r="5" fill="#eef2f4" stroke="#8c99a2" stroke-width="1"/>')

# ---------------- XL4015 step-down module ----------------
text(421, 46, "XL4015 step-down", 25)
text(421, 71, "set to 4.987 V (≈ 5 V)", 17, 500)
box3d(423, 109, 241, 131, 9, "#4f8bb8", "#133f5f", "url(#pcbBlue)")
for (x, y) in ((431, 118), (431, 231), (654, 118), (654, 231)):
    hole(x, y, 4.5)
# input / output pads
for (x, lab, col) in ((438, "IN+", "#fff"), (648, "OUT+", "#fff")):
    pass
for (x, y, lab) in ((438, 154, "IN+"), (438, 193, "IN−"), (648, 154, "OUT+"), (648, 193, "OUT−")):
    add(f'<rect x="{x - 9}" y="{y - 9}" width="18" height="18" rx="2" fill="#c7cfd4"/>')
    hole(x, y, 5.5)
text(449, 132, "IN+", 11, 700, "#e8f1f8"); text(449, 217, "IN−", 11, 700, "#e8f1f8")
text(606, 132, "OUT+", 11, 700, "#e8f1f8"); text(606, 217, "OUT−", 11, 700, "#e8f1f8")


def cap(cx, cy, label):
    add(f'<rect x="{cx - 15}" y="{cy - 4}" width="30" height="26" fill="url(#capBody)"/>')
    add(f'<ellipse cx="{cx}" cy="{cy + 22}" rx="15" ry="5" fill="#0b0b0d"/>')
    add(f'<rect x="{cx + 6}" y="{cy - 4}" width="5" height="26" fill="#d8dde0" opacity=".85"/>')   # polarity stripe
    add(f'<ellipse cx="{cx}" cy="{cy - 4}" rx="15" ry="6" fill="url(#capTop)"/>')
    add(f'<path d="M{cx - 7},{cy - 4} L{cx + 7},{cy - 4} M{cx},{cy - 8} L{cx},{cy}" stroke="#6b7680" stroke-width="1.4"/>')


cap(480, 148, "220µF")
cap(604, 160, "220µF")
# inductor (yellow-orange square core with copper winding)
add('<rect x="516" y="134" width="56" height="52" rx="6" fill="url(#core)"/>')
for k in range(7):
    add(f'<line x1="{522 + k * 7.5}" y1="138" x2="{522 + k * 7.5}" y2="182" stroke="#8a4a10" stroke-width="2.6" opacity=".75"/>')
add('<rect x="516" y="134" width="56" height="52" rx="6" fill="none" stroke="#8a4a10" stroke-width="1.2"/>')
text(560, 228, "inductor", 9, 600, "#cfe3f2", "middle")
# XL4015 chip and blue trimmer
add('<rect x="496" y="200" width="40" height="22" rx="2" fill="#15191d"/><rect x="492" y="204" width="6" height="14" fill="url(#metalH)"/>')
text(516, 215, "XL4015", 7, 700, "#c9d1d6", "middle")
add('<rect x="580" y="112" width="30" height="16" rx="2" fill="#2d7fd6"/><circle cx="586" cy="120" r="4.5" fill="url(#gold)"/>')
add('<line x1="583" y1="120" x2="589" y2="120" stroke="#6b5520" stroke-width="1.4"/>')

# ---------------- MG996R servo ----------------
text(1060, 46, "MG996R servo", 25)
box3d(1100, 108, 146, 111, 12, "#4a525d", "#0c0f13", "url(#servoBody)", rx=4)
add('<rect x="1084" y="124" width="178" height="13" rx="4" fill="#262b33"/>')                # mounting tabs
for x in (1092, 1254):
    add(f'<circle cx="{x}" cy="130.5" r="3.4" fill="#f2f4f5"/>')
add('<ellipse cx="1150" cy="98" rx="20" ry="8" fill="#1c2026"/>')                           # gear tower
add('<ellipse cx="1150" cy="94" rx="15" ry="6" fill="#c9b78a"/>')
add('<g transform="translate(1150,92)"><rect x="-36" y="-4" width="72" height="8" rx="4" fill="#f4f4f1" stroke="#b9bcbc"/>'
    '<rect x="-4" y="-20" width="8" height="40" rx="4" fill="#f4f4f1" stroke="#b9bcbc"/><circle r="5" fill="#9aa3a8"/></g>')
text(1173, 172, "MG996R", 19, 700, "#f4f6f7", "middle")
text(1173, 192, "metal gear · 180°", 11, 500, "#aab4bb", "middle")
# its three-wire lead (brown, red, orange) leaving the case on the left
for (y, c) in ((193, "#5b3a22"), (154, "#c62a2a"), (218, "#e8891a")):
    pass

# ---------------- breadboard (power rails) ----------------
text(785, 350, "Breadboard rails", 15, anchor="end")
box3d(697, 359, 181, 85, 6, "#ffffff", "#c9c7bd", "url(#board)")
add('<line x1="706" y1="369" x2="870" y2="369" stroke="#2f5fbf" stroke-width="2"/>')            # blue = GND rail mark
add('<line x1="706" y1="426" x2="870" y2="426" stroke="#cf2b2b" stroke-width="2"/>')            # red = + rail mark
for row in (379, 389, 406, 416):
    for k in range(16):
        add(f'<rect x="{712 + k * 10}" y="{row - 2.2}" width="4.4" height="4.4" rx=".8" fill="#4a5257"/>')
text(752, 401, "GND", 12, 700, "#2f5fbf"); text(815, 401, "3V3", 12, 700, "#cf2b2b")

# ---------------- HW-233 10 kΩ slide potentiometer ----------------
text(1021, 298, "10 kΩ slide potentiometer", 21)
box3d(1070, 326, 248, 84, 7, "#e0705a", "#7a2a1e", "url(#pcbRed)")
add('<rect x="1121" y="341" width="186" height="54" rx="3" fill="url(#metal)"/>')
add('<rect x="1129" y="363" width="170" height="9" rx="4" fill="#1e272d"/>')
for k in range(8):
    add(f'<rect x="{1140 + k * 20}" y="385" width="10" height="5" rx="1" fill="#2f9b50" opacity=".8"/>')
# yellow knob, ridged, like the photo
add('<rect x="1201" y="333" width="34" height="44" rx="5" fill="url(#knob)" stroke="#9b8106" stroke-width="1"/>')
for k in range(5):
    add(f'<line x1="{1206 + k * 6}" y1="336" x2="{1206 + k * 6}" y2="374" stroke="#c4a40a" stroke-width="1.6"/>')
add('<line x1="1218" y1="335" x2="1218" y2="375" stroke="#2b2b2b" stroke-width="2"/>')
for (y, lab) in ((340, "GND"), (367, "VCC"), (394, "OTA")):
    hole(1081, y, 5)
    text(1091, y + 5, lab, 11.5, 700, "#fff")
text(1305, 405, "HW-233", 10, 700, "#ffd9cf", "end")

# ---------------- Raspberry Pi Pico W ----------------
text(53, 530, "Raspberry Pi", 23)
text(53, 560, "Pico W", 29)
box3d(379, 492, 400, 118, 7, "#4ea783", "#124a37", "url(#pcbGreen)")
for i in range(20):
    x = 394 + 19 * i
    for y in (501, 602):
        add(f'<rect x="{x - 6}" y="{y - 6}" width="12" height="12" rx="2" fill="#c9a94f" opacity=".55"/>')
        hole(x, y, 5)
add('<rect x="360" y="532" width="34" height="38" rx="3" fill="url(#metalH)"/><rect x="358" y="541" width="8" height="20" rx="1" fill="#2b3740"/>')   # micro-USB
add('<rect x="418" y="526" width="22" height="18" rx="3" fill="#f3f3f0"/><circle cx="429" cy="535" r="5" fill="#dcdcd6"/>')                            # BOOTSEL
text(429, 556, "BOOTSEL", 7, 700, "#cfe8dc", "middle")
add('<rect x="470" y="528" width="44" height="44" rx="3" fill="#15191c"/>')                                                                            # RP2040
add('<circle cx="476" cy="534" r="2" fill="#555"/>')
text(492, 553, "RP2040", 8, 700, "#9fa8ad", "middle")
add('<rect x="560" y="520" width="92" height="60" rx="3" fill="url(#metal)" stroke="#86939b" stroke-width="1"/>')                                    # Wi-Fi shield
text(606, 555, "Pico W", 13, 700, "#45555e", "middle")
add('<rect x="672" y="536" width="14" height="8" rx="1" fill="#2bd46a"/>')                                                                             # LED
add('<rect x="700" y="528" width="58" height="46" rx="4" fill="none" stroke="#d6e9df" stroke-width="1.2" stroke-dasharray="3 3"/>')                   # antenna area
text(729, 556, "antenna", 9, 600, "#d6e9df", "middle")

# ---------------- MAX30102 ----------------
text(1065, 501, "MAX30102", 24)
text(1210, 501, "(3.3 V only)", 14, 500)
box3d(1080, 525, 194, 147, 8, "#8a6bb5", "#2c1d45", "url(#pcbPurple)")
for (y, lab) in ((545, "GND"), (571, "VIN"), (597, "SDA"), (623, "SCL"), (649, "INT")):
    hole(1090, y, 5)
    text(1103, y + 5, lab, 14, 700, "#fff")
add('<rect x="1168" y="560" width="74" height="62" rx="4" fill="#1d1b24"/>')
add('<rect x="1176" y="570" width="58" height="34" rx="5" fill="#2b2733"/>')
add('<rect x="1182" y="577" width="14" height="14" rx="2" fill="#a51f2f"/><rect x="1182" y="577" width="14" height="5" rx="2" fill="#e65a68" opacity=".7"/>')  # red/IR LEDs
add('<rect x="1210" y="577" width="16" height="14" rx="2" fill="#0d0c12" stroke="#4d4a58"/>')                                                             # photodiode
text(1205, 616, "LEDs · sensor", 8.5, 600, "#b9b0cc", "middle")
for (x, y) in ((1255, 535), (1255, 662)):
    add(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" opacity=".85"/><circle cx="{x}" cy="{y}" r="2.4" fill="#3c2a5a"/>')

# ---------------- wires (team's routing, unchanged) and footer ----------------
add(wires.replace("Pico numbers indicate physical header pins", "numbers after · are the Pico W's physical pin numbers"))
add('</svg>')
open(sys.argv[2], "w").write("\n".join(out))
print("written", sys.argv[2])
