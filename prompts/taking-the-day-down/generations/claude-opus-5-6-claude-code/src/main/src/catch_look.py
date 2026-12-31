"""Where the caught spot would be without the catch: seen from the tip (distance, bearing from north, pitch), and how the hem beside it lies.   SHOT=race FLY=whole python catch_look.py"""
import glob, os
import numpy as np
from layout import *
S = np.array([694.1, 4773.4, 1131.5]); f = {int(os.path.basename(p)[2:-4]): p for d in ('race3', 'race4') for p in sorted(glob.glob(f'{DATA}/pull/{d}/x_*.npy'))}


def seen(P, t):
    c = flight(t); r, u, fw = cam_axes(c); v = P - np.array(c['pos']); z = v @ fw; h = 18 / c['lens']; return np.stack([(v @ r) / (z * h) * .5 + .5, .5 - (v @ u) / (z * h * 9 / 16) * .5, z], -1)


def polar(v): return np.linalg.norm(v), np.degrees(np.arctan2(v[0], v[1])), np.degrees(np.arctan2(v[2], np.hypot(v[0], v[1])))


for n in sorted(f):
    if n < 1152 or n % 6: continue
    t = n / 60; X = np.load(f[n]); c = flight(t); v = X[3, 848] - S; q = seen(X[3, 848], t); out = [f'{t:5.2f} s camera {np.round(c["pos"]).astype(int).tolist()} yaw {c["yaw"]:.0f} pitch {c["pitch"]:.0f} lens {c["lens"]:.0f} | spot %4.0f m, bearing %4.0f, pitch %4.0f' % polar(v) + f', picture {q[0]:.2f} {q[1]:.2f} | hem']
    for i in (300, 500, 600, 700, 780, 900, 1000): p = X[0, i]; q = seen(p, t); a = polar(p - S); out.append(f'{i}: {a[0]:.0f} m {a[1]:.0f}/{a[2]:.0f} ({q[0]:.2f} {q[1]:.2f})')
    print(' '.join(out))
print('the band in the picture at', {t: [np.round(seen(S + s * np.array([-.3584, .9336, .02]), t)[:2], 2).tolist() for s in (100, 300, 1000, 3000, 8000)] for t in (19.4, 19.8, 20.2, 20.6)})
