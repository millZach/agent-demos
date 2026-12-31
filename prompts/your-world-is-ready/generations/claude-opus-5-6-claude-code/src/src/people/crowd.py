"""Who stands and walks where. Pure numbers: PEOPLE = list of dicts. Film seconds; everything is a function of the take, so it runs through the seam.
heading: degrees counter-clockwise from +Y (0 = away from the camera, 180 = towards it)."""
import json
import os
import sys

import numpy as np

from common import plan
from people import cast

rng = np.random.default_rng(20)
KIND = {"h": "stand", "d": "stand", "v": "stand", "r": "stand", "b": "stand", "w": "walk", "k": "walk", "s": "stand", "g": "go"}
CLIP = {c["id"]: c["clip"] for c in cast.CAST}


def kind(i):
    if i[0] == "x":                                                  # the special ones of wallc: child on the shoulders, wheelchair, stroller
        return "walk" if i == "x03" else "stand"
    if i[0] == "n":                                                  # the new ones do all three
        return "walk" if isinstance(CLIP[i], str) else "go" if CLIP[i][0] == "go" else "stand"
    return KIND[i[0]]


_v = {}


def speed(i):
    """metres a second, read from the finished person"""
    if i not in _v:
        from people import person
        try:
            with np.load(person.path(i)) as d:
                _v[i] = float(d["v"])
        except (OSError, ValueError, EOFError):                     # is being built just now
            _v[i] = 1.1
    return _v[i]


_r = {}


def ring(i):
    """pictures in the closed ring of a walker"""
    if i not in _r:
        from people import person
        try:
            with np.load(person.path(i)) as d:
                _r[i] = int(d["frames"])
        except (OSError, ValueError, EOFError):
            _r[i] = 70
    return _r[i]


_w = {}


def way(p):
    """metres a person who waits and then goes has moved, for every TS, in its own axes (from the finished person)"""
    i = (p["id"], p.get("off", 0.0))
    if i not in _w:
        from people import person
        try:
            with np.load(person.path(i[0])) as d:
                w, fps, t0 = d["way"], float(d["fps"]), float(d["take0"])
            _w[i] = w[np.clip(((TS + 3 - t0 + i[1]) * fps).round().astype(int), 0, len(w) - 1)]
        except (OSError, ValueError, EOFError, KeyError):
            s = np.maximum(TS - 1.4, 0) * 1.1 * (kind(i[0]) == "go")
            _w[i] = np.stack([0 * s, s], 1)
    return _w[i] * p.get("scale", 1.0) * np.array([-1 if p.get("mirror") else 1, 1])


PEOPLE = []
W = [c["id"] for c in cast.CAST if c["id"][0] == "w" and c["id"] not in ("w23", "w31")]
S = [c["id"] for c in cast.CAST if c["id"][0] == "s"]
G = [c["id"] for c in cast.CAST if c["id"][0] == "g"]
NEW = [c["id"] for c in cast.CAST if c["id"][0] == "n" and c["id"] != "n40"]          # n40 drives the cab
NW, NG = [i for i in NEW if kind(i) == "walk"], [i for i in NEW if kind(i) == "go"]
NS = [i for i in NEW if kind(i) == "stand" and i not in ("n08", "n11", "n12")]
TALL = {c["id"] for c in cast.CAST if any(k in str(c.get("things")) for k in ())}
UMB = {"w01", "w06", "w14", "w21", "w24", "s07", "s10", "g01", "g04", "g08", "g10", "g12", "n09", "n17", "n35", "n54", "n81"}
LONG = {"w23": .5, "w30": .8, "w31": .8, "x02": .55, "x03": .85}
TS = np.arange(-3.0, 8.3, .25)                      # film seconds that are checked (-3 = 37.5)
# things of the square people have to walk round: x, y, radius
HIDDEN = (-10.6, -6.2, -19.9, -15.8)                                    # behind the stall with the dolls: its awning would cut off their heads in the first picture
BLOCK = [(*plan.MARKS["pretzel"], 1.7), (*plan.MARKS["souvenirs"], 1.9)]


def where(p, t):
    """x, y, heading at film second t (-3 .. 8.25)"""
    if p["kind"] == "walk":
        s = p["v"] * t
        h = np.radians(p["h"])
        return p["x"] - np.sin(h) * s, p["y"] + np.cos(h) * s, p["h"]
    return p["x"], p["y"], p["h"]


