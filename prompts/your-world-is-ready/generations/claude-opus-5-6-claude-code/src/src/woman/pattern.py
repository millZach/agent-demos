"""The hoodie as cut pieces (metres), a size too large: front, back, two sleeves, two halves of the hood, ribs. Sewn by sharing the points of the seams.
sew(h) -> dict: x0 start places round the body in the "rest" pose, tri, uv per corner, rest shapes, panel, distance to the nearest seam, names of points"""
import math, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.spatial import Delaunay
from scipy.interpolate import PchipInterpolator, CubicSpline
W, HEM, LEN, SLOPE, TIP, AH = .285, .272, .640, .045, .262, .235        # half width at the chest and at the hem, length to the neck point, drop of the shoulder, half shoulder, depth of the armhole
WB, HEMB = .328, .290                                                    # the back piece is wider: it hangs in folds
NECK, NFR, NBK = .096, .088, .022                                      # half neck, how deep the neck is cut at the front and at the back
SL, SWR, CAP = .475, .128, .050                                         # sleeve from its top to the cuff, half width there, height of the cap
RIB, RIBW, CUFF, CUFFW = .062, .435, .060, .094                         # hem band (half round), cuffs (half round)
HH, HD = .335, .245                                                     # hood: height, depth


def arc(a, b, c, n):
    """smooth line through three points, n+1 points evenly spread"""
    t = np.linspace(0, 1, 60)[:, None]; m = 2 * np.array(c, float) - .5 * (np.array(a, float) + b); p = (1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * np.array(b, float); return even(p, n)


def even(p, n):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)


def length(p): return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def inside(poly, q):
    x, y = q.T; r = np.zeros(len(q), bool); a = poly; b = np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        m = (y0 > y) != (y1 > y); r ^= m & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-15) + x0)
    return r


def segd(poly, q, closed=True):
    a = poly if closed else poly[:-1]; b = np.roll(poly, -1, 0) if closed else poly[1:]; d = np.full(len(q), 1e9)
    for p0, p1 in zip(a, b):
        e = p1 - p0; t = np.clip(((q - p0) @ e) / (e @ e + 1e-15), 0, 1); d = np.minimum(d, np.linalg.norm(q - p0 - t[:, None] * e, axis=1))
    return d


def piece(edges, h, rng):
    """edges: ordered dict name -> points (with both ends). Returns points, triangles, index list of every edge"""
    names = list(edges); poly, idx, n = [], {}, 0
    for k in names:
        p = edges[k]; idx[k] = np.arange(n, n + len(p)); poly.append(p[:-1]); n += len(p) - 1
    poly = np.concatenate(poly); N = len(poly)
    for k in names: idx[k] = idx[k] % N
    lo, hi = poly.min(0), poly.max(0); gy = np.arange(lo[1], hi[1], h * math.sqrt(3) / 2); g = np.concatenate([np.stack([np.arange(lo[0], hi[0], h) + (i % 2) * h / 2, np.full(len(np.arange(lo[0], hi[0], h)), y)], 1) for i, y in enumerate(gy)]); g += rng.uniform(-.12, .12, g.shape) * h
    g = g[inside(poly, g)]; g = g[segd(poly, g) > .62 * h]; q = np.concatenate([poly, g]); T = Delaunay(q).simplices; c = q[T].mean(1); T = T[inside(poly, c)]; a = q[T[:, 1]] - q[T[:, 0]]; b = q[T[:, 2]] - q[T[:, 0]]; ar = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; T[ar < 0] = T[ar < 0][:, ::-1]; T = T[np.abs(ar) > h * h * .02]
    return q, T, idx


