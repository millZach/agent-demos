"""The two other deck graphics, one per look, in the style of the first (textures_build.py): flat shapes under light wear. Original designs.
usage: python deck_graphics.py <tex-dir>   writes deck_graphic_B.jpg (a lamp over a dark desk) and deck_graphic_C.jpg (a chequerboard through a fisheye)"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, S = 512, 1696, 3


def wear(im, seed, keep=0.95):
    """Fine mottling and a few scratches along the board, as on the first deck."""
    r = np.random.default_rng(seed)
    a = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    n = np.asarray(Image.fromarray((r.random((H // 16, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    a *= (1 - 0.05 * n)[..., None]
    for _ in range(90):
        x, y, l = int(r.integers(0, W)), int(r.integers(0, H)), int(r.integers(20, 190))
        a[y:y + l, x] = a[y:y + l, x] * 0.8 + np.array([0.85, 0.78, 0.66]) * 0.2 * r.random() * 1.6
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def lamp():
    navy, teal, amber, cream, deep = "#14203f", "#1d5a58", "#f2a541", "#f3e3bd", "#0d1530"
    im = Image.new("RGB", (W * S, H * S), navy); d = ImageDraw.Draw(im)
    p = lambda q: [(x * S, y * S) for x, y in q]
    # the cone of light, in three flat steps, from the shade down to the desk
    for k, c in ((1.0, "#23305a"), (0.74, "#4a3f55"), (0.46, "#8a6440")):
        d.polygon(p([(256 - 46 * k, 690), (256 + 46 * k, 690), (256 + 300 * k, 1250), (256 - 300 * k, 1250)]), fill=c)
    # the desk: bands of boards
    for i, c in enumerate((teal, deep, "#b8452f", deep, amber)):
        d.rectangle([0, (1250 + i * 46) * S, W * S, (1250 + i * 46 + 34) * S], fill=c)
    d.rectangle([0, 1480 * S, W * S, H * S], fill=navy)
    # the shade and its arm
    # (it hangs between the trucks, which cover the board from about 330 to 560 and from 1150 to 1380)
    d.line(p([(256, 120), (256, 590)]), fill=cream, width=13 * S)
    d.pieslice([118 * S, 566 * S, 394 * S, 842 * S], 180, 360, fill=amber)
    d.rectangle([118 * S, 694 * S, 394 * S, 714 * S], fill=cream)
    d.ellipse([222 * S, 700 * S, 290 * S, 768 * S], fill=cream)
    # dust in the light
    r = np.random.default_rng(5)
    for _ in range(46):
        t = r.random() ** 0.7; y = 780 + t * 440; half = (46 + (y - 690) / 560 * 254) * 0.82; x = 256 + (r.random() * 2 - 1) * half; q = 2 + r.random() * 7
        d.ellipse([(x - q) * S, (y - q) * S, (x + q) * S, (y + q) * S], fill=cream if r.random() > 0.35 else amber)
    return wear(im, 11)


def fisheye():
    ink, paper, red = np.array([24, 24, 27]), np.array([232, 228, 218]), np.array([206, 52, 38])
    w, h = W * 2, H * 2
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (x - w / 2) / (w / 2); y = (y - h / 2) / (w / 2)
    out = np.broadcast_to(ink, (h, w, 3)).astype(np.float32).copy()
    r = np.hypot(x, y * 0.62)
    lens = r < 0.93
    bulge = np.tan(np.clip(r, 0, 0.93) * 1.42) / np.maximum(r, 1e-4) * 0.36
    u, v = x * bulge, y * bulge * 0.62
    size = 0.235
    check = ((np.floor(u / size + 0.5) + np.floor(v / size + 0.5)) % 2) == 0
    out[lens & check] = paper
    out[(r >= 0.93) & (r < 0.965)] = paper
    c = ((np.abs(u) < size / 2) & (np.abs(v) < size / 2)) & lens
    out[c] = red
    im = Image.fromarray(out.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)); d = ImageDraw.Draw(im)
    # corner marks and the recording light of a viewfinder
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = w / 2 + sx * 150 * 2, h / 2 + sy * 700 * 2
            d.line([(cx - sx * 110, cy), (cx, cy), (cx, cy - sy * 110)], fill=tuple(paper), width=22, joint="curve")
    d.ellipse([w / 2 - 40, h / 2 - 1400 - 40, w / 2 + 40, h / 2 - 1400 + 40], fill=tuple(red))
    return wear(im.resize((W * S, H * S), Image.LANCZOS), 23)


out = sys.argv[1]
lamp().save(out + "/deck_graphic_B.jpg", quality=92)
fisheye().save(out + "/deck_graphic_C.jpg", quality=92)
