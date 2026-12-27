"""Adds Table 2 (classifier results, column 2 bottom), three results-figure spaces, and Table 3 (learning outcomes,
column 4 above Conclusions) to the Two Lungs poster as real, editable PowerPoint tables.
Usage: python3 poster_tables.py in.pptx out.pptx"""
import sys, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

NAVY, PINK, BLUE, TEAL, GREEN, GREY = "16336B", "E8467C", "2F80C8", "1B9E77", "1B9E77", "6B6B6B"
SUB, ALT, LINE, FINAL = "E9EEF7", "F6F8FC", "C9D3E6", "FDEEF3"

def rgb(h): return RGBColor.from_string(h)

def borders(cell, color=LINE, w=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for old in tcPr.findall(qn(tag)): tcPr.remove(old)
        ln = etree.SubElement(tcPr, qn(tag), w=str(int(w * 12700)), cap="flat", cmpd="sng", algn="ctr")
        sf = etree.SubElement(ln, qn("a:solidFill")); etree.SubElement(sf, qn("a:srgbClr"), val=color)
        etree.SubElement(ln, qn("a:prstDash"), val="solid")
    # schema order: borders must come before fill
    fills = [e for e in tcPr if e.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for f in fills: tcPr.remove(f); tcPr.append(f)

def put(cell, runs, fill=None, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, m=0.05):
    """runs: list of paragraphs, each a list of (text, size, bold, color, italic)"""
    if fill: cell.fill.solid(); cell.fill.fore_color.rgb = rgb(fill)
    cell.vertical_anchor = anchor
    cell.margin_left = cell.margin_right = Inches(m); cell.margin_top = cell.margin_bottom = Inches(0.035)
    tf = cell.text_frame; tf.word_wrap = True
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        for (t, sz, b, col, it) in para:
            r = p.add_run(); r.text = t; f = r.font; f.size = Pt(sz); f.bold = b; f.italic = it; f.name = "Arial"; f.color.rgb = rgb(col)

def R(t, sz=11, b=False, col="222222", it=False): return (t, sz, b, col, it)

def title_bar(sh, x, y, w, num, text, name):
    s = sh.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.5)); s.adjustments[0] = 0.18
    s.fill.solid(); s.fill.fore_color.rgb = rgb(NAVY); s.line.fill.background(); s.shadow.inherit = False; s.name = name
    tf = s.text_frame; tf.margin_left = Inches(0.18); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    for t, b in ((f"Table {num}: ", True), (text, False)):
        r = p.add_run(); r.text = t; r.font.size = Pt(18); r.font.bold = b; r.font.name = "Arial"; r.font.color.rgb = rgb("FFFFFF")
    return s

def note(sh, x, y, w, h, text, name, size=10):
    tb = sh.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tb.name = name
    tf = tb.text_frame; tf.word_wrap = True
    for a in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, a, 0)
    r = tf.paragraphs[0].add_run(); r.text = text; r.font.size = Pt(size); r.font.italic = True; r.font.name = "Arial"; r.font.color.rgb = rgb(GREY)
    return tb

