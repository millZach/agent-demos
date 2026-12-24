"""Her sweater, knitted: every stitch is a real loop of yarn on a surface (collar folded over, body, two sleeves with cuffs). The surfaces hang round the body of body.py. -> out/girl/knit.npz
A surface is a grid of points P[s, a] (s along the wales, a round the body). A row of loops: along the row x = t + ALPHA sin 2t, up -H cos t, out of the cloth -d cos 2t + e cos t.
  bash girl/py.sh girl/knit.py          all loops
  bash girl/py.sh girl/knit.py cloth    only the plain surfaces, for a quick look (out/girl/cloth.npz)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import map_coordinates
import paint, place, body as BD
ROOT = os.environ.get("PLANCK", "."); W, D_ = .0038, .0029; YARN = .00086                       # width of a stitch, height of a row, half thickness of the yarn (m)
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12); noise, ss = paint.noise, paint.ss
CAM = np.array([.1306, -.3437, -.0413]); LOOK = unit(np.array([0, .035, .012]) - CAM)


def seen(P):
    """in the picture of still 3 (with some room round it)?"""
    d = P - CAM; z = d @ LOOK; x = np.linalg.norm(d - z[..., None] * LOOK, axis=-1); return (x < z * .66) & (P[..., 2] > -.175)


class Surface:
    def __init__(s, P):
        s.P = P; s.n, s.m = P.shape[:2]; da = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) * .5; ds = np.gradient(P, axis=0); s.N = unit(np.cross(da, ds)); s.len = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]; s.round = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2).sum(1)
        c = P.mean(1, keepdims=True); s.flip = np.sign(((P - c) * s.N).sum(-1).mean()) or 1

    def at(s, row, a):
        """row in grid steps, a in turns"""
        c = np.stack([np.clip(row, 0, s.n - 1).ravel(), (a.ravel() % 1) * s.m]); f = lambda A: np.stack([map_coordinates(np.concatenate([A[..., k], A[:, :2, k]], 1), c, order=1, mode="nearest") for k in range(3)], 1).reshape(row.shape + (3,)); return f(s.P), unit(f(s.N)) * s.flip


def knit(S, zones, rib=None, ns=16, seed=1, yarn=YARN, flat=1.0, out=0.0, D_=D_):
    """zones: [(from metre, to metre, number of stitches)]. rib: function(stitch, count) -> +1 knit, -1 purl. Returns yarn centre lines [(points (rows, n, 3), normals)]"""
    r = np.random.default_rng(seed); res = []; g = lambda q: np.interp(q, S.len, np.arange(S.n))
    for a0, a1, n in zones:
        rows = max(1, int(round((a1 - a0) / D_))); t = np.arange(n * ns) / ns * 2 * np.pi; c = (np.arange(n * ns) // ns); c2 = ((np.arange(n * ns) + ns // 2) // ns) % n; ph = t % (2 * np.pi)
        j = np.arange(rows)[:, None]; jit = lambda sg: r.normal(0, sg, (rows, n)); wide, tall, up, side, deep = jit(.035), jit(.030), jit(.030), jit(.020), jit(.07); L = lambda A: A[:, c]; tension = r.normal(0, .020, (rows, 1))
        soft = lambda A: .5 * (A[:, c] * (1 + 0) + A[:, c])                                                    # one value per loop; loops meet in the valleys
        k = np.sin(ph / 2)[None]; blend = k ** 2; x = (t + (.98 + L(wide) * blend) * np.sin(2 * t)) / (2 * np.pi) + L(side) * blend; y = -(.815 * (1 + (L(tall) + tension) * blend)) * np.cos(t) + L(up) * blend; z = -(.185 + .05 * L(deep) * blend) * np.cos(2 * t) + .235 * np.cos(t)
        sg = np.ones(n) if rib is None else np.array([rib(i, n) for i in range(n)], float)
        if rib is not None:                                                                               # purl stitches are the same loops seen from behind, and they sink back between the knit ones
            a = sg[c]; b = sg[np.where(ph < np.pi, (c - 1) % n, (c + 1) % n)]; e = np.minimum(ph, 2 * np.pi - ph); m = ss(-.55, .55, e) ; s_ = a * m + b * (1 - m); m2 = ss(-1.6, 1.6, e); off = a * m2 + b * (1 - m2); z = z * s_ + .24 * off; w = np.where(sg > 0, 1.16, .84); w = w / w.mean(); st = np.r_[0, np.cumsum(w)]; x = np.interp(x % n, np.arange(n + 1), st)
        row = a0 + (j + .5 + y) * D_ * (a1 - a0) / (rows * D_); P, N = S.at(g(row), x / n + .5 * r.normal(0, .002, (rows, 1))); circ = np.interp(row, S.len, S.round) / n; P = P + N * (z * np.minimum(circ, W * 1.2) * flat + out)[..., None]; res.append((P, N))
    return res


def tubes(res, m=9, yarn=YARN, seed=3, pitch=.0054, fine=True):
    """three-ply yarn: the points round each thread turn with the twist, so the plies are real ridges"""
    V, F, C, o = [], [], [], 0; r = np.random.default_rng(seed); lobes = np.tile([1.10, 1.0, .80], 3) if m == 9 else np.ones(m)
    for P, N in res:
        R, n = P.shape[:2]; T = unit(np.roll(P, -1, 1) - np.roll(P, 1, 1)); e1 = unit(N - T * (N * T).sum(-1, keepdims=True)); e2 = np.cross(T, e1); s = np.cumsum(np.linalg.norm(P - np.roll(P, 1, 1), axis=2), axis=1); turns = np.round(s[:, -1:] / pitch); tw = s / s[:, -1:] * turns * 2 * np.pi; tw = tw - (np.arange(R) * 1.7)[:, None]
        q = np.stack([s * 60, np.repeat(np.arange(R)[:, None] * 7.3, n, 1), 0 * s], -1).reshape(-1, 3); nz = noise(q, seed, 2).reshape(R, n); th = yarn * (1 + .10 * nz); a = np.arange(m) * 2 * np.pi / m
        ang = tw[..., None] + a if m == 9 else np.broadcast_to(a, (R, n, m)); v = P[:, :, None] + (np.cos(ang)[..., None] * e1[:, :, None] + np.sin(ang)[..., None] * e2[:, :, None]) * (th[..., None] * lobes)[..., None]; V.append(v.reshape(-1, 3)); c = np.repeat(noise(P.reshape(-1, 3) * 38, 7, 3) * .5 + .35 * nz.ravel(), m); C.append(np.stack([c, np.tile(lobes if m == 9 else lobes * 0 + .97, R * n), np.repeat(np.repeat(r.random(R), n), m)], 1))
        i = np.arange(n); k = (i + 1) % n; b = np.arange(m); d = (b + 1) % m; f = np.stack([i[:, None] * m + b, i[:, None] * m + d, k[:, None] * m + d, k[:, None] * m + b], -1).reshape(-1, 4); F.append((f[None] + (np.arange(R) * n * m)[:, None, None] + o).reshape(-1, 4)); o += R * n * m
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)


def tubes_front(res, m, **kw):
    """the same, but of each round only the arc that can be seen from the window: behind it lies the lining. Saves nearly half of all points"""
    V, F, C, o = [], [], [], 0
    for P, N in res:
        y = P[..., 1].mean(0); c = y.mean(); see = y < c + .45 * (y.max() - c)
        if see.all() or not see.any(): v, f, a = tubes([(P, N)], m=m, **kw)
        else:
            i0 = int(np.flatnonzero(see & ~np.roll(see, 1))[0]); k = np.flatnonzero(np.roll(see, -i0)).max() + 1; P, N = np.roll(P, -i0, 1), np.roll(N, -i0, 1); R, n = P.shape[:2]; v, f, a = tubes([(P, N)], m=m, **kw); keep = np.tile(np.repeat(np.arange(n) < k, m), R); new = np.cumsum(keep) - 1; g = keep[f].all(1) & (f.max(1) - f.min(1) < 3 * m); v, f, a = v[keep], new[f[g]], a[keep]
        V.append(v); F.append(f + o); C.append(a); o += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)


def fuzz(res, per, seed=5, lo=.0010, hi=.0036):
    """loose fibres that stand off the yarn"""
    r = np.random.default_rng(seed); A = np.concatenate([p.reshape(-1, 3) for p, _ in res]); N = np.concatenate([q.reshape(-1, 3) for _, q in res]); k = seen(A); A, N = A[k], N[k]; n = int(len(A) * per); i = r.integers(0, len(A), n); d = unit(N[i] * r.uniform(.1, 1.0, (n, 1)) + r.normal(0, .8, (n, 3))); L = lo + (hi - lo) * r.random(n) ** 2.2; b = r.normal(0, .55, (n, 3)); P = np.zeros((n, 5, 3)); q = A[i] + d * YARN * .8; P[:, 0] = q
    for j in range(1, 5): d = unit(d + b); q = q + d * (L / 4)[:, None]; P[:, j] = q
    return P, .0000105 * r.uniform(.7, 1.5, n)


def pills(res, n=36, seed=8):
    """little balls of felted wool where the sweater has been worn"""
    r = np.random.default_rng(seed); A = np.concatenate([p.reshape(-1, 3) for p, _ in res]); N = np.concatenate([q.reshape(-1, 3) for _, q in res]); k = seen(A); A, N = A[k], N[k]; i = r.integers(0, len(A), n); out = []
    for j in i:
        R = r.uniform(.0004, .0009); m = int(90 * (R / .001) ** 2); c = A[j] + N[j] * (YARN + R * .8); q = c + unit(r.normal(size=(m, 3))) * R * r.random((m, 1)) ** .4; d = unit(r.normal(size=(m, 3))); P = np.zeros((m, 5, 3)); P[:, 0] = q
        for s in range(1, 5): d = unit(d + r.normal(0, .5, (m, 3)) - (q - c) / R * .5); q = q + d * R * .5; P[:, s] = q
        out.append(P)
    P = np.concatenate(out); return P, .000011 * r.uniform(.8, 1.5, len(P))


def strand(C, rad, seed=0):
    """one free piece of yarn along C, three plies"""
    from wire import tube
    from scipy.interpolate import CubicSpline as CS
    C = np.asarray(C, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; q = CS(s, C)(np.linspace(0, s[-1], max(12, int(s[-1] / .0004)))); v, f = tube(q, np.ones(len(q)), 9); c = np.repeat(q, 9, 0); u = unit(v - c); a = np.tile(np.arange(9), len(q)); lob = np.tile([1.1, 1.0, .8], 3)[a]; T = unit(np.gradient(q, axis=0)); e = u.reshape(len(q), 9, 3); e1, e2 = e[:, 0], np.cross(T, e[:, 0]); g = np.linspace(0, s[-1], len(q)) / .0054 * 6.283; ang = g[:, None] + np.arange(9) * 6.283 / 9
    v = q[:, None] + (np.cos(ang)[..., None] * e1[:, None] + np.sin(ang)[..., None] * e2[:, None]) * rad * np.tile([1.1, 1.0, .8], 3)[None, :, None]; return v.reshape(-1, 3), f, np.stack([paint.noise(c * 60, 7 + seed, 2) * .4, lob, 0 * lob], 1)


def join(parts):
    V, F, A, o = [], [], [], 0
    for v, f, a in parts: V.append(v); F.append(f + o); A.append(a); o += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(A)


def darn(S, row, turn, w=.019, h=.015, nw=13, nh=11, rad=.00060, seed=4):
    """a mended place: threads of another wool, woven over and under, a little crooked. No thread is as long as its neighbour: the outline is round and uneven, at two corners a few stitches run on into the good wool, over one loop and under the next"""
    r = np.random.default_rng(seed); g = lambda q: np.interp(q, S.len, np.arange(S.n)); circ = np.interp(row, S.len, S.round); out = []; lift = .0016; dive = .085

    def ends(v, more):
        """how far a thread reaches to both sides, for its place v (-.5 to .5) in the patch: (woven to here, ends here)"""
        a = .53 - .17 * abs(2 * v) ** 3 + r.normal(0, .028, 2); run = np.maximum(np.round(np.array(more) + r.uniform(-.45, .75, 2)), 0) * 2 + 1; return a, a + run * dive

    def height(t, a, b, wave):
        """over and under inside the patch; outside it lies on the wool and dives below it, once or several times"""
        k = np.where(t < 0, 0, 1); q = np.clip((np.abs(t) - a[k]) / dive, 0, None); return lift + wave * (q <= 0) - (.0013 + .0017) * (.5 - .5 * np.cos(np.pi * q)) - .0004 * np.minimum(q, 1)
    for i in range(nw):
        v = (i + r.normal(0, .12)) / (nw - 1) - .5; a, b = ends(v, (2.4 * ss(-.10, -.42, v), 2.2 * ss(.12, .45, v))); t = np.linspace(-b[0], b[1], 96); u = v * w + .0006 * np.sin(t * 5 + i); z = height(t, a, b, .00058 * np.cos(np.pi * ((t + .5) * (nh - 1) + i))); P, N = S.at(g(row + t * h), turn + u / circ); out.append(strand((P + N * z[:, None])[::2], rad, i))
    for j in range(nh):
        v = (j + r.normal(0, .12)) / (nh - 1) - .5; a, b = ends(v, (1.6 * ss(-.15, -.45, v), 1.8 * ss(.10, .42, v))); t = np.linspace(-b[0], b[1], 96); u = v * h + .0005 * np.sin(t * 4 + 2 * j); z = height(t, a, b, -.00058 * np.cos(np.pi * ((t + .5) * (nw - 1) + j))); P, N = S.at(g(row + u), turn + t * w / circ); out.append(strand((P + N * z[:, None])[::2], rad, 20 + j))
    return join(out)


def pulled(S, spots, seed=6):
    """loops of yarn that have caught on something, and one end that swims free"""
    r = np.random.default_rng(seed); g = lambda q: np.interp(q, S.len, np.arange(S.n)); out = []
    for row, turn, L in spots:
        P, N = S.at(g(np.array([row, row + .001])), np.array([turn, turn + .006])); T = unit(P[1] - P[0]); B = np.cross(N[0], T); k = np.linspace(0, 1, 9)[:, None]; b = r.normal(0, .35, 2); C = P[0] * (1 - k) + P[1] * k + N[0] * (np.sin(np.pi * k) ** .8 * L + .0012) + T * np.sin(2 * np.pi * k) * -L * .30 + B * (b[0] * L * np.sin(np.pi * k) + b[1] * L * .4 * np.sin(2 * np.pi * k)); out.append(strand(C, YARN * .72, 40 + len(out)))
    return out


def lining(t, SL, c):
    """what lies behind the stitches, so that nobody looks through them and finds nobody inside. In body and sleeves it is dark; in the collar it has the colour of the wool, so that the collar looks tight. In the fold itself it lies close behind the loops: there one looks through both layers at the wall behind her. The last strip closes the seam where the inside of the collar meets the body: from below one could look under the loose edge into the empty sweater"""
    out = []

    def sheet(g, deep):
        n, m = g.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = (j + 1) % m; out.append((g.reshape(-1, 3), np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4), np.tile([0, deep, 0], (n * m, 1))))
    for q, gap, lo, hi in ((t, .0052, 8, -16), (SL[0][2], .0046, 30, -60), (SL[1][2], .0046, 30, -30)): s_ = Surface(q); sheet((q - s_.N * s_.flip * gap)[lo:hi:2, ::2], .80)
    gap = .0032 - .0015 * np.exp(-((np.arange(len(c)) - 97) / 12.) ** 4)[:, None, None]; g = c + Surface(c).N * gap; sheet(g[30::2, ::2], .96)
    k = np.linspace(0, 1, 9)[:, None, None]; s_ = Surface(t); sheet((g[30] * (1 - k) + (t - s_.N * s_.flip * .0052)[14] * k)[:, ::2], .96); return out


# ---------------------------------------------------------------- the surfaces
A_ = np.arange(256) / 256 * 2 * np.pi                                                          # 0 = +x (her left), a quarter = +y (her back), three quarters = -y (her front)


def folds(P, amp, freq, seed):
    q = P.reshape(-1, 3); return amp * (noise(q * freq, seed, 2) + .45 * noise(q * freq * 2.3, seed + 5, 1)).reshape(P.shape[:2])


def ringed(rows, n=220):
    """surface through rings: (centre x, y, z, half width x, half depth y, squareness)"""
    R = np.array(rows, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[:, [2, 3, 4]], axis=0), axis=1))]; q = PchipInterpolator(s, R)(np.linspace(0, s[-1], n)); c, sn = np.cos(A_), np.sin(A_); e = 2 / q[:, 5:6]; X = np.sign(c) * np.abs(c) ** e; Y = np.sign(sn) * np.abs(sn) ** e; return np.stack([q[:, :1] + q[:, 3:4] * X, q[:, 1:2] + q[:, 4:5] * Y, np.repeat(q[:, 2:3], 256, 1)], -1)


def push(P, dist, gap, steps=6, top=.012):
    """moves the points of a surface out of something: dist(points in metres) in metres. Softly, so that no edge is pressed into the wool"""
    from scipy.ndimage import gaussian_filter
    Q = P.reshape(-1, 3).copy()
    for i in range(steps):
        d = dist(Q); k = d < gap
        if not k.any(): break
        q = Q[k]; e = 4e-4; g = unit(np.stack([dist(q + np.eye(3)[j] * e) - dist(q - np.eye(3)[j] * e) for j in range(3)], 1)); Q[k] = q + g * np.minimum(gap - d[k], top)[:, None]
    M = (Q - P.reshape(-1, 3)).reshape(P.shape); M = np.stack([gaussian_filter(M[..., j], (3, 3), mode=("nearest", "wrap")) for j in range(3)], -1); return P + M


def rays(P, C, side, up, n, amp, r0, r1, turn):
    """folds that run out from one point, as wool lies round an armpit: how far each point is lifted"""
    q = P - C; x, y = q @ side, q @ up; r = np.sqrt((q ** 2).sum(-1)); a = np.arctan2(y, x); return amp * np.cos(n * a + turn + r * 22) * ss(r0 * .55, r0 * 1.05, r) * np.exp(-((r - r0) / r1) ** 2) * ss(-.25, .55, (y * .5 - x) / np.maximum(r, 1e-6))          # only towards chest and neck


def collar():
    """a tall soft collar, folded over once: up the inside, round the fold, down the outside to a loose edge. It stands on the leaning neck, so the fold lies under her chin in front and at the corners of the jaw at the sides"""
    import dims, shape
    A3, B3 = np.array(dims.NECK_A), np.array(dims.NECK_B); up = unit(A3 - B3); e1 = unit(np.array([1., 0, 0]) - up * up[0]); e2 = np.cross(up, e1); a = A_[None]                            # her left, her back
    prof = np.array([(53, -78), (53, -52), (53.5, -28), (55, -13), (58.5, -3.2), (64, 0), (69.5, -3.4), (73.5, -13), (76, -27), (78.5, -40), (81, -52), (83, -60)]) * 1e-3; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; t = np.linspace(0, 1, 176); q = CubicSpline(s, prof)(t * s[-1]); rho, h = q[:, :1], q[:, 1:]; out = ss(.42, .62, t)[:, None]; high = ss(-.075, -.012, h)
    top = .0850 + .0125 * (.5 - .5 * np.sin(a)) ** 2 + .0040 * np.sin(a - .9) + .0030 * np.sin(2 * a + 1.1) + .0018 * np.sin(3 * a + .3); long = 1 + out * (.10 * np.sin(a + 2.2) + .07 * np.sin(2 * a + .4))                              # a little crooked, and the turned-over part is not everywhere equally long
    rr = rho * (1 + .025 * np.sin(2 * a + .4) + .014 * np.sin(3 * a + 2.0)) + out * (.0032 * np.sin(h * 150 + 1.7 * np.sin(a * 2 + .7) + .5) * np.sin(a * 1.5 + 1) + .0026 * np.sin(5 * a + 1.0 + 26 * h) + .0016 * np.sin(9 * a + 2 - 30 * h))
    z = top + h * long; P = B3 + up * z[..., None] + e1 * (rr * np.cos(a))[..., None] + e2 * (rr * .98 * np.sin(a) + .0015 * high)[..., None]
    S = Surface(P); P = P - S.N * folds(P, .0024, 24, 31)[..., None]; T = shape.tab(); head = lambda q: shape.at(np.ascontiguousarray(place.back(q)), T) * dims.SCALE * 1e-3; w = lambda q: BD.wool_at(q * 1e3) * 1e-3
    Q = push(P, w, AIR + .0075); k = out[..., None]; P = P * (1 - k) + Q * k; return push(P, head, .0058)


AIR = .0092                                                                                    # the wool stands this far off her on average, more in front, at the sides and in the folds


def torso():
    """the body of the sweater: rings that run out from the neck over the shoulders and then straight down. Each ring is laid round the body form with some air, its stitches evenly spread from the middle in front to the middle of the back"""
    from scipy.ndimage import gaussian_filter as gf
    import dims
    O = BD.B - BD.UP * 100 + BD.BACK * 5; up, side, back = BD.UP, BD.SIDE, BD.BACK; m = 1024; al = np.arange(m) / m * 2 * np.pi; n1, n2 = 170, 250; C, S_ = np.cos(al), np.sin(al); level = C[:, None] * side + S_[:, None] * back
    e = np.radians(np.arange(40, 80, .5)); D = np.cos(e)[:, None, None] * level + np.sin(e)[:, None, None] * up; r = BD.cast((O + 0 * D).reshape(-1, 3), D.reshape(-1, 3), np.full(D[..., 0].size, AIR * 1e3)).reshape(D.shape[:2]); ax = unit(BD.A - BD.B); q = O + D * r[..., None] - BD.B; far = np.linalg.norm(q - (q @ ax)[..., None] * ax, axis=-1) - (51 + AIR * 1e3 + 6); start = np.array([e[np.nonzero(far[:, i] < 0)[0][:1]].sum() or e[-1] for i in range(m)]); start = gf(start, 25, mode="wrap")          # the opening for the neck: where the shoulders begin to run out from it
    el = np.r_[np.linspace(1, 0, n1), np.zeros(n2)][:, None] * start; down = np.r_[np.zeros(n1), np.linspace(0, 318, n2 + 1)[1:]]; D = np.cos(el)[..., None] * level + np.sin(el)[..., None] * up; o = O - up * down[:, None, None] + 0 * D; g = np.degrees(el); lying = ss(14, 30, g) * ss(.55, .85, np.abs(C))[None]                 # on top of the shoulders the wool lies closer
    air = AIR * 1e3 + (4.5 * (1 - lying) + 2.0 * np.abs(S_)[None]) * ss(66, 40, g) - 3.0 * lying + 5.0 * ss(120, 300, down)[:, None]; hem = ss(262, 312, down)[:, None]; air = air - 9 * hem; r = BD.cast(o.reshape(-1, 3), D.reshape(-1, 3), np.broadcast_to(air, D.shape[:2]).ravel().copy()).reshape(D.shape[:2]); r = gf(r, (3.0, 6.0), mode=("nearest", "wrap")); P = (o + D * r[..., None]) * 1e-3
    G = np.zeros((len(P), 256, 3)); fr, bk = m * 3 // 4, m // 4                                               # evenly spread stitches: from the front over her left to the back, and on over her right
    for i, q in enumerate(P):
        for lo, ln, first in ((fr, m // 2, 192), (bk, m // 2, 64)): z = q[(lo + np.arange(ln + 1)) % m]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(z, axis=0), axis=1))]; u = np.linspace(0, s[-1], 129)[:-1]; G[i, (first + np.arange(128)) % 256] = np.stack([np.interp(u, s, z[:, k]) for k in range(3)], 1)
    s = np.concatenate([np.zeros((1, 256)), np.cumsum(np.linalg.norm(np.diff(G[:n1], axis=0), axis=2), axis=0)]); s /= s[-1:]; v = np.linspace(0, 1, n1)                                         # and the rounds evenly spread along each column of the yoke
    for j in range(256): G[:n1, j] = np.stack([np.interp(v, s[:, j], G[:n1, j, k]) for k in range(3)], 1)
    P = np.stack([gf(G[..., k], (1.5, 1.0), mode=("nearest", "wrap")) for k in range(3)], -1); S = Surface(P); f = ss(.012, .060, S.len)[:, None]; d = folds(P, .0065, 8, 41) * f + folds(P, .0028, 19, 43) * f
    for k, J, E in ((1, BD.SL, BD.EL), (-1, BD.SR, BD.ER)):                                                      # folds that run out from each armpit, in front and behind
        for b, am in ((-1, .0062 if k > 0 else .0050), (1, .0040)): c = (J - up * 64 + side * k * 12 + back * b * 46) * 1e-3; d = d + rays(P, c, side * k, up, 9, am, .082, .044, 1.1 * k + b)
    low = ss(150, 300, down)[:, None] * (1 - .7 * hem); d = d + low * .0052 * np.sin(P[..., 2] * 78 + 2.4 * np.sin(A_[None] * 2 + .6) + 2.6 * folds(P, 1., 6, 47)); return P + S.N * S.flip * d[..., None]


def sleeve(w, e, s, side, end=.078, cuff=.036, roll=True):
    """a sleeve from inside the shoulder over the elbow to a ribbed cuff. w, e, s: wrist, elbow, shoulder; end: how far from the wrist it stops; roll: the cuff is turned back over itself"""
    from scipy.ndimage import gaussian_filter1d as g1d
    ua, fa = unit(e - s), unit(w - e); a0, a1 = s + ua * .010, w - fa * end; L1, L2 = np.linalg.norm(e - a0), np.linalg.norm(a1 - e); L = L1 + L2; h = .0008; u = np.arange(-.03, L + .03, h); C = np.stack([np.interp(u, [-.03, L1, L + .03], q) for q in np.stack([a0 - ua * .03, e, a1 + fa * .03], 1)], 1); C = g1d(C, .0125 / h, axis=0, mode="nearest"); T = unit(np.gradient(C, axis=0)); v = unit(np.cross(T[0], [0, 0, 1.])); U = []
    for t in T: v = unit(v - t * (v @ t)); U.append(v)
    U = np.array(U); V = np.cross(T, U); K = g1d(np.gradient(T, h, axis=0), 3, axis=0)                               # K: how sharply the arm bends, towards the inside of the elbow
    body = L - (cuff if roll else 0); Q = L + (cuff + .006 if roll else 0); q = np.linspace(0, Q, 330); d = np.where(q < L, q, L - (q - L)); over = ss(L - .002, L + .006, q) if roll else 0 * q                       # the way along the wool: forward to the end, then back over itself
    rad = np.interp(d, [0, .018, .040, .075, L1 * .75, L1, L1 + L2 * .35, L - cuff - .020, L - cuff - .004, L], [.0330, .0365, .0418, .0455, .0435, .0425, .0435, .0440, .0370, .0352] if roll else [.0330, .0365, .0418, .0455, .0435, .0415, .0415, .0380, .0275, .0245]) + over * .0066
    at = lambda A: np.stack([np.interp(d, u, A[:, k]) for k in range(3)], 1); c, U, V, K = at(C), unit(at(U)), unit(at(V)), at(K); dirs = np.cos(A_)[None, :, None] * U[:, None] + np.sin(A_)[None, :, None] * V[:, None]; R = np.repeat(rad[:, None], 256, 1); bend = np.einsum("ik,iak->ia", K, dirs)
    k = np.exp(-((d - L1) / .045) ** 2)[:, None]; wool = 1 - ss(L - cuff - .012, L - cuff + .004, d)[:, None]; inner = np.clip(bend / max(np.abs(bend).max(), 1e-9), 0, 1)
    P = c[:, None] + dirs * R[..., None]; n = folds(P, 1., 15, 51 + int(side > 0)); n2 = folds(P, 1., 34, 57 + int(side > 0)); ph = 1.8 * np.sin(A_[None] + 1) + 1.1 * np.sin(2 * A_[None] + .5) + 1.6 * n; gather = np.exp(-((d - (L - cuff - .030)) / .034) ** 2)[:, None] * (1. if roll else .7)
    R = R + wool * ss(.035, .075, d)[:, None] * (.0040 * n + .0016 * n2 + .0068 * gather * np.sin(d[:, None] * 2 * np.pi / .027 + ph) + .0048 * k * (.35 + inner) * np.sin(d[:, None] * 2 * np.pi / .024 + 1.2 * np.sin(A_[None] * 2) + n)) + (1 - wool) * .0009 * n
    lim = .82 / np.maximum(bend, 1e-3); R = lim - np.logaddexp(0, (lim - R) / .003) * .003; R = np.maximum(R, .012); P = c[:, None] + dirs * R[..., None]; f = lambda p: BD.flesh_at(p * 1e3) * 1e-3; P = push(P, f, .0042); return P, L, Q


def inside(P, gap=-.0045):
    """is a point well inside the body of the sweater?"""
    q = P.reshape(-1, 3); return (BD.wool_at(q * 1e3) * 1e-3 - AIR < gap).reshape(P.shape[:-1])


def split(res):
    """whole rows of loops: those the pictures see from near, and those behind her or far down, which need far fewer points"""
    mid, far = [], []
    for P, N in res:
        k = (P[..., 2].mean(1) > -.42) & ((P[..., 1] - P[..., 1].mean(1, keepdims=True)).min(1) < 0)
        for g, q in ((mid, k), (far, ~k)):
            if q.any(): g.append((P[q], N[q]))
    return mid, far


def zones(S, q0, q1, w=W * .97, least=.010):
    """how many stitches each round needs, always a multiple of four, so that the columns in the middle of the chest run on"""
    q = np.arange(q0, q1 - 1e-6, D_); L = np.interp(q, S.len, S.round) / w; out = []; n = 4 * round(L[0] / 4); a = q0
    for x, l in zip(q, L):
        if abs(l - n) > 3.2 and x - a >= least: out.append((a, x, n)); a, n = x, 4 * round(l / 4)
    return out + [(a, q1, n)]


if __name__ == "__main__":
    t0 = time.time(); say = lambda x: print(f"  {time.time() - t0:5.1f} s {x}", flush=True); arms = np.load(f"{ROOT}/out/girl/arms.npz"); D = {}
    c = collar(); say("collar"); t = torso(); say("body"); SL = [(k, sd, *sleeve(*arms[k], side, **kw)) for side, k, sd, kw in ((1, "L", 13, {}), (-1, "R", 14, dict(end=-.010, cuff=.046, roll=False)))]; say("sleeves")
    x = t[:, :, 0]; high = (t[..., 2] > -.16) & (t[..., 2] < -.09); print(f"  over the shoulders with wool {1e3 * (x[high].max() - x[high].min() + 2 * YARN):.0f} mm")
    if sys.argv[1:] == ["cloth"]:
        for n, P in (("collar", c), ("body", t), ("L", SL[0][2]), ("R", SL[1][2])): i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(256), indexing="ij"); k = (j + 1) % 256; D[n + "_v"] = P.reshape(-1, 3).astype("f4"); D[n + "_f"] = np.stack([i * 256 + j, i * 256 + k, (i + 1) * 256 + k, (i + 1) * 256 + j], -1).reshape(-1, 4).astype("i4")
        np.savez(f"{ROOT}/out/girl/cloth.npz", **D); say("only cloth"); sys.exit()
    rib = lambda i, n: 1 if i % 4 < 2 else -1; S = SC = Surface(c); S.flip = -1; co = knit(S, [(.012, S.len[-1], 4 * round(S.round[-60] / W / 4))], rib=rib, seed=11, ns=12); S = Surface(t); L = S.len[-1]; yo = float(S.len[170]); bo = knit(S, zones(S, 0., yo), seed=12, D_=D_ * .86, ns=8) + knit(S, zones(S, yo, L - .05), seed=16, ns=8) + knit(S, [(L - .05, L, 4 * round(S.round[-20] / W / 4))], rib=rib, seed=15, ns=8); near = co; mid, far = split(bo)
    for k, sd, p, end, full in SL:
        S = Surface(p); at = lambda q: float(np.interp(q / full * (S.n - 1), np.arange(S.n), S.len)); cuff = .036 if k == "L" else .046; body = knit(S, zones(S, at(.004), at(end - cuff)), seed=sd, ns=8); cu = knit(S, [(at(end - cuff), S.len[-1], 4 * round((.036 if k == "L" else .027) * 6.283 / W / 4))], rib=rib, seed=sd + 5, ns=8); keep = [~inside(P).all(1) for P, N in body]; body = [(P[q], N[q]) for (P, N), q in zip(body, keep) if q.any()]
        for g, q in zip((mid, far), split(body + cu)): g += q
    P1, r1 = pills(near); L = SC.len[-1]; extra = pulled(SC, [(L - .030, .675, .0055), (L - .012, .905, .0065)]); p0, n0 = SC.at(np.interp(np.array([L - .001]), SC.len, np.arange(SC.n)), np.array([.612])); e_ = np.array([[0, 0, 0], [-.003, -.003, -.0005], [-.0070, -.0045, .0028], [-.0085, -.0015, .0074], [-.0062, .0025, .0098], [-.0030, .0030, .0085]]) * .8; extra.append(strand(p0[0] + e_, YARN * .8, 60)); dv, df, da = darn(SC, L - .034, .640); D.update(darn_v=dv.astype("f4"), darn_f=df.astype("i4"), darn_a=da.astype("f4"))
    say("loops"); v, f, a = join([tubes(near)] + extra); D["near_v"], D["near_f"], D["near_a"] = v.astype("f4"), f.astype("i4"), a.astype("f4")
    linings = lining(t, SL, c)
    v2, f2, a2 = join(linings + [tubes_front(mid, 5)] + ([tubes_front([(P[:, ::2], N[:, ::2]) for P, N in far], 4)] if far else [])); D["far_v"], D["far_f"], D["far_a"] = v2.astype("f4"), f2.astype("i4"), a2.astype("f4"); P, r = fuzz(near, .30); P2, r2 = fuzz(mid, .16); P, r = np.concatenate([P, P2]), np.concatenate([r, r2]); D["fuzz_p"], D["fuzz_r"] = np.concatenate([P, P1]).astype("f4"), np.concatenate([r, r1]).astype("f4"); np.savez(f"{ROOT}/out/girl/knit_new.npz", **D); os.replace(f"{ROOT}/out/girl/knit_new.npz", f"{ROOT}/out/girl/knit.npz"); say(f"near {len(v)} points, far {len(v2)} points, {len(P)} fibres")
