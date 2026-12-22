"""The turf: one crack-free ground mesh, grass, flowers, reeds, and the flooded rice terraces."""
import math
from kit import *
from terrain_lib import *
import terrain_map as T, terrain_mat as MT
R0, RW, RN = L.R0, L.RW, L.RN
_Z = None
def rough_z(x, y):
    """Ground height to within a few metres, very fast."""
    global _Z
    if _Z is None: X, Y = np.meshgrid(np.arange(-352, 361, 4.0), np.arange(-288, 301, 4.0)); _Z = T.ground(X, Y)
    return _Z[np.clip(np.round((np.asarray(y) + 288) / 4).astype(int), 0, _Z.shape[0] - 1), np.clip(np.round((np.asarray(x) + 352) / 4).astype(int), 0, _Z.shape[1] - 1)]
def mesh(W):
    def want(x, y, s):
        P = np.c_[x, y, rough_z(x, y)]; d = np.maximum(near(W, P) - s * .7, 0); see = seen(W, P, s * .8 + 1); b = np.where(see, np.clip(d * .0085, .125, 5), np.clip(d * .02, 2.4, 8)); r, a = L.polar(x, y); q = L.sq(x, y); w = L.in_town(a); b = np.where((w > .4) & (r > 66) & (r < 190), np.maximum(b, .25), b); h = s * .72; fine = np.where(see, np.where(d < 50, .25, np.where(d < 95, .5, 1.0)), 2.0); f = np.full(len(x), 99.0)
        t = (r - R0) % RW; town = (w > .4) & (r > R0 - 2) & (r < R0 + RN * RW + 2 + h); f = np.where(town & (np.minimum(np.abs(t - (RW - 1.42)), np.abs(t + 1.42)) < h + .5), fine, f); f = np.where(town & (np.abs(t - T.STREET0) < h + .2), np.where(d < 60, .25, np.where(d < 200, 1.0, 2.0)), f)
        for e in (23.35, 36.35, 49.35, 59.9): f = np.where(np.abs(q - e) < h * 1.1 + .5, np.minimum(f, np.maximum(fine, .5)), f)
        rv = np.abs(L.river(x, y) - L.river_width(r) / 2 - .4); f = np.where((rv < h + .4) & (r < 208), np.minimum(f, fine), f); f = np.where((L.river(x, y) < 12 + h) & (np.abs(r - 198) < 10 + h), np.minimum(f, fine), f); dr = np.hypot((x - L.RICE[0]) / 58, (y - L.RICE[1]) / 78); f = np.where((dr < 1.1 + h / 58) & (dr > .93 - h / 58), np.minimum(f, np.where(see, np.clip(d * .004, .35, 1.0), 2.0)), f)
        j = np.where(dr < 1.12 + h / 58)[0]      # paddies: fine only along the banks, coarse under the flat water
        if len(j):
            o = h[j] + .75 if np.ndim(h) else h + .75; S = [T.rice_shape(x[j] + a * o, y[j] + b * o) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, -.7), (.7, -.7), (-.7, .7))[:: 1 if s > 1 else 2]]; line = np.any([(q[1] != S[0][1]) | (q[5] > .02) for q in S], 0); f[j] = np.where(line, np.minimum(f[j], np.where(see[j], np.where((d[j] < 230) & (W.shot != 'finale'), .25, .5), 2.0)), f[j]); b[j] = np.where(line | (dr[j] > .93), b[j], np.maximum(b[j], 2.0))
        td, _ = L.seg_dist(x, y, L.TORII_PATH); f = np.where(td < 6 + h, np.minimum(f, np.where(see, np.clip(d * .004, .3, 1.0), 2.0)), f); f = np.where(np.abs(np.hypot(x - L.SHRINE_ISLET[0], y - L.SHRINE_ISLET[1]) - 10.5) < 2 + h, np.minimum(f, fine), f); f = np.where(np.abs(L.outfall(x, y)) < h + 1.5, np.minimum(f, np.where(see, np.where(d < 130, .5, 1.0), 2.0)), f); f = np.where(np.abs(L.edge(x, y) - 1) < h * 1.2 + 3, np.minimum(f, np.where(see, np.clip(d * .0052, .25, 2.0), 4.0)), f); f = np.where(np.abs(L.lake(x, y)) < h * 1.3 + 2, np.minimum(f, np.where(see, np.clip(d * .006, .2, 1.0), 2.0)), f)
        dt = np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]); f = np.where((dt > 36 - h) & (dt < 93 + h), np.minimum(f, np.where(see, np.where(d < 110, .5, 1.0), 2.0)), f)
        return np.minimum(b, f)
    x, y, Q, F = quadtree(-352, -288, 45, 37, 16.0, 7, want); z = T.ground(x, y); k = L.edge(x, y) > -1.4; V, (Q, F), _ = tidy(np.c_[x, y, z], [Q[k[Q].all(1)], F[k[F].all(1)]]); c = 4.5; low = np.mean([T.ground(V[:, 0] + a, V[:, 1] + b) for a, b in ((c, 0), (-.5 * c, .87 * c), (-.5 * c, -.87 * c))], 0) - V[:, 2]; put(W, 'ground', V, [Q, F], [MT.ground(W)], True, dict(hollow=np.clip(low * 1.6, -1, 1))); return len(V)

