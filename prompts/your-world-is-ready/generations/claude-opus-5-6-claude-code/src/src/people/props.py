"""Small things people wear and carry. Every function gives parts: dict(V, Q, W or bone, mat, col, uv). Units: metres.
Extra bones beside the skeleton: HANGL, HANGR = the palm, but always upright (bags), WALK = the walker's own ground (wheels)."""
import numpy as np

from people import body
from people.body import Prims, fld, nets, skeleton, smax, smin
from people.mocap import J, JN

NJ = len(JN)
HANGL, HANGR, WALK = NJ, NJ + 1, NJ + 2
ALL = NJ + 3


def part(V, Q, bone, mat, col, uv=None, thick=0.0, alpha=0.0, W=None):
    n = len(V)
    if W is None:
        W = np.zeros((n, ALL))
        W[:, bone] = 1
    elif W.shape[1] < ALL:
        W = np.concatenate([W, np.zeros((n, ALL - W.shape[1]))], 1)
    c = np.asarray(col, float)
    c = np.broadcast_to(c, (n, len(c)) if c.ndim == 1 else c.shape)
    if c.shape[1] == 3:
        c = np.concatenate([c, np.full((n, 1), alpha)], 1)
    Q = np.asarray(Q)
    if Q.shape[1] == 3:
        Q = np.concatenate([Q, Q[:, 2:]], 1)
    return dict(V=np.asarray(V, float), Q=Q, W=W, mat=mat, col=c.copy(), uv=np.zeros((n, 2)) if uv is None else uv, thick=thick)


def tube(P, r, n=8, closed=False, cap=True):
    """pipe along points; r radius or list"""
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    d = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
    u = np.cross(d[0], [.31, .17, .93])
    U = []
    for x in d:
        u = u - (u @ x) * x
        u /= np.linalg.norm(u)
        U.append(u)
    U = np.array(U)
    W = np.cross(d, U)
    a = np.arange(n) / n * 2 * np.pi
    V = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None])
    m = len(P)
    i = np.arange(m if closed else m - 1)[:, None]
    j = np.arange(n)[None]
    q = np.stack([i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j], -1).reshape(-1, 4)
    V = V.reshape(-1, 3)
    if cap and not closed:
        c = len(V)
        V = np.concatenate([V, P[:1], P[-1:]])
        j = np.arange(n)
        q = np.concatenate([q, np.stack([np.full(n, c), (j + 1) % n, j, j], 1), np.stack([np.full(n, c + 1), (m - 1) * n + j, (m - 1) * n + (j + 1) % n, (m - 1) * n + (j + 1) % n], 1)])
    return V, q


def lathe(prof, n=24, axis_=(0, 0, 0)):
    """turned body: prof = [(radius, height), ...] from bottom to top"""
    prof = np.asarray(prof, float)
    a = np.arange(n) / n * 2 * np.pi
    V = np.stack([prof[:, None, 0] * np.cos(a), prof[:, None, 0] * np.sin(a), np.broadcast_to(prof[:, None, 1], (len(prof), n))], -1).reshape(-1, 3)
    i, j = np.arange(len(prof) - 1)[:, None], np.arange(n)[None]
    q = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4)
    return V + np.asarray(axis_), q


