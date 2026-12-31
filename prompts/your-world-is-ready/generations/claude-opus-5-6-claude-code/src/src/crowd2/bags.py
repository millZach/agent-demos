"""Bags of the crowd: built like real ones, from panels with seams and piping, and their straps lie taut on the coat that is really worn.
Same names and same calls as people/props.py, so one line at the end of props.py switches them in:   from crowd2 import bags; bags.install(globals())
    backpack(p, col, seed, size, two, kind)     kind "roll" (waxed canvas, two leather straps) | "school" (nylon, front pocket, zips, bottle) | "slim" (matte, one upright zip); None = by the dice
    crossbag(p, side, col)  messenger with a flap, strap across the body          handbag(p, side, col)   small leather bag, over the shoulder
    shopping(side, col)     paper bag with fold lines and cord, or cotton tote (paper=False), in the hand          briefcase(side, col)  smooth leather, worn corners, in the hand
and in join.make, as soon as the pieces L have X0:   T = [q for f in c.get("things", []) for q in f(p, c)]; bags.lay(T, L, Z, S)      (sets X1 and W of the bags, tucks the hair under a rucksack)
and before store:   bags.hair(strands, T, Z)
Pieces: V rest pose, W (26 bones), Q, uv in metres, col with the distance to the nearest seam as 4th number (/.04), mat bags_*.  No cache, numpy only."""
import math

import numpy as np

from people import body, props
from people.mocap import J

ALL = props.ALL
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
KINDS = ("roll", "school", "slim")
BLACK, BRASS, STEEL = (.014, .014, .015), (.42, .30, .12), (.36, .36, .37)


def install(g):
    g.update(backpack=backpack, crossbag=crossbag, handbag=handbag, shopping=shopping, briefcase=briefcase)


# ---------------------------------------------------------------- small geometry
def grid(n, m, closed=False):
    """faces of n rows of m points; rows run away from the reader, points counter-clockwise: normals outwards"""
    i, j = [x.ravel() for x in np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing="ij")]
    return np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m], 1)


def rrect(a, b, r, n):
    """round rectangle, counter-clockwise, evenly spaced, starts at the right in the middle"""
    P = [(a, 0)]
    for cx, cy, w0 in ((a - r, b - r, 0), (r - a, b - r, 90), (r - a, r - b, 180), (a - r, r - b, 270)):
        t = np.radians(w0 + np.linspace(0, 90, 13))
        P += list(zip(cx + r * np.cos(t), cy + r * np.sin(t)))
    P = np.array(P + [(a, 0)])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def strip(X, N, w, th, sec="flat"):
    """band along X, outside N: half width w, thickness th. -> V, Q, uv (across, along), distance to its edge"""
    X, N = np.asarray(X, float), np.asarray(N, float)
    w, th = np.broadcast_to(np.asarray(w, float), (len(X),)), np.broadcast_to(np.asarray(th, float), (len(X),))
    t = unit(np.gradient(X, axis=0))
    N = unit(N - (N * t).sum(1, keepdims=True) * t)
    b = np.cross(t, N)
    S = np.array([(1, -.93), (1.03, 0), (1, .93), (.4, 1), (0, .93), (0, -.93), (.4, -1)]) if sec == "flat" else np.array([(.62, -.90), (.95, -.66), (1.05, 0), (.95, .66), (.62, .90), (.25, 1), (0, .88), (0, 0), (0, -.88), (.25, -1)])
    V = X[:, None] + S[None, :, :1] * th[:, None, None] * N[:, None] + S[None, :, 1:] * w[:, None, None] * b[:, None]
    m = len(S)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(len(X) - 1), np.arange(m), indexing="ij")]
    Q = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], 1)
    e = np.arange(m)
    k = (len(X) - 1) * m
    cap = [(e[a], e[0], e[a + 1], e[a + 1]) for a in range(1, m - 1)] + [(k + e[0], k + e[a], k + e[a + 1], k + e[a + 1]) for a in range(1, m - 1)]
    cap = [(q[1], q[2], q[0], q[0]) for q in cap[:m - 2]] + cap[m - 2:]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    uv = np.stack([np.broadcast_to(S[None, :, 1] * w[:, None], (len(X), m)), np.broadcast_to(s[:, None], (len(X), m))], -1).reshape(-1, 2)
    return V.reshape(-1, 3), np.concatenate([Q, np.array(cap)]), uv, ((1 - np.abs(S[None, :, 1])) * w[:, None]).ravel()


