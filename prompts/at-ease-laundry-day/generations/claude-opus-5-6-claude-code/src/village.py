"""The village of At Ease, episode 1. World coordinates of SPEC.md, everything in the collection VILLAGE.

  blender -b --python-exit-code 1 -P src/village.py -- build            writes village/village.blend (no card needed)
  blender -b village/village.blend -P src/village.py -- check           clearances: camera path, machines, houses among each other
  blender -b village/village.blend -P src/village.py -- look <out> <views> [wet]

From another script:
  import village; village.build()
  village.wet(0..1)          one value (node group VIL_WET, may be keyed): stone darkens, puddles rise
  village.rain(0..1)         rough water in the storm (1), a mirror after it (0)
  village.shutters(0..1)     0 = open as they hang, 1 = all closed; each leaf has its own delay
  village.attic_door(0..1)   0 = shut, 1 = wide open
Objects to hang on other things: VIL_swing (Heron's barrel, origin on its axis), VIL_gunropes (Ox's barrel),
VIL_basket_hook (empty, where the pin basket hangs)."""
import math
import multiprocessing as mp
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import kit
import village_geo as G
import village_house as H
import village_mat as M
import village_props as Pr
from village_geo import Geo, blobs, box, cells, fbm, noise, plank, pole, rock, rotx, rotz, seeds_blue, smooth, stones, to_mesh, tube

ROOT = os.environ.get('ATEASE', '/work/atease')
SUN_AZ, SUN_EL = 222., 18.
Z0 = .10                                                          # floor of the houses
rad = math.radians

# ================================================================================================
# plan of the village
# ================================================================================================
#          model      x      y    turn   colour of the shutters
WOOD, GREEN, BLUE, GREY, OLIVE = (.115, .098, .080, 1), (.095, .125, .095, 1), (.105, .130, .142, 1), (.24, .24, .22, 1), (.12, .125, .080, 1)
HOUSES = [
    ('croft', -10.2, 13.6, 4, WOOD), ('house', -.2, 17.0, -5, GREEN), ('long', 1.4, 27.9, 4, GREY), ('chapel', -17.6, 21.6, -83, WOOD), ('farm', -30.5, 15.6, -9, BLUE),
    ('croft', -8.6, 33.2, 12, OLIVE), ('ell', -29.0, 31.8, -8, GREEN), ('tall', 10.6, 37.2, 6, WOOD), ('stable', -43.5, 25.0, 24, WOOD), ('croft', 24.5, 30.8, -9, BLUE),
    ('twin', 39.0, 28.5, -14, GREY), ('cottage', -47.6, 4.6, 82, WOOD), ('house', -15.5, 41.2, -4, OLIVE), ('dormer', 29.5, 40.8, 8, GREEN), ('halfhip', 47.8, 12.0, -92, WOOD),
    ('cottage', -13.2, -28.2, -7, WOOD), ('long', 4.4, -34.4, -4, BLUE), ('farm', 25.2, -32.6, 7, OLIVE), ('ell', 31.5, -10.6, 96, WOOD),
    ('croft', 17.6, -20.4, -77, GREY), ('barn', -37.8, -32.4, 9, WOOD), ('house', -43.6, -20.6, 79, BLUE), ('twin', 44.0, -29.0, 82, GREEN), ('stable', 45.6, -10.6, -112, WOOD),
    ('oven', 6.6, -24.2, -28, WOOD), ('shed', 23.4, 11.0, 6, OLIVE), ('cottage', -24.6, -4.4, 90, GREY), ('croft', -25.0, -36.0, 4, OLIVE),
]
LANES = [([(-12, -8), (-14.5, -13), (-14.2, -20.5), (-8, -23.2), (-4.2, -28), (-4.6, -42)], 1.5),
         ([(9, -7), (10.6, -13), (11.0, -22), (11.8, -29.5), (15.5, -36), (16, -42)], 1.5),
         ([(-13, 7.5), (-16.5, 9.6), (-22.6, 11.0), (-23.8, 21), (-22.4, 28), (-21.8, 46)], 1.4),
         ([(6, 7), (6.8, 13), (9.2, 21.8), (13.2, 28.5), (18, 34), (19.2, 47)], 1.4),
         ([(-14.5, -12), (-24, -14.2), (-34, -13.6), (-46, -13.2), (-58, -12)], 1.3),
         ([(11, -12.8), (21, -14.0), (24.5, -19), (34, -21.5), (45, -19), (58, -19)], 1.4),
         ([(-22.6, 11), (-24.5, 9.0), (-38, 9.6), (-49, 13), (-58, 15)], 1.3),
         ([(9.2, 21.8), (20, 25.6), (31, 23.5), (45, 20.5), (58, 22)], 1.3)]
# kitchen gardens: middle, size, turn, gate side
GARDENS = [(1.6, -14.2, 8.2, 6.2, -3, 'n'), (-8.3, -15.4, 7.4, 5.4, 7, 'e'), (-.7, -22.8, 5.4, 5.6, 4, 'w'), (-36.6, -4.6, 8.0, 4.6, 2, 'n'), (1.0, 11.0, 7.6, 3.6, -4, 'e'), (-36.9, 26.4, 3.6, 6.0, 4, 's'),
           (13.4, -26.6 + 9.6, .0, .0, 0, ''), (33.4, -26.2, 7.0, 5.6, 6, 'w'), (36.0, 36.6, .0, .0, 0, ''), (-9.6, 25.9, 5.4, 4.2, 6, 's'), (22.8, 37.0, 4.0, 5.2, 5, 'e'), (-33.0, -25.0, 7.4, 5.2, 8, 'e'), (43.6, 2.6, 5.6, 6.0, 0, 'w')]
GARDENS = [g for g in GARDENS if g[2] > 0]
TREE = (8.9, 10.2)
WELL = (-6.6, -5.9)
FRUIT = [(-3.2, -9.4, 1.0, 0), (6.9, -11.4, .92, 1), (-12.6, -10.4, .85, 2), (-8.2, -20.4, .9, 1), (-18.4, -17.0, .9, 0), (-1.6, -27.8, .95, 1), (9.4, -28.2, .9, 0), (17.2, -31.6, 1.0, 2), (-20.2, -30.8, .95, 1), (-31.6, -20.2, .9, 0), (5.6, -18.6, .8, 2),
         (-4.6, 10.4, .85, 0), (-17.0, 13.2, .8, 1), (-20.6, 15.2, 1.0, 2), (5.2, 21.6, 1.0, 1), (-12.4, 24.6, .95, 0), (-38.6, 14.4, 1.0, 0), (17.6, 29.6, .95, 2), (31.0, 32.6, 1.0, 1), (24.4, -24.4, 1.05, 0), (38.4, -24.2, .95, 1), (39.6, -2.6, 1.0, 2), (38.0, 20.2, .95, 0), (-53.0, 8.2, 1.0, 2), (-48.0, -11.0, .95, 1), (-33.4, 38.6, 1.0, 0), (0.6, 38.2, 1.0, 2), (46.6, 35.0, 1.05, 1)]
