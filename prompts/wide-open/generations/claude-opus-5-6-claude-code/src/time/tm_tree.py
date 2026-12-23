"""36.6 to 38.0: one tree at every age at once. A hundred and more ages stand along one sweeping line and overlap into a single shape: seed, sprout, sapling, young tree, giant."""
import math
import numpy as np
import bpy
import look
from tm_nodes import *

H0, H1 = .55, 36.0


def _ages():
    """How tall each age is: the young ones grow by half from one to the next and stand apart, each a little tree of its own (close together their stems were the strings of a harp); the old ones overlap into one great crown."""
    h = [H0]
    while h[-1] < H1: h.append(h[-1] * float(np.interp(h[-1], [.5, 3, 10, 36], [1.50, 1.40, 1.19, 1.155])))
    h = np.array(h); q = np.log(h / H0); return H0 * np.exp(q * math.log(H1 / H0) / q[-1])


AGES = _ages(); N = len(AGES)
RISE = (35.72, .75, .65)        # first age rises at, the wave takes, one age takes
# film frame, and the frame of the first timetable (RISE) that the tree is at: it starts earlier and grows in one long even movement (its size in the picture: 1 percent at 2152, 10 at 2164, 30 at 2182, 50 at 2202, 64 at 2216). From 2216 on both are the same.
GROWN = [(2100, 2100), (2138, 2141), (2144, 2151), (2152, 2165), (2160, 2179.5), (2168, 2190.4), (2176, 2198.6), (2184, 2204.6), (2192, 2208.8), (2200, 2211.7), (2208, 2213.9), (2216, 2216), (2224, 2224), (2240, 2240), (2900, 2900)]
YOUNG = 1.0                     # the smallest age is so much taller than its age says (1 = twice), fading out until k = .42: a first shoot that can be seen from 35 m


def when(t):
    """The tree's own clock, seconds."""
    x, y = np.array(GROWN, float).T; return float(smoothline(x, y, np.array([min(max(t * 60, 2100.0), 2899.0)]))[0]) / 60 if t < 37 else t


# The row's line. Its young end stands 11 m from our way: at 4 m (before) the seed and the saplings shot out of the picture at 6 widths a second.
LINE = np.array([(-4.5, -62.5, -2.0), (-9.5, -58, -3.2), (-14.5, -51, -5.4), (-16.0, -41.5, -8.4), (-13.5, -32, -11.5), (-7.5, -21, -14.5)])


def row():
    """Where every age stands: position, lean, height. Steps grow with the tree."""
    H = AGES; k = (np.log(H / H0) / math.log(H1 / H0)) ** (1 / .92); step = H * np.interp(H, [.5, 4, 12, 36], [.75, .50, .27, .215]); u = np.concatenate([[0], np.cumsum(step)[:-1]]); u /= u[-1]
    c = LINE; t = np.linspace(0, 1, 6); p = np.stack([smoothline(t, c[:, j], u) for j in range(3)], 1); lean = np.radians(-14 + 26 * u); side = np.radians(-10 + 24 * u); return k, H, p, lean, side, np.radians(33 + 330 * (u - 1))          # every age is turned a little against the one before: limbs and roots wind round in a spiral. All turned the same way they made flat ledges and a black fence of trunks


