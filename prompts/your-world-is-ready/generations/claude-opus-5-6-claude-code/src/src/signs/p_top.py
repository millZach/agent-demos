"""ORBO: a gobstopper cut in half, ring in ring in ring. ./W -m 3 -t 4 src/signs/p_top.py [fast]   Units: centimetres."""
import bpy
import numpy as np

from signs import bl
from signs.fx import fbm, ss

r = np.random.default_rng(8)
sc = bl.start((.9, .16, .10), .15)
R = 3.0
RING = [(.00, .055, (.92, .90, .84)), (.055, .13, (.80, .06, .05)), (.13, .20, (.93, .90, .84)), (.20, .29, (.10, .32, .62)), (.29, .36, (.95, .80, .20)), (.36, .46, (.93, .90, .84)),
        (.46, .54, (.85, .20, .42)), (.54, .60, (.95, .92, .86)), (.60, .69, (.12, .52, .28)), (.69, .75, (.96, .93, .87)), (.75, .84, (.95, .48, .06)), (.84, .91, (.95, .92, .86)), (.91, 1.01, (.62, .05, .10))]
N = 900 if bl.FAST else 1700
y, x = np.meshgrid(np.linspace(-1, 1, N), np.linspace(-1, 1, N), indexing="ij")
rad = np.hypot(x, y)
an = np.arctan2(y, x)
n = fbm(N, N, N * .25, 6, .55, 2) - .5
q = rad * (1 + .012 * np.sin(3 * an + 1) + .008 * np.sin(5 * an)) + n * .018           # sugar layers are never perfectly round
col = np.zeros((N, N, 3), np.float32)
hh = np.zeros((N, N), np.float32)
for i, (a, b, c) in enumerate(RING):
    w = 1 / (1 + np.exp(-(q - a) / .0035)) - 1 / (1 + np.exp(-(q - b) / .0035)) if a > 0 else 1 - 1 / (1 + np.exp(-(q - b) / .0035))
    col += w[..., None] * np.array(c)
    hh += w * (.010 if i % 2 else 0)
    hh -= .02 * np.exp(-((q - b) / .003) ** 2)
grain = fbm(N, N, 9, 3, .6, 5)
sm = fbm(N, N, 40, 5, .6, 6, (1, 1))
col = col * (.86 + .22 * grain[..., None]) * (1 - .10 * ss(sm, .5, .8)[..., None])
sm2 = np.roll(col, 14, 1) * .06 + np.roll(col, 30, 1) * .04                               # the saw dragged colour along
col = col * .90 + sm2
z = hh * .5 + (grain - .5) * .03 + (sm - .5) * .05
for k in range(16):                                                               # saw marks
    c = r.uniform(-1, 1)
    z += .010 * np.exp(-((y - c - .05 * x) / .004) ** 2) * r.choice([-1, 1])
ok = rad < .992
idx = -np.ones((N, N), int)
idx[ok] = np.arange(ok.sum())
i, j = np.nonzero(ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:])
F = np.stack([idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]], 1)
m, g = bl.mat("cut")
sh = g.principled(color=g.attr("col"), rough=g.noise(g.obco, 3, 5).map(.3, .7, .30, .55), spec=.5, sss=.25, normal=g.bump(g.noise(g.obco, 22, 4, .6), .02, .6))
sh.k.node.inputs["Subsurface Radius"].default_value = (1, .6, .4)
sh.k.node.inputs["Subsurface Scale"].default_value = .06
g.out(sh, haze=False)
V = np.stack([x[ok] * R, y[ok] * R, z[ok]], 1)
cut = bl.mesh(sc, "cut", V, F, m, attrs=dict(col=col[ok]))


def shell(name, c, half, seed, scale=1.0, rot=(0, 0, 0)):
    m, g = bl.mat(name)
    p = g.obco
    big = g.noise(p, .9, 4)
    sp = g.voronoi(g.vec(p.x + seed * 9.0, p.y, p.z), 2.6)
    s2 = g.voronoi(g.vec(p.x + seed * 5.0, p.y + 3.0, p.z), 5.2)
    k = g.mix(tuple(c), tuple(np.array(c) * .72), big.ss(.4, .65))
    k = g.mix(k, (.93, .90, .84), (1.0 - (sp + g.noise(p, 6, 3) * .12).ss(.10, .17)) * .9)
    k = g.mix(k, (.10, .25, .55), (1.0 - (s2 + g.noise(p, 9, 3) * .1).ss(.07, .11)) * .8)
    sh = g.principled(color=k, rough=g.noise(p, 2.2, 4).map(.3, .7, .10, .30), spec=.5, coat=.5, coat_rough=.06, sss=.2, normal=g.bump(g.noise(p, 1.4, 4) + g.noise(p, 9, 3) * .15, .05, .7))
    sh.k.node.inputs["Subsurface Scale"].default_value = .08
    g.out(sh, haze=False)
    nu, nv = 160, 320
    th = np.linspace(np.pi / 2 if half else 0, np.pi, nu)
    ph = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing="ij")
    rr = R * scale
    V = np.stack([rr * np.sin(T) * np.cos(P), rr * np.sin(T) * np.sin(P), rr * np.cos(T)], -1).reshape(-1, 3)
    o = bl.mesh(sc, name, V, bl.grid(nu, nv, wrap_v=True)[:, ::-1], m)
    o.rotation_euler = rot
    return o


back = shell("half", (.62, .05, .10), True, 1)
back.parent = cut
from mathutils import Euler
cut.rotation_euler = Euler((np.radians(72), 0, np.radians(-34)))
cut.location = (-.2, 0, .35)
o = shell("whole", (.86, .30, .05), False, 2, .62)
o.location = (3.6, 1.3, -1.55)
o = shell("whole2", (.05, .28, .50), False, 3, .50)
o.location = (-3.35, .7, -1.85)
o = shell("whole3", (.80, .66, .10), False, 4, .40)
o.location = (-2.1, -2.7, -2.2)
fl, g = bl.mat("floor")
g.out(g.principled(color=(.70, .030, .018), rough=.32, spec=.4), haze=False)
q = np.linspace(0, 1, 60)
yz = np.concatenate([[(-40, -3.42), (10, -3.42)], np.stack([10 + 12 * np.sin(q * np.pi / 2), 8.58 - 12 * np.cos(q * np.pi / 2)], 1)[1:], [(22, 60)]])         # paper sweep, no line between floor and wall
bl.mesh(sc, "sweep", np.concatenate([np.c_[np.full(60 + 2, x_), yz] for x_ in (-60.0, 60.0)]), bl.grid(2, 62), fl)
bl.area(sc, (-9, -9, 12), (0, 0, 0), 5, 5, 1500, (1, .97, .92))
bl.area(sc, (10, -6, 3), (0, 0, 0), 3, 9, 900, (1, .95, .9))
bl.area(sc, (3, 9, 9), (0, 0, 0), 5, 3, 1500, (1, .95, .9))
bl.area(sc, (0, 6, 26), (0, 22, 3), 30, 8, 15000, (1, .9, .85))
bl.cam(sc, (0, -26, 3.2), (0, 0, .55), 80, f=8)
bl.shoot(sc, "orbo", (1500, 1500), 160, False)
