"""World 8 helper: the other baked pictures: gas giants, moons, a living planet, habitat land, rings, nebula and far-galaxy cards. See w8_maps.py."""
from w8_maps import *
QUICK = '--quick' in sys.argv
def size(w): return w // 4 if QUICK else w // 2 if HALF else w

# ---------------------------------------------------------------- gas giants: bands sheared and curled by a flow
GIANTS = {      # bands: latitude (0 south .. 1 north) -> colour; turb: how wild; spots: (lon, lat, radius, colour)
    'giant_rust': dict(seed=100, turb=.50, bands=[(0, '8f8c86'), (.07, 'a59b8c'), (.13, 'b9a88c'), (.18, 'c9b594'), (.21, 'a87850'), (.25, 'd9c8a8'), (.31, 'e3d6bb'), (.335, 'b98b62'), (.36, '8a553b'), (.40, 'a06a49'), (.425, 'd8bd95'), (.46, 'efe4cd'), (.52, 'e9dcc0'), (.55, 'd2b186'), (.58, '95603f'), (.63, '7a4c34'), (.655, 'c79c70'), (.69, 'e2d3b4'), (.74, 'd0b692'), (.77, 'a87f5b'), (.81, 'cdb898'), (.87, 'ad9f8c'), (1, '8b8a88')], spots=[(.30, .335, .046, '9c5236'), (.62, .33, .017, 'f1e7d3'), (.68, .325, .014, 'efe3cc'), (.74, .33, .016, 'f1e7d3'), (.12, .68, .015, '7a4026')]),
    'giant_gold': dict(seed=200, turb=.42, bands=[(0, '7d7a70'), (.10, '9c9078'), (.20, 'b8a67f'), (.30, 'cdb98c'), (.36, 'd9c79c'), (.42, 'c8ae7c'), (.47, 'e2d2aa'), (.53, 'ead9b2'), (.58, 'cfb683'), (.64, 'd8c59a'), (.72, 'bfa97e'), (.80, 'a8997c'), (.90, '8a8678'), (1, '6f7372')], spots=[(.4, .62, .012, 'f0e4c6')]),
    'giant_slate': dict(seed=300, turb=.40, bands=[(0, '4d5a68'), (.12, '5f6f7e'), (.22, '768897'), (.30, '8b9ba6'), (.36, '65798a'), (.44, '9dabb2'), (.50, 'b9c1c1'), (.56, '8fa0aa'), (.63, '5c7081'), (.70, '8495a0'), (.80, '6a7c8b'), (.90, '55636f'), (1, '46525e')], spots=[(.55, .36, .030, '3f4f60'), (.60, .345, .012, 'd5d8d6')]),
}
def giant(name):
    def make(out):
        g = GIANTS[name]; w = size(4096); h = w // 2; sd = g['seed']; y, x = np.mgrid[0:h, 0:w].astype('f4')
        wl, hl = w // 2, h // 2; yl = (np.arange(hl) + .5) / hl; nb = np.interp(yl, np.linspace(0, 1, 40), np.random.default_rng(sd + 1).normal(0, 1, 40)); jets = nd.gaussian_filter1d(nb, hl / 60); jets /= np.abs(jets).max()
        vx, vy = curl(hl, wl, sd + 2, [(3.6, 5, 34, .70), (3.3, 14, 80, .95), (3.0, 45, 220, .30)], sx=.62); edge = np.abs(np.gradient(jets)); edge = nd.gaussian_filter1d(edge / edge.max(), hl / 90); amp = (.22 + 1.1 * edge)[:, None] * g['turb'] * np.sin(np.pi * np.clip(yl, .02, .98))[:, None]
        patch = np.exp(.55 * field(hl, wl, sd + 9, 2.4, 2, 20, sx=.4)); vx = vx * amp * patch * 1.35 + jets[:, None] * 2.6; vy = vy * amp * patch * 1.15
        Y, X = np.mgrid[0:hl, 0:wl].astype('f4')
        for lo, la, rr, _ in g['spots']:
            dx = (np.mod(X / wl - lo + .5, 1) - .5) * 2 / 1.55; dy = Y / hl - la; q = np.hypot(dx, dy) / rr; k = np.exp(-(q / 1.25) ** 4); swirl = 4.6 * q * np.exp(-q ** 2 * .55) * (1 if la < .5 else -1)
            vx = vx * (1 - k) + swirl * (-dy / rr) / (q + .05) * 1.55; vy = vy * (1 - k) + swirl * (dx / rr) / (q + .05)
        by, bx = trace(vx.astype('f4'), vy.astype('f4'), 36, 2.3 * wl / 2048)
        # full-size map of where the gas came from; the sideways drift is stored as an offset so that it wraps
        dx = samp((bx - X).astype('f4'), (y + .5) / 2 - .5, (x + .5) / 2 - .5) * 2; ys = samp(by.astype('f4'), (y + .5) / 2 - .5, (x + .5) / 2 - .5) * 2 + .5; xs = x + dx
        n1 = samp(field(h, w, sd + 20, 2.2, 6, None, sx=.35), ys, xs); n2 = samp(field(h, w, sd + 21, 1.5, 60, None, sx=.22), ys, xs); n3 = field(h, w, sd + 22, 1.4, 40, None, 6.0, 0.0)
        la = ys / h + .0075 * n1 + .0026 * n2 + .0012 * n3; col = ramp(la, g['bands']); streak = np.interp(la, np.linspace(0, 1, 900), nd.gaussian_filter1d(np.random.default_rng(sd + 30).normal(0, 1, 900), .8)).astype('f4')
        col = col * np.exp(.10 * streak + .055 * n2 + .05 * n1 + .03 * n3)[..., None]
        for lo, l0, rr, c in g['spots']:
            ddx = (np.mod(xs / w - lo + .5, 1) - .5) * 2 / 1.55; q = np.hypot(ddx, ys / h - l0) / rr + .07 * n2; m = (ss(1.0, .72, q) * .85)[..., None]; ring = (np.exp(-((q - 1.12) / .16) ** 2) * .45)[..., None]
            col = col * (1 - m) + lin(c) * (1 + .10 * n2[..., None]) * m; col = col * (1 - ring) + lin('efe6d2') * ring
        save(f'{out}/{name}.png', enc(col)[::-1])
    return make

