"""World 4: the valley of feathers."""
import math
import numpy as np
import bpy
from kit import *
import things

GATE = 12.2; EYE = 4.0


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); m = 3.0 * np.sin(y / 31 + .4) * ss(4, 60, np.abs(y)); d = np.abs(x - m); left = x < m
    h = 2.2 * ss(1, 8, d) + np.where(left, 17, 14) * ss(6, 34, d) ** 1.2 + np.where(left, 24, 40) * ss(38, 150, d) + 40 * ss(150, 380, d)
    h = h + fbm2(x, y, 46, 3, 3) * 9 * ss(8, 60, d) + fbm2(x, y, 13, 9, 3) * 2.4 * ss(6, 26, d) + fbm2(x, y, 5, 5, 2) * .35
    c = ss(.02, .30, fbm2(x, y, 38, 21, 2)) * ss(16, 34, d); h = h + c * 9 * ss(20, 30, d + 6 * fbm2(x, y, 9, 4, 2))                       # cliffs
    return h + 46 * ss(150, 330, y) * (1 - .55 * np.exp(-((x + 40) / 60) ** 2)) - .4 + 1.25 * np.exp(-(((y - GATE - 1.5) / 5.5) ** 2 + (x / 7) ** 2))


def slope(x, y, e=.4):
    return (ground(x + e, y) - ground(x - e, y)) / (2 * e), (ground(x, y + e) - ground(x, y - e)) / (2 * e)


RUBY, ROSE, CORAL, FLAME = lin("#c4123f"), lin("#ff5d86"), lin("#ff7e5c"), lin("#ff9a3d")
EMER, TEAL, COBALT, VIOLET, GOLD, CREAM = lin("#1fc065"), lin("#00c4c0"), lin("#2468f0"), lin("#a04be0"), lin("#f2b52a"), lin("#ffe6cf")


def colours(x, y, h, r):
    """Coat of the valley, in soft patches like a bird's: which colour, and which colour it flares to."""
    f = fbm2(x, y, 26, 31, 2) * 1.15 + .16 * np.sin(h / 5.0) + .035 * r.normal(0, 1, len(x)); n = len(x)
    pal = np.array([CORAL, ROSE, RUBY, VIOLET, COBALT, TEAL, EMER, GOLD, CORAL]); fl = np.array([FLAME, lin("#ff9f86"), FLAME, ROSE, TEAL, EMER, GOLD, FLAME, ROSE])
    k = np.clip((f + .62) / 1.24, 0, .9999) * (len(pal) - 1); i = k.astype(int); u = ss(.3, .7, k - i)[:, None]
    a, b = pal[i] * (1 - u) + pal[i + 1] * u, fl[i] * (1 - u) + fl[i + 1] * u; g = r.uniform(.8, 1.15, (n, 1)); iris = np.interp(k, [0, 1, 2, 3, 4, 5, 6, 7, 8], [.1, .15, .75, .8, .9, .9, .85, .45, .1]); return np.c_[a * g, iris], np.c_[b * g, r.random(n)]


def coat(W, name="coat"):
    """Shader of all patch feathers: soft light through the vane, and a colour that flares when the light and the eye line up."""
    m, g, fin = W.mat(name); a = g.attr("col", 0, True); iris = g.attr("col", 3, True) if False else g.n("ShaderNodeAttribute", attribute_name="col", attribute_type="INSTANCER")["Alpha"]; b = g.attr("col2", 0, True)
    t, r, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); uv = g.uv(); nv = g.abs(g.dot(g.normal(), g.view()))
    flare = g.step(.35, .95, nv + (r - .5) * .22); c = g.mix(b, a, g.step(.0, .75, flare)); dark = g.mixf(1.0, .55, iris * (1.0 - flare)); c = c * dark
    c = c * (.78 + .44 * r); c = g.mix(c, CREAM, g.step(.90, 1.0, t) * .18 * (1.0 - iris)); c = g.mix(c, g.mix(a, lin("#f0c8b0"), .5), g.step(.26, .08, uv.y) * .6); c = g.mix(c, lin("#f3dfc4"), sh * .85)
    line = g.sin(t * 160.0) * .5 + .5; body = g.pbr(c, g.mixf(.68, .32, iris), Metallic=iris * .62 * (1.0 - sh), Sheen_Weight=.15, Sheen_Roughness=.4, Sheen_Tint=g.mix(c, (1, 1, 1), .5), normal=g.bump(line, .12, .01), Specular_IOR_Level=.28)
    return fin(g.blend(body, g.through(g.mix(a, b, .25)), g.mixf(.46, .20, iris)))


