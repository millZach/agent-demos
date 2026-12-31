"""LOOP: a cup of coffee straight from above on pink paper, hard morning sun. The steam that closes the ring to the handle comes in art_ads.py. ./W -m 3 -t 4 src/signs/p_loop.py [fast]
Units: centimetres. The picture is 36.5 wide; the cup stands on the ring of the steam (LOOP in art_ads.py uses the same numbers)."""
import bpy
import numpy as np

from signs import ads, bl

CUP, R = (12.3, -4.9), 4.7                                                     # where the cup stands, how wide
HANDLE = np.radians(199)
sc = bl.start((.86, .92, 1.0), .30)
ads.sheet(sc, ads.lin("#ee93ab"))
po, g = bl.mat("porcelain")
g.out(g.principled(color=(.86, .85, .82), rough=.16, coat=1.0, coat_rough=.04, sss=.0, normal=g.bump(g.noise(g.pos, 1.3, 2), .006)), haze=False)
H = 6.4
out = [(0, .25), (2.35, .25), (2.45, .05), (2.62, 0), (2.80, .06), (2.92, .30), (3.35, .85), (3.95, 1.9), (4.35, 3.2), (4.58, 4.7), (4.68, 5.9)]
rim = [(4.70 - .17 + .17 * np.cos(q), H - .17 + .17 * np.sin(q)) for q in np.linspace(0, np.pi, 11)]
ins = [(4.34, 5.6), (4.26, 4.7), (4.05, 3.3), (3.6, 2.0), (2.8, 1.0), (0, .6)]
def fine(p, n):
    return [tuple(q) for q in ads.curve(p, n)]
prof = out[:6] + fine(out[5:], 40)[1:] + rim + fine(ins, 40)
c = bl.lathe(sc, "cup", prof, po, 256)
c.location = (*CUP, 0)
# handle: a flat ear, wide from above
u = np.array([np.cos(HANDLE), np.sin(HANDLE)])
P = ads.curve([(4.35, 5.25), (5.4, 5.65), (6.75, 5.35), (7.45, 4.1), (6.9, 2.75), (5.4, 1.95), (3.75, 1.75)], 70)
s = np.linspace(0, 1, 70)
w = .62 + .16 * np.cos(s * 2 * np.pi)                                          # wider where it grows out of the wall
a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
T = np.gradient(P, axis=0)
T /= np.linalg.norm(T, axis=1, keepdims=True)
N = np.stack([-T[:, 1], T[:, 0]], -1)
ca, sa = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8
q = P[:, None] + N[:, None] * (.30 * sa)[None, :, None]
side = (w[:, None] * ca[None])
V = np.stack([CUP[0] + q[..., 0] * u[0] - side * u[1], CUP[1] + q[..., 0] * u[1] + side * u[0], q[..., 1]], -1)
bl.mesh(sc, "handle", V.reshape(-1, 3), bl.grid(70, 40, wrap_v=True), po)
# coffee: dark, golden crema that has been stirred into a spiral
cf, g = bl.mat("coffee")
o = g.obco
r = (o.x * o.x + o.y * o.y) ** .5
an = g.n("ShaderNodeMath", operation="ARCTAN2")
g.put(an.inputs[0], o.y)
g.put(an.inputs[1], o.x)
an = bl.S(g, an.outputs[0])
tw = an + (r + .35).max(.05)._m("LOGARITHM", 2.718) * 3.4                       # turned more towards the middle
v = g.vec(tw.sin() * 1.0, (tw + 1.5708).sin() * 1.0, r * .85)
n1 = g.noise(v, 1.7, 6, .62, .5)
n2 = g.noise(o, 5.5, 5, .7)
arm = (tw * 1.0 + n2 * 1.1).sin().map(-1, 1, 0, 1)
k = (arm * .62 + n1 * .55).ss(.42, .86)
edge = r.ss(3.55, 4.12)
bub = g.voronoi(o, 6.5).map(0, .5, 1, 0) * r.ss(3.5, 4.1)
col = g.mix((.030, .0095, .0035), (.36, .155, .045), k * .82)
col = g.mix(col, (.50, .26, .095), edge * n2.map(.35, .65, .45, 1.0))
g.out(g.principled(color=col, rough=.10, spec=.5, coat=.5, normal=g.bump(bub * edge + k * .10, .05, .5)), haze=False)
a = np.linspace(0, 2 * np.pi, 180, endpoint=False)
rr = np.array([0, .4, .8, 1.3, 1.9, 2.5, 3.1, 3.6, 3.95, 4.15, 4.25, 4.31])
zz = np.array([0] * 9 + [.01, .045, .12])                                       # it climbs a little at the wall
V = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), np.repeat(zz[:, None], 180, 1)], -1).reshape(-1, 3)
c = bl.mesh(sc, "coffee", V, bl.grid(12, 180, wrap_v=True), cf)
c.location = (*CUP, 5.15)
ads.sun(sc, (-.80, .55, 1.02), .78, .9, (1, .95, .87))
bl.area(sc, (-60, 40, 60), (6, 0, 0), 50, 50, 22000, (1, .97, .94))
bl.cam(sc, (0, 0, 130), (0, 0, 0), 36 * 130 / 36.5, up=(0, 1, 0))
bl.shoot(sc, "loop", (2048, 1317), 160, False)
