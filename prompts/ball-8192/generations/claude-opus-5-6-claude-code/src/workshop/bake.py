"""Makes the workshop's own maps with numpy: floor story map, fine concrete grain, brick cutting list. Run once with /root/tools/py/bin/python bake.py"""
import numpy as np, cv2, json, os, math
H = os.path.dirname(os.path.abspath(__file__)); T = H + '/tex/'
rng = np.random.default_rng(8192)

def octaves(n, first, octs, gain=.5, seed=0, tile=True):
    r = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); a = 1.; tot = 0
    for o in range(octs):
        k = min(n, first * 2 ** o); g = r.standard_normal((k, k)).astype(np.float32)
        g = np.pad(g, 3, mode='wrap'); s = n / k
        M = np.float32([[1 / s, 0, 3 + .5 / s - .5], [0, 1 / s, 3 + .5 / s - .5]])
        out += a * cv2.warpAffine(g, M, (n, n), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP); tot += a * a; a *= gain
    return out / math.sqrt(tot)
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def bricks():
    """finds every whole brick of the photo: rows by the mean height, head joints inside every row"""
    d = cv2.imread(T + 'brick_wall_02_disp.jpg', 0).astype(np.float32); n = d.shape[0]
    lum = cv2.imread(T + 'brick_wall_02_diff.jpg', 0).astype(np.float32); lum = cv2.resize(lum, (n, n))
    p = d.mean(1) - .5 * lum.mean(1); p = cv2.GaussianBlur(np.concatenate([p, p, p])[None], (1, 1), 0)[0]
    p = np.convolve(p, np.ones(15) / 15, 'same'); per = n / 20
    f = [p[n:2 * n][(np.arange(20) * per + o).astype(int) % n].sum() for o in range(int(per))]; o0 = int(np.argmin(f))
    rows = []
    for r in range(21):
        c = n + o0 + r * per; a = int(c - per * .25); s = p[a:int(c + per * .25)]; rows.append(a + int(np.argmin(s)) - n)
    rows[20] = rows[0] + n; out = []
    for r in range(20):
        y0, y1 = rows[r], rows[r + 1]; ys = np.arange(int(y0 + (y1 - y0) * .3), int(y1 - (y1 - y0) * .3)) % n
        q = d[ys].mean(0) - .7 * lum[ys].mean(0); q = np.convolve(np.concatenate([q, q, q]), np.ones(9) / 9, 'same')
        w = n / 7; f = [q[n:2 * n][(np.arange(7) * w + o).astype(int) % n].sum() for o in range(int(w))]; o1 = int(np.argmin(f)); J = []
        for k in range(8):
            c = n + o1 + k * w; a = int(c - w * .16); J.append(a + int(np.argmin(q[a:int(c + w * .16)])) - n)
        J[7] = J[0] + n; out.append(dict(v0=y0 / n, v1=y1 / n, u=[j / n for j in J]))
    json.dump(out, open(T + 'bricks.json', 'w'))
    im = cv2.imread(T + 'brick_wall_02_diff.jpg'); im = cv2.resize(im, (n, n))
    for r in out:
        for j in r['u']: cv2.line(im, (int(j * n) % n, int(r['v0'] * n) % n), (int(j * n) % n, min(n, int(r['v1'] * n))), (0, 255, 0), 5)
        cv2.line(im, (0, int(r['v0'] * n) % n), (n, int(r['v0'] * n) % n), (255, 0, 0), 5)
    cv2.imwrite(H + '/th/bricks.jpg', cv2.resize(im, (900, 900)))

X0, X1, Y0, Y1 = -4.2, 5.0, -4.6, 4.2; N = 4096
def px(x, y): return ((x - X0) / (X1 - X0) * N, (1 - (y - Y0) / (Y1 - Y0)) * N)
def crack(img, x, y, a, L, w, seed, depth=0):
    r = np.random.default_rng(seed); step = .012; home = a
    for i in range(int(L / step)):
        a += r.normal(0, .33) + .12 * (home - a); nx, ny = x + step * math.cos(a), y + step * math.sin(a)
        ww = w * (1 - .75 * i * step / L) * (.6 + .8 * r.random()); p, q = px(x, y), px(nx, ny); s = 16
        cv2.line(img, (int(p[0] * s), int(p[1] * s)), (int(q[0] * s), int(q[1] * s)), int(255 * min(1, ww)), 2 if ww > .85 else 1, cv2.LINE_AA, 4)
        if depth < 2 and r.random() < .010: crack(img, nx, ny, a + r.choice([-1, 1]) * r.uniform(.5, 1.1), L * r.uniform(.12, .35), w * .7, int(r.integers(1e9)), depth + 1)
        x, y = nx, ny
