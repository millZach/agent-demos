"""the burning forest at night all around the seed, as a light picture (equirectangular, linear). Column u: compass = (u - .25) * 360, row 0 = straight up.
py/bin/python src/seed_env.py out.npy [time]"""
import sys, numpy as np, cv2
W, H = 4096, 2048; T = float(sys.argv[2]) if len(sys.argv) > 2 else 0.; rng = np.random.default_rng(11)
el = 90 - (np.arange(H) + .5) / H * 180; az = ((np.arange(W) + .5) / W - .25) * 360 % 360; EL = np.repeat(el[:, None], W, 1).astype(np.float32); col = lambda a: int(((a / 360 + .25) % 1) * W)


def fbm(h, w, cy, cx, seed, oct=5, gain=.55):
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); s = 0; g = 1.
    for o in range(oct):
        n = r.random((max(2, int(cy * 2 ** o)) + 3, max(2, int(cx * 2 ** o)) + 3)).astype(np.float32); a += g * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); s += g; g *= gain
    return a / s


img = np.zeros((H, W, 3), np.float32)
# smoky air lit from below, dark above, a cooler hole in the roof overhead
n = fbm(H, W, 5, 10, 1); glow = np.exp(-np.clip(EL, 0, 90) / 17.) * (EL > -2); img += (glow * (.15 + 1.3 * np.clip(n * 2 - .6, 0, 1.4)))[..., None] * np.float32([.42, .115, .022]) * .10
img += np.exp(-np.clip(EL, 0, 90) / 60.)[..., None] * np.float32([.010, .0062, .0052]) * (EL > -2)[..., None]
img += (np.clip((EL - 52) / 25, 0, 1) * np.clip(n * 2 - .5, 0, 1))[..., None] * np.float32([.0045, .0062, .0105])
# ground: ash and coals
g = fbm(H, W, 90, 160, 2, 4); c = fbm(H, W, 520, 900, 3, 2); c2 = fbm(H, W, 30, 50, 8, 3); gr = (EL < 0); img[gr] = (np.float32([.026, .0095, .0040]) * (.2 + 1.2 * g[..., None]) * np.exp(EL / 30.)[..., None] + (np.clip(c - .74, 0, 1) * np.clip(c2 * 3 - 1.2, 0, 1))[..., None] ** 1.1 * np.float32([60., 11., 1.1]) * np.exp(EL / 11.)[..., None])[gr]


ss2 = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def flame(a0, w, h, power, seed, base=-1.5):
    """one group of flames: compass, width and height in degrees"""
    pw, ph = int(w / 360 * W), int(h / 180 * H); x = np.linspace(-1, 1, pw, dtype=np.float32); y = np.linspace(1, 0, ph, dtype=np.float32)[:, None]
    env = np.clip(1 - np.abs(x) ** 2.2, 0, 1) ** .8 * (.45 + .75 * cv2.resize(np.random.default_rng(seed).random((1, max(3, int(w / 1.6)))).astype(np.float32), (pw, 1), interpolation=cv2.INTER_CUBIC)[0]); k = fbm(ph, pw, max(2, h / 2.4), max(3, w / .9), seed + 1, 4); q = fbm(ph, pw, max(2, h / 1.1), max(3, w / .45), seed + 2, 3)
    f = np.clip((env * (1.05 - .1 * y) - y) * 2.4 + (k - .5) * 2.6 * (.35 + y) + (q - .5) * .8, 0, 1); f *= ss2(y - .16 * (q - .25), 0., .16); hot = np.clip(f * 1.25 - .55 * y, 0, 1)[..., None]
    c = (np.float32([1., .19, .022]) * (1 - hot) + np.float32([1., .46, .095]) * hot) * (f ** 1.9 * (.22 + .95 * hot[..., 0] ** 1.5))[..., None] * power * .22
    r1 = int((90 - base) / 180 * H); r0 = r1 - ph; c0 = col(a0) - pw // 2; ii = (np.arange(pw) + c0) % W; img[r0:r1, ii] = np.maximum(img[r0:r1, ii], c)
    # the light it throws into the smoke around
    d = np.minimum(np.abs(az - a0 % 360), 360 - np.abs(az - a0 % 360)); img[:] += (np.exp(-(d / (w * 1.1 + 5)) ** 2)[None, :] * np.exp(-((EL - h * .4) / (h * 1.1 + 5)) ** 2) * .0085 * power * (.2 + 1.2 * n))[..., None] * np.float32([1., .30, .055])


