"""World 6: inside an opal. The cave itself is shaped by cave.py (worlds2/_data/cave.npz)."""
import math
import numpy as np
import bpy
from kit import *
import things
from glide import glide

EYE, GATE = 2.8, (0.0, 15.2, 3.0)
FIRE = [(0, lin("#ff2a1f")), (.17, lin("#ff8a1a")), (.32, lin("#f2dc2c")), (.48, lin("#27d86a")), (.64, lin("#12b9e6")), (.80, lin("#2a4dff")), (1, lin("#b23cf0"))]


def fire(g, P, V, Nn, layers=((.05, .8, .34), (.12, 2.6, 1.0), (.55, 6.5, .8)), cut=(.46, .74), spread=1.25):
    """The play of colour in an opal: broad sheets of pure colour deep in the stone, broken up into tiles that are each turned a little differently. Which colour, and whether it lights up at all, hangs on the angle we look from.
    -> (colour, how much)"""
    vn = g.dot(V, Nn); r = g.unit((V * -.72) - g.scale(Nn, .69 - vn * .30)); tot = None; amt = None
    for i, (depth, size, w) in enumerate(layers):
        q = P + r * depth; bend = g.noise3(q, .42 / size, 2) * 2.6; q2 = q + g.noise3(q, 1.6 / size, 3) * (size * .5); vo = g.n("ShaderNodeTexVoronoi", {"Vector": q2 * (1, 1, .62), "Scale": 2.6 / size, "Smoothness": .38}, feature="SMOOTH_F1"); tile = vo["Color"] - (.5, .5, .5)
        ax = g.unit(bend + tile * .55 + (.0, .25, .1)); m = g.dot(ax, r) * .5 + .5; seam = g.step(.0, .16, g.n("ShaderNodeTexVoronoi", {"Vector": q2 * (1, 1, .62), "Scale": 2.6 / size}, feature="DISTANCE_TO_EDGE")[0]); silk = .70 + .6 * g.noise(q * (1, .35, 2.4), 9 / size, 3, .6)
        on = g.step(cut[0], cut[1], g.noise(q + r * 1.2, .75 / size, 3, .55) + tile.x * .28 + (m - .5) * .35); a = on * (.80 + .20 * seam) * silk * w * (.62 + 1.1 * g.max(tile.z + .3, 0.0)); col = g.ramp(g.fract(m * spread + tile.y * .10 + i * .37), FIRE, "LINEAR"); k = g.scale(col, a); tot = k if tot is None else tot + k; amt = a if amt is None else amt + a
    return tot, g.clamp(amt)


