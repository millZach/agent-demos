"""Cloth for the cabin: sheets on regular grids, relaxed with own code (numpy only). Run by py/bin/python cabin/sim.py [names]; writes cabin/sim/<name>.npz (P: n, m, 3 in the wall's own frame: x, y in the wall, z into the room)."""
import numpy as np, os, sys, time
from multiprocessing import Pool
ROOT = os.environ.get("PLANCK", "."); OUT = f"{ROOT}/cabin/sim"; TAU = 2 * np.pi


class Cloth:
    """X (n, m, 3) start. lx, ly: rest length towards the next row / next column at every point (n, m). wrap: columns close"""
    def __init__(s, X, lx, ly, wrap=False, bend=.12, far=0., shear=.25):
        s.n, s.m = X.shape[:2]; s.X = X.reshape(-1, 3).astype(np.float32).copy(); s.wrap = wrap; n, m = s.n, s.m; I = np.arange(n * m).reshape(n, m); lx = np.broadcast_to(lx, (n, m)).astype(np.float32); ly = np.broadcast_to(ly, (n, m)).astype(np.float32); s.B = []; s.w = np.ones(n * m, np.float32)
        def pairs(di, dj, L, k, only=0):
            i = np.arange(n - di); j = np.arange(m) if wrap else np.arange(max(0, -dj), m - max(0, dj)); a, b = np.meshgrid(i, j, indexing="ij"); par = ((a // max(di, 1)) % 2) if di else ((b // abs(dj)) % 2)
            for q in range(3 if wrap and not di else 2):
                sel = par == q
                if wrap and not di:                                    # the last few columns close the ring: their own batch
                    last = b >= m - abs(dj) if m % (2 * abs(dj)) else np.zeros_like(b, bool); sel = (last if q == 2 else (par == q) & ~last)
                if sel.any(): aa, bb = a[sel], b[sel]; s.B.append((I[aa, bb], I[aa + di, (bb + dj) % m], L[aa, bb], k, only))
        d = np.sqrt(lx ** 2 + ly ** 2); pairs(1, 0, lx, 1.); pairs(0, 1, ly, 1.); pairs(1, 1, d, shear); pairs(1, -1, d, shear); pairs(2, 0, lx * 2, bend, -1); pairs(0, 2, ly * 2, bend, -1)
        if far: pairs(4, 0, lx * 4 * .97, far, -1); pairs(0, 4, ly * 4 * .97, far, -1)
    def normals(s):
        P = s.X.reshape(s.n, s.m, 3); a = np.gradient(P, axis=0); b = np.roll(P, -1, 1) - np.roll(P, 1, 1) if s.wrap else np.gradient(P, axis=1); c = np.cross(a, b); return (c / (np.linalg.norm(c, axis=-1, keepdims=True) + 1e-12)).reshape(-1, 3)
    def run(s, steps, push=0., hold=None, at=None, its=4, damp=.94, force=None, hit=None, cap=.004):
        """push: pressure along the normals (metres per step squared). hold (n, m) bool: points that stay (at `at` if given). hit(X): keeps X out of things"""
        w = s.w if hold is None else np.where(hold.ravel(), 0, 1).astype(np.float32); X = s.X; V = np.zeros_like(X); fix = X.copy() if at is None else at.reshape(-1, 3).astype(np.float32)
        if hold is not None: h = hold.ravel(); X[h] = fix[h]
        B = []
        for a, b, L, k, only in s.B:
            t = w[a] + w[b]; g = t > 0; B.append((a[g], b[g], L[g], (k * w[a[g]] / t[g])[:, None], (k * w[b[g]] / t[g])[:, None], only))
        for it in range(steps):
            f = np.zeros_like(X)
            if push is not None and np.any(push): f += s.normals() * (push.ravel()[:, None] if np.ndim(push) else push)
            if force is not None: f += force(X, it)
            V = V * damp + f; v = np.linalg.norm(V, axis=1, keepdims=True); V *= np.minimum(1, cap / (v + 1e-9)); Xo = X.copy(); X += V * (w > 0)[:, None]
            for _ in range(its):
                for a, b, L, ka, kb, only in B:
                    d = X[b] - X[a]; l = np.sqrt((d * d).sum(1)) + 1e-9; c = (l - L) / l
                    if only < 0: c = np.minimum(c, 0)                  # bending: only stops points from coming closer
                    d *= c[:, None]; X[a] += d * ka; X[b] -= d * kb
            if hit is not None: hit(X)
            V = X - Xo
        s.X = X; return X.reshape(s.n, s.m, 3)


def fine(P, k=2, wrap=False):
    """a finer grid through the same points (cubic)"""
    from scipy.ndimage import zoom
    n, m = P.shape[:2]
    if wrap: P = np.concatenate([P[:, -4:], P, P[:, :5]], 1)
    from scipy.interpolate import CubicSpline
    a = CubicSpline(np.arange(P.shape[0]), P, axis=0)(np.linspace(0, P.shape[0] - 1, (P.shape[0] - 1) * k + 1)); j = np.arange(P.shape[1]) - (4 if wrap else 0); t = np.arange(m * k) / k if wrap else np.linspace(0, m - 1, (m - 1) * k + 1); return CubicSpline(j, a, axis=1)(t)


def lump(rng, X, scale, amp):
    """a smooth random vector field"""
    k = rng.normal(0, 1, (6, 3)); k /= np.linalg.norm(k, axis=1, keepdims=True); k *= rng.uniform(.6, 1.5, (6, 1)) * TAU / scale; ph = rng.uniform(0, TAU, (6, 3)); d = rng.normal(0, 1, (6, 3)); q = X @ k.T; return sum(np.sin(q[:, i:i + 1] + ph[i]) * d[i] for i in range(6)) * amp / 2.4


# ------------------------------------------------------------------ the pieces
def pad(name, w, h, nx, ny, seed, style="lines", ex=.075, res=.0095, push=6e-5, depth=.012, bend=.15):
    """a stuffed wall panel, w by h, quilted in nx by ny fields. Sewn down along lines or at buttons"""
    r = np.random.default_rng(seed); n, m = int(round(w / res)) + 1, int(round(h / res)) + 1; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); X = np.stack([(u - .5) * w, (v - .5) * h, 0 * u], -1); hold = np.zeros((n, m), bool); z = np.zeros((n, m))
    hold[0] = hold[-1] = True; hold[:, 0] = hold[:, -1] = True; li = [int(round((i / nx + (r.normal(0, .012) if 0 < i < nx else 0)) * (n - 1))) for i in range(nx + 1)]; lj = [int(round((j / ny + (r.normal(0, .012) if 0 < j < ny else 0)) * (m - 1))) for j in range(ny + 1)]; seam = np.zeros((n, m))
    if style == "lines":
        for i in li[1:-1]: hold[i] = True; z[i] = depth; seam[i] = 1
        for j in lj[1:-1]: hold[:, j] = True; z[:, j] = depth; seam[:, j] = 1
    else:
        for i in li[1:-1]:
            for j in lj[1:-1]: hold[i - 1:i + 2, j - 1:j + 2] = True; z[i - 1:i + 2, j - 1:j + 2] = depth; seam[i - 1:i + 2, j - 1:j + 2] = 1
    z[0] = z[-1] = -.008; z[:, 0] = z[:, -1] = -.008; X[..., 2] = z + .02 * ~hold * (1 + .4 * r.random((n, m))); at = X.copy(); at[..., 2] = z; exx = 1 + ex * (1 + .25 * np.sin(u * 5 + r.uniform(0, 6)) * np.sin(v * 4 + r.uniform(0, 6)))
    c = Cloth(X, w / (n - 1) * exx, h / (m - 1) * exx, bend=bend); P = c.run(260, push=push, hold=hold, at=at, its=4, damp=.93, force=lambda x, i: lump(np.random.default_rng(seed + 5), x, .11, 1.6e-5 * max(0, 1 - i / 160)), hit=lambda x: np.maximum(x[:, 2], -.009, out=x[:, 2]))
    return dict(P=P, seam=seam, u=u * w, v=v * h)


def bag(name, seed=3):
    """sleeping bag along x (length 1.6), lying on the wall z = 0. Head end open at x = 0. Ring 0 .. m-1 starts at the middle of the wall side"""
    r = np.random.default_rng(seed); L, W, res = 1.62, .60, .0092; n = int(L / res); circ = 2 * W * 1.04; m = int(circ / res) // 4 * 4; s = np.linspace(0, 1, n); q = np.arange(m) / m * TAU - np.pi / 2; wide = np.interp(s, [0, .12, .5, .85, .97, 1], [1.02, 1.05, 1.0, .82, .66, .40]) * W / 2; deep = np.interp(s, [0, .06, .2, .5, .85, 1], [.026, .036, .062, .078, .07, .02])
    c, d = np.cos(q), np.sin(q); X = np.stack([np.broadcast_to((s * L)[:, None], (n, m)), wide[:, None] * np.sign(c) * np.abs(c) ** .8, deep[:, None] * (1 + np.sign(d) * np.abs(d) ** .8) + .004], -1); per = np.linalg.norm(np.roll(X, -1, 1) - X, axis=-1).sum(1); ring = np.zeros(n); at_ = np.arange(.05, L, .135) / L; rows = [int(a * n + r.normal(0, .6)) for a in at_]
    for k in rows: ring[max(k, 0)] = 1
    seam = np.clip(ring + .5 * np.roll(ring, 1) + .5 * np.roll(ring, -1), 0, 1); ly = (per / m)[:, None] * (1.15 - .19 * seam)[:, None] * np.ones((1, m)); lx = L / (n - 1) * 1.11; C = Cloth(X, lx, ly, wrap=True, bend=.12, shear=.2); back = np.zeros((n, m), bool); back[::6, m // 4 * 0:3] = True; back[::6, -3:] = True; straps = [(.36, .085), (.93, .070), (1.36, .062)]
    top = np.sin(q)[None] > .2; cut = np.zeros((n, m), bool)
    def hit(x):
        P = x.reshape(n, m, 3); np.maximum(P[..., 2], .003, out=P[..., 2])
        for a, z in straps: k = np.exp(-((P[..., 0] - a - .03 * (P[..., 1] + .1)) / .021) ** 4); lim = z * np.clip(1.25 - (np.abs(P[..., 1]) / (W * .62)) ** 3, .1, 1) ; P[..., 2] = np.where((k > .4) & (P[..., 2] > lim), P[..., 2] + (lim - P[..., 2]) * k, P[..., 2])
    X0 = X.copy(); P = C.run(420, push=-1.8e-5 * np.clip((s - .06) * 5, 0, 1)[:, None] * np.ones((1, m)), hold=back, at=X0, its=4, damp=.93, hit=hit, force=lambda x, i: lump(np.random.default_rng(seed + 9), x, .22, 3.5e-5 * max(0, 1 - i / 300)))
    return dict(P=P, seam=np.broadcast_to(seam[:, None], (n, m)), straps=np.array(straps), rows=np.array(rows))


def flap(name, seed=8):
    """the turned-back front of the bag: a quilted piece that lies loosely on the bag with its lining outside. Frame of the bag"""
    w, h, res = .52, .50, .0085; n, m = int(w / res), int(h / res); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); y = .285 - v * h * .95; top = lambda x, y: .178 * np.sqrt(np.clip(1 - (np.abs(y) / .37) ** 2.6, 0, 1)) * np.clip(.55 + x * 2.2, .55, 1)
    x = .02 + u * w + .10 * (v - .5) * (u - .3); X = np.stack([x, y, top(x, y) + .030 + .030 * np.sin(np.pi * v) + .055 * v ** 5 + .040 * (1 - u) ** 4 + .014 * np.sin(u * 11 + v * 3)], -1); seam = np.zeros((n, m)); li = [int(k) for k in np.linspace(0, n - 1, 5)[1:-1]]; seam[li] = 1; C = Cloth(X, w / (n - 1) * 1.06, h / (m - 1) * np.where(seam > 0, 1.0, 1.10), bend=.14, far=.03); hold = np.zeros((n, m), bool); hold[:, 0] = True; hold[-3:, m // 2] = True
    def press(x):
        t = top(x[:, 0], x[:, 1]); np.maximum(x[:, 2], t + .016, out=x[:, 2]); k = np.exp(-((x[:, 0] - .33) / .026) ** 4); x[:, 2] += np.minimum(0, t + .020 - x[:, 2]) * k        # the strap that goes over it
    P = C.run(300, push=0, hold=hold, at=X.copy(), force=lambda x, i: lump(np.random.default_rng(seed), x, .24, 5e-5 * max(0, 1 - i / 200)), hit=press); return dict(P=P, seam=seam)


def blanket(name, seed=21):
    """knitted blanket 1.0 x 1.2: one end tucked in under the bag's front (u = 0), the rest hangs in the air beside the wall in deep folds. Frame of the bag: x along it, mouth at 0, z into the room"""
    from scipy.interpolate import CubicSpline
    W, L, res = 1.02, 1.20, .0120; n, m = int(L / res), int(W / res); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-.5, .5, m), indexing="ij"); s = u * L; k = np.clip(s / .45, 0, 1); k = k * k * (3 - 2 * k); wide = .56 + .08 * k
    line = np.array([[.20, -.02, .125], [.04, -.03, .135], [-.14, -.035, .165], [-.34, -.03, .185], [-.55, -.04, .175], [-.76, -.05, .205], [-.95, -.03, .25]]); c = CubicSpline(np.linspace(0, 1, len(line)), line)(u)
    ph = v * 25 + 1.1 * np.sin(2.3 * u + 1) + 1.0 * np.sin(v * 6 + 2 * u); X = c + np.stack([.05 * np.sin(v * 7 + 2.5 * u) + .10 * v * u, v * W * wide + .03 * np.sin(u * 5), (.022 + .034 * k) * np.sin(ph) + .035 * k * np.sin(v * 5 + 2 + 2 * u)], -1); hold = np.zeros((n, m), bool); hold[:3] = True; C = Cloth(X, L / (n - 1), W / (m - 1), bend=.35, far=.22, shear=.12)
    P = C.run(480, hold=hold, at=X.copy(), its=5, damp=.95, force=lambda x, i: lump(np.random.default_rng(seed), x, .34, 3.5e-5 * max(0, 1 - i / 330)), hit=lambda x: np.maximum(x[:, 2], .03, out=x[:, 2])); return dict(P=P, u=s, v=(v + .5) * W)


