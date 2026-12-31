"""Wafers as one mesh, in as much detail as each needs in the picture, and their surface."""
import os

import bpy
import numpy as np

from common import film
from cosmos import cast
from cosmos.nodes import G, X, material, picture

C = "/root/worlds/cache/cosmos"
THICK = .0042                                                          # of the diameter; real ones have .0026
NOTCH_W, NOTCH_D = .026, .030                                          # radians, parts of the radius


# ---------------------------------------------------------------- outlines
def round_outline(K, notch=True):
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    r = np.ones(K)
    if notch:
        p = -np.pi / 2
        a = np.mod(a - p + np.pi, 2 * np.pi) - np.pi                  # measured from the notch
        a = a[np.abs(a) > NOTCH_W * 1.25]
        na = np.array([-1.15, -1, -.55, -.16, 0, .16, .55, 1, 1.15]) * NOTCH_W
        nr = 1 - NOTCH_D * np.array([0, .03, .5, .93, 1, .93, .5, .03, 0])
        o = np.argsort(np.concatenate([a, na]))
        r = np.concatenate([np.ones(len(a)), nr])[o]
        a = np.concatenate([a, na])[o] + p
    return np.stack([np.cos(a) * r, np.sin(a) * r], 1)


def cut(poly, p, n):
    """the part of a convex polygon with (x - p) . n <= 0"""
    d = (poly - p) @ n
    out = []
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        if d[i] <= 0:
            out.append(poly[i])
        if (d[i] <= 0) != (d[j] <= 0):
            out.append(poly[i] + (poly[j] - poly[i]) * d[i] / (d[i] - d[j]))
    return np.array(out)


def shards(rng, K=160):
    """a wafer that broke: silicon splits along straight lines, mostly at right angles to each other. -> list of (outline, shift, turn)"""
    P = round_outline(K, False)
    a = rng.uniform(0, np.pi / 2)
    d1 = np.array([np.cos(a), np.sin(a)])
    d2 = np.array([-d1[1], d1[0]])
    c1, c2 = rng.uniform(.22, .5), rng.uniform(-.15, .3)
    main, rest = cut(P, d1 * c1, d1), cut(P, d1 * c1, -d1)
    r1, r2 = cut(rest, d2 * c2, d2), cut(rest, d2 * c2, -d2)
    e = np.radians(rng.uniform(20, 40)) + a
    d3 = np.array([np.cos(e), np.sin(e)])
    r3, r4 = cut(r1, d3 * .72, d3), cut(r1, d3 * .72, -d3)
    out = [(main, np.zeros(3), np.zeros(3))]
    for q, far in ((r2, .10), (r3, .28), (r4, .62)):
        if len(q) > 3:
            m = q.mean(0)
            v = np.array([m[0], m[1], 0]) * far + np.array([0, 0, rng.normal(0, .5) * far])
            out.append((q, v, rng.normal(0, .9, 3) * far))
    return out


# ---------------------------------------------------------------- mesh
class Pile:
    KEYS = ("wp", "wt", "wn", "wa")                                       # never change
    MOVE = ("wb", "wc", "wd", "wx")                                       # depend on how large it is in the picture (class Body)

    def __init__(self):
        self.v, self.loops, self.sizes, self.at, self.who, self.n = [], [], [], {k: [] for k in self.KEYS}, [], 0

    def add(self, V, faces, at):
        """V: M x P x 3; faces: list of (index array f x k); at: name -> M x P x 3 or M x 3; at["who"]: which row of numbers each of the M belongs to"""
        M, P = V.shape[:2]
        base = self.n + np.arange(M)[:, None, None] * P
        self.v.append(V.reshape(-1, 3))
        for f in faces:
            self.loops.append((f[None] + base).reshape(-1))
            self.sizes.append(np.full(M * len(f), f.shape[1]))
        for k in self.KEYS:
            a = np.asarray(at[k], np.float32)
            if a.ndim == 2:
                a = np.repeat(a[:, None], P, 1)
            self.at[k].append(a.reshape(-1, 3))
        self.who.append(np.repeat(np.asarray(at["who"], np.int32), P))
        self.n += M * P

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        v, l, s = np.concatenate(self.v).astype(np.float32), np.concatenate(self.loops), np.concatenate(self.sizes)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(len(l))
        me.loops.foreach_set("vertex_index", l.astype(np.int32))
        me.polygons.add(len(s))
        me.polygons.foreach_set("loop_start", (np.cumsum(s) - s).astype(np.int32))
        for k in self.KEYS:
            a = me.attributes.new(k, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.concatenate(self.at[k]).ravel())
        for k in self.MOVE:
            me.attributes.new(k, "FLOAT_VECTOR", "POINT")
        me.update(calc_edges=True)
        me.validate()
        assert len(me.vertices) == self.n, "points were lost"
        return me


