"""unpinch.py <data set> [from to] : two balls that the arm has squeezed into each other (deeper than 1 mm) are pushed apart again together with their neighbours, softly over time. Only places move, by a few millimetres; numbers of balls, hits and splits stay. Writes the pictures' ball files anew (temp + replace, because they are hard links)."""
import sys, os, numpy as np; sys.path.insert(0, '/root/work/ball'); import geo
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from multiprocessing import Pool
RUN = sys.argv[1]; D = f'/root/work/ball/cache/{RUN}/'; A, B = (int(v) for v in (sys.argv[2:4] or (1000, 2340))); LIM = float(os.environ.get('LIM', .0010)); arm = np.load(D + 'rigid.npz')['arm'][:, 1].astype(float); TH = -78 * np.pi / 180; Zt = geo.DEPTH - .006
def load(f): return np.load(D + f'balls/{f:05d}.npy')
def deep(p, u, lim):
    q = cKDTree(p).query_pairs(.012 - lim, output_type='ndarray'); return q[(u[q] > .98).all(1)] if len(q) else q
def solve(f):
    d = load(f); a = np.flatnonzero(d[:, 29] > .5); p = d[a, 8:11].astype(float) - [0, 0, geo.Z0]; u = d[a, 15]; q = deep(p, u, LIM)
    if not len(q): return f, None, None, 0, 0
    q = q[np.hypot(p[q[:, 0], 0], p[q[:, 0], 1]) < .19]; worst = (.012 - np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1)).max() if len(q) else 0
    mid = (p[q[:, 0]] + p[q[:, 1]]) / 2; T = cKDTree(p); near = np.unique(np.concatenate([np.array(T.query_ball_point(m, .042), int) for m in mid])); near = near[u[near] > .98]; o = p[near].copy(); x = o.copy(); fr = np.min([np.linalg.norm(o - m, axis=1) for m in mid], 0); free = np.clip((.042 - fr) / .014, 0, 1)[:, None]
    t = TH - arm[f]; fw = np.array([np.sin(t), -np.cos(t), 0]); e = np.array([np.cos(t), np.sin(t), 0]); behind = (o @ fw < .030) & (o @ fw > -.004) & (o @ e > 0); z1 = max(Zt, o[:, 2].max()); r1 = np.maximum(.184, np.hypot(o[:, 0], o[:, 1])); r0 = np.hypot(o[:, 0], o[:, 1]); out = r0 > .175
    for k in range(160):
        pr = cKDTree(x).query_pairs(.012, output_type='ndarray')
        if len(pr):
            v = x[pr[:, 1]] - x[pr[:, 0]]; l = np.linalg.norm(v, axis=1); g = .0119 - l; w = g > 0; v, l, g, i, j = v[w], l[w], g[w], pr[w, 0], pr[w, 1]; m = (v / np.maximum(l, 1e-6)[:, None]) * (g * .5)[:, None]; dx = np.zeros_like(x); c = np.zeros(len(x)); np.add.at(dx, i, -m); np.add.at(dx, j, m); np.add.at(c, i, 1); np.add.at(c, j, 1); x += free * dx / np.maximum(c, 1)[:, None] * 1.3
        s = (x - o) @ fw; back = behind & (s < 0); x[back] -= s[back, None] * fw; x[:, 2] = np.clip(x[:, 2], min(.006, o[:, 2].min()), z1); r = np.hypot(x[:, 0], x[:, 1]); k_ = np.where(r > r1, r1 / r, 1); x[:, :2] *= k_[:, None]; r = np.hypot(x[:, 0], x[:, 1]); lo = np.where(out, np.minimum(r0, .181), 0); k_ = np.where(r < lo, lo / np.maximum(r, 1e-9), 1); x[:, :2] *= k_[:, None]
    q2 = cKDTree(x).query_pairs(.012, output_type='ndarray'); left = (.012 - np.linalg.norm(x[q2[:, 0]] - x[q2[:, 1]], axis=1)).max() if len(q2) else 0
    return f, a[near], x - o, worst, left
def write(a):
    f, ids, m = a; d = load(f); 
    for c in (0, 8, 16): d[ids, c:c + 3] += m
    p = D + f'balls/{f:05d}.npy'; np.save(p + '.t.npy', d); os.replace(p + '.t.npy', p)
if __name__ == '__main__':
    with Pool(10) as P:
        R = P.map(solve, range(A, B), 8); hit = [r for r in R if r[1] is not None and len(r[1])]; ids = np.unique(np.concatenate([r[1] for r in hit])); col = {i: k for k, i in enumerate(ids)}; M = np.zeros((B - A, len(ids), 3))
        for f, i, m, *_ in hit: M[f - A, [col[k] for k in i]] = m
        S = gaussian_filter1d(M, float(os.environ.get("SIG", 2)), axis=0, mode='constant'); S = np.where(np.abs(M) > 0, .35 * S + .65 * M, S) if False else S; todo = [(A + k, ids[np.abs(S[k]).max(1) > 2e-5], S[k][np.abs(S[k]).max(1) > 2e-5]) for k in range(B - A) if np.abs(S[k]).max() > 2e-5]
        n0 = [(r[0], round(r[3] * 1e3, 1), round(r[4] * 1e3, 1)) for r in hit]; w = sorted(n0, key=lambda v: -v[1])[:6]; print(len(hit), 'pictures with a pair deeper than', LIM * 1e3, 'mm; worst before / after (mm):', w, '| balls moved', len(ids), 'farthest %.1f mm' % (np.linalg.norm(S, axis=2).max() * 1e3), '| fastest change %.2f mm a picture' % (np.linalg.norm(np.diff(S, axis=0), axis=2).max() * 1e3))
        if os.environ.get('DRY') != '1': P.map(write, todo, 8); R2 = P.map(solve, range(A, B), 8); w = sorted([(r[0], round(r[3] * 1e3, 1)) for r in R2 if r[1] is not None], key=lambda v: -v[1]); print('written', len(todo), 'pictures; now deeper than the limit:', len(w), w[:6])
