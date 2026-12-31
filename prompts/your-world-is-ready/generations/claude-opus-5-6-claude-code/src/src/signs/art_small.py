"""The small signs: light boxes, marquees, neon. Only numpy and type. ./W -m 2 -t 2 -p src/signs/art_small.py [name ...]"""
import sys

import numpy as np

from signs.kit import Art, blur, fbm, lin, lum, ss, tubes, save, vignette
from signs.spec import S

ANT, BAR, BEB, PLAY, PLAYI, LIME, PAC, JOST, ABR, ARCH, INT, COR, BASK, RYE, YES = (
    "Anton-Regular.ttf", "BarlowCondensed-SemiBold.ttf", "BebasNeue-Regular.ttf", "PlayfairDisplay.ttf", "PlayfairDisplay-Italic.ttf", "Limelight-Regular.ttf",
    "Pacifico-Regular.ttf", "Jost.ttf", "AbrilFatface-Regular.ttf", "ArchivoBlack-Regular.ttf", "Inter.ttf", "CormorantGaramond.ttf", "LibreBaskerville.ttf", "Rye-Regular.ttf", "YesevaOne-Regular.ttf")
DO = {}


def sign(f):
    DO[f.__name__] = f
    return f


def rect(a, x0, x1, y0, y1, r=0.0, soft=1.5):
    """mask of a rounded rectangle; x in parts of the width, y in parts of the height, r in parts of the height"""
    X, Y = a.xy
    k = a.W / a.H
    cx, cy, hx, hy = (x0 + x1) / 2 * k, (y0 + y1) / 2, (x1 - x0) / 2 * k, (y1 - y0) / 2
    dx, dy = np.abs(X - cx) - hx + r, np.abs(Y - cy) - hy + r
    d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    return np.clip(.5 - d * a.H / soft, 0, 1)


def frame_lines(a, col, ins, th, r=.0, k=1.0):
    """thin line round the picture; ins and th in parts of the height"""
    q = a.H / a.W
    e = ins + th
    a.inner = (max(a.inner[0], e * q), min(a.inner[1], 1 - e * q), max(a.inner[2], e), min(a.inner[3], 1 - e))
    o = rect(a, ins * q, 1 - ins * q, ins, 1 - ins, r) - rect(a, (ins + th) * q, 1 - (ins + th) * q, ins + th, 1 - ins - th, max(0, r - th))
    a.over(col, np.clip(o, 0, 1) * k)