class Body:
    """many wafers as one mesh. The shape is made once, for the largest that each ever is in the picture. From picture to picture only numbers per wafer change"""

    def __init__(self, sc, pile, name, mat, mid, idx, unit=1.0):
        self.me, self.idx, self.last = pile.mesh(name), idx, {}
        self.who = np.concatenate(pile.who)
        self.mid = mid[self.who].astype(np.float64)
        self.off = np.concatenate(pile.v) - self.mid
        self.me.materials.append(mat)
        self.ob = bpy.data.objects.new(name, self.me)
        self.ob.scale = (unit,) * 3
        sc.collection.objects.link(self.ob)

    def new(self, k, a):
        if k in self.last and np.array_equal(self.last[k], a):
            return False
        self.last[k] = a.copy()
        return True

    def put(self, at):
        """name -> one row of three numbers for each wafer"""
        n = 0
        for k in Pile.MOVE:
            if k in at:
                a = np.asarray(at[k], np.float32)
                if self.new(k, a):
                    self.me.attributes[k].data.foreach_set("vector", a[self.who].ravel())
                    n += 1
        if n:
            self.me.update_tag()

    def points(self, P):
        self.me.attributes["position"].data.foreach_set("vector", np.asarray(P, np.float32).ravel())
        self.me.update_tag()
        self.me.update()

    def grow(self, big):
        """how much larger than it is each is drawn"""
        big = np.asarray(big, np.float32)
        if self.new("big", big):
            self.points(self.mid + self.off * big[self.who][:, None])


WANT = 1.7                                                             # nothing is smaller than this in the picture


def attributes(U, i, px, life=0.0, young=None, old=None, sheen=None):
    """what the surface has to know about each wafer. life: 1 around 31.15 s: single wafers count, not yet the web"""
    young, old, sheen = (U[k][i] if v is None else v for k, v in (("young", young), ("old", old), ("sheen", sheen)))
    dim = np.minimum(1, px / WANT) ** 2
    flat = np.clip((9 - px) / 5, 0, 1)
    small = life * np.clip((110 - px) / 70, 0, 1)                         # small ones: the galaxy stronger than its plate, a rim that can be seen
    bow = U["bow"][i] if "bow" in U else np.zeros(len(px))
    dull = U["dull"][i] if "dull" in U else np.zeros(len(px))              # so much rougher: a disc that would mirror the sun like a second star. Travels as tens in the brightness of the base
    return dict(wx=np.stack([np.clip(3.0 / px, .004, .26), bow * life, life * dim], 1),
                wt=U["tx"][i], wn=U["n"][i],
                wa=np.stack([U["chips"][i], U["cell"][i], U["seed"][i]], 1),
                wb=np.stack([young * dim * (1 + .5 * small), old * dim * (1 + .5 * small), U["work"][i]], 1),
                wc=np.stack([U["heat"][i], U["die"][i], dim * (.30 + .70 * np.clip((px - 25) / 70, 0, 1)) * np.where(dull > 0, .40, 1) + 10 * np.round(dull * 50)], 1),
                wd=np.stack([U["pitch"][i], flat, sheen * dim * (1 - .35 * small)], 1))


def solid(pile, O, c, R, tx, ty, n, at, th, bevel):
    """O: K x 2 outline (radius 1). A plate with bevelled edges for each of M places."""
    K, M = len(O), len(c)
    e = np.roll(O, -1, 0) - np.roll(O, 1, 0)
    e /= np.linalg.norm(e, axis=1)[:, None]
    inw = np.stack([-e[:, 1], e[:, 0]], 1)
    t, b = th / 2, bevel
    rings = [(O + inw * b, t, 1), (O + inw * b * .3, t - b * .3, 0), (O, t - b, 0), (O, -t + b, 0), (O + inw * b * .3, -t + b * .3, 0), (O + inw * b, -t, -1)]
    V, wp = [], []
    for o, z, s in rings:
        p = c[:, None] + R[:, None, None] * (o[None, :, :1] * tx[:, None] + o[None, :, 1:] * ty[:, None] + z * n[:, None])
        V.append(p)
        wp.append(np.repeat(np.concatenate([o, np.full((K, 1), s)], 1)[None], M, 0))
    k = np.arange(K)
    k1 = np.roll(k, -1)
    F = [k[None], (k[::-1] + 5 * K)[None]]
    for r in range(5):
        F.append(np.stack([k + r * K, k + (r + 1) * K, k1 + (r + 1) * K, k1 + r * K], 1))
    pile.add(np.concatenate(V, 1), F, dict(at, wp=np.concatenate(wp, 1)))


