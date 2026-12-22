"""Heads for the people part: a sculpted face (smooth blended solids traced along rays), hair in period styles, painted eyes, brows and lips. Pure numpy.
Head frame: +X face front, +Y left, +Z up, origin between the ears at eye level, metres for an adult head 22.6 cm high."""
import math
import numpy as np
def ss(a, b, x): y = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def ell(P, c, r): q = (P - np.array(c)) / np.array(r); k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / np.array(r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def cap(P, a, b, ra, rb): a, b = np.array(a, float), np.array(b, float); d = b - a; h = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - h[..., None] * d, axis=-1) - (ra + (rb - ra) * h)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)

O = np.array([0.0, 0.0, -.018])       # rays start here
FACES = {     # w face width, jaw width, chin length, nose size, bridge height, cheek fullness, brow ridge, eye opening, eye kind, smile, brow thickness, lip fullness, lip colour, age 0..1, beard shadow, blush
    'man':     dict(w=1.0, jaw=1.03, chin=.002, nose=1.06, bridge=1.0, cheek=.95, ridge=1.0, open=.8, smile=.25, brow=1.0, lip=.95, red=.25, age=.25, beard=.35, blush=.15),
    'man2':    dict(w=1.05, jaw=1.12, chin=-.002, nose=1.14, bridge=.9, cheek=1.0, ridge=1.15, open=.62, smile=.1, brow=1.2, lip=1.05, red=.2, age=.4, beard=.6, blush=.2),
    'laugh_m': dict(w=1.02, jaw=1.04, chin=0, nose=1.1, bridge=.95, cheek=1.12, ridge=.9, open=0, smile=1.0, brow=1.0, lip=.9, red=.25, age=.4, beard=.3, blush=.35),
    'old_m':   dict(w=.97, jaw=.98, chin=.003, nose=1.16, bridge=1.05, cheek=.72, ridge=1.1, open=.5, smile=.45, brow=.9, lip=.75, red=.15, age=1.0, beard=.1, blush=.15),
    'monk':    dict(w=1.0, jaw=1.0, chin=0, nose=1.05, bridge=1.0, cheek=.95, ridge=.9, open=.42, smile=.2, brow=.8, lip=1.0, red=.2, age=.45, beard=.25, blush=.1),
    'woman':   dict(w=.965, jaw=.88, chin=-.003, nose=.88, bridge=.85, cheek=1.03, ridge=.45, open=.85, smile=.35, brow=.55, lip=1.0, red=.75, age=0, beard=0, blush=.4),
    'woman2':  dict(w=.985, jaw=.92, chin=-.005, nose=.92, bridge=.8, cheek=1.1, ridge=.4, open=.6, smile=.6, brow=.6, lip=.95, red=.55, age=.1, beard=0, blush=.45),
    'laugh_w': dict(w=.98, jaw=.9, chin=-.004, nose=.9, bridge=.82, cheek=1.16, ridge=.4, open=0, smile=1.0, brow=.55, lip=.95, red=.7, age=.05, beard=0, blush=.55),
    'old_w':   dict(w=.97, jaw=.95, chin=0, nose=.98, bridge=.9, cheek=.8, ridge=.6, open=.45, smile=.6, brow=.4, lip=.7, red=.25, age=1.0, beard=0, blush=.2),
    'down_w':  dict(w=.965, jaw=.88, chin=-.003, nose=.88, bridge=.85, cheek=1.0, ridge=.45, open=.3, smile=.3, brow=.55, lip=1.0, red=.75, age=0, beard=0, blush=.4),
    'child':   dict(w=1.02, jaw=.86, chin=-.012, nose=.72, bridge=.6, cheek=1.28, ridge=.1, open=1.0, smile=.6, brow=.5, lip=.9, red=.45, age=0, beard=0, blush=.6),
    'child2':  dict(w=1.03, jaw=.88, chin=-.011, nose=.74, bridge=.6, cheek=1.3, ridge=.1, open=0, smile=1.0, brow=.5, lip=.9, red=.45, age=0, beard=0, blush=.65)}
NAMES = list(FACES)

