"""Clustering figure (t-SNE of MobileNetV2 features, Session 5) with two additions:
1. a real zone picture next to each organ's group, joined to the point it shows;
2. a dark ring around every zone the deployed AI named wrongly.
Same points, colours and font as fig_tsne from charts.py."""
import sys, json, pickle, glob
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from matplotlib.lines import Line2D
sys.path.insert(0, '/home/claude/little-lungs/training')
from common import read_session_zip

plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 20, 'legend.fontsize': 17,
                     'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.15})
R = json.load(open('/home/claude/poster/data/results.json'))
meta = [m for m in pickle.load(open('/home/claude/poster/data/meta.pkl', 'rb'))['meta'] if m['s'] == 5 and m['src'] == 'real']
xy = np.array(R['tsne']['xy']); yy = np.array(R['tsne']['y'])
assert len(meta) == len(xy) and all(m['y'] == y for m, y in zip(meta, yy))
CATS = ['right_lung', 'left_lung', 'heart', 'trachea', 'diaphragm', 'empty', 'flipped', 'upside_down', 'partial', 'hand']
pal = ['#0B1F45', '#1F3A73', '#2F6FDB', '#6E9BE8', '#AFC6F2', '#D9DEE8', '#E5486B', '#F08AA2', '#E7A24A', '#2E9D6B']
COL = dict(zip(CATS, pal))
NAME = {'empty': 'Empty', 'right_lung': 'Right lung', 'left_lung': 'Left lung', 'heart': 'Heart', 'trachea': 'Windpipe', 'diaphragm': 'Diaphragm',
        'flipped': 'Flipped', 'upside_down': 'Upside down', 'partial': 'Partial', 'hand': 'Hand'}
errs = {(e['photo'], e['zone']) for e in R['deployed_s5']['errors']}
wrong = np.array([(m['photo'], m['zone']) in errs for m in meta])
_, _, crops = read_session_zip(glob.glob('/home/claude/ll-data/zips/*session05*.zip')[0])

fig, ax = plt.subplots(figsize=(13.5, 9.2))
for c in CATS:
    m = yy == c
    if m.any(): ax.scatter(xy[m, 0], xy[m, 1], s=120, color=COL[c], edgecolor='white', lw=1.2, label=NAME[c], zorder=2)
ax.scatter(xy[wrong, 0], xy[wrong, 1], s=380, facecolor='none', edgecolor='#14213D', lw=1.8, zorder=3)

# thumbnails: the correctly named picture closest to the middle of each organ's group, placed out from the group
POS = {'right_lung': (15.5, 14.5), 'left_lung': (-6.5, 13), 'heart': (15, -9.5), 'trachea': (7, -15), 'diaphragm': (-7, -19.5), 'empty': (-15.5, -0.5)}
ZOOM = 0.34
for c, pos in POS.items():
    idx = np.where((yy == c) & ~wrong)[0]
    cen = np.median(xy[idx], axis=0)
    k = idx[np.argmin(((xy[idx] - cen) ** 2).sum(1))]
    img = crops[(meta[k]['photo'], meta[k]['zone'])]
    pad = np.abs(img.astype(int) - 128).sum(2) < 3
    ys, xs = np.where(~pad)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ab = AnnotationBbox(OffsetImage(img, zoom=ZOOM), xy[k], xybox=pos, boxcoords='data',
                        frameon=True, bboxprops=dict(edgecolor=COL[c] if c != 'empty' else '#9AA3B5', lw=2.5, boxstyle='square,pad=0.08'),
                        arrowprops=dict(arrowstyle='-', color='#9AA3B5', lw=1.2, shrinkA=0, shrinkB=6), zorder=1)
    ax.add_artist(ab)

ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
h, l = ax.get_legend_handles_labels()
h.append(Line2D([], [], marker='o', ls='none', ms=17, mfc='none', mec='#14213D', mew=1.8)); l.append('AI named it wrong')
ax.legend(h, l, loc='upper left', bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=16, markerscale=1.3)
ax.margins(0.12)
for ext in ('png', 'svg', 'pdf'):
    fig.savefig(f'/home/claude/little-lungs/poster/analysis/fig_a03b_clusters_plus.{ext}')
print('wrong ringed:', int(wrong.sum()))
