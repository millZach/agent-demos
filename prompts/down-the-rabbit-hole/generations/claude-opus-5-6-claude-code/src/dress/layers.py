"""layers.py <sim> <step> [--first n --to n]: how far the petticoat stands outside the skirt (sampled at the same place round the body), and the lengths of both hems along the leg"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from frames import Frames; import common as C
from scipy.spatial import cKDTree
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d; fr = Frames(a[1], first=opt('--first', 0))
for f in range(0, opt('--to', 270), int(a[2])):
    S, P = fr.grid('skirt', f), fr.grid('petti', f); n = -np.cross(np.roll(S, -1, 1) - np.roll(S, 1, 1), np.gradient(S, axis=0)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    d, i = cKDTree(S[:-1].reshape(-1, 3)).query(P[4:].reshape(-1, 3)); q = P[4:].reshape(-1, 3) - S[:-1].reshape(-1, 3)[i]; e = (q * n[:-1].reshape(-1, 3)[i]).sum(1); in_ = d < .03
    ln = np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0); print('t %.2f outside %.1f%% worst %.1f mm | petticoat length min %.3f mean %.3f' % ((f + fr.first) / 60, 100 * (e[in_] > .001).mean(), 1000 * e[in_].max(), ln.min(), ln.mean()))
