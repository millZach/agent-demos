# ---------------------------------------------------------------- trees: Poly Haven firs, and broad-leaved trees grown here
def m_leaf(name, img=None, k=.42, base=(.05, .09, .02), p=HOME, trans=(1.5, 1.45, .55)):
    """leaves and needles: colour of the picture times the colour of each tree, light shines through, snow on top"""
    m, g, o = mat(name); tint = g.attr("tint", "INSTANCER", "Vector"); sn = g.attr("snow", "INSTANCER"); N = g.n("ShaderNodeNewGeometry").outputs["Normal"]; al = None
    if img: uv = g.n("ShaderNodeTexCoord").outputs["UV"]; c = g.n("ShaderNodeTexImage", i={0: uv}); c.image = image(img[0]); al_ = g.n("ShaderNodeTexImage", i={0: uv}); al_.image = image(img[1], False); c, al = c.outputs[0], al_.outputs[0]
    else: c = g.mix(g.attr("shade"), tuple(q * .55 for q in base), tuple(q * 1.35 for q in base))
    c = g.mix(1., c, tint, "MULTIPLY"); wh = g.m("MULTIPLY", sn, g.ramp(g.m("ADD", g.xyz(N)[2], g.m("MULTIPLY", g.m("SUBTRACT", g.noise(g.n("ShaderNodeTexCoord").outputs["Object"], 1.7, 3.), .5), 1.3)), -.50, .10)); c = g.mix(wh, c, (.80, .84, .90)); d = g.n("ShaderNodeBsdfDiffuse", i={0: c}); t = g.n("ShaderNodeBsdfTranslucent", i={0: g.mix(1., c, g.mix(wh, trans, (1., 1., 1.)), "MULTIPLY")}); s = g.n("ShaderNodeMixShader", i={0: k, 1: d.outputs[0], 2: t.outputs[0]}).outputs[0]; air_or(g, bounce(g, s, c), o, al); return m
def m_bark(name, img=None, base=(.075, .058, .045)): m, g, o = mat(name); sn = g.attr("snow", "INSTANCER"); c = image_uv(g, img) if img else base; air_or(g, g.n("ShaderNodeBsdfDiffuse", i={0: g.mix(1., c, (.8, .75, .7), "MULTIPLY")}).outputs[0], o); return m
def image_uv(g, p): q = g.n("ShaderNodeTexImage", i={0: g.n("ShaderNodeTexCoord").outputs["UV"]}); q.image = image(p); return q.outputs[0]
def air_or(g, sh, o, al=None): air(g, sh, None, o, al)
def bring(asset, names):
    with bpy.data.libraries.load(f"{PH}{asset}/{asset}.blend", link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n in names]
    return {o.name: o for o in d_.objects if o}
def fir_masters():
    c = coll("firs"); k = 0
    for asset, nm, f in (("fir_sapling_medium", "fir_sapling_medium_a_LOD2", 2.1), ("fir_sapling_medium", "fir_sapling_medium_b_LOD2", 2.3), ("fir_sapling_medium", "fir_sapling_medium_c_LOD2", 2.6), ("fir_tree_01", "fir_tree_01_c_LOD2", 1.25), ("fir_tree_01", "fir_tree_01_a_LOD2", 1.15)):
        o = bring(asset, [nm])[nm]; T = f"{PH}{asset}/textures/{asset}_"; tw = "twigs" if "sapling" in asset else "twig"; br = "branches" if "sapling" in asset else "bark"
        o.data.transform(Matrix.Scale(f, 4)); o.matrix_world = Matrix(); o.name = f"fir_{k}"; k += 1; lf = MATS.setdefault(asset + "leaf", None) or m_leaf(asset + "_needles", (T + tw + "_diff_1k.png", T + tw + "_alpha_1k.png"), .38); bk = MATS.setdefault(asset + "bark", None) or m_bark(asset + "_bark", T + br + "_diff_1k.png"); MATS[asset + "leaf"], MATS[asset + "bark"] = lf, bk
        for i, m in enumerate(o.data.materials): o.data.materials[i] = lf if "twig" in m.name else bk
        o.modifiers.clear(); c.objects.link(o)
    return c
