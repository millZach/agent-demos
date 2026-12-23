"""World 4 helper: the snowflake. Gradient noise, Koch outlines and the terrace every tier is a smaller, turned copy of.
A tier is built once at radius 1 (tips at radius 1, height 0 at the tips) and placed with scale rn and a turn of 30 degrees per tier."""
from w1_geo import *
from w1_geo import _hash

Q4 = .56                       # size of each tier against the one below: just under 1/sqrt 3, so its tips reach the notches of the next
R4 = [.345 / Q4 ** j for j in range(8)]      # .345 .616 1.10 1.96 3.51 6.26 11.2 20.0
TILT, SLOPE = .24, .5          # terraces fall towards their tips; tips sit on a cone of slope .5 (the layout Zach approved)
AZ0 = 12.0                     # the side the tiers and the lantern face, degrees (the camera's average)
DEPTH = .36                    # how far the cliff reaches below the tip, in tier radii
MET = .0070                    # one metre, in tier radii
def ztip(rn): return -.22 - SLOPE * rn
def turn4(j): return math.radians(AZ0 - 90 + 30 * ((j + 1) % 2)) - math.pi / 2      # arm 0 of an odd tier points at the camera; the top tier is number 1
def rot2(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s], [s, c]])

# ---------------------------------------------------------------- gradient noise in 3D
def _h3(x, y, z, seed):
    h = (x.astype(np.uint32) * np.uint32(374761393)) ^ (y.astype(np.uint32) * np.uint32(668265263)) ^ (z.astype(np.uint32) * np.uint32(2147483647)) ^ np.uint32(seed * 974634777 & 0xffffffff)
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177); h = (h ^ (h >> np.uint32(16))) * np.uint32(2246822519); return h ^ (h >> np.uint32(15))
_G = np.array([[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1], [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1], [1, 1, 0], [-1, 1, 0], [0, -1, 1], [0, -1, -1]], 'f4')
def noise3(p, seed=0):
    """Perlin noise, about -1..1. p (n,3)."""
    p = np.asarray(p, 'f4'); i = np.floor(p); f = p - i; i = i.astype(np.int64) & 0xffffffff; u = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for a in (0, 1):
        wa = u[:, 0] if a else 1 - u[:, 0]
        for b in (0, 1):
            wb = wa * (u[:, 1] if b else 1 - u[:, 1])
            for c in (0, 1):
                g = _G[_h3(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed) & np.uint32(15)]
                out = out + wb * (u[:, 2] if c else 1 - u[:, 2]) * (g[:, 0] * (f[:, 0] - a) + g[:, 1] * (f[:, 1] - b) + g[:, 2] * (f[:, 2] - c))
    return out
def fbm3(p, seed=0, oct=4, gain=.5, lac=2.03):
    s = 0; k = 1.0; a = 0.0; p = np.asarray(p, 'f4')
    for o in range(oct): s = s + k * noise3(p, seed + o * 31); a += k; k *= gain; p = p * lac + 7.3
    return s / a
def ridged3(p, seed=0, oct=4, gain=.5, lac=2.07):
    s = 0; k = 1.0; a = 0.0; p = np.asarray(p, 'f4')
    for o in range(oct): s = s + k * (1 - np.abs(noise3(p, seed + o * 31)) * 1.9); a += k; k *= gain; p = p * lac + 3.1
    return s / a
def p3(x, y, z=0.0): x, y, z = np.broadcast_arrays(x, y, z); return np.stack([x.ravel(), y.ravel(), z.ravel()], -1)

# ---------------------------------------------------------------- outlines
def koch4(depth=3):
    """Koch snowflake, tips at radius 1, arm 0 along +y, counter-clockwise."""
    p = np.array([[math.cos(a), math.sin(a)] for a in np.arange(3) * TAU / 3 + math.pi / 2])
    for _ in range(depth):
        q = []
        for a, b in zip(p, np.roll(p, -1, 0)): d = (b - a) / 3; m = a + d; q += [a, m, m + np.array([d[0] * .5 + d[1] * .8660254, -d[0] * .8660254 + d[1] * .5]), a + 2 * d]
        p = np.array(q)
    return p
