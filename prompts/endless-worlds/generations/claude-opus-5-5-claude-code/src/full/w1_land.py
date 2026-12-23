"""World 1 helper: the canyon. One turn of the spiral is built once; every other turn is the same land at half or twice the size.
Place = (n, u, a): n = turn, u = metres along the spiral (0..LU per turn), a = metres outward from the terrace lip (0..AU per turn)."""
from w1_kit import *
from w1_geo import _hash
Z0, A_, MET = -.36, .145, .0045          # bottom of the canyon, cliff size, one metre as a fraction of the distance from the centre
CH = A_ / (MET * .3 * 2 ** .9)      # height of the cliff in metres
LN2 = math.log(2); LU, AU = TAU / MET, LN2 / MET      # 1396 m and 154 m
F_Q, F_P, F_C = .690, .800, .822        # quay edge, far bank (towpath), foot of the cliff; the cliff ends at 1
P_ = np.array([.07, .20, .36, .52, .66, .80, .93]); _b = np.r_[(P_[-1] + P_[0] - 1) / 2, (P_[1:] + P_[:-1]) / 2, (P_[-1] + P_[0] + 1) / 2]; J_ = np.diff(_b)   # where the river steps down, and by how much
def rho(n, f, x): return .3 * 2.0 ** (n + f - x)
def gst(x): return (J_ * np.clip((np.asarray(x)[..., None] - P_) / .0011 + .5, 0, 1)).sum(-1)
def floor_(n, x): return Z0 + A_ * 2.0 ** (n - gst(x))
def relief(u, a): return 0.0 * u
def drop(k):      # height of river step k in metres
    g0 = J_[:k].sum(); return A_ * (2 ** -g0 - 2 ** -(g0 + J_[k])) / (MET * rho(0, .745, P_[k]))
def spot(n, u, a, h=0.0):
    """World position, metre size and heading (radial direction) of a place on the terraces."""
    x = np.asarray(u, float) / LU; f = np.asarray(a, float) / AU; n = np.asarray(n, float); r = rho(n, f, x); th = TAU * x
    return np.stack([r * np.cos(th), r * np.sin(th), floor_(n, x) + h * MET * r], -1), MET * r, th

# ---------------------------------------------------------------- the cliff
TS = [-.2, .0, .07, .30, .32, .40, .425, .60, .61, .79, .81, .95, 1.0, 1.3]; RN = [0, .0, .24, .33, .37, .41, .58, .66, .69, .76, .88, .95, 1.0, 1.0]
SITES = []      # dict(x, v, w, h, kind): flattened places for carved fronts; filled below
def raw_disp(x, ts):
    """How far the rock stands out of the mean cliff, in metres."""
    v = ts * CH; g1 = fbm(x * 27, v / 90, 11, 3, 27); g0 = vnoise(x * 9, v / 200, 5, 9); g2 = ridge(vnoise(x * 87 + .6 * g1, v / 70, 23, 87)) ** 5; w = fbm(x * 60, v / 20, 31, 2, 60)
    bx, by = x * 170 + 1.2 * w, v / 5.5 + .8 * vnoise(x * 40, 0 * v, 3, 40); blk = _hash(np.floor(bx).astype(np.int64) % 170, np.floor(by).astype(np.int64), 77); bd = vnoise(x * 50, v / 1.7, 41, 50); b2 = vnoise(x * 140, v / .62, 43, 140)
    amp = np.interp(ts, [-.1, 0, .06, .8, .97, 1.0], [0, .2, 1, .8, .5, .1])
    return amp * (24 * (g1 - .5) + 9 * (g0 - .5) - 7.5 * g2 + 2.2 * (blk - .5) + 1.8 * (bd - .5) + .9 * (b2 - .5) + 1.3 * (fbm(x * 400, v / 3.2, 51, 3, 400) - .5))
def site_mask(x, v):
    for s in SITES:
        du = np.abs((x - s['x'] + .5) % 1 - .5) * LU; e = s.get('soft', 2.5); yield s, (1 - ss(s['w'] / 2, s['w'] / 2 + e, du)) * ss(s['v'] - e, s['v'], v) * (1 - ss(s['v'] + s['h'], s['v'] + s['h'] + e, v))
