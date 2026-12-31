"""The moth. build(sc, t, q) puts it into the scene as it is at second t of the film.
st = how far the body has risen from its hunch (0..1), op = how far the wings are open (0..1), both from pose(t). Everything is computed from these two and the feet,
with fixed random numbers, so the same strand is the same strand at every second."""
import bpy
import numpy as np

from signs import moth_wingdef as WD
from signs.moth_kit import *

X0 = .02                                  # middle plane of the moth. At work it leans to the right of its laptop, when it stretches to the left (LEAN)
PIV = np.array([X0, -.66, 0.])


def ease(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return float(x * x * x * (x * (6 * x - 15) + 10))


def pose(t):
    st = ease(t, 12.85, 13.90) * (1 - .9 * ease(t, 14.95, 16.1))
    op = ease(t, 13.00, 14.00) * (1 - ease(t, 14.90, 15.90))
    return dict(st=st, op=op, lid=ease(t, 12.45, 12.75), t=t)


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

    def skin(self, name, mat, W, nu=60, nv=40):
        s, ph = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-np.pi, np.pi, nv, endpoint=False), indexing="ij")
        P = self.at(s.ravel(), ph.ravel())[0]
        return mesh(name, W(P), grid(nu, nv, close_v=True), mat)


HAIRS = [0]


def fur(name, R, N, T, L, base, tip, kids, spread, rad, mat, rng, W=lambda p: p, k=6, clump=.65, lift=.55, sag=.12, wild=.18, parent=None, sink=.004):
    """tufts: every root R grows `kids` hairs that lean together. N out of the skin, T the way the coat lies, L length, base/tip colours"""
    n = len(R)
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
    P = np.empty((m, k, 3), "f4")
    for i, u in enumerate(np.linspace(0, 1, k)):
        P[:, i] = root - O * (cl * u ** 1.2) + ln * (D1 * (2 * u * (1 - u) * .5) + D2 * u * u)
    r = np.asarray(rad) * np.interp(np.linspace(0, 1, k), [0, .25, .7, 1], [.8, 1, .72, .12])
    rr = r[None] * rng.uniform(.7, 1.25, (m, 1))
    vj = rng.uniform(.78, 1.22, (m, 1)) * np.repeat(rng.uniform(.82, 1.18, (n, 1)), kids, 0)
    B, Tp = np.broadcast_to(base, (n, 3))[rep] * vj, np.broadcast_to(tip, (n, 3))[rep] * vj
    HAIRS[0] += m
    return hair(name, W(P.reshape(-1, 3)).reshape(P.shape), rr, mat, dict(base=B, tip=Tp), parent)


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
    p = g.pos()
    c = g.mix(g.noise(p, 60, 4), (.055, .024, .012), (.17, .075, .032))
    return g.out(g.bsdf(Base_Color=c, Roughness=g.rng(g.noise(p, 220, 3), .3, .7, .28, .5), Coat_Weight=.15, Normal=g.bump(g.noise(p, 900, 3), .0002, .6)))


def m_feather():
    g = G("moth feather")
    i = g.n("HairInfo", out=None).outputs["Intercept"]
    c = g.mix(i, (.20, .085, .035), (.50, .29, .14))
    return g.out(g.n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=c, Roughness=.35, Radial_Roughness=.5))


def m_eye():
    """black compound eye: thousands of small lenses, each with its own small mirror image, under a thin wet layer"""
    g = G("moth eye")
    v = g.n("TexVoronoi", dict(feature="F1", voronoi_dimensions="3D"), out=None, Vector=g.attr("hexp", 1), Scale=1., Randomness=.55)
    d = v.outputs["Distance"]
    h = g.m_("SUBTRACT", 1., g.mul(d, d))
    seam = g.rng(d, .42, .62)
    f = g.n("LayerWeight", out=1, Blend=.35)
    deep = g.mix(f, (.0034, .0017, .0012), (.0008, .0007, .0007))
    deep = g.mix(g.mul(seam, .8), deep, (.011, .0066, .0042))
    s = g.bsdf(Base_Color=deep, Roughness=.34, Specular_IOR_Level=.07, Normal=g.bump(h, .00020, 1.), Coat_Weight=1., Coat_Roughness=.028, Coat_IOR=1.95,
               Coat_Normal=g.bump(h, .000030, 1.))
    return g.out(s)


