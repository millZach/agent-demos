"""How calm is the cloth?  python jit.py <action> <side>  : speed relative to neighbours in time, after the smoothing in geo.py"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
g = geo.Sleeve(sys.argv[1], sys.argv[2]); r = []; F = range(5, g.N - 5, 17)
for f in F: a, b, c = (g.cloth(f + d) for d in (-1, 0, 1)); r.append(np.linalg.norm(a - 2 * b + c, axis=1) * 1000)
r = np.array(r); w = np.argsort(r.max(0))[-6:]; print(sys.argv[1:], 'shake mm/frame^2: median %.3f  99%% %.3f  99.9%% %.3f  max %.2f' % (np.median(r), *np.quantile(r, [.99, .999]), r.max()), 'worst (row, col)', [(int(i) // 160, int(i) % 160) for i in w], 'arm row 0.205 =', int(np.searchsorted(g.m['rs'], .205)))
if g.m['loop']: print('  loop seam: frame N to 1 moves %.2f mm (99.9%%), usual step %.2f mm' % (np.quantile(np.linalg.norm(g.cloth(g.N) - g.cloth(1), axis=1), .999) * 1000, np.quantile(np.linalg.norm(g.cloth(100) - g.cloth(101), axis=1), .999) * 1000))
