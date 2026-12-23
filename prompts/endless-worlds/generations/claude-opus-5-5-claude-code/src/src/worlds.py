"""The eight worlds, each built around its own origin (the zoom target). Plain shapes for the rough cut."""
import math
import numpy as np
from kit import *

def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)

def branches(depth, n, spread, ratio, up=0.0, leaf=None, seed=0, taper=.65):
    """Recursive tree of tapered prisms, base at origin, height about 1."""
    rng = np.random.default_rng(seed); parts = []
    def grow(p, d, L, w, k):
        e = p + d * L
        parts.append((prism(6, taper), (w, w, L), facing(d), p))
        if k == 0:
            if leaf: parts.append((leaf[0], leaf[1] * L * 2.2, None, e))
            return
        for j in range(n):
            a = j * TAU / n + rng.uniform(0, 1.2)
            t = facing(d) @ np.array([math.sin(spread) * math.cos(a), math.sin(spread) * math.sin(a), math.cos(spread)])
            t = t + [0, 0, up]; t /= np.linalg.norm(t)
            grow(e, t, L * ratio * rng.uniform(.85, 1.1), w * taper, k - 1)
    grow(np.zeros(3), np.array([0, 0, 1.0]), .42, .07, depth)
    v, f = join(*parts); h = v[:, 2].max(); return v / h, f

def koch(depth):
    p = np.array([[math.cos(a), math.sin(a)] for a in np.arange(3) * TAU / 3 + math.pi / 2])
    for _ in range(depth):
        q = []
        for a, b in zip(p, np.roll(p, -1, 0)):
            d = (b - a) / 3; m = a + d; t = a + 2 * d
            c = m + np.array([d[0] * .5 + d[1] * .866, -d[0] * .866 + d[1] * .5])
            q += [a, m, c, t]
        p = np.array(q)
    return p / np.abs(p).max()

def inside(pts, poly):
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    a, b = poly[None, :, :], np.roll(poly, -1, 0)[None, :, :]
    cross = ((a[..., 1] > y) != (b[..., 1] > y)) & (x < (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / (b[..., 1] - a[..., 1] + 1e-12) + a[..., 0])
    return cross.sum(1) % 2 == 1

def sierpinski(depth):
    parts = []
    def rec(c, s, k):
        if k == 0: parts.append((PYR, (s, s, s * .8), None, c)); return
        h = s / 2
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)): rec(c + [dx * h / 2, dy * h / 2, 0], h, k - 1)
        rec(c + [0, 0, s * .4], h, k - 1)
    rec(np.zeros(3), 1.0, depth); return join(*parts)

