"""The gigantic potato chip (parts/chip) and the crumbs of salt round it. ./W -m 4 -t 4 src/signs/p_chip.py [fast]
Units: centimetres (one Blender unit = 1 cm)."""
import numpy as np

import bpy
from signs import bl
from signs.fx import fbm, blur, ss

r = np.random.default_rng(12)
N = 700 if bl.FAST else 1500
R = 4.2                                                                       # half length
y, x = np.meshgrid(np.linspace(-1.08, 1.08, N), np.linspace(-1.08, 1.08, N), indexing="ij")
th = np.arctan2(y, x)
# outline: an oval slice with the small waves of a potato's skin, one bite of an edge broken off
out = 1.0 + .035 * np.sin(2 * th + .6) + .028 * np.sin(3 * th + 2.1) + .014 * np.sin(5 * th + .3) + .008 * np.sin(11 * th + 1) + .004 * np.sin(23 * th)
rad = np.hypot(x / 1.0, y / .84) / out
n1 = (fbm(N, N, N * .06, 5, .55, 5) - .5)
rad = rad + n1 * .018
X, Y = x * R, y * R
# big form: saddle, one side curled in, irregular waves towards the edge
f1, f2 = fbm(N, N, N * .55, 3, .5, 7) - .5, fbm(N, N, N * .22, 3, .5, 8) - .5
Z = 1.55 * (x ** 2 - 1.0 * y ** 2) + 1.0 * f1 + .55 * f2 * ss(rad, .1, 1)
Z = Z + .55 * np.maximum(rad - .62, 0) ** 1.4 * np.sin(3 * th + 1.2) * 1.6
# blisters: the slice splits into two skins, the upper one bulges
ridge = .085 * np.sin(2 * np.pi * (X * np.cos(.16) + Y * np.sin(.16) + .10 * f2 * 3) / .56)        # ridged: one sees from far away what it is
Z = Z + ridge * (1 - .35 * ss(rad, .9, 1))
top = np.zeros((N, N))
bub = np.zeros((N, N))
for k in range(46):
    a = r.uniform(0, 2 * np.pi)
    d = np.sqrt(r.uniform(0, .92))
    cx, cy = d * np.cos(a), d * np.sin(a) * .84
    s = r.choice([r.uniform(.018, .04), r.uniform(.04, .085), r.uniform(.09, .16)], p=[.45, .38, .17])
    e, q = r.uniform(.75, 1.25), r.uniform(0, 3.1)
    dx, dy = x - cx, y - cy
    u, v = (dx * np.cos(q) + dy * np.sin(q)) / (s * e), (-dx * np.sin(q) + dy * np.cos(q)) / (s / e)
    m = np.hypot(u, v) + n1 * .5
    h = np.sqrt(np.clip(1 - m ** 2, 0, 1)) * ss(1 - m, 0, .35)
    sgn = 1 if r.random() < .68 else -.7
    top += sgn * h * s * R * r.uniform(.28, .5)
    bub = np.maximum(bub, h * (sgn > 0) * r.uniform(.4, 1))
