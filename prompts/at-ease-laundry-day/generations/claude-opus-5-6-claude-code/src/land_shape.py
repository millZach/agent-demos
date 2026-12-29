"""The shape of the valley, numpy only: height(x, y) for everybody, plus masks and lines for land.py.

    from land_shape import height
    z = height(x, y)            # arrays or numbers, metres; exactly 0 in |x| < 55, -40 < y < 45

Far mountains come from a stream-power erosion run (land_erode.py) stored in land_far.npz.
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAR = None
HALF, GRID = 9000., 2048

# the sun, for everybody: it stands towards (-X, -Y), low on the left behind the wide camera
SUN_AZ, SUN_EL = map(float, os.environ.get('LAND_SUN', '166,17').split(','))                      # degrees from +X towards +Y; degrees above the horizon
SUN = np.array([np.cos(np.radians(SUN_EL)) * np.cos(np.radians(SUN_AZ)), np.cos(np.radians(SUN_EL)) * np.sin(np.radians(SUN_AZ)), np.sin(np.radians(SUN_EL))])


# ---- noise -----------------------------------------------------------------------------------
def _h(i, j, s):
    n = (i.astype(np.uint32) * np.uint32(374761393) + j.astype(np.uint32) * np.uint32(668265263) + np.uint32(s * 974711 + 11)) & np.uint32(0xffffffff)
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    return n ^ (n >> np.uint32(16))


def noise(x, y, s=0):
    """Gradient noise, about -1..1."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = (x - i).astype('f4'), (y - j).astype('f4')
    a, b = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10)

    def g(di, dj):
        t = _h(i + di, j + dj, s).astype('f4') * np.float32(2 * np.pi / 2 ** 32)
        return np.cos(t) * (u - di) + np.sin(t) * (v - dj)
    p, q = g(0, 0), g(0, 1)
    p = p + a * (g(1, 0) - p)
    q = q + a * (g(1, 1) - q)
    return (p + b * (q - p)) * 1.5


def fbm(x, y, s=0, o=5, gain=.5, ridged=False):
    r, a, t = 0., 1., 0.
    for k in range(o):
        n = noise(x * 2 ** k + 17.3 * k, y * 2 ** k - 9.1 * k, s + k)
        r = r + a * ((1 - 2 * np.abs(n)) if ridged else n)
        t += a
        a *= gain
    return r / t


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


# ---- the two valleys ----------------------------------------------------------------------------
# x, y, floor height, half width of the flat floor
RIVER = np.array([[9000, -900, 620, 40], [5200, -700, 330, 40], [2600, -330, 120, 40], [1300, -210, 30, 40], [500, -84, -30, 40], [120, -58, -45, 40], [0, -60, -48, 40],
                  [-120, -62, -51, 40], [-420, -20, -62, 60], [-1000, 90, -92, 150], [-2200, 60, -140, 320], [-4200, -350, -215, 450], [-9000, -900, -360, 600]], float)
SIDE = np.array([[-1000, 90, -92, 110], [-700, 270, -52, 60], [-430, 420, -26, 55], [-250, 640, -4, 60], [-60, 840, 12, 70], [150, 1130, 28, 75], [170, 1500, 46, 60], [30, 1900, 66, 60], [90, 2500, 98, 55], [300, 3200, 140, 50], [220, 4100, 195, 45], [-100, 5200, 270, 40], [-300, 6800, 390, 40], [-200, 9000, 540, 40]], float)