def track(p):
    h = np.radians(p["h"])
    if p["kind"] == "walk":
        x, s = 0 * TS, p["v"] * TS
    else:                                                            # who stands shifts a little too
        x, s = way(p).T
    return np.stack([p["x"] + np.cos(h) * x - np.sin(h) * s, p["y"] + np.sin(h) * x + np.cos(h) * s], 1)


def radius(p):
    return .62 if p["id"] in UMB else LONG.get(p["id"], .34)


def in_street_b(T):
    m = (T[:, 1] > -33.2) & (T[:, 1] < -23.8) & (np.abs(T[:, 0]) < 24)
    return m


def fits(p, strict=1.0):
    T = track(p)
    b = in_street_b(T)
    if p["kind"] == "walk" and (b & (TS < 1.3)).any():
        return False
    if p["kind"] == "walk" and ((T[:, 1] > -29.5) & (T[:, 1] < -23.8) & (np.abs(T[:, 0]) > 21) & (np.abs(T[:, 0]) < 29) & (TS < 4.5)).any():      # the cab leaves the picture there
        return False
    if p["kind"] == "walk":                                    # not through the stream of cars on the right
        m = (T[:, 0] > 11.4) & (T[:, 0] < 22.3) & (T[:, 1] > -95)
        if m.any():
            return False
        m = (np.abs(T[:, 0]) < 9.6) & (T[:, 1] > -2.4) & (T[:, 1] < 34)
        if m.any() and T[:, 1].max() > .3:
            return False
    m = np.abs(TS) < (.3 if p["kind"] == "walk" else .8)
    if ((T[m, 0] > HIDDEN[0]) & (T[m, 0] < HIDDEN[1]) & (T[m, 1] > HIDDEN[2]) & (T[m, 1] < HIDDEN[3])).any():
        return False
    for x, y, r in BLOCK:
        if (np.hypot(T[:, 0] - x, T[:, 1] - y) < r + .2).any():
            return False
    r0 = radius(p)
    if p["kind"] != "walk" and ((T[:, 1] < -23.6) & (T[:, 1] > -33.4) & (np.abs(T[:, 0]) > 20) & (TS < 2)).any():      # where the cross street meets the avenues
        return False
    near = np.where((TS > -.6) & (TS < 4), 1.0, .72)
    both = np.where(TS < 4.6, near, 0)                                   # the two sides of the crossing meet when the square is small already
    for q in PEOPLE:
        lim = max(r0 + radius(q), .62) if not (r0 > .5 and radius(q) > .5) else 1.12
        if p.get("grp") is not None and p.get("grp") == q.get("grp"):
            lim = min(lim, .60)
        d = np.hypot(*(T - q["T"]).T)
        if (d < lim * (both if p["kind"] == q["kind"] == "go" else near) * strict).any():
            return False
    return True


def put(id, x, y, h, grp=None, force=False, **k):
    p = dict(id=id, x=float(x), y=float(y), h=float(h), kind=kind(id), grp=grp, seed=int(rng.integers(1 << 30)), **k)
    p.setdefault("scale", 1.0)
    if p["kind"] == "walk":
        p.setdefault("rate", float(rng.uniform(.94, 1.06)))
        p["v"] = speed(id) * p["rate"] * p["scale"]
        p["phase"] = float(rng.uniform(0, 1))
    p.setdefault("off", 0.0)
    p["T"] = track(p)
    if not force and not fits(p):
        return None
    PEOPLE.append(p)
    return p


used = {}


def pick(pool, x, y, far=9.0):
    """somebody who is not already standing near by"""
    best, bs = None, -1e9
    for i in rng.permutation(pool):
        i = str(i)
        d = min([np.hypot(x - a, y - b) for a, b in used.get(i, [])] or [99])
        s = d + rng.uniform(0, 5) - 14.0 * len(used.get(i, []))                 # everybody once before somebody comes twice
        if s > bs:
            best, bs = i, s
    return best


