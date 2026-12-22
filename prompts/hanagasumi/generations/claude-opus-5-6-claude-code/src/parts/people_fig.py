"""Posable figures with clothes built round the pose. Pure numpy.
Figure frame: +X front, +Y left, +Z up, metres, origin on the ground between the feet. Fig(...) fixes the shape; Fig.pose(P) returns every vertex for one pose."""
import math, os, hashlib
import numpy as np
import people_head as HD
from people_head import ss
MATS = ['skin', 'hair', 'grey', 'plain', 'stripe', 'check', 'dots', 'asanoha', 'seigaiha', 'flower', 'kasuri', 'straw', 'wood', 'lacquer', 'paper', 'face']
MI = {m: i for i, m in enumerate(MATS)}
def hexl(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rot(e):
    """Degrees (yaw, pitch, roll): pitch bends forward, roll leans to the right. e (...,3) -> (...,3,3)."""
    a = np.radians(np.asarray(e, float)); cy, sy, cp, sp, cr, sr = np.cos(a[..., 0]), np.sin(a[..., 0]), np.cos(a[..., 1]), np.sin(a[..., 1]), np.cos(a[..., 2]), np.sin(a[..., 2])
    return np.stack([np.stack([cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], -1), np.stack([sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], -1), np.stack([-sp, cp * sr, cp * cr], -1)], -2)
_Q = {}
def quads(nr, nt, wrap=True):
    k = (nr, nt, wrap)
    if k not in _Q:
        i = np.arange(nr * nt).reshape(nr, nt); a, b = i[:-1], i[1:]; j = (lambda q: np.roll(q, -1, 1)) if wrap else (lambda q: q[:, 1:]); c = (lambda q: q) if wrap else (lambda q: q[:, :-1]); _Q[k] = np.stack([c(a), j(a), j(b), c(b)], -1).reshape(-1, 4)
    return _Q[k]
def path_matrix(L, sig, n, a=0.0, b=1.0, at=None):
    """Rounded path through control points with these segment lengths, as a constant matrix: ring centres = M @ points, directions = D @ points."""
    k = len(L) + 1; X = np.r_[0, np.cumsum(L)]; m = 400; x = np.linspace(-.6, 1.6, m) * X[-1]; B = np.zeros((m, k))
    for j in range(k): B[:, j] = np.interp(x, X, np.eye(k)[j])
    lo, hi = x < 0, x > X[-1]; B[lo, 0] = 1 - x[lo] / L[0]; B[lo, 1] = x[lo] / L[0]; B[hi, -1] = 1 + (x[hi] - X[-1]) / L[-1]; B[hi, -2] = -(x[hi] - X[-1]) / L[-1]
    d = x[1] - x[0]; w = np.exp(-(np.arange(-60, 61) * d / sig) ** 2 / 2); w /= w.sum(); G = np.stack([np.convolve(B[:, j], w, 'same') for j in range(k)], 1); s = (np.linspace(a, b, n) if at is None else np.asarray(at)) * X[-1]
    M = np.stack([np.interp(s, x, G[:, j]) for j in range(k)], 1); D = np.stack([np.interp(s, x, np.gradient(G[:, j], x)) for j in range(k)], 1); return M, D
def ik(a, t, l1, l2, pole):
    """Middle joint of a two-bone limb; returns (joint, reached end)."""
    v = t - a; d = np.linalg.norm(v); u = v / max(d, 1e-9); d = min(max(d, abs(l1 - l2) + .01), (l1 + l2) * .9985); x = (d * d + l1 * l1 - l2 * l2) / (2 * d); p = pole - (pole @ u) * u; p = p / max(np.linalg.norm(p), 1e-6); return a + u * x + p * math.sqrt(max(l1 * l1 - x * x, 0)), a + u * d
def ribs(x): return np.abs(np.sin(x / 2)) - .637      # round ridges, sharp valleys
def drape(T, S, rg, ns=(7, 11, 4), a=(.5, .3, .4), drift=.35):
    """Cloth folds running along S, periodic round T, -1..1."""
    env = .62 + .38 * np.sin(T * rg.integers(1, 3) + rg.uniform(0, 6) + 2 * S) * np.sin(T * 3 + rg.uniform(0, 6)); return env * sum(q * ribs(2 * n * T / 2 * 1.0 + rg.uniform(0, 6) + rg.normal(0, drift) * 6.283 * S + .7 * np.sin(3 * S * rg.uniform(.6, 1.4) + T * 2 + rg.uniform(0, 6))) for n, q in zip(ns, a)) * 1.6

HK = np.array([0, .1, .2, .3, .45, .6, .72, .82, .90, .95, 1.0]); HX = np.linspace(-.1, 1.1, 241)
def _tab(v): y = np.interp(HX, HK, v); w = np.exp(-(np.arange(-12, 13) / 4.5) ** 2 / 2); w /= w.sum(); return np.convolve(np.pad(y, 12, 'edge'), w, 'valid')
TRUNK = {'m': [_tab(q) for q in ([.100, .099, .095, .095, .101, .110, .116, .115, .104, .080, .043], [.072, .073, .072, .072, .077, .079, .072, .060, .047, .038, .030], [.080, .076, .068, .065, .068, .071, .070, .064, .056, .048, .038])],
         'f': [_tab(q) for q in ([.102, .099, .089, .085, .089, .097, .102, .100, .090, .070, .038], [.071, .071, .068, .069, .078, .081, .072, .058, .045, .036, .028], [.082, .076, .064, .060, .062, .066, .066, .060, .052, .044, .034])]}
TRUNK['c'] = [_tab(q) for q in ([.098, .099, .097, .096, .098, .103, .106, .102, .090, .070, .042], [.076, .080, .080, .078, .078, .077, .070, .058, .046, .038, .030], [.078, .074, .068, .066, .067, .068, .066, .060, .052, .045, .037])]
LT = .335                               # hip joints to the base of the neck, share of the body height

# ---------------------------------------------------------------- hands and feet
def hand(kind, side, k, lod):
    """Rest hand: wrist at the origin, fingers +X, back of the hand +Z. side +1 left, -1 right (thumb towards -Y on the left hand)."""
    curl = {'relax': (.32, .42, .50, .58), 'grip': (1.0, 1.05, 1.1, 1.15), 'flat': (.06, .05, .06, .10), 'hold': (.62, .66, .70, .75), 'point': (.05, .9, 1, 1), 'soft': (.18, .25, .33, .42)}[kind]; Vs, Fs, n = [], [], 0
    if lod >= 2:
        V, F = superbox((.045, 0, -.004), (.060 if kind != 'grip' else .043, .034, .017 if kind != 'grip' else .030), 5 if lod == 2 else 4, 2.6); return V * k, F
    m, seg = (9, 4) if lod == 0 else (6, 3)
    def tube(P, r, flat=1.0, up=None):
        nonlocal n; P = np.array(P, float); T = unit(np.gradient(P, axis=0)); up = np.array([0, 1.0, 0]) if up is None else np.array(up, float); B = unit(np.cross(T, up)); S = np.cross(B, T); a = np.linspace(0, 2 * np.pi, m, endpoint=False); r = np.asarray(r, float)
        V = (P[:, None] + np.cos(a)[None, :, None] * S[:, None] * r[:, None, None] + np.sin(a)[None, :, None] * B[:, None] * (r * flat)[:, None, None]).reshape(-1, 3); F = quads(len(P), m); Vs.append(V); Fs.append(F + n); n += len(V)
    # palm: loft from wrist to knuckles
    x = np.array([-.012, .0, .018, .042, .066, .084, .092]); hw = np.array([.0235, .0235, .029, .0365, .0395, .0380, .026]); th = np.array([.0175, .0165, .0165, .0165, .0145, .0125, .007]); a = np.linspace(0, 2 * np.pi, m * 2, endpoint=False); q = .8
    V = np.stack([np.repeat(x[:, None], m * 2, 1), hw[:, None] * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** q, th[:, None] * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** q - .002 - .004 * (np.sin(a) < 0) * ss(0, .04, x)[:, None] * (1 - np.abs(np.cos(a)))], -1).reshape(-1, 3); Vs.append(V); Fs.append(quads(len(x), m * 2) + n); n += len(V)
    for j, (y, l, r) in enumerate(zip((-.0285, -.0095, .0100, .0285), (.070, .078, .073, .057), (.0085, .0088, .0084, .0074))):
        P = [np.array([.080 - .008 * abs(y / .0285) ** 2, y, -.001])]; ang = 0.0
        for g, (sh, c) in enumerate(((.46, 62), (.31, 78), (.25, 48))): ang += math.radians(c * curl[j]); P.append(P[-1] + l * sh * np.array([math.cos(ang), .05 * y / .03, -math.sin(ang)]))
        P = np.array(P); t = np.linspace(0, 3, 3 * seg - (2 if lod == 0 else 2)); Q = np.stack([np.interp(t, range(4), P[:, c]) for c in range(3)], 1); rr = np.interp(t, [0, 1, 2, 2.7, 3], [r * 1.06, r, r * .92, r * .82, r * .35]); tube(Q, rr, up=(0, 1, 0))
    tc = {'relax': .35, 'grip': 1.0, 'flat': .1, 'hold': .75, 'point': .9, 'soft': .3}[kind]; P = np.array([(.012, -.020, -.006), (.036, -.036 + .006 * tc, -.012 - .008 * tc), (.058, -.044 + .020 * tc, -.018 - .016 * tc), (.078, -.046 + .034 * tc, -.022 - .020 * tc)]); t = np.linspace(0, 3, 3 * seg - 2); Q = np.stack([np.interp(t, range(4), P[:, c]) for c in range(3)], 1); tube(Q, np.interp(t, [0, 1, 2, 2.7, 3], [.0145, .0115, .0100, .0088, .0035]), up=(.3, .8, .5))
    V = np.vstack(Vs) * k; F = np.vstack(Fs)
    if side < 0: V = V * (1, -1, 1); F = F[:, ::-1]
    return V, F
def superbox(c, r, n=8, p=4.0):
    """Rounded box: directions on a cube pushed onto a superellipsoid."""
    t = np.linspace(-1, 1, n); A, B = np.meshgrid(t, t); Vs, Fs = [], []; k = 0
    for ax in range(3):
        for sg in (-1, 1): D = np.zeros((n * n, 3)); D[:, ax] = sg; D[:, (ax + 1) % 3] = A.ravel(); D[:, (ax + 2) % 3] = B.ravel(); q = quads(n, n, False); Fs.append((q if sg > 0 else q[:, ::-1]) + k); k += n * n; Vs.append(D)
    D = np.vstack(Vs); V = D * ((np.abs(D) ** p).sum(1) ** (-1 / p))[:, None] * np.array(r) + np.array(c); q = np.round(D, 5); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); return V[i], inv.ravel()[np.vstack(Fs)]
