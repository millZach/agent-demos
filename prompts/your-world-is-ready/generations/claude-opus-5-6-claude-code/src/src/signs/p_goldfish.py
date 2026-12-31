"""GOLDFISH: a goldfish in a round bowl looks at us. ./W -m 3 -t 4 src/signs/p_goldfish.py [fast]   Units: centimetres. Fish: nose at x = 0, tail towards -x, left +y, up +z."""
import bpy
import numpy as np
from mathutils import Matrix

from signs import ads, bl
from signs.fx import fbm

r = np.random.default_rng(8)
sc = bl.start((.80, .95, 1.0), .42)
ads.cyc(sc, ads.lin("#23a7ac"), 46, 30)
# ---------------------------------------------------------------- the bowl. Wet part: one lens of water (the thin glass bends nothing by itself); dry part: glass with thickness and a round lip
R, LEVEL, ZC = 9.0, 4.3, 8.35


def clear_glass(name, ior, tint):
    m, g = bl.mat(name)
    n = g.n("ShaderNodeBsdfGlass")
    n.inputs["Roughness"].default_value, n.inputs["IOR"].default_value = 0, ior
    n.inputs["Color"].default_value = (*tint, 1)
    g.out(g.mixs(bl.S(g, n.outputs[0]), g.clear((.90, .95, .95)), bl.S(g, g.path.outputs["Is Shadow Ray"])), haze=False)      # light goes straight through, else the fish sits in a black shadow
    return m


wa, gl = clear_glass("water", 1.333, (.985, 1, .998)), clear_glass("glass", 1.46, (.97, .995, .99))
q = np.linspace(np.arcsin(-.93), np.arcsin(LEVEL / R), 90)
W = [(0, ZC - R * .93)] + [(R * np.cos(a), ZC + R * np.sin(a)) for a in q]
rl = R * np.cos(q[-1])
W += [(rl - .05, ZC + LEVEL + .05), (rl - .22, ZC + LEVEL - .06), (rl - .5, ZC + LEVEL - .10), (rl * .5, ZC + LEVEL - .10), (0, ZC + LEVEL - .10)]
bl.lathe(sc, "water", W, wa, 256)
q = np.linspace(np.arcsin((LEVEL - .02) / R), 1.02, 50)
o = [(R * np.cos(a), ZC + R * np.sin(a)) for a in q]
x1, z1 = o[-1]
lip = [(x1 + .10, z1 + .30), (x1 + .38, z1 + .62), (x1 + .62, z1 + .80), (x1 + .68, z1 + .95), (x1 + .55, z1 + 1.05), (x1 + .32, z1 + .98), (x1 - .02, z1 + .70), (x1 - .20, z1 + .36)]
i = [((R - .26) * np.cos(a), ZC + (R - .26) * np.sin(a)) for a in q][::-1]
G_ = np.array(o + [tuple(p) for p in ads.curve(o[-1:] + lip + i[:1], 60)[1:-1]] + i + o[:1])
bl.lathe(sc, "glass", G_, gl, 256)
ft, g = bl.mat("foot")
g.out(g.mixs(g.clear((1, 1, 1)), g.principled(color=(.004, .03, .034), rough=.9), .55), haze=False)
bl.lathe(sc, "foot", [(0, .012), (3.35, .012)], ft, 128)                          # the dark ring of touch under it
# ---------------------------------------------------------------- the fish
LB = 5.6
S = [0, .035, .10, .20, .34, .50, .66, .82, .93, 1.0]
HH = [.24, .44, .78, 1.13, 1.42, 1.44, 1.15, .72, .50, .46]
WW = [.26, .46, .76, 1.00, 1.14, 1.05, .76, .40, .24, .18]
CZ = [-.16, -.14, -.05, .05, .12, .10, .05, .02, .03, .05]
nu, nv = 260, 160
s = np.linspace(0, 1, nu) ** 1.15
hh, ww, cz = ads.soft(s, S, HH), ads.soft(s, S, WW), ads.soft(s, S, CZ)
# mouth: rings that come out of the dark, over the lip, into the head
mx = np.array([.42, .20, .05, -.03, -.07, -.05, .00])                           # behind the nose, cm
mh = np.array([.05, .10, .14, .19, .24, .285, .27])
mw = np.array([.06, .11, .15, .20, .26, .305, .285])
X = np.concatenate([-mx, -s[1:] * LB - .02])
hh, ww = np.concatenate([mh, hh[1:]]), np.concatenate([mw, ww[1:]])
cz = np.concatenate([np.full(7, -.17), cz[1:]])
sa = np.concatenate([np.zeros(7), s[1:]])
a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
c, d = np.cos(a), np.sin(a)
up = np.where(d > 0, 1.0, .96)
Y = ww[:, None] * np.sign(c) * np.abs(c) ** .92
Z = cz[:, None] + hh[:, None] * d * up
nz = fbm(len(X), nv, 60, 3, .5, 3) - .5
# gill cover: a step behind the cheek
gx = .285 + .035 * np.cos((d + .15) * 1.9) - .02
st = 1 / (1 + np.exp(-(sa[:, None] - gx[None]) / .004))
face = np.clip(1 - np.abs(d + .10) / .72, 0, 1)
sw = 1 - .035 * st * np.minimum(1, face * 3) + .02 * np.exp(-((sa[:, None] - gx + .05) / .04) ** 2) * face + nz * .02
Y, Z = Y * sw, cz[:, None] + (Z - cz[:, None]) * sw
groove = np.exp(-((sa[:, None] - gx - .004) / .006) ** 2) * np.minimum(1, face * 3)
V = np.stack([np.repeat(X[:, None], nv, 1), Y, Z], -1)
fm, g = bl.mat("fish")
u, v, bz, gr, dk = g.attr("su", "Fac"), g.attr("sv", "Fac"), g.attr("bz", "Fac"), g.attr("groove", "Fac"), g.attr("mouth", "Fac")
sv = g.vec(u * 26.0, v * 21.0 + .5 * ((u * 26.0).floor().mod(2.0)), 0.0)
fx, fy = sv.x.frac() - .5, sv.y.frac() - .5
sc_ = (((fx + .22) * (fx + .22) + fy * fy) ** .5)                               # every scale is a small round shield over the next
on = u.ss(.27, .33) * (1.0 - u.ss(.94, 1.0))
shield = sc_.map(.10, .72, 1, 0)
rn = g.white(g.vec(sv.x.floor(), sv.y.floor(), 3.0))
top = bz.ss(-.75, .55)
c = g.mix((1.0, .56, .20), (1.0, .215, .018), top)
c = g.mix(c, (.72, .085, .008), bz.ss(.70, 1.0) * .75)
c = g.mix(c, (1.0, .72, .42), (1.0 - bz.map(-1, -.45, 0, 1)) * .8)
c = g.mix(c, c * g.vec(.52, .40, .34), sc_.ss(.46, .72) * on * .75)
c = g.mix(c, (1.0, .66, .26), on * rn.ss(.55, 1.0) * .40 * shield)
c = g.mix(c, (.36, .05, .01), gr * .65)
c = g.mix(c, (.08, .012, .008), dk)
g.out(g.principled(color=c, rough=.24, spec=.6, coat=.6, coat_rough=.08, sss=.12, normal=g.bump(shield * on + g.noise(g.obco, 7, 4) * .25, .035, .6)), haze=False)
at = lambda q: np.broadcast_to(q, (len(X), nv)).ravel()
parts = [bl.mesh(sc, "fish", V.reshape(-1, 3), bl.grid(len(X), nv, wrap_v=True), fm, True,
                 attrs=dict(su=at(sa[:, None]), sv=at((a / 2 / np.pi)[None]), bz=at(d[None]), groove=groove.ravel(), mouth=at(np.interp(np.arange(len(X)), [0, 2, 3.4], [1, 1, 0])[:, None])))]
