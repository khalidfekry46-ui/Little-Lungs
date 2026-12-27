import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
# right lung, front view: lateral (rounded) side on the left, medial (heart-facing) side on the right
ctrl = [(0.56, 0.00), (0.72, 0.06), (0.83, 0.25), (0.88, 0.52), (0.84, 0.72), (0.90, 0.92), (0.99, 1.18), (0.97, 1.36),
        (0.80, 1.32), (0.55, 1.27), (0.30, 1.32), (0.08, 1.42), (0.00, 1.26), (0.01, 0.92), (0.08, 0.58), (0.20, 0.27), (0.37, 0.06)]
def curve(c, k=10):
    n = len(c); pts = []
    for i in range(n):
        p0, p1, p2, p3 = (np.array(c[(i + j) % n]) for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, k, endpoint=False):
            pts.append(0.5 * (2*p1 + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t**3))
    return pts
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
s = prs.slides.add_slide(prs.slide_layouts[6])
bg = s.background.fill; bg.solid(); bg.fore_color.rgb = RGBColor(0x0B, 0x1F, 0x45)
for x0, col, name in ((2.6, "FFFFFF", "Right lung icon (white)"), (7.9, "AFD8F5", "Right lung icon (light blue)")):
    size, y0 = 3.4, 0.9
    P = [(Emu(int(Inches(x0 + px * size))), Emu(int(Inches(y0 + py * size)))) for px, py in curve(ctrl)]
    fb = s.shapes.build_freeform(*P[0], scale=1.0); fb.add_line_segments(P[1:], close=True)
    sh = fb.convert_to_shape(); sh.name = name
    sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor.from_string(col); sh.line.fill.background(); sh.shadow.inherit = False
    tb = s.shapes.add_textbox(Inches(x0 - 0.5), Inches(6.2), Inches(size + 1), Inches(0.5))
    p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = name.split("(")[1].rstrip(")").capitalize(); r.font.size = Pt(16); r.font.color.rgb = RGBColor(0xCF, 0xD8, 0xE6); r.font.name = "Arial"
prs.save("Right_lung_icons.pptx")
