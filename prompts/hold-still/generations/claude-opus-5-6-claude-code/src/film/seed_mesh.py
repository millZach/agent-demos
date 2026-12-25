"""a real giant sequoia seed as a mesh, in millimetres (about 5.4 long, 3.4 wide): two plump honey-coloured wings, a grey fibrous stripe between them, a notch with the round scar at the lower end, red-brown tannin stains.
make(seed, nv, nu) -> vertices (n,3), quads, colour (n,3 linear), gloss (n)"""
import numpy as np


def noise2(x, y, seed):
    r = np.random.default_rng(seed); G = r.random((256, 256)).astype(np.float32); xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi; fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10); a = lambda i, j: G[(yi + j) & 255, (xi + i) & 255]
    return (a(0, 0) * (1 - fx) + a(1, 0) * fx) * (1 - fy) + (a(0, 1) * (1 - fx) + a(1, 1) * fx) * fy


def fbm(x, y, seed, oct=4, gain=.5):
    s = 0; g = 1.; t = 0
    for o in range(oct): s = s + g * noise2(x * 2 ** o + 17.3 * o, y * 2 ** o + 5.1 * o, seed + o * 13); t += g; g *= gain
    return s / t


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def make(seed=1, nv=900, nu=640):
    r = np.random.default_rng(seed); L = r.uniform(5.2, 5.7); WL, WR = r.uniform(1.55, 1.8), r.uniform(1.45, 1.75); q1, q2 = r.uniform(-.12, .12, 2); vs = (1 - np.cos(np.linspace(0, np.pi, nv))) / 2 * .999 + .0005; us = np.sin(np.linspace(-np.pi / 2, np.pi / 2, nu)); V, U = np.meshgrid(vs, us, indexing="ij"); P = []; C = []; G = []
    for side in (1, -1):
        A = np.abs(U); sg = np.sign(U); base = (1 - np.abs(2 * V - 1) ** 2.35) ** .52; edge = 1 + .045 * (fbm(V * 5 + 3 * (U > 0), 0 * V, seed + 40) - .5) * 2 + .02 * (fbm(V * 22 + 9 * (U > 0), 0 * V, seed + 44) - .5) * 2
        w = np.where(U > 0, WR * (1 + q1 * (V - .5) * 2), WL * (1 + q2 * (V - .5) * 2)) * base * edge * (1 - .20 * ss(.55, 1., V)); x = U * w; y = L * (V - .5); y = y + (.62 + .1 * q1) * np.exp(-(U / .26) ** 2) * (1 - V) ** 9 * (V > 0) - .20 * ss(.3, 1, A) * (1 - V) ** 7
        band = .30 * (1 - .55 * ss(.35, 1., V)) * (.82 + .3 * ss(0., .25, V)); wob = .05 * (fbm(V * 4, 0 * V + 2 * (U > 0), seed + 61) - .5); b = band + wob; a = np.clip((A - b) / (1 - b), 0, 1)
        pillow = ss(0, .30, a) * (1 - ss(.55, 1.02, a) * .86) * (.86 + .28 * fbm(x * 1.2 + 3, y * .8 + side * 2, seed + 91, 3)); ends = np.clip(base, 0, 1) ** .7; wing = (.06 + .27 * pillow) * ends; mid = (.150 + .07 * (1 - (A / np.maximum(b, .05)) ** 2)) * ends; m = ss(-.03, .13, A - b); z = mid * (1 - m) + wing * m
        # swollen, a little wrinkled skin; long fibres in the stripe; tiny pits
        lump = fbm(x * 1.6 + 9, y * 1.1 + side * 7, seed + 3, 3) - .5; wr = fbm(x * 5.5 + lump * 2, y * 1.5 + side * 3, seed + 5, 4) - .5; fine = fbm(x * 26 + lump * 5, y * 9 + side, seed + 7, 3) - .5; pit = fbm(x * 60, y * 60 + side * 11, seed + 9, 2) - .5; fib = fbm(x * 42 + 1.5 * fbm(x * 3, y * 1.2, seed + 77), y * 1.6 + side * 5, seed + 11, 3) - .5
        rad = fbm(a * 3.2 + 2 * lump, y * 5.5 + side * 9 + 3 * (U > 0), seed + 15, 3) - .5; dent = ss(.60, .78, fbm(x * 2.6 + 50, y * 2.1 + side * 4, seed + 17, 3)); z = z + ends * (m * (.085 * lump + .075 * wr + .035 * rad + .022 * fine + .007 * pit - .055 * dent) + (1 - m) * (.055 * fib + .02 * wr)); z = np.maximum(z, .016)
        rim = ss(.90, 1., A); z = z * (1 - rim) + .03 * rim * ends + .0
        # hilum: round scar beside the notch
        hx, hy = .22 * (1 if seed % 2 else -1), -L / 2 + .95; d = np.hypot(x - hx, (y - hy) * 1.1) / .27; h = ss(1.15, .8, d); h = h * 0.; d = d + 9.
        zz = side * z; bend = -.16 * ((y / (L / 2)) ** 2) + .10 * np.sin(x * 1.3 + seed) * .5; tw = .16 * y / (L / 2); X = x * np.cos(tw) - zz * np.sin(tw); Z = x * np.sin(tw) + zz * np.cos(tw) + bend; P.append(np.stack([X, y, Z], -1).reshape(-1, 3))
        # colour, linear light
        gold = np.float32([.56, .285, .075]); pale = np.float32([.74, .47, .185]); amber = np.float32([.40, .150, .026]); grey = np.float32([.205, .172, .158]); viol = np.float32([.080, .062, .064]); stain = np.float32([.125, .0135, .0040]); bark = np.float32([.17, .055, .018])
        t1 = ss(.35, .75, fbm(x * 1.3, y * 1.0 + side * 3, seed + 21, 4))[..., None]; t2 = ss(.45, .7, fbm(x * 7, y * 2.2 + side * 3, seed + 23, 4))[..., None]; c = gold * (1 - .55 * t1) + pale * .55 * t1; c = c * (1 - .16 * t2) + amber * .16 * t2; c = c * (1 + .22 * (fbm(x * 30, y * 6, seed + 31, 3)[..., None] - .5)); near = np.exp(-np.clip(A - b, 0, 1) / .12)[..., None]; c = c * (1 - .6 * near) + np.float32([.27, .125, .040]) * .6 * near
        fs = ss(.30, .72, fib + .5)[..., None]; s = viol * (1 - fs) + grey * fs; s = s * (1 - .5 * ss(.6, 1., V)[..., None]) + bark * .5 * ss(.6, 1., V)[..., None]; c = s * (1 - m[..., None]) + c * m[..., None]
        k = fbm(x * 3.6 + 31, y * 2.4 + side * 13, seed + 51, 5, .6) + .13 * ss(.62, .98, A) + .16 * ss(.22, 0., V) + .06 * ss(.88, 1., V); st = ss(.700, .760, k)[..., None] * (.75 + .5 * fbm(x * 9, y * 9, seed + 53, 3)[..., None]); st = np.clip(st, 0, 1); c = c * (1 - st) + stain * st; c = c * (1 - .30 * dent[..., None] * m[..., None]) + amber * .30 * dent[..., None] * m[..., None]; sp = ss(.80, .88, noise2(x * 21 + 7, y * 19 + side * 5, seed + 95))[..., None] * m[..., None]; c = c * (1 - .5 * sp) + bark * .5 * sp; c = c * (1 - .45 * rim[..., None]) + bark * .45 * rim[..., None]; c = c * (1 - h[..., None] * .85) + np.float32([.30, .20, .155]) * h[..., None] * .85
        c = c * (1 - .5 * np.exp(-((d - 1.05) / .16) ** 2))[..., None]; C.append(np.clip(c, .002, .9).reshape(-1, 3)); G.append((.42 - .20 * st[..., 0] + .14 * (1 - m)).reshape(-1))
    n = nv * nu; i = (np.arange(nv - 1)[:, None] * nu + np.arange(nu - 1)[None]).reshape(-1); top = np.stack([i, i + 1, i + nu + 1, i + nu], -1); bot = np.stack([i, i + nu, i + nu + 1, i + 1], -1) + n; V3 = np.concatenate(P)
    # sew the two halves along the rim: the outer points of the lower half move onto those of the upper half (0.03 mm apart before)
    ring = np.zeros((nv, nu), bool); ring[0] = ring[-1] = True; ring[:, 0] = ring[:, -1] = True; e = np.flatnonzero(ring.reshape(-1)); mean = (V3[e] + V3[e + n]) / 2; V3[e] = mean; V3[e + n] = mean; F = np.concatenate([top, bot]); mp = np.arange(2 * n); mp[e + n] = e; F = mp[F]
    return V3.astype(np.float32), F.astype(np.int32), np.concatenate(C).astype(np.float32), np.concatenate(G).astype(np.float32)