# ---------------------------------------------------------------- plants
def tuft(seed, n, rad, hgt, wid, seg=3, lean=.5, spread=1.0):
    """A clump of real grass blades."""
    rg = np.random.default_rng(seed); a, r = rg.uniform(0, 6.28, n), rad * np.sqrt(rg.random(n)); p = np.c_[r * np.cos(a), r * np.sin(a)]; d = a + rg.normal(0, 1.0, n); h = hgt * rg.uniform(.45, 1.15, n) * (1 - .25 * r / rad); w = wid * rg.uniform(.7, 1.3, n); le = lean * rg.uniform(.15, 1.2, n) * h * (.5 + .7 * r / rad); t = np.linspace(0, 1, seg + 1); V = []; H = []
    fx = np.arctan2(np.sin(d), np.cos(d)) + math.pi / 2 + rg.normal(0, .5, n)
    for i, s in enumerate(t):
        c = np.c_[p + np.c_[np.cos(d), np.sin(d)] * (le * s ** 1.9)[:, None], h * (s - .22 * s ** 3 * lean) - .02]; ww = (w * (1 - s ** 1.6) * .5)[:, None] * np.c_[np.cos(fx), np.sin(fx), np.zeros(n)]
        if i < seg: V += [c - ww, c + ww]; H += [s, s]
        else: V.append(c); H.append(1.0)
    m = len(V); V = np.stack(V, 1); b = np.arange(n)[:, None] * m; Q = np.concatenate([b + np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]]) for i in range(seg - 1)]) if seg > 1 else np.zeros((0, 4), int); F = b + np.array([[2 * seg - 2, 2 * seg - 1, 2 * seg]]); return V.reshape(-1, 3), [Q, F], dict(h=np.tile(H, n), v=np.repeat(rg.random(n), m))
