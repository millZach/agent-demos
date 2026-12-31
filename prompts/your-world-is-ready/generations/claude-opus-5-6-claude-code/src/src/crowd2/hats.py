"""Hats of the crowd: hats.piece(p) -> list of pieces (INTERFACE.md), weight 1 on Head, tint "hat".
Knitted ones are a small net of yarn that is dropped on the real head (heads.load) and settles there: its slack falls to one side, another one for every seed.
Lengths in mm of the head (0 = middle between the eyes, y ahead, z up), edges from hair2.HATS. numpy only; the settled net is kept in cache/crowd2/hat_*.npz."""
import hashlib
import math
import os
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

DIR = "/root/worlds/cache/crowd2"
C0 = np.array([0., -68., 20.])
VERSION = 10


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(r, n, flip=False):
    """r rows of n points, closed around; rows go from the edge to the crown, points from the front over HIS left (+x is right: az grows to +x)"""
    i, j = np.meshgrid(np.arange(r - 1), np.arange(n), indexing="ij")
    a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
    Q = np.stack([a, d, c, b], -1).reshape(-1, 4)
    return Q[:, ::-1] if flip else Q


def join(*L):
    V, Q, C, U, n = [], [], [], [], 0
    for v, q, c, u in L:
        V.append(v); Q.append(np.asarray(q) + n); U.append(u)
        C.append(np.broadcast_to(np.asarray(c, float), (len(v), 4)) if np.ndim(c) < 2 else c)
        n += len(v)
    return np.concatenate(V), np.concatenate(Q), np.concatenate(C), np.concatenate(U)


def wave(rng, n, k, dims=()):
    """smooth random line around the head, about 1 high, k waves at most"""
    a = np.arange(n) / n * 2 * np.pi
    return sum(rng.normal(0, 1 / (1 + .5 * m)) * np.cos(m * a + rng.uniform(0, 6.3)) for m in range(1, k + 1)) / 1.2


