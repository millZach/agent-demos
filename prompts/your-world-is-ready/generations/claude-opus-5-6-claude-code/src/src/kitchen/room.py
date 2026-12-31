"""Walls, floor, counter, sink, stove, hood, fridge, shelf, pipes, radiator, clock, sockets. Window wall at y = .45, left wall at x = -2."""
import math
import os

import numpy as np

from common import move
from kitchen.kit import *

YW, XL = .45, -2.0
CEIL = 2.56
WALL = (.40, .405, .315)          # sage, many coats, yellowed
TRIM = (.60, .555, .44)


def wall_mat(name="WALL", col=WALL, stain=0):
    n = NT(name)
    o = n.obj()
    big = n.noise(1.1, 5, .6)
    c = n.mix(n.rng(big, .3, .72), [x * .84 for x in col], [x * 1.05 for x in col])
    x, y, z = n.sep(n.new("NewGeometry").outputs["Position"])
    soot = n.mul(n.rng(z, 1.5, 2.7), n.rng(n.noise(2.3, 5, .6, seed=3), .2, .8))
    c = n.mix(n.mul(soot, .55), c, (col[0] * .52, col[1] * .44, col[2] * .32))
    run = n.noise(9, 4, .6, stretch=(1, 1, .09), seed=6)
    c = n.mix(n.mul(n.rng(run, .56, .78), .28), c, (col[0] * .5, col[1] * .42, col[2] * .28))
    spots = n.noise(75, 4, .65, seed=5)
    c = n.mix(n.mul(n.rng(spots, .66, .8), .30), c, (col[0] * .4, col[1] * .34, col[2] * .24))
    low = n.mul(n.rng(z, .9, 0), n.rng(n.noise(6, 6, .7, seed=8), .35, .7))
    c = n.mix(n.mul(low, .5), c, (.07, .055, .038))
    # patched plaster and hairline cracks under the paint
    v = n.new("VectorMath", {0: o, 1: n.mul(n.noise(2.6, 5, .6, color=True), .55)}, operation="ADD").outputs[0]
    cr = n.vor(.9, v, "DISTANCE_TO_EDGE")
    crack = n.mul(n.rng(cr, .0040, .0008), n.rng(n.noise(.9, 2, .5, seed=11), .50, .62))
    c = n.mix(n.mul(crack, .7), c, (col[0] * .25, col[1] * .22, col[2] * .16))
    h = n.add(n.add(n.mul(n.noise(2.4, 3, .5, seed=1), .0060), n.mul(n.noise(13, 3, .55, seed=2), .0011)), n.add(n.mul(n.noise(120, 3, .55, seed=3), .00022), n.mul(n.noise(480, 2, .5, seed=4), .00006)))
    h = n.m1("SUBTRACT", h, n.mul(crack, .0006))
    r = n.mixf(n.rng(n.noise(4, 6, .7, seed=9), .35, .7), .36, .60)
    return n.surf(n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(h, 1.0)))


