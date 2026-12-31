"""The workshop: flat pieces with named edges -> cut into small triangles -> sewn (points of a seam are shared) -> hung round the body -> settled.
HOW A NEW GARMENT IS MADE (whole example: knit.py make_sweater, 25 lines)
 1 C = Cut(h=.0135): half as many millimetres = four times the time, twice the steps; .012 to .015 is right for coats, .0095 for lapels.  C.piece("F", dict(edge=points, ...)), edges in one round, each begins where the last one ends.
 2 C.sew("F", "side", "B", "side") joins two edges; they may differ in length up to about 8 % (that is ease), more gives puckers.  S = C.make({"F": place, ...}), place(p2) -> (X, N) in the REST pose of form.py (arms out).
 3 B = build(S, rho=kg/m2, bend=, shear=): wool coat .55, 4e-5, 10; jeans .42, 3.2e-5, 7; suit .27, 1.1e-5, 12; knit .42, 1.2e-5, 3 (stretch 6e-4); shrink={"N": (.84, 1)} makes ribs and elastic draw in.
 4 R = settle(S, B, Figure(p), under=[dict(V=, T=, W=, gap=)], T=(rest, moving, coming to rest), gap=): hangs, goes into the recorded stance, stops. Look at the log: speed below .05 at the end, middle of stretch .99 to 1.02, 1 % and 99 % within .9 and 1.15, deepest > -8 mm on the trunk.
 5 Things sewn on afterwards (shell, border, patch, button, tube) are made on R["X"], the person as it stands, and have only X and W: V = form.unpose(R["M"], X, W) before you hand them over.
TRAPS: pieces that overlap or cross at the start stay tangled for ever: hang them 1 to 3 cm outside the body, side seams meeting.  dt above 1/1500 with stiff cloth trembles.  Do not pin a neck line: a coat hangs on its shoulders.
 Layers go from the inside to the outside, each over the points and weights of the one below; gap of the upper one >= its thickness + 3 mm.  Long unsupported strips and pleats touching themselves need delta <= .75 h and T[2] >= 1.
 uv = place in the flat piece in metres (grain along y); seam = metres to the next sewn seam, free = metres to the next open edge.
Lengths in metres. Every piece lies in its own plane: x across, y up (grain along y).
    C = Cut(h);  C.piece("F", dict(edge=points, ...));  C.sew("F", "side", "B", "side");  S = C.make({"F": place, ...});  R = settle(S, p, ...)
place(uv) -> (X, N): first place round the body in the rest pose and which way is outside."""
import math
import sys
import time

sys.path.insert(0, "/root/worlds/src")
from woman import env                                                     # numba and scipy live there  # noqa: F401
import numpy as np
from numba import njit, prange
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay, cKDTree

from crowd2 import form
from people import body as B0
from people.mocap import J, JN


# ------------------------------------------------------------------ lines
def line(a, b, n=2):
    return np.linspace(np.array(a, float), np.array(b, float), n)


def curve(*p, n=60, close=False):
    """smooth line through the points"""
    p = np.array(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .5)]
    return CubicSpline(s, p)(np.linspace(0, s[-1], n))


def bez(a, b, c, d, n=50):
    a, b, c, d = [np.array(q, float) for q in (a, b, c, d)]
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def length(p):
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def even(p, n):
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(q, s, p[:, i]) for i in range(p.shape[1])], 1)


def split(p, l):
    """line cut at length l"""
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.array([np.interp(l, s, p[:, i]) for i in range(p.shape[1])])
    k = np.searchsorted(s, l)
    return np.concatenate([p[:k], q[None]]), np.concatenate([q[None], p[k:]])


def inside(poly, q):
    x, y = q.T
    r = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)):
        m = (y0 > y) != (y1 > y)
        r ^= m & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-15) + x0)
    return r


def segd(p, q, closed=False):
    """distance of the points q to the line p"""
    a, b = (p, np.roll(p, -1, 0)) if closed else (p[:-1], p[1:])
    d = np.full(len(q), 1e9)
    for p0, p1 in zip(a, b):
        e = p1 - p0
        t = np.clip(((q - p0) @ e) / (e @ e + 1e-15), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - p0 - t[:, None] * e, axis=1))
    return d


