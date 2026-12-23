"""Shapes of the meadow, pure numpy. Every shape stands on z = 0 around the origin and is built bent towards -Y (up the hill, where the wind goes) in small steps, and flattened in 8 directions.
A shape is a Geo: V (n,3), quads, tris, col (n,4) = (random of the blade, height along it 0..1, dryness 0..1, across -1..1), mat per face."""
import numpy as np
BLADE, STRAW, HEAD, YELLOW, WHITE, PINK, RED, LEAF, STEM, DARK, SOIL = range(11)
MATS = ["blade", "straw", "head", "yellow", "white", "pink", "red", "leaf", "stem", "dark", "soil"]

class Geo:
    def __init__(s): s.V, s.C, s.Q, s.T, s.MQ, s.MT, s.n = [], [], [], [], [], [], 0
    def add(s, V, C, quads=None, tris=None, mat=0):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V); s.C.append(np.asarray(C, float).reshape(-1, 4))
        for f, L, M in ((quads, s.Q, s.MQ), (tris, s.T, s.MT)):
            if f is not None and len(f): f = np.asarray(f, np.int64); L.append(f + s.n); M.append(np.broadcast_to(np.asarray(mat), (len(f),)).copy())
        s.n += len(V)
    def done(s):
        z = lambda L, k: np.concatenate(L) if L else np.zeros((0, k), np.int64)
        return dict(V=np.concatenate(s.V).astype(np.float32), C=np.concatenate(s.C).astype(np.float32), Q=z(s.Q, 4), T=z(s.T, 3),
                    MQ=np.concatenate(s.MQ) if s.MQ else np.zeros(0, int), MT=np.concatenate(s.MT) if s.MT else np.zeros(0, int))

def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)

def line(root, az, h, lean, curl, K, bend=0.0, press=0.0, pdir=(0, -1), rnd=None, stiff=0.35):
    """Centre lines of n blades with K segments. bend: tip angle (rad) added by the wind towards -Y. press 0..1 flattens towards pdir. Returns P, T (n, K+1, 3), S side vectors."""
    n = len(h); s = (np.arange(K) + 0.5) / K; d = np.stack([np.sin(az), np.cos(az)], -1)
    L = d[:, None, :] * (lean[:, None] + curl[:, None] * s[None] ** 1.6)[..., None]
    g = (stiff + (1 - stiff) * s ** 1.2)[None, :, None]
    if rnd is None: rnd = np.full(n, 0.5)
    L = L + np.array([0.0, -1.0]) * g * (bend * (0.72 + 0.56 * rnd))[:, None, None]
    if np.any(press > 0):
        r2 = (rnd * 7.31) % 1.0; a = np.arctan2(pdir[0], pdir[1]) + (r2 - 0.5) * 1.1 + 0.25 * np.sin(rnd * 40)
        k = np.clip(s[None] / (0.06 + 0.16 * r2[:, None]), 0, 1)                       # the kink sits low on the blade
        flat = np.radians(80 + 13 * ((rnd * 3.7) % 1.0))[:, None] * k + 0.12 * np.sin(6 * s[None] + 20 * rnd[:, None])
        Lp = np.stack([np.sin(a), np.cos(a)], -1)[:, None, :] * flat[..., None]
        p = np.clip(press * (0.8 + 0.5 * ((rnd * 5.3) % 1.0)), 0, 1)[:, None, None]   # a few blades spring back
        L = L * (1 - p) + Lp * p
    m = np.linalg.norm(L, axis=-1, keepdims=True); m2 = np.clip(m, 1e-6, 2.6)
    t = np.concatenate([L / np.maximum(m, 1e-6) * np.sin(m2), np.cos(m2)], -1)
    seg = t * (h[:, None, None] / K)
    P = np.concatenate([np.zeros((n, 1, 3)), np.cumsum(seg, 1)], 1); P[..., :2] += root[:, None, :]
    T = np.concatenate([t[:, :1], unit(t[:, 1:] + t[:, :-1]), t[:, -1:]], 1)
    lift = 0.006 + 0.03 * ((rnd * 9.7) % 1.0)[:, None]
    P[..., 2] = np.where(P[..., 2] < lift, lift * np.clip(np.arange(K + 1)[None] / 1.0, 0, 1), P[..., 2])
    side = np.stack([d[:, 1], -d[:, 0], np.full(n, 0.12)], -1)[:, None, :]
    S = unit(side - (side * T).sum(-1, keepdims=True) * T)
    return P, T, S

