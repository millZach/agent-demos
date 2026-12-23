import numpy as np
a = np.load('/root/work/alice/cache/hands/low.npz'); v, f = a['v'], a['f']; W = a['WT']; n = [str(x) for x in a['names']]
e = np.linalg.norm(v[f[:, 0]] - v[f[:, 1]], axis=1); c = v[f].mean(1); wf = W[f[:, 0]].argmax(1)
for i, k in enumerate(n):
    m = wf == i
    if m.any(): print('%-12s tris %6d  edge median %.2f  95%% %.2f mm' % (k, m.sum(), np.median(e[m]), np.percentile(e[m], 95)))
