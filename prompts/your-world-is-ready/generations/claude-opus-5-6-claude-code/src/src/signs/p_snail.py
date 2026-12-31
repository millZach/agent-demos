"""SNAIL MAIL: a snail with a stamp on its shell, on its way since yesterday. ./W -m 3 -t 4 src/signs/p_snail.py [fast]   Units: centimetres. It crawls to the right (+x), we look along +y."""
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from signs import ads, bl
from signs.fx import blur, fbm
from signs.spec import CACHE

r = np.random.default_rng(4)
sc = bl.start((.95, 1.0, .90), .36)
ads.cyc(sc, ads.lin("#b7cb4f"), 26, 17, .5)
# ---------------------------------------------------------------- shell: a pipe that winds round and gets wider by three quarters each turn
A_END, TURNS, B = np.radians(-68), 4.7, np.log(1.78) / (2 * np.pi)
R0, a_, c_, h_ = 1.58, .435, .53, .60
nt, nf = 900, 110
tau = np.linspace(0, TURNS * 2 * np.pi, nt)
rr = R0 * np.exp(-B * tau)
al = A_END + tau
grow = fbm(nt, 8, 9, 4, .6, 5)[:, :1] - .5                                     # every rest while it grew left a fine step
fi = np.linspace(0, 2 * np.pi, nf, endpoint=False)
k = rr[:, None] * (1 + .018 * grow + .05 * np.exp(-tau / .05)[:, None])
rad = rr[:, None] + k * a_ * np.cos(fi)[None]
ax = h_ * (R0 - rr)[:, None] + k * c_ * np.sin(fi)[None]
P = np.stack([rad * np.cos(al)[:, None], -ax, rad * np.sin(al)[:, None]], -1)
M = Matrix.Translation((-.60, .52, 2.36)) @ Matrix.Rotation(np.radians(-17), 4, "X") @ Matrix.Rotation(np.radians(9), 4, "Z")
M3 = np.array(M)
P = P @ M3[:3, :3].T + M3[:3, 3]
sh, g = bl.mat("shell")
t, f = g.attr("tau", "Fac"), g.attr("phi", "Fac")
line = g.noise(g.vec(t * 9.0, f * .8, 0.0), 2.6, 6, .72)
slow = g.noise(g.vec(t * 1.1, f * 2.0, 4.0), 1.5, 4, .6)
w = f + (slow - .5) * .22
band = w.ss(.55, .75) * (1.0 - w.ss(1.02, 1.2)) + w.ss(1.55, 1.66) * (1.0 - w.ss(1.98, 2.12)) + w.ss(-.72, -.60) * (1.0 - w.ss(-.30, -.12))
band = band.min(1.0) * line.ss(.24, .5)
c = g.mix((.60, .38, .17), (.80, .58, .31), line.ss(.3, .7))
c = g.mix(c, (.130, .042, .012), band * .95)
c = g.mix(c, (.36, .17, .06), t.ss(9, 22) * .55)
c = g.mix((.93, .83, .66), c, t.ss(.03, .16))
g.out(g.principled(color=c, rough=line.map(.3, .7, .22, .36), spec=.5, coat=.5, coat_rough=.10, normal=g.bump(line, .035, .55)), haze=False)
F = bl.grid(nt, nf, wrap_v=True)
bl.mesh(sc, "shell", P.reshape(-1, 3), F, sh, True, attrs=dict(tau=np.repeat(tau, nf), phi=np.tile((fi + np.pi) % (2 * np.pi) - np.pi, nt)))
# ---------------------------------------------------------------- stamp: paper laid over the shell; it follows the large form and bridges the seams
tree = BVHTree.FromPolygons([Vector(p) for p in P.reshape(-1, 3)], [tuple(int(i) for i in f_) for f_ in F])
nx, nz = 90, 108
SW, SH, TURN = 1.52, 1.82, np.radians(10)
u, v = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-.5, .5, nz), indexing="ij")
sx, sz = -1.22 + SW * (u * np.cos(TURN) - v * SH / SW * np.sin(TURN)), 3.02 + SW * (u * np.sin(TURN) + v * SH / SW * np.cos(TURN))
Y0 = np.full((nx, nz), np.nan)
for i in range(nx):
    for j in range(nz):
        h = tree.ray_cast(Vector((sx[i, j], -20, sz[i, j])), Vector((0, 1, 0)))
        if h[0] is not None:
            Y0[i, j] = h[0].y
