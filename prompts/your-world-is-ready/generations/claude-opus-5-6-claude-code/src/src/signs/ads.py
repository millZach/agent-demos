"""What the eight advertisements of the second round share in the studio: paper backdrops, sun, soft curves. Used by p_loop, p_smallworld, p_goldfish, p_snail, p_unravel, p_dusk, p_odd, p_sequel.
Paper lit with sun .75 * pi / cos + sky .25 shows its own colour on the sign (kit.film leaves everything below .6 as it is)."""
import math

import bpy
import numpy as np
from mathutils import Vector

from common.card import card as _card
from signs import bl

bl.card = lambda: _card(small=True)                                            # all of them are small jobs: the second place at the card
HAIR = 3


def lin(h):
    """#rrggbb -> linear"""
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return tuple(float(x) for x in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))


def sun(sc, d, light=.75, angle=1.2, col=(1, .96, .90), up=(0, 0, 1)):
    """d: from the thing to the sun. light: how bright a white sheet with the normal `up` gets from it"""
    d = Vector(d).normalized()
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.angle, l.color = light * math.pi / max(.05, d.dot(Vector(up))), math.radians(angle), col
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(o)
    return o


def paper_mat(col, scale=1.0, name="paper", rough=.92, dark=1.0):
    m, g = bl.mat(name)
    n = g.noise(g.pos, 9 / scale, 6, .7)
    k = n.map(.3, .7, .965, 1.02) * g.noise(g.pos, .06 / scale, 2).map(.3, .7, .97, 1.03) * dark
    g.out(g.principled(color=g.rgb(col) * g.vec(k, k, k), rough=rough, spec=.25, normal=g.bump(n, .02 * scale, .35)), haze=False)
    return m


def sheet(sc, col, scale=1.0, z=0.0, size=400):
    """flat paper to photograph things on from above"""
    s = size * scale
    return bl.mesh(sc, "paper", [(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [(0, 1, 2, 3)], paper_mat(col, scale), False)


def cyc(sc, col, back, bend, scale=1.0, front=80, wide=200, high=120, wall=None):
    """paper that lies on the table and rises softly behind the thing (y = back)"""
    a = np.linspace(0, np.pi / 2, 40)
    P = [(-front * scale, 0.0)] + [(back - bend + bend * np.sin(q), bend - bend * np.cos(q)) for q in a] + [(back, high * scale)]
    P = np.array(P)
    n = len(P)
    V = np.concatenate([np.stack([np.full(n, x), P[:, 0], P[:, 1]], -1) for x in (-wide * scale, wide * scale)])
    F = np.array([(i, i + n, i + n + 1, i + 1) for i in range(n - 1)])
    return bl.mesh(sc, "paper", V, F, paper_mat(col, scale), True)


def curve(P, n, closed=False):
    """smooth line through points (Catmull-Rom, centripetal enough for our gentle ones), n points at equal distances"""
    P = np.asarray(P, float)
    if closed:
        Q = np.concatenate([P[-1:], P, P[:2]])
    else:
        Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    m = len(Q) - 3
    u = np.linspace(0, m, 40 * m + 1)
    i = np.minimum(u.astype(int), m - 1)
    f = (u - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    R = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, R[:, k]) for k in range(P.shape[1])], -1)


def soft(x, xs, ys, n=9):
    """smooth curve through table values, for profiles"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    d = np.gradient(ys, xs)
    x = np.asarray(x, float)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = np.clip((x - xs[i]) / h, 0, 1)
    return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * d[i] + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h * d[i + 1]


def frames(P):
    """tangent and two cross directions along a line, carried along without twist"""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))
    U = np.empty_like(T)
    for i, t in enumerate(T):
        u = u - t * (u @ t)
        u /= np.linalg.norm(u) + 1e-12
        U[i] = u
    return T, U, np.cross(T, U)


def tubes(sc, name, lines, r, m, n=6, attr=None):
    """many tubes in one mesh. lines: list of (k x 3). r: one number or one per line"""
    VV, FF, A, o = [], [], [], 0
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for i, P in enumerate(lines):
        T, U, B = frames(P)
        q = r[i] if np.ndim(r) else r
        q = np.broadcast_to(np.asarray(q, float), (len(P),))
        V = P[:, None] + q[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None])
        VV.append(V.reshape(-1, 3))
        FF.append(bl.grid(len(P), n, wrap_v=True) + o)
        if attr is not None:
            A.append(np.full(len(P) * n, attr[i]))
        o += len(P) * n
    return bl.mesh(sc, name, np.concatenate(VV), np.concatenate(FF), m, True, attrs=None if attr is None else dict(k=np.concatenate(A)))


def hairs(sc, name, P, D, r, m, bend=.5, seed=1, k=4):
    """fuzz: P roots, D ends relative to the root (n x 3), each a thin three-sided tube of k points that curls a little"""
    g = np.random.default_rng(seed)
    n = len(P)
    t = np.linspace(0, 1, k)[None, :, None]
    L = np.linalg.norm(D, axis=1, keepdims=True)
    side = g.normal(size=(n, 3)) * L * bend
    C = P[:, None] + D[:, None] * t + side[:, None] * (t ** 2) * .6
    u = np.cross(D, g.normal(size=(n, 3)))
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    b = np.cross(D / (L + 1e-9), u)
    a = np.arange(3) * 2 * np.pi / 3
    w = (r * (1 - .75 * np.linspace(0, 1, k)))[None, :, None, None]
    V = C[:, :, None] + w * (u[:, None, None] * np.cos(a)[None, None, :, None] + b[:, None, None] * np.sin(a)[None, None, :, None])
    F = bl.grid(k, 3, wrap_v=True)
    F = (F[None] + (np.arange(n) * k * 3)[:, None, None]).reshape(-1, 4)
    return bl.mesh(sc, name, V.reshape(-1, 3), F, m, True)
