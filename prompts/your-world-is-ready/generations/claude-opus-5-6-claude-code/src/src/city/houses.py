"""Houses: facades with real reveals, sills and cornices, windows with rooms behind them, shops with depth, roofs, fire escapes, scaffold.

A facade is built flat in its own frame (x along the wall, outside is -y) and then put in place. Windows are meshes that are used many times.
"""
import math

import bpy
import numpy as np

from city import base, layout, mats, rooms
from city.base import at, flank, front, rng
from city.geo import Mesh, T, catenary, frame, inst

WARM = [(1.0, .60, .28), (1.0, .66, .36), (1.0, .74, .48), (1.0, .82, .62)]
COLD = [(.82, .92, 1.0), (.90, .97, .92), (1.0, .93, .78)]


# ---------------------------------------------------------------- windows
_win = {}


def shade(c, k):
    return tuple(float(x) * k for x in c)


def room(M, x0, x1, z0, z1, d, r, kind):
    """box behind a window, light painted in: ceiling lamp, falling off downwards and to the corners"""
    R = mats.get("room")
    y0 = .10
    wall = {"home": [(.75, .66, .52), (.62, .66, .60), (.78, .70, .62), (.60, .50, .42), (.70, .72, .74)], "hotel": [(.80, .68, .48), (.74, .60, .42)],
            "office": [(.52, .53, .50), (.42, .44, .45)], "loft": [(.60, .32, .22), (.80, .78, .72)], "sky": [(.34, .33, .30), (.42, .38, .32), (.26, .28, .30)]}[kind]
    c = np.array(wall[r.integers(len(wall))])
    lx, lz = r.uniform(x0 + .3, x1 - .3), z1 - .1
    n = 4
    X = np.linspace(x0, x1, n + 1)
    Z = np.linspace(z0, z1, n + 1)

    def lum(p, nrm):
        L = np.array([lx, d * .55, lz - .25])
        v = L - p
        q = (v ** 2).sum(-1)
        cs = np.abs((v * nrm).sum(-1)) / np.sqrt(q)
        return .55 + 2.6 * (cs * .8 + .2) / (1 + q * .5)
    for i in range(n):
        for j in range(n):
            P = np.array([[X[i], d, Z[j]], [X[i + 1], d, Z[j]], [X[i + 1], d, Z[j + 1]], [X[i], d, Z[j + 1]]])
            M.add(P, [[0, 1, 2, 3]], R, col=(c[None] * lum(P, np.array([0, -1, 0]))[:, None])[None])
    for x, s in ((x0, 1), (x1, -1)):
        P = np.array([[x, y0, z0], [x, d, z0], [x, d, z1], [x, y0, z1]])
        M.add(P, [[0, 1, 2, 3]], R, col=(c[None] * lum(P, np.array([s, 0, 0]))[:, None])[None])
    P = np.array([[x0, y0, z0], [x1, y0, z0], [x1, d, z0], [x0, d, z0]])
    M.add(P, [[0, 1, 2, 3]], R, col=np.array([.34, .22, .14]))
    P[:, 2] = z1
    M.add(P, [[0, 1, 2, 3]], R, col=np.array([1.05, .98, .86]) * {"office": .8, "sky": .42}.get(kind, .75))
    if kind == "sky":
        for k in range(4):
            y = .5 + k * (d - .6) / 4
            M.boxes([[x, x + 1.1, y, y + .13, z1 - .04, z1 - .015] for x in (x0 + .25, x0 + 1.75)], R, col=(7.0, 7.0, 6.6))
            M.boxes([[x0, x1, y + .9, y + .94, z1 - .03, z1 - .01]], R, col=(.16, .16, .15))
        M.boxes([[x0, x1, .3, .34, z0, z0 + .8]], R, col=(.10, .10, .10))
        for k in range(r.integers(1, 5)):
            x = r.uniform(x0 + .2, x1 - .8)
            y = r.uniform(.6, 3)
            M.boxes([[x, x + .5, y, y + .04, z0 + 1.0, z0 + 1.35]], R, col=(.06, .07, .09) if r.random() < .6 else (.4, .55, .8))
        if r.random() < .5:
            rooms.figure(M, r.uniform(x0 + .4, x1 - .4), r.uniform(.5, 2), r.uniform(0, 6), r, R)
    elif kind == "office":
        for k in range(3):
            y = .6 + k * (d - .8) / 3
            M.boxes([[x0 + .3, x1 - .3, y, y + .28, z1 - .05, z1 - .02]], R, col=(2.6, 2.6, 2.4))
        for k in range(r.integers(1, 4)):                                    # screens, shelves, a plant
            x = r.uniform(x0 + .2, x1 - .8)
            M.boxes([[x, x + .55, r.uniform(.6, 1.6), 1.7, z0 + .95, z0 + 1.35]], R, col=(.10, .14, .18) if r.random() < .5 else (.35, .5, .7))
        M.boxes([[x0, x1, 1.5, 1.6, z0, z0 + .9]], R, col=(.20, .19, .17))
    else:
        M.lathe([(.02, lz), (.02, lz - .2), (.22, lz - .24), (.17, lz - .42), (0, lz - .42)], (lx, d * .5, 0), R, 10, col=(3.2, 2.7, 2.0))
        for k in range(r.integers(1, 4)):                                    # pictures
            x, z = r.uniform(x0 + .1, x1 - .7), r.uniform(z0 + 1.2, z1 - 1.0)
            M.boxes([[x, x + r.uniform(.3, .7), d - .06, d - .02, z, z + r.uniform(.3, .6)]], R, col=r.uniform(.03, .4, 3))
        x = r.uniform(x0, x1 - 1.0)                                            # cupboard or shelf
        M.boxes([[x, x + r.uniform(.7, 1.3), d - .5, d - .04, z0, z0 + r.uniform(.9, 2.1)]], R, col=(.20, .12, .07))
        if r.random() < .5:                                                  # standing lamp
            x = r.uniform(x0 + .2, x1 - .2)
            M.lathe([(.22, z0 + 1.35), (.15, z0 + 1.7)], (x, d * .7, 0), R, 10, col=(3.6, 2.6, 1.5))
        if r.random() < .3:                                                  # somebody stands there
            x = r.uniform(x0 + .3, x1 - .3)
            M.lathe([(.16, z0), (.2, z0 + .9), (.24, z0 + 1.35), (.07, z0 + 1.5), (.1, z0 + 1.62), (.09, z0 + 1.75), (0, z0 + 1.8)], (x, d * .45, 0), R, 8, col=(.05, .045, .05))


