"""Hold Still, green: wood that has been dead for decades. log(...) = one stem or limb along any way: silver over brown, long drying cracks that twist, knots, plates of old bark, char, torn or burnt ends.
Every soup carries c = (bark, relief 0 crack .. 1 surface, char, fresh torn wood) and grain = place in the straight log (for the shader)."""
import numpy as np
import green_mesh as G
from green_mesh import nrm
UP = np.array([0, 0, 1.]); TAU = 2 * np.pi; smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def tile(g, nu, lz, T, Z):
    """soft noise 0..1 that closes around the log: nu cells around, lz metres long"""
    nr = int(np.max(Z) / lz) + 6; q = g.random((nr, nu)); u = (T / TAU * nu) % nu; v = np.clip(Z / lz + 2, 0, nr - 1.01) * np.ones_like(u); a, b = np.floor(u).astype(int) % nu, np.floor(v).astype(int); fu, fv = u - np.floor(u), v - b; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv); a1, b1 = (a + 1) % nu, np.minimum(b + 1, nr - 1); return (q[b, a] * (1 - fu) + q[b, a1] * fu) * (1 - fv) + (q[b1, a] * (1 - fu) + q[b1, a1] * fu) * fv


def crooked(p, d, L, g, bend=.10, n=60, rise=0.):
    """a way that is never straight: slow sweeps and two or three kinks"""
    p, d = np.asarray(p, float), nrm(np.asarray(d, float)); a, b = [q[0] for q in G.frame(d[None])]; t = np.linspace(0, 1, n); o = np.zeros((n, 2))
    for k in range(2):
        for q in range(1, 4): o[:, k] += g.normal(0, 1) * bend / q ** 1.3 * (np.sin(q * 3.1 * t + g.uniform(0, 6)) )
        for _ in range(3): c = g.uniform(.15, .9); o[:, k] += g.normal(0, .9) * bend * np.maximum(t - c, 0)
        o[:, k] -= o[0, k]
    return p + d * (L * t)[:, None] + (a * o[:, :1] + b * o[:, 1:]) * L + UP * (rise * L * t * t)[:, None]


def bundles(g, size, X, Y, R):
    """fibre bundles: every one breaks at its own length. 0..1 and how far from the bundle's edge"""
    n = max(6, int(4.4 * R * R / size ** 2)); n = min(n, 1500); c = (g.uniform(-1.1, 1.1, (n, 2)) * R).astype(np.float32); Z = np.stack([X.ravel(), Y.ravel()], 1).astype(np.float32); L = g.random(n); o, e = [], []
    for i in range(0, len(Z), 3000): d = np.hypot(Z[i:i + 3000, None, 0] - c[None, :, 0], Z[i:i + 3000, None, 1] - c[None, :, 1]); j = np.argpartition(d, 1, 1)[:, :2]; f = np.take_along_axis(d, j, 1); k = np.argsort(f, 1); f = np.take_along_axis(f, k, 1); j = np.take_along_axis(j, k, 1); o.append(L[j[:, 0]]); e.append(np.clip((f[:, 1] - f[:, 0]) / size, 0, 1))
    return np.concatenate(o).reshape(X.shape), np.concatenate(e).reshape(X.shape)


