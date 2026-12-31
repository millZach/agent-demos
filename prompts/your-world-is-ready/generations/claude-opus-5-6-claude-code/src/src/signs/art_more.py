"""Second round, lettering only: small signs for the places where a second or third copy of a large advertisement used to hang, so that nothing is seen twice in one view.
./W -m 3 -t 2 -p src/signs/art_more.py [name ...]"""
import sys

import numpy as np

from signs.art_small import ABR, ANT, ARCH, BAR, BASK, BEB, COR, INT, JOST, LIME, PAC, PLAY, PLAYI, enamel, frame_lines, glow, lamps, rect, tube_of
from signs.kit import Art, blur, fbm, lin, ss, tubes, vignette

DO = {}


def sign(f):
    DO[f.__name__] = f
    return f


def paper(a, seed, k=.05):
    """a printed sheet is never one flat colour"""
    a.a = a.a * (1 + k * (fbm(a.H, a.W, a.H * .7, 5, .55, seed) - .5) * 2)[..., None]


@sign
def longstory():
    """tall: the words run down the whole front, the end is one small word"""
    a = Art("longstory", "#b4492c")
    a.grad([(0, "#c0532f"), (1, "#a33f29")])
    paper(a, 4)
    b = Art("longstory", px=(a.H, a.W))                                      # written lying down, then turned
    m = np.rot90(b.mask("LONG STORY", ANT, .56, .425, .715, fit=.77), -1)
    a.over("#f6e6c8", m)
    r, c = np.nonzero(m.max(1) > .15)[0], np.nonzero(m.max(0) > .15)[0]
    print("LONG STORY fills x", c[0] / a.W, c[-1] / a.W, "y", r[0] / a.H, r[-1] / a.H)
    a.text("Short.", PLAYI, .042, .5, .925, "#f6e6c8", wght=600, fit=.74)
    a.a = vignette(a.a, .14)
    a.save(peak=.93)


@sign
def maststay():
    """the joke stands in the left half: LONG STORY hangs in front of the right one"""
    a = Art("maststay", "#1d3fa8")
    a.grad([(0, "#f7f5ee"), (1, "#eceae2")])
    paper(a, 9, .03)
    a.over("#1f3f9e", rect(a, 0, 1, .775, 1.0))
    a.text("EVERYTHING", ANT, .300, .045, .270, "#1f3f9e", fit=.475, align="l")
    c = a.last["cap"]
    for i, t in enumerate(("MUST", "STAY.")):
        a.text(t, ANT, c, .045, .270 + (i + 1) * (c + .040), "#1f3f9e", align="l")
    a.text("We like it here.", JOST, .086, .045, .920, "#ffffff", wght=500, align="l")
    X, Y = a.xy
    d = np.hypot(X - .775 * a.W / a.H, Y - .395)
    a.over("#1f3f9e", np.clip(.5 - (d - .315) * a.H / 1.5, 0, 1))
    a.text("0%", ARCH, .190, .775, .445, "#ffffff")
    a.text("OFF", ARCH, .090, .775, .590, "#ffffff", track=.06)
    a.save(peak=.93)


@sign
def keys():
    a = Art("keys", "#8f97e6")
    a.grad([(0, "#9aa2ee"), (1, "#7f86db")])
    a.over("#2b2270", rect(a, 0, 1, .0, .43))
    X, Y = a.xy
    k = a.W / a.H
    # one key, drawn: bow, blade, teeth. And the same again
    for x0, al in ((.35, 1.0), (.65, 1.0)):
        cx = x0 * k
        d = np.hypot(X - cx, Y - .115)
        m = np.clip(.5 - (d - .058) * a.H / 1.5, 0, 1) * np.clip(.5 + (np.hypot(X - cx, Y - .092) - .017) * a.H / 1.5, 0, 1)
        m = np.maximum(m, rect(a, x0 - .030 / k * .5, x0 + .030 / k * .5, .15, .372, .004))
        for y0, n in ((.262, .024), (.292, .034), (.322, .020), (.350, .030)):
            m = np.maximum(m, rect(a, x0, x0 + (.015 + n) / k, y0 - .010, y0 + .010, .002))
        a.over("#dfe2ff", m * al)
    a.text("KEYS COPIED.", BEB, .086, .5, .585, "#1d1657", fit=.80)
    a.text("KEYS COPIED.", BEB, .086, .5, .722, "#1d1657", fit=.80)
    a.text("While you wait. While you wait.", BAR, .024, .5, .825, "#2b2270", fit=.80)
    a.a = tubes(a.a, 1.9, 3.4, 23, "v", .30, .09, .05, 3)
    a.save(peak=.93)


@sign
def goingout():
    a = Art("goingout", "#f2c51c")
    a.grad([(0, "#f6cd25"), (1, "#ebb914")])
    paper(a, 12, .04)
    frame_lines(a, "#17140c", .030, .014)
    a.text("GOING OUT", ANT, .215, .5, .335, "#17140c", fit=.84)
    a.text("OF BUSINESS", ANT, .215, .5, .605, "#17140c", fit=.84)
    a.over("#c22a1a", rect(a, .075, .925, .690, .900, .012))
    a.text("since 1974", PLAYI, .105, .5, .826, "#fff4da", wght=700)
    a.save(peak=.93)


