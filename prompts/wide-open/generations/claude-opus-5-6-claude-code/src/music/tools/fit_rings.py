"""Finds, for every ring of the lotus, the piece of each recording whose swell peaks where the ring moves fastest. Prints the table RINGS for cues46.py"""
import os, sys, numpy as np; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H, os.path.join(H, 'tools')]; import mix; from dsp import *
R = ((46.59, 47.5, 48.7), (47.33, 48.2, 49.4), (48.05, 48.9, 50.0), (48.71, 49.5, 50.5), (49.36, 50.1, 50.9), (49.92, 50.55, 51.3), (50.63, 51.2, 51.9)); w = np.hanning(25); w /= w.sum(); out = []
for j, (a, m, z) in enumerate(R):
    row = []
    for f, p, lp, hi in (('unroll', -9 + 1.2 * j, 2200 + 950 * j, 3.8), ('feathers', -5 + .8 * j, 9000, 2.9), ('cloth_shake', -8, 1800, 7.5)):
        T = z + .25 - a; L = T * 2 ** (p / 12); best = None
        for s in np.arange(.1, hi - L, .12 if f != 'cloth_shake' else .3):
            x = mix.cue(f, s, s + L, -25, dict(p=p, lp=lp, hp=120, fi=m - a, fo=z + .25 - m)); e = np.convolve((x[:len(x) // 480 * 480] ** 2).mean(1).reshape(-1, 480).mean(1), w, 'same'); t = np.arange(len(e)) / 100 + .005; pk = a + t[e.argmax()]; g = np.exp(-((t - (m - a)) / .42) ** 2); fit = float((e * g).sum() / np.sqrt((e ** 2).sum() * (g ** 2).sum())); sc = abs(pk - m) + .5 * (1 - fit)
            if best is None or sc < best[0]: best = (sc, round(float(s), 2), round(pk - m, 2), round(fit, 2))
        row.append(best[1:])
    out.append(row); print(j, row, flush=True)
print('PIECES =', tuple(tuple(q[0] for q in r) for r in out))
