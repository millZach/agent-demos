"""The shark gate (moulded plastic), the cat (skin that the game grows fur on), and the track set's smaller pieces.

run: uv run --no-project --with numpy --with scipy --with scikit-image --with fast-simplification --with pillow python tools/props.py [--only cat,shark]
Writes work/toys/<name>.npz. Plastic models carry colour, shading, roughness, metal and lacquer. Cat models carry fur length and the way the hair lies instead.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cars import BLACK, OUT, RUBBER, STEEL, build, stack  # noqa: E402
from sculpt import bump, charts, crisp, curve, cut, disc, ell, every, lin, line, many, mesh, noise3, path, poly, ramp, rbox, rod, shade, smax, smin, turn  # noqa: E402

shiny = lambda c, r=0.30: (c, r, 0.0, 0.35, 0)  # moulded plastic  # noqa: E731
BLUE, YELLOW, REDP, WHITE = "#1c4fb0", "#e8ab12", "#c2281c", "#f1efe8"


# ------------------------------------------------------------ the shark: you drive in at the mouth (+z) and out at the neck
def hull(x, y, z):
    """The whole outside of the head and neck."""
    w = curve([(-8.4, 5.95), (-4, 6.35), (0, 6.5), (3, 6.05), (5.6, 4.7), (7.6, 2.9), (8.8, 1.2), (9.6, 0.6)])(z)
    h = curve([(-8.4, 6.5), (-4, 7.3), (0, 7.5), (3, 6.9), (5.6, 5.5), (7.6, 4.2), (8.8, 3.3), (9.6, 2.8)])(z)
    r = np.sqrt((x / w) ** 2 + (np.maximum(y, -1) / h) ** 2)
    f = (r - 1) * np.minimum(w, h) * 0.92
    f = smin(f, ell(np.abs(x), y, z, (3.55, 4.75, 2.7), (1.75, 1.45, 2.0)), 0.9)  # eye mounds
    f = smin(f, rod(np.abs(x), y, z, (2.3, 6.15, 4.3), (4.75, 5.95, 1.1), 0.46, 0.60), 0.45)  # frown
    return smax(f, z - 9.0 + 0.16 * (y - 2.6) ** 2, 0.8)


def shark_jaw():
    lip = lambda x, z: 0.10 + 0.55 * ramp(z, 3.5, 0.2) + 0.10 * np.clip(z - 6, 0, 3)  # noqa: E731
    two = lambda x, y, z: y - (2.15 + 0.75 * np.sin(z * 0.42 + 0.4) * ramp(np.abs(x), 1.0, 4.5) - 0.06 * z)  # where blue meets white  # noqa: E731

    def shell(x, y, z):
        f = hull(x, y, z)
        return every(0.12, f, -(f + 0.52), lip(x, z) - y, 0.15 - z)

    def blue(x, y, z):
        f = smax(shell(x, y, z), -two(x, y, z) + 0.03, 0.06)
        f = cut(f, ell(np.abs(x), y, z, (3.75, 4.85, 3.75), (1.18, 1.14, 1.10)), 0.10)
        f = cut(f, ell(*turn(np.abs(x), y, z, (1.05, 3.9, 8.1), 25, "y"), (1.05, 3.9, 8.1), (0.36, 0.22, 0.5)), 0.12)
        return f

    def gum(x, y, z):
        f = hull(x, y, z)
        return every(0.06, f + 0.50, -(f + 0.78), lip(x, z) - 0.05 - y, 0.2 - z)

    def ridge(x, y, z):
        f = hull(x, y, z)
        return np.maximum(np.hypot(f + 0.62, y - lip(x, z) - 0.14) - 0.40, 0.3 - z)

    n = 23
    a = np.linspace(0.03, np.pi - 0.03, n)
    wz = np.linspace(0.4, 8.7, 400)

    def teeth(x, y, z):
        """One row of flat, hooked teeth set along the lip."""
        out = np.full(np.broadcast(x, y, z).shape, 9.0)
        w = curve([(-8.4, 5.95), (-4, 6.35), (0, 6.5), (3, 6.05), (5.6, 4.7), (7.6, 2.9), (8.8, 1.2), (9.6, 0.6)])(wz) - 0.62
        run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(w), np.diff(wz)))])
        for s in (-1, 1):
            for k in range(10):
                at = run[-1] * (k + 0.55) / 10.3
                cz, cx = np.interp(at, run, wz), s * np.interp(at, run, w)
                tx, tz = s * (np.interp(at + 0.1, run, w) - np.interp(at - 0.1, run, w)), np.interp(at + 0.1, run, wz) - np.interp(at - 0.1, run, wz)
                m = np.hypot(tx, tz)
                tx, tz = tx / m, tz / m
                u, o = (x - cx) * tx + (z - cz) * tz, (x - cx) * -tz + (z - cz) * tx
                big = 0.72 + 0.34 * np.sin(np.pi * (0.25 + 0.6 * k / 10))
                h = (lip(cx, cz) + 0.25 - y) / (1.75 * big)
                wide = 0.44 * big * np.clip(1 - h, 0, 1) ** 0.85
                out = np.minimum(out, every(0.05, (np.hypot(np.maximum(np.abs(u - 0.10 * h * h) - wide * 0.5, 0), o * 1.25) - wide * 0.55) * 0.75, (h - 1) * big, (-h - 0.1) * big))
        return out

    del a, n
    eye = lambda x, y, z: ell(np.abs(x), y, z, (3.70, 4.80, 3.35), (1.12, 1.10, 1.12))  # noqa: E731
    return [
        (blue, (-7.2, 0, 0), (7.2, 8.4, 9.8), 0.11, 12500, shiny("#33699a", 0.33)),
        (lambda x, y, z: smax(shell(x, y, z) + 0.07, two(x, y, z) - 0.35, 0.06), (-7.2, -0.1, 0), (7.2, 4.9, 9.8), 0.15, 4600, shiny("#eceae2", 0.33)),
        (gum, (-6.6, -0.2, 0), (6.6, 7.6, 9.4), 0.13, 3600, shiny("#a81f2b", 0.36)),
        (ridge, (-6.8, -0.6, 0.1), (6.8, 1.6, 9.4), 0.14, 2600, shiny("#d9505a", 0.30)),
        (teeth, (-6.6, -2.2, 0.1), (6.6, 1.2, 9.4), 0.085, 5200, shiny("#f4efdd", 0.28)),
        (eye, (-5.2, 3.4, 2.0), (5.2, 6.2, 4.8), 0.13, 1300, shiny("#f7f5ee", 0.12)),
        (lambda x, y, z: smax(eye(x, y, z) - 0.05, np.hypot(np.abs(x) - 3.95, y - 4.78) - 0.52, 0.03) + np.where(z > 3.6, 0, 9), (-4.8, 4.0, 3.5), (4.8, 5.6, 4.8), 0.07, 700, ("#0a0b0e", 0.08, 0.0, 1.0, 0)),
        (lambda x, y, z: ell(np.abs(x), y, z, (3.78, 5.02, 4.44), (0.13, 0.13, 0.06)), (-4.1, 4.8, 4.3), (4.1, 5.25, 4.6), 0.035, 160, shiny("#ffffff", 0.2)),
    ]


def shark_neck():
    def tube(x, y, z):
        f = hull(x, y, z)
        f = every(0.14, f, -(f + 0.55), -0.9 - y, z + 0.12, -8.3 - z)
        for k in range(3):
            zz = -2.7 - k * 1.15
            f = cut(f, rbox(*turn(np.abs(x), y, z, (6.3, 3.1, zz), -14, "x"), (6.3, 3.1, zz), (1.2, 1.55 - 0.18 * k, 0.17), 0.15), 0.12)
        return f

    fin = [(-1.0, 6.6), (-2.4, 8.6), (-4.2, 10.6), (-6.9, 12.1), (-6.5, 10.6), (-6.2, 8.8), (-6.6, 6.2)]

    def top(x, y, z):
        f = smax(tube(x, y, z), 2.45 - 0.35 * np.sin(z * 0.8) - y, 0.06)
        back = smax(poly(z, y, fin) - 0.10, np.abs(x) - (0.52 - 0.055 * np.clip(y - 7, 0, 6)), 0.22)
        return smin(f, smax(back, 6.9 - y, 0.05), 0.55)

    side = lambda x, y, z: every(0.2, poly(np.abs(x), z, [(5.8, -3.6), (8.2, -4.6), (11.2, -8.3), (8.6, -7.8), (5.8, -7.2)]) - 0.15, np.abs(y - 0.9 + 0.11 * (np.abs(x) - 6)) - 0.30)  # noqa: E731

    def jaw(x, y, z):  # what the track lies in: two rails joined under it
        ax = np.abs(x)
        w = curve([(-1, 6.45), (3, 6.05), (5.6, 5.5), (8, 4.9)])(z)
        f = every(0.16, ax - w, 4.75 - ax, y - 0.10 - 0.5 * ramp(z, 2.5, -0.5), -1.5 - y, -1.2 - z, z - 8.2 + 0.2 * (ax - 5.3) ** 2)
        return smin(f, rbox(x, y, z, (0, -1.22, 3.0), (5.6, 0.26, 3.2), 0.1), 0.15)

    def low(x, y, z):
        out = np.full(np.broadcast(x, y, z).shape, 9.0)
        for k in range(6):
            zz = 1.6 + k * 1.14
            cx = curve([(-1, 6.45), (3, 6.05), (5.6, 5.5), (8, 4.9)])(zz) - 0.42
            h = (y - 0.02) / (1.15 + 0.12 * (k % 2))
            wide = 0.38 * np.clip(1 - h, 0, 1) ** 0.85
            out = np.minimum(out, every(0.05, (np.hypot(np.maximum(np.abs(z - zz) - wide * 0.5, 0), (np.abs(x) - cx) * 1.2) - wide * 0.55) * 0.75, h - 1, -h - 0.2))
        return out

    def hub(x, y, z):
        f = disc(np.abs(x), y, z, (6.55, 0.75, 0.1), 1.25, 0.42, "x", 0.18)
        return cut(f, np.minimum(rbox(np.abs(x), y, z, (6.98, 0.75, 0.1), (0.16, 0.62, 0.11), 0.03), rbox(np.abs(x), y, z, (6.98, 0.75, 0.1), (0.16, 0.11, 0.62), 0.03)), 0.04)

    return [
        (top, (-7.4, 1.6, -8.8), (7.4, 12.8, 0.2), 0.12, 10000, shiny("#33699a", 0.33)),
        (lambda x, y, z: smax(tube(x, y, z) + 0.07, y - 2.80 + 0.35 * np.sin(z * 0.8), 0.06), (-7.4, -1.2, -8.8), (7.4, 3.4, 0.2), 0.15, 3600, shiny("#eceae2", 0.33)),
        (side, (-12, 0.0, -9), (12, 1.8, -3), 0.16, 1500, shiny("#33699a", 0.33)),
        (jaw, (-6.9, -1.8, -1.6), (6.9, 1.0, 8.7), 0.17, 3400, shiny("#a81f2b", 0.36)),
        (low, (-6.6, -0.4, 1.0), (6.6, 1.5, 8.0), 0.085, 2400, shiny("#f4efdd", 0.28)),
        (hub, (-7.2, -0.8, -1.4), (7.2, 2.2, 1.6), 0.09, 1500, shiny(YELLOW, 0.3)),
        (lambda x, y, z: (lambda f: every(0.05, f + 0.53, -(f + 0.70), 0.0 - y, z + 0.2, -8.2 - z))(hull(x, y, z)), (-6.4, -0.2, -8.4), (6.4, 7.2, 0), 0.14, 1800, shiny("#5d1620", 0.6)),
    ]


# ------------------------------------------------------------ pieces of the set
def booster(half=4.0):
    """Spins two foam wheels either side of the track; an arch across the top carries the name."""
    def base(x, y, z):
        ax = np.abs(x)
        f = rbox(ax, y, z, (half + 2.5, 0.05, 0), (1.95, 0.85, 3.0), 0.32)
        f = smin(f, rbox(ax, y, z, (half + 3.65, 1.0, 0), (0.75, 0.7, 2.3), 0.3), 0.35)  # the motor's cover
        for k in range(4):
            f = cut(f, rbox(ax, y, z, (half + 3.9, 1.72, -1.2 + k * 0.8), (0.42, 0.14, 0.15), 0.06), 0.04)
        f = cut(f, disc(ax, y, z, (half + 1.75, 0.95, 0), 1.98, 0.28, "y", 0.05), 0.08)
        return f

    def arch(x, y, z):
        ax = np.abs(x)
        t = np.clip((y - 0.6) / 6, 0, 1)
        leg = every(0.14, np.abs(ax - (half + 3.72 - 0.35 * t)) - (0.50 - 0.12 * t), np.abs(z) - (0.95 - 0.35 * t), y - 7.0, 0.4 - y)
        leg = cut(leg, every(0.08, np.abs(z) - 0.28 + 0.12 * t, 2.0 - y, y - 5.4, (half + 3.85 - 0.35 * t) - ax), 0.08)
        bar = every(0.22, np.abs(y - (7.05 + 0.55 * (1 - (ax / (half + 4.0)) ** 2))) - 1.12, ax - (half + 4.05), np.abs(z) - 0.62)
        return smin(leg, bar, 0.3)

    trim = lambda x, y, z: every(0.06, np.abs(np.abs(y - (7.05 + 0.55 * (1 - (x / (half + 4.0)) ** 2))) - 1.02) - 0.13, np.abs(x) - (half + 4.14), np.abs(z) - 0.74)  # noqa: E731
    screws = lambda x, y, z: np.minimum.reduce([cut(disc(np.abs(x), y, z, (half + a, 0.90, b), 0.24, 0.06, "y", 0.04), rbox(np.abs(x), y, z, (half + a, 0.98, b), (0.17, 0.05, 0.035), 0.01), 0.02) for a, b in ((0.95, 2.6), (0.95, -2.6), (4.05, 2.7), (4.05, -2.7))])  # noqa: E731
    return [
        (base, (-half - 4.8, -1.0, -3.3), (half + 4.8, 2.0, 3.3), 0.11, 5200, shiny(BLUE, 0.34)),
        (arch, (-half - 4.4, 0.2, -1.2), (half + 4.4, 9.1, 1.2), 0.12, 3600, shiny(BLUE, 0.34)),
        (trim, (-half - 4.4, 5.5, -0.9), (half + 4.4, 9.2, 0.9), 0.08, 2600, shiny(YELLOW, 0.32)),
        (screws, (-half - 4.5, 0.75, -3.1), (half + 4.5, 1.05, 3.1), 0.035, 1800, STEEL),
    ]


def spinner():
    """The foam wheel of a booster, standing on its axle."""
    foam = lambda x, y, z: cut(disc(x, y, z, (0, 0, 0), 1.75, 0.66, "y", 0.16), disc(x, y, z, (0, 0, 0), 0.74, 2, "y", 0.02), 0.03) + 0.020 * noise3(x * 9, y * 9, z * 9, 4)  # noqa: E731

    def hub(x, y, z):
        r, a = np.hypot(x, z), np.arctan2(z, x)
        f = disc(x, y, z, (0, 0, 0), 0.76, 0.70, "y", 0.06)
        k = np.pi / 3
        b = (a + k / 2) % k - k / 2
        f = cut(f, np.maximum(np.hypot(r * np.cos(b) - 0.46, r * np.sin(b)) - 0.14, 0.5 - np.abs(y)), 0.03)
        return smin(f, disc(x, y, z, (0, 0, 0), 0.20, 0.82, "y", 0.05), 0.04)

    mark = lambda x, y, z: every(0.02, disc(x, y, z, (0, 0, 0), 1.5, 0.675, "y", 0.02), 1.0 - np.hypot(x, z), np.abs(x) - 0.12)  # noqa: E731
    return [(foam, (-1.9, -0.8, -1.9), (1.9, 0.8, 1.9), 0.06, 3200, ("#25272c", 0.95, 0.0, 0.0, 0)), (hub, (-0.9, -0.95, -0.9), (0.9, 0.95, 0.9), 0.045, 2200, shiny(YELLOW, 0.32)), (mark, (-0.3, -0.75, -1.6), (0.3, 0.75, 1.6), 0.05, 200, ("#e9e6dc", 0.8, 0, 0, 0))]


def gate(half=4.0):
    """The start: two posts, a chequered board with a plate for the word, and a row of lamps."""
    def posts(x, y, z):
        ax = np.abs(x)
        f = every(0.12, np.abs(ax - (half + 1.05)) - (0.52 - 0.02 * y), np.abs(z) - (0.62 - 0.03 * y), y - 9.2, -0.9 - y)
        f = smin(f, rbox(ax, y, z, (half + 1.25, -0.45, 0), (0.95, 0.42, 1.5), 0.16), 0.25)
        for k in range(4):
            f = cut(f, rbox(ax, y, z, (half + 1.6, 1.3 + k * 1.15, 0), (0.22, 0.40, 0.24), 0.08), 0.05)
        return f

    W = half + 1.7
    board = lambda x, y, z: rbox(x, y, z, (0, 7.6, 0), (W, 1.30, 0.30), 0.14)  # noqa: E731
    tiles = lambda x, y, z: np.where((np.floor(x / 0.62) + np.floor((y - 7.6) / 0.62)) % 2 == 0, -0.02, 0.02)  # noqa: E731

    def black(x, y, z):  # the dark squares stand a hair proud, like a printed panel
        cx, cy = (x / 0.62) % 2, ((y - 7.6) / 0.62) % 2
        sq = np.maximum(np.abs((cx % 1) - 0.5), np.abs((cy % 1) - 0.5)) - 0.485
        on = (np.floor(x / 0.62) + np.floor((y - 7.6) / 0.62)) % 2 == 0
        return every(0.004, np.where(on, sq * 0.62, 0.3), np.abs(np.abs(z) - 0.30) - 0.022, np.abs(y - 7.6) - 1.24, np.abs(x) - W + 0.1, 2.62 - np.abs(x))

    plate = lambda x, y, z: rbox(x, y, z, (0, 7.6, 0), (2.6, 0.98, 0.36), 0.10)  # noqa: E731
    lamp = lambda x, y, z: ell(np.abs(np.abs(x) - 0.9) - 0.45, y, z, (0, 9.12, 0), (0.27, 0.27, 0.27))  # noqa: E731
    del tiles
    return [
        (posts, (-half - 2.5, -1.1, -1.8), (half + 2.5, 9.5, 1.8), 0.11, 4200, shiny(BLUE, 0.34)),
        (board, (-W - 0.3, 6.1, -0.5), (W + 0.3, 9.1, 0.5), 0.10, 900, shiny("#f3f1ea", 0.34)),
        (black, (-W, 6.2, -0.36), (W, 9.0, 0.36), 0.035, 4200, shiny("#131417", 0.34), "crisp"),
        (plate, (-2.9, 6.4, -0.6), (2.9, 8.8, 0.6), 0.08, 700, shiny(REDP, 0.32)),
        (lambda x, y, z: rbox(x, y, z, (0, 8.95, 0), (1.85, 0.16, 0.34), 0.08), (-2.1, 8.6, -0.5), (2.1, 9.3, 0.5), 0.07, 400, shiny("#1b1c20", 0.4)),
        (lamp, (-1.8, 8.7, -0.4), (1.8, 9.5, 0.4), 0.05, 1400, ("#b4140e", 0.08, 0.0, 1.0, 0)),
    ]


def pickup():
    """A chunky plastic block with a raised rim. The question marks are stickers, put on by the game."""
    h = 0.56

    frame = lambda x, y, z: cut(rbox(x, y, z, (0, 0, 0), (h, h, h), 0.15), np.minimum.reduce([rbox(x, y, z, (0, 0, 0), s, 0.08) for s in ((0.42, 0.42, 2), (0.42, 2, 0.42), (2, 0.42, 0.42))]), 0.02)  # noqa: E731
    return [(lambda x, y, z: rbox(x, y, z, (0, 0, 0), (h - 0.035,) * 3, 0.03), (-0.7,) * 3, (0.7,) * 3, 0.05, 260, shiny("#5a22b4", 0.25), "crisp"), (frame, (-0.7,) * 3, (0.7,) * 3, 0.032, 1500, shiny("#f2b313", 0.28))]


def rocket():
    prof = curve([(-1.25, 0.0), (-1.2, 0.07), (-1.0, 0.17), (-0.7, 0.235), (-0.3, 0.25), (0.3, 0.235), (0.6, 0.185), (0.66, 0.17)])
    r = lambda x, y: np.hypot(x, y)  # noqa: E731

    def fins(x, y, z):
        a = np.arctan2(y, x)
        k = 2 * np.pi / 3
        b = (a - np.pi / 2 + k / 2) % k - k / 2
        u, w = r(x, y) * np.cos(b), np.abs(r(x, y) * np.sin(b))
        return every(0.015, w - 0.032, poly(z, u, [(0.12, 0.15), (0.50, 0.52), (0.82, 0.55), (0.66, 0.12)]))

    return [(lambda x, y, z: every(0.01, (r(x, y) - prof(z)) * 0.9, -0.62 - z, z - 0.62), (-0.35, -0.35, -0.75), (0.35, 0.35, 0.75), 0.03, 700, shiny(WHITE, 0.28)), (lambda x, y, z: every(0.01, (r(x, y) - prof(z) - 0.006) * 0.9, z + 0.60), (-0.35, -0.35, -1.3), (0.35, 0.35, -0.5), 0.03, 500, shiny(REDP, 0.28)),
            (fins, (-0.65, -0.65, 0.0), (0.65, 0.65, 0.9), 0.026, 900, shiny(REDP, 0.28)), (lambda x, y, z: cut(disc(x, y, z, (0, 0, 0.66), 0.15, 0.09, "z", 0.02), disc(x, y, z, (0, 0, 0.75), 0.11, 0.09, "z", 0.01), 0.01), (-0.2, -0.2, 0.5), (0.2, 0.2, 0.8), 0.022, 500, STEEL),
            (lambda x, y, z: every(0.005, np.abs(r(x, y) - prof(z)) - 0.012, np.abs(z - 0.15) - 0.05), (-0.35, -0.35, 0.05), (0.35, 0.35, 0.25), 0.02, 600, shiny(BLUE, 0.28))]


# ------------------------------------------------------------ the cat
K = 1.18  # head size


def head_skin(x, y, z):
    x, y, z = x / K, y / K, z / K
    ax = np.abs(x)
    f = ell(ax, y, z, (0, 0.75, 0.45), (4.50, 4.35, 4.45))
    f = smin(f, ell(ax, y, z, (2.65, -0.95, -1.0), (2.05, 1.95, 2.3)), 1.1)  # cheeks
    f = smin(f, rod(ax, y, z, (0, 2.1, -3.1), (0, -0.10, -4.75), 1.15, 0.62), 0.9)  # bridge of the nose
    f = smin(f, ell(ax, y, z, (0.92, -1.28, -4.15), (1.22, 1.00, 1.22)), 0.45)  # whisker pads
    f = smin(f, ell(ax, y, z, (0, -2.25, -3.55), (0.95, 0.72, 1.0)), 0.5)  # chin
    f = smin(f, ell(ax, y, z, (1.95, 1.72, -3.20), (1.45, 0.62, 0.95)), 0.6)  # brow
    f = cut(f, ell(*turn(ax, y, z, (1.95, 0.72, -3.95), 14, "z"), (1.95, 0.72, -3.95), (1.16, 0.63, 1.0)), 0.22)  # eye opening
    f = cut(f, np.maximum(np.hypot(ax, (z + 4.9) * 0.4) - 0.045, np.abs(y + 1.25) - 0.75), 0.10)  # lip line
    # ears: a cone with its front scooped out
    ex, ey, ez = turn(ax, y, z, (2.75, 3.2, 0.2), -17, "z")
    ex, ey, ez = turn(ex, ey, ez, (2.75, 3.2, 0.2), 24, "y")
    h = np.clip((ey - 2.2) / 5.6, 0, 1.0)
    w = 2.25 * (1 - h) ** 0.72 + 0.04
    ear = every(0.12, (np.hypot((ex - 2.75) / 1.0, (ez - 0.35) * 1.75) - w) * 0.62, 1.8 - ey)
    ear = cut(ear, (np.hypot((ex - 2.75) / 1.0, (ez + 0.62) * 1.25) - w * 0.94) * 0.7 + np.where(ey < 3.0, (3.0 - ey) * 0.8, 0), 0.10)
    return smin(f, ear, 0.40) * K


def head_look(p, n):
    x, y, z = (p / K).T
    ax = np.abs(x)
    q = noise3(x * 0.9, y * 0.9, z * 0.9, 2)
    base, dark, pale, white = lin("#86735b"), lin("#2a221b"), lin("#cdbca2"), lin("#efeae1")
    c = np.tile(base, (len(p), 1))

    def mix(col, a):
        nonlocal c
        a = np.clip(a, 0, 1)[:, None]
        c = c * (1 - a) + col * a

    crown = ramp(y, 1.5, 2.1) * ramp(z, 4.2, 2.2) * ramp(ax, 3.3, 2.5)
    mix(dark, 0.92 * crown * ramp(np.cos(ax * (4.6 - 0.16 * np.clip(y - 1.5, 0, 4)) + 0.35 * q), -0.25, 0.30))  # the M on the forehead
    mix(dark, ramp(z, 1.4, 2.6) * ramp(np.sin(z * 2.1 + 0.6 * np.abs(y) + 0.8 * q), 0.2, 0.65) * 0.9)  # bands over the back of the head
    for a, b in (((2.9, 0.55, -3.3), (4.7, -0.35, 0.2)), ((2.6, -0.35, -3.5), (4.3, -1.9, -0.2))):
        mix(dark, ramp(rod(ax, y, z, a, b, 0.22, 0.34) + 0.10 * q, 0.18, -0.08))  # cheek stripes
    ring = ell(*turn(ax, y, z, (1.95, 0.72, -3.95), 14, "z"), (1.95, 0.72, -3.95), (1.16, 0.63, 1.0))
    mix(pale, ramp(ring, 0.75, 0.30) * ramp(z, -1.8, -2.6))
    mix(dark, ramp(ring, 0.22, 0.06) * ramp(z, -1.8, -2.6))  # rims of the eyes
    muzzle = many(0.5, ell(ax, y, z, (0.95, -1.35, -4.1), (1.45, 1.10, 1.5)), ell(ax, y, z, (0, -2.5, -3.2), (1.9, 1.3, 1.9)))
    mix(white, ramp(muzzle + 0.12 * q, 0.35, -0.10))
    mix(lin("#a5835f"), ramp(rod(ax, y, z, (0, 1.5, -3.9), (0, 0.0, -5.2), 0.42, 0.5), 0.35, 0.0) * 0.8)
    for k in range(3):  # rows of dots where the whiskers grow
        mix(dark, 0.8 * ramp(np.hypot(y + 1.0 + 0.32 * k, np.maximum(np.abs(ax - 1.25) - 0.45, 0)) + 0.06 * np.cos(ax * 22), 0.13, 0.05) * ramp(z, -4.4, -4.9))
    mix(lin("#3a2818"), ramp(np.abs(ax) + 0.45 * np.abs(y + 1.5), 0.40, 0.12) * ramp(z, -4.3, -4.7) * ramp(y, -0.9, -1.1) * 0.9)
    mix(white, ramp(y, -2.6, -3.3))
    tip = ramp(y, 4.2, 5.4)
    inner = ramp(ell(ax, y, z, (0, 0.75, 0.45), (4.50, 4.35, 4.45)), 0.12, 0.40) * ramp(-n[:, 2], 0.10, 0.45) * ramp(y, 3.2, 4.0) * ramp(np.hypot(ax - 3.4, 0), 3.0, 2.0)
    mix(dark, tip * 0.75 * (1 - inner))
    mix(lin("#d29a86"), inner * 0.85)
    long = 0.62 + 0.75 * ramp(y, -0.6, -2.6) * ramp(z, -3.6, -1.0) + 0.45 * ramp(ax, 2.8, 4.4) * ramp(y, 1.5, -0.5)
    long *= 1 - 0.60 * ramp(z, -2.2, -4.2)
    long *= 1 - 0.72 * ramp(ring, 0.55, 0.05) * ramp(z, -1.8, -2.6)
    long = np.where(y > 3.4, np.minimum(long, 0.36), long) * (1 - 0.7 * ramp(rod(ax, y, z, (0, 0.6, -4.5), (0, -0.4, -5.2), 0.4, 0.55), 0.3, 0.0))
    comb = np.stack([x * 1.0, (y + 0.6) * 0.75 + 0.35 * ramp(-z, -2, 3), (z + 5.6) * 1.0], 1)  # away from the nose
    comb[y > 3.6] = np.stack([0.2 * x, np.full_like(x, 2.0), np.full_like(x, 0.3)], 1)[y > 3.6]
    return c, long * K, comb


TAIL = np.array([(3.6, 3.2, 8.6), (7.4, 1.9, 8.6), (10.8, 1.75, 5.6), (12.0, 1.7, 1.2), (10.6, 1.65, -3.0), (7.6, 1.7, -5.6), (4.9, 1.75, -7.6)])


def tail_line(m=60):
    from scipy.interpolate import CubicSpline
    t = np.linspace(0, 1, len(TAIL))
    return CubicSpline(t, TAIL)(np.linspace(0, 1, m))


def body_skin(x, y, z):
    ax = np.abs(x)
    f = path(x, y, z, [(0, 6.2, 5.0), (0, 9.2, 3.5), (0, 13.0, 0.6), (0, 16.2, -0.9)], [6.1, 5.9, 4.9, 3.9], 1.0)
    f = smin(f, ell(ax, y, z, (0, 12.4, -2.4), (4.0, 5.6, 3.5)), 1.4)  # chest
    f = smin(f, ell(ax, y, z, (3.0, 14.2, -1.8), (2.1, 3.4, 2.5)), 1.1)  # shoulders
    f = smin(f, rod(x, y, z, (0, 15.8, -0.6), (0, 20.2, -1.7), 4.5, 4.3), 1.4)  # neck
    f = smin(f, ell(ax, y, z, (4.4, 5.2, 3.2), (3.3, 4.9, 5.6)), 1.0)  # haunches
    f = smin(f, path(ax, y, z, [(5.2, 1.5, 4.5), (5.6, 1.15, 0.5), (5.7, 1.0, -3.2)], [1.6, 1.25, 1.2], 0.5), 0.7)  # hind feet
    for t in range(-1, 2):
        f = smin(f, ell(ax, y, z, (5.7 + t * 0.62, 0.78, -4.15 + 0.22 * abs(t)), (0.52, 0.72, 0.95)), 0.22)
    f = smin(f, path(x, y, z, [(2.9, 13.2, -3.2), (3.0, 8.0, -4.3), (3.0, 4.4, -4.7), (3.0, 1.5, -4.9)], [2.2, 1.65, 1.35, 1.30], 0.5), 0.9)  # the leg it stands on
    f = smin(f, ell(x, y, z, (3.0, 1.0, -5.8), (1.65, 1.0, 1.9)), 0.5)
    for t in range(4):
        u = (t - 1.5) * 0.72
        f = smin(f, ell(x, y, z, (3.0 + u, 0.80, -7.25 + 0.20 * abs(u) ** 1.5), (0.50, 0.74, 0.85)), 0.20)
    t = tail_line(26)
    rs = np.interp(np.linspace(0, 1, 26), [0, 0.15, 0.8, 1], [1.7, 1.15, 0.95, 0.60])
    f = smin(f, many(0.2, *[rod(x, y, z, a, b, p, q) for a, b, p, q in zip(t, t[1:], rs, rs[1:])]), 0.5)
    return smax(f, -0.02 - y, 0.2)


def body_look(p, n):
    x, y, z = p.T
    ax = np.abs(x)
    q, q2 = noise3(x * 0.33, y * 0.33, z * 0.33, 1), noise3(x * 1.1, y * 1.1, z * 1.1, 7)
    base, dark, pale, white = lin("#80705a"), lin("#2a221b"), lin("#bfae95"), lin("#efeae1")
    c = np.tile(base, (len(p), 1)) * (1 + 0.10 * q2)[:, None]

    def mix(col, a):
        nonlocal c
        a = np.clip(a, 0, 1)[:, None]
        c = c * (1 - a) + col * a

    t = tail_line(60)
    d = np.sqrt(((p[:, None] - t[None]) ** 2).sum(2))
    k, near = d.argmin(1) / 59, d.min(1)
    on_tail = ramp(near, 2.2, 1.5) * (k > 0.10)
    leg = ramp(np.hypot(x - 3.0, z + 4.9), 2.7, 2.0) * ramp(y, 10.5, 8.5)
    along = z * 0.95 + y * 0.42 + 1.5 * q
    stripes = ramp(np.sin(along * 1.75) + 0.35 * q2, 0.10, 0.62) * ramp(ax, 0.4, 2.2)
    mix(pale, 0.45 * ramp(np.sin(along * 1.75 + np.pi) + 0.3 * q2, 0.5, 1.0))
    mix(dark, stripes * (1 - on_tail) * (1 - leg) * 0.92)
    mix(dark, ramp(ax + 0.5 * q2, 1.1, 0.5) * ramp(n[:, 2], 0.1, 0.5) * ramp(y, 4, 7))  # the line down its back
    mix(dark, leg * ramp(np.sin(y * 2.5 + 0.7 * q2), 0.25, 0.7) * 0.85)
    mix(base, on_tail)
    mix(dark, on_tail * np.maximum(ramp(np.sin(k * 44), 0.05, 0.5), ramp(k, 0.86, 0.92)) * 0.95)
    bib = np.sqrt((x / 3.1) ** 2 + ((y - 13.4) / 5.6) ** 2) + 0.10 * q2
    mix(white, ramp(bib, 1.02, 0.84) * ramp(-n[:, 2], 0.05, 0.4) * ramp(z, 0.5, -1.5))
    mix(white, ramp(y + 0.4 * q2, 2.9, 2.2) * ramp(z, -2.2, -3.2) * (1 - on_tail))  # socks
    mix(lin("#b99f86"), ramp(-n[:, 1], 0.6, 0.95) * 0.6)
    long = 1.05 + 0.55 * ramp(bib, 1.2, 0.7) * ramp(-n[:, 2], 0.0, 0.4) + 0.35 * ramp(y, 7, 3) * ramp(z, 0, 3)
    long = long * (1 - 0.55 * leg) * (1 - 0.66 * ramp(y, 3.0, 1.6) * ramp(z, -1.5, -2.8))
    long = long * (1 - on_tail) + on_tail * (1.25 - 0.3 * k)
    comb = np.stack([0.10 * x, np.full_like(x, -1.0), np.full_like(x, 0.55)], 1)
    comb = np.where((n[:, 2] < -0.2)[:, None] & (y > 3)[:, None], np.stack([0.12 * x, np.full_like(x, -1.0), np.zeros_like(x)], 1), comb)
    way = np.gradient(t, axis=0)[d.argmin(1)]
    comb = np.where((on_tail > 0.5)[:, None], way / np.linalg.norm(way, axis=1, keepdims=True), comb)
    comb = np.where(((y < 2.4) & (z < -1.5) & (on_tail < 0.5))[:, None], np.array([0, -0.2, -1.0]), comb)
    return c, long, comb


def arm_skin(x, y, z):  # straight up its own y, 0 at the shoulder to 17 at the wrist; the game bends it
    r = curve([(-2, 2.7), (0, 2.75), (4, 2.35), (9, 1.85), (13, 1.65), (17, 1.75), (18, 1.8)])(y)
    return every(0.5, (np.hypot(x, z) - r) * 0.95, y - 17.8, -1.2 - y)


def arm_look(p, n):
    x, y, z = p.T
    q2 = noise3(x * 1.1, y * 1.1, z * 1.1, 8)
    c = np.tile(lin("#80705a"), (len(p), 1)) * (1 + 0.10 * q2)[:, None]
    a = (ramp(np.sin(y * 1.75 + 0.8 * q2), 0.25, 0.7) * 0.88)[:, None]
    c = c * (1 - a) + lin("#2a221b") * a
    a = ramp(y + 0.7 * q2, 13.2, 14.6)[:, None]
    c = c * (1 - a) + lin("#efeae1") * a
    return c, np.interp(y, [0, 6, 14, 18], [1.0, 0.8, 0.50, 0.42]), np.tile([0.0, 1.0, 0.0], (len(p), 1))


def paw_skin(x, y, z):  # the wrist is towards +z, toes to -z, pads underneath
    f = smin(ell(x, y, z, (0, 0.25, 0.1), (1.95, 1.30, 2.1)), rod(x, y, z, (0, 0.5, 1.0), (0, 1.2, 2.8), 1.55, 1.65), 0.8)
    for t in range(4):
        u = (t - 1.5) * 0.98
        f = smin(f, ell(x, y, z, (u, 0.05 - 0.10 * abs(u), -2.0 + 0.24 * abs(u) ** 1.4), (0.66, 0.86, 1.10)), 0.26)
    return f


def paw_look(p, n):
    c = np.tile(lin("#efeae1"), (len(p), 1))
    return c, 0.42 - 0.22 * ramp(-n[:, 1], 0.4, 0.8), np.tile([0.0, 0.0, -1.0], (len(p), 1))


SKINS = {"cat_head": (head_skin, (-7.4, -5.4, -7.2), (7.4, 10.6, 6.8), 0.17, 9500, head_look), "cat_body": (body_skin, (-9.6, -0.4, -9.2), (14.4, 24.6, 12.4), 0.28, 13500, body_look),
         "cat_arm": (arm_skin, (-3.4, -1.8, -3.4), (3.4, 18.4, 3.4), 0.26, 2200, arm_look), "cat_paw": (paw_skin, (-3, -2, -4), (3, 3.6, 5), 0.16, 2600, paw_look)}


def skin(name):
    f, lo, hi, step, tris, look = SKINS[name]
    v, n, t = mesh(f, lo, hi, step, tris)
    c, long, comb = look(v, n)
    ao = shade(f, v, n, 3.0, strength=1.0)
    comb = comb - (comb * n).sum(1, keepdims=True) * n
    comb = comb / np.maximum(np.linalg.norm(comb, axis=1, keepdims=True), 1e-6)
    src, view, t = charts(v, n, t)
    p, m = v[src], n[src]
    x, y, z = p.T
    uv = np.select([(view == 0)[:, None] | (view == 5)[:, None], (view == 1)[:, None] | (view == 2)[:, None]], [np.stack([x, z], 1), np.stack([z, y], 1)], np.stack([x, y], 1)) / 4.0
    uv = uv + (view * np.array([[0.37], [0.61]])).T
    aux = np.concatenate([np.clip(long[src] / 2, 0, 1)[:, None], comb[src] * 0.5 + 0.5], 1)
    return {"v": p, "n": m, "c": c[src], "a": ao[src], "x": aux, "uv": uv, "t": t}


def cat_bits():
    """Nose, whiskers and inner lids, in the head's own space."""
    def nose(x, y, z):
        x, y, z = x / K, y / K, z / K
        ax = np.abs(x)
        f = every(0.14, ell(ax, y, z, (0, -0.35, -5.0), (0.78, 0.50, 0.62)), ax - 0.60 - 0.55 * (y + 0.40), -0.86 - y)
        f = cut(f, ell(ax, y, z, (0.42, -0.50, -5.48), (0.17, 0.10, 0.26)), 0.07)
        return cut(f, np.maximum(np.hypot(ax, z + 5.62) - 0.07, y + 0.35), 0.06) * K

    ws = []
    rng = np.random.default_rng(4)
    for s in (-1, 1):
        for k in range(7):
            a = np.array([s * (1.35 + 0.18 * (k % 3)), -0.95 - 0.16 * (k // 2), -4.75 + 0.22 * (k % 3)]) * K
            reach, rise = rng.uniform(5.2, 7.6), 1.5 - 0.62 * k + rng.uniform(-0.2, 0.2)
            b, c = a + [s * reach * 0.5, rise * 0.45 + 0.25, -0.5], a + [s * reach, rise * 0.6 - 0.75, 0.9]
            ws.append((a, b, c))
        for k in range(3):
            a = np.array([s * (1.7 + 0.2 * k), 2.45, -3.9 + 0.1 * k]) * K
            ws.append((a, a + [s * 0.6, 1.0, -0.4], a + [s * (1.5 + k * 0.4), 1.5, -0.1]))
    v, n, t, seg, m = [], [], [], 9, 5
    for a, b, c in ws:  # thin tapering hairs
        base = len(v)
        for i in range(seg + 1):
            u = i / seg
            q, d = (1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c, 2 * (1 - u) * (b - a) + 2 * u * (c - b)
            d = d / np.linalg.norm(d)
            e = np.cross(d, [0, 0, 1.0])
            e /= np.linalg.norm(e)
            g = np.cross(d, e)
            for j in range(m):
                w = e * np.cos(j / m * 2 * np.pi) + g * np.sin(j / m * 2 * np.pi)
                v.append(q + w * (0.034 * (1 - u) + 0.008))
                n.append(w)
            if i:
                for j in range(m):
                    p, q2, r, s2 = base + (i - 1) * m + j, base + (i - 1) * m + (j + 1) % m, base + i * m + j, base + i * m + (j + 1) % m
                    t += [(p, q2, r), (q2, s2, r)]
    ms = build([(nose, (-1.2, -1.4, -7.2), (1.2, 0.5, -4.6), 0.07, 900, ("#a9605a", 0.50, 0.0, 0.18, 0))], [head_skin], ground=False, reach=0.6)
    k = len(v)
    ms.append({"v": np.array(v), "n": np.array(n), "t": np.array(t), "c": np.tile(lin("#f4efe6"), (k, 1)), "a": np.ones(k), "x": np.tile([0.35, 0, 0, 0.0], (k, 1))})
    return ms


def claws():
    def claw(x, y, z):
        f = np.full(np.broadcast(x, y, z).shape, 9.0)
        for t in range(4):
            u = (t - 1.5) * 0.98
            z0 = -2.75 + 0.24 * abs(u) ** 1.4
            f = np.minimum(f, path(x, y, z, [(u, 0.05, z0), (u, -0.05, z0 - 0.50), (u, -0.50, z0 - 0.85)], [0.17, 0.12, 0.02], 0.05))
        return f

    pads = lambda x, y, z: np.minimum(smin(ell(x, y, z, (0, -0.92, 0.0), (0.95, 0.30, 0.72)), ell(np.abs(x), y, z, (0.55, -0.90, 0.45), (0.5, 0.28, 0.45)), 0.2), np.minimum.reduce([ell(x, y, z, (u, -0.70 - 0.05 * abs(u), -2.05 + 0.24 * abs(u) ** 1.4), (0.38, 0.26, 0.50)) for u in (-1.47, -0.49, 0.49, 1.47)]))  # noqa: E731
    return [(claw, (-1.8, -0.8, -3.9), (1.8, 0.4, -2.0), 0.05, 900, ("#efe6d2", 0.22, 0.0, 0.6, 0)), (pads, (-2, -1.4, -2.8), (2, -0.4, 1.1), 0.07, 900, ("#a8625c", 0.6, 0, 0, 0))]


def stool():  # nothing: the cat's stool is part of the room
    return []


SETS = {"shark_jaw": (shark_jaw, False, 2.2), "shark_neck": (shark_neck, False, 2.2), "booster": (booster, False, 1.8), "spinner": (spinner, False, 0.6), "gate": (gate, False, 1.4), "pickup": (pickup, False, 0.3), "rocket": (rocket, False, 0.3), "claws": (claws, False, 0.4)}


def make(name):
    if name in SKINS:
        m = skin(name)
    else:
        ms = cat_bits() if name == "cat_bits" else build(SETS[name][0](), None, SETS[name][1], SETS[name][2])
        for q, part in zip(ms, SETS[name][0]() if name in SETS else [()] * len(ms)):
            if len(part) > 6 and part[6] == "crisp":
                src, q["n"], q["t"] = crisp(q["v"], q["n"], q["t"])
                for k in ("v", "c", "a", "x"):
                    q[k] = q[k][src]
            q["uv"] = np.zeros((len(q["v"]), 2))
        m = stack(ms)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, f"{name}.npz"), **m)
    return f"{name}: {len(m['v'])} points, {len(m['t'])} triangles, from {np.round(m['v'].min(0), 1)} to {np.round(m['v'].max(0), 1)}"


if __name__ == "__main__":
    del BLACK, RUBBER, bump, line
    everything = [*SETS, *SKINS, "cat_bits"]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else everything
    with ProcessPoolExecutor(min(5, len(only))) as ex:
        for s in ex.map(make, only):
            print(s, flush=True)