GREENS = [(-19.4, -9.4, 1.05, 3), (3.0, -29.4, .8, 4), (21.6, -25.4, 1.0, 4), (-1.6, 33.6, 1.1, 3), (23.2, 43.6, 1.15, 4), (-37.4, 36.0, 1.2, 3), (-27.4, 40.6, 1.1, 4), (33.6, -38.6, 1.1, 3), (40.6, 40.4, 1.2, 4), (-50.2, -26.0, 1.15, 3), (52.6, -22.6, 1.2, 4), (52.6, 30.6, 1.1, 3), (-10.6, -38.0, .9, 4), (35.0, 4.6, .0, 0)]
GREENS = [g for g in GREENS if g[2] > 0]
# things: name, x, y, turn, scale, z
THINGS = [
    ('well', *WELL, 24, 1, 0), ('trough', -13.4, 6.9, 96, 1, 0), ('cart', 9.6, -5.6, 158, 1, 0), ('bench', -1.0, 8.66, 176, 1, 0), ('bench', -11.6, 10.1, 184, 1, 0), ('bench', 12.6, -11.9, 92, .95, 0), ('bench', 7.0, 8.2, 38, 1, 0),
    ('henhouse', 4.2, -16.0, 170, 1, 0), ('logs_long', -8.1, 10.62, 184, 1, 0), ('logs', 21.62, -8.0, 90, 1, 0), ('logs_long', -31.2, 11.75, 171, 1, 0), ('logs', 1.6, 13.75, 175, 1, 0),
    ('barrel', -24.96 - .2, 11.0, 0, 1, 0), ('barrel', 3.75, 13.55, 0, 1, 0), ('barrel', 13.7, -4.05, 0, .95, 0), ('barrel_lid', 13.62, -11.25, 0, .95, 0), ('barrel_lid', -12.6, 10.75, 0, 1, 0), ('barrel_lid', -13.4, 10.72, 30, .9, 0),
    ('block', 6.6, -13.4, 40, 1, 0), ('block', 22.8, -5.4, 200, 1, 0), ('block', -34.6, 11.4, 20, 1, 0), ('tools', -14.0, 10.85, 4, 1, 0), ('table', -4.3, 12.0, 95, 1, 0), ('crate', -4.55, 13.15, 100, 1, 0), ('crate', -4.5, 13.1, 82, .95, .39), ('crate', 13.35, -6.95, 95, 1, 0),
    ('pot_a', .95, 13.85, 0, 1, 0), ('pot_b', 1.35, 13.75, 0, 1, 0), ('pot_c', -.95, 14.05, 0, 1, 0), ('pot_a', -9.15, 10.72, 0, 1, 0), ('pot_a', -11.35, 10.55, 0, .9, 0), ('pot_a', 13.72, -5.75, 0, .9, 0), ('pot_c', 13.72, -4.65, 0, .8, 0), ('pot_b', 13.74, -6.10, 0, 1, 0),
    ('hive', -39.6, -3.6, 10, 1, 0), ('hive', -40.4, -3.7, -6, 1, 0), ('hive', -41.2, -3.6, 4, 1, 0), ('hive', 21.4, 36.6, 170, 1, 0), ('hive', 22.2, 36.7, 186, 1, 0),
    ('yard_line', 3.0, 9.1 + 13.0, 8, 1, 0), ('yard_line', -7.4, -11.0, 6, 1, 0), ('yard_line', 8.6, -17.6, 82, 1, 0), ('yard_line', -3.6, -31.2 + 11.4, 60, .0, 0), ('yard_line', 27.6, 25.6, -12, 1, 0), ('yard_line', -38.4, 31.8, 30, 1, 0), ('yard_line', 33.0, -17.6, 12, 1, 0),
    ('hen_a', -3.4, -4.6, 30, 1, 0), ('hen_c', -2.7, -5.2, 200, 1, 0), ('hen_b', -4.3, -3.4, 120, 1, 0), ('hen_c', 3.6, -6.4, 260, 1, 0), ('hen_a', 4.4, -5.7, 20, .95, 0), ('hen_b', 7.4, 3.9, 310, 1, 0), ('hen_c', 6.7, 4.6, 80, 1, 0), ('hen_a', -9.2, 4.4, 170, 1, 0), ('hen_c', 2.2, 5.9, 140, 1, 0), ('hen_b', -1.8, -7.2, 330, 1, 0),
    ('bucket', -5.6, -5.2, 10, 1, 0), ('bucket', 12.3, -4.3, 50, 1, 0), ('bucket', -12.2, 6.0, 10, 1, 0),
]
THINGS = [t for t in THINGS if t[4] > 0]
WALLS = [((-16.7, -19.0), (-16.5, -15.2), .8), ((9.0, -13.2), (9.3, -20.6), .75), ((12.7, -14.6), (13.0, -24.6), .8), ((-25.0, -12.6), (-27.4, -12.45), .7), ((-36.4, -12.0), (-42.0, -11.7), .7), ((-6.0, 9.6), (-3.2, 9.4), .7), ((14.7, -30.4), (18.5, -36.8), .85), ((-6.2, -29.6), (-6.2, -38.8), .8),
         ((-2.6, -37.6), (-2.6, -31.0), .8), ((-26.0, 21.2), (-25.7, 24.4), .85), ((14.7, 27.0), (19.6, 28.2), .85), ((24.8, -15.0), (27.2, -18.0), .8), ((28.2, -17.8), (42.0, -16.9), .75), ((-26.6, 7.2), (-37.6, 7.8), .75), ((-40.0, 11.6), (-49.0, 15.0), .8), ((21.6, 23.0), (32.0, 21.6), .8), ((35.0, 20.2), (44.2, 18.0), .8)]
FENCES = [[(-20.4, -24.4 - 4.4), (-19.4, -33.2)], [(20.6, 27.7), (30.8, 25.9)], [(-49.6, -16.4), (-50.6, -29.0), (-45.2, -34.6)], [(20.4, -37.8), (31.8, -38.0)], [(-6.4, 38.6), (6.0, 39.4)], [(47.0, 24.0), (54.0, 24.8)]]


def bushes():
    """Shrubs along walls, houses and gardens, never on a lane, in a garden, on the square or under a machine."""
    r = np.random.default_rng(77)
    P = r.uniform((-52, -38), (52, 43), (9000, 2))
    F = np.array([rect_dist(P, *f) for f in footprints()]).min(0)
    G_ = np.array([rect_dist(P, *q[:5]) for q in GARDENS]).min(0)
    L = np.min([seg_dist(P, p) - w for p, w in LANES], 0)
    W_ = np.min([seg_dist(P, [a, b]) for a, b, _ in WALLS] + [seg_dist(P, f) for f in FENCES], 0)
    edge = np.minimum(np.minimum(np.abs(F - 1.0), np.abs(G_ - .9)), np.abs(W_ - .75))
    ok = (F > .85) & (G_ > .75) & (L > .75) & (W_ > .6) & (edge < .25) & (square(P) < .02)
    for x, y, a, b in ((-30, -4, 14.5, 9.), (26, 6, 14.5, 15.), (12.5, 22, 4.2, 4.5), (-22, -22, 5., 5.), (13.2, -7, 3., 8.)):
        ok &= (np.abs(P[:, 0] - x) > a) | (np.abs(P[:, 1] - y) > b)
    T = np.array([(x, y) for x, y, _, _ in FRUIT + GREENS] + [t[1:3] for t in THINGS])
    ok &= np.linalg.norm(P[:, None] - T[None], axis=2).min(1) > 1.6
    out = []
    for p in P[ok]:
        if all(math.dist(p, q[:2]) > 2.6 for q in out):
            out.append((float(p[0]), float(p[1]), float(r.uniform(.65, 1.25)), 'bush'))
    return out[:90]


def seg_dist(P, pts):
    best = np.full(len(P), 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        best = np.minimum(best, np.linalg.norm(P - a - t[:, None] * (b - a), axis=1))
    return best


def rect_dist(P, x, y, w, d, rot):
    """Signed distance to a turned rectangle (negative inside)."""
    c, s = math.cos(rad(rot)), math.sin(rad(rot))
    q = P - np.array([x, y])
    u, v = np.abs(q[:, 0] * c + q[:, 1] * s) - w / 2, np.abs(-q[:, 0] * s + q[:, 1] * c) - d / 2
    return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0)


FOOT = dict(croft=(0, 0, 8.8, 5.4), long=(.4, 0, 13.2, 5.6), house=(0, 0, 8.2, 5.8), farm=(0, 0, 10.4, 6.8), barn=(0, 0, 12.6, 6.4), tall=(0, 0, 5.6, 5.4), ell=(0, -1.95, 9.4, 9.9), halfhip=(0, -.4, 8.2, 7.4),
            cottage=(1.1, 0, 9.4, 5.4), stable=(0, 0, 7.4, 6.0), twin=(-.2, 0, 11.8, 6.7), oven=(-.6, 0, 5.9, 4.0), shed=(0, 0, 5.0, 4.4), chapel=(0, 0, 8.0, 5.2), dormer=(0, -1.0, 8.6, 9.4))


