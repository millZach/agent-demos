"""World 5 helper: buildings in metres. Front faces -y. Walls carry 'uv' = metres along and up, domes carry an angle-true map, so tile patterns keep their shape."""
from w5_tiles import *
from w1_life import *

_tree = tree
def tree(kind, seed): g = _tree(kind, seed); return Geo(seed).put(g, remap={'leaf': 'olive'}) if kind == 'palm' else g      # date palms are grey-green
class B(Geo):
    """Geo that also carries a surface coordinate for every vertex."""
    def __init__(s, seed=0): super().__init__(seed); s.U = []
    @staticmethod
    def flatmap(V): V = np.asarray(V, float); return np.c_[V[:, 0] + V[:, 1], V[:, 2]]
    def add(s, shape, mat, M=None, t=None, rnd=None, uv=None): super().add(shape, mat, M, t, rnd); s.U.append(s.flatmap(shape[0]) if uv is None else np.asarray(uv, float)); return s
    def pack(s):
        if s._p is None: super().pack(); s.U = [np.concatenate(s.U)] if s.U else [np.zeros((0, 2))]
        return s._p
    def put(s, g, M=None, t=None, remap=None, rshift=0.0): V, _ = g.pack(); super().put(g, M, t, remap, rshift); s.U.append(g.U[0] if isinstance(g, B) else s.flatmap(V)); return s
    def many(s, g, pos, rot=None, scale=1.0, vary=True, remap=None):
        if not len(pos): return s
        k = len(np.atleast_2d(np.asarray(pos, float))); V, _ = g.pack(); super().many(g, pos, rot, scale, vary, remap); s.U.append(np.tile(g.U[0] if isinstance(g, B) else s.flatmap(V), (k, 1))); return s
def obj5(W, name, g, M, smooth=35): g.pack(); U = g.U[0]; assert len(U) == len(g.V[0]), name; return to_mesh(W, name, g, M, smooth, extra={'suv': ('FLOAT2', 'POINT', U)})

# ---------------------------------------------------------------- round things
def revolve(prof, n=48, ribs=0, rib=.05):
    """A turned shape and its angle-true map. ribs: melon flutes."""
    p = np.asarray(prof, float); a = np.linspace(0, TAU, n + 1); r = np.repeat(p[:, :1], n + 1, 1)
    if ribs: k = np.abs(np.sin(a * ribs / 2)) ** .7; t = np.clip(p[:, 1] - p[0, 1], 0, None) / max(np.ptp(p[:, 1]), 1e-6); r = r * (1 + rib * (k - .6)[None] * np.minimum(1, np.minimum(t * 12, (1 - t) * 6))[:, None])
    ds = np.hypot(*np.diff(p, axis=0).T); rm = np.maximum((p[1:, 0] + p[:-1, 0]) / 2, p[:, 0].max() * .03); v = np.r_[0, np.cumsum(ds / (TAU * rm))]
    P = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(p[:, 1:], n + 1, 1)], -1); V, F = grid(P); return (V, F), np.c_[np.tile(a / TAU, len(p)), np.repeat(v, n + 1)]
def onion(R_, H=1.30, bulge=.07, n=20):
    """Pointed Persian dome: swells a little above the drum, then closes to a tip."""
    q = np.linspace(0, math.pi / 2, n); r = R_ * (1 + bulge * np.sin(np.minimum(q * 3.2, math.pi))) * np.maximum(np.cos(q), 0) ** .84; z = R_ * (H * np.sin(q) ** 1.06 + .13 * (q / (math.pi / 2)) ** 7); r[-1] = 1e-3; return np.c_[r, z]
def finial(g, x, y, z, s): g.add(lathe(np.array([(.10, -.2), (.10, .3), (.34, .62), (.10, .98), (.07, 1.15), (.22, 1.4), (.06, 1.66), (.13, 1.86), (.04, 2.05), (.015, 2.9)]) * s, 10), 'gleaf', t=[x, y, z])
def dome(g, R_, x, y, z, mat, drum=.62, ribs=0, n=56, windows=12, drummat='ffine', H=1.30, bulge=.07, fin=True):
    """Drum with arched windows, lettered band, double shell and gilt finial."""
    t = [x, y, 0]; zd = z + drum * R_; (s, uv) = revolve([(R_ * .985, z - .3), (R_ * .985, zd)], n); g.add(s, drummat, None, t, uv=np.c_[uv[:, 0] * TAU * R_, s[0][:, 2]])
    if windows:
        w, h = min(TAU * R_ / windows * .46, R_ * .34), drum * R_ * .62; L, Rr = persian(w, h, 5); q = B(); q.add(pane(L, Rr, -.04), 'dark'); q.add(trim(L, Rr, [(0, 0), (0, -.12), (.12, -.12), (.14, 0)]), 'bn')
        for a in (np.arange(windows) + .5) * TAU / windows: g.put(q, rotz(a), [x + R_ * .99 * math.sin(a), y - R_ * .99 * math.cos(a), z + drum * R_ * .16])
    b = R_ * .03
    for z0, z1, o, m in ((zd - b * 4.2, zd - b * 1.2, .010, 'inscr'), (zd - b * 1.2, zd, .035, 'bn'), (z, z + b * 1.5, .03, 'bn')): (s, uv) = revolve([(R_ * .98, z0), (R_ * (1 + o), z0 + b * .2), (R_ * (1 + o), z1 - b * .2), (R_ * .98, z1)], n); g.add(s, m, None, t, uv=np.c_[uv[:, 0] * TAU * R_ * .7, s[0][:, 2]])
    pr = onion(R_, H, bulge); (s, uv) = revolve(pr + [0, zd], n * (2 if ribs else 1), ribs); g.add(s, mat, None, t, uv=uv, rnd=.5)
    if fin: finial(g, x, y, zd + pr[-1, 1], R_ * .20 + .25)
    return zd + pr[-1, 1]

def persian(w, h, n=9, rise=None):
    """Left and right half of a four-centred arch, bottom up: a tight curve at the shoulder, then almost straight to the point."""
    a = w / 2; rho = .42 * a; q = np.linspace(math.pi, math.pi - math.radians(65), n - 2); A = np.c_[-a + rho + rho * np.cos(q), rho * np.sin(q)]; d = np.array([math.sin(q[-1]), -math.cos(q[-1])]); top = A[-1, 1] + d[1] * (-A[-1, 0] / d[0]); k = 1.0 if rise is None else rise / top
    L = np.r_[[[-a, 0]], A * [1, k] + [0, h - top * k], [[0, h]]]; return L, L * [-1, 1]
