"""Trees, bushes and grass for the valley: every branch grown, every leaf a small folded blade. numpy only."""
import numpy as np


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def perp(d):
    """Two directions at right angles to each row of d."""
    a = np.where(np.abs(d[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
    x = unit(np.cross(a, d))
    return x, np.cross(d, x)


class Mesh:
    def __init__(self):
        self.P, self.F, self.M, self.C, self.n = [], [], [], [], 0

    def add(self, P, F, mat, col):
        """P (n,3), F (m,3 or 4), col (n,) 0..1 shade per point."""
        F = np.asarray(F)
        if F.shape[1] == 3:
            F = np.concatenate([F, np.full((len(F), 1), -1)], 1)
        self.P.append(P); self.F.append(np.where(F < 0, -1, F + self.n)); self.M.append(np.full(len(F), mat)); self.C.append(np.broadcast_to(col, (len(P),)))
        self.n += len(P)

    def get(self):
        return np.concatenate(self.P).astype('f4'), np.concatenate(self.F), np.concatenate(self.M), np.concatenate(self.C).astype('f4')

    def tris(self):
        F = np.concatenate(self.F)
        return int((F[:, 3] < 0).sum() + 2 * (F[:, 3] >= 0).sum())


def grow(rng, p0, d0, L, n, wob, trop, sag=0.):
    """Branch lines. p0,d0 (b,3), L (b,). wob = how crooked, trop = pull towards up (+) or down (-)."""
    b = len(p0)
    P = np.empty((b, n + 1, 3))
    P[:, 0] = p0
    d = d0.copy()
    for i in range(n):
        d = unit(d + rng.normal(0, wob, (b, 3)) + np.array([0, 0, 1.]) * (trop - sag * i / n))
        P[:, i + 1] = P[:, i] + d * (L / n)[:, None]
    return P


def tubes(m, P, r0, r1, seg, mat, col=.5):
    """Tapered tubes round many branch lines at once."""
    b, n, _ = P.shape
    T = np.gradient(P, axis=1)
    d = unit(T.reshape(-1, 3))
    x, y = perp(d)
    a = np.arange(seg) * 2 * np.pi / seg
    t = np.linspace(0, 1, n)[None, :, None]
    r = np.broadcast_to(np.asarray(r0).reshape(-1, 1, 1) * (1 - t) + np.asarray(r1).reshape(-1, 1, 1) * t, (b, n, 1)).reshape(-1, 1)
    V = P.reshape(-1, 3)[:, None] + (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]) * r[:, None]
    q = np.arange(b * n).reshape(b, n)[:, :-1].reshape(-1, 1) * seg + np.arange(seg)[None]
    k = np.arange(b * n).reshape(b, n)[:, :-1].reshape(-1, 1) * seg + (np.arange(seg) + 1)[None] % seg
    F = np.stack([q, k, k + seg, q + seg], -1).reshape(-1, 4)
    m.add(V.reshape(-1, 3), F, mat, col)


def at(P, j, t):
    """Point and direction at fraction t of branch j."""
    n = P.shape[1] - 1
    u = np.clip(t * n, 0, n - 1e-6)
    i = u.astype(int)
    a, b = P[j, i], P[j, i + 1]
    return a + (b - a) * (u - i)[:, None], unit(b - a)


def children(rng, P, count, t0, t1, ang, spread=.25):
    """Where and in which direction side branches start."""
    b = len(P)
    j = np.repeat(np.arange(b), count)
    k = np.tile(np.arange(count), b)
    t = t0 + (t1 - t0) * (k + rng.uniform(0, 1, len(j))) / count
    p, d = at(P, j, t)
    x, y = perp(d)
    az = k * 2.39996 + rng.uniform(0, 6.28, b)[j] + rng.normal(0, .35, len(j))
    a = np.radians(ang) * (1 + rng.normal(0, spread, len(j)))
    s = np.cos(az)[:, None] * x + np.sin(az)[:, None] * y
    return j, t, p, unit(np.cos(a)[:, None] * d + np.sin(a)[:, None] * s)


def blades(m, rng, p, d, L, W, mat, up=.45, fold=.25, col=None):
    """Leaves: a diamond folded along its rib, tip along d, face turned mostly up."""
    n = len(p)
    d = unit(d)
    nrm = unit(rng.normal(0, 1, (n, 3)) + np.array([0, 0, 1.]) * up * 3)
    s = unit(np.cross(d, nrm))
    nrm = np.cross(s, d)
    L, W = np.broadcast_to(L, n)[:, None], np.broadcast_to(W, n)[:, None]
    mid = p + d * L * .45
    a, b = mid + s * W * .5 + nrm * W * fold * .5, mid - s * W * .5 + nrm * W * fold * .5
    V = np.stack([p, a, p + d * L - nrm * L * .08, b], 1).reshape(-1, 3)
    q = np.arange(n)[:, None] * 4
    F = np.concatenate([q + [[0, 1, 2]], q + [[0, 2, 3]]])
    c = rng.uniform(0, 1, n) if col is None else col
    m.add(V, F, mat, np.repeat(c, 4))


# name: height, trunk radius, first limb, limbs, limb angle, length shape, twig droop, leaf length, width, leaves
KINDS = {
    'sycamore': dict(H=17., r=.42, base=.16, limbs=30, ang=58, lim=.46, shape='dome', trop=.09, wob=.16, leaf=(.23, .20), per=13),
    'ash': dict(H=20., r=.36, base=.26, limbs=26, ang=42, lim=.36, shape='egg', trop=.13, wob=.13, leaf=(.24, .10), per=14),
    'birch': dict(H=14., r=.17, base=.2, limbs=34, ang=46, lim=.30, shape='egg', trop=.02, wob=.13, leaf=(.090, .070), per=21, sag=.42),
    'apple': dict(H=5.2, r=.17, base=.28, limbs=17, ang=66, lim=.62, shape='dome', trop=.05, wob=.24, leaf=(.13, .08), per=13),
    'poplar': dict(H=22., r=.34, base=.08, limbs=32, ang=20, lim=.24, shape='column', trop=.10, wob=.10, leaf=(.15, .13), per=12),
}


def broadleaf(kind, seed, lod=0):
    """lod 0: near tree, about 80 000 triangles. lod 1: for 150 m and more. lod 2: forest at a distance."""
    k = KINDS[kind]
    rng = np.random.default_rng(seed)
    m = Mesh()
    H = k['H'] * rng.uniform(.9, 1.1)
    T = grow(rng, np.zeros((1, 3)), np.array([[0, 0, 1.]]), np.array([H * .92]), 14, .055 if kind != 'apple' else .16, .12)
    T[0, 0, 2] -= .4
    R = lambda t: k['r'] * (1 - t) ** .9 + .02
    sg = (10, 7, 5)[lod]
    P = T[0]
    # trunk with a flared foot
    t = np.linspace(0, 1, 15)
    rad = R(t) * (1 + .7 * np.exp(-t * 26))
    d = unit(np.gradient(P, axis=0))
    x, y = perp(d)
    a = np.arange(sg) * 2 * np.pi / sg
    V = P[:, None] + (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]) * (rad[:, None] * (1 + .12 * rng.normal(0, 1, (15, sg)) * (np.arange(15) < 4)[:, None]))[..., None]
    i = np.arange(14)[:, None] * sg + np.arange(sg)[None]
    q = np.arange(14)[:, None] * sg + (np.arange(sg) + 1)[None] % sg
    m.add(V.reshape(-1, 3), np.stack([i, q, q + sg, i + sg], -1).reshape(-1, 4), 0, .5)
    n1 = (k['limbs'], int(k['limbs'] * .8), int(k['limbs'] * .6))[lod]
    j, t, p, d = children(rng, T, n1, k['base'], .985, k['ang'])
    u = (t - k['base']) / (1 - k['base'])
    sh = {'dome': np.sqrt(np.clip(1 - (u * .93) ** 2.2, 0, 1)) * (.72 + .28 * np.clip(u * 5, 0, 1)), 'egg': np.sin(np.pi * np.clip(u * .80 + .20, 0, 1)) ** .75 * .95 + .07, 'column': np.sin(np.pi * np.clip(u * .82 + .18, 0, 1)) ** .5 * .9 + .1}[k['shape']]
    L = H * k['lim'] * sh * rng.uniform(.72, 1.14, n1)
    up = .55 * u[:, None] * np.array([0, 0, 1.])
    B1 = grow(rng, p, unit(d + up), L, 7, k['wob'], k['trop'])
    tubes(m, B1, R(t) * .52, .014, (6, 4, 3)[lod], 0)
    n2 = (10, 8, 6)[lod]
    j2, t2, p2, d2 = children(rng, B1, n2, .16, 1., 48)
    L2 = L[j2] * (.46 - .22 * t2) * rng.uniform(.7, 1.2, len(j2)) + H * .012
    B2 = grow(rng, p2, d2, L2, 4, k['wob'] * 1.1, k['trop'] * .7, k.get('sag', .06) * .6)
    if lod < 2:
        tubes(m, B2, .012 + L2 * .010, .006, (4, 3)[lod], 0)
    lw = k['leaf']
    if lod == 0:
        n3 = 8
        j3, t3, p3, d3 = children(rng, B2, n3, .1, 1.02, 46)
        L3 = np.clip(L2[j3] * .42, .22, 1.0) * rng.uniform(.7, 1.3, len(j3))
        B3 = grow(rng, p3, d3, L3, 3, .2, .02, k.get('sag', .1))
        tubes(m, B3, .006, .003, 3, 0)
        _, _, p4, d4 = children(rng, B3, k['per'], .05, 1.05, 52)
        s = rng.uniform(.65, 1.2, len(p4))
        blades(m, rng, p4, d4 + [[0, 0, -.25]], lw[0] * s, lw[1] * s, 1)
    else:
        n3 = (15, 11)[lod - 1]
        _, _, p4, d4 = children(rng, B2, n3, .1, 1.1, 60)
        p4 = p4 + rng.normal(0, .035 * H * (.35 + .1 * lod), p4.shape) * [1, 1, .7]
        s = rng.uniform(.7, 1.3, len(p4)) * (.034, .055)[lod - 1] * H * (.62 if kind in ('birch', 'poplar') else 1.)
        blades(m, rng, p4, d4 + [[0, 0, -.2]], s, s * .8, 1, .4, .5)
    return m


def conifer(kind, seed, lod=0):
    """Spruce or larch: whorls of hanging boughs with needle sprays."""
    rng = np.random.default_rng(seed)
    m = Mesh()
    lar = kind == 'larch'
    H = (22. if lar else 24.) * rng.uniform(.8, 1.12)
    T = grow(rng, np.zeros((1, 3)), np.array([[0, 0, 1.]]), np.array([H]), 14, .012, .2)
    T[0, 0, 2] -= .4
    tubes(m, T, .30, .02, (9, 6, 4)[lod], 0)
    n1 = (150, 92, 52)[lod]
    base = .10 if lar else .05
    j, t, p, d = children(rng, T, n1, base, .985, 82 if lar else 88, .08)
    u = (t - base) / (1 - base)
    L = H * (.175 if lar else .185) * ((1 - u) ** .85 * (.75 + .25 * np.clip(u * 6, 0, 1)) + .035) * rng.uniform(.62, 1.15, n1)
    B = grow(rng, p, unit(d + np.array([0, 0, 1.]) * (.30 * u[:, None])), L, 6, .06, .02, .16 if lar else .30)
    tubes(m, B, .012 + L * .012, .005, (4, 3, 3)[lod], 0)
    # side twigs lie flat, left and right of the bough, and hang a little
    n2 = (15, 10, 9)[lod]
    j2, t2, p2, _ = children(rng, B, n2, .10, 1.02, 50)
    q, d1 = at(B, j2, np.clip(t2, 0, 1))
    side = unit(np.cross(d1, [[0, 0, 1.]])) * np.where(np.arange(len(j2)) % 2, 1., -1.)[:, None]
    d2 = unit(d1 * .75 + side * .8 + np.array([0, 0, -1.]) * rng.uniform(.05, .5, len(j2))[:, None])
    L2 = (L[j2] * (.40 * (1 - t2 * .72)) + .16) * rng.uniform(.7, 1.25, len(j2))
    if lod == 0:
        n3 = 9
        j3 = np.repeat(np.arange(len(q)), n3)
        s = np.tile((np.arange(n3) + .5) / n3, len(q)) + rng.uniform(-.05, .05, len(j3))
        p3 = q[j3] + d2[j3] * (L2[j3] * s)[:, None]
        z = np.where(np.arange(len(j3)) % 2, 1., -1.)[:, None]
        sd = unit(np.cross(d2[j3], [[0, 0, 1.]])) * z
        d3 = unit(d2[j3] * .8 + sd * .75 + rng.normal(0, .22, (len(j3), 3)) + np.array([0, 0, -.18]))
        l3 = np.clip(L2[j3] * .42 * (1.15 - s * .6), .10, .5)
        blades(m, rng, p3, d3, l3, l3 * .34 + .03, 1, .7, .5)
        blades(m, rng, q, d2, L2 * 1.05, .07, 1, .7, .5)
    else:
        blades(m, rng, q, d2, L2 * (1.25, 1.35)[lod - 1], L2 * (.42, .60)[lod - 1] + .10, 1, .6, .5)
        blades(m, rng, q, unit(d2 + rng.normal(0, .5, d2.shape) - [0, 0, .5]), L2 * .9, L2 * .4 + .1, 1, .2, .5)
    return m


def bush(seed, lod=0, H=2.0):
    """Hazel, blackthorn, bramble: many stems from the ground."""
    rng = np.random.default_rng(seed)
    m = Mesh()
    n = (24, 14)[lod]
    a = rng.uniform(0, 6.28, n)
    r = rng.uniform(0, .5, n) * H * .4
    p = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, -.1)], 1)
    d = unit(np.stack([np.cos(a), np.sin(a), rng.uniform(1.1, 3.4, n)], 1))
    L = H * rng.uniform(.6, 1.1, n)
    B = grow(rng, p, d, L, 5, .16, .03, .1)
    tubes(m, B, .022, .005, (4, 3)[lod], 0)
    j, t, q, e = children(rng, B, (10, 7)[lod], .12, 1., 52)
    B2 = grow(rng, q, e, L[j] * .30 * rng.uniform(.6, 1.3, len(j)), 3, .2, .05)
    if lod == 0:
        tubes(m, B2, .006, .003, 3, 0)
    _, _, q, e = children(rng, B2, (18, 8)[lod], .0, 1.1, 58)
    s = rng.uniform(.6, 1.25, len(q)) * (.085, .22)[lod]
    blades(m, rng, q, e, s, s * .8, 1, .5, .3)
    return m


