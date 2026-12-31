"""The cat as something that moves. Everything that is made only once (where hairs grow, their colours, their shape, the mesh of the skin) is made in the crouching pose;
for a second t the muscles are placed (exact, quick) and the skin's small correction on top of them (slow: a distance field) is read from a track.
Track: at fixed seconds ("nodes") the way from the muscle to the skin for every hair and every point of the skin, in the space of its own muscle. It changes slowly, so straight lines
between the nodes are enough. q = "still": nodes on the disk (made by  ./W -m 5 -t 4 src/kitchen/track.py make still 1/4 5.8 11), the same for "move" and "draft"; what is missing is worked out when needed.
f(t) depends on t alone: nodes are at fixed seconds, all chance is drawn once with fixed seeds."""
import hashlib
import math
import os
import sys
import time

sys.path[:0] = [p for p in ("/root/worlds/src",) if p not in sys.path]
import numpy as np

from common import move
from kitchen import cat as C, motion
from kitchen.kit import *

A = np.array
HS = C.HS
DIR = "/root/worlds/cache/kitchen"
NODES = np.round(np.concatenate([np.arange(3.5, 6.9, .2), np.arange(6.9, 9.0, 1 / 30), np.arange(9.0, 9.5, 1 / 60), np.arange(9.5, 10.2, 1 / 120), np.arange(10.2, 10.9, 1 / 60), np.arange(10.9, 14.6, .05)]), 5)
EVERY = dict(still=1, draft=2, move=5)
THICK = dict(still=1.0, draft=1.3, move=1.9)
VOX = dict(still=.0017, draft=.0024, move=.0028)
ROOT = A([[-1, 0, 0, C.ORIGIN[0]], [0, -1, 0, C.ORIGIN[1]], [0, 0, 1, C.ORIGIN[2]], [0, 0, 0, 1.0]])
f4 = np.float32


def code(*names):
    """short name of the state of these functions: what is on the disk is only used if the code that made it is the same"""
    import inspect
    text = "".join(inspect.getsource(f) for f in names).replace(' + s * .037 * j.get("sway", 0.0)', "")       # the hips roll only in the wiggle: the body at rest and all steps made before stay right
    return hashlib.md5(text.encode() + repr((C.CROUCH, C.LENG, C.KIN, C.KTO, C.TOES, C.EYE, C.EAX, HS)).encode()).hexdigest()[:8]


# ---------------------------------------------------------------- muscles as seats
def turn(a, b):
    """shortest turn from direction a to direction b"""
    v, c = np.cross(a, b), float(a @ b)
    K = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / max(1 + c, 1e-6)


def seats(P, R):
    """every muscle: origin, frame that never flips, sizes, twist along it (neck: its far end turns with the head)"""
    n = len(P)
    o, F, S, B, tw, cone = np.zeros((n, 3)), np.zeros((n, 3, 3)), np.ones((n, 3)), np.zeros((n, 2)), np.zeros(n), np.zeros(n, bool)
    last = None
    for i, (g, reg, k, d) in enumerate(P):
        o[i] = d[0]
        if k == "ell":
            F[i], S[i] = d[1], d[2]
            continue
        cone[i] = True
        u = C.unit(d[1] - d[0])
        S[i, 0], B[i] = np.linalg.norm(d[1] - d[0]), (d[2], d[3])
        if g == "tail":
            last = C.frame_of(u) if last is None else turn(last[:, 0], u) @ last
            F[i] = last
        elif g == "head":
            F[i] = R @ C.frame_of(R.T @ u)
        else:
            F[i] = C.side_frame(u)
        if g == "neck":
            y = R[:, 1]
            tw[i] = math.atan2(y @ F[i][:, 2], y @ F[i][:, 1])
    return dict(o=o.astype(f4), F=F.astype(f4), S=S.astype(f4), B=B.astype(f4), tw=tw.astype(f4), cone=cone)


def local(s, idx, loc):
    """place of a root in the frame of its muscle, metres"""
    L = loc[:, :3] * s["S"][idx]
    m = np.nonzero(s["cone"][idx])[0]
    i, q = idx[m], loc[m]
    h, e = np.clip(q[:, 0], 0, 1), q[:, 3]
    r = s["B"][i, 0] + (s["B"][i, 1] - s["B"][i, 0]) * h
    c = np.sqrt(np.maximum(1 - e * e, 0)) * r
    a = s["tw"][i] * h
    ca, sa = np.cos(a), np.sin(a)
    L[m] = np.stack([q[:, 0] * s["S"][i, 0] + r * e, c * (q[:, 1] * ca - q[:, 2] * sa), c * (q[:, 1] * sa + q[:, 2] * ca)], 1)
    return L