# fins: thin skins with rays
fi, g = bl.mat("fin")
k, t = g.attr("ray", "Fac"), g.attr("out", "Fac")
ray = (k * 150.0).sin().map(-1, 1, 0, 1)
c = g.mix((1.0, .30, .045), (1.0, .60, .26), t * .75 + ray * .15)
n = g.bump(ray, .03, .5)
sh = g.mixs(g.principled(color=c, rough=.35, coat=.3, normal=n), g.translucent(c), .55)
g.out(g.mixs(sh, g.clear((1.0, .80, .60)), t.ss(.15, 1.0) * .50 + ray * .10), haze=False)


def fin(root, tip, wave=.25, waves=3.0, nk=140, nt=50, ax=(0, 1, 0), sweep=(0, 0, 0), seed=0):
    A, B = ads.curve(root, nk), ads.curve(tip, nk)
    t = np.linspace(0, 1, nt)
    k = np.linspace(0, 1, nk)
    P = A[:, None] * (1 - t)[None, :, None] + B[:, None] * t[None, :, None]
    P = P + np.asarray(sweep)[None, None] * (t * (1 - t) * 4)[None, :, None]
    w = wave * np.sin(k * waves * 2 * np.pi + seed)[:, None] * (t ** 1.4)[None] + .35 * wave * np.sin(k * waves * 4.3 + 2 * seed)[:, None] * t[None] ** 2
    P = P + w[..., None] * np.asarray(ax, float)[None, None]
    # edge between the rays a little torn in
    o = bl.mesh(sc, "fin", P.reshape(-1, 3), bl.grid(nk, nt), fi, True, attrs=dict(ray=np.repeat(k, nt), out=np.tile(t, nk)))
    parts.append(o)