def ss(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ cutting and sewing
class Cut:
    def __init__(s, h, seed=1):
        s.h, s.P, s.seams, s.rng = h, {}, [], np.random.default_rng(seed)

    def piece(s, name, edges, lines=(), h=None):
        """edges in order round the piece, each from the end of the one before. lines: lines inside that get points of their own (stitching, crease)"""
        E = {k: np.asarray(v, float) for k, v in edges.items()}
        k = list(E)
        for a, b in zip(k, k[1:] + k[:1]):
            gap = np.linalg.norm(E[a][-1] - E[b][0])
            assert gap < 2e-3, (name, a, b, "do not meet", round(gap, 4), E[a][-1], E[b][0])
        s.P[name] = dict(E=E, lines=[np.asarray(l, float) for l in lines], h=h or s.h)

    def sew(s, a, ea, b, eb):
        s.seams.append((a, ea, b, eb))

    def make(s, place, quiet=False):
        n = {}
        boss = {(a, e): (a, e) for a in s.P for e in s.P[a]["E"]}

        def top(k):
            while boss[k] != k:
                k = boss[k]
            return k
        for a, ea, b, eb in s.seams:
            boss[top((a, ea))] = top((b, eb))
        g = {}
        for k in boss:
            g.setdefault(top(k), []).append(length(s.P[k[0]]["E"][k[1]]) / s.P[k[0]]["h"])
        for k in boss:
            n[k] = max(1, int(round(np.mean(g[top(k)]))))
        names, P2, T2, pan, off, idx, m = list(s.P), [], [], [], {}, {}, 0
        for i, k in enumerate(names):
            q, t, ix = s._mesh(k, n)
            off[k] = m
            P2.append(q); T2.append(t + m); pan.append(np.full(len(q), i))
            idx[k] = {e: v + m for e, v in ix.items()}
            m += len(q)
        P2, T2, pan = np.concatenate(P2), np.concatenate(T2), np.concatenate(pan)
        X, N = np.zeros((m, 3)), np.zeros((m, 3))
        for i, k in enumerate(names):
            a = pan == i
            X[a], N[a] = place[k](P2[a])
        root = np.arange(m)

        def find(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a
        seam = np.full(m, 1.0)
        own = {k: [] for k in names}
        for a, ea, b, eb in s.seams:
            x, y = idx[a][ea], idx[b][eb]
            if np.linalg.norm(X[x] - X[y[::-1]], axis=1).sum() < np.linalg.norm(X[x] - X[y], axis=1).sum():
                y = y[::-1]
            for p, q in zip(x, y):
                root[find(p)] = find(q)
            own[a].append(x); own[b].append(y)
        r = np.array([find(i) for i in range(m)])
        _, w = np.unique(r, return_inverse=True)
        nw = w.max() + 1
        sewn = {(a, e) for q in s.seams for a, e in ((q[0], q[1]), (q[2], q[3]))}
        free = np.full(m, 1.0)
        for i, k in enumerate(names):
            a = np.flatnonzero(pan == i)
            for q in own[k]:
                seam[a] = np.minimum(seam[a], segd(P2[q], P2[a]))
            for e, q in idx[k].items():
                if (k, e) not in sewn:
                    free[a] = np.minimum(free[a], segd(P2[q], P2[a]))
        a, b, c = [X[T2[:, i]] for i in range(3)]
        fn = np.cross(b - a, c - a)
        for i, k in enumerate(names):                                 # outside = normal outwards
            q = pan[T2[:, 0]] == i
            if (fn[q] * N[T2[q, 0]]).sum() < 0:
                T2[q] = T2[q][:, ::-1]
        cnt = np.bincount(w, minlength=nw)
        X0 = np.stack([np.bincount(w, X[:, i], nw) for i in range(3)], 1) / cnt[:, None]
        S = dict(p2=P2, tri2=T2, tri=w[T2], weld=w, panel=pan, names=names, n=nw, X0=X0, idx=idx, seam=seam, free=free, h=s.h)
        S["edge"] = {(k, e): w[v] for k in names for e, v in idx[k].items()}
        if not quiet:
            print(f"cut: {nw} points, {len(T2)} triangles, pieces {names}", flush=True)
        return S

    def _mesh(s, name, n):
        P, h = s.P[name], s.P[name]["h"]
        poly, idx, m = [], {}, 0
        for k, e in P["E"].items():
            q = even(e, n[(name, k)])
            idx[k] = np.arange(m, m + len(q))
            poly.append(q[:-1])
            m += len(q) - 1
        poly = np.concatenate(poly)
        N = len(poly)
        for k in idx:
            idx[k] = idx[k] % N
        fix = [poly]
        for l in P["lines"]:
            q = even(l, max(1, int(round(length(l) / h))))
            q = q[inside(poly, q) & (segd(poly, q, True) > .45 * h)]
            fix.append(q)
        lo, hi = poly.min(0), poly.max(0)
        g = []
        for i, y in enumerate(np.arange(lo[1] + .3 * h, hi[1], h * math.sqrt(3) / 2)):
            x = np.arange(lo[0] - h, hi[0] + h, h) + (i % 2) * h / 2
            g.append(np.stack([x, np.full(len(x), y)], 1))
        g = np.concatenate(g)
        g += s.rng.uniform(-.10 * h, .10 * h, g.shape)
        g = g[inside(poly, g)]
        g = g[segd(poly, g, True) > .62 * h]
        for q in fix[1:]:
            if len(q) > 1:
                g = g[segd(q, g) > .62 * h]
        q = np.concatenate(fix + [g])
        for it in range(3):                                           # evens out the points inside
            T = Delaunay(q).simplices
            T = T[inside(poly, q[T].mean(1))]
            if it == 2:
                break
            k = len(q) - len(g)
            e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
            q[k:] += .5 * (B0.lap(q, e) - q)[k:]
        a, b = q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]]
        ar = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        T = T[np.abs(ar) > 1e-3 * h * h]
        ar = ar[np.abs(ar) > 1e-3 * h * h]
        T[ar < 0] = T[ar < 0][:, ::-1]
        return q, T, idx


