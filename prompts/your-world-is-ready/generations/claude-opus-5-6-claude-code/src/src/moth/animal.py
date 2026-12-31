"""The moth. build(sc, t, q) puts it into the scene as it is at second t of the film, everything that moves goes through common/move.py.
motion.py says how it moves (curves of the second), this file says what it looks like and how skin, fur, wings and legs hang on those curves.
Hair is grown once, in a rest pose, with fixed random numbers. Every tuft remembers its place in the frame of the skin under it and is only carried along afterwards (skin.py)."""
import functools
import os

import bpy
import numpy as np

import motion as mo
import wingdef as WD
from common import move
from kit import *
from skin import ride

X0 = .02                                  # middle plane of the moth. At work it leans to the right of its laptop, when it stretches to the left (LEAN)
PIV = np.array([X0, -.66, 0.])
WORK, STRETCH = "work", "stretch"         # the two rest poses in which skin and hair are grown
ease = mo.ease


def lerp(a, b, k):
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


class Loft:
    """a furry body part around a line in the middle plane. s 0..1 along, phi 0 = back, pi = belly, +-pi/2 the sides"""
    def __init__(self, axis, ra, rb, x=0., X=(1, 0, 0), n=90, bulge=None):
        A = np.asarray(axis, float)
        p = catmull(np.column_stack([A, ra, rb]), 14)
        p = resample(p, n)
        self.c, self.a, self.b = p[:, :3], p[:, 3], p[:, 4]
        self.T = unit(np.gradient(self.c, axis=0))
        self.X = unit(np.asarray(X, float))
        self.D = unit(np.cross(self.X, self.T))
        self.n, self.bulge = n, bulge
        self.len = np.linalg.norm(np.diff(self.c, axis=0), axis=1).sum()

    def at(self, s, phi):
        f = np.clip(s, 0, 1) * (self.n - 1)
        i = np.minimum(f.astype(int), self.n - 2)
        u = (f - i)[:, None]
        L = lambda q: q[i] * (1 - u) + q[i + 1] * u
        a, b = L(self.a[:, None])[:, 0], L(self.b[:, None])[:, 0]
        if self.bulge is not None:
            k = self.bulge(s, phi)
            a, b = a * k, b * k
        T, D = unit(L(self.T)), unit(L(self.D))
        P = L(self.c) + (a * np.sin(phi))[:, None] * self.X + (b * np.cos(phi))[:, None] * D
        N = unit((np.sin(phi) / np.maximum(a, 1e-4))[:, None] * self.X + (np.cos(phi) / np.maximum(b, 1e-4))[:, None] * D)
        return P, N, T

    def frame(self, s, phi):
        """position, true outward normal, direction towards the end"""
        e = 2e-3
        P, N, T = self.at(s, phi)
        P1 = self.at(np.clip(s + e, 0, 1), phi)[0] - self.at(np.clip(s - e, 0, 1), phi)[0]
        P2 = self.at(s, phi + e)[0] - self.at(s, phi - e)[0]
        M = np.cross(P2, P1)
        M = unit(M) * np.sign((M * N).sum(1, keepdims=True) + 1e-12)
        return P, M, unit(P1 + 1e-9)

    def area_roots(self, n, rng, s0=0., s1=1., w=None):
        """n points spread evenly over the skin"""
        s, ph = rng.uniform(s0, s1, n * 4), rng.uniform(-np.pi, np.pi, n * 4)
        f = np.clip(s, 0, 1) * (self.n - 1)
        r = np.interp(f, np.arange(self.n), (self.a + self.b) / 2)
        p = r / r.max()
        if w is not None:
            p = p * w(s, ph)
        k = np.nonzero(rng.uniform(0, 1, n * 4) < p)[0][:n]
        return s[k], ph[k]

HAIRS = [0]


def axes(N, T):
    """three directions of a tuft: out of the skin, along the coat, across"""
    a = unit(np.cross(N, T))
    return np.stack([N, np.cross(a, N), a], -1)


THIN = [1., 1., 99]                                          # hairs in a tuft, thickness, points on a hair at most ("show": looks like "still" at 1280x720 for two thirds of the price)


def fur(name, R, N, T, L, base, tip, kids, spread, rad, mat, rng, carry=None, k=6, clump=.65, lift=.55, sag=.12, wild=.18, parent=None, sink=.004, late=0., home=None):
    """carry(t) -> R, axes (3x3 per tuft), d: where the tufts are at second t; d = how far they were behind a moment ago, the tips follow late. None: the fur stands still or hangs on its parent
    tufts: every root R grows `kids` hairs that lean together. N out of the skin, T the way the coat lies, L length, base/tip colours"""
    n = len(R)
    rad, k = np.asarray(rad) * THIN[1], min(k, THIN[2])
    L = np.broadcast_to(L, (n,))
    a = unit(np.cross(N, T))
    b = np.cross(a, N)
    low = noise(R, 9, 3)[:, None] * .22
    low2 = noise(R, 8, 4)[:, None] * .16
    d1 = unit(N * (lift + .35) + T * .5 + a * low + rng.normal(0, wild * .5, (n, 3)))
    d2 = unit(N * lift + T + a * (low * 1.4) + N * low2 + rng.normal(0, wild, (n, 3)) + np.array([0, 0, -sag]))
    m = n * kids
    rep = np.repeat(np.arange(n), kids)
    off = rng.normal(0, 1, (m, 2)) * (np.repeat(np.broadcast_to(spread, (n,)), kids))[:, None]
    O = a[rep] * off[:, :1] + b[rep] * off[:, 1:]
    ln = (L[rep] * rng.uniform(.62, 1.12, m) * (1 - .25 * (rng.uniform(0, 1, m) < .2)))[:, None]
    root = R[rep] - N[rep] * sink + O - N[rep] * (np.abs(off).sum(1, keepdims=True) ** 2 * 3)
    j1, j2 = rng.normal(0, .07, (m, 3)), rng.normal(0, .11, (m, 3))
    fly = (rng.uniform(0, 1, m) < .025)[:, None] * rng.normal(0, .30, (m, 3))         # single hairs that stand out
    D1, D2 = d1[rep] + j1 + fly * .5, d2[rep] + j2 + fly
    cl = clump * rng.uniform(.6, 1.15, m)[:, None]
    keep = np.arange(m) % kids < max(1, round(kids * THIN[0]))                    # all random numbers are drawn first: the thin coat is a part of the full one, hair for hair
    root, O, cl, ln, D1, D2, rep = root[keep], O[keep], cl[keep], ln[keep], D1[keep], D2[keep], rep[keep]
    P = np.empty((len(rep), k, 3), "f4")
    for i, u in enumerate(np.linspace(0, 1, k)):
        P[:, i] = root - O * (cl * u ** 1.2) + ln * (D1 * (2 * u * (1 - u) * .5) + D2 * u * u)
    r = np.asarray(rad) * np.interp(np.linspace(0, 1, k), [0, .25, .7, 1], [.8, 1, .72, .12])
    rr = r[None] * rng.uniform(.7, 1.25, (m, 1))[keep]
    vj = (rng.uniform(.78, 1.22, (m, 1)) * np.repeat(rng.uniform(.82, 1.18, (n, 1)), kids, 0))[keep]
    B, Tp = np.broadcast_to(base, (n, 3))[rep] * vj, np.broadcast_to(tip, (n, 3))[rep] * vj
    HAIRS[0] += len(rep)
    o = hair(name, P, rr, mat, dict(base=B, tip=Tp), parent)
    if carry is not None:
        riders(o, P, R if home is None else home, axes(N, T), rep, carry, late)
    return o


def riders(o, P, R, A, idx, carry, late=0.):
    """the strands P (n,k,3) of object o hang on the frames R, A (m,3,3) by index"""
    idx = np.ascontiguousarray(idx, np.int32)
    loc = np.einsum("nji,nkj->nki", np.asarray(A, "f4")[idx], P.astype("f4") - np.asarray(R, "f4")[idx][:, None])
    loc = np.ascontiguousarray(loc, np.float32)
    w = np.linspace(0, 1, P.shape[1]) ** 2 * late

    def f(t):
        r, M, d = carry(t)
        return ride(loc, idx, M, r, w, d)
    move.pts(o, f)


# ------------------------------------------------------------ colours of the coat (linear)
RUST, DEEP, CREAM = np.array([.270, .092, .031]), np.array([.105, .036, .016]), np.array([.70, .58, .41])
BROWN, ROSE, TAN = np.array([.060, .028, .017]), np.array([.44, .215, .175]), np.array([.46, .31, .185])


def mix3(a, b, k):
    k = np.clip(k, 0, 1)[:, None]
    return np.asarray(a) * (1 - k) + np.asarray(b) * k


def m_fur():
    g = G("moth fur")
    i = g.n("HairInfo", out=None)
    s = i.outputs["Intercept"]
    c = g.mix(g.rng(s, .15, .95), g.attr("base", 1), g.attr("tip", 1))
    c = g.mix(g.rng(s, .0, .30, .55, 0.), c, g.mix(1., c, (.45, .38, .34), "MULTIPLY"))
    h = g.n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=c, Roughness=.38, Radial_Roughness=.55, Random_Roughness=.3, IOR=1.5)
    return g.out(h)


def m_skin():
    g = G("moth skin")
    return g.out(g.bsdf(Base_Color=(.030, .016, .010), Roughness=.6))


def m_shell():
    """bare chitin: claws, feet, shafts of the feelers"""
    g = G("moth shell")
    p = g.attr("rest", 1)
    c = g.mix(g.noise(p, 60, 4), (.055, .024, .012), (.17, .075, .032))
    return g.out(g.bsdf(Base_Color=c, Roughness=g.rng(g.noise(p, 220, 3), .3, .7, .28, .5), Coat_Weight=.15, Normal=g.bump(g.noise(p, 900, 3), .0002, .6)))


