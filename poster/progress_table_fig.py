"""fig_a06: results table of the image classifier, trained step by step. Validation = Session 4, test = Session 5."""
import json, os
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open("/home/claude/poster/data/progress.json"))
D = json.load(open("/home/claude/poster/data/results.json"))["deployed_s5"]
plt.rcParams.update({"font.family": "FreeSans", "pdf.fonttype": 42})
INK, SOFT, LINE, BAND, GOOD = "#222222", "#555555", "#D9D9D9", "#F4F8FC", "#1B9E77"
pct = lambda x: "-" if x is None else f"{100 * x:.1f}%"
rows = [
    ["1", "Session 1 photos", "25 photos", "125", "1,914", "2,039", pct(P[0]["val_exact"]), pct(P[0]["val_cw"]), pct(P[0]["test_exact"]), pct(P[0]["test_cw"]), f"{P[0]['hand5'][0]} / 19"],
    ["2", "+ Session 2 photos", "41 photos", "205", "2,947", f"{P[1]['total']:,}", pct(P[1]["val_exact"]), pct(P[1]["val_cw"]), pct(P[1]["test_exact"]), pct(P[1]["test_cw"]), f"{P[1]['hand5'][0]} / 19"],
    ["3", "+ Session 3 photos", "40 photos", "198", "2,607", f"{P[2]['total']:,}", pct(P[2]["val_exact"]), pct(P[2]["val_cw"]), pct(P[2]["test_exact"]), pct(P[2]["test_cw"]), f"{P[2]['hand5'][0]} / 19"],
    ["4", "+ video frames (sleeve, no sleeve)", "555 frames", "729*", "0", f"{P[3]['total']:,}", pct(P[3]["val_exact"]), pct(P[3]["val_cw"]), pct(P[3]["test_exact"]), pct(P[3]["test_cw"]), f"{P[3]['hand5'][0]} / 19"],
    ["5", "+ Session 4 photos: final model", "40 photos", "200", "2,769", "11,704", "used to train", "", f"{100 * D['exact_k'] / D['n']:.1f}%",
     f"{100 * D['cw_k'] / D['cw_n']:.1f}%", f"{D['recall']['hand'][0]} / {D['recall']['hand'][1]}"],
]
cols = ["", "Training step", "Added", "Real zone\npictures", "Shifted\ncopies", "Training\npictures (total)",
        "Validation\n(Session 4)\nexact name", "\n\nright / wrong", "Test\n(Session 5)\nexact name", "\n\nright / wrong", "Hands found\nin Session 5"]
X = [0.012, 0.04, 0.30, 0.39, 0.465, 0.545, 0.64, 0.72, 0.80, 0.88, 0.95]
AL = ["left", "left", "left", "right", "right", "right", "right", "right", "right", "right", "right"]
fig = plt.figure(figsize=(14, 5.6)); ax = fig.add_axes([0.02, 0.14, 0.96, 0.72]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0.22, 1)
fig.text(0.02, 0.965, "The camera AI improved as photo sessions were added", fontsize=18, fontweight="bold", color=INK, va="top")
fig.text(0.02, 0.905, "Each step retrains the model with everything above it. Session 4 checked each step (validation); "
         "Session 5 was kept apart as the final test.", fontsize=11.5, color=SOFT, va="top")
top, rh = 0.97, 0.105
yb = top - 0.22 - 4 * rh - 0.08
ax.add_patch(plt.Rectangle((0.625, yb), 0.15, top + 0.02 - yb, fc="#F2F7F5", ec="none", zorder=0))
ax.add_patch(plt.Rectangle((0.785, yb), 0.15, top + 0.02 - yb, fc="#EEF3FB", ec="none", zorder=0))
for x, c, a in zip(X, cols, AL):
    ax.text(x if a == "left" else x + 0.03, top, c, ha=a, va="top", fontsize=10.5, fontweight="bold", color=INK)
y0 = top - 0.22
ax.plot([0, 1], [y0 + 0.03, y0 + 0.03], color=INK, lw=1.2)
for i, r in enumerate(rows):
    y = y0 - i * rh
    final = i == len(rows) - 1
    if final: ax.plot([0, 1], [y + rh / 2 - 0.005, y + rh / 2 - 0.005], color=LINE, lw=1)
    for k, (x, v, a) in enumerate(zip(X, r, AL)):
        ax.text(x if a == "left" else x + 0.03, y - 0.02, v, ha=a, va="center", fontsize=11.5,
                color=GOOD if final and k in (8, 9) else (SOFT if k in (0, 2) else INK),
                fontweight="bold" if final and k in (1, 8, 9) else "normal", style="italic" if v == "used to train" else "normal")
ax.plot([0, 1], [y0 - (len(rows) - 1) * rh - 0.08, y0 - (len(rows) - 1) * rh - 0.08], color=INK, lw=1.2)
fig.text(0.02, 0.06, "Test set: Session 5, 40 photos = 200 zone pictures, never used for training or for any choice. "
         "Exact name = all 10 categories; right / wrong = the grade the station gives (hands left out).", fontsize=9.5, color=SOFT)
fig.text(0.02, 0.025, "* Video frames: 1,781 zone pictures, 1,164 of them hands; only 1 in 10 hand pictures was kept (112) so hands would not "
         "outnumber the organs. Steps 1-4 were retrained with the same settings; step 5 is the model on the tablet.", fontsize=9.5, color=SOFT)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, "analysis", f"fig_a06_training_steps_table.{ext}"), dpi=300, facecolor="white")