def fill(n, area, pool, head, spread=12, tries=900, group=.3, **k):
    x0, x1, y0, y1 = area
    m = 0
    for _ in range(tries):
        if m >= n:
            break
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        i = pick(pool, x, y)
        h = (head[int(rng.integers(len(head)))] if not callable(head) else head(x, y)) + rng.normal(0, spread)
        first = not used
        extra = {}
        if len(used.get(i, [])):                                  # somebody seen before: other size, colours, turned round
            extra = dict(scale=float(rng.uniform(.95, 1.05)), mirror=bool(rng.random() < .5), dye=True)
        p = put(i, x, y, h, **extra, **k)
        if p is None:
            continue
        used.setdefault(i, []).append((x, y))
        m += 1
        if rng.random() < group:                                    # company: walks or stands beside
            j = pick([q for q in pool if q != i], x, y)
            a = np.radians(h)
            s = 1 if rng.random() < .5 else -1
            dx = .66 + .2 * rng.random() + (.4 if i in UMB or j in UMB else 0)
            e = dict(extra) if len(used.get(j, [])) else {}
            if p["kind"] == "walk" and kind(j) == "walk":
                rate = p["v"] / speed(j)
                if not .8 < rate < 1.25:
                    continue
                e["rate"] = float(rate / e.get("scale", 1.0))
            q = put(j, x + np.cos(a) * dx * s, y + np.sin(a) * dx * s, h + (0 if p["kind"] == "walk" else -s * rng.uniform(20, 80)), grp=len(PEOPLE), **e, **k)
            if q:
                used.setdefault(j, []).append((q["x"], q["y"]))
                m += 1
    return m


def by_hand(id, x, y, h, **k):
    p = put(id, x, y, h, force=True, **k)
    used.setdefault(id, []).append((x, y))
    return p


