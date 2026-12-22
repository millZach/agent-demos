"""The finished ground of the island: layout.height with walls set back behind their stones, level streets, canal banks, paddies and a broken rim, plus the maps that say what grows or lies where. Pure numpy."""
import os, math
import numpy as np
import layout as L
from terrain_lib import *
R0, RW, RN, Z0, DZ = L.R0, L.RW, L.RN, L.Z0, L.DZ
STREET0, STREET1 = 10.32, 15.35       # paved band of every terrace, metres out from its inner wall
MOAT_R = 66.6                         # the moat's corners are cut round here, or they would run under the houses of the top terrace
HEAD_R = 199.6                        # radius where the canal drops into the lake
BANK_Z = 13.05
STEPS = [24.0, 37.0, 50.0]            # top edge of the castle hill walls (squarish radius); foot is 2.5, 2.5, 1.0 further out
CRAGS = ((-42, 206, 92, 26), (112, 200, 76, 24), (38, 226, 60, 22), (-96, 178, 44, 22))      # from layout.height
def drop_of(k): return DZ if k < RN - 1 else 3.0

def _warp(x, y, w):
    """Look the map height up a little further out near a wall, so that the ground steps down behind the stones, not in front of them."""
    q = L.sq(x, y); q2 = np.interp(q, [0, 22.9, 23.1, 23.6, 27, 35.9, 36.1, 36.6, 40, 48.9, 49.1, 49.6, 51.5, 57, 59.7, 60.1, 70], [0, 22.9, 24.0, 26.5, 27, 35.9, 37.0, 39.5, 40, 48.9, 50.0, 51.0, 51.5, 57, 58.95, 60.1, 70])
    r = np.hypot(x - L.C[0], y - L.C[1]); k = np.floor((r - R0) / RW); t = r - R0 - k * RW; t2 = np.interp(t, [0, RW - 3, RW - 1.6, RW - 1.25, RW - .6, RW], [0, RW - 3, RW - .9, RW, RW, RW]); r2 = np.where((r > R0) & (r < R0 + RN * RW) & (w > .5), R0 + k * RW + t2 - 1e-6, r)
    f = np.where(q < 60.4, q2 / np.maximum(q, 1e-6), r2 / np.maximum(r, 1e-6)); return L.C[0] + (x - L.C[0]) * f, L.C[1] + (y - L.C[1]) * f, q, r, k, t
def rice_shape(x, y):
    """Paddies: ellipse value (under 1 inside), terrace number, level, metres from the downhill bank, 0..1 up the riser, bank 0..1."""
    dr = np.hypot((x - L.RICE[0]) / 58, (y - L.RICE[1]) / 78) + .08 * L.fbm(x / 30, y / 30, 12, 3); rz = lambda x, y: 13 + 24 * np.clip(1 - np.abs(x - 268) / 90, 0, 1) + 3 * L.fbm(x / 45, y / 45, 13, 2)
    z = rz(x, y); g = np.hypot(rz(x + .5, y) - rz(x - .5, y), rz(x, y + .5) - rz(x, y - .5)); g = np.clip(g, .05, 1); i = np.floor(z / 1.6); f = z / 1.6 - i; down = f * 1.6 / g; c = (y + 7 * n3(x / 30, y / 30, 0, 41) + i * 11.3) / 26; cross = np.abs(c - np.round(c)) * 26
    bank = np.maximum(ss(.62, .3, down), .8 * ss(.5, .22, cross)); return dr, i, i * 1.6, down, ss(.86, 1, f), bank, np.round(c) * 7 + i * 31