def m_joint():
    """soft folded skin between two hard parts"""
    g = G("moth joint")
    p = g.attr("rest", 1)
    c = g.mix(g.noise(p, 300, 3), (.070, .034, .020), (.165, .088, .050))
    return g.out(g.bsdf(Base_Color=c, Roughness=.5, Subsurface_Weight=.12, Subsurface_Radius=(.004, .002, .001), Normal=g.bump(g.noise(p, 1400, 3), .0002, .6)))


def m_feather():
    g = G("moth feather")
    i = g.n("HairInfo", out=None).outputs["Intercept"]
    c = g.mix(i, (.20, .085, .035), (.50, .29, .14))
    return g.out(g.n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=c, Roughness=.35, Radial_Roughness=.5))


def m_eye():
    """black compound eye: thousands of small lenses, under a smooth wet layer: the layer has no relief of its own, or every highlight gets rings"""
    g = G("moth eye")
    v = g.n("TexVoronoi", dict(feature="F1", voronoi_dimensions="3D"), out=None, Vector=g.attr("hexp", 1), Scale=1., Randomness=.55)
    d = v.outputs["Distance"]
    h = g.m_("SUBTRACT", 1., g.mul(d, d))
    seam = g.rng(d, .42, .62)
    f = g.n("LayerWeight", out=1, Blend=.35)
    deep = g.mix(f, (.0034, .0017, .0012), (.0008, .0007, .0007))
    deep = g.mix(g.mul(seam, .8), deep, (.011, .0066, .0042))
    s = g.bsdf(Base_Color=deep, Roughness=.34, Specular_IOR_Level=.07, Normal=g.bump(h, .00012, 1.), Coat_Weight=1., Coat_Roughness=.028, Coat_IOR=1.95)
    return g.out(s)


# ------------------------------------------------------------ wings
def wing_shape(w, x, y, side):
    """height of the skin of the wing over its plane: veins are ridges and valleys in turn, the skin between sags and waves"""
    P = np.stack([x, y, np.zeros_like(x) + side * 3], 1)
    near, pleat = np.full(len(x), 9.), np.zeros(len(x))
    vs = WD.veins(w, .012)
    for i, k in enumerate(k for k in vs if k != "x"):
        v, d = vs[k], np.full(len(x), 9.)
        for part in np.array_split(v, max(1, len(v) // 30)):
            d = np.minimum(d, np.sqrt((x[:, None] - part[None, :, 0]) ** 2 + (y[:, None] - part[None, :, 1]) ** 2).min(1))
        pleat += (1 if i % 2 else -1) * np.exp(-(d / .026) ** 2)
        near = np.minimum(near, d)
    r = np.hypot(x, y)
    out = smooth(r, .15, 1.3)
    z = .0150 * np.tanh(pleat) * smooth(r, .05, .45) * (1 - .3 * out)
    z -= (.007 + .019 * out) * (1 - np.exp(-(near / .035) ** 2)) * (1 + .8 * noise(P, 5, 7))
    z += .050 * out * noise(P, 1.9, 11 + side) + .014 * smooth(r, .2, .8) * noise(P, 6.0, 12) + .0022 * noise(P, 26, 13)
    return z


FAN = np.radians(25.)                                          # the vein of the hind wing that stays where it is when it folds


class Wing:
    """right (+1) or left (-1) wing: from the flat plane into the room"""
    def __init__(self, w, side, root, U, V, bend, cup, lag=0., flop=0.):
        self.w, self.s, self.root = w, side, np.asarray(root, float)
        self.U = unit(np.asarray(U, float))
        V = np.asarray(V, float)
        self.V = unit(V - self.U * np.dot(V, self.U))
        self.N = np.cross(self.U, self.V)                      # points to the back side for the right wing
        if side < 0:
            self.N = -self.N
        self.bend, self.cup, self.lag, self.flop = bend, cup, lag, flop
        self.tuck = 0.
        self.fan, self.flat = 0., 1.                           # fan: 0 spread .. .5 half as wide, the skin folded together between the veins. flat: how much of its waves the skin keeps

    def put(self, x, y, z=None, off=0.):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if z is None:
            z = wing_shape(self.w, x, y, self.s)
        if self.fan:                                           # like a fan: every vein turns about the root towards the leading edge
            a = -(np.arctan2(y, np.sqrt(x * x + 1e-4)) - FAN) * self.fan      # the same for the bit behind the root, otherwise it stays behind as a small round flap on the back
            x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
        z = z * self.flat
        if self.tuck:                                          # folded: the inner corner of the front wing goes down into the fur of the back instead of standing over it like a tab
            r = np.sqrt(x * x + y * y)
            z = z - self.tuck * smooth(r, .30, .07)
        x, y = x * WD.SCALE[self.w], y * WD.SCALE[self.w]
        # bend along the wing: an arc of growing curvature. lag, flop: the air holds the tip and the rear edge back while the wing swings
        k = self.bend
        xx = np.maximum(x, 0)
        h = -k * xx ** 2 / 2 - self.lag * xx ** 2 / 2 - self.flop * xx * np.maximum(-y, 0)
        kk = k + self.lag
        xs = x - (kk * kk) * xx ** 3 / 6
        c = self.cup * (np.abs(y) ** 2)
        q = z + off + h - c
        return self.root + xs[:, None] * self.U + y[:, None] * self.V + q[:, None] * self.N


def slerp_frame(A, B, k):
    """turns frame A (U,V,N rows) into B by one rotation about a fixed axis"""
    Rm = B.T @ A
    ang = np.arccos(np.clip((np.trace(Rm) - 1) / 2, -1, 1))
    ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]])
    return A @ rot(ax, np.degrees(ang) * k).T


def closed(s, phi, theta, delta, lift):
    """frame of a folded wing. phi: angle between the wing's own middle and the middle line of the back, theta: slope of the roof to the side, delta: how steeply it goes down.
    lift: what roof() adds later is taken off here"""
    p, th, d, a = np.radians([phi, theta, delta, lift])
    D, B = np.array([0, -np.cos(d), -np.sin(d)]), np.array([0, -np.sin(d), np.cos(d)])
    L = np.array([s * np.cos(th), 0, 0]) - np.sin(th) * B
    U, V = np.cos(p) * D + np.sin(p) * L, np.cos(p) * L - np.sin(p) * D
    return frame3(U, V * np.cos(a) + np.cross(U, V) * s * np.sin(a))


HCLOSED = [7., 27., 44., 15.8]                                 # the hind wing lies under the front one and does not reach over the middle line
FANNED = .50
SMOOTH = [float(x) for x in (mo.switch("MOTH_FANWAY", ".02 1.0 .6") or "").split()]      # "from to power": the hind wing folds over a longer way, so that its inner edge only ever moves inwards. Off: as in the pictures drawn so far
TUCKED = 0. if mo.STILL else float(os.environ.get('MOTH_TUCK', .016))          # m: how deep the left front wing's inner corner goes into the fur when it is folded


def frame3(U, V):
    U = unit(np.asarray(U, float))
    V = np.asarray(V, float)
    V = unit(V - U * np.dot(U, V))
    return np.stack([U, V, np.cross(U, V)])


def _ends(w, s):
    """folded and open frame of one wing"""
    e1, e2 = {("F", 1): (21.3, .04), ("F", -1): (24.6, -.05), ("H", 1): (-5.8, .05), ("H", -1): (-2.2, .0)}[(w, s)]
    c, n = np.cos(np.radians(e1)), np.sin(np.radians(e1))
    if w == "F":
        A, B = frame3((.43 * s, -.62, -.66), (.80 * s, .36, .18)), frame3((c * s, -.06 + e2, n), (-n * s, .04 + e2, c))
        return slerp_frame(A, B, -.04), B                        # a little further in, the two rear edges meet over the back
    return closed(s, *HCLOSED), frame3((c * s, .02 + e2, n), (-n * s, .02 + e2, c))


ENDS = {(w, s): _ends(w, s) for w in "FH" for s in (1, -1)}


def wing_frame(w, s, op, lift=0.):
    f = slerp_frame(*ENDS[w, s], op)
    if lift:                                                     # turns about the leading edge, the rear edge goes away from the back
        N = np.cross(f[0], f[1]) * s
        a = np.radians(lift)
        f = np.stack([f[0], f[1] * np.cos(a) - N * np.sin(a), f[2]])
    return f


@functools.lru_cache(None)
def _swing(w, s):
    """speed of the wing across its own plane, per metre from the root: what the air pushes against. A soft wing follows it on a spring"""
    tt = mo.TT[::4]
    fr = np.array([wing_frame(w, s, mo.OPEN[w, s](t)) for t in tt])
    v = np.gradient(fr[:, 0], tt, axis=0)
    N = np.cross(fr[:, 0], fr[:, 1]) * s
    v = np.interp(mo.TT, tt, (v * N).sum(1))
    return mo.Track(mo.spring(v, 4.2 if w == "F" else 5., .42))


