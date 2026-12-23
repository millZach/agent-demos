"""Woven and painted patterns of our own: petals, scales, ripples. py/bin/python people/patterns.py -> people/tex/*.png"""
import numpy as np, cv2, os
os.makedirs("people/tex", exist_ok=True); r = np.random.default_rng(12)
S = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
CREAM, MADDER, OCHRE, INDIGO, TEAL, ROSE = [np.array(c, float) for c in ((.74, .66, .50), (.42, .070, .045), (.62, .32, .070), (.020, .028, .070), (.045, .20, .22), (.55, .20, .20))]


def soft(img, seed):
    h, w = img.shape[:2]; q = np.random.default_rng(seed); n = cv2.resize(q.normal(0, 1, (h // 24, w // 24)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); f = q.normal(0, 1, (h, w)).astype(np.float32); f = cv2.GaussianBlur(f, (0, 0), 1.2) * 2.4; return np.clip(img * (1 + .10 * n + .09 * f)[..., None], 0, 1)


def save(name, img):
    s = np.where(img < .0031308, img * 12.92, 1.055 * np.maximum(img, 1e-6) ** (1 / 2.4) - .055); cv2.imwrite(f"people/tex/{name}.png", (np.clip(s, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))


def skirt(w=3072, hgt=1536, W=1.70, H=.85):
    """W metres round, H metres high; v = 0 at the hem."""
    x, y = np.meshgrid((np.arange(w) + .5) / w * W, (1 - (np.arange(hgt) + .5) / hgt) * H); wob = .0016; nx = cv2.resize(r.normal(0, 1, (24, 48)).astype(np.float32), (w, hgt), interpolation=cv2.INTER_CUBIC); ny = cv2.resize(r.normal(0, 1, (24, 48)).astype(np.float32), (w, hgt), interpolation=cv2.INTER_CUBIC); x = x + nx * wob; y = y + ny * wob; img = np.repeat(INDIGO[None], w * hgt, 0).reshape(hgt, w, 3) * 1.15
    def paint(m, c):
        nonlocal img
        img = img * (1 - m[..., None]) + np.asarray(c) * m[..., None]
    L = lambda d, t, e=.0007: S(t + e, t - e, np.abs(d))
    def ripples(y0, h, p, cols):                                                    # rings in water, meeting each other
        on = (y > y0) & (y < y0 + h); d = np.full(x.shape, 9.)
        for s in (0, .5):
            cx = (np.floor(x / p - s) + s + .5) * p; d = np.minimum(d, np.hypot(x - cx, (y - y0 - (0 if s == 0 else h)) * 1.0))
        for i in range(6):
            paint(L(d - (.010 + i * .0125) * (h / .10), .0021 - .00018 * i) * on, cols[i % len(cols)])
    def scales(y0, h, p, a, b):
        on = (y > y0) & (y < y0 + h); rows = int(round(h / (p * .5)))
        for j in range(rows, -1, -1):
            yy = y0 + j * p * .5; cx = (np.floor(x / p - (j % 2) * .5) + .5 + (j % 2) * .5) * p; d = np.hypot(x - cx, (y - yy) * 1.05); up = (y > yy - .0005); paint((S(p * .52, p * .50, d) * up * on), INDIGO * 1.3 if j % 2 else INDIGO * .9); paint(L(d - p * .47, .0017) * up * on, a); paint(L(d - p * .30, .0011) * up * on, b); paint(S(p * .10, p * .075, d) * up * on, b)
    def petals(y0, h, p, a, b, c):
        on = (y > y0) & (y < y0 + h); cy = y0 + h / 2; cx = (np.floor(x / p) + .5) * p; dx, dy = x - cx, y - cy; th = np.arctan2(dy, dx); rr = np.hypot(dx, dy); n = 8; k = (th / (2 * np.pi / n) % 1 - .5) * 2 * np.pi / n; R = h * .47; u = rr / R; edge = .30 * np.sin(np.clip(u, 0, 1) * np.pi) ** .8 * (1.15 - .4 * u); m = S(edge + .03, edge - .02, np.abs(k)) * (u < 1) * on; paint(m, a); paint(L(np.abs(k) - edge * .62, .06, .04) * (u < .86) * (u > .24) * on, b); paint(S(.045, .02, np.abs(k)) * (u < .74) * (u > .24) * on, c); paint(S(.17, .15, u) * on, b); paint(S(.10, .08, u) * on, INDIGO)
        ex = (np.floor(x / p + .5)) * p; q = np.abs(x - ex) / (p * .16) + np.abs(y - cy) / (h * .40); paint(S(1.05, .97, q) * on, OCHRE * .8); paint(S(.72, .64, q) * on, INDIGO); paint(S(.38, .30, q) * on, CREAM)
    def band(y0, h, c):
        paint(S(y0 - .0004, y0 + .0004, y) * S(y0 + h + .0004, y0 + h - .0004, y), c)
    y0 = .012
    band(y0, .010, MADDER); band(y0 + .014, .0035, CREAM); ripples(y0 + .022, .080, W / 17, (CREAM, OCHRE, ROSE)); band(y0 + .106, .0035, CREAM); band(y0 + .113, .009, OCHRE); petals(y0 + .128, .150, W / 11, MADDER * 1.1, CREAM, OCHRE); band(y0 + .283, .009, OCHRE); band(y0 + .295, .0035, CREAM); scales(y0 + .304, .150, W / 38, CREAM * .95, TEAL * 1.6); band(y0 + .458, .0035, CREAM); band(y0 + .465, .009, MADDER); ripples(y0 + .480, .070, W / 19, (OCHRE, CREAM, ROSE)); band(y0 + .554, .0035, CREAM); petals(y0 + .562, .105, W / 15, TEAL * 1.3, CREAM, ROSE); band(y0 + .672, .009, OCHRE); scales(y0 + .686, .16, W / 44, OCHRE, CREAM); save("skirt", soft(img, 3))


def stripes(name, seq, seed, W=1.6, w=2048, h=512):
    """seq: (width in metres, colour) repeated across W."""
    x = (np.arange(w) + .5) / w * W; tot = sum(q[0] for q in seq); u = x % tot; img = np.zeros((w, 3)); a = 0
    for d, c in seq:
        img[(u >= a) & (u < a + d)] = c; a += d
    img = np.repeat(img[None], h, 0); img = cv2.GaussianBlur(img, (0, 0), .8); q = np.random.default_rng(seed); thread = cv2.resize(q.normal(0, 1, (h, w // 3)).astype(np.float32), (w, h)) * .09 + cv2.resize(q.normal(0, 1, (h // 3, w)).astype(np.float32), (w, h)) * .08; save(name, np.clip(img * (1 + thread)[..., None], 0, 1))


if __name__ == "__main__":
    skirt(); rust, sand, dark, sky = np.array((.36, .12, .050)), np.array((.60, .47, .30)), np.array((.085, .050, .035)), np.array((.22, .33, .42))
    stripes("blanket7", [(.085, sand), (.012, dark), (.030, rust), (.012, sand), (.030, OCHRE * .8), (.012, dark)], 1); stripes("blanket9", [(.10, OCHRE * .75), (.010, CREAM), (.024, rust), (.010, CREAM)], 2); stripes("blanket2", [(.13, CREAM), (.012, rust * 1.3), (.008, CREAM), (.026, np.array((.50, .22, .12))), (.008, CREAM), (.012, rust * 1.3)], 3)
    im = cv2.imread("people/tex/skirt.png"); os.makedirs("look/people", exist_ok=True); cv2.imwrite("look/people/skirt_pattern.jpg", cv2.resize(im, (1536, 768), interpolation=cv2.INTER_AREA))