def build(q="final"):
    W = World(6, "opal", (0, 40), lin("#e6d3d6"), lin("#ffe2b8"), .0040, start=10, reach=3, most=.42, eye=EYE); r = rng(6)

    def sky(g, d):
        from w5 import seasky
        return seasky(g, g.unit(d * (1.0, 1.0, .8) + (0.0, 0.0, .02)), unit([.30, 1.0, .22])) * 1.25
    W.dome(sky); D = np.load(f"{HERE}/worlds2/_data/cave.npz"); v, f, ho = D["v"], D["f"], D["honey"]

    # lights: the sky hole ahead, and lamps that stand behind the stone and make it glow
    W.key(26, (1.0, .90, .74), 9, way=(.02, .30, 1.0))
    soft = [("over", (0, 7, 7.2), 150, (1, .93, .84), 2.2), ("beyond", (-1, 24, 5.0), 2100, (1, .84, .62), 2.5), ("left", (-9.5, 10, 5.5), 130, (.70, .86, 1), 1.6), ("right", (9.0, 14, 5.8), 150, (1, .76, .60), 1.6), ("deep", (4, 38, 5), 1400, (1, .90, .78), 3.0), ("back", (0, -3.5, 5.0), 130, (1, .94, .88), 2.0)]
    for n, p, w, c, s in soft:
        W.lamp(n, p, w, c, s).visible_glossy = n == "beyond"
    glow = np.zeros((len(v), 3)); src = [((-13.5, 6, 3), 5.0, (1, .62, .34)), ((13.5, 11, 4.5), 5.5, (1, .52, .42)), ((-12, 27, 6), 7, (1, .74, .40)), ((0, 16, 9.6), 4.6, (.55, .80, 1)), ((12.5, 24, 3), 6, (.52, .92, .86)), ((0, 15.6, 3.4), 4.2, (1.25, .86, .56)), ((0, 46, 5), 12, (1, .80, .52)), ((-6, 1, 9), 5, (.98, .60, .72)), ((8, 2, -1.4), 4.5, (.45, .85, 1)), ((-6, 11, -1.6), 4.5, (1, .72, .40)), ((3, 9, -1.8), 3.6, (.70, .62, 1))]
    for c, rad, col in src:
        glow += np.exp(-(np.linalg.norm(v - c, axis=1) / rad) ** 2)[:, None] * np.array(col)
    glow *= (.62 + .5 * fbm(v / 2.4, 71, 3))[:, None]
    m, g, fin = W.mat("opal"); P = g.here(); V = g.view(); Nn = g.normal(); ho_ = g.attr("honey"); gl = g.attr("glow", 1); col, amt = fire(g, P, V, Nn); vein = g.noise(P + g.noise3(P, .5, 3) * 1.6, .55, 7, .6); rim = 1.0 - g.abs(g.dot(V, Nn))
    milk = g.mix(g.mix(lin("#dfe6f4"), lin("#8fb8ee"), g.step(.40, .64, vein)), lin("#f5b9a8"), g.step(.54, .70, g.noise(P, .22, 3))); amber = g.mix(lin("#e08a1e"), lin("#ffcf6a"), g.step(.35, .7, g.noise(P * (1, 1, .22), 2.2, 4))); milk = g.mix(milk, amber, ho_ * .92)
    nrm = g.bump(g.noise(P, 3.0, 4) + .25 * g.noise(P, 16.0, 3), .10, .05); k = amt * (1.0 - ho_ * .85); body = g.pbr(g.mix(milk * .33, col * .45, k * .85), .22, nrm, Subsurface_Weight=.3, Subsurface_Radius=(1.0, .7, .5), Subsurface_Scale=.35, Coat_Weight=1.0, Coat_Roughness=.03, Coat_IOR=1.5, Specular_IOR_Level=.5)
    inner = g.scale(g.mix(gl, g.mix(lin("#ff9d2a"), lin("#ff7a10"), rim), ho_ * .8) * .23, .40 + .85 * rim) * (1.0 - k * .6) + g.scale(col, k * 1.0); fin(g.plus(body, g.glow(inner, 1.0)))
    W.add(mesh(W.id + "_cave", v, f, m, attrs=dict(honey=ho, glow=glow)))

    # clear water
    m, g, fin = W.mat("pool"); p = g.here(); T = g.time(); rip = g.noise(g.xyz(p.x * 1.3, p.y * 1.3, T * .7), 1.0, 3) + .35 * g.sin(g.length(p * (1, 1, 0) - (W.root.location.x, 0, 0)) * 3.0 - T * (2 * math.pi / clock.MUSIC)); nrm = g.bump(rip, .16, .05); fr = g.fres(1.33, nrm); fin(g.blend(g.clear(lin("#a9f2ee")), g.gloss((1, 1, 1), .01, nrm), g.clamp(fr * 1.1)))
    n = 7; shafts(W, "beam", np.c_[3.4 + r.normal(0, .8, n), 20.6 + r.normal(0, .9, n), np.full(n, 13.0)], (-.10, -.26, -1.0), 14.0, r.uniform(.5, 1.3, n), (1.0, .88, .66), .55, 6)
    W.add(mesh(W.id + "_pool", [(-18, -7.5, 0), (15.5, -7.5, 0), (15.5, 51, 0), (-18, 51, 0)], np.array([[0, 1, 2, 3]]), m))
    _gate(W, r); W.lamp("face", (0, 4.5, EYE + 1.6), 260, (1, .93, .86), 1.6)
    import beings
    beings.newt_mats(W, fire); W.greet = []
    for i, (x, y, z, f, s, a, b) in enumerate([(2.7, 11.8, .1, 164, 1.32, "#ff9a98", "#ff3a5e"), (-2.75, 11.0, -.1, 196, 1.25, "#b49cff", "#ff6a2c"), (-4.0, 12.2, .0, 190, .72, "#ffbf6e", "#ff4a80"), (4.0, 10.7, -.05, 152, .68, "#7fd8e8", "#ff5a3a")]):
        root, ob = beings.newt(W, f"newt{i}", 21 + i, lin(a), lin(b), (x, y, z), f, s); W.greet.append((ob, root, (.44, .54, .38, .62)[i]))
    return W.out(glide(GATE[1], EYE, GATE[2]), views=[((0, .3, EYE), (0, -3, 0)), ((-1.2, 1, EYE + 1), (14, -10, 0)), ((1.2, 2, EYE), (-26, -4, 0)), ((0, 5, EYE), (0, 0, 0)), ((0, 4, EYE + 1.5), (30, -8, 0)), ((-1, 7, EYE - .8), (18, 4, 0)), ((-5.5, 16.5, EYE + .3), (-6, 4, 0)), ((2, 18, EYE + 1), (4, 2, 0))])