# ------------------------------------------------------------------ what the cloth is made of
def build(S, rho=.4, bend=2e-5, stretch=8e-5, shear=12.0, per=None, shrink=None):
    """per: {piece: dict(rho=, bend=, k=)}: other values for single pieces (k = how many times stiffer in the length). shrink: {piece: (across, along)} factor on the rest lengths"""
    T2, T, P, w, n = S["tri2"], S["tri"], S["p2"].copy(), S["weld"], S["n"]
    val = lambda key, d: np.array([(per or {}).get(k, {}).get(key, d) for k in S["names"]], float)[S["panel"]]
    for k, (a, b) in (shrink or {}).items():
        m = S["panel"] == S["names"].index(k)
        P[m] *= (a, b)
    a = P[T2]
    ar = .5 * np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]))
    r = val("rho", rho)[T2[:, 0]]
    mass = np.zeros(n)
    for i in range(3):
        mass += np.bincount(T[:, i], ar * r / 3, n)
    e2 = np.concatenate([T2[:, [0, 1]], T2[:, [1, 2]], T2[:, [2, 0]]])
    d = P[e2[:, 0]] - P[e2[:, 1]]
    L = np.linalg.norm(d, axis=1)
    s2 = (2 * d[:, 0] * d[:, 1] / np.maximum(L * L, 1e-12)) ** 2                # 0 along the grain, 1 on the bias
    e = np.sort(w[e2], 1)
    key = e[:, 0].astype(np.int64) * n + e[:, 1]
    u, inv, c = np.unique(key, return_inverse=True, return_counts=True)
    E = np.stack([u // n, u % n], 1)
    l = np.bincount(inv, L) / c
    co = np.bincount(inv, stretch * (1 + shear * s2) / val("k", 1.0)[e2[:, 0]]) / c
    nt = len(T)
    own = np.r_[np.arange(nt), np.arange(nt), np.arange(nt)]
    opp = np.r_[T[:, 2], T[:, 0], T[:, 1]]
    o = np.argsort(inv, kind="stable")
    st = np.r_[0, np.cumsum(c)][:-1]
    tw = np.flatnonzero(c == 2)
    i, j = o[st[tw]], o[st[tw] + 1]
    ln = lambda k, x, y: np.linalg.norm(a[k, x] - a[k, y], axis=1)
    def cots(q):                                                                # q: number in e2; edge = corners c0,c1, far corner c2
        t, k = own[q], q // nt
        c0, c1, c2 = k, (k + 1) % 3, (k + 2) % 3
        l0 = np.linalg.norm(a[t, c0] - a[t, c1], axis=1)
        s0 = np.linalg.norm(a[t, c0] - a[t, c2], axis=1)
        s1 = np.linalg.norm(a[t, c1] - a[t, c2], axis=1)
        A4 = 4 * np.maximum(ar[t], 1e-9)
        x, y = (l0 ** 2 + s0 ** 2 - s1 ** 2) / A4, (l0 ** 2 + s1 ** 2 - s0 ** 2) / A4         # at c0, at c1
        sw = w[e2[q, 0]] > w[e2[q, 1]]
        return np.where(sw, y, x), np.where(sw, x, y)
    a0, a1 = cots(i)
    b0, b1 = cots(j)
    H = np.stack([E[tw, 0], E[tw, 1], opp[i], opp[j]], 1)
    C = np.stack([a1 + b1, a0 + b0, -a0 - a1, -b0 - b1], 1)
    B = .5 * (val("bend", bend)[e2[i, 0]] + val("bend", bend)[e2[j, 0]])
    al = (ar[own[i]] + ar[own[j]]) / (3 * B)
    hx = np.stack([e2[i, 0], e2[i, 1]], 1)                                      # flat numbers of the hinge, to find creases
    return dict(E=E.astype(np.int64), L=l, co=co, H=H.astype(np.int64), C=C, al=al, mass=mass, hx=hx, area=ar)


# ------------------------------------------------------------------ the solver
SNAP = None


@njit(fastmath=True)
def steps(X, V, X0, w, E, L, co, H, C, al, TI, TL, TC, pairs, npair, delta, near, nd, nn, drag, mu, G, pin, ptar, pk, dt, sub, damp, visc):
    n = len(X)
    ie = 1.0 / (dt * dt)
    for s in range(sub):
        for i in range(n):
            for k in range(3):
                V[i, k] += G[i, k] * dt
                X0[i, k] = X[i, k]
                X[i, k] += V[i, k] * dt
        for q in range(len(E)):
            a, b = E[q, 0], E[q, 1]
            dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            c = l - L[q]
            g = -c / (w[a] + w[b] + co[q] * (1.0 if c > 0 else 2.0) * ie) / l
            X[a, 0] += w[a] * g * dx; X[a, 1] += w[a] * g * dy; X[a, 2] += w[a] * g * dz
            X[b, 0] -= w[b] * g * dx; X[b, 1] -= w[b] * g * dy; X[b, 2] -= w[b] * g * dz
        for q in range(len(TI)):
            a, b = TI[q, 0], TI[q, 1]
            dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            c = l - abs(TL[q])
            if TL[q] < 0 and c < 0:                                             # a thread: only holds back
                continue
            g = -c / (w[a] + w[b] + TC[q] * ie) / l
            X[a, 0] += w[a] * g * dx; X[a, 1] += w[a] * g * dy; X[a, 2] += w[a] * g * dz
            X[b, 0] -= w[b] * g * dx; X[b, 1] -= w[b] * g * dy; X[b, 2] -= w[b] * g * dz
        for q in range(len(H)):
            kx = ky = kz = sw = 0.0
            for m in range(4):
                i = H[q, m]; c = C[q, m]
                kx += c * X[i, 0]; ky += c * X[i, 1]; kz += c * X[i, 2]; sw += w[i] * c * c
            g = -1.0 / (sw + al[q] * ie)
            for m in range(4):
                i = H[q, m]; f = g * C[q, m] * w[i]
                X[i, 0] += f * kx; X[i, 1] += f * ky; X[i, 2] += f * kz
        for q in range(npair):
            a, b = pairs[q, 0], pairs[q, 1]
            dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]
            l2 = dx * dx + dy * dy + dz * dz
            if l2 < delta * delta and l2 > 1e-14:
                l = math.sqrt(l2); g = .5 * (delta - l) / l
                if g * l > .001:
                    g = .001 / l
                X[a, 0] += g * dx; X[a, 1] += g * dy; X[a, 2] += g * dz
                X[b, 0] -= g * dx; X[b, 1] -= g * dy; X[b, 2] -= g * dz
                X0[a, 0] += g * dx; X0[a, 1] += g * dy; X0[a, 2] += g * dz        # pushing apart gives no speed
                X0[b, 0] -= g * dx; X0[b, 1] -= g * dy; X0[b, 2] -= g * dz
                for k in range(3):
                    v = .125 * ((X[a, k] - X0[a, k]) - (X[b, k] - X0[b, k]))
                    X[a, k] -= v; X[b, k] += v
        for i in range(len(pin)):
            p = pin[i]
            for k in range(3):
                X[p, k] += (ptar[i, k] - X[p, k]) * pk[i]
        for c in range(near.shape[0]):
            for i in range(n):
                if near[c, i]:
                    q0, q1, q2 = nn[c, i, 0], nn[c, i, 1], nn[c, i, 2]
                    d = nd[c, i] + X[i, 0] * q0 + X[i, 1] * q1 + X[i, 2] * q2 - (drag[i, 0] * q0 + drag[i, 1] * q1 + drag[i, 2] * q2) * (s + 1)
                    if d < 0:
                        if d < -.002:
                            d = -.002
                        X[i, 0] -= d * q0; X[i, 1] -= d * q1; X[i, 2] -= d * q2
                        q = (X[i, 0] - X0[i, 0] - drag[i, 0]) * q0 + (X[i, 1] - X0[i, 1] - drag[i, 1]) * q1 + (X[i, 2] - X0[i, 2] - drag[i, 2]) * q2
                        if q > 0:                                               # no speed from being pushed out
                            X0[i, 0] += q * q0; X0[i, 1] += q * q1; X0[i, 2] += q * q2
                        tx, ty, tz = X[i, 0] - X0[i, 0] - drag[i, 0], X[i, 1] - X0[i, 1] - drag[i, 1], X[i, 2] - X0[i, 2] - drag[i, 2]
                        q = tx * q0 + ty * q1 + tz * q2
                        tx -= q * q0; ty -= q * q1; tz -= q * q2
                        t = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12
                        f = min(1.0, mu * (-d) / t)
                        X[i, 0] -= f * tx; X[i, 1] -= f * ty; X[i, 2] -= f * tz
        for i in range(n):
            for k in range(3):
                V[i, k] = (X[i, k] - X0[i, k]) / dt * damp
        for q in range(len(E)):                                                  # rubbing inside the weave: takes the trembling out
            a, b = E[q, 0], E[q, 1]
            dx, dy, dz = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1], X[a, 2] - X[b, 2]
            vx, vy, vz = V[a, 0] - V[b, 0], V[a, 1] - V[b, 1], V[a, 2] - V[b, 2]
            l2 = dx * dx + dy * dy + dz * dz + 1e-14
            g = visc[0] * (vx * dx + vy * dy + vz * dz) / l2
            m = visc[1]
            iw = 1.0 / (w[a] + w[b])
            fx, fy, fz = (g * dx + m * vx) * iw, (g * dy + m * vy) * iw, (g * dz + m * vz) * iw
            V[a, 0] -= w[a] * fx; V[a, 1] -= w[a] * fy; V[a, 2] -= w[a] * fz
            V[b, 0] += w[b] * fx; V[b, 1] += w[b] * fy; V[b, 2] += w[b] * fz
        for i in range(n):
            v2 = 0.0
            for k in range(3):
                v2 += V[i, k] ** 2
            if v2 > 9.0:
                f = 3.0 / math.sqrt(v2)
                for k in range(3):
                    V[i, k] *= f


