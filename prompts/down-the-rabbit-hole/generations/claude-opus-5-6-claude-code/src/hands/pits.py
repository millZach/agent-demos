import numpy as np, sys
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
W = '/root/work/alice/cache/hands/'
for fn in ('hi', 'low'):
    a = np.load(W + fn + '.npz'); v, f = a['v'].astype(float), a['f']; n = len(v)
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); q, c = np.unique(e, axis=0, return_counts=True); b = q[c == 1]
    print(fn, 'verts', n, 'border edges', len(b), 'edges with 3+ faces', (c > 2).sum(), 'unused verts', n - len(np.unique(f)))
    if len(b):
        k, l = cc(sp.csr_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(n, n)), directed=False); u, m = np.unique(l[np.unique(b)], return_counts=True)
        o = np.argsort(-m); print(' loops', len(u), 'sizes', m[o][:15]); print(np.round([v[(l == u[i])].mean(0) for i in o[:15]], 1).tolist())
    k, l = cc(sp.csr_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(n, n)), directed=False); print(' pieces', k, np.sort(np.bincount(l))[::-1][:6])
    ee = np.vstack([q, q[:, ::-1]]); A = sp.csr_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(n, n)); L = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; d = v - L @ v
    ln = np.asarray(L @ np.linalg.norm(d, axis=1)).ravel(); 
    fn_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn_ /= np.maximum(np.linalg.norm(fn_, axis=1, keepdims=True), 1e-12); N = np.zeros_like(v)
    for k in range(3): np.add.at(N, f[:, k], fn_)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); al = (fn_ * N[f[:, 0]]).sum(1); bad = al < .5; ct = v[f[bad]].mean(1); print(' flipped/creased faces', bad.sum()); H, ed = np.histogramdd(ct, bins=[np.arange(-60, 61, 10), np.arange(-60, 151, 10), [-60, 60]])
    top = np.argsort(-H.ravel())[:12]; ii = np.array(np.unravel_index(top, H.shape)).T; print(' worst cells (x,y,count)', [(int(ed[0][i]), int(ed[1][j]), int(H[i, j, 0])) for i, j, _ in ii])
