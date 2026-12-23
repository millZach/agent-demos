"""World 3 helper: the reef. Every colony stands on z = 0, is about 1 across its radius, and is made of smaller copies of itself where the real one is."""
from w3_geo import *

def grow(levels, trunk, kids, n=6):
    """A branch is a trunk plus smaller copies of the whole branch. trunk = (points (k,3), radii (k,)); kids = [(height 0..1, tilt, turn, size)]. Vectorised: one batch of tubes a level."""
    P0, R0 = trunk; T = [(np.eye(3)[None], np.zeros((1, 3)), np.ones(1))]; out = []
    K = [(P0[-1] * h if h < 1 else P0[-1], rotz(tu) @ rotx(ti), s) for h, ti, tu, s in kids]
    K = [(np.array([np.interp(h, np.linspace(0, 1, len(P0)), P0[:, i]) for i in range(3)]), M, s) for (h, _, _, _), (_, M, s) in zip(kids, K)]
    for lv in range(levels + 1):
        M, t, s = T[-1]; out.append((np.einsum('bij,kj->bki', M, P0) * s[:, None, None] + t[:, None], R0[None] * s[:, None], lv)); nm, nt, ns = [], [], []
        if lv < levels:
            for p, m, q in K: nm.append(M @ m); nt.append(np.einsum('bij,j->bi', M, p) * s[:, None] + t); ns.append(s * q)
            T.append((np.concatenate(nm), np.concatenate(nt), np.concatenate(ns)))
    return out
def staghorn(seed, stems=8, levels=3, fat=1.0, spread=1.0):
    """Branching Acropora thicket, pale at the growing tips."""
    rng = np.random.default_rng(seed); g = Part(seed); z = np.linspace(0, 1, 5); bend = rng.normal(0, .05, 2)
    trunk = (np.c_[bend[0] * np.sin(z * 3), bend[1] * np.sin(z * 2.4), z], fat * 1.45 * np.array([.085, .076, .070, .064, .046])); kids = [(1.0, rng.uniform(.12, .3), rng.uniform(0, 6), .66)]
    for j in range(4): kids.append((.34 + .17 * j, rng.uniform(.62, .95), 2.4 * j + rng.uniform(-.4, .4), rng.uniform(.46, .58)))
    for i in range(stems):
        ti = spread * (.18 + .75 * ((i + .5) / stems) ** .7); M = rotz(2.4 * i + rng.uniform(-.3, .3)) @ rotx(ti) @ rotz(rng.uniform(0, 6)); s = rng.uniform(.5, .68)
        for P, R_, lv in grow(levels, trunk, kids, 6):
            (V, F), u = tubes(np.einsum('ij,bkj->bki', M, P) * s + M @ [0, 0, .04], R_ * s, 6 if lv < 3 else 5); g.add((V, F), 'coral', rnd=rng.random(), a=np.clip((lv + u) / (levels + 1), 0, 1) ** 2)
    g.add(ball(.3, 12, 6, (1, 1, .35)), 'coral'); ph = rng.uniform(0, 6, 4)
    def w(V): r = np.hypot(V[:, 0], V[:, 1]); V = V.copy(); V[:, 2] += .16 * r ** 2; V[:, 0] += .04 * np.sin(4 * V[:, 2] + ph[0]) + .03 * np.sin(5 * V[:, 1] + ph[1]); V[:, 1] += .04 * np.sin(4 * V[:, 2] + ph[2]) + .03 * np.sin(5 * V[:, 0] + ph[3]); return V
    return fit(g.warp(w))
def elkhorn(seed):
    """Broad flat antlers (Acropora palmata)."""
    rng = np.random.default_rng(seed); g = Part(seed); z = np.linspace(0, 1, 5); trunk = (np.c_[0 * z, .12 * z ** 2, z], np.array([.10, .13, .19, .25, .12])); kids = [(.96, .22, .0, .62), (.90, -.5, .35, .60), (.88, .62, -.2, .56), (.66, .9, 2.4, .40)]
    for i in range(7):
        M = rotz(i * TAU / 7 + rng.uniform(-.3, .3)) @ rotx(-rng.uniform(.45, .95)); s = rng.uniform(.48, .66)
        for P, R_, lv in grow(3, trunk, kids):
            (V, F), u = tubes(np.einsum('ij,bkj->bki', M, P) * s, R_ * s, 8, flat=.26, ref=(.2, .9, .1)); g.add((V, F), 'coral', rnd=rng.random(), a=np.clip((lv + u) / 4, 0, 1) ** 2.2)
    g.add(ball(.28, 12, 6, (1, 1, .4)), 'coral'); return fit(g)
