"""Do any triangles pass through each other? python cross.py <mesh dir>. Tests every edge against every nearby triangle, inside each layer and between layers."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')
import numpy as np, numba as nb; nb.set_num_threads(min(12, nb.config.NUMBA_NUM_THREADS))
@nb.njit
def bins(lo, hi, o, c, G, cnt, fill, items):
    for t in range(lo.shape[0]):
        a = ((lo[t] - o) / c).astype(np.int64); b = ((hi[t] - o) / c).astype(np.int64)
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1):
                for z in range(a[2], b[2] + 1):
                    k = (x * G[1] + y) * G[2] + z
                    if fill: items[cnt[k]] = t
                    cnt[k] += 1
@nb.njit(parallel=True)
def test(va, ea, vb, fb, same, start, items, o, c, G):
    hit = np.zeros(ea.shape[0], np.int64)
    for e in nb.prange(ea.shape[0]):
        p, q = va[ea[e, 0]], va[ea[e, 1]]; d = q - p; a = ((np.minimum(p, q) - o) / c).astype(np.int64); b = ((np.maximum(p, q) - o) / c).astype(np.int64); f = 0
        for x in range(max(a[0], 0), min(b[0] + 1, G[0])):
            for y in range(max(a[1], 0), min(b[1] + 1, G[1])):
                for z in range(max(a[2], 0), min(b[2] + 1, G[2])):
                    k = (x * G[1] + y) * G[2] + z
                    for m in range(start[k], start[k + 1]):
                        t = items[m]; i, j, l = fb[t, 0], fb[t, 1], fb[t, 2]
                        if same and (i == ea[e, 0] or j == ea[e, 0] or l == ea[e, 0] or i == ea[e, 1] or j == ea[e, 1] or l == ea[e, 1]): continue
                        A = vb[i]; u = vb[j] - A; w = vb[l] - A; h = np.cross(d, w); det = u @ h
                        if abs(det) < 1e-14: continue
                        s = p - A; r = (s @ h) / det
                        if r <= 1e-6 or r >= 1 - 1e-6: continue
                        g = np.cross(s, u); v = (d @ g) / det
                        if v <= 1e-6 or r + v >= 1 - 1e-6: continue
                        n = (w @ g) / det
                        if 1e-6 < n < 1 - 1e-6: f = t + 1
        hit[e] = f
    return hit
def grid(v, f, c=.12):
    T = v[f]; lo, hi = T.min(1), T.max(1); o = lo.min(0) - .01; G = np.ceil((hi.max(0) - o) / c).astype(np.int64) + 1; cnt = np.zeros(G.prod() + 1, np.int64); bins(lo, hi, o, c, G, cnt, False, cnt); st = np.r_[0, np.cumsum(cnt[:-1])]; it = np.zeros(st[-1], np.int32); bins(lo, hi, o, c, G, st[:-1].copy(), True, it); return st, it, o, c, G
def edges(f): return np.unique(np.sort(np.r_[f[:, :2], f[:, 1:], f[:, [2, 0]]], 1), axis=0)
def hits(va, fa, vb=None, fb=None):
    """points of the edges of a that pass through triangles of b (or of a itself), and points of those triangles"""
    s = vb is None; va = va.astype(np.float64); vb = va if s else vb.astype(np.float64); fb = fa if s else fb; e = edges(fa); h = test(va, e, vb, fb.astype(np.int64), s, *grid(vb, fb.astype(np.int64))); return e[h > 0].ravel(), fb[h[h > 0] - 1].ravel()
if __name__ == '__main__':
    L = {k: np.load(sys.argv[1] + '/%s.npz' % k) for k in ('outer', 'inner', 'matrix', 'ims')}
    D = {k: (d['v'].astype(np.float64), d['f'].astype(np.int64)) for k, d in L.items()}; E = {k: edges(f) for k, (v, f) in D.items()}; Q = {k: grid(*D[k]) for k in D}
    bad = 0
    for a, b in (('outer', 'outer'), ('inner', 'inner'), ('matrix', 'matrix'), ('ims', 'ims'), ('outer', 'inner'), ('inner', 'outer'), ('inner', 'matrix'), ('matrix', 'inner'), ('ims', 'outer'), ('ims', 'inner')):
        h = test(D[a][0], E[a], *D[b], a == b, *Q[b]); bad += (h > 0).sum(); print('%-7s edges through %-7s %6d of %d' % (a, b, (h > 0).sum(), len(h)), flush=True)
    print('CROSSING' if bad else 'PASS'); sys.exit(bool(bad))
