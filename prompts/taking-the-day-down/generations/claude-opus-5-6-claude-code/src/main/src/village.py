"""The village: plan, houses, church with its weathercock, fences and lanterns. Every model is built here from boards, beams and stones.
python village.py      after sites.py village: writes data/village_meshes.npz, data/roofs_village.npy (land with roofs, for the cloth), data/village_lights.npz"""
import os, sys, time
import numpy as np
from layout import *

PLASTER, WOOD, BOARD, STONE, SHINGLE, SNOW, LIT, DARK, PAINT, IRON, GOLD, ICE, WHITE = range(13)
NAMES = ['plaster', 'wood', 'board', 'stone', 'shingle', 'snow', 'lit', 'dark', 'paint', 'iron', 'gold', 'ice', 'white']

# kind, x, y, direction the front looks (degrees from north), width, length, own number
PLAN = [
    # free of the silk already
    ('farm', 188, 2356, 174, 11.5, 14.5, 3), ('cottage', 217.5, 2360, 198, 9.0, 10.5, 8), ('farm', 250, 2350, 206, 10.4, 12.5, 5), ('shed', 232, 2349, 196, 4.4, 5.4, 6), ('inn', 297, 2407, 212, 13.0, 17.0, 11),
    ('cottage', 317, 2409, 200, 8.6, 10.0, 12), ('farm', 309, 2440, 206, 11.0, 13.5, 13), ('cottage', 332, 2436, 224, 8.8, 10.0, 14), ('barn', 340, 2467, 196, 12.0, 15.0, 15), ('cottage', 362, 2459, 215, 8.8, 10.4, 16), ('farm', 374, 2497, 205, 11.0, 13.0, 17), ('cottage', 392, 2476, 230, 8.4, 9.6, 18),
    ('shed', 325, 2454, 200, 4.4, 5.6, 19), ('cottage', 398, 2516, 210, 8.8, 10.0, 20), ('farm', 158, 2338, 160, 11.0, 13.0, 21), ('cottage', 272, 2340, 190, 8.8, 10.4, 22),
    # still under it
    ('farm', 170, 2389, 176, 11.8, 14.5, 31), ('cottage', 198, 2388, 190, 9.2, 10.4, 32), ('farm', 225, 2399, 184, 11.4, 14.0, 33), ('cottage', 246, 2418, 200, 8.8, 10.0, 34), ('barn', 147, 2414, 168, 12.0, 15.0, 35), ('farm', 181, 2421, 182, 11.2, 13.5, 36), ('cottage', 208, 2427, 172, 9.0, 10.4, 37),
    ('farm', 236, 2443, 190, 11.4, 13.5, 38), ('cottage', 265, 2446, 204, 9.0, 10.4, 39), ('cottage', 160, 2448, 176, 9.0, 10.2, 40), ('farm', 190, 2459, 184, 11.0, 13.5, 41), ('barn', 222, 2475, 176, 12.0, 15.0, 42), ('cottage', 253, 2486, 192, 9.0, 10.4, 43), ('farm', 286, 2484, 200, 11.0, 13.0, 44),
    ('cottage', 142, 2482, 180, 8.8, 10.0, 45), ('cottage', 175, 2497, 186, 9.0, 10.2, 46), ('farm', 206, 2510, 180, 11.0, 13.0, 47), ('shed', 214, 2412, 180, 4.6, 5.6, 48), ('cottage', 241, 2522, 190, 8.8, 10.2, 49), ('cottage', 318, 2512, 205, 9.0, 10.2, 50), ('farm', 120, 2386, 172, 11.2, 13.5, 51),
]
NAVE = 78.      # direction from the tower along the nave
PADS = [(k, x, y, f, w, l) for k, x, y, f, w, l, s in PLAN] + [('church', CHURCH[0] + 10.2 * np.sin(np.radians(NAVE)), CHURCH[1] + 10.2 * np.cos(np.radians(NAVE)), NAVE + 180, 13., 30.)]
LANES = [([(128, 2190), (150, 2235), (176, 2285), (200, 2330), (208, 2350), (233, 2368), (246, 2376), (276, 2378), (296, 2388), (306, 2402), (322, 2422), (346, 2446), (356, 2474), (362, 2520), (376, 2590)], 2.0), ([(233, 2368), (212, 2374), (186, 2373), (156, 2370), (110, 2362), (60, 2352)], 1.7), ([(212, 2374), (212, 2394), (196, 2406), (198, 2440), (206, 2470), (204, 2492), (222, 2530), (240, 2590)], 1.6),
         ([(276, 2378), (262, 2360), (262, 2336), (290, 2320), (350, 2300), (440, 2290)], 1.6), ([(322, 2422), (352, 2424), (400, 2440), (450, 2450)], 1.5), ([(198, 2440), (226, 2430), (252, 2432), (276, 2462), (300, 2500)], 1.4)]
FENCES = [[(141, 2222), (164, 2272), (188, 2322)], [(198, 2322), (205, 2340)], [(222, 2342), (240, 2338)], [(268, 2356), (270, 2330)], [(170, 2366), (140, 2360), (104, 2353)], [(330, 2424), (356, 2452)], [(300, 2380), (330, 2392), (360, 2400)], [(210, 2378), (224, 2380), (240, 2384)]]
LANTERNS = [(236.5, 2366.5), (270, 2381.5), (300, 2391.5), (330.5, 2427.5), (357.5, 2462), (188, 2370.6)]


def turn(face): a = np.pi - np.radians(face); return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]])


class Kit:
    """Collects quads by material. Every quad has its own four points, so edges stay crisp; snow comes as soft grids."""
    def __init__(s): s.P, s.UV, s.T, s.G, s.lights, s.smoke, s.tone, s.R, s.o = [[] for _ in NAMES], [[] for _ in NAMES], [[] for _ in NAMES], [], [], [], .5, np.eye(3), np.zeros(3)
    def at(s, p, face, tone): s.o = np.asarray(p, float); s.R = turn(face); s.tone = tone
    def w(s, p): return np.asarray(p, float) @ s.R.T + s.o
    def quads(s, m, P, UV=None, tone=None):
        P = np.asarray(P, float).reshape(-1, 4, 3); UV = np.zeros((len(P), 4, 2)) if UV is None else np.asarray(UV, float).reshape(-1, 4, 2); s.P[m].append(s.w(P)); s.UV[m].append(UV); s.T[m].append(np.full((len(P), 4), s.tone if tone is None else tone))
    def tri(s, m, a, b, c, tone=None):
        a, b, c = (np.asarray(v, float) for v in (a, b, c)); g = (a + b + c) / 3; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2; P = np.array([(a, ab, g, ca), (b, bc, g, ab), (c, ca, g, bc)]); h = (b - a) / np.linalg.norm(b - a); s.quads(m, P, np.stack([P @ h, P[..., 2]], -1), tone)
    def box(s, m, c, size, ax=None, faces='xXyYzZ', tone=None):
        A = np.eye(3) if ax is None else np.asarray(ax, float); h = np.asarray(size, float) / 2; c = np.asarray(c, float); P, U = [], []
        for name in faces:
            i = 'xyz'.index(name.lower()); sg = 1 if name.isupper() else -1; j, k = (i + 1) % 3, (i + 2) % 3; q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q = q if sg > 0 else q[::-1]; p = np.array([c + sg * h[i] * A[i] + a * h[j] * A[j] + b * h[k] * A[k] for a, b in q]); P.append(p); u, v = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[i]; U.append(np.stack([p @ A[u], p @ A[v]], -1))
        s.quads(m, P, U, tone)
    def grid(s, P, m=SNOW): P = s.w(P); s.G.append((m, P, s.tone))


