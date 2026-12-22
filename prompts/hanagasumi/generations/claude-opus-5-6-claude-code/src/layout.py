"""The one map of the island. Everything asks this file where things are. Metres, +X east, +Y north, +Z up. Pure numpy, no Blender.
The city is an amphitheatre: curved terraces wrap round the castle hill (centre C) and step down to the lake."""
import math
import numpy as np
C = np.array([30.0, 135.0])           # castle centre; the terraces are rings round it
WATER = 8.0                           # lake level
AX, AY = 300.0, 225.0                 # half size of the island east-west and north-south
SUN_AZ, SUN_EL = 248.0, 12.0          # compass bearing TO the sun (270 = west) and height above the horizon, degrees
R0, RW, RN, Z0, DZ = 68.0, 17.0, 7, 52.0, 6.0      # first terrace radius, terrace width, count, top level, drop per terrace
MOAT_IN, MOAT_OUT, MOAT_Z = 51.0, 59.0, 51.2       # castle moat (squarish radius) and its water level
TEMPLE = np.array([-185.0, 75.0]); TEMPLE_Z, TEMPLE_R = 62.0, 36.0
LAKE = np.array([-15.0, -95.0]); LAKE_R = np.array([115.0, 52.0])
SHRINE_ISLET = np.array([-96.0, -90.0]); SHRINE_R = 10.0
WATER_TORII = (66.0, -74.0, 10.0)     # x, y, yaw in degrees: the great gate standing in the lake, on the axis of the grand stair
HERO_TREE = np.array([158.0, -176.0]) # huge old weeping cherry on the southern point
GRAND_STAIR = -80.0                   # polar angle (degrees, from C) of the wide stair from lake to castle
STAIRS = [(-176, 3.5), (-152, 3.5), (-131, 3.5), (GRAND_STAIR, 9.0), (-60, 3.5), (-40, 3.5), (-19, 3.5), (4, 3.5)]   # angle, width
OUTFALLS = [np.array([(-70, -125), (-84, -160), (-92, -190), (-100, -260)], float), np.array([(28, -135), (24, -165), (20, -200), (18, -270)], float)]
OUT_W = [11.0, 6.0]
TORII_PATH = np.array([(-126, -64), (-148, -42), (-168, -8), (-180, 34)], float)     # stair with the tunnel of red gates, lake to temple
RICE = np.array([218.0, -22.0])       # middle of the rice terraces
VILLAGE = (62, -165, 190, -58)        # fishing village box: x0, y0, x1, y1
# docks: x, y of the shore end, compass direction they run (radians, polar), length
DOCKS = [(85.2, -73.0, math.radians(200), 20), (113.0, -92.0, math.radians(180), 26), (101.7, -114.6, math.radians(165), 22), (76.9, -133.8, math.radians(140), 16), (-113.9, -67.9, math.radians(-25), 14)]
# floating side islands: x, y, top z, half size x, half size y, depth, what stands on it
ISLETS = [(-372, -28, 26, 46, 36, 80, 'pagoda3'), (352, 92, 48, 38, 30, 70, 'shrine'), (262, -262, -26, 20, 16, 38, 'pine_torii'),
          (-250, -238, -48, 24, 20, 46, 'cherry'), (-190, 330, 70, 40, 34, 90, 'pines'), (420, -90, -30, 15, 12, 30, 'cherry')]
LONG_BRIDGE = ((-283, -10, 22), (-329, -24, 27))     # red bridge from the main island to the three-storey pagoda island

# ---------------------------------------------------------------- noise and small helpers
def ss(a, b, x): y = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def _h(i, j, s): n = np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return n - np.floor(n)
def noise(x, y, s=0):
    """Smooth value noise, -1..1, one cell per unit."""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u, v = u * u * u * (u * (6 * u - 15) + 10), v * v * v * (v * (6 * v - 15) + 10)
    return 2 * ((_h(i, j, s) * (1 - u) + _h(i + 1, j, s) * u) * (1 - v) + (_h(i, j + 1, s) * (1 - u) + _h(i + 1, j + 1, s) * u) * v) - 1