def out(F, v):
    return np.matmul(F, v[..., None])[..., 0]


def back(F, v):
    return np.matmul(v[:, None], F)[:, 0]


# ---------------------------------------------------------------- the body at second t
_at = {}


def at(t):
    k = round(float(t), 6)
    if k not in _at:
        if len(_at) > 12:
            _at.pop(next(iter(_at)))
        j = C.pose(t)[0]
        P, R = C.muscles(j), C.head_frame(j)
        _at[k] = (j, P, R, A(j["head"]), seats(P, R))
    return _at[k]


def cuts(R, hd):
    return [(hd + R @ (A(C.EYE) * A([1, s, 1]) + C.unit(A(C.EAX) * A([1, s, 1])) * .0090) * HS, .0096 * HS, .0020) for s in (-1, 1)]


# a pose in which nothing touches anything: only for the mesh of the skin, so that legs and belly are not grown together
OPEN = dict(C.CROUCH, pel=(-.150, 0, .250), lum=(-.090, 0, .264), tho=(-.012, 0, .262), wit=(.050, 0, .262), nec=(.080, 0, .286), head=(.128, 0, .322), pitch=5, yaw=0, roll=0, sc=(.012, -.044),
            pawL=(.070, .066, .060), pawR=(.070, -.066, .060), pd=(1, 0, -.35), el=(-1, .3, -.2), blade=.036, toeL=(-.170, .070, .050), toeR=(-.170, -.070, .050), td=(1, 0, -.5), heel=58, kn=(1, .3, .1),
            tail=[(-.215, 0, .262), (-.249, 0, .262), (-.285, 0, .262), (-.331, 0, .262), (-.383, 0, .262), (-.441, 0, .262), (-.495, 0, .262), (-.533, 0, .262)])
THIN = ("head", "foreLt", "foreRt", "hindLt", "hindRt", "tail")


def restcode():
    return code(C.muscles, C.solve, C.Field, C.sd, C.smin, C.local_roots, C.coat, C.flow, C.blur, C.mouth_line, C.nose, C.nose_w, seats, local, rest) + hashlib.md5(repr(OPEN).encode()).hexdigest()[:4]


