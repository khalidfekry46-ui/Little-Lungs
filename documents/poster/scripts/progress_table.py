"""Results table: the model trained step by step (sessions added one at a time, then the videos),
checked on Session 4 (validation) and Session 5 (final test, never used for any choice)."""
import json, numpy as np
exec(open('results.py').read().split('R = {}')[0])          # data, fit(), evaluate() exactly as in results.py
te4 = (S == 4) & real; te5 = (S == 5) & real
def hand(model, te):
    clf, mu, sd = model
    pr = np.array(clf.classes_)[clf.predict_proba((FM[te] - mu) / sd).argmax(1)]; y = Y[te]
    return int(((y == 'hand') & (pr == 'hand')).sum()), int((y == 'hand').sum()), int(((y != 'hand') & (pr == 'hand')).sum())
steps = [("Session 1", (S == 1)), ("+ Session 2", (S >= 1) & (S <= 2)), ("+ Session 3", (S >= 1) & (S <= 3)),
         ("+ videos (sleeve, no sleeve)", ((S >= 1) & (S <= 3)) | vid), ("+ Session 4 (final model)", ((S >= 1) & (S <= 4)) | vid)]
rows = []
for name, m in steps:
    tr = keep & m
    mod = fit(FM, tr, 'mnet')
    v = evaluate(mod, FM, te4)[0] if not (m & (S == 4)).any() else None
    t = evaluate(mod, FM, te5)[0]
    h5 = hand(mod, te5)
    rows.append(dict(step=name, real=int((tr & real).sum()), synthetic=int((tr & ~real).sum()), total=int(tr.sum()),
                     val_exact=v and v['exact'], val_cw=v and v['cw'], test_exact=t['exact'], test_cw=t['cw'], test_cw_ci=t['cw_ci'],
                     test_ask=t['ask_rate'], hand5=h5))
    print(name, rows[-1]['real'], rows[-1]['synthetic'], v and round(v['exact'], 3), v and round(v['cw'], 3), round(t['exact'], 3), round(t['cw'], 3), h5, flush=True)
json.dump(rows, open('/home/claude/poster/data/progress.json', 'w'), indent=1)