def window(w, h, kind, v):
    """window with frame, glass, curtains and the room behind it. Origin: middle of the lower edge, in the plane of the glass."""
    key = (round(w, 2), round(h, 2), kind, v)
    if key in _win:
        return _win[key]
    r = rng("win", int(w * 100), int(h * 100), kind, v)
    M = Mesh()
    fr = mats.get("paint", *{"home": ((.34, .33, .30), .5, .25), "hotel": ((.055, .05, .045), .4, .2), "office": ((.06, .06, .065), .3, .05),
                             "loft": ((.035, .045, .042), .4, .45), "sky": ((.05, .05, .055), .25, .02)}[kind])
    gl = mats.get("glass", .012, (.86, .90, .90), .55 if kind != "office" else .4)
    R = mats.get("room")
    a = w / 2
    t = .055 if kind not in ("office", "sky") else .035
    M.boxes([[-a, -a + t, -.02, .06, 0, h], [a - t, a, -.02, .06, 0, h], [-a, a, -.02, .06, h - t, h], [-a, a, -.03, .06, 0, t]], fr)
    if kind in ("home", "hotel"):                                            # two sashes, the upper one in front
        m = h * .5
        M.boxes([[-a, a, -.015, .05, m - .03, m + .03]], fr)
        if w > 1.5:
            M.boxes([[-.05, .05, -.02, .05, 0, h]], fr)
        up = r.random() < .12 and kind == "home"
        M.quad((-a, .035, 0), (a, .035, 0), (a, .035, m), (-a, .035, m), gl, uv=None) if not up else None
        M.quad((-a, .01, m), (a, .01, m), (a, .01, h), (-a, .01, h), gl, uv=None)
    elif kind == "loft":
        nx, nz = max(2, round(w / .55)), max(3, round(h / .5))
        xs, zs = np.linspace(-a, a, nx + 1)[1:-1], np.linspace(0, h, nz + 1)[1:-1]
        M.boxes([[x - .014, x + .014, -.01, .03, 0, h] for x in xs] + [[-a, a, -.01, .03, z - .014, z + .014] for z in zs], fr)
        M.quad((-a, .02, 0), (a, .02, 0), (a, .02, h), (-a, .02, h), gl, uv=None)
    else:
        nx = max(1, round(w / 1.5))
        xs = np.linspace(-a, a, nx + 1)[1:-1]
        M.boxes([[x - .025, x + .025, -.05, .05, 0, h] for x in xs], fr)
        M.quad((-a, .02, 0), (a, .02, 0), (a, .02, h), (-a, .02, h), gl, uv=None)
    # cloth and blinds
    k = r.random()
    if kind in ("home", "hotel") and k < .62:                                # curtains with folds
        c = np.array([(.62, .55, .42), (.70, .68, .62), (.45, .22, .16), (.35, .40, .36), (.75, .60, .35)][r.integers(5)])
        full = r.random()
        for sd in (-1, 1):
            ww = a * (.98 if full < .3 else r.uniform(.22, .62))
            n = max(6, int(ww / .035))
            x = sd * (a - np.linspace(0, ww, n))
            y = .13 + .025 * np.sin(np.arange(n) * 1.9 + r.random() * 6) + .01 * r.random(n)
            sh = .28 + .5 * (np.sin(np.arange(n) * 1.9 + 1) * .5 + .5)
            for i in range(n - 1):
                P = [[x[i], y[i], .02], [x[i + 1], y[i + 1], .02], [x[i + 1], y[i + 1], h - .02], [x[i], y[i], h - .02]]
                M.add(P, [[0, 1, 2, 3]], R, col=np.array([[c * sh[i] * .8, c * sh[i + 1] * .8, c * sh[i + 1] * 1.5, c * sh[i] * 1.5]]))
    elif k < (.85 if kind not in ("office", "sky") else .22 if kind == "office" else 0):                             # roller blind or slats, not always straight
        z = h * r.uniform(.25, .9)
        c = np.array([(.62, .58, .48), (.50, .50, .46), (.70, .66, .58)][r.integers(3)]) * .95
        sk = r.uniform(-.03, .03)
        if r.random() < .5 or kind == "office":
            n = int((h - z) / .05)
            for i in range(n):
                zz = h - i * .05
                M.add([[-a, .10, zz - .04], [a, .10, zz - .04 + sk * i / n], [a, .125, zz + sk * i / n], [-a, .125, zz]], [[0, 1, 2, 3]], R, col=c * (.8 + .3 * (i % 2)))
        else:
            M.add([[-a, .11, z], [a, .11, z + sk], [a, .11, h], [-a, .11, h]], [[0, 1, 2, 3]], R, col=np.array([[c * .7, c * .7, c * 1.3, c * 1.3]]))
    if kind == "home" and r.random() < .4:                                   # things on the sill
        for i in range(r.integers(1, 5)):
            x, s = r.uniform(-a + .1, a - .1), r.uniform(.04, .09)
            M.lathe([(s * .7, .05), (s, .05 + s * 2), (s * 1.6, .05 + s * 3.4), (0, .05 + s * 5)], (x, .13, 0), R, 6, col=(.05, .10, .04) if r.random() < .6 else r.uniform(.05, .4, 3))
    room(M, -a - (.5 if kind != "sky" else 0), a + (.5 if kind != "sky" else 0), -.9 if kind != "sky" else -.3, h + .45, {"office": 5.0, "sky": 8.0}.get(kind, 3.4), r, kind)
    _win[key] = M.mesh(f"window_{kind}_{v}", True)
    return _win[key]


def ac_unit():
    if "ac" not in _win:
        M = Mesh()
        p = mats.get("paint", (.42, .40, .35), .45, .5)
        M.box(-.32, .32, -.42, .05, .02, .42, p, ch=.012)
        d = mats.get("flat", (.03, .03, .03), .7)
        M.boxes([[-.27, .27, -.425, -.421, .06 + i * .032, .078 + i * .032] for i in range(10)], d)
        M.boxes([[-.3, -.26, -.4, 0, -.03, .02], [.26, .3, -.4, 0, -.03, .02]], d)
        _win["ac"] = M.mesh("ac")
    return _win["ac"]


def place_windows(sc, F, wins, kind, r, lit=.5, ac=0.0, tag=""):
    """wins: list of (x middle, z, w, h)"""
    nv = 14 if kind != "office" else 10
    cold = kind in ("office", "sky")
    fl = {}
    for x, z, w, h in wins:
        v = int(r.integers(nv))
        zone = fl.setdefault(round(z), r.random())                            # some storeys are mostly dark
        on = r.random() < min(.94, lit * (.85 + .8 * zone))
        c = COLD[r.integers(3)] if (cold and r.random() < .8) or r.random() < .1 else WARM[r.integers(4)]
        lv = float(np.exp(r.normal(-.35, .55))) * 2.5 if on else float(r.uniform(.008, .035))
        if not on:
            c = (.62, .76, 1.0)
        inst(sc, window(w, h, kind, v), F @ T(x, .15 if kind == "home" else .07, z, rx=float(r.normal(0, .004)), rz=float(r.normal(0, .004))), (*c, lv), "win")
        if ac and r.random() < ac:
            inst(sc, ac_unit(), F @ T(x + float(r.uniform(-.1, .1)) * w, .12, z, rz=float(r.normal(0, .02)), rx=.04), None, "ac")


