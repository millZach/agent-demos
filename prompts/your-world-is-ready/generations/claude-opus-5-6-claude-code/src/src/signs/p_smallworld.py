"""SMALL WORLD: a carton in a carton in a carton, all lids open, seen from above on lavender paper. ./W -m 3 -t 4 src/signs/p_smallworld.py [fast]   Units: decimetres."""
import bpy
import numpy as np
from mathutils import Matrix

from signs import ads, bl
from signs.fx import fbm

r = np.random.default_rng(12)
sc = bl.start((.93, .93, 1.0), .34)
ads.sheet(sc, ads.lin("#a996dc"), .1)
kr, g = bl.mat("kraft")
o = g.obco
f = g.noise(g.vec(o.x * 3, o.y * 40, o.z), 2.2, 5, .7)                          # fibres
bl_ = g.noise(o, 1.6, 4, .6)
flute = (o.x * 125.0).sin()                                                     # the waves of the inner sheet show through a little
c = g.mix((.42, .250, .125), (.56, .360, .195), (f * .70 + bl_ * .30).ss(.30, .70))
edge, ez, es = g.attr("edge", "Fac"), g.attr("ez", "Fac"), g.attr("es", "Fac")
wave = (ez - (es * 78.0).sin() * .55).abs()
e = g.mix((.50, .32, .17), (.085, .045, .02), wave.ss(.10, .34) * (1.0 - ez.abs().ss(.72, .86)))
tape = g.attr("tape", "Fac").map(-.02, .02)
tc_ = g.mix(c, (.36, .175, .055), tape * .85)
wear = g.attr("rim", "Fac") * g.noise(o, 9, 4, .7).ss(.42, .66)
c = g.mix(g.mix(tc_, (.62, .44, .27), wear * .7), e, edge)
g.out(g.principled(color=c, rough=g.mix(.86, .22, tape), spec=.3, normal=g.bump(flute * .10 + f * .22 + bl_ * .8, .010, .55)), haze=False)


def board(w, h, t, tape=0.0, bend=0.0, seed=0, n=26):
    """sheet of cardboard: x 0..w, y 0..h, thickness t downwards from z = 0. Its cut edges carry their own numbers for the waves"""
    x, y = np.meshgrid(np.linspace(0, w, n), np.linspace(0, h, n), indexing="ij")
    q = (fbm(n, n, n * .6, 3, .5, seed) - .5) * .022 * w
    z = q * np.minimum(1, y / h * 2) + bend * (y / h) ** 2 * h
    V, F, A, B, S, TP, RM, o_ = [], [], [], [], [], [], [], 0

    def add(P, F_, ed, ez_, es_, tp, rm):
        nonlocal o_
        V.append(P)
        F.append(F_ + o_)
        A.append(np.full(len(P), ed))
        B.append(ez_)
        S.append(es_)
        TP.append(tp)
        RM.append(rm)
        o_ += len(P)
    rim = np.clip(1 - np.minimum(np.minimum(x, w - x), h - y) / (.035 * w), 0, 1).ravel()
    tp = ((y - (h - tape)) / tape).ravel() if tape else np.full(n * n, -1.0)                  # above 0 = under the tape
    G_ = bl.grid(n, n)
    add(np.stack([x, y, z], -1).reshape(-1, 3), G_[:, ::-1], 0.0, np.ones(n * n), np.zeros(n * n), tp, rim)
    add(np.stack([x, y, z - t], -1).reshape(-1, 3), G_, 0.0, np.ones(n * n), np.zeros(n * n), tp, rim)
    for ix, iy, fl in ((slice(None), 0, 1), (slice(None), n - 1, 0), (0, slice(None), 0), (n - 1, slice(None), 1)):
        X, Y, Z = x[ix, iy], y[ix, iy], z[ix, iy]
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))])
        P = np.concatenate([np.stack([X, Y, Z], -1), np.stack([X, Y, Z - t], -1)])
        F_ = np.array([(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)])
        add(P, F_[:, ::-1] if fl else F_, 1.0, np.concatenate([np.ones(n), -np.ones(n)]), np.concatenate([s, s]) / t / 12, np.full(2 * n, -1.0), np.zeros(2 * n))
    ob = bl.mesh(sc, "board", np.concatenate(V), np.concatenate(F), kr, True, attrs=dict(edge=np.concatenate(A), ez=np.concatenate(B), es=np.concatenate(S), tape=np.concatenate(TP), rim=np.concatenate(RM)))
    return ob


def rot(a, ax):
    return Matrix.Rotation(np.radians(a), 4, ax)


W, D, H = 4.0, 4.0, 2.9
k, z0, M = 1.0, 0.0, Matrix.Identity(4)
seed = 3
for lev in range(6):
    w, d, h, t = W * k, D * k, H * k, .05 * k ** .6
    B = M @ Matrix.Translation((0, 0, z0))
    fl = board(w, d, t, n=8, seed=seed)
    fl.matrix_world = B @ Matrix.Translation((-w / 2, -d / 2, t))
    for i in range(4):
        q = B @ rot(90 * i, "Z")
        L = w - (t * 2 if i % 2 else 0)
        seed += 1
        wall = board(L, h, t, seed=seed)
        wall.matrix_world = q @ Matrix.Translation((-L / 2, -d / 2, 0)) @ rot(90, "X")          # its upper side looks outwards (-y)
        # lid: turns at the upper edge outwards. 0 = lies flat outwards, 90 = stands upright
        a = (r.uniform(-24, -6) if lev == 0 else r.uniform(58, 72)) + (4 if i % 2 else 0)
        ln = .49 * w
        lid = board(L * .985, ln, t, tape=.075 * w ** .7 if i % 2 == 0 else 0.0, bend=r.uniform(-.05, .03), seed=seed + 40)
        lid.matrix_world = q @ Matrix.Translation((L * .985 / 2, -d / 2 - t * .3, h)) @ rot(180, "Z") @ rot(a, "X")
    M = M @ Matrix.Translation((r.normal(0, .03) * w, r.normal(0, .03) * w, 0)) @ rot((7, -10, 6, -8, 9)[lev % 5], "Z")
    z0 += t
    k *= .60
bl.area(sc, (-9, 4, 13), (0, 0, 1), 7, 7, 1300, (1, .95, .87))
ads.sun(sc, (-.55, .42, 1.25), .42, 3.5, (1, .95, .86))
bl.area(sc, (5, -9, 14), (0, 0, .5), 6, 6, 700, (.92, .94, 1))
bl.area(sc, (0, -1.5, 20), (0, 0, 0), 3, 3, 75, (1, .95, .88), 40)                       # straight into the boxes, else the small ones drown
bl.cam(sc, (0, -6.2, 21.5), (0, -.12, 1.0), 63, up=(0, 1, 0), sy=.050)
bl.shoot(sc, "smallworld", (1700, 1700), 160, False)