def floor_mat():
    """old linoleum tiles, 30.5 cm, cream and dull green, worn through on the way to the sink"""
    n = NT("FLOOR")
    x, y, z = n.sep(n.obj())
    q = .305
    fx, fy = n.m1("DIVIDE", x, q), n.m1("DIVIDE", y, q)
    ix, iy = n.m1("FLOOR", fx), n.m1("FLOOR", fy)
    chk = n.m1("FLOORED_MODULO", n.add(ix, iy), 2)
    cell = n.new("TexWhiteNoise", {"Vector": n.comb(ix, iy, 0)}).outputs[1]
    tone = n.sep(cell)
    marb = n.noise(16, 6, .7, v=n.new("VectorMath", {0: n.obj(), 1: n.mul(cell, 5) if False else n.new("VectorMath", {0: cell, 3: 5.0}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], dist=1.2)
    a = n.mix(n.rng(marb, .35, .7), (.36, .315, .22), (.25, .215, .145))
    b = n.mix(n.rng(marb, .35, .7), (.070, .088, .066), (.105, .122, .090))
    c = n.mix(chk, a, b)
    c = n.mix(n.mul(tone[0], .28), c, n.mix(1, c, (.6, .56, .48), "MULTIPLY"))
    e = n.m1("MINIMUM", n.m1("PINGPONG", fx, .5), n.m1("PINGPONG", fy, .5))
    e = n.mul(e, q)
    gap = n.rng(n.add(e, n.mul(n.noise(60, 3), .0012)), .0016, .0006)
    dirt = n.rng(n.add(n.mul(n.noise(3.5, 6, .7, seed=2), 1), n.mul(n.rng(e, .035, 0), .22)), .50, .82)
    c = n.mix(n.mul(dirt, .72), c, (.045, .034, .022))
    c = n.mix(gap, c, (.012, .010, .008))
    scuff = n.noise(40, 5, .7, seed=6, stretch=(1, .16, 1))
    c = n.mix(n.mul(n.rng(scuff, .62, .75), .35), c, (.06, .05, .04))
    r = n.mixf(n.rng(n.noise(5, 7, .72, seed=4), .32, .7), .16, .52)
    r = n.mixf(dirt, r, .62)
    h = n.add(n.mul(gap, -.0007), n.add(n.mul(n.noise(5, 3, .5, seed=8), .0016), n.mul(n.noise(130, 3, .5), .00008)))
    h = n.add(h, n.mul(tone[1], n.mul(n.add(x, y), .0025)))
    return n.surf(n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(h, 1.0)))


def shell():
    w = wall_mat()
    box("wall_left", (XL - .2, -4.6, 0), (XL, YW + .3, CEIL), w, 0)
    for nm, a, b in (("l", (XL, 0), (-.79, CEIL)), ("r", (.79, 0), (3.2, CEIL)), ("lo", (-.79, 0), (.79, .92)), ("up", (-.79, 2.13), (.79, CEIL))):
        box("wall_win_" + nm, (a[0], YW, a[1]), (b[0], YW + .26, b[1]), w, 0)
    box("wall_right", (3.05, -4.6, 0), (3.25, YW + .3, CEIL), w, 0)
    # wall behind the camera with the open door to the hall: only seen in mirrors
    box("wall_back_a", (XL, -4.8, 0), (-.9, -4.6, CEIL), w, 0)
    box("wall_back_b", (.0, -4.8, 0), (3.2, -4.6, CEIL), w, 0)
    box("wall_back_c", (-.9, -4.8, 2.05), (0, -4.6, CEIL), w, 0)
    ceil = wall_mat("CEILING", (.50, .475, .40))
    box("ceiling", (XL, -4.8, CEIL), (3.2, YW + .3, CEIL + .1), ceil, 0)
    box("floor", (XL, -6.0, -.05), (3.2, YW + .3, 0), floor_mat(), 0)
    t = paint("TRIM_OLD", TRIM, .36, .7, chips=.35)
    box("skirting_w", (-1.42, YW - .018, 0), (3.05, YW, .16), t, .004)
    box("skirting_w2", (-1.42, YW - .030, 0), (3.05, YW - .018, .022), t, .008)
    # round plaster edge between wall and ceiling is missing in such houses, but there is a run of paint and a pipe
    p = paint("PIPE_PAINT", (.46, .45, .36), .40, .8, chips=.5)
    tube("riser", [(1.06, YW - .055, 0), (1.062, YW - .056, 1.2), (1.058, YW - .055, CEIL)], .0215, p, 20)
    lathe("riser_collar", [(.0218, 0), (.052, 0), (.055, .004), (.050, .012), (.026, .016), (.0218, .016)], p, 32, loc=(1.06, YW - .055, .0))
    for z in (1.42,):
        lathe("riser_clamp", [(.0217, -.012), (.0262, -.012), (.0262, .012), (.0217, .012)], p, 24, loc=(1.061, YW - .055, z))
    tube("gas_pipe", [(-1.985, YW - .02, 1.95), (-1.985, YW - .022, 2.2), (-1.984, YW - .02, CEIL)], .010, p, 12)


# ---------------------------------------------------------------- tiles
def tiles():
    n = NT("TILE")
    r = n.rnd()
    c = n.mix(r, (.56, .53, .41), (.67, .64, .52))
    c = n.mix(n.mul(n.rng(n.noise(28, 6, .7), .50, .78), .45), c, (.30, .23, .13))
    # crazing of old glaze
    v = n.new("VectorMath", {0: n.obj(), 1: n.comb(n.mul(r, 9), n.mul(r, 7), n.mul(r, 5))}, operation="ADD").outputs[0]
    cz = n.rng(n.vor(230, v, "DISTANCE_TO_EDGE"), .035, .01)
    c = n.mix(n.mul(cz, n.mul(n.rng(n.noise(7, 3, v=v), .45, .65), .5)), c, (.24, .19, .12))
    b = n.bsdf(Base_Color=c, Roughness=n.mixf(n.rng(n.noise(16, 6, .7, seed=3), .35, .7), .07, .30), Normal=n.bump(n.noise(24, 3, .5, v=v), .0012))
    m = n.surf(b)
    trim = glaze("TILE_TRIM", (.035, .055, .043), .12)
    joint = NT("JOINT")
    jc = joint.mix(joint.rng(joint.noise(9, 6, .7), .3, .7), (.17, .145, .105), (.055, .043, .030))
    jm = joint.surf(joint.bsdf(Base_Color=jc, Roughness=.9, Normal=joint.bump(joint.noise(300, 3), .0006)))
    rs = np.random.RandomState(5)
    p, th = .1115, .006
    z0, rows = .915, 4
    box("joint_l", (XL, -1.0, z0), (XL + .0035, YW, z0 + rows * p + .055), jm, 0)
    box("joint_w", (XL, YW - .0035, z0), (-1.355, YW, z0 + rows * p + .055), jm, 0)
    base = None
    for wall in "lw":
        k = 0
        s0 = YW if wall == "l" else XL
        while k * p < (1.45 if wall == "l" else .64):
            for r_ in range(rows + 1):
                h = p if r_ < rows else .050
                cz_ = z0 + r_ * p + h / 2
                if rs.rand() < .012:
                    continue
                w = p - .0032
                u = k * p + p / 2 + .004
                if wall == "w" and u + p / 2 > .652:
                    continue
                loc = (XL + th / 2 + rs.normal(0, .00035), YW - u, cz_) if wall == "l" else (XL + u, YW - th / 2 + rs.normal(0, .00035), cz_)
                rot = tuple(rs.normal(0, .0065, 3))
                half = (th / 2, w / 2, (h - .0032) / 2) if wall == "l" else (w / 2, th / 2, (h - .0032) / 2)
                ob = box("tile", [-q for q in half], half, m if r_ < rows else trim, .0014, 2, rot=rot)
                ob.location = loc
            k += 1


# ---------------------------------------------------------------- counter with sink
def counter():
    pt = paint("CABINET", (.50, .475, .37), .34, .9, brush=(1, 1, .12), chips=.55, under=(.17, .19, .15))
    dark = paint("KICK", (.05, .045, .04), .6)
    steel = metal("CHROME_OLD", (.62, .62, .61), .16, .45)
    y0, y1, xf = -.372, YW, -1.415
    box("carcass", (XL, y0, .09), (xf, y1, .872), pt, .002)
    box("kick", (XL, y0, 0), (xf - .06, y1, .09), dark, .002)
    for a, b in ((y0 + .012, y0 + .395), (y0 + .403, y1 - .02)):
        d = box("door", (xf, a, .115), (xf + .019, b, .845), pt, .0035, 3, rot=(0, 0, .004 if a < 0 else -.003))
        box("door_field", (xf + .017, a + .065, .19), (xf + .0215, b - .065, .77), pt, .003, 2)
        yk = b - .035 if a < 0 else a + .035
        lathe("knob", [(.004, 0), (.0045, .010), (.012, .014), (.0145, .021), (.012, .027), (.0, .029)], steel, 28, loc=(xf + .019, yk, .70), rot=(0, math.pi / 2, 0))
    # counter top of old laminate with a metal edge, in four pieces round the basin
    n = NT("LAMINATE")
    sp = n.noise(700, 2, .5)
    c = n.mix(n.rng(sp, .42, .58), (.29, .275, .235), (.20, .185, .155))
    c = n.mix(n.mul(n.rng(n.noise(6, 7, .72, seed=2), .42, .72), .6), c, (.095, .075, .05))
    c = n.mix(n.rng(n.noise(260, 2, .5, stretch=(1, .1, 1), seed=5), .70, .76), c, (.42, .40, .35))
    lam = n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(n.rng(n.noise(8, 7, .7, seed=7), .35, .68), .17, .5), Normal=n.bump(n.noise(500, 2), .00006)))
    bx0, bx1, by0, by1 = -1.925, -1.485, -.285, .145
    for i, (a, b) in enumerate((((XL, y0), (bx0, y1)), ((bx1, y0), (xf + .035, y1)), ((bx0, y0), (bx1, by0)), ((bx0, by1), (bx1, y1)))):
        box(f"top{i}", (a[0], a[1], .874), (b[0], b[1], .914), lam, .001)
    al = metal("EDGE_METAL", (.60, .58, .54), .28, .55, brushed=(1, .02, 1))
    box("top_edge", (xf + .034, y0, .873), (xf + .038, y1, .9155), al, .0012)
    for i in range(3):
        box("top_rib", (xf + .0378, y0, .879 + i * .012), (xf + .0394, y1, .884 + i * .012), al, .0007)
    # basin: enamel, chipped, wet
    en = glaze("BASIN", (.66, .65, .60), .10, dirt=.55)
    P, nn = [], 60
    prof = [(1.10, .0015), (1.095, .008), (1.06, .0115), (1.0, .0095), (.965, -.001), (.945, -.03), (.92, -.11), (.88, -.158), (.78, -.176), (.4, -.181), (.05, -.186)]
    V, F = [], []
    cx, cy, hx, hy = (bx0 + bx1) / 2, (by0 + by1) / 2, (bx1 - bx0) / 2, (by1 - by0) / 2
    for s, z in prof:
        o = rrect(2 * hx * s, 2 * hy * s, .075 * min(1, s), 14)
        V += [(cx + p[0], cy + p[1], .914 + z) for p in o]
    m = 56
    for i in range(len(prof) - 1):
        F += [(i * m + k, (i + 1) * m + k, (i + 1) * m + (k + 1) % m, i * m + (k + 1) % m) for k in range(m)]
    F.append(tuple(range((len(prof) - 1) * m, len(prof) * m)))
    mesh("basin", V, F, en)
    lathe("drain", [(.0, .002), (.018, .002), (.022, .004), (.034, .0045), (.037, .002)], steel, 40, loc=(cx, cy, .7285))
    # tap: old bridge tap from the wall with two cross handles
    for s in (-1, 1):
        y = cy + s * .098
        lathe("tap_rose", [(.0, .012), (.024, .011), (.030, .006), (.031, 0)], steel, 36, loc=(XL + .006, y, 1.085), rot=(0, math.pi / 2, 0))
        tube("tap_arm", [(XL + .01, y, 1.085), (XL + .06, y, 1.085), (XL + .085, y, 1.085)], .0125, steel, 18)
        lathe("tap_body", [(.0, -.022), (.014, -.020), (.0165, -.008), (.0165, .012), (.012, .020), (.009, .034), (.0, .036)], steel, 28, loc=(XL + .085, y, 1.085))
        for a in (0, 1):
            d = np.array([math.cos(a * 1.571 + .3 * s), math.sin(a * 1.571 + .3 * s), 0]) * .026
            c0 = np.array([XL + .085, y, 1.126])
            tube("tap_cross", [c0 - d, c0 - d * .3, c0 + d * .3, c0 + d], [.0062, .0045, .0045, .0062], steel, 12, smooth=3)
    tube("tap_bridge", [(XL + .085, cy - .098, 1.085), (XL + .085, cy + .098, 1.085)], .0095, steel, 16)
    tube("tap_neck", [(XL + .085, cy, 1.085), (XL + .10, cy, 1.10), (XL + .13, cy, 1.155), (XL + .19, cy, 1.175), (XL + .245, cy, 1.155), (XL + .262, cy, 1.105), (XL + .263, cy, 1.09)], .0088, steel, 16, smooth=6)
    # bottle of soap, sponge
    n = NT("SOAP")
    soap = n.surf(n.bsdf(Base_Color=(.42, .52, .16), Roughness=.12, Transmission_Weight=.75, IOR=1.36))
    lathe("soap", [(0, 0), (.026, 0), (.029, .004), (.030, .09), (.027, .125), (.012, .142), (.010, .15), (0, .15)], soap, 36, loc=(-1.955, .19, .916), squash=(.75, 1, 1))
    wh = plastic("WHITE_CAP", (.72, .71, .67), .35)
    lathe("soap_cap", [(0, 0), (.012, 0), (.012, .016), (.006, .020), (.004, .034), (0, .034)], wh, 24, loc=(-1.955, .19, 1.066))
    n = NT("SPONGE")
    sp = n.surf(n.bsdf(Base_Color=n.mix(n.rng(n.noise(40, 4), .4, .7), (.62, .42, .10), (.40, .24, .05)), Roughness=.95, Normal=n.bump(n.vor(420), .0016)))
    s = box("sponge", (-1.475, -.345, .9155), (-1.39, -.295, .9395), sp, .005, 3, rot=(0, 0, .35))
    rag = cloth("DISHCLOTH", (.55, .53, .47), stripes=(.05, .12, (.30, .07, .055), 1), thread=.0016)
    def f(x, y):
        u, v = x, y + .16                                            # hangs over the edge of the counter in front of the basin
        z = np.where(v < 0, 0, 0.0)
        L = .055
        t = np.clip(v / L, 0, 1)
        X = np.where(v < L, v, L + .012 * np.sin(np.clip((v - L) / .012, 0, 1.571)))
        Z = np.where(v < L, .0035 + .002 * np.sin(u * 70), .0035 - .0 - (v - L))
        fold = .008 * np.sin(u * 62 + 1.5 * np.sin(v * 9)) * np.clip((v - L) / .08, 0, 1)
        return X + fold + .012 * np.clip((v - L) / .1, 0, 1) * 0, u * (1 - .12 * np.clip((v - L) / .25, 0, 1)), Z
    ob = sheet("dishcloth", .22, .40, rag, 60, 90, f, loc=(xf - .012, -.02, .9155), thick=.0016)
    return steel