class Kit:
    """the stiff part of a bag in its own axes: u to the side, v up, n away from the body"""

    def __init__(self, seed):
        self.L, self.r = [], np.random.default_rng(seed + 501)

    def add(self, V, Q, mat, col, uv=None, seam=None, thick=0.0):
        V = np.asarray(V, float).reshape(-1, 3)
        n = len(V)
        c = np.broadcast_to(np.asarray(col, float), (n, 3))
        s = np.full(n, .04) if seam is None else np.asarray(seam, float).ravel()
        self.L.append(dict(V=V, Q=np.asarray(Q, int), mat="bags_" + mat, col=np.concatenate([c, np.clip(s / .04, 0, 1)[:, None]], 1), uv=(V[:, :2] if uv is None else np.asarray(uv, float).reshape(-1, 2)), thick=thick))

    def band(self, X, N, w, th, mat, col, sec="flat"):
        V, Q, uv, e = strip(X, N, w, th, sec)
        self.add(V, Q, mat, col, uv, e)

    def pipe(self, X, r, mat, col, closed=False, n=6):
        V, Q = props.tube(X, r, n, closed=closed)
        self.add(V, Q, mat, col, V[:, :2] * 0 + V[:, 1:3])

    def creases(self, a, b, k, amp, low=.6):
        """a few long soft folds that start at the edge, where cloth is held, and run out: no lumps"""
        r, F = self.r, []
        for i in range(k):
            t = r.uniform(0, 2 * np.pi)
            if r.random() < low:                                              # most of them at the lower corners, the load hangs there
                t = (-.25 * np.pi if r.random() < .5 else -.75 * np.pi) + r.normal(0, .35)
            p0 = np.array([a * np.cos(t), b * np.sin(t)]) * 1.02
            d = unit(np.array([-np.cos(t) * a, -np.sin(t) * b * .6]) + r.normal(0, .035, 2))
            F.append((p0, d, r.uniform(.07, .15), r.uniform(.006, .011), amp * r.uniform(.6, 1.2) * (1 if r.random() < .5 else -1)))

        def f(u, v):
            o = 0 * u
            for p0, d, ln, wd, am in F:
                x, y = u - p0[0], v - p0[1]
                s, q = x * d[0] + y * d[1], -x * d[1] + y * d[0]
                o = o + am * np.exp(-(q / (wd * (1 + 1.2 * np.clip(s / ln, 0, 1)))) ** 2) * ss(1 - s / ln) * (s > -.02)
            return o
        return f

    def pouch(self, a, b, r, d, bulge=.02, sag=.01, taper=0.0, mat="nylon", col=BLACK, side=None, pipe=None, at=(0, 0), base=None, folds=4, amp=.0025, slack=.0, belly=.22, back=True, n=72, rows=(0, .22, .42, .6, .75, .87, .95, 1.0), low=.6, side_mat=None, more=None):
        """soft box: front panel, side strip all round, back; piping on the edges. d = depth. The lower half hangs fuller.
        remembers self.front(u, v) -> n of its front, self.edge = outline, self.half(v) -> half width"""
        O = rrect(a, b, r, n)
        u, v = O[:, 0].copy(), O[:, 1].copy()
        k = v / b
        u *= 1 + taper * k + .035 * ss(-k) * (sag > 0)                           # fuller at the bottom
        v -= sag * (1 - np.clip(np.abs(u) / a, 0, 1) ** 2.4) * ss(-k) + slack * (1 - (np.abs(u) / a) ** 2) * ss(k)
        O = np.stack([u, v], 1)
        c0 = self.creases(a, b, folds, amp, low) if folds else (lambda u, v: 0 * u)
        cr = c0 if more is None else (lambda u, v: c0(u, v) + more(u, v))
        dep = lambda v: d * (1 - belly * .5 + belly * ss(.5 - v / b * .62))
        hw = lambda q: np.interp(q, *_mono(O))
        bs = base or (lambda u, v: 0 * u)

        def front(u, v, rho=None):
            if rho is None:
                rho = np.clip(np.maximum(np.abs(u) / np.maximum(hw(v), 1e-4), np.where(v > 0, v / O[:, 1].max(), v / O[:, 1].min())), 0, 1)
            m = 1 - rho ** 2.6
            return bs(u, v) + dep(v) + bulge * m * (.75 + .5 * ss(.5 - v / b * .6)) + cr(u, v) * (1 - rho ** 6) * np.minimum(1, 3 * m + .25)
        R = np.asarray(rows)[:, None]
        U, V_ = R * O[None, :, 0], R * O[None, :, 1]
        up = lambda u, v, nn: np.stack([u + at[0], v + at[1], nn], -1)
        F = up(U, V_, front(U, V_, np.broadcast_to(R, U.shape)))
        self.add(F, grid(len(rows), n, True), mat, col, np.stack([U + at[0], V_ + at[1]], -1), (1 - R) * np.linalg.norm(O, axis=1)[None])
        nn = np.stack([np.roll(O[:, 1], -1) - np.roll(O[:, 1], 1), -(np.roll(O[:, 0], -1) - np.roll(O[:, 0], 1))], 1)
        nn = unit(nn)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]
        t = np.linspace(0, 1, 8)[:, None]
        f1, f0 = front(O[:, 0], O[:, 1], np.ones(n)), bs(O[:, 0], O[:, 1]) - (.002 if base else 0)
        out = (.004 + .010 * min(d / .1, 1)) * np.sin(np.pi * t).clip(0) ** .8
        wav = 1 + .35 * np.sin(L / .035 + 2 * np.sin(L / .05))[None] * (folds > 0)
        self.wav = wav[0]
        G = up(O[None, :, 0] + nn[None, :, 0] * out * wav, O[None, :, 1] + nn[None, :, 1] * out * wav, f1[None] * (1 - t) + f0[None] * t)
        dn = np.abs(f1 - f0)[None]
        self.add(G, grid(8, n, True), side_mat or mat, side if side is not None else np.asarray(col) * .82, np.stack([np.broadcast_to(L[None], (8, n)), (1 - t) * dn], -1), np.minimum(t, 1 - t) * dn)
        if back:
            B = up(R[::-1] * O[None, :, 0], R[::-1] * O[None, :, 1], np.broadcast_to(f0[None], U.shape))
            self.add(B, grid(len(rows), n, True), mat, np.asarray(col) * .55, np.stack([B[..., 0], B[..., 1]], -1))
        if pipe is not None:
            E = up(O[:, 0] + nn[:, 0] * .0010, O[:, 1] + nn[:, 1] * .0010, f1 + .0004)
            self.pipe(E, .0024, "web", pipe, True)
            if back:
                self.pipe(up(O[:, 0] + nn[:, 0] * .0010, O[:, 1] + nn[:, 1] * .0010, f0 + .001), .0024, "web", pipe, True)
        self.front, self.edge, self.nn, self.half, self.f1, self.f0, self.at, self.o_ = front, O, nn, hw, f1, f0, at, out.max()
        return self

    def on_front(self, u, v, up=.0):
        """points on the front panel -> places and normals"""
        u, v = np.asarray(u, float) + 0.0, np.asarray(v, float) + 0.0
        u, v = np.broadcast_arrays(u, v)
        e = .003
        f = self.front
        g = np.stack([-(f(u + e, v) - f(u - e, v)) / (2 * e), -(f(u, v + e) - f(u, v - e)) / (2 * e), np.ones_like(u)], -1)
        g[..., :2] = np.clip(g[..., :2], -1.2, 1.2)
        g = unit(g)
        return np.stack([u + self.at[0], v + self.at[1], f(u, v)], -1) + g * up, g

    def on_side(self, j, t=.5, up=.0):
        """points on the strip round the edge: j = number along the outline, t = 0 front .. 1 back"""
        j = np.asarray(j, float)
        n = len(self.edge)
        a = np.floor(j).astype(int); w = (j - a)[..., None]
        g = lambda A: A[a % n] * (1 - w) + A[(a + 1) % n] * w if A.ndim > 1 else A[a % n] * (1 - w[..., 0]) + A[(a + 1) % n] * w[..., 0]
        O, N, f1, f0 = g(self.edge), unit(g(self.nn)), g(self.f1), g(self.f0)
        o = self.o_ * np.sin(np.pi * t).clip(0) ** .8 * g(self.wav) + up
        return np.stack([O[..., 0] + N[..., 0] * o + self.at[0], O[..., 1] + N[..., 1] * o + self.at[1], f1 * (1 - t) + f0 * t], -1), np.stack([N[..., 0], N[..., 1], 0 * f1], -1)

    def slab(self, c, h, turn, mat, col, edge=None):
        """book, newspaper: box with its own points on every side; edge = colour of the paper between the covers"""
        co, si = math.cos(turn), math.sin(turn)
        for ax in range(3):
            for sg in (-1, 1):
                i, j = [q for q in range(3) if q != ax]
                P = np.zeros((4, 3))
                P[:, i], P[:, j], P[:, ax] = np.array([-1, 1, 1, -1]) * h[i], np.array([-1, -1, 1, 1]) * h[j], sg * h[ax]
                n = np.cross(P[1] - P[0], P[2] - P[0])
                P = np.stack([P[:, 0] * co - P[:, 1] * si, P[:, 0] * si + P[:, 1] * co, P[:, 2]], 1) + c
                self.add(P, [[0, 1, 2, 3]] if n[ax] * sg > 0 else [[3, 2, 1, 0]], mat, col if edge is None or ax == 2 else edge)

    def zip(self, X, N, sliders=(), tape=BLACK, metal=STEEL, w=.0085):
        """tape with a row of teeth, sliders with pullers that hang down"""
        self.band(X, N, w, .0012, "web", tape)
        self.band(X + unit(N) * .0011, N, .0028, .0011, "zip", np.asarray(metal) * .7)
        for i in sliders:
            i = int(np.clip(i, 1, len(X) - 2))
            t, n = unit(X[i + 1] - X[i - 1]), unit(N[i])
            c = X[i] + n * .003
            self.band(np.stack([c - t * .006, c, c + t * .006]), np.tile(n, (3, 1)), .0045, .003, "metal", metal)
            d = np.array([0, -1.0, 0]) - n * n[1] * -1.0
            d = unit(d * .9 + n * .12) if np.linalg.norm(d) > .2 else unit(np.array([.2, 0, 1.0]))
            self.band(np.stack([c + n * .0035 + d * x for x in (0, .010, .022)]), np.tile(n, (3, 1)), (.0028, .0034, .0034), .0014, "metal", metal)
            self.band(np.stack([c + n * .0032 + d * x for x in (.020, .032, .046)]), np.tile(n, (3, 1)), (.0030, .0040, .0036), .0024, "web", tape)

    def buckle(self, c, n, t, w, col=BRASS, h=.022):
        """frame with a pin; t = direction of the strap"""
        n, t = unit(np.asarray(n, float)), unit(np.asarray(t, float))
        b = np.cross(t, n)
        a = np.arange(24) / 24 * 2 * np.pi
        q = np.stack([np.cos(a), np.sin(a)], 1)
        q = np.sign(q) * np.abs(q) ** .45
        self.pipe(c + n * .004 + q[:, :1] * (w + .004) * b + q[:, 1:] * h / 2 * t, .0017, "metal", col, True, 5)
        self.pipe(np.stack([c + n * .0050 + t * h * .45, c + n * .0062, c + n * .0055 - t * h * .52]), .0013, "metal", col, False, 5)


def _mono(O):
    """half width as a function of the height, for np.interp"""
    m = O[:, 0] >= 0
    v, u = O[m, 1], O[m, 0]
    o = np.argsort(v)
    return v[o], u[o]


# ---------------------------------------------------------------- the coat that is really worn
class Cloth:
    """outermost cloth of the settled clothes in the stance: what a bag lies against"""

    def __init__(self, P, W, Z, S):
        arm = [J[s + n] for s in ("Left", "Right") for n in ("Arm", "ForeArm", "Hand")]
        W = np.concatenate([W, np.zeros((len(W), ALL - W.shape[1]))], 1) if W.shape[1] < ALL else W
        m = W[:, arm].sum(1) < .55
        self.P, self.W, self.Z = P[m], W[m], Z
        at = lambda n: Z[J[n], :, :3] @ S[J[n]] + Z[J[n], :, 3]
        self.at = at
        self.hip, nk = at("Hips"), at("Neck")
        self.ax = (nk - self.hip) * .74
        self.R = Z[J["Spine1"], :, :3]
        self.nk, self.sh = nk, {s: at(("Left" if s < 0 else "Right") + "Arm") for s in (-1, 1)}
        self.H = np.linalg.norm(S[J["Head"]][2]) / .878

    @classmethod
    def bare(cls, p):
        """no clothes known yet: the body, a finger thicker"""
        from crowd2 import form
        V, Q, W = form.mesh(p, .034)
        return cls(V + body.normals(V, np.asarray(Q)) * .014, np.asarray(W), np.tile(np.eye(3, 4), (26, 1, 1)), body.skeleton(p))

    def axis(self, X):
        return self.hip + self.ax * np.clip((X - self.hip) @ self.ax / (self.ax @ self.ax), 0, 1)[:, None]

    def reach(self, a, o, wid):
        """how far the cloth goes from a in the direction o, in a tube of the radius wid"""
        r = np.zeros(len(a))
        for i in range(len(a)):
            D = self.P - a[i]
            h = D @ o[i]
            m = (h > .02) & ((D * D).sum(1) - h * h < wid[i] ** 2)
            r[i] = h[m].max() if m.any() else 0
        return r

    def taut(self, G, fixed, wid, gap, pin=None, n=26):
        """a string through the guide G, pulled tight over the cloth. fixed = points that do not move; pin = (mask, direction): these points stay in their plane"""
        X = G.copy()
        for k in range(n):
            Y = X.copy()
            Y[1:-1] = .25 * X[1:-1] * 2 + .25 * (X[2:] + X[:-2])
            Y[1:-1] = .5 * Y[1:-1] + .25 * (Y[2:] + Y[:-2])
            if pin is not None:
                m, e = pin
                Y[m] += ((G[m] - Y[m]) @ e)[:, None] * e
            if k % 3 == 0 or k > n - 4:
                a = self.axis(Y)
                o = unit(Y - a)
                self.h = self.reach(a, o, wid)
                self.o, self.a = o, a
            d = ((Y - self.a) * self.o).sum(1)
            Y += self.o * np.maximum(self.h + gap - d, 0)[:, None] * (self.h > 0)[:, None]
            Y[fixed] = G[fixed]
            X = Y
        return X, unit(X - self.axis(X))

    def near(self, X, k=10):
        W = np.zeros((len(X), self.W.shape[1]))
        for a in range(0, len(X), 200):
            d = ((X[a:a + 200, None] - self.P[None]) ** 2).sum(2)
            i = np.argpartition(d, k, 1)[:, :k]
            W[a:a + 200] = self.W[i].mean(1)
        return W