def blades(G, root, az, h, w, lean, curl, r, dry, K=6, three=True, fold=0.28, twist=0.6, mat=BLADE, prof=None, **kw):
    n = len(h); P, T, S = line(root, az, h, lean, curl, K, rnd=r, **kw)
    s = np.arange(K + 1) / K; tw = ((r * 11.3) % 1.0 - 0.5)[:, None] * twist * 2 * (0.3 + s[None] * 1.4)
    Nn = np.cross(T, S); S2 = S * np.cos(tw)[..., None] + Nn * np.sin(tw)[..., None]; N2 = np.cross(T, S2)
    ww = (np.minimum(1, 0.55 + 1.6 * s) * np.clip(1 - s, 0, 1) ** 0.62 * 1.15 if prof is None else np.asarray(prof))[None] * w[:, None] * 0.5
    c = np.stack([np.broadcast_to(r[:, None], (n, K + 1)), np.broadcast_to(s, (n, K + 1)), np.broadcast_to(dry[:, None], (n, K + 1)), np.zeros((n, K + 1))], -1)
    k = 3 if three else 2; body = K if ww[0, -1] < 1e-6 else K + 1
    off = (-1, 0, 1) if three else (-1, 1)
    V = np.stack([P[:, :body] + S2[:, :body] * (o * ww[:, :body, None]) - N2[:, :body] * ((1 - abs(o)) * fold * 2 * ww[:, :body, None]) for o in off], 2)
    C = np.stack([np.concatenate([c[:, :body, :3], np.full((n, body, 1), o)], -1) for o in off], 2)
    per = body * k + (body == K); base = np.arange(n)[:, None] * per
    q = np.concatenate([np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j]) [None] for i in range(body - 1) for j in range(k - 1)])
    V = V.reshape(n, -1, 3); C = C.reshape(n, -1, 4); tr = None
    if body == K:
        V = np.concatenate([V, P[:, -1:]], 1); C = np.concatenate([C, c[:, -1:]], 1); b = (K - 1) * k
        tr = np.array([[b + j, b + j + 1, K * k] for j in range(k - 1)]); tr = (base[:, None] + tr[None]).reshape(-1, 3)
    G.add(V, C, (base[:, None] + q[None]).reshape(-1, 4), tr, mat); return P, T, S2

def tubes(G, P, T, S, rad, r, mat=STEM, sides=3, dry=0.0, taper=0.5):
    n, k = P.shape[:2]; N = np.cross(T, S); a = np.arange(sides) * 2 * np.pi / sides; s = np.arange(k) / (k - 1)
    R = (np.asarray(rad)[:, None] * (1 - (1 - taper) * s[None]))[..., None, None]
    V = P[:, :, None] + R * (S[:, :, None] * np.cos(a)[None, None, :, None] + N[:, :, None] * np.sin(a)[None, None, :, None])
    C = np.zeros((n, k, sides, 4)); C[..., 0] = r[:, None, None]; C[..., 1] = s[None, :, None]; C[..., 2] = np.broadcast_to(dry, (n,))[:, None, None]
    q = np.array([[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j] for i in range(k - 1) for j in range(sides)])
    G.add(V, C, (np.arange(n)[:, None, None] * k * sides + q[None]).reshape(-1, 4), None, mat)

def scales(G, pos, d, up, L, W, r, mat, sv=0.5, cup=0.25, dry=0.0):
    """Small pointed scales, petals and spikelets: 5 points each, folded along the middle. pos root, d direction, up the outer normal."""
    n = len(pos); d = unit(d); sd = unit(np.cross(d, up)); u = np.cross(sd, d); L = np.broadcast_to(L, (n,))[:, None]; W = np.broadcast_to(W, (n,))[:, None]
    V = np.stack([pos, pos + d * L * 0.55 + sd * W * 0.5 + u * W * cup, pos + d * L, pos + d * L * 0.55 - sd * W * 0.5 + u * W * cup, pos + d * L * 0.5], 1)
    C = np.zeros((n, 5, 4)); C[..., 0] = np.asarray(r)[:, None]; C[..., 1] = np.array([sv - .2, sv, sv + .2, sv, sv]); C[..., 2] = np.broadcast_to(dry, (n,))[:, None]; C[..., 3] = (0, 1, 0, -1, 0)
    t = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]); G.add(V, C, None, (np.arange(n)[:, None, None] * 5 + t[None]).reshape(-1, 3), mat)