SHELF = 8.8      # height between the grass shelves of the temple hill
_K = None
def _keep():
    """What must not move on the temple hill: its trees, the houses at its foot and the footpath that crosses it."""
    global _K
    if _K is None:
        T, H = L.trees(), L.houses(); k = np.hypot(T['x'] - L.TEMPLE[0], T['y'] - L.TEMPLE[1]) < 102; h = (np.hypot(H['x'] - L.TEMPLE[0], H['y'] - L.TEMPLE[1]) < 106) & (L.height(H['x'], H['y']) - H['z'] < 5); P = np.load(PATHS) if os.path.exists(PATHS) else np.zeros((0, 5)); m = np.hypot((P[:, 0] + P[:, 2]) / 2 - L.TEMPLE[0], (P[:, 1] + P[:, 3]) / 2 - L.TEMPLE[1]) < 102
        _K = (np.c_[T['x'], T['y'], T['z']][k], np.c_[H['x'], H['y']][h], P[m])
    return _K
def shelf_w(x, y, z=None):
    """0..1: where the temple hill is broken into rock faces and grass shelves. 0 on the temple yard, the gate path, footpaths, house plots and terraces."""
    dt = np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]); out = np.zeros(len(x)); s = np.where((dt > L.TEMPLE_R + 1) & (dt < 93))[0]
    if not len(s): return out
    x, y, dt = x[s], y[s], dt[s]; z = L.height(x, y) if z is None else z[s]; _, H, P = _keep(); w = ss(L.TEMPLE_R + 1.2, L.TEMPLE_R + 4.5, dt) * ss(92, 80, dt) * ss(3.1, 6.0, L.seg_dist(x, y, L.TORII_PATH)[0]) * ss(3, 6, L.river(x, y) - 4) * ss(4, 10, L.edge(x, y)) * ss(4, 9, L.lake(x, y))
    for hx, hy in H: w *= ss(6.5, 10.5, np.hypot(x - hx, y - hy))
    for p in P: w *= ss(1.6, 4.5, L.seg_dist(x, y, np.array([p[:2], p[2:4]]))[0])
    r, a = L.polar(x, y); full = Z0 - DZ * np.floor((r - R0) / RW); w *= np.where((r < R0 + RN * RW + 2) & (L.in_town(a) > .3), ss(1.5, 5, z - full), 1); out[s] = w; return out
def _shelves(x, y, z):
    """Steps in the hillside. Their height is shifted from place to place so that every tree stands in the middle of a shelf, at the level the map gives it."""
    w = shelf_w(x, y, z); s = np.where(w > 0)[0]
    if not len(s): return z
    if len(s) > 1500:      # in slices: a table of points by trees grows to gigabytes when many threads do it at once
        out = z.copy()
        for i in range(0, len(s), 1500): q = s[i:i + 1500]; out[q] = _shelve(x[q], y[q], z[q], w[q])
        return out
    out = z.copy(); out[s] = _shelve(x[s], y[s], z[s], w[s]); return out
def _shelve(X, Y, Z, w):
    K = _keep()[0].astype('f4'); d2 = (X.astype('f4')[:, None] - K[None, :, 0]) ** 2 + (Y.astype('f4')[:, None] - K[None, :, 1]) ** 2; i = 1 / (d2 + .04) ** 2; f = 2 * np.pi * (.5 - K[:, 2] / SHELF); ph = np.arctan2(i @ np.sin(f), i @ np.cos(f)) / 2 / np.pi; near_ = np.sqrt(d2.min(1)); ph = ph + (.42 * n3(X / 15, Y / 15, 0, 161) + .16 * n3(X / 5, Y / 5, 0, 164) + .05 * n3(X / 2.2, Y / 2.2, 0, 162)) * ss(1.8, 6.5, near_)
    u = Z / SHELF + ph; n = np.floor(u); q = u - n; q = np.interp(q, [0, .13, .30, .70, .87, 1], [0, .36, .455, .545, .64, 1]); return Z + (SHELF * (n + q - ph) - Z) * w * ss(-.62, -.25, n3(X / 26, Y / 26, 0, 163))