def rot(v, a):
    """turn vectors a little: a = axis times angle"""
    return v + np.cross(a, v)


def fixed(U, i):
    return dict(wt=U["tx"][i], wn=U["n"][i], wa=np.stack([U["chips"][i], U["cell"][i], U["seed"][i]], 1))


def build(sc, U, idx, px, name, mat, unit=1.0):
    """idx: which wafers, px: how many picture points across each is at most in this place. -> Body"""
    x, R = U["x"][idx].astype(np.float64), U["size"][idx].astype(np.float64) / 2
    pile = Pile()
    n, tx = U["n"][idx], U["tx"][idx]
    ty = np.cross(n, tx)
    A = dict(fixed(U, idx), who=np.arange(len(idx)))
    broken = (U["broken"][idx] > 0) & (px > 14)
    for i in np.nonzero(broken)[0]:
        rng = np.random.default_rng(int(U["seed"][idx[i]]) + 5)
        for O, v, a in shards(rng, 220 if px[i] > 150 else 60):
            f = lambda q: cast.unit(rot(q[i], a))[None]
            m = O.mean(0)
            t1, t2, nn = f(tx), f(ty), f(n)
            piv = m[0] * (tx[i] - t1[0]) + m[1] * (ty[i] - t2[0])
            cc = x[i] + R[i] * (piv + v[0] * tx[i] + v[1] * ty[i] + v[2] * n[i])
            at = {k: w[i][None] for k, w in A.items()}
            at["wt"], at["wn"] = t1, nn
            solid(pile, O, cc[None], R[i][None], t1, t2, nn, at, THICK * 2, .0022)
    lo = 0
    for hi, K, thick in ((3.5, 6, False), (12, 12, False), (40, 28, False), (150, 72, True), (520, 200, True), (1e9, 520, True)):
        m = (px >= lo) & (px < hi) & ~broken
        lo = hi
        if not m.any():
            continue
        at = {k: w[m] for k, w in A.items()}
        if thick:
            solid(pile, round_outline(K), x[m], R[m], tx[m], ty[m], n[m], at, THICK * 2, .0022)
        else:
            O = round_outline(K, False)
            V = x[m][:, None] + R[m][:, None, None] * (O[None, :, :1] * tx[m][:, None] + O[None, :, 1:] * ty[m][:, None])
            # the back is a second face, a hair behind
            th = (THICK * 2 * R[m])[:, None, None]
            wp = np.concatenate([O, np.ones((K, 1))], 1)
            wq = np.concatenate([O, -np.ones((K, 1))], 1)
            k = np.arange(K)
            pile.add(np.concatenate([V, V - n[m][:, None] * th], 1), [k[None], (k[::-1] + K)[None]],
                     dict(at, wp=np.repeat(np.concatenate([wp, wq])[None], int(m.sum()), 0)))
    return Body(sc, pile, name, mat, x, idx, unit)


