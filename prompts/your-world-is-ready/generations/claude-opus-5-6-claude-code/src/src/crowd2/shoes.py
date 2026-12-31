"""Shoes for the new crowd: shoes.pair(p) -> pieces for both feet, standing on Z = 0 in the rest pose, inside the room of legs.shoes(p).
Everything is laid on one last (Last): outline of the sole, height of the feather edge (where the upper meets the sole), line of the ridge, shape of the cross-section.
Lengths in mm for a shoe 300 mm long, scaled to the person. y = 0 heel .. 300 toe, +x = outer side; built as a right shoe, the left one is its mirror image."""
import math
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from people import body as B0
from people.mocap import J, JN

PI = math.pi


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cr(x, X, Y):
    """smooth line through the points (monotone, never swings over)"""
    X, Y, x = np.asarray(X, float), np.asarray(Y, float), np.asarray(x, float)
    h = np.diff(X); d = np.diff(Y) / h
    m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 3 * (h[1:] + h[:-1]) / ((2 * h[1:] + h[:-1]) / np.where(d[:-1] == 0, 1, d[:-1]) + (h[1:] + 2 * h[:-1]) / np.where(d[1:] == 0, 1, d[1:])), 0), [d[-1]]])
    x = np.clip(x, X[0], X[-1])
    i = np.clip(np.searchsorted(X, x, side="right") - 1, 0, len(X) - 2)
    u = (x - X[i]) / h[i]
    return (2 * u ** 3 - 3 * u * u + 1) * Y[i] + (u ** 3 - 2 * u * u + u) * h[i] * m[i] + (3 * u * u - 2 * u ** 3) * Y[i + 1] + (u ** 3 - u * u) * h[i] * m[i + 1]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def grid(n, m, wrap=False, off=0, flip=False):
    """faces of n rows with m points each; wrap: the last point of a row is joined to the first"""
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij")
    k = (j + 1) % m
    q = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4) + off
    return q[:, ::-1] if flip else q


def normals(V, Q):
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    return unit(np.stack([np.bincount(Q.ravel(), np.repeat(n[:, i], 4), len(V)) for i in range(3)], 1))


def weld(V, Q, C, eps=.02):
    """points in the same place become one"""
    k = np.round(V / eps).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    q = inv.ravel()[Q]
    for _ in range(3):                                                       # triangles: the repeated number stands last
        bad = q[:, 0] == q[:, 1]
        q[bad] = q[bad][:, [1, 2, 3, 0]]
        bad = (q[:, 1] == q[:, 2]) | (q[:, 0] == q[:, 1])
        q[bad] = q[bad][:, [1, 2, 3, 0]]
    ok = np.array([len(set(r)) >= 3 for r in q.tolist()])
    return V[first], q[ok], C[first]


def join(*L):
    V, Q, C, n = [], [], [], 0
    for v, q, c in L:
        V.append(v); Q.append(q + n); C.append(np.broadcast_to(c, (len(v), np.shape(c)[-1]))); n += len(v)
    return np.concatenate(V), np.concatenate(Q), np.concatenate(C)


def tube(P, r, n=5, flat=1.0, up=None, ends=True):
    """a cord along the points P; flat < 1: pressed together along up"""
    P = np.asarray(P, float)
    T = unit(np.gradient(P, axis=0))
    U = np.tile([0, 0, 1.], (len(P), 1)) if up is None else np.asarray(up, float)
    B = unit(np.cross(T, U)); U = np.cross(B, T)
    r = np.broadcast_to(np.asarray(r, float), (len(P),)).copy()
    if ends:
        r[[0, -1]] *= .35
    a = np.arange(n) / n * 2 * PI
    V = P[:, None] + (B[:, None] * np.cos(a)[None, :, None] + U[:, None] * np.sin(a)[None, :, None] * flat) * r[:, None, None]
    return V.reshape(-1, 3), grid(len(P), n, True, flip=True)


# ---------------------------------------------------------------- the last
class Last:
    """tables over s = 0 heel .. 1 toe.  lat, med: half width outside / inside;  zf: feather edge over the ground;  top: ridge over the ground;  shift: how far the ridge lies to the inside;
    e: how boxy the cross-section is;  lean: how much narrower it gets upwards;  back: (height, mm forward) of the line of the heel"""
    L = 300.

    def __init__(s, lat, med, zf, top, shift, e, lean, back, over=2.0, wide=1.0, tip=.84):
        k = lambda T: (np.array(T, float)[:, 0], np.array(T, float)[:, 1])
        s.t = {n: k(T) for n, T in dict(lat=lat, med=med, zf=zf, top=top, shift=shift, e=e, lean=lean, back=back).items()}
        s.over, s.wide, s.tip = over, wide, tip

    def f(s, n, x):
        return cr(x, *s.t[n])

    def half(s, sg, t):
        """half width at t; the tables hold width / (2 root(t (1 - t))), so both ends are round"""
        r = np.where(sg >= 0, s.f("lat", t), s.f("med", t))
        return r * 2 * np.sqrt(np.clip(t * (1 - t), 0, 1)) * s.wide

    def P(s, sg, t, th, off=0.0):
        """sg = +1 outer, -1 inner side; t along the shoe; th = 0 feather edge .. 1 ridge; off = mm outwards"""
        sg, t, th = [np.asarray(q, float) for q in np.broadcast_arrays(sg, t, th)]
        X = s._P(sg, t, th)
        if np.any(np.asarray(off) != 0):
            X = X + s.N(sg, t, th) * np.asarray(off, float)[..., None]
        return X

    def _P(s, sg, t, th):
        e, le = s.f("e", t), s.f("lean", t)
        a = np.clip(th, 0, 1) * PI / 2
        h = np.sin(a) ** (2 / e)
        c = np.clip(np.cos(a), 0, 1) ** (2 / e)
        zf, zt = s.f("zf", t), s.f("top", t)
        zt = zf + (zt - zf) * (1 - np.clip((t - s.tip) / (1 - s.tip), 0, 1) ** 2.7) ** .47      # the toe is round from the side too
        w = s.half(sg, t)
        x = sg * w * c * (1 - le * h ** 1.25) + sg * s.over * np.minimum(w / 20, 1) * np.sin(PI * np.clip(h * 1.5, 0, 1)) - s.f("shift", t) * h * np.minimum(w / 25, 1)
        z = zf + (zt - zf) * h
        y = s.L * t + s.f("back", z) * np.clip(1 - t / .30, 0, 1) ** 2
        return np.stack([x, y, z], -1)

    def N(s, sg, t, th):
        """outwards. Taken over the angle u (t = (1 - cos pi u) / 2), so that heel and toe are no edges"""
        u = np.arccos(np.clip(1 - 2 * t, -1, 1)) / PI
        g = lambda u: (1 - np.cos(PI * np.clip(u, 0, 1))) / 2
        d = .012
        u0, u1 = np.clip(u - d, 0, 1), np.clip(u + d, 0, 1)
        # over the ends the other side goes on
        A = s._P(sg, g(u1), th)
        B = s._P(sg, g(u0), th)
        A = np.where((u + d > 1)[..., None], s._P(-sg, g(2 - u - d), th), A)
        B = np.where((u - d < 0)[..., None], s._P(-sg, g(d - u), th), B)
        h0, h1 = np.clip(th - .03, .0, 1), np.clip(th + .03, 0, 1)
        C, D = s._P(sg, t, h1), s._P(sg, t, h0)
        C = np.where((th + .03 > 1)[..., None], s._P(-sg, t, np.clip(2 - th - .03, 0, 1)), C)
        n = np.cross(A - B, C - D) * sg[..., None]
        return unit(n)

    def at(s, x, t, sg=None):
        """angle th of the place that lies x mm beside the ridge line at t (0 = on it), measured over the surface like a tailor"""
        q = np.linspace(0, 1, 60)
        out = []
        for x_, t_ in np.broadcast(x, t):
            g = 1. if x_ >= 0 else -1.
            X = s._P(np.full(60, g), np.full(60, float(t_)), q)
            l = np.linalg.norm(np.diff(X, axis=0), axis=1)
            d = np.r_[np.cumsum(l[::-1])[::-1], 0.]
            i = np.flatnonzero(d >= abs(x_))
            if not len(i):
                out.append(0.)
                continue
            i = min(i[-1], 58)
            w = (d[i] - abs(x_)) / max(d[i] - d[i + 1], 1e-6)
            out.append(q[i] + (q[i + 1] - q[i]) * np.clip(w, 0, 1))
        return np.array(out).reshape(np.broadcast(x, t).shape)

    def lay(s, x, y, off):
        """points that lie on the instep and the vamp: x beside the ridge, y along, off = mm above"""
        x, y, off = [np.asarray(q, float).ravel() for q in np.broadcast_arrays(x, y, off)]
        return s.P(np.where(x >= 0, 1., -1.), y / s.L, s.at(x, y / s.L), off)

    def height(s, z, t, sg=1.):
        """angle th at which the wall is z mm high"""
        q = np.linspace(0, 1, 80)
        return np.array([np.interp(z_, s._P(np.full(80, float(sg)), np.full(80, float(t_)), q)[:, 2], q) for z_, t_ in np.broadcast(z, t)])