def sew(h=.009, seed=3):
    rng = np.random.default_rng(seed); E = {}; n = lambda l: max(3, int(round(l / h))); A = lambda *p: np.array(p, float)
    y0 = LEN - SLOPE - AH; nh, ns, nt = n(2 * HEM), n(y0), n(TIP - NECK); na = n(AH * 1.02)
    for k, nd in (("F", NFR), ("B", NBK)):
        W_, H_ = (W, HEM) if k == "F" else (WB, HEMB)
        ahR = arc((TIP, LEN - SLOPE), (W_, y0), (TIP - .020, LEN - SLOPE - AH * .56), na); nk = arc((NECK, LEN), (-NECK, LEN), (0, LEN - nd * 1.0), 60); w = np.interp(np.linspace(0, 1, 61), [0, 1], [0, 1]); x = NECK * np.cos(np.linspace(0, math.pi, 61)); y = LEN - nd * np.sin(np.linspace(0, math.pi, 61)) ** (.75 if nd > .05 else 1.); nn = 2 * n(length(np.stack([x, y], 1)) / 2); nk = even(np.stack([x, y], 1), nn)
        E[k] = piece(dict(hem=even(A((-H_, 0), (H_, 0)), nh), sideR=even(A((H_, 0), (W_, y0)), ns), ahR=ahR[::-1], shR=even(A((TIP, LEN - SLOPE), (NECK, LEN)), nt), neck=nk, shL=even(A((-NECK, LEN), (-TIP, LEN - SLOPE)), nt), ahL=ahR * [-1, 1], sideL=even(A((-W_, y0), (-H_, 0)), ns)), h, rng)
    lc = length(E["F"][0][E["F"][2]["ahR"]]); top = lc * .985; nu, nc = n(SL - CAP), n(2 * SWR) // 2 * 2
    for s in "RL":                                                      # sleeve: u across (+ = front), v from the cuff upwards
        u = np.linspace(0, 1, 60); hw = math.sqrt(max(top ** 2 - CAP ** 2, 0)); cp = np.stack([hw * u, SL - CAP * (u * u * (3 - 2 * u))], 1); f = even(cp, na)
        E["S" + s] = piece(dict(cuff=even(A((-SWR, 0), (SWR, 0)), nc), under=even(A((SWR, 0), tuple(f[-1])), nu), capF=f[::-1], capB=f * [-1, 1], under2=even(A((-f[-1][0], f[-1][1]), (-SWR, 0)), nu)), h, rng)
        nr = n(CUFF); E["C" + s] = piece(dict(low=even(A((-CUFFW, 0), (CUFFW, 0)), nc), a=even(A((CUFFW, 0), (CUFFW, CUFF)), nr), up=even(A((CUFFW, CUFF), (-CUFFW, CUFF)), nc), b=even(A((-CUFFW, CUFF), (-CUFFW, 0)), nr)), h, rng)
    nr = n(RIB); E["H"] = piece(dict(low=even(A((-RIBW, 0), (RIBW, 0)), 2 * nh), a=even(A((RIBW, 0), (RIBW, RIB)), nr), up=even(A((RIBW, RIB), (-RIBW, RIB)), 2 * nh), b=even(A((-RIBW, RIB), (-RIBW, 0)), nr)), h, rng)
    nf, nb = (len(E["F"][2]["neck"]) - 1) // 2, (len(E["B"][2]["neck"]) - 1) // 2; lf = length(E["F"][0][E["F"][2]["neck"]]) / 2; lb = length(E["B"][0][E["B"][2]["neck"]]) / 2; bot = lf + lb; no, nm = n(HH), 0
    back = CubicSpline(range(6), A((bot, 0), (HD + .012, .10), (HD, .215), (HD * .80, HH - .030), (HD * .42, HH + .012), (0, HH)))(np.linspace(0, 5, 90)); nm = n(length(back))
    for s in "RL": E["O" + s] = piece(dict(botF=even(A((0, 0), (lf, .012)), nf), botB=even(A((lf, .012), (bot, 0)), nb), back=even(back, nm), open=even(A((0, HH), (.004, HH / 2), (0, 0)), no)), h, rng)
    # all pieces in one list; seams join points
    off, P2, T, pan, names = {}, [], [], [], list(E); m = 0
    for i, k in enumerate(names): q, t, _ = E[k]; off[k] = m; P2.append(q); T.append(t + m); pan.append(np.full(len(q), i)); m += len(q)
    P2, T, pan = np.concatenate(P2), np.concatenate(T), np.concatenate(pan); root = np.arange(m)
    def find(a):
        while root[a] != a: root[a] = root[root[a]]; a = root[a]
        return a
    seams = {k: [] for k in names}
    def join(k, a, l, b, flip=True):
        x, y = E[k][2][a] + off[k], E[l][2][b] + off[l]; y = y[::-1] if flip else y; assert len(x) == len(y), (k, a, l, b, len(x), len(y)); seams[k].append(x); seams[l].append(y)
        for p, q in zip(x, y): root[find(p)] = find(q)
    for s in "RL":
        join("F", "side" + s, "B", "side" + s, False); join("F", "sh" + s, "B", "sh" + s, False); join("S" + s, "under", "S" + s, "under2"); join("C" + s, "a", "C" + s, "b"); join("C" + s, "up", "S" + s, "cuff")
        join("F", "ah" + s, "S" + s, "capF", s == "L"); join("B", "ah" + s, "S" + s, "capB", s == "R")
    fn, bn = E["F"][2]["neck"] + off["F"], E["B"][2]["neck"] + off["B"]                                     # both run from her right (x > 0) to her left
    for s, a, b in (("R", fn[:nf + 1][::-1], bn[:nb + 1]), ("L", fn[nf:], bn[nb:][::-1])):
        o = np.concatenate([E["O" + s][2]["botF"], E["O" + s][2]["botB"][1:]]) + off["O" + s]; q = np.concatenate([a, b[1:]])
        assert len(o) == len(q); seams["O" + s].append(o); seams["F"].append(a); seams["B"].append(b)
        for x, y in zip(o, q): root[find(x)] = find(y)
    join("OR", "back", "OL", "back", False); join("H", "a", "H", "b"); up = E["H"][2]["up"] + off["H"]
    ring = np.concatenate([E["F"][2]["hem"][::-1] + off["F"], (E["B"][2]["hem"] + off["B"])[1:]])            # from her right along the front to her left and back again behind
    assert len(up) == len(ring); seams["H"].append(up); seams["F"].append(E["F"][2]["hem"] + off["F"]); seams["B"].append(E["B"][2]["hem"] + off["B"])
    for x, y in zip(up, ring): root[find(x)] = find(y)
    r = np.array([find(i) for i in range(m)]); u, inv = np.unique(r, return_inverse=True)
    dist = np.full(m, 1.0); free = np.full(m, 1.0)
    for i, k in enumerate(names):
        a = pan == i
        for s in seams[k]: dist[a] = np.minimum(dist[a], segd(P2[s], P2[a], False))
    for k, e in [("H", "low"), ("CR", "low"), ("CL", "low"), ("OR", "open"), ("OL", "open")]: a = pan == names.index(k); free[a] = segd(P2[E[k][2][e] + off[k]], P2[a], False)
    return dict(p2=P2, tri2=T, tri=inv[T], weld=inv, panel=pan, names=names, seam=dist, free=free, n=len(u), edges={f"{k}.{e}": inv[i + off[k]] for k in names for e, i in E[k][2].items()}, neckb=bot)