def floor():
    """R = dirt (0 clean .. 1 dark), G = polish (0 dusty rough .. 1 worn smooth), B = cracks and joints"""
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); wx = X0 + xx / N * (X1 - X0); wy = Y1 - yy / N * (Y1 - Y0); r = np.hypot(wx, wy)
    a, b, c = octaves(N, 5, 9, .62, 1), octaves(N, 3, 8, .55, 2), octaves(N, 9, 8, .7, 3)
    edge = np.minimum(np.minimum(wx - X0, X1 - wx), np.minimum(wy - Y0, Y1 - wy))
    dirt = .30 + .13 * a + .45 * np.exp(-edge / .22) * (1 + .4 * c) + .22 * sm(c, 1.0, 2.2)
    for k in range(70):     # drips, oil, old spills
        x, y = rng.uniform(X0, X1), rng.uniform(Y0, Y1); R = rng.choice([.02, .05, .11, .24], p=[.55, .25, .14, .06]) * rng.uniform(.6, 1.4)
        cx, cy = px(x, y); k = int(R * 2.6 / (X1 - X0) * N) + 4; W = np.s_[max(0, int(cy) - k):int(cy) + k, max(0, int(cx) - k):int(cx) + k]    # only the part around the stain: fast
        d = np.hypot(wx[W] - x, (wy[W] - y) * rng.uniform(.8, 1.25)) + R * .28 * c[W]; s = rng.uniform(.10, .34)
        dirt[W] += s * (1 - sm(d, R * .8, R * 1.05)) * (.55 + .45 * sm(d, R * .3, R))
    for x, y, R in ((1.35, -3.3, .15), (-2.2, 1.1, .16), (2.9, .7, .13)):    # rings of old tins and buckets
        d = np.abs(np.hypot(wx - x, wy - y) - R); dirt += .35 * np.exp(-(d / .008) ** 2) * sm(a, -1, .6)
    path = np.exp(-((r - 1.5) / .75) ** 2) + .8 * np.exp(-((wx - 2.2 - .2 * wy) / .6) ** 2) * (1 - sm(wy, -2.2, .2))
    pol = .30 + .34 * path + .13 * b - .35 * np.exp(-edge / .35)
    cr = np.zeros((N, N), np.uint8)
    for args in ((-4.2, -.6, .1, 3.6, 1.1, 5), (5., 1.7, 3.3, 4.2, 1., 8), (.3, -4.6, 1.35, 3.2, 1., 13), (-1.2, 4.2, -1.2, 2.6, .9, 21), (2.7, -1.9, 2.2, 1.6, .7, 34), (1.75, -1.55, 2.75, 1.5, .55, 55)): crack(cr, *args)
    cr = cr.astype(np.float32) / 255
    for v, ax in ((-1.35, 0), (2.05, 0), (-1.75, 1), (1.6, 1)):    # saw cut joints between the slabs
        d = np.abs((wx if ax == 0 else wy) - v); m = np.exp(-(d / .0028) ** 2) * (.75 + .25 * sm(b, -1.5, 0)); cr = np.maximum(cr, m); dirt += .16 * np.exp(-d / .02) * (1 + .5 * c)
    dirt += .12 * cv2.GaussianBlur(cr, (0, 0), 5) * 3
    im = np.dstack([np.clip(cr, 0, 1), np.clip(pol, 0, 1), np.clip(dirt, 0, 1)]); cv2.imwrite(T + 'floor_story.png', (im * 255).astype(np.uint8))
    cv2.imwrite(H + '/th/story.jpg', cv2.resize((im * 255).astype(np.uint8), (900, 900), interpolation=cv2.INTER_AREA))

