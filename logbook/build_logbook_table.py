"""Table-style logbook (like the Week | Portfolio | Poster | Prototype | Meetings layout), following the logbook rubric:
meetings with leaders and team, EDP steps, poster, portfolio, prototype and teamwork.
Each week is one row; the photos of that week sit in an evidence row right under it.
Usage: python3 build_logbook_table.py <media_dir> <cover.png> <out.docx>
media_dir: the word/media folder of Khalid's edited logbook (image2.jpg ... image22.jpg)."""
import sys, os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image

media, cover, out = sys.argv[1:4]
NAVY, PINK, BLACK = RGBColor(0x16, 0x2C, 0x4E), RGBColor(0xCC, 0x46, 0x77), RGBColor(0, 0, 0)
NAVY_HEX, LIGHT, EVID = "162C4E", "F4F6FA", "FBFBFD"

# ---------- figures: number -> (images, caption) ----------
FIG = {
    1: (["image2.jpg"], "First cardboard draft of the chest board"),
    2: (["image3.jpg"], "Marker colours chosen for painting the organs"),
    3: (["image4.jpg"], "Windpipe piece during construction"),
    4: (["image5.jpeg"], "Station app repository on GitHub"),
    5: (["image6.jpg", "image7.jpg"], "Hand-made organ pieces"),
    6: (["image8.jpg"], "Measuring the organ zones on the wooden board"),
    7: (["image9.jpg"], "Board with magnets and ArUco markers"),
    8: (["image10.jpg"], "Fully assembled chest board"),
    9: (["image12.jpg"], "Sample of the photo dataset"),
    10: (["image11.jpg"], "App showing what the AI sees in each zone"),
    11: (["image13.jpg"], "Image classification pipeline"),
    12: (["image14.jpg"], "What MobileNetV2 sees"),
    13: (["image15.jpg"], "Wiring the Raspberry Pi Pico W"),
    14: (["image16.jpg"], "Slide potentiometer and XL4015 buck converter"),
    15: (["image17.jpg"], "Testing the MG996R servo"),
    16: (["image18.jpg"], "Breathing belt worn on the abdomen"),
    17: (["image19.jpg"], "Analysing heart sensor data in RStudio"),
    18: (["image20.jpg"], "Belt test labelling each breath"),
    19: (["image22.jpg"], "Materials table design"),
    20: (["image21.jpg"], "Final Two Lungs poster"),
}