# ---------------------------------------------------------------- walls
def cornice(M, x0, x1, z, p, m, brackets=0.0, h=None):
    """crown moulding: p = how far it sticks out"""
    h = h or p * 1.1
    M.sweep([(0, z + h), (-p, z + h), (-p, z + h * .82), (-p * .86, z + h * .78), (-p * .8, z + h * .6), (-p * .5, z + h * .45), (-p * .42, z + h * .3), (-p * .16, z + h * .22), (-p * .12, z), (0, z)], x0, x1, m)
    if brackets:
        n = int((x1 - x0) / brackets)
        xs = np.linspace(x0 + .15, x1 - .15, n)
        M.boxes([[x - .07, x + .07, -p * .72, 0, z + h * .12, z + h * .6] for x in xs] + [[x - .055, x + .055, -p * .3, 0, z - h * .35, z + h * .14] for x in xs], m)


def wall(M, W, z0, z1, holes, m, th=.38):
    """one storey with openings [(x0, x1, zl, zh)], all of the same height"""
    if not holes:
        return M.boxes([[0, W, 0, th, z0, z1]], m, skip=(2,))
    zl, zh = holes[0][2], holes[0][3]
    B = [[0, W, 0, th, z0, zl], [0, W, 0, th, zh, z1]]
    x = 0
    for a, b, _, _ in holes:
        B.append([x, a, 0, th, zl, zh])
        x = b
    B.append([x, W, 0, th, zl, zh])
    M.boxes([b for b in B if b[1] - b[0] > 1e-4 and b[5] - b[4] > 1e-4], m, skip=(2,))


def bays(W, n, w, r, edge=.9, pair=0.0):
    """middles of n window axes over the width W, not quite evenly spaced"""
    x = np.linspace(edge + w / 2, W - edge - w / 2, n)
    return x + r.normal(0, .015, n)


def facade(sc, F, W, z0, H, r, wm, trim, kind="home", fh=3.4, w=1.05, h=1.75, sill=.85, n=None, lit=.5, ac=0.0, tint=(1, 1, 1), pilaster=0, band=0, cap=.6, capb=.55, edge=.9,
           name="facade", lintel=True, spandrel=None, blank=(), relief=None):
    """brick or stone facade above the shops, from z0 to H"""
    M = Mesh()
    n = n or max(1, int((W - 1.2) / (w * 2.05)))
    xs = bays(W, n, w, r, edge)
    nf = max(1, int(round((H - z0 - .8) / fh)))
    fh = (H - z0 - .8) / nf
    wins = []
    for i in range(nf):
        zf = z0 + i * fh
        ho = [(x - w / 2, x + w / 2, zf + sill, zf + sill + h) for j, x in enumerate(xs) if (i, j) not in blank]
        wall(M, W, zf, zf + fh, ho, wm)
        for a, b, zl, zh in ho:
            M.boxes([[a - .09, b + .09, -.09, .16, zl - .11, zl + .004]], trim)          # stones reach 4 mm past the edge of the brick: never two faces in one plane
            if lintel:
                M.boxes([[a - .12, b + .12, -.035, .1, zh - .004, zh + .2]], trim)
                if lintel == "key":
                    M.boxes([[(a + b) / 2 - .11, (a + b) / 2 + .11, -.08, .1, zh - .02, zh + .28]], trim)
                    M.boxes([[a - .15, a + .004, -.045, .12, zl, zh], [b - .004, b + .15, -.045, .12, zl, zh]], trim)
            if spandrel and i:
                M.boxes([[a, b, -.03, .08, zl - .75, zl - .14]], spandrel)
            wins.append(((a + b) / 2, zl, b - a, zh - zl))
        if band and i % band == 0:
            M.sweep([(0, zf + .24), (-.12, zf + .22), (-.13, zf + .12), (-.05, zf + .02), (0, zf)], 0, W, trim)
    wall(M, W, H - .8, H + .5, [], wm)
    if pilaster:
        for x in np.linspace(0, W, pilaster + 1):
            a, b = max(0, x - .3), min(W, x + .3)
            M.boxes([[a, b, -.14, 0, z0 + .3, H - .8]], trim if relief is None else relief)
            M.boxes([[max(0, x - .4), min(W, x + .4), -.2, 0, H - 1.15, H - .8], [max(0, x - .4), min(W, x + .4), -.2, 0, z0, z0 + .6]], trim)
    if cap:
        cornice(M, -.05, W + .05, H - .55, cap, trim, capb)
    ob = M.obj(name, sc, F)
    ob.color = (*tint, 1)
    place_windows(sc, F, wins, kind, r, lit, ac)
    return xs, nf, fh


def body(sc, F, W, D, H, wm, tint, side_out=True):
    """the rest of the house: back, sides, roof (behind the facade, which stands in front of y = .38)
    No two faces in one plane (rays that leave the one hit the other, the wall goes dark in some pictures): the sides stand 5 mm behind the ends of facade, shops and parapet"""
    M = Mesh()
    M.boxes([[.01, W - .01, .37, D - .01, H - .02, H]], mats.get("flat", (.05, .05, .055), .8))
    M.boxes([[.005, .02, .02, D - .005, 0, H + .5], [W - .02, W - .005, .02, D - .005, 0, H + .5], [.005, W - .005, D - .02, D, 0, H + .5]], wm)
    M.boxes([[0, .3, .38, D - .003, H - .01, H + .55], [W - .3, W, .38, D - .003, H - .01, H + .55]], wm)
    M.boxes([[.03, W - .03, 5.61, 5.7, 0, H]], mats.get("flat", (.02, .02, .02), .9))
    ob = M.obj("body", sc, F)
    ob.color = (*tint, 1)


