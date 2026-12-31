"""ODD: one striped sock on the line, the peg beside it holds nothing. ./W -m 3 -t 4 src/signs/p_odd.py [fast]   Units: centimetres. We look along +y at a coral wall, sun from the upper left."""
import bpy
import numpy as np

from signs import ads, bl
from signs.fx import fbm

r = np.random.default_rng(14)
F = bl.FAST
sc = bl.start((1.0, .95, .92), .36)
WALL = 11.0
m = ads.paper_mat(ads.lin("#f0846c"), 1.0)
bl.mesh(sc, "wall", [(-200, WALL, -200), (200, WALL, -200), (200, WALL, 200), (-200, WALL, 200)], [(0, 1, 2, 3)], m, False)
ZL = 15.2                                                                       # height of the line
# ---------------------------------------------------------------- sock: a flat hose along a bent middle line, stripes go round with it
C = ads.curve([(0, 15.7), (.05, 12.5), (0, 8.5), (-.05, 4.6), (.15, 1.4), (1.0, -1.25), (3.0, -2.95), (5.7, -3.75), (8.4, -4.25), (10.9, -4.65), (12.35, -4.85)], 900)
nu, nv = 900, 220
q = np.linspace(0, 1, nu)
ln = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
T = np.gradient(C, axis=0)
T /= np.linalg.norm(T, axis=1, keepdims=True)
N = np.stack([T[:, 1], -T[:, 0]], -1)                                          # towards the heel (outer side of the bend): left/below
N = -N if (N[450] @ np.array([-1, -1.0])) < 0 else N
S = [0, .05, .15, .30, .42, .50, .58, .68, .80, .90, .955, .985, 1.0]
IN = [3.75, 3.7, 3.50, 3.15, 2.95, 2.95, 2.75, 2.65, 2.75, 2.65, 2.2, 1.5, .05]    # half width towards the front of the leg / top of the foot
OUT = [3.75, 3.7, 3.55, 3.35, 3.95, 4.9, 4.6, 3.25, 2.85, 2.65, 2.2, 1.5, .05]      # towards the heel
TH = [.55, .55, .75, .95, 1.10, 1.30, 1.30, 1.15, 1.05, .95, .75, .5, .03]         # half thickness
wi, wo, th = ads.soft(q, S, IN), ads.soft(q, S, OUT), ads.soft(q, S, TH)
a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
c, s = np.cos(a), np.sin(a)
side = np.sign(c) * np.abs(c) ** .9
w = np.where(side[None] > 0, wo[:, None], wi[:, None]) * side[None]
y = th[:, None] * np.sign(s) * np.abs(s) ** .75
f1 = fbm(nu, nv // 2, 150, 4, .5, 4, (1, .5)) - .5
f1 = np.concatenate([f1, f1[:, ::-1]], 1)
# folds: soft ones across the ankle, long ones down from the peg
bend = np.exp(-((q - .505) / .075) ** 2)[:, None]
y = y + (s[None] < 0) * (-.30 * bend * np.sin((q[:, None] * 62 + side[None] * 1.4)) * np.clip(-side[None] * .8 + .45, 0, 1)) + .85 * f1 * np.minimum(1, th / .8)[:, None]
pull = np.exp(-q / .14)[:, None] * .22 * np.cos(side[None] * 5.2)
y = y + pull
X = C[:, None, 0] + N[:, None, 0] * w
Z = C[:, None, 1] + N[:, None, 1] * w
Z += np.exp(-q / .05)[:, None] * (-.30 * np.sin(np.abs(side[None]) * np.pi) ** 2)         # the hem sags between corner and peg
Y = y + .0
Vs = np.stack([X, Y, Z], -1)
kn, g = bl.mat("knit")
u, v = g.attr("su", "Fac"), g.attr("sv", "Fac")
NW, NR = 96.0, ln / .128                                                        # stitches round, rows along
rib = 1.0 - u.ss(.105, .115)                                                    # the cuff is knitted in ribs
cx = v * NW
fx = cx.frac() - .5
row = u * NR + fx.abs() * 1.5                                                    # each stitch is a V
fy = row.frac() - .5
yarn = (1.0 - (fx.abs() * 2.0 - .5).abs() * 1.7).sat() * (1.0 - (fy * fy) * 3.0).sat()
ribs = (v * NW / 4.0 * 6.2832).sin().map(-.5, .6, 0, 1)
hgt = g.mix(yarn, yarn * .35 + ribs * 1.1, rib)
st = ((row - fy) / NR)                                                           # colour changes only from row to row
band = (st * 13.5).frac()
sand, navy, must = (.78, .70, .55), (.022, .050, .115), (.045, .285, .265)
col = g.mix(sand, navy, (band < .5))
heel = g.attr("heel", "Fac")
col = g.mix(col, must, heel > .5)
col = g.mix(col, must, st > .885)
col = g.mix(col, must, rib)
k = hgt.map(0, 1, .50, 1.08) * g.noise(g.pos, 1.2, 5, .6).map(.3, .7, .90, 1.06)
col = col * g.vec(k, k, k)
g.out(g.mixs(g.principled(color=col, rough=.95, spec=.15, sheen=.35, normal=g.bump(hgt + g.noise(g.pos, 24, 3) * .3, .055, .85)), g.translucent(col), .12), haze=False)
su, sv = np.repeat(q, nv), np.tile(a / 2 / np.pi, nu)
hq = np.abs(q[:, None] - .505) / (.004 + .088 * np.clip(side[None] * 1.25 - .10, 0, 1) ** .8)
hl = np.where(side[None] > .08, np.clip(1.5 - hq, 0, 1), 0)
FQ = bl.grid(nu, nv, wrap_v=True)
bl.mesh(sc, "sock", Vs.reshape(-1, 3), FQ, kn, True, attrs=dict(su=su, sv=sv, heel=np.broadcast_to(hl, (nu, nv)).ravel()))
# fuzz of the wool along its outline
m = 5000 if F else 26000
i, j = r.integers(4, nu - 6, m), r.integers(0, nv, m)
P = Vs[i, j]
nr = np.stack([N[i, 0] * side[j], np.sign(s[j]) * .6, N[i, 1] * side[j]], -1) + r.normal(0, .5, (m, 3))
nr /= np.linalg.norm(nr, axis=1, keepdims=True)
hr, g = bl.mat("fuzz")
g.out(g.mixs(g.principled(color=(.55, .50, .46), rough=.9), g.translucent((.7, .62, .55)), .5), haze=False)
ads.hairs(sc, "fuzz", P, nr * np.exp(r.normal(np.log(.17), .4, m))[:, None], .0055, hr, .7)
# ---------------------------------------------------------------- line: three strands twisted, a little slack
x = np.linspace(-60, 60, 5000)
zl = ZL + .00042 * x ** 2 - .30 * np.exp(-(np.abs(x + 1.5) / 14))
ro, g = bl.mat("rope")
fz = g.noise(g.pos, 18, 4, .7)
g.out(g.principled(color=g.mix((.62, .52, .38), (.85, .77, .62), fz), rough=.9, normal=g.bump(fz, .02, .6)), haze=False)
ads.tubes(sc, "line", [np.stack([x, .10 * np.cos(x * 5.2 + p), zl + .10 * np.sin(x * 5.2 + p)], -1) for p in (0, 2.094, 4.189)], .118, ro, 8)
# ---------------------------------------------------------------- pegs of beech with a steel spring
wd, g = bl.mat("beech")
o = g.obco
gr = g.noise(g.vec(o.x * 5.0, o.y * 5.0, o.z * .35), 1.8, 6, .62, .4)
g.out(g.principled(color=g.mix((.50, .30, .145), (.74, .52, .29), gr.ss(.28, .7)), rough=.55, spec=.35, normal=g.bump(gr, .02, .5)), haze=False)
me, g = bl.mat("spring")
g.out(g.principled(color=(.62, .62, .64), metal=1, rough=.28), haze=False)


def peg(px, tilt, gap):
    """two halves, one before and one behind the line; 7.4 long, its mouth at the line"""
    from mathutils import Matrix
    zc = float(np.interp(px, x, zl))
    M = Matrix.Translation((px, 0, zc)) @ Matrix.Rotation(np.radians(tilt), 4, "Y")
    z = np.linspace(-1.35, 6.1, 90)
    for sd in (-1, 1):
        inner = np.interp(z, [-1.35, -.9, -.28, 0, .28, .8, 1.9, 2.5, 6.1], [.20, .06, .05, .17, .05, .05, .10, .10, .62]) + gap * np.interp(z, [-1.35, 2.2, 6.1], [1, 0, 0])
        thick = np.interp(z, [-1.35, -.9, 0, 2, 4.5, 6.1], [.10, .36, .46, .50, .44, .34])
        hw = .50 + 0 * z
        rows = []
        b = .07
        for k_ in range(len(z)):
            i0, t0 = inner[k_], thick[k_]
            sq = [(-hw[k_] + b, i0), (hw[k_] - b, i0), (hw[k_], i0 + b), (hw[k_], i0 + t0 - b), (hw[k_] - b, i0 + t0), (-hw[k_] + b, i0 + t0), (-hw[k_], i0 + t0 - b), (-hw[k_], i0 + b)]
            rows.append([(p[0], sd * p[1], z[k_]) for p in sq])
        V = np.array(rows).reshape(-1, 3)
        FF = bl.grid(len(z), 8, wrap_v=True)
        e = len(V) - 8
        V = np.concatenate([V, V[:8].mean(0, keepdims=True), V[-8:].mean(0, keepdims=True)])
        n_ = len(V)
        k8 = np.arange(8)
        F3 = np.concatenate([FF[:, [0, 1, 2]], FF[:, [0, 2, 3]], np.stack([k8, (k8 + 1) % 8, np.full(8, n_ - 2)], 1), np.stack([e + k8, e + (k8 + 1) % 8, np.full(8, n_ - 1)], 1)])
        ob = bl.mesh(sc, "peg", V, F3 if sd > 0 else F3[:, ::-1], wd, False)
        ob.matrix_world = M
    t = np.linspace(0, 1, 400)                                                  # spring: a coil through both halves, two arms over the outside
    coil = np.stack([-.62 + 1.24 * t, .33 * np.cos(t * 2 * np.pi * 7), 2.25 + .33 * np.sin(t * 2 * np.pi * 7)], -1)
    ob = ads.tubes(sc, "spring", [coil] + [ads.curve([(sx * .62, .33 * sd, 2.25), (sx * .62, .62 * sd, 1.6), (sx * .55, .66 * sd, 1.15), (0, .66 * sd, 1.05)], 60) for sx in (-1, 1) for sd in (-1, 1)], .062, me, 8)
    ob.matrix_world = M


peg(-2.35, -4, .05)
peg(2.55, 3, .05)
peg(-13.4, -8, 0)
ads.sun(sc, (-.62, -.95, .72), .80, .9, (1, .955, .88), up=(0, -1, 0))
bl.area(sc, (-40, -60, 40), (0, 0, 4), 40, 40, 24000, (1, .97, .94))
VW = 57.5
bl.cam(sc, (0, -170, 6.6), (0, 0, 7.0), 36 * 170 / VW, sx=.152)                                    # sock left, words right: where it hangs the left quarter is covered
bl.shoot(sc, "odd", (2048, 1077), 160, False)