def resample(X, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, X[:, i]) for i in range(3)], 1)


def even(X, n):
    """smooth curve through the points, n even steps"""
    k = np.linspace(0, len(X) - 1, (len(X) - 1) * 12 + 1)
    return resample(np.stack([props.catmull(X[:, i], k) for i in range(3)], 1), n)


def soft(A, k=2):
    for _ in range(k):
        A = np.concatenate([A[:1], .5 * A[1:-1] + .25 * (A[2:] + A[:-2]), A[-1:]])
    return A


# ---------------------------------------------------------------- what somebody wears
class Worn:
    """a bag on the body: `place` finds frame and straps on the given cloth; always the same points in the same order"""

    def __init__(self, p, kit, how):
        self.p, self.kit, self.how = p, kit, how

    def build(self, C):
        return getattr(self, "_" + self.how[0])(C, *self.how[1:])

    def stiff(self, O, F, W):
        """pieces of the kit at place O with the axes F (columns u, v, n), all with the weights W"""
        out = []
        for q in self.kit.L:
            out.append(dict(q, X=O + q["V"] @ F.T, W=np.tile(W, (len(q["V"]), 1))))
        return out

    def strap(self, C, X, N, w, th, mat, col, Wb, ends, sec="flat"):
        """band on the body; close to its ends it goes with the bag"""
        V, Q, uv, e = strip(X, N, w, th, sec)
        W = C.near(X)
        W = soft(soft(W, 3), 3)
        k = np.zeros(len(X))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        if ends[0]:
            k = np.maximum(k, ss(1 - s / .10))
        if ends[1]:
            k = np.maximum(k, ss(1 - (s[-1] - s) / .10))
        W = W * (1 - k)[:, None] + Wb * k[:, None]
        m = len(V) // len(X)
        return dict(V=V, X=V, Q=Q, uv=uv, mat="bags_" + mat, col=np.concatenate([np.broadcast_to(np.asarray(col, float), (len(V), 3)), np.clip(e / .04, 0, 1)[:, None]], 1), W=np.repeat(W, m, 0), thick=0.0)

    # ---- on the back
    def _back(self, C, st):
        H, R = C.H, C.R
        x, y, z = R.T
        o = C.at("Spine1")
        L = (C.P - o) @ R
        top = max(np.percentile(L[(np.abs(np.abs(L[:, 0]) - .062 * H) < .02) & (np.abs(L[:, 1]) < .06), 2], 98), .06 * H)      # top of the shoulders under the straps
        a, b = st["a"], st["b"]
        zc = top - .035 - st.get("low", 0) - b
        m = (np.abs(L[:, 0]) < .11) & (L[:, 2] < zc + b) & (L[:, 2] > zc - b) & (L[:, 1] < 0)
        q = L[m] if m.sum() > 10 else np.array([[0, -.12, zc]])
        # the bag presses the loose cloth flat: it leans on the back, folds that stand off go into it (nobody sees them there), at most 5 cm
        best = None
        for be in np.linspace(-.10, .08, 37):
            r = -q[:, 1] - be * (q[:, 2] - zc)
            al = max(np.percentile(r, 72) + .004, np.percentile(r, 99.5) - .05)
            if best is None or al + .03 * abs(be) < best[0]:
                best = (al + .03 * abs(be), al, be)
        _, al, be = best
        n = unit(-y - z * be)                                                    # outwards; -y = al + be (z - zc)
        v = unit(np.cross(n, x)); u = np.cross(v, n)
        F = np.stack([u, v, n], 1)
        O = o + R @ np.array([0, -al - .004, zc])
        Wb = np.zeros(ALL); Wb[J["Spine1"]], Wb[J["Spine"]] = .75, .25
        self.back = (O, F, a, b, st.get("depth", .12))
        out = self.stiff(O, F, Wb)
        w0, tp = st.get("pad", .030), st.get("padth", .011)
        for s in (-1, 1):
            A = O + F @ np.array([s * .048, b - .022, .003])
            E = O + F @ np.array([s * (a - .006), -b + .055, .016])
            sx = s * .066 * H
            g = lambda *k: o + R @ np.array(k)
            fr = np.percentile(L[(np.abs(L[:, 0] - sx) < .03) & (np.abs(L[:, 2] - (top - .13)) < .05), 1], 97) if len(L) > 300 else .12
            G1 = even(np.array([A, g(s * .055 * H, -al * .62, top + .000), g(sx, -.01, top + .035), g(sx * 1.05, fr * .75, top - .03), g(sx * 1.12, fr + .025, top - .105), g(sx * 1.22, fr + .020, top - .185)]), 34)
            e = R[:, 0]
            pn = np.ones(len(G1), bool); fx = np.zeros(len(G1), bool); fx[0] = True
            wd = np.full(len(G1), w0 * .8)
            X, N = C.taut(np.concatenate([G1, G1[-1:] + (0, 0, -.02)]), np.r_[fx, False], np.r_[wd, wd[-1:]], .0025, (np.r_[pn, True], e), 24)
            X, N = X[:-1], N[:-1]
            N[:4] = N[:4] * np.linspace(0, 1, 4)[:, None] + n * np.linspace(1, 0, 4)[:, None]
            N = soft(unit(N), 4)
            X = soft(X, 1)
            q_ = np.linspace(0, 1, len(X))
            w = w0 * (.80 + .22 * np.sin(np.pi * np.clip(q_ * 1.1, 0, 1)) - .30 * ss((q_ - .80) / .20))
            out.append(self.strap(C, X, N, w, tp * (.55 + .45 * np.sin(np.pi * q_).clip(0) ** .5), st["pmat"], st["pcol"], Wb, (True, False), "pad"))
            # thin band from the end of the pad under the arm to the lower corner of the bag, tight
            P0 = X[-1] - N[-1] * .001
            sd = lambda yy, zz: g(s * .115 * H, yy, zz)
            zl = (E - o) @ R[:, 2]
            zp = (P0 - o) @ R[:, 2]
            G2 = even(np.array([X[-4] + N[-4] * .002, P0, sd(.05, zp * .62 + zl * .38), sd(-.03, zp * .30 + zl * .70), E]), 26)
            fx = np.zeros(26, bool); fx[[0, 1, -1]] = True
            Y, M = C.taut(G2, fx, np.full(26, .012), .0016, None, 30)
            out.append(self.strap(C, Y, soft(unit(M), 2), .0105, .0014, "web", st["web"], Wb, (False, True)))
            # ladder buckle and the end that hangs from it
            t = unit(X[-1] - X[-3])
            K = Kit(0)
            c = P0 + N[-1] * .003 + t * .004
            K.band(np.stack([c - t * .010, c, c + t * .010]), np.tile(N[-1], (3, 1)), .0165, .0045, "shell", BLACK)
            wn = C.near(P0[None])
            for k_ in K.L:
                out.append(dict(k_, X=k_["V"], W=np.tile(wn, (len(k_["V"]), 1))))
            h = np.linspace(0, .075, 7)[:, None]
            T = P0 + N[-1] * .0045 + h * unit(t * .4 + np.array([0, 0, -1.0]))
            d = C.axis(T); oo = unit(T - d)
            far = C.reach(d, oo, np.full(7, .012))
            T = T + oo * (np.where(far > 0, far + .003, 0) - ((T - d) * oo).sum(1)).clip(-.012, .03)[:, None]
            T[0] = P0 + N[-1] * .0045
            out.append(self.strap(C, soft(T, 2), soft(np.tile(N[-1], (7, 1)), 1), .0105, .0014, "web", st["web"], Wb, (False, False)))
        return out

    # ---- on a strap: at the side
    def _side(self, C, side, st):
        H, R, p = C.H, C.R, self.p
        a, b = st["a"], st["b"]
        turn = np.radians(st["turn"])
        fw = C.Z[J["Hips"], :, :3] @ np.array([0, 1.0, 0]); fw[2] = 0; fw = unit(fw)
        ri = np.array([fw[1], -fw[0], 0])
        n = unit(ri * side * np.cos(turn) - fw * np.sin(turn))
        v = np.array([0, 0, 1.0]); u = np.cross(v, n)
        z = st["z"] * H
        c = C.hip * (1, 1, 0) + v * z + u * st.get("ahead", 0) * (1 if side < 0 else -1) * -1
        D = C.P - c
        m = (np.abs(D @ u) < a * .75) & (np.abs(D[:, 2]) < b)
        off = np.percentile((D @ n)[m], 98.5) if m.sum() > 5 else .17
        O = c + n * (off + .003)
        F = np.stack([u, v, n], 1)
        Wb = np.zeros(ALL); Wb[J["Hips"]], Wb[J["Spine"]] = .6, .4
        out = self.stiff(O, F, Wb)
        o = C.at("Spine1")
        g = lambda *k: o + R @ np.array(k)
        L = (C.P - o) @ R
        ws = st["over"] * side                                                  # which shoulder: +1 the same, -1 the other one
        for dn, dx in st["straps"]:
            sx = ws * (dx + (.060 if st["over"] < 0 else .078)) * H
            m = (np.abs(L[:, 0] - sx) < .02) & (np.abs(L[:, 1]) < .06)
            top = np.percentile(L[m, 2], 98) if m.sum() > 3 else .09 * H
            P = [O + F @ np.array(k) for k in st["hang"](dn)]                      # back end, front end
            back, front = (P[0], P[1]) if (P[0] - P[1]) @ fw < 0 else (P[1], P[0])
            mid = g(sx, -.004, top + .02)
            q = L[np.abs(L[:, 0]) < .10]
            fr = lambda zz: np.percentile(q[np.abs(q[:, 2] - zz) < .04, 1], 97) if (np.abs(q[:, 2] - zz) < .04).any() else .13
            lf, H_ = (front - o) @ R, C.H
            if st["over"] > 0:                                                  # over the chest, under the arm, to the bag behind it
                way = [g(sx, .050, top - .012), g(sx * 1.02, fr(top - .11) + .01, top - .115), g(side * .104 * H_, .030, top - .118 * H_)]
                pin2 = 2
            else:                                                               # across the chest, round the side, to the bag
                zs = lf[2] * .55 + top * .45
                way = [g(sx, .050, top - .012), g(sx * .45, fr(top - .13) + .02, top - .13), g(side * .040 * H_, fr(zs) + .02, zs + .05), g(side * .108 * H_, .045, zs - .07)]
                pin2 = None
            G = np.concatenate([resample(np.array([back, g(sx, -.050, top - .006)]), 12), [mid], even(np.array(way + [front]), 18)])
            fx = np.zeros(31, bool); fx[[0, -1]] = True
            if pin2:
                fx[13 + np.linalg.norm(G[13:] - way[pin2], axis=1).argmin()] = True
            pn = np.zeros(31, bool); pn[11:14] = True
            wd = max(st["w"] * .9, .014)
            X, N = C.taut(G, fx, np.full(31, wd), .0016, (pn, R[:, 0]), 40)
            s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
            f_ = np.interp(s_[fx], s_, np.linspace(0, 60, 31))
            Y = np.stack([props.catmull(X[:, k], np.linspace(0, 30, 61)) for k in range(3)], 1)
            fx, pn = np.zeros(61, bool), np.zeros(61, bool)
            fx[np.round(f_).astype(int)] = True; pn[22:28] = True
            X, N = C.taut(Y, fx, np.full(61, wd), .0016, (pn, R[:, 0]), 12)
            N = soft(unit(N), 5)
            out.append(self.strap(C, X, N, st["w"], st["th"], st["smat"], st["scol"], Wb, (True, True)))
        return out