print("stamp hits", np.isfinite(Y0).mean().round(3), "depth", np.nanmin(Y0).round(2), np.nanmax(Y0).round(2))
Y0 = np.where(np.isfinite(Y0), Y0, np.nanmax(Y0))
Yp = Y0.copy()
for i in range(40):
    Yp = np.minimum(blur(Yp.astype(np.float32), 3.0), Y0)
Yp = blur(np.asarray(Yp, np.float32), 1.6) - .022
Yp -= .05 * np.clip((np.hypot(u - .5, v - .5) < .22) * (.22 - np.hypot(u - .5, v - .5)) / .22, 0, 1) ** 1.2      # one corner has come loose
st, g = bl.mat("stamp")
col, alp = g.image(CACHE + "/label_stamp.png", g.uv, alpha=True)
fib = g.noise(g.uv, 60, 4, .7)
g.out(g.mixs(g.clear((1, 1, 1)), g.principled(color=col, rough=.62, spec=.3, normal=g.bump(fib, .006, .4)), alp > .5), haze=False)
bl.mesh(sc, "stamp", np.stack([sx, Yp, sz], -1).reshape(-1, 3), bl.grid(nx, nz), st, True, uv=np.stack([u + .5, v + .5], -1).reshape(-1, 2))
# ---------------------------------------------------------------- body
XS = [-4.3, -3.6, -2.6, -1.2, .3, 1.5, 2.4, 3.0, 3.40, 3.62, 3.70]
WD = [.02, .24, .48, .68, .76, .70, .58, .52, .44, .28, .05]
ZT = [.02, .17, .40, .62, .86, 1.12, 1.40, 1.56, 1.50, 1.30, 1.08]
ZB = [0, 0, 0, 0, 0, 0, .10, .46, .74, .90, 1.02]
nb, na = 420, 150
x = np.linspace(-4.3, 3.70, nb)
wd, zt, zb = (np.maximum(ads.soft(x, XS, q), 0) for q in (WD, ZT, ZB))
a = np.linspace(0, 2 * np.pi, na, endpoint=False)
c, s = np.cos(a), np.sin(a)
yy = wd[:, None] * np.sign(c) * np.abs(c) ** .85
zz = np.where(s > 0, np.abs(s) ** .95, 0)[None] * (zt - zb)[:, None]
zz = zz + zb[:, None] - np.where(s < 0, np.abs(s) ** .7, 0)[None] * (.10 * (zb > .03) + .25 * np.clip(zb, 0, .6))[:, None]
ed = np.exp(-(np.clip(zz - zb[:, None], 0, None) / .10) ** 2) * (np.abs(c) > .2) * (1 - ads.soft(x, [-4.3, 2.0, 2.7, 3.7], [0, 0, 1, 1]))[:, None]
yy = yy * (1 + ed * (.17 + .06 * np.sin(x * 9 + 1)[:, None] + .04 * np.sin(x * 23)[:, None]))        # hem of the foot, a little wavy
w = fbm(nb, na, 14, 4, .6, 6) - .5
yy, zz = yy * (1 + .05 * w), np.where(zz > .02, zz + .05 * w * (zz > .05), zz)
sk, g = bl.mat("skin")
o = g.pos
ce = g.voronoi(g.vec(o.x * .75, o.y, o.z * 1.1) + (g.noise(o, 3.0, 2, .5, color=True) - .5) * g.vec(.12, .12, .12), 15.0, feature="DISTANCE_TO_EDGE", rnd=.95)
ce2 = g.voronoi(o, 34.0, feature="DISTANCE_TO_EDGE")
hi = o.z.ss(.05, .8)
big = ce.ss(.0, .22)
c = g.mix((.235, .140, .070), g.mix((.60, .43, .235), (.42, .265, .130), hi), big * .75 + ce2.ss(0, .12) * .25)
c = g.mix(c, (.27, .19, .115), g.noise(o, 1.6, 4).ss(.45, .7) * .45)
g.out(g.principled(color=c, rough=.32, spec=.5, coat=.75, coat_rough=.14, sss=.14, normal=g.bump(ce.ss(.0, .30) + ce2.ss(.0, .25) * .25, .034, .62)), haze=False)
bl.mesh(sc, "body", np.stack([np.repeat(x[:, None], na, 1), yy, zz], -1).reshape(-1, 3), bl.grid(nb, na, wrap_v=True)[:, ::-1], sk)
bk, g = bl.mat("eye")
g.out(g.principled(color=(.012, .008, .006), rough=.12, coat=1), haze=False)
for y, dx, dz in ((-1, .10, 0), (1, -.12, .10)):
    L = ads.curve([(3.02, .20 * y, 1.35), (3.22, .25 * y, 1.75), (3.52 + dx, .36 * y, 2.30 + dz), (3.98 + dx, .52 * y, 2.92 + dz)], 90)
    q = np.linspace(0, 1, 90)
    rad = .150 - .085 * q ** .6 + .052 * np.exp(-((q - .955) / .045) ** 2) - .045 * np.clip((q - .97) / .03, 0, 1) ** 2
    ads.tubes(sc, "feeler", [L], [rad * (1 + .05 * np.sin(q * 90))], sk, 28)
    ads.tubes(sc, "eye", [np.linspace(L[-4] * .4 + L[-1] * .6, L[-1] + (L[-1] - L[-2]) * 1.3, 8)], [np.array([.058, .066, .068, .066, .060, .048, .030, .004])], bk, 20)
    L = ads.curve([(3.42, .17 * y, 1.10), (3.66, .20 * y, 1.00), (3.92, .25 * y, .84)], 40)
    q = np.linspace(0, 1, 40)
    ads.tubes(sc, "short", [L], [.095 - .035 * q + .02 * np.exp(-((q - .93) / .08) ** 2) - .06 * np.clip((q - .94) / .06, 0, 1) ** 2], sk, 20)