def gear(teeth=20, inner=.72):
    a = np.arange(teeth * 4) * TAU / (teeth * 4)
    r = .5 * np.where((np.arange(teeth * 4) // 2) % 2 == 0, 1, .88)
    return extrude(np.c_[r * np.cos(a), r * np.sin(a)])

def pol(r, th, z): return np.c_[r * np.cos(th), r * np.sin(th), z]

# ------------------------------------------------------------------ 1. Spiral canyon city
def w1(W, rng):
    W.mat('ground', 'b98a66').mat('cliff', '8d6447').mat('river', '2f6b6a', rough=.2).mat('stone', 'd9c3a0').mat('roof', '9b4a33')
    W.mat('lit', 'ffc777', glow=4, pulse=1).mat('brass', 'b08a3e', metal=.8, rough=.35).mat('ship', 'ddd5c8')
    def L(r, th): return np.log2(r / .3) + th / TAU
    def h(r, th):
        l = L(r, th); n = np.floor(l); f = l - n
        return -.30 + .09 * 2 ** (n + ss(.80, 1, f))
    def paint(r, th):
        f = L(r, th) % 1; k = np.full(len(r), 'ground', object); k[(f > .70) & (f < .80)] = 'river'; k[f >= .80] = 'cliff'; return k
    W.ground(h, paint=paint, nr=190, nt=160)
    r, th = scatter(rng, .3, 36, q=1.07, n=72, jitter=.4)
    f = L(r, th) % 1; m = (f > .06) & (f < .64); r, th = r[m], th[m]
    z = h(r, th) - .004 * r; base = pol(r, th, z)
    fw = .045 * r * rng.uniform(.7, 1.25, len(r)); ht = .05 * r * rng.lognormal(.2, .55, len(r))
    W.add('stone', BOX, base, np.c_[fw, fw * rng.uniform(.8, 1.3, len(r)), ht], th, jit=.22)
    up = rng.random(len(r)) < .45
    W.add('roof', PYR, base[up] + np.c_[0 * r[up], 0 * r[up], ht[up]], np.c_[fw[up] * 1.05, fw[up] * 1.05, fw[up] * .5], th[up])
    for lv in (.3, .62):
        lt = rng.random(len(r)) < .6
        W.add('lit', BOX, base[lt] + np.c_[0 * r[lt], 0 * r[lt], ht[lt] * lv], np.c_[fw[lt] * 1.03, fw[lt] * 1.03, ht[lt] * .06], th[lt], jit=.3)
    tw = rng.random(len(r)) < .06
    W.add('stone', CYL, base[tw], np.c_[fw[tw] * .6, fw[tw] * .6, ht[tw] * 3.2]); W.add('brass', CONE, base[tw] + np.c_[0 * r[tw], 0 * r[tw], ht[tw] * 3.2], np.c_[fw[tw] * .7, fw[tw] * .7, fw[tw] * 1.2])
    # the clock tower and the clock that holds world 2
    W.add('stone', BOX, [[0, .62, -.32]], [[.62, .36, 2.1]], cull=False)
    W.add('roof', PYR, [[0, .62, 1.78]], [[.7, .42, .55]], cull=False)
    for x in (-.52, .52):
        W.add('stone', CYL, [[x, .55, -.32]], [[.22, .22, 1.5]], cull=False); W.add('brass', CONE, [[x, .55, 1.18]], [[.26, .26, .45]], cull=False)
    d = W.path[-1] / np.linalg.norm(W.path[-1]); F = facing(d)
    W.add('brass', torus(.5, .09, 48, 8), [[0, 0, 0]], [[.42, .42, .42]], rot=F, cull=False)
    a = np.arange(12) * TAU / 12; tick = (F @ np.c_[.225 * np.cos(a), .225 * np.sin(a), 0 * a].T).T
    W.add('lit', BOX, tick, [[.018, .018, .03]], rot=F, cull=False)
    W.add('brass', CYL, [[0, 0, -.32]], [[.05, .05, .17]], cull=False)
    # airships drifting around the bowl
    r, th = scatter(rng, .6, 30, q=1.35, n=9)
    W.add('ship', ico(1), pol(r, th, h(r, th) + .18 * r), np.c_[.06 * r, .025 * r, .025 * r], th + 1.57, obj='movers')

# ------------------------------------------------------------------ 2. Brass clockwork
def w2(W, rng):
    W.mat('plate', '6b5233', metal=.6, rough=.45).mat('plate2', '4a3a26', metal=.6, rough=.5).mat('brass', 'c49a4a', metal=.9, rough=.3)
    W.mat('copper', 'a8643a', metal=.9, rough=.35).mat('house', 'cbbd9c').mat('lit', 'ffb35c', glow=5, pulse=1).mat('iron', '3b3631', metal=.7, rough=.5)
    def h(r, th): return -.30 - .10 * r
    W.ground(h, paint=lambda r, th: np.where(np.floor(np.log(r / .2) / np.log(1.5)) % 2 == 0, 'plate', 'plate2'))
    # meshed gears on five log-spiral arms; each moves one tick per beat
    G = gear(24); proto = []
    hs = np.r_[[[.3 * math.cos(a), .3 * math.sin(a), 1] for a in np.arange(8) * TAU / 8]]
    W.add('brass', G, [[0, 0, 0]], [[1, 1, .06]], cull=False, obj='proto_gear')
    W.add('iron', CYL, [[0, 0, .06]], [[.12, .12, .05]], cull=False, obj='proto_gear')
    W.add('house', BOX, hs * [1, 1, .06], [[.07, .07, .07]], np.arange(8) * TAU / 8, cull=False, obj='proto_gear')
    W.add('lit', BOX, hs * [1, 1, .06] + [0, 0, .035], [[.072, .072, .012]], np.arange(8) * TAU / 8, cull=False, obj='proto_gear')
    W.add('copper', PYR, hs * [1, 1, .06] + [0, 0, .07], [[.08, .08, .05]], np.arange(8) * TAU / 8, cull=False, obj='proto_gear')
    W.gears = []
    q, phi = 1.45, math.radians(25); c = abs(1 - q * complex(math.cos(phi), math.sin(phi))) / (1 + q)
    for arm in range(5):
        for lv, (off, cc, dz) in enumerate(((0, c, 0), (math.pi / 5, c * .72, -.012))):
            for k in range(16):
                r = .34 * q ** (k + lv * .5)
                if r * (1 + cc) > R * .9: break
                th = arm * TAU / 5 + off + k * phi; p = np.array([r * math.cos(th), r * math.sin(th), h(r, 0) + dz * r])
                if W.blocked(p[None] + [0, 0, .04 * r], np.array([cc * r]))[0]: continue
                W.gears.append((p, 2 * cc * r, (-1) ** k))
    # upright gear wall at the back, and chimneys
    r, th = scatter(rng, 1.2, 30, q=1.28, n=14); m = np.sin(th) > .35; r, th = r[m], th[m]
    pos = pol(r, th, h(r, th) + .28 * r)
    rot = np.array([facing(-np.array([math.cos(t), math.sin(t), 0])) for t in th])
    W.add('copper', G, pos, np.c_[.5 * r, .5 * r, .03 * r], rot=rot)
    r, th = scatter(rng, .35, 34, q=1.2, n=17, jitter=.5)
    pos = pol(r, th, h(r, th)); ht = .12 * r * rng.lognormal(0, .5, len(r))
    W.add('iron', CYL, pos, np.c_[.03 * r, .03 * r, ht]); W.add('lit', CYL, pos + np.c_[0 * r, 0 * r, ht * .7], np.c_[.032 * r, .032 * r, .04 * ht])
    W.add('house', BOX, pos + np.c_[.04 * r, 0 * r, 0 * r], np.c_[.04 * r, .05 * r, .04 * r], th)
    # the dropper above, the oil drop that holds world 3
    W.add('iron', prism(10, .4), [[0, 0, .14]], [[.12, .12, .5]], cull=False); W.add('brass', CYL, [[0, 0, .6]], [[.3, .3, 3]], cull=False)
    W.add('iron', torus(.5, .12), [[0, 0, .64]], [[.42, .42, .42]], cull=False)

# ------------------------------------------------------------------ 3. Coral kingdom
def w3(W, rng):
    W.mat('sand', '8f8a6e').mat('coral', 'c46d5a').mat('coral2', '8a5a8c').mat('coral3', 'd49a52').mat('brain', 'a8a07a')
    W.mat('dome', '9fc8c6', rough=.15).mat('tower', 'dfe6e2').mat('lit', 'ffe2a8', glow=4, pulse=1).mat('fish', 'c9b48a', metal=.5, rough=.3).mat('shell', 'e6dccb', rough=.4)
    def h(r, th): return -.26 - .07 * r + .035 * r * np.sin(3 * th + 2.2 * np.log(r))
    W.ground(h, key='sand')
    for k, (key, seed) in enumerate((('coral', 1), ('coral2', 2), ('coral3', 3))):
        T = branches(3, 3, .55, .72, up=.25, seed=seed)
        r, th = scatter(rng, .3, 34, q=1.16, n=22, jitter=.6, skew=k)
        W.add(key, T, pol(r, th, h(r, th) - .01 * r), np.c_[.13 * r, .13 * r, .16 * r] * rng.uniform(.6, 1.4, len(r))[:, None], rng.uniform(0, TAU, len(r)), jit=.25)
    r, th = scatter(rng, .3, 34, q=1.2, n=16, jitter=.6)
    W.add('brain', ico(2), pol(r, th, h(r, th)), np.c_[.07 * r, .07 * r, .045 * r] * rng.uniform(.6, 1.5, len(r))[:, None])
    # domed towns
    r, th = scatter(rng, .5, 30, q=1.4, n=7, jitter=.5)
    pos = pol(r, th, h(r, th)); s = .14 * r
    W.add('dome', ico(3), pos, np.c_[s, s, s * .8], jit=.05)
    for j in range(7):
        a = rng.uniform(0, TAU, len(r)); o = np.c_[np.cos(a), np.sin(a), 0 * a] * (s * rng.uniform(0, .25, len(r)))[:, None]
        hh = s * rng.uniform(.25, .6, len(r))
        W.add('tower', BOX, pos + o, np.c_[s * .07, s * .07, hh], cull=False); W.add('lit', BOX, pos + o + np.c_[0 * a, 0 * a, hh], np.c_[s * .075, s * .075, s * .02], cull=False)
    # fish shoals
    for k in range(3):
        r, th = scatter(rng, .5, 28, q=1.18, n=18, jitter=.8)
        W.add('fish', PYR, pol(r, th, h(r, th) + (.12 + .1 * k) * r), np.c_[.012 * r, .03 * r, .01 * r], th, obj=f'movers{k}')
    # the open shell and the pearl that holds world 4
    d = W.path[-1] / np.linalg.norm(W.path[-1]); back = -np.array([d[0], d[1], 0]); back /= np.linalg.norm(back)
    rho, phi = np.meshgrid(np.linspace(0, 1, 9), np.arange(66) * TAU / 66, indexing='ij')
    rim = 1 + .05 * np.cos(11 * phi) * rho
    bowl = (np.stack([.36 * rho * np.cos(phi) * rim, .36 * rho * np.sin(phi) * rim, .13 * rho ** 2 + .012 * np.cos(11 * phi) * rho], -1).reshape(-1, 3),
            [[i * 66 + j, (i + 1) * 66 + j, (i + 1) * 66 + (j + 1) % 66, i * 66 + (j + 1) % 66] for i in range(8) for j in range(66)])
    turn = rz(math.atan2(back[1], back[0]) - math.pi / 2)
    W.add('shell', bowl, [[0, 0, -.2]], 1.0, rot=turn, cull=False)
    W.add('shell', bowl, [turn @ [0, .42, .16]], 1.05, rot=turn @ rx(math.radians(72)), cull=False)

# ------------------------------------------------------------------ 4. Snowflake monasteries
def w4(W, rng):
    W.mat('snow', 'eef2f4', rough=.6).mat('ice', '9fb7c7', rough=.25).mat('rock', '5c6670').mat('wall', 'c9c0b2').mat('roof', '5b3b34')
    W.mat('lit', 'ffcf7a', glow=5, pulse=1).mat('flake', 'ffffff', glow=1).mat('iron', '2e2b29', metal=.6, rough=.5)
    W.ground(lambda r, th: -.40 - .62 * r + .02 * r * np.sin(7 * th + 3 * np.log(r)), key='rock')
    P = koch(3); top = (np.r_[np.c_[P, np.ones(len(P))], [[0, 0, 1]]], [[i, (i + 1) % len(P), len(P)] for i in range(len(P))])
    side = (np.r_[np.c_[P, np.zeros(len(P))], np.c_[P, np.ones(len(P))]], [[i, (i + 1) % len(P), len(P) + (i + 1) % len(P), len(P) + i] for i in range(len(P))])
    tiers = []; rn, n = 36.0, 0
    while rn > .24:
        zt = -.22 - .5 * rn; tiers.append((rn, zt, n * .27)); rn *= .8; n += 1
    for rn, zt, a in tiers:
        th = rn * .4
        W.add('snow', top, [[0, 0, zt - th * .02]], [[rn, rn, th * .02]], a, cull=False)
        W.add('ice', side, [[0, 0, zt - th]], [[rn, rn, th]], a, cull=False, jit=.08)
    # monasteries on the tips of every tier, villages on the terraces
    tips = np.array([[math.cos(t), math.sin(t)] for t in np.arange(6) * TAU / 6 + math.pi / 2])
    for rn, zt, a in tiers:
        p = (rz(a)[:2, :2] @ (tips * .93 * rn).T).T; s = .05 * rn
        pos = np.c_[p, np.full(len(p), zt)]
        W.add('wall', CYL, pos, [[s, s, s * 3.5]]); W.add('roof', CONE, pos + [0, 0, s * 3.5], [[s * 1.3, s * 1.3, s * 1.8]]); W.add('lit', CYL, pos + [0, 0, s * 2.2], [[s * 1.02, s * 1.02, s * .3]])
    r, th = scatter(rng, .28, 34, q=1.08, n=60, jitter=.5); p2 = np.c_[r * np.cos(th), r * np.sin(th)]
    z = np.full(len(r), np.nan)
    for rn, zt, a in tiers[::-1]:
        poly = (rz(a)[:2, :2] @ (P * rn * .97).T).T; m = np.isnan(z) & inside(p2, poly); z[m] = zt
    m = ~np.isnan(z) & (np.hypot(*p2.T) > .26); p, z, r, th = p2[m], z[m], r[m], th[m]
    s = .03 * r * rng.uniform(.6, 1.3, len(r)); pos = np.c_[p, z]
    W.add('wall', BOX, pos, np.c_[s, s * 1.3, s * .9], th); W.add('roof', PYR, pos + np.c_[0 * s, 0 * s, s * .9], np.c_[s * 1.1, s * 1.4, s * .6], th)
    W.add('lit', BOX, pos + np.c_[0 * s, 0 * s, s * .35], np.c_[s * 1.02, s * 1.32, s * .15], th, jit=.4)
    # far peaks
    r, th = scatter(rng, 14, 36, q=1.2, n=11, jitter=.5); m = np.sin(th) > -.2
    W.add('rock', prism(7, 0), pol(r[m], th[m], -.2 - .5 * r[m]), np.c_[.5 * r[m], .5 * r[m], .75 * r[m]], th[m])
    W.add('snow', prism(7, 0), pol(r[m], th[m], -.2 - .5 * r[m] + .5 * r[m]), np.c_[.17 * r[m], .17 * r[m], .25 * r[m]], th[m])
    # snowfall
    r, th = scatter(rng, .3, 34, q=1.05, n=40, jitter=1)
    W.add('flake', ico(0), pol(r, th, rng.uniform(-.3, .25, len(r)) * r), .006 * r, obj='movers')
    # the lantern that holds the flame of world 5
    a = np.arange(6) * TAU / 6; posts = np.c_[.23 * np.cos(a), .23 * np.sin(a), np.full(6, -.24)]
    W.add('iron', CYL, posts, [[.018, .018, .48]]); W.add('iron', prism(6, .2), [[0, 0, .24]], [[.6, .6, .16]], cull=False)
    W.add('iron', HEX, [[0, 0, -.27]], [[.55, .55, .04]], cull=False); W.add('iron', CYL, [[0, 0, .4]], [[.04, .04, 2]], cull=False)

# ------------------------------------------------------------------ 5. Desert mandala
def w5(W, rng):
    W.mat('sand', 'c9a26f').mat('sand2', 'b88c5a').mat('tileA', '2c5a7a', rough=.2).mat('tileB', 'd8c9a8', rough=.25).mat('tileC', 'a0522d', rough=.3)
    W.mat('stone', 'd6b98c').mat('dome', 'e8dcc4').mat('lit', 'ffc46b', glow=4, pulse=1).mat('cloth', '8e3b2e').mat('gold', 'c9a24a', metal=.9, rough=.3)
    def h(r, th): return -.24 + ss(4, 8, r) * (.03 * r * np.sin(5 * th + 2.5 * np.log(r)) + .05 * (r - 4))
    W.ground(h, paint=lambda r, th: np.where(np.sin(5 * th + 2.5 * np.log(r)) > .2, 'sand2', 'sand'))
    # the mosaic: every ring of tiles is a little larger than the last
    q, n = 1.085, 56
    k = int(math.log(4.2 / .2) / math.log(q)); i, j = np.meshgrid(np.arange(k), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel()
    r = .2 * q ** i; th = (j + .5 * (i % 2)) * TAU / n
    pat = (np.floor(i / 3) + np.floor(j / (n / 8)) * 2 + (j % 7 == 0)) % 3
    for key, v in (('tileA', 0), ('tileB', 1), ('tileC', 2)):
        m = pat == v; W.add(key, BOX, pol(r[m], th[m], np.full(m.sum(), -.24)), np.c_[.075 * r[m], .1 * r[m], .012 * r[m]], th[m], jit=.12)
    # Sierpinski pyramids
    SP = sierpinski(3)
    r, th = scatter(rng, 4.6, 34, q=1.32, n=9, jitter=.4)
    W.add('stone', SP, pol(r, th, h(r, th) - .01 * r), np.c_[.42 * r, .42 * r, .42 * r], th, jit=.08)
    W.add('stone', SP, [[0, 26, h(26, 1.57)]], [[18, 18, 18]], cull=False); W.add('gold', PYR, [[0, 26, h(26, 1.57) + 13.3]], [[2.3, 2.3, 1.9]], cull=False)
    # the town around the mosaic
    r, th = scatter(rng, 4.3, 30, q=1.07, n=64, jitter=.5); keep = rng.random(len(r)) < .75; r, th = r[keep], th[keep]
    s = .045 * r * rng.uniform(.6, 1.3, len(r)); pos = pol(r, th, h(r, th) - .005 * r)
    W.add('stone', BOX, pos, np.c_[s, s, s * rng.uniform(.6, 1.6, len(r))], th); dm = rng.random(len(r)) < .3
    W.add('dome', ico(2), pos[dm] + np.c_[0 * s[dm], 0 * s[dm], s[dm] * 1.1], np.c_[s[dm], s[dm], s[dm]] * .9)
    W.add('lit', BOX, pos + np.c_[0 * s, 0 * s, s * .45], np.c_[s * 1.03, s * 1.03, s * .12], th, jit=.4)
    W.add('cloth', PYR, pos[~dm] + np.c_[.8 * s[~dm], 0 * s[~dm], 0 * s[~dm]], np.c_[s[~dm] * .7, s[~dm] * .7, s[~dm] * .6], th[~dm])
    # caravans circling
    r, th = scatter(rng, 4.5, 30, q=1.25, n=14, jitter=.3)
    W.add('cloth', BOX, pol(r, th, h(r, th)), np.c_[.03 * r, .012 * r, .012 * r], th + 1.57, obj='movers')
    W.add('gold', torus(.5, .06, 48, 8), [[0, 0, -.24]], [[.38, .38, .3]], cull=False)

# ------------------------------------------------------------------ 6. Treetop cities
def w6(W, rng):
    W.mat('floor', '2f3a24').mat('bark', '5b4433').mat('leaf', '4f7a3a').mat('leaf2', '3d6634').mat('hut', 'a88b62').mat('roof', '6e5a3a')
    W.mat('lit', 'ffcc7a', glow=4, pulse=1).mat('fly', 'f3f08a', glow=6, pulse=1).mat('petal', 'd7899a').mat('stem', '4a7a3a')
    W.ground(lambda r, th: -1.6 - .55 * r, key='floor')
    for k, key in enumerate(('leaf', 'leaf2')):
        T = branches(3, 3, .5, .7, up=.35, leaf=(ico(1), np.array([1, 1, .7])), seed=11 + k)
        r, th = scatter(rng, .45, 34, q=1.2, n=11, jitter=.6, skew=k * .5)
        m = ~((r > 9) & (np.sin(th) < .1)); r, th = r[m], th[m]   # open the near side so the camera can see in
        base = pol(r, th, -1.6 - .55 * r); hh = (1.6 + .55 * r) * .8 + .2 * r * rng.uniform(-.4, .3, len(r))
        vv, ff = T; tr = (vv, ff)
        W.add(key, tr, base, np.c_[.55 * hh, .55 * hh, hh], rng.uniform(0, TAU, len(r)), jit=.2)
        # huts round the trunks
        a = rng.uniform(0, TAU, len(r)); s = .05 * r
        hp = base + np.c_[np.cos(a) * s, np.sin(a) * s, hh * rng.uniform(.55, .8, len(r))]
        W.add('hut', CYL, hp, np.c_[s, s, s * .8]); W.add('roof', CONE, hp + np.c_[0 * s, 0 * s, s * .8], np.c_[s * 1.4, s * 1.4, s * .9]); W.add('lit', CYL, hp + np.c_[0 * s, 0 * s, s * .35], np.c_[s * 1.02, s * 1.02, s * .15])
    r, th = scatter(rng, .3, 30, q=1.06, n=30, jitter=1)
    W.add('fly', ico(0), pol(r, th, rng.uniform(-.6, .2, len(r)) * r), .005 * r, obj='movers')
    # the flower that holds world 7
    d = W.path[-1] / np.linalg.norm(W.path[-1]); F = facing(d)
    for ring, (n, rr, sz, tilt) in enumerate(((10, .25, (.07, .2, .02), .3), (12, .34, (.09, .26, .02), .55))):
        for k in range(n):
            a = k * TAU / n + ring * .3; Rp = F @ rz(a) @ rx(-tilt)
            W.add('petal', ico(2), Rp @ [0, rr, 0], [sz], rot=Rp, cull=False)
    W.add('stem', CYL, [[0, 0, -1.65]], [[.05, .05, 1.5]], cull=False)

# ------------------------------------------------------------------ 7. Hive empire
def w7(W, rng):
    W.mat('wax', 'c79a3c', rough=.35).mat('wax2', 'a37a2c', rough=.4).mat('honey', 'e89a2a', glow=1.6, rough=.1, pulse=.5).mat('chitin', '2b2420', rough=.3)
    W.mat('fur', 'b5822e').mat('wing', 'cfd6d6', rough=.15).mat('lit', 'ffd27a', glow=4, pulse=1).mat('eye', '1d1a18', rough=.2)
    def h(r, th): return -.26 + .07 * r
    W.ground(h, key='wax2')
    pos, sz = [], []
    for o in range(9):
        r0 = .24 * 2 ** o; a = .055 * r0 * 2; dx, dy = a * 1.5, a * math.sqrt(3)
        nx = int(r0 * 2 / dx) + 2; I, J = np.meshgrid(np.arange(-nx, nx + 1), np.arange(-nx, nx + 1), indexing='ij')
        x = I * dx; y = J * dy + (I % 2) * dy / 2; rr = np.hypot(x, y); m = (rr >= r0) & (rr < 2 * r0)
        pos.append(np.c_[x[m], y[m]]); sz.append(np.full(m.sum(), a))
    p = np.concatenate(pos); a = np.concatenate(sz); r = np.hypot(*p.T); th = np.arctan2(p[:, 1], p[:, 0])
    top = h(r, th) + .05 * r * rng.uniform(0, 1, len(r)) ** 2
    base = np.c_[p, h(r, th) - .1 * r]
    W.add('wax', HEX, base, np.c_[a * 1.9, a * 1.9, top - base[:, 2]], 0, jit=.12)
    hn = rng.random(len(r)) < .35
    W.add('honey', HEX, np.c_[p[hn], top[hn]], np.c_[a[hn] * 1.5, a[hn] * 1.5, a[hn] * .12], 0, jit=.2)
    lt = rng.random(len(r)) < .12
    W.add('lit', HEX, np.c_[p[lt], top[lt] - .3 * a[lt]], np.c_[a[lt] * 1.92, a[lt] * 1.92, a[lt] * .1])
    # the queen: her left eye holds world 8
    for c, s, key in (((.33, .28, .02), (.82, .55, .78), 'chitin'), ((.33, 1.0, .05), (1.1, 1.1, 1.0), 'fur'), ((.33, 2.0, .0), (1.2, 1.6, 1.1), 'fur')):
        W.add(key, ico(3), [c], [s], cull=False)
    for k, y in enumerate((1.6, 2.0, 2.4)): W.add('chitin', torus(.5, .09, 40, 8), [[.33, y, 0]], [[1.15, 1.0, 1.05]], rot=rx(math.pi / 2), cull=False)
    W.add('eye', ico(3), [[.66, 0, 0]], [[.33, .3, .36]], cull=False)
    for x in (.18, .48): W.add('chitin', prism(6, .5), [[x, .2, .3]], [[.03, .03, .55]], rot=rx(-.5) @ rz(0), cull=False)
    for x, ang in ((-.55, .5), (1.2, -.5)): W.add('wing', ico(2), [[x, 1.1, .6]], [[1.1, .5, .02]], rot=rz(ang) @ rx(.25), cull=False)
    # workers in flight
    for k in range(2):
        r, th = scatter(rng, .5, 30, q=1.16, n=14, jitter=.8)
        W.add('fur', ico(1), pol(r, th, h(r, th) + (.15 + .1 * k) * r), np.c_[.03 * r, .015 * r, .015 * r], th + 1.57, obj=f'movers{k}')

# ------------------------------------------------------------------ 8. Galaxy
def w8(W, rng):
    W.mat('starW', 'ffe2b8', glow=6, pulse=.4).mat('starB', 'bcd2ff', glow=7, pulse=.4).mat('dust', '3a2c33', rough=1).mat('planet', '7d8aa0')
    W.mat('planet2', 'a5876a').mat('ringm', 'c8b89a').mat('hab', 'cfd2d6', metal=.6, rough=.3).mat('lit', 'ffd08a', glow=4, pulse=1)
    for arm in range(2):
        r, th = scatter(rng, .28, 37, q=1.018, n=14, jitter=1.4, skew=2.6)
        th = th * .08 + arm * math.pi + 2.6 * np.log(r)
        sp = rng.normal(0, .14, len(r)) * r; pos = pol(r, th, rng.normal(0, .04, len(r)) * r) + np.c_[sp * np.sin(th), -sp * np.cos(th), 0 * r]
        s = .012 * r * rng.lognormal(0, .5, len(r)); b = rng.random(len(r)) < .35
        W.add('starB', ico(1), pos[b], s[b]); W.add('starW', ico(1), pos[~b], s[~b])
        W.add('dust', ico(1), pos[::5] + np.c_[0 * r[::5], 0 * r[::5], -.01 * r[::5]], np.c_[.06 * r[::5], .06 * r[::5], .008 * r[::5]], jit=.3)
    r, th = scatter(rng, .5, 34, q=1.28, n=9, jitter=.7)
    pos = pol(r, th, rng.normal(0, .08, len(r)) * r); s = .06 * r * rng.uniform(.5, 1.2, len(r)); two = rng.random(len(r)) < .5
    W.add('planet', ico(3), pos[two], s[two]); W.add('planet2', ico(3), pos[~two], s[~two])
    W.add('ringm', torus(.5, .03, 48, 4), pos[::2], np.c_[s[::2] * 1.9, s[::2] * 1.9, s[::2] * .3], rot=rx(.35))
    r, th = scatter(rng, .7, 30, q=1.45, n=5, jitter=.5)
    pos = pol(r, th, .05 * r); s = .1 * r
    W.add('hab', torus(.5, .04, 48, 6), pos, np.c_[s, s, s], rot=rx(.5), obj='movers'); W.add('lit', torus(.5, .015, 48, 6), pos, np.c_[s * .98, s * .98, s * 1.4], rot=rx(.5), obj='movers')
    # the ringed planet that holds world 1, and its moon
    W.add('ringm', torus(.5, .01, 64, 4), [[0, 0, 0]], [[.6, .6, .6]], rot=rx(.42), cull=False)
    W.add('planet2', ico(3), [[.5, .3, .12]], [[.06, .06, .06]], cull=False)

BUILD = [w1, w2, w3, w4, w5, w6, w7, w8]
LOOK = [  # sky, horizon, haze length, sun colour, sun strength, ambient, haze max
    ('5d8fb0', 'e3c9a3', 70, (1, .9, .78), 4.0, .7, .7),
    ('2c2018', '7a5a38', 60, (1, .86, .68), 4.6, .7, .65),
    ('0c3a4a', '2f7a80', 48, (.75, .95, 1), 2.6, .6, .78),
    ('8fb4d6', 'e8eef2', 55, (1, .85, .7), 3.6, .75, .7),
    ('d58a5c', 'f0c48a', 80, (1, .78, .55), 4.2, .7, .66),
    ('375a3a', '9bb08a', 60, (1, .93, .75), 3.4, .6, .72),
    ('5a3a14', 'c98f3a', 35, (1, .85, .6), 3.2, .55, .78),
    ('05060c', '1a1630', 120, (1, .95, .9), 1.0, .2, .5),
]
SHELL = [  # the outside of each world's globe, as seen from the world before it
    ('7a6a4a', '3f7d86', 6, .6, 0, 'noise'),    # 1: a planet
    ('e8e0c8', 'b9a26a', 40, .3, .2, 'rings'),  # 2: a clock face
    ('0b0b0c', '2a2420', 4, .05, 0, 'noise'),   # 3: an oil drop
    ('f1ece4', 'd9cfc4', 9, .15, .25, 'rings'), # 4: a pearl
    ('ffb14a', 'ff6a1a', 5, .5, 6, 'noise'),    # 5: a flame
    ('1f4f73', 'e6dcc2', 20, .2, 0, 'cells'),   # 6: a mosaic tile
    ('f2c94c', 'd77a2a', 30, .5, .3, 'rings'),  # 7: the flower's heart
    ('231f1c', '6b5532', 55, .2, 0, 'cells'),   # 8: a compound eye
]
NAMES = ['Spiral canyon city', 'Brass clockwork', 'Coral kingdom', 'Snowflake monasteries', 'Desert mandala', 'Treetop cities', 'Hive empire', 'Galaxy']