def dishes(steel):
    """wire rack with plates, a pan and glasses in the corner"""
    wire = metal("RACK_WIRE", (.62, .62, .60), .22, .4)
    x0, x1, y0, y1, z = -1.90, -1.50, .175, .425, .926
    parts = []
    for zz, g in ((z + .012, 0), (z + .115, .012)):
        o = [(p[0], p[1], zz) for p in rrect(x1 - x0 + 2 * g, y1 - y0 + 2 * g, .03, 6, (x0 + x1) / 2, (y0 + y1) / 2)]
        parts.append(sweep(o + o[:1], .0026, 8))
    for k in range(17):
        x = x0 + .015 + k * (x1 - x0 - .03) / 16
        parts.append(sweep(smoothpath([(x, y0 - .012, z + .115), (x, y0 - .004, z + .05), (x, y0 + .006, z + .012), (x, (y0 + y1) / 2, z + .009), (x, y1 - .006, z + .012), (x, y1 + .004, z + .05), (x, y1 + .012, z + .115)], 4), .0016, 6))
    for k in range(9):
        x = x0 + .03 + k * .026
        for yy in (y0 + .07, y0 + .15):
            parts.append(sweep(smoothpath([(x, yy - .03, z + .012), (x, yy - .012, z + .085), (x, yy, z + .098), (x, yy + .012, z + .085), (x, yy + .03, z + .012)], 4), .0015, 6))
    V, F = join(parts)
    mesh("rack", V, F, wire)
    tray = plastic("TRAY", (.34, .33, .29), .35)
    plate("rack_tray", rrect(.44, .285, .03, 6, (x0 + x1) / 2, (y0 + y1) / 2), .005, tray, loc=(0, 0, .9155))
    cols = [(.66, .64, .58), (.62, .60, .52), (.20, .27, .30), (.68, .66, .60), (.60, .50, .36)]
    rs = np.random.RandomState(3)
    def dish(R, h):
        return [(0, .004), (R * .55, .004), (R * .62, .006), (R * .86, h * .72), (R, h), (R + .0015, h + .0015), (R - .001, h + .003), (R * .85, h * .72 + .004), (R * .60, .009), (0, .008)]
    for k in range(5):
        x = x0 + .042 + k * .026
        R = (.128, .128, .105, .128, .098)[k]
        m = glaze(f"DISH{k}", cols[k], .10, speck=.5 if k == 4 else 0, dirt=.05)
        lathe("dish", dish(R, .018), m, 72, loc=(x, y0 + .125 + rs.normal(0, .004), z + .016 + R), rot=(0, math.pi / 2 - .10 + rs.normal(0, .03), rs.normal(0, .02)))
    bowl = glaze("BOWL", (.17, .24, .27), .10, speck=.6)
    lathe("bowl", [(0, .0), (.030, .0), (.032, .005), (.055, .022), (.072, .050), (.075, .062), (.0735, .063), (.069, .050), (.052, .025), (.028, .010), (0, .009)], bowl, 64, loc=(-1.60, .25, z + .082), rot=(2.75, .20, .3))
    gl = thin_glass("RACK_GLASS", smear=.10)
    for (x, y, a) in ((-1.545, .37, 2.98), (-1.62, .385, 3.05)):
        lathe("glass_r", [(0, .0), (.028, 0), (.031, .003), (.036, .115), (.0372, .1155), (.0355, .1155), (.0298, .010), (0, .009)], gl, 48, loc=(x, y, z + .127), rot=(a, .05, 0))
    # a pan leans behind, a wooden spoon and forks stand in a tin
    tin = metal("TIN", (.58, .57, .54), .3, .6, brushed=(1, 1, .03))
    lathe("tin", [(0, 0), (.038, 0), (.038, .11), (.0392, .1105), (.0372, .1105), (.0365, .003), (0, .003)], tin, 48, loc=(-1.455, .395, .9155))
    wood = woodmat("SPOONWOOD", (.30, .17, .08))
    for k in range(6):
        a, b = rs.uniform(0, 6.28), rs.uniform(.12, .30)
        d = np.array([math.cos(a) * b, math.sin(a) * b, 1])
        p0 = np.array([-1.455, .395, .92]) - np.array([d[0], d[1], 0]) * .05
        L = rs.uniform(.17, .25)
        if k < 3:
            tube("spoon", [p0, p0 + d * L * .8, p0 + d * L * .87, p0 + d * L * .94, p0 + d * L], [.005, .0048, .012, .021, .010], wood, 14, smooth=5, flat=(1, .45))
        else:
            tube("cutlery", [p0, p0 + d * L * .7, p0 + d * L * .8, p0 + d * L * .88], [.0045, .003, .008, .003], steel, 10, smooth=5, flat=(1, .35))


