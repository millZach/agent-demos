"""Macaws feather by feather, coats for the jaguar and the whale, leaves made of feathers, blossoms made of butterfly wings."""
import math
import numpy as np
import bpy
import look
from tm_nodes import *
import tm_ribbon


def feather(n=6, w=.13):
    s = np.linspace(0, 1, n); q = w * np.minimum(1, s * 5) ** .6 * (1 - s ** 5) ** .8 * (.75 + .5 * s); q[-1] = w * .15; c = np.stack([0 * s, s, -.06 * s * s], 1); return np.stack([c + np.stack([-q, 0 * s, -.25 * q], 1), c, c + np.stack([q, 0 * s, -.25 * q], 1)], 1).reshape(-1, 3), grid_faces(n, 3)


def frame(d, up):
    d = d / np.linalg.norm(d); x = np.cross(d, up); x /= np.linalg.norm(x) + 1e-6; return np.stack([x, d, np.cross(x, d)], 1)


class Heap:
    def __init__(s): s.v, s.f, s.a, s.n = [], [], {}, 0
    def put(s, v, f, **a):
        s.v.append(v); s.f.append(np.asarray(f) + s.n); s.n += len(v)
        for k, x in a.items(): s.a.setdefault(k, []).append(np.broadcast_to(np.asarray(x, float), (len(v),)))
    def mesh(s, name, mat):
        q = [f for f in s.f if f.shape[1] == 4]; t = [f for f in s.f if f.shape[1] == 3]; return mesh(name, np.concatenate(s.v), [np.concatenate(x) for x in (q, t) if x], mat, {k: np.concatenate(x) for k, x in s.a.items()})


def macaw(ph, mat, name):
    """About .9 m long, flying along +y. part: 0 body, 1 small coverts, 2 middle row, 3 flight feathers, 4 bill, 5 face, 6 eye"""
    H = Heap(); fe, ff = feather(); w = 2 * math.pi * ph; t = np.linspace(0, 1, 30); r = np.interp(t, [0, .08, .16, .24, .34, .5, .7, .9, 1], [.012, .046, .056, .046, .064, .084, .070, .036, .02]); y = .36 - .62 * t; z = .035 * np.exp(-((t - .1) / .12) ** 2) - .02 * np.sin(t * 3); a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    v = np.stack([np.outer(r, np.cos(a)) * .92, np.repeat(y[:, None], 20, 1), np.outer(r, np.sin(a)) + z[:, None]], -1).reshape(-1, 3); pt = np.where((v[:, 1] > .285) & (np.abs(v[:, 0]) > .022) & (v[:, 2] < z.max() + .025), 5, 0); H.put(v, grid_faces(30, 20, close_v=True), part=pt, tone=np.repeat(t, 20))
    s = np.linspace(0, 1, 9); br = .036 * (1 - s) ** .7 + .002; ba = -s * 1.9; c = np.array([0, .350, .040]) + np.stack([0 * s, .052 * np.sin(-ba), .046 * (np.cos(ba) - 1)], 1); m = 10; b2 = np.linspace(0, 2 * math.pi, m, endpoint=False); H.put((c[:, None] + np.stack([np.outer(br * .62, np.cos(b2)), np.outer(br, np.sin(b2)) * .3, np.outer(br, np.sin(b2))], -1)).reshape(-1, 3), grid_faces(9, m, close_v=True), part=4, tone=0)
    for j in range(9):
        e = (j - 4) / 4; d = np.array([e * .16, -1, -.06 - .05 * abs(e)]); H.put(np.array([e * .02, -.22, .0 - .006 * abs(j - 4)]) + fe * (.62 - .26 * abs(e)) * [.55, 1, 1] @ frame(d, np.array([0, 0, 1.])).T, ff, part=3 if abs(e) > .5 else 0, tone=1)
    up = 42 * math.sin(w) + 10; bend = 26 * math.sin(w - 1.0) - 8
    for e in (-1, 1):
        def R(q): c_, s_ = math.cos(math.radians(q)), math.sin(math.radians(q)); return np.array([e * c_, 0, s_])
        S0 = np.array([e * .055, .13, .045]); El = S0 + R(up) * .17 + [0, -.03, 0]; Wr = El + R(up + bend * .5) * .20 + [0, .055, 0]; Tp = Wr + R(up + bend) * .14 + [0, .01, 0]; line = np.array([S0, El, Wr, Tp]); cum = np.array([0, .3, .68, 1.0])
        at = lambda q: np.array([np.interp(q, cum, line[:, k]) for k in range(3)]); wd = lambda q: R(up + bend * q)
        for row, (cnt, ln, back, part, wdt) in enumerate(((21, .40, .0, 3, 1.0), (19, .22, .008, 2, 1.1), (17, .13, .016, 1, 1.2), (15, .085, .022, 1, 1.3))):
            for i in range(cnt):
                q = (i + .5) / cnt; out = wd(q); sp = np.clip((q - .60) / .40, 0, 1); d = np.array([0, -1., 0]) * (1 - .82 * sp ** 1.3) + out * (.10 + 1.05 * sp ** 1.2); n = np.cross(out, [0, 1., 0]) * -e; l = ln * (1 + .55 * math.sin(sp * 2.4)) * (.80 + .3 * q) * (1.0 if row == 0 else 1 - .1 * q); H.put(at(q) + n * back + fe * l * [wdt * .8, 1, 1] @ frame(d, n).T, ff, part=part, tone=q)
    return H.mesh(name, mat)