def table(seed, tiers=3):
    """Plates on a short foot, each plate a lawn of small upright branches with a pale rim."""
    rng = np.random.default_rng(seed); g = Part(seed); c = np.zeros(2); z = .30
    for q in range(tiers):
        R_ = (1.0, .66, .46)[q] * rng.uniform(.92, 1.06); m, n = 9, 72; rho = np.linspace(.05, 1, m); th = np.arange(n) * TAU / n; rim = 1 + .10 * np.sin(2 * th + rng.uniform(0, 6)) + .06 * np.sin(5 * th + rng.uniform(0, 6)) + .035 * np.sin(13 * th + rng.uniform(0, 6)) + .025 * np.sin(23 * th + rng.uniform(0, 6))
        tilt = rng.normal(0, .05, 2); X = lambda r, a, rm: np.stack([c[0] + R_ * r * rm * np.cos(a), c[1] + R_ * r * rm * np.sin(a)], -1)
        def Z(xy): d = xy - c; r = np.hypot(d[..., 0], d[..., 1]) / R_; return z + .10 * R_ * r ** 2 + d @ tilt + .02 * np.sin(7 * d[..., 0] / R_ + q) * np.sin(6 * d[..., 1] / R_)
        top = X(rho[:, None], th[None], rim[None]); zt = Z(top); P = np.concatenate([np.concatenate([top, zt[..., None]], -1)[::-1], np.concatenate([top, (zt - .035 * R_ - .05 * R_ * (1 - rho[:, None]))[..., None]], -1)]); g.add(grid(P[::-1], wrap_v=True), 'coral', a=np.r_[np.repeat(rho[::-1] * .25, n), np.repeat(rho ** 8 * .7, n)][::-1])
        k = int(950 * (R_ ** 1.2)); s = sunflower(k); a = np.arctan2(s[:, 1], s[:, 0]); r = np.hypot(s[:, 0], s[:, 1]); rm = np.interp(a % TAU, np.r_[th, TAU], np.r_[rim, rim[0]]); b = X(r, a, rm) + rng.normal(0, .010, (k, 2)); h = R_ * rng.uniform(.045, .085, k) * (1 - .3 * r ** 4); out = np.c_[np.cos(a), np.sin(a)] * (.25 * r + 1.1 * r ** 9)[:, None] + rng.normal(0, .16, (k, 2)); d = unit(np.c_[out, np.ones(k)])
        p0 = np.c_[b, Z(b) - .01]; t = np.linspace(0, 1, 3)[None, :, None]; (V, F), u = tubes(p0[:, None] + d[:, None] * h[:, None, None] * t, np.array([.020, .016, .009])[None] * R_ * rng.uniform(.8, 1.25, k)[:, None], 5); g.add((V, F), 'coral', rnd=.5, a=.15 + .85 * u)
        e = np.arange(150) * TAU / 150 + rng.uniform(-.01, .01, 150); rm = np.interp(e % TAU, np.r_[th, TAU], np.r_[rim, rim[0]]); b = X(.97, e, rm); L = R_ * rng.uniform(.05, .10, 150); d = unit(np.c_[np.cos(e), np.sin(e), rng.uniform(.15, .6, 150)]); (V, F), u = tubes(np.c_[b, Z(b) - .012][:, None] + d[:, None] * L[:, None, None] * t, np.array([.020, .016, .009])[None] * R_, 5); g.add((V, F), 'coral', rnd=.5, a=.4 + .6 * u)
        foot = np.array([c[0], c[1], 0]); zc = float(Z(c)); g.add(rings([[0, 0, -.1], [foot[0] * .3, foot[1] * .3, zc * .35], [c[0] * .8, c[1] * .8, zc * .75], [c[0], c[1], zc - .02]], np.array([.24, .13, .15, .42]) * R_, 14), 'coral', a=0.0)
        an = rng.uniform(0, TAU); c = c * .3 + np.array([math.cos(an), math.sin(an)]) * .34 * (1 if q == 0 else -1); z += (.26, .20, .2)[q]
    return fit(g, False)