def footprints():
    out = []
    for n, x, y, r, _ in HOUSES:
        a, b, w, d = FOOT[n]
        c, s = math.cos(rad(r)), math.sin(rad(r))
        out.append((x + a * c - b * s, y + a * s + b * c, w, d, r))
    out.append((17.5, -7.3, 7.0, 7.4, 0))
    return out


def square(P):
    """1 inside the paved square, 0 outside, a crooked edge between."""
    q = P + np.column_stack([noise(P, .25, 3), noise(P, .25, 4)]) * 1.1
    e = np.hypot(np.maximum(np.abs(q[:, 0] + .6) - 9.5, 0) / 4.6, np.maximum(np.abs(q[:, 1]) - 4.4, 0) / 4.2)
    return smooth(e, 1.12, .92)


HOLLOWS = None


def hollows():
    global HOLLOWS
    if HOLLOWS is None:
        r = np.random.default_rng(5)
        L = [(1.6, -3.0, 2.5, .015), (-4.8, 1.8, 2.1, .018), (6.4, 1.4, 1.9, .018), (-9.4, -1.6, 2.1, .016), (3.2, 5.0, 1.6, .022), (9.8, -2.4, 1.5, .020), (-1.4, -6.4, 1.5, .022), (11.4, -8.6, 1.3, .020), (-7.2, 5.2, 1.1, .024)]
        for pts, w in LANES:                                         # ruts and hollows down the lanes
            for a, b in zip(pts[:-1], pts[1:]):
                n = int(math.dist(a, b) / 3.2)
                for _ in range(n):
                    t = r.random()
                    L.append((a[0] + (b[0] - a[0]) * t + r.normal(0, .4), a[1] + (b[1] - a[1]) * t + r.normal(0, .4), r.uniform(.45, 1.15), r.uniform(.022, .046)))
        HOLLOWS = L
    return HOLLOWS


def ground_h(P):
    """Height of the ground, P (n, 2). Lies 3 to 20 cm above z = 0 inside the village and dips under it at the edge."""
    P = np.asarray(P, float)
    h = .105 + .018 * fbm(P, .16, 1, 3) + .010 * fbm(P, .9, 2, 3)
    q = P + np.column_stack([noise(P, .8, 7), noise(P, .8, 8)]) * .35
    lane = np.min([seg_dist(P, pts) - w for pts, w in LANES], 0)
    pave = np.maximum(square(P), smooth(lane, .5, -.3))
    h = h + (1 - pave) * (.035 + .05 * (fbm(P, .33, 9, 3) + .4))
    for x, y, w, d, r, _ in GARDENS:
        h = h + .08 * smooth(rect_dist(P, x, y, w, d, r), .1, -.3)
    h = np.maximum(h, .035)
    for x, y, r, low in hollows():                                   # low = height of the ground in the middle
        k = np.abs(P[:, 0] - x) < r * 2.2
        e = np.hypot(q[k, 0] - x, (q[k, 1] - y) * 1.25) / r
        h[k] = np.minimum(h[k], low + (h[k] - low) * smooth(e, .35, 1.45))
    edge = np.maximum(np.maximum(np.abs(P[:, 0]) - 53.6, np.abs(P[:, 1] - 2.5) - 41.2) + 1.2 * noise(P, .22, 12), -9)
    return h - .40 * smooth(edge, -.6, 1.6)


WATER = .078                                                       # height of the puddles when it has rained


# ================================================================================================
# geometry (runs in helper processes)
# ================================================================================================
def job(a):
    kind, n = a
    t = time.time()
    if kind == 'house':
        r = H.make(n)
    elif kind == 'old':
        r = Pr.old_house()
    elif kind == 'prop':
        r = Pr.make(n)
    elif kind == 'fn':
        r = getattr(Pr, n)()
    elif kind == 'here':
        r = globals()[n]()
    elif kind == 'tree':
        r = Pr.tree(**n)
    elif kind == 'tuft':
        r = Pr.tuft(*n)
    elif kind == 'twig':
        r = Pr.twig(*n)
    return a[0], str(a[1]), r, time.time() - t


def g_ground():
    s = .30
    xs, ys = np.arange(-56, 56 + s, s), np.arange(-41.2, 46.2 + s, s)
    A, B = np.meshgrid(xs, ys, indexing='ij')
    P = np.stack([A.ravel(), B.ravel()], 1)
    z = ground_h(P)
    n, m = len(xs), len(ys)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1)
    lane = np.min([seg_dist(P, pts) - w for pts, w in LANES], 0)
    pave = np.maximum(square(P), smooth(lane, .55, -.1))
    grass = 1 - pave
    hd = np.min([rect_dist(P, *f) for f in footprints()], 0)
    grass = grass * smooth(hd + .5 * fbm(P, .6, 21, 3), .25, 1.7)
    grass = np.maximum(grass, .62 * smooth(square(P), .95, .3) * (hd > .3) * smooth(lane, -.4, .5))
    soil = np.zeros(len(P))
    for x, y, w, d, r, _ in GARDENS:
        soil = np.maximum(soil, smooth(rect_dist(P, x, y, w - .8, d - .8, r), .15, -.15))
    g = Geo(1)
    g.add(np.column_stack([P, z]), F, 'ground', uv=P.copy(), rnd=.5, smooth=True)
    d = g.pack()
    d['extra'] = dict(grass=grass * (1 - soil), soil=soil)
    return d


def g_paving():
    """Flagstones of the square, smaller cobbles in the lanes, worn, sunk into the earth at the edges."""
    g = Geo(2)
    rng = g.rng
    f = lambda P: np.column_stack([P[:, 0], P[:, 1], ground_h(P[:, :2]) + P[:, 2]])
    # square
    lo, hi = (-16.5, -10.5), (15.5, 10.5)
    S = G.seeds_mixed(rng, lo, hi, .27, .85)
    k = square(S)
    keep = k > .35 + .45 * rng.random(len(S))
    out = [lo, (hi[0], lo[1]), hi, (lo[0], hi[1])]
    stones(g, cells(rng, S, out, [], 1.0, .017, keep=keep), 'cobble', (.012, .025), base=-.05, edge=(.010, .024), rough=.0025, tilt=.014, fmap=f, cut=(.08, .30), lim=.06, fine=False)
    # lanes
    allp = np.concatenate([np.array(p) for p, _ in LANES])
    lo, hi = allp.min(0) - 2, allp.max(0) + 2
    lo, hi = np.maximum(lo, (-54, -39.5)), np.minimum(hi, (54, 44.5))
    S = seeds_blue(rng, lo, hi, .235, .42)
    d = np.min([seg_dist(S, pts) - w for pts, w in LANES], 0) + .35 * noise(S, .7, 31)
    # worn through to the earth in patches; lanes far from the square are only half paved
    far = smooth(np.hypot(S[:, 0], S[:, 1]), 18, 46)
    keep = (d < -.15) & (fbm(S, .45, 33, 3) > -.42 + .75 * far) & (square(S) < .4) & (rng.random(len(S)) > .06)
    S, keep = S[d < .5], keep[d < .5]
    stones(g, cells(rng, S, [tuple(lo), (hi[0], lo[1]), tuple(hi), (lo[0], hi[1])], [], 1.0, .022, keep=keep), 'cobble', (.004, .030), base=-.05, edge=(.012, .026), rough=.003, tilt=.04, fmap=f, cut=(.10, .34), fine=False)
    return g.pack()