MATS = {}
def tube(p, r, n=7):
    """a branch along points p with radii r"""
    p = np.asarray(p, float); V = []; t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    for q, tt, rr in zip(p, t, r): u = np.cross(tt, [.31, .95, .12]); u /= np.linalg.norm(u); w = np.cross(tt, u); an = np.arange(n) / n * 2 * math.pi; V.append(q + rr * (np.cos(an)[:, None] * u + np.sin(an)[:, None] * w))
    V = np.concatenate(V); i = np.arange((len(p) - 1) * n).reshape(-1, n); j = np.roll(i, -1, 1); return V, np.stack([i, j, j + n, i + n], -1).reshape(-1, 4)
def leaf_tree(seed, H=13., W=5., n=9000, leaf=.30, trunk=.32, dome=1., low=.28):
    """a broad-leaved tree: a trunk, forking boughs, leaves in clouds at the ends of the twigs"""
    q = np.random.default_rng(seed); VV, FF, MI, SH = [], [], [], []; nv = 0; ends = []
    def add(V, F, mi, sh):
        nonlocal nv; VV.append(V); FF.append(F + nv); MI.append(np.full(len(F), mi)); SH.append(sh); nv += len(V)
    tp = np.c_[np.cumsum(q.normal(0, .10, 7)), np.cumsum(q.normal(0, .10, 7)), np.linspace(-.6, H * .72, 7)]; V, F = tube(tp, np.linspace(trunk, trunk * .3, 7), 8); add(V, F, 0, np.zeros(len(V)))
    for b in range(17):
        f = low + (.98 - low) * (b / 16) ** .9; z = f * H * .72; an = b * 2.4 + q.normal(0, .3); base = np.array([np.interp(z, tp[:, 2], tp[:, 0]), np.interp(z, tp[:, 2], tp[:, 1]), z]); s = (f - low) / (1 - low); ln = W * (math.sin(math.pi * min(.18 + .74 * s, 1.)) ** .7) * q.uniform(.8, 1.12) * (1 if s < .8 else .8); rise = .35 + 1.0 * s; e = base + np.array([math.cos(an) * ln, math.sin(an) * ln, ln * rise * .62 * dome + .3]); mid = (base + e) / 2 + [0, 0, -.06 * ln]; V, F = tube([base, mid, e], [trunk * .30, trunk * .18, .03], 5); add(V, F, 0, np.zeros(len(V))); ends += [(e, 1.), (base * .35 + e * .65 + q.normal(0, .35, 3), .9)]
        for _ in range(3): e2 = base + (e - base) * q.uniform(.55, 1.) + q.normal(0, 1, 3) * ln * np.array([.30, .30, .20]); V, F = tube([mid, e2], [trunk * .10, .02], 4); add(V, F, 0, np.zeros(len(V))); ends.append((e2, .85))
    ends.append((np.array([tp[-1, 0], tp[-1, 1], H * .93]), 1.1)); C = np.array([e for e, _ in ends]); rr = np.array([w for _, w in ends]) * W * .27; i = q.integers(0, len(C), n); d = q.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); rad = q.uniform(0, 1, n) ** .45; P = C[i] + d * (rad * rr[i])[:, None] * [1.1, 1.1, .72]; N = d + q.normal(0, .55, (n, 3)) + [0, 0, .35]; N /= np.linalg.norm(N, axis=1, keepdims=True); u = np.cross(N, q.normal(0, 1, (n, 3))); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(N, u); s = (leaf * q.uniform(.65, 1.3, n))[:, None]; V = np.stack([P - u * s, P - w * s * .55 + N * s * .12, P + u * s, P + w * s * .55 + N * s * .12], 1).reshape(-1, 3); F = np.arange(4 * n).reshape(-1, 4); sh = np.repeat(np.clip(.25 + .5 * rad + .25 * d[:, 2] + q.normal(0, .13, n), 0, 1), 4); add(V, F, 1, sh); return np.concatenate(VV), np.concatenate(FF), np.concatenate(MI), np.concatenate(SH)
