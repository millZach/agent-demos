"""Heron only: curved armour plates over a dark skeleton, rust drips, hubs, rams, hoses.

A Form is a soft limb or body shape along local x. plate() cuts one armour plate out of it: any four-sided
patch with arched ends, real thickness, a rolled rim, rivets, slight dents, and rust running down from some
rivets in the true downward direction."""
import math

import bpy
import numpy as np

import kit
from kit import Kit, Part, V, euler, frame, unit
from heron_mat import REMAP

X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)

_perm = np.concatenate([np.random.default_rng(21).permutation(256)] * 3)
_val = np.random.default_rng(22).uniform(-1, 1, 256)


def noise3(P, f, s=0):
    """Smooth random numbers -1..1 at points P (..., 3), f = waves per metre."""
    Q = np.asarray(P, float) * f + 700. + s * 19.7
    i = np.floor(Q).astype(int)
    t = Q - i
    t = t * t * (3 - 2 * t)
    i &= 255
    o = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                o = o + w * _val[_perm[_perm[_perm[i[..., 0] + a] + i[..., 1] + b] + i[..., 2] + c]]
    return o


def pchip(x, y):
    """Smooth curve through points without overshoot."""
    x, y = np.asarray(x, float), np.broadcast_to(np.asarray(y, float), np.shape(x)).astype(float)
    if len(x) < 2:
        return lambda q: np.full(np.shape(q), y[0])
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), [d[-1]]])

    def f(q):
        q = np.asarray(q, float)
        i = np.clip(np.searchsorted(x, q, 'right') - 1, 0, len(x) - 2)
        t = np.clip((q - x[i]) / h[i], -.25, 1.25)
        return (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]
    return f


class Form:
    """Half sizes along x: yp, yn (towards +y, -y), zp, zn (+z, -z), centre cy, cz; e = 2 round .. 6 boxy.
    Call with u in degrees (0 = +y, 90 = +z, 180 = -y, 270 = -z) and v = x."""
    def __init__(s, xs, yp, zp, yn=None, zn=None, cy=0., cz=0., e=2.5):
        yn, zn = yp if yn is None else yn, zp if zn is None else zn
        s.x0, s.x1 = xs[0], xs[-1]
        s.f = [pchip(xs, q) for q in (yp, yn, zp, zn, cy, cz)]
        s.e = e

    def __call__(s, u, v, off=0.):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        a = np.radians(u)
        c, k = np.cos(a), np.sin(a)
        yp, yn, zp, zn, cy, cz = (f(v) for f in s.f)
        q = 2. / s.e
        y = np.sign(c) * np.abs(c) ** q * (np.where(c > 0, yp, yn) + off)
        z = np.sign(k) * np.abs(k) ** q * (np.where(k > 0, zp, zn) + off)
        return np.stack([v, cy + y, cz + z], -1)

    def mid(s, v):
        return np.stack([v, s.f[4](v), s.f[5](v)], -1)


class Dome:
    """Ellipsoid cap. u = degrees round the axis x (0 = +y, 90 = +z), v = degrees from the pole (+x)."""
    def __init__(s, c, r, e=2.0):
        s.c, s.r = V(c), V(r) if np.ndim(r) else V(r, r, r)

    def __call__(s, u, v, off=0.):
        u, v = np.broadcast_arrays(np.radians(np.asarray(u, float)), np.radians(np.asarray(v, float)))
        d = np.stack([np.cos(v), np.sin(v) * np.cos(u), np.sin(v) * np.sin(u)], -1)
        return s.c + d * (s.r + off)

    def mid(s, v):
        return np.broadcast_to(s.c, np.shape(v) + (3,))


class HPart(Part):
    fine = False

    def __init__(s, kit_, name, fine=False):
        super().__init__(kit_, name)
        s.fine, s.down, s.drip = fine, V(0, 0, -1), []

    def add(s, P, F, mat='paint', smooth=False):
        if s.fine and mat == 'steel':
            mat = 'her_mach'
        mat = REMAP.get(mat, mat)
        if s.fine and mat == 'her_paint':
            mat = 'her_close'
        return super().add(P, F, mat, smooth)

    def grid(s, G, mat='paint', flip=False, closed=False, smooth=True):
        """Surface through a (n, m, 3) grid, outside where d/dn x d/dm points."""
        n, m = G.shape[:2]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing='ij')
        k = (j + 1) % m
        Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4)
        if flip:
            Q = Q[:, ::-1]
        return s.add(G.reshape(-1, 3), [tuple(q) for q in Q.tolist()], mat, smooth)

    def done(s, joint=None, smooth_angle=35):
        ob = super().done(joint, smooth_angle)
        if s.drip:
            s.kit.drips.append((s.name, joint, s.drip))
        return ob


