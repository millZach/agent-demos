"""Two old double-hung windows side by side, rain on the glass, and what is outside: fire escape, wet brick, lit windows, far lights."""
import math
import os

import numpy as np

from common import move
from kitchen.kit import *
from kitchen.room import TRIM, YW, glass

UNITS = ((-.752, -.045), (.045, .752))
Z0, ZM, Z1 = .952, 1.522, 2.10


def pane_mat():
    """thin old glass: slightly wavy mirror, dirt in the corners, breath of the room on the lower edge"""
    n = NT("PANE")
    o = n.obj()
    x, y, z = n.sep(o)
    wav = n.bump(n.add(n.mul(n.noise(5, 2, .4, stretch=(1, 1, .5)), 1), n.mul(n.noise(24, 2, .4, seed=3), .08)), .0022)
    fr = n.new("Fresnel", {"IOR": 1.5, "Normal": wav}).outputs[0]
    fr = n.m1("MINIMUM", n.mul(fr, 1.85), 1)
    clear = n.mixs(fr, n.sh("BsdfTransparent", Color=(.95, .97, .96)), n.sh("BsdfGlossy", Color=(1, 1, 1), Roughness=.012, Normal=wav))
    # u, v = distance to the edges of the pane, stored in the uv map in metres
    u, v, _ = n.sep(n.uv())
    dirt = n.mul(n.rng(n.noise(30, 6, .7, seed=5), .35, .8), n.add(n.rng(u, .05, 0), .10))
    streak = n.mul(n.rng(n.noise(60, 4, .6, stretch=(1, 1, .04), seed=7), .55, .8), .10)
    dust = n.m1("MINIMUM", n.add(n.mul(dirt, .22), n.mul(streak, .5)), .3)
    d = n.mixs(dust, clear, n.adds(n.sh("BsdfDiffuse", Color=(.20, .19, .17)), n.sh("BsdfTranslucent", Color=(.20, .20, .20))))
    fogh = n.add(n.mul(n.noise(7, 5, .6, seed=9), .16), n.mul(n.rng(u, .16, 0), .13))
    fog = n.rng(n.m1("SUBTRACT", fogh, v), -.02, .085)
    grain = n.vor(900, None, "F1")
    runs = n.rng(n.noise(120, 3, .6, stretch=(1, 1, .06), seed=13), .60, .66, 1, .1)
    fog = n.mul(n.mul(fog, n.rng(grain, .15, .55, .55, 1)), runs)
    mist = n.adds(n.sh("BsdfRefraction", Color=(.55, .56, .56), Roughness=.42, IOR=1.15), n.sh("BsdfDiffuse", Color=(.10, .10, .10)))
    s = n.mixs(n.mul(fog, .72), d, mist)
    lp = n.new("LightPath")
    return n.surf(n.mixs(lp.outputs["Is Shadow Ray"], s, n.sh("BsdfTransparent", Color=(.86, .88, .87))))