def lap(x, y, v, front, z0):
    """the lower part: behind it is pushed up a little over the seat, in front it runs out over her thighs"""
    low, top = .478, z0 + .42; z = np.where(v < .42, low + (v + RIB) / (.42 + RIB) * (top - low), z0 + v); f = np.clip((front - .15) / .5, 0, 1); f = f * f * (3 - 2 * f); lim = .478 + .200 * f; over = np.maximum(lim - z, 0); return np.stack([x, y + over * 1.2 * f, np.maximum(z, lim)], 1)


def place(S, J):
    """first places in space: a loose shell round her in the rest pose"""
    P, pan, names = S["p2"], S["panel"], S["names"]; X = np.zeros((len(P), 3)); cx = J["hip"][0]; mid = np.array([cx, J["T12"][1] + .030, 0]); z0 = J["C7"][2] - .010 - LEN; f = PchipInterpolator
    fa, fb = f([-.1, 0, .34, .48, .595, .66], [.215, .215, .215, .238, .272, .30]), f([-.1, 0, .34, .46, .54, .595, .66], [.155, .155, .155, .130, .095, .060, .045])
    for i, k in enumerate(names):
        m = pan == i; u, v = P[m].T
        if k in "FB":
            W_, H_ = (W, HEM) if k == "F" else (WB, HEMB); w = np.where(v < LEN - SLOPE - AH, H_ + (W_ - H_) * v / (LEN - SLOPE - AH), W_); ph = np.clip(u / w, -1.05, 1.05) * math.pi / 2; X[m] = lap(cx + fa(v) * np.sin(ph), mid[1] + fb(v) * np.cos(ph) * (1 if k == "F" else -1), v, np.cos(ph) * (k == "F"), z0)
        elif k == "H":
            ph = math.pi * (1 - u / RIBW); X[m] = lap(cx + .215 * np.cos(ph), mid[1] + .155 * np.sin(ph), v - RIB, np.maximum(np.sin(ph), 0), z0)          # from her right side along the front to the left and back behind
        elif k[0] in "SC":
            s = k[1]; g = 1 if s == "R" else -1; sh, el, wr = J["sh" + s], J["el" + s], J["wr" + s]; a0 = np.array([cx + g * .252, mid[1], z0 + LEN - SLOPE - AH / 2]); q = v if k[0] == "S" else v - CUFF; t = SL - q
            path = np.array([a0, sh + (el - sh) * .62, el, el + (wr - el) * .5, wr + (wr - el) * .2]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; c = f(l, path)(np.clip(t, 0, l[-1])); d = f(l, path).derivative()(np.clip(t, 0, l[-1])); d /= np.linalg.norm(d, axis=1)[:, None]
            fw = np.array([0, 1., 0]) - d * d[:, 1:2]; fw /= np.linalg.norm(fw, axis=1)[:, None]; up = np.cross(fw, d) * g; up *= np.sign(up[:, 2:3]); w = np.interp(v, [0, SL - CAP, SL], [SWR, AH * 1.0, AH * 1.0]) if k[0] == "S" else np.full(len(v), CUFFW); al = np.clip(u / w, -1, 1) * math.pi; r = np.maximum(w / math.pi, .040)[:, None]; X[m] = c + r * (np.cos(al)[:, None] * up + np.sin(al)[:, None] * fw)
        else:
            g = 1 if k[1] == "R" else -1; w = np.interp(v, [0, .1, .215, HH - .030, HH], [S["neckb"], HD + .012, HD, HD * .8, HD * .42]); ph = np.clip(u / w, 0, 1.02) * math.pi; b = np.sqrt(np.clip(1 - (v / (HH + .02)) ** 3, .0, 1)); c = J["C7"] + [0, .035, -.01]; X[m] = np.stack([c[0] + g * (.088 * b) * np.sin(ph), c[1] + .100 * np.cos(ph) - .06 * v / HH, c[2] - .05 * np.cos(ph / 2) ** 2 + v], 1)
    o = np.zeros((S["n"], 3)); c = np.bincount(S["weld"], minlength=S["n"])
    for i in range(3): o[:, i] = np.bincount(S["weld"], X[:, i], S["n"]) / c
    return o


if __name__ == "__main__":
    S = sew(.009); T = S["tri"]; print("points", S["n"], "triangles", len(T), "panels", S["names"]); e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); print("edges", len(u), "open", (c == 1).sum(), "bad", (c > 2).sum(), "expected open", sum(len(S["edges"][k]) - 1 for k in ("H.low", "CR.low", "CL.low", "OR.open", "OL.open")))
