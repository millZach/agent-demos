"""The reachers: who, where, how big, what they do and when (22 Dec, 15:35; takes the place of the giants in src/cast.py). Plain numpy.
World metres, x right, y ahead, z up. heading in degrees, 0 = +Y, 90 = +X. Own time te in seconds; the film shows a part at te = t - distance / 4.
  place("hero")        x, y, heading of one that stands          way("under") -> designb.gait.Way with ground, size and start: metres of way already walked at te = 0
  ground(x, y)         level of the undisturbed clay              PRESS          how deep a loaded sole of size 1 stands below it
  prints()             every footprint: name, foot, x, y, heading of the toes, size, own time it was made (standing feet: made long ago, the foot is still in it)"""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(p) for p in (HERE, ROOT, ROOT / "src", ROOT / "land", ROOT / "walk")]
PRESS = .05
GIANTS = dict(
    # hero: feeds from the tall sail LEAF, body three-quarters towards us, front feet 5 m left of our way across the floor
    hero=dict(do="hero", at=(-6.30, 17.85, 115.0), way=[(-60, 30), (-42, 25.6), (-24, 20.8), (-14, 20.4), (-9.6, 19.4), (-6.30, 17.85)], size=1.0, seed=1),
    # under: hidden behind the ledge's edge from the opening view; follows the foot of the wall round the little bay, comes out on our right, we overtake it at 10.4 to 12.5; it stops when the ground begins to shake
    under=dict(do="walk", way=[(12.4, 44), (12.4, 30), (12.5, 19.0), (11.4, 15.6), (8.8, 14.3), (6.4, 14.35), (4.95, 15.7), (4.65, 18.2), (4.6, 24)], start=26.35, stop=(11.2, 12.6), size=.97, seed=2),
    left=dict(do="walk", way=[(-92, 78), (-70, 64), (-52, 53), (-37, 47.5), (-8, 41)], start=62.5, size=.96, seed=3),
    # bank and calf: in the opening picture (2.7 s) to the right of the hero's nose, on the dry near bank of the river, mother in side view with her nose towards the calf
    bank=dict(do="graze", at=(10.8, 54.4, -76.0), way=[(60, 52), (44, 50), (26, 51), (10.8, 54.4)], size=1.03, seed=4),
    calf=dict(do="listen", at=(2.2, 52.6, 75.0), way=[(-30, 40), (-17, 46), (-7, 50), (2.2, 52.6)], size=.52, seed=5),
    over1=dict(do="walk", way=[(92, 118), (66, 110), (44, 103), (27, 98), (0, 90)], start=68.0, size=1.0, seed=6),
    over2=dict(do="walk", way=[(110, 124), (82, 118), (60, 112), (43, 108), (15, 101)], start=69.0, size=.9, seed=7),
    west=dict(do="walk", way=[(-131.6, 63), (-105.6, 71), (-79.7, 78.9), (-59.6, 85), (-30, 94), (0, 103)], start=97.9, size=1.05, seed=8))