@njit(fastmath=True)
def close(X, r, skipA, skipB, cap):
    """pairs of points nearer than r that are not neighbours in the cloth"""
    n = len(X); M = 1 << 17
    head = np.full(M, -1, np.int64); nxt = np.empty(n, np.int64); c = np.empty((n, 3), np.int64); out = np.empty((cap, 2), np.int64); m = 0
    for i in range(n):
        for k in range(3):
            c[i, k] = int(math.floor(X[i, k] / r))
        q = (c[i, 0] * 73856093 ^ c[i, 1] * 19349663 ^ c[i, 2] * 83492791) & (M - 1)
        nxt[i] = head[q]; head[q] = i
    for i in range(n):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    q = ((c[i, 0] + dx) * 73856093 ^ (c[i, 1] + dy) * 19349663 ^ (c[i, 2] + dz) * 83492791) & (M - 1)
                    j = head[q]
                    while j >= 0:
                        if j < i and c[j, 0] == c[i, 0] + dx and c[j, 1] == c[i, 1] + dy and c[j, 2] == c[i, 2] + dz and (X[i, 0] - X[j, 0]) ** 2 + (X[i, 1] - X[j, 1]) ** 2 + (X[i, 2] - X[j, 2]) ** 2 < r * r:
                            ok = True
                            for k in range(skipA[i], skipA[i + 1]):
                                if skipB[k] == j:
                                    ok = False
                                    break
                            if ok and m < cap:
                                out[m, 0] = i; out[m, 1] = j; m += 1
                        j = nxt[j]
    return out, m


@njit(parallel=True, fastmath=True)
def skin(X, p0, d, L, u, v, r, far, D, N, K):
    """distance to the capsules of the body, direction away from it, number of the nearest one"""
    m = len(p0)
    for i in prange(len(X)):
        best = 1e9; bk = 0
        F = np.empty(m)
        for k in range(m):
            q0, q1, q2 = X[i, 0] - p0[k, 0], X[i, 1] - p0[k, 1], X[i, 2] - p0[k, 2]
            s = q0 * d[k, 0] + q1 * d[k, 1] + q2 * d[k, 2]
            t = min(max(s / L[k], 0.0), 1.0)
            a = q0 * u[k, 0] + q1 * u[k, 1] + q2 * u[k, 2]; b = q0 * v[k, 0] + q1 * v[k, 1] + q2 * v[k, 2]; c = s - t * L[k]
            ra, rb = r[k, 0] + (r[k, 2] - r[k, 0]) * t, r[k, 1] + (r[k, 3] - r[k, 1]) * t; rc = .5 * (ra + rb)
            e = math.sqrt((a / ra) ** 2 + (b / rb) ** 2 + (c / rc) ** 2) + 1e-9
            g = math.sqrt((a / ra ** 2) ** 2 + (b / rb ** 2) ** 2 + (c / rc ** 2) ** 2) + 1e-9
            F[k] = e * (e - 1) / g
            if F[k] < best:
                best = F[k]; bk = k
        D[i] = best; K[i] = bk
        if best < far:
            n0 = n1 = n2 = 0.0
            for k in range(m):
                if F[k] < best + .016:
                    w = math.exp(-(F[k] - best) / .004)
                    q0, q1, q2 = X[i, 0] - p0[k, 0], X[i, 1] - p0[k, 1], X[i, 2] - p0[k, 2]
                    s = q0 * d[k, 0] + q1 * d[k, 1] + q2 * d[k, 2]
                    t = min(max(s / L[k], 0.0), 1.0)
                    a = q0 * u[k, 0] + q1 * u[k, 1] + q2 * u[k, 2]; b = q0 * v[k, 0] + q1 * v[k, 1] + q2 * v[k, 2]; c = s - t * L[k]
                    ra, rb = r[k, 0] + (r[k, 2] - r[k, 0]) * t, r[k, 1] + (r[k, 3] - r[k, 1]) * t; rc = .5 * (ra + rb)
                    a /= ra * ra; b /= rb * rb; c /= rc * rc
                    g = w / (math.sqrt(a * a + b * b + c * c) + 1e-9)
                    n0 += g * (a * u[k, 0] + b * v[k, 0] + c * d[k, 0]); n1 += g * (a * u[k, 1] + b * v[k, 1] + c * d[k, 1]); n2 += g * (a * u[k, 2] + b * v[k, 2] + c * d[k, 2])
            g = math.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-12
            N[i, 0] = n0 / g; N[i, 1] = n1 / g; N[i, 2] = n2 / g


class Figure:
    """body that moves from the rest pose into the way the person stands"""

    def __init__(s, p, extra=(), feet=True):
        P = form.body(p)
        for r in extra:
            P.add(*r[:-1], **r[-1])
        s.p, s.P = p, P
        s.b, s.p0, d, s.L, s.u, s.v, s.r, s.g = P.arrays()
        s.d = d
        s.M, s.bars = None, None

    def span(s):
        """a skirt spans the gap between the legs: five bars from thigh to thigh, so no hem slips in between"""
        S = B0.skeleton(s.p)
        m = form.measures(s.p)
        th, lt, ca = [m[n + "circumference"] / 200 / math.pi for n in ("thigh", "lowerthigh", "calf")]
        s.bars = []
        for a, b, f, r, h in [("UpLeg", "Leg", .16, th * .82, .07), ("UpLeg", "Leg", .36, th * .80, .07), ("UpLeg", "Leg", .56, .5 * (th + lt) * .84, .07), ("UpLeg", "Leg", .76, lt * .88, .07), ("UpLeg", "Leg", .94, lt * .90, .06)]:
            s.bars.append([(J[q + a], S[J[q + a]] * (1 - f) + S[J[q + b]] * f) for q in ("Left", "Right")] + [r, h])
        s.b = np.r_[s.b, np.full(len(s.bars), J["Hips"])]
        return s

    def geo(s, M):
        bars = s.__dict__.get("bars")
        n = len(s.b) - len(bars or ())
        b = s.b[:n]
        R, o = M[b, :3, :3], M[b, :3, 3]
        f = lambda x: np.einsum("kab,kb->ka", R, x)
        g = [f(s.p0) + o, f(s.d), s.L, f(s.u), f(s.v), s.r]
        if bars:
            P = np.array([[M[j, :3, :3] @ x + M[j, :3, 3] for j, x in q[:2]] for q in s.bars])
            d = P[:, 1] - P[:, 0]
            L = np.linalg.norm(d, axis=1)
            d = d / L[:, None]
            v = np.array([0, 0, 1.]) - d[:, 2:] * d
            v /= np.linalg.norm(v, axis=1)[:, None]
            r = np.array([[q[2], q[3], q[2], q[3]] for q in s.bars])
            g = [np.concatenate([a, c]) for a, c in zip(g, (P[:, 0], d, L, np.cross(v, d), v, r))]
        return tuple(g)

    def at(s, t):
        s.M = form.stand(s.p, t)
        return s.geo(s.M)


def normals(X, T):
    n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
    N = np.stack([sum(np.bincount(T[:, k], n[:, i], len(X)) for k in range(3)) for i in range(3)], 1)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)


def _shellN(u):
    """normals of a layer below, in the place where V is"""
    if u.get("N") is None:
        return normals(np.asarray(u["V"], float), u["T"])
    if u.get("W") is None or u.get("M") is None:
        return np.asarray(u["N"], float)
    A = np.einsum("nj,jab->nab", u["W"], u["M"])[..., :3]                       # N was taken as the person stands: turned back
    n = np.linalg.solve(A, np.asarray(u["N"], float)[..., None])[..., 0]
    return n / np.linalg.norm(n, axis=1)[:, None]


