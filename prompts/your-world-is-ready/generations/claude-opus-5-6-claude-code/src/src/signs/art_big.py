"""The large LED pictures: puts the things drawn in Blender (cache/signs/parts) together with type. ./W -m 3 -t 2 -p src/signs/art_big.py [name ...]"""
import os
import sys

import numpy as np

from signs.art_small import ABR, ANT, ARCH, BAR, BASK, BEB, COR, INT, JOST, PAC, PLAY, PLAYI, rect
from signs.kit import Art, blur, fbm, film, have, lay, lin, load, lum, save, ss, vignette, words
from signs.spec import CACHE, S

DO = {}


def sign(f):
    DO[f.__name__] = f
    return f


def outline(a, t, f, cap, x, y, col, edge, w, drop=None, dropcol="#000000", **kw):
    """loud type: coloured letters, thick edge, hard shadow"""
    m = a.mask(t, f, cap, x, y, **kw)
    r = w * a.H
    e = np.clip((blur(m, r * .55) - .06) * 9, 0, 1)
    if drop:
        n = 10
        for i in range(n, 0, -1):
            d = np.roll(np.roll(e, int(drop[1] * a.H * i / n), 0), int(drop[0] * a.H * i / n), 1)
            a.over(dropcol, d)
    a.over(edge, e)
    a.over(col, m)
    a.box(t, m)
    return m


def merge(name, *layers, **kw):
    """the same layers once as one flat picture (for sheets, for q=draft, and if moves.py is missing)"""
    b = Art(name)
    b.a = layers[0].a.copy()
    for l in layers[1:]:
        b.a = b.a * (1 - l.al[..., None]) + l.a
        b.boxes += l.boxes
    b.boxes += layers[0].boxes
    b.save(**kw)


def photo(a, name, dev):
    q = load(name)[..., :3]
    q = np.concatenate([q, np.ones_like(q[..., :1])], -1)
    a.a = dev(lay(q, a.W, a.H, a.W * .5, a.H * .5, a.W * 1.002)[..., :3])
    return a


@sign
def chips():
    a = Art("chips")
    X, Y = a.xy
    k = a.W / a.H
    cx, cy = .62 * k, .52
    an = np.arctan2(X - cx, Y - cy)
    d = np.hypot(X - cx, Y - cy)
    ray = ss(np.sin(an * 16 + .4), -.07, .07)
    f = np.clip(1 - d / 1.35, 0, 1)[..., None]
    a.a = (lin("#ffb000") * f + lin("#ee7400") * (1 - f)) * (1 - ray[..., None]) + (lin("#ffd21e") * f + lin("#ffa008") * (1 - f)) * ray[..., None]
    dots = ((X * 46 + .5 * (np.floor(Y * 46) % 2)) % 1 - .5) ** 2 + ((Y * 46) % 1 - .5) ** 2
    a.over("#e24a00", np.clip((.42 * ss(d, .55, 1.5) - np.sqrt(dots)) * 14, 0, 1) * .55)
    c = Art("chips", clear=True)
    if have("chip"):
        c.part("chip", .655, .50, .70, rot=-6, dev=film(-.05, 1.08, 1.15, 5), shadow=(.012, .030, .020, .55))
    w = Art("chips", clear=True)
    if have("bag"):
        w.part("bag", .905, .62, .215, rot=8, dev=film(.0, 1.05, 1.1, 5), shadow=(.012, .02, .014, .5))
    outline(w, "NOW EVEN", ANT, .150, .045, .255, "#fff6da", "#b40f08", .012, (.010, .016), "#5e0503", align="l")
    outline(w, "BIGGER", ANT, .275, .040, .600, "#ffffff", "#c81008", .017, (.014, .024), "#5e0503", align="l")
    outline(w, "CHIPS.", ANT, .275, .040, .935, "#ffffff", "#c81008", .017, (.014, .024), "#5e0503", align="l")
    merge("chips", a, c, w)
    a.save("chips_back")
    c.save("chips_chip")
    w.save("chips_words")


