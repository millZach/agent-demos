"""Mane, tail, eyes and army harness of 1913 for folk_horse.Horse (runs in Blender: uses its ray casting). Everything is made in the rest pose and hung on a bone, reins and hair in the final pose."""
import numpy as np, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import folk_horse as FH
from folk_human import unit, axang
_t = {}


def tree(v, F): return BVHTree.FromPolygons([tuple(p) for p in v.tolist()], [tuple(f) for f in np.asarray(F).tolist()] if hasattr(F, "tolist") else F)


def cast(T, o, d, far=3.):
    r = T.ray_cast(Vector(o), Vector(d), far); return (np.array(r[0]), np.array(r[1])) if r[0] is not None else (None, None)


def near(T, p): r = T.find_nearest(Vector(p)); return np.array(r[0]), np.array(r[1]), r[3]


def rest_tree():
    if "rest" not in _t: b = FH.base(); _t["rest"] = tree(b["v"], b["F"])
    return _t["rest"]


def smooth(P, n):
    """Catmull-Rom through the points, n samples"""
    P = np.asarray(P, float); q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.interp(np.linspace(0, L[-1], n), L, np.arange(len(P))); i = np.minimum(t.astype(int), len(P) - 2); u = (t - i)[:, None]; a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def outward(v, F):
    """turns the faces of a closed piece so that they look out"""
    v = np.asarray(v, float); c = v - v.mean(0); t = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); return F if np.einsum("ni,ni->", c[t[:, 0]], np.cross(c[t[:, 1]], c[t[:, 2]])) >= 0 else [list(f)[::-1] for f in F]


class Bag:
    """collects pieces: v, faces, material name, colour"""
    def __init__(s): s.v, s.F, s.m, s.c, s.n = [], [], [], [], 0
    def add(s, v, F, mat, col=1.): v = np.asarray(v, float); F = outward(v, F); s.v.append(v); s.F += [[int(i) + s.n for i in f] for f in F]; s.m += [mat] * len(F); s.c.append(np.broadcast_to(np.asarray(col, float), (len(v),))); s.n += len(v); return s
    def get(s): return np.concatenate(s.v), s.F, s.m, np.concatenate(s.c)
    def moved(s, G, h, p):
        for i, v in enumerate(s.v): s.v[i] = (v - h) @ G.T + p
        return s


def ribbon(P, N, w, th, closed=False, lift=.0):
    """flat strap along P with outward normals N"""
    P, N = np.asarray(P, float), unit(np.asarray(N, float)); T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not closed: T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T = unit(T); S = unit(np.cross(T, N)); N = np.cross(S, T); w = np.broadcast_to(np.asarray(w, float), (len(P),))[:, None] / 2; b = .25; e = th * .35
    ring = [P + S * w * 1 + N * (lift + e), P + S * (w - e) + N * (lift + th), P - S * (w - e) + N * (lift + th), P - S * w + N * (lift + e), P - S * (w - e) + N * lift, P + S * (w - e) + N * lift]; k = len(ring); V = np.stack(ring, 1).reshape(-1, 3); n = len(P); F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for a in range(k): c = (a + 1) % k; F.append([i * k + a, i * k + c, j * k + c, j * k + a])
    if not closed: F += [list(range(k))[::-1], [(n - 1) * k + a for a in range(k)]]
    return V, F


def tube(P, r, k=8, closed=False):
    P = np.asarray(P, float); n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not closed: T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T = unit(T); a = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); X = np.zeros_like(P); x = unit(np.cross(T[0], a))
    for i in range(n): x = unit(x - T[i] * (x @ T[i])); X[i] = x
    Y = np.cross(T, X); th = np.arange(k) * 2 * np.pi / k; r = np.broadcast_to(np.asarray(r, float), (n,)); V = (P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None])).reshape(-1, 3); F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; F += [[i * k + a, i * k + (a + 1) % k, j * k + (a + 1) % k, j * k + a] for a in range(k)]
    if not closed: F += [list(range(k))[::-1], [(n - 1) * k + a for a in range(k)]]
    return V, F


