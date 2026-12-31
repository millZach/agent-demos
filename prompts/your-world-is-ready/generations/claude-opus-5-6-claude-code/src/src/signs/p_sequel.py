"""THE SEQUEL: a door, behind it the same door, behind it the same door. ./W -m 3 -t 4 src/signs/p_sequel.py [fast]   Units: metres. Every room is the same room, 3.1 long; we look along +y."""
import bpy
import numpy as np
from mathutils import Matrix

from signs import ads, bl

r = np.random.default_rng(9)
sc = bl.start((0, 0, 0), 0)
DEPTH, WX, HZ, DW, DH, N = 3.1, 1.75, 2.95, .94, 2.12, 9
wa, g = bl.mat("wall")
p = g.pos
n = g.noise(p, 1.4, 6, .62)
pat = (p.x * 41.0).sin().abs() * .10                                              # faint stripes of the wallpaper
c = g.mix((.020, .098, .100), (.030, .135, .132), n.ss(.3, .7) * .7 + pat)
g.out(g.principled(color=c, rough=.62, spec=.35, normal=g.bump(n + g.noise(p, 60, 3) * .1, .004)), haze=False)
wo, g = bl.mat("paintwood")
p = g.pos
n = g.noise(g.vec(p.x * 6, p.y * 6, p.z * .7), 3, 5, .6)
g.out(g.principled(color=g.mix((.50, .56, .50), (.62, .67, .60), n), rough=.38, spec=.45, coat=.2, normal=g.bump(n, .0012)), haze=False)
fl, g = bl.mat("floor")
p = g.pos
bx = p.x / .145
row = bx.floor()
seg = p.y / 1.3 + g.white(g.vec(row, 0.0, 1.0)) * 7.0
rn = g.white(g.vec(row, seg.floor(), 2.0))
gr = g.noise(g.vec(p.x * 9 + rn * 30, p.y * .9, rn * 9), 2.2, 7, .65, .6)
gap = (((bx.frac() - .5).abs() > .483) + ((seg.frac() - .5).abs() > .4985)).min(1.0)
c = g.mix((.115, .052, .022), (.30, .155, .068), gr.ss(.25, .75) * .75 + rn * .3)
g.out(g.principled(color=g.mix(c, (.01, .006, .004), gap), rough=gr.map(.3, .7, .22, .38), spec=.5, coat=.35, coat_rough=.14, normal=g.bump(gr * .3 - gap, .003)), haze=False)
ce, g = bl.mat("ceiling")
g.out(g.principled(color=(.42, .44, .40), rough=.9), haze=False)
br, g = bl.mat("brass")
g.out(g.principled(color=(.85, .56, .22), metal=1, rough=g.noise(g.pos, 40, 4).map(.3, .7, .14, .28)), haze=False)
la, g = bl.mat("lamp", True)
g.out(g.emit((1.0, .80, .52), 9.0), haze=False)
bk, g = bl.mat("black")
g.out(g.principled(color=(.004, .004, .004), rough=.5), haze=False)
B = lambda x0, x1, y0, y1, z0, z1, m, b=.004: bl.box(sc, "b", (x1 - x0, y1 - y0, z1 - z0), m, b, 2, loc=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
T_ = .14


def leaf(y0, ang):
    """door leaf, turned about its left edge (hinge at x = -DW/2) into the room behind; four panels, knob, hinges"""
    o = []
    w, h, t = DW - .008, DH - .010, .042
    q = lambda x0, x1, z0, z1, d, m=wo, b=.003: o.append(bl.box(sc, "d", (x1 - x0, d, z1 - z0), m, b, 2, loc=((x0 + x1) / 2, t / 2, (z0 + z1) / 2)))
    s = .115
    q(0, s, 0, h, t)
    q(w - s, w, 0, h, t)
    q(w / 2 - s * .42, w / 2 + s * .42, .2, h - .1, t)
    for z0, z1 in ((0, .22), (.90, 1.06), (h - .13, h)):
        q(s, w - s, z0, z1, t - .001)
    for z0, z1 in ((.22, .90), (1.06, h - .13)):
        for x0, x1 in ((s, w / 2 - s * .42), (w / 2 + s * .42, w - s)):
            q(x0, x1, z0, z1, t * .30)
            q(x0 + .045, x1 - .045, z0 + .045, z1 - .045, t * .62, b=.010)
    kz = .98
    for sd in (-1, 1):
        k = bl.lathe(sc, "knob", [(0, .078), (.012, .0775), (.024, .070), (.0285, .058), (.025, .046), (.014, .036), (.011, .022), (.012, .012), (.028, .008), (.030, .003), (.030, 0)][::-1], br, 48)
        k.matrix_world = Matrix.Translation((w - .062, t / 2 + sd * t / 2, kz)) @ Matrix.Rotation(np.radians(-90 * sd), 4, "X")
        o.append(k)
    o.append(bl.box(sc, "plate", (.034, t + .004, .15), br, .002, 2, loc=(w - .062, t / 2, kz - .035)))
    for z in (.25, 1.05, h - .25):
        o.append(bl.tube(sc, "hinge", [(-.002, -.004, z - .05), (-.002, -.004, z + .05)], .009, br, 12))
    M = Matrix.Translation((-DW / 2 + .004, y0 + T_ - .006, .006)) @ Matrix.Rotation(np.radians(ang), 4, "Z")
    for x in o:
        x.matrix_world = M @ x.matrix_basis


for i in range(N):
    y = i * DEPTH
    if i:                                                                      # side walls and ceiling of the room before this wall
        pass
    B(-WX, -DW / 2 - .012, y, y + T_, 0, HZ, wa, 0)
    B(DW / 2 + .012, WX, y, y + T_, 0, HZ, wa, 0)
    B(-DW / 2 - .012, DW / 2 + .012, y, y + T_, DH + .012, HZ, wa, 0)
    for sd in (-1, 1):                                                          # frame of the door, both sides
        yf = (y - .022, y) if sd < 0 else (y + T_, y + T_ + .022)
        for a, b in ((-DW / 2 - .115, -DW / 2), (DW / 2, DW / 2 + .115)):
            B(a, b, *yf, 0, DH + .115, wo, .006)
            B(a + (.012 if a < 0 else .075), b - (.075 if a < 0 else .012), yf[0] - .010 * (sd < 0), yf[1] + .010 * (sd > 0), 0, DH + .09, wo, .004)
        B(-DW / 2 - .115, DW / 2 + .115, *yf, DH, DH + .115, wo, .006)
        B(-DW / 2 - .135, DW / 2 + .135, yf[0] - .014 * (sd < 0), yf[1] + .014 * (sd > 0), DH + .115, DH + .145, wo, .006)
        for a, b in ((-WX, -DW / 2 - .115), (DW / 2 + .115, WX)):                # skirting board
            B(a, b, yf[0] + .004, yf[1] - .004, 0, .16, wo, .005)
            B(a, b, yf[0] + .006, yf[1] - .006, .98, 1.03, wo, .005)             # dado rail
    B(-DW / 2 - .012, -DW / 2, y, y + T_, 0, DH + .012, wo, 0)                    # lining
    B(DW / 2, DW / 2 + .012, y, y + T_, 0, DH + .012, wo, 0)
    B(-DW / 2, DW / 2, y, y + T_, DH, DH + .012, wo, 0)
    if i < N - 1:
        leaf(y, 70 + (0, 1.5, -1, 1, 0, -1, 1, 0, 0)[i])
        c0, c1 = y + T_, y + DEPTH
    else:
        c0, c1 = y + T_, y + DEPTH
    for a, b in ((-WX - .1, -WX), (WX, WX + .1)):
        B(a, b, c0, c1, 0, HZ, wa, 0)
        s = 1 if a < 0 else -1
        xx = sorted((-WX if a < 0 else WX, (-WX if a < 0 else WX) + s * .018))
        B(*xx, c0, c1, 0, .16, wo, .005)
        B(*xx, c0, c1, .98, 1.03, wo, .005)
    B(-WX, WX, c0, c1, HZ, HZ + .1, ce, 0)
    # the lamp of the room: a glass ball under the ceiling, seen only as light
    l = bpy.data.lights.new("bulb", "POINT")
    l.energy, l.color, l.shadow_soft_size = 118, (1.0, .77, .50), .11
    o = bpy.data.objects.new("bulb", l)
    o.location = (0, y + DEPTH * .52, 2.52)
    sc.collection.objects.link(o)
B(-WX - 1, WX + 1, -8, N * DEPTH + 1, -.05, 0, fl, 0)
B(-WX, WX, N * DEPTH, N * DEPTH + .1, 0, HZ, wa, 0)
# front: the first door belongs to a room we stand in; a cool lamp behind us
for a, b in ((-WX - .1, -WX), (WX, WX + .1)):
    B(a, b, -8, 0, 0, HZ, wa, 0)
B(-WX, WX, -8, 0, HZ, HZ + .1, ce, 0)
bl.area(sc, (-1.0, -3.6, 2.6), (0, 0, 1.0), 1.0, 1.0, 70, (.66, .84, 1.0))
bl.area(sc, (0, -5.5, 1.6), (0, 0, 1.2), 2.6, 2.2, 75, (.74, .88, 1.0))
bl.cam(sc, (.02, -4.75, 1.42), (.02, 0, 1.42), 36 * 4.75 / 2.02, sy=-.205)
sc.cycles.max_bounces = 8
bl.shoot(sc, "sequel", (1350, 1800), 200, False)
