"""Which part of the big cloth stands at a spot of the picture?  python src/v_pillar.py <big> t=15.4 px=815 py=280"""
import sys, numpy as np
from layout import *
from land import *
kv = dict(a.split('=', 1) for a in sys.argv[2:]); t = float(kv['t']); px, py = float(kv['px']), float(kv['py'])
C = flight(t); r, u, f = cam_axes(C); X = np.load(f"{DATA}/pull/{sys.argv[1]}/x_{int(round(t * 30)) * 2:04d}.npy"); q = X - np.array(C['pos']); z = q @ f; h = 18 / C['lens']; sx = 960 + (q @ r) / z / h * 960; sy = 540 - (q @ u) / z / h * 960
k = (z > 50) & (np.abs(sx - px) < 60) & (np.abs(sy - py) < 90); j, i = np.nonzero(k); d = z[k]; print(t, C['pos'], len(j), 'points; depth', np.percentile(d, [0, 5, 25, 50, 75, 100]).round() if len(d) else '')
o = np.argsort(d)[:14]; [print(j[a], i[a], X[j[a], i[a]].round(), 'depth', round(float(d[a])), 'pixel', round(float(sx[j[a], i[a]])), round(float(sy[j[a], i[a]]))) for a in o]