def pocket(name, w, h, bulge, seed, open_=1.12):
    """a cloth pocket on the wall: fixed left, right and below, its upper hem hangs open"""
    r = np.random.default_rng(seed); res = .008; n, m = int(w / res) + 1, int(h / res) + 1; u, v = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(0, 1, m), indexing="ij"); X = np.stack([u * w, v * h, .01 + bulge * (1 - (2 * u) ** 2) * (.35 + .65 * v) * np.clip(v * 4, 0, 1)], -1); hold = np.zeros((n, m), bool); hold[0] = hold[-1] = True; hold[:, 0] = True; at = X.copy(); at[..., 2] = np.where(hold, .002, at[..., 2])
    C = Cloth(X, w / (n - 1) * (open_ + .05 * v), h / (m - 1) * 1.03, bend=.2, far=.04); P = C.run(260, push=2.4e-5, hold=hold, at=at, force=lambda x, i: lump(np.random.default_rng(seed), x, .10, 1.4e-5 * max(0, 1 - i / 180)), hit=lambda x: np.maximum(x[:, 2], .002, out=x[:, 2])); return dict(P=P, u=(u + .5) * w, v=v * h)


def rag(name, w, h, seed, amp=5e-5, scale=.2):
    """a loose piece of cloth held at one corner"""
    r = np.random.default_rng(seed); res = .009; n, m = int(w / res), int(h / res); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); X = np.stack([u * w, v * h, .03 + .05 * np.sin(u * 7 + seed) * np.sin(v * 5 + 1)], -1); hold = np.zeros((n, m), bool); hold[:4, :4] = True; C = Cloth(X, w / (n - 1), h / (m - 1), bend=.2, far=.08)
    P = C.run(420, hold=hold, at=X.copy(), force=lambda x, i: lump(np.random.default_rng(seed), x, scale, amp * max(0, 1 - i / 300)), hit=lambda x: np.maximum(x[:, 2], .004, out=x[:, 2])); return dict(P=P, u=u * w, v=v * h)