def fbm(x, y, s=0, octaves=5, gain=.5):
    a, t, f = 1.0, 0.0, 1.0
    for o in range(octaves): t = t + a * noise(np.asarray(x) * f + 17.3 * o, np.asarray(y) * f - 9.1 * o, s + o); a *= gain; f *= 2.03
    return t
def ridged(x, y, s=0, octaves=5):
    a, t, f = 1.0, 0.0, 1.0
    for o in range(octaves): t = t + a * (1 - 2 * np.abs(noise(np.asarray(x) * f, np.asarray(y) * f, s + o))); a *= .5; f *= 2.1
    return t
def seg_dist(x, y, P):
    """Distance to a polyline, and how far along it (0..1)."""
    x, y = np.asarray(x, float), np.asarray(y, float); best = np.full(x.shape, 1e9); at = np.zeros(x.shape); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(len(P) - 1):
        d = P[i + 1] - P[i]; k = np.clip(((x - P[i][0]) * d[0] + (y - P[i][1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(x - P[i][0] - k * d[0], y - P[i][1] - k * d[1])
        m = q < best; best = np.where(m, q, best); at = np.where(m, (L[i] + k * (L[i + 1] - L[i])) / L[-1], at)
    return best, at
def polar(x, y): dx, dy = np.asarray(x, float) - C[0], np.asarray(y, float) - C[1]; return np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
def from_polar(r, a): a = np.radians(a); return C[0] + r * np.cos(a), C[1] + r * np.sin(a)
def adiff(a, b): return (np.asarray(a) - b + 180) % 360 - 180
def sq(x, y): return ((np.abs(np.asarray(x) - C[0]) ** 6 + np.abs(np.asarray(y) - C[1]) ** 6) ** (1 / 6))      # squarish radius of the castle hill

# ---------------------------------------------------------------- where things are
def edge(x, y):
    """Metres inside the rim (negative = off the island), roughly."""
    x, y = np.asarray(x, float), np.asarray(y, float); th = np.arctan2(y / AY, x / AX); rho = np.hypot(x / AX, y / AY); bump = lambda a, w, h: h * np.exp(-(((th - math.radians(a) + np.pi) % (2 * np.pi) - np.pi) / w) ** 2)
    r = 1 + .055 * np.sin(3 * th + 1) + .04 * np.sin(5 * th + 2.2) + .025 * np.sin(11 * th + .7) + .012 * np.sin(23 * th) + bump(-56, .15, .17) + bump(92, .5, .10) + bump(158, .25, .08) + bump(-118, .12, -.07)
    return (r - rho) * 250 + 5 * fbm(x / 22, y / 22, 3, 4)
def lake(x, y):
    """Metres outside the lake shore (negative = in the water), roughly."""
    x, y = np.asarray(x, float), np.asarray(y, float); q = np.hypot((x - LAKE[0]) / LAKE_R[0], (y - LAKE[1]) / LAKE_R[1]); d = (q - 1) * 66 + 5 * fbm(x / 34, y / 34, 8, 3)
    return np.maximum(d, SHRINE_R - np.hypot(x - SHRINE_ISLET[0], y - SHRINE_ISLET[1]))
def river_angle(r): return -112 + 4.5 * np.sin((np.asarray(r) - 66) / 30)
def river_width(r): return 5.5 + 3.0 * ss(68, 187, r)
def river(x, y):
    """Distance to the middle of the cascading canal (big number where there is none)."""
    r, a = polar(x, y); d = r * np.abs(np.radians(adiff(a, river_angle(r)))); return np.where((r > 54) & (r < 215), d, 1e3)
def in_town(a): """1 on the southern side where the terraces are, 0 on the wild north side."""; return ss(118, 100, np.abs(adiff(a, -90)))
def level(r):
    """Ground level of the terraces by distance from the castle, with a steep wall between them."""
    r = np.asarray(r, float); k = np.clip(np.floor((r - R0) / RW), 0, RN - 1); inner = r - R0 - k * RW; z = Z0 - DZ * k
    drop = np.where(k < RN - 1, DZ, 3.0); return z - drop * ss(RW - .9, RW, inner)
def terrace(x, y):
    """Which terrace (0 = top .. RN-1, -1 = none) and metres out from its inner wall."""
    r, a = polar(x, y); k = np.floor((r - R0) / RW).astype(int); ok = (k >= 0) & (k < RN) & (in_town(a) > .6); return np.where(ok, k, -1), r - R0 - k * RW
def outfall(x, y):
    d = [seg_dist(x, y, P)[0] - w / 2 for P, w in zip(OUTFALLS, OUT_W)]; return np.minimum(*d)      # metres from the bank (negative = in the channel)
def height(x, y):
    """Ground level everywhere on the main island, including lake bed and canal bed."""
    x, y = np.asarray(x, float), np.asarray(y, float); r, a = polar(x, y); w = in_town(a); e = edge(x, y)
    base = 13 + 1.6 * fbm(x / 60, y / 60, 1, 4) + .25 * fbm(x / 6, y / 6, 2, 3)
    town = np.where(r < R0 + RW * RN - .2, level(r), base); town = town * (1 - ss(187, 196, r)) + base * ss(187, 196, r)
    wild = 13 + 42 * ss(150, 55, r) + 5 * fbm(x / 28, y / 28, 5, 5) + 1.0 * fbm(x / 5, y / 5, 6, 3)
    for cx, cy, h, s in ((-42, 206, 92, 26), (112, 200, 76, 24), (38, 226, 60, 22), (-96, 178, 44, 22)):     # crags behind the castle
        d = np.hypot(x - cx, y - cy) / s; wild = wild + h * np.exp(-d ** 2.2) * (1 + .22 * ridged(x / 16, y / 16, 21, 4))
    z = town * w + wild * (1 - w)
    q = sq(x, y); cas = np.where(q < 24, 92.0, np.where(q < 37, 78.0, 65.0)); cas = 92 - 14 * ss(24, 26.5, q) - 13 * ss(37, 39.5, q) - 17 * ss(50, MOAT_IN, q); z = np.where(q < MOAT_OUT, cas, np.where(q < R0 - 4, 53.0, z)); z = np.where((q >= MOAT_OUT) & (r < R0) , 52.0, z)
    dt = np.hypot(x - TEMPLE[0], y - TEMPLE[1]) + 3 * fbm(x / 20, y / 20, 9, 3); z = np.maximum(z, base + (TEMPLE_Z - 13) * ss(96, TEMPLE_R, dt)); z = np.where(dt < TEMPLE_R, TEMPLE_Z, z)
    dr = np.hypot((x - RICE[0]) / 58, (y - RICE[1]) / 78) + .08 * fbm(x / 30, y / 30, 12, 3); rz = 13 + 24 * np.clip(1 - np.abs(x - 268) / 90, 0, 1) + 3 * fbm(x / 45, y / 45, 13, 2); st = 1.6; rq = np.floor(rz / st) * st + st * ss(.86, 1, rz / st - np.floor(rz / st)); z = np.where(dr < 1, np.maximum(rq, 12), z)
    d, t = seg_dist(x, y, TORII_PATH); pz = 11.5 + (TEMPLE_Z - 11.5) * ss(.12, .98, t); z = z + (pz - z) * ss(5, 2.2, d)
    dv = np.hypot(x - HERO_TREE[0], y - HERO_TREE[1]); z = z + (18 - z) * ss(46, 12, dv)
    l = lake(x, y); z = z + (np.minimum(z, 9.6) - z) * ss(16, 5, l); z = np.where(l < 5, WATER + 1.5 * np.clip(l / 5, -1, 1) * 1.05 - 4.5 * ss(0, -22, l), z); s = np.hypot(x - SHRINE_ISLET[0], y - SHRINE_ISLET[1]); z = np.where(s < SHRINE_R, 9.8, z)
    rv = river(x, y); hw = river_width(r) / 2; bed = np.where(r < R0, 48.0, level(r) - 1.9); z = np.where((rv < hw) & (l > 0) & (w > .5) & (r > MOAT_OUT - 6), np.minimum(z, bed), z)
    o = outfall(x, y); z = z + (np.minimum(z, WATER - 1.4) - z) * ss(1.6, 0, o)
    return z - 7 * ss(7, -1, e) + 1.5 * ss(16, 6, e) * ss(3, 7, e)
def water_z(x, y):
    """Water surface level, NaN where it is dry."""
    x, y = np.asarray(x, float), np.asarray(y, float); r, a = polar(x, y); q = sq(x, y); out = np.full(x.shape, np.nan)
    rv = (river(x, y) < river_width(r) / 2) & (r > R0 - 7); out = np.where(rv, np.where(r < R0, MOAT_Z, level(r) - .8), out); out = np.where((q > MOAT_IN - 1) & (q < MOAT_OUT), MOAT_Z, out)
    out = np.where((outfall(x, y) < .8) & (edge(x, y) > -2), WATER - .15, out); return np.where(lake(x, y) < .6, WATER, out)
def underside(x, y):
    """Bottom of the hanging rock."""
    x, y = np.asarray(x, float), np.asarray(y, float); e = np.clip(edge(x, y), 0, None); d = 235 * (e / 235) ** .62; return 6 - d * (1 + .22 * ridged(x / 48, y / 48, 31, 5)) - 9 * ss(0, 14, e) * ridged(x / 11, y / 11, 37, 4)
def free(x, y, pad=2.0):
    """True on dry open ground: not water, street, stair, building plot, landmark or rim."""
    x, y = np.asarray(x, float), np.asarray(y, float); r, a = polar(x, y); k, t = terrace(x, y); ok = (edge(x, y) > 8 + pad) & (lake(x, y) > 1.5 + pad) & (river(x, y) > river_width(r) / 2 + .8 + pad * .4) & (outfall(x, y) > pad) & (sq(x, y) > R0 - 6) & (k < 0)
    ok &= (np.hypot(x - TEMPLE[0], y - TEMPLE[1]) > TEMPLE_R + 3) & (seg_dist(x, y, TORII_PATH)[0] > 3 + pad) & (np.hypot((x - RICE[0]) / 58, (y - RICE[1]) / 78) > 1.06); H = houses(); d = np.full(x.shape, 1e9)
    for hx, hy, hw in zip(H['x'], H['y'], H['w']): d = np.minimum(d, np.hypot(x - hx, y - hy) - hw * .62)
    return ok & (d > pad)

# ---------------------------------------------------------------- lists of places
_H = None
def houses():
    """All ordinary building plots. x, y, z, yaw (radians, the way the front faces), w (frontage), d (depth), kind: 0 town house, 1 shop on a main street, 2 thatched village house, 3 farmhouse, seed."""
    global _H
    if _H is not None: return _H
    rg = np.random.default_rng(7); L = []
    for k in range(RN):
        r = R0 + RW * k + 5.4; a = -206.0
        while a < 26:
            w = rg.uniform(6.2, 11.5); da = math.degrees((w / 2 + .25) / (r - 2)); a += da; x, y = from_polar(r, a); gap = min(abs(adiff(a, s)) * math.pi / 180 * r - sw / 2 for s, sw in STAIRS)
            ok = in_town(a) > .97 and gap > w / 2 + .5 and river(x, y) > river_width(r) / 2 + w / 2 + 3.2 and edge(x, y) > 14 and lake(x, y) > 9 and np.hypot(x - TEMPLE[0], y - TEMPLE[1]) > 62
            if ok: L.append((x, y, Z0 - DZ * k, math.radians(a), w, rg.uniform(8.0, 9.4), int(gap < w / 2 + 14 or rg.random() < .25), rg.integers(1 << 30)))
            a += da if ok else -da + math.degrees(1.2 / r)
    P = []
    for row, off in enumerate((15.0, 34.0, 53.0, 72.0, 91.0)):      # the lower town: rows facing the lake on the west and south-west side
        a = 158.0
        while a < 262:
            d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); u = 1 + (off + 4) / 66; x, y = LAKE + d * LAKE_R * u; w = rg.uniform(6.2, 11.0); sp = np.hypot(d[1] * LAKE_R[0] * u, d[0] * LAKE_R[1] * u); g = d / LAKE_R; g = g / np.hypot(*g)
            ok = edge(x, y) > 20 and lake(x, y) > 9 and outfall(x, y) > w / 2 + 4 and seg_dist(x, y, TORII_PATH)[0] > w / 2 + 7 and polar(x, y)[0] > 206 and abs((a - 158) % 26 - 13) > 1.5 and all(math.hypot(x - p[0], y - p[1]) > (w + p[4]) * .5 + .3 for p in P[-60:])
            if ok: P.append((x, y, 0.0, math.atan2(-g[1], -g[0]), w, rg.uniform(7.5, 9), int(row == 0 or rg.random() < .2), rg.integers(1 << 30)))
            a += math.degrees((w + .6 if ok else 1.5) / sp)
    for _ in range(9000):      # the fishing village and the south and west shores
        x, y = rg.uniform(-150, 205), rg.uniform(-200, -40); l = float(lake(x, y)); w = rg.uniform(7, 11); r, a = polar(x, y); v = VILLAGE[0] < x < VILLAGE[2] and VILLAGE[1] < y < VILLAGE[3]
        if not (7 < l < (62 if v else 24)) or np.hypot(x - SHRINE_ISLET[0], y - SHRINE_ISLET[1]) < 20 or edge(x, y) < 22 or r < 201 or outfall(x, y) < 9 or seg_dist(x, y, TORII_PATH)[0] < 11 or np.hypot(x - HERO_TREE[0], y - HERO_TREE[1]) < 34 or np.hypot((x - RICE[0]) / 58, (y - RICE[1]) / 78) < 1.15: continue
        if any(math.hypot(x - p[0], y - p[1]) < (w + p[4]) * .62 + 2.6 for p in P) or (not v and rg.random() < .6): continue
        g = np.array([lake(x + 1, y) - lake(x - 1, y), lake(x, y + 1) - lake(x, y - 1)]).ravel(); P.append((x, y, 0.0, math.atan2(-g[1], -g[0]) + rg.normal(0, .18), w, rg.uniform(6.5, 8.5), 2, rg.integers(1 << 30)))
    for x, y in ((172, 22), (182, 52), (160, -36), (238, 72), (168, -62)): P.append((x, y, 0.0, math.radians(200), 10, 8, 3, rg.integers(1 << 30)))
    A = np.array(L + P, float); n = len(L); A[n:, 2] = height(A[n:, 0], A[n:, 1]); _H = dict(zip(('x', 'y', 'z', 'yaw', 'w', 'd'), A.T[:6])); _H['kind'] = A[:, 6].astype(int); _H['seed'] = A[:, 7].astype('i8'); return _H
_T = None
def trees():
    """Tree spots. x, y, z, kind (0 cherry, 1 pine, 2 maple, 3 bamboo clump, 4 round shrub), s (size, 1 = normal), yaw. The hero tree is not in the list."""
    global _T
    if _T is not None: return _T
    rg = np.random.default_rng(11); L = []
    def add(x, y, kind, s, rad=0): 
        if rad and any(math.hypot(x - q[0], y - q[1]) < rad for q in L): return
        L.append((x, y, 0.0, kind, s, rg.uniform(0, 6.28)))
    for k in range(RN):                                   # both banks of the canal, on every terrace
        for t in (4.0, 11.0):
            r = R0 + RW * k + t; a0 = float(river_angle(r))
            for sd in (-1, 1): x, y = from_polar(r, a0 + sd * math.degrees((river_width(r) / 2 + 2.3) / r)); add(x, y, 0, rg.uniform(.75, 1.0))
        for s, sw in STAIRS:                              # beside the stairs
            r = R0 + RW * k + 13.2; x, y = from_polar(r, s + math.degrees((sw / 2 + 1.9) / r) * rg.choice([-1, 1]))
            if lake(x, y) > 5 and edge(x, y) > 12 and rg.random() < .7: add(x, y, 0, rg.uniform(.55, .8))
    for a in np.arange(0, 360, 4.2):                      # round the lake shore
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); p = LAKE + d * LAKE_R
        for _ in range(60):
            if lake(*p) > rg.uniform(3.5, 6): break
            p = p + d
        if free(*p, pad=.6) and not any(math.hypot(p[0] - q[0], p[1] - q[1]) < 5 for q in DOCKS): add(*p, 0 if rg.random() < .8 else 1, rg.uniform(.8, 1.2), 6.5)
    for a in np.arange(0, 360, 20): x, y = TEMPLE + 31 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); add(x, y, 0 if rg.random() < .7 else 1, rg.uniform(.9, 1.2)) if seg_dist(x, y, TORII_PATH)[0] > 7 else None
    for t in np.linspace(.06, .92, 12):                   # beside the tunnel of gates
        i = min(int(t * 3), 2); u = t * 3 - i; p = TORII_PATH[i] * (1 - u) + TORII_PATH[i + 1] * u; d = TORII_PATH[i + 1] - TORII_PATH[i]; n = np.array([-d[1], d[0]]) / np.hypot(*d)
        for sd in (-1, 1): add(*(p + n * sd * rg.uniform(6, 8.5)), rg.choice([0, 0, 1, 2]), rg.uniform(.8, 1.15))
    for a in np.arange(0, 360, 15):                       # castle baileys
        for q0 in (31, 44): d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); p = C + d * q0 / (abs(d[0]) ** 6 + abs(d[1]) ** 6) ** (1 / 6); add(*p, 0 if rg.random() < .75 else 1, rg.uniform(.7, 1.0)) if abs(adiff(a, -90)) > 12 else None
    X, Y = rg.uniform(-310, 330, 9000), rg.uniform(-240, 260, 9000); ok = free(X, Y, 3.0); X, Y = X[ok], Y[ok]; ST = np.abs(height(X + 1, Y) - height(X - 1, Y)) + np.abs(height(X, Y + 1) - height(X, Y - 1)); NO = (in_town(polar(X, Y)[1]) < .5) & (polar(X, Y)[0] < 170)
    for x, y, steep, north in zip(X, Y, ST, NO):          # everywhere else
        if steep > 5 or len(L) > 1500 or math.hypot(x - HERO_TREE[0], y - HERO_TREE[1]) < 26: continue
        if north: kind = rg.choice([1, 1, 1, 0, 2]); 
        elif x < -205 and y > 20: kind = rg.choice([3, 3, 3, 1])
        else: kind = rg.choice([0, 0, 0, 0, 1, 2, 4, 4])
        add(x, y, kind, rg.uniform(.75, 1.3) if kind < 3 else rg.uniform(.7, 1.2), {0: 6.8, 1: 6, 2: 6, 3: 3.6, 4: 3.5}[int(kind)])
    A = np.array(L, float); A[:, 2] = height(A[:, 0], A[:, 1]); _T = dict(x=A[:, 0], y=A[:, 1], z=A[:, 2], kind=A[:, 3].astype(int), s=A[:, 4], yaw=A[:, 5]); return _T
