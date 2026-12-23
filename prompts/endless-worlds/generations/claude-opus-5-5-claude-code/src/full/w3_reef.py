"""World 3 helper: the lie of the land. Two reef ridges wind in to the centre with sand rivers between them, every size bigger by the same share of its distance.
f says where a point lies across one turn: 0 to .28 sand, then up the inner wall, over the flat top, and down the outer wall just before 1."""
from w3_coral import *
ARMS, WIND, PHASE = 2, 5.5, .30
S0, S1, T0, T1 = .27, .40, .89, 1.0                  # where the walls stand
COURT = .66                                          # round the clam the ridges stop and the sand lies open

def warp(th, lr): return .045 * np.sin(3 * th + 1.7 * lr + 1) + .028 * np.sin(5 * th - 2.3 * lr) + .012 * np.sin(13 * th + 6 * lr)
def spiral(th, lr): s = (ARMS * th + WIND * lr) / TAU + PHASE + warp(th, lr); return s % 1, np.floor(s).astype(int)
def theta(f, lr, arm=0):
    """Angle of the point f across turn 'arm' at log distance lr."""
    f, lr = np.broadcast_arrays(np.asarray(f, float), np.asarray(lr, float)); th = (TAU * (f + arm - PHASE) - WIND * lr) / ARMS
    for _ in range(6): th = (TAU * (f + arm - PHASE - warp(th, lr)) - WIND * lr) / ARMS
    return (th + math.pi) % TAU - math.pi