def at(P, T, S, u):
    """Points and frames along lines at u (n, m) in 0..1."""
    K = P.shape[1] - 1; x = np.clip(u, 0, 1) * K; i = np.minimum(x.astype(int), K - 1); f = (x - i)[..., None]; a = np.arange(len(P))[:, None]
    return P[a, i] * (1 - f) + P[a, i + 1] * f, unit(T[a, i] * (1 - f) + T[a, i + 1] * f), unit(S[a, i] * (1 - f) + S[a, i + 1] * f)

def disc(rng, n, R): a = rng.uniform(0, 2 * np.pi, n); q = np.sqrt(rng.uniform(0, 1, n)) * R; return np.stack([q * np.cos(a), q * np.sin(a)], -1)

# ---------------------------------------------------------------- the shapes. Each takes a seed and the bend, and builds the same plant every time
def tuft(seed, kind, lod=0, **kw):
    g = np.random.default_rng(1000 * kind + seed); G = Geo()
    if kind == 0:   n, R, h, w, dryp = 34, 0.062, g.uniform(0.15, 0.31, 34), g.uniform(0.0014, 0.0026, 34), 0.10           # fine red fescue and bent
    elif kind == 1: n, R, h, w, dryp = 20, 0.060, g.uniform(0.17, 0.37, 20), g.uniform(0.0032, 0.0062, 20), 0.07          # broad: cocksfoot, rye, Yorkshire fog
    elif kind == 2: n, R, h, w, dryp = 18, 0.070, g.uniform(0.09, 0.27, 18), g.uniform(0.0016, 0.0036, 18), 0.85          # last year's straw among it
    elif kind == 3: n, R, h, w, dryp = 100, 0.060, g.uniform(0.24, 0.50, 100), g.uniform(0.0022, 0.0044, 100), 0.16       # tussock
    elif kind == 4: n, R, h, w, dryp = 26, 0.070, g.uniform(0.05, 0.14, 26), g.uniform(0.0016, 0.0036, 26), 0.35          # thin, short, grazed
    root = disc(g, n, R); out = np.arctan2(root[:, 0], root[:, 1]); az = out + g.normal(0, 1.1 if kind != 3 else 0.5, n)
    lean = np.abs(g.normal(0.10, 0.12, n)) + (0.10 if kind != 3 else 0.32 * np.hypot(*root.T) / R + 0.05); curl = np.abs(g.normal(0.55, 0.45, n)) * (1.5 if kind == 3 else 1.0) * np.clip(h / 0.25, 0.5, 1.4)
    if kind == 2: lean += g.uniform(0, 0.8, n)
    r = g.uniform(0, 1, n); dry = np.where(g.uniform(0, 1, n) < dryp, g.uniform(0.6, 1.0, n), g.uniform(0, 0.22, n) ** 1.0)
    blades(G, root, az, h, w, lean, curl, r, dry, K=(8, 8, 6, 7, 5)[kind], three=kind != 3, stiff=0.3 if kind != 1 else 0.36, **kw); return G.done()

def patch(seed, R, n, wide, K, **kw):
    """Distance version: a bigger piece of mixed sward with fewer, wider blades, in clumps of different height."""
    g = np.random.default_rng(77000 + seed); G = Geo(); m = 9; c = disc(g, m, R * .9); tall = g.uniform(.55, 1.45, m); j = g.integers(0, m, n); loose = g.uniform(0, 1, n) < .45
    root = np.where(loose[:, None], disc(g, n, R), c[j] + g.normal(0, .20 * R, (n, 2))); h = g.uniform(.20, .38, n) * np.where(loose, .85, tall[j]); w = g.uniform(.0022, .0052, n) * wide; o = root - c[j]; az = np.where(loose, g.uniform(0, 6.283, n), np.arctan2(o[:, 0], o[:, 1]) + g.normal(0, .5, n)); r = np.clip(np.where(loose, g.uniform(0, 1, n), .5 * g.uniform(0, 1, m)[j] + .5 * g.uniform(0, 1, n)), 0, 1)
    dry = np.where(g.uniform(0, 1, n) < .17, g.uniform(.55, 1.0, n), g.uniform(0, .25, n))
    blades(G, root, az, h, w, np.abs(g.normal(.18, .14, n)), np.abs(g.normal(.65, .45, n)), r, dry, K=K, three=False, stiff=.33, **kw); return G.done()

