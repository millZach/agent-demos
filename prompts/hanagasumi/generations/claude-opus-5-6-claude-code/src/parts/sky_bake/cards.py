"""Loose shreds of cloud as flat pictures: looks through the baked shreds from the side, front half and back half apart. cards.py <raw folder> <out.npz>: k0a..k2b, each 150 x 27 x 3 (cover, sunlight, skylight)."""
import sys, numpy as np
R, out = sys.argv[1:3]; n = (150, 76, 27); D = {}
for i in (1, 2, 3):
    d, s, a = (np.fromfile(f'{R}/wisp{i}_{k}.raw', 'f4').reshape(n) for k in 'dsa')
    for j, y in (('a', range(0, 38)), ('b', range(38, 76))):
        T = np.ones((n[0], n[2])); C = np.zeros((n[0], n[2], 3))
        for q in y: o = 1 - np.exp(-.11 * 2 * d[:, q]); w = T * o; C += w[..., None] * np.stack([np.ones_like(w), s[:, q], a[:, q]], -1); T *= 1 - o
        c = C[..., :1]; m = c[..., 0] > 1e-3; C[..., 1:] = np.where(m[..., None], C[..., 1:] / np.maximum(c, 1e-3), 0); C[~m, 1:] = C[m, 1:].mean(0); D[f'k{i - 1}{j}'] = C.astype('f2')      # light without cover, so edges stay clean
np.savez_compressed(out, **D); print('wrote', out, {k: round(float(v[..., 0].max()), 2) for k, v in D.items()})
