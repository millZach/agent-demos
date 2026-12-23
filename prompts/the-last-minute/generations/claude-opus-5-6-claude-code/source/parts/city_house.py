"""City: houses. Real walls with holes, reveals, sills, cornices, dormers, chimneys and thick snow, put together by rules."""
from parts.city_kit import *

def openings(mb, fr, W, v0, v1, cols, rows, lod, r, sur=1, recess=.20, wall='wall', dark=False, sills=True, soft=4):
    """a piece of wall from v0 to v1 with windows. cols = [(centre, width)], rows = [(bottom, height)]"""
    cols = np.asarray(cols, float).reshape(-1, 2); rows = np.asarray(rows, float).reshape(-1, 2); nc, nr = len(cols), len(rows)
    ub = np.concatenate([[0], np.stack([cols[:, 0] - cols[:, 1] / 2, cols[:, 0] + cols[:, 1] / 2], 1).ravel(), [W]]); vb = np.concatenate([[v0], np.stack([rows[:, 0], rows[:, 0] + rows[:, 1]], 1).ravel(), [v1]])
    X, Y = np.meshgrid(ub, vb); n, m = X.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); keep = ~((i % 2 == 1) & (j % 2 == 1)); k = (i * m + j)[keep]; F = np.stack([k, k + 1, k + m + 1, k + m], -1); uv = np.stack([X.ravel(), Y.ravel()], -1)[F]
    mb.put(fr.p(X, Y).reshape(-1, 3), F, wall, uv)
    if not nc or not nr: return
    uc = np.tile(cols[:, 0], nr); w = np.tile(cols[:, 1], nr); b = np.repeat(rows[:, 0], nc); h = np.repeat(rows[:, 1], nc); N = len(uc); rid = np.zeros(N); wid = r.random(N)
    for q in range(nr):
        k = 0
        while k < nc: run = int(r.choice([1, 1, 2, 2, 3])); rid[q * nc + k:q * nc + min(k + run, nc)] = r.random() * .98 + .01; k += run
    if dark: rid[:] = 0
    a = np.stack([rid, wid, np.full(N, mb.hid)], -1); l, t = uc - w / 2, b + h; rr = uc + w / 2
    P = np.stack([fr.p(x, y, d) for d in (0, -recess) for x, y in ((l, b), (rr, b), (rr, t), (l, t))], 1); o = np.arange(N)[:, None, None] * 8; F = (o + np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])).reshape(-1, 4); mb.put(P, F, 'trim' if sur else wall, None, np.repeat(a, 4, 0))
    G4 = np.stack([fr.p(x, y, -recess + .01) for x, y in ((l, b), (rr, b), (rr, t), (l, t))], 1); uv = np.stack([np.stack([-w / 2, 0 * h], -1), np.stack([w / 2, 0 * h], -1), np.stack([w / 2, h], -1), np.stack([-w / 2, h], -1)], 1); mb.put(G4, np.arange(N * 4).reshape(-1, 4), 'glass', uv, a, np.stack([w, h, np.full(N, 1.0 if lod == 0 else 0.0)], -1))
    if lod == 0:
        d0, d1 = -recess, -recess + .07; e = .075
        B = [np.stack(x, -1) for x in ((l, l + e, b, t, 0 * l + d0, 0 * l + d1), (rr - e, rr, b, t, 0 * l + d0, 0 * l + d1), (l + e, rr - e, b, b + e * 1.2, 0 * l + d0, 0 * l + d1), (l + e, rr - e, t - e, t, 0 * l + d0, 0 * l + d1), (uc - .035, uc + .035, b + e, t - e, 0 * l + d0, 0 * l + d1 - .015), (l + e, rr - e, b + h * .68 - .03, b + h * .68 + .03, 0 * l + d0, 0 * l + d1 - .01))]
        for x in B: boxes(mb, fr, x, 'frame', a)
    z = 0 * l
    if sills:
        boxes(mb, fr, np.stack([l - .12, rr + .12, b - .13, b, z - .02, z + .15], -1), 'trim', a); on = r.random(N) < .93; snowbars(mb, fr, np.stack([l - .11, rr + .11, b, .07 + .12 * r.random(N), z - recess + .06, z + .15 + (.05 * r.random(N) - .03 if soft > 4 else 0)], -1)[on], a[on], soft, seed=int(mb.hid * 97))
    if sur >= 1: boxes(mb, fr, np.stack([l - .16, rr + .16, t, t + .24, z - .02, z + .05], -1), 'trim')
    if sur >= 2: boxes(mb, fr, np.concatenate([np.stack([l - .15, l, b, t, z - .02, z + .045], -1), np.stack([rr, rr + .15, b, t, z - .02, z + .045], -1)]), 'trim')
    if sur >= 3:
        boxes(mb, fr, np.stack([l - .24, rr + .24, t + .24, t + .36, z - .02, z + .20], -1), 'trim'); snowbars(mb, fr, np.stack([l - .23, rr + .23, t + .36, .06 + .08 * r.random(N), z, z + .20], -1), seed=3)

