"""Puts the houses up, each in its own style, near ones with real facades, far ones drawn."""
import math

import bpy
import numpy as np
from mathutils import Matrix

from city import base, hang, houses as H, layout, mats
from city.base import at, flank, front, rng
from city.geo import Mesh, T, frame, inst
from city.hang import wall_frame

RED = ((.20, .072, .045), (.115, .042, .028))
BUFF = ((.36, .27, .17), (.26, .19, .12))
DARK = ((.10, .055, .042), (.06, .036, .03))
WHITE = ((.42, .40, .36), (.34, .32, .29))


def build(sc, t, q, spill):
    get = mats.get
    lime, brown, gran = get("stone"), get("stone", (.17, .105, .07), .9, .45), get("stone", (.16, .15, .14), .9, .6)
    for k, h in layout.HOUSES.items():
        side, (s0, s1), D, Ht, style = h["side"], h["s"], h["depth"], h["h"], h["style"]
        r = rng("house", k)
        W = s1 - s0
        F = wall_frame(side, s0, s1)
        if style == "brick3":
            wm = get("brick", *(RED if k == "R2" else WHITE), (.15, .13, .11), 0.0 if k == "R2" else .8)
            gh = 4.3
            H.shops(sc, F, W, gh, r, spill)
            H.facade(sc, F, W, gh, Ht, r, wm, brown if k == "R2" else lime, "home", 3.5, 1.02, 1.8, .8, 6 if k == "R2" else 4, .75, .25, (1, 1, 1), cap=.62, capb=.5)
            H.fire_escape(sc, F, W * .55, 4.4, gh + .75, (Ht - gh - .8) / round((Ht - gh - .8) / 3.5), 2 if k == "R2" else 3, r)
            H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
        elif style == "brick5":
            wm = get("brick", *(BUFF if k == "L1" else DARK))
            gh = 4.6
            H.shops(sc, F, W, gh, r, spill, widths=(3.6, 5.6))
            n = 6 if k == "L1" else 9
            H.facade(sc, F, W, gh, Ht, r, wm, lime, "home", 3.35, 1.05, 1.75, .85, n - (k == "L1"), .75, .3, (1, 1, 1), 0, 2, .7, .5, lintel="key" if k == "L1" else True,
                     edge=2.1 if k == "L1" else .9)       # the front leans: rooms at the corner would come out of the side wall
            if k == "L1":
                H.uplights(sc, F, W, gh + .3, 5, 240, r)
            nf = round((Ht - gh - .8) / 3.35)
            H.fire_escape(sc, F, W * (.36 if k == "L1" else .30), 4.2, gh + .8, (Ht - gh - .8) / nf, nf, r)
            if k == "L1":                                                      # its side wall stands on street A, which is not at a right angle
                H.body(sc, F @ T(1.6, 0, 0), W - 1.6, 5.9, Ht, wm, (1, 1, 1))
            else:
                H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
        elif style == "theatre":
            gh = 4.9
            H.shops(sc, F, W, gh, r, spill, widths=(4.5, 7.5), closed=0, kinds=("food", "fashion"))
            wm = get("stone", (.36, .31, .24), 1.2, .6)
            H.facade(sc, F, W, gh, Ht, r, wm, lime, "hotel", 5.2, 1.5, 3.3, 1.0, 5, .75, 0, (1, .97, .9), 5, 0, .95, .7, lintel="key")
            H.body(sc, F, W, D, Ht, get("brick", *DARK), (1, 1, 1))
            H.uplights(sc, F, W, gh + .3, 5, 260, r)
            for i, (G, w, hh) in enumerate(H.marquee(sc, F, 4.4, 9.2, 3.1, 4.0, 1.9, r)):
                hang.one(sc, f"marquee{'' if i == 0 else 'side'}", G, w, hh, t, light=i > 0, col=(1.1, 1.0, .82), box=False)
        elif style == "theatre2":
            gh = 5.0
            H.shops(sc, F, W, gh, r, spill, closed=0)
            wm = get("brick", *BUFF)
            H.uplights(sc, F, W, gh + .3, 5, 420, r)
            H.wall_flank(sc, flank(side, s0, D), D, 8.0, Ht, r, get("brick", *RED), (.9, .85, .8), 7, "home", .7, keep=(-1, 14.0, 30.2), corner=D)
            H.facade(sc, F, W, gh, Ht, r, wm, lime, "hotel", 4.6, 1.3, 2.6, 1.0, 5, .8, 0, (1, 1, 1), 5, 1, .85, .6, lintel="key")
            H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
            for i, (G, w, hh) in enumerate(H.marquee(sc, F, 4.5, 9.0, 3.0, 4.2, 2.0, r)):
                hang.one(sc, f"play{'' if i == 0 else 'side'}", G, w, hh, t, light=i > 0, col=(1.0, .95, .85), box=False)
        elif style == "stone":
            gh = 5.4
            H.shops(sc, F, W, gh, r, spill, closed=0, widths=(5, 8))
            sp = get("paint", (.055, .06, .05), .4, .4)
            H.facade(sc, F, W, gh, Ht, r, lime, lime, "office", 3.7, 1.35, 2.15, .85, 9, .75, .06, (.95, .95, .98), 5, 4, 1.1, .8, lintel=False, spandrel=sp)
            H.uplights(sc, F, W, gh + .35, 6, 900, r, .8, (1.0, .78, .54))
            H.wall_flank(sc, flank(side, s0, D), D, 11.0, Ht, r, get("brick", *BUFF), (.85, .82, .8), 7, "office", .7, keep=(1.4, 13.2, 33.4), corner=0)
            H.body(sc, F, W, D, Ht, get("brick", *BUFF), (.8, .8, .8))
        elif style == "loft":
            gh = 5.0
            H.shops(sc, F, W, gh, r, spill if k == "L6" else None, closed=.2)
            wm = get("brick", *(RED if k == "R5" else DARK), (.14, .12, .10), .4)
            H.facade(sc, F, W, gh, Ht, r, wm, gran, "loft", 4.1, 2.2, 2.7, .8, 7, .6, 0, (1, 1, 1), 7, 0, .7, 0, lintel=True)
            H.wall_flank(sc, flank(side, s0, D), D, 15.0, Ht, r, wm, (.85, .85, .85), 6, "home", .5, keep=(1.0, 11.0, 32.0), corner=0)
            H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
        elif style == "office":
            gh = 5.0
            H.shops(sc, F, W, gh, r, None)
            H.facade(sc, F, W, gh, Ht, r, get("concrete"), get("concrete"), "office", 3.6, 2.8, 2.0, .95, 8, .65, 0, (1, 1, 1), 8, 0, 0, 0, lintel=False)
            H.wall_flank(sc, flank(side, s0, D), D, 20.0, Ht, r, get("concrete"), (1, 1, 1), 7, "office", .6, keep=(.6, 13.6, 47.0), corner=0)
            H.body(sc, F, W, D, Ht, get("concrete"), (1, 1, 1))
        elif style == "scaffold":
            wm = get("brick", *RED, (.15, .13, .11), .3)
            gh = 4.5
            H.shops(sc, F, W, gh, r, spill, widths=(4.5, 6))
            H.facade(sc, F, W, gh, Ht, r, wm, lime, "home", 3.4, 1.05, 1.8, .85, 6, .3, .1, (1, 1, 1), 0, 2, .7, .5)
            H.scaffold(sc, F, W, 4.2, Ht, r)
            if s0 > 0:
                H.wall_flank(sc, flank(side, s0, D), D, 15.0, Ht, r, wm, (.9, .9, .9), 0, corner=0 if side == "R" else D)
            H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
        elif style == "hotel":
            gh = 5.2
            H.shops(sc, F, W, gh, r, spill, closed=0, kinds=("food", "fashion"))
            wm = get("brick", (.24, .135, .085), (.16, .09, .06))
            H.facade(sc, F, W, gh, Ht, r, wm, lime, "hotel", 3.3, 1.15, 1.75, .8, 8, .7, .05, (1, 1, 1), 4, 3, 1.0, .8, lintel="key")
            H.uplights(sc, F, W, gh + .35, 5, 700, r, .8, (1.0, .70, .42))
            H.wall_flank(sc, flank(side, s0, D), D, 20.0, Ht, r, get("brick", *RED), (.9, .85, .8), 8, "hotel", .65, keep=(D - 14.6, D - 1.4, 30.0), corner=D)
            H.body(sc, F, W, D, Ht, wm, (1, 1, 1))
        elif style == "glass":
            gh = 6.0
            H.shops(sc, F, W, gh, r, spill, closed=0, widths=(6, 9), kinds=("fashion", "goods"))
            curtain(sc, F, W, gh, Ht, r, .72, 8.2)
            curtain(sc, flank(side, s0, D), D, 15.0, Ht, rng("glass flank"), .72)
        elif style == "modern":
            gh = 6.4
            H.shops(sc, F, W, gh, r, spill, closed=0, widths=(6, 8), kinds=("fashion", "goods"), base_mat=get("paint", (.05, .05, .055), .3, .05))
            M = Mesh()
            pn = get("paint", (.07, .072, .078), .28, .08)
            M.boxes([[i * W / 14 + .01, (i + 1) * W / 14 - .01, 0, .3, z + .01, z + 1.99] for i in range(14) for z in np.arange(gh, Ht - .5, 2.0)], pn)
            M.obj("panels", sc, F)
            H.body(sc, F, W, D, Ht, get("concrete"), (1, 1, 1))
        if k in ("L2", "R3", "L3", "R5"):                                       # floodlights on the bare side wall, above the big signs
            z = {"L2": 30.4, "R3": 33.4, "L3": 34.0, "R5": 32.0}[k]
            if z < Ht - 2:
                H.uplights(sc, flank(side, s0, D), D, z, 5, 520, r, .8, (1.0, .80, .58))
        if k == "R0":
            H.uplights(sc, F @ T(0, 0, 0), W, gh + .2, 6, 420, r, .7, (.86, .90, 1.0))
        if style not in ("glass", "modern"):
            H.roof(sc, F, W, D, Ht, r, k in ("R4", "L6", "R5", "L4"))
    # the wall of L1 on street A looks at us in the later seconds
    F = frame((-26 - 26, -3), (0, 1))
    r = rng("L1 south")
    # its rooms must not come out of the front on the avenue, which leans: nothing in the last 2.6 metres
    H.shops(sc, F, 23.4, 4.6, r, spill, widths=(4.2, 6.5))
    M = Mesh()
    M.boxes([[23.4, 26.0, -.05, .5, 0, 4.6]], lime)
    M.sweep([(0, 4.76), (-.18, 4.74), (-.2, 4.64), (-.08, 4.54), (0, 4.52)], 23.4, 26.02, lime)
    M.obj("corner", sc, F)
    H.facade(sc, F, 26, 4.6, layout.HOUSES["L1"]["h"], r, get("brick", *BUFF), lime, "home", 3.35, 1.05, 1.75, .85, 10, .7, .3, (1, 1, 1), 0, 2, .7, .5, lintel="key", blank={(i, 9) for i in range(4)})
    far(sc)
    near(sc)


