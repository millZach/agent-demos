"""relief of giant sequoia bark as one tile that repeats without a seam, 8 m wide and 24 m high -> tex/<name>_h.png (16 bit height), _h.npy and _c.png (R = height for the colour, G = shade of the single strip with fibre, B = tint of the ridge).
Ridges that split and join; on them fibrous strips 2 to 6 cm wide whose lower ends lift and fray, short cracks across, places where the outer layer has flaked off. Invented, no photograph."""
import numpy as np, sys, os, time, cv2
from concurrent.futures import ThreadPoolExecutor; cv2.setNumThreads(4)
from green_barktile import lattice, ridges, smooth, W, H, NX, NY


def strips(g, nu, nv, X, Y, jit=.42):
    """long cells at full raster: q = distance to the border (cell widths, m), random number of the cell, place along it (-1 .. 1, + = lower end), number of the neighbour"""
    px, py, rn = (np.arange(nu)[None] + .5 + g.uniform(-jit, jit, (nv, nu))).astype(np.float32), (np.arange(nv)[:, None] + g.random(nu)[None] + g.uniform(-.4, .4, (nv, nu))).astype(np.float32), g.random((nv, nu)).astype(np.float32); wd = W / nu

    def part(s):
        u, v = X[s] / W * nu, Y[s] / H * nv; a, b = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32); f1 = np.full(u.shape, 9., np.float32); f2 = f1.copy(); id_ = np.zeros(u.shape, np.float32); al = id_.copy()
        for j in range(-2, 2):
            for i in (-1, 0, 1):
                aa, bb = a + i, b + j; A, B = aa % nu, bb % nv; dx, dy = px[B, A] + (aa - A).astype(np.float32) - u, py[B, A] + (bb - B).astype(np.float32) - v; d = np.sqrt(dx * dx + dy * dy); n = d < f1; f2 = np.where(n, f1, np.minimum(f2, d)); id_ = np.where(n, rn[B, A], id_); al = np.where(n, dy, al); f1 = np.where(n, d, f1)
        return (f2 - f1) * .5 * wd, id_, al
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(part, [slice(k, k + 64) for k in range(0, X.shape[0], 64)]))
    return [np.concatenate([r[k] for r in R]) for k in range(3)]


def grid(k, n): return np.meshgrid((np.arange(NX, dtype=np.float32) + .5) * W / NX, (np.arange(k, k + n, dtype=np.float32) + .5) * H / NY)


def bend(g, X, Y): L = lambda nu, nv: lattice(g, nu, nv, X, Y) - .5; return .34 * L(6, 5) + .20 * L(13, 14) + .085 * L(34, 44) + .026 * L(80, 130) + .010 * L(200, 420), L(700, 40), L(9, 5)


def make(seed=11, B=512):
    """in bands of B rows, so that it needs less than 1 GB"""
    XX, YY = np.zeros((NY, NX), np.float32), np.zeros((NY, NX), np.float32)
    for k in range(0, NY, B): X, Y = grid(k, B); p, f, l = bend(np.random.default_rng(seed), X, Y); XX[k:k + B] = X + p; YY[k:k + B] = Y + 1.6 * l + .13 * f
    D = ridges(np.random.default_rng(seed + 1), 20, 5, XX, YY, .48, .20); del XX, YY; R = [band(seed, k, B, *[q[k:k + B] for q in D]) for k in range(0, NY, B)]; return [np.concatenate([r[j] for r in R]) for j in range(4)]


