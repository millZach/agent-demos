"""Original sticker, poster and deck artwork, drawn in code. No real brands, characters or fonts.

draw(name, width_px, height_px, pal) -> float32 RGBA (h, w, 4), sRGB 0..1
pal: {"ink", "paper", "a", "b", "c", "d"} as 0..1 sRGB triples.
Look at everything at once: python blender/stickers.py checks/art_stickers.png
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

SS = 3  # drawn this much larger, then shrunk


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(rgb(a), rgb(b)))


def smooth(points, closed=False, n=10):
    p = [np.array(q, float) for q in points]
    k = len(p)
    out = []
    for i in range(k if closed else k - 1):
        if closed:
            a, b, c, d = p[(i - 1) % k], p[i], p[(i + 1) % k], p[(i + 2) % k]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, k - 1)]
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return out


# a round marker alphabet. S: smoothed stroke, L: straight stroke. Box 0..1 across, 0..1 down.
GLYPHS = {
    "A": ["L 0,1 .5,0 1,1", "L .2,.66 .8,.66"], "B": ["L 0,0 0,1", "S 0,0 .72,.04 .74,.44 0,.48", "S 0,.48 .9,.52 .9,.96 0,1"],
    "C": ["S .95,.22 .5,0 .04,.5 .5,1 .95,.78"], "D": ["L 0,0 0,1", "S 0,0 .75,.08 .95,.5 .75,.92 0,1"],
    "E": ["L .88,0 0,0 0,1 .9,1", "L 0,.5 .7,.5"], "F": ["L .88,0 0,0 0,1", "L 0,.5 .68,.5"], "G": ["S .93,.2 .5,0 .04,.5 .5,1 .95,.85", "L .95,.85 .95,.55 .58,.55"],
    "H": ["L 0,0 0,1", "L .95,0 .95,1", "L 0,.5 .95,.5"], "I": ["L .5,0 .5,1"], "J": ["S .75,0 .75,.7 .4,1 .04,.74"], "K": ["L 0,0 0,1", "L .9,0 0,.58", "L .32,.4 .95,1"],
    "L": ["L 0,0 0,1 .85,1"], "M": ["L 0,1 .06,0 .5,.62 .94,0 1,1"], "N": ["L 0,1 0,0 .92,1 .92,0"], "O": ["O .5,.5 .48,.5"], "P": ["L 0,1 0,0", "S 0,0 .85,.02 .85,.54 0,.56"],
    "Q": ["O .5,.5 .48,.5", "L .6,.7 1,1.06"], "R": ["L 0,1 0,0", "S 0,0 .85,.02 .85,.5 0,.52", "L .4,.54 .92,1"], "S": ["S .9,.16 .5,-.02 .08,.24 .5,.5 .92,.76 .5,1.02 .05,.84"],
    "T": ["L 0,0 1,0", "L .5,0 .5,1"], "U": ["S 0,0 .02,.7 .48,1.02 .94,.7 .96,0"], "V": ["L 0,0 .5,1 1,0"], "W": ["L 0,0 .24,1 .5,.35 .76,1 1,0"], "X": ["L 0,0 .95,1", "L .95,0 0,1"],
    "Y": ["L 0,0 .5,.5 1,0", "L .5,.5 .5,1"], "Z": ["L 0,0 .92,0 0,1 .95,1"],
    "0": ["O .5,.5 .42,.5"], "1": ["L .2,.2 .55,0 .55,1"], "2": ["S .06,.24 .45,0 .88,.26 .5,.64 .02,1", "L .02,1 .92,1"], "3": ["S .06,.12 .6,-.02 .84,.26 .4,.48", "S .4,.48 .95,.54 .84,.94 .4,1.02 .04,.86"],
    "4": ["L .7,1 .7,0 0,.68 .95,.68"], "5": ["L .85,0 .14,0 .08,.44", "S .08,.44 .6,.34 .92,.68 .5,1.02 .03,.86"], "6": ["S .8,.02 .2,.3 .05,.7", "O .48,.7 .42,.3"], "7": ["L .02,0 .92,0 .34,1"],
    "8": ["O .5,.25 .36,.25", "O .5,.74 .44,.27"], "9": ["O .5,.3 .42,.3", "S .92,.3 .86,.7 .3,1"],
    "!": ["L .5,0 .5,.66", "L .5,.97 .5,1"], "?": ["S .1,.22 .5,0 .88,.26 .5,.52 .5,.7", "L .5,.97 .5,1"], "-": ["L .15,.52 .8,.52"], ".": ["L .4,.97 .4,1"], "&": ["S .95,1 .2,.3 .45,0 .68,.22 .1,.72 .4,1.02 .9,.6"],
    "'": ["L .5,0 .45,.24"], "+": ["L .5,.22 .5,.8", "L .2,.51 .8,.51"], "/": ["L .1,1 .85,0"], ":": ["L .45,.3 .45,.33", "L .45,.85 .45,.88"],
}
NARROW = {"I": 0.36, "!": 0.3, ".": 0.3, "'": 0.3, "1": 0.7, "J": 0.8, "L": 0.85, "-": 0.8, ":": 0.4, " ": 0.5, "M": 1.15, "W": 1.25}


class Art:
    """A drawing surface with its own units: 100 across, as many down as the shape asks for."""

    def __init__(self, w, h, bg=None, units=100.0):
        self.w, self.h = w, h
        self.k = w * SS / units
        self.H = units * h / w
        self.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0) if bg is None else self.col(bg))
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def col(c, a=1.0):
        r, g, b = rgb(c)[:3]
        return int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5), int(a * 255 + 0.5)

    def pts(self, p):
        return [(float(x) * self.k, float(y) * self.k) for x, y in p]

    def poly(self, p, fill, ink=None, lw=0.0):
        self.d.polygon(self.pts(p), fill=self.col(fill))
        if ink is not None and lw:
            self.line(list(p) + [p[0], p[1]], ink, lw)
        return self

    def blob(self, p, fill, ink=None, lw=0.0):
        return self.poly(smooth(p, True), fill, ink, lw)

    def line(self, p, c, lw):
        q = self.pts(p)
        w = max(1, lw * self.k)
        self.d.line(q, fill=self.col(c), width=int(round(w)), joint="curve")
        for x, y in (q[0], q[-1]):
            self.d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=self.col(c))
        return self

    def curve(self, p, c, lw):
        return self.line(smooth(p), c, lw)

    def dot(self, x, y, r, fill, ink=None, lw=0.0, ry=None):
        ry = ry or r
        p = [(x + r * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
        return self.poly(p, fill, ink, lw)

    def text_width(self, s, size, gap=0.3):
        w = size * 0.72
        return sum(w * NARROW.get(c, 1.0) + size * gap for c in s.upper()) - size * gap

    def text(self, s, x, y, size, c, lw, gap=0.3, turn=0.0, wob=0.0, center=True, seed=1, fit=90.0):
        """y is the top of the letters. fit: never wider than this, pen included."""
        r = np.random.default_rng(seed)
        total = self.text_width(s, size, gap)
        k = min(1.0, fit / (total + lw))
        y, size, lw, total = y + size * (1 - k) / 2, size * k, lw * k, total * k
        cx = x if center else x + total / 2
        pen = -total / 2
        ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for ch in s.upper():
            w = size * 0.72 * NARROW.get(ch, 1.0)
            dy, tilt = r.normal(0, wob * size * 0.06) if wob else 0.0, r.normal(0, wob * 0.07) if wob else 0.0
            mid = pen + w / 2
            for stroke in GLYPHS.get(ch, []):
                kind, *rest = stroke.split()
                q = [tuple(float(v) for v in one.split(",")) for one in rest]
                if kind == "O":
                    (ox, oy), (rx, ry) = q
                    q = [(ox + rx * math.cos(a), oy + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28)]
                elif kind == "S":
                    q = smooth(q)
                out = []
                for gx, gy in q:
                    px, py = (gx - 0.5) * w, (gy - 0.5) * size
                    px, py = px * math.cos(tilt) - py * math.sin(tilt), px * math.sin(tilt) + py * math.cos(tilt)
                    px, py = mid + px, py + dy
                    out.append((cx + px * ca - py * sa, y + size / 2 + px * sa + py * ca))
                self.line(out, c, lw)
            pen += w + size * gap
        return self

    def paste(self, other, x, y, w, turn=0.0):
        """Another drawing, its middle at x, y and w units wide."""
        im = Image.fromarray((np.clip(other, 0, 1) * 255).astype(np.uint8), "RGBA")
        k = w * self.k / im.width
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        if turn:
            im = im.rotate(turn, expand=True, resample=Image.BICUBIC)
        self.im.alpha_composite(im, (max(0, int(x * self.k - im.width / 2)), max(0, int(y * self.k - im.height / 2))))
        self.d = ImageDraw.Draw(self.im)
        return self

    def done(self):
        im = self.im.resize((self.w, self.h), Image.BOX)
        return np.asarray(im, np.float32) / 255


def diecut(a, paper, grow=3.0):
    """A white border round whatever is drawn, as on a cut sticker."""
    import cv2
    alpha = np.asarray(a.im)[:, :, 3]
    r = max(1, int(grow * a.k))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    fat = cv2.GaussianBlur(cv2.dilate(alpha, k), (0, 0), SS * 0.6)
    under = Image.new("RGBA", a.im.size, Art.col(paper))
    under.putalpha(Image.fromarray(fat))
    under.alpha_composite(a.im)
    a.im = under
    a.d = ImageDraw.Draw(under)
    return a


def eyes(a, x, y, gap, r, ink, white, look=(0.25, 0.15), lid=0.0, lid_c=None):
    for s in (-1, 1):
        a.dot(x + s * gap, y, r, white, ink, r * 0.22)
        a.dot(x + s * gap + look[0] * r, y + look[1] * r, r * 0.45, ink)
        if lid and lid_c is not None:
            a.poly([(x + s * gap + r * 1.02 * math.cos(t), y - r * 1.02 * math.sin(t) if t <= math.pi else y) for t in np.linspace(0, math.pi, 20)], lid_c, ink, r * 0.22)


def grin(a, x, y, w, h, ink, white, teeth=4):
    top = [(x - w, y), (x, y + h * 0.16), (x + w, y)]
    low = [(x + w * 0.72, y + h * 0.75), (x, y + h), (x - w * 0.72, y + h * 0.75)]
    a.blob(top + low, white, ink, 1.6)
    for k in range(1, teeth):
        t = -1 + 2 * k / teeth
        a.line([(x + t * w, y + h * 0.06), (x + t * w * 0.92, y + h * (0.98 - 0.35 * t * t))], ink, 1.0)


def mini_board(a, x, y, w, deck, wheel, ink):
    """A skateboard from the side, its deck at height y."""
    a.curve([(x - w, y - w * 0.16), (x - w * 0.78, y), (x, y + w * 0.02), (x + w * 0.78, y), (x + w, y - w * 0.16)], ink, w * 0.17)
    a.curve([(x - w, y - w * 0.16), (x - w * 0.78, y), (x, y + w * 0.02), (x + w * 0.78, y), (x + w, y - w * 0.16)], deck, w * 0.08)
    for s in (-1, 1):
        a.dot(x + s * w * 0.6, y + w * 0.2, w * 0.15, wheel, ink, w * 0.05)


# ---------------------------------------------------------------- stickers
def s_ghost(a, p):
    a.blob([(50, 8), (74, 18), (80, 44), (82, 72), (72, 78), (64, 70), (54, 79), (44, 70), (34, 79), (25, 72), (20, 76), (19, 46), (27, 18)], p["paper"], p["ink"], 3)
    eyes(a, 50, 36, 12, 8, p["ink"], p["paper"], (0.2, 0.4))
    a.dot(50, 54, 5, p["a"], p["ink"], 2, ry=7)
    a.blob([(18, 46), (6, 40), (4, 48), (16, 56)], p["paper"], p["ink"], 3).blob([(82, 46), (95, 36), (97, 45), (84, 57)], p["paper"], p["ink"], 3)
    mini_board(a, 50, 86, 36, p["b"], p["c"], p["ink"])


def s_snail(a, p):
    a.blob([(8, 78), (14, 70), (40, 70), (70, 66), (74, 40), (84, 34), (92, 42), (90, 66), (82, 82), (40, 84), (12, 84)], p["c"], p["ink"], 3)
    a.dot(44, 46, 30, p["a"], p["ink"], 3)
    t = np.linspace(0, 5.2 * math.pi, 70)
    a.line([(44 + (2 + 1.45 * v) * math.cos(v), 46 + (2 + 1.45 * v) * math.sin(v)) for v in t], p["paper"], 4)
    for x in (80, 90):
        a.line([(x - 2, 38), (x + 2, 20)], p["ink"], 2.4).dot(x + 2, 18, 4.5, p["paper"], p["ink"], 2).dot(x + 3, 18, 1.8, p["ink"])
    a.curve([(80, 56), (84, 60), (89, 57)], p["ink"], 2)
    for x in (26, 66):
        a.dot(x, 90, 7, p["b"], p["ink"], 2.6).dot(x, 90, 2, p["ink"])


def s_toast(a, p):
    crust, crumb = mix(p["b"], p["ink"], 0.25), mix(p["b"], p["paper"], 0.62)
    shape = [(16, 34), (14, 18), (32, 8), (50, 12), (68, 8), (86, 18), (84, 34), (80, 40), (81, 82), (74, 90), (26, 90), (19, 82), (20, 40)]
    a.blob(shape, crust, p["ink"], 3)
    a.blob([(50 + (x - 50) * 0.83, 49 + (y - 49) * 0.84) for x, y in shape], crumb)
    for x in (32, 64):  # square glasses
        a.poly([(x - 13, 36), (x + 15, 36), (x + 12, 52), (x - 9, 52)], p["ink"])
        a.line([(x - 6, 47), (x + 2, 39)], p["paper"], 2.2)
    a.line([(20, 37), (80, 37)], p["ink"], 3)
    grin(a, 50, 62, 17, 13, p["ink"], p["paper"], 5)


def s_eyeflower(a, p):
    for k in range(9):
        t = k * 2 * math.pi / 9
        a.dot(50 + 29 * math.cos(t), 50 + 29 * math.sin(t), 14, p["a"] if k % 2 else p["b"], p["ink"], 2.4)
    a.dot(50, 50, 24, p["paper"], p["ink"], 3)
    a.dot(50, 50, 13, p["c"], p["ink"], 2.4).dot(50, 50, 6, p["ink"]).dot(46, 45, 3, p["paper"])
    for t in (-1.9, -1.57, -1.24):
        a.line([(50 + 19 * math.cos(t), 50 + 19 * math.sin(t)), (50 + 25 * math.cos(t), 50 + 25 * math.sin(t))], p["ink"], 2)


def s_bolt(a, p):
    z = [(58, 4), (18, 54), (42, 54), (30, 96), (82, 38), (55, 38), (72, 4)]
    a.poly([(x + 5, y + 4) for x, y in z], p["ink"]).poly(z, p["b"], p["ink"], 3.4)
    eyes(a, 47, 44, 7.5, 5.4, p["ink"], p["paper"], (0.3, 0.1))
    a.curve([(40, 54), (46, 59), (54, 55)], p["ink"], 2.2)


def s_sun(a, p):
    for k in range(12):
        t = k * math.pi / 6
        ray = [(50 + r * math.cos(t + 0.16 * math.sin(r * 0.42)), 50 + r * math.sin(t + 0.16 * math.sin(r * 0.42))) for r in np.linspace(26, 47, 12)]
        a.line(ray, p["ink"], 7.5).line(ray, p["b"] if k % 2 else p["a"], 4)
    a.dot(50, 50, 26, p["b"], p["ink"], 3)
    a.curve([(36, 45), (41, 41), (46, 45)], p["ink"], 2.8).curve([(54, 45), (59, 41), (64, 45)], p["ink"], 2.8)
    a.blob([(36, 54), (50, 57), (64, 54), (58, 66), (50, 69), (42, 66)], p["ink"])
    a.blob([(44, 64), (50, 61), (56, 64), (52, 68), (48, 68)], p["a"])


def s_checker(a, p):
    n, H = 14, a.H
    for j in range(4):
        for i in range(n):
            c = p["ink"] if (i + j) % 2 else p["paper"]
            wave = lambda x: 5 * math.sin(x / 100 * 2 * math.pi)  # noqa: E731
            x0, x1, y0, y1 = i * 100 / n, (i + 1) * 100 / n, 6 + j * (H - 12) / 4, 6 + (j + 1) * (H - 12) / 4
            a.poly([(x0, y0 + wave(x0)), (x1, y0 + wave(x1)), (x1, y1 + wave(x1)), (x0, y1 + wave(x0))], c)


def s_bonko(a, p):
    H = a.H
    a.blob([(6, H * 0.5), (12, H * 0.14), (50, H * 0.05), (88, H * 0.14), (95, H * 0.5), (88, H * 0.88), (50, H * 0.96), (12, H * 0.88)], p["c"], p["ink"], 2.6)
    for c, lw, o in ((p["ink"], 12.5, 1.6), (p["ink"], 10.5, 0), (p["b"], 6.2, 0)):
        a.text("BONKO", 50 + o, H * 0.27 + o, H * 0.46, c, lw, gap=0.34, wob=1.1, seed=4, fit=78 + lw * 0.8)


def s_club(a, p):
    H = a.H
    a.dot(50, H / 2, 47, p["ink"], ry=H * 0.47).dot(50, H / 2, 44, p["a"], ry=H * 0.43).dot(50, H / 2, 41, p["ink"], ry=H * 0.395).dot(50, H / 2, 39.5, p["a"], ry=H * 0.375)
    a.text("KNUCKLE", 50, H * 0.24, H * 0.20, p["paper"], 3.4, gap=0.34, fit=66)
    a.text("CLUB", 50, H * 0.56, H * 0.20, p["paper"], 3.4, gap=0.5)
    a.line([(24, H * 0.5), (76, H * 0.5)], p["b"], 1.6)


def s_fingers(a, p):
    """Two fingers and a board: what this is all about."""
    skin = mix(p["b"], p["paper"], 0.45)
    a.blob([(30, 6), (62, 4), (80, 14), (80, 34), (66, 44), (36, 44), (24, 30)], skin, p["ink"], 3)
    a.blob([(30, 34), (46, 36), (42, 58), (32, 80), (20, 78), (26, 56)], skin, p["ink"], 3)
    a.blob([(54, 36), (72, 32), (78, 56), (82, 78), (70, 82), (62, 58)], skin, p["ink"], 3)
    a.blob([(40, 8), (60, 8), (64, 36), (40, 38)], skin)
    a.blob([(22, 72), (30, 74), (29, 80), (21, 78)], p["paper"], p["ink"], 1.6).blob([(72, 74), (80, 72), (81, 79), (73, 81)], p["paper"], p["ink"], 1.6)
    for x in (44, 53, 62):
        a.curve([(x, 12), (x + 1, 17), (x, 22)], p["ink"], 1.8)
    mini_board(a, 50, 86, 42, p["a"], p["c"], p["ink"])


def s_mushroom(a, p):
    a.blob([(38, 50), (62, 50), (64, 72), (68, 90), (50, 94), (32, 90), (36, 72)], p["paper"], p["ink"], 3)
    a.blob([(6, 50), (14, 24), (50, 8), (86, 24), (94, 50), (74, 58), (50, 60), (26, 58)], p["a"], p["ink"], 3)
    for x, y, r in ((30, 32, 7), (55, 22, 6), (72, 38, 8), (46, 46, 5)):
        a.dot(x, y, r, p["paper"], p["ink"], 1.8)
    a.dot(44, 72, 2.4, p["ink"]).dot(56, 72, 2.4, p["ink"]).curve([(45, 79), (50, 83), (55, 79)], p["ink"], 2.2)


def s_cat(a, p):
    a.blob([(16, 10), (34, 24), (50, 21), (66, 24), (84, 10), (90, 44), (84, 70), (50, 88), (16, 70), (10, 44)], p["ink"])
    for s in (-1, 1):
        a.dot(50 + s * 18, 46, 10, p["b"], ry=8).dot(50 + s * 18, 46, 2.6, p["ink"], ry=7)
        for dy in (-4, 2, 8):
            a.line([(50 + s * 12, 64 + dy * 0.4), (50 + s * 34, 62 + dy)], p["paper"], 1.2)
    a.poly([(46, 57), (54, 57), (50, 62)], p["a"])
    a.curve([(38, 66), (44, 71), (50, 64), (56, 71), (62, 66)], p["paper"], 1.8)


def s_frog(a, p):
    for s in (-1, 1):
        a.dot(50 + s * 22, 26, 15, p["c"], p["ink"], 3).dot(50 + s * 22, 25, 8.5, p["paper"], p["ink"], 2).dot(50 + s * 20, 26, 4, p["ink"])
    a.blob([(8, 54), (16, 34), (50, 28), (84, 34), (92, 54), (80, 76), (50, 82), (20, 76)], p["c"], p["ink"], 3)
    a.curve([(18, 52), (34, 62), (50, 64), (66, 62), (82, 52)], p["ink"], 3)
    a.blob([(54, 64), (70, 61), (72, 78), (64, 84), (56, 78)], p["a"], p["ink"], 2.2)
    a.dot(22, 60, 4.5, mix(p["a"], p["c"], 0.35)).dot(80, 60, 4.5, mix(p["a"], p["c"], 0.35))
    mini_board(a, 50, 87, 30, p["b"], p["paper"], p["ink"])


def s_tooth(a, p):
    a.blob([(18, 20), (34, 10), (50, 16), (66, 10), (82, 20), (84, 46), (74, 66), (70, 92), (60, 90), (50, 68), (40, 90), (30, 92), (26, 66), (16, 46)], p["paper"], p["ink"], 3)
    eyes(a, 50, 34, 11, 7, p["ink"], p["paper"], (-0.3, 0.2), lid=1, lid_c=p["c"])
    grin(a, 50, 48, 15, 11, p["ink"], p["b"], 4)


def s_up(a, p):
    H = a.H
    a.poly([(2, 2), (98, 2), (98, H - 2), (2, H - 2)], p["paper"], p["ink"], 2)
    for x in (14, 86):
        a.poly([(x, H * 0.16), (x + 8, H * 0.5), (x + 3, H * 0.5), (x + 3, H * 0.84), (x - 3, H * 0.84), (x - 3, H * 0.5), (x - 8, H * 0.5)], p["a"])
    a.text("THIS WAY", 50, H * 0.2, H * 0.24, p["ink"], 2.6, gap=0.28, fit=58).text("DOWN", 50, H * 0.56, H * 0.26, p["ink"], 3.6, gap=0.4)


def s_stripes(a, p):
    H = a.H
    a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["b"])
    for k in range(-2, 14):
        x = k * 10
        a.poly([(x, 0), (x + 5, 0), (x + 5 - H * 0.8, H), (x - H * 0.8, H)], p["ink"])
    a.poly([(14, H * 0.14), (86, H * 0.14), (86, H * 0.86), (14, H * 0.86)], p["b"])
    a.text("MIND THE LIP", 50, H * 0.33, H * 0.34, p["ink"], 2.2, gap=0.3, fit=66)


def s_wheel(a, p):
    a.dot(50, 50, 46, p["paper"], p["ink"], 3).dot(50, 50, 34, p["c"], p["ink"], 2)
    for k in range(24):
        t = k * math.pi / 12
        if k % 2:
            a.poly([(50 + r * math.cos(t + d), 50 + r * math.sin(t + d)) for r, d in ((35, -0.13), (45, -0.13), (45, 0.13), (35, 0.13))], p["a"])
    a.dot(50, 50, 13, p["ink"]).dot(50, 50, 6, p["paper"])
    for t in np.linspace(0, 2 * math.pi, 7, endpoint=False):
        a.dot(50 + 9.5 * math.cos(t), 50 + 9.5 * math.sin(t), 1.6, p["paper"])
    a.curve([(26, 40), (34, 27), (46, 22)], p["paper"], 3)


def s_waves(a, p):
    H = a.H
    a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["paper"])
    a.dot(66, H * 0.42, H * 0.30, p["a"])
    for k, c in enumerate((p["b"], p["c"], p["d"], p["ink"])):
        y = H * (0.48 + 0.14 * k)
        top = [(x, y + H * 0.07 * math.sin(x / 100 * 4.2 * math.pi + k * 1.1)) for x in np.linspace(0, 100, 60)]
        a.poly(top + [(100, H), (0, H)], c)


def s_onion(a, p):
    a.blob([(50, 4), (55, 20), (78, 36), (84, 62), (70, 86), (50, 92), (30, 86), (16, 62), (22, 36), (45, 20)], mix(p["a"], p["paper"], 0.45), p["ink"], 3)
    for s in (-1, 1):
        a.curve([(50 + s * 3, 22), (50 + s * 22, 46), (50 + s * 14, 86)], mix(p["a"], p["paper"], 0.15), 2)
        a.curve([(50 + s * 6, 50), (50 + s * 12, 55), (50 + s * 18, 50)], p["ink"], 2.6)
        a.blob([(50 + s * 12, 56), (50 + s * 16, 66), (50 + s * 12, 71), (50 + s * 8, 66)], p["c"], p["ink"], 1.6)
    a.curve([(43, 76), (50, 71), (57, 76)], p["ink"], 2.6)


def s_star(a, p):
    star = [(50 + (46 if k % 2 == 0 else 21) * math.sin(k * math.pi / 5), 52 - (46 if k % 2 == 0 else 21) * math.cos(k * math.pi / 5)) for k in range(10)]
    a.poly([(x + 3, y + 3) for x, y in star], p["ink"]).poly(star, p["a"], p["ink"], 3)
    a.dot(43, 48, 3, p["ink"], ry=5).dot(57, 48, 3, p["ink"], ry=5).curve([(42, 59), (50, 65), (58, 59)], p["ink"], 2.6)


CUT = {"ghost", "snail", "toast", "eyeflower", "bolt", "sun", "fingers", "mushroom", "cat", "frog", "tooth", "onion", "star"}
STICKERS = {  # name: (function, width mm, height mm)
    "ghost": (s_ghost, 26, 26), "snail": (s_snail, 28, 28), "toast": (s_toast, 24, 24), "eyeflower": (s_eyeflower, 25, 25), "bolt": (s_bolt, 21, 21), "sun": (s_sun, 27, 27),
    "checker": (s_checker, 46, 17), "bonko": (s_bonko, 44, 19), "club": (s_club, 36, 21), "fingers": (s_fingers, 28, 28), "mushroom": (s_mushroom, 22, 22), "cat": (s_cat, 23, 22),
    "frog": (s_frog, 25, 25), "tooth": (s_tooth, 20, 20), "up": (s_up, 32, 15), "stripes": (s_stripes, 52, 11), "wheel": (s_wheel, 22, 22), "waves": (s_waves, 30, 19),
    "onion": (s_onion, 20, 20), "star": (s_star, 18, 18),
}


def sticker(name, w, h, pal):
    fn, *_ = STICKERS[name]
    if name in CUT:  # leave room for the white border
        inner = Art(w, h, units=112)
        off = 6.0
        raw = inner.line
        shift = lambda q: [(x + off, y + off) for x, y in q]  # noqa: E731
        inner.poly_raw = inner.poly
        inner.pts = lambda q: [(float(x + off) * inner.k, float(y + off) * inner.k) for x, y in q]
        del raw, shift
        fn(inner, pal)
        return diecut(inner, pal["paper"], 4.0).done()
    a = Art(w, h)
    fn(a, pal)
    return a.done()


# ---------------------------------------------------------------- bigger prints
def photo_noise(a, amount=0.05, seed=0):
    r = np.random.default_rng(seed)
    out = a.copy()
    out[:, :, :3] = np.clip(out[:, :, :3] + r.normal(0, amount, out.shape[:2])[:, :, None], 0, 1)
    return out


def sheet(w, h, pal, names, bg):
    a = Art(w, h, bg)
    n = len(names)
    cols = 3
    for k, nm in enumerate(names):
        _, sw, sh = STICKERS[nm]
        scale = min(29.0, 29.0 * sw / max(sw, sh))
        art = sticker(nm, 240, int(240 * sh / sw), pal)
        a.paste(art, 18 + 32 * (k % cols), a.H * (0.27 + 0.46 * (k // cols)), scale, turn=(-6, 4, 8, -3, 5, -8)[k % 6])
    del n
    return a.done()


def bowl_scene(a, p, horizon=0.52, night=False):
    """An empty concrete bowl under a big sun."""
    H = a.H
    sky0, sky1 = (mix(p["ink"], p["d"], 0.35), mix(p["a"], p["b"], 0.4)) if night else (mix(p["c"], p["paper"], 0.55), mix(p["b"], p["paper"], 0.5))
    for k in range(30):
        y = H * horizon * k / 30
        a.poly([(0, y), (100, y), (100, y + H), (0, y + H)], mix(sky0, sky1, k / 29))
    a.dot(64, H * horizon * 0.72, 15, p["a"])
    for x, w, hh in ((4, 9, 0.22), (15, 6, 0.31), (23, 11, 0.17), (78, 8, 0.26), (88, 10, 0.18)):
        a.poly([(x, H * (horizon - hh)), (x + w, H * (horizon - hh)), (x + w, H), (x, H)], mix(p["ink"], sky1, 0.35))
    ground = mix(p["paper"], p["ink"], 0.25)
    a.poly([(0, H * horizon), (100, H * horizon), (100, H), (0, H)], ground)
    a.dot(48, H * (horizon + 0.22), 40, p["ink"], ry=H * 0.145).dot(48, H * (horizon + 0.225), 39, mix(ground, p["ink"], 0.5), ry=H * 0.14)
    a.dot(50, H * (horizon + 0.26), 31, mix(ground, p["paper"], 0.35), ry=H * 0.09)
    a.curve([(12, H * (horizon + 0.16)), (30, H * (horizon + 0.30)), (62, H * (horizon + 0.31)), (84, H * (horizon + 0.17))], p["paper"], 0.8)


def poster(k, w, h, pal):
    p = pal
    a = Art(w, h, p["paper"])
    H = a.H
    if k == 0:
        bowl_scene(a, p, 0.46)
        a.text("EMPTY", 50, H * 0.80, H * 0.065, p["ink"], 3.0, gap=0.5).text("POOL", 50, H * 0.89, H * 0.065, p["a"], 3.0, gap=0.7)
    elif k == 1:
        s_waves(a, p)
    elif k == 2:
        a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["c"])
        a.paste(sticker("eyeflower", 300, 300, p), 50, H / 2, 86)
    elif k == 3:
        bowl_scene(a, p, 0.5, night=True)
    elif k == 4:
        a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["b"])
        a.paste(sticker("fingers", 340, 340, p), 50, H * 0.43, 92)
        a.text("PRACTICE", 50, H * 0.84, 9, p["ink"], 2.4, gap=0.3)
    elif k == 5:
        for i in range(8):
            for j in range(6):
                a.poly([(i * 12.5, j * H / 6), ((i + 1) * 12.5, j * H / 6), ((i + 1) * 12.5, (j + 1) * H / 6), (i * 12.5, (j + 1) * H / 6)], p["ink"] if (i + j) % 2 else p["paper"])
        a.dot(50, H / 2, 25, p["a"], p["paper"], 3)
        a.paste(sticker("cat", 260, 250, p), 50, H / 2, 38)
    elif k == 6:
        a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["a"])
        for i in range(7):
            a.dot(50, H * 0.42, 46 - i * 6, p["paper"] if i % 2 else p["a"])
        a.paste(sticker("frog", 300, 300, p), 50, H * 0.46, 70)
        a.text("HOP", 50, H * 0.80, H * 0.11, p["paper"], 5, gap=0.5)
    elif k == 7:
        a.poly([(0, 0), (100, 0), (100, H), (0, H)], mix(p["paper"], p["b"], 0.10))
        a.text("SMALL", 50, H * 0.07, H * 0.115, p["ink"], 4.6, gap=0.34, wob=0.6).text("WHEELS", 50, H * 0.215, H * 0.115, p["a"], 4.6, gap=0.34, wob=0.6, seed=3)
        a.paste(sticker("wheel", 420, 420, p), 50, H * 0.60, 66)
        a.text("BIG PLANS", 50, H * 0.89, H * 0.045, p["ink"], 2.2, gap=0.4)
    else:
        a.poly([(0, 0), (100, 0), (100, H), (0, H)], p["d"])
        a.paste(sticker("tooth", 300, 300, p), 50, H * 0.5, 84)
    out = photo_noise(a.done(), 0.018, k)
    if k in (0, 1, 3, 5):  # a white margin, like a photo print
        m = int(0.045 * w)
        for s in (np.s_[:m], np.s_[-m:]):
            out[s, :, :3] = 0.94
            out[:, s, :3] = 0.94
    return out


def deck_art(k, w, h, pal):
    p = pal
    a = Art(w, h, [p["b"], p["c"], p["paper"]][k % 3])
    H = a.H
    if k == 0:
        for i in range(7):
            y = H * (0.10 + 0.055 * i)
            a.curve([(-5, y), (25, y + 12), (50, y), (75, y - 12), (105, y)], [p["a"], p["paper"]][i % 2], 9)
        a.paste(sticker("sun", 420, 420, p), 50, H * 0.68, 92)
    elif k == 1:
        for j in range(26):
            for i in range(6):
                if (i + j) % 2:
                    a.poly([(i * 100 / 6, j * H / 26), ((i + 1) * 100 / 6, j * H / 26), ((i + 1) * 100 / 6, (j + 1) * H / 26), (i * 100 / 6, (j + 1) * H / 26)], mix(p["c"], p["ink"], 0.55))
        a.dot(50, H * 0.5, 44, p["a"], p["ink"], 4)
        a.paste(sticker("cat", 400, 380, p), 50, H * 0.5, 74)
    else:
        a.text("BONKO", 50, H * 0.5 - 22, 44, p["ink"], 17, gap=0.36, turn=-90, wob=0.7, fit=400).text("BONKO", 50, H * 0.5 - 22, 44, p["a"], 10, gap=0.36, turn=-90, wob=0.7, fit=400)
        a.dot(50, H * 0.09, 20, p["b"]).dot(50, H * 0.91, 20, p["c"])
    return a.done()


def draw(name, w, h, pal):
    p = {k: rgb(v) for k, v in pal.items()}
    if name in STICKERS:
        return sticker(name, w, h, p)
    if name.startswith("poster_"):
        return poster(int(name[7:]), w, h, p)
    if name.startswith("deck_"):
        return deck_art(int(name[5:]), w, h, p)
    if name == "sheet_a":
        return sheet(w, h, p, ["ghost", "bolt", "mushroom", "toast", "star", "snail"], mix(p["paper"], "#ffffff", 0.5))
    if name == "sheet_b":
        return sheet(w, h, p, ["frog", "wheel", "tooth", "club", "onion", "cat"], mix(p["paper"], p["ink"], 0.08))
    a = Art(w, h, p["paper"])
    H = a.H
    if name == "cover_4":  # the zine on top of the pile
        bowl_scene(a, p, 0.50)
        a.poly([(0, 0), (100, 0), (100, H * 0.21), (0, H * 0.21)], p["a"])
        a.text("NUBBIN", 50, H * 0.045, H * 0.115, p["paper"], 4.4, gap=0.34)
        a.text("TEN SPOTS UNDER A TABLE", 50, H * 0.92, H * 0.026, p["paper"], 1.2, gap=0.3)
        a.paste(sticker("fingers", 300, 300, p), 34, H * 0.60, 46, turn=8)
        return photo_noise(a.done(), 0.02, 4)
    if name == "tin_lid":
        a = Art(w, h, p["c"])
        a.dot(50, 50, 46, p["paper"]).dot(50, 50, 43, p["c"])
        a.paste(sticker("wheel", 260, 260, p), 50, 47, 40)
        a.text("TINY", 50, 12, 11, p["paper"], 3.0, gap=0.5, fit=40).text("PARTS", 50, 75, 11, p["paper"], 3.0, gap=0.4, fit=46)
        return a.done()
    if name == "box_a_front":
        a = Art(w, h, p["a"])
        a.text("BONKO", 36, H * 0.22, H * 0.56, p["paper"], 4.2, gap=0.36, wob=0.6, fit=60)
        a.paste(sticker("bolt", 220, 220, p), 85, H / 2, 24)
        return a.done()
    if name == "box_b_front":
        a = Art(w, h, p["c"])
        a.paste(sticker("snail", 220, 220, p), 15, H / 2, 25)
        a.text("SLOW IS FINE", 62, H * 0.34, H * 0.30, p["paper"], 2.6, gap=0.34, fit=62)
        return a.done()
    if name == "cam_side":
        a = Art(w, h, "#7d8086")
        a.poly([(4, H * 0.12), (60, H * 0.12), (60, H * 0.40), (4, H * 0.40)], "#5d6066")
        a.text("NIGHTOWL", 32, H * 0.19, H * 0.13, "#e8e8e4", 1.5, gap=0.34, fit=46)
        for k in range(5):
            a.poly([(66 + k * 6, H * 0.14), (69.5 + k * 6, H * 0.14), (69.5 + k * 6, H * 0.34), (66 + k * 6, H * 0.34)], "#2c2d30")
        a.dot(88, H * 0.68, 5, "#c0392b").dot(88, H * 0.68, 2.2, "#e8e8e4")
        a.paste(sticker("ghost", 200, 200, p), 24, H * 0.70, 25, turn=9)
        return a.done()
    if name == "note":
        a = Art(w, h, p["b"])
        for k, t in enumerate(("WAX", "TAPE", "SCREWS")):
            a.text(t, 12, 18 + 24 * k, 13, p["ink"], 2.2, gap=0.3, wob=1.2, center=False, seed=k + 2)
        a.line([(10, 25), (52, 23)], p["a"], 2.4)
        return a.done()
    if name == "screen":  # a clip being cut: a picture, a strip of frames, a few knobs
        a = Art(w, h, "#12161d")
        bowl = Art(int(w * 0.62), int(h * 0.60))
        bowl_scene(bowl, p, 0.5, night=True)
        a.paste(bowl.done(), 35, H * 0.36, 62)
        for k in range(7):
            a.poly([(70, 4 + k * 5), (97, 4 + k * 5), (97, 7.4 + k * 5), (70, 7.4 + k * 5)], mix("#232a35", "#4d7ea8", 0.15 * (k % 3)))
        for k in range(13):
            a.poly([(3 + k * 7.2, H * 0.74), (9.6 + k * 7.2, H * 0.74), (9.6 + k * 7.2, H * 0.84), (3 + k * 7.2, H * 0.84)], mix(p["c"], p["a"], (k * 37 % 10) / 10))
        for k in range(60):
            y = 2.2 * abs(math.sin(k * 1.7) * math.cos(k * 0.31))
            a.line([(3 + k * 1.57, H * 0.92 - y), (3 + k * 1.57, H * 0.92 + y)], "#6fb8c9", 0.7)
        a.line([(46, H * 0.71), (46, H * 0.97)], "#ffffff", 0.5)
        return a.done()
    if name == "leaf":
        out = a.done()
        t = np.linspace(0, 1, w)[None, :, None]
        d = np.linspace(0, 1, h)[:, None, None]
        base = np.array(mix(p["c"], "#8fae7a", 0.7)) * (1 - t) + np.array(mix("#b9cfa0", p["c"], 0.25)) * t
        tip = np.clip((t - 0.82) / 0.18, 0, 1)
        out[:, :, :3] = np.clip((base * (1 - tip) + np.array(mix(p["a"], "#b9cfa0", 0.45)) * tip) * (0.8 + 0.25 * d), 0, 1)
        return out
    if name == "pages_top":
        return Art(w, h, "#d9d4c6").done()
    if name.startswith("can_"):  # the label round a spray can
        k = int(name[4:])
        bg, band, word = [(p["a"], p["paper"], "SLOWDRY"), (p["c"], p["b"], "FAT CLOUD"), (p["b"], p["ink"], "OOPS PINK")][k % 3]
        a = Art(w, h, bg)
        a.poly([(0, H * 0.10), (100, H * 0.10), (100, H * 0.18), (0, H * 0.18)], band).poly([(0, H * 0.86), (100, H * 0.86), (100, H * 0.94), (0, H * 0.94)], band)
        for x in (25, 75):  # twice round, so that one is always in front
            for r_, c_ in ((19, band), (16, bg), (13, band)):
                a.dot(x, H * 0.40, r_, c_, ry=r_)
            a.paste(sticker(["sun", "ghost", "tooth"][k % 3], 260, 260, p), x, H * 0.40, 21)
            a.text(word, x, H * 0.70, H * 0.10, band, 1.9, gap=0.34, fit=44)
        return a.done()
    if name.startswith("photo_"):  # square pictures with a wide white foot
        k = int(name[6:])
        a = Art(w, h, "#f3f0e8")
        pic = Art(int(w * 0.86), int(w * 0.86))
        if k % 4 == 0:
            bowl_scene(pic, p, 0.5)
        elif k % 4 == 1:
            bowl_scene(pic, p, 0.42, night=True)
        else:
            c0, c1 = [(p["d"], p["b"]), (mix(p["c"], p["ink"], 0.4), p["a"])][k % 2]
            for j in range(24):
                pic.poly([(0, 100 * j / 24), (100, 100 * j / 24), (100, 100), (0, 100)], mix(c0, c1, j / 23))
            pic.poly([(0, 78), (100, 70), (100, 100), (0, 100)], mix(p["ink"], c1, 0.25))
            pic.paste(sticker(["fingers", "cat"][k % 2], 300, 300, p), 50, 55, 58)
        a.paste(photo_noise(pic.done(), 0.05, k), 50, 7 + 43, 86)
        a.text(["FIRST TRY", "AFTER DARK", "TRY 94", "MOP"][k % 4], 50, H * 0.865, H * 0.055, p["ink"], 1.5, gap=0.3, wob=1.6, seed=k, fit=70)
        return a.done()
    if name == "radio_front":
        a = Art(w, h, mix(p["paper"], p["ink"], 0.06))
        a.poly([(3, H * 0.08), (58, H * 0.08), (58, H * 0.92), (3, H * 0.92)], mix(p["ink"], p["paper"], 0.12))
        for i in range(27):
            for j in range(23):
                a.dot(5 + i * 2, H * 0.12 + j * H * 0.76 / 22, 0.55, "#0c0d0f")
        a.poly([(62, H * 0.10), (97, H * 0.10), (97, H * 0.36), (62, H * 0.36)], p["paper"], p["ink"], 0.7)
        for i in range(21):
            a.line([(64 + i * 1.55, H * 0.14), (64 + i * 1.55, H * (0.20 if i % 5 else 0.24))], p["ink"], 0.3)
        a.line([(83, H * 0.11), (83, H * 0.35)], p["a"], 0.9)
        a.text("HUMDRUM", 79.5, H * 0.43, H * 0.085, p["ink"], 1.1, gap=0.34, fit=33)
        for x, r_ in ((69, 6), (87, 8.5)):
            a.dot(x, H * 0.74, r_, p["ink"]).dot(x, H * 0.74, r_ * 0.78, mix(p["ink"], p["paper"], 0.22)).line([(x, H * 0.74), (x + r_ * 0.5, H * 0.74 - r_ * 0.55)], p["paper"], 0.8)
        return a.done()
    if name in ("leaf_band", "leaf_big", "cactus"):
        t, d = np.meshgrid(np.linspace(0, 1, w), np.linspace(-1, 1, h))
        r = np.random.default_rng(3)
        wob = np.interp(np.linspace(0, 1, w), np.linspace(0, 1, 40), r.normal(0, 1, 40))[None]
        if name == "leaf_band":  # grey-green bands across, a pale rim
            band = 0.5 + 0.5 * np.sin(t * 70 + 3 * np.abs(d) * 1.4 + wob * 1.6)
            c = np.array(rgb("#2f5136")) * (1 - band[..., None]) + np.array(rgb("#7f9a74")) * band[..., None]
            rim = np.clip((np.abs(d) - 0.74) / 0.10, 0, 1)[..., None]
            c = c * (1 - rim) + np.array(rgb("#d9d38a")) * rim
        elif name == "leaf_big":  # dark and glossy, pale middle rib and side veins
            vein = np.exp(-np.abs(np.mod(t * 13 - np.abs(d) * 1.1, 1) - 0.5) / 0.05) * 0.35
            c = np.array(rgb("#1f4a30")) * (1.0 + 0.30 * (1 - np.abs(d)) + 0.12 * wob)[..., None] * (1 + vein[..., None])
            rib = np.exp(-np.abs(d) / 0.045)[..., None]
            c = c * (1 - rib) + np.array(rgb("#a9bd7c")) * rib
        else:  # one rib of a cactus: t across the rib, d up
            c = np.array(rgb("#3f7350")) * (0.62 + 0.55 * np.sin(math.pi * t))[..., None]
            for j in range(11):
                spot = np.exp(-(((t - 0.5) / 0.10) ** 2 + ((d - (-0.95 + j * 0.19)) / 0.035) ** 2))[..., None]
                c = c * (1 - spot) + np.array(rgb("#efe6c8")) * spot
        return np.dstack([np.clip(c, 0, 1), np.ones((h, w))]).astype(np.float32)
    raise KeyError(name)


if __name__ == "__main__":
    from park_looks import LOOKS
    out = sys.argv[1] if len(sys.argv) > 1 else "checks/art_stickers.png"
    page = Image.new("RGB", (1800, 1500), (120, 120, 118))
    x = y = 12
    row = 0
    pal = LOOKS[sys.argv[2] if len(sys.argv) > 2 else "A"]["prints"]
    things = [(n, v[1] * 6, v[2] * 6) for n, v in STICKERS.items()] + [(f"deck_{k}", 116, 384) for k in range(3)]
    things += [(f"poster_{k}", int(v[0] * 1.7), int(v[1] * 1.7)) for k, v in enumerate([(120, 170), (105, 75), (70, 70), (140, 100), (75, 110), (110, 80), (80, 115), (130, 180), (95, 95)])]
    things += [("cover_4", 250, 320), ("tin_lid", 200, 200), ("box_a_front", 325, 100), ("box_b_front", 325, 100), ("sheet_a", 312, 232), ("sheet_b", 368, 264), ("cam_side", 336, 186), ("screen", 400, 225), ("note", 130, 130), ("leaf", 80, 80)]
    for n, w, h in things:
        im = Image.fromarray((draw(n, w, h, pal) * 255).astype(np.uint8), "RGBA")
        if x + w > 1790:
            x, y, row = 12, y + row + 10, 0
        page.paste(im, (x, y), im)
        x, row = x + w + 10, max(row, h)
    page.save(out)