EY, EZ = .0312, -.001                 # eye centre
def skull(P, f):
    """Signed distance of the bald head."""
    Q = P.copy(); Q[..., 1] = np.abs(Q[..., 1]); y = Q[..., 1]; w, jw, a = f['w'], f['jaw'], f['age']
    d = ell(Q, (-.005, 0, .032), (.097, .0755, .086)); d = smin(d, ell(Q, (-.045, 0, .012), (.056, .064, .062)), .03)
    d = smin(d, ell(Q, (.022, 0, -.034), (.064, .0605 * w, .072)), .025)
    ch = f['chin']; gon, chin = (.008, .043 * jw, -.066), (.0705, .000, -.0965 - ch); d = smin(d, cap(Q, gon, chin, .0165, .0120), .026); d = smin(d, ell(Q, (.043, 0, -.076 - ch * .5), (.0415, .0400 * jw, .030)), .018); d = smin(d, ell(Q, (.0700, 0, -.0945 - ch), (.0170, .0265 * (.5 + .5 * jw), .0145)), .012)
    c = f['cheek']; d = smin(d, ell(Q, (.056, .0415 * w, -.022 + .003 * f['smile']), (.024 * c, .0235 * c, .019 * c)), .020); d = smin(d, ell(Q, (.050, .037, -.058), (.026 * c, .021 * c, .026)), .022)
    d = smin(d, cap(Q, (.0845, .010, .0165), (.066, .047, .0165), .0085 * (.8 + .35 * f['ridge']), .009), .014)
    d = smax(d, -ell(Q, (.1075, .0305, .0005), (.0185, .0190, .0135)), .012)                                             # sockets
    d = smin(d, ell(Q, (.0725, EY, EZ), (.0165, .0175, .0145)), .005)                                                 # eyeball under the lids
    n, b = f['nose'], f['bridge']; d = smin(d, cap(Q, (.0845 + .003 * b, 0, .012), (.0955 + .0045 * n, 0, -.0325), .0066, .0088 * n), .014); d = smin(d, ell(Q, (.0965 + .0050 * n, 0, -.0362), (.0092 * n, .0102 * n, .0084 * n)), .008)
    d = smin(d, ell(Q, (.0935, .0118 * n, -.0400), (.0095 * n, .0068 * n, .0066 * n)), .005)                                 # wings of the nose
    s = f['smile']; Q2 = Q.copy(); Q2[..., 2] -= .0055 * s * (y / .024) ** 2; Q2[..., 0] += .006 * (y / .024) ** 2; l = f['lip']; hw = .0225 + .003 * s
    d = smin(d, ell(Q, (.064, 0, -.062), (.0275, .031, .025)), .018)
    d = smin(d, ell(Q2, (.0880, 0, -.0608), (.0078, hw, .0052 * l)), .004); d = smin(d, ell(Q2, (.0868, 0, -.0705), (.0078, hw * .84, .0062 * l)), .004); d = smax(d, -cap(Q2, (.0975, -.02, -.0655), (.0975, .02, -.0655), .0032, .0032), .003)
    d = smax(d, -cap(Q, (.099, .004, -.0465), (.0985, .0035, -.0555), .0030, .0030), .005)                             # groove under the nose
    fold = .0018 * (.35 + a + .8 * s); d = d + fold * np.exp(-(cap(Q, (.093, .0195, -.040), (.079, .0335 + .003 * s, -.066), 0, 0) / .0032) ** 2)
    if a > .5: d = d + .0022 * a * np.exp(-(cap(Q, (.083, .020, -.016), (.074, .042, -.018), 0, 0) / .0035) ** 2) + .003 * a * np.exp(-(((P[..., 0] - .055) / .03) ** 2 + ((y - .05) / .018) ** 2 + ((P[..., 2] + .045) / .02) ** 2))
    return d
def trace(fn, D, r0=.26, n=34, org=O):
    """Outermost surface point along each direction."""
    r = np.full(len(D), r0)
    for _ in range(n): r = np.maximum(r - .85 * fn(org + D * r[:, None]), 1e-3)
    return r