def wings(t, p, th):
    """the four wings at second t. th: function (sideways, along, back) giving points on the thorax"""
    out = []
    for s in (1, -1):
        for w in ("H", "F"):
            op = p["op"][w, s]
            k = float(np.clip(op, 0, 1))
            if w == "F":
                root = th(.095 * s, .50, .74 + .06 * k)
                bend, cup = -.20 * (1 - op) + .11 * op, .10 * (1 - k) + .05 * k
            else:
                root = th(.080 * s, .30 + .06 * k, .70 + .04 * k)
                bend, cup = -.20 * (1 - op) + .08 * op, .06
            f = wing_frame(w, s, op, p["lift"][w, s])
            v = p["swing"][w, s]
            sh = p["shiver"] * np.sin(6.2832 * mo.BEAT * t - 1.1 + (0 if w == "F" else .9)) if p["shiver"] else 0.
            if not isinstance(t, str):                          # a stretched muscle quivers: the edges tremble, every wing a little differently
                sh += .62 * mo.strain(t) * np.sin(6.2832 * (11.6 + .5 * s) * t + (0 if w == "F" else 1.3)) * (.72 + .28 * np.sin(6.2832 * 3.1 * t + s))
            g = Wing(w, s, root, f[0], f[1], bend, cup, .050 * v + .013 * sh, .055 * v + .010 * sh)
            m = float(mo.ease(op, .02, .55))
            g.flat = (.55 if w == "F" else .40) * (1 - m) + m
            g.tuck = TUCKED * (1 - m) if w == "F" and s < 0 else 0.     # only the left one lies on top, the right one is down in the fur already
            if w == "H":
                g.fan = FANNED * (1 - (m if not SMOOTH else float(mo.ease(op, SMOOTH[0], SMOOTH[1])) ** SMOOTH[2]))
            # in the fold the hindwings lie under the forewings, open they lie behind them as well
            g.root = g.root + (np.array([0, 0, 0.]) if w == "F" else g.N * (-.014 * m + .006 * (1 - m)))
            if s < 0 and w == "F":
                g.root = g.root + g.N * .012 * (1 - k)
            out.append(g)
    return out


def m_wing(w, side, vein=False):
    n = f"wing {w}{'R' if side > 0 else 'L'}{' vein' if vein else ''}"
    g = G(n)
    uv = g.uv()
    col = g.img(f"{CACHE}/wing_{w}_col.png", uv, False, "EXTEND").outputs[0]
    aux = g.n("SeparateColor", out=None, Color=g.img(f"{CACHE}/wing_{w}_aux.png", uv, True, "EXTEND").outputs[0])
    wear = g.n("SeparateColor", out=None, Color=g.img(f"{CACHE}/wear_{w}_{'R' if side > 0 else 'L'}.png", uv, True, "EXTEND").outputs[0])
    rub = wear.outputs[1]
    back = g.n("NewGeometry", out=6)
    skin = (.17, .105, .060)
    c = g.mix(g.mul(rub, .62), col, skin)
    c = g.mix(g.mul(back, .55), c, (.30, .20, .13))
    tr = aux.outputs[1]
    b = g.bump(aux.outputs[0], .00055, .85)
    rough = g.m_("SUBTRACT", .62, g.mul(aux.outputs[2], .20))
    s = g.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.32, Sheen_Weight=g.rng(g.n("RGBToBW", Color=col), .02, .14, .012, .18), Sheen_Roughness=.45, Sheen_Tint=(1, .9, .78, 1), Normal=b)      # the black of the eye stays black when the wing turns away: there the sheen made it gray
    if vein:
        s = g.bsdf(Base_Color=g.mix(1., c, (.62, .50, .42), "MULTIPLY"), Roughness=.75, Specular_IOR_Level=.12, Normal=b)
        return g.out(s)
    warm = g.mix(1., g.n("Gamma", Color=c, Gamma=.80), (1., .88, .72), "MULTIPLY")
    tl = g.n("BsdfTranslucent", Color=warm)
    k = g.m_("ADD", g.mul(tr, 1.05), g.mul(rub, .22), clamp=True)
    s = g.n("MixShader", i0=k, i1=s, i2=tl)
    tp = g.n("BsdfTransparent")
    a = g.m_("GREATER_THAN", wear.outputs[0], .5)
    m = g.out(g.n("MixShader", i0=a, i1=tp, i2=s))
    return m


_wear = {}


def wear_map(w, side):
    k = f"{w}_{'R' if side > 0 else 'L'}"
    if k not in _wear:
        im = bpy.data.images.load(f"{CACHE}/wear_{k}.png", check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        a = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a)
        _wear[k] = a.reshape(im.size[1], im.size[0], 4)[..., 0]
    return _wear[k]


def wing_mesh(i, q, mats):
    """i: which of the four"""
    g = state(STRETCH)["wings"][i]
    w, s = g.w, g.s
    x0, x1, y0, y1 = WD.BOX[w]
    st = .0055 if q == "still" else .010
    nx, ny = int((x1 - x0) / st), int((y1 - y0) / st)
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing="ij")
    x, y = X.ravel(), Y.ravel()
    A = wear_map(w, s)
    iy = np.clip(((y - y0) / (y1 - y0) * (A.shape[0] - 1)).astype(int), 0, A.shape[0] - 1)
    ix = np.clip(((x - x0) / (x1 - x0) * (A.shape[1] - 1)).astype(int), 0, A.shape[1] - 1)
    B = A > .3
    d = max(2, int(st / ((x1 - x0) / A.shape[1])) + 1)
    C = np.zeros_like(B)                                       # widened by one cell
    for dy in (-d, 0, d):
        for dx in (-d, 0, d):
            C |= np.roll(np.roll(B, dy, 0), dx, 1)
    keep = C[iy, ix]
    F = grid(nx, ny)
    F = F[keep[F].any(1)]
    use = np.unique(F)
    new = np.full(len(x), -1)
    new[use] = np.arange(len(use))
    x, y = x[use], y[use]
    F = new[F]
    if s < 0:
        F = F[:, ::-1]
    uv = np.stack([(x - x0) / (x1 - x0), (y - y0) / (y1 - y0)], 1)
    nm = f"wing {w}{'R' if s > 0 else 'L'}"
    z = wing_shape(w, x, y, s)

    def f(t):
        b = state(t)
        return b["W"](b["wings"][i].put(x, y, z))
    move.pts(mesh(nm, f(move.NOW[0]), F, mats[0], uv), f)
    # veins as real tubes, half sunk into the skin
    lines, Fv, Uv, m = [], [], [], 0
    a = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    for k, v in WD.veins(w, .010).items():
        n = len(v)
        r = np.hypot(v[:, 0], v[:, 1])
        rad = np.interp(r, [0, .3, 1., 1.7], [.0070, .0044, .0024, .0012]) * (.6 if k in ("x", "A2") else 1) * (1 if w == "F" else .75)
        if w == "H":                                                  # the eye stays clean
            (ex, ey), R = WD.EYE["H"]
            rad = rad * (.02 + .98 * smooth(np.hypot(v[:, 0] - ex, v[:, 1] - ey), .85 * R, 1.2 * R))
        zv = wing_shape(w, v[:, 0], v[:, 1], s) - rad * .66
        lines.append((v, zv, rad))
        q2 = np.stack([(v[:, 0] - x0) / (x1 - x0), (v[:, 1] - y0) / (y1 - y0)], 1)
        Fv.append(grid(n, 8, close_v=True) + m)
        Uv.append(np.repeat(q2, 8, 0))
        m += n * 8

    def fv(t):
        b = state(t)
        g_, V = b["wings"][i], []
        for v, zv, rad in lines:
            p = g_.put(v[:, 0], v[:, 1], zv)
            t_ = unit(np.gradient(p, axis=0))
            sd = unit(np.cross(t_, g_.N))
            up = np.cross(t_, sd)
            V.append((p[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * sd[:, None] + np.sin(a)[None, :, None] * up[:, None])).reshape(-1, 3))
        return b["W"](np.vstack(V))
    move.pts(mesh(nm + " veins", fv(move.NOW[0]), np.vstack(Fv), mats[1], np.vstack(Uv)), fv)


def on_wing(i, x, y):
    """carrier for hair rooted at x, y on wing i: place and a frame (out of the skin, outwards along the wing, across)"""
    w, s = "HFHF"[i], (1, 1, -1, -1)[i]
    e = .004
    zz = [wing_shape(w, a_, b_, s) for a_, b_ in ((x, y), (x + e, y), (x, y + e))]
    r = np.maximum(np.hypot(x, y), 1e-6)
    dirn = np.stack([x, y], 1) / r[:, None]

    def at(b):
        g = b["wings"][i]
        R = g.put(x, y, zz[0])
        du, dv = g.put(x + e, y, zz[1]) - R, g.put(x, y + e, zz[2]) - R
        return R, unit(np.cross(du, dv)) * s, unit(du * dirn[:, :1] + dv * dirn[:, 1:])

    def carry(t):
        b = state(t)
        R, N, T = at(b)
        r0, M = b["W"].hang(R, axes(N, T))
        return r0, M, np.zeros_like(r0)
    return at, carry


def wing_colour(w, p):
    """painted colour of wing w at the places p"""
    x0, x1, y0, y1 = WD.BOX[w]
    im = bpy.data.images.load(f"{CACHE}/wing_{w}_small.png", check_existing=True)
    im.colorspace_settings.name = "Non-Color"
    if (w, "c") not in _wear:
        a_ = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a_)
        _wear[(w, "c")] = a_.reshape(im.size[1], im.size[0], 4)[..., :3] ** 2.2
    CM = _wear[(w, "c")]
    return CM[np.clip(((p[:, 1] - y0) / (y1 - y0) * (CM.shape[0] - 1)).astype(int), 0, CM.shape[0] - 1), np.clip(((p[:, 0] - x0) / (x1 - x0) * (CM.shape[1] - 1)).astype(int), 0, CM.shape[1] - 1)]


