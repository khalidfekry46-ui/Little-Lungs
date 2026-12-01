const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e4649a6c-3ec5-494f-952f-57856716c33d_40577639-7e54-4874-82e6-ce0b4df565c4/pptx/scripts/apply_theme.js");
const P = require("/home/claude/poster/data/progress.json");
const THEME = { name: "Little Lungs", headFontFace: "Arial", bodyFontFace: "Arial",
  colors: { dk1: "222222", lt1: "FFFFFF", dk2: "555555", lt2: "F2F2F2", accent1: "1B9E77", accent2: "D95F02", accent3: "2F6FDB",
            accent4: "7570B3", accent5: "E7A24A", accent6: "666666", hlink: "2F6FDB", folHlink: "7570B3" } };
(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  pres.defineSlideMaster({ title: "Table", background: { color: "FFFFFF" }, objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.35, w: 12.3, h: 0.7, fontSize: 30, bold: true, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "Title" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.05, w: 12.3, h: 0.45, fontSize: 14, color: C.text2, valign: "top", align: "left", margin: 0 }, text: "Subtitle" } } ] });
  pres.addSection({ title: "Results" });
  const s = pres.addSlide({ masterName: "Table", sectionTitle: "Results" });
  s.addText("The camera AI improved as photo sessions were added", { placeholder: "title" });
  s.addText("Each step retrains the model with everything above it. Session 4 checked each step (validation); Session 5 was kept apart as the final test.", { placeholder: "body" });
  const pct = x => (100 * x).toFixed(1) + "%";
  const HB = { bold: true, color: C.text1, fontSize: 13, valign: "middle", fill: { color: "F2F2F2" } };
  const H = (t, o = {}) => ({ text: t, options: Object.assign({}, HB, o) });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontSize: 14, color: C.text1, valign: "middle" }, o) });
  const res = (t, o = {}) => cell(t, Object.assign({ color: C.accent1, align: "right" }, o));
  const num = t => cell(t, { align: "right" });
  const head1 = [H("#", { rowspan: 2, align: "center" }), H("Training step", { rowspan: 2 }), H("Added", { rowspan: 2 }),
    H("Real zone pictures", { rowspan: 2, align: "right" }), H("Shifted copies", { rowspan: 2, align: "right" }),
    H("Training pictures (total)", { rowspan: 2, align: "right" }),
    H("Validation (Session 4)", { colspan: 2, align: "center" }), H("Test (Session 5)", { colspan: 2, align: "center" })];
  const head2 = [H("Exact name", { align: "right" }), H("Right / wrong", { align: "right" }), H("Exact name", { align: "right" }), H("Right / wrong", { align: "right" })];
  const names = ["Session 1 photos", "+ Session 2 photos", "+ Session 3 photos", "+ Video frames (sleeve, no sleeve)"];
  const added = ["25 photos", "41 photos", "40 photos", "555 frames"];
  const realz = ["125", "205", "198", "729*"], shift = ["1,914", "2,947", "2,607", "0"];
  const rows = [head1, head2];
  P.slice(0, 4).forEach((r, i) => rows.push([cell(String(i + 1), { align: "center", color: C.text2 }), cell(names[i]), cell(added[i], { color: C.text2 }),
    num(realz[i]), num(shift[i]), num(r.total.toLocaleString("en-US")), res(pct(r.val_exact)), res(pct(r.val_cw)), res(pct(r.test_exact)), res(pct(r.test_cw))]));
  rows.push([cell("5", { align: "center", color: C.text2 }), cell("+ Session 4 photos: final model", { bold: true }), cell("40 photos", { color: C.text2 }),
    num("200"), num("2,769"), num("11,704"), cell("N/A (training)", { align: "center", color: C.text2, italic: true }), cell("N/A (training)", { align: "center", color: C.text2, italic: true }),
    res("91.5%", { bold: true }), res("98.9%", { bold: true })]);
  s.addTable(rows, { x: 0.5, y: 1.75, w: 12.33, colW: [0.45, 3.35, 1.1, 0.95, 0.9, 0.98, 1.15, 1.15, 1.15, 1.15],
    rowH: [0.42, 0.42, 0.58, 0.58, 0.58, 0.58, 0.62], border: { type: "solid", pt: 0.75, color: "D9D9D9" }, margin: 0.06, objectName: "Results table" });
  s.addText([
    { text: "Test set: Session 5, 40 photos = 200 zone pictures, never used for training or for any choice. Exact name = all 10 categories; right / wrong = the grade the station gives (hands left out).", options: { breakLine: true } },
    { text: "* Video frames: 1,781 zone pictures, 1,164 of them hands; only 1 in 10 hand pictures was kept (112) so hands would not outnumber the organs. Steps 1-4 were retrained with the same settings; step 5 is the model on the tablet." } ],
    { x: 0.5, y: 6.05, w: 12.3, h: 0.9, fontSize: 11, color: C.text2, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true, objectName: "Notes" });
  await pres.writeFile({ fileName: "Little_Lungs_classifier_results_table.pptx" });
  await applyTheme("Little_Lungs_classifier_results_table.pptx", THEME);
})();