def pane(name, x0, x1, z0, z1, y, mat):
    k = 40
    X, Z = np.meshgrid(np.linspace(x0, x1, k), np.linspace(z0, z1, k))
    V = np.stack([X, np.full_like(X, y), Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(k - 1), indexing="ij")
    q = (i * k + j).ravel()
    F = np.stack([q, q + 1, q + k + 1, q + k], -1)
    u = np.minimum(X - x0, x1 - X).ravel()
    return mesh(name, V, F, mat, True, uv=np.c_[u, (Z - z0).ravel()])


LANES = []                                                              # lanes of the drops: filled by drops(), used by runners()


def lens_(R, el, seg=16):
    """one drop, its middle in the origin, cap towards +y"""
    rho, hh = np.array([1.0, .94, .78, .52, .24]), np.array([.0, .30, .66, .90, .99])
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    sag = np.where(s > 0, 1 + .5 * (el - 1), 1.0) * math.sqrt(el)
    V = np.stack([R * rho[:, None] * c, R * .46 * hh[:, None] * (1 - .22 * s * rho[:, None]), R * rho[:, None] * s * sag], -1).reshape(-1, 3)
    V = np.vstack([V, [[0, R * .46, 0], [0, 0, 0]]])
    k, k1 = np.arange(seg), (np.arange(seg) + 1) % seg
    T = [np.stack([r * seg + p, r * seg + q, (r + 1) * seg + u], -1) for r in range(4) for p, q, u in ((k, k1, k1), )] + [np.stack([r * seg + k, (r + 1) * seg + k1, (r + 1) * seg + k], -1) for r in range(4)]
    T += [np.stack([4 * seg + k, 4 * seg + k1, np.full(seg, len(V) - 2)], -1), np.stack([k1, k, np.full(seg, len(V) - 1)], -1)]
    return V, np.vstack(T)[:, ::-1]


def runners(mat, n=16):
    """drops that run down the lanes of earlier ones: a drop sticks, gets heavier, runs a few centimetres, sticks again"""
    rs = np.random.RandomState(91)
    for k, i in enumerate(rs.choice(len(LANES), min(n, len(LANES)), replace=False)):
        X, z, y, w = LANES[i]
        T = np.arange(3.0, 15.5, 1 / 30)
        go = np.zeros(len(T))
        t = 3.0 + rs.uniform(0, 5)
        while t < 15:
            d, v = rs.uniform(.25, 1.1), rs.uniform(.03, .11)
            go += v * np.clip((T - t) / .12, 0, 1) * np.clip((t + d - T) / .2, 0, 1)
            t += d + rs.uniform(.5, 3.2)
        way = np.minimum(np.cumsum(go) / 30, (z[0] - z[-1]) * .985)
        V, F = lens_(w * rs.uniform(.95, 1.2), 1.55)
        o = mesh("drops_run", V, F, mat, True)

        def f(t, T=T, way=way, X=X, z=z, y=y):
            h = z[0] - float(np.interp(t, T, way))
            return [[1, 0, 0, float(np.interp(h, z[::-1], X[::-1]))], [0, 1, 0, y], [0, 0, 1, h], [0, 0, 0, 1]]
        move.obj(o, f)


def drops(x0, x1, z0, z1, y, seed, count=1500):
    """drops on the outside of a pane. Every drop is a closed little lens; runs pull a clear lane behind them"""
    rs = np.random.RandomState(seed)
    P = np.stack([rs.uniform(x0, x1, count), rs.uniform(z0, z1, count)], 1)
    R = np.clip(np.exp(rs.normal(math.log(.00095), .50, count)), .0004, .0036)
    el = rs.uniform(1.0, 1.25, count) + 60 * np.maximum(R - .0018, 0)
    # lanes of drops that ran down
    keep = np.ones(count, bool)
    lanes = []
    for k in range(int((x1 - x0) * 34)):
        x = rs.uniform(x0 + .004, x1 - .004)
        zt, zb = rs.uniform(z0 + .12, z1), 0
        zb = max(z0 + .003, zt - rs.uniform(.08, .5))
        m = 60
        z = np.linspace(zt, zb, m)
        X = x + .0024 * np.cumsum(rs.normal(0, 1, m)) * .28 + .0016 * np.sin(z * 90 + k)
        X = np.clip(X, x0 + .002, x1 - .002)
        w = rs.uniform(.0014, .0026)
        ix = np.interp(P[:, 1], z[::-1], X[::-1])
        keep &= ~((np.abs(P[:, 0] - ix) < w * 1.25) & (P[:, 1] > zb) & (P[:, 1] < zt))
        lanes.append((X[-1], zb, w * 1.35, 1.7))
        LANES.append((X, z, y, w))
        n = int((zt - zb) / .009)
        for q in range(n):                                          # beads left in the lane
            zz = rs.uniform(zb + .004, zt)
            lanes.append((np.interp(zz, z[::-1], X[::-1]) + rs.normal(0, w * .2), zz, w * rs.uniform(.16, .55), rs.uniform(1.0, 1.9)))
    keep &= R > float(os.environ.get("KITCHEN_SMALL", 0))
    P, R, el = P[keep], R[keep], el[keep]
    if lanes:
        L = np.array(lanes)
        P, R, el = np.vstack([P, L[:, :2]]), np.r_[R, L[:, 2]], np.r_[el, L[:, 3]]
    n = len(P)
    seg = 16
    rho = np.array([1.0, .94, .78, .52, .24])
    hh = np.array([.0, .30, .66, .90, .99])
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rr = 1 + .13 * np.sin(a[None] * 2 + rs.uniform(0, 6.28, (n, 1))) * rs.uniform(0, 1, (n, 1)) + .09 * np.sin(a[None] * 3 + rs.uniform(0, 6.28, (n, 1))) * rs.uniform(0, 1, (n, 1)) + .05 * np.sin(a[None] * 5 + rs.uniform(0, 6.28, (n, 1)))
    cx, sz = np.cos(a), np.sin(a)
    X = P[:, 0, None, None] + R[:, None, None] * rho[None, :, None] * rr[:, None] * cx
    sag = np.where(sz > 0, 1.0 + .5 * (el[:, None] - 1), el[:, None] * 0 + 1.0)
    Z = P[:, 1, None, None] + R[:, None, None] * (rho[None, :, None] * rr[:, None] * sz * sag[:, None] * np.sqrt(el)[:, None, None])
    H = R[:, None, None] * .46 * hh[None, :, None] * (1 - .22 * sz * rho[None, :, None])
    V = np.stack([X, y + H, Z], -1).reshape(n, -1, 3)
    top = np.stack([P[:, 0], y + R * .46, P[:, 1]], -1)[:, None]
    base = np.stack([P[:, 0], np.full(n, y), P[:, 1]], -1)[:, None]
    V = np.concatenate([V, top, base], 1)
    per = V.shape[1]
    k = np.arange(seg)
    k1 = (k + 1) % seg
    T = []
    for r in range(len(rho) - 1):
        T += [np.stack([r * seg + k, r * seg + k1, (r + 1) * seg + k1], -1), np.stack([r * seg + k, (r + 1) * seg + k1, (r + 1) * seg + k], -1)]
    t, b = per - 2, per - 1
    T.append(np.stack([(len(rho) - 1) * seg + k, (len(rho) - 1) * seg + k1, np.full(seg, t)], -1))
    T.append(np.stack([k1, k, np.full(seg, b)], -1))
    T = np.vstack(T)
    # outward normals: cap looks along +y
    T = T[:, ::-1]
    F = (T[None] + (np.arange(n) * per)[:, None, None]).reshape(-1, 3)
    return V.reshape(-1, 3), F


def frame():
    LANES.clear()
    p = paint("SASH", (.60, .555, .45), .30, 1.0, brush=(.15, 1, .15), chips=.75, under=(.13, .15, .13), peel=.00022)
    st = paint("STOOL", (.60, .56, .46), .30, 1.1, brush=(.12, 1, 1), chips=.9, under=(.20, .14, .085), peel=.0002)
    b = .0035
    # casing on the wall, stool, apron
    box("casing_l", (-.885, YW - .024, .932), (-.775, YW + .004, 2.12), p, b, 3, wob=.0012)
    box("casing_r", (.775, YW - .024, .932), (.885, YW + .004, 2.12), p, b, 3, wob=.0012)
    for s in (-1, 1):
        box("casing_bead", (s * .775, YW - .031, .932), (s * .790, YW - .01, 2.12), p, .005, 3)
        box("casing_back", (s * .872, YW - .034, .932), (s * .892, YW - .0, 2.13), p, .006, 3)
    box("head", (-.90, YW - .026, 2.118), (.90, YW + .004, 2.235), p, b, 3, wob=.0012)
    box("head_cap", (-.925, YW - .052, 2.233), (.925, YW + .004, 2.262), p, .007, 3)
    s = box("stool", (-.915, YW - .078, .902), (.915, YW + .118, .930), st, .009, 4, wob=.0008)
    box("apron", (-.875, YW - .020, .80), (.875, YW + .002, .902), p, .004, 3)
    # jambs, mullion, stops
    for a, c in ((-.79, -.752), (-.045, .045), (.752, .79)):
        box("jamb", (a, YW + .0, .925), (c, YW + .27, 2.14), p, .003)
    box("mull_face", (-.055, YW - .022, .932), (.055, YW + .01, 2.12), p, b, 3)
    box("lintel_in", (-.79, YW, 2.10), (.79, YW + .27, 2.14), p, .002)
    box("sill_out", (-.79, YW + .10, .90), (.79, YW + .33, .945), p, .004, rot=(-.06, 0, 0))
    pm = pane_mat()
    water = glass("WATER", (1, 1, 1), 0, 1.333)
    if move.FILM[0]:
        # farther away than about 1.5 m a drop is smaller than a picture point and smeared over three of them: a perfectly clear lens then catches the light only by chance, and the noise removal
        # draws scratches between the chance hits. A softer surface gives the mean of what the drop shows, without more samples. Near drops (before 8.5 s) stay clear
        g = next((q for q in water.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfGlass"), None) or water.node_tree.nodes["Glass BSDF"]
        far = float(os.environ.get("KITCHEN_WATER", .25))
        move.num(g.inputs["Roughness"], "default_value", lambda t: far * float(np.clip((t - 8.5) / .7, 0, 1)))
    for i, (x0, x1) in enumerate(UNITS):
        for x, sx in ((x0, 1), (x1, -1)):                             # stop beads
            box("stop", (x, YW + .088, .945), (x + sx * .013, YW + .103, 2.10), p, .003)
            box("part", (x, YW + .148, .945), (x + sx * .010, YW + .156, 2.10), p, .002)
        tilt = (.002, -.0035)[i]
        lo, up = (Z0, ZM + .020), (ZM - .020, Z1)
        for nm, (z0, z1), y, rb, rt in (("lo", lo, YW + .105, .072, .036), ("up", up, YW + .158, .036, .052)):
            w, d = .043, .036
            e = empty(f"SASH_{nm}{i}", (0, 0, 0), (0, tilt if nm == "lo" else 0, 0))
            a, c = x0 + .003, x1 - .003
            box("stile", (a, y, z0), (a + w, y + d, z1), p, b, 3, parent=e, wob=.0006)
            box("stile", (c - w, y, z0), (c, y + d, z1), p, b, 3, parent=e, wob=.0006)
            box("rail", (a + w, y + .0006, z0), (c - w, y + d - .0006, z0 + rb), p, b, 3, parent=e, wob=.0006)
            box("rail", (a + w, y + .0006, z1 - rt), (c - w, y + d - .0006, z1), p, b, 3, parent=e, wob=.0006)
            gx0, gx1, gz0, gz1 = a + w, c - w, z0 + rb, z1 - rt
            m = .010                                                  # moulding round the glass
            for q in ((gx0, gx0 + m, gz0, gz1), (gx1 - m, gx1, gz0, gz1), (gx0, gx1, gz0, gz0 + m), (gx0, gx1, gz1 - m, gz1)):
                box("mould", (q[0] - .002, y + .008, q[2] - .002), (q[1], y + .019, q[3]), p, .004, 2, parent=e)
            yg = y + .020
            pane(f"pane_{nm}{i}", gx0 - .003, gx1 + .003, gz0 - .003, gz1 + .003, yg, pm).parent = e
            V, F = drops(gx0, gx1, gz0, gz1, yg + .0012, 10 * i + (nm == "up"), 2300)
            mesh(f"drops_{nm}{i}", V, F, water, True, e)
        br = metal("LATCH", (.33, .24, .11), .38, .8)
        cx = (x0 + x1) / 2
        lathe("latch", [(0, .010), (.012, .009), (.016, .004), (.017, 0)], br, 28, loc=(cx, YW + .122, ZM + .0205))
        tube("latch_arm", [(cx, YW + .122, ZM + .030), (cx + .018, YW + .114, ZM + .031), (cx + .032, YW + .108, ZM + .031)], [.005, .004, .006], br, 10, smooth=4)
        for xl in (cx - .17, cx + (.17 if i == 0 else .21)):              # the last one stands 4 cm further out: the cat's thigh comes there when she lands
            tube("lift", [(xl - .028, YW + .105, .99), (xl - .024, YW + .092, .992), (xl + .024, YW + .092, .992), (xl + .028, YW + .105, .99)], .0045, br, 10, smooth=5)
    # roller shade, pulled up nearly all the way, a little crooked
    sh = NT("SHADE_CLOTH")
    c = sh.mix(sh.rng(sh.noise(4, 5, .6), .3, .7), (.40, .36, .26), (.48, .44, .33))
    d = sh.sh("BsdfDiffuse", Color=c)
    sm = sh.surf(sh.mixs(.25, d, sh.sh("BsdfTranslucent", Color=c)))
    for i, (x0, x1) in enumerate(UNITS):
        drop = (.085, .16)[i]
        tube("shade_roll", [(x0 + .006, YW + .055, 2.072), (x1 - .006, YW + .055, 2.072)], .021, sm, 24)
        sheet("shade", x1 - x0 - .03, drop, sm, 30, 8, lambda x, y: .0015 * np.sin(x * 21), loc=((x0 + x1) / 2, YW + .034, 2.07 - drop / 2), rot=(math.pi / 2, (.004, -.012)[i], 0))
        box("shade_bar", (x0 + .016, YW + .029, 2.07 - drop - .012), (x1 - .016, YW + .037, 2.07 - drop + .006), sm, .003, rot=(0, (.004, -.012)[i], 0))
        cord = cloth("CORD", (.48, .45, .36), thread=.002)
        xx = (x0 + x1) / 2
        tube("cord", [(xx, YW + .031, 2.07 - drop - .01), (xx + .001, YW + .031, 1.95 - drop), (xx, YW + .031, 1.93 - drop)], .0011, cord, 6)
        a = np.linspace(0, 2 * np.pi, 20)
        tube("cord_ring", np.stack([xx + .011 * np.sin(a), np.full(20, YW + .031), 1.919 - drop + .011 * np.cos(a)], -1), .0016, cord, 8)


# ---------------------------------------------------------------- outside
def iron_mat():
    n = NT("WET_IRON")
    h = n.add(n.mul(n.noise(60, 5, .65), .6), n.mul(n.rng(n.vor(180), .15, .45, 1, 0), .8))
    c = n.mix(n.rng(n.noise(22, 6, .7), .52, .72), (.012, .013, .014), (.055, .026, .014))
    b = n.bsdf(Base_Color=c, Roughness=.35, Normal=n.bump(h, .0012), Coat_Weight=.9, Coat_Roughness=.05, Coat_Normal=n.bump(h, .0006))
    return n.surf(b)


def fire_escape():
    m = iron_mat()
    parts = []
    ya, yb, zf = .86, 1.80, .70
    xa, xb = -1.55, 1.25
    B = lambda a, b: parts.append(_bar(a, b))
    for k in range(20):                                             # slats of the platform
        y = ya + .03 + k * (yb - ya - .06) / 19
        if True:
            B((xa, y - .016, zf - .004), (xb, y + .016, zf + .004))
    for x in (xa, (xa + xb) / 2, xb):
        B((x - .02, ya, zf - .035), (x + .02, yb, zf - .004))
    zt = zf + .93
    for z, th in ((zt, .016), (zf + .10, .010), (zf + .52, .007)):
        B((xa, yb - .018, z - th / 2), (xb, yb + .018, z + th / 2))
        for x in (xa, xb):
            B((x - .018, ya, z - th / 2), (x + .018, yb, z + th / 2))
    n = 24
    for k in range(n + 1):
        x = xa + (xb - xa) * k / n
        parts.append(sweep([(x, yb, zf), (x + .001, yb, zt)], .0068 if k % 6 else .013, 8))
    for k in range(1, 8):
        y = ya + (yb - ya) * k / 8
        for x in (xa, xb):
            parts.append(sweep([(x, y, zf), (x, y, zt)], .0068, 8))
    # stair to the floor above, from lower right to upper left, close to the wall
    for y in (1.02, 1.42):
        parts.append(sweep([(.98, y, zf), (-.92, y, zf + 2.95)], .024, 8, flat=(1.5, .4)))
        parts.append(sweep([(1.10, y, zf + .82), (-.80, y, zf + 3.77)], .012, 10))
    for k in range(14):
        f = (k + .6) / 14
        x, z = .98 - 1.90 * f, zf + 2.95 * f
        B((x - .075, 1.03, z - .003), (x + .075, 1.41, z + .003))
    V, F = join(parts)
    mesh("fire_escape", V, F, m, False)
    # a dead geranium box and a plastic bag tied to the rail
    pot = glaze("OUT_POT", (.10, .045, .025), .5)
    lathe("out_pot", [(0, 0), (.07, 0), (.10, .16), (.108, .16), (.108, .185), (.096, .185), (.092, .15), (0, .15)], pot, 32, loc=(-.98, 1.60, zf + .006))
    rs = np.random.RandomState(7)
    tw = []
    for k in range(9):
        a, b = rs.uniform(0, 6.28), rs.uniform(.05, .28)
        tw.append(sweep(smoothpath([(-.98, 1.60, zf + .14), (-.98 + math.cos(a) * b * .4, 1.6 + math.sin(a) * b * .4, zf + .28), (-.98 + math.cos(a) * b, 1.6 + math.sin(a) * b, zf + rs.uniform(.3, .5))], 4), .003, 6))
    V, F = join(tw)
    mesh("out_twigs", V, F, m)


def _bar(a, b):
    a, b = np.array(a), np.array(b)
    c, h = (a + b) / 2, (b - a) / 2
    V = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]) * h + c
    return V, BOX_F


def brick_mat():
    n = NT("BRICK")
    x, y, z = n.sep(n.obj())
    v = n.comb(x, z, 0)
    br = n.new("TexBrick", {"Vector": v, "Color1": (.20, .078, .050), "Color2": (.125, .048, .034), "Mortar": (.15, .135, .12), "Scale": 1.0, "Mortar Size": .006, "Mortar Smooth": .3, "Bias": -.1, "Brick Width": .215, "Row Height": .072})
    c = n.mix(n.rng(n.noise(1.2, 6, .65), .35, .72), br.outputs[0], (.035, .020, .015))
    c = n.mix(n.mul(n.rng(n.noise(3, 5, .6, stretch=(1, 1, .1), seed=3), .5, .75), .6), c, (.018, .014, .012))
    h = n.add(n.mul(br.outputs[1], -.006), n.mul(n.noise(60, 4), .003))
    return n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(n.rng(n.noise(2, 5, .6, seed=8), .35, .65), .22, .6), Normal=n.bump(h, 1.0)))