def macaw_mat():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); p, tone, rnd = g.attr("part"), g.attr("tone"), g.attr("rnd", "INSTANCER"); wave = g.attr("wave", "INSTANCER"); on = lambda k: g.math("COMPARE", p, float(k), .5); alt = g.step(.49, .51, g.frac(rnd * 3.0)); n = g.noise(co, 60, 3)
        red = g.mix(alt, (.86, .055, .020), (.98, .48, .03)); mid = g.mix(alt, (1.0, .62, .04), (.12, .50, .10)); fl = g.mix(g.step(.2, .9, tone), g.mix(alt, (.02, .40, .42), (.90, .16, .05)), (.05, .34, .30)); c = g.mix(on(1), red, red); c = g.mix(on(2), c, mid); c = g.mix(on(3), c, fl); c = g.mix(on(4), c, (.55, .48, .38)); c = g.mix(on(5), c, (.86, .80, .74)); belly = g.step(.0, -.03, g.sep(co)[2]) * on(0) * alt; c = g.mix(belly, c, (.98, .56, .03))
        s = principled(g, Base_Color=c, Roughness=.5, Sheen_Weight=.3, Normal=g.bump(n, .3, .004)); s = mixs(g, .28, s, transl(g, g.mix(1.0, c, (1.6, 1.4, 1.2), "MULTIPLY"))); return add(g, s, emit(g, g.mix(.5, c, (1, .55, .18)), wave))
    return material("time_macaw", b)


