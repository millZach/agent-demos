"""Bodies made from numbers. A body is a list of tapered elliptic capsules on bones; the same list is the skin, the shape under the clothes
and what the cloth bumps into.  Metres, +Z up, a person looks along +Y, left is -X. Rest pose: arms 48 degrees down.
"""
import numpy as np

from people.mocap import J, JN

UP = np.array([0, 0, 1.0])


# ------------------------------------------------------------------ distance fields
class Prims:
    """rows: bone, p0, p1, u (side axis), ra0, rb0, ra1, rb1, group"""

    def __init__(self, rows=()):
        self.rows = list(rows)

    def add(self, bone, p0, p1, r0, r1=None, u=(1, 0, 0), g=0):
        r1 = r0 if r1 is None else r1
        r0 = (r0, r0) if np.isscalar(r0) else r0
        r1 = (r1, r1) if np.isscalar(r1) else r1
        self.rows.append((J[bone] if isinstance(bone, str) else bone, np.array(p0, float), np.array(p1, float), np.array(u, float), *r0, *r1, g))
        return self

    def arrays(self):
        b = np.array([r[0] for r in self.rows])
        p0, p1 = np.array([r[1] for r in self.rows]), np.array([r[2] for r in self.rows])
        d = p1 - p0
        L = np.linalg.norm(d, axis=1)
        short = L < 1e-6
        d[short] = UP
        d = d / np.where(short, 1, L)[:, None]
        u = np.array([r[3] for r in self.rows])
        par = np.abs(np.sum(u * d, 1)) > .98 * np.linalg.norm(u, axis=1)
        u[par] = (0, 1, 0)
        u = u - np.sum(u * d, 1)[:, None] * d
        u /= np.linalg.norm(u, axis=1)[:, None]
        v = np.cross(d, u)
        return b, p0, d, np.maximum(L, 1e-6), u, v, np.array([r[4:8] for r in self.rows], float), np.array([r[8] for r in self.rows])


def dist(P, X, idx=None):
    """distance of the points X to every capsule: (n points, n capsules)"""
    b, p0, d, L, u, v, r, g = P.arrays()
    q = X[:, None, :] - p0[None]
    s = np.einsum("nkc,kc->nk", q, d)
    t = np.clip(s / L, 0, 1)
    qu, qv, qw = np.einsum("nkc,kc->nk", q, u), np.einsum("nkc,kc->nk", q, v), s - t * L
    ra, rb = r[:, 0] + (r[:, 2] - r[:, 0]) * t, r[:, 1] + (r[:, 3] - r[:, 1]) * t
    rc = (ra + rb) / 2
    k = np.sqrt((qu / ra) ** 2 + (qv / rb) ** 2 + (qw / rc) ** 2) + 1e-9
    n = np.sqrt((qu / ra ** 2) ** 2 + (qv / rb ** 2) ** 2 + (qw / rc ** 2) ** 2) + 1e-9
    return k * (k - 1) / n


def smin(D, k):
    """soft union over the last axis"""
    if k <= 0:
        return D.min(-1)
    m = D.min(-1, keepdims=True)
    return m[..., 0] - k * np.log(np.exp(-(D - m) / k).sum(-1))


def smax(a, b, k):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def fld(P, k=.012):
    def f(X):
        out = np.empty(len(X))
        for i in range(0, len(X), 60000):
            out[i:i + 60000] = smin(dist(P, X[i:i + 60000]), k)
        return out
    return f


EDGES = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)),
         ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)),
         ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]