def street_points(n, seed=0):
    """Random standing places on the terrace streets: x, y, z, yaw along the street."""
    rg = np.random.default_rng(seed); out = []
    while len(out) < n:
        k = rg.integers(0, RN); r = R0 + RW * k + rg.uniform(10.8, 14.8); a = rg.uniform(-205, 25); x, y = from_polar(r, a)
        if in_town(a) > .97 and river(x, y) > river_width(r) / 2 + .8 and edge(x, y) > 12 and lake(x, y) > 6: out.append((x, y, Z0 - DZ * k, math.radians(a + 90 * rg.choice([-1, 1]))))
    return np.array(out)

DOCK_Z = 9.2                          # top of the dock planks
def bridges():
    """Every bridge: dict(a=(x, y, z) start, b=(x, y, z) end at walking level, w=width, kind). Kinds: 'canal' small red arch on a terrace street, 'moat' wide timber bridge to the castle gate,
    'islet' red arch to the lake shrine, 'long' big red arch to the pagoda island, 'path' plain wooden bridge over an outfall."""
    B = []
    for k in range(RN):
        r = R0 + RW * k + 13.0; a = float(river_angle(r)); h = math.degrees((river_width(r) / 2 + 1.4) / r); z = Z0 - DZ * k; B.append(dict(a=(*map(float, from_polar(r, a - h)), z), b=(*map(float, from_polar(r, a + h)), z), w=3.6, kind='canal'))
    d = np.array([math.cos(math.radians(GRAND_STAIR)), math.sin(math.radians(GRAND_STAIR))]); p, q = C + d * 61.5, C + d * 49.5; B.append(dict(a=(*map(float, p), 52.0), b=(*map(float, q), 53.0), w=7.0, kind='moat'))
    B.append(dict(a=(-131.0, -87.0, 9.8), b=(-105.4, -89.6, 9.8), w=3.0, kind='islet')); B.append(dict(a=LONG_BRIDGE[0], b=LONG_BRIDGE[1], w=4.0, kind='long'))
    for P, w, t in ((OUTFALLS[0], OUT_W[0], 1), (OUTFALLS[1], OUT_W[1], 1)): c = P[t]; e = P[t + 1] - P[t - 1]; n = np.array([-e[1], e[0]]) / np.hypot(*e) * (w / 2 + 2.2); p, q = c - n, c + n; z = max(float(height(*p)), float(height(*q)), WATER + 1.2); B.append(dict(a=(*map(float, p), z), b=(*map(float, q), z), w=3.0, kind='path'))
    return B