LEAF = dict(at=(-1.36, 15.55), blade=(7.9, 11.2), grip=8.1)              # the hero's own tall sail: its foot on the ground = animal space (0, 5.45); its blade from and to (metres above the clay), where the lips hold it. Tall sail 0 of the plants is left out for it
# the hero's clock, in its own time (we stand 16 to 18 m away at first: seen 4 to 4.6 s later; from the gap and the floor 2 to 1 s later)
HERO = dict(graze=(-99, -4.9), lift=(-4.9, -1.3), hook=-.5, torn=.46, chew=(.5, 4.4), lower=(4.4, 7.0), watch=(7.0, 12.2), alarm=(12.2, 13.2), flinch=(13.3, 14.4), after=(14.4, 99))
FOOT = dict(front=1.0, hind=.92, pad=(.88, .86, -.05), length=1.15, width=1.17, ball=.22, toes=((-.375, .05, .52, -10, .32), (-.145, .10, .67, -3, .37), (.145, .10, .67, 3, .37), (.375, .05, .52, 10, .32)))      # metres at size 1, from the middle of the ankle: pad width, length, place of its middle; toes: across, from, to, turned out, width
def place(name): return GIANTS[name]["at"]
_g = {}
def ground(x, y):
    """Smooth level of the clay without footprints and stones: from giant/cache/floor.npz, made by  python giant/cast_new.py floor  (on the farm, a minute)."""
    if not _g: f = np.load(HERE / "cache" / "floor.npz"); _g.update({k: f[k] for k in f.files})
    i, j = (np.asarray(x, float) - _g["x0"]) / _g["step"], (np.asarray(y, float) - _g["y0"]) / _g["step"]; H = _g["h"]; i, j = np.clip(i, 0, H.shape[0] - 1.001), np.clip(j, 0, H.shape[1] - 1.001); a, b = np.floor(i).astype(int), np.floor(j).astype(int); u, v = i - a, j - b
    o = H[a, b] * (1 - u) * (1 - v) + H[a + 1, b] * u * (1 - v) + H[a, b + 1] * (1 - u) * v + H[a + 1, b + 1] * u * v; return float(o) if np.ndim(o) == 0 else o
def way(name):
    from designb import gait
    g = GIANTS[name]; return gait.Way(g["way"], height=ground, size=g["size"], start=g.get("start", 0.0))
def prints(R=None):
    from designb import gait
    if R is None: from reacher import Reacher; R = Reacher()
    o = []
    for n, g in GIANTS.items():
        M, W, k = gait.mover(R, g["seed"]), way(n), g["size"]; S = M.stride * k; end = float(np.linalg.norm(np.diff(np.array(g["way"], float), axis=0), axis=1).sum()) if "at" in g else None
        for q in gait.FEET:
            for i in range(-60, 24):
                u = S * (i + M.beat[q] + M.carry / 2) + (end or 0)      # where the body is above this foot, metres of way past the start (walkers) or past the last point (those that stand)
                if ("at" in g and u > end - S * .45) or ("at" not in g and u / S * M.period > g.get("stop", (99, 99))[0] + 1.0): continue
                if "at" in g: x, y, a = W.at(W.start + u); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); b = M.legs[q]["ball"]; r = gait.chance(M.seed + ord(q[0]) * 3 + ord(q[1]), i, 3) - .5; px, py = (b[0] + .05 * r[0]) * k, (b[1] - .13 + .07 * r[1]) * k; X, a = (x + px * c + py * s, y - px * s + py * c), a + 5 * r[2]
                else: p, a = M.foothold(q, i, W); X = p[:2]
                o.append((n, q, float(X[0]), float(X[1]), float(a), k, float(u / S * M.period) if "at" not in g else -200.0 + (u - end) / S * M.period))
            if "at" in g: x, y, a = g["at"]; c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); b = M.legs[q]["ball"] * k; o.append((n, q, x + b[0] * c + b[1] * s, y - b[0] * s + b[1] * c, a, k, -99.0))
    return o
if __name__ == "__main__":
    if "floor" in sys.argv:
        import shape as S
        from scipy.ndimage import median_filter, gaussian_filter
        st = .25; x, y = np.arange(-150, 130, st), np.arange(4, 130, st); X, Y = np.meshgrid(x, y, indexing="ij"); H = S.height(X.ravel(), Y.ravel()).reshape(X.shape); H = gaussian_filter(median_filter(H, 11), 1.6); np.savez(HERE / "cache" / "floor.npz", h=H.astype(np.float32), x0=x[0], y0=y[0], step=st); print("floor", H.shape, H.min(), H.max())
    P = prints(); print(len(P), "prints"); [print(n, [(q, round(x, 2), round(y, 2), round(a), round(t, 1)) for m, q, x, y, a, k, t in P if m == n][-6:]) for n in GIANTS]