def edge(x, r): return np.sqrt(np.clip(1 - (1 - np.clip(x / r, 0, 1))**2, 0, 1))
def stops(half, step, first=(0, .03, .08, .16, .28, .45)): a = np.array([f for f in first if f < half * .8]); n = max(2, int((half - a[-1]) / step)); r = np.r_[a[:-1], np.linspace(a[-1], half, n)] - half; return np.r_[r, -r[::-1][1:]]


def snow_on(k, zr, p, half, l2, T, holes=(), seed=1, slip=0.):
    """The blanket on a roof: thick, rounded at its edges, a little uneven, melted round the chimney."""
    from noise import fbm
    A = half / np.cos(p); a, y = stops(A + .10, .34), stops(l2 + .06, .38); a, y = np.meshgrid(a, y, indexing='ij'); s = np.sign(a) + (a == 0); n_ = lambda w, sd: fbm((a + 31 * seed).astype(np.float32), (y + 17 * seed).astype(np.float32), w, 3, 700 + sd)
    t = T * edge(A + .10 - np.abs(a), .42) * edge(l2 + .06 - np.abs(y), .36) * (1 + .20 * n_(5., 0) + .10 * n_(1.3, 1))
    if slip: t = t * np.clip(1 - 1.0 * np.clip((n_(6.5, 2) + slip - .1) / .10, 0, 1), .0, 1)
    for hx, hy, hr in holes: t = t * np.clip((np.hypot((a * np.cos(p) - hx), y - hy) - hr) / .55, 0, 1)**.5
    nx, nz = s * np.sin(p) * np.clip(np.abs(a) / .5, 0, 1), np.cos(p) + 0 * a; q = np.hypot(nx, nz); nx, nz = nx / q, nz / q; out = np.clip(1 - (A + .10 - np.abs(a)) / .5, 0, 1) * t * .35
    X = np.dstack([a * np.cos(p) + nx * t + s * out, y, zr - np.abs(a) * np.sin(p) + nz * t - .30 * T * np.exp(-(a / .55)**2) - .30 * out]); k.grid(X)


def window(k, c, u, n, w, h, lit, shutters=True, g=None, frame=WHITE, cross=True):
    """One window on a wall: frame, bars, sill with snow, shutters, and the room behind it."""
    c, u, n = (np.asarray(v, float) for v in (c, u, n)); up = np.array([0, 0, 1.]); ax = (u, np.cross(up, u), up); ax = (u, n, up) if np.dot(np.cross(u, n), up) > 0 else (-u, n, up); g = g or np.random.default_rng(1)
    q = c + n * .03; p = np.array([q - u * w / 2 - up * h / 2, q + u * w / 2 - up * h / 2, q + u * w / 2 + up * h / 2, q - u * w / 2 + up * h / 2]); p = p if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), n) > 0 else p[[1, 0, 3, 2]]; k.quads(LIT if lit else DARK, p, [(0, 0), (1, 0), (1, 1), (0, 1)], tone=lit if lit else g.random())
    if lit: k.lights.append(np.r_[k.w(c + n * .12), k.R @ n, w * h * lit])
    for s in (-1, 1): k.box(frame, c + u * s * (w / 2 + .03) + n * .05, (.09, .12, h + .16), ax); k.box(frame, c + up * s * (h / 2 + .03) + n * .05, (w + .14, .12, .09), ax)
    if cross: k.box(frame, c + n * .06, (.055, .06, h), ax); k.box(frame, c + up * h * .16 + n * .06, (w, .05, .045), ax)
    k.box(frame, c - up * (h / 2 + .10) + n * .11, (w + .34, .24, .06), ax); k.box(SNOW, c - up * (h / 2 + .03) + n * .12, (w + .26, .20, .09), ax)
    if shutters:
        for s in (-1, 1): k.box(PAINT, c + u * s * (w / 2 + .09 + w * .26) + n * .05, (w * .50, .05, h + .06), ax); [k.box(PAINT, c + u * s * (w / 2 + .09 + w * .26) + up * z * h + n * .085, (w * .46, .03, .10), ax, tone=.98) for z in (-.32, .32)]


def lamp(k, c, bright=1.): c = np.asarray(c, float); k.box(LIT, c, (.20, .20, .28), tone=1.); k.box(IRON, c + [0, 0, .18], (.30, .30, .07)); k.lights.append(np.r_[k.w(c), 0, 0, 0, .32 * bright])


def chimney(k, x, y, top, roof_z, mat, g, fire=True):
    s = g.uniform(.72, .95); k.box(mat, (x, y, (roof_z - .8 + top) / 2), (s, s * .85, top - roof_z + .8)); k.box(STONE, (x, y, top + .05), (s + .22, s * .85 + .22, .12))
    for a in (-1, 1):
        for b in (-1, 1): k.box(STONE, (x + a * s * .38, y + b * s * .32, top + .24), (.12, .12, .28))
    k.box(STONE, (x, y, top + .42), (s + .26, s * .85 + .26, .09)); u, v = np.meshgrid(stops((s + .2) / 2, .2, (0, .04, .12)), stops((s * .85 + .2) / 2, .2, (0, .04, .12)), indexing='ij'); k.grid(np.dstack([x + u, y + v, top + .47 + .26 * edge((s + .2) / 2 - np.abs(u), .22) * edge((s * .85 + .2) / 2 - np.abs(v), .22)]))
    if fire: k.smoke.append(np.r_[k.w((x, y, top + .35)), g.uniform(.75, 1.2)])


