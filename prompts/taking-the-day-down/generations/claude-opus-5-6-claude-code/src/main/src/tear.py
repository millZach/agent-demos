"""The hole the needle leaves in the silk. The tip comes through at 5.31 s, the cloth slides down the shaft, is stuck, and the pull tears it on, away from the needle and up the cloth, in three jerks, until it comes free (7.5 s).
From then on the hole stays: in the corner that flies up, in the sheet that hangs over the lake, in the wet end that leaves it.
A true hole, not a transparent spot: whatever is seen through the silk is day (scene.py), so through the hole one sees the night.
Round the hole the cloth gets a finer net of its own (K times), slit along one column. The two lips move apart ON the surface that is there, so nothing new can go through anything; what lies beside them is bunched up a little.
T = Tear(2049); T.points(X, second); T.more(attribute); T.faces(quads) -> quads, triangles; T.threads(X, second) -> lines, radii"""
import numpy as np

HELD = (20, 1018)          # the spot that hangs from the needle, in the fine net
ROWS, COLS, K = (4, 96), (980, 1048), 4          # the piece that gets the finer net
DR, DL, DQ = .85, .75, .965          # metres between two rows; between two columns left of the spot, and right of it
THRU, STUCK, FREE = 5.31, 5.95, 7.52          # film seconds, as in snag.py: the tip comes through, the cloth is stuck, it slips off the tip
#        second, how far the tear reaches up the cloth from the needle, how far it gapes to the left and to the right (m): while the needle holds it the pull draws the lips apart, freed they close a little
GROWS = np.array([(5.31, .0, .0, .0), (5.60, 2.6, 2.0, 2.0), (5.92, 6.0, 3.6, 4.2), (6.02, 16., 4.6, 7.8), (6.14, 20.5, 5.0, 9.4), (6.62, 22.5, 5.2, 9.8), (6.72, 28., 5.6, 11.), (6.84, 31., 5.8, 11.6), (7.22, 32.5, 6.0, 11.8), (7.36, 36., 6.3, 12.), (7.52, 38., 6.6, 11.), (7.85, 38., 6.8, 7.2), (20., 38., 6.8, 6.8)])
FRONT = 3.4          # and so far towards the hem, once the needle is out of it
WIDE = 26.          # so far beside the slit the cloth is bunched up
ss = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1))
def line(v, wave, seed):
    """Smooth random hills along a line, about -1 to 1 (Blender's own Python has no numba, so not noise.py)."""
    x = np.asarray(v, np.float64) / wave + 11.7 + .618 * seed; i = np.floor(x); f = x - i; u = f * f * f * (f * (f * 6 - 15) + 10); g = lambda k: 2 * np.modf(np.abs(np.sin(k * 12.9898 + seed * 78.233)) * 43758.5453)[0] - 1; return 2.4 * (g(i) * f * (1 - u) + g(i + 1) * (f - 1) * u)


def grown(t):
    """How far the tear reaches up the cloth, down to the hem, to the left and to the right, at film second t: in jerks, each quick at first."""
    from scipy.interpolate import PchipInterpolator
    q = PchipInterpolator(GROWS[:, 0], GROWS[:, 1:])(np.clip(t, GROWS[0, 0], GROWS[-1, 0])); return float(q[0]), FRONT * float(ss(t, FREE - .10, FREE + .10)), float(q[1]), float(q[2])


def frays(s, seed):
    """The small ins and outs of the torn edge (m): stretches that stayed nearly straight along a thread, and shorter rough ones. Even teeth all along look like zigzag scissors."""
    v = s + 1.5 * line(s, 8.3, seed + 5) + .8 * line(s, 3.1, seed + 6); rough = .30 + 1.05 * ss(line(s, 6.7, seed + 7), -.25, .75); return .24 * line(s, 5.9, seed + 1) + rough * (.80 * (.42 - np.abs(line(v, 2.1, seed + 2))) + .26 * line(v, .62, seed + 3))