def box(lo, hi, r=.01, h=None, soft=0, seed=0, puff=0.0):
    """box with round edges as a net; puff = sides bulge"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, s = (lo + hi) / 2, (hi - lo) / 2
    h = min(h or max(min(hi - lo) / 6, .006), min(hi - lo) / 2.4)         # a net wider than a board misses the board
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6, 6)

    def f(X):
        q = np.abs(X - c) - s + r
        d = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
        if puff:
            u = (X - c) / s
            d = d - puff * np.prod([1 - np.clip(np.abs(u[:, i]), 0, 1) ** 2 * .9 for i in range(3)], 0) ** .33
        if soft:
            d = d + soft * np.sin(X[:, 0] * 31 + ph[0] + 3 * np.sin(X[:, 2] * 17 + ph[1])) * np.sin(X[:, 2] * 27 + ph[2] + 2 * np.sin(X[:, 1] * 21))
        return d
    return nets(f, lo - .03, hi + .03, h, 2)


def frame(fing, back, side):
    """how a held hand lies: rows = direction of the fingers, thumb side, back of the hand"""
    f = np.asarray(fing, float); f = f / np.linalg.norm(f)
    b = np.asarray(back, float); b = b - (b @ f) * f; b /= np.linalg.norm(b)
    t = np.cross(b, f) * (1 if side > 0 else -1)
    return np.stack([f, t, b])


def rest_frame(side):
    return np.stack([[side * np.cos(body.ARM), 0, -np.sin(body.ARM)], [0, 1.0, 0], [side * np.sin(body.ARM), 0, np.cos(body.ARM)]])


GRIP = {}                                                              # crowd2/join.py: middle of the thing for the new hands (axes of the wrist, metres), by kind of grip


def middle(kind, old, hold):
    c = np.asarray(GRIP.get(kind, old), float)
    return c @ np.asarray(hold)


def in_hand(p, side, X, hold):
    """points X (walker's axes, relative to the wrist, as they should be while held) -> rest pose, to be fixed to the hand"""
    w = skeleton(p)[J[("Left" if side < 0 else "Right") + "Hand"]]
    return X @ hold.T @ rest_frame(side) + w


def hand_bone(side):
    return J["LeftHand"] if side < 0 else J["RightHand"]


# ---------------------------------------------------------------- umbrellas
PAN = np.array([0, .03, .10, .22, .36, .50, .64, .78, .90, .97])          # points across one panel, close together at the seams


def canopy(R=.52, rise=.24, ribs=8, seed=0, broken=False, n=7):
    """bent ribs, cloth pulled tight between them: flat panels that meet in a seam, hollow a little, the edge cut as a shallow arch"""
    w = len(PAN)
    m = ribs * w
    rr = np.linspace(.02, 1, 14)
    f = np.tile(PAN, ribs)
    i0 = np.repeat(np.arange(ribs), w)
    i1 = (i0 + 1) % ribs
    bend = np.ones(ribs)
    if broken:
        bend[1], bend[2] = -.2, .35
    V = np.zeros((len(rr), m, 3))

    def rib(k, r):
        a = k / ribs * 2 * np.pi
        b = bend[k]
        z = rise * (np.cos(r * 1.32) - np.cos(1.32)) / (1 - np.cos(1.32))
        z = z * np.where(r > .45, b * .5 + .5, 1) + (1 - b) * .16 * np.clip((r - .4) / .6, 0, 1)
        q = R * r * (1 - (1 - b) * .18 * np.clip((r - .4) / .6, 0, 1))
        return np.stack([q * np.cos(a), q * np.sin(a), z], -1)
    for i, r in enumerate(rr):
        r_ = r * (1 - .085 * np.sin(np.pi * f) * r ** 3)                   # arch of the edge
        P = rib(i0, r_) * (1 - f)[:, None] + rib(i1, r_) * f[:, None]
        P[:, 2] -= .016 * (R / .52) * np.sin(np.pi * f) * np.sin(np.pi * min(r * .92, 1))
        V[i] = P
    V = V.reshape(-1, 3)
    i, j = np.arange(len(rr) - 1)[:, None], np.arange(m)[None]
    Q = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4)[:, ::-1]
    uv = np.stack([np.broadcast_to(i0 + f, (len(rr), m)), np.broadcast_to(rr[:, None], (len(rr), m))], -1).reshape(-1, 2)
    tips = [V[(len(rr) - 1) * m + q * w] for q in range(ribs)]
    return V, Q, uv, tips, rise, V.reshape(len(rr), m, 3)[:, ::w]


def tiltm(ax, ay):
    ax, ay = np.radians(ax), np.radians(ay)
    A = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    B = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    return B @ A


def umbrella(p, side, hold, col=(.012, .012, .014), R=.52, seed=0, clear=False, broken=False, tilt=(8, 0), up=.70, stick=(.012, .012, .013), two=None):
    rng = np.random.default_rng(seed + 3)
    V, Q, uv, tips, rise, ribs = canopy(R, .27 * R / .52, 8, seed, broken)
    k = .108 * p["H"] / .19
    pole = np.array([.095, 0, -.030]) * k                                   # where the stick goes through the fist (hand's own axes)
    c = middle("pole", pole, hold)
    T = tiltm(*tilt)
    out = []
    bone = hand_bone(side)
    put = lambda X: in_hand(p, side, X @ T.T + c, hold)
    c3 = np.array(col, float)
    cc = np.broadcast_to(c3, (len(V), 3)).copy()
    if two is not None:
        m = (np.floor(uv[:, 0]).astype(int) % 2) == 0
        cc[m] = two
    seam = np.abs((uv[:, 0] + .5) % 1 - .5) < .035
    cc = cc * (1 + .10 * np.sin(np.floor(uv[:, 0]) * 2.4 + seed))[:, None]    # the weave runs another way in every panel
    cc[seam] *= .55
    out.append(part(put(V + (0, 0, up)), Q, bone, "clear" if clear else "canopy", cc, uv))
    a, q = tube([(0, 0, -.14), (0, 0, up + rise + .05)], .0065, 7)                 # 13 mm and dark: a thinner one disappeared and the umbrella floated
    out.append(part(put(a), q, bone, "plastic", stick))
    a, q = tube([(0, 0, -.15), (0, 0, -.13), (0, 0, -.03), (0, 0, .03), (0, 0, .035)], [.010, .014, .0125, .012, .006], 9)
    out.append(part(put(a), q, bone, "plastic", (.02, .018, .016)))
    for i in range(8):
        r = ribs[:, i] + (0, 0, up - .004)
        a, q = tube(r[::3], .0016, 4)
        out.append(part(put(a), q, bone, "metal", (.12, .12, .13)))
        a, q = tube([(0, 0, up + rise * .15), r[6]], .0018, 4)
        out.append(part(put(a), q, bone, "metal", (.12, .12, .13)))
    return out