# the way it came: a shining track over the whole paper
x = np.linspace(-24, -3.2, 700)
wv = .16 * np.sin(x * .55 + 1.0) * ads.soft(x, [-24, -6, -3.2], [1, 1, 0])
wi = .44 + .07 * np.sin(x * 1.9) + .05 * (fbm(700, 4, 40, 4, .6, 9)[:, 0] - .5)
q = np.linspace(-1, 1, 15)
V = np.stack([np.repeat(x[:, None], 15, 1), wv[:, None] + wi[:, None] * q[None], np.repeat((.014 * (1 - np.abs(q) ** 6))[None], 700, 0) + .003], -1)
sl, g = bl.mat("slime")
n = g.noise(g.vec(g.pos.x * .7, g.pos.y * 1.6, 0.0), 4.0, 5, .65)
wet = g.noise(g.vec(g.pos.x * .5, g.pos.y * 1.1, 2.0), 1.7, 4, .6).ss(.30, .52)
g.out(g.mixs(g.clear((1, 1, 1)), g.mixs(g.clear((.80, .84, .66)), g.glossy((1, 1, 1), .13, g.bump(n, .06, .8)), g.fresnel(1.4) * 1.6 + .16), wet), haze=False)
bl.mesh(sc, "slime", V.reshape(-1, 3), bl.grid(700, 15), sl)
bl.card_(sc, (-7, -9, 11), (0, 0, 1.5), 9, 7, (1, .98, .94), 5)
bl.area(sc, (-9, -9, 16), (0, 0, 1), 9, 9, 3600, (1, .96, .88))
bl.area(sc, (9, 7, 9), (.5, 0, 1.6), 5, 5, 1900, (1, .97, .85), 50)
k = bl.card_(sc, (-4, 21, 5.2), (-5, 0, 0), 44, 6.5, (1, 1, .96), 3.4)                    # only for the shine on the track and the wet skin
k.visible_diffuse = False
bl.area(sc, (0, 4, 26), (0, 12, 4), 16, 16, 2600, (1, 1, .95))
VW = 14.6
bl.cam(sc, (1.5, -46, 9.0), (0, 0, 1.55), 36 * 46.7 / VW, f=14, focus=46.2, sx=-.168, sy=.109)
bl.shoot(sc, "snail", (2048, 1229), 180, False)