def wall_flank(sc, F, W, z0, H, r, wm, tint=(1, 1, 1), windows=0, kind="home", lit=.4, keep=None, corner=None):
    """fire wall that looks at us above the neighbour, with a few windows, a flue, cables and patches"""
    F = F @ T(.01 if corner == 0 else -.01 if corner == W else 0, .015, 0)       # 1 cm behind the side of the body and behind the front of the facade: in one plane with them it flickered between lit and dark
    M = Mesh()
    wins = []
    if windows:
        xs = np.linspace(1.6, W - 1.6, windows)
        z = z0
        while z < H - 3.2:
            # corner: x of the street corner. Near it the rooms of the front lie behind this wall, a window would show their outside
            ho = [(x - .45, x + .45, z + 1.0, z + 2.5) for x in xs if (corner is None or abs(x - corner) > (6.2 if kind == "office" else 4.6)) and (keep is None or not keep[0] < x < keep[1] or z > keep[2]) and r.random() < .88]
            wall(M, W, z, z + 3.3, ho, wm)
            for a, b, zl, zh in ho:
                M.boxes([[a - .08, b + .08, -.07, .16, zl - .1, zl]], mats.get("stone"))
                wins.append(((a + b) / 2, zl, .9, 1.5))
            z += 3.3
        wall(M, W, z, H + .5, [], wm)
    else:
        wall(M, W, z0, H + .5, [], wm)
    M.boxes([[-.02, W + .02, -.06, .42, H + .5, H + .6]], mats.get("stone"))
    st = mats.get("steel")
    x = r.uniform(.3, .9)
    M.tube([(x, -.12, z0), (x, -.12, H + 1.4)], .07, st)
    x = W - r.uniform(.4, 1.4)
    M.boxes([[x - .3, x + .3, -.45, 0, z0, H + 1.8]], wm)
    for k in range(3):
        x = r.uniform(1, W - 1)
        M.tube(catenary((x, -.05, H + .5), (x + r.uniform(-2, 2), -.05, z0), 0.02, 8), .012, mats.get("flat", (.01, .01, .01), .5), 5)
    ob = M.obj("flank", sc, F)
    ob.color = (*tint, 1)
    if wins:
        place_windows(sc, F, wins, kind, r, lit)


# ---------------------------------------------------------------- shops
GOODS = np.array([(.42, .09, .06), (.58, .44, .14), (.12, .22, .34), (.60, .58, .53), (.14, .26, .15), (.55, .28, .13), (.22, .16, .15), (.05, .05, .06), (.42, .31, .20), (.72, .68, .60)])


VISITORS = ("s05", "s08", "g02", "g03", "g05", "g09", "g11", "g13", "g14", "s04", "s11", "s12", "g06")


def interior(x0, x1, z1, d, r, kind, F=None):
    """shop behind glass: shelves with goods, counter, lamps, people. Colours carry the light.
    F: where it stands; near the square the customers are real persons (rooms.guest) and busts wear the coats, far away simple figures do"""
    M, R = Mesh(), mats.get("room")
    at = None if F is None else (F @ T((x0 + x1) / 2, 1, 0)).translation
    near = at is not None and at.y > -34 and math.hypot(at.x, at.y + 35) < 66
    w = x1 - x0

    def lit(p, c, up=0.0):                       # brighter near the ceiling lamps and in the front
        return np.asarray(c) * (.45 + .75 * np.clip(p[2] / z1, 0, 1) + up) * (1.15 - .5 * p[1] / d)
    wallc = [(.78, .72, .60), (.70, .74, .72), (.55, .30, .20), (.80, .78, .74), (.30, .34, .32)][r.integers(5)]
    for i in range(6):
        a, b = x0 + w * i / 6, x0 + w * (i + 1) / 6
        P = [[a, d, 0], [b, d, 0], [b, d, z1], [a, d, z1]]
        M.add(P, [[0, 1, 2, 3]], R, col=np.array([[lit(p, wallc) for p in P]]))
    for x in (x0, x1):
        P = [[x, .1, 0], [x, d, 0], [x, d, z1], [x, .1, z1]]
        M.add(P, [[0, 1, 2, 3]], R, col=np.array([[lit(p, wallc) for p in P]]))
    M.add([[x0, .1, .02], [x1, .1, .02], [x1, d, .02], [x0, d, .02]], [[0, 1, 2, 3]], R, col=np.array([.34, .29, .23]))
    M.add([[x0, .1, z1], [x1, .1, z1], [x1, d, z1], [x0, d, z1]], [[0, 1, 2, 3]], R, col=np.array([.50, .48, .44]))
    if r.random() < .6:                          # tubes in rows
        for k in range(3):
            y = .8 + k * (d - 1.2) / 3
            M.boxes([[x0 + .4, x1 - .4, y, y + .14, z1 - .12, z1 - .06]], R, col=(3.4, 3.3, 3.0))
    else:                                        # hanging lamps
        for k in range(max(2, int(w / 1.1))):
            x, y, z = r.uniform(x0 + .3, x1 - .3), r.uniform(.6, d * .7), z1 - r.uniform(.5, 1.1)
            M.lathe([(.0, z - .02), (.16, z), (.13, z + .12), (.03, z + .2), (.01, z1)], (x, y, 0), R, 10, col=(3.6, 2.9, 1.9))
    if kind == "goods":
        for sh in ("back", "left", "right"):
            L = w - .4 if sh == "back" else d - 1.2
            nz = 8
            for j in range(nz):
                z = .25 + j * (z1 - .9) / nz
                n = int(L / r.uniform(.07, .2))
                e = np.linspace(0, L, n + 1)
                hh = r.uniform(.12, (z1 - .9) / nz * .82, n)
                c = GOODS[(r.integers(len(GOODS)) + r.integers(0, 3, n)) % len(GOODS)] * r.uniform(.5, 1.2, (n, 1))
                if sh == "back":
                    B = np.stack([x0 + .2 + e[:-1] + .01, x0 + .2 + e[1:] - .01, np.full(n, d - .4), np.full(n, d - .1), np.full(n, z), z + hh], 1)
                elif sh == "left":
                    B = np.stack([np.full(n, x0 + .05), np.full(n, x0 + .35), .8 + e[:-1] + .01, .8 + e[1:] - .01, np.full(n, z), z + hh], 1)
                else:
                    B = np.stack([np.full(n, x1 - .35), np.full(n, x1 - .05), .8 + e[:-1] + .01, .8 + e[1:] - .01, np.full(n, z), z + hh], 1)
                M.boxes(B, R, col=c * (.5 + .7 * z / z1))
        for k in range(int(w / 1.2)):            # things in the window
            x = r.uniform(x0 + .2, x1 - .6)
            hh = r.uniform(.3, 1.3)
            M.boxes([[x, x + r.uniform(.2, .5), .25, .6, .45, .45 + hh]], R, col=GOODS[r.integers(len(GOODS))] * .9)
    elif kind == "food":
        M.boxes([[x0 + .3, x1 - 1.4, d * .5, d * .5 + .7, 0, 1.1]], R, col=(.30, .20, .12))
        M.boxes([[x0 + .3, x1 - 1.4, d * .5 - .02, d * .5 + .6, 1.1, 1.45]], R, col=(1.3, .95, .5))
        for k in range(3):                       # menu boards
            a = x0 + .4 + k * (w - .8) / 3
            M.boxes([[a, a + (w - .8) / 3 - .1, d - .12, d - .06, z1 - 1.5, z1 - .7]], R, col=(1.5, 1.25, .8) if k % 2 else (.9, .35, .15))
        for k in range(int(w / 1.3)):            # little tables, stools
            x = r.uniform(x0 + .5, x1 - .5)
            M.lathe([(.03, 0), (.03, .74), (.3, .75), (.3, .78), (0, .78)], (x, r.uniform(.7, 1.6), 0), R, 10, col=(.22, .15, .10))
    else:                                        # fashion: figures in the window
        for k in range(max(2, int(w / 1.1))):
            x = x0 + (k + .5) * w / max(2, int(w / 1.1)) + r.uniform(-.15, .15)
            N = Mesh()
            q, c = r.normal(0, .4), rooms.CLOTH[r.integers(8)] * 2.2 + .01
            rooms.figure(N, 0, 0, q, r, R, 1.0, c, True)                       # always made: the dice must fall the same way
            if near:
                N = Mesh()
                k_ = mats.get("flat", (.05, .035, .025), .5)
                rooms.bust(N, 0, 0, q, c, R, k_, k_, 0.0)
            M.join(N, T(x, .55, .43))
        M.boxes([[x0 + .1, x1 - .1, .15, 1.0, .02, .45]], R, col=(.75, .72, .66))
        M.boxes([[x0 + .8, x1 - .8, 1.1, 1.16, .45, z1 - .4]], R, col=(1.2, 1.1, .95))
    for k in range(r.integers(1, 4)):            # customers
        x, y, s = r.uniform(x0 + .4, x1 - .4), r.uniform(1.0, d * .6), r.uniform(.92, 1.05)
        q = r.uniform(0, 6.3)
        rooms.figure(Mesh() if near else M, x, y, q, r, R, s)
        if near:
            z = int(abs(at.x) * 131 + abs(at.y) * 17 + k * 7 + x * 29)
            rooms.guest(F, x, max(y, 1.3), math.degrees(q), VISITORS[z % len(VISITORS)], z, does=("look", "bag", "thing", "phone", None)[z % 5])
    return M


