"""leaves, petals and blossoming twigs as meshes, only numpy"""
import numpy as np, moss
def leaf(seed, kind="leaf", nu=17, nk=9):
    """one fallen leaf: length 2 along x, fold along the middle, its own curl. Returns points, quads, uv (along, across)"""
    q = np.random.default_rng(seed); u = np.linspace(-1, 1, nu); k = np.linspace(-1, 1, nk); U, K = np.meshgrid(u, k, indexing="ij"); s = (U + 1) / 2
    if kind == "leaf": w = .47 * np.sin(np.pi * np.clip(s, 0, 1) ** .82) ** .92 * (1 + .035 * np.sin(s * 44 + q.uniform(0, 6))) + .004; c1, c2, fold, tw = q.uniform(.05, .42), q.uniform(-.55, .75), q.uniform(.10, .30), q.uniform(-.5, .5)
    else: w = .62 * np.sin(np.pi * np.clip(s, 0, 1) ** 1.25) ** .62 + .01; c1, c2, fold, tw = q.uniform(.15, .45), q.uniform(.3, .8), .05, q.uniform(-.25, .25)
    y = K * w; z = c1 * U ** 2 * (1 + .4 * U) + c2 * y ** 2 * 1.6 + fold * np.abs(y) + tw * y * U * .6 + .025 * np.sin(5 * U + 3 * K + q.uniform(0, 6)) * np.abs(K); x = U * (1 - .10 * c1) - (.10 * (np.abs(K) ** 2) * (s > .93) if kind != "leaf" else 0)
    V = np.stack([x, y, z], -1).reshape(-1, 3); i = np.arange(nu - 1)[:, None] * nk + np.arange(nk - 1); F = np.stack([i, i + 1, i + nk + 1, i + nk], -1).reshape(-1, 4); T = np.stack([s, K], -1).reshape(-1, 2)
    if kind == "leaf":                                                    # the stalk
        n = 7; t = np.linspace(0, 1, n); c = np.stack([-1 - .42 * t, .05 * t ** 2 * q.uniform(-1, 1) * 3, V[nk // 2, 2] + .10 * t ** 2], 1); P = np.concatenate([c + [0, .016, 0], c - [0, .016, 0]]); j = np.arange(n - 1); G = np.stack([j, j + 1, j + 1 + n, j + n], 1) + len(V); V = np.concatenate([V, P]); F = np.concatenate([F, G]); T = np.concatenate([T, np.tile([[0., 0.]], (2 * n, 1))])
    return V, F, T
def _tube(P, r, n=5):
    D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9; return moss.tube(P, D, r, n)
def twig(seed, clusters=95, per=13, rf=.0080):
    """a blossoming branch, one long along z, base in the origin. Returns points, faces, value (0 bark, 1..2 petals: their shade), material index"""
    q = np.random.default_rng(seed); V, F, C, M = [], [], [], []; n0 = 0; tips = []
    def put(v, f, c, m): nonlocal n0; f = np.array([tuple(a) if len(a) == 4 else (*a, a[-1]) for a in f]); V.append(v); F.append(f + n0); C.append(np.broadcast_to(c, len(v))); M.append(np.full(len(f), m)); n0 += len(v)
    def grow(a, d, L, r, lev):
        n = 9; s = np.linspace(0, 1, n)[:, None]; b = q.normal(0, .18, 3); P = a + d * L * s + b * L * s ** 2 * .7 + q.normal(0, .006 * L, (n, 3)) * (s > 0); v, f = _tube(P, np.linspace(r, r * .45, n), 5); put(v, f, 0., 0)
        for t in np.linspace(.25 if lev == 0 else .15, 1, 26 if lev == 0 else 11 if lev == 1 else 5): i = t * (n - 1); j = min(int(i), n - 2); tips.append((P[j] + (P[j + 1] - P[j]) * (i - j), lev))
        if lev < 2:
            for t in np.sort(q.uniform(.18, .97, 11 if lev == 0 else 4)):
                i = t * (n - 1); j = min(int(i), n - 2); p = P[j] + (P[j + 1] - P[j]) * (i - j); e = q.normal(0, 1, 3); e -= d * (e @ d); e /= np.linalg.norm(e); g = d * q.uniform(.5, .9) + e * q.uniform(.6, 1.); g /= np.linalg.norm(g); grow(p, g, L * q.uniform(.26, .46) * (1.15 - .6 * t), r * .5, lev + 1)
    grow(np.zeros(3), np.array([0, 0, 1.]), 1., .0095, 0); T = np.array([t[0] for t in tips]); wt = np.array([.5, 1., 1.3])[[t[1] for t in tips]]; c = T[q.choice(len(T), clusters, p=wt / wt.sum())]
    ce = np.repeat(c, per, 0) + q.normal(0, .0115, (clusters * per, 3)); sh = np.repeat(q.random(clusters), per) * .5 + q.random(len(ce)) * .5; N = ce - np.repeat(c, per, 0) + [0, 0, .004]; N /= np.linalg.norm(N, axis=1, keepdims=True); A = np.cross(N, q.normal(0, 1, N.shape)); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(N, A); R = rf * q.uniform(.75, 1.2, len(ce)); cup = q.uniform(.1, .75, len(ce))
    pts, fc, cc = [], [], []
    for k in range(5):                                                    # five petals of four points and a notch
        a = k * 2 * np.pi / 5; m = len(ce)
        for rr, da, zz in ((.10, 0., 0.), (.62, -.50, .35), (1., -.27, .8), (.93, 0., .75), (1., .27, .8), (.62, .50, .35)): pts.append(ce + (A * np.cos(a + da) [..., None] if False else A * np.cos(a + da)) * (R * rr)[:, None] + B * np.sin(a + da) * (R * rr)[:, None] + N * (R * cup * zz)[:, None]); cc.append(1 + sh * .8 + (.2 if rr > .5 else 0.))
        o = (np.arange(m)); b0 = 6 * k * m; ix = [b0 + j * m + o for j in range(6)]; fc.append(np.stack([ix[0], ix[1], ix[2], ix[3]], 1)); fc.append(np.stack([ix[0], ix[3], ix[4], ix[5]], 1))
    put(np.concatenate(pts), np.concatenate(fc), np.concatenate(cc), 1); return np.concatenate(V), np.concatenate(F), np.concatenate(C), np.concatenate(M)
if __name__ == "__main__":
    for k in range(3): v, f, c, m = twig(k); print("twig", len(v), len(f), v.min(0).round(2), v.max(0).round(2), f.max() < len(v))
    v, f, t = leaf(1); print("leaf", len(v), len(f), v.min(0).round(2), v.max(0).round(2))