# ------------------------------------------------------------ changeable letters on a theatre marquee
def board(name, rows, seed, bg="#fbf3e2", tracks=(), yellow=.10):
    """rows: [(words, font, height of the capitals, baseline, colour, centre x, track)] every letter is a tile that hangs in rails"""
    a = Art(name, bg)
    w, h = S[name][:2]
    r = np.random.default_rng(seed)
    from signs.kit import capratio, font, shift
    X, Y = a.xy
    a.inner = (.025 * a.H / a.W * 2, 1 - .025 * a.H / a.W * 2, 0, 1)
    for y in tracks:                                                         # rails: a thin shadow line, a light one under it
        a.a *= (1 - .32 * np.exp(-((Y - y) / .0045) ** 2) - .10 * np.exp(-((Y - y - .012) / .010) ** 2))[..., None]
    ink = np.zeros((a.H, a.W), np.float32)
    for t, f, cap, y, col, cx, tr in rows:
        px = cap * a.H / capratio(f)
        F = font(f, int(px))
        adv = [F.getlength(c) + tr * px for c in t]
        x = cx * a.W - (sum(adv) - tr * px) / 2
        a.boxes.append((t, float(x / a.W), float((x + sum(adv) - tr * px) / a.W), y - cap, y, cap))
        for c, d in zip(t, adv):
            if c != " ":
                m = np.zeros((a.H, a.W), np.float32)
                from PIL import Image, ImageDraw
                n = int(px * 1.7)
                im = Image.new("L", (n * 2, n * 2))
                flip = c == "\u0001"
                ImageDraw.Draw(im).text((n - F.getlength(c), n * 1.25), c, font=font(f, int(px) * 2), fill=255, anchor="ls")
                im = im.rotate(float(r.normal(0, .55)), Image.BICUBIC).resize((n, n), Image.LANCZOS)
                q = np.asarray(im, np.float32) / 255
                mx, my = x + d / 2 - n / 2 + r.normal(0, .010) * px - tr * px / 2, y * a.H - n * .625 + r.normal(0, .006) * px
                # only a window of the picture is touched
                x0, y0 = int(mx), int(my)
                sub = shift(q, n + 2, n + 2, mx - x0, my - y0)
                xa, xb, ya, yb = max(0, x0), min(a.W, x0 + n + 2), max(0, y0), min(a.H, y0 + n + 2)
                s = np.clip(sub[ya - y0:yb - y0, xa - x0:xb - x0], 0, 1)[..., None]
                tone = float(r.uniform(.0, .05))
                a.a[ya:yb, xa:xb] = a.a[ya:yb, xa:xb] * (1 - s * (1 - tone * .5)) + lin(col) * s * (1 + tone * 3)
                # edge of the clear tile
                tx0, tx1 = int(mx + n / 2 - d / 2), int(mx + n / 2 + d / 2)
                for q_ in (tx0, tx1):
                    if 0 < q_ < a.W - 1:
                        a.a[int((y - cap * 1.12) * a.H):int((y + cap * .10) * a.H), q_:q_ + 1] *= .93
            x += d
    a.a = tubes(a.a, w, h, seed, "h", .30, .13, yellow, 6)
    a.save(peak=.94)


@sign
def marquee():
    board("marquee", [("THE NEST WITHIN", ANT, .36, .515, "#15100f", .5, .035), ("NOW IN ITS 9TH LEVEL", BAR, .20, .86, "#b0140c", .5, .05)], 4, tracks=(.055, .555, .60, .915))


@sign
def marqueeside():
    board("marqueeside", [("THE NEST", ANT, .29, .44, "#15100f", .5, .03), ("TONIGHT 8 PM", BAR, .19, .82, "#b0140c", .5, .02)], 9, tracks=(.06, .485, .53, .90))


@sign
def play():
    a = Art("play", "#f6ead2")
    frame_lines(a, "#3a1518", .055, .012)
    frame_lines(a, "#3a1518", .085, .005)
    a.text("ALL MY LIDS", PLAY, .33, .5, .56, "#1b1316", wght=800, track=.015, fit=.60)
    a.text("a play in one click", PLAYI, .115, .5, .835, "#8c1616", wght=600, track=.01)
    for x, t, y in ((.110, "Thirty", .40), (.110, "years", .535), (.110, "running late", .67)):
        a.text(t, PLAYI, .066, x, y, "#1b1316", wght=500)
    for y, t in ((.40, "Everyone"), (.535, "closes"), (.67, "eventually")):
        a.text(t, PLAYI, .066, .890, y, "#1b1316", wght=500)
    a.a = tubes(a.a, 8.8, 1.8, 12, "h", .32, .11, .12, 4)
    a.save(peak=.94)


@sign
def playside():
    a = Art("playside", "#f6ead2")
    frame_lines(a, "#3a1518", .055, .012)
    frame_lines(a, "#3a1518", .085, .005)
    a.text("ALL MY LIDS", PLAY, .24, .5, .50, "#1b1316", wght=800, track=.02, fit=.82)
    a.text("a play in one click", PLAYI, .115, .5, .74, "#8c1616", wght=600, fit=.8)
    a.a = tubes(a.a, 3, 1.8, 13, "h", .32, .11, .12, 3)
    a.save(peak=.94)