def ball(c, r, n=12, m=8, sq=(1, 1, 1)):
    th, ph = np.arange(n) * 2 * np.pi / n, np.linspace(0, np.pi, m + 1)[1:-1]; V = [np.array([0, 0, 1.])] + [np.array([np.sin(p) * np.cos(t), np.sin(p) * np.sin(t), np.cos(p)]) for p in ph for t in th] + [np.array([0, 0, -1.])]; F = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    for j in range(m - 2): F += [[1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n] for i in range(n)]
    e = 1 + (m - 1) * n; F += [[1 + (m - 2) * n + i, e, 1 + (m - 2) * n + (i + 1) % n] for i in range(n)]; return np.array(V) * r * np.array(sq) + c, F


def head_point(t, th, lift=0.):
    """point on the head: t along the face (0 poll, 1 muzzle), th degrees around it (0 face, 90 its left, 180 jaw)"""
    poll, muz, ax = FH.head_frame(); L = np.linalg.norm(muz - poll); up = unit(np.cross([1., 0, 0], ax)); up = up * np.sign(up[2]); c = poll + ax * t * L + up * np.interp(t, [-.1, .1, .3, .5, .7, .9], [.0, .02, -.03, -.03, -.02, -.035]); a = math.radians(th); d = up * math.cos(a) + np.array([1., 0, 0]) * math.sin(a); p, n = cast(rest_tree(), c + d * .45, -d)
    if p is None: p, n = c + d * .06, d
    return p + n * lift, unit(n + d * .3)


def headgear(bridle=True, lead=True):
    """bridle over halter, bit, eyes; hangs on the head bone"""
    B = Bag(); LEA = "leather"
    def path(pts, w, n=24, closed=False, lift=.001, th=.0032, mat=LEA, col=1.):
        q = [head_point(*p) for p in pts]; P, N = np.array([x[0] for x in q]), np.array([x[1] for x in q])
        if closed: P, N = np.vstack([P, P[:1]]), np.vstack([N, N[:1]])
        P, N = smooth(P, n + (1 if closed else 0)), unit(smooth(N, n + (1 if closed else 0)))
        if closed: P, N = P[:-1], N[:-1]
        for k in range(3): P = P * .5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * .25 if closed else np.vstack([P[:1], P[1:-1] * .5 + (P[:-2] + P[2:]) * .25, P[-1:]])
        for i in range(len(P)):
            c, m, _ = near(rest_tree(), P[i]); g = (P[i] - c) @ m
            if g < lift: P[i] = P[i] + m * (lift - g)
        B.add(*ribbon(P, N, w, th, closed), mat, col); return P
    for s in (1, -1):
        path([(.06, s * 48), (.12, s * 72), (.30, s * 88), (.48, s * 92), (.66, s * 92), (.80, s * 92), (.875, s * 90)], .022, 30); path([(.10, s * 60), (.20, s * 82), (.36, s * 100), (.52, s * 104), (.605, s * 100)], .024, 22, lift=.0045)          # cheek pieces of bridle and halter
        for t, a in ((.605, 100), (.15, s * 0 + 76)): p, n = head_point(t, s * a, .006); B.add(*ball(p, .013, sq=(1, 1, 1)), "brass", 1.)
        # curb bit: long S-shaped side bar with a brass boss, mouthpiece, ring for the rein
        p, n = head_point(.885, s * 90, .010); poll, muz, ax = FH.head_frame(); bk = unit(np.cross([1., 0, 0], ax)); bk = -bk * np.sign(bk[2]); q = np.array([p - bk * .045 + ax * -.01, p - bk * .02, p, p + bk * .026 + ax * .012, p + bk * .054 + ax * .008, p + bk * .080 + ax * .015]); B.add(*tube(smooth(q, 16), .0042), "steel"); B.add(*ball(p + n * .003, .016, sq=(.5, 1, 1)), "brass")
        c = q[-1]; th = np.linspace(0, 2 * np.pi, 15)[:-1]; B.add(*tube(np.stack([c[0] + 0 * th, c[1] + .013 * np.cos(th), c[2] + .013 * np.sin(th)], 1), .0028, 6, True), "steel"); _t["bit" + ("L" if s > 0 else "R")] = c
    B.add(*tube([head_point(.885, 90, .008)[0], head_point(.885, -90, .008)[0]], .005), "steel")
    path([(.150, -84), (.172, -60), (.184, -30), (.188, 0), (.184, 30), (.172, 60), (.150, 84)], .015, 30, lift=.0012)                 # brow band
    path([(.0, a) for a in (-58, -30, 0, 30, 58)], .026, 18, lift=.003)                                # over the poll, behind the ears
    path([(.60 + .02 * math.cos(math.radians(a)), a) for a in range(0, 360, 24)], .024, 48, True, lift=.004)          # nose band of the halter
    L, R = head_point(.14, 78, .004), head_point(.14, -78, .004); j = head_point(.36, 180, .03); P = smooth([L[0], head_point(.24, 118, .012)[0], head_point(.32, 150, .022)[0], j[0], head_point(.32, -150, .022)[0], head_point(.24, -118, .012)[0], R[0]], 30); B.add(*ribbon(P, unit(P - (L[0] + R[0]) / 2), .018, .003), LEA)          # throat latch
    if lead:                                                          # halter strap from the jaw ring, looped up
        a = head_point(.62, 180, .008)[0]; _t["jaw"] = a
    for s in (1, -1):                                                  # eyes
        c = FH._c["warp"](np.array([s * .0824, -1.332 + .002, 1.694])) - [s * .0165, 0, 0]; B.add(*ball(c, .0225, 20, 14, (1., 1.12, 1.)), "eye")
    return B


