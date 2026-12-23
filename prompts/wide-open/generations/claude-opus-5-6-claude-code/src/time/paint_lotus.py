"""Paints the skin of the lotus petals (farm, plain Python, 8 s): py/bin/python time/paint_lotus.py -> assets/time/lotus.png. u across the petal = x, along it = y from the bottom. R = veins, G = the finest lines between them, B = soft streaks along the petal.
As in a real lotus: veins enter side by side at the foot, fork a few times, never cross, never stop, and get finer all the way to the tip (the petal itself draws them together there)."""
import numpy as np
from PIL import Image
W, H = 4096, 2048; r = np.random.default_rng(12); y = (np.arange(H) + .5) / H; img = np.zeros((2, H, W), np.float32); s3 = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def line(ch, x, w, k):
    """x (0..1), half width w in pixels, strength k: one value each per row."""
    c = x * W; n = 26; j = np.round(c).astype(int)[:, None] + np.arange(-n, n + 1)[None]; g = np.exp(-np.abs((j - c[:, None]) / w[:, None]) ** 2.0) * k[:, None]; ok = (j >= 0) & (j < W); i = np.repeat(np.arange(H)[:, None], 2 * n + 1, 1); np.maximum.at(img[ch], (i[ok], j[ok]), g[ok].astype(np.float32))


def vein(a, b, y0, x0, depth):
    """Feeds the strip a..b from height y0 on; comes from x0; forks at y1."""
    c = (a + b) / 2 + r.normal(0, .07) * (b - a); y1 = 9 if depth == 3 else y0 + r.uniform(.10, .30) + (.02, .08, .14, 0)[depth]; f = r.uniform(2, 5, 2); p = r.uniform(0, 6.3, 2); bend = s3((y - y0) / .24)
    x = x0 + (c - x0) * bend + (b - a) * bend * (.045 * np.sin(3.5 * f[0] * y + p[0]) + .018 * np.sin(8 * f[1] * y + p[1])); on = (y >= y0) & (y < y1); w = (7.0, 5.0, 3.7, 2.8)[depth] * (1 - .35 * y); k = (1.0, .86, .70, .52)[depth] * (1 - .30 * s3((y - .6) / .4)) * np.where(depth == 0, 1, 1)
    line(0, x, w, np.where(on, k, 0))
    if y1 < 1:
        q = x[min(H - 1, int(y1 * H))]; m = a + (b - a) * r.uniform(.42, .58); vein(a, m, y1, q, depth + 1); vein(m, b, y1, q, depth + 1)


n = 11; e = np.linspace(0, 1, n + 1); e[1:-1] += r.normal(0, .012, n - 1)
for k in range(n): vein(e[k], e[k + 1], 0.0, (e[k] + e[k + 1]) / 2, 0)
for k in range(300):                                            # hair lines: long, faint, each its own length
    x0 = r.random(); a = r.uniform(-.1, .6); b = a + r.uniform(.25, .7); x = x0 + .0022 * np.sin(6.28 * r.uniform(1, 3) * y + r.uniform(0, 6.3)); line(1, x, np.full(H, r.uniform(1.6, 2.8)), s3((y - a) / .12) * s3((b - y) / .16) * r.uniform(.35, 1))
B = sum(np.asarray(Image.fromarray(r.uniform(0, 1, (3 * 2 ** k, 14 * 2 ** k)).astype(np.float32)).resize((W, H), Image.BICUBIC)) / 1.6 ** k for k in range(5)); B = (B - B.min()) / np.ptp(B)
Image.fromarray((np.clip(np.stack([img[0], img[1], B], -1), 0, 1)[::-1] * 255).astype(np.uint8)).save("assets/time/lotus.png"); Image.fromarray((np.clip(np.stack([img[0], img[1], B], -1), 0, 1)[::-1] * 255).astype(np.uint8)).resize((1200, 900), Image.LANCZOS).save("look/time/_petal.jpg")