def fan(seed, w=1.0):
    """Sea fan: veins that grew towards open water, stiffened from the foot."""
    rng = np.random.default_rng(seed); n = 5200; a = rng.uniform(-1.3, 1.3, n); r = np.sqrt(rng.uniform(.01, 1, n)); lob = .80 + .13 * np.sin(3 * a + seed) + .07 * np.sin(7 * a + 2 * seed); A = np.c_[np.sin(a) * r * lob * 1.02 * w, .16 + np.cos(a * .72) * r * lob * .95]
    P, par, wt = venation(A, [[0, 0], [0, .03], [0, .06], [0, .09]], .0165, .16, .0185, rounds=160, seed=seed, jit=.25); par[1:4] = [0, 1, 2]; i = np.nonzero(par >= 0)[0]; R_ = .0036 * wt ** .34; R_ = np.minimum(R_, .042); y = lambda p: .10 * np.sin(2.2 * p[:, 0] + seed) * p[:, 1] + .04 * np.sin(5 * p[:, 1] + 3 * p[:, 0])
    Q = np.c_[P[:, 0], y(P), P[:, 1]]; (V, F), u = tubes(np.stack([Q[par[i]], Q[i]], 1), np.stack([np.minimum(R_[par[i]], R_[i] * 1.5), R_[i]], 1), 4, cap=False, ref=(0, 1, .02)); g = Part(seed); g.add((V, F), 'fan', rnd=.5, a=np.repeat(1 - np.clip(R_[i] / .02, 0, 1), 8))
    # cross-threads close the net
    d = np.linalg.norm(P[:, None] - P[None], axis=2) if len(P) < 5200 else None
    if d is not None:
        j, k = np.nonzero((d > .018) & (d < .028)); m = (j < k) & (rng.random(len(j)) < .10); j, k = j[m], k[m]; (V, F), u = tubes(np.stack([Q[j], Q[k]], 1), np.full((len(j), 2), .0032), 4, cap=False, ref=(0, 1, .02)); g.add((V, F), 'fan', rnd=.5, a=1.0)
    g.add(ball(.09, 10, 5, (1.3, 1.1, .5)), 'fan'); return g
LAB = {}
def brain(seed, m=132, waves=17, flat=.78, lump=.10):
    """Brain coral: a real labyrinth of folds wrapped on a lumpy dome."""
    rng = np.random.default_rng(seed); key = (waves, seed % 2); LAB.setdefault(key, labyrinth(256, waves, key[1], g=.25 if seed % 2 else 0)); L = LAB[key]; D = disc(m); r = np.hypot(D[..., 0], D[..., 1]); th = np.arctan2(D[..., 1], D[..., 0]); el = math.pi / 2 - r * (math.pi / 2 + .42); d = np.stack([np.cos(el) * np.cos(th), np.cos(el) * np.sin(th), np.sin(el)], -1)
    h = sample(L, D[..., 0] * .47 + rng.random(), D[..., 1] * .47 + rng.random()); hs = np.tanh(1.5 * h); ph = rng.uniform(0, 6, 6); lo = 1 + lump * (np.sin(2.1 * d[..., 0] * 1.5 + ph[0]) * np.sin(2.4 * d[..., 1] + ph[1]) + .5 * np.sin(4.3 * d[..., 0] + ph[2]) * np.sin(3.9 * d[..., 1] + ph[3]) + .5 * np.sin(4 * d[..., 2] + ph[4]))
    P = d * (lo + .034 * hs * np.clip((1.02 - r) * 8, 0, 1))[..., None] * [1, 1, flat]; P[..., 2] += .02; g = Part(seed); g.add(grid(P.transpose(1, 0, 2)), 'brain', rnd=.5, a=(hs.T * .5 + .5).ravel()); return g