def appwin(mb, fr, u, v, w, h, r, lit=True):
    """a window with its own frame standing in front of a surface (dormers, gables)"""
    a = np.array([(r.random() * .98 + .01 if lit else 0, r.random(), mb.hid)]); e = .10
    boxes(mb, fr, [(u - w / 2 - e, u - w / 2, v - e, v + h + e, 0, .10), (u + w / 2, u + w / 2 + e, v - e, v + h + e, 0, .10), (u - w / 2, u + w / 2, v + h, v + h + e, 0, .10), (u - w / 2 - .05, u + w / 2 + .05, v - e, v, 0, .16)], 'trim', a)
    mb.put(fr.p([u - w / 2, u + w / 2, u + w / 2, u - w / 2], [v, v, v + h, v + h], .03), [(0, 1, 2, 3)], 'glass', [[(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]], a, [(w, h, 0.0)]); snowbars(mb, fr, [(u - w / 2 - .03, u + w / 2 + .03, v, .06 + .07 * r.random(), .03, .16)], a)

def dormer(mb, fr, u, v, w, h, depth, r, style=0, lod=1):
    """fr: the frame of the wall below, moved so that d = 0 is the front of the dormer"""
    f = fr.sub(u - w / 2, v); boxes(mb, f, [(0, w, -.6, h, -depth, 0)], 'slate'); boxes(mb, f, [(-.02, w + .02, -.6, h, -.12, .03)], 'trim'); appwin(mb, f.sub(0, 0, .03), w / 2, .18, w - .5, h - .38, r)
    o = .16; rh = w * (.55 if style == 0 else .18); p = f.p
    for x0, x1 in ((-o, w / 2), (w + o, w / 2)): roofside(mb, p(x0, h - .05, .2 if x0 < w / 2 else -depth - 1.0 * rh), p(x0, h - .05, -depth - 1.0 * rh if x0 < w / 2 else .2), p(x1, h + rh, -depth - 1.0 * rh if x0 < w / 2 else .2), p(x1, h + rh, .2 if x0 < w / 2 else -depth - 1.0 * rh), .20, .55, int(r.integers(1000)), .06, lip=.07)
    mb.put([p(-o + .05, h - .03, .10), p(w + o - .05, h - .03, .10), p(w / 2, h + rh - .04, .10)], [(0, 1, 2, 2)], 'trim')

def chimney(mb, x, y, z0, z1, sx, sy, r, pots=2):
    if r.random() < .22: h_ = r.uniform(1.6, 3.2); tube(mb, [(x, y, z1), (x, y, z1 + h_)], .022, 'metal', 4); [tube(mb, [(x - l_ / 2, y, z1 + h_ - q_), (x + l_ / 2, y, z1 + h_ - q_)], .012, 'metal', 4) for q_, l_ in ((.1, .7), (.4, .9), (.7, 1.1))]
    b = [(1, 1, 0.0)]; f = Fr((x - sx / 2, y - sy / 2, 0), (0, -1)); boxes(mb, f, [(0, sx, z0, z1, -sy, 0)], 'wall', None, b); boxes(mb, f, [(-.07, sx + .07, z1 - .42, z1 - .30, -sy - .07, .07), (-.10, sx + .10, z1, z1 + .12, -sy - .10, .10)], 'trim'); pad(mb, x - sx / 2 - .09, x + sx / 2 + .09, y - sy / 2 - .09, y + sy / 2 + .09, z1 + .12, .16 + .14 * r.random(), int(r.integers(999)))
    for k in range(pots):
        q = (k + .5) / pots - .5; px, py = (x + q * sx, y) if sx > sy else (x, y + q * sy); hh = .45 + .4 * r.random(); mb.rev([(.15, 0), (.13, hh), (.17, hh + .02), (.17, hh + .09), (.10, hh + .09), (.10, hh - .1), (0, hh - .1)], (px, py, z1 + .10), 'dark', 8)
        mb.smoke.append((px, py, z1 + .2 + hh))

def quoins(mb, fr, W, v0, v1, r):
    n = int((v1 - v0) / .46); k = np.arange(n); v = v0 + k * .46; w = np.where(k % 2, .62, .38); z = 0 * v; boxes(mb, fr, np.concatenate([np.stack([z - .03, w, v + .015, v + .445, z - .02, z + .045], -1), np.stack([W - w, z + W + .03, v + .015, v + .445, z - .02, z + .045], -1)]), 'trim')

def rail(mb, fr, u0, u1, v, d0, d1, r, snowy=True, step_=.13):
    """a balcony: slab, iron railing, snow"""
    boxes(mb, fr, [(u0, u1, v - .18, v, 0, d1)], 'trim'); n = int((u1 - u0) / step_); u = u0 + .03 + np.arange(n + 1) * (u1 - u0 - .06) / n; z = 0 * u; boxes(mb, fr, np.stack([u - .009, u + .009, z + v + .06, z + v + .98, z + d1 - .06, z + d1 - .042], -1), 'metal')
    for uu in (u0 + .03, u1 - .03): d = np.arange(.1, d1 - .08, step_); q = 0 * d; boxes(mb, fr, np.stack([q + uu - .009, q + uu + .009, q + v + .06, q + v + .98, d, d + .018], -1), 'metal')
    boxes(mb, fr, [(u0, u1, v + .98, v + 1.02, d1 - .075, d1 - .03), (u0, u1, v + .05, v + .08, d1 - .065, d1 - .04), (u0, u0 + .04, v + .98, v + 1.02, 0, d1 - .03), (u1 - .04, u1, v + .98, v + 1.02, 0, d1 - .03)], 'metal')
    if snowy: snowbars(mb, fr, [(u0, u1, v, .14, .02, d1)], k=8); snowbars(mb, fr, [(u0, u1, v + 1.02, .05, d1 - .085, d1 - .02)], k=8)

def gablewall(mb, x, d, H, hr, t=.30, up=.32, mat='wall', snowT=.16, seed=0):
    """fire wall between two roofs whose ridge runs along X: stands a little above the roof, snow on top"""
    y = [-d / 2 - .1, d / 2 + .1]; P = [(x + s * t / 2, a, b) for s in (-1, 1) for a, b in ((y[0], H - 1.0), (y[1], H - 1.0), (y[1], H + up - .1), (0, H + hr + up), (y[0], H + up - .1))]; mb.put(P, [(0, 1, 2, 2), (0, 2, 3, 4), (5, 6, 7, 7), (5, 7, 8, 9), (4, 9, 8, 3), (3, 8, 7, 2), (0, 5, 9, 4), (1, 6, 7, 2)], mat)
    o = .05
    for s in (-1, 1): a, b = (x - s * -t / 2 - s * -o * -1, 0) if 0 else (x, 0); q = t / 2 + o; A, B = (x - q, s * -y[1], H + up - .1), (x + q, s * -y[1], H + up - .1); C, D = (x + q, 0, H + hr + up), (x - q, 0, H + hr + up); A, B, C, D = (A, B, C, D) if s > 0 else (B, A, D, C); snowslab(mb, A, B, C, D, snowT, .9, seed + s, 0, .05)

def house(key, w, d, floors, roof='side', lod=1, kind=None, sides=(0, 0), gh=4.3, fh=3.4, back=True, hid=None, sur=None, balc=0.0, dorm=None, dorm2=0, light=0, res=None, turret=None, cols=None, base=12, pitch=None, chim=None):
    """a whole house, front toward -Y, middle of its footprint at the origin, street level at 0. Returns the collector (its .top is the height of the ridge)"""
    r = rng('house', key); kind = int(r.choice([0, 0, 1, 1, 2])) if kind is None else kind; mb = MB(r.random() if hid is None else hid, kind); mb.smoke = []; H = gh + floors * fh; res = res or (.45 if lod == 0 else .95); sur = int(r.choice([0, 1, 1, 2, 3])) if sur is None else sur
    F = Fr((-w / 2, -d / 2, 0), (0, -1)); R = Fr((w / 2, -d / 2, 0), (1, 0)); Bk = Fr((w / 2, d / 2, 0), (0, 1)); Lf = Fr((-w / 2, d / 2, 0), (-1, 0)); ww = r.uniform(.95, 1.25); wh = r.uniform(1.7, 2.1); sp = r.uniform(2.1, 2.8)
    if base: mb.put([(x * w / 2, y * d / 2, z) for z in (-base, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'wall')
    def grid_(W, n=None): n = n or max(1, int(round((W - .6) / sp))); s = (W - .4) / n; return [(.2 + s * (k + .5), ww) for k in range(n)]
    frs = [(F, w, 1, cols), (R, d, sides[1], None), (Bk, w, 1 if back else 0, None), (Lf, d, sides[0], None)]
    for fr, W, on, nc in frs:
        if on == 0: mb.put(fr.p([0, W, W, 0], [0, 0, H, H]), [(0, 1, 2, 3)], 'wall', [[(0, 0), (W, 0), (W, H), (0, H)]]); continue
        c = grid_(W, nc); front = fr is F or on == 2; g = [(u, min(ww * 1.35, 1.7)) for u, _ in c]; openings(mb, fr, W, 0, gh, g, [(.75, gh - 1.75)], lod, r, 1, .28)
        top = [(gh + k * fh + .85, wh if k < floors - 1 else wh * .82) for k in range(floors)]; openings(mb, fr, W, gh, H, c, top, lod, r, sur if front else min(sur, 1))
        if front:
            profile(mb, fr, 0, W, [(0, gh - .35), (.10, gh - .30), (.12, gh - .12), (.22, gh - .05), (.22, gh), (0, gh + .05)], 'trim'); snowbars(mb, fr, [(0, W, gh + .01, .12, 0, .23)], k=max(5, int(W / 1.2)), seed=7)
            if r.random() < .5 and floors > 3: q = gh + fh * (floors - 1); profile(mb, fr, 0, W, [(0, q - .12), (.12, q - .06), (.12, q), (0, q + .03)], 'trim'); snowbars(mb, fr, [(0, W, q, .08, 0, .13)], k=max(5, int(W / 1.2)), seed=8)
            if (kind != 2 and r.random() < .45) or lod == 0: quoins(mb, fr, W, .2, H - .5, r)
            if balc:
                for k in range(1, floors):
                    for j, (u, _) in enumerate(c):
                        if r.random() < balc: rail(mb, fr, u - ww / 2 - .35, u + ww / 2 + .35, gh + k * fh + .80, 0, .95, r)
        profile(mb, fr, 0, W, [(0, H - .62), (.08, H - .58), (.10, H - .34), (.26, H - .20), (.40, H - .10), (.42, H), (0, H)], 'trim')
        x = .25 if r.random() < .5 else W - .25; tube(mb, fr.p([x, x], [.3, H - .3], .11), .06, 'metal', 6)
    # a bay with its own windows on some houses
    if w > 9 and floors >= 3 and r.random() < .35 and lod == 1:
        n = int(r.integers(2, floors + 1)); u = r.choice([.28, .5, .72]) * w; bw = 2.5; f2 = F.sub(u - bw / 2, 0, .85); openings(mb, f2, bw, gh - .3, gh + n * fh - .4, [(bw * .27, .85), (bw * .73, .85)], [(gh + k * fh + .7, wh) for k in range(n)], lod, r, 0, .12)
        boxes(mb, F, [(u - bw / 2, u + bw / 2, gh - .5, gh - .3, 0, .9)], 'trim'); 
        for s in (0, 1): mb.put(F.p([u - bw / 2 + s * bw] * 4, [gh - .3, gh - .3, gh + n * fh - .4, gh + n * fh - .4], [0, .85, .85, 0]), [(0, 1, 2, 3)], 'wall')
        zt = gh + n * fh - .4; boxes(mb, F, [(u - bw / 2 - .1, u + bw / 2 + .1, zt, zt + .18, 0, .97)], 'trim'); snowbars(mb, F, [(u - bw / 2 - .08, u + bw / 2 + .08, zt + .18, .30, 0, .97)], k=7)
    s0 = int(r.integers(10000)); T = r.uniform(.24, .36); slip = r.choice([.0, .12, .25, .4]); ov = .38
    if roof == 'side':
        a = math.tan(pitch or r.uniform(.80, .98)); hr = d / 2 * a; sky_ = [(r.uniform(.2, .8) * w - w / 2, .62)] if r.random() < .5 and not light else [((k + .5 + r.uniform(-.2, .2)) / max(light, 1) * w - w / 2, .80) for k in range(light)]; z = H - ov * a + .05; A, B, C, D = (-w / 2, -d / 2 - ov, z), (w / 2, -d / 2 - ov, z), (w / 2, 0, H + hr), (-w / 2, 0, H + hr); roofside(mb, A, B, C, D, T, res, s0, slip, [(u / w + .5, t, .60) for u, t in sky_]); roofside(mb, (w / 2, d / 2 + ov, z), (-w / 2, d / 2 + ov, z), D, C, T, res * 1.3, s0 + 1, slip * .7); mb.top = H + hr
        for s in (-1, 1): mb.put([(s * w / 2, -d / 2, H), (s * w / 2, d / 2, H), (s * w / 2, 0, H + hr)], [(0, 1, 2, 2)], 'wall')
        for s, on in ((-1, sides[0]), (1, sides[1])):
            if on == 2: f5 = (Lf if s < 0 else R).sub(d / 2, H); [appwin(mb, f5, u, v, .85, 1.35, r) for u, v in ((-2.6, 1.1), (0, 1.1), (2.6, 1.1), (-1.2, 4.2), (1.2, 4.2))]; appwin(mb, f5, 0, 7.4, .6, .9, r); boxes(mb, f5, [(u - .32, u + .32, v - .04, v + .04, 0, .06) for u, v in ((-5, .6), (-3.4, 3.4), (3.4, 3.4), (5, .6), (0, 6.3))], 'metal')
        if r.random() < .7 or 2 in sides:
            for s in (-1, 1): gablewall(mb, s * (w / 2 - .17), d, H, hr, seed=s0 + 5 * s)
        tube(mb, [(-w / 2, -d / 2 - ov - .05, z - .02), (w / 2, -d / 2 - ov - .05, z - .02)], .08, 'metal', 5)
        nd_ = int(r.integers(0, max(2, w // 3.2))) if dorm is None else dorm; dw = 1.7
        for k in range(nd_): u = w * (k + 1) / (nd_ + 1); set_ = 1.2 + .3 * r.random(); dormer(mb, F.sub(0, H + set_ * a, -set_), u, 0, dw, 1.75, 1.75 / a, r, int(r.random() < .3), lod)
        cp = [(s * (w / 2 - .55), r.uniform(-1.2, 1.2)) for s in ((-1, 1) if r.random() < .8 else (r.choice([-1, 1]),))] + ([(r.uniform(-.25, .25) * w, r.uniform(-1.6, .8))] if r.random() < .6 else [])
        for x, y in cp: chimney(mb, x, y, H + hr * .4, H + hr + r.uniform(1.0, 2.2), .75, r.uniform(1.2, 2.2), r, int(r.integers(2, 5)))
        for k in range(dorm2): u = w * (k + .75) / (dorm2 + .5); sb = d * .5 * .60; dormer(mb, F.sub(0, H + sb * a, -sb), u, 0, 1.3, 1.25, 1.25 / a, r, 0, lod)
        for u, t in sky_:
            y = -d / 2 * (1 - t); n = np.array([0, -a, 1]) / math.hypot(a, 1); up = np.array([0, 1, a]) / math.hypot(a, 1); c = np.array([u, y, H + hr * t]) + n * .16; q8 = [c + (sx * .55, 0, 0) + sy * .70 * up for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; mb.put(q8 + [p - n * .2 for p in q8], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 1, 2, 3)], 'metal'); c = c + n * .012; mb.put([c + (-.45, 0, 0) - .6 * up, c + (.45, 0, 0) - .6 * up, c + (.45, 0, 0) + .6 * up, c + (-.45, 0, 0) + .6 * up], [(0, 1, 2, 3)], 'glass', [[(-.45, 0), (.45, 0), (.45, 1.2), (-.45, 1.2)]], [(r.random() + (1.01 if r.random() < .55 else 0), r.random(), mb.hid)], [(.9, 1.2, 0)]); boxes(mb, Fr((u - .55, y - .5, H + hr * t), (0, -1)), [(0, 1.1, -1.2, .1, -.6, .0)], 'metal') if 0 else None
    elif roof == 'front':
        a = math.tan(pitch or r.uniform(.86, 1.05)); hr = w / 2 * a; z = H - ov * a + .05; dn = d / 2 - .25
        for s in (-1, 1):
            q = [(s * (w / 2 + ov), -s * dn * -1 * -1, z)]; A = (s * (w / 2 + ov), s * -dn if s > 0 else dn, z); B = (s * (w / 2 + ov), s * dn if s > 0 else -dn, z); C = (0, B[1], H + hr); D = (0, A[1], H + hr); roofside(mb, A, B, C, D, T, res, s0 + s, slip)
        mb.top = H + hr
        for y, fr in ((-1, F), (1, Bk)):
            stepped = r.random() < .45 and y < 0
            if stepped:
                n = max(3, int(round(hr / 1.35))); sh = (hr + .9) / n
                for k in range(n):
                    hwk = w / 2 * (1 - k / n) + .05 if k < n - 1 else w / 2 / n + .35; zz = H + k * sh; f3 = fr.sub(w / 2 - hwk, 0); cc = [(hwk, .8)] if 1 <= k < n - 1 and k % 2 == 1 and hwk > 1.2 else []; cc = [(hwk - 1.1, .8), (hwk + 1.1, .8)] if cc and hwk > 2.4 else cc
                    openings(mb, f3, 2 * hwk, zz, zz + sh, cc, [(zz + .12, sh - .3)] if cc else [], lod, r, 0, .15, sills=False); boxes(mb, f3, [(0, 2 * hwk, zz, zz + sh, -.45, -.18)], 'wall', back=True); 
                    nx = w / 2 * (1 - (k + 1) / n) + .05 if k < n - 2 else w / 2 / n + .35
                    for u0, u1 in (((-.06, hwk - nx), (hwk + nx, 2 * hwk + .06)) if k < n - 1 else ((-.06, 2 * hwk + .06),)): boxes(mb, f3, [(u0, u1, zz + sh, zz + sh + .10, -.50, .07)], 'trim'); snowbars(mb, f3, [(u0, u1, zz + sh + .10, .24, -.48, .08)], k=6, seed=k)
            else:
                mb.put([fr.p(0, H), fr.p(w, H), fr.p(w / 2, H + hr)], [(0, 1, 2, 2)], 'wall', [[(0, H), (w, H), (w / 2, H + hr), (w / 2, H + hr)]])
                for x in (0, 1):   # sloping cap stones with snow
                    e0, e1 = (fr.p(-.25, H - .15, .12), fr.p(w / 2, H + hr + .25, .12)) if x == 0 else (fr.p(w + .25, H - .15, .12), fr.p(w / 2, H + hr + .25, .12)); inn = -fr.N * .5; P = [e0, e1, e1 + inn, e0 + inn]; P = P + [p_ + np.array([0, 0, -.35]) for p_ in P]; mb.put(P, [(0, 1, 2, 3), (4, 5, 1, 0), (7, 6, 2, 3)], 'trim'); snowslab(mb, *( (e0 + inn, e0, e1, e1 + inn) if x == 0 else (e0, e0 + inn, e1 + inn, e1)), .18, .7, s0 + 11 + x, 0, .05)
                if y < 0:
                    f3 = fr.sub(0, H); appwin(mb, f3, w / 2 - (1.0 if w > 8 else 0), .6, .85, 1.35, r); w > 8 and appwin(mb, f3, w / 2 + 1.0, .6, .85, 1.35, r); hr > 6 and appwin(mb, f3, w / 2, 3.2, .7, 1.1, r)
        for k in range(int(r.integers(2, 4))): x = r.choice([-1, 1]) * r.uniform(.6, w * .22); chimney(mb, x, r.uniform(-.25, .35) * d, H + hr * .3, H + hr + r.uniform(.6, 1.7), .8, r.uniform(1.0, 1.7), r, int(r.integers(1, 4)))
        if d > 9:
            for s in (-1, 1):
                if r.random() < .5: fr = R if s > 0 else Lf; dormer(mb, fr.sub(0, H + 1.4 * a, -1.4), d * .5, 0, 1.6, 1.6, 1.6 / a, r, 0, lod)
    else:       # mansard or hip
        mh = r.uniform(3.2, 3.9) if roof == 'mansard' else 0; ins = mh / math.tan(1.24) if mh else 0; a = math.tan(.42 if mh else (pitch or .82)); W2, D2 = w - 2 * ins, d - 2 * ins; hh = min(W2, D2) / 2 * a; z1 = H + mh; rx = max(0, W2 / 2 - D2 / 2); ry = max(0, D2 / 2 - W2 / 2); o = .0 if mh else ov
        q0 = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; q1 = [(-W2 / 2 - o, -D2 / 2 - o), (W2 / 2 + o, -D2 / 2 - o), (W2 / 2 + o, D2 / 2 + o), (-W2 / 2 - o, D2 / 2 + o)]; top = [(-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry)]
        for k in range(4):
            j = (k + 1) % 4
            if mh:
                mb.put([(*q0[k], H), (*q0[j], H), (*q1[j], z1), (*q1[k], z1)], [(0, 1, 2, 3)], 'slate'); snowslab(mb, (*q0[k], H + .02), (*q0[j], H + .02), (*q1[j], z1), (*q1[k], z1), .13, res, s0 + k, .74, .0)
                L = [w, d, w, d][k]; fr = [F, R, Bk, Lf][k]; f4 = fr.sub(0, z1 - .05, -ins); boxes(mb, f4, [(ins - .15, L - ins + .15, -.12, .12, -.2, .16)], 'trim')
                if k == 0 or (k in (1, 3) and sides[0 if k == 3 else 1]):
                    c = grid_(L, cols if k == 0 else None); c = c[::2] if len(c) > 5 and r.random() < .5 else c
                    for u, _ in c:
                        if .9 < u < L - .9: dormer(mb, fr.sub(0, H + .25, -.35), u, 0, 1.55, 2.25, 1.0, r, int(s0 % 3 == 0), lod)
                snowbars(mb, fr, [(0, L, H, .22, -.12, .42)], k=max(6, int(L / .9)), seed=20 + k)
            A, B, C, D = (*q1[k], z1 - o * a), (*q1[j], z1 - o * a), (*top[j], z1 + hh), (*top[k], z1 + hh); mb.put([A, B, C, D], [(0, 1, 2, 3)], 'slate'); snowslab(mb, A, B, C, D, T * 1.15, res, s0 + 10 + k, 0 if mh else slip, .12)
        mb.top = z1 + hh
        for k in range(chim if chim is not None else int(r.integers(2, 4))): s = -1 if k % 2 else 1; chimney(mb, s * r.uniform(.25, .42) * W2, r.uniform(-.3, .3) * D2, z1 - .5, z1 + hh * .6 + r.uniform(1.4, 2.6), .8, r.uniform(1.4, 2.8), r, int(r.integers(2, 6)))
    return mb

def revsnow(mb, pr, c, T=.25, seg=32, seed=0, slip=.4, sc=(1, 1), a0=0.0, wind=0.0):
    """snow lying on a turned shape (dome, spire): pr = [(r, z)] from bottom to top"""
    p = np.asarray(pr, float)
    if len(p) < 40: cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); q_ = np.linspace(0, cum[-1], max(len(p), min(48, int(cum[-1] / .35) + 2))); p = np.stack([np.interp(q_, cum, p[:, 0]), np.interp(q_, cum, p[:, 1])], -1)
    g = np.gradient(p, axis=0); n = np.stack([g[:, 1], -g[:, 0]], -1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; n *= np.where(n[:, :1] < 0, -1, 1); a = a0 + np.arange(seg + 1) * 2 * math.pi / seg; big = fbm(np.cos(a)[None] * 1.3 + p[:, 1:2] * .10 + 5, np.sin(a)[None] * 1.3 + 5, seed, 3) + .10 * fbm(np.cos(a)[None] * 6 + 5, p[:, 1:2] * .8 + np.sin(a)[None] * 6, seed + 7, 3) + wind * np.cos(a - 3.6)[None] * (.75 + .5 * vn(a[None] * 0 + p[:, 1:2] * .9, 0 * p[:, 1:2], seed)); flat = np.clip(1.3 * n[:, 1:2], 0, 1)
    th = T * np.clip((big + (flat - .5) * .35 - np.quantile(big, slip)) / .05 + .4, -.4, 1) * (.7 + .5 * vn(a[None] * 3, p[:, 1:2], seed)); th[0] = -.05; R = p[:, :1] + n[:, :1] * th; Z = p[:, 1:2] + n[:, 1:2] * th; mb.grid(np.stack([c[0] + sc[0] * R * np.cos(a), c[1] + sc[1] * R * np.sin(a), c[2] + Z], -1), 'snow')

def lancet(mb, fr, u, v, w, h, r, d=.28, inner='dark', louvre=False, lit=False, trimw=.22, round_=False):
    """a pointed church window: ring of stone standing out, dark or lit inside"""
    k = np.linspace(0, 1, 7); hw = w / 2; arc = [(u + hw - w * (1 - math.cos(q * math.pi / 3)), v + h - w * .866 + w * math.sin(q * math.pi / 3)) for q in k]; arc = [(u + hw * math.cos(q * math.pi / 2), v + h - hw + hw * math.sin(q * math.pi / 2)) for q in k] if round_ else arc; pts = [(u - hw, v), (u + hw, v)] + arc + [(2 * u - x, y) for x, y in arc[::-1][1:]]; q = np.array(pts); cen = np.array([u, v + h * .45]); o = q + (q - cen) / np.linalg.norm(q - cen, axis=1)[:, None] * trimw; o[:2] = q[:2] + np.array([[-trimw, -.05], [trimw, -.05]])
    n = len(q); ci = np.vstack([q, q[:1]]); co = np.vstack([o, o[:1]]); mb.grid(np.stack([fr.p(co[:, 0], co[:, 1], 0), fr.p(co[:, 0], co[:, 1], d * .7), fr.p(ci[:, 0], ci[:, 1], d), fr.p(ci[:, 0], ci[:, 1], .02)]), 'trim', smooth=False)
    a = (r.random() * .98 + .01 if lit else 0, r.random(), mb.hid); P = fr.p(q[:, 0], q[:, 1], .03); c = fr.p(u, v + h * .4, .03); F = [(i, (i + 1) % n, n, n) for i in range(n)]; uvp = np.vstack([q - (u, v), [(0, h * .4)]]); mb.put(np.vstack([P, c]), F, 'glass' if lit else inner, uvp[np.array(F)], [a] * n, [(w, h, 0.0)] * n)
    if louvre: z = np.arange(v + .3, v + h - w * .7, .42); e = 0 * z; boxes(mb, fr, np.stack([e + u - hw, e + u + hw, z, z + .07, e + .02, e + d * .85], -1), 'slate')
    snowbars(mb, fr, [(u - hw, u + hw, v, .16, .03, d)])
