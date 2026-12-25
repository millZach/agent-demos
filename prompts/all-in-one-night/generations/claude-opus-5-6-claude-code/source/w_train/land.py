"""the gorge: height, terrain against the glass, viaduct, firs, houses, waterfall, sky"""
from tl import *
from tl import _h, _s, _x, _y
from concurrent.futures import ThreadPoolExecutor
def par(fn, *A):
    """many threads for one array function: pieces along the first axis"""
    n = min(40, len(A[0]))
    with ThreadPoolExecutor(16) as ex: return np.concatenate(list(ex.map(lambda k: fn(*k), zip(*[np.array_split(a, n) for a in A]))))
RIV = np.array([(.45, .80), (.34, .50), (.25, .24), (.24, .05), (.255, -.10), (.20, -.20), (.105, -.24), (0, -.285), (-.05, -.38), (-.05, -.66)])
AX = np.array([(.45, .80), (.34, .50), (.21, .20), (.12, -.06), (.08, -.30), (.06, -.80)])
CLUE = (np.array([-.452, .068]), np.array([-.372, -.215])); P0 = pos(0.0); H0 = float(head(0.0)); SA, NB, LB = .055, 9, .1530
VIL = [(-.020, -.222, .35, 5.5, 8, 2), (-.105, -.170, -.5, 5.5, 7, 1), (-.195, -.232, .5, 5, 7, 1), (-.118, -.285, 1.2, 5, 6.5, 1), (.002, -.118, -.2, 5.5, 7, 1), (.325, -.225, -.9, 5, 6.5, 1)]
HUT = (.555, -.105); HUT2 = (-.585, .255); KV = .50 * U; FALL = (np.array([-.150, -.110]), np.array([-.72, .69]) / math.hypot(.72, .69))
def line(x, y, P):
    """distance to a broken line, side (negative = the left bank in the picture), way along it"""
    X = np.stack([np.ravel(x), np.ravel(y)], 1); d = np.full(len(X), 9.0); sd = np.zeros(len(X)); al = np.zeros(len(X)); L = 0
    for a, b in zip(P[:-1], P[1:]):
        ab = b - a; l = np.linalg.norm(ab); w = X - a; t = np.clip((w @ ab) / (ab @ ab), 0, 1); e = np.linalg.norm(w - t[:, None] * ab, axis=1); m = e < d; d = np.where(m, e, d); sd = np.where(m, np.sign(ab[0] * w[:, 1] - ab[1] * w[:, 0]), sd); al = np.where(m, L + t * l, al); L += l
    return d.reshape(np.shape(x)), sd.reshape(np.shape(x)), al.reshape(np.shape(x))
def spline(P, n=12):
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return np.array(o + [Q[-2]])
RIVS = spline(RIV, 8)
def river(x, y): d, sd, _ = line(x, y, RIVS); return d, sd
def water(y): return np.interp(y, [-.7, -.35, -.1, .1, .5, .66, .8], [-.640, -.622, -.600, -.570, -.40, -.13, -.05])
def rw(y): return np.interp(y, [-.6, -.3, 0, .5], [.040, .031, .027, .018])
wid = lambda y: np.interp(y, [-.5, -.30, -.18, -.08, .05, .2, .5, .8], [.74, .47, .31, .215, .14, .085, .07, .09])
LEV, PATHS = [], []
def base(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); Q = np.stack([x, y, 0 * x], -1); n1 = vn(Q, 5, 1, 4); n2 = vn(Q, 16, 2, 4); n3 = vn(Q, 55, 3, 3); far = S(.15, .75, y); old = -.660 + .36 * far
    dr_, _ = river(x, y); fl = np.interp(y, [-.7, -.35, -.1, .1, .5, .8], [-.640, -.622, -.600, -.570, -.40, -.30]) + .010 + .012 * S(.0, .03, dr_ - rw(y)) + .070 * S(.04, .30, dr_) + .010 * n2
    d, sd, _ = line(x, y, AX); left = sd < 0; e = np.maximum(d - wid(y) + (.034 * n1 + .024 * n2) * S(-.01, .06, d - wid(y)), 0); sc_ = 1 - .42 * S(.15, .55, y)
    Lp = np.interp(e, [0, .030, .065, .105, .26, .42, .6], [0, .030, .12, .43, .50, .64, .72]) * sc_; Rp = np.interp(e, [0, .04, .10, .16, .24, .34, .6], [0, .045, .20, .30, .50, .55, .70]) * sc_; z = fl + np.where(left, Lp, Rp); j = .06 * n1 + .03 * n2
    z = np.maximum(z, old + (.80 + .25 * n1) * S(.44, .06, np.hypot(x + .66, y - .46) + j)); z = z + (.36 + .2 * n1) * S(.38, .05, np.hypot(x - .76, (y - .24) / 1.35) + j) * S(-.22, .02, y)
    ri = 1 - np.abs(n1) * 2; z = np.maximum(z, -1.0 + .70 * S(.38, .54, y) + S(.50, .74, y) * (.20 + .12 * ri) * S(.02, .24, np.abs(x - .12)))
    z = np.maximum(z, -.95 + .74 * S(.42, .64, y) + .05 * n1 * S(.4, .6, y)); z = z + .008 * n2 * S(.0, .05, e) + .0035 * n3; m = S(1.25, .85, np.hypot((x + .445) / .185, (y + .045) / .205)) * S(-.02, .035, e - .055); z = z * (1 - m) + (-.150 + .46 * y + .10 * (x + .45) + .004 * n1) * m
    dr, sr, side = rail_near(x, y); a = (x - P0[0]) * np.cos(H0) + (y - P0[1]) * np.sin(H0); b = -(x - P0[0]) * np.sin(H0) + (y - P0[1]) * np.cos(H0)
    k = S(.14, .08, dr) * (sr > .0); z = np.where(sr < .10, z + np.minimum(ZR - .018 - z, 0) * k, z + np.minimum(ZR - .185 - z, 0) * k)
    k = S(.36, .24, dr) * (side < 0) * S(.0, .07, sr) * S(.62, .50, sr) * S(-.46, -.38, x); z = z + np.minimum(ZR - .050 + .02 * n1 - z, 0) * k
    k = S(.022, -.012, a) * S(.24, .12, np.abs(b)); z = np.maximum(z, z * (1 - k) + (ZR + .165 + .06 * n1 + .25 * np.clip(-a, 0, .3)) * k); k = (a > -.004) * (a < .05) * (np.abs(b) < .07); z = np.where(k, np.minimum(z, ZR - .012), z)
    for i in range(1, NB + 1): p = pos(SA + i * LB); z = z + .020 * S(.105, .05, np.hypot(x - p[0], y - p[1])) * (1 + n2)       # every pier stands on a small mound
    g = np.sqrt(x * x + y * y + z * z); z = z + .030 * S(.10, .0, RG - g) * (.55 + 1.1 * n1) * (z < -.1)                          # snow drifted against the glass
    k = S(rw(y) + .012, rw(y) - .004, dr_ + .006 * n2); return z * (1 - k) + np.minimum(z, water(y) - .012) * k
