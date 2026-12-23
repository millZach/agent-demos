"""The floor that folds: six-sided flowers woven from real strands that sprout along a wave running away from us, open, and lock flat into a tiling; then every beat a third of the tiles stands up as flowers
again while another third lies down. Inside every woven flower sits one with living petals. Poses as in grow4: p0 a point, p1 bud, p2 flower, position = flat tile; the group `tile` moves between them."""
import math
import numpy as np
import grow, nodes, plant
from nodes import geometry
from shapes import Mesh, quads, st, tube

A = .118                                  # centre to corner of a tile
BEAT = 60 / 137.0
WAVE0, SPEED = 16.12, 1.75                # when the wave leaves us, metres a second
KEEP = [(.03, 2.88, .40), (.84, 3.42, .22), (0, 3.70, .62), (0, .12, .62)]


def curve(theta, L, u):
    """Midrib whose angle from upright runs through theta (degrees) at u = 0, 1/2, 1. Returns place and normal (towards the axis) at u, in the (out, up) plane."""
    g = np.linspace(0, 1, 60); q = np.radians(np.interp(g, [0, .5, 1], theta)); q = np.convolve(np.pad(q, 6, "edge"), np.ones(13) / 13, "valid"); x = np.concatenate([[0], np.cumsum((np.sin(q[1:]) + np.sin(q[:-1])) / 2)]) * L / 59; z = np.concatenate([[0], np.cumsum((np.cos(q[1:]) + np.cos(q[:-1])) / 2)]) * L / 59
    q = np.interp(u, g, q); return np.interp(u, g, x), np.interp(u, g, z), q


def fold(u, v, h, L, theta, cup, turn, az, foot=0.0, squeeze=1.0):
    """Flat leaf coordinates (u 0 to 1 out, v metres across, h metres above) to a pose. cup: curvature across (1/m)."""
    x, z, q = curve(theta, L, u); k = cup if abs(cup) > .05 else .05; w = v * squeeze; lat = np.sin(np.clip(k * w, -2.6, 2.6)) / k; nor = (1 - np.cos(np.clip(k * w, -2.6, 2.6))) / k + h
    x = x + foot - np.cos(q) * nor; z = z + np.sin(q) * nor; a = az + turn; return np.stack([x * math.cos(a) - lat * math.sin(a), x * math.sin(a) + lat * math.cos(a), z], -1)


def half(u): return np.where(u < .75, u / .75, (1 - u) / .25) * .4330        # half width of the kite that tiles a hexagon, in units of its length


STRAWS = 1.0


def leaf(r, pitch=.0088, across=3):
    """One woven kite in flat coordinates: list of (u, v, h, faces, st, dye place) for its strands."""
    out = []; n = int(.433 * A / pitch); th = .0011
    for i in range(-n, n + 1):                                                                        # strands from the heart to the tip
        v0 = i * pitch * .98; lim = abs(v0) / (.433 * A) * .75 + .02; hi = 1 - abs(v0) / (.433 * A) * .25 - .015
        if hi - lim < .12: continue
        m = max(4, int((hi - lim) * A / pitch * 1.5)); u = np.linspace(lim, hi, m); q = np.linspace(-1, 1, across); U, Q = np.meshgrid(u, q, indexing="ij"); over = np.sin((U * A / pitch + i) * math.pi) * .9; w = pitch * .47 * r.uniform(.88, 1.04)
        out.append((U, v0 + Q * w + .0003 * np.sin(U * 40 + i), th * (1.4 + over) - Q * Q * th * .7, quads(m, across), Q, U * A + i * 3.1, r.random(), 0))
    m = int(A / pitch)
    for j in range(1, m):                                                                             # strands across
        u0 = (j + .5) * pitch / A
        if u0 > .97: break
        w0 = half(np.array(u0)) * A - .001
        if w0 < pitch * .8: continue
        k = max(4, int(2 * w0 / pitch * 1.5)); v = np.linspace(-w0, w0, k); q = np.linspace(-1, 1, across); V, Q = np.meshgrid(v, q, indexing="ij"); over = -np.sin((V / pitch + j) * math.pi) * .9; w = pitch * .46 / A * r.uniform(.88, 1.04)
        out.append((u0 + Q * w, V, th * (1.4 + over) - Q * Q * th * .7, quads(k, across)[:, ::-1], Q, V + j * 5.3, r.random(), 1))
    for s in (-1, 1):                                                                                 # a bound rim
        for (a, b, c) in ((.03, .75, 7), (.75, .995, 4)):
            u = np.linspace(a, b, c); w = half(u) * A * s; q = np.linspace(-1, 1, 4); U = np.broadcast_to(u[:, None], (c, 4)).copy(); V = w[:, None] - s * .0016 + q * .0022; H = .0030 + .0016 * (1 - q * q); out.append((U, V, np.broadcast_to(H, U.shape), quads(c, 4), np.broadcast_to(q, U.shape), U * A * 1.2 + s, r.random(), 2))
    return out