@sign
def umbrellas():
    """a pattern of umbrellas seen from above"""
    a = Art("umbrellas", "#14264a")
    a.grad([(0, "#182d57"), (1, "#101f3e")])
    X, Y = a.xy
    k = a.W / a.H
    r = np.random.default_rng(6)
    C = ["#e9e3d2", "#c9d3dc", "#8fa6bf", "#e9e3d2", "#5f7ea3", "#d8c9a6"]
    P = [(.16, .19, .150), (.52, .10, .120), (.86, .17, .165), (1.22, .10, .125), (1.58, .20, .155), (.34, .40, .085), (.70, .36, .080), (1.06, .33, .090), (1.41, .40, .080), (1.72, .47, .085), (.06, .50, .080)]
    for i, (cx, cy, R) in enumerate(P):
        d, f = np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx) + r.uniform(0, 1)
        q = (f / (np.pi / 4)) % 1
        edge = R * (1 - .085 * np.sin(q * np.pi))
        sh = np.clip(.5 - (np.hypot(X - cx - .012, Y - cy - .018) - R) * a.H / 14, 0, 1)
        a.a = a.a * (1 - .45 * sh)[..., None]
        m = np.clip(.5 - (d - edge) * a.H / 1.5, 0, 1)
        lit = .80 + .22 * np.cos(np.floor(f / (np.pi / 4)) * np.pi / 4 + 2.2) - .10 * np.abs(q - .5)
        a.a = a.a * (1 - m[..., None]) + lin(C[i % 6]) * np.clip(lit, 0, 1.05)[..., None] * m[..., None]
        rib = np.exp(-(np.minimum(q, 1 - q) * np.pi / 4 * d * a.H / 1.6) ** 2) * m * .35
        a.over("#14264a", rib)
        a.over("#14264a", np.clip(.5 - (d - R * .045) * a.H / 1.5, 0, 1))
    a.text("UMBRELLAS.", ARCH, .150, .945, .745, "#f4efe0", align="r", fit=.80)
    a.text("Rain not included.", JOST, .078, .945, .880, "#b9cbe0", align="r", wght=500)
    a.save(peak=.93)


@sign
def naps():
    a = Art("naps", "#a9bd9c")
    a.grad([(0, "#b3c6a6"), (1, "#98ae8c")])
    paper(a, 7, .04)
    a.text("Naps", ABR, .42, .055, .530, "#1f3a2b", align="l", fit=.60)
    a.text("Upstairs. Shh.", JOST, .098, .062, .845, "#1f3a2b", align="l", wght=500)
    X, Y = a.xy
    k = a.W / a.H
    # a closed eye: a bow with lashes
    cx, cy, R = k * .845, .27, .175
    d, f = np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx)
    m = np.exp(-(np.maximum(np.abs(d - R) - .008, 0) * a.H / 1.2) ** 2) * ss(f, .42, .46) * (1 - ss(f, np.pi - .46, np.pi - .42))
    for q in np.linspace(.62, np.pi - .62, 5):
        u = (X - cx) * np.cos(q) + (Y - cy) * np.sin(q)
        v = -(X - cx) * np.sin(q) + (Y - cy) * np.cos(q)
        dd = np.hypot(np.maximum(np.abs(u - R - .045) - .032, 0), np.maximum(np.abs(v) - .0065, 0))
        m = np.maximum(m, np.exp(-(dd * a.H / 1.2) ** 2) * (u > 0))
    a.over("#1f3a2b", np.clip(m, 0, 1))
    a.save(peak=.93)


@sign
def lamps_():
    a = Art("lamps", "#120c06")
    X, Y = a.xy
    # light of one lamp that is outside the picture
    a.a = a.a + lin("#ffae3c") * (.90 * np.exp(-(np.hypot(X - .5, (Y + .05) * .8) / .42) ** 1.6))[..., None]
    a.text("LAMPS", LIME, .20, .5, .660, "#ffd58a", fit=.84)
    a.text("It was dark before.", JOST, .058, .5, .800, "#e8a850", wght=500, fit=.80)
    a.save(peak=.93)


@sign
def quiet():
    a = Art("quiet", "#2c3136")
    a.grad([(0, "#30363b"), (1, "#262a2f")])
    paper(a, 3, .05)
    a.text("Quiet, please.", JOST, .070, .075, .540, "#dfe4e6", align="l", wght=500, fit=.60)
    a.save(peak=.90)


