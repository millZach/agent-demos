"""The browser the sunny world is shown in, and how its tab swallows it. Pillow and numpy only.

    compose(day, night, t, size) -> picture, for 0 <= t < 2.6 and 59.5 <= t <= 60
        day     the sunny frame of this moment, full frame (needed while needs_day(t))
        night   the real one of the same moment and camera (needed while needs_night(t))
        size    (width, height)
    needs_day(t), needs_night(t)        which of the two a moment uses; pass None for the other

Pictures are H x W x 3 arrays (uint8, or floats 0..1) or Pillow images; the answer is an H x W x 3 uint8 array, or a
Pillow image if the pictures were Pillow images. Give it finished pictures: grain, vignette and glow belong on them
before they come here, so that the browser itself stays as sharp as a screen.
"""
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CLICK, GONE, OVER, LOOP, DURATION = 2.0, 2.5, 2.6, 59.5, 60.0
TITLE, ADDRESS = 'pelican.svg', 'pelican.svg'
# laid out on a 2560 x 1440 screen
STRIP, BAR = 76, 74                                # tab strip, toolbar
TAB = (20, 12, 452)                                # left, top, right of the tab
CROSS = (418.0, 44.0)                              # the middle of its X
REST = (2068.0, 1012.0)                            # where the pointer waits
INKY, GREY = (32, 33, 36), (95, 99, 104)
SS = 3                                             # the browser is drawn this much larger


def needs_day(t):
    return t < GONE or t >= LOOP


def needs_night(t):
    return CLICK <= t < LOOP


def smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


