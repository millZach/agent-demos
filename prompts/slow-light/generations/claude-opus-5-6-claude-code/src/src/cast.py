"""Who stands where, and where they came from. Plain numpy, used by the land (tracks), the plants, the air, the sound and the film.
Metres. heading in degrees, 0 = towards the mountains (+Y), 90 = right (+X). Since 22 Dec, 16:00 the giants themselves come from giant/cast_new.py; everything about their movement (place, feet, nose at any moment) from designb/moves/<name>.npz and prints.json (air/herd.py shows how to read them without Blender)."""
import math, pathlib, sys
import numpy as np
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))
from giant import cast_new as _new
# name: way walked so far, last point = where it is at its own time 0; pose; size; stand: does not walk on
def _way(g):
    """The points of its way up to where it is at te = 0."""
    P = np.asarray(g["way"], float)
    if "at" in g: return [(float(p[0]), float(p[1])) for p in P]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = min(g.get("start", L[-1]), L[-1]); k = int(np.searchsorted(L, s)); k = min(max(k, 1), len(P) - 1); f = (s - L[k - 1]) / (L[k] - L[k - 1]); e = P[k - 1] + (P[k] - P[k - 1]) * f; Q = [q for q in P[:k] if np.hypot(*(q - e)) > 4]; return [(float(q[0]), float(q[1])) for q in Q] + [(float(e[0]), float(e[1]))]
GIANTS = {n: dict(way=_way(g), pose=dict(hero="strip", graze="graze", listen="listen", walk="walk")[g["do"]], size=g["size"], stand="at" in g, at=g.get("at")) for n, g in _new.GIANTS.items()}
# the ways that are pressed into the finished land (it was made with these and is frozen): only for tracks()
LAND = dict(
    hero=dict(way=[(-60, 30), (-42, 25), (-24, 19.5), (-14, 16.6), (-7.5, 17.0)], size=1.0), under=dict(way=[(34, 20), (24, 17.5), (15, 15), (6.2, 13.8)], size=.97), left=dict(way=[(-92, 78), (-70, 64), (-52, 53), (-37, 47.5)], size=.96), bank=dict(way=[(-52, 50), (-32, 55), (-16, 58), (-5.5, 61.5)], size=1.03),
    calf=dict(way=[(-50, 46), (-33, 50), (-20, 53.5), (-13, 57)], size=.52), over1=dict(way=[(92, 118), (66, 110), (44, 103), (27, 98)], size=1.0), over2=dict(way=[(110, 124), (82, 118), (60, 112), (43, 108)], size=.9), west=dict(way=[(-131.6, 63), (-105.6, 71), (-79.7, 78.9), (-59.6, 85)], size=1.05))
# herds too far away to need a name: x, y on the steps, how many, spread
HERDS = [(-64, 236, 5, 16), (58, 250, 4, 13), (-20, 300, 3, 10), (96, 402, 6, 22), (-86, 455, 5, 20), (30, 520, 4, 18), (-150, 700, 6, 30), (120, 760, 5, 26)]
STRIDE, SIDE, REACH = 2.5, 1.75, 2.55          # of the tracks in the land: step length, how far the middle pair stands out, how far the front and back foot stand fore and aft
def along(way, step=.1):
    """Even steps along a smooth line through the points: position and heading."""
    P = np.asarray(way, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(P) - 2):
        for t in np.arange(40) / 40: o.append(.5 * (2 * P[i] + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    Q = np.array(o + [P[-2]]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); s = np.arange(0, L[-1], step); q = np.stack([np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])], 1); d = np.gradient(q, axis=0); return q, np.arctan2(d[:, 0], d[:, 1]), s
def place(name):
    """x, y, heading at its own time 0."""
    if GIANTS[name]["at"]: return tuple(GIANTS[name]["at"])
    q, a, s = along(GIANTS[name]["way"]); return (*q[-1], math.degrees(a[-1]))
def tracks(seed=4):
    """Every footprint in the finished land: x, y, radius, depth, darkness (1 fresh and wet, 0 long dry), heading, toes."""
    r = np.random.default_rng(seed); o = []
    for g in LAND.values():
        q, a, s = along(g["way"]); L = s[-1]; k = g["size"]
        for foot, (fx, fy, ph) in enumerate(((0, REACH, 0.0), (SIDE, 0, .25), (0, -REACH, .5), (-SIDE, 0, .75))):
            for u in np.arange(ph * STRIDE * k, L + 3, STRIDE * k):
                i = min(int(u / .1), len(q) - 1); c, n = math.cos(a[i]), math.sin(a[i]); jx, jy = r.normal(0, .10, 2); x, y = q[i, 0] + k * (fx * c + fy * n) + jx, q[i, 1] + k * (-fx * n + fy * c) + jy; back = max(0.0, L - u); o.append((x, y, .64 * k * r.uniform(.94, 1.05), .085 * k ** .7 * r.uniform(.6, 1.2), math.exp(-back / 34) * .85 + .12, a[i] + r.normal(0, .12), 8))
    for w in range(9):                                                                              # old ways the herd has used before, half worn away
        x0, y0, a0 = r.uniform(-70, 60), r.uniform(20, 120), r.uniform(-.9, .9) + (math.pi / 2 if r.random() < .5 else -math.pi / 2); x, y = x0, y0
        for u in range(26):
            a0 += r.normal(0, .05); x += math.sin(a0) * STRIDE * .5; y += math.cos(a0) * STRIDE * .5; sd = (0, SIDE, 0, -SIDE)[u % 4]; o.append((x + sd * math.cos(a0), y - sd * math.sin(a0), .62, .045 * r.uniform(.5, 1.1), .16, a0, 8))
    return np.array(o)
if __name__ == "__main__": T = tracks(); print(len(T), "footprints"); print({n: tuple(round(v, 1) for v in place(n)) for n in GIANTS})
