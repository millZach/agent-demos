"""calm_test.py : is the calm twin of the torn wall the unbroken wall, point for point, and is every tear a closed line there?"""
import os, sys, math, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, R + '/breaking']
import metal
W, C = metal.wall_mesh(), metal.wall_mesh(True); a, b = W['base'], C['base']; print('points', len(a), len(b), 'faces', len(W['faces']), len(C['faces'])); assert len(a) == len(b) and len(W['faces']) == len(C['faces'])
same = (np.sort(W['faces'], 1) == np.sort(C['faces'], 1)).all(1).mean(); print('same faces %.4f' % same)
SA, SB, _ = metal.wall_section(.0005)
def off(P):          # distance of (u, w) from the unbroken section
    X = np.concatenate([SA, SB[::-1]]); e = np.roll(X, -1, 0) - X; q = np.clip(((P[:, None] - X) * e).sum(2) / np.maximum((e * e).sum(1), 1e-18), 0, 1); return np.linalg.norm(P[:, None] - X - q[..., None] * e, axis=2).min(1)
k = np.random.default_rng(0).choice(len(b), 6000, False); fr = C['fresh'][k] > .99
for n, V in (('torn', a), ('calm', b)): d = off(V[k][:, 1:]); print(n, 'off the unbroken surface: most %.3f mm, usual %.4f mm, torn faces most %.3f' % (d[~fr].max() * 1e3, np.median(d[~fr]) * 1e3, d[fr].max() * 1e3))
print('torn against calm: most %.2f mm' % (np.linalg.norm(a - b, axis=1).max() * 1e3))
T = {c: metal._strip(*metal.TAB_DEG, (metal.TEARS[1], metal.TEARS[0]), .0005, .0010, {}, [], 21, dimple=0., calm=c) for c in (False, True)}; print('strip points', len(T[False]['V']), len(T[True]['V']))
nj = len(SA)
def edge(V, src_first, ni):          # the first or last line of face A and B
    A = V[:ni * nj].reshape(ni, nj, 3); return A[0 if src_first else -1]
from collections import namedtuple
def lines(p0, p1, tear, slits, seed, calm, tab=False):
    r = metal._strip(p0, p1, tear, .0005, .0010 if tab else .0016, {} if tab else {15.: 1.5, 45.: 1.2, 345.: 1.35, 315.: 1.2}, slits, seed, calm=calm, **(dict(dimple=0.) if tab else {})); src = r['src']; V = r['V']; ni = src.max() // nj + 1; n = ni * nj; o = {}
    first = np.unique(np.r_[0, np.flatnonzero(np.diff(src) < 0) + 1])          # faces A, B, then the rows of the rim
    A, B = (dict(zip(src[i:j], V[i:j])) for i, j in ((first[0], first[1]), (first[1], first[2]))); return [np.array([D.get(i, [np.nan] * 3) for i in range(k * nj, (k + 1) * nj)]) for D in (A, B) for k in (0, ni - 1)]
g = 360 * metal.D2T
for calm in (True, False):
    s = lines(2.6, 11.4, (40, None), [(0, .040, .0125, .0020), (0, .0095, .008, .0012)], 3, calm); e = lines(348.9, 359.6, (None, 60), [(1, .068, .0130, .0018), (1, .101, .0085, .0011)], 5, calm); t = lines(359.6, 362.6, (60, 40), [], 21, calm, True)
    for n, x, y in (('start of the wall, face A', s[0] + [g, 0, 0], t[1]), ('start, face B', s[2] + [g, 0, 0], t[3]), ('end of the wall, face A', e[1], t[0]), ('end, face B', e[3], t[2])): d = np.linalg.norm(x - y, axis=1); print('calm' if calm else 'torn', n, 'distance between the two sides: most %.4f mm, along the ring %.4f' % (np.nanmax(d) * 1e3, np.nanmax(abs(x - y)[:, 0]) * 1e3))
