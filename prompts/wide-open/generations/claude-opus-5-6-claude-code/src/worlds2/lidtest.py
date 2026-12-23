"""The opening of the gold worked out on the laptop with two finished pictures (gold and what lies behind), to judge its shape without a card: python worlds2/lidtest.py <gold.jpg> <behind.jpg> <sheet.jpg> [frames in the opening]
The same formulas as `lids` in api.py."""
import os, sys, cv2, numpy as np
gold, back = (cv2.imread(x).astype(np.float32) for x in sys.argv[1:3]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 48; h, w = gold.shape[:2]; back = cv2.resize(back, (w, h)); yy, xx = np.mgrid[0:h, 0:w]; X = (xx + .5) / w * 2 - 1; Y = -((yy + .5) / h * 2 - 1) * h / w
r = np.random.default_rng(3); st = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))


def noise(u, v, size=256):                                  # smooth noise on a plane, 0..1, spread like Blender's
    g = r2[int(size)]; return cv2.remap(g, (np.mod(u, size)).astype(np.float32), (np.mod(v, size)).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


r2 = {256: np.clip(r.normal(.5, .16, (256, 256)), 0, 1).astype(np.float32)}; out = []
for f in np.linspace(0, N, 12):
    k = f / N; s = st(0, 1, k); W = 1.84 * s + 1e-4; H = W * (.16 + .40 * st(0, .55, k)); lid = H * (1 - (X / W) ** 2); slope = 2 * H * np.abs(X) / W ** 2; dist = (np.abs(Y) - lid) / np.sqrt(1 + slope ** 2)
    ang = np.arctan2(Y, X); lr = np.log(np.hypot(X, Y) + .02); th = noise(ang * 44 + 40, lr * 5 + 90 - f * .1) * .6 + noise(ang * 105 + 9, lr * 7 + 30) * .4
    size = min(1, W) ** .5; d2 = dist + (th - .5) * .075 * size * st(0, .12, k); soft = .004 + .020 * size; a = st(-soft, soft, d2) if k > 0 else np.ones_like(X); rim = np.exp(-(np.maximum(d2, 0) / (.006 + .03 * size)) ** 2) * st(.35, .75, th) * st(0, .08, k)
    push = np.maximum(lid, 0); Ys = np.sign(Y) * np.maximum(np.abs(Y) - push * np.exp(-np.maximum(np.abs(Y) - push, 0) / .45), 0); g = cv2.remap(gold, xx.astype(np.float32), ((1 - Ys / (h / w)) * h / 2 - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    g = g + rim[..., None] * np.array([40, 120, 170.0]) * (1 - g / 255)
    i = g * a[..., None] + back * (1 - a[..., None]); i = np.clip(i, 0, 255).astype(np.uint8); i = cv2.resize(i, (600, 338)); cv2.putText(i, f"{f:.0f}", (6, 330), 0, .5, (255, 255, 255), 1); out.append(i)
cv2.imwrite(os.path.abspath(sys.argv[3]), np.vstack([np.hstack(out[j:j + 4]) for j in range(0, 12, 4)]))