def leafy(seed, sheets=11):
    """Scroll coral: thin ruffled plates curled round each other like a rose."""
    rng = np.random.default_rng(seed); g = Part(seed)
    for i in range(sheets):
        q = (i + .5) / sheets; span = rng.uniform(1.6, 3.4) * (1.25 - .5 * q); n, m = 44, 9; a = np.linspace(0, span, n); v = np.linspace(0, 1, m); r0, r1 = .07 + .24 * q, .30 + .72 * q; z1 = .80 - .50 * q; env = np.sin(np.clip(a / span, 0, 1) * math.pi) ** .45
        A, V = np.meshgrid(a, v, indexing='ij'); ru = V ** 2.2 * (.10 * np.sin(6.5 * A + rng.uniform(0, 6)) + .055 * np.sin(14 * A + rng.uniform(0, 6)) + .03 * np.sin(31 * A + rng.uniform(0, 6))); rad = r0 + (r1 - r0) * V ** 1.35 * env[:, None] + ru * (.4 + .6 * q); z = z1 * (1 - (1 - V) ** 1.5) * (.55 + .45 * env[:, None]) + ru * .6 + .05 * np.sin(3 * A + i); tu = 2.4 * i + rng.uniform(-.3, .3)
        c = np.array([rng.normal(0, .05), rng.normal(0, .05)]); th = .018
        for off, fl in ((0, False), (th, True)): P = np.stack([c[0] + (rad - off) * np.cos(A + tu), c[1] + (rad - off) * np.sin(A + tu), z - .02], -1); s = grid(P); g.add((s[0], [f[:, ::-1] if not fl else f for f in s[1]]), 'coral', rnd=rng.random(), a=(V ** 5).ravel())
    g.add(ball(.3, 12, 5, (1, 1, .3)), 'coral'); return fit(g, False)
def pillars(seed, n=15):
    """Pillar coral: knobbly fingers of uneven height."""
    rng = np.random.default_rng(seed); g = Part(seed); s = sunflower(n, .72) + rng.normal(0, .05, (n, 2)); k = 13
    for i, p in enumerate(s):
        H = (1.25 - .9 * np.hypot(*p)) * rng.uniform(.65, 1.15); z = np.linspace(0, 1, k); ln_ = p * .35; c = np.c_[p[0] + ln_[0] * z ** 1.5 * H, p[1] + ln_[1] * z ** 1.5 * H, H * np.sin(z * math.pi / 2) ** .92 - .04]; r = rng.uniform(.10, .155) * (np.r_[np.full(k - 4, 1.0), .95, .80, .52, .05]) * (1 + .10 * np.sin(z * 14 + rng.uniform(0, 6))); a = np.arange(12) * TAU / 12; R_ = r[:, None] * (1 + .07 * np.sin(3 * a + z[:, None] * 5 + i) + .05 * np.sin(5 * a - z[:, None] * 9)); g.add(rings(c, R_, 12), 'coral', a=np.repeat(z ** 3, 12))
    return g