def trunk(a0, w, light, seed, glowing=0., top=80.):
    """a dark trunk in front of the fire; light = side the fire lights (-1 left, 1 right), strength"""
    pw = max(4, int(w / 360 * W)); x = np.linspace(-1, 1, pw, dtype=np.float32); r = np.random.default_rng(seed); lean = r.uniform(-.03, .03); rows = np.arange(int((90 - top) / 180 * H), int((90 + 3.5) / 180 * H)); e = el[rows]; flare = 1 + .5 * np.exp(-np.clip(e + 1, 0, 90) / 4.); b = fbm(len(rows), pw, 26, max(3, w * 2.6), seed + 5, 4)
    for i, rr in enumerate(rows):
        pq = int(pw * flare[i]); s = np.linspace(-1, 1, pq, dtype=np.float32); cc = (np.arange(pq) - pq // 2 + col(a0 + lean * e[i])) % W; lit = np.clip(light * s, 0, 1) ** 2.4 * abs(light) * np.exp(-max(e[i], 0) / 26.); bb = np.interp(s, x, b[i]); v = (.0016 + .30 * lit * np.clip(bb * 2.2 - .55, 0.05, 1.3))[:, None] * np.float32([1., .29, .06])
        if glowing: v = v + (np.clip(bb - .60, 0, 1) ** 1.1 * glowing * np.exp(-max(e[i], 0) / 12.))[:, None] * np.float32([1., .17, .015]) * 9
        img[rr, cc] = v


# far flames, far trunks, near flames, near trunks. The seed's camera looks to compass 215.
for i in range(70): flame(rng.uniform(0, 360), rng.uniform(3, 13), rng.uniform(1.0, 6.5), rng.uniform(1.0, 5.5), 100 + i * 7, base=rng.uniform(-1.2, .4))
for i in range(60): trunk(rng.uniform(0, 360), rng.uniform(.8, 2.6), rng.choice([-1, 1]) * rng.uniform(.2, .9), 700 + i * 9)
for a, w, h, p in ((193, 15, 17, 13), (206, 9, 8, 9), (232, 19, 11, 8), (251, 12, 15, 9), (168, 24, 9, 6), (20, 30, 13, 9), (55, 18, 9, 6), (300, 20, 8, 5), (110, 16, 6, 5)): flame(a, w, h, p, int(2000 + a * 3))
for a, w, l, gl in ((222.5, 6.5, -1.2, .5), (243, 3.4, -1., 0), (203, 3.0, 1., 0), (181, 8.5, 1.3, .8), (262, 7.0, -1., .3), (213, 1.7, -.9, 0), (236.5, 1.9, 1., 0), (160, 5., 1., 0), (5, 9, 1, .5), (40, 5, -1, 0), (75, 7, -1, .3), (130, 6, 1, 0), (320, 8, 1, .4), (285, 4, 1, 0)): trunk(a, w, l, int(3000 + a * 5), gl)
np.save(sys.argv[1], img.astype(np.float16)); cv2.imwrite(sys.argv[1][:-4] + ".hdr", img[:, :, ::-1]); v = np.clip(1 - np.exp(-img * 1.2), 0, 1) ** (1 / 2.2); cv2.imwrite(sys.argv[1][:-4] + ".jpg", cv2.resize((v[:, :, ::-1] * 255).astype(np.uint8), (2048, 1024), interpolation=cv2.INTER_AREA)); print("mean light", img.mean((0, 1)))