# ------------------------------------------------------------ wings
def wing_shape(w, x, y, op, side):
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


class Wing:
    """right (+1) or left (-1) wing: from the flat plane into the room"""
    def __init__(self, w, side, root, U, V, bend, cup, op):
        self.w, self.s, self.root = w, side, np.asarray(root, float)
        self.U = unit(np.asarray(U, float))
        V = np.asarray(V, float)
        self.V = unit(V - self.U * np.dot(V, self.U))
        self.N = np.cross(self.U, self.V)                      # points to the back side for the right wing
        if side < 0:
            self.N = -self.N
        self.bend, self.cup, self.op = bend, cup, op

    def put(self, x, y, z=None, off=0.):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if z is None:
            z = wing_shape(self.w, x, y, self.op, self.s)
        x, y = x * WD.SCALE[self.w], y * WD.SCALE[self.w]
        # bend along the wing: an arc of growing curvature
        k = self.bend
        xx = np.maximum(x, 0)
        h = -k * xx ** 2 / 2
        xs = x - (k * k) * xx ** 3 / 6
        c = self.cup * (np.abs(y) ** 2)
        q = z + off + h - c
        return self.root + xs[:, None] * self.U + y[:, None] * self.V + q[:, None] * self.N


def slerp_frame(A, B, k):
    """turns frame A (U,V,N rows) into B by one rotation about a fixed axis"""
    Rm = B.T @ A
    ang = np.arccos(np.clip((np.trace(Rm) - 1) / 2, -1, 1))
    ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]])
    return A @ rot(ax, np.degrees(ang) * k).T


def frame3(U, V):
    U = unit(np.asarray(U, float))
    V = np.asarray(V, float)
    V = unit(V - U * np.dot(U, V))
    return np.stack([U, V, np.cross(U, V)])


def wings(p, th):
    """the four wings for a pose. th: function (forward/back/up offsets) giving points on the thorax"""
    op, st = p["op"], p["st"]
    out = []
    for s in (1, -1):
        for w in ("H", "F"):
            e1, e2 = {("F", 1): (21.3, .04), ("F", -1): (24.6, -.05), ("H", 1): (-5.8, .05), ("H", -1): (-2.2, .0)}[(w, s)]
            if w == "F":
                fold = frame3((.43 * s, -.62, -.66), (.80 * s, .36, .18))
                opn = frame3((np.cos(np.radians(e1)) * s, -.06 + e2, np.sin(np.radians(e1))), (-np.sin(np.radians(e1)) * s, .04 + e2, np.cos(np.radians(e1))))
                root = th(.095 * s, .50, .74 + .06 * op)
                bend, cup = -.20 * (1 - op) + .11 * op, .10 * (1 - op) + .05 * op
            else:
                fold = frame3((.27 * s, -.64, -.70), (.85 * s, .30, .05))
                opn = frame3((np.cos(np.radians(e1)) * s, .02 + e2, np.sin(np.radians(e1))), (-np.sin(np.radians(e1)) * s, .02 + e2, np.cos(np.radians(e1))))
                root = th(.080 * s, .30 + .06 * op, .70 + .04 * op)
                bend, cup = -.20 * (1 - op) + .08 * op, .06
            f = slerp_frame(fold, opn, op)
            g = Wing(w, s, root, f[0], f[1], bend, cup, op)
            # in the fold the hindwings lie under the forewings, open they lie behind them as well
            g.root = g.root + (np.array([0, 0, 0.]) if w == "F" else g.N * (-.014))
            if s < 0 and w == "F":
                g.root = g.root + g.N * .012 * (1 - op)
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
    s = g.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.32, Sheen_Weight=.18, Sheen_Roughness=.45, Sheen_Tint=(1, .9, .78, 1), Normal=b)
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