def sponge(seed, kind='tubes'):
    """Tube sponges in a bundle, or one ribbed barrel you could hide in."""
    rng = np.random.default_rng(seed); g = Part(seed); n = 22
    def pot(c, d, H, r, rib, nr):
        z = np.r_[np.linspace(0, 1, 9), .985, .9, .6, .3]; rr = np.r_[.62 + .42 * np.linspace(0, 1, 9) ** .7 - .10 * np.linspace(0, 1, 9) ** 5, .80, .70, .62, .5]; a = np.arange(nr) * TAU / nr; w = 1 + rib * np.sin(a * (nr // 4) + 1.2 * np.sin(z[:, None] * 5)) * np.r_[np.ones(9), 0, 0, 0, 0][:, None] + .05 * np.sin(2 * a + z[:, None] * 6 + c[0] * 9); R_ = r * rr[:, None] * w; M = frames(d)[0]; P = np.stack([R_ * np.cos(a), R_ * np.sin(a), np.repeat(z[:, None] * H, nr, 1)], -1) @ M.T + c; g.add(grid(P, wrap_v=True), 'sponge', rnd=rng.random(), a=np.repeat(np.r_[np.linspace(0, .8, 8), 1, .6, -.4, -.8, -1], nr))
    if kind == 'tubes':
        for i, p in enumerate(sunflower(9, .42)): H = rng.uniform(.55, 1.15) * (1.2 - np.hypot(*p)); pot(np.r_[p + rng.normal(0, .03, 2), -.05], [p[0] * .9 + rng.normal(0, .1), p[1] * .9 + rng.normal(0, .1), 1], H, rng.uniform(.12, .17), .03, 16)
    else: pot(np.array([0, 0, -.05]), [.04, .02, 1], 1.15, .62, .075, 48)
    return g
def anemone(seed, n=170):
    rng = np.random.default_rng(seed); g = Part(seed); s = sunflower(n); r = np.hypot(s[:, 0], s[:, 1]); d = unit(np.c_[s * 1.5, 1.15 - .9 * r]); L = rng.uniform(.38, .62, n); t = np.linspace(0, 1, 6); sw = rng.uniform(0, 6, n); b = np.c_[s * .48, .30 - .16 * r ** 2]
    P = b[:, None] + d[:, None] * (L[:, None] * t)[..., None] + np.stack([.10 * np.sin(3 * t[None] + sw[:, None]) * t, .10 * np.cos(2.6 * t[None] + 2 * sw[:, None]) * t, -.22 * r[:, None] * t ** 2 + .10 * t ** 2], -1); (V, F), u = tubes(P, np.array([.030, .028, .026, .025, .032, .020]), 6); g.add((V, F), 'anem', rnd=.5, a=u ** 3); g.add(lathe([(.36, -.05), (.34, .12), (.50, .24), (.40, .31), (.01, .27)], 24), 'anem', a=-.6); return g
def kelp(seed, n=40):
    """One tall weed: a thin stalk, floats, long crimped blades. 1 unit high."""
    rng = np.random.default_rng(seed); g = Part(seed); z = np.linspace(0, 1, 14); ph = rng.uniform(0, 6, 2); path = lambda t: np.stack([.035 * np.sin(5 * t + ph[0]) * t, .035 * np.sin(4 * t + ph[1]) * t, t], -1); (V, F), u = tubes(path(z)[None], np.full((1, 14), .0045), 5); g.add((V, F), 'kelp', rnd=.1, a=-.5)
    for i in range(n):
        h = .08 + .90 * i / n; a = 2.4 * i + rng.uniform(-.4, .4); L = rng.uniform(.22, .34) * (1.15 - .45 * h); e = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-e[1], e[0], 0]); t = np.linspace(0, 1, 8); w = .034 * np.sin(np.clip(t * 1.05 + .06, 0, 1) * math.pi) ** .6; c = path(h) + np.outer(t * L, e) * .85 + np.outer(L * (.50 * t - .62 * t ** 2), [0, 0, 1.0])
        cr = .010 * np.sin(t * 24 + i) * np.sin(t * 3); P = np.stack([c - sd * w[:, None] + np.outer(cr, [0, 0, 1]), c + np.outer(w * .25, [0, 0, -1]), c + sd * w[:, None] - np.outer(cr, [0, 0, 1])], 1); g.add(grid(P), 'kelp', rnd=rng.random(), a=np.repeat(t, 3)); g.add(ball(.0085, 6, 4, (1, 1, 1.5)), 'kelp', t=path(h) + e * .012, rnd=.9, a=.9)
    return g
def grass(seed, n=46):
    rng = np.random.default_rng(seed); g = Part(seed); p = rng.normal(0, .34, (n, 2)); a = rng.uniform(0, TAU, n); H = rng.uniform(.5, 1.0, n); t = np.linspace(0, 1, 5); e = np.c_[np.cos(a), np.sin(a), 0 * a]; sd = np.c_[-e[:, 1], e[:, 0], 0 * a]; c = np.c_[p, 0 * a][:, None] + e[:, None] * (.32 * H[:, None] * t ** 2)[..., None] + np.array([0, 0, 1.0]) * (H[:, None] * t * (1 - .12 * t))[..., None]; w = (.030 * (1 - t ** 3) + .004)[None, :, None]
    P = np.stack([c - sd[:, None] * w, c + sd[:, None] * w], 2); i = np.arange(4); F = np.stack([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2], 1); g.add((P.reshape(-1, 3), [(F[None] + (np.arange(n) * 10)[:, None, None]).reshape(-1, 4)]), 'kelp', rnd='each', a=np.tile(np.repeat(t, 2), n)); return g
def rock(seed, m=34):
    rng = np.random.default_rng(seed); D = disc(m); r = np.hypot(D[..., 0], D[..., 1]); th = np.arctan2(D[..., 1], D[..., 0]); el = math.pi / 2 - r * 2.0; d = np.stack([np.cos(el) * np.cos(th), np.cos(el) * np.sin(th), np.sin(el)], -1); q = 1.0; ph = rng.uniform(0, 50)
    for o in range(4): q = q + (.34 / 1.9 ** o) * (2 * np.abs(2 * vnoise(d[..., 0] * 1.7 * 2 ** o + ph, d[..., 1] * 1.7 * 2 ** o + d[..., 2] * 2.3 * 2 ** o, seed + o) - 1) - 1) * -.6
    P = d * q[..., None] * [1, rng.uniform(.75, 1), rng.uniform(.5, .8)]; g = Part(seed); g.add(grid(P.transpose(1, 0, 2)), 'rock', rnd=.5, a=((q.T - .7) * 1.2).ravel()); return g
