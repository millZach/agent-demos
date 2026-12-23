"""World 3: a glass forest under three moons. Trunks of clear and coloured glass with light running up inside them, leaves that ring, deep soft moss."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import look, clock, way, wkit, parts, fawn, hello
folk = parts.get("folk")                                    # the happy people (folk/api.py); worlds/folk.py is only kept for the fawns
from shapes import M, mesh, grid, tube, join, curve, sphere, swarm, fbm

GROUND = -1.75
PATH = [(0, 0, 0), (.4, 6, .08), (-.3, 13, .2), (0, 19.6, .45)]
EXIT = (2, 3, 0)
# azimuth, height, radius in degrees, colour, light
MOONS = [(8, 15.5, 9.2, (1.0, .82, .56), 2.6), (-17, 20, 4.8, (1.0, .42, .56), 1.7), (25, 21, 3.2, (.44, 1.0, .82), 1.2)]
GLASS = dict(amber=((1.0, .52, .12), (1, .46, .08)), ruby=((1.0, .16, .22), (1, .16, .20)), green=((.30, .95, .48), (.25, 1, .45)), clear=((.80, .92, 1.0), (.55, .75, 1.0)), violet=((.66, .44, 1.0), (.60, .35, 1.0)))


def dirv(az, el):
    a, b = math.radians(az), math.radians(el); return (math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))


def ground(x, y):
    p = np.stack([np.asarray(x, float) / 7.5, np.asarray(y, float) / 7.5, 0 * np.asarray(x, float) + 3.3], 1); q = np.stack([np.asarray(x, float) / 1.5, np.asarray(y, float) / 1.5, 0 * np.asarray(x, float) + 1.1], 1); d = np.clip((np.abs(np.asarray(x, float)) - 1.2) / 6, 0, 1); k = np.clip((6.5 - np.asarray(y, float)) / 5.5, 0, 1); k = k * k * (3 - 2 * k) * np.exp(-(np.asarray(x, float) / 7) ** 2)      # lower where we come in: the gate before is 2 m in radius and its hole must not reach under the moss
    return GROUND - .78 * k + 1.0 * d * fbm(p, 3, 12) + .30 * fbm(q, 3, 13, billow=True) + .55 * d ** 2


def clockv(m, L):
    n = m.nt.nodes.new("ShaderNodeValue"); n.name = "t"; L.append(m.nt); return n.outputs[0]


def haze(m, s):
    p = m.v("SUBTRACT", m.pos(), tuple(float(v) for v in Vector(wkit.PLACE[3]) + Vector((0, 9, 0)))); x, y, z = m.xyz(p); low = m.step(z, 22, -2); return m.blend(m.mul(m.mul(m.step(m.v("LENGTH", p), 16, 190), .90), m.add(.45, m.mul(low, .55))), s, m.glow(m.mix(m.step(z, -2, 40), (.15, .070, .36), (.035, .032, .19)), .80))


def glass_mat(name, kind, clocks):
    """Coloured glass with a core of light: the trunk is one clear body, the light runs up a thread in its middle."""
    tint, _ = GLASS[kind]; m = M(name); q = m.obj(); e = m.noise(m.v("MULTIPLY", q, (3, 3, .7)), 1.6, 4, .5); nb = m.bump(e, .010); lw = m.n("LayerWeight", .5, out="Facing"); aw = m.attr("way"); tt = clockv(m, clocks); puls = m.add(.35, m.mul(m.pow(m.f("SINE", m.mul(m.f("FRACT", m.sub(m.mul(m.xyz(q)[2], .16), m.mul(tt, 1.1416))), math.pi)), 4.0), 1.5)); inner = m.mul(m.mul(m.pow(m.sub(1.0, lw), 2.6), puls), m.add(.55, m.mul(e, .9))); lp = m.f("MAXIMUM", m.path("Is Shadow Ray"), m.path("Is Diffuse Ray")); pale = tuple(1 - (1 - c) * .55 for c in tint); g = m.blend(m.n("Fresnel", 1.38, nb), m.n("BsdfRefraction", pale, .0, 1.38, Normal=nb), m.n("BsdfGlossy", (1, 1, 1), .24, Normal=nb)); ad = m.n("AddShader", g, m.glow(GLASS[kind][1], m.mul(inner, .26))); return m.out(haze(m, m.blend(lp, ad, m.n("BsdfTransparent", tuple(1 - (1 - c) * .8 for c in tint)))))


def core_mat(name, kind, clocks):
    _, glow = GLASS[kind]; m = M(name); t = clockv(m, clocks); a = m.attr("way"); f = m.f("FRACT", m.add(m.sub(m.mul(a, .16), m.mul(t, 1.1416)), m.rand())); w = m.add(.55, m.mul(m.pow(m.f("SINE", m.mul(f, math.pi)), 6.0), 5.0)); soft = m.mul(m.mul(m.pow(m.sub(1.0, m.n("LayerWeight", .5, out="Facing")), 4.0), m.step(a, .5, 1.6)), m.add(.35, m.mul(m.noise(m.v("MULTIPLY", m.obj(), (6, 6, 1.1)), 1.0, 4, .6), .9))); return m.out(m.blend(soft, m.n("BsdfTransparent"), haze(m, m.glow(m.mix(m.mul(m.step(w, 2.5, 6), .55), glow, (1, .93, .80)), m.mul(w, .9)))))      # a soft thread: the glass magnifies it, an even tube showed there as a flat strip with hard edges


def leaf_mat(name, kinds, clocks):
    """Thin panes: clear in the middle, full of colour and light at the edge, as cut glass is."""
    m = M(name); r = m.attr("tone"); cols = [GLASS[k][0] for k in kinds]; c = m.ramp(r, [(i / len(cols), x) for i, x in enumerate(cols)], "CONSTANT"); e = m.attr("rim"); lw = m.n("Fresnel", 1.45); pane = m.blend(m.add(m.mul(lw, .9), .06), m.n("BsdfTransparent", m.mix(.75, (1, 1, 1), c)), m.n("BsdfGlossy", (1, 1, 1), .16)); s = m.blend(m.add(m.mul(m.pow(m.step(e, .30, 1.0), 2.0), .72), .07), pane, m.blend(.45, m.n("BsdfTranslucent", c), m.glow(c, .75))); return m.out(haze(m, s))


def glass_tree(name, col, seed, kind, H, leaves, clocks, leafm):
    r = np.random.default_rng(seed); parts, core, cw, ends = [], [], [], []

    def grow(p, d, L, R, k, w0):
        n = 9; dd, q, P = d, p, [p]
        for i in range(4):
            dd = dd + r.normal(0, .15 + .05 * k, 3) + [0, 0, .06]; dd /= np.linalg.norm(dd); q = q + dd * L / 4; P.append(q)
        C = curve(P, n if k else 22); R1 = R * (.60 if k else .52); rr = np.linspace(R, R1, len(C))
        if k == 0:
            u = np.linspace(0, 1, len(C)); rr = rr * (1 + 1.5 * np.exp(-u * 13)) * (1 + .05 * np.sin(u * 40 + seed))
            C = np.concatenate([C[:1] - [0, 0, .8], C]); rr = np.concatenate([rr[:1] * 1.25, rr])      # the foot goes on under the moss: on sloping ground its cut edge stood in the air
        s = 18 if k == 0 else 10 if k == 1 else 7; v, f, (al, ar) = tube(C, rr, s); c_ = np.repeat(C, s, 0)
        if k == 0:
            v = c_ + (v - c_) * (1 + .13 * np.sin(5 * 2 * np.pi * ar + 5 * al))[:, None]
        parts.append((v, f)); v, f, (al, _) = tube(C, np.maximum(np.minimum(rr, R) * .15, .007), 8); core.append((v, f)); cw.append(w0 + al * L)
        if k >= 3:
            ends.append((q, dd)); return
        for j in range(3 if k < 2 else 2):
            s_ = r.uniform(.45, 1.0); a = r.uniform(0, 6.28) + j * 2.1; e1 = np.cross(dd, [.3, .8, .4]); e1 /= np.linalg.norm(e1); e2 = np.cross(dd, e1); nd = dd * math.cos(s_) + (e1 * math.cos(a) + e2 * math.sin(a)) * math.sin(s_); grow(C[-1] if j < 2 else C[int(len(C) * .7)], nd, L * r.uniform(.42, .60) if k == 0 else L * r.uniform(.62, .85), R1 * .72, k + 1, w0 + L)
        if k:
            ends.append((q, dd))
    grow(np.zeros(3), np.array([r.normal(0, .06), r.normal(0, .06), 1.0]), H * .50, H * .030, 0, 0.0)
    V1, F1, _ = join(parts); V2, F2, _ = join(core); m = leaves; pick = r.integers(0, len(ends), m); C = np.array([ends[i][0] for i in pick]) + r.normal(0, .055 * H, (m, 3)) * [1, 1, .8]; nl, nw = 6, 3; u = np.linspace(0, 1, nl); w = np.linspace(-1, 1, nw); U, W = np.meshgrid(u, w, indexing="ij"); prof = np.sin(np.pi * U ** .8) ** .8 * .30; base = np.stack([W * prof, .16 * W ** 2 * prof * 3 + .10 * np.sin(U * 3), -U], -1).reshape(-1, 3); rim = np.maximum(np.abs(W), np.abs(2 * U - 1) ** 6).ravel()
    s = H * r.uniform(.009, .021, m); a = r.uniform(0, 6.28, m); b = r.normal(0, .45, m); ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b); Rm = np.stack([np.stack([ca, -sa * cb, sa * sb], -1), np.stack([sa, ca * cb, -ca * sb], -1), np.stack([0 * a, sb, cb], -1)], 1); V3 = (np.einsum("nij,kj->nki", Rm, base) * s[:, None, None] + C[:, None]).reshape(-1, 3); F3 = np.concatenate([grid(nw, nl) + i * nw * nl for i in range(m)]); tone = np.repeat(np.clip(r.normal(.5, .28, m), 0, .99), nw * nl)
    V, F, _ = join([(V1, F1), (V2, F2), (V3, F3)]); return mesh(name, V, F, col, [glass_mat(name + "_glass", kind, clocks), core_mat(name + "_core", kind, clocks), leafm], attrs=dict(way=np.concatenate([np.zeros(len(V1)), np.concatenate(cw), np.zeros(len(V3))]), rim=np.concatenate([np.zeros(len(V1) + len(V2)), np.tile(rim, m)]), tone=np.concatenate([np.zeros(len(V1) + len(V2)), tone])), matid=np.concatenate([np.zeros(len(F1)), np.ones(len(F2)), np.full(len(F3), 2)]))


def wreath(col, gates, clocks):
    """The way out: great leaves of glass close like an iris; they turn aside and the next world stands in the ring."""
    piv = bpy.data.objects.new("worlds3_gate", None); col.objects.link(piv); piv.matrix_world = wkit.pose(PATH[-1], *EXIT); rows = ((18, 2.05, 0, 0.0), (18, 2.22, .5, .18), (18, 2.40, .25, .36)); nl, nw = 14, 9; u, w = np.linspace(0, 1, nl), np.linspace(-1, 1, nw); U, W = np.meshgrid(u, w, indexing="ij"); prof = np.sin(np.pi * U ** .75) ** .75

    def shape(o):
        V = []
        for N, R0, off, dep in rows:
            for i in range(N):
                a = 2 * np.pi * (i + off) / N; rad, tan, fr = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)]), np.array([0, -1.0, 0]); th = clock.lerp(math.pi - .42, .30 + dep, o); L = 2.15 if o < .5 else clock.lerp(2.15, 1.35, (o - .5) * 2); tw = clock.lerp(.35, .10, o); d = rad * math.cos(th) + fr * math.sin(th) * clock.lerp(.6, 1, o) + tan * tw * (1 - o); d /= np.linalg.norm(d); s = tan - d * (tan @ d); s /= np.linalg.norm(s); n = np.cross(d, s)
                P = rad * R0 + fr * (-.10 + dep * .25) + d[None, None] * (U * L)[..., None] + s[None, None] * (W * prof * .36)[..., None] + n[None, None] * (.10 * W ** 2 * prof + .16 * np.sin(U * 3))[..., None]; V.append(P.reshape(-1, 3))
        return np.concatenate(V)
    K = [shape(o) for o in (0, .33, .66, 1)]; tot = sum(r[0] for r in rows); F = np.concatenate([grid(nw, nl) + i * nl * nw for i in range(tot)]); rim = np.tile(np.maximum(np.abs(W), np.abs(2 * U - 1) ** 6).ravel(), tot); r = np.random.default_rng(3); tone = np.repeat(np.concatenate([(np.arange(n) % 2) * .5 + .02 * k for k, (n, *_) in enumerate(rows)]) % 1.0, nl * nw); o = mesh("worlds3_leaves", K[-1], F, col, leaf_mat("worlds3_gateleaf", ("amber", "ruby", "green", "violet"), clocks), attrs=dict(rim=rim, tone=tone)); o.parent = piv; o.shape_key_add(name="Basis")
    for i in range(3):
        o.shape_key_add(name=f"s{i}").data.foreach_set("co", K[i].ravel())
    parts, cores, wy = [], [], []; th = np.linspace(0, 2 * np.pi, 140)
    for j in range(5):                                      # the branches that grew into a ring
        R = 2.20 + .11 * np.cos(th * 7 + j * 1.257); P = np.stack([np.sin(th) * R, .11 * np.sin(th * 7 + j * 1.257) + .05, np.cos(th) * R], 1); parts.append(tube(P, .062, 10)[:2]); v, f, (al, _) = tube(P, .012, 5); cores.append((v, f)); wy.append(al * 13)
    for sd in (-1, 1):
        P = curve([(sd * 3.3, .7, -3.1), (sd * 3.0, .4, -1.4), (sd * 2.3, .1, .1), (sd * 1.75, .05, 1.35)], 40); parts.append(tube(P, np.linspace(.30, .07, 40), 14)[:2]); v, f, (al, _) = tube(P, np.linspace(.04, .012, 40), 5); cores.append((v, f)); wy.append(al * 5)
    V1, F1, _ = join(parts); V2, F2, _ = join(cores); V, F, _ = join([(V1, F1), (V2, F2)]); g = mesh("worlds3_ring", V, F, col, [glass_mat("worlds3_ringglass", "clear", clocks), core_mat("worlds3_ringcore", "amber", clocks)], attrs=dict(way=np.concatenate([np.zeros(len(V1)), np.concatenate(wy)])), matid=np.concatenate([np.zeros(len(F1)), np.ones(len(F2))])); g.parent = piv
    kk, nr = 96, 12; rr = np.linspace(0, 1, nr); t_ = np.linspace(0, 2 * np.pi, kk + 1)[:-1]; G = np.stack([np.outer(rr, np.sin(t_)) * 2.14, .06 + 0 * np.outer(rr, t_), np.outer(rr, np.cos(t_)) * 2.14], -1).reshape(-1, 3); win = mesh("worlds3_window", G, grid(kk, nr, True), col, wkit.window_material("worlds3_window")); win.parent = piv; gates.append(win); return dict(leaves=o, window=win)


def build(q="final"):
    c = wkit.collection("worlds3"); r = np.random.default_rng(3); clocks = []; H = dict(col=c, path=PATH, exit=EXIT, gates=[])
    o, m, nt, colr, em = wkit.sky(3, c, [(-1, (.03, .015, .10)), (-.05, (.15, .07, .34)), (.03, (.24, .10, .42)), (.13, (.085, .05, .30)), (.40, (.018, .022, .16)), (1, (.008, .010, .08))], 1.0)
    k = M.__new__(M); k.m, k.nt = m, nt; d = nt.nodes["dir"].outputs[0]; cc = colr; st = k.cells(d, 90.0); sz = k.n("TexVoronoi", Vector=d, Scale=90.0, out="Color"); s1 = k.xyz(sz)[0]; star = k.mul(k.step(st, .10, .02), k.step(s1, .55, 1.0)); cc = k.mix(1.0, cc, k.mix(star, (0, 0, 0), (2.6, 2.5, 3.0)), "ADD")
    band = k.noise(k.v("MULTIPLY", d, (2.2, 2.2, 5)), 1.5, 8, .62); cc = k.mix(k.mul(k.step(band, .50, .76), .40), cc, (.26, .13, .52))
    for i, (az, el, rad, colm, li) in enumerate(MOONS):
        v = dirv(az, el); dot = k.v("DOT_PRODUCT", d, v); an = k.f("ARCCOSINE", k.f("MINIMUM", dot, 1.0)); R = math.radians(rad); halo = k.pow(k.step(an, R * 5.5, R * .9), 2.4); cc = k.mix(1.0, cc, k.mix(halo, (0, 0, 0), tuple(x * .26 for x in colm)), "ADD"); q_ = k.v("SCALE", k.v("SUBTRACT", d, v), scale=1 / R); tex = k.add(k.mul(k.noise(q_, 1.5, 9, .62), .75), k.mul(k.step(k.cells(q_, 2.6), .0, .32), .28)); limb = k.f("SQRT", k.f("MAXIMUM", k.sub(1.0, k.pow(k.f("DIVIDE", an, R), 2.0)), .0)); face = k.mix(k.step(tex, .32, .75), tuple(x * .42 for x in colm), tuple(x * 1.05 for x in colm)); face = k.mix(k.step(limb, 0, .75), tuple(x * .62 for x in colm), face, "MIX"); cc = k.mix(k.step(an, R * 1.006, R * .985), cc, face)
        wkit.sun(3, c, az, el, li, colm, 2.0, name=f"moon{i}")
    nt.links.new(cc, em.inputs[0]); wkit.sun(3, c, -150, 50, 1.1, (.62, .58, 1.0), 12, name="fill")
    # moss
    n = 300; g = np.linspace(-1, 1, n); sx = np.sign(g) * np.abs(g) ** 2.1 * 400; X, Y = np.meshgrid(sx, sx + 0); X, Y = X.ravel(), Y.ravel() + 9; keep = np.hypot(X, Y) < 408; Z = ground(X, Y); far = np.clip((np.hypot(X, Y - 9) - 90) / 300, 0, 1); Z = Z + far ** 1.3 * 55 * (.6 + .5 * fbm(np.stack([X / 90, Y / 90, 0 * X], 1), 3, 7)); F = grid(n, n); F = F[keep[F].all(1)]
    mm = M("worlds3_moss"); q_ = mm.pos(); a = mm.noise(q_, .9, 6, .6); b = mm.noise(q_, 38, 4, .7); cl = mm.cells(q_, 11.0); col_ = mm.mix(mm.step(a, .35, .65), (.015, .16, .10), (.10, .42, .13)); col_ = mm.mix(mm.mul(mm.step(b, .5, .75), .6), col_, (.46, .72, .22)); col_ = mm.mix(mm.mul(mm.step(mm.noise(mm.v("ADD", q_, (9, 3, 1)), 1.7, 4), .60, .72), .7), col_, (.32, .10, .42)); ms = mm.out(haze(mm, mm.skin(col_, .85, Sheen_Weight=.8, Sheen_Roughness=.35, Sheen_Tint=(.7, 1, .7), Normal=mm.bump(mm.add(mm.mul(b, .8), mm.mul(mm.sub(1.0, cl), .9)), .05)))); mesh("worlds3_moss", np.stack([X, Y, Z], 1), F, c, ms)
    # trees
    lm = [leaf_mat("worlds3_leaf_a", ("amber", "amber", "ruby", "clear"), clocks), leaf_mat("worlds3_leaf_b", ("ruby", "violet", "ruby", "amber"), clocks), leaf_mat("worlds3_leaf_c", ("green", "green", "clear", "amber"), clocks), leaf_mat("worlds3_leaf_d", ("clear", "violet", "clear", "green"), clocks)]
    T = [glass_tree(f"worlds3_tree{i}", c, 70 + i, kd, h, nl, clocks, lm[j]) for i, (kd, h, nl, j) in enumerate((("amber", 12.5, 1700, 0), ("ruby", 11.5, 1700, 1), ("green", 13.5, 1800, 2), ("clear", 14, 1700, 3), ("violet", 10, 1200, 1)))]
    P = [(-3.2, 4.6), (4.0, 7.4), (-4.3, 9.8), (4.4, 13.4), (-4.4, 16.4), (6.4, 18.4), (4.3, 2.2), (-5.9, 1.5)]; K = [0, 2, 3, 1, 2, 0, 3, 1]; S = [.8, .9, 1, .8, .9, 1, .9, 1]
    while len(P) < 430:
        a_, d_ = r.uniform(-2.0, 2.0), 5 + 215 * r.random() ** .75; p = (d_ * math.sin(a_), 8 + d_ * math.cos(a_))
        if abs(p[0] - .06 * p[1]) < 3.6 + .16 * max(p[1] - 8, 0) or min((p[0] - u) ** 2 + (p[1] - v) ** 2 for u, v in P) < (2.6 + .02 * d_) ** 2:
            continue
        P.append(p); K.append(int(r.integers(0, 5))); S.append(r.uniform(.7, 1.35))
    P = np.array(P); Zt = ground(P[:, 0], P[:, 1]) + np.clip((np.hypot(P[:, 0], P[:, 1] - 9) - 90) / 300, 0, 1) ** 1.3 * 33 - .12; swarm("worlds3_trees", c, T, np.c_[P, Zt], yaw=r.uniform(0, 6, len(P)) + np.where(np.arange(len(P)) == 0, 2.9, 0), scale=np.array(S), which=np.array(K), sway_rot=.012, sway_hz=.35, seed=1)
    # small things in the moss: ferns of glass, cups, pebbles
    ks = []; r2 = np.random.default_rng(8)
    for i, kd in enumerate(("green", "amber", "violet", "ruby")):
        parts, tn, rm = [], [], []
        for j in range(9):
            a_ = j * 2 * np.pi / 9 + r2.uniform(-.2, .2); L = r2.uniform(.25, .5); t = np.linspace(0, 1, 9); C = np.stack([np.cos(a_) * L * t, np.sin(a_) * L * t, L * (1.5 * t - 1.1 * t ** 2)], 1); T_, A_, B_ = [x for x in (np.gradient(C, axis=0), None, None)]; sd = np.array([-math.sin(a_), math.cos(a_), 0]); w_ = .055 * np.sin(np.pi * t ** .7) * (1 + .5 * np.sin(t * 38)); W_ = np.linspace(-1, 1, 5); V = C[:, None] + (w_[:, None] * W_)[..., None] * sd + (np.abs(W_)[None] * .015)[..., None] * [0, 0, 1]; parts.append((V.reshape(-1, 3), grid(5, 9))); tn.append(np.full(45, i * .25 + .02)); rm.append(np.tile(np.abs(W_), 9))
        V, F, _ = join(parts); ks.append(mesh(f"worlds3_fern{i}", V, F, c, leaf_mat(f"worlds3_fern{i}", (kd,) * 2, clocks), attrs=dict(tone=np.concatenate(tn), rim=np.concatenate(rm))))
    cnt = 430; X = r.normal(0, 4.6, cnt); X = np.sign(X) * np.maximum(np.abs(X), .5); Y = r.uniform(-1, 34, cnt); swarm("worlds3_ferns", c, ks, np.c_[X, Y, ground(X, Y) + .01], yaw=r.uniform(0, 6, cnt), scale=r.uniform(.35, 1.15, cnt), sway_rot=.05, sway_hz=.5, seed=2)
    sp = M("worlds3_sprig"); tn = sp.attr("tone"); sc = sp.mix(tn, (.05, .28, .10), (.42, .75, .24)); sm = sp.out(sp.leaf(sc, None, .7, .45)); rr = np.random.default_rng(4); tf = []
    for i in range(3):
        mm_ = 90; a_ = rr.uniform(0, 6.28, mm_); d_ = rr.uniform(0, .13, mm_); h_ = rr.uniform(.015, .055, mm_); b_ = np.stack([d_ * np.cos(a_), d_ * np.sin(a_), 0 * a_], 1); e_ = b_ * 1.35 + np.stack([rr.normal(0, .02, mm_), rr.normal(0, .02, mm_), h_], 1); s_ = np.stack([-np.sin(a_), np.cos(a_), 0 * a_], 1) * .007; tf.append(mesh(f"worlds3_tuft{i}", np.stack([b_ - s_, b_ + s_, e_ + s_ * .3, e_ - s_ * .3], 1).reshape(-1, 3), np.arange(4 * mm_).reshape(-1, 4), c, sm, smooth=False, attrs=dict(tone=np.tile([0, 0, 1, 1.0], mm_))))
    cnt = 15000; X = r.normal(0, 3.6, cnt); Y = r.uniform(-3, 27, cnt); swarm("worlds3_tufts", c, tf, np.c_[X, Y, ground(X, Y) - .01], yaw=r.uniform(0, 6, cnt), scale=r.uniform(.6, 1.7, cnt), seed=3)
    V_, F_ = sphere(16, 11); mo = M("worlds3_mote"); mote = mesh("worlds3_mote", V_, F_, c, mo.out(mo.blend(mo.pow(mo.sub(1.0, mo.n("LayerWeight", .5, out="Facing")), 4.5), mo.n("BsdfTransparent"), mo.glow(mo.ramp(mo.rand(), [(0, (1, .70, .30)), (.4, (1, .40, .45)), (.7, (.45, 1, .70)), (1, (.75, .60, 1))], "CONSTANT"), 4.5)))); cnt = 420; X = r.normal(0, 4.5, cnt); X = np.sign(X) * np.maximum(np.abs(X), .8); swarm("worlds3_motes", c, [mote], np.c_[X, r.uniform(1, 40, cnt), r.uniform(-1.4, 3.2, cnt)], scale=r.uniform(.006, .016, cnt), vel=r.normal(0, .12, (cnt, 3)), sway=r.normal(0, .08, (cnt, 3)), sway_hz=.6, t0=48.0, seed=4)
    for i, (p, e, k_) in enumerate((((-2.6, 4.9, 1.3), 34, "amber"), ((3.3, 7.6, 1.6), 34, "green"), ((-3.4, 10.2, 1.5), 34, "clear"), ((2.9, 13.5, 1.2), 40, "ruby"), ((-3.0, 16.6, 1.0), 36, "green"), ((-1.2, 11.5, .3), 95, "amber"), ((1.6, 13.7, .4), 95, "amber"))):
        l = bpy.data.lights.new(f"worlds3_l{i}", "POINT"); l.energy = e; l.color = tuple(.35 + .65 * x for x in GLASS[k_][1]); l.shadow_soft_size = .30; o = bpy.data.objects.new(l.name, l); c.objects.link(o); o.location = p
    H["folk"] = []
    for i, (x, y, yaw, kind, size, tone, cloth, sk, ph) in enumerate(((-1.95, 14.1, 160, "jump", 1.0, (.40, .22, .13), ((.98, .90, .74), (1.0, .55, .16)), .9, .1), (2.15, 16.6, -160, "hug", 1.0, (.13, .064, .038), ((.92, .88, .98), (.80, .22, .42)), 1, .7))):
        o = folk.person(f"worlds3_p{i}", c, 50 + i, tone, cloth=cloth, kind=kind, size=size, skirt=sk, curly=(.2, 1.2, 1.6)[i]); o.location = (x, y, float(ground(np.array([x]), np.array([y]))[0]) + .02); folk.face(o, (.2 * x, y - 3.2)); H["folk"].append((o, ph)); wkit.reflector(f"worlds3_face{i}", c, (.3 * x, y - 5, o.location.z + 3.4), (x, y, o.location.z + 1.5), 1.5, 24)
    for i, (x, y, yaw, sz, ph, ct) in enumerate(((-1.35, 15.6, 165, 1.0, .3, ((.62, .30, .14), (.95, .82, .66))), (2.75, 15.4, -150, .82, .75, ((.80, .62, .44), (.98, .94, .86))), (-3.0, 12.6, 130, .9, .0, ((.46, .20, .11), (.92, .78, .62))))):
        o = fawn.fawn(f"worlds3_fawn{i}", c, i, coat=ct, size=sz); o.location = (x, y, float(ground(np.array([x]), np.array([y]))[0]) + .01); folk.face(o, (.1 * x, y - 2.6), (-28, 30, 24)[i]); H["folk"].append((o, ph))
    H["gate"] = wreath(c, H["gates"], clocks); H["clocks"] = clocks; P_ = wkit.pose
    H["views"] = [P_((0, 0, .2), 12, 9), P_((.5, 3, .5), -16, 12), P_((0, 6, .3), 14, 8), P_((-1, 8, 1.5), 22, 12), P_((1, 1, 0), -24, 10), P_((0, -3, 2), 6, 7), P_((.5, 10, .2), -14, 3), P_((-.6, 9, .8), 30, 16), P_((0, 24, 1), 14, 10), P_((2, 21, 2), -25, 12)]
    return H


def animate(H, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); T = fr / 60
    for nt in H["clocks"]:
        wkit.keys(nt, 'nodes["t"].outputs[0].default_value', fr, T)
    for i, (o, ph) in enumerate(H["folk"]):
        if i < 2:
            hello.greet(o, fr, T, ph, folk, way.ENTER[3] / 60 + .15 + .10 * i, aside=(60, -60)[i], air=(.54, None)[i])
        else:
            hello.dance(o, fr, ph + T / hello.P, folk)
    op = np.array([clock.smoother(way.ENTER[3] / 60 - .20, way.ENTER[4] / 60 - .40, t) for t in T])
    for i in range(3):
        wkit.keys(H["gate"]["leaves"].data.shape_keys, f'key_blocks["s{i}"].value', fr, np.interp(op * 3, np.arange(4), np.eye(4)[i]))