def along(n, a=0., b=1., more=()):
    """n places from a to b, close together at heel and toe; more = (place, width, how much closer)"""
    x = np.linspace(0, 1, 2000)
    t = a + (b - a) * x
    d = 1 / np.sqrt(np.clip(t * (1 - t), .0004, 1)) ** .8
    for c, w, k in more:
        d = d + k * np.exp(-((t - c) / w) ** 2)
    c = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2)]
    return np.interp(np.linspace(0, c[-1], n), c, t)


def loop(t):
    """places t (0 .. 1) out along the outer side and back along the inner: (side, t) once round"""
    return np.r_[np.ones(len(t)), -np.ones(len(t) - 2)], np.r_[t, t[-2:0:-1]]


# ---------------------------------------------------------------- soles
def ring(last, sg, t, out, z):
    """points beside the feather edge, `out` mm away from it (in the plan), at height z"""
    X = last._P(sg, t, np.zeros_like(t))
    D = np.roll(X, -1, 0) - np.roll(X, 1, 0)
    n = unit(np.stack([D[:, 1], -D[:, 0], 0 * D[:, 0]], 1))
    if (n * (X - X.mean(0))).sum() < 0:
        n = -n
    Y = X + n * np.asarray(out, float).reshape(-1, 1)
    Y[:, 2] = z
    return Y


