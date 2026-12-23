"""World 3 helper: the giant clam that holds the pearl. Everything here is in world units round the pearl at the origin; nothing may come inside radius 0.1575.
A valve is its own rim, copied smaller and smaller towards the hinge while it turns: the way a real shell grows."""
from w3_coral import *
FACE = math.radians(-12)                               # the mouth of the clam looks at the camera's average direction
HINGE = np.array([0, .325, -.105]); ALPHA = .74; FK = 15.2; LEN = .69; WID = .425
TURN = rotz(FACE)                                      # clam space -> world space
OPEN_LO, OPEN_UP = math.radians(0), math.radians(103)

def wave(p, sharp=.8): c = np.cos(p); return np.sign(c) * np.abs(c) ** sharp
def valve(nr=150, na=560, upper=False, outer=True):
    """Surface points (nr,na,3) in clam space, with growth stage and fold crest for colour."""
    ph = np.linspace(.10, TAU - .10, na); v = np.linspace(.05, 1, nr) ** .9; x = -WID * np.sin(ph) * (1 + .10 * np.cos(ph)); y = -LEN * .5 * (1 - np.cos(ph)); fan = np.arctan2(x, -y); fade = 1 - ss(1.02, 1.30, np.abs(fan))
    sg = -1 if upper else 1; w = wave(fan * FK + (math.pi if upper else 0) + .5 * np.sin(fan * 3)) * fade; fine = np.cos(fan * FK * 5) * fade; V_ = v[:, None]; amp = .040 if outer else .036 * ss(.30, 1.0, V_)
    rad = 1 + (.055 * w + (.004 * fine if outer else 0)) * V_; X, Y = x[None] * rad * V_, y[None] * rad * V_; Z = amp * w[None] * V_ ** 1.5 * -1; th = ALPHA * np.log(V_)
    P = np.stack([X, Y * np.cos(th), -np.abs(Y) * np.sin(-th) + Z * np.cos(th)], -1); sh = lambda q: np.broadcast_to(q, X.shape); return P, sh(V_), sh(w[None]), sh(fine[None]), ph, sh(fan[None])
def normals(P): return unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
def place(P, upper):
    a = OPEN_UP if upper else OPEN_LO; c, s = math.cos(a), math.sin(a); Q = P.copy()
    if upper: Q[..., 2] *= -1                          # mirror image of the lower valve
    Y, Z = Q[..., 1].copy(), Q[..., 2].copy(); Q[..., 1] = Y * c + Z * s; Q[..., 2] = -Y * s + Z * c; return Q + HINGE
