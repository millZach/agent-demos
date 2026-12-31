"""The text on the ribbon under the big sign, one point per lamp:
    ./W -m 1 -t 1 -p src/city/strip.py      -> cache/city/strip_news.png + strip_news.json (read by hang.own_strip)
At 0 s of the film the whole sentence "ASTRONOMERS SAY EDGE OF UNIVERSE IS ..." stands complete on the ribbon, EDGE metres behind its left end; then it runs on at SPEED,
slow enough to be read while it passes. The letters are pressed together sideways until the sentence fits between the two ends. Everything else about the ribbon
(lamps, board, colours) comes from src/signs."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = os.environ.get("STRIP_FONT", "/root/worlds/src/common/fonts/BarlowCondensed-SemiBold.ttf")
OUT = os.environ.get("STRIP_OUT", "/root/worlds/cache/city/strip_news")
AMBER = (1.0, .37, .035)
PITCH, WINDOW, ROWS, EDGE = .0375, 19.4, 40, .25                                # EDGE: metres of black that stay free on both sides at 0 s
SPEED, CAP, SPACE, LETTER, MORE = .8, 18, 7, 2, 16      # m/s; lamps: height of capitals, between words, between letters; letters are drawn MORE times larger
JOKE = 'ASTRONOMERS SAY EDGE OF UNIVERSE IS "SURPRISINGLY STRAIGHT"'
ORDER = [JOKE, "LOCAL CAT DENIES EVERYTHING, PLANT IN STABLE CONDITION", "MOTHS ASKED TO STAY CALM ABOUT LAMPS", "EXPERTS: IT WAS LIKE THIS WHEN WE GOT HERE", "RAIN EXPECTED TO HAVE BEEN MADE UP"]
GAP = 56                                                                       # lamps between two pieces of news, a dot in the middle
DESC = 5

f0 = ImageFont.truetype(FONT, 1000)
F = ImageFont.truetype(FONT, int(round(CAP * MORE * 1000 / -f0.getbbox("H", anchor="ls")[1])))


def glyph(c, k):
    """one letter as lamps, k: how much narrower; the ink begins at the first lamp; no stroke thinner than two lamps, T and I exactly three"""
    if c == '"':
        a = np.zeros((CAP + DESC, 6), bool)
        a[:5, [0, 1, 4, 5]] = True
        return a
    x0, _, x1, _ = F.getbbox(c, anchor="ls")
    n = 3 if c == "I" else max(1, int(round((x1 - x0) * k / MORE)))
    n += (n + 1) % 2 if c in "AVTYMW" else 0
    im = Image.new("L", (x1 - x0, (CAP + DESC) * MORE))
    ImageDraw.Draw(im).text((-x0, CAP * MORE), c, font=F, fill=255, anchor="ls")
    a = np.asarray(im.resize((n, CAP + DESC), Image.BOX)) > 120
    if c == "T":
        a = np.zeros_like(a)
        a[:3] = True
        a[3:CAP, n // 2 - 1:n // 2 + 2] = True
        return a
    p = np.pad(a, ((0, 0), (1, 1)))
    lone = a & ~p[:, :-2] & ~p[:, 2:]
    b = a.copy()
    b[:, 1:] |= lone[:, :-1]
    x = np.where(b.any(0))[0]                                                  # only the drawn width counts, so that all gaps are equal
    return b[:, x[0]:x[-1] + 1]


def line(t, k):
    """the same gap of LETTER lamps between all letters, measured at the ink"""
    out = []
    for w in t.split(" "):
        for c in w:
            out += [glyph(c, k), np.zeros((CAP + DESC, LETTER), bool)]
        out[-1] = np.zeros((CAP + DESC, SPACE), bool)
    return np.hstack(out[:-1])


want = (WINDOW - 2 * EDGE) / PITCH
k = max((k for k in np.arange(.6, 1.01, .01) if line(JOKE, k).shape[1] <= want), default=None)
if k is None:
    sys.exit("does not fit: smaller CAP or SPACE")
parts, x, top = [], 0, (ROWS - CAP) // 2
for t in ORDER:
    a = line(t, k)
    gap = np.zeros((CAP + DESC, GAP), bool)
    m = GAP // 2
    gap[CAP // 2 - 2:CAP // 2 + 2, m - 2:m + 2] = True
    parts += [a, gap]
b = np.hstack(parts)
a = np.zeros((ROWS, b.shape[1]), bool)
a[top:top + b.shape[0]] = b[:ROWS - top]
w = line(JOKE, k).shape[1]
at0 = -EDGE                                                                    # at 0 s the sentence begins EDGE behind the left end
lin = np.array(AMBER)
s = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
Image.fromarray(np.rint(a[..., None] * s * 255).astype(np.uint8)).save(OUT + ".png")
json.dump(dict(pitch=PITCH, speed=SPEED, at0=round(at0, 4)), open(OUT + ".json", "w"))
print(f"letters x {k:.2f}, joke {w * PITCH:.2f} m, strip {a.shape[1] * PITCH:.1f} m, speed {SPEED:.2f} m/s, left end stands at {at0:.2f}")
for q in (-2.0, 0.0, .75, 1.5, 2.5):
    left = -(at0 + SPEED * q)
    print(f"  {q} s: sentence from {left:.2f} to {left + w * PITCH:.2f} of {WINDOW} m")
