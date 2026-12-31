"""ELSEWHERE: a sandbank, an empty deck chair under a parasol, clear water. ./W -m 4 -t 5 src/signs/p_travel.py [fast]   Units: metres."""
import bpy
import numpy as np

from signs import bl
from signs.fx import blur, fbm, ss

r = np.random.default_rng(31)
F = bl.FAST
sc = bl.start((0, 0, 0), 1)
g = bl.G(sc.world.node_tree)
v = bl.S(g, g.n("ShaderNodeTexCoord").outputs["Generated"])
h = v.z
sky = g.ramp(h.map(0, .7), [(0, (.62, .80, .92)), (.08, (.46, .70, .90)), (.30, (.17, .44, .80)), (1, (.045, .20, .56))])
p = g.vec(v.x / (h + .10), v.y / (h + .10), 0.0)
cl = g.noise(p, .55, 8, .58).ss(.52, .78) * h.ss(.015, .10)
cm = g.noise(g.vec(v.x * 3.0, v.y * 3.0, h * 16.0), 2.4, 7, .6).ss(.54, .68) * (1.0 - h.ss(.10, .16)) * h.ss(.004, .03)      # small heaps over the horizon
sky = g.mix(sky, (1.0, .99, .97), (cl * .45).max(cm * .85))
o, bg = g.n("ShaderNodeOutputWorld"), g.n("ShaderNodeBackground")
g.put(bg.inputs[0], sky)
bg.inputs[1].default_value = .95
g.links.new(bg.outputs[0], o.inputs["Surface"])
l = bpy.data.lights.new("sun", "SUN")
l.energy, l.angle, l.color = 5.0, .010, (1, .93, .82)
lo = bpy.data.objects.new("sun", l)
from mathutils import Vector
lo.rotation_euler = Vector((-.55, -.35, .72)).to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(lo)
# ground: sandbank that runs out into the water
N = 700 if F else 1500
Y, X = np.meshgrid(np.linspace(-9, 60, N), np.linspace(-38, 38, N), indexing="ij")
sh = 7.5 + 2.4 * np.sin(X * .13 + .8) + 1.0 * np.sin(X * .33 + 2) + .25 * np.sin(X * .9)
d = sh - Y                                                                    # > 0 dry
Z = np.where(d > 0, .30 * (1 - np.exp(-np.maximum(d, 0) / 5)), -.055 * np.maximum(-d, 0) ** 1.12)
Z += (fbm(N, N, N * .09, 5, .5, 2) - .5) * .10 * ss(d, -.5, 3)
rip = np.sin((Y * 6 + 1.6 * np.sin(X * .8) + 5 * fbm(N, N, N * .06, 3, .5, 4)) * 1.6)
Z += rip * .010 * ss(d, 1.0, 3.5) + rip * .02 * ss(-d, .5, 3)
for i in range(46):                                                           # footprints that lead to the chair
    t = i / 45
    fx, fy = -6.5 + 7.4 * t + .16 * (-1) ** i, -5.5 + 7.0 * t ** .8
    a = np.exp(-(((X - fx) * .9 + (Y - fy) * .3) / .06) ** 2 - (((Y - fy) * .9 - (X - fx) * .3) / .14) ** 2)
    Z -= .035 * a