def dyes(ring, u, v, kind):
    """What colour a strand has: bands round the heart, another order in every ring. Values pick a colour in the material: 0 raw straw, .2 madder, .4 indigo, .6 turmeric, .8 leaf green, 1 magenta."""
    p = [(.6, 1.0, 0, .4), (.4, 0, 1.0, .6), (1.0, .6, 0, .2), (.8, 0, .4, .6), (.2, .6, 0, 1.0), (.6, .4, 0, .8)][ring % 6]; rho = u * (1 - .25 * np.abs(v) / (.433 * A))
    d = np.where(rho < .22, p[0], np.where(rho < .40, p[1], np.where(rho < .72, p[2], p[3]))); return np.where(kind == 2, p[3], d)


def centres():
    dx, dy = A * math.sqrt(3), A * 1.5; out = []
    for j in range(-2, 22):
        for i in range(-10, 11):
            x, y = (i + .5 * (j % 2)) * dx, .62 + j * dy
            if (x / 1.62) ** 2 + ((y - 1.85) / 1.75) ** 2 > 1 or any((x - a) ** 2 + (y - b) ** 2 < c * c for a, b, c in KEEP): continue
            s = plant.SEATS[1:] - [x, y]
            if np.min(np.hypot(*s.T)) < .56: continue
            out.append((x, y, (i - (j // 2) + 2 * j + 300) % 3, max(abs(j - 10), abs(i))))
    return out


def tiles(light=False):
    from shapes import KINDS
    W, P = Mesh(), Mesh(); r = np.random.default_rng(41); C = centres(); kinds = [leaf(r, .0145, 2) if light else leaf(r) for _ in range(5)]; dist = np.hypot
    for c, (x, y, third, ring) in enumerate(C):
        d = math.hypot(x, y - .25); t0 = WAVE0 + d / SPEED + r.uniform(0, .05); ring = int(round(math.hypot(x, y - 1.85) / (A * 1.6))); o = np.array([x, y, .0035]); far = .15 * r.random(); base = dict(p0=o - [0, 0, .004], birth=t0, third=float(third), dist=d)
        for s in range(6):
            az = math.radians(90 + 60 * s); j = r.normal(0, 3)
            for (U, V, H, f, Q, along, rnd, kd) in kinds[r.integers(0, 5)]:
                n = U.size; flat = fold(U, V, H, A, (90, 90, 90), 0, 0, az) + o; mid = fold(U, V, H, A, (72 + j, 44 + j, 8 + j), 5.0, -.42, az, .004) + o; bud = fold(U, V, H, A, (34, 4 + j, -22), 13.0, -1.15, az, .008, .62) + o
                W.add(flat, f, 0, p1=bud.reshape(-1, 3), p2=mid.reshape(-1, 3), late=(U * .05 + .012 * s).ravel(), st=np.stack([np.broadcast_to(Q, U.shape).ravel(), np.broadcast_to(along, U.shape).ravel(), np.full(n, rnd)], 1), dye=dyes(ring, U, V, kd).ravel(), **base)
        k = [0, 1, 4, 2, 5, 0, 1][(ring * 2 + third) % 7]; L = A * .70; u, v = np.meshgrid(np.linspace(0, 1, 6 if light else 11), np.linspace(-1, 1, 3 if light else 7), indexing="ij"); w = np.maximum(np.sin(np.pi * u ** .8) ** .8, .10 * (1 - u)) * L * .27
        for lay in range(2):                                                                          # the living flower inside: two rings of petals
            for s in range(6):
                az = math.radians(120 + 60 * s + 30 * lay); l = L * (1 - .28 * lay); j = r.normal(0, 5); h = .0042 + .0016 * lay + (.0022 * np.sin(v * 3 + u * 6 + s * 2.1) + .0030 * np.abs(v) ** 2 * np.sin(u * 15 + s * 1.7 + ring)) * u; e = r.normal(0, .03, u.shape) * 0; V = v * w * (1 - .2 * lay)
                flat = fold(u, V, h + .004 * v * v, l, (80 + j, 88 + j * .6, 98 + j), 9, r.normal(0, .05), az) + o; mid = fold(u, V, h, l, (50 + j - 16 * lay, 62 + j - 14 * lay, 78 + j), 14, -.30, az, .003) + o; bud = fold(u, V, h * .4, l, (22, 2, -26), 40, -1.3, az, .003, .8) + o
                row = 3; P.add(flat, quads(*u.shape), 0, p1=bud.reshape(-1, 3), p2=mid.reshape(-1, 3), late=(u * .07 + .10 + .05 * lay).ravel(), st_=np.stack([((k + .5 + .47 * v) / 6).ravel(), ((3 - row + .02 + .96 * u) / 4).ravel(), 0 * u.ravel()], 1), tint=np.array([0, 1.05, 1.1]), **base)
        for s in range(9):                                                                            # gold threads in the heart
            a = s * 2.4; e = np.array([math.cos(a), math.sin(a), 0]); l = A * .16; Z = np.array([0, 0, 1.0]); Q = np.stack([o + e * .003, o + e * .006 + Z * l * .5, o + e * .010 + Z * l * .9, o + e * .012 + Z * l]); V, f, *_ = tube(Q, np.array([.0006, .0006, .0008, .0016]), 5)
            low = o + (V - o) * [1.7, 1.7, .55]; P.add(low, f, 1, p1=(o + (V - o) * .5).reshape(-1, 3), p2=V.reshape(-1, 3), late=.16, st_=np.zeros(3), tint=np.array([0, 1, 1.0]), **base)
    print(f"  {len(C)} tiles"); return W, P


def group():
    """o: 0 bud, .5 flower, 1 tile. Every tile opens as the wave passes and locks; from two beats later the three thirds take turns, one beat each, the later the farther away."""
    g, n, i, geo, out = geometry("bloom tile", ("T", "t")); T, t = i["T"], i["t"]; b, late = n.attr("birth"), n.attr("late"); a = T - b - late; p3, p0, p1, p2 = grow._pos(n), n.attr("p0", "v"), n.attr("p1", "v"), n.attr("p2", "v")
    k = grow.spring(n, a / .34, 5.0, 4.0); o = grow.spring(n, (a - .20) / .62, 3.8, 4.6)
    x = ((t - 16.2045 - n.attr("dist") * .16 - late * 1.4) / BEAT / 3 - n.attr("third") / 3 + 30).fract(); up = n.ramp(x, .0, .17) * (1 - n.ramp(x, .36, .60)); wob = (x * 40).sin() * n.ramp(x, .14, .2) * (1 - n.ramp(x, .2, .42)) * .05; up = (up + wob) * n.ramp(a, .95, 1.35)
    o = o - up * .56 + (t * 3.5865 + n.attr("third") * 2 + p0.xyz[0] * 2).sin() * .010 * k
    q = p1 * ((1 - o) * (1 - o * 2)) + p2 * (o * (1 - o) * 4) + p3 * (o * (o * 2 - 1)); grow._end(n, geo, n.mix(p0, q, k), out); return g


def build(M, C):
    g = group()
    for name, light in (("bloom_mats", False), ("bloom_mats_late", True)):                               # the second one with a quarter of the points, for the last act
        c = C(name); W, P = tiles(light); a = W.obj("bloom_weave" + "_late" * light, [M["straw"]], c); nodes.give(a, g); a = P.obj("bloom_weave_petals" + "_late" * light, [M["petal"], M["thread"]], c); nodes.give(a, g)
