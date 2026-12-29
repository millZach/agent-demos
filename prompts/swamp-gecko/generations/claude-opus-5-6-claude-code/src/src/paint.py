"""Paints base colour, normal and occlusion/roughness maps texel by texel in 3D rest space.
python3 paint.py 2048"""
import sys, numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image
import gecko_sdf as S
W = '../work/'; RES = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
ss = S.smoothstep; V = S.V
def rgb(*c): return (np.array(c, float) / 255) ** 2.2          # work in linear
def mix(a, b, t): return a + (b - a) * t[:, None]
_L = np.random.default_rng(3).random((64, 64, 64)).astype(np.float32)
def noise(P, f, o=0.0):
    q = P * f + 31.7 + o; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); i &= 63; j = (i + 1) & 63
    x0, y0, z0 = i.T; x1, y1, z1 = j.T; a, b, c = t.T
    g = lambda x, y, z: _L[x, y, z]
    return ((g(x0, y0, z0) * (1 - a) + g(x1, y0, z0) * a) * (1 - b) + (g(x0, y1, z0) * (1 - a) + g(x1, y1, z0) * a) * b) * (1 - c) + ((g(x0, y0, z1) * (1 - a) + g(x1, y0, z1) * a) * (1 - b) + (g(x0, y1, z1) * (1 - a) + g(x1, y1, z1) * a) * b) * c
def fbm(P, f, o=0.0): return .57 * noise(P, f, o) + .29 * noise(P, f * 2.1, o + 5) + .14 * noise(P, f * 4.3, o + 9)
SKIN = ('torso', 'head', 'jaw', 'tail', 'legf', 'legh', 'legf_toe', 'legh_toe')

