"""World 5 helper: true star patterns in plain numpy (no Blender, so it can be tested anywhere).
A pattern is drawn as straight lines ('polygons in contact': two lines enter every side of a tiling at one angle), the lines are cut where they cross,
and the faces between them become the tiles. Patterns live in the (u, v) plane; u = log radius and v = angle turn them into rings, which keeps every angle true
and makes each ring an exact larger copy of the one inside it."""
import math
import numpy as np
from functools import lru_cache
TAU = 2 * math.pi

# ------------------------------------------------------------------ lines -> faces
@lru_cache(None)
def _turn(n, k): return (np.arange(n) + k) % n
def nxt(P, k=1): P = np.asarray(P); return P[_turn(len(P), k)]      # np.roll along the outline, ten times faster on short arrays
def area(P): x, y = P[:, 0], P[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
def centroid(P):
    x, y = P[:, 0], P[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); c = x * y1 - x1 * y; a = c.sum() / 2
    return P.mean(0) if abs(a) < 1e-14 else np.array([((x + x1) * c).sum(), ((y + y1) * c).sum()]) / (6 * a)
def inside(pts, poly):
    pts = np.atleast_2d(pts); x, y = pts[:, 0][:, None], pts[:, 1][:, None]; a, b = poly[None], nxt(poly)[None]
    c = ((a[..., 1] > y) != (b[..., 1] > y)) & (x < (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / np.where(b[..., 1] == a[..., 1], 1e-30, b[..., 1] - a[..., 1]) + a[..., 0]); return c.sum(1) % 2 == 1
def faces(S, tol=1e-6):
    """Segments (n,4) -> list of closed faces (counter-clockwise vertex arrays)."""
    S = np.asarray(S, float); S = S[np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]) > tol]; n = len(S); p, d = S[:, :2], S[:, 2:] - S[:, :2]; L = np.hypot(*d.T); cuts = [[0.0, 1.0] for _ in range(n)]
    cr = d[:, None, 0] * d[None, :, 1] - d[:, None, 1] * d[None, :, 0]; w = p[None] - p[:, None]; par = np.abs(cr) < 1e-9 * L[:, None] * L[None]; c2 = np.where(par, 1, cr)
    t = (w[..., 0] * d[None, :, 1] - w[..., 1] * d[None, :, 0]) / c2; u = (w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / c2; e = tol / L
    hit = ~par & (t > -e[:, None]) & (t < 1 + e[:, None]) & (u > -e[None]) & (u < 1 + e[None])
    for i, j in zip(*np.nonzero(hit)): cuts[i].append(float(t[i, j]))
    for q in (S[:, :2], S[:, 2:]):      # ends of other lines that lie on this one (covers overlapping lines)
        w = q[None] - p[:, None]; s = (w * d[:, None]).sum(-1) / (L ** 2)[:, None]; off = np.abs(w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / L[:, None]
        for i, j in zip(*np.nonzero((off < tol) & (s > 0) & (s < 1))): cuts[i].append(float(s[i, j]))
    A, B = [], []
    for i in range(n):
        c = np.unique(np.clip(cuts[i], 0, 1)); c = c[np.r_[True, np.diff(c) * L[i] > tol * 2]]; q = p[i] + c[:, None] * d[i]; A.append(q[:-1]); B.append(q[1:])
    P = np.concatenate([np.concatenate(A), np.concatenate(B)]); key = np.round(P / (tol * 8)).astype(np.int64); V, idx = [], np.empty(len(P), int); seen = {}
    for k, (a, b) in enumerate(key):      # join points that are the same within the tolerance, looking in the neighbouring boxes too
        for o in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            if (a + o[0], b + o[1]) in seen: idx[k] = seen[a + o[0], b + o[1]]; break
        else: seen[a, b] = idx[k] = len(V); V.append(P[k])
    V = np.array(V); m = len(P) // 2; E = np.sort(np.c_[idx[:m], idx[m:]], 1); E = np.unique(E[E[:, 0] != E[:, 1]], axis=0)
    while True:      # loose ends bound nothing
        deg = np.bincount(E.ravel(), minlength=len(V)); ok = (deg[E] > 1).all(1)
        if ok.all(): break
        E = E[ok]
    H = np.r_[E, E[:, ::-1]]; ang = np.arctan2(*(V[H[:, 1]] - V[H[:, 0]]).T[::-1]); out = {}
    for h in np.lexsort((ang, H[:, 0])): out.setdefault(H[h, 0], []).append(h)
    ne = len(E); nxt = np.empty(2 * ne, int)
    for hs in out.values():
        for q, h in enumerate(hs): nxt[(h + ne) % (2 * ne)] = hs[q - 1]      # arriving along the twin of h: leave by the next edge clockwise
    done = np.zeros(2 * ne, bool); F = []
    for h in range(2 * ne):
        if done[h]: continue
        c = []
        while not done[h]: done[h] = True; c.append(H[h, 0]); h = nxt[h]
        Q = V[c]
        if len(c) > 2 and area(Q) > tol: F.append(Q)
    return F
def tidy(P, eps=1e-5):
    """Drop points that sit on a straight side."""
    a, b = P - nxt(P, -1), nxt(P) - P; k = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > eps * (np.hypot(*a.T) * np.hypot(*b.T) + 1e-30); return P[k] if k.sum() > 2 else P
def inset(P, d):
    """Closed outline moved inwards by d; None when it folds over."""
    a, b = P - nxt(P, -1), nxt(P) - P; na = np.c_[-a[:, 1], a[:, 0]] / (np.hypot(*a.T)[:, None] + 1e-30); nb = np.c_[-b[:, 1], b[:, 0]] / (np.hypot(*b.T)[:, None] + 1e-30)
    m = (na + nb) / np.maximum(1 + (na * nb).sum(1), .22)[:, None]; Q = P + m * d; e0, e1 = nxt(P) - P, nxt(Q) - Q
    return Q if area(Q) > 0 and ((e0 * e1).sum(1) > 0).all() else None
def cut_to(S, poly):
    """The parts of segments S that lie inside a polygon."""
    S = np.asarray(S, float); p, d = S[:, :2], S[:, 2:] - S[:, :2]; a, b = poly, nxt(poly) - poly; cr = d[:, None, 0] * b[None, :, 1] - d[:, None, 1] * b[None, :, 0]; par = np.abs(cr) < 1e-12; c2 = np.where(par, 1, cr)
    w = a[None] - p[:, None]; t = (w[..., 0] * b[None, :, 1] - w[..., 1] * b[None, :, 0]) / c2; u = (w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / c2; hit = ~par & (t > 0) & (t < 1) & (u > -1e-9) & (u < 1 + 1e-9); n = len(S)
    c = np.sort(np.concatenate([np.zeros((n, 1)), np.where(hit, t, 1.0), np.ones((n, 1))], 1), 1); X = p[:, None] + c[..., None] * d[:, None]; Q = np.concatenate([X[:, :-1], X[:, 1:]], -1).reshape(-1, 4); L = np.hypot(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); Q = Q[L > 1e-9]; return Q[inside((Q[:, :2] + Q[:, 2:]) / 2, poly)]

# ------------------------------------------------------------------ tilings and the lines drawn in them
def ngon(n, r, c=(0, 0), ph=0.0): a = np.arange(n) * TAU / n + ph; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def contact(poly, theta, full=False):
    """Lines that enter a polygon at the middle of each side, theta from the side. full: they run on to the far middle (star polygon)."""
    P = np.asarray(poly, float); n = len(P); Q = nxt(P); M = (P + Q) / 2; e = (Q - P) / np.hypot(*(Q - P).T)[:, None]; nr = np.c_[-e[:, 1], e[:, 0]]; c, s = math.cos(theta), math.sin(theta); out = []
    if full:
        k = int(round(theta * n / math.pi)); return np.c_[M, nxt(M, k)]
    for i in range(n):      # corner between side i and side i+1
        j = (i + 1) % n; d0, d1 = e[i] * c + nr[i] * s, -e[j] * c + nr[j] * s; cr = d0[0] * d1[1] - d0[1] * d1[0]; w = M[j] - M[i]
        t = (w[0] * d1[1] - w[1] * d1[0]) / cr; X = M[i] + t * d0; out += [np.r_[M[i], X], np.r_[X, M[j]]]
    return np.array(out)
def tiling488(a, nu, nv, u0=0.0, v0=0.0):
    """Octagons centred in square cells of side a, with squares on the cell corners."""
    r = a / 2 / math.cos(math.pi / 8); s = a * (math.sqrt(2) - 1); T = []
    for i in range(nu[0], nu[1]):
        for j in range(nv[0], nv[1]): T.append((8, ngon(8, r, (u0 + (i + .5) * a, v0 + (j + .5) * a), math.pi / 8)))
    for i in range(nu[0], nu[1] + 1):
        for j in range(nv[0], nv[1] + 1): T.append((4, ngon(4, s / math.sqrt(2), (u0 + i * a, v0 + j * a), 0)))
    return T
def tiling31212(a, nu, nv, u0=0.0, v0=0.0):
    """Twelve-sided tiles a apart along v, triangles between."""
    r = a / 2 / math.cos(math.pi / 12); h = a * math.sqrt(3) / 2; s = a * math.tan(math.pi / 12); T = []
    for i in range(nu[0], nu[1]):
        for j in range(nv[0], nv[1]):
            c = np.array([u0 + i * h, v0 + (j + .5 * (i % 2)) * a]); T.append((12, ngon(12, r, c, math.pi / 12)))
            for q in (1, -1): T.append((3, ngon(3, s / math.sqrt(3), c + [q * a / math.sqrt(3), 0], 0 if q > 0 else math.pi)))
    return T
def lines(T, theta, full=()): return np.concatenate([contact(p, theta, n in full) for n, p in T])

# ------------------------------------------------------------------ strapwork
def straps(F, w, g, seg=.05, over=.35):
    """Interlaced bands of half width w along the sides of faces F of a line pattern where every crossing has four arms. Returns (polygon, level) pieces:
    level 1 = passes over, 0 = runs on, -1 = dives under. F must cover more than the wanted area; pieces are picked by their centre afterwards."""
    key = lambda p: (int(round(p[0] * 2e4)), int(round(p[1] * 2e4))); V, he = {}, {}
    ix = {}
    def vid(p):
        a, b = key(p)
        for o in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            if (a + o[0], b + o[1]) in ix: return ix[a + o[0], b + o[1]]
        ix[a, b] = len(ix); V[ix[a, b]] = np.array(p); return ix[a, b]
    for fi, P in enumerate(F):
        q = [vid(p) for p in P]
        for a, b in zip(q, q[1:] + q[:1]): he[a, b] = fi
    col = {0: 0}; stack = [0]; nb = {}
    for (a, b), f in he.items():
        if (b, a) in he: nb.setdefault(f, set()).add(he[b, a])
    for st in range(len(F)):      # chessboard colouring of the faces decides who goes over
        if st in col and st: continue
        col.setdefault(st, 0); stack = [st]
        while stack:
            f = stack.pop()
            for h in nb.get(f, ()):
                if h not in col: col[h] = 1 - col[f]; stack.append(h)
    arms = {}
    for a, b in he: arms.setdefault(a, set()).add(b); arms.setdefault(b, set()).add(a)
    X = {v for v, s in arms.items() if len(s) == 4}; out = []
    unit = lambda q: q / (np.hypot(*q) + 1e-30)
    def opposite(x, a): d = unit(V[a] - V[x]); return min(arms[x] - {a}, key=lambda b: float(unit(V[b] - V[x]) @ d))
    def trim(x, a):      # direction of the arm, direction of the strand it crosses, distance from the crossing where the band is free
        d = unit(V[a] - V[x]); o = [b for b in arms[x] if b not in (a, opposite(x, a))][0]; e = unit(V[o] - V[x]); return d, e, w / max(abs(d[0] * e[1] - d[1] * e[0]), .2)
    for x in X:
        for a in arms[x]:
            if (a, x) in he and (x, a) in he and col[he[a, x]] == 1:
                d, e, l = trim(x, a); b = opposite(x, a)
                if a > b: continue
                n_ = np.array([-d[1], d[0]]); s = w / max(abs(e @ n_), .2); k = l * (1 + over); E = e * np.sign(e @ n_) * s; out.append((np.array([V[x] - d * k - E, V[x] + d * k - E, V[x] + d * k + E, V[x] - d * k + E]), 1))
    for x in X:
        for a in arms[x]:
            if (a, x) not in he or (x, a) not in he: continue
            path = [x, a]
            while path[-1] not in X and len(arms[path[-1]]) == 2 and len(path) < 8: path.append(next(iter(arms[path[-1]] - {path[-2]})))
            y = path[-1]
            if y not in X or x > y or (x == y): continue
            P = np.array([V[q] for q in path]); D = np.diff(P, axis=0); Ln = np.hypot(*D.T); D = D / Ln[:, None]; ends = []
            for v, n1 in ((x, path[1]), (y, path[-2])):
                d, e, l = trim(v, n1); ov = col[he[n1, v]] == 1; ends.append((l * (1 + over) + g if ov else l + g, e))
            nr = np.c_[-D[:, 1], D[:, 0]]; m = [None] * len(P)
            for k in range(1, len(P) - 1): q = nr[k - 1] + nr[k]; m[k] = q / (1 + nr[k - 1] @ nr[k]) * w
            for end, (v, k0, dr) in enumerate(((x, 0, 1), (y, len(P) - 1, -1))): k, e = ends[end]; n_ = nr[0 if end == 0 else -1]; P[k0] = P[k0] + D[0 if end == 0 else -1] * k * dr; m[k0] = e * np.sign(e @ n_) * w / max(abs(e @ n_), .2)
            for k in range(len(P) - 1):      # one straight run: cut to tile length
                L_ = np.hypot(*(P[k + 1] - P[k])); c = max(1, int(round(L_ / seg))); t = np.linspace(0, 1, c + 1); lo = np.array([P[k] - m[k] + (P[k + 1] - m[k + 1] - P[k] + m[k]) * q for q in t]); hi = np.array([P[k] + m[k] + (P[k + 1] + m[k + 1] - P[k] - m[k]) * q for q in t])
                for q in range(c): out.append((np.array([lo[q], lo[q + 1], hi[q + 1], hi[q]]), 0 if c > 1 and 0 < q < c - 1 else -1))
    return [(P if area(P) > 0 else P[::-1], l) for P, l in out]

# ------------------------------------------------------------------ finished panels: lists of tiles
class Tiles:
    """Tiles as polygons with a colour key and a height, all in (u, v)."""
    def __init__(s): s.P, s.k, s.h = [], [], []
    def add(s, P, key, h=0.0): s.P.append(np.asarray(P, float)); s.k.append(key); s.h.append(h); return s
    def rows(s, u0, u1, n, key, v0, v1, h=0.0, lean=0.0, g=0.0):
        """One course of n bricks between u0 and u1; lean slants their joints. key may be a function of the index."""
        w = (v1 - v0) / n
        for j in range(n): a, b = v0 + j * w, v0 + (j + 1) * w; s.add([[u0, a], [u1, a + lean], [u1, b + lean], [u0, b]], key(j) if callable(key) else key, h)
        return s
    def keep_cell(s, v0, v1):
        c = np.array([centroid(p)[1] for p in s.P]); k = (c >= v0 - 1e-9) & (c < v1 - 1e-9); s.P, s.k, s.h = [[x for x, q in zip(L, k) if q] for L in (s.P, s.k, s.h)]; return s
    def add_all(s, o): s.P += o.P; s.k += o.k; s.h += o.h; return s

def two_level(a, m, theta, w, g, colour, u0=0.0, v0=0.0, rows=1, full=(8,), small_full=(), w2=None, small_theta=None):
    """The great pattern: eight-pointed stars in cells of side a, bone straps of half width w, every field filled with the same pattern at 1/m size.
    colour(big, small) -> key, where big and small are (kind, distance from the star's centre in cells, corners). Covers u0 .. u0 + rows * a, one cell in v."""
    B = faces(lines(tiling488(a, (-1, rows + 1), (-1, 2), u0, v0), theta, full)); st = straps(B, w, g, seg=a / 8); T = Tiles(); u1 = u0 + rows * a
    sm = lines(tiling488(a / m, (-1, rows * m + 1), (-2, m + 2), u0, v0), small_theta or theta, small_full); info = lambda c, k: (np.hypot(*((c - [u0, v0]) / k % 1 - .5)), )
    frame = np.array([[u0, v0 - a], [u1, v0 - a], [u1, v0 + 2 * a], [u0, v0 + 2 * a]])
    for P in B:
        c = centroid(P)
        if not (v0 - .3 * a < c[1] < v0 + 1.3 * a and u0 - .3 * a < c[0] < u1 + .3 * a): continue
        Q = inset(tidy(P), w + g)
        if Q is None: continue
        big = (*info(c, a), len(tidy(P))); S = cut_to(np.r_[sm, np.array([[u0, v0 - a, u0, v0 + 2 * a], [u1, v0 - a, u1, v0 + 2 * a]])], Q); S = np.r_[S, np.c_[Q, nxt(Q)]]
        for f in faces(S):
            cc = centroid(f)
            if u0 < cc[0] < u1 and area(f) > .012 * (a / m) ** 2: T.add(tidy(f), colour(big, (*info(cc, a / m), len(tidy(f)), area(f) / (a / m) ** 2)), 0.0)
    for P, l in st:
        c = centroid(P)
        if u0 < c[0] < u1 and (P[:, 0] > u0 - 1e-6).all() and (P[:, 0] < u1 + 1e-6).all(): T.add(P, 'strap', .9 + .5 * l)
        elif (P[:, 0] > u0).any() and (P[:, 0] < u1).any():      # a band that runs out of the ring: trim it
            R = clip_u(P, u0, u1)
            if R is not None: T.add(R, 'strap', .9 + .5 * l)
    return T.keep_cell(v0, v0 + a)
def clip_u(P, u0, u1):
    for s, e in ((1, u0), (-1, -u1)):
        out = []; n = len(P)
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]; da, db = s * a[0] - e, s * b[0] - e
            if da >= 0: out.append(a)
            if da * db < 0: out.append(a + (b - a) * da / (da - db))
        if len(out) < 3: return None
        P = np.array(out)
    P = P[np.hypot(*(P - nxt(P, -1)).T) > 1e-7]; return P if len(P) > 2 and area(P) > 1e-7 else None
def twelve(a, theta, w, g, colour, u0, rows, v0, v1, full=(12,)):
    """One ring of twelve-pointed stars, a apart; straps when w > 0."""
    h = a * math.sqrt(3) / 2; F = faces(lines(tiling31212(a, (-1, 3), (-2, int(round((v1 - v0) / a)) + 2), u0 + a / 2 - 0 * h, v0 + a / 2), theta, full)); T = Tiles(); lo, hi = u0, u0 + rows
    for P in F:
        Q = tidy(P); Q = clip_u(Q if not w else inset(Q, w + g), lo, hi) if (not w or inset(Q, w + g) is not None) else None
        if Q is None: continue
        c = centroid(P); k = round((c[0] - u0 - a / 2) / h); q = [(c[0] - u0 - a / 2 - k_ * h, ((c[1] - v0 - a / 2 - .5 * (k_ % 2) * a) / a + .5) % 1 * a - .5 * a) for k_ in (k - 1, k, k + 1)]; T.add(Q, colour(min(np.hypot(*e) for e in q) / a, len(tidy(P)), area(P) / a ** 2))
    if w:
        for P, l in straps(F, w, g, seg=a / 2):
            R = clip_u(P, lo, hi)
            if R is not None: T.add(R, 'strap', .6 + .4 * l)
    return T.keep_cell(v0, v1)

def raster(T, size, u0, u1, v0, v1, gap, pal):
    """Picture of a panel for walls and domes too far away for real tiles: (size, size, 4) with the groove mask in alpha. v wraps."""
    im = np.zeros((size, size, 4), 'f4'); im[..., :3] = pal['grout'][:3]; su, sv = size / (u1 - u0), size / (v1 - v0)
    for P, k in zip(T.P, T.k):
        Q = inset(P, gap)
        if Q is None: continue
        for o in (-(v1 - v0), 0, v1 - v0):
            q = (Q + [0, o] - [u0, v0]) * [su, sv]; lo, hi = np.maximum(np.floor(q.min(0)).astype(int), 0), np.minimum(np.ceil(q.max(0)).astype(int) + 1, size)
            if (hi <= lo).any(): continue
            x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5); m = inside(np.c_[x.ravel(), y.ravel()], q).reshape(x.shape); s = im[lo[1]:hi[1], lo[0]:hi[0]]; s[m] = (*pal[k][:3], 1.0)
    return im