def sole(last, rows, n=40, close=True):
    """rows = [(out, z, colour), ...] from the upper over the edge down to the ground; out, z numbers or functions of (sg, t)"""
    sg, t = loop(along(n))
    V, C = [], []
    for o, z, c in rows:
        o = o(sg, t) if callable(o) else np.full(len(t), float(o))
        z = z(sg, t) if callable(z) else np.full(len(t), float(z))
        V.append(ring(last, sg, t, o, z))
        C.append(np.tile(np.asarray(c, float), (len(t), 1)))
    m = len(t)
    if close:                                                                # flat underside, closed along the middle; the same inside: insole
        X = V[0].copy()
        X[:, 0] = (X[:, 0] + np.r_[X[0, 0], X[:0:-1, 0]]) / 2
        V.insert(0, X); C.insert(0, C[0] * .5)
        X = V[-1].copy()
        half = n
        mid = X.copy()
        mid[:, 0] = (X[:, 0] + np.r_[X[0, 0], X[:0:-1, 0]]) / 2
        V.append(mid); C.append(C[-1])
    V, C = np.concatenate(V), np.concatenate(C)
    Q = grid(len(V) // m, m, True)
    k = slice(m * 3, m * 6)
    c = V[k].mean(0)
    N = normals(V, Q)
    if ((V[k] - c) * N[k])[:, :2].sum() < 0:
        Q = Q[:, ::-1]
    return weld(V, Q, C)


def block(last, t1, rows, bow=3., n=11):
    """heel: outline from the breast at t1 round the back; rows = [(out, z, colour), ...] from above to the ground"""
    t = along(n, 0, t1)
    sg, tt = np.r_[-np.ones(n - 1), np.ones(n)], np.r_[t[:0:-1], t]
    V, C = [], []
    for o, z, c in rows:
        X = last._P(sg, tt, np.zeros_like(tt))
        D = np.gradient(X, axis=0)
        nn = unit(np.stack([-D[:, 1], D[:, 0], 0 * D[:, 0]], 1))
        if (nn * (X - X.mean(0)))[:, 1].sum() < 0 and (nn * (X - X.mean(0))).sum() < 0:
            nn = -nn
        Y = X + nn * o
        Y[:, 2] = z
        a, b = Y[-1], Y[0]
        w = np.linspace(0, 1, 7)[1:-1, None]
        F = a * (1 - w) + b * w
        F[:, 1] -= bow * np.sin(PI * w[:, 0])
        V.append(np.concatenate([Y, F])); C.append(np.tile(np.asarray(c, float), (len(Y) + 5, 1)))
    m = len(V[0])
    c = V[-1].mean(0, keepdims=True)
    V.append(np.repeat(c, m, 0)); C.append(C[-1])
    V, C = np.concatenate(V), np.concatenate(C)
    Q = grid(len(V) // m, m, True)
    N = normals(V, Q)
    if ((V[:m * 3] - V[:m].mean(0)) * N[:m * 3])[:, :2].sum() < 0:
        Q = Q[:, ::-1]
    return weld(V, Q, C)


# ---------------------------------------------------------------- parts of the upper
def shade(c, k):
    return np.asarray(c, float) * k


def vamp(last, t0, col, seed, cap=None, n=30, m=13, crease=((.598, .7), (.628, 1.35), (.672, .9)), deep=1.0, dents=.5, capline=lambda x: -.012 * x * x, capcol=None, side=None, step=1.1, dark=.55, th0=0.):
    """the front: from t0 to the toe over both sides. crease = (place, mm deep): lines across where the foot bends; cap = place of the seam of the toe cap on the ridge, capline(x) = how it runs to the sides (x -1 .. 1);
    side = share of the height up to which the piece of the cap runs back along the sole (mudguard); capcol = its colour, step = how much thicker"""
    r = np.random.default_rng(seed)
    more = [(c, .03, 9) for c, _ in crease]
    t = along(n, t0, 1., more)
    h1 = np.linspace(th0, 1, m)
    if side:
        h1 = np.sort(np.r_[h1[np.abs(h1 - side) > .05], side - .012, side + .012])
    m = len(h1)
    sg = np.r_[np.ones(m), -np.ones(m - 1)]
    h = np.r_[h1, h1[-2::-1]]
    x = sg * (1 - h)                                                         # -1 inner feather edge .. 0 ridge .. 1 outer
    if cap:                                                                  # double row on the seam
        t = np.sort(np.r_[t[np.abs(t - cap) > .006], cap - .0024, cap + .0024])
        c_ = cap + capline(x)
        T = np.where((t < cap)[:, None], t0 + (t[:, None] - t0) * (c_ - t0) / (cap - t0), 1 - (1 - t[:, None]) * (1 - c_) / (1 - cap))
    else:
        T = np.repeat(t[:, None], len(x), 1)
    H = np.broadcast_to(h, T.shape)
    G, X_ = np.broadcast_to(sg, T.shape), np.broadcast_to(x, T.shape)
    off, c = np.zeros(T.shape), np.ones(T.shape)
    for i, (cc, d) in enumerate(crease):
        a, b = r.uniform(-.030, .030), r.uniform(.004, .030)
        line = cc + a * X_ - b * X_ * X_ + .004 * np.sin(5 * X_ + r.uniform(0, 6))
        y = (T - line) * last.L
        f = ss(1.02, .50, np.abs(X_)) * np.clip(.55 + .55 * np.cos(2.6 * X_ + r.uniform(-1.5, 1.5)), 0, 1)
        off += deep * d * f * (.55 * np.exp(-((y + 4.6) / 3.0) ** 2) - np.exp(-(y / 1.9) ** 2) + .55 * np.exp(-((y - 4.6) / 3.0) ** 2))
        c *= 1 - .30 * f * min(d, 1) * np.exp(-(y / 1.8) ** 2)
    off += dents * np.sin(T * 31 + r.uniform(0, 6)) * np.sin(X_ * 4 + r.uniform(0, 6)) * ss(.0, .3, H) * ss(.98, .85, T)
    C = np.asarray(col, float) * np.ones(T.shape + (1,))
    if cap:
        k = np.repeat((t > cap)[:, None], len(x), 1)
        if side:
            k = k | ((H < side) & (T > .555))
        off += step * k
        if capcol is not None:
            C = np.where(k[..., None], np.asarray(capcol, float), C)
        line = np.repeat(((np.abs(t - cap) < .003) & (t < cap))[:, None], len(x), 1)
        if side:
            line = (line & (H > side)) | ((np.abs(H - side - .012) < .003) & (t < cap)[:, None] & (T > .555))
        C = C * (1 - dark * line)[..., None]
    C = C * (c * (1 - .45 * ss(.10, .0, H)))[..., None]                      # dirt and shadow in the corner over the welt
    V = last.P(G, T, H, off)
    V, Q, C = weld(V.reshape(-1, 3), grid(len(t), len(sg)), C.reshape(-1, 3))
    return orient(last, V, Q), C


def orient(last, V, Q, k=None):
    N = normals(V, Q)[:k]
    V, V_ = V[:k], V
    c = np.array([0, last.L * .5, 25.])
    return (V_, Q) if (N * unit((V - c) * [1, .3, 1])).sum() > 0 else (V_, Q[:, ::-1])


def quarter(last, top, front, col, lining, n=26, m=8, off=1.7, inside=13., gap=None, edge=.45, seam=(), panel=None, soft=0., cuts=(), rows=()):
    """back part round the heel: feather edge -> top line. top(sg, t) = height of the upper edge in mm; gap = (places t, half widths): there the edge runs beside the ridge (facings of the laces);
    front(v) = place t of the front edge at the share v of the height; cuts = [t(v), ...] seams from top to bottom, rows = shares v of the height with a seam along: the net gets a double line there, so a change of colour or height is sharp;
    panel(sg, t, th, v, k, r) -> colour, mm higher; k = number of the field between the cuts, r = number of the field between the rows"""
    vs = [np.linspace(0, 1, m)]
    vs = np.linspace(0, 1, m)
    for c in rows:
        vs = np.r_[vs[np.abs(vs - c) > .055], c - .012, c + .012]
    vs = np.sort(vs)
    v = np.r_[vs, 1, 1, 1]
    kind = np.r_[np.zeros(len(vs)), 1, 2, 3].astype(int)                     # 1 outer edge, 2 inner edge, 3 lining further down
    K = len(cuts)
    mid = [0.] + [float(c(.5)) for c in cuts] + [float(front(.5))]
    w = np.diff(np.array(mid) ** .75)
    nk = np.maximum(3, np.round(w / w.sum() * n)).astype(int)
    seg = np.concatenate([np.full(k, i) for i, k in enumerate(nk)])
    loc = np.concatenate([np.linspace(0, 1, k) for k in nk])
    one = lambda v_: np.concatenate([(lambda A, B, x: A + (B - A) * (x ** 1.45 if i == 0 else x))((0. if i == 0 else cuts[i - 1](v_) + .0028), (front(v_) if i == K else cuts[i](v_) - .0028), np.linspace(0, 1, k)) for i, k in enumerate(nk)])
    N1 = len(seg)
    sgs = np.r_[-np.ones(N1 - 1), np.ones(N1)]
    fld = np.r_[seg[:0:-1], seg]
    V, C = [], []
    grid_t = np.linspace(0, front(1.0), 90)
    lim = {}
    for g in (-1., 1.):                                                      # the angle of the edge for every place
        z = np.array([top(g, x) for x in grid_t])
        a = last.height(z, grid_t, g)
        if gap:
            b = last.at(np.full(90, g * 1.0) * np.interp(grid_t, gap[0], gap[1]), grid_t)
            f = ss(gap[0][0], gap[0][0] + .03, grid_t)
            a = b * f + a * (1 - f)
        lim[g] = a
    base = np.asarray(col, float)
    for v_, k in zip(v, kind):
        t = one(v_)
        t = np.r_[t[:0:-1], t]
        e = np.where(sgs > 0, np.interp(t, grid_t, lim[1.]), np.interp(t, grid_t, lim[-1.]))
        th = e * v_ ** .9
        o, c = np.full(len(t), off), np.tile(base, (len(t), 1))
        o = o * ss(-.02, .10, v_) if v_ < .1 else o
        if panel is not None:
            c, d = panel(sgs, t, th, v_, fld, int((v_ > np.array(rows)).sum()) if len(rows) else 0)
            o = o + d
        if k == 0:
            c = c * (1 - .45 * ss(.12, .0, v_)) * (1 - .40 * np.exp(-((v_ - .93) / .035) ** 2))
            o = o + soft * np.exp(-((v_ - .90) / .10) ** 2) * ss(.40, .32, t)      # padded collar
            for a, w_, d in seam:                                             # darker lines: (share of the height, width, how dark)
                c = c * (1 - d * np.exp(-((v_ - a) / w_) ** 2))
        if k == 1:
            o, c = o * .55, c * .62
        if k == 2:
            o, c = o * .05 - .2, np.tile(np.asarray(lining, float), (len(t), 1)) * .8
        if k == 3:
            th = np.maximum(th - inside / 60., .02)
            o, c = np.full(len(t), -1.2), np.tile(np.asarray(lining, float), (len(t), 1)) * .35
        c = c.copy()
        c[[0, -1]] *= edge                                                  # front edge: the thickness of the leather
        V.append(last.P(sgs, t, th, o)); C.append(c)
    V, C = np.stack(V), np.stack(C)
    for i in (0, -1):                                                        # one more column at both ends goes down to the vamp
        t = np.array([front(v_) for v_ in v]) + .002
        e = np.interp(t, grid_t, lim[sgs[i]])
        x = last.P(np.full(len(v), sgs[i]), t, e * v ** .9 * np.where(kind == 3, .8, 1), np.where(kind == 3, -1.2, -.2))
        V = np.concatenate([x[:, None], V], 1) if i == 0 else np.concatenate([V, x[:, None]], 1)
        cc = C[:, 0 if i == 0 else -1] * .8
        C = np.concatenate([cc[:, None], C], 1) if i == 0 else np.concatenate([C, cc[:, None]], 1)
    Q = grid(V.shape[0], V.shape[1])
    return orient(last, V.reshape(-1, 3), Q, V.shape[1] * len(vs)), C.reshape(-1, 3)


def tongue(last, t0, t1, wide, col, up=12., n=11, m=7, off=.7, lean=.25, thick=2.2):
    """under the laces, its end stands out above"""
    t = np.linspace(t1, t0, n)
    x = np.linspace(-1, 1, m)
    V = []
    for a in t:
        w = np.interp(a, [t0, t1], [wide, wide * .72])
        V.append(last.lay(x * w, np.full(m, a * last.L), off + .6 * (1 - x * x)))
    d = unit(np.array([0, -lean * 1., 1.]))
    b = V[-1]
    for i in (.33, .66, 1.):
        V.append(b + d * up * i + np.stack([0 * x, 5 * i * i - 6 * x * x * i, -4 * x ** 4 * i], 1))
    b = V[-1]
    V.append(b + np.stack([0 * x, 0 * x - thick, 0 * x + .3], 1))
    V.append(b + np.stack([0 * x, 0 * x - thick, 0 * x - up * .8], 1))
    V = np.concatenate(V)
    C = np.tile(np.asarray(col, float), (len(V), 1))
    C[-m * 2:] *= .5
    Q = grid(len(V) // m, m)
    return orient(last, V, Q, m * n), C


def laces(last, rows, half, col, seed, r=1.9, off=3.4, bow=1.0, flat=.62, n=5):
    """rows = places of the eyelets; half = distance of the eyelets from the ridge. straight bars, a cross under each, bow with two loops and two ends"""
    g = np.random.default_rng(seed)
    L = []
    up = lambda P: np.tile([0, .15, 1.], (len(P), 1))
    for i, t in enumerate(rows):
        h = np.interp(t, [rows[0], rows[-1]], [half * 1.12, half])
        x = np.linspace(-1, 1, 7) * h
        y = t * last.L + g.uniform(-.8, .8) + .06 * x * g.uniform(-1, 1)
        P = last.lay(x, y, off * np.r_[.35, .95, 1.12, 1.18, 1.12, .95, .35])
        L.append(tube(P, r, n, flat, up(P)))
        if i + 1 < len(rows):
            x = np.linspace(-1, 1, 6) * h * .8 * (-1) ** i
            P = last.lay(x, np.linspace(t, rows[i + 1], 6) * last.L, off * .62)
            L.append(tube(P, r * .9, n, flat, up(P)))
    if bow:
        t = min(rows) * last.L if rows[0] < rows[-1] else rows[-1] * last.L
        k = last.lay([0], [t], [off + 1.6])[0]
        a = np.linspace(0, 1, 6)[:, None]
        L.append(tube(k + np.array([-4., 0, .4]) * (1 - a) + np.array([4., .6, .2]) * a, 2.9 * np.array([.7, 1, 1.1, 1.1, 1, .7]), 6, .8))
        for q in (-1, 1):
            ln, dy = 40 * bow * g.uniform(.9, 1.15), g.uniform(4, 13)
            u = np.linspace(0, 1, 13)
            x = q * ln * np.sin(PI * u) ** .8 * (.5 + .5 * np.sin(PI * u)) * .98
            y = t + dy * np.sin(PI * u * .5) * 1.1 + 8 * bow * np.sin(2 * PI * u) * .9
            P = last.lay(x, np.clip(y, .3 * last.L, .8 * last.L), off + 1.2 + 4 * np.sin(PI * u) * (1 - .8 * np.abs(x) / ln))
            L.append(tube(P, r * .95, n, flat, up(P)))
            u = np.linspace(0, 1, 9)
            ln = 46 * bow * g.uniform(.8, 1.2)
            x, y = q * (3 + ln * .78 * u ** .9), t + (12 + 30 * g.uniform(.6, 1.2)) * u + 3 * np.sin(4 * u + g.uniform(0, 6))
            P = last.lay(x, y, off * .9 + 1.5 * np.sin(PI * u))
            L.append(tube(P, r * .9, n, flat, up(P)))
    V, Q, _ = join(*[(v, q, np.zeros(3)) for v, q in L])
    return (V, Q), np.tile(np.asarray(col, float), (len(V), 1)) * (.85 + .3 * g.random((len(V), 1)))


def sock(last, col, y=63., r=(28., 40.), up=120., n=16, m=9, seed=0):
    """leg in a sock: from inside the shoe up under the trousers, with soft folds"""
    g = np.random.default_rng(seed)
    a = np.arange(n) / n * 2 * PI
    V, C = [], []
    for i, z in enumerate(np.linspace(38, up, m)):
        k = 1 - .06 * ss(85, 130, z) + .06 * ss(130, 190, z) - .10 * ss(80, 45, z)
        w = .9 * np.sin(z / 5.2 + 1.5 * np.sin(a + g.uniform(0, 6)))
        V.append(np.stack([(r[0] * k + w) * np.cos(a) - 3, y + 5 * ss(90, 40, z) + (r[1] * k + w) * np.sin(a), 0 * a + z], 1)); C.append(np.tile(np.asarray(col, float) * (.85 + .1 * np.sin(z)), (n, 1)))
    return (np.concatenate(V), grid(m, n, True)), np.concatenate(C)


# ---------------------------------------------------------------- the shoes
DRESS = dict(lat=[(0, 78), (.03, 64), (.08, 53.5), (.14, 48.5), (.22, 42.5), (.32, 38.5), (.42, 39.5), (.52, 45), (.61, 51), (.70, 53.5), (.79, 53.5), (.87, 55), (.94, 59), (1, 66)],
             med=[(0, 78), (.03, 64), (.08, 53.5), (.14, 47.5), (.22, 40), (.32, 32), (.42, 27.5), (.52, 32), (.61, 41), (.70, 50), (.79, 57), (.87, 63), (.94, 69), (1, 78)],
             zf=[(0, 31), (.12, 30.5), (.25, 27.5), (.38, 20.5), (.50, 13.5), (.60, 10.2), (.70, 9.6), (.80, 10.6), (.90, 14), (1, 18.5)],
             top=[(0, 124), (.28, 122), (.34, 112), (.42, 98), (.50, 84), (.58, 71), (.66, 60.5), (.74, 52), (.82, 46), (.90, 42.5), (.96, 40), (1, 37)],
             shift=[(0, 0), (.2, 0), (.35, 4), (.5, 7), (.65, 8), (.8, 6), (1, 2)],
             e=[(0, 2.5), (.25, 2.4), (.40, 2.05), (.55, 2.05), (.70, 2.15), (.85, 2.35), (1, 2.5)],
             lean=[(0, .06), (.12, .13), (.3, .20), (.42, .24), (.55, .22), (.7, .12), (.85, .05), (1, 0)],
             back=[(0, 0), (30, 0), (48, -2.0), (66, 2.5), (90, 12), (135, 16)])


def laceup(p, sg, seed, col=(.020, .0105, .006), edge=(.010, .006, .004)):
    """derby with a toe cap: welt, leather sole, heel of leather layers"""
    a = Last(**DRESS, wide=wide_of(p))
    lin = (.10, .065, .040)
    zf = lambda s, t: a.f("zf", t)
    ground = lambda s, t: cr(t, [0, .24, .34, .46, .55, .78, .88, 1], [17, 16.5, 13.5, 4.5, 0, 0, 2.4, 8.6])
    welt = lambda s, t: 1.2 + 2.9 * ss(.26, .46, t)
    f = lambda k, d: (lambda s, t: k * welt(s, t) + d)
    z = lambda k: (lambda s, t: ground(s, t) + (zf(s, t) - ground(s, t)) * k)
    e, w = np.array(edge), np.array(edge) * 1.9
    So = sole(a, [(-5, lambda s, t: zf(s, t) + .6, w * .5), (f(.35, 0), lambda s, t: zf(s, t) + .3, w), (f(.95, 0), z(.985), w * 1.1), (f(1, 0), z(.70), w * .9), (f(.80, 0), z(.60), e * .3), (f(1.02, .1), z(.52), e), (f(1.0, 0), z(.12), e), (f(.7, -.6), z(0), e * .8)])
    hz = 17.0
    He = block(a, .245, [(-1.5, hz + 2, e), (1.0, hz, e), (1.1, hz * .52, e), (.6, hz * .46, e * .4), (1.1, hz * .40, e), (1.2, 1., e * .7), (.4, 0, e * .5)])
    (V, Q), C = vamp(a, .42, col, seed, cap=.80, capcol=shade(col, .92), n=26, m=11)
    top = lambda g, t: float(cr(t, [0, .05, .12, .20, .27, .33, .40, 1], [87, 85, 78 + (3 if g < 0 else 0), 74 + (3 if g < 0 else 0), 80, 92, 108, 108]))
    front = lambda v: float(cr(v, [0, .3, .6, .85, 1], [.500, .505, .525, .560, .588]))
    (V2, Q2), C2 = quarter(a, top, front, col, lin, gap=([.355, .42, .58, .60], [17, 9.5, 6.5, 6]))
    (V3, Q3), C3 = tongue(a, .335, .60, 19, shade(col, .8))
    (V4, Q4), C4 = laces(a, [.404, .441, .478, .515, .552], 14.5, (.010, .0065, .0045), seed + 5, r=1.6)
    (V5, Q5), C5 = sock(a, (.010, .010, .013), seed=seed, r=(26, 40))
    return [("shoes_leather", "shoes", *join((V, Q, C), (V2, Q2, C2), (V3, Q3, C3))), ("shoes_rubber", None, *join(So, He)), ("shoes_lace", None, V4, Q4, C4), ("shoes_sock", None, V5, Q5, C5)]


RUN = dict(lat=[(0, 84), (.03, 69), (.08, 58), (.14, 51), (.22, 44.5), (.32, 41), (.42, 42), (.52, 47), (.61, 52.5), (.70, 55.5), (.79, 57), (.87, 60), (.94, 66), (1, 78)],
           med=[(0, 84), (.03, 69), (.08, 58), (.14, 50), (.22, 42), (.32, 35.5), (.42, 32), (.52, 36), (.61, 44), (.70, 52), (.79, 60), (.87, 68), (.94, 76), (1, 90)],
           zf=[(0, 37), (.10, 35), (.25, 32), (.40, 29.5), (.55, 26), (.70, 23.5), (.82, 24), (.92, 28.5), (1, 36)],
           top=[(0, 128), (.28, 126), (.34, 117), (.42, 104), (.50, 92.5), (.58, 82.5), (.66, 74.5), (.74, 69.5), (.82, 65.5), (.90, 63), (.96, 62), (1, 61)],
           shift=[(0, 0), (.2, 0), (.35, 4), (.5, 6), (.65, 7), (.8, 5), (1, 2)],
           e=[(0, 2.5), (.25, 2.4), (.40, 2.1), (.55, 2.05), (.70, 2.15), (.85, 2.3), (1, 2.4)],
           lean=[(0, .06), (.12, .10), (.3, .18), (.42, .22), (.55, .20), (.7, .12), (.85, .06), (1, 0)],
           back=[(0, 0), (37, 0), (54, -2.0), (72, 3), (94, 12.5), (140, 17)])


def runner(p, sg, seed, mesh=(.215, .205, .185), over=(.060, .066, .078), heel=(.095, .020, .018), mid=(.40, .375, .325), out=(.022, .021, .020), lace=(.36, .34, .30)):
    """retro running shoe: mesh with suede over toe, eyelets and heel; thick foam sole with a groove, dark rubber under it"""
    a = Last(**RUN, wide=wide_of(p), over=2.5, tip=.80)
    zf = lambda s, t: a.f("zf", t)
    ground = lambda s, t: cr(t, [0, .035, .09, .55, .76, .88, 1], [9, 3.2, 0, 0, 0, 5.5, 17])
    arch = lambda s, t: (3.0 * np.exp(-((t - .43) / .11) ** 2)) * (s < 0)
    z = lambda k: (lambda s, t: ground(s, t) + (zf(s, t) - ground(s, t)) * k)
    f = lambda d: (lambda s, t: d + 1.8 * np.exp(-((t - .10) / .16) ** 2) - arch(s, t))
    mi, ou = np.array(mid), np.array(out)
    So = sole(a, [(-5, lambda s, t: zf(s, t) - .5, (.05, .05, .05)), (f(.6), lambda s, t: zf(s, t) + .8, mi * .75), (f(1.9), z(.93), mi), (f(2.6), z(.66), mi), (f(1.7), z(.58), mi * .45), (f(2.9), z(.50), mi * .97), (f(3.4), z(.24), mi * .80), (f(3.2), z(.19), ou), (f(2.8), z(.03), ou), (f(.5), z(0), ou * .8)])
    M, O, H_ = [np.array(q, float) for q in (mesh, over, heel)]
    cuts = [lambda v: .150 + .055 * v, lambda v: .335 + .045 * v, lambda v: .415 - .035 * v + .06 * v * v]

    def pq(G, T, th, v, k, r):                                               # heel | mesh | band down to the sole | mesh;  above the row: round the eyelets
        C = np.where((k == 0)[:, None], H_, np.where((k == 2)[:, None] | ((k == 3) & (r > 0))[:, None], O, M))
        up = (k == 0) | (k == 2) | ((k == 3) & (r > 0))
        c = [np.array(q(v)) for q in cuts]
        ln = sum(np.abs(T - q) < .0035 for q in c) > 0
        return C * (1 - .5 * (ln & ~up))[:, None], .9 * up
    (V, Q), C = vamp(a, .46, mesh, seed, cap=.845, capline=lambda x: -.075 * np.abs(x) ** 1.8, side=.27, capcol=over, step=.9, crease=((.612, .8), (.655, 1.0)), dents=.8, n=22, m=11, dark=.5)
    top = lambda g, t: float(cr(t, [0, .05, .12, .20, .27, .33, .40, 1], [93, 91, 84 + (3 if g < 0 else 0), 81 + (3 if g < 0 else 0), 87, 99, 114, 114]))
    front = lambda v: float(cr(v, [0, .3, .6, .85, 1], [.52, .525, .54, .575, .61]))
    (V2, Q2), C2 = quarter(a, top, front, mesh, (.05, .052, .058), gap=([.355, .42, .58, .62], [18, 11, 9, 8]), panel=pq, soft=1.6, inside=16., off=1.4, cuts=cuts, rows=(.74,))
    (V3, Q3), C3 = tongue(a, .335, .62, 22, shade(mesh, .8), up=12, thick=5.0, off=.8)
    (V4, Q4), C4 = laces(a, [.400, .435, .470, .505, .540, .575], 17.0, lace, seed + 5, r=2.6, flat=.38, off=3.2, bow=1.05)
    (V5, Q5), C5 = sock(a, (.34, .33, .31), seed=seed, r=(27, 39))
    return [("shoes_suede", "shoes", *join((V, Q, C), (V2, Q2, C2), (V3, Q3, C3))), ("shoes_rubber", None, *So), ("shoes_lace", None, V4, Q4, C4), ("shoes_sock", None, V5, Q5, C5)]


def wide_of(p):
    return (1.0 - .045 * p["sex"]) * (1 + .03 * float(np.clip(p.get("w", 0), -1, 2)))


def shaft(p, col, lining, top=165., bulge=0., low=84., n=22, wrinkle=1.2, seed=1, rim=3.0):
    """the part round the leg: from inside the shoe up to `top` mm; narrow enough for the trousers to fall over it (legs.shoes)"""
    r = np.random.default_rng(seed)
    zs = np.r_[np.linspace(low, top - 2, 7), top, top, top - 14]
    a = np.arange(n) / n * 2 * np.pi
    f = lambda z: np.interp(z, [70, 84, 98, 115, 135, 160, 200, 260, 330], [140, 131, 120, 111, 108, 109, 113, 121, 128])
    b = lambda z: np.interp(z, [70, 84, 98, 115, 135, 160, 200, 260, 330], [6, 9.5, 13, 17, 18, 16, 11, 4, 0])
    w = lambda z: np.interp(z, [70, 84, 98, 115, 135, 160, 200, 260, 330], [36, 37, 37.5, 38.5, 40, 42, 46, 52, 56])
    V, C = [], []
    for i, z in enumerate(zs):
        o = [bulge - 5.0, bulge - .8] + [bulge] * 5 + [bulge - .4, bulge - rim, bulge - rim - .5]
        c = np.array(col) * (.55 if i == 0 else 1.) if i < 8 else np.array(lining) * (.6 if i == 8 else .3)
        x, y = np.sin(a), np.cos(a)
        ex = 2.3
        k = (np.abs(x) ** ex + np.abs(y) ** ex) ** (-1 / ex)
        q = wrinkle * np.sin(z * .23 + 1.5 * np.sin(a + r.uniform(0, 6)) + i) * (0 < i < 7)
        V.append(np.c_[x * k * (w(z) + o[i] + q), (f(z) + b(z)) / 2 + y * k * ((f(z) - b(z)) / 2 + o[i] + q), np.full(n, z)])
        C.append(np.tile(c, (n, 1)))
    V, C = np.concatenate(V), np.concatenate(C)
    Q = np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(zs) - 1) for j in range(n)])
    N = normals(V, Q)[:n * 7]
    out_ = (N[:, :2] * (V[:n * 7, :2] - [0, 65])).sum() > 0
    return (V, Q if out_ else Q[:, ::-1]), C


