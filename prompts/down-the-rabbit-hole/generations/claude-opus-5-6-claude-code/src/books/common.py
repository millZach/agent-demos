"""Shared drawing helpers (numpy, cv2, PIL). Runs under /root/tools/py/bin/python."""
import numpy as np, cv2, os, zlib
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(int(os.environ.get("CVT", "1")))
TEX = '/root/work/alice/tex'
OUT = TEX + '/books'
F = OUT + '/fonts/'
_fc = {}


def font(name, size):
    k = (name, int(max(4, size)))
    if k not in _fc: _fc[k] = ImageFont.truetype(F + name + '.ttf', k[1])
    return _fc[k]


def seed(*a): return zlib.crc32(repr(a).encode())


def noise(h, w, s, rng, sx=None):
    """smooth noise 0 mean, about unit range; s = feature size in px (sx = horizontal size)"""
    sx = sx or s
    gh, gw = int(h / s) + 4, int(w / sx) + 4
    g = rng.random((gh, gw), dtype=np.float32) * 2 - 1
    big = cv2.resize(g, (int(gw * sx) + 1, int(gh * s) + 1), interpolation=cv2.INTER_CUBIC)
    oy, ox = int(s * (1 + rng.random() * .9)), int(sx * (1 + rng.random() * .9))
    oy = min(oy, big.shape[0] - h); ox = min(ox, big.shape[1] - w)
    return big[oy:oy + h, ox:ox + w]


def fbm(h, w, s, rng, oct=4, sx=None, gain=.5):
    t = np.zeros((h, w), np.float32); a = 1.; tot = 0
    sx = sx or s
    for i in range(oct):
        t += a * noise(h, w, max(s, 1.01), rng, max(sx, 1.01)); tot += a; a *= gain; s /= 2; sx /= 2
        if s < 1.2 and sx < 1.2: break
    return t / tot


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, m):
    if m.ndim == 2 and a.ndim == 3: m = m[..., None]
    return a * (1 - m) + b * m


_tc = {}


def surf(path, h, w, rng, scale=1.0, gray=True):
    """random crop of a CC0 surface, centred on zero (gray) or as colour 0..1"""
    if (path, scale) not in _tc:
        im = cv2.imread(f'{TEX}/{path}', cv2.IMREAD_COLOR)
        im = im[..., ::-1].astype(np.float32) / 255
        if scale != 1: im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        _tc[(path, scale)] = im
    im = _tc[(path, scale)]
    H, W = im.shape[:2]
    y, x = rng.integers(H), rng.integers(W)
    c = im[np.arange(y, y + h) % H][:, np.arange(x, x + w) % W]
    if not gray: return c
    c = c.mean(2); return (c - c.mean()) / (c.std() + 1e-4)


def warp(im, dx, dy):
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(im.astype(np.float32), xx + dx.astype(np.float32), yy + dy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def rgb(*c): return np.array(c, np.float32) / 255


def save(path, a, q=None):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    if a.ndim == 3: a = a[..., ::-1]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    t = path + '.tmp' + os.path.splitext(path)[1]
    cv2.imwrite(t, a, [cv2.IMWRITE_PNG_COMPRESSION, 3] if path.endswith('png') else [cv2.IMWRITE_JPEG_QUALITY, q or 93]); os.replace(t, path)


def text_w(s, f, track=0): return f.getlength(s) + track * max(0, len(s) - 1)


def draw_text(d, cx, y, s, f, fill=255, track=0, anchor='m'):
    """baseline text, tracked"""
    w = text_w(s, f, track); x = cx - w / 2 if anchor == 'm' else cx if anchor == 'l' else cx - w
    if not track: d.text((x, y), s, font=f, fill=fill, anchor='ls'); return
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor='ls'); x += f.getlength(ch) + track


def capfit(name, h):
    """font whose capitals are h px tall"""
    f = font(name, 200); b = f.getbbox('H', anchor='ls'); return font(name, round(200 * h / max(1, -b[1])))