def lit_window(x, z, w, h, y, col, st, kind):
    """a window of the house opposite: a room seen as a few soft planes of light"""
    fr = paint("OUT_FRAME", (.16, .155, .14), .4)
    n = NT(f"LIT_{kind}")
    xx, yy, zz = n.sep(n.obj())
    g = n.rng(zz, -h / 2, h / 2, .35, 1.1)
    c = n.mix(n.rng(n.noise(4, 3, .5), .4, .6), col, [q * .55 for q in col])
    if kind == "blind":
        s = n.rng(n.m1("SINE", n.mul(zz, 210)), -.3, .5, .35, 1)
        g = n.mul(g, s)
    if kind == "curtain":
        s = n.rng(n.m1("SINE", n.add(n.mul(xx, 60), n.mul(n.noise(5), 5))), -1, 1, .5, 1)
        gap = n.rng(n.m1("ABSOLUTE", n.add(xx, -.05)), .10, .13)
        g = n.mul(g, n.mixf(gap, 1.7, s))
    m = n.surf(n.sh("Emission", Color=c, Strength=n.mul(g, st)))
    m.cycles.emission_sampling = "FRONT_BACK"
    box("out_glow", (x - w / 2, y + .09, z - h / 2), (x + w / 2, y + .10, z + h / 2), m, 0)
    for a, b in (((x - w / 2 - .06, z - h / 2 - .06), (x - w / 2, z + h / 2 + .06)), ((x + w / 2, z - h / 2 - .06), (x + w / 2 + .06, z + h / 2 + .06)), ((x - w / 2, z + h / 2), (x + w / 2, z + h / 2 + .06)), ((x - w / 2, z - .025), (x + w / 2, z + .025))):
        box("out_frame", (a[0], y + .02, a[1]), (b[0], y + .08, b[1]), fr, 0)
    box("out_sill", (x - w / 2 - .12, y - .10, z - h / 2 - .14), (x + w / 2 + .12, y + .08, z - h / 2 - .05), fr, 0)
    if kind == "curtain":
        k = plastic("OUT_DARK", (.02, .02, .02))
        lathe("out_plant", [(0, 0), (.09, 0), (.12, .16), (0, .16)], k, 16, loc=(x + .2, y + .05, z - h / 2))
        for q in range(7):
            a = q * .9
            tube("out_leaf", [(x + .2, y + .05, z - h / 2 + .15), (x + .2 + .08 * math.cos(a), y + .05, z - h / 2 + .32), (x + .2 + .2 * math.cos(a), y + .05, z - h / 2 + .30 + .05 * (q % 3))], [.012, .02, .004], k, 6, smooth=4)