# ------------------------------------------------------------ light boxes
@sign
def pizza():
    a = Art("pizza", "#c3170d")
    X, Y = a.xy
    k = a.W / a.H
    a.grad([(0, "#d21d10"), (.7, "#c1150c"), (1, "#8f0c08")])
    # a slice: crust, cheese, pepperoni, all flat like on a cheap printed sheet
    cx, top, bot = .5 * k, .075, .47
    v = (Y - top) / (bot - top)
    hw = .255 * (1 - v) + .004
    n = (fbm(a.H, a.W, 80, 4, .5, 3) - .5) * .02
    sl = np.clip((hw - np.abs(X - cx) + n) * a.H / 1.5, 0, 1) * (v > .05) * (v < 1.0)
    drip = np.clip((hw * .9 - np.abs(X - cx) + n * 1.2) * a.H / 1.5, 0, 1) * (v > .1) * (v < .98)
    a.over("#d98a2e", sl)
    a.over("#f6c343", drip)
    a.over("#fbdc7c", drip * ss(fbm(a.H, a.W, 70, 3, .5, 5), .5, .7) * .7)
    cr = np.clip((.034 - np.hypot((X - cx) / 8.0, Y - top - .022 - (X - cx) ** 2 * .35) + n * .3) * a.H / 1.5, 0, 1)
    a.over("#a8571a", cr)
    a.over("#cf8234", np.clip((.022 - np.hypot((X - cx) / 11, Y - top - .016 - (X - cx) ** 2 * .35)) * a.H / 3, 0, 1))
    for px, py, r in ((-.09, .19, .036), (.07, .17, .034), (.0, .265, .034), (.055, .31, .024), (-.04, .335, .025)):
        d = np.hypot(X - cx - px, (Y - py) * 1.12) + n * .35
        a.over("#7e1009", np.clip((r - d) * a.H / 1.5, 0, 1))
        a.over("#b3261a", np.clip((r * .86 - d) * a.H / 3, 0, 1))
    a.text("PIZZA", ANT, .145, .5, .665, "#fff3cf", fit=.86, track=.01)
    a.over("#ffd21e", rect(a, .07, .93, .70, .925, .02))
    a.text("$1.25", ANT, .150, .5, .890, "#b5120a", fit=.74, on=True)               # the old price
    from PIL import Image
    st = Art("pizza", "#fff6d8", px=(820, 330))                                 # the new one: printed on a sheet of its own, stuck over it, not quite straight
    st.a *= (.90 + .10 * fbm(330, 820, 160, 4, .5, 6))[..., None]
    st.text("$1.50", ANT, .74, .5, .87, "#c21108", fit=.86)
    al = np.ones((330, 820), np.float32)
    yy, xx = np.mgrid[0:330, 0:820].astype(np.float32)
    fold = (820 - xx) + yy                                                     # upper right corner has come off and hangs forward
    al = np.clip(fold - 96, 0, 1) * al
    st.a *= (1 - .30 * np.exp(-np.maximum(fold - 96, 0) / 26))[..., None]
    q = np.concatenate([st.a * al[..., None], al[..., None]], -1)
    from signs.kit import lay
    p = lay(q, a.W, a.H, .475 * a.W, .822 * a.H, .74 * a.W, rot=3.2)
    m = np.clip(p[..., 3:], 0, 1)
    sh = blur(np.roll(np.roll(m[..., 0], int(.008 * a.H), 0), int(.006 * a.H), 1), .005 * a.H)
    a.a *= (1 - .62 * sh * (1 - m[..., 0]))[..., None]
    a.a = a.a * (1 - m) + p[..., :3]
    fl = np.zeros((330, 820), np.float32) + np.clip(97 - np.abs(fold - 96) , 0, 1) * (fold > 96) * (fold < 170) * (xx > 640) * (yy < 160) * 0
    a.boxes.append(("$1.50", .12, .83, .75, .895, .12))
    a.a = tubes(a.a, 1.3, 2.2, 5, "v", .30, .16, .10, 5)
    a.save(peak=.90)