def cnoise(th, lr, px, seed, oct=3): return fbm((np.asarray(th) / TAU + .5) * px, np.asarray(lr) * px / TAU + 40, seed, oct, px)
PADS = []                                            # flattened places: x, y, radius, height
def base_z(r): return -.278 - .050 * np.clip(r - .5, 0, None)
def ground(x, y, fine=True, full=False):
    """Height of the reef at x, y (world units)."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); r = np.maximum(np.hypot(x, y), 1e-4); lr = np.log(r); th = np.arctan2(y, x); f, arm = spiral(th, lr); amp = ss(COURT, COURT * 1.9, r); w1, w2 = ss(S0, S1, f), 1 - ss(T0, T1, f); up = w1 * w2
    H = .128 * (1 + .24 * np.sin(th + 1.1 * lr) + .16 * np.sin(2 * th - 2.7 * lr + 2)); t = up * 3; st = (np.floor(t) + ss(.30, .72, t % 1)) / 3; st = up * .4 + st * .6; n1 = cnoise(th, lr, 22, 5, 3) - .5; crack = np.abs(cnoise(th, lr, 34, 9, 2) - .5) * 2; wall = np.clip(4 * up * (1 - up), 0, 1)
    flat = 0.0 * r
    for px, py, pr, _ in PADS: flat = np.maximum(flat, 1 - ss(pr * .9, pr * 1.35, np.hypot(x - px, y - py)))
    rock = ss(.04, .35, up) * amp; z = amp * H * st + rock * (.050 * n1 * (1 - flat) - .020 * wall * (1 - ss(.0, .22, crack)) * (1 - flat)) + (1 - rock) * .010 * (cnoise(th, lr, 11, 3, 2) - .5)
    if fine: z = z + rock * (1 - .85 * flat) * (.020 * (cnoise(th, lr, 90, 13, 3) - .5) + .009 * (cnoise(th, lr, 260, 14, 2) - .5)) * (.5 + wall)
    z = base_z(r) + z * r; back = ss(-.10, .55, y / r); rise = ss(23, 38, r) * back; z = z + rise * (4.4 + 5.0 * (cnoise(th, lr, 18, 21, 3) - .3)); front = (1 - back); z = z - front * 8.5 * np.clip((r - 27.0 - 4.0 * (cnoise(th, 0 * lr, 12, 8, 3) - .5)) / 5.0, 0, None) ** 1.45
    heap = .030 * np.exp(-((r - .40) / .07) ** 2) * (1 + .5 * np.sin(3 * th + 1)); z = z + heap
    return (z, f, up, rock, flat, crack) if full else z
def land(W, mat, nth=1150, r0=.10, r1=60.0):
    """The ground as one sheet, with cells that grow with distance; past the edge it plunges down the inside of the globe."""
    d = TAU / nth; lr = np.arange(math.log(r0), math.log(r1), d * 1.06); th = -math.pi / 2 - math.pi + np.arange(nth + 1) * d; LR, TH = np.meshgrid(lr, th, indexing='ij'); R_ = np.exp(LR); X, Y = R_ * np.cos(TH), R_ * np.sin(TH); X[:, -1], Y[:, -1] = X[:, 0], Y[:, 0]
    z, f, up, rock, flat, crack = ground(X, Y, full=True); P = np.stack([X, Y, z], -1); n = np.linalg.norm(P, axis=-1); P *= np.minimum(1, 39.35 / n)[..., None]; lap = (np.roll(z, 1, 0) + np.roll(z, -1, 0) + np.roll(z, 2, 1) + np.roll(z, -2, 1) - 4 * z) / (R_ * d); va = np.clip(.62 - lap * .55, 0, 1); va[[0, -1]] = .6
    V, F = grid(P); m, k = X.shape; lp = np.stack([np.cos(TH), np.sin(TH), LR], -1).astype('f4'); sand = np.clip(1 - rock * 1.5 + .35 * (flat > .6), 0, 1); rp = 118 * TH + 66 * LR
    ob = W.mesh('ground', V, F[0], [mat], smooth=True, attrs={'lp': ('FLOAT_VECTOR', 'POINT', lp), 'sand': ('FLOAT', 'POINT', sand.astype('f4')), 'va': ('FLOAT', 'POINT', va.astype('f4')), 'rp': ('FLOAT', 'POINT', rp.astype('f4'))}); return ob

def cells(rng, gap, lo, hi):
    """Jittered, even scatter over the log-polar plane: angle and log distance."""
    nt = int(TAU / gap); nl = int((hi - lo) / gap); i, j = np.meshgrid(np.arange(nt), np.arange(nl), indexing='ij'); n = nt * nl; return ((i.ravel() + rng.random(n)) / nt * TAU - math.pi), lo + (j.ravel() + rng.random(n)) / nl * (hi - lo)
KIND = ['stag', 'table', 'brain', 'leafy', 'elk', 'pillar', 'fan', 'sponge', 'anem']
def garden(W, rng, lib, put, blocked):
    """Coral in stands: each patch has its own leading kind and colour. Thick on the edges and walls, open on the tops, rare on the sand."""
    ns = 260; st, sl = rng.uniform(-math.pi, math.pi, ns), rng.uniform(math.log(.5), math.log(40), ns); sk = rng.choice(9, ns, p=[.24, .20, .11, .14, .11, .05, .08, .05, .02]); sc = rng.random(ns); sc2 = rng.random(ns); n_all = 0
    for gap, size, share, cut in ((.135, (.050, .105), .80, .12), (.062, (.020, .048), .80, .10), (.030, (.0075, .020), .62, .06)):
        th, lr = cells(rng, gap, math.log(.60), math.log(38.5)); r = np.exp(lr); x, y = r * np.cos(th), r * np.sin(th); z, f, up, rock, flat, crack = ground(x, y, full=True); edge = np.exp(-((f - (S0 + S1) / 2 - .03) / .075) ** 2) + np.exp(-((f - (T0 + T1) / 2 + .02) / .065) ** 2); patch = cnoise(th, lr, 9, 31, 2); top = ss(.40, .46, f) * (1 - ss(.82, .88, f)); p = np.clip(1.05 * edge + top * (.10 + 1.1 * ss(.50, .66, patch)), 0, 1) * ss(COURT * 1.0, COURT * 1.8, r); p = np.where(f < .22, cut * .22 * ss(.56, .74, patch) + (.010 if size[0] > .04 else .002), p); p = np.where(flat > .25, .30 * (size[1] < .03), p)
        ok = rng.random(len(p)) < p * share; th, lr, r, x, y, z, f, up = [q[ok] for q in (th, lr, r, x, y, z, f, up)]; n = len(r); dt = np.abs((th[:, None] - st[None] + math.pi) % TAU - math.pi); k = np.argmin(dt ** 2 + (lr[:, None] - sl[None]) ** 2, 1); own = rng.random(n) < .74; kind = np.where(own, sk[k], rng.choice(9, n, p=[.17, .10, .15, .14, .08, .08, .10, .10, .08])); tint = np.where(own & (rng.random(n) < .8), sc[k], sc2[k]) + rng.normal(0, .012, n)
        wall = (f < S1) | (f > T0); kind = np.where((f < .25), rng.choice([2, 2, 7, 3, 0], n), kind); s = r * rng.uniform(*size, n) * np.where(f < .25, .8, 1); keep = ~blocked(np.c_[x, y, z], s, kind); rot = np.c_[rng.normal(0, .10, n), rng.normal(0, .10, n), rng.uniform(0, TAU, n)]; fn = kind == 6; rot[fn, 2] = rng.normal(-.2, .6, fn.sum()); s = np.where(fn, s * 1.5, np.where(kind == 1, s * 1.25, s))
        for q, nm in enumerate(KIND):
            m = keep & (kind == q)
            if not m.any(): continue
            c = int(m.sum()); sq = np.c_[s[m], s[m], s[m] * rng.uniform(.8, 1.2, c)]; put(nm, np.c_[x[m], y[m], z[m] - .06 * s[m]], sq, rot[m], rng.integers(0, len(lib[nm]), c), tint[m] % 1); n_all += c
    # rubble, boulders and weed
    for gap, size, p0, nm in ((.050, (.006, .022), .16, 'rock'), (.17, (.03, .07), .25, 'rock'), (.040, (.010, .022), .20, 'grass')):
        th, lr = cells(rng, gap, math.log(.60), math.log(38.5)); r = np.exp(lr); x, y = r * np.cos(th), r * np.sin(th); z, f, up, rock, flat, _ = ground(x, y, full=True); pt = cnoise(th, lr, 14, 77, 2); foot = np.exp(-((f - .25) / .05) ** 2) + np.exp(-((f - .02) / .05) ** 2) + .25 * rock; p = p0 * (foot if nm == 'rock' else ss(.56, .70, pt) * 1.8 * (f < .9)) * (flat < .2) * ss(COURT, 1.1, r); ok = rng.random(len(p)) < p; s = r * rng.uniform(*size, len(r)); ok &= ~blocked(np.c_[x, y, z], s, np.zeros(len(s), int)); c = int(ok.sum()); put(nm, np.c_[x, y, z - .15 * s * (nm == 'rock')][ok], np.repeat(s[ok][:, None], 3, 1), np.c_[np.zeros((c, 2)), rng.uniform(0, TAU, c)], rng.integers(0, len(lib[nm]), c), rng.random(c)); n_all += c
    return n_all