def wing_mesh(g, W, q, mats):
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
    mesh(nm, W(g.put(x, y)), F, mats[0], uv)
    # veins as real tubes, half sunk into the skin
    bag = Bag()
    for k, v in WD.veins(w, .010).items():
        n = len(v)
        r = np.hypot(v[:, 0], v[:, 1])
        rad = np.interp(r, [0, .3, 1., 1.7], [.0070, .0044, .0024, .0012]) * (.6 if k in ("x", "A2") else 1) * (1 if w == "F" else .75)
        if w == "H":                                                  # the eye stays clean
            (ex, ey), R = WD.EYE["H"]
            rad = rad * (.02 + .98 * smooth(np.hypot(v[:, 0] - ex, v[:, 1] - ey), .85 * R, 1.2 * R))
        z = wing_shape(w, v[:, 0], v[:, 1], g.op, s)
        p = g.put(v[:, 0], v[:, 1], z - rad * .66)
        a = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        t, sd, up = frames(p)
        V = p[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * sd[:, None] + np.sin(a)[None, :, None] * up[:, None])
        q2 = np.stack([(v[:, 0] - x0) / (x1 - x0), (v[:, 1] - y0) / (y1 - y0)], 1)
        bag.add(V.reshape(-1, 3), grid(n, 8, close_v=True), 0., np.repeat(q2, 8, 0))
    o = bag.done(nm + " veins", mats[1])
    o.data.vertices.foreach_set("co", W(np.vstack(bag.V)).astype("f4").ravel())


def wing_hair(g, W, mat, rng, q):
    """fringe along the outer edge and long silky hair at the root and along the inner edge"""
    w, s = g.w, g.s
    x0, x1, y0, y1 = WD.BOX[w]
    A = wear_map(w, s)
    def al(p):
        return A[np.clip(((p[:, 1] - y0) / (y1 - y0) * (A.shape[0] - 1)).astype(int), 0, A.shape[0] - 1), np.clip(((p[:, 0] - x0) / (x1 - x0) * (A.shape[1] - 1)).astype(int), 0, A.shape[1] - 1)]
    k = 1. if q == "still" else .4
    o = WD.outline(w)
    n = int(26000 * k)
    f = rng.uniform(0, len(o) - 1, n)
    i = f.astype(int)
    p = o[i] + (o[(i + 1) % len(o)] - o[i]) * (f - i)[:, None]
    tan = unit(np.roll(o, -2, 0)[i] - np.roll(o, 2, 0)[i])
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
    hair(f"wing fringe {w}{s}", W(P.reshape(-1, 3)).reshape(P.shape), np.array([.00030, .00026, .00008]), mat, dict(base=c * .7, tip=c))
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
    R = g.put(x, y)
    e = .004
    du, dv = g.put(x + e, y) - R, g.put(x, y + e) - R
    N = unit(np.cross(du, dv)) * s
    dirn = np.stack([x, y], 1) / r[:, None]
    T = unit(du * dirn[:, :1] + dv * dirn[:, 1:])
    L = np.interp(r, [0, .12, .26, .60], [.050, .036, .011, .006])
    m = np.clip(r / .45 + rng.normal(0, .15, len(r)), 0, 1)
    im = bpy.data.images.load(f"{CACHE}/wing_{w}_small.png", check_existing=True)
    im.colorspace_settings.name = "Non-Color"
    if (w, "c") not in _wear:
        a_ = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a_)
        _wear[(w, "c")] = a_.reshape(im.size[1], im.size[0], 4)[..., :3] ** 2.2
    CM = _wear[(w, "c")]
    pc = CM[np.clip(((y - y0) / (y1 - y0) * (CM.shape[0] - 1)).astype(int), 0, CM.shape[0] - 1), np.clip(((x - x0) / (x1 - x0) * (CM.shape[1] - 1)).astype(int), 0, CM.shape[1] - 1)]
    pc = mix3(RUST * .85, pc * 1.15, np.clip((r - .06) / .12, 0, 1))
    fur(f"wing coat {w}{s}", R, N, T, L, pc * .55, pc, 16, .0050, .00018 if q == "still" else .00034, mat, rng, W, 6, .35, .08, .04, .07, sink=.001)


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


