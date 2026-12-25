"""Real wall thickness, also for joined bodies: from points on the surface straight into the material until the other side. walls.py <folder> <layer,...> [a:b,...] ; pairs: how deep corners of b lie inside the solid a. Lengths in nm."""
import sys, numpy as np; D, LL = sys.argv[1:3]; PP = sys.argv[3] if len(sys.argv) > 3 else ''; sys.argv = ['x', 'web', 'none']; sys.path.insert(0, '/root/work/insideyou/spine')
from cellmesh import *; from scipy.spatial import cKDTree
def load(l): d = np.load(f'{D}/{l}.npz'); return weld(d['v'].astype(float), d['t'].astype(np.int64))
@nb.njit(parallel=True)
def shoot(P, N, v, t, start, near, far):
    out = np.full(len(P), 1e9)
    for i in nb.prange(len(P)):
        for k in range(start[i], start[i + 1]):
            j = near[k]; a, b, c = v[t[j, 0]], v[t[j, 1]], v[t[j, 2]]; u0, u1, u2 = b[0] - a[0], b[1] - a[1], b[2] - a[2]; w0, w1, w2 = c[0] - a[0], c[1] - a[1], c[2] - a[2]; d0, d1, d2 = -N[i, 0], -N[i, 1], -N[i, 2]
            h0, h1, h2 = d1 * w2 - d2 * w1, d2 * w0 - d0 * w2, d0 * w1 - d1 * w0; det = u0 * h0 + u1 * h1 + u2 * h2
            if abs(det) < 1e-14: continue
            s0, s1, s2 = P[i, 0] - a[0], P[i, 1] - a[1], P[i, 2] - a[2]; x = (s0 * h0 + s1 * h1 + s2 * h2) / det
            if x < 0 or x > 1: continue
            k0, k1, k2 = s1 * u2 - s2 * u1, s2 * u0 - s0 * u2, s0 * u1 - s1 * u0; y = (d0 * k0 + d1 * k1 + d2 * k2) / det
            if y < 0 or x + y > 1: continue
            z = (w0 * k0 + w1 * k1 + w2 * k2) / det
            if z > 1e-3 and z < out[i]: out[i] = z
    return out
def sample(v, t, n, g):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); A = np.linalg.norm(f, axis=1); i = g.choice(len(t), n, p=A / A.sum()); x = g.random((n, 2)); m = x.sum(1) > 1; x[m] = 1 - x[m]; T = v[t[i]]
    return T[:, 0] + x[:, :1] * (T[:, 1] - T[:, 0]) + x[:, 1:] * (T[:, 2] - T[:, 0]), f[i] / A[i][:, None]
g = np.random.default_rng(1); S = {}
for l in LL.split(','):
    v, t = load(l); S[l] = (v, t); P, N = sample(v, t, 20000, g); flat = (abs(np.abs(P[:, 0]) - np.abs(v[:, 0]).max()) < .02) | (abs(np.abs(P[:, 1]) - np.abs(v[:, 1]).max()) < .02); P, N = P[~flat], N[~flat]
    c = v[t].mean(1); r = np.linalg.norm(v[t] - c[:, None], axis=2).max(1); big = np.percentile(r, 99.5); L = cKDTree(c).query_ball_point(P, .3 + big); n = np.array([len(x) for x in L]); d = shoot(P, N, v, t, np.r_[0, np.cumsum(n)], np.concatenate([np.array(x, np.int64) for x in L]), .3) * 100; h = d < 60
    print(l, 'hit', round(h.mean(), 3), 'wall nm: median', *np.round(np.percentile(d[h], [50]), 2), ' 1/5/95/99 %', *np.round(np.percentile(d[h], [1, 5, 95, 99]), 2), flush=True)
for p in PP.split(','):
    if ':' not in p: continue
    a, b = p.split(':'); va, ta = S[a] if a in S else load(a); vb, tb = S[b] if b in S else load(b); P, N = sample(va, ta, 400000, g); d, i = cKDTree(P).query(vb); s = ((vb - P[i]) * N[i]).sum(1); q = -s[s < 0] * 100
    print(p, 'corners of', b, 'inside', a, f'{(s < 0).mean() * 100:.2f} %', 'depth nm median/99 %/max', *(np.round(np.r_[np.percentile(q, [50, 99]), q.max()], 2) if len(q) else [0]), flush=True)
