"""Wall maps on rods and framed pictures. Origin at the peg, wall plane at y=0, front to -Y."""
import math, os
import numpy as np
import bpy
from geo import *
X = '/root/work/alice/tex/'
IX = {}


def mats(MT):
    def add(name, m): IX[name] = len(MT); MT.append(m)
    k = N('BK_rodwood'); c = k.img(X + 'black_walnut_veneer_02/black_walnut_veneer_02_diff_2k.jpg'); r = k.img(X + 'black_walnut_veneer_02/black_walnut_veneer_02_rough_2k.jpg', True); a = k.attr(); n = k.noise(35., 4.); col = k.scale(k.mix(c.outputs[0], a.outputs['Color'], 1., 'MULTIPLY'), k.range(n, .3, .7, .15, .28))
    col, ro, f = dusty(k, col, k.range(k.sep(r.outputs[0])[0], 0, 1, .28, .72), a.outputs['Alpha']); add('rod', k.set(color=col, rough=ro, normal=k.bump(k.noise(220., 2.), .0004, .3), spec=.22))
    k = N('BK_cord'); a = k.attr(); n = k.noise(400., 2.); add('cord', k.set(color=k.scale(a.outputs['Color'], k.range(n, .3, .7, .6, 1.2)), rough=.9, spec=.2, normal=k.bump(n, .0004, .6)))
    k = N('BK_brass'); n = k.noise(60., 5.); add('brass', k.set(color=k.mix((.30, .20, .085, 1), (.07, .045, .022, 1), k.range(n, .35, .65)), metal=k.range(n, .35, .7, .95, .5), rough=k.range(n, .3, .7, .30, .65)))
    k = N('BK_linenback'); c = k.img(X + 'rough_linen/rough_linen_diff_2k.jpg'); k.b.inputs['Roughness'].default_value = .9; n = k.noise(9., 4.); add('linen', k.set(color=k.mix(k.mix(c.outputs[0], (.62, .50, .34, 1), .7), (.20, .14, .08, 1), k.range(n, .45, .75, 0, .6)), rough=.92, spec=.15))
    for i in range(1, 5):
        if not os.path.exists(T + 'map%d_c.png' % i): continue
        k = N('BK_map%d' % i); c = k.img(T + 'map%d_c.png' % i); h = k.img(T + 'map%d_h.png' % i, True); n = k.noise(14., 5.); a = k.attr(); col = k.mix(k.scale(c.outputs[0], .84), DUST, k.math('MULTIPLY', a.outputs['Alpha'], k.range(n, .35, .65), True)); add('map%d' % i, k.set(color=col, rough=k.range(n, .3, .7, .66, .88), normal=k.bump(h.outputs[0], .0016, .8), spec=.12))
    # gilding on red bole over gesso: r = hollow, g = rubbed edge
    k = N('BK_gilt'); a = k.attr(); s = k.sep(a.outputs['Color']); n = k.noise(130., 7.); n2 = k.noise(9., 4.); fine = k.noise(320., 3.)
    gold = k.mix((.42, .285, .078, 1), (.255, .160, .045, 1), k.range(n2, .35, .65)); w = k.math('ADD', n, k.math('ADD', k.math('MULTIPLY', s[1], .13), k.math('MULTIPLY', k.range(n2, .3, .7), .10))); bole = k.range(w, .70, .77); ges = k.range(w, .845, .87); g1 = k.mix(gold, (.155, .040, .022, 1), bole); g1 = k.mix(g1, (.36, .29, .19, 1), ges)
    gr = k.math('MULTIPLY', s[0], k.range(n, .25, .55), True); g1 = k.mix(g1, (.045, .031, .020, 1), k.math('MULTIPLY', gr, .85)); met = k.math('MULTIPLY', k.math('SUBTRACT', 1, bole), k.math('SUBTRACT', 1, gr)); g1, ro, f = dusty(k, g1, k.fmix(k.range(fine, .3, .7, .34, .50), .8, k.math('MAXIMUM', bole, gr)), a.outputs['Alpha'])
    add('gilt', k.set(color=g1, metal=k.math('MULTIPLY', met, k.math('SUBTRACT', 1, f)), rough=ro, normal=k.bump(k.math('ADD', k.math('MULTIPLY', fine, .25), k.math('MULTIPLY', w, .8)), .0009, .5)))
    k = N('BK_ebonised'); a = k.attr(); s = k.sep(a.outputs['Color']); n = k.noise(110., 7.); w = k.range(k.math('ADD', n, k.math('MULTIPLY', s[1], .20)), .74, .82); c = k.mix((.0105, .0085, .0075, 1), (.085, .045, .022, 1), w); c, ro, f = dusty(k, c, k.fmix(k.range(n, .3, .7, .24, .42), .55, w), a.outputs['Alpha']); add('black', k.set(color=c, rough=ro, normal=k.bump(k.noise(260., 2.), .0003, .35)))
    k = N('BK_maple'); a = k.attr(); s = k.sep(a.outputs['Color']); uv = k.n('UVMap').outputs[0]; mp = k.n('Mapping'); mp.inputs['Scale'].default_value = (4., 60., 1.); k.l(uv, mp.inputs[0]); g = k.noise(3., 5., mp.outputs[0]); fig = k.noise(16., 3., uv)
    v = k.n('TexVoronoi'); v.inputs['Scale'].default_value = 42.; k.l(uv, v.inputs['Vector']); eye = k.range(v.outputs['Distance'], .05, .16, 1, 0); c = k.mix((.100, .052, .017, 1), (.180, .100, .033, 1), k.range(g, .3, .7)); c = k.mix(c, (.235, .142, .052, 1), k.range(fig, .45, .62, 0, .6)); c = k.mix(c, (.050, .024, .009, 1), k.math('MULTIPLY', eye, k.range(k.noise(8., 2., uv), .42, .55, 0, .9)))
    c = k.mix(c, (.035, .020, .011, 1), k.math('MULTIPLY', s[0], .75)); c, ro, f = dusty(k, c, k.range(k.noise(30., 4.), .3, .7, .24, .42), a.outputs['Alpha']); add('maple', k.set(color=c, rough=ro))
    k = N('BK_pictures'); c = k.img(T + 'pics_c.png'); add('pics', k.set(color=k.scale(c.outputs[0], .80), rough=.88, spec=.2, normal=k.bump(k.noise(26., 3.), .0012, .25)))
    k = N('BK_backpaper'); n = k.noise(18., 5.); add('back', k.set(color=k.mix((.115, .068, .034, 1), (.055, .034, .019, 1), k.range(n, .35, .65)), rough=.9))
    # old window glass: thin sheet, no refraction, a little wavy, a little dusty
    k = N('BK_glass'); t = k.t; t.nodes.remove(k.b); tr_ = k.n('BsdfTransparent'); tr_.inputs[0].default_value = (.955, .965, .945, 1); gl = k.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .035; gl.inputs['Color'].default_value = (1, 1, 1, 1); bp = k.bump(k.noise(7., 2.), .010, .16); k.l(bp, gl.inputs['Normal']); fr = k.n('Fresnel'); fr.inputs['IOR'].default_value = 1.5; f2 = k.math('MULTIPLY', fr.outputs[0], 1.05, True)
    m1 = k.n('MixShader'); k.l(f2, m1.inputs[0]); k.l(tr_.outputs[0], m1.inputs[1]); k.l(gl.outputs[0], m1.inputs[2]); df = k.n('BsdfDiffuse'); df.inputs[0].default_value = (.30, .27, .22, 1); mp = k.n('Mapping'); mp.inputs['Scale'].default_value = (9., 9., 2.5); k.l(k.n('TexCoord').outputs['Object'], mp.inputs[0]); dn = k.noise(3., 6., mp.outputs[0]); m2 = k.n('MixShader'); k.put(m2.inputs[0], k.range(dn, .45, .8, .002, .022)); k.l(m1.outputs[0], m2.inputs[1]); k.l(df.outputs[0], m2.inputs[2])
    m3 = k.n('MixShader'); lp = k.n('LightPath'); t2 = k.n('BsdfTransparent'); t2.inputs[0].default_value = (.93, .94, .92, 1); k.l(lp.outputs['Is Shadow Ray'], m3.inputs[0]); k.l(m2.outputs[0], m3.inputs[1]); k.l(t2.outputs[0], m3.inputs[2]); k.l(m3.outputs[0], k.out.inputs[0]); add('glass', k.m)