def coat(name, kind):
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); reg = g.attr("reg"); wave = g.attr("wave", "INSTANCER"); on = lambda k: g.math("COMPARE", reg, float(k), .5); x, y, z = g.sep(co); n = g.noise(co, 22, 5)
        if kind == "jaguar":
            q = g.vec("ADD", co, g.vec("SCALE", g.noise(co, 9, 2, out=1), scale=.035)); d = g.voronoi(q, 11.5, Randomness=.8); ring = g.step(.20, .25, d) * g.step(.44, .37, d) * g.step(.36, .50, g.noise(co, 21, 2)); dot = g.step(.09, .05, d); c = g.mix(n, (.62, .30, .075), (.80, .46, .15)); c = g.mix(g.step(.25, .20, d) * .4, c, (.48, .20, .05)); c = g.mix(on(6), c, (.86, .74, .55)); c = g.mix(g.clamp(ring + dot) * .90, c, (.10, .040, .014)); c = g.mix(on(7), c, (.03, .018, .012)); c = g.mix(on(5), c, (.75, .50, .06)); bm = g.bump(g.noise(g.vec("MULTIPLY", co, (1, .25, 1)), 90, 3), .5, .006); s = principled(g, Base_Color=c, Roughness=.62, Sheen_Weight=.4, Sheen_Tint=(1, .8, .5, 1), Normal=bm)
        else:
            gr = g.math("ABSOLUTE", g.sin(x * 26.0)); th = on(6) * g.step(-.1, -.5, z); c = g.mix(n, (.11, .17, .25), (.20, .29, .37)); c = g.mix(on(6) * g.step(.35, .6, n + .12), c, (.72, .74, .74)); c = g.mix(th * g.step(.35, .0, gr) * .6, c, (.05, .06, .08)); sp = g.voronoi(co, 5.0); c = g.mix(g.step(.12, .08, sp) * .6, c, (.72, .72, .68)); s = principled(g, Base_Color=c, Roughness=.28, Specular_IOR_Level=.6, Coat_Weight=.4, Coat_Roughness=.12, Normal=g.bump(gr * th + n * .15, .5, .05))
        return add(g, s, emit(g, g.mix(.4, c, (1, .50, .16)), wave * .8))
    return material(name, b)


def featherleaf(mat, seed=0):
    """A broad leaf, 1 unit long, made of overlapping green feathers."""
    H = Heap(); r = np.random.default_rng(seed); fe, ff = feather(6, .16)
    for i in range(17):
        s = .04 + .93 * i / 16; w = .46 * math.sin(math.pi * s ** .62) ** .8 + .06; base = np.array([0, s * .92, .10 * math.sin(s * 3) - .22 * s * s])
        for e in (-1, 1):
            for lay in (0, 1): d = np.array([e * (1.0 - .45 * s), .35 + .7 * s, .22 - .1 * lay]); H.put(base + [0, -.012 * lay, .008 * lay] + fe * w * r.uniform(.92, 1.08) * (1.25 if lay == 0 else .72) * [1.15, 1, 1] @ frame(d, np.array([0, 0, 1.])).T, ff, tone=r.random(), part=float(lay))
    H.put(np.array([0, .86, -.12]) + fe * .22 @ frame(np.array([0, 1, -.3]), np.array([0, 0, 1.])).T, ff, tone=.5, part=0.); n = 14; s = np.linspace(-.35, .97, n); P = np.stack([0 * s, s * .92, np.where(s > 0, .10 * np.sin(s * 3) - .22 * s * s, -.5 * s * s) + .012], 1); a = np.linspace(0, 2 * math.pi, 6, endpoint=False); H.put((P[:, None] + np.stack([np.cos(a), 0 * a, np.sin(a)], 1)[None] * np.interp(s, [-.35, .97], [.022, .005])[:, None, None]).reshape(-1, 3), grid_faces(n, 6, close_v=True), tone=.2, part=2.)
    return H.mesh(f"time_featherleaf{seed}", mat)


def featherleaf_mat():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); t, p, rnd = g.attr("tone"), g.attr("part"), g.attr("rnd", "INSTANCER"); wave = g.attr("wave", "INSTANCER"); n = g.noise(co, 5, 4); c = g.ramp(g.clamp(t * .45 + n * .5 + rnd * .25 - .1), [(0, (.10, .30, .025)), (.4, (.20, .48, .035)), (.75, (.40, .66, .06)), (1, (.16, .56, .20))]); c = g.mix(g.math("COMPARE", p, 2.0, .5), c, (.30, .20, .07))
        s = principled(g, Base_Color=c, Roughness=.4, Sheen_Weight=.3, Normal=g.bump(g.noise(co, 60, 2), .3, .01)); s = mixs(g, .52, s, transl(g, g.mix(1.0, c, (1.7, 1.45, .7), "MULTIPLY"))); return add(g, s, emit(g, g.mix(.5, c, (1, .62, .18)), wave * .8))
    return material("time_featherleaf", b)


