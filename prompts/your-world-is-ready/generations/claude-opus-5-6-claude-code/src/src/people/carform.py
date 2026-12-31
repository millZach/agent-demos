"""Cars from numbers: a side view, a plan and a slope of the sides make a smooth closed form; doors, glass, lamps, dirt are painted in side, front, back and top view.
    ./W -p -m 3 -t 2 src/people/carform.py            -> cache/people/cars/<kind>.npz and pictures of the paint
Car axes: +Y ahead, +X right, +Z up, middle between the wheels on the ground."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from people import body
from people.body import compact, nets, normals, onto, smax

OUT = "/root/worlds/cache/people/cars"
FONT = "/root/worlds/src/common/fonts/"
MM = .004                                                     # one point of the paint pictures in metres


def spline(P, n=14):
    """smooth closed line through points; a point given twice stays a corner"""
    P = np.asarray(P, float)
    out = []
    m = len(P)
    for i in range(m):
        a, b, c, d = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t * .9 + (2 * a - 5 * b + 4 * c - d) * t ** 2 * .9 + (3 * b - 3 * c + d - a) * t ** 3 * .9) if np.linalg.norm(c - b) > 1e-6 else b[None])
    return np.concatenate(out)


def poly_sdf(P, X):
    """signed distance to a polygon, inside < 0"""
    d = np.full(len(X), 1e9)
    s = np.ones(len(X))
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        e = b - a
        w = X - a
        q = w - np.clip(w @ e / max(e @ e, 1e-12), 0, 1)[:, None] * e
        d = np.minimum(d, (q * q).sum(1))
        c1, c2, c3 = X[:, 1] >= a[1], X[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
        f = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s[f] *= -1
    return s * np.sqrt(d)


def blur(A, s):
    k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    k /= k.sum()
    r = len(k) // 2
    for ax in (0, 1):
        A = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect", reflect_type="odd"), k, "valid"), ax, A)
    return A


class Field2:
    """distance to the side view, smooth, looked up fast"""

    def __init__(self, P, soft=5, h=.008):
        P = np.asarray(P)
        self.lo = P.min(0) - .35
        n = np.ceil((P.max(0) + .35 - self.lo) / h).astype(int)
        g = np.stack(np.meshgrid(self.lo[0] + h * np.arange(n[0]), self.lo[1] + h * np.arange(n[1]), indexing="ij"), -1)
        self.A = blur(poly_sdf(P, g.reshape(-1, 2)).reshape(n), soft)
        self.h = h

    def __call__(self, y, z):
        u, v = (y - self.lo[0]) / self.h, (z - self.lo[1]) / self.h
        i, j = np.clip(u.astype(int), 1, self.A.shape[0] - 3), np.clip(v.astype(int), 1, self.A.shape[1] - 3)
        a, b = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        wa = [((-.5 * a + 1) * a - .5) * a, (1.5 * a - 2.5) * a * a + 1, ((-1.5 * a + 2) * a + .5) * a, (.5 * a - .5) * a * a]
        wb = [((-.5 * b + 1) * b - .5) * b, (1.5 * b - 2.5) * b * b + 1, ((-1.5 * b + 2) * b + .5) * b, (.5 * b - .5) * b * b]
        return sum(wa[p] * wb[q] * self.A[i + p - 1, j + q - 1] for p in range(4) for q in range(4))


CARS = {
    "taxi": dict(L=4.62, W=1.83, H=1.63, wb=2.74, r=.335, rw=.215, round=.07, belt=1.00, roofw=.79, plan=(4.2, 3.2), sill=.20,
                 side=[(2.24, .26), (2.31, .42), (2.32, .60), (2.24, .76), (2.02, .885), (1.60, .975), (1.17, 1.055), (.80, 1.30), (.44, 1.505), (.12, 1.595), (-.50, 1.63), (-1.15, 1.605), (-1.68, 1.53),
                       (-1.98, 1.26), (-2.20, 1.04), (-2.29, .84), (-2.31, .55), (-2.24, .30), (-1.4, .20), (0, .19), (1.4, .20)]),
    "sedan": dict(L=4.86, W=1.86, H=1.45, wb=2.82, r=.335, rw=.215, round=.08, belt=.95, roofw=.76, plan=(4.0, 3.4), sill=.18,
                  side=[(2.36, .24), (2.43, .40), (2.44, .56), (2.36, .70), (2.1, .80), (1.60, .885), (1.05, .955), (.62, 1.20), (.20, 1.385), (-.20, 1.445), (-.75, 1.44), (-1.25, 1.35),
                        (-1.72, 1.12), (-2.10, 1.03), (-2.36, .985), (-2.43, .82), (-2.42, .52), (-2.34, .28), (-1.4, .18), (0, .17), (1.4, .18)]),
    "suv": dict(L=4.95, W=1.96, H=1.80, wb=2.90, r=.385, rw=.24, round=.07, belt=1.14, roofw=.82, plan=(4.6, 4.2), sill=.27,
                side=[(2.40, .32), (2.47, .50), (2.48, .78), (2.42, .98), (2.20, 1.08), (1.70, 1.135), (1.20, 1.18), (.82, 1.46), (.48, 1.68), (.15, 1.77), (-.6, 1.80), (-1.5, 1.785), (-2.12, 1.72),
                      (-2.32, 1.40), (-2.43, 1.12), (-2.47, .85), (-2.46, .55), (-2.36, .36), (-1.4, .27), (0, .26), (1.4, .27)]),
    "van": dict(L=5.9, W=2.02, H=2.55, wb=3.66, r=.36, rw=.225, round=.06, belt=1.25, roofw=.90, plan=(6, 8), sill=.26,
                side=[(2.86, .34), (2.95, .52), (2.96, .86), (2.86, 1.08), (2.62, 1.22), (2.36, 1.34), (2.10, 1.72), (1.82, 2.14), (1.55, 2.38), (1.1, 2.50), (0, 2.55), (-1.6, 2.55), (-2.75, 2.52),
                      (-2.90, 2.40), (-2.95, 1.5), (-2.95, .60), (-2.88, .38), (-1.6, .26), (0, .26), (1.6, .26)]),
    "bus": dict(L=12.2, W=2.58, H=3.10, wb=6.2, r=.48, rw=.29, round=.10, belt=1.35, roofw=.955, plan=(16, 16), sill=.33,
                side=[(5.95, .36), (6.05, .55), (6.09, 1.1), (6.05, 1.9), (5.95, 2.65), (5.72, 3.0), (5.2, 3.09), (3, 3.10), (0, 3.10), (-3, 3.10), (-5.4, 3.09), (-5.95, 3.0), (-6.09, 2.7), (-6.1, 1.4), (-6.08, .60), (-5.95, .42), (-3, .33), (0, .33), (3, .33)]),
}


def field(k):
    """the closed form as a function of the place, and the places of the wheels"""
    c = CARS[k]
    side = Field2(spline(c["side"]), 5 if k != "bus" else 6)
    hw, hl = c["W"] / 2, c["L"] / 2
    pf, pb = c["plan"]
    wy = (c["wb"] / 2, -c["wb"] / 2)
    if k == "bus":
        wy = (3.35, -2.95)
    r = c["r"] + (.055 if k != "bus" else .06)

    def half(y, z):
        t = np.clip(np.abs(y) / (hl + .02), 0, .9995)
        p = np.where(y > 0, pf, pb)
        plan = (1 - t ** (p * 2.2)) ** (1 / 2.6)
        plan = plan * (1 - .035 * np.clip(t, 0, 1) ** 2)
        b, H = c["belt"], c["H"]
        low = 1 - .030 * np.clip((.62 - z) / .4, 0, 1) ** 1.6 - .012 * np.clip((z - .72) / (b - .72), 0, 1)
        up = np.clip((z - b) / (H - b), 0, 1.3)
        ta = np.where(z < b, low, .988 - (.988 - c["roofw"]) * (up ** 1.12) - .012 * np.clip(up * 14, 0, 1))
        crease = .006 * np.exp(-((z - (b - .16) - .02 * y / hl) / .022) ** 2) - .006 * np.exp(-((z - (b - .52)) / .05) ** 2)
        return hw * plan * ta + crease

    def f(X):
        x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
        crown = .035 * (x / hw) ** 2 * (z > .8) * (1 if k != "bus" else .8)                # roof and bonnet are arched across
        d = smax((x - half(y, z)) * .95, side(y, z + crown), c["round"])
        for w in wy:
            q = np.hypot(y - w, z - c["r"] * .98)
            lip = .012 * np.exp(-((q - r - .022) / .020) ** 2) * (x > hw * .8)
            d = d - lip
            a = np.maximum(r - q, 0) if False else r - q
            d = smax(d, np.minimum(a, x - hw + .34), .010)
        return d
    return f, wy


def form(k, h=.018):
    c = CARS[k]
    hw, hl = c["W"] / 2, c["L"] / 2
    f, wy = field(k)
    lo, hi = (-hw - .06, -hl - .06, c["sill"] - .06), (hw + .06, hl + .06, c["H"] + .06)
    V, Q = nets(f, lo, hi, h, 3)
    V = onto(f, V, 2, h)
    N = body.grad(f, V)
    N /= np.linalg.norm(N, axis=1)[:, None]
    return V, Q, N, wy


class View:
    """a picture painted in metres"""

    def __init__(self, x0, x1, y0, y1):
        self.b = (x0, x1, y0, y1)
        self.s = 2
        self.w, self.h = int((x1 - x0) / MM), int((y1 - y0) / MM)
        n = (self.w * self.s, self.h * self.s)
        self.col = Image.new("RGB", n, (0, 0, 0))                      # colour of the parts that are not paint
        self.m = {k: Image.new("L", n, 0) for k in ("part", "glass", "line", "lamp", "red", "metal")}

    def xy(self, P):
        x0, x1, y0, y1 = self.b
        return [((x - x0) / MM * self.s, (y1 - y) / MM * self.s) for x, y in P]

    def poly(self, m, P, v=255, r=0.0, smooth=False):
        P = spline(P, 10) if smooth else P
        ImageDraw.Draw(self.m[m]).polygon(self.xy(P), fill=v)

    def line(self, P, w=.005, m="line", v=255, closed=False, smooth=False):
        P = [tuple(p) for p in (spline(P, 10) if smooth else P)]
        if closed:
            P = P + [P[0]]
        ImageDraw.Draw(self.m[m]).line(self.xy(P), fill=v, width=max(1, int(w / MM * self.s)), joint="curve")

    def part(self, P, c, smooth=False):
        """plastic, rubber: own colour (0..1 linear)"""
        P = spline(P, 10) if smooth else P
        q = self.xy(P)
        ImageDraw.Draw(self.m["part"]).polygon(q, fill=255)
        ImageDraw.Draw(self.col).polygon(q, fill=tuple(int(255 * min(1, x) ** (1 / 2.2)) for x in c))

    def text(self, s, x, y, size, c=(.01, .01, .01), font=None, mirror=False):
        f = ImageFont.truetype(font or FONTS[0], int(size / MM * self.s))
        b = f.getbbox(s)
        im = Image.new("L", (b[2] + 8, b[3] + 8), 0)
        ImageDraw.Draw(im).text((2, 2), s, font=f, fill=255)
        if mirror or MIRROR[0]:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        q = self.xy([(x, y)])[0]
        p = (int(q[0] - im.width / 2), int(q[1] - im.height / 2))
        self.m["part"].paste(255, p, im)
        self.col.paste(tuple(int(255 * x ** (1 / 2.2)) for x in c), p, im)

    def done(self):
        n = (self.w, self.h)
        return np.asarray(self.col.resize(n, Image.LANCZOS)), {k: np.asarray(v.resize(n, Image.LANCZOS)) for k, v in self.m.items()}


FONTS = [FONT + "ArchivoBlack-Regular.ttf"]
MIRROR = [False]


def paint(k, num="6K37", plate="T 48 KQ"):
    """side (right side of the car, y ahead = right), front, back, top"""
    c = CARS[k]
    hl, hw, H, b, r = c["L"] / 2 + .1, c["W"] / 2 + .1, c["H"] + .1, c["belt"], c["r"]
    S, F, B, T = View(-hl, hl, 0, H), View(-hw, hw, 0, H), View(-hw, hw, 0, H), View(-hw, hw, -hl, hl)
    BLK, DK = (.012, .012, .013), (.03, .03, .032)
    wy = (c["wb"] / 2, -c["wb"] / 2) if k != "bus" else (3.35, -2.95)
    top = lambda y: float(np.interp(y, *np.array(sorted([(p[0], p[1]) for p in c["side"] if p[1] > b], key=lambda q: q[0])).T))
    if k in ("taxi", "sedan", "suv"):
        # glass of the sides
        q = {"taxi": ((.98, 1.045), (.40, .080), -.24, -1.16, (-1.78, 1.12)), "sedan": ((.86, .985), (.22, .080), -.36, -1.22, (-1.40, 1.02)), "suv": ((1.02, 1.17), (.46, .10), -.28, -1.30, (-2.12, 1.19))}[k]
        (y0, z0), (y1, gap), ym, yr, (ye, ze) = q
        t = lambda y: top(y) - gap - .012
        S.part([(y0 + .10, z0 - .035), (y1 + .02, t(y1) + .035), (0, t(0) + .03), (-.8, t(-.8) + .03), (yr - .1, t(yr) + .03), (ye * .9 + yr * .1, t(ye * .85 + yr * .15) + .02), (ye - .06, ze - .03), (yr, b - .005), (0, b - .02)], BLK)
        S.poly("glass", [(y0, z0), (y1 - .02, t(y1)), (ym + .03, t(ym)), (ym + .03, b + .015), (y0 - .2, b + .015)])
        S.poly("glass", [(ym - .035, b + .015), (ym - .035, t(ym)), (yr + .10, t(yr + .1)), (yr - .03, b + .10), (yr - .02, b + .02)])
        if k != "sedan":
            S.poly("glass", [(yr - .09, b + .03), (yr + .03, t(yr + .03) - .01), ((yr * .4 + ye * .6), t(yr * .4 + ye * .6) - .03), (ye + .03, ze + .02), (ye, ze)])
        # doors
        d0, d1, d2 = y0 + .08, ym, yr - .08
        zb = c["sill"] + .10
        S.line([(y1 + .10, t(y1) + .055), (y0 + .11, z0 - .03), (d0 + .06, .80), (d0 + .03, .45), (d0 - .06, zb), (d1, zb), (d1, t(d1) + .04)])
        S.line([(d1, zb), (wy[1] + r + .13, zb), (wy[1] + r + .06, .48), (d2 + .02, .70), (d2 - .02, b), (yr + .03, t(yr) + .05)])
        S.line([(1.0, t(.45) + .055 if False else z0 - .04), (y0 + .11, z0 - .04)], .004)
        for y in (d1 + .16, d2 + .20):                                      # handles
            S.part([(y - .085, b - .115), (y + .085, b - .108), (y + .085, b - .085), (y - .085, b - .092)], (.02, .02, .02) if k != "taxi" else (.02, .02, .02))
        S.line([(-hl + .10, c["sill"] + .04), (hl - .14, c["sill"] + .04)], .006)
        for s_ in (1, -1):                                                 # joint of the bumpers
            y = wy[0 if s_ > 0 else 1] + s_ * (r + .09)
            S.line([(y, .30), (y + s_ * .02, .60), (y + s_ * .10, .68), (y + s_ * .5, .70)], .005)
        S.part([(-hl, 0), (hl, 0), (hl, c["sill"] + .045), (-hl, c["sill"] + .045)], DK)
        # fuel flap
        S.line([(-1.62, .80), (-1.62, .94), (-1.78, .94), (-1.78, .80)], .003, closed=True)
        # lamps round the corner
        zf = .74 if k == "taxi" else .68 if k == "sedan" else .93
        L2 = c["L"] / 2
        S.poly("lamp", [(L2 - .02, zf - .10), (L2 - .30, zf - .015), (L2 - .42, zf + .06), (L2 - .20, zf + .055), (L2 - .02, zf + .0)], 60)
        zr = dict(taxi=.92, sedan=.86, suv=1.12)[k]
        S.poly("red", [(-L2 + .02, zr - .10), (-L2 + .17, zr - .06), (-L2 + .30, zr + .09), (-L2 + .10, zr + .16 if k != "sedan" else zr + .09), (-L2 + .02, zr + .12)])
        # front
        F.part([(-.42, zf - .16), (.42, zf - .16), (.52, zf + .0), (.36, zf + .045), (-.36, zf + .045), (-.52, zf + .0)], BLK)
        for i in range(5):
            F.line([(-.46, zf - .13 + i * .035), (.46, zf - .13 + i * .035)], .008, "metal")
        F.part([(-.66, .28), (.66, .28), (.60, .44), (-.60, .44)], BLK)
        F.part([(-.95, .17), (.95, .17), (.95, .27), (-.95, .27)], DK)
        F.part([(-.16, .46), (.16, .46), (.16, .55), (-.16, .55)], (.55, .45, .18) if k != "suv" else (.6, .6, .58))
        F.line([(-.90, .62), (-.5, .585), (.5, .585), (.90, .62)], .005)
        for s_ in (-1, 1):
            F.poly("lamp", [(s_ * .53, zf - .055), (s_ * .84, zf - .03), (s_ * .90, zf + .05), (s_ * .74, zf + .055), (s_ * .55, zf + .02)], 110)
            F.poly("lamp", [(s_ * .60 + .045 * np.cos(a), zf - .008 + .034 * np.sin(a)) for a in np.linspace(0, 6.28, 16)], 255)
            F.poly("lamp", [(s_ * .74 + .040 * np.cos(a), zf + .008 + .030 * np.sin(a)) for a in np.linspace(0, 6.28, 16)], 235)
            F.part([(s_ * .66, .34), (s_ * .82, .35), (s_ * .82, .43), (s_ * .66, .42)], BLK)
        F.line([(-.86, zf + .07), (-.4, zf + .06), (.4, zf + .06), (.86, zf + .07)], .006)
        # top
        w0, w1 = hw - .1, None
        yb, yt = (y0 + .16, y1 + .03)
        T.part([(-.74, yb + .11), (.74, yb + .11), (.76, yb - .02), (-.76, yb - .02)], BLK)
        T.part([(-.77, yb + .02), (.77, yb + .02), (.655, yt - .03), (-.655, yt - .03)], BLK)
        T.poly("glass", [(-.74, yb), (.74, yb), (.63, yt), (-.63, yt)])
        for s_ in (-1, 1):
            T.line([(s_ * .78, yb + .06), (s_ * .80, 1.6), (s_ * .66, L2 - .12)], .006)
            T.line([(s_ * .42, yb + .1), (s_ * .50, 1.6), (s_ * .42, L2 - .2)], .003)
            T.part([(s_ * .60, .30), (s_ * .615, .30), (s_ * .60, -1.5), (s_ * .585, -1.5)], BLK)
        T.line([(-.66, L2 - .12), (0, L2 - .07), (.66, L2 - .12)], .006)
        T.line([(-.5, yb + .035), (.1, yb + .02)], .012, "line"); T.line([(-.02, yb + .04), (.6, yb + .02)], .012, "line")
        # back
        zt = top(ye if k != "sedan" else -1.25) - (.0 if k != "sedan" else .06)
        zt = dict(taxi=1.47, sedan=1.33, suv=1.66)[k]
        zl = dict(taxi=1.10, sedan=1.07, suv=1.20)[k]
        (T if k == "sedan" else B).part([(-.70, zl - .03), (.70, zl - .03), (.60, zt + .03), (-.60, zt + .03)] if k != "sedan" else [(-.70, -1.74), (.70, -1.74), (.58, -1.24), (-.58, -1.24)], BLK)
        (T if k == "sedan" else B).poly("glass", [(-.66, zl), (.66, zl), (.57, zt), (-.57, zt)] if k != "sedan" else [(-.67, -1.71), (.67, -1.71), (.56, -1.27), (-.56, -1.27)])
        for s_ in (-1, 1):
            B.poly("red", [(s_ * .52, zr - .10), (s_ * .90, zr - .08), (s_ * .90, zr + .12), (s_ * .76, zr + (.16 if k != "sedan" else .08)), (s_ * .60, zr + .02)])
            B.poly("lamp", [(s_ * .56, zr - .075), (s_ * .68, zr - .07), (s_ * .68, zr - .03), (s_ * .57, zr - .035)], 14)
        B.line([(-.80, .60), (-.74, .72), (-.74, zl - .1), (-.68, zt + .06), (.68, zt + .06), (.74, zl - .1), (.74, .72), (.80, .60)], .006)
        B.line([(-.92, .60), (.92, .60)], .006)
        B.part([(-.95, .15), (.95, .15), (.86, .36), (-.86, .36)], DK)
        B.part([(-.17, .74), (.17, .74), (.17, .84), (-.17, .84)], (.55, .45, .18))
        B.text(plate, 0, .79, .07, (.02, .03, .10))
        F.text(plate, 0, .505, .06, (.02, .03, .10))
    if k == "taxi":                                                         # invented livery: black chequers, name, number
        z = b - .235
        for i in range(34):
            y = -2.2 + i * .13
            for j in range(2):
                if y < 2.0:
                    q = [(y + j * .065, z - j * .032), (y + .065 + j * .065, z - j * .032), (y + .065 + j * .065, z - .032 - j * .032), (y + j * .065, z - .032 - j * .032)]
                    S.part(q, BLK)
        S.text("CITY CAB", .28, z - .165, .13); S.text(num, -.72, z - .165, .13)
        S.text("$3.10 first ride", -.75, z - .29, .035)
        T.text(num, 0, -.95, .26)
        B.text(num, .42, .67, .07)
    if k == "van":
        S.part([(2.36, 1.30), (1.72, 2.22), (.98, 2.26), (.98, 1.22), (2.2, 1.22)], BLK)
        S.poly("glass", [(2.24, 1.32), (1.76, 2.10), (1.02, 2.14), (1.02, 1.27), (2.1, 1.27)])
        S.line([(2.36, 1.2), (2.30, .5), (2.2, .38), (.92, .38), (.92, 2.34), (1.60, 2.32)], .007)
        S.line([(.80, .38), (.80, 2.36), (-.70, 2.36), (-.70, .38)], .007)
        S.part([(-3, .0), (3, .0), (3, .36), (-3, .36)], DK)
        S.part([(1.10, 1.10), (1.26, 1.10), (1.26, 1.13), (1.10, 1.13)], BLK)
        S.part([(.62, 1.10), (.76, 1.10), (.76, 1.13), (.62, 1.13)], BLK)
        S.text("NORTHLINE", -1.7, 1.78, .34, (.02, .10, .13)); S.text("parcel & freight", -1.7, 1.45, .13, (.02, .10, .13))
        S.poly("lamp", [(2.93, .92), (2.66, 1.02), (2.60, 1.10), (2.80, 1.08), (2.93, 1.0)], 60)
        S.poly("red", [(-2.93, 1.1), (-2.86, 1.1), (-2.86, 1.6), (-2.93, 1.6)])
        F.part([(-.62, .74), (.62, .74), (.70, 1.0), (-.70, 1.0)], BLK); F.part([(-1.0, .3), (1.0, .3), (1.0, .60), (-1.0, .60)], DK)
        for s_ in (-1, 1):
            F.poly("lamp", [(s_ * .68, .84), (s_ * .93, .88), (s_ * .93, 1.06), (s_ * .74, 1.02)], 110)
            F.poly("lamp", [(s_ * .79 + .06 * np.cos(a), .94 + .05 * np.sin(a)) for a in np.linspace(0, 6.28, 16)], 255)
            B.poly("red", [(s_ * .90, 1.0), (s_ * .97, 1.0), (s_ * .97, 1.6), (s_ * .90, 1.6)])
            B.poly("glass", [(s_ * .10, 1.45), (s_ * .78, 1.45), (s_ * .76, 2.15), (s_ * .10, 2.15)])
        F.part([(-.86, 1.30), (.86, 1.30), (.78, 2.36), (-.78, 2.36)], BLK); F.poly("glass", [(-.82, 1.36), (.82, 1.36), (.74, 2.24), (-.74, 2.24)])
        T.part([(-.86, 2.44), (.86, 2.44), (.78, 1.60), (-.78, 1.60)], BLK); T.poly("glass", [(-.82, 2.36), (.82, 2.36), (.74, 1.72), (-.74, 1.72)])
        F.part([(-.17, .62), (.17, .62), (.17, .72), (-.17, .72)], (.55, .45, .18)); B.part([(-.17, .72), (.17, .72), (.17, .82), (-.17, .82)], (.55, .45, .18))
        B.line([(0, .5), (0, 2.45)], .008); B.line([(-.88, .5), (-.88, 2.42), (.88, 2.42), (.88, .5)], .008); B.part([(-1, .2), (1, .2), (1, .46), (-1, .46)], DK)
    if k == "bus":
        S.part([(-5.85, 1.42), (5.86, 1.42), (5.80, 2.62), (-5.80, 2.62)], BLK)
        for i in range(8):
            y = -5.65 + i * 1.32
            if y > 4.4:
                continue
            S.poly("glass", [(y, 1.48), (y + 1.24, 1.48), (y + 1.24, 2.54), (y, 2.54)])
        S.poly("glass", [(4.9, 1.35), (5.78, 1.35), (5.72, 2.5), (4.9, 2.5)])
        for y in (4.32, -1.05):
            S.part([(y - .55, .42), (y + .55, .42), (y + .55, 2.6), (y - .55, 2.6)], BLK)
            S.poly("glass", [(y - .48, .55), (y - .04, .55), (y - .04, 2.5), (y - .48, 2.5)]); S.poly("glass", [(y + .04, .55), (y + .48, .55), (y + .48, 2.5), (y + .04, 2.5)])
        S.part([(-6.2, 0), (6.2, 0), (6.2, .42), (-6.2, .42)], DK)
        S.part([(-6.2, .98), (6.2, .98), (6.2, 1.16), (-6.2, 1.16)], (.02, .07, .20))
        S.text("crosstown", 1.9, .78, .24, (.02, .07, .20))
        F.part([(-1.2, 1.05), (1.2, 1.05), (1.16, 2.98), (-1.16, 2.98)], BLK); F.poly("glass", [(-1.14, 1.12), (1.14, 1.12), (1.12, 2.50), (-1.12, 2.50)])
        F.text("M 14  CROSSTOWN", 0, 2.76, .20, (1, .55, .08)); F.part([(-1.3, .3), (1.3, .3), (1.3, .5), (-1.3, .5)], DK)
        F.text("M 14  CROSSTOWN", 0, 2.76, .20, (1, .55, .08))
        for s_ in (-1, 1):
            for x in (.80, 1.02):
                F.poly("lamp", [(s_ * x + .075 * np.cos(a), .74 + .075 * np.sin(a)) for a in np.linspace(0, 6.28, 16)], 255)
            B.poly("red", [(s_ * .98, .8), (s_ * 1.14, .8), (s_ * 1.14, 1.2), (s_ * .98, 1.2)])
        B.part([(-1.1, .6), (1.1, .6), (1.1, 1.8), (-1.1, 1.8)], DK); B.poly("glass", [(-.9, 1.95), (.9, 1.95), (.88, 2.6), (-.88, 2.6)])
    return dict(side=S, front=F, back=B, top=T)


NUMS = ("6K37", "3B52", "9H14", "7D86", "2M61", "8T25")                 # medallion numbers, invented; every cab has its own picture
PLATES = ("T 48 KQ", "T 71 BN", "T 05 RW", "T 93 LC", "T 26 HD", "T 57 VE")


def build(k, num="6K37"):
    plate = PLATES[NUMS.index(num)]
    V, Q, N, wy = form(k, .018 if k in ("taxi", "sedan") else .024 if k in ("suv", "van") else .04)
    MIRROR[0] = True
    left = paint(k, num, plate)["side"]
    MIRROR[0] = False
    P = paint(k, num, plate)
    P["left"] = left
    # one big picture with the four views
    pads = 6
    W = max(P["side"].w, P["front"].w + P["back"].w + P["top"].h + 3 * pads) + 2 * pads
    H = 2 * P["side"].h + max(P["front"].h, P["top"].w) + 4 * pads
    col = np.zeros((H, W, 3), "u1")
    M = {m: np.zeros((H, W), "u1") for m in ("part", "glass", "line", "lamp", "red", "metal")}
    at = {}

    def place(n, x, y, turn=False):
        c, m = P[n].done()
        if turn:
            c = np.rot90(c, -1); m = {a: np.rot90(b, -1) for a, b in m.items()}
        h, w = c.shape[:2]
        col[y:y + h, x:x + w] = c
        for a in M:
            M[a][y:y + h, x:x + w] = m[a]
        at[n] = (x, y, w, h, turn)
    place("side", pads, pads)
    y2 = P["side"].h + 2 * pads
    place("front", pads, y2); place("back", 2 * pads + P["front"].w, y2); place("top", 3 * pads + P["front"].w + P["back"].w, y2, True)
    place("left", pads, H - P["side"].h - pads)
    fn = N[Q].mean(1)
    cls = np.where(np.abs(fn[:, 0]) > .60, np.where(fn[:, 0] < 0, 4, 0), np.where(fn[:, 1] > .60, 1, np.where(fn[:, 1] < -.60, 2, 3)))
    if k in ("taxi", "suv"):                                                # the slanting back window is painted in the back view
        cy = V[Q].mean(1)
        cls = np.where((cls == 3) & (cy[:, 1] < -1.62) & (fn[:, 1] < -.25), 2, cls)
    if k in ("van",):
        cy = V[Q].mean(1)
        cls = np.where((cls == 3) & (cy[:, 1] > 1.5) & (cy[:, 2] < 2.42) & (cy[:, 2] > 1.25), 1, cls)
    uv = np.zeros((len(Q), 4, 2))
    X = V[Q]
    for i, n in enumerate(("side", "front", "back", "top", "left")):
        m = cls == i
        x0, x1, y0, y1 = P[n].b
        ax, ay, w, h, turn = at[n]
        if n in ("side", "left"):
            u, v = X[m][..., 1], X[m][..., 2]
        elif n == "front":
            u, v = -X[m][..., 0], X[m][..., 2]
        elif n == "back":
            u, v = X[m][..., 0], X[m][..., 2]
        else:
            u, v = X[m][..., 0], X[m][..., 1]
        px, py = (u - x0) / (x1 - x0), (y1 - v) / (y1 - y0)
        if turn:                                                            # np.rot90(-1): clockwise
            px, py = 1 - py, px
        uv[m] = np.stack([(ax + px * w) / W, 1 - (ay + py * h) / H], -1)
    os.makedirs(OUT, exist_ok=True)
    # writing on the left side must be readable: a second picture for that side
    c2, m2 = P["side"].done()
    e = "" if num == "6K37" else "_" + num
    Image.fromarray(col).save(f"{OUT}/{k}{e}_col.png")
    Image.fromarray(np.stack([M["part"], M["glass"], M["line"]], -1)).save(f"{OUT}/{k}{e}_a.png")
    if e:                                                                  # same form, only the writing differs
        return print(k, num, flush=True)
    Image.fromarray(np.stack([M["lamp"], M["red"], M["metal"]], -1)).save(f"{OUT}/{k}_b.png")
    np.savez(f"{OUT}/{k}.npz", V=V.astype("f4"), Q=Q.astype("i4"), N=N.astype("f4"), uv=uv.astype("f4"), wy=np.array(wy), **{a: CARS[k][a] for a in ("r", "rw", "W", "L", "H", "belt", "sill")})
    print(k, len(V), "points", W, "x", H, flush=True)


if __name__ == "__main__":
    import sys
    for k in sys.argv[1:] or CARS:
        build(k)
        if k == "taxi":
            for n in NUMS[1:]:
                build(k, n)