@sign
def deli():
    a = Art("deli", "#0b5a31")
    a.grad([(0, "#0e6c3b"), (1, "#0a5230")])
    frame_lines(a, "#f4e7bd", .07, .022)
    a.text("GOOD ENOUGH DELI", ANT, .42, .5, .69, "#fff5d6", track=.015, fit=.545)
    for x, t in ((.115, ("HOT SOUP", "WARM SOUP")), (.885, ("OPEN 24 HRS", "MOST DAYS"))):
        a.text(t[0], BAR, .15, x, .46, "#ffd65a", track=.02)
        a.text(t[1], BAR, .15, x, .72, "#fff5d6", track=.02)
    a.a = tubes(a.a, 7, 1.1, 21, "h", .36, .17, .12, 5, dead={(1, 4)})
    a.save(peak=.90)


@sign
def parking():
    a = Art("parking", "#12389c")
    a.grad([(0, "#1645b4"), (1, "#0f2f86")])
    a.over("#ffffff", rect(a, .10, .90, .045, .40, .055))
    a.text("P", ARCH, .245, .5, .345, "#12389c")
    a.text("PARK", ANT, .105, .5, .545, "#ffffff", track=.03, fit=.8)
    a.text("$38", ANT, .155, .5, .745, "#ffd22e", fit=.8)
    a.text("FIRST 11 MIN", BAR, .045, .5, .825, "#ffffff", fit=.84)
    a.over("#ffd22e", rect(a, .10, .90, .862, .945, .01))
    a.text("IN  \u2192" if False else "ENTER", BAR, .047, .5, .928, "#0f2f86", track=.12)
    a.a = tubes(a.a, 1.1, 2.6, 8, "v", .30, .15, .08, 4)
    a.save(peak=.90)


@sign
def shoes():
    a = Art("shoes", "#efe0ba")
    a.grad([(0, "#f3e6c6"), (1, "#e9d7ab")])
    frame_lines(a, "#7c1610", .075, .020)
    a.text("GRUBER'S", LIME, .38, .045, .69, "#7c1610", track=.01, align="l", fit=.45)
    a.text("SHOES", LIME, .38, .84, .69, "#23120e", track=.01, align="r", fit=.32)
    a.text("SINCE", BAR, .13, .905, .47, "#7c1610", track=.05)
    a.text("1938", BAR, .20, .905, .74, "#7c1610", track=.02)
    # cracked, faded paint of an old sheet
    n = fbm(a.H, a.W, 90, 6, .62, 3)
    a.a = a.a + (lin("#efe0ba") * .95 - a.a) * (ss(n, .64, .80) * .22)[..., None]
    a.a = tubes(a.a, 9, 1.5, 33, "h", .42, .22, .22, 9, edge=.5, dead={(0, 1), (2, 5)})
    a.save(peak=.86)


@sign
def optic():
    a = Art("optic", "#f8f9f6")
    a.grad([(0, "#fbfbf8"), (1, "#eef2f2")])
    y = .0
    for t, c, yb in (("L", .115, .155), ("OOK", .078, .275), ("CLOSER", .056, .37), ("THEREISMO", .040, .447), ("REINHERETHAN", .029, .508), ("YOUTHINKYOUSEE", .0215, .556)):
        a.text(t, ARCH, c, .5, yb, "#16181c", track=.22, fit=.79)
        a.text(str({.115: 1, .078: 2, .056: 3, .040: 4, .029: 5, .0215: 6}[c]), BAR, .014, .052, yb, "#8b9096")
    X, Y = a.xy
    a.over("#d4261c", rect(a, .08, .92, .465, .4695, .0) * 0 + rect(a, .08, .92, .578, .5835))
    a.over("#1c7a4a", rect(a, .08, .92, .592, .5975))
    a.over("#0f4f6e", rect(a, .0, 1.0, .665, 1.0))
    a.text("See better.", JOST, .062, .5, .775, "#ffffff", wght=500, fit=.8)
    a.text("Or see this.", JOST, .062, .5, .868, "#ffffff", wght=500, fit=.8, a=.62)
    a.text("EYES EXAMINED  \u00b7  2ND FLOOR", BAR, .020, .5, .945, "#bfe2ee", track=.05, fit=.84)
    a.a = tubes(a.a, 1.9, 3.4, 15, "v", .30, .09, .05, 3)
    a.save(peak=.93)


