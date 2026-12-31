"""DUSK: an open tin of paint, the evening sky runs down its side. ./W -m 3 -t 4 src/signs/p_dusk.py [fast]   Units: centimetres. Needs label_dusk (labels_ads.py)."""
import bpy
import numpy as np

from signs import ads, bl
from signs.fx import fbm
from signs.spec import CACHE

r = np.random.default_rng(3)
sc = bl.start((.80, .78, 1.0), .36)
ads.cyc(sc, ads.lin("#5d3a63"), 52, 34)
R, H = 8.4, 18.6
# ---------------------------------------------------------------- tin: rolled seams, ring for the lid, wire handle
al, g = bl.mat("tin")
o = g.obco
sp = g.noise(g.voronoi(o, .9, out="Color"), 3, 1)                                # crystals of the zinc, very faint
g.out(g.principled(color=(.74, .74, .76), metal=1, rough=g.noise(g.vec(o.x, o.y, o.z * 14), 2.2, 4).map(.3, .7, .20, .34) + sp * .06, normal=g.bump(g.noise(o, .5, 2), .05)), haze=False)


def bead(z, w, d):
    return [(R + d * np.sin(q), z - w * np.cos(q)) for q in np.linspace(0, np.pi, 12)]


prof = [(0, .35), (R - .5, .35), (R - .35, .10), (R - .1, 0)] + bead(.42, .40, .30) + [(R, .9), (R, 2.4)] + bead(2.9, .3, .13) + [(R, 3.4), (R, 15.6)] + bead(16.0, .3, .13) + [(R, 16.5), (R, 17.9)] + bead(18.25, .34, .30)
RIM = [(R + .02, H), (R - .25, H + .10), (R - .45, H - .05), (R - .55, H - .55), (R - .85, H - .72), (R - 1.15, H - .55), (R - 1.25, H - .18), (R - 1.42, H - .10), (R - 1.55, H - .30), (R - 1.55, H - 2.2)]
bl.lathe(sc, "tin", prof + RIM, al, 256)
lb, g = bl.mat("label")                                                        # paper sleeve, plain
f = g.noise(g.obco, 14, 4, .7)
g.out(g.principled(color=(.86, .83, .80), rough=.55, spec=.4, coat=.15, normal=g.bump(f, .006, .4)), haze=False)
bl.lathe(sc, "label", [(R + .035, 3.55), (R + .045, 3.6), (R + .045, 15.35), (R + .035, 15.4)], lb, 256)
for s in (-1, 1):                                                              # ears of the handle
    e = bl.lathe(sc, "ear", [(0, .55), (.35, .52), (.55, .40), (.95, .12), (1.05, 0)][::-1], al, 48)
    e.location, e.rotation_euler = (s * (R + .02), .0, 14.2), (0, s * np.pi / 2, 0)
wr = ads.curve([(-R - .55, 0, 14.2), (-R - .75, -1.2, 13.6), (-R - .35, -4.2, 11.2), (-5.4, -8.1, 8.1), (0, -9.9, 6.7), (5.4, -8.1, 8.1), (R + .35, -4.2, 11.2), (R + .75, -1.2, 13.6), (R + .55, 0, 14.2)], 160)
# it hangs at the back so that nothing crosses the paint
wr[:, 1] *= -1
bl.tube(sc, "wire", wr, .16, al, 14)
# ---------------------------------------------------------------- paint: one skin from the pool over the rim down the side; its thickness is a map over (angle, way)
na, ns = 1500, 900
way = np.concatenate([np.array(RIM[::-1])[1:], np.array(bead(18.25, .34, .30))[::-1], np.array([(R + .06, 17.8), (R + .06, 9.0), (R + .06, .75), (R + .34, .42), (R + .10, .02)])])
way[0] = (R - 1.56, H - .95)
d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
s = np.linspace(0, d[-1], ns)
W = np.stack([np.interp(s, d, way[:, i]) for i in range(2)], -1)
for i in range(14):                                                            # paint does not follow every groove
    W[1:-1] = (W[:-2] + 2 * W[1:-1] + W[2:]) / 4