sd, g = bl.mat("sand")
q = g.pos
wet = g.attr("wet", "Fac")
n = g.noise(q, 60, 5, .7)
c = g.mix(g.mix((.70, .56, .38), (.80, .68, .50), n), (.36, .26, .16), wet)
g.out(g.principled(color=c, rough=g.mix(.95, .30, wet), normal=g.bump(n + g.noise(q, 300, 2) * .5, .006)), haze=False)
bl.mesh(sc, "sand", np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid(N, N)[:, ::-1], sd, attrs=dict(wet=(ss(d, 1.1 + .35 * np.sin(X * 1.1), .1)).ravel()))
# water: colour by depth, small waves, foam line
wt, g = bl.mat("water")
q = g.pos
dep = g.attr("dep", "Fac")
w1 = g.noise(g.vec(q.x * .7, q.y * 1.5, 0.0), .9, 5, .55) + g.noise(g.vec(q.x, q.y * 1.7, 3.0), 4.2, 3, .5) * .22
nor = g.bump(w1, .16, .8)
col = g.ramp(dep, [(0, (.55, .74, .62)), (.10, (.22, .62, .56)), (.28, (.060, .42, .46)), (.6, (.015, .20, .34)), (1, (.008, .085, .22))])
body = g.principled(color=col, rough=.06, normal=nor, ior=1.33, spec=.5)
al = dep.map(0, .05, 0.0, 1.0)
foam = g.attr("foam", "Fac") * g.noise(q, 3.2, 7, .72).ss(.42, .56)
s = g.mixs(g.mixs(g.clear((.86, .96, .93)), body, al.max(.12)), g.principled(color=(.93, .95, .95), rough=.8), foam)
g.out(s, haze=False)
M = 900
Yw, Xw = np.meshgrid(np.concatenate([np.linspace(2, 40, M), np.geomspace(41, 9000, 120)]), np.linspace(-1, 1, 500), indexing="ij")
Xw = Xw * (24 + Yw * .85)
dw = Yw - (7.5 + 2.4 * np.sin(Xw * .13 + .8) + 1.0 * np.sin(Xw * .33 + 2) + .25 * np.sin(Xw * .9))
swell = .035 * np.sin(Yw * 1.5 - .25 * np.sin(Xw * .4)) * ss(dw, .3, 4) * (Yw < 200)
fo = np.exp(-((dw + .25) / .20) ** 2) + .75 * np.exp(-((dw - 1.7 - .4 * np.sin(Xw * .5)) / .22) ** 2) + .5 * np.exp(-((dw - 4.6 - .6 * np.sin(Xw * .3 + 2)) / .3) ** 2)
bl.mesh(sc, "sea", np.stack([Xw, Yw, swell - .004], -1).reshape(-1, 3), bl.grid(*Xw.shape)[:, ::-1], wt, attrs=dict(dep=np.clip(1 - np.exp(-np.maximum(dw, 0) / 16), 0, 1).ravel(), foam=fo.ravel()))
# parasol: eight fields, white and red, a little askew
CX, CY = 3.6, 2.9
wd, g = bl.mat("wood")
g.out(g.principled(color=(.42, .25, .12), rough=.5, normal=g.bump(g.noise(g.vec(g.obco.x * 9, g.obco.y * 9, g.obco.z), 9, 4), .003)), haze=False)
cv, g = bl.mat("canvas")
a_ = g.attr("fld", "Fac")
c = g.mix((.86, .84, .78), (.66, .045, .025), a_)
g.out(g.mixs(g.principled(color=c, rough=.85, normal=g.bump(g.noise(g.obco, 40, 2), .003)), g.translucent(c), .40), haze=False)
pole = bl.tube(sc, "pole", [(CX, CY, -.2), (CX - .16, CY + .05, 2.45)], .026, wd, 20)
nr, na = 60, 320
R_, A = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing="ij")
seg = (A / (2 * np.pi) * 8) % 1
sag = np.sin(np.pi * seg)
rad = 1.55 * R_ * (1 - .055 * sag * R_)
z = 2.52 - .50 * R_ ** 1.7 - .05 * sag * np.sin(np.pi * R_) - .12 * ss(R_, .955, 1.0) + .02 * np.sin(A * 24) * ss(R_, .96, 1)
V = np.stack([rad * np.cos(A), rad * np.sin(A), z], -1).reshape(-1, 3)
V[:, 0] += -.062 * V[:, 2] * 1.0 + .0
co, si = np.cos(.16), np.sin(.16)
V = np.stack([V[:, 0] * co + (V[:, 2] - 2.4) * si, V[:, 1], -V[:, 0] * si + (V[:, 2] - 2.4) * co + 2.4], 1)
fo_ = bl.grid(nr, na, wrap_v=True)
bl.mesh(sc, "canopy", V + (CX, CY, .05), fo_, cv, attrs=dict(fld=(np.floor(A / (2 * np.pi) * 8) % 2).ravel()))
# deck chair: two crossed frames of wood and a hanging cloth with stripes
def bar(a, b, w=.045, h=.028):
    bl.tube(sc, "bar", np.linspace(a, b, 12), w * .55, wd, 12)


HX, HY = 2.25, 2.1
def T_(p):
    a = np.radians(28)
    x, y, z = p
    return (HX + x * np.cos(a) - y * np.sin(a), HY + x * np.sin(a) + y * np.cos(a), z + .27)


for s in (-.30, .30):
    bar(T_((s, -.62, .02)), T_((s, .55, .98)))
    s2 = s * .88
    bar(T_((s2, .50, .02)), T_((s2, -.62, .42)))
    bar(T_((s2 * .97, .72, .02)), T_((s2 * .97, .18, .66)))
for a, b in (((-.31, .55, .98), (.31, .55, .98)), ((-.31, -.62, .42), (.31, -.62, .42)), ((-.28, .50, .03), (.28, .50, .03)), ((-.31, -.60, .03), (.31, -.60, .03))):
    bar(T_(a), T_(b))
cs, g = bl.mat("cloth")
st = (g.uv.x * 7.0).frac().ss(.47, .53)
c = g.mix((.86, .84, .78), (.05, .16, .34), st)
g.out(g.mixs(g.principled(color=c, rough=.9), g.translucent(c), .25), haze=False)
u, w = np.meshgrid(np.linspace(0, 1, 90), np.linspace(-1, 1, 40), indexing="ij")
y = .55 - 1.17 * u
z = .98 - .56 * u - .34 * np.sin(np.pi * u ** .80) ** 1.1 + .02 * w ** 2 * np.sin(np.pi * u)
P = np.array([T_((a, b, c)) for a, b, c in zip((w * .27).ravel(), y.ravel(), z.ravel())])
o = bl.mesh(sc, "cloth", P, bl.grid(90, 40), cs, uv=np.stack([(w.ravel() + 1) / 2, u.ravel()], 1))
so = o.modifiers.new("s", "SOLIDIFY")
so.thickness = .004
# a small sail far out, for the size of it all
wh, g = bl.mat("white")
g.out(g.mixs(g.principled(color=(.9, .9, .88), rough=.8), g.translucent((.9, .9, .88)), .4), haze=False)
bl.mesh(sc, "sail", [(-52, 330, 1), (-44, 330, 1.2), (-44.4, 330, 15), (-43.4, 330, 1.2), (-39, 330, 1.4)], [[0, 1, 2], [3, 4, 2]], wh, smooth=False)
bl.box(sc, "hull", (13, 2.6, 1.3), wh, .3, loc=(-45.5, 330, .5))
sc.cycles.caustics_refractive = False
bl.cam(sc, (0, -7.6, 1.62), (1.2, 10, 2.5), 38, f=11, focus=11)
bl.shoot(sc, "travel", (2560, 1536), 160, False)
