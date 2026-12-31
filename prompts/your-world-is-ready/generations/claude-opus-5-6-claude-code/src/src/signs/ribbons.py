"""Strips for the running ribbons, one point per lamp: ./W -m 1 -t 1 -p src/signs/ribbons.py"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from signs.kit import capratio, lin, note, save
from signs.spec import FONTS

AMBER = (1.0, .37, .035)
RED, GREEN, WHITE = (1.0, .05, .02), (.10, .95, .16), (.9, .92, .95)


def strip(name, parts, rows, cap, font, pitch, speed, gap=0, mark=None, window=0, right=None):
    """parts: [(text, colour)] one after the other; cap: height of the capitals in lamps; mark: the end of this text stands `right` metres left of the
    right end of the window (width `window`) at t = 0"""
    f = ImageFont.truetype(FONTS + font, int(round(cap / capratio(font))))
    xs, x = [], 0
    ends = {}
    for t, c in parts:
        xs.append(x)
        x += int(round(f.getlength(t))) + gap
        ends[t] = x
    W = int(x)
    a = np.zeros((rows, W, 3), np.float32)
    base = (rows + cap) // 2
    for (t, c), q in zip(parts, xs):
        im = Image.new("1", (W, rows))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((q, base), t, font=f, fill=1, anchor="ls")
        a[np.asarray(im)] = c
    save("strip_" + name, a)
    at0 = 0.0
    if mark:
        at0 = ends[mark] * pitch - window + (right or 0)
    note("ribbons", name, dict(pitch=pitch, speed=speed, at0=at0))
    print(name, "strip", W * pitch, "m, stands at", round(at0, 2), {k[:20]: round(v * pitch, 1) for k, v in list(ends.items())[:8]})


SEP = "   \u2022   "
H = ["ASTRONOMERS SAY EDGE OF UNIVERSE IS \"SURPRISINGLY STRAIGHT\"", "LOCAL CAT DENIES EVERYTHING, PLANT IN STABLE CONDITION", "MOTHS ASKED TO STAY CALM ABOUT LAMPS",
     "RAIN EXPECTED TO HAVE BEEN MADE UP", "EXPERTS: IT WAS LIKE THIS WHEN WE GOT HERE"]


def news(order):
    o = []
    for i in order:
        o += [(H[i], AMBER), (SEP, AMBER)]
    return o


strip("news", news([3, 0, 1, 2, 4]), 24, 14, "BarlowCondensed-SemiBold.ttf", .0625, 2.4, mark=H[0], window=19.4, right=-1.6)
strip("news3", news([1, 2, 4, 3]), 24, 16, "BarlowCondensed-SemiBold.ttf", .050, 1.9)
strip("ticker", news([2, 3, 4, 1]), 24, 16, "BarlowCondensed-SemiBold.ttf", .0625, 2.2)
T = [("LNR", "41.20", "+0.35"), ("OLO", "7.77", "-1.14"), ("MTH", "118.02", "+2.60"), ("NEST", "88.88", "+8.88"), ("LID", "3.10", "-0.42"), ("WRLD", "0.99", "-0.01"), ("GRKL", "26.45", "+1.05"), ("DUST", "14.06", "+0.02"),
     ("REEF", "61.70", "-2.20"), ("PIXL", "0.0056", "+0.0001"), ("ODD", "13.13", "-0.13"), ("SOUP", "9.40", "+0.15")]
P = []
for a, b, c in T:
    u = c[0] == "+"
    P += [(a + " ", WHITE), (b + " ", AMBER), (("\u25b2" if False else "+" if u else "\u2212") + c[1:] + "      ", GREEN if u else RED)]
strip("news2", P, 26, 16, "BarlowCondensed-SemiBold.ttf", .050, 1.7)
strip("loans", [("WE BUY GOLD & TIME", AMBER)], 28, 14, "BarlowCondensed-SemiBold.ttf", .050, 0.0, mark="WE BUY GOLD & TIME", window=8, right=.0)