T = np.gradient(W, axis=0)
T /= np.linalg.norm(T, axis=1, keepdims=True)
N = np.stack([-T[:, 1], T[:, 0]], -1)
N *= np.sign((N * (np.stack([W[:, 0] - (R - .8), W[:, 1] - (H - 3)], -1))).sum(1).mean())
A0, A1 = -np.pi * .98, np.pi * -.02                                              # the half that looks at us (-y)
a = np.linspace(A0, A1, na)
rimlen = d[np.argmin(np.abs(way[:, 1] - 17.8) + (way[:, 0] < R - .2) * 9)]
# runs: (middle in degrees from the front, half width in cm, how far it got in cm below the rim)
RUNS = [(-62, .62, 4.0), (-47, .80, 8.6), (-33, .70, 5.8), (-20, 1.05, 13.4), (-3.5, 1.35, 21.0), (12, 1.0, 15.4), (24, .70, 7.2), (35, .95, 11.6), (49, .66, 5.0), (60, .58, 3.2)]
th = np.zeros((na, ns))
x = (a + np.pi / 2) * R                                                        # cm along the wall, 0 = towards us
y = s - rimlen                                                                  # cm below the rim
curtain = 1.7 + 1.0 * np.sin(x * .5 + 1) + .7 * np.sin(x * 1.13) + .3 * np.sin(x * 2.3)
curtain = np.where(np.abs(x) < 10.8, curtain, curtain - (np.abs(x) - 10.8) * 2.2)
D = curtain[:, None] - y[None]                                                  # distance to the edge, > 0 inside
for m, w, l in RUNS:
    c = np.radians(m) * R + .22 * np.sin(y * .45 + m) * np.clip(y / 6, 0, 1)
    ww = w * (1.25 - .42 * np.clip(y / l, 0, 1) + .22 * np.exp(-((y - l + .9) / .9) ** 2))
    e = np.hypot((x[:, None] - c[None]) / ww[None], np.clip(y[None] - (l - w * 1.1), 0, None) / (w * 1.1))
    q = (1 - e) * w
    kk = .55                                                                    # soft union, so that the runs grow out of the curtain with round corners
    h = np.clip(.5 + .5 * (q - D) / kk, 0, 1)
    D = D * (1 - h) + q * h + kk * h * (1 - h)
    th += .20 * np.exp(-((x[:, None] - c[None]) / (w * .72)) ** 2 - ((y[None] - l + w * .95) / (w * .85)) ** 2) * (l < 20)      # the drop at its end is thick
fine = fbm(na, ns, 160, 3, .5, 4) - .5
t_ = np.clip(D / .42, 0, 1)
th = (.23 * np.sqrt(np.clip(1 - (1 - t_) ** 2, 0, 1)) + th * t_ ** .5) * (1 + .15 * fine) * (D > 0)
th *= np.clip((np.pi * .47 - np.abs(a + np.pi / 2)) / .12, 0, 1)[:, None] ** .5
th = np.where(D > 0, th, -.12)
P = W[None] + N[None] * th[..., None]
V = np.stack([P[..., 0] * np.cos(a)[:, None], P[..., 0] * np.sin(a)[:, None], P[..., 1]], -1)
pa, g = bl.mat("paint")
q = g.pos
c = g.image(CACHE + "/label_dusk.png", g.vec(q.x / 24.0 + .5, (q.z + .3) / (H + 1.0), 0.0), ext="EXTEND")
g.out(g.principled(color=c, rough=.10, spec=.5, coat=.6, coat_rough=.03, sss=.0, normal=g.bump(g.noise(q, .6, 2), .03, .5), emit=c, power=.10), haze=False)
fa = bl.grid(na, ns)
keep = (th.ravel()[fa] > 0).any(1)
bl.mesh(sc, "paint", V.reshape(-1, 3), fa[keep][:, ::-1], pa)
# pool in the tin: night, with its own stars; and the puddle at the foot, last light
po, g = bl.mat("pool")
c = g.image(CACHE + "/label_dusk.png", g.vec(g.pos.x / 17.0 + .5, .965 - (g.pos.y + 7.0) / 14.0 * -.02 - .16 * (1.0 - (g.pos.y + 7) / 14.0), 0.0), ext="EXTEND")
g.out(g.principled(color=c, rough=.06, spec=.5, coat=.6, emit=c, power=.10, normal=g.bump(g.noise(g.pos, .35, 2), .05, .5)), haze=False)
bl.lathe(sc, "pool", [(0, H - .95), (R - 1.75, H - .95), (R - 1.60, H - .88), (R - 1.5, H - .70)], po, 200)
n1, n2 = 220, 60
b = np.linspace(0, 2 * np.pi, n1, endpoint=False)
rad = 1 + .16 * np.sin(b * 2 + .6) + .10 * np.sin(b * 3 + 2) + .05 * np.sin(b * 5)
q = np.linspace(0, 1, n2)
hgt = .42 * np.sqrt(np.clip(1 - q ** 5, 0, 1))
V = np.stack([-.55 + 5.1 * rad[:, None] * q[None] * np.cos(b)[:, None], -R - 1.35 + 2.7 * rad[:, None] * q[None] * np.sin(b)[:, None], np.repeat(hgt[None], n1, 0) + .004], -1)
bl.mesh(sc, "puddle", V.reshape(-1, 3), bl.grid(n1, n2, wrap_u=True), pa)
bl.card_(sc, (-24, -16, 16), (0, 0, 10), 8, 34, (1, .97, .95), 5)
bl.card_(sc, (26, -8, 14), (0, 0, 10), 4, 34, (.85, .85, 1), 5)
bl.area(sc, (-34, -34, 44), (0, 0, 9), 26, 26, 30000, (1, .96, .92))
bl.area(sc, (26, 14, 34), (0, 0, 12), 14, 14, 9000, (.86, .84, 1))
bl.area(sc, (-10, 34, 46), (-16, 52, 16), 30, 30, 16000, (.93, .84, 1))
VW = 41.5
bl.cam(sc, (0, -105, 40), (0, 0, 9.0), 36 * 110 / VW, sx=-.212, sy=-.022)
bl.shoot(sc, "dusk", (1800, 1215), 170, False)