class HKit(Kit):
    def __init__(s, seed, prefix):
        super().__init__(seed, prefix)
        s.rams, s.drips = {}, []

    def part(s, name, fine=False):
        return HPart(s, name, fine)

    def anchor(s, name, at, joint, z=(0, 0, 1), x=None):
        """An empty without an axle, to hang things on."""
        return s.joint(name, at, z, joint, x)

    def write_drips(s):
        """All rust runs, one object per part, slightly above the paint."""
        for name, joint, D in s.drips:
            p = HPart(s, name + '_drips')
            uv = []
            for P, W in D:                                       # P (n, 2, 3) left and right edge, W (n, 2, 3) = across, along, seed
                n = len(P)
                p.add(P.reshape(-1, 3), [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], 'her_drip', True)
                uv.append(W.reshape(-1, 3))
            p.drip = []
            ob = Part.done(p, joint)
            a = ob.data.attributes.new('duv', 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', np.concatenate(uv).astype('f').ravel())
            ob.visible_shadow = False
        s.drips = []


class at:
    """with at(p, o, R): everything built inside is in local coordinates, columns of R = local axes."""
    def __init__(s, p, o=(0, 0, 0), R=None):
        s.p, s.o, s.R = p, V(o), np.eye(3) if R is None else np.asarray(R, float)

    def __enter__(s):
        p = s.p
        s.i, s.j, s.d = len(p.P), len(p.F), len(p.drip)
        s.down, p.down = p.down, s.R.T @ p.down
        return p

    def __exit__(s, *_):
        p = s.p
        p.down = s.down
        for k in range(s.i, len(p.P)):
            p.P[k] = p.P[k] @ s.R.T + s.o
        for k in range(s.d, len(p.drip)):
            p.drip[k] = (p.drip[k][0] @ s.R.T + s.o, p.drip[k][1])
        if np.linalg.det(s.R) < 0:
            p.F[s.j:] = [f[::-1] for f in p.F[s.j:]]


def fr(along, side):
    """3x3 with x = along, y = side (made square to it), z = x cross y."""
    a = unit(along)
    s = unit(V(side) - a * (V(side) @ a))
    return np.stack([a, s, np.cross(a, s)], 1)


# ---- rivets --------------------------------------------------------------------------------------
_a = np.arange(7) * 2 * math.pi / 7
_RIV = np.concatenate([np.stack([np.cos(_a) * r, np.sin(_a) * r, np.full(7, h)], 1) for r, h in ((1., -.1), (.95, .28), (.62, .60))] + [[[0, 0, .70]]])
_RF = [(k * 7 + i, k * 7 + (i + 1) % 7, k * 7 + 7 + (i + 1) % 7, k * 7 + 7 + i) for k in range(2) for i in range(7)] + [(14 + i, 14 + (i + 1) % 7, 21) for i in range(7)]


def rivets(p, O, N, r=.03, mat='her_steel'):
    """Dome-head rivets at points O with normals N."""
    O, N = np.atleast_2d(O), np.atleast_2d(N)
    if not len(O):
        return
    a = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    x = np.cross(a, N)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(N, x)
    P = O[:, None] + r * (_RIV[None, :, :1] * x[:, None] + _RIV[None, :, 1:2] * y[:, None] + _RIV[None, :, 2:] * N[:, None])
    p.add(P.reshape(-1, 3), [tuple(i + k * 22 for i in f) for k in range(len(O)) for f in _RF], mat, True)


# ---- the armour plate ----------------------------------------------------------------------------
def plate(p, S, u, v, bow=(0, 0), side=(0, 0), lift=0., t=.10, lip=.020, edge=.11, cell=.34, mat='paint', riv=.52, rr=.030, dent=.014, drip=.30, tuck=0.):
    """One plate cut from the form S.
    u = (a, b) or (a0, b0, a1, b1): edges in degrees at the start and at the end of v = (v0, v1).
    bow = the two ends arch outwards along v by this much; side = the two long sides arch by degrees.
    lift = height over the form, lip = rolled rim, riv = rivet spacing (0 = none), tuck = the far end dips in."""
    ua0, ub0, ua1, ub1 = (*u, *u) if len(u) == 2 else u
    v0, v1 = v

    def uv(a, b):
        f = 4 * b * (1 - b)
        lo, hi = ua0 + (ua1 - ua0) * b + side[0] * f, ub0 + (ub1 - ub0) * b + side[1] * f
        g = 4 * a * (1 - a)
        return lo + (hi - lo) * a, v0 + (v1 - v0) * b + (bow[0] * (1 - b) + bow[1] * b) * g
    base = lambda a, b: S(*uv(a, b))
    q = np.linspace(0, 1, 13)
    Lu = np.linalg.norm(np.diff(base(q, np.full(13, .5)), axis=0), axis=1).sum()
    Lv = np.linalg.norm(np.diff(base(np.full(13, .5), q), axis=0), axis=1).sum()
    c = min(.018, t * .3)
    edge = min(edge, Lu * .22, Lv * .22)

    def ticks(L):
        n = max(2, int(math.ceil((L - 2 * edge) / cell)))
        inner = np.linspace(edge + .016, L - edge - .016, n + 1)
        return np.concatenate([[0, c, edge], inner, [L - edge, L - c, L]]) / L
    A, B = np.meshgrid(ticks(Lu), ticks(Lv), indexing='ij')
    G = base(A, B)

    def normal(a, b):
        e = 1e-3
        a, b = np.clip(a, e, 1 - e), np.clip(b, e, 1 - e)
        da, db = base(a + e, b) - base(a - e, b), base(a, b + e) - base(a, b - e)
        N = np.cross(da, db)
        N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
        return N, da / (2 * e), db / (2 * e)
    N, _, _ = normal(A, B)
    k = tuple(s // 2 for s in A.shape)
    sg = 1. if N[k] @ (G[k] - S.mid(uv(A[k], B[k])[1])) > 0 else -1.
    N = N * sg
    da, db = np.minimum(A, 1 - A) * Lu, np.minimum(B, 1 - B) * Lv

    def height(da, db):
        d = np.minimum(da, db)
        return lift + np.where(d < c * .5, lip - c, np.clip((edge + .016 - d) / .016, 0, 1) * lip)
    h = height(da, db)
    if dent:
        inner = np.clip((np.minimum(da, db) - edge) / .3, 0, 1)
        off = p.kit.rng.uniform(0, 50)
        h = h + inner * dent * (noise3(G + off, .8) + .6 * noise3(G + off, 2.1, 3))
    if tuck:
        h = h - tuck * B ** 2
    T, U = G + N * h[..., None], G + N * (lift - t - (tuck * B ** 2 if tuck else 0.))[..., None] if tuck else G + N * (lift - t)
    p.grid(T, mat, sg < 0)
    p.grid(U, 'paint_dark' if mat.startswith('paint') or mat.startswith('her_') else mat, sg > 0)
    n, m = A.shape
    rim = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
    ri, rj = np.array(rim).T
    W = np.stack([T[ri, rj], U[ri, rj]])
    p.grid(W, mat, sg < 0, closed=True, smooth=False)
    # rivets in the rolled rim
    O, D = [], []
    if riv:
        r0 = edge * .55
        nu, nv = max(2, int(round((Lu - 2 * r0) / riv)) + 1), max(2, int(round((Lv - 2 * r0) / riv)) + 1)
        au, bv = np.linspace(r0 / Lu, 1 - r0 / Lu, nu), np.linspace(r0 / Lv, 1 - r0 / Lv, nv)
        a = np.concatenate([au, au, np.full(nv - 2, r0 / Lu), np.full(nv - 2, 1 - r0 / Lu)])
        b = np.concatenate([np.full(nu, r0 / Lv), np.full(nu, 1 - r0 / Lv), bv[1:-1], bv[1:-1]])
        n_, _, _ = normal(a, b)
        n_ = n_ * sg
        o = base(a, b) + n_ * (lift + lip - (tuck * b ** 2 if tuck else 0.) * np.ones_like(b))[:, None]
        rivets(p, o, n_, rr)
        if drip:
            pick = p.kit.rng.uniform(size=len(a)) < drip
            runs(p, base, normal, height, sg, a[pick], b[pick], Lu, Lv, tuck)
    return base


def runs(p, base, normal, height, sg, a, b, Lu, Lv, tuck, seg=8):
    """Rust that ran down from the points (a, b)."""
    n = len(a)
    if not n:
        return
    rng = p.kit.rng
    L = rng.gamma(2.2, .32, n) + .15
    w0 = rng.uniform(.022, .055, n)
    seed = rng.uniform(0, 100, n)
    a, b = a.copy(), b.copy()
    alive = np.ones(n, bool)
    rows, ok = [], []
    for i in range(seg + 1):
        N, Ta, Tb = normal(a, b)
        g = p.down - N * (N @ p.down)[:, None]
        s = np.linalg.norm(g, axis=1)
        alive &= s > .30
        g = g / np.maximum(s, 1e-6)[:, None]
        side = np.cross(N, g)
        w = w0 * (1. - .45 * i / seg) * (1 if i else .8)
        d = np.minimum(np.minimum(a, 1 - a) * Lu, np.minimum(b, 1 - b) * Lv)
        o = base(a, b) + N * (sg * (height(np.minimum(a, 1 - a) * Lu, np.minimum(b, 1 - b) * Lv) + .004 - (tuck * b ** 2 if tuck else 0.)))[:, None]
        rows.append(np.stack([o - side * w[:, None], o + side * w[:, None]], 1))
        ok.append(alive & (d > .012))
        # step down the surface: solve Ta*da + Tb*db = g*step
        st = (L / seg)[:, None] * g
        aa, bb, ab = (Ta * Ta).sum(1), (Tb * Tb).sum(1), (Ta * Tb).sum(1)
        ra, rb = (Ta * st).sum(1), (Tb * st).sum(1)
        det = np.maximum(aa * bb - ab * ab, 1e-9)
        a, b = np.clip(a + (bb * ra - ab * rb) / det, .001, .999), np.clip(b + (aa * rb - ab * ra) / det, .001, .999)
    R, K_ = np.stack(rows, 1), np.stack(ok, 1)                    # (n, seg+1, 2, 3)
    for i in range(n):
        m = seg + 1 if K_[i].all() else int(np.argmin(K_[i]))
        if m >= 3:
            y = np.arange(m) / seg
            W = np.zeros((m, 2, 3))
            W[:, 0, 0], W[:, 1, 0], W[:, :, 1], W[:, :, 2] = -1, 1, y[:, None], seed[i]
            p.drip.append((R[i, :m], W))


# ---- solids --------------------------------------------------------------------------------------
def solid(p, S, v0, v1, off=0., mat='dark', nu=28, nv=8, smooth=True):
    """Closed body following the form."""
    vs = np.linspace(v0, v1, nv)
    G = np.stack([S(np.arange(nu) * 360. / nu, np.full(nu, q), off) for q in vs])
    p.grid(G, mat, True, closed=True, smooth=smooth)
    m = nu
    p.add(G[0], [tuple(range(m - 1, -1, -1))], mat)
    p.add(G[-1], [tuple(range(m))], mat)


def octa(w, h, k, cy=0., cz=0.):
    """Corners of a box w, h (half sizes) with cut corners k, counter-clockwise about +x, as (y, z)."""
    k = min(k, w * .95, h * .95)
    return np.array([(w, -h + k), (w, h - k), (w - k, h), (-w + k, h), (-w, h - k), (-w, -h + k), (-w + k, -h), (w - k, -h)]) + (cy, cz)


def core(p, secs, mat='dark'):
    """Closed solid through sections [(x, corners (n, 2)), ...]."""
    n = len(secs[0][1])
    P, F = [], []
    for x, q in secs:
        P.append(np.column_stack([np.full(n, x), np.asarray(q, float)]))
    for i in range(len(secs) - 1):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n - 1, -1, -1)), tuple(range((len(secs) - 1) * n, len(secs) * n))]
    p.add(np.concatenate(P), F, mat)