def wing_hair(i, mat, rng, q):
    """fringe along the outer edge and long silky hair at the root and along the inner edge"""
    ref = state(STRETCH)
    g = ref["wings"][i]
    w, s = g.w, g.s
    x0, x1, y0, y1 = WD.BOX[w]
    A = wear_map(w, s)
    def al(p):
        return A[np.clip(((p[:, 1] - y0) / (y1 - y0) * (A.shape[0] - 1)).astype(int), 0, A.shape[0] - 1), np.clip(((p[:, 0] - x0) / (x1 - x0) * (A.shape[1] - 1)).astype(int), 0, A.shape[1] - 1)]
    k = MANY[q]
    o = WD.outline(w)
    n = int(26000 * k)
    f = rng.uniform(0, len(o) - 1, n)
    j = f.astype(int)
    p = o[j] + (o[(j + 1) % len(o)] - o[j]) * (f - j)[:, None]
    tan = unit(np.roll(o, -2, 0)[j] - np.roll(o, 2, 0)[j])
    nn = np.stack([tan[:, 1], -tan[:, 0]], 1)
    if np.mean((nn * (p - o.mean(0))).sum(1)) < 0:
        nn = -nn
    q1 = p + nn * .006
    todo = np.ones(n, bool)
    for _ in range(60):
        todo &= al(q1) < .5
        q1[todo] -= nn[todo] * .002
    ok = ~todo & (np.hypot(*q1.T) > .12)
    q1, nn, tan = q1[ok], nn[ok], tan[ok]
    n = len(q1)
    ln = rng.uniform(.004, .011, n) * (.5 + .9 * (rng.uniform(0, 1, n) > .25))
    d = unit(nn + tan * rng.normal(0, .28, (n, 1)))
    lines = [g.put(*(q1 + d * (ln * u)[:, None] - nn * .003 * (1 - u)).T, None, .001) for u in (0, .5, 1)]
    P = np.stack(lines, 1) + rng.normal(0, .0007, (n, 3, 3)) * np.array([0, .5, 1])[None, :, None]
    c = np.where((hsh(np.floor(f[ok] / 9), 1.) > .45)[:, None], CREAM * .75, BROWN * 1.6)
    a_, b_ = np.array([(0, -.09), (1.07, -.544)] if w == "F" else [(0, -.08), (.825, -.678)])      # along the inner edge the fringe has the colour of the wing next to it, the light and dark steps belong to the outer edge
    u_ = np.clip(((q1 - a_) @ (b_ - a_)) / ((b_ - a_) @ (b_ - a_)), 0, 1)
    in_ = smooth(np.linalg.norm(q1 - a_ - u_[:, None] * (b_ - a_), axis=1), .075, .045) * smooth(u_, .97, .88)
    c = c + (wing_colour(w, q1 - nn * .022) * 1.05 - c) * in_[:, None]
    at, carry = on_wing(i, q1[:, 0], q1[:, 1])
    R, N, T = at(ref)
    rw = {"still": 1., "draft": 1.4, "move": 2.2}[q]
    ob = hair(f"wing fringe {w}{s}", P, np.array([.00030, .00026, .00008]) * rw, mat, dict(base=c * .7, tip=c))
    riders(ob, P, R, axes(N, T), np.arange(n), carry)
    # coat on the root
    n = int((8200 if w == "F" else 8600) * k)
    r = .02 + .40 * rng.uniform(0, 1, n * 3) ** 1.9 * (1 if w == "F" else 1.25)
    lo, hi = (-.62, .34) if w == "F" else (-1.35, .55)
    a = rng.uniform(lo, hi, n * 3)
    if w == "H":
        a = np.where(rng.uniform(0, 1, n * 3) < .55, rng.uniform(-1.35, -.75, n * 3), a)
        r = np.where(a < -.75, r * 1.35, r)
    x, y = r * np.cos(a), r * np.sin(a)
    ok = np.nonzero(al(np.stack([x, y], 1)) > .5)[0][:n]
    x, y, r = x[ok], y[ok], r[ok]
    at, carry = on_wing(i, x, y)
    R, N, T = at(ref)
    L = np.interp(r, [0, .12, .26, .60], [.050, .036, .011, .006])
    m = np.clip(r / .45 + rng.normal(0, .15, len(r)), 0, 1)
    pc = wing_colour(w, np.stack([x, y], 1))
    pc = mix3(RUST * .85, pc * 1.15, np.clip((r - .06) / .12, 0, 1))
    fur(f"wing coat {w}{s}", R, N, T, L, pc * .55, pc, 16, .0050, {"still": .00018, "draft": .00034, "move": .0006}[q], mat, rng, carry, 6, .35, .08, .04, .07, sink=.001)


# ------------------------------------------------------------ legs
def ik(a, b, l1, l2, pole):
    d = b - a
    L = np.linalg.norm(d)
    L2 = min(L, (l1 + l2) * .995)
    u = d / L
    b = a + u * L2
    x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2)
    h = np.sqrt(max(l1 * l1 - x * x, 1e-8))
    p = pole - u * np.dot(pole, u)
    return a + u * x + unit(p) * h, b


# name: place of the hip on the chest (sideways, along), thigh, shin, foot, thickness
LEGS = dict(fl=((-.060, .82), .195, .192, .150, .86), fr=((.060, .82), .185, .190, .150, .86), ml=((-.090, .56), .265, .265, .150, .95), mr=((.090, .58), .240, .240, .150, .95),
            hl=((-.085, .30), .490, .510, .170, 1.25), hr=((.085, .30), .490, .510, .170, 1.25))
if mo.STILL:                                                 # leg lengths of the approved still at 12.3
    for _k, _f in mo.FIT.items():
        LEGS[_k] = (LEGS[_k][0], *_f[:3], LEGS[_k][4])
if mo.STANCE:                                                # trial: the hind legs that carry her are seen from behind, so they are as strong as that
    for _k in ("hl", "hr"):
        LEGS[_k] = (*LEGS[_k][:4], mo.STRONG)
_U34, _U80 = np.linspace(0, 1, 34), np.linspace(0, 1, 80)
_CUT = [0, .35, .57, .74, .87, 1.]


def around(u, phi):
    """direction from the line hip-shin's end (unit u) to the knee: phi 0 straight up, then turning round the line"""
    a = unit(np.array([0, 0, 1.]) - u * u[2])
    return a * np.cos(phi) + np.cross(u, a) * np.sin(phi)


STIFF = float(mo.switch("MOTH_STIFFFOOT", "1", "0"))            # 1: the first piece of the left front foot stays straight while it holds the lid, all the bend goes into the joints before and behind it. Off: it bends in itself, as in the pictures drawn so far


def stiff_foot(line, La):
    """the foot's line with a straight first piece of the right length, and how long all of it is then"""
    P = resample(line, 200)
    n = La * _CUT[1]
    d = np.linalg.norm(P - P[0], axis=1)
    i = max(int(np.argmax(d >= n)), 1)
    q = (n - d[i - 1]) / max(d[i] - d[i - 1], 1e-9)
    Q = P[i - 1] + (P[i] - P[i - 1]) * q
    new = np.vstack([P[0] + (Q - P[0]) * np.linspace(0, 1, 40)[:, None], P[i:]])
    return new, np.linalg.norm(np.diff(new, axis=0), axis=1).sum()


@functools.lru_cache(200)
def leg_at(k, t):
    return leg_shape(k, t)


def leg_shape(k, t, phi=None):
    """all lines of one leg at second t, in the room. phi: where the knee points (None: as knees.py has worked it out, or as the foot asks for)"""
    b = state(t)
    (hx, hs), l1, l2, La, th = LEGS[k]
    q = 11.06 if isinstance(t, str) else t
    F = mo.foot(k, q) if k[0] != "h" else mo.hind(-1 if k == "hl" else 1, 0. if isinstance(t, str) else q, isinstance(t, str))
    P = b["thorax"].at(np.array([hs]), np.array([np.pi - .5 * np.sign(hx)]))[0]
    P[0, 0] = X0 + hx
    hip = b["W"](P)[0]
    p1, p2 = F.via
    e1 = unit(p1 - p2)
    cur = lambda pts, n: resample(catmull(np.array(pts), 12), n)
    low = cur([p1, p2, F.toe], 24)
    llow = np.linalg.norm(np.diff(low, axis=0), axis=1).sum()
    c, a2 = La - llow, -F.D
    v = np.linspace(0, 1, 28)[:, None]
    if phi is None and not isinstance(t, str):
        phi = mo.knee(k, t)
    pole = F.pole
    for _ in range(7):                                            # the foot keeps its length: look for the end of the shin from which it just fits
        A = p1 + F.D * c
        if phi is not None:
            pole = around(unit(A - hip), phi)
        knee, A2 = ik(hip, A, l1, l2, pole)
        a2 = unit(A2 - knee)
        B1, B2 = A + a2 * c * .36, p1 + e1 * c * .34
        arc = (1 - v) ** 3 * A + 3 * v * (1 - v) ** 2 * B1 + 3 * v * v * (1 - v) * B2 + v ** 3 * p1
        c *= (La - llow) / np.linalg.norm(np.diff(arc, axis=0), axis=1).sum()
    sf = STIFF * float(mo.ease(t, 11.60, 11.92) * (1 - mo.ease(t, 13.55, 13.95))) if STIFF and k == "fl" and not mo.STILL and not isinstance(t, str) else 0.
    if sf > 0:
        def line(c):
            A = p1 + F.D * c
            knee, A2 = ik(hip, A, l1, l2, around(unit(A - hip), phi) if phi is not None else F.pole)
            a2 = unit(A2 - knee)
            B1, B2 = A + a2 * c * .36, p1 + e1 * c * .34
            arc = (1 - v) ** 3 * A + 3 * v * (1 - v) ** 2 * B1 + 3 * v * v * (1 - v) * B2 + v ** 3 * p1
            return A, knee, a2, arc, *stiff_foot(np.vstack([arc[:-1], low]), La)
        c1 = c
        for _ in range(12):
            c1 += (La - line(c1)[5]) * .8
        A, knee, a2, arc, hard, _ = line(c + (c1 - c) * sf)
    reach = np.linalg.norm(A - hip) / (l1 + l2)
    foot = A
    tar = resample(np.vstack([arc[:-1], low]), 80)
    if sf > 0:
        tar = tar + (resample(hard, 80) - tar) * sf
        j = np.arange(80)[:, None]
        g_ = np.exp(-.5 * ((j - j.T) / 1.3) ** 2)
        tar = tar + (g_ @ tar / g_.sum(1)[:, None] - tar) * np.exp(-.5 * ((j - 79 * _CUT[1]) / 3.) ** 4)       # a soft joint, no crack in the skin
    a1 = unit(knee - hip)
    out = unit(a1 - a2)                                           # outer side of the bend
    hinge = unit(np.cross(a1, a2))
    o1, o2 = unit(out - a1 * (out @ a1)), unit(out - a2 * (out @ a2))
    kA, kB = knee - a1 * .0125 * th - out * .0030, knee + a2 * .0125 * th - out * .0030
    at = lambda a, b_, k_: a + (b_ - a) * k_
    fem = cur([hip, at(hip, kA, .30) + o1 * l1 * .085 + hinge * l1 * .02, at(hip, kA, .66) + o1 * l1 * .080, kA], 34)
    tib = cur([kB, at(kB, foot, .28) + o2 * l2 * .040, at(kB, foot, .66) + o2 * l2 * .050 - hinge * l2 * .02, foot], 34)
    t_ = unit(F.toe - tar[-7])
    sd = np.cross(t_, F.grab)
    sd = unit(sd) if np.linalg.norm(sd) > .1 else hinge
    gr = unit(F.grab - t_ * (F.grab @ t_))
    side = hinge * (1 - _U80[:, None]) + sd * _U80[:, None]
    fr = lambda line, s_: (lambda T: (T, unit(np.cross(np.cross(T, s_), T)), None))(unit(np.gradient(line, axis=0)))
    fr2 = {}
    for n_, line, s_ in (("thigh", fem, hinge), ("shin", tib, hinge), ("foot", tar, side)):
        T, S, _ = fr(line, s_)
        fr2[n_] = (T, S, np.cross(T, S))
    return dict(hip=hip, knee=knee, foot=foot, toe=F.toe, a1=a1, a2=a2, out=out, hinge=hinge, o1=o1, o2=o2, kA=kA, kB=kB, fem=fem, tib=tib, tar=tar, t=t_, sd=sd, gr=gr, fr=fr2, reach=reach,
                twist=float(np.linalg.norm(side, axis=1).min()), air=getattr(F, "air", False), l1=l1, l2=l2, th=th, back=float(hinge @ sd))