KO = koch4(3)
def inside4(P, poly=KO):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool); a, b = poly, np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        m = (y0 > y) != (y1 > y); r[m] ^= x[m] < (x1 - x0) * (y[m] - y0) / (y1 - y0) + x0
    return r
def sdf4(P, poly=KO):
    """Distance to the outline, positive inside."""
    P = np.asarray(P, 'f4'); d = np.full(len(P), 1e9, 'f4'); a, b = poly.astype('f4'), np.roll(poly, -1, 0).astype('f4')
    for p, q in zip(a, b):
        e = q - p; t = np.clip(((P - p) @ e) / (e @ e), 0, 1); w = P - p - t[:, None] * e; d = np.minimum(d, w[:, 0] ** 2 + w[:, 1] ** 2)
    return np.where(inside4(P, poly), 1, -1) * np.sqrt(d)
_SD = {}
def sdq(P, poly=KO, n=440):
    """sdf4 read from a table: the same outline is asked for millions of times."""
    if 'g' not in _SD: g = np.linspace(-1.1, 1.1, n, dtype='f4'); X, Y = np.meshgrid(g, g, indexing='ij'); _SD['g'] = sdf4(np.c_[X.ravel(), Y.ravel()], poly).reshape(n, n)
    G = _SD['g']; P = np.asarray(P, 'f4'); q = np.clip((P + 1.1) / 2.2 * (n - 1), 0, n - 1.001); i = q.astype(np.int32); f = q - i; a, b = i[:, 0], i[:, 1]; u, v = f[:, 0], f[:, 1]
    return (G[a, b] * (1 - u) + G[a + 1, b] * u) * (1 - v) + (G[a, b + 1] * (1 - u) + G[a + 1, b + 1] * u) * v - np.maximum(np.hypot(*(P - np.clip(P, -1.1, 1.1)).T), 0)
def smooth_ring(a, s):
    """Gaussian blur round a closed ring of samples."""
    n = len(a); k = np.fft.rfftfreq(n) * n; w = np.exp(-2 * (math.pi * s * k / n) ** 2); f = np.fft.rfft(a, axis=0); return np.fft.irfft(f * (w[:, None] if a.ndim > 1 else w), n, axis=0)
def ring4(m=24, poly=KO, round_=1.5, nr=5.0):
    """Outline resampled with m points a side, corners eased, and its outward normals."""
    t = np.arange(m) / m; a, b = poly, np.roll(poly, -1, 0); P = (a[:, None] + (b - a)[:, None] * t[None, :, None]).reshape(-1, 2); P = smooth_ring(P, round_)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.linalg.norm(N, axis=1)[:, None]; N = smooth_ring(N, nr); N /= np.linalg.norm(N, axis=1)[:, None]; return P, N

# ---------------------------------------------------------------- streets: a snow crystal drawn on every terrace
def arm_lines():
    """(a, b, half width) in arm coordinates, arm along +y."""
    L = [((0, .30), (0, .93), .0155)]
    for y, l in ((.455, .20), (.585, .30)):
        for s in (-1, 1): L.append(((0, y), (s * l * math.sin(math.pi / 3), y + l * math.cos(math.pi / 3)), .0105))
    return L
ARMS = [rot2(k * math.pi / 3) for k in range(6)]
def path_dist(P):
    """Signed distance to the edge of the nearest street (negative on it). Streets: six arms with side branches, and a ring under the upper cliff."""
    P = np.asarray(P, 'f4'); d = np.full(len(P), 9.0, 'f4')
    for M in ARMS:
        Q = P @ M
        for a, b, w in arm_lines():
            a, b = np.array(a, 'f4'), np.array(b, 'f4'); e = b - a; t = np.clip(((Q - a) @ e) / (e @ e), 0, 1); v = Q - a - t[:, None] * e; d = np.minimum(d, np.hypot(v[:, 0], v[:, 1]) - w)
    return d