def dice():
    """the first throw, once; what came out is kept in places.json, so that nothing jumps to another place when a body is built again"""
    # ---------------------------------------------------------------- 1. fixed places near the camera
    c = plan.MARKS["child"]
    by_hand("s03", c[0], c[1], 4, tag="carrier")
    by_hand("k10", c[0], c[1], 4)
    by_hand("r01", 3.3, -39.4, -8)
    by_hand("w31", -9.5, -44.5, -70)
    by_hand("n30", plan.MARKS["pretzel"][0] + .15, plan.MARKS["pretzel"][1] + .78, 172, dye=True)              # the two who sell
    by_hand("n27", plan.MARKS["souvenirs"][0] - .5, plan.MARKS["souvenirs"][1] + .95, 186, mirror=True)
    ph = plan.MARKS["photo"]
    by_hand("n08", *ph[0], -14, dye=True)
    by_hand("n20", *ph[1], 12, dye=True, mirror=True)
    by_hand("n29", *ph[2], 2, dye=True)
    TURN = {i: (CLIP[i][5] if len(CLIP[i]) > 5 else 0) for i in NG}
    ONCE = {"n21", "n22", "n23", "n24", "n25", "n26", "n27", "n28", "n29", "n30"}      # these stand only here in their own colours, all others are met again on the far side
    # the near kerb, seen from behind and above: heads and umbrellas at the lower edge of the first frame
    # the boldest already stand in the roadway, so that their heads and shoulders are in the picture; lane B2 (y -30.4) stays free for the rider
    # who waits sideways turns on the first steps: heading + TURN = straight over the crossing
    for i, x, y, h in (("n26", -9.3, -31.45, -4), ("n14", -7.75, -31.95, 80), ("n15", -6.1, -31.40, -60), ("n09", -4.75, -32.2, -8), ("n10", -4.05, -32.25, 10), ("n21", -3.0, -31.35, -3), ("n24", -2.15, -31.6, 4), ("n22", -1.15, -31.45, -5), ("n03", 1.05, -32.2, -80), ("n04", 1.95, -32.15, 84),
                       ("n25", 2.95, -31.40, 5), ("n23", 3.75, -31.70, -4), ("n17", 5.0, -31.95, -80), ("n13", 6.25, -31.45, -70), ("n16", 7.35, -31.75, 70), ("n29", 8.75, -32.2, -5)):
        by_hand(i, x, y, h, dye=i not in ONCE, mirror=False)
    for i, x, y, h in (("n20", -6.6, -33.7, 40), ("n28", -3.75, -34.2, -60), ("n27", -3.05, -34.0, 75), ("n05", .3, -33.6, -30), ("n06", 3.9, -33.9, 16), ("n01", 7.5, -34.1, 30), ("n19", 9.6, -33.7, -50), ("n30", -8.6, -34.0, 10)):
        by_hand(i, x, y, h, dye=i not in ONCE)
    fill(16, (-10.5, 10.5, -34.9, -33.5), NS + NG, lambda x, y: float(rng.choice([-70, -35, 0, 25, 60])), 10, group=.2)
    used.clear()
    # the front row of the far plaza, little scenes (h: 0 = back, 90 = looks to the left, -90 = to the right, 180 = at us)
    # in the first picture the cab hides x -1.9 .. 4.0, so what matters stands left and right of it
    for i, x, y, h, k in (
            ("n08", -11.75, -22.35, -24, 0), ("n07", -10.35, -20.45, 160, 0),               # takes a picture up to the sign, the friend laughs at us
            ("n11", -9.55, -22.45, -78, 0), ("n12", -9.07, -22.36, 100, 0),                  # a hand on the shoulder of the child
            ("n03", -6.55, -22.55, -122, 0), ("n04", -5.62, -22.45, 108, 0),                # two in conversation, open to us
            ("n01", -3.55, -22.75, 128, 0),                                                 # P1 looks up at the sign on the left
            ("n02", -2.55, -22.35, -42, 0),                                                 # P2 looks at her phone
            ("n09", -.95, -21.95, -10, 0), ("n10", -.26, -21.98, 12, 0),                    # a couple under one umbrella, looks up at the signs
            ("n06", 6.75, -22.35, -28, 0), ("n18", 7.75, -22.75, 14, 0), ("n19", 8.75, -22.3, 112, 0),      # at the pretzel cart
            ("n05", 9.85, -23.0, -72, 0),                                                   # waits for the avenue
            ("n20", 10.75, -22.2, 158, 0),                                                  # talks on the phone
            ("n13", 4.45, -23.2, 105, 0), ("n14", 5.45, -23.25, 262, 0), ("n15", -4.55, -23.2, 120, 0), ("n16", -7.75, -23.25, 250, 0), ("n17", 2.4, -23.1, 100, 0)):    # wait for the light, turn and come over
        by_hand(i, x, y, h)
    for i, x, y, h in (("n31", -7.3, -21.35, 172), ("n38", 5.9, -21.2, 186), ("n36", -4.6, -20.9, 160)):             # these come out of the crowd towards us
        put(i, x, y, h)
    by_hand("h01", 1.15, -20.0, 250)
    by_hand("h02", 1.15 + .37 * np.sin(np.radians(70)), -20.0 - .37 * np.cos(np.radians(70)), 70)
    fill(5, (-9, 9, -21.75, -20.9), NW, [90, -90], 3, group=0, tries=4000)               # they pass close behind the front row
    fill(7, (-9, 9.5, -22.0, -19.0), NW, [90, -90, 80, -98, 12, -20, 160], 8, group=.25)
    fill(12, (-10, 9.5, -21.6, -18.0), NS, lambda x, y: float(rng.choice([-120, -90, -60, -20, 0, 30, 70, 100, 125])), 12, group=.6)
    # ---------------------------------------------------------------- 2. the plaza behind the crossing
    fill(20, (-21, 11, -20.5, -13.8), NW, [90, -90, 78, -100, 168, 12], 14)
    fill(28, (-20, 10.8, -19.5, -13.6), NS, lambda x, y: rng.uniform(-130, 130), 0, group=.6)
    fill(9, (-7, 7, -14, -2.8), NW, [0, 180], 8)
    fill(20, (-9.2, 9.2, -2.3, -.3), NW + W[::4], [90, -90], 5)
    # ---------------------------------------------------------------- 3. pavements left and right
    fill(26, (-25.6, -22.3, -52, -13.6), NW + W[::3], [0, 180], 3)
    fill(6, (-25.6, -22.3, -44, -14), NS, [90, -90, 180], 30)
    fill(30, (22.7, 25.7, -52, -3.5), NW + W[1::3], [0, 180], 3)
    fill(8, (22.7, 25.7, -40, -5), NS, [90, 60, 180], 30)
    # corners where people wait for the avenue
    fill(5, (10.3, 11.3, -22.3, -18.8), NS + NG, [-90], 12)
    fill(5, (10.3, 11.3, -38.2, -34.8), NS + NG, [-90], 12)
    # ---------------------------------------------------------------- 4. the near plaza, comes into view while we fly backwards
    fill(30, (-21, 11, -47, -36.2), NW, [90, -90, 0, 180, 170, -80, 100], 12)
    fill(18, (-20, 10.8, -47, -36.4), NS, lambda x, y: float(rng.choice([-150, -110, -75, -30, 0, 35, 80, 115, 145])), 14, group=.6)
    fill(46, (-21, 11, -70, -47), NW, [90, -90, 0, 180, 170, -80, 100], 12)
    fill(22, (-20, 10.8, -68, -47), NS, lambda x, y: rng.uniform(-120, 120), 0, group=.5)
    # children beside somebody
    for i in ("k01", "k02", "k01", "k02"):
        for _ in range(300):
            q = PEOPLE[int(rng.integers(len(PEOPLE)))]
            if q["kind"] != "walk" or q["id"][0] not in "wn" or q["id"] in UMB or not .8 < q["v"] < 1.15 or q["y"] < -47:
                continue
            a = np.radians(q["h"])
            s = 1 if rng.random() < .5 else -1
            r = dict(rate=float(q["v"] / speed(i)), dye=len(used.get(i, [])) > 0)
            if r["rate"] > 1.5:
                r["rate"] /= 1
            n = put(i, q["x"] + np.cos(a) * .56 * s, q["y"] + np.sin(a) * .56 * s, q["h"], grp=q["grp"], **r)
            if n:
                used.setdefault(i, []).append((n["x"], n["y"]))
                break
    # ---------------------------------------------------------------- 5. the bent pavements behind, far away: straight coordinates, bent when they are placed
    for side, x0, x1, n in (("R", 22.6, 25.8, 70), ("L", -25.8, -22.6, 70), ("L", -11.4, -9.8, 10), ("R", 9.8, 11.4, 10)):
        for _ in range(n):
            lim = 30 if abs(x0) < 12 else 170
            y = 1.0 + (lim - 1) * rng.random() ** 1.6
            i = str(rng.choice(W))
            up = rng.random() < .5
            FAR.append(dict(id=i, side=side, x=float(rng.uniform(x0, x1)), y=float(y), h=0.0 if up else 180.0, kind="walk", v=speed(i), rate=1.0, phase=float(rng.random()), seed=int(rng.integers(1 << 30)), dye=True,
                            scale=float(rng.uniform(.95, 1.05)), mirror=bool(rng.random() < .5), off=0.0))


FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "places.json")
FARSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "farset.json")
KEEP = ("id", "x", "y", "h", "kind", "grp", "seed", "scale", "rate", "phase", "off", "mirror", "dye", "tag", "side", "v")


def freeze():
    """python3 crowd.py freeze: throws the dice again and keeps the result"""
    with open(FILE, "w") as o:
        json.dump(dict(people=[{k: p[k] for k in KEEP if k in p} for p in PEOPLE], far=[{k: p[k] for k in KEEP if k in p} for p in FAR]), o)


def again():
    with open(FILE) as o:
        d = json.load(o)
    for p in d["people"]:
        if p["kind"] == "walk":
            p["v"] = speed(p["id"]) * p["rate"] * p["scale"]
        p["T"] = track(p)
        PEOPLE.append(p)
    step = json.load(open(FARSET)) if os.path.exists(FARSET) else {}                  # who of the far ones walks beside the newspaper boxes and bins instead of through them: number: [x, y] to add (look/far.py)
    for k, p in enumerate(d["far"]):
        a, b = step.get(str(k), (0, 0))
        p["x"], p["y"], p["v"] = p["x"] + a, p["y"] + b, speed(p["id"])
        FAR.append(p)


FAR = []
if os.path.exists(FILE) and "freeze" not in sys.argv:
    again()
else:
    dice()


# ---------------------------------------------------------------- 6. what was wrong in the pictures, one by one (30.12.): everybody else stays exactly where they were
ROOF = [(376, 636, 1040, 1130, -20.0), (1872, 2101, 1035, 1140, -20.4)]           # awning of the dolls and umbrella of the cart in the first picture (2560x1440); behind y