class Sewn(Cloth):
    """several grids sewn together. grids: index arrays (n, m) into X. sew: lists of point pairs that lie on each other"""
    def __init__(s, X, rest, grids, sew, bend=.14, shear=.22):
        s.X = X.astype(np.float32).copy(); s.n, s.m, s.wrap, s.G = len(X), 1, False, grids; s.w = np.ones(len(X), np.float32); s.B = []; D = lambda a, b: np.linalg.norm(rest[a] - rest[b], axis=1).astype(np.float32)
        for I in grids:
            n, m = I.shape
            for di, dj, k, only in ((1, 0, 1., 0), (0, 1, 1., 0), (1, 1, shear, 0), (1, -1, shear, 0), (2, 0, bend, -1), (0, 2, bend, -1)):
                i, j = np.meshgrid(np.arange(n - di), np.arange(max(0, -dj), m - max(0, dj)), indexing="ij"); par = ((i // max(di, 1)) % 2) if di else ((j // abs(dj)) % 2)
                for q in (0, 1): e = par == q; a, b = I[i[e], j[e]], I[i[e] + di, j[e] + dj]; s.B.append((a, b, D(a, b), k, only))
        for a, b in sew: s.B.append((np.asarray(a), np.asarray(b), np.full(len(a), .0006, np.float32), 1., 0))
    def normals(s):
        N = np.zeros_like(s.X)
        for I in s.G: P = s.X[I]; c = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N[I] = c / (np.linalg.norm(c, axis=-1, keepdims=True) + 1e-12)
        return N


def shirt(name, seed=4):
    """a child's shirt with short sleeves, hung up by the back of its collar and floating off the wall. x across, y up (collar at 0), z into the room. Front and back: body and two sleeves each"""
    from scipy.interpolate import CubicSpline
    W, NK, LEN, res = .180, .078, .47, .0092; m = int(2 * W / res) // 2 * 2 + 1; n = int((LEN - .03) / res) + 1; ra = 15; ns = 15; x = np.linspace(-W, W, m); R, G, at = [], {}, 0
    for side, deep in (("f", .060), ("b", .016)):
        top = np.where(np.abs(x) < NK, -deep * np.sqrt(np.clip(1 - (x / NK) ** 2, 0, 1)), -(np.abs(x) - NK) * .30); v = np.linspace(0, 1, n)[:, None]; body = np.stack([x[None] * (1 + .07 * v), top[None] + (-LEN - top[None]) * v, np.zeros((n, m))], -1); G[side] = np.arange(n * m).reshape(n, m) + at; at += n * m; R.append(body.reshape(-1, 3))
        for q, col in ((-1, 0), (1, m - 1)):
            a = body[:ra, col]; c0, c1 = np.array([q * .315, -.098, 0]), np.array([q * .270, -.208, 0]); t = np.linspace(0, 1, ra)[:, None]; cuff = c0 + (c1 - c0) * t; u = np.linspace(0, 1, ns)[:, None, None]; sl = a[None] + (cuff[None] - a[None]) * u; G[side + "lr"[q > 0]] = np.arange(ns * ra).reshape(ns, ra) + at; at += ns * ra; R.append(sl.reshape(-1, 3))
    rest = np.concatenate(R); F, B = G["f"], G["b"]; k = np.abs(x) >= NK - 1e-6; sew = [(np.concatenate([F[0, k], F[ra:, 0], F[ra:, -1]]), np.concatenate([B[0, k], B[ra:, 0], B[ra:, -1]]))]
    for q in "lr":
        sew.append((np.concatenate([G["f" + q][1:, 0], G["f" + q][1:, -1]]), np.concatenate([G["b" + q][1:, 0], G["b" + q][1:, -1]])))
        for side in "fb": sew.append((G[side + q][0], G[side][:ra, 0 if q == "l" else -1]))
    r = np.random.default_rng(seed); X = rest.copy(); isf = np.zeros(len(X), bool)
    for g in ("f", "fl", "fr"): isf[G[g].ravel()] = True
    y = -rest[:, 1]; xx = rest[:, 0]; swing = .035 + .16 * (y / LEN) ** 1.5; X[:, 0] = xx * .90 + .05 * (y / LEN) ** 2; X[:, 1] = rest[:, 1] * .955 + np.where(np.abs(xx) > W, (np.abs(xx) - W) * (.55 if True else 0) * np.where(xx > 0, 1.2, .1), 0); X[:, 2] = swing + .26 * xx * (y / LEN) + .020 * np.sin(xx * 26 + 1) * np.clip(y / .2, 0, 1) + .012 * np.sin(y * 23 + xx * 9) + np.where(isf, .016, -.006) + .10 * np.clip(np.abs(xx) - W, 0, 1)
    hold = np.zeros(len(X), bool); mid = m // 2; hold[B[0, mid - 2:mid + 3]] = True; hold[B[1, mid - 2:mid + 3]] = True; X[B[0, mid - 2:mid + 3], 2] = .014; X[B[1, mid - 2:mid + 3], 2] = .016; C = Sewn(rest, rest, list(G.values()), sew); up = np.sign(C.normals()[:, 2]); up[up == 0] = 1; sgn = np.where(isf, 1., -1.) * up; C = Sewn(X, rest, list(G.values()), sew)
    def hit(q):
        np.maximum(q[:, 2], .006, out=q[:, 2]); f, b = F.ravel(), B.ravel(); g = np.minimum(0, q[f, 2] - q[b, 2] - .004); q[f, 2] -= g * .5; q[b, 2] += g * .5
    P = C.run(420, push=(sgn * 7e-6)[:, None].astype(np.float32).ravel(), hold=hold.reshape(-1, 1), at=X.copy(), its=5, damp=.94, force=lambda q, i: lump(np.random.default_rng(seed), q, .19, 5.5e-5 * max(0, 1 - i / 300)), hit=hit).reshape(-1, 3)
    return dict(P=P[:, None], rest=rest, neck=np.concatenate([F[0, ~k], B[0, ~k][::-1]]), **{"g_" + a: b for a, b in G.items()})


JOBS = dict(
    padA=(pad, .92, .84, 4, 3, 1), padB=(pad, .92, .84, 3, 3, 2, "buttons", .085), padC=(pad, .62, .84, 3, 4, 3), padD=(pad, .62, .84, 2, 3, 4, "buttons", .09), padE=(pad, .84, .70, 4, 3, 5, "lines", .085), padF=(pad, .62, .70, 3, 3, 6, "lines", .085),
    pillow=(pad, .42, .29, 1, 1, 12, "lines", .11, .0085, 7e-5, .012, .12),
    bag=(bag,), flap=(flap,), blanket=(blanket,), pocketA=(pocket, .22, .20, .05, 1), pocketB=(pocket, .30, .24, .07, 2), pocketC=(pocket, .17, .24, .045, 3), pocketD=(pocket, .26, .16, .05, 4), towel=(rag, .34, .56, 5), shirt=(shirt,))


def one(k):
    t = time.time(); f, *a = JOBS[k]; d = f(k, *a); os.makedirs(OUT, exist_ok=True); np.savez_compressed(f"{OUT}/{k}.npz", **d); P = d["P"]; return f"{k}: {P.shape[0]} x {P.shape[1]}, {time.time() - t:.1f} s, lo {P.reshape(-1, 3).min(0).round(3)}, hi {P.reshape(-1, 3).max(0).round(3)}, bad {int(np.isnan(P).sum())}"


if __name__ == "__main__":
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
    names = sys.argv[1:] or list(JOBS)
    with Pool(min(12, len(names))) as p:
        for l in p.imap_unordered(one, names): print(l, flush=True)