def umbrella_closed(p, side, hang=True, col=(.012, .012, .014), seed=0, short=1.0):
    """folded, hanging from the hand, point down; short: length below the handle, so that the point stays over the ground"""
    rng = np.random.default_rng(seed)
    n = 26
    t = np.linspace(0, 1, 22)
    a = np.arange(n) / n * 2 * np.pi
    r = np.interp(t, [0, .05, .25, .6, .85, .95, 1], [.004, .012, .024, .034, .030, .018, .010])
    V = np.stack([np.outer(r, np.cos(a)) * (1 + .28 * np.sign(np.sin(4 * a + 6 * t[:, None])) * np.abs(np.sin(4 * a + 6 * t[:, None])) ** .6), np.outer(r, np.sin(a)) * (1 + .28 * np.sin(4 * a + 6 * t[:, None] + 1)), np.broadcast_to(t[:, None], (len(t), n)) * .58 - .72], -1).reshape(-1, 3)
    i, j = np.arange(len(t) - 1)[:, None], np.arange(n)[None]
    Q = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4)
    b = HANGL if side < 0 else HANGR
    out = [part(V, Q, b, "canopy", col)]
    v, q = tube([(0, 0, -.80), (0, 0, -.70)], .004, 6)
    out.append(part(v, q, b, "metal", (.1, .1, .1)))
    v, q = tube([(0, 0, -.16), (0, 0, -.02), (0, .012, .018), (0, .035, .024), (0, .045, 0)], [.007, .009, .009, .009, .008], 8)
    out.append(part(v, q, b, "plastic", (.03, .018, .010)))
    for o in out[:2]:
        o["V"] = np.asarray(o["V"], float) * (1, 1, short) - (0, 0, .14 * (1 - short))
    return out


# ---------------------------------------------------------------- bags
def to_bone_rest(p, name, X):
    return X + skeleton(p)[J[name]]


def backpack(p, col=(.03, .035, .05), seed=0, size=1.0, two=None, front=False):
    S, H = skeleton(p), p["H"]
    z, T = body.torso(p)
    b = np.interp(.72 * H, z, T[:, 1]) + .045
    c = S[J["Spine1"]] + np.array([0, -b - .085 * size, -.015 * H])
    s = -1 if front else 1
    rng = np.random.default_rng(seed)
    P = Prims()
    w, d, h = .145 * size, .080 * size, .215 * size
    lo, hi = np.array([-w, -d, -h]), np.array([w, d, h])

    def f(X):
        q = np.abs(X - (0, .01 * (X[:, 2:3] > 9).ravel()[0], 0)) - np.array([w, d, h]) + .06
        dd = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - .06
        q2 = np.abs(X - (0, -d - .012, -.07 * size)) - np.array([w * .78, .035, h * .5]) + .03
        d2 = np.linalg.norm(np.maximum(q2, 0), axis=1) + np.minimum(q2.max(1), 0) - .03
        r = smin(np.stack([dd, d2], 1), .008)
        return r + .0035 * np.sin(X[:, 0] * 40 + 3 * np.sin(X[:, 2] * 30 + seed)) * np.sin(X[:, 2] * 36 + 2 * np.sin(X[:, 0] * 22 + seed))
    V, Q = nets(f, lo - .07, hi + .05, .0105, 3)
    zip_ = (np.abs(V[:, 2] - .10 * size) < .007) & (V[:, 1] < -.02)
    cc = np.broadcast_to(np.asarray(col, float), (len(V), 3)).copy()
    if two is not None:
        cc[(V[:, 2] < -.0 * size) & (V[:, 1] < -d * .9)] = two
    cc[zip_] *= .35
    W = np.zeros((len(V), ALL)); W[:, J["Spine1"]] = .75; W[:, J["Spine"]] = .25
    out = [part(V + c, Q, 0, "nylon", cc, V[:, [0, 2]], W=W)]
    out[0]["lie"] = ("body", (0, 1 if front else -1, 0))
    for sd in (-1, 1):                                                       # straps go over the shoulder and under the arm
        x = sd * .055 * H
        e = .030
        pts = [(x * .75, -b + .01, .80 * H), (x * .85, -.040 * H - .5 * e, .835 * H), (x, -.004 * H, .845 * H + .5 * e), (x * 1.08, .040 * H + e, .81 * H), (x * 1.2, .062 * H + e, .755 * H),
               (x * 1.55, .045 * H + e, .69 * H), (sd * (.093 * H + e), .0, .665 * H)]            # its lower end is hidden by the arm
        v, q = ribbon(pts, .024, .006, n=6)
        w_ = np.zeros((len(v), ALL)); w_[:, J["Spine1"]] = 1
        out.append(part(v, q, 0, "nylon", np.asarray(col) * .7, W=w_))
        out[-1]["lie"] = ("strap", 4)
        out[-1]["press"] = press(v, .030)
    gx, gz = np.meshgrid(np.linspace(-w * .8, w * .8, 6), np.linspace(-h * .85, h * .85, 9))
    g = np.stack([gx.ravel(), np.full(gx.size, d - .004), gz.ravel()], 1) + c
    out[0]["press"] = np.concatenate([g, np.tile([0, -1.0, 0, .036], (len(g), 1))], 1)
    return out