def nets(f, lo, hi, h, relax=6, seed=None):
    """surface of f = 0 in the box as an even net of four-sided faces, normals outwards (f > 0 is outside)"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.maximum(np.ceil((hi - lo) / h).astype(int) + 1, 3)
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    F = f(X).reshape(n)
    s = F < 0
    c = np.zeros(n - 1, int)
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                c += s[a:n[0] - 1 + a, b:n[1] - 1 + b, d:n[2] - 1 + d]
    act = np.argwhere((c > 0) & (c < 8))
    if not len(act):
        return np.zeros((0, 3)), np.zeros((0, 4), int)
    num = -np.ones(n - 1, int)
    num[tuple(act.T)] = np.arange(len(act))
    acc, cnt = np.zeros((len(act), 3)), np.zeros(len(act))
    for a, b in EDGES:
        a, b = np.array(a), np.array(b)
        fa, fb = F[tuple((act + a).T)], F[tuple((act + b).T)]
        m = (fa < 0) != (fb < 0)
        t = np.where(m, fa / np.where(m, fa - fb, 1), 0)
        acc += m[:, None] * (a + (b - a) * t[:, None])
        cnt += m
    V = lo + h * (act + acc / cnt[:, None])
    Q = []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        sl0, sl1 = [slice(None)] * 3, [slice(None)] * 3
        sl0[k], sl1[k] = slice(0, -1), slice(1, None)
        ed = np.argwhere(s[tuple(sl0)] != s[tuple(sl1)])
        ed = ed[(ed[:, i] > 0) & (ed[:, j] > 0) & (ed[:, i] < n[i] - 1) & (ed[:, j] < n[j] - 1)]
        ei, ej = np.zeros(3, int), np.zeros(3, int)
        ei[i], ej[j] = 1, 1
        q = np.stack([num[tuple((ed - ei - ej).T)], num[tuple((ed - ej).T)], num[tuple(ed.T)], num[tuple((ed - ei).T)]], 1)
        flip = ~s[tuple(ed.T)]
        q[flip] = q[flip][:, ::-1]
        Q.append(q)
    Q = np.concatenate(Q)
    Q = Q[(Q >= 0).all(1)]
    if relax:
        V = even(V, Q, f, h, relax)
    return V, Q


def grad(f, V, e=1e-3):
    g = np.stack([f(V + e * np.eye(3)[i]) - f(V - e * np.eye(3)[i]) for i in range(3)], 1) / (2 * e)
    return g


def onto(f, V, n=2, mx=.02):
    for _ in range(n):
        g = grad(f, V)
        d = f(V) / np.maximum((g * g).sum(1), .05)
        V = V - np.clip(d, -mx, mx)[:, None] * g
    return V


def edges(Q):
    E = np.concatenate([Q[:, [i, (i + 1) % Q.shape[1]]] for i in range(Q.shape[1])])
    E = E[E[:, 0] != E[:, 1]]
    return np.unique(np.sort(E, 1), axis=0)


def lap(V, E):
    a, c = np.zeros_like(V), np.zeros(len(V))
    for i in range(V.shape[1]):
        a[:, i] = np.bincount(E[:, 0], V[E[:, 1], i], len(V)) + np.bincount(E[:, 1], V[E[:, 0], i], len(V))
    c = np.bincount(E.ravel(), minlength=len(V))
    return a / np.maximum(c, 1)[:, None]


def even(V, Q, f, h, n):
    E = edges(Q)
    for i in range(n):
        g = grad(f, V)
        g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        d = lap(V, E) - V
        V = V + .6 * (d - (d * g).sum(1)[:, None] * g)
        V = onto(f, V, 1, h)
    return onto(f, V, 1, h)


def normals(V, Q):
    if Q.shape[1] == 4:
        n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    else:
        n = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]])
    N = np.stack([sum(np.bincount(Q[:, k], n[:, i], len(V)) for k in range(Q.shape[1])) for i in range(3)], 1)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)


def compact(V, Q, *more):
    """throws away points without faces"""
    u = np.zeros(len(V), bool)
    u[Q.ravel()] = True
    m = np.cumsum(u) - 1
    return (V[u], m[Q], *[x[u] for x in more])


# ------------------------------------------------------------------ the skeleton
ARM = np.radians(48)


def person(H=1.75, sex=0.0, w=0.0, age=35, **k):
    """sex 0 man .. 1 woman, w = weight (-1 thin, 0 usual, 1 heavy, 2 very heavy)"""
    return dict(H=H, sex=sex, w=w, age=age, **k)


def skeleton(p):
    H, sx = p["H"], p["sex"]
    kid = np.clip((1.5 - H) / .5, 0, 1)
    S = {}
    c = lambda *a: np.array(a, float) * H
    S["Hips"], S["LowerBack"], S["Spine"], S["Spine1"] = c(0, 0, .55), c(0, -.010, .585), c(0, -.012, .65), c(0, -.012, .715)
    dn = .02 * kid
    S["Neck"], S["Neck1"], S["Head"] = c(0, -.014, .830 - dn), c(0, -.006, .853 - dn), c(0, .000, .878 - dn)
    sh = (.104 - .010 * sx) * (1 - .06 * kid)
    d = np.array([np.cos(ARM), 0, -np.sin(ARM)])
    for s, n in ((-1, "Left"), (1, "Right")):
        m = np.array([s, 1, 1.0])
        S[n + "Shoulder"] = c(s * .02, .0, .812 - dn)
        a = c(s * sh, -.010, .808 - dn)
        S[n + "Arm"] = a
        S[n + "ForeArm"] = a + d * m * .176 * H
        S[n + "Hand"] = a + d * m * (.176 + .146) * H
        hx = .050 + .004 * sx
        S[n + "UpLeg"], S[n + "Leg"], S[n + "Foot"] = c(s * hx, 0, .522), c(s * (hx + .003), .006, .283), c(s * (hx + .006), -.012, .043)
        S[n + "ToeBase"] = c(s * (hx + .010), .066, .012)
    return np.array([S[n] for n in JN])


# half width, half depth, forward shift of the trunk at heights (parts of the body height)
TORSO_Z = np.array([.485, .515, .545, .58, .615, .65, .69, .73, .765, .795, .82, .84])
MAN = np.array([[.080, .064, -.010], [.097, .068, -.010], [.096, .066, -.006], [.090, .060, .000], [.086, .056, .002], [.088, .057, .002], [.093, .062, .001], [.098, .067, .000], [.100, .067, -.003],
                [.094, .060, -.008], [.066, .046, -.012], [.040, .038, -.012]])
WOMAN = np.array([[.084, .066, -.012], [.103, .071, -.013], [.101, .066, -.008], [.088, .057, .000], [.076, .050, .002], [.075, .050, .002], [.080, .055, .002], [.087, .060, .001], [.090, .060, -.003],
                  [.084, .053, -.008], [.058, .041, -.012], [.034, .034, -.012]])


def torso(p):
    H, sx, w = p["H"], p["sex"], p["w"]
    T = (MAN * (1 - sx) + WOMAN * sx).copy()
    z = TORSO_Z
    belly = np.exp(-((z - .60) / .055) ** 2)
    hip = np.exp(-((z - .53) / .05) ** 2)
    T[:, 0] *= 1 + .10 * w + .05 * w * belly + .03 * w * hip
    T[:, 1] *= 1 + .12 * w + .16 * max(w, 0) * belly
    T[:, 2] += .012 * max(w, 0) * belly
    return z * H, T * H


def limb(p):
    """radii (times body height) of legs and arms"""
    w, sx = p["w"], p["sex"]
    k = 1 + .10 * w
    leg = dict(top=(.049 + .003 * sx) * k * (1 + .05 * w), mid=(.042 + .002 * sx) * k, low=.0325 * k, knee=.030 * (1 + .05 * w), calf=.031 * (1 + .07 * w), ank=.0205 * (1 + .05 * w))
    a = (1 - .14 * sx) * (1 + .10 * w)
    arm = dict(top=.031 * a, mid=.0265 * a, elb=.0215 * a, fore=.0215 * a, wri=(.0155 * a, .0125 * a))
    return {k_: np.array(v) * p["H"] for k_, v in leg.items()}, {k_: np.array(v) * p["H"] for k_, v in arm.items()}


def body(p, ease=0.0, parts=("torso", "legs", "arms", "neck")):
    """the capsules of the body. group 0 trunk, 1 left arm, 2 right arm, 3 left leg, 4 right leg, 5 head"""
    S = skeleton(p)
    H = p["H"]
    P = Prims()
    e = ease if isinstance(ease, dict) else dict(torso=ease, legs=ease, arms=ease)
    if "torso" in parts:
        z, T = torso(p)
        et = np.interp(z / H, *e["torso"]) if isinstance(e["torso"], tuple) else np.full(len(z), e["torso"])
        for i in range(len(z) - 1):
            m = (z[i] + z[i + 1]) / 2 / H
            b = "Hips" if m < .565 else "LowerBack" if m < .62 else "Spine" if m < .69 else "Spine1"
            P.add(b, (0, T[i, 2], z[i]), (0, T[i + 1, 2], z[i + 1]), (T[i, 0] + et[i], T[i, 1] + et[i]), (T[i + 1, 0] + et[i + 1], T[i + 1, 1] + et[i + 1]), g=0)
        if p["sex"] > .5:
            q = (.030 + .006 * p["w"]) * H
            for s in (-1, 1):
                P.add("Spine1", (s * .043 * H, .040 * H, .728 * H), (s * .040 * H, .030 * H, .755 * H), q + e["torso"] if np.isscalar(e["torso"]) else q + et[7], g=0)
        et_ = float(np.mean(et))
        for s, n in ((-1, "Left"), (1, "Right")):               # shoulder line
            P.add("Spine1", (s * .02 * H, -.014 * H, .828 * H), S[J[n + "Arm"]] + (0, 0, .006 * H), (.030 * H + et_, .026 * H + et_ * .6), (.026 * H + et_, .024 * H + et_ * .6), u=(0, 1, 0), g=0)
            P.add("Hips", (s * .040 * H, -.030 * H, .505 * H), (s * .040 * H, -.034 * H, .53 * H), (.044 + .006 * p["sex"] + .006 * p["w"]) * H + et[1], g=0)
    leg, arm = limb(p)
    for s, n, gl, ga in ((-1, "Left", 3, 1), (1, "Right", 4, 2)):
        if "legs" in parts:
            a, k, f = S[J[n + "UpLeg"]], S[J[n + "Leg"]], S[J[n + "Foot"]]
            el = np.interp([1, .62, .12, 0, -.3, -1], *e["legs"]) if isinstance(e["legs"], tuple) else np.full(6, e["legs"])
            a1, a2 = a + (k - a) * .38, a + (k - a) * .88
            c = k + (f - k) * .30 + np.array([0, -.010 * H, 0])
            P.add(n + "UpLeg", a, a1, leg["top"] + el[0], leg["mid"] + el[1], g=gl)
            P.add(n + "UpLeg", a1, a2, leg["mid"] + el[1], leg["low"] + el[2], g=gl)
            P.add(n + "UpLeg", a2, k, leg["low"] + el[2], leg["knee"] + el[3], g=gl)
            P.add(n + "Leg", k, c, leg["knee"] + el[3], leg["calf"] + el[4], g=gl)
            P.add(n + "Leg", c, f, leg["calf"] + el[4], leg["ank"] + el[5], g=gl)
        if "arms" in parts:
            a, k, h = S[J[n + "Arm"]], S[J[n + "ForeArm"]], S[J[n + "Hand"]]
            ea = np.interp([0, .5, 1, 1.25, 2], *e["arms"]) if isinstance(e["arms"], tuple) else np.full(5, e["arms"])
            m, q = (a + k) / 2, k + (h - k) * .28
            P.add(n + "Arm", a, m, arm["top"] + ea[0], arm["mid"] + ea[1], g=ga)
            P.add(n + "Arm", m, k, arm["mid"] + ea[1], arm["elb"] + ea[2], g=ga)
            P.add(n + "ForeArm", k, q, arm["elb"] + ea[2], arm["fore"] + ea[3], g=ga)
            P.add(n + "ForeArm", q, h, arm["fore"] + ea[3], arm["wri"] + ea[4], u=(0, 1, 0), g=ga)
    if "neck" in parts:
        P.add("Neck", S[J["Neck"]], S[J["Head"]] + (0, .004 * H, .01 * H), (.036 - .006 * p["sex"] + .004 * p["w"]) * H, (.034 - .006 * p["sex"] + .003 * p["w"]) * H, g=5)
        hs = head_size(p)
        c = S[J["Head"]] + np.array([0, .008, .052]) * hs / .225 * 1.0
        P.add("Head", c, c + (0, 0, .01), (.074 * hs / .225, .096 * hs / .225), g=5)
    return P


def head_size(p):
    return (.226 - .014 * p["sex"]) * (1 - .15 * np.clip((1.5 - p["H"]) / .5, 0, 1)) * (.55 + .45 * min(p["H"] / 1.72, 1.12) if p["H"] > 1.5 else 1)


# ------------------------------------------------------------------ weights
NEAR = {j: {j} for j in range(len(JN))}


def weights(P, V, sig=.018, groups=None):
    """soft weights of the points on the bones, from the distance to the capsules of each bone. Two arms or legs never mix."""
    b, *_, g = P.arrays()
    out = np.zeros((len(V), len(JN)))
    for i in range(0, len(V), 40000):
        D = dist(P, V[i:i + 40000])
        if groups is not None:
            D = D + 9 * (groups[i:i + 40000][:, None] != g[None]) * (groups[i:i + 40000][:, None] >= 0)
        side = V[i:i + 40000, 0]
        D = D + 9 * ((side[:, None] > .004) & np.isin(g, (1, 3))[None]) + 9 * ((side[:, None] < -.004) & np.isin(g, (2, 4))[None])
        m = D.min(1, keepdims=True)
        W = np.exp(-(D - m) / sig)
        for k in np.unique(b):
            out[i:i + 40000, k] = W[:, b == k].max(1)
    out /= out.sum(1, keepdims=True)
    out[out < .02] = 0
    return out / out.sum(1, keepdims=True)


# ------------------------------------------------------------------ head, hands, shoes (each in its own place on the body)
def head_mesh(p, h=.0040):
    """returns V (body rest space), Q, colours painted by place (rgb factor), and local coordinates"""
    rng = np.random.default_rng(int(p.get("seed", 0)) + 5)
    S, sx, age, w = skeleton(p), p["sex"], p["age"], p["w"]
    hs = head_size(p) / .225
    j = lambda s=1.0: rng.normal(0, s)
    kid = np.clip((1.5 - p["H"]) / .5, 0, 1)
    P = Prims()
    A = lambda p0, p1, r0, r1=None, u=(1, 0, 0), g=0: P.add(6, p0, p1, r0, r1, u, g)
    wide, long_, nose, chin, brow = 1 + .025 * j(), 1 + .03 * j(), 1 + .14 * j(), 1 + .1 * j(), 1 + .2 * j()
    A((0, -.014, .036), (0, -.010, .037), (.0745 * wide, .094))                      # skull
    P.rows[-1] = (*P.rows[-1][:4], .0745 * wide, .094, .0745 * wide, .094, 0)
    A((0, .022, .030), (0, .030, -.028), (.064 * wide, .064), (.053 * wide + .003 * w, .056))
    A((0, .026, -.03), (0, .040, -.066), (.052 * wide + .004 * w, .050), (.034 + .003 * w, .040))
    A((0, .066, -.084 * long_), (0, .066, -.088 * long_), (.016 * (1.12 - .25 * sx), .016 * chin))
    for s in (-1, 1):
        A((s * .049 * wide, .000, -.045), (s * .016, .062, -.086 * long_), .017 + .003 * w - .002 * sx, .014 + .002 * w)      # jaw
        A((s * .044, .056, -.018), (s * .050, .034, -.012), .020, .018)                 # cheek bone
        A((s * .012, .087, .028), (s * .046, .070, .026), .0085 * (1 - .35 * sx) + .003 * brow)     # brow
        A((s * .0300, .0705, .009), (s * .0300, .0705, .0092), (.0165, .0150))         # lids over the eye
        A((s * .009, .099, -.026), (s * .009, .092, -.026), .0072 * nose)               # nostrils
        A((s * .077 * wide, -.010, .006), (s * .074 * wide, -.004, -.022), (.006, .017), (.0055, .010), u=(1, .25 * s, 0))   # ears
        A((s * .082 * wide, -.016, .010), (s * .080 * wide, -.017, -.004), (.004, .008), u=(1, 0, 0))
    A((0, .090, .020), (0, .107 + .006 * (nose - 1), -.020), .0070, .0100 * nose)       # nose
    for s in (-1, 1):                                                                  # lips, corners a little up
        A((0, .0852, -.0512), (s * .0190, .0785, -.0490), .0066 + .0010 * sx, .0040)
        A((0, .0842, -.0605), (s * .0150, .0790, -.0565), .0074 + .0012 * sx, .0048)
    A((0, -.026, -.20), (0, -.006, -.045), (.060 - .010 * sx + .008 * w, .062 - .010 * sx + .008 * w), (.052 - .010 * sx + .006 * w, .056 - .010 * sx + .006 * w))    # neck
    if w > .6:
        A((-.03, .03, -.088), (.03, .03, -.088), .016 + .008 * w)                        # double chin
    if kid > 0:
        for s in (-1, 1):
            A((s * .036, .060, -.036), (s * .036, .058, -.036), .024 * kid + .004)
    base = fld(P, .0062)

    def f(X):
        d = base(X)
        for s in (-1, 1):                                                       # corners of the eyes, mouth line
            e = np.linalg.norm((X - (s * .0145, .0965, .010)) / (1, 1, 1), axis=1) - .0085
            d = smax(d, -e, .008)
        m = np.linalg.norm(np.stack([np.maximum(np.abs(X[:, 0]) - .022, 0), X[:, 1] - .0935, (X[:, 2] + .0560 - .16 * np.abs(X[:, 0]))], 1), axis=1) - .0020
        return smax(d, -m, .003)
    V, Q = nets(f, (-.10, -.13, -.17), (.10, .135, .135), h, 4)
    keep = V[Q].mean(1)[:, 2] > -.165
    V, Q = compact(V, Q[keep])
    X = V.copy()
    col = paint_face(X, p, rng)
    o = S[J["Head"]] + np.array([0, .008 + .012, .045]) * hs
    W = np.zeros((len(V), len(JN)))
    t = np.clip((X[:, 2] + .145) / .075, 0, 1)
    W[:, J["Head"]], W[:, J["Neck"]] = t, 1 - t
    return V * hs + o, Q, col, W, (o, hs)


def paint_face(X, p, rng):
    """colour of the skin at a place: rgb, 1 = the person's own skin colour. Alpha: 0 skin, 1 eye (wet), .5 hair of brow and beard"""
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    g = lambda cx, cy, cz, rx, ry, rz_: np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz_) ** 2))
    c = np.ones((len(X), 4))
    c[:, 3] = 0
    red = .8 * g(.045, .06, -.02, .022, .03, .02) + .9 * g(0, .11, -.022, .014, .015, .012) + .7 * g(.08, -.01, -.005, .012, .03, .03)
    c[:, :3] *= 1 + red[:, None] * np.array([.10, -.13, -.13]) * (1.1 if p.get("cold", 1) else .4)
    # what a camera sees of a face at 18 m: dark eye sockets, shade beside and under the nose, under the lip, below the jaw, hollow cheeks
    up = y > .045
    dark = 1 - (1 - (.27 + .08 * (p["age"] > 45)) * g(.029, .085, .013, .018, .03, .0105)) * (1 - .22 * g(.0165, .09, .013, .006, .03, .009)) * (1 - .40 * g(0, .098, -.037, .013, .02, .0048)) \
        * (1 - .26 * g(.0225, .088, -.040, .0045, .03, .012)) * (1 - .30 * g(0, .088, -.0705, .015, .03, .0042)) * (1 - .18 * g(.052, .045, -.046, .013, .04, .020))
    dark = np.where(up, dark, 0) + np.where(up, 0, .0)
    dark = 1 - (1 - dark) * (1 - .30 * np.clip((-.088 - z) / .012, 0, 1))
    c[:, :3] *= 1 - dark[:, None] * np.array([.86, 1.0, .96])
    if p["sex"] < .5 and p["age"] > 20 and p.get("beard", 0) < .3:                # shaved this morning
        c[:, :3] *= 1 - (np.clip((-.032 - z) / .014, 0, 1) * np.clip((y + .01) / .03, 0, 1) * .16)[:, None] * np.array([1.1, 1.0, .8])
    lip = np.clip(1.4 * np.exp(-((x / .0195) ** 4 + ((z + .0560 - .16 * x) / .0088) ** 4)) * (y > .07), 0, 1)
    lc = np.array([.78, .50, .48]) if p["sex"] < .5 else np.array(p.get("lip", (.80, .36, .38)))
    c[:, :3] = c[:, :3] * (1 - lip[:, None]) + lc * lip[:, None]
    front = y > .066
    eye = (((x - .030) / .0135) ** 2 + ((z - .009) / .0058) ** 2 < 1) & front
    c[eye] = (.27, .25, .24, 1)
    iris = (((x - .030) / .0062) ** 2 + ((z - .0095) / .0062) ** 2 < 1) & front & eye
    c[iris] = (.035, .025, .02, 1)
    lash = (((x - .030) / .0165) ** 2 + ((z - .0150) / .0036) ** 2 < 1) & front
    c[lash, :3] *= .16
    br = np.exp(-(((x - .031) / .017) ** 4 + ((z - .0265 + .15 * np.maximum(x - .036, 0)) / (.0048 + .0014 * (1 - p["sex"]))) ** 4)) * front
    hc = np.array(p.get("browc", (.05, .035, .025)))
    skin = np.array(p.get("skin", (.5, .3, .2)))
    c[:, :3] = c[:, :3] * (1 - .92 * br[:, None]) + .92 * br[:, None] * hc / skin
    if p.get("hair"):                                                 # hair begins thin: roots at the forehead and temples, under the mass and the strands
        k = np.clip((x - .061) / .012, 0, 1) * np.clip((z + .012) / .025, 0, 1) * (y < .052)
        if p["hair"] != "balding":
            k = np.maximum(k, np.clip((z - .072 + .22 * np.maximum(x - .035, 0)) / .020, 0, 1))
        k = (np.clip(k * rng.uniform(.45, 1.0, len(X)), 0, .85))[:, None]
        c[:, :3] = c[:, :3] * (1 - k) + k * hc / skin
    beard = p.get("beard", 0.0)
    if beard > 0:
        reg = np.clip((-.030 - z) / .012, 0, 1) * np.clip((y + .012) / .02, 0, 1) * (1 - lip) * np.clip((z + .115) / .02, 0, 1)
        side = np.clip((x - .052) / .01, 0, 1) * np.clip((.012 - z) / .012, 0, 1) * np.clip((z + .05) / .02, 0, 1) * np.clip((y + .005) / .01, 0, 1) * (y < .04)
        k = np.clip(beard * np.maximum(reg, side), 0, .92)[:, None]
        c[:, :3] = c[:, :3] * (1 - k) + k * hc / skin
        c[:, 3] = np.maximum(c[:, 3], .5 * k[:, 0])
    c[:, :3] *= 1 + .05 * rng.normal(size=(len(X), 1))
    return c