def broad_masters():
    c = coll("broad"); m0, m1 = m_bark("bark_broad"), m_leaf("leaves_broad", None, .45, (.30, .30, .30), trans=(1.35, 1.35, .75))
    for k, (H, W, n, lf) in enumerate(((14, 5.2, 30000, .175), (11, 4.8, 24000, .17), (17, 5.6, 34000, .185), (9, 4.4, 20000, .16))): V, F, mi, sh = leaf_tree(100 + k, H, W, int(n), lf); o = mesh(f"broad_{k}", V, F, (m0, m1), dict(shade=sh), mi, False, c)
    return c
def far_masters():
    """groups of firs for the far slopes: simple shapes, a tree is a few points high there"""
    c = coll("far"); q = np.random.default_rng(5); m = m_leaf("needles_far", None, .12, (.030, .052, .016))
    for k in range(4):
        VV, FF, SH, nv = [], [], [], 0
        for j in range(15):
            an, r = q.uniform(0, 6.28), 17 * math.sqrt(q.uniform(0, 1)); H = q.uniform(13, 25); W = H * q.uniform(.13, .18); x, y = r * math.cos(an), r * math.sin(an); L = 7
            for l in range(L):
                z0 = H * (.10 + .90 * l / L); z1 = min(z0 + H * .24, H); rr = W * (1 - l / L) ** .85 + .12; n = 7; t = np.arange(n) / n * 6.283 + q.uniform(0, 1); s = q.uniform(.68, 1.25, n); V = np.r_[np.c_[x + np.cos(t) * rr * s, y + np.sin(t) * rr * s, z0 - rr * .35 * s + q.normal(0, .15, n)], [[x, y, z1]]]; i = np.arange(n); FF.append(np.stack([i, (i + 1) % n, np.full(n, n)], 1) + nv); VV.append(V); SH.append(np.r_[q.uniform(.4, 1., n), .15]); nv += n + 1
        mesh(f"far_{k}", np.concatenate(VV), np.concatenate(FF), (m,), dict(shade=np.concatenate(SH)), None, False, c)
    return c
FIRS, BROAD, FARS = fir_masters(), broad_masters(), far_masters(); say("tree models")
def tints(n, q, pal, var=.16):
    """a colour for every tree out of a few"""
    pal = np.asarray(pal, "f4"); c = pal[q.integers(0, len(pal), n)]; return (c * q.uniform(1 - var, 1 + var, (n, 1)) * q.uniform(1 - var * .4, 1 + var * .4, (n, 3))).astype("f4")
def forest_points():
    q = np.random.default_rng(21); O = np.array([0., -90.]); half = math.radians(54)
    def cand(r0, r1, area): n = int(half * (r1 * r1 - r0 * r0) / area); r = np.sqrt(q.uniform(r0 * r0, r1 * r1, n)); t = q.uniform(-half, half, n); return O[0] + r * np.sin(t), O[1] + r * np.cos(t)
    x1, y1 = cand(20, 2600, 34 / a.lod); x2, y2 = cand(2600, 5200, 62 / a.lod); x, y = np.r_[x1, x2], np.r_[y1, y2]; h = height(x, y); s = slope(x, y); w = wood(x, y, h, s); k = (q.uniform(0, 1, len(x)) < w * .92) & (np.hypot(x + 224, y - 1270) > 60); x, y, h, s = x[k], y[k], h[k], s[k]; b = np.maximum(y, 0) * .0012; n = len(x); lf = q.uniform(0, 1, n) < (.62 * (1 - smooth((h - b - 60) / 180)) + .12) * smooth((vn(x, y, 300, 71, 3) + .6) / .8) + .5 * (rdist(x, y) < 120)
    x3, y3 = cand(5200, 13000, 620 / a.lod); m4 = int(math.pi * 2600 ** 2 / 330); r4 = 2600 * np.sqrt(q.uniform(0, 1, m4)); t4 = q.uniform(half, 2 * math.pi - half, m4); x3, y3 = np.r_[x3, O[0] + r4 * np.sin(t4)], np.r_[y3, O[1] + r4 * np.cos(t4)]        # simple woods all round, seen only by the round camera;
    h3 = height(x3, y3); s = slope(x3, y3, 15.); k = q.uniform(0, 1, len(x3)) < wood(x3, y3, h3, s) * 1.05; return x, y, h, lf, x3[k], y3[k], h3[k]
