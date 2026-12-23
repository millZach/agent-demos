"""Can each effect be heard over everything else? For every cue: how far it stands out in its best band, dB (0 or more = clear, -6 = just there, under -10 = lost). python tools/audible2.py D"""
import os, sys, numpy as np; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H, os.path.join(H, 'tools')]; import mix, cues46; mix.cues = cues46; mix.N = 5153600; from dsp import *
n = 2048; fr = np.fft.rfftfreq(n, 1 / SR); ed = np.geomspace(60, 14000, 23); band = np.digitize(fr, ed)
def bands(x): m = x.mean(1); m = np.pad(m, (0, max(0, n - len(m)))); k = max(1, (len(m) - n) // 1024 + 1); S = np.abs(np.fft.rfft(np.stack([m[i * 1024:i * 1024 + n] for i in range(k)]) * np.hanning(n), axis=1)) ** 2; return np.stack([S[:, band == b].sum(1) for b in range(1, 23)], 1) + 1e-7
k = []; fx, _, _ = mix.build({}, {}, k); out = {}
for v in sys.argv[1:]:
    mu = load(os.path.join(H, v + '.wav')); r = []
    for name, t, i, x in k:
        m = min(len(x), 5153600 - i); c = bands(x[:m]); o = bands((mu + fx)[i:i + m] - x[:m]); d = 10 * np.log10(c / o); e = c.sum(1); w = e > e.max() / 8; q = np.where(c > c.max() * 1e-3, d, -99).max(1); r.append((name, t, float(np.median(q[w]))))
    out[v] = r
last = None; row = ''
for j, (name, t, _) in enumerate(out[sys.argv[1]]):
    if name in ('leafbundle',) and j % 9: continue
    print(f'{t:6.2f} {name:11s} ' + '  '.join(f'{v} {out[v][j][2]:+5.0f}' for v in sys.argv[1:]))