def pin(p, c, axis, r, w, bolts=8, mat='steel', br=.03, cap=True):
    """Axle through c with stepped caps and a bolt circle on both ends. w = full width."""
    ax = unit(axis)
    a, b = V(c) - ax * w / 2, V(c) + ax * w / 2
    p.cyl(a, b, r, 36, min(.03, r * .12), mat)
    if cap:
        for e, n in ((a, -ax), (b, ax)):
            p.cyl(e, e + n * .10 * r, r * .72, 32, r * .04, mat)
            p.cyl(e + n * .1 * r, e + n * .26 * r, r * .30, 6, r * .05, mat)
            if bolts:
                p.bolt_ring(e + n * .1 * r, n, r * .54, bolts, br, mat)


def hub(p, c, axis, r, w, bolts=10, br=.03, mat='paint', ends=(-1, 1)):
    """Big round joint as in the picture: painted drum, dark groove, steel boss with bolts."""
    ax = unit(axis)
    c = V(c)
    p.cyl(c - ax * w * .46, c + ax * w * .46, r * .80, 40, .02, 'dark')
    for s in ends:
        n = ax * s
        o = c + n * w / 2
        p.lathe(o, n, [(-.34 * w if len(ends) == 2 else -.6 * w, r * .97), (-.05, r), (-.05, r), (0, r - .05), (0, r - .05), (0, r * .80), (0, r * .80), (-.03, r * .77), (-.03, r * .77), (-.13, r * .75)], 56, mat)
        p.lathe(o, n, [(-.13, r * .76), (-.13, r * .50)], 48, 'dark')
        p.lathe(o, n, [(-.13, r * .56), (-.02, r * .54), (-.02, r * .54), (0, r * .50), (0, r * .50), (0, r * .24), (0, r * .24), (.07, r * .22), (.07, r * .22), (.09, r * .17), (.09, r * .17), (.09, 0)], 40, 'steel')
        p.bolt_ring(o, n, r * .38, bolts, br)
        p.bolt_ring(o, n, r * .885, bolts * 2, br * .7)