def body_point(y, ph, lift=0.):
    """point on the barrel at length y, ph degrees from straight up (positive = its left)"""
    a = math.radians(ph); c = np.array([0, y, 1.13]); d = np.array([math.sin(a), 0, math.cos(a)]); p, n = cast(rest_tree(), c + d * .8, -d); return p + n * lift, n


SEAT_Y = -.12


def saddle(blanket=(.0, .0)):
    """McClellan saddle, folded blanket, girth. Rest pose, hangs on the saddle bone. Returns Bag and height of the seat"""
    B = Bag()
    # blanket: grid over the back
    ys, ph = np.linspace(-.47, .235, 26), np.linspace(-104, 104, 61); G = np.zeros((len(ys), len(ph), 3)); N = np.zeros_like(G); r = np.random.default_rng(5)
    for i, y in enumerate(ys):
        for j, a in enumerate(ph):
            yy = y + .035 * (abs(a) / 104) ** 2 * (1 if i < 13 else .4) + .006 * math.sin(j * .5 + i * .2); p, n = body_point(yy, a, .004); G[i, j] = p; N[i, j] = n
    k = np.exp(-(ph / 26.) ** 2)[None, :, None] * np.array([0, 0, 1.]) * (.012 + .03 * np.exp(-((ys + .28) / .12) ** 2))[:, None, None]; G = G + k                   # it bridges the spine and tents a little over the withers
    wav = .004 * np.sin(ph * .11 + 1)[None, :, None] * (np.abs(ph) / 100)[None, :, None] ** 2 * N; top = G + N * .017 + wav; ny, nx = len(ys), len(ph); V = np.concatenate([G.reshape(-1, 3), top.reshape(-1, 3)]); o = ny * nx; id_ = lambda i, j, t=0: i * nx + j + t * o; F = []
    for i in range(ny - 1):
        for j in range(nx - 1): F += [[id_(i, j, 1), id_(i + 1, j, 1), id_(i + 1, j + 1, 1), id_(i, j + 1, 1)], [id_(i, j), id_(i, j + 1), id_(i + 1, j + 1), id_(i + 1, j)]]
    for i in range(ny - 1): F += [[id_(i, 0), id_(i + 1, 0), id_(i + 1, 0, 1), id_(i, 0, 1)], [id_(i, nx - 1, 1), id_(i + 1, nx - 1, 1), id_(i + 1, nx - 1), id_(i, nx - 1)]]
    for j in range(nx - 1): F += [[id_(0, j, 1), id_(0, j + 1, 1), id_(0, j + 1), id_(0, j)], [id_(ny - 1, j), id_(ny - 1, j + 1), id_(ny - 1, j + 1, 1), id_(ny - 1, j, 1)]]
    e = np.minimum(np.minimum(np.arange(ny), np.arange(ny)[::-1])[:, None] / 2., np.minimum(np.arange(nx), np.arange(nx)[::-1])[None] / 2.5); B.add(V, F, "blanket", np.tile(np.clip(e, 0, 1).ravel(), 2))
    BT = tree(top.reshape(-1, 3), [f for f in F if min(f) >= o and max(f) < 2 * o] and [[x - o for x in f] for f in F if min(f) >= o])
    # saddle: seat and side boards in one sheet per side, open along the middle
    ys2 = np.linspace(-.375, .115, 24); u = np.linspace(0, 1, 18); tz = lambda y: body_point(y, 0, .045)[0][2]; seat = lambda y: np.interp(y, [-.375, -.345, -.30, -.22, -.12, -.02, .05, .09, .115], [.115, .125, .098, .062, .048, .058, .098, .118, .112]); zs = {}
    for s in (1, -1):
        G = np.zeros((len(ys2), len(u), 3))
        for i, y in enumerate(ys2):
            z = tz(y) + seat(y) - .02; w = np.interp(y, [-.375, -.25, -.12, .02, .115], [.050, .070, .086, .112, .112]); e0 = .012 if -.30 < y < .05 else .001; zs[i] = z
            low = [body_point(y, s * a, .027)[0] for a in (44, 54, 64)]
            c = smooth([[s * e0, y, z - .012], [s * w * .45, y, z + .001], [s * w * .85, y, z - .012], [s * (w + .016), y, z - .045], *low], len(u)); G[i] = c
        for _ in range(3):                                             # nowhere closer than 7 mm to the blanket
            for i in range(len(ys2)):
                for j in range(3, len(u)):
                    c, m, d = near(BT, G[i, j]); m = m * np.sign(m @ (c - [0, c[1], 1.13])); g = (G[i, j] - c) @ m
                    if d < .08 and g < .015: G[i, j] += m * (.015 - g)
        t = G + np.array([0, 0, -.007]); t = np.stack([G[..., 0] - s * .006 * np.linspace(0, 1, len(u))[None], G[..., 1], G[..., 2] - .010 + .006 * np.linspace(0, 1, len(u))[None]], -1); V, F = np.concatenate([G.reshape(-1, 3), t.reshape(-1, 3)]), []; ny, nx = G.shape[:2]; o = ny * nx
        for i in range(ny - 1):
            for j in range(nx - 1): q = [i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1]; F += [q if s > 0 else q[::-1], [a + o for a in (q[::-1] if s > 0 else q)]]
        edge = [i * nx for i in range(ny)] + [(ny - 1) * nx + j for j in range(1, nx)] + [i * nx + nx - 1 for i in range(ny - 2, -1, -1)] + [j for j in range(nx - 2, 0, -1)]
        for a, b in zip(edge, edge[1:] + edge[:1]): F.append([a, a + o, b + o, b] if s > 0 else [b, b + o, a + o, a])
        B.add(V, F, "saddle", 1.)
    P = np.array([body_point(-.285, a, .004)[0] for a in range(-118, -270, -8)]); N = np.array([body_point(-.285, a)[1] for a in range(-118, -270, -8)]); B.add(*ribbon(P, N, .085, .006), "webbing")
    for s in (1, -1): P, N = zip(*[body_point(-.27, s * a, .023 if a < 76 else .012 if a < 108 else .008) for a in range(56, 124, 6)]); B.add(*ribbon(smooth(P, 20), smooth(N, 20), .030, .004), "leather"); p, n = body_point(-.27, s * 116, .012); B.add(*ball(p, .022, sq=(1, 1, 1.0)), "brass")
    return B, tz(SEAT_Y) + seat(SEAT_Y) - .02