def neighbours(E, n):
    e = np.concatenate([E, E[:, ::-1]])
    e = e[np.argsort(e[:, 0], kind="stable")]
    return np.r_[0, np.cumsum(np.bincount(e[:, 0], minlength=n))].astype(np.int64), e[:, 1].astype(np.int64)


def layered(X, tri, up, low, gap):
    """contact between two parts of the same cloth of which one always lies above: (yes/no, distance, direction) for both"""
    n, N = len(X), normals(X, tri)
    for a, b, sg in ((up, low, 1.), (low, up, -1.)):
        d, i = cKDTree(X[b]).query(X[a], distance_upper_bound=.05, workers=4)
        ok = np.isfinite(d)
        i = np.where(ok, i, 0)
        m = N[b[i]] * sg
        z = ((X[a] - X[b[i]]) * m).sum(1)
        ne, D, M = np.zeros(n, bool), np.zeros(n), np.zeros((n, 3))
        side = np.sqrt(np.maximum(d ** 2 - z ** 2, 0))                      # only where they really lie over each other and look the same way: not at a fold, not where they have parted
        ne[a] = ok & (z > -.018) & (z < .03) & (side < .013) & ((N[a] * N[b[i]]).sum(1) > .55)
        D[a] = z - gap - (X[a] * m).sum(1)
        M[a] = m
        yield ne, D, M