def _ground(x, y):
    a = np.degrees(np.arctan2(y - L.C[1], x - L.C[0])); w = L.in_town(a); xw, yw, q, r, k, t = _warp(x, y, w); z = L.height(xw, yw); e = L.edge(x, y); l = L.lake(x, y); rv = L.river(x, y); hw = L.river_width(r) / 2; town = (r >= R0) & (r < R0 + RW * RN) & (w > .9)
    z = np.where((q < 60.4) & (r > MOAT_R + .5) & (q > 55), 52.0, z)
    full = Z0 - DZ * k; hold = town & (k >= RN - 3) & (t < RW - 1.6) & (e > 12) & (z < full); z = np.where(hold & (rv > hw + .72), np.maximum(z, full), z)      # the low terraces keep their level right to the wall, also beside the lake
    near_l = (r > 184) & (r < 206); b = ss(hw + 6.5, hw + 1.7, rv) * ss(HEAD_R - .4, HEAD_R - 1.4, r) * near_l * (r > R0 + RW * RN - 1.5); z = z + (np.maximum(z, BANK_Z) - z) * b      # raised banks carry the canal to the lake
    can = (rv < hw + .72) & (w > .5) & (r > 60) & (r < HEAD_R - .9); z = np.where(can, np.where(r < R0 - .6, 48.0, np.where(r > R0 + RW * RN - 1.4, 11.1, Z0 - DZ * np.clip(np.floor((r + 1.4 - R0) / RW), 0, RN - 1) - 1.9)), z)
    z = np.where((rv < hw + .72) & (w > .5) & (r > 50) & (r < 60.5), np.where(q < 49.0, 65.0, 48.0), z)      # the canal starts at the moat, it does not cut into the castle hill
    paved = town & (t > STREET0) & (t < RW - 1.6) & (w > .97) & (e > 10) & (np.abs(z - full) < .8); z = np.where(paved & (rv > hw + .72), full - .35, z)
    s = np.hypot(x - L.SHRINE_ISLET[0], y - L.SHRINE_ISLET[1]); z = np.where(s < 13, np.where(s < 9.0, 9.8, 9.8 - 3.4 * ss(9.0, 11.6, s) - .8 * ss(11.6, 13, s)), z)
    P = np.array(L.from_polar(np.array([193.0, 206.0]), L.GRAND_STAIR)).T; d, u = L.seg_dist(x, y, P); z = np.where((d < 6.6), np.minimum(z, 9.1 - 2.2 * ss(.35, .75, u)), z)      # bed under the landing in front of the grand stair
    R = (np.abs(x - L.RICE[0]) < 80) & (np.abs(y - L.RICE[1]) < 105)
    if R.any():
        dr, i, lev, down, up, bank, _ = rice_shape(x[R], y[R]); zr = np.maximum(lev, 12) - .14 + .38 * bank * (1 - up) + 1.98 * up; base = 13 + 1.6 * L.fbm(x[R] / 60, y[R] / 60, 1, 4) + .25 * L.fbm(x[R] / 6, y[R] / 6, 2, 3); lz = z[R]; inn = dr < .985; far = (dr >= .985) & (dr < 1.02) & (e[R] > 8); lz = np.where(inn, zr, np.where(far, np.minimum(lz, base), lz)); z[R] = lz
    z = _shelves(x, y, z)
    wildish = (~town) & (q > 70) & (np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]) > L.TEMPLE_R + 3) & ~((L.seg_dist(x, y, L.TORII_PATH)[0]) < 3); hv = np.hypot(x - L.HERO_TREE[0], y - L.HERO_TREE[1]); z = z + np.where(wildish, (.10 * n3(x / 3.1, y / 3.1, 0, 51) + .16 * n3(x / 9, y / 9, 0, 52) * ss(0, 3, l)) * (.15 + .85 * ss(16, 34, hv)), 0) - .015
    dt = np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]); z = z + ss(L.TEMPLE_R + 2, L.TEMPLE_R + 12, dt) * ss(100, 82, dt) * ss(3, 7, L.seg_dist(x, y, L.TORII_PATH)[0]) * (.12 * (1 - 2 * np.abs(n3(x / 11, y / 11, 0, 57))) + .12 * n3(x / 4, y / 4, 0, 58)) * wildish      # broken ground on the temple hill
    n = n3(x / 24, y / 24, 0, 53) + .5 * n3(x / 9, y / 9, 0, 54); o = L.outfall(x, y); m = ss(10.5, 3, e) * ss(2, 9, o) * (r > 205); z = z + m * (1.7 * ss(.15, .7, n) - 5.5 * ss(-.05, -.75, n))      # the lip slumps here and stands proud there
    z = z + ss(9, 5, e) * (r > 205) * (.75 * (1 - 2 * np.abs(n3(x / 4.2, y / 4.2, 0, 59))) + .5 * n3(x / 1.9, y / 1.9, 0, 60))
    for cx, cy, h, s in CRAGS[:3]: c = h * np.exp(-(np.hypot(x - cx, y - cy) / s) ** 2.2); z = z - .8 * c * ss(9, 24, c)      # hollow under the crags, whose own rock stands over it
    return np.where(e < 3, z - 13 * ss(1.8, -1.6, e), z)      # the edge dives into the rock, so there is never a slit
