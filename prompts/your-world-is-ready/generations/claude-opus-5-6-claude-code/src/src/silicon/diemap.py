"""The plan of the bare silicon as two pictures, 8192 wide: ./W -m 3 -t 4 -p src/silicon/diemap.py
die_a.png  R thickness of the thin layer, G metal, B height        die_b.png  R grating pitch, G its direction, B how strong
lut.npy    colours of thin layers and of gratings as a function of the path in nanometres (computed from the eye's curves)
Blocks lie on the same lines as the districts of common/rooms.py, so the lights and the plan agree."""
import os

import numpy as np
from PIL import Image

OUT = "/root/worlds/cache/silicon"
R = 5016.0                       # rooms per width of the die
ASP = 2.436 / 4.292              # height of a room : its width
HD = .62                         # height of the die, its width is 1
W = 8192
H = int(round(W * HD / 8)) * 8
RING = .037                      # border with the pads


def colours():
    lam = np.arange(380, 731, 5.0)
    g = lambda m, a, b: np.exp(-.5 * ((lam - m) / np.where(lam < m, a, b)) ** 2)
    X = 1.056 * g(599.8, 37.9, 31.0) + .362 * g(442.0, 16.0, 26.7) - .065 * g(501.1, 20.4, 26.2)
    Y = .821 * g(568.8, 46.9, 40.5) + .286 * g(530.9, 16.3, 31.1)
    Z = 1.217 * g(437.0, 11.8, 36.0) + .681 * g(459.0, 26.0, 13.8)
    M = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]])
    rgb = np.stack([X, Y, Z]).T @ M.T
    white = rgb.sum(0)
    path = np.linspace(0, 3000, 1024)
    # thin layer of glass on silicon
    n0, n1, n2 = 1.0, 1.46, 4.1
    r01, r12 = (n0 - n1) / (n0 + n1), (n1 - n2) / (n1 + n2)
    c = np.cos(2 * np.pi * path[:, None] / lam[None])
    f = (r01 ** 2 + r12 ** 2 + 2 * r01 * r12 * c) / (1 + (r01 * r12) ** 2 + 2 * r01 * r12 * c)
    film = f @ rgb / white
    # grating: only one colour per direction and order
    gr = np.zeros((1024, 3))
    for m, w in ((1, 1.0), (2, .55), (3, .3)):
        l = path / m
        gr += w * np.stack([np.interp(l, lam, rgb[:, k] / rgb.max(), left=0, right=0) for k in range(3)], -1)
    np.save(OUT + "/lut.npy", np.stack([film, np.clip(gr, 0, None)]).astype(np.float32))