def _radii(th):
    rf = np.interp(_U34, [0, .08, .28, .58, .86, .96, 1], [.0098, .0126, .0140, .0114, .0080, .0078, .0060]) * th
    rt = np.interp(_U34, [0, .05, .18, .5, .82, .95, 1], [.0044, .0062, .0072, .0058, .0046, .0052, .0040]) * th
    r = np.zeros(80)
    for i in range(5):
        k = (_U80 >= _CUT[i]) & (_U80 <= _CUT[i + 1])
        r[k] = np.interp((_U80[k] - _CUT[i]) / (_CUT[i + 1] - _CUT[i]), [0, .12, .55, .86, 1], [.0021, .0027, .0034, .0043, .0030]) * (1 - .065 * i) * th
    return rf, rt, r


def leg_bags(k, t):
    """hard parts and joint skin of one leg as meshes. Same number of points at every second"""
    g = leg_at(k, t)
    th, a1, a2, out, hinge, kA, kB, knee, foot, toe = (g[x] for x in ("th", "a1", "a2", "out", "hinge", "kA", "kB", "knee", "foot", "toe"))
    rf, rt, _ = _radii(th)
    cur = lambda pts, n: resample(catmull(np.array(pts), 12), n)
    b, j = Bag(), Bag()
    b.tube(g["fem"], rf, 20, side=hinge)
    b.tube(g["tib"], rt, 18, side=hinge)
    B3 = np.stack([hinge, np.cross(a1, hinge), a1], 1)
    C3 = np.stack([hinge, np.cross(a2, hinge), a2], 1)
    for s_ in (-1, 1):                                            # the two knobs the shin turns on
        b.add(*ball(kA + a1 * .0035 * th + hinge * s_ * .0050 * th, .0040 * th, R=B3))
        b.add(*ball(kB - a2 * .0015 * th + hinge * s_ * .0030 * th, .0036 * th, R=C3))
    arc = cur([kA - a1 * .003, kA + a1 * .004 * th, knee - out * .0042 * th, kB - a2 * .004 * th, kB + a2 * .003], 40)
    j.tube(arc, (.0052 + .0005 * np.sin(np.linspace(0, 1, 40) * 34)) * th, 16, side=hinge)
    # spurs: one long, one short, they leave the shin a little before its end
    p0, o2 = g["tib"][-8], g["o2"]
    for s_, ln in ((1, .016), (-1, .011)):
        d = unit(a2 * .62 + hinge * s_ * .50 - o2 * .60)
        r0 = p0 + hinge * s_ * .0022 * th - o2 * .0016
        b.tube(cur([r0, r0 + d * ln * .5 + a2 * .0010, r0 + d * ln + a2 * .0050], 12), np.array([.0020, .0021, .0020, .0019, .0018, .0016, .0014, .0012, .0010, .0008, .0005, .0002]) * th, 9, side=o2)
    # the foot: five links, each narrow at its root and thicker at its end
    tar, S = g["tar"], g["fr"]["foot"][1]
    for i in range(5):
        w = np.linspace(_CUT[i] + .010, _CUT[i + 1] - .004, 16)
        l = np.stack([np.interp(w, _U80, tar[:, c_]) for c_ in range(3)], 1)
        sl = np.stack([np.interp(w, _U80, S[:, c_]) for c_ in range(3)], 1)
        b.tube(l, np.interp(np.linspace(0, 1, 16), [0, .12, .55, .86, 1], [.0021, .0027, .0034, .0043, .0030]) * (1 - .065 * i) * th, 12, side=sl)
    j.tube(tar, .0019 * th, 8, side=S)
    b.add(*ball(foot, .0042 * th, R=C3))
    t_, sd, gr = g["t"], g["sd"], g["gr"]
    b.add(*ball(toe + t_ * .0015 + gr * .0008, .0026 * th, R=np.stack([sd, gr, t_], 1)))
    for s_ in (-1, 1):
        c = [toe - t_ * .005 + sd * s_ * .0010, toe + t_ * .0045 + sd * s_ * .0042 - gr * .0006, toe + t_ * .0105 + sd * s_ * .0068 + gr * .0016, toe + t_ * .0125 + sd * s_ * .0066 + gr * .0078]
        b.tube(cur(c, 12), np.array([.0021, .0022, .0021, .0020, .0018, .0016, .0014, .0012, .0009, .0007, .0004, .0002]) * th, 9, side=sd)
    return b, j


def leg(k, mats, rng, q):
    """thigh (thick, narrows to the knee), knee (two round knobs, soft skin between them), shin with two spurs, five links, two claws, coat with bald places"""
    name = {"hl": "leg hind -1", "hr": "leg hind 1"}.get(k, "leg " + k)
    rest = leg_bags(k, WORK)
    now = leg_bags(k, move.NOW[0])
    for i, (nm, m) in enumerate(((name, "shell"), (name + " joints", "joint"))):
        o = mesh(nm, np.vstack(now[i].V), np.vstack(now[i].F), mats[m], None, {"rest": np.vstack(rest[i].V)})
        move.pts(o, functools.partial(lambda i_, t: np.vstack(_bags(k, t)[i_].V), i))
    # coat: long on the outer side, short below and towards the foot, a few places are rubbed bald
    g = leg_at(k, WORK)
    th = g["th"]
    rf, rt, rtar = _radii(th)
    kk = MANY[q]
    rw = {"still": .00017, "draft": .00032, "move": .00050}[q]
    for nm, key_, rad, o_, dens, L0, L1, c0, c1, lift, kids, sp in (
            ("thigh", "fem", rf, g["o1"], 5200, .0070, .0185, DEEP, RUST * .92, .20, 10, .0026), ("shin", "tib", rt, g["o2"], 3600, .0042, .0120, DEEP, RUST * .76 + TAN * .28, .20, 9, .0020),
            ("foot", "tar", rtar, np.array([0, 0, 1.]), 2200, .0026, .0046, BROWN * 1.3, TAN * 1.15, .22, 6, .0009)):
        N = len(g[key_])
        n = int(dens * kk)
        f = rng.uniform(0, 1, n) * (N - 1.001)
        a = rng.uniform(0, 6.2832, n)

        def roots(g_, f, a, key_=key_, nm=nm, rad=rad):
            line = g_[key_]
            T, S, U = g_["fr"][nm]
            i = f.astype(int)
            u = (f - i)[:, None]
            m = lambda A: A[i] * (1 - u) + A[i + 1] * u
            nn = unit(np.cos(a)[:, None] * m(S) + np.sin(a)[:, None] * m(U))
            return m(line) + nn * (rad[i] * (1 - u[:, 0]) + rad[i + 1] * u[:, 0])[:, None], nn, unit(m(T))
        R, nn, T = roots(g, f, a)
        v = f / (N - 1)
        high = smooth(nn @ o_, -.5, .95)
        ln = (L0 + (L1 - L0) * high) * (1 + .30 * noise(R, 30, 9)) * th
        ln *= {"thigh": np.interp(v, [0, .75, 1], [1, .85, .55]), "shin": np.interp(v, [0, .06, .5, 1], [.6, 1, .80, .45]), "foot": np.interp(v, [0, 1], [1., .55])}[nm]
        rub = noise(R, 26 if nm != "foot" else 60, 21) + .35 * noise(R, 90, 22)
        q1, q2 = np.quantile(rub, [.84, .925])
        keep = (rub < q2) | (rng.uniform(0, 1, n) < .06)
        ln = np.where(rub > q1, ln * .55, ln)
        band = smooth(np.sin(v * 6.2832 * (1.5 if nm == "shin" else 5. if nm == "foot" else .5) + 1), .3, .7)
        cb = mix3(c0, c0 * .7, band)
        ct = mix3(c1, CREAM * .8 if nm != "thigh" else ROSE, band * {"thigh": .22, "shin": .45, "foot": .6}[nm])
        ct = mix3(ct, TAN, .14 * high * (nm != "foot"))
        ct = ct * np.interp(v, [0, .85, 1.], [1, 1, .62])[:, None] if nm == "thigh" else ct * np.interp(v, [0, .12, .4], [.62, .9, 1.])[:, None] if nm == "shin" else ct
        fk, ak = f[keep], a[keep]

        def carry(t, fk=fk, ak=ak, roots=roots):
            r0, n0, t0 = roots(leg_at(k, t), fk, ak)
            return r0, axes(n0, t0), np.zeros_like(r0)
        fur(f"{name} {nm}", R[keep], nn[keep], T[keep], ln[keep], cb[keep], ct[keep], kids, sp, rw * (1 if nm != "foot" else .75), mats["fur"], rng, carry, 6, .68, lift, .06, .15, sink=.001)