def logs(k, x0, y, n, rows, g, dirx=1):
    """Firewood under the eave, stacked with the cut ends outwards."""
    a = np.arange(6) * np.pi / 3
    for j in range(rows):
        for i in range(n - j % 2):
            r = g.uniform(.10, .15); cx = 0; cy = y + (i + .5 * (j % 2)) * .29 + g.normal(0, .012); cz = .16 + j * .245 + g.normal(0, .01); x1 = x0 + dirx * g.uniform(.92, 1.04); P = np.stack([np.zeros(6), cy + r * np.cos(a), cz + r * np.sin(a)], 1); A, B = P + [x0, 0, 0], P + [x1, 0, 0]; t = g.uniform(.2, 1)
            k.quads(WOOD, [(A[q], A[(q + 1) % 6], B[(q + 1) % 6], B[q]) for q in range(6)], tone=t); e = B; k.quads(BOARD, [(e[0], e[1], e[2], e[3]), (e[0], e[3], e[4], e[5])], [[(0, 0)] * 4] * 2, tone=t)


def shell(k, w, l, H, zr, p, base, h1, upper, wide=.10):
    """Walls: a plastered or stone floor below, timber above, gables at both ends."""
    k.box(STONE, (0, 0, -1.3), (w + .16, l + .16, 3.4)); k.box(base, (0, 0, h1 / 2 + .3), (w, l, h1 - .4 + .8)); W2, L2 = w / 2 + wide, l / 2 + wide; k.box(WOOD, (0, 0, h1 + .10), (w + .36, l + .36, .26))
    k.box(upper, (0, 0, (h1 + H) / 2), (2 * W2, 2 * L2, H - h1))
    for s in (-1, 1): a, b, c = np.array([-W2, s * L2, H]), np.array([W2, s * L2, H]), np.array([0, s * L2, H + W2 * np.tan(p)]); k.tri(upper, *((a, b, c) if s < 0 else (b, a, c)))


def roof(k, w, l, H, p, eave, over, T, g, holes=(), slip=0., ice=True):
    half = w / 2 + eave; zr = H + w / 2 * np.tan(p) + .10; l2 = l / 2 + over; Ld = half / np.cos(p); th = .24
    for s in (-1, 1):
        d, n = np.array([s * np.cos(p), 0, -np.sin(p)]), np.array([s * np.sin(p), 0, np.cos(p)]); y = np.array([0, s, 0.]); c = np.array([0, 0, zr]) + d * Ld / 2; k.box(SHINGLE, c + n * th / 2, (Ld, 2 * l2, th), (d, y, n)); k.box(BOARD, c - n * .03, (Ld - .04, 2 * l2 - .06, .06), (d, y, n), faces='zxXyY', tone=.2)
        for e in (-1, 1): k.box(BOARD, c + n * .02 + np.array([0, e * (l2 + .03), 0]), (Ld + .05, .06, .40), (d, y, n), tone=.35)
        k.box(BOARD, np.array([s * (half + .02), 0, zr - half * np.tan(p) + .06]), (.05, 2 * l2, .26), tone=.35)
        for f in (.03, .52, .97):                                                   # purlins that carry the overhang
            q = np.array([0, 0, zr - .22]) + d * (w / 2 / np.cos(p)) * f
            for e in (-1, 1): k.box(WOOD, q + np.array([0, e * (l / 2 + over / 2), 0]), (.20, over + .3, .26))
        if ice:
            m = int(2 * l2 / .27); yy = np.linspace(-l2 + .1, l2 - .1, m) + g.normal(0, .06, m); ln = np.clip(g.exponential(.26, m), .06, 1.0) * (g.random(m) < .8); x = s * (half + .10); z = zr - half * np.tan(p) - .02
            for yy_, L in zip(yy, ln):
                if L > .05: r = .028 + .03 * L; a, b = np.array([(-r, -r), (r, -r), (r, r), (-r, r)]), .12; top = np.c_[a + [x, yy_], np.full(4, z)]; tip = np.c_[a * b + [x, yy_], np.full(4, z - L)]; k.quads(ICE, [(tip[i], tip[(i + 1) % 4], top[(i + 1) % 4], top[i]) for i in range(4)])
    snow_on(k, zr + th / np.cos(p), p, half, l2, T, holes, int(g.integers(1, 999)), slip); return zr


def along(n, half, margin=1.1): return np.linspace(-half + margin, half - margin, n) if n > 1 else np.zeros(1)