def leg(name, hip, foot, toe, l1, l2, pole, W, mats, rng, q, thick=1., grip=0., spread=.0):
    """hip on the thorax, foot = where the tibia ends, toe = tip of the claws. All in the moth's own frame"""
    hip, foot, toe, pole = (np.asarray(x, float) for x in (hip, foot, toe, pole))
    knee, foot2 = ik(hip, foot, l1, l2, pole)
    toe = toe + (foot2 - foot)
    foot = foot2
    cur = lambda pts, n: resample(catmull(np.array(pts), 10), n)
    # femur is a little bowed, tibia straight, tarsus: five short links in an arc
    mid = (hip + knee) / 2 + unit(pole) * .012
    fem = cur([hip, mid, knee], 16)
    tib = cur([knee, (knee + foot) / 2 - unit(pole) * .006, foot], 16)
    up = np.array([0, 0, 1.])
    tm = foot * .5 + toe * .5 + up * (.018 + grip)
    tar = cur([foot, tm, toe], 26)
    b = Bag()
    b.tube(fem, np.interp(np.linspace(0, 1, 16), [0, .15, .6, 1], [.0105, .0120, .0098, .0072]) * thick, 12)
    b.tube(tib, np.interp(np.linspace(0, 1, 16), [0, .08, .3, 1], [.0068, .0082, .0064, .0048]) * thick, 12)
    s = np.linspace(0, 1, 26)
    link = .0043 + .0021 * np.abs(np.sin(s * np.pi * 5)) ** .6 - .0022 * s
    b.tube(tar, link * thick, 12)
    b.add(*ball(knee, .0100 * thick))
    b.add(*ball(foot, .0070 * thick))
    for k in (-1, 1):                                             # two spurs at the end of the tibia
        a0 = tib[-3]
        b.tube(cur([a0, a0 + unit(foot - knee) * .014 + unit(np.cross(foot - knee, pole)) * k * .009, a0 + unit(foot - knee) * .030 + unit(np.cross(foot - knee, pole)) * k * .013], 8), np.linspace(.0024, .0004, 8) * thick, 8)
    t = unit(toe - tar[-4])
    sd = unit(np.cross(t, up))
    for k in (-1, 1):
        c = [toe - t * .004, toe + t * .007 + sd * k * .006 + up * .003, toe + t * .013 + sd * k * .009 - up * .004, toe + t * .012 + sd * k * .0085 - up * .009]
        b.tube(cur(c, 9), np.linspace(.0026, .0004, 9) * thick, 8)
    o = b.done(name, mats["shell"])
    o.data.vertices.foreach_set("co", W(np.vstack(b.V)).astype("f4").ravel())
    # coat
    kk = 1. if q == "still" else .4
    for nm, line, r0, L, dens, c0, c1, lift in (("femur", fem, .0104, .0095, 3000, DEEP, RUST * 1.1, .14), ("tibia", tib, .0064, .0068, 2300, DEEP, RUST * 1.2, .14), ("tarsus", tar, .0045, .0042, 1500, BROWN, TAN * .8, .16)):
        T, S, U = frames(line)
        n = int(dens * kk)
        f = rng.uniform(0, 1, n) * (len(line) - 1.001)
        i = f.astype(int)
        u = (f - i)[:, None]
        a = rng.uniform(0, 6.2832, n)
        nn = np.cos(a)[:, None] * S[i] + np.sin(a)[:, None] * U[i]
        rad = r0 * thick * (1.05 if nm == "femur" else 1.)
        R = line[i] * (1 - u) + line[i + 1] * u + nn * rad
        ln = L * (1 + .35 * noise(R, 30, 9)) * thick
        band = smooth(np.sin(f / (len(line) - 1) * 6.2832 * (1.5 if nm == "tibia" else 2.5 if nm == "tarsus" else .5) + 1), .3, .7)
        cb = mix3(c0, c0 * .7, band)
        ct = mix3(c1, CREAM * .8 if nm != "femur" else ROSE, band * .8)
        fur(f"{name} {nm}", R, nn, T[i], ln, cb, ct, 9 if nm != "tarsus" else 6, .0020 if nm != "tarsus" else .0012, (.00020 if q == "still" else .00034) * (1 if nm != "tarsus" else .7),
            mats["fur"], rng, W, 5, .4, lift, .04, .10, sink=.001)
    return knee, foot, toe


