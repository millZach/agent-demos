"""Spines that point into their branch (about 4 in 1000) are turned to point away from it. python turn_spines.py surface2.npz skeleton.npz"""
import sys, numpy as np; from scipy.spatial import cKDTree
d = dict(np.load(sys.argv[1])); k = np.load(sys.argv[2]); at, dr = d['spine_at'].astype('f8'), d['spine_dir'].astype('f8'); pos, par = k['pos'].astype('f8'), k['par']
i = cKDTree(pos).query(at, k=4, workers=4)[1]; best = np.full(len(at), 9e9); ax = np.zeros_like(at)
for m in range(4):
    a, b = pos[i[:, m]], pos[par[i[:, m]]]; ab = b - a; q = a + ab * np.clip(((at - a) * ab).sum(1) / ((ab * ab).sum(1) + 1e-9), 0, 1)[:, None]; e = np.linalg.norm(at - q, axis=1); w = e < best; best[w] = e[w]; ax[w] = q[w]
out = (at - ax) / best[:, None]; bad = (out * dr).sum(1) < 0.35; d['spine_dir'][bad] = out[bad]; np.savez(sys.argv[1], **d); print(bad.sum(), 'of', len(bad), 'spines turned')