def forest():
    x, y, h, lf, x3, y3, h3 = kept("forest", forest_points, LAND_SRC + FOREST_SRC); q = np.random.default_rng(22); n = len(x)
    f = ~lf; m = f.sum(); near = np.hypot(x, y) < 1100; ix = np.where(near[f], q.integers(0, 5, m), q.integers(0, 3, m)); scatter("firs_valley", np.c_[x, y, h - .4][f], q.uniform(0, 6.28, m), q.uniform(.62, 1.22, m) * (1 - .35 * smooth((h[f] - 500) / 400)), ix, FIRS, tints(m, q, [(.80, .95, .62), (.66, .86, .60), (.95, 1.02, .60), (.72, .80, .52)]))
    m = lf.sum(); scatter("leaf_valley", np.c_[x, y, h - .3][lf], q.uniform(0, 6.28, m), q.uniform(.65, 1.25, m), q.integers(0, 4, m), BROAD, tints(m, q, [(.24, .42, .060), (.32, .48, .075), (.19, .35, .055), (.42, .52, .085), (.27, .40, .07)]))
    m = len(x3); scatter("far_valley", np.c_[x3, y3, h3 - 1.5], q.uniform(0, 6.28, m), q.uniform(.75, 1.15, m), q.integers(0, 4, m), FARS, tints(m, q, [(1., 1.1, .9), (.85, 1., .9), (1.25, 1.3, .8)])); say("trees", n, "far groups", m)
FOREST_SRC = open(ROOT + "u_trees.py").read().split("def forest_points")[1].split("def forest():")[0]
def meadow_points():
    """places for tufts of tall grass and flowers under the flight, and stones along the river"""
    q = np.random.default_rng(31); n = int(170000 * a.lod); y = 1500 * q.uniform(0, 1, n) ** 1.25 - 60; w = 190 + .62 * (y + 60); x = q.uniform(-1, 1, n) * w + 5; h = height(x, y); wd = wood(x, y); r = rdist(x, y); edge = smooth((1 - np.abs(x - 5) / w) / .35) * smooth((1440 - y) / 700) * smooth((y + 60) / 25 + .3); k = (wd < .30) & (r > RW * 1.55) & (vn(x, y, 60, 81, 3) + .9 > q.uniform(0, 1.3, n)) & (q.uniform(0, 1, n) < edge); x, y, h = x[k], y[k], h[k]; f = np.stack([vn(x, y, 75, 82 + i, 3) for i in range(3)], 1)
    m = 5200; ys = 1300 * q.uniform(0, 1, m) ** 1.2 - 60; side = q.choice([-1, 1], m); xs = LM.river(ys) + side * RW * (1.08 + q.exponential(.14, m)); return [x, y, h, f, xs, ys, height(xs, ys)]
