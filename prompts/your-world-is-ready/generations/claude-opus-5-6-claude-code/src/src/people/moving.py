"""moving.py: the crowd from picture to picture (common/move.py). scene.add() calls crowd_moves() when film/run.py builds the place.
Everybody is built once with stuff.put and stays; per picture only the points of skin, cloth and hair are written, with their speed for the motion blur.
Rules: everything depends on t alone; who is near at any second of -3 .. 8.25 has the full body the whole time, so nothing switches over in the picture."""
import math
import os
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np

from common import film, move, plan
from people import crowd, finer, joined, person, stuff

AHEAD, BACK = 5.4, 1.7                                    # seconds round the one that is built in which somebody has to be in the picture to be made at all
FAR0 = dict(move=(8.5, 26.0), draft=(12.0, 40.0), still=(31.0, 62.0))      # metres: full body, middle body (960x540 needs less than 2560x1440)
_pool = ThreadPoolExecutor(int(os.environ.get("PEOPLE_THREADS", 6)))


def real(t):
    return t - film.END if t > 20 else t


def seen(x, y, cam, more=3.0):
    return y > cam[1] - 1.5 and abs(x) < (y - cam[1]) * film.HALF * 1.25 + more


def track(p, ts):
    return np.array([crowd.place(p, t)[:3] for t in ts])


def mix(A, f, pick, slow):
    """points at stored frame f (may lie between two) and their change per frame"""
    n = A["frames"]
    X = A["X"]
    g = (lambda k: X[k % n][pick].astype("f4")) if bool(A["loop"]) else (lambda k: X[min(max(k, 0), n - 1)][pick].astype("f4"))
    a = int(math.floor(f))
    w = f - a
    p1, p2 = g(a), g(a + 1)
    if slow:                                                            # stored 10 or 20 times a second: a smooth curve through four pictures
        P, V = person.curve(g(a - 1), p1, p2, g(a + 2), w)
    else:
        V = p2 - p1
        P = p1 + w * V
    return (P + 32500) * float(A["sc"]) + A["lo"].astype("f4"), V * float(A["sc"])


def bones(A, f, slow):
    n = A["frames"]
    M = A["Mh"]
    g = (lambda k: M[k % n]) if bool(A["loop"]) else (lambda k: M[min(max(k, 0), n - 1)])
    a = int(math.floor(f))
    w = f - a
    p1, p2 = g(a), g(a + 1)
    if slow:
        return person.curve(g(a - 1), p1, p2, g(a + 2), w)
    return p1 + w * (p2 - p1), p2 - p1


class One:
    """somebody with the objects made for them"""

    def __init__(s, p, A, ob, hair, lod, frame, place=None, stride=0.0):
        s.p, s.A, s.ob, s.hair, s.frame = p, A, ob, hair, frame
        s.place = place or (lambda t: crowd.place(p, t))
        s.pick = A[f"i{lod}"] if lod else slice(None)
        s.slow = float(A.get("fps", 60)) < 60
        s.rate = p["rate"] * 60 if p["kind"] == "walk" else float(A.get("fps", 60)) * (-1 if p.get("play", 0) % 2 else 1)
        s.k = p.get("scale", 1.0) * np.array([-1 if p.get("mirror") else 1, 1, 1], "f4")
        s.go = np.array([0, p["v"] if p["kind"] == "walk" else stride, 0], "f4")
        if hair is not None:
            n = f"h{min(lod, 1)}"
            if "B" + n not in A:
                P, W = A[n + "P"], A[n + "W"]
                a, m = P.shape[:2]
                q = np.concatenate([P.reshape(-1, 3), np.ones((a * m, 1), "f4")], 1)
                A["B" + n] = (W.reshape(a * m, -1)[:, :, None] * q[:, None]).reshape(a * m, -1).astype("f4")          # points = B @ bones
            s.B = A["B" + n]
        s.last = None

    def at(s, t):
        f = s.frame(t)
        P, V = mix(s.A, f, s.pick, s.slow)
        r = [P * s.k, V * s.k * s.rate + s.go]
        if s.hair is not None:
            M, D = bones(s.A, f, s.slow)
            M, D = (np.moveaxis(x, 1, 2).reshape(-1, 3).astype("f4") for x in (M, D))
            r += [(s.B @ M) * s.k, (s.B @ D) * s.k * s.rate + s.go]
        return r + [s.place(t)]

    def write(s, r):
        move._write(s.ob, r[0], r[1])
        if s.hair is not None:
            move._write(s.hair, r[2], r[3])
        x, y, z, h = r[-1]
        for o in (s.ob, s.hair):
            if o is not None:
                o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(h))


def crowd_moves(sc, t, q, get, frame, dye):
    """everybody who is in the picture between BACK seconds before and AHEAD seconds after t"""
    t = real(t)
    finer.ON[0] = q == "move" or (q == "still" and move.WIDE[0] > 0)
    ts = np.arange(-3, 8.26, .25)
    cams = np.array([film.cam("city", x % film.END)[0] for x in ts])
    now = (ts > t - BACK) & (ts < t + AHEAD)
    eye = np.array([film.cam("side", x % film.END)[0] for x in ts]) if os.environ.get("PEOPLE_VIEW") == "side" else None
    d0, d1 = FAR0.get(q, FAR0["still"])
    L, n = [], [0, 0, 0]
    if finer.ON[0]:
        joined.begin()
    for p in crowd.PEOPLE + crowd.FAR:
        T = track(p, ts)
        v = np.array([seen(a[0], a[1], c) for a, c in zip(T, cams)])
        if not (v & now).any():
            continue
        A = get(p["id"])
        if A is None:
            continue
        d = np.linalg.norm(T[v] - cams[v], axis=1).min()
        if eye is not None:                                            # the second camera stands much nearer to the front row
            d = min(d, np.linalg.norm(T - eye, axis=1)[now].min())
        lod = finer.level(A, d if eye is not None else finer.nearest(T)) if finer.ON[0] else 0 if d < d0 else 1 if d < d1 else 2
        x, y, z, h = crowd.place(p, t)
        stuff.HAIR[:] = [None]
        ob = stuff.put(sc, A, frame(p, A, t), (x, y, z), h, seed=p["seed"], scale=p["scale"], tint=dye(p["seed"]) if p.get("dye") else None, mirror=p.get("mirror", False), lod=lod, hairs="Mh" in A)
        L.append(One(p, A, ob, stuff.HAIR[0], lod, lambda t_, p=p, A=A: frame(p, A, t_)))
        n[0 if lod == 0 else 2 if lod == 2 else 1] += 1
    if finer.ON[0]:
        joined.end()
    add(L)
    print(f"people in motion: {len(L)}, full {n[0]}, middle {n[1]}, small {n[2]}", flush=True)
    return L


def add(L):
    calls = [0]
    nets, own = joined.build(L)

    def all_(t_):
        calls[0] += 1
        if calls[0] == 2:                                                 # the place is built: colours, faces and resting hair lie in the scene now
            for o in L:
                finer.trim(o.A)
        t_ = real(t_)
        for k in nets:
            k.write(t_, _pool)
        for k in range(0, len(own), 48):                                  # some at a time, so that the memory stays small
            for o, r in zip(own[k:k + 48], _pool.map(lambda o: o.at(t_), own[k:k + 48])):
                o.write(r)
    move.call(all_)