def apse(g, L, k, z0, zs, mat, n=18):
    """Round niche behind an arch, from z0 up to the spring."""
    th = np.linspace(math.pi, 0, n); z = np.linspace(z0, zs, 5); R_ = -L[0, 0]; g.add(grid(np.stack([np.stack([R_ * np.cos(th), R_ * k * np.sin(th), np.full(n, q)], -1) for q in z])), mat, uv=np.c_[np.tile(-th * R_, len(z)), np.repeat(z, n)])
def muqarnas(g, L, k, zs, ah, tiers=7, cell=1.25):
    """Honeycomb vault: tiers of small pointed cells, each tier stepping inwards over the one below."""
    hw = lambda z: np.interp(z, L[1:, 1], -L[1:, 0]); zz = zs + (ah - zs) * (np.linspace(0, 1, tiers + 1) ** .92)
    for j in range(tiers):
        z0, z1 = zz[j], zz[j + 1]; r0, r1 = hw(z0), hw(z1) if j < tiers - 1 else .02; n = max(3, int(round(math.pi * r0 / cell))); e = np.arange(n + 1) / n if j % 2 == 0 else np.r_[0, (np.arange(n) + .5) / n, 1]; m = 5; f = np.linspace(0, 1, m); s = np.linspace(0, 1, 5)[:, None]; th = math.pi * (1 - (e[:-1, None] + (e[1:] - e[:-1])[:, None] * f[None])); hump = 1 - (2 * f - 1) ** 2
        for c in range(len(e) - 1): r = r1 + (r0 - r1) * (1 - s) ** .55 + .30 * cell * hump[None] * (1 - s ** 2) * min(1, r0); z = z0 + (z1 - z0) * np.minimum(1.0, s * (.74 + .32 * hump[None])); g.add(grid(np.stack([r * np.cos(th[c])[None], r * k * np.sin(th[c])[None], np.broadcast_to(z, r.shape)], -1)), 'muq', rnd=(c * .37 + j * .21) % 1)
def blind(g, M, t, xs, w, h, mat, fr='bn', z=.6):
    """A row of shallow tiled arches on a bare wall. M, t: the wall's own frame, front -y."""
    L, Rr = persian(w, h, 7)
    for x in xs: q = np.asarray(t, float) + M @ [x, 0, z]; g.add(pane(L, Rr, -.05), mat, M, q, rnd=.5); g.add(trim(L, Rr, [(0, 0), (0, -.18), (.20, -.22), (.28, 0)]), fr, M, q)
def band(g, M, t, x0, x1, z0, z1, mat='inscr', o=.07): g.add(flat(x0, x1, z0, z1, -o), mat, M, t, uv=flat(x0, x1, z0, z1)[0][:, [0, 2]])
def merlons(g, x0, x1, y, z, s=.9, mat='mud'):
    n = max(2, int((x1 - x0) / (s * 1.35))); p = np.array([[-.5, 0], [.5, 0], [.5, .5], [.28, .8], [0, 1.15], [-.28, .8], [-.5, .5]]) * s; q = B().add(prism(p, -.16 * s, .16 * s), mat, np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])); x = np.linspace(x0 + s * .6, x1 - s * .6, n); g.many(q, np.c_[x, np.full(n, y), np.full(n, z)])
def pishtaq(seed, W_=17.0, H=23.0, aw=9.6, ah=16.5, dp=6.0, fa='fstar', small=False):
    """The great portal: a framed pointed arch with a honeycomb vault."""
    g = B(seed); L, Rr = persian(aw, ah, 12); e = W_ / 2; k = dp * .86 / (aw / 2); zs = L[1, 1]; f = 1.9 * (.6 if small else 1); t_ = .5 * (.6 if small else 1); g.add(hole_wall(-e + f + t_, e - f - t_, 0, H - f - t_, L, Rr), fa, rnd=.5)
    for x0, x1, z0, z1 in ((-e + t_, -e + t_ + f, 0, H - t_), (e - t_ - f, e - t_, 0, H - t_), (-e + t_ + f, e - t_ - f, H - t_ - f, H - t_)): g.add(cbox(x0 + .16, x1 - .16, -.16, .1, z0, z1 - .16, .05), 'inscr')
    for x in (-e + t_, -e + t_ + f, e - t_ - f, e - t_): g.add(cbox(x - .16, x + .16, -.34, .1, 0, H - t_ - (f if abs(x) < e - t_ - .01 else 0), .06), 'tq' if abs(x) > e - t_ - .01 else 'bn')
    g.add(cbox(-e + t_, e - t_, -.34, .1, H - t_ - .16, H - t_ + .16, .06), 'tq'); g.add(cbox(-e + t_ + f, e - t_ - f, -.34, .1, H - t_ - f - .16, H - t_ - f + .16, .06), 'bn'); g.add(trim(L, Rr, [(0, .1), (0, -.14), (.18, -.28), (.36, -.14), (.40, .0)]), 'tq'); g.add(trim(L, Rr, [(.50, 0), (.50, -.10), (.66, -.10), (.66, 0)]), 'bn')
    apse(g, L, k, 0, 2.0, 'bn'); apse(g, L, k, 2.0, zs, 'ftw'); g.add(grid(np.stack([np.c_[aw / 2 * 1.0 * np.cos(q), aw / 2 * k * np.sin(q), np.full(18, z)] * [o, o, 1] for q in (np.linspace(math.pi, 0, 18),) for z, o in ((zs - .9, .985), (zs - .8, .965), (zs - .1, .965), (zs, .985))])), 'inscr'); muqarnas(g, L, k, zs, ah - .1, 7 if not small else 4, 1.25 if not small else 1.0)
    for a, w, h in ((0, aw * .27, aw * .46), (-.95, aw * .15, aw * .30), (.95, aw * .15, aw * .30)):      # doors at the back of the niche
        l, r = persian(w, h, 7); y = aw / 2 * k * math.cos(a) * .965; x = aw / 2 * math.sin(a) * .93; M = rotz(-a * .9); g.add(pane(l, r, -.02), 'dark' if a else 'paint', M, [x, y, .1], rnd=.3); g.add(trim(l, r, [(0, .1), (0, -.12), (.14, -.16), (.30, -.10), (.32, .1)]), 'tq', M, [x, y, .1])
    D = dp + 2.2; i = aw / 2 + .3; [g.add(box(s * i if s > 0 else -e, e if s > 0 else -i, .02, D, 0, H - .3), 'baked') for s in (-1, 1)]; g.add(box(-i, i, .02, D, ah + .25, H - .3), 'baked'); g.add(box(-i, i, D - .4, D, 0, ah + .25), 'baked'); g.add(box(-e - .12, e + .12, -.2, D + .12, H - .3, H - .04), 'bn'); g.add(box(-e + .5, e - .5, .5, D - .5, H - .1, H + .04), 'roofmud'); merlons(g, -e, e, .25, H, .95 if not small else .7, 'tq'); merlons(g, -e, e, D - .2, H, .95 if not small else .7, 'baked')
    B_, S_ = (rotz(math.pi), [0, D, 0]), [(rotz(s * math.pi / 2), [s * e, D / 2, 0]) for s in (-1, 1)]; q = .6 if small else 1.0      # backs and sides are seen from half the sky
    blind(g, *B_, [0], aw * .86, ah * .84, fa, 'tq'); blind(g, *B_, [-e + e * .24, e - e * .24], e * .30, ah * .36, 'fstar2'); blind(g, *B_, [-e + e * .24, e - e * .24], e * .30, ah * .36, 'fstar2', z=ah * .46); band(g, *B_, -e, e, H - 2.4 * q, H - .7 * q)
    for M, t in S_: band(g, M, t, -D / 2, D / 2, H - 2.4 * q, H - .7 * q); blind(g, M, t, [-D * .24, D * .24], D * .34, ah * .40, 'fstar2'); blind(g, M, t, [-D * .24, D * .24], D * .34, ah * .40, fa, z=ah * .52)
    g.H, g.D = H, D; return g