def lathe(g, prof, mat, col, M=None, seg=20, uvs=2.):
    """prof [(axial x, radius)], turned about X"""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * math.pi, seg + 1); P = np.stack([np.repeat(p[:, :1], seg + 1, 1), p[:, 1:] * np.cos(a), p[:, 1:] * np.sin(a)], -1); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); UV = np.stack([np.repeat(L[:, None], seg + 1, 1) * uvs, np.broadcast_to(a / 6.283 * .1 * uvs, P.shape[:2])], -1)
    c = np.broadcast_to(np.asarray(col, float), P.shape[:2] + (4,)).copy(); c[..., 3] *= np.clip(P[..., 2] / (p[:, 1:] + 1e-6), 0, 1); st = g.mark(); g.grid(P, UV, mat, c, flip=True)
    if M is not None: g.xform(st, M)


def tube(g, path, r, mat, col, sides=8, twist=0., lobes=0):
    P = np.asarray(path, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array([0, 1., .13]); n1 = np.cross(t, up); n1 /= np.linalg.norm(n1, axis=1, keepdims=True) + 1e-9; n2 = np.cross(t, n1); a = np.linspace(0, 2 * math.pi, sides + 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); th = a[None] + (L[:, None] * twist)
    rr = r * (1 + (.30 * np.cos(lobes * a)[None] if lobes else 0)); V = P[:, None] + rr[..., None] * (np.cos(th)[..., None] * n1[:, None] + np.sin(th)[..., None] * n2[:, None]) if lobes else P[:, None] + r * (np.cos(th)[..., None] * n1[:, None] + np.sin(th)[..., None] * n2[:, None]); g.grid(V, np.stack([np.repeat(L[:, None], sides + 1, 1), np.broadcast_to(a / 6.28, V.shape[:2])], -1), mat, col)


def sagline(a, b, n, sag=.0): t = np.linspace(0, 1, n)[:, None]; P = np.asarray(a) * (1 - t) + np.asarray(b) * t; P[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]; return P


def wallmap(G, i, MT):
    rng = np.random.default_rng(500 + i); g = Geo(); W, H = .90, .70; zt = -.098; wood = np.append(np.array([[1.2, 1.1, 1.0], [.8, .74, .7], [1.5, 1.35, 1.1], [.95, .8, .7]][i - 1]), .28); rt = .0095; yt = -.014
    kn = lambda x0, r, s: [(x0, r), (x0 + s * .003, r * 1.35), (x0 + s * .006, r * 1.4), (x0 + s * .008, r * .85), (x0 + s * .011, r * 1.15), (x0 + s * .017, r * 1.45), (x0 + s * .022, r * 1.2), (x0 + s * .026, r * .6), (x0 + s * .027, .0002)]
    bar = lambda x0, r: [(x, y) for x, y in kn(-x0, r, -1)][::-1] + [(t, r * (1 + .02 * math.sin(t * 9 + i))) for t in np.linspace(-x0 + .01, x0 - .01, 9)] + kn(x0, r, 1)
    tilt = [.006, -.009, .004, -.005][i - 1]      # nothing hangs quite level
    lathe(g, bar(W / 2 + .004, rt), IX['rod'], wood, tr(0, yt, zt)); zb = zt - rt - H + .004; rb = .0125; lathe(g, bar(W / 2 + .004, rb), IX['rod'], wood, tr(0, -.016, zb))
    nx, nz = 57, 45; u = np.linspace(0, 1, nx); v = np.linspace(0, 1, nz); U, V = np.meshgrid(u, v); f = np.sin(V * math.pi); y = np.interp(V, [0, .02, .06, .94, .98, 1], [yt - rt - .0012, yt - rt - .001, yt - rt + .002, -.016 - rb + .003, -.016 - rb - .001, -.016 - rb - .0012])
    r = [rng.uniform(0, 6.28) for _ in range(8)]; y = y + f * (.0040 * np.sin(U * 9 + r[0] + 1.5 * V) + .0026 * np.sin(U * 17 + r[1] - 2 * V) + .0030 * np.sin(V * 7 + r[2])) - .004 * f; e = np.minimum(U, 1 - U); y -= .010 * f * np.exp(-e / .035) * (np.where(U < .5, .4 + .6 * math.sin(r[3]) ** 2, .4 + .6 * math.sin(r[4]) ** 2)); fold = np.zeros_like(U)
    for k in range(1, [4, 4, 3, 4][i - 1]): fold += np.exp(-np.abs(U - k / [4, 4, 3, 4][i - 1]) / .012)
    y += .0016 * fold * f; y = np.minimum(y, -.0015); xs = (U - .5) * W * (1 - .004 * f); zs = zt - rt * .2 - V * (H + .004); P = np.stack([xs, y, zs], -1); col = np.zeros(P.shape[:2] + (4,)); col[..., :3] = 1; col[..., 3] = .30 * np.exp(-V / .10) + .12 * fold.clip(0, 1); g.grid(P, np.stack([U, 1 - V], -1), IX['map%d' % i], col, flip=True)
    B = P[::2, ::2] + np.array([0, .0012, 0]); g.grid(B, np.stack([U, V], -1)[::2, ::2] * [2.8, 2.2], IX['linen'], (1, 1, 1, 0))
    for s in (0, -1): E = np.stack([P[:, s], P[:, s] + [0, .0012, 0]], 1); g.grid(E, np.stack([np.stack([V[:, 0], V[:, 0] * 0], -1)] * 2, 1), IX['linen'], (1, 1, 1, 0), flip=bool(s))
    g.xform(0, tr(0, 0, zt) @ rot('y', tilt) @ tr(0, 0, -zt))
    for s in (-1, 1):      # cord from the peg, looped round the rod outside the sheet edge
        x = s * (W / 2 + .0085); zz = zt - s * tilt * W / 2; a = np.linspace(-.5, 5.6, 22); loop = np.stack([np.full(22, x) + np.linspace(-.0016, .0016, 22), yt - np.cos(a) * -(rt + .0016), zz + np.sin(a) * (rt + .0016)], -1); tube(g, loop, .0013, IX['cord'], np.append(lin((150, 122, 82)), 0), 7)
        tube(g, sagline((s * .0035, -.026, .0042), (x, yt - .001, zz + rt + .001), 150, .004), .0014, IX['cord'], np.append(lin((150, 122, 82)), 0), 8, 900., 2)
    lathe(g, [(-.002, .0001), (-.002, .0105), (.002, .0112), (.006, .0085), (.010, .0062), (.030, .0056), (.040, .0066), (.046, .0085), (.050, .0085), (.054, .006), (.0555, .0001)], IX['rod'], (.9, .75, .65, .3), rot('x', math.radians(-7)) @ rot('z', -math.pi / 2), 16)
    a = np.linspace(0, math.pi, 12); tube(g, np.stack([np.cos(a) * .0072, np.full(12, -.026), np.sin(a) * .0072 + .001], -1), .0014, IX['cord'], np.append(lin((150, 122, 82)), 0), 7)
    n = 'BK_map_%02d' % i; G['asset'](n, [G['obj'](n, g.mesh(n, MT))], 'wall', ['The Antipathies: two hemispheres', 'section of the Earth showing its centre', 'sea chart', 'county map'][i - 1] + '; origin at the peg (wall plane y=0), sheet 0.90 x 0.70 m')


# profiles: (outward from the sight edge mm, height off the wall mm, hollow, rubbed)
PROF = {
    'gilt_wide': [(0, 9, .6, .3), (.6, 11, .2, 1), (2.5, 12, .1, 1), (4, 10.5, 1, 0), (6, 12, .8, .1), (13, 13.5, .5, .1), (21, 18.5, .4, .2), (27, 26, .3, .4), (29, 28.5, .1, .9), (31, 28, .9, .1), (32.5, 30, .3, .7), (37, 34, 0, 1), (42, 33, 0, 1), (46, 28, .2, .7), (48, 22, .9, .1), (50, 20, .2, .8), (50, 1, .6, .2)],
    'gilt_slim': [(0, 7, .6, .3), (.8, 9, .1, 1), (3, 9.6, .1, .9), (4.2, 8.2, 1, 0), (7, 9.5, .6, .1), (12, 14, .4, .2), (15, 18, .1, .9), (18, 18.8, 0, 1), (20, 17, .1, .9), (20.5, 14, .6, .3), (20.5, 1, .6, .2)],
    'black': [(0, 8, .5, .2), (.5, 9.6, .2, .9), (2.6, 10, .1, .8), (3.4, 8.8, .9, 0), (6, 11.6, .4, .1), (11, 15.4, .2, .2), (16, 16.6, 0, .5), (20, 15.4, .1, .9), (21.6, 13, .2, 1), (22, 11, .3, .5), (22, 1, .4, .2)],
    'maple': [(0, 7.4, .7, .2), (.6, 8.8, .2, .6), (2.2, 9.2, .1, .5), (3., 8, .9, 0), (4, 12.6, .3, .3), (6, 14.6, .1, .4), (12, 17.2, 0, .3), (19, 17.6, 0, .3), (25, 15.6, 0, .4), (27.2, 13.4, .1, .8), (28, 11, .2, .5), (28, 1, .4, .1)]}


def frame(G, i, pic, w, h, prof, mat, oval, MT, lean, sag):
    import pics_cells as pc
    rng = np.random.default_rng(700 + i); g = Geo(); pr = np.array(PROF[prof]); fw = pr[:, 0].max() * .001; sw, sh = w / 2 - fw, h / 2 - fw; fine = prof == 'gilt_wide'
    if oval:
        n = 112; a = np.linspace(0, 2 * math.pi, n + 1); path = np.stack([sw * np.cos(a), sh * np.sin(a)], -1); nn = np.stack([np.cos(a) * sh, np.sin(a) * sw], -1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); segs = [(path, nn)]
    else:
        C = [(-sw, -sh), (sw, -sh), (sw, sh), (-sw, sh)]; segs = []
        for k in range(4):
            a, b = np.array(C[k]), np.array(C[(k + 1) % 4]); L = np.linalg.norm(b - a); m = max(6, int(L / (.0028 if fine else .03))); t = np.linspace(0, 1, m + 1)[:, None]; d = (b - a) / L; no = np.array([d[1], -d[0]]); q = a + (b - a) * t; nn = np.repeat(no[None], m + 1, 0); segs.append((q, nn, d, L))
    ul = 0
    for sg in segs:
        q, nn = sg[:2]; m = len(q); O = pr[:, 0] * .001; Yh = np.repeat(pr[:, 1][None] * .001, m, 0); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); XY = q[:, None] + nn[:, None] * O[None, :, None]; cav = np.repeat(pr[:, 2][None], m, 0); rub = np.repeat(pr[:, 3][None], m, 0)
        if not oval:      # mitres: slide the outer points along the side
            d, L = sg[2:]; e = (s / L - .5) * 2; XY = XY + d * (e[:, None] * O[None])[..., None]
            if fine:
                cx = np.minimum(s, L - s)[:, None] * 1000; o = pr[:, 0][None]; ph = s[:, None] / .0135 * 2 * math.pi      # leaf-and-tongue run in the hollow, a torus of laurel, shells at the corners
                band = np.exp(-((o - 15) / 6.) ** 2); lf = np.abs(np.sin(ph / 2)) ** .7; Yh += .0024 * band * lf; cav += band * (1 - lf) * .8 - band * lf * .4; rub += band * lf * .7; tor = np.exp(-((o - 39) / 4.) ** 2); lr = np.abs(np.sin(ph * .75 + o * .16)); Yh += .0016 * tor * (lr - .5); cav += tor * (1 - lr) * .7; an = np.arctan2(o + 4, cx + 4); rd = np.hypot(cx, o - 4); sh_ = np.exp(-(rd / 34.) ** 4); fan = np.abs(np.cos(an * 7)) ** .6; Yh += sh_ * (.0040 * fan + .0012) * np.clip(o / 8, 0, 1); cav += sh_ * (1 - fan) * .9 - .3 * sh_ * fan; rub += sh_ * fan * .8
        Yh += .0003 * np.sin(s * 40 + i)[:, None]; P = np.stack([XY[..., 0], -Yh, XY[..., 1]], -1); lens = np.concatenate([[0], np.cumsum(np.hypot(np.diff(pr[:, 0]), np.diff(pr[:, 1])))]) * .001; UV = np.stack([np.repeat(s[:, None], len(O), 1) + ul, np.repeat(lens[None], m, 0)], -1) * 3.; ul += .37
        gz = np.gradient(Yh, axis=1) / (np.gradient(O)[None] + 1e-5); top = np.clip(-gz * nn[:, None, 1] * (O.max() > 0), 0, 1) * (nn[:, 1:2] > .3) + np.clip(gz * nn[:, None, 1] * -1 * -1, 0, 1) * (nn[:, 1:2] < -.3); col = np.stack([cav.clip(0, 1), rub.clip(0, 1), rub * 0, (top * .9).clip(0, 1)], -1); g.grid(P, UV, IX[mat], col, flip=False)
        g.grid(np.stack([P[:, -1], P[:, -1] * [1, 0, 1] + (P[:, 0] - P[:, -1]) * [.9, 0, .9]], 1), np.stack([UV[:, -1], UV[:, 0]], 1), IX['back'], (1, 1, 1, 0), flip=False)
    if fine:      # beading at the sight edge
        per = 2 * (sw + sh) * 2; nb = int(per / .0052); a = np.linspace(0, 2 * math.pi, 6); b = np.linspace(0, math.pi / 2, 3)
        for k in range(nb):
            t = k / nb * per; e = [(2 * sw, (-sw, -sh), (1, 0)), (2 * sh, (sw, -sh), (0, 1)), (2 * sw, (sw, sh), (-1, 0)), (2 * sh, (-sw, sh), (0, -1))]
            for L, o, d in e:
                if t < L: break
                t -= L
            c = np.array(o) + np.array(d) * t; no = np.array([d[1], -d[0]]); c = c + no * .0082 * 1.; r = .0021
            if rng.random() < .02: continue
            S = np.stack([c[0] + r * np.outer(np.cos(b), np.cos(a)), -(.0128 + r * np.outer(np.sin(b), np.ones(6))), c[1] + r * np.outer(np.cos(b), np.sin(a))], -1); cc = np.zeros(S.shape[:2] + (4,)); cc[0, :, 0] = 1; cc[1:, :, 1] = 1; g.grid(S, np.zeros(S.shape[:2] + (2,)), IX['gilt'], cc, flip=False)
    # the picture, just behind the glass, cockled a little
    cw, ch, cx, cy = pc.CELLS[pic]; ar = (sw + .003) / (sh + .003); uw, uh = (cw, cw / ar) if cw / ch < ar else (ch * ar, ch); uw, uh = uw * .985, uh * .985; nx = 9; u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, nx)); mask = 1.
    if oval: uu = u * np.sqrt(1 - v * v / 2); vv = v * np.sqrt(1 - u * u / 2); u, v = uu, vv
    y = -.0052 + .0007 * np.sin(u * 3 + i) * np.cos(v * 2.5 + 2 * i); P = np.stack([u * (sw + .003), y, v * (sh + .003)], -1); UV = np.stack([(cx + cw / 2 + u * uw / 2) / 4096, 1 - (cy + ch / 2 - v * uh / 2) / 4096], -1); g.grid(P, UV, IX['pics'], (1, 1, 1, 0))
    g.grid(np.stack([u * (sw + .004), u * 0 - .0012, v * (sh + .004)], -1), UV, IX['back'], (1, 1, 1, 0), flip=True)
    # hang it: foot against the wall, head leaning out
    zc = -(.10 + h / 2) + 0.; th = math.radians(lean); M = tr(0, -.0005, -(.10 + h)) @ rot('x', th) @ rot('y', sag) @ tr(0, 0, h / 2); g.xform(0, M); A = [(M @ np.array([s * w * .36, -.001, h * .34, 1]))[:3] for s in (-1, 1)]
    for s, p in zip((-1, 1), A):      # brass wire, passing behind the frame
        q = sagline((s * .0022, -.017, .0022), p, 30, .0); tube(g, q, .00055, IX['brass'], (1, 1, 1, 0), 6); a = np.linspace(0, 6.283, 13); tube(g, np.stack([p[0] + .005 * np.cos(a), np.full(13, p[1]), p[2] + .005 * np.sin(a)], -1), .0009, IX['brass'], (1, 1, 1, 0), 5)
    a = np.linspace(0, math.pi, 9); tube(g, np.stack([np.cos(a) * .0032, np.full(9, -.017), np.sin(a) * .0032 + .0005], -1), .00055, IX['brass'], (1, 1, 1, 0), 6)
    lathe(g, [(-.004, .0001), (-.004, .0024), (.020, .0022), (.0205, .0058), (.022, .0072), (.0245, .0066), (.0262, .0040), (.0268, .0001)], IX['brass'], (1, 1, 1, 0), rot('x', math.radians(-6)) @ rot('z', -math.pi / 2), 14)
    n = 'BK_frame_%02d' % i; gg = Geo(); gg.grid(np.stack([u * (sw + .003), u * 0 - .0072, v * (sh + .003)], -1), np.stack([u, v], -1), 0, (1, 1, 1, 0)); gg.xform(0, M); body = G['obj'](n, g.mesh(n, MT, 40)); glass = G['obj'](n + '__glass', gg.mesh(n + '__glass', [MT[IX['glass']]])); glass.parent = body
    G['asset'](n, [body, glass], 'wall', '%s in a %s%s frame; origin at the peg, leans out %.1f deg; glass is a separate object' % (pic, 'oval ' if oval else '', {'gilt': 'gilt', 'black': 'black', 'maple': "bird's-eye maple"}[mat], lean))


def build(G, go):
    MT = G['MT']; mats(MT); import plan
    for i in range(1, 5):
        if 'map%d' % i in IX: go('BK_map_%02d' % i, wallmap, G, i, MT)
    sz = {p['name']: (p['w'], p['h'] - .10) for p in plan.planned() if 'frame' in p['name']}
    for i, (pic, prof, mat, oval, lean, sag) in enumerate([('man', 'black', 'black', 0, 4., .008), ('foxglove', 'maple', 'maple', 0, 3.2, -.006), ('hare', 'black', 'black', 0, 3.6, .010), ('landscape', 'gilt_wide', 'gilt', 0, 4.4, -.004),
                                                           ('sampler', 'maple', 'maple', 0, 3., .012), ('lady', 'gilt_slim', 'gilt', 1, 3.8, 0.), ('tea', 'gilt_slim', 'gilt', 0, 3.4, -.010), ('child', 'black', 'black', 1, 4.2, .004)]):
        go('BK_frame_%02d' % (i + 1), frame, G, i + 1, pic, *sz['BK_frame_%02d' % (i + 1)], prof, mat, oval, MT, lean, sag)