def eyecoat(W):
    """The peacock's eye on its stem of loose bronze-green barbs."""
    m, g, fin = W.mat("eye"); uv = g.uv(); t, r, sh, ey = g.attr("t"), g.attr("r"), g.attr("shaft"), g.attr("eye"); x = uv.x - .5; y = uv.y; nv = g.abs(g.dot(g.normal(), g.view()))
    e = g.length(g.xyz(x * 2.1, (y - .875) * 8.6 + g.abs(x) * .35, 0.0)) + (r - .5) * .05 + (nv - .6) * .10
    c = g.ramp(e, [(0, lin("#1b0f6e")), (.20, lin("#1a1a9a")), (.27, lin("#0086cf")), (.42, lin("#00c0b8")), (.48, lin("#a8571a")), (.64, lin("#e0a336")), (.71, lin("#8fcf3a")), (.80, lin("#1f9a55")), (.95, lin("#a8892c"))])
    low = g.mix(lin("#0fae7c"), lin("#a8a83a"), g.step(.35, 1.05, nv + (r - .5) * .6)); c = g.mix(low, c, ey); c = g.mix(c, lin("#f0dcc0"), sh * .8)
    return fin(g.blend(g.pbr(c * 1.05, .34, Metallic=.55 * (1.0 - sh), Specular_IOR_Level=.6), g.through(c * 1.1), .34))