# ---------- weeks: (label, dates, portfolio, poster, prototype, meetings, figures) ----------
# Each cell is a list of (date, text, check) where check=True marks a line to confirm (yellow).
WEEKS = [
    ("Week 1", "13/09 – 17/09",
     [("13/9", "Researched the Egypt grand challenges and chose improving the scientific and technological environment for all as the main challenge of the project.", False),
      ("17/9", "Wrote the section about overcrowded classrooms in the portfolio, using the data on the number of students per class in Egyptian public schools.", False)],
     [], [],
     [("13/9", "The Grade 12 capstone challenge was announced. I formed the team with Mahmoud Mohamed and Hamza Ahmed and set the rules for our communication.", False),
      ("", "✔ Attended & actively prepared (leader orientation and team kickoff).", True)],
     []),
    ("Weeks 2 – 3", "20/09 – 01/10",
     [("22/9", "Researched the lack of interactive and automated assessment tools in schools and identified 3 topics about the problem and 3 about the solution.", False),
      ("22/9", "Wrote 2 of the researched topics in the research section of the portfolio.", False)],
     [],
     [("1/10", "Suggested the first idea of the project (EDP: brainstorming): a learning station with lung, heart and brain tests, a fixed front camera and a tablet that gives the instructions.", False)],
     [("", "✔ Attended & actively prepared (team research meetings and leader review).", True)],
     []),
    ("Week 4", "04/10 – 08/10",
     [("", "Submitted Capstone Journal 1.", True)],
     [],
     [("3/10", "Redesigned the idea into one chest anatomy assembly station: a vertical board, five organ pieces, a Huawei tablet that runs the AI and a Raspberry Pi Pico.", False)],
     [("7/10", "Agreed with the team on the two tasks of the station: organ assembly graded by the camera, then breathing and heart rate measured by sensors.", False),
      ("", "✔ Attended & actively prepared (team planning meeting).", True)],
     []),
    ("Week 5", "11/10 – 15/10",
     [("12/10", "Wrote the design requirements: placement accuracy, breath labelling accuracy, heart rate within ±5 bpm, response time, cloud storage and usability measured by the SUS questionnaire.", False),
      ("14/10", "Completed selection of prototype section in the portfolio.", False)],
     [], [],
     [("14/10", "Filled the review panel and presented the idea to our capstone teachers with the team.", False),
      ("", "✔ Attended & actively prepared (capstone review panel).", True)],
     []),
    ("Week 6", "18/10 – 22/10",
     [("", "Submitted Capstone Journal 2.", True)],
     [],
     [("19/10", "Made the list of materials to buy: Raspberry Pi Pico W, MG996R servo, MAX30100 sensor, slide potentiometer, XL4015 converter and three 18650 cells.", False),
      ("21/10", "Built the first cardboard draft of the chest board to test the size and the position of each organ (figure 1).", False)],
     [("", "✔ Attended & actively prepared (leader progress check).", True)],
     [1]),
    ("Week 7", "25/10 – 29/10",
     [], [],
     [("26/10", "Ordered the wooden human chest board from a carpenter shop, with a raised stage that holds the tablet in front of the board.", False),
      ("28/10", "Chose and bought the marker colours for painting the organ pieces (figure 2).", False),
      ("28/10", "Started building the windpipe piece from recycled cardboard (figure 3).", False)],
     [("", "✔ Attended & actively prepared (weekly capstone meeting).", True)],
     [2, 3]),
    ("Week 8", "01/11 – 05/11",
     [("", "Submitted Capstone Journal 3.", True)],
     [],
     [("2/11", "Cut the lungs, heart and diaphragm pieces from recycled cardboard and gave both lungs the same colour but different shapes.", False),
      ("4/11", "Fixed 10 neodymium magnets on the board to hold the five organ pieces in their places.", False)],
     [("", "✔ Attended & actively prepared (team alignment and leader review).", True)],
     []),
    ("Week 9", "08/11 – 12/11",
     [], [],
     [("10/11", "Started building the station app as a website on GitHub Pages, with the student form, the operator PIN and the pages of both tasks (figure 4).", False),
      ("10/11", "Added an on-screen assistant that reads the instructions of every page aloud and shows them as text.", False)],
     [("12/11", "Planned the test flow with the team: Task 1 (anatomy assembly) first, then Task 2 (breathing and heart rate), with the score given out of 10.", False),
      ("", "✔ Attended & actively prepared (leader milestone review).", True)],
     [4]),
    ("Week 10", "15/11 – 19/11",
     [("", "Submitted Capstone Journal 4.", True)],
     [],
     [("15/11", "Painted the lung pieces with glossy paint and drew the bronchi and blood vessels on them, then painted the heart and the diaphragm (figure 5).", False),
      ("18/11", "Measured the five organ zones on the wooden board (figure 6) and glued four ArUco markers in its corners (figure 7).", False),
      ("18/11", "Added a board check to the app that finds the markers, straightens the board and cuts out each zone.", False),
      ("19/11", "Organized the photos into 10 categories (figure 9) and checked in the app what the AI sees in each zone (figure 10).", False),
      ("20/11", "Chose MobileNetV2 for transfer learning, because training a model from zero needs far more photos than the team had (figures 11 and 12), and trained a small network on its 1,280 features.", False)],
     [("19/11", "Led the team in collecting photo sessions 1 and 2 on the assembled board (figure 8), changing the phone, the lamp and the camera tilt.", False),
      ("", "✔ Attended & actively prepared (leader analysis review).", True)],
     [5, 6, 7, 8, 9, 10, 11, 12]),
    ("Week 11", "22/11 – 26/11",
     [], [],
     [("22/11", "Collected session 3 (desk lamp, tilted camera) and two videos of hands moving over the board.", False),
      ("23/11", "Collected session 4 and kept session 5 (40 photos) apart as unseen test data. Set the 80% rule, so unsure zones go to the operator.", False),
      ("23/11", "Wired the Pico W, the slide potentiometer, the XL4015 converter and the servo, and connected the Pico to the tablet over Bluetooth (figures 13, 14 and 15).", False),
      ("24/11", "Made the camera wait for a still board and stop the student's clock when a corner marker is covered.", False),
      ("24/11", "Built the first breathing belt from a strap, a cord and a rubber band (figure 16).", False)],
     [("22/11", "Checked the labels of the photos with the team, fixed 45 of them and retrained the model.", False),
      ("", "✔ Attended & actively prepared (defense rehearsal and leader pre-review).", True)],
     [13, 14, 15, 16]),
    ("Week 12", "29/11 – 03/12",
     [("3/12", "Organized the evidence photos and wrote the logbook.", False),
      ("", "Submitted Capstone Journal 5.", True)],
     [("2/12", "Made the classifier results table, the circuit diagram and the new “Two Lungs” title banner for the poster.", False),
      ("3/12", "Designed the materials table with a photo of every component (figure 19).", False),
      ("3/12", "Wrote the analysis, the conclusions and the recommendation sections, and made the learning outcomes table.", False),
      ("3/12", "Revised the abstract, the results and the learning outcomes, and finalized the design of the poster (figure 20).", False)],
     [("29/11", "Recorded a heart-rate pilot with the MAX30100 and analysed it in RStudio against pulses counted by hand (figure 17). Learned R from YouTube tutorials to do this.", False),
      ("30/11", "Prepared the data collection: printable recording sheets, a phone page for the reading and graph questions, and the SUS questionnaire.", False),
      ("1/12", "Built the belt test page, which labels every breath as belly or chest from one abdomen belt after three practice breaths (figure 18).", False)],
     [("29/11", "Finalized the four design requirements of the project with the team.", False),
      ("", "✔ Attended & actively prepared (final teacher sign-off and team wrap-up).", True)],
     [17, 18, 19, 20]),
]

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(0)