def worn(p, kit, how):
    w = Worn(p, kit, how)
    L = w.build(Cloth.bare(p))
    r = []
    for i, q in enumerate(L):
        d = props.part(q["X"], q["Q"], 0, q["mat"], q["col"], q["uv"], q["thick"], W=q["W"])
        d["bag"], d["worn"] = (w, i), w
        r.append(d)
    return r


def lay(things, L, Z, S):
    """puts every bag on the clothes L (pieces of join.make with X0, W, tag) in the stance Z. To be called first in join.over"""
    if not any("bag" in q for q in things):
        return
    at = lambda n: Z[J[n], :, :3] @ S[J[n]] + Z[J[n], :, 3]
    up = unit(at("Neck") - at("Hips"))
    P, W = [], []
    for q in L:
        if q.get("tag", "clothes") == "clothes" and q.get("show", True) is not False and q.get("tint") not in ("shoes", "hat", "hair", "skin") and len(q["V"]) > 60 and not any(n in str(q.get("name")) for n in ("hood", "fur", "shoes", "hat")):
            h, far = (q["X0"] - at("Neck")) @ up, np.hypot(q["X0"][:, 0] - at("Neck")[0], q["X0"][:, 1] - at("Neck")[1])
            m = (q["W"][:, [J["Head"], J["Neck"]]].sum(1) < .35) & ((h < .015) | ((far > .085) & (h < .07)))               # collar and hood lie over the strap
            P.append(q["X0"][m]); W.append(q["W"][m])
    C = Cloth(np.concatenate(P), np.concatenate(W), Z, S)
    done = {}
    for q in things:
        if "bag" in q:
            w, i = q.pop("bag")
            if id(w) not in done:
                done[id(w)] = w.build(C)
            n = done[id(w)][i]
            q["X1"], q["W"] = n["X"], n["W"]
    for q in L:
        if q.get("tint") == "hair" and "X0" in q:                                  # the soft body under the strands, too
            Y = tuck(q["X0"], things)
            A = np.einsum("nj,jab->nab", q["W"], Z)
            q["X0"], q["V"] = Y, np.linalg.solve(A[:, :, :3], (Y - A[:, :, 3])[..., None])[..., 0]


def tuck(X, things):
    """long hair falls between back and rucksack, not through it. X = points in the stance -> the same, moved"""
    X = np.asarray(X, float).copy()
    sh = X.shape
    X = X.reshape(-1, 3)
    for O, F, a, b, d in {id(q["worn"]): q["worn"].back for q in things if hasattr(q.get("worn"), "back")}.values():
        u, v, n = ((X - O) @ F).T
        k = ss((b + .050 - v) / .055) * ss((a + .016 - np.abs(u)) / .016) * (v > -b - .05) * (n < d + .12)
        X -= (np.maximum(n + .006, 0) * k)[:, None] * F[:, 2]
    return X.reshape(sh)


def hair(h, things, Z):
    """h = strands of join.strands(p): h0P, h0W, h1P, h1W (weights of head, neck, spine1): tucked in, still in the rest pose"""
    if not any(hasattr(q.get("worn"), "back") for q in things):
        return h
    B = [J[n] for n in ("Head", "Neck", "Spine1")]
    for l in ("h0", "h1", ""):
        if l + "P" in h:
            P, W = np.asarray(h[l + "P"], float), np.asarray(h[l + "W"], float)
            A = np.einsum("...j,jab->...ab", np.broadcast_to(W, P.shape[:-1] + (3,)), Z[B][:, :3])
            X = np.einsum("...ab,...b->...a", A[..., :3], P) + A[..., 3]
            Y = tuck(X, things)
            m = np.abs(Y - X).max(-1) > 1e-5
            P[m] = np.linalg.solve(A[m][:, :, :3], (Y[m] - A[m][:, :, 3])[..., None])[..., 0]
            h[l + "P"] = P.astype("f4")
    return h


