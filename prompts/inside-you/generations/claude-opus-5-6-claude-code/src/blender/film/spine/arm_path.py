"""way of the glial arm behind the twig: bent, thicker and thicker, round everything of the real neuron. Writes arm.json (control points x y z r)"""
import json, sys, numpy as np; sys.path.insert(0, '/root/work/insideyou/film'); import path as film
from scipy.spatial import cKDTree
N = '/root/work/insideyou/neuron'; d = np.load(f'{N}/surface2.npz'); F = np.load(f'{N}/fibres.npz'); LO, HI = np.array([-340, -20, -60]), np.array([-8, 520, 220])
P = [film.g(d['v'])]; R = [np.zeros(len(P[0]))]; at = film.g(d['spine_at']); c, s = np.cos(film.TURN), np.sin(film.TURN); v = d['spine_dir']; v = np.stack([c * v[:, 0] + s * v[:, 1], -s * v[:, 0] + c * v[:, 1], v[:, 2]], 1); m = ((at > LO) & (at < HI)).all(1) & ~((np.abs(at[:, 0]) < 21.2) & (np.hypot(at[:, 1], at[:, 2]) < 9))
for k in (3, 7, 11): P.append((at + v * (k * d['spine_scale'])[:, None])[m]); R.append(np.full(m.sum(), 1. if k < 9 else 3.))
P.append(film.g(F['p'])); R.append(F['r'] * 10); P, R = np.vstack(P), np.concatenate(R); m = ((P > LO) & (P < HI)).all(1); P, R = P[m], R[m]
# the surface has wide triangles: fill it
f = d['f']; g = film.g(d['v']); q = g[f].mean(1); m = ((q > LO) & (q < HI)).all(1); P = np.vstack([P, q[m]]); R = np.r_[R, np.zeros(m.sum())]; T = cKDTree(P); print('things in the way', len(P))
C = np.array([(-7.0, 5.2, 9.6, 1.3), (-9.8, 6.6, 9.0, 1.35), (-14, 7.6, 12.0, 1.4), (-20, 8.6, 16, 1.45), (-25, 15, 21.5, 1.6), (-27, 26, 23.5, 1.75), (-35, 35, 18, 1.9), (-48, 39, 18, 2.1), (-58, 48, 28, 2.4), (-61, 64, 37, 2.8), (-73, 79, 35, 3.2), (-92, 85, 30, 3.7), (-105, 101, 38, 4.3), (-105, 125, 54, 4.9), (-120, 148, 58, 5.4), (-146, 160, 50, 5.8), (-160, 188, 50, 6.2), (-158, 226, 66, 6.6), (-178, 262, 78, 7.0), (-206, 296, 74, 7.3), (-212, 345, 88, 7.6), (-240, 400, 110, 8.0), (-270, 470, 118, 8.2)], float); C0 = C.copy()
sys.argv = ['x', 'none']; from cellmesh import curve
def worst(C):
    S = curve(C[1:, :3], C[1:, 3], 8); X, r = S[:, :3], S[:, 3]; L = T.query_ball_point(X, r + 9.0); gap = np.full(len(X), 99.); push = np.zeros((len(X), 3))
    for i, l in enumerate(L):
        if l: q = X[i] - P[l]; e = np.linalg.norm(q, axis=1); a = e - R[l] - r[i]; k = np.argmin(a); gap[i] = a[k]; push[i] = (q * np.maximum(3.0 - a, 0)[:, None] / e[:, None]).sum(0) / max(1, (a < 3).sum())
    return gap, push
for it in range(400):
    gap, push = worst(C); n = len(C)
    for j in range(4, n): i = (j - 1) * 8; w = push[max(0, i - 8):i + 9]; w = w[np.linalg.norm(w, axis=1) > 0]; C[j, :3] += (w.mean(0) * .5 if len(w) else 0) + (C0[j, :3] - C[j, :3]) * .03 + (.002 * (C[j - 1, :3] + C[min(j + 1, n - 1), :3] - 2 * C[j, :3]) if j < n - 1 else 0)
gap, _ = worst(C); print('smallest gap', gap.min().round(2), gap.reshape(-1)[::4].round(1)); print(C.round(1).tolist()); tw = []                                                                                     # small side leaves of the arm, where there is room
r = np.random.default_rng(3); S = curve(C[1:, :3], C[1:, 3], 8)
for x in range(26, 104, 7):
    for k in range(60):
        p = S[x, :3]; t = S[x, 4:7] - p; t /= np.linalg.norm(t); u = np.cross(t, r.normal(0, 1, 3)); u /= np.linalg.norm(u); L = S[x, 3] * r.uniform(2.6, 5.0); b = r.normal(0, .35, 3); c = np.array([p, p + (u + t * .4) * L * .45 + b * L * .2, p + (u + t * .9 + b) * L * .85, p + (u * 1.05 + t * 1.5 + b * 1.6) * L]); e = curve(c, 1., 6)[:, :3]; q = T.query(e)[0]
        if q.min() > 5.5: tw.append([[*map(float, a), float(S[x, 3] * w)] for a, w in zip(c, (.62, .46, .40, .16))]); break
print('leaves', len(tw)); json.dump(dict(stem=C.round(3).tolist(), leaves=tw), open('/root/work/insideyou/film/spine/arm.json', 'w')); sys.exit()
json.dump(C.round(3).tolist(), open('/root/work/insideyou/film/spine/arm.json', 'w'))
