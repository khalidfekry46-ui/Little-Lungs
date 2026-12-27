"""Student results figures (R/ggplot style) from the station's exported CSV files.

Usage:  python3 student_figs.py <folder with the CSVs> [<output folder>]

The folder needs the files downloaded from Management > Statistics (anatomy-sessions.csv,
anatomy-placements.csv, anatomy-answers.csv, anatomy-reading.csv, anatomy-prep.csv,
anatomy-usability.csv) or the same tabs downloaded from the Google Sheet as CSV
(any file name that contains the tab name works, e.g. "Little Lungs - Sessions.csv").

Only valid, completed, real sessions are used. If every session is a demo or simulated
session, the figures are still drawn (to check the layout) and every one is stamped
"DEMO DATA - not real students".
"""
import csv, glob, os, sys
from collections import Counter, defaultdict
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from methods_figs import INK, MID, GREY92, GREY85, HUE, title
from analysis_figs import gg, strip, wilson, hue_pal

ORGANS = {"heart": "Heart", "windpipe": "Windpipe", "diaphragm": "Diaphragm", "rlung": "Right lung", "llung": "Left lung"}
GRADES = ["G8", "G9", "G10", "G11", "G12"]
PRIOR = {"yes": ("Studied it before", HUE["blue"]), "no": ("Not studied before", HUE["red"])}
BANGOR = [("Best imaginable", 90.9), ("Excellent", 85.5), ("Good", 71.4), ("OK", 50.9), ("Poor", 35.7), ("Awful", 20.3), ("Worst imaginable", 12.5)]

def B(v): return str(v).strip().lower() in ("true", "1", "yes")
def N(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def load(folder, name):
    hits = [f for f in glob.glob(os.path.join(folder, "*.csv")) if name.lower() in os.path.basename(f).lower()]
    if not hits: return []
    with open(hits[0], newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))

class Data:
    def __init__(self, folder):
        S = load(folder, "sessions")
        real = [s for s in S if B(s.get("valid")) and not B(s.get("simulated")) and s.get("end_status") == "completed"]
        self.demo = not real
        self.sessions = real or [s for s in S if B(s.get("valid")) and s.get("end_status") == "completed"]
        ids = {s["session_id"] for s in self.sessions}
        keep = lambda rows: [r for r in rows if r.get("session_id") in ids and not B(r.get("void"))]  # "technical problem" rows are left out
        self.placements = keep(load(folder, "placements"))
        self.answers = keep(load(folder, "answers"))
        self.reading = keep(load(folder, "reading"))
        self.usability = keep(load(folder, "usability"))
        self.prep = [r for r in load(folder, "prep") if self.demo or not B(r.get("demo"))]

    def stamp(self, fig):
        if self.demo:
            fig.text(0.99, 0.985, "DEMO DATA - not real students", ha="right", va="top", fontsize=11, color=HUE["red"], fontweight="bold")

def save(fig, out, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(out, f"{name}.{ext}"), dpi=300, facecolor="white")
    plt.close(fig); print("saved", name)

def boxjitter(ax, groups, x0=0, width=0.55, color="black", fill="white", rng=None, ms=4):
    """ggplot-style geom_boxplot(outlier.shape = NA) + geom_jitter for a list of (x, values)."""
    rng = rng or np.random.default_rng(3)
    for x, v in groups:
        v = np.array([u for u in v if u is not None], float)
        if not len(v): continue
        q1, med, q3 = np.percentile(v, [25, 50, 75]); iqr = q3 - q1
        lo = v[v >= q1 - 1.5 * iqr].min(); hi = v[v <= q3 + 1.5 * iqr].max()
        ax.add_patch(plt.Rectangle((x - width / 2, q1), width, max(q3 - q1, 1e-9), fc=fill, ec="#333333", lw=0.8, zorder=2))
        ax.plot([x - width / 2, x + width / 2], [med, med], color="#333333", lw=1.8, zorder=3)
        ax.plot([x, x], [q3, hi], color="#333333", lw=0.8, zorder=2); ax.plot([x, x], [lo, q1], color="#333333", lw=0.8, zorder=2)
        jx = x + rng.uniform(-width * 0.42, width * 0.42, len(v)); jy = v
        ax.plot(jx, jy, "o", ms=ms, mfc=color, mec="white", mew=0.4, alpha=0.85, ls="none", zorder=4)