def build(q="final"):
    W = World(4, "feathers", (-9, 25), lin("#dba6c0"), lin("#ffcb84"), .0030, start=12, reach=8, most=.86); r = rng(4)
    W.key(7.8, (1.0, .79, .54), 5)
    W.key(1.0, (.80, .88, 1.0), 60, name="skyfill", way=(.35, -.5, .8))

    def sky(g, d):
        up = g.clamp(d.z); c = g.ramp(up, [(0, lin("#ffc79a")), (.07, lin("#ffdcb8")), (.19, lin("#a6d8f6")), (.42, lin("#4fa8f0")), (1, lin("#2273d8"))])
        p = d / (g.max(d.z, 0.0) + .22); w = g.noise3(p, .8, 3) * 1.5; q = g.xyz(p.x * .50 + p.y * .30, p.y * 2.0 - p.x * 1.0, 0.0) + w; n1 = g.noise(q, 1.05, 9, .60); ci = g.step(.40, .74, n1) * g.step(.03, .22, d.z)                             # high thin cloud, combed like plumage
        sun = g.max(g.dot(d, W.sun.tolist()), 0.0); c = g.mix(c, g.mix(lin("#ffd3cf"), lin("#fff6e6"), g.step(.45, .8, n1)) * 1.1, ci * .62); return c + g.scale(g.xyz(1.0, .62, .30), sun ** 9 * .34 + sun ** 60 * 1.3 + sun ** 900 * 9.0)
    W.dome(sky); m = coat(W)

    # the ground itself: dark warm down under the coat
    ys = np.concatenate([np.linspace(-60, -8, 14), np.linspace(-5, 96, 92), np.linspace(100, 340, 50)]); xs = np.concatenate([-np.geomspace(330, 26, 42), np.linspace(-25, 25, 64), np.geomspace(26, 330, 42)]); xx, yy = np.meshgrid(xs, ys)
    gm, g, fin = W.mat("down"); n = g.noise(g.here(), 2.0, 5); fin(g.pbr(g.mix(lin("#8a3f45"), lin("#e8a78c"), n), .9, Sheen_Weight=.6)); W.add(mesh(W.id + "_ground", np.stack([xx, yy, ground(xx, yy) - .12], -1).reshape(-1, 3), grid_faces(len(ys), len(xs)), gm))

    for i, k in enumerate([dict(W=.62, droop=.16, nb=150, rows=4, point=.62), dict(W=.55, droop=.10, nb=150, rows=4, point=.7, side=.05), dict(W=.42, droop=.20, nb=160, rows=4, point=.85, side=-.04), dict(W=.66, droop=.24, nb=140, rows=4, point=.55, loose=.10, splits=6)]):
        v, f, u, a = things.feather(40 + i, **k); kit4 = W.part(mesh(f"{W.id}_vane{i}", v, f, m, u, a), "vanes")

    def lay(name, x, y, L, lift, wave):
        h = ground(x, y); gx, gy = slope(x, y); nrm = unit(np.stack([-gx, -gy, np.ones_like(x)], 1)); dn = np.stack([-gx, -gy - .16, np.zeros_like(x)], 1) + r.normal(0, .05, (len(x), 3)) * [1, 1, 0]; dn = unit(dn - nrm * (dn * nrm).sum(1, keepdims=True))
        th = lift * r.uniform(.85, 1.2, len(x)); ah = dn * np.cos(th)[:, None] + nrm * np.sin(th)[:, None]; up = nrm * np.cos(th)[:, None] - dn * np.sin(th)[:, None]; c, c2 = colours(x, y, h, r)
        if name != "near": m_ = c[:, :3].mean(1, keepdims=True); c[:, :3] = np.clip(m_ + (c[:, :3] - m_) * 1.3, .004, 1) * .86
        c[:, 3] *= 1.0 if name == "near" else .35                               # far slopes keep their colour instead of mirroring the pale sky
        p = np.stack([x, y, h], 1) - dn * L[:, None] * .3; s = np.stack([L * r.uniform(.85, 1.15, len(x)), L, L], 1)
        W.scatter(name, W_vanes, p, frame(up, ah), s, r.integers(0, 4, len(x)), c, sway=((1, 0, 0), wave * r.uniform(.6, 1.2, len(x)), 2.0, y / 22 + x / 60 + r.normal(0, .04, len(x))), extra=dict(col2=c2))
    W_vanes = kit4

    def plot(x0, x1, y0, y1, step):
        a, b = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)); return (a + r.uniform(-.45, .45, a.shape) * step).ravel(), (b + r.uniform(-.45, .45, a.shape) * step).ravel()
    lite = 1.0 if q == "final" else 1.35
    x, y = plot(-34, 34, -6, 80, .50 * lite); lay("near", x, y, r.uniform(1.15, 1.45, len(x)) * lite * (1 + .6 * ss(8, 30, np.abs(x))), .15, .07)
    x, y = plot(-150, 150, -20, 230, 2.0 * lite); k = ~((np.abs(x) < 34) & (y < 80)) & (np.abs(x) < 60 + y * .9); x, y = x[k], y[k]; lay("mid", x, y, r.uniform(4, 5.4, len(x)) * lite, .17, .05)
    x, y = plot(-330, 330, 0, 330, 5.2 * lite); k = ~((np.abs(x) < 150) & (y < 230)) & (np.abs(x) < 90 + y * 1.1); x, y = x[k], y[k]; k = np.hypot(x, y) < 350; x, y = x[k], y[k]; lay("far", x, y, r.uniform(11, 15, len(x)) * lite, .15, .03)

    # tall plumes standing in the valley like trees
    em = eyecoat(W); L = 1.0
    for i in range(3):
        v, f, u, a = things.peacock(80 + 7 * i); W.part(mesh(f"{W.id}_plume{i}", v, f, em, u, a), "plumes")
    n = 84; y = 3 + 100 * (np.arange(n) / n) ** 1.4 + r.uniform(-1, 1, n); sd = np.where(np.arange(n) % 2, 1, -1); x = sd * (4.6 + r.gamma(1.8, 2.6, n)); H = r.uniform(6.5, 9.5, n) * np.interp(np.abs(x), [5, 16], [.85, 1.35])
    lean = np.stack([sd * r.uniform(-.05, .22, n), r.uniform(-.2, .05, n), np.ones(n)], 1); face = np.stack([-sd * -.7 + r.normal(0, .3, n), np.ones(n) * .8, np.zeros(n)], 1)
    W.scatter("plumes", bpy.data.collections[W.id + "_plumes"], np.stack([x, y, ground(x, y) - .2], 1), frame(face, unit(lean)), H, np.arange(n) % 3, None, sway=((1, 0, .3), .035, 4.0, y / 40))

    pm, g, fin = W.mat("plush"); a = g.attr("col", 0, True); t, rr, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); c = g.mix(a, CREAM, g.step(.5, 1.0, t) * .45); c = g.mix(c, CREAM, sh * .7); fin(g.blend(g.pbr(c, .7, Sheen_Weight=.8, Sheen_Tint=(1, .9, .85)), g.through(g.mix(a, CREAM, .2)), .5))
    for i in range(3):
        v, f, u, a = things.feather(90 + i, 1, .46, 130, 7, .42, .05 * (i - 1), .1, .75, .08, .6, (66, 30), -.35, .010, 8); W.part(mesh(f"{W.id}_ostrich{i}", v, f, pm, u, a), "ostrich")
    n = 230; y = r.uniform(.5, 70, n); sd = r.choice([-1, 1], n); x = sd * (3.3 + r.gamma(1.6, 3.6, n)); H = r.uniform(1.8, 4.2, n) * np.interp(np.abs(x), [3, 9], [.6, 1.15]); out = np.stack([sd * r.uniform(-.3, .8, n), r.uniform(-.7, .4, n), np.zeros(n)], 1)
    c = np.array([CORAL, ROSE, lin("#ffb49a"), lin("#ff4f6e"), CREAM])[r.integers(0, 5, n)]; W.scatter("ostrich", bpy.data.collections[W.id + "_ostrich"], np.stack([x, y, ground(x, y) - .1], 1), frame(-unit(out) + [0, 0, .15], np.stack([out[:, 0] * .3, out[:, 1] * .3, np.ones(n)], 1)), H, r.integers(0, 3, n), c, sway=((1, 0, .4), .09, 4.0, y / 22 + r.normal(0, .06, n)))

    # birds of down
    bm, g, fin = W.mat("bird"); t = g.attr("t"); a = g.attr("col", 0, True); fin(g.plus(g.blend(g.pbr(g.mix(a, (1, .97, .93), .75), .7, Sheen_Weight=.5), g.through((1, .96, .90)), .7), g.glow(g.mix(lin("#ffd9b8"), (1, 1, 1), t), .30)))
    for i in range(2):
        v, f, u, a = things.wing(5 + i); w = mesh(f"{W.id}_wingR{i}", v, f, bm, u, a); W.part(w, "wingR"); v2 = v * [-1, 1, 1]; W.part(mesh(f"{W.id}_wingL{i}", v2, f[:, ::-1], bm, u, a), "wingL")
    v, f = things.blob(); y = v[:, 1]; b = v * [.10, .30, .095]; b[:, 0] *= 1 - .45 * ss(.2, 1, -y); b[:, 1] = np.where(y > .72, b[:, 1] + (y - .72) * .10, b[:, 1]); parts = [(b, f, None, dict(t=np.full(len(b), .5)))]
    for i in range(7):
        q, ff, u, a = things.feather(130 + i, .42, .09, 16, 3, .05, 0, .1, .1, .05, splits=1); an = math.radians(180 + (i - 3) * 11); R = np.array([[math.cos(an), -math.sin(an), 0], [math.sin(an), math.cos(an), 0], [0, 0, 1]]); parts.append((q @ R.T + [0, -.20, .01 * i], ff, u, dict(t=a["t"])))
    W.part(mesh(W.id + "_body", *join(parts)[:2], bm, None, None), "body"); n = 46; p = np.stack([r.normal(0, 9, n), r.uniform(9, 70, n), r.uniform(6.5, 16, n)], 1); p[:, 0] = np.sign(p[:, 0]) * (np.abs(p[:, 0]) * .8 + 1.6)
    yaw = r.normal(0, .35, n); ah = np.stack([np.sin(yaw), np.cos(yaw), r.normal(.05, .1, n)], 1); ro = frame(np.broadcast_to([0, 0, 1.0], (n, 3)) + r.normal(0, .15, (n, 3)), ah); s = r.uniform(1.5, 2.6, n); ph = r.random(n); c = np.array([CREAM, lin("#ffe0d2"), lin("#ffffff"), lin("#ffd3d6")])[r.integers(0, 4, n)]
    vel = ah * 7.0; W.scatter("birds", bpy.data.collections[W.id + "_body"], p, ro, s, None, c, vel=vel)
    for sd, nm in ((1, "wingR"), (-1, "wingL")):
        W.scatter(nm, bpy.data.collections[f"{W.id}_{nm}"], p, qmul(ro, qaxis((0, 1, 0), np.full(n, -.25 * sd))), s, r.integers(0, 2, n) * 0 + (np.arange(n) % 2), c, sway=((0, 1, 0), -.75 * sd, 2.0, ph), vel=vel)

    # the way out: a wreath of long feathers, shut like an iris; every feather turns outward to open
    W.gate = (0, GATE, EYE); ring = []; R = 2.75
    dk = g_disc(W, R - .25)
    for row, (cnt, rad, ln, wd, col) in enumerate(((26, R, 2.55, .34, [(0, CREAM), (.14, ROSE), (.40, RUBY), (.60, VIOLET), (.76, COBALT), (.9, TEAL), (1, GOLD)]), (26, R + .12, 1.75, .40, [(0, CREAM), (.25, FLAME), (.55, CORAL), (.8, ROSE), (1, CREAM)]))):
        rm, g, fin = W.mat(f"ring{row}"); t, rr, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); nv = g.abs(g.dot(g.normal(), g.view())); yy = g.uv().y
        c = g.ramp(yy + (nv - .5) * .12 + (rr - .5) * .05, col); c = g.mix(c, CREAM, sh * .8); fin(g.blend(g.pbr(c, .36, Metallic=.45 if row == 0 else .03, Sheen_Weight=.3), g.through(c), .42))
        v, f, u, a = things.feather(150 + row, 1, wd, 190, 5, .06, .10, .12, 0, .04, .8, splits=3); me = mesh(f"{W.id}_ringfeather{row}", v * ln, f, rm, u, a).data
        for i in range(cnt):
            o = bpy.data.objects.new(f"{W.id}_ring{row}_{i:02d}", me); W.add(o); o["angle"] = 2 * math.pi * (i + .5 * row) / cnt; o["row"] = row; o["radius"] = rad; o["i"] = i; ring.append(o)
    # the collar that holds them: soft plumes round the rim, all ways
    n = 190; w = r.uniform(0, 6.283, n); rd = R + .15 + r.uniform(-.12, .25, n); outw = np.stack([np.cos(w), np.zeros(n), np.sin(w)], 1); tg = np.stack([-np.sin(w), np.zeros(n), np.cos(w)], 1); ah = outw * r.uniform(.6, 1.2, n)[:, None] + tg * r.uniform(-.2, .9, n)[:, None] + np.array([0, -1.0, 0]) * r.uniform(-.7, .7, n)[:, None]
    p = np.array(W.gate) + outw * rd[:, None] + np.array([0, .12, 0]); cc = np.array([CORAL, ROSE, CREAM, FLAME, lin("#ffb49a")])[r.integers(0, 5, n)]; W.scatter("collar", bpy.data.collections[W.id + "_ostrich"], p, frame(np.cross(ah, tg) + outw * .01, ah), r.uniform(.8, 1.7, n), r.integers(0, 3, n), cc, sway=((1, 0, .4), .10, 2.0, w / 6.283))
    # and down that curls inward over the rim, so that the opening never shows a bare round edge (the hole stays wider than 1.9 m all round)
    n = 300; w = (np.arange(n) + r.uniform(-.4, .4, n)) * 6.2832 / n; outw = np.stack([np.cos(w), np.zeros(n), np.sin(w)], 1); tg = np.stack([-np.sin(w), np.zeros(n), np.cos(w)], 1); ah = -outw * r.uniform(.25, .75, n)[:, None] + tg * r.uniform(.5, 1.0, n)[:, None] + np.array([0, -1.0, 0]) * r.uniform(.05, .55, n)[:, None]
    p = np.array(W.gate) + outw * (R - .20 + r.uniform(-.03, .08, n))[:, None] + np.array([0, -.05, 0]); cc = np.array([CORAL, ROSE, CREAM, FLAME, lin("#ffb49a"), VIOLET])[r.integers(0, 6, n)]; W.scatter("rimdown", bpy.data.collections[W.id + "_ostrich"], p, frame(np.cross(ah, outw) + outw * .01, ah), r.uniform(.34, .72, n), r.integers(0, 3, n), cc, sway=((1, 0, .4), .16, 2.0, w / 6.283))
    W.ring = ring; set_ring(W, 0.0); _greeters(W, bm, r); _air(W, r)
    return W.out([(0, 0, EYE), (0, 6, EYE), (0, GATE, EYE)], views=[((0, .5, EYE), (0, -1, 0)), ((-1.2, 3, EYE + .4), (6, -4, 0)), ((1.5, 2, EYE + 1), (-14, -6, 0)), ((0, 5, EYE), (0, 2, 0)), ((-2, 1, EYE + 3), (8, -14, 0)), ((1.5, 15.5, EYE + 4.5), (16, -10, 0)), ((-1.0, 16.5, EYE + 4.0), (-20, -7, 0)), ((0, 17, EYE + 2.5), (3, -5, 0))])