def house(k, kind, w, l, g, glow):
    """glow: how many of the rooms have a light on."""
    sty = dict(farm=(2.7, 2.5, 25, 1.25, 1.35), cottage=(2.5, 1.5, 36, .75, .75), inn=(3.0, 5.0, 27, 1.3, 1.4))[kind]; h1, h2, pd, eave, over = sty; H = h1 + h2; p = np.radians(pd + g.uniform(-2, 2)); base = STONE if g.random() < .2 else PLASTER; upper = WOOD if kind != 'cottage' or g.random() < .6 else PLASTER; X, Y = np.array([1., 0, 0]), np.array([0, 1., 0]); lit = lambda: (g.uniform(.65, 1.25) if g.random() < glow else 0)
    cx, cy = (g.choice([-1, 1]) * w * .13, l * g.uniform(-.05, .24)); T = g.uniform(.42, .62); shell(k, w, l, H, 0, p, base, h1, upper); zr = roof(k, w, l, H, p, eave, over, T, g, [(cx, cy, .62)]); k.tone = g.random(); chimney(k, cx, cy, zr + g.uniform(1.15, 1.6), zr - abs(cx) * np.tan(p), base if g.random() < .5 else STONE, g, fire=True)
    ww, wh = (1.02, 1.22) if kind != 'cottage' else (.95, 1.12); n = max(2, int(w // 2.7)); wide = .10
    # front gable
    door = 0 if kind != 'cottage' else g.choice([-1, 1]) * w * .22
    for x in along(n + (n % 2 == 0), w / 2, 1.35):
        if abs(x - door) > 1.2: window(k, (x, -l / 2, 1.55), X, -Y, ww, wh, lit(), True, g)
    k.box(BOARD, (door, -l / 2 - .05, 1.15), (1.15, .10, 2.15), tone=.1); [k.box(WHITE, (door + s * .64, -l / 2 - .07, 1.2), (.12, .16, 2.3)) for s in (-1, 1)]; k.box(WHITE, (door, -l / 2 - .07, 2.31), (1.40, .16, .12)); k.box(STONE, (door, -l / 2 - .7, -.02), (1.9, 1.3, .22)); k.box(STONE, (door, -l / 2 - 1.4, -.14), (2.1, .5, .22)); lamp(k, (door + .95, -l / 2 - .22, 2.25))
    floors = [h1 + 1.35] if kind != 'inn' else [h1 + 1.35, h1 + 3.85]
    if kind != 'cottage':
        for zf in floors:
            m = n + (n % 2 == 0)
            for x in along(m, w / 2, 1.35): window(k, (x, -l / 2 - wide, zf if abs(x) > .2 else zf - .15), X, -Y, ww if abs(x) > .2 else 1.05, wh if abs(x) > .2 else 1.55, lit(), abs(x) > .2, g)
            z0 = zf - 1.05; dp = min(1.15, over - .12); bw = w - .7; yb = -l / 2 - wide - dp; k.box(BOARD, (0, -l / 2 - wide - dp / 2, z0), (bw, dp, .14), tone=.3); k.box(BOARD, (0, yb + .05, z0 + .98), (bw, .12, .09), tone=.4); k.box(BOARD, (0, yb + .05, z0 + .22), (bw, .06, .08), tone=.4); k.box(SNOW, (0, yb + .05, z0 + 1.06), (bw, .13, .08))
            for x in np.arange(-bw / 2 + .1, bw / 2, .225): k.box(BOARD, (x, yb + .05, z0 + .58), (.165, .035, .74), tone=.25 + .2 * g.random())
            for x in (-bw / 2 + .06, 0, bw / 2 - .06):
                if x or kind == 'inn': k.box(WOOD, (x, yb + .06, (z0 + min(H, zf + 1.4)) / 2 + .1), (.14, .14, min(H, zf + 1.4) - z0 + .3))
        window(k, (0, -l / 2 - wide, H + w * np.tan(p) * .17), X, -Y, .85, .85, lit(), False, g)
    else: window(k, (0, -l / 2 - wide, H + w * np.tan(p) * .15), X, -Y, .95, 1.05, lit(), True, g)
    # long sides and the back
    m = max(2, int(l // 3.4))
    for s in (-1, 1):
        for y in along(m, l / 2, 1.8): window(k, (s * w / 2, y, 1.55), Y, X * s, ww, wh, lit(), True, g)
        if kind != 'cottage':
            for zf in floors: [window(k, (s * (w / 2 + wide), y, zf), Y, X * s, ww * .92, wh * .92, lit(), g.random() < .5, g) for y in along(m, l / 2, 1.8)]
        for x in (s * w * .24,): window(k, (x, l / 2, 1.55), X, Y, ww, wh, lit(), True, g)
    if g.random() < .7: s = g.choice([-1, 1]); logs(k, s * (w / 2 + .06), -l * .42, int(l * .26 / .29), 5, g, s)


def barn(k, w, l, g, glow):
    H, p = 4.4, np.radians(27 + g.uniform(-2, 2)); shell(k, w, l, H, 0, p, STONE, 1.5, WOOD); roof(k, w, l, H, p, .95, 1.1, g.uniform(.45, .62), g); X, Y = np.array([1., 0, 0]), np.array([0, 1., 0]); k.box(BOARD, (0, -l / 2 - .13, 1.75), (3.4, .12, 3.3), tone=.05); k.box(WOOD, (0, -l / 2 - .20, 1.75), (.12, .06, 3.3))
    for s in (-1, 1): k.box(BOARD, (s * .85, -l / 2 - .20, 1.7), (.14, .05, 3.5), (np.array([np.cos(.5 * s), 0, np.sin(.5 * s)]), Y, np.array([-np.sin(.5 * s), 0, np.cos(.5 * s)])), tone=.5); window(k, (s * w * .36, -l / 2 - .1, 2.6), X, -Y, .7, .7, glow and g.uniform(.5, .9), False, g, BOARD)
    k.box(BOARD, (0, -l / 2 - .13, H + 1.1), (1.5, .08, 1.5), tone=.1); lamp(k, (2.1, -l / 2 - .3, 3.2))
    for y in along(3, l / 2, 2.6): [window(k, (s * (w / 2 + .1), y, 2.7), Y, X * s, .7, .6, 0, False, g, BOARD) for s in (-1, 1)]


def shed(k, w, l, g, glow): H, p = 2.3, np.radians(30); shell(k, w, l, H, 0, p, STONE, .5, WOOD); roof(k, w, l, H, p, .45, .5, g.uniform(.36, .5), g); k.box(BOARD, (0, -l / 2 - .12, 1.15), (1.2, .08, 1.9), tone=.1); window(k, (w * .3, -l / 2 - .1, 1.5), np.array([1., 0, 0]), np.array([0, -1., 0]), .5, .5, glow and .7, False, g, BOARD); logs(k, w / 2 + .1, -l * .4, 12, 6, g)


def arch(k, c, u, n, w, h, lit, frame=WHITE, bars=True, m=12):
    """A tall window with a round top."""
    c, u, n = (np.asarray(v, float) for v in (c, u, n)); up = np.array([0, 0, 1.]); r = w / 2; t = np.linspace(-1, 1, m + 1); top = h - r + r * np.sqrt(np.maximum(1 - t * t, 0)); q = c + n * .03; lo, hi = np.array([q + u * r * a for a in t]), np.array([q + u * r * a + up * b for a, b in zip(t, top)]); flip = np.dot(np.cross(u, up), n) < 0
    k.quads(LIT if lit else DARK, [(lo[i], lo[i + 1], hi[i + 1], hi[i]) if not flip else (lo[i + 1], lo[i], hi[i], hi[i + 1]) for i in range(m)], [[((t[i] + 1) / 2, 0), ((t[i + 1] + 1) / 2, 0), ((t[i + 1] + 1) / 2, top[i + 1] / h), ((t[i] + 1) / 2, top[i] / h)] for i in range(m)], tone=lit or .5)
    if lit: k.lights.append(np.r_[k.w(c + n * .2 + up * h * .45), k.R @ n, w * h * .8 * lit])
    a = np.linspace(0, np.pi, 11); path = [q - u * (r + .07)] + [q + u * -np.cos(b) * (r + .07) + up * (h - r + np.sin(b) * (r + .07)) for b in a] + [q + u * (r + .07)]
    for p0, p1 in zip(path[:-1], path[1:]): d = p1 - p0; L = np.linalg.norm(d); d /= L; k.box(frame, (p0 + p1) / 2 + n * .05, (L + .08, .16, .17), (d, n, np.cross(d, n)))
    k.box(STONE, c - up * .08 + n * .12, (w + .5, .34, .14), (u, n, np.cross(u, n))); k.box(SNOW, c + up * .02 + n * .13, (w + .34, .24, .10), (u, n, np.cross(u, n)))
    if bars: k.box(IRON, c + up * h * .45 + n * .05, (.05, .05, h * .86), (u, n, np.cross(u, n))); [k.box(IRON, c + up * h * f + n * .05, (w * .96, .05, .04), (u, n, np.cross(u, n))) for f in (.2, .42, .64)]


def ribbon(k, m, A, B, th, X, Z, N, o, tone=None):
    """A flat piece of sheet metal between two edges, drawn in the plane of X and Z."""
    A, B = (np.asarray(v, float) for v in (A, B)); f = lambda P, s: o + P[:, :1] * X + P[:, 1:] * Z + N * s * th / 2; a, b, c, d = f(A, 1), f(B, 1), f(A, -1), f(B, -1); n = len(A); q = []
    for i in range(n - 1): q += [(a[i], a[i + 1], b[i + 1], b[i]), (c[i + 1], c[i], d[i], d[i + 1]), (a[i + 1], a[i], c[i], c[i + 1]), (b[i], b[i + 1], d[i + 1], d[i])]
    q += [(a[0], b[0], d[0], c[0]), (b[-1], a[-1], c[-1], d[-1])]; k.quads(m, q, tone=tone)


VANE = dict(z=36.1, look=119.8, tail=(-1.62, 1.55))       # height of the arrow above the pad, direction the cock looks, where the hem is caught in its tail


def cock(k, o, X):
    """The weathercock: sheet metal, about three metres from beak to tail."""
    X = np.asarray(X, float); Z = np.array([0, 0, 1.]); N = np.cross(X, Z); sm = lambda p, n=26: smooth_poly(np.c_[np.array(p, float), np.zeros(len(p))], .04)[:, :2]; even = lambda P, n: np.column_stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(P)), P[:, i]) for i in (0, 1)]); R = lambda A, B, th=.09, n=24: ribbon(k, GOLD, even(sm(A), n), even(sm(B), n), th, X, Z, N, o)
    R([(-.82, 1.22), (-.45, 1.36), (.05, 1.30), (.42, 1.42), (.62, 1.78), (.70, 2.06), (.82, 2.14)], [(-.82, 1.20), (-.55, .78), (-.10, .56), (.38, .62), (.76, .98), (.92, 1.52), (1.00, 2.02)], .13)          # body, breast, neck
    R([(.70, 2.02), (.74, 2.20), (.90, 2.26), (1.04, 2.18), (1.10, 2.06)], [(.70, 1.98), (.80, 1.88), (.92, 1.86), (1.04, 1.94), (1.10, 2.05)], .14)                                                   # head
    R([(1.05, 2.12), (1.20, 2.08), (1.36, 2.00)], [(1.05, 1.98), (1.20, 1.98), (1.36, 1.99)], .08, 6); R([(.98, 1.92), (1.05, 1.80), (1.02, 1.68)], [(1.08, 1.94), (1.14, 1.80), (1.05, 1.68)], .06, 6)          # beak, wattle
    for a, h in ((.70, .20), (.84, .27), (.98, .22)): R([(a - .08, 2.16), (a - .05, 2.24 + h * .6), (a + .03, 2.22 + h)], [(a + .09, 2.16), (a + .09, 2.26), (a + .05, 2.22 + h)], .07, 6)                    # comb
    for (x1, z1), (x2, z2), wd in (((-1.02, 2.10), (-1.52, 2.32), .17), ((-1.22, 1.94), (-1.80, 1.86), .17), ((-1.16, 1.66), (-1.70, 1.36), .16), ((-1.00, 1.42), (-1.40, .98), .14), ((-.86, 2.16), (-1.12, 2.62), .15)):         # sickle feathers
        t = np.linspace(0, 1, 22)[:, None]; P0, P1, P2 = np.array([-.62, 1.20]), np.array([x1, z1]), np.array([x2, z2]); C = (1 - t)**2 * P0 + 2 * t * (1 - t) * P1 + t * t * P2; d = np.gradient(C, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); e = np.c_[-d[:, 1], d[:, 0]] * (wd * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1))**.7); ribbon(k, GOLD, C + e, C - e, .06, X, Z, N, o)
    for a in (-.06, .20): R([(a - .04, .66), (a - .03, .3), (a - .04, .02)], [(a + .05, .66), (a + .04, .3), (a + .05, .02)], .08, 5)
    R([(-1.75, .05), (0, .05), (1.55, .05)], [(-1.75, -.05), (0, -.05), (1.55, -.05)], .10, 5); R([(1.50, .22), (1.75, .11), (2.02, .01)], [(1.50, -.22), (1.75, -.11), (2.02, -.01)], .08, 6); R([(-1.95, .24), (-1.7, .22), (-1.45, .04)], [(-1.95, -.24), (-1.7, -.22), (-1.45, -.04)], .07, 6)