def minaret(seed, h=34.0, r=1.55, cap='drib'):
    g = B(seed); n = 24; (s, uv) = revolve([(r * 1.28, -2), (r * 1.24, 2.2), (r * 1.02, 2.8), (r * .78, h * .76)], n); g.add(s, 'dbrick', uv=uv * [1, .8], rnd=.5)
    for z in (2.6, h * .24, h * .44, h * .62): q = r * (1.02 - .24 * max(0, z - 2.8) / (h * .76 - 2.8)); g.add(lathe([(q, z - .1), (q + .12, z), (q + .12, z + .25), (q, z + .35)], n), 'tq'); (s, uv) = revolve([(q + .03, z + .4), (q + .03, z + 1.5)], n); g.add(s, 'inscr', uv=np.c_[uv[:, 0] * TAU * r, s[0][:, 2]]); g.add(lathe([(q, z + 1.5), (q + .10, z + 1.55), (q + .10, z + 1.7), (q, z + 1.8)], n), 'bn')
    z = h * .76; a = r * .78; g.add(lathe([(a, z - 1.6), (a * 1.12, z - 1.3), (a * 1.12, z - 1.1), (a * 1.34, z - .8), (a * 1.34, z - .55), (a * 1.62, z - .2), (a * 1.75, z), (a * 1.75, z + .12), (a * .6, z + .14)], n), 'muq', rnd='each'); p = np.arange(16) * TAU / 16; g.many(B().add(box(-.05, .05, -.05, .05, 0, .95), 'bn'), np.c_[a * 1.68 * np.cos(p), a * 1.68 * np.sin(p), np.full(16, z + .1)], p); g.add(lathe([(a * 1.62, z + .95), (a * 1.74, z + .95), (a * 1.74, z + 1.1), (a * 1.62, z + 1.1), (a * 1.62, z + .95)], n), 'bn')
    (s, uv) = revolve([(a * .74, z), (a * .66, h * .90)], 16); g.add(s, 'dturq', uv=uv * [1, .5], rnd=.5); z = h * .90; q = np.arange(8) * TAU / 8; g.many(B().add(cyl(.10, 0, 1.6, 5), 'bn'), np.c_[a * .62 * np.cos(q), a * .62 * np.sin(q), np.full(8, z)]); g.add(lathe([(a * .62, z), (a * .95, z + .02), (a * .95, z + .16), (.01, z + .18)], 16), 'bn'); g.add(lathe([(.01, z + 1.6), (a * .92, z + 1.62), (a * .98, z + 1.75), (a * .85, z + 1.95)], 16), 'tq'); (s, uv) = revolve(onion(a * .84, 1.5, .1, 10) + [0, z + 1.9], 32, 12); g.add(s, cap, uv=uv, rnd=.5); finial(g, 0, 0, z + 1.9 + a * .84 * 1.6, .75); g.H = h; return g

# ---------------------------------------------------------------- the shops round the plaza, the covered market, the mosque
def bay(seed, P, w=6.6, h=10.4, d=7.0):
    """Two storeys of arches: a shop below, a gallery above, a low dome on the roof."""
    rng = np.random.default_rng(seed); g = B(seed); fa = ('fstar2', 'fstar')[seed % 2]
    for z, ah, z1 in ((0, 4.7, 5.5), (5.5, 3.7, h)):
        L, Rr = persian(w * .70, ah, 8); L, Rr = L + [0, z], Rr + [0, z]; g.add(hole_wall(-w / 2 + .35, w / 2 - .35, z, z1 - .35, L, Rr), fa, rnd=.5); g.add(reveal(L, Rr, 0, 2.6), 'mud', rnd=.5); g.add(pane(L, Rr, 2.6), 'mud', rnd=.3); g.add(trim(L, Rr, [(0, .02), (0, -.10), (.16, -.14), (.20, 0)]), 'bn'); g.add(box(-w / 2, w / 2, -.16, .1, z1 - .35, z1), 'bn'); l, r = persian(1.5, 2.5, 6); g.add(pane(l, r, 2.55), 'paint', t=[rng.uniform(-.8, .8), 0, z + .05], rnd=rng.random())
    for s in (-1, 1): g.add(box(min(s * w / 2, s * (w / 2 - .35)), max(s * w / 2, s * (w / 2 - .35)), -.22, .1, 0, h), 'baked')
    for x in np.linspace(-w * .31, w * .31, 9): g.add(box(x - .035, x + .035, .1, .17, 5.5, 6.4), 'bn')
    g.add(box(-w * .34, w * .34, .06, .2, 6.4, 6.52), 'bn'); g.add(box(-w / 2, w / 2, .1, d, h - .2, h), 'roofmud'); g.add(box(-w / 2, w / 2, -.16, .16, h, h + .7), 'mud'); g.add(box(-w / 2, w / 2, d - .3, d, 0, h + .6), 'mud'); r = w * .36; q = np.linspace(0, math.pi / 2, 8); g.add(lathe(np.c_[np.maximum(np.cos(q), 1e-3) * r, h - .05 + np.sin(q) * r * .72], 18), 'roofmud', t=[0, d * .55, 0]); g.add(cyl(.28, h + r * .66, h + r * .86, 8), 'tq', t=[0, d * .55, 0])
    if rng.random() < .75: awning(g, 0, 4.1, w * .86, rng.uniform(1.8, 2.8), rng)
    g.put(P[rng.integers(len(P))], rotz(rng.uniform(-1, 1)) * 1.15, [rng.uniform(-1.4, 1.4), rng.uniform(-1.2, .9), 0], rshift=rng.random())
    for _ in range(4): g.add(ball(rng.uniform(.22, .4), 7, 5, (1, 1, .8)), str(rng.choice(['sack', 'pot', 'goods'])), t=[rng.uniform(-2, 2), rng.uniform(.3, 1.6), .25], rnd=rng.random())
    if rng.random() < .3: c = rng.uniform(1.0, 1.5); x = rng.uniform(-1, 1); g.add(grid(np.stack(np.meshgrid(np.linspace(x - c / 2, x + c / 2, 3), [.0], np.linspace(4.6, 6.5, 4), indexing='ij'), -1)[:, 0].transpose(1, 0, 2)), 'carpet', uv=np.array([[a, b] for b in np.linspace(-1, 1, 4) for a in (-1, 0, 1)]), rnd=rng.random())
    g.H = h; return g