# ---------------------------------------------------------------- the bags
def backpack(p, col=(.03, .035, .05), seed=0, size=1.0, two=None, front=False, kind=None):
    k = Kit(seed)
    col = np.asarray(col, float)
    kind = kind or KINDS[int(k.r.integers(3))]
    s = size * (.96 if p["H"] > 1.55 else .8)
    dark = np.minimum(col * .55, .03) + .004
    lea = np.array([(.060, .026, .012), (.030, .014, .008), (.016, .013, .012)][seed % 3])
    if kind == "school":
        a, b = .152 * s, .222 * s
        k.pouch(a, b, .070 * s, .125 * s, .030, .012, -.09, "nylon", col, dark * 1.4, dark, folds=8, amp=.0046)
        n = len(k.edge)
        jj = np.linspace(-4.5, n / 2 + 4.5, 60)                                  # round the top, from side to side
        X, N = k.on_side(jj, .42, .0008)
        k.zip(X, N, (21, 24), dark)
        u = np.linspace(-.100, .100, 26) * s                                       # flat pocket: zip straight across
        X, N = k.on_front(u, .070 * s + .006 * s * (1 - (u / .1 / s) ** 2), .0004)
        k.zip(X, N, (22,), dark)
        main = k.front
        for y in (-.135 * s, .135 * s):                                          # side pockets of net, a bottle in one
            sd = np.sign(y)
            wt = sd > 0
            bt = (.034 if wt else .020)
            c = np.array([sd * (k.half(-.13 * s) + bt * .62), -.105 * s, .060 * s])
            if wt:
                steel = np.array([(.10, .13, .12), (.32, .32, .32), (.05, .10, .16), (.22, .05, .03)][int(k.r.integers(4))])
                V, Q = props.lathe([(.001, -.105), (.030, -.105), (.033, -.100), (.033, .060), (.030, .074), (.019, .088), (.018, .092), (.0205, .093), (.0205, .116), (.018, .119), (.001, .119)], 20)
                V = V[:, [0, 2, 1]] * (1, 1, -1)
                m = V[:, 1] > .0905
                k.add(V + c + (0, .0, 0), Q, "shell", np.where(m[:, None], (.02, .02, .021), steel), V[:, :2])
            t = np.radians(np.linspace(-108, 108, 15))
            v = np.linspace(-.108, .020 if wt else .0, 9) * s
            T, V_ = np.meshgrid(t, v)
            r = (bt + .0035) * (1 + .06 * np.cos(3 * T) * (V_ < 0))
            G = np.stack([c[0] + sd * r * np.cos(T) * (1 if wt else .75), c[1] + V_, c[2] + r * np.sin(T) * (1 if wt else 2.1)], -1)
            G[0, :, 0] = c[0] + (G[0, :, 0] - c[0]) * .35                                 # closed at the bottom
            q = grid(9, 15)
            k.add(G, q if sd < 0 else q[:, ::-1], "net", dark * 1.1, np.stack([T * bt, V_], -1), thick=.0012)
            k.band(G[-1], np.stack([sd * np.cos(t), 0 * t, np.sin(t)], 1), .006, .0022, "web", dark)
        k.pouch(.116 * s, .104 * s, .042 * s, .034 * s, .014, .006, -.04, "nylon", col * .94 if two is None else two, dark * 1.4, dark, at=(0, -.098 * s), base=lambda u, v: main(u, v - .098 * s), folds=5, amp=.0036, back=False, n=56)
        X, N = k.on_side(np.linspace(1, 27, 34), .38, .0008)
        k.zip(X, N, (8,), dark)
    elif kind == "roll":
        a, b = .148 * s, .195 * s
        k.pouch(a, b, .036 * s, .120 * s, .026, .012, .02, "canvas", col, col * .86, col * .6, folds=8, amp=.0046)
        n = len(k.edge)
        vb = np.linspace(-b * .985 - .008, -b * .52, 7)                               # leather bottom
        uu = np.linspace(-1, 1, 21)
        U, V_ = np.meshgrid(uu, vb)
        U = U * k.half(V_) * .985
        X, N = k.on_front(U, V_, .0018)
        k.add(X, grid(7, 21)[:, ::-1], "leather", lea, np.stack([U, V_], -1), np.minimum((vb[-1] - V_), (1 - np.abs(uu))[None] * a))
        j = np.flatnonzero(k.edge[:, 1] < -b * .52)
        J_, T = np.meshgrid(np.arange(j[0] - .5, j[-1] + .6), np.linspace(.0, 1, 7))
        X, N = k.on_side(J_, .5, 0)
        X = np.stack([k.on_side(J_[i], T[i, 0], .0018)[0] for i in range(7)])
        k.add(X, grid(*J_.shape), "leather", lea * .9, np.stack([J_ * .018, T * .12], -1))
        u = np.linspace(-.100, .100, 21) * s                                       # flat pocket, sewn on
        v = np.linspace(-b * .50, .035 * s, 9)
        U, V_ = np.meshgrid(u, v)
        X, N = k.on_front(U, V_, .0030)
        k.add(X, grid(9, 21)[:, ::-1], "canvas", col * 1.05, np.stack([U, V_ + .3], -1), np.minimum(np.minimum(V_[-1] - V_, .1 * s - np.abs(U)), .04), thick=.003)
        X, N = k.on_front(u, np.full(21, .035 * s), .0036)
        k.band(X, N, .0050, .0016, "leather", lea)
        # the roll: cloth wound one and a half times
        t = np.linspace(0, 3.3 * np.pi, 46)
        rr = .0155 + .0125 * t / t[-1]
        x = np.linspace(-1, 1, 15)
        c = np.array([b + .012, .056 * s])
        X_ = x[:, None] * a * 1.03
        wob = 1 + .05 * np.sin(x * 7 + seed)[:, None] * np.sin(t * .5)[None]
        droop = -.010 * x[:, None] ** 2
        Rv, Rn = rr[None] * wob * np.sin(t)[None], 1.25 * rr[None] * wob * np.cos(t)[None]
        G = np.stack([np.broadcast_to(X_, Rv.shape), c[0] + droop + Rv, c[1] + Rn], -1)
        k.add(G, grid(15, 46), "canvas", col * .95, np.stack([np.broadcast_to(X_, Rv.shape), np.broadcast_to(np.cumsum(rr)[None] * (t[1] - t[0]), Rv.shape)], -1), np.broadcast_to((1 - np.abs(x))[:, None] * a, Rv.shape), thick=.0022)
        for q in (-1, 1):                                                       # inside of the roll is dark, a short band goes from its end down the side
            e = np.arange(20) / 20 * 2 * np.pi
            rg = np.array([0, .5, 1.0])[:, None]
            G = np.stack([np.full((3, 20), q * a * 1.005), c[0] - .010 + rg * .026 * np.sin(e), c[1] + rg * .032 * np.cos(e)], -1)
            k.add(G, grid(3, 20, True) if q < 0 else grid(3, 20, True)[:, ::-1], "canvas", col * .25)
            h = np.array([[q * (a * 1.04), c[0] - .006, c[1]], [q * (a * 1.045 + .006), b - .035, c[1] + .002], [q * (k.half(.10) + .016), b - .10, c[1] + .003], [q * (k.half(.03) + .015), b - .165 * s, c[1] + .003]])
            k.band(even(h, 12), np.tile([q, .15, 0], (12, 1)), .010, .0016, "web", dark)
            k.band(even(h, 12)[5:8] + np.array([q, 0, 0]) * .002, np.tile([q, .1, 0], (3, 1)), .014, .006, "shell", BLACK)
        for q in (-1, 1):                                                       # two straps of leather over it, buckles, ends below them
            ux = q * .070 * s
            an = np.radians(np.linspace(165, -20, 15))
            A = np.stack([np.full(15, ux), c[0] - .004 + .0315 * np.sin(an), c[1] + .040 * np.cos(an)], 1)
            An = np.stack([0 * an, np.sin(an), np.cos(an)], 1)
            v = np.linspace(b - .050 * s, -.085 * s, 16)
            B, Bn = k.on_front(np.full(16, ux), v, .0048)
            X = np.concatenate([[[ux, b - .03, -.001]], A, B]); N = np.concatenate([[[0, 0, -1.0]], An, Bn])
            k.band(soft(X, 1), soft(unit(N), 2), .0125, .0028, "leather", lea)
            i = 16 + 7
            k.buckle(X[i], N[i], unit(X[i + 1] - X[i - 1]), .0125)
            k.band(np.stack([X[i] + N[i] * .0035, X[i + 2] + N[i + 2] * .0045, X[i + 4] + N[i + 4] * .0040, X[i + 5] + N[i + 5] * .0036]), N[[i, i + 2, i + 4, i + 5]], (.0118, .0118, .0118, .004), .0026, "leather", lea * 1.1)
            k.band(np.stack([X[i + 3] + N[i + 3] * .004 + [d, 0, 0] for d in (-.015, 0, .015)]), np.tile(N[i + 3], (3, 1)), .0045, .0036, "leather", lea * .9)
    else:
        a, b = .144 * s, .214 * s
        k.pouch(a, b, .040 * s, .092 * s, .014, .005, -.02, "matte", col, col * .88, dark, folds=5, amp=.0026)
        n = len(k.edge)
        X, N = k.on_side(np.linspace(-7, n / 2 + 7, 64), .40, .0006)
        k.zip(X, N, (13, 16), dark, (.10, .10, .105))
        v = np.linspace(.150, -.060, 26) * s
        X, N = k.on_front(np.full(26, .072 * s), v, .0004)
        k.zip(X, N, (4,), dark, (.10, .10, .105), .0065)
        u = np.linspace(-1, 1, 9)
        for vv in (-b * .50,):                                                   # cross seam, small tab of leather
            X, N = k.on_front(np.linspace(-.985, .985, 30) * k.half(vv), np.full(30, vv), .0001)
            k.band(X, N, .0016, .0010, "web", dark)
        X, N = k.on_front(np.linspace(-.022, .022, 6) * s, np.full(6, b * .74), .0002)
        k.band(X, N, .009, .0016, "leather", lea)
    y = np.linspace(0, np.pi, 13)                                                # handle
    hh = .034 if kind != "roll" else .030
    X = np.stack([-.036 * np.cos(y), b - .012 + (hh + (.010 if kind == "roll" else 0)) * np.sin(y).clip(0) ** .7, np.full(13, .006) + (0 if kind == "roll" else .012)], 1)
    N = unit(np.stack([-np.cos(y), .3 + np.sin(y), 0 * y], 1))
    k.band(X, N, .0105, .0030, "web" if kind != "roll" else "leather", dark if kind != "roll" else lea, "pad")
    st = dict(a=a, b=b, depth={"school": .17, "roll": .15, "slim": .11}[kind] * s, pmat={"school": "nylon", "roll": "canvas", "slim": "matte"}[kind], pcol=dark * 1.2 if kind != "roll" else col * .80, web=dark, low={"roll": .035}.get(kind, .0) * s, pad=.031 if p["sex"] < .5 else .028)
    return worn(p, k, ("back", st))


