"""The band of the ending as points in space, for the part before it (catch.py lays the caught cloth into exactly this shape).   env -u SHOT -u FLY python fin_ribbon.py <out.npz>     P: moments x places along the band x places across x 3"""
import sys
import numpy as np
from fin_move import *
t = np.round(np.arange(19.0, 21.01, .05), 3); s = np.r_[-6.8, -5, -3.4, -2, -1, 0, 1, 2, 3.2, 4.5, np.geomspace(6, 7200, 150)]; m = band()['X'].shape[1]; q = np.linspace(0, 1, m); k = np.linspace(0, m - 1, 65).round().astype(int)
P = np.stack([held(s[:, None] * np.ones(m), q[None] * np.ones((len(s), 1)), float(t_))[:, k] for t_ in t]); np.savez_compressed(sys.argv[1], t=t, s=s, q=q[k], P=P.astype(np.float32), S=np.asarray(S), d=d, w=np.interp(s, band()['s'], band()['w'])); print('tip', S, 'direction', d, 'rows', band()['s'][[0, -1]])
i = int(np.abs(t - 19.6).argmin()); c = P[i].mean(1); print('s, width, middle from the tip along / across / up'); [print(f'{s[j]:7.1f} {np.linalg.norm(P[i, j, -1] - P[i, j, 0]):7.1f} {(c[j, :2] - S[:2]) @ d:8.0f} {(c[j, :2] - S[:2]) @ r:7.1f} {c[j, 2] - S[2]:7.1f}') for j in range(0, len(s), 8)]