AWN = [((.10, .018, .016), None), ((.012, .045, .028), None), ((.02, .03, .07), None), ((.11, .02, .018), (.42, .38, .30)), ((.03, .03, .032), None)]


def shops(sc, F, W, gh, r, spill=None, name="shops", first=.5, widths=(4.2, 7.0), closed=.12, metal=(.05, .05, .055), kinds=("goods", "food", "fashion"), base_mat=None):
    """street level: shop next to shop, each with its own width, colour of light, awning, fascia, door. Returns the fascias [(x0, x1, z0, z1)] for signs."""
    M = Mesh()
    st = base_mat or mats.get("stone", (.16, .15, .14), .9, .6)
    fr = mats.get("paint", metal, .3, .1)
    gl = mats.get("glass", .015, (.84, .88, .87), .6)
    out, x, last = [], first, False
    M.boxes([[0, first, -.05, .5, 0, gh]], st)
    while x < W - 2.6:
        w = min(r.uniform(*widths), W - x - .5)
        if W - x - w < 3.4:
            w = W - x - .5
        a, b = x + .06, x + w - .06
        top = min(gh - 1.05, r.uniform(2.9, 3.3))
        door = r.uniform(a + .2, b - 1.4)
        M.boxes([[x + w, min(x + w + .5, W), -.05 - .06 * r.random(), .5, 0, gh]], st)
        if r.random() < closed and not last:                                  # shutter is down
            last = True
            n = int(top / .09)
            sh = mats.get("paint", (.20, .20, .19), .5, .6)
            M.boxes([[a, b, .10 + (.012 if i % 2 else 0), .16, i * .09, i * .09 + .09] for i in range(n + 1)], sh)
        else:
            last = False
            M.boxes([[a, door, .02, .3, 0, .48], [door + 1.05, b, .02, .3, 0, .48]], fr)
            posts = [a, door, door + 1.05, b] + list(np.linspace(door + 1.05, b, max(2, int((b - door) / 1.6)))[1:-1])
            M.boxes([[p - .035, p + .035, .04, .14, 0, top] for p in posts] + [[a, b, .04, .14, top - .05, top + .05], [a, b, .05, .13, 2.28, 2.33]], fr)
            M.quad((a, .09, .48), (door, .09, .48), (door, .09, top), (a, .09, top), gl, uv=None)
            M.quad((door + 1.05, .09, .48), (b, .09, .48), (b, .09, top), (door + 1.05, .09, top), gl, uv=None)
            M.quad((door + .06, .2, .1), (door + .99, .2, .1), (door + .99, .2, 2.28), (door + .06, .2, 2.28), gl, uv=None)
            M.boxes([[door + .05, door + .1, .17, .23, .02, 2.28], [door + .95, door + 1.0, .17, .23, .02, 2.28], [door + .8, door + .83, .1, .15, .9, 1.3]], fr)
            kind = kinds[r.integers(len(kinds))]
            I = interior(a, b, top + .25, r.uniform(4.5, 5.4), r, kind, F)
            c = np.array(COLD[r.integers(3)] if r.random() < .32 else WARM[1 + r.integers(3)])
            lv = float(r.uniform(.8, 1.7))
            I.obj(name + "_in", sc, F, True).color = (*c, lv)
            for k in range(r.integers(0, 4)):                                 # stickers and notices on the pane
                px, pz = r.uniform(a + .1, b - .6), r.uniform(.6, 2.0)
                M.boxes([[px, px + r.uniform(.2, .5), .078, .082, pz, pz + r.uniform(.25, .7)]], mats.get("flat", tuple(GOODS[r.integers(len(GOODS))] * .6), .6))
            if spill is not None:
                spill.append((F @ T((a + b) / 2, -.12, top * .6), b - a, top - .6, c, lv))
        # fascia
        z0, z1 = top + .1, gh - .28
        M.box(a, b, -.16, .1, z0, z1, mats.get("paint", tuple(np.array(r.choice([.02, .05, .12, .25])) * r.uniform(.6, 1.2, 3)), .4, .25), ch=.012)
        out.append((a, b, z0, z1))
        if r.random() < .42:                                                 # awning
            c, s = AWN[r.integers(len(AWN))]
            cm = mats.get("canvas", c, s)
            p, dz = r.uniform(.9, 1.5), r.uniform(.5, .8)
            zz = top + .15
            M.sweep([(-.05, zz), (-p, zz - dz), (-p, zz - dz - .22)], a, b, cm)
            for xx in (a + .02, b - .02):
                M.add([(xx, -.05, zz), (xx, -p, zz - dz), (xx, -.05, zz - dz)], [[0, 1, 2, 2]], cm)
                M.tube([(xx, -.05, zz - dz), (xx, -p, zz - dz)], .012, fr, 5)
            out[-1] = (a, b, max(z0, zz + .05), z1)
        x += w + .5
    M.boxes([[0, W, -.05, .5, gh - .28, gh]], st)
    M.sweep([(0, gh + .16), (-.18, gh + .14), (-.2, gh + .04), (-.08, gh - .06), (0, gh - .08)], 0, W, st)
    M.boxes([[0, W, 5.6, 5.7, 0, gh]], fr)
    M.obj(name, sc, F)
    if spill is not None:
        names(sc, F, out, r)
    return out