def press(v, w):
    """under side of a flat strap: points, outward direction, half width"""
    a = v.reshape(-1, 4, 3)
    m = (a[:, 0] + a[:, 3]) / 2
    o = (a[:, 1] + a[:, 2]) / 2 - m
    o /= np.linalg.norm(o, axis=1)[:, None]
    return np.concatenate([m, o, np.full((len(m), 1), w)], 1)


def ribbon(pts, w, t, n=4, up=None):
    """flat strap through points (smooth), width 2w, lies flat outwards from the middle of the body"""
    pts = np.asarray(pts, float)
    s = np.linspace(0, len(pts) - 1, (len(pts) - 1) * n + 1)
    P = np.stack([catmull(pts[:, i], s) for i in range(3)], 1)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    c = pts.mean(0) if up is None else None
    o = P - c if up is None else np.broadcast_to(np.asarray(up, float), P.shape)
    o = o - (o * d).sum(1)[:, None] * d
    o /= np.linalg.norm(o, axis=1)[:, None]
    u = np.cross(d, o)
    V = np.stack([P - w * u, P - w * u * .9 + t * o, P + w * u * .9 + t * o, P + w * u, P - 0 * o], 1)[:, :4].reshape(-1, 3)
    m = len(P)
    i, j = np.arange(m - 1)[:, None], np.arange(4)[None]
    Q = np.stack([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j], -1).reshape(-1, 4)
    return V, Q


def catmull(y, s):
    y = np.concatenate([[2 * y[0] - y[1]], y, [2 * y[-1] - y[-2]]])
    i = np.clip(np.floor(s).astype(int), 0, len(y) - 4)
    f = s - i
    a, b, c, d = y[i], y[i + 1], y[i + 2], y[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - 3 * c + d - a) * f ** 3)


def paperbag(w, d, h, col, print_, seed=0):
    """carrier bag of stiff paper: flat sheets with sharp edges, sides folded inwards, a printed field; every sheet has its own points so that the edges stay sharp"""
    r = np.random.default_rng(seed + 77)
    Vs, Qs, Cs, at = [], [], [], 0
    e = .0012

    def sheet(X, C, flip):
        nonlocal at
        a, b = X.shape[:2]
        i, j = np.arange(a - 1)[:, None], np.arange(b - 1)[None]
        q = np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], -1).reshape(-1, 4)
        Vs.append(X.reshape(-1, 3)); Qs.append((q[:, ::-1] if flip else q) + at); Cs.append(C.reshape(-1, 3))
        at += a * b
    y0, z0, z1 = w * .27, -h * .60, -h * .30                              # the printed field
    ys = np.unique(np.concatenate([np.linspace(-w / 2, w / 2, 9), [-y0 - e, -y0, y0, y0 + e]]))
    zs = np.unique(np.concatenate([np.linspace(-h, 0, 11), [z0 - e, z0, z1, z1 + e], [-h * .22, -h * .22 - .003]]))
    Y, Z = np.meshgrid(ys, zs)
    for s in (-1, 1):
        k = r.uniform(-1, 1, 3)
        bow = .0035 * k[0] * np.cos(np.pi * Y / w) * np.sin(np.pi * -Z / h) + .0022 * k[1] * np.sin(2 * np.pi * Y / w) * (1 + Z / h) + .0012 * np.maximum(0, 1 - np.abs(Z + h * .22) / .012)
        C = np.broadcast_to(np.asarray(col, float), Y.shape + (3,)).copy()
        C[(np.abs(Y) <= y0 + 1e-6) & (Z >= z0 - 1e-6) & (Z <= z1 + 1e-6)] = print_
        sheet(np.stack([np.broadcast_to(s * d / 2, Y.shape) + s * bow, Y, Z], -1), C, s < 0)
        z = np.linspace(-h, 0, 9)
        inn = .020 * np.clip((z + h) / (h * .5), 0, 1)
        for x0, x1, i0, i1 in ((-d / 2, 0, 0, 1), (0, d / 2, 1, 0)):          # two halves of the side, the fold between them goes in
            t = np.linspace(0, 1, 3)
            X_, Z_ = np.meshgrid(x0 + (x1 - x0) * t, z)
            dep = inn[:, None] * (i0 + (i1 - i0) * t)[None]
            sheet(np.stack([X_, s * (w / 2 - dep), Z_], -1), np.broadcast_to(np.asarray(col, float) * .96, X_.shape + (3,)), s > 0)
    X_, Y_ = np.meshgrid(np.linspace(-d / 2, d / 2, 3), np.linspace(-w / 2, w / 2, 5))
    sheet(np.stack([X_, Y_, np.full(X_.shape, -h)], -1), np.broadcast_to(np.asarray(col, float) * .8, X_.shape + (3,)), False)
    return np.concatenate(Vs), np.concatenate(Qs), np.concatenate(Cs)