def disp(x, ts):
    d = raw_disp(x, ts); v = ts * CH
    for s, m in site_mask(x, v): d = d * (1 - m) + s['D'] * m
    return d
def cliff_at(x, ts, out=0.0, n=0):
    """Point on the cliff of turn n, pushed 'out' metres into the canyon. Returns position, metre size, heading."""
    x, ts = np.broadcast_arrays(np.asarray(x, float), np.asarray(ts, float)); f = F_C + (.988 - F_C) * np.interp(ts, TS, RN); mc = MET * rho(0, .9, x); r = rho(0, f, x) - (disp(x, ts) + out) * mc; z = A_ * 2.0 ** (-x) * (1 + ts); k = 2.0 ** np.asarray(n, float); th = TAU * x
    return np.stack([r * np.cos(th) * k, r * np.sin(th) * k, z * k + Z0], -1), mc * k, th
def add_site(x, v, w, h, kind, push=1.0, **kw):
    q = np.linspace(-w / 2, w / 2, 9) / LU; t = np.linspace(v, v + h, 7) / CH; X, T = np.meshgrid(x + q, t); SITES.append(dict(x=x, v=v, w=w, h=h, kind=kind, D=float(np.percentile(raw_disp(X, T), 60)) + push, **kw))
def make_sites():
    rng = np.random.default_rng(404); SITES.clear(); used = []
    def free(x, w): return all(abs((x - a + .5) % 1 - .5) * LU > (w + b) / 2 + 5 for a, b in used) and np.abs((x - P_ + .5) % 1 - .5).min() * LU > w / 2 + 7
    for x in (.155, .30, .445, .735): add_site(x, 0, 21, 25, 'temple', 1.5); used.append((x, 21))
    for x, v in ((.245, 28), (.40, 27), (.60, 28), (.865, 28), (.03, 27)): add_site(x, v, 58, 13, 'alcove', -9.0, soft=4.0)
    for q in range(400):
        x = rng.random(); kind = rng.choice(['caves', 'loggia', 'caves']); w, h = (15, 16) if kind == 'caves' else (24, 9.5)
        if free(x, w): add_site(x, 0, w, h, kind, 1.0); used.append((x, w))
    u2 = []
    for q in range(300):      # upper row, above the ledge
        x = rng.random(); w, h = 15, 15
        if all(abs((x - s['x'] + .5) % 1 - .5) * LU > (w + s['w']) / 2 + 8 for s in SITES if s['v'] > 20): add_site(x, 28, w, h, 'caves', 1.0)
        if len([s for s in SITES if s['v'] > 20]) > 24: break
make_sites()

