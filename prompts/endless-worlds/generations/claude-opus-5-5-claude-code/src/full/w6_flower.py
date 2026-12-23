"""World 6 helper: the flower round the next globe, its leaves, the mossy crown it grows from, the gardeners and the bees. Here lengths are world units: the heart has radius 0.156 at the origin."""
from w6_land import *
from w1_mats import H
import w6_mats
MOUND = np.array([.02, .09, -.64])

def basis(W):
    z = W.path[-1] / np.linalg.norm(W.path[-1]); x = np.cross([0, 0, 1.0], z); x /= np.linalg.norm(x); return np.c_[x, np.cross(z, x), z]      # x right, y up the picture, z to the camera

def mats(W, M):
    def mat(name, pc):
        def deco(f): M[name] = W.mat(name, lambda n: f(H(n))); M[name]['pc'] = [float(q) for q in srgb(pc)[:3]]; return f
        return deco
    def veins(h, u, v, n0):      # lines that run from base to tip and fork twice on the way
        def ln(k, w): return h.mr(h.m('PINGPONG', h.m('MULTIPLY', u, k), .5), 0.0, w, 1, 0)
        a, b, c = ln(n0, .10), ln(n0 * 2, .13), ln(n0 * 4, .18); return h.m('MAXIMUM', a, h.m('MAXIMUM', h.m('MULTIPLY', b, h.mr(v, .22, .42, 0, .75)), h.m('MULTIPLY', c, h.mr(v, .52, .72, 0, .5))))
    @mat('petal', 'eec6c4')
    def _(h):      # puv: u -1..1 across, v 0..1 from base to tip, whorl (0 inner .. 2 outer) + random part
        a = h.xyz(h.att('puv', 'Vector')); o = h.obj(); u = h.m('ADD', a[0], h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, 7.0, 4, .6), .5), .22)); v = a[1]; w = h.m('FLOOR', a[2]); r = h.m('FRACT', a[2]); ve = veins(h, u, v, 5.0); ed = h.m('ABSOLUTE', a[0])
        c = h.ramp(v, [(0, 'd9cf86'), (.14, 'f2ecd2'), (.42, 'f6e6da'), (.72, 'e6a3ae'), (1, 'b94c6c')]); c = h.mix(h.m('MULTIPLY', h.m('ADD', h.mr(ed, .45, 1.0), h.m('MULTIPLY', w, .16)), h.mr(v, .15, .7, 0, .46)), c, 'cf7288'); c = h.mix(h.m('MULTIPLY', r, .16), c, 'f3d7c0'); c = h.mix(h.m('MULTIPLY', ve, h.m('MULTIPLY', h.mr(v, 0, .5, .25, .15), h.mr(h.noise(o, 12.0, 3), .3, .7, .35, 1.0))), c, 'b8607a')
        fl = h.mr(h.vor(o, 130.0), .20, .12); fl = h.m('MULTIPLY', fl, h.m('MULTIPLY', h.mr(v, .12, .22), h.mr(v, .55, .30))); c = h.mix(h.m('MULTIPLY', fl, .55), c, 'a8405c')      # freckles in the throat
        br = h.m('MULTIPLY', h.mr(h.m('ADD', ed, h.m('MULTIPLY', h.noise(o, 22.0, 4, .65), .30)), 1.04, 1.14), h.mr(h.noise(o, 5.0, 2), .50, .60)); sp = h.mr(h.noise(o, 34.0, 4, .6), .70, .74); c = h.mix(h.m('MAXIMUM', h.m('MULTIPLY', br, .85), h.m('MULTIPLY', sp, .5)), c, '9c6a40')
        bh = h.m('ADD', h.m('MULTIPLY', ve, -.0006), h.m('MULTIPLY', h.noise(h.comb(h.m('MULTIPLY', a[0], 40), h.m('MULTIPLY', v, 9), a[2]), 1.0, 4), .0022)); nb = h.n('ShaderNodeBump', {'Height': bh, 'Distance': h.size(), 'Strength': .8}).outputs[0]
        return h.n('ShaderNodeMixShader', {0: .50, 1: h.pbr(c, .42, nb, spec=.35), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': h.mix(.35, c, 'f7b7a6'), 'Normal': nb}).outputs[0]}).outputs[0]
    @mat('sepal', '7f9448')
    def _(h): a = h.xyz(h.att('puv', 'Vector')); ve = veins(h, a[0], a[1], 4.0); c = h.ramp(a[1], [(0, 'a3ad5c'), (.5, '6f8a40'), (1, '8a5a4a')]); c = h.mix(h.m('MULTIPLY', ve, .4), c, 'b9c27a'); return h.n('ShaderNodeMixShader', {0: .35, 1: h.pbr(c, .5, spec=.35), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': srgb('a9bf52')}).outputs[0]}).outputs[0]
    @mat('stem', '748a44')
    def _(h): o = h.obj(); q = h.noise(h.map(o, (60, 60, 4)), 1.0, 4, .6); return h.pbr(h.mix(h.mr(h.noise(o, 9, 3), .45, .65), h.mix(q, '5c7434', '93a557'), '8a5648'), .5, h.n('ShaderNodeBump', {'Height': q, 'Distance': h.m('MULTIPLY', h.size(), .004), 'Strength': .7}).outputs[0], spec=.35)
    @mat('filament', 'f0e0a6')
    def _(h): return h.thin(h.mix(h.rnd(), 'e6cf84', 'f5ebc8'), .4, .5)
    @mat('anther', 'd69a34')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.noise(o, 260, 3), 'b5741f', 'eebb52'), .85, h.n('ShaderNodeBump', {'Height': h.noise(o, 420, 2), 'Distance': h.m('MULTIPLY', h.size(), .0018), 'Strength': .9}).outputs[0], spec=.2)
    @mat('pollen', 'e6b440')
    def _(h): return h.pbr(h.mix(h.orn(), 'd39a2c', 'f2cf68'), .8, spec=.2)
    @mat('dew', 'dfe8e4')
    def _(h):      # a clear bead: deeper on the side towards the sun, light gathered on the far side, a soft rim and one glint
        sd = h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeNewGeometry').outputs['Normal'], 1: tuple(w6_mats.sun_vec(W))}, operation='DOT_PRODUCT').outputs[1]; c = h.ramp(h.mr(sd, -.15, 1.0), [(0, 'ffffff'), (.35, 'f4f4ee'), (.75, 'd2d2cb'), (1, 'b4b7b2')]); c = h.n('ShaderNodeVectorMath', {0: c, 1: (1.22, 1.20, 1.16)}, operation='MULTIPLY').outputs[0]
        return h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', h.n('ShaderNodeFresnel', {'IOR': 1.33}).outputs[0], .55), 1: h.n('ShaderNodeBsdfTransparent', {0: c}).outputs[0], 2: h.n('ShaderNodeBsdfGlossy', {'Roughness': .15}).outputs[0]}).outputs[0]
    @mat('bigleaf', '5f8040')
    def _(h):      # puv: x across / length, v along, random
        a = h.xyz(h.att('puv', 'Vector')); o = h.obj(); ax = h.m('ABSOLUTE', a[0]); s = h.m('SUBTRACT', h.m('MULTIPLY', a[1], 9.0), h.m('MULTIPLY', ax, 7.0)); sec = h.mr(h.m('PINGPONG', s, .5), 0, h.m('SUBTRACT', .10, h.m('MULTIPLY', ax, .13)), 1, 0); mid = h.mr(ax, .004, .013, 1, 0); p3 = h.comb(h.m('MULTIPLY', a[0], 1.0), a[1], a[2])
        f2 = h.m('SUBTRACT', h.m('MULTIPLY', ax, 24.0), h.m('MULTIPLY', a[1], 8.0)); ter = h.mr(h.m('PINGPONG', h.m('ADD', f2, h.m('MULTIPLY', h.noise(p3, 12, 2), 1.2)), .5), 0, .07, 1, 0); net = h.mr(h.vor(p3, 42.0, 'DISTANCE_TO_EDGE'), .0, .10, 1, 0); fine = h.mr(h.vor(p3, 110.0, 'DISTANCE_TO_EDGE'), .0, .16, 1, 0); ve = h.m('MAXIMUM', h.m('MAXIMUM', sec, mid), h.m('MAXIMUM', h.m('MULTIPLY', ter, .55), h.m('MAXIMUM', h.m('MULTIPLY', net, .40), h.m('MULTIPLY', fine, .22))))
        c = h.ramp(h.m('ADD', h.m('MULTIPLY', h.noise(p3, 3.0, 5, .65), .7), h.m('MULTIPLY', h.m('FRACT', a[2]), .35)), [(.25, '2f5638'), (.5, '4f7a3c'), (.75, '7d963f'), (.95, 'a8a648')]); ed = h.mr(h.m('ADD', h.noise(p3, 14.0, 5, .65), h.mr(h.att('edge'), .80, 1.0, 0, .22)), .68, .74); c = h.mix(h.m('MULTIPLY', ed, .85), c, '8a6234'); col = h.mix(h.m('MULTIPLY', ve, .62), c, 'b7c27c'); nb = h.n('ShaderNodeBump', {'Height': h.m('ADD', h.m('MULTIPLY', ve, -.0030), h.m('MULTIPLY', h.noise(p3, 30, 3), .0016)), 'Distance': h.size(), 'Strength': .9}).outputs[0]
        return h.n('ShaderNodeMixShader', {0: .36, 1: h.pbr(col, .40, nb, spec=.42), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': h.mix(h.m('MULTIPLY', ve, .7), h.mix(.4, c, 'a6bd3e'), '4f6a2a'), 'Normal': nb}).outputs[0]}).outputs[0]
    @mat('fuzz', 'c98f34')
    def _(h): return h.pbr(h.ramp(h.rnd(), [(0, '2a2018'), (.45, '7a5224'), (.75, 'c98f34'), (1, 'ecc878')]), .9, spec=.15)
    @mat('shellac', '3a2614')
    def _(h): return h.pbr(h.pal(h.rnd(), ['1c1410', 'b87a2a']), .28, spec=.5)
    @mat('beewing', 'd8d4c4')
    def _(h): o = h.obj(); ve = h.mr(h.vor(o, 5.0, 'DISTANCE_TO_EDGE'), .02, .05, 1, 0); return h.m('ADD', .13, h.m('MULTIPLY', ve, .42)), h.pbr(h.mix(ve, 'e8e6da', '4a3a26'), .2, spec=.7)

def petal(L, Wd, e0, e1, r0, z0, seed, whorl, nu=30, nv=52):
    """One petal in the flower's frame, growing along +x. e0, e1: how steeply it stands (radians above the flower's plane) at base and tip."""
    rng = np.random.default_rng(seed); v = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); e = e0 + (e1 - e0) * ss(0, 1, v) + .10 * np.sin(v * 5 + seed); dx = np.r_[0, np.cumsum(np.cos(e[1:]) * np.diff(v))] * L; dz = np.r_[0, np.cumsum(np.sin(e[1:]) * np.diff(v))] * L; nx, nz = -np.sin(e), np.cos(e)
    w = Wd * (.13 + .87 * np.sin(np.clip(v, 0, 1) ** .95 * math.pi * .5) ** 1.2) * np.clip(1 - ss(.46, 1.0, v) ** 1.45, 0, 1) ** .60 + .0010; nick = np.ones((nv, 2))
    for _ in range(rng.integers(2, 5)): c, s, d, wd = rng.uniform(.35, .95), rng.integers(2), rng.uniform(.04, .16), rng.uniform(.008, .025); nick[:, s] -= d * np.exp(-((v - c) / wd) ** 2)
    lim = np.where(u[None] < 0, nick[:, :1], nick[:, 1:]); lim = 1 - (1 - lim) * np.abs(u[None]) ** 3; U = u[None] * lim; y = U * w[:, None]; cup = rng.uniform(.28, .42) * (1 - .35 * v)[:, None]; h = cup * (U ** 2) * w[:, None] + .010 * np.sin(v * 11 + seed)[:, None] * np.abs(U) ** 2.2 * np.sign(U + .01) + .006 * np.sin(v * 27 + 2 * seed)[:, None] * np.abs(U) ** 4 - .006 * np.exp(-(U / .10) ** 2) * (1 - v)[:, None]
    tw = rng.normal(0, .10) * v[:, None] * y; V = np.stack([r0 + dx[:, None] + nx[:, None] * h, y, z0 + dz[:, None] + nz[:, None] * h + tw], -1); puv = np.stack([np.broadcast_to(u, (nv, nu)), np.broadcast_to(v[:, None], (nv, nu)), np.full((nv, nu), whorl + rng.uniform(.05, .95))], -1); return V, puv

def big_leaf(L, seed, nu=72, nv=96):
    """A broad leaf along +x with quilted flesh between forking veins. Returns V, puv, edge."""
    rng = np.random.default_rng(seed); v = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); w = .40 * L * np.sin(np.clip(v, 0, 1) ** .62 * math.pi) ** .72 * (1 + .03 * np.sin(v * 23 + seed)) + .002; U, Vv = np.meshgrid(u, v); y = U * w[:, None]; ax = np.abs(y) / L; s = Vv * 9 - ax * 7; q = np.abs((s + .5) % 1 - .5) * 2; quilt = .016 * L * q ** .55 * np.clip(ax * 14, 0, 1) * np.clip((1 - np.abs(U)) * 5, 0, 1)
    z = .10 * L * np.sin(Vv * 2.2) - .22 * L * Vv ** 2.4 + .22 * np.abs(y) ** 1.25 - .55 * np.abs(y) ** 2.2 / L + quilt + .018 * L * np.sin(Vv * 8 + seed) * np.abs(U) ** 2 * np.sign(U) + .008 * L * np.sin(Vv * 21 + seed) * np.abs(U) ** 4
    x = Vv * L - .10 * L * np.clip(1 - Vv * 5, 0, 1) * np.abs(U) ** 1.3 * 1.6; return np.stack([x, y, z], -1), np.stack([y / L, Vv, np.full_like(Vv, rng.random() + seed)], -1), np.abs(U)

def bee(seed):
    """A honeybee 1 unit long, flying along +x."""
    rng = np.random.default_rng(seed); g = Geo(seed); t = np.linspace(0, 1, 13); x = -.02 - .56 * t; r = .155 * np.sin(np.clip(t * .94 + .05, 0, 1) ** .72 * math.pi) ** .7; z = -.10 * t ** 1.7; n = 16; a = np.arange(n) * TAU / n; P = np.stack([np.c_[np.full(n, x[i]), r[i] * np.cos(a), z[i] + r[i] * .92 * np.sin(a)] for i in range(13)]); g.add(grid(P[::-1], wrap_v=True), 'shellac', rnd=np.repeat(np.where(np.arange(12)[::-1] % 4 < 2, .8, .2), n)); g.add(ball(.155, 14, 10, (1.1, 1, 1)), 'fuzz', t=[.15, 0, .03], rnd=.45); g.add(ball(.105, 12, 8, (.75, 1.1, 1)), 'fuzz', t=[.37, 0, -.02], rnd=.25)
    for s in (-1, 1): g.add(ball(.055, 8, 6, (.7, .5, 1.3)), 'shellac', t=[.385, s * .085, .0], rnd=.1); g.add(tube([[.42, s * .03, .05], [.52, s * .07, .12], [.60, s * .10, .05]], .012, 4), 'shellac', rnd=.1)
    def hairs(c, rad, m, l, lo, hi): d = unit(rng.normal(size=(m, 3))); p = np.asarray(c) + d * rad; e = p + unit(d + rng.normal(0, .25, (m, 3)) + [-.35, 0, 0]) * l * rng.uniform(.6, 1.2, m)[:, None]; w = unit(np.cross(d, rng.normal(size=(m, 3)))) * .0045; g.add((np.stack([p - w, p + w, e], 1).reshape(-1, 3), [np.arange(3 * m).reshape(m, 3)]), 'fuzz', rnd=rng.uniform(lo, hi, m))
    hairs([.15, 0, .03], [.165, .15, .15], 1500, .085, .62, 1.0); hairs([.37, 0, -.02], [.075, .11, .10], 350, .05, .55, .95); [hairs([x[i], 0, z[i]], [.01, r[i], r[i] * .92], 130, .05, .6, 1) for i in (1, 5, 9)]
    for s in (-1, 1):
        for k, (x0, x1) in enumerate(((.22, .40), (.14, .10), (.05, -.20))): g.add(tube([[x0, s * .09, -.08], [(x0 + x1) / 2 + .03, s * .22, -.10], [x1, s * .24, -.26], [x1 - .06, s * .22, -.36]], [.018, .020, .016, .008], 5), 'shellac', rnd=.1)
        g.add(ball(.05, 8, 6, (.8, .8, 1.5)), 'pollen', t=[-.20, s * .25, -.26])
        for L, wd, x0, b in ((.62, .17, .12, .35), (.44, .14, .02, .75)):
            for f in (-.22, .42): t_ = np.linspace(0, 1, 9); c = np.c_[x0 - t_ * L * math.sin(b), s * (.08 + t_ * L * math.cos(b)), .13 + t_ * L * f]; w = wd * np.sin(np.clip(t_ * .9 + .06, 0, 1) * math.pi) ** .6; d = np.array([math.cos(b), s * math.sin(b), 0]); g.add(grid(np.stack([c + d * w[:, None] * .5, c, c - d * w[:, None] * .5])), 'beewing')
    return g

def ladder(L, w=.9):
    g = Geo(int(L)); [g.add(rod([0, s * w / 2, 0], [0, s * w / 2 * .8, L], .07, 5), 'bamboo') for s in (-1, 1)]; [g.add(rod([0, -w / 2, z], [0, w / 2, z], .045, 4), 'bamboo') for z in np.arange(.4, L - .2, .42)]; return g
def basket(): g = Geo(3); g.add(lathe([(.45, 0), (.62, .35), (.70, .75), (.62, .75), (.5, .1)], 14), 'weave'); g.add(ball(.55, 10, 6, (1, 1, .5)), 'pollen', t=[0, 0, .68]); g.add(tube([[.64, 0, .7], [.45, 0, 1.35], [0, 0, 1.6], [-.45, 0, 1.35], [-.64, 0, .7]], .035, 4), 'bamboo'); return g

def build(W, M, B, ropes, A, obs):
    """The flower, its leaves and everybody round it."""
    F = basis(W); rng = np.random.default_rng(66); V, Fc, puv, o = [], [], [], 0; G_ = []
    for wh, (n, L, Wd, e0, e1, r0, z0) in enumerate(((8, .300, .108, .42, .86, .166, -.080), (9, .380, .128, .20, .52, .160, -.106), (11, .430, .128, -.02, .10, .150, -.128))):
        for k in range(n):
            a = (k + .5 * (wh % 2)) * TAU / n + rng.normal(0, .05); sh = (L * rng.uniform(.93, 1.06), Wd * rng.uniform(.92, 1.08), e0 + rng.normal(0, .05), e1 + rng.normal(0, .09), r0, z0 + .006 * (k % 2), 10 * wh + k, wh); out = lambda P: (P * np.maximum(1, .166 / np.linalg.norm(P, axis=-1, keepdims=True))) @ rotz(a).T; P, q = petal(*sh); G_.append((out(P), q, a, wh)); P, q = petal(*sh, 48, 84); P = out(P); v, f = grid(P); V.append(v); Fc.append(f[0] + o); puv.append(q.reshape(-1, 3)); o += len(v)
    V = np.concatenate(V); W.petals = W.mesh('petals', V @ F.T, np.concatenate(Fc), [M['petal']], smooth=True, attrs={'puv': ('FLOAT_VECTOR', 'POINT', np.concatenate(puv).astype('f4'))})
    S, q_, f_, o = [], [], [], 0
    for k in range(6): P, q = petal(.43, .075, -.20, -.55, .115, -.150, 70 + k, 0, 16, 34); P = P @ rotz(k * TAU / 6 + .35).T; v, f = grid(P); S.append(v); q_.append(q.reshape(-1, 3)); f_.append(f[0] + o); o += len(v)
    W.mesh('sepals', np.concatenate(S) @ F.T, np.concatenate(f_), [M['sepal']], smooth=True, attrs={'puv': ('FLOAT_VECTOR', 'POINT', np.concatenate(q_).astype('f4'))})
    g = Geo(1); g.add(lathe([(.02, -.215), (.06, -.205), (.105, -.175), (.150, -.130), (.172, -.085), (.170, -.065), (.160, -.062)], 48), 'stem', F)
    # stamens: up the side of the heart from behind, then out, each with a pollen-loaded tip; nothing passes in front of the heart
    st = Geo(2); n = 300; a = np.arange(n) * 2.39996 + rng.normal(0, .08, n)
    for i in range(n):
        l = i % 3; t = np.linspace(0, 1, 8); end = np.array([.190 + .030 * l + rng.uniform(-.006, .014), [.040, .014, -.018][l] + rng.uniform(-.018, .018)]); s0 = np.array([.145, -.088]); m = np.array([.172 + .006 * l, -.012 - .02 * l]); C = (1 - t)[:, None] ** 2 * s0 + 2 * (t * (1 - t))[:, None] * m + t[:, None] ** 2 * end; C[:, 0] = np.where(np.hypot(C[:, 0], C[:, 1]) < .166, np.sqrt(np.maximum(.166 ** 2 - C[:, 1] ** 2, 0)), C[:, 0]); C[:, 0] = np.where(C[:, 1] > -.035, np.maximum(C[:, 0], .173 + .30 * np.maximum(C[:, 1], 0)), C[:, 0]); sw = rng.normal(0, .05) * t ** 2; X = np.c_[C[:, 0] * np.cos(a[i] + sw), C[:, 0] * np.sin(a[i] + sw), C[:, 1]]; st.add(tube(X, np.interp(np.linspace(0, 1, 8), [0, .3, 1], [.0019, .0014, .0007]), 7), 'filament', F)
        d = unit(X[-1] - X[-2] + rng.normal(0, .003, 3)); R_ = frames(d[None], np.zeros(1))[0]; st.add(ball(1.0, 14, 11, (.0034, .0024, .0090)), 'anther', F @ R_, F @ (X[-1] + d * .004)); st.add(ball(1.0, 12, 9, (.0024, .0027, .0082)), 'anther', F @ R_, F @ (X[-1] + d * .004 + R_[:, 0] * .003))
    back = F @ np.array([0, 0, -.20]); p = [back + F[:, 2] * .01, back - F[:, 2] * .09, (back + MOUND) / 2 + [0, .085, -.02], MOUND + [0, .03, .10], MOUND + [0, 0, -.05]]; t = np.linspace(0, 1, 34); C = np.array([sum(math.comb(4, j) * (1 - s) ** (4 - j) * s ** j * p[j] for j in range(5)) for s in t]); g.add(tube(C, .026 + .016 * t ** 2 + .004 * np.exp(-((t - .02) / .05) ** 2), 18), 'stem'); hr = rng.integers(2, 32, 900); d = unit(rng.normal(size=(900, 3)) * [1, 1, .25]); rr = (.026 + .016 * t ** 2)[hr][:, None]; b = C[hr] + d * rr + rng.normal(0, .004, (900, 1)) * [0, 0, 1]; w = unit(np.cross(d, [0, 0, 1.0])) * .0005; g.add((np.stack([b - w, b + w, b + d * .013 - [0, 0, .004]], 1).reshape(-1, 3), [np.arange(2700).reshape(900, 3)]), 'filament', rnd='each')
    for nm, q in (('cup', g), ('stamens', st)): to_mesh(W, nm, q, M, smooth=50, proto=False)
    # dew and pollen on the petals
    dew, pol_, pr, dn = [], [], [], []
    for P, q, a, wh in G_:
        N_ = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N_ = unit(N_); N_ *= np.sign(N_[..., 2:3] + 1e-9); k = rng.integers(5, 11); i, j = rng.integers(10, 46, k), rng.integers(4, 26, k); s = rng.uniform(.0022, .0050, k) * np.where(rng.random(k) < .16, 1.8, 1); dew.append(P[i, j] + N_[i, j] * s[:, None] * .45); dn.append(N_[i, j]); pr.append(s); k = 42 if wh == 0 else 24; i, j = (rng.beta(1.3, 3.4, k) * 44).astype(int) + 3, rng.integers(5, 25, k); pol_.append(P[i, j] + N_[i, j] * .0012)
    b1 = W.mesh('drop', *[q if i == 0 else q[0] for i, q in enumerate(ball(1.0, 16, 12, (1, 1, .72)))], [M['dew']], smooth=True, proto=True); dew, dn, pr = map(np.concatenate, (dew, dn, pr)); W.instances('dew', [b1], dew @ F.T, pr, eulers(np.einsum('ij,njk->nik', F, frames(dn, rng.uniform(0, 6, len(dn))))))
    b2 = W.mesh('grain', *[q if i == 0 else q[0] for i, q in enumerate(ball(1.0, 6, 4))], [M['pollen']], smooth=True, proto=True); pol_ = np.concatenate(pol_); W.instances('grains', [b2], pol_ @ F.T, rng.uniform(.0007, .0016, len(pol_)))
    # the mossy crown: the limb swells and lifts here; leaves and stem come out of it, and it runs down into fluted roots that grip the limb
    nr, na = 110, 180; q = np.linspace(0, 1, nr); a = np.arange(na) * TAU / na; Q, A_ = np.meshgrid(q, a, indexing='ij'); lump = fbm(np.cos(A_) * Q * 3 + 7, np.sin(A_) * Q * 3 + 7, 5, 4) - .5; s_ = np.minimum(Q / .55, 1); dn_ = np.clip((Q - .55) / .45, 0, 1); flute = np.exp(-(((A_ * 9 / TAU + .35 * np.sin(A_ * 2)) % 1 - .5) / .20) ** 2)
    rad = (.33 * np.sin(s_ * math.pi / 2) * (1 + .13 * np.sin(A_ * 3 + 1) + .08 * np.sin(A_ * 5 + 2))) * (1 - .30 * dn_ ** 1.2) + .075 * flute * ss(0, .35, dn_) * (1 - .55 * dn_) + .012 * lump * 4 * ss(.3, .6, Q); z = MOUND[2] + .006 - .115 * (1 - np.cos(s_ * math.pi / 2)) - .50 * dn_ ** 1.25 + .050 * lump * ss(0, .2, Q) * (1 - dn_); X = np.stack([MOUND[0] + rad * np.cos(A_ + .5 * dn_), MOUND[1] + rad * np.sin(A_ + .5 * dn_), z], -1); V_, F_ = grid(X[::-1], wrap_v=True); bc = V_ / .0065 * [1, 1, 1]; W.mesh('crown', V_, F_[0], [M['bark']], smooth=True, attrs={'bc': ('FLOAT_VECTOR', 'POINT', bc.astype('f4')), 'met': ('FLOAT', 'POINT', np.full(len(V_), .0065, 'f4'))})
    k = 130; i = rng.integers(54, 92, k); j = rng.integers(0, na, k); B.put('vine', X[i, j], .0062 * rng.uniform(1.2, 3.4, k), rng.uniform(0, 6, k), rng.integers(0, 6, k), np.clip(rng.normal(.55, .2, k), 0, 1)); k = 330; i = rng.integers(46, 106, k); j = rng.integers(0, na, k); o_ = unit(np.c_[np.cos(a[j]), np.sin(a[j]), 0 * a[j] + .2]); B.put('fern', X[i, j], .0062 * rng.uniform(1.0, 2.6, k), frames(o_ + [0, 0, .8], rng.uniform(0, 6, k)), rng.integers(0, 4, k), .5); k = 16; i = rng.integers(60, 95, k); j = rng.integers(0, na, k); B.put('conk', X[i, j], .0062 * rng.uniform(.8, 1.7, k), aim(unit(np.c_[np.cos(a[j]), np.sin(a[j]), 0 * a[j]])), rng.integers(0, 4, k))
    ground = lambda p: np.array([X[np.unravel_index(np.argmin(np.hypot(X[..., 0] - x, X[..., 1] - y)), Q.shape)][2] for x, y in p])
    m = .0062; n = 1500; r = .335 * np.sqrt(rng.random(n)); a = rng.uniform(0, TAU, n); p = np.c_[MOUND[0] + r * np.cos(a), MOUND[1] + r * np.sin(a)]; p = np.c_[p, ground(p) - .001]; c = rng.random(n); U_ = frames(np.c_[np.cos(a) * r, np.sin(a) * r, 0 * a + .6], rng.uniform(0, 6, n))
    for kind, lo, hi, s0, s1, pk in (('tuft', 0, .60, 1.0, 2.2, 5), ('fern', .60, .84, .8, 1.9, 4), ('rosette', .84, .90, .8, 1.5, 3), ('orchid', .90, .95, .7, 1.2, 4), ('conk', .95, 1, .5, .9, 4)): k = (c >= lo) & (c < hi); j = k.sum(); B.put(kind, p[k], m * rng.uniform(s0, s1, j), U_[k], rng.integers(0, pk, j), np.clip(rng.normal(.55, .2, j), 0, 1))
    # big leaves with forking veins; a hamlet at the forks of the nearest ones
    LV = [(272, .62, -.50, -.10), (214, .70, -.54, .05), (330, .66, -.53, .02), (162, .72, -.50, .16), (22, .74, -.50, .14), (92, .62, -.46, .25), (246, .40, -.60, -.05), (300, .42, -.60, .0)]; V, Fc, puv, ed, o = [], [], [], [], 0; pet = Geo(9)
    for i, (b, L, zz, tilt) in enumerate(LV):
        P, q, e = big_leaf(L, i); Rm = rotz(math.radians(b)) @ roty(-tilt) @ rotx(rng.normal(0, .10)); b0 = np.array([MOUND[0] + .12 * math.cos(math.radians(b)), MOUND[1] + .12 * math.sin(math.radians(b)), zz]); P = P @ Rm.T + b0; v, f = grid(P); V.append(v); Fc.append(f[0] + o); puv.append(q.reshape(-1, 3)); ed.append(e.ravel()); o += len(v); s0 = MOUND + np.array([.04 * math.cos(math.radians(b)), .04 * math.sin(math.radians(b)), -.03]); pet.add(tube([s0, s0 * .5 + b0 * .5 + [0, 0, .03], b0 + Rm @ [.0, 0, .002]], [.012, .010, .008], 10), 'stem')
        mm = .0056; fr = lambda iv, iu: P[np.clip((np.asarray(iv) * 95).astype(int), 0, 95), np.clip(((np.asarray(iu) + 1) / 2 * 71).astype(int), 0, 71)]
        k = 16; iv, iu = rng.uniform(.1, .92, k), rng.uniform(-.85, .85, k); s = rng.uniform(.003, .0085, k); B.put('dewdrop', fr(iv, iu) + [0, 0, 1] * (s * .40)[:, None], s, None)
        if i in (0, 1, 2, 3, 4):      # huts where the side veins leave the midrib, lamps along it, people on their way
            iv = np.array([.30, .52, .72])[:3 if i < 3 else 2]; sd = np.where((np.arange(len(iv)) + i) % 2, .30, -.30); h_ = fr(iv, sd); B.put('hut', h_ + [0, 0, .7 * mm], mm * np.array([1.0, .9, .85])[:len(iv)], rng.uniform(4.0, 5.4, len(iv)), rng.integers(0, 10, len(iv))); k = 16; iv, iu = rng.uniform(.08, .9, k), rng.normal(0, .16, k); B.put('person', fr(iv, iu) + [0, 0, .0006], mm * rng.uniform(1.25, 1.5, k), rng.uniform(0, 6, k), rng.integers(0, 12, k)); B.put('goods', fr(np.array([.40]), np.array([-.2])), mm * .8, 1.0, i % 5); B.put('lamp', fr(np.array([.18, .62]), np.array([.12, -.12])), mm, np.array([1.0, 4.0]))
    W.mesh('bigleaves', np.concatenate(V), np.concatenate(Fc), [M['bigleaf']], smooth=True, attrs={'puv': ('FLOAT_VECTOR', 'POINT', np.concatenate(puv).astype('f4')), 'edge': ('FLOAT', 'POINT', np.concatenate(ed).astype('f4'))}); to_mesh(W, 'petioles', pet, M, smooth=50, proto=False)
    # gardeners: on the lower petals with baskets, on ladders up from the leaves, hoists from the petal tips
    P2 = {a: (P, wh) for P, q, a, wh in G_}; pts, who = [], []
    for P, q, a, wh in G_:
        Pw = P @ F.T; N_ = unit(np.cross(np.gradient(Pw, axis=1), np.gradient(Pw, axis=0))); N_ *= np.sign(N_ @ F[:, 2])[..., None]
        for iv, iu in rng.uniform([.42, -.5], [.86, .5], (5, 2)):
            i, j = int(iv * 51), int((iu + 1) / 2 * 29); p, nn = Pw[i, j], N_[i, j]
            if nn[2] > .62 and wh > 0 and not W.clear(p[None] + [0, 0, .01], .008, .24)[0]: pts.append(p); who.append(iv)
    pts = np.array(pts); n = len(pts); mg = .0046; B.put('person', pts, mg * rng.uniform(1.25, 1.45, n), rng.uniform(0, 6, n), rng.integers(0, 12, n)); k = n // 3; B.put('basket', pts[:k] + F[:, 0] * .0075, mg * 1.2, rng.uniform(0, 6, k), 0); W.gard = n
    tips = [(P @ F.T)[46, 15] for P, q, a, wh in G_ if wh == 2]
    for i, tp in enumerate(tips):
        if tp[2] > -.02: continue
        zb = max(-.60, tp[2] - .30); c = tp + [0, -.012, 0]; ropes.add(tube([tp, c, [c[0], c[1], zb + .012]], .00035, 4), 'rope'); B.put('basket', [c[0], c[1], zb], .0062, i, 0)
    for x, y, zt_ in ((-.21, -.30, -.30), (.20, -.33, -.28), (-.40, -.13, -.13), (.40, -.16, -.10), (.03, -.36, -.36)): L_ = 34 if zt_ < -.2 else 46; ft = np.array([x * 1.12, y - .07, zt_ - .19]); d = np.array([x, y, zt_]) - ft; ln = np.linalg.norm(d); R_ = np.c_[unit(np.cross(unit(np.cross([0, 0, 1.0], d)), d)), unit(np.cross([0, 0, 1.0], d)), unit(d)]; s = ln / 20.0; B.put('ladder', ft, s, R_, 0); k = 2; tt = np.array([.35, .78]); B.put('person', ft + d * tt[:, None] - R_[:, 0] * 0 + [0, -.0035, 0], .0048 * 1.35, math.atan2(d[1], d[0]) + math.pi / 2, rng.integers(0, 12, 2))
    # bees
    C_ = [(-.52, .30, .34, .050), (.58, .36, .16, .055), (-.66, -.14, .22, .046), (.50, -.34, .42, .052), (-.36, .58, .08, .044), (.30, .62, -.05, .042), (-.95, .55, -.3, .060), (1.05, .10, -.2, .062), (.86, .80, -.7, .065), (-1.25, -.25, -.1, .066), (.262, .118, .06, .040), (-.205, -.185, .05, .040)]; c = np.array([q[:3] for q in C_]); s = np.array([q[3] for q in C_]); w = c @ F.T; to = unit(-w + F[:, 2] * .10); to[:, 2] += .15; R_ = aim(to); bees = [to_mesh(W, f'bee{i}', bee(i), M, smooth=50) for i in range(2)]; ob = W.instances('bees', bees, w, s, eulers(R_), np.arange(len(w)) % 2); ph = rng.uniform(0, 6, len(w)); amp = np.where(np.arange(len(w)) < 10, 1.0, .03)
    def fly(fr, u): t = fr['t']; q = w + (np.c_[np.sin(t * 1.9 + ph), np.sin(t * 2.3 + 2 * ph), np.sin(t * 3.1 + 3 * ph) + .35 * fr['beat']] * (s * .42 * amp)[:, None]); ob.data.vertices.foreach_set('co', q.astype('f4').ravel()); ob.data.update()
    W.tick.append(fly); obs['ladder'] = [to_mesh(W, 'ladder', ladder(20.0), M)]; obs['basket'] = [to_mesh(W, 'basket', basket(), M)]; obs['dewdrop'] = [b1]