def band(seed, k, B, d1, r1, p1):
    X, Y = grid(k, B); push, fray, _ = bend(np.random.default_rng(seed), X, Y); g = np.random.default_rng(seed + 2); L = lambda nu, nv: lattice(g, nu, nv, X, Y) - .5; hash_ = lambda r, k: (r * k) % 1.; frayb = L(1000, 90)
    # furrows: some wide and deep, many shallow, all of them come and go along their length
    come = np.clip(.15 + 1.5 * lattice(g, 22, 16, X, Y), .12, 1); wide = .016 + .115 * lattice(g, 19, 10, X, Y) ** 1.8; deep = (.25 + .75 * smooth(.25, .75, p1)) * come; fur = 1 - deep * (1 - smooth(0, 1, d1 / wide) ** .75); dome = smooth(0, .13, d1)
    q1, s1, a1 = strips(g, 190, 26, X + .85 * push, Y + .24 * fray + .10 * frayb + .5 * L(24, 14)); q2, s2, a2 = strips(g, 430, 74, X + .9 * push, Y + .12 * fray + .10 * frayb)
    w1, w2 = .002 + .010 * hash_(s1, 13.7), .002 + .004 * hash_(s2, 5.3); c1, c2 = 1 - smooth(0, 1, q1 / w1), 1 - smooth(0, 1, q2 / w2); lift1 = hash_(s1, 31.1) * smooth(-.1, .75, a1); lift2 = hash_(s2, 17.9) * smooth(0, .7, a2)
    # short cracks across the strips; they stop at the border of a strip because every strip reads the noise at another height
    z = lattice(g, 30, 200, X, Y + 5. * np.floor(hash_(s2, 3.7) * 3) / 3 + 3. * s1 + .10 * L(160, 60)); z = np.abs(z - .5) + .10 * np.abs(L(420, 60)); some = smooth(.50, .72, lattice(g, 30, 60, X, Y)) * (hash_(s1, 7.7) > .35); cross = (1 - smooth(.012, .050, z)) * some * smooth(.25, .5, lattice(g, 210, 130, X, Y))
    fib = .45 * lattice(g, 620, 70, X + .6 * push, Y) + .35 * lattice(g, 330, 40, X + .7 * push, Y) + .20 * lattice(g, 1000, 260, X, Y)
    fl = lattice(g, 44, 30, X + .6 * push, Y + .35 * fray) + .35 * L(160, 90) + .30 * (s1 - .5); off = smooth(.60, .63, fl); worn = smooth(.40, .75, lattice(g, 14, 12, X, Y))
    tear = smooth(.35, .7, lattice(g, 40, 26, X + .5 * push, Y)); pl, sp, ap = strips(g, 96, 34, X + .8 * push, Y + .20 * fray + .8 * L(20, 30)); lp = hash_(sp, 23.3) * smooth(-.2, .8, ap); cp = (1 - smooth(0, 1, pl / (.004 + .016 * hash_(sp, 41.7)))) * (hash_(sp, 11.9) > .3)      # slabs of several strips that lift at the lower end
    top = .10 * (sp - .5) + .13 * lp - .10 * cp + .11 * (s1 - .5) + .10 * lift1 + .055 * (s2 - .5) + .05 * lift2 - .085 * off - .10 * c1 * (.4 + .6 * worn) - .055 * c2 * (.25 + .75 * tear) - .09 * cross
    h = .56 * fur + .17 * dome + .07 * (r1 - .5) + top * (.35 + .65 * fur) + .11 * (fib - .5) + .12; base = .60 * fur + .16 * dome + .05 - .12 * c1 * (.3 + .7 * worn) - .05 * c2 * (.2 + .8 * tear) - .22 * cross + .05 * lift1 - .17 * cp + .06 * lp
    tint = np.clip(.42 * r1 + .30 * s1 + .22 * off + .30 * L(16, 22) + .10, 0, 1); shade = np.clip(.5 + .62 * (hash_(s1, 3.3) - .5) + .34 * (hash_(s2, 9.1) - .5) + .75 * (fib - .5), 0, 1)
    return [q.astype(np.float32) for q in (np.clip(h, 0, 1), tint, shade, np.clip(base, 0, 1))]


def ramp(x, st): return np.stack([np.interp(x, [s[0] for s in st], [s[1][k] for s in st]) for k in range(3)], -1)


def look(h, tint, shade, base, path, w=4., z=6., s=1):
    """lit from the upper left, as a check without the card"""
    n = int(w / W * NX), int(z / H * NY); c = [q[:n[1], :n[0]].astype(np.float32)[::-1] for q in (h, tint, shade, base)]; hh = c[0] * .085; gx, gy = np.gradient(hh, W / NX, axis=1), np.gradient(hh, H / NY, axis=0); N = np.stack([-gx, gy, np.ones_like(hh)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); l = np.array([-.62, .52, .58]); li = np.clip(N @ l, 0, 1) * 2.6 + .55
    x = np.clip(.62 * c[1] + .16 + .0, 0, 1); col = ramp(x, [(.05, (.085, .032, .017)), (.38, (.178, .073, .039)), (.68, (.258, .112, .061)), (.95, (.310, .160, .100))]) * ramp(c[3], [(.02, (.030, .020, .017)), (.38, (.17, .13, .115)), (.62, (.70, .66, .64)), (.84, (1.12, 1.12, 1.12))]) * (.70 + .60 * c[2])[..., None] * li[..., None]
    p = (np.clip(col * 1.5, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]; p = cv2.resize(p, (int(w * 100 * s), int(z * 100 * s)), interpolation=cv2.INTER_AREA); cv2.imwrite(path, p, [1, 90])


if __name__ == '__main__':
    t = time.time(); T = '../tex/' + (sys.argv[1] if len(sys.argv) > 1 else 'green_giantbark2'); h, tint, shade, base = make(); cv2.imwrite(T + '_h.png', (h[::-1] * 65535).astype(np.uint16)); np.save(T + '_h.npy', h.astype(np.float16)); cv2.imwrite(T + '_c.png', (np.stack([tint, shade, base], -1)[::-1] * 255).astype(np.uint8)); import resource; print('tile', h.shape, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'MB', round(time.time() - t, 1), 's')
    lv = lambda b: float(ramp(b, [(.02, (.030, .020, .017)), (.38, (.17, .13, .115)), (.62, (.70, .66, .64)), (.84, (1.12, 1.12, 1.12))]).mean()); o = cv2.imread('../tex/green_giantbark_c.png')[::3, ::3].astype(np.float32) / 255; print('light of the colour: old', round(lv(o[..., 2]), 3), 'new', round(lv(base[::3, ::3]), 3), 'tint old', round(float(o[..., 0].mean()), 3), 'new', round(float(tint.mean()), 3), 'shade', round(float(shade.mean()), 3), 'h', round(float(h.mean()), 2), h.min(), h.max())
    look(h, tint, shade, base, 'out/bk_tile.jpg', 8, 10); look(h, tint, shade, base, 'out/bk_tile1.jpg', 3, 3, 3)