def vault(seed):
    """One bay of the covered market: a brick dome with a light hole on four arches. 7 x 7 m."""
    rng = np.random.default_rng(seed); g = B(seed); w, h = 7.0, 4.6; L, Rr = persian(3.6, 3.6, 7)
    for a in np.arange(4) * TAU / 4: M = rotz(a); g.add(hole_wall(-w / 2, w / 2, 0, h, L, Rr, -w / 2), 'mud', M, rnd=.5); g.add(reveal(L, Rr, -w / 2, -w / 2 + .7), 'mud', M, rnd=.5); g.add(pane(L, Rr, -w / 2 + .7), 'dark', M)
    g.add(box(-w / 2, w / 2, -w / 2, w / 2, h - .1, h), 'roofmud'); r = 2.95 * rng.uniform(.94, 1.05); g.add(prism(ngon(8, r * 1.1, math.pi / 8), h, h + .45), 'mud'); q = np.linspace(.0, 1.34, 8); g.add(lathe(np.c_[np.cos(q) * r, h + .4 + np.sin(q) * r * .80], 24), ('roofmud', 'baked', 'roofmud')[seed % 3]); z = h + .4 + math.sin(1.34) * r * .8; g.add(lathe([(r * .23, z - .1), (r * .27, z + .12), (r * .17, z + .16), (r * .16, z - .05)], 12), 'bn'); g.add(lathe([(r * .17, z), (1e-3, z)], 12), 'dark'); g.H = h + r; return g
def hall(seed, dm, R_=9.4, ribs=0, fa='fstar'):
    """The domed hall of a mosque, its own portal towards the court."""
    g = B(seed); w = R_ * 2.5; h = 12.5; g.add(cbox(-w / 2, w / 2, 0, w, -1, h, .15), 'baked'); g.add(box(-w / 2 + .5, w / 2 - .5, .5, w - .5, h, h + .06), 'roofmud'); [g.add(box(*q, h - 1.5, h - .3), 'inscr') for q in ((-w / 2 - .06, w / 2 + .06, -.06, .2), (-w / 2 - .06, -w / 2 + .2, 0, w), (w / 2 - .2, w / 2 + .06, 0, w))]; merlons(g, -w / 2, w / 2, .2, h, .8, 'mud')
    for s in (-1, 1):
        for y in np.linspace(3, w - 3, 4): L, Rr = persian(3.4, 7.5, 7); M = rotz(s * math.pi / 2); g.add(pane(L, Rr, -.05), fa, M, [s * w / 2, y, .6]); g.add(trim(L, Rr, [(0, 0), (0, -.2), (.2, -.24), (.3, 0)]), 'bn', M, [s * w / 2, y, .6])
        for x in (.40, .23): L, Rr = persian(2.6, 6.5, 7); g.add(pane(L, Rr, -.05), fa, None, [s * w * x, 0, .6]); g.add(trim(L, Rr, [(0, 0), (0, -.2), (.2, -.24), (.3, 0)]), 'bn', None, [s * w * x, 0, .6])
    blind(g, rotz(math.pi), [0, w, 0], np.linspace(-w / 2 + 3, w / 2 - 3, 5), 3.2, 7.5, fa); band(g, rotz(math.pi), [0, w, 0], -w / 2, w / 2, h - 1.5, h - .3)
    g.add(prism(ngon(8, R_ * 1.22, math.pi / 8), h, h + 2.4), 'baked', t=[0, w / 2, 0]); g.add(prism(ngon(16, R_ * 1.08, 0), h + 2.4, h + 3.2), 'bn', t=[0, w / 2, 0]); g.H = dome(g, R_, 0, w / 2, h + 3.1, dm, ribs=ribs, n=64)
    for sx in (-1, 1):
        for y in (2.6, w - 2.6): dome(g, 1.9, sx * (w / 2 - 2.6), y, h, dm, .5, ribs, 24, 0, 'tq')
    g.put(pishtaq(seed + 1, 11, 16.5, 6.6, 11.5, 3.2, fa, True), None, [0, -2.6, 0]); g.w = w; return g