_fonts, _chrome, _grid = {}, {}, {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        names = (('LiberationSans-Bold.ttf', 'arialbd.ttf') if bold else ('LiberationSans-Regular.ttf', 'arial.ttf'))
        for path in ('/usr/share/fonts/truetype/liberation/' + names[0], '/usr/share/fonts/truetype/liberation2/' + names[0],
                     '/usr/share/fonts/liberation/' + names[0], '/usr/share/fonts/liberation-sans/' + names[0], 'C:/Windows/Fonts/' + names[1],
                     '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
            if Path(path).exists():
                _fonts[key] = ImageFont.truetype(path, size)
                break
        else:
            raise SystemExit('no sans font: install fonts-liberation')
    return _fonts[key]


# ================================================================ the browser

def _favicon(d, x, y, s):
    """A pelican's head in a square of sky, x, y the top left corner, s the side."""
    d.rounded_rectangle((x, y, x + s, y + s), radius=0.22 * s, fill=(86, 187, 240, 255))
    p = lambda a, b: (x + a * s, y + b * s)
    d.polygon([p(0.10, 1.0), p(0.12, 0.70), p(0.30, 0.52), p(0.52, 0.60), p(0.50, 0.80), p(0.56, 1.0)], fill=(255, 255, 255, 255))
    d.ellipse((*p(0.14, 0.14), *p(0.62, 0.60)), fill=(255, 255, 255, 255))
    d.polygon([p(0.50, 0.28), p(0.98, 0.50), p(0.96, 0.57), p(0.52, 0.52)], fill=(255, 150, 30, 255))
    d.polygon([p(0.50, 0.50), p(0.95, 0.57), p(0.80, 0.74), p(0.60, 0.76), p(0.49, 0.62)], fill=(247, 108, 24, 255))
    d.ellipse((*p(0.37, 0.27), *p(0.48, 0.38)), fill=(28, 30, 40, 255))


def _arc_arrow(d, cx, cy, r, w, fill):
    """Reload."""
    d.arc((cx - r, cy - r, cx + r, cy + r), 25, 318, fill=fill, width=round(w))
    a = math.radians(318)
    x, y = cx + (r - w / 2) * math.cos(a), cy + (r - w / 2) * math.sin(a)
    q = r * 0.62
    d.polygon([(x + q * 0.55, y - q * 0.95), (x + q * 0.55, y + q * 0.42), (x - q * 0.85, y + q * 0.42)], fill=fill)


def _line(d, pts, w, fill):
    d.line(pts, fill=fill, width=round(w), joint='curve')
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fill)


def chrome(size, hover, press):
    """The tab strip and toolbar as (h, w, 4) floats, premultiplied: hover and press 0..1 light the X."""
    key = (size, round(hover * 8), round(press * 4))
    if key in _chrome:
        return _chrome[key]
    u = size[0] / 2560 * SS
    w, h = size[0] * SS, round((STRIP + BAR + 26) * u)
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    y1, y2 = STRIP * u, (STRIP + BAR) * u
    # the shade it throws on the page
    for k in range(round(22 * u)):
        a = 50 * (1 - k / (22 * u)) ** 2.2
        d.line((0, y2 + k, w, y2 + k), fill=(20, 26, 40, round(a)))
    d.rectangle((0, 0, w, y1), fill=(211, 221, 236, 255))
    d.rectangle((0, y1, w, y2), fill=(255, 255, 255, 255))
    d.rectangle((0, y2 - 1.2 * u, w, y2), fill=(214, 218, 224, 255))
    # the tab, with its feet
    x0, top, x1 = (v * u for v in TAB)
    r = 15 * u
    d.rounded_rectangle((x0, top, x1, y1 + r * 2), radius=r, fill=(255, 255, 255, 255))
    for x, s in ((x0, -1), (x1, 1)):
        d.rectangle((min(x, x + s * r), y1 - r, max(x, x + s * r), y1), fill=(255, 255, 255, 255))
        d.ellipse((x + s * r - r, y1 - 2 * r, x + s * r + r, y1), fill=(211, 221, 236, 255))
    d.rectangle((0, y1, w, y1 + 3 * r), fill=(255, 255, 255, 255))
    my = CROSS[1] * u
    _favicon(d, 42 * u, my - 16 * u, 32 * u)
    d.text((90 * u, my + 0.5 * u), TITLE, font=font(round(27 * u)), fill=INKY + (255,), anchor='lm')
    # its X
    cx, cy = CROSS[0] * u, CROSS[1] * u
    if hover > 0.01:
        R = 19 * u
        c = tuple(round(a + (b - a) * press) for a, b in zip((232, 66, 52), (176, 28, 20)))
        dot = Image.new('RGBA', L.size, (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse((cx - R, cy - R, cx + R, cy + R), fill=c + (round(255 * hover),))
        L.alpha_composite(dot)
    g = tuple(round(a + (255 - a) * hover) for a in (60, 64, 67)) + (255,)
    e = 7.6 * u
    _line(d, [(cx - e, cy - e), (cx + e, cy + e)], 3.1 * u, g)
    _line(d, [(cx - e, cy + e), (cx + e, cy - e)], 3.1 * u, g)
    # new tab, and the window's own buttons
    px = 494 * u
    _line(d, [(px - 9 * u, my), (px + 9 * u, my)], 2.8 * u, GREY + (255,))
    _line(d, [(px, my - 9 * u), (px, my + 9 * u)], 2.8 * u, GREY + (255,))
    ink, k = (52, 56, 62, 255), 8.5 * u
    bx, by = 2508 * u, 34 * u
    _line(d, [(bx - k, by - k), (bx + k, by + k)], 2.2 * u, ink)
    _line(d, [(bx - k, by + k), (bx + k, by - k)], 2.2 * u, ink)
    d.rounded_rectangle((bx - 78 * u - k, by - k, bx - 78 * u + k, by + k), radius=2 * u, outline=ink, width=round(2.2 * u))
    _line(d, [(bx - 156 * u - k, by), (bx - 156 * u + k, by)], 2.2 * u, ink)
    # back, forward, reload
    m = (STRIP + BAR / 2) * u
    for x, s, c in ((52 * u, -1, INKY), (118 * u, 1, (176, 180, 186))):
        _line(d, [(x - 11 * u * -s * -1, m), (x + 11 * u * -s * -1, m)], 3 * u, c + (255,))
        _line(d, [(x + s * 2 * u, m - 9.5 * u), (x + s * 11.5 * u, m), (x + s * 2 * u, m + 9.5 * u)], 3 * u, c + (255,))
    _arc_arrow(d, 184 * u, m, 11.5 * u, 3 * u, INKY + (255,))
    # the address
    d.rounded_rectangle((226 * u, m - 26 * u, 2356 * u, m + 26 * u), radius=26 * u, fill=(237, 241, 248, 255))
    ix = 262 * u
    d.rounded_rectangle((ix - 9 * u, m - 3 * u, ix + 9 * u, m + 11 * u), radius=2.5 * u, fill=GREY + (255,))
    d.arc((ix - 6 * u, m - 13 * u, ix + 6 * u, m + 1 * u), 180, 360, fill=GREY + (255,), width=round(2.6 * u))
    d.text((292 * u, m + 0.5 * u), ADDRESS, font=font(round(27 * u)), fill=INKY + (255,), anchor='lm')
    sx = 2322 * u
    star = [(sx + (13 if i % 2 == 0 else 5.6) * u * math.sin(i * math.pi / 5), m - (13 if i % 2 == 0 else 5.6) * u * math.cos(i * math.pi / 5)) for i in range(11)]
    d.line(star, fill=GREY + (255,), width=round(2.2 * u), joint='curve')
    d.ellipse((2410 * u - 18 * u, m - 18 * u, 2410 * u + 18 * u, m + 18 * u), fill=(255, 176, 92, 255))
    d.text((2410 * u, m + 0.5 * u), 'P', font=font(round(23 * u), True), fill=(110, 52, 8, 255), anchor='mm')
    for q in (-9, 0, 9):
        d.ellipse((2488 * u - 2.8 * u, m + q * u - 2.8 * u, 2488 * u + 2.8 * u, m + q * u + 2.8 * u), fill=INKY + (255,))
    a = np.asarray(L.resize((size[0], round(h / SS)), Image.LANCZOS), np.float32) / 255
    a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
    _chrome[key] = a
    return a


def _pointer_layer(size, scale):
    """The arrow and its soft shadow, as a small RGBA tile, and where its tip is in it."""
    key = ('p', size, round(scale * 60))
    if key not in _chrome:
        u = size[0] / 2560 * SS
        pad = 26 * u
        s = 2.15 * u * round(scale * 60) / 60
        pts = [(0, 0), (0, 21.2), (4.9, 16.6), (8.2, 24.2), (11.9, 22.6), (8.7, 15.2), (15.2, 15.2)]
        p = [(pad + x * s, pad + y * s) for x, y in pts]
        W, H = round(pad * 2 + 17 * s), round(pad * 2 + 27 * s)
        sh = Image.new('L', (W, H), 0)
        ImageDraw.Draw(sh).polygon([(x + 3 * u, y + 7 * u) for x, y in p], fill=120)
        L = Image.merge('RGBA', (Image.new('L', (W, H), 8),) * 3 + (sh.filter(ImageFilter.GaussianBlur(5 * u)),))
        top = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(top)
        d.line(p + p[:2], fill=(255, 255, 255, 255), width=max(1, round(2.7 * s)), joint='curve')
        for x, y in p:
            q = 1.35 * s
            d.ellipse((x - q, y - q, x + q, y + q), fill=(255, 255, 255, 255))
        d.polygon(p, fill=(18, 19, 24, 255))
        L.alpha_composite(top)
        _chrome[key] = (L, pad)
    return _chrome[key]


def pointer(t):
    """Where the pointer's tip is on the 2560 x 1440 layout, and its size: it waits, sets off at 0.8, overshoots a little,
    settles on the X by 1.7 and presses at 2.0."""
    if t > 30:
        t -= DURATION
    idle = np.array((5.0 * math.sin(1.7 * t), 3.5 * math.sin(2.3 * t + 1.0) - 3.5 * math.sin(1.0)))
    a, b = np.array(REST), np.array((CROSS[0] + 6.0, CROSS[1] + 7.0))
    k = min(1.0, max(0.0, (t - 0.80) / 0.80))
    e = k ** 3 * (10 - 15 * k + 6 * k * k)                            # a hand's own way of getting somewhere
    j = min(1.0, max(0.0, (t - 1.50) / 0.28))
    j = j * j * (3 - 2 * j)
    over = np.array((-22.0, -9.0))
    p = a + idle * (1 - e) + (b + over - a) * e - over * j
    p = p + np.array((-0.30, -1.0)) * 118 * math.sin(math.pi * e) * (1 - 0.35 * e)
    press = smooth(1.90, 1.97, t) * (1 - smooth(2.0, 2.09, t))
    return p, 1.0 - 0.13 * press


def _paint_pointer(img, t, size, scale=1.0, alpha=1.0):
    p, s = pointer(t)
    s *= scale
    if s < 0.08 or alpha <= 0:
        return img
    L, pad = _pointer_layer(size, s)
    u = size[0] / 2560
    # the tile lands on whole pixels only at SS times the size, so the arrow moves smoothly
    x, y = p[0] * u * SS - pad, p[1] * u * SS - pad
    ix, iy = math.floor(x / SS), math.floor(y / SS)
    big = Image.new('RGBA', ((L.width // SS + 2) * SS, (L.height // SS + 2) * SS), (0, 0, 0, 0))
    big.paste(L, (round(x - ix * SS), round(y - iy * SS)))
    a = np.asarray(big.convert('RGBa').resize((big.width // SS, big.height // SS), Image.BOX), np.float32) / 255 * alpha
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(ix, 0), max(iy, 0), min(ix + a.shape[1], W), min(iy + a.shape[0], H)
    if x1 <= x0 or y1 <= y0:
        return img
    a = a[y0 - iy:y1 - iy, x0 - ix:x1 - ix]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., 3:]) + a[..., :3]
    return img


# ================================================================ the pictures

def _float(img, size):
    if img is None:
        return None
    if isinstance(img, Image.Image):
        img = np.asarray(img.convert('RGB'))
    a = np.asarray(img)[..., :3]
    a = a.astype(np.float32) / 255 if a.dtype == np.uint8 else a.astype(np.float32)
    if (a.shape[1], a.shape[0]) != tuple(size):
        a = np.asarray(Image.fromarray((a * 255 + 0.5).clip(0, 255).astype(np.uint8)).resize(size, Image.LANCZOS), np.float32) / 255
    return a


def grade(a):
    """The sunny world as a screen shows a picture book: a little more colour where there is little, a cleaner white."""
    y = a @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    sat = a.max(-1) - a.min(-1)
    k = (1.36 - 0.26 * sat)[..., None]
    a = y[..., None] + (a - y[..., None]) * k
    a = np.clip((a - 0.030) * 1.055, 0, 1)
    return a + 0.20 * a * (1 - a) * (2 * a - 1) * np.float32(1.0)


def page(day, t, size):
    """The whole window: the sunny frame with the browser over the top of it."""
    hover = smooth(1.60, 1.70, t) if t < 30 else 0.0
    press = smooth(1.90, 1.97, t) if t < 30 else 0.0
    c = chrome(size, hover, press)
    out = grade(day)
    n = c.shape[0]
    out[:n] = out[:n] * (1 - c[..., 3:]) + c[..., :3]
    return out


# ================================================================ swallowed

def _polar(size):
    if size not in _grid:
        u = size[0] / 2560
        x = np.arange(size[0], dtype=np.float32) + 0.5 - CROSS[0] * u
        y = np.arange(size[1], dtype=np.float32) + 0.5 - CROSS[1] * u
        r = np.sqrt(x[None] ** 2 + y[:, None] ** 2)
        far = math.hypot(size[0] - CROSS[0] * u, size[1] - CROSS[1] * u)
        _grid[size] = (r, np.arctan2(y[:, None], x[None]).astype(np.float32), far)
    return _grid[size]


def _pull(d, k):
    """How far out a ring of the page is at stage k (0..1) of the closing, for rings d (0 at the X, 1 at the far corner):
    what is near goes first, what is far is dragged after it, faster and faster."""
    lag = 0.46
    s = np.clip((k - lag * d ** 0.8) / (1 - lag), 0, 1)
    return d * (1 - s ** 1.55) * (1 - 0.34 * k * k)


def _half(a):
    H, W = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:H, :W]
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


class _Stack:
    """A picture and its halvings in one long list, so that every pixel can be fetched from the size that suits it."""

    def __init__(self, img, count=6):
        levels = [img]
        while len(levels) < count:
            levels.append(_half(levels[-1]))
        self.n = count
        self.W = np.array([q.shape[1] for q in levels], np.int32)
        self.H = np.array([q.shape[0] for q in levels], np.int32)
        self.at = np.r_[0, np.cumsum(self.W.astype(np.int64) * self.H)[:-1]].astype(np.int32)
        self.rows = np.concatenate([np.dstack([q, q[..., :1] * 0]).reshape(-1, 4) for q in levels]).astype(np.float32)

    def fetch(self, x, y, level):
        """Bilinear; x, y in pixels of the full picture with centres at .5; level a whole number for each."""
        s = np.float32(0.5) ** level.astype(np.float32)
        W, H = self.W[level], self.H[level]
        x, y = x * s - 0.5, y * s - 0.5
        x0 = np.clip(np.floor(x), 0, W - 2).astype(np.int32)
        y0 = np.clip(np.floor(y), 0, H - 2).astype(np.int32)
        fx, fy = np.clip(x - x0, 0, 1)[:, None], np.clip(y - y0, 0, 1)[:, None]
        i = self.at[level] + y0 * W + x0
        f = self.rows
        a = np.take(f, i, 0)
        a += (np.take(f, i + 1, 0) - a) * fx
        i += W
        b = np.take(f, i, 0)
        b += (np.take(f, i + 1, 0) - b) * fx
        a += (b - a) * fy
        return a[:, :3]


BAND = 96                                                          # rows done at a time, to keep the memory small


def _reach(k, size):
    """How far from the X the page still goes at stage k, in pixels."""
    return float(_pull(np.linspace(0, 1, 400), k).max()) * _polar(size)[2] + 3


def _swallow(stack, k, dk, turn, size, y0):
    """BAND rows from y0 down of the page at stage k of the closing: which pixels it covers, colour (premultiplied), cover.
    dk is how far off the next copy is: each pixel looks somewhere of its own in between, so that no copy has an edge."""
    r, th, far = _polar(size)
    H, W = r.shape
    u = W / 2560
    d = np.linspace(0, 1, 1200) ** 1.4
    out = np.maximum.accumulate(_pull(d, k) + d * 1e-5) * far
    reach = float(out[-1]) + 3
    cu, cv = CROSS[0] * u, CROSS[1] * u
    x1, y1 = min(W, int(cu + reach) + 2), min(H, y0 + BAND)
    pick = np.flatnonzero(r[y0:y1, :x1] < reach)
    rr, a = r[y0:y1, :x1].ravel()[pick], th[y0:y1, :x1].ravel()[pick]
    # everything that depends on the ring alone comes from tables, a pixel apart
    ring = np.arange(int(reach) + 3, dtype=np.float64)
    step_ = np.interp(ring, out, (_pull(d, k + dk / 2) - _pull(d, max(0.0, k - dk / 2))) * far)
    src_ = np.interp(ring, out, d, right=2.0)
    squeeze = np.interp(d, (d[1:] + d[:-1]) / 2, np.diff(d * far) / np.maximum(np.diff(out), 1e-3))
    tight_ = np.clip(np.interp(src_, d, squeeze), 1, 60)                     # how many of its pixels go into one here
    j = rr.astype(np.int32)
    f = rr - j.astype(np.float32)

    def table(v):
        v = v.astype(np.float32)
        return v[j] + (v[j + 1] - v[j]) * f

    grain = np.float32(52.9829189) * np.mod(np.float32(0.06711056) * (pick % x1) + np.float32(0.00583715) * (pick // x1 + y0), 1.0).astype(np.float32)
    grain = np.mod(grain + np.float32(turn), 1.0) - np.float32(0.5)
    near = np.clip(rr + grain * table(step_), 0, len(ring) - 2)
    j = near.astype(np.int32)
    f = near - j.astype(np.float32)
    src, tight = table(np.minimum(src_, 1.02)), table(tight_)
    # pleats: the cloth is gathered as it goes down, more the nearer the hole and the later
    near = np.clip(1 - rr / np.float32(reach + 1), 0, 1)
    gather = np.float32(min(1.0, k * 2.4))
    near = near.astype(np.float32)
    fold = (np.sin(a * 11 + 0.9 * np.sin(a * 4 + 1.0) + np.float32(2.6 * k)) + np.float32(0.55) * np.sin(a * 23 + np.float32(2.0 - 3.0 * k))) * gather * (0.25 + 0.75 * near)
    ang = a - (np.float32(0.75 * k * k) * (0.25 + near) + np.float32(0.030) * fold)   # and it turns a little, like water in a drain
    R = src * np.float32(far)
    x, y = np.float32(cu) + R * np.cos(ang), np.float32(cv) + R * np.sin(ang)
    e = 0.8 * tight
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    cover = np.clip((edge + e) / (2 * e), 0, 1) * (src < 1.01)
    keep = np.flatnonzero(cover > 0)
    level = np.clip(np.rint(np.log2(tight[keep]) * 0.80), 0, stack.n - 1).astype(np.int32)
    col = stack.fetch(x[keep], y[keep], level)
    rr, near, fold, edge, e, c = rr[keep], near[keep], fold[keep], edge[keep], e[keep], cover[keep]
    shade = 1 + np.float32(0.17) * fold - np.float32(0.10) * gather * near      # light and shade in the folds
    hot = 1 + np.float32(1.9) * np.exp(-rr / np.float32(150 * u * (0.35 + k))) * gather   # squeezed light is brighter
    rim = np.exp(-np.maximum(edge, 0) / (3.0 * e)) * gather * np.float32(0.30) * near ** np.float32(0.3)
    col = (col * (shade * hot)[:, None] + rim[:, None] * np.array((1.0, 0.95, 0.84), np.float32)) * c[:, None]
    pick = pick[keep]
    return (pick // x1 + y0) * W + pick % x1, col, c


def _spread(a, size, radius):
    """A wide soft blur, done small."""
    s = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((320, 180), Image.BOX).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(s.resize(size, Image.BICUBIC), np.float32) / 255


def swallow(win, night, t, size):
    """The window going into the X, over the night that was behind it all the time."""
    H, W = night.shape[:2]
    u = W / 2560
    stack = _Stack(win)
    span = GONE - CLICK
    stage = lambda q: min(1.0, max(0.0, (q - CLICK) / (span * 0.965)))
    # an open shutter: enough copies that none shows by itself
    d = np.linspace(0, 1, 200)
    go = np.abs(_pull(d, stage(t + 1 / 240)) - _pull(d, stage(t - 1 / 240))).max() * _polar(size)[2]
    n = int(np.clip(math.ceil(go / (9 * u)), 3, 18))
    col, cover = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    dk = stage(t + 0.5 / 120 / n) - stage(t - 0.5 / 120 / n)
    jobs = [(q, 0.618034 * i, y) for i, q in enumerate(stage(t + ((i + 0.5) / n - 0.5) / 120) for i in range(n)) for y in range(0, min(H, int(CROSS[1] * u + _reach(q, size)) + 2), BAND)]
    with ThreadPoolExecutor(4) as pool:
        for at, c, a in pool.map(lambda job: _swallow(stack, job[0], dk, job[1], size, job[2]), jobs):
            col.reshape(-1, 3)[at] += c / n
            cover.reshape(-1)[at] += a / n
    k = (t - CLICK) / span
    # the sunshine that still falls out of it on the rain and the road
    glow = _spread(col, size, 16) * 0.62 + _spread(col, size, 42) * 0.55
    under = night * (1 + 1.6 * glow) + glow * np.array((0.34, 0.31, 0.24), np.float32)
    shadow = _spread(np.repeat(np.roll(cover, (round(26 * u), round(20 * u)), (0, 1))[..., None], 3, 2), size, 3.0)
    under = under * (1 - 0.45 * shadow * (1 - k))
    out = under * (1 - cover[..., None]) + col
    # the last of the daylight in the hole
    r = _polar(size)[0]
    b = smooth(0.30, 0.86, k) * (1 - smooth(0.93, 1.0, k))
    s = (30 * (1 - k) + 4.5) * u
    spark = (1.5 * np.exp(-(r / s) ** 2) + 0.55 * np.exp(-r / (s * 3.2)) + 0.10 * np.exp(-r / (s * 14))) * b
    return out + spark[..., None] * np.array((1.0, 0.93, 0.76), np.float32)


# ================================================================

def compose(day, night, t, size):
    """The finished frame at film time t."""
    pil = isinstance(day if day is not None else night, Image.Image)
    size = (int(size[0]), int(size[1]))
    if not needs_day(t):
        out = _float(night, size)
    elif t < CLICK or t >= LOOP:
        out = _paint_pointer(page(_float(day, size), t, size), t, size)
    else:
        out = swallow(page(_float(day, size), t, size), _float(night, size), t, size)
        k = (t - CLICK) / (GONE - CLICK)
        out = _paint_pointer(out, t, size, 1 - smooth(0.45, 0.90, k), 1 - smooth(0.80, 0.90, k))
    out = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(out) if pil else out


if __name__ == '__main__':
    import sys
    import time
    # python tab.py <pictures folder> <suffix> <out folder> t t t ...
    src, tag, dst = sys.argv[1:4]
    for q in sys.argv[4:]:
        t = float(q)
        get = lambda k, need: Image.open('%s/%05.2f%s%s.jpg' % (src, t, k, tag)) if need else None
        d, n = get('d', needs_day(t)), get('n', needs_night(t))
        a = time.time()
        im = compose(d, n, t, (d or n).size)
        print(q, '%.2f s' % (time.time() - a))
        im.save('%s/tab_%05.2f.jpg' % (dst, t), quality=92)