def cheeks(p, c, axis, r, w, t, toward, reach, h, mat='paint', bolts=0, br=.03, ch=.02):
    """Two fork plates round an axle at c. Inner width w, thickness t, running 'reach' towards 'toward'."""
    ax, d = unit(axis), unit(toward)
    n = np.cross(ax, d)
    for s in (-1, 1):
        o = V(c) + ax * s * (w / 2 + t)
        a = np.radians(np.linspace(90, 270, 15))
        pts = [o + (d * math.cos(q) + n * math.sin(q)) * r for q in a] + [o + d * reach - n * h / 2, o + d * reach + n * h / 2]
        N = sum(np.cross(pts[i] - pts[0], pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1))
        p.plate(pts[::-1] if N @ (ax * s) < 0 else pts, t, min(ch, t * .3), mat)
        if bolts:
            p.bolt_ring(o, ax * s, r * .84, bolts, br)


def slew(p, c, axis, r, h, n=24, br=.04, mat='steel'):
    """Turntable bearing: two flanges with a dark gap, bolted all round."""
    ax = unit(axis)
    for s in (-1, 1):
        p.ring(V(c) + ax * s * h * .29, ax, r, r * .6, h * .42, 56, .015, mat)
        p.bolt_ring(V(c) + ax * s * h * .5, ax * s, r * .9, n, br)
    p.cyl(V(c) - ax * h * .3, V(c) + ax * h * .3, r * .93, 40, .01, 'dark')