def curtain(sc, F, W, z0, Hh, r, lit, blind=0.0):
    """glass skin: storey-high panes between fins, every pane its own mirror angle"""
    nx, fh = int(W / 3.0), 3.8
    bw = W / nx
    M = Mesh()
    p = mats.get("steel", (.20, .21, .23), .3)
    sp = mats.get("glass", .02, (.02, .03, .04), .4)
    zs = np.arange(z0, Hh - fh, fh)
    M.boxes([[x - .04, x + .04, -.14, .1, z0, Hh] for x in np.linspace(0, W, nx * 2 + 1)] + [[0, W, -.07, .1, z - .04, z + .04] for z in zs] + [[0, W, -.07, .1, z + 2.84, z + 2.9] for z in zs], p)
    M.boxes([[0, W, .02, .06, z + 2.9, z + 3.76] for z in zs], mats.get("paint", (.03, .038, .048), .16, 0.0))
    M.boxes([[0, W, .5, .52, z - .1, z] for z in zs], p)
    M.boxes([[0, W, 6, 6.1, z0, Hh], [0, W, -.1, 1, Hh - fh, Hh]], p)
    nb = int(np.ceil(blind / bw))                                              # so many columns from x = 0 have no rooms: there the rooms of the side wall lie
    if nb:
        dark = mats.get("flat", (.008, .009, .011), .7)
        M.boxes([[0, nb * bw, .16, .18, z0, Hh]], dark)
        g = mats.get("glass", .012, (.86, .90, .90), .4)
        for z in zs:
            for i in range(nb):
                M.quad((i * bw + .03, .0, z + .04), ((i + 1) * bw - .03, .0, z + .04), ((i + 1) * bw - .03, .0, z + 2.84), (i * bw + .03, .0, z + 2.84), g, uv=None)
    M.obj("curtain wall", sc, F)
    H.place_windows(sc, F @ T(0, -.12, 0), [((i + .5) * bw, z + .04, bw - .06, 2.8) for z in zs for i in range(nb, nx)], "sky", r, lit)