@sign
def flame():
    a = Art("flame")
    dv = film(.1, 1.12, 1.06, 7)
    X, Y = a.xy
    k = (1 - ss(Y, .66, .945))[..., None]                                     # the picture ends above the lower edge: black before that

    def lay_(n):
        q = load(n)[..., :3]
        q = np.concatenate([q, np.ones_like(q[..., :1])], -1)
        return lay(q, a.W, a.H, a.W * .5, a.H * .455, a.W * 1.0)[..., :3]
    warm = np.array([1.0, .93, .80], np.float32)
    s = lay_("flame") * warm
    hot = np.maximum(s.min(-1) - 1.5, 0) * (Y < .45) * (X < .5 * a.W / a.H)            # the lens blooms round the candle
    halo = (blur(hot, .010 * a.H) * .22 + blur(hot, .045 * a.H) * .45)[..., None] * np.array([1.0, .50, .14], np.float32)
    s = s + halo
    a.a = vignette(dv(s) * k, .35, 2.5)
    w = Art("flame", clear=True)
    w.text("FLAME", COR, .088, .5, .885, "#f6d49a", wght=500, track=.30)
    w.text("you know you shouldn\u2019t.", COR, .0235, .5, .945, "#e2b777", wght=500, track=.03)
    merge("flame", a, w)
    a.save("flame_photo")
    w.save("flame_words")
    if have("flame_glow"):                                                     # the same with a brighter candle: moves.py goes softly to and fro between the two
        b = Art("flame")
        b.a = vignette(dv(s + lay_("flame_glow") * warm * .42 + halo * .5) * k, .35, 2.5)
        b.save("flame_high")


@sign
def coat():
    a = Art("coat", "#f4e9d8")
    if have("coat"):
        photo(a, "coat", film(-.55, 1.10, 1.04, 3))
    w = Art("coat", clear=True)
    w.text("HOLMWARD", JOST, .092, .058, .665, "#2a211b", wght=400, track=.16, align="l", fit=.445)
    w.text("It is colder than it looks.", JOST, .036, .060, .755, "#3a2f27", wght=400, track=.01, align="l")
    merge("coat", a, w, peak=.945)
    a.save("coat_photo", peak=.945)
    w.save("coat_words", peak=.945)


@sign
def top():
    a = Art("top", "#c8140c")
    if have("orbo"):
        photo(a, "orbo", film(.1, 1.1, 1.12, 5))
    w = Art("top", clear=True)
    outline(w, "ORBO", ARCH, .165, .5, .205, "#fff8ea", "#7d0806", .008, (.006, .012), "#4a0302", track=.0)
    w.text("There is another one inside.", JOST, .040, .5, .945, "#fff3dc", wght=600, fit=.9)
    merge("top", a, w, peak=.95)
    a.save("top_photo", peak=.95)
    w.save("top_words", peak=.95)


@sign
def soda():
    a = Art("soda")
    X, Y = a.xy
    k = a.W / a.H
    a.grad([(0, "#d8140d"), (.6, "#bd0d09"), (1, "#7e0605")])
    a.add("#ff5a34", np.exp(-(np.hypot(X - .78 * k, Y - .5) / .55) ** 2) * .55)
    r = np.random.default_rng(3)
    b = Art("soda")                                                           # bubbles out of focus; the picture repeats from top to bottom, moves.py lets it rise
    b.a[:] = 0
    for i in range(120):
        x, y, q = r.uniform(.42, 1.02) * k, r.uniform(0, 1), np.exp(r.normal(-3.9, .55))
        dy = (Y - y + .5) % 1 - .5
        e = np.hypot(X - x, dy) / q
        b.add("#ffb49a", (np.clip((1 - e) * q * a.H / 3, 0, 1) * (.10 + .30 * ss(e, .7, 1))) * r.uniform(.2, .8))
    w = Art("soda", clear=True)
    if have("can"):
        w.part("can", .800, .52, .40, rot=-11, dev=film(.1, 1.10, 1.12, 6), shadow=(-.03, .035, .035, .55))
    outline(w, "Fizzwick", PAC, .285, .335, .575, "#fff7e8", "#8c0705", .006, (.008, .014), "#5a0403", rot=5, fit=.58)
    w.text("NOW WITH LIQUID", BAR, .074, .335, .845, "#ffd9a8", track=.14, fit=.5)
    f = Art("soda")
    f.a = a.a + b.a
    merge("soda", f, w)
    a.save("soda_back")
    b.save("soda_bubbles")
    w.save("soda_words")


@sign
def phone():
    a = Art("phone")
    a.grad([(0, "#0f4aa8"), (.45, "#3f8fd8"), (1, "#bfe2f4")])
    if have("phone"):
        a.part("phone", .495, .505, 1.06, dev=film(.35, 1.05, 1.08, 6), shadow=(.012, .012, .014, .35))
    a.text("pane", JOST, .042, .5, .098, "#ffffff", wght=600, track=.02)
    a.text("Thinner", JOST, .034, .5, .905, "#0d3d86", wght=500, fit=.8)
    a.text("than air.", JOST, .034, .5, .955, "#0d3d86", wght=500, fit=.8)
    a.save(peak=.95)


