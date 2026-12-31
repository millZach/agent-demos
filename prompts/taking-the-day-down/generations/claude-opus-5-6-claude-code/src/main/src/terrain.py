"""Mountains worn by rain. Millions of drops run downhill, dig, carry and drop rubble; loose slopes slide until they rest.
python terrain.py far|mid|near   writes data/<level>.npy (heights, metres)."""
import math, os, sys, time
import numpy as np
import numba as nb
import warp as wp
from numba import njit, prange
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from layout import *


from noise import _h, gnoise, fbm


# ---------- rain and sliding, on the card ----------
@wp.func
def bil(h: wp.array2d(dtype=float), x: float, y: float):
    i = int(x); j = int(y); u = x - float(i); v = y - float(j)
    a = h[j, i]; b = h[j, i + 1]; c = h[j + 1, i]; d = h[j + 1, i + 1]
    return wp.vec3((b - a) * (1. - v) + (d - c) * v, (c - a) * (1. - u) + (d - b) * u, a * (1. - u) * (1. - v) + b * u * (1. - v) + c * (1. - u) * v + d * u * v)


@wp.kernel
def rain(h: wp.array2d(dtype=float), e: wp.array2d(dtype=float), hard: wp.array2d(dtype=float), seed: int, life: int, inertia: float, cap: float, dig: float, drop: float, dry: float, r: int):
    """Heights are in cells, so slopes are true slopes."""
    st = wp.rand_init(seed, wp.tid()); ny = h.shape[0]; nx = h.shape[1]
    x = 2. + wp.randf(st) * float(nx - 5); y = 2. + wp.randf(st) * float(ny - 5)
    dx = float(0.); dy = float(0.); sp = float(1.); wa = float(1.); se = float(0.)
    for n in range(life):
        i = int(x); j = int(y); u = x - float(i); v = y - float(j); g = bil(h, x, y)
        dx = dx * inertia - g[0] * (1. - inertia); dy = dy * inertia - g[1] * (1. - inertia); L = wp.sqrt(dx * dx + dy * dy)
        if L < 1e-6: break
        dx = dx / L; dy = dy / L; x2 = x + dx; y2 = y + dy
        if x2 < 2. or y2 < 2. or x2 > float(nx - 4) or y2 > float(ny - 4): break
        g2 = bil(h, x2, y2); dz = g2[2] - g[2]; C = wp.max(-dz, .012) * sp * wa * cap
        if se > C or dz > 0.:
            q = wp.min(dz, se) if dz > 0. else (se - C) * drop
            se = se - q
            wp.atomic_add(e, j, i, q * (1. - u) * (1. - v)); wp.atomic_add(e, j, i + 1, q * u * (1. - v)); wp.atomic_add(e, j + 1, i, q * (1. - u) * v); wp.atomic_add(e, j + 1, i + 1, q * u * v)
        else:
            q = wp.min((C - se) * dig * hard[j, i], -dz); tot = float(0.); fr = float(r) + .5
            for b in range(-r, r + 1):
                for a in range(-r, r + 1): tot = tot + wp.max(0., fr - wp.length(wp.vec2(float(a) - u, float(b) - v)))
            for b in range(-r, r + 1):
                for a in range(-r, r + 1):
                    w = wp.max(0., fr - wp.length(wp.vec2(float(a) - u, float(b) - v)))
                    jj = j + b; ii = i + a
                    if w > 0. and jj >= 0 and ii >= 0 and jj < ny and ii < nx: wp.atomic_add(e, jj, ii, -q * w / tot)
            se = se + q
        sp = wp.sqrt(wp.max(.01, sp * sp - dz * 5.)); sp = wp.min(sp, 6.); wa = wa * (1. - dry); x = x2; y = y2


