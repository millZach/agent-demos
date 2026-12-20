"""The four stunts: robot vacuum, wrecking ball and its crane, the bucket of marbles on its stand, and the books that fall.

run: uv run --no-project --with numpy --with scipy --with scikit-image --with fast-simplification --with pillow python tools/stunts.py [--only vac,crane]
Writes work/toys/<name>.npz like props.py. Run toys_pack.py afterwards.
Each model stands in its own frame: see the first line of each function.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cars import BLACK, OUT, STEEL, build, stack  # noqa: E402
from sculpt import cut, disc, every, lin, noise3, rbox, rod, smin  # noqa: E402

shiny = lambda c, r=0.30: (c, r, 0.0, 0.35, 0)  # moulded plastic  # noqa: E731
BLUE, YELLOW, REDP, WHITE = "#1c4fb0", "#e8ab12", "#c2281c", "#f1efe8"
TR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "track.json")))
HOOK = (TR["P"][int(270 / TR["step"])][1] + 11.0, 11.8)  # how high and how far out the rope hangs from: the track at TUNE.ball.at plus TUNE.ball.high


def vac():
    """Middle of the floor under it at 0, front towards -z. Radius 4.6."""
    r = lambda x, z: np.hypot(x, z)  # noqa: E731

    def lid(x, y, z):
        f = disc(x, y, z, (0, 1.78, 0), 4.50, 0.74, "y", 0.34)
        f = cut(f, rbox(x, y, z, (0, 2.56, 3.35), (0.75, 0.14, 0.16), 0.08), 0.05)  # finger notch
        return cut(f, disc(x, y, z, (0, 2.55, 1.35), 1.34, 0.12, "y", 0.05), 0.04)

    low = lambda x, y, z: disc(x, y, z, (0, 0.98, 0), 4.30, 0.62, "y", 0.18)  # noqa: E731

    def bumper(x, y, z):
        f = every(0.10, np.abs(r(x, z) - 4.48) - 0.17, np.abs(y - 1.22) - 0.66, z - 0.9)
        return cut(f, np.maximum(np.abs(y - 1.22) - 0.035, 4.60 - r(x, z)), 0.03)

    eye = lambda x, y, z: every(0.05, np.abs(r(x, z) - 4.60) - 0.10, np.abs(y - 1.56) - 0.17, np.abs(x) - 1.30, z)  # noqa: E731

    def turret(x, y, z):
        f = disc(x, y, z, (0, 2.78, 1.35), 1.14, 0.44, "y", 0.07)
        a = np.arctan2(z - 1.35, x)
        return cut(f, every(0.03, np.abs(y - 2.82) - 0.15, 1.02 - np.hypot(x, z - 1.35), np.abs(((a / np.pi * 6) % 1) - 0.5) - 0.42), 0.03)

    cap = lambda x, y, z: disc(x, y, z, (0, 3.24, 1.35), 1.20, 0.09, "y", 0.07)  # noqa: E731
    panel = lambda x, y, z: rbox(x, y, z, (0, 2.50, -2.65), (1.45, 0.06, 0.44), 0.05)  # noqa: E731
    knobs = lambda x, y, z: np.minimum(disc(np.abs(x), y, z, (0.86, 2.57, -2.65), 0.24, 0.05, "y", 0.03), disc(x, y, z, (0, 2.58, -2.65), 0.32, 0.05, "y", 0.03))  # noqa: E731
    wheels = lambda x, y, z: np.minimum(disc(np.abs(x), y, z, (2.95, 0.72, 0.3), 0.70, 0.34, "x", 0.10), disc(x, y, z, (0, 0.42, -3.3), 0.40, 0.25, "x", 0.08))  # noqa: E731
    B = (-4.9, 0.0, -4.9), (4.9, 3.6, 4.9)
    return [
        (lid, (-4.7, 0.9, -4.7), (4.7, 2.75, 4.7), 0.085, 9000, shiny("#eceae4", 0.26)),
        (low, B[0], (4.9, 1.8, 4.9), 0.12, 1500, ("#33363b", 0.5, 0.0, 0.1, 0)),
        (bumper, (-4.9, 0.4, -4.9), (4.9, 2.1, 1.2), 0.075, 4200, ("#25282d", 0.42, 0.0, 0.2, 0)),
        (eye, (-1.6, 1.2, -4.9), (1.6, 1.9, -4.2), 0.05, 700, ("#0b0c10", 0.08, 0.0, 1.0, 0)),
        (turret, (-1.4, 2.2, 0.0), (1.4, 3.4, 2.7), 0.045, 2600, ("#1d1f24", 0.35, 0.0, 0.3, 0)),
        (cap, (-1.4, 3.0, 0.0), (1.4, 3.5, 2.7), 0.05, 900, shiny("#eceae4", 0.24)),
        (panel, (-1.7, 2.35, -3.3), (1.7, 2.7, -2.0), 0.04, 700, ("#0d0e12", 0.07, 0.0, 1.0, 0)),
        (knobs, (-1.3, 2.45, -3.1), (1.3, 2.75, -2.2), 0.03, 900, ("#b9bcc0", 0.35, 0.0, 0.2, 0)),
        (wheels, (-3.5, -0.1, -3.9), (3.5, 1.6, 1.2), 0.06, 1500, BLACK),
    ]


def vac_brush():
    """The side brush, lying flat, hub at 0."""
    def arms(x, y, z):
        out = np.full(np.broadcast(x, y, z).shape, 9.0)
        for k in range(3):
            a = k * np.pi * 2 / 3
            u, v = x * np.cos(a) + z * np.sin(a), -x * np.sin(a) + z * np.cos(a)
            v = v - 0.10 * u * u  # the bristles trail behind
            wide = 0.06 + 0.11 * np.clip(u / 1.9, 0, 1)
            out = np.minimum(out, every(0.03, np.abs(v) - wide - 0.03 * np.sin(v * 70), np.abs(y + 0.04 * u) - 0.05, u - 1.9, 0.1 - u))
        return out

    hub = lambda x, y, z: disc(x, y, z, (0, 0.06, 0), 0.34, 0.10, "y", 0.05)  # noqa: E731
    return [(arms, (-2.3, -0.25, -2.3), (2.3, 0.25, 2.3), 0.04, 1600, ("#17181b", 0.8, 0.0, 0.0, 0)), (hub, (-0.5, -0.2, -0.5), (0.5, 0.3, 0.5), 0.04, 300, shiny(YELLOW))]


def lattice(u, v, w, h, cell, r, q):
    """A square girder running along w, half as wide as h: four rails, rungs, and diagonals that change direction from cell to cell."""
    au, av = np.abs(u), np.abs(v)
    f = np.hypot(au - h, av - h) - r
    n = np.floor(w / cell)
    t = w - n * cell
    side = np.where(n % 2 == 0, 1.0, -1.0)
    m = np.hypot(2 * h, cell)
    for a, b in ((u, av), (v, au)):
        inside = np.abs(a) - h
        rung = np.hypot(np.minimum(t, cell - t), b - h) - q
        dia = np.hypot((side * a * cell - (t - cell / 2) * 2 * h) / m, b - h) - q
        f = np.minimum(f, np.maximum(np.minimum(rung, dia), inside))
    return f


def crane():
    """A toy tower crane. The foot stands at 0 on the floor, the arm reaches out along -z; the rope hangs from HOOK."""
    top, out = HOOK
    A = top + 1.15  # middle of the arm

    foot = lambda x, y, z: smin(disc(x, y, z, (0, 0.32, 0), 3.5, 0.32, "y", 0.14), disc(x, y, z, (0, 0.9, 0), 1.75, 0.55, "y", 0.12), 0.35)  # noqa: E731
    tower = lambda x, y, z: every(0.02, lattice(x, z, y, 1.0, 2.0, 0.17, 0.095), y - (A - 1.15), 1.2 - y)  # noqa: E731
    arm = lambda x, y, z: every(0.02, lattice(x, y - A, z, 0.55, 1.35, 0.125, 0.075), z - 4.6, -out - 0.55 - z)  # noqa: E731
    ring = lambda x, y, z: np.minimum(disc(x, y, z, (0, A - 1.0, 0), 1.42, 0.22, "y", 0.07), disc(x, y, z, (0, 1.5, 0), 1.5, 0.12, "y", 0.05))  # noqa: E731

    def cab(x, y, z):
        f = rbox(x, y, z, (0, A + 0.25, -0.25), (1.02, 1.05, 1.35), 0.20)
        f = cut(f, rbox(x, y, z, (0, A + 0.45, -1.6), (0.80, 0.55, 0.14), 0.08), 0.04)
        return cut(f, rbox(np.abs(x), y, z, (1.05, A + 0.45, -0.45), (0.14, 0.52, 0.75), 0.08), 0.04)

    glass = lambda x, y, z: rbox(x, y, z, (0, A + 0.42, -0.42), (0.965, 0.62, 1.12), 0.05)  # noqa: E731
    peak = (0, A + 4.0, 0.2)

    def ties(x, y, z):
        f = np.minimum(rod(np.abs(x), y, z, (0.55, A + 1.1, 0.7), peak, 0.12), rod(np.abs(x), y, z, (0.55, A + 1.1, -0.5), peak, 0.12))
        f = np.minimum(f, rod(np.abs(x), y, z, (0.5, A + 0.6, -out + 3.0), peak, 0.05))
        return np.minimum(f, rod(np.abs(x), y, z, (0.5, A + 0.6, 4.1), peak, 0.05))

    weight = lambda x, y, z: cut(rbox(x, y, z, (0, A - 0.55, 3.9), (0.95, 1.25, 0.72), 0.12), rbox(np.abs(x), y, z, (0.98, A - 0.55, 3.9), (0.06, 0.85, 0.42), 0.04), 0.03)  # noqa: E731

    def pulley(x, y, z):
        f = disc(x, y, z, (0, top + 0.15, -out), 0.46, 0.14, "x", 0.04)
        f = cut(f, np.hypot(np.hypot(y - top - 0.15, z + out) - 0.50, x) - 0.11, 0.02)
        return np.minimum(f, rbox(np.abs(x), y, z, (0.24, top + 0.42, -out), (0.05, 0.55, 0.30), 0.03))

    return [
        (foot, (-3.7, -0.1, -3.7), (3.7, 1.6, 3.7), 0.12, 2400, shiny(BLUE, 0.34)),
        (tower, (-1.3, 1.0, -1.3), (1.3, A - 1.0, 1.3), 0.052, 15000, shiny(YELLOW, 0.33)),
        (arm, (-0.8, A - 0.8, -out - 0.8), (0.8, A + 0.8, 4.8), 0.045, 13000, shiny(YELLOW, 0.33)),
        (ring, (-1.7, 1.2, -1.7), (1.7, A - 0.6, 1.7), 0.09, 1400, BLACK),
        (cab, (-1.3, A - 1.0, -1.9), (1.3, A + 1.5, 1.4), 0.055, 3600, shiny(REDP, 0.30)),
        (glass, (-1.1, A - 0.4, -1.8), (1.1, A + 1.2, 0.9), 0.07, 500, ("#11161d", 0.06, 0.0, 1.0, 0)),
        (ties, (-0.8, A + 0.3, -out + 2.5), (0.8, A + 4.3, 4.4), 0.05, 5000, STEEL),
        (weight, (-1.2, A - 2.0, 3.0), (1.2, A + 0.9, 4.8), 0.07, 1600, ("#85827b", 0.85, 0.0, 0.0, 0)),
        (pulley, (-0.5, top - 0.6, -out - 0.7), (0.5, top + 1.1, -out + 0.7), 0.04, 1500, BLACK),
    ]


def ball():
    """The wrecking ball: middle at 0, its ring on top at 1.9."""
    def iron(x, y, z):
        f = np.sqrt(x * x + y * y + z * z) - 1.9 + 0.018 * noise3(x * 2.1, y * 2.1, z * 2.1, 7) + 0.010 * noise3(x * 6, y * 6, z * 6, 3)
        f = smin(f, disc(x, y, z, (0, 1.88, 0), 0.55, 0.16, "y", 0.05), 0.10)
        return f

    eyelet = lambda x, y, z: np.hypot(np.hypot(x, y - 2.30) - 0.30, z) - 0.10  # noqa: E731

    def worn(v, n):  # bright where it has hit things, a red band half rubbed off
        k = np.clip(0.18 + 0.30 * noise3(*(v * 3.3).T, 5) + 0.34 * noise3(*(v * 8).T, 9), 0, 1)[:, None]
        iron_c = lin("#2f3236") * (1 - k) + lin("#70757b") * k
        band = (np.abs(v[:, 1] + 0.1) < 0.42) & (noise3(*(v * 3.1).T, 21) + 0.35 * noise3(*(v * 9).T, 2) > -0.28)
        return np.where(band[:, None], lin("#a3231a") * (0.82 + 0.3 * k), iron_c)

    return [(iron, (-2.1, -2.1, -2.1), (2.1, 2.2, 2.1), 0.06, 15000, ("#4d5157", 0.46, 0.35, 0.0, 0), worn), (eyelet, (-0.5, 1.8, -0.2), (0.5, 2.8, 0.2), 0.035, 700, STEEL)]


def pail_stand():
    """Two pairs of legs with an axle between them at 9. The track is towards +x, along the track is z."""
    def legs(x, y, z):
        az = np.abs(z)
        f = np.minimum(rod(x, y, az, (-1.9, 0.3, 3.0), (0, 9.0, 2.75), 0.34, 0.28), rod(x, y, az, (1.9, 0.3, 3.0), (0, 9.0, 2.75), 0.34, 0.28))
        f = smin(f, rod(x, y, az, (-1.25, 3.3, 2.9), (1.25, 3.3, 2.9), 0.20), 0.12)
        f = np.minimum(f, rod(x, y, az, (-1.25, 3.3, 0), (-1.25, 3.3, 2.9), 0.20))
        return smin(f, disc(x, y, az, (0, 9.0, 2.75), 0.62, 0.30, "z", 0.08), 0.15)

    feet = lambda x, y, z: smin(disc(np.abs(x), y, np.abs(z), (1.95, 0.16, 3.0), 1.05, 0.16, "y", 0.07), disc(np.abs(x), y, np.abs(z), (1.93, 0.45, 3.0), 0.5, 0.3, "y", 0.06), 0.15)  # noqa: E731
    axle = lambda x, y, z: disc(x, y, z, (0, 9.0, 0), 0.17, 3.2, "z", 0.04)  # noqa: E731
    motor = lambda x, y, z: smin(rbox(x, y, z, (0, 9.0, 3.65), (0.75, 0.85, 0.5), 0.16), disc(x, y, z, (0, 9.0, 4.2), 0.42, 0.16, "z", 0.05), 0.05)  # noqa: E731
    return [(legs, (-2.5, 0, -3.5), (2.5, 9.8, 3.5), 0.10, 6000, shiny(BLUE, 0.34)), (feet, (-3.2, -0.1, -4.2), (3.2, 0.9, 4.2), 0.09, 2400, shiny(YELLOW, 0.32)), (axle, (-0.3, 8.7, -3.4), (0.3, 9.3, 3.4), 0.05, 500, STEEL), (motor, (-0.9, 8.0, 3.0), (0.9, 10.0, 4.5), 0.07, 1400, shiny(YELLOW, 0.32))]


def pail():
    """The bucket, hung at 0 so that it would rather be upright."""
    rad = lambda y: 1.62 + 0.155 * (y + 2.3)  # noqa: E731

    def shell(x, y, z):
        r = np.hypot(x, z)
        f = every(0.06, (np.abs(r - rad(y) + 0.06) - 0.07) * 0.98, y - 1.5, -2.3 - y)
        f = np.minimum(f, every(0.05, r - rad(y), np.abs(y + 2.2) - 0.10))
        f = np.minimum(f, np.hypot(r - rad(1.5), y - 1.5) - 0.13)
        for k in (-1.35, 0.75):
            f = smin(f, np.hypot(r - rad(k), y - k) - 0.06, 0.05)
        return smin(f, disc(x, y, np.abs(z), (0, 0, 2.08), 0.42, 0.14, "z", 0.05), 0.06)

    band = lambda x, y, z: every(0.03, np.abs(np.hypot(x, z) - rad(y) - 0.02) - 0.035, np.abs(y + 0.35) - 0.52)  # noqa: E731
    return [(shell, (-2.6, -2.5, -2.6), (2.6, 1.8, 2.6), 0.065, 11000, shiny(REDP, 0.28)), (band, (-2.4, -1.0, -2.4), (2.4, 0.4, 2.4), 0.05, 3600, shiny(WHITE, 0.3))]


def pail_fill():
    """The heap of marbles in it."""
    rng = np.random.default_rng(5)
    c = [(0.0, 1.25, 0.0)]
    for ring, n, y in ((0.82, 6, 1.06), (1.55, 11, 0.80)):
        c += [(ring * np.cos(a), y + rng.uniform(-0.08, 0.08), ring * np.sin(a)) for a in np.arange(n) / n * 2 * np.pi + rng.uniform(0, 1)]
    c = np.array(c)
    ids = rng.integers(0, 6, len(c))
    pal = np.array([lin(h) for h in ("#19a7bd", "#d42e28", "#3aa51c", "#efc01a", "#a544cf", "#f2f2ee")])
    balls = lambda x, y, z: np.minimum.reduce([np.sqrt((x - a) ** 2 + (y - b) ** 2 + (z - d) ** 2) - 0.43 for a, b, d in c])  # noqa: E731
    floor = lambda x, y, z: disc(x, y, z, (0, 0.45, 0), 1.75, 0.2, "y", 0.05)  # noqa: E731
    paint = lambda v, n: pal[ids[((v[:, None] - c[None]) ** 2).sum(2).argmin(1)]]  # noqa: E731
    return [(balls, (-2.1, 0.2, -2.1), (2.1, 1.8, 2.1), 0.07, 9000, ("#ffffff", 0.05, 0.0, 1.0, 0), paint), (floor, (-2, 0.2, -2), (2, 0.8, 2), 0.1, 500, BLACK)]


def volume(w, t, d, colour, band=None):
    """A hardback lying flat: w across (x, spine at -x), t thick (y), d deep (z), middle at 0."""
    W, H, D = w / 2, t / 2, d / 2
    board = 0.085

    def cover(x, y, z):
        f = rbox(x, np.abs(y), z, (0, H - board, 0), (W, board, D), 0.05)
        spine = every(0.05, np.hypot((x + W - 0.10) * 0.9, np.maximum(np.abs(y) - H + 0.45, 0)) - 0.45, x + W - 0.12, np.abs(z) - D, np.abs(y) - H)
        f = smin(f, cut(spine, rbox(x, y, z, (-W + 0.35, 0, 0), (0.36, H - board * 2, D + 1), 0.03), 0.02), 0.05)
        return cut(f, np.hypot(x + W - 0.62, np.abs(y) - H) - 0.07, 0.04)  # the hinge

    pages = lambda x, y, z: rbox(x, y, z, (0.02, 0, 0), (W - 0.28, H - board * 2 + 0.02, D - 0.24), 0.03) + 0.012 * np.sin(y * 95 + 2 * np.sin(x * 0.7 + z))  # noqa: E731
    parts = [(cover, (-W - 0.6, -H - 0.15, -D - 0.15), (W + 0.15, H + 0.15, D + 0.15), 0.055, 5200, (colour, 0.46, 0.0, 0.12, 0)), (pages, (-W, -H, -D), (W, H, D), 0.05, 3000, ("#e9dfc6", 0.9, 0.0, 0.0, 0))]
    if band:
        for at in (-0.62, 0.62):
            parts.append((lambda x, y, z, at=at: every(0.02, np.abs(cover(x, y, z)) - 0.02, np.abs(z - at * D) - 0.11, x + W - 0.05), (-W - 0.6, -H - 0.1, -D), (-W + 0.1, H + 0.1, D), 0.04, 700, band))
    return parts


GOLD = ("#c9a13b", 0.35, 0.8, 0.0, 0)
SETS = {"vac": (vac, True, 0.9), "vac_brush": (vac_brush, False, 0.3), "crane": (crane, False, 0.7), "ball": (ball, False, 0.5), "pail_stand": (pail_stand, False, 0.9), "pail": (pail, False, 1.1), "pail_fill": (pail_fill, False, 0.5),
        "book_ramp": (lambda: volume(7.8, 0.62, 11.8, "#1f7a8c"), False, 0.5), "book_prop": (lambda: volume(7.0, 1.30, 3.9, "#7a2436", GOLD), False, 0.5), "book_loose": (lambda: volume(6.6, 1.05, 4.7, "#d08a1e", GOLD), False, 0.5)}


def make(name):
    fn, ground, reach = SETS[name]
    ms = build(fn(), None, ground, reach)
    for q in ms:
        q["uv"] = np.zeros((len(q["v"]), 2))
    m = stack(ms)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, f"{name}.npz"), **m)
    return f"{name}: {len(m['v'])} points, {len(m['t'])} triangles, from {np.round(m['v'].min(0), 1)} to {np.round(m['v'].max(0), 1)}"


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(SETS)
    print("the rope hangs from", np.round(HOOK, 2))
    with ProcessPoolExecutor(min(5, len(only))) as ex:
        for s in ex.map(make, only):
            print(s, flush=True)