def g_water():
    g = Geo(3)
    s = 1.0
    # one sheet per wet area, never under the houses
    F = footprints()
    xs, ys = np.arange(-54, 54, s), np.arange(-39, 44, s)
    A, B = np.meshgrid(xs, ys, indexing='ij')
    P = np.stack([A.ravel(), B.ravel()], 1) + s / 2
    lane = np.min([seg_dist(P, pts) - w for pts, w in LANES], 0)
    ok = ((square(P) > .05) | (lane < .6)) & (np.min([rect_dist(P, *f) for f in F], 0) > .75)
    Q = P[ok] - s / 2
    c = np.array([(0, 0), (s, 0), (s, s), (0, s)])
    V = (Q[:, None] + c[None]).reshape(-1, 2)
    g.add(np.column_stack([V, np.zeros(len(V))]), np.arange(len(V)).reshape(-1, 4), 'water', uv=V.copy())
    return g.pack()


def garden_rows(x, y, w, d, r):
    """Beds of a garden in its own frame: list of (centre v, kind)."""
    rng = np.random.default_rng(int(abs(x * 7 + y * 13)))
    n = max(2, int((d - 1.0) / .78))
    v = np.linspace(-d / 2 + .85, d / 2 - .85, n)
    kinds = rng.permutation((['cabbage', 'beans', 'herbs', 'cabbage', 'low', 'herbs', 'cabbage', 'low'] * 2)[:n])
    return list(zip(v, kinds))


def g_walls():
    """Dry-stone walls, garden walls, fences, steps."""
    g = Geo(4)
    for a, b, h in WALLS:
        with g.at((0, 0, .02)):
            Pr.drywall(g, a, b, h)
    for x, y, w, d, r, gate in GARDENS:
        R = rotz(r)[:2, :2]
        q = np.array([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]) @ R.T + (x, y)
        for i, s in enumerate('senw'[k] for k in (0, 1, 2, 3)):
            a, b = q[i], q[(i + 1) % 4]
            u = (b - a) / np.linalg.norm(b - a)
            a, b = a - u * .1, b + u * .1
            if s == gate:                                            # leave a gate with two posts and a hurdle
                m = (a + b) / 2
                Pr.drywall(g, a, m - u * .55, .62, .38, mat='stone_dark')
                Pr.drywall(g, m + u * .55, b, .62, .38, mat='stone_dark')
                for e in (-1, 1):
                    pole(g, (*(m + u * .5 * e), 0), (*(m + u * .5 * e), 1.15), .05, .045, 8, .01, 'pole', .3)
                for z in (.3, .62, .92):
                    pole(g, (*(m - u * .48), z), (*(m + u * .46), z + .03), .022, .018, 7, .01, 'pole', .3)
            else:
                Pr.drywall(g, a, b, .62, .38, mat='stone_dark')
    for f in FENCES:
        Pr.fence(g, f)
    return g.pack()


def g_beds():
    """Bean rows and earth ridges of the gardens (the small plants are instances)."""
    g = Geo(5)
    rng = g.rng
    for x, y, w, d, r, _ in GARDENS:
        with g.at((x, y, 0), rotz(r)):
            for v, k in garden_rows(x, y, w, d, r):
                n = int((w - 1.2) / .16)
                X = np.linspace(-w / 2 + .6, w / 2 - .6, n + 1)
                P = []
                for t, h in ((-.34, -.03), (-.20, .075), (0, .10), (.20, .075), (.34, -.03)):
                    q = np.column_stack([X, np.full(n + 1, v + t)])
                    wq = q @ rotz(r)[:2, :2].T + (x, y)
                    P.append(np.column_stack([q + rng.normal(0, .012, q.shape), ground_h(wq) + h + .02 * noise(wq, 4., 3) + rng.normal(0, .006, n + 1)]))
                P = np.concatenate(P)
                i, j = np.meshgrid(np.arange(4), np.arange(n), indexing='ij')
                i, j = i.ravel(), j.ravel()
                g.add(P, np.stack([i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j], 1), 'soil', uv=P[:, :2].copy(), smooth=True)
                if k == 'beans':
                    with g.at((0, v, .12)):
                        Pr.beans(g, w - 1.5)
    return g.pack()


# ================================================================================================
# scene
# ================================================================================================
SMOKE = (0, 2, 6, 10, 17, 18)                                        # houses with a fire in the hearth