def rest():
    """all that is made once, at full number of hairs. Kept on the disk"""
    p = f"{DIR}/rest_{restcode()}.npz"
    if os.path.exists(p):
        return dict(np.load(p, allow_pickle=False))
    t0 = time.time()
    rs = np.random.RandomState(77)
    J = C.solve(C.CROUCH)
    P, R, hd = C.muscles(J), C.head_frame(J), A(J["head"])
    C.mouth_line(P, J)
    S = seats(P, R)
    F = C.Field(P, .0017, cuts(R, hd))
    group = np.array([p_[0] for p_ in P])
    idx, loc = C.local_roots(P, 1.25e6, rs)
    loc = loc.astype(f4)
    put = lambda i, l: (S["o"][i] + out(S["F"][i], local(S, i, l))).astype(float)
    X = put(idx, loc)
    keep = F.at(X) > np.where(np.isin(group[idx], THIN), -.0095, -.0185)
    idx, loc, X = idx[keep], loc[keep], X[keep]
    Y = X.copy()
    for _ in range(6):
        Y = Y - F.grad(Y) * np.clip(F.at(Y), -.005, .005)[:, None]
    lot, dn = rs.rand(len(Y)), np.zeros(len(Y))
    for o in (0, .5):
        k = np.floor(Y / .006 + o).astype(np.int64)
        k = k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791
        _, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        dn += cnt[inv] / 2
    keep = lot < np.median(dn) * .8 / np.maximum(dn, 1)
    idx, loc, X, Y = idx[keep], loc[keep], X[keep], Y[keep]
    col, tip, reg, under = C.coat(P, idx, X, J)
    X = Y
    ok = np.abs(F.at(X)) < .0012
    q = (X - hd) @ R / HS
    eyew, away = np.full(len(X), 1.0), np.zeros_like(X)
    for s in (-1, 1):                                                  # no hair on the eye, the lids, the mirror of the nose
        a = C.unit(A(C.EAX) * A([1, s, 1]))
        d = q - A(C.EYE) * A([1, s, 1])
        h = d @ a
        w = d - h[:, None] * a
        ok &= ~((np.linalg.norm(w * A([1, 1, 1.12]), axis=1) < .0089) & (h > 0))
        l = np.where(h > -.002, np.linalg.norm(w, axis=1), 1.0)
        n_ = l < eyew
        eyew[n_], away[n_] = l[n_], (w[n_] / np.maximum(l[n_], 1e-6)[:, None])
    v = (q[:, 2] - C.NZ[0]) / (C.NZ[1] - C.NZ[0])
    ok &= ~((q[:, 0] > .034) & (v > .02) & (v < 1) & (np.abs(q[:, 1]) < C.nose_w(v) - .0002))
    ml = C.mouth(q)
    ok &= ml > .0005
    # toes and tail are rare in a random choice: mix the order, so that every 2nd or 5th hair is a fair sample
    o = np.random.RandomState(3).permutation(np.nonzero(ok)[0])
    X, idx, loc, col, tip, reg, ml, eyew, away = X[o], idx[o], loc[o], col[o], tip[o], reg[o], ml[o], eyew[o], away[o]
    eyew = np.where(np.isin(reg, ["skull", "cheek", "brow", "pad", "bridge", "nose"]), eyew, 1.0)
    N = F.grad(X, .003)
    away = away * (2.2 * C.ss(.0175, .0100, eyew))[:, None]            # in the space of the head
    n = len(X)
    L = np.array([C.LENG[r] for r in reg]) * (1 + .18 * fbm(X * 40, 2, 9)) * rs.uniform(.62, 1.12, n) * (.35 + .65 * C.ss(.0005, .0045, ml)) * (.42 + .58 * C.ss(.0090, .0200, eyew))
    lf = np.where(reg == "tail", .62, np.where(np.isin(reg, ["belly", "chest", "throat", "neck"]), .52, .40))
    lf = np.where(np.isin(reg, ["paw", "hock", "pad", "bridge", "skull", "brow", "nose"]), .36, lf)
    lf = np.where(np.isin(reg, ["toe", "pad", "bridge", "nose"]), .46, lf)
    # the shape of every hair in its own three directions: along the coat, across, away from the skin
    T = C.blur(X, C.flow(P, idx, X, reg, J) + away @ R.T, .006)
    T = T - N * (T * N).sum(1, keepdims=True)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    Bn = np.cross(N, T)
    W, W2 = (np.stack([fbm(X * f, oc, sd + a) for a in range(3)], -1) for f, oc, sd in ((95, 2, 3), (260, 1, 13)))
    D = .35 * W + .175 * W2 + rs.normal(0, .13, (n, 3))
    x, y = 1 + (D * T).sum(1), (D * Bn).sum(1)
    r = np.maximum(np.hypot(x, y), 1e-9)
    x, y = x / r, y / r
    li = np.clip(lf * (1 + .35 * W[:, 0] + rs.normal(0, .16, n)), .04, 1.4)
    k = 6
    H, G = np.zeros((n, k, 3)), np.zeros((n, k))
    H[:, 0, 2] = -np.minimum(.0006, L * .06)
    for i in range(1, k):
        u = (i - .5) / (k - 1)
        a = li * (1.35 - .85 * u)
        H[:, i] = H[:, i - 1] + np.stack([np.cos(a) * x, np.cos(a) * y, np.sin(a)], 1) * (L / (k - 1))[:, None]
        G[:, i] = G[:, i - 1] - .10 * u * L / (k - 1)
    cell = np.floor(X / .006 + 0).astype(np.int64)
    d = dict(idx=idx.astype(np.int16), loc=loc, col=col.astype(f4), tip=tip.astype(f4), H=H.astype(f4), G=G.astype(f4), away=away.astype(f4), X=X.astype(f4), thin=np.isin(group[idx], THIN), reg=reg.astype("U10"),
             rnd=rs.rand(n, k).astype(f4))
    # skin
    Jo = C.solve(OPEN)
    Po, Ro, ho = C.muscles(Jo), C.head_frame(Jo), A(Jo["head"])
    V, Fa = C.Field(Po, .0021, cuts(Ro, ho)).mesh()
    D = np.stack([C.sd(k_, d_, V.astype(f4)) for _, _, k_, d_ in Po], 1)
    near = np.argsort(D, 1)[:, :5]
    dd = np.take_along_axis(D, near, 1)
    w = np.exp(-np.clip(dd - dd[:, :1], 0, .1) / .0045)
    w = w * (dd < dd[:, :1] + .02)
    w = w / w.sum(1, keepdims=True)
    So = seats(Po, Ro)
    at_ = np.stack([back(So["F"][near[:, i]], (V - So["o"][near[:, i]]).astype(f4)) / So["S"][near[:, i]] for i in range(5)], 1)
    q = (V - ho) @ Ro / HS
    sc = np.tile(A([.050, .036, .028]), (len(V), 1))
    e = np.min([np.linalg.norm(q - A(C.EYE) * A([1, s, 1]), axis=1) for s in (-1, 1)], 0)
    sc[e < .0135] = (.006, .005, .005)
    sc[C.mouth(q) < .0014] = (.010, .007, .006)
    d.update(sF=Fa.astype(np.int32), sn=near.astype(np.int16), sw=w.astype(f4), sl=at_.astype(f4), sc=sc.astype(f4))
    # nose, in the space of the head
    v_, f_, c_ = C.nose(F, R, hd)
    d.update(nv=((v_ - hd) @ R).astype(f4), nf=f_.astype(np.int32), nc=c_.astype(f4))
    os.makedirs(DIR, exist_ok=True)
    np.savez(f"{p}.{os.getpid()}.npz", **d)
    os.replace(f"{p}.{os.getpid()}.npz", p)
    print(f"cat: rest made in {time.time() - t0:.0f} s, {n} hairs, skin {len(V)} points", flush=True)
    return d


