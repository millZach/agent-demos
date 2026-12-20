"""The six decks earned by doing goals, in the style of the other three: flat shapes under light wear, 512 by 1696, nose at the top. Original designs.
usage: python deck_prizes.py <tex-dir> [name ...]   writes deck_pencil, deck_coffee, deck_plane, deck_tape, deck_cat, deck_xray .jpg
The trucks cover the board from about 330 to 560 and from 1150 to 1380, so what matters is drawn between and outside them."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H, S = 512, 1696, 3


def wear(im, seed, much=1.0):
    r = np.random.default_rng(seed)
    a = np.asarray(im.convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    n = np.asarray(Image.fromarray((r.random((H // 16, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    a *= (1 - 0.05 * n)[..., None]
    for _ in range(int(90 * much)):
        x, y, l = int(r.integers(0, W)), int(r.integers(0, H)), int(r.integers(20, 190))
        a[y:y + l, x] = a[y:y + l, x] * 0.8 + np.array([0.85, 0.78, 0.66]) * 0.2 * r.random() * 1.6
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def canvas(colour):
    im = Image.new("RGB", (W * S, H * S), colour)
    return im, ImageDraw.Draw(im)


def p(q):
    return [(x * S, y * S) for x, y in q]


def curve(pts, n=40, closed=False):
    """A smooth line through the points (Catmull-Rom)."""
    pts = [np.array(q, float) for q in pts]
    m = len(pts); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (pts[(i + k) % m] if closed else pts[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out if closed else out + [tuple(pts[-1])]


def stroke(d, pts, colour, width):
    """A line with round ends and joins."""
    q = np.array(p(pts), float); w = width * S
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))] if len(q) > 1 else np.zeros(1)
    if far[-1] > 0: q = np.c_[[np.interp(np.linspace(0, far[-1], int(far[-1] / max(1.5, w / 40)) + 2), far, q[:, k]) for k in (0, 1)]].T
    for x, y in q:  # discs close together: a wide line from PIL frays on a bend
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=colour)


def pencil():
    """The whole board is one pencil: the point at the nose, the rubber at the tail."""
    teal, wood, wood2, lead = "#1d5a58", "#eac48e", "#d9a868", "#2a2b33"
    im, d = canvas(teal)
    # shavings drifting beside the point
    L, R = 56, 456
    faces = [(L, 148, "#d98a1c"), (148, 364, "#f4b02e"), (364, R, "#c87714")]
    for x0, x1, c in faces:
        d.rectangle([x0 * S, 560 * S, x1 * S, 1392 * S], fill=c)
    d.rectangle([168 * S, 560 * S, 186 * S, 1392 * S], fill="#ffcf63")
    # the sharpened cone, with the scalloped edge where the paint stops
    edge = lambda x: 600 - 46 * abs(math.sin(math.pi * {0: (x - L) / (148 - L), 1: (x - 148) / 216, 2: (x - 364) / (R - 364)}[0 if x < 148 else 1 if x < 364 else 2])) ** 0.8
    rim = [(x, edge(x)) for x in np.linspace(L + 0.01, R - 0.01, 300)]
    d.polygon(p([(256, 60), *rim[::-1]]), fill=wood)
    d.polygon(p([(256, 60), *[q for q in rim if q[0] > 330][::-1]]), fill=wood2)
    r = np.random.default_rng(4)
    for _ in range(26):  # grain
        x = r.uniform(L + 14, R - 14); y1 = edge(x) - r.uniform(14, 60); t = r.uniform(0.25, 0.6); f = lambda y: 256 + (x - 256) * (y - 60) / (edge(x) - 60)
        y0 = y1 - 300 * t
        if y0 > 240: d.line(p([(f(y0), y0), (f(y1), y1)]), fill="#c99759", width=int(2.2 * S))
    k = 0.30; d.polygon(p([(256, 60), (256 + (R - 256) * k * 1.0, 60 + 540 * k), (256 + 22, 60 + 540 * k - 14), (256 - 26, 60 + 540 * k + 6), (256 - (256 - L) * k, 60 + 540 * k)]), fill=lead)
    d.polygon(p([(256, 60), (256 - 10, 60 + 120), (256 - 30, 60 + 138)]), fill="#5a5d6c")
    d.ellipse([249 * S, 55 * S, 263 * S, 70 * S], fill=lead)
    # the ferrule and the rubber
    for i, c in enumerate(("#b9c2c4", "#7f8a8e", "#dfe6e6", "#7f8a8e", "#b9c2c4", "#7f8a8e", "#dfe6e6", "#9aa5a8")):
        d.rectangle([(L - 4) * S, (1392 + i * 17) * S, (R + 4) * S, (1392 + i * 17 + 17) * S], fill=c)
    d.rounded_rectangle([(L + 6) * S, 1500 * S, (R - 6) * S, 1652 * S], radius=64 * S, fill="#e8737a"); d.rectangle([(L + 6) * S, 1528 * S, (R - 6) * S, 1560 * S], fill="#e8737a")
    d.rectangle([(L + 30) * S, 1528 * S, (L + 62) * S, 1600 * S], fill="#f49aa0")
    for i in range(8):
        d.rectangle([(L - 4) * S, (1392 + i * 17) * S, (R + 4) * S, (1392 + i * 17 + 2) * S], fill="#5f6a6e")
    # foil stamp on the barrel, between the trucks: two bars and the hardness
    foil = "#173f4b"
    for y, h in ((690, 12), (712, 5), (1080, 5), (1094, 12)):
        d.rectangle([L * S, y * S, R * S, (y + h) * S], fill=foil)
    # 2B, drawn as strokes along the barrel
    stroke(d, curve([(184, 812), (256, 762), (328, 818), (266, 880), (184, 922)]), foil, 30); stroke(d, [(184, 922), (330, 922)], foil, 30)
    stroke(d, [(186, 962), (186, 1058)], foil, 26); stroke(d, curve([(186, 962), (300, 966), (300, 1004), (186, 1008)]), foil, 26); stroke(d, curve([(186, 1008), (334, 1010), (332, 1056), (186, 1058)]), foil, 26)
    # curls of wood
    for cx, cy, s, a in ((58, 250, 1, 0.3), (452, 180, 1.2, 2.4), (432, 420, 0.8, 4.0), (70, 470, 0.7, 1.2)):
        arc = [(cx + s * (8 + 7 * t) * math.cos(a + t), cy + s * (8 + 7 * t) * math.sin(a + t)) for t in np.linspace(0, 5.0, 50)]
        stroke(d, arc, wood, 11 * s); stroke(d, [(x + 2, y + 3) for x, y in arc], "#f4b02e", 3.4 * s)
    return wear(im, 31)


def coffee():
    """A desk seen from above: a full cup, and the rings of all the ones before it."""
    paper = "#efe3c8"
    im, d = canvas(paper)
    for y in range(40, H, 44):  # ruled paper
        d.line(p([(0, y), (W, y)]), fill="#cfd6cf", width=2 * S)
    d.line(p([(92, 0), (92, H)]), fill="#e2a08c", width=3 * S)
    r = np.random.default_rng(12)

    def ring(cx, cy, rad, dark, gap):
        lay = Image.new("L", im.size, 0); e = ImageDraw.Draw(lay)
        th = np.linspace(0, 2 * math.pi, 420); n1, n2 = r.uniform(0, 6.28, 2)
        w = 7 + 5 * np.sin(th + n1) + 3 * np.sin(3 * th + n2) + r.normal(0, 0.5, th.size)
        out = [(cx + (rad + max(1.5, v) / 2) * math.cos(t), cy + (rad + max(1.5, v) / 2) * math.sin(t)) for t, v in zip(th, w)]
        inn = [(cx + (rad - max(1.5, v) / 2) * math.cos(t), cy + (rad - max(1.5, v) / 2) * math.sin(t)) for t, v in zip(th, w)]
        e.polygon(p(out), fill=int(255 * dark)); e.pieslice([(cx - rad - 20) * S, (cy - rad - 20) * S, (cx + rad + 20) * S, (cy + rad + 20) * S], gap, gap + 16, fill=0)
        e.polygon(p(inn), fill=int(255 * dark * 0.16))  # the gap is in the ring, not in the faint stain inside it
        for _ in range(7):
            a = r.uniform(0, 6.28); q = rad + r.uniform(16, 60); s = r.uniform(2, 8)
            e.ellipse([(cx + q * math.cos(a) - s) * S, (cy + q * math.sin(a) - s) * S, (cx + q * math.cos(a) + s) * S, (cy + q * math.sin(a) + s) * S], fill=int(255 * dark))
        tint = Image.new("RGB", im.size, "#7a4520")
        im.paste(ImageChops.multiply(im, Image.blend(Image.new("RGB", im.size, "white"), tint, 0.95)), (0, 0), lay)

    for a in ((148, 214, 108, 0.62, 30), (352, 340, 118, 0.5, 200), (196, 1286, 128, 0.6, 290), (372, 1428, 100, 0.72, 120), (150, 1560, 92, 0.42, 10), (330, 120, 84, 0.34, 80)):
        ring(*a)
    d = ImageDraw.Draw(im)
    c = lambda x, y, q, f: d.ellipse([(x - q) * S, (y - q) * S, (x + q) * S, (y + q) * S], fill=f)
    # the cup, between the trucks
    cx, cy = 248, 856
    c(cx + 16, cy + 22, 214, "#c9b48c")                                           # its shadow on the paper
    d.rounded_rectangle([(cx + 120) * S, (cy - 42) * S, (cx + 262) * S, (cy + 42) * S], radius=40 * S, fill="#b8372b")  # handle
    d.rounded_rectangle([(cx + 180) * S, (cy - 16) * S, (cx + 234) * S, (cy + 16) * S], radius=15 * S, fill="#c9b48c")
    c(cx, cy, 206, "#d4483a"); c(cx, cy, 184, "#f6ecd8"); c(cx, cy, 172, "#4a2716"); c(cx, cy, 160, "#6b3a1f")
    # milk, stirred once
    for k, f in ((0, "#b98252"), (1, "#e8cda2")):
        for side in (0, math.pi):
            t = np.linspace(0.25, 1.0, 60); q = [(cx + 140 * v * math.cos(side + v * 5.2), cy + 140 * v * math.sin(side + v * 5.2)) for v in t]
            for (x, y), v in zip(q, t):
                c(x, y, (26 if k == 0 else 14) * math.sin(math.pi * min(1, (1.05 - v) * 1.35)) ** 0.8 + 1, f)
    d.arc([(cx - 148) * S, (cy - 148) * S, (cx + 148) * S, (cy + 148) * S], 200, 250, fill="#a06a42", width=9 * S)
    return wear(im, 37, 0.7)


def plane():
    """A paper plane off the end of its own looping flight."""
    sky, deep, white, cold, red = "#2f7fb8", "#23649a", "#f6f1e4", "#c5d4dc", "#e2503a"
    im, d = canvas(sky)
    # bands of cloud: flat, cut paper
    r = np.random.default_rng(3)
    for y, c, n in ((1250, "#3d8fc6", 4), (1380, "#62a8d6", 5), (1500, "#9ccbe6", 5), (1600, white, 6)):
        for i in range(n + 1):
            x = i * W / n + r.uniform(-20, 20); q = r.uniform(58, 92)
            d.ellipse([(x - q) * S, (y - q * 0.8) * S, (x + q) * S, (y + q) * S], fill=c)
        d.rectangle([0, (y + 18) * S, W * S, H * S], fill=c)
    # the flight: a dashed line with one loop, from the clouds up to the plane
    path = curve([(96, 1490), (150, 1300), (330, 1130), (430, 960), (330, 820), (190, 880), (214, 1020), (352, 980), (410, 800), (330, 640), (214, 560), (200, 470)], 80)
    seg = np.array(path); ln = np.r_[0, np.cumsum(np.hypot(*np.diff(seg, axis=0).T))]
    for a in np.arange(0, ln[-1] - 26, 46):
        q = [tuple((np.interp(v, ln, seg[:, 0]), np.interp(v, ln, seg[:, 1]))) for v in np.linspace(a, a + 25, 8)]
        stroke(d, q, white, 9)
    # the plane, nose up and to the right
    at = lambda u, v, s=1.5, a=-0.42: (238 + s * (u * math.cos(a) - v * math.sin(a)), 262 + s * (u * math.sin(a) + v * math.cos(a)))
    nose, left, right, tail, keel, fold = (0, -150), (-124, 96), (124, 96), (0, 60), (0, 122), (-26, 74)
    d.polygon(p([at(x + 14, y + 22) for x, y in (nose, left, fold, keel, (26, 74), right)]), fill=deep)
    d.polygon(p([at(*q) for q in (nose, left, fold)]), fill=white)
    d.polygon(p([at(*q) for q in (nose, right, (26, 74))]), fill=white)
    d.polygon(p([at(*q) for q in (nose, fold, keel)]), fill=cold)
    d.polygon(p([at(*q) for q in (nose, (26, 74), keel)]), fill="#93abb8")
    d.polygon(p([at(*q) for q in ((-74, -2 + 0), (-95, 39), (-12, 22 + 8), (-9, -22))]), fill=red)
    d.polygon(p([at(*q) for q in ((74, -2 + 0), (95, 39), (12, 22 + 8), (9, -22))]), fill=red)
    return wear(im, 41)


def tape():
    """A cassette with its tape pulled out and tangled down the board."""
    bg, shell, label, ink, brown = "#f0b23c", "#22252e", "#f6ecd8", "#22252e", "#5c2c22"
    im, d = canvas(bg)
    r = np.random.default_rng(8)
    for i in range(0, 15):  # rays behind it
        a0 = i * 2 * math.pi / 15
        d.polygon(p([(256, 840), (256 + 1400 * math.cos(a0), 840 + 1400 * math.sin(a0)), (256 + 1400 * math.cos(a0 + 0.2), 840 + 1400 * math.sin(a0 + 0.2))]), fill="#f5c45c")
    loops = [[(150, 1000), (60, 1180), (200, 1300), (420, 1200), (440, 1400), (250, 1450), (90, 1380), (120, 1560), (330, 1600), (470, 1530), (520, 1660)],
             [(360, 1000), (450, 1120), (300, 1240), (120, 1230), (60, 1440), (230, 1530), (400, 1480), (380, 1640), (200, 1700)],
             [(150, 690), (60, 560), (180, 430), (380, 480), (450, 330), (290, 240), (110, 320), (70, 160), (250, 90), (440, 150), (520, 40)]]
    for q in loops:
        line = curve(q, 60)
        stroke(d, [(x + 5, y + 8) for x, y in line], "#c98a1e", 15); stroke(d, line, brown, 15); stroke(d, [(x - 3, y - 3) for x, y in line], "#8f5244", 3.5)
    # the cassette stands upright between the trucks
    x0, y0, x1, y1 = 66, 620, 446, 1066
    box = lambda a, b, c, e, q, f: d.rounded_rectangle([a * S, b * S, c * S, e * S], radius=q * S, fill=f)
    box(x0 + 10, y0 + 16, x1 + 10, y1 + 16, 26, "#c98a1e"); box(x0, y0, x1, y1, 26, shell)
    box(x0 + 34, y0 + 34, x1 - 80, y1 - 34, 14, label)
    for k, f in enumerate(("#d4483a", "#e87a35", "#2b8a86")):
        d.rectangle([(x0 + 238 + k * 20) * S, (y0 + 34) * S, (x0 + 252 + k * 20) * S, (y1 - 34) * S], fill=f)
    box(x0 + 112, y0 + 104, x0 + 214, y1 - 104, 46, shell)  # the window, and a reel at each end
    for cy in (y0 + 152, y1 - 152):
        cx = x0 + 163; c = lambda q, f: d.ellipse([(cx - q) * S, (cy - q) * S, (cx + q) * S, (cy + q) * S], fill=f)
        c(40, label); c(27, shell)
        for i in range(6):
            a = i * math.pi / 3; stroke(d, [(cx + 18 * math.cos(a), cy + 18 * math.sin(a)), (cx + 30 * math.cos(a), cy + 30 * math.sin(a))], label, 8)
    d.rectangle([(x0 + 138) * S, (y0 + 206) * S, (x0 + 188) * S, (y1 - 206) * S], fill=brown)
    d.polygon(p([(x1 - 62, y0 + 92), (x1, y0 + 70), (x1, y1 - 70), (x1 - 62, y1 - 92)]), fill="#3a3e4a")
    for cy in (y0 + 130, 843, y1 - 130):
        d.ellipse([(x1 - 40) * S, (cy - 12) * S, (x1 - 16) * S, (cy + 12) * S], fill=bg)
    for a, b in ((x0 + 18, y0 + 18), (x0 + 18, y1 - 18), (x1 - 18, y0 + 18), (x1 - 18, y1 - 18)):
        d.ellipse([(a - 7) * S, (b - 7) * S, (a + 7) * S, (b + 7) * S], fill="#6a7080")
    for k in range(3):  # what is on it, in somebody's handwriting
        pts = [(x0 + 60 + k * 18 + 4 * math.sin(t * 1.9 + k), y0 + 60 + t * 9.2) for t in np.linspace(0, 34 - k * 7, 200)]
        stroke(d, pts, ink, 4)
    return wear(im, 43)


def cat():
    """A cat stretched out along the board, one paw on a pen it is about to push off the desk."""
    bg, stripe, fur, fur2, pink, eye = "#e2573b", "#ea6c4f", "#1e1d26", "#33323f", "#f2a39a", "#f7d547"
    im, d = canvas(bg)
    for y in range(-W, H, 92):  # a blanket under it
        d.polygon(p([(0, y), (W, y + 190), (W, y + 230), (0, y + 40)]), fill=stripe)
    body = curve([(140, 560), (112, 720), (96, 900), (84, 1080), (106, 1240), (190, 1330), (320, 1330), (404, 1236), (420, 1070), (404, 900), (392, 720), (372, 560), (256, 500)], 40, True)
    d.polygon([(x + 12 * S, y + 16 * S) for x, y in p(body)], fill="#b03c26")
    # tail, round the end of the board
    tail = curve([(300, 1290), (420, 1390), (430, 1540), (300, 1612), (160, 1570), (130, 1470)], 60)
    stroke(d, [(x + 10, y + 14) for x, y in tail], "#b03c26", 50); stroke(d, tail, fur, 50)
    for i in (150, 190, 230, 270):
        a, b = np.array(tail[i]), np.array(tail[i + 6]); n = (b - a) / np.linalg.norm(b - a); n = np.array([-n[1], n[0]])
        stroke(d, [tuple(a - n * 19), tuple(a + n * 19)], fur2, 13)
    # front legs reach for the nose of the board
    for q, w in (([(200, 560), (150, 420), (128, 240), (150, 130)], 66), ([(316, 560), (372, 430), (392, 300), (380, 210)], 66)):
        leg = curve(q, 40); stroke(d, [(x + 10, y + 14) for x, y in leg], "#b03c26", w); stroke(d, leg, fur, w)
        x, y = leg[-1]
        for k in (-1, 0, 1):
            d.ellipse([(x + k * 21 - 8) * S, (y - 25) * S, (x + k * 21 + 8) * S, (y - 5) * S], fill=pink)
        d.ellipse([(x - 17) * S, (y - 2) * S, (x + 17) * S, (y + 24) * S], fill=pink)
    d.polygon(p(body), fill=fur)
    for y, w in ((800, 120), (880, 140), (960, 150), (1040, 150), (1120, 140)):  # stripes across the back
        for s in (-1, 1):
            d.polygon(p([(252 + s * (w + 8), y - 16), (252 + s * (w + 4), y + 20), (252 + s * (w - 92), y + 12)]), fill=fur2)
    # back paws tucked at the sides
    for s in (-1, 1):
        x = 252 + s * 150; d.ellipse([(x - 44) * S, 1170 * S, (x + 44) * S, 1300 * S], fill=fur)
    # the head, between the trucks, looking at you
    hx, hy = 256, 640
    for s in (-1, 1):
        d.polygon(p([(hx + s * 148, hy - 168), (hx + s * 148, hy - 10), (hx + s * 34, hy - 112)]), fill=fur)
        d.polygon(p([(hx + s * 130, hy - 132), (hx + s * 130, hy - 46), (hx + s * 66, hy - 100)]), fill=pink)
    d.ellipse([(hx - 160) * S, (hy - 124) * S, (hx + 160) * S, (hy + 136) * S], fill=fur)
    for s in (-1, 1):
        ex, ey = hx + s * 70, hy - 4
        d.ellipse([(ex - 46) * S, (ey - 40) * S, (ex + 46) * S, (ey + 40) * S], fill=eye)
        d.ellipse([(ex - 13 + s * -4) * S, (ey - 37) * S, (ex + 13 + s * -4) * S, (ey + 37) * S], fill=fur)
        d.ellipse([(ex + 8) * S, (ey - 26) * S, (ex + 22) * S, (ey - 12) * S], fill="#fff8e0")
        for k in (-1, 0, 1):
            stroke(d, [(hx + s * 78, hy + 66 + k * 9), (hx + s * 206, hy + 58 + k * 27)], "#f6ecd8", 4)
    d.polygon(p([(hx - 18, hy + 42), (hx + 18, hy + 42), (hx, hy + 62)]), fill=pink)
    stroke(d, curve([(hx - 40, hy + 80), (hx - 20, hy + 90), (hx, hy + 64), (hx + 20, hy + 90), (hx + 40, hy + 80)]), pink, 6)
    for x, l in ((hx, 54), (hx - 30, 38), (hx + 30, 38)):
        d.polygon(p([(x - 8, hy - 122), (x + 8, hy - 122), (x, hy - 122 + l)]), fill=fur2)
    # the pen, already on its way
    a, b = np.array([214, 92.0]), np.array([452, 66.0]); stroke(d, [tuple(a + (8, 14)), tuple(b + (8, 14))], "#b03c26", 26); stroke(d, [tuple(a), tuple(b)], "#f6ecd8", 26); stroke(d, [tuple(a + (b - a) * 0.62), tuple(b)], "#2b8a86", 26)
    d.polygon(p([(204, 80), (206, 106), (168, 97)]), fill="#1e1d26")
    return wear(im, 47)


def xray():
    """An X-ray of the hand that rides it: two fingers down, the rest curled, a board under them."""
    w, h = W * 2, H * 2; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / 2
    bone = np.zeros((h, w), np.float32); flesh = np.zeros((h, w), np.float32)

    def cap(a, b, ra, rb):
        """Distance to a tapering rod."""
        a, b = np.array(a, np.float32), np.array(b, np.float32); ab = b - a
        t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        return np.hypot(xx - a[0] - ab[0] * t, yy - a[1] - ab[1] * t) - (ra + (rb - ra) * t), t

    def add(layer, v):
        np.maximum(layer, v, out=layer)

    def long_bone(a, b, r):
        """Narrow in the middle, knobbed at the ends, brighter at its walls than inside."""
        a, b = np.array(a, float), np.array(b, float); u = (b - a) / np.linalg.norm(b - a); a, b = a + u * r * 0.75, b - u * r * 0.75
        d, t = cap(a, b, 0, 0); rad = r * (0.60 + 0.46 * np.abs(2 * t - 1) ** 2.6)
        e = d - rad
        inside = np.clip(-e / (r * 0.5), 0, 1)
        add(bone, np.clip(-e / 1.6, 0, 1) * (0.60 + 0.40 * (1 - inside) + 0.16 * np.abs(2 * t - 1) ** 4))
    # joints of each finger from the wrist down: the hand comes in from the nose of the board, fingertips on a deck at the bottom
    fingers = [  # metacarpal, knuckle, middle joint, last joint, tip, thickness
        [(206, 330), (166, 610), (138, 866), (150, 1072), (166, 1228), 25],   # index, down
        [(250, 320), (262, 610), (300, 890), (322, 1088), (330, 1230), 26],   # middle, down
        [(292, 328), (346, 600), (424, 770), (404, 900), (366, 962), 23],     # ring, curled
        [(330, 346), (414, 570), (470, 690), (462, 790), (434, 846), 19],     # little, curled
        [(176, 300), (96, 452), (60, 600), (84, 712), None, 26],              # thumb
    ]
    for *q, r in fingers:
        q = [v for v in q if v]
        for a, b, k in zip(q, q[1:], (1.1, 1.0, 0.9, 0.8)):
            long_bone(a, b, r * k)
        for i, (a, b) in enumerate(zip(q, q[1:])):
            d, t = cap(a, b, r * (2.5 - 0.22 * i), r * (2.35 - 0.22 * i)); add(flesh, np.clip(-d / 14, 0, 1))
        x, y = q[-1]; d = np.hypot((xx - x) / 1.1, (yy - y + 8)) - r * 0.62; add(bone, np.clip(-d / 2, 0, 1) * 0.82)
    for x, y, a, b in ((196, 262, 30, 24), (240, 250, 27, 25), (284, 258, 28, 26), (322, 280, 25, 24), (212, 212, 28, 23), (262, 204, 31, 22), (308, 220, 26, 24)):  # the wrist's pebbles
        d = np.hypot((xx - x) / a, (yy - y) / b); add(bone, np.clip((1 - d) * 9, 0, 1) * (0.66 + 0.3 * np.clip(d, 0, 1) ** 3))
    long_bone((214, -120), (226, 190), 40); long_bone((308, -120), (304, 196), 33)
    d, _ = cap((258, -100), (262, 250), 128, 112); add(flesh, np.clip(-d / 16, 0, 1)); d, _ = cap((250, 260), (300, 560), 124, 140); add(flesh, np.clip(-d / 16, 0, 1))
    # the board under the fingertips, side on: deck, screws, trucks, bearings
    deck = np.full((h, w), 9e9, np.float32); line = curve([(44, 1196), (84, 1236), (140, 1250), (256, 1252), (372, 1250), (428, 1236), (468, 1196)], 16)
    for a, b in zip(line, line[1:]):
        deck = np.minimum(deck, cap(a, b, 9, 9)[0])
    metal = np.clip(-deck / 1.5, 0, 1) * 0.62
    for x in (138, 374):
        for a, b, r in (((x, 1262), (x, 1312), 13), ((x - 30, 1268), (x + 30, 1268), 8), ((x - 13, 1234), (x - 13, 1280), 3.5), ((x + 13, 1234), (x + 13, 1280), 3.5)):
            metal = np.maximum(metal, np.clip(-cap(a, b, r, r)[0] / 1.5, 0, 1) * 0.96)
        q = np.hypot(xx - x, yy - 1338); wheel = np.clip((40 - q) / 1.5, 0, 1) * 0.34; metal = np.maximum(metal, wheel)
        for r0, r1, v in ((12, 20, 0.95), (0, 7, 0.98)):
            metal = np.maximum(metal, np.clip((r1 - q) / 1.2, 0, 1) * np.clip((q - r0 + 0.6) / 1.2, 0, 1) * v)
    soft = np.asarray(Image.fromarray((flesh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255
    glow = np.asarray(Image.fromarray((np.maximum(bone, metal) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16))).astype(np.float32) / 255
    r = np.random.default_rng(6); grain = np.asarray(Image.fromarray((r.random((h // 2, w // 2)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32) / 255 - 0.5
    v = 0.07 + 0.23 * soft + 0.16 * glow
    v = v + (1 - v) * np.maximum(bone * 0.92, metal) + grain * 0.035
    v = np.clip(v, 0, 1)[..., None]
    dark, mid, light = (np.array(c, np.float32) for c in ((6, 14, 26), (54, 128, 168), (236, 250, 255)))
    out = np.where(v < 0.5, dark + (mid - dark) * v * 2, mid + (light - mid) * (v - 0.5) * 2)
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W * S, H * S), Image.LANCZOS); d = ImageDraw.Draw(im)
    # the marks of the plate
    ice = "#d9f1fb"
    for sx, sy in ((58, 1476), (454, 1476), (58, 1640), (454, 1640)):
        stroke(d, [(sx - 16, sy), (sx + 16, sy)], ice, 5); stroke(d, [(sx, sy - 16), (sx, sy + 16)], ice, 5)
    for i in range(13):
        x = 130 + i * 21; stroke(d, [(x, 1560), (x, 1560 + (34 if i % 4 == 0 else 18))], ice, 4)
    stroke(d, [(130, 1560), (382, 1560)], ice, 4)
    return wear(im, 53, 0.8)


if __name__ == "__main__":
    out, only = sys.argv[1], sys.argv[2:]
    for name, make in (("pencil", pencil), ("coffee", coffee), ("plane", plane), ("tape", tape), ("cat", cat), ("xray", xray)):
        if not only or name in only:
            make().save(f"{out}/deck_{name}.jpg", quality=92); print(name)
