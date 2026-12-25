"""bark and fire hollows of the giant sequoias: giant_trunk() makes the stem (called through green_trees.giant_trunk), giant_mat() its material (through green_bpy.giant_mat). Both read the shared tile of green_barktile2.py"""
import numpy as np
import green_mesh as G
TILE = 'green_giantbark2'
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_tile = {}


def bark_tile(cu, cv):
    """the height of the shared bark tile, averaged to cells of cu x cv metres; row 0 = foot"""
    if not _tile: _tile[0] = np.load(f'/root/work/holdstill/tex/{TILE}_h.npy').astype(np.float32)
    q = _tile[0]; k = tuple(2 ** int(np.clip(round(np.log2(max(c / s, 1))), 0, 7)) for c, s in ((cu, 8. / q.shape[1]), (cv, 24. / q.shape[0])))
    if k not in _tile: _tile[k] = q.reshape(q.shape[0] // k[1], k[1], q.shape[1] // k[0], k[0]).mean((1, 3))
    return _tile[k]


def broken(g, hi, step, amp):
    """a line that runs straight and jumps now and then, as function of the height: the edge of torn slabs of bark"""
    z = np.cumsum(g.uniform(.35, 1.7, int(3 * hi / step) + 8) * step) - step; y = g.normal(0, amp, len(z)); d = np.diff(z) * g.uniform(.12, .55, len(z) - 1); x = np.stack([z[:-1] + d, z[1:]], 1).ravel(); v = np.stack([y[:-1], y[:-1] + g.normal(0, .35 * amp, len(y) - 1)], 1).ravel(); return lambda q: np.interp(q, x, v)


def giant_trunk(tr, ns0, grid=(230, 170), seed=0, depth=.075, scars=None, size=1., flute=1.):
    """the stem of a giant sequoia from a plain trunk (rings with ns0 sides): fluted foot that flares out and runs up in broad flutes, the ridges of the shared bark tile as real relief, old fire hollows at the foot. uv in tiles of 8 x 24 m for giant_mat; colour data g.x = burnt (0 to .4 soot on the bark, .5 the edge, 1 charred wood), g.y = height in the broad flutes, g.z = random number of the tree
    scars: list of (angle, width, height) or None = one or two by chance. size: scale of the tile (a cedar has finer ridges), flute: strength of the fluted foot. The columns of the grid gather at the edges of the hollows, the number of triangles stays that of the grid"""
    g = np.random.default_rng(seed + 700); v = np.asarray(tr['v'], float).reshape(-1, ns0 + 1, 3); C = v[:, :-1].mean(1); R = np.linalg.norm((v[:, :-1] - C[:, None])[..., :2], axis=-1).mean(1); z0 = v[:, 0, 2]; H = z0.max(); ns, nz = grid; z = np.concatenate([[z0.min()], np.linspace(0, 1, nz) ** 1.30 * H]); c = np.stack([np.interp(z, z0, C[:, k]) for k in range(2)], 1); r = np.interp(z, z0, R); Z = np.maximum(z, 0)[:, None]; rb = float(np.interp(1.4, z0, R)); tiles = max(1, round(2 * np.pi * rb / 7.2 / size)); off = g.random(2); m = max(7, round(2 * np.pi * rb / 1.35)); g2 = np.random.default_rng(seed + 1900)
    W = [[(k, g.normal(0, .5), g.normal(0, 1), g.uniform(0, 6.283)) for k in q] for q in ((1, 2, 3),)]; phase = g.uniform(0, 3.14); W += [[(k, g.normal(0, .5), g.normal(0, 1), g.uniform(0, 6.283)) for k in q] for q in ((2, 3, 5), (2, 3, 4, 5, 6))]
    if scars is None: scars = [(g.uniform(0, 6.283), rb * g.uniform(.45, .85), rb * g.uniform(1.4, 3.)) for _ in range(int(g.integers(1, 3)))]
    wall = np.maximum(r[:, None], .3); cuts = []; th = np.linspace(0, 2 * np.pi, ns + 1); T = np.broadcast_to(th, (len(z), ns + 1))
    for a_, wi, hi in scars:                                             # upright hollow, wide at the ground, narrow pointed top; both edges straight with broken steps
        t = Z / hi; s = min(1., hi / 4.); lean = g2.normal(0, .10) * wi; mid = a_ + lean * t / wall; half = .5 * wi * np.clip(1.02 - t, 0, 1) ** g2.uniform(.36, .74); L_, R_ = [half * f + (broken(g2, hi, .80 * s, .055 * s)(Z) + broken(g2, hi, .30 * s, .020 * s)(Z) + .020 * s * np.sin(Z * 1.7 / s + g2.uniform(0, 6)) + .008 * s * np.interp(Z, np.linspace(0, hi, int(hi / .07) + 2), g2.normal(0, 1, int(hi / .07) + 2))) * np.clip(half / (.15 * wi), 0, 1) for f in g2.uniform(.88, 1.12, 2)]; cuts.append((mid, L_, R_, t, half, wi, hi, s))
    if cuts:                                                            # columns closer together along the edges
        fine = np.linspace(0, 2 * np.pi, 1600); rho = np.ones((len(z), 1600))
        for mid, L_, R_, t, half, wi, hi, s in cuts:
            on = np.clip((1.25 - t) / .25, 0, 1); d = ((fine[None] - mid + np.pi) % (2 * np.pi) - np.pi) * wall; so = lambda q: np.apply_along_axis(lambda y: np.convolve(np.pad(y, 12, 'edge'), np.ones(25) / 25, 'valid'), 0, q)
            for e_ in (d + so(L_), d - so(R_)): rho = np.maximum(rho, 1 + 9. * on * np.exp(-(e_ / .13) ** 2)); rho = np.maximum(rho, 1 + 1.6 * on * np.exp(-(e_ / .5) ** 2))
        free = np.ones(1600, bool)                                      # every hollow keeps the same number of columns at all heights: outside its window the columns run straight up, otherwise the relief ripples
        for mid, L_, R_, t, half, wi, hi, s in cuts:
            q = np.abs((fine - float(mid[0, 0]) + np.pi) % (2 * np.pi) - np.pi) < (.62 * wi + .55) / float(np.interp(.25 * hi, z, wall[:, 0])); q &= free; free &= ~q
            if q.any(): S_ = rho[:, q].sum(1, keepdims=True); rho[:, q] *= S_.max() / S_
        rho[:, free] = 1.
        cdf = np.concatenate([np.zeros((len(z), 1)), np.cumsum((rho[:, 1:] + rho[:, :-1]) * .5, 1)], 1); cdf /= cdf[:, -1:]; T = np.stack([np.interp(np.linspace(0, 1, ns + 1), q, fine) for q in cdf]); T[:, 0], T[:, -1] = 0, 2 * np.pi
    w = lambda q, hz: sum(a * np.sin(k * T + b * Z / hz + p) for k, a, b, p in q); ph = .5 * m * T + .85 * w(W[0], 14.) + phase; toe = np.abs(np.sin(ph + .25 * w(W[1], 9.))) ** .62 - .62; soft = w(W[2], 11.); toe = toe * np.clip(.80 + .42 * np.sin(2 * T + 3 * phase + .3 * w(W[0], 9.)) * np.sin(3 * T + 7 * phase), .35, 1.25); up = np.exp(-Z / (1.5 * rb)); ring = r[:, None] * (1 + flute * toe * (.30 * np.exp(-Z / (.75 * rb)) + .11 * up + .030 * np.exp(-Z / 22.)) + .035 * soft * (.35 + .65 * np.exp(-Z / 20.)))
    U, V = T / 6.283185 * tiles + off[0], z[:, None] / 24. / size + off[1]
    def read(U, V, cu, cv):
        q = bark_tile(cu, cv); hh, ww = q.shape; a, b = (U % 1) * ww - .5, np.broadcast_to((V % 1) * hh - .5, U.shape); a0, b0 = np.floor(a).astype(int), np.floor(b).astype(int); fa, fb = a - a0, b - b0; return (q[b0 % hh, a0 % ww] * (1 - fa) + q[b0 % hh, (a0 + 1) % ww] * fa) * (1 - fb) + (q[(b0 + 1) % hh, a0 % ww] * (1 - fa) + q[(b0 + 1) % hh, (a0 + 1) % ww] * fa) * fb
    h = read(U, V, 6.283 * rb / ns * 1.2 / size, max(.12, H / nz * .55) / size); burnt = np.zeros(T.shape); dent = 0 * burnt; inn = 0 * burnt; lip = 0 * burnt
    for mid, L_, R_, t, half, wi, hi, s in cuts:
        d = ((T - mid + np.pi) % (2 * np.pi) - np.pi) * wall; e = np.where(d < 0, d + L_, R_ - d) + .05 * s * (h - .7); e0 = half - np.abs(d); e = np.where(half < .01, -np.abs(d) - .02, e); e = np.where(t > 1.02, -np.hypot(d, (t - 1.02) * hi), e); thick = min(.26, .10 * rb) * s; hol = min(1.05, .36 * rb) * s
        i = smooth(-.012, .030, e); rib = .5 + .5 * np.sin(d * 21. / s + 2.5 * np.sin(Z * .7 / s + 3 * d) + seed); deep = i * (thick + hol * smooth(.0, max(.25, .42 * wi), e0) ** .8 * np.clip(half / (.22 * wi), 0, 1) - .05 * s * rib ** 2 * smooth(.05, .2, e0)); slab = broken(g2, hi, .55 * s, 1.)(Z) * .5; slab = np.clip(.5 + slab, 0, 1)
        dent = np.maximum(dent, deep); inn = np.maximum(inn, i); lip = np.maximum(lip, (.02 + .075 * slab) * s * np.exp(-np.maximum(-e, 0) / (.16 * s)) * (e < .02) * (t < 1.0)); soot = .46 * np.exp(-np.maximum(-e, 0) / (.20 * s * (1 + 2.8 * np.clip(t, 0, 1.3) ** 2)))
        burnt = np.maximum(burnt, np.where(e < -.016, soot, .53 + .47 * smooth(0, .34 * s, e)))
    slide = np.abs(np.gradient(T, axis=0)) * wall / np.maximum(np.gradient(Z, axis=0), .02); calm = 1 - .9 * smooth(.02, .16, slide)          # where columns lean along a hollow the relief would ripple: there the bump alone draws it
    rr = ring + depth * np.clip(1.2 - Z / H, .3, 1) * (h - .75) * (1 - inn) * calm - np.minimum(dent, .55 * ring) + lip; rr[:, -1] = rr[:, 0]; burnt[:, -1] = burnt[:, 0]
    P = np.stack([c[:, :1] + np.cos(T) * rr, c[:, 1:] + np.sin(T) * rr, np.repeat(z[:, None], ns + 1, 1)], -1); uv = np.stack([U, np.broadcast_to(V, U.shape)], -1); k = np.arange(len(z) - 1)[:, None] * (ns + 1) + np.arange(ns)[None]; f = np.stack([k, k + 1, k + ns + 2, k + ns + 1], -1).reshape(-1, 4); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); col = np.zeros(P.shape[:2] + (4,)); col[..., 0] = burnt; col[..., 1] = np.clip(.75 + toe * (.9 * up + .25) + .10 * soft, 0, 1); col[..., 2] = g2.random(); return G.soup(P.reshape(-1, 3), f, col.reshape(-1, 4)), uv.reshape(-1, 2)[f.ravel()]