def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); z = base(x, y)
    for px, py, r0, r1, lz in LEV: w = S(r1, r0, np.hypot(x - px, y - py)); z = z * (1 - w) + lz * w
    for P, hw_ in PATHS:
        X, Y = x.ravel(), y.ravel(); lo, hi = P[:, :2].min(0) - .03, P[:, :2].max(0) + .03; m = np.nonzero((X > lo[0]) & (X < hi[0]) & (Y > lo[1]) & (Y < hi[1]))[0]
        if not len(m): continue
        z = z.copy(); zr_ = z.reshape(-1)
        for a in range(0, len(m), 40000): q = m[a:a + 40000]; D = (X[q, None] - P[None, :, 0]) ** 2 + (Y[q, None] - P[None, :, 1]) ** 2; k = D.argmin(1); d = np.sqrt(D[np.arange(len(k)), k]); w = S(hw_ * 2.1, hw_ * .95, d); zr_[q] = zr_[q] * (1 - w) + (P[k, 2] - .0012 * S(hw_, hw_ * .4, d)) * w
        z = zr_.reshape(x.shape)
    return z
def hz(x, y): return float(height(np.array([x]), np.array([y]))[0])
BR = (np.array([-.036, -.345]), np.array([.90, -.43]) / math.hypot(.90, .43))          # the wooden bridge: middle and direction
def prepare():
    """level ground for the houses, the lane, the zigzag path up the right bank"""
    for x, y, a, w, l, st in VIL: LEV.append((x, y, .5 * math.hypot(w, l) * KV * .95, .5 * math.hypot(w, l) * KV + .028, float(base(np.array([x]), np.array([y]))[0]) + .001))
    LEV.append((*HUT, .052, .10, -.060)); LEV.append((*HUT2, .040, .085, float(base(np.array([HUT2[0]]), np.array([HUT2[1]]))[0]))); e0, e1 = BR[0] - BR[1] * .060, BR[0] + BR[1] * .060; zb = float(water(BR[0][1])) + .020
    def way(P, n, sm, ends=None):
        P = spline(P, n); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.arange(0, L[-1], .002); P = np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], 1); z = height(P[:, 0], P[:, 1]); w = np.exp(-.5 * (np.arange(-3 * sm, 3 * sm + 1) / sm) ** 2); w /= w.sum(); z = np.convolve(np.pad(z, 3 * sm, mode="edge"), w, "valid")
        if ends: q = S(0, .06, t); z = ends[0] * (1 - q) + z * q
        return np.column_stack([P, z])
    PATHS.append((way([e0, (-.115, -.322), (-.160, -.262), (-.150, -.215), (-.070, -.215), (-.045, -.165), (-.048, -.112)], 10, 12, (zb,)), .0060)); Y = lambda y, e: (float(np.interp(y, AX[::-1, 1], AX[::-1, 0]) + wid(y) + e), y); Z = [e1, (.10, -.375), (.20, -.300), (.29, -.265)]
    Z += [Y(-.205, .012), Y(-.115, .020), Y(-.020, .045), Y(-.025, .062), Y(-.115, .082), Y(-.185, .094), Y(-.180, .112), Y(-.100, .136), Y(-.015, .156), Y(-.018, .172), Y(-.090, .196), Y(-.160, .206), Y(-.150, .224), HUT]; PATHS.append((way(Z, 14, 14, (zb,)), .0055))
prepare()
_h1 = lambda a, b=0: _h(np.asarray(a).astype(np.int64), np.asarray(b).astype(np.int64) + 0 * np.asarray(a).astype(np.int64), 0 * np.asarray(a).astype(np.int64) + 5) * .5 + .5
def bed(V): return (V[..., 2] + .20 * V[..., 0] - .10 * V[..., 1] + .010 * vn(V, 7, 51, 2)) / .037
def strata(V):
    """how far the rock stands out: beds of different hardness, broken into blocks, with cracks between"""
    b = bed(V); l = np.floor(b); f = b - l; cs = .020 + .060 * _h1(l, 7); c = (V[..., 0] * .85 - V[..., 1] * .55 + .008 * vn(V, 30, 52, 2)) / cs + _h1(l, 3) * 9; ci = np.floor(c); fc = c - ci; hard = _h1(l, 1); o = .016 * hard + .011 * _h1(l * 131 + ci, 2) - .010 * f * (1 - hard)
    A = .42 + .58 * S(-.22, .30, vn(V, 4.2, 57, 2)); o = o * A
    return o - .006 * A * np.exp(-(np.minimum(f, 1 - f) / .07) ** 2) - .008 * np.exp(-(np.minimum(fc, 1 - fc) * cs / .0022) ** 2) + .024 * vn(V, 7, 53, 2) + .009 * vn(V, 22, 58, 3) + .003 * vn(V, 70, 54, 2)