def crossbag(p, side, col=(.04, .04, .045), seed=0):
    """messenger: flap over the front, two buckled bands, wide strap across the body"""
    k = Kit(seed)
    col = np.asarray(col, float)
    dark, lea = np.minimum(col * .6, .03) + .004, np.array([(.050, .022, .011), (.018, .013, .011)][seed % 2])
    a, b, d = .170, .118, .085
    k.pouch(a, b, .026, d, .016, .009, .02, "canvas", col, col * .85, None, folds=5, amp=.0034)
    # flap: from the back over the top, down the front, round lower corners
    end = -.060
    pt = [(b - .010, -.0012), (b + .003, .004), (b + .0055, d * .3), (b + .005, d * .6)]
    v = np.linspace(b - .004, end, 13)
    uu = np.linspace(-1, 1, 25)
    wd = lambda q: a * 1.018 - .040 * (1 - np.sqrt(np.clip(1 - (np.clip((end + .040 - q) / .040, 0, 1)) ** 2, 0, 1)))
    rows, uvs, sm = [], [], []
    l = 0
    for i, (vv, nn) in enumerate(pt):
        rows.append(np.stack([uu * a * 1.018, np.full(25, vv) - .004 * np.abs(uu) ** 6, np.full(25, nn)], 1)); uvs.append(np.stack([uu * a, np.full(25, .30 - i * .02)], 1)); sm.append((1 - np.abs(uu)) * a)
    for q in v:
        U = uu * wd(q)
        X, N = k.on_front(np.clip(U, -k.half(np.full(25, q)) * .98, k.half(np.full(25, q)) * .98), np.full(25, q), .0055)
        X[:, 0] = U
        X[:, 2] = np.maximum(X[:, 2], d * .93 + .004) + .002 * np.sin(uu * 5 + seed)
        rows.append(X); uvs.append(np.stack([U, np.full(25, q)], 1)); sm.append(np.minimum((1 - np.abs(uu)) * wd(q), q - end))
    G = np.stack(rows)
    k.add(G, grid(len(rows), 25), "canvas", col * 1.04, np.stack(uvs), np.stack(sm), thick=.0030)
    E = np.concatenate([G[2:-1, 0], G[-1, ::1], G[2:-1, -1][::-1]])
    k.pipe(resample(E, 60), .0022, "leather", lea)
    for q in (-1, 1):                                                            # bands of the flap
        u0 = q * .085
        i = np.abs(uu * a - u0).argmin()
        A = np.stack([np.array([u0, g_[1], g_[2]]) for g_ in G[6:, i]]) + (0, 0, .0034)
        t = np.linspace(end - .006, end - .034, 4)
        B, _ = k.on_front(np.full(4, u0), t, .0042)
        X = np.concatenate([A[2:], B])
        k.band(soft(resample(X, 16), 1), np.tile([0, .05, 1.0], (16, 1)), .0125, .0024, "leather", lea)
        k.buckle(resample(X, 16)[11], (0, 0, 1.0), (0, -1.0, 0), .0125, STEEL)
    for q in (-1, 1):                                                            # rings for the strap
        e = np.arange(16) / 16 * 2 * np.pi
        k.pipe(np.stack([np.full(16, q * (a + .012)), b - .006 + .014 * np.sin(e), d * .45 + .021 * np.cos(e)], 1), .0018, "metal", STEEL, True, 5)
        k.band(np.array([[q * (a + .010), b - .060, d * .45], [q * (a + .0125), b - .035, d * .45], [q * (a + .0125), b - .016, d * .45]]), np.tile([q, 0, 0.0], (3, 1)), .0165, .002, "web", dark)
    st = dict(a=a, b=b, turn=62, z=.480, over=-1, straps=((0, 0),), hang=lambda dn: ((-(a + .012), b + .006, d * .45), (a + .012, b + .006, d * .45)), w=.0185, th=.0020, smat="web", scol=dark * 1.3)
    return worn(p, k, ("side", side, st))