def round_(k, m, rings, sides, tone=None, cap=False):
    """Turned shapes: rings of (radius, height) round the middle."""
    a = np.arange(sides) * 2 * np.pi / sides + np.pi / sides; P = np.array([[(r * np.cos(b), r * np.sin(b), z) for b in a] for r, z in rings]); k.quads(m, [(P[i, j], P[i, (j + 1) % sides], P[i + 1, (j + 1) % sides], P[i + 1, j]) for i in range(len(rings) - 1) for j in range(sides)], [[(j * .9, rings[i][1]), ((j + 1) * .9, rings[i][1]), ((j + 1) * .9, rings[i + 1][1]), (j * .9, rings[i + 1][1])] for i in range(len(rings) - 1) for j in range(sides)], tone)


def church(k, g):
    """Tower at the origin, nave behind it (+y), all in the local frame of the front."""
    S = 6.2; h = S / 2; X, Y, Z = np.eye(3); k.tone = .9; HB = 17.6
    k.box(STONE, (0, 0, -.9), (S + .5, S + .5, 3.0)); k.box(PLASTER, (0, 0, HB / 2 + .2), (S, S, HB - .4))
    for a in (-1, 1):
        for b in (-1, 1):                                                         # corner stones, long and short in turn
            for i in range(26): s = .62 if i % 2 else .40; q = .62 if not i % 2 else .40; k.box(STONE, (a * (h + .03 - s / 2), b * (h + .03 - q / 2), .9 + i * .64), (s, q, .58), tone=.75)
    for z in (6.4, 12.3): k.box(STONE, (0, 0, z), (S + .34, S + .34, .26), tone=.75); k.box(SNOW, (0, 0, z + .18), (S + .30, S + .30, .12))
    k.box(STONE, (0, 0, HB), (S + .5, S + .5, .32), tone=.75)
    for n, u in ((-Y, X), (Y, X), (X, Y), (-X, Y)):
        o = n * h; [arch(k, o + u * s * .85 + Z * 13.1, u, n, 1.05, 2.7, .42, STONE, False) for s in (-1, 1)]; [k.box(WOOD, o + u * s * .85 + n * .02 + Z * (13.3 + .28 * i), (1.0, .14, .05), (u, n, np.cross(u, n))) for s in (-1, 1) for i in range(8)]
        c = o + Z * 11.0; r = 1.02; a = np.linspace(0, 2 * np.pi, 33); D = lambda q, d: np.array([c + n * d + u * q * np.cos(b) + Z * q * np.sin(b) for b in a]); e, f = D(r, .10), D(r * .02, .10); fl = np.dot(np.cross(u, Z), n) < 0; k.quads(WHITE, [(f[i], e[i], e[i + 1], f[i + 1]) if not fl else (f[i + 1], e[i + 1], e[i], f[i]) for i in range(32)]); e2 = D(r + .16, .13); e3 = D(r, .13); k.quads(GOLD, [(e3[i], e2[i], e2[i + 1], e3[i + 1]) if not fl else (e3[i + 1], e2[i + 1], e2[i], e3[i]) for i in range(32)])
        for b in range(12): t = b * np.pi / 6; k.box(IRON, c + n * .12 + (u * np.sin(t) + Z * np.cos(t)) * r * .84, (.06, .03, .20), (np.cross(n, u * np.sin(t) + Z * np.cos(t)), n, u * np.sin(t) + Z * np.cos(t)))
        for t, L, wd in ((np.radians(146), .52, .10), (np.radians(312), .82, .07)): d = (u if not fl else -u) * np.sin(t) + Z * np.cos(t); k.box(IRON, c + n * .14 + d * L * .42, (wd, .03, L), (np.cross(n, d), n, d))      # ten to five
        arch(k, o + Z * 7.4, u, n, .75, 1.9, .55 if n @ Y <= 0 else 0, STONE, True) if n @ Y < .5 else None
        gp = [o - u * (h + .12) + Z * HB, o + u * (h + .12) + Z * HB, o + Z * (HB + 3.5)]; k.tri(PLASTER, *(gp if np.dot(np.cross(gp[1] - gp[0], gp[2] - gp[0]), n) > 0 else (gp[1], gp[0], gp[2]))); inner = Z * (HB + 3.5) + n * .3
        for s in (-1, 1): cn = o + u * s * (h + .35) + n * .3 + Z * (HB - .25); tp = o + n * .3 + Z * (HB + 3.68); k.tri(SHINGLE, *((cn, tp, inner) if s * (1 if not fl else -1) < 0 else (tp, cn, inner))); d = tp - cn; L = np.linalg.norm(d); d /= L; k.box(BOARD, (cn + tp) / 2 - n * .02, (L, .10, .24), (d, n, np.cross(d, n)), tone=.2); k.box(SNOW, (cn + tp) / 2 - n * .12 + Z * .17, (L * .96, .34, .13), (d, n, np.cross(d, n)))
    round_(k, SHINGLE, [(3.28, HB - .1), (2.98, HB + 1.2), (2.60, HB + 3.2), (2.12, HB + 5.8), (1.50, HB + 9.2), (.92, HB + 12.4), (.40, HB + 15.2), (.10, HB + 16.9)], 8, tone=.9); round_(k, GOLD, [(.05, 34.25), (.24, 34.36), (.34, 34.62), (.24, 34.88), (.05, 35.0)], 12); k.box(IRON, (0, 0, 35.9), (.09, .09, 3.4))
    for q in (X, Y): k.box(IRON, (0, 0, 35.35), (1.9, .05, .05), (q, np.cross(Z, q), Z)); [round_at(k, GOLD, q * s * .95 + Z * 35.35, .09) for s in (-1, 1)]
    # porch
    k.tone = .2; k.box(PLASTER, (0, -h - 1.0, 1.7), (3.4, 2.0, 3.6)); arch(k, np.array([0, -h - 2.0, .35]), X, -Y, 1.5, 2.6, .5, STONE, True); p = np.radians(45)
    k.o, o_ = k.w((0, -h - 1.1, 0)), k.o; roof(k, 3.4, 1.8, 3.4, p, .35, .45, .34, g, ice=False); k.o = o_; lamp(k, (1.35, -h - 2.2, 2.6), 1.6)
    # nave
    w, l, H, p = 10., 20., 6.6, np.radians(50); k.o, o_ = k.w((0, h + l / 2, 0)), k.o; k.box(STONE, (0, 0, -.9), (w + .4, l + .4, 3.0)); k.box(PLASTER, (0, 0, H / 2 + .2), (w, l, H - .4)); k.box(STONE, (0, 0, H - .1), (w + .3, l + .3, .26), tone=.75)
    for s in (-1, 1): a, b, c = np.array([-w / 2, s * l / 2, H]), np.array([w / 2, s * l / 2, H]), np.array([0, s * l / 2, H + w / 2 * np.tan(p)]); k.tri(PLASTER, *((a, b, c) if s < 0 else (b, a, c)))
    roof(k, w, l, H, p, .55, .35, .34, g, slip=.12)
    for s in (-1, 1):
        for y in np.linspace(-l / 2 + 2.6, l / 2 - 2.6, 4): arch(k, np.array([s * w / 2, y, 1.7]), Y, X * s, 1.35, 3.7, g.uniform(.85, 1.15), STONE)
        for y in np.linspace(-l / 2 + .3, l / 2 - .3, 5): k.box(STONE, (s * (w / 2 + .35), y, 2.3), (.9, .7, 5.0), tone=.8); k.box(SNOW, (s * (w / 2 + .36), y, 4.88), (.86, .66, .2))
    k.o, o__ = k.w((0, l / 2, 0)), k.o; a = np.linspace(0, np.pi, 6); R_ = 4.2; P = np.array([(R_ * np.cos(b), R_ * np.sin(b), 0) for b in a])            # apse
    for i in range(5):
        A_, B_ = P[i], P[i + 1]; k.quads(PLASTER, [(A_ - Z * 2, B_ - Z * 2, B_ + Z * 5.6, A_ + Z * 5.6)], [[(0, 0), (2.6, 0), (2.6, 7.6), (0, 7.6)]]); k.tri(SNOW, A_ * 1.1 + Z * 5.6, B_ * 1.1 + Z * 5.6, Z * 9.4); m = (A_ + B_) / 2; n = m / np.linalg.norm(m); u = np.cross(Z, n)
        if i in (1, 2, 3): arch(k, m + Z * 1.9, u, n, 1.0, 2.8, 1., STONE)
    k.o = o_