def _air(W, r):
    """Loose down adrift in the light, and the sun coming through the plumes."""
    n = 520; y = r.uniform(1.5, 34, n); x = r.normal(0, 1, n) * (2.2 + y * .30); z = EYE + r.normal(-.2, 1, n) * (1.2 + y * .10); k = np.hypot(x, z - EYE) > 1.3 + .02 * y; x, y, z = x[k], y[k], z[k]; n = len(x); z = np.maximum(z, ground(x, y) + .3)
    c = np.array([CREAM, lin("#ffc9b8"), lin("#ffffff"), lin("#ffb0bd"), lin("#bfeef0")])[r.integers(0, 5, n)]; q = unit(r.normal(0, 1, (n, 4))); W.scatter("drift", bpy.data.collections[W.id + "_fluff"], np.c_[x, y, z], q, r.uniform(.05, .13, n), r.integers(0, 4, n), np.c_[c, np.zeros(n)], sway=((.6, .3, 1), .9, r.choice([4.0, 6.0, 8.0], n), r.random(n)), bob=(r.normal(0, .10, (n, 3)), 4.0, r.random(n)), vel=np.c_[r.normal(.15, .1, n), r.normal(-.1, .1, n), r.normal(.05, .06, n)])
    n = 15; y = np.linspace(16, 50, n); t = np.c_[r.uniform(-14, 9, n) - .1 * y, y + 16, 15 + .2 * y + r.uniform(-1, 2, n)]; shafts(W, "beams", t, -W.sun * [1, .6, 1.2], r.uniform(24, 34, n), r.uniform(1.0, 2.6, n), (1.0, .74, .44), .20, 4)