class Cat:
    def __init__(s, q):
        s.q, D = q, rest()
        e = EVERY[q]
        for k in ("idx", "loc", "col", "tip", "H", "G", "away", "X", "thin", "reg", "rnd"):
            setattr(s, k, D[k][::e])
        s.idx = s.idx.astype(np.int64)
        s.D, s.sn = D, D["sn"].astype(np.int64)
        s.names = np.array([p[1] for p in C.muscles(C.solve(C.CROUCH))])
        s.cells()
        s.mem, s.done = {}, {}
        s.disk = f"{DIR}/track_{q}_{code(Cat.work, Cat.cells, Cat.skin0, C.Field, C.sd, C.smin, C.flow, C.muscles)}_{restcode()[:6]}"
        s.pf = np.isin(s.reg, ["tail", "back", "rump"]).astype(f4) * np.where(s.reg == "tail", 1.0, .75).astype(f4)

    def cells(s):
        """neighbours that share a direction of the coat: fixed once, in the crouching pose"""
        s.nb = []
        for o in (0, .33, .66):
            k = np.floor(s.X / .006 + o).astype(np.int64)
            k = k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791
            _, inv = np.unique(k, return_inverse=True)
            s.nb.append((inv, np.bincount(inv)))

    def skin0(s, S):
        x = 0
        for i in range(5):
            m = s.sn[:, i]
            x = x + s.D["sw"][:, i:i + 1] * (S["o"][m] + out(S["F"][m], s.D["sl"][:, i] * S["S"][m]))
        return x

    def work(s, t):
        """the slow part: from the muscles to the skin"""
        j, P, R, hd, S = at(t)
        F = C.Field(P, VOX[s.q], cuts(R, hd))
        f = S["F"][s.idx]
        X = X0 = (S["o"][s.idx] + out(f, local(S, s.idx, s.loc))).astype(float)
        a = np.where(s.thin, C.ss(-.0140, -.0096, F.at(X)), C.ss(-.0225, -.0186, F.at(X)))      # under another muscle there is no hair
        for _ in range(7):
            X = X - F.grad(X) * np.clip(F.at(X), -.004, .004)[:, None]
        a = a * C.ss(.0024, .0010, np.abs(F.at(X)))
        N = F.grad(X, .003)
        T = C.flow(P, s.idx, X, s.reg, j) + s.away @ R.T
        B = np.zeros_like(T)
        for inv, cnt in s.nb:
            for i in range(3):
                B[:, i] += (np.bincount(inv, T[:, i]) / cnt)[inv]
        T = B - N * (B * N).sum(1, keepdims=True)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        V = V0 = s.skin0(S).astype(float)
        dp = F.at(V)
        for _ in range(6):
            V = V - F.grad(V) * np.clip(F.at(V), -.004, .004)[:, None]
        w = C.ss(-.020, -.012, dp)[:, None]                             # points deep inside stay there
        V = V0 + (V - V0) * w - F.grad(V) * .0003
        fs = S["F"][s.sn[:, 0]]
        return dict(d=back(f, (X - X0).astype(f4)), N=back(f, N.astype(f4)), T=back(f, T.astype(f4)), a=a.astype(f4), v=back(fs, (V - V0).astype(f4)))

    def file(s, i):
        """name of a node: its pose. A changed second gets a new file, all others stay"""
        S = at(NODES[i])[4]
        h = hashlib.md5(b"".join(np.round(S[w].astype(float) * 2e4).astype(np.int32).tobytes() for w in ("o", "F", "S", "tw"))).hexdigest()[:8]
        return f"{s.disk}/{h}.npz"

    def node(s, i):
        if i in s.mem:
            return s.mem[i]
        p = s.file(i)
        if not os.path.exists(p):
            t0 = time.time()
            s.make(i)                                                  # kept for the other jobs
            print(f"cat: node {i} ({NODES[i]:.3f} s) made in {time.time() - t0:.1f} s", flush=True)
        z = np.load(p)
        r = dict(d=z["d"] * f4(1e-6), N=z["N"] * f4(1 / 32000), T=z["T"] * f4(1 / 32000), a=z["a"] * f4(1 / 255), v=z["v"] * f4(1e-6))
        if len(s.mem) > 5:
            s.mem.pop(next(iter(s.mem)))
        s.mem[i] = r
        return r

    def make(s, i):
        p = s.file(i)
        if os.path.exists(p):
            return False
        r = s.work(NODES[i])
        os.makedirs(s.disk, exist_ok=True)
        c = lambda x, k: np.clip(np.round(x * k), -32767, 32767).astype(np.int16)
        np.savez(f"{p}.{os.getpid()}.npz", d=c(r["d"], 1e6), N=c(r["N"], 32000), T=c(r["T"], 32000), a=np.round(r["a"] * 255).astype(np.uint8), v=c(r["v"], 1e6))
        os.replace(f"{p}.{os.getpid()}.npz", p)
        return True

    def both(s, t):
        """hair and skin at second t, in the space of the cat"""
        k = round(float(t), 6)
        if k in s.done:
            return s.done[k]
        i = int(np.clip(np.searchsorted(NODES, t, "right") - 1, 0, len(NODES) - 2))
        x = f4(np.clip((t - NODES[i]) / (NODES[i + 1] - NODES[i]), 0, 1))
        a, b = s.node(i), s.node(i + 1)
        g = {w: a[w] * (1 - x) + b[w] * x for w in a}
        S = at(t)[4]
        f = S["F"][s.idx]
        X = S["o"][s.idx] + out(f, local(S, s.idx, s.loc) + g["d"])
        N, T = out(f, g["N"]), out(f, g["T"])
        N /= np.maximum(np.sqrt((N * N).sum(1, keepdims=True)), 1e-6)
        T -= N * (T * N).sum(1, keepdims=True)
        T /= np.maximum(np.sqrt((T * T).sum(1, keepdims=True)), 1e-6)
        pf = motion.puff(t)
        if pf > 0:                                                    # the hair stands up
            w = (.75 * pf * s.pf)[:, None]
            T, N = T * np.cos(w) + N * np.sin(w), N * np.cos(w) - T * np.sin(w)
        M = np.stack([T, np.cross(N, T), N], 1)
        Q = np.matmul(s.H, M)
        Q[..., 2] += s.G
        Q = X[:, None] + Q * np.maximum(g["a"], .02)[:, None, None]
        y, z = Q[..., 1], Q[..., 2]                                    # nothing goes through the windowsill
        on = y < C.EDGE - .002
        z = np.where(on & (z < .0010), .0010 + .0006 * s.rnd, z)
        y = np.where(~on & (z < .004) & (y < C.EDGE + .0025), C.EDGE + .0025, y)
        Q = np.stack([Q[..., 0], y, z], -1)
        V = s.skin0(S) + out(S["F"][s.sn[:, 0]], g["v"])
        if len(s.done) > 7:
            s.done.pop(next(iter(s.done)))
        s.done[k] = (Q.reshape(-1, 3), V)
        return s.done[k]