def round_at(k, m, c, r): o = k.o; k.o = k.w(c); round_(k, m, [(.01, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (.01, r)], 8); k.o = o


def fence(k, pts, ground, g):
    p = smooth_poly(np.c_[np.array(pts, float), np.zeros(len(pts))], .5)[:, :2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(L[-1] / 2.3)); q = np.column_stack([np.interp(np.linspace(0, L[-1], n), L, p[:, i]) for i in (0, 1)]); z = ground(q[:, 0], q[:, 1]); Q = np.c_[q, z]; k.tone = .3
    for c in Q: h = g.uniform(1.12, 1.3); k.box(WOOD, c + [0, 0, h / 2 - .3], (.13, .13, h + .6)); k.box(SNOW, c + [0, 0, h + .06], (.19, .19, .15))
    for a, b in zip(Q[:-1], Q[1:]):
        if g.random() < .06: continue
        d = b - a; l = np.linalg.norm(d); d /= l; n_ = np.cross([0, 0, 1.], d); n_ /= np.linalg.norm(n_)
        for z0 in (.52, .96): k.box(WOOD, (a + b) / 2 + [0, 0, z0 + g.normal(0, .02)] + n_ * .08, (l + .2, .05, .13), (d, n_, np.cross(d, n_)))
        k.box(SNOW, (a + b) / 2 + [0, 0, 1.05] + n_ * .08, (l, .08, .07), (d, n_, np.cross(d, n_)))


def lantern(k, c, g): k.tone = .5; c = np.asarray(c, float); k.box(IRON, c + [0, 0, 1.5], (.09, .09, 3.6)); k.box(IRON, c + [0, 0, .15], (.24, .24, .5)); k.box(LIT, c + [0, 0, 3.42], (.27, .27, .40), tone=1.25); k.box(IRON, c + [0, 0, 3.66], (.42, .42, .08)); k.box(SNOW, c + [0, 0, 3.75], (.38, .38, .13)); k.lights.append(np.r_[c + [0, 0, 3.4], 0, 0, 0, .95])


def rect_dist(x, y, cx, cy, face, w, l): a = np.pi - np.radians(face); u, v = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), -(x - cx) * np.sin(a) + (y - cy) * np.cos(a); dx, dy = np.abs(u) - w / 2, np.abs(v) - l / 2; return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0)