def shopping(side, col=(.6, .55, .45), size=(.30, .11, .36), seed=0, paper=True, out_=.05):
    """bag hanging from the hand, a little outside the leg"""
    w, d, h = size
    V, Q = box((-d / 2, -w / 2, -.17 - h), (d / 2, w / 2, -.17), .006 if paper else .02, .016, soft=.004 if paper else .010, seed=seed, puff=0 if paper else .02)
    b = HANGL if side < 0 else HANGR
    o = np.array([side * out_, 0, 0])
    cc = np.broadcast_to(np.asarray(col, float), (len(V), 3)).copy()
    if paper:
        m = (np.abs(V[:, 2] + .17 + h * .45) < h * .11) & (np.abs(V[:, 1]) < w * .30)
        cc[m] = np.asarray(col) * .25 if np.mean(col) > .25 else (.6, .55, .4)
    if paper:
        V, Q, cc = paperbag(w, d, h, col, np.asarray(col) * .22 if np.mean(col) > .25 else (.6, .55, .4), seed)
        V = V + (0, 0, -.17)
    r = [part(V + o, Q, b, "paper" if paper else "nylon", cc, V[:, [1, 2]])]
    for x in (-d * .35, d * .35):
        v, q = tube([(x, -w * .25, -.17), (x * .5, -w * .12, -.05), (0, 0, -.018), (x * .5, w * .12, -.05), (x, w * .25, -.17)], .0032, 5)
        r.append(part(v + o * .5, q, b, "cotton", np.asarray(col) * .5))
    return r


def briefcase(side, col=(.03, .018, .012), size=(.40, .095, .28), seed=0):
    """held by its handle: the fist closes round the middle of the grip, the case hangs straight down from it"""
    w, d, h = size
    b = HANGL if side < 0 else HANGR
    V, Q = box((-d / 2, -w / 2, -.085 - h), (d / 2, w / 2, -.085), .014, .014, soft=.0015, seed=seed, puff=.006)
    cc = np.broadcast_to(np.asarray(col, float), (len(V), 3)).copy()
    cc[np.abs(V[:, 2] + .085 + h * .30) < .004] *= .4                      # edge of the flap
    r = [part(V, Q, b, "leather", cc, V[:, [1, 2]])]
    v, q = tube([(0, -.075, -.088), (0, -.070, -.045), (0, -.050, -.018), (0, 0, -.010), (0, .050, -.018), (0, .070, -.045), (0, .075, -.088)], [.006, .007, .009, .0100, .009, .007, .006], 8)
    r.append(part(v, q, b, "leather", np.asarray(col) * .7))
    for y in (-.11, .11):
        v, q = box((side * d / 2 - .003, y - .012, -.085 - h * .42), (side * d / 2 + .004, y + .012, -.085 - h * .28), .003, .008)
        r.append(part(v, q, b, "metal", (.55, .42, .22)))
    return r


def handbag(p, side, col=(.05, .03, .02), seed=0, low=.52, size=(.26, .10, .19)):
    """on a strap over the shoulder"""
    H, S = p["H"], skeleton(p)
    w, d, h = size
    x = side * (.105 * H + .075)
    c = np.array([x, -.055, low * H])                                      # behind the hanging arm
    V, Q = box((-d / 2, -w / 2, -h / 2), (d / 2, w / 2, h / 2), .028, .012, soft=.003, seed=seed, puff=.012)
    W = np.zeros((len(V), ALL)); W[:, J["Hips"]] = .6; W[:, J["Spine"]] = .4
    cc = np.broadcast_to(np.asarray(col, float), (len(V), 3)).copy()
    out = [part(V + c, Q, 0, "leather", cc, V[:, [1, 2]], W=W)]
    out[0]["lie"] = ("body", (side, 0, 0))
    top = np.array([side * .070 * H, -.012 * H, .838 * H + .022])
    half = lambda s: [c + (0, s * w * .36, h * .4), c * .5 + top * .5 + (side * .045, s * .055, .04)]
    pts = np.array(half(-1) + [top + (side * .012, 0, .0)] + half(1)[::-1])            # one strap: up in front, over the shoulder, down behind
    s_ = np.linspace(0, 4, 37)
    P = np.stack([catmull(pts[:, i], s_) for i in range(3)], 1)
    v, q = tube(P, .0065, 6)
    t = np.clip((v[:, 2] - low * H) / (.3 * H), 0, 1)
    W = np.zeros((len(v), ALL)); W[:, J["Spine1"]] = t; W[:, J["Hips"]] = 1 - t
    out.append(part(v, q, 0, "leather", np.asarray(col) * .8, W=W))
    out[-1]["lie"] = ("strap", 6)
    return out


