"""A peace lily that has been forgotten: half of the leaves hang brown and curled. PLANT is an empty in the foot of the pot, it falls when the cat kicks it."""
import hashlib
import math
import os

import numpy as np

from common import move
from kitchen import motion
from kitchen.kit import *

PLACE = tuple(motion.PLACE)
CACHE = "/root/worlds/cache/kitchen"
KICK, CRASH = motion.KICK, motion.CRASH
D3 = np.array([*motion._d[:2], 0.0])                                    # direction of the kick
AX = np.cross([0, 0, 1.0], D3)                                         # it tips round this axis
FOOT = np.array(motion.PLACE)


def spin(ax, a):
    x, y, z = np.asarray(ax, float) / np.linalg.norm(ax)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def M4(R, p):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, p
    return M


TURN = spin((0, 0, 1), -.4)


def whole(t):
    """the pot while it is in one piece (4x4): tips over the edge of its foot, slides, falls"""
    a, s, z = motion.pot(min(t, CRASH))
    e = D3 * motion.FOOT
    R = spin(AX, a)
    return M4(R @ TURN, FOOT + e - R @ e + D3 * s + [0, 0, z])


def flat(n, v, w):
    """turn that brings direction n to v and then turns by w round it"""
    c = np.cross(n, v)
    l = np.linalg.norm(c)
    R = np.eye(3) if l < 1e-6 else spin(c, math.atan2(l, float(n @ v)))
    return spin(v, w) @ R