def bones(p, x0, x1, w0, w1, h0, h1, rods=3, disks=5, seed=0, hoses=3):
    """The dark frame inside a limb: box spine, bulkheads, rods and hoses. Shows wherever plates leave a gap."""
    rng = np.random.default_rng(seed + 77)
    core(p, [(x0, octa(w0 * .42, h0 * .45, .06)), ((x0 + x1) / 2, octa((w0 + w1) * .21, (h0 + h1) * .22, .06)), (x1, octa(w1 * .42, h1 * .45, .06))], 'steel')
    for i in range(disks):
        f = (i + .5) / disks
        w, h = w0 + (w1 - w0) * f, h0 + (h1 - h0) * f
        x = x0 + (x1 - x0) * f
        core(p, [(x - .035, octa(w * .86, h * .86, w * .3)), (x + .035, octa(w * .86, h * .86, w * .3))], 'paint_dark')
    for i in range(rods):
        a = 2 * math.pi * (i + .25) / rods + rng.uniform(-.2, .2)
        c, s = math.cos(a) * .70, math.sin(a) * .70
        A, B = V(x0, w0 * c, h0 * s), V(x1, w1 * c, h1 * s)
        r = .085 * (w0 + w1) / 1.6
        p.cyl(A, B, r, 14, .01, 'steel')
        for f in (.12, .5, .88):
            p.cyl(A + (B - A) * (f - .02), A + (B - A) * (f + .02), r * 1.45, 14, .01, 'paint_dark')
    for i in range(hoses):
        a = rng.uniform(0, 2 * math.pi)
        pts = []
        for f in np.linspace(.02, .98, 7):
            q = a + rng.uniform(-.35, .35)
            pts.append(V(x0 + (x1 - x0) * f, (w0 + (w1 - w0) * f) * .80 * math.cos(q), (h0 + (h1 - h0) * f) * .80 * math.sin(q)))
        p.cable(pts, rng.uniform(.025, .05), 7, 'rubber', 4)