def _greeters(W, wingmat, r):
    """Big chicks of down: they were waiting for us."""
    import beings
    beings.pip_mats(W); fm, g, fin = W.mat("fluff"); a = g.attr("col", 0, True); al = g.n("ShaderNodeAttribute", attribute_name="col", attribute_type="INSTANCER")["Alpha"]; t, rr, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); nv = g.abs(g.dot(g.normal(), g.view())); shine = g.mix(a * .55, a * 1.7 + (.10, .05, .02), g.step(.25, .9, nv + (rr - .5) * .4)); c = g.mix(a, shine, al * .85); c = g.mix(c, c * .4 + (.6, .57, .52), g.step(.55, 1.0, t) * .5 * (1.0 - al)); c = c * (.86 + .28 * rr)
    fin(g.blend(g.pbr(c, g.mixf(.75, .3, al), Metallic=al * .5, Sheen_Weight=.5, Sheen_Tint=(1, .95, .9)), g.through(c), .45)); beings.pip_parts(W, fm)
    W.greet = []
    wm, g, fin = W.mat("bigwing"); y = g.uv().y; t, rr, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); c = g.ramp(y + (rr - .5) * .06, [(0, lin("#ffb09a")), (.28, lin("#ff7d86")), (.52, lin("#ee3f78")), (.72, lin("#8a48dc")), (.88, lin("#19b4cc")), (1, lin("#ffe0a0"))]); c = g.mix(c, lin("#ffe6d0"), sh * .7); fin(g.blend(g.pbr(c, .42, Metallic=.12, Sheen_Weight=.4), g.through(c * 1.2), .5)); wingmat = wm
    for i, (x, y, f, s, a, b, t_) in enumerate([(2.95, 10.6, 162, 1.12, "#ff8f6a", "#ffe9d6", "#c4123f"), (-2.85, 9.8, 197, 1.05, "#ff6f91", "#ffeadd", "#0aa7a0"), (-4.25, 10.9, 194, .60, "#ffc27a", "#fff3df", "#d8486a"), (4.35, 9.9, 154, .58, "#ff9fb0", "#fff0e6", "#7a35c8")]):
        root, ob = beings.pip(W, f"pip{i}", 11 + i, lin(a), lin(b), lin(t_), wingmat, (x, y, float(ground(x, y)) + .02), f, s, laugh=(1.0, .25, .8, .35)[i]); W.greet.append((ob, root, (.42, .52, .36, .60)[i]))