def upper_sdf(P): return Q4 * sdq((np.asarray(P) / Q4) @ rot2(math.pi / 6))      # distance to the foot of the next tier up, positive inside it

# ---------------------------------------------------------------- the terrace
def tread_h(P, seed=0, fine=True):
    """Height of the snow on a terrace, tier radius 1."""
    P = np.asarray(P, 'f4'); r = np.hypot(P[:, 0], P[:, 1]); h = TILT * (1 - r); du = -upper_sdf(P); h = h + .030 * np.exp(-np.maximum(du, 0) / .030) * (1 + .6 * noise3(p3(P[:, 0] * 9, P[:, 1] * 9), seed + 3))      # drift banked against the cliff above
    d = path_dist(P); open_ = ss(0, .02, d)
    h = h + open_ * (.0065 * fbm3(p3(P[:, 0] * 7, P[:, 1] * 7), seed + 5, 3) + .0025 * np.exp(-np.maximum(d, 0) / .008))      # rolls, and banks thrown up beside the streets
    if fine:      # wind-packed ridges, long across the wind
        w = P @ rot2(.5); s = ridged3(p3(w[:, 0] * 22 + 1.5 * noise3(p3(P[:, 0] * 6, P[:, 1] * 6), seed + 9), w[:, 1] * 64), seed + 11, 3); m = ss(-.25, .35, noise3(p3(P[:, 0] * 4.3, P[:, 1] * 4.3), seed + 12)); h = h + open_ * (.0030 * m * np.maximum(s - .35, 0) * 1.5 + .0006 * noise3(p3(P[:, 0] * 160, P[:, 1] * 160), seed + 14))
    return h
def tread_mesh(seed, n=760):
    """Snow surface inside the outline, under the rim strip of the cliff. col: path, drift, hollow, _"""
    g = np.linspace(-1, 1, n, dtype='f4'); X, Y = np.meshgrid(g, g, indexing='ij'); P = np.c_[X.ravel(), Y.ravel()]; ok = (np.hypot(P[:, 0], P[:, 1]) > .26) & (sdq(P) > .010); ix = np.full(len(P), -1); ix[ok] = np.arange(ok.sum()); I = np.arange(n * n).reshape(n, n); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = ix[F]; F = F[(F >= 0).all(1)]; P = P[ok]
    h = tread_h(P, seed); d = path_dist(P); rut = noise3(p3(P[:, 0] * 90, P[:, 1] * 90), seed + 21); h = np.where(d < 0, h - .0012 + .0007 * rut, h)
    col = np.c_[ss(.004, -.004, d), np.exp(-np.maximum(-upper_sdf(P), 0) / .05), .5 + .5 * fbm3(p3(P[:, 0] * 14, P[:, 1] * 14), seed + 22, 3), np.zeros(len(P))]
    return np.c_[P, h], F, col