def leathers(seed, L):
    return L[int(seed) % len(L)]


def chelsea(p, sg, seed):
    """ankle boot to slip into: plain front, elastic at the side, low heel; half of them on a thick sole"""
    thick = (seed // 2) % 2
    col = leathers(seed // 2, [(.0095, .0088, .0085), (.030, .0145, .007), (.012, .010, .0095), (.075, .040, .018), (.016, .009, .007)])
    a = Last(**{**DRESS, "top": [(0, 124), (.28, 122), (.34, 114), (.42, 101), (.50, 88), (.58, 75), (.66, 64.5), (.74, 56), (.82, 50), (.90, 46), (.96, 43.5), (1, 40)]}, wide=wide_of(p) * 1.02)
    el = np.array([.006, .006, .0065])
    zf = lambda s, t: a.f("zf", t)
    ground = lambda s, t: cr(t, [0, .24, .34, .46, .55, .78, .88, 1], [17, 16.5, 13.5, 4.5, 0, 0, 2.4, 8.6]) * (.35 if thick else 1)
    welt = lambda s, t: (2.2 if thick else 1.0) + 2.6 * ss(.26, .46, t)
    f = lambda k, d: (lambda s, t: k * welt(s, t) + d)
    z = lambda k: (lambda s, t: ground(s, t) + (zf(s, t) - ground(s, t)) * k)
    e = np.array((.012, .0115, .011))
    lug = lambda s, t: welt(s, t) - (1.8 if thick else 0) * (np.sin(t * 95) > .2)
    So = sole(a, [(-5, lambda s, t: zf(s, t) + .6, e * .5), (f(.35, 0), lambda s, t: zf(s, t) + .3, e * 1.5), (f(.95, 0), z(.985), e * 1.7), (f(1, 0), z(.72), e * 1.3), (f(.80, 0), z(.62), e * .3), (f(1.02, .1), z(.54), e), (lug, z(.30), e), (lug, z(.06), e), (f(.7, -.6), z(0), e * .8)])
    hz = 6.5 if thick else 17.0
    He = block(a, .245, [(-1.5, hz + 2, e), (1.0, hz, e), (1.1, hz * .55, e), (.7, hz * .48, e * .4), (1.1, hz * .42, e), (1.2, 1., e * .7), (.4, 0, e * .5)])
    (V, Q), C = vamp(a, .385, col, seed, n=26, m=11, crease=((.585, .7), (.62, 1.3), (.665, .8)))
    cuts = [lambda v: .150 + .010 * v, lambda v: .335 - .035 * v]

    def pq(G, T, th, v, k, r):
        m = (k == 1) & (r > 0)
        return np.where(m[:, None], el * (1 + .5 * np.sin(T * 700))[:, None], np.array(col) * (1 - .35 * np.exp(-(np.minimum(np.abs(T - cuts[0](v)), np.abs(T - cuts[1](v))) / .004) ** 2) * (v > .3))[:, None]), -.9 * m

    front = lambda v: float(cr(v, [0, .3, .6, .85, 1], [.455, .450, .430, .405, .395]))
    (V2, Q2), C2 = quarter(a, lambda g, t: 97., front, col, (.05, .035, .025), panel=pq, cuts=cuts, rows=(.36,), edge=.55)
    (V3, Q3), C3 = shaft(p, col, (.05, .035, .025), top=150., seed=seed, bulge=.6)
    return [("shoes_leather", "shoes", *join((V, Q, C), (V2, Q2, C2), (V3, Q3, C3))), ("shoes_rubber", None, *join(So, He))]


HIKE = dict(RUN, zf=[(0, 38), (.10, 37), (.25, 35), (.40, 31), (.55, 27.5), (.70, 26), (.82, 27), (.92, 30), (1, 35)],
            top=[(0, 128), (.28, 126), (.34, 119), (.42, 107), (.50, 96), (.58, 86), (.66, 78.5), (.74, 73.5), (.82, 69.5), (.90, 66), (.96, 64), (1, 62)])


def hiker(p, sg, seed):
    """walking boot: greased leather, rubber round the toe, padded collar, coarse sole, two-coloured laces"""
    col = leathers(seed // 2, [(.070, .036, .015), (.030, .026, .022), (.105, .058, .024), (.022, .017, .013), (.052, .046, .036)])
    rub, lin = np.array((.016, .0155, .015)), (.020, .020, .021)
    a = Last(**HIKE, wide=wide_of(p) * 1.03, over=2.5, tip=.84)
    zf = lambda s, t: a.f("zf", t)
    ground = lambda s, t: cr(t, [0, .035, .09, .30, .33, .43, .46, .76, .88, 1], [6, 2, 0, 0, 5, 5, 0, 0, 5.0, 15])
    z = lambda k: (lambda s, t: ground(s, t) + (zf(s, t) - ground(s, t)) * k)
    lug = lambda d: (lambda s, t: 3.6 - d * (np.sin(t * 88 + (s > 0) * 1.2) > .35))
    f = lambda d: (lambda s, t: d + 0 * t)
    mi = np.array((.055, .050, .043)) if seed // 2 % 2 else rub * 1.25
    So = sole(a, [(-5, lambda s, t: zf(s, t) - .5, rub * .5), (f(1.4), lambda s, t: zf(s, t) + .8, rub), (f(2.8), z(.93), rub * 1.1), (f(3.0), z(.74), mi), (f(2.0), z(.69), rub * .4), (f(3.2), z(.63), mi), (f(3.4), z(.42), mi * .85), (lug(2.6), z(.37), rub), (lug(2.6), z(.03), rub), (f(.4), z(0), rub * .8)])
    (V, Q), C = vamp(a, .46, col, seed, cap=.855, capline=lambda x: -.05 * np.abs(x) ** 1.8, side=.20, capcol=rub * 1.3, step=1.2, crease=((.600, .9), (.645, 1.3)), dents=.8, n=22, m=11, dark=.5)
    cuts = [lambda v: .165 + .040 * v, lambda v: .34 + .03 * v]
    c0 = np.array(col, float)

    def pq(G, T, th, v, k, r):
        m = (k == 0) | (k == 2)
        ln = sum(np.abs(T - np.array(q(v))) < .0035 for q in cuts) > 0
        K = np.where((r > 0)[:, None] & (T < .34)[:, None], np.array(lin) * 1.2, np.where(m[:, None], c0 * .92, c0)) if np.ndim(r) else (np.where((T < .34)[:, None], np.array(lin) * 1.2, c0) if r > 0 else np.where(m[:, None], c0 * .92, c0))
        return K * (1 - .5 * (ln & ~m))[:, None], .9 * m

    top = lambda g, t: float(cr(t, [0, .05, .12, .20, .27, .33, .40, 1], [100, 100, 99, 99, 102, 108, 116, 116]))
    front = lambda v: float(cr(v, [0, .3, .6, .85, 1], [.52, .525, .54, .565, .59]))
    (V2, Q2), C2 = quarter(a, top, front, col, lin, gap=([.355, .42, .58, .62], [17, 11, 9, 8]), panel=pq, soft=2.0, inside=16., off=1.5, cuts=cuts, rows=(.80,))
    (V3, Q3), C3 = tongue(a, .335, .61, 22, shade(lin, 1.3), up=10, thick=5.0, off=.8)
    (V6, Q6), C6 = shaft(p, c0, lin, top=142., seed=seed, bulge=1.0, rim=5., low=88.)
    lace = [(.21, .13, .035), (.05, .048, .045), (.16, .03, .022), (.12, .105, .08)][seed // 2 % 4]
    (V4, Q4), C4 = laces(a, [.400, .440, .480, .520, .560], 17.0, lace, seed + 5, r=1.9, off=3.2, bow=1.0)
    return [("shoes_suede", "shoes", *join((V, Q, C), (V2, Q2, C2), (V3, Q3, C3), (V6, Q6, C6))), ("shoes_rubber", None, *So), ("shoes_lace", None, V4, Q4, C4)]


def welly(p, sg, seed):
    """rubber boot: one skin of rubber, band round the foot, coarse sole"""
    col = np.array(leathers(seed // 2, [(.150, .100, .010), (.012, .035, .022), (.014, .022, .045)]))
    a = Last(**HIKE, wide=wide_of(p) * 1.03, over=1.5, tip=.84)
    zf = lambda s, t: a.f("zf", t)
    ground = lambda s, t: cr(t, [0, .035, .09, .28, .32, .43, .47, .76, .88, 1], [6, 2, 0, 0, 7, 7, 0, 0, 4.0, 12])
    z = lambda k: (lambda s, t: ground(s, t) + (zf(s, t) - ground(s, t)) * k)
    f = lambda d: (lambda s, t: d + 0 * t)
    lug = lambda s, t: 2.6 - 1.8 * (np.sin(t * 100) > .35)
    So = sole(a, [(-5, lambda s, t: zf(s, t) + 5, col * .5), (f(.6), lambda s, t: zf(s, t) + 6, col * .7), (f(2.0), lambda s, t: zf(s, t) + 5, col), (f(2.4), z(.85), col), (f(2.6), z(.52), col), (f(1.4), z(.47), col * .5), (lug, z(.42), col * .75), (lug, z(.03), col * .6), (f(.4), z(0), col * .5)])
    (V, Q), C = vamp(a, .385, col, seed, n=24, m=11, crease=((.60, .9), (.655, .7)), dents=.4)
    front = lambda v: float(cr(v, [0, .3, .6, .85, 1], [.455, .450, .430, .405, .395]))
    (V2, Q2), C2 = quarter(a, lambda g, t: 97., front, col, (.03, .03, .03), edge=.95)
    (V3, Q3), C3 = shaft(p, col, (.03, .03, .03), top=175., seed=seed, bulge=.8, wrinkle=1.6)
    return [("shoes_gum", "shoes", *join((V, Q, C), (V2, Q2, C2), (V3, Q3, C3), So))]


def second(p, sg, seed):
    """the darker trainer with a pale sole and gum under it"""
    A = [dict(mesh=(.030, .032, .038), over=(.017, .018, .021), heel=(.30, .28, .24), mid=(.40, .375, .325), out=(.16, .085, .035), lace=(.36, .34, .30)),
         dict(mesh=(.045, .055, .040), over=(.105, .080, .050), heel=(.040, .045, .035), mid=(.30, .27, .22), out=(.022, .021, .020), lace=(.10, .09, .07)),
         dict(mesh=(.020, .030, .062), over=(.014, .019, .036), heel=(.17, .055, .016), mid=(.42, .40, .36), out=(.16, .085, .035), lace=(.030, .036, .055)),
         dict(mesh=(.014, .014, .015), over=(.011, .011, .012), heel=(.05, .05, .052), mid=(.020, .020, .021), out=(.014, .014, .014), lace=(.022, .022, .023))]
    return runner(p, sg, seed, **A[seed // 2 % 4])


def first(p, sg, seed):
    """the pale trainer; P2 keeps her colours"""
    A = [dict(), dict(mesh=(.30, .29, .27), over=(.40, .385, .35), heel=(.030, .060, .045)), dict(mesh=(.115, .118, .125), over=(.060, .062, .068), heel=(.17, .16, .14)), dict(mesh=(.19, .165, .125), over=(.125, .085, .048), heel=(.030, .036, .060))]
    return runner(p, sg, seed, **({} if seed // 2 == 102 else A[seed // 2 % 4]))


def derby(p, sg, seed):
    """lace-up in the leather of this person: P1 keeps the brown"""
    A = [((.020, .0105, .006), (.010, .006, .004)), ((.0085, .0080, .0080), (.007, .0065, .006)), ((.048, .021, .0085), (.014, .008, .005)), ((.014, .0075, .0055), (.008, .006, .005))]
    c, e = A[0] if seed // 2 == 101 else A[seed // 2 % 4]
    return laceup(p, sg, seed, col=c, edge=e)


KIND = {"leather laceup": derby, "sneaker": first, "sneaker 2": second, "ankle boot": chelsea, "walking boot": hiker, "rubber boot": welly}


def place(p, side, V, Q):
    """mm of the last -> metres on the ground under the foot of this person; the toes turn out a little"""
    k, S = p["H"] / 1.78, B0.skeleton(p)
    n = "Left" if side < 0 else "Right"
    f = k * .2935 / 300
    X = V * f
    X[:, 1] -= .0675 * k
    a = math.radians(3.0)
    X = np.stack([X[:, 0] * math.cos(a) + X[:, 1] * math.sin(a), -X[:, 0] * math.sin(a) + X[:, 1] * math.cos(a), X[:, 2]], 1)
    if side < 0:
        X[:, 0] *= -1
        Q = Q[:, ::-1]
        t = Q[:, 0] == Q[:, 1]                                               # a triangle repeats its LAST number
        Q[t] = Q[t][:, [1, 2, 3, 0]]
    X[:, :2] += S[J[n + "Foot"]][:2]
    y = (X[:, 1] - S[J[n + "Foot"]][1]) / k
    W = np.zeros((len(X), len(JN)))
    t = ss(.108, .162, y)
    W[:, J[n + "ToeBase"]], W[:, J[n + "Foot"]] = t, 1 - t
    if X[:, 2].max() > .13 * k:                                              # shafts go with the lower leg
        s = ss(.085 * k, .15 * k, X[:, 2]) * (1 - t)
        W[:, J[n + "Foot"]] -= s
        W[:, J[n + "Leg"]] += s
    return X, Q.copy(), W


def pair(p):
    """both shoes of a person as pieces of INTERFACE.md"""
    out = []
    make = KIND.get(p["shoes"]) or KIND["sneaker" if "sneaker" in str(p["shoes"]) else "leather laceup"]
    for side in (-1, 1):
        for mat, tint, V, Q, C in make(p, side, int(p["seed"]) * 2 + (side > 0)):
            X, q, W = place(p, side, np.asarray(V, float), np.asarray(Q))
            out.append(dict(V=X, Q=q, mat=mat, col=np.c_[np.clip(C, .001, 1), np.ones(len(X))], W=W, tint=tint, name=mat))
    return out


# ---------------------------------------------------------------- materials (only inside Blender)
def _mat(kind):
    from people.stuff import N
    g = N("shoes_" + kind)
    col = g.attr("col").outputs["Color"]
    rest = g.attr("rest").outputs["Vector"]
    seed = g.n("Attribute", dict(attribute_type="OBJECT", attribute_name="seed")).outputs["Fac"]
    at = g.n("VectorMath", dict(operation="ADD"), i0=rest, i1=g.n("CombineXYZ", None, X=seed, Y=seed, Z=0.0).outputs[0]).outputs[0]
    z = g.n("SeparateXYZ", None, Vector=rest).outputs[2]
    up = g.n("SeparateXYZ", None, Vector=g.n("NewGeometry").outputs["Normal"]).outputs[2]
    big, mid, fine = g.noise(at, 22, 4), g.noise(at, 90, 4, .62), g.noise(at, 700, 3)
    low = g.math("ADD", z, g.math("MULTIPLY", g.math("SUBTRACT", big, .5), .030))            # wavy height: water and dirt climb unevenly
    k = dict(leather=dict(rain=.7, r=.42, dark=.70, coat=.30, sheen=.0, bump=.10, dirt=.30, var=.14, spec=.5), suede=dict(rain=.45, r=.88, dark=.58, coat=.0, sheen=.25, bump=.35, dirt=.40, var=.20, spec=.3),
             rubber=dict(rain=.3, r=.58, dark=.62, coat=.0, sheen=.0, bump=.10, dirt=.55, var=.18, spec=.45), lace=dict(rain=.2, r=.85, dark=.6, coat=.0, sheen=.1, bump=.3, dirt=.2, var=.4, spec=.3), gum=dict(rain=.8, r=.34, dark=.80, coat=.45, sheen=.0, bump=.06, dirt=.45, var=.10, spec=.5), sock=dict(rain=0., r=.92, dark=.7, coat=.0, sheen=.2, bump=.3, dirt=0., var=.2, spec=.2))[kind]
    wet = g.math("MAXIMUM", g.ramp(low, .034, .012), g.math("MULTIPLY", g.ramp(up, .45, .95), g.ramp(g.math("ADD", g.math("MULTIPLY", mid, .5), g.math("MULTIPLY", big, .5)), .47, .66, 0., k["rain"])), clamp=True)
    dirt = g.math("MULTIPLY", g.ramp(low, .060, .008), g.ramp(mid, .35, .70), clamp=True)
    c = g.mixc(1.0, col, g.n("CombineColor", None, Red=g.ramp(big, .3, .7, 1 - k["var"], 1 + k["var"] * .6), Green=g.ramp(big, .3, .7, 1 - k["var"], 1 + k["var"] * .55), Blue=g.ramp(big, .3, .7, 1 - k["var"], 1 + k["var"] * .5)).outputs[0], "MULTIPLY")
    c = g.mixc(g.math("MULTIPLY", dirt, k["dirt"]), c, (.030, .026, .021, 1))
    c = g.mixc(g.math("MULTIPLY", wet, 1 - k["dark"]), c, (0, 0, 0, 1))
    r = g.math("ADD", k["r"], g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .30))
    r = g.n("Mix", None, i0=g.math("MULTIPLY", wet, .8), i2=r, i3=.16).outputs[0]
    b = g.n("Bump", None, Height=g.math("ADD", fine, g.math("MULTIPLY", mid, 1.5)), Strength=k["bump"], Distance=.0010)
    p = g.n("BsdfPrincipled", None, Base_Color=c, Roughness=r, Normal=b.outputs[0], Specular_IOR_Level=k["spec"], Coat_Weight=k["coat"], Coat_Roughness=.16, Sheen_Weight=k["sheen"], Sheen_Roughness=.4)
    return g.done(p.outputs[0])


MATS = {"shoes_" + n: (lambda n=n: _mat(n)) for n in ("leather", "suede", "rubber", "gum", "lace", "sock")}


if __name__ == "__main__":
    from crowd2 import cast2
    for i in sys.argv[1:] or ["n01"]:
        L = pair(cast2.CAST[i])
        print(i, cast2.CAST[i]["shoes"], sum(len(q["V"]) for q in L), "points", {q["mat"]: len(q["V"]) for q in L[:len(L) // 2]}, "box", np.concatenate([q["V"] for q in L]).min(0).round(3), np.concatenate([q["V"] for q in L]).max(0).round(3))
