"""Ox only: extra shapes on top of kit.py (thick castings, plates on curved forms, sweeps, small fittings).

OP is a kit Part that is built in a local frame, writes big grids fast and can carry a cast 'warp',
a few centimetres of slow unevenness, so that no armor face is mathematically flat."""
import math

import bpy
import numpy as np

import kit
from kit import Part, V, euler, frame, unit

def rest_smooth(me):
    """Rest place per point, rest normal per corner (smooth), for the weathering."""
    n = len(me.vertices)
    co = np.empty(n * 3, 'f')
    me.vertices.foreach_get('co', co)
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', co)
    no = np.empty(len(me.loops) * 3, 'f')
    me.corner_normals.foreach_get('vector', no)
    me.attributes.new('restn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', no)


REMAP = {'steel': 'ox_steel', 'chrome': 'ox_chrome', 'brass': 'ox_brass', 'dark': 'ox_black', 'rubber': 'ox_rubber'}

_perm = np.concatenate([np.random.default_rng(5).permutation(256)] * 3)
_val = np.random.default_rng(6).uniform(-1, 1, (256, 3))


def vnoise(P, f, s=0):
    """Smooth random vectors in -1..1 at the points P, f = waves per metre."""
    Q = np.asarray(P, float) * f + s * 17.13 + 1000.
    i = np.floor(Q).astype(int)
    t = Q - i
    t = t * t * t * (t * (t * 6 - 15) + 10)
    i &= 255
    out = np.zeros(P.shape[:-1] + (3,))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * (t[..., 2] if dz else 1 - t[..., 2])
                h = _perm[_perm[_perm[i[..., 0] + dx] + i[..., 1] + dy] + i[..., 2] + dz]
                out += w[..., None] * _val[h]
    return out