def meadow():
    x, y, h, f, xs, ys, hs = kept("meadow", meadow_points, LAND_SRC + FOREST_SRC + MEADOW_SRC); q = np.random.default_rng(32); c = coll("tufts"); m = m_leaf("grass_tuft", None, .50, (.080, .150, .026), trans=(1.25, 1.25, .7)); K = [(.80, .58, .06), (.82, .80, .76), (.68, .20, .24)]; fm = [m_leaf(f"flower_{i}", None, .4, tuple(v / 1.0 for v in col), trans=(1, 1, 1)) for i, col in enumerate(K)]
    for k in range(7):
        n = 58; an, r = q.uniform(0, 6.283, n), 1.25 * np.sqrt(q.uniform(0, 1, n)); bx, by = r * np.cos(an), r * np.sin(an); L = q.uniform(.38, .95, n); dr = q.uniform(0, 6.283, n); bend = q.uniform(.12, .5, n) * L; w = .032; sd = np.c_[-np.sin(dr), np.cos(dr)] * w; V, F, S_, MI = [], [], [], []
        for i in range(n):
            o = len(V); d = np.array([math.cos(dr[i]), math.sin(dr[i])]) * bend[i]
            for u, wd in ((0, 1.), (.55, .8), (1., .08)): c0 = np.array([bx[i], by[i]]) + d * u * u; V += [(*(c0 - sd[i] * wd), L[i] * u - .05), (*(c0 + sd[i] * wd), L[i] * u - .05)]; S_ += [.25 + .7 * u] * 2
            F += [(o, o + 1, o + 3, o + 2), (o + 2, o + 3, o + 5, o + 4)]; MI += [0, 0]
        if k >= 4:
            for i in range(15): an_, r_ = q.uniform(0, 6.283), 1.2 * math.sqrt(q.uniform(0, 1)); z = q.uniform(.5, .95); s = q.uniform(.045, .085); cx_, cy_ = r_ * math.cos(an_), r_ * math.sin(an_); o = len(V); tx, ty = q.normal(0, .35, 2) * s; V += [(cx_ - s, cy_, z - tx), (cx_, cy_ - s, z - ty), (cx_ + s, cy_, z + tx), (cx_, cy_ + s, z + ty)]; S_ += [.75] * 4; F.append((o, o + 1, o + 2, o + 3)); MI.append(1)
        mesh(f"tuft_{k}", V, F, (m, fm[k - 4] if k >= 4 else m), dict(shade=S_), MI, False, c)
    n = len(x); ix = q.integers(0, 4, n); b = f.argmax(1); fl = (f.max(1) > .72) & (q.uniform(0, 1, n) < .6); ix[fl] = 4 + b[fl]; scatter("tufts", np.c_[x, y, h], q.uniform(0, 6.28, n), q.uniform(.75, 1.35, n), ix, c, tints(n, q, [(1., 1., 1.), (1.18, 1.08, .8), (.85, 1., .9)], .12))
    c = coll("stones"); mt_ = m_leaf("stone", None, .0, (.23, .215, .19))
    for k in range(4): V, F = ball(12, 8); nn = np.array([1 + .22 * math.sin(3.1 * v[0] + k) + .2 * math.cos(2.7 * v[1] + 2 * k) + .12 * math.sin(5 * v[2] + k) for v in V]); mesh(f"stone_{k}", V * nn[:, None] * [1., .8, .55], F, (mt_,), dict(shade=np.clip(.5 + .4 * V[:, 2], 0, 1)), None, True, c)
    m = len(xs); scatter("stones", np.c_[xs, ys, hs + .05], q.uniform(0, 6.28, m), np.clip(q.lognormal(-1.25, .6, m), .08, 1.3), q.integers(0, 4, m), c, tints(m, q, [(1, 1, 1), (.8, .8, .82), (1.15, 1.1, 1.)])); say("tufts", n, "stones", m)
def ball(nu, nv): th = np.linspace(0, math.pi, nv + 1); ph = np.arange(nu) / nu * 2 * math.pi; V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.repeat(np.cos(th)[:, None], nu, 1)], -1).reshape(-1, 3); i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 1); return V, np.stack([i, i + nu, j + nu, j], -1).reshape(-1, 4)
MEADOW_SRC = open(ROOT + "u_trees.py").read().split("def meadow_points")[1].split("def meadow():")[0]
"land" in OFF or (forest(), meadow())