# cover: full-page picture
sec = doc.sections[0]; sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, m, Inches(0))
sec.header_distance = sec.footer_distance = Inches(0)
p = doc.add_paragraph(); p.add_run().add_picture(cover, width=Inches(8.5), height=Inches(10.98))

body = doc.add_section(WD_SECTION.NEW_PAGE)
for m in ("left_margin", "right_margin"): setattr(body, m, Inches(0.55))
body.top_margin, body.bottom_margin = Inches(0.6), Inches(0.6)
body.header_distance = body.footer_distance = Inches(0.3)
body.header.is_linked_to_previous = False; body.footer.is_linked_to_previous = False
hp = body.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("Khalid Walid  |  Logbook  |  Two Lungs, Group 29336"); r.font.size = Pt(8)
fp = body.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = fp.add_run(); r.font.size = Pt(9)
for t, v in (("begin", None), (None, "PAGE"), ("end", None)):
    e = OxmlElement("w:fldChar" if t else "w:instrText")
    if t: e.set(qn("w:fldCharType"), t)
    else: e.set(qn("xml:space"), "preserve"); e.text = v
    r._r.append(e)

# title block, like the reference logbook
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Logbook"); r.bold = True; r.font.size = Pt(20); r.font.name = "Cambria"; r.font.color.rgb = NAVY
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Two Lungs: Smart Chest Anatomy Test Station"); r.bold = True; r.font.size = Pt(12); r.font.name = "Cambria"; r.font.color.rgb = PINK
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER; t.paragraph_format.space_after = Pt(8)
r = t.add_run("Student Name: Khalid Walid  |  Student ID: 2924022  |  Group No. 29336  |  Grade 12, Semester 1 (2026/2027)"); r.font.size = Pt(10)

def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcol); tcPr.append(s)

