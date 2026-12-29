"""Geometry generators for the village: stones, slates, planks, poles, ropes, moss, leaves.

Everything is numpy, collected in a Geo and written as one mesh. Each mesh carries
  uv   (corner, metres in the piece's own plane, with a random offset per piece),
  rnd  (face, 0..1, one value per stone / slate / plank),
so one material gives every stone its own colour and its own bit of photo texture."""
import math
from contextlib import contextmanager

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


# ---- small maths ------------------------------------------------------------------------------
def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def frame(z, x=None):
    """3x3 with columns x, y, z; z along the given direction."""
    z = unit(z)
    if x is None:
        x = (0, 0, 1) if abs(z[2]) < .9 else (1, 0, 0)
    x = np.asarray(x, float)
    x = unit(x - z * (x @ z))
    return np.stack([x, np.cross(z, x), z], 1)


def rotz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]])


def rotx(deg):
    a = math.radians(deg)
    return np.array([[1., 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def roty(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1., 0], [-math.sin(a), 0, math.cos(a)]])


def _hash(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 362437) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 16)) * 2246822519) & 0xffffffff
    return ((h ^ (h >> 13)) & 0xffffff) / 0xffffff


def noise(P, k=1., seed=0):
    """Smooth value noise, -1..1. P (n, 2 or 3)."""
    P = np.asarray(P, float) * k
    if P.shape[1] == 2:
        P = np.column_stack([P, np.zeros(len(P))])
    I = np.floor(P).astype(np.int64)
    f = P - I
    f = f * f * (3 - 2 * f)
    out = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                out = out + w * _hash(I[:, 0] + a, I[:, 1] + b, I[:, 2] + c, seed)
    return out * 2 - 1


def fbm(P, k=1., seed=0, oct=4, gain=.5):
    s, a, t = 0., 1., 0.
    for o in range(oct):
        s = s + a * noise(P, k * 2 ** o, seed + o * 17)
        t += a
        a *= gain
    return s / t


def smooth(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- collector --------------------------------------------------------------------------------
class Geo:
    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.P, self.L, self.N, self.M, self.S, self.R, self.U = [], [], [], [], [], [], []
        self.n, self.mats, self.stack, self.post = 0, [], [(np.eye(3), np.zeros(3))], []
        self.tops = []                                                # mouths of the chimneys, for the smoke

    @contextmanager
    def at(self, t=(0, 0, 0), R=None):
        A, b = self.stack[-1]
        R = np.eye(3) if R is None else np.asarray(R, float)
        self.stack.append((A @ R, A @ np.asarray(t, float) + b))
        yield self
        self.stack.pop()

    @contextmanager
    def bend(self, f):
        """f((n,3)) -> (n,3), applied in the frame that is current here to everything added inside."""
        self.post.append((len(self.stack) - 1, f))
        yield self
        self.post.pop()

    def out(self, P):
        """Local points -> mesh coordinates through frames and bends."""
        P = np.asarray(P, float).reshape(-1, 3)
        lv = len(self.stack) - 1
        cur = lv
        for depth, f in reversed(self.post):
            A, b = self.stack[cur]
            P = P @ A.T + b
            A, b = self.stack[depth]
            P = (P - b) @ A                   # frames are rotations
            P = f(P)
            cur = depth
        A, b = self.stack[cur]
        return P @ A.T + b

    def add(self, P, F, mat, uv=None, rnd=None, smooth=False):
        P = np.asarray(P, float).reshape(-1, 3)
        F = [np.asarray(f, np.int64) for f in (F if isinstance(F, (list, tuple)) else [F])]
        F = [f.reshape(1, -1) if f.ndim == 1 else f for f in F]
        if mat not in self.mats:
            self.mats.append(mat)
        m = self.mats.index(mat)
        if rnd is None:
            rnd = self.rng.random()
        if uv is None:
            uv = self._boxuv(P, F)
        k = 0
        for q, f in enumerate(F):
            self.L.append((f + self.n).ravel())
            self.N.append(np.full(len(f), f.shape[1]))
            self.M.append(np.full(len(f), m))
            self.S.append(np.full(len(f), smooth))
            self.R.append(np.full(len(f), rnd) if np.isscalar(rnd) else np.asarray(rnd)[k:k + len(f)])
            self.U.append(uv[f].reshape(-1, 2) if isinstance(uv, np.ndarray) else np.asarray(uv[q]).reshape(-1, 2))
            k += len(f)
        self.P.append(self.out(P))
        self.n += len(P)

    def _boxuv(self, P, F):
        o = self.rng.uniform(0, 20, 2)
        out = []
        for f in F:
            n = np.abs(np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])).argmax(1)
            ax = np.array([[1, 2], [0, 2], [0, 1]])[n]
            q = P[f]
            out.append(np.take_along_axis(q, ax[:, None, :].repeat(f.shape[1], 1), 2) + o)
        return out

    def merge(self, g):
        A, _ = self.stack[-1]
        for P in g.P:
            self.P.append(self.out(P))
        for L in g.L:
            self.L.append(L + self.n)
        lut = []
        for m in g.mats:
            if m not in self.mats:
                self.mats.append(m)
            lut.append(self.mats.index(m))
        lut = np.array(lut)
        self.M += [lut[m] for m in g.M]
        self.N += g.N
        self.S += g.S
        self.R += g.R
        self.U += g.U
        self.n += g.n

    def tris(self):
        return int(sum((n - 2).sum() for n in self.N))

    def pack(self):
        """Plain arrays: can travel between processes."""
        if not self.P:
            return None
        return dict(P=np.concatenate(self.P).astype('f'), L=np.concatenate(self.L).astype('i'), N=np.concatenate(self.N).astype('i'),
                    M=np.concatenate(self.M).astype('i'), S=np.concatenate(self.S).astype(bool), R=np.concatenate(self.R).astype('f'),
                    U=np.concatenate(self.U).astype('f'), mats=list(self.mats), tops=[np.asarray(t, float) for t in self.tops])