def smoke_material():
    """Thin wood smoke: a leaning plume that opens and breaks up. Object space, z along the plume; it rises with the frame number (60 per second)."""
    m = bpy.data.materials.new('VIL_smoke')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N = lambda k, **a: (lambda n: ([setattr(n, x, y) for x, y in a.items()], n)[1])(t.nodes.new(k))
    M_ = lambda op, a, b=0., c=0.: (lambda n: ([(t.links.new(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v)) for i, v in enumerate((a, b, c)[:len(n.inputs)])], n.outputs[0])[1])(N('ShaderNodeMath', operation=op))
    P = N('ShaderNodeTexCoord').outputs['Object']
    s = N('ShaderNodeSeparateXYZ')
    t.links.new(P, s.inputs[0])
    x, y, z = s.outputs
    h = M_('MAXIMUM', M_('DIVIDE', z, 6.), 0.)
    clock = N('ShaderNodeValue')
    clock.name = clock.label = 'seconds'
    d = clock.outputs[0].driver_add('default_value').driver
    d.type, d.expression = 'SCRIPTED', 'frame/60'
    rnd = N('ShaderNodeObjectInfo').outputs['Random']
    v = N('ShaderNodeCombineXYZ')
    for i, q in enumerate((x, y, M_('SUBTRACT', M_('MULTIPLY', z, .75), M_('MULTIPLY', clock.outputs[0], .62)))):
        t.links.new(q, v.inputs[i])
    def noise_(scale, det, off):
        a = N('ShaderNodeVectorMath', operation='ADD')
        t.links.new(v.outputs[0], a.inputs[0])
        c = N('ShaderNodeCombineXYZ')
        t.links.new(M_('MULTIPLY_ADD', rnd, 40., off), c.inputs[0])
        t.links.new(c.outputs[0], a.inputs[1])
        n = N('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = scale, det, .6
        t.links.new(a.outputs[0], n.inputs['Vector'])
        return n.outputs[0]
    w = M_('MULTIPLY', M_('POWER', h, .8), .75)                       # the column wanders as it climbs
    cx = M_('ADD', M_('MULTIPLY', M_('POWER', h, 1.5), 2.6), M_('MULTIPLY', M_('SUBTRACT', noise_(.55, 1, 3.), .5), w))
    cy = M_('MULTIPLY', M_('SUBTRACT', noise_(.55, 1, 17.), .5), w)
    a, b = M_('SUBTRACT', x, cx), M_('SUBTRACT', y, cy)
    R = M_('MULTIPLY_ADD', M_('POWER', h, .75), .62, .10)
    r = M_('DIVIDE', M_('SQRT', M_('ADD', M_('MULTIPLY', a, a), M_('MULTIPLY', b, b))), R)
    core = M_('MAXIMUM', M_('SUBTRACT', 1., M_('MULTIPLY', r, r)), 0.)
    n = noise_(2.3, 5, 29.)
    br = M_('MAXIMUM', M_('MULTIPLY', M_('SUBTRACT', n, M_('MULTIPLY_ADD', h, .20, .27)), 2.6), 0.)
    fade = M_('MULTIPLY', M_('POWER', M_('MAXIMUM', M_('SUBTRACT', 1., h), 0.), 1.4), M_('MINIMUM', M_('MULTIPLY', M_('MAXIMUM', z, 0.), 9.), 1.))
    dens = M_('MULTIPLY', M_('MULTIPLY', M_('MULTIPLY', core, br), fade), 1.15)
    p = N('ShaderNodeVolumePrincipled')
    p.inputs['Color'].default_value = (.80, .82, .85, 1)
    p.inputs['Anisotropy'].default_value = .35
    t.links.new(dens, p.inputs['Density'])
    o = N('ShaderNodeOutputMaterial')
    t.links.new(p.outputs[0], o.inputs['Volume'])
    return m


def smoke_all(R):
    """One plume over each fire, in the collection VIL_smoke (switch it off if it costs too much). Local x = downwind."""
    c = coll('VIL_smoke', bpy.data.collections['VILLAGE'])
    g = Geo(9)
    z = np.linspace(0, 6, 13)
    h = z / 6
    tube(g, np.column_stack([2.6 * h ** 1.5, 0 * z, z]), .22 + 1.0 * h ** .75, 14, 'moss')
    d = g.pack()
    me = to_mesh('VIL_smoke', d, lambda n: bpy.data.materials.get('VIL_smoke') or smoke_material())
    for i in SMOKE:
        n, x, y, r, _ = HOUSES[i]
        T = R['house', n][0]['tops']
        p = rotz(r) @ T[0] + np.array([x, y, Z0])
        o = ob(f'VIL_smoke_{i:02d}', me, c, p, 212 + 9 * math.sin(i * 7.), .9 + .25 * math.sin(i * 3.))
        o.visible_shadow = False


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def ob(name, me, col, loc=(0, 0, 0), rz=0., scale=1., color=None):
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler, o.scale = loc, (0, 0, rad(rz)), (scale,) * 3 if np.isscalar(scale) else scale
    if color:
        o.color = color
    col.objects.link(o)
    return o


def scatter(name, P, rot, scl, idx, protos, col):
    """Instances on points: protos = list of objects (kept in a hidden collection, picked by idx in name order)."""
    P = np.asarray(P, float)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', P.astype('f').ravel())
    rot = np.asarray(rot, float)
    if rot.ndim == 1:
        rot = np.column_stack([rot * 0, rot * 0, rot])
    for k, t, v in (('rot', 'FLOAT_VECTOR', rot), ('scl', 'FLOAT', np.asarray(scl, float)), ('idx', 'INT', np.asarray(idx, int))):
        a = me.attributes.new(k, t, 'POINT')
        a.data.foreach_set('vector' if t == 'FLOAT_VECTOR' else 'value', v.astype('i' if t == 'INT' else 'f').ravel())
    o = ob(name, me, col)
    src = bpy.data.collections.new(name + '_kinds')                 # not linked to the scene: only a store
    for q in protos:
        src.objects.link(q)
    t = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = t.nodes, t.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = src
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    ins = N.new('GeometryNodeInstanceOnPoints')
    ins.inputs['Pick Instance'].default_value = True

    def at(n, typ):
        q = N.new('GeometryNodeInputNamedAttribute')
        q.data_type = typ
        q.inputs['Name'].default_value = n
        return q.outputs['Attribute']
    m2p = N.new('GeometryNodeMeshToPoints')
    L.new(gi.outputs[0], m2p.inputs['Mesh'])
    L.new(m2p.outputs[0], ins.inputs['Points'])
    L.new(ci.outputs[0], ins.inputs['Instance'])
    L.new(at('idx', 'INT'), ins.inputs['Instance Index'])
    e = N.new('FunctionNodeEulerToRotation')
    L.new(at('rot', 'FLOAT_VECTOR'), e.inputs[0])
    L.new(e.outputs[0], ins.inputs['Rotation'])
    L.new(at('scl', 'FLOAT'), ins.inputs['Scale'])
    L.new(ins.outputs[0], go.inputs[0])
    md = o.modifiers.new('inst', 'NODES')
    md.node_group = t
    return o


def normal_euler(N, spin):
    """Euler angles that turn local z onto N, with a spin about it."""
    N = Pr.unit_rows(np.asarray(N, float))
    ry = np.arccos(np.clip(N[:, 2], -1, 1))
    rz = np.arctan2(N[:, 1], N[:, 0])
    # R = Rz(rz) Ry(ry) Rz(spin) -> xyz euler
    ca, sa, cb, sb, cs, ss = np.cos(rz), np.sin(rz), np.cos(ry), np.sin(ry), np.cos(spin), np.sin(spin)
    r00, r10, r20 = ca * cb * cs - sa * ss, sa * cb * cs + ca * ss, -sb * cs
    r21, r22 = sb * ss, cb
    return np.column_stack([np.arctan2(r21, r22), np.arcsin(np.clip(-r20, -1, 1)), np.arctan2(r10, r00)])


TREES = {'bush': dict(seed=31, crown=((0, 0, .62), (.85, .75, .52)), trunk=(.045, .16), n=150, leafn=520), 0: dict(seed=21, crown=((.1, 0, 2.55), (1.75, 1.75, 1.15)), trunk=(.13, .95), n=330, leafn=1500), 1: dict(seed=22, crown=((-.1, .1, 2.75), (1.6, 1.8, 1.3)), trunk=(.12, 1.1), n=330, leafn=1500),
         2: dict(seed=23, crown=((.2, -.1, 2.4), (2.0, 1.7, 1.05)), trunk=(.14, .8), n=340, leafn=1500), 3: dict(seed=24, crown=((0, 0, 2.7), (1.7, 1.7, 1.5)), trunk=(.13, 1.0), n=340, leafn=1700),
         4: dict(seed=25, crown=((.1, .1, 1.9), (1.7, 1.5, 1.3)), trunk=(.10, .45), n=320, leafn=1700), 'old': dict(seed=9, crown=((.25, 0, 5.0), (3.2, 3.2, 2.35)), trunk=(.42, 1.9), n=820, leafn=5200)}


def build(save=None):
    t0 = time.time()
    names = sorted({h[0] for h in HOUSES})
    things = sorted({t[0] for t in THINGS} | {'swing', 'flower_box', 'cabbage', 'weed'})
    jobs = [('house', n) for n in names] + [('old', 'old')] + [('fn', n) for n in ('balcony', 'gun_ropes', 'attic_door', 'tower', 'giants')] + [('here', n) for n in ('g_ground', 'g_paving', 'g_water', 'g_walls', 'g_beds')]
    jobs += [('prop', n) for n in things] + [('tree', v) for v in TREES.values()]
    tufts = [(41, 18, .20, 'grass'), (42, 14, .30, 'grass'), (43, 22, .14, 'grass'), (44, 12, .36, 'dry'), (45, 20, .12, 'grass', .09), (46, 90, .11, 'grass', .30), (47, 80, .085, 'grass', .28)]
    twigs = {'leaf': [(61, 16, .19), (62, 14, .21), (63, 18, .18)], 'blossom': [(71, 20, .20, (.022, .042), 'blossom'), (72, 13, .22, (.022, .042), 'blossom'), (73, 15, .20, (.035, .065), 'leaf')]}
    jobs += [('tuft', a) for a in tufts] + [('twig', a) for v in twigs.values() for a in v]
    R = {}
    with mp.get_context('fork').Pool(20) as pool:                    # numbers only, so forked helpers are safe
        for k, n, r, dt in pool.imap_unordered(job, jobs):
            R[k, n] = r
    print('geometry', round(time.time() - t0, 1), 's')
    V = coll('VILLAGE')
    C = {k: coll('VIL_' + k, V) for k in ('houses', 'shutters', 'balcony', 'ground', 'things', 'plants', 'tower', 'hang')}
    rng = np.random.default_rng(1)
    me = lambda k, n, name: to_mesh('VIL_' + name, R[k, n], M.material)
    # houses
    hm = {n: to_mesh('VIL_' + n, R['house', n][0], M.material) for n in names}
    leaf = {}
    k = 0

    def hang(S, x, y, z, r, col, tag):
        nonlocal k
        A = rotz(r)
        for i, s in enumerate(S):
            key = (round(s['w'], 2), round(s['h'], 2), i % 2)
            if key not in leaf:
                leaf[key] = to_mesh('VIL_leaf_%d_%d_%d' % (key[0] * 100, key[1] * 100, key[2]), H.shutter_leaf(s['w'], s['h'], i % 2, 7 + i % 5), M.material)
            U = A @ s['base'][:, 0]
            b = math.degrees(math.atan2(U[1], U[0]))
            p = A @ s['at'] + np.array([x, y, z])
            c = tuple(np.array(col[:3]) * rng.uniform(.85, 1.15)) + (1,)
            o = ob(f'VIL_shutter_{tag}_{i:02d}', leaf[key], C['shutters'], p, 0, (s['side'], 1, 1), c)
            o['base'], o['side'], o['open'], o['delay'] = b, s['side'], s['open'], float(rng.random())
            o.rotation_euler.z = rad(b - s['side'] * s['open'])
            k += 1
    for i, (n, x, y, r, col) in enumerate(HOUSES):
        ob(f'VIL_house_{i:02d}_{n}', hm[n], C['houses'], (x, y, Z0), r)
        hang(R['house', n][1], x, y, Z0, r, col, f'{i:02d}')
    ob('VIL_house_old_woman', to_mesh('VIL_old_house', R['old', 'old'][0], M.material), C['houses'])
    hang(R['old', 'old'][1], 0, 0, 0, 0, WOOD, 'old')
    smoke_all(R)
    # balcony
    ob('VIL_balcony', me('fn', 'balcony', 'balcony'), C['balcony'])
    ob('VIL_gunropes', me('fn', 'gun_ropes', 'gunropes'), C['hang'])
    d = ob('VIL_attic_door', me('fn', 'attic_door', 'attic_door'), C['balcony'], (Pr.OW['door'][1] + .03, -3.6 + .055, Pr.OW['floor'] + .02), 0, (-1.09, 1, 1))
    ob('VIL_flower_box', me('prop', 'flower_box', 'flower_box'), C['balcony'], (12.52, -2.86, 8.18), -90)
    e = bpy.data.objects.new('VIL_basket_hook', None)
    e.location, e.empty_display_size = (13.20, -2.30, 8.87), .1
    C['balcony'].objects.link(e)
    ob('VIL_swing', me('prop', 'swing', 'swing'), C['hang'], (-15.80, 0, 9))
    ob('VIL_giants', me('fn', 'giants', 'giants'), C['things'])
    ob('VIL_tower', me('fn', 'tower', 'tower'), C['tower'], (Pr.TW['x'], Pr.TW['y'], 0))
    # ground
    ob('VIL_ground', me('here', 'g_ground', 'ground'), C['ground'])
    ob('VIL_paving', me('here', 'g_paving', 'paving'), C['ground'])
    ob('VIL_water', me('here', 'g_water', 'water'), C['ground'])
    ob('VIL_walls', me('here', 'g_walls', 'walls'), C['ground'])
    ob('VIL_beds', me('here', 'g_beds', 'beds'), C['ground'])
    # things
    tm = {n: me('prop', n, n) for n in things}
    for i, (n, x, y, r, s, z) in enumerate(THINGS):
        h = float(ground_h(np.array([[x, y]]))[0]) - .02
        ob(f'VIL_{n}_{i:02d}', tm[n], C['things'], (x, y, h + z), r, s)
    # trees: wood as mesh, leaves as instances
    tw = {k: [ob(f'VIL_twig_{k}_{i}', me('twig', str(a), f'twig_{k}_{i}'), V) for i, a in enumerate(v)] for k, v in twigs.items()}
    for v in tw.values():
        for o in v:
            V.objects.unlink(o)
    wood = {k: to_mesh(f'VIL_tree_{k}', R['tree', str(v)][0], M.material) for k, v in TREES.items()}
    LP = {'leaf': [], 'blossom': []}
    for x, y, s, kind in FRUIT + GREENS + bushes() + [(*TREE, 1., 'old')]:
        r = rng.uniform(0, 360) if kind != 'old' else 40.
        z = float(ground_h(np.array([[x, y]]))[0])
        ob(f'VIL_tree_{len(C["plants"].objects):02d}', wood[kind], C['plants'], (x, y, z), r, s)
        _, L, N = R['tree', str(TREES[kind])]
        A = rotz(r)
        P = L @ A.T * s + np.array([x, y, z])
        N = N @ A.T
        n = len(P)
        kk = 'blossom' if kind in (0, 1, 2) else 'leaf'
        ix = rng.choice(3, n, p=(.26, .32, .42)) if kk == 'blossom' else rng.integers(0, 3, n)
        LP[kk].append((P, normal_euler(N, rng.uniform(0, 6.3, n)), rng.uniform(.75, 1.25, n) * (1. if kind == 'old' else .82), ix))
    for kk, v in LP.items():
        scatter('VIL_foliage_' + kk, *[np.concatenate(q) for q in zip(*v)], tw[kk], C['plants'])
    # grass and weeds
    protos = [ob(f'VIL_tuft_{i}', me('tuft', str(a), f'tuft_{i}'), V) for i, a in enumerate(tufts)] + [ob('VIL_tuft_9', tm['weed'], V)]
    for o in protos:
        V.objects.unlink(o)
    F = footprints()
    n = 330000
    P = rng.uniform((-54.5, -39.6), (54.5, 44.6), (n, 2))
    lane = np.min([seg_dist(P, pts) - w for pts, w in LANES], 0)
    sq = square(P)
    hd = np.min([rect_dist(P, *f) for f in F], 0)
    gd = np.min([rect_dist(P, *g[:5]) for g in GARDENS], 0)
    pav = np.maximum(sq, smooth(lane, .3, -.5))
    dens = (1 - pav) * smooth(hd, .05, .9) * (.34 + .42 * smooth(fbm(P, .3, 51, 3), -.2, .5)) + .9 * smooth(np.abs(hd - .12), .14, .02) * (fbm(P, .5, 52, 2) > -.1)
    dens += .011 * (pav > .5) * (fbm(P, .5, 53, 2) > .05) + .25 * smooth(np.abs(sq - .4), .4, .1)
    dens *= gd > .15
    ok = (rng.random(n) < dens) & (hd > .02) & (np.hypot(P[:, 0] + 22, P[:, 1] + 22) > 3.45)
    P = P[ok]
    m = len(P)
    near = (hd[ok] < .4) | (pav[ok] > .5)
    ix = rng.choice(8, m, p=(.15, .08, .13, .04, .08, .26, .22, .04))
    ix = np.where(near & (ix == 3), 0, ix)
    sc = rng.uniform(.6, 1.25, m) * np.where(pav[ok] > .5, .45, 1.) * (1 + .35 * fbm(P, .2, 55, 2))
    scatter('VIL_grass', np.column_stack([P, ground_h(P)]), rng.uniform(0, 6.3, m), sc, ix, protos, C['plants'])
    # garden plants
    Q, IX, SC = [], [], []
    for x, y, w, d, r, _ in GARDENS:
        A = rotz(r)[:2, :2]
        for v, kd in garden_rows(x, y, w, d, r):
            if kd == 'beans':
                continue
            st = dict(cabbage=.40, herbs=.13, low=.19)[kd]
            for u in np.arange(-w / 2 + .75, w / 2 - .7, st):
                if rng.random() < .07:
                    continue
                q = A @ np.array([u + rng.normal(0, .03), v + rng.normal(0, .03)]) + (x, y)
                Q.append((*q, float(ground_h(q[None])[0]) + .085))
                IX.append(dict(cabbage=0, herbs=1 + int(rng.integers(0, 2)), low=1)[kd])
                SC.append(rng.uniform(.75, 1.25) * dict(cabbage=1.02, herbs=1.0, low=1.25)[kd])
    ga = [ob('VIL_bed_0', tm['cabbage'], V), ob('VIL_bed_1', tm['weed'], V), ob('VIL_bed_2', bpy.data.objects['VIL_tuft_1'].data, V)]
    for o in ga:
        V.objects.unlink(o)
    scatter('VIL_garden_plants', Q, rng.uniform(0, 6.3, len(Q)), SC, IX, ga, C['plants'])
    M.wet_group()
    wire_water()
    wet(0.)
    attic_door(1.)
    if save:
        os.makedirs(os.path.dirname(save), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save + '.new', compress=False, check_existing=False)
        os.replace(save + '.new', save)                               # others open this file at any time: swap it in one step
    tr = {}
    for m_ in bpy.data.meshes:
        tr[m_.name] = sum(len(p.vertices) - 2 for p in ()) or int(m_.attributes['.corner_vert'].data.__len__() - 2 * len(m_.polygons)) if m_.polygons else 0
    print('TRIANGLES real', sum(tr.values()), '| biggest', sorted(tr.items(), key=lambda q: -q[1])[:14])
    print('objects', len(V.all_objects), 'shutters', k, 'built in', round(time.time() - t0, 1), 's')


# ---- controls --------------------------------------------------------------------------------------
def wire_water():
    """The puddles rise with the shared wet value, also when it is keyed."""
    o = bpy.data.objects['VIL_water']
    f = o.driver_add('location', 2).driver
    v = f.variables.new()
    v.name = 'w'
    v.targets[0].id_type = 'NODETREE'
    v.targets[0].id = M.wet_group()
    v.targets[0].data_path = 'nodes["wet"].outputs[0].default_value'
    f.type = 'SCRIPTED'
    f.expression = f'{WATER - .06} + .06 * min(1, max(0, w * 1.6 - .6))'


def wet(w, frame=None):
    s = M.wet_socket()
    s.default_value = w
    if frame is not None:
        s.keyframe_insert('default_value', frame=frame)
    s.id_data.update_tag()


def rain(v, frame=None):
    """How hard rain beats on the puddles: 1 in the storm, 0 when the water lies still after it."""
    s = bpy.data.materials['VIL_water'].node_tree.nodes['rain'].outputs[0]
    s.default_value = v
    if frame is not None:
        s.keyframe_insert('default_value', frame=frame)


def shutters(t):
    """0 = open, 1 = closed. Each leaf starts a little later than its neighbour; a leaf turns about its hinge."""
    for o in bpy.data.objects:
        if o.name.startswith('VIL_shutter_'):
            q = min(1., max(0., (t * 1.45 - .45 * o['delay'])))
            q = q * q * (3 - 2 * q)
            o.rotation_euler.z = rad(o['base'] - o['side'] * o['open'] * (1 - q))


def attic_door(t):
    bpy.data.objects['VIL_attic_door'].rotation_euler.z = rad(-168. * t)   # hinge on the outer face, east side: folds back flat, never hides the opening


# ================================================================================================
# stand-ins, checks, looks
# ================================================================================================
def stand_ins():
    """The real machines if their files are there, else grey boxes on the places of SPEC.md."""
    got = []
    for n in ('heron', 'ox'):
        f = f'{ROOT}/{n}/{n}.blend'
        if os.path.exists(f) and not os.environ.get('GREY'):
            with bpy.data.libraries.load(f, link=True) as (a, b):
                b.collections = [c for c in a.collections if c.upper() in ('HER', 'OX', 'HERON')]
            for c in b.collections:
                bpy.context.scene.collection.children.link(c)
                got.append(n)
    K = kit.Kit(0, 'STAND')
    p = K.part('grey')
    b = lambda a, c, w, h: p.beam(a, c, w, h, mat='steel')
    if 'heron' not in got:
        b((-20.5, 3, 1.5), (-20.5, 3, 10.5), 1.6, 1.8), b((-20.5, 3, 10.5), (-30, -4.6, 14), 2.2, 2.4), b((-30, -7.4, 14), (-30.4, -9, 1.5), 2.2, 2.4), b((-30.4, -9, 1.5), (-40, -9.3, 2.2), 1.7, 1.8)
        b((-23, 1.2, .6), (-17.8, 5, .5), 2.4, 1.2), b((-30, -6, 13), (-28.5, -6, 23), 7, 4), b((-28, 0, 22), (-27.4, 0, 9), 2, 2), b((-28, 0, 9), (-12, 0, 9), 1.9, 1.9)
        b((-28, -12, 22), (-34, -22.3, 15.6), 1.8, 1.8), b((-34, -22.3, 15.6), (-22.6, -20.1, 9.8), 1.5, 1.5), b((-23.5, -20.4, 8.7), (-20.4, -24.4, 8.7), 2.6, .8), b((-28, -6, 23), (-28, -6, 28), 2.4, 2.4)
    if 'ox' not in got:
        b((17, 14, 1), (18, 14, 9), 3.2, 3.2), b((18, 14, 9), (27, 11, 10.5), 3.8, 3.6), b((27, 3, 10.5), (27, 2, 2), 3.8, 3.8), b((27, 2, 1.7), (37, 2, 1.7), 3.2, 3.2)
        b((13.6, 14, .8), (20, 14, .8), 4.6, 1.6), b((26, 7, 9), (24, 7, 21), 13, 8), b((24, 0, 18), (28, 0, 9), 3, 3), b((29, 0, 9), (13, 0, 9), 1.86, 1.86), b((13, 0, 9), (12, 0, 9), 2.4, 2.4)
        b((24, 14, 18), (25, 20, 9), 2.8, 2.8), b((25, 20, 9), (13.5, 22, 4), 2.4, 2.4), b((14.5, 22, 2), (10.5, 22, 2), 3.4, 3.2), b((20, 7, 21.5), (24, 7, 21.5), 6, 4)
    if p.P:
        p.done()
    return got


def film(out, jobs, size=(960, 540), samples=48):
    """In the film's own valley and light. jobs = 'state:view[:shut]', ...   Run on land/land.blend."""
    import land
    sc = bpy.context.scene
    kit.use_gpu(sc)
    with bpy.data.libraries.load(f'{ROOT}/village/village.blend') as (a, b):
        b.collections = ['VILLAGE']
    sc.collection.children.link(b.collections[0])
    print('machines', stand_ins())
    land.haze_everything()
    sc.render.use_persistent_data = True
    for j in jobs:
        st, v, *r = j.split(':')
        S = land.weather(st)
        wet(S['wet'])
        rain(dict(storm=1., after=0.).get(st, .4))
        shutters(float(r[0]) if r else 0.)
        a = VIEWS[v] if v in VIEWS else cam_at(float(v[1:]))
        t = time.time()
        kit.shoot(f'{out}/{st}_{v}.png', a[0], a[1], a[2], size, samples, S['expo'])
        print('SHOT', st, v, round(time.time() - t, 1), 's')


def look(out, views, w=0., size=(960, 540), samples=48, shut=0.):
    sc = bpy.context.scene
    kit.use_gpu(sc)
    if 'floor' not in bpy.data.objects:
        kit.daylight(sc, SUN_EL, SUN_AZ)
        me = bpy.data.meshes.new('floor')
        me.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(kit.plain('floor', kit.srgb(84, 88, 58), .95, scale=.4))
        kit.bake_rest(me)
        sc.collection.objects.link(bpy.data.objects.new('floor', me))
        print('machines', stand_ins())
    wet(w)
    if shut:
        shutters(shut)
    sc.cycles.use_auto_tile = False
    for v in views:
        a = VIEWS[v] if v in VIEWS else house_cam(v) if v[0] in 'hb' and v[1:].isdigit() else cam_at(float(v[1:]))
        kit.shoot(f'{out}/{v}{"_wet" if w else ""}{"_shut" if shut else ""}.png', a[0], a[1], a[2], size, samples)


def house_cam(v):
    """h<i> = house i from the front, b<i> = from behind; everything else that stands is hidden for the picture."""
    n, x, y, r, _ = HOUSES[int(v[1:])]
    s = 1 if v[0] == 'h' else -1
    a, b, w, d = FOOT[n]
    k = max(w, d * 1.2) / 9.
    A = rotz(r)
    t = f'{int(v[1:]):02d}'
    for o in [o for o in bpy.data.objects if o.name.startswith('VIL_')]:
        o.hide_render = not o.name.startswith((f'VIL_house_{t}', f'VIL_shutter_{t}_', 'VIL_ground', 'VIL_paving', 'VIL_grass'))
    p = A @ np.array([-5.2 * k + a, -s * (d / 2 + 7.6 * k), 0]) + (x, y, 4.0)
    q = A @ np.array([a, b * .5, 0]) + (x, y, 2.6)
    return tuple(p), tuple(q), 27


def cam_at(t):
    import json
    K = json.load(open(f'{ROOT}/flow/camera.json'))
    k = min(K, key=lambda q: abs(q['t'] - t))
    return k['pos'], k['target'], k['lens']


VIEWS = dict(
    swing=((-9.5, -6.0, 3.6), (-16.2, .4, 4.2), 26), boot=((-14.2, 8.2, 2.7), (-18.7, 4.0, .9), 32), oxboot=((10.4, 17.4, 3.2), (15.8, 14.0, 2.0), 28), well=((-1.6, -3.2, 2.3), (-6.8, -6.0, .9), 30), seat=((-11.4, 5.2, 1.7), (-15.8, -.2, 1.3), 30),
    puddle=((6.0, -3.4, 3.6), (6.4, 1.6, 0), 30), puddle2=((-9.0, -6.6, 3.4), (-9.4, -1.6, 0), 30),
    wide=((3, -47, 15), (-1.5, 0, 7.5), 21), air=((-10, -44, 30), (-2, -6, 0), 24), air2=((34, -40, 34), (4, -4, 0), 26), square=((-3, -21, 12), (2, 4, 1), 24), balcony=((9.8, -6.8, 9.4), (14, -2.8, 8.2), 35),
    stair=((4.5, -15.5, 5.2), (14, -6, 4.6), 30), roofs=((-3, -14, 11.8), (-22, -22, 7.0), 30), roofs2=((-9, -25, 12), (-21.5, -21, 7.4), 35), down=((8, -8, 13), (-6, 6, 0), 22), north=((2, -4, 10.2), (-4, 20, 3), 26), top=((0, 2, 120), (0, 2.1, 0), 34),
    lane=((-13.6, -21.8, 2.0), (-10.5, -10, 2.0), 28), garden=((7.6, -9.4, 4.4), (0, -15.5, .8), 30), lap=((-13, -10, 6), (-27, -4, 3.5), 26), street=((1.5, 5.5, 1.7), (-6.5, 14, 2.5), 26))


def world_tris(names):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    P, F, n = [], [], 0
    for o in names:
        me = o.data
        q = np.empty(len(me.vertices) * 3, 'f')
        me.vertices.foreach_get('co', q)
        q = q.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, 'i')
        me.loop_triangles.foreach_get('vertices', t)
        P.append(q)
        F.append(t.reshape(-1, 3) + n)
        n += len(q)
    return BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(F).tolist()), len(F)