def build_valve(g, upper, nr=190, na=760):
    P, v, w, fine, ph, fan = valve(nr, na, upper); N = normals(P); N = N * (-1 if N[..., 2].mean() > 0 else 1); crest = np.clip(.5 - w * .5 if not upper else .5 + w * .5, 0, 1); crest = np.clip(.5 - .5 * w, 0, 1)      # folds that bulge outwards
    stage = v ** 1.1 * 13 + .35 * vnoise(fan * 3 + 9, v * 5, 3 + upper); f = stage % 1; idn = np.floor(stage); big = .45 + .85 * vnoise(fan * FK / math.pi, idn * 3.7, 11); sc_ = ss(.0, .82, f) * (1 - ss(.90, 1.0, f))
    flare = .026 * sc_ * ss(.45, .95, crest) ** 1.3 * ss(.22, .55, v) * big + .0040 * sc_ * ss(.12, .4, v) + .0016 * fine * v + .004 * (fbm(fan * 22 + 50, v * 34, 21, 3) - .5); O = P + N * flare[..., None]
    Pi, vi, wi, _, _, fi = valve(nr // 2, na, upper, outer=False); Ni = normals(Pi); Ni = Ni * (1 if Ni[..., 2].mean() > 0 else -1); I = Pi + Ni * (.005 + .016 * np.sin(np.clip(vi, 0, 1) * math.pi * .96) ** .7)[..., None]
    scar = np.exp(-(((vi - .56) / .10) ** 2 + ((fi - .32) / .17) ** 2) ** 2) + np.exp(-(((vi - .56) / .10) ** 2 + ((fi + .32) / .17) ** 2) ** 2); I = I - Ni * (.005 * scar)[..., None]      # where the closing muscle held on
    O, I = place(O, upper), place(I, upper); e = unit(O[-1] - HINGE); lip = np.stack([O[-1], O[-1] * .7 + I[-1] * .3 + .006 * e, O[-1] * .3 + I[-1] * .7 + .006 * e, I[-1]])
    def sheet(P_, mat, a, rev): s, F = grid(P_); g.add((s, [q[:, ::-1] if rev else q for q in F]), mat, rnd=.5, a=np.asarray(a).ravel())
    sheet(O, 'shell', np.clip(.15 + .45 * sc_ + .35 * crest + .2 * (v - .5), 0, 1.2), not upper); sheet(I, 'nacre', vi, upper); sheet(lip, 'shell', np.full(lip.shape[:2], .86), not upper); return O, I
def height_of(P, n=110, lim=.52):
    """Turn a cup of points into a lookup z(x, y)."""
    q = P.reshape(-1, 3); i = np.clip(((q[:, :2] + lim) / (2 * lim) * n).astype(int), 0, n - 1); k = i[:, 0] * n + i[:, 1]; w = np.bincount(k, minlength=n * n).astype(float); z = np.bincount(k, q[:, 2], n * n); G = np.where(w > 0, z / np.maximum(w, 1), 0).reshape(n, n); W_ = (w > 0).astype(float).reshape(n, n); a, b = G * W_, W_.copy()
    for _ in range(60): a, b = [(m + .5 * (np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) * (W_ == 0) * .5) / (1 + (W_ == 0)) for m in (a, b)]
    H = np.where(W_ > 0, G, a / np.maximum(b, 1e-9))
    def f(x, y): u, v = [np.clip((np.asarray(c) + lim) / (2 * lim) * n - .5, 0, n - 1.001) for c in (x, y)]; i, j = u.astype(int), v.astype(int); p, q_ = u - i, v - j; return (H[i, j] * (1 - p) + H[i + 1, j] * p) * (1 - q_) + (H[i, j + 1] * (1 - p) + H[i + 1, j + 1] * p) * q_
    return f
def flesh(g, I, nr=110, na=900, seed=3):
    """The soft body: one sheet from under the pearl to just inside the lower rim, folded like cloth, crimped finer and finer towards its free edge."""
    rng = np.random.default_rng(seed); n0 = I.shape[1]; t = np.linspace(.035, .965, na); j = t * (n0 - 1); j0 = np.floor(j).astype(int); fr = (j - j0)[:, None]; at = lambda row: row[j0] * (1 - fr) + row[np.minimum(j0 + 1, n0 - 1)] * fr; E = at(I[-1]); E = np.r_[E, E[-1] + (E[0] - E[-1]) * ((np.arange(1, 60) / 60)[:, None])]; C = np.array([0, .0, 0]); z0 = height_of(I[4:])
    q = np.linspace(.04, 1, nr)[:, None]; xy = C[:2] + (E[None, :, :2] - C[:2]) * q[..., None]; d = np.hypot(xy[..., 0], xy[..., 1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))][None]; th = np.arctan2(E[:, 0], -E[:, 1])[None]; ph = rng.uniform(0, 6, 9)
    slow = np.sin(th * 13 + 1.5 * np.sin(th * 4 + ph[0]) + 2.2 * q) * .6 + np.sin(th * 29 + 1.6 * np.sin(th * 7 + ph[1]) + 2 * q) * .3 + .25 * np.sin(th * 5 + 5 * q + ph[2]); e = ss(.66, 1.0, q)
    ruf = np.sin(s * 40 + ph[3] + 1.3 * np.sin(s * 13 + ph[4])) * e + .55 * np.sin(s * 92 + ph[5] + 1.2 * np.sin(s * 27 + ph[6])) * e ** 1.7 + .34 * np.sin(s * 205 + ph[7]) * e ** 2.6
    base = z0(xy[..., 0], xy[..., 1]); hug = np.exp(-((d - .150) / .042) ** 2); lip_ = np.exp(-((q - .93) / .055) ** 2); T = .020 + .058 * hug * (1 + .12 * slow) + .012 * slow * ss(.10, .16, d) * (1 - .6 * e) + .020 * lip_ + .017 * ruf * (1 - .35 * ss(.97, 1, q)); z = base + np.maximum(T, .006)
    cup = -np.sqrt(np.clip(.1625 ** 2 - np.minimum(d, .1624) ** 2, 0, 1)); seat = np.where(d < .128, cup, -.1003 + .006 * slow * ss(.128, .16, d)); z = z + (np.maximum(z, seat) - z) * (1 - ss(.132, .225, d))      # the body closes up round the foot of the pearl
    edge = ss(.955, 1.0, q); z = z * (1 - edge) + (E[None, :, 2] - .003 + .006 * ruf) * edge; P = np.stack([xy[..., 0], xy[..., 1], z], -1); r = np.linalg.norm(P, axis=-1); low = np.where(r < .1600, .1600 / np.maximum(r, 1e-6), 1.0); P = P * low[..., None]
    s_, F = grid(P, wrap_v=True); g.add((s_, [f[:, ::-1] for f in F]), 'flesh', rnd=.5, a=(np.broadcast_to(q, d.shape) + 0 * d).ravel()); return P