def log(way, rad, seed, ns=96, ds=.06, twist=.05, cracks=5., deep=1., lobes=.06, knots=(), bark=None, char=None, end0=None, end1='torn', spike=1.):
    """way (n,3), rad (n,) in metres. cracks = how many per square metre of skin. knots = [(s, angle, size)]. bark, char = functions (theta, s, noise) -> 0..1. ends: None open, 'torn', 'burnt'"""
    g = np.random.default_rng(seed); way = np.asarray(way, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; H = L[-1]; nz = max(8, int(H / ds)); s = np.linspace(0, H, nz); P = np.stack([np.interp(s, L, way[:, k]) for k in range(3)], 1); D = nrm(np.gradient(P, s, axis=0)); a = np.zeros_like(P); a[0] = G.frame(D[:1])[0][0]
    for i in range(1, nz): a[i] = nrm(a[i - 1] - D[i] * (a[i - 1] @ D[i]))
    b = np.cross(D, a); r = np.interp(s, L, rad)[:, None]; T = np.linspace(0, TAU, ns + 1)[None]; Z = s[:, None]; U = T - twist * Z; rm = float(r.mean()); ph = g.uniform(0, 6.283, 8)
    low = lobes * (np.sin(2 * U + ph[0] + .25 * Z) * .5 + np.sin(3 * U + ph[1] - .4 * Z) * .6 + .55 * np.sin(5 * U + ph[2] + .15 * Z) + .30 * np.sin(8 * U + ph[3]) * np.sin(Z * .7 + ph[4])) + .5 * lobes * (tile(g, 5, max(.5, 3 * rm), T, Z) - .5) * 2; h = np.zeros((nz, ns + 1)); rel = np.ones((nz, ns + 1))
    nc = int(cracks * TAU * rm * H); zc = g.uniform(-.05 * H, H, nc); lc = np.clip(g.lognormal(0, .7, nc) * min(2.2, .35 * H), .15, 11.); wc = np.clip(g.lognormal(0, .5, nc) * .013 * (rm / .5) ** .45, .006, .06); tc = g.uniform(0, TAU, nc); dc = np.clip(wc * g.uniform(1.6, 3.4, nc), .01, .16) * deep; wob = g.normal(0, .035, (nc, 2)); cell = TAU * rm / ns
    for i in range(nc):
        m = (s > zc[i]) & (s < zc[i] + lc[i])
        if m.sum() < 2: continue
        q = (s[m] - zc[i]) / lc[i]; body = np.sin(np.pi * q) ** .6; cen = tc[i] + twist * s[m] + wob[i, 0] * np.sin(q * 7 + i) + wob[i, 1] * np.sin(q * 17 + 2 * i) * .5; d = np.abs((T - cen[:, None] + np.pi) % TAU - np.pi) * r[m]; w = np.maximum(wc[i] * body, .3 * cell)[:, None] + 1e-6; f = np.clip(1 - d / (w * 1.35), 0, 1) ** .55 * body[:, None]; h[m] = np.minimum(h[m], -dc[i] * f); rel[m] = np.minimum(rel[m], 1 - .95 * f); lip = np.clip(1 - np.abs(d / w - 2.0) / 1.2, 0, 1) * body[:, None]; h[m] += .10 * dc[i] * lip * (f <= 0)
    fine = tile(g, max(16, int(TAU * rm / .10)), .9, U, Z); f2 = tile(g, max(24, int(TAU * rm / .045)), .5, U, Z); h += (.018 * (fine - .5) + .008 * (f2 - .5)) * min(1., rm / .35) * deep; rel *= .80 + .20 * fine
    for sk, tk, rk in knots: d = np.hypot(((T - tk + np.pi) % TAU - np.pi) * r / rk, (Z - sk) / (rk * 1.5)); h += rk * .42 * np.exp(-d * d * 1.4) - .05 * rk * np.exp(-(d - 1.3) ** 2 * 7)
    BK = np.zeros_like(h); CH = np.zeros_like(h); n1 = tile(g, max(5, int(TAU * rm / .9)), 2.6, T, Z) * .6 + tile(g, max(9, int(TAU * rm / .34)), .9, T, Z) * .4
    if bark is not None:
        BK = np.clip(bark(T, Z, n1), 0, 1); n = max(14, int(TAU * rm / .17)); w = tile(g, max(5, n // 3), 1.1, T, Z) - .5; x = tile(g, n, 1.3, T + w * 1.6 / max(n / 8, 1), Z); y_ = tile(g, max(20, int(TAU * rm / .07)), .6, T, Z); fur = np.clip(np.abs(2 * x - 1) * 2.6, 0, 1) ** .7 * (.72 + .28 * y_); k = min(1., rm / .45); h = h * (1 - BK) + BK * (.030 + .075 * fur) * k; rel = rel * (1 - BK) + BK * fur
    if char is not None:
        CH = np.clip(char(T, Z, n1), 0, 1); al = tile(g, max(16, int(TAU * rm / .05)), .06, T, Z); cr = np.clip(np.abs(2 * al - 1) * 3, 0, 1); h += CH * (-.03 * min(1, rm / .4) + .010 * (cr - .5)); rel = rel * (1 - .5 * CH) + .5 * CH * cr
    h[:, -1], rel[:, -1], BK[:, -1], CH[:, -1] = h[:, 0], rel[:, 0], BK[:, 0], CH[:, 0]; low[:, -1] = low[:, 0]; R = np.maximum(r * (1 + low) + h, .25 * r); x, y, z = np.cos(T) * R, np.sin(T) * R, np.repeat(Z, ns + 1, 1)
    C = np.stack([BK, rel, CH, np.zeros_like(h)], -1); gr = np.stack([np.cos(U) * r + g.uniform(-50, 50), np.sin(U) * r, np.repeat(Z, ns + 1, 1)], -1); at = lambda X, Y, ZZ, i: P[i] + X[..., None] * a[i] + Y[..., None] * b[i] + (ZZ - s[i])[..., None] * D[i]; V = P[:, None] + x[..., None] * a[:, None] + y[..., None] * b[:, None]

    def cap(i, sgn, kind):
        """closes an end: the rim runs out in tongues, the middle stands in broken fibres"""
        m = max(5, min(40, int(ns / 5))); u = np.linspace(1, 0, m)[:, None]; X, Y = x[i][None] * u, y[i][None] * u; R0 = float(r[i, 0])
        if kind == 'torn': (c1, e1), (c2, e2) = bundles(g, max(.45 * R0, .012), X, Y, R0), bundles(g, max(.16 * R0, .006), X, Y, R0); o = spike * R0 * (2.1 * c1 ** 2.4 * (.5 + .5 * e1) + 1.0 * c2 ** 2.2 * (.4 + .6 * e2) - .45)
        else: c1, e1 = bundles(g, max(.30 * R0, .03), X, Y, R0); o = R0 * (.55 * (1 - u ** 2) ** .6 + .22 * c1 * e1 - .12)          # burnt round
        o[:, -1] = o[:, 0]; o[-1] = o[-1].mean(); Q = P[i] + X[..., None] * a[i] + Y[..., None] * b[i] + (sgn * o)[..., None] * D[i]; cc = np.zeros(X.shape + (4,)); cc[..., 1] = np.clip(.45 + .55 * (o - o.min()) / (np.ptp(o) + 1e-9), 0, 1); cc[..., 3] = 1. if kind == 'torn' else 0.; cc[..., 2] = 0. if kind == 'torn' else 1.; cc[0, :, 3] *= .4; return Q, cc, o[0], np.stack([X + 7., Y, s[i] + sgn * o * .3], -1)
    out, F, CC, GR, off = [], [], [], [], 0
    grid = lambda m, n, flip: (lambda q: np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if not flip else np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]]))((lambda k: np.stack([k, k + 1, k + n + 2, k + n + 1], -1).reshape(-1, 4))(np.arange(m - 1)[:, None] * (n + 1) + np.arange(n)[None])); caps = []
    for i, sgn, kind in ((0, -1., end0), (nz - 1, 1., end1)):
        if kind: Q, cc, rim, gg = cap(i, sgn, kind); V[i] = Q[0]; caps.append((Q, cc, gg, sgn < 0))
    out.append(V.reshape(-1, 3)); F.append(grid(nz, ns, False)); CC.append(C.reshape(-1, 4)); GR.append(gr.reshape(-1, 3)); off = V.shape[0] * V.shape[1]
    for Q, cc, gg, fl in caps: out.append(Q.reshape(-1, 3)); F.append(grid(Q.shape[0], ns, fl) + off); CC.append(cc.reshape(-1, 4)); GR.append(gg.reshape(-1, 3)); off += Q.shape[0] * Q.shape[1]
    q = G.soup(np.concatenate(out), np.concatenate(F), np.concatenate(CC)); q['grain'] = np.concatenate(GR).astype(np.float32); q['ends'] = (P[0], -D[0], P[-1], D[-1]); return q