def mosque(seed, dm, P, ribs=0, fa='fstar', mh=40.0):
    """Portal on the plaza, a court with a pool behind it, then the domed hall; four minarets. About 44 x 66 m, the portal's face at y = 0."""
    rng = np.random.default_rng(seed); g = B(seed); g.put(pishtaq(seed, 19, 27, 11, 19.5, 7, fa)); m1, m2 = minaret(seed, mh, 1.75, 'drib'), minaret(seed + 1, mh * .78, 1.45, 'drib'); [g.put(m1, None, [s * 11.6, 2.2, 0]) for s in (-1, 1)]; c0, c1, hw = 9.2, 33.0, 15.0; g.add(box(-hw, hw, c0, c1, -1, .12), 'mosaic', uv=None)
    g.put(hall(seed + 3, dm, 9.4, ribs, fa), None, [0, c1 + 2, 0]); [g.put(m2, None, [s * 15.2, c1 + 1.5, 0]) for s in (-1, 1)]; pw, pd = 5.0, 8.5; y = (c0 + c1) / 2; g.add(cbox(-pw - .5, pw + .5, y - pd - .5, y + pd + .5, 0, .55, .08), 'trim'); g.add(box(-pw, pw, y - pd, y + pd, .4, .57), 'pool')
    for s in (-1, 1):      # arcades down both sides of the court
        n = 5; st = (c1 - c0) / n; M = rotz(-s * math.pi / 2)
        for j in range(n):
            L, Rr = persian(st * .70, 5.6, 7); t = [s * hw, c0 + (j + .5) * st, 0]; g.add(hole_wall(-st / 2, st / 2, 0, 7.4, L, Rr), fa, M, t, rnd=.5); g.add(reveal(L, Rr, 0, 1.6), 'mud', M, t, rnd=.5); g.add(pane(L, Rr, 1.6), 'dark', M, t); g.add(trim(L, Rr, [(0, 0), (0, -.14), (.18, -.18), (.22, 0)]), 'bn', M, t); q = np.linspace(0, math.pi / 2, 7); g.add(lathe(np.c_[np.maximum(np.cos(q), 1e-3) * 1.9, 7.5 + np.sin(q) * 1.5], 16), 'roofmud', t=[s * (hw + 2.9), c0 + (j + .5) * st, 0])
        g.add(box(min(s * hw, s * (hw + 5.6)), max(s * hw, s * (hw + 5.6)), c0, c1, 7.4, 7.6), 'roofmud'); g.add(box(min(s * (hw + 5.3), s * (hw + 5.6)), max(s * (hw + 5.3), s * (hw + 5.6)), c0 - 1, c1, -1, 8.2), 'mud'); g.add(box(min(s * 9, s * (hw + 5.6)), max(s * 9, s * (hw + 5.6)), c0 - 1, c0, -1, 8.2), 'mud'); g.add(box(min(s * 11, s * (hw + 5.6)), max(s * 11, s * (hw + 5.6)), c1, c1 + .8, -1, 8.2), 'mud')
    for s in (-1, 1): blind(g, rotz(s * math.pi / 2), [s * (hw + 5.6), (c0 + c1) / 2, 0], np.linspace(-9.5, 9.5, 6), 2.6, 5.4, 'mud', 'mud')
    for _ in range(40): x, y_ = rng.uniform(-hw + 1, hw - 1), rng.uniform(c0 + 1, c1 - 1); (abs(x) > pw + 1 or abs(y_ - y) > pd + 1) and g.put(P[rng.integers(len(P))], rotz(rng.uniform(0, 6)) * 1.15, [x, y_, .12], rshift=rng.random())
    return g

# ---------------------------------------------------------------- houses
def badgir(g, x, y, z, h, rng, w=2.3):
    """Wind tower: a shaft with tall slots at the top that catch the breeze."""
    g.add(cbox(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z - 3, z + h * .52, .06), 'mud'); t = z + h * .52; b = z + h; g.add(box(x - w * .36, x + w * .36, y - w * .36, y + w * .36, t, b), 'dark'); n = 5
    for j in range(n):
        o = (j / (n - 1) - .5) * (w - .16); [g.add(box(x + o - .08, x + o + .08, *sorted((y + s * w / 2, y + s * w * .30)), t, b), 'mud') for s in (-1, 1)]; [g.add(box(*sorted((x + s * w / 2, x + s * w * .30)), y + o - .08, y + o + .08, t, b), 'mud') for s in (-1, 1)]
    g.add(cbox(x - w * .56, x + w * .56, y - w * .56, y + w * .56, b, b + .5, .06), 'mud'); g.add(cbox(x - w * .56, x + w * .56, y - w * .56, y + w * .56, t - .25, t, .04), 'mud')
    for q in (.25, .7): g.add(rod([x - w, y, z + h * q], [x + w, y, z + h * q], .06, 4), 'wood')