def land_mesh(nx, na, nc):
    """Vertices (rows x columns) of one turn with its painted attributes."""
    x = np.unique(np.r_[np.arange(nx + 1) / nx, np.concatenate([p + np.linspace(-.0016, .0016, 13) for p in P_])]); x = x[(x >= 0) & (x <= 1)]; fl = A_ * 2.0 ** -gst(x); rows = []
    def row(f, h, col): rows.append((f * np.ones_like(x), fl + h * MET * rho(0, f, x), np.broadcast_to(h, x.shape), col))
    U = x * LU
    for f in np.r_[0, .0015, .004, np.linspace(.01, F_Q - .004, na), F_Q - .0015, F_Q]:
        a = f * AU; g = .18 + .30 * (a < 3) + .25 * (fbm(x * 90, a / 14, 61, 4, 90) - .5) * 2; row(f, .12 * (fbm(x * 200, a / 7, 63, 3, 200) - .5), np.stack([0 * x + .5, 0 * x, g, 0 * x], -1))
    for h in (-.4, -1.2, -2.2, -4): row(F_Q + .0004 * -h, h, np.stack([0 * x + .45 + .05 * h, 0 * x + .4, .30 * (x * 0 + 1) * (h < -1), 0 * x + 1], -1))
    for f, h in ((F_P - .002, -4), (F_P - .0015, -2), (F_P - .001, -.8), (F_P, 0), (F_P + .011, .05), (F_C - .0005, .1)): row(f, h, np.stack([0 * x + .5, 0 * x + (.5 if h < -.5 else 0), 0 * x + (.35 if h < -.5 else .3), 0 * x + (1.0 if h < -.5 else 0)], -1))
    base = len(rows); t = np.linspace(0, 1, nc); T, X = np.meshgrid(t, x, indexing='ij'); fs = A_ * 2.0 ** -x; zc = fl[None] * (1 + T) + (1 - T) * .1 * MET * rho(0, F_C, x)[None]; ts = zc / fs[None] - 1; f = F_C + (.988 - F_C) * np.interp(ts, TS, RN); D = disp(X, ts); r = rho(0, f, X) - D * MET * rho(0, .9, X)
    top = np.minimum(1, (1 - T) * 40)[:, :]; r = r * top + rho(0, .9975, X) * (1 - top); v = ts * CH
    tone = .5 + .55 * (np.interp(v + 5 * (fbm(X * 25, v / 40, 71, 2, 25) - .5), np.arange(-20, 110, 4.0), np.random.default_rng(9).random(33)) - .5) + .18 * (vnoise(X * 14, v / 3.0, 73, 14) - .5); var = np.clip(1.6 * (fbm(X * 130, v / 45, 75, 4, 130) - .38), 0, 1) * np.interp(ts, [0, .1, 1], [.5, 1, .8]); bench = np.interp(ts, [.395, .41, .43, .445, .778, .785, .805, .82], [0, 1, 1, 0, 0, 1, 1, 0]); dD = np.gradient(D, axis=1); green = .16 + .42 * bench + .2 * (fbm(X * 70, v / 12, 77, 4, 70) - .5) * 2 + .25 * np.interp(ts, [0, .06], [1, 0]) + .16 * (ts > .97)
    for s, m in site_mask(X, v): green = green * (1 - .9 * m); var = var * (1 - .6 * m)
    cav = np.clip((D - 1.2 - (np.roll(D, 6, 1) + np.roll(D, -6, 1)) / 2) * -.08, 0, .4); var = np.clip(var + cav, 0, 1)
    Rr = np.stack([rho(0, q[0], x) for q in rows] + list(r) + [rho(0, 1.0, x)]); Z = np.stack([q[1] for q in rows] + list(zc) + [2 * fl]); Hh = np.stack([q[2] for q in rows] + list(v) + [0 * x + CH]); fa = np.stack([q[0] for q in rows] + list(f) + [0 * x + 1.0])
    C = np.concatenate([np.stack([q[3] for q in rows]), np.stack([tone, var, green, np.ones_like(tone)], -1), np.stack([0 * x + .5, 0 * x, 0 * x + .4, 0 * x], -1)[None]]); th = TAU * x[None]; V = np.stack([Rr * np.cos(th), Rr * np.sin(th), Z], -1); b = (1 / MET + fa * AU); lp = np.stack([b * np.cos(th), b * np.sin(th), Hh], -1); return V, C, lp, MET * Rr, x
def river_mesh(x, na=20, lvl=-1.7):
    f = np.linspace(F_Q - .002, F_P + .0005, na); fl = A_ * 2.0 ** -gst(x); R_ = rho(0, f[:, None], x[None]); th = TAU * x[None]; V = np.stack([R_ * np.cos(th), R_ * np.sin(th), fl[None] + lvl * MET * R_], -1); u = ((x - P_[0] - .0003) % 1) * LU; after = np.min(((x[:, None] - P_[None] - .0002) % 1) * LU, 1); before = np.min(((P_[None] - x[:, None]) % 1) * LU, 1); e = np.minimum(f - f[0], f[-1] - f) * AU
    foam = np.exp(-after / 11)[None] * 1.0 + .35 * np.exp(-before / 2.5)[None] + .30 * np.exp(-e / .9)[:, None] + .16 * np.exp(-after / 60)[None]; sh = np.exp(-e / 2.2)[:, None] + 0 * x[None]; C = np.stack([np.clip(foam, 0, 1.3), np.clip(sh * .7, 0, 1), 0 * foam, 0 * foam + 1], -1); lp = np.stack([np.broadcast_to(u, foam.shape), np.broadcast_to((f * AU)[:, None], foam.shape), np.zeros_like(foam)], -1); return V, C, lp, MET * R_