class Skull:
    """radius of head with ears in every direction from its middle, a little tightened (cloth goes straight over hollows)"""
    A, E, E0 = 96, 52, -63.

    def __init__(s, p):
        from crowd2 import heads
        d, _ = heads.load(p)
        V = d["v"].astype("f4")
        X = V[V[:, 2] > -75] - C0.astype("f4")
        r = np.linalg.norm(X, axis=1)
        U = X / r[:, None]
        az, el = np.meshgrid(np.arange(s.A) / s.A * 2 * np.pi, np.radians(s.E0 + 3 * np.arange(s.E)), indexing="ij")
        D = np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1).reshape(-1, 3).astype("f4")
        R = np.empty(len(D), "f4")
        for i in range(0, len(D), 416):
            c = D[i:i + 416] @ U.T
            R[i:i + 416] = np.where(c > math.cos(math.radians(3.4)), r[None] * c, 0).max(1)
        R = R.reshape(s.A, s.E)
        for _ in range(3):                                                  # straight over hollows
            R = np.maximum(R, .5 * (np.roll(R, 2, 0) + np.roll(R, -2, 0)) - .3)
        s.R = R.astype(float)

    def hair(s, p, hat, most=11.):
        """lifts the head to the height at which the hair really lies under this hat"""
        try:
            from crowd2 import hair2, heads
            d = hair2.grow(dict(p, cloth=False), hat, 1)
        except Exception as e:
            print("hat without hair:", type(e).__name__, e)
            s.bald = True
            return s
        o, k = heads.place(p, heads.measures(p["head"]))
        X = ((d["P"][d["part"] == 0].astype(float) - o) / k).reshape(-1, 3)
        q, r, R = s.at(X)
        az = np.arctan2(q[:, 0], q[:, 1])
        m = (X[:, 2] > edge(hat, az, hair2.HATS) + 4) & (r > R)
        i = ((az[m] / (2 * np.pi) % 1) * 24).astype(int) % 24
        j = np.clip(((np.degrees(np.arcsin(q[m, 2] / r[m])) - s.E0) / 156 * 13).astype(int), 0, 12)
        h = np.minimum((r - R)[m], most + 3)
        G = np.zeros((24, 13))
        for b in np.unique(i * 13 + j):
            G[b // 13, b % 13] = np.quantile(h[i * 13 + j == b], .93)
        G = np.maximum(G, .5 * (np.roll(G, 1, 0) + np.roll(G, -1, 0)))
        G = (np.roll(G, 1, 0) + 2 * G + np.roll(G, -1, 0)) / 4
        a, e = np.arange(s.A) / s.A * 24 - .5, (3 * np.arange(s.E)) / 12 - .5
        i, f = np.floor(a).astype(int), (a % 1)[:, None]
        T = G[i % 24] * (1 - f) + G[(i + 1) % 24] * f
        s.R = s.R + np.minimum(most, np.stack([np.interp(e, np.arange(13), t) for t in T]))
        return s

    def at(s, X):
        d = X - C0
        r = np.linalg.norm(d, axis=-1) + 1e-9
        a = (np.arctan2(d[..., 0], d[..., 1]) / (2 * np.pi) % 1) * s.A
        e = np.clip((np.degrees(np.arcsin(np.clip(d[..., 2] / r, -1, 1))) - s.E0) / 3, 0, s.E - 1.001)
        i, j = a.astype(int) % s.A, e.astype(int)
        f, g, k = a - np.floor(a), e - j, (i + 1) % s.A
        return d, r, (s.R[i, j] * (1 - f) + s.R[k, j] * f) * (1 - g) + (s.R[i, j + 1] * (1 - f) + s.R[k, j + 1] * f) * g

    def push(s, X, gap):
        d, r, R = s.at(X)
        k = np.maximum(1, (R + gap) / r)
        return C0 + d * k[..., None], k > 1

    def on(s, az, z, gap):
        """point on the head at this angle and height"""
        P = np.stack([np.sin(az) * 90, np.cos(az) * 90, np.broadcast_to(z, az.shape) - C0[2]], -1) + C0
        for _ in range(12):
            d, r, R = s.at(P)
            h = np.sqrt(np.maximum((R + gap) ** 2 - d[..., 2] ** 2, 1.))
            q = np.linalg.norm(d[..., :2], axis=-1)
            P = P.copy()
            P[..., :2] = C0[:2] + d[..., :2] * (h / q)[..., None]
        return P


def edge(hat, az, HATS):
    f, e, b = HATS[hat]
    return np.interp(np.degrees(np.abs((az + np.pi) % (2 * np.pi) - np.pi)), [0, 35, 88, 130, 180], [f, f - 3, e, .45 * e + .55 * b, b])


def settle(S, rim, L, c0, dec, lean, back, rng, gap=5.0, stiff=1.0, top=0., n=64, ds=6.4, steps=900, tip=20., grip=.85, cuff=60., thick=7.):
    """knitted tube of length L, closed at the top, on the head. lean, back: where the slack falls. -> (rows, n, 3)"""
    r = int(round(L / ds)) + 1
    s = np.linspace(0, L, r)
    cen = rim.mean(0)
    f, b = rim[0], rim[n // 2]
    ax = np.array([0, -(f[2] - b[2]), f[1] - b[1]])
    ax = ax / np.linalg.norm(ax) * (1, .35, 1) + (lean * .15, -back * .3, 0)
    ax /= np.linalg.norm(ax)
    k = np.sqrt(np.clip(1 - ((s - (L - dec)) / dec).clip(0) ** 2, .003, 1))                     # closes round
    X = cen + (rim - cen)[None] * (k * (1 + .02 * np.sin(np.pi * s / L)))[:, None, None] + ax * (s * .93)[:, None, None]
    X += rng.normal(0, .5, X.shape) * (s > 20)[:, None, None]
    q = np.clip((s - (L - dec)) / dec, 0, 1)
    c = (c0 * (1 - q ** 1.5) + tip * q ** 1.5) / n                                        # yarn per point around
    lu = c[:, None] * (1 + .05 * wave(rng, n, 5))[None]
    lv = (L / (r - 1)) * (1 + .05 * wave(rng, n, 3))[None] * np.ones((r - 1, 1))
    I = np.arange(r * n).reshape(r, n)
    G = []

    def add(a, b_, l, k_, push=1.0):
        G.append((a.ravel(), b_.ravel(), np.broadcast_to(l, a.shape).ravel().astype(float), 1 / k_, push))
    ro = lambda m: np.roll(I, -m, 1)
    for t in (0, 1):
        add(I[:-3, t::2], ro(1)[:-3, t::2], lu[:-3, t::2], 5e4 * stiff, .25)
        add(I[-3:, t::2], ro(1)[-3:, t::2], lu[-3:, t::2], 2e6)
        add(I[t:-1:2], I[t + 1::2], lv[t::2], 4e5)
        for a, b_ in ((I[:-1], ro(1)[1:]), (ro(1)[:-1], I[1:])):
            add(a[t::2], b_[t::2], np.hypot(np.minimum(lu[:-1], lu[1:]) * 1.10, lv)[t::2], 3e4)
        m = [j for j in range(n) if j % 4 in (2 * t, 2 * t + 1)]
        add(I[:, m], ro(2)[:, m], 2 * lu[:, m] * .98, 9e4 * stiff, 2.)
        m = [j for j in range(r - 2) if j % 4 in (2 * t, 2 * t + 1)]
        add(I[m], I[2:][m], 2 * lv[0][None] * np.ones((len(m), 1)) * .985, 1.2e5 * stiff, 2.)
    X = X.reshape(-1, 3)
    w = np.ones(len(X))
    w[:2 * n] = 0
    X[n:2 * n] = S.push(rim + ax * ds, gap)[0]
    if top:
        w[-2 * n:] = 1 / top
    ic = int(np.argmin(np.abs(s - cuff)))
    free = np.repeat(np.clip((s - cuff - 4) / 10, 0, 1), n)
    g = 9810 * np.array([lean, -back, -1.0]) / math.sqrt(1 + lean ** 2 + back ** 2)
    v = np.zeros_like(X)
    dt = 1 / 420
    for it in range(steps):
        O = X.copy()
        v *= .985 if it < steps * .8 else .93
        X = X + (v + g * dt) * dt * (w > 0)[:, None]
        for a, b_, l, al, push in G:
            d = X[b_] - X[a]
            h = np.sqrt((d * d).sum(1)) + 1e-9
            e = h - l
            e = np.where(e < 0, e * min(push, 1), e * (1 if push <= 1 else 0))                # push < 1: gives way when pressed; 2: resists folding only
            wa, wb = w[a], w[b_]
            t = e / ((wa + wb) + al / dt ** 2 + 1e-12) / h
            X[a] += d * (t * wa)[:, None]
            X[b_] -= d * (t * wb)[:, None]
        zc = X[ic * n:(ic + 1) * n, 2]                                       # the slack lies over the folded edge, not in it
        az = (np.arctan2(X[:, 0] - C0[0], X[:, 1] - C0[1]) / (2 * np.pi) % 1 * n).astype(int) % n
        Y, hit = S.push(X, gap + free * (thick + 1.5) * np.clip(.5 - (X[:, 2] - zc[az]) / 10, 0, 1))
        hit &= w > 0
        X = np.where((w > 0)[:, None], Y, X)
        X[hit] = O[hit] + (X[hit] - O[hit]) * (1 - grip)                                        # wool on hair holds
        v = (X - O) / dt
        sp = np.linalg.norm(v, axis=1)
        v *= np.minimum(1, 1500 / (sp + 1e-9))[:, None]
    X = X.reshape(r, n, 3)
    for _ in range(2):
        Y = X.copy()
        Y[1:-1] = .5 * X[1:-1] + .125 * (X[2:] + X[:-2] + np.roll(X, 1, 1)[1:-1] + np.roll(X, -1, 1)[1:-1])
        X = Y
    az = (np.arctan2(X[..., 0] - C0[0], X[..., 1] - C0[1]) / (2 * np.pi) % 1 * n).astype(int) % n
    over = free.reshape(r, n) * (thick + 1.5) * np.clip(.5 - (X[..., 2] - X[ic, :, 2][az]) / 10, 0, 1)
    return S.push(X.reshape(-1, 3), gap * .9 + over.ravel())[0].reshape(r, n, 3), s


def normal(X):
    du = np.roll(X, -1, 1) - np.roll(X, 1, 1)
    dv = np.gradient(X, axis=0)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    return N * np.sign(((X - C0) * N).sum(2).mean())


def along(X, s, q):
    """the net at lengths q (one value per point around)"""
    n = X.shape[1]
    q = np.broadcast_to(np.asarray(q, float), (n,))
    i = np.clip(np.searchsorted(s, q) - 1, 0, len(s) - 2)
    f = ((q - s[i]) / (s[i + 1] - s[i]))[:, None]
    j = np.arange(n)
    return X[i, j] * (1 - f) + X[i + 1, j] * f


def ribs(n, k):
    """number of the rib, there and back again: no seam"""
    j = np.arange(n)
    return np.minimum(j, n - j) / n * k


STYLE = {"beanie": dict(L=(170, 186), c0=468, dec=74, cuff=(56, 66), lean=(.2, .5), back=(.05, .3), ribs=48, thick=7.0),
         "beanie 2": dict(L=(158, 166), c0=455, dec=70, cuff=(40, 48), lean=(.05, .25), back=(.0, .15), ribs=64, thick=6.0),
         "beanie 3": dict(L=(202, 214), c0=500, dec=86, cuff=(24, 30), lean=(.2, .5), back=(.4, .7), ribs=40, thick=6.5),
         "bobble hat": dict(L=(176, 188), c0=470, dec=66, cuff=(58, 66), lean=(.15, .4), back=(.1, .35), ribs=36, thick=8.0, bobble=True)}
YARN = {102: (.300, .165, .034), 118: (.036, .038, .043), 123: (.022, .046, .034), 130: (.100, .017, .020), 110: (.020, .032, .064), 132: (.150, .152, .158), 117: (.36, .31, .235), 105: (.210, .026, .026), 112: (.030, .085, .190),
        106: (.052, .045, .038), 108: (.020, .030, .055), 120: (.060, .058, .050), 136: (.105, .080, .048)}
SPARE = [(.036, .038, .043), (.25, .165, .042), (.10, .017, .020), (.02, .032, .064), (.30, .265, .20), (.022, .046, .034), (.15, .152, .158), (.17, .062, .022)]


def yarn(p):
    c = p.get("hatc") or (p.get("cols") or {}).get("hat") or YARN.get(int(p["seed"])) or SPARE[int(p["seed"]) % len(SPARE)]
    return np.array(c, float)


def knitted(p, hat):
    o, sd = STYLE[hat], int(p["seed"])
    rng = np.random.default_rng(sd * 7 + 1)
    pick = lambda q: rng.uniform(*q)
    L, cuff, lean, back = pick(o["L"]), pick(o["cuff"]), pick(o["lean"]) * rng.choice((-1, 1)), pick(o["back"])
    n = 64
    f = f"{DIR}/hat_{p['head']}_{hashlib.md5(repr([VERSION, hat, p['head'], p.get('face'), sd, L, cuff, lean, back, o]).encode()).hexdigest()[:10]}.npz"
    if os.path.exists(f):
        d = np.load(f)
        X, s = d["X"].astype(float), d["s"]
    else:
        from crowd2.hair2 import HATS
        S = Skull(p).hair(p, hat)
        az = np.arange(n) / n * 2 * np.pi
        z = edge(hat, az, HATS) + rng.uniform(-3, 3) * np.sin(az) + 1.2 * wave(rng, n, 4)          # nobody wears it quite straight
        X, s = settle(S, S.on(az, z, 4.5), L, o["c0"], o["dec"], lean, back, rng, top=3. if o.get("bobble") else 0, cuff=cuff, thick=o["thick"])
        if not getattr(S, "bald", False):                                    # Blender cannot grow hair: do not keep that one
            t = f"{DIR}/tmp_hat_{os.getpid()}.npz"
            np.savez(t, X=X.astype("f4"), s=s)
            os.replace(t, f)
    N = normal(X)
    c = yarn(p)
    u = ribs(n, o["ribs"])
    rng = np.random.default_rng(sd + 5)
    # crown: from inside the cuff to the tip, closed with a small lid
    i0 = max(0, int(np.searchsorted(s, cuff - 12)) - 1)
    A = X[i0:]
    r = len(A)
    V = np.concatenate([A.reshape(-1, 3), A[-1].mean(0)[None] - N[-1].mean(0)[None] * 2.0])
    last = (r - 1) * n + np.arange(n)
    Q = np.concatenate([grid(r, n), np.stack([last, np.full(n, r * n), np.roll(last, -1), np.roll(last, -1)], 1)])
    U = np.c_[np.r_[np.tile(u, r), 0], np.r_[np.repeat(s[i0:], n), s[-1]]]
    sh = np.clip(1.0 - .35 * (1 - ss(cuff - 2, cuff + 9, U[:, 1])), 0, 1)                         # darker where it goes into the cuff
    col = np.c_[c[None] * sh[:, None], np.full(len(V), .85)]
    if hat == "bobble hat" and sd % 2 == 0:                                                         # two light stripes
        m = (np.abs(U[:, 1] - cuff - 22) < 5) | (np.abs(U[:, 1] - cuff - 42) < 5)
        col[m, :3] = np.array([.42, .40, .35]) * sh[m][:, None]
    parts = [(V, Q, col, U)]
    # the folded edge: a doubled strip outside, 6 to 8 mm thick, open at its upper lip
    th = o["thick"] + 1.1 * wave(rng, n, 5)
    h = cuff * (1 + .035 * wave(rng, n, 3))
    flare = 1.2 + 1.0 * wave(rng, n, 4)
    rows = [(0.0, -.10, .0), (-2.6, .35, .15), (-1.8, .80, .4), (2.5, 1.0, .75), (None, .97, .45), (None, 1.04, .75), (None, 1.05, .985), (None, .80, 1.0), (None, .15, .985)]
    P = []
    v = []
    for a, k, t in rows:
        q = np.full(n, a) if a is not None else h * t
        B, M = along(X, s, np.maximum(q, 0)), along(N, s, np.maximum(q, 0))
        if a is not None and a < 0:
            down = X[0] - X[1]
            B = B + down / np.linalg.norm(down, axis=1)[:, None] * -a
        P.append(B + M * (k * th + (flare * max(t - .6, 0) * 2.2 if a is None else 0))[:, None])
        v.append(q if a is None else np.full(n, a))
    P = np.array(P)
    U = np.c_[np.tile(u, len(P)), np.array(v).ravel()]
    col = np.c_[np.tile(c, (len(P) * n, 1)), np.ones(len(P) * n)]
    col[:n, :3] *= .35
    col[-n:, :3] *= .35
    parts.append((P.reshape(-1, 3), grid(len(P), n), col, U))
    out = [("hats_knit", "hat", *join(*parts))]
    if o.get("bobble"):
        out.append(("hats_pom", "hat", *pom(A[-3:].reshape(-1, 3).mean(0), N[-4:].reshape(-1, 3).mean(0), c, rng, two=sd % 2)))
    return out


def pom(at, up, c, rng, two=0, r=36., n=250):
    """bobble of cut yarn: a dark ball with many ends of yarn, pressed a little flat"""
    up = up / np.linalg.norm(up)
    m = at + up * r * .72
    th, ph = np.meshgrid(np.linspace(.05, np.pi - .05, 9), np.arange(14) / 14 * 2 * np.pi, indexing="ij")
    B = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), -np.cos(th)], -1).reshape(-1, 3) * r * .74
    c2 = np.array([.44, .41, .36]) if two else c
    P = [(B, grid(9, 14)[:, ::-1], (*(c2 * .45), 0), np.zeros((len(B), 2)))]
    i = np.arange(n) + .5
    t, a = np.arccos(1 - 2 * i / n), np.pi * (1 + 5 ** .5) * i
    D = np.stack([np.cos(a) * np.sin(t), np.sin(a) * np.sin(t), np.cos(t)], 1) + rng.normal(0, .10, (n, 3))
    D /= np.linalg.norm(D, axis=1)[:, None]
    E1 = np.cross(D, rng.normal(size=(n, 3)))
    E1 /= np.linalg.norm(E1, axis=1)[:, None]
    E2 = np.cross(D, E1)
    R = r * rng.uniform(.88, 1.09, n)
    a3 = np.arange(3) / 3 * 2 * np.pi
    ring = E1[:, None] * np.cos(a3)[None, :, None] + E2[:, None] * np.sin(a3)[None, :, None]
    V = np.concatenate([D[:, None] * (r * .62) + ring * 2.2, D[:, None] * (R - 3)[:, None, None] + ring * 4.6, (D * (R + 1.5)[:, None])[:, None]], 1).reshape(-1, 3)
    b = np.arange(n)[:, None] * 7
    Q = np.concatenate([b + np.array([[j, (j + 1) % 3, 3 + (j + 1) % 3, 3 + j]]) for j in range(3)] + [b + np.array([[3 + j, 3 + (j + 1) % 3, 6, 6]]) for j in range(3)])
    if np.cross(V[Q[0, 2]] - V[Q[0, 0]], V[Q[0, 3]] - V[Q[0, 1]]) @ (V[Q[0]].mean(0) - V[:3].mean(0) - D[0] * 3) < 0:                      # outwards; a triangle repeats its last number
        t = Q[:, 2] == Q[:, 3]
        Q = np.where(t[:, None], Q[:, [1, 0, 2, 3]], Q[:, ::-1])
    K = (c2 * rng.uniform(.72, 1.15, (n, 1)))[:, None] * np.array([.35] * 3 + [.95] * 3 + [1.1])[None, :, None]
    P.append((V, Q, np.c_[K.reshape(-1, 3), np.zeros(n * 7)], np.zeros((n * 7, 2))))
    V, Q, C, U = join(*P)
    V = V * (1, 1, .93)
    V[:, 2] -= .0022 * (V[:, 0] ** 2 + V[:, 1] ** 2) * (V[:, 2] < 0) * .5
    return V + m, Q, C, U