def crossbag(p, side, col=(.04, .04, .045), seed=0):
    H = p["H"]
    c = np.array([side * (.10 * H + .055), -.045, .50 * H])
    V, Q = box((-.05, -.15, -.12), (.05, .15, .12), .03, .012, soft=.004, seed=seed, puff=.012)
    W = np.zeros((len(V), ALL)); W[:, J["Hips"]] = 1
    out = [part(V + c, Q, 0, "nylon", col, V[:, [1, 2]], W=W)]
    out[0]["lie"] = ("body", (side, 0, 0))
    s = side
    e = .040
    pts = [c + (0, -.10, .11), (s * .055 * H, -.060 * H - e, .66 * H), (-s * .03 * H, -.050 * H - e, .80 * H), (-s * .058 * H, -.006 * H, .845 * H + .6 * e), (-s * .040 * H, .050 * H + e, .78 * H), (s * .03 * H, .066 * H + e, .66 * H), c + (0, .10, .11)]
    v, q = ribbon(pts, .019, .004, n=7)
    t = np.clip((v[:, 2] - .5 * H) / (.2 * H), 0, 1)
    W = np.zeros((len(v), ALL)); W[:, J["Spine1"]] = t; W[:, J["Hips"]] = 1 - t
    out.append(part(v, q, 0, "nylon", np.asarray(col) * .8, W=W))
    out[-1]["lie"] = ("strap", 4)
    a = press(v, .024)
    out[-1]["press"] = a[a[:, 2] > .60 * H]
    return out


def phone(p, side, hold, screen=True, case=(.02, .02, .022), wide=False, at=(.098, .004, -.022)):
    """lies in the palm, screen away from the palm"""
    k = .108 * p["H"] / .19
    w, h, t = .037, .076, .0042
    V, Q = box((-w, -h, -t), (w, h, t), .003, .0042)
    f, th, b = hold                                                        # along the fingers, thumb side, back of the hand
    ax = (f, th) if wide else (th, f)                                      # short side, long side
    c = middle("photo" if "photo" in GRIP else "phone", np.array(at) * k, hold)
    if GRIP:                                                           # the new hands have the long side towards the thumb
        ax = (f, th)
    R = np.stack([ax[0], ax[1], -b], 1)
    if np.linalg.det(R) < 0:
        Q = Q[:, ::-1]
    out = [part(in_hand(p, side, V @ R.T + c, hold), Q if side > 0 else Q, hand_bone(side), "plastic", case)]
    s = np.array([[-w * .93, -h * .96, t + .0006], [w * .93, -h * .96, t + .0006], [w * .93, h * .96, t + .0006], [-w * .93, h * .96, t + .0006]])
    q = np.array([[0, 1, 2, 3]])
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]])
    out.append(part(in_hand(p, side, s @ R.T + c, hold), q, hand_bone(side), "screen" if screen else "plastic", (.75, .82, 1.0) if screen else (.01, .01, .01), uv))
    return out


def cup(p, side, hold, col=(.75, .72, .66)):
    k = .108 * p["H"] / .19
    c = middle("cup", np.array([.092, 0, -.044]) * k, hold)
    V, Q = lathe([(0, -.05), (.027, -.05), (.029, -.048), (.038, .052), (.041, .054), (.041, .060), (.037, .066), (0, .067)], 16)
    cc = np.where(V[:, 2:3] > .050, np.array([.03, .02, .016]), np.asarray(col, float))
    m = np.abs(V[:, 2]) < .02
    return [part(in_hand(p, side, V + c, hold), Q, hand_bone(side), "paper", cc)]


def cane(p, side, col=(.03, .015, .008)):
    b = HANGL if side < 0 else HANGR
    v, q = tube([(0, .06, -.70), (0, .012, -.10), (0, 0, -.01), (0, -.03, .012), (0, -.07, .010), (0, -.085, -.012)], [.009, .010, .011, .012, .012, .010], 8)
    return [part(v, q, b, "wood", col)]


