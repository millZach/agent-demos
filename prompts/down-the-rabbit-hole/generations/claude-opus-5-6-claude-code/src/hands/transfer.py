import numpy as np
from scipy.spatial import cKDTree
W = '/root/work/alice/cache/hands/'
a = np.load(W + 'hi.npz'); l = np.load(W + 'low_raw.npz')
d, i = cKDTree(a['v']).query(l['v'], k=4, workers=6); w = 1 / (d + .02); w /= w.sum(1, keepdims=True)
out = {k: l[k] for k in ('v', 'f', 'uv')}
for k in ('WT', 'crease', 'knuckle', 'pink', 'palm', 'bed', 'fold', 'tip', 'fing', 'vein', 'veinL', 'VA', 'NA'):
    x = a[k][i]; out[k] = (x * (w[..., None] if x.ndim == 3 else w)).sum(1).astype(np.float32)
for k in a.files:
    if k.startswith('nail_') or k in ('names', 'head', 'tail', 'axes', 'parent', 'adult_head', 'adult_axes', 'adult_tail'): out[k] = a[k]
# skinning weights spread wider round the thumb base, so that the ball of the thumb rolls instead of folding
import scipy.sparse as sp
f = out['f']; n = len(out['v']); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); ln = np.linalg.norm(out['v'][e[:, 0]] - out['v'][e[:, 1]], axis=1)
A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A.data[:] = 1; L = (sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A).tocsr().astype(np.float32)
names = [str(x) for x in out['names']]; b1 = names.index('Thumb_1'); S = out['WT'].copy(); c0 = out['head'][b1]; c1 = out['tail'][b1]; ax = (c1 - c0) / np.linalg.norm(c1 - c0); s_ = np.clip((out['v'] - c0) @ ax, -6, np.linalg.norm(c1 - c0) + 3); r = np.linalg.norm(out['v'] - c0 - s_[:, None] * ax, axis=1)
k = np.clip((27 - r) / 11, 0, 1); k = (k * k * (3 - 2 * k))[:, None].astype(np.float32)
for _ in range(14): S += .6 * (L @ S - S)
for _ in range(170): S += .8 * k * (L @ S - S)
out['WTS'] = S / S.sum(1, keepdims=True); print('weights moved', np.abs(out['WTS'] - out['WT']).max().round(2), 'mean edge %.2f mm' % ln.mean())
np.savez(W + 'low.npz', **out); print('transfer ok', len(out['v']), 'max gap %.3f mm' % d[:, 0].max())