STYLES = {   # wall colours, window kind, storey, window width and height, share that is lit
    "red": (RED, "home", 3.3, 1.05, 1.75, .5), "buff": (BUFF, "home", 3.3, 1.1, 1.8, .45), "dark": (DARK, "hotel", 3.4, 1.15, 1.8, .55), "white": (WHITE, "hotel", 3.5, 1.2, 1.9, .5),
    "stone": (None, "office", 3.8, 1.5, 2.2, .6), "loft": (RED, "loft", 4.2, 2.2, 2.7, .55), "slab": (0, "office", 3.6, 2.7, 1.9, .6),
}


def plain_house(sc, F, W, D, Ht, style, r, tag, shop=True, side=None, more=1.0, edge=.9, cut=(0, 0)):
    """house in the second row: the same parts, less of them"""
    cols, kind, fh, w, h, lit = STYLES[style]
    wm = mats.get("concrete") if cols == 0 else mats.get("stone") if cols is None else mats.get("brick", *cols)
    tr = mats.get("concrete") if cols == 0 else mats.get("stone")
    k = float(r.uniform(.75, 1.15))
    tint = tuple(k * q for q in ((1, .97, .92), (.95, .97, 1), (1, 1, 1))[r.integers(3)])
    gh = 4.8
    if shop:
        H.shops(sc, F @ T(cut[0], 0, 0), W - cut[0] - cut[1], gh, r, None, widths=(5, 8))
        M = Mesh()                                                             # plain wall where the rooms of the house round the corner lie
        for q0, q1 in ((0, cut[0]), (W - cut[1], W)):
            if q1 > q0:
                M.boxes([[q0, q1, -.05, .3, 0, gh]], mats.get("stone", (.16, .15, .14), .9, .6))
                M.sweep([(0, gh + .16), (-.18, gh + .14), (-.2, gh + .04), (-.08, gh - .06), (0, gh - .08)], q0, q1, mats.get("stone", (.16, .15, .14), .9, .6))
        if cut[0] + cut[1] > 0:
            M.obj("corner wall", sc, F)
    H.facade(sc, F, W, gh if shop else 0.0, Ht, r, wm, tr, kind, fh, w, h, .9, None, min(.9, lit * more * float(r.uniform(.7, 1.2))), .12 if kind == "home" else 0, tint, int(W / 5) if r.random() < .4 else 0,
             int(r.integers(2, 5)) if cols != 0 else 0, .8 if cols != 0 else 0, .7, lintel=cols != 0, edge=edge)
    if side is not None:
        G, dep, z0, side_r = side
        H.wall_flank(sc, G, dep, z0, Ht, r, wm if cols == 0 else mats.get("brick", *(BUFF if r.random() < .5 else RED)), tint, int(dep / 3.6), "office" if kind == "office" else "home", .6, corner=0 if side_r else dep)
    H.body(sc, F @ T(cut[0], 0, 0), W - cut[0] - cut[1], D, Ht, wm, tint)          # cut: leaves room for the rooms of the house round the corner
    if Ht < 60:
        H.roof(sc, F, W, D, Ht, r, r.random() < .5)