fine = fbm(N, N, N * .012, 4, .6, 9) - .5
mid = fbm(N, N, N * .045, 4, .55, 10) - .5
top = top + mid * .055 + fine * .010
bot = -.2 * top + mid * .03
edge = ss(rad, .90, 1.0)
thick = .06 * (1 - .8 * edge)
Zt, Zb = Z + top * (1 - .8 * edge) + thick, Z + bot * (1 - .8 * edge) - thick
ok = rad < 1.0
idx = -np.ones((N, N), int)
idx[ok] = np.arange(ok.sum())
f = ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]
i, j = np.nonzero(f)
F = np.stack([idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]], 1)
n = int(ok.sum())
used = np.zeros(n, bool)
used[F.ravel()] = True
# rim: border edges join the upper to the lower skin
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])
key = np.sort(E, 1) @ np.array([n, 1])
_, first, cnt = np.unique(key, return_index=True, return_counts=True)
B = E[first[cnt == 1]]
V = np.concatenate([np.stack([X[ok], Y[ok], Zt[ok]], 1), np.stack([X[ok], Y[ok], Zb[ok]], 1)])
FF = np.concatenate([F, F[:, ::-1] + n, np.stack([B[:, 1], B[:, 0], B[:, 0] + n, B[:, 1] + n], 1)])
# colour: pale gold, browner at the rim and on the blisters, darker veins, green-less
big = fbm(N, N, N * .4, 4, .55, 21)
br = np.clip(.62 * ss(rad + n1 * .22, .74, 1.02) + .75 * bub ** 1.5 * ss(big, .3, .7) + .35 * ss(big, .52, .8) + .3 * np.maximum(mid, 0) * 2, 0, 1)
burn = np.clip(ss(rad + n1 * .35 + f2 * .2, .93, 1.06) * .9 + (bub > .8) * bub * .25 * (big > .55), 0, 1)
A = np.concatenate([br[ok]] * 2), np.concatenate([burn[ok]] * 2)
sc = bl.start((.02, .02, .022))
m, g = bl.mat("chip")
a, b = g.attr("br", "Fac"), g.attr("burn", "Fac")
p = g.obco
cell = g.voronoi(p, 26, smooth=None)                                            # starch cells, half a millimetre
fn = g.noise(p, 9, 6, .62)
col = g.mix(g.mix((.86, .57, .125), (.62, .24, .025), a), (.20, .055, .010), b * .9)
col = g.mix(col, (.92, .68, .20), (fn.ss(.5, .72)) * .45)
col = g.mix(col, (.42, .15, .02), g.noise(p, 30, 3).ss(.60, .75) * .35)
nor = g.bump(cell * .30 + fn * .5 + g.noise(p, 60, 3) * .2, .018, .7)
sh = g.principled(color=col, rough=fn.map(.3, .7, .34, .58), normal=nor, spec=.5, coat=.15, coat_rough=.25)
tl = g.translucent(g.mix(col, (1.0, .55, .12), .45))
g.out(g.mixs(sh, tl, .30), haze=False)
chip = bl.mesh(sc, "chip", V, FF, m, attrs=dict(br=A[0], burn=A[1]))
# salt: small broken cubes lying on the upper skin
sm, g = bl.mat("salt")
g.out(g.principled(color=(.97, .97, .97), rough=.25, trans=.12, ior=1.54, emit=(1, 1, 1), power=.05), haze=False)
import bmesh
cub = []
for k in range(6):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co *= 1 + r.normal(0, .12)
        v.co.x *= 1 + .2 * r.normal()
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.10, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"salt{k}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(sm)
    cub.append(me)
I, J = np.nonzero(rad < .96)
gx = fbm(N, N, N * .2, 3, .5, 31)
pr = gx[I, J] ** 1.3
pk = r.choice(len(I), 620, replace=False, p=pr / pr.sum())
for c in pk:
    i, j = I[c], J[c]
    o = bpy.data.objects.new("s", cub[r.integers(6)])
    s = float(np.exp(r.normal(np.log(.052), .36)))
    o.location = (X[i, j], Y[i, j], Zt[i, j] + s * .3)
    o.scale = (s,) * 3
    o.rotation_euler = r.uniform(0, 6.28, 3)
    o.parent = chip
    sc.collection.objects.link(o)
from mathutils import Euler
chip.rotation_euler = Euler((np.radians(56), np.radians(-20), np.radians(-16)))
# light: hard sun from the upper left behind, big soft front fill, warm kick from below
bl.area(sc, (-17, -5, 11), (0, 0, 0), 3, 3, 5600, (1, .97, .90))
bl.area(sc, (14, -18, 2), (0, 0, 0), 14, 14, 1000, (1, .95, .88))
bl.area(sc, (8, 14, 9), (0, 0, 0), 6, 6, 5200, (1, .88, .66))
bl.cam(sc, (0, -30, 0), (0, 0, 0), 100, f=16)
bl.shoot(sc, "chip", (2000, 1500), 160)