def wingflower(mat, seed=0):
    """A blossom, 1 unit in radius, whose petals are butterfly wings. Opens along +z."""
    H = Heap(); r = np.random.default_rng(seed); e0, e1 = tm_ribbon.outline(True)[::4], tm_ribbon.outline(False)[::4]
    for lay, (cnt, ln, tilt) in enumerate(((7, 1.0, .20), (7, .80, .55), (5, .50, .95))):
        for i in range(cnt):
            e = e0 if (i + lay) % 2 else e1 * [1.15, 1.15]; e = e - [0, .12]; nr = 7; fr = np.linspace(0, 1, nr) ** .8; P = e[None] * fr[:, None, None]; x, y = P[..., 0], P[..., 1]; v = np.stack([x, y, .28 * x * x - .25 * y * y], -1).reshape(-1, 3) * ln; a = 2 * math.pi * (i + .5 * lay) / cnt + r.uniform(-.1, .1); q = tilt + r.uniform(-.1, .1); ca, sa, cq, sq = math.cos(a), math.sin(a), math.cos(q), math.sin(q); Ry = np.array([[cq, 0, -sq], [0, 1, 0], [sq, 0, cq]]); Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
            ang = np.arange(60) / 60; H.put(v @ Ry.T @ Rz.T + [0, 0, .03 * lay], grid_faces(nr, 60, close_v=True), out=np.repeat(fr, 60), vein=np.tile(np.abs(((ang * 11 + .15) % 1) - .5) * 2, nr), lay=float(lay))
    fe, ff = feather(4, .06)
    for i in range(22): a = i * 2.4; el = 1.5 - .9 * i / 22; H.put(fe * .30 @ frame(np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]), np.array([.1, .3, 1.])).T, ff, out=0., vein=.5, lay=3.)
    return H.mesh(f"time_wingflower{seed}", mat)


def wingflower_mat():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); o, v, l, rnd = g.attr("out"), g.attr("vein"), g.attr("lay"), g.attr("rnd", "INSTANCER"); wave = g.attr("wave", "INSTANCER"); n = g.noise(co, 7, 4)
        c = g.ramp(rnd, [(0, (.90, .10, .36)), (.24, (.98, .36, .40)), (.42, (1.0, .50, .06)), (.58, (.98, .80, .62)), (.74, (1.0, .30, .22)), (.90, (.62, .22, .92))], "CONSTANT"); c = g.mix(g.step(.55, .0, o + n * .2) * .75, c, (1.0, .72, .22)); c = g.mix(g.step(.86, .97, o + (n - .5) * .12) * .8, c, g.mix(.62, c, (.34, .03, .14))); c = g.mix(g.step(.10, .02, v) * .45, c, g.mix(.6, c, (.42, .05, .12))); c = g.mix(g.math("COMPARE", l, 3.0, .5), c, (1.0, .66, .10))
        s = principled(g, Base_Color=c, Roughness=.45, Sheen_Weight=.4, Normal=g.bump(v, .3, .02)); s = mixs(g, .42, s, transl(g, g.mix(1.0, c, (1.3, 1.2, 1.1), "MULTIPLY"))); return add(g, s, emit(g, g.mix(.35, c, (1, .62, .25)), wave))
    return material("time_wingflower", b)


def animals(store):
    d = np.load(f"{look.HERE}/assets/time/animals.npz"); jm, wm, mm = coat("time_jaguar", "jaguar"), coat("time_whale", "whale"), macaw_mat(); out = {"jaguar": [], "whale": [], "macaw": []}
    for i in range(12):
        for k, m in (("jaguar", jm), ("whale", wm)): n = f"{k}{i:02d}"; out[k].append(obj("time_" + n, mesh("time_" + n, d[n + "_v"], d[n + "_f"], m, {"reg": d[n + "_c"].astype(float)}), store))
        out["macaw"].append(obj(f"time_macaw{i:02d}", macaw(i / 12, mm, f"time_macaw{i:02d}"), store))
    return out