# ---------------- Table 2: results ----------------
RES = [  # #, step, added, real, shifted, total, val exact, val rw, test exact, test rw
    ("1", "Session 1 photos", "25 photos", "125", "1,914", "2,039", "78.5%", "85.3%", "80.5%", "93.4%"),
    ("2", "+ Session 2 photos", "41 photos", "205", "2,947", "5,191", "93.0%", "95.9%", "85.5%", "97.2%"),
    ("3", "+ Session 3 photos", "40 photos", "198", "2,607", "7,996", "92.5%", "95.9%", "86.5%", "96.7%"),
    ("4", "+ Video frames (sleeve, no sleeve)", "555 frames", "729*", "0", "8,725", "91.5%", "93.4%", "85.0%", "94.5%"),
    ("5", "+ Session 4 photos: final model", "40 photos", "200", "2,769", "11,704", None, None, "91.5%", "98.9%"),
]
RH = [0.42, 0.42, 0.42, 0.56, 0.56]   # rows 4 and 5 have two-line step names
def results_table(slide, X, Y, W):
    sh = slide.shapes
    title_bar(sh, X, Y, W, 2, "Image-classifier accuracy after each training step", "Table 2 title bar")
    widths = [0.35, 2.3, 0.95, 0.85, 0.85, 0.96, 0.98, 1.02, 0.98, 1.06]
    scale = W / sum(widths); widths = [w * scale for w in widths]
    rows, cols = 2 + len(RES), 10
    gf = sh.add_table(rows, cols, Inches(X), Inches(Y + 0.58), Inches(W), Inches(3.0)); gf.name = "Table 2 Classifier results"
    t = gf.table
    tblPr = t._tbl.tblPr; tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None: sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid
    for i, w in enumerate(widths): t.columns[i].width = Inches(w)
    t.rows[0].height = Inches(0.38); t.rows[1].height = Inches(0.62)
    for r in range(2, rows): t.rows[r].height = Inches(RH[r - 2])
    heads = ["#", "Training step", "Added", "Real zone pictures", "Shifted copies", "Training pictures (total)"]
    for c, h in enumerate(heads):
        t.cell(0, c).merge(t.cell(1, c))
        put(t.cell(0, c), [[R(h, 11, True, "FFFFFF")]], fill=NAVY, align=PP_ALIGN.LEFT if c == 1 else PP_ALIGN.CENTER)
    for c0, h in ((6, "Validation (Session 4)"), (8, "Test (Session 5)")):
        t.cell(0, c0).merge(t.cell(0, c0 + 1)); put(t.cell(0, c0), [[R(h, 11, True, "FFFFFF")]], fill=NAVY)
        put(t.cell(1, c0), [[R("Exact category", 10, True, NAVY)]], fill=SUB)
        put(t.cell(1, c0 + 1), [[R("Right / wrong", 10, True, NAVY)]], fill=SUB)
    for i, row in enumerate(RES):
        r = i + 2; last = i == len(RES) - 1; fill = FINAL if last else ("FFFFFF" if i % 2 == 0 else ALT)
        for c, v in enumerate(row):
            al = PP_ALIGN.LEFT if c == 1 else (PP_ALIGN.CENTER if c in (0, 2) or c >= 6 else PP_ALIGN.RIGHT)
            if v is None: runs = [[R("N/A (training)", 9.5, False, GREY, True)]]
            elif c >= 6: runs = [[R(v, 12, last, GREEN)]]
            elif c == 1: runs = [[R(v, 11, last, NAVY if last else "222222")]]
            else: runs = [[R(v, 11, False, "222222")]]
            put(t.cell(r, c), runs, fill=fill, align=al, m=0.08)
    for r in range(rows):
        for c in range(cols): borders(t.cell(r, c))
    H = 0.38 + 0.62 + sum(RH)
    note(sh, X, Y + 0.58 + H + 0.06, W, 0.45,
         "*Zone pictures cut from two hand-over-board videos (one with a sleeve, one without); they were added without shifted copies. "
         "Session 4 became training data in the final step, so it has no validation score.", "Table 2 note")
    return 0.58 + H + 0.06 + 0.45