@wp.kernel
def slide(h: wp.array2d(dtype=float), o: wp.array2d(dtype=float), rest: wp.array2d(dtype=float), k: float):
    j, i = wp.tid(); ny = h.shape[0]; nx = h.shape[1]; z = h[j, i]; s = float(0.)
    for b in range(-1, 2):
        for a in range(-1, 2):
            jj = j + b; ii = i + a
            if (a == 0 and b == 0) or jj < 0 or ii < 0 or jj >= ny or ii >= nx: continue
            L = wp.sqrt(float(a * a + b * b)); d = h[jj, ii] - z; m = .5 * (rest[j, i] + rest[jj, ii]) * L; w = 1. / (L * L)
            if d > m: s = s + (d - m) * w
            elif d < -m: s = s + (d + m) * w
    o[j, i] = z + k * s


@wp.kernel
def apply(h: wp.array2d(dtype=float), e: wp.array2d(dtype=float), lim: float):
    """One shower at a time, and no spot changes by more than a little, so nothing runs away."""
    j, i = wp.tid(); h[j, i] = h[j, i] + lim * wp.tanh(e[j, i] / lim); e[j, i] = 0.


DR, CP, DP = (float(v) for v in os.environ.get('RAIN', '.25,3.5,.1').split(','))   # drops, load a drop can carry, how readily it lets go


