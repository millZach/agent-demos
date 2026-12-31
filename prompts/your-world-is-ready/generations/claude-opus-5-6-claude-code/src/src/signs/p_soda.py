"""Fizzwick: the cold can, wet. ./W -m 3 -t 4 src/signs/p_soda.py [fast]   Units: centimetres."""
import bpy
import numpy as np

from signs import bl
from signs.spec import CACHE

r = np.random.default_rng(2)
sc = bl.start((1, .92, .88), .32)
R, H = 3.3, 12.2
al, g = bl.mat("alu")
g.out(g.principled(color=(.80, .80, .81), metal=1, rough=g.noise(g.vec(g.obco.x * .2, g.obco.y * .2, g.obco.z * 9), 4, 3).map(.3, .7, .16, .30)), haze=False)
lb, g = bl.mat("label")
c = g.image(CACHE + "/label_can.png", g.uv)
g.out(g.principled(color=c, metal=.25, rough=.28, coat=.6, coat_rough=.08), haze=False)
top = [(2.62, 11.95), (2.66, 12.12), (2.72, 12.20), (2.80, 12.16), (2.80, 12.02), (2.70, 11.85), (2.72, 11.70), (2.95, 11.35), (3.20, 10.95), (3.29, 10.6)]
bot = [(3.29, 1.05), (3.22, .75), (3.0, .42), (2.65, .18), (2.45, .05), (2.35, .0), (2.2, .08), (1.8, .5), (0, .9)]
bl.lathe(sc, "top", ([(0, 11.72), (2.45, 11.74), (2.56, 11.70)] + top)[::-1], al, 200)
body = [(3.29, 1.05)] + [(3.3, z) for z in np.linspace(1.1, 10.55, 30)] + [(3.29, 10.6)]
bl.lathe(sc, "body", body, lb, 256)
bl.lathe(sc, "bottom", bot[::-1], al, 200)
tab = bl.box(sc, "tab", (1.5, 2.3, .10), al, .04, loc=(0, -.35, 11.90))
# drops: caps of glass that sit on the skin; large ones hang lower than round
wt, g = bl.mat("water")
n = g.n("ShaderNodeBsdfGlass")
n.inputs["Roughness"].default_value, n.inputs["IOR"].default_value = 0, 1.33
g.out(g.mixs(bl.S(g, n.outputs[0]), g.clear((1, 1, 1)), .12), haze=False)
import bmesh
ms = []
for k in range(5):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        v.co.z = z * (1.0 + .22 * k * .3) - .10 * k * .3 * (1 - x * x)
        v.co.x = x * (1 + .10 * np.sin(k * 3 + z * 2))
        v.co.y = y * .42
    me = bpy.data.meshes.new(f"drop{k}")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(wt)
    ms.append(me)
P = []
for i in range(4200):
    s = float(np.exp(r.normal(np.log(.062), .58)))
    s = min(s, .25)
    a, z = r.uniform(-np.pi * .75, np.pi * .75) - np.pi / 2, r.uniform(.9, 10.9)
    q = np.array([a * R, z])
    if any(abs(q[0] - p[0]) < (s + p[2]) * .95 and abs(q[1] - p[1]) < (s + p[2]) * .95 for p in P[-700:] if p[2] > .03):
        continue
    P.append((q[0], q[1], s))
    rad = np.interp(z, [.42, 1.05, 10.6, 11.35], [3.0, 3.3, 3.3, 2.95])
    o = bpy.data.objects.new("d", ms[r.integers(5)])
    o.location = (rad * np.cos(a), rad * np.sin(a), z)
    o.scale = (s, s, s * r.uniform(1, 1.15))
    o.rotation_euler = (0, 0, a + np.pi / 2)
    o.visible_shadow = False                                                  # else every drop throws a black shadow: light does not come through glass by itself
    sc.collection.objects.link(o)
print("drops", len(P))
bl.card_(sc, (-9, -7, 7), (0, 0, 6), 3.4, 16, (1, .97, .94), 11)
bl.card_(sc, (11, -3, 6), (0, 0, 6), 2.0, 16, (1, .93, .88), 12)
bl.area(sc, (-6, -14, 15), (0, 0, 6), 8, 8, 4300, (1, .97, .94))
bl.area(sc, (3, 9, 12), (0, 0, 8), 6, 6, 5200, (1, .95, .9))
bl.cam(sc, (0, -42, 10.0), (0, 0, 6.05), 122, f=16)
bl.shoot(sc, "can", (1100, 1500), 200)