@sign
def bank():
    a = Art("bank", "#0f5236")
    a.grad([(0, "#12603f"), (1, "#0b412b")])
    X, Y = a.xy
    k = a.W / a.H
    for i, r in enumerate((.105, .068, .034)):                                 # three rings that touch at the foot: something in something in something
        d = np.hypot(X - .5 * k, Y - (.245 - r + .105 - .105))
        a.over("#f0e6c4", np.clip((.0065 - np.abs(d - r)) * a.H / 1.5, 0, 1))
    a.text("SECOND", BASK, .036, .5, .345, "#f3ead0", wght=700, track=.12, fit=.76)
    a.text("MUTUAL", BASK, .036, .5, .405, "#f3ead0", wght=700, track=.12, fit=.76)
    a.over("#f3ead0", rect(a, .36, .64, .455, .4575))
    a.text("Money.", PLAY, .050, .5, .635, "#ffffff", wght=500, fit=.8)
    a.text("Probably.", PLAYI, .050, .5, .725, "#ffffff", wght=500, fit=.8)
    a.text("Member of itself", JOST, .0145, .5, .935, "#b9d3c0", wght=400, track=.04)
    a.a = tubes(a.a, 2.6, 7, 17, "v", .32, .12, .06, 5)
    a.save(peak=.90)


@sign
def poster():
    a = Art("poster", "#101a3c")
    a.grad([(0, "#0d1534"), (.55, "#24335f"), (1, "#5b5f86")])
    X, Y = a.xy
    k = a.W / a.H
    n = fbm(a.H, a.W, 260, 6, .55, 8, (.5, 1.6))
    a.over("#9aa0bd", ss(n + (Y - .75) * .9, .55, 1.0) * .55)
    d = np.hypot(X - .5 * k, Y - .47)                                          # a moon with a duvet pulled up to its chin
    m = np.clip((.165 - d) * a.H / 1.5, 0, 1)
    sh = np.clip((X - .5 * k) * -2.2 + (.47 - Y) * 1.6 + np.sqrt(np.clip(.165 ** 2 - d ** 2, 0, 1)) * 5.0, 0, 1)
    tex = fbm(a.H, a.W, 120, 6, .55, 9)
    a.add("#ffe9bd", np.exp(-np.maximum(d - .165, 0) / .05) * .10 * (1 - m))
    a.over(lin("#f6e6c6") * (sh * (1 - .28 * ss(tex, .45, .75)))[..., None], m)
    wave = .545 + .012 * np.sin(X * 17 + 1) + .008 * np.sin(X * 31)
    fold = .5 + .5 * np.sin((Y - wave) * 60 + 3 * np.sin(X * 9) + 5 * fbm(a.H, a.W, 200, 3, .5, 10))
    q = np.clip((Y - wave) * a.H / 2, 0, 1)
    a.over(lin("#3d5597") * (.55 + .45 * ss(fold, 0, 1) * np.exp(-(Y - wave) * 3))[..., None], q)
    a.over("#e9e4d8", q * np.clip((wave + .035 - Y) * a.H / 2, 0, 1) * (.85 + .15 * fold))
    a.text("Sleep in 11 s.", JOST, .047, .5, .175, "#fff6e2", wght=500, fit=.84)
    a.text("You won't notice a thing.", JOST, .0205, .5, .225, "#fff6e2", wght=400, a=.8)
    a.text("DORMALUX", JOST, .026, .5, .90, "#fff6e2", wght=600, track=.32)
    a.text("the mattress inside the mattress", JOST, .0145, .5, .937, "#fff6e2", wght=400, track=.02, a=.85)
    a.a = tubes(a.a, 1.08, 1.8, 19, "v", .27, .10, .06, 4)
    a.save(peak=.88)