def first(p):
    """place in the first picture: x, top of the head, feet, one metre (points of 2560x1440)"""
    from common import film
    (cx, cy, cz), look = film.cam("city", 0.0)[:2]
    a = np.arctan2(look[2] - cz, look[1] - cy)
    x, y = np.array([np.interp(0, TS, p["T"][:, k]) for k in (0, 1)])
    H = float(cast.BY[p["id"]]["p"]["H"]) if p["id"] in cast.BY else 1.75

    def pr(z):
        d, u = y - cy, z - cz
        f = d * np.cos(a) + u * np.sin(a)
        return 1280 + (x - cx) / f / film.HALF * 1280, 720 - (u * np.cos(a) - d * np.sin(a)) / f / film.HALF * 1280, 1280 / f / film.HALF
    g = ground(x, y)
    X, top, m = pr(g + H * p["scale"])
    return X, top, pr(g)[1], m


def headless(p):
    """the edge of a stall cuts off exactly the head"""
    if p["T"][12, 1] < -20 or p["T"][12, 1] > 40:
        return False
    X, top, feet, m = first(p)
    return any(a - .10 * m < X < b + .10 * m and t - .05 * m < top + .13 * m < e + .06 * m and feet > e + 12 for a, b, t, e, y in ROOF)


def repair():
    by = {}
    for p in PEOPLE:
        by.setdefault(p["id"], []).append(p)
    # the three special ones take the places of the old ones
    for old, new in (("s03", "x01"), ("r01", "x02"), ("w31", "x03")):
        for p in by.get(old, []):
            p.update(id=new, dye=None, mirror=False, scale=1.0)
            if kind(new) == "walk":
                p.update(rate=1.0, v=speed(new))
    PEOPLE[:] = [p for p in PEOPLE if p["id"] != "k10"]
    # no umbrella in front of the bright windows at the far end: shaft and hand are thinner than a point there
    plain = [i for i in NW if i not in UMB]
    for k, p in enumerate(PEOPLE):
        if p["id"] in UMB and p["y"] > -9 and p["kind"] == "walk":
            i = sorted(plain, key=lambda i: abs(speed(i) * p["rate"] - p["v"]))[k % 4]
            p.update(id=i, dye=True, rate=p["v"] / speed(i) / p["scale"])
    for p in PEOPLE:                                                     # these two stood in each other's coats
        if p["id"] in ("n27", "n28") and abs(p["y"] + 34.1) < .2 and -4 < p["x"] < -2.9:
            p["x"] += -.32 if p["id"] == "n28" else .22
        if p["id"] == "h02" and abs(p["x"] - 1.4977) < .01:               # the hugging two: 42 cm from middle to middle, at 37 the jacket came through the coat and the hand ended behind the back
            p["x"], p["y"] = 1.15 + .42 * np.sin(np.radians(70)), -20.0 - .42 * np.cos(np.radians(70))
        if p["id"] == "n10" and (abs(p["x"] + .26) < .01 or abs(p["x"] + 4.05) < .01):      # the two under one umbrella sway towards each other: 36 cm was too near
            p["x"] += .15
        if p["id"] == "n12" and abs(p["y"] + 22.36) < .02:              # nearer to the hand that lies on the shoulder
            p["x"], p["y"] = -9.155, -22.35
        p["T"] = track(p)
    for p in [p for p in PEOPLE if headless(p)]:
        PEOPLE.remove(p)
        x, y = p["x"], p["y"]
        for d in sorted(((dx, dy) for dx in np.arange(-3, 3.01, .3) for dy in (0, -.8, -1.6, .8, 1.6)), key=lambda d: np.hypot(*d)):
            p["x"], p["y"] = x + d[0], y + d[1]
            p["T"] = track(p)
            if -21 < p["x"] < 11.2 and not headless(p) and fits(p):
                PEOPLE.append(p)
                break
        said.append((p["id"], round(x, 1), round(y, 1), "-> %.1f %.1f" % (p["x"], p["y"]) if PEOPLE[-1] is p else "left out"))


said = []


def place(p, t):
    """film second -> x, y, z, heading, frame of the person"""
    if "side" in p:
        s = p["v"] * p["scale"] * t * (1 if p["h"] == 0 else -1)
        x, y, r = plan.bend(p["side"], p["x"], p["y"] + s)
        return x, y, plan.KERB, p["h"] + np.degrees(r)
    x, y, h = where(p, t)
    if p["kind"] == "go":                                             # the points themselves go ahead: the ground is asked where the feet are
        w, a = way(p), np.radians(h)
        u, s = np.interp(t, TS, w[:, 0]), np.interp(t, TS, w[:, 1])
        return x, y, ground(x + np.cos(a) * u - np.sin(a) * s, y + np.sin(a) * u + np.cos(a) * s), h
    return x, y, ground(x, y), h


