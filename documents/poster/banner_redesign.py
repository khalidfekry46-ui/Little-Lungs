"""Redesign the Two Lungs poster's title banner and section headings, keeping everything editable.
Usage: python3 banner_redesign.py in.pptx school_logo.png ministry_logo.png out.pptx"""
import sys, io, math, copy
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

IN, SCHOOL, MINISTRY, OUT = sys.argv[1:5]
NAVY, NAVY2, PINK, PINK_D, PINK_L, TEAL, WHITE, INKG = "0B1F45", "16336B", "E8467C", "C2385A", "FDE3EC", "1585A0", "FFFFFF", "41505E"
rgb = lambda h: RGBColor.from_string(h)
prs = Presentation(IN)
s = prs.slides[0]
sh = {x.name: x for x in s.shapes}


def drop(name):
    e = sh[name]._element; e.getparent().remove(e)


def png(img):
    b = io.BytesIO(); img.save(b, "PNG"); b.seek(0); return b


def fill(shape, color, line=None, lw=None):
    shape.fill.solid(); shape.fill.fore_color.rgb = rgb(color)
    if line: shape.line.color.rgb = rgb(line); shape.line.width = Pt(lw or 1)
    else: shape.line.fill.background()
    shape.shadow.inherit = False


def para(tf, runs, size, align=PP_ALIGN.CENTER, font="Arial", first=True):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    for text, color, bold, italic in runs:
        r = p.add_run(); r.text = text
        f = r.font; f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = font; f.color.rgb = rgb(color)
    return p


def textbox(group, x, y, w, h, runs, size, align=PP_ALIGN.CENTER, name=None):
    tb = group.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.word_wrap = True
    para(tf, runs, size, align)
    if name: tb.name = name
    return tb


# ======================= 1. title banner =======================
for n in ("Little Lungs project title", "School name", "Grade, semester, year and group", "Team members",
          "Key words — blank white writing area", "Rectangle: Rounded Corners 36", "TextBox 38", "Rectangle: Rounded Corners 40",
          "Picture 48", "Picture 67"):
    drop(n)

g = s.shapes.add_group_shape(); g.name = "Title banner"
X0, Y0, W, H = 12.85, 0.32, 21.08, 5.66
card = g.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(X0), Inches(Y0), Inches(W), Inches(H))
card.adjustments[0] = 0.06; fill(card, WHITE, PINK, 4); card.name = "Banner card"

# school logo recoloured to greys (black / grey / white only)
im = Image.open(SCHOOL).convert("RGBA")
a = np.asarray(im).astype(float)
lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
lum = np.clip((lum - 40) / (235 - 40), 0, 1) ** 1.15 * 255          # stretch: brown -> near black, tan -> grey, white stays white
out = np.dstack([lum, lum, lum, a[..., 3]]).astype(np.uint8)
school = Image.fromarray(out, "RGBA")
lh = 3.0
pic = g.shapes.add_picture(png(school), Inches(X0 + 0.45), Inches(Y0 + 0.4), height=Inches(lh)); pic.name = "School logo (greyscale)"
mi = Image.open(MINISTRY).convert("RGBA"); ma = np.asarray(mi)
keep = (ma[..., 3] > 10) & (ma[..., :3].min(2) < 245)          # crop the empty margin only; the logo itself is untouched
ys, xs = np.where(keep); mi = mi.crop((xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5))
mh = 3.1
mpic = g.shapes.add_picture(png(mi), Inches(X0 + W - 0.5 - mh), Inches(Y0 + 0.4), height=Inches(mh)); mpic.name = "Ministry logo"


# lung icon: one lung drawn as an editable freeform, then the same lung mirrored
def lung_points(flip):
    """Outline of a left-side lung (apex up, flat medial edge on the right), as a smooth closed curve."""
    pts = []
    # control polygon (x, y) in a 1 x 1.45 box, traced clockwise from the apex
    ctrl = [(0.55, 0.0), (0.75, 0.08), (0.86, 0.30), (0.86, 0.62), (0.80, 0.80), (0.92, 0.98), (1.0, 1.25), (0.96, 1.42),
            (0.70, 1.32), (0.42, 1.36), (0.14, 1.45), (0.02, 1.30), (0.02, 0.95), (0.10, 0.55), (0.24, 0.22), (0.38, 0.05)]
    n = len(ctrl)
    for i in range(n):                                       # Catmull-Rom spline through the control points
        p0, p1, p2, p3 = ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n]
        for t in np.linspace(0, 1, 8, endpoint=False):
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            pts.append((1 - x if flip else x, y))
    return pts


def lung(group, x, y, size, flip, name):
    lg = group.shapes.add_group_shape(); lg.name = name
    S = lambda px, py: (Emu(int(Inches(x + px * size))), Emu(int(Inches(y + py * size))))
    pts = lung_points(flip)
    fb = lg.shapes.build_freeform(*S(*pts[0]), scale=1.0)
    fb.add_line_segments([S(*p) for p in pts[1:]], close=True)
    body = fb.convert_to_shape(); fill(body, PINK, PINK_D, 2.5); body.name = "Lung"
    # bronchus and branches (white), from the medial edge
    mx = (lambda v: 1 - v if flip else v)
    segs = [((0.80, 0.02), (0.72, 0.50)), ((0.72, 0.50), (0.45, 0.78)), ((0.45, 0.78), (0.25, 1.05)), ((0.45, 0.78), (0.50, 1.18)),
            ((0.72, 0.50), (0.62, 0.95)), ((0.62, 0.95), (0.78, 1.20)), ((0.72, 0.50), (0.42, 0.40)), ((0.42, 0.40), (0.30, 0.25))]
    for k, ((ax, ay), (bx, by)) in enumerate(segs):
        c = lg.shapes.add_connector(1, *S(mx(ax), ay), *S(mx(bx), by))
        c.line.color.rgb = rgb(NAVY if k == 0 else WHITE); c.line.width = Pt(9 if k == 0 else 5); c.name = "Airway"
    return lg