def rail(p, pts, h=1.05, step=1.5, r=.022, up=(0, 0, 1), closed=False):
    """Handrail along a polyline (points on the deck edge)."""
    pts = [V(q) for q in pts]
    up = unit(up)
    if closed:
        pts = pts + [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a)
        for k in (.5, 1.):
            p.cyl(a + up * h * k, b + up * h * k, r, 8, .003, 'steel')
        n = max(1, int(round(L / step)))
        for i in range(n + 1):
            q = a + (b - a) * i / n
            p.cyl(q, q + up * h, r * 1.05, 8, .003, 'steel')


def hatch(p, c, n, up, w=.62, h=.8, mat='paint'):
    """Man-size inspection hatch: frame, door, hinges, two dogs and a grab bar."""
    n = unit(n)
    up = unit(V(up) - n * (V(up) @ n))
    R = np.stack([np.cross(up, n), up, n], 1)
    with at(p, c, R):
        p.box((0, 0, .015), (w + .16, h + .16, .05), None, .012, mat)
        p.box((0, 0, .055), (w, h, .045), None, .02, mat)
        O = [(sx * (w / 2 + .045), y, .04) for sx in (-1, 1) for y in np.linspace(-h / 2, h / 2, 5)]
        rivets(p, np.array(O), np.tile([0, 0, 1.], (len(O), 1)), .014)
        for s in (-1, 1):
            p.cyl((-w / 2 - .01, s * h * .3 - .07, .07), (-w / 2 - .01, s * h * .3 + .07, .07), .022, 10, .004)
            p.box((-w / 2 + .07, s * h * .3, .082), (.16, .05, .012), None, .003, 'steel')
            p.box((w / 2 - .03, s * h * .3, .088), (.13, .035, .025), None, .006, 'steel')
        p.cable([(-.12 * w, -h * .12, .07), (-.12 * w, -h * .12, .125), (.22 * w, -h * .12, .125), (.22 * w, -h * .12, .07)], .009, 6, 'steel', 4)


def rungs(p, S, u, v0, v1, w=.40, lift=.02, step=.30, r=.013):
    """Climbing irons welded onto a form: real spacing, so they show the size."""
    n = int((v1 - v0) / step)
    for i in range(n + 1):
        v = v0 + (v1 - v0) * i / n
        o = S(u, v, lift)
        N = unit(S(u, v, .1) - S(u, v, 0.))
        A = unit(S(u, v + .05) - S(u, v - .05))
        s = np.cross(N, A) * w / 2
        p.cable([o - s, o - s + N * .13, o + s + N * .13, o + s], r, 6, 'steel', 3)


def lug(p, c, n, side, s=.16, mat='steel'):
    """Lifting eye on a foot plate."""
    n = unit(n)
    side = unit(V(side) - n * (V(side) @ n))
    R = np.stack([side, np.cross(n, side), n], 1)
    p.box(V(c) + n * s * .1, (s * 1.5, s * 1.1, s * .2), R, s * .05, mat)
    p.ring(V(c) + n * s * .75, R[:, 1], s * .62, s * .34, s * .3, 20, s * .05, mat)


