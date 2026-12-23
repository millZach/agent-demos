"""Where exactly do the attacks sit? Folds short-window attack strength on a beat, per 2 bars, at 136 and 137. python tools/fold.py take bpm"""
import sys, numpy as np; sys.path.insert(0, 'tools'); from ears import *
f, bpm = sys.argv[1], float(sys.argv[2]); m = load(f, 1)[:, 0]; n, h = 512, 48; b = 60 / bpm
S = spec(m, n, h); fr = np.fft.rfftfreq(n, 1 / SR); L = np.log1p(3 * S); o = np.r_[np.zeros(3), np.maximum(L[3:] - L[:-3], 0)[:, fr > 1200].mean(1)]; lo = np.r_[np.zeros(6), np.maximum(L[6:] - L[:-6], 0)[:, (fr > 40) & (fr < 240)].mean(1)]; t = np.arange(len(o)) * h / SR
out = []
for B in range(0, 41, 2):
    a = B * 4 * b; k = np.arange(8) * b + a; P = np.arange(-.22, .22, .001); r = []
    for q in (o, lo):
        v = np.interp((k[:, None] + P), t, q); c = gaussian_filter1d(v.mean(0), 1.5); idx = np.argsort(-c); pk = [i for i in idx if c[i] == c[max(0, i - 25):i + 26].max()][:3]; r.append(' '.join(f'{P[i] * 1000:+4.0f}({c[i] / c.mean():.1f})' for i in pk))
    out.append(f'{B:2d} | {r[0]:36s} | {r[1]}')
print(f'== {f} at {bpm}\n' + '\n'.join(out))