def borders(table, color="9AA8C2", sz="6"):
    tblPr = table._tbl.tblPr; b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), sz); e.set(qn("w:color"), color); b.append(e)
    tblPr.append(b)

def no_borders(table):
    tblPr = table._tbl.tblPr; b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "nil"); b.append(e)
    tblPr.append(b)

def keep_row(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if header: trPr.append(OxmlElement("w:tblHeader"))

def fill(cell, lines):
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    first = True
    if not lines:
        p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("–"); r.font.color.rgb = RGBColor(0x8C, 0x9A, 0xB5); return
    for date, text, check in lines:
        p = cell.paragraphs[0] if first else cell.add_paragraph(); first = False
        p.paragraph_format.space_after = Pt(4)
        if date:
            r = p.add_run(date + ": "); r.bold = True; r.font.color.rgb = NAVY
        r = p.add_run(text)
        if check: r.font.highlight_color = WD_COLOR_INDEX.YELLOW

W = [0.85, 1.55, 1.55, 1.95, 1.5]           # inches, total 7.4
HEAD = ["Week", "Portfolio", "Poster", "Prototype (EDP steps)", "Meetings (leaders and team)"]
tab = doc.add_table(rows=1, cols=5); tab.alignment = WD_TABLE_ALIGNMENT.CENTER; tab.autofit = False; borders(tab)
for i, (c, h) in enumerate(zip(tab.rows[0].cells, HEAD)):
    c.width = Inches(W[i]); shade(c, NAVY_HEX)
    p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(h); r.bold = True; r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); r.font.size = Pt(10.5)
keep_row(tab.rows[0], header=True)

def evidence_row(nums):
    row = tab.add_row(); cells = row.cells
    m = cells[0].merge(cells[4]); shade(m, EVID)
    p = m.paragraphs[0]; r = p.add_run("Evidence"); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = PINK
    # wide figures get their own line; the rest go up to 3 per line
    items = []
    for n in nums:
        imgs, cap = FIG[n]
        ws, hs = zip(*[Image.open(os.path.join(media, f)).size for f in imgs])
        aspect = sum(w / h for w, h in zip(ws, hs))
        items.append((n, imgs, cap, aspect))
    lines, cur = [], []
    for it in items:
        if it[3] > 1.6:
            if cur: lines.append(cur); cur = []
            lines.append([it])
        else:
            cur.append(it)
            if len(cur) == 3: lines.append(cur); cur = []
    if cur: lines.append(cur)
    for line in lines:
        inner = m.add_table(rows=2, cols=len(line)); no_borders(inner); inner.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, (n, imgs, cap, aspect) in enumerate(line):
            colw = 7.2 / len(line)
            h = 2.0 if len(line) > 1 else 2.6
            if aspect * h > colw - 0.15: h = (colw - 0.15) / aspect
            c = inner.cell(0, j); pp = c.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for f in imgs:
                w0, h0 = Image.open(os.path.join(media, f)).size
                pp.add_run().add_picture(os.path.join(media, f), height=Inches(h))
                if f != imgs[-1]: pp.add_run("  ")
            cp = inner.cell(1, j).paragraphs[0]; cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(4)
            rr = cp.add_run(f"Figure {n} – {cap}"); rr.italic = True; rr.font.size = Pt(9); rr.font.color.rgb = BLACK
    m.add_paragraph().paragraph_format.space_after = Pt(0)

for i, (label, dates, port, post, proto, meet, figs) in enumerate(WEEKS):
    row = tab.add_row(); keep_row(row); cells = row.cells
    for j, c in enumerate(cells): c.width = Inches(W[j])
    shade(cells[0], LIGHT)
    p = cells[0].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(label); r.bold = True; r.font.color.rgb = NAVY; r.font.size = Pt(11)
    p2 = cells[0].add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run(dates); r.font.size = Pt(9)
    fill(cells[1], port); fill(cells[2], post); fill(cells[3], proto); fill(cells[4], meet)
    if figs: evidence_row(figs)

doc.save(out)
print("saved", out)