# ---------------------------------------------------------------- cratered moons: height (16 bit) and how bright the ground is
def sphere_dirs(w, h): y, x = np.mgrid[0:h, 0:w].astype('f4'); return (x + .5) / w * TAU, (y + .5) / h * math.pi - math.pi / 2
def moon(out):
    w = size(4096); h = w // 2; rng = np.random.default_rng(700); lo, la = sphere_dirs(w, h); H = np.zeros((h, w), 'f4'); B = np.zeros((h, w), 'f4')
    base = field(h, w, 701, 2.4, 2, None); mare = ss(.25, .95, field(h, w, 702, 3.2, 2, 30) + .12 * base); n = 1400 if QUICK else 14000; rad = np.clip(.0060 * rng.pareto(1.65, n) + .0034, 0, .22); rad[:3] = (.20, .16, .13); rad = np.sort(rad)[::-1]; cla = np.arcsin(rng.uniform(-.985, .985, n)); clo = rng.uniform(0, TAU, n); fresh = rng.random(n) ** 5; fresh[:20] *= .25
    for r, a, o, f in zip(rad, cla, clo, fresh):
        m = 2.4 if f < .6 else 6.0; y0, y1 = [int(np.clip((a + k * r * m + math.pi / 2) / math.pi * h, 0, h)) for k in (-1, 1)]; hw = min(int(r * m / max(math.cos(a), .12) / TAU * w) + 2, w // 2); cx = int(o / TAU * w); xs = np.arange(cx - hw, cx + hw) % w
        if y1 - y0 < 2: continue
        sl = np.ix_(np.arange(y0, y1), xs); A, O = la[sl], lo[sl]; c = np.sin(a) * np.sin(A) + np.cos(a) * np.cos(A) * np.cos(O - o); q = np.arccos(np.clip(c, -1, 1)) / r; dep = r * (.22 if r < .03 else .22 * (.03 / r) ** .45)
        an = np.arctan2(A - a, (np.mod(O - o + math.pi, TAU) - math.pi) * math.cos(a)); q = q * (1 + .045 * np.sin(an * 5 + o * 9) + .03 * np.sin(an * 11 + a * 30))
        bowl = np.where(q < 1, (np.clip(q, .42 if r > .02 else 0, 1) ** 2 - 1) * dep, 0); rim = dep * .42 * np.exp(-((q - 1) / .16) ** 2) + dep * .26 * np.where(q > 1, np.maximum(q, 1e-3) ** -3.0, 0) * (q < 2.4); peak = dep * .55 * np.exp(-(q / .13) ** 2) * (r > .035)
        fill = ss(1.15, .8, q); H[sl] = H[sl] * (1 - .86 * fill) + bowl + rim + peak
        if f > .6: rays = np.exp(-q / 1.7) * (.35 + .65 * np.abs(np.sin(an * 4.5 + o * 5) * np.sin(an * 7.3 + a * 9)) ** .7); B[sl] += rays * (f - .5) * 1.3
    H = H * (1 - .55 * mare) - .0016 * mare + .0011 * base + .0006 * field(h, w, 703, 1.6, 40, None); lo_, hi_ = np.percentile(H[::5, ::5], (.02, 99.98)); print('   moon height range', lo_, hi_)
    hh_ = ((H - lo_) / (hi_ - lo_))[::-1]; save(f'{out}/moon_height.png', hh_.reshape(h // 2, 2, w // 2, 2).mean((1, 3)), gray16=True); save(f'{out}/moon_bright.png', np.clip(.62 - .30 * mare + .05 * base + .03 * field(h, w, 704, 1.6, 30, None) + .30 * B, 0, 1)[::-1])

# ---------------------------------------------------------------- a living planet: land, sea and cloud; alpha = city lights
def contour(f, share): return np.quantile(f[::7, ::7], share)
def over(col, c, a): return col * (1 - a[..., None]) + c * a[..., None]
def earth(out):
    w = size(4096); h = w // 2; lo, la = sphere_dirs(w, h); lat = np.abs(la) / (math.pi / 2); e = field(h, w, 801, 2.5, 2, None) + .10 * field(h, w, 802, 1.5, 30, None); sea = contour(e, .60); land_ = ss(sea - .015, sea + .015, e); alt = np.clip((e - sea) / 2.2, 0, 1)
    wet = field(h, w, 803, 2.4, 3, None) * .16 + np.cos(la * 6) * .22 + .5; col = ramp(np.clip(wet + .04 * field(h, w, 804, 1.4, 40, None), 0, 1), [(0, 'b9986c'), (.35, 'a3835a'), (.5, '7d7549'), (.65, '4c5a35'), (.85, '35482d'), (1, '2c3f2a')])
    col = over(col, lin('7e6f60'), .35 * ss(.2, .8, alt)); water = ramp(np.clip((sea - e) / 1.2, 0, 1), [(0, '3f7f80'), (.10, '1f5468'), (.4, '143a52'), (1, '0d2a41')]); col = over(water, col, land_); ice = ss(.80, .90, lat + .05 * field(h, w, 805, 1.8, 8, None)); col = over(col, lin('e6ebee'), ice)
    vx, vy = curl(h // 2, w // 2, 810, [(3.6, 3, 24, 1.0), (3.0, 12, 90, .8)]); by, bx = trace(vx, vy, 10 if QUICK else 34, 3.4 * w / 4096); Y, X = np.mgrid[0:h, 0:w].astype('f4'); yy, xx = np.mgrid[0:h // 2, 0:w // 2].astype('f4')
    dy, dx = [samp((p - q).astype('f4'), (Y + .5) / 2 - .5, (X + .5) / 2 - .5) * 2 for p, q in ((by, yy), (bx, xx))]; c = samp(field(h, w, 811, 1.9, 4, None, 1.6, 0.0), Y + dy, X + dx) + .25 * samp(field(h, w, 812, 1.2, 60, None), Y + dy * .5, X + dx * .5) + .55 * np.cos(la * 7.5); cl = ss(.45, 1.9, c) ** .8; col = over(col, lin('f1f1ee'), .93 * cl)
    rng = np.random.default_rng(820); pop = land_ * (1 - ice) * ss(-.3, 1.6, field(h, w, 821, 2.0, 6, None)) * np.exp(-((e - sea) / .55) ** 2); cdf = np.cumsum(pop.ravel(), dtype='f8'); cdf /= cdf[-1]; L = np.zeros(h * w, 'f4'); k = np.searchsorted(cdf, rng.random(size(4096) * 14)); np.add.at(L, k, rng.pareto(1.3, len(k)).clip(0, 25).astype('f4')); L = L.reshape(h, w); s = w / 4096
    web = np.exp(-np.abs(field(h, w, 822, 1.7, 16, None)) * 22) * pop; L = nd.gaussian_filter(L, .8 * s) * 4 + nd.gaussian_filter(L, 4 * s) * 34 + web * .9; L = np.clip(L / 6, 0, 1) * (1 - .8 * cl)
    save(f'{out}/earth.png', np.dstack([enc(col), np.sqrt(L)])[::-1])

# ---------------------------------------------------------------- land for the inside of wheels and ring worlds: a long strip, alpha = water
def land(out):
    w = size(8192); h = w // 8; y, x = np.mgrid[0:h, 0:w].astype('f4'); e = field(h, w, 901, 2.3, 10, None) + .10 * field(h, w, 902, 1.4, 80, None); riv = np.exp(-np.abs(field(h, w, 903, 2.8, 8, 200)) * 34); sea = contour(e, .34); wat = np.maximum(1 - ss(sea - .02, sea + .02, e), ss(.35, .6, riv))
    wet = .52 + .17 * field(h, w, 904, 2.2, 14, None) + .03 * field(h, w, 905, 1.2, 100, None); col = ramp(np.clip(wet, 0, 1), [(0, 'c4a878'), (.3, 'a89562'), (.48, '7f8a4c'), (.62, '566b38'), (.8, '3d5430'), (1, '30452a')])
    cell = size(64); gx, gy = x / cell + .25 * field(h, w, 906, 3, 4, 40), y / (cell * .62) + .25 * field(h, w, 907, 3, 4, 40); ix, iy = np.floor(gx).astype(int) % 4096, np.floor(gy).astype(int) % 4096; rnd = np.random.default_rng(908).random((4096, 4096)).astype('f4')[iy, ix]; farm = ss(.0, .5, field(h, w, 909, 2.6, 6, 60)) * ss(.34, .42, wet) * ss(.80, .70, wet)
    col = over(col, ramp(rnd, [(0, '8f8a4e'), (.3, 'b7a260'), (.5, '6f7d42'), (.75, '9d9a5c'), (1, '54683a')]), .75 * farm); fr = np.minimum(np.abs(gx - np.round(gx)), np.abs(gy - np.round(gy)) * .62); col *= (1 - .35 * farm * (fr < .03))[..., None]
    town = ss(1.1, 1.7, field(h, w, 910, 2.2, 14, None)) * (1 - wat); bl = field(h, w, 911, .4, 500, None); col = over(col, lin('b8ad9c') * (1 + .28 * np.clip(bl, -2, 2))[..., None], .8 * town)
    col = over(col, lin('d3c39b'), .6 * np.exp(-((e - sea - .05) / .05) ** 2)); col = over(col, ramp(np.clip((sea - e) / .9, 0, 1), [(0, '4f8f8c'), (.2, '2d6a75'), (1, '18435a')]), wat)
    c = field(h, w, 912, 2.0, 12, None, 1.5, 0.0) + .25 * field(h, w, 913, 1.2, 90, None); cl = ss(.95, 2.2, c); col = over(col, lin('f3f2ee'), .9 * cl); save(f'{out}/land.png', np.dstack([enc(col), wat * (1 - cl)])[::-1])

# ---------------------------------------------------------------- rings: one row per ring system, inner edge on the left; alpha = how solid
def rings(out):
    w = size(8192); rows = 8; img = np.zeros((rows, w, 4), 'f4'); t = (np.arange(w) + .5) / w
    for k in range(rows):
        r = np.random.default_rng(1000 + k)
        def line(lo, hi, beta): f = np.fft.rfft(r.standard_normal(w)); kk = np.arange(len(f)); f = f * np.where(kk < 1, 0, (kk + lo) ** -beta) * np.exp(-(kk / hi) ** 2); g = np.fft.irfft(f, w); return g / g.std()
        big, mid, fine = line(3, 60, 1.2), line(20, 700, .75), line(160, 900 if QUICK else 4000, .35)
        if k == 0:      # the hero ring: faint inner ring, bright ring, wide gap, outer ring with two thin gaps, a thread outside
            a = np.interp(t, [0, .02, .13, .16, .20, .48, .50, .505, .555, .56, .60, .83, .835, .850, .855, .925, .93, 1], [0, .10, .30, .55, .86, .97, .95, .05, .06, .74, .82, .72, .02, .02, .70, .60, 0, 0])
            for at, hw in ((.335, .0022), (.415, .0016), (.452, .003), (.665, .0015), (.72, .0035), (.895, .003)): a = np.where(np.abs(t - at) < hw, .05, a)
            a = np.maximum(a, np.where(np.abs(t - .968) < .0035, .62, 0)); pal = [(0, '8b7d69'), (.18, 'a8977c'), (.35, 'd3c09c'), (.5, 'e6d9bd'), (.6, 'cdbfa5'), (.8, 'b9ab93'), (1, 'a69a86')]
        else:
            a = .55 + .35 * np.interp(t, np.linspace(0, 1, 14), r.random(14))
            for q in np.sort(r.uniform(.08, .95, r.integers(2, 5))): a = np.where(np.abs(t - q) < r.uniform(.004, .03), .04, a)
            a = a * ss(0, .10, t) * ss(1, .965, t); pal = [[(0, 'a58f72'), (.5, 'dcc9a4'), (1, 'b49d7d')], [(0, '7f7a73'), (.5, 'c9c3b6'), (1, '98938a')], [(0, '8d6f55'), (.5, 'c7a27c'), (1, '9a7c62')]][k % 3]
        a = np.clip(a * (1 + .10 * big + .16 * mid + .13 * fine), 0, 1) * np.where(a > .08, 1, .6); col = ramp(t + .03 * mid, pal) * np.exp(.10 * big + .15 * mid + .13 * fine)[:, None]; img[k] = np.c_[enc(col), a]
    save(f'{out}/rings.png', np.repeat(img, 4, 0)[::-1])

# ---------------------------------------------------------------- dust clouds (cards) and far galaxies
def clouds(out):
    n = size(1024)
    for k in range(4):
        sd = 1200 + 20 * k; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j].astype('f4'); vx, vy = curl(n, n, sd, [(3.4, 2, 12, 1.0), (2.8, 8, 60, .9)]); by, bx = trace(vx, vy, 26, 2.6 * n / 1024); f = samp(field(n, n, sd + 5, 2.9, 1.5, None), by, bx); g = samp(field(n, n, sd + 6, 2.3, 6, None), by, bx); rid = np.exp(-np.abs(samp(field(n, n, sd + 7, 2.8, 4, 90), by, bx)) * 2.4)
        rr = np.hypot(x * (1 + .3 * (k % 2)), y * (1.25 - .2 * (k % 2))) + .13 * field(n, n, sd + 8, 2.6, 1.5, 9); den = np.clip((.50 + .34 * f + .10 * g + .42 * (rid - .4)) * ss(.95, .25, rr), 0, 1.6) / 1.6
        gy, gx = np.gradient(nd.gaussian_filter(den, 7 * n / 1024)); lit = np.clip(.60 + (gx * .85 + gy * .5) * n / 15, 0, 1) * (1 - .55 * nd.gaussian_filter(den, 12 * n / 1024)); col = ramp(np.clip(lit + .06 * g, 0, 1), [(0, '1d1512'), (.3, '3b2a22'), (.55, '6d4d3c'), (.8, 'a67f68'), (1, 'd6b79c')]) * ramp(np.clip(.5 + .3 * f, 0, 1), [(0, 'ffffff'), (.6, 'f3e6e2'), (1, 'f0cfc6')])
        save(f'{out}/cloud{k}.png', np.dstack([enc(col), np.clip(den * 2.1, 0, 1)])[::-1])
def far(out):
    """Sixteen little galaxies on one sheet, 4 x 4: spirals at all tilts and smooth ellipticals."""
    n = 128 if QUICK else size(256); S = np.zeros((4 * n, 4 * n, 3), 'f4'); y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j].astype('f4'); rng = np.random.default_rng(1400)
    for k in range(16):
        a = rng.uniform(0, TAU); X, Y = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a); tilt = rng.uniform(.18, .95); r = np.hypot(X, Y / tilt) * 1.25 + 1e-3; warm = lin(['ffdcb0', 'ffe6c8', 'ffc994', 'ffefdc'][k % 4])
        if k % 4 == 3: L = np.exp(-4.2 * r ** .5)[..., None] * 9 * warm
        else:
            th = np.arctan2(Y / tilt, X); m = 2 + (k % 3 == 1); ar = .5 + .5 * np.cos(m * (th - (2.0 + .5 * (k % 3)) * np.log(r + .03) * (1 if k % 2 else -1))); g = field(n, n, 1410 + k, 2.0, 4, None)
            L = np.exp(-r * 11)[..., None] * 5 * warm + (np.exp(-r * 3.4) * (.22 + 1.15 * ar ** 1.6 * np.exp(.5 * g)))[..., None] * lin('c6d6f5') + (np.exp(-r * 3.2) * .35)[..., None] * warm; L = L * (1 - .55 * np.exp(-((ar - .25) / .16) ** 2) * ss(.7, .2, r) * (.5 + .5 * np.tanh(g)))[..., None]
        S[(k // 4) * n:(k // 4 + 1) * n, (k % 4) * n:(k % 4 + 1) * n] = L * ss(1.0, .55, np.hypot(x, y))[..., None]
    save(f'{out}/far.png', enc(S / 3)[::-1])

JOBS = {**{k: giant(k) for k in GIANTS}, 'moon': moon, 'earth': earth, 'land': land, 'rings': rings, 'clouds': clouds, 'far': far}