# ------------------------------------------------------------ neon and bulbs
def tube_of(m, r):
    """line along the inside of a letter: m its mask, r how far inside (points)"""
    b = blur(m, r)
    lo = blur(b, r * .25)
    return np.exp(-((lo - .80) / .105) ** 2) * (m > .02)


def glow(line, col, W, s):
    """light of a gas tube: white-hot core, coloured skin, wide weak shine on the sheet behind. s = thickness in points"""
    core = blur(line, s * .22)
    skin = blur(line, s * .8)
    wide = blur(line, s * 5)
    far = blur(line, s * 16)
    c = lin(col)
    hot = c * .72 + np.array([.20, .11, .06], np.float32)
    return core[..., None] * hot * 1.1 + skin[..., None] * c * .85 + wide[..., None] * c * .55 + far[..., None] * c * .42


def enamel(a, col, seed, rust=.5):
    """painted sheet metal that has hung outside for eighty years"""
    H, W = a.H, a.W
    n = fbm(H, W, W * .8, 6, .58, seed)
    a.a = a.a * 0 + lin(col) * (.75 + .5 * n)[..., None]
    run = fbm(H, W, 60, 5, .6, seed + 1, (9, .5))
    a.over("#2b0f06", ss(run * .6 + n * .4, .52, .78) * rust * .8)
    _, Y = a.xy
    p = H / max(2, round(H / W / 1.1))
    s = (Y * H / p) % 1
    a.a *= (1 - .5 * np.exp(-(np.minimum(s, 1 - s) * p / 2.2) ** 2))[..., None]        # joints between the sheets
    return a


def lamps(a, P, r, on=None):
    """round bulbs at the points P (in points): glass ball with a hot middle, shine on the sheet round it"""
    y, x = np.mgrid[0:a.H, 0:a.W].astype(np.float32)
    o = np.zeros((a.H, a.W), np.float32)
    for i, (px, py) in enumerate(P):
        k = 1.0 if on is None else on[i]
        q = int(r * 9)
        x0, x1, y0, y1 = max(0, int(px) - q), min(a.W, int(px) + q), max(0, int(py) - q), min(a.H, int(py) + q)
        d2 = ((x[y0:y1, x0:x1] - px) ** 2 + (y[y0:y1, x0:x1] - py) ** 2) / r ** 2
        o[y0:y1, x0:x1] += k * (np.clip(1.25 - d2, 0, 1) * 1.0 + .20 / (1 + d2) ** 1.5 * np.clip(1 - d2 / 80, 0, 1))
    return o


@sign
def hotel():
    a = Art("hotel", px=(600, 4636))
    enamel(a, "#3a0b0c", 3)
    X, Y = a.xy
    line = np.zeros((a.H, a.W), np.float32)
    face = np.zeros_like(line)
    for i, c in enumerate("HOTEL"):
        m = a.mask(c, BEB, .098, .5, .155 + i * .150)
        face = np.maximum(face, m)
        line = np.maximum(line, tube_of(m, a.W * .020) * (1.0 if c != "T" else .93))
    a.over("#c9b79a", face * .55)
    a.over("#160405", np.clip(blur(face, 7) - face, 0, 1) * .9)
    rim = rect(a, .045, .955, .006, .994, .012) - rect(a, .075, .925, .0095, .9905, .010)
    a.over("#9b7c4c", np.clip(rim, 0, 1))
    m = a.mask("ODD", BEB, .034, .5, .905)
    a.over("#160405", rect(a, .13, .87, .845, .93, .012))
    P = []
    sp = a.W * .098
    for y in np.arange(sp * .7, a.H - sp * .4, sp):
        P += [(a.W * .060, y), (a.W * .940, y)]
    for x in np.arange(a.W * .15, a.W * .9, sp):
        P += [(x, a.H * .0078), (x, a.H * .9922)]
    r = np.random.default_rng(5)
    on = np.where(r.random(len(P)) < .06, 0.0, r.uniform(.8, 1.0, len(P)))
    base = a.a.copy()
    a.a = a.a + glow(line, "#ff2a12", a.W, 9)
    a.a = a.a + glow(tube_of(m, a.W * .011), "#ffa63a", a.W, 6)
    a.a = a.a + lamps(a, P, a.W * .014, on)[..., None] * lin("#ffc37a") * 1.1
    a.save(peak=.95)