def frill(g, I, na=800, seed=8):
    """A narrow band of mantle drawn back along the upper valve."""
    rng = np.random.default_rng(seed); n0 = I.shape[1]; t = np.linspace(.06, .94, na); j = t * (n0 - 1); j0 = np.floor(j).astype(int); fr = (j - j0)[:, None]; at = lambda row: row[j0] * (1 - fr) + row[np.minimum(j0 + 1, n0 - 1)] * fr; m = I.shape[0]; R0, R1 = at(I[int(m * .97)]), at(I[int(m * .86)]); inw = unit(R1 - R0); up = np.array([0, -1.0, .1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R0, axis=0), axis=1))]; ph = rng.uniform(0, 6, 5); ends = np.clip(np.minimum(t - .06, .94 - t) / .05, 0, 1) ** .6
    ruf = lambda e: np.sin(s * 44 + ph[0] + 1.3 * np.sin(s * 15 + ph[1])) * e + .5 * np.sin(s * 101 + ph[2]) * e ** 1.7 + .3 * np.sin(s * 210 + ph[3]) * e ** 2.4; rows, a = [], []
    for q, h, e in [(0, -.002, 0), (.03, .006, .4), (.16, .011, 1.0), (.2, .007, .95), (.3, .002, .4), (.5, .006, .2), (.8, .005, .1), (1.0, -.003, 0)]: rows.append(R0 + inw * (q * .055 * ends)[:, None] + up * ((h + .006 * ruf(e)) * ends)[:, None]); a.append(np.full(na, .62 + .38 * e))
    s_, F = grid(np.array(rows)); g.add((s_, F), 'flesh', rnd=.5, a=np.array(a).ravel())
def clam(seed=0):
    g = Part(seed); Ol, Il = build_valve(g, False); Ou, Iu = build_valve(g, True); fl = flesh(g, Il); frill(g, Iu); a = np.linspace(-1, 1, 25)
    (V, F), u = tubes(np.c_[a * .11, np.full(25, HINGE[1] + .014), HINGE[2] - .006 + 0 * a][None], np.full((1, 25), .013) * (1 - .6 * np.abs(a) ** 3), 10); g.add((V, F), 'dark')
    g.rims = dict(lo=Ol[-1] @ TURN.T, up=Ou[-1] @ TURN.T, outlo=Ol @ TURN.T, inlo=Il @ TURN.T, inup=Iu @ TURN.T, flesh=fl @ TURN.T); return g.warp(lambda V: V @ TURN.T)