def splinters(sc, U, mat):
    """where two wafers pass through each other: silicon breaks into sharp bits that drift away from the line of the cut. -> Body, with .idx the wafer each came from"""
    p = np.nonzero(U["pair"] > 0)[0]
    if len(p) < 2:
        return None
    a, b = p[:2]
    rng = np.random.default_rng(8)
    na, nb = U["n"][a], U["n"][b]
    line = cast.unit(np.cross(na, nb))
    # a point on both planes
    M = np.stack([na, nb, line])
    p0 = np.linalg.solve(M, np.array([na @ U["x"][a], nb @ U["x"][b], line @ (U["x"][a] + U["x"][b]) / 2]))
    s = np.linspace(-1.5, 1.5, 3000)
    q = p0 + s[:, None] * line
    ok = (np.linalg.norm(q - U["x"][a], axis=1) < U["size"][a] / 2) & (np.linalg.norm(q - U["x"][b], axis=1) < U["size"][b] / 2)
    if not ok.any():
        print("splinters: the pair does not touch", flush=True)
        return None
    s = s[ok]
    pile = Pile()
    N = 420
    at = p0 + rng.choice(s, N)[:, None] * line
    far = rng.exponential(.055, N)[:, None] + .004
    side = cast.unit(rng.standard_normal((N, 3)) + .9 * na * rng.choice([-1, 1], N)[:, None])
    x = at + side * far + line * rng.normal(0, .03, N)[:, None]
    size = np.clip(np.exp(rng.normal(-4.3, .62, N)), .004, .055)
    n = cast.unit(rng.standard_normal((N, 3)))
    tx = cast.unit(np.cross(n, rng.standard_normal((N, 3))))
    of = np.where(rng.random(N) < .5, a, b)
    A = dict(fixed(U, of), who=np.arange(N))
    A["wt"], A["wn"] = tx, n
    for k in range(6):
        m = np.arange(N) % 6 == k
        an = np.sort(rng.uniform(0, 2 * np.pi, 3 + k % 3))
        if np.max(np.diff(np.r_[an, an[0] + 2 * np.pi])) > np.pi * .95:
            an = np.linspace(0, 2 * np.pi, 3, endpoint=False) + rng.normal(0, .3, 3)
        O = np.stack([np.cos(an), np.sin(an)], 1) * rng.uniform(.6, 1.1, len(an))[:, None]
        solid(pile, O, x[m], size[m], tx[m], np.cross(n[m], tx[m]), n[m], {q: w[m] for q, w in A.items()}, .16, .02)
    print("splinters", N, "cut", round(float(s.max() - s.min()), 2), flush=True)
    return Body(sc, pile, "SPLINTERS", mat, x, of)


