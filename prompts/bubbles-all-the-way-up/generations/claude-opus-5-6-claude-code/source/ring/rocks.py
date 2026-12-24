"""Twelve broken blocks of dirty ice, modelled by numbers.   py/bin/python ring/rocks.py [level 6]      -> out/ring/rocks.npz: V (12, n, 3) largest diameter 1, F faces, cav (12, n) 0 = deep crack, .5 = flat, 1 = sharp edge
A lump cut by many planes (broken faces), worn at the edges, with cracks, a few hits, and roughness in every size."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ringnum import *
t0 = time.time(); LV = int(sys.argv[1]) if len(sys.argv) > 1 else 6
def ico(n):
    p = (1 + 5 ** .5) / 2; V = np.array([(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)], float); V /= np.linalg.norm(V, axis=1)[:, None]; F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(n):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); key = E[:, 0].astype(np.int64) * len(V) + E[:, 1]; u, first, k = np.unique(key, return_index=True, return_inverse=True); k = k.ravel() + len(V); mid = V[E[first]].mean(1); V = np.concatenate([V, mid / np.linalg.norm(mid, axis=1)[:, None]]); a, b, c = k.reshape(3, -1); F = np.concatenate([np.stack(q, 1) for q in ((F[:, 0], a, c), (F[:, 1], b, a), (F[:, 2], c, b), (a, b, c))])
    return V, F
U, F = ico(LV); n = len(U); E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]), 1), axis=0)
def vnoise(p, seed):
    """smooth noise on a random grid, -1 to 1"""
    r = np.random.default_rng(seed); G = 32; g = r.uniform(-1, 1, (G, G, G)).astype(np.float32); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); v = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): v = v + g[(i[:, 0] + dx) % G, (i[:, 1] + dy) % G, (i[:, 2] + dz) % G] * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return v
def fbm(p, seed, octaves, rough=.5, ridge=False):
    v, a, s = 0, 1., 0
    for k in range(octaves): q = vnoise(p * 2.03 ** k + 7.1 * k, seed + k); q = 1 - 2 * np.abs(q) if ridge else q; v = v + a * q; s += a; a *= rough
    return v / s
def smooth(v, k):
    d = np.bincount(E.ravel(), minlength=n)[:, None] if v.ndim > 1 else np.bincount(E.ravel(), minlength=n)
    for _ in range(k):
        w = np.zeros_like(v)
        for a, b in ((0, 1), (1, 0)): w += np.stack([np.bincount(E[:, a], v[E[:, b], j], n) for j in range(v.shape[1])], 1) if v.ndim > 1 else np.bincount(E[:, a], v[E[:, b]], n)
        v = w / d
    return v
def rock(s):
    r = np.random.default_rng(500 + s); k = int(r.integers(11, 19)); N = r.standard_normal((k, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; h = r.uniform(.60, 1.08, k); warp = U + .10 * np.stack([fbm(U * 1.3 + 9, 40 + 3 * s + j, 3) for j in range(3)], 1); c = np.clip(warp @ N.T, 1e-3, None) / h; R = np.minimum((c ** 26).sum(1) ** (-1 / 26), 1.5)          # broken faces that meet in edges
    P = U * R[:, None] * np.array([1., r.uniform(.70, .98), r.uniform(.55, .86)]); d = .050 * fbm(P * 1.9, 100 + s, 4) + .030 * fbm(P * 5., 200 + s, 4, .55, True) + .012 * fbm(P * 17., 300 + s, 4, .6)
    for i in range(int(r.integers(4, 8))):                                                                      # cracks along bent planes
        q = r.standard_normal(3); q /= np.linalg.norm(q); e = np.abs(P @ q - r.uniform(-.55, .55) + .10 * fbm(P * 1.7, 700 + 10 * s + i, 4)); w = r.uniform(.008, .024) * (.5 + .8 * np.clip(fbm(P * 2.1, 800 + 10 * s + i, 2) + .4, 0, 1)); d = d - r.uniform(.03, .085) * np.exp(-(e / w) ** 1.6) + .010 * np.exp(-((e - 2.2 * w) / w) ** 2)
    for i in range(int(r.integers(5, 13))):                                                                     # hits
        q = r.standard_normal(3); q /= np.linalg.norm(q); a = np.arccos(np.clip(U @ q, -1, 1)); w = .06 + .20 * r.random() ** 2.5; x = a / w; d = d + w * (.30 * np.where(x < 1, x * x - 1, 0) + .10 * np.exp(-((x - 1) / .22) ** 2))
    V = P + U * d[:, None]; V = V - V.mean(0); V /= 2 * np.linalg.norm(V, axis=1).max(); f = V[F]; fn = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); nn = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, j], 3), n) for j in range(3)], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]
    cav = 0
    for k_, g in ((3, .5), (14, .5)): cav = cav + g * np.clip(((V - smooth(V, k_)) * nn).sum(1) / (.0011 if k_ == 3 else .0045), -1, 1)
    return V.astype(np.float32), (.5 + .5 * smooth(cav, 1)).astype(np.float32)
A = [rock(s) for s in range(12)]; np.savez(f"{ROOT}/out/ring/rocks.npz", V=np.stack([a[0] for a in A]), F=F.astype(np.int32), cav=np.stack([a[1] for a in A])); print(f"12 rocks, {n} corners, {len(F)} faces each, {time.time() - t0:.1f} s")