def main():
    os.makedirs(OUT, exist_ok=True)
    colours()
    rng = np.random.default_rng(11)
    film, metal, high = (np.zeros((H, W), np.float32) for _ in range(3))
    pit, ang, stg, rough = (np.zeros((H, W), np.float32) for _ in range(4))
    film[:] = .30
    metal[:] = .05
    px = lambda x: int(round((x + .5) * W))
    py = lambda y: int(round((y + HD / 2) * W))
    ci = lambda k, n, o: (n * k - o) / R                       # lines of the districts
    xs = [ci(k, 420, 137) for k in range(-7, 9)]
    ys = [ci(k, 330, 61) * ASP for k in range(-10, 12)]
    x0, x1, y0, y1 = -.5 + RING, .5 - RING, -HD / 2 + RING, HD / 2 - RING
    xs = [x0] + [x for x in xs if x0 + .012 < x < x1 - .012] + [x1]
    ys = [y0] + [y for y in ys if y0 + .008 < y < y1 - .008] + [y1]
    nx, ny = len(xs) - 1, len(ys) - 1
    used = np.zeros((ny, nx), bool)
    blocks = []
    order = [(j, i) for j in range(ny) for i in range(nx)]
    for (j, i) in sorted(order, key=lambda q: rng.random() + .0 * q[0]):
        if used[j, i]:
            continue
        w, h = rng.choice([1, 2, 2, 3, 3, 4]), rng.choice([2, 3, 3, 4, 5, 6])
        while w > 1 and (i + w > nx or used[j, i:i + w].any()):
            w -= 1
        while h > 1 and (j + h > ny or used[j:j + h, i:i + w].any()):
            h -= 1
        used[j:j + h, i:i + w] = True
        blocks.append((xs[i], ys[j], xs[i + w], ys[j + h], w * h))
    blocks.sort(key=lambda b: -b[4])
    n = len(blocks)
    kinds = []
    for k, b in enumerate(blocks):
        u = rng.random()
        kinds.append("cache" if b[4] >= 9 and u < .55 or b[4] >= 4 and u < .42 else "data" if u < .25 and b[4] < 9 else "analog" if u > .86 and b[4] < 5 else "logic")
    analog = [k for k in range(n) if kinds[k] == "analog"]
    sign = max(analog, key=lambda k: min(blocks[k][2] - blocks[k][0], blocks[k][3] - blocks[k][1]))      # the block that carries the three squares
    print("analog blocks", len(analog), "squares on the one at", [round(float(v), 3) for v in blocks[sign][:4]])
    # film thickness 0..1 = 90..560 nm. The families of one layer share a colour
    fam = {"cache": [.53, .57, .345, .55], "logic": [.375, .40, .42, .60], "data": [.55, .38], "analog": [.33, .58]}
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def smooth(shape, cell, seed):
        r = np.random.default_rng(seed)
        a = r.random((int(shape[0] / cell) + 3, int(shape[1] / cell) + 3)).astype(np.float32)
        u, v = np.arange(shape[0]) / cell, np.arange(shape[1]) / cell
        i, j = u.astype(int), v.astype(int)
        fu, fv = u - i, v - j
        fu, fv = (fu * fu * (3 - 2 * fu))[:, None].astype(np.float32), (fv * fv * (3 - 2 * fv))[None].astype(np.float32)
        return (a[i][:, j] * (1 - fu) + a[i + 1][:, j] * fu) * (1 - fv) + (a[i][:, j + 1] * (1 - fu) + a[i + 1][:, j + 1] * fu) * fv

    def telegraph(r, h, w, step, p):
        """rows of cells: short runs of one value"""
        a = r.random((h, w)).astype(np.float32)
        keep = r.random((h, w)) < p
        keep[:, 0] = True
        idx = np.maximum.accumulate(np.where(keep, np.arange(w)[None], 0), 1)
        a = np.take_along_axis(a, idx, 1)
        return np.repeat(a, step, 0)

    for k, ((bx0, by0, bx1, by1, area), kind) in enumerate(zip(blocks, kinds)):
        r = np.random.default_rng(1000 + k)
        gap = int(r.integers(5, 11))
        a, b, c, d = px(bx0) + gap, py(by0) + gap, px(bx1) - gap, py(by1) - gap
        h, w = d - b, c - a
        if h < 8 or w < 8:
            continue
        s = np.s_[b:d, a:c]
        t = r.choice(fam[kind]) + r.normal() * .02
        if kind == "cache":
            bw, bh = int(r.integers(58, 120)), int(r.integers(34, 74))
            mx, my = max(1, round(w / bw)), max(1, round(h / bh))
            gx, gy = np.linspace(0, w, mx + 1).astype(int), np.linspace(0, h, my + 1).astype(int)
            film[s], metal[s], high[s] = t - .16, .35, .2
            pp, aa = r.uniform(.25, .8), r.choice([0, .5])
            for u in range(mx):
                for v in range(my):
                    q = np.s_[b + gy[v] + 1:b + gy[v + 1] - 1 - (v % 2) * 2, a + gx[u] + 1:a + gx[u + 1] - 1 - (u % 2) * 3]
                    sh = film[q].shape
                    if min(sh) < 4:
                        continue
                    film[q] = t + r.normal() * .005 + .010 * r.random((sh[0], 1)) + .012 * r.random((1, sh[1]))
                    metal[q] = .10 + .05 * r.random((sh[0], 1))
                    high[q] = .5
                    pit[q], ang[q], stg[q] = pp + r.normal() * .008, aa, .9
                    cc = sh[1] // 2
                    film[q][:, cc - 2:cc + 2] = t - .10
                    metal[q][:, cc - 1:cc + 1] = .75
                    metal[q][:4, :] = .3 + .4 * (r.random((1, sh[1])) > .5)
        elif kind == "logic":
            step = 3
            cell = telegraph(r, h // step + 1, w, step, .22)[:h]
            soft = smooth((h, w), 42, 5000 + k) * .6 + smooth((h, w), 13, 6000 + k) * .4
            film[s] = t + .10 * (soft - .5) + .05 * (cell - .5)
            metal[s] = np.clip(.20 + .9 * np.clip(cell - .55, 0, 1) + .5 * (soft - .45), 0, 1)
            high[s] = .3 + .4 * cell
            pit[s], ang[s], stg[s] = r.uniform(.2, .9), .5, .16 + .25 * soft
            for m in range(int(r.integers(1, 5))):                 # small memories lying in the logic
                ww, hh = int(r.integers(14, max(16, min(90, w // 2)))), int(r.integers(10, max(12, min(60, h // 2))))
                if ww + 4 > w or hh + 4 > h:
                    continue
                u, v = int(r.integers(2, w - ww)), int(r.integers(2, h - hh))
                q = np.s_[b + v:b + v + hh, a + u:a + u + ww]
                film[q], metal[q], high[q] = t - .06, .5, .2
                q = np.s_[b + v + 1:b + v + hh - 1, a + u + 1:a + u + ww - 1]
                film[q], metal[q], high[q], stg[q] = t + r.choice([-.045, .04, .055]), .16, .5, .5
        elif kind == "data":
            cols = np.repeat(r.random((1, w // 3 + 1)), 3, 1)[:, :w]
            rows = np.repeat(r.random((h // 9 + 1, 1)), 9, 0)[:h]
            film[s] = t + .09 * (cols - .5) + .06 * (rows - .5)
            metal[s] = .15 + .5 * (cols > .72) + .15 * (rows > .85)
            high[s] = .3 + .4 * cols
            pit[s], ang[s], stg[s] = r.uniform(.3, .8), 0, .5
        else:
            film[s], metal[s], high[s] = t, .1, .4
            if k == sign:                                          # three nested squares, as a coil: on one block only
                m = int(min(h, w) * .8 / 2)
                cy, cx = b + h // 2, a + w // 2
                for f in (1.0, .66, .33):
                    e = int(m * f)
                    film[cy - e:cy + e, cx - e:cx + e], metal[cy - e:cy + e, cx - e:cx + e] = .2, .95
                    e -= max(3, int(m * .09))
                    film[cy - e:cy + e, cx - e:cx + e], metal[cy - e:cy + e, cx - e:cx + e] = t, .1
            else:                                                  # large single parts, each fenced: fingers, plates, rows of equal squares, long tracks
                film[s], metal[s], high[s] = t - .012, .15, .3
                todo, parts = [(b + 5, a + 5, d - 5, c - 5)], []
                while todo:
                    j0, i0, j1, i1 = todo.pop()
                    hh, ww = j1 - j0, i1 - i0
                    if max(hh, ww) > 150 or (max(hh, ww) > 52 and r.random() < .72):
                        f = r.uniform(.28, .72)
                        if ww * r.uniform(.8, 1.25) > hh:
                            m = i0 + int(ww * f)
                            todo += [(j0, i0, j1, m - 2), (j0, m + 3, j1, i1)]
                        else:
                            m = j0 + int(hh * f)
                            todo += [(j0, i0, m - 2, i1), (m + 3, i0, j1, i1)]
                    elif min(hh, ww) > 7:
                        parts.append((j0, i0, j1, i1))
                for j0, i0, j1, i1 in parts:
                    q = np.s_[j0:j1, i0:i1]
                    hh, ww = j1 - j0, i1 - i0
                    film[q], metal[q], high[q] = t - .014, .17, .4              # its fence, faint: strong ones look like confetti from far away
                    q = np.s_[j0 + 2:j1 - 2, i0 + 2:i1 - 2]
                    jj, ii = np.mgrid[0:hh - 4, 0:ww - 4]
                    if ww < hh:
                        jj, ii = ii, jj
                    tone, form = t + r.normal() * .006, r.choice(4, p=[.42, .22, .20, .16])
                    st = int(r.integers(5, 10))
                    if form == 0:                                               # fingers of large transistors
                        on = ii % st < st * .45
                        film[q], metal[q], high[q] = tone + .012 * on, .09 + .10 * on, .35 + .1 * on
                        pit[q], ang[q], stg[q] = r.uniform(.3, .7), 0 if ww >= hh else .5, .35
                    elif form == 1:                                             # a plate over another plate
                        film[q], metal[q], high[q] = tone + .004, .125, .42
                    elif form == 2:                                             # equal small squares
                        on = (ii % (st + 3) > 2) & (jj % (st + 3) > 2)
                        film[q], metal[q], high[q] = tone - .012 * on, .10 + .07 * on, .35 + .1 * on
                    else:                                                       # a long track laid to and fro
                        on = jj % (st - 1) < 2
                        film[q], metal[q], high[q] = tone - .010 * on, .09 + .13 * on, .4
        # a frame of metal round the block
        for q in (np.s_[b - 2:b, a - 2:c + 2], np.s_[d:d + 2, a - 2:c + 2], np.s_[b - 2:d + 2, a - 2:a], np.s_[b - 2:d + 2, c:c + 2]):
            metal[q], film[q], high[q] = .8, .22, .8
    # avenues between the blocks: bundles of lines
    core = np.zeros((H, W), bool)
    core[py(y0):py(y1), px(x0):px(x1)] = True
    free = core & (high == 0)
    lines = (np.repeat(rng.random((1, W // 2 + 1)), 2, 1)[:, :W] * .5 + np.repeat(rng.random((H // 2 + 1, 1)), 2, 0)[:H] * .5).astype(np.float32)
    metal[free], film[free], high[free] = (.25 + .5 * lines)[free], .34, .15
    # broad straps of the top metal, thick and golden
    for a0, horizontal in [(v, True) for v in np.arange(y0 + .012, y1, .0277)] + [(v, False) for v in np.arange(x0 + .02, x1, .0419)]:
        wd = int(rng.integers(9, 17))
        lo, hi = sorted(rng.uniform(0, 1, 2) * .5 + np.array([0, .5]))
        if horizontal:
            q = np.s_[py(a0):py(a0) + wd, px(x0 + (x1 - x0) * lo):px(x0 + (x1 - x0) * hi)]
        else:
            q = np.s_[py(y0 + (y1 - y0) * lo):py(y0 + (y1 - y0) * hi), px(a0):px(a0) + wd]
        metal[q], film[q] = metal[q] * .55 + .30, film[q] * .8 + .05            # broad and faint: narrow bright ones look like scratches
    # border: rails, pads, a line of letters and marks
    ring = ~core
    metal[ring], film[ring], high[ring] = .12, .58, .1
    for o, wd, me in ((.0335, 6, .85), (.0310, 3, .7), (.0065, 3, .9), (.0048, 2, .8)):
        e = int(o * W)
        for q in (np.s_[e:e + wd, e:W - e], np.s_[H - e - wd:H - e, e:W - e], np.s_[e:H - e, e:e + wd], np.s_[e:H - e, W - e - wd:W - e]):
            metal[q], film[q], high[q] = me, .2, .8
    from pads import pads
    for (x, y, sz, big) in pads(HD):
        s = int(sz * W / 2)
        cx, cy = px(x), py(y)
        for e, me, fi, hi in ((s + 5, .25, .7, .3), (s + 2, .5, .4, .7), (s, 1.0, .1, .55)):
            q = np.s_[max(cy - e, 0):cy + e, max(cx - e, 0):cx + e]
            metal[q], film[q], high[q], stg[q] = me, fi, hi, 0
    film += .05 * (xx / W - .5) - .045 * (yy / H - .5) + .02 * (smooth((H, W), 900, 3) - .5)       # polished a little unevenly
    noise = np.random.default_rng(5).random((H, W)).astype(np.float32)
    film += .012 * (noise - .5)
    enc = lambda *c: Image.fromarray((np.stack([np.clip(x, 0, 1) for x in c], -1) * 255 + .5).astype(np.uint8)[::-1])
    enc(film, metal, high).save(OUT + "/die_a.png", compress_level=2)
    enc(pit, ang, stg).save(OUT + "/die_b.png", compress_level=2)
    print("die map", W, H, "blocks", n, "of", {k: kinds.count(k) for k in set(kinds)})


main()