@functools.lru_cache(64)
def _bags(k, t):
    return leg_bags(k, t)


# ------------------------------------------------------------ head
HS = 1.12                                       # size of the head


def _turn(A):
    """the pure turning in a matrix"""
    U, _, Vt = np.linalg.svd(A)
    return U @ Vt


@functools.lru_cache(200)
def head_at(t):
    """place and turning of the head in the room: 3x3 (right, forward, up as columns), middle"""
    W = warp(t)
    rest = isinstance(t, str)
    sh = {WORK: 0., STRETCH: 1.}[t] if rest else float(mo.st(t, .07 * mo.free(t)))
    c = W(lerp(HEAD0, HEAD1, sh)[None])[0]
    A = W.lin()
    up = np.array([0, 0, 1.])
    if rest:
        f, roll = lerp((-.17, 1, -.36), (.05, 1, .22), sh), 0.
    else:
        c = c + np.array([0, -.40 * W.fwd * (c[2] - .52), 0]) + np.array([0, .4, -1.]) * mo.head_nod(t)
        f0 = np.linalg.solve(A, unit(mo.gaze(t) - c))
        f, roll = lerp(unit(f0), unit(np.array((.05, 1, .22))), mo.head_up(t)), mo.head_roll(t)
        f = f + np.array([.030 * mo.wander(t, 33, .4), 0, .022 * mo.wander(t, 34, .45)]) * mo.free(t)       # it never stands quite still
    f = unit(f)
    x = unit(np.cross(f, up))
    B = np.stack([x, f, np.cross(x, f)], 1)
    if roll:
        B = rot(f, roll) @ B
    fw = np.eye(3)
    fw[1, 2] = W.fwd
    S = np.eye(3)
    S[0, 2] = W.lean
    return S @ _turn(fw @ W.Rz @ B), c                              # the sideways slant of the body goes through the head too, as in the two approved stills


def _slant(s):
    """a slant x += s z as turning, stretching, turning. Written so that nothing jumps when s goes through 0"""
    P2 = lambda a: np.array([[np.cos(a), 0, -np.sin(a)], [0, 1., 0], [np.sin(a), 0, np.cos(a)]])
    d, k = .5 * np.arctan(s / 2), (s + np.sqrt(s * s + 4)) / 2
    return P2(np.pi / 4 - d) @ np.diag([k, 1, 1 / k]), P2(np.pi / 4 + d).T


def head_outer(t):
    """place and stretching: the parent of the head. An object by itself cannot be slanted, a turned one in a stretched parent is"""
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = _slant(warp(t).lean)[0], head_at(t)[1]
    return m


def head_inner(t):
    m = np.eye(4)
    m[:3, :3] = _turn(np.linalg.solve(_slant(warp(t).lean)[0], head_at(t)[0]))
    return m


_FA = lambda sd: np.array([(.020 * sd, .030, .046), (.050 * sd, .062, .092), (.120 * sd, .105, .150), (.215 * sd, .140, .188), (.300 * sd, .170, .190), (.370 * sd, .200, .160)])
_FB = lambda sd: np.array([(.020 * sd, .030, .046), (.050 * sd, .050, .110), (.125 * sd, .060, .205), (.215 * sd, .055, .290), (.295 * sd, .040, .345), (.360 * sd, .020, .375)])


TURN = [0., -28.]


def feeler_points(sd, t):
    """six points of a feeler in the frame of the head"""
    if isinstance(t, str):
        return lerp(_FB(sd), _FA(sd), {WORK: 1., STRETCH: 0.}[t])
    P = lerp(_FB(sd), _FA(sd), float(mo.droop(sd, t)))
    a = 4.2 * mo.wander(t, 20 + sd, .42) + 1.1 * mo.tremble(t) * np.sin(6.2832 * 11.7 * t + sd) + .8 * mo.shiver(t) * np.sin(6.2832 * 20 * t)      # up and down
    b = 3.6 * mo.wander(t, 24 + sd, .33) + .7 * mo.tremble(t) * np.sin(6.2832 * 9.1 * t + 2 * sd)                                                 # together and apart
    O = P[0]
    a, b = a * mo.free(t), b * mo.free(t)
    k = 0. if mo.STILL else mo.bump(t, 13.62, 14.0, 15.0)
    a, b = a + 7. * k * np.sin(6.2832 * 1.02 * (t - 13.72) - .6 * sd), b + 4.5 * k * np.sin(6.2832 * .83 * (t - 13.66) + .4 * sd)      # they feel the air while the wings are open
    if sd > 0:                                                  # the camera would look at this one from its end while it rises behind the head
        a, b = a + TURN[0] * mo.bump(t, 12.50, 12.98, 13.55), b + TURN[1] * mo.bump(t, 12.50, 12.98, 13.55)
    return (P - O) @ (rot((1, 0, 0), a) @ rot((0, 0, 1), b * sd)).T + O


@functools.lru_cache(100)
def feeler(sd, t):
    """middle line of a feeler in the room and its frame. The tip is .08 s behind the root: it drags"""
    P0 = feeler_points(sd, t) * HS
    if isinstance(t, str):
        M, c = head_at(t)
        P = P0 @ M.T + c
    else:
        P = []
        for i in range(6):
            t1 = t - .080 * (i / 5.) ** 1.3 * mo.free(t)
            M, c = head_at(t1)
            P.append(M @ (feeler_points(sd, t1)[i] * HS) + c)
        P = np.array(P)
        for i in range(5):                                          # it does not get longer by that
            P[i + 1:] += P[i] + unit(P[i + 1] - P[i]) * np.linalg.norm(head_at(t)[0] @ (P0[i + 1] - P0[i])) - P[i + 1]
    l = resample(catmull(P, 16), 140)
    if not isinstance(t, str):
        l[:, 0] -= warp(t).lean * np.maximum(l[:, 2] - 1.72, 0)          # the slant ends at this height, as in the approved still
    T = unit(np.gradient(l, axis=0))
    side = unit(np.cross(T, head_at(t)[0] @ np.array([.25 * sd, -.75, .55])))           # the flat of the feather
    return l, T, side, np.cross(side, T)


