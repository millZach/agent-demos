"""FLAME: heavy bottle, candle behind it, the moth of our own film sits on it, seen from behind with half open wings.
    ./W -m 7 -t 5 src/signs/p_flame.py [fast] [nomoth]
Two pictures with the same camera: flame (everything) and flame_glow (only what the candle lights), so that lib.py can let the candle breathe.
Units: those of the moth's room (the moth is 1.3 high)."""
import sys

import bpy
import numpy as np

from signs import bl
from signs.fx import fbm

r = np.random.default_rng(3)
sc = bl.start((0, 0, 0))
STILL = not bl.FAST
if "nomoth" not in bl.ARGS:
    from signs import moth_animal as animal                                  # copy of src/moth/animal.py as of 12-29 20:45
    animal.pose = lambda t: dict(st=1.0, op=.50, lid=0.0, t=t)
    B = animal.build(sc, 14.2, "still" if STILL else "draft")
    for o in list(sc.objects):
        if o.name.startswith("leg"):
            bpy.data.objects.remove(o)
# moth: thorax at about (0, -.7, 1.15), belly towards +y. The bottle stands right in front of its belly.
YB = -.04                                                                    # middle of the bottle
W, D, H, Z0 = 1.22, .52, 1.95, -.66                                          # half width, depth, height of the glass, its foot

# ------------------------------------------------------------ glass
gl, g = bl.mat("glass")
n = g.noise(g.obco, 2.2, 3)
sh = g.n("ShaderNodeBsdfGlass")
sh.inputs["Color"].default_value = (1, .985, .96, 1)
sh.inputs["Roughness"].default_value = 0.0
sh.inputs["IOR"].default_value = 1.5
g.put(sh.inputs["Normal"], g.bump(n, .012, .6))
g.out(bl.S(g, sh.outputs[0]), haze=False)
ju, g = bl.mat("juice")
s2 = g.n("ShaderNodeBsdfGlass")
s2.inputs["Color"].default_value = (1, 1, 1, 1)
s2.inputs["IOR"].default_value = 1.36
ab = g.n("ShaderNodeVolumeAbsorption")
ab.inputs["Color"].default_value = (1.0, .56, .12, 1)
ab.inputs["Density"].default_value = .85
g.out(bl.S(g, s2.outputs[0]), haze=False, volume=bl.S(g, ab.outputs[0]))
gold, g = bl.mat("gold")
g.out(g.principled(color=(.83, .52, .22), rough=g.noise(g.vec(g.obco.x * 2, g.obco.y * 2, g.obco.z * 60), 6, 3).map(.3, .7, .16, .34), metal=1.0), haze=False)
black, g = bl.mat("black")
g.out(g.principled(color=(.012, .010, .009), rough=.08, spec=.6, coat=.5), haze=False)


def slab(name, hw, hd, z0, z1, rad, m, bev=.05, inside=False, curve=.10):
    """rounded, slightly pillow-shaped block"""
    a = np.linspace(0, 2 * np.pi, 260, endpoint=False)
    e = 5.0
    c, s = np.cos(a), np.sin(a)
    px = np.sign(c) * np.abs(c) ** (2 / e)
    py = np.sign(s) * np.abs(s) ** (2 / e)
    py = py * (1 + curve * (1 - px ** 2))
    zs, ks = [], []
    for q in np.linspace(0, np.pi / 2, 10):
        zs.append(z0 + bev * (1 - np.sin(q)))
        ks.append(bev * (1 - np.cos(q)))
    zs, ks = zs[::-1], ks[::-1]
    zs = [z0 + bev * (1 - np.cos(q)) for q in np.linspace(0, np.pi / 2, 10)] + list(np.linspace(z0 + bev, z1 - bev, 14)[1:-1]) + [z1 - bev * (1 - np.sin(q)) for q in np.linspace(0, np.pi / 2, 10)]
    ks = [bev * (1 - np.sin(q)) for q in np.linspace(0, np.pi / 2, 10)] + [0] * 12 + [bev * (1 - np.cos(q)) for q in np.linspace(0, np.pi / 2, 10)]
    V = [np.stack([px * (hw - k), YB + py * (hd - k), np.full(len(a), z)], 1) for z, k in zip(zs, ks)]
    n = len(a)
    V = np.concatenate(V + [np.array([[0, YB, zs[0]], [0, YB, zs[-1]]])])
    F = bl.grid(len(zs), n, wrap_v=True)[:, ::-1]
    F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    k = np.arange(n)
    b0, b1, L = len(V) - 2, len(V) - 1, (len(zs) - 1) * n
    F = np.concatenate([F, np.stack([np.full(n, b0), (k + 1) % n, k], 1), np.stack([np.full(n, b1), L + k, L + (k + 1) % n], 1)])
    if inside:
        F = F[:, ::-1]
    return bl.mesh(sc, name, V, F, m)


