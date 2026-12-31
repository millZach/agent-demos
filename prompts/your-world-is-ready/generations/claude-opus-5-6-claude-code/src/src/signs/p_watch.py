"""TARDY & SONS: wrist watch, lit from the side on dark stone. ./W -m 3 -t 4 src/signs/p_watch.py [fast]   Units: centimetres. Hands stand at ten past ten and a few seconds late.
Writes watch (without the second hand) and watch_sec (the second hand alone, straight up, for moves.py is not needed: it is drawn in here at the time of the still)."""
import bpy
import numpy as np

from signs import bl
from signs.fx import ss
from signs.spec import CACHE

sc = bl.start((.4, .5, .7), .05)
st, g = bl.mat("steel")
br = g.noise(g.vec(g.obco.x * 30, g.obco.y * .6, g.obco.z * .6), 5, 3)
g.out(g.principled(color=(.60, .59, .57), metal=1, rough=br.map(.3, .7, .12, .24)), haze=False)
po, g = bl.mat("polished")
g.out(g.principled(color=(.66, .65, .63), metal=1, rough=.06), haze=False)
go, g = bl.mat("hands")
g.out(g.principled(color=(.86, .78, .62), metal=1, rough=.13), haze=False)
R = 2.0
N = 400
prof = [(1.70, .0), (1.92, .02), (2.02, .12), (2.05, .30), (2.05, .62), (2.02, .76), (1.98, .82)]
bl.lathe(sc, "case", prof, st, N)
bl.lathe(sc, "bezel", [(1.98, .82), (1.985, .86), (1.93, .93), (1.80, 1.01), (1.735, 1.02), (1.71, 1.00), (1.70, .90), (1.66, .78)], po, N)
rh, g = bl.mat("rehaut")
g.out(g.principled(color=(.05, .08, .11), metal=.8, rough=.25), haze=False)
bl.lathe(sc, "ring", [(1.70, .92), (1.60, .70)], rh, N)
dl, g = bl.mat("dial")
g.out(g.principled(color=g.image(CACHE + "/label_dial.png", g.uv), metal=.55, rough=.30, coat=.6, coat_rough=.05), haze=False)
q, a = np.meshgrid(np.linspace(1e-4, 1.655, 40), np.linspace(0, 2 * np.pi, 360, endpoint=False), indexing="ij")          # a round plate, smaller than the case
dx, dy = (q * np.cos(a)).ravel(), (q * np.sin(a)).ravel()
bl.mesh(sc, "dial", np.stack([dx, dy, np.full(dx.shape, .70)], 1), bl.grid(40, 360, wrap_v=True), dl, uv=np.stack([dx / 3.32 + .5, dy / 3.32 + .5], 1))
for i in range(12):                                                           # applied hour marks
    a = i * np.pi / 6
    for d in ((-.05, .05) if i == 0 else (0,)):
        b = bl.box(sc, "mark", (.062, .30 if i % 3 else .36, .05), go, .014, 3)
        r = 1.32
        b.location = (r * np.sin(a) + d * np.cos(a), r * np.cos(a) - d * np.sin(a), .725)
        b.rotation_euler = (0, 0, -a)


def hand(L, w, z, ang, tail=.25, m=go, tip=.25):
    """leaf with a ridge along the middle"""
    t = np.linspace(-tail, L, 80)
    ww = w * np.where(t < 0, .55, 1) * np.clip((L - t) / tip, 0, 1) ** .7 * (1 + .35 * np.exp(-((t - .55 * L) / (.3 * L)) ** 2))
    V = np.concatenate([np.stack([-ww, t, 0 * t], 1), np.stack([0 * t, t, 0 * t + w * .28], 1), np.stack([ww, t, 0 * t], 1)])
    o = bl.mesh(sc, "hand", V, bl.grid(3, 80)[:, ::-1], m, smooth=False)
    o.location, o.rotation_euler = (0, 0, z), (0, 0, -np.radians(ang))
    return o