def head(mats, rng, q):
    """everything rigid is built around the middle of the head and hangs on the empty HEAD, the feelers go their own way"""
    HEAD = bpy.data.objects.new("HEAD", None)
    link(HEAD)
    SLANT = bpy.data.objects.new("HEAD slant", None)
    link(SLANT)
    H = lambda P: np.asarray(P, float) * HS
    b = Bag()
    b.add(*ball((0, 0, 0), 1, 24, 32, (.060, .058, .058)))
    mesh("head skin", H(np.vstack(b.V)), np.vstack(b.F), mats["skin"], parent=HEAD)
    # eyes
    for s in (-1, 1):
        ec, er = np.array([.044 * s, .019, -.004]), np.array([.0455, .0565, .0605])
        n = 96 if q == "still" else 48
        V, F = ball((0, 0, 0), 1, n, n * 2)
        hx = V * 52.                                  # lenses of about .7 mm
        mesh(f"eye {'R' if s > 0 else 'L'}", H(V * er + ec), F, mats["eye"], None, {"hexp": hx}, parent=HEAD)
    # coat of the head: every root on the ellipsoid that is not on an eye
    kk = MANY[q]
    fat = {"still": 1., "draft": 1.8, "move": 2.8}[q]
    n = int(9000 * kk)
    d = unit(rng.normal(0, 1, (n, 3)))
    R = d * np.array([.060, .058, .058])
    keep = np.ones(n, bool)
    for s in (-1, 1):
        e = (R - np.array([.044 * s, .019, -.004])) / np.array([.0455, .0565, .0605])
        keep &= np.linalg.norm(e, axis=1) > 1.02
    R, d = R[keep], d[keep]
    N = unit(d / np.array([.060, .058, .058]))
    top = smooth(d[:, 2], -.1, .7)
    face = smooth(d[:, 1], .1, .8)
    T = unit(np.array([0, -1., .25]) * (1 - face)[:, None] + np.array([0, .3, -1.]) * face[:, None] + rng.normal(0, .15, (len(R), 3)))
    T = unit(T - N * (T * N).sum(1, keepdims=True))
    L = .016 + .020 * top * (1 - face) + .010 * smooth(-d[:, 1], 0, .8)
    bc = mix3(DEEP, DEEP * 1.6, top)
    tc = mix3(RUST * .62, CREAM, smooth(top * (1 - .6 * face) + .25 * noise(R, 30, 2), .35, .8))
    HAIR = bpy.data.objects.new("HEAD coat", None)                  # the hairs are grown in the head's own size and scaled as one
    link(HAIR, HEAD)
    HAIR.scale = (HS, HS, HS)
    fur("head coat", R, N, T, L, bc, tc, 14, .0026, .00019 * fat / HS, mats["fur"], rng, None, 6, .6, .55, .05, .2, sink=.002, parent=HAIR)
    # a ring of short pale bristles around each eye
    for s in (-1, 1):
        a = rng.uniform(0, 6.2832, int(1500 * kk))
        ec, er = np.array([.044 * s, .019, -.004]), np.array([.0455, .0565, .0605])
        P = np.stack([np.full_like(a, -.30 * s) + rng.normal(0, .05, len(a)), np.cos(a) * .955, np.sin(a) * .955], 1)
        R = P * er * 1.02 + ec
        N = unit(np.stack([np.full_like(a, .35 * s), np.cos(a), np.sin(a)], 1))
        T = unit(np.stack([np.full_like(a, 1. * s), np.cos(a) * .2, np.sin(a) * .2], 1))
        T = unit(T - N * (T * N).sum(1, keepdims=True))
        fur(f"eye rim {s}", R, N, T, .011, TAN * .6, CREAM, 7, .0016, .00016 * fat / HS, mats["fur"], rng, None, 5, .4, .8, .0, .16, sink=.003, parent=HAIR)
    # palps: two short furry feelers in front of the mouth, and a small rolled tongue
    b = Bag()
    for s in (-1, 1):
        l = resample(catmull([(.018 * s, .040, -.040), (.021 * s, .072, -.056), (.019 * s, .096, -.046), (.017 * s, .110, -.032)], 8), 14)
        b.tube(l, np.interp(np.linspace(0, 1, 14), [0, .4, .75, 1], [.008, .010, .008, .004]), 10)
        t, sd, up = frames(l)
        m = int(1500 * kk)
        i = rng.integers(0, 14, m)
        a = rng.uniform(0, 6.2832, m)
        nn = np.cos(a)[:, None] * sd[i] + np.sin(a)[:, None] * up[i]
        fur(f"palp {s}", l[i] + nn * .008, nn, t[i], .017, DEEP, TAN, 9, .0018, .00018 * fat / HS, mats["fur"], rng, None, 5, .5, .4, .05, .15, sink=.001, parent=HAIR)
    a = np.linspace(0, 6.2832 * 2.4, 90)
    r = .015 * (1 - a / a.max() * .75)
    b.tube(np.stack([np.zeros_like(a), .060 + r * np.cos(a), -.052 + r * np.sin(a)], 1), np.linspace(.0030, .0014, 90), 8)
    V = H(np.vstack(b.V))
    mesh("mouth", V, np.vstack(b.F), mats["shell"], None, {"rest": V}, parent=HEAD)
    move.obj(SLANT, head_outer)
    move.obj(HEAD, head_inner)
    HEAD.parent = SLANT
    # feelers: shaft, two rows of combs, every tooth with two rows of fine hair
    rs = np.interp(np.linspace(0, 1, 140), [0, .04, .2, 1], [.0058, .0050, .0036, .0012]) * HS

    def shafts(t):
        b = Bag()
        for sd in (-1, 1):
            l, T, side, nrm = feeler(sd, t)
            b.tube(l, rs, 10, side=side)
        return b
    b, b0 = shafts(move.NOW[0]), shafts(WORK)
    move.pts(mesh("feeler shafts", np.vstack(b.V), np.vstack(b.F), mats["shell"], None, {"rest": np.vstack(b0.V)}), lambda t: np.vstack(shafts(t).V))
    CP, CR, HP, CI, HI = [], [], [], [], []
    fr0 = [feeler(sd, WORK) for sd in (-1, 1)]
    for n_, s in enumerate((-1, 1)):
        l, t, side, nrm = fr0[n_]
        npair = 62
        for row in (-1, 1):
            for j in range(npair):
                u = .055 + .935 * (j + .5 + rng.normal(0, .12)) / npair
                i = min(int(u * 139), 138)
                Lb = .092 * (np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .62) * rng.uniform(.93, 1.05) + .006
                if rng.uniform() < .03:
                    Lb *= rng.uniform(.3, .7)                             # broken teeth
                Lb *= HS
                d0 = unit(side[i] * row + t[i] * .62 + nrm[i] * (.30 + rng.normal(0, .05)))
                d1 = unit(side[i] * row * .72 + t[i] * 1.0 + nrm[i] * (-.02 + rng.normal(0, .06)))
                v = np.linspace(0, 1, 12)[:, None]
                cb = l[i] + Lb * (d0 * (v - v * v * .5) + d1 * (v * v * .5)) * 1.05
                CP.append(cb)
                CR.append(np.linspace(.00105, .00035, 12))
                CI.append(i + 140 * n_)
                nh = int(Lb / HS / .092 * {"still": 90, "draft": 36, "move": 14}[q]) + 6
                w = np.sort(rng.uniform(.03, 1., nh * 2))
                f = w * 11
                k = np.minimum(f.astype(int), 10)
                r0 = cb[k] + (cb[k + 1] - cb[k]) * (f - k)[:, None]
                tb = unit(cb[k + 1] - cb[k])
                sg = np.where(rng.uniform(0, 1, len(w)) < .5, -1., 1.)[:, None]
                dh = unit(t[i] * sg * 1.0 + tb * .75 + nrm[i] * rng.normal(0, .22, (len(w), 1)))
                lh = rng.uniform(.0045, .0075, (len(w), 1)) * (1 - .4 * w[:, None]) * HS
                HP.append(np.stack([r0, r0 + dh * lh * .5, r0 + dh * lh + tb * lh * .15], 1))
                HI.append(np.full(len(w), i + 140 * n_))

    def carry(t):
        f = [feeler(sd, t) for sd in (-1, 1)]
        R = np.vstack([x[0] for x in f])
        return R, np.stack([np.vstack([x[2] for x in f]), np.vstack([x[1] for x in f]), np.vstack([x[3] for x in f])], -1), np.zeros_like(R)
    R, A, _ = carry(WORK)
    CP, HP = np.array(CP), np.concatenate(HP)
    o = hair("feeler combs", CP, np.array(CR), mats["feather"])
    riders(o, CP, R, A, np.array(CI), carry)
    o = hair("feeler hair", HP, np.array([.00011, .00010, .00004]) * {"still": 1, "draft": 1.8, "move": 3.}[q], mats["feather"])
    riders(o, HP, R, A, np.concatenate(HI), carry)


# ------------------------------------------------------------ the body as a whole
class Warp:
    """the body turns on the stool (yaw) and leans above it: sideways (lean) and to the front (fwd), metres per metre of height. jit: how much it trembles, metres"""
    def __init__(self, yaw, lean, fwd=0., jit=(0, 0, 0)):
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        self.Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
        self.lean, self.fwd, self.jit = lean, fwd, np.asarray(jit, float)

    def __call__(self, P):
        P = (np.asarray(P, float) - PIV) @ self.Rz.T + PIV
        h = np.clip(P[..., 2] - .52, -.1, 1.2)
        P[..., 0] += self.lean * h
        P[..., 1] += self.fwd * h
        return P + self.jit

    def back(self, P):
        P = np.array(P, float) - self.jit
        h = np.clip(P[..., 2] - .52, -.1, 1.2)
        P[..., 0] -= self.lean * h
        P[..., 1] -= self.fwd * h
        return (P - PIV) @ self.Rz + PIV

    def lin(self, inside=True):
        S = np.eye(3)
        if inside:
            S[0, 2], S[1, 2] = self.lean, self.fwd
        return S @ self.Rz

    def hang(self, R, M):
        """tufts: roots R (m,3), frames M (m,3,3) -> the same in the room"""
        k = (R[:, 2] > .42) & (R[:, 2] < 1.72)
        o = np.where(k[:, None, None], self.lin() @ M, self.lin(False) @ M)
        return self(R), o


@functools.lru_cache(400)
def warp(t):
    if t == WORK:
        return Warp(4., .165)
    if t == STRETCH:
        return Warp(-12.5, -.085)
    s, tr = mo.shiver(t), mo.tremble(t)
    w = 6.2832 * mo.BEAT * t
    jit = s * np.array([.0005 * np.sin(w + .4), .0009 * np.cos(w), .0011 * np.sin(w)]) + tr * .0006 * mo.free(t) * np.array([np.sin(69 * t), np.sin(58 * t + 1), np.sin(75 * t + 2)])
    sway = np.array([.0035 * mo.wander(t, 11, .27), .0028 * mo.wander(t, 12, .31)]) * mo.free(t)                                        # it is alive: small shifts of weight
    return Warp(float(mo.BODY["yaw"](t)) + .5 * mo.wander(t, 13, .2) * mo.free(t), float(mo.BODY["lean"](t)) + sway[0], float(mo.BODY["fwd"](t)) + sway[1], jit)


HEAD0 = Warp(4., .165).back(np.array([.120, -.300, 1.165]))                # where the head has to be at work, seen from the film camera
HEAD1 = np.array([X0 - .005, -.560, 1.372])
_TA = ([(-.735, .845), (-.700, .885), (-.620, .955), (-.530, 1.030), (-.450, 1.095), (-.395, 1.135), (-.370, 1.150)],
       [(-.735, .905), (-.735, .955), (-.728, 1.050), (-.705, 1.150), (-.665, 1.240), (-.630, 1.300), (-.610, 1.325)])