def flower(seed, kind):
    """0 dandelion, 1 white daisy, 2 violet, 3 clover. Returns V, faces, material index, attributes."""
    rg = np.random.default_rng(seed); g = Pile(); mi = []; h = (.13, .22, .10, .12)[kind]
    for j in range(rg.integers(2, 5)):
        b = np.r_[rg.normal(0, .05, 2), 0]; ln = np.r_[rg.normal(0, .02, 2), h * rg.uniform(.7, 1.2)]; w = np.array([.0022, 0, 0]); g.add(np.array([b - w, b + w, b + ln + w, b + ln - w]), [[0, 1, 2, 3]], np.zeros((0, 3)), dict(h=np.full(4, .6), v=np.full(4, .5))); mi.append(0); c = b + ln; n = (13, 11, 5, 9)[kind]; R = (.020, .019, .012, .011)[kind] * rg.uniform(.85, 1.2); up = (.35, .15, .5, .9)[kind]; tl = rg.normal(0, .35, 2)
        for q in range(2 if kind in (0, 3) else 1):
            a = np.arange(n) / n * 6.283 + q * .3; rr = R * (1 - .35 * q); pw = rr * (2.6 / n if kind != 2 else .55); o = np.c_[np.cos(a), np.sin(a), np.full(n, up)]; s = np.c_[-np.sin(a), np.cos(a), np.zeros(n)]; V = np.stack([c + o * rr * .08 + (0, 0, q * .004), c + o * rr * .7 - s * pw, c + o * rr * (1, 1, .8), c + o * rr * .7 + s * pw], 1).reshape(-1, 3); V[:, 2] += (V[:, :2] - c[:2]) @ tl; g.add(V, np.arange(4 * n).reshape(-1, 4), np.zeros((0, 3)), dict(h=np.ones(4 * n), v=np.repeat(rg.random(n), 4))); mi += [1] * n
        if kind == 1: a = np.arange(6) / 6 * 6.283; V = np.r_[np.c_[np.cos(a) * .005, np.sin(a) * .005, np.full(6, .004)] + c, [c + (0, 0, .007)]]; V[:, 2] += (V[:, :2] - c[:2]) @ tl; g.add(V, [[0, 1, 2, 6], [2, 3, 4, 6], [4, 5, 0, 6]], np.zeros((0, 3)), dict(h=np.ones(7), v=np.ones(7))); mi += [2] * 3
    V, F, A = g.get(); return V, F, np.array(mi), A
def fringe(W):
    """Long grass hanging over the broken lip of the island, and rough grass on the side islands."""
    m = MT.blade(W, 'meadow', MT.MEADOW, .42); rg = np.random.default_rng(12); lo, hi = np.array([-346, -282.]), np.array([352, 290.]); wide = W.shot in ('fly_in', 'finale') or near(W, [[0, 0, 9]])[0] > 300; st = 2.0 if wide else .72; nx, ny = ((hi - lo) / st).astype(int); I, J = np.meshgrid(np.arange(nx), np.arange(ny)); x, y = lo[0] + (I.ravel() + rg.random(nx * ny)) * st, lo[1] + (J.ravel() + rg.random(nx * ny)) * st; q = np.abs(np.hypot(x / L.AX, y / L.AY) - 1.05) < .32; x, y = x[q], y[q]; P = np.c_[x, y, np.full(len(x), 9.0)]; k = (near(W, P) < 340) & seen(W, P, 3); P = P[k]
    if len(P): e = par(L.edge, P[:, 0], P[:, 1]); k = (e > -.5) & (e < 6.5) & (L.outfall(P[:, 0], P[:, 1]) > .3) & (n3(P[:, 0] / 6, P[:, 1] / 6, 0, 104) > -.42); P, e = P[k], e[k]; P[:, 2] = T.ground(P[:, 0], P[:, 1])
    N = len(P)
    if N: gx, gy = T.ground(P[:, 0] + .6, P[:, 1]) - P[:, 2], T.ground(P[:, 0], P[:, 1] + .6) - P[:, 2]; yaw = np.arctan2(-gy, -gx) + rg.normal(0, .5, N); pr = [put(W, f'fringe{i}', *(lambda q: (q[0], q[1], [m], False, q[2]))(droop(i)), proto=True) for i in range(5)]; W.instances('fringe', pr, P, np.c_[np.ones((N, 2)), rg.uniform(.7, 1.3, N)] * rg.uniform(.75, 1.35, N)[:, None] * (1.95 if wide else 1.1), yaw, rg.integers(0, 5, N), rg.random(N))
    pr = None
    for i, (cx, cy, cz, a, b, dep, _) in enumerate(L.ISLETS):
        d = float(near(W, [[cx, cy, cz]])[0])
        if d > 430 or not seen(W, [[cx, cy, cz]], max(a, b))[0]: continue
        import terrain_rock; X, Y, H, u = W._islets[i][3:7]; j = np.where((u < 1.0) & (u > .05))[0]; w = u[j]; j = rg.choice(j, int(a * b * 3.14 * (1.6 if d < 200 else .6)), p=w / w.sum()); s = max(a, b) * .02; P = np.c_[X[j] + rg.normal(0, s, len(j)), Y[j] + rg.normal(0, s, len(j)), H[j] - .02]; lush = n3(P[:, 0] / 5, P[:, 1] / 5, 0, 101); k = lush > -.35; P, lush = P[k], lush[k]; N = len(P); pr = pr or [put(W, f'isle_grass{q}', *(lambda q: (q[0], q[1], [m], False, q[2]))(tuft(340 + q, 40, .5, .34, .04, 1, .8)), proto=True) for q in range(4)]; W.instances(f'isle_grass_{i}', pr, P, np.c_[np.ones((N, 2)), .8 + .7 * lush], np.c_[rg.normal(0, .08, (N, 2)), rg.uniform(0, 6.28, N)], rg.integers(0, 4, N), rg.random(N))