def spl(x, y):
    """Smooth curve through points, no overshoot, works on arrays."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros_like(y)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(y) - 1):
        m[i] = 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) if d[i - 1] * d[i] > 0 else 0.

    def f(q):
        q = np.asarray(q, float)
        i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2)
        t = (q - x[i]) / h[i]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]
    return f


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rrect(a0, a1, b0, b1, r, n=5):
    """Rounded rectangle, counter-clockwise, 4*(n+1) points."""
    r = min(r, (a1 - a0) * .499, (b1 - b0) * .499)
    out = []
    for cx, cy, s in ((a1 - r, b1 - r, 0), (a0 + r, b1 - r, 90), (a0 + r, b0 + r, 180), (a1 - r, b0 + r, 270)):
        for t in np.radians(np.linspace(s, s + 90, n + 1)):
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return np.array(out)


def fillet(poly, r, n=4):
    """Round the corners of a 2D polygon. r = one number or one per corner."""
    Q = np.asarray(poly, float)
    m = len(Q)
    rs = [r] * m if np.isscalar(r) else r
    out = []
    for i in range(m):
        a, b, c = Q[i - 1], Q[i], Q[(i + 1) % m]
        u, v = unit(a - b), unit(c - b)
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        if rs[i] <= 0 or half > 1.55:
            out.append(b)
            continue
        d = min(rs[i] / math.tan(half), np.linalg.norm(a - b) * .48, np.linalg.norm(c - b) * .48)
        q = d * math.tan(half)
        o = b + unit(u + v) * q / math.sin(half)
        p0, p1 = b + u * d - o, b + v * d - o
        a0 = math.atan2(p0[1], p0[0])
        da = (math.atan2(p1[1], p1[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        for t in np.linspace(0, 1, n + 1):
            out.append(o + q * np.array([math.cos(a0 + da * t), math.sin(a0 + da * t)]))
    return np.array(out)


def ccw(poly):
    Q = np.asarray(poly, float)
    x, y = Q[:, 0], Q[:, 1]
    return Q if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else Q[::-1]


def inset2(Q, k):
    """Move every side of a CCW polygon inwards by k."""
    e0 = Q - np.roll(Q, 1, 0)
    e1 = np.roll(Q, -1, 0) - Q
    e0 /= np.maximum(np.linalg.norm(e0, axis=1, keepdims=True), 1e-9)
    e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-9)
    m0, m1 = np.stack([-e0[:, 1], e0[:, 0]], 1), np.stack([-e1[:, 1], e1[:, 0]], 1)
    m = m0 + m1
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    return Q + m * k / np.maximum(.35, (m * m0).sum(1, keepdims=True))


class OP(Part):
    def __init__(self, K, name, R=None, t=(0, 0, 0), warp=0.):
        super().__init__(K, name)
        self.R, self.t, self.warp = np.eye(3) if R is None else np.asarray(R, float), V(t), warp
        self.FL, self.FN, self.FM, self.FS = [], [], [], []
        self.bend = None                                    # optional bending of the local points
        self.E, self.T, self.O, self.tone = [], [], [], None    # per point: metres to the plate rim, rust stain 0..1, age of the paint

    def at(self, R=None, t=(0, 0, 0)):
        """Move the working frame."""
        self.R, self.t = np.eye(3) if R is None else np.asarray(R, float), V(t)
        return self

    def add(self, P, F, mat='paint', smooth=False, edge=None):
        P = np.asarray(P, float).reshape(-1, 3)
        P = (self.bend(P) if self.bend else P) @ self.R.T + self.t
        self.E.append(np.full(len(P), .5) if edge is None else np.asarray(edge, float).ravel())
        self.T.append(np.zeros(len(P)))
        self.O.append(np.full(len(P), .5 if self.tone is None else self.tone))
        if self.warp:
            P = P + self.warp * (vnoise(P, .5, 1) + .5 * vnoise(P, 1.5, 2) + .18 * vnoise(P, 4., 3))
        mat = REMAP.get(mat, mat)
        if mat not in self.slots:
            self.slots.append(mat)
        flip = np.linalg.det(self.R) < 0
        if isinstance(F, np.ndarray):
            L = (F[:, ::-1] if flip else F).ravel()
            C = np.full(len(F), F.shape[1])
        else:
            C = np.fromiter((len(f) for f in F), int, len(F))
            L = np.fromiter((i for f in F for i in (f[::-1] if flip else f)), int, int(C.sum()))
        self.P.append(P)
        self.FL.append(L + self.n)
        self.FN.append(C)
        self.FM.append(np.full(len(C), self.slots.index(mat)))
        self.FS.append(np.full(len(C), smooth))
        self.n += len(P)
        return self

    def done(self, joint=None, smooth_angle=32):
        me = bpy.data.meshes.new(self.name)
        P, L, C = np.concatenate(self.P), np.concatenate(self.FL), np.concatenate(self.FN)
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.astype('f').ravel())
        me.loops.add(len(L))
        me.loops.foreach_set('vertex_index', L.astype('i'))
        me.polygons.add(len(C))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(C)[:-1]]).astype('i'))
        me.polygons.foreach_set('material_index', np.concatenate(self.FM).astype('i'))
        me.polygons.foreach_set('use_smooth', np.concatenate(self.FS))
        me.update(calc_edges=True)
        me.validate()
        for m in self.slots:
            me.materials.append(kit.material(m))
        me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        rest_smooth(me)
        for n_, v in (('edge', self.E), ('stain', self.T), ('tone', self.O)):
            a = me.attributes.new(n_, 'FLOAT', 'POINT')
            a.data.foreach_set('value', np.concatenate(v).astype('f'))
        name = f'{self.kit.prefix}_{self.name}'
        me.name = name
        ob = bpy.data.objects.new(name, me)
        self.kit.col.objects.link(ob)
        if joint:
            self.kit.hang(ob, joint)
        self.kit.parts[self.name] = ob
        return ob

    # ---- surfaces ----------------------------------------------------------------------------
    def grid(self, G, mat='paint', smooth=True, closed=False, flip=False, edge=None):
        """(m, n, 3) points as quads. closed joins the last column to the first."""
        m, n = G.shape[:2]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n if closed else n - 1), indexing='ij')
        k = (j + 1) % n
        F = np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)
        return self.add(G.reshape(-1, 3), F[:, ::-1] if flip else F, mat, smooth, edge)

    def loft(self, rings, mat='paint', cap=(True, True), smooth=True):
        """Closed rings, each running counter-clockwise seen from the direction the loft moves to."""
        G = np.asarray(rings, float)
        m, n = G.shape[:2]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')
        k = (j + 1) % n
        F = [tuple(q) for q in np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4).tolist()]
        if cap[0]:
            F.append(tuple(range(n - 1, -1, -1)))
        if cap[1]:
            F.append(tuple(range((m - 1) * n, m * n)))
        return self.add(G.reshape(-1, 3), F, mat, smooth)

    def sheet2(self, S, u0, u1, v0, v1, thick=.3, cell=.1, r=.05, mat='paint', lip=None, hits=(), back='paint_dark', dent=0., far=0.):
        """One thick cast plate on S(U, V) (arrays in, points out, dS/du x dS/dv outwards), rounded rim.
        lip = (height, width, sides 'abcd' = u0 u1 v0 v1), hits = [(point, radius, depth)].
        Returns on(u, v) -> (point, normal) with u, v from 0 to 1 across the plate."""
        e = 1e-3
        um, vm = (u0 + u1) / 2, (v0 + v1) / 2
        q = S(np.array([um - e, um + e, um, um]), np.array([vm, vm, vm - e, vm + e]))
        Lu, Lv = np.linalg.norm(q[1] - q[0]) / (2 * e) * abs(u1 - u0), np.linalg.norm(q[3] - q[2]) / (2 * e) * abs(v1 - v0)
        h, w, sides = lip or (0, 0, '')

        def ticks(L, a, b):
            lo = [0, r] + ([w * .5, w, w * 1.18, w * 1.36] if a in sides and w else [])
            hi = [L - x for x in ([0, r] + ([w * .5, w, w * 1.18, w * 1.36] if b in sides and w else []))][::-1]
            n = max(2, int(round((hi[0] - lo[-1]) / cell)) + 1)
            return np.concatenate([lo[:-1], np.linspace(lo[-1], hi[0], n), hi[1:]]) / L
        tu, tv = ticks(Lu, 'a', 'b'), ticks(Lv, 'c', 'd')
        U, Vv = np.meshgrid(u0 + tu * (u1 - u0), v0 + tv * (v1 - v0), indexing='ij')

        def nrm(U, Vv):
            du = S(U + e, Vv) - S(U - e, Vv)
            dv = S(U, Vv + e) - S(U, Vv - e)
            N = np.cross(du, dv) * (1 if (u1 - u0) * (v1 - v0) > 0 else -1)
            return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)

        def rise(G, N, U, Vv):
            if w:
                ed = np.full(U.shape, 9.)
                for c, d in (('a', (U - u0) / (u1 - u0) * Lu), ('b', (u1 - U) / (u1 - u0) * Lu), ('c', (Vv - v0) / (v1 - v0) * Lv), ('d', (v1 - Vv) / (v1 - v0) * Lv)):
                    if c in sides:
                        ed = np.minimum(ed, d)
                G = G + N * (h * (1 - smooth(ed, w, w * 1.36)))[..., None]
            for c, rr, dp in hits:
                d = np.linalg.norm(G - V(c), axis=-1) / rr
                G = G + N * (dp * (-np.exp(-(d * 1.9) ** 2) + .32 * np.exp(-((d - 1.05) / .24) ** 2)))[..., None]
            if dent:
                G = G + N * (dent * (vnoise(G, .9, 7)[..., :1] + .45 * vnoise(G, 2.1, 8)[..., :1]))
            return G
        N = nrm(U, Vv)
        G = rise(S(U, Vv), N, U, Vv)
        top = G.copy()
        ed = np.minimum(np.minimum((U - u0) / (u1 - u0) * Lu, (u1 - U) / (u1 - u0) * Lu), np.minimum((Vv - v0) / (v1 - v0) * Lv, (v1 - Vv) / (v1 - v0) * Lv))
        slot = len(self.P)
        self.tone = float(np.clip(self.kit.rng.normal(.5, .24), 0, 1))
        self.grid(top[1:-1, 1:-1], mat, flip=True, edge=ed[1:-1, 1:-1] + far)
        bi, bj = (np.unique(np.concatenate([np.arange(1, q - 1, max(1, (q - 2) // 14)), [q - 2]])) for q in U.shape)
        self.grid((S(U, Vv) - N * thick)[np.ix_(bi, bj)], back)
        m, n = U.shape
        rim = [(i, 0) for i in range(m)] + [(m - 1, j) for j in range(1, n)] + [(i, n - 1) for i in range(m - 2, -1, -1)] + [(0, j) for j in range(n - 2, 0, -1)]
        clampi = [(min(max(i, 1), m - 2), min(max(j, 1), n - 2)) for i, j in rim]
        I, J = np.array(rim).T
        A, B = np.array(clampi).T
        o, inn, NN = G[I, J], G[A, B], N[I, J]
        base = S(U, Vv)[I, J]
        k = r
        rings = [inn, inn + (o - inn) * .62 - NN * k * .22, inn + (o - inn) * .92 - NN * k * .6, o - NN * k,
                 base - NN * (thick - k * .5), (S(U, Vv) - N * thick)[A, B]]
        R_ = np.stack(rings)
        self.grid(R_, mat, closed=True, flip=True, edge=np.full(R_.shape[:2], far * .4))

        self.tone = None

        def on(a, b):
            uu, vv = np.array([u0 + a * (u1 - u0)]), np.array([v0 + b * (v1 - v0)])
            nn = nrm(uu, vv)
            return rise(S(uu, vv), nn, uu, vv)[0], nn[0]
        on.L, on.slot = (abs(Lu), abs(Lv)), slot
        on.S, on.box, on.hits, on.dent = S, (u0, u1, v0, v1), hits, dent
        return on

    def dress(self, on, much=1.):
        """Forty years of repairs on one plate: riveted patches, stiffeners, inspection covers, lifting eyes, climbing irons."""
        g, (Lu, Lv) = self.kit.gd, on.L
        u0, u1, v0, v1 = on.box
        if min(Lu, Lv) < .9 or Lu * Lv < 2.2:
            return
        spots = []
        for _ in range(int(g.poisson(min(Lu * Lv / 8., 2.2) * much))):
            a, b = g.uniform(.24, .76, 2)
            if any(math.hypot((a - x) * Lu, (b - y) * Lv) < 1.25 for x, y in spots):
                continue
            spots.append((a, b))
            k = g.uniform()
            q, n = on(a, b)
            if k < .62:
                strap = k > .46
                w, h, th = (g.uniform(.13, .19), min(Lv * .62, g.uniform(1.2, 2.6)), 0.) if strap else (g.uniform(.4, min(1.25, Lu * .5)), g.uniform(.32, min(.95, Lv * .5)), g.normal(0, .09))
                if strap:
                    b = .5
                c, s = math.cos(th), math.sin(th)
                W = lambda U, V_: on.S(u0 + (a + (c * U - s * V_) / Lu) * (u1 - u0), v0 + (b + (s * U + c * V_) / Lv) * (v1 - v0))

                def S(U, V_, e=1e-3, up=.030 if not strap else .045):
                    N = np.cross(W(U + e, V_) - W(U - e, V_), W(U, V_ + e) - W(U, V_ - e))
                    return W(U, V_) + N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12) * up
                o = self.sheet2(S, -w / 2, w / 2, -h / 2, h / 2, .09, .17, .012, 'paint', None, on.hits, dent=on.dent, far=g.uniform(.10, .45))         # not every repair has rusted
                self.rimbolts(o, .05 if not strap else w / 2 - .001, .15 if not strap else .26, .021)
            elif k < .78:
                r = g.uniform(.20, .34)
                self.disc(q - n * .03, n, r, .085, .015, 'paint', 36)
                self.bolt_ring(q + n * .055, n, r * .80, 8, .022)
                if g.uniform() < .5:
                    self.rungs([q + n * .05], [n], [np.cross(n, V(0, 0, 1)) + 1e-6], r * .8, .07, .011)
            elif k < .90:
                self.lug(q - n * .05, frame(n, unit(g.normal(0, 1, 3))), g.uniform(.24, .36))
            else:
                m = int(min(5, Lv * .5 / .34))
                P_ = [on(a, b + (i - m / 2) * .34 / Lv) for i in range(m)]
                if m:
                    self.rungs([x for x, _ in P_], [y for _, y in P_], [np.cross(y, on(a, b + .02)[0] - on(a, b)[0]) for _, y in P_])

    def rivet(self, p, n, r=.045, mat='ox_rivet', fine=False):
        """Hammered dome rivet, never quite the same twice."""
        g = self.kit.rng
        seg, k = (18, 6) if fine else (9, 3)
        N = unit(unit(n) + g.normal(0, .05, 3))
        R = frame(N, g.normal(0, 1, 3))
        r = r * g.uniform(.93, 1.06)
        hh = g.uniform(.52, .68)
        a = np.arange(seg) * 2 * math.pi / seg
        w = 1 + .035 * np.sin(2 * a + g.uniform(0, 6)) + .02 * np.sin(3 * a + g.uniform(0, 6))
        rings = [np.stack([r * 1.02 * w * np.cos(a), r * 1.02 * w * np.sin(a), np.full(seg, -r * .15)], 1)]
        for q in np.linspace(0, 1, k)[:-1] * math.pi / 2:
            rings.append(np.stack([r * w * math.cos(q) * np.cos(a), r * w * math.cos(q) * np.sin(a), np.full(seg, r * hh * math.sin(q) + r * .08)], 1))
        rings.append(np.stack([r * .12 * np.cos(a), r * .12 * np.sin(a), np.full(seg, r * (hh + .08))], 1))
        return self.loft(np.array(rings) @ R.T + V(p), mat, (False, True))

    def rimbolts(self, on, inset=.15, step=.6, r=.05, sides='abcd', mat='ox_rivet', fine=False, miss=.012):
        """Rivets along the rim of a plate. Each one leaves a rust halo and a run below it on that plate."""
        Lu, Lv = on.L
        a, b = inset / Lu, inset / Lv
        seen, g = [], self.kit.rng
        for s in sides:
            n = max(2, int((Lu if s in 'cd' else Lv) / step) + 1)
            for t in np.linspace(0, 1, n):
                q = {'a': (a, b + t * (1 - 2 * b)), 'b': (1 - a, b + t * (1 - 2 * b)), 'c': (a + t * (1 - 2 * a), b), 'd': (a + t * (1 - 2 * a), 1 - b)}[s]
                p, nn = on(*q)
                if any(np.linalg.norm(p - o) < step * .5 for o in seen):
                    continue
                seen.append(p)
                if g.uniform() < miss:                     # lost: a dark hole with a longer rust run
                    self.lathe(p + nn * .002, nn, [(0, 0), (0, r * .62)], 12, 'dark')
                else:
                    self.rivet(p, nn, r, mat, fine)
        self.rust(on.slot, np.array(seen), r)
        return self

    def rust(self, slot, pts, r):
        """Write halo and gravity run of rivets (local points) into the stain of the plate stored at 'slot'."""
        if not len(pts):
            return
        g = self.kit.rng
        W = pts @ self.R.T + self.t
        P, T = self.P[slot], self.T[slot]
        for p in W:
            d = P - p
            near = np.nonzero((np.abs(d[:, 0]) < 2) & (np.abs(d[:, 1]) < 2) & (d[:, 2] < 6 * r) & (d[:, 2] > -2.6))[0]
            if not len(near):
                continue
            q = d[near]
            dist = np.linalg.norm(q, axis=1)
            side = np.hypot(q[:, 0], q[:, 1])
            L = g.uniform(.12, .5) if g.uniform() < .72 else g.uniform(.6, 1.7)
            run = np.exp(-(side / (r * 1.25)) ** 2) * np.exp(np.minimum(q[:, 2], 0) / L) * (q[:, 2] < r) * g.uniform(.25, 1.)
            T[near] = np.maximum(T[near], np.maximum(np.exp(-(dist / (r * 2.1)) ** 2) * g.uniform(.7, 1.), run))

    def sweep(self, pts, up, prof, mat='paint', cap=True, smooth=True):
        """Carry a 2D outline (side, up; counter-clockwise) along the points."""
        Q, N = np.asarray(pts, float), np.asarray(up, float)
        if N.ndim == 1:
            N = np.tile(N, (len(Q), 1))
        T = np.gradient(Q, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        N = N - T * (N * T).sum(1, keepdims=True)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        A = np.cross(N, T)
        prof = ccw(prof)
        G = Q[:, None] + prof[None, :, :1] * A[:, None] + prof[None, :, 1:] * N[:, None]
        return self.loft(G, mat, (cap, cap), smooth)

    # ---- solids --------------------------------------------------------------------------------
    def extr(self, poly, z0, z1, R=None, t=(0, 0, 0), r=.04, seg=2, mat='paint', smooth=True):
        """2D outline pulled from z0 to z1 with rounded rims."""
        Q = ccw(poly)
        rings = []
        for z, s in ((z0, 1), (z1, -1)):
            a = [(r * (1 - math.sin(q)), r * (1 - math.cos(q))) for q in np.linspace(0, math.pi / 2, seg + 1)]
            a = a if s > 0 else a[::-1]
            for k, dz in a:
                rings.append(np.column_stack([inset2(Q, k) if k > 1e-9 else Q, np.full(len(Q), z + s * dz)]))
        G = np.array(rings)
        if R is not None:
            G = G @ np.asarray(R).T
        return self.loft(G + V(t), mat, smooth=smooth)

    def rbox(self, c, size, R=None, r=.06, seg=2, cell=None, mat='paint'):
        """Box with rounded edges, faces cut into cells so that the cast warp shows."""
        h = np.asarray(size, float) / 2
        r = min(r, h.min() * .98)
        ax = []
        for a in range(3):
            k = [h[a] - r + r * math.tan(q) for q in np.linspace(0, math.pi / 4, seg + 1)]
            n = max(1, int(round(2 * (h[a] - r) / cell))) if cell else 1
            ax.append(np.concatenate([[-x for x in k[::-1]], np.linspace(-(h[a] - r), h[a] - r, n + 1)[1:-1], k]))
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3
            B, D = np.meshgrid(ax[b], ax[d], indexing='ij')
            for s in (-1, 1):
                q = np.empty(B.shape + (3,))
                q[..., a], q[..., b], q[..., d] = s * h[a], B, D
                core = np.clip(q, -(h - r), h - r)
                v = q - core
                q = core + v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9) * r
                if R is not None:
                    q = q @ np.asarray(R).T
                self.grid(q + V(c), mat, flip=s > 0)
        return self

    def disc(self, c, axis, r, h, bev=.05, mat='paint', seg=48, dish=0.):
        """Thick round cap standing on c, slightly dished if wanted."""
        pr = [(0, r), (h - bev, r), (h - bev * .3, r - bev * .3), (h, r - bev)]
        if dish:
            pr += [(h, r * .72), (h, r * .72), (h - dish, r * .66), (h - dish, r * .66)]
        return self.lathe(c, axis, pr + [(pr[-1][0], 0)], seg, mat)

    def weld(self, pts, r=.025, mat='paint', per=5):
        """Weld bead with its ripples."""
        Q = np.asarray(pts, float)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        n = max(4, int(L[-1] / (r * .7)))
        s = np.linspace(0, L[-1], n)
        P = np.stack([np.interp(s, L, Q[:, a]) for a in range(3)], 1)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        X = np.cross(T, [.3, .2, .9])
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        Y = np.cross(T, X)
        rr = r * (1 + .16 * np.where(np.arange(n) % 2, 1, -1) + self.kit.rng.uniform(-.12, .12, n))
        a = np.arange(6) * math.pi / 3
        G = P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None])
        return self.loft(G, mat)

    # ---- fittings, all in real human sizes --------------------------------------------------------
    def hatch(self, c, R, w=.8, h=1.1, mat='paint', wheel=True):
        """Access door: frame, thick lid, two hinges, four dogs, hand wheel. R: x across, y up, z out."""
        R, c = np.asarray(R, float), V(c)
        q = lambda x, y, z: c + R @ V(x, y, z)
        fr = rrect(-w / 2 - .1, w / 2 + .1, -h / 2 - .1, h / 2 + .1, .2)
        self.extr(fr, -.05, .045, R, c, .015, 2, mat)
        self.extr(rrect(-w / 2, w / 2, -h / 2, h / 2, .15), .03, .10, R, c, .022, 2, mat)
        self.extr(rrect(-w / 2 + .1, w / 2 - .1, -h / 2 + .1, h / 2 - .1, .1), .09, .118, R, c, .012, 2, mat)
        for s in (-1, 1):
            self.cyl(q(-w / 2 - .03, s * h * .3 - .09, .09), q(-w / 2 - .03, s * h * .3 + .09, .09), .032, 12, .006, 'steel')
            self.box(q(-w / 2 + .07, s * h * .3, .112), (.2, .09, .02), R, .004, mat)
            for t in (-1, 1):
                self.box(q(t * w * .24, s * (h / 2 + .01), .105), (.05, .16, .035), R @ euler(0, 0, 12 * s * t), .008, 'steel')
        if wheel:
            z = R[:, 2]
            self.cyl(q(0, 0, .1), q(0, 0, .19), .025, 12, .004, 'steel')
            self.ring(q(0, 0, .19), z, .15, .125, .025, 24, .008, 'steel')
            for a in (0, 60, 120):
                d = R @ V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0) * .13
                self.cyl(q(0, 0, .19) - d, q(0, 0, .19) + d, .009, 8, .002, 'steel')
        return self

    def rungs(self, pts, up, side, w=.42, off=.16, r=.014, mat='steel'):
        """Bent rung irons, one per point, standing on the surface."""
        for q, n, s in zip(np.atleast_2d(pts), np.atleast_2d(up), np.atleast_2d(side)):
            n, s = unit(n), unit(s)
            self.cable([q - s * w / 2, q - s * w / 2 + n * off * .8, q - s * w * .46 + n * off, q + s * w * .46 + n * off, q + s * w / 2 + n * off * .8, q + s * w / 2], r, 6, mat, 2)
        return self

    def rail(self, pts, up, h=1.05, r=.02, mat='steel', gap=None, mid=True):
        """Handrail: posts with foot plates and two bars. gap = index of a post where the bars are torn off."""
        Q, N = np.asarray(pts, float), np.asarray(up, float)
        if N.ndim == 1:
            N = np.tile(N, (len(Q), 1))
        N = np.array([unit(unit(n) * .35 + V(0, 0, 1) * .65) for n in N])
        jit = self.kit.rng.normal(0, .022, (len(Q), 3))
        T = Q + N * h + jit
        for i in range(len(Q)):
            self.cyl(Q[i], T[i], r, 8, .002, mat)
            self.box(Q[i] + N[i] * .012, (.13, .13, .024), frame(N[i]), .004, mat)
        run = [range(len(Q))] if gap is None else [range(0, gap + 1), range(gap + 1, len(Q))]
        for ids in run:
            if len(ids) > 1:
                self.cable([T[i] for i in ids], r * 1.05, 8, mat, 3)
                if mid:
                    self.cable([Q[i] + (T[i] - Q[i]) * .52 for i in ids], r * .75, 6, mat, 3)
        return self

    def lug(self, c, R, s=.5, mat='paint'):
        """Cast lifting eye. R: x along the lug, z away from the surface."""
        R, c = np.asarray(R, float), V(c)
        a = np.radians(np.linspace(-20, 200, 17))
        out = np.array([(s * .5 * math.cos(q), s * .62 + s * .5 * math.sin(q)) for q in a])
        out = np.concatenate([[(s * .85, 0), (s * .62, s * .22)], out, [(-s * .62, s * .22), (-s * .85, 0)]])
        hole = np.array([(s * .24 * math.cos(q), s * .62 + s * .24 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 20, False)])
        M = np.stack([R[:, 0], R[:, 2], -R[:, 1]], 1)
        t = s * .19
        # ring built as a loft between outline and hole, both sides
        n = 64
        A = np.linspace(0, 2 * math.pi, n, False)
        o2 = []
        for q in A:                                              # outline as seen from the hole
            d = np.array([math.cos(q), math.sin(q)])
            o = np.array([0, s * .62])
            best = 0
            for i in range(len(out)):
                p0, p1 = out[i], out[(i + 1) % len(out)]
                m_ = np.array([d, p0 - p1]).T
                if abs(np.linalg.det(m_)) > 1e-9:
                    x = np.linalg.solve(m_, p0 - o)
                    if x[0] > best and -1e-6 <= x[1] <= 1 + 1e-6:
                        best = x[0]
            o2.append(o + d * best)
        o2 = np.array(o2)
        h2 = np.stack([s * .24 * np.cos(A), s * .62 + s * .24 * np.sin(A)], 1)
        k = s * .05
        cen = np.array([0, s * .62])
        sh = lambda P, q: cen + (P - cen) * (1 + q / np.linalg.norm(P - cen, axis=1, keepdims=True))
        rings = [np.column_stack([p, np.full(n, z)]) for p, z in ((h2, -t + k), (sh(h2, k), -t), (sh(o2, -k), -t), (o2, -t + k), (o2, t - k), (sh(o2, -k), t), (sh(h2, k), t), (h2, t - k), (h2, -t + k))]
        G = np.array(rings) @ M.T + c
        return self.loft(G, mat, (False, False))


class Limb:
    """Casting along local z. stations = [(z, cx, cy, width x, width y, squareness)], squareness 2 = round,
    5 = boxy. S(angle in turns, z) is the surface."""
    def __init__(self, st):
        a = np.array(st, float)
        self.z0, self.z1 = a[0, 0], a[-1, 0]
        self.f = [spl(a[:, 0], a[:, i]) for i in range(1, 6)]

    def S(self, off=0.):
        def f(U, Z):
            U, Z = np.asarray(U, float), np.asarray(Z, float)
            cx, cy, wx, wy, n = (g(np.clip(Z, self.z0, self.z1)) for g in self.f)
            c, s = np.cos(2 * np.pi * U), np.sin(2 * np.pi * U)
            r = (np.abs(c / (wx / 2 + off)) ** n + np.abs(s / (wy / 2 + off)) ** n) ** (-1 / n)
            return np.stack([cx + c * r, cy + s * r, Z], -1)
        return f

    def solid(self, p, z0=None, z1=None, off=0., nu=48, nz=12, mat='paint_dark', r=.08):
        z0, z1 = self.z0 if z0 is None else z0, self.z1 if z1 is None else z1
        U = np.arange(nu) / nu
        rings = []
        for z, o in [(z0, -r)] + [(z, 0) for z in np.linspace(z0 + r, z1 - r, nz)] + [(z1, -r)]:
            rings.append(self.S(off + o)(U, np.full(nu, z)))
        return p.loft(rings, mat)

    def clad(self, p, us, zs, off=.12, thick=.12, gap=.05, cell=.1, r=.03, mat='paint', lip=None, bolts=None, skip=None, hits=(), jitter=.02, lap=0., dent=.012, dress=1.):
        """Plates around the limb. us = seams in turns, zs = seams along it. bolts = (inset, step, radius).
        lap: like roof tiles, each plate lifts by this much towards its far end (+z; negative: towards -z) and covers the next."""
        res = {}
        for i in range(len(us) - 1):
            for j in range(len(zs) - 1):
                if skip and skip(i, j):
                    continue
                l, a, b = p.kit.rng.uniform(0, jitter), zs[j] + gap / 2, zs[j + 1] - gap / 2
                if lap > 0 and j < len(zs) - 2:
                    b += gap + .10
                if lap < 0 and j > 0:
                    a -= gap + .10
                def S(U, Z, l=l, z0=zs[j], z1=zs[j + 1]):
                    t = np.clip((np.asarray(Z, float) - z0) / (z1 - z0), -.2, 1.2)
                    return self.S(off + l + (lap * t if lap >= 0 else -lap * (1 - t)))(U, Z)
                m = S(np.array([(us[i] + us[i + 1]) / 2 - 1e-3, (us[i] + us[i + 1]) / 2 + 1e-3]), np.full(2, (zs[j] + zs[j + 1]) / 2))
                g = gap / 2 / (np.linalg.norm(m[1] - m[0]) / 2e-3)
                gd, more = p.kit.gd, []
                for _ in range(int(gd.poisson(min(3., np.linalg.norm(m[1] - m[0]) / 2e-3 * (us[i + 1] - us[i]) * (zs[j + 1] - zs[j]) / 9.)))):
                    c = S(np.array([gd.uniform(us[i], us[i + 1])]), np.array([gd.uniform(a, b)]))[0]
                    w = gd.uniform(.35, .95)
                    more.append((c, w, w * gd.uniform(.07, .16)))                        # knocks from forty years ago
                on = p.sheet2(S, us[i] + g, us[i + 1] - g, a, b, thick, cell, r, mat, lip, [*hits, *more], dent=dent * 1.5)
                if bolts:
                    p.rimbolts(on, *bolts)
                    if dress:
                        p.dress(on, dress)
                res[i, j] = on
        return res