# Boats on the lake: kind, x, y at film time 0, heading (radians), speed (m/s). The floor of every boat is at WATER + 0.25. Local +X is the bow.
# 'fishing' 7 x 1.5 m open boat, one person fishing from the bow; 'net' the same boat, one standing person throwing a net; 'rower' the same boat, standing sculler at the stern and a passenger; 'ferry' 14 x 3.2 m roofed pleasure boat with paper lanterns; 'cargo' 10 x 2.4 m barge with rice bales
BOATS = [('fishing', 36, -112, 2.6, .12), ('net', 58, -101, .4, .1), ('rower', 4, -98, .35, 1.1), ('ferry', -8, -72, 2.95, .8), ('cargo', -52, -72, -.5, .7), ('fishing', -58, -112, 1.2, .1), ('rower', -78, -76, 2.2, .9), ('fishing', 84, -84, -2.4, .08), ('net', -24, -122, .9, .1), ('rower', 30, -80, 3.6, .9)]
MOORED = [('fishing', 80, -80, 2.9, 0), ('rower', 78, -96, 3.3, 0), ('fishing', 72, -104, 2.8, 0), ('cargo', 66, -119, 2.2, 0), ('fishing', -100, -74, -.4, 0)]
def boat_pose(i, t, moored=False):
    """x, y, z of the waterline, yaw, pitch, roll of boat i at film time t. People, wakes and hulls all use this."""
    k, x, y, h, v = (MOORED if moored else BOATS)[i]; p = i * 1.7 + (9 if moored else 0); d = v * t
    return (x + math.cos(h) * d, y + math.sin(h) * d, WATER + .03 * math.sin(1.9 * t + p), h + .03 * math.sin(.6 * t + p), .012 * math.sin(1.5 * t + p), .03 * math.sin(1.2 * t + 2 * p))