def to_mesh(name, d, material):
    import bpy
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(d['P']))
    me.vertices.foreach_set('co', d['P'].ravel())
    me.loops.add(len(d['L']))
    me.loops.foreach_set('vertex_index', d['L'])
    me.polygons.add(len(d['N']))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(d['N'])[:-1]]).astype('i'))
    me.polygons.foreach_set('material_index', d['M'])
    me.polygons.foreach_set('use_smooth', d['S'])
    me.update(calc_edges=True)
    a = me.attributes.new('uv', 'FLOAT2', 'CORNER')
    a.data.foreach_set('vector', d['U'].ravel())
    a = me.attributes.new('rnd', 'FLOAT', 'FACE')
    a.data.foreach_set('value', d['R'])
    for k, v in d.get('extra', {}).items():
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        a.data.foreach_set('value', v.astype('f'))
    for m in d['mats']:
        me.materials.append(material(m))
    return me


# ---- boxes, planks, poles -----------------------------------------------------------------------
def _box_template():
    S, A, idx = [], [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for a in range(3):
                    idx[sx, sy, sz, a] = len(S)
                    S.append((sx, sy, sz))
                    A.append(a)
    S, A = np.array(S, float), np.array(A)
    P = S * .7
    P[np.arange(24), A] = S[np.arange(24), A]
    Q, T = [], []

    def face(ids):
        q = P[ids]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ q.mean(0) < 0:
            ids = ids[::-1]
        (Q if len(ids) == 4 else T).append(ids)
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3

        def key(s, sb, sd, ax):
            t = [0, 0, 0]
            t[a], t[b], t[d] = s, sb, sd
            return idx[t[0], t[1], t[2], ax]
        for s in (-1, 1):
            face([key(s, sb, sd, a) for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for sb in (-1, 1):
            for sd in (-1, 1):
                face([key(-1, sb, sd, b), key(1, sb, sd, b), key(1, sb, sd, d), key(-1, sb, sd, d)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                face([idx[sx, sy, sz, a] for a in range(3)])
    return S, A, np.array(Q), np.array(T)


_BS, _BA, _BQ, _BT = _box_template()


def box(g, c, size, mat, R=None, chamfer=.01, jit=0., rnd=None):
    h = np.asarray(size, float) / 2
    k = min(chamfer, h.min() * .45)
    P = _BS * (h - k)
    P[np.arange(24), _BA] = _BS[np.arange(24), _BA] * h[_BA]
    if jit:
        q = g.rng.normal(0, jit, (8, 3))
        P = P + q[np.repeat(np.arange(8), 3)]
    if R is not None:
        P = P @ np.asarray(R).T
    g.add(P + np.asarray(c, float), [_BQ, _BT], mat, rnd=rnd)


_SUB = {}


def _cube(n):
    if n not in _SUB:
        t = np.linspace(-1, 1, n + 1)
        a, b = np.meshgrid(t, t, indexing='ij')
        P, F, k = [], [], 0
        i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
        w = n + 1
        q = np.stack([i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1], -1).reshape(-1, 4)
        for ax in range(3):
            for s in (-1, 1):
                p = np.empty((w * w, 3))
                p[:, ax] = s
                p[:, (ax + 1) % 3], p[:, (ax + 2) % 3] = a.ravel(), b.ravel()
                P.append(p)
                F.append((q if s > 0 else q[:, ::-1]) + k)
                k += w * w
        _SUB[n] = np.concatenate(P), np.concatenate(F)
    return _SUB[n]


def rock(g, c, size, mat='stone', R=None, r=.25, amp=.10, n=4, sm=False, rnd=None):
    """Hewn or natural stone: a box with round edges (r = share of the smallest side), dented by noise."""
    U, F = _cube(n)
    h = np.asarray(size, float) / 2
    k = min(r * 2, .98) * h.min()
    P = U * h
    inner = np.clip(P, -(h - k), h - k)
    d = P - inner
    P = inner + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * k
    o = g.rng.uniform(0, 99, 3)
    q = P / h.max() * 1.3 + o
    a = amp * h.min()
    P = P + np.column_stack([noise(q, 1.2, 1), noise(q, 1.2, 2), noise(q, 1.2, 3)]) * a * 1.4 + np.column_stack([noise(q, 3.1, 4), noise(q, 3.1, 5), noise(q, 3.1, 6)]) * a * .6
    if R is not None:
        P = P @ np.asarray(R).T
    g.add(P + np.asarray(c, float), F, mat, smooth=sm, rnd=rnd)


def plank(g, a, b, w, t, up=(0, 0, 1), mat='silver', wob=.004, step=.35, bev=.006, rnd=None, split=0.):
    """Sawn board or beam from a to b: w wide, t thick along 'up'. Not quite straight, edges broken."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    if abs(unit(d) @ unit(up)) > .98:
        up = (1, 0, 0)
    R = frame(d, up)                          # x = up, y = side, z = along
    n = max(1, int(L / step))
    s = np.linspace(0, 1, n + 1)
    hw, ht = w / 2, t / 2
    k = min(bev, hw * .4, ht * .4)
    sec = np.array([(ht, -hw + k), (ht, hw - k), (ht - k, hw), (-ht + k, hw), (-ht, hw - k), (-ht, -hw + k), (-ht + k, -hw), (ht - k, -hw)])
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(sec, -1, 0) - sec, axis=1))])
    o = g.rng.uniform(0, 50, 3)
    line = np.column_stack([s * L, np.zeros(n + 1), np.zeros(n + 1)]) + o
    dx, dy = noise(line, 1.1, 1) * wob, noise(line, 1.1, 2) * wob * 1.6
    P = np.empty((n + 1, 8, 3))
    ew = 1 + noise(line, 2.3, 3)[:, None] * min(.05, wob * 2 / max(w, .02))
    P[:, :, 0] = sec[:, 0] + dx[:, None]
    P[:, :, 1] = sec[:, 1] * ew + dy[:, None]
    P[:, :, 2] = (s * L)[:, None] + g.rng.normal(0, .002, (n + 1, 8)) * (wob > 0)
    if split:
        P[0, :, 2] += g.rng.uniform(-split, split, 8)
        P[-1, :, 2] += g.rng.uniform(-split, split, 8)
    P = P.reshape(-1, 3) @ R.T + a
    i, j = np.meshgrid(np.arange(n), np.arange(8), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j], 1)
    ou, ov = g.rng.uniform(0, 9, 2)
    z = s * L
    U = np.stack([np.stack([per[j] + ou, z[i] + ov], 1), np.stack([per[j + 1] + ou, z[i] + ov], 1), np.stack([per[j + 1] + ou, z[i + 1] + ov], 1), np.stack([per[j] + ou, z[i + 1] + ov], 1)], 1)
    e0, e1 = np.arange(7, -1, -1)[None], (np.arange(8) + n * 8)[None]
    ue = np.stack([sec[:, 1] + ou, sec[:, 0] * .2 + ov], 1)
    g.add(P, [F, e0, e1], mat, uv=[U, ue[e0], ue[e1 - n * 8]], rnd=g.rng.random() if rnd is None else rnd)


def spline(Q, per):
    Q = np.asarray(Q, float)
    if len(Q) < 3:
        return np.array([Q[0] + (Q[-1] - Q[0]) * t for t in np.linspace(0, 1, per + 1)])
    E = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
    t = np.linspace(0, 1, per, False)[:, None]
    out = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out + [Q[-1:]])


def frames_along(Q):
    T = np.gradient(Q, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    X = np.empty_like(T)
    x = frame(T[0])[:, 0]
    for i in range(len(Q)):
        x = x - T[i] * (x @ T[i])
        x = x / max(np.linalg.norm(x), 1e-9)
        X[i] = x
    return X, np.cross(T, X)


def tube(g, Q, r, seg=8, mat='pole', sm=True, lobes=0, pitch=.06, depth=.2, caps=True, rnd=None, uvs=1.):
    """Tube through points Q; r scalar or per point. lobes = strands of a laid rope."""
    Q = np.asarray(Q, float)
    n = len(Q)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    X, Y = frames_along(Q)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    th = np.arange(seg) * 2 * math.pi / seg
    A = th[None, :] + np.zeros((n, 1))
    rr = r[:, None] * np.ones((1, seg))
    if lobes:                                 # strand crowns run round the rope
        rr = rr * (1 - depth + depth * np.abs(np.cos(lobes / 2 * (A - (s / pitch * 2 * math.pi)[:, None]))))
    P = Q[:, None] + (rr * np.cos(A))[..., None] * X[:, None] + (rr * np.sin(A))[..., None] * Y[:, None]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j], 1)
    rm = float(r.mean())
    ou, ov = g.rng.uniform(0, 9, 2)
    if lobes:                                 # u follows the strands, so fibre bumps lie the right way
        fu = lambda i, j: (j / seg - s[i] / pitch) * lobes + 100
    else:
        fu = lambda i, j: j * 2 * math.pi / seg * rm * uvs + ou
    U = np.stack([np.stack([fu(i, j), s[i] + ov], 1), np.stack([fu(i, j + 1), s[i] + ov], 1), np.stack([fu(i + 1, j + 1), s[i + 1] + ov], 1), np.stack([fu(i + 1, j), s[i + 1] + ov], 1)], 1)
    FF, UU = [F], [U]
    if caps:
        for ids, k in ((np.arange(seg - 1, -1, -1), 0), (np.arange(seg) + (n - 1) * seg, n - 1)):
            FF.append(ids[None])
            q = P[k][ids % seg]
            UU.append(np.stack([(q - Q[k]) @ X[k] + ou, (q - Q[k]) @ Y[k] * .3 + ov], 1)[None])
    g.add(P.reshape(-1, 3), FF, mat, uv=UU, rnd=g.rng.random() if rnd is None else rnd, smooth=sm)


def pole(g, a, b, r0, r1=None, seg=10, bend=.012, mat='pole', step=.4, knots=True, rnd=None):
    """Round timber with the bark off: tapered, a little crooked, thicker at the knots."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    n = max(2, int(L / step)) + 1
    t = np.linspace(0, 1, n)
    R = frame(b - a)
    o = g.rng.uniform(0, 50, 3)
    q = np.column_stack([t * L, t * 0, t * 0]) + o
    w = np.sin(math.pi * t) ** .5 * bend * min(L, 6) / 2
    Q = a + (b - a) * t[:, None] + R[:, 0] * (noise(q, .55, 1) * w)[:, None] + R[:, 1] * (noise(q, .55, 2) * w)[:, None]
    r = r0 + ((r0 if r1 is None else r1) - r0) * t
    if knots:
        r = r * (1 + .05 * noise(q, 2.7, 5))
    tube(g, Q, r, seg, mat, rnd=rnd)


# ---- rope -------------------------------------------------------------------------------------
def rope(g, pts, r=.012, mat='rope', per=8, step=None, smooth_=True, seg=9, rnd=None):
    Q = spline(pts, per) if smooth_ else np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    step = step or r * 1.25
    t = np.linspace(0, s[-1], max(2, int(s[-1] / step)))
    Q = np.column_stack([np.interp(t, s, Q[:, k]) for k in range(3)])
    tube(g, Q, r, seg, mat, lobes=3, pitch=r * 7, depth=.24, rnd=rnd)


def lash(g, c, a, b, ra, rb, r=.011, turns=5, mat='rope', tail=True, both=True):
    """Lashing where pole a (radius ra) crosses pole b (rb). c = the point where they touch."""
    a, b = unit(a), unit(b)
    n = np.cross(a, b)
    if np.linalg.norm(n) < .2:                # parallel poles: plain wrapping round both
        n = frame(a)[:, 0]
        b = np.cross(n, a)
        both = False
        d, e = b, a
        pairs = [(d, e)]
    else:
        n = unit(n)
        pairs = [(unit(a + b), unit(a - b)), (unit(a - b), unit(a + b))][:2 if both else 1]
    sg = 1.
    for q, (d, e) in enumerate(pairs):
        T = np.linspace(0, turns, turns * 26)
        ph = T * 2 * math.pi
        half = max(ra, rb) * (1.28 if both else 1.05)
        x, y = np.cos(ph), np.sin(ph)
        k = (np.abs(x) ** 2.6 + np.abs(y) ** 2.6) ** (-1 / 2.6)     # squarish loop
        lift = r * (1.0 + q * 1.4)
        side = (T / turns - .5) * turns * r * 2.05 + g.rng.normal(0, r * .06, len(T))
        # n axis: pole b on +n side, a on -n side
        hn = np.where(y > 0, 2 * rb, 2 * ra) + lift
        Q = np.asarray(c, float) + d * (x * k * (half + lift))[:, None] + n * (y * k * hn)[:, None] + e * side[:, None]
        if tail and q == len(pairs) - 1:
            p = Q[-1]
            out = unit(Q[-1] - np.asarray(c, float))
            Q = np.concatenate([Q, [p + out * .02 + np.array([0, 0, -.03]), p + out * .035 + np.array([.01, 0, -.10]), p + out * .03 + np.array([.0, .01, -.17 - g.rng.random() * .08])]])
        rope(g, Q, r, mat, smooth_=False, step=r * 1.1)


# ---- masonry ----------------------------------------------------------------------------------
def clip(poly, nx, ny, d):
    out = []
    m = len(poly)
    if not m:
        return out
    px, py = poly[-1]
    pd = nx * px + ny * py - d
    for x, y in poly:
        e = nx * x + ny * y - d
        if (e > 0) != (pd > 0):
            t = pd / (pd - e)
            out.append((px + (x - px) * t, py + (y - py) * t))
        if e <= 0:
            out.append((x, y))
        px, py, pd = x, y, e
    return out


def area(poly):
    s = 0.
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        s += a[0] * b[1] - b[0] * a[1]
    return s / 2


def planes(outline):
    """Half planes of a convex counter-clockwise outline: n.x <= d."""
    out = []
    for i in range(len(outline)):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % len(outline)]
        nx, ny = y1 - y0, x0 - x1
        L = math.hypot(nx, ny)
        if L > 1e-9:
            nx, ny = nx / L, ny / L
            out.append((nx, ny, nx * x0 + ny * y0))
    return out


def seeds_rubble(rng, lo, hi, size, small=.16):
    S = []
    z = lo[1] - size * rng.uniform(0, .5)
    while z < hi[1] + size:
        h = size * rng.uniform(.5, 1.05)
        x = lo[0] - rng.uniform(0, size)
        while x < hi[0] + size:
            w = size * rng.uniform(.6, 2.1)
            if rng.random() < small:
                S += [(x + w * .4, z + h * .22), (x + w * .5, z + h * .78)]
                w *= .8
            else:
                S.append((x + w / 2, z + h / 2 + rng.normal(0, .13 * h)))
            x += w
        z += h * .92
    return np.array(S)


def seeds_blue(rng, lo, hi, size, jit=.42):
    """Jittered hexagonal net, for cobbles."""
    dy = size * .87
    ny, nx = int((hi[1] - lo[1]) / dy) + 3, int((hi[0] - lo[0]) / size) + 3
    j, i = np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')
    X = lo[0] - size + (i + .5 * (j % 2)) * size
    Y = lo[1] - dy + j * dy
    S = np.stack([X.ravel(), Y.ravel()], 1)
    return S + rng.uniform(-jit, jit, S.shape) * size


def seeds_mixed(rng, lo, hi, a, b, tries=26000):
    """Stones of really different sizes side by side: big ones are laid first, small ones fill up. a, b = smallest and largest width."""
    r = a + (b - a) * rng.random(tries) ** 2.2
    r = np.sort(r)[::-1]
    r = np.concatenate([r[:tries // 3], np.full(tries - tries // 3, a)])
    P = rng.uniform(lo, hi, (tries, 2))
    Q, R, n = np.empty((tries, 2)), np.empty(tries), 0
    for p, w in zip(P, r):
        if n and (((Q[:n] - p) ** 2).sum(1) < (.5 * (R[:n] + w)) ** 2).any():
            continue
        Q[n], R[n] = p, w
        n += 1
    return Q[:n].copy()


def cells(rng, S, outline, holes=(), aniso=1.9, gap=.010, reach=1.2, keep=None):
    """Voronoi cells of seeds S inside a convex outline, cut back at rectangular holes (x0, y0, x1, y1)."""
    S = np.asarray(S, float)
    P = planes(outline)
    far = np.max([S @ np.array([nx, ny]) - d for nx, ny, d in P], 0)
    ok = far < reach * .5
    S, far = S[ok], far[ok]
    r = delaunay_2d_cdt([Vector((x, y * aniso)) for x, y in S], [], [], 0, 1e-6)
    nb = [[] for _ in range(len(S))]
    orig = [o[0] if o else -1 for o in r[3]]
    E = set()
    for t in r[2]:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            a, b = orig[a], orig[b]
            if a >= 0 and b >= 0 and (a, b) not in E:
                E.add((a, b))
                E.add((b, a))
                nb[a].append(b)
                nb[b].append(a)
    a2 = aniso * aniso
    out = []
    G = gap * rng.uniform(.6, 1.7, len(S))
    SL = S.tolist()
    for i, (x, y) in enumerate(SL):
        if far[i] > 0 or (keep is not None and not keep[ok][i]):
            continue
        q = [(x - reach, y - reach), (x + reach, y - reach), (x + reach, y + reach), (x - reach, y + reach)]
        for j in nb[i]:
            u, v = SL[j]
            nx, ny = u - x, a2 * (v - y)
            L = math.hypot(nx, ny)
            if L < 1e-9:
                continue
            nx, ny = nx / L, ny / L
            q = clip(q, nx, ny, nx * (u + x) / 2 + ny * (v + y) / 2 - G[i] / 2)
        if far[i] > -reach:
            for nx, ny, d in P:
                q = clip(q, nx, ny, d - G[i] * .5)
        for x0, y0, x1, y1 in holes:
            if not q:
                break
            xs, ys = [p[0] for p in q], [p[1] for p in q]
            if max(xs) <= x0 or min(xs) >= x1 or max(ys) <= y0 or min(ys) >= y1:
                continue
            cx, cy = sum(xs) / len(q), sum(ys) / len(q)
            sep = (x0 - cx, cx - x1, y0 - cy, cy - y1)
            k = max(range(4), key=lambda z: sep[z])
            if sep[k] < 0:
                q = []
                break
            e = G[i] * .7
            q = clip(q, *((1, 0, x0 - e), (-1, 0, -x1 - e), (0, 1, y0 - e), (0, -1, -y1 - e))[k])
        if len(q) < 3:
            continue
        A = area(q)
        per = sum(math.dist(q[k - 1], q[k]) for k in range(len(q)))
        if A < 8e-4 or A / per ** 2 < .022:
            continue
        out.append(q)
    return out


def _rounded(polys, rng, cut=(.12, .38), lim=.06):
    """Cut the corners; returns {n: array (m, n, 2)}."""
    G = {}
    for q in polys:
        q = np.array(q)
        d = np.roll(q, -1, 0) - q
        L = np.linalg.norm(d, axis=1)
        keep = L > .006
        if keep.sum() < 3:
            continue
        if not keep.all():
            q = q[keep]
            d = np.roll(q, -1, 0) - q
            L = np.linalg.norm(d, axis=1)
        k = rng.uniform(*cut, (len(q), 2))
        k = np.minimum(k, (lim / np.maximum(L, 1e-6))[:, None])
        out = np.empty((2 * len(q), 2))
        out[0::2] = q + d * k[:, :1]
        out[1::2] = q + d * (1 - k[:, 1:])
        G.setdefault(len(out), []).append(out)
    return {n: np.array(v) for n, v in G.items()}


def _ringfaces(m, n, rings, top='fan'):
    """Quads between consecutive rings of n points, then a fan to a centre point."""
    st = rings * n + (1 if top == 'fan' else 0)
    j = np.arange(n)
    q = np.concatenate([np.stack([k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j], 1) for k in range(rings - 1)])
    o = np.arange(m)[:, None, None] * st
    out = [(q[None] + o).reshape(-1, 4)]
    nq = len(q)
    if top == 'fan':
        t = np.stack([(rings - 1) * n + j, (rings - 1) * n + (j + 1) % n, np.full(n, rings * n)], 1)
        out.append((t[None] + o).reshape(-1, 3))
        nt = n
    else:
        out.append((((rings - 1) * n + j)[None, None] + o).reshape(-1, n))
        nt = 1
    return out, nq, nt


def stones(g, polys, mat='stone', rise=(.012, .05), base=-.05, edge=(.008, .022), rough=.006, tilt=.06, fmap=None, sm=False, cut=(.12, .38), dome=0., rnd=None, fine=True, lim=.06):
    """Faces of single stones standing out of a wall. polys in the local xy plane, z = outwards."""
    rng = g.rng
    for n, Q in _rounded(polys, rng, cut, lim).items():
        m = len(Q)
        c = Q.mean(1, keepdims=True)
        D = Q - c
        L = np.linalg.norm(D, axis=2, keepdims=True)
        H = rng.uniform(*rise, (m, 1))
        e = rng.uniform(*edge, (m, n, 1))
        slope = rng.normal(0, tilt, (m, 1, 2))
        hz = lambda q: H + np.clip(((q - c) * slope).sum(2), -.02, .02)
        size = L.mean(1)
        R0 = Q
        R1 = Q + D / L * rng.uniform(-.004, .002, (m, n, 1))
        R2 = c + D * np.maximum(.4, 1 - e / L)
        R3 = c + D * rng.uniform(.42, .62, (m, n, 1))
        P = np.empty((m, 4 * n + 1, 3))
        P[:, :n, :2], P[:, :n, 2] = R0, base
        P[:, n:2 * n, :2], P[:, n:2 * n, 2] = R1, hz(R1) - e[..., 0] * rng.uniform(.7, 1.3, (m, n))
        P[:, 2 * n:3 * n, :2], P[:, 2 * n:3 * n, 2] = R2, hz(R2) + rng.normal(0, rough * .5, (m, n)) + dome * size * .5
        P[:, 3 * n:4 * n, :2], P[:, 3 * n:4 * n, 2] = R3, hz(R3) + rng.normal(0, rough, (m, n)) + dome * size * .9
        P[:, 4 * n, :2], P[:, 4 * n, 2] = c[:, 0] + rng.normal(0, .15, (m, 2)) * size, H[:, 0] + rng.normal(0, rough, m) + dome * size[:, 0]
        if not fine:                                                  # far houses: three rings are enough
            P[:, n:2 * n, 2] = base
            P = P[:, n:]
        F, nq, nt = _ringfaces(m, n, 4 if fine else 3)
        r = rng.random(m) if rnd is None else np.full(m, rnd)
        o = rng.uniform(0, 20, (m, 1, 2))
        a = rng.uniform(0, 2 * math.pi, (m, 1))
        uv = np.stack([P[..., 0] * np.cos(a) - P[..., 1] * np.sin(a), P[..., 0] * np.sin(a) + P[..., 1] * np.cos(a)], 2) + o
        P = P.reshape(-1, 3)
        g.add(fmap(P) if fmap else P, F, mat, uv=uv.reshape(-1, 2), rnd=np.concatenate([np.repeat(r, nq), np.repeat(r, nt)]), smooth=sm)


def rects(W, H, holes, x0=0., y0=0.):
    """Grid cells of a rectangle that are not inside a hole."""
    xs = sorted({x0, W, *[min(max(v, x0), W) for h in holes for v in (h[0], h[2])]})
    ys = sorted({y0, H, *[min(max(v, y0), H) for h in holes for v in (h[1], h[3])]})
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = xs[i], ys[j], xs[i + 1], ys[j + 1]
            if c - a < 1e-6 or d - b < 1e-6:
                continue
            mx, my = (a + c) / 2, (b + d) / 2
            if any(h[0] < mx < h[2] and h[1] < my < h[3] for h in holes):
                continue
            yield a, b, c, d


def backing(g, outline, holes, mat='mortar', h=0., fmap=None, step=1.):
    """Flat wall face behind the stones with the openings left out."""
    X, Y = [p[0] for p in outline], [p[1] for p in outline]
    pl = planes(outline)
    for a, b, c, d in rects(max(X), max(Y), holes, min(X), min(Y)):
        nx, ny = max(1, int((c - a) / step)), max(1, int((d - b) / step))
        for i in range(nx):
            for j in range(ny):
                q = [(a + (c - a) * i / nx, b + (d - b) * j / ny), (a + (c - a) * (i + 1) / nx, b + (d - b) * j / ny),
                     (a + (c - a) * (i + 1) / nx, b + (d - b) * (j + 1) / ny), (a + (c - a) * i / nx, b + (d - b) * (j + 1) / ny)]
                for p in pl:
                    q = clip(q, *p)
                if len(q) > 2 and area(q) > 1e-5:
                    P = np.array([(x, y, h) for x, y in q])
                    g.add(fmap(P) if fmap else P, np.arange(len(q)), mat, uv=P[:, :2].copy(), rnd=.5)


# ---- roofs ------------------------------------------------------------------------------------
def slates(g, outline, mat='slate', size=(.22, .48), expo=(.255, .17), thick=(.013, .032), miss=.0012, slip=.012, fmap=None, h0=.02, skip=None):
    """Single stone slates on a roof plane. Local x along the eave, y up the slope, z out of the roof."""
    rng = g.rng
    pl = planes(outline)
    X, Y = [p[0] for p in outline], [p[1] for p in outline]
    x0, x1, y0, y1 = min(X), max(X), min(Y), max(Y)
    y, row = y0 - .02, 0
    out = {}
    gaps = []
    while y < y1 - .04:
        e = expo[0] + (expo[1] - expo[0]) * (y - y0) / max(y1 - y0, .1)
        e *= rng.uniform(.88, 1.12)
        x = x0 - rng.uniform(0, .3)
        while x < x1:
            w = rng.uniform(*size)
            if rng.random() < .25:
                w *= .6
            L = e * rng.uniform(1.9, 2.4)
            cx, cy = x + w / 2, y + L / 2
            drop = abs(rng.normal(0, slip * 1.4)) if row else rng.normal(0, .014)
            if rng.random() < .012 and row:
                drop += rng.uniform(.03, .12)
            hw = w / 2 - rng.uniform(.002, .008)
            k = lambda s=.012: rng.normal(0, s)
            q = [(-hw + abs(k(.02)), -L / 2 + abs(k(.025))), (-hw * rng.uniform(.2, .6), -L / 2 + k()), (hw * rng.uniform(.2, .6), -L / 2 + k()),
                 (hw - abs(k(.02)), -L / 2 + abs(k(.025))), (hw, -L / 2 + rng.uniform(.03, .10)), (hw + k(.004), L / 2), (-hw + k(.004), L / 2), (-hw, -L / 2 + rng.uniform(.03, .10))]
            a = rng.normal(0, .022)
            ca, sa = math.cos(a), math.sin(a)
            q = [(cx + p * ca - r * sa, cy - drop + p * sa + r * ca) for p, r in q]
            for p in pl:
                nx, ny, d = p
                if ny < -.9 and row == 0:
                    d += .05                   # the lowest row hangs a little over the edge
                q = clip(q, nx, ny, d)
            x += w
            if len(q) < 3 or area(q) < .006:
                continue
            if rng.random() < miss:
                gaps.append((cx, cy))
                continue
            if skip and skip(cx, cy):
                continue
            t = rng.uniform(*thick)
            sl = (t + thick[1] * .75) / e
            out.setdefault(len(q), []).append((q, t, sl, y - drop, rng.normal(0, .018), cx, L))
        y += e
        row += 1
    for n, items in out.items():
        m = len(items)
        Q = np.array([i[0] for i in items])
        t = np.array([i[1] for i in items])[:, None]
        sl = np.array([i[2] for i in items])[:, None]
        yy = np.array([i[3] for i in items])[:, None]
        roll = np.array([i[4] for i in items])[:, None]
        cx = np.array([i[5] for i in items])[:, None]
        L = np.array([i[6] for i in items])[:, None]
        c = Q.mean(1, keepdims=True)
        D = Q - c
        LN = np.linalg.norm(D, axis=2, keepdims=True)
        b = np.minimum(.007, t * .4)
        top = lambda q: h0 + t + np.maximum(0, L - (q[..., 1] - yy)) * sl * .5 + (q[..., 0] - cx) * roll
        P = np.empty((m, 3 * n, 3))
        I = c + D * (1 - b[..., None] * 1.6 / LN)
        P[:, :n, :2], P[:, :n, 2] = Q, top(Q) - t
        P[:, n:2 * n, :2], P[:, n:2 * n, 2] = Q, top(Q) - b + rng.normal(0, .0015, (m, n))
        P[:, 2 * n:, :2], P[:, 2 * n:, 2] = I, top(I)
        F, nq, nt = _ringfaces(m, n, 3, 'ngon')
        r = rng.random(m)
        o = rng.uniform(0, 20, (m, 1, 2))
        a = rng.choice([0, math.pi / 2, math.pi, -math.pi / 2], (m, 1)) + rng.normal(0, .1, (m, 1))
        uv = np.stack([P[..., 0] * np.cos(a) - P[..., 1] * np.sin(a), P[..., 0] * np.sin(a) + P[..., 1] * np.cos(a)], 2) + o
        P = P.reshape(-1, 3)
        g.add(fmap(P) if fmap else P, F, mat, uv=uv.reshape(-1, 2), rnd=np.concatenate([np.repeat(r, nq), np.repeat(r, nt)]))
    return gaps


def blobs(g, C, N, r, mat='moss', flat=(.20, .42), seg=9, sm=True, clump=0):
    """Moss cushions: C (m,3) points, N (m,3) normals, r (m,) radii."""
    C, N, r = np.asarray(C, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3), np.asarray(r, float)
    m = len(C)
    if not m:
        return
    rng = g.rng
    if clump:                                 # near the camera: a big cushion is a heap of small ones with a ragged edge
        big = r > .028
        k = clump
        c, n_, q = np.repeat(C[big], k, 0), np.repeat(N[big], k, 0), np.repeat(r[big], k)
        a, d = rng.uniform(0, 6.283, len(q)), rng.uniform(0, 1, len(q)) ** .6
        c = c + np.column_stack([np.cos(a) * d * q * 1.15, np.sin(a) * d * q * .85, np.zeros(len(q))])
        C, N, r = np.concatenate([C[~big], c]), np.concatenate([N[~big], n_]), np.concatenate([r[~big], q * rng.uniform(.16, .46, len(q)) * (1.15 - .5 * d)])
        m, flat = len(C), (.35, .70)
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    ref = np.where(np.abs(N[:, 2:]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
    X = np.cross(ref, N)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    Y = np.cross(N, X)
    f = rng.uniform(*flat, (m, 1))
    th = np.arange(seg) * 2 * math.pi / seg + rng.uniform(0, 6, (m, 1))
    P = np.empty((m, 3 * seg + 1, 3))
    st = rng.uniform(.6, 1.7, (m, 1))
    wob = rng.uniform(.55, 1.30, (m, seg))
    for k, (rr, hh) in enumerate(((1., -.30), (.90, .42), (.50, .80))):
        q = r[:, None] * rr * wob * (1 + rng.normal(0, .10, (m, seg)))
        h = r[:, None] * f * (hh + rng.normal(0, .20, (m, seg)))
        P[:, k * seg:(k + 1) * seg] = C[:, None] + (q * np.cos(th) * st)[..., None] * X[:, None] + (q * np.sin(th) / st ** .5)[..., None] * Y[:, None] + h[..., None] * N[:, None]
    P[:, -1] = C + N * (r[:, None] * f)
    F, nq, nt = _ringfaces(m, seg, 3)
    rn = rng.random(m)
    uv = np.concatenate([P[..., :2].reshape(-1, 2)]) + 0.
    g.add(P.reshape(-1, 3), F, mat, uv=uv, rnd=np.concatenate([np.repeat(rn, nq), np.repeat(rn, nt)]), smooth=sm)


def leaves(g, C, N, r, mat='ivy', kind='ivy', droop=.3):
    """Flat leaves folded along the middle: C points, N face directions, r lengths."""
    C, N, r = np.asarray(C, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3), np.asarray(r, float)
    m = len(C)
    if not m:
        return
    rng = g.rng
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    down = np.array([0, 0, -1.]) + rng.normal(0, .45, (m, 3))
    Y = down - N * (down * N).sum(1, keepdims=True)
    Y /= np.maximum(np.linalg.norm(Y, axis=1, keepdims=True), 1e-9)
    X = np.cross(Y, N)
    if kind == 'ivy':
        T = np.array([(0, 0, 0), (.30, -.10, .05), (.27, .16, .07), (.50, .40, .02), (.19, .50, .05), (0, 1.0, -.14), (-.19, .50, .05), (-.50, .40, .02), (-.27, .16, .07), (-.30, -.10, .05), (0, .34, -.035)])
        F = np.array([(k, (k + 1) % 10, 10) for k in range(10)])
    elif kind == 'bloom':                     # open flower: five petals round a small hollow
        a = np.radians([72 * k + d for k in range(5) for d in (-24, 0, 24, 36)])
        q = np.array([.45, .50, .45, .23] * 5)
        T = np.concatenate([np.column_stack([np.sin(a) * q, .5 + np.cos(a) * q, np.array([.09, .11, .09, .02] * 5)]), [(0, .5, -.02)]])
        F = np.array([(k, (k + 1) % 20, 20) for k in range(20)])
    elif kind == 'oval':                      # broad leaf with a point
        T = np.array([(0, 0, 0), (.24, .20, .07), (.33, .48, .07), (.20, .78, .02), (0, 1.02, -.12), (-.20, .78, .02), (-.33, .48, .07), (-.24, .20, .07), (0, .48, -.025)])
        F = np.array([(k, (k + 1) % 8, 8) for k in range(8)])
    else:                                     # long leaf
        T = np.array([(0, 0, 0), (.20, .25, .06), (.22, .55, .05), (0, 1., -.1), (-.22, .55, .05), (-.20, .25, .06), (0, .5, -.02)])
        F = np.array([(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)])
    P = C[:, None] + r[:, None, None] * (T[None, :, :1] * X[:, None] + T[None, :, 1:2] * Y[:, None] + T[None, :, 2:] * N[:, None])
    o = np.arange(m)[:, None, None] * len(T)
    rn = rng.random(m)
    g.add(P.reshape(-1, 3), (F[None] + o).reshape(-1, 3), mat, uv=np.tile(T[:, :2], (m, 1)), rnd=np.repeat(rn, len(F)), smooth=True)