def warp(n, lo, hi, a, b, dense):
    """n values from lo to hi, packed 'dense' times closer between a and b."""
    t = np.linspace(lo, hi, 2000); w = 1 + (dense - 1) * ss(a - (hi - lo) * .06, a, t) * ss(b + (hi - lo) * .06, b, t); c = np.cumsum(w); c = (c - c[0]) / (c[-1] - c[0]); return np.interp(np.linspace(0, 1, n), c, t)
def dirs(nu, nv, dense=5.0):
    """Rays from ear to ear (u) and round the profile (v, closed). Returns D (nv*nu,3), quads."""
    u = np.radians(np.r_[-89.5, warp(nu - 2, -80, 80, -38, 38, dense * .7), 89.5]); v = np.radians(warp(nv + 1, -200, 160, -52, 26, dense)[:-1]); U, Vv = np.meshgrid(u, v)
    D = np.stack([np.cos(U) * np.cos(Vv), np.sin(U), np.cos(U) * np.sin(Vv)], -1).reshape(-1, 3); i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 0)
    return D, np.stack([i[:, :-1], i[:, 1:], j[:, 1:], j[:, :-1]], -1).reshape(-1, 4)
def lids(y, f):
    """Upper and lower edge of the eye opening at height offsets from the eye centre."""
    e = (np.abs(y) - EY) / .0148; k = np.clip(1 - np.abs(e) ** 2.1, 0, None); tilt = .0011 * e; o = f['open']
    if o == 0: up = .0022 * k + tilt - .0012; return e, up, up - .0004
    return e, tilt + k ** .8 * .0052 * o, tilt * .8 - k * (.0014 + .0021 * o)
def head_mesh(name, nu, nv):
    f = FACES[name]; D, F = dirs(nu, nv); r = trace(lambda P: skull(P, f), D); V = O + D * r[:, None]
    e, up, lo = lids(V[:, 1], f); z = V[:, 2] - EZ; front = V[:, 0] > .045
    if f['open'] > 0 and nu > 40: m = ss(0, .0009, up - z) * ss(0, .0009, z - lo) * (np.abs(e) < 1) * front; V[:, 0] -= .0016 * m; lid = np.exp(-((z - up - .0011) / .0011) ** 2) * (np.abs(e) < 1.05) * front; V[:, 0] += .0008 * lid
    return V, F
def ear(side, n=22, m=7):
    """Rim tube and a hollow bowl."""
    t = np.linspace(-.25, 1.0, n); a = np.radians(205 - 290 * t); cx = .0125 * np.cos(a) * (1 - .25 * ss(.6, 1, t)); cz = .0255 * np.sin(a) + .003 - .006 * ss(.75, 1, t) * 0; R = np.c_[cx - .006 + .10 * cz, np.zeros(n), cz - .012]; r = .0030 + .0012 * np.sin(np.pi * np.clip(t, 0, 1)) + .0022 * ss(.8, .95, t)
    ph = np.linspace(0, 2 * np.pi, m, endpoint=False); c = np.array([-.006, 0, -.012]); out = R - c; out /= np.linalg.norm(out, axis=1)[:, None]; V = (R[:, None] + r[:, None, None] * (np.cos(ph)[None, :, None] * out[:, None] + np.sin(ph)[None, :, None] * np.array([0, 1, 0]))).reshape(-1, 3)
    i = np.arange((n - 1) * m).reshape(n - 1, m); F = np.stack([i, np.roll(i, -1, 1), np.roll(i, -1, 1) + m, i + m], -1).reshape(-1, 4)
    q = np.linspace(0, 2 * np.pi, 16, endpoint=False); B = [np.c_[c[0] + k * .0115 * np.cos(q) + .1 * k * .024 * np.sin(q), np.full(16, dy), c[2] + k * .024 * np.sin(q)] for k, dy in ((1.0, .001), (.6, -.003), (.25, -.005))]; k0 = len(V); V = np.vstack([V] + B); i = np.arange(32).reshape(2, 16) + k0; F = np.vstack([F, np.stack([i, np.roll(i, -1, 1), np.roll(i, -1, 1) + 16, i + 16], -1).reshape(-1, 4)])
    tilt = math.radians(24); x, y = V[:, 0].copy(), V[:, 1].copy(); V[:, 0] = x * math.cos(tilt) - y * math.sin(tilt) * 0 ; V[:, 1] = y + (-(x - .006)) * math.sin(tilt); V = V + np.array([.002, .0715, 0]); V[:, 1] *= side; return V, F if side > 0 else F[:, ::-1]