# ---------- scattered features (seeded, on the surface)
def scatter(M, n, rmin, seed, keep=None):
    rng = np.random.default_rng(seed); P, tri, N, tp = M['P'], M['tri'], M['N'], M['tpart']
    m = np.isin(tp, SKIN); t = tri[m]; q = P[t]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
    k = rng.choice(len(t), n, p=ar / ar.sum()); u = rng.random((n, 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]; w = np.c_[1 - u.sum(1), u]
    X = (q[k] * w[..., None]).sum(1); Nn = (N[t[k]] * w[..., None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    if keep is not None: g = keep(X, Nn, rng); X, Nn = X[g], Nn[g]
    if rmin:
        tr = cKDTree(X); dead = np.zeros(len(X), bool)
        for i in range(len(X)):
            if dead[i]: continue
            for j in tr.query_ball_point(X[i], rmin):
                if j > i: dead[j] = True
        X, Nn = X[~dead], Nn[~dead]
    return X, Nn
def onface(p):
    p = np.array(p, float)[None]
    for _ in range(12): p = p - S.shape(p)[:, None] * S.grad(S.shape, p)
    return p[0], S.grad(S.shape, p)[0]
def setup():
    d = np.load(W + 'mesh.npz'); u = np.load(W + 'uv.npz'); M = dict(P=d['P'], N=d['N'], tri=u['vi'][u['tl']], tpart=d['fpart'][u['tp']].astype(str)); G = {}
    away = lambda X, r: np.linalg.norm(np.c_[np.abs(X[:, 0]), X[:, 1:]] - S.EYE_C, axis=1) > r
    lipd = lambda X: np.where(X[:, 1] < S.MOUTH_CORNER_Y + .03, np.abs(X[:, 2] - S.mouth_z(X[:, 0], X[:, 1])), 1)
    G['nos'], G['nosn'] = onface((.040, -.546, .302)); G['ear'], G['earn'] = onface((.198, -.188, .268)); hole = lambda X: np.minimum(np.linalg.norm(np.c_[np.abs(X[:, 0]), X[:, 1:]] - G['nos'], axis=1), np.linalg.norm(np.c_[np.abs(X[:, 0]), X[:, 1:]] - G['ear'], axis=1)) > .026
    X, _ = scatter(M, 150000, .0037, 1); G['peb'] = X
    X, N = scatter(M, 9000, .0150, 2, lambda X, N, r: (N[:, 2] > .12 + .25 * r.random(len(X))) & (X[:, 2] > .085) & away(X, .092) & (lipd(X) > .030) & hole(X) & ~((X[:, 1] < -.44) & (r.random(len(X)) < .6)))
    r = np.random.default_rng(5); G['tub'] = X; G['tubr'] = r.uniform(.0034, .0062, len(X))
    X, N = scatter(M, 2600, .030, 7, lambda X, N, r: (N[:, 2] > -.15) & (X[:, 2] > .06) & away(X, .098) & (lipd(X) > .024) & hole(X)); G['spot'] = X; G['spotr'] = r.uniform(.0045, .0105, len(X))
    c, _ = scatter(M, 400, .12, 12, lambda X, N, r: (N[:, 2] > .55) & (X[:, 1] > -.44) & (X[:, 2] > .15) & away(X, .09))
    X, N = scatter(M, 16000, .0165, 11, lambda X, N, r: (N[:, 2] > .35) & (X[:, 2] > .12) & away(X, .097) & (cKDTree(c).query(X)[0] < .030)); k = r.permutation(len(X))[:34]
    G['weed'], G['weedn'] = X[k], N[k]; G['weedr'] = r.uniform(.0062, .0098, len(k)); G['weeda'] = r.uniform(0, 6.28, len(k))
    print('tubercles', len(G['tub']), 'spots', len(G['spot']), 'duckweed', len(G['weed']), 'pebbles', len(G['peb']), 'nostril', G['nos'].round(3), 'ear', G['ear'].round(3))
    return M, G
def init(g, names=None):
    global G, TR, NAMES; G = g; NAMES = names; TR = {k: cKDTree(G[k]) for k in ('peb', 'tub', 'spot', 'weed')}

BANDS = [(-.122, .031), (.022, .037), (.168, .028), (.300, .039), (.418, .036), (.522, .029), (.606, .021)]
def bands(P, N, A):
    """signed distance-ish to the nearest dark saddle band, plus how much band survives here"""
    y = P[:, 1] + .046 * (fbm(P, 10) - .5) + .016 * (noise(P, 34, 3) - .5) - .85 * np.maximum(A[:, 0] - .02, 0)**2 * 3.2
    tail = ss(.17, .24, P[:, 1]); low = mix(ss(-.18, .42, N[:, 2])[:, None], ss(-.80, -.25, N[:, 2])[:, None], tail)[:, 0]
    d = np.full(len(P), 1.0)
    for c, w in BANDS: d = np.minimum(d, np.abs(y - c) - w * (.35 + .65 * low))
    return d + (1 - ss(.0, .5, low)) * .03, low

def masks(P, N, part):
    A = P.copy(); A[:, 0] = np.abs(A[:, 0]); m = {}
    m['head'] = np.isin(part, ('head', 'jaw', 'lip')).astype(float) * ss(-.16, -.22, P[:, 1]); m['tail'] = ss(.18, .23, P[:, 1]); m['A'] = A
    m['leg'] = np.where(np.isin(part, SKIN), ss(.001, .024, S.shape(P, legs=False, groove=False)), 0.0); m['toe'] = np.char.endswith(part, '_toe')
    m['mz'] = np.where(P[:, 1] < S.MOUTH_CORNER_Y + .05, P[:, 2] - S.mouth_z(A[:, 0], P[:, 1]), .2); return m

def height(P, N, part):
    """skin relief in metres"""
    m = masks(P, N, part); A = m['A']; h = np.zeros(len(P)); sk = np.isin(part, SKIN) | np.char.startswith(part, 'lid')
    d, i = TR['peb'].query(P, k=2); cell = np.clip((d[:, 1] - d[:, 0]) / .0026, 0, 1); belly = ss(.1, -.5, N[:, 2])
    near = ss(.004, .016, np.abs(m['mz'])); h += sk * (.00034 - .00012 * belly - .00006 * m['head']) * (1 - (1 - cell)**2) * (.25 + .75 * near)
    d, i = TR['tub'].query(P); r = G['tubr'][i]; q = np.clip(1 - (d / r)**2, 0, 1); h += sk * .0021 * (r / .0055) * q**1.4 - sk * .0004 * np.exp(-((d - r * 1.12) / .0011)**2)
    d, i = TR['weed'].query(P); lf = leaf(P, i); h += sk * .0011 * ss(1.02, .86, lf)
    h += sk * .0011 * (fbm(P, 26, 2) - .5)
    ph = (P[:, 1] + .006 * (noise(P, 14, 8) - .5)) / .0345; g = np.abs(ph - np.round(ph)) * .0345; h -= .0017 * np.exp(-(g / .0036)**2) * m['tail'] * ss(.64, .54, P[:, 1]) * sk
    # chubby creases: nape, throat, armpit side rolls
    for y0, w, a in ((-.176, .0042, .0021), (-.150, .0036, .0012)): yy = P[:, 1] - y0 + .07 * np.maximum(.20 - P[:, 2], 0) + .008 * (noise(P, 16, 4) - .5); h -= sk * (1 - m['leg']) * a * np.exp(-(yy / w)**2) * ss(.55, .0, N[:, 2])
    # nostril, ear
    for c, n, rx, dep in ((G['nos'], G['nosn'], .0088, .0042), (G['ear'], G['earn'], .0125, .0050)):
        q = A - c; q = q - (q @ n)[:, None] * n; e = np.linalg.norm(q * V(1, 1, .62), axis=1) / rx; h -= sk * dep * np.exp(-e**2 * 1.3); h += sk * .0014 * np.exp(-((e - 1.55) / .38)**2)
    # lips: fine vertical labial scales
    lab = np.exp(-((np.abs(m['mz']) - .017) / .007)**2) * (P[:, 1] < S.MOUTH_CORNER_Y); th = np.arctan2(P[:, 0], -(P[:, 1] + .30)); k = th / .115; h -= sk * lab * .0009 * np.exp(-((k - np.round(k)) * .115 / .014)**2)
    # lamellae under the toes
    sole = m['toe'] * ss(-.3, -.7, N[:, 2]); h += sole * .0006 * np.sin((P[:, 1] * .9 + A[:, 0] * -.3) / .0034 * 3.1416)
    ld = np.char.startswith(part, 'lid')
    if ld.any(): ph = lidphi(P[ld]); h[ld] += .00022 * np.sin(np.radians(ph) * 30 + 1.5 * noise(P[ld], 22)) * ss(38, 50, np.abs(ph))
    tg = part == 'tongue'; h[tg] += .0009 * noise(P[tg], 330) - .0016 * np.exp(-(P[tg, 0] / .005)**2)
    mo = part == 'mouth'; h[mo] += .0001 * np.sin(P[mo, 1] / .011 * 3.14)
    ey = np.char.startswith(part, 'eye'); h[ey] = 0
    return h
def leaf(P, i):
    """duckweed: two overlapping lobes; <1 inside"""
    c = G['weed'][i]; n = G['weedn'][i]; r = G['weedr'][i]; a = G['weeda'][i]; q = P - c; e1 = np.cross(n, V(0, 1, .01)); e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(n, e1)
    x = (q * e1).sum(1); y = (q * e2).sum(1); u = (x * np.cos(a) + y * np.sin(a)) / r; v = (-x * np.sin(a) + y * np.cos(a)) / r; o = np.abs((q * n).sum(1)) > .006
    return np.where(o, 9, np.minimum(np.hypot(u + .42, v * 1.12) / .82, np.hypot(u - .62, v * 1.05) / .62))
F_EYE = S.eye_frame()
def lidphi(P): l = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - S.EYE_C) @ F_EYE; return np.degrees(np.arctan2(l[:, 2], l[:, 1]))

def eye_paint(P, side):
    m = V(side, 1, 1); g = S.GAZE; R = S.frame(g); n = (P * m - S.EYE_C); n /= np.linalg.norm(n, axis=1, keepdims=True); l = n @ R
    a = np.degrees(np.arccos(np.clip(l[:, 1], -1, 1))); az = np.arctan2(l[:, 2], l[:, 0]); x, y = a * np.cos(az), a * np.sin(az)
    fib = np.c_[np.cos(az), np.sin(az), a * .012]; f = noise(fib, 11) * .6 + noise(fib, 27, 4) * .4
    col = np.tile(rgb(238, 226, 178), (len(P), 1)); col = mix(col, rgb(196, 150, 78), ss(62, 100, a) * .8)          # warm sclera
    ir = mix(np.tile(rgb(255, 214, 74), (len(P), 1)), rgb(236, 128, 22), ss(24, 50, a + 10 * (f - .5))); ir = mix(ir, rgb(120, 46, 10), ss(45, 58, a))
    ir *= (.72 + .56 * f)[:, None]; ir = mix(ir, rgb(255, 238, 140), .55 * np.exp(-((np.hypot(x / 21, y / 38) - 1.12) / .10)**2)); ir = mix(ir, ir * 1.35, ss(8, -34, y) * .7)
    col = mix(col, ir, ss(59.5, 57.5, a)); col = mix(col, rgb(38, 20, 10), np.exp(-((a - 58.5) / 2.6)**2) * .92)
    w = 19.5 * np.sqrt(np.clip(1 - (np.abs(y) / 40)**2.2, 0, 1)) + .5 * np.cos(y * .30) * (np.abs(y) < 36); pup = ss(1.2, -1.2, np.abs(x) - w) * (np.abs(y) < 40)
    col = mix(col, mix(np.tile(rgb(9, 8, 12), (len(P), 1)), rgb(40, 34, 60), ss(5, -45, y) * .5), pup)
    col *= (1 - .55 * ss(8, 62, y))[:, None]                                                                        # shade under the lid
    wx = x * side                                                                                                  # same world side in both eyes
    hl = ss(1.12, .80, np.hypot((wx + 13) / 8.2, (y - 15) / 9.2)); col = mix(col, rgb(255, 255, 250), hl * .96)
    hl = ss(1.2, .6, np.hypot((wx - 12) / 5.0, (y + 19) / 4.4)); col = mix(col, rgb(220, 240, 255), hl * .55)
    return col, np.full(len(P), .07)

def paint(P, N, part):
    m = masks(P, N, part); A = m['A']; n1 = fbm(P, 11); n2 = fbm(P, 34, 6); n3 = noise(P, 150, 2); L = len(P)
    up = N[:, 2] + .30 * (n1 - .5)
    # ---- skin
    c = mix(np.tile(rgb(150, 168, 62), (L, 1)), rgb(96, 128, 46), ss(-.05, .75, up)); c = mix(c, rgb(70, 106, 52), ss(.45, .95, up) * ss(.40, .62, n1) * .8)
    c = mix(c, rgb(176, 186, 74), ss(.52, .70, n2) * .45 * ss(.8, -.1, up))
    c = mix(c, mix(np.tile(rgb(206, 176, 66), (L, 1)), rgb(168, 160, 58), ss(.35, .7, n2)), ss(.05, .42, P[:, 1]) * .72)
    cream = mix(np.tile(rgb(240, 222, 158), (L, 1)), rgb(236, 190, 140), ss(.4, .7, n1) * .45)
    bel = ss(.02, -.52, up); jw = m['head'] * ss(.004, -.014, m['mz']) * ss(.30, -.02, N[:, 2]) * ss(-.215, -.265, P[:, 1]); bel = np.maximum(bel, jw)
    bel = bel * (1 - m['leg']) + ss(-.30, -.75, N[:, 2]) * m['leg']; c = mix(c, cream, bel)
    d, low = bands(P, N, A); nohead = 1 - m['head']; leg = m['leg']
    bd = ss(.0022, -.0022, d) * nohead * (1 - leg); rim = np.exp(-((d - .0052) / .0036)**2) * nohead * (1 - leg)
    c = mix(c, rgb(226, 214, 104), rim * .55); dark = mix(np.tile(rgb(46, 54, 30), (L, 1)), rgb(74, 78, 38), ss(-.004, -.026, d) * ss(.35, .65, n2)); c = mix(c, dark, bd * .95)
    # leg bars
    r = np.where(P[:, 1] < -.02, np.linalg.norm(A - S.F_SH, axis=1), np.linalg.norm(A - S.H_HIP, axis=1)) + .016 * (n1 - .5); k = (r - .012) / .047; b = np.abs(k - np.round(k)) * .047
    lb = ss(.0085, .0055, b) * leg * ss(-.25, .25, N[:, 2]) * ss(.035, .055, P[:, 2]) * (r > .05); c = mix(c, rgb(56, 66, 34), lb * .85)
    # head: stripe behind the eye, crown marks, pale labials
    q = A - S.EYE_C; st = np.abs(q[:, 2] + .012 + .18 * (P[:, 1] + .34) + .012 * (n1 - .5)) - .013; hs = ss(.003, -.003, st) * ss(-.285, -.27, P[:, 1]) * ss(-.135, -.165, P[:, 1]) * (A[:, 0] > .06) * (1 - leg)
    c = mix(c, rgb(46, 54, 30), hs * .88)
    cr = np.abs(A[:, 0] - .030 - .22 * np.maximum(P[:, 1] + .40, 0)) - .0070; cs = ss(.003, -.003, cr + .010 * (n2 - .5)) * m['head'] * ss(.45, .7, N[:, 2]) * ss(-.435, -.40, P[:, 1]) * ss(-.17, -.20, P[:, 1]); c = mix(c, rgb(58, 72, 36), cs * .8)
    dd, i = TR['spot'].query(P); r = G['spotr'][i] * (1 + .35 * (n2 - .5)); sp = ss(r + .0014, r - .0014, dd) * (1 - bd) * (1 - bel) * (1 - np.clip(hs + cs + lb, 0, 1))
    c = mix(c, np.where((i % 3 == 0)[:, None], rgb(206, 214, 96), rgb(58, 72, 36)), sp * .82)
    lab = m['head'] * (P[:, 1] < S.MOUTH_CORNER_Y + .012); c = mix(c, rgb(196, 200, 104), lab * np.exp(-((m['mz'] - .016) / .008)**2) * .55)
    th = np.arctan2(P[:, 0], -(P[:, 1] + .30)); k = th / .23; c = mix(c, rgb(84, 98, 44), lab * ss(.0145, .010, np.abs(k - np.round(k)) * .23 * .18) * np.exp(-((m['mz'] - .015) / .009)**2) * .22)
    # blush on the cheeks and round the toes
    ck = np.linalg.norm((A - V(.190, -.262, .222)) / V(.05, .055, .034), axis=1); c = mix(c, rgb(238, 128, 96), np.exp(-ck**2 * 1.1) * .50 * (1 - leg))
    f0 = np.where((P[:, 1] < -.02)[:, None], S.F_FOOT, S.H_FOOT); T = [(e, S.PAD_R) for _, e, _ in S.F_TOES] + [(e, S.PAD_R * 1.12) for _, e, _ in S.H_TOES]; pd = np.min([np.linalg.norm((A - e)[:, :2], axis=1) / r for e, r in T], 0)
    pad = leg * ss(1.35, .80, pd) * (P[:, 2] < .05); c = mix(c, rgb(238, 172, 92), pad * .82); sole = leg * ss(-.25, -.65, N[:, 2]) * ss(.05, .03, P[:, 2]); c = mix(c, rgb(240, 160, 118), sole * .85)
    lam = np.sin((P[:, 1] * .9 - A[:, 0] * .3) / .0034 * 3.1416); c *= (1 - .16 * sole * pad * (lam < -.2))[:, None]
    # tail tip
    c = mix(c, rgb(238, 214, 132), ss(.640, .725, P[:, 1] + .02 * (n2 - .5)) * .85)
    # tubercles lighter, pebble cells darker between, folds
    dd, i = TR['tub'].query(P); r = G['tubr'][i]; t = ss(1.05, .35, dd / r); tc = np.where((bd > .5)[:, None], rgb(128, 132, 58), rgb(186, 200, 88)); c = mix(c, tc, t * .62); c *= (1 - .30 * np.exp(-((dd / r - 1.15) / .22)**2))[:, None]
    dd, i2 = TR['peb'].query(P, k=2); e = np.clip((dd[:, 1] - dd[:, 0]) / .0016, 0, 1); c *= (.89 + .11 * e)[:, None]; hsh = _L[i2[:, 0] % 64, (i2[:, 0] // 64) % 64, 7]; c *= (.91 + .18 * hsh)[:, None]
    ph = P[:, 1] / .0345; g = np.abs((P[:, 1] + .006 * (noise(P, 14, 8) - .5)) / .0345 - np.round((P[:, 1] + .006 * (noise(P, 14, 8) - .5)) / .0345)) * .0345; c *= (1 - .24 * np.exp(-(g / .0042)**2) * m['tail'] * ss(.64, .54, P[:, 1]))[:, None]
    # nostril / ear
    for cc, n, rx in ((G['nos'], G['nosn'], .0088), (G['ear'], G['earn'], .0125)):
        q = A - cc; q = q - (q @ n)[:, None] * n; e = np.linalg.norm(q * V(1, 1, .62), axis=1) / rx; nr = np.linalg.norm(A - cc, axis=1) < .05; c = mix(c, rgb(38, 26, 20), ss(1.25, .55, e) * .95 * nr)
    # duckweed
    dd, i = TR['weed'].query(P); lf = leaf(P, i); lm = ss(1.03, .93, lf); vein = np.exp(-(lf / .5)**2) * .3; c = mix(c, c * .55, ss(1.45, 1.0, lf) * (1 - lm)); lc = mix(np.tile(rgb(128, 184, 52), (L, 1)), rgb(184, 220, 96), np.clip(ss(.9, .1, lf), 0, 1) * .7); c = mix(c, lc, lm * .96)
    # damp mud toward the ground
    mud = leg * ss(.060, .012, P[:, 2] + .02 * (n2 - .5)) * (1 - pad) * (1 - sole); c = mix(c, c * V(.62, .52, .42), mud * .5)
    ro = .56 + .10 * (n2 - .5) + .06 * bel - .13 * ss(.45, .70, n1) * ss(.1, .6, up) - .10 * t - .22 * lm; ro = ro - .10 * mud
    # ---- lids
    ld = np.char.startswith(part, 'lid')
    if ld.any():
        ph = lidphi(P[ld]); upl = np.char.startswith(part[ld], 'lidU'); e = np.where(upl, ph - 33, -46 - ph); cl = np.where(upl[:, None], rgb(92, 116, 50), rgb(176, 182, 90)); cl = cl * (.86 + .28 * n2[ld])[:, None]
        w = np.sin(np.radians(ph) * 30 + 1.5 * noise(P[ld], 22)) * .045; cl = cl * (1 + w * ss(5, 12, e))[:, None]; cl = mix(cl, rgb(72, 88, 44), ss(6, 22, e) * upl * .55); cl = mix(cl, rgb(236, 226, 140), ss(6.5, 4.5, e)); cl = mix(cl, rgb(70, 44, 30), ss(-.6, -2.2, e) * .8); c[ld] = cl; ro[ld] = .44
    # ---- eye rim (inside the socket)
    hd = part == 'head'; q = A - S.EYE_C; rr = np.linalg.norm(q, axis=1); ax = q @ S.EYE_AX; rm = hd * ss(.0912, .0880, rr) * (ax > .01); c = mix(c, rgb(66, 48, 32), rm * .8); rl = hd * np.exp(-((rr - .0925) / .0022)**2) * (ax > .012); c = mix(c, rgb(190, 192, 98), rl * .5)
    # ---- mouth
    lp = part == 'lip'; g = np.abs(m['mz']); lc = np.where((m['mz'] > 0)[:, None], rgb(150, 146, 74), rgb(232, 196, 140)); lc = mix(lc, rgb(150, 62, 56), ss(.0085, .0030, g)); lc = mix(lc, rgb(58, 18, 20), ss(.0032, .0010, g)); c = np.where(lp[:, None], lc, c); ro = np.where(lp, .36, ro)
    mo = part == 'mouth'; dep = np.hypot(P[:, 0], P[:, 1] + .30); dp = ss(.20, .06, dep); mc = mix(np.tile(rgb(206, 104, 104), (L, 1)), rgb(74, 16, 28), dp); mc *= (.93 + .14 * n2)[:, None]; c = np.where(mo[:, None], mc, c); ro = np.where(mo, .32, ro)
    tg = part == 'tongue'; tc = mix(np.tile(rgb(236, 118, 122), (L, 1)), rgb(168, 60, 78), ss(-.36, -.27, P[:, 1])); tc = mix(tc, rgb(178, 66, 84), np.exp(-(P[:, 0] / .006)**2) * .6); tc = mix(tc, rgb(250, 168, 160), (noise(P, 330) > .62) * .35 * (N[:, 2] > 0)); c = np.where(tg[:, None], tc, c); ro = np.where(tg, .28, ro)
    for sd, nm in ((1, 'eye.L'), (-1, 'eye.R')):
        e = part == nm
        if e.any(): c[e], ro[e] = eye_paint(P[e], sd)
    return c, np.clip(ro, .05, .95)

def ao(P, N, part):
    o = np.zeros(len(P)); w = 1.0; tot = 0
    for h in (.010, .024, .050, .095, .150): Q = P + N * h; dd = S.shape(Q); gz = np.maximum(Q[:, 2] + .002, 0); dd = np.minimum(dd, gz + .02); o += w * np.clip(h - dd, 0, h) / h; tot += w; w *= .80
    a = 1 - .92 * o / tot * 1.25
    ey = np.char.startswith(part, 'eye'); a[ey] = 1; ld = np.char.startswith(part, 'lid')
    if ld.any(): ph = np.abs(lidphi(P[ld])); a[ld] = 1 - .5 * ss(70, 100, ph)
    mo = np.isin(part, ('mouth',)); a[mo] = .25 + .55 * ss(.06, .20, np.hypot(P[mo, 0], P[mo, 1] + .3)); tg = part == 'tongue'; a[tg] = .55 + .4 * ss(-.30, -.42, P[tg, 1])
    lp = part == 'lip'; a[lp] = np.minimum(a[lp] + .25, 1); return np.clip(a, .12, 1)

NAMES = None
def work(a):
    P, N, T, Bt, pi, do_ao = a; part = NAMES[pi]
    if do_ao: return ao(P, N, part)
    c, ro = paint(P, N, part); e = 3.5e-4; h0 = height(P, N, part); hx = height(P + T * e, N, part); hy = height(P + Bt * e, N, part)
    return c, ro, np.c_[(h0 - hx) / e, (h0 - hy) / e, np.ones(len(P))], h0
def raster(res, u, d):
    """texel -> triangle + barycentrics, one texel of overscan"""
    tri = u['tl']; uv = u['uv'] * res - .5; ID = np.full((res, res), -1, int); BC = np.zeros((res, res, 3), np.float32); BEST = np.full((res, res), -9., np.float32)
    for k, t in enumerate(tri):
        a, b, c = uv[t]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2, res)
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D; w = np.stack([1 - w1 - w2, w1, w2], -1)
        hs = np.array([abs(D) / max(np.linalg.norm(p - q), 1e-6) for p, q in ((b, c), (c, a), (a, b))]); s = (w * hs).min(-1); g = (s > -1.0) & (s > BEST[y0:y1, x0:x1]) & (BEST[y0:y1, x0:x1] < 0)
        ID[y0:y1, x0:x1][g] = k; BC[y0:y1, x0:x1][g] = w[g]; BEST[y0:y1, x0:x1][g] = s[g]
    return ID, BC
def texels(res, u, d):
    ID, BC = raster(res, u, d); yx = np.where(ID >= 0); k = ID[yx]; w = BC[yx][..., None]; t = u['tl'][k]; vi = u['vi'][t]
    P = (d['P'][vi] * w).sum(1); N = (u['N'][t] * w).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); T = (u['T'][t] * w).sum(1); T -= N * (T * N).sum(1, keepdims=True); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); Bt = np.cross(N, T) * u['B'][t[:, 0]][:, None]
    return yx, P, N, T, Bt, u['tp'][k]
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, 12.92 * x, 1.055 * x**(1 / 2.4) - .055)
if __name__ == '__main__':
    M, G0 = setup(); d = np.load(W + 'mesh.npz'); u = np.load(W + 'uv.npz'); fp = d['fpart'].astype(str); NAMES = fp
    yx, P, N, T, Bt, pi = texels(RES, u, d); half = RES // 2; yx2, P2, N2, T2, B2, pi2 = texels(half, u, d); print('texels', len(P), '%.2f' % (len(P) / RES**2), len(P2))
    n = 60000; jobs = [(P[i:i + n], N[i:i + n], T[i:i + n], Bt[i:i + n], pi[i:i + n], False) for i in range(0, len(P), n)] + [(P2[i:i + n], N2[i:i + n], None, None, pi2[i:i + n], True) for i in range(0, len(P2), n)]
    with Pool(7, init, (G0, fp)) as pool: R = pool.map(work, jobs, chunksize=1)
    A = np.concatenate([r for r in R if not isinstance(r, tuple)]); R = [r for r in R if isinstance(r, tuple)]; C, RO, NM, H = (np.concatenate([r[i] for r in R]) for i in range(4))
    def fill(res, yx, val):
        im = np.zeros((res, res, val.shape[1]), np.float32); m = np.zeros((res, res), bool); im[yx] = val; m[yx] = True; idx = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True); return im[tuple(idx)][::-1]
    aim = fill(half, yx2, A[:, None])[..., 0]; aim = ndi.gaussian_filter(aim, half / 1024 * 1.2); aoF = ndi.zoom(aim, 2, order=1)
    col = fill(RES, yx, C); warm = np.array([1.0, .86, .72]); col = col * (1 - (1 - aoF[..., None]) * .62 * (1.35 - .5 * warm))
    Image.fromarray((srgb(col) * 255 + .5).astype(np.uint8)).save(W + 'gecko_basecolor.png')
    NM /= np.linalg.norm(NM, axis=1, keepdims=True); nm = fill(RES, yx, NM); nm /= np.linalg.norm(nm, axis=2, keepdims=True); Image.fromarray(((nm * .5 + .5) * 255 + .5).astype(np.uint8)).save(W + 'gecko_normal.png')
    r = fill(RES, yx, RO[:, None])[..., 0]; r = ndi.zoom(r, .5, order=1) if RES > 1024 else r; aa = aim if RES > 1024 else aoF
    Image.fromarray((np.stack([aa, r, np.zeros_like(r)], -1) * 255 + .5).astype(np.uint8)).save(W + 'gecko_orm.png')
    print('normal tilt p99 %.1f deg' % np.degrees(np.arccos(np.percentile(NM[:, 2], 1))))