# The torn edges: metres up the cloth from the needle, metres beside the path of the tear. Woven cloth tears along its threads: straight runs, then a step sideways. The steps lie at different heights on the two sides
# (at the same height the hole looked like a figure with head and shoulders; smooth and round like an almond it did not look like cloth). PATH: the tear itself wanders to one side, with a jerk where it had stopped; at its end it has to be back on the slit.
LEFT = np.array([(-3.4, 5.4), (-2.2, 6.2), (8.8, 5.7), (9.6, 3.9), (18.2, 3.4), (18.9, 2.2), (27.6, 2.0), (28.2, 1.2), (38., .9)])
RIGHT = np.array([(-3.4, 6.4), (3.6, 5.6), (4.3, 6.6), (13.2, 5.2), (14., 3.5), (23.2, 3.0), (23.9, 1.9), (38., 1.2)])
PATH = np.array([(-3.4, 0.), (6., 0.), (20.4, .8), (21.2, 2.2), (31., 3.1), (38., 0.)])


def lips(s, t):
    """Where the left and the right edge of the hole run (metres beside the slit), for places s along it, and how wide it gapes there. All 0 where the cloth is whole."""
    L, A, *W = grown(t); s = np.asarray(s, np.float64)
    if L < .05: return s * 0, s * 0, s * 0
    a = s + A; whole = L + A; free = float(ss(t, FREE - .05, FREE + .25)); end = np.where((a <= 0) | (a >= whole), 0, np.clip((whole - a) / (.26 * whole), 0, 1) ** .8); out = []
    for q, w, R, slant in zip((LEFT, RIGHT), W, (4.6 - .8 * free, 4.6 - 3.3 * free), (.55 * free, 0.)):          # round the needle the lower edge is round; freed, it is slanted on one side and has a corner on the other
        x = np.clip(a / min(R, .4 * whole), 0, 1); out.append(end * (np.sqrt(np.clip(1 - (1 - x) ** 2, 0, 1)) * (1 - slant) + x * slant) * np.interp(s, q[:, 0], q[:, 1]) * w / 6.8)
    h = (out[0] + out[1]) / 2; k = np.clip(h / 1.4, 0, 1); mid = ss(whole - a, 0, 5.) * np.interp(s, PATH[:, 0], PATH[:, 1]) * (h > 0) + .45 * k * ss(s, 5., 10.) * frays(s, 52); l, r = (np.maximum(q + .75 * k * frays(s, seed), 0) * (h > 0) for q, seed in zip(out, (33, 47))); return mid - l, mid + r, h


def whole(n0, n1, thin=2):
    """The squares of the moved net (every thin-th point of the fine one) as triangles, without those that ever lie in the hole: filmprep.py asks with them which land is seen by night."""
    from sheet import faces
    F = faces(n0, n1).reshape(-1, 6); r, c = np.divmod(np.arange((n0 - 1) * (n1 - 1)), n1 - 1); S = ((r + .5) * thin - HELD[0]) * DR; c = (c + .5) * thin - HELD[1]; U = c * np.where(c < 0, DL, DQ); out = np.zeros(len(F), bool)
    for t in (6.4, 7.0, 7.36, 7.5, 20.): m = np.abs(U) < 20; l, r_, h = lips(S[m], t); q = (h > .3) & (U[m] > l - .4) & (U[m] < r_ + .4); out[np.nonzero(m)[0][q]] = True
    return F[~out].reshape(-1)


def cubic(f):
    """Weights of the four neighbours (Catmull and Rom)."""
    return np.stack([-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3], -1)