def settle(S, B, fig, under=(), T=(.7, .6, .9), dt=1 / 1500., block=6, delta=None, gap=.003, mu=.35, pins=(), ties=None, press=None, wind=None, name="", posed=None, sig=.022, smooth=8, W=None, log=True, start=0.0, visc=(.5, .04), still=None, classes=None, hold=None, draw=(), order=None, apart=None, calm=0.):
    """T = seconds in the rest pose, going into the pose, coming to rest. under = clothes below: list of dict(V, T, W) in the rest pose.
    pins = list of (points, strength[, offset]) that go with the body from where they are after the first phase (or from the start: pins with start=True).
    ties = (pairs, length, softness), length < 0: thread. press = pressure (N/m2) for every triangle. posed(M) may give targets for the pins itself.
    still = dict(pin=, at=, k=): the person stands already, X0 is where the cloth begins, under = list of dict(X, T) as they are now, pins go to `at`
    classes = list of (points yes/no, capsules yes/no): these points only touch these capsules (fronts of a coat not the forearms, a sleeve only its own arm), so nothing hooks while the arms move.
    hold = (points, strength): from the end of the first phase they keep the place they have found on the body (neck and shoulder seam of a coat).
    draw = list of dict(pts, at=f(matrices) -> places, k, after=seconds): these points are drawn to a place of the body from then on (the pocket to the hand).
    calm = more damping (1/s) all the time: for what begins nearly in its place and lies in many layers (a scarf wound twice)
    apart = (points yes/no, points yes/no): these two do not catch on each other (the lower sleeves on fronts and back while the arms move); a third entry = those of the first that never do
    order = (points above, points below, gap): two fronts that lie over each other keep their order (buttoned and wrapped coats)
    returns X (as somebody stands), V (rest pose), W, M"""
    t0 = time.time()
    n, X = S["n"], S["X0"].copy()
    V, X0 = np.zeros_like(X), X.copy()
    w = 1 / B["mass"]
    delta = delta or .72 * S["h"]
    sA, sB = neighbours(B["E"], n)
    TI, TL, TC = ties if ties is not None else (np.zeros((0, 2), np.int64), np.zeros(0), np.zeros(0))
    TI = np.asarray(TI, np.int64).reshape(-1, 2)
    D, N, K = np.zeros(n), np.zeros((n, 3)), np.zeros(n, np.int64)
    P_rest = fig.P
    nb = int(sum(T) / dt / block)
    if still is not None:
        start, W = 1.0, np.zeros((n, 1))
        under = [dict(u, V=u["X"], W=None) for u in under]
    U = [dict(V=np.asarray(u["V"], float), N=_shellN(u), W=u["W"], gap=u.get("gap", gap), only=u.get("only"), after=u.get("after", 0.)) for u in under]
    sh = [None] * len(U)
    pin = np.concatenate([np.asarray(q[0], np.int64) for q in pins]) if pins else np.zeros(0, np.int64)
    pk = np.concatenate([np.broadcast_to(np.asarray(q[1], float), (len(q[0]),)) for q in pins]) if pins else np.zeros(0)
    ptr = None
    Wp = W
    Mold = form.stand(fig.p, start)
    if still is not None:
        pin, pk, tar_ = np.asarray(still["pin"], np.int64), np.broadcast_to(np.asarray(still.get("k", 1.), float), (len(still["pin"]),)).copy(), np.asarray(still["at"], float)
    elif start:
        assert W is not None
        X = form.pose(Mold, X, W)
        X0 = X.copy()
    if len(pin) and still is None:
        off = np.concatenate([np.broadcast_to(np.asarray(q[2] if len(q) > 2 else 0., float), (len(q[0]), 3)) for q in pins])
        prest = S["X0"][pin] + off
        pw = B0.weights(P_rest, prest, .015) if W is None else W[pin]
    G = np.zeros((n, 3))
    tri = S["tri"].astype(np.int64)
    for b in range(nb):
        t = b * block * dt
        k = start + (1 - start) * float(ss(t, T[0], T[0] + T[1]))
        geo = fig.at(k)
        M = fig.M
        if classes is None:
            skin(X, *geo, .05, D, N, K)
        else:
            for pm, cm in classes:
                a_, n_, k_ = np.zeros(len(pm)), np.zeros((len(pm), 3)), np.zeros(len(pm), np.int64)
                skin(X[pm], *[g[cm] for g in geo], .05, a_, n_, k_)
                D[pm], N[pm], K[pm] = a_, n_, cm[k_]
        inc = M[fig.b[K]]
        if k != start or t > T[0]:                                              # how the skin below moves on (for rubbing)
            old = Mold[fig.b[K]]
            loc = np.einsum("nba,nb->na", old[..., :3], X - old[..., 3])
            drag = (np.einsum("nab,nb->na", inc[..., :3], loc) + inc[..., 3] - X) / block
            drag[D > .06] = 0
        else:
            drag = np.zeros((n, 3))
        moving = np.abs(M - Mold).max() > 1e-9
        Mold = M
        near, nd, nn = [D < .035], [D - gap - (X * N).sum(1)], [N.copy()]
        for q, u in enumerate(U):
            if sh[q] is None or moving:
                A = np.einsum("nj,jab->nab", u["W"], M) if u["W"] is not None else np.concatenate([np.repeat(np.eye(3)[None], len(u["V"]), 0), np.zeros((len(u["V"]), 3, 1))], 2)
                uv_ = np.einsum("nab,nb->na", A[..., :3], u["V"]) + A[..., 3]
                un = np.einsum("nab,nb->na", A[..., :3], u["N"])
                sh[q] = (uv_, un / (np.linalg.norm(un, axis=1)[:, None] + 1e-12), cKDTree(uv_))
            uv_, un, tr = sh[q]
            dd, ii = tr.query(X, distance_upper_bound=.05, workers=4)
            ok = np.isfinite(dd)
            ii = np.where(ok, ii, 0)
            m_ = un[ii]
            z = ((X - uv_[ii]) * m_).sum(1)
            if u.get("after") and t < u["after"]:                           # a layer that comes in between later (scarf under a coat that hangs already)
                ok &= False
            if u.get("only") is not None:                                   # a layer that only some points of this garment touch
                ok &= u["only"]
            near.append(ok & (z > -.03) & (z < .03) & (dd < np.maximum(.028, np.abs(z) * 1.6)))
            nd.append(z - u["gap"] - (X * m_).sum(1)); nn.append(m_)
        if order is not None:
            for a_, b_, c_ in layered(X, tri, *order):
                near.append(a_); nd.append(b_); nn.append(c_)
        pr, m = close(X, delta + .003, sA, sB, 600000)
        if apart is not None and m:
            q = pr[:m]
            lo = apart[0] if t < T[0] + .92 * T[1] or len(apart) < 3 else apart[2]
            q = q[~((lo[q[:, 0]] & apart[1][q[:, 1]]) | (apart[1][q[:, 0]] & lo[q[:, 1]]))]
            m = len(q); pr[:m] = q
        ramp = min(1., .05 + t / .35)
        G[:] = (0, 0, -9.81 * ramp)
        if press is not None:
            a_ = X[tri]
            f = np.cross(a_[:, 1] - a_[:, 0], a_[:, 2] - a_[:, 0]) / 6 * (press * ramp)[:, None]
            for i in range(3):
                for c in range(3):
                    G[:, c] += np.bincount(tri[:, i], f[:, c], n) * w
        if wind is not None:
            G += wind(t, X)
        if still is not None:
            tar = tar_
        elif len(pin):
            tar = posed(M, t) if posed is not None else form.pose(M, prest, pw)
        else:
            tar = np.zeros((0, 3))
        pin_, pk_ = pin, pk
        for g_ in draw:
            if t >= g_["after"] and "far" not in g_:
                g_["far"] = float(np.linalg.norm(X[g_["pts"]].mean(0) - g_["at"](fig.at(1.0) and fig.M).mean(0)))
                fig.M = M
                print(f"  {name}: pocket {g_['far'] * 100:.0f} cm from the hand{'' if g_['far'] < g_.get('most', .15) else ', too far, left alone'}", flush=True)
            if t >= g_["after"] and g_["far"] < g_.get("most", .15):
                q = np.asarray(g_["pts"], np.int64)
                pin_, pk_, tar = np.r_[pin_, q], np.r_[pk_, np.full(len(q), g_["k"] * min(1., (t - g_["after"]) / .15 + .02))], np.concatenate([tar, g_["at"](M)])
        dm = 1 - dt * (calm + (4.0 if t < T[0] + T[1] else 4.0 + 14.0 * (t - T[0] - T[1]) / T[2]))
        steps(X, V, X0, w, B["E"], B["L"], B["co"], B["H"], B["C"], B["al"], TI, TL, TC, pr, m, delta, np.array(near), np.array(nd), np.array(nn), drag, mu, G, pin_, tar, pk_, dt, block, dm, np.asarray(visc, float))
        if not np.isfinite(X).all():
            print(name, "BROKEN at", round(t, 3), flush=True)
            break
        if Wp is None and t + block * dt >= T[0]:                                # still in the rest pose: which bones carry which point
            Wp = B0.weights(P_rest, X, sig)
            for _ in range(smooth):
                Wp = .5 * Wp + .5 * B0.lap(Wp, B["E"])
            Wp /= Wp.sum(1, keepdims=True)
            Xr = X.copy()
            if hold is not None:
                hi = np.asarray(hold[0], np.int64)
                pin, pk = np.r_[pin, hi], np.r_[pk, np.broadcast_to(np.asarray(hold[1], float), (len(hi),))]
                hw = Wp[hi].copy()
                prest = np.concatenate([prest, X[hi]]) if len(pin) > len(hi) else X[hi].copy()
                pw = np.concatenate([pw, hw]) if len(pin) > len(hi) else hw
        if SNAP is not None and b % max(1, nb // 12) == 0:                       # for looking into a failure: sew.SNAP = [] collects (t, points, matrices)
            SNAP.append((name, t, X.copy(), M.copy()))
        if log and b % max(1, nb // 6) == 0:
            l = np.linalg.norm(X[B["E"][:, 0]] - X[B["E"][:, 1]], axis=1) / B["L"]
            print(f"  {name} t {t:.2f} pairs {m} stretch {np.percentile(l, [1, 50, 99]).round(3)} deepest {D.min() * 1e3:.1f} mm speed {np.linalg.norm(V, axis=1).mean():.3f} z {X[:, 2].min():.2f}..{X[:, 2].max():.2f}", flush=True)
    print(f"{name}: settled in {time.time() - t0:.0f} s", flush=True)
    if still is not None:
        return dict(X=X, M=M, D=D.copy(), Vel=V)
    return dict(X=X, V=form.unpose(M, X, Wp), W=Wp, M=M, D=D.copy(), Vel=V)


# ------------------------------------------------------------------ finishing: everything is made on the person as it stands (X), W comes from the cloth below
class On:
    """the settled cloth as a ground to work on: from places in the pattern to places in space"""

    def __init__(s, S, R):
        s.S, s.R, s.X, s.W, s.M = S, R, R["X"], R["W"], R["M"]
        s.N = normals(s.X, S["tri"])
        s.tr = {}
        s.tree = cKDTree(s.X)

    def at(s, piece, q):
        """points q (pattern) -> place, normal, weights, direction of x and of y in space"""
        S = s.S
        q = np.asarray(q, float)
        i = S["names"].index(piece)
        if piece not in s.tr:
            t = np.flatnonzero(S["panel"][S["tri2"][:, 0]] == i)
            s.tr[piece] = (t, cKDTree(S["p2"][S["tri2"][t]].mean(1)))
        t, tree = s.tr[piece]
        _, k = tree.query(q, k=min(12, len(t)))
        T2 = S["tri2"][t[k]]                                                # (n, 12, 3)
        a, b, c = S["p2"][T2[..., 0]], S["p2"][T2[..., 1]], S["p2"][T2[..., 2]]
        d = (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * (b[..., 1] - a[..., 1])
        qx, qy = q[:, None, 0] - a[..., 0], q[:, None, 1] - a[..., 1]
        u = (qx * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * qy) / d
        v = ((b[..., 0] - a[..., 0]) * qy - qx * (b[..., 1] - a[..., 1])) / d
        w = np.stack([1 - u - v, u, v], -1)
        j = w.min(-1).argmax(1)
        r = np.arange(len(q))
        w, T3 = w[r, j], S["weld"][T2[r, j]]
        X = np.einsum("nk,nkc->nc", w, s.X[T3])
        wc = np.clip(w, 0, 1); wc /= wc.sum(1, keepdims=True)
        N = np.einsum("nk,nkc->nc", wc, s.N[T3]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        W = np.einsum("nk,nkc->nc", wc, s.W[T3])
        P = s.X[T3]
        e1, e2, dd = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], d[r, j][:, None]
        a, b, c = a[r, j], b[r, j], c[r, j]
        ex = (e1 * (c - a)[:, 1:2] - e2 * (b - a)[:, 1:2]) / dd
        ey = (-e1 * (c - a)[:, :1] + e2 * (b - a)[:, :1]) / dd
        return X, N, W, ex, ey

    def near(s, X, k=4):
        """weights for free points: from the nearest points of the cloth"""
        d, i = s.tree.query(X, k=k)
        w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True)
        return np.einsum("nk,nkc->nc", w, s.W[i])


def tri4(T):
    T = np.asarray(T)
    return T if T.shape[1] == 4 else np.concatenate([T, T[:, 2:]], 1)


def join_pieces(L):
    """several bits of one material -> one piece"""
    o, m = {}, 0
    keys = [k for k in ("V", "W", "uv", "col", "X") if all(k in q for q in L)]
    for k in keys:
        o[k] = np.concatenate([np.asarray(q[k], float) for q in L])
    Q = []
    for q in L:
        Q.append(tri4(q["Q"]) + m)
        m += len(q["X"])
    o["Q"] = np.concatenate(Q)
    return o


def shell(S, R, split=(), shift=None, keep=None):
    """the settled cloth itself as a piece: seams stay welded, except where the pieces named in split = [set of names, ...] meet the others (hard edge, own place in the pattern).
    alpha of col = distance to the next seam or edge (0..40 mm -> 0..1)"""
    names, pan = S["names"], S["panel"]
    grp = np.zeros(len(names), int)
    for g, st in enumerate(split):
        for k in st:
            grp[names.index(k)] = g + 1
    key = S["weld"].astype(np.int64) * 64 + grp[pan]
    u, inv = np.unique(key, return_inverse=True)
    uv = S["p2"].copy()
    for k, f in (shift or {}).items():
        m = pan == names.index(k)
        uv[m] = f(uv[m])
    c = np.bincount(inv)
    UV = np.stack([np.bincount(inv, uv[:, i]) for i in range(2)], 1) / c[:, None]
    d = np.full(len(u), 9.)
    np.minimum.at(d, inv, S["seam"])
    fr = np.full(len(u), 9.)
    np.minimum.at(fr, inv, S["free"])
    w = u // 64
    T = inv[S["tri2"]]
    o = dict(X=R["X"][w], V=R["V"][w], W=R["W"][w], uv=UV, Q=T, seam=d, free=fr, src=w)
    if keep is not None:
        f = keep[o["src"][T]].any(1)
        T = T[f]
        us = np.unique(T)
        m = np.zeros(len(u), int); m[us] = np.arange(len(us))
        o = {k: (m[T] if k == "Q" else v[us]) for k, v in o.items()}
    return o


def chain(T, n):
    """open borders of a net of triangles: list of rings (points in order, cloth on the left)"""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    k = np.sort(e, 1)
    key = k[:, 0].astype(np.int64) * n + k[:, 1]
    u, inv, c = np.unique(key, return_inverse=True, return_counts=True)
    e = e[c[inv] == 1]
    nx = dict(zip(e[:, 0].tolist(), e[:, 1].tolist()))
    out = []
    while nx:
        a = next(iter(nx)); r = [a]
        while r[-1] in nx:
            b = nx.pop(r[-1])
            if b == r[0]:
                r.append(b)
                break
            r.append(b)
        out.append(np.array(r))
    return out


def border(X, T, N, W, th=.004, width=.022, uv=None, use=None, round_=.5, skip=()):
    """thickness of the open borders: the edge turns round and a strip runs back inside. returns a bit dict(X, W, Q, uv, d) (d = 1 at the edge); points of the edge itself are repeated"""
    L = []
    tree = cKDTree(X)
    th_, wd_ = [np.broadcast_to(np.asarray(a, float), (len(X),)) for a in (th, width)]
    for r in chain(T, len(X)):
        shut = r[0] == r[-1]
        q = r[:-1] if shut else r
        P, th, width = X[q], th_[q][:, None], wd_[q][:, None]
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        if not shut:
            t[0], t[-1] = P[1] - P[0], P[-1] - P[-2]
        n = N[q]
        o = np.cross(t, n)                                                  # away from the cloth
        o -= (o * n).sum(1, keepdims=True) * n
        o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12
        for _ in range(2):
            o = .5 * o + .25 * (np.roll(o, 1, 0) + np.roll(o, -1, 0)) if shut else o
        o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12
        I = P - o * width
        _, k = tree.query(I)
        I = I - ((I - X[k]) * N[k]).sum(1, keepdims=True) * N[k] - N[k] * th
        rings = [P, P + o * th * round_ * .8 - n * th * .28, P + o * th * round_ * .8 - n * th * .72, P - n * th, I]
        m = len(q)
        a = np.arange(m) if shut else np.arange(m - 1)
        b = (a + 1) % m
        if len(skip):                                                       # edges that something else covers
            z = np.isin(q, skip)
            a, b = a[~(z[a] & z[b])], b[~(z[a] & z[b])]
        Q = np.concatenate([np.stack([a + i * m, a + (i + 1) * m, b + (i + 1) * m, b + i * m], 1) for i in range(4)])
        d = dict(X=np.concatenate(rings), W=np.concatenate([W[q]] * 5), Q=Q, seam=np.full(5 * m, .04), free=np.concatenate([np.zeros(4 * m), np.full(m, .02)]))
        d["uv"] = np.concatenate([uv[q]] * 5) if uv is not None else np.zeros((5 * m, 2))
        if use is None or use(q):
            L.append(d)
    out = join_pieces([dict(q, V=q["X"]) for q in L])
    out["seam"], out["free"] = [np.concatenate([q[k] for q in L]) for k in ("seam", "free")]
    us = np.unique(out["Q"])                                                # points without a face go
    m = np.zeros(len(out["X"]), int); m[us] = np.arange(len(us))
    return {k: (m[v] if k == "Q" else v[us]) for k, v in out.items()}


def patch(on, piece, poly, h, lift, th=.0025, lines=(), name=""):
    """a sewn-on part (flap, welt, patch pocket, label) cut to the shape poly (pattern of `piece`), lying on the cloth: lift(q) = height above it. closed at the border"""
    C = Cut(h)
    q, T, idx = None, None, None
    C.P[piece] = dict(E=dict(e=np.concatenate([poly, poly[:1]])), lines=list(lines), h=h)
    q, T, idx = C._mesh(piece, {(piece, "e"): max(8, int(round(length(np.concatenate([poly, poly[:1]])) / h)))})
    X, N, W, _, _ = on.at(piece, q)
    lf = np.asarray(lift(q), float)
    # shape between the cut points of the border is kept
    A = X + N * (lf + th)[:, None]
    Nn = normals(A, T)
    if (Nn * N).sum() < 0:
        T = T[:, ::-1]
    b = idx["e"][:-1]
    m = len(b)
    c = q[b].mean(0)
    B1 = X[b] + N[b] * (lf[b] + th * .45)[:, None]
    B2 = X[b] + N[b] * (lf[b] * .2)[:, None]
    t = np.roll(A[b], -1, 0) - np.roll(A[b], 1, 0)
    o = np.cross(t, N[b]); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12
    if (o * (A[b] - A.mean(0))).sum() < 0:
        o = -o
    B1 += o * th * .35
    i = np.arange(m); j = (i + 1) % m; n = len(q)
    r0, r1, r2 = b, n + i, n + m + i
    Q = np.concatenate([np.stack([r0[i], r1[i], r1[j], r0[j]], 1), np.stack([r1[i], r2[i], r2[j], r1[j]], 1)])
    V = np.concatenate([A, B1, B2])
    g = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]])
    if (g[:m] * o).sum() < 0:
        Q = Q[:, ::-1]
    e = segd(np.concatenate([poly, poly[:1]]), q)
    return dict(X=V, W=np.concatenate([W, W[b], W[b]]), Q=np.concatenate([tri4(T), Q]), uv=np.concatenate([q, q[b], q[b]]), seam=np.concatenate([e, np.zeros(2 * m)]))