# ---------------- Table 3: learning outcomes ----------------
LO = [
    ("Biology", "BI.3.13", PINK, "Respiratory system structures and functions.",
     "Structure of the heart and blood vessels, blood pressure, and how the circulatory and respiratory systems work together to maintain homeostasis.",
     "The heart-rate sensor keeps measuring while the student changes the breathing pace. The student sees the heart rate rise on each in-breath and fall on each out-breath, which links the respiratory and circulatory systems."),
    ("Biology", "BI.3.14", PINK, "Breathing and gas exchange mechanisms.",
     "Structure of the human respiratory system, control of breathing, and the pathway of an oxygen molecule from the air to the mitochondria.",
     "In the breathing task, students feel inhalation and exhalation in their own abdomen. The lung model shows how the diaphragm moves down to fill the lungs."),
    ("Physics", "PH.3.04", BLUE, "Communication system components and design.",
     "Basic elements of communication, how information is transmitted, and how to draw a flowchart of a communication system.",
     "The station is a small communication chain. The sensors feed the Pico W, the Pico W sends readings to the tablet over Bluetooth Low Energy, and the tablet uploads the records to the cloud over Wi-Fi."),
    ("Physics", "PH.3.05", BLUE, "Information transmission using electromagnetic radiation.",
     "Encoding information, digital versus analog data, sampling, and the effect of sampling rate on data transmission.",
     "The belt gives an analog voltage. The Pico W samples it 50 times a second and converts it to digital before sending it wirelessly, and this high sampling rate keeps the peak of every breath. The heart sensor already gives digital readings, at 100 samples a second."),
    ("Statistics", "ST.3.01", TEAL, "Survey design and population parameters.",
     "Parameter versus statistic, sampling distribution, and using a sample to estimate a population value.",
     "The 41 students who tested the station are a sample, and their results are statistics. These statistics estimate the parameters of all students, such as the mean SUS score and the 95% confidence intervals in the Results."),
    ("Mathematics", "MA.3.02", NAVY, "Applications of differentiation I.",
     "Local maximums and minimums, critical points, and using the first and second derivatives to analyze the behavior of a function.",
     "During a belly in-breath the belt signal rises, and during the out-breath it falls. Its derivative therefore changes sign from positive to negative at each local maximum. The size of the rise from a local minimum to the next local maximum shows whether the breath was diaphragmatic. During chest breathing the signal stays almost flat, with no clear critical points."),
]
def lo_table(slide, X, Y, W, row_h):
    sh = slide.shapes
    title_bar(sh, X, Y, W, 3, "Learning outcomes applied in the project", "Table 3 title bar")
    widths = [1.3, 1.9, 3.05, 4.6]; scale = W / sum(widths); widths = [w * scale for w in widths]
    gf = sh.add_table(1 + len(LO), 4, Inches(X), Inches(Y + 0.58), Inches(W), Inches(2)); gf.name = "Table 3 Learning outcomes"
    t = gf.table; tblPr = t._tbl.tblPr; tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None: sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
    for i, w in enumerate(widths): t.columns[i].width = Inches(w)
    t.rows[0].height = Inches(0.42)
    for c, h in enumerate(["Discipline", "Learning outcome", "Content", "Application in the project"]):
        put(t.cell(0, c), [[R(h, 12, True, "FFFFFF")]], fill=NAVY, align=PP_ALIGN.CENTER if c == 0 else PP_ALIGN.LEFT, m=0.08)
    for i, (disc, code, col, title, content, app) in enumerate(LO):
        r = i + 1; t.rows[r].height = Inches(row_h[i]); fill = "FFFFFF" if i % 2 == 0 else ALT
        put(t.cell(r, 0), [[R(disc, 12, True, "FFFFFF")], [R(f"({code})", 11, False, "FFFFFF")]], fill=col)
        put(t.cell(r, 1), [[R(title, 11.5, True, NAVY)]], fill=fill, align=PP_ALIGN.LEFT, m=0.08)
        put(t.cell(r, 2), [[R(content, 10.5, False, "3A3A3A")]], fill=fill, align=PP_ALIGN.LEFT, m=0.08)
        put(t.cell(r, 3), [[R(app, 11, False, "222222")]], fill=fill, align=PP_ALIGN.LEFT, m=0.08)
    for r in range(1 + len(LO)):
        for c in range(4): borders(t.cell(r, c))
    return 0.58 + 0.42 + sum(row_h)

def fig_spaces(slide, X, Y, W, H, n=3, gap=0.15):
    w = (W - gap * (n - 1)) / n
    for i in range(n):
        s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(X + i * (w + gap)), Inches(Y), Inches(w), Inches(H))
        s.adjustments[0] = 0.06; s.fill.solid(); s.fill.fore_color.rgb = rgb("FAFBFD"); s.shadow.inherit = False
        s.line.color.rgb = rgb("B8C4DA"); s.line.width = Pt(1.25); s.line.dash_style = 4  # dash
        s.name = f"Results figure space {i + 1} (delete when the figure is in)"
        tf = s.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        for j, line in enumerate((f"Results figure {i + 1}", f"{w:.1f} × {H:.1f} in")):
            pp = p if j == 0 else tf.add_paragraph(); pp.alignment = PP_ALIGN.CENTER
            r = pp.add_run(); r.text = line; r.font.size = Pt(12); r.font.name = "Arial"; r.font.color.rgb = rgb("8C9AB5")

if __name__ == "__main__":
    prs = Presentation(sys.argv[1]); s = prs.slides[0]
    # column 2, Results box: 12.94..23.52 wide, results area from ~22.3 to 34.7
    RX, RW, BOTTOM = 13.08, 10.3, 34.62
    TH = 0.58 + 0.38 + 0.62 + sum(RH) + 0.06 + 0.45      # table 2 block height
    ty = BOTTOM - TH
    results_table(s, RX, ty, RW)
    FH = 2.35; fy = ty - 0.15 - FH
    fig_spaces(s, RX, fy, RW, FH)
    # column 4: Table 3 ends just above the Conclusions heading (y 13.27)
    LX, LW = 35.58, 10.88
    rh = [1.12, 0.9, 1.02, 1.25, 1.12, 1.4]
    LH = 0.58 + 0.42 + sum(rh)
    lo_table(s, LX, 13.12 - LH, LW, rh)
    prs.save(sys.argv[2])
    print("Table 2 top %.2f in, figure row %.2f-%.2f in, text space in Results 22.35-%.2f in (%.2f in)" % (ty, fy, fy + FH, fy - 0.12, fy - 0.12 - 22.35))
    print("Table 3: %.2f-%.2f in (%.2f tall); analysis space above it 1.95-%.2f in" % (13.12 - LH, 13.12, LH, 13.12 - LH - 0.12))