def ground(x, y): x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); _keep(); return par(_ground, x.ravel(), y.ravel()).reshape(x.shape)

# ---------------------------------------------------------------- maps: what lies where, on a 0.4 m raster
MX0, MY0, MS, MNX, MNY = -346.0, -282.0, .4, 1760, 1450
PATHS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'terrain_paths.npy')      # worn footpaths, made by terrain_paths.py: x0, y0, x1, y1, half width
def stamp(M, x, y, rad, val, soft=.35):
    """Soft discs."""
    for px, py, r, v in zip(x, y, np.broadcast_to(rad, len(x)), np.broadcast_to(val, len(x))):
        i0, i1, j0, j1 = (int(q) for q in ((px - r - MX0) / MS, (px + r - MX0) / MS + 2, (py - r - MY0) / MS, (py + r - MY0) / MS + 2)); i0, j0 = max(i0, 0), max(j0, 0); s = M[j0:j1, i0:i1]
        if s.size: X, Y = np.meshgrid(np.arange(i0, i0 + s.shape[1]) * MS + MX0 - px, np.arange(j0, j0 + s.shape[0]) * MS + MY0 - py); np.maximum(s, v * ss(1, 1 - soft - .3, np.hypot(X, Y) / r), out=s)
def strokes(M, S):
    for x0, y0, x1, y1, r in S:
        R = r * 1.7 + .5; i0, i1, j0, j1 = (int(q) for q in ((min(x0, x1) - R - MX0) / MS, (max(x0, x1) + R - MX0) / MS + 2, (min(y0, y1) - R - MY0) / MS, (max(y0, y1) + R - MY0) / MS + 2)); i0, j0 = max(i0, 0), max(j0, 0); s = M[j0:j1, i0:i1]
        if s.size:
            X, Y = np.meshgrid(np.arange(i0, i0 + s.shape[1]) * MS + MX0, np.arange(j0, j0 + s.shape[0]) * MS + MY0); dx, dy = x1 - x0, y1 - y0; k = np.clip(((X - x0) * dx + (Y - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1); np.maximum(s, ss(R, r * .55, np.hypot(X - x0 - k * dx, Y - y0 - k * dy)), out=s)
def _base(x, y):
    e, l = L.edge(x, y), L.lake(x, y); r, a = L.polar(x, y); q = L.sq(x, y); w = L.in_town(a); rv = L.river(x, y) - L.river_width(r) / 2; out = L.outfall(x, y); t = (r - R0) % RW; town = (r > R0) & (r < R0 + RW * RN) & (w > .9); dt = np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]); d, _ = L.seg_dist(x, y, L.TORII_PATH)
    earth = np.where(town, ss(.0, 1.5, rv) * (.72 + .28 * ss(9.5, 11, t)), 0); earth = np.maximum(earth, .9 * ss(2.6, 1.8, d)); gravel = np.where(q < 62, .85, 0); gravel = np.maximum(gravel, np.where((r < R0 + .5) & (w > .8), .8, 0)); gravel = np.maximum(gravel, .9 * ss(L.TEMPLE_R + 1, L.TEMPLE_R - 3, dt)); gravel = np.maximum(gravel, .8 * ss(9.6, 7, np.hypot(x - L.SHRINE_ISLET[0], y - L.SHRINE_ISLET[1])))
    wet = np.maximum(ss(1.9, .5, l), ss(2.0, .2, out)); wet = np.maximum(wet, np.where((rv < .4) & (r > 50) & (r < 200) & (w > .5), 1, 0)); dr = np.hypot((x - L.RICE[0]) / 58, (y - L.RICE[1]) / 78) + .08 * L.fbm(x / 30, y / 30, 12, 3); rice = np.where(dr < .985, 1.0, 0.0)
    moss = np.clip(.5 * ss(14, 2, l) + .8 * ss(5, .5, rv) * (r < 215) + .5 * ss(118, 95, np.abs(L.adiff(a, 90))) * (r < 170) + .35 * ss(6, 1, out), 0, 1); return tuple(v.astype('f4') for v in (earth, gravel, wet, rice, moss, ss(13, 5, e), np.where(town, 1.0, 0.0)))
