"""Builds Khalid_Walid_Logbook_29336.docx: the portfolio-style cover, then week by week entries with figures.
Usage: python3 build_logbook.py <photos_dir> <out.docx>
photos_dir holds 01_...jpg to 20_...jpg (the same files as the Drive folder "Khalid Walid photos")."""
import sys, os, glob
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logbook_entries import WEEKS, FIGS

NAVY, PINK, GREY = RGBColor(0x16, 0x2C, 0x4E), RGBColor(0xCC, 0x46, 0x77), RGBColor(0x59, 0x59, 0x59)
photos, out = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(2)

# cover: full-bleed picture in its own zero-margin section
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, m, Inches(0))
sec.header_distance = sec.footer_distance = Inches(0)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
p.add_run().add_picture(os.path.join(here, "cover.png"), width=Inches(8.5), height=Inches(10.98))

body = doc.add_section(WD_SECTION.NEW_PAGE)
for m in ("left_margin", "right_margin"): setattr(body, m, Inches(1))
body.top_margin, body.bottom_margin = Inches(0.9), Inches(0.9)
body.header_distance = body.footer_distance = Inches(0.4)
body.header.is_linked_to_previous = False; body.footer.is_linked_to_previous = False
hp = body.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("Khalid Walid  |  Logbook  |  Two Lungs, Group 29336"); r.font.size = Pt(9); r.font.color.rgb = GREY
fp = body.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run(); r.font.size = Pt(10)
for t, v in (("begin", None), (None, "PAGE"), ("end", None)):
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = v; r._r.append(e)

def week_heading(n, rng):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(14); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"Week {n}"); r.bold = True; r.font.size = Pt(16); r.font.name = "Cambria"; r.font.color.rgb = NAVY
    r = p.add_run(f"  |  Date: {rng}"); r.font.size = Pt(13); r.font.name = "Cambria"; r.font.color.rgb = PINK
    # thin pink rule under the heading
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "E8467C")): bt.set(qn(k), v)
    b.append(bt); pPr.append(b)

def day(date, est):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(6); p.paragraph_format.keep_with_next = True
    r = p.add_run(date + ":"); r.bold = True; r.underline = True
    if est: r.font.highlight_color = WD_COLOR_INDEX.YELLOW

def bullet(text):
    p = doc.add_paragraph(); f = p.paragraph_format
    f.left_indent = Inches(0.45); f.first_line_indent = Inches(-0.25); f.space_after = Pt(3)
    p.add_run("-\t" + text)
    f.tab_stops.add_tab_stop(Inches(0.45))

def figure(n):
    path = sorted(glob.glob(os.path.join(photos, f"{n:02d}_*.jpg")))[0]
    w, h = Image.open(path).size
    maxw, maxh = 4.2, 2.9
    width = min(maxw, maxh * w / h)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_after = Pt(8)
    r = c.add_run(f"Figure {n} – {FIGS[n]}"); r.italic = True; r.font.size = Pt(10); r.font.color.rgb = GREY

for n, rng, days in WEEKS:
    week_heading(n, rng)
    for date, est, bullets, figs in days:
        day(date, est)
        for b in bullets: bullet(b)
        for k in figs: figure(k)

doc.save(out)
print("saved", out)