def reading_pct(s):
    """Reading % correct over the passages that counted (a passage marked technical problem is left out)."""
    rc, nq = N(s.get("reading_correct")), N(s.get("reading_questions"))
    if rc is None: return None
    return 100 * rc / nq if nq else rc * 10

# ---------------------------------------------------------------- 1. Prep groups
def prep_group(s, attempts):
    mine = [a for a in attempts.values() if a["key"] and a["key"] == s.get("student_key") and a["finished"] and a["finished"] < s.get("started_at", "")]
    if not mine: return "none", 0
    wrong = sum(a["wrong"] for a in mine); looked = sum(a["looked"] for a in mine)
    if wrong == 0: return "no_mistakes", len(mine)
    return ("investigated" if looked >= -(-wrong // 2) else "blind"), len(mine)

def fig_prep(D, out):
    att = {}
    for r in D.prep:
        a = att.setdefault(r["session_id"], {"key": r.get("student_key"), "finished": r.get("finished_at", ""), "wrong": 0, "looked": 0})
        if not B(r.get("correct")):
            a["wrong"] += 1
            if B(r.get("looked_again")): a["looked"] += 1
    G = [("none", "No Prep"), ("blind", "Prep, did not check\nmistakes"), ("investigated", "Prep, checked\nmistakes"), ("no_mistakes", "Prep, no\nmistakes")]
    by = defaultdict(list); count = []
    for s in D.sessions:
        rc = reading_pct(s)
        if rc is None: continue
        g, k = prep_group(s, att); by[g].append(rc); count.append((k, rc))
    fig = plt.figure(figsize=(11.5, 5.4)); D.stamp(fig)
    title(fig, "Reading score by Prep practice before the test", "Each dot is one student. Reading = 10 questions over two passages.")
    ax = fig.add_axes([0.07, 0.17, 0.5, 0.6]); gg(ax, "y")
    G = [g for g in G if by[g[0]]] or G
    boxjitter(ax, [(i, by[g]) for i, (g, _) in enumerate(G)])
    for i, (g, _) in enumerate(G): ax.text(i, 103, f"n = {len(by[g])}", ha="center", fontsize=8.5, color=MID)
    ax.set_xticks(range(len(G))); ax.set_xticklabels([l for _, l in G], fontsize=8.5); ax.set_xlim(-0.6, len(G) - 0.4)
    ax.set_ylim(-5, 108); ax.set_ylabel("reading questions correct (%)", fontsize=9.5)
    strip(fig, ax, "A  Prep group")
    bx = fig.add_axes([0.65, 0.17, 0.32, 0.6]); gg(bx)
    if count:
        x = np.array([c[0] for c in count], float); y = np.array([c[1] for c in count], float)
        rng = np.random.default_rng(5)
        bx.plot(x + rng.uniform(-0.12, 0.12, len(x)), y + rng.uniform(-1, 1, len(y)), "o", ms=4, mfc="black", mec="white", mew=0.4, ls="none")
        if len(set(x)) > 1:
            m, c = np.polyfit(x, y, 1); xs = np.linspace(x.min(), x.max(), 50)
            bx.plot(xs, m * xs + c, color=HUE["blue"], lw=1.2)
            r = np.corrcoef(x, y)[0, 1]; bx.text(0.03, 0.95, f"r = {r:.2f}, n = {len(x)}", transform=bx.transAxes, fontsize=9, color=MID, va="top")
    bx.xaxis.set_major_locator(plt.MaxNLocator(integer=True)); bx.set_xlabel("Prep passages done before the test", fontsize=9.5); bx.set_ylabel("reading questions correct (%)", fontsize=9.5); bx.set_ylim(-5, 108)
    strip(fig, bx, "B  Amount of Prep")
    fig.text(0.02, 0.015, "Checked mistakes = went back to the passage for at least half of the wrong answers after Prep showed them.", fontsize=8.5, color=MID)
    save(fig, out, "fig_s01_prep")

# ---------------------------------------------------------------- 2. Hardest organs
def fig_organs(D, out):
    first = {}
    for r in D.placements:
        if r.get("part") == "1A": first.setdefault((r["session_id"], r["item_no"]), r)
    res = defaultdict(Counter)
    for r in first.values(): res[r["organ"]][r.get("item_result")] += 1
    build = defaultdict(lambda: [0, 0])
    for r in D.placements:
        if r.get("part") == "1B":
            build[r["organ"]][1] += 1; build[r["organ"]][0] += r.get("ai_verdict") == "correct"
    order = sorted(ORGANS, key=lambda o: res[o]["first"] / max(1, sum(res[o].values())))
    fig = plt.figure(figsize=(11.5, 5.2)); D.stamp(fig)
    title(fig, "Which organs were hardest to place", "Part A: one organ at a time, with a hint after a wrong first try. Part B: all five at once.")
    ax = fig.add_axes([0.11, 0.17, 0.5, 0.6]); gg(ax, "x")
    cats = [("first", "right first try", HUE["blue"]), ("hint", "right after hint", "#9ECAE1"), ("wrong", "wrong", HUE["red"]), ("timeout", "no answer", "#BDBDBD")]
    for i, o in enumerate(order):
        n = sum(res[o].values()); left = 0
        for k, lab, col in cats:
            w = 100 * res[o][k] / n if n else 0
            ax.barh(i, w, left=left, height=0.62, color=col, ec="white", lw=0.6, label=lab if i == 0 else None)
            if w >= 8: ax.text(left + w / 2, i, f"{w:.0f}", ha="center", va="center", fontsize=8, color="white" if k in ("first", "wrong") else INK)
            left += w
        ax.text(101.5, i, f"n = {n}", va="center", fontsize=8.5, color=MID)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([ORGANS[o] for o in order], fontsize=9.5)
    ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xlabel("share of students (%)", fontsize=9.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=4, frameon=False, fontsize=8.5)
    strip(fig, ax, "A  One organ at a time")
    bx = fig.add_axes([0.72, 0.17, 0.25, 0.6]); gg(bx, "x")
    for i, o in enumerate(order):
        k, n = build[o]
        if not n: continue
        lo, hi = wilson(k, n)
        bx.plot([lo * 100, hi * 100], [i, i], color=MID, lw=1)
        bx.plot(100 * k / n, i, "o", ms=6.5, mfc="#7F7F7F", mec="white", mew=0.8)
    bx.set_yticks(range(len(order))); bx.set_yticklabels([]); bx.set_xlim(0, 105); bx.set_xticks([0, 50, 100])
    bx.set_xlabel("placed right (%), 95% CI", fontsize=9.5)
    strip(fig, bx, "B  Full build")
    fig.text(0.02, 0.015, "Organs sorted by the share placed right on the first try. Full build: only students who reached it (4 or more right first tries).", fontsize=8.5, color=MID)
    save(fig, out, "fig_s02_hardest_organs")

# ---------------------------------------------------------------- 3. Grade and prior study
def fig_grade_prior(D, out):
    fig = plt.figure(figsize=(12, 5.4)); D.stamp(fig)
    title(fig, "Scores by grade and by whether the respiratory system was studied before", "Each dot is one student. Boxes: middle half of the students; line: median.")
    panels = [("anatomy_score", "anatomy score (out of 5)", (-0.3, 5.5), "A  Task 1: anatomy assembly"),
              ("reading_correct", "reading questions correct (%)", (-5, 108), "B  Task 2: reading")]
    rng = np.random.default_rng(7)
    for j, (col, ylab, ylim, lab) in enumerate(panels):
        ax = fig.add_axes([0.07 + j * 0.49, 0.2, 0.41, 0.57]); gg(ax, "y")
        for gi, g in enumerate(GRADES):
            for dx, (pv, (pl, pc)) in zip((-0.2, 0.2), PRIOR.items()):
                rows = [s for s in D.sessions if s.get("grade") == g and s.get("prior_study") == pv]
                v = [reading_pct(s) if col == "reading_correct" else N(s.get(col)) for s in rows]
                v = [x for x in v if x is not None]
                if v: boxjitter(ax, [(gi + dx, v)], width=0.34, color=pc, rng=rng, ms=3.6)
            n = sum(1 for s in D.sessions if s.get("grade") == g)
            ax.text(gi, ylim[1] - (ylim[1] - ylim[0]) * 0.04, f"n = {n}", ha="center", fontsize=8, color=MID)
        ax.set_xticks(range(len(GRADES))); ax.set_xticklabels(GRADES); ax.set_xlim(-0.6, len(GRADES) - 0.4); ax.set_ylim(*ylim)
        ax.set_xlabel("grade", fontsize=9.5); ax.set_ylabel(ylab, fontsize=9.5)
        strip(fig, ax, lab)
    h = [plt.Line2D([], [], marker="o", ls="none", mfc=c, mec="white", ms=7, label=l) for l, c in PRIOR.values()]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.0))
    save(fig, out, "fig_s03_grade_prior")