def foot(side, k, lod, soleh):
    """Foot with the ankle joint at the origin; the skin of the sole is 7.3 cm * k below."""
    z0 = -.073; x = np.array([-.058, -.050, -.030, .0, .035, .075, .110, .140, .160, .168]); w = np.array([.012, .024, .031, .032, .034, .041, .046, .043, .030, .010]); h = np.array([.030, .055, .085, .098, .078, .056, .043, .034, .026, .012]); m = 12 if lod == 0 else 8 if lod == 1 else 5
    if lod >= 2: i = [0, 3, 6, 9]; x, w, h = x[i], w[i] * 1.15, h[i]
    a = np.linspace(0, 2 * np.pi, m, endpoint=False); y0 = -side * .010 * ss(.02, .17, x); V = np.stack([np.repeat(x[:, None], m, 1), y0[:, None] + w[:, None] * np.cos(a), z0 + h[:, None] * np.clip(.5 + .5 * np.sin(a) * 1.25, 0, 1.0) ** 1.0], -1).reshape(-1, 3); return V * k, quads(len(x), m)
def sandal(kind, side, k, lod, soleh):
    """List of (V, F, material, colour) for one sandal, in the foot frame."""
    z0 = -.073 * k; out = []; m = 20 if lod < 2 else 8; a = np.linspace(0, 2 * np.pi, m, endpoint=False); p = .72; ox = .055 * k + .128 * k * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p; oy = (.047 + .004 * np.cos(a)) * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p - side * .006 * k
    def slab(z1, z2, col, mat, sc=1.0): V = np.vstack([np.c_[ox * sc, oy * sc, np.full(m, z)] for z in (z1, z2)]); c_ = np.array([(q, q + 1, m - 2 - q, m - 1 - q) for q in range(m // 2 - 1)]); F = np.vstack([quads(2, m), c_[:, ::-1], c_ + m]); out.append((V, F, mat, col))
    top = {'geta': .020, 'zori': .020, 'waraji': .012}[kind]; wood = kind == 'geta'; slab(z0 - top, z0 - .001, '8a6a48' if wood else 'b59a68', 'wood' if wood else 'straw')
    if wood and lod < 2:
        for tx in (-.012, .092): V, F = superbox((tx * k, -side * .006 * k, z0 - top - (soleh - top) / 2), (.009 * k, .045 * k, (soleh - top) / 2), 3, 12); out.append((V, F, 'wood', '7a5c3e'))
    if lod < 2:
        t = np.linspace(0, 1, 7); 
        for sg in (-1, 1): P = np.c_[(.125 - .085 * t) * k, (-side * .012 + sg * .044 * t ** .8) * k, z0 + (.030 * np.sin(np.pi * (t * .72 + .12)) + .012) * k]; V, F = tube3(P, np.full(7, .0055 * k), 5); out.append((V, F, 'plain', {'geta': '6e1f1a', 'zori': '2d2a33', 'waraji': 'b59a68'}[kind]))
    return out
def tube3(P, r, m=8, ref=(.13, .2, .97)):
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, np.array(ref, float))); B = np.cross(T, S); a = np.linspace(0, 2 * np.pi, m, endpoint=False); r = np.broadcast_to(np.asarray(r, float), (len(P),)); return (P[:, None] + (np.cos(a)[None, :, None] * S[:, None] + np.sin(a)[None, :, None] * B[:, None]) * r[:, None, None]).reshape(-1, 3), quads(len(P), m)

# ---------------------------------------------------------------- the figure
RES = {0: dict(sk=(44, 92), tr=(26, 60), sl=(30, 24), arm=(12, 12), leg=(26, 14), head=(100, 140), col=44), 1: dict(sk=(24, 50), tr=(15, 34), sl=(16, 14), arm=(6, 8), leg=(14, 9), head=(56, 72), col=24), 2: dict(sk=(11, 22), tr=(8, 16), sl=(8, 8), arm=(3, 5), leg=(7, 6), head=(22, 28), col=10), 3: dict(sk=(6, 11), tr=(5, 9), sl=(5, 6), arm=(2, 4), leg=(4, 4), head=(12, 14), col=0)}
CLOTH_GAIN = 1.5      # low sun leaves many figures in their own shade: dyed cloth a little lighter than its hex
_HEADS = {}; CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'people_cache'); _KEY = hashlib.md5(open(HD.__file__, 'rb').read() + str(RES).encode()).hexdigest()[:10]      # finished heads are kept on disk; a change to people_head.py makes new ones
def head_parts(face, style, lod, bearded=False):
    k = (face, style, lod, bearded)
    if k not in _HEADS:
        fn = os.path.join(CACHE, f'{face}_{style}_{lod}{"b" if bearded else ""}_{_KEY}.npz')
        if os.path.exists(fn):
            try:
                with np.load(fn) as Z: _HEADS[k] = [(Z[f'v{i}'], Z[f'f{i}'], Z[f'u{i}'] if f'u{i}' in Z else None, str(Z[f'm{i}'])) for i in range(int(Z['n']))]
            except Exception: pass
    if k not in _HEADS:
        nu, nv = RES[lod]['head']; V, F = HD.head_mesh(face, nu, nv); L = [(V, F, None, 'face')]
        if style not in HD.NO_EARS and lod < 3:
            for s in (1, -1): v, f = HD.ear(s, *((22, 7) if lod == 0 else (12, 5) if lod == 1 else (6, 3))); L.append((v, f, None, 'skin'))
        if style: L += HD.hair(style, HD.FACES[face], lod)
        if bearded and lod < 3: L.append(HD.beard(HD.FACES[face], lod))
        _HEADS[k] = L
        try:
            os.makedirs(CACHE, exist_ok=True); D = dict(n=len(L))
            for i, (v, f, uv, m) in enumerate(L): D.update({f'v{i}': np.asarray(v, 'f4'), f'f{i}': np.asarray(f, 'i4'), f'm{i}': m, **({f'u{i}': np.asarray(uv, 'f4')} if uv is not None else {})})
            tmp = f'{fn}.{os.getpid()}.tmp.npz'; np.savez(tmp, **D); os.replace(tmp, fn)
        except OSError: pass
    return _HEADS[k]