def tuft(seed, kind='meadow'):
    """A patch of grass, about 0.8 m wide, every blade bent on its own."""
    rng = np.random.default_rng(seed)
    m = Mesh()
    n, h, w, R = {'meadow': (170, .34, .008, .44), 'short': (190, .11, .007, .44), 'barley': (120, .72, .007, .40), 'rough': (150, .52, .010, .34)}[kind]
    a, r = rng.uniform(0, 6.28, n), np.sqrt(rng.uniform(0, 1, n)) * R
    p = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, -.03)], 1)
    H = h * rng.uniform(.45, 1.25, n) * (1.12 - .35 * (r / R) ** 2)
    b = rng.uniform(0, 6.28, n)
    lean = rng.uniform(.05, .62, n) if kind != 'barley' else rng.uniform(.02, .22, n)
    o = np.stack([np.cos(b), np.sin(b), np.zeros(n)], 1)
    s = np.stack([-np.sin(b), np.cos(b), np.zeros(n)], 1) * w * .5
    z = np.array([0, 0, 1.])
    q1 = p + (z * .55 + o * (lean * .22)[:, None]) * H[:, None]
    q2 = p + (z * (1 - lean[:, None] * .35) + o * lean[:, None]) * H[:, None]
    V = np.stack([p - s, p + s, q1 - s * .8, q1 + s * .8, q2], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 5
    c = np.repeat(rng.uniform(0, 1, n), 5) * .6 + np.tile([0, 0, .2, .2, .4], n)
    m.add(V, np.concatenate([i + [[0, 1, 3, 2]], i + [[2, 3, 4, -10 ** 7]]]), 1, c)
    if kind == 'barley':                                # ears
        blades(m, rng, q2 - z * .02, unit(o * .5 + z), .10, .016, 2, .1, .5, rng.uniform(0, 1, n))
    if kind == 'meadow':                                # a few flower heads, white and pale yellow
        f = rng.integers(0, n, 7)
        blades(m, rng, q2[f], unit(rng.normal(0, 1, (7, 3)) * [1, 1, .1]), .035, .035, 2, .9, .1, rng.uniform(0, 1, 7))
    return m