hand(.86, .058, .775, 305.5)
hand(1.30, .044, .815, 66)
red, g = bl.mat("sec")
g.out(g.principled(color=(.55, .05, .02), rough=.3, coat=.5), haze=False)
hand(1.42, .010, .85, 218, .42, red, .1)
bl.lathe(sc, "pin", [(.075, .74), (.075, .865), (.055, .885), (0, .888)], go, 60)
gl, g = bl.mat("crystal")                                                       # only its shine: real glass here bent the middle of the dial like a lens
n = g.n("ShaderNodeBsdfGlossy")
n.inputs["Roughness"].default_value = 0
g.out(g.mixs(g.clear((.97, .98, .98)), bl.S(g, n.outputs[0]), .05), haze=False)
e = np.linspace(1, 0, 90)
bl.lathe(sc, "crystal", [(1.70, .96), (1.70, 1.02)] + [(1.70 * k, 1.03 + .10 * (1 - k ** 2.4)) for k in e], gl, 500)      # an even dome
# crown with teeth
c = bl.lathe(sc, "crown", [(0, .34), (.26, .34), (.30, .31), (.31, .28), (.31, .05), (.28, 0), (.16, 0), (.16, -.12)][::-1], po, 180)
V = np.empty(len(c.data.vertices) * 3, "f4")
c.data.vertices.foreach_get("co", V)
V = V.reshape(-1, 3)
k = np.where(np.hypot(V[:, 0], V[:, 1]) > .295, 1 + .05 * np.sign(np.sin(np.arctan2(V[:, 1], V[:, 0]) * 26)), 1)
V[:, :2] *= k[:, None]
c.data.vertices.foreach_set("co", V.ravel())
c.location, c.rotation_euler = (2.12, 0, .46), (0, np.pi / 2, 0)
# lugs and strap of black leather, laid over a stone
le, g = bl.mat("leather")
v = g.voronoi(g.obco, 38, feature="DISTANCE_TO_EDGE")                             # fine grain of calf leather
g.out(g.principled(color=(.040, .018, .010), rough=g.noise(g.obco, 6, 4).map(.3, .7, .34, .48), coat=.10, normal=g.bump(v.min(.10) * 3 + g.noise(g.obco, 90, 3) * .25, .0035, .7)), haze=False)
for s in (-1, 1):
    for q in (-1, 1):
        P = np.array([(q * 1.18, s * 1.45, .55), (q * 1.16, s * 1.95, .55), (q * 1.14, s * 2.35, .36), (q * 1.13, s * 2.55, .10)])
        t = np.linspace(0, 1, 40)
        Q = np.stack([np.interp(t, np.linspace(0, 1, 4), P[:, i]) for i in range(3)], 1)
        for i in range(3):
            Q[1:-1, i] = (Q[:-2, i] + Q[1:-1, i] * 2 + Q[2:, i]) / 4
        bl.tube(sc, "lug", Q, np.interp(t, [0, .7, 1], [.24, .19, .12]), po, 24)
    u, w = np.meshgrid(np.linspace(0, 1, 200), np.linspace(-1, 1, 60), indexing="ij")
    y = s * (2.05 + 7.5 * u)
    z = .30 - 3.4 * u ** 1.4 + .10 * np.sin(u * 9) * u
    th = .10 * (1 - np.abs(w) ** 6)
    wd = 1.0 - .18 * u
    V = np.stack([w * wd, y, z + th], -1).reshape(-1, 3)
    o = bl.mesh(sc, "strap", V, bl.grid(200, 60)[:, ::-1] if s > 0 else bl.grid(200, 60), le)            # upper side up, else the thickness grows over the stitches
    so = o.modifiers.new("s", "SOLIDIFY")
    so.thickness = .16
    th_, g = bl.mat("thread")
    g.out(g.principled(color=(.62, .50, .34), rough=.8), haze=False)
    for e in (-1, 1):
        for k in range(38):
            f0, f1 = .015 + k / 40, .015 + (k + .62) / 40
            Q = []
            for f in np.linspace(f0, f1, 6):
                Q.append((e * (1.0 - .18 * f) * .86, s * (2.05 + 7.5 * f), .30 - 3.4 * f ** 1.4 + .10 * np.sin(f * 9) * f + .10 * (1 - .86 ** 6) + .012))
            bl.tube(sc, "stitch", Q, .021, th_, 8)
sl, g = bl.mat("stone")
n = g.noise(g.pos, .7, 8, .62)
g.out(g.principled(color=g.mix((.012, .013, .016), (.040, .041, .044), n.ss(.35, .75)), rough=n.map(.3, .7, .35, .75), normal=g.bump(n + g.noise(g.pos, 9, 5) * .15, .10)), haze=False)
bl.box(sc, "stone", (80, 80, .4), sl, 0, loc=(0, 0, -3.0))
bl.card_(sc, (-7.5, 3.5, 7.0), (0, 0, .8), 5, 2.2, (1, .94, .84), 11)
bl.card_(sc, (8, -2, 4.0), (0, 0, .8), 1.0, 7, (.62, .78, 1), 4)
c = bl.card_(sc, (4.2, 9.2, 17), (0, 0, .8), 16, 16, (.80, .90, 1), 1.5)                      # what dial and glass mirror towards the camera: a sheet that glows softly towards its rim, no edge to be seen
m, g = bl.mat("soft", True)
rr = (g.obco.x * g.obco.x + g.obco.y * g.obco.y) ** .5
k = rr.map(1.0, 7.8, 1.7, 0.0, smooth=True)
g.out(g.emit(g.vec(k * .80, k * .90, k), 1.0), haze=False)
c.data.materials[0] = m
bl.area(sc, (-9, 6, 8), (0, 0, .5), 2.5, 2.5, 2600, (1, .90, .76))
bl.area(sc, (7, 9, 4), (0, 0, .5), 1.2, 6, 900, (.7, .82, 1))
# the watch lies turned, right of the middle; words left of it
import mathutils
bl.cam(sc, (-3.4, -7.4, 15.2), (-.25, .0, .3), 62, up=(-.32, .94, 0), f=5.6, focus=16.6, sx=-.205, sy=.0)
bl.shoot(sc, "watch", (2048, 1536), 240, False)