def outside():
    fire_escape()
    y = 6.2
    bm = brick_mat()
    xe = -3.75                                                      # left edge of the house opposite: past it one looks down the street
    W = [(-1.95, 1.08, .92, 1.50), (-.62, 1.08, .92, 1.5), (-3.05, 1.08, .7, 1.5), (-1.95, 4.0, .92, 1.5), (-.62, 4.0, .92, 1.5), (-1.95, -1.9, .92, 1.5)]
    # wall with holes: strips between the windows
    xs = sorted({xe, 5.0} | {w[0] - w[2] / 2 for w in W} | {w[0] + w[2] / 2 for w in W})
    zs = sorted({-7, 9} | {w[1] - w[3] / 2 for w in W} | {w[1] + w[3] / 2 for w in W})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            mx, mz = (a + b) / 2, (c + d) / 2
            if any(abs(mx - w[0]) < w[2] / 2 and abs(mz - w[1]) < w[3] / 2 for w in W):
                continue
            V = [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]
            mesh("brick", V, [(0, 1, 2, 3)], bm, False)
    box("brick_side", (xe, y, -7), (xe + .01, y + 8, 9), bm, 0)
    lit_window(-1.95, 1.08, .92, 1.5, y, (1.0, .60, .27), 1.05, "curtain")
    lit_window(-3.05, 1.08, .70, 1.5, y, (.62, .72, .70), .30, "blind")
    dk = NT("DARK_WINDOW")
    dm = dk.surf(dk.bsdf(Base_Color=(.008, .009, .010), Roughness=.05))
    for w in W:
        if w[1] == 1.08 and w[0] < -1:
            continue
        box("dark_win", (w[0] - w[2] / 2, y + .1, w[1] - w[3] / 2), (w[0] + w[2] / 2, y + .11, w[1] + w[3] / 2), dm, 0)
        fr = bpy.data.materials["OUT_FRAME"]
        box("dark_bar", (w[0] - w[2] / 2, y + .04, w[1] - .025), (w[0] + w[2] / 2, y + .09, w[1] + .025), fr, 0)
        box("dark_sill", (w[0] - w[2] / 2 - .12, y - .1, w[1] - w[3] / 2 - .14), (w[0] + w[2] / 2 + .12, y + .08, w[1] - w[3] / 2 - .05), fr, 0)
    far_city()
    rain()


