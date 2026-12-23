"""Patterns of the clothes, drawn from nothing: petals, scales, rings of water, seeds, rays. One picture per garment, W x H metres, v = 0 at the hem.
  bash folk/py cloths.py [who ...]   -> folk/tex/<who>_<garment>.png and a sheet look/folk/cloths.jpg"""
import os, sys, zlib
import numpy as np, cv2
HERE = "/root/work/wideopen"; N = 1024
S = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
from cloths_size import SIZE
c = lambda *a: np.array(a, float)
CREAM, SUN, CORAL, BERRY, SKY, SEA, NIGHT, LEAF, LILAC, CLAY, MINT, SAND = c(.80, .72, .56), c(.86, .42, .035), c(.80, .17, .085), c(.42, .030, .085), c(.20, .47, .66), c(.030, .27, .31), c(.022, .035, .11), c(.17, .36, .07), c(.45, .29, .58), c(.50, .15, .055), c(.45, .72, .58), c(.62, .47, .28)


class Page:
    def __init__(s, who, g, ground):
        s.W, s.H = SIZE[g]; s.x, s.y = np.meshgrid((np.arange(N) + .5) / N * s.W, (1 - (np.arange(N) + .5) / N) * s.H); s.r = np.random.default_rng(zlib.crc32((who + g).encode())); k = lambda n, a: cv2.resize(s.r.normal(0, 1, (n, n)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC) * a
        s.x0, s.y0 = s.x, s.y; s.x = s.x + k(30, .0020); s.y = s.y + k(30, .0020); s.img = np.tile(ground, (N, N, 1)); s.k = k

    def paint(s, m, col):
        s.img = s.img * (1 - m[..., None]) + np.asarray(col) * m[..., None]

    def band(s, y0, h, col, e=.001):
        s.paint(S(y0 - e, y0 + e, s.y) * S(y0 + h + e, y0 + h - e, s.y), col)

    def cell(s, y0, p, q, shift=.5):
        """rows q high, p wide, every second one moved by half: place in the cell and which one"""
        j = np.floor((s.y - y0) / q); u = s.x / p + (j % 2) * shift; i = np.floor(u); return (u - i - .5) * p, (s.y - y0 - (j + .5) * q), i, j

    def petals(s, y0, h, p, a, b, n=7, fill=1.):
        dx, dy, i, j = s.cell(y0, p, h); on = (s.y > y0) & (s.y < y0 + h if fill == 1 else s.y < y0 + fill); R = min(p, h) * .47; rr = np.hypot(dx, dy) / R; th = np.arctan2(dy, dx) + (i * 1.7 + j * .9); k = (th / (2 * np.pi / n) % 1 - .5) * 2 * np.pi / n; w = .36 * np.sin(np.clip(rr, 0, 1) * np.pi) ** .7 * (1.2 - .5 * rr); s.paint(S(w + .035, w - .02, np.abs(k)) * (rr < 1) * on, a); s.paint(S(.27, .21, rr) * on, b); s.paint(S(.06, .03, np.abs(k)) * (rr > .35) * (rr < .78) * on, b)

    def scales(s, y0, h, p, a, b):
        on = (s.y > y0) & (s.y < y0 + h); rows = int(h / (p * .5))
        for j in range(rows, -1, -1):
            yy = y0 + j * p * .5; cx = (np.floor(s.x / p - (j % 2) * .5) + .5 + (j % 2) * .5) * p; d = np.hypot(s.x - cx, (s.y - yy) * 1.05) / p; up = (s.y > yy) & on; s.paint(S(.52, .49, d) * up, a if j % 2 else a * .72 + b * .28); s.paint(S(.06, .035, np.abs(d - .40)) * up, b)

    def rings(s, y0, h, p, a, n=4):
        on = (s.y > y0) & (s.y < y0 + h); d = np.full(s.x.shape, 9.)
        for o in (0, .5):
            cx = (np.floor(s.x / p - o) + o + .5) * p; d = np.minimum(d, np.hypot(s.x - cx, s.y - y0 - (h if o else 0)))
        t = d / (h * .92) * n; s.paint(S(.26, .17, np.abs(t % 1 - .5)) * (t < n) * on, a)

    def seeds(s, y0, y1, p, a, size=.16, lean=.5):
        dx, dy, i, j = s.cell(y0, p, p * .9); t = lean * np.where(j % 2 == 0, 1, -1); u, v = dx * np.cos(t) + dy * np.sin(t), dy * np.cos(t) - dx * np.sin(t); s.paint(S(1.08, .92, np.hypot(u / (p * size), v / (p * size * 2.1))) * (s.y > y0) * (s.y < y1), a)

    def rays(s, y0, h, p, a):
        d = np.abs((s.x / p) % 1 - .5) * 2; t = np.clip((s.y - y0) / h, 0, 1); s.paint(S(.06, -.02, d - (1 - t) * .85) * (s.y > y0) * (s.y < y0 + h), a)

    def stripes(s, p, share, a, side=True):
        d = np.abs(((s.x if side else s.y) / p) % 1 - .5) * 2; s.paint(S(share + .06, share - .06, d), a)

    def save(s, who, g):
        q = s.img * (1 + s.k(14, .05) + cv2.GaussianBlur(s.r.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 1.) * .16)[..., None]; q = np.clip(q, 0, 1); q = np.where(q < .0031308, q * 12.92, 1.055 * np.maximum(q, 1e-6) ** (1 / 2.4) - .055); f = f"{HERE}/folk/tex/{who}_{g}.png"; im = (q[..., ::-1] * 255 + .5).astype(np.uint8); cv2.imwrite(f, im); return im


def make(who):
    out = []; P = lambda g, ground: Page(who, g, ground); done = lambda p, g: out.append((g, p.save(who, g)))
    if who == "ama":                                          # marigold: a hem of fire petals, seeds that thin out upwards
        p = P("dress", SUN); p.rays(.03, .20, .125, CORAL); p.band(0, .034, BERRY); p.band(.040, .008, CREAM); p.petals(.235, .13, .1364, CREAM, BERRY); p.seeds(.40, .95, .075, CORAL * 1.05, .13); done(p, "dress")
    elif who == "yara":                                       # water: from deep blue-green up to nearly white
        p = P("dress", CREAM * 1.05); t = S(.55, .05, p.y)[..., None]; p.img = p.img * (1 - t) + SEA * 1.5 * t; p.rings(.03, .15, .1875, CREAM); p.rings(.20, .13, .1875, CREAM * .95, 3); p.scales(.36, .16, .075, MINT, CREAM); p.seeds(.55, .95, .06, SKY, .11); p.band(0, .026, CORAL); done(p, "dress")
    elif who == "rosa":
        p = P("skirt", BERRY * 1.4); p.petals(.05, .19, .20, SUN, CREAM, 9); p.band(0, .030, SUN); p.band(.036, .008, CREAM); p.band(.25, .008, CREAM); p.scales(.265, .16, .08, CORAL, BERRY); p.band(.43, .010, SUN); p.seeds(.45, .85, .06, CREAM, .12); done(p, "skirt"); p = P("top", CREAM); p.petals(.0, .10, .10, BERRY * 1.3, SUN, 6, fill=.8); done(p, "top")
    elif who == "tomas":
        p = P("top", CREAM * 1.02); p.seeds(0, .8, .055, SEA, .10, 0.); p.band(0, .02, SEA); p.band(.028, .006, CLAY); done(p, "top"); p = P("trousers", SEA * .85); p.stripes(.05, .10, SKY * .8); p.rings(.02, .08, .10, CREAM, 3); done(p, "trousers")
    elif who == "opa":
        p = P("top", CORAL); p.rings(.03, .12, .16, CREAM, 3); p.seeds(.17, .8, .08, SUN * 1.05, .15); p.band(0, .024, SUN); done(p, "top"); p = P("trousers", SAND * 1.1); p.stripes(.04, .12, CREAM); done(p, "trousers")
    elif who == "kito":
        p = P("top", SEA * 1.4); p.scales(0, .8, .10, SEA * 1.3, SUN); done(p, "top"); p = P("trousers", CREAM); p.rays(.0, .30, .10, CORAL); p.seeds(.32, .95, .07, SUN, .13); p.band(0, .02, BERRY); done(p, "trousers"); p = P("sash", CORAL); p.stripes(.08, .16, SUN, False); p.band(0, .05, SUN); p.band(.06, .012, BERRY); done(p, "sash")
    elif who == "mila":
        p = P("dress", LILAC * 1.15); p.petals(.05, .15, .15, CREAM, SUN, 8); p.band(0, .024, SUN); p.seeds(.21, .95, .06, CREAM, .12); done(p, "dress")
    elif who == "beni":
        p = P("top", SUN); p.stripes(.075, .42, CORAL, False); done(p, "top"); p = P("trousers", SEA * 1.2); p.seeds(0, .95, .06, CREAM, .10); done(p, "trousers")
    elif who == "lumi":
        p = P("dress", c(.020, .440, .410)); p.seeds(.06, .95, .075, CREAM, .15); p.band(0, .03, CREAM); p.petals(.05, .09, .10, CREAM, SUN, 6); done(p, "dress")
    elif who in ("us6", "us14", "us30", "us75"):              # always the same drawing in the linen: rings of water at the hem, seeds that rise from them
        top, tr, dr, td = dict(us6=(c(.87, .50, .095), c(.60, .52, .40), CREAM, SUN), us14=(c(.80, .225, .135), c(.73, .67, .55), c(.90, .62, .42), CORAL), us30=(c(.85, .78, .63), c(.42, .33, .22), c(.62, .36, .16), c(.66, .56, .40)), us75=(c(.085, .35, .34), c(.75, .70, .60), c(.50, .72, .62), SEA * 1.3))[who]
        p = P("top", top); p.rings(.022, .10, .16, dr, 3); p.band(0, .012, dr); p.seeds(.135, .8, .072, top * .45 + dr * .55, .085); done(p, "top"); p = P("trousers", tr); p.stripes(.032, .06, tr * .78); p.rings(.02, .06, .10, td, 3); done(p, "trousers")
    return out


if __name__ == "__main__":
    os.makedirs(f"{HERE}/folk/tex", exist_ok=True); L = []
    for w in sys.argv[1:] or ("ama", "yara", "rosa", "tomas", "opa", "kito", "mila", "beni", "lumi"):
        for g, im in make(w):
            im = cv2.resize(im, (330, 330), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{w} {g}", (6, 16), 0, .5, (0, 0, 0), 1); L.append(im)
    while len(L) % 5:
        L.append(L[0] * 0)
    cv2.imwrite(f"{HERE}/look/folk/cloths.jpg", np.concatenate([np.concatenate(L[i:i + 5], 1) for i in range(0, len(L), 5)])); print("PICTURE cloths", len(L))
