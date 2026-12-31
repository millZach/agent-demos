"""What stands around on the square: lamps, traffic lights, signs, hydrants, bins, barriers, cones, steam pipe, bollards, racks, bicycles,
chairs and tables, news boxes, bus shelter, wires. One mesh each, used several times."""
import math
import os

import bpy
import numpy as np

from city import base, mats
from city.base import plan, rng
from city.geo import Mesh, T, catenary, inst
from city.nodes import back, mat
from common import move

K = plan.KERB


def bend(x, y):
    return plan.bend("R" if x > 0 else "L", x, y) if y > -3 and abs(x) > 11.7 else (x, y, 0.0)


_lens = {}


def lens(col, on):
    if (col, on) in _lens:
        return _lens[col, on]
    m, g = mat("lens")
    d = g.voronoi(g.obco, 60, "F1").map(0, .6, 1.2, .6)
    if on:
        g.out(g.emit(g.rgb(col) * d, 5.0), haze=False)
    else:
        g.out(g.principled(color=tuple(c * .05 for c in col), rough=.15))
    _lens[col, on] = m
    return m


TURNS = .10, .90                        # the light of the near street: green, from the first second yellow, from the second one red; then people may walk


def turning(i):
    """lamp i (0 green, 1 yellow, 2 red) of the light that changes"""
    a, b = TURNS
    return lambda t: 1.0 if i == (0 if t < a else 1 if t <= b else 2) else 0.0


def lens_turning(col, i):
    m, g = mat("lens turning")
    d = g.voronoi(g.obco, 60, "F1").map(0, .6, 1.2, .6)
    k = g.second(turning(i))
    g.out(g.adds(g.principled(color=tuple(c * .05 for c in col), rough=.15), g.emit(g.rgb(col) * d, k * 5.0)), haze=False)
    return m


def lamp_walk(col, on):
    """white man or red hand on one black field: what is off is not there"""
    m, g = mat("walk turning")
    k = g.second(lambda t: 1.0 if (t > TURNS[1]) == on else 0.0)
    g.out(g.mixs(g.clear(), g.emit(g.rgb(col), 3.0), k), haze=False)
    return m


def signal_head(state, r):
    """three lamps with hoods, looking to -y.  state "B": the one that changes"""
    M = Mesh()
    b = mats.get("paint", (.42, .27, .03), .35, .15)
    dk = mats.get("flat", (.012, .012, .013), .5)
    M.box(-.17, .17, -.09, .12, 0, 1.05, b, ch=.03)
    for i, c in enumerate(((.10, 1, .55), (1, .55, .06), (1, .07, .03))):
        z = .19 + i * .335
        M2 = Mesh()
        M2.lathe([(.105, 0), (.100, .02), (.06, .034), (0, .04)], (0, 0, 0), lens_turning(c, i) if state == "B" else lens(c, state == i), 18)
        M.join(M2, T(0, -.095, z, rx=math.pi / 2))
        a = np.linspace(-.35 * np.pi, 1.35 * np.pi, 18)
        ring = np.stack([.125 * np.cos(a), np.zeros(18), z + .125 * np.sin(a)], 1)
        dp = .10 + .13 * np.clip(np.sin(a) * .5 + .5, 0, 1)
        V = np.concatenate([ring + [0, -.09, 0], np.stack([ring[:, 0], -.09 - dp, ring[:, 2]], 1)])
        j = np.arange(17)
        M.add(V, np.stack([j, j + 1, j + 19, j + 18], 1), dk, smooth=True)
    M.tube([(0, .12, .2), (0, .3, .2)], .025, dk, 6)
    M.tube([(0, .12, .85), (0, .3, .85)], .025, dk, 6)
    return M


def walk_head(on):
    if on == "B":
        M = Mesh()
        for k in (True, False):
            M.join(walk_head((k,)), T())
        return M
    m = None
    if isinstance(on, tuple):
        on = on[0]
        m = lamp_walk((.95, .97, 1.0) if on else (1, .32, .05), on)
    M = Mesh()
    dk = mats.get("flat", (.03, .03, .032), .4)
    M.box(-.2, .2, -.08, .1, 0, .42, dk, ch=.02)
    c = (.95, .97, 1.0) if on else (1, .32, .05)
    m = m or mats.get("lamp", c, 3.0)
    if on:                                                                     # the walking man
        M.box(-.03, .03, -.085, -.08, .30, .355, m)
        M.box(-.035, .035, -.085, -.08, .17, .285, m)
        M.add([(-.03, -.085, .17), (.0, -.085, .17), (-.06, -.085, .06), (-.09, -.085, .06)], [[0, 1, 2, 3]], m)
        M.add([(0, -.085, .17), (.035, -.085, .17), (.08, -.085, .06), (.045, -.085, .06)], [[0, 1, 2, 3]], m)
        M.add([(-.035, -.085, .27), (-.035, -.085, .22), (-.09, -.085, .17), (-.1, -.085, .19)], [[0, 1, 2, 3]], m)
    else:                                                                      # the hand
        M.box(-.05, .06, -.085, -.08, .08, .22, m)
        for i in range(4):
            M.box(-.05 + i * .029, -.03 + i * .029, -.085, -.08, .22, .32 - abs(i - 1.4) * .02, m)
        M.box(-.095, -.055, -.085, -.08, .13, .19, m)
    return M