PICNIC = [(150.5, -187.5, .3), (161.0, -190.0, -.2), (168.5, -183.5, .9), (146.0, -177.0, 1.4), (156.5, -196.0, .1)]     # red picnic cloths under the hero tree: x, y, turn; each 3.6 x 2.7 m

# ---------------------------------------------------------------- the film: 20 s, 30 frames a second, cuts on the bar (96 beats a minute, 2.5 s a bar)
FPS, FRAMES, BPM = 30, 600, 96
def _p(r, a, z): x, y = from_polar(r, a); return (float(x), float(y), z)
# name, first frame, frame after the last, camera keys, target keys, lens mm (36 mm wide sensor), f-stop, focus distance (None = on the target)
def _r(r, z): return _p(r, float(river_angle(r)), z)      # over the middle of the canal
SHOTS = [
    ('fly_in',   0,  75, [(322, -372, -16), (276, -346, 34), (216, -306, 96)], [(60, -70, 4), (40, -20, 22), (10, 20, 34)], 26, 11, None),
    ('lake',    75, 150, [(54, -131, 9.1), (40, -127, 9.5), (24, -121, 10.4)], [(50, -92, 11), (60, -60, 19), (55, -20, 32)], 30, 8, None),
    ('street', 150, 225, [_p(149.8, -85, 29.7), _p(149.4, -89.5, 29.8), _p(149.0, -94, 30.2)], [_p(149, -99, 30.0), _p(149, -104, 30.6), _p(151, -110, 31.6)], 28, 4, 9.0),
    ('picnic', 225, 300, [(176, -196, 20.6), (167, -201, 20.2), (155, -203, 20.4)], [(154, -170, 23), (148, -160, 24), (138, -140, 27)], 28, 5.6, None),
    ('canal',  300, 375, [_r(203, 12.4), _r(186, 21), _r(163, 35)], [_r(160, 24), _r(135, 34), _r(90, 54)], 26, 8, None),
    ('pagoda', 375, 450, [(-116, 62, 79), (-114, 92, 83), (-128, 124, 89)], [(-184, 82, 87), (-185, 83, 90), (-185, 83, 93)], 28, 11, None),
    ('finale', 450, 600, [(62, 58, 124), (118, -110, 134), (222, -372, 142), (242, -408, 142)], [(30, 135, 132), (22, 100, 100), (4, 5, 34), (2, 0, 26)], 27, 11, None)]
def _path(K, u):
    """Smooth curve through the keys at even spacing in time (Catmull-Rom)."""
    K = np.array(K, float); n = len(K) - 1; K = np.vstack([2 * K[0] - K[1], K, 2 * K[-1] - K[-2]]); s = np.clip(u, 0, 1) * n; i = min(int(s), n - 1); t = s - i; a, b, c, d = K[i:i + 4]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
def shot_of(f): return next(i for i, s in enumerate(SHOTS) if s[1] <= f < s[2])
def camera(f):
    """Frame number (may be fractional) -> dict(pos, target, lens, fstop, focus, shot index, u within the shot)."""
    i = shot_of(min(max(f, 0), FRAMES - .001)); n, a, b, P, T, lens, fs, fo = SHOTS[i]; u = (f - a) / (b - a - 1); v = u if n != 'finale' else u * u * (3 - 2 * u) * .5 + u * .5
    if n == 'picnic': v = .35 + .5 * v      # half speed on the same path: people 8 m away crossed the screen at 50 pixels a frame, and it starts clear of a maple
    p, t = _path(P, v), _path(T, v); return dict(pos=p, target=t, lens=lens, fstop=fs, focus=fo or float(np.linalg.norm(t - p)), shot=i, name=n, u=float(u))