class Fig:
    """sex m f c, H height in metres, face and hair names from people_head, wear: dict of clothing choices (see OUTFITS), col: dict of hex colours, lod 0 fine .. 3 tiny."""
    def __init__(s, sex='m', H=1.62, face='man', hair='mage', wear=None, col=None, lod=0, seed=0, hands=('relax', 'relax'), build=1.0, skin='d9a680', beard=False, hat=None, floor=None):
        s.sex, s.H, s.k, s.lod, s.seed, s.floor = sex, H, H / 1.62, lod, seed, floor; s.wear = w = dict(OUTFITS['kimono_m'], **(wear or {})); s.col = dict(main='3c4d6b', main2='c9c2ae', obi='2a2a33', obi2='8a7d62', under='d8d0bf', legs='2c3444', apron='4a5f58', skin=skin, hat='c9ae78', scarf='d8d6cc', tabi='e4dfd2'); s.col.update(col or {}); s.rg = rg = np.random.default_rng(seed); q = RES[lod]; s.res = q
        s.child = sex == 'c'; s.leg = H * (.2275 if not s.child else .208); s.ankle = .073 * s.k; s.sole = {'geta': .048, 'zori': .021, 'waraji': .013, None: 0}[w['shoes']] * min(s.k, 1.05) ; s.hipz = 2 * s.leg + s.ankle + s.sole - .006 * H; s.sho = (.099 if sex == 'm' else .087 if sex == 'f' else .092) * H; s.hs = (.078 + .0915 * H) / .226; s.l1, s.l2 = .172 * H, .150 * H; s.hipw = .052 * H; s.build = build
        s.hands = hands; s.face, s.hair, s.hat = face, hair, hat; s.beard = beard; s.F, s.mi, s.C, s.C2, s.UV = [], [], [], [], []; s.first = True; s._prep(); s.V0 = s.pose({}); s.first = False
    # ---- static shapes, kept in the frame of the bone they hang on
    def _trunk(s, T, h, off=0.0):
        """Point on the body wall at angle T (0 front, +90 left) and height h, as (x, y, h)."""
        W, Df, Db = (np.interp(h, HX, t) * s.H for t in TRUNK[s.sex]); b = s.build; c, q = np.cos(T), np.sin(T); e = .82; W, Df, Db = W * (1 + (b - 1) * .6), Df * b, Db * (1 + (b - 1) * .5); D = np.where(c > 0, Df, Db); return np.stack([(D + off) * np.sign(c) * np.abs(c) ** e, (W + off) * np.sign(q) * np.abs(q) ** e, h + 0 * T], -1)
    def _wall(s, T, h, off=0.0):
        """Like _trunk with an offset along the true surface normal."""
        P = s._trunk(T, h); d = 1e-3; f = lambda Q: Q * np.array([1, 1, LT * s.H]); a, b = f(s._trunk(T + d, h)) - f(P), f(s._trunk(T, h + d)) - f(P); n = unit(np.cross(a, b)); out = f(P) + n * np.asarray(off)[..., None]; return out / np.array([1, 1, LT * s.H])
    def _prep(s):
        w, H, k, q, rg = s.wear, s.H, s.k, s.res, s.rg; s.tr = []      # list of (points x y h, F, mat, col, uv, col2)
        nr, nt = q['tr']; lod = s.lod; hb = w['obi_h'][0] + .02; vc = w['v']            # h where the collars cross
        T0 = -2.55; T = np.linspace(-np.pi, np.pi, nt); cw = .046 * k if lod < 3 else .05 * k
        hv = np.linspace(vc, .968, 60); yv = .0475 * H * ((hv - vc) / (.968 - vc)) ** .80; av = np.arcsin(np.clip(yv / (np.interp(hv, HX, TRUNK[s.sex][0]) * H), 0, .985) ** (1 / .82)); av = np.maximum.accumulate(av); am = av[-1]
        def neckline(T): a = np.abs(T); return np.where(a < am, np.interp(a, av, hv), .968 + .022 * ss(am, 1.35, a) - .020 * ss(1.7, 2.8, a))
        # body cloth: from the belt up to the neckline
        top = neckline(T); U, TT = np.meshgrid(np.linspace(0, 1, nr) ** .92, T, indexing='ij'); h = hb - .10 + (top[None] - hb + .10) * U
        blouse = .010 * k * np.exp(-((h - w['obi_h'][1] - .05) / .06) ** 2) * (w['obi'] is not None); fold = drape(TT, h, rg, (7, 12, 4), (.42, .36, .35), 1.3); amp = .0165 * k * ss(.0, .25, U) * (1 - .55 * ss(.75, 1, U)) * (1 + .5 * (np.abs(np.abs(TT) - 1.4) < .5)); off = .011 * k + blouse + amp * fold * w['fold']
        off += .006 * k * ss(-.02, .06, TT * 1.0 - (.55 - 1.1 * (h - vc) / (.955 - vc)) * -1.0) * (h < vc + .2) * 0
        s.tr.append((s._wall(TT, h, off), quads(nr, nt, False), w['pat'], 'main', np.stack([TT * .165 * k, h * LT * H, 0 * h], -1), 'main2'))
        # skin (or a dark gap, far away) inside the V, then the pale under-collar, then the kimono collar, left over right
        n2 = max(nr // 2, 4); t2 = np.linspace(-1.75, 1.75, max(nt // 2, 6)); U, TT = np.meshgrid(np.linspace(0, 1, n2), t2, indexing='ij'); h = vc - .06 + (1.0 - vc + .06) * U; sk = s._wall(TT, h, 0 * h - .004 * k); s.tr.append((sk, quads(n2, len(t2), False), 'skin', 'skin', None, None))
        if q['col']:
            def band(off, wd, th, col, mat='plain', cross=.62, lo=0.0, dv=0.0):
                m = q['col']; t = np.linspace(0, 1, m)
                for sd in ((-1, 1) if w['collar'] == 'cross' else (-1, 1)):
                    # angle along the band: from the nape, over the shoulder, down the front and across to the other hip
                    cr = cross if sd > 0 else .10; a = np.interp(t, [0, .20, .40, .78, 1], [3.32, 1.9, am, 0, -cr]); a = np.convolve(np.pad(a, 2, 'edge'), np.ones(5) / 5, 'valid'); hh = np.where(a > 0, neckline(a), vc + a / cross * (vc - w['obi_h'][1] + .05)) + dv
                    if w['collar'] == 'open': a = np.interp(t, [0, .22, .42, .7, 1], [3.32, 1.9, am, .42, .30]); a = np.convolve(np.pad(a, 2, 'edge'), np.ones(5) / 5, 'valid'); hh = np.interp(t, [0, .22, .42, .7, 1], [.970, .985, .968, .50, w['obi_h'][0] - .02]) + dv
                    c0 = s._wall(a * sd, hh, 0 * a) * (1, 1, LT * H); tg = unit(np.gradient(c0, axis=0)); e = 1e-3; nrm = unit(np.cross(s._trunk(a * sd + e, hh) * (1, 1, LT * H) - s._trunk(a * sd, hh) * (1, 1, LT * H), s._trunk(a * sd, hh + e) * (1, 1, LT * H) - s._trunk(a * sd, hh) * (1, 1, LT * H))); ac = unit(np.cross(nrm, tg)) * sd
                    nape = ss(.30, .0, t)[:, None]; ac = unit(ac * (1 - nape) + np.array([-.35, 0, -1.0]) * nape * 1.0); o = off + (.0045 * k if sd > 0 else 0) * ss(.55, .8, t); wd_ = wd * (1 - .15 * ss(.5, 0, t)); up = .55 * nape[:, 0]
                    prof = [(-.12, -th), (-.12, 0), (0, th * .8), (.5, th), (1, th * .8), (1.06, -th * .5)] if lod == 0 else [(-.1, -th), (0, th), (1, th), (1.05, -th * .5)]
                    R = np.stack([c0 + ac * ((p - up) * wd_)[:, None] + nrm * (o + d)[:, None] for p, d in prof], 1); s.tr.append(((R / (1, 1, LT * H)), quads(m, len(prof), False), mat, col, np.stack([np.repeat(np.array([p for p, _ in prof])[None] * wd, m, 0), np.repeat((t * 1.1 * k)[:, None], len(prof), 1), np.zeros((m, len(prof)))], -1), 'main2' if mat != 'plain' else None))
            if w['under']: band(.010 * k, .030 * k, .0035 * k, 'under', lo=.0, dv=.030)
            band(.0145 * k, cw, .0045 * k, 'collar' if 'collar' in s.col else 'main', w['pat'] if 'collar' not in s.col else 'plain')
        # belt
        if w['obi']:
            a, b = w['obi_h']; m = max(nt * 2 // 3, 8); nb = {0: 9, 1: 5, 2: 3, 3: 2}[lod]; T = np.linspace(-np.pi, np.pi, m, endpoint=False); U, TT = np.meshgrid(np.linspace(0, 1, nb), T, indexing='ij'); h = a + (b - a) * U; edge = np.sin(np.pi * np.clip(U, .0, 1)) ** .35; off = .0205 * k + .0065 * k * edge + .0016 * k * np.sin(U * 21 + 1.3 * np.sin(2 * TT + 1)) * (nb > 5); s.tr.append((s._wall(TT, h, off), quads(nb, m), w['obi_pat'], 'obi', np.stack([TT * .15 * k, h * LT * H, 0 * h], -1), 'obi2'))
            if w['obi'] == 'f' and lod < 3:      # drum knot at the back with its tail, and the cord round the middle
                D = float(np.interp(.3, HX, TRUNK[s.sex][2])) * H; n = {0: 9, 1: 6, 2: 4}[lod]; mid = (a + b) / 2 + .04
                V, F = superbox((-D - .050 * k, 0, 0), (.040 * k, .135 * k, .105 * k), n, 3.6); V[:, 0] += .10 * V[:, 2] * -1 * .6 + .012 * k * np.cos(V[:, 1] / (.135 * k) * 1.4); V[:, 0] -= .020 * k; V[:, 2] /= LT * H; V[:, 2] += mid; s.tr.append((V, F, w['obi_pat'], 'obi', V * (0, 1, 0) + np.c_[0 * V[:, 0], 0 * V[:, 0], 0 * V[:, 0]] + np.c_[V[:, 1], (V[:, 2] * LT * H), 0 * V[:, 0]] * (1, 1, 0), 'obi2')); V, F = superbox((-D - .060 * k, 0, 0), (.013 * k, .122 * k, .080 * k), max(n - 2, 3), 6); V[:, 2] /= LT * H; V[:, 2] += mid - .285; s.tr.append((V, F, w['obi_pat'], 'obi', np.c_[V[:, 1], V[:, 2] * LT * H, 0 * V[:, 0]], 'obi2'))
                if lod < 2: t = np.linspace(-np.pi, np.pi, m, endpoint=False); P = s._wall(t, np.full(m, (a + b) / 2), np.full(m, .0275 * k)); up = np.array([0, 0, .0045 * k / (LT * H)]); o = P * (1.018, 1.018, 1); s.tr.append((np.stack([P - up * 1.3, o - up * .8, o + up * .8, P + up * 1.3]), quads(4, m), 'plain', 'cord' if 'cord' in s.col else 'under', None, None))
            if w['obi'] == 'm' and lod < 2:      # flat knot at the back
                D = float(np.interp(a, HX, TRUNK[s.sex][2])) * H
                for sy, an in ((.022, .5), (-.024, -.35)): V, F = superbox((0, 0, 0), (.008 * k, .036 * k, .022 * k), 5, 4); c, q_ = math.cos(an), math.sin(an); V = np.c_[V[:, 0] - D - .026 * k, V[:, 1] * c - V[:, 2] * q_ + sy * k, (V[:, 1] * q_ + V[:, 2] * c) / (LT * H) + (a + b) / 2]; s.tr.append((V, F, w['obi_pat'], 'obi', np.c_[V[:, 1], V[:, 2] * .5, 0 * V[:, 0]], 'obi2'))
        s.tp = np.vstack([p.reshape(-1, 3) for p, *_ in s.tr]); s.breath = np.exp(-((s.tp[:, 2] - .62) / .22) ** 2) * (s.tp[:, 0] > 0)
        # skirt
        s.skirts = []
        if w['hem']: s.skirts.append(s._skirt(w['hem'], w['flare'], w['skfold'], w['skpat'] or w['pat'], 'skirt' if 'skirt' in s.col else 'main', 0.0, w['pleats']))
        if w['apron'] and lod < 3: s.skirts.append(s._skirt(w['apron'], w['flare'], .5, w['apron_pat'], 'apron', .012 * k, 0, (-1.15, 1.15)))
        # sleeves
        nr, nt = q['sl']; Ls = [.030 * H, s.l1, s.l2]; a0, a1 = w['sleeve'][:2]; tot = sum(Ls); s.slm = path_matrix(Ls, .016 * H, nr, 0.0, (Ls[0] + a1 * (s.l1 + s.l2)) / tot); s.slu = np.linspace(0, a1, nr); w_ = np.exp(-((s.slu[:, None] - s.slu[None]) / .085) ** 2); s.sls = w_ / w_.sum(1, keepdims=True); ph = np.linspace(0, 2 * np.pi, nt, endpoint=False); s.slp = ph
        U, PH = np.meshgrid(s.slu, ph, indexing='ij'); dp = w['sleeve'][2] * H; s.sld = dp * ss(.10, .40, U) * (1 - .22 * ss(a1 - .10, a1, U)) * (1 + .03 * np.sin(9 * U)) if dp else None; rt, rw = w['sleeve'][3] * H, w['sleeve'][4] * H; s.slr = (rt + (rw - rt) * ss(0, .75, U)) * (.70 + .30 * ss(.01, .17, U))
        s.slf = [(.10 * drape(PH, U, rg, (3, 5, 2), (.5, .3, .4), 1.4) * ss(.05, .3, U), .055 * np.sin(U * 62 + 1.6 * np.sin(PH + j) + rg.uniform(0, 6)) * np.exp(-((U - .535) / .13) ** 2), .5 * np.sin(U * 17 + 2 * j + rg.uniform(0, 6)) + .5 * np.sin(U * 31 + rg.uniform(0, 6))) for j in range(2)]
        na, ma = q['arm']; b0 = max(a1 - .14, .0); s.arm = path_matrix(Ls, .010 * H, na, (Ls[0] + b0 * (s.l1 + s.l2)) / tot, 1.0); u = np.linspace(b0, 1, na); s.armr = np.interp(u, [0, .25, .5, .62, .85, 1], [.030, .028, .0235, .0255, .0185, .0150]) * H * (.92 if s.sex == 'f' else 1.0)
        # legs
        nl, ml = q['leg']; s.legs = None
        if w['legs']:
            l0 = w['legs_from']; s.legm = path_matrix([s.leg, s.leg], .016 * H, nl, l0, 1.0); u = np.linspace(l0, 1, nl); base = np.interp(u, [0, .15, .35, .5, .56, .72, .9, 1], [.056, .052, .041, .034, .033, .0345, .0225, .0225]) * H; ph = np.linspace(0, 2 * np.pi, ml, endpoint=False); U, PH = np.meshgrid(u, ph, indexing='ij'); r = base[:, None] * (1 + .10 * np.cos(PH - np.pi) * np.exp(-((U - .70) / .12) ** 2))
            if w['legs'] == 'baggy': r = (np.interp(u, [0, .5, .80, .93, 1], [.062, .056, .043, .027, .026])[:, None]) * H * (1 + .10 * drape(PH, U, rg, (3, 5, 2), (.5, .3, .4), 1.0))
            elif w['legs'] == 'tight': r = r * (1.05 + .025 * np.sin(U * 90 + 2 * np.sin(PH)) * (np.exp(-((U - .52) / .08) ** 2) + np.exp(-((U - .95) / .06) ** 2)))
            s.legs = (ph, r)
        s.hm = [hand(s.hands[j], sd, k * (.97 if s.sex == 'f' else 1.03), lod) for j, sd in enumerate((1, -1))]; s.fm = [(foot(sd, k, lod, s.sole), sandal(w['shoes'], sd, k, lod, s.sole) if w['shoes'] else []) for sd in (1, -1)]
        s.head = [(v * s.hs, f, uv, m) for v, f, uv, m in head_parts(s.face, s.hair, lod, s.beard)]
        if s.hat: s.head += [(v * s.hs, f, uv, m) for v, f, uv, m in hats(s.hat, lod)]
    def _skirt(s, hem, flare, fold, pat, col, off, pleats=0, arc=None):
        w, H, k, rg = s.wear, s.H, s.k, s.rg; nr, nt = s.res['sk']; Ls = [.075 * H, s.leg, s.leg]
        if arc: nr, nt = nr * 2 // 3, max(nt // 3, 5)
        lt = max((.22 - w['obi_h'][0]) * .632 - .022, .0); lo, hi = (lt, hem) if not arc else (lt + .008, hem); ext = 3 if s.lod == 0 else 1 if s.lod == 1 else 0; sv = np.r_[lo + (hi - lo) * np.linspace(0, 1, nr) ** .95, hi - np.linspace(.004, .06, ext)] if ext else lo + (hi - lo) * np.linspace(0, 1, nr); n = len(sv); M, D = path_matrix(Ls, .034 * H, n, at=sv); tt = np.linspace(-3, 10, 3000); A0 = np.linspace(arc[0], arc[1], nt) if arc else np.linspace(-1.02, -1.02 + 2 * np.pi * 1.10, nt); T = np.interp(A0, tt + .40 * np.sin(2 * tt), tt); S, TT = np.meshgrid(sv, T, indexing='ij'); AA = np.broadcast_to(A0, TT.shape)
        kn = [0, .14, .57, 1.0]; g = 1 + (s.build - 1) * .8; rs, rf, rb = (np.interp(sv, kn, t)[:, None] * H * (g if j else 1) for j, t in enumerate(([.049, .051, .049, .044 * flare], [.073, .073, .054, .047 * flare], [.068, .084, .053, .047 * flare]))); c = np.cos(TT); r = rs + (np.where(c > 0, rf, rb) - rs) * c * c
        turns = (A0 - A0[0]) / (2 * np.pi); spiral = 0 if arc else .012 * k * (1 - turns / 1.10); A = (.030 * ss(.12, .85, S) + .006) * k * fold; fr = drape(AA, S, rg, (6, 11, 17) if not pleats else (pleats, 2 * pleats, 3), (.5, .42, .26) if not pleats else (.8, .2, .15), .16 if not pleats else .03); r = r + .010 * k * ss(lt, lt + .06, S) + off + spiral * ss(lt, lt + .10, S) + A * fr * ss(lt, lt + .08, S)
        if w['tuck'] and not arc: r = r + .0085 * k * ss(.150, .135, S) + .004 * k * np.exp(-((S - .135) / .012) ** 2)      # fold-over below a woman's belt
        if not arc: r = r + .010 * k * ss(.35, 1, S) * np.exp(-(turns / .035) ** 2) * (pleats == 0)
        if ext: r[-ext:] -= np.array([.010, .016, .020])[:ext, None] * k
        return dict(M=M, D=D, T=T, A=A0, r=r, n=(n, nt), S=sv, pat=pat, col=col, w=np.clip(sv, 0, 1) ** 2 * .75)
    # ---- one pose
    def _put(s, V, F=None, mat=None, col=None, uv=None, col2=None):
        V = V.reshape(-1, 3); s.vs.append(V)
        if s.first:
            s.F.append((F, s.nv)); nf = len(F); s.mi.append(np.full(nf, MI[mat])); c = hexl(s.col.get(col, col)); g = 1 + (CLOTH_GAIN - 1) * float(1 - ss(.05, .22, c.max())) if col in ('main', 'skirt', 'legs', 'obi', 'collar', 'apron') else 1.0; c = c * g; c2 = hexl(s.col.get(col2, col2)) * (1 + (g - 1) * .4) if col2 else c; s.C.append(np.repeat(c[None], len(V), 0)); s.C2.append(np.repeat(c2[None], len(V), 0)); s.UV.append(np.zeros((len(V), 3)) if uv is None else np.asarray(uv, float).reshape(-1, 3))
        s.nv += len(V)
    def skeleton(s, P):
        H, k = s.H, s.k; hip = np.array(P.get('hip', (0, 0, s.hipz)), float); pr, cr = np.array(P.get('prot', (0, 2, 0)), float), np.array(P.get('crot', (0, 3, 0)), float); hr = np.array(P.get('hrot', (0, 4, 0)), float); hs = np.linspace(0, 1, 17); w = ss(.02, .72, hs)[:, None]; R = rot(pr + (cr - pr) * w); step = R[:, :, 2] * (LT * H / 16); c = hip + np.vstack([np.zeros(3), np.cumsum((step[1:] + step[:-1]) / 2, axis=0)]); K = dict(h=hs, R=R, c=c, hip=hip, Rp=R[0], Rc=R[-1], up=P.get('breath', 0.0))
        N = c[-1]; Rh = rot(hr); mid = unit(R[-1][:, 2] + .8 * Rh[:, 2] + .35 * R[-1][:, 0]); A = N + mid * (.057 * H if not s.child else .052 * H) * (.226 * s.hs / (.139 * H)) ** .2; K['Rh'] = Rh; K['atlas'] = A; K['ho'] = A + Rh @ np.array([.016, 0, .046]) * s.hs
        ci = c[13] * .8 + c[12] * .2; K['S'], K['E'], K['Wr'], K['hd'], K['hn'] = [], [], [], [], []
        for j, (sd, n) in enumerate(((1, 'l'), (-1, 'r'))):
            Rc = K['Rc']; S = ci + Rc @ np.array([-.004 * H, sd * s.sho, 0]); t = P.get(n + 'h'); t = np.array(t, float) if t is not None else S + Rc @ np.array([.045 * H, sd * .028 * H, -.296 * H]); d = unit(t - S); S = S + Rc[:, 2] * .026 * H * float(ss(-.1, .9, d[2])) + (Rc[:, 0] * (d @ Rc[:, 0]) * .02 + Rc[:, 2] * -.006) * H; pole = Rc @ np.array(P.get(n + 'el', (-.85, sd * .38, -.3)), float); E, Wr = ik(S, t, s.l1, s.l2, pole); fd = unit(Wr - E); hd = P.get(n + 'hd'); hd = unit(np.array(hd, float)) if hd is not None else unit(fd + .15 * Rc[:, 0] * 0); hn = P.get(n + 'hn'); hn = np.array(hn, float) if hn is not None else Rc @ np.array([-.35, -sd, 0]); hn = unit(hn - (hn @ hd) * hd); K['S'].append(S); K['E'].append(E); K['Wr'].append(Wr); K['hd'].append(hd); K['hn'].append(hn)
        K['H'], K['Kn'], K['An'], K['Rf'] = [], [], [], []
        for j, (sd, n) in enumerate(((1, 'l'), (-1, 'r'))):
            Rp = K['Rp']; h = hip + Rp @ np.array([0, sd * s.hipw, 0]); an = P.get(n + 'a'); an = np.array(an, float) if an is not None else np.array([0, sd * .055 * H, s.ankle + s.sole]); fr = P.get(n + 'f', (sd * 9, 0)); pole = np.array(P.get(n + 'kn', (1, sd * .12, .1)), float); kn, an2 = ik(h, an, s.leg, s.leg, pole); K['H'].append(h); K['Kn'].append(kn); K['An'].append(an2); K['Rf'].append(rot((fr[0], fr[1], 0)) if len(fr) == 2 else rot(fr))
        return K
    def trunk_at(s, K, p):
        """Trunk-local (x, y, h) -> figure frame."""
        h = np.clip(p[:, 2], -.12, 1.25); i = np.clip((h * 16).astype(int), 0, 15); f = h * 16 - i; c = K['c'][i] + (K['c'][i + 1] - K['c'][i]) * f[:, None]; g = np.clip(f, 0, 1)[:, None]; X = K['R'][i, :, 0] * (1 - g) + K['R'][i + 1, :, 0] * g; Y = K['R'][i, :, 1] * (1 - g) + K['R'][i + 1, :, 1] * g; return c + X * p[:, :1] + Y * p[:, 1:2]
    def pose(s, P, lag=None):
        """Vertices of the whole figure. lag: the pose a moment earlier, which hems and sleeve bags follow."""
        s.vs = []; s.nv = 0; K = s.K = s.skeleton(P); KL = s.skeleton(lag) if lag else K; H, k, w = s.H, s.k, s.wear; first = s.first
        tp = s.tp
        if K['up']: tp = tp.copy(); tp[:, 0] += K['up'] * .009 * k * s.breath; tp[:, 2] += K['up'] * .006 * s.breath
        V = s.trunk_at(K, tp); n = 0
        for p, F, mat, col, uv, c2 in s.tr: m = p.size // 3; s._put(V[n:n + m], F, mat, col, uv, c2); n += m
        # neck
        a, b = K['c'][15], K['atlas'] + K['Rh'] @ np.array([-.010, 0, .020]) * s.hs; m = {0: 18, 1: 12, 2: 7, 3: 5}[s.lod]; q = np.linspace(0, 1, {0: 9, 1: 5, 2: 3, 3: 2}[s.lod]); c = a + (b - a) * q[:, None]; ph = np.linspace(0, 2 * np.pi, m, endpoint=False); rn = (np.interp(q, [0, .35, .7, 1], [.047, .0355, .0345, .036]) * H * (.86 if s.sex == 'f' else 1.0) * (1 if not s.child else .92))[:, None]; X = K['Rc'][:, 0] * .5 + K['Rh'][:, 0] * .5; Y = K['Rc'][:, 1] * .5 + K['Rh'][:, 1] * .5; s._put(c[:, None] + X * (rn * np.cos(ph) * 1.06)[..., None] + Y * (rn * np.sin(ph))[..., None], quads(len(q), m), 'skin', 'skin')
        # head, hair, hat
        for v, f, uv, m in s.head:
            if m == 'face': u = np.c_[v[:, 1] / s.hs, v[:, 2] / s.hs, HD.NAMES.index(s.face) + (v[:, 0] / s.hs < .02) * 100.0]; mt, cl = 'face', 'skin'
            elif m in ('straw', 'wood'): u, mt, cl = uv, m, 'hat'
            else: u = uv; mt, cl = {'skin': ('skin', 'skin'), 'hair': ('hair', '15100d'), 'grey': ('grey', 'b9b4a9'), 'comb': ('lacquer', '8a4a22'), 'red': ('lacquer', '8e1d18'), 'tie': ('plain', 'd8d2c2'), 'cloth': (s.wear['scarf_pat'], 'scarf'), 'cord': ('plain', '5a2a26')}[m]
            s._put(K['ho'] + v @ K['Rh'].T, f, mt, cl, u, 'main2' if mt not in ('skin', 'face', 'hair', 'grey', 'straw', 'wood') else None)
        for q in s.skirts: s._draw_skirt(q, K, KL)
        for j in (0, 1): s._draw_sleeve(j, K, KL)
        # bare forearms and hands
        for j, sd in enumerate((1, -1)):
            M, D = s.arm; C = np.stack([K['S'][j] - K['Rc'][:, 1] * sd * .03 * H, K['S'][j], K['E'][j], K['Wr'][j]]); c, t = M @ C, unit(D @ C); e = unit(np.cross(t, K['hn'][j] + 1e-3)); b = np.cross(t, e); ph = np.linspace(0, 2 * np.pi, s.res['arm'][1], endpoint=False); f = np.linspace(0, 1, len(c))[:, None]; s._put(c[:, None] + e[:, None] * (s.armr[:, None] * np.cos(ph) * (1 + .22 * f))[..., None] + b[:, None] * (s.armr[:, None] * np.sin(ph) * (1 - .10 * f))[..., None], quads(len(c), len(ph)), 'skin', 'skin')
            v, f = s.hm[j]; X, Z = K['hd'][j], -K['hn'][j]; Y = np.cross(Z, X); s._put(K['Wr'][j] + v @ np.stack([X, Y, Z]), f, 'skin', 'skin')
        # legs and feet
        for j, sd in enumerate((1, -1)):
            if s.legs:
                M, D = s.legm; C = np.stack([K['H'][j], K['Kn'][j], K['An'][j]]); c, t = M @ C, unit(D @ C); fw = K['Rf'][j][:, 0] * .3 + unit(K['Kn'][j] - (K['H'][j] + K['An'][j]) / 2 + K['Rp'][:, 0] * .02) * .7; e = unit(fw - (t @ fw)[:, None] * t); b = np.cross(t, e); ph, r = s.legs; s._put(c[:, None] + e[:, None] * (r * np.cos(ph))[..., None] + b[:, None] * (r * np.sin(ph))[..., None], quads(*r.shape), 'skin' if w['legs'] == 'bare' else w['legs_pat'], 'skin' if w['legs'] == 'bare' else 'legs', np.stack(np.broadcast_arrays(ph * .06, np.linspace(0, .8, len(r))[:, None], 0.0), -1), 'main2' if w['legs'] != 'bare' else None)
            R = K['Rf'][j]; (v, f), sh = s.fm[j]; s._put(K['An'][j] + v @ R.T, f, 'plain' if w['tabi'] else 'skin', 'tabi' if w['tabi'] else 'skin')
            for v, f, m, c in sh: s._put(K['An'][j] + v @ R.T, f, m, c, np.c_[v[:, 1], v[:, 0], v[:, 2]] * 1.0)
        return np.vstack(s.vs)
    def _draw_skirt(s, q, K, KL):
        def ctrl(K, j, sd): return np.stack([s.trunk_at(K, np.array([[0, sd * .045 * s.H, .22]]))[0], K['H'][j], K['Kn'][j], K['An'][j] - K['Rf'][j][:, 2] * 0])
        cs, ts = [], 0; lw = q['w'][:, None]
        for j, sd in enumerate((1, -1)):
            C = ctrl(K, j, sd); CL = ctrl(KL, j, sd) if KL is not K else C; cs.append(q['M'] @ C * (1 - lw) + q['M'] @ CL * lw); ts = ts + q['D'] @ (C * .6 + CL * .4)
        t = unit(ts); Y = K['Rp'][:, 1]; F = unit(np.cross(t, Y)); S = np.cross(F, t); T = q['T']; n = F[:, None] * np.cos(T)[None, :, None] + S[:, None] * np.sin(T)[None, :, None]; d = cs[0] - cs[1]; e = (n * d[:, None]).sum(-1); W = 1 / (1 + np.exp(np.clip(-e / (.030 * s.k), -40, 40))); V = (cs[0][:, None] * W[..., None] + cs[1][:, None] * (1 - W)[..., None]) + n * q['r'][..., None]
        if s.floor is not None: z = V[..., 2] - s.floor; lo = .006 + .010 * s.k * q['S'][:, None]; dz = np.clip(lo - z, 0, None); z = np.where(z < .10, lo + (z - lo) * ss(.02, .10, z), z); V[..., 2] = np.maximum(z, lo) + s.floor; V[..., :2] += n[..., :2] * dz[..., None] * .35
        s._put(V, quads(*q['n'], False), q['pat'], q['col'], np.stack(np.broadcast_arrays(q['A'][None] * .14 * s.k, q['S'][:, None] * -.53 * s.H, 0.0), -1), 'skirt2' if 'skirt2' in s.col else 'main2')
    def _draw_sleeve(s, j, K, KL):
        sd = 1 - 2 * j; H, k = s.H, s.k; M, D = s.slm; C = np.stack([K['S'][j] - K['Rc'][:, 1] * sd * .03 * H, K['S'][j], K['E'][j], K['Wr'][j]]); c, a = M @ C, unit(D @ C); g = np.array([0, 0, -1.0]); back = -K['Rc'][:, 0] * .95 + K['Rc'][:, 1] * sd * .22; v = np.abs(a @ g)[:, None]; v2 = v * v; per = lambda q: q - (a @ q)[:, None] * a; e = unit((1 - v2) * per(g) + v2 * per(back) + 1e-6); e = s.sls @ e; e = unit(e - (a * e).sum(1, keepdims=True) * a + 1e-9); v = s.sls @ v; v2 = v * v; Dn = unit(s.sls @ (e * (.42 + .58 * (1 - v2)) + g * (.75 * v2 + .05))); T = np.cross(a, e); ph = s.slp; cp, sp = np.cos(ph)[None], np.sin(ph)[None]; f1, f2, f3 = s.slf[j]; bend = 1 - float(unit(C[2] - C[1]) @ unit(C[3] - C[2])); r = s.slr * (1 + f1 + f2 * min(bend * 1.3, 1.2) * (.4 + .6 * np.clip(cp, 0, 1))); u = s.slu
        if s.sld is None: V = c[:, None] + e[:, None] * (r * cp)[..., None] + T[:, None] * (r * sp)[..., None]; uv = np.stack(np.broadcast_arrays(ph * .06, u[:, None] * .5, 0.0), -1)
        else:
            low = np.clip(cp, 0, 1); L = s.sld * (1 - .50 * v ** 2); swing = 0.0
            if KL is not K: CL = np.stack([KL['S'][j], KL['S'][j], KL['E'][j], KL['Wr'][j]]); swing = ((M @ (CL - C)) * ss(.2, .7, u)[:, None])[:, None] * (low ** 1.2)[..., None] * .8
            thin = 1 - .62 * low ** .7; fd = (f3[:, :] * low * .014 * k * ss(.12, .45, u)[:, None]); V = c[:, None] - e[:, None] * (r * np.clip(-cp, 0, 1))[..., None] + e[:, None] * (r * .55 * low)[..., None] + Dn[:, None] * (L * low ** .85)[..., None] + T[:, None] * (r * sp * thin + fd)[..., None] + swing; uv = np.stack(np.broadcast_arrays(np.where(ph < np.pi, 1, -1) * np.minimum(ph, 2 * np.pi - ph) * .14, u[:, None] * .5, 0.0), -1)
        if s.floor is not None: z = V[..., 2] - s.floor; dz = np.clip(.012 - z, 0, None); V[..., 2] = np.maximum(z, .010 + .006 * np.abs(cp)) + s.floor; V[..., 1] += sd * dz * .35 * (.5 + .5 * sp); V[..., 0] -= dz * .30
        if s.lod < 2: q = V[-1:].mean(1, keepdims=True); inner = V[-1:] * .80 + q * .20 - a[-1] * .035 * k; V = np.concatenate([V, inner]); uv = np.concatenate([uv, uv[-1:]])
        s._put(V, quads(V.shape[0], len(ph)), s.wear['pat'], 'main', uv, 'main2')
    # ---- one mesh
    def faces(s): return np.vstack([f + n for f, n in s.F])
    def attrs(s): one = np.ones((s.nv, 1)); return dict(col=('FLOAT_COLOR', 'POINT', np.c_[np.vstack(s.C), one]), col2=('FLOAT_COLOR', 'POINT', np.c_[np.vstack(s.C2), one]), uvw=('FLOAT_VECTOR', 'POINT', np.vstack(s.UV)))
# hem: how far down the skirt goes (0 waist .. 1 ankle), sleeve: (start, end along the arm, hanging depth, radius at the shoulder, at the wrist; shares of the height), v: where the collars cross (0 hip .. 1 neck)
_B = dict(hem=.955, flare=1.0, skfold=1.0, fold=1.0, pleats=0, skpat=None, pat='plain', obi='m', obi_h=(.085, .235), obi_pat='plain', v=.66, collar='cross', under=True, tuck=False, apron=None, apron_pat='plain', sleeve=(0, .90, .150, .045, .040), legs='bare', legs_from=.80, legs_pat='plain', shoes='geta', tabi=False, scarf_pat='plain')
OUTFITS = dict(
    kimono_m=_B, kimono_f=dict(_B, hem=.985, obi='f', obi_h=(.20, .52), v=.77, tuck=True, sleeve=(0, .90, .235, .041, .039), shoes='zori', tabi=True, skfold=.85, legs_from=.86),
    girl=dict(_B, hem=.86, legs_from=.72, obi='f', obi_h=(.18, .46), v=.76, sleeve=(0, .86, .19, .052, .048), shoes='zori', skfold=.9), boy=dict(_B, hem=.62, flare=1.15, obi='m', obi_h=(.10, .26), v=.70, sleeve=(0, .72, .06, .054, .056), shoes='waraji', legs_from=.42, under=False),
    work=dict(_B, hem=.42, flare=1.0, skfold=.7, obi_h=(.10, .22), v=.58, sleeve=(0, .74, 0, .047, .044), legs='tight', legs_from=.12, shoes='waraji', tabi=True, under=False), farmer=dict(_B, hem=.36, skfold=.8, obi_h=(.12, .24), v=.68, sleeve=(0, .86, 0, .046, .035), legs='baggy', legs_from=.05, shoes='waraji', under=False),
    porter=dict(_B, hem=.46, skfold=.9, obi_h=(.10, .22), v=.52, sleeve=(0, .52, 0, .049, .054), legs='bare', legs_from=.12, shoes='waraji', under=False), hakama=dict(_B, hem=.95, flare=1.75, skfold=1.25, pleats=6, obi_h=(.13, .27), v=.68, sleeve=(0, .90, .16, .045, .041), shoes='zori', tabi=True),
    monk=dict(_B, hem=.80, flare=1.25, skfold=1.1, obi_h=(.12, .22), v=.72, sleeve=(0, .92, .27, .050, .056), legs='tight', legs_from=.66, shoes='waraji', tabi=True), workwoman=dict(_B, hem=.86, legs_from=.72, obi='f', obi_h=(.20, .42), v=.74, tuck=True, sleeve=(0, .80, .07, .043, .043), shoes='zori', tabi=False, apron=.60))
def hats(kind, lod):
    """Straw hats and head bands in the head frame."""
    out = []; m = {0: 48, 1: 28, 2: 14, 3: 9}[lod]; a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    def shell(R, Z, tilt, z0, x0=-.008, col='straw'):
        n = len(R); c, q = math.cos(tilt), math.sin(tilt); V = np.stack([np.outer(R, np.cos(a)), np.outer(R, np.sin(a)), np.repeat(np.array(Z)[:, None], m, 1)], -1).reshape(-1, 3); uv = np.c_[np.tile(a / 6.283 * 8, n), np.repeat(np.r_[0, np.cumsum(np.hypot(np.diff(R), np.diff(Z)))], m) + 1.0, np.zeros(len(V))]; V = np.c_[V[:, 0] * c + V[:, 2] * q + x0, V[:, 1], -V[:, 0] * q + V[:, 2] * c + z0]; out.append((V, quads(n, m), uv, col))
    if kind == 'kasa': r = np.linspace(.002, .245, 14 if lod < 2 else 5); z = .128 * (1 - (r / .245) ** 1.12); shell(np.r_[r, .247, r[::-1] * .985], np.r_[z, -.006, z[::-1] - .007], .10, .062)
    if kind == 'flat': r = np.linspace(.002, .225, 14 if lod < 2 else 5); z = .080 * (1 - (r / .225) ** 1.6); shell(np.r_[r, .228, r[::-1] * .985], np.r_[z, -.008, z[::-1] - .008], .12, .085)
    if kind == 'monk': t = np.linspace(0, 1, 16 if lod < 2 else 6); r = .205 * np.sin(t * 1.62) ** .85; z = .165 * np.cos(t * 1.62) - .012; shell(np.r_[r, r[::-1] * .97], np.r_[z, z[::-1] - .006], .14, .010)
    if kind in ('kasa', 'flat', 'monk') and lod < 2:
        for sd in (-1, 1): P = np.array([(.0, sd * .083, .05), (.012, sd * .079, -.02), (.030, sd * .062, -.075), (.052, sd * .020, -.112), (.054, 0, -.114)]); t = np.linspace(0, 4, 12); V, F = tube3(np.stack([np.interp(t, range(5), P[:, c]) for c in range(3)], 1), .0028, 5); out.append((V, F, np.zeros((len(V), 3)), 'cord'))
    if kind == 'band':
        t = np.linspace(0, 2 * np.pi, m, endpoint=False); C = np.c_[-.006 + .1015 * np.cos(t), .0835 * np.sin(t), .055 - .014 * np.cos(t)]; b = np.linspace(0, 2 * np.pi, 8, endpoint=False); o = unit(np.c_[np.cos(t), np.sin(t), 0 * t]); tw = .0025 * np.sin(18 * t); V = (C[:, None] + o[:, None] * ((.0055 + tw[:, None]) * np.cos(b))[..., None] + np.array([0, 0, 1.0]) * ((.013 + .3 * tw[:, None]) * np.sin(b))[..., None]).reshape(-1, 3); i = np.arange(m * 8).reshape(m, 8); F = np.stack([i, np.roll(i, -1, 1), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 0)], -1).reshape(-1, 4); out.append((V, F, np.c_[V[:, 1], V[:, 2], 0 * V[:, 0]], 'cloth'))
        for an in (-.5, .55): V, F = superbox((0, 0, 0), (.006, .034, .011), 4, 4); c, q = math.cos(an), math.sin(an); out.append((np.c_[V[:, 0] - .112, V[:, 1] * c - V[:, 2] * q + .02 * np.sign(an), V[:, 1] * q + V[:, 2] * c + .066], F, np.zeros((len(V), 3)), 'cloth'))
    return out