# ---------------------------------------------------------------- 4. Usability (SUS)
def fig_sus(D, out):
    v = np.array([N(s.get("sus_score")) for s in D.sessions if N(s.get("sus_score")) is not None], float)
    fig = plt.figure(figsize=(10.5, 5.4)); D.stamp(fig)
    title(fig, "How usable students found the station", "System Usability Scale (0 to 100), compared with the adjective ratings of Bangor, Kortum and Miller (2009).")
    ax = fig.add_axes([0.2, 0.16, 0.75, 0.62]); gg(ax, "x")
    for i, (lab, m) in enumerate(BANGOR):
        ax.barh(i, m, height=0.6, color="#A6A6A6", ec="none")
    ax.set_yticks(range(len(BANGOR))); ax.set_yticklabels([b[0] for b in BANGOR], fontsize=9.5); ax.invert_yaxis()
    if len(v):
        m = v.mean(); n = len(v)
        half = 1.96 * v.std(ddof=1) / np.sqrt(n) if n > 1 else 0
        ax.axvspan(m - half, m + half, color=HUE["blue"], alpha=0.18, lw=0)
        ax.axvline(m, color=HUE["blue"], lw=1.6)
        rng = np.random.default_rng(2)
        ax.plot(v + rng.uniform(-0.6, 0.6, n), np.full(n, 7.05) + rng.uniform(-0.18, 0.18, n), "o", ms=3.6, mfc=HUE["blue"], mec="white", mew=0.4, ls="none", clip_on=False)
        ax.text(1, -0.75, f"Little Lungs: {m:.1f} (95% CI {m - half:.1f} to {m + half:.1f}), n = {n}", fontsize=9, color=HUE["blue"], va="center")
    ax.axvline(70, color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(69.5, -0.75, "target 70", ha="right", fontsize=8.5, color=MID)
    ax.set_xlim(0, 100); ax.set_ylim(7.5, -1.2); ax.set_xticks(range(0, 101, 10)); ax.set_xlabel("SUS score", fontsize=9.5)
    strip(fig, ax, "Mean SUS score for each adjective (grey) and the station's score (blue, dots = students)")
    save(fig, out, "fig_s04_sus")

# ---------------------------------------------------------------- 5. Question items
def fig_items(D, out):
    rows = []
    q = defaultdict(lambda: [0, 0])
    for a in D.answers:
        if a.get("qid", "").startswith("B"): q[a["qid"]][1] += 1; q[a["qid"]][0] += B(a.get("correct"))
    LBL = {"B1": "Graph Q1: when heart rate rises", "B2": "Graph Q2: diaphragmatic vs rest", "B3": "Graph Q3: which breathing swings more"}
    for k in ("B1", "B2", "B3"):
        if q[k][1]: rows.append(("graph", LBL[k], *q[k]))
    d = defaultdict(lambda: [0, 0])
    for r in D.reading: d[r.get("difficulty")][1] += 1; d[r.get("difficulty")][0] += B(r.get("correct"))
    for k, lab in (("E", "Reading: easy questions"), ("I", "Reading: intermediate questions"), ("H", "Reading: hard questions")):
        if d[k][1]: rows.append(("reading", lab, *d[k]))
    fig = plt.figure(figsize=(10.5, 5)); D.stamp(fig)
    title(fig, "Multiple-choice questions: share answered correctly", "Graph questions on the sample heart-rate graph, and reading questions by difficulty.")
    ax = fig.add_axes([0.3, 0.16, 0.64, 0.62]); gg(ax, "x")
    for i, (kind, lab, k, n) in enumerate(rows):
        lo, hi = wilson(k, n); col = HUE["blue"] if kind == "graph" else HUE["red"]
        ax.plot([lo * 100, hi * 100], [i, i], color=MID, lw=1)
        ax.plot(100 * k / n, i, "o", ms=7, mfc=col, mec="white", mew=0.8)
        ax.text(101.5, i, f"{k}/{n}", va="center", fontsize=8.5, color=MID)
    ax.axvline(100 / 3, color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(34, -0.75, "graph: guessing (1 in 3)", fontsize=8, color=MID)
    ax.axvline(25, color=INK, lw=0.8, ls=(0, (1, 2))); ax.text(24, -0.75, "reading: guessing (1 in 4)", fontsize=8, color=MID, ha="right")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[1] for r in rows], fontsize=9.5); ax.set_ylim(len(rows) - 0.5, -1.1)
    ax.set_xlim(0, 110); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xlabel("answered correctly (%), with 95% CI", fontsize=9.5)
    strip(fig, ax, "Share correct by question type")
    save(fig, out, "fig_s05_questions")