def dar(seed, w, d, P):
    """Courtyard house: four wings of different heights round a pool and a tree, low domes, parapets, life on the roof."""
    rng = np.random.default_rng(seed); g = B(seed); q = min(w, d) * rng.uniform(.24, .30); cw, cd = w - 2 * q, d - 2 * q; hs = rng.choice([3.6, 4.2, 6.6, 7.2, 4.0], 4); wings = [(-w / 2, w / 2, -d / 2, -d / 2 + q), (-w / 2, w / 2, d / 2 - q, d / 2), (-w / 2, -w / 2 + q, -d / 2 + q, d / 2 - q), (w / 2 - q, w / 2, -d / 2 + q, d / 2 - q)]; blue = rng.random() < .22
    for i, ((x0, x1, y0, y1), z) in enumerate(zip(wings, hs)):
        g.add(cbox(x0, x1, y0, y1, -3, z, .10), 'mud', rnd=.5); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); lx, ly = x1 - x0, y1 - y0; p = rect(lx, ly); g.add(mould(p, [(.0, z - .3), (.07, z - .25), (.07, z - .1), (0, z - .05), (0, z + .62), (-.05, z + .70), (-.25, z + .70), (-.30, z + .62), (-.30, z + .02)]), 'mud', t=[*c, 0], rnd=.5); g.add(box(x0 + .25, x1 - .25, y0 + .25, y1 - .25, z - .05, z + .03), 'roofmud'); n = max(1, int(max(lx, ly) / (q * 1.02))); along = np.array([1.0, 0]) if lx > ly else np.array([0, 1.0]); cs = [c + along * ((j + .5) / n - .5) * max(lx, ly) for j in range(n)]
        if rng.random() < .55:
            for e in cs:
                r = q * .37 * rng.uniform(.9, 1.05); a = np.linspace(0, math.pi / 2, 7); big = rng.random() < .12
                if big: dome(g, r * .95, *e, z, 'dturq' if blue else 'dbrick', .45, 0, 24, 0, 'mud')
                else: g.add(lathe(np.c_[np.maximum(np.cos(a), 1e-3) * r, z + np.sin(a) * r * .78], 16), 'roofmud', t=[*e, 0]); g.add(cyl(.14, z + r * .74, z + r * .95, 6), 'mud', t=[*e, 0])
        else:
            for e in cs:
                k = rng.random(); t = [*(e + rng.normal(0, .2, 2)), z + .06]; M = rotz(rng.normal(0, .15) + (0 if lx > ly else math.pi / 2))
                if k < .34: carpet(g, rng.uniform(1.8, 2.6), q * .55, M, t, rng)
                elif k < .52: tray(g, np.array(t), M, rng)
                elif k < .68: g.put(P[rng.integers(len(P))], rotz(rng.uniform(0, 6)) * 1.1, t, rshift=rng.random())
                elif k < .80: a = np.array([*(e - along * 1.4), z]); b = np.array([*(e + along * 1.4), z]); [g.add(rod(o, o + [0, 0, 1.9], .05, 4), 'wood') for o in (a, b)]; laundry(g, a + [0, 0, 1.85], b + [0, 0, 1.85], rng, 'cloth')
                elif k < .92: g.add(cbox(-.9, .9, -.9, .9, 0, 2.1, .06), 'mud', M, t); g.add(box(-.4, .4, -.93, -.85, .05, 1.7), 'paint', M, t, rnd=rng.random())
                else: [g.add(lathe(np.array([(.16, 0), (.30, .3), (.20, .62), (.24, .7)]) * rng.uniform(.8, 1.2), 8), 'pot', t=np.array(t) + [*rng.uniform(-.9, .9, 2), 0], rnd=rng.random()) for _ in range(5)]
    for (ox, oy, a, Lw, D, z) in ((0, -d / 2, 0, w, None, hs[0]), (0, d / 2, math.pi, w, None, hs[1]), (-w / 2, 0, -math.pi / 2, d - 2 * q, None, hs[2]), (w / 2, 0, math.pi / 2, d - 2 * q, None, hs[3])):      # street walls: a door, few and small windows, beam ends
        M = rotz(a); dr = rng.random() < .6; xs = np.arange(-Lw / 2 + 1.3, Lw / 2 - 1.0, 2.3)
        for j, x in enumerate(xs):
            if dr and j == len(xs) // 2: L, Rr = persian(1.6, 2.7, 6); g.add(pane(L, Rr, -.03), 'paint', M, [ox, oy, 0] + M @ [x, 0, 0], rnd=rng.random()); g.add(trim(L, Rr, [(0, 0), (0, -.16), (.22, -.2), (.26, 0)]), 'tq' if blue else 'bn', M, [ox, oy, 0] + M @ [x, 0, 0])
            elif rng.random() < .55: zz = z - rng.uniform(1.5, 1.9); L, Rr = persian(.7, 1.05, 5); g.add(pane(L, Rr, -.02), 'dark', M, [ox, oy, zz] + M @ [x, 0, 0]); g.add(trim(L, Rr, [(0, 0), (0, -.08), (.1, -.08), (.12, 0)]), 'mud', M, [ox, oy, zz] + M @ [x, 0, 0], rnd=.2)
        for x in np.arange(-Lw / 2 + .6, Lw / 2 - .4, .9): g.add(box(-.07, .07, -.42, 0, 0, .14), 'wood', M, [ox, oy, z - .55] + M @ [x, 0, 0])
    g.add(box(-cw / 2, cw / 2, -cd / 2, cd / 2, -1, .08), 'terrace'); g.add(cbox(-cw * .24, cw * .24, -cd * .17, cd * .17, 0, .42, .05), 'trim'); g.add(box(-cw * .20, cw * .20, -cd * .13, cd * .13, .3, .44), 'pool')
    for a, D, Lw, z in ((0, cd, cw, hs[1]), (math.pi, cd, cw, hs[0]), (math.pi / 2, cw, cd, hs[2]), (-math.pi / 2, cw, cd, hs[3])):      # arches towards the court
        M = rotz(a); n = max(1, int(Lw / 2.3)); hh = min(z - .7, 4.4)
        for j in range(n): x = ((j + .5) / n - .5) * Lw; L, Rr = persian(Lw / n * .66, hh if j == n // 2 else hh * .74, 6); t = M @ [x, D / 2 - .03, 0]; g.add(pane(L, Rr, 0), 'dark', M, t); g.add(trim(L, Rr, [(0, 0), (0, -.1), (.16, -.12), (.2, 0)]), 'tq' if blue and j == n // 2 else 'bn', M, t)
    if rng.random() < .5: g.put(tree('olive', seed % 3 + 30), np.eye(3) * rng.uniform(.8, 1.1), [cw * .33, cd * .3, 0])
    else: g.put(tree('palm', 10 + seed % 2), np.eye(3) * rng.uniform(.7, .95), [-cw * .33, cd * .28, 0])
    if rng.random() < .30: badgir(g, rng.choice([-1, 1]) * (w / 2 - q / 2), d / 2 - q / 2, hs[1], rng.uniform(5.5, 8), rng)
    if rng.random() < .25: u = np.linspace(-.5, .5, 7); U, V_ = np.meshgrid(u, u); z = min(hs) - .1; g.add(grid(np.stack([U * cw * 1.02, V_ * cd * .55 + cd * .2, z - 1.3 * np.cos(U * math.pi) * np.cos(V_ * math.pi)], -1)), 'cloth', rnd=rng.random())
    g.size = (w, d); g.H = hs.max(); return g
def carpet(g, w, l, M, t, rng, sag=0.0):
    a, b = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(-1, 1, 8)); g.add(grid(np.stack([a * w / 2, b * l / 2, .03 + .012 * np.sin(b * 7 + a * 2)], -1)), 'carpet', M, t, rnd=rng.random(), uv=np.c_[a.ravel(), b.ravel()])