def urchin(seed, n=230):
    rng = np.random.default_rng(seed); g = Part(seed); s = sunflower(n); r = np.hypot(s[:, 0], s[:, 1]); d = unit(np.c_[s, np.cos(r * 1.75)]); L = rng.uniform(.55, 1.0, n); (V, F), u = tubes(np.stack([d * .28, d * (.3 + .35 * L[:, None]), d * (.3 + .7 * L[:, None])], 1) + [0, 0, .2], np.array([.018, .013, .003]), 4); g.add((V, F), 'urchin', a=u); g.add(ball(.32, 14, 8, (1, 1, .8)), 'urchin', t=[0, 0, .2], a=-.4); return g
def starfish(seed):
    rng = np.random.default_rng(seed); a = np.arange(60) * TAU / 60; R_ = .24 + .76 * np.abs(np.cos(2.5 * a)) ** 3.2; v = np.array([0.02, .35, .65, .88, 1.0]); z = .17 * np.sqrt(np.clip(1 - v ** 2, 0, 1)); P = np.stack([v[:, None] * R_ * np.cos(a), v[:, None] * R_ * np.sin(a), np.repeat(z[:, None], 60, 1) * (.45 + .55 * (1 - .5 * R_))], -1); P[..., 2] += .05 * np.sin(P[..., 0] * 3 + seed); g = Part(seed); g.add(grid(P[::-1], wrap_v=True), 'star', rnd=rng.random(), a=np.repeat(1 - v[::-1], 60)); return g
def barnacle(seed):
    rng = np.random.default_rng(seed); g = Part(seed)
    for p in np.r_[[[0, 0]], rng.normal(0, 1.1, (9, 2))]:
        s = rng.uniform(.35, .8); a = np.arange(18) * TAU / 18; rib = 1 + .10 * np.cos(a * 6); pr = np.array([(.62, -.1), (.50, .18), (.36, .42), (.28, .50), (.21, .46), (.16, .20)]); P = np.stack([pr[:, :1] * rib * np.cos(a), pr[:, :1] * rib * np.sin(a), np.repeat(pr[:, 1:], 18, 1)], -1) * s + np.r_[p, 0]; g.add(grid(P, wrap_v=True), 'barn', rnd=rng.random(), a=np.repeat([0, .4, .8, 1, .0, -1], 18)); g.add(lathe([(.17, .3), (1e-3, .42)], 8), 'barn', np.eye(3) * s, np.r_[p, 0], a=-.6)
    return g
def fit(g, tall=True):
    """Scale a colony to a footprint of radius 1 and stand it on the ground."""
    V = g.pack()[0]; r = np.percentile(np.hypot(V[:, 0], V[:, 1]), 99.5); return g.warp(lambda V: V / r)
def library():
    """Every kind of colony, a few of each."""
    return dict(stag=[staghorn(1), staghorn(2, 9, 3, .85), staghorn(3, 7, 3, 1.25, .8), staghorn(4, 10, 2, 1.2, 1.15)], elk=[elkhorn(1), elkhorn(2)], table=[table(1), table(2, 2), table(5, 3)], fan=[fan(1), fan(2, .85), fan(3, 1.15)], brain=[brain(1, 150, 23), brain(2, 136, 19, .7), brain(3, 144, 26, .9, .16)], leafy=[leafy(1), leafy(2, 13), leafy(3, 9)],
                pillar=[pillars(1), pillars(2, 22), pillars(3, 11)], sponge=[sponge(1), sponge(2), sponge(3, 'barrel')], anem=[anemone(1), anemone(2, 120)], kelp=[kelp(i) for i in range(4)], grass=[grass(i) for i in range(3)], rock=[rock(i) for i in range(5)], urchin=[urchin(1)], star=[starfish(1), starfish(2)], barn=[barnacle(i) for i in range(3)])