@sign
def pool():
    a = Art("pool", "#2fb6c4")
    a.grad([(0, "#9fe3e0"), (.40, "#5fcbd2"), (1, "#0d6f93")])
    X, Y = a.xy
    # light net on the bottom of a pool
    n1, n2 = fbm(a.H, a.W, a.W * .55, 3, .5, 5, (.55, 1)), fbm(a.H, a.W, a.W * .55, 3, .5, 6, (.55, 1))
    net = np.exp(-(np.abs(n1 - .5) / .022) ** 1.2) + np.exp(-(np.abs(n2 - .5) / .022) ** 1.2)
    a.a = a.a + (net * ss(Y, .42, .62) * .20)[..., None] * lin("#e6ffff")
    for i, c in enumerate("POOL"):
        a.text(c, ARCH, .104, .5, .145 + i * .130, "#06364f")
    a.text("DEEP END:", BAR, .036, .5, .720, "#f2ffff", track=.04, fit=.80)
    a.text("2ND FLOOR", BAR, .036, .5, .782, "#f2ffff", track=.04, fit=.80)
    a.text("SHALLOW END: 3RD", BAR, .019, .5, .900, "#d5f6f7", track=.03, fit=.80)
    a.a = tubes(a.a, 2.6, 7, 31, "v", .32, .09, .05, 4)
    a.save(peak=.93)


def column(name, word, col, sheet, seed, step, y0, foot=None, footcol="#ffd9a0", cap=.098):
    """vertical neon sign: letters under each other, bulbs round the edge"""
    a = Art(name, px=(600, 4636))
    enamel(a, sheet, seed, .45)
    line, face = np.zeros((a.H, a.W), np.float32), np.zeros((a.H, a.W), np.float32)
    for i, c in enumerate(word):
        m = a.mask(c, BEB, cap, .5, y0 + i * step)
        face = np.maximum(face, m)
        line = np.maximum(line, tube_of(m, a.W * .020))
    a.over("#cfc4ae", face * .50)
    a.over("#05080a", np.clip(blur(face, 7) - face, 0, 1) * .9)
    rim = rect(a, .045, .955, .006, .994, .012) - rect(a, .075, .925, .0095, .9905, .010)
    a.over("#8d8f92", np.clip(rim, 0, 1))
    if foot:
        m = a.mask(foot, PAC, .020, .5, .925, rot=4, fit=.76)
        a.a = a.a + glow(np.clip(m, 0, 1) * .8, footcol, a.W, 4)
    a.a = a.a + glow(line, col, a.W, 9)
    a.save(peak=.95)


@sign
def diner():
    column("diner", "DINER", "#21d3b4", "#0d2226", 13, .152, .160, "always breakfast", cap=.112)


@sign
def jazz():
    column("jazz", "JAZZ", "#ffb02e", "#17102a", 17, .180, .200, "until we stop", "#cfc2ff", .130)


@sign
def hats():
    """seen from far away between two houses: one word, one colour"""
    a = Art("hats", "#e58aa0")
    a.grad([(0, "#ee9db0"), (1, "#d9748e")])
    for i, c in enumerate("HATS"):
        a.text(c, ARCH, .128, .5, .175 + i * .160, "#4a0f24")
    a.over("#4a0f24", rect(a, .0, 1.0, .745, 1.0))
    a.text("for heads", PLAYI, .030, .5, .880, "#ffdbe2", wght=600, fit=.80)
    a.a = tubes(a.a, 2.4, 8, 41, "v", .30, .09, .05, 4)
    a.save(peak=.93)


@sign
def open_():
    a = Art("open", "#b51a10")
    a.grad([(0, "#c4200f"), (1, "#a01410")])
    paper(a, 33, .05)
    a.text("OPEN.", ARCH, .400, .5, .600, "#fff3e4", fit=.84)
    a.text("Mostly.", PLAYI, .130, .5, .850, "#ffd2a8", wght=600)
    a.save(peak=.93)


@sign
def halffull():
    """HALF stands in the air, FULL stands in the water"""
    a = Art("halffull", "#f3e3d3")
    a.grad([(0, "#f7e9da"), (1, "#efdcc9")])
    paper(a, 21, .03)
    X, Y = a.xy
    lvl = .405 + .009 * np.sin(X * 7.0 + .6) + .005 * np.sin(X * 17.0 + 1.9)
    w = np.clip(.5 + (Y - lvl) * a.H / 1.6, 0, 1)
    deep = ss(Y, .4, 1.0)
    a.a = a.a * (1 - w[..., None]) + (lin("#8a2340") * (1 - deep)[..., None] + lin("#4d0f27") * deep[..., None]) * w[..., None]
    a.over("#f7e9da", np.exp(-(np.abs(Y - lvl) * a.H / 2.6) ** 2) * .6)
    a.text("HALF", ANT, .285, .065, .352, "#8a2340", align="l")
    m = a.mask("FULL", ANT, .285, .065, .752, align="l")
    a.box("FULL", m)
    m = np.stack([np.roll(m[j], int(round(a.H * .0045 * np.sin(j / a.H * 40)))) for j in range(a.H)])       # seen through water
    a.over("#f7e9da", m)
    a.text("The rest", PLAYI, .070, .480, .240, "#8a2340", align="l", wght=600)
    a.text("is air.", PLAYI, .070, .480, .345, "#8a2340", align="l", wght=600)
    a.save(peak=.93)


if __name__ == "__main__":
    q = [n for n in sys.argv[1:] if n in DO or n + "_" in DO] or list(DO)
    for n in q:
        DO[n if n in DO else n + "_"]()
