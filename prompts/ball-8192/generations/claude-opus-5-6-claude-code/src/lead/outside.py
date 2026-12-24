"""outside.py <data set> [from to] : which balls are outside the drum before it bursts, since when, and where they went through"""
import sys, numpy as np; sys.path.insert(0, '/root/work/ball'); import geo
C = '/root/work/ball/cache/%s/balls/' % sys.argv[1]; a, b = (int(x) for x in (sys.argv[2:4] or (840, 2388))); S = {}
for f in range(a, b, 1):
    d = np.load(C + f'{f:05d}.npy'); q = d[:, 29] > .5; p = d[:, 8:11] - [0, 0, geo.Z0]; r = np.hypot(p[:, 0], p[:, 1]); bad = q & ((r > .1865) | (p[:, 2] > .0595) | (p[:, 2] < .0035))
    for i in np.flatnonzero(bad): S.setdefault(int(i), []).append((f, *[round(float(v) * 1000, 1) for v in p[i]], round(float(r[i]) * 1000, 1), round(float(d[i, 15]), 2)))
print(len(S), 'balls'); 
for i, L in sorted(S.items(), key=lambda x: -max(max(l[4] - 184, abs(l[3] - 31) - 25) for l in x[1]))[:14]: print(i, 'pictures', len(L), L[0], '...', L[len(L) // 2], '...', L[-1])
