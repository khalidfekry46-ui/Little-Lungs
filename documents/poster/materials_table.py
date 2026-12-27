"""Materials table (Table 1) for the Two Lungs poster: 14 cards in a 2 x 7 grid that reads as a table.
Usage: python3 materials_table.py in_poster.pptx out_poster.pptx  -> table grouped on slide 2, top of the M&M box.
Photos: materials_photos/item_NN.png (white background, square); a placeholder is drawn if one is missing.\nRight-click > Change Picture keeps their size."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

NAVY, PINK, BLUE, INK, GREY = "16336B", "E8467C", "2F80C8", "222222", "4A4A4A"
LINE, HEAD = "C9D3E6", "E9EEF7"
SRC = {"Shop": "16336B", "Recycled": "1B9E77", "Carpenter": "8B5A2B", "Owned": "6B6B6B"}
GROUP = {"Control and power": NAVY, "Sensing and AI": BLUE, "Station and models": PINK}
ITEMS = [  # name, qty, source, use, group
 ("Raspberry Pi Pico W", "1", "Shop", "Reads both sensors, sends data to the tablet over Bluetooth and drives the servo", "Control and power"),
 ("MG996R servo motor", "1", "Shop", "Pulls the lung model's diaphragm down", "Control and power"),
 ("XL4015 buck converter", "1", "Shop", "Steps 11.1 V down to 5 V for the servo and the Pico", "Control and power"),
 ("18650 cells and holder", "3", "Shop", "3.7 V Li-ion cells in series: 11.1 V supply", "Control and power"),
 ("Breadboard and jumpers", "1 set", "Shop", "Shared 3.3 V and ground connections", "Control and power"),
 ("Slide potentiometer 10 kΩ", "1", "Shop", "Measures belly expansion through the belt cord", "Sensing and AI"),
 ("MAX30100 sensor", "1", "Shop", "Infrared heart-rate sensor at the fingertip", "Sensing and AI"),
 ("Huawei MatePad 11.5", "1", "Owned", "Camera, AI model and student interface", "Sensing and AI"),
 ("Printed ArUco markers", "4", "Recycled", "Let the camera straighten the board", "Sensing and AI"),
 ("Wooden station", "1", "Carpenter", "Board with the five organ zones and the tablet stand", "Station and models"),
 ("Cardboard organ pieces", "5", "Recycled", "Right and left lung, heart, windpipe and diaphragm", "Station and models"),
 ("Neodymium magnets", "10", "Shop", "Hold the organ pieces on the board", "Station and models"),
 ("Jar, balloons and straws", "1·2·2", "Recycled", "Lung model: chest cavity, lungs and airways", "Station and models"),
 ("Belt, cord and rubber band", "1", "Recycled", "Cord pulls the slider out; the band returns it", "Station and models"),
]

def placeholder(path, label):
    W = 400; im = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(im)
    for i in range(0, W, 24):  # dashed border
        for (a, b) in [((i, 6), (i + 12, 6)), ((i, W - 7), (i + 12, W - 7)), ((6, i), (6, i + 12)), ((W - 7, i), (W - 7, i + 12))]:
            d.line([a, b], fill="#B8C4DA", width=4)
    cx, cy = W // 2, W // 2 - 30  # camera glyph
    d.rounded_rectangle([cx - 80, cy - 45, cx + 80, cy + 60], 16, outline="#B8C4DA", width=8)
    d.rectangle([cx - 30, cy - 65, cx + 30, cy - 45], fill="#B8C4DA")
    d.ellipse([cx - 32, cy - 22, cx + 32, cy + 42], outline="#B8C4DA", width=8)
    try: f = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSans.ttf", 34)
    except Exception: f = ImageFont.load_default()
    d.text((cx, W - 70), "photo", fill="#9AA8C2", font=f, anchor="mm")
    im.save(path)

def box(shapes, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE, adj=None, name=None):
    s = shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if adj is not None: s.adjustments[0] = adj
    if fill: s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(lw)
    else: s.line.fill.background()
    s.shadow.inherit = False
    if name: s.name = name
    s.text_frame.text = ""
    return s

def text(shapes, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=None, spacing=None):
    tb = shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    first = True
    for para in runs:  # list of paragraphs; each = list of (text, size, bold, color)
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False; p.alignment = align
        if spacing: p.space_before = Pt(spacing) if p is not tf.paragraphs[0] else Pt(0)
        for (t, sz, b, col) in para:
            r = p.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = b; r.font.name = "Arial"
            r.font.color.rgb = RGBColor.from_string(col)
    if name: tb.name = name
    return tb

def build(slide, X, Y, W, photo_dir):
    sh = slide.shapes; start = len(sh._spTree)
    GAP, TITLE_H, HEAD_H, ROW_H, RGAP = 0.15, 0.52, 0.36, 0.76, 0.07
    half = (W - GAP) / 2
    # title bar
    box(sh, X, Y, W, TITLE_H, fill=NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.18, name="Table 1 title bar")
    text(sh, X + 0.18, Y, 6.2, TITLE_H, [[("Table 1: ", 18, True, "FFFFFF"), ("Materials used to build the station", 18, False, "FFFFFF")]], name="Table 1 title")
    lx = X + W - 0.15
    for g, col in reversed(list(GROUP.items())):  # legend chips, right-aligned
        wchip = 0.22 + len(g) * 0.075
        lx -= wchip
        box(sh, lx, Y + 0.17, 0.16, 0.18, fill=col, line="FFFFFF", lw=0.75, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.3, name="Legend chip " + g)
        text(sh, lx + 0.21, Y, wchip - 0.2, TITLE_H, [[(g, 10.5, False, "FFFFFF")]], name="Legend " + g)
        lx -= 0.12
    # header row
    y = Y + TITLE_H + 0.08
    for c in range(2):
        x = X + c * (half + GAP)
        box(sh, x, y, half, HEAD_H, fill=HEAD, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.25, name=f"Header row {c + 1}")
        for (lab, dx, w, al) in [("Figure", 0.12, 0.72, PP_ALIGN.CENTER), ("Material and use", 0.94, 2.9, PP_ALIGN.LEFT),
                                 ("Qty", 3.98, 0.6, PP_ALIGN.CENTER), ("Source", 4.62, 0.94, PP_ALIGN.CENTER)]:
            text(sh, x + dx, y, w, HEAD_H, [[(lab, 12, True, NAVY)]], align=al, name="Header " + lab)
    # cards
    y0 = y + HEAD_H + 0.08
    for i, (name, qty, src, use, grp) in enumerate(ITEMS):
        c, r = divmod(i, 7)
        x = X + c * (half + GAP); yy = y0 + r * (ROW_H + RGAP); gc = GROUP[grp]
        box(sh, x, yy, half, ROW_H, fill="FFFFFF", line=LINE, lw=1, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.14, name=f"Card {i + 1} {name}")
        box(sh, x + 0.03, yy + 0.1, 0.07, ROW_H - 0.2, fill=gc, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.5, name=f"Card {i + 1} group strip")
        ph = os.path.join(photo_dir, f"item_{i + 1:02d}.png")
        if not os.path.exists(ph): ph = os.path.join(photo_dir, f"photo_{i + 1:02d}.png"); placeholder(ph, name)
        box(sh, x + 0.15, yy + 0.04, ROW_H - 0.08, ROW_H - 0.08, fill="FFFFFF", line="E1E6F0", lw=0.75, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.12, name=f"Card {i + 1} photo frame")
        pic = sh.add_picture(ph, Inches(x + 0.17), Inches(yy + 0.06), Inches(ROW_H - 0.12), Inches(ROW_H - 0.12)); pic.name = f"Photo: {name}"
        text(sh, x + 0.94, yy + 0.05, 2.98, ROW_H - 0.1, [[(name, 14, True, NAVY)], [(use, 11, False, GREY)]], anchor=MSO_ANCHOR.MIDDLE, name=f"Card {i + 1} text", spacing=1)
        qw = 0.44 if len(qty) <= 2 else 0.6
        q = box(sh, x + 4.28 - qw / 2, yy + ROW_H / 2 - 0.22, qw, 0.44, fill=PINK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.5, name=f"Card {i + 1} qty badge")
        text(sh, x + 4.28 - qw / 2, yy + ROW_H / 2 - 0.22, qw, 0.44, [[(qty, 13 if len(qty) <= 2 else 10.5, True, "FFFFFF")]], align=PP_ALIGN.CENTER, name=f"Card {i + 1} qty")
        sc = SRC[src]
        box(sh, x + 4.66, yy + ROW_H / 2 - 0.16, 0.86, 0.32, fill="FFFFFF", line=sc, lw=1.25, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.5, name=f"Card {i + 1} source tag")
        text(sh, x + 4.66, yy + ROW_H / 2 - 0.16, 0.86, 0.32, [[(src, 10, True, sc)]], align=PP_ALIGN.CENTER, name=f"Card {i + 1} source")
    H = y0 + 7 * ROW_H + 6 * RGAP - Y
    # group everything just added
    new = list(sh._spTree)[start:]
    grp = sh.add_group_shape()
    for el in new: grp._element.append(el)
    grp.name = "Table 1 Materials"
    return H

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src); slide = prs.slides[1]
    here = os.path.dirname(os.path.abspath(__file__))
    H = build(slide, 0.62, 18.6, 11.4, os.path.join(here, "materials_photos"))
    prs.save(out); print("table 11.4 x %.2f in" % H)
    # standalone file too
    p2 = Presentation(); p2.slide_width, p2.slide_height = Inches(11.8), Inches(H + 0.4)
    s2 = p2.slides.add_slide(p2.slide_layouts[6])
    build(s2, 0.2, 0.2, 11.4, os.path.join(here, "materials_photos"))
    p2.save(os.path.join(os.path.dirname(out), "Table1_materials.pptx"))