def serai(seed, P, camels):
    """Caravanserai: a walled square with round corner towers, stalls round a court, beasts and bales in it. 38 x 38 m."""
    rng = np.random.default_rng(seed); g = B(seed); w, q, h = 38.0, 6.0, 7.6; e = w / 2
    for a in np.arange(4) * TAU / 4:
        M = rotz(a); g.add(box(-e, e, -e, -e + q, h - .2, h), 'roofmud', M); g.add(flat(-e, e, -2, h), 'mud', M, M @ [0, -e, 0], rnd=.5); merlons_ = B(); merlons(merlons_, -e, e, -e + .25, h, .9, 'mud'); g.put(merlons_, M); n = 7; i = e - q; st = 2 * i / n
        for j in range(n): L, Rr = persian(st * .7, 5.2, 7); t = M @ [(j + .5) * st - i, i, 0]; g.add(hole_wall(-st / 2, st / 2, 0, h, L, Rr), 'baked', M, t, rnd=.5); g.add(reveal(L, Rr, 0, 2.4), 'mud', M, t, rnd=.5); g.add(pane(L, Rr, 2.4), 'dark', M, t); g.add(trim(L, Rr, [(0, 0), (0, -.14), (.2, -.16), (.24, 0)]), 'bn', M, t); k = np.linspace(0, math.pi / 2, 7); g.add(lathe(np.c_[np.maximum(np.cos(k), 1e-3) * 1.75, h - .02 + np.sin(k) * 1.3], 14), 'roofmud', t=M @ [(j + .5) * st - i, -e + q / 2, 0])
        g.add(lathe([(3.0, -2), (2.7, h + 1.6), (2.95, h + 1.9), (2.95, h + 2.7), (2.6, h + 2.7), (2.6, h + 1.7), (1e-3, h + 1.7)], 20), 'mud', t=M @ [-e, -e, 0])
    g.put(pishtaq(seed, 10, 12.5, 5.4, 8.5, 3, 'fstar2', True), None, [0, -e - 1.2, 0]); g.add(box(-e + q, e - q, -e + q, e - q, -1, .05), 'gravel'); g.add(cbox(-3, 3, -3, 3, 0, .7, .08), 'trim'); g.add(box(-2.5, 2.5, -2.5, 2.5, .5, .72), 'pool')
    for _ in range(9): a = rng.uniform(0, TAU); r = rng.uniform(6, 11); g.put(camels[rng.integers(len(camels))], rotz(rng.uniform(0, 6)), [r * math.cos(a), r * math.sin(a), 0], rshift=rng.random())
    for _ in range(26): g.add(ball(.45, 7, 5, (1.2, .8, .6)), 'sack', rotz(rng.uniform(0, 3)), [*rng.uniform(-11, 11, 2), .25]); g.put(P[rng.integers(len(P))], rotz(rng.uniform(0, 6)) * 1.1, [*rng.uniform(-11, 11, 2), 0], rshift=rng.random())
    g.size = (w + 4, w + 4); return g
