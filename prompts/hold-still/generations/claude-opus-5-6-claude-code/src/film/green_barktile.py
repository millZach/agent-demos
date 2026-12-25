"""relief of giant sequoia bark as one tile that repeats without a seam, 8 m wide and 24 m high -> tex/green_giantbark_h.png (16 bit height) and tex/green_giantbark_c.png (B, G, R = tint of the ridge, fibre, height without fibre).
Long ridges of 15 to 45 cm that run, split and join; between them furrows; on them finer cracks and string-like fibre. Invented, no photograph."""
import numpy as np, sys, os, time
W, H, NX, NY = 8., 24., 2048, 4096
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def lattice(g, nu, nv, X, Y):
    """periodic smooth noise 0..1 with nu x nv cells on the tile"""
    q = g.random((nv, nu)).astype(np.float32); u, v = X / W * nu, Y / H * nv; a, b = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32); fu, fv = u - a, v - b; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv); a0, a1, b0, b1 = a % nu, (a + 1) % nu, b % nv, (b + 1) % nv
    return (q[b0, a0] * (1 - fu) + q[b0, a1] * fu) * (1 - fv) + (q[b1, a0] * (1 - fu) + q[b1, a1] * fu) * fv


def ridges(g, nu, nv, X, Y, jit=.46, gone=.22, reach=2):
    """distance (m) to the border of long cells, a random number for every cell, and one for every pair of neighbours"""
    import cv2; from concurrent.futures import ThreadPoolExecutor
    px, py, rn = (np.where(g.random((nv, nu)) < gone, 50., 0) + np.arange(nu)[None] + .5 + g.uniform(-jit, jit, (nv, nu))).astype(np.float32), (np.arange(nv)[:, None] + g.random(nu)[None] + g.uniform(-.3, .3, (nv, nu))).astype(np.float32), g.random((nv, nu)).astype(np.float32)

    X, Y = X[::2, ::2], Y[::2, ::2]

    def part(q):
        u, v = X[q] / W * nu, Y[q] / H * nv; a, b = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32); f1 = np.full(u.shape, 9., np.float32); f2 = f1.copy(); id_ = np.zeros(u.shape, np.float32); id2 = id_.copy()
        for j in range(-reach, reach + 1):
            for i in range(-reach, reach + 1):
                aa, bb = a + i, b + j; A, B = aa % nu, bb % nv; dx, dy = px[B, A] + (aa - A).astype(np.float32) - u, py[B, A] + (bb - B).astype(np.float32) - v; d = np.sqrt(dx * dx + dy * dy); c = rn[B, A]; n = d < f1; id2 = np.where(n, id_, np.where(d < f2, c, id2)); f2 = np.where(n, f1, np.minimum(f2, d)); id_ = np.where(n, c, id_); f1 = np.where(n, d, f1)
        return f1, f2, id_, id2
    with ThreadPoolExecutor(10) as ex: R = list(ex.map(part, [slice(k, k + 64) for k in range(0, NY // 2, 64)]))
    f1, f2, id_, id2 = [np.concatenate([r[k] for r in R]) for k in range(4)]; q = (f2 - f1) * .5; gx = (np.roll(q, -1, 1) - np.roll(q, 1, 1)) * NX / W / 4; gy = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) * NY / H / 4; gr = cv2.blur(np.hypot(gx, gy).astype(np.float32), (9, 9), borderType=cv2.BORDER_REFLECT); big = lambda a, how: cv2.resize(a.astype(np.float32), (NX, NY), interpolation=how); return big(q / np.maximum(gr, .35 * nu / W), cv2.INTER_LINEAR), big(id_, cv2.INTER_NEAREST), big((id_ * 7.13 + id2 * 7.13) % 1, cv2.INTER_NEAREST)


def make(seed=7):
    g = np.random.default_rng(seed); X, Y = np.meshgrid((np.arange(NX, dtype=np.float32) + .5) * W / NX, (np.arange(NY, dtype=np.float32) + .5) * H / NY); L = lambda nu, nv: lattice(g, nu, nv, X, Y) - .5
    push = .40 * L(6, 5) + .20 * L(13, 11) + .040 * L(36, 40) + .016 * L(90, 160); t = time.time(); d1, r1, p1 = ridges(g, 31, 4, X + push, Y + 1.6 * L(9, 5)); print('one', round(time.time() - t, 1), flush=True); d2, r2, _ = ridges(g, 74, 17, X + .8 * push + .03 * L(60, 80), Y + .8 * L(20, 12), .42, 0., 1); print('two', round(time.time() - t, 1), flush=True); wide = .020 + .040 * lattice(g, 17, 7, X, Y) ** 1.6; fur = 1 - (.35 + .65 * smooth(.10, .55, p1)) * (1 - smooth(0, 1, d1 / wide) ** .8); dome = smooth(0, .15, d1); crack = smooth(0, .016, d2); where = smooth(.35, .7, lattice(g, 12, 11, X, Y))
    fib = .5 * lattice(g, 620, 60, X + .35 * push, Y) + .3 * lattice(g, 300, 34, X + .5 * push, Y) + .2 * lattice(g, 1000, 190, X, Y); flake = lattice(g, 60, 40, X + .5 * push, Y); step = smooth(.52, .56, flake)
    base = .60 * fur + .20 * dome + (.10 * (r1 - .5) + .06 * step) * fur; h = base - .15 * (1 - crack) * (.35 + .65 * where) * fur + .13 * (fib - .5) * (.4 + .6 * fur); h = np.clip((h + .04) / .98, 0, 1); tint = np.clip(.62 * r1 + .25 * r2 + .30 * (lattice(g, 16, 22, X, Y) - .5) + .10, 0, 1); return h, tint, np.clip(fib * 1.5 - .25, 0, 1), np.clip(base - .10 * (1 - crack) * where, 0, 1)


if __name__ == '__main__':
    import cv2
    t = time.time(); h, tint, fib, base = make(); T = sys.argv[1] if len(sys.argv) > 1 else '../tex'; cv2.imwrite(T + '/green_giantbark_h.png', (h[::-1] * 65535).astype(np.uint16)); np.save(T + '/green_giantbark_h.npy', h.astype(np.float16)); cv2.imwrite(T + '/green_giantbark_c.png', (np.stack([tint, fib, base], -1)[::-1] * 255).astype(np.uint8)); print('tile', h.shape, 'mean', round(float(h.mean()), 2), round(time.time() - t, 1), 's')
    cv2.imwrite('out/tile.jpg', np.concatenate([(cv2.resize(q[:2048], (1024, 1024), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8) for q in (h, tint)], 1))