def smoothline(t, y, x):
    m = np.gradient(y, t); i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(t) - 2); h = t[i + 1] - t[i]; s = (x - t[i]) / h; return (2 * s**3 - 3 * s**2 + 1) * y[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * y[i + 1] + (s**3 - s**2) * h * m[i + 1]


class Limb:
    """One branch of the one tree: where on its parent, its angles, its length, when it is born. All ages share it, so ages overlap like pages."""
    def __init__(s, r, lvl, at, az, up, ln, born, kids): s.lvl, s.at, s.az, s.up, s.ln, s.born, s.kids = lvl, at, az, up, ln, born, kids; s.wob = r.uniform(-1, 1, (4, 3))


def skeleton(seed=4):
    r = np.random.default_rng(seed); L = []
    for i in range(13):
        at = (i + .6 * r.random()) / 13; n2 = 6; kids = []
        for j in range(n2):
            k3 = [Limb(r, 3, .30 + .70 * (m + r.random() * .6) / 4, r.uniform(-1, 1) * 1.2 + (m % 2 * 2 - 1) * .55, r.uniform(-.2, .55), r.uniform(.45, .8), .42 + .3 * r.random(), []) for m in range(4)]
            kids.append(Limb(r, 2, .25 + .75 * (j + .5 * r.random()) / n2, (j % 2 * 2 - 1) * r.uniform(.5, .95), r.uniform(-.1, .5), r.uniform(.40, .62) * (1.15 - .5 * j / n2), .16 + .25 * r.random(), k3))
        L.append(Limb(r, 1, at, i * 2.399 + r.uniform(-.3, .3), .25 + .75 * at + r.uniform(-.1, .1), (.53 - .25 * at) * r.uniform(.85, 1.15), .10 + .05 * i * r.uniform(.6, 1.0) * (1 - at) * 2, kids))
    return L


def tube(P, R, m, twist=0.0, shape=None):
    n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.array([1., 0, 0]) if abs(T[0][0]) < .8 else np.array([0, 1., 0]); U = np.cross(T, a); U /= np.linalg.norm(U, axis=1)[:, None]; V = np.cross(T, U); th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    rr = R[:, None] * (shape if shape is not None else 1); return (P[:, None] + (np.cos(th)[None] * rr)[..., None] * U[:, None] + (np.sin(th)[None] * rr)[..., None] * V[:, None]).reshape(-1, 3)


def grow(k, H, limbs, dens=1.0):
    """The tree at age k (0 to 1), H metres tall. Returns bark points, faces, attributes; twig places, directions, sizes."""
    V, F, along, rad, base = [], [], [], [], 0; tw_p, tw_d, tw_s = [], [], []
    trunk_r = H * np.interp(k, [0, .3, .7, 1], [.017, .017, .024, .034]); crown = np.interp(k, [0, .35, .7, 1], [.15, .28, .46, .55]); wide = np.interp(k, [0, .4, 1], [.55, .75, 1.0])
    n = int(np.interp(k, [0, .5, 1], [16, 34, 72])); m = int(np.interp(k, [0, .5, .8, 1], [8, 14, 32, 56])); z = np.linspace(0, 1, n) ** 1.25; bend = np.stack([.035 * np.sin(z * 4.4 + .3), .03 * np.sin(z * 3.3 + 2), z], 1) * H; th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    b = np.interp(k, [.45, 1], [0, 1]); R = trunk_r * ((1 - z) ** .75 * .93 + .07) * (1 + .35 * np.exp(-z * 28)); fl = np.exp(-z * 15)[:, None] * b * 2.7 * (np.abs(np.cos(th * 2.5 + .5 + 1.3 * z[:, None])) ** 5) + .05 * np.sin(th * 7 + 9 * z[:, None])
    def put(v, a, b_, al, r_):
        nonlocal base
        V.append(v); q = grid_faces(a, b_, close_v=True, base=base); F.append(q); along.append(np.full(len(v), al)); rad.append(np.repeat(r_, b_)); base += len(v)
    put(tube(bend, R, m, shape=1 + fl), n, m, 0.0, R)
    at_trunk = lambda s: np.array([np.interp(s, z, bend[:, j]) for j in range(3)])
    def limb(l, p0, d0, up, ln, r0, lvl):
        g = np.clip((k - l.born) / .30, 0, 1); g = g * g * (3 - 2 * g); ln = ln * g
        if ln < .012 * H or r0 < 1e-4: return
        ns, ms = ((14, 12), (8, 7), (5, 5))[lvl - 1] if H > 4 else ((8, 6), (5, 5), (3, 4))[lvl - 1]; s = np.linspace(0, 1, ns); w = l.wob; d = d0 + np.outer(s, up * .55 * (1 if lvl < 3 else .3)) + .22 * np.stack([np.sin(s * 5 + w[0, j] * 3) * w[1, j] for j in range(3)], 1); d /= np.linalg.norm(d, axis=1)[:, None]; P = p0 + np.concatenate([[[0, 0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * ln / (ns - 1); r = r0 * (1 - .78 * s); put(tube(P, r, ms), ns, ms, lvl / 3, r); f = d[-1]
        for c in l.kids:
            i = c.at * (ns - 1); j = min(int(i), ns - 2); q = P[j] + (P[j + 1] - P[j]) * (i - j); t = d[j]; sd = np.cross(t, [0, 0, 1.]); sd /= np.linalg.norm(sd) + 1e-6; u2 = np.cross(sd, t); dd = t * math.cos(c.az) + sd * math.sin(c.az); dd = dd + u2 * c.up; dd /= np.linalg.norm(dd); limb(c, q, dd, np.array([0, 0, .5]), ln * c.ln, float(np.interp(c.at, s, r)) * .62, lvl + 1)
        if lvl >= 2 or H < 5:
            for q in ((.35, .55, .7, .85, 1.0) if lvl == 3 else (.5, .75, 1.0)):
                j = min(int(q * (ns - 1)), ns - 1); tw_p.append(P[j]); tw_d.append(d[j] + np.array([0, 0, .25])); tw_s.append(g)
    for l in limbs:
        h = 1 - crown * (1 - l.at) - .01; e = l.up * (1.0 - .35 * k); d = np.array([math.cos(l.az) * math.cos(e), math.sin(l.az) * math.cos(e), math.sin(e)]); limb(l, at_trunk(h), d, np.array([0, 0, .9]), l.ln * H * wide * (.62 if k > .3 else .5), trunk_r * float(np.interp(h, z, (1 - z) ** .75 * .93 + .07)) * .70, 1)
    if k > .38:             # garlands of blossoms wind round the trunk and hang below its foot: the feet of a hundred trunks side by side were a wall with a flat edge
        q = np.random.default_rng(77); m2 = 230; zf, an, sw = q.uniform(-.20, 1.0, m2), q.uniform(0, 6.283, m2), q.uniform(.7, 1.3, m2); c0 = 1 - crown - .02
        for a_, b_, c_ in list(zip(zf, an, sw))[:int(np.interp(k, [.38, .7, 1], [30, 120, m2]))]:
            h_ = a_ * c0 if a_ > 0 else a_; an_ = b_ + h_ * 7.0; o_ = np.array([math.cos(an_), math.sin(an_), 0]); rr = (float(np.interp(max(h_, 0), z, R)) * (1.25 + 1.1 * math.exp(-max(h_, 0) * 15) * b) + .006 * H) * max(.12, 1 + min(h_, 0) / .22); tw_p.append(at_trunk(max(h_, 0)) + o_ * rr + [0, 0, min(h_, 0) * H * .8]); tw_d.append(o_ + np.array([0, 0, .25 if h_ > 0 else -.7])); tw_s.append(c_ * (1.0 if h_ > 0 else .85))
    top = at_trunk(1.0)
    for j in range(5 if k < .45 else 8): a = j * 2.4; tw_p.append(top - [0, 0, j * .02 * H]); tw_d.append(np.array([math.cos(a), math.sin(a), .75])); tw_s.append(1.0)
    return np.concatenate(V), np.concatenate(F), np.concatenate(along), np.concatenate(rad), np.array(tw_p), np.array(tw_d), np.array(tw_s)


def leaf(n=9, wide=.30, fold=.25, droop=.35, tip=1.7):
    s = np.linspace(0, 1, n); w = wide * np.sin(math.pi * s ** .75) ** .9 * (1 - .15 * s); y = s; z = -droop * s * s; c = np.stack([0 * s, y, z], 1); l = c + np.stack([-w, 0 * s - .02, fold * w], 1); r = c + np.stack([w, 0 * s - .02, fold * w], 1); return np.stack([l, c, r], 1).reshape(-1, 3), grid_faces(n, 3)


def petal(r):
    """One thin round petal: cupped at the foot, the tip turned back, the edge waved, no two the same. Returns points, faces, place along it, place across it."""
    s = np.linspace(0, 1, 10); u = np.linspace(-1, 1, 7); S, U = np.meshgrid(s, u, indexing="ij"); w = .58 * r.uniform(.88, 1.1) * S ** .65 * np.sqrt(np.clip(1 - ((S - .50) / .53) ** 2, 0, 1)) + .030 * (1 - S); x = U * w + .05 * r.normal() * S ** 2; y = S * (1 - .12 * U * U * S) - .04 * np.exp(-(U / .25) ** 2) * S ** 6
    z = .40 * S * (1 - r.uniform(.95, 1.5) * S) + .26 * U * U * w * (1 - .7 * S) + (.055 * np.sin(U * 5.5 + r.uniform(0, 6)) + .035 * np.sin(U * 9 + r.uniform(0, 6))) * S ** 3; return np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(10, 7), S.ravel(), U.ravel()


# flowers on a twig, their size, how many leaves
BLOOM = dict(wide=(11, (.20, .29), 6), middle=(20, (.13, .19), 6), small=(38, (.075, .115), 5), mixed=(26, (.06, .27), 9))


def sprig(kind, seed=0):
    """A handful of leaves (or blossoms) on a twig, 1 unit long. kind: 'leaf' or one of BLOOM. Attributes: tone (per leaf), al (along it), ac (across it)."""
    r = np.random.default_rng(seed); V, F, C, A, B, base = [], [], [], [], [], 0
    def put(v, f, c, al, ac):
        nonlocal base
        V.append(v); F.append(f + base); C.append(np.full(len(v), c)); A.append(al); B.append(ac); base += len(v)
    def frame(d, up):
        d = d / np.linalg.norm(d); x = np.cross(d, up); x /= np.linalg.norm(x) + 1e-6; return np.stack([x, d, np.cross(x, d)], 1)
    rib = lambda n: (np.repeat(np.linspace(0, 1, n), 3), np.tile([-1., 0, 1], n))
    if kind == "leaf":
        for i in range(15):
            t = (i + .5) / 15; a = i * 2.4; d = np.array([math.cos(a) * .8, .35 + .7 * t, math.sin(a) * .45 + .15]); v, f = leaf(droop=r.uniform(.15, .5), fold=r.uniform(.1, .4)); put(np.array([0, t * .75, .02]) + v * r.uniform(.40, .62) @ frame(d, np.array([r.uniform(-.3, .3), 0, 1])).T, f, r.random(), *rib(9))
    else:
        n, (lo, hi), leaves = BLOOM[kind]
        for i in range(n):
            a = i * 2.399; el = 1.45 - 1.75 * (i / (n - 1)) ** .75; d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); sz = lo + (hi - lo) * r.random() ** (2.2 if kind == "mixed" else 1); c = np.array([0, .45, 0]) + d * (.46 - .5 * sz) * r.uniform(.7, 1.15); d = d + r.normal(0, .28, 3); d /= np.linalg.norm(d); fr = frame(d, np.array([.1, .2, 1.])); opn = r.uniform(.10, .75) if r.random() < .8 else r.uniform(1.4, 2.4); tn = r.random()
            for j in range(5):
                b = j * 2 * math.pi / 5 + r.uniform(-.14, .14); q = fr[:, 0] * math.cos(b) + fr[:, 2] * math.sin(b); v, f, al, ac = petal(r); put(c + v * sz * r.uniform(.92, 1.08) @ frame(q + d * (opn + r.uniform(-.08, .08)), d).T, f, tn + r.uniform(-.05, .05), al, ac)
        for i in range(leaves): a = i * 1.7 + .4; v, f = leaf(7); put(np.array([0, .3, 0]) + v * r.uniform(.4, .7) @ frame(np.array([math.cos(a), math.sin(a), r.uniform(-.3, .4)]), np.array([0, 0, 1.])).T, f, -1.0, *rib(7))
    return [np.concatenate(x) for x in (V, F, C, A, B)]


def blossom(seed=0, opn=.45):
    """One blossom, 1 unit in radius, opens along +z: five petals and a tuft of stamens."""
    r = np.random.default_rng(seed); V, F, C, A, B, base = [], [], [], [], [], 0
    for j in range(5):
        b = j * 2 * math.pi / 5 + r.uniform(-.1, .1); q = np.array([math.cos(b), math.sin(b), opn + r.uniform(-.08, .08)]); q /= np.linalg.norm(q); x = np.cross(q, [0, 0, 1.]); x /= np.linalg.norm(x); v, f, al, ac = petal(r); V.append(v * r.uniform(.92, 1.05) @ np.stack([x, q, np.cross(x, q)], 1).T); F.append(f + base); C.append(np.full(len(v), .5 + r.uniform(-.1, .1))); A.append(al); B.append(ac); base += len(v)
    return [np.concatenate(x) for x in (V, F, C, A, B)]


def leafmat(name, bloom=False):
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); c = g.attr("tone"); rnd = g.attr("rnd", "INSTANCER"); age = g.attr("age", "INSTANCER"); n = g.noise(co, 6, 3)
        vine = "vine" in name; green = g.ramp(g.clamp(c * .5 + rnd * .35 + n * .3 - .1), [(0, (.10, .28, .020)), (.5, (.22, .48, .035)), (1, (.46, .68, .07))] if vine else [(0, (.045, .15, .014)), (.5, (.11, .30, .020)), (1, (.28, .48, .040))]); green = g.mix(g.step(.35, .0, age) * (.15 if vine else .7), green, (.34, .55, .05))
        al, ac = g.attr("al"), g.attr("ac"); rib = g.step(.10, .0, g.abs(ac)) * .5 * g.step(1.0, .3, al); vein = g.step(.30, .0, g.abs(g.sin((ac * (1.0 - al * .35) + n * .10) * 15.0))) * g.step(.05, .25, al) * g.step(1.02, .55, al)
        if bloom: pet = g.ramp(g.clamp(c * .34 + rnd * .26 + g.step(.55, 1.0, age) * .72 - .20), [(0, (.55, .035, .22)), (.25, (.84, .15, .38)), (.5, (.95, .40, .48)), (.75, (.98, .66, .52)), (1, (.99, .86, .66))]); pet = g.mix(g.step(.40, .04, al) * .85, pet, (.93, .46, .05)); pet = g.mix(g.step(.55, 1.0, al) * .40, pet, (1.0, .92, .88)); pet = g.mix(vein * .38 + rib * .4, pet, g.mix(1.0, pet, (.80, .34, .42), "MULTIPLY")); green = g.mix(g.step(-.5, -.1, c), (.10, .26, .025), pet)
        green = g.mix(g.step(.12, .0, g.abs(ac)) * .4 * g.step(-.4, -.6, c), green, (.30, .46, .12)) if bloom else g.mix(rib * .7, green, (.40, .58, .16))
        s = principled(g, Base_Color=green, Roughness=.42 if not bloom else .55, Specular_IOR_Level=.45, Normal=g.bump(n * .4 - vein * .5, .35, .02)); return mixs(g, .56 if bloom else .40, s, transl(g, g.mix(1.0, green, (1.5, 1.45, .9) if not bloom else (1.35, 1.08, 1.0), "MULTIPLY")))
    return material(name, b)


def bark():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); r = g.attr("rad"); age = g.attr("age", "OBJECT"); s = 1.0 / (r * 1.0 + .012); p = g.vec("MULTIPLY", g.vec("SCALE", co, scale=1.6), (1, 1, .26)); fis = g.voronoi(g.vec("ADD", p, g.vec("SCALE", g.noise(co, 1.6, 4, out=1), scale=.5)), 3.0, "DISTANCE_TO_EDGE"); n = g.noise(co, 5.0, 8, .65); fine = g.noise(g.vec("MULTIPLY", co, (1, 1, .3)), 26, 5, .7)
        c = g.ramp(n * .6 + fine * .45 - .05, [(0, (.055, .030, .018)), (.45, (.20, .115, .062)), (.75, (.36, .235, .14)), (1, (.52, .40, .27))]); c = g.mix(g.step(.12, .0, fis) * .75, c, (.085, .042, .020)); moss = g.step(.52, .66, g.noise(co, .9, 6, .7)); c = g.mix(moss * .7 * g.step(.02, .3, r), c, (.10, .17, .025)); c = g.mix(g.step(.035, .008, r) * .8, c, (.16, .24, .05))
        c = g.mix(1.0, c, (1.55, 1.30, 1.05), "MULTIPLY"); warm = g.step(.16, .0, fis) * .10 + g.step(.35, .75, g.noise(g.vec("MULTIPLY", co, (1, 1, .22)), .8, 4)) * .16 + .04       # warm light rises inside the wood, as later in the vine
        return add(g, principled(g, Base_Color=c, Roughness=.82, Specular_IOR_Level=.3, Normal=g.bump(g.step(0, .16, fis) * .7 + fine * .5, .8, .05)), emit(g, (1.0, .46, .13), warm * g.step(.01, .25, r)))
    return material("time_bark", b)


def build(q="final"):
    store = col("time_sprigs", hidden=True); lm, bm = leafmat("time_leaf"), leafmat("time_bloom", True); parts = []
    for i, k in enumerate(["leaf", "leaf", "wide", "middle", "small", "mixed"]): v, f, c, al, ac = sprig(k, i); parts.append(obj(f"time_sprig{i}", mesh(f"time_sprig{i}", v, f, bm if k != "leaf" else lm, {"tone": c, "al": al, "ac": ac}), store))
    limbs = skeleton(); mat = bark(); k, H, p, lean, side, spin = row(); out = []; tot = 0; tw = 0; r = np.random.default_rng(9)
    seed_husk(p[0], store)
    for i in range(N):
        v, f, al, rad, tp, td, ts = grow(k[i], H[i], limbs, 1.0); me = mesh(f"time_age{i:03d}", v, f, mat, {"rad": rad}); o = obj(f"time_age{i:03d}", me); o["age"] = float(k[i]); tot += len(v); tw += len(tp)
        o.location = p[i]; o.rotation_mode = "ZXY"; o.rotation_euler = (lean[i] * -1, side[i], spin[i]); m = len(tp); size = np.interp(k[i], [0, .15, .3, .6, 1], [.60, .30, .150, .074, .050]) * H[i] * ts * r.uniform(.8, 1.25, m)
        fl = np.interp(k[i], [.55, .82], [0, .74]); which = np.where(r.random(m) < fl, r.choice([2, 3, 4, 5], m, p=[.16, .28, .28, .28]), r.integers(0, 2, m)); from tm_ribbon import points
        s = points(f"time_twigs{i:03d}", tp, {"d": td / np.linalg.norm(td, axis=1)[:, None], "sz": size, "which": which.astype(float), "rnd": r.random(m)}); s.parent = o
        def b(g, geo, kk=float(k[i])):
            t = g.time(); w, rn = g.named("which"), g.named("rnd"); js = g.t.nodes.new("GeometryNodeJoinGeometry"); rot = g.rotate(g.turn(g.named("d", "FLOAT_VECTOR"), (0, 0, 1)), g.euler(g.sin(t * 5.0 + rn * 6.28) * .06, rn * 6.28, 0.0)); sz = g.named("sz")
            for j, a in enumerate(parts):
                n = g.node("GeometryNodeInstanceOnPoints", Points=geo, Rotation=rot, Scale=g.xyz(sz, sz, sz)); g.put(n.inputs["Selection"], g.math("COMPARE", w, float(j), .1)); oi = g.node("GeometryNodeObjectInfo", Object=a); oi.inputs["As Instance"].default_value = True; g.put(n.inputs["Instance"], g.out(oi, "Geometry")); g.t.links.new(n.outputs[0], js.inputs[0])
            return g.store(S(g, js.outputs[0]), "age", kk)
        modifier(s, f"time_tw{i:03d}", b); out.append(o)
    print(f"tree: {tot} points of bark, {tw} sprigs", flush=True); return dict(ages=out, k=k, p=p, H=H)


def seed_husk(p, store):
    """The seed it all came from, split open."""
    u, v = np.meshgrid(np.linspace(0, 1, 24), np.linspace(-.5 * math.pi, .5 * math.pi, 18), indexing="ij"); a = u * 2 * math.pi
    def b(g): co = g.out(g.node("ShaderNodeTexCoord"), "Object"); n = g.noise(g.vec("MULTIPLY", co, (6, 1.5, 6)), 4, 6); return principled(g, Base_Color=g.ramp(n, [(.2, (.07, .025, .012)), (.8, (.34, .15, .06))]), Roughness=.38, Coat_Weight=.4, Coat_Roughness=.2, Normal=g.bump(n, .4, .03))
    m = material("time_seed", b)
    for e in (-1, 1):
        P = np.stack([e * np.abs(np.cos(v)) * np.cos((a - math.pi) / 2) * .30, np.sin(v) * .52, np.cos(v) * np.sin((a - math.pi) / 2) * .30], -1).reshape(-1, 3); o = obj(f"time_seed{e}", mesh(f"time_seed{e}", P, grid_faces(24, 18), m)); s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = .035; o.scale = (2.0,) * 3; o.location = p + 2.0 * np.array([e * .10, -.05, .06]); o.rotation_euler = (.2, e * .5, .3)


LEAVES = (2362, 2438)       # own frames: behind us and out of the picture it shrinks away softly (its shade lies on the row and the tower; until 22 December it vanished from one picture to the next)


def animate(h, f0, f1):
    """The ages rise one after another just ahead of us, like a wave that runs from the seed to the giant."""
    import clock
    T = np.arange(f0 - 1, f1 + 2) / 60; gone = np.array([1 - .9999 * clock.smoother(*LEAVES, t * 60) for t in T])
    for e in (-1, 1): look.keys(bpy.data.objects[f"time_seed{e}"], "scale", f0 - 1, np.stack([2.0 * gone] * 3, 1))
    for o, k in zip(h["ages"], h["k"]):
        t0 = RISE[0] + RISE[1] * k; big = 1 + YOUNG * max(0.0, 1 - k / .42); s = np.array([big * clock.smoother(t0, t0 + RISE[2], u) * (1 + .05 * math.sin(math.pi * min(1, max(0, (u - t0 - .45) / .6)))) + .0005 for u in map(when, T)]) * gone; w = s * (.6 + .4 * np.minimum(1, s / big)); look.keys(o, "scale", f0 - 1, np.stack([w, w, s], 1))