def cliff_mesh(seed, m=24, rows=72):
    """Rim of snow with an overhanging lip, then blue ice in fluted curtains over banded rock with snow on every ledge. col: snow, ice, hollow, height (0 foot, 1 rim)"""
    P, N = ring4(m); k = len(P); s = np.arange(k) / m; r = np.hypot(*P.T); zr = tread_h(P - N * .02, seed, fine=False)
    big = noise3(p3(P[:, 0] * 5, P[:, 1] * 5), seed + 40); P = P + N * (.007 * fbm3(p3(P[:, 0] * 16, P[:, 1] * 16), seed + 41, 3))[:, None]
    lip = .008 + .010 * ss(-.5, .7, noise3(p3(P[:, 0] * 9, P[:, 1] * 9), seed + 42)); thick = .010 + .010 * ss(-.4, .8, noise3(p3(P[:, 0] * 13, P[:, 1] * 13), seed + 43)); lump = .0022 * noise3(p3(P[:, 0] * 70, P[:, 1] * 70), seed + 44)
    O, Z, C = [], [], []      # offset outwards, height, colour, row by row
    inset = [.042, .030, .019, .010, .004]
    for q in inset: base = tread_h(P - N * q, seed); O.append(np.full(k, -q)); Z.append(base + (-.004 if q == .042 else .0012 + .0030 * (1 - q / .042) ** 2 * 2)); C.append(np.c_[np.ones(k), np.zeros(k), np.full(k, .5), np.ones(k)])
    top = Z[-1]
    for a in (.15, .40, .65, .88, 1.10, 1.35, 1.6): t = a * math.pi / 2 * 1.15; O.append(lip * math.sin(min(t, math.pi)) + lump * min(a, 1)); Z.append(top - thick * (1 - math.cos(t)) * .62 + lump); C.append(np.c_[np.full(k, 1.0), np.zeros(k), np.full(k, .5 if a < 1.2 else .25), np.ones(k)])
    z0 = Z[-1]; zb = -DEPTH; patch = ss(-.46, -.20, fbm3(p3(P[:, 0] * 4.4, P[:, 1] * 4.4), seed + 45, 2) + .05 * big)      # 1 = ice curtain, 0 = bare rock
    melt = smooth_ring(ss(.86, .575, r) * .0, 2.0)
    for i in range(rows):
        v = (i + 1) / rows; w = v ** 1.12; z = z0 + (zb - z0) * w; p = np.c_[P, z]; down = (top - z)
        edge = patch + .55 * noise3(p3(P[:, 0] * 26, P[:, 1] * 26, z * 7), seed + 46) + .30 * (.55 - ss(.02, .30, down)); ice = ss(.38, .62, edge)
        fl = ridged3(p3(P[:, 0] * 46, P[:, 1] * 46, z * 3.2), seed + 47, 2); fl2 = noise3(p3(P[:, 0] * 120, P[:, 1] * 120, z * 9), seed + 48); bulge = .5 + .5 * np.sin(z * 95 + 5 * noise3(p3(P[:, 0] * 12, P[:, 1] * 12), seed + 49))
        oi = -.004 + .0105 * np.clip(fl, 0, 1) * (.45 + .55 * ss(0, .08, down)) + .0022 * fl2 + .0016 * bulge
        band = z * 46 + 1.6 * noise3(p3(P[:, 0] * 3.1, P[:, 1] * 3.1), seed + 50) + .7 * noise3(p3(P[:, 0] * 11, P[:, 1] * 11, z * 4), seed + 51); fr = band - np.floor(band); lev = _hash(np.floor(band).astype(np.int64), np.zeros(k, np.int64), seed + 52)
        cr = np.abs(noise3(p3(P[:, 0] * 34, P[:, 1] * 34, z * 14), seed + 53)); block = noise3(p3(P[:, 0] * 24, P[:, 1] * 24, z * 20), seed + 54)
        oro = -.011 + .012 * lev + .0060 * block - .008 * ss(.10, .0, cr) + .0075 * ss(.55, .05, fr) + .0016 * fl2; ledge = ss(.80, .97, fr) * ss(.25, .6, lev)
        o = oi * ice + oro * (1 - ice); o = o + .030 * ss(.12, .36, down) ** 2; snow = np.maximum(ledge * (1 - ice), ss(.32, .38, down) * .8) ; O.append(o); Z.append(z); C.append(np.c_[snow, ice, np.clip(.5 + 38 * (o - (.030 * ss(.12, .36, down) ** 2)), 0, 1), np.full(k, 1 - v)])
    O, Z, C = np.array(O), np.array(Z), np.array(C); X = np.concatenate([P[None] + N[None] * O[..., None], Z[..., None]], -1); V, F = grid(X[::-1], wrap_v=True); return V, F[0], C[::-1].reshape(-1, 4)