def sheet(W, name, parts, mats, proto, k=1.0, clip=None):
    """parts: list of (V, C, lp, mr) row x column arrays -> one object with attributes."""
    Vs, Fs, Cs, Ls, Ms, mi, o = [], [], [], [], [], [], 0
    for q, (V, C, lp, mr) in enumerate(parts):
        v, F = grid(V); F = F[0]; v = v * k + [0, 0, Z0]
        if clip: F = F[(np.linalg.norm(v[F], axis=2).max(1) < clip)]
        Vs.append(v); Fs.append(F + o); Cs.append(C.reshape(-1, 4)); Ls.append(lp.reshape(-1, 3)); Ms.append(mr.ravel() * k); mi.append(np.full(len(F), q)); o += len(v)
    Vs, Fs, Cs, Ls, Ms, mi = map(np.concatenate, (Vs, Fs, Cs, Ls, Ms, mi))
    if clip: used = np.unique(Fs); ix = np.zeros(len(Vs), int); ix[used] = np.arange(len(used)); Fs = ix[Fs]; Vs, Cs, Ls, Ms = Vs[used], Cs[used], Ls[used], Ms[used]
    ob = W.mesh(name, Vs, Fs, mats, smooth=True, proto=proto, mi=mi, attrs={'col': ('FLOAT_COLOR', 'POINT', Cs.astype('f4')), 'lp': ('FLOAT_VECTOR', 'POINT', Ls.astype('f4')), 'mr': ('FLOAT', 'POINT', Ms.astype('f4'))}); ob.data.set_sharp_from_angle(angle=math.radians(62)); return ob
def strip(x, f, prof, n_up=0):
    """A kerb or parapet that follows the spiral at f. prof [(out m, up m)...]."""
    r0 = rho(0, f, x); m = MET * r0; fl = A_ * 2.0 ** -gst(x); p = np.asarray(prof, float); R_ = r0[None] + p[:, :1] * m[None]; th = TAU * x[None]; V = np.stack([R_ * np.cos(th), R_ * np.sin(th), fl[None] + p[:, 1:] * m[None]], -1); C = np.zeros(V.shape[:2] + (4,)); C[..., 0] = .47; C[..., 1] = .12; C[..., 2] = .08; C[..., 3] = 1; b = 1 / MET + f * AU + p[:, :1]; return V, C, np.stack([b * np.cos(th), b * np.sin(th), np.broadcast_to(p[:, 1:], R_.shape)], -1), np.broadcast_to(m, R_.shape).copy()
def build_land(W, M):
    """Puts the whole canyon in. Returns the turns used."""
    par = [(.0, -1.0), (-.22, -.2), (-.22, .85), (-.3, .88), (-.3, 1.05), (.3, 1.05), (.3, .88), (.22, .85), (.22, -.2)]; cope = [(-.5, -.6), (-.5, .14), (.28, .16), (.32, .02), (.2, -.1), (.2, -1.0)]
    def unit(nx, na, nc, edges=True):
        V, C, lp, mr, x = land_mesh(nx, na, nc); p = [(V, C, lp, mr), river_mesh(x)]
        if edges: p += [strip(x, .0035, par), strip(x, F_Q - .0005, cope), strip(x, F_P + .0012, [(-.2, -1.0), (-.3, .0), (-.28, .16), (.5, .16), (.5, -.3)])]
        return p
    lm = [M['land'], M['river'], M['land'], M['land'], M['land']]; hi = sheet(W, 'turn', unit(3800, 80, 290), lm, True); ns = np.arange(-3, 6); W.instances('turns', [hi], np.c_[0 * ns, 0 * ns, Z0 * (1 - 2.0 ** ns)], 2.0 ** ns)
    lo = unit(2000, 40, 170)
    for n in (6, 7): sheet(W, f'turn{n}', lo, lm, False, 2.0 ** n, 39.55)
