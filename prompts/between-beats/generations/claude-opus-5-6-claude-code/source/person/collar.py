"""adds the collar to the draped shirt: person/out/shirt.npz.  py/bin/python person/collar.py"""
import numpy as np, ictface
OUT = f"{ictface.HERE}/out"; z = np.load(f"{OUT}/shirtsim.npz"); w = z["v"].astype(float); f = z["f"]; zc = -2.6; g = np.random.default_rng(3)
from scipy.sparse import coo_matrix
i = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); A_ = coo_matrix((np.ones(2 * len(i)), (np.r_[i[:, 0], i[:, 1]], np.r_[i[:, 1], i[:, 0]])), shape=(len(w),) * 2).tocsr(); A_.data[:] = 1; dg = np.asarray(A_.sum(1)).ravel()[:, None]
for k_ in range(7):                                            # linen folds are soft: the solver's small sharp dents go, without shrinking (Taubin)
    w = w + .55 * (A_ @ w / dg - w); w = w - .57 * (A_ @ w / dg - w)
# the cut edge of the cloth: an even line, and how far every point is from it (for the hem)
import collections; cnt = collections.Counter((min(a, b), max(a, b)) for t in f.tolist() for a, b in zip(t, t[1:] + t[:1])); nb = collections.defaultdict(list)
for (a, b), k_ in cnt.items():
    if k_ == 1: nb[a].append(b); nb[b].append(a)
E = np.array([a for a in nb if len(nb[a]) == 2]); P_ = np.array([nb[a] for a in E]); top = w[E, 1] > -30; E, P_ = E[top], P_[top]; near = np.full(len(w), 9.)
old = w[E].copy()
for k_ in range(60): w[E] += .5 * (w[P_].mean(1) - w[E])
from scipy.spatial import cKDTree
d_, i_ = cKDTree(old).query(w, k=5); pull = (np.exp(-(d_[:, 0] / 1.1) ** 2))[:, None] * (w[E] - old)[i_].mean(1); pull[E] = 0; w = w + pull; near = cKDTree(np.vstack([w[E], (w[E] + w[P_[:, 0]]) / 2])).query(w)[0]
# at the nape the neckline lies lower and closer to the neck, she bends forward
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); q = sm(2.3, 1.0, np.hypot(w[:, 0], w[:, 2] - zc) / 7.4) * sm(2., -5., w[:, 2] - zc); w[:, 1] -= 2.4 * q; w[:, 2] += 1.6 * q
# collar: a band that stands up round the neck and folds over, open in front, with soft points
rr = np.hypot(w[:, 0] / 7.4, (w[:, 2] - zc) / 7.4); m = (rr < 1.22) & (w[:, 1] > -21); ph = np.arctan2(w[m, 0], w[m, 2] - zc); A = np.linspace(.42, 2 * np.pi - .50, 150); wr = lambda q: (q + np.pi) % (2 * np.pi) - np.pi; base = np.array([(w[m] * (k := np.exp(-(wr(ph - a) / .10) ** 2 - ((rr[m] - 1.02) / .06) ** 2))[:, None]).sum(0) / k.sum() for a in A])
from scipy.ndimage import gaussian_filter1d as gf
base[:, 1] = np.minimum(base[:, 1], np.median(base[:, 1]) + .8); base = gf(base, 7, axis=0); out = base - np.array([0, 0, zc]); out[:, 1] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True); u = np.linspace(0, 1, len(A)); e = np.minimum(u, 1 - u); front = np.clip(1 - e / .16, 0, 1) ** 1.5; wob = gf(g.normal(size=(len(A), 2)), 7, axis=0) * 6; up = np.array([0, 1., 0]); C = []
for r, h, o_ in ((0, -2.4, .25), (0, 0, .0), (.25, .9, -.10), (.55, 1.9, -.28), (.8, 2.7, -.25), (1, 3.05, .10), (1.1, 2.75, .55), (1.4, 1.7, 1.0), (1.8, .5, 1.45), (2.2, -.7, 1.75), (2.5, -1.7, 1.95)):
    turn = max(0, r - 1); h = h * (1 - .52 * np.clip((e - .22) / .2, 0, 1)) if h > 0 else h; hh = np.where(front > 0, h * (1 - .30 * front) - turn * 1.6 * front, h); C.append(base + up * (hh + .22 * wob[:, 0] * r)[:, None] + out * (o_ + .9 * front * max(0, r - .2) + .20 * wob[:, 1] * r)[:, None] + np.array([[1., 0, 0]]) * (np.where(u < .5, 1, -1) * front * turn * .9)[:, None])
C = np.array(C); nr, na = C.shape[:2]; cf = np.array([(j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i) for j in range(nr - 1) for i in range(na - 1)]); 

def finer(v, f, hold=()):
    """every triangle in four, then a light smoothing (the cut edge stays)"""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, k = np.unique(e, axis=0, return_inverse=True); k = k.ravel(); n = len(v); m = len(f); a, b, c = n + k[:m], n + k[m:2 * m], n + k[2 * m:]; F = np.concatenate([np.stack(q, 1) for q in ((f[:, 0], a, c), (f[:, 1], b, a), (f[:, 2], c, b), (a, b, c))]); V = np.vstack([v, (v[u[:, 0]] + v[u[:, 1]]) / 2])
    i = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); G = coo_matrix((np.ones(2 * len(i)), (np.r_[i[:, 0], i[:, 1]], np.r_[i[:, 1], i[:, 0]])), shape=(len(V),) * 2).tocsr(); c2 = G.max(1).toarray().ravel(); G.data[:] = 1; d = np.asarray(G.sum(1)).ravel()[:, None]; once = np.bincount(k, minlength=len(u)) == 1; fix = np.zeros(len(V), bool); fix[u[once].ravel()] = True; fix[n:][once] = True
    for _ in range(3): V = np.where(fix[:, None], V, V + .5 * (G @ V / d - V)); V = np.where(fix[:, None], V, V - .4 * (G @ V / d - V))
    return V, F


w, f = finer(w, f); near = cKDTree(np.vstack([w[E], (w[E] + w[P_[:, 0]]) / 2])).query(w)[0]
np.savez(f"{OUT}/shirt.npz", near=near.astype(np.float32), cv=C.reshape(-1, 3).astype(np.float32), cf=cf.astype(np.int32), v=w.astype(np.float32), f=f.astype(np.int32))
