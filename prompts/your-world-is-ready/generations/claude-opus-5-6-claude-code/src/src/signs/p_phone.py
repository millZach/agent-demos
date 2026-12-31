"""pane: a telephone as thin as nothing, once from the front at an angle, once exactly from the side. ./W -m 3 -t 4 src/signs/p_phone.py [fast]  Units: centimetres."""
import bpy
import numpy as np

from signs import bl
from signs.spec import CACHE

sc = bl.start((.75, .88, 1.0), .22)
W, H, D, C = 7.2, 15.6, .34, 1.05


def slab(name, w, h, y0, y1, c, m, bev=.06):
    a = []
    for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        t = np.radians(np.linspace(t0, t0 + 90, 24))
        a.append(np.stack([sx * (w / 2 - c) + c * np.cos(t), sy * (h / 2 - c) + c * np.sin(t)], 1))
    a = np.concatenate(a)
    nrm = np.roll(a, -1, 0) - np.roll(a, 1, 0)
    nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1) / np.linalg.norm(nrm, axis=1, keepdims=True)
    P = []
    for t in np.linspace(0, np.pi / 2, 7):
        P.append(np.c_[a[:, 0] - nrm[:, 0] * bev * (1 - np.sin(t)), np.full(len(a), y0 + bev * (1 - np.cos(t))), a[:, 1] - nrm[:, 1] * bev * (1 - np.sin(t))])
    for t in np.linspace(np.pi / 2, 0, 7):
        P.append(np.c_[a[:, 0] - nrm[:, 0] * bev * (1 - np.sin(t)), np.full(len(a), y1 - bev * (1 - np.cos(t))), a[:, 1] - nrm[:, 1] * bev * (1 - np.sin(t))])
    n = len(a)
    V = np.concatenate(P + [np.array([[0, y0, 0], [0, y1, 0]])])
    F = bl.grid(len(P), n, wrap_v=True)
    F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    k = np.arange(n)
    L = (len(P) - 1) * n
    F = np.concatenate([F, np.stack([np.full(n, len(V) - 2), (k + 1) % n, k], 1), np.stack([np.full(n, len(V) - 1), L + k, L + (k + 1) % n], 1)])
    uv = np.stack([V[:, 0] / w + .5, V[:, 2] / h + .5], 1)
    o = bl.mesh(sc, name, V, F, m, uv=uv)
    return o


fr, g = bl.mat("frame")
g.out(g.principled(color=(.62, .66, .72), metal=1, rough=g.noise(g.obco, 40, 2).map(.3, .7, .20, .26)), haze=False)
gl, g = bl.mat("front")
c = g.image(CACHE + "/label_screen.png", g.uv, ext="EXTEND")
g.out(g.principled(color=(.004, .004, .005), rough=.03, spec=.35, emit=c, power=1.5), haze=False)
bk, g = bl.mat("black")
g.out(g.principled(color=(.004, .004, .005), rough=.05), haze=False)
A = []
for i in range(2):
    e = bpy.data.objects.new("phone", None)
    sc.collection.objects.link(e)
    for o in (slab("body", W, H, -D / 2 + .02, D / 2, C, fr, .10), slab("bezel", W - .10, H - .10, -D / 2 - .03, 0, C - .05, bk, .05), slab("screen", W - .34, H - .34, -D / 2 - .034, 0, C - .17, gl, .012)):
        o.parent = e
    b1 = bl.box(sc, "key", (.10, .10, 1.3), fr, .03, loc=(W / 2 + .02, 0, 3.0))
    b2 = bl.box(sc, "key", (.10, .10, 2.2), fr, .03, loc=(-W / 2 - .02, 0, 3.4))
    b1.parent = b2.parent = e
    A.append(e)
A[0].location, A[0].rotation_euler = (-1.05, 0, 0), (np.radians(-4), np.radians(5), np.radians(-27))
A[1].location, A[1].rotation_euler = (4.1, 0, 0), (0, np.radians(5), np.radians(90))
bl.card_(sc, (-16, -5, 4), (0, 0, 0), 4, 34, (1, 1, 1), 5)
bl.card_(sc, (15, -9, 0), (0, 0, 0), 3, 34, (.8, .9, 1), 4)
bl.area(sc, (-8, -18, 20), (0, 0, 0), 10, 10, 4200)
bl.area(sc, (6, 16, 14), (0, 0, 0), 8, 8, 5000, (.8, .9, 1))
bl.cam(sc, (0, -80, 1), (0, 0, 0), 36 * 80 / 11.0, f=22)
bl.shoot(sc, "phone", (1100, 1760), 140)