def clover(seed):
    """A patch of clover: three round leaflets on each stalk and a few white heads."""
    rg = np.random.default_rng(seed + 500); g = Pile(); n = 46; r = .30 * np.sqrt(rg.random(n)); a = rg.uniform(0, 6.283, n); c = np.c_[r * np.cos(a), r * np.sin(a), rg.uniform(.035, .085, n) * (1.25 - r)]; mi = []
    for k in range(3): t = rg.uniform(0, 6.283) + a + k * 2.094; s = rg.uniform(.014, .022, n)[:, None]; o = np.c_[np.cos(t), np.sin(t), rg.uniform(-.15, .3, n)]; q = np.c_[-np.sin(t), np.cos(t), np.zeros(n)]; g.add(np.stack([c, c + o * s * .9 - q * s * .62, c + o * s * 1.55, c + o * s * .9 + q * s * .62], 1).reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), np.zeros((0, 3)), dict(h=np.tile([.35, .8, 1, .8], n), v=np.repeat(rg.random(n) * .5, 4))); mi += [0] * n
    for _ in range(rg.integers(2, 6)):
        p = np.r_[rg.normal(0, .14, 2), rg.uniform(.07, .12)]; u, v = np.meshgrid(np.arange(6) / 6 * 6.283, np.linspace(.2, 2.6, 4)); V = np.c_[(np.sin(v) * np.cos(u)).ravel(), (np.sin(v) * np.sin(u)).ravel(), np.cos(v).ravel()] * .011 + p; F = sheet(6, 4, True); g.add(V, F, np.zeros((0, 3)), dict(h=np.ones(24), v=np.ones(24))); mi += [1] * len(F)
    V, F, A = g.get(); return V, F, np.array(mi), A
def specks(seed, kind):
    """A drift of small wild flowers for the middle distance, seen only as dots of colour."""
    rg = np.random.default_rng(seed + 700); n = 22; c = np.c_[rg.normal(0, .55, (n, 2)), rg.uniform(.16, .36, n)]; s = rg.uniform(.022, .042, n)[:, None] * (1.0, 1.15, .8)[kind]; a = rg.uniform(0, 6.283, n); t = np.c_[np.cos(a), np.sin(a), rg.normal(0, .35, n)]; b = np.c_[-np.sin(a), np.cos(a), rg.normal(0, .35, n) + .35]; return np.stack([c - t * s, c - b * s, c + t * s, c + b * s], 1).reshape(-1, 3), [np.arange(4 * n).reshape(-1, 4)], dict(h=np.ones(4 * n), v=np.repeat(rg.random(n), 4))
def droop(seed):
    """A tuft that leans out along +X and hangs down."""
    rg = np.random.default_rng(seed + 900); n, seg = 34, 3; p = np.c_[rg.normal(0, .16, n), rg.normal(0, .32, n), np.zeros(n)]; ln = rg.uniform(.4, 1.05, n); a = rg.normal(0, .55, n); w = rg.uniform(.02, .042, n); V, H = [], []
    for s in np.linspace(0, 1, seg + 1): c = p + np.c_[np.cos(a) * ln * (.75 * s), np.sin(a) * ln * (.75 * s), ln * (.42 * s - 1.05 * s ** 2.2) + .02]; o = np.c_[-np.sin(a), np.cos(a), np.zeros(n)] * (w * (1 - .85 * s) * .5)[:, None]; V += [c - o, c + o]; H += [s, s]
    m = len(V); V = np.stack(V, 1); b = np.arange(n)[:, None] * m; Q = np.concatenate([b + np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]]) for i in range(seg)]); return V.reshape(-1, 3), [Q], dict(h=np.tile(H, n), v=np.repeat(rg.random(n), m))