def along(x, y, L):
    """Distance to a polyline, floor height and half width there."""
    best, z, w = np.full(np.shape(x), 1e9), np.zeros(np.shape(x)), np.zeros(np.shape(x))
    for a, b in zip(L[:-1], L[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(x - a[0] - t * dx, y - a[1] - t * dy)
        m = d < best
        best = np.where(m, d, best)
        z = np.where(m, a[2] + t * (b[2] - a[2]), z)
        w = np.where(m, a[3] + t * (b[3] - a[3]), w)
    return best, z, w


def far(x, y, what='z'):
    """Eroded terrain, bilinear from the stored grid."""
    global FAR
    if FAR is None:
        q = np.load(os.path.join(HERE, 'land_far.npz'))
        FAR = {k: q[k].astype('f4') for k in q.files}
    G = FAR[what]
    n = G.shape[0]
    u = np.clip((np.asarray(x) + HALF) / (2 * HALF) * (n - 1), 0, n - 1.001)
    v = np.clip((np.asarray(y) + HALF) / (2 * HALF) * (n - 1), 0, n - 1.001)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (G[i, j] * (1 - a) + G[i + 1, j] * a) * (1 - b) + (G[i, j + 1] * (1 - a) + G[i + 1, j + 1] * a) * b


def village(x, y):
    """Distance outside the flat village ground (0 inside), corners rounded."""
    qx, qy = np.abs(x) - 48, np.abs(y - 2.5) - 35.5
    return np.maximum(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 12., 0)


def base(x, y):
    """Near land without terraces: the smooth hills round the village."""
    d = village(x, y)
    a = np.degrees(np.arctan2(y - 5, x)) % 360                      # 0 = +X, 90 = +Y, 180 = -X
    ks = np.array([0, 25, 50, 68, 84, 98, 114, 135, 160, 185, 215, 250, 290, 330, 360], float)
    sl = np.array([.24, .26, .22, .12, .060, .050, .060, .09, .15, .12, .09, .16, .24, .25, .24])       # slope near
    top = np.array([170, 185, 120, 34, 13, 11, 11, 15, 34, 30, 28, 120, 200, 200, 175], float)          # where it levels
    s, t = np.interp(a, ks, sl), np.interp(a, ks, top)
    h = t * (1 - np.exp(-s * np.maximum(d - 4, 0) / t))
    h = h * step(d, 0, 26)
    u = fbm(x / 170, y / 170, 5, 3)
    h = h + u * .20 * h + fbm(x / 47, y / 47, 9, 3) * np.minimum(h * .10, 1.6)
    return np.maximum(h, 0)


def gorge(x, y):
    """Height of the gorge walls and river bed, high outside."""
    yc = np.interp(x, RIVER[::-1, 0], RIVER[::-1, 1]) + 3.5 * np.sin(x / 31.) + 7 * np.sin(x / 83. + 1) - 7 * np.sin(1)
    zr = np.interp(x, RIVER[::-1, 0], RIVER[::-1, 2])
    s = np.where(y > yc, 1., -1.)
    crag = fbm(x / 21, y / 21, 31, 4, .55, True)
    d = np.abs(y - yc) + 2.6 * crag * step(np.abs(y - yc), 4, 10) + 1.1 * fbm(x / 6, y / 6, 37, 3)
    P = np.array([[0, 0], [4.2, .2], [5.6, 3], [7.0, 14], [9.2, 17], [10.4, 29], [12.6, 33], [13.8, 41], [16.5, 46.5], [21, 49.2], [28, 52], [60, 62], [200, 160]], float)
    z = np.interp(d, P[:, 0], P[:, 1])
    led = 4.3                                                         # beds of rock: every bed has its own broken edge
    dip = .9 * noise(x / 40, y / 40, 41) + .05 * x / led
    wall = (z > .5) & (z < 50) & (np.abs(y - yc) < 34)
    if wall.any():
        X, Y, D, Q, z1 = x[wall], y[wall], d[wall], dip[wall], z[wall]
        for sd in (0, 1):
            k = np.floor(z1 / led + Q)
            e = 1.9 * noise(X / 7.5 + k * 13.7, Y / 7.5 - k * 5.1, 43) + 1.0 * noise(X / 2.6 - k * 3.3, Y / 2.6 + k * 8.9, 45) + 1.5 * (k % 3 - 1) * .5
            z1 = np.interp(D + e, P[:, 0], P[:, 1])
        f = z1 / led + Q
        k = np.floor(f)
        z = np.array(z)
        z[wall] = z1 + led * .80 * (step(f - k, .06, .62) - (f - k))
    return zr + z, yc, zr, d, s


DH = 1.5                                                             # terrace step


def terrace_mask(x, y):
    """Patches of terraces near the village, smooth hill fields further out."""
    d = village(x, y)
    r = np.hypot(x, y)
    a = np.degrees(np.arctan2(y, x)) % 360
    m = step(fbm(x / 95 + 3, y / 95, 51, 3) + .30 * (1 - step(r, 90, 230)), -.02, .10) * step(d, 8, 18) * (1 - step(r, 230, 330) * np.where((a < 60) | (a > 300), .0, 1.)) * (1 - step(r, 330, 460))
    return m * np.where(y < -36, 0., 1.)


def terraced(x, y, B=None):
    """Height with terraces, and how close a point is to a wall (0..1 riser)."""
    B = base(x, y) if B is None else B
    f = B / DH
    k = np.floor(f)
    f = f - k
    e = 2.
    g = np.hypot(base(x + e, y) - base(x - e, y), base(x, y + e) - base(x, y - e)) / (2 * e)
    w = np.clip(.45 * g / DH, .004, .35)                              # the wall takes 0.45 m of ground
    z = DH * (k + .14 * f + .86 * step(f, 1 - w, 1))
    return z, k, f, g


def height(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    B = base(x, y)
    m = terrace_mask(x, y)
    r = np.hypot(x, y)
    z = B
    if (m > 0).any():
        z = B + (terraced(x, y, B)[0] - B) * m
    a = np.degrees(np.arctan2(y, x)) % 360                           # behind the village the shelf ends early and the valley opens
    k = step(a, 58, 78) * (1 - step(a, 140, 160))
    t = step(r + 40 * noise(x / 90, y / 90, 61), 420 - 210 * k, 900 - 400 * k)
    if (t > 0).any():
        F = far(x, y)
        z = z * (1 - t) + F * t
    near = np.abs(x) < 1500
    if near.any():
        g = gorge(x, y)[0]
        q = smin(z, g, 2.5)
        z = np.where(near, q + (z - q) * step(np.abs(x), 900, 1500), z)
    z = np.where((np.abs(x) < 55) & (y > -40) & (y < 45), 0., z)
    return z if z.shape else float(z)


# ---- what grows where ---------------------------------------------------------------------------
PATHS = [np.array([[-7, 40], [-9, 62], [-22, 96], [-14, 140], [8, 200], [16, 300], [6, 460], [-14, 700], [14, 1000], [50, 1600], [66, 2500]], float),
         np.array([[-50, 4], [-72, 9], [-96, 30], [-112, 66], [-136, 98], [-190, 128], [-250, 150]], float),
         np.array([[50, 14], [70, 22], [86, 46], [82, 82], [110, 118], [160, 150], [200, 210]], float),
         np.array([[-52, -34], [-84, -36], [-120, -34], [-180, -10], [-300, 26], [-520, 60], [-900, 170]], float)]


def srgb(r, g, b):
    c = np.array([r, g, b]) / 255.
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


#          meadow            mown              barley            vegetables       pasture          fallow            long hay
FIELDS = np.array([srgb(86, 104, 56), srgb(124, 132, 80), srgb(140, 136, 96), srgb(68, 86, 50), srgb(94, 106, 62), srgb(112, 106, 80), srgb(108, 116, 66)])
SHARE = np.cumsum([.30, .16, .09, .09, .23, .03, .10])


def parcels(x, y, B=None):
    """Field number, kind (row in FIELDS) and distance in metres to the next field at the side."""
    B = base(x, y) if B is None else B
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    p = B / DH / 4 + .45 * noise(x / 60, y / 60, 201)
    k = np.floor(p).astype(int)
    W = 40.
    q = a * 150 / W + (_h(k, k * 0 + 7, 203) % 1000) / 1000. + .10 * noise(x / 40, y / 40, 205)
    j = np.floor(q).astype(int)
    side = np.minimum(q - j, 1 - q + j) * W * np.maximum(r, 40) / 150
    g = np.hypot(base(x + 2, y) - base(x - 2, y), base(x, y + 2) - base(x, y - 2)) / 4
    side = np.minimum(side, np.minimum(p - k, 1 - p + k) * 4 * DH / np.maximum(g, .04))
    u, v = (x * .96 + y * .28) / 95 + .18 * noise(x / 160, y / 160, 207), (-x * .28 + y * .96) / 62 + .18 * noise(x / 160, y / 160, 209)
    ku = np.floor(u).astype(int)
    v = v + (_h(ku, ku * 0 + 3, 211) % 1000) / 1000.
    kv = np.floor(v).astype(int)
    far_ = r > 380
    n = np.where(far_, _h(ku, kv, 213), _h(k, j, 215)).astype(np.uint32)
    side = np.where(far_, np.minimum(np.minimum(u - ku, 1 - u + ku) * 95, np.minimum(v - kv, 1 - v + kv) * 62), side)
    f = (n % np.uint32(9973)) / 9973.
    k = np.searchsorted(SHARE, f * .9999)
    return n, np.where((k == 5) & (r < 460), 4, k), side                              # no bare earth in the near picture


def to_path(x, y):
    d = np.full(np.shape(x), 1e9)
    wx, wy = x + 2.5 * noise(x / 24, y / 24, 221), y + 2.5 * noise(x / 24, y / 24, 223)
    for L in PATHS:
        d = np.minimum(d, along(wx, wy, np.column_stack([L, np.zeros((len(L), 2))]))[0])
    return d


def opened(x, y):
    """1 in the part of the near valley the two wide cameras look into: meadows, hedges and single trees, no woods."""
    a, b = np.degrees(np.arctan2(y + 58, x + 6)), np.degrees(np.arctan2(y + 48, x - 16))
    w = 7. * noise(x / 60, y / 60, 251)
    m = np.maximum(step(a + w, 50, 55) * (1 - step(a + w, 104, 109)), step(b + w, 78, 83) * (1 - step(b + w, 134, 139)))
    return m * (1 - step(np.hypot(x, y) + 160 * fbm(x / 150, y / 150, 253, 3), 520, 600))


def cover(x, y, z, slope):
    """Dictionary of layers, each 0..1 (or colour), for ground colour and for planting."""
    r = np.hypot(x, y)
    d = village(x, y)
    B = base(x, y)
    n, kind, side = parcels(x, y, B)
    e = far(x, y, 'e')
    floor = z - np.minimum(far(x, y), 1e9)
    d2, z2, w2 = along(x, y, SIDE)
    d1, z1, w1 = along(x, y, RIVER)
    over = z - np.where(z1 + .1 * d1 < z2 + .1 * d2, z1, z2)                         # height over the valley floor
    g = np.where(np.abs(x) < 1500, gorge(x, y)[3], 999.)                             # distance to the river line
    rock = step(slope + .16 * fbm(x / 35, y / 35, 231, 3), .78, 1.05)
    rock = np.maximum(rock, step(over + 260 * fbm(x / 420, y / 420, 233, 4), 900, 1350) * step(slope, .42, .75))
    rock = np.maximum(rock, np.where((g < 17.5) & (z < -1.5), 1., 0.))
    wood = 1.15 * fbm(x / 400, y / 400, 235, 4) + .20 * step(over, 50, 280) + .36 * step(slope, .30, .52) - .9 * step(over + 160 * fbm(x / 300, y / 300, 237, 3), 700, 1000)
    wood = step(wood, .14, .20)
    copse = step(fbm(x / 85, y / 85, 238, 3), .20, .27) * step(d, 40, 70) * np.where(np.abs(np.degrees(np.arctan2(y + 48, x - 16)) - 107) < 13, 0., 1.)
    wood = np.where(r < 380, copse, wood * step(r, 330, 460) + copse * (1 - step(r, 330, 460)))
    south = np.where((y < -78) & (np.abs(x) < 1500), step(-y, 84, 100) * step(fbm(x / 60, y / 60, 239, 3) + step(-y, 90, 190), .1, .3), 0.)
    wood = np.maximum(wood, south) * (1 - step(rock, .3, .7)) * (1 - opened(x, y))
    path = 1 - step(to_path(x, y), 1.1, 1.9)
    path = path * np.where(d > 0, 1., 0.)
    farm = (1 - step(slope, .32, .50)) * (1 - step(over + 90 * fbm(x / 500, y / 500, 239, 3), 260, 340)) * (1 - wood)       # worked fields, else rough grass
    farm = np.where(r < 380, np.maximum(farm, 1 - wood), farm) * np.where(y < -40, 0, 1)
    return dict(n=n, kind=kind, side=side, rock=rock, wood=wood, path=path, farm=farm, over=over, d=d, r=r, g=g, B=B)


def tint(x, y, c):
    """Ground colour, linear RGB."""
    j = ((c['n'] >> np.uint32(9)) % np.uint32(1000)) / 1000.
    F = FIELDS[c['kind']] * (.82 + .36 * j)[..., None]
    F = F * (1 + .05 * np.stack([j * 7 % 1 - .5, 0 * j, j * 13 % 1 - .5], -1))
    rough = srgb(98, 102, 62) * (1 + .22 * fbm(x / 70, y / 70, 241, 4))[..., None]
    rough = rough + (srgb(118, 108, 78) - rough) * (step(fbm(x / 130, y / 130, 243, 4), .0, .5) * .7)[..., None]
    T = rough + (F - rough) * c['farm'][..., None]
    turf = srgb(98, 106, 60) * (1 + .15 * fbm(x / 9, y / 9, 245, 3))[..., None]
    T = np.where((c['d'] < 6)[..., None], turf, T)
    T = T + (srgb(52, 54, 36) - T) * (c['wood'] * .85)[..., None]
    T = T + (srgb(140, 128, 106) - T) * c['path'][..., None]
    return np.clip(T, .004, .8)