def grain(n=2048, size=.32):
    """0.16 mm per pixel: sand grains, pores, trowel lines. Saves a normal map and a grey colour variation."""
    r = np.random.default_rng(5); mm = n / (size * 1000)
    def spots(num, r0, r1, h0, h1, soft):
        z = np.zeros((n, n), np.float32)
        for _ in range(num):
            x, y = r.integers(0, n, 2); R = r.uniform(r0, r1) * mm; h = r.uniform(h0, h1); k = int(R * 1.6) + 2; g = np.arange(-k, k + 1)
            gx, gy = np.meshgrid(g, g); t = r.uniform(0, 3.14); e = r.uniform(.6, 1)
            d = np.hypot(gx * math.cos(t) + gy * math.sin(t), (gy * math.cos(t) - gx * math.sin(t)) / e) / R; d = d * (1 + .13 * np.sin(3 * np.arctan2(gy, gx) + t * 5))
            v = h * (1 - sm(d, 1 - soft, 1.)); iy, ix = np.ix_((y + g) % n, (x + g) % n); z[iy, ix] = np.maximum(z[iy, ix], v)
        return z
    sand = spots(26000, .18, .55, .02, .09, .8); pore = spots(900, .25, 1.0, .10, .45, .45) + spots(5000, .12, .3, .05, .2, .6)
    base = octaves(n, 8, 9, .72, 9); h = sand - pore + .035 * base + .02 * octaves(n, 256, 4, .8, 10)     # millimetres
    k = np.pad(h, 1, mode='wrap'); gx = (k[1:-1, 2:] - k[1:-1, :-2]) * mm / 2; gy = (k[2:, 1:-1] - k[:-2, 1:-1]) * mm / 2
    nn = np.dstack([-gx, gy, np.ones_like(gx)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    col = np.clip(.5 + .10 * base + .06 * octaves(n, 512, 2, .8, 12) + .9 * (sand - sand.mean()) * np.sign(octaves(n, 512, 1, 1, 15)) - .55 * np.clip(pore, 0, .4), 0, 1)
    im = (nn * .5 + .5); cv2.imwrite(T + 'grain_nor.png', (im[..., ::-1] * 255 + .5).astype(np.uint8)); cv2.imwrite(T + 'grain_col.png', (col * 255).astype(np.uint8))
    cv2.imwrite(H + '/th/grain.jpg', np.hstack([(im[:700, :700, ::-1] * 255).astype(np.uint8), cv2.cvtColor((col[:700, :700] * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)]))
def hero(n=4096, size=1.7):
    """0.4 mm per pixel around the last ball (.9, -1.): R = grime, G = depth of pits, scratches and hair cracks, B = pale chips and old paint drops. Fades out at the edge."""
    r = np.random.default_rng(77); mm = n / size / 1000; dep = np.zeros((n, n), np.uint8); pale = np.zeros((n, n), np.uint8); S = 16
    def walk(img, x, y, a, L, w, val, wob, home=.1, br=0.):
        h = a; st = 1.5
        for i in range(int(L / st)):
            a += r.normal(0, wob) + home * (h - a); x2, y2 = x + st * mm * math.cos(a), y + st * mm * math.sin(a); ww = w * (1 - .8 * i * st / L) * r.uniform(.6, 1.3) * mm
            cv2.line(img, (int(x * S), int(y * S)), (int(x2 * S), int(y2 * S)), int(val * min(1, .35 + ww)), max(1, int(round(ww))), cv2.LINE_AA, 4)
            if br and r.random() < br: walk(img, x2, y2, a + r.choice([-1, 1]) * r.uniform(.5, 1.2), L * r.uniform(.08, .3), w * .7, val, wob, home, 0)
            x, y = x2, y2
    walk(dep, .06 * n, .62 * n, -.12, 1450, 1.3, 255, .30, .1, .010); walk(dep, .58 * n, .52 * n, 1.25, 620, .8, 235, .34, .1, .012); walk(dep, .80 * n, .1 * n, 1.9, 420, .6, 210, .34, .1, .01)
    for _ in range(170): x, y = r.integers(0, n, 2); walk(dep, x, y, r.uniform(0, 6.28), r.uniform(8, 130), .25, r.uniform(20, 75), .02, 0)     # scratches
    def blobs(img, num, r0, r1, v0, v1):
        for _ in range(num):
            x, y = r.uniform(0, n, 2); R = r0 * (r1 / r0) ** (r.random() ** 2.2) * mm; k = r.integers(7, 13); t = np.sort(r.uniform(0, 6.283, k)); q = R * r.uniform(.6, 1.15, k)
            cv2.fillPoly(img, [np.c_[(x + q * np.cos(t)) * S, (y + q * np.sin(t)) * S].astype(np.int32)], int(r.uniform(v0, v1)), cv2.LINE_AA, 4)
    blobs(dep, 2600, .35, 4.5, 70, 220); blobs(pale, 1500, .3, 2.2, 60, 200); blobs(pale, 14, 2., 6., 150, 230)
    a, b = octaves(n, 6, 9, .62, 31), octaves(n, 24, 8, .72, 32); d = cv2.GaussianBlur(dep.astype(np.float32) / 255, (0, 0), .8); grime = np.clip(.5 + .16 * a + .10 * b + 1.1 * cv2.GaussianBlur(d, (0, 0), 7), 0, 1)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1; f = 1 - sm(np.maximum(abs(xx), abs(yy)) + .05 * a, .72, .97)
    im = np.dstack([pale / 255. * f * np.clip(.75 + .3 * b, 0, 1), d * f * np.clip(.85 + .2 * b, 0, 1), .5 + (grime - .5) * f]); cv2.imwrite(T + 'floor_hero.png', (np.clip(im, 0, 1) * 255).astype(np.uint8)); cv2.imwrite(H + '/th/hero.jpg', cv2.resize((np.clip(im, 0, 1) * 255).astype(np.uint8), (900, 900), interpolation=cv2.INTER_AREA))
if __name__ == '__main__':
    import sys
    for f in sys.argv[1:] or ('bricks', 'floor', 'grain', 'hero'): globals()[f]()