def text(sc, body, size, m, font="BarlowCondensed-SemiBold.ttf", depth=.002, align="CENTER"):
    c = bpy.data.curves.new("text", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, depth, align, "CENTER"
    c.font = bpy.data.fonts.load(f"/root/worlds/src/common/fonts/{font}", check_existing=True)
    c.materials.append(m)
    ob = bpy.data.objects.new("text", c)
    sc.collection.objects.link(ob)
    return ob


def street_sign(sc, F, words, w):
    """green plate with white border, both sides"""
    M = Mesh()
    gr, wh = mats.get("paint", (.012, .10, .055), .3, .12), mats.get("flat", (.62, .63, .60), .4)
    M.box(-w / 2, w / 2, -.012, .012, -.12, .12, gr, ch=.004)
    for y in (-.0135, .0135):
        M.boxes([[-w / 2 + .015, w / 2 - .015, y - .001, y + .001, z, z + .008] for z in (-.105, .097)] + [[x, x + .008, y - .001, y + .001, -.105, .105] for x in (-w / 2 + .015, w / 2 - .023)], wh)
    M.obj("street sign", sc, F)
    for y, rz in ((-.0145, 0), (.0145, math.pi)):
        o = text(sc, words, .17, wh)
        o.matrix_world = F @ T(0, y, -.005, rz=rz, rx=math.pi / 2)


def pole(M, h, r0, r1, m, base_h=.5):
    M.lathe([(r0 * 2.0, 0), (r0 * 2.0, .06), (r0 * 1.7, .1), (r0 * 1.55, base_h * .8), (r0 * 1.2, base_h), (r0, base_h + .05), (r1, h), (0, h + .01)], (0, 0, 0), m, 16)


def corner(sc, x, y, heads, r, names=(), h=4.6, walk=()):
    """traffic light post: heads = [(direction it looks to in degrees, 0 = towards the camera, state)]"""
    x, y, a = bend(x, y)
    M = Mesh()
    gr = mats.get("paint", (.075, .085, .080), .35, .3)
    pole(M, h, .085, .06, gr)
    F = T(x, y, K, rz=a + float(r.normal(0, .02)), rx=float(r.normal(0, .006)))
    M.box(-.17, .17, -.35, -.08, 1.0, 1.75, gr, ch=.02)                         # switch box with stickers
    dk, wh, ste = mats.get("flat", (.012, .012, .013), .6), mats.get("flat", (.46, .45, .40), .55), mats.get("steel", (.5, .5, .5), .3)
    e = -.3525                                                                 # door with a gap, hinges, lock
    M.boxes([[-.145, .145, e, e + .004, z, z + .006] for z in (1.03, 1.714)] + [[q, q + .006, e, e + .004, 1.03, 1.72] for q in (-.145, .139)], dk)
    M.boxes([[-.166, -.150, e - .006, e + .01, z, z + .07] for z in (1.12, 1.56)] + [[.10, .128, e - .010, e, 1.36, 1.43]], ste)

    def stick(x0, z0, w0, h0, turn, m0, lines=0, m1=dk):
        """something glued on, never straight; lines = rows of small print"""
        N = Mesh()
        N.boxes([[-w0 / 2, w0 / 2, -.0008, .0008, -h0 / 2, h0 / 2]], m0)
        for k in range(lines):
            z1 = h0 * (.36 - .72 * k / max(1, lines - 1))
            N.boxes([[-w0 * .38, w0 * (.38 - .3 * float(r.random())), -.0014, -.0008, z1 - h0 * .035, z1 + h0 * (.035 if k else .075)]], m1)
        M.join(N, T(x0, e - .0015, z0, ry=turn))
    n0 = lambda a: float(r.normal(0, a))
    stick(-.045 + n0(.01), 1.50 + n0(.02), .12, .165, n0(.05), wh, 7)                    # paper notice
    stick(.075 + n0(.01), 1.62 + n0(.01), .055, .055, n0(.3), mats.get("flat", (.05, .13, .30), .5), 2, wh)
    stick(-.08 + n0(.01), 1.25 + n0(.02), .075, .05, n0(.15), mats.get("flat", (.30, .035, .025), .5), 2, wh)
    stick(.02 + n0(.02), 1.17 + n0(.01), .05, .07, n0(.12), mats.get("flat", (.40, .30, .05), .5), 3)
    M.box(-.05, .05, -.13, -.075, .86 - .06, .86 + .08, mats.get("paint", (.42, .27, .03), .35, .15), ch=.01)    # button for people who want to cross
    M.obj("post", sc, F)
    for d, st in heads:
        signal_head(st, r).obj("signal", sc, F @ T(0, 0, 3.05, rz=math.radians(d)) @ T(0, -.40, 0, ry=float(r.normal(0, .02))))
    for d, on in walk:
        walk_head(on).obj("walk", sc, F @ T(0, 0, 2.35, rz=math.radians(d)) @ T(.0, -.2, 0))
    for i, (d, w) in enumerate(names):
        street_sign(sc, F @ T(0, 0, h - .16 - .3 * i, rz=math.radians(d)) @ T(.45, 0, 0, ry=float(r.normal(0, .015))), w, .16 + .092 * len(w))


def lamp_mesh():
    M = Mesh()
    gr = mats.get("paint", (.05, .055, .055), .35, .3)
    pole(M, 8.6, .10, .055, gr, .9)
    a = np.linspace(0, math.pi / 2, 9)
    P = [(0, 0, 7.6)] + [(-1.0 + 1.0 * math.cos(q), 0, 8.4 + .55 * math.sin(q)) for q in a] + [(-1.9, 0, 9.02)]
    M.tube(P, .035, gr, 8)
    M.tube([(0, 0, 7.9), (-.9, 0, 8.93)], .014, gr, 5)
    M.box(-2.62, -1.85, -.15, .15, 8.98, 9.10, gr, ch=.03)
    M.box(-2.55, -2.0, -.11, .11, 8.967, 8.98, mats.get("lamp", (1.0, .74, .46), 14.0))
    M.box(-.09, .09, -.14, -.09, 2.6, 3.3, mats.get("flat", (.45, .44, .40), .5))   # paper notice, tape
    return M.mesh("lamp")


def lamps(sc, q):
    me = lamp_mesh()
    r = rng("lamps")
    n = 0
    spots = [(22.6, -37.5, 0), (-21.6, -34.8, 180), (22.6, -17.0, 0), (-21.6, -14.4, 90), (-12.6 + .2, -2.4 + 1.4, 180), (12.3 - .9, -2.4, 0)]
    for s in (18, 44, 72, 102, 134, 170, 210, 260, 320, 390, 470):
        spots += [(22.7, s, 0), (-22.7, s + 9, 180)] + ([(11.4, s + 12, 180), (-11.4, s + 2, 0)] if s < 180 else [])
    for x, y, a in spots:
        x, y, b = bend(x, y)
        F = T(x, y, K, rz=math.radians(a) + b)
        inst(sc, me, F, None, "lamp")
        n += 1
        if n <= 13:
            l = bpy.data.lights.get("street lamp") or bpy.data.lights.new("street lamp", "SPOT")
            l.energy, l.color, l.shadow_soft_size, l.spot_size, l.spot_blend = 2200, (1.0, .70, .42), .22, 2.5, .9
            o = bpy.data.objects.new("street lamp", l)
            o.matrix_world = F @ T(-2.28, 0, 8.93)
            sc.collection.objects.link(o)


def hydrant():
    """black barrel, worn silver bonnet and caps, on a flange with bolts"""
    M = Mesh()
    p = mats.get("paint", (.030, .031, .034), .35, .6)
    si = mats.get("paint", (.42, .42, .41), .38, .7)
    M.lathe([(.165, 0), (.165, .035), (.160, .042), (.108, .050), (.100, .075), (.098, .40), (.104, .425), (.128, .43), (.128, .455)], (0, 0, 0), p, 28)
    M.lathe([(.126, .456), (.128, .459), (.128, .476), (.106, .482), (.102, .53), (.116, .54), (.116, .556), (.108, .575), (.088, .625), (.058, .662), (.030, .680), (.028, .690), (0, .690)], (0, 0, 0), si, 28)
    M.lathe([(.026, .685), (.022, .735), (0, .735)], (0, 0, 0), si, 5, smooth=False)
    for k in range(8):
        a = math.pi / 4 * (k + .5)
        for R, z, m in ((.137, .040, p), (.117, .476, si)):
            M.lathe([(.011, 0), (.011, .014), (0, .014)], (R * math.cos(a), R * math.sin(a), z), m, 6, smooth=False)
    for a, q in ((0, .062), (math.pi / 2, .045), (-math.pi / 2, .045)):
        N = Mesh()
        N.lathe([(q, .07), (q, .138), (q * 1.28, .142), (q * 1.28, .178), (q * 1.12, .188), (q * .4, .192), (q * .36, .222), (0, .222)], (0, 0, 0), si, 18)
        M.join(N, T(0, 0, .335, rz=a) @ T(rx=math.pi / 2))
    return M.mesh("hydrant")


def bin_mesh(r):
    """wire basket, far too full"""
    M = Mesh()
    p = mats.get("paint", (.02, .055, .035), .4, .4)
    n = 30
    for a in np.arange(n) * 2 * np.pi / n:
        c, s = math.cos(a), math.sin(a)
        M.tube([(.22 * c, .22 * s, .03), (.27 * c, .27 * s, .80), (.31 * c, .31 * s, .86)], .0035, p, 4)
    for z, q in ((.03, .22), (.3, .238), (.55, .254), (.80, .27), (.86, .312)):
        b = np.arange(24) * 2 * np.pi / 24
        M.tube(np.stack([q * np.cos(b), q * np.sin(b), np.full(24, z)], 1), .006, p, 5, closed=True)
    c = mats.get("col", .35)
    cols = np.array([(.5, .47, .4), (.35, .2, .1), (.55, .53, .5), (.4, .04, .03), (.05, .12, .3), (.02, .02, .02), (.5, .35, .1)])
    for k in range(34):
        a, q, z = r.uniform(0, 6.28), .23 * math.sqrt(r.random()), r.uniform(.6, 1.02)
        N = Mesh()
        w = r.uniform(.03, .10, 3)
        if k % 3:
            N.box(-w[0], w[0], -w[1], w[1], -w[2] * .6, w[2] * .6, c, col=cols[r.integers(7)], ch=.006)
        else:
            N.lathe([(.026, 0), (.036, .10), (.039, .102), (.0, .107)], (0, 0, 0), c, 12, col=cols[r.integers(3)])
        M.join(N, T(q * math.cos(a), q * math.sin(a), z - (q / .23) * .15, rz=r.uniform(0, 6), rx=r.uniform(-1.3, 1.3), ry=r.uniform(-1, 1)))
    B = np.linspace(0, 1, 9)                                                   # black bag that hangs over the edge
    M.tube(np.stack([.2 + .16 * B, .1 + .05 * B, .86 + .16 * np.sin(B * 3.1) - .3 * B ** 2], 1), .10 * np.sin(np.pi * np.clip(B, .05, .97)) ** .6, c, 10, col=(.012, .012, .013))
    return M.mesh("bin", True)


def cone():
    M = Mesh()
    o, w = mats.get("paint", (.62, .10, .012), .35, 0.0), mats.get("flat", (.62, .62, .58), .35)
    M.box(-.18, .18, -.18, .18, 0, .03, mats.get("flat", (.02, .02, .02), .6), ch=.008)
    M.lathe([(.135, .03), (.095, .27)], (0, 0, 0), o, 18)
    M.lathe([(.0955, .27), (.072, .42)], (0, 0, 0), w, 18)
    M.lathe([(.0715, .42), (.030, .70), (.022, .71), (.018, .70)], (0, 0, 0), o, 18)
    return M.mesh("cone")


def barrier():
    """plastic barrier, orange, filled with water; police style steel fence is fence()"""
    M = Mesh()
    o = mats.get("paint", (.55, .10, .015), .4, 0.0)
    w = mats.get("flat", (.6, .6, .56), .4)
    p = [(-.03, .95), (-.06, .94), (-.07, .60), (-.12, .45), (-.20, .32), (-.23, .05), (-.22, 0), (.22, 0), (.23, .05), (.20, .32), (.12, .45), (.07, .60), (.06, .94), (.03, .95), (-.03, .95)]
    M.sweep(p, -.9, .9, o)
    M.boxes([[-.8, .8, -.076, -.066, .70, .86]], w)
    for x in np.arange(-.8, .75, .32):
        M.add([(x, -.0765, .70), (x + .16, -.0765, .70), (x + .24, -.0765, .86), (x + .08, -.0765, .86)], [[0, 1, 2, 3]], o)
    return M.mesh("barrier")


def fence():
    M = Mesh()
    s = mats.get("steel", (.42, .43, .45), .4)
    P = [(-1.15, 0, .12), (-1.15, 0, 1.02), (-1.07, 0, 1.10), (1.07, 0, 1.10), (1.15, 0, 1.02), (1.15, 0, .12)]
    M.tube(P, .019, s, 8)
    M.tube([(-1.15, 0, .16), (1.15, 0, .16)], .015, s, 7)
    for x in np.linspace(-1.05, 1.05, 18):
        M.tube([(x, 0, .16), (x, 0, 1.10)], .007, s, 5)
    for x in (-.8, .8):
        M.tube([(x, -.3, .0), (x, -.05, .12), (x, .05, .12), (x, .3, .0)], .015, s, 6)
    return M.mesh("fence")


def bollard():
    M = Mesh()
    s = mats.get("steel", (.40, .41, .42), .32)
    M.lathe([(.16, 0), (.16, .02), (.105, .025), (.105, .88), (.098, .91), (.06, .935), (0, .94)], (0, 0, 0), s, 24)
    M.lathe([(.1055, .72), (.1055, .78)], (0, 0, 0), mats.get("flat", (.6, .58, .5), .3), 24)
    return M.mesh("bollard")


def chair(c):
    """folding garden chair of thin steel and slats"""
    M = Mesh()
    p = mats.get("paint", c, .35, .25)
    for x in (-.2, .2):
        M.tube([(x, -.24, 0), (x, .02, .43), (x, .22, .84)], .009, p, 6)
        M.tube([(x * .93, .25, 0), (x * .93, 0, .42), (x * .93, -.18, .45)], .009, p, 6)
    for k in range(6):
        M.box(-.21, .21, -.20 + k * .062, -.155 + k * .062, .445, .457, p, ch=.003)
    for z, y in ((.62, .115), (.70, .155), (.78, .195)):
        M.box(-.21, .21, y - .006, y + .006, z, z + .05, p, ch=.003)
    return M.mesh("chair")


def table(c):
    M = Mesh()
    p = mats.get("paint", c, .3, .25)
    M.lathe([(0, .70), (.30, .70), (.31, .705), (.31, .722), (.30, .727), (0, .727)], (0, 0, 0), p, 30)
    M.tube([(0, 0, .05), (0, 0, .70)], .02, p, 8)
    for a in (0, 2.09, 4.19):
        M.tube([(0, 0, .16), (.14 * math.cos(a), .14 * math.sin(a), .12), (.28 * math.cos(a), .28 * math.sin(a), 0)], .012, p, 6)
    return M.mesh("table")


def newsbox(c, r):
    M = Mesh()
    p = mats.get("paint", c, .32, .3)
    M.box(-.24, .24, -.2, .2, .18, 1.05, p, ch=.025)
    M.sweep([(.2, 1.17), (-.02, 1.17), (-.22, 1.03), (.2, 1.03)], -.25, .25, p)
    M.box(-.19, .19, -.206, -.2, .56, .98, mats.get("flat", (.32, .31, .28), .25))
    M.box(-.15, .15, -.21, -.206, .80, .93, mats.get("flat", (.03, .03, .03), .5))
    M.box(-.19, .19, -.21, -.2, .24, .48, mats.get("flat", tuple(min(1, q * 2.2 + .1) for q in c), .4))
    for x in (-.17, .17):
        M.box(x - .04, x + .04, -.12, .12, 0, .18, p)
    M.tube([(-.08, -.235, .52), (.08, -.235, .52)], .009, mats.get("steel"), 6)
    return M.mesh("newsbox")


def rack():
    M = Mesh()
    s = mats.get("steel", (.38, .39, .40), .35)
    a = np.linspace(0, math.pi, 15)
    M.tube([(-.35, 0, 0)] + [(-.35 * math.cos(q), 0, .62 + .28 * math.sin(q)) for q in a] + [(.35, 0, 0)], .027, s, 10)
    return M.mesh("rack")


def bicycle(c, r):
    M = Mesh()
    p, bk, s = mats.get("paint", c, .25, .1), mats.get("flat", (.012, .012, .013), .55), mats.get("steel", (.5, .5, .5), .3)
    b = np.arange(32) * 2 * np.pi / 32
    for x in (-.51, .51):
        M.tube(np.stack([x + .325 * np.cos(b), 0 * b, .34 + .325 * np.sin(b)], 1), .017, bk, 7, closed=True)
        M.tube(np.stack([x + .305 * np.cos(b), 0 * b, .34 + .305 * np.sin(b)], 1), .009, s, 5, closed=True)
        for k in range(14):
            q = k * math.pi / 7 + .1
            M.tube([(x, .02 * (-1) ** k, .34), (x + .3 * math.cos(q), 0, .34 + .3 * math.sin(q))], .0014, s, 3)
        M.tube([(x, -.05, .34), (x, .05, .34)], .02, s, 7)
    bb, st, hd, hu = (-.07, 0, .29), (-.24, 0, .80), (.36, 0, .78), (.385, 0, .66)
    for u, v, w in ((bb, st, .016), (st, hd, .015), (bb, hu, .019), (bb, (-.51, 0, .34), .010), (st, (-.51, 0, .34), .008), (hd, (.40, 0, .60), .019)):
        M.tube([u, v], w, p, 8)
    M.tube([(.40, 0, .60), (.455, 0, .45), (.51, 0, .34)], .012, p, 7)
    M.tube([st, (-.28, 0, .93)], .013, s, 7)
    M.tube([(-.42, 0, .945), (-.3, 0, .955), (-.16, 0, .94)], [.055, .05, .018], bk, 8)
    M.tube([(.36, 0, .78), (.345, 0, .95), (.40, 0, 1.0)], .013, s, 7)
    M.tube([(.33, -.27, 1.01), (.40, -.1, 1.0), (.40, .1, 1.0), (.33, .27, 1.01)], .012, bk, 7)
    M.tube([(-.07, -.09, .29), (-.07, .09, .29)], .012, s, 6)
    M.tube([(-.07, -.07, .29), (.02, -.075, .15)], .009, s, 5)
    M.tube([(-.07, .07, .29), (-.16, .075, .43)], .009, s, 5)
    return M.mesh("bicycle")


def shelter(sc, x, y, a):
    """bus shelter with a lit poster"""
    M = Mesh()
    s, gl = mats.get("steel", (.20, .21, .22), .3), mats.get("glass", .02, (.80, .87, .85), .4, 1.0)
    for px in (-2.0, -.7, .7, 2.0):
        M.boxes([[px - .035, px + .035, .6, .67, 0, 2.55]], s)
    M.box(-2.25, 2.25, -.75, .8, 2.55, 2.67, s, ch=.03)
    for px in (-2.0, -.7, .7):
        M.quad((px + .05, .635, .25), (px + 1.25, .635, .25), (px + 1.25, .635, 2.4), (px + .05, .635, 2.4), gl, uv=None)
    M.box(-1.6, .4, .25, .55, .44, .48, mats.get("plank"), ch=.01)
    M.boxes([[px, px + .05, .3, .5, 0, .44] for px in (-1.4, .2)], s)
    M.box(2.02, 2.14, -.62, .66, .25, 2.4, s, ch=.02)
    M.boxes([[-1.9, 1.9, -.05, .05, 2.53, 2.549]], mats.get("lamp", (1, .95, .86), 5.0))
    F = T(x, y, K, rz=a)
    M.obj("shelter", sc, F)
    from city import hang
    hang.one(sc, "poster", F @ T(2.015, .56, .42, rz=-math.pi / 2), 1.08, 1.8, 0, col=(.75, .72, .66), box=False)
    hang.one(sc, "poster", F @ T(2.145, -.52, .42, rz=math.pi / 2), 1.08, 1.8, 0, col=(.75, .72, .66), box=False)


def steam_pipe(sc, x, y, t, q):
    """orange and white pipe over an open manhole, with steam that drifts off to the left"""
    M = Mesh()
    o, w = mats.get("paint", (.58, .10, .012), .4, .1), mats.get("paint", (.58, .57, .53), .4, .15)
    z = [0, .5, 1.0, 1.5, 2.0, 2.5, 2.9]
    for i in range(6):
        M.lathe([(.29, z[i]), (.29, z[i + 1])], (0, 0, 0), o if i % 2 == 0 else w, 28)
    M.lathe([(.29, 2.9), (.305, 2.9), (.305, 2.93), (.27, 2.93), (.27, 2.3)], (0, 0, 0), o, 28)
    M.lathe([(.5, 0), (.48, .06), (.30, .08)], (0, 0, 0), mats.get("flat", (.03, .03, .03), .7), 24)
    for a in (1.35, 1.80, 4.70):                                               # wires along the lanes, not across
        M.tube([(.29 * math.cos(a), .29 * math.sin(a), 1.7), (.95 * math.cos(a), .95 * math.sin(a), .02)], .008, mats.get("steel"), 4)
    M.obj("steam pipe", sc, T(x, y, 0, ry=.012, rx=-.01))
    steam(sc, (x, y, 2.75), t, 4.6, 1.0)


def steam(sc, at, t, h, dens, wind=(-.55, .12), r0=.28, name="steam"):
    """a plume: density falls with height and towards the rim, torn by moving noise"""
    m, g = mat(name)
    up = g.vec(0.0, 0.0, g.second(lambda t: t * 1.5))
    p = g.obco
    u = p.z / h
    cx, cy = p.x - g.val(wind[0]) * p.z * u * 1.1, p.y - g.val(wind[1]) * p.z * u
    R = (u ** .8) * (h * .24) + r0
    wob = g.noise(p - up, .8, 3, .55, color=True) - (.5, .5, .5)
    dx, dy = cx + wob.x * R * 1.1, cy + wob.y * R * 1.1
    d = (dx * dx + dy * dy) ** .5 / R
    n = g.noise(p * (1.0, 1.0, .75) - up, 1.7, 7, .62)
    den = (1.0 - d).sat() ** .7 * n.ss(.40, .66) * (1.0 - u).sat() ** 1.35 * u.map(0, .03, 0, 1)
    v = g.n("ShaderNodeVolumePrincipled")
    g.put(v.inputs["Color"], (.94, .95, .97))
    g.put(v.inputs["Density"], den * (2.6 * dens))
    g.put(v.inputs["Anisotropy"], .35)
    o = g.n("ShaderNodeOutputMaterial")
    g.links.new(v.outputs[0], o.inputs["Volume"])
    m.cycles.volume_sampling = "MULTIPLE_IMPORTANCE"
    M = Mesh()
    s = h * .85
    M.boxes([[-s * .95 if wind[0] < 0 else -s * .45, s * .45 if wind[0] < 0 else s * .95, -s * .5, s * .5, 0, h]], m)
    M.obj(name, sc, T(*at))


def wires(sc):
    M = Mesh()
    m = mats.get("flat", (.006, .006, .007), .5)
    for a, b, s in (((-26, -1, 11.5), (-9.6, 4, 15), .7), ((26, 6, 13), (9.6, 9, 11), .8), ((-26, 14, 13), (-9.6, 16, 12), .6), ((28, 20, 10.5), (10, 22, 13), .9), ((30.5, 26, 9), (9.6, 27, 9.6), .7), ((-31, 30, 12), (-10, 28, 14), .8)):
        M.tube(catenary(a, b, s, 26), .014, m, 5)
        M.tube(catenary(a, b, s * 1.12, 26) + [0, .15, 0], .009, m, 4)
    M.obj("wires", sc)


def build(sc, t, q):
    _lens.clear()
    r = rng("props")
    B = go = "B"                                                               # street B: green, then red (TURNS)
    corner(sc, 11.35, -33.75, [(180, 2), (90, B)], r, ((0, "W 46 ST"), (90, "BROADWAY")), walk=[(180, go)])
    corner(sc, -11.6, -23.7, [(-90, B), (0, 2)], r, ((0, "W 46 ST"),), walk=[(0, go)])
    corner(sc, 11.35, -23.75, [(-90, B), (0, 2)], r, ((0, "W 46 ST"), (90, "BROADWAY")), walk=[(0, go)])
    corner(sc, 22.6, -23.5, [(0, 2), (-90, B)], r, ((0, "W 46 ST"), (90, "BROADWAY")))
    corner(sc, -11.6, -33.7, [(180, 2), (-90, B)], r, walk=[(180, go)])
    corner(sc, 11.4, -13.6, [(0, 0), (90, 2)], r, ((0, "W 47 ST"), (90, "BROADWAY")), walk=[(180, False)])
    corner(sc, -10.8, -2.4, [(0, 2), (180, 0)], r, ((0, "W 47 ST"), (90, "MILL ST")), walk=[(0, False)])
    corner(sc, 10.9, -2.4, [(0, 0), (90, 2)], r, ((0, "W 47 ST"),), walk=[(0, False)])
    corner(sc, -22.6, -2.2, [(180, 0), (0, 2)], r, ((0, "W 47 ST"), (90, "MILL ST")))
    for s in (54, 110, 180, 270):                                              # further crossings on the avenues
        for x in (22.7, 11.4, -22.7, -11.4):
            corner(sc, x, s, [(0, (s // 10) % 3 if x > 0 else 2)], r)
    lamps(sc, q)
    F = lambda x, y, z=K, a=0.0: (lambda b: T(b[0], b[1], z, rz=math.radians(a) + b[2]))(bend(x, y))
    hy = hydrant()
    for x, y in ((11.0, -18.2), (22.7, -8.0), (-21.4, -21.8), (10.9, -36.8), (22.8, 24), (-22.8, 12), (22.8, 62)):
        inst(sc, hy, F(x, y, a=float(r.uniform(0, 360))))
    bn = [bin_mesh(rng("bin", i)) for i in range(3)]
    for i, (x, y) in enumerate(((-10.6, -22.9), (10.2, -22.7), (10.3, -34.8), (-10.4, -34.7), (22.9, -21.2), (9.9, -14.4), (-10.2, -14.3), (8.6, -2.2), (-9.0, -2.1), (22.9, 9), (-22.9, 4), (22.9, 36), (-22.9, 30))):
        inst(sc, bn[i % 3], F(x, y, a=float(r.uniform(0, 360))))
    co = cone()
    PIPE = (15.46, -7.6)
    for a, d in ((1.55, 1.05), (1.59, .62), (4.70, .66), (4.73, 1.12)):             # in line with the pipe, between the two lanes
        inst(sc, co, T(PIPE[0] + d * math.cos(a), PIPE[1] + d * math.sin(a), 0, rz=a, rx=.02))
    for x, y, rx in ((-14.2, -20.6, 0), (-13.2, -20.9, 0), (-15.0, -17.4, 0)):                            # two more stood in the lane of the bus
        inst(sc, co, F(x, y, K if x < 0 else 0.0) @ T(0, 0, .12 if rx else 0, rx=rx))
    ba = barrier()
    for x, y, a in ((-16.6, -21.2, 4), (-14.7, -21.0, -6), (-12.95, -18.6, 86), (-17.7, -19.2, 95)):
        inst(sc, ba, F(x, y, a=a))
    fe = fence()
    for x, y, a in ((-20.4, -24.9 + .9, 2), (-18.0, -24.0, -1), (12.0 - .5, -30, 90), (-8.6, -14.0, 1), (-6.2, -13.9, -2), (6.6, -13.95, 2), (-19.6, -3 - .9, 3)):
        if not (-33 < y < -24):
            inst(sc, fe, F(x, y, a=a))
    bo = bollard()
    for x in np.arange(-20, 11.2, 1.75):
        if not -9.2 < x < 9.2:
            inst(sc, bo, F(x, -23.45))
            inst(sc, bo, F(x, -33.75))
        elif not -7.4 < x < 7.4:
            inst(sc, bo, F(x, -2.45))
    for y in np.arange(-22.3, -14.2, 1.75):
        inst(sc, bo, F(11.35, y))
    ch = [chair(c) for c in ((.36, .035, .03), (.03, .10, .16), (.34, .33, .30), (.05, .12, .06))]
    tb = [table(c) for c in ((.36, .035, .03), (.28, .28, .26))]
    for i, (x, y) in enumerate(((-5.2, -20.4), (-3.1, -18.6), (-6.4, -17.2), (3.4, -18.8), (5.4, -17.0), (2.2, -16.4), (-4.6, -35.4), (6.6, -35.4), (-8.0, -37.2), (8.4, -38.2), (-14.8, -36), (-17.4, -37.6))):
        a = float(r.uniform(0, 360))
        inst(sc, tb[i % 2], F(x, y, a=a))
        for k in range(int(r.integers(1, 4))):
            b = a + k * 125 + r.uniform(-25, 25)
            d = r.uniform(.5, .85)
            fall = r.random() < .08
            c_, tw = ch[int(r.integers(4))], float(r.uniform(-20, 20))                  # nobody's chair lies on its back: seen through people its legs look like scribble
            cx, cy = x + d * math.sin(math.radians(b)), y - d * math.cos(math.radians(b))
            print(f"chair {i}.{k} at {cx:.2f} {cy:.2f} {'fallen' if fall else ''} turned {(b + 180 + tw) % 360:.0f} colour {ch.index(c_)} picture {1280 + 1991 * cx / (cy + 42.78):.0f}", flush=True) if os.environ.get("CHAIRS") else None
            cx, cy, b = {(5, 2): (2.50, -15.66, 20 - 180 - tw), (3, 1): (3.88, -18.05, 340 - 180 - tw)}.get((i, k), (cx, cy, b))      # these two stood edge-on behind the woman with the umbrella
            inst(sc, c_, F(cx, cy, a=b + 180 + tw))
    nb = [newsbox(c, r) for c in ((.34, .03, .02), (.02, .06, .22), (.32, .24, .03), (.03, .03, .032))]
    for i, (x, y, a) in enumerate(((22.75, -19.0, -90), (22.75, -18.42, -88), (22.78, -17.85, -93), (10.9, -17.5, 90), (10.88, -16.9, 87), (-10.1, -2.0, 0), (-9.5, -2.05, 4), (22.8, 3, -90), (22.8, 3.6, -86), (-22.8, 7, 90), (-22.8, 7.6, 93), (-22.8, 8.2, 88))):
        inst(sc, nb[(i * 3 + i // 4) % 4], F(x, y, a=a))
    rk = rack()
    bk = [bicycle(c, r) for c in ((.02, .02, .022), (.20, .02, .015), (.02, .07, .13), (.30, .30, .28))]
    for i, (x, y) in enumerate(((22.9, -13.2), (22.9, -12.2), (22.9, -11.2), (22.9, -10.2), (-22.9, 15), (-22.9, 16), (-22.9, 17), (22.9, 14), (22.9, 15), (-19.5, -15.2), (-18.5, -15.2), (-17.5, -15.2))):
        a = 0 if x > 0 or y > -10 else 90
        inst(sc, rk, F(x, y, a=a))
        if r.random() < .72:
            inst(sc, bk[int(r.integers(4))], F(x + (0 if a == 0 else .13), y + (.13 if a == 0 else 0), a=a + float(r.uniform(-7, 7))) @ T(ry=0, rx=.11))
    shelter(sc, 24.0, 1.6, math.radians(-90 - 14))
    x, y, a = bend(-24.2, 26)
    shelter(sc, x, y, math.radians(90) + a)
    steam_pipe(sc, *PIPE, t, q)
    x, y, _ = bend(-16.4, 15)
    steam(sc, (x, y, .02), t, 3.6, .55, (.35, -.2), .35, "steam2")
    wires(sc)
    far_traffic(sc, t)
    flags(sc, t)
    # things on the poles and walls that nobody notices: bags of rubbish at the kerb
    M = Mesh()
    b = mats.get("flat", (.008, .008, .009), .22)
    for k in range(9):
        v = np.linspace(0, 1, 11)
        s = r.uniform(.24, .36)
        N = Mesh()
        N.tube(np.stack([.03 * np.sin(v * 9 + k), .03 * np.cos(v * 7), v * s * 2.0], 1), s * np.sin(np.pi * np.clip(v * .9 + .07, 0, 1)) ** .55 * (1 + .06 * np.sin(v * 25 + k)), b, 14)
        M.join(N, T(float(r.normal(0, .5)), float(r.normal(0, .28)), .0 if k < 6 else .28, rz=float(r.uniform(0, 6)), rx=float(r.normal(0, .15))))
    me = M.mesh("bags")
    for x, y in ((-22.9, 21), (-21.2, -17.6)):                                       # two more lay where the bus drives and people walk
        inst(sc, me, F(x, y))


def far_traffic(sc, t):
    """cars from 120 m on: dark bodies with two lights each, they drive (the near ones come from `people`)"""
    r = rng("far traffic")
    M = Mesh()
    b, gl = mats.get("col", .22, 0.0, 1.0), mats.get("flat", (.01, .012, .015), .08)
    M.box(-.88, .88, -2.2, 2.2, .28, .86, b, ch=.12)
    M.box(-.74, .74, -1.1, 1.35, .82, 1.42, gl, ch=.16)
    for x in (-.78, .78):
        for y in (-1.4, 1.4):
            N = Mesh()
            N.lathe([(.0, -.1), (.31, -.1), (.32, 0), (.31, .1), (0, .1)], (0, 0, 0), mats.get("flat", (.01, .01, .01), .7), 14)
            M.join(N, T(x, y, .32, ry=math.pi / 2))
    red, wh = mats.get("lamp", (1, .035, .015), 5.0), mats.get("lamp", (1, .93, .80), 22.0)
    M.boxes([[sx * .72 - .13, sx * .72 + .13, -2.23, -2.19, .62, .74] for sx in (-1, 1)], red)
    M.boxes([[sx * .66 - .12, sx * .66 + .12, 2.19, 2.23, .56, .68] for sx in (-1, 1)], wh)
    me = M.mesh("far car", True)
    M = Mesh()                                                                 # roof sign of a cab
    M.box(-.3, .3, -.12, .12, 1.43, 1.60, mats.get("lamp", (1, .82, .50), 2.5), ch=.02)
    roof = M.mesh("cab sign")
    for name in ("R1", "R2", "R3", "L1", "L2", "L3"):
        l = plan.LANES[name]
        d = l["dir"][1]
        y = 118 + r.uniform(0, 12)
        while y < 560:
            v = r.uniform(5.5, 8)
            yy = y + d * v * 3                                                 # where it is at 0 s; all of one direction drive equally fast, so nobody drives into anybody
            if yy > 105:
                off, ph = float(r.normal(0, .15)), yy * 1.7

                def way(t, name=name, yy=yy, d=d, off=off, ph=ph):
                    t = back(t)
                    X, Y, h = plan.lane(name, yy + d * (7.0 if d > 0 else 6.3) * t + .5 * (math.sin(.45 * t + ph) - math.sin(ph)))
                    return T(X + off, Y, 0, rz=h - math.pi / 2)
                cab = r.random() < .35
                if abs(yy - {"R3": 112, "L3": 120}.get(name, -999)) < 9:      # a real car of people/cars.py drives there
                    y += float(r.lognormal(2.55, .45)) + 5
                    continue
                move.obj(inst(sc, me, way(t), None, "far car"), way)
                if cab:
                    move.obj(inst(sc, roof, way(t), None, "cab sign"), way)
            y += float(r.lognormal(2.55, .45)) + 5


def flags(sc, t=0.0):
    """on the hotel and over the theatre: cloth on slanted poles, wet and heavy"""
    from city.base import front
    r = rng("flags")
    M = Mesh()
    st = mats.get("steel")
    F = front("L", 32, 52)
    G = front("R", 0, 18)
    for A, xs, z, cols in ((F, (5.5, 8.2, 10.9, 13.6), 7.9, ((.18, .02, .02), (.32, .30, .26), (.02, .04, .12), (.18, .02, .02))), (G, (2.2, 15.6), 7.4, ((.10, .012, .015), (.10, .012, .015)))):
        for x, c in zip(xs, cols):
            M = Mesh()
            P0, P1 = np.array([x, -.05, z]), np.array([x, -2.5, z + 1.15])
            M.tube([P0, P1], .028, st, 8)
            M.lathe([(0, -.05), (.05, 0), (0, .06)], P1, mats.get("steel", (.5, .34, .1), .3), 8)
            nu, nv = 26, 20
            u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
            ph = r.uniform(0, 6)
            top = P0 + (P1 - P0) * (.28 + .70 * u)[..., None]
            drop = 1.55 * v

            def cloth(t, u=u, v=v, ph=ph, top=top, drop=drop):
                """wet and heavy: the folds wander a little, the lower edge swings"""
                t = back(t)
                a = .55 * (math.sin(.9 * t + ph) - math.sin(ph))
                fold = .10 * np.sin(u * 13 + ph + a) * v ** .7 + .04 * np.sin(u * 29 + ph * 2 + 1.6 * a) * v
                fold = fold + .07 * v ** 1.5 * (np.sin(1.5 * t + ph + 2.2 * u) - np.sin(ph + 2.2 * u))
                return np.stack([top[..., 0] + fold, top[..., 1] + (u - .5) * -.45 * v * v, top[..., 2] - drop * (1 - .10 * np.sin(u * 13 + ph + a) ** 2)], -1).reshape(-1, 3)
            V = cloth(t)
            i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)[:, :-1].ravel()
            M.obj("flag pole", sc, A)
            M = Mesh()
            M.add(V, np.stack([i, i + 1, i + nu + 1, i + nu], 1), mats.get("canvas", c), smooth=True)
            o = M.obj("flag", sc, A)
            if move.FILM[0]:
                move.pts(o, cloth)