def axis_angle(R):
    a = math.acos(float(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(v) < 1e-6:
        v = np.array([1.0, 0, 0])
    return v / np.linalg.norm(v), a


def thrown(p0, R0, q, R1, T, up=0.0):
    """a piece that flies from p0 to its place q in T seconds, hops once and slides to rest. Turns on the way"""
    ax, an = axis_angle(R1 @ R0.T)
    vz = (q[2] - p0[2] + .5 * 9.81 * T * T) / T
    hop = .16 * T

    def f(t):
        x = max(t - CRASH, 0.0)
        e = 1 - math.exp(-x / (.55 * T))
        p = p0 + (q - p0) * e
        if x < T:
            p[2] = p0[2] + vz * x - 4.905 * x * x
        else:
            y = min((x - T) / (2 * hop), 1)
            p[2] = q[2] + 4.905 * hop * hop * 4 * y * (1 - y) * .5
        w = min(x / (T * 1.25), 1)
        w = w * (2 - w)
        rock = .10 * math.exp(-max(x - T, 0) * 9) * math.sin(max(x - T, 0) * 34)
        return M4(spin(ax, an * w) @ spin((1, .3, 0), rock) @ R0 if rock else spin(ax, an * w) @ R0, p)
    return f


def shards(mat, root):
    """the pot as pieces that fit together without a gap: a net over the whole wall and the bottom, its knots pushed about, cut along the net"""
    rs = np.random.RandomState(8)
    O = np.array([(0, .006), (.022, .006), (.040, .006), (.042, .008), (.0465, .040), (.0510, .070), (.0555, .098), (.0605, .0985), (.062, .100), (.0628, .112), (.0635, .124), (.0605, .1265)])
    I = np.array([(0, .014), (.020, .014), (.034, .014), (.036, .017), (.0405, .042), (.0450, .070), (.0495, .095), (.0510, .098), (.0555, .101), (.0565, .112), (.0575, .124), (.0605, .1265)])
    m, n = len(O), 72
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)[None] + rs.uniform(-.028, .028, (m, n))
    w = 1 + .004 * (np.sin(a * 2 + 1) + .6 * np.sin(a * 3 + 2.2))
    wall = lambda P: np.stack([P[:, :1] * np.cos(a) * w, P[:, :1] * np.sin(a) * w, np.repeat(P[:, 1:], n, 1)], -1)
    G = np.stack([wall(O), wall(I)], 0)                                # outside, inside
    c = G[0][:-1] + 0
    c = (c + np.roll(c, -1, 1) + G[0][1:] + np.roll(G[0][1:], -1, 1)) / 4
    seeds = np.array([(.05 * math.cos(b), .05 * math.sin(b), h) for b, h in ((.3, .10), (1.25, .055), (2.0, .115), (2.9, .05), (3.7, .108), (4.5, .06), (5.35, .11), (5.9, .035))] + [(.012, .01, .006)])
    d = np.linalg.norm((c[:, :, None] - seeds) * [1, 1, .85], axis=-1) + .006 * fbm(c.reshape(-1, 3) * 60, 3, 4).reshape(c.shape[:2])[..., None] * np.arange(len(seeds)) % .013
    of = d.argmin(-1)
    k1 = lambda k: (k + 1) % n
    out = []
    for q in range(len(seeds)):
        F = []
        for i, k in np.argwhere(of == q):
            p = lambda s, i, k: s * m * n + i * n + k % n
            if i:
                F += [(p(0, i, k), p(0, i, k + 1), p(0, i + 1, k + 1), p(0, i + 1, k)), (p(1, i, k), p(1, i + 1, k), p(1, i + 1, k + 1), p(1, i, k + 1))]
            else:
                F += [(p(0, 0, 0), p(0, 1, k + 1), p(0, 1, k)), (p(1, 0, 0), p(1, 1, k), p(1, 1, k + 1))]
            if of[i, (k + 1) % n] != q and i:
                F.append((p(0, i, k + 1), p(1, i, k + 1), p(1, i + 1, k + 1), p(0, i + 1, k + 1)))
            if of[i, (k - 1) % n] != q and i:
                F.append((p(0, i, k), p(0, i + 1, k), p(1, i + 1, k), p(1, i, k)))
            if i + 1 < m - 1 and of[i + 1, k] != q:
                F.append((p(0, i + 1, k), p(0, i + 1, k + 1), p(1, i + 1, k + 1), p(1, i + 1, k)))
            if i and of[i - 1, k] != q:
                F.append((p(0, i, k), p(1, i, k), p(1, i, k + 1), p(0, i, k + 1)))
        u, inv = np.unique(np.concatenate([np.array(f) for f in F]), return_inverse=True)
        it = iter(inv.tolist())
        F = [tuple(next(it) for _ in f) for f in F]
        V = G.reshape(-1, 3)[u]
        ob = mesh("pot_piece", V, F, mat, False, root)
        ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
        out.append((ob, V))
    return out


def leaf_mat():
    n = NT("LEAF")
    u, v, _ = n.sep(n.uv())                                            # u across -1..1 as 0..1, v along
    dry = n.new("Attribute", None, attribute_name="dry").outputs["Fac"]
    a = n.m1("ABSOLUTE", n.add(n.mul(u, 2), -1))
    ve = n.m1("FRACT", n.add(n.mul(v, 15), n.mul(a, -1.7)))
    vein = n.rng(n.m1("ABSOLUTE", n.add(ve, -.5)), .0, .16, 1, 0)
    mid = n.rng(a, .06, .02)
    g = n.mix(n.noise(9, 4, .6), (.022, .060, .012), (.045, .100, .020))
    g = n.mix(n.mul(vein, .35), g, (.09, .16, .04))
    g = n.mix(mid, g, (.14, .20, .06))
    y = n.mix(n.noise(14, 4, .6), (.34, .24, .045), (.24, .20, .04))
    b = n.mix(n.noise(30, 5, .7), (.085, .040, .016), (.20, .105, .045))
    e = n.add(dry, n.add(n.mul(n.m1("POWER", v, 2.2), .55), n.add(n.mul(n.m1("POWER", a, 3), .28), n.mul(n.add(n.noise(26, 5, .65), -.5), .5))))
    c = n.mix(n.rng(e, .50, .72), g, y)
    c = n.mix(n.rng(e, .74, .86), c, b)
    br = n.rng(e, .74, .86)
    h = n.add(n.mul(vein, -.6), n.mul(n.noise(120, 4), n.mul(br, 1.2)))
    p = n.bsdf(Base_Color=c, Roughness=n.mixf(br, .32, .75), Normal=n.bump(h, .0007))
    t = n.sh("BsdfTranslucent", Color=n.mix(1, c, (1.6, 1.7, 1.0), "MULTIPLY"))
    return n.surf(n.mixs(.30, p.outputs[0], t))


def pushed(place, w, n, frame):
    """the cat goes through the leaves: how far every leaf (with its stalk) has to bend round its root so that it stays outside of her. Worked out step by step once, 120 times a second, then kept
    on the disk; a leaf that is free again swings back within a tenth of a second. Gives the seconds and for each the turn of every leaf (rotation vector in the space of the pot)"""
    from kitchen import cat as C
    AT = np.arange(8.9, 10.6, 1 / 120)
    here = os.path.dirname(os.path.abspath(__file__))
    key = hashlib.md5(b"".join(open(f"{here}/{f}", "rb").read() for f in ("plant.py", "cat.py", "motion.py"))).hexdigest()[:10]
    f = f"{CACHE}/leaves_{key}.npy"
    if os.path.exists(f):
        return AT, np.load(f)
    own, gap = np.array([[-1.0, 0, 0], [0, -1, 0], [0, 0, 1]]), .012
    def free(t, E):
        """turns the leaves out of the cat of second t"""
        M = frame(t)
        root = M[:3, :3] @ [0, 0, .104] + M[:3, 3]
        mu = C.muscles(C.pose(t)[0]) if t < 10.2 else []
        P, K = [p[3] for p in mu], [p[2] for p in mu]
        ask = np.ones(n, bool)                                         # only a leaf that was turned has to be looked at again
        for _ in range(45 if P else 0):
            X = place(t, E)
            Y = ((X - C.ORIGIN) @ own).astype(np.float32)
            near = np.nonzero(ask[w] & (np.abs(Y - [-.15, 0, .15]).max(1) < .45))[0]
            D = np.full(len(X), 9.0)
            if len(near):
                D[near] = np.min([C.sd(k, p, Y[near]) for k, p in zip(K, P)], 0)
            hit = [i[D[i].argmin()] for i in (np.nonzero((w == q) & (D < gap))[0] for q in np.nonzero(ask)[0]) if len(i)]
            if not hit:
                break
            ask = np.isin(np.arange(n), w[hit])
            hit = np.array(hit)
            g = lambda d: np.min([C.sd(k, p, Y[hit] + d.astype(np.float32)) for k, p in zip(K, P)], 0)
            N = np.stack([g(d) - g(-d) for d in np.eye(3) * .001], 1) @ own.T
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            r = X[hit] - root
            v = np.cross(r, N * (gap + .001 - D[hit])[:, None]) / (r * r).sum(1, keepdims=True)
            E[w[hit]] += np.clip(v @ M[:3, :3], -.16, .16) * 1.15
        L = np.linalg.norm(E, axis=1, keepdims=True)
        return E * np.minimum(1, 1.5 / np.maximum(L, 1e-9))

    E, out = np.zeros((n, 3)), []
    for t in AT:
        E = free(t, E * math.exp(-1 / 120 / .09))
        out.append(E.copy())
    A = np.array(out)
    for r_, k_ in ((2, .25), (1, .15)):                                # smooth, then out of the cat once more: the smoothing alone pulls a stalk back into the tail
        for _ in range(r_):
            A[1:-1] = A[:-2] * k_ + A[1:-1] * (1 - 2 * k_) + A[2:] * k_
        for i in np.nonzero((AT > 9.55) & (AT < 10.2))[0]:
            A[i] = free(AT[i], A[i].copy())
    if os.path.isdir(os.path.dirname(f)):
        np.save(f"{f}.{os.getpid()}.npy", A)
        os.replace(f"{f}.{os.getpid()}.npy", f)
    return AT, A


def build(sc, t, q="draft"):
    """the cat's left hind foot hits the pot at 9.69: it tips over the edge of its foot, slides over the edge of the sill, breaks on the floor at CRASH"""
    root = empty("PLANT")
    n = NT("TERRACOTTA")
    at_ = n.new("Attribute", None, attribute_name="rest")
    n._c["o"] = n.new("Mix", {0: n.m1("GREATER_THAN", at_.outputs["Alpha"], .5), 4: n.new("TexCoord").outputs["Object"], 5: at_.outputs["Vector"]}, data_type="VECTOR").outputs[1]      # pieces: place in the whole pot
    x, y, z = n.sep(n.obj())
    c = n.mix(n.rng(n.noise(18, 5, .6), .3, .7), (.30, .115, .055), (.40, .175, .090))
    salt = n.mul(n.rng(n.add(n.noise(26, 6, .7, seed=2), n.mul(z, 1.6)), .56, .78), .8)
    c = n.mix(salt, c, (.52, .46, .38))
    c = n.mix(n.mul(n.rng(n.noise(12, 5, .7, seed=5), .55, .75), .5), c, (.09, .085, .05))
    tm = n.surf(n.bsdf(Base_Color=c, Roughness=.85, Normal=n.bump(n.add(n.noise(300, 3), n.mul(n.m1("SINE", n.mul(z, 900)), .3)), .0005)))
    Mc = whole(CRASH)
    hit = Mc[:3, 3] + Mc[:3, :3] @ np.array([0, 0, .06])
    hit[2] = 0
    rs = np.random.RandomState(12)
    for ob, V in shards(tm, root):
        c = V.mean(0)
        ob.data.vertices.foreach_set("co", (V - c).astype(np.float32).ravel())
        for v in ("tm",):                                              # the material looks at the place in the whole pot
            at = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", V.astype(np.float32).ravel())
        n_ = np.array([c[0], c[1], 0.0]) if np.hypot(c[0], c[1]) > .012 else np.array([0, 0, -1.0])
        n_ /= np.linalg.norm(n_)
        w0 = Mc[:3, :3] @ c + Mc[:3, 3]
        out = np.array([*(w0 - hit)[:2], 0])
        out = out / max(np.linalg.norm(out), 1e-6)
        q_ = hit + out * rs.uniform(.05, .20) + D3 * rs.uniform(-.03, .08) + np.array([*rs.normal(0, .03, 2), 0])
        R1 = flat(Mc[:3, :3] @ n_, np.array([rs.normal(0, .10), rs.normal(0, .10), 1.0 if rs.rand() < .7 else -1.0]), rs.uniform(-1.5, 1.5)) @ Mc[:3, :3]
        q_[2] = .0012 - ((V - c) @ R1.T)[:, 2].min()
        fly = thrown(w0, Mc[:3, :3], q_, R1, float(np.clip(.12 + .9 * w0[2] + rs.uniform(0, .08), .12, .30)))
        off = M4(np.eye(3), c)
        move.obj(ob, lambda t, off=off, fly=fly: whole(t) @ off if t <= CRASH else fly(t))

    def dish(t):                                                       # the saucer is dragged along for three centimetres, tips up a little and comes to rest
        k = max(t - KICK, 0.0)
        return M4(spin((0, 0, 1), .5 * (1 - math.exp(-k / .09))) @ spin(AX, .16 * math.exp(-k * 7) * abs(math.sin(k * 26))), FOOT + D3 * .030 * (1 - math.exp(-k / .06)) + [0, 0, .069 * .16 * math.exp(-k * 7) * abs(math.sin(k * 26))])
    move.obj(lathe("saucer", [(0, .0), (.058, .0), (.064, .004), (.069, .017), (.0665, .0175), (.061, .007), (0, .0055)], tm, 64, root), dish)
    s = NT("SOIL")
    so = s.surf(s.bsdf(Base_Color=s.mix(s.rng(s.noise(160, 5, .7), .4, .65), (.030, .019, .012), (.13, .095, .062)), Roughness=.95))
    keep_ = rs
    rs = np.random.RandomState(31)
    a = np.linspace(0, 6.2832, 41)[:-1]
    V, F = [(0, 0, .108)], []
    for i, r in enumerate(np.linspace(.004, .054, 14)):
        for b in a:
            V.append((r * math.cos(b), r * math.sin(b), .106 + rs.uniform(-.0022, .0022) - .006 * (r / .054) ** 6))
    F += [(0, 1 + i, 1 + (i + 1) % 40) for i in range(40)]
    F += [(1 + r * 40 + i, 1 + (r + 1) * 40 + i, 1 + (r + 1) * 40 + (i + 1) % 40, 1 + r * 40 + (i + 1) % 40) for r in range(13) for i in range(40)]
    leaf_, rs = rs, keep_
    # below the surface the earth fills the pot: when that breaks it becomes a heap, crumbs fly
    V = np.array(V)
    lo = V * [.66, .66, 0] + [0, 0, .0165]
    k_ = len(V)
    F = F + [tuple(k_ + i for i in f[::-1]) for f in F] + [(521 + i, k_ + 521 + i, k_ + 521 + (i + 1) % 40, 521 + (i + 1) % 40) for i in range(40)]
    B = np.vstack([V, lo])
    ro, an = np.hypot(B[:, 0], B[:, 1]) / .054, np.arctan2(B[:, 1], B[:, 0])
    wide = .115 * (1 + .22 * np.sin(an * 2 + 1) + .16 * np.sin(an * 3 + 2) + .10 * np.sin(an * 7))
    nz = fbm(np.stack([B[:, 0] * 9, B[:, 1] * 9, B[:, 2] * 0], -1) * 6, 4, 3)
    up = np.r_[np.ones(k_, bool), np.zeros(k_, bool)]
    r_ = np.where(up, ro, ro / .66).clip(0, 1)
    heap = np.stack([np.cos(an) * r_ * wide, np.sin(an) * r_ * wide, np.where(up, .046 * (1 - r_ ** 1.5) ** 1.3 * (1 + .5 * nz) + .0015, .0004)], -1) + hit + D3 * .02

    def earth(t):
        M = whole(t)
        P = B @ M[:3, :3].T + M[:3, 3]
        x = max(t - CRASH, 0.0)
        if x > 0:
            e = 1 - np.exp(-x / (.045 + .05 * r_))[:, None]
            e = np.minimum(e * 1.02, 1)
            P = P * (1 - e) + heap * e
            P[:, 2] = np.maximum(P[:, 2], .0004)
        return P
    move.pts(mesh("soil", earth(t), F, so, True, root), earth)
    nc = 260
    cu = np.array([(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1), (.2, 1.3, -.2), (-.3, -.2, 1.4)]) * .55
    tet = [(0, 4, 5), (1, 5, 4), (0, 5, 3), (1, 3, 5), (0, 3, 4), (2, 4, 3), (1, 4, 2), (1, 2, 3)]
    sz = np.exp(rs.normal(math.log(.0024), .5, nc)).clip(.0010, .0075)
    sh = cu[None] * sz[:, None, None] * rs.uniform(.6, 1.3, (nc, 6, 3))
    st_ = np.stack([rs.uniform(-.026, .026, nc), rs.uniform(-.026, .026, nc), rs.uniform(.035, .092, nc)], -1)       # they wait inside the earth
    ag = rs.uniform(0, 6.283, nc)
    en = hit + D3 * .02 + np.stack([np.cos(ag), np.sin(ag), 0 * ag], -1) * (rs.rand(nc) ** 1.6 * .38 + .04)[:, None]
    en[:, 2] = sz * .45
    Tc = rs.uniform(.08, .32, nc)
    s0 = st_ @ Mc[:3, :3].T + Mc[:3, 3]
    vz = (en[:, 2] - s0[:, 2] + 4.905 * Tc ** 2) / Tc

    def crumbs(t):
        if t <= CRASH:
            M = whole(t)
            P = st_ @ M[:3, :3].T + M[:3, 3]
        else:
            x = t - CRASH
            P = s0 + (en - s0) * (1 - np.exp(-x / (.06 + .6 * Tc)))[:, None]
            P[:, 2] = np.maximum(np.where(x < Tc, s0[:, 2] + vz * x - 4.905 * x * x, en[:, 2]), en[:, 2])
        return (P[:, None] + sh).reshape(-1, 3)
    move.pts(mesh("crumbs", crumbs(t), (np.array(tet)[None] + 6 * np.arange(nc)[:, None, None]).reshape(-1, 3), so, False, root), crumbs)
    rs = leaf_
    lm = leaf_mat()
    st = NT("STALK_L")
    sm = st.surf(st.bsdf(Base_Color=st.mix(st.noise(20, 3), (.055, .11, .025), (.16, .13, .045)), Roughness=.4))
    VV, FF, UV, DR, stalks = [], [], [], [], []
    nl = 27
    for i in range(nl):
        az = i * 2.39996 + rs.normal(0, .25)
        dead = (i * 7 % nl) / nl < .50
        dry = rs.uniform(.55, .95) if dead else rs.uniform(-.35, .22)
        L = rs.uniform(.085, .15) * (.88 if dead else 1)
        W = L * rs.uniform(.15, .20) * (.62 if dead else 1)
        d = np.array([math.cos(az), math.sin(az), 0])
        # room on the sill is small: leaves towards the glass and towards the cat stay steep
        lim = .35 if d[1] > .2 else .62 if d[0] < -.4 else 1.0
        reach = rs.uniform(.05, .15) * lim
        top = rs.uniform(.15, .27) if not dead else rs.uniform(.06, .17)
        p0 = np.array([d[0] * rs.uniform(0, .02), d[1] * rs.uniform(0, .02), .104])
        p1 = p0 + d * reach * .3 + (0, 0, top * .75)
        p2 = p0 + d * reach + (0, 0, top)
        drp = rs.uniform(.3, .9) if not dead else rs.uniform(1.5, 2.1)      # how far the blade turns down
        path = smoothpath([p0, p1, p2], 8)
        stalks.append(sweep(path, np.linspace(.0024, .0014, 5), 7))
        m, w = 26, 11
        v = np.linspace(0, 1, m)
        el0 = math.atan2(p2[2] - p1[2], np.linalg.norm((p2 - p1)[:2]))
        ang = el0 - drp * np.clip(v * 1.6, 0, 1) ** 1.1 - (.8 * v ** 2 if dead else 0)
        ang = np.maximum(ang, -1.5)
        tw = rs.normal(0, .5) + (rs.normal(0, 1.2) * v if dead else rs.normal(0, .3) * v)
        T = np.outer(np.cos(ang), d) + np.outer(np.sin(ang), [0, 0, 1])
        C = p2 + np.vstack([[0, 0, 0], np.cumsum((T[1:] + T[:-1]) / 2, 0) * L / (m - 1)])
        S0 = np.array([-d[1], d[0], 0])
        up = np.cross(T, S0)
        up *= np.sign(up[:, 2:3] + 1e-6)
        S = S0 * np.cos(tw)[:, None] + up * np.sin(tw)[:, None]
        U = np.cross(S, T) if (np.cross(S, T)[0, 2] > 0) else np.cross(T, S)
        wd = W * np.sin(np.pi * np.clip(v, 0, 1) ** .78) ** .85 * (1 - .35 * v) * 1.35 + .0006
        a_ = np.linspace(-1, 1, w)
        fold = rs.uniform(.25, .5) if not dead else rs.uniform(1.1, 2.2)
        x_ = np.sin(a_[None] * fold) / fold
        z_ = (1 - np.cos(a_[None] * fold)) / fold
        rip = .10 * np.sin(v[:, None] * rs.uniform(14, 26) + a_[None] * 2 + i) * np.abs(a_[None]) ** 2 * (1.8 if dead else 1)
        G = C[:, None] + S[:, None] * (wd[:, None] * x_)[..., None] + U[:, None] * (wd[:, None] * (z_ + rip))[..., None]
        k0 = len(VV) * 0 + sum(len(q) for q in VV)
        VV.append(G.reshape(-1, 3))
        ii, jj = np.meshgrid(np.arange(m - 1), np.arange(w - 1), indexing="ij")
        q_ = (ii * w + jj).ravel() + k0
        FF.append(np.stack([q_, q_ + 1, q_ + w + 1, q_ + w], -1))
        UV.append(np.stack(np.broadcast_arrays((a_[None] + 1) / 2, v[:, None]), -1).reshape(-1, 2))
        DR.append(np.full(m * w, dry))
    G = np.vstack(VV)
    r = np.hypot(G[:, 0], G[:, 1])                                       # hanging leaves lie on the outside of the pot
    low = G[:, 2] < .130
    f = np.where(low & (r < .067), .067 / np.maximum(r, 1e-6), 1)
    G[:, :2] *= f[:, None]
    # every leaf bends in its own time: it stays behind when the pot is kicked, is blown up while it falls, is thrown down when the pot breaks
    r2 = np.random.RandomState(5)
    own = r2.uniform(.75, 1.3, (nl + 1, 3))
    who = np.repeat(np.arange(nl), 26 * 11)

    def swing(t, w):
        """(round the axis of the kick, round the kick) of leaf w, radians"""
        o = own[w]
        k, c = max(t - KICK, 0.0), max(t - CRASH, 0.0)
        s1 = np.exp(-k * 5 * o[:, 0]) * np.sin(2 * math.pi * 3.1 * o[:, 1] * k) * (1 - math.exp(-k / .035))
        a = -.34 * s1 * o[:, 2]
        b = .22 * (o[:, 2] - 1) * 3 * s1
        if c > 0:
            z = 1 - np.exp(-c * 13 * o[:, 0]) * np.cos(2 * math.pi * 3.0 * o[:, 1] * c)
            a = a + .30 * o[:, 2] * z
            b = b + .9 * (o[:, 1] - 1) * z
        return a, b

    def lie(t):
        """the root ball after the pot broke: comes to rest on its side in the heap"""
        M = whole(t)
        x = t - CRASH
        if x <= 0:
            return M
        e = 1 - math.exp(-x / .11) * math.cos(x * 9)
        a0 = motion.pot(CRASH)[0]
        R = spin(AX, a0 + (1.75 - a0) * e) @ TURN
        p = M[:3, 3] * (1 - e) + (hit + D3 * -.035 + [0, 0, .044]) * e
        return M4(R, p)
    ax1, ax2 = TURN.T @ AX, TURN.T @ D3

    def bend(P, w, t, e=None):
        a, b = swing(t, w)
        h = np.clip((P[:, 2] - .100) / .16, 0, 1.6) + np.clip(np.hypot(P[:, 0], P[:, 1]) / .16, 0, 1) * .5
        Q = P - [0, 0, .104]
        for ax, an in ((ax1, a * h), (ax2, b * h)):
            c, s_ = np.cos(an)[:, None], np.sin(an)[:, None]
            Q = Q * c + np.cross(ax, Q) * s_ + ax * (Q @ ax)[:, None] * (1 - c)
        e = (away(t) if e is None else e)[w] * np.minimum(h, 1.0)[:, None]        # out of the way of the cat
        an = np.sqrt((e * e).sum(1))
        i = np.nonzero(an > 1e-5)[0]
        if len(i):
            ax, c, s_ = e[i] / an[i, None], np.cos(an[i])[:, None], np.sin(an[i])[:, None]
            Q[i] = Q[i] * c + np.cross(ax, Q[i]) * s_ + ax * (Q[i] * ax).sum(1, keepdims=True) * (1 - c)
        M = lie(t)
        Q = (Q + [0, 0, .104]) @ M[:3, :3].T + M[:3, 3]
        lo = .0015 + .0010 * (w % 7)                                    # the floor bends the leaves up, first those that arrive first
        z = Q[:, 2] - lo
        Q[:, 2] = lo + np.where(z > .02, z, .02 * np.exp(np.clip((z - .02) / .02, -9, 0)))
        return Q
    who2 = np.concatenate([np.full(len(v), i) for i, (v, _) in enumerate(stalks)])
    SV = np.asarray(join(stalks)[0], float)
    P = smoothpath([(.005, 0, .104), (.012, -.012, .24), (.030, -.030, .345), (.058, -.045, .372)], 7)      # the dead flower
    FV, FF_ = sweep(P, [.0019, .0014, .0011], 7)
    FV = np.asarray(FV, float)
    allP, allw = np.vstack([G, SV, FV]), np.concatenate([who, who2, np.full(len(FV), nl)])
    # the pot stands with its back in the casing: leaves that nobody can see there would come out of the wall when it falls. They wait under the earth for ever
    R_ = np.vstack([G, SV]) @ TURN.T + FOOT
    inside = ((R_[:, 0] > .775) & (R_[:, 1] > .426)) | ((R_[:, 0] > .79) & (R_[:, 1] > .449))
    gone = [i for i in range(nl) if inside[:len(G)][who == i].mean() > .90]
    G[np.isin(who, gone)] = SV[np.isin(who2, gone)] = (0, 0, .092)
    print("plant:", len(gone), "of", nl, "leaves are inside the wall and left out; seen part of the others", [round(float(1 - inside[:len(G)][who == i].mean()), 2) for i in range(nl) if i not in gone], flush=True)
    allP = np.vstack([G, SV, FV])
    AT, AE = pushed(lambda t, e: bend(allP, allw, t, e), allw, nl + 1, lie)

    def away(t):
        x = float(np.clip((t - AT[0]) * 120, 0, len(AT) - 1.001))
        i = int(x)
        return AE[i] * (1 - x + i) + AE[i + 1] * (x - i)
    lf = lambda t: bend(G, who, t)
    move.pts(mesh("leaves", lf(t), np.vstack(FF), lm, True, root, uv=np.vstack(UV), attrs={"dry": np.concatenate(DR)}), lf)
    V, F = join(stalks)
    sf = lambda t: bend(SV, who2, t)
    move.pts(mesh("stalks", sf(t), F, sm, True, root), sf)
    F = FF_
    ff = lambda t: bend(FV, np.full(len(FV), nl), t)
    move.pts(mesh("flower_stalk", ff(t), F, sm, True, root), ff)
    o = lathe("flower", [(0, 0), (.0035, .004), (.0042, .018), (.003, .034), (0, .038)], so, 14, root)
    W = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", W)
    W = W.reshape(-1, 3) @ (spin((0, 1, 0), 1.9) @ spin((1, 0, 0), .5)).T + P[-1]
    fl = lambda t: bend(W, np.full(len(W), nl), t)
    move.pts(o, fl)
    return root