# ---------------------------------------------------------------- things on houses
def fire_escape(sc, F, x0, w, z0, fh, n, r):
    M = Mesh()
    p = mats.get("paint", (.022, .022, .024), .45, .8)
    d = 1.05
    for i in range(n):
        z = z0 + i * fh
        k = int(w / .10)
        M.boxes([[x0 + j * w / k, x0 + j * w / k + .022, -d, 0, z - .025, z] for j in range(k)], p)
        M.boxes([[x0, x0 + w, -d - .02, -d + .02, z - .07, z + .01], [x0, x0 + w, -.06, -.02, z - .07, z + .01], [x0 - .02, x0 + .02, -d, 0, z - .07, z + .01], [x0 + w - .02, x0 + w + .02, -d, 0, z - .07, z + .01]], p)
        for zz in (.55, 1.0):
            M.boxes([[x0, x0 + w, -d - .015, -d + .015, z + zz - .015, z + zz + .015], [x0 - .015, x0 + .015, -d, 0, z + zz - .015, z + zz + .015], [x0 + w - .015, x0 + w + .015, -d, 0, z + zz - .015, z + zz + .015]], p)
        nb = int(w / .16)
        M.boxes([[x0 + j * w / nb - .007, x0 + j * w / nb + .007, -d - .007, -d + .007, z, z + 1.0] for j in range(nb + 1)], p)
        for x in (x0, x0 + w):
            M.tube([(x, -d, z - .05), (x, -.02, z - .75)], .018, p, 5)
        if i < n - 1:                                                       # stairs, the other way on every storey
            a, b = (x0 + .5, x0 + w - .6) if i % 2 else (x0 + w - .5, x0 + .6)
            ns = 11
            for y in (-.85, -.25):
                M.tube([(a, y, z), (b, y, z + fh)], .025, p, 5)
                M.tube([(a, y, z + .85), (b, y, z + fh + .85)], .014, p, 5)
            t = (np.arange(ns) + .5) / ns
            sx = a + (b - a) * t
            M.boxes(np.stack([sx - .11, sx + .11, np.full(ns, -.85), np.full(ns, -.25), z + fh * t - .012, z + fh * t + .012], 1), p)
    x = x0 + (.35 if n % 2 else w - .35)                                     # drop ladder
    for xx in (x - .2, x + .2):
        M.tube([(xx, -d + .1, z0 - 2.3), (xx, -d + .1, z0 + .9)], .016, p, 5)
    M.boxes([[x - .2, x + .2, -d + .085, -d + .115, z0 - 2.2 + j * .3, z0 - 2.17 + j * .3] for j in range(10)], p)
    M.obj("fire escape", sc, F)


def tank(sc, M4, r, s=1.0):
    """wooden water tank on steel legs"""
    M = Mesh()
    p, wd = mats.get("paint", (.06, .055, .05), .5, .9), mats.get("plank")
    R, h, leg = 1.9 * s, 3.6 * s, 3.2
    n = 28
    M.lathe([(R * 1.01, leg), (R * .97, leg + h)], (0, 0, 0), mats.get("flat", (.085, .06, .042), .8), n, sharp=True)
    M.lathe([(R * 1.12, leg + h - .05), (.12, leg + h + 1.15 * s), (0, leg + h + 1.2 * s)], (0, 0, 0), mats.get("flat", (.05, .05, .055), .7), n)
    for k in range(6):
        z = leg + .2 + h * k / 6.2
        M.lathe([(R * 1.02 - k * .006, z), (R * 1.03 - k * .006, z + .03), (R * 1.02 - k * .006, z + .06)], (0, 0, 0), p, n)
    g = R * .8
    for x in (-g, g):
        for y in (-g, g):
            M.boxes([[x - .07, x + .07, y - .07, y + .07, 0, leg]], p)
    for a, b in (((-g, -g), (g, -g)), ((g, -g), (g, g)), ((g, g), (-g, g)), ((-g, g), (-g, -g))):
        M.tube([(*a, .2), (*b, leg - .2)], .025, p, 5)
        M.tube([(*b, .2), (*a, leg - .2)], .025, p, 5)
    M.boxes([[-R, R, y - .06, y + .06, leg - .16, leg] for y in np.linspace(-g, g, 5)], p)
    M.tube([(R * 1.05, 0, 0), (R * 1.05, 0, leg + h * .95)], .05, p, 6)
    M.obj("tank", sc, M4)


def roof(sc, F, W, D, H, r, with_tank=True):
    M = Mesh()
    p, st = mats.get("paint", (.16, .16, .16), .5, .5), mats.get("steel")
    br = mats.get("brick")
    x = r.uniform(1, max(1.1, W - 5))
    M.box(x, x + 3.2, D * .45, D * .45 + 4, H, H + 2.9, br)
    M.box(x - .15, x + 3.35, D * .45 - .15, D * .45 + 4.15, H + 2.9, H + 3.05, p)
    for k in range(r.integers(2, 5)):
        a, b, s = r.uniform(1, W - 2.5), r.uniform(1.0, D * .4), r.uniform(.8, 1.7)
        M.box(a, a + s * 1.2, b, b + s, H + .3, H + .3 + s, p, ch=.02)
        M.lathe([(s * .4, 0), (s * .4, .12), (s * .36, .12)], (a + s * .6, b + s * .5, H + .3 + s), st, 14)
    for k in range(r.integers(2, 6)):
        a, b, z = r.uniform(.5, W - .5), r.uniform(.5, D * .5), r.uniform(1, 3.4)
        M.tube([(a, b, H), (a, b, H + z)], .05, st, 6)
        if r.random() < .5:
            M.lathe([(.16, 0), (.16, .16), (.0, .3)], (a, b, H + z), st, 8)
    a = r.uniform(1, W - 1)
    M.tube([(a, 1.2, H), (a, 1.2, H + 5.5)], .025, st, 5)                    # aerial
    M.boxes([[a - .8 + .1 * k, a + .8 - .1 * k, 1.19, 1.21, H + 4.2 + .28 * k, H + 4.22 + .28 * k] for k in range(5)], st)
    M.obj("roof things", sc, F)
    if with_tank:
        tank(sc, F @ T(r.uniform(2.6, max(2.7, W - 2.6)), r.uniform(3.2, D * .45), H, rz=r.uniform(0, 6)), r, r.uniform(.85, 1.1))