def ball(c, r, nu=14, nv=20, sc=(1, 1, 1), R=None):
    a, b = np.meshgrid(np.linspace(0, np.pi, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")
    V = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3) * r * np.asarray(sc)
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(c), grid(nu, nv, close_v=True)


# ------------------------------------------------------------ head
def head(c, fwd, W, mats, rng, q, ant):
    """c middle of the head, fwd where the face looks. ant: for each side a list of points of the feeler in the head's frame"""
    f = unit(np.asarray(fwd, float))
    x = unit(np.cross(f, (0, 0, 1)))
    u = np.cross(x, f)
    M = np.stack([x, f, u], 1)                       # columns: right, forward, up
    HS = 1.12                                       # size of the head
    H = lambda P: W(np.asarray(P, float) @ M.T * HS + c)
    b = Bag()
    b.add(*ball((0, 0, 0), 1, 24, 32, (.060, .058, .058)))
    o = b.done("head skin", mats["skin"])
    o.data.vertices.foreach_set("co", H(np.vstack(b.V)).astype("f4").ravel())
    # eyes
    for s in (-1, 1):
        ec, er = np.array([.044 * s, .019, -.004]), np.array([.0455, .0565, .0605])
        n = 96 if q == "still" else 48
        V, F = ball((0, 0, 0), 1, n, n * 2)
        z = V[:, 2]
        th = np.arctan2(V[:, 1], V[:, 0])
        hx = V * 33.                                  # lenses of about 1 mm
        E = V * er
        ob = mesh(f"eye {'R' if s > 0 else 'L'}", H(E + ec), F, mats["eye"], None, {"hexp": hx})
    # coat of the head: every root on the ellipsoid that is not on an eye
    kk = 1. if q == "still" else .4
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
    fur("head coat", R, N, T, L, bc, tc, 14, .0026, .00019 if q == "still" else .00034, mats["fur"], rng, H, 6, .6, .55, .05, .2, sink=.002)
    # a ring of short pale bristles around each eye
    for s in (-1, 1):
        a = rng.uniform(0, 6.2832, int(1500 * kk))
        ec, er = np.array([.044 * s, .019, -.004]), np.array([.0455, .0565, .0605])
        P = np.stack([np.full_like(a, -.30 * s) + rng.normal(0, .05, len(a)), np.cos(a) * .955, np.sin(a) * .955], 1)
        R = P * er * 1.02 + ec
        N = unit(np.stack([np.full_like(a, .35 * s), np.cos(a), np.sin(a)], 1))
        T = unit(np.stack([np.full_like(a, 1. * s), np.cos(a) * .2, np.sin(a) * .2], 1))
        T = unit(T - N * (T * N).sum(1, keepdims=True))
        fur(f"eye rim {s}", R, N, T, .011, TAN * .6, CREAM, 7, .0016, .00016 if q == "still" else .0003, mats["fur"], rng, H, 5, .4, .8, .0, .16, sink=.003)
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
        fur(f"palp {s}", l[i] + nn * .008, nn, t[i], .017, DEEP, TAN, 9, .0018, .00018 if q == "still" else .0003, mats["fur"], rng, H, 5, .5, .4, .05, .15, sink=.001)
    a = np.linspace(0, 6.2832 * 2.4, 90)
    r = .015 * (1 - a / a.max() * .75)
    b.tube(np.stack([np.zeros_like(a), .060 + r * np.cos(a), -.052 + r * np.sin(a)], 1), np.linspace(.0030, .0014, 90), 8)
    o = b.done("mouth", mats["shell"])
    o.data.vertices.foreach_set("co", H(np.vstack(b.V)).astype("f4").ravel())
    # feelers: shaft, two rows of combs, every tooth with two rows of fine hair
    b = Bag()
    CP, CR, HP, HR = [], [], [], []
    for s, pts in zip((-1, 1), ant):
        l = resample(catmull(np.array(pts), 16), 140)
        t, sd, up = frames(l)
        side = unit(np.cross(t, np.array([.25 * s, -.75, .55])))        # the flat of the feather
        nrm = np.cross(side, t)
        b.tube(l, np.interp(np.linspace(0, 1, 140), [0, .04, .2, 1], [.0058, .0050, .0036, .0012]), 10)
        npair = 62
        for row in (-1, 1):
            for j in range(npair):
                u = .055 + .935 * (j + .5 + rng.normal(0, .12)) / npair
                i = min(int(u * 139), 138)
                Lb = .092 * (np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .62) * rng.uniform(.93, 1.05) + .006
                if rng.uniform() < .03:
                    Lb *= rng.uniform(.3, .7)                             # broken teeth
                d0 = unit(side[i] * row + t[i] * .62 + nrm[i] * (.30 + rng.normal(0, .05)))
                d1 = unit(side[i] * row * .72 + t[i] * 1.0 + nrm[i] * (-.02 + rng.normal(0, .06)))
                v = np.linspace(0, 1, 12)[:, None]
                cb = l[i] + Lb * (d0 * (v - v * v * .5) + d1 * (v * v * .5)) * 1.05
                CP.append(cb)
                CR.append(np.linspace(.00105, .00035, 12))
                nh = int(Lb / .092 * (90 if q == "still" else 36)) + 6
                w = np.sort(rng.uniform(.03, 1., nh * 2))
                f = w * 11
                k = np.minimum(f.astype(int), 10)
                r0 = cb[k] + (cb[k + 1] - cb[k]) * (f - k)[:, None]
                tb = unit(cb[k + 1] - cb[k])
                sg = np.where(rng.uniform(0, 1, len(w)) < .5, -1., 1.)[:, None]
                dh = unit(t[i] * sg * 1.0 + tb * .75 + nrm[i] * rng.normal(0, .22, (len(w), 1)))
                lh = rng.uniform(.0045, .0075, (len(w), 1)) * (1 - .4 * w[:, None])
                HP.append(np.stack([r0, r0 + dh * lh * .5, r0 + dh * lh + tb * lh * .15], 1))
    o = b.done("feeler shafts", mats["shell"])
    o.data.vertices.foreach_set("co", H(np.vstack(b.V)).astype("f4").ravel())
    CP = np.array(CP)
    hair("feeler combs", H(CP.reshape(-1, 3)).reshape(CP.shape), np.array(CR), mats["feather"])
    HP = np.concatenate(HP)
    hair("feeler hair", H(HP.reshape(-1, 3)).reshape(HP.shape), np.array([.00011, .00010, .00004]) * (1 if q == "still" else 1.8), mats["feather"])
    return M


# ------------------------------------------------------------ all of it
def parts(p):
    """everything that depends on the pose, without geometry: used for building and for checks"""
    st, op = p["st"], p["op"]
    yaw = np.radians(4 * (1 - st) - 12.5 * st)
    cy, sy = np.cos(yaw), np.sin(yaw)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.]])
    lean = .165 * (1 - st) - .085 * st                              # sideways, per metre above the stool

    def W(P):
        P = (np.asarray(P, float) - PIV) @ Rz.T + PIV
        P[..., 0] += lean * np.clip(P[..., 2] - .52, -.1, 1.2)
        return P

    def Wi(P):
        P = np.array(P, float)
        P[..., 0] -= lean * np.clip(P[..., 2] - .52, -.1, 1.2)
        return (P - PIV) @ Rz + PIV
    A = lambda a, b: np.column_stack([np.full(len(a), X0), lerp(a, b, st)])
    thorax = Loft(A([(-.735, .845), (-.700, .885), (-.620, .955), (-.530, 1.030), (-.450, 1.095), (-.395, 1.135), (-.370, 1.150)],
                    [(-.735, .905), (-.735, .955), (-.728, 1.050), (-.705, 1.150), (-.665, 1.240), (-.630, 1.300), (-.610, 1.325)]),
                  [.105, .146, .180, .186, .164, .112, .055], [.095, .128, .154, .158, .138, .095, .050])
    abd = Loft(A([(-.690, .895), (-.755, .800), (-.835, .705), (-.935, .610), (-1.030, .490), (-1.085, .350), (-1.095, .225), (-1.085, .155)],
                 [(-.735, .975), (-.745, .850), (-.790, .735), (-.880, .635), (-.965, .505), (-1.010, .360), (-1.020, .235), (-1.010, .165)]),
               [.105, .150, .168, .166, .150, .118, .072, .022], [.105, .146, .162, .160, .146, .114, .070, .022], n=160,
               bulge=lambda s, ph: 1 + .050 * np.abs(np.sin(np.clip((s - .04) / .96, 0, 1) * np.pi * 8)) ** .7 - .03)

    def th(x, s, r):
        """point on the thorax: sideways x, s along from the waist to the neck, r = part of the radius towards the back"""
        P, _, _ = thorax.at(np.array([s]), np.array([0.]))
        C, _, _ = thorax.at(np.array([s]), np.array([np.pi]))
        m = (P[0] + C[0]) / 2
        return m + (P[0] - m) * r + np.array([x, 0, 0])
    return dict(st=st, op=op, W=W, Wi=Wi, thorax=thorax, abd=abd, th=th, wings=wings(p, th))


