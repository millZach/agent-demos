"""The six cars and their wheel, as die-cast toys: cast bodies with soft edges, metal-flake paint under lacquer, printed stripes, tinted windows, chrome parts.

run: uv run --no-project --with numpy --with scipy --with scikit-image --with fast-simplification --with pillow python tools/cars.py [--only you,van]
Writes work/toys/<car>.npz (meshes) and work/toys/<car>_art.npz (paint job). tools/toys_pack.py puts them together for the game.

A car faces -z, stands on y = 0, and is about 2.2 long. u runs along a side view the way a reader would see it, so print is never mirrored.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import bump, charts, curve, cut, disc, ell, every, fills, flatten, lin, line, many, mesh, noise3, path, poly, ramp, rbox, rod, shade, smax, smin, spread, turn  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "toys")
PX = 340  # texels in one unit of car
CELL = (816, 1632)
# where each view sits in a car's sheet: middle of the view in texels, and the model point that goes there (along, up)
SHEET = {0: ((408, 222), (0, 0)), 1: ((408, 645), (0, 0.60)), 2: ((408, 1050), (0, 0.60)), 3: ((204, 1440), (0, 0.60)), 4: ((612, 1440), (0, 0.60))}
PATCH = (8, 1624)  # a plain white corner for parts that have no print

#            colour      rough metal coat flake
CHROME = ("#dfe3e8", 0.10, 1.0, 0.0, 0)
STEEL = ("#9fa4aa", 0.34, 1.0, 0.0, 0)
BLACK = ("#141519", 0.46, 0.0, 0.0, 0)
RUBBER = ("#1b1c1f", 0.72, 0.0, 0.0, 0)
LENS = ("#fff3cf", 0.07, 0.0, 1.0, 0)
RED = ("#b3140f", 0.07, 0.0, 1.0, 0)


def gloss(c):
    return (c, 0.25, 0.0, 1.0, 0)


class Paint:
    """The paint job while it is being put on: colour, height, roughness, metal, lacquer for every point."""

    def __init__(s, n, colour, rough=0.34, metal=0.55, coat=1.0):
        s.c, s.h = np.tile(lin(colour), (n, 1)), np.zeros(n)
        s.r, s.m, s.k = np.full(n, rough), np.full(n, metal), np.full(n, coat)

    def put(s, d, colour, rough=0.3, metal=0.0, coat=1.0, soft=0.0022, h=0.0):
        """Covers where d < 0 (d is a distance in model units)."""
        a = np.clip(0.5 - d / (2 * soft), 0, 1)
        col = lin(colour) if isinstance(colour, str) else colour
        s.c = s.c * (1 - a[:, None]) + col * a[:, None]
        s.r, s.m, s.k = (p * (1 - a) + q * a for p, q in ((s.r, rough), (s.m, metal), (s.k, coat)))
        s.h += h * a
        return s

    def gap(s, d, wide=0.0055, deep=0.010):
        """A panel line: d is the distance to it."""
        g = np.exp(-(d / wide) ** 2)
        s.h -= deep * g
        s.c = s.c * (1 - 0.82 * g[:, None])
        s.k = s.k * (1 - 0.6 * g)
        return s

    def glass(s, d, tint="#070b10", rim=0.013):
        """A window where d > 0, with a black rubber edge round it."""
        s.put(-d - rim, "#0c0d0f", 0.5, 0, 0.1)
        s.put(-d, tint, 0.05, 0, 1.0, h=-0.004)
        return s


FONTS = {"black": "C:/Windows/Fonts/ariblk.ttf", "impact": "C:/Windows/Fonts/impact.ttf", "ui": "C:/Windows/Fonts/seguibli.ttf"}


def words(u, v, text, at, tall, font="black", lean=0.0, grow=0):
    """Signed distance-ish field of some lettering: below 0 on the letters. at: middle of the line, tall: letter height in units."""
    px = 160
    f = ImageFont.truetype(FONTS[font], px)
    b = f.getbbox(text)
    w, h, m = b[2] - b[0], b[3] - b[1], 24
    im = Image.new("L", (w + m * 2, h + m * 2), 0)
    ImageDraw.Draw(im).text((m - b[0], m - b[1]), text, 255, f, stroke_width=grow)
    a = np.asarray(im, np.float32) / 255
    k = h / tall
    X = (u - at[0] - lean * (v - at[1])) * k + im.width / 2
    Y = im.height / 2 - (v - at[1]) * k
    i, j = np.clip(Y, 0, im.height - 1.001), np.clip(X, 0, im.width - 1.001)
    i0, j0 = i.astype(int), j.astype(int)
    fi, fj = i - i0, j - j0
    s = (a[i0, j0] * (1 - fj) + a[i0, j0 + 1] * fj) * (1 - fi) + (a[i0 + 1, j0] * (1 - fj) + a[i0 + 1, j0 + 1] * fj) * fi
    out = (X < 0) | (Y < 0) | (X > im.width - 1) | (Y > im.height - 1)
    return np.where(out, 1.0, (0.5 - s) * 0.006)


def arches(f, ax, y, z, axles, lip=0.030, out=0.575, gap=0.032, soft=0.06):
    """A closed pod over each wheel, melted into the body, then the wheel well cut out of it. The well is smaller than the pod all round, so it can never break through the bonnet."""
    inner = 0.285
    for zw, r in axles:
        pod = disc(ax, y, z, ((inner + out + 0.035) / 2, r, zw), r + gap + lip, (out + 0.035 - inner) / 2, "x", min(lip * 0.8, 0.025))
        f = smin(f, every(0.02, pod, 0.16 - y), soft)
    for zw, r in axles:
        f = cut(f, disc(ax, y, z, (0.54, r, zw), r + gap, 0.205, "x", 0.03), 0.010)
    return f


def on_pod(ax, y, z, axles):
    """Points that belong to a wheel pod, so windows and the like keep off them."""
    return np.any([(np.hypot(y - r, z - zw) < r + 0.085) & (ax > 0.25) for zw, r in axles], 0)


def well(axles, x=0.325, gap=0.046):
    """Which points lie inside a wheel well: those are bare black, not painted."""
    return lambda p: np.any([(np.hypot(p[:, 1] - r, p[:, 2] - zw) < r + gap) & (np.abs(p[:, 0]) > x) & (np.abs(p[:, 0]) < 0.52) for zw, r in axles], 0)


AXLES = {"you": ((-0.68, 0.24), (0.66, 0.27)), "muscle": ((-0.70, 0.25), (0.66, 0.30)), "bug": ((-0.72, 0.30), (0.62, 0.40)), "toast": ((-0.66, 0.24), (0.62, 0.34)), "van": ((-0.70, 0.25), (0.66, 0.25)), "night": ((-0.74, 0.26), (0.70, 0.28))}


def axle_bars(kind):
    ax = AXLES[kind]
    return lambda x, y, z: many(0.005, *[rod(x, y, z, (-0.45, r, zw), (0.45, r, zw), 0.028) for zw, r in ax])


def tube(x, y, z, c, r, half, hole, axis="z"):
    """A pipe end: a cylinder with a hole down it."""
    return cut(disc(x, y, z, c, r, half, axis, 0.008), disc(x, y, z, c, hole, half + 0.1, axis, 0.004), 0.006)


# ------------------------------------------------------------ 1. yours: a low wedge, blue with white stripes
def you():
    top = curve([(-1.16, 0.25), (-0.95, 0.335), (-0.6, 0.425), (-0.3, 0.485), (0.1, 0.53), (0.6, 0.565), (0.95, 0.585), (1.12, 0.57)])
    plan = curve([(-1.16, 0.40), (-1.0, 0.485), (-0.68, 0.578), (-0.32, 0.515), (0.0, 0.490), (0.35, 0.545), (0.66, 0.598), (1.0, 0.555), (1.12, 0.52)])
    AX = AXLES["you"]

    def roof(x, y, z):
        ax = np.abs(x)
        return {"front": (0.54 * (y - 0.425) - 0.40 * (z + 0.62) + 0.16 * ax ** 2) / 0.67, "roof": y - (0.800 - 0.22 * ax ** 2 - 0.10 * (z - 0.05) ** 2),
                "rear": (0.78 * (y - 0.785) + 0.235 * (z - 0.20)) / 0.815, "side": (ax - (0.405 - 0.56 * (y - 0.5) - 0.16 * np.clip(z - 0.15, 0, 1))) / 1.14}

    def deck(ax, z):
        return top(z) - 0.085 * (ax / 0.55) ** 2 + 0.215 * bump(z, -0.68, 0.29) * ramp(ax, 0.24, 0.43) + 0.150 * bump(z, 0.65, 0.34) * ramp(ax, 0.26, 0.44) - 0.02 * bump(z, -0.75, 0.3) * bump(ax, 0.15, 0.1)

    def body(x, y, z):
        ax = np.abs(x)
        side = ax - (plan(z) - 0.20 * np.clip(y - 0.38, 0, 1) - 0.13 * np.clip(0.30 - y, 0, 1) + 0.012 * bump(y, 0.40, 0.03))
        f = every(0.05, y - deck(ax, z), side, 0.125 - y, -1.14 + 0.30 * ax ** 2 - z + 0.35 * np.clip(y - 0.22, 0, 1), z - 1.08 + 0.10 * ax ** 2 + 0.25 * np.clip(0.36 - y, 0, 1))
        f = smin(f, every(0.04, *roof(x, y, z).values(), 0.35 - y, z - 0.95), 0.03)  # the last one: its back slope would come out behind the car
        f = arches(f, ax, y, z, AX, 0.032, out=0.572)
        f = cut(f, rbox(*turn(ax, y, z, (0.56, 0.42, 0.215), -14), (0.56, 0.42, 0.215), (0.085, 0.066, 0.085), 0.03), 0.02)  # air in behind the door
        f = cut(f, rbox(ax, y, z, (0.25, 0.215, -1.13), (0.145, 0.034, 0.10), 0.02), 0.014)
        f = cut(f, rbox(x, y, z, (0, 0.43, 1.10), (0.40, 0.040, 0.080), 0.015), 0.01)
        f = cut(f, rbox(x, y, z, (0, 0.24, 1.10), (0.30, 0.055, 0.10), 0.02), 0.012)
        return cut(f, rbox(ax, y, z, (0.2, 0.47, -0.72), (0.085, 0.05, 0.06), 0.02), 0.02)

    def art(x, y, z, view, u, v):
        ax, p = np.abs(x), Paint(len(x), "#0a45d8")
        g = roof(x, y, z)
        over = y - deck(ax, z)
        stripe = np.abs(ax - 0.125) - 0.062
        p.put(np.maximum(stripe, 0.20 - y), "#f2f4f6", 0.28)
        p.put(np.maximum(np.abs(ax - 0.205) - 0.007, 0.20 - y), "#f2f4f6", 0.28)
        p.gap(np.where(view == 0, line(ax, z, [(0.0, -0.98), (0.30, -0.93), (0.335, -0.62)]), 9))
        p.gap(np.where((view == 0) & (z > 0.5), line(ax, z, [(0.0, 0.94), (0.30, 0.92), (0.33, 0.55)]), 9))
        sides = (view == 1) | (view == 2)
        p.gap(np.where(sides, line(z, y, [(-0.36, 0.45), (-0.38, 0.23), (-0.30, 0.17), (0.08, 0.17), (0.16, 0.25), (0.17, 0.47)]), 9))
        p.gap(np.where(sides, line(z, y, [(-0.36, 0.47), (-0.10, 0.765)]), 9), 0.004, 0.005)
        p.put(np.where(sides, rbox(z, y, 0 * z, (0.06, 0.43, 0), (0.04, 0.012, 1), 0.008), 9), "#0a0b0d", 0.4, 0, 0.3)
        at = np.where(view == 2, 0.12, -0.12)
        d = np.hypot(u - at, v - 0.335)
        p.put(np.where(sides, d - 0.125, 9), "#f7f7f4", 0.3).put(np.where(sides, np.abs(d - 0.113) - 0.005, 9), "#101216", 0.3)
        p.put(np.where(sides, words(u, v, "7", (at, 0.335), 0.145, "black", 0.16), 9), "#101216", 0.3)
        low = np.where(sides, poly(z, y, [(-0.50, 0.185), (0.44, 0.205), (0.44, 0.19), (-0.50, 0.155)]), 9)
        p.put(low, "#f2f4f6", 0.3)
        side = np.where((ax > 0.2) & (over > 0.0), np.minimum(np.minimum(-g["front"] - 0.045, -g["roof"] - 0.035), np.minimum(over - 0.012, -0.06 - (z - 0.30))), -9)
        near = np.stack(list(g.values())).argmax(0)  # which face of the cabin this point is on
        p.glass(np.where((near == 3) & ~on_pod(ax, y, z, AX), side, -9))
        p.glass(np.where((near == 0) & ~on_pod(ax, y, z, AX), np.minimum(np.minimum(-g["side"] - 0.035, -g["roof"] - 0.02), z + 0.575 - 0.55 * ax ** 2), -9))
        back = np.where((near == 2) & (z > 0.2), np.minimum(np.minimum(-g["side"] - 0.05, -g["roof"] - 0.03), np.minimum(over - 0.03, 0.78 - z)), -9)
        p.glass(back)
        for k in range(5):  # slats over the engine
            p.put(np.where(back > 0.01, np.abs(z - 0.36 - k * 0.085) - 0.017, 9), "#101114", 0.42, 0, 0.1, h=0.012)
        lamp = np.where((view == 0) | (view == 3), poly(ax, z, [(0.28, -1.00), (0.46, -0.93), (0.50, -0.80), (0.41, -0.84), (0.28, -0.95)]), 9)
        p.put(lamp - 0.012, "#0c0d0f", 0.4, 0, 0.3).put(lamp, "#dfe8f0", 0.06, 0.15, 1, h=-0.003).put(np.maximum(lamp, np.hypot(ax - 0.40, z + 0.86) - 0.038), "#ffffff", 0.04, 0.6, 1)
        tail = np.where((view == 4) & (z > 1.0), np.maximum(np.abs(y - 0.43) - 0.032, ax - 0.385), 9)
        p.put(tail, "#101114", 0.5, 0, 0.2).put(np.maximum(tail + 0.006, 0.19 - ax), "#c01510", 0.08, 0, 1, h=0.004)
        dark = np.where((z < -0.98) & (view == 3), np.maximum(np.abs(y - 0.215) - 0.036, np.abs(ax - 0.25) - 0.147), 9)
        p.put(dark, "#0a0b0c", 0.6, 0, 0)
        p.put(np.where((view == 4) & (y < 0.30), np.maximum(ax - 0.302, np.abs(y - 0.24) - 0.057), 9), "#0a0b0c", 0.6, 0, 0)
        p.put(np.where(sides, poly(z, y, [(0.13, 0.350), (0.125, 0.465), (0.30, 0.495), (0.305, 0.375)]), 9) + np.where(ax < plan(z) - 0.03, 0, 9), "#08090a", 0.7, 0, 0)
        p.put(np.where((view == 0) & (np.abs(z + 0.72) < 0.1), rbox(ax, z, 0 * z, (0.2, -0.72, 0), (0.082, 0.056, 1), 0.02) + np.where(y < deck(ax, z) - 0.012, 0, 9), 9), "#08090a", 0.7, 0, 0)
        return p

    blade = lambda x, y, z: smin(rbox(*turn(x, y, z, (0, 0.86, 0.98), -9), (0, 0.86, 0.98), (0.57, 0.013, 0.135), 0.012), rbox(*turn(x, y, z, (0, 0.89, 1.09), -32), (0, 0.89, 1.09), (0.56, 0.009, 0.05), 0.008), 0.004)  # noqa: E731
    parts = [
        (blade, (-0.66, 0.78, 0.78), (0.66, 0.96, 1.2), 0.009, 700, gloss("#eef1f4")),
        (lambda x, y, z: rbox(np.abs(x), y, z, (0.575, 0.85, 0.985), (0.011, 0.075, 0.165), 0.01), (-0.64, 0.74, 0.78), (0.64, 0.96, 1.2), 0.009, 500, ("#0a45d8", 0.34, 0.55, 1.0, 1)),
        (lambda x, y, z: rod(np.abs(x), y, z, (0.27, 0.52, 0.88), (0.27, 0.86, 0.99), 0.020), (-0.33, 0.45, 0.8), (0.33, 0.9, 1.06), 0.012, 400, BLACK),
        (lambda x, y, z: many(0.02, rbox(x, y, z, (0, 0.122, -0.99), (0.47 - 0.35 * np.clip(-1.0 - z, 0, 1), 0.013, 0.20), 0.01), rbox(np.abs(x), y, z, (0.455, 0.13, 0.0), (0.045, 0.02, 0.36), 0.012), rbox(x, y, z, (0, 0.125, 0.05), (0.40, 0.04, 1.0), 0.02)), (-0.56, 0.05, -1.24), (0.56, 0.2, 1.1), 0.014, 900, BLACK),
        (lambda x, y, z: rbox(np.abs(x) - 0.06 * np.round(np.clip(np.abs(x) / 0.06, 0, 4)), y, z, (0, 0.20, 1.03), (0.006, 0.055, 0.10), 0.005), (-0.28, 0.12, 0.9), (0.28, 0.28, 1.16), 0.008, 700, BLACK),
        (lambda x, y, z: tube(np.abs(x), y, z, (0.075, 0.335, 1.07), 0.052, 0.06, 0.038), (-0.15, 0.26, 0.98), (0.15, 0.41, 1.16), 0.007, 900, CHROME),
        (lambda x, y, z: smin(ell(np.abs(x), y, z, (0.475, 0.575, -0.335), (0.045, 0.032, 0.028)), rod(np.abs(x), y, z, (0.40, 0.53, -0.33), (0.47, 0.57, -0.335), 0.011), 0.02), (-0.54, 0.49, -0.40), (0.54, 0.63, -0.28), 0.008, 500, ("#0a45d8", 0.34, 0.55, 1.0, 1)),
    ]
    return body, (-0.66, 0.04, -1.24), (0.66, 0.90, 1.20), art, parts, None


# ------------------------------------------------------------ 2. Razorback: a muscle car with its engine through the bonnet
def flames(a, b, rows, long=1.35, seed=0.0):
    """Hot-rod flames running back from a = 0. b is the other way across; rows are (middle, half width, length)."""
    f = np.full(a.shape, 9.0)
    for k, (mid, half, reach) in enumerate(rows):
        t = np.clip(a / (reach * long), 0, 1)
        m = mid + 0.030 * np.sin(t * 5.2 + k * 2.1 + seed) * t
        w = half * np.sqrt(np.clip(1 - t, 0, 1)) * (1 - 0.35 * np.sin(np.pi * np.clip(t * 1.5, 0, 1)) ** 2) - 0.004
        f = smin(f, np.where(a < reach * long, np.abs(b - m) - w, 0.05 + a - reach * long), 0.008)
    return f


def muscle():
    top = curve([(-1.16, 0.505), (-0.9, 0.54), (-0.66, 0.560), (-0.35, 0.555), (0.2, 0.58), (0.7, 0.615), (0.98, 0.625), (1.14, 0.655)])
    plan = curve([(-1.16, 0.525), (-0.95, 0.560), (-0.68, 0.575), (-0.2, 0.510), (0.15, 0.515), (0.64, 0.602), (0.9, 0.575), (1.14, 0.520)])
    AX = AXLES["muscle"]

    def roof(x, y, z):
        ax, y = np.abs(x), y - 0.05
        return {"front": (0.36 * (y - 0.50) - 0.33 * (z + 0.30) + 0.12 * ax ** 2) / 0.49, "roof": y - (0.838 - 0.18 * ax ** 2 - 0.10 * (z - 0.18) ** 2),
                "rear": (0.60 * (y - 0.82) + 0.26 * (z - 0.36)) / 0.654, "side": (ax - (0.435 - 0.45 * (y - 0.5))) / 1.10}

    def deck(ax, z):
        return top(z) - 0.045 * (ax / 0.5) ** 2 + 0.045 * bump(z, -0.70, 0.30) * ramp(ax, 0.30, 0.45) + 0.105 * bump(z, 0.66, 0.36) * ramp(ax, 0.30, 0.46) + 0.022 * ramp(ax, 0.17, 0.14) * ramp(z, -0.98, -0.85) * ramp(z, -0.26, -0.36)

    def body(x, y, z):
        ax = np.abs(x)
        side = ax - (plan(z) - 0.16 * np.clip(y - 0.42, 0, 1) - 0.10 * np.clip(0.32 - y, 0, 1) + 0.010 * ramp(y, 0.385, 0.41) * ramp(y, 0.46, 0.43))
        f = every(0.035, y - deck(ax, z), side, 0.165 - y, -1.12 + 0.08 * ax ** 2 - z - 0.20 * np.clip(y - 0.36, 0, 1), z - 1.10 + 0.10 * ax ** 2 - 0.12 * np.clip(y - 0.5, 0, 1))
        f = smin(f, every(0.035, *roof(x, y, z).values(), 0.35 - y, z - 0.98), 0.022)
        f = arches(f, ax, y, z, AX, 0.030, out=0.578, soft=0.05)
        f = cut(f, rbox(x, y, z, (0, 0.395, -1.15), (0.425, 0.062, 0.06), 0.02), 0.01)
        f = cut(f, rbox(x, y, z, (0, 0.445, 1.125), (0.43, 0.046, 0.085), 0.015), 0.01)
        return cut(f, rbox(x, y, z, (0, 0.60, -0.60), (0.135, 0.10, 0.20), 0.03), 0.01)

    def art(x, y, z, view, u, v):
        ax, p = np.abs(x), Paint(len(x), "#1f8f17", 0.36, 0.6)
        g, over, sides = roof(x, y, z), y - deck(ax, z), (view == 1) | (view == 2)
        a = z + 1.13
        # one field for the whole car, the same from every side, so the flames run round corners without a seam
        fl = np.minimum(np.minimum(flames(a, y, [(0.46, 0.050, 1.0), (0.385, 0.045, 0.72), (0.31, 0.045, 1.12), (0.22, 0.05, 0.62)]), flames(a, ax, [(0.05, 0.062, 0.30), (0.20, 0.055, 0.62), (0.32, 0.050, 0.85), (0.44, 0.052, 1.0)], 1.2, 1.0)), a - 0.085)
        fl = np.where((over > 0.02) & (z > -0.3), 9, fl)
        hot = np.clip(a / 1.35, 0, 1)[:, None]
        col = lin("#ffd60a") * (1 - hot) ** 1.2 + lin("#f2480a") * (1 - (1 - hot) ** 1.2)
        p.put(fl - 0.007, "#11140f", 0.3).put(fl, col, 0.28)
        p.gap(np.where(view == 0, line(ax, z, [(0.415, -1.06), (0.415, -0.31)]), 9)).gap(np.where((view == 0) & (z > 0.8), line(ax, z, [(0.40, 1.07), (0.40, 0.90), (0.0, 0.90)]), 9))
        p.gap(np.where(sides, line(z, y, [(-0.27, 0.50), (-0.28, 0.23), (-0.25, 0.20), (0.24, 0.20), (0.27, 0.24), (0.25, 0.51)]), 9))
        p.put(np.where(sides, rbox(z, y, 0 * z, (0.17, 0.455, 0), (0.042, 0.011, 1), 0.008), 9), "#d8dde2", 0.14, 1, 0, h=0.006)
        near = np.stack(list(g.values())).argmax(0)
        p.glass(np.where((near == 3) & (over > 0) & ~on_pod(ax, y, z, AX), np.minimum(np.minimum(-g["front"] - 0.045, -g["roof"] - 0.04), np.minimum(over - 0.012, 0.40 - z)), -9))
        p.glass(np.where((near == 0) & ~on_pod(ax, y, z, AX), np.minimum(np.minimum(-g["side"] - 0.04, -g["roof"] - 0.02), over - 0.02), -9))
        p.glass(np.where((near == 2) & (z > 0.3), np.minimum(np.minimum(-g["side"] - 0.06, -g["roof"] - 0.03), over - 0.04), -9))
        grille = np.where(view == 3, np.maximum(np.abs(y - 0.395) - 0.060, ax - 0.423), 9)
        p.put(grille, "#0b0c0d", 0.55, 0, 0)
        p.put(np.maximum(grille, np.abs((y - 0.395 + 0.5) % 0.024 - 0.012) - 0.004), "#b9bec4", 0.25, 1, 0, h=0.006)
        tail = np.where(view == 4, np.maximum(np.abs(y - 0.445) - 0.043, ax - 0.428), 9)
        p.put(tail, "#0c0d0f", 0.5, 0, 0)
        p.put(np.maximum(tail + 0.008, np.abs((ax - 0.10) % 0.105 - 0.0525) - 0.043) + np.where(ax < 0.10, 9, 0), "#bb1410", 0.08, 0, 1, h=0.004)
        p.put(np.where(view == 4, words(u, v, "RAZOR", (0, 0.445), 0.034, "black"), 9), "#c9ced4", 0.2, 1, 0)
        return p

    def engine(x, y, z):
        ax = np.abs(x)
        f = rbox(x, y, z, (0, 0.56, -0.60), (0.11, 0.06, 0.17), 0.02)
        ribs = 0.007 * np.cos(z * 2 * np.pi / 0.034)
        f = smin(f, rbox(x, y, z, (0, 0.655, -0.60), (0.088, 0.045, 0.145), 0.035) + ribs * 0.6, 0.008)
        f = smin(f, disc(x, y, z, (0, 0.64, -0.80), 0.066, 0.018, "z"), 0.004)
        return smin(f, rbox(ax, y, z, (0.165, 0.545, -0.60), (0.032, 0.022, 0.16), 0.014), 0.008)

    def scoop(x, y, z):
        f = every(0.02, rbox(x, y, z, (0, 0.765, -0.60), (0.125, 0.052, 0.135), 0.03), y - 0.815 + 0.18 * np.clip(z + 0.62, 0, 1))
        return cut(f, rbox(x, y, z, (0, 0.768, -0.75), (0.104, 0.034, 0.09), 0.015), 0.006)

    pipe = lambda x, y, z: path(np.abs(x), y, z, [(0.43, 0.27, -0.40), (0.545, 0.215, -0.33), (0.575, 0.165, -0.20), (0.575, 0.160, 0.28)], [0.030, 0.034, 0.037, 0.040], 0.02)  # noqa: E731
    bow = lambda x, y, z, s, h: rbox(x, y, z * s - 0.06 * x ** 2, (0, h, 1.135), (0.49, 0.030, 0.030), 0.018)  # noqa: E731
    parts = [
        (lambda x, y, z: engine(x, y - 0.05, z), (-0.24, 0.50, -0.86), (0.24, 0.79, -0.38), 0.009, 1800, CHROME),
        (lambda x, y, z: scoop(x, y - 0.05, z), (-0.16, 0.73, -0.78), (0.16, 0.90, -0.42), 0.008, 700, CHROME),
        (lambda x, y, z: rbox(x - 0.07 * np.round(np.clip(x / 0.07, -1, 1)), y, z, (0, 0.818, -0.69), (0.028, 0.026, 0.005), 0.004), (-0.12, 0.77, -0.71), (0.12, 0.86, -0.67), 0.006, 300, ("#c2240f", 0.3, 0.0, 1.0, 0)),
        (pipe, (-0.64, 0.09, -0.48), (0.64, 0.33, 0.36), 0.012, 1100, CHROME),
        (lambda x, y, z: np.minimum(bow(x, y, z, -1, 0.265), bow(x, y, z, 1, 0.285)), (-0.54, 0.2, -1.26), (0.54, 0.35, 1.26), 0.012, 1000, CHROME),
        (lambda x, y, z: np.minimum(disc(np.abs(x), y, z, (0.365, 0.395, -1.105), 0.050, 0.025, "z", 0.018), disc(np.abs(x), y, z, (0.25, 0.395, -1.105), 0.050, 0.025, "z", 0.018)), (-0.43, 0.32, -1.15), (0.43, 0.47, -1.06), 0.009, 900, LENS),
        (lambda x, y, z: np.minimum(tube(np.abs(x), y, z, (0.365, 0.395, -1.10), 0.060, 0.026, 0.049), tube(np.abs(x), y, z, (0.25, 0.395, -1.10), 0.060, 0.026, 0.049)), (-0.44, 0.32, -1.15), (0.44, 0.47, -1.06), 0.007, 1000, CHROME),
        (lambda x, y, z: rbox(x, y, z, (0, 0.165, 0.0), (0.42, 0.035, 1.02), 0.02), (-0.5, 0.1, -1.1), (0.5, 0.23, 1.1), 0.02, 300, BLACK),
        (lambda x, y, z: rbox(np.abs(x), y, z, (0.485, 0.640, -0.17), (0.035, 0.022, 0.016), 0.012), (-0.55, 0.59, -0.21), (0.55, 0.69, -0.13), 0.008, 300, CHROME),
    ]
    return body, (-0.66, 0.08, -1.26), (0.66, 0.92, 1.24), art, parts, None


# ------------------------------------------------------------ 3. Dune Bug: an open buggy with a cage and a driver
def bug():
    top = curve([(-1.06, 0.36), (-0.85, 0.43), (-0.55, 0.51), (-0.30, 0.585), (-0.12, 0.60), (0.1, 0.56), (0.45, 0.58), (0.66, 0.52), (0.9, 0.44), (1.0, 0.40)])
    plan = curve([(-1.06, 0.20), (-0.85, 0.28), (-0.5, 0.345), (-0.2, 0.415), (0.25, 0.43), (0.55, 0.385), (0.9, 0.29), (1.0, 0.25)])

    def body(x, y, z):
        ax = np.abs(x)
        f = every(0.07, y - top(z) + 0.10 * (ax / 0.4) ** 2, ax - plan(z) + 0.20 * np.clip(0.42 - y, 0, 1), 0.20 + 0.10 * np.clip(-z - 0.6, 0, 1) - y, -1.02 + 0.8 * ax ** 2 - z, z - 0.78 + 0.4 * ax ** 2)
        f = cut(f, rbox(x, y, z, (0, 0.66, 0.15), (0.295, 0.26, 0.33), 0.09), 0.03)
        for zw, r in ((-0.72, 0.30), (0.62, 0.40)):  # cycle wings
            w = every(0.012, np.abs(np.hypot(y - r, z - zw) - (r + 0.075)) - 0.014, np.abs(ax - 0.475) - 0.145, (r + 0.10 + 0.25 * (z - zw)) - y)
            f = smin(f, w, 0.03)
        return f

    def art(x, y, z, view, u, v):
        ax, p = np.abs(x), Paint(len(x), "#f5b400", 0.34, 0.35)
        sides = (view == 1) | (view == 2)
        inside = (ax < 0.30) & (np.abs(z - 0.15) < 0.345) & (y < top(z) - 0.10 * (ax / 0.4) ** 2 - 0.012) & (y > 0.38)
        p.put(np.where((view == 0) & (z < -0.2) & (ax < 0.32), np.abs(ax - 0.0) - 0.085, 9), "#15171b", 0.3).put(np.where((view == 0) & (z < -0.2), np.abs(ax - 0.115) - 0.009, 9), "#15171b", 0.3)
        p.put(np.where((view == 0) & (z < -0.2), words(x, -z, "42", (0, 0.50), 0.115, "impact"), 9), "#f7f3e6", 0.3)
        at = np.where(view == 2, -0.12, 0.12)
        d = np.hypot(u - at, v - 0.345)
        p.put(np.where(sides & (ax > 0.3) & (ax < 0.45), d - 0.078, 9), "#f7f3e6", 0.3)
        p.gap(np.where((view == 0) & (z < -0.2), line(ax, z, [(0.0, -0.93), (0.15, -0.90), (0.25, -0.36), (0.0, -0.33)]), 9))
        p.put(np.where(sides & (ax < 0.45) & (d > 0.078), np.abs(y - 0.335) - 0.012, 9), "#15171b", 0.3)
        p.put(np.where(sides & (ax > 0.3) & (ax < 0.45), words(u, v, "42", (at, 0.345), 0.080, "impact"), 9), "#15171b", 0.3)
        p.put(np.where(inside, -1.0, 9), "#16171a", 0.62, 0, 0)
        return p

    def cage(x, y, z):
        ax = np.abs(x)
        r = 0.021
        return many(0.018, path(ax, y, z, [(0.34, 0.50, -0.26), (0.29, 1.03, -0.10), (0.29, 1.07, 0.02), (0.30, 1.06, 0.44), (0.33, 0.95, 0.52), (0.31, 0.46, 0.72)], r, 0.02), rod(x, y, z, (-0.29, 1.05, -0.06), (0.29, 1.05, -0.06), r), rod(x, y, z, (-0.30, 1.05, 0.46), (0.30, 1.05, 0.46), r),
                    rod(ax, y, z, (0.31, 0.56, 0.42), (0.31, 1.0, 0.48), r), rod(x, y, z, (-0.31, 0.80, 0.46), (0.31, 0.80, 0.46), r), rod(ax, y, z, (0.29, 1.06, -0.04), (0.0, 1.06, 0.44), r * 0.85), path(ax, y, z, [(0.22, 0.30, -1.04), (0.24, 0.44, -1.09), (0.0, 0.46, -1.11)], r), rod(ax, y, z, (0.22, 0.30, -1.04), (0.20, 0.30, -0.85), r))

    def motor(x, y, z):
        ax = np.abs(x)
        f = many(0.012, rbox(x, y, z, (0, 0.50, 0.86), (0.13, 0.10, 0.13), 0.03), rbox(ax, y, z, (0.20, 0.50, 0.84), (0.075, 0.07, 0.11), 0.02) + 0.006 * np.cos(x * 2 * np.pi / 0.030), disc(x, y, z, (0, 0.60, 0.97), 0.085, 0.022, "z", 0.01))
        f = np.minimum(f, path(ax, y, z, [(0.20, 0.45, 0.94), (0.22, 0.40, 1.06), (0.14, 0.46, 1.12), (0.11, 0.80, 1.16)], [0.024, 0.026, 0.03, 0.045], 0.02))
        f = cut(f, rod(ax, y, z, (0.112, 0.74, 1.152), (0.108, 0.90, 1.172), 0.033), 0.004)
        return np.minimum(f, many(0.004, disc(ax, y, z, (0.085, 0.66, 0.82), 0.032, 0.06, "y"), disc(ax, y, z, (0.085, 0.73, 0.82), 0.046, 0.012, "y")))

    def man(x, y, z):
        return many(0.03, rbox(x, y, z, (0, 0.62, 0.20), (0.13, 0.13, 0.085), 0.06), path(np.abs(x), y, z, [(0.14, 0.70, 0.19), (0.19, 0.58, 0.08), (0.09, 0.62, -0.06)], [0.042, 0.037, 0.030], 0.02))

    parts = [
        (cage, (-0.40, 0.25, -1.16), (0.40, 1.12, 0.78), 0.011, 3400, CHROME),
        (motor, (-0.32, 0.34, 0.68), (0.32, 0.86, 1.24), 0.010, 3000, CHROME),
        (man, (-0.27, 0.45, -0.13), (0.27, 0.80, 0.32), 0.012, 700, ("#e9e6de", 0.6, 0.0, 0.0, 0)),
        (lambda x, y, z: cut(ell(x, y, z, (0, 0.87, 0.17), (0.115, 0.118, 0.132)), rbox(x, y, z, (0, 0.87, 0.06), (0.09, 0.034, 0.075), 0.02), 0.008), (-0.14, 0.73, 0.0), (0.14, 1.01, 0.33), 0.009, 900, gloss("#c71f16")),
        (lambda x, y, z: every(0.006, ell(x, y, z, (0, 0.87, 0.17), (0.106, 0.110, 0.122)), np.abs(y - 0.87) - 0.034), (-0.13, 0.82, 0.03), (0.13, 0.92, 0.31), 0.009, 250, ("#0a0c10", 0.06, 0.0, 1.0, 0)),
        (lambda x, y, z: smin(rbox(*turn(x, y, z, (0, 0.62, 0.34), 10), (0, 0.62, 0.34), (0.17, 0.19, 0.035), 0.03), rbox(x, y, z, (0, 0.46, 0.18), (0.17, 0.04, 0.16), 0.03), 0.02), (-0.2, 0.4, 0.0), (0.2, 0.86, 0.44), 0.013, 500, BLACK),
        (lambda x, y, z: np.minimum(np.abs(np.hypot(np.hypot(x, (y - 0.63) * 0.9 - (z + 0.09) * 0.42) - 0.085, (z + 0.09) * 0.9 + (y - 0.63) * 0.42)) - 0.013, rod(x, y, z, (0, 0.63, -0.09), (0, 0.50, -0.26), 0.016)), (-0.12, 0.46, -0.30), (0.12, 0.74, -0.02), 0.008, 600, BLACK),
        (lambda x, y, z: np.minimum(ell(np.abs(x), y, z, (0.215, 0.53, -0.86), (0.062, 0.062, 0.062)), disc(x - 0.135 * np.clip(np.round(x / 0.135 - 0.5) + 0.5, -1.5, 1.5), y, z, (0, 1.135, -0.06), 0.052, 0.032, "z", 0.014)), (-0.29, 0.45, -0.94), (0.29, 1.20, -0.01), 0.011, 1300, CHROME),
        (lambda x, y, z: np.minimum(disc(np.abs(x), y, z, (0.215, 0.53, -0.912), 0.048, 0.013, "z", 0.010), disc(x - 0.135 * np.clip(np.round(x / 0.135 - 0.5) + 0.5, -1.5, 1.5), y, z, (0, 1.135, -0.094), 0.042, 0.009, "z", 0.006)), (-0.29, 0.46, -0.94), (0.29, 1.19, -0.07), 0.009, 700, LENS),
        (lambda x, y, z: many(0.01, rbox(x, y, z, (0, 0.235, -0.05), (0.27, 0.03, 0.85), 0.02), rod(np.abs(x), y, z, (0.42, 0.30, -0.72), (0.20, 0.33, -0.66), 0.022), rod(np.abs(x), y, z, (0.42, 0.40, 0.62), (0.22, 0.36, 0.56), 0.028)), (-0.46, 0.17, -0.95), (0.46, 0.46, 0.85), 0.015, 700, BLACK),
    ]
    return body, (-0.66, 0.10, -1.12), (0.66, 0.98, 1.16), art, parts, None


# ------------------------------------------------------------ 4. Hot Toast: a chrome toaster on a hot-rod frame
def toast():
    AX = AXLES["toast"]

    def case(x, y, z):
        return rbox(x, y, z, (0, 0.735, 0.10), (0.365 - 0.04 * np.clip(y - 0.6, 0, 1), 0.345, 0.56), 0.15)

    def frame(x, y, z):
        ax = np.abs(x)
        f = every(0.03, np.abs(y - 0.29) - 0.065, ax - curve([(-1.1, 0.20), (-0.7, 0.24), (-0.3, 0.36), (0.2, 0.40), (0.9, 0.36), (1.05, 0.30)])(z), -1.02 - z, z - 1.02)
        return smin(f, every(0.03, rbox(x, y, z, (0, 0.46, -0.78), (0.17, 0.15, 0.20), 0.05), -0.96 - z + 0.10 * (0.6 - y)), 0.03)

    def body(x, y, z):
        f = case(x, y, z)
        for s in (-1, 1):
            f = cut(f, rbox(x, y, z, (s * 0.15, 1.05, 0.10), (0.060, 0.16, 0.43), 0.03), 0.016)
        f = cut(f, rbox(x, y, z, (0.0, 0.70, 0.66), (0.022, 0.20, 0.06), 0.01), 0.006)
        f = smin(f, rbox(x, y, z, (0, 0.40, 0.10), (0.335, 0.06, 0.53), 0.02), 0.006)
        f = smin(f, frame(x, y, z), 0.008)
        return cut(f, disc(np.abs(x), y, z, (0.50, 0.34, 0.62), 0.385, 0.16, "x", 0.02), 0.012)

    def art(x, y, z, view, u, v):
        ax, sides = np.abs(x), (view == 1) | (view == 2)
        p = Paint(len(x), "#c3160e", 0.34, 0.5)
        shell = case(x, y, z) < 0.012
        p.put(np.where(shell, -1.0, 9), "#dfe3e8", 0.13, 1.0, 0.0)
        p.put(np.where((y > 0.357) & (np.abs(z - 0.1) < 0.57) & (y < 0.47), y - 0.462, 9), "#141519", 0.42, 0, 0.1)
        for k in range(3):  # pressed lines round the case
            p.gap(np.where(shell & sides, np.abs(y - 0.52 - k * 0.030), 9), 0.005, 0.008)
        out = np.where(shell & sides, rbox(u, v, 0 * u, (np.where(view == 2, -0.10, 0.10), 0.765, 0), (0.37, 0.115, 1), 0.10), 9)
        p.put(out, "#c3160e", 0.28, 0, 1).put(np.abs(out + 0.016) - 0.005, "#fff4dc", 0.28, 0, 1)
        p.put(np.where(shell & sides, words(u, v, "Hot Toast", (np.where(view == 2, -0.10, 0.10), 0.765), 0.088, "ui", 0.05), 9), "#fff4dc", 0.28, 0, 1)
        p.glass(np.where(shell & (view == 3), -rbox(x, y, 0 * x, (0, 0.80, 0), (0.235, 0.115, 1), 0.05), -9))
        slot = shell & (np.abs(ax - 0.15) < 0.072) & (np.abs(z - 0.10) < 0.44) & (y > 0.85) & (case(x, y, z) < -0.012)
        p.put(np.where(slot, -1.0, 9), "#2a1a12", 0.6, 0, 0)
        g = np.where((view == 3) & (z < -0.85), rbox(x, y, 0 * x, (0, 0.465, 0), (0.135, 0.115, 1), 0.04), 9)
        p.put(g, "#0c0d0f", 0.5, 0, 0).put(np.maximum(g, np.abs((x + 0.5) % 0.036 - 0.018) - 0.007), "#d8dde2", 0.15, 1, 0, h=0.008).put(np.abs(g) - 0.012, "#d8dde2", 0.12, 1, 0, h=0.008)
        return p

    def slice_(a, b):  # the outline: straight sides, a waist, two shoulders that run into one flat crown
        return many(0.06, rbox(a, b, 0 * a, (0, -0.10, 0), (0.300, 0.27, 1), 0.05), rbox(a, b - 0.05 * (a / 0.35) ** 2 * -1, 0 * a, (0, 0.195, 0), (0.350, 0.120, 1), 0.105))

    def loaf(x, y, z, s):
        a, b = z - 0.10, y - 1.16
        f = slice_(a, b)
        return smax(f, np.abs(x - s * 0.15) - 0.042, 0.022)

    def crust(p, n):
        x, y, z = p.T
        a, b = z - 0.10, y - 1.16
        edge = slice_(a, b)
        t = np.clip(0.55 + 0.5 * noise3(z * 9, y * 9, x * 3, 3) + 0.35 * noise3(z * 25, y * 25, x, 5) + 3.2 * (edge + 0.10), 0, 1)[:, None]
        c = lin("#e2ab5e") * (1 - t) + lin("#8a4a17") * t
        e = ramp(edge, -0.035, -0.012)[:, None]
        return c * (1 - e) + lin("#5b2a0c") * e

    def pipes(x, y, z):
        ax = np.abs(x)
        f = np.full(np.broadcast(x, y).shape, 9.0)
        for k in range(3):
            z0 = -0.88 + k * 0.10
            f = np.minimum(f, path(ax, y, z, [(0.15, 0.50, z0), (0.27, 0.50, z0 + 0.02), (0.34, 0.42, z0 + 0.10), (0.395, 0.28 + 0.012 * k, -0.42)], 0.022, 0.015))
        return smin(f, path(ax, y, z, [(0.395, 0.29, -0.43), (0.425, 0.26, -0.25), (0.43, 0.25, 0.18)], [0.035, 0.040, 0.044], 0.02), 0.02)

    parts = [
        (lambda x, y, z: np.minimum(loaf(x, y, z, -1), loaf(x, y - 0.05, z, 1)), (-0.22, 0.85, -0.36), (0.22, 1.60, 0.56), 0.013, 5200, ("#ffffff", 0.85, 0.0, 0.0, 0), crust),
        (pipes, (-0.50, 0.18, -0.95), (0.50, 0.56, 0.26), 0.011, 2600, CHROME),
        (lambda x, y, z: np.minimum(ell(np.abs(x), y, z, (0.29, 0.50, -0.86), (0.072, 0.072, 0.080)), rod(np.abs(x), y, z, (0.15, 0.40, -0.80), (0.28, 0.48, -0.83), 0.016)), (-0.38, 0.36, -0.96), (0.38, 0.59, -0.76), 0.010, 900, CHROME),
        (lambda x, y, z: disc(np.abs(x), y, z, (0.29, 0.50, -0.925), 0.058, 0.016, "z", 0.013), (-0.37, 0.42, -0.96), (0.37, 0.58, -0.89), 0.008, 500, LENS),
        (lambda x, y, z: smin(rbox(x, y, z, (0, 0.80, 0.735), (0.085, 0.030, 0.035), 0.02), rbox(x, y, z, (0, 0.80, 0.69), (0.018, 0.016, 0.05), 0.008), 0.01), (-0.11, 0.75, 0.62), (0.11, 0.85, 0.79), 0.009, 350, BLACK),
        (lambda x, y, z: np.minimum(disc(x, y, z, (0.20, 0.60, 0.675), 0.060, 0.026, "z", 0.012), rbox(x, y, z, (0.20, 0.632, 0.704), (0.007, 0.022, 0.006), 0.003)), (0.12, 0.52, 0.63), (0.28, 0.68, 0.73), 0.008, 450, gloss("#c3160e")),
        (lambda x, y, z: many(0.01, rbox(x, y, z, (0, 0.335, -0.66), (0.40, 0.018, 0.022), 0.012), rod(np.abs(x), y, z, (0.40, 0.24, -0.66), (0.18, 0.30, -0.60), 0.018), rbox(x, y, z, (0, 0.215, 0.1), (0.30, 0.03, 0.86), 0.02), rod(np.abs(x), y, z, (0.42, 0.34, 0.62), (0.20, 0.30, 0.6), 0.03)), (-0.45, 0.16, -0.86), (0.45, 0.39, 1.0), 0.014, 800, STEEL),
        (lambda x, y, z: np.minimum(disc(np.abs(x), y, z, (0.22, 0.33, 1.02), 0.045, 0.02, "z", 0.014), rbox(x, y, z, (0, 0.27, 1.035), (0.30, 0.016, 0.014), 0.01)), (-0.33, 0.23, 0.98), (0.33, 0.39, 1.07), 0.009, 500, RED),
    ]
    del AX
    return body, (-0.50, 0.16, -1.10), (0.50, 1.14, 1.10), art, parts, None


# ------------------------------------------------------------ 5. Vanilla Ice Van
def van():
    AX = AXLES["van"]

    def planes(x, y, z):
        ax = np.abs(x)
        return {"wind": (0.36 * (y - 0.58) * 1.0 - 0.52 * (z + 1.02) * 1.0 + 0.10 * ax ** 2) / 0.632, "roof": y - (1.125 - 0.10 * ax ** 2 - 0.02 * (z - 0.2) ** 2), "side": ax - (0.527 - 0.07 * np.clip(y - 0.5, 0, 1) - 0.06 * np.clip(0.3 - y, 0, 1)), "back": z - 1.08 + 0.06 * ax ** 2 + 0.04 * np.clip(y - 0.6, 0, 1), "nose": -1.10 + 0.16 * ax ** 2 + 0.20 * np.clip(y - 0.45, 0, 1) - z}

    def body(x, y, z):
        ax, g = np.abs(x), planes(x, y, z)
        f = every(0.075, *g.values(), 0.165 - y)
        f = arches(f, ax, y, z, AX, 0.030, out=0.520, gap=0.036, soft=0.03)
        f = cut(f, rbox(ax, y, z, (0.55, 0.80, 0.30), (0.055, 0.150, 0.34), 0.03), 0.01)
        return cut(f, rbox(x, y, z, (0, 0.335, -1.12), (0.21, 0.050, 0.05), 0.03), 0.01)

    def art(x, y, z, view, u, v):
        ax, p, g = np.abs(x), Paint(len(x), "#fff3dc", 0.30, 0.0), planes(x, y, z)
        sides = (view == 1) | (view == 2)
        run = np.where(sides, z, x * 1.0 + np.where(view == 3, -1.3, 1.3))
        drip = 0.50 - 0.055 * np.sin(run * 13.0) * np.sin(run * 4.1 + 1) - 0.030 * np.sin(run * 24.0 + 0.8)  # strawberry sauce running down
        p.put(np.where(view == 0, 9, np.maximum(y - 0.60, drip - 0.09 - y)), "#ff6fa5", 0.28, 0, 1, 0.003, h=0.006)
        low = np.where(view == 0, 9, y - 0.315)
        p.put(low, "#23a6a0", 0.32, 0.3, 1).put(np.where(view == 0, 9, np.abs(y - 0.322) - 0.006), "#fffaf0", 0.3)
        a, b = np.where(sides, z, x), np.where(view == 0, 0, y)  # sprinkles in the sauce
        cell = 0.066
        ia, ib = np.floor(a / cell), np.floor(b / cell)
        rnd = lambda s: np.abs(np.sin(ia * 127.1 + ib * 311.7 + s) * 43758.5453) % 1  # noqa: E731
        t, oa, ob = rnd(1) * np.pi, (ia + 0.35 + 0.3 * rnd(2)) * cell, (ib + 0.35 + 0.3 * rnd(3)) * cell
        da, db = a - oa, b - ob
        d = np.hypot(np.maximum(np.abs(da * np.cos(t) + db * np.sin(t)) - 0.013, 0), -da * np.sin(t) + db * np.cos(t)) - 0.0052
        k = (rnd(4) * 4).astype(int)
        cols = np.array([lin(c) for c in ("#fff7d6", "#ffd21a", "#2f7bff", "#ffffff")])[k]
        sauce = np.maximum(y - 0.585, drip - 0.075 - y)
        p.put(np.where((view == 0) | (rnd(5) < 0.25), 9, np.maximum(d, sauce)), cols, 0.3, 0, 1, h=0.003)
        hatch = np.where(sides, rbox(z, y, 0 * z, (0.30, 0.80, 0), (0.335, 0.145, 1), 0.028), 9)
        p.put(hatch, "#1a1410", 0.6, 0, 0)
        tubs = np.where(hatch < -0.02, np.hypot((z - 0.30 + 0.5 * 0.13) % 0.13 - 0.065, (y - 0.70) * 1.2) - 0.052, 9)
        tc = np.array([lin(c) for c in ("#f7d9a0", "#f58fb0", "#7a4a2a", "#a8dcb0", "#fff4e0", "#c96a8c")])[np.clip(((z + 0.1) / 0.13).astype(int), 0, 5)]
        p.put(tubs, tc, 0.6, 0, 0.2).put(np.abs(hatch) - 0.013, "#d8dde2", 0.16, 1, 0, h=0.006)
        p.gap(np.where(sides, line(z, y, [(-0.36, 0.20), (-0.36, 1.02), (-0.62, 1.02), (-0.86, 0.66), (-0.86, 0.54)]), 9))
        p.glass(np.where(sides, -poly(z, y, [(-0.83, 0.665), (-0.415, 0.665), (-0.415, 0.97), (-0.625, 0.97)]) - 0.012, -9))
        p.glass(np.where((view == 3) | (view == 0), np.where(g["wind"] > np.maximum(g["nose"], g["roof"]) - 0.004, np.minimum(np.minimum(-g["side"] - 0.055, -g["roof"] - 0.065), y - 0.645), -9), -9))
        p.glass(np.where(view == 4, -rbox(ax, y, 0 * x, (0.20, 0.84, 0), (0.135, 0.12, 1), 0.04), -9)).gap(np.where(view == 4, np.abs(x), 9))
        p.put(np.where((view == 1) | (view == 2), words(u, v, "ICE", (np.where(view == 2, -0.845, 0.845), 0.80), 0.110, "black"), 9), "#ff4f90", 0.3)
        p.put(np.where(view == 3, np.maximum(np.abs(y - 0.335) - 0.046, ax - 0.205), 9), "#0c0d0f", 0.5, 0, 0)
        p.put(np.where(view == 3, np.maximum(np.maximum(np.abs(y - 0.335) - 0.046, ax - 0.205), np.abs((y - 0.335 + 0.5) % 0.026 - 0.013) - 0.005), 9), "#cfd4da", 0.2, 1, 0, h=0.006)
        p.put(np.where(view == 4, rbox(ax, y, 0 * x, (0.42, 0.42, 0), (0.035, 0.058, 1), 0.02), 9), "#bb1410", 0.08, 0, 1, h=0.005)
        return p

    def awning(x, y, z):
        ax = np.abs(x)
        f = every(0.008, np.abs((y - 0.985) + 0.52 * (ax - 0.49)) - 0.013, np.abs(z - 0.30) - 0.40, 0.46 - ax, ax - 0.715)
        return smin(f, every(0.006, np.abs(ax - 0.705) - 0.010, np.abs(z - 0.30) - 0.40, y - 0.882, 0.826 + 0.020 * np.abs(np.sin(z * np.pi / 0.10)) - y), 0.01)

    stripes = lambda p, n: np.where((np.floor((p[:, 2] + 0.10) / 0.10) % 2 == 0)[:, None], lin("#ff5f98"), lin("#fffaf0"))  # noqa: E731

    def cone(x, y, z):
        r = np.hypot(x, z - 0.12)
        return every(0.012, (r - 0.205 * (y - 1.12) / 0.46 - 0.028) / 1.09, 1.12 - y, y - 1.56) + 0.0045 * np.maximum(np.cos(np.arctan2(z - 0.12, x) * 9 + y * 34), np.cos(np.arctan2(z - 0.12, x) * 9 - y * 34))

    def waffle(p, n):
        a = np.arctan2(p[:, 2] - 0.12, p[:, 0]) * 9
        t = np.clip(np.maximum(np.cos(a + p[:, 1] * 34), np.cos(a - p[:, 1] * 34)), 0, 1)[:, None] ** 2
        return lin("#e0a04e") * (1 - t) + lin("#a5611f") * t

    def swirl(x, y, z):
        t = np.arctan2(z - 0.12, x)
        h = np.clip((y - 1.55) / 0.50, 0, 1)
        r = np.hypot(x, z - 0.12)
        rad = 0.265 * (1 - h ** 1.15) + 0.028 * np.cos((h * 4.2) * 2 * np.pi - t) * (1 - h) + 0.012
        return every(0.03, (r - rad) * 0.72, 1.535 - y, y - 2.06)

    parts = [
        (awning, (-0.76, 0.78, -0.14), (0.76, 1.04, 0.74), 0.010, 1800, ("#ffffff", 0.7, 0.0, 0.0, 0), stripes),
        (lambda x, y, z: rbox(np.abs(x), y, z, (0.555, 0.640, 0.30), (0.055, 0.012, 0.35), 0.01), (-0.64, 0.60, -0.10), (0.64, 0.68, 0.70), 0.011, 400, CHROME),
        (cone, (-0.30, 1.06, -0.18), (0.30, 1.62, 0.42), 0.011, 3000, ("#ffffff", 0.7, 0.0, 0.0, 0), waffle),
        (swirl, (-0.34, 1.48, -0.22), (0.34, 2.12, 0.46), 0.014, 2600, ("#fff3df", 0.38, 0.0, 0.5, 0)),
        (lambda x, y, z: np.minimum(ell(x, y, z, (0.01, 2.075, 0.12), (0.062, 0.058, 0.062)), path(x, y, z, [(0.01, 2.12, 0.12), (0.03, 2.18, 0.11), (0.075, 2.215, 0.09)], 0.007)), (-0.07, 2.0, 0.03), (0.10, 2.24, 0.20), 0.007, 600, gloss("#b50f1c")),
        (lambda x, y, z: np.minimum(rbox(x, y, np.abs(z - 0.0) + 0.05 * x ** 2, (0, 0.205, 1.115), (0.50, 0.035, 0.028), 0.018), rbox(np.abs(x), y, z, (0.57, 0.80, -0.76), (0.030, 0.052, 0.012), 0.01)), (-0.64, 0.14, -1.20), (0.64, 0.88, 1.20), 0.013, 1100, CHROME),
        (lambda x, y, z: tube(np.abs(x), y, z, (0.375, 0.425, -1.085), 0.072, 0.030, 0.058), (-0.47, 0.33, -1.14), (0.47, 0.52, -1.03), 0.008, 800, CHROME),
        (lambda x, y, z: disc(np.abs(x), y, z, (0.375, 0.425, -1.088), 0.060, 0.028, "z", 0.022), (-0.46, 0.34, -1.14), (0.46, 0.51, -1.04), 0.009, 500, LENS),
        (lambda x, y, z: rbox(x, y, z, (0, 0.16, 0.0), (0.42, 0.035, 1.0), 0.02), (-0.5, 0.1, -1.1), (0.5, 0.23, 1.1), 0.02, 300, BLACK),
    ]
    return body, (-0.64, 0.08, -1.22), (0.64, 1.22, 1.20), art, parts, None


# ------------------------------------------------------------ 6. Night Shift: long, dark and finned
def night():
    top = curve([(-1.18, 0.23), (-1.0, 0.30), (-0.7, 0.385), (-0.35, 0.455), (0.0, 0.49), (0.5, 0.535), (0.9, 0.55), (1.14, 0.535)])
    plan = curve([(-1.18, 0.34), (-1.02, 0.46), (-0.74, 0.582), (-0.40, 0.500), (-0.05, 0.445), (0.32, 0.52), (0.70, 0.602), (1.0, 0.56), (1.14, 0.50)])
    AX = AXLES["night"]
    bubble = lambda x, y, z: smin(ell(np.abs(x), y, z, (0.095, 0.49, 0.10), (0.205, 0.275, 0.46)), ell(x, y, z, (0, 0.47, 0.45), (0.20, 0.22, 0.50)), 0.05)  # noqa: E731

    def deck(ax, z):
        return top(z) - 0.10 * (ax / 0.55) ** 2 + 0.285 * bump(z, -0.74, 0.30) * ramp(ax, 0.23, 0.43) + 0.185 * bump(z, 0.69, 0.36) * ramp(ax, 0.25, 0.44) + 0.035 * bump(ax, 0.0, 0.05) * ramp(z, -0.15, -0.4)

    def body(x, y, z):
        ax = np.abs(x)
        side = ax - (plan(z) - 0.22 * np.clip(y - 0.36, 0, 1) - 0.16 * np.clip(0.30 - y, 0, 1))
        f = every(0.045, y - deck(ax, z), side, 0.12 - y, -1.17 + 0.9 * np.abs(ax - 0.30) ** 1.6 - z + 0.4 * np.clip(y - 0.22, 0, 1), z - 1.10 + 0.5 * np.clip(0.34 - y, 0, 1))
        f = smin(f, bubble(x, y, z), 0.025)
        fin = every(0.012, poly(z, y, [(0.42, 0.46), (0.82, 0.66), (1.26, 0.92), (1.20, 0.62), (1.06, 0.40)]), np.abs(ax - 0.455 + 0.12 * (y - 0.5)) - 0.022)
        f = smin(f, fin, 0.035)
        f = arches(f, ax, y, z, AX, 0.034, out=0.578, soft=0.07)
        f = cut(f, rbox(x, y, z, (0, 0.245, -1.12), (0.16, 0.045, 0.12), 0.03), 0.015)
        f = cut(f, rbox(*turn(ax, y, z, (0.50, 0.36, 0.20), -10), (0.50, 0.36, 0.20), (0.09, 0.055, 0.095), 0.025), 0.02)
        return cut(f, disc(x, y, z, (0, 0.375, 1.14), 0.125, 0.12, "z", 0.01), 0.01)

    def art(x, y, z, view, u, v):
        ax, p = np.abs(x), Paint(len(x), "#2a0f5e", 0.33, 0.72)
        sides, b = (view == 1) | (view == 2), bubble(x, y, z)
        pink = "#ff3f86"
        stripe = np.where(view == 0, line(ax, z, [(0.06, -1.12), (0.16, -0.95), (0.21, -0.55), (0.30, -0.20), (0.335, 0.20), (0.30, 0.62), (0.16, 1.02)]), 9)
        p.put(stripe - 0.009, pink, 0.28).put(np.abs(stripe - 0.022) - 0.003, pink, 0.28)
        p.put(np.where(sides & (y < 0.5), line(z, y, [(-0.44, 0.235), (0.05, 0.215), (0.40, 0.235)]) - 0.010, 9), pink, 0.28)
        p.gap(np.where(sides, line(z, y, [(-0.30, 0.46), (-0.34, 0.20), (0.10, 0.17), (0.13, 0.46)]), 9)).gap(np.where(view == 0, line(ax, z, [(0.0, -0.99), (0.20, -0.96), (0.29, -0.40), (0.0, -0.34)]), 9))
        at = np.where(view == 2, 0.11, -0.11)
        moon = np.maximum(np.hypot(u - at, v - 0.35) - 0.088, 0.078 - np.hypot(u - at - 0.042, v - 0.375))
        p.put(np.where(sides, moon, 9), "#ffe9a8", 0.3)
        for q, w, s in ((0.045, 0.385, 0.018), (0.075, 0.33, 0.012)):
            p.put(np.where(sides, np.abs(u - at - q) ** 0.6 + np.abs(v - w) ** 0.6 - s ** 0.6, 9), "#ffe9a8", 0.3, soft=0.01)
        over = y - deck(ax, z)
        near = np.where(b < np.maximum(over, 0) + 0.006, np.minimum(over - 0.030, 0.62 - z), -9)
        near = np.minimum(near, np.abs(x) - 0.018)
        near = np.where((z > 0.12) & (z < 0.19), np.minimum(near, np.abs(z - 0.155) - 0.016), near)
        p.glass(near, "#0b0712", 0.010)
        lamp = np.where((view == 0) | (view == 3), poly(ax, z, [(0.25, -1.06), (0.46, -0.97), (0.52, -0.84), (0.43, -0.91), (0.27, -1.01)]), 9)
        p.put(lamp - 0.010, "#09090c", 0.4, 0, 0.2).put(lamp, "#f4f0ff", 0.05, 0.2, 1, h=0.002)
        p.put(np.where(view == 3, np.maximum(ax - 0.162, np.abs(y - 0.245) - 0.047), 9), "#08080a", 0.6, 0, 0)
        p.put(np.where(sides, poly(z, y, [(0.11, 0.295), (0.10, 0.40), (0.295, 0.43), (0.30, 0.32)]), 9) + np.where(ax < plan(z) - 0.035, 0, 9), "#08080a", 0.7, 0, 0)
        tail = np.where(view == 4, np.maximum(np.abs(y - 0.46) - 0.016, np.abs(ax - 0.31) - 0.12), 9)
        p.put(tail - 0.008, "#09090c", 0.4, 0, 0.2).put(tail, "#d0183a", 0.08, 0, 1, h=0.004)
        p.put(np.where((view == 4) & (np.hypot(x, y - 0.375) < 0.127), -1.0, 9), "#0a0a0c", 0.6, 0.3, 0)
        return p

    def jet(x, y, z):
        f = tube(x, y, z, (0, 0.375, 1.13), 0.122, 0.085, 0.098)
        f = np.minimum(f, tube(x, y, z, (0, 0.375, 1.10), 0.068, 0.07, 0.052))
        for k in range(4):
            f = np.minimum(f, rbox(*turn(x, y, z, (0, 0.375, 1.10), 45 * k, "z"), (0, 0.375, 1.08), (0.105, 0.008, 0.03), 0.004))
        return f

    parts = [
        (jet, (-0.14, 0.23, 1.0), (0.14, 0.52, 1.24), 0.007, 2200, STEEL),
        (lambda x, y, z: many(0.02, rbox(x, y, z, (0, 0.118, -0.98), (0.45, 0.013, 0.20), 0.01), rbox(np.abs(x), y, z, (0.43, 0.125, 0.0), (0.04, 0.018, 0.38), 0.012), rbox(x, y, z, (0, 0.125, 0.05), (0.38, 0.04, 1.0), 0.02)), (-0.56, 0.05, -1.24), (0.56, 0.2, 1.1), 0.014, 800, BLACK),
        (lambda x, y, z: path(np.abs(x), y, z, [(0.37, 0.22, -0.40), (0.475, 0.175, -0.30), (0.485, 0.165, 0.30)], [0.022, 0.028, 0.032], 0.02), (-0.54, 0.11, -0.46), (0.54, 0.27, 0.36), 0.011, 900, STEEL),
        (lambda x, y, z: rbox(np.abs(x) - 0.05 * np.round(np.clip(np.abs(x) / 0.05, 0, 2)), y, z, (0, 0.245, -1.09), (0.006, 0.05, 0.03), 0.004), (-0.14, 0.18, -1.14), (0.14, 0.31, -1.04), 0.007, 500, STEEL),
    ]
    return body, (-0.66, 0.04, -1.28), (0.66, 1.06, 1.34), art, parts, None


# ------------------------------------------------------------ the wheel, radius 1, its axle along x
def wheel():
    H = 0.44

    def tyre(x, y, z):
        r, ax, a = np.hypot(y, z), np.abs(x), np.arctan2(z, y)
        f = disc(x, y, z, (0, 0, 0), 1.0, H, "x", 0.15)
        f = cut(f, np.abs(ax - 0.12) + np.where(r > 0.8, 0, 9) - 0.020 + 2.2 * np.clip(0.955 - r, 0, 1), 0.012)
        bar = np.abs((a / (2 * np.pi) * 34 + 0.35 * np.sign(x)) % 1 - 0.5) / 34 * 2 * np.pi - 0.022
        f = cut(f, np.maximum(np.maximum(bar, 0.17 - ax), 0.955 - r), 0.012)
        f = smin(f, np.maximum(np.hypot((r - 0.86), (ax - H + 0.005) * 1.3) - 0.018, -1), 0.02)  # a raised ring on the sidewall
        return cut(f, disc(x, y, z, (0, 0, 0), 0.70, H + 1, "x", 0.01), 0.02)

    def rim(x, y, z):
        r, ax, a = np.hypot(y, z), np.abs(x), np.arctan2(z, y)
        f = cut(disc(x, y, z, (0, 0, 0), 0.715, H + 0.015, "x", 0.03), disc(x, y, z, (0, 0, 0), 0.625, H + 1, "x", 0.01), 0.02)
        f = smin(f, np.maximum(r - 0.66, ax - 0.16), 0.03)  # the plate behind the spokes
        k = 2 * np.pi / 5
        b = (a + k / 2) % k - k / 2
        u, w = r * np.cos(b), np.abs(r * np.sin(b))
        sp = every(0.03, w - (0.125 - 0.055 * np.clip(u, 0, 1) / 0.66), ax - (0.40 - 0.13 * np.clip(r / 0.66, 0, 1) ** 2), r - 0.655)
        f = smin(f, sp, 0.03)
        f = smin(f, disc(x, y, z, (0, 0, 0), 0.17, 0.43, "x", 0.05), 0.03)
        return f

    def wash(p, n):  # the dark paint wiped into the plate between the spokes
        r, ax = np.hypot(p[:, 1], p[:, 2]), np.abs(p[:, 0])
        t = (ramp(ax, 0.245, 0.18) * ramp(r, 0.66, 0.62))[:, None]
        return lin("#e6e9ed") * (1 - t) + lin("#24262a") * t

    return [(tyre, (-0.6, -1.1, -1.1), (0.6, 1.1, 1.1), 0.030, 2600, RUBBER), (rim, (-0.6, -0.8, -0.8), (0.6, 0.8, 0.8), 0.022, 2200, CHROME, wash)]


CARS = {"you": you, "muscle": muscle, "bug": bug, "toast": toast, "van": van, "night": night}


def build(parts, rest=None, ground=True, reach=0.22):
    """Meshes every part, shades them against each other, and stacks them."""
    fs = [p[0] for p in parts] + (rest or [])
    if ground:
        fs = fs + [lambda x, y, z: y + 0.0]
    whole = lambda x, y, z: np.minimum.reduce([np.broadcast_to(f(x, y, z), np.shape(x)) for f in fs])  # noqa: E731
    out = []
    for p in parts:
        f, lo, hi, step, tris, (colour, rough, metal, coat, flake) = p[:6]
        v, n, t = mesh(f, lo, hi, step, tris)
        c = p[6](v, n) if len(p) > 6 and callable(p[6]) else np.tile(lin(colour), (len(v), 1))
        out.append(dict(v=v, n=n, t=t, c=c, a=shade(whole, v, n, reach), x=np.tile([rough, metal, coat, flake], (len(v), 1)).astype(float)))
    return out


def stack(ms):
    off, t = 0, []
    for m in ms:
        t.append(m["t"] + off)
        off += len(m["v"])
    return {**{k: np.concatenate([m[k] for m in ms]) for k in ("v", "n", "c", "a", "x", "uv")}, "t": np.concatenate(t)}


def make(name):
    os.makedirs(OUT, exist_ok=True)
    if name == "wheel":
        ms = build(wheel(), ground=False, reach=0.5)
        for m in ms:
            m["uv"] = np.tile(np.array(PATCH, float), (len(m["v"]), 1))
        m = stack(ms)
        np.savez_compressed(os.path.join(OUT, "wheel.npz"), **m)
        return f"wheel: {len(m['v'])} points, {len(m['t'])} triangles"
    body, lo, hi, art, parts, _ = CARS[name]()
    parts = parts + [(axle_bars(name), (-0.5, 0.15, -0.85), (0.5, 0.5, 0.80), 0.016, 300, STEEL)]
    wheels = [lambda x, y, z, zw=zw, r=r: disc(np.abs(x), y, z, (0.47, r, zw), r, 0.11, "x", 0.02) for zw, r in AXLES[name]]
    first = (body, lo, hi, 0.0125, 8500, ("#ffffff", 1.0, 1.0, 1.0, 1))
    ms = build([first] + parts, wheels)
    b = ms[0]
    mid = b["v"][b["t"]].mean(1)
    src, view, t = charts(b["v"], b["n"], b["t"], well(AXLES[name])(mid) if name not in ("bug", "toast") else None)
    p = b["v"][src]
    along, up = flatten(view, p)
    uv = np.tile(np.array(PATCH, float), (len(p), 1))
    for k, ((cx, cy), (a0, u0)) in SHEET.items():
        s = view == k
        uv[s] = np.stack([cx + (along[s] - a0) * PX, cy - (up[s] - u0) * PX], 1)
    b = {"v": p, "n": b["n"][src], "c": b["c"][src].copy(), "a": b["a"][src], "x": b["x"][src].copy(), "uv": uv, "t": t}
    under = view == 5  # below and inside the wheel wells: bare dark casting
    b["c"][under], b["x"][under] = lin("#1a1b1f"), (0.55, 0.2, 0.0, 0)
    pos, hit, which = np.zeros((CELL[1], CELL[0], 3), np.float32), np.zeros((CELL[1], CELL[0]), bool), np.zeros((CELL[1], CELL[0]), int)
    for k in SHEET:
        mine = t[view[t[:, 0]] == k]
        near = {0: p[:, 1], 1: -p[:, 0], 2: p[:, 0], 3: -p[:, 2], 4: p[:, 2]}[k]
        q, h = fills(uv, mine[near[mine].mean(1).argsort(kind="stable")], p, *CELL)
        new = h & ~hit
        pos[new], which[new] = q[new], k
        hit |= h
    P, W = pos[hit].astype(float), which[hit]
    along, up = flatten(W, P)
    job = art(*P.T, W, along, up)
    H = np.zeros(hit.shape, np.float32)
    H[hit] = job.h
    H = spread(H[..., None], hit, 3)[..., 0]
    gy, gx = np.gradient(H * PX)
    nrm = np.dstack([-gx, gy, np.ones_like(gx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    img = np.zeros((*hit.shape, 8), np.float32)
    img[..., 3:5] = 0
    img[hit, 0:3], img[hit, 5], img[hit, 6], img[hit, 7] = job.c, job.r, job.m, job.k
    img[..., 3:5] = nrm[..., :2]
    img[~hit, 3:5] = 0
    img = spread(img, hit, 8)
    img[PATCH[1] - 8:PATCH[1] + 8, :16] = [1, 1, 1, 0, 0, 1, 1, 1]
    ms[0] = b
    for m in ms[1:]:
        m["uv"] = np.tile(np.array(PATCH, float), (len(m["v"]), 1))
    m = stack(ms)
    np.savez_compressed(os.path.join(OUT, f"{name}.npz"), **m)
    np.save(os.path.join(OUT, f"{name}_art.npy"), img.astype(np.float16))
    lo2, hi2 = m["v"].min(0), m["v"].max(0)
    return f"{name}: {len(m['v'])} points, {len(m['t'])} triangles, from {np.round(lo2, 2)} to {np.round(hi2, 2)}, {hit.mean():.0%} of its sheet painted"


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else [*CARS, "wheel"]
    with ProcessPoolExecutor(min(4, len(only))) as ex:
        for line_ in ex.map(make, only):
            print(line_, flush=True)