def far_city():
    """blocks and lights far down the street, only ever out of focus"""
    rs = np.random.RandomState(21)
    sil = emit("FAR_BLOCK", (.016, .018, .024), 1)
    pal = [(1.0, .60, .26), (1.0, .72, .42), (.80, .86, .9), (1.0, .48, .18)]
    parts = {k: [] for k in range(4)}
    red = []
    for k in range(26):
        d = rs.uniform(48, 150)
        w, h = rs.uniform(8, 20), rs.uniform(2, 26) * d / 80 + rs.uniform(-6, 3)
        x = -d * rs.uniform(.35, 1.9)
        box("far", (x - w / 2, d, -30), (x + w / 2, d + 5, h), sil, 0)
        n = rs.randint(8, 40)
        for q in range(n):
            px = x - w / 2 + (rs.randint(0, int(w / 1.4)) + .5) * 1.4
            pz = h - 1.5 - rs.randint(0, 14) * 1.7
            s = rs.uniform(.12, .34)
            parts[rs.randint(4)].append(([(px, d - .05, pz), (px + s, d - .05, pz), (px + s, d - .05, pz + s * 1.3), (px, d - .05, pz + s * 1.3)], [(0, 1, 2, 3)]))
    for k, p in parts.items():
        V, F = join(p)
        mesh("far_lights", V, F, emit(f"FAR_{k}", pal[k], (2.2, 1.3, 1.0, 3.0)[k]), False)
    # street lamps, a traffic light, tail lights, low on the left
    p = []
    for k in range(9):
        d = 14 + k * 7.5
        x = -d * .92 - 1.2
        p.append(([(x, d, -3.2), (x + .3, d, -3.2), (x + .3, d, -2.9), (x, d, -2.9)], [(0, 1, 2, 3)]))
    V, F = join(p)
    mesh("street_lamps", V, F, emit("LAMP_FAR", (1.0, .66, .34), 9), False)