# ---------------------------------------------------------------- 6. AI vs recorder (confusion matrix)
def fig_confusion(D, out):
    truth_src = "sim" if D.demo else "recorder"
    rows = [r for r in D.placements if r.get("gt_source") == truth_src and r.get("gt_verdict") in ("correct", "wrong")
            and r.get("ai_verdict") in ("correct", "wrong", "cant_verify")]
    T = ["correct", "wrong"]; A = ["correct", "wrong", "cant_verify"]
    M = np.array([[sum(1 for r in rows if r["gt_verdict"] == t and r["ai_verdict"] == a) for a in A] for t in T])
    fig = plt.figure(figsize=(7.5, 5.2)); D.stamp(fig)
    title(fig, "Station's verdicts against the recorder's", "Every placement during the real tests, checked by a team member watching the board.")
    ax = fig.add_axes([0.22, 0.22, 0.6, 0.55])
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("b", ["#F7FBFF", "#08306B"])
    ax.imshow(M, cmap=cm, vmin=0, vmax=max(1, M.max()), aspect="auto")
    for i in range(len(T)):
        for j in range(len(A)):
            ax.text(j, i, str(M[i, j]), ha="center", va="center", fontsize=13, fontweight="bold", color="white" if M[i, j] > M.max() * 0.5 else INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(["correct", "wrong", "asked the\noperator"]); ax.set_yticks(range(2)); ax.set_yticklabels(["correct", "wrong"])
    ax.set_xlabel("station's verdict", fontsize=10); ax.set_ylabel("recorder's verdict (truth)", fontsize=10)
    for s in ax.spines.values(): s.set_visible(False)
    dec = M[:, :2].sum(); right = M[0, 0] + M[1, 1]
    if dec:
        lo, hi = wilson(right, dec)
        fig.text(0.02, 0.03, f"Agreement on decided placements: {right}/{dec} = {100 * right / dec:.1f}% (95% CI {100 * lo:.1f} to {100 * hi:.1f}%). "
                 f"Sent to the operator: {M[:, 2].sum()} of {M.sum()}.", fontsize=8.5, color=MID)
    save(fig, out, "fig_s06_ai_vs_recorder")

if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "."
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "students")
    os.makedirs(out, exist_ok=True)
    D = Data(folder)
    print(f"{len(D.sessions)} sessions used ({'DEMO' if D.demo else 'real'})")
    for f in (fig_prep, fig_organs, fig_grade_prior, fig_sus, fig_items, fig_confusion): f(D, out)
