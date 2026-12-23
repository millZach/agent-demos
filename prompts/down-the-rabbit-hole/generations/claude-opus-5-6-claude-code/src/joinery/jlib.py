"""Joinery kit: boards, mitred mouldings, turnings, fretwork and carving with per-board grain and wear data.

Every mesh carries: UVMap (metres, u along the grain, random offset per board), E1/E2 (distance in metres to the four
arrises of a face, so wear is exact without dense meshes), bid (board random r,g,b and end-grain flag), ao (baked
occlusion per vertex), cav (carving or moulding hollows).
"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree

R = random.Random(7)
FAR = 1.0


def seed(s):
    global R
    R = random.Random(s)


# ---------------------------------------------------------------- mesh container
class Part:
    def __init__(self, name, origin=(0, 0, 0), rot=None):
        self.up = None; self.name = name; self.origin = Vector(origin); self.rot = rot or Matrix.Identity(3)
        self.V = []; self.G = []; self.N = []; self.C = []; self.F = []; self.UV = []; self.E = []; self.B = []; self.M = []
        self.n = 0; self.xf = None; self.mats = []

    def add(self, V, N, F, UV, E, mat, bid=None, cav=None, gnd=None):
        """V,N (n,3); F list of index tuples; UV, E flat lists per corner"""
        V = np.asarray(V, float).reshape(-1, 3); N = np.asarray(N, float).reshape(-1, 3)
        if self.xf is not None:
            m = np.array(self.xf.to_3x3()); t = np.array(self.xf.translation)
            V = V @ m.T + t; N = N @ np.linalg.inv(m)
            if np.linalg.det(m) < 0:
                UV2 = []; E2 = []; F2 = []; k = 0
                for f in F:
                    q = len(f); F2.append(tuple(reversed(f)))
                    UV2 += list(reversed(UV[k:k + q])); E2 += list(reversed(E[k:k + q])); k += q
                F, UV, E = F2, UV2, E2
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if mat not in self.mats: self.mats.append(mat)
        mi = self.mats.index(mat)
        b = bid or newbid()
        self.G.append(np.zeros(len(V)) if gnd is None else np.asarray(gnd, float)); self.V.append(V); self.N.append(N); self.C.append(np.zeros(len(V)) if cav is None else np.asarray(cav, float))
        o = self.n
        self.F += [tuple(i + o for i in f) for f in F]
        self.UV += UV; self.E += E; self.B += [b] * len(F); self.M += [mi] * len(F)
        self.n += len(V)


def newbid(end=0.0):
    return (R.random(), R.random(), R.random(), end)


class Asset:
    def __init__(self, name):
        self.name = 'JNR_' + name; self.body = Part(self.name); self.parts = [self.body]; self.shelves = []; self.moving = []
        self.note = ''; self.kind = 'wall'

    def part(self, suffix, origin, rot=None, axis='z', note=''):
        p = Part(self.name + '__' + suffix, origin, rot); self.parts.append(p)
        if axis: self.moving.append(dict(object=p.name, axis=axis, note=note, origin=[round(v, 4) for v in origin]))
        return p

    def shelf(self, z, x0, x1, yf, yb, ch, tilt=0.):
        self.shelves.append(dict(z=round(z, 4), x0=round(x0, 4), x1=round(x1, 4), y_front=round(yf, 4), y_back=round(yb, 4), clear_h=round(ch, 4), slope=round(-math.sin(math.radians(tilt)), 5)))


# ---------------------------------------------------------------- boards
def lines(a, b, bv, step):
    L = b - a; out = [a + bv]
    for g in (.010, .035):
        if L > 4 * g: out.append(a + g)
    if .07 < L <= .14: out.append(a + .024)
    lo = out[-1]; hi = b - (lo - a)
    mid = [(a + b) / 2] if .04 < L <= .07 else []
    if L > .14:
        n = max(1, int(round((hi - lo) / step)))
        out += [lo + (hi - lo) * i / n for i in range(1, n)]
    tail = [a + b - v for v in reversed(out[:len([v for v in out if v - a <= .036])])]
    out += tail
    r = []
    for v in sorted(out + mid):
        if not r or v - r[-1] > 1e-6: r.append(v)
    return r


AX = 'xyz'


def board(p, x0, x1, y0, y1, z0, z1, grain='x', mat='pine', bv=.0014, sag=0., wob=0., step=.16, bid=None, skip='', bow=0., dish=0.):
    """bevelled box. sag: dip in z at mid x; bow: bulge in y along z; wob: hand-cut unevenness; skip: faces left out e.g. '+y'"""
    lo = [min(x0, x1), min(y0, y1), min(z0, z1)]; hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
    bv = min(bv, min(hi[i] - lo[i] for i in range(3)) * .3)
    L = [lines(lo[i], hi[i], bv, step) for i in range(3)]
    g = AX.index(grain); b = bid or newbid(); uo, vo = R.random() * 7, R.random() * 7
    V = []; N = []; F = []; UV = []; E = []; idx = {}
    sk = {(AX.index(s[1]), 1 if s[0] == '+' else -1) for s in skip.split()}

    def uvof(q, c):
        o = [i for i in range(3) if i != c]
        if g == c: return (q[o[0]] * .12 + uo, q[o[1]] + vo)
        w = [i for i in o if i != g][0]
        return (q[g] + uo, q[w] + vo + (.37 * c + q[c] * .9))
    for c in range(3):
        a_, b_ = [i for i in range(3) if i != c]
        for s in (-1, 1):
            ids = {}
            for i, u in enumerate(L[a_]):
                for j, v in enumerate(L[b_]):
                    q = [0, 0, 0]; q[a_] = u; q[b_] = v; q[c] = hi[c] if s > 0 else lo[c]
                    ids[i, j] = len(V); V.append(q); n = [0, 0, 0]; n[c] = s; N.append(n)
            idx[c, s] = ids
            if (c, s) in sk: continue
            flip = (s < 0) ^ (c == 1)
            for i in range(len(L[a_]) - 1):
                for j in range(len(L[b_]) - 1):
                    f = [ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]]
                    if flip: f.reverse()
                    F.append(tuple(f))
                    for k in f:
                        q = V[k]; UV.append(uvof(q, c))
                        E.append((q[a_] - lo[a_], hi[a_] - q[a_], q[b_] - lo[b_], hi[b_] - q[b_]))
    # edge strips
    for c in range(3):
        for d in range(c + 1, 3):
            e = 3 - c - d
            for s in (-1, 1):
                for t in (-1, 1):
                    if (c, s) in sk and (d, t) in sk: continue

                    def vid(face, sf, other, so, k):
                        oa = [i for i in range(3) if i != face]
                        m = {e: k, other: (len(L[other]) - 1 if so > 0 else 0)}
                        return idx[face, sf][m[oa[0]], m[oa[1]]]
                    for k in range(len(L[e]) - 1):
                        f = [vid(c, s, d, t, k), vid(c, s, d, t, k + 1), vid(d, t, c, s, k + 1), vid(d, t, c, s, k)]
                        A = [Vector(V[i]) for i in f]; nn = (A[1] - A[0]).cross(A[3] - A[0]); w = [0, 0, 0]; w[c] = s; w[d] = t
                        if nn.dot(Vector(w)) < 0: f.reverse()
                        F.append(tuple(f)); face = c if c != g else d
                        for i in f: UV.append(uvof(V[i], face)); E.append((0, 0, 0, 0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                i = [len(l) - 1 if s > 0 else 0 for l, s in zip(L, (sx, sy, sz))]
                f = [idx[0, sx][i[1], i[2]], idx[1, sy][i[0], i[2]], idx[2, sz][i[0], i[1]]]
                if sx * sy * sz < 0: f.reverse()
                F.append(tuple(f))
                for k in f: UV.append(uvof(V[k], 1 if g != 1 else 0)); E.append((0, 0, 0, 0))
    V = np.array(V, float)
    if sag:
        t = (V[:, 0] - lo[0]) / (hi[0] - lo[0]); V[:, 2] -= sag * (1 - (2 * t - 1) ** 2)
    if bow:
        t = (V[:, 2] - lo[2]) / (hi[2] - lo[2]); V[:, 1] -= bow * (1 - (2 * t - 1) ** 2)
    if dish:
        cx = (lo[0] + hi[0]) / 2; q = np.exp(-((V[:, 0] - cx) / ((hi[0] - lo[0]) * .24)) ** 2) * np.clip((V[:, 2] - lo[2]) / (hi[2] - lo[2]), 0, 1)
        fr = np.clip((hi[1] - V[:, 1]) / (hi[1] - lo[1]), 0, 1); V[:, 2] -= dish * q * (.45 + .75 * fr)
    if wob: V += wobble(V, wob)
    p.add(V, N, F, UV, E, mat, b)
    return b


def wobble(V, amp):
    o = [R.random() * 6.28 for _ in range(6)]
    W = np.zeros_like(V)
    k = 9.0
    W[:, 0] = np.sin(V[:, 2] * k + o[0]) * .6 + np.sin(V[:, 2] * 2.7 * k + o[1]) * .3
    W[:, 1] = np.sin(V[:, 0] * k * .8 + o[2]) * .6 + np.sin(V[:, 2] * k + o[3]) * .4
    W[:, 2] = np.sin(V[:, 0] * k + o[4]) * .6 + np.sin(V[:, 0] * 2.3 * k + o[5]) * .3
    return W * amp


# ---------------------------------------------------------------- profiles
def arc(cx, cy, r, a0, a1, n=5):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bez(a, b, c, d, n=8):
    o = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        o.append(tuple(u ** 3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)))
    return o


def ogee(a, b, n=8, v=True):
    """s-curve from a to b; v: starts and ends running along t (second axis)"""
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if v: return bez(a, (a[0], a[1] + (b[1] - a[1]) * .6), (b[0], b[1] - (b[1] - a[1]) * .6), b, n)
    return bez(a, (a[0] + (b[0] - a[0]) * .6, a[1]), (b[0] - (b[0] - a[0]) * .6, b[1]), b, n)


def area(P):
    return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2


def clean(P, eps=1e-5, closed=False):
    o = []
    for q in P:
        if not o or math.hypot(q[0] - o[-1][0], q[1] - o[-1][1]) > eps: o.append((float(q[0]), float(q[1])))
    if closed and len(o) > 2 and math.hypot(o[0][0] - o[-1][0], o[0][1] - o[-1][1]) < eps: o.pop()
    return o


def prof(P, closed=False, e=.0006, ang=28, orient=True):
    """returns list of (s,t,ns,nt,arris,hollow,len). exterior is on the right of the walk"""
    P = clean(P, closed=closed)
    if orient and area(P) < 0: P = P[::-1]
    n = len(P); out = []; dist = 0
    for i in range(n):
        a = P[i - 1] if (i > 0 or closed) else None; b = P[i]; c = P[(i + 1) % n] if (i < n - 1 or closed) else None
        d0 = d1 = None
        if a: l0 = math.hypot(b[0] - a[0], b[1] - a[1]); d0 = ((b[0] - a[0]) / l0, (b[1] - a[1]) / l0)
        if c: l1 = math.hypot(c[0] - b[0], c[1] - b[1]); d1 = ((c[0] - b[0]) / l1, (c[1] - b[1]) / l1)
        if i > 0: dist += l0
        if d0 is None: d0 = d1; l0 = 1
        if d1 is None: d1 = d0; l1 = 1
        cr = d0[0] * d1[1] - d0[1] * d1[0]; dt = d0[0] * d1[0] + d0[1] * d1[1]; tn = math.degrees(math.atan2(cr, dt))
        if abs(tn) > ang:
            k0 = min(e, l0 * .35); k1 = min(e, l1 * .35); ar = 1 if tn > 0 else 0; ho = 1 - ar
            out.append((b[0] - d0[0] * k0, b[1] - d0[1] * k0, d0[1], -d0[0], ar, ho, dist - k0))
            out.append((b[0] + d1[0] * k1, b[1] + d1[1] * k1, d1[1], -d1[0], ar, ho, dist + k1))
        else:
            m = (d0[0] + d1[0], d0[1] + d1[1]); l = math.hypot(*m) or 1
            out.append((b[0], b[1], m[1] / l, -m[0] / l, 0, 0, dist))
    return out


def arrisdist(Q, closed=False):
    """distance along the profile to the nearest arris"""
    D = []
    tot = Q[-1][6] + (math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) if closed else 0)
    A = [q[6] for q in Q if q[4]]
    for q in Q:
        d = FAR
        for a in A:
            x = abs(a - q[6]); d = min(d, x, tot - x if closed else FAR)
        D.append(0 if q[4] else d)
    return D


def segdist(Q, closed=False):
    """per profile segment: (distance back to the last arris, distance on to the next) at each end, exact on flat faces"""
    A = [q[6] for q in Q if q[4]]; n = len(Q); tot = Q[-1][6] + (math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) if closed else 0); out = []
    if closed and A: A = [a - tot for a in A] + A + [a + tot for a in A]
    for j in range(n if closed else n - 1):
        s0 = Q[j][6]; s1 = Q[j + 1][6] if j < n - 1 else tot
        if Q[j][4] and Q[(j + 1) % n][4] and s1 - s0 < .0035 and s1 - s0 <= 1.3e-3 * 2.2: out.append(((0, 0), (0, 0))); continue
        a = max([v for v in A if v <= s0 + 1e-9], default=-FAR); b = min([v for v in A if v >= s1 - 1e-9], default=tot + FAR)
        out.append(((s0 - a, b - s0), (s1 - a, b - s1)))
    return out


def sweep(p, path, P, mat, nb=(0, 0, 1), closed=False, smooth=False, bid=None, gap=.00015, step=.16, caps=True, wear=1, wob=0.):
    """moulding along a path. profile (s,t): s = path direction x nb, t = nb. Corners are mitred, one board per run."""
    nb = Vector(nb).normalized(); pts = [Vector(q) for q in path]
    n = len(pts); segs = n if closed else n - 1
    Q = prof(P); D = arrisdist(Q); m = len(Q)
    SD = segdist(Q)
    dirs = [(pts[(i + 1) % n] - pts[i]).normalized() for i in range(segs)]
    side = [d.cross(nb).normalized() for d in dirs]

    def mit(i):  # offset direction at path vertex i
        if not closed and i == 0: return side[0]
        if not closed and i == n - 1: return side[-1]
        a, b = side[(i - 1) % segs], side[i % segs]; v = a + b
        return v / max(v.length_squared / 2, .15)
    MI = [mit(i) for i in range(n)]
    uo, vo = R.random() * 7, R.random() * 7

    def cap(at, sd, dr, B):
        poly = [Vector((q[0], q[1], 0)) for q in Q]
        tr = geometry.tessellate_polygon([poly])
        VV = [at + sd * q[0] + nb * q[1] for q in Q]; F = []
        for t in tr:
            a, b, c = [VV[i] for i in t]
            F.append(tuple(t) if (b - a).cross(c - a).dot(dr) > 0 else tuple(reversed(t)))
        UV = [(Q[i][0] * .12 + uo, Q[i][1] + vo) for f in F for i in f]
        p.add(VV, [dr] * m, F, UV, [(FAR,) * 4] * len(UV), mat, B[:3] + (1.0,))
    if smooth:
        B = bid or newbid(); V = []; N = []; cav = []; F = []; UV = []; E = []; ln = [0]
        for i in range(1, n + (1 if closed else 0)): ln.append(ln[-1] + (pts[i % n] - pts[i - 1]).length)
        cnt = n + 1 if closed else n
        for i in range(cnt):
            o = MI[i % n]; so = o.normalized()
            for q in Q:
                V.append(pts[i % n] + o * q[0] + nb * q[1]); N.append(so * q[2] + nb * q[3]); cav.append(q[5])
        for i in range(cnt - 1):
            for j in range(m - 1):
                f = (i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1); F.append(f[::1])
                for k in f: a, b = divmod(k, m); UV.append((ln[a] + uo, Q[b][6] + vo)); E.append(SD[j][b - j] + (FAR, FAR))
        F, UV, E = orient(V, N, F, UV, E)
        p.add(V, N, F, UV, E, mat, B, cav)
        if caps and not closed: cap(pts[0], side[0], -dirs[0], B); cap(pts[-1], side[-1], dirs[-1], B)
        return
    for i in range(segs):
        a, b = pts[i], pts[(i + 1) % n]; ma, mb = MI[i], MI[(i + 1) % n]; L = (b - a).length; d = dirs[i]
        B = bid or newbid(); uo, vo = R.random() * 7, R.random() * 7
        T = [0] + [min(.5, x / L) for x in (.012, .04)] if L > .15 else [0]
        k = max(1, int(round(L / step))); T = sorted(set(T + [1 - t for t in T] + ([j / k for j in range(1, k)] if L > .3 else [])))
        V = []; N = []; cav = []; F = []; UV = []; E = []
        for t in T:
            for q in Q:
                A = a + ma * q[0] + d * gap; C = b + mb * q[0] - d * gap
                V.append(A.lerp(C, t) + nb * q[1]); N.append(side[i] * q[2] + nb * q[3]); cav.append(q[5])
        for x in range(len(T) - 1):
            for j in range(m - 1):
                f = (x * m + j, (x + 1) * m + j, (x + 1) * m + j + 1, x * m + j + 1); F.append(f)
                for k_ in f: c, e = divmod(k_, m); UV.append((T[c] * L + uo, Q[e][6] + vo)); E.append(SD[j][e - j] + (FAR, FAR))
        F, UV, E = orient(V, N, F, UV, E)
        V = np.array([tuple(v) for v in V])
        if wob: V += wobble(V, wob)
        p.add(V, N, F, UV, E, mat, B, cav)
        if caps and not closed and i == 0: cap(pts[0], side[0], -d, B)
        if caps and not closed and i == segs - 1: cap(pts[-1], side[-1], d, B)


def orient(V, N, F, UV, E):
    f = F[len(F) // 2]; bad = 0; tot = 0
    for f in F[::max(1, len(F) // 40)]:
        a, b, c = [Vector(V[i]) for i in f[:3]]; n = (b - a).cross(c - a)
        s = n.dot(Vector(N[f[0]]) + Vector(N[f[2]])); tot += 1; bad += s < 0
    if bad * 2 > tot:
        U2 = []; E2 = []; F2 = []; k = 0
        for f in F:
            q = len(f); F2.append(tuple(reversed(f))); U2 += UV[k:k + q][::-1]; E2 += E[k:k + q][::-1]; k += q
        return F2, U2, E2
    return F, UV, E


# ---------------------------------------------------------------- turning
def lathe(p, P, mat, at=(0, 0, 0), axis=(0, 0, 1), seg=20, bid=None, scale=(1, 1), e=.0005):
    """P: (radius, along axis)"""
    ax = Vector(axis).normalized(); ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
    u = ref.cross(ax).normalized(); v = ax.cross(u); at = Vector(at)
    Q = prof(P, e=e); SD = segdist(Q); m = len(Q); rm = max(q[0] for q in Q); uo, vo = R.random() * 7, R.random() * 7
    V = []; N = []; cav = []; F = []; UV = []; E = []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg; dr = u * math.cos(a) * scale[0] + v * math.sin(a) * scale[1]
        for q in Q: V.append(at + dr * max(q[0], 0) + ax * q[1]); N.append(dr * q[2] + ax * q[3] + dr * 1e-5); cav.append(q[5])
    for i in range(seg):
        for j in range(m - 1):
            f = [i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1]
            if Q[j][0] < 1e-6: f = [f[0], f[2], f[3]]
            elif Q[j + 1][0] < 1e-6: f = [f[0], f[1], f[2]]
            F.append(tuple(f))
            for k in f: a, b = divmod(k, m); UV.append((Q[b][1] + uo, a / seg * 6.28 * rm + vo)); E.append(SD[j][b - j] + (FAR, FAR))
    F, UV, E = orient(V, N, F, UV, E)
    p.add(V, N, F, UV, E, mat, bid, cav)


# ---------------------------------------------------------------- fretwork: any outline with holes, bevelled
def inside(x, y, loop):
    c = False; n = len(loop); j = n - 1
    for i in range(n):
        a, b = loop[i], loop[j]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        j = i
    return c


def fret(p, outer, t, mat, holes=(), O=(0, 0, 0), U=(1, 0, 0), W=(0, 0, 1), grain='u', bv=.0014, bid=None, grid=.03, back=True, ang=28):
    """plate with front face on the plane O + a*U + b*W, thickness t going away from the viewer (-(U x W))"""
    O = Vector(O); U = Vector(U).normalized(); W = Vector(W).normalized(); Nf = U.cross(W)
    b = bid or newbid(); uo, vo = R.random() * 7, R.random() * 7
    outer = clean(outer, closed=True); outer = outer if area(outer) > 0 else outer[::-1]
    loops = [outer]
    for h in holes:
        h = clean(h, closed=True); loops.append(h if area(h) < 0 else h[::-1])
    e = bv * 2.2
    QS = [prof(l, closed=True, e=e, orient=False, ang=ang) for l in loops]
    w3 = lambda s, k, d: O + U * s + W * k - Nf * d
    uv = (lambda s, k: (s + uo, k + vo)) if grain == 'u' else (lambda s, k: (k + uo, s + vo))
    # flats
    pts = []; edges = []; ins = []
    for Q in QS:
        o = len(pts); m = len(Q); lp = [(q[0] - q[2] * bv, q[1] - q[3] * bv) for q in Q]; ins.append(lp)
        pts += lp; edges += [(o + i, o + (i + 1) % m) for i in range(m)]
    allseg = [(l[i], l[(i + 1) % len(l)]) for l in ins for i in range(len(l))]
    x0 = min(q[0] for q in ins[0]); x1 = max(q[0] for q in ins[0]); y0 = min(q[1] for q in ins[0]); y1 = max(q[1] for q in ins[0])
    S = np.array(allseg)

    def sd(x, y):
        a = S[:, 0]; d = S[:, 1] - a; k = np.clip(((x - a[:, 0]) * d[:, 0] + (y - a[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-12), 0, 1)
        return float(np.sqrt((a[:, 0] + d[:, 0] * k - x) ** 2 + (a[:, 1] + d[:, 1] * k - y) ** 2).min())
    if grid:
        nx = max(2, int((x1 - x0) / grid)); ny = max(2, int((y1 - y0) / grid))
        for i in range(1, nx):
            for j in range(1, ny):
                x = x0 + (x1 - x0) * i / nx + (j % 2) * .003; y = y0 + (y1 - y0) * j / ny
                if inside(x, y, ins[0]) and not any(inside(x, y, h) for h in ins[1:]) and sd(x, y) > grid * .3: pts.append((x, y))
    r = geometry.delaunay_2d_cdt([Vector(q) for q in pts], edges, [], 1, 1e-7)
    vv, ff = r[0], r[2]
    good = []
    for f in ff:
        x = sum(vv[i].x for i in f) / len(f); y = sum(vv[i].y for i in f) / len(f)
        if inside(x, y, ins[0]) and not any(inside(x, y, h) for h in ins[1:]): good.append(tuple(f))
    dst = [min(sd(v.x, v.y) + bv, FAR) if grid else .5 for v in vv]
    for side in ((0, 1), (t, -1)) if back else ((0, 1),):
        V = [w3(v.x, v.y, side[0]) for v in vv]; N = [Nf * side[1]] * len(vv); F = []; UV = []; E = []
        for f in good:
            A = area([vv[i] for i in f]); g = f if (A > 0) == (side[1] > 0) else f[::-1]
            F.append(g)
            for i in g: UV.append(uv(vv[i].x, vv[i].y)); E.append((dst[i], FAR, FAR, FAR))
        p.add(V, N, F, UV, E, mat, b)
    for Q, lp in zip(QS, ins):
        m = len(Q); V = []; N = []; F = []; UV = []; E = []
        Q2 = Q + [Q[0]]; L2 = lp + [lp[0]]; sq = segdist(Q, True); per = Q[-1][6]
        for q, l in zip(Q2, L2):
            sn = U * q[2] + W * q[3]
            V += [w3(l[0], l[1], 0), w3(q[0], q[1], bv), w3(q[0], q[1], t - bv), w3(l[0], l[1], t)]
            N += [Nf, sn, sn, -Nf]
        for i in range(m):
            for j in range(3):
                f = (i * 4 + j, i * 4 + j + 1, i * 4 + 5 + j, i * 4 + 4 + j); F.append(f)
                for k in f:
                    a, c = divmod(k, 4); q = Q2[a]
                    if j == 1: UV.append(uv(q[0] + (bv if c == 1 else t) * .5, q[1] + (0 if c == 1 else t) * .8)); E.append((0 if c == 1 else t, t if c == 1 else 0) + sq[i][a - i])
                    else: UV.append(uv(q[0], q[1])); E.append((0, 0, 0, 0))
        F, UV, E = orient(V, N, F, UV, E)
        p.add(V, N, F, UV, E, mat, b)
    return b


# ---------------------------------------------------------------- panels
def fielded(p, x0, x1, z0, z1, y, mat, field=.045, rise=.007, grain='z', bid=None, step=.004, flat=.0):
    """raised and fielded panel: thin tongue, bevelled margin, small vertical step, raised field. y = front of the tongue"""
    b = bid or newbid(); uo, vo = R.random() * 7, R.random() * 7
    lin = lambda i: (rise - .0022) * i / field
    rg = [(0, 0)] + [(i, lin(i)) for i in (.0035, .009, .020) if i < field * .8] + [(field, rise - .0022), (field + .0006, rise - .0004), (field + .0016, rise), (field + .02, rise), (field + .05, rise)]
    if flat: rg = [(0, 0), (.012, 0), (.05, 0)]
    mx = min(x1 - x0, z1 - z0) / 2
    rg = [r for r in rg if r[0] < mx * .92]
    V = []; N = []; F = []; UV = []; E = []

    def uvf(x, z): return (z + uo, x + vo) if grain == 'z' else (x + uo, z + vo)
    sides = [((x0, z0), (x1, z0), (0, -1)), ((x1, z0), (x1, z1), (1, 0)), ((x1, z1), (x0, z1), (0, 1)), ((x0, z1), (x0, z0), (-1, 0))]
    cen = lambda x, z, i: (min(max(x, x0 + i), x1 - i), min(max(z, z0 + i), z1 - i))
    for (a, c, o) in sides:
        for k in range(len(rg) - 1):
            (i0, h0), (i1, h1) = rg[k], rg[k + 1]; L = math.hypot(i1 - i0, h1 - h0); ny = (i1 - i0) / L; no = (h1 - h0) / L
            f = []
            for (q, i, h) in ((a, i0, h0), (c, i0, h0), (c, i1, h1), (a, i1, h1)):
                x, z = cen(q[0], q[1], i); f.append(len(V)); V.append((x, y - h, z)); N.append((o[0] * no, -ny, o[1] * no)); UV.append(uvf(x, z))
                E.append((abs(i - field) if not (field - 1e-6 <= rg[k][0] and rg[k + 1][0] <= field + .0017) else 0, FAR, FAR, FAR))
            F.append(tuple(f))
    i, h = rg[-1]; f = []
    xs = np.linspace(x0 + i, x1 - i, max(2, int((x1 - x0 - 2 * i) / .1) + 1)); zs = np.linspace(z0 + i, z1 - i, max(2, int((z1 - z0 - 2 * i) / .1) + 1))
    o = len(V)
    for x in xs:
        for z in zs: V.append((x, y - h, z)); N.append((0, -1, 0))
    nz = len(zs)
    for a in range(len(xs) - 1):
        for c in range(nz - 1):
            f = (o + a * nz + c, o + (a + 1) * nz + c, o + (a + 1) * nz + c + 1, o + a * nz + c + 1); F.append(f)
            for k in f: UV.append(uvf(V[k][0], V[k][2])); E.append((.05, FAR, FAR, FAR))
    p.add(V, N, F, UV, E, mat, b)


# ---------------------------------------------------------------- carving
def carve(p, H, x0, x1, z0, z1, y, mat, budget=5000, grain='x', bid=None, map3=None, punch=True):
    """relief from a height picture (metres, row 0 at z0). Points gather where the relief bends."""
    ny, nx = H.shape; dx = (x1 - x0) / (nx - 1); dz = (z1 - z0) / (ny - 1)
    gz, gx = np.gradient(H, dz, dx)
    def blur(A, k):
        for ax in (0, 1):
            c = np.cumsum(np.pad(A, [(k + 1, k) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), axis=ax)
            A = (np.take(c, range(2 * k + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * k - 1), ax)) / (2 * k + 1)
        return A
    # fine grid, then quadric collapse: ridges and gouge walls stay crisp
    import os, hashlib
    key = '/root/work/alice/cache/joinery/' + hashlib.md5(H.astype('f').tobytes() + repr((round(dx, 7), round(dz, 7), budget)).encode()).hexdigest() + '.npz'
    if os.path.exists(key): q_ = np.load(key); P3 = q_['P']; T3 = [tuple(t) for t in q_['T'].tolist()]
    else:
        st = max(1, int(round(.0017 / dx))); jx = np.unique(np.append(np.arange(0, nx, st), nx - 1)); jy = np.unique(np.append(np.arange(0, ny, st), ny - 1)); a, b = len(jx), len(jy)
        gx_, gz_ = np.meshgrid(jx, jy); co = np.stack([gx_.ravel() * dx, H[gz_, gx_].ravel(), gz_.ravel() * dz], 1); q = (np.arange(b - 1)[:, None] * a + np.arange(a - 1)[None]).ravel()
        me = bpy.data.meshes.new('tmp'); me.from_pydata(co.tolist(), [], np.stack([q, q + 1, q + a + 1, q + a], 1).tolist()); ob = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = min(1., budget * 2 / (len(q) * 2)); md.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg).to_mesh()
        P3 = np.empty(len(ev.vertices) * 3, 'f'); ev.vertices.foreach_get('co', P3); P3 = P3.reshape(-1, 3).astype(float); T3 = [tuple(p_.vertices) for p_ in ev.polygons]; ob.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
        os.makedirs(os.path.dirname(key), exist_ok=True); np.savez(key, P=P3, T=np.array(T3))
    P = P3[:, [0, 2]]; r = ([Vector(v) for v in P], None, T3); fx = np.clip((P[:, 0] / dx).round().astype(int), 0, nx - 1); fz = np.clip((P[:, 1] / dz).round().astype(int), 0, ny - 1)
    h = P3[:, 1]; gxs, gzs = blur(gx, 1), blur(gz, 1)
    N = np.stack([-gxs[fz, fx], -np.ones(len(h)), -gzs[fz, fx]], 1)
    hol = blur(H, max(2, int(.005 / dx))) - H; cav = np.clip(hol[fz, fx] / .0016, 0, 1); hi = np.clip(-hol[fz, fx] / .0016, 0, 1)
    V = np.stack([x0 + P[:, 0], y - h, z0 + P[:, 1]], 1)
    uo, vo = R.random() * 7, R.random() * 7; F = []; UV = []; E = []
    for f in r[2]:
        f = tuple(f)
        if area([r[0][i] for i in f]) < 0: f = f[::-1]
        F.append(f)
        for i in f:
            UV.append((P[i, 0] + uo, P[i, 1] + vo) if grain == 'x' else (P[i, 1] + uo, P[i, 0] + vo)); E.append((.0005 + .008 * (1 - hi[i]), FAR, FAR, FAR))
    if map3 is not None: V, N = map3(V, N)
    g = np.clip(1 - H[fz, fx] / (.16 * H.max()), 0, 1) if punch else None
    p.add(V, N, F, UV, E, mat, bid, cav, g)


# ---------------------------------------------------------------- finish: objects, occlusion, file
_mats = {}


def finish(A, getmat, rays=18, reach=.30):
    col = bpy.data.collections.new(A.name); bpy.context.scene.collection.children.link(col)
    dat = []; av = []; af = []; off = 0
    for p in A.parts:
        if not p.V: continue
        V = np.concatenate(p.V); N = np.concatenate(p.N); C = np.concatenate(p.C)
        M = Matrix.Translation(p.origin) @ p.rot.to_4x4()
        W = V @ np.array(p.rot).T + np.array(p.origin); NW = N @ np.array(p.rot).T
        dat.append((p, V, N, C, W, NW)); av.append(W); af += [tuple(i + off for i in f) for f in p.F]; off += len(V)
    AV = np.concatenate(av); bvh = BVHTree.FromPolygons(AV.tolist(), af, epsilon=0)
    rng = np.random.default_rng(3); k = np.arange(rays); ph = k * 2.39996; rr = np.sqrt((k + .5) / rays)
    DL = np.stack([rr * np.cos(ph), rr * np.sin(ph), np.sqrt(1 - rr ** 2)], 1)
    objs = []; tris = 0; body = None
    for p, V, N, C, W, NW in dat:
        n = len(V); ao = np.ones(n); a2 = np.ones(n); ray = bvh.ray_cast
        h = np.where(np.abs(NW[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); t = np.cross(h, NW); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; b = np.cross(NW, t)
        O = (W + NW * .0009).tolist()
        for i in range(n):
            a = .7 * i; ca, sa = math.cos(a), math.sin(a)
            D = (DL[:, 0:1] * ca - DL[:, 1:2] * sa) * t[i] + (DL[:, 0:1] * sa + DL[:, 1:2] * ca) * b[i] + DL[:, 2:3] * NW[i]
            s = 0.; s2 = 0.; o = O[i]
            for d in D.tolist():
                q = ray(o, d, reach)[3]
                if q is not None:
                    s += 1 - q / reach
                    if q < .035: s2 += 1 - q / .035
            ao[i] = 1 - s / rays; a2[i] = 1 - s2 / rays
        me = bpy.data.meshes.new(p.name); me.from_pydata(V.tolist(), [], p.F); me.update()
        for l in ('UVMap', 'E1', 'E2'): me.uv_layers.new(name=l, do_init=False)
        uv = np.array(p.UV, 'f'); E = np.array(p.E, 'f')
        me.uv_layers['UVMap'].data.foreach_set('uv', uv.ravel()); me.uv_layers['E1'].data.foreach_set('uv', E[:, :2].ravel()); me.uv_layers['E2'].data.foreach_set('uv', E[:, 2:].ravel())
        a = me.attributes.new('bid', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.array(p.B, 'f').ravel())
        a = me.attributes.new('ao', 'FLOAT', 'POINT'); a.data.foreach_set('value', ao.astype('f'))
        a = me.attributes.new('crv', 'FLOAT', 'POINT'); a.data.foreach_set('value', a2.astype('f'))
        a = me.attributes.new('gnd', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(p.G).astype('f'))
        a = me.attributes.new('cav', 'FLOAT', 'POINT'); a.data.foreach_set('value', C.astype('f'))
        for m in p.mats: me.materials.append(getmat(m))
        me.polygons.foreach_set('material_index', p.M); me.polygons.foreach_set('use_smooth', [True] * len(p.F))
        me.normals_split_custom_set_from_vertices(N.tolist())
        o = bpy.data.objects.new(p.name, me); col.objects.link(o); o.matrix_world = Matrix.Translation(p.origin) @ p.rot.to_4x4()
        if body is None: body = o
        else:
            q = bpy.data.objects.get(p.up.name) if p.up else body; o.parent = q
            if p.up: o.matrix_basis = (Matrix.Translation(p.up.origin) @ p.up.rot.to_4x4()).inverted() @ Matrix.Translation(p.origin) @ p.rot.to_4x4()
        tris += sum(len(f) - 2 for f in p.F); objs.append(o)
    lo = AV.min(0); hi = AV.max(0)
    return dict(name=A.name, w=round(float(hi[0] - lo[0]), 3), d=round(float(hi[1] - lo[1]), 3), h=round(float(hi[2] - lo[2]), 3), bbox=[[round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]],
                tris=tris, kind=A.kind, moving=A.moving, shelves=A.shelves, note=A.note)