def hood(at, up, fwd, s, r=None):
    """leather-covered stirrup: at = middle of the tread under the ball of the foot"""
    up, f = unit(up), np.asarray(fwd, float); f = unit(f - up * (f @ up)); x = np.cross(f, up); H = np.linspace(0, 1, 13); n = 19; a = np.linspace(-1, 1, n); G = np.zeros((len(H), n, 3))
    for i, h in enumerate(H):
        w = np.interp(h, [0, .15, .4, .75, 1], [.019, .036, .058, .078, .090]); d = np.interp(h, [0, .15, .4, .75, 1], [.022, .050, .100, .155, .155]); z = .200 - h * .255; b = np.radians(a * 92); cc = np.sign(np.sin(b)) * np.abs(np.sin(b)) ** .8
        G[i] = at + x * (w * cc)[:, None] + f * (d * np.clip(np.cos(b), 0, 1) ** .75 - .035 - .018 * h)[:, None] + up * (z + .012 * np.cos(b) * h)[:, None]
    T = np.zeros_like(G); T = G.copy(); nrm = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); nrm = unit(nrm); c = G.mean((0, 1)); nrm *= np.sign(((G - c) * nrm).sum(-1).mean()); T = G - nrm * .0045; V = np.concatenate([G.reshape(-1, 3), T.reshape(-1, 3)]); o = len(H) * n; F = []; fl = ((G[1, 0] - G[0, 0]) @ np.cross(G[0, 1] - G[0, 0], nrm[0, 0])) > 0
    for i in range(len(H) - 1):
        for j in range(n - 1): q = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]; q = q if fl else q[::-1]; F += [q, [b_ + o for b_ in q[::-1]]]
    edge = [j for j in range(n)] + [i * n + n - 1 for i in range(1, len(H))] + [(len(H) - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(len(H) - 2, 0, -1)]
    for a_, b_ in zip(edge, edge[1:] + edge[:1]): F.append([a_, b_, b_ + o, a_ + o])
    B = Bag(); B.add(V, F, "hood", np.concatenate([np.clip(np.repeat(H, n), 0, 1)] * 2)); q = np.array([at + x * k * .060 + up * -.006 - f * .012 for k in (-1, 1)]); B.add(*ribbon(np.linspace(q[0], q[1], 4), np.tile(up, (4, 1)), .055, .012), "wood"); return B, at + up * .195 - f * .01


def stirrup(at, up, fwd):
    """plain bent-wood stirrup without a hood"""
    up, f = unit(up), np.asarray(fwd, float); f = unit(f - up * (f @ up)); x = np.cross(f, up); th = np.linspace(-.62 * np.pi, .62 * np.pi, 21); P = np.array([at + x * .066 * np.sin(a) * (1.0 if abs(a) < 1.2 else 1.03) + up * (.072 + .082 * np.cos(a)) for a in th]); P = np.vstack([at + x * -.056 - up * .004, P, at + x * .056 - up * .004]); N = unit(P - (at + up * .06)); B = Bag(); B.add(*ribbon(smooth(P, 40), unit(smooth(N, 40)), .040, .009), "hoodlight"); q = np.array([at + x * k * .062 - up * .004 for k in (-1, 1)]); B.add(*ribbon(np.linspace(q[0], q[1], 4), np.tile(up, (4, 1)), .062, .012), "wood"); return B, at + up * .158


def hang(a, b, slack, n=26, push=None, gap=.012):
    """a strap hanging between two points; push = list of trees it must stay outside of"""
    t = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * t; P[:, 2] -= (4 * t * (1 - t))[:, 0] * slack
    for _ in range(12 if push else 0):
        for T in push:
            for i in range(1, n - 1):
                c, m, d = near(T, P[i]); g = (P[i] - c) @ m
                if d < .12 and g < gap: P[i] += m * (gap - g)
        P[1:-1] = P[1:-1] * .6 + (P[:-2] + P[2:]) * .2
    return P


# ---- hair -------------------------------------------------------------------------------------------------------
def ring(T, c, ax, off, n=56, far=.75, up=(0, 0, 1.)):
    """closed line round the body in the plane through c across ax, lying `off` above the skin -> points, outward directions"""
    ax = unit(np.asarray(ax, float)); x = unit(np.cross(ax, up)); y = np.cross(x, ax); th = np.arange(n) * 2 * np.pi / n; D = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y; R_ = []
    for d in D:
        p, m = cast(T, c, d, far); R_.append(np.linalg.norm(p - c) if p is not None else np.nan)
    R_ = np.array(R_); R_ = np.where(np.isnan(R_), np.nanmedian(R_), R_); r0 = R_.copy()
    for _ in range(4): R_ = np.maximum(r0, R_ * .5 + (np.roll(R_, 1) + np.roll(R_, -1)) * .25)
    return c + D * (R_ + off)[:, None], D


def harness(h, T):
    """collar with hames, back pad, belly band, straps to the rump and two traces, laid on the posed horse in its own frame"""
    b = FH.base(); out = []; f = lambda p, i=4: h.G[i] @ (np.asarray(p, float) - b["h"][i]) + h.P[i]; a0, a1 = h.P[18], h.P[19]; ax = unit(a1 - a0); c = a0 + (a1 - a0) * .55 + np.array([0, 0, -.02]); ax = unit(ax + np.array([0, -.35, 0])); P, D = ring(T, c, ax, .030); out.append(("collar", *tube(P, .040, 12, True), "collar")); P2 = P + D * .034 - ax * .018; k = len(P2); q = np.arange(k); m = (q * 360 / k - 90) % 360; keep = (m > 14) & (m < 346); idx = np.roll(q, -int(np.argmax(~keep & np.roll(keep, -1))) - 1); idx = idx[keep[idx]]; out.append(("hames", *tube(smooth(P2[idx], 50), .013, 8), "brass"))
    c2 = np.array([0, -.30, h.P[4][2] - .32]); P3, D3 = ring(T, c2, (0, 1, 0), .004); out.append(("girth", *ribbon(P3, D3, .055, .006, True), "strap")); top = lambda y: cast(T, (0, y, 2.6), (0, 0, -1))[0]
    B_ = np.array([top(y) + [0, 0, .006] for y in np.linspace(-.42, .72, 22)]); out.append(("backstrap", *ribbon(B_, np.tile([0, 0, 1.], (22, 1)), .035, .005), "strap"))
    for y0, dy, z1 in ((.42, .10, .98), (.66, .10, .95)):                 # hip straps
        for sg in (1, -1):
            Q, N = [], []
            for t in np.linspace(0, 1, 12):
                z = top(y0)[2] * (1 - t) + z1 * t; p, n_ = cast(T, (sg * 1.2, y0 + dy * t, z - .004), (-sg, 0, 0), 1.3)
                if p is not None and abs(p[0]) > .02: Q.append(p + n_ * .006); N.append(n_)
            if len(Q) > 4: out.append((f"hip_{y0:.0f}{'l' if sg > 0 else 'r'}", *ribbon(smooth(np.array(Q), 18), np.array(N)[np.linspace(0, len(N) - 1, 18).round().astype(int)], .030, .005), "strap"))
    for sg in (1, -1):                                                 # traces from the hames along the flank to behind the rump
        s0 = P2[np.argmax(P2[:, 0] * sg - np.abs(P2[:, 2] - 1.12) * 1.5)]; Q = []
        for y in np.linspace(s0[1] + .04, 1.02, 26):
            z = np.interp(y, [s0[1], 1.1], [s0[2], .92]); p, n_ = cast(T, (sg * 1.2, y, z), (-sg, 0, 0), 1.3); Q.append([sg * max(.24, (p[0] * sg if p is not None else 0) + .016), y, z])
        Q = np.array([s0] + Q + [[sg * .30, 1.36, .86]]); x = Q[:, 0].copy()
        for _ in range(5): Q[1:-1, 0] = sg * np.maximum(x[1:-1] * sg, (Q[1:-1, 0] * .4 + (Q[:-2, 0] + Q[2:, 0]) * .3) * sg)
        out.append((f"trace_{'l' if sg > 0 else 'r'}", *ribbon(Q, np.tile([sg, 0, 0.], (len(Q), 1)), .042, .008), "strap"))
    out.append(("bar", *tube(np.array([[x, 1.37, .86] for x in np.linspace(-.36, .36, 9)]), .024, 8), "wood"))
    return out


LOCK = {}                                     # number of the lock of every hair, after mane()


def mane(h, T, side=1, length=.24, seed=0, n=8200, forelock=.22, tail=1.0, roach=False):
    """strands in the posed horse's own frame (before size): dict name -> (n, k, 3). side: +1 falls to its left. T = tree of the posed body"""
    b = FH.base(); v, W, nn = b["v"], b["W"], b["nn"]; r = np.random.default_rng(seed); A = h.mats(); out = {}
    def put(p, w): q = np.einsum("nb,bij->nij", w, A); return np.einsum("nij,nj->ni", q[..., :3], p) + q[..., 3], q[..., :3]
    y0, y1 = -.60, -1.150; ys = np.linspace(y0, y1, 60); crest = np.array([cast(rest_tree(), (0, y, 2.6), (0, 0, -1))[0] for y in ys]); crest[:, 2] = np.minimum(crest[:, 2], np.interp(ys, [y1, y0], [1.86, 1.62]) + .12)
    def weights(P):
        o = np.zeros((len(P), W.shape[1]))
        for i, p in enumerate(P): d = ((v - p) ** 2).sum(1); j = np.argpartition(d, 6)[:6]; k = 1 / (d[j] + 1e-6); o[i] = (W[j] * k[:, None]).sum(0) / k.sum()
        return o
    WC = weights(crest); PC, RC = put(crest, WC); g = np.array([0, 0, -1.])
    def grow(P, D, S, L, K, grav, stiff, clear, jit):
        """K points; P roots, D first direction, S side wish"""
        n = len(P); X = np.zeros((n, K, 3)); X[:, 0] = P; d = D.copy(); st = (L / (K - 1))[:, None]
        for k in range(1, K):
            d = unit(d * stiff + (g * grav + S * .10) * (1 - stiff) + jit[:, None] * .02 * np.sin(k * .9 + jit[:, None] * 40)); q = X[:, k - 1] + d * st
            for i in range(n):
                c, m, dd = near(T, q[i]); gg = (q[i] - c) @ m
                if dd < .10 and gg < clear[i]: q[i] += m * (clear[i] - gg)
            d = unit(q - X[:, k - 1]); X[:, k] = X[:, k - 1] + d * st
        return X
    t = r.random(n); i = t * (len(ys) - 1); a = i.astype(int).clip(0, len(ys) - 2); u = (i - a)[:, None]; base_ = PC[a] * (1 - u) + PC[a + 1] * u; lat = np.stack([m @ np.array([1., 0, 0]) for m in RC])[a]; cl = np.round(t * 46 + r.normal(0, .25, n)); cr = np.random.default_rng(seed + 9).normal(size=(80, 3)); C = cr[(cl.astype(int) % 80)]
    along = unit(PC[-1] - PC[0]); root = base_ + lat * r.normal(0, .007, n)[:, None] + r.normal(0, .002, (n, 3)); LL = length * (1 + .28 * C[:, 0] * .5 + r.normal(0, .12, n)) * np.clip(np.interp(t, [0, .12, .85, 1], [.45, 1, 1, .8]), .2, 1); sd = side * np.where(r.random(n) < .05, -1, 1)
    if roach: LL = .035 + .01 * r.random(n)
    up = unit(np.cross(lat, along)); up = up * np.sign(up[:, 2:]); D = unit(up * .55 + lat * sd[:, None] * .75 + along * .10 * C[:, 1:2] + r.normal(0, .12, (n, 3))); out["mane"] = grow(root, D, lat * sd[:, None] * .5 + along * C[:, 1:2] * .5, np.clip(LL, .03, .5), 11, 1., .55, .004 + .016 * r.random(n) ** 1.5, C[:, 2]) if roach else np.zeros((0, 11, 3))
    def tuft(X, kids, r0, name, tip=.30):
        """every guide becomes a loose lock: hairs that stand apart at the root and run together towards the end"""
        m, K = X.shape[:2]; X = np.repeat(X, kids, 0); o = r.normal(size=(m * kids, 3)) * r0 * .55; q = np.linspace(0, 1, K); w_ = 1 - (1 - tip) * q ** .7; X = X + o[:, None] * w_[None, :, None] + (r.normal(size=(m * kids, 3)) * r0 * .5)[:, None] * (q ** 3)[None, :, None]; cut_ = r.uniform(.72, 1.0, m * kids)[:, None] * q; a_ = cut_ * (K - 1); i_ = np.minimum(a_.astype(int), K - 2); f_ = (a_ - i_)[..., None]; j_ = np.arange(m * kids)[:, None]; LOCK[name] = np.repeat(r.random(m) ** 1.6, kids); return X[j_, i_] * (1 - f_) + X[j_, i_ + 1] * f_
    if not roach:                                                     # 230 locks along the crest, uneven, most to one side
        n2 = 230; t = np.sort(r.random(n2)); i = t * (len(ys) - 1); a = i.astype(int).clip(0, len(ys) - 2); u = (i - a)[:, None]; lat2 = np.stack([m @ np.array([1., 0, 0]) for m in RC])[a]; s2 = side * np.where(r.random(n2) < .10, -1, 1); C2 = r.normal(size=(n2, 3)); root2 = PC[a] * (1 - u) + PC[a + 1] * u + lat2 * (r.normal(0, .012, n2) + s2 * .004)[:, None]; L2 = length * r.choice([.55, .8, 1., 1.25], n2, p=[.2, .3, .35, .15]) * (1 + r.normal(0, .10, n2)) * np.interp(t, [0, .12, .85, 1], [.45, 1, 1, .8]); up2 = unit(np.cross(lat2, along)); up2 = up2 * np.sign(up2[:, 2:]); D2 = unit(up2 * r.uniform(.15, .75, (n2, 1)) + lat2 * s2[:, None] * .9 + along * .22 * C2[:, 1:2]); G2 = grow(root2, D2, lat2 * s2[:, None] * .4 + along * C2[:, 1:2] * 1.3, np.clip(L2, .05, .5), 11, 1., .50, .006 + .020 * r.random(n2) ** 1.6, C2[:, 2]); out["mane"] = tuft(G2, 42, .0135, "mane")
    if forelock:                                                          # between the ears, down the forehead
        m = 1700; G, h0, p0 = h.G[22], b["h"][22], h.P[22]; f = lambda p: (p - h0) @ G.T + p0; q = np.array([head_point(.085 + .02 * r.normal(), 13 * r.normal(), .001) for _ in range(120)]); j = r.integers(0, 120, m); rt = f(q[j, 0]) + r.normal(0, .003, (m, 3)); poll, muz, ax = FH.head_frame(); d0 = G @ ax; no = q[j, 1] @ G.T; m = 30; rt, no = rt[:m], no[:m]; sw_ = r.normal(0, .55, (m, 1)); out["forelock"] = tuft(grow(rt, unit(no * .45 + d0 * .8 + (G @ np.array([1., 0, 0])) * sw_ * .5 + r.normal(0, .12, (m, 3))), np.tile(d0 * .5, (m, 1)) + (G @ np.array([side * .5, 0, 0])) + (G @ np.array([1., 0, 0])) * sw_, forelock * r.uniform(.45, 1.25, m), 11, .8, .55, .005 + .014 * r.random(m), r.normal(size=m)), 40, .0105, "forelock")
        loc = lambda X: (X - p0) @ G + h0
        X = out["forelock"]; q = loc(X); ok_ = (np.abs(q[:, :6, 0]) < .066).all(1) & ~((np.abs(q[..., 0]) > .072) & (q[..., 2] > 1.66)).any(1); out["forelock"] = X[ok_]; LOCK["forelock"] = LOCK["forelock"][ok_]; X = out["mane"]; q = loc(X); ok_ = ~((np.abs(q[..., 0]) < .16) & (q[..., 1] < -1.165) & (q[..., 2] > 1.70)).any(1); out["mane"] = X[ok_]; LOCK["mane"] = LOCK["mane"][ok_] if len(LOCK.get("mane", [])) == len(ok_) else np.zeros(ok_.sum())          # no hair hangs over the ears
    if tail:
        m = int(3600 * tail); d1, d2 = h.P[6], h.P[7]; e = h.G[7] @ (b["t"][7] - b["h"][7]) + d2; dock = smooth([d1 + [0, .03, .02], d2, e], 30); t = r.random(m) ** .8; i = (t * 28).astype(int); rt = dock[i] + r.normal(0, .010, (m, 3)); back = unit(np.array([0, 1., 0])); ph = r.uniform(-1.3, 1.3, m); D = unit(np.stack([np.sin(ph) * .5, np.cos(ph) * .5, -.35 - .4 * t], 1)); L = (.92 - .42 * t) * (1 + r.normal(0, .10, m)).clip(.6, 1.2); K = 14; X = np.zeros((m, K, 3)); X[:, 0] = rt; d = D; st = (L / (K - 1))[:, None]; lane = r.normal(size=(24, 3))[r.integers(0, 24, m)]
        for k in range(1, K): d = unit(d * .62 + g * .38 + lane * [.018, .014, 0] * (1 if k < 9 else -1.2)); X[:, k] = X[:, k - 1] + d * st
        out["tail"] = X
    return out