def needles_of_wood(p, d, r, g, n=60, long=.8):
    """single splinters that stand in a break"""
    a, b = G.frame(np.array([d])); an = g.uniform(0, TAU, n); q = r * np.sqrt(g.random(n)) * .95; c = G.Cords(p + (a * np.cos(an)[:, None] + b * np.sin(an)[:, None]) * q[:, None] - d * .25 * r, d + g.normal(0, .06, (n, 3)), r * (.5 + 2.6 * g.random(n) ** 2.5) * long, 0., r * .075, r * .008, g.random(n), 1, 1, 0.); t = c.tubes(3, 4, .3, g); k = len(t['v']); t['c'] = np.tile(np.float32([0, .8, 0, .8]), (k, 1)); t['grain'] = (np.asarray(t['v']) * [1, 1, .2]).astype(np.float32); return t


def twigs(p, d, L, r, g):
    """thin dead twigs: crooked, forked once or twice"""
    out = []
    for q, e, l, w in zip(p, d, L, r):
        W = crooked(q, e, l, g, .16, 14); R = np.linspace(w, w * .25, 14); out.append(log(W, R, int(g.integers(1 << 30)), 7, l / 14, 0., 0., 0., .05, spike=2.))
        for _ in range(g.integers(0, 3)): i = g.integers(4, 11); W2 = crooked(W[i], nrm(e + g.normal(0, .8, 3)), l * g.uniform(.2, .45), g, .16, 9); out.append(log(W2, np.linspace(R[i] * .6, R[i] * .15, 9), int(g.integers(1 << 30)), 6, l / 20, 0., 0., 0., .05, spike=2.))
    return out