def suitcase(side, col=(.05, .06, .09), seed=0, size=(.40, .25, .60), at=None):
    """pulled behind on two wheels, tilted"""
    w, d, h = size
    n = 0

    def f(X):
        q = np.abs(X - (0, 0, h / 2)) - np.array([w / 2, d / 2, h / 2]) + .045
        dd = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - .045
        rib = .004 * np.clip(np.sin(X[:, 0] * 2 * np.pi / .055) * 2.5, -1, 1) * (np.abs(X[:, 1]) > d / 2 - .03) * (np.abs(X[:, 0]) < w / 2 - .05) * (np.abs(X[:, 2] - h / 2) < h / 2 - .06)
        return dd - rib + .003 * (np.abs(X[:, 1]) < .004)
    V, Q = nets(f, (-w / 2 - .02, -d / 2 - .02, -.02), (w / 2 + .02, d / 2 + .02, h + .02), .011, 2)
    a = np.radians(38)
    R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
    o = np.array(at if at is not None else (side * .24, -.92, .0))
    put = lambda X: (X - (0, -d / 2, -.045)) @ R.T + o + (0, 0, .045)
    out = [part(put(V), Q, WALK, "plastic", col)]
    for x in (-w * .38, w * .38):
        v, q = tube([(x - .012, -d / 2 + .02, -.012), (x + .012, -d / 2 + .02, -.012)], .040, 14)
        out.append(part(put(v), q, WALK, "rubber", (.015, .015, .016)))
    hh = h + .42
    for x in (-.075, .075):
        v, q = tube([(x, -.07, h - .02), (x, -.07, hh)], .007, 6)
        out.append(part(put(v), q, WALK, "metal", (.35, .35, .36)))
    v, q = tube([(-.09, -.07, hh), (.09, -.07, hh)], .013, 8)
    out.append(part(put(v), q, WALK, "plastic", (.02, .02, .02)))
    grip = put(np.array([[0, -.07, hh]]))[0]
    return out, grip


def glasses(p, col=(.01, .01, .012)):
    from people.wear import on_head
    o, hs = on_head(p)
    o = o - np.array([0, .012, 0]) * hs
    out = []
    for s in (-1, 1):
        a = np.linspace(0, 2 * np.pi, 15)[:-1]
        P = np.stack([s * .031 + .0225 * np.cos(a), .1035 - .10 * (.0225 * np.cos(a) * s) ** 1 * 1.0, .006 + .0185 * np.sin(a)], 1)
        v, q = tube(P * hs + o, .0017 * hs, 5, closed=True)
        out.append(part(v, q, J["Head"], "plastic", col))
        v, q = tube(np.array([(s * .053, .098, .010), (s * .073, .050, .010), (s * .080, .000, .008)]) * hs + o, .0016 * hs, 5)
        out.append(part(v, q, J["Head"], "plastic", col))
    v, q = tube(np.array([(-.009, .106, .009), (0, .108, .011), (.009, .106, .009)]) * hs + o, .0016 * hs, 5)
    out.append(part(v, q, J["Head"], "plastic", col))
    return out


def pulled(p, at):
    """suitcase whose handle lies in the hand that is held at `at` (parts of the height from the chest)"""
    H = p["H"]
    S = skeleton(p)
    hand = S[J["Spine1"]] + np.array(at) * H + np.array([0, -.045, -.075])
    _, g = suitcase(1, at=(0, 0, 0))
    a, _ = suitcase(1, col=(.05, .06, .09), at=(hand[0] - g[0], hand[1] - g[1], 0))
    return a


def ring(c, r, t, axis_="x", n=36, k=7):
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    P = np.stack([np.zeros(n), r * np.cos(a), r * np.sin(a)], 1) if axis_ == "x" else np.stack([r * np.cos(a), r * np.sin(a), np.zeros(n)], 1)
    return tube(P + np.asarray(c), t, k, closed=True)