slab("glass", W, D, Z0, Z0 + H, .1, gl, .085)
T = .17                                                                      # thick walls, very thick foot
slab("juice", W - T, D - T * .8, Z0 + .34, Z0 + H - .33, .1, ju, .10)
slab("air", W - T, D - T * .8, Z0 + H - .3295, Z0 + H - .14, .1, gl, .06, inside=True)
bl.lathe(sc, "neck", [(.0, Z0 + H - .02), (.30, Z0 + H - .02), (.30, Z0 + H + .0), (.315, Z0 + H + .012), (.315, Z0 + H + .10), (.30, Z0 + H + .115), (.24, Z0 + H + .115), (.24, Z0 + H + .16)], gold, 128).location = (0, YB, 0)
cap = slab("cap", .40, .33, Z0 + H + .16, Z0 + H + .74, .1, black, .035)
slab("ring", .412, .342, Z0 + H + .165, Z0 + H + .20, .1, gold, .012)
# ------------------------------------------------------------ table of black lacquer, slightly dusty; dark wall far behind
tb, g = bl.mat("table")
d = g.noise(g.pos, 3, 5, .6)
g.out(g.principled(color=(.010, .007, .005), rough=d.map(.3, .75, .05, .20), spec=.6, normal=g.bump(g.noise(g.pos, 1.2, 2), .01)), haze=False)
t_ = bl.box(sc, "table", (40, 24, .1), tb, .01, loc=(0, -3.5, Z0 - .0505))
wl, g = bl.mat("wall")
g.out(g.principled(color=(.10, .055, .03), rough=.9, normal=g.bump(g.noise(g.pos, 2.0, 6), .05)), haze=False)
bl.box(sc, "wall", (40, .1, 24), wl, 0, loc=(0, 7.5, 6))

# ------------------------------------------------------------ candle: stands behind the bottle on the left, flame over its shoulder
CX, CY, CZ = -1.02, 1.05, Z0
wax, g = bl.mat("wax")
z = g.pos.z
sh = g.principled(color=(.92, .74, .48), rough=.36, sss=1.0, spec=.4)
sh.k.node.inputs["Subsurface Radius"].default_value = (1.0, .42, .14)
sh.k.node.inputs["Subsurface Scale"].default_value = .22
g.out(sh, haze=False)
prof = [(0, 0), (.27, 0), (.285, .02)] + [(.285 + .006 * np.sin(q * 9), q) for q in np.linspace(.05, 2.02, 40)] + [(.275, 2.07), (.245, 2.08), (.20, 2.03), (.10, 1.99), (0, 1.985)]
a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
P = np.array(prof)
rr = P[:, None, 0] * (1 + .02 * np.sin(2 * a + 1) + .012 * np.sin(5 * a))
V = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(P[:, None, 1], 160, 1) + (P[:, None, 1] > 1.9) * .05 * np.sin(a * 1 + 2)], -1)
for k in range(9):                                                           # runs of wax
    c, z1 = r.uniform(0, 6.28), r.uniform(.6, 1.7)
    da = (a - c + np.pi) % (2 * np.pi) - np.pi
    ww = r.uniform(.07, .14)
    zz = V[..., 2]
    b = np.exp(-(da / ww) ** 2)[None] * ((zz > z1) * 1.0 + np.exp(-((zz - z1) / .06) ** 2) * (zz <= z1)) * (.022 + .025 * np.exp(-((zz - z1) / .07) ** 2)) * (P[:, None, 0] > .27)
    V[..., 0] += b * np.cos(a)
    V[..., 1] += b * np.sin(a)