def lane_dist(x, y):
    """Distance from the middle of the nearest lane, minus its half width."""
    D = np.full(x.shape, 1e3, np.float32)
    for pts, w in LANES:
        p = smooth_poly(np.c_[np.array(pts, float), np.zeros(len(pts))], 5.)[:, :2]
        for a, b in zip(p[:-1], p[1:]): v = b - a; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1); D = np.minimum(D, np.hypot(x - a[0] - t * v[0], y - a[1] - t * v[1]) - w)
    return D


def build():
    import warp as wp; from land import land, heights
    t0 = time.time(); wp.config.quiet = True; wp.init(); L = land(); ground = lambda x, y: heights(L, np.asarray(x, float), np.asarray(y, float)); k = Kit(); pad = np.load(f'{DATA}/village_pads.npy'); own = []
    for i, (kind, x, y, face, w, l, seed) in enumerate(PLAN):
        g = np.random.default_rng(seed); n = [sum(len(a) for a in m) for m in k.P]; k.at((x, y, pad[i]), face, g.random()); glow = .74 if i < 16 else .62
        if kind == 'barn': barn(k, w, l, g, glow)
        elif kind == 'shed': shed(k, w, l, g, g.random() < .4)
        else: house(k, kind, w, l, g, glow)
    k.at((*CHURCH[:2], pad[-1]), NAVE + 180, .9); church(k, np.random.default_rng(1)); k.at((0, 0, 0), 180, .5); assert np.allclose(k.R, np.eye(3)); a = np.radians(VANE['look']); top = np.array([*CHURCH[:2], pad[-1] + VANE['z']]); cock(k, top, (np.sin(a), np.cos(a), 0.)); g = np.random.default_rng(9)
    for f in FENCES: fence(k, f, ground, g)
    for x, y in LANTERNS: lantern(k, (x, y, float(ground([x], [y])[0])), g)
    out = {}
    for m, name in enumerate(NAMES):
        V, F, U, T, n = [], [], [], [], 0
        if k.P[m]: P = np.concatenate(k.P[m]); V.append(P.reshape(-1, 3)); n = P.shape[0] * 4; F.append(np.arange(n).reshape(-1, 4)); U.append(np.concatenate(k.UV[m]).reshape(-1, 2)); T.append(np.concatenate(k.T[m]).ravel())
        for mm, P, tone in k.G:
            if mm != m: continue
            a, b = P.shape[:2]; q = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)[None]).ravel(); f = np.stack([q, q + b, q + b + 1, q + 1], 1); up = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[2]; f = f if up > 0 else f[:, ::-1]; V.append(P.reshape(-1, 3)); F.append(f + n); U.append(np.zeros((a * b, 2))); T.append(np.full(a * b, tone)); n += a * b
        if V: out[name + '_v'] = np.concatenate(V).astype(np.float32); out[name + '_f'] = np.concatenate(F).astype(np.int32); out[name + '_uv'] = np.concatenate(U).astype(np.float32); out[name + '_tone'] = np.concatenate(T).astype(np.float32)
    lights, smoke = np.array(k.lights), np.array(k.smoke); np.savez(f'{DATA}/village_meshes.npz', **out); X = np.array([np.sin(np.radians(VANE['look'])), np.cos(np.radians(VANE['look'])), 0]); np.savez(f'{DATA}/village_lights.npz', lights=lights, smoke=smoke, hook=top + X * VANE['tail'][0] + [0, 0, VANE['tail'][1]], vane=top)
    print(f"{len(PLAN)} houses, {sum(len(out[q]) for q in out if q.endswith('_f'))/1e3:.0f} k faces, {len(lights)} lights, {len(smoke)} chimneys with a fire, {time.time()-t0:.1f} s", flush=True)
    # the land with roofs, seen from above, for the cloth: the highest of 3 x 3 spots per cell
    solid = [(out[n + '_v'], out[n + '_f']) for n in NAMES if n + '_v' in out and n != 'ice']; V = np.concatenate([v for v, _ in solid]); o = np.cumsum([0] + [len(v) for v, _ in solid[:-1]]); F = np.concatenate([f + a for (_, f), a in zip(solid, o)]); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); mesh = wp.Mesh(points=wp.array(V, dtype=wp.vec3, device='cuda:0'), indices=wp.array(F.ravel().astype(np.int32), dtype=int, device='cuda:0'))
    x0, y0, d, nx, ny = grid('village'); z = np.load(f'{DATA}/village.npy').astype(np.float32); o = wp.array(z, dtype=float, device='cuda:0'); wp.launch(drop, (ny, nx), [mesh.id, x0, y0, d, o], device='cuda:0'); r = o.numpy(); np.save(f'{DATA}/roofs_village.npy', r); print(f'roofs up to {(r-z).max():.1f} m above the ground, {time.time()-t0:.1f} s', flush=True)