# finger: base (along, thumb side, back), length of the three parts, radius
FING = [((.088, .030, .000), (.044, .026, .021), .0083), ((.092, .009, .002), (.048, .030, .022), .0086), ((.088, -.012, .001), (.045, .028, .021), .0082), ((.080, -.031, -.002), (.035, .021, .019), .0072)]
CURL = dict(relax=[(18, 28, 18), (24, 32, 20), (30, 36, 22), (36, 38, 24)], fist=[(78, 95, 45), (80, 98, 45), (82, 98, 45), (84, 96, 45)],
            grip=[(62, 78, 34), (66, 80, 36), (70, 82, 36), (72, 82, 36)], phone=[(38, 46, 25), (40, 50, 26), (42, 52, 26), (30, 50, 26)],
            point=[(4, 6, 4), (82, 98, 45), (84, 98, 45), (86, 96, 45)], flat=[(8, 10, 6), (6, 10, 6), (8, 10, 6), (12, 12, 8)])
THUMB = dict(relax=(38, -28, 12), fist=(40, -52, 40), grip=(36, -58, 34), phone=(40, -46, 18), point=(38, -50, 38), flat=(45, -12, 6))


def hand_mesh(p, side, kind="relax", glove=0.0, h=.0037):
    """side -1 left, +1 right. Hand along x, thumb at +y, back at +z, then put to the wrist"""
    S, H = skeleton(p), p["H"]
    k = .108 * H / .190 * (1 - .06 * p["sex"])
    P = Prims()
    g = glove
    A = lambda a, b, r0, r1=None, u=(0, 1, 0): P.add(10, a, b, r0, r1, u)
    A((-.03, 0, 0), (.012, 0, 0), (.026 + g, .019 + g), (.029 + g, .019 + g))
    A((.012, .001, 0), (.060, .001, 0), (.030 + g, .017 + g), (.036 + g, .015 + g))
    A((.060, .000, .001), (.084, -.001, .001), (.037 + g, .014 + g), (.034 + g, .011 + g))
    A((.015, .022, -.006), (.050, .038, -.012), .015 + g, .013 + g)
    for (b, ls, r), cs in zip(FING, CURL[kind]):
        a, q = 0.0, np.array(b) * (1, 1.10, 1)
        r = r * .93
        for i, (l, c) in enumerate(zip(ls, cs)):
            a += np.radians(c)
            n = q + l * np.array([np.cos(a), .04 * b[1] / .03, -np.sin(a)])
            A(q, n, r * (1 - .06 * i) + g, r * (.92 - .06 * i) + g)
            q = n
    a, b, c = np.radians(THUMB[kind])
    q = np.array([.030, .032, -.008])
    for i, (l, r) in enumerate(((.040, .0115), (.033, .0098), (.026, .0088))):
        n = q + l * np.array([np.cos(a), np.sin(a), 0]) * np.cos(b) + l * np.array([0, 0, np.sin(b)])
        A(q, n, r + g, r * .92 + g)
        q, a = n, a - c
    f = fld(P, .0016)
    V, Q = nets(f, (-.03, -.075, -.115), (.225, .13, .045), h, 2)
    V, Q = compact(V, Q[V[Q].mean(1)[:, 0] > -.026])
    c = np.ones((len(V), 4))
    D = dist(P, V)[:, 4:]                                             # three pieces for each finger, then the thumb
    D = np.sort(np.stack([D[:, i:i + 3].min(1) for i in range(0, D.shape[1], 3)], 1), 1)
    c[:, :3] *= 1 - (.55 * np.exp(-np.maximum(D[:, 1] - D[:, 0], 0) / .0022) * np.clip((V[:, 0] - .078) / .012, 0, 1))[:, None] * np.array([.85, 1, 1])      # dark between the fingers
    kn = np.exp(-((V[:, 0] - .09) / .012) ** 2) * (V[:, 2] > 0) + np.clip((V[:, 0] - .13) / .05, 0, 1) * .6
    c[:, :3] *= 1 + kn[:, None] * np.array([.05, -.10, -.10])
    c[:, 3] = 0
    # to the wrist: x -> arm direction, y -> forward, z -> back of the hand (up and out)
    d = np.array([side * np.cos(ARM), 0, -np.sin(ARM)])
    fwd = np.array([0, 1.0, 0])
    bk = np.array([side * np.sin(ARM), 0, np.cos(ARM)])
    M = np.stack([d, fwd, bk], 1)
    if side > 0:
        Q = Q[:, ::-1]                                              # (d, fwd, bk) is a mirrored frame on the right
    Vw = V * k @ M.T + S[J[("Left" if side < 0 else "Right") + "Hand"]]
    if np.linalg.det(M) * (1 if side < 0 else -1) < 0:
        Q = Q[:, ::-1]
    W = np.zeros((len(V), len(JN)))
    W[:, J[("Left" if side < 0 else "Right") + "Hand"]] = 1
    return Vw, Q, c, W