def heads(seed, lod=0, **kw):
    """Flowering grasses: 0 Yorkshire fog, 1 cocksfoot, 2 sweet vernal, 3 meadow grass (open panicle), 4 foxtail."""
    g = np.random.default_rng(5000 + seed); G = Geo(); sp = seed % 5; n = int(g.integers(3, 6)) if lod == 0 else 5
    root = disc(g, n, 0.07 if lod == 0 else 0.22); h = g.uniform(0.34, 0.60, n) * (0.85 if sp in (2, 4) else 1.0); az = g.uniform(0, 2 * np.pi, n); r = g.uniform(0, 1, n)
    P, T, S = line(root, az, h, np.abs(g.normal(0.05, 0.06, n)), np.abs(g.normal(0.22, 0.15, n)), 7, rnd=r, stiff=0.25, **kw)
    fat = 1.0 if lod == 0 else 2.0
    tubes(G, P, T, S, np.full(n, 0.00085 * fat), r, STEM, dry=0.35 + 0.3 * r, taper=0.55)
    m = {0: 70, 1: 60, 2: 46, 3: 64, 4: 64}[sp] if lod == 0 else 14
    a0 = {0: .80, 1: .78, 2: .87, 3: .70, 4: .85}[sp]; f = np.sort(g.uniform(0, 1, (n, m)), 1); u = a0 + (1 - a0) * f
    p, t, s = at(P, T, S, u); N = np.cross(t, s); ph = g.uniform(0, 2 * np.pi, (n, m)); o = s * np.cos(ph)[..., None] + N * np.sin(ph)[..., None]
    env = {0: .013 * np.sin(np.pi * np.clip(f * .9 + .08, 0, 1)) , 1: .012 * (np.sin(f * 9) > -.2) * (1.15 - f), 2: .0035 * np.sin(np.pi * np.clip(f, .1, .95)), 3: .036 * (1.05 - f), 4: .0032 * np.ones_like(f)}[sp]
    rad = env * np.sqrt(g.uniform(0.05, 1, (n, m))); pos = p + o * rad[..., None] + t * (rad * .5)[..., None]
    L = {0: .0052, 1: .0070, 2: .0068, 3: .0042, 4: .0055}[sp]; d = t * 1.0 + o * {0: .5, 1: .75, 2: .3, 3: .8, 4: .45}[sp]
    k = 1.0 if lod == 0 else 2.6
    scales(G, pos.reshape(-1, 3), d.reshape(-1, 3), o.reshape(-1, 3), L * k * g.uniform(.8, 1.2, n * m), L * .42 * k * (1.2 if lod else 1), np.repeat(r, m) * .5 + .1 * sp, HEAD, sv=.2 + .15 * sp)
    if sp == 3 and lod == 0:                                                         # thin side branches of the open panicle
        b = np.stack([p, p + (pos - p) * .5 + t * -.002, pos], 2).reshape(-1, 3, 3)[::2]; tb = np.repeat(unit(b[:, 2:] - b[:, :1]), 3, 1); sb = unit(np.cross(tb, np.array([.3, .2, .9])))
        tubes(G, b, tb, sb, np.full(len(b), .00022), np.full(len(b), .5), STEM, dry=.6)
    w = g.uniform(.0025, .0045, n) * fat; blades(G, root + g.normal(0, .004, root.shape), az + 1.5, h * g.uniform(.4, .6, n), w, np.full(n, .15), np.full(n, .7), r, .15 * r, K=5, three=lod == 0, **kw)
    return G.done()

