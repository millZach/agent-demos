"""How different is every pair of bars from the pair before (0 = the same)? python tools/growth.py old.wav new.wav"""
import os, sys, numpy as np; os.environ['BPM'] = '102.75'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ears import *
ed = np.geomspace(140, 12000, 29); fr = np.fft.rfftfreq(N, 1 / SR); B = np.digitize(fr, ed)
for f in sys.argv[1:]:
    S = spec(load(f).mean(1)) ** 2; E = 10 * np.log10(np.stack([S[:, B == b].sum(1) for b in range(1, 29)], 1) + 1e-3); q = lambda k: int(k * BEAT / 4 * SR / H); G = lambda a: np.stack([E[q(a * 16 + j):q(a * 16 + j + 1)].mean(0) for j in range(32)])
    print(f, ' '.join(f'{a}-{a + 1}:{np.abs(G(a) - G(a - 2)).mean():.1f}' for a in (5, 7, 9, 14, 16, 18, 20, 22)))