def lips(k, n=160, m=22, R=2.95, seed=3):
    """The opal lids round the hole. k = 0: a narrow almond like an eye half shut, 1: a wide round hole."""
    w = np.arange(n) * 2 * math.pi / n; c, s = np.cos(w), np.sin(w); a, b = 1.05 + (2.0 - 1.05) * k, .46 + (1.95 - .46) * k; p = 1 + .9 * (1 - k); hx = a * np.sign(c) * np.abs(c) ** 1.0; hz = b * s * np.abs(s) ** (.35 * (1 - k)); hx, hz = hx * (1 + .03 * np.sin(5 * w + 1)), hz * (1 + .04 * np.sin(3 * w)); t = np.linspace(0, 1, m)
    ox, oz = R * c, R * s; X_ = hx[:, None] + (ox - hx)[:, None] * t; Z = hz[:, None] + (oz - hz)[:, None] * t; fold = .05 * np.sin(w * 13 + 2 * np.sin(w * 2))[:, None] * np.sin(t * math.pi); front = -.50 * np.sin(np.clip(t, 0, 1) ** .62 * math.pi) * (1 - .30 * k) - .06 + .30 * t ** 3 + fold; back = .34 + .05 * np.sin(t * math.pi)
    v = np.concatenate([np.stack([X_, front, Z], -1).reshape(-1, 3), np.stack([X_, np.broadcast_to(back, X_.shape), Z], -1).reshape(-1, 3)]); return v


def _gate(W, r):
    gx, gy, gz = GATE; v, f, u = disc(2.7); m, g, fin = W.mat("window", air=False); fin(W.portal(g)); o = W.add(mesh(W.id + "_gate", v, f, m)); o.location = (gx, gy + .12, gz); W.gates.append(o)
    m, g, fin = W.mat("lids"); P = g.own(); V, Nn = g.view(), g.normal(); L_ = g.max(g.length(P * (1, 0, 1)), .05); PP = g.xyz(P.x / L_ * 2.6, L_ * .55 + P.y, P.z / L_ * 2.6); fib = g.noise(g.xyz(P.x / L_ * 9.0, L_ * .5, P.z / L_ * 9.0), 2.2, 5, .6); col, amt = fire(g, PP, V, Nn, ((.06, 1.5, 1.0), (.22, 3.4, .8)), (.38, .72)); amt = g.clamp(amt * (.45 + 1.1 * fib)); t = g.attr("t"); rim = g.step(.42, .0, t); milk = g.mix(lin("#f6efe6"), lin("#ffd9a8"), rim); body = g.pbr(g.mix(milk * .62, col * .6, amt * .8), .18, None, Subsurface_Weight=.4, Subsurface_Radius=(1, .6, .4), Subsurface_Scale=.2, Coat_Weight=1.0, Coat_Roughness=.02)
    fin(g.plus(body, g.glow(g.scale(col, amt * .6) + g.scale(g.xyz(1.0, .60, .25), rim * 1.1) + g.scale(milk, .16), 1.0))); n, k = 160, 22; a = lips(0); f = grid_faces(k, n, True); idx = lambda q: (q % n) * k + q // n                                      # rows run along the ring
    f1 = grid_faces(n, k); f1 = np.concatenate([f1, np.stack([(n - 1) * k + np.arange(k - 1), (n - 1) * k + np.arange(1, k), np.arange(1, k), np.arange(k - 1)], 1)]); N_ = n * k; i = np.arange(n); j = (i + 1) % n; hem = np.stack([i * k, i * k + N_, j * k + N_, j * k], 1); f = np.concatenate([f1, f1[:, ::-1] + N_, hem])
    o = mesh(W.id + "_lids", a, f, m, attrs=dict(t=np.tile(np.linspace(0, 1, k), n * 2))); W.add(o); o.location = GATE; o.shape_key_add(name="shut")
    for q in (.5, 1.0):
        sk = o.shape_key_add(name=f"open{q}"); sk.data.foreach_set("co", lips(q).astype(np.float32).ravel())
    W.lids = o


def animate(h, f0, f1):
    import greet
    W = h["W"]; k = np.array([clock.smoother(0, 1, x) for x in greet.opening(6, np.arange(f0 - 1, f1 + 2))]); ks = W.lids.data.shape_keys
    import beings
    for ob, root, best in W.greet:
        beings.keys(ob, root, 6, best, f0, f1)
    look.keys(ks, 'key_blocks["open0.5"].value', f0 - 1, 1 - np.abs(np.clip(k, 0, 1) * 2 - 1)); look.keys(ks, 'key_blocks["open1.0"].value', f0 - 1, np.clip(k * 2 - 1, 0, 1))


VIEWS = dict(a=((0, 0, 3), (0, 15, 3), 70), b=((0, 6, 2.9), (0, 15, 3), 70), c=((-1.2, 1, 4), (5, 20, 1.5), 70), d=((1, 4, 3), (-8, 12, 3), 60), g=((1.0, 7.2, 2.5), (3.0, 11.7, 1.6), 38), h=((-1, 6.2, 2.4), (-3.3, 11, 1.4), 38))
