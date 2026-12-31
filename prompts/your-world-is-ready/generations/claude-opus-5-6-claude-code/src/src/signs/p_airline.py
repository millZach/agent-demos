"""AEROVANE: wing over a sea of clouds, low sun. ./W -m 4 -t 5 src/signs/p_airline.py [fast]   Units: metres / 10 near, the clouds are a height field with soft edges.
Two pictures: airline_sky (sky and clouds, wider, to slide slowly) and airline_wing (wing with alpha)."""
import bpy
import numpy as np

from signs import bl
from signs.fx import blur, fbm, ss

r = np.random.default_rng(9)
sc = bl.start((0, 0, 0), 1)
nt = sc.world.node_tree
g = bl.G(nt)
v = bl.S(g, g.n("ShaderNodeTexCoord").outputs["Generated"])
h = v.z
sky = g.ramp(h.map(-.05, .55), [(0, (.95, .62, .36)), (.10, (.92, .70, .50)), (.22, (.55, .66, .80)), (.45, (.16, .36, .72)), (1, (.030, .115, .40))])
sun = np.array([-.62, .77, .115])
sun /= np.linalg.norm(sun)
d = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
g.put(d.inputs[0], v)
d.inputs[1].default_value = sun
c = bl.S(g, d.outputs["Value"])
glow = (c.max(0.0) ** 60) * 1.0 + (c.max(0.0) ** 9) * .35
o = g.n("ShaderNodeOutputWorld")
bg = g.n("ShaderNodeBackground")
g.put(bg.inputs[0], sky + g.vec(1.0, .62, .32) * g.vec(glow, glow, glow))
bg.inputs[1].default_value = 1.0
g.links.new(bg.outputs[0], o.inputs["Surface"])
l = bpy.data.lights.new("sun", "SUN")
l.energy, l.angle, l.color = 5.5, .012, (1, .80, .58)
lo = bpy.data.objects.new("sun", l)
from mathutils import Vector
lo.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(lo)
# clouds: volume in a flat box, billows from several noises, rounder on top
m, g = bl.mat("cloud")
p = g.pos
w = g.noise(p, .010, 3, .5)
top = w.map(.30, .72, -34, 14) + (1.0 - g.voronoi(g.vec(p.x, p.y, p.z * .7), .026, smooth=None)) * 15.0 + g.noise(p, .11, 6, .62).map(.3, .7, -7, 7)
dens = (top - p.z).map(0, 5.0)
g.out(None, haze=False, volume=None)
vo = g.n("ShaderNodeVolumePrincipled")
vo.inputs["Color"].default_value = (1, 1, 1, 1)
g.put(vo.inputs["Density"], dens * .22)
vo.inputs["Anisotropy"].default_value = .35
vo.inputs["Emission Color"].default_value = (.55, .66, .90, 1)
g.put(vo.inputs["Emission Strength"], dens * .012)
out = [n for n in g.nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
g.links.new(vo.outputs[0], out.inputs["Volume"])
cl = bl.box(sc, "clouds", (2600, 1900, 90), m, 0, loc=(-200, 980, -26))
deck, g = bl.mat("deck")
g.out(g.principled(color=(.80, .83, .90), rough=1), haze=False)
dk = bl.box(sc, "deck", (30000, 30000, 1), deck, 0, loc=(0, 14000, -66))
sc.cycles.volume_bounces, sc.cycles.volume_step_rate = 3, 1.0
sc.cycles.volume_max_steps = 256
cam = bl.cam(sc, (0, 0, 46), (-26, 100, 36), 30)
cam.data.clip_end = 60000
if "wing" not in bl.ARGS:
    bl.shoot(sc, "airline_sky", (1500, 1000), 90, False, .03)
# wing: swept back, seen from a window behind it, with a winglet that carries the mark
cl.hide_render = dk.hide_render = True
wh, g = bl.mat("paint")
x = g.obco.x
seam = 1.0 - ((x / 1.15).frac() - .5).abs().map(.488, .5, 0, 1) * .45
g.out(g.principled(color=g.vec(.74, .76, .79) * g.vec(seam, seam, seam), rough=g.noise(g.obco, 1.2, 4).map(.3, .7, .22, .38), coat=.3, coat_rough=.1), haze=False)
bl_, g = bl.mat("mark")
g.out(g.principled(color=(.012, .055, .24), rough=.2, coat=.5), haze=False)
nu, nv = 500, 160
u, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")
span = u * 24.0
chord = np.interp(u, [0, .3, .9, 1.0], [6.4, 4.2, 2.0, 1.7])
sweep = span * .50
bend = 1.9 * u ** 2.2
wl = np.clip((u - .93) / .07, 0, 1)                                              # the last piece turns up
up_ = np.where(u > .93, 2.6 * wl ** 1.2, 0)
span2 = np.where(u > .93, .93 * 24 + .95 * np.sin(np.minimum(wl, 1) * np.pi / 2), span)
sweep = sweep + 1.7 * wl ** 1.1
chord = chord * (1 - .45 * wl)
cx = .5 - .5 * np.cos(t)
th = .60 * (.2969 * np.sqrt(cx) - .126 * cx - .3516 * cx ** 2 + .2843 * cx ** 3 - .1036 * cx ** 4)
sg = np.where(t < np.pi, 1, -1)
tz = sg * th * (1.0 if True else 0) * np.where(sg < 0, .55, 1.0)
roll = np.clip((u - .90) / .06, 0, 1) * np.radians(74)
X = span2 - tz * chord * np.sin(roll)
Y = -sweep + (.5 - cx) * chord                                                  # leading edge forward (+y)
Z = bend + up_ + tz * chord * np.cos(roll)
wing = bl.mesh(sc, "wing", np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid(nu, nv, wrap_v=True), wh)
wing.data.materials.append(bl_)
f = np.zeros(len(wing.data.polygons), np.int32)
k = np.arange(len(f)) // nv
f[k > nu * .957] = 1
wing.data.polygons.foreach_set("material_index", f)
for k, q in enumerate((.22, .42, .62)):                                         # flap track housings
    i = int(q * nu)
    c0 = (span2[i, 0], -sweep[i, 0] - chord[i, 0] * .36, bend[i, 0] - .30)
    P = [(c0[0], c0[1] + 1.6 * (1 - 2 * s), c0[2] + .12 * s) for s in np.linspace(0, 1, 30)]
    bl.tube(sc, "flap", P, .20 * np.sin(np.pi * np.linspace(.04, .98, 30)) ** .6, wh, 24)
# on the picture the wing comes in from the lower right and points to the left, away from us
wing.rotation_euler = (0, 0, 0)
for o in sc.objects:
    if o.name.split(".")[0] in ("wing", "flap"):
        o.scale, o.rotation_euler = (-1, 1, 1), (0, 0, np.radians(-74))             # forward is to the right in the picture, the tip points away to the left
        o.location = (6.0, 5.0, 41.1)
bl.shoot(sc, "airline_wing", (2560, 1707), 128)