_AA = ([(-.690, .895), (-.755, .800), (-.835, .705), (-.935, .610), (-1.030, .490), (-1.085, .350), (-1.095, .225), (-1.085, .155)],
       [(-.735, .975), (-.745, .850), (-.790, .735), (-.880, .635), (-.965, .505), (-1.010, .360), (-1.020, .235), (-1.010, .165)])


@functools.lru_cache(60)
def state(t):
    """everything that depends on the second, without geometry"""
    if isinstance(t, str):
        k = {WORK: 0., STRETCH: 1.}[t]
        sth, sab, br = np.full(7, k), np.full(8, k), .5
        p = dict(op={(w, s): k for w in "FH" for s in (1, -1)}, lift={(w, s): mo.roof(w, k) for w in "FH" for s in (1, -1)}, swing={(w, s): 0. for w in "FH" for s in (1, -1)}, shiver=0.)
    else:
        # the hips go first, chest and neck follow, the end of the hind body last
        sth = np.array([float(mo.st(t, .06 * i / 6 * mo.free(t))) for i in range(7)])
        sab = np.array([float(mo.st(t, .11 * i / 7 * mo.free(t))) for i in range(8)])
        br = .5 + (float(mo.breath(t)) - .5) * mo.free(t)
        p = dict(op={(w, s): mo.op(w, s, t) for w in "FH" for s in (1, -1)}, lift={(w, s): mo.lift(w, s, t) for w in "FH" for s in (1, -1)}, swing={(w, s): float(_swing(w, s)(t)) for w in "FH" for s in (1, -1)}, shiver=float(mo.shiver(t)))
    A = lambda ab, k: np.column_stack([np.full(len(k), X0), np.array(ab[0]) * (1 - k[:, None]) + np.array(ab[1]) * k[:, None]])
    fat = 1 + .010 * (br - .5)
    thorax = Loft(A(_TA, sth), np.array([.105, .146, .180, .186, .164, .112, .055]) * fat, np.array([.095, .128, .154, .158, .138, .095, .050]) * fat)
    P = A(_AA, sab)
    P = P[0] + (P - P[0]) * (1 + .010 * (br - .5))                             # breathing pushes the rings of the hind body apart
    fat = 1 + .020 * (br - .5) * np.array([.2, .7, 1, 1, .9, .6, .3, 0])
    abd = Loft(P, np.array([.105, .150, .168, .166, .150, .118, .072, .022]) * fat, np.array([.105, .146, .162, .160, .146, .114, .070, .022]) * fat, n=160,
               bulge=lambda s, ph: 1 + .050 * np.abs(np.sin(np.clip((s - .04) / .96, 0, 1) * np.pi * 8)) ** .7 - .03)

    def th(x, s, r):
        """point on the thorax: sideways x, s along from the waist to the neck, r = part of the radius towards the back"""
        P, _, _ = thorax.at(np.array([s]), np.array([0.]))
        C, _, _ = thorax.at(np.array([s]), np.array([np.pi]))
        m = (P[0] + C[0]) / 2
        return m + (P[0] - m) * r + np.array([x, 0, 0])
    return dict(W=warp(t), thorax=thorax, abd=abd, th=th, wings=wings(t, p, th), p=p)


LATE = .022                                                        # seconds the tips of the fur are behind the skin


def on_body(part, s, ph, flip=1.):
    """carrier for hair rooted at (s, ph) on the chest or the hind body"""
    def at(b):
        R, N, T = b[part].frame(s, ph)
        return R, N, T * flip

    def carry(t):
        b = state(t)
        R, N, T = at(b)
        r, M = b["W"].hang(R, axes(N, T))
        b0 = state(t - LATE)
        d = b0["W"](b0[part].at(s, ph)[0]) - r
        n = np.linalg.norm(d, axis=1, keepdims=True)
        return r, M, d * .012 / (n + .012)                          # never more than the hair allows
    return at, carry


MANY = {"still": 1., "draft": .38, "move": .11}


def build(sc, t, q="draft"):
    THIN[:] = (.6, 1.42, 5) if q == "show" else (1., 1., 99)
    q = "still" if q == "show" else q
    rng = np.random.default_rng(11)
    ref, ref2 = state(WORK), state(STRETCH)
    mats = dict(fur=m_fur(), skin=m_skin(), shell=m_shell(), joint=m_joint(), feather=m_feather(), eye=m_eye())
    kk = MANY[q]
    rw = {"still": .00019, "draft": .00045, "move": .00080}[q]
    tm = move.NOW[0]
    for part, nm, nu in (("thorax", "thorax skin", 60), ("abd", "abdomen skin", 120)):
        s_, p_ = (x.ravel() for x in np.meshgrid(np.linspace(0, 1, nu), np.linspace(-np.pi, np.pi, 40, endpoint=False), indexing="ij"))
        f = functools.partial(lambda part, s_, p_, t: state(t)["W"](state(t)[part].at(s_, p_)[0]), part, s_, p_)
        move.pts(mesh(nm, f(tm), grid(nu, 40, close_v=True), mats["skin"]), f)
    # ---- thorax: thick collar, pale at the neck, two dark stripes down the back, pale shoulder tufts
    s, ph = ref["thorax"].area_roots(int(24000 * kk), rng)
    at, carry = on_body("thorax", s, ph, -1.)                       # the coat lies towards the abdomen
    R, N, T = at(ref)
    n = noise(R, 16, 1)
    ns = hsh(np.arange(len(s)), 3.)
    back = np.cos(ph)
    collar = smooth(s + .05 * (ns - .5), .66, .80)
    waist = smooth(s, .22, .05)
    stripe = np.exp(-((np.abs(ph) - .42) / .16) ** 2) * smooth(s, .10, .25) * (1 - collar)
    should = np.exp(-((np.abs(ph) - 1.05) / .34) ** 2) * np.exp(-((s - .50) / .20) ** 2)
    base = mix3(DEEP * 1.1, RUST * .75, smooth(ns, .2, .9))
    tip = mix3(RUST * 1.25, TAN, .22 + .25 * (ns - .5))
    tip = mix3(tip, DEEP * 1.5, stripe * .20)
    tip = mix3(tip, CREAM * .9, should * .8)
    base = mix3(base, TAN * .7, collar)
    tip = mix3(tip, CREAM * 1.05, collar)
    edge = np.exp(-((s - .665) / .022) ** 2)
    tip = mix3(tip, DEEP * 1.3, edge * .6)
    tip = mix3(tip, ROSE, waist * .7)
    tip = mix3(tip, TAN, smooth(-back, .2, .9) * .7)
    L = (.036 + .012 * collar + .008 * should + .004 * n) * (1 - .25 * smooth(-back, .3, 1)) * (.75 + .25 * smooth(s, .0, .15))
    fur("thorax coat", R, N, T, L, base, tip, 24, .0040, rw, mats["fur"], rng, carry, 7, .42, .50, .10, .11, late=1.)
    R2 = R[::2] + rng.normal(0, .004, R[::2].shape)
    fur("thorax down", R2, N[::2], T[::2], .024, base[::2] * .8, base[::2] * 1.3, 14, .006, rw * .8, mats["fur"], rng, on_body("thorax", s[::2], ph[::2], -1.)[1], 5, .2, .8, .0, .3, late=.5, home=R[::2])
    # ---- abdomen: eight rings of fur, each overlaps the next, dark with a pale hem, white tufts with a dark dot at the sides
    s, ph = ref2["abd"].area_roots(int(26000 * kk), rng)
    at, carry = on_body("abd", s, ph)
    R, N, T = at(ref2)
    ring = np.clip((s - .04) / .96, 0, .9999) * 8
    f = ring - np.floor(ring)
    ns = hsh(np.arange(len(s)), 5.)
    hem = smooth(f + .10 * (ns - .5), .52, .66)
    sidep = np.exp(-((np.abs(ph) - 1.45) / .30) ** 2)
    base = mix3(DEEP, RUST * .8, smooth(ns, .1, .9) * .8)
    tip = mix3(RUST * np.array([.80, .72, .62]), TAN, .06 * ns)
    tip = mix3(tip, DEEP * 1.1, np.exp(-((f - .06) / .20) ** 2) * .9)
    tip = mix3(tip, CREAM * 1.0, hem * 1.0)
    base = mix3(base, TAN * .6, hem * .8)
    tip = mix3(tip, CREAM, sidep * .30 * (1 - np.exp(-((f - .4) / .12) ** 2)))
    tip = mix3(tip, DEEP, sidep * np.exp(-((f - .40) / .13) ** 2) * .85)
    tip = mix3(tip, ROSE, smooth(-np.cos(ph), .1, .8) * .6)
    L = (.024 + .008 * hem) * (1 + .25 * noise(R, 18, 2)) * np.interp(s, [0, .1, .85, 1], [1.2, 1, 1, 1.35])
    fur("abdomen coat", R, N, T, L, base, tip, 20, .0040, rw * .92, mats["fur"], rng, carry, 6, .25, .26, .08, .07, late=.8)
    # ---- wings
    for i in range(4):
        g = ref["wings"][i]
        wing_mesh(i, q, (m_wing(g.w, g.s), m_wing(g.w, g.s, True)))
        wing_hair(i, mats["fur"], rng, q)
    thin, THIN[:] = THIN[:], (1., 1., 99)                    # the head keeps every hair of the still: it is seen from close by, a stray hair over the eye looks like a scratch
    head(mats, rng, q)
    THIN[:] = thin
    for k in ("fl", "fr", "ml", "mr", "hl", "hr"):
        leg(k, mats, rng, q)
    print("MOTH strands", HAIRS[0], "pose st %.3f open %.3f lid %.3f" % (mo.st(t), mo.op("F", 1, t), mo.lid(t)), flush=True)