def terrain(c, M):
    """the two big meshes are kept on disk under a name made from their own source text"""
    import hashlib, os; src = open(__file__, encoding="utf8").read(); key_ = hashlib.md5((src[:src.index("def viaduct(c, M):")] + open(os.path.dirname(os.path.abspath(__file__)) + "/tl.py", encoding="utf8").read()).encode()).hexdigest()[:10]; f = f"/root/work/christmas/w_train/tex/land_{key_}.npz"
    if not os.path.exists(f): np.savez(f[:-4] + "_part.npz", **_terrain()); os.replace(f[:-4] + "_part.npz", f)
    q = np.load(f); quads("land", q["V"], q["F"], c, M["land"]).data.attributes.new("bank", "FLOAT", "POINT").data.foreach_set("value", q["bank"]); o = quads("packed snow", q["V2"], q["F2"], c, M["cut"])
    for n_ in ("dep", "wet"): o.data.attributes.new(n_, "FLOAT", "POINT").data.foreach_set("value", q[n_])
def _terrain():
    na, nd, nm = 1560, 460, 640; c0 = np.array([.04, -.16]); ph = np.linspace(0, 2 * np.pi, na, endpoint=False); ux, uy = np.cos(ph), np.sin(ph); bq = c0[0] * ux + c0[1] * uy; tm = -bq + np.sqrt(bq * bq - (c0 @ c0) + .781 ** 2); q = np.linspace(0, 1, nd); T_ = tm[:, None] * q; X, Y = c0[0] + ux[:, None] * T_, c0[1] + uy[:, None] * T_; Z = par(height, X, Y)
    al = np.concatenate([np.zeros((na, 1)), np.cumsum(np.hypot(np.diff(T_, axis=1), np.diff(Z, axis=1) * .9), 1)], 1); lg = al[:, -1]; lg = np.convolve(np.pad(lg, 10, mode="wrap"), np.ones(21) / 21, "valid"); u = np.linspace(0, 1, nm); T2 = np.stack([np.interp(u * al[i, -1], al[i], T_[i]) for i in range(na)]); Z2 = np.stack([np.interp(T2[i], T_[i], Z[i]) for i in range(na)]); V = np.stack([c0[0] + ux[:, None] * T2, c0[1] + uy[:, None] * T2, Z2], -1)
    gt = np.gradient(Z, axis=1) / np.maximum(np.gradient(T_, axis=1), 1e-6); gp = (np.roll(Z, -1, 0) - np.roll(Z, 1, 0)) / (4 * np.pi / na) / np.maximum(T_, .02); gx = ux[:, None] * gt - uy[:, None] * gp; gy = uy[:, None] * gt + ux[:, None] * gp; gx, gy = (np.stack([np.interp(T2[i], T_[i], g[i]) for i in range(na)]) for g in (gx, gy)); gl = np.hypot(gx, gy)
    box1 = lambda a, n: np.diff(np.cumsum(np.pad(np.pad(a, ((0, 0), (n, n)), mode="edge"), ((0, 0), (1, 0))), 1), axis=1)[:, n:-n] if n == 0 else (lambda q: (q[:, 2 * n + 1:] - q[:, :-2 * n - 1]) / (2 * n + 1))(np.cumsum(np.pad(np.pad(a, ((0, 0), (n, n)), mode="edge"), ((0, 0), (1, 0))), 1)); boxp = lambda a, n: (lambda q: (q[2 * n + 1:] - q[:-2 * n - 1]) / (2 * n + 1))(np.cumsum(np.pad(np.pad(a, ((n, n), (0, 0)), mode="wrap"), ((1, 0), (0, 0))), 0)); sm = lambda a: box1(a, 4); gx, gy = (np.clip(g, -4, 4) for g in (gx, gy)); gx, gy = (boxp(boxp(box1(box1(g, 14), 14), 14), 14) for g in (gx, gy)); gn = np.hypot(gx, gy) + 1e-6
    dr, sr, _ = rail_near(V[..., 0], V[..., 1]); st = S(.65, 1.5, sm(gl)) * np.where(sr < .10, S(.055, .095, dr), 1.0); dp = np.full(st.shape, 1.0)
    for P, hw_ in PATHS: X_, Y_ = V[..., 0].ravel(), V[..., 1].ravel(); m = np.nonzero((X_ > P[:, 0].min() - .03) & (X_ < P[:, 0].max() + .03) & (Y_ > P[:, 1].min() - .03) & (Y_ < P[:, 1].max() + .03))[0]; w = np.ones(len(X_)); Pm = P[::3]; w[m] = np.concatenate([S(hw_ * 1.3, hw_ * 3.2, np.sqrt(((X_[a, None] - Pm[None, :, 0]) ** 2 + (Y_[a, None] - Pm[None, :, 1]) ** 2).min(1))) for a in np.array_split(m, max(1, len(m) // 40000))]) if len(m) else 1; dp = dp * w.reshape(dp.shape)
    fd = V[..., :2] - FALL[0]; la = fd @ np.array([FALL[1][1], -FALL[1][0]]); up_ = fd @ FALL[1]; dp *= 1 - S(.060, .035, np.abs(la)) * (up_ > -.03) * (up_ < .22); bank = S(.20, .30, V[..., 0]) * S(.16, .04, V[..., 1]); am = st * dp * (1 - .45 * bank) * par(strata, V); V[..., 0] -= gx / gn * am; V[..., 1] -= gy / gn * am; V[..., 2] += (1 - st) * .0012 * vn(V, 90, 55, 2)
    R3 = np.linalg.norm(V, axis=-1); i, j = np.meshgrid(np.arange(na), np.arange(nm - 1), indexing="ij"); a = i * nm + j; b = ((i + 1) % na) * nm + j; F = np.stack([a, a + 1, b + 1, b], -1).reshape(-1, 4); W = V.reshape(-1, 3); r3 = R3.ravel(); ok = (r3[F] < RG).any(1); W = W * np.minimum(1, RG / r3)[:, None]; C = W[F].mean(1); al = (C[:, 0] - P0[0]) * np.cos(H0) + (C[:, 1] - P0[1]) * np.sin(H0); la = -(C[:, 0] - P0[0]) * np.sin(H0) + (C[:, 1] - P0[1]) * np.cos(H0)
    ok &= ~((al > -.12) & (al < .03) & (np.abs(la) < .044) & (C[:, 2] > ZR - .010) & (C[:, 2] < ZR + .30)); F = F[ok]; us = np.zeros(len(W), bool); us[F] = True; ix = np.cumsum(us) - 1; O = dict(bank=bank.ravel()[us].astype(np.float32), V=W[us].astype(np.float32), F=ix[F].astype(np.int32))
    # what lies behind the glass under the ground: packed snow, ice, stones
    nf, ne = 1300, 420; ph = np.linspace(0, 2 * np.pi, nf, endpoint=False); E = np.linspace(-np.pi / 2 + .002, .32, ne); D = np.stack([np.outer(np.cos(E), np.cos(ph)), np.outer(np.cos(E), np.sin(ph)), np.outer(np.sin(E), np.ones(nf))], -1); P = D * RG; g = par(height, P[..., 0], P[..., 1]); rd, _ = river(P[..., 0], P[..., 1]); g = np.where((rd < rw(P[..., 1]) + .003) & (P[..., 1] < 0), np.maximum(g, water(P[..., 1]) + .0015), g); dep = g - P[..., 2]; wet = S(rw(P[..., 1]) + .010, rw(P[..., 1]) - .002, rd)
    r = RG - .0006 - (.007 * vn(P, 16, 7, 3) + .005 * np.abs(vn(P, 34, 8, 2)) + .002) * S(.012, .05, dep); i, j = np.meshgrid(np.arange(ne - 1), np.arange(nf), indexing="ij"); a = i * nf + j; b = i * nf + (j + 1) % nf; F = np.stack([a, b, b + nf, a + nf], -1).reshape(-1, 4); ok = (dep.ravel()[F] > 0).any(1); F = F[ok]; us = np.zeros(ne * nf, bool); us[F] = True; ix = np.cumsum(us) - 1; O.update(V2=(D * r[..., None]).reshape(-1, 3)[us].astype(np.float32), F2=ix[F].astype(np.int32), dep=dep.ravel()[us].astype(np.float32), wet=wet.ravel()[us].astype(np.float32)); return O
nrm = lambda v: np.array(v, float) / np.linalg.norm(v)
def viaduct(c, M):
    r = np.random.default_rng(7); C, D, R_, T = [], [], [], []; sa, n, L, hw, pw = SA, NB, LB, .038, .034; rad = (L - pw) / 2; zc = ZR - .050 - rad; top = ZR - .012; piers = [sa + i * L for i in range(n + 1)]; feet = []; SE = float(_s[np.nonzero((np.hypot(_x, _y) > .752) & (_s > .5))[0][0]]) if (np.hypot(_x, _y) > .752)[_s > .5].any() else 1.5
    def st(s, lat, z, ds, dl, dz, tilt=0.0, j=.0007, ya=0.0): C.append(pos(s, lat + r.normal(0, j), z - ZR)); D.append((ds, dl, dz)); a = head(s) + ya; R_.append(Rz(np.array(a)) @ Ry(np.array(tilt + r.normal(0, .012)))); T.append(np.clip(r.normal(.5, .22), 0, 1))
    for i in range(n):
        m = sa + (i + .5) * L
        for a in np.linspace(-np.pi / 2, np.pi / 2, 19)[:]:
            for k, lat in enumerate(np.linspace(-hw + .006, hw - .006, 5)): p = k in (0, 4); th = .0135 + .0025 * p * (abs(a) < .05); st(m + np.sin(a) * (rad + th / 2), lat + (np.sign(lat) * .0018 if p else 0), zc + np.cos(a) * (rad + th / 2), rad * np.pi / 18.6, .0158 if not p else .0165, th, a, .0004)
        for q in np.linspace(-L / 2, L / 2, 41): lo = zc + np.sqrt(max((rad + .010) ** 2 - q * q, 0)) if abs(q) < rad + .010 else zc - .004; st(m + q, 0, (lo + top) / 2, .0042, 2 * hw - .0035, top - lo, j=0)
    for z in np.arange(top - .0045, zc - .002, -.0088):
        for sgn in (-1, 1):
            s = sa - pw / 2 - r.uniform(0, .01)
            while s < sa + n * L + pw / 2:
                l = r.uniform(.010, .021); q = (s + l / 2 - sa) % L - L / 2
                if s + l / 2 < sa or s + l / 2 > sa + n * L or np.hypot(q, z - zc) > rad + .0165: st(s + l / 2, sgn * (hw - .004), z, l * .97, .011, .0086, 0, .0005)
                s += l
    for i, s in enumerate(piers):
        g = min(hz(*pos(s, l)[:2]) for l in (-.05, 0, .05)) - .03; z = zc - .004; a, b = pw / 2, hw
        for k in range(2): st(s, 0, zc - .001 - k * .0046, pw + .008 - .003 * k, 2 * hw + .008 - .003 * k, .0042, j=0)
        while z > g:
            d = zc - z; a, b = pw / 2 + .030 * d + (.004 if d > .33 else 0), hw + .055 * d + (.005 if d > .33 else 0); h = .0098; st(s, 0, z - h / 2, 2 * a - .0024, 2 * b - .0024, h * 1.02, j=0); off = r.uniform(0, 1)
            for sg in (-1, 1):
                m = max(2, round(2 * a / .0165)); e = np.sort(np.concatenate([[-a], np.linspace(-a, a, m + 1)[1:-1] + r.normal(0, .0018, m - 1), [a]])); [st(s + (p + q) / 2, sg * (b - .004), z - h / 2, (q - p) * .97, .010, h * .975, 0, .0005) for p, q in zip(e[:-1], e[1:])]
                m = max(3, round(2 * b / .017)); e = np.sort(np.concatenate([[-b], np.linspace(-b, b, m + 1)[1:-1] + r.normal(0, .002, m - 1), [b]])); [st(s + sg * (a - .004), (p + q) / 2, z - h / 2, .010, (q - p) * .97, h * .975, 0, .0005) for p, q in zip(e[:-1], e[1:])]
            z -= h
        if np.linalg.norm(pos(s, 0, g + .04 - ZR)) < .74: feet.append((s, a, b, g + .03))
    sl = np.arange(sa - pw / 2, sa + n * L + pw / 2, .0125)
    for s in sl:
        for sg in (-1, 1): st(s, sg * (hw + .0035), ZR - .0085, .0119, .013, .0065); st(s, sg * (hw + .001), ZR - .0148, .0055, .008, .0050)
    C, D, R_, T = np.array(C), np.array(D), np.array(R_), np.array(T); ok = np.linalg.norm(C, axis=1) < np.where(D[:, 1] > .05, .800, .7835); C, D, R_, T = C[ok], D[ok], R_[ok], T[ok]; g = G(); g.boxes(C, D, R_, .0007, 0, T); g.V = [v * np.minimum(1, .7828 / np.maximum(np.linalg.norm(v, axis=1), 1e-6))[:, None] for v in g.V]      # ground flat where the glass cuts them
    # portal of the tunnel
    def pt(a, b, z): return np.array([P0[0] + np.cos(H0) * a - np.sin(H0) * b, P0[1] + np.sin(H0) * a + np.cos(H0) * b, z])
    Rp = Rz(np.array(H0)); w, sp = .041, ZR + .040; CC, DD, RR, TT = [], [], [], []
    for a in np.linspace(-np.pi / 2, np.pi / 2, 17): CC.append(pt(.006, np.sin(a) * (w + .007), sp + np.cos(a) * (w + .007))); DD.append((.026, .0085, .015)); RR.append(Rp @ Rx(np.array(-a))); TT.append(r.random())
    for z in np.arange(ZR - .045, ZR + .118, .0092):
        b = -.088
        while b < .088:
            l = r.uniform(.011, .021); q = b + l / 2; b += l
            if (z < sp and abs(q) > w + .006) or (z >= sp and np.hypot(q, z - sp) > w + .016): CC.append(pt(.0, q, z)); DD.append((.022, l * .96, .0088)); RR.append(Rp); TT.append(r.random())
    for b in np.linspace(-.088, .088, 14): CC.append(pt(.002, b, ZR + .124)); DD.append((.030, .0134, .008)); RR.append(Rp); TT.append(r.random())
    g.boxes(CC, DD, np.array(RR), .0011, 0, np.array(TT)); g.box(pt(.013, 0, sp + w + .016), (.018, .013, .020), 0, R=Rp, b=.002); g.obj("viaduct stone", c, [M["stone"]], 1)
    G2 = G(); g = G(); t = np.linspace(-np.pi / 2 - .9, np.pi / 2 + .9, 24); X = np.stack([np.stack([pt(a, np.sin(q) * (w + .002), sp + np.cos(q) * (w + .002)) for q in t]) for a in (-.004, -.10, -.20)]); g.grid(X, 0); g.grid(X, 0, flip=True); g.box(pt(-.20, 0, ZR + .04), (.004, .11, .16), 0, R=Rp); g.obj("tunnel", c, [M["dark"]], 1)
    # snow on every ledge: cornice, imposts, portal
    def strip(g, s0, s1, lat, z, w, h, seed): s = np.arange(s0, min(s1, SE), .0022); v = np.linspace(-1, 1, 9); Sg, Vg = np.meshgrid(s, v, indexing="ij"); nn = vn(np.stack([Sg * 60, Vg * .8, 0 * Sg + seed], -1), 1, seed, 3); e = np.sqrt(np.clip(1 - np.abs(Vg) ** 2.6, 0, 1)); P = pos(Sg.ravel(), (lat + Vg * w * (1 + .30 * nn)).ravel()).reshape(*Sg.shape, 3); P[..., 2] = z + h * e * (1 + .7 * nn) - .0008; g.grid(P, 0, flip=True)
    g = G()
    for sg in (-1, 1): strip(g, sa - pw / 2, sa + n * L + pw / 2, sg * (hw + .0045), ZR - .005, .0062, .0052, 3 + sg)
    for i, s in enumerate(piers):
        for sg in (-1, 1):
            nn = r.normal(0, .15, 6); g.ell(pos(s, sg * (hw + .0005), zc + .001 - ZR), (pw / 2 + .003, .0045, .0035), 0, Rz(head(s)), nz=.35, seed=i)
    for s, a, b, zg in feet:                      # footings: a stepped plinth deep in snow
        R = Rz(np.array(float(head(s)))); h = max(hz(*pos(s, l)[:2]) for l in (-.06, 0, .06)); f = math.cos(0); gs = G2; gs.boxes([pos(s, 0, h + .004 - ZR), pos(s, 0, h + .012 - ZR)], [(2 * a + .016, 2 * b + .016, .012), (2 * a + .008, 2 * b + .008, .008)], np.stack([R, R]), .0015, 0, [.4, .6])
        for sx, sy, lx_, ly_ in ((1, 0, .005, b + .008), (-1, 0, .005, b + .008), (0, 1, a + .008, .005), (0, -1, a + .008, .005)): g.ell(pos(s, sy * (b + .004), h + .0155 - ZR) + R @ np.array([sx * (a + .004), 0, 0]), (lx_, ly_, .0045), 0, R, nz=.35, seed=int(s * 99) + sx + 2 * sy)
        for q in range(9): t = q / 9 * 6.283 + r.normal(0, .2); g.ell(pos(s, math.sin(t) * (b + .016), h + .001 - ZR) + R @ np.array([math.cos(t) * (a + .016), 0, 0]), (r.uniform(.010, .020), r.uniform(.010, .020), r.uniform(.006, .013)), 0, R, nz=.4, seed=q)
    b = np.linspace(-.095, .095, 50); X = np.stack([np.stack([pt(.002 + q * .017, bb, ZR + .1275 + .012 * math.sqrt(max(0, 1 - abs(q) ** 2.5)) * (1 + .5 * float(vn(np.array([[bb * 40, q, 0]]), 1, 4)[0]))) for bb in b]) for q in np.linspace(-1, 1, 9)]); g.grid(X, 0); G2.obj("footings", c, [M["stone"]], 1)
    gi = G()                                       # icicles under the arches and the cornice
    for i in range(n):
        m = sa + (i + .5) * L
        for sg in (-1, 1):
            for a in np.concatenate([r.normal(0, .42, 26), r.uniform(-1.1, 1.1, 8)]): p = pos(m + math.sin(a) * (rad - .0008), sg * (hw - r.uniform(-.001, .007)), zc + math.cos(a) * (rad + .001) - ZR); l = r.gamma(2.2, .0062) * (1.1 - .5 * abs(a)); (np.linalg.norm(p) < .765) and gi.lathe([(.0017, .0015), (.0013, -l * .3), (.0008, -l * .7), (.0001, -l)], p, "z", 0, 6)
            for s_ in r.uniform(m - L / 2, m + L / 2, 16): p = pos(s_, sg * (hw + .0085), -.0115); l = r.gamma(2.0, .0030); (np.linalg.norm(p) < .765) and gi.lathe([(.0010, .0005), (.0007, -l * .4), (.0001, -l)], p, "z", 0, 5)
    gi.obj("icicles", c, [M["ice"]], 1)
    # snow bed on the deck, rails out of it
    s = np.arange(-.02, SE, .0021); v = np.linspace(-hw - .001, hw + .001, 45); Sg, Vg = np.meshgrid(s, v, indexing="ij"); nn = vn(np.stack([Sg, Vg, 0 * Sg], -1), 95, 5, 4); dr = np.abs(np.abs(Vg) - .0142); z = -.0040 + .0022 * nn + .0035 * S(.017, .030, np.abs(Vg)) - .0022 * S(.0042, .0015, dr) + .0008 * np.sin(Sg / .0118 * 2 * np.pi) * (np.abs(Vg) < .022); P = pos(Sg.ravel(), Vg.ravel(), z.ravel()).reshape(*Sg.shape, 3); g.grid(P, 0, flip=True); g.obj("viaduct snow", c, [M["snow"]], 1)
    g = G()
    for lat in (-.0142, .0142):
        pr = [(-.00065, -.004), (-.00065, 0), (.00065, 0), (.00065, -.004)]; P = np.stack([pos(s, lat + a, b) for a, b in pr], 1); g.grid(P, 0, False, flip=True)
    # iron railing, as far as the glass
    n = (SE - sa) / L
    for sg in (-1, 1):
        for h, q in ((.0205, .0008), (.0125, .0006)): g.tube(pos(np.arange(sa, sa + n * L, .01), sg * (hw + .0045), h), q, 1, 6)
        ss = np.arange(sa, sa + n * L, .0241); g.boxes(pos(ss, sg * (hw + .0045), .0085), (.0013, .0013, .025), Rz(head(ss)), .0003, 1)
    g.obj("rails and railing", c, [M["steel"], M["soot"]], 1); g = G(); ss = np.arange(sa, sa + n * L, .0241); [g.boxes(pos(ss, sg * (hw + .0045), .0215), (.003, .003, .0022), Rz(head(ss)), .0009, 0) for sg in (-1, 1)]; g.obj("caps on the railing", c, [M["snow"]], 1)
    # telegraph
    g = G(); tops = []; ps = [.055 + L * k for k in range(0, 9)] 
    for k, s in enumerate(ps):
        b = pos(s, .049 if s < 9 else .060, -.02); lean = r.normal(0, .03, 2); t = b + np.array([lean[0] * .13, lean[1] * .13, .135]); g.tube([b, (b + t) / 2, t], [.0021, .0018, .0014], 0, 8); R = Rz(np.array(head(s) + np.pi / 2)); pins = []
        for q, zz in ((.036, -.010), (.028, -.021)): g.box(t + np.array([0, 0, zz]), (q, .0018, .0018), 0, R=R, b=.0004); g.box(t + np.array([0, 0, zz + .0018]), (q, .0024, .0014), 1, R=R, b=.0006); [pins.append(t + R @ np.array([d * q * .45, 0, zz + .003])) for d in (-1, 1)]
        for p in pins: g.lathe([(.0001, 0), (.0011, .0004), (.0008, .0016), (.0011, .0022), (.0001, .0034)], p, "z", 2, 8)
        g.ell(t, (.0026, .0026, .0022), 1); tops.append(pins)
    for a, b in zip(tops[:-1], tops[1:]):
        for p, q in zip(a, b): u = np.linspace(0, 1, 16)[:, None]; w_ = p + (q - p) * u; w_[:, 2] -= .010 * 4 * (u * (1 - u))[:, 0]; g.tube(w_, .00035, 2, 4)
    g.obj("telegraph", c, [M["wood"], M["snow"], M["cream"]], 1)
def fir(seed, c, M):
    r = np.random.default_rng(seed); g = G(); g.tube([(0, 0, -.06), (r.normal(0, .006), r.normal(0, .006), .5), (0, 0, 1.0)], [.018, .011, .002], 2, 8); wd = r.uniform(.17, .24); nl = 19; gap = r.uniform(0, 6.3)
    for l in range(nl):
        z = .07 + .90 * (l / (nl - 1)) ** .92; R0 = wd * (1 - z) ** .80 + .012; nb = int(9 - 4 * z); a0 = l * 2.4
        for b in range(nb):
            a = a0 + b * 2 * np.pi / nb + r.normal(0, .16); R = R0 * r.uniform(.72, 1.14); 
            if np.cos(a - gap) > .8 and z < .4: R *= .75
            u = np.linspace(0, 1, 8); dr = r.uniform(.30, .55) * (1 - .55 * z); x = R * u; zz = z + (.10 * u - dr * u ** 1.5 + .16 * u ** 3.2) * R; ca, sa = np.cos(a), np.sin(a); ax = np.stack([x * ca, x * sa, zz], 1); sd = np.array([-sa, ca, 0]); V = []; F = []
            nt = 9
            for k in range(nt):                    # twigs left and right, each a narrow folded leaf of needles
                q = (k + .8) / nt; p = np.array([np.interp(q, u, ax[:, i]) for i in range(3)]); ln = R * (.52 * (1 - q) ** .6 + .10) * r.uniform(.8, 1.2); w = .20 * R / nt * 2.6 + .003
                for s in (-1, 1): e = p + ln * (sd * s * .84 + np.array([ca, sa, 0]) * .55) + np.array([0, 0, -ln * r.uniform(.12, .34)]); m = (p + e) / 2 + np.array([0, 0, ln * .06]); o = np.array([ca, sa, 0]) * w; n = len(V); V += [p, m + o + (0, 0, -w * .5), e, m - o + (0, 0, -w * .5), m + (0, 0, w * .25)]; F += [(n, n + 1, n + 4), (n + 1, n + 2, n + 4), (n + 2, n + 3, n + 4), (n + 3, n, n + 4)]
            g.add(V, F, 0, False); t = r.uniform(.10, .30); v = np.linspace(-1, 1, 5); up = np.linspace(t, 1.0, 7); wu = R * .30 * np.sqrt(np.clip(1 - ((up - .55) / .56) ** 2, 0.02, 1)) * r.uniform(.8, 1.25); X = np.stack([np.stack([np.interp(q, u, ax[:, i]) for i in range(3)]) + np.outer(v * w, sd) + np.outer(np.sqrt(1 - .96 * v * v) * (.030 * R + .006) - np.abs(v) * w * .32, (0, 0, 1)) for q, w in zip(up, wu)]); X[..., 2] += r.normal(0, .0022, X.shape[:2]); g.grid(X, 1, True, flip=False)
    g.ell((0, 0, .99), (.010, .010, .028), 1, nz=.3, seed=seed); return g.obj(f"fir {seed:02d}", c, [M["needles"], M["firsnow"], M["wood"]], 1)
def house(g, p, yaw, k, r, w=6.0, l=8.0, h=3.4, storeys=1, wall=0, lit=.6, chim=True):
    """k = globe metres per metre here. materials: 0 plaster/wood, 1 snow, 2 window, 3 dark"""
    R = Rz(np.array(yaw)); q = lambda a: np.asarray(p) + (np.atleast_2d(a) * k) @ R.T; H = h * storeys; B = lambda C, D, m, b=.03, a=0.5: g.boxes(q(C), np.asarray(D) * k, R, b * k, m, a); rf = w * .52
    B([(0, 0, H / 2 - 1)], (w, l, H + 2), wall, .06, r.random()); B([(0, 0, .1)], (w + .3, l + .3, .8), 3)
    for s in (-1, 1): a = math.atan2(rf, w / 2 + .5); Lr = math.hypot(rf, w / 2 + .7); C = q([(s * (w / 4 + .22), 0, H + rf / 2 - .05)]); Rr = R @ Ry(np.array(s * a)); g.boxes(C, np.array([Lr, l + 1.2, .16]) * k, Rr, .03 * k, 3); g.boxes(q([(s * (w / 4 + .24), 0, H + rf / 2 + .22)]), np.array([Lr * .99, l + 1.25, .42]) * k, Rr, .19 * k, 1)
    for s in (-1, 1): g.add(q([(-w / 2, s * l / 2, H), (w / 2, s * l / 2, H), (0, s * l / 2, H + rf)]), [(0, 1, 2), (2, 1, 0)], wall, False, .5)
    for f in range(storeys):
        for s in (-1, 1):
            for y in np.arange(-l / 2 + 1.4, l / 2 - .8, 2.1): on = r.random() < lit; B([(s * (w / 2 + .02), y, f * h + 1.8)], (.06, .85, 1.15), 2 if on else 3, .01, r.random()); B([(s * (w / 2 + .05), y, f * h + 1.16)], (.22, 1.1, .12), 1, .03); B([(s * (w / 2 + .05), y + d * .62, f * h + 1.8) for d in (-1, 1)], (.06, .34, 1.2), 3, .01)
            for x in (-w / 4, w / 4): on = r.random() < lit; B([(x, s * (l / 2 + .02), f * h + 1.8)], (.85, .06, 1.15), 2 if on else 3, .01, r.random()); B([(x, s * (l / 2 + .05), f * h + 1.16)], (1.1, .22, .12), 1, .03)
    if chim: B([(w * .18, l * .2, H + rf + .3)], (.7, .7, 1.9), wall, .04); B([(w * .18, l * .2, H + rf + 1.3)], (.8, .8, .3), 1, .1)
def church(g, p, yaw, k, r, spire=9.0):
    house(g, p, yaw, k, r, 5.0, 9.0, 4.2, 1, 0, .9, False); R = Rz(np.array(yaw)); q = lambda a: np.asarray(p) + (np.atleast_2d(a) * k) @ R.T; g.boxes(q([(0, -5.2, 3.6)]), np.array([2.8, 2.8, 9.4]) * k, R, .05 * k, 0); g.boxes(q([(0, -6.62, 6.6), (1.42, -5.2, 6.6), (-1.42, -5.2, 6.6)]), np.array([.8, .8, 1.3]) * k * np.array([[1, .06, 1], [.06, 1, 1], [.06, 1, 1]]), R, .01 * k, 2, .9); g.boxes(q([(0, -6.63, .9)]), np.array([1.1, .06, 2.0]) * k, R, .01 * k, 3)
    t = np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8; [g.lathe([(2.15 * k, 0), (1.5 * k, 1.0 * k), (.9 * k, 3.2 * k), (.35 * k, 6 * k), (.02 * k, spire * k)], q([(0, -5.2, 8.2)])[0], "z", 1, 8, smooth=False)]; g.tube(q([(0, -5.2, 8.0 + spire), (0, -5.2, 9.9 + spire)]), .07 * k, 3, 6); g.boxes(q([(0, -5.2, 9.3 + spire)]), np.array([.9, .1, .1]) * k, R, .02 * k, 3)
def sky(path):
    """painted once: a real panorama of far mountains (a height field walked outward from the middle), stars, thin cloud, a moon"""
    w, h = 4096, 2048; im = np.zeros((h, w, 4), np.float32); im[..., 3] = 1; th = (np.arange(w) + .5) / w * 2 * np.pi - np.pi; el = ((np.arange(h) + .5) / h - .5) * np.pi; r = np.random.default_rng(12)
    g = np.clip(el / (np.pi / 2), 0, 1)[:, None]; col = np.array([.0014, .0028, .0085]) + np.exp(-g * 6.5)[..., None] * np.array([.022, .040, .078]); im[..., :3] = np.broadcast_to(col, (h, w, 3))
    lo = slice(0, h, 2), slice(0, w, 2); T, E = np.meshgrid(th, el); up = lambda a: np.kron(a, np.ones((2, 2), np.float32)); mt, me_ = np.radians(-27), np.radians(31); dm = np.arccos(np.clip(np.sin(E) * np.sin(me_) + np.cos(E) * np.cos(me_) * np.cos(T - mt), -1, 1)).astype(np.float32); zz = np.maximum(np.sin(E[lo]), .06); cl = up(np.clip(vn(np.stack([np.sin(T[lo]) * np.cos(E[lo]) / zz * .55, np.cos(T[lo]) * np.cos(E[lo]) / zz * 1.1, 0 * zz], -1), 1.1, 5, 6) * 1.5 - .05, 0, 1).astype(np.float32)); im[..., :3] += (cl * (.10 + 1.3 * np.exp(-dm / .26)))[..., None] * np.array([.024, .034, .055]) * S(.05, .4, E)[..., None]
    n = 3000; u = r.random(n); e = np.arcsin(r.uniform(.08, 1, n)); ix = (u * w).astype(int); iy = ((e / np.pi + .5) * h).astype(int); br = r.pareto(1.5, n).clip(0, 7) * .045 + .02; tint = np.array([.8, .9, 1.0]) + r.uniform(-.2, .2, (n, 1)) * np.array([-1, 0, 1])
    for dx, dy, q in ((0, 0, 1), (1, 0, .35), (-1, 0, .35), (0, 1, .35), (0, -1, .35)): im[np.clip(iy + dy, 0, h - 1), (ix + dx) % w, :3] += (br * q)[:, None] * tint * (1 - cl[np.clip(iy, 0, h - 1), ix])[:, None]
    im[..., :3] += (np.exp(-dm / .04) * .10 + np.exp(-dm / .20) * .020)[..., None] * np.array([.75, .88, 1.0]); disc = S(.0290, .0275, dm); mar = vn(np.stack([T * 60, E * 60, 0 * T], -1)[(dm < .035)], .6, 3, 4); tmp = np.ones_like(dm); tmp[dm < .035] = 1 + .55 * mar; im[..., :3] += (disc * tmp * 2.6)[..., None] * np.array([1.0, .97, .90])
    dd = np.geomspace(7.0, 90, 700); TT, DD = np.meshgrid(th[::2], dd); X, Y = DD * np.sin(TT), DD * np.cos(TT); Q = np.stack([X, Y, 0 * X], -1); wp = np.stack([vn(Q, .05, 3, 3), vn(Q, .05, 4, 3), 0 * X], -1) * 5.0; rg = np.zeros(X.shape); amp = 1.0; f = .034; pr = 1.0
    for o in range(7): v = (1 - np.abs(vn(Q + wp, f, 20 + o, 2)) * 1.9).clip(0) ** 2; rg += v * amp * pr; pr = np.clip(v * 1.4, 0, 1); amp *= .43; f *= 2.05
    gap = 1 - .72 * np.exp(-((TT - .22) / .20) ** 2) * S(40, 10, DD); H = rg * (1.2 + 11.0 * S(8, 48, DD)) * gap - 2.0; kw = np.exp(-.5 * (np.arange(-24, 25) / 8.0) ** 2); kw /= kw.sum(); H = np.stack([np.convolve(np.pad(q, 24, mode="wrap"), kw, "valid") for q in H]); dHd = np.gradient(H, axis=0) / np.gradient(DD, axis=0); dHt = np.gradient(H, axis=1) / (DD * (th[2] - th[0])); nn = np.sqrt(1 + dHd ** 2 + dHt ** 2); lt = nrm((-.78, -.30, .50)); lr = lt[0] * np.sin(TT) + lt[1] * np.cos(TT); ltg = lt[0] * np.cos(TT) - lt[1] * np.sin(TT); sh = np.clip((-dHd * lr - dHt * ltg + lt[2]) / nn, 0, 1)
    snow = S(.52, .70, 1 / nn + .16 * vn(Q, 1.7, 9, 3)); alb = .16 + .84 * snow; hc = np.array([.026, .046, .088]); C = (alb * (.020 + .52 * sh ** 1.15))[..., None] * np.array([.66, .82, 1.0]); fz = (1 - np.exp(-DD / 85))[..., None]; C = C * (1 - fz) + hc * fz; low = S(1.0, -2.5, H)[..., None] * S(8, 40, DD)[..., None]; C = C * (1 - .8 * low) + hc * 1.15 * .8 * low
    e = np.arctan2(H, DD); cm = np.maximum.accumulate(e, 0)
    for c in range(w // 2): k = np.searchsorted(cm[:, c], el); m = k < len(dd); im[m, 2 * c, :3] = C[k[m], c]; im[m, min(2 * c + 1, w - 1), :3] = C[k[m], c]
    b = bpy.data.images.new("train sky", w, h, float_buffer=True, alpha=False); b.pixels.foreach_set(im.ravel().astype(np.float32)); q = bpy.context.scene.render.image_settings; q.file_format = "OPEN_EXR"; q.color_mode = "RGB"; q.color_depth = "16"; q.exr_codec = "ZIP"; b.save_render(path, scene=bpy.context.scene); q.file_format = "PNG"; bpy.data.images.remove(b); return path