def _leaf(G, base, d, up, L, W, r, mat=LEAF, K=4, prof=None, droop=.5, dry=0.0):
    """Flat leaves: roots (n,3), directions d, normals up."""
    n = len(base); d = unit(d); s = np.arange(K + 1) / K; sd = unit(np.cross(d, up)); u = np.cross(sd, d); L = np.broadcast_to(L, (n,)); W = np.broadcast_to(W, (n,))
    pr = np.sin(np.pi * np.clip(s * .93 + .035, 0, 1)) ** .8 if prof is None else np.asarray(prof)
    mid = base[:, None] + d[:, None] * (s[None] * L[:, None])[..., None] - u[:, None] * (droop * s[None] ** 2 * L[:, None])[..., None]
    V = np.stack([mid + sd[:, None] * (o * .5 * pr[None] * W[:, None])[..., None] + u[:, None] * (abs(o) * .10 * W[:, None] * pr[None])[..., None] for o in (-1, 0, 1)], 2)
    C = np.zeros(V.shape[:3] + (4,)); C[..., 0] = np.asarray(r)[:, None, None]; C[..., 1] = s[None, :, None]; C[..., 2] = np.broadcast_to(dry, (n,))[:, None, None]; C[..., 3] = (-1, 0, 1)
    q = np.array([[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(K) for j in range(2)]); G.add(V, C, (np.arange(n)[:, None, None] * (K + 1) * 3 + q[None]).reshape(-1, 4), None, mat)

def herb(seed, bend=0.0, press=0.0, pdir=(0, -1)):
    """Low leaves: 0-2 clover, 3-4 ribwort plantain, 5-6 buttercup leaves, 7-9 dandelion rosettes, 10-11 daisies' and docks' small leaves."""
    g = np.random.default_rng(9000 + seed); G = Geo(); kw = dict(bend=bend * .7, press=press, pdir=pdir)
    if seed < 3:
        n = 16; root = disc(g, n, .10); r = g.uniform(0, 1, n); P, T, S = line(root, g.uniform(0, 6.28, n), g.uniform(.05, .15, n), np.full(n, .25), np.full(n, .3), 3, rnd=r, **kw); tubes(G, P, T, S, np.full(n, .0007), r, STEM)
        for k in range(3):
            a = k * 2.094 + r * 6; up = unit(T[:, -1] * .3 + np.array([0, .15, 1.0])); x = unit(np.cross(up, S[:, -1])); y = np.cross(up, x); d = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]
            tl = g.normal(0, .38, (n, 1)); d = d + up * tl; up = unit(up - d * tl + g.normal(0, .22, (n, 3))); _leaf(G, P[:, -1], d, up, .017 + .009 * r, .016 + .008 * r, r, K=4, prof=(.12, .7, 1, .95, .35), droop=.12)
    elif seed < 5:
        n = 9; a = np.arange(n) * 2.4 + g.uniform(0, .5, n); r = g.uniform(0, 1, n)
        blades(G, disc(g, n, .012), a, g.uniform(.10, .21, n), g.uniform(.012, .021, n), g.uniform(.35, .8, n), g.uniform(.3, .9, n), r, .1 * r, K=7, fold=.18, twist=.3, mat=LEAF, prof=(.22, .42, .8, 1, .98, .75, .4, 0), **kw)
        m = 3; r = g.uniform(0, 1, m); P, T, S = line(disc(g, m, .015), g.uniform(0, 6.28, m), g.uniform(.22, .40, m), np.full(m, .1), np.full(m, .25), 6, rnd=r, stiff=.3, **{**kw, "bend": bend}); tubes(G, P, T, S, np.full(m, .0010), r, STEM, taper=.8)
        k = 60; f = g.uniform(0, 1, (m, k)); p, t, s = at(P, T, S, .945 + .055 * f); q = g.uniform(0, 6.28, (m, k)); o = s * np.cos(q)[..., None] + np.cross(t, s) * np.sin(q)[..., None]; e = np.sin(np.pi * np.clip(f, .06, .94)) ** .5
        scales(G, (p + o * (.0028 * e)[..., None]).reshape(-1, 3), (t + o * .5).reshape(-1, 3), o.reshape(-1, 3), .0035, .0022, g.uniform(0, 1, m * k), DARK)
        k = 26; f = g.uniform(.15, .5, (m, k)); p, t, s = at(P, T, S, .945 + .055 * f); q = g.uniform(0, 6.28, (m, k)); o = s * np.cos(q)[..., None] + np.cross(t, s) * np.sin(q)[..., None]
        scales(G, (p + o * .003).reshape(-1, 3), (o + t * .1).reshape(-1, 3), t.reshape(-1, 3), .0055, .0009, g.uniform(0, 1, m * k), WHITE)
    elif seed < 7:
        n = 8; root = disc(g, n, .03); r = g.uniform(0, 1, n); P, T, S = line(root, g.uniform(0, 6.28, n), g.uniform(.07, .17, n), np.full(n, .35), np.full(n, .5), 3, rnd=r, **kw); tubes(G, P, T, S, np.full(n, .0010), r, STEM)
        for k in range(7):
            a = (k - 3) * .62; up = unit(T[:, -1] * .2 + np.array([0, .2, 1.0])); x = unit(T[:, -1] - (T[:, -1] * up).sum(-1, keepdims=True) * up); y = np.cross(up, x)
            _leaf(G, P[:, -1], x * np.cos(a) + y * np.sin(a), up, (.030 + .014 * r) * (1 - .08 * abs(k - 3)), .010 + .004 * r, r, K=4, prof=(.3, .6, 1, .6, .05), droop=.3)
    elif seed < 10:
        n = 11; a = np.arange(n) * 2.4 + g.uniform(0, .5, n); r = g.uniform(0, 1, n); K = 13
        pr = np.array([.16, .22, .55, .24, .70, .30, .82, .36, .92, .45, 1.0, .8, .45, 0])
        blades(G, disc(g, n, .010), a, g.uniform(.10, .22, n), g.uniform(.026, .042, n), g.uniform(.7, 1.15, n), g.uniform(.1, .6, n), r, .15 * r, K=K, fold=.12, twist=.35, mat=LEAF, prof=pr, **kw)
    else:
        n = 14; root = disc(g, n, .05); r = g.uniform(0, 1, n); blades(G, root, g.uniform(0, 6.28, n), g.uniform(.03, .09, n), g.uniform(.008, .016, n), g.uniform(.5, 1.1, n), g.uniform(.2, .6, n), r, .1 * r, K=5, fold=.15, twist=.2, mat=LEAF, prof=(.25, .4, .8, 1, .7, 0), **kw)
    return G.done()

