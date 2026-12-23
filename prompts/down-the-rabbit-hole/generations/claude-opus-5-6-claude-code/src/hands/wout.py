import numpy as np, scipy.sparse as sp
W = '/root/work/alice/cache/hands/'
a = np.load(W + 'low.npz'); b = np.load(W + 'bind.npz'); f = a['f']; v = a['v'].astype(float); n = len(v); names = [str(x) for x in a['names']]
e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A.data[:] = 1; L = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
for nm, w in (('WT', a['WT']), ('WTS', a['WTS']), ('bind', b['w'][:n])):
    r = np.abs(w - L @ w).max(1); i = np.argsort(-r)[:8]; print(nm, w.shape, 'worst', r[i].round(3), 'above .05', (r > .05).sum()); print(np.c_[v[i].round(1), np.abs(w[i] - (L @ w)[i]).argmax(1)].tolist())
r = np.linalg.norm(v - L @ v, axis=1); m = (np.abs(v[:, 1] - 15) < 30) & (v[:, 0] < 0); print('rest roughness near thumb base: median %.3f 99%% %.3f max %.3f' % (np.median(r[m]), np.percentile(r[m], 99), r[m].max())); deg = np.asarray(A.sum(1)).ravel(); print('degree 3 or less', (deg <= 3).sum(), 'near thumb', (deg[m] <= 3).sum())