def reed(seed):
    rg = np.random.default_rng(seed); V, F, A = tuft(seed, 30, .34, 1.55, .022, 4, .38); g = Pile(); g.add(V, F[0], F[1], A)
    for _ in range(4): p = np.r_[rg.normal(0, .2, 2), 0]; h = rg.uniform(1.2, 1.7); w = .006; q = np.array([(p[0] + a * r, p[1] + b * r, z) for z, r in ((0, w), (h * .82, w), (h * .83, .022), (h, .016)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); g.add(q, sheet(4, 4, True), np.zeros((0, 3)), dict(h=np.repeat([.1, .3, .05, .05], 4), v=np.full(16, .95)))
    return g.get()
def lattice(W, step, rad, far0, far1, seed):
    """Jittered points on the ground whose distance to the camera path is between far0 and far1 and that are in view, thinned with soft borders."""
    lo = np.maximum(W.cams[:, :2].min(0) - far1, (-346, -282)); hi = np.minimum(W.cams[:, :2].max(0) + far1, (352, 290))
    if (hi <= lo).any(): return np.zeros((0, 3)), np.zeros(0)
    nx, ny = (np.ceil((hi - lo) / step)).astype(int); i, j = np.meshgrid(np.arange(nx) + int(lo[0] // step), np.arange(ny) + int(lo[1] // step)); i, j = i.ravel(), j.ravel(); rnd = lambda s: (lambda v: v - np.floor(v))(np.sin(i * 12.9898 + j * 78.233 + s * 37.719 + seed) * 43758.5453)
    x, y = (i + rnd(1)) * step, (j + rnd(2)) * step; z = rough_z(x, y); P = np.c_[x, y, z]; d = near(W, P) * (.8 + .45 * rnd(3)); k = (d >= far0) & (d < far1) & seen(W, P, rad + 2.5); return P[k], rnd(4)[k]
def allowed(P, bare=.5):
    """0..1 how well grass grows at each point."""
    x, y = P[:, 0], P[:, 1]; m = 1 - np.maximum.reduce([T.samp('earth', x, y) * 1.25, T.samp('gravel', x, y) * 1.15, T.samp('wet', x, y) * 1.3, T.samp('soil', x, y) * .85]); m = np.clip(m, 0, 1); m *= (L.edge(x, y) > 1.2) & (L.lake(x, y) > .9) & (L.outfall(x, y) > .4); r, a = L.polar(x, y); m *= (r > R0 + RW * RN - .5) | (L.in_town(a) < .85); m *= ~T.in_house(x, y, .1)
    for px, py, t in L.PICNIC: dx, dy = x - px, y - py; m *= ~((np.abs(dx * math.cos(t) + dy * math.sin(t)) < 1.86) & (np.abs(-dx * math.sin(t) + dy * math.cos(t)) < 1.41))
    k = np.abs(x - L.RICE[0]) < 70; q = np.where(k & (np.abs(y - L.RICE[1]) < 95))[0]
    if len(q): dr, *_, up, bank, _ = T.rice_shape(x[q], y[q]); m[q] = np.where(dr < .985, np.clip(np.maximum(bank * 1.2 - .5, (up > .05) & (up < .97)), 0, 1) * .4, m[q])
    return m
def sway(W, ob, pos, rot, amp):
    """Soft gusts running over the grass from the west."""
    ph = pos[:, 0] * .55 + pos[:, 1] * .23; ph2 = pos[:, 0] * .13 - pos[:, 1] * .17; base = np.array(rot, 'f4')
    c, s_ = np.cos(base[:, 2]), np.sin(base[:, 2]); ax, ay = -.37 * c + .93 * s_, .37 * s_ + .93 * c      # lean away from the sun side, whatever way each clump is turned
    def tick(fr): g = amp * (.55 + .45 * np.sin(.9 * fr['t'] - ph2)) * (.6 + np.sin(2.6 * fr['t'] - ph)); R = base.copy(); R[:, 0] += g * ax; R[:, 1] += g * ay; W.move_instances(ob, rot=R)
    W.tick.append(tick)
def grass(W):
    G = MT.blade(W, 'grass', MT.LAWN, .45); D = MT.blade(W, 'meadow', MT.MEADOW, .42); count = {}
    #      name  step  spread near far  blades radius height width segments material versions
    bands = (('lawn', .105, .1, 0, 10, 26, .10, .125, .0058, 3, G, 7), ('turf', .21, .3, 10, 30, 34, .20, .15, .0095, 2, G, 6), ('sward', .5, .5, 30, 85, 40, .42, .24, .022, 2, D, 5), ('tufts', 1.9 if W.shot == 'finale' else 1.5, 1.4, 85, 170, 74, 1.25, .40, .06, 1, D, 5), ('clumps', 3.7 if W.shot == 'finale' else 3.2, 3, 170, 430, 90, 2.5, .42, .11, 1, D, 5))
    for b, (nm, st, rad, d0, d1, n, r, h, w, sg, m, nv) in enumerate(bands):
        P, u = lattice(W, st, rad, d0, d1, 11 + b)
        if not len(P): continue
        a = allowed(P); lush = n3(P[:, 0] / 7, P[:, 1] / 7, 0, 101) * .5 + n3(P[:, 0] / 1.7, P[:, 1] / 1.7, 0, 102) * .35; k = u < np.clip(a * 1.35, 0, 1) * np.clip(.93 + .5 * lush, .25, 1); P, a, lush = P[k], a[k], lush[k]; N = len(P)
        if not N: continue
        P[:, 2] = T.ground(P[:, 0], P[:, 1]); s = np.abs(T.ground(P[:, 0] + .7, P[:, 1]) - P[:, 2]); k = (s < 1.6) | (L.edge(P[:, 0], P[:, 1]) < 9); P, a, lush = P[k], a[k], lush[k]; N = len(P); rg = np.random.default_rng(b); hv = np.hypot(P[:, 0] - L.HERO_TREE[0], P[:, 1] - L.HERO_TREE[1]); sc = np.clip(.85 + 1.15 * lush, .4, 1.9) * (.62 + .38 * a) * np.where(hv < 30, 1.0, 1.35) * rg.uniform(.8, 1.2, N); rot = np.c_[rg.normal(0, .06, (N, 2)), rg.uniform(0, 6.28, N)].astype('f4')
        pr = [put(W, f'{nm}{i}', *(lambda q: (q[0], q[1], [m], False, q[2]))(tuft(200 + 10 * b + i, n, r, h, w, sg, .75)), proto=True) for i in range(nv)]; ob = W.instances(nm, pr, P, np.c_[np.full((N, 2), 1.0) * rg.uniform(.9, 1.25, N)[:, None], sc], rot, rg.integers(0, nv, N), np.clip(.5 + .55 * n3(P[:, 0] / 11, P[:, 1] / 11, 0, 103) + rg.normal(0, .12, N), 0, 1)); count[nm] = N
        if W.shot in ('picnic',) and b < 2: sway(W, ob, P, rot, .07)
    P, u = lattice(W, .30, .3, 0, 34, 31)
    if len(P):
        a = allowed(P); q = n3(P[:, 0] / 4.5, P[:, 1] / 4.5, 0, 111); k = (a > .55) & (u < .55 * ss(.12, .6, q) + .012); P = P[k]; N = len(P)
        if N:
            P[:, 2] = T.ground(P[:, 0], P[:, 1]); rg = np.random.default_rng(5); kd = np.where(rg.random(N) < .7, np.clip(((n3(P[:, 0] / 9, P[:, 1] / 9, 0, 112) + .55) * 3.4).astype(int), 0, 3), rg.integers(0, 4, N)); stem = MT.blade(W, 'stem', [(.2, '46602a'), (.8, '6d8038')], .3); col = [W.mat(f'petal{i}', lambda n, c=c: n('ShaderNodeMixShader', {0: .3, 1: MT.pbr(n, srgb(c), .6), 2: n('ShaderNodeBsdfTranslucent', {0: srgb(c)})})) for i, c in enumerate(('e0b02a', 'e9e3d6', '7d62a0', 'ddd2cf'))]; eye = W.plain('eye', 'c99a2c', .8); pr = []
            for i in range(12): V, F, mi, A = flower(i, i % 4); pr.append(put(W, f'flower{i:02d}', V, F, [stem, col[i % 4], eye], False, A, mi, proto=True))
            W.instances('flowers', pr, P, rg.uniform(.9, 1.35, N), np.c_[rg.normal(0, .1, (N, 2)), rg.uniform(0, 6.28, N)], kd + 4 * rg.integers(0, 3, N), rg.random(N)); count['flowers'] = N
    P, u = lattice(W, .36, .3, 0, 24, 33)
    if len(P):
        q = n3(P[:, 0] / 3.4, P[:, 1] / 3.4, 0, 115); P = P[(allowed(P) > .6) & (u < 1.1 * ss(.10, .42, q))]; N = len(P)
        if N: P[:, 2] = T.ground(P[:, 0], P[:, 1]); rg = np.random.default_rng(6); lm = MT.blade(W, 'clover', [(.15, '27552f'), (.5, '3f7142'), (.9, '6a9155')], .35); hm = W.plain('clover_head', 'e6e0d2', .8); pr = [put(W, f'clover{i}', *(lambda q: (q[0], q[1], [lm, hm], False, q[3], q[2]))(clover(i)), proto=True) for i in range(4)]; W.instances('clover', pr, P, rg.uniform(.9, 1.45, N), np.c_[rg.normal(0, .05, (N, 2)), rg.uniform(0, 6.28, N)], rg.integers(0, 4, N), rg.random(N)); count['clover'] = N
    P, u = lattice(W, 1.7, .8, 30, 130, 35)
    if len(P):
        q = n3(P[:, 0] / 10, P[:, 1] / 10, 0, 116); P = P[(allowed(P) > .6) & (u < .85 * ss(.05, .5, q) + .03)]; N = len(P)
        if N: P[:, 2] = T.ground(P[:, 0], P[:, 1]); rg = np.random.default_rng(8); cm = [W.mat(f'speck{i}', lambda n, c=c: MT.pbr(n, srgb(c), .7)) for i, c in enumerate(('ece6d8', 'e9c23c', 'a184c4'))]; pr = [put(W, f'speck{i}', *(lambda q: (q[0], q[1], [cm[i % 3]], False, q[2]))(specks(i, i % 3)), proto=True) for i in range(6)]; kd = np.clip(((n3(P[:, 0] / 16, P[:, 1] / 16, 0, 117) + .5) * 3).astype(int), 0, 2); W.instances('specks', pr, P, rg.uniform(.8, 1.4, N), rg.uniform(0, 6.28, N), kd + 3 * rg.integers(0, 2, N), rg.random(N)); count['specks'] = N
    rg = np.random.default_rng(71); x, y = rg.uniform(-150, 120, 60000), rg.uniform(-165, -28, 60000); l = L.lake(x, y); k = (l > -1.5) & (l < .9) & (n3(x / 11, y / 11, 0, 121) + .25 * rg.normal(size=len(x)) > .22); x, y = x[k], y[k]; r, a = L.polar(x, y); k = (np.min([np.hypot(x - d[0], y - d[1]) for d in L.DOCKS], axis=0) > 4) & (np.abs(L.adiff(a, L.GRAND_STAIR)) * r * math.pi / 180 > 8) & (L.outfall(x, y) > 1.5) & (L.river(x, y) > 7) & (np.hypot(x + 131, y + 87) > 4); x, y = x[k], y[k]; N = len(x)
    if N: pr = [put(W, f'reed{i}', *(lambda q: (q[0], q[1], [MT.blade(W, 'reed', [(.15, '4b5a28'), (.45, '7c7a3c'), (.7, 'a08b52'), (.95, '5a3d26')], .3)], False, q[2]))(reed(i)), proto=True) for i in range(5)]; W.instances('reeds', pr, np.c_[x, y, T.ground(x, y) - .05], np.c_[np.ones((N, 2)), rg.uniform(.55, 1.15, N)], rg.uniform(0, 6.28, N), rg.integers(0, 5, N), rg.random(N)); count['reeds'] = N
    print('  turf', count, flush=True)
def pebbles(W):
    """Small stones on bare earth, gravel and the shore, close to the camera only."""
    P, u = lattice(W, .13, .1, 0, 16, 51)
    if not len(P): return
    x, y = P[:, 0], P[:, 1]; b = np.maximum.reduce([.55 * T.samp('earth', x, y), T.samp('gravel', x, y), 1.1 * T.samp('wet', x, y), .4 * T.samp('soil', x, y)]); r, a = L.polar(x, y); t = (r - R0) % RW; town = (r > R0) & (r < R0 + RN * RW) & (L.in_town(a) > .9); k = (u < b * .55 + .012) & ~(town & (t > 10.2)) & ~T.in_house(x, y, .2) & (L.river(x, y) > L.river_width(r) / 2 + .6)
    for px, py, tn in L.PICNIC: k &= np.hypot(x - px, y - py) > 2.2
    P = P[k]; N = len(P)
    if N: rg = np.random.default_rng(8); P[:, 2] = T.ground(P[:, 0], P[:, 1]); m = MT.stone(W, 'pebble', .12, .95); pr = [put(W, f'pebble{i}', *(lambda b: (b[0], [b[1]], [m], True, b[3]))(boulder(30 + i, 10, 7)), proto=True) for i in range(6)]; W.instances('pebbles', pr, P, .018 + .075 * rg.random(N) ** 3, np.c_[rg.normal(0, .3, (N, 2)), rg.uniform(0, 6.28, N)], rg.integers(0, 6, N), rg.random(N))
def rice(W):
    g = 1.0 if W.shot == 'finale' else .5; x, y = np.arange(152, 286, g), np.arange(-116, 72, g); X, Y = np.meshgrid(x, y); dr, i, lev, down, up, bank, pid = (q.reshape(X.shape) for q in par(T.rice_shape, X.ravel(), Y.ravel())); lev = np.maximum(lev, 12); V, F = grid(x, y, lev - .035); ok = (dr < .99).ravel(); li = i.ravel(); F = F[ok[F].all(1) & (np.ptp(li[F], 1) == 0) & (up.ravel()[F].min(1) < .5)]; V, (F,), _ = tidy(V, [F]); put(W, 'paddy', V, [F], [MT.paddy(W)], True)
    d = float(near(W, [[*L.RICE, 20]])[0]); far = d > 130; st = 1.84 if far else .92; x, y = np.arange(152, 286, st), np.arange(-116, 72, st); X, Y = np.meshgrid(x, y); X, Y = X.ravel(), Y.ravel(); dr, i, lev, down, up, bank, pid = T.rice_shape(X, Y); yaw = .5 * n3(pid * .37, pid * .11, 0, 131) + 1.2; k = (dr < .975) & (up < .01) & (bank < .05) & (down > (1.25 if far else .8)); P = np.c_[X, Y, np.maximum(lev, 12) - .1][k]; yaw = yaw[k]; k = seen(W, P, 2); P, yaw = P[k], yaw[k]; N = len(P)
    if not N: return
    m = MT.blade(W, 'seedling', [(.2, '44733a'), (.5, '688f48'), (.85, 'a2b661')], .4); pr = []
    for s in range(4):
        rg = np.random.default_rng(s); g = Pile()
        for u in np.arange(-.77, .9, .31) if far else (-.31, 0, .31):
            for v in np.arange(-.83, .9, .185) if far else np.arange(-.4, .5, .185): q = tuft(int(rg.integers(1 << 20)), 7, .03, .30, .014, 1, .8); g.add(q[0] + (u + rg.normal(0, .015), v + rg.normal(0, .015), 0), q[1][0], q[1][1], q[2])
        V, F, A = g.get(); pr.append(put(W, f'seedlings{s}', V, F, [m], False, A, proto=True))
    rg = np.random.default_rng(4); W.instances('seedlings', pr, P, np.c_[np.ones((N, 2)), rg.uniform(.8, 1.25, N)], yaw, rg.integers(0, 4, N), rg.random(N))
def build(W): n = mesh(W); rice(W); grass(W); pebbles(W); return n
