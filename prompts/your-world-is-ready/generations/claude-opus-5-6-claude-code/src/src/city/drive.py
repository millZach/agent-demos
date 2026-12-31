"""The cars really drive: film/run.py builds the square once, then only numbers change (common/move.py).
cars.add comes here when a film is drawn (move.FILM); a single picture goes the old way.
One matrix per car and second: root (body, glass, lamps, light, cabin, driver hang on it), four wheels that turn as far as the car drives, spray that is thrown up and falls all the time."""
import math

import bpy
import numpy as np
from mathutils import Matrix

from common import film, move

C = {}
AHEAD = 5.6                                                              # seconds that may follow after the one that is built


def back(t):
    """second of the film -> second of this place: 38.5 is -2"""
    return t - film.END if t > film.END / 2 else t


def piece():
    """seconds of the whole piece of film on this square, 37.45 over the join to 8.25. What a car gets (driver, lamps, spray, light inside) is decided over all of it, wherever a job
    begins: run.py builds at the first picture that is missing, and a car must not gain or lose its driver where the next job goes on."""
    return np.linspace(37.45 - film.END, 8.4, 80)


def pose(cars, c, i):
    """seconds -> matrix of the body: along the lane, with the little life of springs and road"""
    a = .61 * i + 1.7

    def f(t):
        t = back(t)
        x, y, h, _ = cars["where"](c, t)
        k = min(c[3] / 6, 1.0)
        z = k * (.0016 * math.sin(9.1 * t + a) + .0011 * math.sin(14.7 * t + 2 * a))
        return Matrix.Translation((x, y, z)) @ Matrix.Rotation(h - math.pi / 2, 4, "Z") @ Matrix.Rotation(k * .0011 * math.sin(7.3 * t + a), 4, "X") @ Matrix.Rotation(k * .0014 * math.sin(5.9 * t + 3 * a), 4, "Y")
    return f


def flat(cars, c):
    def f(t):
        x, y, h, _ = cars["where"](c, back(t))
        return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(h - math.pi / 2, 4, "Z")
    return f


def spray(sc, cars, c, D, seed, dense=1.0):
    """fine drops behind the wheels, each with its own short life, again and again; at any second the cloud looks like the one of cars.spray"""
    rng = np.random.default_rng(seed)
    v, G = c[3], []
    for yy, k in zip(D["wy"], (.55, 1.0)):
        for sd in (-1, 1):
            n = int(16000 * k * dense)
            G.append(np.stack([np.full(n, float(yy)), np.full(n, float(sd)), .06 + .40 * rng.random(n) ** 1.2, rng.random(n) * 7, rng.normal(1.25, .6, n).clip(0) * (v / 8.5), rng.normal(.45, .55, n) * sd,
                               rng.uniform(.55, 1.0, n), rng.random(n) * .10, rng.normal(0, .06, n), rng.random(n) * .1, .0008 + .0022 * rng.random(n) ** 4], 1))
    yy, sd, life, ph, up, side, slow, z0, dx, dy, r = np.concatenate(G).T

    def at(age):
        z = .05 + up * age - 4.9 * age ** 2 * .75 + z0
        P = np.stack([sd * (float(D["W"]) / 2 - .10) + side * age + dx, yy - .22 - v * (1 - np.exp(-age * 5.0)) * slow * .75 - dy, np.maximum(z, -.05)], 1)         # what has fallen waits under the road
        return P

    age = lambda t: np.mod(back(t) + 100 + ph, life)
    m = cars["_m"]
    if "DROP" not in m:
        g = cars["N"]("DROP")
        m["DROP"] = g.done(g.n("BsdfPrincipled", None, Base_Color=(.75, .77, .8, 1), Roughness=.08, IOR=1.33, Specular_IOR_Level=.8).outputs[0])
    o = cars["cloud"](sc, "spray", at(age(move.NOW[0])), r, m["DROP"])
    vel = o.data.attributes.new("velocity", "FLOAT_VECTOR", "POINT")

    def f(t):
        a = age(t)
        o.data.attributes["position"].data.foreach_set("vector", at(a).astype("f4").ravel())
        o.data.attributes["velocity"].data.foreach_set("vector", ((at(a + .002) - at(np.maximum(a - .002, 0))) / .004).astype("f4").ravel())
        o.data.update_tag()
    del vel
    move.call(f)
    move.obj(o, flat(cars, c))
    return o


def add(sc, t, q="draft"):
    cars = C["cars"]
    if not move.FILM[0]:
        return C["add0"](sc, t, q)
    _c = cars["_c"]
    for k in list(_c):
        try:
            _c[k]["det"].name
        except (ReferenceError, KeyError):
            _c.clear(); cars["_m"].clear()
            break
    n = 0
    S = piece()
    for i, c in enumerate(cars["FLEET"]):
        near, seen = 1e9, False
        for u in S:                                                        # built if any second of the film shows it
            cam = film.cam("city", u % film.END)[0]
            x, y, h, _ = cars["where"](c, u)
            d = math.hypot(x - cam[0], y - cam[1])
            near = min(near, d)
            seen |= not (y < cam[1] - 3 or abs(x) > 60 or abs(x) > (y - cam[1]) * film.HALF * 1.3 + 8)
        if not seen:
            continue
        n += 1
        root = cars["car"](sc, c[0], c[4], 0, 0, 0, math.pi / 2, 0, c[5], near < 40, i)
        D = _c[c[0]]["d"]
        zf = {"taxi": .735, "sedan": .68, "suv": .93, "van": .94, "bus": .74}[c[0]]
        if i == 0 or (near < 55 and abs(h % (2 * math.pi) - math.pi / 2) > .5):
            for sx in (-1, 1):
                cars["spot"](sc, root, (sx * .68, float(D["L"]) / 2 + .03, zf), 260 if i == 0 else 120)
        if i == 0:
            cars["cabin"](sc, root, D)
        if near < 48 and c[0] != "bus":
            cars["driver"](sc, root, c[0], D, i)
        body, r = pose(cars, c, i), float(D["r"])
        move.obj(root, body)
        for w in list(cars["WHEELS"]):
            at, under = Matrix.Translation(w.location), flat(cars, c)
            move.obj(w, lambda t, at=at, under=under, c=c, r=r: under(t) @ at @ Matrix.Rotation(-cars["went"](c, back(t)) / r, 4, "X"))
        if c[3] > 5 and near < 40:
            spray(sc, cars, c, D, i)
    print(f"cars: {n}, driving", flush=True)


def install(cars):
    from city import traffic
    traffic.change(cars)                                                 # nobody drives into anybody: other places and softly braking cars
    C.update(cars=cars, add0=cars["add"])
    cars["add"] = add
