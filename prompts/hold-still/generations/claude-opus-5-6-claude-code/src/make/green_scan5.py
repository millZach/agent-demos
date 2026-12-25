"""trees_raw.npz -> share/forest_today.npz: which kind, our own crown taken out. kind numbers as in green.KINDS"""
import numpy as np, sys; sys.path.insert(0, 'src')
d = np.load('trees_raw.npz'); x, y, h, r = d['x'], d['y'], d['h'], d['r']; g = np.random.default_rng(12); D = np.hypot(x, y); n = len(x)
own = (D < 15.5) & (h > 52); print('own crown pieces', [(round(float(a), 1), round(float(b), 1), round(float(c), 1)) for a, b, c in zip(x[own], y[own], h[own])])
seq = (h > 69) | ((h > 58) & (r > 6.3)); k = np.where(seq, 7, g.choice([0, 1, 2, 3, 4], n, p=[.66, .06, .13, .03, .12])); k = np.where(~seq & (h < 27), 5, k); k = np.where(~seq & (h > 58) & (k != 1), 2, k)
# one giant split into several tops: keep the highest within 9 m
o = np.argsort(-h); drop = own.copy()
for i in o:
    if k[i] == 7 and not drop[i]: q = (np.hypot(x - x[i], y - y[i]) < 8.0) & (k == 7) & (np.arange(n) != i); drop |= q
m = ~drop & (h > 2.); np.savez('/root/work/holdstill/share/forest_today.npz', x=x[m], y=y[m], h=h[m], r=r[m], kind=k[m]); print(m.sum(), 'trees', np.bincount(k[m], minlength=9)); D = D[m]; o = np.argsort(D)[:28]
for i in o: print(f'{x[m][i]:7.1f}{y[m][i]:7.1f} {D[i]:5.1f} m compass {np.degrees(np.arctan2(x[m][i], y[m][i]))%360:4.0f} h {h[m][i]:5.1f} r {r[m][i]:4.1f} kind {k[m][i]}')