def join(L):
    L = [q for q in L if q]; n = np.cumsum([0] + [len(q['v']) for q in L]); return dict(v=np.concatenate([q['v'] for q in L]), f=np.concatenate([q['f'] + k for q, k in zip(L, n)]), c=np.concatenate([q['c'] for q in L]), grain=np.concatenate([q['grain'] for q in L]))


def silver_mat(name='green_silver', ember=False, warm=False):
    """the look of it. ember = the burning end: char with a glowing edge (green_ember)"""
    from green_bpy import new_mat
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='g'); se = N('ShaderNodeSeparateColor', inp={0: at.outputs['Color']}); bark, rel, char, fresh = se.outputs[0], se.outputs[1], se.outputs[2], at.outputs['Alpha']; gr = N('ShaderNodeAttribute', attribute_name='grain').outputs['Vector']; sc = lambda v: N('ShaderNodeVectorMath', operation='MULTIPLY', inp={0: gr, 1: v}).outputs[0]; noise = lambda v, d=6, r=.6: N('ShaderNodeTexNoise', inp={0: v, 'Scale': 1., 'Detail': d, 'Roughness': r}).outputs[0]
    fib, fib2, big, pat = noise(sc((26, 26, .9)), 7, .68), noise(sc((90, 90, 3.)), 5, .7), noise(sc((1.1, 1.1, .22)), 5), noise(sc((5., 5., .5)), 6, .65)
    wood = N.ramp(fib, [(.26, (.066, .051, .040)), (.46, (.160, .134, .111)), (.62, (.232, .204, .176)), (.80, (.335, .305, .272))]); brown = N.ramp(fib, [(.28, (.055, .030, .018)), (.55, (.165, .095, .058)), (.80, (.27, .175, .115))]); wood = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', N.math('ADD', N.math('MULTIPLY', big, .6), N.math('MULTIPLY', pat, .4)), .47), 5., clamp=True), wood, brown); wood = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', pat, .60), 6., clamp=True), wood, (.050, .042, .036))
    tw = N.ramp(fib2, [(.28, (.20, .105, .058)), (.55, (.40, .245, .145)), (.80, (.56, .39, .25))]); wood = N.mix(fresh, wood, tw); wood = N.mix(1., wood, N.ramp(rel, [(.05, (.10, .075, .06)), (.45, (.62, .58, .55)), (.90, (1.08, 1.08, 1.08))]), 'MULTIPLY')
    bn = noise(sc((34, 34, 1.5)), 7, .72); bk = N.ramp(bn, [(.28, (.050, .019, .011)), (.48, (.185, .076, .040)), (.64, (.320, .150, .082)), (.80, (.46, .265, .160))] if warm else [(.28, (.036, .015, .010)), (.50, (.120, .050, .030)), (.64, (.185, .088, .056)), (.80, (.27, .175, .130))]); bk = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', pat, .60 if warm else .46), 3.5, clamp=True), bk, (.125, .098, .080)); bk = N.mix(1., bk, N.ramp(rel, [(.12, (.10, .08, .07)), (.55, (.75, .72, .70)), (.95, (1.12, 1.12, 1.12))]), 'MULTIPLY'); col = N.mix(bark, wood, bk); cc = N.ramp(noise(sc((22, 22, 9)), 6, .7), [(.3, (.018, .0165, .0155)), (.75, (.058, .054, .050))]); col = N.mix(char, col, cc)
    hh = N.math('ADD', N.math('MULTIPLY', fib, 1.), N.math('ADD', N.math('MULTIPLY', fib2, .35), N.math('MULTIPLY', bn, .5))); bp = N('ShaderNodeBump', inp={'Strength': .75, 'Distance': .016, 'Height': hh}); p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .82, 'Specular IOR Level': .22}); N.link(bp.outputs[0], p.inputs['Normal'])
    if ember:
        wp = N('ShaderNodeVectorMath', operation='ADD', inp={0: sc((12, 12, 7.5)), 1: N('ShaderNodeVectorMath', operation='SCALE', inp={0: N('ShaderNodeTexNoise', inp={0: sc((16, 16, 12)), 'Scale': 1., 'Detail': 3}).outputs[1], 'Scale': 1.1}).outputs[0]}).outputs[0]; one = lambda c: N('ShaderNodeSeparateColor', inp={0: c}).outputs[0]
        ck = one(N.ramp(N('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', inp={0: wp, 'Scale': 1.}).outputs[0], [(.0, (1, 1, 1)), (.035, (.35, .35, .35)), (.09, (0, 0, 0))])); wild = N.math('MULTIPLY', N.math('SUBTRACT', noise(sc((5, 5, 4.)), 5), .44), 5., clamp=True); band = one(N.ramp(fresh, [(.04, (0, 0, 0)), (.16, (1, 1, 1)), (.34, (0, 0, 0))])); zone = one(N.ramp(fresh, [(.10, (0, 0, 0)), (.6, (1, 1, 1))])); fine = N.math('MULTIPLY', N.math('SUBTRACT', noise(sc((60, 60, 40.)), 3), .40), 4., clamp=True)
        gl = N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', N.math('MULTIPLY', ck, zone), wild), N.math('MULTIPLY', N.math('MULTIPLY', band, wild), fine)), N.math('ADD', N.math('MULTIPLY', fine, .7), .3), clamp=True); v = N('ShaderNodeValue'); v.name = v.label = 'green_glow'; v.outputs[0].default_value = 6.
        p.inputs['Emission Color'].default_value = (1.0, .16, .02, 1); N.link(N.math('MULTIPLY', gl, v.outputs[0]), p.inputs['Emission Strength'])
    N.link(p.outputs[0], out.inputs[0]); return m