def ground(x, y):
    """pavement or roadway under a point, the kerb is a ramp of 25 cm so that nobody jumps"""
    def inside(a, b, v, e=.12):
        return np.clip((min(v - a, b - v) + e) / (2 * e), 0, 1)
    road = 0.0
    if abs(x) < 60:
        road = max(road, inside(*plan.STREET_A, y) * (1 if x < 22 else 0), inside(*plan.STREET_B, y))
    if y < plan.BEND_Y:
        road = max(road, inside(*plan.AVENUE_R, x))
    return plan.KERB * (1 - road)


MEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mend.json")
_n = {}
for p in sorted((p for p in PEOPLE if p["kind"] == "go"), key=lambda p: abs(np.hypot(p["x"], p["y"] + 22.4))):      # whoever sets off does it a little earlier than their double (the recordings end at 8.3 s)
    p["off"] = (0.0, .55, .28, .8)[_n.get(p["id"], 0) % 4]
    _n[p["id"]] = _n.get(p["id"], 0) + 1
SETTLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settled.json")
if os.path.exists(SETTLED) and os.environ.get("CROWD_MEND", "1") != "0" and "settle" not in sys.argv:      # repaired and mended once, then kept: a body that is built again must not change who stands where (01:55: it did, and the whole crowd did not load)
    with open(SETTLED) as o:
        PEOPLE[:] = json.load(o)
    for p in PEOPLE:
        if p["kind"] == "walk":
            p["v"] = speed(p["id"]) * p["rate"] * p["scale"]
        p["T"] = track(p)
else:
    repair()
    if os.path.exists(MEND) and os.environ.get("CROWD_MEND", "1") != "0":                # nobody walks through chairs, poles and barriers: mend.py
        with open(MEND) as o:
            for m in json.load(o):
                p = PEOPLE[m["n"]]
                if p["id"] != m["id"] and m["n"] == 147 and "settle" in sys.argv:      # far walker without umbrella: the choice by speed fell on another one with the new bodies
                    p.update(rate=p["v"] / speed(m["id"]) / p["scale"], id=m["id"])
                assert p["id"] == m["id"], "mend.json belongs to another crowd: run mend.py again"
                if m.get("gone"):
                    p["gone"] = True
                else:
                    p.update(x=m["x"], y=m["y"], h=m["h"])
                    p["T"] = track(p)
        PEOPLE[:] = [p for p in PEOPLE if not p.get("gone")]
    if "settle" in sys.argv:                                                              # python3 crowd.py settle
        with open(SETTLED, "w") as o:
            json.dump([{k: p[k] for k in KEEP if k in p} for p in PEOPLE], o)
        print(len(PEOPLE), "people settled")
        sys.exit()
# nobody moves in step with their double: the one in the front row plays the recording as it was, the next one backwards, the third from its middle
_n = {}
for p in sorted((p for p in PEOPLE if p["kind"] == "stand"), key=lambda p: abs(np.hypot(p["x"], p["y"] + 22.4))):
    p["play"] = _n.get(p["id"], 0)
    _n[p["id"]] = p["play"] + 1
# two who walk with the same recording are never on the same foot at the same time (their speeds differ a little: compared in the middle of what one sees)
_n = {}
for p in sorted((p for p in PEOPLE if p["kind"] == "walk"), key=lambda p: abs(np.hypot(p["x"], p["y"] + 30))):
    at = lambda f: (f + p["rate"] * 60 * 5.5 / ring(p["id"])) % 1
    for k in range(12):
        if all(abs((at(p["phase"]) - q + .5) % 1 - .5) > .11 for q in _n.get(p["id"], [])):
            break
        p["phase"] = (p["phase"] + .23) % 1
    _n.setdefault(p["id"], []).append(at(p["phase"]))


if __name__ == "__main__":
    if "freeze" in sys.argv:
        freeze()
    print("behind a stall:", *said, sep="\n   ")
    print(len(PEOPLE), "+", len(FAR), "people,", len({p["id"] for p in PEOPLE}), "different")
    from collections import Counter
    print(Counter(p["id"] for p in PEOPLE).most_common(8))