def far(sc):
    m = mats.get("far")
    starts = {}
    for side in "RL":                                                         # real ones as far as one sees single windows
        r = rng("second row", side)
        s, prev = 126.0, 34.0
        for st, w, Hh in ((("buff", 22, 41), ("red", 18, 27), ("slab", 26, 66), ("white", 17, 33), ("dark", 21, 48)) if side == "R" else (("red", 20, 24), ("stone", 24, 52), ("buff", 19, 36), ("loft", 24, 29), ("slab", 24, 74))):
            plain_house(sc, front(side, s, s + w, float(r.uniform(-.3, .3))), w, 22, Hh, st, r, s, True, (flank(side, s, 22), 22, min(prev, Hh - 4) - 1.5, side == "R") if Hh > prev else None)
            prev = Hh
            s += w
        starts[side] = s + (12 if side == "L" else 0)
    for side in "RL":
        r = rng("far", side)
        s = starts[side]
        while s < 640:
            w, Hh = r.uniform(14, 34), float(np.clip(r.lognormal(3.55, .45), 17, 120))
            out = r.uniform(-.6, .6)
            M = Mesh()
            M.boxes([[0, w, 0, 25, 0, Hh]], m)
            z = Hh
            if Hh > 40 and r.random() < .7:                                     # steps back towards the top
                for k in range(r.integers(1, 4)):
                    a = 2.0 * (k + 1)
                    M.boxes([[a, w - a, a, 25 - a, z, z + 9]], m)
                    z += 9
            fl = mats.get("flat", (.06, .055, .05), .8)
            H.cornice(M, 0, w, Hh - .8, .8, fl, 0)
            M.boxes([[r.uniform(1, w - 5), r.uniform(5, w), 4, 9, z, z + r.uniform(2, 5)]], fl)
            c = [np.array(q) for q in ((.17, .07, .045), (.30, .26, .20), (.12, .11, .10), (.24, .16, .10), (.20, .20, .21))][r.integers(5)] * r.uniform(.7, 1.1)
            F = front(side, s, s + w, out)
            M.obj("far house", sc, F).color = (*c, 1)
            if r.random() < .45 and Hh < 60:
                H.tank(sc, F @ T(r.uniform(3, w - 3), 5, z), r, 1.1)
            s += w + (12 if r.random() < .22 else 0)
        # what closes the avenue at the very end
        for k in range(7):
            M = Mesh()
            w, Hh = r.uniform(18, 40), r.uniform(25, 110)
            M.boxes([[0, w, 0, 20, 0, Hh]], m)
            M.obj("far house", sc, flank("R", 660 + 20 * k, 20) @ T(-60 + k * 14, 0, 0) if side == "R" else flank("L", 660 + 20 * k, 20) @ T(60 - k * 14, 0, 0)).color = (.16, .13, .11, 1)
    # the block behind the tower: real fronts next to it, drawn ones further back
    aR, aL = math.radians(base.plan.ANG_R), math.radians(base.plan.ANG_L)

    def edge(side, y):
        return (11.7 + math.tan(aR) * (y + 3)) if side > 0 else (-11.7 - math.tan(aL) * (y + 3))
    y = 36.0
    r = rng("behind")
    for k, (d, HL, HR, sl, sr) in enumerate(((22, 25, 33, "red", "buff"), (24, 47, 24, "stone", "white"), (26, 30, 52, "dark", "slab"))):
        for sd, Hh, st in ((-1, HL, sl), (1, HR, sr)):
            x = edge(sd, y)
            a = aR if sd > 0 else aL
            L = d / math.cos(a)
            # front that looks at us, half the width of the block each, and the long side on the avenue
            F1 = frame((x if sd < 0 else 0.6, y), (0, 1))
            plain_house(sc, F1, abs(x) - .6, 12, Hh, st, rng("behind", k, sd), 0, k == 0, more=1.7)
            if sd > 0:
                F2 = frame((x, y), (-math.cos(a), math.sin(a)))
            else:
                F2 = frame((edge(sd, y + d), y + d), (math.cos(a), math.sin(a)))
            plain_house(sc, F2, L, 9, Hh, st, rng("behind side", k, sd), 0, True, more=1.3, edge=4.6, cut=(4.4, 0) if sd > 0 else (0, 4.4))
            if (k, sd) in ((1, -1), (0, 1)):
                H.uplights(sc, F1, abs(x) - .6, 25.5 if sd < 0 else 6.0, 5, 420, rng("up", k), .7, (1.0, .74, .46))
        y += d
    for k, (d, Hh) in enumerate(((34, 58), (40, 36), (60, 70), (80, 48), (90, 60))):
        M = Mesh()
        a, b, a2, b2 = edge(-1, y), edge(1, y), edge(-1, y + d), edge(1, y + d)
        M.add([(a, y, 0), (b, y, 0), (b2, y + d, 0), (a2, y + d, 0), (a, y, Hh), (b, y, Hh), (b2, y + d, Hh), (a2, y + d, Hh)], [[0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7], [4, 5, 6, 7]], m)
        M.obj("behind", sc).color = tuple(np.array([(.26, .22, .17), (.17, .08, .05), (.2, .19, .18)][k % 3])) + (1,)
        y += d