def button(on, piece, q, r=.0125, th=.0035, lift=.0015, holes=4, n=20):
    """round button with a rim and holes, sewn on at q"""
    X, N, W, ex, ey = [a[0] for a in on.at(piece, np.array([q], float))]
    ex = ex - (ex @ N) * N; ex /= np.linalg.norm(ex); ey = np.cross(N, ex)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = [(r * .97, 0), (r, th * .5), (r * .93, th), (r * .80, th * .94), (r * .70, th * .62), (r * .45, th * .60)]
    P = [X + N * (lift + z) + (np.cos(a)[:, None] * ex + np.sin(a)[:, None] * ey) * k for k, z in prof]
    P.append((X + N * (lift + th * .60))[None])
    V = np.concatenate(P)
    i = np.arange(n); j = (i + 1) % n
    Q = [np.stack([i + k * n, j + k * n, j + (k + 1) * n, i + (k + 1) * n], 1) for k in range(len(prof) - 1)]
    k = (len(prof) - 1) * n
    Q.append(np.stack([i + k, j + k, np.full(n, k + n), np.full(n, k + n)], 1))
    L = [dict(X=V, V=V, Q=np.concatenate(Q), W=np.repeat(W[None], len(V), 0), uv=np.zeros((len(V), 2)), seam=np.full(len(V), .02))]
    for h_ in range(holes):
        b = np.pi / 4 + h_ * np.pi / 2
        c = X + N * (lift + th * .60 + .0003) + (np.cos(b) * ex + np.sin(b) * ey) * r * .24
        a6 = np.linspace(0, 2 * np.pi, 6, endpoint=False)
        v = np.concatenate([c + (np.cos(a6)[:, None] * ex + np.sin(a6)[:, None] * ey) * r * .10, c[None]])
        i6 = np.arange(6)
        L.append(dict(X=v, V=v, Q=np.stack([i6, (i6 + 1) % 6, np.full(6, 6), np.full(6, 6)], 1), W=np.repeat(W[None], 7, 0), uv=np.zeros((7, 2)), seam=np.zeros(7)))
    o = join_pieces(L)
    o["seam"] = np.concatenate([q["seam"] for q in L])
    return o