def uplights(sc, F, W, z, n, watt, r, out=.55, col=(1.0, .72, .44)):
    """small floodlights on a ledge that graze up the wall"""
    M = Mesh()
    p = mats.get("paint", (.03, .03, .032), .4, .2)
    for x in np.linspace(W / (2 * n), W - W / (2 * n), n):
        x += float(r.normal(0, .1))
        M.box(x - .12, x + .12, -out - .1, -out + .12, z, z + .14, p, ch=.02)
        M.boxes([[x - .02, x + .02, -out, .03, z - .06, z]], p)
        if r.random() < .12:                                                  # one is broken
            continue
        M.boxes([[x - .10, x + .10, -out - .08, -out + .10, z + .141, z + .145]], mats.get("lamp", col, 6.0))
        l = bpy.data.lights.get(f"up {watt}") or bpy.data.lights.new(f"up {watt}", "SPOT")
        l.energy, l.color, l.shadow_soft_size, l.spot_size, l.spot_blend = watt, col, .08, 1.25, .8
        o = bpy.data.objects.new("uplight", l)
        o.matrix_world = F @ T(x, -out, z + .2, rx=math.pi - .10)
        o.visible_glossy = False
        sc.collection.objects.link(o)
    M.obj("uplights", sc, F)


def scaffold(sc, F, W, z0, H, r):
    """steel tubes, plank floors, green net that sags and has come loose in one corner; a wooden roof over the pavement"""
    M = Mesh()
    st, pl, net = mats.get("steel"), mats.get("plank"), mats.get("net")
    y0, y1 = -1.55, -.45
    xs = np.linspace(.1, W - .1, int(W / 2.4) + 1)
    lv = np.arange(z0, H + 1.5, 2.0)
    for x in xs:
        for y in (y0, y1):
            M.tube([(x + r.normal(0, .02), y, z0 - .2), (x + r.normal(0, .02), y, H + 2.2 + r.uniform(-.4, .5))], .026, st, 7)
    for i, z in enumerate(lv):
        for y in (y0, y1):
            M.tube([(-.3 - r.uniform(0, .5), y - .05, z), (W + .3 + r.uniform(0, .4), y - .05, z + r.normal(0, .02))], .024, st, 7)
        M.tube([(-.2, y0 - .05, z + 1.0), (W + .3, y0 - .05, z + 1.0)], .022, st, 7)
        M.add([(0, y0 + .1, z + .05), (W, y0 + .1, z + .05), (W, y1, z + .05), (0, y1, z + .05), (0, y0 + .1, z), (W, y0 + .1, z), (W, y1, z), (0, y1, z)],
              [[0, 1, 2, 3], [4, 5, 1, 0], [7, 6, 5, 4]], pl)
        M.boxes([[0, W, y0 + .06, y0 + .09, z + .05, z + .24]], pl)
        for j in range(len(xs) - 1):
            if (i + j) % 3 == 0:
                M.tube([(xs[j], y0 - .1, z), (xs[j + 1], y0 - .1, z + 2)], .022, st, 7)
    nx, nz = 60, 70                                                          # the net
    X, Z = np.meshgrid(np.linspace(-.2, W + .2, nx), np.linspace(z0 + 1.0, H + 1.6, nz))
    ph = r.uniform(0, 6, 4)
    Y = y0 - .13 - .10 * np.abs(np.sin(X * 1.31 + ph[0])) * np.abs(np.sin((Z - z0) * np.pi / 2.0)) - .05 * np.sin(X * 3.1 + Z * .8 + ph[1]) - .03 * np.sin(X * 7 + ph[2])
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange((nz - 1) * nx).reshape(nz - 1, nx)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    c = V[f].mean(1)
    f = f[~((c[:, 0] > W - 3.2) & (c[:, 2] > H - 3 - (c[:, 0] - W + 3.2)))]    # torn off here
    M.add(V, f, net, smooth=True)
    for k in range(9):                                                       # the piece that hangs
        a = np.linspace(0, 1, 9)
        M.tube(np.stack([W - 3.0 + k * .12 + .3 * a ** 2, np.full(9, y0 - .2) - .25 * a, H - 3 - 2.6 * a], 1), .03 * (1.1 - a), mats.get("flat", (.02, .09, .05), .6), 6)
    for x, z in ((2.2, z0 + 2.6), (7.4, z0 + 6.7), (12.6, z0 + 4.7), (5.0, z0 + 12.6), (11.2, z0 + 14.8), (14.2, z0 + 10.8)):   # work lamps behind the net
        if z < H:
            M.lathe([(.0, z - .10), (.05, z - .07), (.055, z), (.02, z + .05)], (x, y1 - .1, 0), mats.get("bulb", (1, .80, .54), 11.0), 9)
            M.tube(catenary((x, y1 - .1, z + .05), (x + 2.0, y1, z + .25), .12, 7), .008, mats.get("flat", (.01, .01, .01), .5), 4)
            l = bpy.data.lights.get("work bulb") or bpy.data.lights.new("work bulb", "POINT")
            l.energy, l.color, l.shadow_soft_size = 170, (1, .78, .50), .06
            o = bpy.data.objects.new("work bulb", l)
            o.matrix_world = F @ T(x, y1 - .25, z)
            o.visible_glossy = False
            sc.collection.objects.link(o)
    # roof over the pavement
    zz = 3.0
    M.boxes([[-.2, W + .2, -3.5, -.1, zz, zz + .08]], pl)
    M.boxes([[-.2, W + .2, -3.52, -3.47, zz, zz + 1.1], [-.2, -.15, -3.5, -.1, zz, zz + 1.1], [W + .15, W + .2, -3.5, -.1, zz, zz + 1.1]], mats.get("paint", (.018, .05, .035), .5, .15))
    for x in np.linspace(.2, W - .2, int(W / 2.6) + 1):
        for y in (-3.35, -.4):
            M.tube([(x, y, 0), (x, y, zz)], .045, st, 8)
        M.boxes([[x - .06, x + .06, -3.5, -.1, zz - .16, zz]], st)
        M.lathe([(.05, zz - .32), (.09, zz - .22), (.05, zz - .16)], (x, -1.8, 0), mats.get("bulb", (1, .82, .58), 7.0), 8)
    M.obj("scaffold", sc, F)