_M = None
def maps():
    """dict of rasters 0..1: earth (worn path), gravel, wet, rice, moss, soil (bare round trees and houses), rim."""
    global _M
    if _M is not None: return _M
    X, Y = np.meshgrid(np.arange(MNX) * MS + MX0, np.arange(MNY) * MS + MY0); B = par(_base, X.ravel(), Y.ravel()); M = {k: v.reshape(MNY, MNX).copy() for k, v in zip(('earth', 'gravel', 'wet', 'rice', 'moss', 'rim', 'town'), B)}
    if os.path.exists(PATHS): strokes(M['earth'], np.load(PATHS))
    M['soil'] = np.zeros_like(M['earth']); T = L.trees(); k = T['kind'] < 4; stamp(M['soil'], T['x'][k], T['y'][k], np.where(T['kind'][k] == 3, 1.6, 1.9) * T['s'][k], .85); H = L.houses(); v = H['kind'] >= 2; stamp(M['soil'], H['x'][v], H['y'][v], H['w'][v] * .78, .8); stamp(M['soil'], [L.HERO_TREE[0]], [L.HERO_TREE[1]], 4.5, .75); _M = M; return M
def samp(name, x, y):
    """Smooth read of a raster."""
    M = maps()[name]; u, v = np.clip((np.asarray(x) - MX0) / MS, 0, MNX - 1.001), np.clip((np.asarray(y) - MY0) / MS, 0, MNY - 1.001); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j; return (M[j, i] * (1 - u) + M[j, i + 1] * u) * (1 - v) + (M[j + 1, i] * (1 - u) + M[j + 1, i + 1] * u) * v
def in_house(x, y, pad=.3):
    H = L.houses(); out = np.zeros(np.shape(x), bool)
    for hx, hy, yaw, w, d in zip(H['x'], H['y'], H['yaw'], H['w'], H['d']):
        k = (np.abs(x - hx) < 9) & (np.abs(y - hy) < 9)
        if k.any(): dx, dy = x[k] - hx, y[k] - hy; out[k] |= (np.abs(dx * math.cos(yaw) + dy * math.sin(yaw)) < d / 2 + pad) & (np.abs(-dx * math.sin(yaw) + dy * math.cos(yaw)) < w / 2 + pad)
    return out