def iron(X, T, turns=24, a=.42, b=.80, memo={}):
    """takes out what is crumpled finer than the net can carry (a point far beside the middle of its neighbours); soft folds stay as they are.
    T = triangles, X = (n, 3) or (pictures, n, 3).  Edges of the cloth do not move"""
    key = (len(T), X.shape[-2], int(np.asarray(T)[:: max(1, len(T) // 97)].sum()))
    if key not in memo:
        e, c = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0, return_counts=True)
        n = X.shape[-2]
        rim = np.zeros(n, bool); rim[e[c != 2]] = True
        near = rim.copy(); near[e[rim[e[:, 0]], 1]] = True; near[e[rim[e[:, 1]], 0]] = True
        from scipy.sparse import coo_matrix
        A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
        d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        memo[key] = A, d, near | (np.asarray(A.sum(1)).ravel() < 3), e
    A, d, rim, e = memo[key]
    if X.ndim == 3:
        return np.stack([iron(x, T, turns, a, b) for x in X])
    X = np.array(X, float)
    l = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1)
    size = np.median(l)
    for i in range(turns):
        m = (A @ X) / d[:, None]
        if i % 6 == 0:
            r = np.linalg.norm(X - m, axis=1) / size
            w = np.where(rim, 0, ss(r, a, b))
            for _ in range(2):                                              # and what lies round it, or a step stays
                w = np.maximum(w, .8 * (A @ w) / d * 2).clip(0, 1)
            w = np.where(rim, 0, w)
            if w.max() < .02:
                break
        X += (m - X) * (.6 * w)[:, None]
    return X


def straighten(S, R, lines, passes=8, reach=.018, k=1.):
    """irons lines (points in order: fold line, crease, front edge) smooth and takes the cloth beside them along"""
    X = R["X"].copy()
    I, D = [], []
    for q in lines:
        q = np.asarray(q)
        P = X[q].copy()
        for _ in range(passes):
            P[1:-1] = .5 * P[1:-1] + .25 * (P[2:] + P[:-2])
        I.append(q); D.append((P - X[q]) * k)
    I, D = np.concatenate(I), np.concatenate(D)
    d, j = cKDTree(X[I]).query(X, k=3)
    w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True)
    X += np.einsum("nk,nkc->nc", w, D[j]) * np.exp(-(d[:, :1] / reach) ** 2)
    X[I] = R["X"][I] + D
    return dict(R, X=X, V=form.unpose(R["M"], X, R["W"]))


def pressed(on, k=35., far=.05, only=None):
    """steam iron: a pull towards the cloth below (m/s2)"""
    def f(t, X):
        d, i = on.tree.query(X)
        a = -on.N[i] * (k * (d < far) * min(1., t / .1))[:, None]
        if only is not None:
            a *= only[:, None]
        return a
    return f


def tube(P, r, W, n=6, N=None):
    """cord along the points P"""
    P = np.asarray(P, float)
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    u = np.cross(t, [.31, .2, .93]) if N is None else np.cross(t, N)
    u /= np.linalg.norm(u, axis=1)[:, None] + 1e-12
    v = np.cross(t, u)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    X = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])).reshape(-1, 3)
    m = len(P)
    i, k = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    i, k = i.ravel(), k.ravel()
    Q = np.stack([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k], 1)
    g = np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]])
    if (g * (X[Q[:, 0]] - P[Q[:, 0] // n])).sum() < 0:
        Q = Q[:, ::-1]
    return dict(X=X, W=np.repeat(W, n, 0), Q=Q, uv=np.zeros((m * n, 2)), seam=np.full(m * n, .02))