def rain():
    """streaks of falling rain between the houses, as long as a drop falls in 1/120 s. In the film they fall (8 m/s) and the blur draws the streak; where a drop starts again it has no width"""
    rs = np.random.RandomState(17)
    n = 5200
    y = rs.uniform(.82, 5.8, n)
    x = -1.2 + (rs.uniform(-1, 1, n)) * (1.2 + y * .62) - .28 * y
    z = rs.uniform(-1.2, 3.6, n)
    L, r = rs.uniform(.035, .075, n), rs.uniform(.0004, .0009, n)
    dx = .10 + rs.normal(0, .015, n)
    fast = 7.4 * (r / .00065) ** .35 * rs.uniform(.93, 1.07, n)
    if move.FILM[0]:
        L = L * .7

    def f(t):
        h = np.mod(z + 1.2 - fast * t, 4.8)
        wd = np.clip(np.minimum(h, 4.8 - h) / .12 - .6, 0, 1)
        p0 = np.stack([x + dx * (z + 1.2 - h) - dx * 2.4, y, h - 1.2], -1)
        p1 = p0 + np.stack([dx * L, 0 * L, -L], -1)
        off = np.stack([r * wd, 0 * r, 0 * r], -1)
        return np.stack([p0 - off * .2, p0 + off * .2, p1 + off, p1 - off], 1).reshape(-1, 3)
    V = f(move.NOW[0])
    F = np.arange(4 * n).reshape(-1, 4)
    m = NT("RAIN")
    s = m.surf(m.mixs(.30, m.sh("BsdfTransparent"), m.adds(m.sh("BsdfTranslucent", Color=(.9, .9, .9)), m.sh("BsdfGlossy", Roughness=.25))))
    o = mesh("rain", V, F, s, False)
    if move.FILM[0]:                                                   # the stills keep their rain
        move.pts(o, f)


def build(skip=()):
    frame()
    if "outside" not in skip:
        outside()
    ob = [o for o in bpy.data.objects if o.name.startswith("drops_")]
    if ob:
        runners(ob[0].data.materials[0])
    for o in [o for o in bpy.data.objects if o.name.startswith(tuple(k for k in ("rain", "drops") if k in skip) or ("\0",))]:
        bpy.data.objects.remove(o)