def woodmat(name, col=(.26, .13, .055), rough=.5, scale=1, axis=2):
    n = NT(name)
    st = [30 * scale, 30 * scale, 30 * scale]
    st[axis] = 1.6 * scale
    g = n.noise(1, 5, .65, v=n.map(n.obj(), st), dist=.6)
    f = n.noise(8, 3, .6, v=n.map(n.obj(), st), seed=3)
    c = n.mix(n.rng(g, .32, .68), [x * .55 for x in col], [min(1, x * 1.25) for x in col])
    c = n.mix(n.mul(n.rng(f, .5, .7), .35), c, [x * .35 for x in col])
    return n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(g, rough - .1, rough + .12), Normal=n.bump(f, .0002)))


def glass(name, col=(1, 1, 1), rough=0.0, ior=1.5):
    """clear glass that lets lamp light through (no black shadows without caustics)"""
    n = NT(name)
    g = n.sh("BsdfGlass", Color=col, Roughness=rough, IOR=ior)
    t = n.sh("BsdfTransparent", Color=[x * .92 for x in col])
    lp = n.new("LightPath")
    return n.surf(n.mixs(n.m1("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), g, t))


def thin_glass(name, tint=(.93, .95, .94), smear=.06):
    """thin-walled glassware: nothing bends, it only mirrors at the edges and carries a little dust and lime"""
    n = NT(name)
    fr = n.new("LayerWeight", {"Blend": .32}).outputs["Fresnel"]
    d = n.mul(n.rng(n.noise(45, 5, .7), .35, .8), smear)
    a = n.mixs(n.m1("MINIMUM", n.mul(fr, .9), 1), n.sh("BsdfTransparent", Color=tint), n.sh("BsdfGlossy", Color=(1, 1, 1), Roughness=.03))
    s = n.mixs(d, a, n.adds(n.sh("BsdfDiffuse", Color=(.7, .7, .68)), n.sh("BsdfTranslucent", Color=(.5, .5, .48))))
    lp = n.new("LightPath")
    return n.surf(n.mixs(lp.outputs["Is Shadow Ray"], s, n.sh("BsdfTransparent", Color=(.86, .88, .87))))


# ---------------------------------------------------------------- shelf on the left wall
def shelf():
    w = woodmat("SHELFWOOD", (.20, .105, .05), .5, axis=1)
    ir = metal("BRACKET", (.09, .085, .08), .5, .5)
    rs = np.random.RandomState(12)
    gl = thin_glass("JAR_GLASS", smear=.08)
    for z in (1.445, 1.735):
        box("shelf", (XL + .001, -.31, z), (XL + .165, .40, z + .021), w, .0025, rot=(0, .006, 0))
        for y in (-.22, .31):
            tube("bracket", [(XL + .008, y, z - .10), (XL + .008, y, z - .006), (XL + .14, y, z - .004)], .0055, ir, 8, smooth=4, flat=(1.6, .6))
    from random import Random
    y = -.285
    k = 0
    fills = [(.30, .13, .035), (.62, .60, .56), (.32, .045, .015), (.075, .085, .03), (.36, .055, .02), (.10, .12, .05), (.50, .27, .03), (.62, .61, .58)]
    lab = NT("LABELS")
    lm = lab.surf(lab.bsdf(Base_Color=lab.img("labels.png"), Roughness=.6))
    cap = [metal("CAP_A", (.10, .10, .10), .4), metal("CAP_B", (.45, .36, .16), .35), plastic("CAP_C", (.40, .06, .04), .4)]
    while y < .36:
        r = rs.choice([.021, .024, .032])
        h = rs.uniform(.082, .10) if r < .03 else rs.uniform(.12, .16)
        y += r + .003 + rs.exponential(.004)
        if y + r > .39:
            break
        x = XL + .05 + r + rs.uniform(0, .025)
        z = 1.4665
        lathe("jar", [(0, 0), (r * .9, 0), (r, .003), (r, h * .80), (r * .72, h * .9), (r * .72, h), (r * .66, h), (r * .66, h * .89), (r * .93, h * .79), (r * .93, .004), (0, .004)], gl, 40, loc=(x, y, z))
        fm = NT(f"FILL{k}")
        c = fills[k % 8]
        fm = fm.surf(fm.bsdf(Base_Color=fm.mix(fm.rng(fm.vor(900), .1, .6), [q * .4 for q in c], c), Roughness=.9, Normal=fm.bump(fm.vor(900), .0012)))
        lv = rs.uniform(.2, .72) * h
        lathe("spice", [(0, .0045), (r * .915, .0045), (r * .915, lv), (r * .4, lv + .004), (0, lv + .002)], fm, 32, loc=(x, y, z))
        lathe("cap", [(0, .018), (r * .76, .018), (r * .80, .016), (r * .80, 0), (r * .74, 0)], cap[rs.randint(3)], 32, loc=(x, y, z + h * .90))
        a = np.linspace(-1.15, 1.15, 15) + rs.uniform(-.5, .5)
        zz = (h * .18, h * .62)
        V = [(r * 1.008 * math.cos(q), r * 1.008 * math.sin(q), b) for b in zz for q in a]
        F = [(i, i + 1, 16 + i, 15 + i) for i in range(14)]
        uv = [((k % 8 + (i / 14)) / 8, b) for b in (0, 1) for i in range(15)]
        mesh("label", V, F, lm, uv=uv, loc=(x, y, z))
        y += r
        k += 1
    # glasses and two bowls above
    y = -.27
    ed = NT("GLASS_EDGE")                                                # painted light: no real light finds a way to these glasses between wall and cupboard
    gu, gv, _ = ed.sep(ed.uv())
    fade = ed.mul(ed.mul(ed.rng(gv, .02, .30), ed.rng(gv, 1.0, .93)), ed.mul(ed.rng(gu, 0, .35), ed.rng(gu, 1, .8)))
    lp = ed.new("LightPath")
    em = ed.surf(ed.mixs(ed.mul(fade, lp.outputs["Is Camera Ray"]), ed.sh("BsdfTransparent"), ed.sh("Emission", Color=(1.0, .72, .42), Strength=.085)))
    em.cycles.emission_sampling = "NONE"
    for k in range(5):
        r = .033
        y += r + .008 + rs.exponential(.006)
        h, x = .10 + .02 * (k % 2), XL + .06 + rs.uniform(0, .04)
        # small steps beside every corner keep the smooth normals of the walls upright, otherwise the wall turns into a mirror
        lathe("glass_s", [(0, .0), (r * .80, 0), (r * .85, .001), (r * .86, .004), (r * .865, .008), (r * .995, h - .004), (r, h - .001), (r * .985, h), (r * .97, h - .001), (r * .965, h - .004), (r * .835, .012), (r * .82, .009), (r * .78, .008), (0, .007)], gl, 64, loc=(x, y, 1.757))
        a = np.radians(np.linspace(29, 52, 7))                           # the edge on the side of the lamp, seen from the place of the camera at 9.45
        zz = np.linspace(.006, h - .002, 9)
        V = [((r * (.86 + .14 * z / h) + .0004) * math.cos(q), (r * (.86 + .14 * z / h) + .0004) * math.sin(q), z) for z in zz for q in a]
        F = [(m * 7 + i, m * 7 + i + 1, m * 7 + i + 8, m * 7 + i + 7) for m in range(8) for i in range(6)]
        mesh("glass_edge", V, F, em, True, uv=[(i / 6, m / 8) for m in range(9) for i in range(7)], loc=(x, y, 1.757))
        y += r
    b = glaze("BOWL2", (.56, .52, .42), .14, speck=.7)
    for k in range(3):
        lathe("bowl_s", [(0, .0), (.030, .0), (.032, .005), (.056, .022), (.074, .050), (.077, .058), (.0755, .059), (.071, .050), (.053, .025), (.028, .010), (0, .009)], b, 56, loc=(XL + .088, .255 + rs.normal(0, .002), 1.757 + k * .017), rot=(rs.normal(0, .02), rs.normal(0, .02), 0))
    tm = paint("TEA_TIN", (.10, .16, .15), .3, .8, chips=.6, under=(.5, .48, .44))
    box("tea_tin", (XL + .03, .345, 1.757), (XL + .10, .392, 1.865), tm, .004)


# ---------------------------------------------------------------- stove, hood, kettle
def stove():
    en = glaze("STOVE", (.62, .60, .53), .14, dirt=.8)
    dk = paint("STOVE_DARK", (.028, .027, .026), .35, .6)
    iron = metal("GRATE", (.035, .034, .033), .55, .5)
    ch = bpy.data.materials["CHROME_OLD"]
    y0, y1, xf = -.985, -.385, -1.40
    box("stove_body", (XL + .01, y0, .06), (xf, y1, .885), en, .006, 3)
    box("stove_top", (XL + .01, y0 - .002, .885), (xf + .012, y1 + .002, .905), en, .007, 3)
    box("stove_well", (XL + .09, y0 + .035, .9045), (xf - .035, y1 - .035, .9062), dk, .001)
    box("stove_back", (XL + .01, y0, .90), (XL + .055, y1, 1.06), en, .008, 3)
    box("oven_door", (xf, y0 + .012, .215), (xf + .026, y1 - .012, .735), en, .008, 3)
    g = NT("OVEN_WINDOW")
    gm = g.surf(g.bsdf(Base_Color=(.008, .008, .008), Roughness=g.mixf(g.rng(g.noise(9, 6, .7), .35, .7), .05, .3)))
    box("oven_window", (xf + .0255, y0 + .12, .34), (xf + .0285, y1 - .12, .60), gm, .001)
    box("drawer", (xf, y0 + .012, .075), (xf + .022, y1 - .012, .205), en, .007, 3)
    for z, xx in ((.700, .062), (.178, .045)):
        tube("handle", [(xf + .02, y0 + .07, z), (xf + xx, y0 + .075, z), (xf + xx + .003, (y0 + y1) / 2, z), (xf + xx, y1 - .075, z), (xf + .02, y1 - .07, z)], .0085, ch, 14, smooth=5)
    box("panel", (xf - .004, y0 + .004, .752), (xf + .016, y1 - .004, .878), en, .006, 3, rot=(0, -.10, 0))
    kn = plastic("KNOB", (.045, .043, .042), .3)
    red = emit("KNOB_MARK", (.55, .05, .03), .12)
    for k in range(5):
        y = y0 + .075 + k * .1125
        o = lathe("stove_knob", [(0, .027), (.013, .027), (.0165, .024), (.0175, .008), (.0225, .005), (.0235, 0)], kn, 32, loc=(xf + .0165, y, .815), rot=(0, math.pi / 2 - .10, 0))
        box("knob_grip", (-.0035, -.0175, .02), (.0035, .0175, .0345), kn, .002, 2, parent=o, rot=(0, 0, (.1, 1.6, -.05, 0, .06)[k]))
    for bx in (-1.83, -1.555):
        for by in (-.835, -.535):
            lathe("burner", [(0, .016), (.030, .016), (.034, .013), (.034, .008), (.047, .006), (.050, 0)], iron, 40, loc=(bx, by, .906))
            parts = []
            s = .125
            o = [(p[0], p[1], .934) for p in rrect(2 * s, 2 * s * 1.05, .02, 4)]
            parts.append(sweep(o + o[:1], .0048, 8))
            for a in range(4):
                d = np.array([math.cos(a * 1.571), math.sin(a * 1.571), 0])
                parts.append(sweep([d * .024 + (0, 0, .936), d * .06 + (0, 0, .937), d * s + (0, 0, .934)], .0045, 8))
                e = np.array([math.cos(a * 1.571 + .785), math.sin(a * 1.571 + .785), 0]) * s * 1.38
                parts.append(sweep([e + (0, 0, .934), e * 1.01 + (0, 0, .908)], .0045, 8))
            V, F = join(parts)
            mesh("grate", V, F, iron, loc=(bx, by, 0))
    # kettle: dented aluminium with a black handle
    al = metal("KETTLE", (.60, .59, .57), .20, .75)
    k = lathe("kettle", [(0, 0), (.088, 0), (.097, .006), (.102, .03), (.098, .065), (.080, .10), (.052, .122), (.036, .128), (.034, .130), (.033, .127)], al, 80, loc=(-1.57, -.515, .9395), wob=.004)
    rough_up(k, .0016, 22, 2, 3)
    lathe("kettle_lid", [(.036, 0), (.034, .006), (.018, .012), (.006, .013), (.006, .018), (.012, .024), (.010, .032), (0, .034)], al, 48, loc=(-1.57, -.515, 1.068))
    a = 2.4
    d = np.array([math.cos(a), math.sin(a), 0])
    c0 = np.array([-1.57, -.515, .9395])
    tube("kettle_spout", [c0 + d * .078 + (0, 0, .055), c0 + d * .118 + (0, 0, .075), c0 + d * .140 + (0, 0, .108), c0 + d * .160 + (0, 0, .122)], [.020, .015, .0115, .0105], al, 20, smooth=6)
    e = np.array([-d[1], d[0], 0]) * 0 + d
    tube("kettle_handle", [c0 + e * .064 + (0, 0, .115), c0 + e * .070 + (0, 0, .165), c0 + e * .040 + (0, 0, .200), c0 - e * .040 + (0, 0, .200), c0 - e * .070 + (0, 0, .165), c0 - e * .064 + (0, 0, .115)], [.003, .0035, .0085, .0085, .0035, .003], kn, 14, smooth=8)
    # hood
    hd = glaze("HOOD", (.52, .50, .44), .22, dirt=1.0)
    V = [(XL, y0, 1.50), (-1.56, y0, 1.50), (-1.56, y0, 1.55), (-1.70, y0, 1.63), (XL, y0, 1.63)]
    V += [(p[0], y1, p[2]) for p in V]
    F = [(0, 1, 2, 3, 4)[::-1], (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
    F = [f if i != 2 else f for i, f in enumerate(F)]
    bevel(mesh("hood", V, F[:2] + F[3:], hd), .004)               # open below
    # its lamp: a tube behind frosted glass that hangs 3 cm below the lip, otherwise the low camera never sees that it is on
    n = NT("HOOD_LENS")
    _, gy, gz = n.sep(n.new("NewGeometry").outputs["Position"])
    along = n.mul(n.rng(gy, -.755, -.66), n.rng(gy, -.445, -.54))        # the tube is shorter than its glass: the ends are darker
    high = n.mul(n.rng(gz, 1.462, 1.480), n.rng(gz, 1.506, 1.490))
    n.surf(n.sh("Emission", Color=(1.0, .68, .36), Strength=n.mixf(n.mul(along, high), .22, .75)))
    n.m.cycles.emission_sampling = "FRONT_BACK"
    box("hood_lens", (-1.72, -.755, 1.470), (-1.625, -.445, 1.506), n.m, .006, 3)
    for y in (-.763, -.437):
        box("hood_lens_cap", (-1.725, y - .008, 1.467), (-1.620, y + .008, 1.512), ch, .003, 2)
    pt = bpy.data.materials["CABINET"]
    box("cab_over", (XL, y0, 1.64), (-1.69, y1, 2.28), pt, .003)
    for a, b in ((y0 + .006, -.688), (-.682, y1 - .006)):
        box("cab_over_door", (-1.69, a, 1.65), (-1.671, b, 2.27), pt, .0035, 3)


def fridge():
    n = NT("FRIDGE")
    c = n.mix(n.rng(n.noise(3, 5, .6), .3, .7), (.60, .575, .49), (.67, .65, .57))
    c = n.mix(n.mul(n.rng(n.noise(11, 7, .72, seed=3), .52, .78), .4), c, (.30, .23, .14))
    fm = n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(n.rng(n.noise(6, 6, .7, seed=4), .35, .7), .22, .46), Normal=n.bump(n.noise(330, 3, .55), .00035)))
    ru = plastic("SEAL", (.05, .048, .045), .7)
    ch = bpy.data.materials["CHROME_OLD"]
    y0, y1, xf = -1.70, -1.02, -1.385
    box("fr_body", (XL + .02, y0, .05), (xf, y1, 1.64), fm, .012, 3)
    box("fr_seal", (xf - .001, y0 + .012, .11), (xf + .012, y1 - .012, 1.63), ru, .002)
    for a, b in ((.10, 1.085), (1.097, 1.645)):
        box("fr_door", (xf + .010, y0, a), (xf + .070, y1, b), fm, .022, 5)
    for z0, z1 in ((.76, 1.04), (1.14, 1.36)):
        tube("fr_handle", [(xf + .066, y1 - .055, z0), (xf + .098, y1 - .055, z0 + .02), (xf + .10, y1 - .055, (z0 + z1) / 2), (xf + .098, y1 - .055, z1 - .02), (xf + .066, y1 - .055, z1)], .010, ch, 14, smooth=6, flat=(1.5, .8))
    # notes with magnets on the doors
    X = xf + .0712
    rs = np.random.RandomState(6)
    def paper(tex, w, h, y, z, r, curl=.02):
        m = NT("PAPER_" + tex)
        im = m.img(tex + ".png")
        d = m.sh("BsdfDiffuse", Color=im, Roughness=.6)
        pm = m.surf(m.mixs(.2, d, m.sh("BsdfTranslucent", Color=im)))
        f = lambda x, yy: .0007 + curl * np.clip((-yy / h + .1), 0, 1) ** 2 * (1 + .6 * np.sin(x / w * 3 + 1)) * .6 + .0012 * (1 + np.sin(x * 60 + yy * 30))
        o = empty("note", (X, y, z), (0, 0, 0))
        o.rotation_mode = "XYZ"
        o.matrix_world = Matrix.Translation((X, y, z)) @ Matrix.Rotation(r, 4, "X") @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        s = sheet(tex, w, h, pm, 24, 24, f, parent=o)
        return o, h
    mags = [plastic("MAG_A", (.42, .06, .05), .3), plastic("MAG_B", (.05, .16, .26), .3), plastic("MAG_C", (.55, .42, .08), .3), metal("MAG_D", (.5, .5, .5), .3)]
    for k, (tex, w, h, y, z, r) in enumerate((("note_list", .100, .145, -1.18, .90, .04), ("note_pink", .076, .076, -1.40, 1.30, -.09), ("menu", .105, .207, -1.56, .84, .03), ("drawing", .215, .162, -1.37, .70, -.03), ("note_pink", .076, .076, -1.12, 1.50, .06))):
        o, hh = paper(tex, w, h, y, z, r)
        lathe("magnet", [(0, .006), (.010, .006), (.0125, .003), (.0125, 0)], mags[k % 4], 28, parent=o, loc=(rs.uniform(-.01, .01), hh / 2 - .014, .001))
    # on top: a basket, a cereal box
    n = NT("BASKET")
    wv = n.m1("SINE", n.mul(n.sep(n.obj())[2], 420))
    bm = n.surf(n.bsdf(Base_Color=n.mix(n.noise(60, 4), (.22, .13, .06), (.09, .05, .022)), Roughness=.7, Normal=n.bump(n.mul(wv, n.m1("SINE", n.mul(n.sep(n.obj())[1], 260))), .002)))
    lathe("basket", [(0, 0), (.12, 0), (.15, .10), (.155, .13), (.148, .13), (.115, .01), (0, .01)], bm, 48, loc=(-1.68, -1.30, 1.642), squash=(.9, 1.1, 1))
    cb = paint("CEREAL", (.38, .17, .05), .4, .3)
    box("cereal", (-1.80, -1.62, 1.642), (-1.735, -1.44, 1.93), cb, .001, rot=(0, 0, .12))


# ---------------------------------------------------------------- radiator, sockets, clock
def radiator():
    p = paint("RADIATOR", (.50, .485, .40), .38, .9, chips=.9, under=(.12, .055, .028), peel=.0002)
    parts = []
    z0, z1 = .095, .60
    for i in range(18):
        x = -.36 + i * .0635
        for j, y in enumerate((.300, .352, .404)):
            parts.append(sweep(smoothpath([(x, y, z0 + .02), (x, y, z0 + .05), (x, y, (z0 + z1) / 2), (x, y, z1 - .05), (x, y, z1 - .02)], 3), [.026] * 2 + [.0205] * 9 + [.026] * 2, 14, flat=(.80, .95)))
        for z, r in ((z0 + .025, .030), (z1 - .025, .032)):
            q = smoothpath([(x, .272, z), (x, .30, z), (x, .352, z + (.006 if z > .3 else 0)), (x, .404, z), (x, .432, z)], 4)
            parts.append(sweep(q, np.r_[.012, np.full(len(q) - 2, r), .012], 14, flat=(.80, 1.0)))
    for z in (z0 + .025, z1 - .025):
        parts.append(sweep([(-.36, .352, z), (.75, .352, z)], .019, 16))
    for x in (-.36, .72):
        for y in (.300, .404):
            parts.append(sweep([(x, y, z0 + .02), (x, y, .04), (x, y - .004, 0)], [.018, .014, .021], 12))
    V, F = join(parts)
    mesh("radiator", V, F, p)
    tube("rad_pipe", [(.75, .352, z0 + .025), (.80, .352, z0 + .025), (.835, .352, z0 + .025), (.845, .352, .09), (.845, .352, 0)], .014, p, 16, smooth=5)
    br = metal("BRASS_OLD", (.40, .27, .10), .35, .6)
    lathe("rad_valve", [(0, 0), (.017, .0), (.019, .012), (.014, .03), (.008, .04), (.008, .055), (.026, .058), (.028, .066), (.024, .074), (0, .076)], br, 32, loc=(.812, .352, z0 + .03))


def outlet(loc, plugs=True):
    pl = plastic("PLATE_IVORY", (.56, .50, .36), .35, .7)
    dk = plastic("PLUG_BLACK", (.030, .029, .028), .45)
    wh = plastic("PLUG_WHITE", (.60, .59, .55), .4)
    x, y, z = loc
    box("sock_plate", (x - .036, y - .006, z - .058), (x + .036, y, z + .058), pl, .003, 3)
    if not plugs:
        return
    # an adapter with six holes, five of them used
    box("sock_six", (x - .055, y - .038, z - .046), (x + .055, y - .0055, z + .050), wh, .006, 3, rot=(0, .03, 0))
    rs = np.random.RandomState(4)
    ends = [(-.045, -.31, .02), (.09, -.42, -.03), (.01, -.36, -.05), (-.02, -.5, -.02)]
    for k, (dx, dz) in enumerate(((-.030, .025), (.004, .027), (.034, .022), (-.028, -.018), (.031, -.020))):
        m = dk if k % 2 else wh
        d = .045 if k == 2 else .024
        box("plug", (x + dx - .013, y - .038 - d, z + dz - .015), (x + dx + .013, y - .037, z + dz + .015), m, .004, 3, rot=(rs.normal(0, .06), rs.normal(0, .06), 0))
    return (x, y - .06, z)


def clock(loc):
    rim = plastic("CLOCK_RIM", (.055, .075, .070), .28, .5)
    fc = NT("CLOCK_FACE")
    x, y, z = fc.sep(fc.obj())
    v = fc.comb(fc.add(fc.m1("DIVIDE", x, .252), .5), fc.add(fc.m1("DIVIDE", y, .252), .5), 0)
    fm = fc.surf(fc.bsdf(Base_Color=fc.img("clock.png", v, ext="EXTEND"), Roughness=.6))
    o = empty("CLOCK", loc, (math.pi / 2, .02, 0))
    lathe("clock_face", [(.126, .012), (0, .012)], fm, 64, parent=o)
    lathe("clock_rim", [(.122, .0125), (.124, .030), (.130, .034), (.138, .030), (.141, .018), (.140, 0)], rim, 72, parent=o)
    bk = plastic("HAND", (.012, .012, .012), .5)
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(.02, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X")
    on = lambda zz, a: lambda t: M @ Matrix.Translation(Vector((0, 0, zz))) @ Matrix.Rotation(a(t), 4, "Z")

    def tick(t):                                                       # a cheap quartz clock: one step a second, the hand swings a little when it stops
        n = math.floor(t + .37)
        x = t + .37 - n
        return -.6 - (n - 7 + min(x / .035, 1) + (.16 * math.exp(-x / .035) * math.sin((x - .035) * 95) if x > .035 else 0) - 1) * math.pi / 30
    for a, L, w, zz in ((lambda t: -(10 + 47 / 60 + t / 3600) * math.pi / 6, .066, .0055, .0155), (lambda t: -(47 + t / 60) * math.pi / 30, .100, .0036, .017)):
        move.obj(plate("hand", [(-w, -.02), (w, -.02), (w * .5, L), (-w * .5, L)], .0008, bk, parent=o, bev=0), on(zz, a))
    plate("second", [(-.0008, -.03), (.0008, -.03), (.0005, .108), (-.0005, .108)], .0004, plastic("HAND_RED", (.45, .04, .02), .4), parent=o, bev=0)
    move.obj(bpy.data.objects["second"], on(.019, tick))
    lathe("clock_pin", [(0, .0215), (.003, .021), (.0035, .014)], bk, 16, parent=o)
    n = NT("CLOCK_GLASS")
    fr = n.new("Fresnel", {"IOR": 1.5}).outputs[0]
    gm = n.surf(n.mixs(fr, n.sh("BsdfTransparent"), n.sh("BsdfGlossy", Roughness=.03, Color=(1, 1, 1))))
    lathe("clock_glass", [(.1235, .024), (.110, .0265), (.06, .030), (0, .031)], gm, 64, parent=o)


def hall():
    """a small lamp on a cupboard in the dark part of the room behind her: never in the picture itself, only as a mirror image in the
    screen (left half of the clip at 5 s) and in the window. The table lamp stands behind the plane of the screen and cannot be mirrored in it."""
    x, y, z = -1.50, -2.75, 1.75
    n = NT("HALL_SHADE")
    zz = n.sep(n.obj())[2]
    # in the window (from 8.3 s on, the screen is shut then) the wavy old glass bends the hard edge of the shade into a torn patch: there it is a soft glow without an edge, and darker
    soft = n.new("Value")
    move.num(soft.outputs[0], "default_value", lambda t: float(np.interp(t, [8.3, 8.8], [0, 1])))
    k = float(os.environ.get("KITCHEN_HALL", .5))
    side = n.rng(n.new("LayerWeight").outputs["Facing"], .72, .05)
    ends = n.mul(n.rng(zz, .0, .06), n.rng(zz, .15, .09))
    m = n.surf(n.sh("Emission", Color=(1.0, .55, .24), Strength=n.mul(n.rng(zz, -.02, .17, 4.2, 2.2), n.mixf(soft.outputs[0], 1, n.mul(n.mul(side, ends), k)))))
    m.cycles.emission_sampling = "FRONT_BACK"
    lathe("hall_lamp", [(.115, 0), (.078, .15)], m, 40, loc=(x, y, z - .075))
    L = bpy.data.lights.new("HALL_LIGHT", "POINT")
    L.energy, L.color, L.shadow_soft_size = 30, (1.0, .74, .50), .16
    o = bpy.data.objects.new("HALL_LIGHT", L)
    link(o)
    o.location = (x + .05, y + .02, z + .12)
    o.visible_glossy = o.visible_transmission = o.visible_camera = False
    w = woodmat("CUPBOARD", (.10, .05, .022))
    box("cupboard", (XL + .01, -3.15, 0), (-1.32, -2.35, 1.46), w, .006)
    lathe("hall_foot", [(0, 0), (.05, 0), (.045, .02), (.012, .05), (.010, .22), (0, .22)], w, 24, loc=(x, y, 1.462))
    box("hall_back", (-2, -5.9, 0), (1, -5.8, CEIL), bpy.data.materials["WALL"], 0)


def right_side():
    """what is left dark: calendar, switch, coat on a hook, broom"""
    m = NT("CALENDAR")
    cm = m.surf(m.bsdf(Base_Color=m.img("calendar.png"), Roughness=.55))
    sheet("calendar", .23, .305, cm, 12, 20, lambda x, y: .002 + .010 * np.clip(-y / .3 + .1, 0, 1) ** 2, loc=(1.42, YW, 1.52), rot=(math.pi / 2, .012, 0))
    outlet((1.24, YW, 1.22), False)
    box("switch", (1.234, YW - .013, 1.212), (1.246, YW - .005, 1.232), bpy.data.materials["PLATE_IVORY"], .001, rot=(.4, 0, 0))
    wd = woodmat("BROOMSTICK", (.33, .16, .055), .45)
    tube("broom", [(1.72, YW - .11, .22), (1.78, YW - .06, .9), (1.84, YW - .013, 1.52)], .0115, wd, 14)
    st = NT("STRAW")
    sm = st.surf(st.bsdf(Base_Color=st.mix(st.noise(300, 2, stretch=(1, 1, .05)), (.36, .24, .09), (.15, .09, .03)), Roughness=.8))
    rs = np.random.RandomState(3)
    parts = []
    for k in range(420):
        a, b = rs.uniform(-1, 1), rs.uniform(-1, 1)
        parts.append(sweep([(1.72 + a * .02, YW - .11 + b * .012, .24), (1.71 + a * .06, YW - .125 + b * .022, .12), (1.70 + a * .135 + rs.normal(0, .006), YW - .14 + b * .03, .002 + rs.uniform(0, .02))], .0011, 4, False))
    V, F = join(parts)
    mesh("broom_straw", V, F, sm)


def build():
    shell()
    tiles()
    steel = counter()
    dishes(steel)
    shelf()
    stove()
    fridge()
    radiator()
    clock((-1.18, YW - .001, 1.90))
    outlet((-1.24, YW, 1.10))
    hall()
    right_side()