def handbag(p, side, col=(.05, .03, .02), seed=0, low=.52, size=(.26, .10, .19)):
    """small bag of leather on two narrow straps over the shoulder; every third one is a tote of cotton with something in it"""
    k = Kit(seed)
    col = np.asarray(col, float)
    if seed % 3 == 2 and p["sex"] > .5:
        cot = np.array([(.46, .42, .34), (.05, .055, .06), (.30, .27, .21)][seed // 3 % 3])
        a, b, d = tote(k, cot, seed)
        st = dict(a=a, b=b, turn=54, z=.50, over=1, straps=((0, .0), (1, .010)), hang=lambda n: ((-.085, b - .02, d * (.06 if n == 0 else .96)), (.085, b - .02, d * (.06 if n == 0 else .96))), w=.0130, th=.0022, smat="cotton", scol=cot * .92)
        return worn(p, k, ("side", side, st))
    w, d, h = size
    a, b, d = w / 2, h / 2, d * .88
    k.pouch(a, b, .024, d, .011, .004, -.10, "leather", col, col * .88, col * .7, folds=2, amp=.0014, n=64)
    n = len(k.edge)
    X, N = k.on_side(np.linspace(n * .125 + 1, n * .375 - 1, 24), .5, .0006)
    k.zip(X, N, (20,), col * .5, BRASS)
    X, N = k.on_front(np.linspace(-.97, .97, 30) * k.half(-b * .35), np.full(30, -b * .35), .0001)      # seam across, small plate
    k.band(X, N, .0014, .0010, "leather", col * .55)
    X, N = k.on_front(np.linspace(-.012, .012, 4), np.full(4, b * .45), .0004)
    k.band(X, N, .004, .0014, "metal", BRASS)
    for z_ in (0, 1):
        for q in (-1, 1):                                                        # loops with rings
            nn = d * (.10 if z_ == 0 else .98) + (.0 if z_ == 0 else .006)
            k.band(np.array([[q * a * .62, b - .040, nn - .001], [q * a * .62, b - .015, nn + .001], [q * a * .61, b + .004, nn]]), np.tile([0, 0, -1.0 if z_ == 0 else 1.0], (3, 1)), .008, .0022, "leather", col * .85)
            e = np.arange(12) / 12 * 2 * np.pi
            k.pipe(np.stack([q * a * .61 + .010 * np.cos(e), b + .008 + .009 * np.sin(e), np.full(12, nn)], 1), .0014, "metal", BRASS, True, 5)
    st = dict(a=a, b=b, turn=52, z=low, over=1, straps=((0, .0), (1, .009)), hang=lambda n: ((-a * .61, b + .014, d * (.10 if n == 0 else .98)), (a * .61, b + .014, d * (.10 if n == 0 else .98))), w=.0068, th=.0030, smat="leather", scol=col * .85)
    return worn(p, k, ("side", side, st))


def tote(k, col, seed):
    a, b, d = .178, .185, .075
    r = np.random.default_rng(seed + 77)
    F = [(sg * (.085 + r.normal(0, .006)), np.radians(-90 + sg * -r.uniform(-14, 34)), r.uniform(.16, .30), r.uniform(.007, .012), r.uniform(.0045, .0085) * (1 if j % 2 else -.7)) for sg in (-1, 1) for j in range(4)]
    F += [(r.uniform(-.13, .13), np.radians(-90 + r.uniform(-12, 12)), r.uniform(.10, .2), .010, r.uniform(-.005, .005)) for _ in range(3)]

    def hang(u, v):
        o = -.010 * np.exp(-((v - b * .55) / .055) ** 2) * np.cos(np.pi * u / a / 2)                       # pulled in under the hem
        for x, w, ln, wd, am in F:
            s_, q = (u - x) * math.cos(w) + (v - b * .86) * math.sin(w), -(u - x) * math.sin(w) + (v - b * .86) * math.cos(w)
            o = o + am * np.exp(-(q / (wd * (1 + 1.6 * np.clip(s_ / ln, 0, 1)))) ** 2) * ss(s_ / .03 + .3) * ss((ln - s_) / ln)
        return o + .010 * np.exp(-(((u - r_[0]) / .07) ** 2 + ((v + b * .45 - r_[1]) / .06) ** 2))                # a corner of what lies in it
    r_ = (r.uniform(-.06, .06), r.uniform(-.02, .04))
    k.pouch(a, b, .024, d, .020, .014, .03, "cotton", col, col * .96, None, folds=5, amp=.0050, slack=.016, belly=.60, low=.8, rows=(0, .12, .24, .36, .48, .6, .71, .81, .9, .96, 1.0), more=hang, n=88)
    X, N = k.on_front(np.linspace(-.98, .98, 40) * k.half(b * .80), np.full(40, b * .80) - .014 * (1 - np.linspace(-1, 1, 40) ** 2), .0001)
    k.band(X, N, .0010, .0008, "cotton", col * .72)                                  # hem
    e = k.edge
    m = np.flatnonzero(e[:, 1] > b * .72)
    G = np.stack([np.stack([e[m, 0] * .96, e[m, 1] + dy, k.f0[m] * (1 - t) + k.f1[m] * t], -1) for t, dy in ((.10, .0062), (.5, .0070), (.90, .0062))])
    k.add(G, grid(3, len(m))[:, ::-1], "cotton", col * .10)                             # one looks into the dark
    s = 1 if seed % 2 else -1                                                     # something in it: a book and a folded newspaper look out
    k.slab((s * .012, b - .006, d * .26), (.058, .060, .012), s * -.06, "paper", (.10, .035, .022) if seed % 4 < 2 else (.03, .06, .09), (.52, .50, .44))
    k.slab((s * -.006, b - .014, d * .52), (.064, .062, .008), s * .09, "paper", (.36, .35, .33))
    return a, b, d


def held(kit, side, out_, z):
    """hangs from the fist: middle of the grip is the zero point, u ahead or back, n away from the leg"""
    b = props.HANGL if side < 0 else props.HANGR
    F = np.array([[0, 0, side], [side, 0, 0], [0, 1.0, 0]])                          # columns u, v, n
    return [props.part(q["V"] @ F.T + (side * out_, 0, z), q["Q"], b, q["mat"], q["col"], q["uv"], q["thick"]) for q in kit.L]


def shopping(side, col=(.6, .55, .45), size=(.30, .11, .36), seed=0, paper=True, out_=.05):
    k = Kit(seed)
    col = np.asarray(col, float)
    if not paper or seed % 4 == 1:
        a, b, d = tote(k, col, seed)
        for n in (0, 1):
            nn = d * (.04 if n == 0 else .97)
            X = even(np.array([(-.075, b - .055, nn), (-.072, b + .02, nn), (-.030, b + .150, d * .5), (0, b + .172, d * .5), (.030, b + .150, d * .5), (.072, b + .02, nn), (.075, b - .055, nn)]), 34)
            k.band(X, np.tile([0, .02, -1.0 if n == 0 else 1.0], (34, 1)), .0125, .0022, "cotton", col * .94)
        return held(k, side, out_ * .5 - d / 2 + .012, -b - .182)
    w, d, h = size
    r = k.r
    pr = col * .22 if np.mean(col) > .25 else np.array((.6, .55, .4))
    f0 = -h + d * .55                                                          # line of the folded bottom

    def sheet(U, V_, N_, c, out=1, edge=None):
        """stiff paper: every sheet has its own points, edges stay sharp"""
        q = grid(*U.shape)
        k.add(np.stack([U, V_, N_], -1), q if out < 0 else q[:, ::-1], "paper", c, np.stack([U, V_], -1), edge)
    us = np.unique(np.r_[np.linspace(-w / 2, w / 2, 13), -.0 * w, [-w * .27, w * .27]])
    vs = np.unique(np.r_[np.linspace(-h, 0, 15), f0, f0 + .003, f0 - .003, -.042, -.045, -h * .30, -h * .62])
    U, V_ = np.meshgrid(us, vs)
    for q in (0, 1):
        t = r.uniform(-1, 1, 4)
        s_ = -1 if q == 0 else 1
        bow = .0045 * t[0] * np.cos(np.pi * U / w) * np.sin(np.pi * -V_ / h) + .003 * t[1] * np.sin(2 * np.pi * U / w) * (1 + V_ / h)
        dent = -.0012 * np.exp(-((V_ - f0) / .002) ** 2) - .0010 * np.exp(-((V_ + .0435) / .002) ** 2)      # fold lines
        dia = .0016 * (np.abs(V_ + h * .5 - (U * .9 + t[2] * .05)) < .02) * np.cos((V_ + h * .5 - U * .9 - t[2] * .05) / .02 * np.pi / 2)      # one crease from carrying
        N_ = (d if q else 0) + s_ * (bow + dent + dia)
        sheet(U, V_, N_, col, 1 if q else -1, np.minimum(np.abs(V_ - f0), np.abs(V_ + .0435)))
        i, j = np.flatnonzero(np.abs(us) <= w * .27 + 1e-6), np.flatnonzero((vs >= -h * .62 - 1e-6) & (vs <= -h * .30 + 1e-6))
        m = np.ix_(j, i)
        sheet(U[m], V_[m], N_[m] + s_ * .0003, pr, 1 if q else -1)
        for e in (-1, 1):                                                       # glued patch with the ends of the cord
            pass
        G = np.stack(np.meshgrid(np.linspace(-.075, .075, 5), np.linspace(-.040, -.006, 3)), -1)
        g = grid(3, 5)
        k.add(np.stack([G[..., 0], G[..., 1], np.full(G.shape[:2], (d - .0016 if q else .0016))], -1), g if q else g[:, ::-1], "paper", col * .8)
        X = even(np.array([(-.055, -.030, d if q else 0), (-.053, .020, d * (.93 if q else .07)), (-.034, .105, d * (.6 if q else .4)), (0, .138, d * .5), (.034, .105, d * (.6 if q else .4)), (.053, .020, d * (.93 if q else .07)), (.055, -.030, d if q else 0)]), 36)
        k.pipe(X, .0026, "cord", np.minimum(col * .75, .4))
    v = np.linspace(-h, 0, 13)
    dep = .030 * ss((v + h) / (h * .55))
    for e in (-1, 1):                                                           # sides, folded inwards
        for n0, n1, i0, i1 in ((0, d / 2, 0, 1), (d / 2, d, 1, 0)):
            t = np.linspace(0, 1, 3)
            N_, V2 = np.meshgrid(n0 + (n1 - n0) * t, v)
            U2 = e * (w / 2 - dep[:, None] * (i0 + (i1 - i0) * t)[None])
            q = grid(13, 3)
            k.add(np.stack([U2, V2, N_], -1), q if e > 0 else q[:, ::-1], "paper", col * .95, np.stack([N_, V2], -1))
    G = np.stack(np.meshgrid(np.linspace(-w / 2, w / 2, 5), np.linspace(0, d, 3)), -1)
    k.add(np.stack([G[..., 0], np.full(G.shape[:2], -h), G[..., 1]], -1), grid(3, 5)[:, ::-1], "paper", col * .8)
    G = np.stack(np.meshgrid(np.linspace(-w / 2 + .036, w / 2 - .036, 9), np.linspace(.008, d - .008, 4)), -1)      # tissue paper in it
    k.add(np.stack([G[..., 0], -.035 + .018 * np.sin(G[..., 0] * 60 + seed) * np.cos(G[..., 1] * 90), G[..., 1]], -1), grid(4, 9), "paper", (.55, .54, .52) if seed % 2 else col * .5)
    return held(k, side, out_ * .5 - d / 2 + .008, -.148)


def briefcase(side, col=(.03, .018, .012), size=(.40, .095, .28), seed=0):
    k = Kit(seed)
    col = np.asarray(col, float)
    w, d, h = size
    a, b, d = w / 2, h / 2, d * .92
    k.pouch(a, b, .022, d, .008, .003, .0, "leather", col, col * .9, col * .75, folds=2, amp=.0010, belly=.12)
    end = -b * .22                                                             # flap
    uu = np.linspace(-1, 1, 27)
    rows = [np.stack([uu * a * 1.004, np.full(27, v_), np.full(27, n_)], 1) for v_, n_ in ((b - .004, .0), (b + .0040, .006), (b + .0052, d * .5), (b + .0045, d * .9))]
    sm = [(1 - np.abs(uu)) * a] * 4
    for q in np.linspace(b - .006, end, 9):
        wd = a * 1.004 - .024 * (1 - np.sqrt(np.clip(1 - np.clip((end + .024 - q) / .024, 0, 1) ** 2, 0, 1)))
        X, _ = k.on_front(uu * wd * .985, np.full(27, q), .0032)
        X[:, 0] = uu * wd
        rows.append(X); sm.append(np.minimum((1 - np.abs(uu)) * wd, q - end))
    G = np.stack(rows)
    k.add(G, grid(len(rows), 27), "leather", col * 1.05, None, np.stack(sm), thick=.0028)
    for q in (-1, 1):                                                          # two bands with locks, corners of thicker leather
        X = np.concatenate([[[q * .105, y, d + .016] for y in np.linspace(b * .55, end + .004, 6)], k.on_front(np.full(4, q * .105), np.linspace(end - .006, end - .040, 4), .0035)[0]])
        X[:6, 2] = k.front(X[:6, 0], X[:6, 1]) + .0062
        k.band(soft(X, 1), np.tile([0, 0, 1.0], (10, 1)), .0135, .0024, "leather", col * .8)
        k.band(np.stack([[q * .105 - .013, end - .012, X[7, 2] + .0024], [q * .105, end - .012, X[7, 2] + .0026], [q * .105 + .013, end - .012, X[7, 2] + .0024]]), np.tile([0, 0, 1.0], (3, 1)), .011, .0022, "metal", BRASS)
        t = np.linspace(0, 1, 5)
        A, B_ = np.meshgrid(t, t)
        U = q * (a * .995 - .048 * A * (1 - .35 * B_)); V_ = -b * .985 + .048 * B_ * (1 - .35 * A)
        lim = k.half(V_)
        U = np.sign(U) * np.minimum(np.abs(U), lim * .99)
        X, _ = k.on_front(U, V_, .0016)
        g = grid(5, 5)
        k.add(X, g if q > 0 else g[:, ::-1], "leather", col * 1.5 + .010, np.stack([U, V_], -1), .002 + .02 * np.minimum(1 - A, 1 - B_), thick=.0014)
    for q in (-1, 1):                                                          # handle on two rings
        k.band(np.array([[q * .066, b + .0045, d * .5 - .014], [q * .066, b + .0085, d * .5], [q * .066, b + .0045, d * .5 + .014]]), np.tile([0, 1.0, 0], (3, 1)), .010, .002, "leather", col * .8)
        e = np.arange(12) / 12 * 2 * np.pi
        k.pipe(np.stack([q * .066 + .0095 * np.cos(e), b + .0165 + .0085 * np.sin(e), np.full(12, d * .5)], 1), .0018, "metal", BRASS, True, 5)
    X = even(np.array([(-.066, b + .022, d * .5), (-.062, b + .046, d * .5), (-.042, b + .062, d * .5), (0, b + .066, d * .5), (.042, b + .062, d * .5), (.062, b + .046, d * .5), (.066, b + .022, d * .5)]), 22)
    k.pipe(X, np.interp(np.linspace(0, 1, 22), [0, .2, .5, .8, 1], [.0045, .0075, .0095, .0075, .0045]), "leather", col * .75, False, 9)
    return held(k, side, -d / 2, -b - .066 - .008)


# ---------------------------------------------------------------- materials (made inside Blender)
def _mat(kind):
    from people import stuff
    g = stuff.N("bags_" + kind)
    a = g.attr("col")
    col, al = a.outputs["Color"], a.outputs["Alpha"]
    ob = g.attr("rest").outputs["Vector"]
    uv = g.attr("uv2").outputs["Vector"]
    d = g.math("MULTIPLY", al, .04)
    sc = lambda v, x, y, z=1.0: g.n("VectorMath", dict(operation="MULTIPLY"), i0=v, i1=(x, y, z)).outputs[0]
    dim = lambda c, k: g.n("VectorMath", dict(operation="SCALE"), i0=c, Scale=k).outputs[0]
    if kind == "metal":
        return g.done(g.n("BsdfPrincipled", None, Base_Color=col, Metallic=1.0, Roughness=.34).outputs[0])
    if kind == "shell":
        return g.done(g.n("BsdfPrincipled", None, Base_Color=col, Roughness=.38).outputs[0])
    if kind == "zip":
        w = g.math("SINE", g.math("MULTIPLY", g.n("SeparateXYZ", None, Vector=uv).outputs[1], 2 * math.pi / .0026))
        t = g.ramp(w, -.3, .4)
        return g.done(g.n("BsdfPrincipled", None, Base_Color=dim(col, g.math("ADD", .25, g.math("MULTIPLY", t, .75))), Metallic=t, Roughness=.42).outputs[0])
    # cloth and leather: fine relief of its own size, colour a little uneven, seams dark, a stitched line beside them
    q = g.n("SeparateXYZ", None, Vector=uv)
    rough, weave, rel, uneven, stitch, edge = {"canvas": (.66, 2600, .00007, .16, .55, .20), "nylon": (.56, 4000, .00003, .06, .25, .0), "matte": (.76, 3200, .00005, .07, .15, .0), "leather": (.52, 0, .00016, .18, .30, .38),
                                               "cotton": (.90, 2300, .00008, .08, .10, .0), "web": (.68, 0, .00022, .05, .0, .10), "net": (.70, 0, .0, .0, .0, .0), "paper": (.82, 0, .0, .05, .0, .12), "cord": (.85, 0, .0, .0, .0, .0)}[kind]
    n = g.noise(ob, 16, 4, .55)
    k = g.math("ADD", 1 - uneven, g.math("MULTIPLY", n, 2 * uneven))
    h = None
    if weave:
        s = lambda i: g.math("SINE", g.math("MULTIPLY", q.outputs[i], weave * 2 * math.pi / 2))
        h = g.math("MULTIPLY", g.math("MULTIPLY", s(0), s(1)), rel)
    elif kind == "leather":
        h = g.math("MULTIPLY", g.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=ob, Scale=620).outputs[0], rel * 2)
    elif kind == "web":
        h = g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", q.outputs[1], 2 * math.pi / .0021)), rel)
    c = col
    if stitch:
        line = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", d, .0052)), .0011, .0005), g.ramp(g.math("SINE", g.math("MULTIPLY", g.math("ADD", q.outputs[0], q.outputs[1]), 2 * math.pi / .0052)), -.6, .0))
        k = g.math("MULTIPLY", k, g.ramp(d, .0, .0022, .62, 1.0))
        c = g.mixc(g.math("MULTIPLY", line, stitch), c, dim(g.mixc(.5, col, (.20, .18, .15, 1)), 1.7))
    if edge:                                                                   # worn where it rubs: close to edges, in patches
        w = g.math("MULTIPLY", g.ramp(d, .010, .001), g.ramp(g.noise(ob, 55, 3), .40, .68))
        c = g.mixc(g.math("MULTIPLY", w, edge), c, dim(g.mixc(.35, col, (.32, .25, .18, 1)), 2.0))
        rough = g.math("ADD", rough, g.math("MULTIPLY", w, .15))
    nz = g.n("SeparateXYZ", None, Vector=g.n("NewGeometry").outputs["Normal"]).outputs[2]
    damp = g.math("MULTIPLY", g.ramp(nz, .35, .85), g.ramp(g.noise(ob, 22, 3), .42, .62)) if kind not in ("net", "cord", "paper") else 0.0
    c = dim(c, g.math("MULTIPLY", k, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", damp, .28))))
    p = g.n("BsdfPrincipled", None, Base_Color=c, Roughness=g.math("SUBTRACT", rough, g.math("MULTIPLY", damp, .12)), IOR=1.45)
    p.inputs["Specular IOR Level"].default_value = {"leather": .45, "nylon": .40, "canvas": .28}.get(kind, .20)
    if kind in ("cotton", "matte", "canvas", "web"):
        p.inputs["Sheen Weight"].default_value, p.inputs["Sheen Roughness"].default_value = .10, .5
    if h is not None:
        g.t.links.new(g.n("Bump", None, Strength=1, Distance=1.0, Height=h).outputs[0], p.inputs["Normal"])
    sh = p.outputs[0]
    if kind == "net":                                                          # holes of 2 mm
        s = lambda i: g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", q.outputs[i], math.pi / .0032)))
        sh = g.n("MixShader", None, Fac=g.math("MULTIPLY", g.ramp(g.math("MINIMUM", s(0), s(1)), .45, .6), .8), i1=sh, i2=g.n("BsdfTransparent").outputs[0]).outputs[0]
    if kind == "paper":
        t = g.n("BsdfTranslucent", None, Color=c)
        sh = g.n("MixShader", None, Fac=.12, i1=sh, i2=t.outputs[0]).outputs[0]
    return g.done(sh)


MATS = {"bags_" + n: (lambda n=n: _mat(n)) for n in ("canvas", "nylon", "matte", "leather", "cotton", "web", "net", "paper", "cord", "metal", "shell", "zip")}
