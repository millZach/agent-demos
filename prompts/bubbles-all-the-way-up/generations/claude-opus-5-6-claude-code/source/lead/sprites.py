"""Sixteen small galaxies, drawn from formulas, on one sheet: out/galaxies.png (4 x 4). py/bin/python lead/sprites.py"""
import numpy as np, cv2
N = 320; y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]; rng = np.random.default_rng(11); warm, cream, blue, pink = map(np.array, ((1., .72, .42), (1., .87, .68), (.62, .78, 1.), (1., .55, .55)))
def noise(k, s): a = np.random.default_rng(s).random((k, k)).astype(np.float32); return cv2.resize(a, (N, N), interpolation=cv2.INTER_CUBIC)
def cloud(s): return sum(noise(int(4 * 2 ** i), s + i) * .5 ** i for i in range(5)) / 1.94
def spiral(s, arms, pitch, bar, bulge):
    r = np.hypot(x, y) + 1e-4; a = np.arctan2(y, x); n = cloud(s); ph = arms * (a - np.log(np.maximum(r, bar) / .1) / np.tan(np.radians(pitch))) + 2.2 * (n - .5); arm = (.5 + .5 * np.cos(ph)) ** 2.4; sm = np.clip((r - .55 * bar) / (.6 * bar), 0, 1); arm = arm * sm * sm * (3 - 2 * sm) * np.clip(2.4 * cloud(s + 50) - .45, 0, 2); d = np.exp(-r / .24) * np.clip((.97 - r) / .3, 0, 1); lane = np.clip(1 - .75 * (.5 + .5 * np.cos(ph + 1.0)) ** 5 * (r > bar * .7), 0, 1)
    old = .42 * d * lane * (.6 + .8 * n); young = 1.5 * d * arm; core = np.exp(-(r / bulge) ** 1.1); im = (old[..., None] * cream + young[..., None] * blue) + 1.5 * core[..., None] * warm
    if bar > .08: b = np.exp(-(np.abs(x) / bar) ** 4 - (y / (.28 * bar)) ** 2); im += .9 * b[..., None] * cream
    g = np.random.default_rng(s + 9)
    for _ in range(90):
        q = g.uniform(bar + .04, .8); t = np.log(max(q, bar) / .1) / np.tan(np.radians(pitch)) + 2 * np.pi * g.integers(arms) / arms + g.normal(0, .16); w = g.uniform(.006, .017); im += (g.uniform(.2, .9) * np.exp(-q / .4) * np.exp(-((x - q * np.cos(t)) ** 2 + (y - q * np.sin(t)) ** 2) / w ** 2))[..., None] * (pink if g.random() < .25 else blue)
    return im
def ball(s, e, n): r = np.hypot(x, y / e); return (np.exp(-7.67 * ((r / .13) ** (1 / n) - 1)).clip(0, 90) ** .8 * .3 * np.clip((.96 - r) / .7, 0, 1) ** 1.5)[..., None] * (warm * .75 + cream * .25)
def ragged(s): r = np.hypot(x * 1.0, y * 1.5); n = cloud(s); return ((np.exp(-(r / .33) ** 2) * np.clip(n * 1.9 - .35, .08, 2))[..., None] * blue + (np.exp(-(r / .16) ** 2) * n)[..., None] * cream)
def edge(s): n = cloud(s); h = .035 * (1 + .8 * np.abs(x)); d = np.exp(-np.abs(x) / .30) * np.exp(-np.abs(y) / h) * np.clip((.97 - np.abs(x)) / .3, 0, 1); b = np.exp(-np.hypot(x, y * 1.4) / .075); return ((d + b * 1.2) * (1 - .8 * np.exp(-(y / .016) ** 2) * np.exp(-(x / .55) ** 4) * (.6 + .6 * n)))[..., None] * (cream * .8 + blue * .2)
G = [spiral(1, 2, 17, .02, .055), spiral(2, 2, 13, .16, .05), spiral(3, 4, 21, .02, .045), spiral(4, 2, 24, .22, .06), spiral(5, 3, 15, .05, .07), spiral(6, 2, 10, .03, .09), spiral(7, 2, 30, .12, .04), spiral(8, 5, 19, .03, .05), ball(1, .95, 3), ball(2, .7, 4), ball(3, .55, 2.5), ball(4, .85, 5), ragged(31), ragged(47), edge(5), edge(9)]
G = [g / np.percentile(g.max(-1), 99.6) for g in G]; im = np.concatenate([np.concatenate(G[i * 4:i * 4 + 4], 1) for i in range(4)], 0); im = im / (1 + .25 * im) * 1.25; cv2.imwrite("out/galaxies.png", (np.clip(im, 0, 1)[..., ::-1] * 65535).astype(np.uint16)); cv2.imwrite("look/lead/galaxies.jpg", (np.clip(im, 0, 1)[..., ::-1] ** (1 / 2.2) * 255).astype(np.uint8)); print("sheet", im.shape)