# ---------------------------------------------------------------- what rides on the head and never changes its shape
def rot(ax, deg):
    a = math.radians(deg)
    x, y, z = C.unit(ax)
    K = A([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def M4(R, p):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, p
    return M


def head(t):
    _, _, R, hd, _ = at(t)
    return ROOT @ M4(R, hd)


def about(p, R):
    """turn round the point p"""
    return M4(R, A(p) - R @ A(p))


def ear_at(t, s):
    tu, fo = motion.ears(t, s)
    B = A([-.0070, s * .0215, .0170]) * HS
    return head(t) @ about(B, rot((1, 0, 0), -s * fo * .45) @ rot((0, 1, 0), -fo) @ rot((.10, s * .25, .96), s * tu))


def whisk_at(t, s):
    c = motion.HEARD
    f = float(motion.keys(t, [(motion.NOTICE, (0,)), (motion.NOTICE + .2, (9,)), (9.6, (10,)), (10.1, (2,)), (c + .02, (0,)), (c + .12, (-34,)), (c + .7, (-20,)), (c + 1.9, (0,)), (15.5, (0,))])[0]) + .8 * math.sin(t * 1.7 + s)
    return head(t) @ about(A([.036, s * .012, -.012]) * HS, rot((0, 0, 1), -s * f))


def eye_at(t, s):
    up, le = motion.look(t)
    a = rot((0, 0, 1), le) @ rot((0, 1, 0), -up) @ C.unit(A(C.LOOK) * A([1, s, 1]))
    M = C.frame_of(a, (0, 0, 1))
    return head(t) @ M4(np.stack([M[:, 1], M[:, 2], M[:, 0]], 1), A(C.EYE) * A([1, s, 1]) * HS)


def grid(n, m):
    i, k = (x.ravel() for x in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
    return np.stack([i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k], -1)


EAR = (.27, .100, .055)                                                # light through the skin of the ears: dark red-brown. At (.62, .22, .13), nearly bald, they were orange leather


def build(sc, t, q="draft"):
    t0 = time.time()
    K = Cat(q)
    if os.environ.get("KITCHEN_NODES"):                                # "9.5:10.2": the steps for these seconds before the first picture, so that nobody waits at the card for them; "10.2:9.5" from behind (two jobs meet)
        a_, b_ = (float(x) for x in os.environ["KITCHEN_NODES"].split(":"))
        N_ = [n for n in range(len(NODES)) if min(a_, b_) - .03 <= NODES[n] <= max(a_, b_) + .03]
        print(f"cat: {sum(K.make(n) for n in (N_ if a_ <= b_ else N_[::-1]))} new of {len(N_)} steps", flush=True)
    fat = THICK[q]
    J = C.solve(C.CROUCH)
    C.mouth_line(C.muscles(J), J)
    fm = C.hair_mat()
    root = empty("CAT", (0, 0, 0))
    names = []

    def rides(o, f):
        move.obj(o, f)
        names.append(o)
        return o
    fixed = lambda _t: ROOT
    # skin and coat
    sk = NT("CAT_SKIN")
    sm = sk.surf(sk.bsdf(Base_Color=sk.new("Attribute", None, attribute_name="skin").outputs[0], Roughness=.55))
    Q, V = K.both(t)
    o = mesh("cat_skin", V, K.D["sF"], sm, True, root, attrs={"skin": K.D["sc"]})
    rides(o, fixed), move.pts(o, lambda t: K.both(t)[1])
    o = C.strands("cat_fur", Q.reshape(-1, 6, 3), .000055 * fat, .000012 * fat, fm, root, K.col, K.tip)
    rides(o, fixed), move.pts(o, lambda t: K.both(t)[0])
    print("cat: hairs", len(K.idx), flush=True)
    nm = NT("CAT_NOSE")
    nm = nm.surf(nm.bsdf(Base_Color=nm.new("Attribute", None, attribute_name="skin").outputs[0], Roughness=.62, Normal=nm.bump(nm.noise(1500, 2), .00018)))
    rides(mesh("cat_nose", K.D["nv"], K.D["nf"], nm, True, root, attrs={"skin": K.D["nc"]}), head)
    em = NT("CAT_EAR")
    thin = em.sh("BsdfTranslucent", Color=EAR)
    es = em.surf(em.mixs(.62, em.sh("BsdfDiffuse", Color=(.125, .064, .046)), thin))
    J1 = dict(head=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0)
    I, O = np.eye(3), np.zeros(3)
    eye = C.eye_mat()
    few = dict(still=1, draft=2, move=3)[q]
    for s in (-1, 1):
        rs = np.random.RandomState(40 + s)
        E, EN, v, p, ax, op, wd = C.ear(J1, s)
        n, m = E.shape[:2]
        ride = lambda t, s=s: ear_at(t, s)
        rides(mesh("cat_ear", E.reshape(-1, 3), grid(n, m), es, True, root), ride)

        def on(vv, pp):
            a, b = vv * (n - 1), (pp + 1) / 2 * (m - 1)
            i0, k0 = np.clip(a.astype(int), 0, n - 2), np.clip(b.astype(int), 0, m - 2)
            fa, fb = (a - i0)[:, None], (b - k0)[:, None]
            f_ = lambda Z: (Z[i0, k0] * (1 - fa) + Z[i0 + 1, k0] * fa) * (1 - fb) + (Z[i0, k0 + 1] * (1 - fa) + Z[i0 + 1, k0 + 1] * fa) * fb
            return f_(E), f_(EN)

        def hairs(name, Q, c, tip, f):
            return rides(C.strands(name, Q, .00005 * fat, .000012 * fat, fm, root, c, tip), f)
        k_ = 30000 // few                                              # the back of the ear is fur, not skin
        vv, pp = 1 - np.sqrt(rs.rand(k_)), rs.uniform(-1, 1, k_)
        X_, N_ = on(vv, pp)
        thumb = C.ss(.55, .25, np.hypot((vv - .38) / .55, pp / .8))
        c_ = A([.045, .032, .024]) * (1 - thumb[:, None]) + A([.30, .21, .13]) * thumb[:, None]
        hairs("cat_ear_back", C.grow(X_, N_, np.tile(ax, (k_, 1)), rs.uniform(.0030, .0056, k_), np.full(k_, .30), rs, clump=.2), c_, np.full(k_, .4), ride)
        k_ = 15000 // few                                              # short down all over the inside
        vv, pp = 1 - np.sqrt(rs.rand(k_)), rs.uniform(-1, 1, k_)
        X_, N_ = on(vv, pp)
        hairs("cat_ear_down", C.grow(X_, -N_, np.tile(ax, (k_, 1)) + op * .3, rs.uniform(.0016, .0036, k_), np.full(k_, .42), rs, clump=.25), A([.21, .145, .098]) * rs.uniform(.6, 1.25, (k_, 1)), np.full(k_, .15), ride)
        k_ = 3600 // few
        vv, pp = rs.uniform(.02, .72, k_) ** 1.2, -s * (1 - .55 * rs.rand(k_) ** 1.6)
        pp = np.where(rs.rand(k_) < .25, -pp, pp)
        X_, N_ = on(vv, pp)
        D = ax * .75 + op * .55 - wd * np.sign(pp)[:, None] * .75
        hairs("cat_ear_in", C.grow(X_, -N_, D, rs.uniform(.007, .015, k_), np.full(k_, .55), rs, clump=.25), np.tile(A([.52, .43, .31]), (k_, 1)), np.zeros(k_), ride)
        k_ = 5600 // few
        vv, pp = rs.uniform(0, 1, k_), np.sign(rs.rand(k_) - .5) * rs.uniform(.90, .995, k_)
        X_, N_ = on(vv, pp)
        hairs("cat_ear_rim", C.grow(X_, N_, np.tile(ax, (k_, 1)) * .8 + wd * np.sign(pp)[:, None] * .5, rs.uniform(.0026, .0060, k_), rs.uniform(.10, .75, k_), rs, clump=.3), A([.15, .108, .075]) * rs.uniform(.5, 1.3, (k_, 1)), np.full(k_, .3), ride)
        # lids: their opening changes, their hair goes along
        k_ = 2600 // few
        f_ = C.lids(I, O, s)[1]
        i, a, b = rs.randint(0, len(f_), k_), rs.rand(k_, 1), rs.rand(k_, 1)
        ln = rs.uniform(.0020, .0034, k_)
        shut = lambda t: round(motion.lid(t), 4)
        memo = {}

        def lid(o, s=s, memo=memo):
            if o not in memo:
                if len(memo) > 4:
                    memo.pop(next(iter(memo)))
                memo[o] = C.lids(I, O, s, o=o)
            return memo[o]

        def fringe(o, i=i, a=a, b=b, ln=ln, s=s, f_=f_, lid=lid):
            v_, _, _, N_, T_, arc = lid(o)
            mix = lambda Z: (Z[f_[i, 0]] * (1 - a) + Z[f_[i, 1]] * a) * (1 - b) + (Z[f_[i, 3]] * (1 - a) + Z[f_[i, 2]] * a) * b
            ar = mix(arc[:, None])[:, 0]
            pal = .35 + .65 * C.ss(.0012, .0045, ar)
            there = C.ss(.0010, .0016, ar) * C.ss(.0119, .0111, ar)
            n = len(ar)
            N, T = mix(N_), mix(T_)
            Q = C.grow(mix(v_), N, T, ln * (.55 + .45 * pal) * np.maximum(there, .02), np.full(n, .50), np.random.RandomState(7), clump=.2)
            return Q, pal[:, None]
        v_, _, c_, *_ = lid(shut(t))
        o = rides(mesh("cat_lid", v_, f_, sm, True, root, attrs={"skin": c_}), head)
        move.pts(o, lambda t, lid=lid, shut=shut: lid(shut(t))[0])
        Q_, pal = fringe(.95)
        o = hairs("cat_lid_fur", fringe(shut(t))[0], A([.27, .195, .125]) * pal + A([.035, .026, .020]) * (1 - pal), np.full(k_, .2), head)
        move.pts(o, lambda t, fringe=fringe, shut=shut: fringe(shut(t))[0].reshape(-1, 3))
        prof = [(math.sin(a) * C.RE * HS, math.cos(a) * C.RE * HS + .0020 * math.exp(-(a / .45) ** 2)) for a in np.linspace(0, math.pi * .62, 26)]
        rides(lathe("cat_eye", prof, eye, 48, root), lambda t, s=s: eye_at(t, s))
        W = []
        for i in range(11):
            r_, c_ = i % 4, i // 4
            a = A([.0400 - .0042 * r_, s * (.0130 + .0008 * r_), -.0085 - .0034 * c_]) * HS
            d = C.unit([1.05 - .26 * r_ + rs.normal(0, .05), s * 1.0, .20 - .17 * c_ + rs.normal(0, .05)])
            L_, u = rs.uniform(.050, .074), np.linspace(0, 1, 9)[:, None]
            W.append(a + d * L_ * u + A([-.35, 0, -.35]) * L_ * .26 * u ** 2)
        for i in range(4):
            a, u = A([.026 - .003 * i, s * (.0105 + .002 * i), .0205]) * HS, np.linspace(0, 1, 9)[:, None]
            W.append(a + C.unit([.35, s * .35, 1]) * .032 * u + A([-.6, s * .3, -.2]) * .012 * u ** 2)

        def wm(name):
            w = NT(name)
            b_ = w.new("BsdfHairPrincipled", None, model="CHIANG", parametrization="COLOR")
            w.set(b_.inputs["Color"], (.86, .83, .78))
            w.set(b_.inputs["Roughness"], .2)
            return w.surf(b_)
        rides(C.strands("cat_whisker", A(W), .00016, .00003, once("WHISKER", wm), root), lambda t, s=s: whisk_at(t, s))
    print(f"cat: built in {time.time() - t0:.0f} s", flush=True)
    return root


def make(q, i, k, t0=0.0, t1=99.0):
    """nodes between two seconds, every k-th from the i-th on"""
    K = Cat(q)
    N = [n for n in range(len(NODES)) if NODES[max(n - 1, 0)] <= t1 and NODES[min(n + 1, len(NODES) - 1)] >= t0][i - 1::k]
    s0, new = time.time(), sum(K.make(n) for n in N)
    print(f"tracks {q} {i} of {k}: {new} new of {len(N)} in {time.time() - s0:.0f} s, {K.disk}", flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    make(a[1], *(int(x) for x in a[2].split("/")), *(float(x) for x in a[3:5]))
