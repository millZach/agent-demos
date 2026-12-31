"""UNRAVEL: a ball of yarn on mint paper from above, its loose end runs down out of the picture. ./W -m 4 -t 4 src/signs/p_unravel.py [fast]   Units: centimetres. Canvas 12 x 21.43."""
import bpy
import numpy as np

from signs import ads, bl

r = np.random.default_rng(21)
sc = bl.start((.92, 1.0, .97), .34)
ads.sheet(sc, ads.lin("#a3d9bf"))
C, R, T = np.array([-.15, 2.0, 4.25]), 4.05, .215                              # ball, radius of the last layer, half thickness of the yarn
F = bl.FAST
wo, g = bl.mat("wool")
k = g.attr("k", "Fac")
n = g.noise(g.pos, 2.6, 4)
fz = g.noise(g.pos, 26, 4, .7)
c = g.mix((.50, .012, .095), (.70, .028, .165), (k * .6 + n * .4))
c = c * g.vec(fz.map(.3, .7, .80, 1.15), fz.map(.3, .7, .80, 1.15), fz.map(.3, .7, .80, 1.15))
g.out(g.principled(color=c, rough=.92, spec=.18, sheen=.55, sss=.05, normal=g.bump(fz, .03, .6)), haze=False)
co, g = bl.mat("core")
g.out(g.principled(color=(.17, .006, .035), rough=1), haze=False)
import bmesh
me = bpy.data.meshes.new("core")
b = bmesh.new()
bmesh.ops.create_icosphere(b, subdivisions=5, radius=R - .34)
b.to_mesh(me)
b.free()
me.shade_smooth()
me.materials.append(co)
o = bpy.data.objects.new("core", me)
o.location = C
sc.collection.objects.link(o)


def ply(P, th, twist=3.1, n=7):
    """yarn along P: three strands twisted round each other"""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    _, U, B = ads.frames(P)
    out = []
    ph = r.uniform(0, 6.28)
    for i in range(3):
        a = s * twist / th * .42 + i * 2 * np.pi / 3 + ph
        out.append(P + (U * np.cos(a)[:, None] + B * np.sin(a)[:, None]) * th * .50)
    return out


L, Rr, K = [], [], []
hp, hd = [], []


def add(P, th, fuzz=1.0):
    for q in ply(P, th):
        L.append(q)
        K.append(r.uniform(0, 1))
        Rr.append(th * .56)
    m = int(len(P) * (2.2 if F else 5.0) * fuzz)
    i = r.integers(1, len(P) - 1, m)
    t = P[i + 1] - P[i - 1]
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    e = r.normal(size=(m, 3))
    e -= (e * t).sum(1, keepdims=True) * t
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    ln = np.exp(r.normal(np.log(.20), .5, m))[:, None]
    hp.append(P[i] + e * th * .85)
    hd.append((e * r.uniform(.3, 1, (m, 1)) + t * r.normal(0, .9, (m, 1))) * ln)


# layers: bundles of parallel turns, every bundle in another direction, later ones on top
nseg = 170 if F else 330
bundles = 15
for b_ in range(bundles):
    z = r.normal(size=3) * (1, 1, .75)
    z /= np.linalg.norm(z)
    if b_ == bundles - 1:
        z = np.array([.80, -.35, .42]) / np.linalg.norm([.80, -.35, .42])       # the one we see on top
    if b_ == bundles - 2:
        z = np.array([-.25, .86, .40]) / np.linalg.norm([-.25, .86, .40])
    x = np.cross(z, (.3, .2, 1.0))
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = int(r.integers(7, 12))
    off0 = r.normal(0, .28) * R * (0 if b_ >= bundles - 2 else 1)
    lay = R - .30 * (1 - b_ / (bundles - 1)) ** 1.3
    for i in range(m):
        o_ = off0 + (i - (m - 1) / 2) * T * 1.80 + r.normal(0, .03)
        if abs(o_) > lay * .92:
            continue
        a = np.linspace(0, 2 * np.pi * (1.0 + .02), nseg)
        q = np.sqrt(lay ** 2 - o_ ** 2)
        wob = .035 * np.sin(a * 2 + r.uniform(0, 6)) + .025 * np.sin(a * 5 + r.uniform(0, 6))
        h = o_ + .10 * np.sin(a + r.uniform(0, 6)) + .04 * np.sin(a * 3 + r.uniform(0, 6))
        P = C + (q + wob)[:, None] * (x[None] * np.cos(a)[:, None] + y[None] * np.sin(a)[:, None]) + z[None] * h[:, None]
        add(P, T)
# the loose end: comes over the shoulder of the ball, falls onto the paper, one lazy loop, then down and out
P = ads.curve([(1.2, 4.9, 7.0), (2.6, 3.4, 7.05), (3.45, 1.7, 5.9), (3.9, .2, 3.6), (3.95, -1.2, 1.3), (3.75, -2.6, .26), (3.1, -4.1, .22), (1.9, -4.9, .22), (.55, -4.65, .24), (.15, -3.75, .30), (.95, -3.15, .50), (2.05, -3.55, .66), (2.75, -4.7, .50), (2.75, -6.3, .24), (2.35, -7.8, .22), (2.5, -9.4, .22), (2.75, -10.9, .22), (2.6, -13.0, .22)], 1400 if not F else 600)
P[:, 2] += .02 * np.sin(np.linspace(0, 40, len(P)))
add(P, T * .98, 1.5)
ads.tubes(sc, "yarn", L, Rr, wo, 6 if F else 8, attr=K)
hr, g = bl.mat("fuzz")
g.out(g.mixs(g.principled(color=(.72, .06, .24), rough=.8, sheen=.3), g.translucent((.80, .10, .30)), .45), haze=False)
hp, hd = np.concatenate(hp), np.concatenate(hd)
keep = hp[:, 2] > .05
ads.hairs(sc, "fuzz", hp[keep], hd[keep], .0075, hr, .55)
print("strands", len(L), "hairs", int(keep.sum()))
ads.sun(sc, (-.75, .62, 1.05), .74, 1.6, (1, .96, .89))
bl.area(sc, (-40, 40, 50), (0, 0, 2), 40, 40, 12000, (1, .97, .93))
bl.cam(sc, (0, 0, 110), (0, 0, 0), 36 * 107 / 12.0, up=(0, 1, 0))
bl.shoot(sc, "unravel", (1200, 2143), 150, False)
