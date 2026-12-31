"""Finds the paths of the flock (birds.npy) and checks them: python3 src/people/birdplan.py [check]     plain Python, seconds
A bird may never cover the head or chest of a person in the picture between 38 and 2.5, must be above the awnings, and not before the headline or the Earth in the first picture."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from common import film, plan          # noqa: E402
from people import crowd, nearest      # noqa: E402

# ---- the flock that wheels over the square. Every bird flies its own ellipse: middle, half axes, angle at t = 0, turn a second, height, climb.
# The table comes from birdplan.py: no bird covers a head or a chest between 38 and 2.5, all are above the awnings, 14 to 25 m away in the first picture, none before the headline.
try:
    FLOCK = [dict(zip(("cx", "cy", "rx", "ry", "a0", "w", "z", "up", "beat", "ph", "seed"), r)) for r in np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "birds.npy")).tolist()]
except OSError:
    FLOCK = []
WALKERS = [(-9.2, -38.4, 40, "peck"), (-8.6, -38.9, 100, "walk"), (6.8, -40.6, 200, "walk"), (7.3, -40.2, 260, "peck"), (7.0, -41.3, 330, "sit"), (-4.0, -19.0, 20, "peck"), (-3.4, -18.6, 80, "peck"), (3.0, -17.2, 140, "peck")]


def state(b, t):
    """place, direction, bank (degrees, + = right wing down), wing phase of a flying bird"""
    a = b["a0"] + b["w"] * t
    pos = np.array([b["cx"] + b["rx"] * math.cos(a), b["cy"] + b["ry"] * math.sin(a), b["z"] + b["up"] * t + .35 * math.sin(.9 * t + b["ph"] * 6.3) + .015 * math.sin(2 * math.pi * b["beat"] * t)])
    v = b["w"] * np.array([-b["rx"] * math.sin(a), b["ry"] * math.cos(a)])
    acc = -b["w"] ** 2 * np.array([b["rx"] * math.cos(a), b["ry"] * math.sin(a)])
    s = math.hypot(*v)
    side = (v[0] * acc[1] - v[1] * acc[0]) / s                          # + = pull to the left
    return pos, v, -math.degrees(math.atan2(side, 9.81)), (b["ph"] + b["beat"] * t) % 1


TT = np.arange(-2.5, 2.51, .1)
W, H = 2560, 1440
KEYS = ("cx", "cy", "rx", "ry", "a0", "w", "z", "up", "beat", "ph", "seed")
TALL = {"k01": 1.22, "k02": 1.12, "h03": 1.14, "r01": 1.3, "h04": 1.69}


def px(P, t):
    return [float(v) for v in nearest.project(P, t)]


def persons(t):
    """head and chest of everybody in the picture: left, right, top, bottom, distance"""
    L = []
    for p in crowd.PEOPLE + crowd.FAR:
        x, y, z, h = crowd.place(p, t)
        k = TALL.get(p["id"], 1.80) + (.6 if p["id"] == "k10" else 0)
        cy = film.cam("city", t % film.END)[0][1]
        if y < cy + 2:
            continue
        a, b, d = px((x, y, z + k), t)
        a2, b2, _ = px((x, y, z + k * .62), t)
        r = .30 / d / film.HALF * W / 2
        if -50 < a < W + 50 and b2 > 0 and b < H:
            L.append((a - r, a + r, b, b2, d))
    return np.array(L)


CROWD = {}


def box(pos, t, size=.36):
    """picture of a bird with open wings: middle, half width; None = not in the picture"""
    c = np.array(film.cam("city", t % film.END)[0], float)
    if pos[1] < c[1] + .5:
        return None
    u, v, d = px(pos, t)
    r = size / d / film.HALF * W / 2
    return (u, v, d, r) if -r < u < W + r and -r < v < H + r else None


def covers(pos, t, size=.36):
    b = box(pos, t, size)
    if b is None:
        return False
    u, v, d, r = b
    k = round(float(t), 2)
    if k not in CROWD:
        CROWD[k] = persons(k)
    L = CROWD[k]
    m = (L[:, 4] > d) & (L[:, 0] < u + r) & (L[:, 1] > u - r) & (L[:, 2] < v + r) & (L[:, 3] > v - r)
    return bool(m.any())


def good(b):
    for t in TT:
        t = float(round(t, 2))
        pos = state(b, t)[0]
        c = np.array(film.cam("city", t % film.END)[0], float)
        far = np.linalg.norm(pos - c)
        q = box(pos, t)
        if pos[1] > -4 or abs(pos[0]) > 17 or pos[2] < 4.9 or far < 5:
            return False
        if q is None:
            continue
        if far < (14 if -.6 <= t else 9) or covers(pos, t):
            return False
        if -.35 <= t <= .45:
            u, v, d, r = q
            if far > 25.5 or v + r > 905:                                 # above the awnings
                return False
            if (1090 - r < u < 1470 + r and 270 - r < v < 670 + r) or (960 < u + r and u - r < 1600 and v - r < 200):
                return False                                             # headline, Earth, the big sign
    return True


def find(n=8, seed=3):
    r = np.random.default_rng(seed)
    F, at = [], []
    for k in range(60000):
        b = dict(cx=r.uniform(-3, 3), cy=r.uniform(-24.5, -19.5), rx=r.uniform(7.5, 12), ry=r.uniform(3.5, 6), a0=r.uniform(0, 2 * math.pi), w=-r.uniform(.62, .85), z=r.uniform(5.6, 11.5), up=r.uniform(-.12, .28), beat=r.uniform(5.6, 7.4), ph=r.random(), seed=100 + len(F))
        q = box(state(b, 0.0)[0], 0.0)
        if q is None or not (90 < q[0] < W - 90) or not 60 < q[1] < 880:
            continue
        if any(math.hypot(q[0] - a[0], q[1] - a[1]) < 190 for a in at) or sum(abs(q[0] - a[0]) < 420 for a in at) > 2:
            continue
        if good(b):
            F.append(b); at.append(q)
            if len(F) == n:
                break
    return F


if __name__ == "__main__":
    f = os.path.join(HERE, "birds.npy")
    if "check" not in sys.argv:
        best = None
        for s in range(3, 9):
            F = find(seed=s)
            print("try", s, len(F), "birds")
            if best is None or len(F) > len(best):
                best = F
            if len(F) >= 8:
                break
        np.save(f, np.array([[b[k] for k in KEYS] for b in best]))
        FLOCK[:] = best
    bad = 0
    for t in TT:
        t = float(round(t, 2))
        for b in FLOCK:
            bad += covers(state(b, t)[0], t)
        for x, y, h, k in WALKERS:
            if covers((x, y, plan.KERB + .16), t, .17):
                bad += 1
                print(f"walking bird at {x}, {y} covers somebody at {t}")
    for b in FLOCK:
        q = box(state(b, 0.0)[0], 0.0)
        print("t = 0:", "not in the picture" if q is None else f"{q[0]:.0f},{q[1]:.0f}  {q[2]:.1f} m, {2 * q[3]:.0f} px wide")
    print("birds before a head or chest from 38 to 2.5:", bad)