def g_disc(W, R):
    v, f, u = disc(R); m, g, fin = W.mat("window", air=False); fin(W.portal(g)); o = W.add(mesh(W.id + "_gate", v + [0, GATE, EYE], f, m)); W.gates.append(o); return o


def ring_quat(o, k):
    """k = 0 shut (tips meet in the middle), 1 wide open (standing outwards like rays)."""
    w, row, i = o["angle"], o["row"], o["i"]; e = clock.smoother(0, 1, min(1, max(0, k * 1.25 - .25 * (i % 13) / 13))); sw = .55 * math.sin(e * math.pi) + .30 * (1 - e); tilt = e * (2.35 - .25 * row); c, s = math.cos(w), math.sin(w)
    inward, tang, toward = np.array([-c, 0, -s]), np.array([-s, 0, c]), np.array([0, -1.0, 0]); d = inward * math.cos(sw) + tang * math.sin(sw); d2 = d * math.cos(tilt) + toward * math.sin(tilt); up = unit(toward * math.cos(tilt) - d * math.sin(tilt)); x = np.cross(d2, up); ro = -.20; up, x = up * math.cos(ro) + x * math.sin(ro), x * math.cos(ro) - up * math.sin(ro)
    return quat_from_axes(x[None], d2[None], up[None])[0]


def set_ring(W, k):
    for o in W.ring:
        w, R, row = o["angle"], o["radius"], o["row"]; o.rotation_mode = "QUATERNION"; o.location = (W.gate[0] + math.cos(w) * R, W.gate[1] - .10 - .10 * row, W.gate[2] + math.sin(w) * R); o.rotation_quaternion = ring_quat(o, k)


def animate(h, f0, f1):
    """The wreath opens feather by feather all the way through the world; the chicks see us, turn and leap."""
    import beings, greet
    W = h["W"]; key_turn(W.ring, ring_quat, greet.opening(4, np.arange(f0 - 1, f1 + 2)), f0 - 1)
    for ob, root, best in W.greet:
        beings.keys(ob, root, 4, best, f0, f1)


VIEWS = dict(a=((0, 0, 4), (0, 12, 4), 70), b=((0, 5, 4), (0, 12, 4), 70), c=((-2, 1, 7), (3, 20, 4), 70), d=((0, 7.5, 4), (0, 12, 4), 70), g=((1.2, 6.0, 3.4), (3.3, 10.4, 2.4), 34), h=((-1, 5.5, 3.4), (-3.4, 9.8, 2.2), 40))