# ---------------------------------------------------------------- painted face, mixed over the skin colour by its alpha
TY, TZ0, TZ1 = .085, -.125, .125      # what the picture covers: y -TY..TY, z TZ0..TZ1
def paint(name, res=384):
    """RGBA (res, res) in linear colour; row 0 at the bottom."""
    f = FACES[name]; y = (np.arange(res) + .5) / res * 2 * TY - TY; z = (np.arange(res) + .5) / res * (TZ1 - TZ0) + TZ0; Y, Z = np.meshgrid(y, z); A = np.abs(Y); rg = np.random.default_rng(abs(hash(name)) % 1 + len(name)); px = 2 * TY / res
    col = np.zeros((res, res, 3)); al = np.zeros((res, res))
    def lay(c, a):
        nonlocal col, al; a = np.clip(a, 0, 1); o = a + al * (1 - a); col = np.where(o[..., None] > 1e-6, (np.array(c) * a[..., None] + col * (al * (1 - a))[..., None]) / np.maximum(o, 1e-6)[..., None], col); al = o
    n = sum(np.interp(Y * 900 / 2 ** k, np.arange(-90, 91), rg.normal(0, 1, 181)) * np.interp(Z * 900 / 2 ** k, np.arange(-120, 121), rg.normal(0, 1, 241)) for k in range(3)) / 3
    lay((.42, .20, .12), .10 + .08 * n)                                                              # blotches
    lay((.62, .20, .13), .34 * f['blush'] * np.exp(-(((A - .042) / .019) ** 2 + ((Z + .026) / .017) ** 2)) + .22 * f['blush'] * np.exp(-((A / .010) ** 2 + ((Z + .036) / .010) ** 2)))
    lay((.17, .12, .10), .42 * f['beard'] * ss(-.050, -.066, Z - .25 * A) * ss(.062, .045, A) * (1 - .8 * np.exp(-((A / .024) ** 2 + ((Z + .066) / .008) ** 2))) + .32 * f['beard'] * np.exp(-((A / .022) ** 2 + ((Z + .052) / .005) ** 2)))
    lay((.20, .09, .06), .26 * np.exp(-(((A - .030) / .016) ** 2 + ((Z - .009) / .005) ** 2)) + .20 * np.exp(-(((A - .029) / .014) ** 2 + ((Z + .0105) / .004) ** 2)) * (.5 + f['age']))      # shade above and under the eye
    if f['age'] > .3:
        g = f['age']
        for zz, am in ((.044, .30), (.053, .34), (.062, .26)): lay((.20, .09, .05), g * am * np.exp(-((Z - zz - .002 * np.cos(A * 70)) / .0009) ** 2) * ss(.045, .02, A))
        for k in (-1, 0, 1): lay((.20, .09, .05), g * .35 * np.exp(-((Z - EZ - .001 - k * .35 * (A - .047)) / .0008) ** 2) * ss(.047, .050, A) * ss(.063, .055, A))
        lay((.20, .09, .05), g * .30 * np.exp(-((np.hypot(A - .012, Z + .046) - .0225) / .0011) ** 2) * ss(-.038, -.045, Z) * ss(.013, .02, A) * ss(-.078, -.070, Z)); lay((.20, .09, .05), g * .3 * np.exp(-((A - .006 - .1 * (Z - .012)) / .0009) ** 2) * np.exp(-((Z - .012) / .007) ** 2))
    # brows, made of short strokes
    t = (A - .0135) / .0385; bz = .0175 + .0065 * np.sin(np.clip(t, 0, 1) * 2.2) + .002 * f['smile'] - .001 * f['ridge']; th = .0031 * f['brow'] * (.55 + .8 * np.clip(t, 0, 1) - 1.15 * np.clip(t, 0, 1) ** 2.4); stroke = .72 + .28 * np.sin((Y * 1.0 + np.sign(Y) * (Z - bz) * -1.1) * 5200 + 9 * n); grey = ss(.75, 1, f['age'])
    lay(np.array((.018, .012, .010)) * (1 - grey) + np.array((.42, .40, .37)) * grey, .92 * ss(-.05, .06, t) * ss(1.05, .85, t) * ss(1.25, .55, np.abs(Z - bz) / np.maximum(th, 1e-4)) * stroke)
    # eyes
    e, up, lo = lids(Y, f); z = Z - EZ; inn = np.abs(e) < 1; s = px * .8
    if f['open'] > 0:
        ins = ss(-s, s, up - z) * ss(-s, s, z - lo) * inn; lay((.50, .44, .39), ins); gz = -.0006 - .0012 * (f['open'] < .5); ir = np.hypot(A - EY - .0004, z - gz); lay((.030, .014, .008), ins * ss(.0062, .0056, ir)); lay((.004, .003, .003), ins * ss(.0028, .0022, ir)); lay((.08, .03, .02), ins * .5 * ss(.35, .0, 1 - np.abs(e)))
        lay((.05, .03, .02), ins * .55 * ss(.0022, 0, up - z)); lay((.75, .72, .68), ins * .8 * ss(.0011, .0006, np.hypot(A - EY - .0004 - np.sign(Y) * .0018, z - gz - .0020)))
        lay((.012, .007, .006), .95 * ss(1.09, 1.0, np.abs(e)) * ss(.0013 + s, .0007, np.abs(z - up - .0005 - .0004 * e)) * (.75 + .25 * ss(-1, .4, e))); lay((.10, .045, .03), .55 * ss(1.0, .9, np.abs(e)) * ss(.0009 + s, .0002, np.abs(z - lo + .0002)))
        if name != 'monk': lay((.16, .075, .05), .40 * ss(1.0, .8, np.abs(e)) * ss(.0010 + s, .0002, np.abs(z - up - .0034 - .0006 * e)))
    else: lay((.012, .007, .006), .95 * ss(1.08, .96, np.abs(e)) * ss(.0015 + s, .0007, np.abs(z - up))); lay((.16, .075, .05), .35 * ss(1.0, .8, np.abs(e)) * ss(.0012, .0003, np.abs(z - up + .0050)))
    # mouth
    sm = f['smile']; zz = Z - .0055 * sm * (A / .024) ** 2 + .0655; hw = .0235 + .003 * sm; k = np.clip(1 - (A / hw) ** 2, 0, 1); l = f['lip']; cup = .0012 * np.exp(-((A - .006) / .004) ** 2) - .0010 * np.exp(-(A / .003) ** 2)
    lip = ss(.0008, -.0008, zz - (.0078 * l * k ** .8 + cup * k)) * ss(-.0008, .0008, zz + .0088 * l * np.clip(1 - (A / (hw * .92)) ** 2, 0, 1) ** .75) * ss(1.0, .93, A / hw); r = f['red']; lay(np.array((.34, .13, .095)) * (1 - r) + np.array((.40, .045, .035)) * r, lip * (.55 + .35 * r))
    lay((.055, .018, .014), .85 * ss(1.06, .94, A / hw) * ss(.0011 + s, .0003, np.abs(zz)))
    if sm >= 1: op = ss(-s, s, .0004 - zz) * ss(-s, s, zz + .0058 * np.clip(1 - (A / (hw * .8)) ** 2, 0, 1)) * (A < hw * .8); lay((.045, .012, .010), op); lay((.62, .56, .48), op * ss(-.0026, -.0014, zz) * ss(1, .75, A / (hw * .8)) * .5)
    lay((.03, .012, .008), .8 * np.exp(-(((A - .0068 * f['nose']) / .0030) ** 2 + ((Z + .0458) / .0016) ** 2)))
    al *= ss(TY, TY - .012, A) * ss(TZ0, TZ0 + .012, Z) * ss(TZ1, TZ1 - .02, Z); return np.dstack([col, al])