class Tear:
    def __init__(s, n=2049, r0=0, c0=0, n1=None):
        """n: points of the fine net each way. r0, c0, n1: only a piece of the net is there (tests)."""
        s.n, s.n1, s.r0, s.c0 = n, n1 or n, r0, c0; (a, b), (c, d) = ROWS, COLS; nr, nc = (b - a) * K + 1, (d - c) * K + 1; s.shape = nr, nc; r = a + np.arange(nr) / K; q = c + np.arange(nc) / K; s.S = (r - HELD[0]) * DR; s.U = (q - HELD[1]) * np.where(q < HELD[1], DL, DQ); s.r = r; s.j0 = (HELD[1] - c) * K
        i = np.nonzero((s.S > -FRONT - .01) & (s.S < GROWS[:, 1].max() + .01))[0]; s.slit = np.arange(i[0], i[-1] + 1)          # rows of the finer net where the lips are two
        first = s.n * s.n1; ids = np.full((nr, nc), -1, np.int64); I, J = np.mgrid[0:nr, 0:nc]; rim = ((I == 0) | (I == nr - 1) | (J == 0) | (J == nc - 1)) & (I % K == 0) & (J % K == 0); ids[rim] = (a + I[rim] // K - r0) * s.n1 + (c + J[rim] // K - c0); new = ids < 0; ids[new] = first + np.arange(new.sum()); s.ids = ids
        s.i, s.j = I[new], J[new]; s.right = first + int(new.sum()) + np.arange(len(s.slit)); s.i = np.concatenate([s.i, s.slit]); s.j = np.concatenate([s.j, np.full(len(s.slit), s.j0)]); s.side = np.concatenate([np.where(s.j[:-len(s.slit)] > s.j0, 1, -1), np.ones(len(s.slit), int)]); s.count = len(s.i)
        R, C = s.r[s.i], c + s.j / K; s.R, s.C = R, C; s.at = s.index(R, C); s.border = np.minimum(np.minimum(s.i, nr - 1 - s.i), np.minimum(s.j, nc - 1 - s.j)) / K
        g = np.random.default_rng(5); T = []          # loose threads: side, place along the slit, length, slant, thickness, own beat; a short fringe in small bunches, and a few long ones
        for side in (-1, 1):
            at = -FRONT + .4
            while at < GROWS[:, 1].max() - .6:
                ln = float(np.clip(g.lognormal(-.35, .55), .25, 2.4)); [T.append((side, at + g.normal(0, .12), ln * g.uniform(.6, 1.15), g.normal(0, .45), g.uniform(.030, .055), at * .05 + g.uniform(-.45, .45))) for _ in range(g.integers(1, 4))]; at += g.uniform(.45, 2.1)
        for side, at, ln in ((-1, 2.6, 4.2), (1, 8.4, 3.4), (-1, 13.8, 5.2), (1, 20.8, 6.4), (1, 21.2, 4.4), (-1, 21.6, 3.6), (1, 31.2, 5.4), (-1, 31.6, 3.8), (-1, 36., 3.)): T.append((side, at, ln, g.normal(0, .3), g.uniform(.045, .06), at * .05 + g.uniform(-.3, .3)))
        s.T = T

    def index(s, R, C):
        """The four points round a place of the net and their shares, for everything but the position."""
        i, j = np.floor(R).astype(int), np.floor(C).astype(int); f, g = R - i, C - j; i, j = i - s.r0, j - s.c0; k = i * s.n1 + j; return np.stack([k, k + 1, k + s.n1, k + s.n1 + 1]), np.stack([(1 - f) * (1 - g), (1 - f) * g, f * (1 - g), f * g])

    def more(s, a):
        """An attribute (one or three numbers a point) of the net, with the values of the new points behind it."""
        a = np.asarray(a); v = a.reshape(s.n * s.n1, -1).astype(np.float32); k, w = s.at; q = (v[k] * w[..., None].astype(np.float32)).sum(0); q = np.round(q) if a.dtype.kind in 'iu' else q; return np.concatenate([v, q]).astype(a.dtype).reshape(-1, *([v.shape[1]] if v.shape[1] > 1 else []))

    def on(s, X, R, C):
        """Points of the cloth at any place of the net, on smooth lines through its points."""
        i, j = np.floor(R).astype(int), np.floor(C).astype(int); a, b = cubic(R - i), cubic(C - j); i, j = i - s.r0, j - s.c0; o = np.zeros((len(R), 3))
        for p in range(4):
            for q in range(4): o += X[np.clip(i + p - 1, 0, X.shape[0] - 1), np.clip(j + q - 1, 0, X.shape[1] - 1)] * (a[:, p] * b[:, q])[:, None]
        return o

    def upright(s, X, R, C):
        """Which way the cloth faces there (the side the needle came out of), without its small folds."""
        from scipy.ndimage import gaussian_filter
        a, b, c, d = ROWS[0] - s.r0, ROWS[1] - s.r0 + 1, COLS[0] - s.c0, COLS[1] - s.c0 + 1; P = np.stack([gaussian_filter(X[a:b, c:d, k].astype(np.float64), 1.6, mode='nearest') for k in range(3)], -1); n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); n = np.stack([gaussian_filter(n[..., k], 1.6, mode='nearest') for k in range(3)], -1); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        i, j = np.clip(R - ROWS[0], 0, b - a - 1.001), np.clip(C - COLS[0], 0, d - c - 1.001); i0, j0 = i.astype(int), j.astype(int); f, g = (i - i0)[:, None], (j - j0)[:, None]; o = (n[i0, j0] * (1 - g) + n[i0, j0 + 1] * g) * (1 - f) + (n[i0 + 1, j0] * (1 - g) + n[i0 + 1, j0 + 1] * g) * f; return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)

    def column(s, u): return HELD[1] + np.where(u < 0, u / DL, u / DQ)

    def points(s, X, t):
        """All points of the net at film second t, the new ones behind the old ones. X: the net, (rows, columns, 3) or flat."""
        X = np.asarray(X).reshape(s.n, s.n1, 3); S = s.S[s.i]; U = s.U[s.j]; l, r, h = lips(s.S, t)
        if h.max() <= 0: return np.concatenate([X.reshape(-1, 3), s.on(X, s.R, s.C).astype(np.float32)])
        e = np.where(s.side > 0, r[s.i], l[s.i]); d = np.abs(U); u = U + e * np.clip(1 - d / WIDE, 0, 1) ** 2; R, C = s.R, s.column(u); P = s.on(X, R, C); out = d < 9
        # the lips do not lie flat: they turn up a little to the side the needle came out of, in uneven waves
        k = np.clip(h[s.i] / 3., 0, 1) * (ss(S, 5., 10.) if t < FREE else ss(S, 5. - 9. * float(ss(t, FREE, FREE + .3)), 10. - 9. * float(ss(t, FREE, FREE + .3)))); wave = np.where(s.side > 0, .62 * line(S, 5.2, 83) + .30 * line(S, 2.1, 84), .62 * line(S, 5.8, 85) + .30 * line(S, 2.3, 86)); up = k * (.55 * np.exp(-d / 1.3) + 1.25 * wave * np.exp(-d / 2.6)); m = np.abs(up) > 1e-3
        if m.any(): P[m] += up[m, None] * s.upright(X, R[m], C[m])
        return np.concatenate([X.reshape(-1, 3), P.astype(np.float32)])

    def faces(s, F):
        """The net's squares without those that get finer ones, and what takes their place: squares, and triangles where the finer net meets the old one."""
        F = np.asarray(F).reshape(-1, 4); r, c = np.divmod(F.min(1), s.n1); r, c = r + s.r0, c + s.c0; (a, b), (c0, d) = ROWS, COLS; inside = (r >= a) & (r < b) & (c >= c0) & (c < d); ring = ((r == a - 1) | (r == b)) & (c >= c0) & (c < d) | ((c == c0 - 1) | (c == d)) & (r >= a) & (r < b)
        g = s.ids; nr, nc = s.shape; i, j = np.mgrid[0:nr - 1, 0:nc - 1]; two = np.full(nr, -1, np.int64); two[s.slit] = s.right; low = np.where((j == s.j0) & (two[i] >= 0), two[i], g[i, j]); high = np.where((j == s.j0) & (two[i + 1] >= 0), two[i + 1], g[i + 1, j]); fine = np.stack([low, g[i, j + 1], g[i + 1, j + 1], high], -1).reshape(-1, 4)
        quads, tris = [F[~inside & ~ring], fine], []          # all the same way round: (row, column), (row, column + 1), (row + 1, column + 1), (row + 1, column)
        node = lambda y, x: (y - s.r0) * s.n1 + x - s.c0
        for x in range(c0, d):
            for y, o in ((a, a - 1), (b, b + 1)): t = g[0 if y == a else nr - 1, (x - c0) * K:(x - c0) * K + K + 1]; A, B = node(o, x), node(o, x + 1); f = (y == b); quads.append(np.array([[A, t[2], t[1], t[0]], [B, t[4], t[3], t[2]]])[:, ::-1 if f else 1]); tris.append(np.array([[A, B, t[2]]])[:, ::-1 if f else 1])
        for y in range(a, b):
            for x, o in ((c0, c0 - 1), (d, d + 1)): t = g[(y - a) * K:(y - a) * K + K + 1, 0 if x == c0 else nc - 1]; A, B = node(y, o), node(y + 1, o); f = (x == c0); quads.append(np.array([[A, t[2], t[1], t[0]], [B, t[4], t[3], t[2]]])[:, ::-1 if f else 1]); tris.append(np.array([[A, B, t[2]]])[:, ::-1 if f else 1])
        return np.concatenate(quads).astype(np.int32), np.concatenate(tris).astype(np.int32)

    def threads(s, X, t, water=None, m=10):
        """The loose threads: lines of m points each, always as many (where the cloth is still whole they are drawn up to nothing). They come over the torn edge and hang down on the lower side of the cloth, the air plays with them."""
        X = np.asarray(X).reshape(s.n, s.n1, 3); q = np.array(s.T); side, at, ln, slant, th, ph = q.T; l, r, h = lips(at, t); beat = float(ss(t, 7.3, 7.7) * (1 - ss(t, 11.2, 11.9))); k = ss(h, .25, 1.6) * np.where(at < 5.5, ss(t, FREE - .05, FREE + .12), 1.); ln = ln * k * (1 - .7 * float(ss(t, 11.1, 11.6)))          # wet ones cling to the cloth
        e = np.where(side > 0, r, l); R = HELD[0] + at / DR; A, B = s.on(X, R, s.column(e + side * .25)), s.on(X, R + .9 * slant / DR, s.column(e - side * .65)); d = B - A; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); n = s.upright(X, R, s.column(e)); n = n * np.where(n[:, 2:] > 0, -1., 1.)
        wind = np.stack([np.sin(8.2 * t + ph) + .5 * np.sin(17.3 * t + 1.7 * ph), np.cos(6.9 * t + .8 * ph) + .5 * np.sin(14.9 * t + 2.1 * ph), 0 * ph], 1) * (.10 + .26 * beat); fall = np.array([0., 0., -1.]) + wind; P = [A + n * .05]
        for i in range(m - 1): p = (i + .5) / (m - 1); w = (.92 * ss(p * ln, .12, 1.25))[:, None]; v = d * (1 - w) + fall * w + n * (.25 * (1 - p)); v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9); P.append(P[-1] + v * (ln / (m - 1))[:, None])
        P = np.stack(P, 1); water is None or np.maximum(P[..., 2], water + .05, out=P[..., 2]); return list(P), list(th * np.minimum(1., k * 4) + 1e-4)

    def outline(s, X, t, thin=1):
        """The edge of the hole as a closed line in space, for maps from above. thin: only every so many points of the net are there."""
        l, r, h = lips(s.S, t); k = np.nonzero(h > .05)[0][::2]
        return None if len(k) < 3 else s.on(np.asarray(X), np.concatenate([s.r[k], s.r[k][::-1]]) / thin, s.column(np.concatenate([l[k], r[k][::-1]])) / thin)