# ---------------------------------------------------------------- surface
def surface(blue=0.0, gain=1.0, sun=1.0, name="WAFER", inside=False, thin=0.0, own=1.0, hues=1.0):
    """blue: 0 = open space, 1 = everything seen through the blue crystal"""
    m, g = material(name)
    blue, gain, sun, thin, own, hues = (g.num(v) for v in (blue, gain, sun, thin, own, hues))      # each may be a function of the second. own, hues: lights and rainbow of our own wafer
    A = cast.aspect()
    arms, da, db = (picture(f"{C}/{f}.exr") for f in ("arms", "die_a", "die_b"))
    real = not inside and os.path.exists(C + "/top_c.exr")              # the big chip of `silicon` from above, for our own wafer (layout 4)
    px, py, side = g.sep(g.attr("wp"))
    chips, cell, seed = g.sep(g.attr("wa"))
    young, old, work = g.sep(g.attr("wb"))
    heat, design, dim = g.sep(g.attr("wc"))
    dull = (dim / 10 + .01).floor()
    dim, dull = dim - dull * 10, dull * .02
    pitch, flat, sheen = g.sep(g.attr("wd"))
    rimw, bow, plate = g.sep(g.attr("wx"))
    r = (px * px + py * py).sqrt()
    # which chip, where in it
    hx, hy = 1 / chips, A / chips
    gx, gy = px * chips * .5 + .5, py * chips * .5 / A + .5
    ix, iy = gx.floor(), gy.floor()
    fx, fy = gx - ix, gy - iy
    cx, cy = (ix - 0.0) / chips * 2, (iy - 0.0) / chips * 2 * A         # middle of the chip in parts of the radius
    qx, qy = cx.abs() + hx, cy.abs() + hy
    whole = (qx * qx + qy * qy).sqrt() < .975
    printed = r < .982
    wv, wc = g.white(g.comb(ix, iy, seed))
    w1, w2, w3 = g.rgb(wc)
    dx, dy = g.math("MODULO", design, 2.0), g.math("MODULO", (design / 2).floor(), 2.0)
    uv = g.comb((dx + fx.max(.003).min(.997)) * .5, (dy + fy.max(.004).min(.996)) * .5)
    dac, daa = g.image(da, uv)
    rank, grain, period = g.rgb(dac)
    dbc, rough = g.image(db, uv)
    metal, bump = 1.0, None
    if real:
        ours = design > 3.5
        uu, vv = (fx - .5) * 1.02 + .5, (fy - .5) * 1.022 + .5          # a chip is 1 x .9 on a pitch of 1.02 x .92
        uv2 = g.comb(uu.max(.001).min(.999), vv.max(.001).min(.999))
        tc, trough = g.image(picture(C + "/top_c.exr"), uv2)
        tmc, _ = g.image(picture(C + "/top_m.exr"), uv2)
        tm, th, _ = g.rgb(tmc)
        street = 1 - (uu > 0) * (uu < 1) * (vv > 0) * (vv < 1)          # polished silicon between the chips
        tc, trough, tm = g.mixc(street, tc, (.30, .31, .33)), g.mix(street, trough, .10), g.mix(street, tm, 1.0)
        rough = g.mix(ours, rough, trough)
        metal = g.mix(ours, metal, tm)
        period = g.mix(ours, period, 1.0)                               # one pitch: mixed ones add up to gray
        lined = g.mix(ours, 1.0, g.step(.25, .8, tm) * (1 - street))    # only metal has lines, the polished streets have none
        bump = th * (1 - street) * ours
    # the galaxy: where the lights are
    ox, oy = g.math("MODULO", cell, 4.0), (cell / 4).floor()

    def galaxy(x, y):
        return g.image(arms, g.comb((ox + x * .4902 + .5) / 4, (oy + y * .4902 + .5) / 4))
    gc, dust = galaxy(px, py)
    go, gb, gr = g.rgb(gc)
    mc, mdust = galaxy(cx, cy)
    mo, mb, _ = g.rgb(mc)
    lane = 1 - dust * .92
    O, Y = go * old, gb * young * lane
    D = O * lane.max(.35) * .55 + Y
    Dm = mo * old * .6 + mb * young
    # Is a chip at work? That follows arm and dust lane at the place itself, evened out over about two chips, not only at the middle of the chip:
    # else an arm ends in one straight edge where a column of chips stops
    mo_, mb_, md_ = go * .28, gb * .28, dust * .28
    for ax, ay in ((1.9, .7), (-1.9, -.7), (-.7, 1.9), (.7, -1.9)):
        q_, qd = galaxy(px + hx * ax, py + hy * ay)
        qo, qb, _ = g.rgb(q_)
        mo_, mb_, md_ = mo_ + qo * .18, mb_ + qb * .18, md_ + qd * .18
    Ds = g.mix(.85, Dm, mo_ * old * .6 + mb_ * young)
    alive = g.step(-.20, .30, (.14 + 1.8 * Ds) * work * (1 - .65 * g.mix(.85, mdust, md_)) - wv) * whole
    q = (D * .85 + .06).min(.80)
    wb, _ = g.white(g.comb(ix * 7 + (rank * 977).floor(), iy, seed))
    wb2, _ = g.white(g.comb(ix * 7 + (rank * 977).floor(), iy + 31, seed))
    on = g.step(q + .07, q - .07, rank * .45 + wb * .55)
    on = on * (wb2 * -1.6).exp() * 2.0
    lit = alive * on * (.5 + 1.0 * w1) * 1.15
    lit = g.mix(flat, lit, .40 * work)
    grain = g.mix(flat, grain, 1.0)
    warm = g.mixc(heat * .7 + w2 * .3, (1.0, .60, .27), (1.0, .72, .42))
    cool = g.mixc(heat * .6 + w2 * .4, (.26, .50, 1.0), (.50, .72, 1.0))
    # single lights: 14 x 13 on each chip, few very bright, most weak, so that it glitters and does not look painted
    sx, sy = gx * 14, gy * 13
    lx, ly = sx.floor(), sy.floor()
    lw, _ = g.white(g.comb(lx, ly, seed + .5))
    ex = sx - lx - .5
    ey = sy - ly - .5
    star = (-(1.0001 - lw).max(1e-4)._m("LOGARITHM", 2.718)) ** 2.1 / 2.2
    star = star * (-(ex * ex + ey * ey) / .075).exp() * 4.3
    star = g.mix(flat, star, 1.0)
    base = lit * (.06 + .16 * grain + .78 * star) * printed
    glow = g.vadd(g.vadd(g.scale(warm, O * lane.max(.3) * 1.7), g.scale(cool, Y * 1.9)), g.scale((1.0, .30, .36), gr * young * lane * 1.5))
    glow = g.scale(glow, base * gain * (g.mix(ours, 1.0, own) if real else 1.0))
    # diffraction of the sun at the fine patterns, computed: two directions of lines, five orders
    V, T, N = g.geo("Incoming"), g.attr("wt"), g.attr("wn")
    B = g.vec("CROSS_PRODUCT", N, T)
    wave = g.noise(g.comb(px, py, seed), .9, 1, col=True)
    H = g.vadd(tuple(cast.SUN), V)
    b1, b2, _ = g.rgb(wave)
    hn = g.dot(H, N) * bow
    u, v = g.dot(H, T) + (b1 - .5) * .035 - px * hn, g.dot(H, B) + (b2 - .5) * .035 - py * hn
    s = g.mix(daa, u, v)
    t = g.mix(daa, v, u)
    path = s.abs() * period.max(.3) * pitch * 3300
    rr = gg = bb = 0.0
    for k, w in ((1, 1.0), (2, .70), (3, .45), (4, .28)):               # orders; the eye's three curves are wide, so yellow and cyan appear between them
        nm = path / k
        rr = rr + (-(((nm - 612) / 62) ** 2)).exp() * w + (-(((nm - 430) / 26) ** 2)).exp() * w * .16
        gg = gg + (-(((nm - 545) / 56) ** 2)).exp() * w * .80
        bb = bb + (-(((nm - 458) / 44) ** 2)).exp() * w * .95
    col = g.comb(rr, gg, bb)
    lum = g.dot(col, (.25, .6, .15))
    col = g.mixc(.24, col, g.comb(lum, lum, lum))
    facing = (g.dot(N, V) > 0) * (side > .5)
    sunny = g.step(-.02, .12, g.dot(N, tuple(cast.SUN)))
    streak = (-(t * t) / (2 * .20 ** 2)).exp() + .12
    eff = streak * (period > .3) * sheen * sunny * facing * printed * sun
    if real:
        eff = eff * lined * g.mix(ours, 1.0, 1.6 * hues)
    rainbow = g.scale(col, eff * .80)
    # metal, oxide, bare silicon
    bare = g.comb(.44, .45, .47)
    dbc = g.scale(dbc, .34)
    if real:
        dbc = g.mixc(ours, dbc, g.scale(tc, .75))
    front = g.mixc(printed, bare, dbc)
    grind = g.noise(g.comb(px * 3, py * 3, seed), 30, 3)
    isback = side < -.5
    isrim = (side < .97) * (side > -.97)
    colr = g.mixc(isback, front, g.scale((.30, .305, .32), .75 + .5 * grind))
    colr = g.mixc(isrim, colr, (.62, .63, .65))
    colr = g.scale(colr, dim)
    ro = g.mix(printed, .09, rough * .8)
    ro = g.mix(isback * 1.0, ro, .46)
    ro = g.mix(isrim * 1.0, ro, .22)
    dirt = g.noise(g.comb(px, py, seed), 6, 4)
    ro = ro + g.step(.5, .75, dirt) * .08
    ro = ro + dull
    light = g.vadd(g.scale(glow, (side > .5) * 1.0), rainbow)
    Ng = g.geo("Normal")
    out_ = g.vadd(g.scale(T, px), g.scale(B, py))                         # from the middle outwards
    Nb = g.vec("NORMALIZE", g.vadd(Ng, g.scale(out_, bow)), None)
    if not inside:
        # a dark polished plate: a wide soft light runs across part of it, the streets between the chips and the rim show a little
        Np = g.vec("NORMALIZE", g.vadd(Ng, g.scale(out_, .26)), None)
        Rp = g.vec("REFLECT", g.scale(V, -1.0), Np)
        soft = g.step(.10, 1.0, g.dot(Rp, tuple(cast.unit(np.array([-.55, -.30, .78]))))) ** 1.6
        ex_, ey_ = fx.min(1 - fx), fy.min(1 - fy)
        grid = (1 - g.step(.015, .05, ex_.min(ey_))) * printed
        tone = g.dot(front, (.3, .6, .1)) * 2.6 + .45
        face = (soft ** 1.4 * .050 + .0035) * (tone + g.mix(flat, grid, .1) * .9) * (side.abs() > .5)
        tiny = g.step(.012, .055, rimw)                                     # below about 60 picture points: only an arc of light on one side, no ring
        sunny_side = (g.dot(out_, tuple(cast.SUN)) * .5 + .5).max(0.0) ** g.mix(tiny, 3.0, 7.0)
        ring = g.step(1 - rimw * 1.5, 1 - rimw * .5, r)
        face = face * g.mix(tiny, 1.0, .55) + ring * (sunny_side * g.mix(tiny, .42, .30) + g.mix(tiny, .014, .001))
        light = g.vadd(light, g.scale((.74, .85, 1.0), face * plate * (1 - thin)))
    if blue > 0:
        colr = g.mixc(blue, colr, g.vmul(colr, (.10, .30, 1.0)))
        L_ = g.dot(light, (.30, .5, .2))
        tint = g.scale((.10, .34, 1.0), L_ * 1.25)
        light = g.mixc(blue, light, tint)
    if inside:                                                       # inside the crystal only light counts
        g.out(g.add(g.clear(), g.emission(light)))
        return m
    more = {"Normal": Nb}
    if real:
        metal = g.mix(printed * (side > .5), 1.0, metal)
        n = g.new("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = 1.0, 1 / cast.CHIPS
        g.put(n.inputs["Height"], bump * printed * (side > .5))
        g.put(n.inputs["Normal"], Nb)
        more["Normal"] = X(g, n.outputs[0])
    s = g.bsdf(Base_Color=colr, Metallic=metal, Roughness=ro, **more, Emission_Color=light, Emission_Strength=1.0)
    if thin > 0:                                                        # on the way into the crystal: only light is left of them
        s = g.blend(thin, s, g.add(g.clear(), g.emission(light)))
    g.out(s)
    return m


class Dust:
    """fine points of light along the threads (dust.npz), for when the web is seen from afar"""

    def __init__(self, sc, blue, unit=1.0, up=None, need=None):
        """need: (points) -> which of them are ever in the picture"""
        z = np.load(C + "/dust.npz")
        x, rnd, rho = z["x"], z["rnd"], z["rho"]
        m = np.all((x > U_LO + 1) & (x < U_HI - 1), 1)
        if need is not None:
            m &= need(x)
        x, rnd, rho = x[m], rnd[m], rho[m]
        own = (-np.log(np.maximum(1 - rnd, 1e-4))) ** 1.7 * np.clip(rho / 30, .35, 1.6)
        k = own * 3.6 > .004                                              # never bright enough otherwise
        self.x, self.own = x[k].astype(np.float32), own[k].astype(np.float32)
        self.pc = pc = bpy.data.pointclouds.new("DUST")
        pc.resize(len(self.x))
        pa = pc.attributes.get("position") or pc.attributes.new("position", "FLOAT_VECTOR", "POINT")
        pa.data.foreach_set("vector", self.x.ravel())
        self.rad = pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")
        self.rad.data.foreach_set("value", np.zeros(len(self.x), np.float32))
        pc.attributes.new("glow", "FLOAT", "POINT")
        m, s = material("DUST")
        blue = s.num(blue)
        v = s.attr("glow", "Fac")
        c = s.mixc(blue, (1.0, .80, .55), (.035, .24, 1.0))
        c = s.mixc(s.step(.6, 5.0, v), c, s.mixc(blue, (1.0, .92, .8), (.30, .62, 1.0)))
        s.out(s.add(s.clear(), s.emission(c, v)))
        pc.materials.append(m)
        ob = bpy.data.objects.new("DUST", pc)
        ob.scale = (unit,) * 3
        ob.visible_shadow = False
        sc.collection.objects.link(ob)
        if up:
            ob.parent = up
        self.dark = True
        print("dust", len(self.x), flush=True)

    def set(self, pos, fpx, power, fade=1.0):
        """fade: a number for each point"""
        if power < 1e-4:
            if not self.dark:
                for k in ("radius", "glow"):
                    self.pc.attributes[k].data.foreach_set("value", np.zeros(len(self.x), np.float32))
                self.pc.update_tag()
            self.dark = True
            return
        self.dark = False
        d = np.maximum(np.linalg.norm(self.x - np.asarray(pos, np.float32), axis=1), .5)
        px = .10 * fpx / d                                                # a grain is a tenth of a wafer wide
        g = self.own * power * np.clip((d - 15) / 20, 0, 1) * fade
        g = g * np.clip(px / 1.5, .25, 1.0) * np.minimum(1, 640 / d) ** 2  # farther than at 32.95 s: the light of each stays, only its spot is drawn too large
        self.pc.attributes["radius"].data.foreach_set("value", (np.clip(px, 1.5, 3) * .5 * d / fpx * (g > .004)).astype(np.float32))
        self.pc.attributes["glow"].data.foreach_set("value", g.astype(np.float32))
        self.pc.update_tag()


U_LO = np.array([-.42, -.38, -.30]) * 783
U_HI = np.array([.58, .24, .05]) * 783


# ---------------------------------------------------------------- the faint light round a wafer: dust in its plane and a soft middle
def halo_surface(blue=0.0, gain=1.0):
    m, g = material("HALO")
    blue, gain = g.num(blue), g.num(gain)
    px, py, kind = g.sep(g.attr("wp"))
    young, old, work = g.sep(g.attr("wb"))
    amount, _, _ = g.sep(g.attr("wc"))
    r = (px * px + py * py).sqrt()
    edge = g.step(1.0, .55, r)
    ball = ((r * -7.0).exp() * .34 + (r * -17.0).exp() * .9) * edge
    n = g.noise(g.vadd(g.scale(g.attr("wp"), 1.0), g.attr("wa")), 2.2, 5, .6)
    disc = (-(r * r) * 5.5).exp() * edge * g.step(.38, .72, n) * .09
    warm, cool = (1.0, .72, .46), (.62, .78, 1.0)
    c = g.vadd(g.scale(warm, ball * old * (kind < .5) * .55), g.scale(cool, disc * young * (kind > .5)))
    c = g.scale(c, amount * gain)
    if blue > 0:
        c = g.mixc(blue, c, g.scale((.10, .34, 1.0), g.dot(c, (.3, .5, .2)) * 1.25))
    g.out(g.add(g.clear(), g.emission(c)))
    return m


class Halos:
    def __init__(self, sc, U, idx, mat, unit=1.0):
        """idx: those that are ever large enough"""
        self.U, self.i = U, idx
        self.x, self.n, self.s = U["x"][idx].astype(np.float64), U["n"][idx].astype(np.float64), U["size"][idx].astype(np.float64)
        tx = U["tx"][idx]
        A = fixed(U, idx)
        A["wa"] = A["wa"] * np.array([.37, .91, .173])
        pile = Pile()
        self.Q = Q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
        f = np.arange(4)[None]
        ty = np.cross(self.n, tx)
        # one in the plane of the disc, a hair over it, and the soft middle, turned to us
        self.flat = self.s[:, None, None] * .5 * 1.75 * (Q[None, :, :1] * tx[:, None] + Q[None, :, 1:] * ty[:, None])
        for kind in (1.0, 0.0):
            pile.add(self.x[:, None] + self.flat, [f], dict(A, who=np.arange(len(idx)), wp=np.repeat(np.concatenate([Q, np.full((4, 1), kind)], 1)[None], len(idx), 0)))
        self.body = Body(sc, pile, "HALOS", mat, self.x, idx, unit)
        ob = self.body.ob
        ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = False

    def set(self, pos, px, life, young, old):
        """all for the wafers of .i"""
        amount = np.clip((px - 9) / 16, 0, 1) * np.clip((1500 - px) / 900, 0, 1)     # never when we fly through it
        A = attributes(self.U, self.i, px, life, young, old)
        self.body.put(dict(wb=A["wb"], wc=np.stack([amount] * 3, 1)))
        x, n, s, Q, on = self.x, self.n, self.s, self.Q, (amount > 0)[:, None, None]
        f_ = cast.unit(pos - x)
        side = np.sign(np.sum(f_ * n, 1))[:, None]
        V1 = (x + n * side * s[:, None] * .012)[:, None] + self.flat * on
        # it is a flat ball: round from above, one to four seen from the edge, long side along the disc
        a = cast.unit(np.cross(n, f_) + 1e-4 * np.array([.1, .2, 1.0]))
        b = np.cross(f_, a)
        up = np.abs(np.sum(n * f_, 1))
        b = b * np.sqrt(up ** 2 + (1 - up ** 2) * .052)[:, None]
        V2 = (x + f_ * s[:, None] * .5)[:, None] + s[:, None, None] * .5 * .95 * on * (Q[None, :, :1] * a[:, None] + Q[None, :, 1:] * b[:, None])
        self.body.points(np.concatenate([V1.reshape(-1, 3), V2.reshape(-1, 3)]))