def cypress(seed, n=700):
    rng = np.random.default_rng(seed); g = Geo(seed); H_ = rng.uniform(8.5, 12); t = rng.beta(1.2, 1.5, n); a = rng.uniform(0, TAU, n); r = 1.15 * np.sin(np.clip(t * .96 + .03, 0, 1) ** .62 * math.pi) ** .8 * rng.uniform(.75, 1.06, n); p = np.c_[r * np.cos(a), r * np.sin(a), .7 + t * H_]; u = np.c_[np.cos(a) * .35, np.sin(a) * .35, np.ones(n)] + rng.normal(0, .18, (n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; b = np.cross(u, np.c_[np.cos(a), np.sin(a), 0 * a] + rng.normal(0, .5, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = rng.uniform(.42, .75, n)[:, None]
    g.add((np.stack([p - u * s, p - b * s * .36, p + u * s * 1.3, p + b * s * .36], 1).reshape(-1, 3), [np.arange(4 * n).reshape(n, 4)]), 'leafd', rnd='each'); g.add(tube([[0, 0, -1], [0, 0, 2], [0, 0, H_ * .5]], [.2, .16, .4], 6), 'bark'); return g
def garden(seed, P):
    """Walled garden in four quarters: crossing channels, a tiled pavilion, cypresses and palms. 40 x 40 m."""
    rng = np.random.default_rng(seed); g = B(seed); e = 20.0; cy, pa, ol = cypress(seed), tree('palm', 10 + seed % 2), tree('olive', 30 + seed % 2)
    for a in np.arange(4) * TAU / 4:
        M = rotz(a); g.add(box(-e, e, -e, -e + .6, -2, 2.6), 'mud', M); g.add(box(-e, e, -e - .08, -e + .68, 2.6, 2.85), 'tq', M); g.add(box(-.9, .9, -e + .6, -5, .0, .34), 'trim', M); g.add(box(-.6, .6, -e + .6, -5, .2, .36), 'pool', M); g.add(box(2.6, e - 1.5, -e + 1.5, -2.6, -.5, .16), 'lawn', M)
        for x in np.arange(3.2, e - 1, 3.2): g.put(cy, np.eye(3) * rng.uniform(.6, .85), M @ [2.0 * 1.0, -x - 2.4, 0], rshift=rng.random())
        for _ in range(5): g.put(ol if rng.random() < .6 else pa, np.eye(3) * rng.uniform(.8, 1.1), M @ [rng.uniform(4.5, e - 3), rng.uniform(-e + 3, -4.5), 0], rshift=rng.random())
        for _ in range(10): c = M @ [rng.uniform(3, e - 2), rng.uniform(-e + 2, -3), .3]; leaves(g, c, (.8, .8, .35), 26, .2, str(rng.choice(['bloom', 'leaf', 'olive'])), rng, .5)
        for _ in range(5): g.put(P[rng.integers(len(P))], rotz(rng.uniform(0, 6)) * 1.15, M @ [rng.uniform(-2, 2), -rng.uniform(5, e - 1), 0], rshift=rng.random())
    g.add(box(-e, e, -e, e, -1, .06), 'gravel'); p8 = ngon(8, 5.2, math.pi / 8); g.add(prism(p8, -1, .7), 'trim'); g.many(column(4.2, .22, n=8), np.c_[ngon(8, 4.2, math.pi / 8), np.full(8, .7)]); g.add(prism(ngon(8, 4.9, math.pi / 8), 4.9, 5.7), 'inscr'); g.add(prism(ngon(8, 5.3, math.pi / 8), 5.7, 5.95), 'bn'); dome(g, 3.4, 0, 0, 5.9, 'dturq', .35, 0, 32, 0, 'tq'); g.add(cyl(2.4, .7, 1.1, 8), 'pool'); g.size = (41, 41); return g
def column(h, r, mat='trim', n=10): return Geo().add(lathe([(r * 1.5, 0), (r * 1.5, r * .5), (r * 1.2, r * .7), (r, r * 1.2), (r * .86, h - r * 2.4), (r * 1.15, h - r * 1.6), (r * 1.7, h - r * .45), (r * 1.7, h)], n), mat)
def flat(x0, x1, z0, z1, y=0.0): return np.array([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], float), [np.array([[0, 1, 2, 3]])]
def wall(seed, tower):
    """Fourteen metres of the city wall, outside towards +y."""
    g = B(seed); w, h, d = 14.2, 10.0, 3.2; g.add(prism(np.array([[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2 + .9], [-w / 2, d / 2 + .9]]), -5, h, rect(w, d)), 'mud', rnd=.5); g.add(box(-w / 2, w / 2, -d / 2 + .3, d / 2 - .3, h, h + .05), 'roofmud'); merlons(g, -w / 2, w / 2, d / 2 - .2, h, 1.3, 'mud'); merlons(g, -w / 2, w / 2, -d / 2 + .2, h, 1.0, 'mud')
    for x in np.arange(-w / 2 + 1.2, w / 2, 2.4): g.add(box(x - .12, x + .12, d / 2 + .1, d / 2 + .5, h - 3.2, h - 2.0), 'dark')
    if tower: g.add(lathe([(4.6, -5), (3.8, h + 2.4), (4.2, h + 3.0), (4.2, h + 4.2), (3.7, h + 4.2), (3.7, h + 2.8), (1e-3, h + 2.8)], 24), 'mud', t=[0, d / 2, 0], rnd=.5); a = np.arange(14) * TAU / 14; g.many(B().add(cbox(-.5, .5, -.25, .25, 0, 1.2, .05), 'mud'), np.c_[3.95 * np.cos(a), d / 2 + 3.95 * np.sin(a), np.full(14, h + 4.2)], a + math.pi / 2); (s, uv) = revolve([(4.02, h - .4), (3.92, h + 1.2)], 24); g.add(s, 'dbrick', t=[0, d / 2, 0], uv=uv * [2, 2])
    return g
def gate(seed):
    g = B(seed); g.put(pishtaq(seed, 16, 18, 8, 12.5, 4, 'fstar')); g.put(pishtaq(seed + 1, 16, 18, 8, 12.5, 4, 'fstar2'), rotz(math.pi), [0, 12.4, 0]); [g.put(minaret(seed + i, 25, 1.9, 'dturq'), None, [s * 9.6, 6.2, 0]) for i, s in enumerate((-1, 1))]; return g
def canal(seed, w=2.6, L=12.0):
    """A stretch of the water that runs down every avenue, along y."""
    g = B(seed); [g.add(cbox(*sorted((s * w, s * (w + .7))), -L / 2, L / 2, -1, .35, .06), 'trim') for s in (-1, 1)]; g.add(box(-w, w, -L / 2, L / 2, -1, .06), 'pool'); [g.add(cbox(*sorted((s * (w + .7), s * (w + 4.4))), -L / 2, L / 2, -1, .10, .03), 'terrace') for s in (-1, 1)]; t = np.linspace(0, 1, 6)
    for a in np.arange(5) * TAU / 5: g.add(tube(np.c_[.9 * t * math.cos(a), .9 * t * math.sin(a), .1 + 4.4 * t * (1 - t) * 1.2], .05, 4), 'foam')
    if seed % 2: n = 12; y = np.linspace(-1.3, 1.3, n); x = np.linspace(-w - .7, w + .7, n); g.add(grid(np.stack([np.c_[np.full(n, q), x[::-1], 0 * x][:, [1, 0, 2]] + np.c_[0 * x, 0 * x, .35 + .9 * np.cos(x[::-1] / (w + .7) * math.pi / 2)] + [0, 3.5, 0] for q in (-1.3, 1.3)])), 'trim')
    return g

# ---------------------------------------------------------------- pyramids of pyramids
def block_pyramid(seed, n=6, m=4, wear=.012):
    """One small stepped pyramid, base 1, height .8, with worn courses."""
    rng = np.random.default_rng(seed); k = np.arange(m) / m; e = np.concatenate([np.c_[k, 0 * k], np.c_[1 + 0 * k, k], np.c_[1 - k, 1 + 0 * k], np.c_[0 * k, 1 - k]]) - .5; rows = []
    for i in range(n):
        a, b = 1 - i / n, 1 - (i + 1) / n; z0, z1 = .8 * i / n, .8 * (i + 1) / n; c = .10 / n; j = rng.normal(0, wear, (len(e), 1)); [rows.append(np.c_[e * (q + j * (o > 0)), np.full(len(e), z) + rng.normal(0, wear * .25, len(e)) * (o > 0)]) for q, z, o in ((a - .02 / n, z0, 1), (a - .05 / n, z1 - c, 1), (a - .05 / n - 2 * c, z1, 1), (b + .05 / n, z1, 0))]
    return B(seed).add(grid(np.array(rows), wrap_v=True), 'sstone', rnd=np.repeat(rng.random(4 * n - 1), len(e)))
def sierpinski(seed, depth, units, cap=False):
    """Four pyramids carry a fifth, and each of those is built the same way."""
    rng = np.random.default_rng(seed); C = np.array([[0, 0, 0, 1.0]])
    for _ in range(depth): s = C[:, 3] / 2; C = np.concatenate([np.c_[C[:, 0] + dx * s / 2, C[:, 1] + dy * s / 2, C[:, 2], s] for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1))] + [np.c_[C[:, 0], C[:, 1], C[:, 2] + s * .79, s]])
    g = B(seed); pk = rng.integers(0, len(units), len(C)); top = C[:, 2].argmax()
    for j, u in enumerate(units): q = C[pk == j]; g.many(u, q[:, :3] - [0, 0, 0], rng.integers(0, 4, len(q)) * math.pi / 2, q[:, 3] * 1.03)
    if cap: n = 7; s = .125 * 1.10; z = .79 * .875 - .006; h = .80 - z + .012; a = np.repeat(1 - np.arange(n) / n, 2)[1:]; g.add(lathe([(s * .735, z), *[(s * .72 * max(q, 1e-3), z + h * (j // 2 + j % 2) / n) for j, q in enumerate(a, 1)], (1e-3, z + h)], 4, TAU / 8, TAU / 8 + TAU), 'gleaf')      # the top eighth is cased in gilded courses
    return g
def mesa(seed):
    """A worn table of rock for the far edge, about 1 across and .55 high."""
    rng = np.random.default_rng(seed); n = 90; a = np.arange(n) * TAU / n; x = a / TAU * 9; r0 = .46 * (1 + .22 * (fbm(x, 0 * x + seed, seed, 3, 9) - .5) * 2) * np.where(np.cos(a * 2) > 0, 1.1, .9); rows = []
    for z, k, rough in ((-.3, 1.5, .02), (.0, 1.28, .03), (.12, 1.08, .05), (.16, 1.0, .07), (.30, .96, .08), (.34, .90, .07), (.47, .87, .08), (.52, .83, .05), (.54, .5, .02), (.55, 1e-3, 0)): rr = r0 * k * (1 + rough * 2 * (fbm(x * 3, np.full(n, z * 3.0 + seed), seed + 5, 3, 27) - .5) * 2); rows.append(np.c_[rr * np.cos(a), rr * np.sin(a), np.full(n, z)])
    return B(seed).add(grid(np.array(rows), wrap_v=True), 'sstone', rnd='each')