e = -LB - .02
fin([(e + .1, 0, -.38), (e, 0, .05), (e + .1, 0, .48)], [(e - 2.7, .5, -3.3), (e - 3.6, .9, -1.9), (e - 2.5, .3, -.1), (e - 3.7, -.5, 1.9), (e - 3.0, -.2, 3.7)], .42, 2.4, seed=1, sweep=(-.3, .3, 0))
fin([(-1.7, 0, 1.44), (-2.7, 0, 1.50), (-3.7, 0, 1.18), (-4.6, 0, .72)], [(-2.3, .1, 3.35), (-3.6, .2, 3.15), (-4.7, 0, 2.35), (-5.5, -.1, 1.35)], .16, 2.2, seed=2)
for y in (-1, 1):
    fin([(-1.85, .98 * y, -.42), (-2.05, 1.0 * y, -.70), (-2.10, .92 * y, -.98)], [(-2.35, 2.75 * y, -.20), (-3.05, 2.75 * y, -1.10), (-2.95, 2.0 * y, -1.95)], .14, 1.6, ax=(.3, 0, 1), seed=3 + y, nk=80)
    fin([(-2.7, .45 * y, -1.20), (-3.1, .45 * y, -1.18), (-3.3, .40 * y, -1.10)], [(-3.0, 1.0 * y, -2.75), (-3.9, 1.0 * y, -2.75), (-4.2, .8 * y, -2.1)], .10, 1.4, ax=(0, 1, 0), seed=5 + y, nk=70)
fin([(-4.2, 0, -.80), (-4.7, 0, -.62), (-5.0, 0, -.50)], [(-4.7, .1, -2.0), (-5.5, .1, -1.75), (-5.7, 0, -1.1)], .08, 1.2, seed=7, nk=60)
# eyes: gold ring, black pupil, both turned to us
ey, g = bl.mat("eye")
o = g.obco
ang = (o.x / ((o.x * o.x + o.y * o.y + o.z * o.z) ** .5))._m("ARCCOSINE")        # 0 = where the eye looks
c = g.ramp(ang.map(0, 1.6), [(0, (.004, .004, .005)), (.385, (.004, .004, .005)), (.41, (.95, .62, .16)), (.52, (.90, .42, .06)), (.60, (.30, .06, .01)), (.70, (.85, .20, .03)), (1, (.9, .22, .03))])
g.out(g.principled(color=c, rough=.10, coat=1, coat_rough=.02, spec=.6), haze=False)
YAW, PITCH = 33, 4
place = Matrix.Translation((-2.1, -5.2, ZC - .55)) @ Matrix.Rotation(np.radians(-90 - YAW), 4, "Z") @ Matrix.Rotation(np.radians(-PITCH), 4, "Y") @ Matrix.Scale(1.27, 4)
import mathutils
for y in (-1, 1):
    me = bpy.data.meshes.new("eye")
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=64, v_segments=40, radius=.47)
    b.to_mesh(me)
    b.free()
    me.shade_smooth()
    me.materials.append(ey)
    ob = bpy.data.objects.new("eye", me)
    sc.collection.objects.link(ob)
    look = mathutils.Vector((.62, .78 * y, .10))                                 # sideways out, as fish have it ...
    tocam = place.to_3x3().normalized().inverted() @ mathutils.Vector((.06, -1, .10))
    look = (look.normalized() * .40 + tocam.normalized() * .80).normalized()      # ... but mostly at us
    ob.matrix_world = place @ Matrix.Translation((-.86, .66 * y, .27)) @ look.to_track_quat("X", "Z").to_matrix().to_4x4()
for p in parts:
    p.matrix_world = place
    p.visible_shadow = True
bl.card_(sc, (-24, -10, 14), (0, 0, 9), 7, 30, (1, 1, .98), 5)
bl.card_(sc, (26, 2, 12), (0, 0, 9), 3, 30, (.9, 1, 1), 5)
bl.area(sc, (-26, -26, 48), (0, 0, 8), 26, 26, 42000, (1, .97, .92))
for o in (bl.area(sc, (4, -44, 14), (0, -5, 8), 10, 10, 7500, (1, .98, .95)), bl.area(sc, (20, 30, 40), (0, 40, 14), 30, 30, 15000, (.9, 1, 1))):
    o.visible_glossy = o.visible_transmission = False                          # no white squares in the glass
# canvas 9 x 4.6, bowl on the right, 90 % of the height
VW = 40.0
bl.cam(sc, (0, -120, 15.5), (0, 0, 8.9), 36 * 120 / VW, sx=-.245)
bl.shoot(sc, "goldfish", (1800, 920), 220, False)