def weather(z, d, drops, seed, life=90, inertia=.12, cap=None, dig=.32, drop=None, dry=.018, full=False, r=2, hard=None, rest=None, slides=60, fixed=None, zfix=0., batch=None, log=''):
    """drops in units of one per cell. rest: slope at which rubble holds (map or number)."""
    drops = drops * (1 if full else DR); cap = cap or CP; drop = drop or DP
    t0 = time.time(); ny, nx = z.shape; h = wp.array((z / d).astype(np.float32), dtype=float, device='cuda:0'); o = wp.empty_like(h)
    e = wp.zeros_like(h); H = wp.array((np.ones_like(z) if hard is None else hard).astype(np.float32), dtype=float, device='cuda:0')
    R = wp.array((np.full_like(z, .8) if rest is None else np.broadcast_to(rest, z.shape)).astype(np.float32), dtype=float, device='cuda:0')
    n = int(drops * nx * ny); batch = batch or max(2048, nx * ny // 90); rounds = max(1, n // batch)
    for q in range(rounds):
        wp.launch(rain, batch, [h, e, H, seed * 7919 + q, life, inertia, cap, dig, drop, dry, r], device='cuda:0'); wp.launch(apply, h.shape, [h, e, .05], device='cuda:0')
        if slides and q % max(1, rounds // slides) == 0: wp.launch(slide, h.shape, [h, o, R, .11], device='cuda:0'); h, o = o, h
    z2 = h.numpy() * d
    if fixed is not None: z2[fixed] = zfix
    print(f'{log} {z.shape} {n/1e6:.1f} M drops {time.time()-t0:.1f} s, heights {z2.min():.0f}..{z2.max():.0f}, moved {np.abs(z2-z).mean():.1f} m', flush=True)
    return z2


def settle(z, d, rest, n=80):
    h = wp.array((z / d).astype(np.float32), dtype=float, device='cuda:0'); o = wp.empty_like(h); R = wp.array(np.broadcast_to(rest, z.shape).astype(np.float32), dtype=float, device='cuda:0')
    for _ in range(n): wp.launch(slide, h.shape, [h, o, R, .11], device='cuda:0'); h, o = o, h
    return h.numpy() * d


# ---------- the wanted shape ----------
def poly_field(x, y, p):
    """Nearest point on a polyline: distance and its height."""
    p = np.asarray(p, float); D = np.full(x.shape, 1e9, np.float32); Z = np.zeros(x.shape, np.float32)
    for a, b in zip(p[:-1], p[1:]):
        v = b[:2] - a[:2]; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1)
        d = np.hypot(x - a[0] - t * v[0], y - a[1] - t * v[1]); w = d < D
        D = np.where(w, d, D); Z = np.where(w, a[2] + t * (b[2] - a[2]), Z)
    return D, Z


def softmax2(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
def softmin2(a, b, k): return -softmax2(-a, -b, k)
def ramp(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lake_dist(x, y):
    cx, cy = LAKE['c']; rx, ry = LAKE['r']; a = np.arctan2((y - cy) / ry, (x - cx) / rx)
    r = 1 + .10 * np.sin(2 * a + .7) + .07 * np.sin(3 * a + 2.1) + .045 * np.sin(5 * a + .4) + .02 * np.sin(9 * a)
    e = np.hypot((x - cx) / rx, (y - cy) / ry)
    return ((e - r) * (rx + ry) / 2).astype(np.float32)


def firm(x, y): return 1 - ramp(np.hypot(x - PEAK[0], y - PEAK[1]), 250, 900)


def horn(x, y, top, s):
    """The highest peak: a four-sided horn with hollow faces."""
    r = np.random.default_rng(5); z = np.full(x.shape, 1e9, np.float32)
    for a, sl in ((205, 1.35), (262, 1.6), (318, 1.25), (20, 1.5), (85, 1.3), (140, 1.45)):
        a = np.radians(a); q = (x - top[0]) * np.cos(a) + (y - top[1]) * np.sin(a); z = np.minimum(z, top[2] + 40 - s * sl * np.where(q > 0, 520 * (1 - np.exp(-np.maximum(q, 0) / 430)), q * .2))
    return z


def wanted(x, y):
    """Broad shape of the land: designed crests and valleys, wild mountains farther out."""
    dr, _ = poly_field(x, y, RIDGE); calm = ramp(dr, 60, 500)
    wx = x + calm * (150 * fbm(x, y, 1300, 3, 61) + 45 * fbm(x, y, 340, 3, 62)); wy = y + calm * (150 * fbm(x, y, 1300, 3, 63) + 45 * fbm(x, y, 340, 3, 64))
    far = np.hypot(x / 1.1, y - 2600); f = ramp(far, 3000, 5600)
    wild = 40 + 470 * np.clip(.5 + .62 * fbm(wx, wy, 4200, 5, 11, ridged=True), 0, 1.4) + 260 * np.clip((far - 5000) / 9000, 0, 1)
    T = wild * f - 40 * (1 - f) + (1 - f) * (34 * fbm(wx, wy, 800, 4, 12) + 46 * np.clip(fbm(wx, wy, 620, 4, 13, ridged=True), 0, 1))
    for name, p in CRESTS.items():
        d, z = poly_field(wx, wy, p); d0 = 130. if name == 'ridge' else 300.; s1, s2 = (.70, .12) if name == 'ridge' else (1.0, .27)
        z = z + calm * (55 * fbm(wx, wy, 520, 3, 65, ridged=True) - 10)
        T = softmax2(T, z - s2 * d - (s1 - s2) * d0 * (1 - np.exp(-d / d0)), 18.)
    T = np.maximum(T, horn(wx, wy, PEAK, 1.0))
    for name, (p, s) in VALLEYS.items():
        d, z = poly_field(wx, wy, p); T = softmin2(T, z + s * np.maximum(0, d - 40) + .0011 * np.maximum(0, d - 330)**2, 50.)
    dl = lake_dist(x, y); T = softmin2(T, LAKE['z'] + np.where(dl > 0, .10 * dl + .00026 * dl * dl, .16 * dl), 12.)
    return T.astype(np.float32)


def positions(name, n=None):
    x0, y0, d, nx, ny = grid(name)
    if n: d = d * nx / n; ny = int(round(ny * n / nx)); nx = n
    x = (x0 + (np.arange(nx) + .5) * d).astype(np.float32); y = (y0 + (np.arange(ny) + .5) * d).astype(np.float32)
    return *np.meshgrid(x, y), d


def sample(level, x, y, arr=None, order=3):
    x0, y0, d, nx, ny = grid(level); a = np.load(f'{DATA}/{level}.npy') if arr is None else arr
    return map_coordinates(a, [(y - y0) / d - .5, (x - x0) / d - .5], order=order, mode='nearest').astype(np.float32)


def up(z): return zoom(z, 2, order=3).astype(np.float32)


def rock(x, y, seed, wave, lo, hi):
    """How steep the rock may stand: bands of strong and weak rock."""
    n = .5 + .5 * fbm(x, y, wave, 4, seed); return (lo + (hi - lo) * ramp(n, .32, .72)).astype(np.float32)


def crags(x, y, z, d, amp, wave, seed):
    """Extra roughness where the land is steep, none on the flats."""
    gy, gx = np.gradient(gaussian_filter(z, max(1., 14 / d)), d); s = ramp(np.hypot(gx, gy), .35, 1.05)
    return (z + amp * s * (fbm(x, y, wave, 5, seed, ridged=True) - .1)).astype(np.float32)


def make_far():
    x, y, d = positions('far', 512); r = np.hypot(x, y - 3000)
    wx = x + 2600 * fbm(x, y, 17000, 3, 41); wy = y + 2600 * fbm(x, y, 17000, 3, 42)
    T = 150 + 2050 * np.clip(.46 + .66 * fbm(wx, wy, 15000, 6, 5, ridged=True), 0, 1.4) * np.clip((r - 6000) / 17000, .10, 1)
    # An opening ahead and to the left, so ridges stack up all the way to the horizon
    T *= 1 - .5 * np.exp(-((np.arctan2(x, y) + .36) / .15)**2) * np.clip((30000 - r) / 18000, 0, 1)
    z = T.astype(np.float32); z = weather(z, d, 3, 1, life=70, rest=.55, log='far')
    for n, dr in ((1024, 3), (2048, 2)):
        z = up(z); x, y, d = positions('far', n); z = crags(x, y, z, d, 1.1 * d, 9 * d, n); z = weather(z, d, dr, n, life=70, rest=.62, log='far')
    np.save(f'{DATA}/far.npy', z.astype(np.float32))


def make_mid():
    z = None
    for n, dr, amp in ((512, 5, 60.), (1024, 4, 26.), (2048, 3, 11.)):
        x, y, d = positions('mid', n); dl = lake_dist(x, y); keep = 1 - ramp(poly_field(x, y, RIDGE)[0], 20, 220) * .9
        z = wanted(x, y) if z is None else up(z)
        z0 = z; z = crags(x, y, z, d, amp, 12 * d, n); z = weather(z, d, dr, n, life=110, r=2, hard=(.35 + 1.3 * (.5 + .5 * fbm(x, y, 900, 3, 55))) * (1 - .85 * firm(x, y)), rest=rock(x, y, 31, 480, .62, 1.7) + 1.5 * firm(x, y), fixed=dl < 0, log='mid')
        z = z + gaussian_filter((z0 - z) * keep, 60 / d)     # rain may not wear the catching ridge down
        z[dl < 0] = 0
    np.save(f'{DATA}/mid{os.environ.get("TAG", "")}.npy', z.astype(np.float32))


def make_near():
    z = None
    for n, dr, amp in ((1024, 3, 9.), (2048, 3, 5.)):
        x, y, d = positions('near', n); dl = lake_dist(x, y); base = sample('mid', x, y)
        z = base if z is None else up(z) * .5 + .5 * (up(z) + base - gaussian_filter(base, 5))
        z = crags(x, y, z, d, amp, 11 * d, n + 1); z = weather(z, d, dr, n + 1, life=120, r=2, hard=(.35 + 1.3 * (.5 + .5 * fbm(x, y, 420, 3, 56))) * (1 - .6 * firm(x, y)), rest=rock(x, y, 32, 170, .62, 2.2) + 1.2 * firm(x, y), fixed=dl < 0, log='near')
    gy, gx = np.gradient(gaussian_filter(z, 5), d); flat = 1 - ramp(np.hypot(gx, gy), .16, .42); z = z + (gaussian_filter(z, 4.5) - z) * flat; z[dl < 0] = 0      # drifted snow evens out the flats
    # Rock faces: cracked into pillars and ledges of three sizes, broken by gullies
    gy, gx = np.gradient(gaussian_filter(z, 2.5), d); steep = ramp(np.hypot(gx, gy) + .16 * fbm(x, y, 210, 4, 505), .56, .86); wx = x + 16 * fbm(x, y, 170, 4, 501) + 4 * fbm(x, y, 30, 3, 503); wy = y + 16 * fbm(x, y, 170, 4, 502) + 4 * fbm(x, y, 30, 3, 504)
    ax, ay, e1, r1 = split(wx, wy, 72., 41, .30, .7, 1.7); bx, by, e2, r2 = split(ax + (wx - ax) * .5, ay + (wy - ay) * .5, 31., 43, .36, 1.2, 1.5); cx, cy, e3, r3 = split(bx + (wx - bx) * .4, by + (wy - by) * .4, 14., 47, .45, .4, 1.4)
    x0, y0, *_ = grid('near'); snapped = map_coordinates(z, [(y + cy - wy - y0) / d - .5, (x + cx - wx - x0) / d - .5], order=1, mode='nearest'); z = z + steep * (np.clip(snapped - z, -30, 30) + (r1 - .5) * 12 + (r2 - .5) * 7 + (r3 - .5) * 3 - 5 * np.exp(-e1 / 3.5) - 2.5 * np.exp(-e2 / 2.5))
    z = settle(z, d, np.where(steep > .3, 3.2, .9).astype(np.float32), 12)
    np.save(f'{DATA}/near.npy', z.astype(np.float32))


def crest_frame(x, y):
    """Along and across the jagged ridge: arc length, signed distance (positive on the day side), crest height, direction."""
    from scipy.spatial import cKDTree
    c = smooth_poly(RIDGE, .8); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c[:, :2], axis=0), axis=1))]; t = np.gradient(c[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    d, k = cKDTree(c[:, :2]).query(np.c_[x.ravel(), y.ravel()], workers=-1); k = k.reshape(x.shape); d = d.reshape(x.shape)
    s = np.sign(t[k, 0] * (y - c[k, 1]) - t[k, 1] * (x - c[k, 0])); return L[k].astype(np.float32), (s * d).astype(np.float32), c[k, 2].astype(np.float32), t[k].astype(np.float32)


@njit(parallel=True, cache=True)
def blocks(x, y, cell, seed):
    """Which block of cracked rock a point belongs to: the block's middle, distance to the nearest crack, a random number per block."""
    n = x.size; X = x.ravel(); Y = y.ravel(); sx = np.empty(n, np.float32); sy = np.empty(n, np.float32); e = np.empty(n, np.float32); rn = np.empty(n, np.float32)
    for k in prange(n):
        u = X[k] / cell; v = Y[k] / cell; iu = int(math.floor(u)); iv = int(math.floor(v)); b1 = 1e9; b2 = 1e9
        for q in range(-1, 2):
            for p in range(-1, 2):
                cu = iu + p + .12 + .76 * _h(iu + p, iv + q, seed); cv = iv + q + .12 + .76 * _h(iu + p, iv + q, seed + 7); d = (cu - u)**2 + (cv - v)**2
                if d < b1: b2 = b1; b1 = d; sx[k] = cu * cell; sy[k] = cv * cell; rn[k] = _h(iu + p, iv + q, seed + 13)
                elif d < b2: b2 = d
        e[k] = (math.sqrt(b2) - math.sqrt(b1)) * cell
    return sx.reshape(x.shape), sy.reshape(x.shape), e.reshape(x.shape), rn.reshape(x.shape)


def split(x, y, cell, seed, keep, ang, stretch=1.6):
    """Moves points towards the middle of their block, so any slope read there turns into pillars and steps."""
    c, q = math.cos(ang), math.sin(ang); u = x * c + y * q; v = (-x * q + y * c) * stretch
    su, sv, e, rn = blocks(u.astype(np.float32), v.astype(np.float32), cell, seed); u = su + (u - su) * keep; v = (sv + (v - sv) * keep) / stretch
    return (u * c - v * q).astype(np.float32), (u * q + v * c).astype(np.float32), e, rn


def tower(a, b, h, ln, rng):
    """Outline of one rock tower: stepped shoulders along the crest, a blade across it."""
    k = np.r_[-1.3, -.62 + rng.uniform(-.06, .06), -.40, -.20 + rng.uniform(-.05, .05), -.05, .07, .22 + rng.uniform(-.05, .05), .44, .70, 1.3]
    v = np.r_[-.6, .02, rng.uniform(.22, .42), rng.uniform(.50, .80), 1.0, rng.uniform(.86, 1.), rng.uniform(.40, .72), rng.uniform(.16, .34), 0, -.6]
    if rng.random() < .5: k = -k[::-1]; v = v[::-1]
    p = np.interp(a / ln, k, v); w = ln * (.12 + .42 * np.clip(1 - p, 0, 1))
    return h * np.minimum(p, 1.12 * p + .35 - np.abs(b) / w * .62)


def make_hero():
    x, y, d = positions('hero'); near = np.load(f'{DATA}/near.npy'); z = sample('near', x, y, near); rng = np.random.default_rng(23)
    # Land on both sides of the crest, falling away from it the way it was designed, then cut by rain
    s0, q0, zc0, _ = crest_frame(x, y); a0 = np.abs(q0); dl = lake_dist(x, y); n1 = fbm(x, y, 150, 4, 230)
    night = zc0 - (.13 * a0 + 80 * (1 - np.exp(-a0 / 105))) + (9 * n1 + 7 * fbm(s0, q0 * .22, 85, 4, 231)) * ramp(a0, 0, 60)
    day = np.clip(zc0 * np.clip(dl / np.maximum(dl + np.maximum(q0, 0), 1), 0, 1)**1.35 - 5 * ramp(a0, 0, 40), 0, None) + 6 * n1 * ramp(a0, 0, 80) * ramp(dl, 0, 90)
    w = np.where(q0 < 0, 1 - ramp(a0, 230, 400), (1 - ramp(q0, 620, 900)) * ramp(dl, -5, 40)); w = w * ramp(s0, 700, 1000); z = z * (1 - w) + np.where(q0 < 0, night, day) * w
    c = gaussian_filter(z, 2)[::4, ::4]; X4, Y4 = x[::4, ::4], y[::4, ::4]; q4 = q0[::4, ::4]; amp = np.where(q4 < 0, 5.5, 1.6) * ramp(np.abs(q4), 5, 50)
    c1 = weather((c + amp * fbm(X4, Y4, 46, 4, 232)).astype(np.float32), 4 * d, 1.1, 9, life=110, r=2, hard=np.where(q4 < 0, 1., .25), rest=rock(X4, Y4, 34, 120, .75, 1.4), full=True, log='flank')
    z = z + zoom(c1 - c, 4, order=1)[:z.shape[0], :z.shape[1]] * w * ramp(dl, 0, 40)
    wx = x + 6 * fbm(x, y, 70, 4, 201) + 1.1 * fbm(x, y, 8, 3, 203); wy = y + 6 * fbm(x, y, 70, 4, 202) + 1.1 * fbm(x, y, 8, 3, 204)
    # Cracked rock: read every shape at three sizes of block
    p1x, p1y, e1, r1 = split(wx, wy, 25., 3, .34, .95, 1.7); p2x, p2y, e2, r2 = split(p1x + (wx - p1x) * .45, p1y + (wy - p1y) * .45, 10., 5, .42, 1.25, 1.5); p3x, p3y, e3, r3 = split(p2x + (wx - p2x) * .3, p2y + (wy - p2y) * .3, 3.8, 9, .5, .6, 1.4)
    CR = smooth_poly(RIDGE, .8)

    def crest_shape(X, Y):
        s, q, zc, t = crest_frame(X, Y); aq = np.abs(q)
        knife = zc + 11 * fbm(s, 0 * s, 95, 4, 205) + 8 * np.clip(fbm(s, 0 * s, 31, 3, 206, ridged=True), -.2, 1)
        E = knife - np.where(q < 0, 1.45, 1.05) * aq
        for tx, ty, h, ln, lean in TEETH:
            r = np.random.default_rng(int(abs(tx) * 3 + ty)); m = (np.abs(X - tx) < 170) & (np.abs(Y - ty) < 170)
            if not m.any(): continue
            k = np.hypot(X[m] - tx, Y[m] - ty).argmin(); tt = t[m][k]; base = zc[m][k] - 6; dx, dy = X[m] - tx, Y[m] - ty
            a = dx * tt[0] + dy * tt[1]; b = -dx * tt[1] + dy * tt[0]; T = base + tower(a, b + lean * 22, h + 6, ln, r)
            for n in range(3):
                oa = r.normal(0, .62) * ln; ob = r.uniform(-.55, .25) * ln; f = r.uniform(.22, .55); T = np.maximum(T, base - r.uniform(4, 26) + tower(a - oa, b - ob, h * f + 14, ln * r.uniform(.34, .55), r))
            E[m] = np.maximum(E[m], T)
        return E, aq

    E, aq = crest_shape(p3x, p3y); soft, _ = crest_shape(wx, wy); E = .80 * E + .20 * soft
    E += (r1 - .5) * 5.5 + (r2 - .5) * 2.6 + (r3 - .5) * 1.0 - 2.2 * np.exp(-e1 / 1.0) - 1.1 * np.exp(-e2 / .7)
    E += .5 * fbm(wx * .8 + z * .5, wy * .8, 7, 3, 213)
    fade = 1 - ramp(aq, 70, 150); old = z; z = z + (np.maximum(z, E) - z) * fade; bare = np.clip((z - old) / 5, 0, 1)
    # Ribs of broken rock running down the steep flank, with snow gullies between them
    sf, qf, zf, tf = crest_frame(wx, wy); base = gaussian_filter(old, 5); gy, gx = np.gradient(base, d); steep = ramp(np.hypot(gx, gy), .50, .85) * (1 - bare) * (qf < 0)
    run = fbm(sf + 16 * fbm(x, y, 90, 3, 217), qf * .16, 74, 4, 218); down = np.clip(-qf / 260, 0, 1); rib = ramp(run + .42 * fbm(x, y, 46, 4, 219) - .25 * down, .05, .28) * ramp(np.hypot(gx, gy), .34, .62) * (1 - bare) * (qf < 0)
    x0, y0, _, nx, ny = grid('hero'); mix = ramp(fbm(x, y, 55, 3, 220), -.25, .35); sx = p2x * mix + p3x * (1 - mix); sy = p2y * mix + p3y * (1 - mix)
    snapped = map_coordinates(old, [(sy - y0) / d - .5, (sx - x0) / d - .5], order=1, mode='nearest')
    z = z + rib * (np.clip(snapped - z, -9, 9) + 9 * np.clip(run + .2, 0, 1) + (r2 - .5) * 3 * mix + (r3 - .5) * 1.5 - 1.2 * np.exp(-e2 / .8) * mix); bare = np.maximum(bare, ramp(rib, .25, .7))
    if os.environ.get('DEBUG'): np.savez(f'{DATA}/dbg.npz', rib=rib, bare=bare, steep=steep, run=run, old=old, E=E, z=z, fade=fade)
    hold = np.clip(.95 + 5 * bare, .7, 6)
    z = weather(z, d, 1.6, 5, life=140, r=2, hard=(1 - .95 * bare) * (.5 + .5 * fbm(x, y, 60, 3, 57)), rest=hold, log='hero')
    gy, gx = np.gradient(z, d); flat = 1 - ramp(np.hypot(gx, gy), .3, .8); z = z + flat * (.5 * fbm(x, y, 22, 3, 221) + .16 * fbm(x * .5 + y * .9, y * .3 - x * .2, 5, 3, 222))
    np.save(f'{DATA}/hero.npy', z.astype(np.float32)); np.save(f'{DATA}/hero_bare.npy', bare.astype(np.float32))


if __name__ == '__main__':
    os.makedirs(DATA, exist_ok=True); nb.set_num_threads(min(int(os.environ.get('THREADS', 10)), nb.get_num_threads())); wp.config.quiet = True; wp.init()
    for w in sys.argv[1:]: globals()['make_' + w]()