# ---------------------------------------------------------------- hair
def strands(V, tie, freq=60.0):
    """Texture direction of combed hair: u runs across the strands, v from the hairline to the tie point."""
    t = np.array(tie, float) - O; t /= np.linalg.norm(t); a = np.cross(t, [0, 1.0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a); q = V - O; ln = np.linalg.norm(q, axis=1); q = q / ln[:, None]; ang = np.arctan2(q @ b, q @ a); el = np.arccos(np.clip(q @ t, -1, 1)); return np.c_[ang / (2 * np.pi) * freq * .1, el * .12, np.zeros(len(V))]
def comb(V, uv, amp=.0009, seed=0):
    """Clumps of strands as real relief."""
    rg = np.random.default_rng(seed); u = uv[:, 0] / uv[:, 0].max(initial=1e-6) if 0 else uv[:, 0]; a = sum(np.sin(u * f * 2 * np.pi + rg.uniform(0, 6)) / k for k, f in ((1, 5.0), (1.4, 9.0), (2, 17.0))); q = V - O; return V + q / np.linalg.norm(q, axis=1)[:, None] * (amp * a)[:, None]
def star(fn, c, nu, nv, dense=1.0, r0=.16):
    D, F = dirs(nu, nv, dense); r = trace(fn, D, r0, 30, np.array(c)); return np.array(c) + D * r[:, None], F
def blob_uv(V, c, ax, k=.12):
    ax = np.array(ax, float) / np.linalg.norm(ax); a = np.cross(ax, [.1, .9, .3]); a /= np.linalg.norm(a); b = np.cross(ax, a); q = V - np.array(c); return np.c_[np.arctan2(q @ b, q @ a) / 6.283 * 3, (q @ ax) * 1.0, np.zeros(len(V))]
def hair(style, f, lod):
    """List of (V, F, uv, material) pieces. Materials: 'hair', 'grey', 'comb', 'red', 'tie', 'cloth'."""
    nu, nv = {0: (76, 90), 1: (44, 52), 2: (18, 22), 3: (10, 12)}[lod]; sk = lambda P: skull(P, f); out = []; hz = .066 + .004 * f['age']
    XB = ([-.09, -.062, -.034, -.022, -.008, .012, .036, .054, .064, .071, .080], [-.05, -.030, -.004, .016, .029, .043, .050, .056, .066, .085, .22])
    def region(P, hl=0.0):               # metres behind the hairline: high at the forehead, down in front of the ears, low at the nape
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]; m = (np.interp(z - hl - .5 * f['age'] * .010, *XB) - x) * .8; m = smin(m, z + .076 - .22 * (x + .06), .010); return smin(m, np.sqrt((x - .004) ** 2 + (y - .074) ** 2 * .5 + (z + .016) ** 2) - .025, .008)
    def cut(P, d, hl=0.0): m = region(P, hl); return smax(d, sk(P) + .0022 - .75 * np.clip(m, -.004, 1), .0035)
    def shell(t, hl=0.0, extra=None, tie=(-.08, 0, .09), sag=0.0, amp=.0010, mat='hair'):
        def fn(P): d = sk(P) - t * (1 + 0 * P[..., 0]); d = extra(P, d) if extra else d; return cut(P, d, hl)
        V, F = star(fn, O, nu, nv, 1.6); uv = strands(V, tie); V = comb(V, uv, amp if lod < 2 else 0, 3); out.append((V, F, uv, mat))
    def lobe(c, r, ax, mat='hair', p=2.4, squash=None, n=None):
        a, b = n or ((26, 34) if lod == 0 else (16, 20) if lod == 1 else (8, 9)); D, F = dirs(a, b, 1.0); q = np.abs(D / np.array(r)); V = np.array(c) + D * ((q ** p).sum(1) ** (-1 / p))[:, None]
        if squash: V = squash(V)
        uv = blob_uv(V, c, ax); out.append((V, F, uv, mat)); return V
    def tube(P, r, mat='hair', m=None):
        P = np.array(P, float); n = len(P); m = m or (12 if lod == 0 else 8 if lod == 1 else 5); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(T, [0, 1.0, 0]); S /= np.maximum(np.linalg.norm(S, axis=1), 1e-6)[:, None]; B = np.cross(T, S); ph = np.linspace(0, 2 * np.pi, m, endpoint=False); r = np.asarray(r, float); r = np.c_[r, r] if r.ndim == 1 else r
        V = (P[:, None] + np.cos(ph)[None, :, None] * S[:, None] * r[:, None, :1] + np.sin(ph)[None, :, None] * B[:, None] * r[:, None, 1:]).reshape(-1, 3); i = np.arange((n - 1) * m).reshape(n - 1, m); F = np.stack([i, i + m, np.roll(i, -1, 1) + m, np.roll(i, -1, 1)], -1).reshape(-1, 4); uv = np.c_[np.tile(ph / 6.283 * 1.2, n), np.repeat(np.linspace(0, .12, n), m), np.zeros(n * m)]; out.append((V, F, uv, mat))
    def curve(K, n): K = np.array(K, float); t = np.linspace(0, len(K) - 1, n); from_ = np.c_[[np.interp(t, np.arange(len(K)), K[:, j]) for j in range(3)]].T; k = np.array([.25, .5, .25]); q = np.vstack([from_[:1], from_, from_[-1:]]); return q[:-2] * .25 + q[1:-1] * .5 + q[2:] * .25
    g = 'grey' if f['age'] > .9 else 'hair'
    if style == 'mage':                 # shaved crown, side and back hair, folded topknot
        def ex(P, d): y = np.abs(P[..., 1]); crown = smax(smax(.042 - P[..., 2], y - .047 - .1 * (P[..., 2] - .08), .01), -.052 - P[..., 0], .012); return smax(d, sk(P) + .002 - .7 * np.clip(crown, -.004, 1), .004)
        shell(.0075, .0, ex, (-.085, 0, .075), mat=g); K = curve([(-.088, 0, .062), (-.100, 0, .094), (-.075, 0, .124), (-.035, 0, .134), (.010, 0, .128)], 12); tube(K, np.c_[np.interp(np.linspace(0, 1, 12), [0, .25, .45, .8, 1], [.016, .009, .0085, .0095, .004]), np.interp(np.linspace(0, 1, 12), [0, .25, .45, .8, 1], [.018, .010, .0095, .014, .012])], g); tube(K[4:6], [.0112, .0112], 'tie')
    elif style == 'sohatsu':            # full hair combed back to a short tail
        shell(.0105, .002, None, (-.088, 0, .085), amp=.0013, mat=g); K = curve([(-.090, 0, .080), (-.112, 0, .098), (-.128, 0, .080), (-.130, 0, .040), (-.120, 0, .012)], 11); tube(K, np.interp(np.linspace(0, 1, 11), [0, .2, .5, 1], [.016, .009, .0135, .003]), g); tube(K[1:3], [.0115, .0112], 'tie')
    elif style == 'topbun':             # working man's knot on the crown
        shell(.0100, .004, None, (-.055, 0, .115), amp=.0014, mat=g); lobe((-.062, 0, .137), (.021, .019, .020), (1, 0, .3), g); tube([(-.052, 0, .112), (-.056, 0, .121)], [.0125, .0115], 'tie')
    elif style == 'shimada':            # dressed hair of a townswoman
        def ex(P, d): Q = P.copy(); Q[..., 1] = np.abs(Q[..., 1]); d = smin(d, ell(Q, (.030, 0, .098), (.052, .050, .034)), .020); d = smin(d, ell(Q, (-.016, .066, .038), (.056, .036, .048)), .018); return smin(d, ell(Q, (-.096, 0, -.004), (.040, .050, .050)), .022)
        shell(.010, .001, ex, (-.060, 0, .125), amp=.0011)
        def sad(V): V = V.copy(); u = (V[:, 0] + .052) / .062; V[:, 2] += .006 * u ** 2 - .010 * np.exp(-(u / .17) ** 2) + .007 * u; V[:, 1] *= 1 - .30 * np.exp(-(u / .18) ** 2) + .12 * u; return V
        lobe((-.052, 0, .134), (.064, .045, .027), (1, 0, 0), squash=sad); tube([(-.0485, 0, .124), (-.045, 0, .142), (-.0415, 0, .162)], [.004, .004, .004], 'tie') if 0 else None
        a = np.linspace(-1.2, 1.2, 9); tube(np.c_[.036 + 0 * a, .036 * np.sin(a), .116 + .0150 * np.cos(a)], np.c_[np.full(9, .0065), np.full(9, .0022)], 'comb'); tube([(-.058, -.066, .120), (-.054, 0, .126), (-.050, .064, .132)], [.0022, .0022, .0022], 'comb'); lobe((-.049, .068, .133), (.0080, .0080, .0080), (0, 1, 0), 'red', 2.0, n=(8, 10))
    elif style == 'bun':                # simple rolled hair
        def ex(P, d): Q = P.copy(); Q[..., 1] = np.abs(Q[..., 1]); d = smin(d, ell(Q, (.028, 0, .092), (.050, .048, .030)), .02); return smin(d, ell(Q, (-.010, .062, .030), (.046, .022, .036)), .018)
        shell(.0095, .001, ex, (-.100, 0, .070), amp=.0012, mat=g); lobe((-.100, 0, .086), (.038, .047, .038), (0, 1, 0), g); tube([(-.112, -.060, .100), (-.110, 0, .102), (-.108, .060, .104)], [.002, .002, .002], 'comb')
    elif style == 'bob':                # child's cut with a straight fringe
        def fn(P):
            y = np.abs(P[..., 1]); d = smin(sk(P) - .013, ell(P, (-.020, 0, .010), (.095, .088, .085)), .02); face = np.maximum.reduce([.026 - P[..., 2] * 1.0 - 99 * (P[..., 0] < .02), -P[..., 0] + .034]); d = smax(d, -np.maximum(-(P[..., 2] - .028), -(P[..., 0] - .034)) * -1.0 if 0 else np.minimum(.028 - P[..., 2], P[..., 0] - .036), .005); return smax(d, -.066 - P[..., 2], .006)
        V, F = star(fn, O, nu, nv, 1.6); uv = strands(V, (-.02, 0, .13)); V = comb(V, uv, .0014 if lod < 2 else 0, 5); out.append((V, F, uv, 'hair'))
    elif style == 'boy':                # short hair with a little tuft
        shell(.0085, -.004, None, (-.03, 0, .13), amp=.0016); K = curve([(-.030, 0, .118), (-.034, 0, .140), (-.046, 0, .158), (-.062, 0, .160)], 8); tube(K, [.012, .007, .007, .010, .011, .010, .007, .002]); tube(K[1:3], [.0092, .0092], 'red')
    elif style == 'scarf':              # cotton cloth folded over the hair
        def fn(P):
            y = np.abs(P[..., 1]); x, z = P[..., 0], P[..., 2]; Q = P.copy(); Q[..., 1] = y; d = smin(sk(P) - .013, ell(P, (-.066, 0, .062), (.058, .058, .054)), .03); d = smin(d, ell(Q, (-.015, .036, .080), (.075, .045, .046)), .02); w = ss(.02, .09, np.hypot(x - .07, z - .05)); d = d - w * (.0026 * np.sin(y * 210 + x * 80 + 60 * z) + .0016 * np.sin(y * 90 - 170 * x + 130 * z)); m = smin((-(x - .026) * .085 + (z + .040) * .062) / .105, z + .052 - .15 * x, .01); return smax(d, sk(P) + .0022 - 1.1 * np.clip(m, -.004, 1), .004)
        V, F = star(fn, O, nu, nv, 1.6); out.append((V, F, np.c_[V[:, 1], V[:, 0] + V[:, 2], 0 * V[:, 0]], 'cloth')); shell(.0085, .002, None, (-.09, 0, .07))
    if style in ('sohatsu', 'topbun') and f['age'] > .9: pass
    return out
NO_EARS = ('bob', 'scarf')
def beard(f, lod):
    """An old man's thin white chin beard."""
    n = (24, 30) if lod == 0 else (12, 14); D, F = dirs(*n, 1.0); sk = lambda P: smax(smin(skull(P, f) - .0045, cap(P, (.074, 0, -.106), (.070, 0, -.134), .013, .003), .010), skull(P, f) + .002 - .8 * np.clip(np.minimum(-.080 - P[..., 2] - .7 * np.clip(np.abs(P[..., 1]) - .010, 0, 1), P[..., 0] - .045), -.004, 1), .003); c = np.array([.066, 0, -.100]); r = trace(sk, D, .08, 30, c); V = c + D * r[:, None]; return V, F, blob_uv(V, c, (0, 0, 1)), 'grey'