L = 1.68   # lung icon size (height = 1.45 x this)
title_w = 9.3
tx = X0 + (W - title_w) / 2
lung(g, tx - L + 0.2, Y0 + 0.36, L, False, "Left lung icon")
lung(g, tx + title_w - 0.2, Y0 + 0.36, L, True, "Right lung icon (mirrored)")
textbox(g, tx, Y0 + 0.3, title_w, 2.05, [("Two ", NAVY, True, False), ("Lungs", PINK, True, False)], 118, name="Project title")
textbox(g, tx - 1.2, Y0 + 2.42, title_w + 2.4, 0.5, [("October 11th District STEM High School", INKG, False, True)], 30, name="School name")
textbox(g, tx - 1.2, Y0 + 2.92, title_w + 2.4, 0.5, [("Grade 12  ·  Semester 1  ·  2026/2027  ·  Group 29336", TEAL, True, False)], 28, name="Grade, semester, year and group")
textbox(g, tx - 1.2, Y0 + 3.42, title_w + 2.4, 0.55, [("Khalid Walid  –  Hamza Ahmed  –  Mahmoud Mohamed", NAVY, True, False)], 32, name="Team members")

# key words row
ky = Y0 + 4.42
kp = g.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(X0 + 0.45), Inches(ky), Inches(3.3), Inches(0.82))
kp.adjustments[0] = 0.5; fill(kp, NAVY); kp.name = "Key words label"
tf = kp.text_frame; tf.margin_left = tf.margin_right = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
para(tf, [("Key words", WHITE, True, False)], 30)
kf = g.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(X0 + 3.95), Inches(ky), Inches(W - 4.4), Inches(0.82))
kf.adjustments[0] = 0.5; fill(kf, PINK_L, PINK, 1.5); kf.name = "Key words field"
tf = kf.text_frame; tf.margin_left = Inches(0.35); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
para(tf, [("Image classification  ·  Diaphragmatic breathing  ·  Anatomy assessment  ·  Heart rate  ·  Usability", NAVY, False, False)], 24, PP_ALIGN.LEFT)

# ======================= 2. section headings =======================
SECTIONS = ["Abstract", "Introduction", "Materials & Methods", "Materials & Methods continuation", "Results", "Analysis",
            "Analysis continuation", "Conclusions", "Recommendation", "Literature Cited", "Acknowledgements", "For Further Information"]
ICON = {n: f"Enhancement {n}" for n in SECTIONS}
ICON["Materials & Methods continuation"] = "Enhancement Methods continuation"
ICON["Analysis continuation"] = "Enhancement Analysis continuation"
TITLE = {"Materials & Methods continuation": ("Materials & Methods", " (continued)"), "Analysis continuation": ("Analysis", " (continued)")}
ovals = [x for x in s.shapes if x.name.startswith("Oval")]

for n in SECTIONS:
    head = sh[f"{n} — heading"]; rule = sh[f"{n} — pink heading rule"]; icon = sh[ICON[n]]
    x, y, w = head.left, head.top, head.width
    h = rule.top + rule.height - head.top                        # heading now fills the old rule's space too
    drop(f"{n} — pink heading rule")
    head.height = h
    fill(head, NAVY2)
    head.fill.solid(); head.fill.fore_color.rgb = rgb(NAVY2)
    tf = head.text_frame
    for p in list(tf.paragraphs)[1:]: p._p.getparent().remove(p._p)
    tf.paragraphs[0]._p.clear() if False else None
    for r in list(tf.paragraphs[0].runs): r._r.getparent().remove(r._r)
    tf.margin_left = Inches(1.45); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    main, extra = TITLE.get(n, (n, ""))
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r = p.add_run(); r.text = main; r.font.size = Pt(40); r.font.bold = True; r.font.name = "Arial"; r.font.color.rgb = rgb(WHITE)
    if extra:
        r = p.add_run(); r.text = extra; r.font.size = Pt(30); r.font.bold = False; r.font.name = "Arial"; r.font.color.rgb = rgb("F7B3C8")
    # pink stripe under the heading? no: a pink badge carries the colour instead
    # badge: the nearest old oval becomes a pink circle with a white ring, straddling the left of the bar
    cy = y + h / 2
    ov = min(ovals, key=lambda o: abs((o.top + o.height / 2) - cy) + abs(o.left - x))
    ovals.remove(ov)
    d = int(h * 1.42)
    ov.left, ov.top, ov.width, ov.height = int(x + Inches(0.18)), int(cy - d / 2), d, d
    fill(ov, PINK, WHITE, 3.5)
    # icon recoloured white, centred in the badge, above it
    im = Image.open(io.BytesIO(icon.image.blob)).convert("RGBA")
    a = np.asarray(im).copy(); a[..., :3] = 255
    white = Image.fromarray(a, "RGBA")
    k = 0.62 * d / max(icon.width, icon.height)
    iw, ih = int(icon.width * k), int(icon.height * k)
    newi = s.shapes.add_picture(png(white), int(ov.left + (d - iw) / 2), int(ov.top + (d - ih) / 2), iw, ih)
    newi.name = f"{n} icon"
    e = icon._element; e.getparent().remove(e)
    # keep the badge above the bar and the icon above the badge (move both to the end of the shape tree)
    tree = s.shapes._spTree
    tree.remove(ov._element); tree.append(ov._element)
    tree.remove(newi._element); tree.append(newi._element)

prs.save(OUT)
print("saved", OUT)