def check():
    """Camera path against everything of the village; houses against houses."""
    import json
    bpy.context.view_layer.update()
    F = footprints()
    n = len(HOUSES)
    names = [h[0] for h in HOUSES] + ['OLD']
    for i in range(len(F)):                                           # plan: corners and edges of one inside another
        x, y, w, d, r = F[i]
        u = np.linspace(-.5, .5, 25)
        q = np.concatenate([np.column_stack([u * w, 0 * u + s * d / 2]) for s in (-1, 1)] + [np.column_stack([0 * u + s * w / 2, u * d]) for s in (-1, 1)]) @ rotz(r)[:2, :2].T + (x, y)
        for j in range(len(F)):
            if i != j:
                e = rect_dist(q, *F[j]).min()
                if e < .8 and i < j:
                    print('CLOSE houses', i, names[i], j, names[j], round(float(e), 2))
        lane = min(float((seg_dist(q, p) - ww).min()) for p, ww in LANES)
        if lane < -.45:
            print('LANE under house', i, names[i], round(lane, 2))
        g = min(float(rect_dist(q, *gg[:5]).min()) for gg in GARDENS)
        if g < .1:
            print('GARDEN under house', i, names[i], round(g, 2))
    for i, gg in enumerate(GARDENS):                                  # gardens on lanes or on each other
        u = np.linspace(-.5, .5, 21)
        q = np.concatenate([np.column_stack([u * gg[2], 0 * u + s * gg[3] / 2]) for s in (-1, 1)] + [np.column_stack([0 * u + s * gg[2] / 2, u * gg[3]]) for s in (-1, 1)]) @ rotz(gg[4])[:2, :2].T + gg[:2]
        l = min(float((seg_dist(q, p) - w).min()) for p, w in LANES)
        o = min([float(rect_dist(q, *h[:5]).min()) for j, h in enumerate(GARDENS) if j != i])
        if l < -.1 or o < .2:
            print('GARDEN', i, gg[:2], 'lane', round(l, 2), 'other garden', round(o, 2))
    for nm, L in [('WALL', [w[:2] for w in WALLS]), ('FENCE', FENCES)]:
        for pts in L:
            for a, b in zip(pts[:-1], pts[1:]):
                q = np.array(a) + np.linspace(0, 1, 60)[:, None] * (np.array(b) - np.array(a))
                h = np.min([rect_dist(q, *f) for f in F], 0)
                l = np.min([seg_dist(q, p) - w for p, w in LANES], 0)
                c = np.min([rect_dist(q, *gg[:5]) for gg in GARDENS], 0)
                if h.min() < .15 or l.min() < 0 or c.min() < .1:
                    print(nm, a, b, 'house', round(float(h.min()), 2), 'lane', round(float(l.min()), 2), 'garden', round(float(c.min()), 2))
    for n, x, y, *_ in THINGS:
        q = np.array([[x, y]])
        e, c = min(float(rect_dist(q, *f)[0]) for f in F), min(float(rect_dist(q, *gg[:5])[0]) for gg in GARDENS)
        if e < .1 or (c < .3 and n not in ('hive', 'henhouse')):
            print('THING', n, (x, y), 'house', round(e, 2), 'garden', round(c, 2))
    for x, y, s, k in FRUIT + GREENS:
        e = min(float(rect_dist(np.array([[x, y]]), *f)[0]) for f in F)
        l = min(float((seg_dist(np.array([[x, y]]), p) - w)[0]) for p, w in LANES)
        if e < 1.1 or l < .1:
            print('TREE', (x, y), 'house', round(e, 2), 'lane', round(l, 2))
    try:
        K = json.load(open(f'{ROOT}/flow/camera.json'))
    except FileNotFoundError:
        return
    obs = [o for o in bpy.data.collections['VILLAGE'].all_objects if o.type == 'MESH' and len(o.data.polygons)]
    T, _ = world_tris(obs)
    worst = []
    for k in K:
        q = T.find_nearest(k['pos'])
        worst.append((q[3], k['t'], tuple(round(v, 2) for v in k['pos']), tuple(round(v, 2) for v in q[0])))
    worst.sort()
    print('CAMERA nearest', *worst[:6], sep='\n   ')
    tree = np.array([[*TREE]])
    d = min((np.hypot(k['pos'][0] - TREE[0], k['pos'][1] - TREE[1]), k['pos'][2], k['t']) for k in K)
    print('TREE old, camera comes to', [round(float(v), 2) for v in d], '(distance in plan, height, time); crown radius 3.4, top 7.6')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['build']
    if a[0] == 'build':
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build(f'{ROOT}/village/village.blend')
    elif a[0] == 'check':
        check()
    elif a[0] == 'film':
        film(a[1], a[2].split(','), (int(a[3]), int(a[3]) * 9 // 16) if len(a) > 3 else (960, 540), int(a[4]) if len(a) > 4 else 48)
    elif a[0] == 'look':
        look(a[1], a[2].split(','), float(a[3]) if len(a) > 3 else 0., (int(a[4]), int(a[4]) * 9 // 16) if len(a) > 4 else (960, 540), int(a[5]) if len(a) > 5 else 48, float(a[6]) if len(a) > 6 else 0.)