def flower(seed, lod=0, bend=0.0, press=0.0, pdir=(0, -1)):
    """0-4 buttercups, 5-7 red clover, 8-9 white clover, 10-11 sorrel."""
    g = np.random.default_rng(12000 + seed); G = Geo(); kw = dict(bend=bend, press=press, pdir=pdir); fat = 1 if lod == 0 else 1.8
    if seed < 5:
        n = 3 if seed < 3 else 2; r = g.uniform(0, 1, n); P, T, S = line(disc(g, n, .05), g.uniform(0, 6.28, n), g.uniform(.24, .43, n), np.full(n, .12), g.uniform(.1, .5, n), 6, rnd=r, stiff=.3, **kw); tubes(G, P, T, S, np.full(n, .0009 * fat), r, STEM, taper=.7)
        c = P[:, -1]; ax = unit(T[:, -1] + np.array([0, .35, .2])); x = unit(np.cross(ax, np.array([.31, .2, .1]))); y = np.cross(ax, x); R = g.uniform(.0105, .0135, n) * (1.0 if lod == 0 else 1.15)
        for k in range(5):
            a = k * 1.2566 + r * 3; d = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]; cup = .35 + .5 * r[:, None]
            _leaf(G, c + d * .0012, d + ax * cup, unit(ax - d * cup), R, R * 1.12, r, YELLOW, K=4 if lod == 0 else 2, prof=(.25, .75, 1, .95, .45) if lod == 0 else (.3, 1, .5), droop=-.12)
        if lod == 0:
            k = 24; q = g.uniform(0, 6.28, (n, k)); e = np.sqrt(g.uniform(0, 1, (n, k))); d = x[:, None] * (np.cos(q) * e)[..., None] + y[:, None] * (np.sin(q) * e)[..., None] + ax[:, None] * .9
            scales(G, (c[:, None] + d * .001).reshape(-1, 3), d.reshape(-1, 3), np.repeat(x, k, 0), .0042, .0011, np.full(n * k, .15), YELLOW, sv=.1)
    elif seed < 10:
        red = seed < 8; n = 2 if red else 3; r = g.uniform(0, 1, n); P, T, S = line(disc(g, n, .05), g.uniform(0, 6.28, n), g.uniform(.16, .32, n) if red else g.uniform(.09, .2, n), np.full(n, .15), np.full(n, .3), 5, rnd=r, stiff=.35, **kw); tubes(G, P, T, S, np.full(n, .0011 * fat), r, STEM, taper=.9)
        k = 90 if lod == 0 else 26; i = np.arange(k); z = 1 - 1.75 * (i + .5) / k; a = i * 2.39996; o = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
        ax, x = T[:, -1], S[:, -1]; y = np.cross(ax, x); d = x[:, None] * o[None, :, :1] + y[:, None] * o[None, :, 1:2] + ax[:, None] * o[None, :, 2:]; R = .011 if red else .0085
        up = unit(ax[:, None] * 1.2 + d); scales(G, (P[:, -1][:, None] + ax[:, None] * R * .7 + d * R * .35).reshape(-1, 3), (d + ax[:, None] * .5).reshape(-1, 3), up.reshape(-1, 3), R * .95, .0030 * (1 if lod == 0 else 2), np.tile(i / k, n), PINK if red else WHITE, sv=.5)
        if red and lod == 0:
            p = P[:, 3]; 
            for k in range(3): _leaf(G, p, S[:, 3] * np.cos(k * 2.09) + np.cross(T[:, 3], S[:, 3]) * np.sin(k * 2.09) + T[:, 3] * .4, T[:, 3], .022, .012, r, K=4, droop=.3)
    else:
        n = 2; r = g.uniform(0, 1, n); P, T, S = line(disc(g, n, .04), g.uniform(0, 6.28, n), g.uniform(.33, .56, n), np.full(n, .06), np.full(n, .2), 7, rnd=r, stiff=.25, **kw); tubes(G, P, T, S, np.full(n, .0011 * fat), r, RED, taper=.5)
        k = 130 if lod == 0 else 30; f = g.uniform(0, 1, (n, k)); p, t, s = at(P, T, S, .55 + .45 * f); q = np.round(g.uniform(0, 5, (n, k))) * 1.3 + f * 9; o = s * np.cos(q)[..., None] + np.cross(t, s) * np.sin(q)[..., None]; e = .022 * (1.05 - f) * g.uniform(.1, 1, (n, k))
        scales(G, (p + (o * .6 + t * .9) * e[..., None]).reshape(-1, 3), (o + t * g.uniform(-.6, .6, (n, k))[..., None]).reshape(-1, 3), t.reshape(-1, 3), .0036 * (1 if lod == 0 else 2.2), .0030 * (1 if lod == 0 else 2.2), g.uniform(0, 1, n * k), RED)
    return G.done()