import warp as wp


@wp.kernel
def drop(m: wp.uint64, x0: float, y0: float, d: float, o: wp.array2d(dtype=float)):
    j, i = wp.tid(); z = o[j, i]
    for a in range(5):
        for b in range(5):
            q = wp.mesh_query_ray(m, wp.vec3(x0 + (float(i) + (float(a) + .5) * .2) * d, y0 + (float(j) + (float(b) + .5) * .2) * d, 200.), wp.vec3(0., 0., -1.), 200.)
            if q.result: z = wp.max(z, 200. - q.t)
    o[j, i] = z


@wp.kernel
def shine(m: wp.uint64, p: wp.array(dtype=wp.vec3), n: wp.array(dtype=wp.vec3), lp: wp.array(dtype=wp.vec3), ln: wp.array(dtype=wp.vec3), la: wp.array(dtype=float), o: wp.array(dtype=float)):
    """Light that windows and lanterns throw on a spot of snow."""
    i = wp.tid(); s = float(0.); a = p[i] + n[i] * .06
    for k in range(lp.shape[0]):
        d = lp[k] - a; r2 = wp.dot(d, d)
        if r2 > 1300. or r2 < .01: continue
        r = wp.sqrt(r2); u = d / r; c = wp.dot(u, n[i]); e = float(1.)
        if wp.length_sq(ln[k]) > .1: e = -wp.dot(u, ln[k])
        if c <= .0 or e <= .02: continue
        if wp.mesh_query_ray(m, a, u, r - .30).result: continue
        s = s + la[k] * e * c / (r2 + .35)
    o[i] = s


def glow(p, n):
    """For the finished land: how much warm light every point gets."""
    dev = 'cuda:0'; q = np.load(f'{DATA}/village_meshes.npz'); l = np.load(f'{DATA}/village_lights.npz')['lights'].astype(np.float32); solid = [(q[k + '_v'], q[k + '_f']) for k in NAMES if k + '_v' in q and k not in ('ice', 'lit', 'dark')]; V = np.concatenate([v for v, _ in solid]); o = np.cumsum([0] + [len(v) for v, _ in solid[:-1]]); F = np.concatenate([f + a for (_, f), a in zip(solid, o)]); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    m = wp.Mesh(points=wp.array(V, dtype=wp.vec3, device=dev), indices=wp.array(F.ravel().astype(np.int32), dtype=int, device=dev)); r = wp.zeros(len(p), dtype=float, device=dev); A = lambda a, t: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); wp.launch(shine, len(p), [m.id, A(p, wp.vec3), A(n, wp.vec3), A(l[:, :3], wp.vec3), A(l[:, 3:6], wp.vec3), A(l[:, 6], float), r], device=dev); return r.numpy()



def glow_map():
    """Warm light of the windows on every spot of the village ground."""
    x0, y0, d, nx, ny = grid('village'); z = np.load(f'{DATA}/village.npy').astype(np.float32); x, y = np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)); gy, gx = np.gradient(z, d); n = np.dstack([-gx, -gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    o = glow(np.dstack([x, y, z]).reshape(-1, 3), n.reshape(-1, 3)).reshape(ny, nx); np.save(f'{DATA}/village_glow.npy', o.astype(np.float32)); print(f'window light on the snow, brightest {o.max():.2f}, half a metre from a wall about {np.percentile(o[o>.01], 90):.2f}', flush=True)


def split_for(B, roof_over, shot):
    """Which walls and roofs are in daylight, which in the night, and which are cut by the hem."""
    q = np.load(f'{DATA}/village_meshes.npz'); n = dict(day=0, night=0, both=0); high = np.load(f'{DATA}/village_lights.npz')['vane'][2] - .6
    for m in NAMES:
        if m + '_v' not in q: continue
        V, F, uv, tone = (q[f'{m}_{k}'] for k in ('v', 'f', 'uv', 'tone'))
        if m == 'stone' and shot == 'village' and os.path.exists(f'{DATA}/village_trod.npz') and 'steps' in (tr := np.load(f'{DATA}/village_trod.npz')):          # the stones in front of the doors lie under the snow, not half in it
            from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components; e = np.vstack([F[:, [0, 1]], F[:, [1, 2]]]); part = connected_components(csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))), directed=False)[1]; _, part = np.unique(np.round(V, 3), axis=0, return_inverse=True)[1], part; V = V.copy(); sunk = 0
            for s_ in tr['steps']:
                far_ = np.full(part.max() + 1, 0.); np.maximum.at(far_, part, np.hypot(V[:, 0] - s_[0], V[:, 1] - s_[1])); low = (far_ < 2.3)[part]; V[low, 2] -= .17; sunk += len(np.unique(part[low]))
            print(f'{sunk} faces or stones in front of the doors sunk into the snow', flush=True)
        C = V[F]; S = np.concatenate([C, C.mean(1, keepdims=True), (C + np.roll(C, 1, 1)) / 2], 1); lit = (roof_over(S.reshape(-1, 3)) > 0).reshape(len(F), -1); a, b = lit.all(1), ~lit.any(1)
        if m in ('gold', 'iron'): up = C[..., 2].min(1) > high; a |= up & (shot != 'moon'); b &= ~up | (shot == 'moon')          # the cock catches the last light
        for name, pick in (('day', a), ('night', b), ('mixd', ~a & ~b), ('mixn', ~a & ~b)):
            f = F[pick]
            if not len(f): continue
            used = np.zeros(len(V), bool); used[f] = True; new = (np.cumsum(used) - 1).astype(np.int32); np.savez(f'{B}/vil_{name}_{m}.npz', v=V[used], f=new[f], wu=uv[used, 0], wv=uv[used, 1], tone=tone[used])
        n['day'] += a.sum(); n['night'] += b.sum(); n['both'] += (~a & ~b).sum()
    print(f"village: {n['day']/1e3:.0f} k faces in daylight, {n['night']/1e3:.0f} k in the night, {n['both']/1e3:.1f} k cut by the hem", flush=True)


if __name__ == '__main__': build(); glow_map()