@sign
def bar():
    a = Art("bar", px=(700, 2141))
    enamel(a, "#101417", 8, .3)
    line = np.zeros((a.H, a.W), np.float32)
    for i, c in enumerate("BAR"):
        m = a.mask(c, BEB, .185, .5, .25 + i * .225)
        line = np.maximum(line, tube_of(m, a.W * .026))
    m = a.mask("downstairs", PAC, .040, .5, .815, rot=4, fit=.82)
    X, Y = a.xy
    k = a.W / a.H
    ar = np.zeros_like(line)
    for (x0, y0), (x1, y1) in (((.5, .855), (.5, .955)), ((.42, .918), (.5, .955)), ((.58, .918), (.5, .955))):
        dx, dy = (x1 - x0) * k, y1 - y0
        u = np.clip(((X - x0 * k) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(X - x0 * k - u * dx, Y - y0 - u * dy)
        ar = np.maximum(ar, np.exp(-(d / .0030) ** 2))
    a.a = a.a + glow(line, "#ff5a1c", a.W, 9) + glow(np.clip(m, 0, 1) * .8, "#ffd9a0", a.W, 4) + glow(ar, "#39c8ff" if False else "#ff5a1c", a.W, 6)
    a.save(peak=.95)


@sign
def musical():
    a = Art("musical", px=(1000, 3333))
    X, Y = a.xy
    k = a.W / a.H
    an = np.arctan2(X - .5 * k, 1.02 - Y)
    ray = ss(np.sin(an * 34), -.12, .12)
    v = np.clip(Y, 0, 1)[..., None]
    a.a = (lin("#ffb716") * (1 - v) + lin("#f08a08") * v) * (1 - ray[..., None]) + (lin("#ffd65a") * (1 - v) + lin("#f7ac1c") * v) * ray[..., None]
    a.over("#7d0d0a", rect(a, 0, 1, 0, 1) - rect(a, .085, .915, .0255, .9745, .02))
    for i, c in enumerate("NEST!"):
        y = .165 + i * .142
        m = a.mask(c, LIME, .098, .5, y)
        a.over("#5c0705", np.clip(a.mask(c, LIME, .098, .53, y + .006), 0, 1))
        a.over("#c01510", m)
    # three eggs, one inside the other
    for r, c in ((.055, "#fff4d6"), (.036, "#c01510"), (.020, "#fff4d6")):
        e = np.hypot((X - .5 * k) / .80, (Y - (.868 - r)) * (1 - .18 * (Y - .84) / .05))
        a.over("#5c0705", np.clip((r + .003 - e) * a.H / 1.5, 0, 1))
        a.over(c, np.clip((r - e) * a.H / 1.5, 0, 1))
    a.text("THE MUSICAL", BAR, .0165, .5, .921, "#5c0705", track=.06, fit=.72)
    a.text("INSIDE THE MUSICAL", BAR, .0110, .5, .944, "#5c0705", track=.05, fit=.72)
    P = []
    sp = a.W * .085
    nx, ny = int(a.W * .915 / sp), int(a.H * .974 / sp)
    for x in np.linspace(a.W * .0425, a.W * .9575, nx + 1):
        P += [(x, a.H * .0128), (x, a.H * .9872)]
    for y in np.linspace(a.H * .0128, a.H * .9872, ny + 1)[1:-1]:
        P += [(a.W * .0425, y), (a.W * .9575, y)]
    r = np.random.default_rng(7)
    on = np.where(r.random(len(P)) < .03, 0.0, r.uniform(.85, 1.0, len(P)))
    a.a = a.a * .92 + lamps(a, P, a.W * .0165, on)[..., None] * lin("#ffd79a") * 1.2
    a.save(peak=.94)


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(DO)):
        DO[n]()