# ---- things that move ----------------------------------------------------------------------------
def ram(K, name, a, ja, b, jb, r=.12, lb=.50, lr=.64, mat='paint_dark', hose=True, lm=0.):
    """Hydraulic cylinder between a (joint ja) and b (joint jb), both ends aim at each other.
    lb, lr = length of barrel and rod as a share of the rest length; lm > 0 adds a middle tube (telescope)."""
    a, b = V(a), V(b)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    ends = []
    for q, j, w in ((a, ja, d), (b, jb, -d)):
        nm = f'{name}_{"ab"[len(ends)]}'
        K.joint(nm + '_pin', q, parent=j)
        K.joint(nm, q, axis=w, parent=j)
        ends.append(nm)
    for me_, other in ((ends[0], ends[1]), (ends[1], ends[0])):
        c = K.joints[me_].constraints.new('DAMPED_TRACK')
        c.target, c.track_axis = K.joints[other + '_pin'], 'TRACK_Z'
    side = frame(d)[:, 0]
    up = frame(d)[:, 1]
    if lm:                                                        # the middle tube floats half way between both ends
        m = K.joint(name + '_mid', a, axis=d, parent=ja)
        for o, f in ((ends[0], 1.), (ends[1], .5)):
            c = m.constraints.new('COPY_LOCATION')
            c.target, c.influence = K.joints[o + '_pin'], f
        c = m.constraints.new('DAMPED_TRACK')
        c.target, c.track_axis = K.joints[ends[1] + '_pin'], 'TRACK_Z'
        p = K.part(name + '_sleeve')
        p.cyl(a - d * L * lm / 2, a + d * L * lm / 2, r * .80, 24, .004, 'chrome')
        p.ring(a + d * (L * lm / 2 - r * .3), d, r * .98, r * .4, r * .5, 24, r * .06, 'steel')
        p.done(name + '_mid')
    p = K.part(name + '_barrel')
    p.cyl(a + d * r * .8, a + d * L * lb, r, 28, .015, mat)
    for t in (r * 1.4, L * lb - r * .35):
        p.ring(a + d * t, d, r * 1.2, r * .5, r * .55, 28, r * .08, 'steel')
    p.bolt_ring(a + d * (L * lb - r * .07), d, r * .95, 8, r * .11)
    p.cyl(a - side * r * .8, a + side * r * .8, r * .72, 20, .01, 'steel')
    if hose:
        p.cable([a + d * r * 2.2 + up * r, a + d * r * 2.6 + up * r * 1.5, a + d * L * lb * .5 + up * r * 1.42, a + d * (L * lb - r * 1.6) + up * r * 1.5, a + d * (L * lb - r * 1.2) + up * r * .9], r * .13)
    p.done(ends[0])
    p = K.part(name + '_rod')
    p.cyl(b - d * r * .5, b - d * L * lr, r * .56, 24, .004, 'chrome')
    p.cyl(b - d * r * .6, b - d * r * 1.5, r * .72, 20, .008, 'steel')
    p.cyl(b - side * r * .7, b + side * r * .7, r * .66, 20, .01, 'steel')
    p.done(ends[1])
    K.rams[name] = (float(L), float(lb * L), float(lr * L), float(lm * L), float(r))


def hose(K, name, a, ja, da, b, jb, db, r=.03, mat='her_hose'):
    """Flexible hose between two joints, leaving along da and arriving along db (vector length = stiffness)."""
    cu = bpy.data.curves.new(f'{K.prefix}_{name}', 'CURVE')
    cu.dimensions, cu.resolution_u, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', 14, r, 3, True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(1)
    for bp, q, h in ((sp.bezier_points[0], a, V(da)), (sp.bezier_points[1], b, V(db))):
        bp.handle_left_type = bp.handle_right_type = 'FREE'
        bp.co = V(q)
        bp.handle_left, bp.handle_right = V(q) - h, V(q) + h
    cu.materials.append(kit.material(mat))
    ob = bpy.data.objects.new(f'{K.prefix}_{name}', cu)
    K.col.objects.link(ob)
    ob.parent = K.root
    for i, j in ((0, ja), (1, jb)):
        m = ob.modifiers.new(j, 'HOOK')
        m.object = K.joints[j]
        m.vertex_indices_set([i * 3, i * 3 + 1, i * 3 + 2])
        m.matrix_inverse = K.at[j].inverted()
    K.parts[name] = ob