def build(sc, t, q="draft"):
    rng = np.random.default_rng(11)
    p = pose(t)
    B = parts(p)
    st, W, Wi = B["st"], B["W"], B["Wi"]
    mats = dict(fur=m_fur(), skin=m_skin(), shell=m_shell(), feather=m_feather(), eye=m_eye())
    kk = 1. if q == "still" else .35
    rw = .00019 if q == "still" else .00045
    th, ab = B["thorax"], B["abd"]
    th.skin("thorax skin", mats["skin"], W)
    ab.skin("abdomen skin", mats["skin"], W, 120)
    # ---- thorax: thick collar, pale at the neck, two dark stripes down the back, pale shoulder tufts
    s, ph = th.area_roots(int(24000 * kk), rng)
    R, N, T = th.frame(s, ph)
    T = -T                                                          # the coat lies towards the abdomen
    n = noise(R - np.array([0, B["st"] * 0, 0]), 16, 1)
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
    lift = .42 + .45 * collar
    fur("thorax coat", R, N, unit(T * (1 - .5 * collar[:, None]) + N * .0), L, base, tip, 24, .0040, rw, mats["fur"], rng, W, 7, .42, .50, .10, .11)
    fur("thorax down", R[::2] + rng.normal(0, .004, R[::2].shape), N[::2], T[::2], .024, base[::2] * .8, base[::2] * 1.3, 14, .006, rw * .8, mats["fur"], rng, W, 5, .2, .8, .0, .3)
    # ---- abdomen: eight rings of fur, each overlaps the next, dark with a pale hem, white tufts with a dark dot at the sides
    s, ph = ab.area_roots(int(26000 * kk), rng)
    R, N, T = ab.frame(s, ph)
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
    fur("abdomen coat", R, N, T, L, base, tip, 20, .0040, rw * .92, mats["fur"], rng, W, 6, .25, .26, .08, .07)
    # ---- wings
    for g in B["wings"]:
        wing_mesh(g, W, q, (m_wing(g.w, g.s), m_wing(g.w, g.s, True)))
        wing_hair(g, W, mats["fur"], rng, q)
    # ---- head
    c0 = Wi(np.array([.120, -.300, 1.165]))                          # where the head has to be at work, seen from the film camera
    c = lerp(c0, (X0 - .005, -.560, 1.372), st)
    fw = lerp((-.17, 1, -.36), (.05, 1, .22), st)
    # feelers in the frame of the head (right, forward, up)
    droop = 1 - st
    ant = []
    for sd in (-1, 1):
        a = np.array([(.020 * sd, .030, .046), (.050 * sd, .062, .092), (.120 * sd, .105, .150), (.215 * sd, .140, .188), (.300 * sd, .170, .190), (.370 * sd, .200, .160)])
        b_ = np.array([(.020 * sd, .030, .046), (.050 * sd, .050, .110), (.125 * sd, .060, .205), (.215 * sd, .055, .290), (.295 * sd, .040, .345), (.360 * sd, .020, .375)])
        ant.append(lerp(b_, a, droop))
    B["M"] = head(c, fw, W, mats, rng, q, ant)
    # ---- legs. hips move with the thorax, feet are given in the room
    def hip(x, s_, r):
        P = th.at(np.array([s_]), np.array([np.pi - .5 * np.sign(x)]))[0][0]
        P[0] = X0 + x
        return P
    L = {}
    rest = dict(
        fl=((-.092, -.175, .842), (-.078, -.098, .8235)), fr=((.052, -.165, .842), (.040, -.092, .8235)),
        ml=((-.228, -.190, .868), (-.268, -.118, .862)), mr=((.062, -.345, .846), (.022, -.268, .8175)))
    lift_ = dict(
        fl=((-.26, -.300, 1.18), (-.300, -.225, 1.215)), fr=((.28, -.30, 1.18), (.32, -.225, 1.215)),
        ml=((-.245, -.420, .87), (-.270, -.345, .806)), mr=((.265, -.420, .87), (.290, -.345, .806)))
    # the right front leg hooks over the upper edge of the lid, pulls it down and goes back
    away = ease(t, 12.31, 12.47)                                      # the two free hands leave the keys before the lid comes down
    hop = np.array([0, 0, .035 * np.sin(np.pi * away)])
    for k_, sx in (("fl", -.105), ("mr", .130)):
        rest[k_] = (lerp(np.array(rest[k_][0]), np.array([sx, -.415, .852]), away) + hop, lerp(np.array(rest[k_][1]), np.array([sx, -.353, .806]), away) + hop)
    up_ = np.array([0, 0, .0165 * p["lid"]])
    rest["fr"] = (np.array(rest["fr"][0]) + up_, np.array(rest["fr"][1]) + up_)
    reach = ease(t, 12.31, 12.46) * (1 - ease(t, 12.78, 13.05))
    if reach > 0:
        from common import post
        C, U, V, Nn, _ = post.frame("moth")
        a = np.radians(108 * p["lid"])
        H0 = C - V * .1475 - Nn * .004
        turn = lambda v: np.array([v[0], v[1] * np.cos(a) - v[2] * np.sin(a), v[1] * np.sin(a) + v[2] * np.cos(a)])
        edge = H0 + turn(C + U * .125 + V * .1475 - Nn * .012 - H0) + np.array([0, 0, .0185 * p["lid"]])
        ankle = edge + turn(V * .030 + Nn * .078) + np.array([.02, 0, .012])
        rest["fr"] = (lerp(rest["fr"][0], ankle, reach) + np.array([0, 0, .03 * np.sin(np.pi * reach)]), lerp(rest["fr"][1], edge, reach) + np.array([0, 0, .03 * np.sin(np.pi * reach)]))
    for k, h, l1, l2, pole, th_ in (("fl", (-.060, .82, 1), .190, .205, (-.62, -.10, .85), .86), ("fr", (.060, .82, 1), .190, .205, (.7, -.10, .85), .86),
                                     ("ml", (-.090, .56, 1), .265, .265, (-1.0, -.20, .55), .95), ("mr", (.090, .58, 1), .235, .235, (1.0, -.3, .35), .95)):
        foot, toe = lerp(rest[k][0], lift_[k][0], st), lerp(rest[k][1], lift_[k][1], st)
        L[k] = leg("leg " + k, hip(*h[:2], 1), Wi(foot), Wi(toe), l1, l2, pole, W, mats, rng, q, th_)
    for sd in (-1, 1):
        L["h%d" % sd] = leg("leg hind %d" % sd, hip(.085 * sd, .30, 1), Wi((X0 + .20 * sd, -.40, .065)), Wi((X0 + .235 * sd, -.285, .006)), .43, .46, (.55 * sd, .8, .5), W, mats, rng, q, 1.25)
    print("MOTH strands", HAIRS[0], "pose", {k: round(float(v), 3) for k, v in p.items()}, flush=True)
    return B