def clockstem(seed, bend=0.0, press=0.0, pdir=(0, -1), n=1, R=0.0, tip=None):
    """Hollow dandelion stems with the bare white button and the turned-down green bracts. The seed ball is a separate shape that sits at the tip; tip, if a list, receives (P, T)."""
    g = np.random.default_rng(15000 + seed); G = Geo(); r = g.uniform(0, 1, n); root = disc(g, n, R) if R else np.zeros((1, 2)); h = g.uniform(.20, .40, n)
    P, T, S = line(root, g.uniform(0, 6.28, n), h, np.abs(g.normal(.05, .06, n)), np.abs(g.normal(.10, .16, n)), 7, rnd=r, stiff=.34, bend=bend, press=press, pdir=pdir)
    tubes(G, P, T, S, g.uniform(.0014, .0021, n), r, STEM, sides=5 if n == 1 else 3, dry=.25 * r, taper=.72)
    c, t, s = P[:, -1], T[:, -1], S[:, -1]; y = np.cross(t, s)
    if tip is not None: tip.append((c, t, s))
    k = 9 if n == 1 else 5; a = np.arange(k) * 2 * np.pi / k; d = s[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]
    scales(G, (c[:, None] + d * .0022).reshape(-1, 3), (d * .55 - t[:, None]).reshape(-1, 3), d.reshape(-1, 3), .0125, .0028, np.repeat(r, k), LEAF, sv=.6)
    m = 6; u = np.linspace(0, 1, 4); ring = np.arange(m) * 2 * np.pi / m                                                  # the button
    V = c[:, None, None] + (s[:, None, None] * np.cos(ring)[None, None, :, None] + y[:, None, None] * np.sin(ring)[None, None, :, None]) * (.0042 * np.cos(u * 1.45))[None, :, None, None] + t[:, None, None] * (.0036 * np.sin(u * 1.45))[None, :, None, None]
    C = np.zeros((n, 4, m, 4)); C[..., 0] = .2; C[..., 1] = .5; q = np.array([[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(3) for j in range(m)])
    G.add(V, C, (np.arange(n)[:, None, None] * 4 * m + q[None]).reshape(-1, 4), None, WHITE); return G.done()

# hairs: a list of curves: P (points, 3), R (radius per point), N (points of every curve), W (points: 1 = white hair, 0 = brown seed)
def seed_curves(g, d, x, base, hairs, hr, pts=3, stalk=True, spread=(56, 80), L=.0082):
    """Seeds pointing along d (n,3). base = distance of the brown seed from the origin. A seed is 14 mm long under its parachute."""
    n = len(d); y = np.cross(d, x); out = []
    if stalk:
        q = np.array([0, .0012, .0032, .0040, .0145]); rr = np.array([.00012, .00048, .00042, .00007, .00006]) * (1 if hr < .0001 else 1.6)
        out.append((base[:, None, None] * d[:, None] + q[None, :, None] * d[:, None], np.broadcast_to(rr, (n, 5)), np.broadcast_to((0, 0, 0, .6, 1.0), (n, 5))))
    top = d * (base + .0145)[:, None]; a = (np.arange(hairs)[None] + g.uniform(-.3, .3, (n, hairs))) * 2 * np.pi / hairs + g.uniform(0, 6.28, (n, 1)); al = np.radians(g.uniform(*spread, (n, hairs))); l = L * g.uniform(.86, 1.08, (n, hairs))
    o = x[:, None] * np.cos(a)[..., None] + y[:, None] * np.sin(a)[..., None]; s = np.linspace(0, 1, pts); up = np.cos(al)[..., None, None] * s[None, None, :, None] + (.16 * s ** 2)[None, None, :, None]
    H = top[:, None, None] + l[..., None, None] * (o[:, :, None] * (np.sin(al)[..., None, None] * s[None, None, :, None]) + d[:, None, None] * up)
    out.append((H.reshape(n * hairs, pts, 3), np.broadcast_to(hr * np.linspace(1.15, .7, pts), (n * hairs, pts)), np.ones((n * hairs, pts))))
    return out
def pack(L): return dict(P=np.concatenate([a.reshape(-1, 3) for a, b, c in L]).astype(np.float32), R=np.concatenate([np.ravel(b) for a, b, c in L]).astype(np.float32), W=np.concatenate([np.ravel(c) for a, b, c in L]).astype(np.float32), N=np.concatenate([np.full(a.shape[0], a.shape[1]) for a, b, c in L]).astype(np.int32))
CLOCK_LOD = ((165, 30, .000042, 3), (90, 14, .00012, 2), (46, 8, .00036, 2), (30, 7, .00064, 2))       # seeds, hairs each, hair radius, points: the same white area in all three
def clock(seed, lod=0, keep=1.0, gap=None):
    """A seed ball about 45 mm across, centred on the button at the origin, up = +Z."""
    g = np.random.default_rng(17000 + seed); n, hairs, hr, pts = CLOCK_LOD[lod]; i = np.arange(n); z = 1 - 1.80 * (i + .5) / n; a = i * 2.39996 + seed; q = np.sqrt(1 - z * z); d = unit(np.stack([q * np.cos(a), q * np.sin(a), z], -1) + g.normal(0, .035, (n, 3)))
    k = (g.uniform(0, 1, n) < keep) if gap is None else ((d @ unit(np.array(gap))) < 1 - 2 * (1 - keep) + g.normal(0, .12, n)); d = d[k]; x = unit(np.cross(d, unit(g.normal(0, 1, d.shape)))); c = pack(seed_curves(g, d, x, np.full(len(d), .0030) + g.normal(0, .0004, len(d)), hairs, hr, pts, stalk=lod < 2))
    c["P"][:, 2] += .0015; return c
def flying_seed(seed, lod=0):
    """One seed. Origin at the middle of the parachute, which is up (+Z); the brown seed hangs below."""
    g = np.random.default_rng(19000 + seed); hairs, hr, pts = ((84, .000028, 4), (24, .000105, 3), (11, .00024, 2))[lod]; d = np.array([[0, 0, 1.0]]); c = pack(seed_curves(g, d, np.array([[1.0, 0, 0]]), np.zeros(1), hairs, hr, pts, stalk=lod < 2, spread=(38, 95), L=.0088)); c["P"][:, 2] -= .0165; return c

if __name__ == "__main__":
    import time; t = time.time()
    for nm, f in (("tuft", lambda s: tuft(s % 6, s % 5, bend=.4)), ("heads", lambda s: heads(s, bend=.3)), ("herb", lambda s: herb(s, press=.5)), ("flower", lambda s: flower(s, bend=.3))):
        for s in range(12 if nm != "tuft" else 5):
            g = f(s); print(nm, s, len(g["V"]), len(g["Q"]), len(g["T"]), "bad" if not np.isfinite(g["V"]).all() else "", g["V"].min(0).round(2), g["V"].max(0).round(2))
    print(time.time() - t)