bl.mesh(sc, "candle", V.reshape(-1, 3) + (CX, CY, CZ), bl.grid(len(P), 160, wrap_v=True)[:, ::-1], wax)
wk, g = bl.mat("wick")
g.out(g.principled(color=(.01, .008, .007), rough=.9, emit=(1, .25, .03), power=g.pos.z.map(CZ + 2.16, CZ + 2.22, 0, 6.0)), haze=False)
bl.tube(sc, "wick", [(CX, CY, CZ + 1.95), (CX, CY, CZ + 2.08), (CX + .008, CY, CZ + 2.15), (CX + .035, CY, CZ + 2.21)], [.014, .013, .012, .007], wk, 10)
fl, g = bl.mat("fire", True)
FZ0, FH = CZ + 2.10, .74
h = g.pos.z.map(FZ0, FZ0 + FH)
f = 1.0 - bl.S(g, g.n("ShaderNodeLayerWeight", ).outputs["Facing"])                 # 1 in the middle, 0 at the rim
core = g.ramp(h, [(0, (.02, .05, .35)), (.10, (.10, .10, .22)), (.24, (1.0, .42, .10)), (.45, (1.0, .66, .28)), (.8, (1.0, .56, .17)), (1.0, (1.0, .36, .06))])
k = g.ramp(h, [(0, .05), (.12, .10), (.25, .45), (.45, 1.0), (.85, .8), (1, .25)])
em = g.emit(core, k * (f.max(0.0) ** .7) * 34.0)
g.out(g.adds(em, g.clear((1, 1, 1))), haze=False)
q = np.linspace(0, 1, 60)
rad = .118 * (np.sin(np.pi * np.clip(q, 0, 1) ** .62) ** .85) * (1 - .25 * q) + .002
x = .03 * np.sin(q * 2.6) * q
F_ = bl.tube(sc, "flame", np.stack([CX + x, np.full(60, CY), FZ0 + FH * q], 1), rad, fl, 40)
F_.visible_shadow = False
F_.visible_diffuse = False
lp = bpy.data.lights.new("fire", "POINT")
lp.energy, lp.color, lp.shadow_soft_size = 420, (1, .52, .19), .09
lo = bpy.data.objects.new("fire", lp)
lo.location = (CX + .02, CY - .02, FZ0 + .33)
lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
sc.collection.objects.link(lo)

# ------------------------------------------------------------ studio light
AT = (0, -.45, .92)
strip1 = bl.card_(sc, (-3.4, -1.0, 1.4), (0, YB, .6), .7, 4.2, (1, .74, .46), 4.0)     # long strips the glass mirrors, warm
strip2 = bl.card_(sc, (3.6, -.4, 1.2), (0, YB, .6), .40, 4.4, (1, .66, .36), 2.4)
key = bl.area(sc, (-4.2, -1.7, 4.4), (0, -.7, 1.0), 1.0, 1.0, 190, (1, .74, .50), 60)
rim = bl.area(sc, (2.6, 1.9, 3.6), (0, -.6, 1.2), .8, 1.6, 170, (1, .70, .40), 90)
back = bl.area(sc, (0, 5.2, -.4), (.0, 7.5, .5), 1.6, 1.0, 230, (1, .47, .15), 160)      # glow on the wall
under = bl.area(sc, (0, YB + .9, Z0 + .25), (0, YB, .5), 1.6, .5, 5, (1, .55, .18))          # light inside the bottle, from behind
sc.cycles.caustics_refractive = True
sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.transparent_max_bounces = 24, 24, 48
bl.cam(sc, (0, -11.5, 1.35), (0, -.4, .62), 84, f=2.8, focus=10.72, sy=.0)
size = (1700, 2186)
bl.shoot(sc, "flame", size, 420 if STILL else 160, False, .012)
if "glow" in bl.ARGS:
    for o in (strip1, strip2, key, rim):
        o.hide_render = True
    bl.shoot(sc, "flame_glow", (size[0] // 2, size[1] // 2), 300, False, .012)