def near(sc):
    """behind and beside the camera: never in the picture, but in every window, puddle and wet coat"""
    m = mats.get("far")
    for side, y0, y1, Hh in (("R", -60, -33, 38), ("R", -95, -60, 55), ("L", -60, -33, 30), ("L", -95, -60, 48)):
        x = 26 if side == "R" else -26
        M = Mesh()
        M.boxes([[0, y1 - y0, 0, 22, 0, Hh]], m)
        M.obj("near house", sc, frame((x, y1 if side == "R" else y0), (1 if side == "R" else -1, 0))).color = (.2, .16, .12, 1)
    M = Mesh()
    M.boxes([[0, 90, 0, 20, 0, 60]], m)
    M.obj("near house", sc, T(45, -128, 0, rz=math.pi)).color = (.15, .14, .14, 1)
    for n, (x, y, z, w, h, rz, col, p) in {"a": (25.4, -40, 10, 13, 8, -90, (1.0, .84, .64), 24.0), "b": (-25.4, -44, 11, 9, 7, 90, (.45, .55, .85), .8), "c": (25.4, -62, 16, 12, 14, -90, (1.0, .7, .45), 2.6),
                                             "d": (-25.4, -66, 14, 10, 12, 90, (.9, .42, .26), .7), "e": (2, -107, 24, 30, 17, 180, (.80, .82, .92), 1.2)}.items():
        e, g = mats.mat("NEAR_" + n, True)
        g.out(g.emit(g.rgb(col) * g.noise(g.uv, 3, 3).map(.3, .7, .5, 1.5), p), haze=False)
        M = Mesh()
        M.quad((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2), e)
        M.obj("near sign", sc, T(x, y, z, rz=math.radians(rz)))