def wheelchair():
    out = []
    A = lambda vq, mat, col: out.append(part(vq[0], vq[1], WALK, mat, col))
    for s in (-1, 1):
        x = s * .30
        A(ring((x, -.12, .305), .295, .013), "rubber", (.016, .016, .017))
        A(ring((x + s * .022, -.12, .305), .250, .008), "metal", (.45, .45, .46))
        for i in range(12):
            a = i / 12 * 2 * np.pi
            A(tube([(x, -.12, .305), (x, -.12 + .285 * np.cos(a), .305 + .285 * np.sin(a))], .0013, 4), "metal", (.4, .4, .4))
        A(tube([(x - .02, -.12, .305), (x + .02, -.12, .305)], .028, 10), "metal", (.3, .3, .3))
        A(ring((s * .24, .33, .075), .062, .013, n=20), "rubber", (.02, .02, .02))
        k = s * .235
        A(tube([(k, .33, .08), (k, .33, .30), (k, .30, .46), (k, -.30, .44), (k, -.36, .98), (k, -.44, 1.0)], .012, 8), "metal", (.06, .06, .065))
        A(tube([(k, .30, .46), (k, .46, .30), (k * .6, .50, .12)], .012, 8), "metal", (.06, .06, .065))
        A(tube([(k, .16, .46), (k, .17, .68), (k, -.32, .69)], .012, 8), "metal", (.06, .06, .065))
        A(box((k - .028, -.20, .685), (k + .028, .14, .715), .01, .014), "plastic", (.012, .012, .013))
        A(box((s * .14 - .07, .40, .095), (s * .14 + .07, .56, .115), .008, .014), "plastic", (.012, .012, .013))
        A(tube([(k, -.38, .985), (k, -.50, .985)], .017, 8), "plastic", (.012, .012, .013))
    A(box((-.225, -.34, .425), (.225, .16, .465), .018, .018, soft=.003), "nylon", (.012, .013, .02))
    A(box((-.225, -.375, .50), (.225, -.335, .96), .018, .018, soft=.004), "nylon", (.012, .013, .02))
    return out


def stroller(p):
    out = []
    A = lambda vq, mat, col: out.append(part(vq[0], vq[1], WALK, mat, col))
    y0 = .225 * p["H"] + .07
    zb = 1.02
    for s in (-1, 1):
        x = s * .26
        A(tube([(x * .85, y0, zb), (x, y0 + .14, zb - .10), (x, y0 + .62, .34), (x, y0 + .86, .14)], .012, 8), "metal", (.05, .05, .055))
        A(tube([(x, y0 + .50, .46), (x, y0 + .16, .15)], .012, 8), "metal", (.05, .05, .055))
        A(ring((x, y0 + .86, .115), .095, .022, n=26), "rubber", (.016, .016, .017))
        A(ring((x, y0 + .16, .135), .115, .022, n=26), "rubber", (.016, .016, .017))
        for q, r in ((y0 + .86, .115), (y0 + .16, .135)):
            A(tube([(x - .02, q, r), (x + .02, q, r)], r * .62, 14), "metal", (.25, .25, .26))
    A(tube([(-.225, y0, zb), (.225, y0, zb)], .016, 9), "plastic", (.014, .014, .015))
    P = Prims()
    P.add(0, (0, y0 + .36, .58), (0, y0 + .74, .50), (.20, .13), (.18, .11)); P.add(0, (0, y0 + .30, .60), (0, y0 + .22, .90), (.20, .08), (.19, .07))
    f = fld(P, .03)
    V, Q = nets(f, (-.26, y0 + .05, .32), (.26, y0 + .95, 1.05), .016, 2)
    A((V, Q), "nylon", (.018, .035, .04))
    n = 9
    a = np.linspace(.15, 2.0, 16)                                          # hood
    X = np.linspace(-1, 1, n)
    G = np.stack([np.stack([.215 * X, y0 + .32 + (.30 * np.cos(t) * -1 + .06) * np.ones(n) * -1 * 1.0 * np.sqrt(1 - .25 * X ** 2), .84 + .32 * np.sin(t) * np.sqrt(1 - .35 * X ** 2)], 1) for t in a])
    i, j = np.arange(15)[:, None], np.arange(n - 1)[None]
    q = np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j], -1).reshape(-1, 4)
    A((G.reshape(-1, 3), q), "nylon", (.018, .035, .04))
    A(box((-.20, y0 + .22, .20), (.20, y0 + .62, .34), .03, .02, soft=.006, puff=.01), "nylon", (.03, .03, .032))
    return out


def apron(p):
    H = p["H"]
    z, T = body.torso(p)
    n, m = 15, 26
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(.40, .715, m))
    a, b = np.interp(v * H, z, T[:, 0]) + .056, np.interp(v * H, z, T[:, 1]) + .078
    a, b = np.where(v < .53, np.interp(.53 * H, z, T[:, 0]) + .062, a), np.where(v < .53, np.interp(.53 * H, z, T[:, 1]) + .084 + (.53 - v) * .16, b)
    w = np.where(v > .60, .55, 1.0) * 1.15
    V = np.stack([a * np.sin(u * w), b * np.cos(u * w) + .004 * np.sin(u * 14 + v * 20), v * H], -1).reshape(-1, 3)
    i, j = np.arange(m - 1)[:, None], np.arange(n - 1)[None]
    q = np.stack([i * n + j + 1, i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1], -1).reshape(-1, 4)
    W = np.zeros((len(V), ALL)); t = np.clip((V[:, 2] / H - .52) / .14, 0, 1); W[:, J["Spine1"]] = t; W[:, J["Hips"]] = 1 - t
    return [part(V, q, 0, "cotton", (.50, .49, .46), V[:, [0, 2]], W=W, thick=.002)]