def marquee(sc, F, x0, w, p, z0, h, r, bulbs=True):
    """theatre canopy that sticks out over the pavement. Returns frames for its three faces: (matrix, w, h)."""
    M = Mesh()
    g = mats.get("paint", (.16, .11, .045), .3, .1, .6)
    dk = mats.get("paint", (.02, .02, .022), .4, .1)
    M.box(x0, x0 + w, -p, 0, z0, z0 + h, dk, ch=.02)
    for z in (z0 - .10, z0 + h):
        M.box(x0 - .1, x0 + w + .1, -p - .1, 0, z, z + .12, g, ch=.02)
    b = mats.get("bulb", (1.0, .66, .32), 7.0)
    lamps = Mesh()
    lamps.lathe([(0, -.045), (.028, -.03), (.034, 0), (.0, .02)], (0, 0, 0), b, 7)
    me = lamps.mesh("bulb")
    P = []
    for z in (z0 - .04, z0 + h + .06):
        P += [(x, -p - .13, z) for x in np.arange(x0, x0 + w + .01, .17)] + [(xx, y, z) for xx in (x0 - .13, x0 + w + .13) for y in np.arange(-p, -.1, .17)]
    for x in np.arange(x0 + .35, x0 + w, .42):
        P += [(x, y, z0 - .12) for y in np.arange(-p + .3, -.2, .42)]
    bad = r.random(len(P)) < .05
    for q, o in zip(P, bad):
        if not o:
            inst(sc, me, F @ T(*q), None, "bulb")
    for x in (x0 + .5, x0 + w - .5):                                          # chains to the wall
        M.tube([(x, -p + .3, z0 + h), (x, 0, z0 + h + p * .9)], .02, dk, 5)
    M.obj("marquee", sc, F)
    return [(F @ T(x0 + .12, -p - .025, z0 + .1), w - .24, h - .2), (F @ T(x0 - .025, 0, z0 + .1, rz=-math.pi / 2), p - .1, h - .2),
            (F @ T(x0 + w + .025, -p, z0 + .1, rz=math.pi / 2), p - .1, h - .2)]


def reset():
    _win.clear()
    _nm[0] = 0


# ---------------------------------------------------------------- names over the shops
NAMES = [("KOPPEL & DAUGHTER", "LibreBaskerville.ttf"), ("Second Breakfast", "Pacifico-Regular.ttf"), ("HATS HATS HATS", "Anton-Regular.ttf"), ("VERY GOOD PIZZA", "Anton-Regular.ttf"), ("Lumen Optics", "Jost.ttf"),
         ("GIFTS  LUGGAGE  T-SHIRTS", "BarlowCondensed-SemiBold.ttf"), ("NOODLE DEPT.", "BebasNeue-Regular.ttf"), ("The Button Museum", "PlayfairDisplay.ttf"), ("PHONE REPAIR", "ArchivoBlack-Regular.ttf"),
         ("Marrow's Books", "LibreBaskerville.ttf"), ("DOUGHNUTS", "Limelight-Regular.ttf"), ("ELSE", "Jost.ttf"), ("CAMERAS  LENSES  HOPE", "BarlowCondensed-SemiBold.ttf"), ("Oma's Pretzels", "Pacifico-Regular.ttf"),
         ("UMBRELLAS $6", "Anton-Regular.ttf"), ("Quiet Shoes", "Jost.ttf"), ("BIG WOK LITTLE WOK", "BebasNeue-Regular.ttf"), ("TICKETS TONIGHT", "BarlowCondensed-SemiBold.ttf"), ("Ferrante & Moss", "YesevaOne-Regular.ttf"),
         ("SOUP", "AbrilFatface-Regular.ttf"), ("KEYS CUT", "Anton-Regular.ttf"), ("Moth & Lamp", "PlayfairDisplay-Italic.ttf"), ("SOUVENIRS", "Rye-Regular.ttf"), ("Again Coffee", "Poppins-SemiBold.ttf"), ("WIGS", "Limelight-Regular.ttf"),
         ("NINE O NINE GRILL", "BebasNeue-Regular.ttf"), ("Pocket Theatre", "Limelight-Regular.ttf"), ("LAUNDRY", "BarlowCondensed-SemiBold.ttf")]
_nm = [0]
LETTER = [(1.0, .92, .80), (1.0, .30, .14), (1.0, .72, .30), (.86, .93, 1.0), (.55, .85, .60)]


def glow(col, p):
    m, g = mats.mat("glow")
    g.out(g.emit(col, p), haze=True)
    return m


def names(sc, F, fascias, r):
    """name over every shop: light box with dark letters, or bright letters on the dark board, or only painted"""
    from city.props import text
    for a, b, z0, z1 in fascias:
        words, font = NAMES[_nm[0] % len(NAMES)]
        _nm[0] += 1
        w, h = b - a, z1 - z0
        k = r.random()
        if k < .42:                                                          # light box
            c = np.array([(1.0, .93, .80), (1.0, .96, .90), (.98, .80, .34), (.90, .20, .10), (.10, .34, .20)][r.integers(5)])
            q = r.uniform(.7, 1.0)
            x0 = a + (w * (1 - q)) / 2
            M = Mesh()
            M.box(x0, x0 + w * q, -.34, -.15, z0 + .06, z1 - .06, mats.get("paint", (.03, .03, .032), .4, .2), ch=.01)
            M.quad((x0 + .03, -.342, z0 + .09), (x0 + w * q - .03, -.342, z0 + .09), (x0 + w * q - .03, -.342, z1 - .09), (x0 + .03, -.342, z1 - .09), _box_mat(tuple(c)))
            M.obj("light box", sc, F)
            dark = c.mean() > .5
            m, y, lim = mats.get("flat", (.03, .022, .02), .5) if dark else mats.get("glowing", (1, .95, .85), 1.9), -.347, w * q * .9
        else:
            m = mats.get("glowing", LETTER[r.integers(5)], float([1.6, 2.4][r.integers(2)])) if k < .85 else mats.get("flat", (.55, .50, .40), .5)
            y, lim = -.20, w * .86
        o = text(sc, words, h * .62, m, font, .012)
        if o.data.size:
            bpy.context.view_layer.update()
            d = o.dimensions.x
            if d > lim:
                o.data.size *= lim / d
        o.matrix_world = F @ T((a + b) / 2 + float(r.normal(0, .05)), y, (z0 + z1) / 2, rx=math.pi / 2, ry=0)


def _box_mat(c):
    return mats.get("lightbox", c)
