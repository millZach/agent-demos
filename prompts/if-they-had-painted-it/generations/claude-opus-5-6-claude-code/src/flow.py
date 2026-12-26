"""How the paint wants to move in each picture.

The direction comes from the picture itself (structure tensor of the original's
own strokes and lines). A few hand-placed vortices and winds only decide which
way along the stroke the paint runs. Result per painting, 640 px wide:
  flow/<name>.npz  v (h, w, 2)  velocity in picture widths, about 0..1
                   m (h, w)     how much this place moves (0 = stays put)
"""
import sys
import os
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W = 640


def poly(shape, pts, soft):
    h, w = shape
    m = np.zeros((h, w), np.float32)
    p = np.array([[x * w, y * h] for x, y in pts], np.int32)
    cv2.fillPoly(m, [p], 1.0)
    return cv2.GaussianBlur(m, (0, 0), soft * w)


def orientation(img, inner=1.2, outer=5.0):
    """Unit direction along the strokes, plus how sure we are (0..1)."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32) / 255
    a = b = c = 0
    for ch in range(3):
        s = cv2.GaussianBlur(g[..., ch], (0, 0), inner)
        gx = cv2.Sobel(s, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(s, cv2.CV_32F, 0, 1, ksize=3)
        a, b, c = a + gx * gx, b + gy * gy, c + gx * gy
    a, b, c = (cv2.GaussianBlur(x, (0, 0), outer) for x in (a, b, c))
    th = 0.5 * np.arctan2(2 * c, a - b) + np.pi / 2
    root = np.sqrt((a - b) ** 2 + 4 * c * c)
    sure = root / (a + b + 1e-6)
    return np.dstack([np.cos(th), np.sin(th)]), np.clip(sure * 1.6, 0, 1)


def vortex(X, Y, cx, cy, r, power, turn=1.0):
    """turn +1 = clockwise on screen (y points down)."""
    dx, dy = X - cx, Y - cy
    d = np.sqrt(dx * dx + dy * dy) + 1e-5
    fall = power * np.exp(-(d / r) ** 2) * np.minimum(d / (0.25 * r), 1.0)
    return np.dstack([-dy / d * turn, dx / d * turn]) * fall[..., None]


def build(name):
    img = cv2.imread(f'{HERE}/looks/{name}-0-original-2048.png')
    h = round(W * img.shape[0] / img.shape[1])
    img = cv2.resize(img, (W, h), interpolation=cv2.INTER_AREA)
    asp = h / W
    Y, X = np.mgrid[0:h, 0:W].astype(np.float32)
    X, Y = (X + .5) / W, (Y + .5) / W          # both in picture widths
    d, sure = orientation(img)

    if name == 'starry':
        # positions read off the 900 px original, then moved into the trimmed picture
        q = lambda x, y: ((x / 900 - .014) / .974, (y / 713 - .006) / .986)
        qw = lambda x, y: (q(x, y)[0], q(x, y)[1] * asp)
        hint = np.dstack([np.full_like(X, .55), np.zeros_like(X)])
        hint += vortex(X, Y, *qw(445, 228), .17, 2.6)
        hint += vortex(X, Y, *qw(605, 345), .085, 2.4)
        for sx, sy, r in [(95, 30, 42), (208, 25, 24), (312, 35, 36), (372, 47, 26), (212, 125, 34),
                          (552, 62, 48), (637, 165, 44), (293, 232, 26), (40, 322, 22), (118, 340, 32),
                          (318, 377, 64), (815, 115, 100)]:
            hint += vortex(X, Y, *qw(sx, sy), r / 900 * 1.15, 2.2)
        sky = poly((h, W), [(0, 0), (1, 0), q(900, 362), q(832, 366), q(780, 420), q(650, 462), q(560, 455),
                            q(470, 496), q(400, 486), q(340, 516), q(0, 512)], .008)
        tree = poly((h, W), [q(178, 32), q(190, 110), q(197, 230), q(217, 300), q(222, 440), q(240, 420), q(265, 428),
                             q(340, 540), q(400, 640), q(416, 713), q(112, 713), q(120, 590), q(136, 480), q(140, 340),
                             q(134, 240), q(164, 225), q(170, 100)], .006)
        up = np.dstack([np.zeros_like(X), np.full_like(X, -1.0)])
        hint = hint * (1 - tree[..., None]) + up * tree[..., None]
        m = np.clip(sky * (1 - tree) + .45 * tree, 0, 1)
    elif name == 'wave':
        q = lambda x, y: ((x / 900 - .004) / .992, (y / 605 - .004) / .988)
        qw = lambda x, y: (q(x, y)[0], q(x, y)[1] * asp)
        hint = np.dstack([np.full_like(X, .45), np.zeros_like(X)])
        # the breaking wave turns; low down everything runs with the swell, so no line where the water parts
        low = np.clip((Y / asp - .50) / .22, 0, 1); low = (low * low * (3 - 2 * low))[..., None]
        hint += (vortex(X, Y, *qw(425, 262), .30, 2.4)) * (1 - low)
        hint = hint * (1 - low) + low * np.dstack([np.full_like(X, .9), np.full_like(X, -.12)])
        right = np.clip((X - .48) / .5, 0, 1); right = (right * right * (3 - 2 * right))[..., None]
        hint = hint * (1 - right) + np.dstack([np.full_like(X, .8), np.full_like(X, -.42)]) * right
        water = poly((h, W), [q(0, 215), q(80, 205), q(200, 100), q(320, 50), q(400, 75), q(460, 130), q(535, 190),
                              q(530, 265), q(400, 290), q(375, 330), q(440, 415), q(500, 435), q(600, 470), q(740, 430),
                              q(820, 300), q(900, 235), (1, 1), (0, 1)], .006)
        boats = np.maximum.reduce([
            poly((h, W), [q(495, 418), q(560, 440), q(650, 432), q(760, 380), q(822, 315), q(800, 325), q(700, 375), q(620, 425)], .006),
            poly((h, W), [q(368, 462), q(410, 520), q(520, 540), q(640, 540), q(740, 525), q(700, 560), q(600, 580), q(480, 580)], .006),
            poly((h, W), [q(28, 292), q(90, 360), q(215, 405), q(180, 440), q(110, 440), q(60, 345)], .006)])
        m = np.clip(water * (1 - .85 * boats) + .12 * (1 - water), 0, 1)
    else:
        # she stays still: only the far landscape drifts, a little of the veil
        q = lambda x, y: ((x / 604 - .004) / .992, (y / 900 - .004) / .992)
        hint = np.dstack([np.full_like(X, 1.0), np.zeros_like(X)])
        her = poly((h, W), [q(285, 82), q(350, 95), q(400, 170), q(425, 330), q(520, 450), q(565, 640), q(604, 900), q(0, 900),
                            q(0, 760), q(60, 580), q(140, 450), q(190, 390), q(185, 230), q(215, 130)], .016)
        m = np.clip(1 - 1.15 * her, 0, 1)
        m *= np.clip((.62 - Y / asp) / .1, 0, 1)

    n = np.linalg.norm(hint, axis=2, keepdims=True)
    along = d * np.sum(d * hint, axis=2, keepdims=True)          # keep only what runs along the stroke
    v = along * sure[..., None] + hint * (1 - sure[..., None])
    v = cv2.GaussianBlur(v, (0, 0), 7.0 if name == 'wave' else 3.0)
    v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), .6)
    os.makedirs(f'{HERE}/flow', exist_ok=True)
    np.savez_compressed(f'{HERE}/flow/{name}.npz', v=v.astype(np.float32), m=m.astype(np.float32))

    # picture for checking: arrows on the original, moving places bright
    big = cv2.resize(img, (W * 2, h * 2)).astype(np.float32)
    big *= (.35 + .65 * cv2.resize(m, (W * 2, h * 2)))[..., None]
    big = big.astype(np.uint8)
    for yy in range(8, h, 14):
        for xx in range(8, W, 14):
            if m[yy, xx] > .08:
                e = v[yy, xx] * 20 * m[yy, xx]
                cv2.arrowedLine(big, (xx * 2, yy * 2), (int(xx * 2 + e[0]), int(yy * 2 + e[1])), (255, 255, 255), 1, cv2.LINE_AA, tipLength=.4)
    cv2.imwrite(f'{HERE}/flow/{name}-check.jpg', big)
    print(name, v.shape, 'moving', round(float(m.mean()), 2))


if __name__ == '__main__':
    for n in sys.argv[1:] or ['starry', 'mona', 'wave']:
        build(n)