@sign
def sneakers():
    def one(name, bg0, bg1, ink, hue):
        a = Art("sneakers")
        a.grad([(0, bg0), (1, bg1)])
        a.text("CLOMP", ARCH, .30, .5, .375, ink, track=.0, fit=.80)                 # clear space left and right, so that nobody looks for a letter that is cut off
        if have("shoe"):
            dv = film(.0, 1.10, 1.10, 5)

            def dev(x):
                y = dv(x)
                if hue:                                                       # the same shoe in blue: only what is orange changes
                    m = ss((y[..., 0] - np.maximum(y[..., 1], y[..., 2])) / np.maximum(y[..., 0], 1e-3), .30, .60)[..., None]
                    l = y[..., :1]
                    y = y * (1 - m) + np.concatenate([l * .05 + y[..., 1:2] * .4, l * .16 + y[..., 1:2] * .8, l * .72 + y[..., 1:2] * .3], -1) * m
                return y
            a.part("shoe", .630, .690, .70, rot=5, edge=.025, dev=dev, shadow=(.0, .02, .015, .25))
        for i, w in enumerate(("Left.", "Right.", "Repeat.")):
            a.text(w, INT, .058, .042, .60 + .125 * i, ink, wght=600, align="l")
        a.save(name)
    one(None, "#f7f6f2", "#dcdedf", "#17181b", 0)
    one("sneakers_b", "#ffd21c", "#f7b400", "#17181b", 1)


@sign
def watch():
    a = Art("watch", "#07090c")
    if have("watch"):
        photo(a, "watch", film(.1, 1.08, 1.0, 6))
    w = Art("watch", clear=True)
    w.text("TARDY", BASK, .080, .255, .43, "#e9dcc0", wght=400, track=.16, fit=.40)
    w.text("& SONS", BASK, .050, .255, .535, "#e9dcc0", wght=400, track=.16, fit=.40)
    w.text("Late since 1911", PLAYI, .040, .255, .635, "#cdbd9c", wght=400)
    merge("watch", a, w)
    a.save("watch_photo")
    w.save("watch_words")


@sign
def travel():
    a = Art("travel")
    a.grad([(0, "#3f8fc8"), (.55, "#bfe0ea"), (.56, "#2a9aa8"), (1, "#e9d5ab")])
    if have("travel"):
        photo(a, "travel", film(.0, 1.08, 1.12, 5))
    w = Art("travel", clear=True)
    w.text("ELSEWHERE", JOST, .135, .5, .27, "#ffffff", wght=700, track=.10, fit=.90)
    w.text("by Wednesday", JOST, .064, .5, .385, "#ffffff", wght=500, track=.03)
    merge("travel", a, w, peak=.96)
    a.save("travel_photo", peak=.96)
    w.save("travel_words", peak=.96)


@sign
def airline():
    a = Art("airline")
    a.grad([(0, "#0d3c8c"), (.6, "#6da6dc"), (1, "#f4e2cc")])
    if have("airline_sky"):
        photo(a, "airline_sky", film(.0, 1.05, 1.12, 5))
        q = (ss(a.xy[1], .44, .06) * .90)[..., None]                             # as if through a dark blue filter above: white letters need it
        a.a = a.a * (1 - q) + (lin("#0d469c") * .75 + a.a * lin("#5f9be0") * .25) * q
    w = Art("airline", clear=True)
    if have("airline_wing"):
        w.part("airline_wing", .5, .5, 1.0, dev=film(.0, 1.05, 1.05, 5))
    w.text("AEROVANE", JOST, .105, .5, .20, "#ffffff", wght=600, track=.14, fit=.86)
    w.text("Up, mostly.", JOST, .056, .5, .315, "#ffffff", wght=500)
    merge("airline", a, w, peak=.96)
    a.save("airline_sky", peak=.96)
    w.save("airline_front", peak=.96)


@sign
def earth():
    """only the words: white line under the globe (mask), and an own globe until the real one is there"""
    a = Art("earth", px=(2560, 1440))
    m = a.mask("Your world is ready.", INT, .0385, .5, .895, wght=400, track=.012)
    a.box("Your world is ready.", m)
    a.a = np.repeat(m[..., None], 3, -1)
    from signs.kit import faults, note
    note("texts", "earth", dict(ratio=a.W / a.H, inner=a.inner, boxes=a.boxes))
    save("earth_words", a.a, gain=0)
    print("\n".join(faults("earth")), "words", a.last)


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(DO)):
        DO[n]()