def giant_mat(name='giant', deep=.085, tint_=None):
    """bark of a giant sequoia for trunks made by giant_trunk: one shared tile for all of them. Cinnamon ridges of single fibrous strips, dark furrows, charred hollows with an ash grey rim"""
    import bpy; from green_bpy import new_mat, tex
    if 'green_bark_' + name in bpy.data.materials: return bpy.data.materials['green_bark_' + name]
    m, N = new_mat('green_bark_' + name); mu = lambda a, b, **k: N.math('MULTIPLY', a, b, **k); ad = lambda a, b, **k: N.math('ADD', a, b, **k); su = lambda a, b, **k: N.math('SUBTRACT', a, b, **k); bw = lambda x, a, b: N.ramp(x, [(a, (0, 0, 0)), (b, (1, 1, 1))])
    out = N('ShaderNodeOutputMaterial'); uv = N('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; an = N('ShaderNodeAttribute', attribute_name='g'); earth = an.outputs['Alpha']; at = N('ShaderNodeSeparateColor', inp={0: an.outputs['Color']}); burnt, broad, own = at.outputs[0], at.outputs[1], at.outputs[2]; gp = N('ShaderNodeVectorMath', operation='ADD', inp={0: N('ShaderNodeTexCoord').outputs['Object'], 1: N('ShaderNodeCombineXYZ', inp={i: mu(own, 60. + 17 * i) for i in range(3)}).outputs[0]}).outputs[0]; flat = lambda k: N('ShaderNodeVectorMath', operation='MULTIPLY', inp={0: gp, 1: (1., 1., k)}).outputs[0]
    c = N('ShaderNodeSeparateColor', inp={0: tex(N, TILE + '_c.png', uv).outputs[0]}); base, shade, tint = c.outputs[0], c.outputs[1], c.outputs[2]; hh = tex(N, TILE + '_h.png', uv).outputs[0]
    big = N('ShaderNodeTexNoise', inp={0: flat(.22), 'Scale': .55, 'Detail': 5, 'Roughness': .6}).outputs[0]; x = ad(mu(tint, .62), mu(su(big, .5), 1.1)); x = ad(x, mu(su(own, .5), .22)); x = ad(x, .16, clamp=True)
    col = N.ramp(x, [(.05, (.085, .032, .017)), (.38, (.178, .073, .039)), (.68, (.258, .112, .061)), (.95, (.310, .160, .100))]); col = N.mix(mu(bw(big, .50, .68), .46), col, (.225, .132, .088)); col = N.mix(mu(bw(shade, .60, .92), .34), col, (.250, .165, .118))          # measured against our own trunk in the same light; weathered to grey tan in places and on single strips
    col = N.mix(1., col, N.ramp(shade, [(0., (.60, .56, .54)), (.5, (1., 1., 1.)), (1., (1.36, 1.36, 1.38))]), 'MULTIPLY')
    col = N.mix(1., col, N.ramp(base, [(.02, (.030, .020, .017)), (.38, (.17, .13, .115)), (.62, (.70, .66, .64)), (.84, (1.12, 1.12, 1.12))]), 'MULTIPLY'); col = N.mix(1., col, N.ramp(broad, [(.05, (.42, .38, .36)), (.55, (.90, .90, .90)), (.9, (1.06, 1.06, 1.06))]), 'MULTIPLY')
    run = N('ShaderNodeTexNoise', inp={0: flat(.055), 'Scale': 1.5, 'Detail': 6, 'Roughness': .62, 'Distortion': .3}).outputs[0]; col = N.mix(1., col, N.ramp(run, [(.30, (.68, .65, .63)), (.42, (1.20, 1.25, 1.27)), (.56, (1.47, 1.58, 1.62)), (.70, (1.84, 2.04, 2.14))]), 'MULTIPLY')          # long dark and light runs down the stem
    if tint_: col = N.mix(1., col, tint_, 'MULTIPLY')
    # fire: soot runs up the bark strip by strip, the edge is charred, the wood inside black and cracked into blocks, here and there bare grey wood behind the edge
    b2 = ad(burnt, mu(su(shade, .5), .30), clamp=True); col = N.mix(mu(bw(b2, .16, .44), .86), col, (.020, .015, .012)); v1 = N('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', inp={'Vector': N('ShaderNodeVectorMath', operation='ADD', inp={0: flat(.11), 1: N('ShaderNodeVectorMath', operation='MULTIPLY', inp={0: N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 7., 'Detail': 4}).outputs[1], 1: (.10, .10, .05)}).outputs[0]}).outputs[0], 'Scale': 14.}).outputs[0]; crack = bw(v1, .0, .16); streak = N('ShaderNodeTexNoise', inp={0: flat(.06), 'Scale': 9., 'Detail': 6, 'Roughness': .65}).outputs[0]
    char = N.ramp(streak, [(.30, (.007, .006, .006)), (.55, (.017, .015, .014)), (.76, (.046, .041, .037))]); char = N.mix(1., char, N.mix(crack, (.50, .50, .50), (1., 1., 1.)), 'MULTIPLY'); col = N.mix(bw(b2, .42, .52), col, char); ash = mu(N.ramp(burnt, [(.50, (0, 0, 0)), (.60, (1, 1, 1)), (.84, (.7, .7, .7)), (.97, (0, 0, 0))]), mu(bw(big, .44, .56), bw(streak, .40, .62))); col = N.mix(mu(ash, .62), col, (.165, .152, .138))
    soil = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 2.6, 'Detail': 9, 'Roughness': .7}).outputs[0]; col = N.mix(earth, col, N.ramp(soil, [(.28, (.036, .022, .014)), (.50, (.105, .066, .041)), (.74, (.190, .135, .092))]))
    inside = bw(burnt, .45, .60); hh = N.mix(inside, hh, ad(mu(crack, .10), mu(streak, .75))); hh = ad(hh, mu(earth, mu(soil, 1.6)))
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': su(.92, mu(inside, .28)), 'Specular IOR Level': .18}); bp = N('ShaderNodeBump', inp={'Strength': 1., 'Distance': deep, 'Height': hh}); N.link(bp.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m
