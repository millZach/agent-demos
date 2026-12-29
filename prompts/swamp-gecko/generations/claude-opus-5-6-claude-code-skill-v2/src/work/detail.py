"""Surface detail: tubercles, pebble scales and duckweed. height(p, n) gives millimetre relief for the sculpt,
and the same scattered points drive the paint later, so colour and relief line up."""
import numpy as np, gecko_sdf as G
from scipy.spatial import cKDTree
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def hash3(c, k):
    h = (c[..., 0] * 374761393 + c[..., 1] * 668265263 + c[..., 2] * 2147483647 + k * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffffff) / float(0xffffff)
_R = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))[0]      # turned off-axis so cells never line up with the body
def worley(p, cell):
    q = p @ _R / cell; b = np.floor(q).astype(np.int64); f1 = np.full(len(p), 9.); f2 = f1.copy()
    for i in range(-1, 2):
        for j in range(-1, 2):
            for k in range(-1, 2):
                c = b + [i, j, k]; o = np.stack([hash3(c, 1), hash3(c, 2), hash3(c, 3)], 1)
                d = np.linalg.norm(c + .02 + .96 * o - q, axis=1); m = d < f1
                f2 = np.where(m, f1, np.minimum(f2, d)); f1 = np.where(m, d, f1)
    return f1, f2
def noise(p, cell, seed=0):
    q = p / cell; b = np.floor(q).astype(np.int64); t = q - b; t = t * t * (3 - 2 * t); r = 0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                r = r + hash3(b + [i, j, k], seed) * np.abs(1 - i - t[:, 0]) * np.abs(1 - j - t[:, 1]) * np.abs(1 - k - t[:, 2])
    return r
def masks(p, n):
    f = -p[:, 1]; x = np.abs(p[:, 0]); z = p[:, 2]
    dorsal = ss(-.35, .35, n[:, 2] + 1.2 * (z - .15))
    eye = ss(1.05, 1.35, np.linalg.norm(np.stack([x, p[:, 1], z], 1) - G.EYE_C, axis=1) / G.EYE_R)
    mouth = 1 - ss(.014, .034, np.abs(z - G.mouth_z(x, f))) * 1.0
    mouth = mouth * ss(G.MC_F + G.HF - .03, G.MC_F + G.HF, f)
    feet = 1 - ss(.035, .075, z)
    snout = ss(.44, .50, f)
    return dict(dorsal=dorsal, eye=eye, mouth=mouth, feet=feet, snout=snout)
_T = None
def scatter():
    global _T
    if _T is not None: return _T
    rng = np.random.default_rng(7)
    lo, hi = np.array([-.38, -.58, .0]), np.array([.38, .70, .47]); c = rng.uniform(lo, hi, (300000, 3))
    d = G.chunked(G.sdf, c); c = c[np.abs(d) < .03]; c = G.project_all(G.sdf, c, 5)
    n = np.concatenate(list(G.POOL.map(lambda q: G.grad(G.sdf, q), np.array_split(c, 16)))); n /= np.linalg.norm(n, axis=1, keepdims=True)
    m = masks(c, n); f = -c[:, 1]; head = ss(.27, .31, f)
    want = m['dorsal'] * m['eye'] * (1 - m['mouth']) * (1 - m['feet']) * (1 - .9 * m['snout'])
    size = (.0082 - .0030 * head) * (.62 + .62 * rng.random(len(c)) ** 1.6)
    ok = (want > .5) & (rng.random(len(c)) < want); c, n, size = c[ok], n[ok], size[ok]
    keep = []; cell = {}; R = .026                              # greedy Poisson discs, spacing follows size
    for i in range(len(c)):
        k = tuple(np.floor(c[i] / R).astype(int)); sp = size[i] * 2.3; bad = False
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for e in (-1, 0, 1):
                    for j in cell.get((k[0] + a, k[1] + b, k[2] + e), ()):
                        if np.dot(c[i] - c[j], c[i] - c[j]) < (sp * .5 + size[j] * 1.15) ** 2: bad = True; break
        if not bad: keep.append(i); cell.setdefault(k, []).append(i)
    tub = (c[keep], size[keep])
    # duckweed: little clusters of two or three round leaves, on top surfaces only
    top = np.where((n[:, 2] > .62) & (c[:, 2] > .2))[0]; rng.shuffle(top); cen = []
    for i in top:
        if all(np.linalg.norm(c[i] - c[j]) > .058 for j in cen): cen.append(i)
        if len(cen) == 24: break
    L, Ls = [], []
    for i in cen:
        a0 = rng.uniform(0, 6.28); u = np.cross(n[i], [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n[i], u)
        for k in range(rng.integers(2, 4)):
            a = a0 + k * 2.2; r = rng.uniform(.0062, .0090); L.append(c[i] + (u * np.cos(a) + v * np.sin(a)) * r * .82); Ls.append(r)
    L = G.project(G.sdf, np.array(L), 4)
    _T = dict(tub=tub, tub_tree=cKDTree(tub[0]), leaf=(L, np.array(Ls)), leaf_tree=cKDTree(L)); print('tubercles', len(keep), 'leaves', len(L)); return _T
def near(tree, sizes, p, k):
    d, i = tree.query(p, k=k, distance_upper_bound=.022, workers=8); s = np.append(sizes, 1.)[np.minimum(i, len(sizes))]
    return np.where(np.isfinite(d), d / s, 9.), i
def height(p, n):
    T = scatter(); m = masks(p, n)
    d, _ = near(T['tub_tree'], T['tub'][1], p, 4); r = d.min(1); s = T['tub'][1]
    h = .0030 * np.sqrt(np.clip(1 - r ** 2, 0, 1)) * ss(1.0, .75, r)
    f1, f2 = worley(p, .0072); soft = .35 + .65 * m['dorsal']
    h += .00075 * soft * (ss(0, .34, f2 - f1) - .5) * (1 - .6 * m['mouth']) * m['eye'] * (1 - ss(.0, .5, h / .003))
    d, _ = near(T['leaf_tree'], T['leaf'][1], p, 3); r = d.min(1); leaf = ss(1.02, .86, r)
    h = h * (1 - leaf) + leaf * (.0032 - .0009 * np.clip(r, 0, 1) ** 2)
    return h, leaf
def normals(p):
    n = np.concatenate(list(G.POOL.map(lambda q: G.grad(G.sdf, q), np.array_split(p, max(1, len(p) // 20000))))); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def apply(v): n = normals(v); h, _ = height(v, n); return v + n * h[:, None]
