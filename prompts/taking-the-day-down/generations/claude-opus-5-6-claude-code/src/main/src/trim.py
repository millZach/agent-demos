"""The village silk ended in a lit hill to the right of the church that seemed to belong to nothing. This takes that corner away: the solved cloth is kept point for point,
only its right edge now runs behind the tower.   SHOT=village .venv/bin/python src/trim.py      silk_village_full.npz -> silk_village.npz"""
import os, numpy as np
from scipy.ndimage import gaussian_filter1d
from layout import *

full, new = f'{DATA}/silk_village_full.npz', f'{DATA}/silk_village.npz'
if not os.path.exists(full): os.rename(new, full)
Q = np.load(full); X = Q['X'].astype(np.float64); n0, n1 = X.shape[:2]; r, u, f = cam_axes(); F = CAM['lens'] / 36 * 2560; P = X - np.array(CAM['pos']); dep = P @ f; px = 1280 + F * (P @ r) / np.maximum(dep, .1); cut = np.full(n0, float(n1 - 1))
for j in range(n0):
    k = np.nonzero((px[j, :-1] <= 1885) & (px[j, 1:] > 1885) & (dep[j, 1:] > 5) & (np.arange(n1 - 1) > 1500))[0]
    if j < 1400 and px[j, -1] > 1885 and len(k): cut[j] = k[-1]
cut = np.minimum(gaussian_filter1d(cut, 14, mode='nearest'), n1 - 1); at = np.arange(n1)[None] / (n1 - 1) * cut[:, None]; i = np.minimum(at.astype(int), n1 - 2); t = at - i; rows = np.arange(n0)[:, None]; pick = lambda a: a[rows, i] * (1 - (t if a.ndim == 2 else t[..., None])) + a[rows, i + 1] * (t if a.ndim == 2 else t[..., None])
Y = pick(X); side = pick(Q['side'].astype(np.float64)); side = side - side[:, -1:]; print(f'edge moved by up to {n1 - 1 - cut.min():.0f} of {n1} points, now at', Y[0, -1].round(1), 'at the hem')
np.savez(new, X=Y.astype(np.float32), back=pick(Q['back'].astype(np.float64)).astype(np.float32), side=np.maximum(side, 0).astype(np.float32), along=pick(Q['along'].astype(np.float64)).astype(np.float32), cell=np.linalg.norm(np.diff(Y, axis=1, append=Y[:, -2:-1]), axis=2).astype(np.float32), hold=Q['hold'])
