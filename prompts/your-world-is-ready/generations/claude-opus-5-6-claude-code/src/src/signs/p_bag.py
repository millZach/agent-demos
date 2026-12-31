"""Bag of chips: two sheets of foil, joined at the edges and blown up (cloth with pressure). ./W -m 3 -t 4 src/signs/p_bag.py [fast]   Units: decimetres."""
import bpy
import numpy as np

from signs import bl
from signs.fx import fbm, ss
from signs.spec import CACHE

sc = bl.start((1, .9, .75), .5)
nx, nz = (70, 100) if bl.FAST else (130, 184)
W, H = 2.0, 2.8
r = np.random.default_rng(5)
x, z = np.meshgrid(np.linspace(-W / 2, W / 2, nx), np.linspace(0, H, nz), indexing="ij")
n = (fbm(nx, nz, nx * .3, 4, .5, 3) - .5) * .03
V, uv = [], []
for s in (-1, 1):
    e = np.minimum(np.minimum(x + W / 2, W / 2 - x), np.minimum(z - .16, H - .16 - z).clip(0))
    V.append(np.stack([x, s * (.004 + .05 * np.clip(e / .3, 0, 1)) + n * np.clip(e / .2, 0, 1), z], -1).reshape(-1, 3))
    uv.append(np.stack([x / W + .5 if s < 0 else .5 - x / W, z / H], -1).reshape(-1, 2))
k = nx * nz
G = bl.grid(nx, nz)
F = np.concatenate([G, G[:, ::-1] + k])
V, uv = np.concatenate(V), np.concatenate(uv)
# join the rim: side edges and the flat strips at top and bottom share their points
i = np.arange(k).reshape(nx, nz)
rim = np.zeros((nx, nz), bool)
rim[[0, -1]] = True
rim[:, z[0] <= .16] = True
rim[:, z[0] >= H - .16] = True
m = np.arange(2 * k)
m[k + i[rim]] = i[rim]
F = m[F]
F = F[np.array([len(set(f)) for f in F]) == 4]
back = (F >= k).any(1)
keep = np.ones(len(F), bool)
srt = np.sort(F, 1)
_, first = np.unique(srt, axis=0, return_index=True)
keep[:] = False
keep[first] = True
F = F[keep]
u = np.unique(F)
new = np.full(2 * k, -1)
new[u] = np.arange(len(u))
mt, g = bl.mat("foil")
c = g.image(CACHE + "/label_bag.png", g.uv)
g.out(g.principled(color=c, metal=.35, rough=g.noise(g.obco, 3, 4).map(.3, .7, .20, .34), coat=.5, coat_rough=.12, normal=g.bump(g.noise(g.obco, 14, 4), .006)), haze=False)
o = bl.mesh(sc, "bag", V[u], new[F], mt, uv=uv[u])
vg = o.vertex_groups.new(name="pin")
Zp = V[u][:, 2]
q = o.modifiers.new("cloth", "CLOTH")
s = q.settings
s.quality, s.mass, s.air_damping = 10, .12, 3
s.tension_stiffness = s.compression_stiffness = 90
s.shear_stiffness, s.bending_stiffness = 60, 1.4
s.use_pressure = True
s.uniform_pressure_force = 5.5
s.effector_weights.gravity = 0.0
N = 50
q.point_cache.frame_end = N
sc.frame_start, sc.frame_end = 1, N
for f in range(1, N + 1):
    sc.frame_set(f)
me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
o.modifiers.clear()
o.data = me
W_ = np.empty(len(me.vertices) * 3, "f4")
me.vertices.foreach_get("co", W_)
W_ = W_.reshape(-1, 3)
c = np.exp(-(np.minimum(np.abs(Zp - .07), np.abs(Zp - H + .07)) / .075) ** 6)       # crimped strips
W_[:, 1] += .012 * np.sin(V[u][:, 0] * 95) * c
me.vertices.foreach_set("co", W_.ravel())
me.update()
print("bag size", W_.min(0), W_.max(0))
sb = o.modifiers.new("s", "SUBSURF")
sb.levels = sb.render_levels = 2
o.rotation_euler = (np.radians(-4), 0, np.radians(-16))
bl.card_(sc, (-5, -3, 2.4), (0, 0, 1.4), 1.6, 5, (1, .97, .92), 7)
bl.card_(sc, (5, -4, 2.0), (0, 0, 1.4), .8, 5, (1, .95, .88), 4)
bl.area(sc, (-4, -6, 7), (0, 0, 1.4), 2, 2, 420, (1, .97, .9))
bl.area(sc, (3, 5, 5), (0, 0, 1.4), 2, 2, 300, (1, .92, .8))
bl.cam(sc, (0, -14, 1.9), (0, 0, 1.38), 36 / (2.6 / 14), f=16)
bl.shoot(sc, "bag", (900, 1100), 140)