def shoe_mesh(p, side, kind="sneaker", h=.0065):
    """on the ground z = 0 of the rest pose. colour alpha: 1 = sole"""
    S, H = skeleton(p), p["H"]
    n = "Left" if side < 0 else "Right"
    an, k = S[J[n + "Foot"]], .152 * H / .265 * (1 + .03 * (1 - p["sex"]))
    P = Prims()
    u = (1, 0, 0)
    A = lambda a, b, r0, r1=None: P.add(17, a, b, r0, r1, u)
    top = dict(sneaker=.0, boot=.10, high=.28, dress=-.008, rubber=.24, ankle=.06)[kind]
    fat = dict(sneaker=.006, boot=.007, high=.003, dress=0, rubber=.009, ankle=.002)[kind]
    A((0, -.045, .036), (0, .02, .040), (.032 + fat, .034 + fat), (.036 + fat, .036 + fat))
    A((0, .02, .040), (side * -.002, .105, .026), (.036 + fat, .036 + fat), (.043 + fat, .024 + fat))
    A((side * -.002, .105, .026), (side * -.006, .168, .020), (.043 + fat, .024 + fat), (.030 + fat, .019 + fat))
    lg, _ = limb(p)
    A((0, -.022, .05), (0, -.018, .105 + max(top, 0)), (.034 + fat, .042 + fat), (max(lg["ank"], .03) + .006 + fat + .10 * max(top - .1, 0), max(lg["ank"], .034) + .010 + fat + .12 * max(top - .1, 0)))
    base = fld(P, .010)

    def f(X):
        d = base(X)
        g = np.maximum(d - (.004 if kind != "dress" else .002), X[:, 2] - (.024 if kind in ("sneaker", "boot", "rubber") else .014))         # sole stands out a little
        return smax(np.minimum(d, g), -X[:, 2], .003)
    V, Q = nets(f, (-.075, -.13, -.012), (.075, .235, .125 + max(top, 0)), h, 3)
    cut = .088 + top
    X = V.copy()
    keep = V[Q].mean(1)[:, 2] < cut
    V, Q, X = compact(V, Q[keep], X)
    c = np.ones((len(V), 4))
    sole = X[:, 2] < (.022 if kind in ("sneaker", "boot", "rubber") else .012)
    c[:, 3] = sole
    if kind == "high":
        c[:, 3] *= 1
    V = V * k
    V[:, :2] += an[:2]
    lift = 0
    W = np.zeros((len(V), len(JN)))
    t = np.clip((X[:, 1] - .085) / .035, 0, 1)
    W[:, J[n + "ToeBase"]], W[:, J[n + "Foot"]] = t, 1 - t
    if top > .05:
        s = np.clip((X[:, 2] - .07) / .06, 0, 1)
        W *= (1 - s)[:, None]
        W[:, J[n + "Leg"]] += s
    return V, Q, c, W