def crown(S, az, z0, h, n_r, top, taper, puff, gap=4.5):
    """a sewn or pressed crown: rings from the edge z0(az) up to height h over the middle of the head. top = share of the height at which it turns in, taper = how much narrower there, puff(az, t) = mm further out.
    -> (rows, n, 3): walls, then the turn, then in to the middle"""
    n = len(az)
    base = S.on(az, z0, gap)
    c = np.array([0., (base[0, 1] + base[n // 2, 1]) / 2, 0.])
    d = base - c
    T = np.r_[np.linspace(0, 1, n_r)]
    P = []
    for t in T:
        a = t * np.pi / 2                                                    # superellipse from the wall to the top
        e = 2 / 2.9
        rr, hh = np.cos(a) ** e * 1.0, np.sin(a) ** e
        k = rr * (1 - taper * hh)
        z = z0 + (h - z0) * hh
        X = np.c_[c[0] + d[:, 0] * k, c[1] + d[:, 1] * k, z]
        D = d / np.linalg.norm(d[:, :2], axis=1)[:, None]
        D[:, 2] = 0
        X += D * (puff(az, hh) * rr ** .5)[:, None]
        P.append(X)
    return np.array(P)


def cap(p, hat):
    """baseball cap: six pieces with seams, button, bent peak with rows of stitches; a small gap with a strap behind"""
    from crowd2.hair2 import HATS
    sd = int(p["seed"])
    rng = np.random.default_rng(sd + 3)
    c = yarn(p)
    pk = c * np.array([(1, 1, 1), (.55, .55, .6), (1.25, 1.2, 1.1)][sd % 3])
    S, n = Skull(p).hair(p, hat, 5.), 72
    az = np.arange(n) / n * 2 * np.pi
    ang = (az + np.pi) % (2 * np.pi) - np.pi
    z0 = edge(hat, az, HATS)
    seam = np.abs((az + np.pi / 6) % (np.pi / 3) - np.pi / 6) * n / (2 * np.pi)                    # points from the next seam
    w = wave(rng, n, 6)
    puff = lambda a, h: 7.5 * np.exp(-(ang / .75) ** 2) * ss(.05, .5, h) + 1.5 * np.sin(np.pi * np.clip(h, 0, 1)) - 1.3 * (seam < .5) * ss(.0, .1, h) + 1.3 * w * h * ss(.5, 1.6, np.abs(ang))
    h = 118 + 10.0 + rng.uniform(0, 5)
    X = crown(S, az, z0, h, 15, .8, .10, puff, 5.0)
    X = S.push(X.reshape(-1, 3), 4.0)[0].reshape(X.shape)
    X[-1] = X[-1].mean(0)
    # gap behind, over the strap
    back = np.abs(np.abs(ang) - np.pi) < .001 + np.arange(n) * 0
    V = X.reshape(-1, 3)
    r = len(X)
    hh = np.linspace(0, 1, r)
    col = np.tile(c, (len(V), 1)) * (1 - .36 * np.tile(seam < .5, r))[:, None]
    q = np.repeat(hh, n)
    col[q < .001] *= .45
    hole = (np.tile(np.abs(np.abs(ang) - np.pi), r) < .36) & (V[:, 2] < np.tile(z0, r) + 36) & (V[:, 2] > np.tile(z0, r) + 15)
    col[hole] = (.012, .010, .009)
    U = np.c_[np.tile(az * 80, r), V[:, 2]]
    inn = X[0] + (C0 - X[0]) * (4 / 90) * (1, 1, 0)
    V2 = np.concatenate([inn, X[0]])
    parts = [(V, grid(r, n), np.c_[col, np.zeros(len(V))], U), (V2, grid(2, n), (*(c * .4), 0), np.zeros((2 * n, 2)))]
    # button
    t = X[-1].mean(0)
    th, ph = np.meshgrid(np.linspace(np.pi / 2, .05, 4), np.arange(10) / 10 * 2 * np.pi, indexing="ij")
    B = t + np.stack([7 * np.sin(th) * np.cos(ph), 7 * np.sin(th) * np.sin(ph), 4.5 * np.cos(th) - .5], -1).reshape(-1, 3)
    parts.append((B, grid(4, 10)[:, ::-1] if normal_up(B, grid(4, 10)) < 0 else grid(4, 10), (*(c * .9), 0), np.zeros((40, 2))))
    # peak: from the front edge forward, bent down at the sides
    m, k = 25, 8
    A = np.radians(np.linspace(-66, 66, m))
    e = S.on(A, np.interp(np.abs(A), np.radians([0, 35, 66]), [HATS[hat][0] + 1, HATS[hat][0] - 1, HATS[hat][0] - 12]), 5.5)
    s = np.linspace(0, 1, k)
    x = np.sin(A) / np.sin(A[-1])
    long_ = 70 * np.sqrt(np.clip(1 - np.abs(x) ** 2.6, 0, 1)) + 1
    bend, tilt = rng.uniform(26, 38), rng.uniform(.16, .28)
    top, U = [], []
    for q in s:
        y = e[:, 1] + long_ * q
        X_ = e[:, 0] * (1 + .03 * q)
        top.append(np.c_[X_, y, e[:, 2] - tilt * long_ * q - bend * (x ** 2) * ss(0, .8, q) * .75 * np.minimum(1, long_ / 40) + 2.5 * np.sin(np.pi * q)])
        U.append(np.c_[x * 40, long_ * q])
    top = np.array(top)
    low = top - (0, 0, 3.4)
    V3 = np.concatenate([top.reshape(-1, 3), low.reshape(-1, 3)])
    I = np.arange(k * m).reshape(k, m)
    a = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    rim = np.r_[I[:, 0], I[-1, 1:], I[-2::-1, -1]]
    f = np.stack([rim[:-1], rim[:-1] + k * m, rim[1:] + k * m, rim[1:]], 1)[:, ::-1]
    a_ = a[:, ::-1] if normal_up(V3, a) < 0 else a
    st = 1 - .22 * (np.sin(np.concatenate([u[:, 1] for u in U]) * 2 * np.pi / 9.5) > .75)
    C3 = np.concatenate([pk * st[:, None], np.tile(pk * .55, (k * m, 1))])
    parts.append((V3, np.concatenate([a_, a_[:, ::-1] + k * m, f]), np.c_[C3, np.zeros(len(V3))], np.concatenate([np.concatenate(U)] * 2)))
    return [("hats_cloth", "hat", *join(*parts))]


def normal_up(V, Q):
    return np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])[:, 2].sum()


def felt(p, hat):
    """felt hat: crown with a crease and two dents, ribbon, brim up behind and down in front"""
    from crowd2.hair2 import HATS
    rng = np.random.default_rng(int(p["seed"]) + 9)
    c = yarn(p)
    S, n = Skull(p).hair(p, hat, 5.), 64
    az = np.arange(n) / n * 2 * np.pi
    ang = (az + np.pi) % (2 * np.pi) - np.pi
    z0 = edge(hat, az, HATS) + 1.
    H = HATS[hat][0] + 106
    pinch = lambda a, h: -11 * np.exp(-((np.abs(ang) - .62) / .30) ** 2) * ss(.45, .95, h) - 1.0 * np.sin(np.pi * h) + 1.2 * wave(np.random.default_rng(4), n, 4) * h
    X = crown(S, az, z0, H, 17, .8, .13, pinch, 5.5)
    x, y = X[..., 0], X[..., 1]
    ym = X[0, :, 1].mean()
    inner = ss(.80, 1.0, (X[..., 2] - z0) / (H - z0))
    X[..., 2] -= inner * (20 * np.exp(-(x / 24) ** 2) * ss(-105, -30, y - ym) + 4 * ss(20, 80, y - ym) - 5 * np.exp(-((np.abs(x) - 34) / 16) ** 2))          # crease along the middle
    X = S.push(X.reshape(-1, 3), 3.5)[0].reshape(X.shape)
    X[-1] = X[-1].mean(0)
    V, r = X.reshape(-1, 3), len(X)
    up = V[:, 2] - np.tile(z0, r)
    band = (up < 33) & (up >= 0)
    rib = np.array(p.get("ribbon", (.012, .011, .011)))
    col = np.where(band[:, None], rib, c)
    D = np.tile(X[0] - [0, ym, 0], (r, 1)); D[:, 2] = 0; D /= np.linalg.norm(D, axis=1)[:, None]
    V = V + D * (1.3 * band)[:, None]
    al = np.where(band, .0, 1.0)
    parts = [(V, grid(r, n), np.c_[col, al * 0], np.c_[np.tile(az * 80, r), up])]
    # brim
    wide = 54 + 3 * np.cos(2 * ang)
    k = 7
    s = np.linspace(0, 1, k)
    d = D[:n]
    rise = lambda q: -13 * q * np.exp(-(ang / .9) ** 2) + 15 * q ** 1.7 * np.exp(-((np.abs(ang) - np.pi) / 1.0) ** 2) + 9 * q ** 1.6 * np.exp(-((np.abs(ang) - 1.65) / .55) ** 2) + 1.6 * wave(np.random.default_rng(8), n, 4) * q
    top = np.array([X[0] + d * (wide * q - .5)[:, None] + np.c_[np.zeros((n, 2)), rise(q) + 1.] for q in s])
    low = top - (0, 0, 2.6)
    rim = np.array([top[-1] + d * 1.2 - (0, 0, 1.3)])
    B = np.concatenate([top, rim, low[::-1]])
    b = B.reshape(-1, 3)
    q = np.r_[s, 1, s[::-1]]
    C = np.repeat(np.where(np.arange(len(q)) > k, .60, 1.0) * (1 - .4 * (q < .08)), n)[:, None] * c
    edge_ = np.repeat((np.arange(len(q)) >= k - 1) & (np.arange(len(q)) <= k + 1), n)
    C[edge_] *= .62
    G = grid(len(B), n)
    G = G if normal_up(b, G[: (k - 1) * n]) > 0 else G[:, ::-1]
    parts.append((b, G, np.c_[C, np.zeros(len(b))], np.c_[np.tile(az * 80, len(B)), np.repeat(q * 54, n)]))
    # bow of the ribbon at his left side
    j = int(np.argmin(np.abs(ang + 1.45)))
    at, o = X[0, j], d[j]
    t = np.cross([0, 0, 1], o)
    L = []
    for a, b_, w in ((-15, 13, 3.6), (-4, 4, 5.4)):
        g = np.array([[a, 4], [b_, 4], [b_ - 2 * (w < 5), 30], [a + 2 * (w < 5), 30]], float)
        P = np.concatenate([at + t * g[:, :1] + np.array([0, 0, 1.]) * g[:, 1:] + o * w, at + t * g[:, :1] + np.array([0, 0, 1.]) * g[:, 1:]])
        P -= o * (g[:, 1:].repeat(2, 1).T.ravel()[:8, None] * .10)
        F = np.array([(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        nn = np.cross(P[F[0, 2]] - P[F[0, 0]], P[F[0, 3]] - P[F[0, 1]])
        L.append((P, F if nn @ o > 0 else F[:, ::-1], (*(rib * 1.3), 0), np.zeros((8, 2))))
    return [("hats_felt", "hat", *join(*parts, *L))]


KIND = {**{k: knitted for k in STYLE}, "cap": cap, "brimmed hat": felt}


def piece(p):
    """the hat of a person as pieces of INTERFACE.md ([] without a hat, and for a hood: that belongs to the jacket)"""
    hat = p.get("hat")
    if not hat or hat == "hood up":
        return []
    from crowd2 import heads
    from people.mocap import JN
    make = KIND.get(hat) or KIND["beanie 2"]
    o, k = heads.place(p, heads.measures(p["head"]))
    out = []
    for mat, tint, V, Q, C, U in make(p, hat if hat in KIND else "beanie 2"):
        W = np.zeros((len(V), len(JN)))
        W[:, JN.index("Head")] = 1
        out.append(dict(V=V * k + o, Q=np.asarray(Q), mat=mat, col=np.clip(C, 0, 1), uv=U, W=W, tint=tint, name=mat))
    return out


# ---------------------------------------------------------------- materials (only inside Blender)
def _knit():
    """uv: number of the rib, length along the knit in mm; alpha of col = how deep the ribs are"""
    from people.stuff import N
    g = N("hats_knit")
    c = g.attr("col").outputs
    q = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"]).outputs
    rest = g.attr("rest").outputs["Vector"]
    up = g.n("SeparateXYZ", None, Vector=g.n("NewGeometry").outputs["Normal"]).outputs[2]
    M = g.math
    cu = M("ADD", M("MULTIPLY", M("COSINE", M("MULTIPLY", q[0], 2 * math.pi)), .5), .5)                 # 1 on the rib, 0 in the groove
    rib = M("POWER", cu, .6)
    leg = M("ABSOLUTE", M("SINE", M("MULTIPLY", q[0], 2 * math.pi)))                                   # stitches as small v
    st = M("ADD", M("MULTIPLY", M("SINE", M("MULTIPLY", M("ADD", q[1], M("MULTIPLY", leg, 1.6)), 2 * math.pi / 5.2)), .5), .5)
    f, big = g.noise(rest, 900, 3, .65), g.noise(rest, 30, 3)
    deep = c["Alpha"]
    ht = M("ADD", M("ADD", M("MULTIPLY", M("MULTIPLY", rib, deep), 2.6), M("MULTIPLY", st, .35)), M("MULTIPLY", f, .8))
    k = M("MULTIPLY", M("ADD", .26, M("MULTIPLY", M("ADD", M("MULTIPLY", rib, deep), M("SUBTRACT", 1.0, deep)), .84)), M("ADD", .90, M("MULTIPLY", st, .14)))
    k = M("MULTIPLY", k, g.ramp(f, .25, .75, .74, 1.22))
    k = M("MULTIPLY", k, g.ramp(big, .3, .7, .88, 1.08))
    wet = M("MULTIPLY", g.ramp(up, .2, .9), g.ramp(g.noise(rest, 60, 4), .42, .62), clamp=True)
    col = g.mixc(1.0, c["Color"], g.n("CombineColor", None, Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")
    col = g.mixc(M("MULTIPLY", wet, .32), col, (0, 0, 0, 1))
    drop = M("MULTIPLY", g.ramp(g.noise(rest, 420, 1), .70, .74), g.ramp(up, .1, .7), clamp=True)              # fine drops of the rain sit on the wool
    b = g.n("Bump", None, Height=ht, Strength=.9, Distance=.0011)
    r = g.n("Mix", None, i0=drop, i2=M("SUBTRACT", .92, M("MULTIPLY", wet, .2)), i3=.25).outputs[0]
    p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=r, Normal=b.outputs[0], Specular_IOR_Level=.28, Sheen_Weight=M("MULTIPLY", M("ADD", M("MULTIPLY", rib, deep), M("SUBTRACT", 1.0, deep)), .22), Sheen_Roughness=.45, Sheen_Tint=(1, .97, .92, 1))
    return g.done(p.outputs[0])


def _pom():
    from people.stuff import N
    g = N("hats_pom")
    rest = g.attr("rest").outputs["Vector"]
    f = g.noise(rest, 700, 3)
    k = g.ramp(f, .3, .7, .7, 1.2)
    col = g.mixc(1.0, g.attr("col").outputs["Color"], g.n("CombineColor", None, Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")
    b = g.n("Bump", None, Height=f, Strength=.6, Distance=.0012)
    p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=.95, Normal=b.outputs[0], Specular_IOR_Level=.2, Sheen_Weight=.4, Sheen_Roughness=.5)
    return g.done(p.outputs[0])


def _woven(name, rough, sheen, grain, scale, twill=0.):
    """washed cotton of the cap, felt of the hat"""
    def make():
        from people.stuff import N
        g = N(name)
        rest = g.attr("rest").outputs["Vector"]
        up = g.n("SeparateXYZ", None, Vector=g.n("NewGeometry").outputs["Normal"]).outputs[2]
        M = g.math
        f, big = g.noise(rest, scale, 4, .6), g.noise(rest, 26, 4)
        k = M("MULTIPLY", g.ramp(f, .3, .7, 1 - grain, 1 + grain), g.ramp(big, .3, .7, .80, 1.12))
        wet = M("MULTIPLY", g.ramp(up, .3, .95), g.ramp(g.noise(rest, 55, 4), .40, .60), clamp=True)
        col = g.mixc(1.0, g.attr("col").outputs["Color"], g.n("CombineColor", None, Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")
        col = g.mixc(M("MULTIPLY", wet, .42), col, (0, 0, 0, 1))
        drop = M("MULTIPLY", g.ramp(g.noise(rest, 380, 1), .69, .73), g.ramp(up, .2, .7), clamp=True)
        b = g.n("Bump", None, Height=M("ADD", f, M("MULTIPLY", drop, .8)), Strength=.35, Distance=.0008)
        r = g.n("Mix", None, i0=drop, i2=M("SUBTRACT", rough, M("MULTIPLY", wet, .25)), i3=.18).outputs[0]
        p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=r, Normal=b.outputs[0], Specular_IOR_Level=.35, Sheen_Weight=sheen, Sheen_Roughness=.4)
        return g.done(p.outputs[0])
    return make


MATS = {"hats_knit": _knit, "hats_pom": _pom, "hats_cloth": _woven("hats_cloth", .85, .10, .14, 1100), "hats_felt": _woven("hats_felt", .92, .35, .12, 650)}


if __name__ == "__main__":
    import time
    from crowd2 import cast2
    for i in sys.argv[1:] or ["n02"]:
        t = time.time()
        L = piece(cast2.CAST[i])
        V = np.concatenate([q["V"] for q in L]) if L else np.zeros((1, 3))
        print(i, cast2.CAST[i]["hat"], len(V), "points", "%.1f s" % (time.time() - t), "box", V.min(0).round(3), V.max(0).round(3), flush=True)
