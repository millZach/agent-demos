"""Old mountain houses: blocks of rubble wall, timber and slate, put together into different shapes.

A model function returns (Geo, shutters). Local frame: z = 0 is the ground, ridge of a block along its x.
Wall frames: x = along the wall (left to right seen from outside), y = up, z = outwards."""
import math

import numpy as np

from village_geo import (Geo, backing, blobs, box, cells, clip, fbm, frame, lash, leaves, noise, plank, planes, pole, rects, rock, rope,
                         rotx, rotz, seeds_rubble, slates, smooth, spline, stones, tube, unit)

SIDES = 'FRBL'
WALL = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])               # columns U, Z, N for a wall that looks to -y


def side(c, s):
    w, d = c['w'], c['d']
    O = {'F': (-w / 2, -d / 2, 0), 'R': (w / 2, -d / 2, 0), 'B': (w / 2, d / 2, 0), 'L': (-w / 2, d / 2, 0)}[s]
    return O, rotz({'F': 0, 'R': 90, 'B': 180, 'L': 270}[s]) @ WALL, (w if s in 'FB' else d)


# ---- openings -------------------------------------------------------------------------------------
def window(g, shut, holes, o, mat, rng):
    u, z, w, h = o[1:5]
    k = dict(D=.33, lintel='wood', cur=.6, bars=(2, 3), shut=True, jamb=True, inner='lime')
    k.update(o[5] if len(o) > 5 else {})
    x0, x1, y0, y1, D = u - w / 2, u + w / 2, z, z + h, k['D']
    holes['cut'].append((x0, y0, x1, y1))
    H = holes['stone']
    H.append((x0, y0, x1, y1))
    e = .05
    for x, s in ((x0, 1), (x1, -1)):                                 # reveals, splayed a little
        P = [(x, y0, e), (x, y1, e), (x + s * .025, y1, -D), (x + s * .025, y0, -D)]
        g.add(P, np.arange(4)[::s], k['inner'], rnd=.5)
    g.add([(x0, y1, e), (x1, y1, e), (x1, y1 - .02, -D), (x0, y1 - .02, -D)], np.arange(4), k['inner'], rnd=.5)
    g.add([(x0, y0, e), (x1, y0, e), (x1, y0 + .03, -D), (x0, y0 + .03, -D)], np.arange(4)[::-1], k['inner'], rnd=.5)
    # sill, lintel, jamb stones
    rock(g, (u, y0 - .035, .01), (w + rng.uniform(.18, .34), .075, .30), 'quoin', r=.25, amp=.10)
    H.append((x0 - .10, y0 - .08, x1 + .10, y0))
    if k['lintel'] == 'wood':
        plank(g, (x0 - rng.uniform(.14, .26), y1 + .085, -.06), (x1 + rng.uniform(.14, .26), y1 + .085, -.06), .16, .20, (0, 0, 1), 'beam', .008, .3, .02)
        H.append((x0 - .2, y1, x1 + .2, y1 + .17))
    elif k['lintel'] == 'stone':
        rock(g, (u, y1 + .10, -.08), (w + .46, .20, .26), 'quoin', r=.12, amp=.07)
        H.append((x0 - .23, y1, x1 + .23, y1 + .20))
    if k['jamb']:
        for s, x in ((-1, x0), (1, x1)):
            y, n = y0, 0
            while y < y1 - .08:
                hh = min(rng.uniform(.2, .36), y1 - y)
                if y1 - y - hh < .1:
                    hh = y1 - y
                ww = rng.uniform(.15, .2) if n % 2 else rng.uniform(.27, .38)
                rock(g, (x + s * ww / 2, y + hh / 2, -.08), (ww, hh - .014, .25), 'quoin', r=.14, amp=.08)
                H.append((min(x, x + s * ww), y, max(x, x + s * ww), y + hh))
                y += hh
                n += 1
    # frame and glass
    zf = -D + .09
    fr = .055
    for a, b in (((x0, y0 + fr / 2 + .02, zf), (x1, y0 + fr / 2 + .02, zf)), ((x0, y1 - fr / 2 - .01, zf), (x1, y1 - fr / 2 - .01, zf)), ((x0 + fr / 2 + .01, y0, zf), (x0 + fr / 2 + .01, y1, zf)), ((x1 - fr / 2 - .01, y0, zf), (x1 - fr / 2 - .01, y1, zf))):
        plank(g, a, b, fr, .06, (0, 0, 1), 'frame', .002, .6, .005)
    nx, ny = k['bars']
    if nx > 1:
        plank(g, (u, y0, zf + .012), (u, y1, zf + .012), .07, .05, (0, 0, 1), 'frame', .002, .6, .006)
    xs = np.linspace(x0 + fr, x1 - fr, nx + 1)
    ys = np.linspace(y0 + fr, y1 - fr, ny + 1)
    for y in ys[1:-1]:
        plank(g, (x0 + .03, y, zf + .004), (x1 - .03, y, zf + .004), .026, .03, (0, 0, 1), 'frame', .001, .8, .004)
    for i in range(nx):
        for j in range(ny):                                          # every pane sits a little differently in its putty
            a, b, c, d = xs[i], ys[j], xs[i + 1], ys[j + 1]
            t = rng.normal(0, .012, 2)
            P = np.array([(a, b), (c, b), (c, d), (a, d)])
            m = P.mean(0)
            g.add(np.column_stack([P, zf - .006 + (P - m) @ t]), np.arange(4), 'pane')
    # the dark room
    q, dd = .35, 1.5
    X0, X1, Y0, Y1, Z0, Z1 = x0 - q, x1 + q, y0 - .4, y1 + .25, -D, -D - dd
    C = np.array([(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1), (X0, Y1, Z1)])
    g.add(C, np.array([(4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2)]), 'room')
    if rng.random() < k['cur']:                                      # curtain: two sides or a short one across
        kind = rng.integers(0, 3)
        parts = [(x0, x0 + w * .3, y0, y1), (x1 - w * .3, x1, y0, y1)] if kind == 0 else [(x0, x1, y0, y0 + h * .5)] if kind == 1 else [(x0, x0 + w * .42, y0, y1)]
        for a, b, c, d in parts:
            n = max(6, int((b - a) / .03))
            X = np.linspace(a, b, n + 1)
            Z = zf - .10 + .018 * np.sin(np.arange(n + 1) * 2.1 + rng.uniform(0, 6)) + rng.normal(0, .003, n + 1)
            P = np.concatenate([np.stack([X, np.full(n + 1, c), Z * 1.0], 1), np.stack([X, np.full(n + 1, d), Z], 1)])
            i = np.arange(n)
            g.add(P, np.stack([i, i + 1, i + n + 2, i + n + 1], 1), 'curtain', smooth=True)
    if k['shut']:
        for s, x in ((1, x0 - .012), (-1, x1 + .012)):
            shut.append(dict(at=g.out([(x, y0 + .01, .062)])[0], base=g.stack[-1][0].copy(), side=s, w=w / 2 + .008, h=h - .02, open=float(rng.uniform(158, 174) if rng.random() < .86 else rng.uniform(70, 130))))


def door(g, shut, holes, o, mat, rng):
    u, w, h = o[1:4]
    k = dict(D=.24, lintel='stone', mat='door', step=True, two=False, z=0., jamb=True, light=False)
    k.update(o[4] if len(o) > 4 else {})
    z0 = k['z']
    x0, x1, y0, y1, D = u - w / 2, u + w / 2, z0, z0 + h, k['D']
    holes['cut'].append((x0, y0 - (.5 if z0 == 0 else 0), x1, y1))
    H = holes['stone']
    H.append((x0, y0 - .5, x1, y1) if z0 == 0 else (x0, y0, x1, y1))
    for x, s in ((x0, 1), (x1, -1)):
        g.add([(x, y0 - .1, .05), (x, y1, .05), (x, y1, -D - .1), (x, y0 - .1, -D - .1)], np.arange(4)[::s], 'mortar', rnd=.5)
    g.add([(x0, y1, .05), (x1, y1, .05), (x1, y1, -D - .1), (x0, y1, -D - .1)], np.arange(4), 'mortar', rnd=.5)
    g.add([(x0, y0 - .1, -D - .09), (x1, y0 - .1, -D - .09), (x1, y1, -D - .09), (x0, y1, -D - .09)], np.arange(4), 'soot')
    if k['lintel'] == 'stone':
        rock(g, (u, y1 + .13, -.08), (w + .56, .26, .30), 'quoin', r=.12, amp=.06)
        H.append((x0 - .28, y1, x1 + .28, y1 + .26))
    else:
        plank(g, (x0 - .3, y1 + .11, -.06), (x1 + .3, y1 + .11, -.06), .22, .24, (0, 0, 1), 'beam', .012, .3, .025)
        H.append((x0 - .3, y1, x1 + .3, y1 + .22))
    if k['jamb']:
        for s, x in ((-1, x0), (1, x1)):
            y, n = y0, 0
            while y < y1 - .1:
                hh = min(rng.uniform(.3, .5), y1 - y)
                if y1 - y - hh < .14:
                    hh = y1 - y
                ww = rng.uniform(.18, .24) if n % 2 else rng.uniform(.32, .46)
                rock(g, (x + s * ww / 2, y + hh / 2, -.08), (ww, hh - .014, .27), 'quoin', r=.12, amp=.07)
                H.append((min(x, x + s * ww), y, max(x, x + s * ww), y + hh))
                y += hh
                n += 1
    zf = -D
    for a, b in (((x0 + .05, y0, zf), (x0 + .05, y1, zf)), ((x1 - .05, y0, zf), (x1 - .05, y1, zf)), ((x0, y1 - .05, zf), (x1, y1 - .05, zf))):
        plank(g, a, b, .10, .09, (0, 0, 1), 'beam', .003, .5, .008)
    a, b, top = x0 + .1, x1 - .1, y1 - .1
    if k['light']:                                                   # small window over the door
        top = y1 - .42
        plank(g, (a, top + .03, zf), (b, top + .03, zf), .07, .08, (0, 0, 1), 'beam')
        g.add([(a, top + .06, zf), (b, top + .06, zf), (b, y1 - .1, zf - .006), (a, y1 - .1, zf - .006)], np.arange(4), 'pane')
    x = a
    while x < b - .02:
        q = min(rng.uniform(.13, .21), b - x)
        if b - x - q < .06:
            q = b - x
        plank(g, (x + q / 2, y0 + .015 + rng.uniform(0, .012), zf - .02), (x + q / 2, top, zf - .02), q - .006, .035, (0, 0, 1), k['mat'], .002, .6, .005)
        x += q
    for y in (y0 + .28, top - .25):                                  # strap hinges
        for s in ((1, -1) if k['two'] else (1,)):
            xa = a if s > 0 else b
            Lh = (b - a) * (.36 if k['two'] else .72)
            box(g, (xa + s * Lh / 2, y, zf + .004), (Lh, .045, .008), 'iron', chamfer=.002)
            for t in np.linspace(.08, .92, 5):
                box(g, (xa + s * Lh * t, y, zf + .010), (.018, .018, .008), 'nail', chamfer=.004)
    xk = (a + b) / 2 + .06 if k['two'] else b - .09
    box(g, (xk, y0 + 1.0, zf + .006), (.05, .16, .012), 'iron', chamfer=.003)
    tube(g, [(xk, y0 + 1.05, zf + .01), (xk, y0 + 1.05, zf + .06), (xk - .09, y0 + 1.05, zf + .065)], .008, 6, 'iron')
    if k['step'] and z0 == 0:
        rock(g, (u, .035, .12), (w + rng.uniform(.1, .5), .14, .62), 'quoin', r=.2, amp=.08, rnd=rng.uniform(.1, .5))


def gap(g, shut, holes, o, mat, rng):
    prof = o[5]
    """Open doorway into a dark attic with a real floor. o = (kind, u, height, width, floor). The leaf is its own object."""
    u, h, w, z = o[1:5]
    x0, x1, y0, y1, D = u - w / 2, u + w / 2, z, z + h, .24
    holes['cut'].append((x0, y0, x1, y1))
    H = holes['stone']
    H.append((x0, y0 - .02, x1, y1))
    for x, s in ((x0, 1), (x1, -1)):
        g.add([(x, y0, .05), (x, y1, .05), (x, y1, -D - .2), (x, y0, -D - .2)], np.arange(4)[::s], 'mortar', rnd=.5)
        plank(g, (x + s * .035, y0 - .02, -.17), (x + s * .035, y1, -.17), .075, .12, (0, 0, 1), 'beam', .003, .3, .01)
        y, n = y0 - .1, 0
        while y < y1 - .1:
            hh = min(rng.uniform(.26, .42), y1 - y)
            ww = rng.uniform(.16, .22) if n % 2 else rng.uniform(.30, .42)
            rock(g, (x - s * ww / 2, y + hh / 2, -.08), (ww, hh - .014, .27), 'quoin', r=.12, amp=.07)
            H.append((min(x, x - s * ww), y, max(x, x - s * ww), y + hh))
            y += hh
            n += 1
    plank(g, (x0 - .24, y1 + .085, -.07), (x1 + .24, y1 + .085, -.07), .17, .24, (0, 0, 1), 'beam', .008, .2, .02)
    H.append((x0 - .24, y1, x1 + .24, y1 + .17))
    plank(g, (x0 + .04, y1 - .03, -.17), (x1 - .04, y1 - .03, -.17), .06, .11, (0, 0, 1), 'beam', .003, .3, .008)
    plank(g, (x0 - .02, y0 - .02, -.10), (x1 + .02, y0 - .02, -.10), .06, .30, (0, 0, 1), 'silver', .004, .2, .012)     # worn threshold
    Z0, Z1 = -.44, -4.2                                               # the attic: inner outline of the gable, pushed back
    X0, X1 = min(p[0] for p in prof), max(p[0] for p in prof)
    n = len(prof)
    C = np.array([(a, b, zz) for zz in (Z0, Z1) for a, b in prof])
    i = np.arange(n)
    j = (i + 1) % n
    g.add(C, [np.stack([i, i + n, j + n, j], 1), (i + n)[None]], 'room')
    q = X0
    while q < X1 - .05:
        b = rng.uniform(.18, .26)
        plank(g, (q + b / 2, y0 - .02, -.22), (q + b / 2, y0 - .02, Z1), b - .008, .03, (0, 1, 0), 'door', .003, .5, .004)
        q += b


def hatch(g, shut, holes, o, mat, rng):
    """Dark hay opening with straw and a pulley beam."""
    u, z, w, h = o[1:5]
    x0, x1, y0, y1 = u - w / 2, u + w / 2, z, z + h
    holes['cut'].append((x0, y0, x1, y1))
    holes['stone'].append((x0, y0, x1, y1))
    C = np.array([(x0, y0, .02), (x1, y0, .02), (x1, y1, .02), (x0, y1, .02), (x0, y0, -1.4), (x1, y0, -1.4), (x1, y1, -1.4), (x0, y1, -1.4)])
    g.add(C, np.array([(4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2)]), 'soot')
    for a, b in (((x0 - .05, y0 - .06, .03), (x1 + .05, y0 - .06, .03)), ((x0 - .05, y1 + .06, .03), (x1 + .05, y1 + .06, .03)), ((x0 - .05, y0, .03), (x0 - .05, y1, .03)), ((x1 + .05, y0, .03), (x1 + .05, y1, .03))):
        plank(g, a, b, .12, .10, (0, 0, 1), 'beam', .006)
    n = 260
    P = np.column_stack([rng.uniform(x0 + .03, x1 - .03, n), y0 + rng.random(n) ** 1.6 * h * .55, rng.uniform(-.6, .05, n)])
    straws(g, P, .22, .4)


def straws(g, P, L=.25, down=.5, mat='straw', r=.0035):
    rng = g.rng
    n = len(P)
    d = rng.normal(0, 1, (n, 3))
    d[:, 1] -= down
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, rng.normal(0, 1, (n, 3)))
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    L = L * rng.uniform(.5, 1.3, (n, 1))
    Q = np.stack([P - s * r, P + s * r, P + d * L + s * r, P + d * L - s * r], 1).reshape(-1, 3)
    g.add(Q, np.arange(4 * n).reshape(-1, 4), mat, uv=np.zeros((4 * n, 2)), rnd=rng.random(n))


# ---- walls ----------------------------------------------------------------------------------------
def outline_of(c, s):
    w, d, h = c['w'], c['d'], c['h']
    t = math.tan(math.radians(c['pitch']))
    r = d / 2 * t
    kind = c['roof']
    b = -.35 if c['z0'] <= 0 else 0.
    if s in 'FB':
        top = h + (d * t if kind == 'shed' and s == 'B' else 0)
        return [(0, b), (w, b), (w, top), (0, top)]
    if kind == 'gable':
        return [(0, b), (d, b), (d, h), (d / 2, h + r), (0, h)]
    if kind == 'halfhip':
        f = c['hip']
        return [(0, b), (d, b), (d, h), (d / 2 + d / 2 * f, h + r * (1 - f)), (d / 2 - d / 2 * f, h + r * (1 - f)), (0, h)]
    if kind == 'shed':
        return [(0, b), (d, b), (d, h + d * t), (0, h)] if s == 'R' else [(0, b), (d, b), (d, h), (0, h + d * t)]
    return [(0, b), (d, b), (d, h), (0, h)]


def cut_out(outline, y0=None, y1=None):
    q = list(outline)
    if y0 is not None:
        q = clip(q, 0, -1, -y0)
    if y1 is not None:
        q = clip(q, 0, 1, y1)
    return q


def boards(g, outline, holes, h=.03, mat='board', width=(.14, .27), lay='v'):
    """Upright boards with gaps, cut round the openings."""
    rng = g.rng
    P = planes(outline)
    x, x1 = min(p[0] for p in outline), max(p[0] for p in outline)
    while x < x1 - .02:
        w = min(rng.uniform(*width), x1 - x)
        m = x + w / 2
        q = clip(clip(list(outline), 1, 0, x + w), -1, 0, -x)
        if len(q) > 2:
            lo = max(min(p[1] for p in q), 0)
            hi = max(p[1] for p in q) - .02
            cuts = sorted([(b, d) for a, b, c, d in holes if a < m < c])
            z = lo - rng.uniform(0, .05)
            for b, d in cuts + [(hi, hi)]:
                if min(b, hi) - z > .08:
                    plank(g, (m, z, h + rng.uniform(-.006, .008)), (m, min(b, hi), h + rng.uniform(-.006, .008)), w - rng.uniform(.004, .012), .026, (0, 0, 1), mat, .004, .5, .004)
                z = max(z, d)
        x += w


def plaster(g, outline, holes, amount, seed, mat='lime', step=.07, h=.048, keepoff=0., W=0.):
    """Lime render that has come off in places. Returns the mask function used to leave out hidden stones."""
    off = np.array([seed * 7.3, seed * 3.1])

    def mask(P):
        n = fbm(P + off, .55, seed, 5, .55) + .25 * noise(P + off, 5., seed + 3)
        n = n + (amount - .5) * 1.9 - .34 * smooth(P[:, 1], 1.0, .1)
        if keepoff:
            n = n - 1.2 * smooth(np.minimum(P[:, 0], W - P[:, 0]) + .12 * noise(P + off, 2.4, seed + 9), keepoff, keepoff * .7)
        for a, b, c, d in holes:                                     # render breaks first round the openings
            e = np.maximum(np.maximum(a - P[:, 0], P[:, 0] - c), np.maximum(b - P[:, 1], P[:, 1] - d))
            n = n - .12 * smooth(e, .25, .02)
        return n
    X, Y = [p[0] for p in outline], [p[1] for p in outline]
    nx, ny = int((max(X) - min(X)) / step) + 1, int((max(Y) - min(Y)) / step) + 1
    x, y = np.linspace(min(X), max(X), nx + 1), np.linspace(min(Y), max(Y), ny + 1)
    A, B = np.meshgrid(x, y, indexing='ij')
    P = np.stack([A.ravel(), B.ravel()], 1)
    m = mask(P)
    z = -.05 + (h + .05) * smooth(m, .0, .09) + .010 * noise(P, 1.7, seed + 5) + .004 * noise(P, 7., seed + 6)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1], 1)
    ok = (m[F] > -.03).any(1)
    c = P[F].mean(1)
    for nx_, ny_, d in planes(outline):
        ok &= c @ np.array([nx_, ny_]) < d + .02
    for a, b, cc, d in holes:
        ok &= ~((c[:, 0] > a) & (c[:, 0] < cc) & (c[:, 1] > b) & (c[:, 1] < d))
    F = F[ok]
    u, inv = np.unique(F, return_inverse=True)
    g.add(np.column_stack([P[u], z[u]]), inv.reshape(-1, 4), mat, uv=P[u] + off, rnd=.5, smooth=True)
    return mask


def wall_stone(g, c, outline, holes, seed):
    rng = g.rng
    if len(outline) < 3:
        return
    mask = None
    W = max(p[0] for p in outline)
    if c['plaster'] > 0:
        mask = plaster(g, outline, holes['cut'], c['plaster'], seed, keepoff=.45 if c['quoins'] else 0, W=W)
    backing(g, outline, holes['cut'], 'mortar', -.004)
    lo = (min(p[0] for p in outline), max(-.15, min(p[1] for p in outline)))
    hi = (W, max(p[1] for p in outline))
    S = seeds_rubble(rng, lo, hi, c['size'] * COARSE)
    keep = mask(S) < .22 if mask else None
    q = cells(rng, S, cut_out(outline, lo[1]), holes['stone'], c['aniso'], c['gap'], keep=keep)
    stones(g, q, c['wall'], c['rise'], tilt=.055, rough=.007, fine=c['lod'], cut=(.06, .24), lim=.036)


# ---- a block ----------------------------------------------------------------------------------------
DEF = dict(x=0, y=0, rot=0, z0=0., roof='gable', pitch=37, ov=.30, og=.17, sag=.10, lod=0, ivy={}, wall='stone', size=.25, aniso=2.15, gap=.013, rise=(.006, .038), plaster=0., quoins=True,
           up=None, open={}, skip='', slate='slate', hip=.35, rafters=.72, moss=1., gutter=None, chim=(), ridge=True, boards='board', weights=0, lean=0., clump=0)


def block(g, shut, **kw):
    c = dict(DEF)
    c.update(kw)
    rng = g.rng
    seed = int(rng.integers(1, 9999))
    with g.at((c['x'], c['y'], c['z0']), rotz(c['rot'])):
        H, OUT = {}, {}
        for s in SIDES:
            H[s] = dict(cut=[], stone=[])
            OUT[s] = outline_of(c, s)
        for s in SIDES:
            O, R, W = side(c, s)
            with g.at(O, R):
                for o in c['open'].get(s, ()):
                    {'win': window, 'door': door, 'hatch': hatch, 'gap': gap}[o[0]](g, shut, H[s], o, c['wall'], rng)
        up = c['up']
        if c['quoins'] and c['wall']:                               # corner stones, long and short by turns
            for a, b in (('F', 'R'), ('R', 'B'), ('B', 'L'), ('L', 'F')):
                if a in c['skip'] and b in c['skip']:
                    continue
                Oa, Ra, Wa = side(c, a)
                zt = min(max(p[1] for p in OUT[a] if p[0] > Wa - .01), max(p[1] for p in OUT[b] if p[0] < .01))
                zt = min(zt, up) if up is not None else zt
                z, n = -.12, int(rng.integers(0, 2))
                while z < zt - .12:
                    hh = min(rng.uniform(.2, .38), zt - z)
                    la, lb = (rng.uniform(.44, .66), rng.uniform(.24, .34)) if n % 2 else (rng.uniform(.24, .34), rng.uniform(.44, .66))
                    H[a]['stone'].append((Wa - la, z, Wa + .2, z + hh))
                    H[b]['stone'].append((-.2, z, lb, z + hh))
                    p = .035 + rng.uniform(-.008, .012)
                    with g.at(Oa, Ra):
                        rock(g, (Wa - la / 2 + p / 2, z + hh / 2, -lb / 2 + p / 2), (la + p, hh - .016, lb + p), 'quoin', r=.10, amp=.055, R=rotz(rng.normal(0, 1.2)))
                    z += hh
                    n += 1
        for i, s in enumerate(SIDES):
            if s in c['skip']:
                continue
            O, R, W = side(c, s)
            with g.at(O, R):
                if c['wall']:
                    wall_stone(g, c, cut_out(OUT[s], None, up), H[s], seed + i)
                if up is not None:
                    q = cut_out(OUT[s], up)
                    if len(q) > 2 and max(p[1] for p in q) - up > .05:
                        backing(g, q, H[s]['cut'], 'soot', -.02)
                        boards(g, q, H[s]['cut'], mat=c['boards'])
                        plank(g, (-.04, up, .035), (W + .04, up, .035), .16, .13, (0, 0, 1), 'beam', .01, .4, .012)
                        for x in (0., W):
                            top = max(p[1] for p in q if abs(p[0] - x) < .02) if any(abs(p[0] - x) < .02 for p in q) else up
                            if top > up + .1:
                                plank(g, (x, up, .02), (x, top - .03, .02), .15, .15, (0, 0, 1), 'beam', .008, .5, .012)
        for s, iv in c['ivy'].items():
            O, R, W = side(c, s)
            u0, wi, hi, n = iv
            pl, cut = planes(cut_out(OUT[s], .0)), [(a - .06, b - .1, cc + .06, d + .12) for a, b, cc, d in H[s]['cut']]
            with g.at(O, R), g.at((u0, 0, .02)):
                def inside(C, u0=u0, pl=pl, cut=cut):
                    x, y = C[:, 0] + u0, C[:, 1]
                    ok = np.ones(len(C), bool)
                    for nx, ny, d in pl:
                        ok &= nx * x + ny * y < d - .02
                    for a, b, cc, d in cut:
                        ok &= ~((x > a) & (x < cc) & (y > b) & (y < d))
                    return ok
                ivy(g, None, None, None, wi, hi, n, 125, (.055, .12), seed, inside=inside)
        if c['roof'] != 'none':
            roof(g, c, seed)
        for ch in c['chim']:
            chimney(g, *ch)
    return c


def roof(g, c, seed):
    rng = g.rng
    w, d, h, ov, og, p = c['w'], c['d'], c['h'], c['ov'], c['og'], math.radians(c['pitch'])
    t, cs, sn = math.tan(p), math.cos(p), math.sin(p)
    kind = c['roof']
    hw = d / 2 + ov
    ze = h - ov * t
    rise = hw * t if kind != 'shed' else (d + 2 * ov) * t
    W = w + 2 * og
    L = hw / cs

    def bend(P):
        P = P.copy()
        f = np.clip((P[:, 2] - ze) / rise, 0, 1.1)
        P[:, 2] -= c['sag'] * (1 - np.clip(P[:, 0] / (W / 2), -1, 1) ** 2) * (.25 + .75 * f)
        P[:, 2] += (.030 * noise(P[:, :2] + seed, .9, seed) + .022 * noise(P[:, :2] + seed, 2.1, seed + 1)) * np.clip(1.4 - abs(P[:, 0]) / (W / 2), 0, 1)
        return P
    Rf = np.array([[1, 0, 0], [0, cs, -sn], [0, sn, cs]])
    Rb = np.array([[-1, 0, 0], [0, -cs, sn], [0, sn, cs]])
    A, B = (-w / 2 - og, -hw, ze), (w / 2 + og, hw, ze)
    pl = []
    if kind == 'gable':
        q = [(0, 0), (W, 0), (W, L), (0, L)]
        pl = [(A, Rf, q, 1), (B, Rb, q, 1)]
    elif kind == 'shed':
        L = (d + ov + .1) / cs
        q = [(0, 0), (W, 0), (W, L), (0, L)]
        pl = [(A, Rf, q, 1)]
    elif kind in ('hip', 'halfhip'):
        f = 1. if kind == 'hip' else c['hip']
        k = hw * f
        q = [(0, 0), (W, 0)] + ([(W, L * (1 - f))] if f < 1 else []) + [(W - k, L), (k, L)] + ([(0, L * (1 - f))] if f < 1 else [])
        if abs(W - 2 * k) < .05:
            q = [(0, 0), (W, 0), (W / 2, L)]
        zb = ze + hw * t * (1 - f)
        e = [(0, 0), (2 * k, 0), (k, k / cs)]
        Rr = np.array([[0, -cs, sn], [1, 0, 0], [0, sn, cs]])
        Rl = np.array([[0, cs, -sn], [-1, 0, 0], [0, sn, cs]])
        pl = [(A, Rf, q, 1), (B, Rb, q, 1), ((w / 2 + og, -k, zb), Rr, e, f == 1), ((-w / 2 - og, k, zb), Rl, e, f == 1)]
    zr = ze + rise
    with g.bend(bend):
        for O, R, q, eave in pl:
            with g.at(O, R):
                holes = []
                slates(g, q, c['slate'], fmap=None, h0=.012)
                X, Y = max(a[0] for a in q), max(a[1] for a in q)
                if kind in ('gable', 'shed'):                       # sarking boards, seen from below and at the edges
                    y = .02
                    while y < Y - .02:
                        b = min(rng.uniform(.18, .30), Y - y)
                        plank(g, (rng.uniform(0, .03), y + b / 2, -.030), (X - rng.uniform(0, .03), y + b / 2, -.030), b - .008, .024, (0, 0, 1), 'board', .003, .6, .003)
                        y += b
                else:
                    backing(g, q, [], 'board', -.006, step=.6)
                    backing(g, [(a, b) for a, b in q], [], 'board', -.022, step=.6)
                if c['rafters'] and eave:
                    n = max(2, int(X / c['rafters']))
                    for i in range(n + 1):
                        x = .10 + (X - .2) * i / n + rng.normal(0, .02) * (0 < i < n)
                        top = 1.25
                        for a, b in ((x, .03 + rng.uniform(-.01, .05)),):
                            if clipy(q, x) > top:
                                pole(g, (x, b, -.085), (x, top, -.085), rng.uniform(.048, .062), rng.uniform(.055, .066), 8, .01, 'beam', .45)
                if c['gutter'] and eave:
                    gutter(g, (.0, -.045, .0), (X, -.045, .0), c['gutter'], R, rng)
                # moss cushions: more towards the eave and on the shaded side
                n = int(X * Y * 16 * c['moss'])
                P = rng.uniform((0, 0), (X, Y), (n, 2))
                dens = fbm(P + seed, .8, seed + 4, 3) + .35 * (1 - P[:, 1] / Y) + (.12 if R[1, 1] < 0 else 0)
                P = P[dens > .22]
                for a, b, e in planes(q):
                    P = P[P @ np.array([a, b]) < e - .03]
                rr = rng.gamma(2.2, .017, len(P)).clip(.012, .13)
                blobs(g, np.column_stack([P, np.full(len(P), .052)]), np.tile([0, 0, 1.], (len(P), 1)), rr, 'moss', clump=c['clump'])
                for _ in range(c['weights']):
                    x, y = rng.uniform(.3, X - .3), rng.uniform(.1, Y * .8)
                    if clipy(q, x) > y + .3:
                        rock(g, (x, y, .13), (rng.uniform(.2, .38), rng.uniform(.18, .3), rng.uniform(.12, .2)), 'stone', r=.45, amp=.25, R=rotz(rng.uniform(0, 180)))
        # ridge
        if c['ridge'] and kind != 'shed':
            x0, x1 = -W / 2 + .02, W / 2 - .02
            if kind != 'gable':
                x0, x1 = x0 + hw * (1 if kind == 'hip' else c['hip']), x1 - hw * (1 if kind == 'hip' else c['hip'])
            ridge(g, (x0, 0, zr), (x1, 0, zr), c['pitch'], rng)
            if kind != 'gable':
                f = 1 if kind == 'hip' else c['hip']
                zb = ze + hw * t * (1 - f)
                for sx, xx in ((-1, x0), (1, x1)):
                    for sy in (-1, 1):
                        ridge(g, (sx * W / 2, sy * hw * f, zb), (xx, 0, zr), c['pitch'] * .72, rng, .22)
        # purlins out of the gables
        if kind in ('gable', 'halfhip', 'shed'):
            ys = [-d / 2 + .02, -d / 4, 0, d / 4, d / 2 - .02] if kind != 'shed' else [-d / 2 + .05, 0, d / 2 - .1]
            for s in (-1, 1):
                if ('R' if s > 0 else 'L') in c['skip'] or og < .1:
                    continue
                for y in ys:
                    z = (h + (d / 2 - abs(y)) * t if kind != 'shed' else h + (y + d / 2) * t) - .14 / cs - (.06 if y == 0 else 0)
                    if kind == 'halfhip' and abs(y) < d / 2 * c['hip']:
                        continue
                    if z > c['h'] - .4:
                        pole(g, (s * (w / 2 - .25), y, z), (s * (w / 2 + og - rng.uniform(.02, .08)), y, z), rng.uniform(.085, .105), None, 10, 0, 'beam', .3)
            if kind in ('gable', 'halfhip'):                        # barge boards
                for s in (-1, 1):
                    if ('R' if s > 0 else 'L') in c['skip']:
                        continue
                    for sy in (-1, 1):
                        f = 1 if kind == 'gable' else 1 - c['hip']
                        a, b = np.array([s * (W / 2 - .02), sy * hw, ze - .07]), np.array([s * (W / 2 - .02), 0, zr - .07])
                        plank(g, a, a + (b - a) * f, .13, .024, (s, 0, 0), 'board', .006, .5, .004)


def clipy(q, x):
    """Height of a convex outline above its base at x."""
    r = clip(clip(list(q), 1, 0, x + .01), -1, 0, -x + .01)
    return max((p[1] for p in r), default=0)


def ridge(g, a, b, pitch, rng, w=.30):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = np.linalg.norm(d)
    if L < .2:
        return
    d /= L
    sd = unit(np.cross((0, 0, 1), d))
    up = np.cross(d, sd)
    tube(g, [a + d * t - up * .02 for t in np.linspace(0, L, max(2, int(L / .5)))], .07, 8, 'mortar')
    for s, ov in ((1, .0), (-1, .035)):
        t = rng.uniform(-.1, .05)
        while t < L - .05:
            l = rng.uniform(.28, .5)
            R0 = np.stack([d, sd, up], 1)
            R = R0 @ rotx(-s * (pitch - rng.uniform(2, 9))) @ rotz(rng.normal(0, 3))
            w_ = w * rng.uniform(.8, 1.15)
            c = a + d * min(t + l / 2, L - .1) + (R @ np.array([0, s * (w_ / 2 - ov), .028 + ov * .5 + rng.uniform(0, .012)])) + up * .055
            rock(g, c, (l + .05, w_, rng.uniform(.026, .045)), 'slate', R, r=.3, amp=.35, n=3)
            t += l
    n = int(L * 5)
    P = a + d * rng.uniform(0, L, (n, 1)) + sd * rng.normal(0, .12, (n, 1))
    P[:, 2] += .07 - np.abs((P - a) @ sd) * math.tan(math.radians(pitch)) * .9
    blobs(g, P, np.tile(up, (n, 1)), rng.gamma(2.2, .018, n).clip(.015, .1), 'moss')


def gutter(g, a, b, mat, R, rng):
    """Half round gutter under the eave with iron holders. Frame: roof plane, so 'down' is taken from R."""
    dn = R.T @ np.array([0, 0, -1.])
    ot = R.T @ (R @ np.array([0, -1., 0]) * np.array([1, 1, 0]))
    ot /= np.linalg.norm(ot)
    a, b = np.array(a, float) + ot * .05 + dn * .0, np.array(b, float) + ot * .05
    n = max(2, int(np.linalg.norm(b - a) / .5))
    r = .065
    th = np.radians(np.linspace(-90, 90, 9))
    P, k = [], 9
    for rr in (r, r - .006):
        for i in range(n + 1):
            q = a + (b - a) * i / n + dn * (.0 + .03 * i / n + .004 * rng.normal())
            P.append(q + rr * (np.outer(np.sin(th), ot) + np.outer(np.cos(th), dn)))
    P = np.concatenate(P)
    i, j = np.meshgrid(np.arange(n), np.arange(k - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 1)
    m = (n + 1) * k
    rim = np.concatenate([np.stack([np.arange(n) * k + q, (np.arange(n) + 1) * k + q, (np.arange(n) + 1) * k + q + m, np.arange(n) * k + q + m], 1) for q in (0, k - 1)])
    g.add(P, [F, F[:, ::-1] + m, rim], mat, smooth=False)
    for t in np.arange(.3, np.linalg.norm(b - a), .85):
        q = a + unit(b - a) * t + dn * .015
        tube(g, [q - ot * (r + .012) + dn * -.03] + [q + (r + .008) * (math.sin(x) * ot + math.cos(x) * dn) for x in th[1:]] + [q + ot * (r + .008) - dn * .015], .006, 5, 'iron')


def pipe(g, pts, r=.042, mat='zinc'):
    """Rain pipe with sleeves."""
    Q = np.array(pts, float)
    tube(g, spline(Q, 4) if len(Q) > 3 else Q, r, 10, mat)
    for a, b in zip(Q[:-1], Q[1:]):
        L = np.linalg.norm(b - a)
        for t in np.arange(.5, L, 1.1):
            q, d = a + (b - a) * t / L, (b - a) / L
            tube(g, [q - d * .03, q + d * .03], r * 1.16, 10, mat)


def chimney(g, x, y, z0, z1, w=.72, d=.58, cap='slab', mat='quoin'):
    """Stack of rough stones, slab on four feet, soot inside."""
    rng = g.rng
    with g.at((x, y, 0), rotz(rng.normal(0, 2.5))):
        g.tops.append(g.out([(0, 0, z1 + (.40 if cap == 'slab' else .50))])[0])
        box(g, (0, 0, (z0 + z1) / 2), (w - .1, d - .1, z1 - z0), 'mortar')
        z, k = z0, 0
        while z < z1 - .05:
            h = min(rng.uniform(.13, .22), z1 - z)
            t = .19
            lx, ly = (w, d - 2 * t) if k % 2 else (w - 2 * t, d)
            j = lambda: rng.normal(0, .008)
            for s in (-1, 1):
                cut = rng.uniform(-.12, .12)
                for a, b in ((-lx / 2, cut), (cut, lx / 2)):
                    rock(g, ((a + b) / 2 + j(), s * (d - t) / 2 + j(), z + h / 2), (b - a - .012, t, h - .012), mat, r=.16, amp=.10, n=3)
                rock(g, (s * (w - t) / 2 + j(), j(), z + h / 2), (t, ly - .012, h - .012), mat, r=.16, amp=.10, n=3)
            z += h
            k += 1
        rock(g, (0, 0, z1 + .03), (w + .16, d + .16, .07), 'slate', r=.3, amp=.2)
        box(g, (0, 0, z1 + .068), (w * .5, d * .45, .01), 'soot')
        if cap == 'slab':
            for sx in (-1, 1):
                for sy in (-1, 1):
                    rock(g, (sx * (w / 2 - .09), sy * (d / 2 - .09), z1 + .17), (.15, .14, .24), mat, r=.2, amp=.15, n=3)
            rock(g, (rng.normal(0, .02), rng.normal(0, .02), z1 + .32), (w + .22, d + .22, .055), 'slate', R=rotx(rng.normal(0, 1.5)), r=.3, amp=.3)
            rock(g, (rng.normal(0, .1), rng.normal(0, .06), z1 + .40), (.24, .2, .13), 'stone', r=.4, amp=.25)
        else:                                                         # one or two grey clay pots in a bed of mortar
            two = cap == 'pots'
            for s in ((-1, 1) if two else (0,)):
                x_, t = s * w * .24, rng.normal(0, .02, 2)
                hp = rng.uniform(.38, .5)
                tube(g, [(x_, 0, z1 + .02), (x_ + t[0] * .5, t[1] * .5, z1 + hp * .5), (x_ + t[0], t[1], z1 + hp), (x_ + t[0], t[1], z1 + hp + .015), (x_ + t[0], t[1], z1 + hp + .06)], [.135, .115, .108, .135, .13], 14, 'clay')
                tube(g, [(x_ + t[0], t[1], z1 + hp + .058), (x_ + t[0], t[1], z1 + hp + .064)], .10, 12, 'soot')
                tube(g, [(x_, 0, z1 + .04), (x_, 0, z1 + .10), (x_, 0, z1 + .13)], [.23, .19, .13], 10, 'mortar')
        n = 16
        a = rng.uniform(0, 2 * math.pi, n)
        P = np.column_stack([np.cos(a) * (w / 2 + .04), np.sin(a) * (d / 2 + .04), np.full(n, z1 + .07)])
        blobs(g, P, np.tile([0, 0, 1.], (n, 1)), rng.uniform(.02, .06, n), 'moss')


# ---- things on walls --------------------------------------------------------------------------------
def balcony(g, c, s, u0, u1, z, depth=1.0, posts=None, rail='boards'):
    """Wooden gallery on its own beams."""
    rng = g.rng
    O, R, W = side(c, s)
    with g.at((c['x'], c['y'], c['z0']), rotz(c['rot'])), g.at(O, R):
        n = max(2, int((u1 - u0) / 1.1))
        for x in np.linspace(u0 + .12, u1 - .12, n + 1):
            plank(g, (x, z - .12, -.2), (x, z - .12, depth + .1), .12, .15, (0, 1, 0), 'beam', .006, .4, .012)
            plank(g, (x, z - .75, .04), (x, z - .22, depth * .62), .08, .09, (0, 1, 0), 'beam', .004, .4, .008)
        q = .05
        while q < depth + .02:
            w = rng.uniform(.13, .2)
            plank(g, (u0 - rng.uniform(0, .05), z - .025, q + w / 2), (u1 + rng.uniform(0, .05), z - .025, q + w / 2), w - .008, .04, (0, 1, 0), 'deck', .004, .5, .005)
            q += w
        top = posts or z + .98
        for x in np.linspace(u0 + .05, u1 - .05, max(2, int((u1 - u0) / 1.9) + 1)):
            plank(g, (x, z - .22, depth - .05), (x, top, depth - .05), .09, .09, (0, 0, 1), 'beam', .006, .5, .01)
        for y in (z + .10, z + .92):
            plank(g, (u0, y, depth - .05), (u1, y, depth - .05), .07, .055, (0, 0, 1), 'silver', .006, .4, .008)
        x = u0 + .12
        while x < u1 - .08:
            w = rng.uniform(.07, .11)
            plank(g, (x, z + .04, depth), (x, z + .97 + rng.uniform(-.01, .02), depth), w, .02, (0, 0, 1), 'silver', .003, .5, .004)
            x += w + rng.uniform(.035, .06)
        for x in (u0 + .03, u1 - .03):
            for y in (z + .10, z + .92):
                plank(g, (x, y, 0), (x, y, depth - .05), .06, .05, (0, 1, 0), 'silver', .004, .4, .008)
            for q in np.arange(.12, depth - .1, .14):
                plank(g, (x, z + .04, q), (x, z + .96, q), .08, .02, (1, 0, 0), 'silver', .003, .5, .004)


def stair_out(g, c, s, u0, u1, z, depth=.95):
    """Stone stair along the wall, up from u0 to a landing at u1."""
    rng = g.rng
    O, R, W = side(c, s)
    with g.at((c['x'], c['y'], c['z0']), rotz(c['rot'])), g.at(O, R):
        n = int(round(z / .19))
        sg = 1 if u1 > u0 else -1
        tr = .27
        land = 1.15
        for i in range(n):
            h = z * (i + 1) / n
            x = u0 + sg * tr * (i + .5)
            rock(g, (x, h - z / n / 2, depth / 2 + .02), (tr + .05, z / n + .02, depth + .07), 'quoin', r=.16, amp=.06, rnd=rng.uniform(0, 1))
        xe = u0 + sg * tr * n
        rock(g, (xe + sg * land / 2, z - .06, depth / 2 + .03), (land + .08, .13, depth + .1), 'quoin', r=.2, amp=.05)
        a, b = sorted((u0 + sg * .1, xe + sg * land))
        out = [(a, -.2), (b, -.2), (b, z - .12), (xe, z - .12)] if sg > 0 else [(a, -.2), (b, -.2), (xe, z - .12), (a, z - .12)]
        if sg > 0:
            out = [(a, -.2), (b, -.2), (b, z - .13), (xe - tr, z - .13)]
        else:
            out = [(a, -.2), (b, -.2), (xe + tr, z - .13), (a, z - .13)]
        with g.at((0, 0, depth)):
            backing(g, out, [], 'mortar', -.02)
            stones(g, cells(rng, seeds_rubble(rng, (a, -.2), (b, z), .24), out, [], 1.7, .014), 'stone', (.0, .035))
        x = xe + sg * land
        with g.at((x, 0, 0 if sg < 0 else depth), np.stack([(0, 0, sg * -1.), (0, 1, 0), (sg, 0, 0)], 1)):
            out = [(0, -.2), (depth, -.2), (depth, z - .13), (0, z - .13)]
            backing(g, out, [], 'mortar', -.02)
            stones(g, cells(rng, seeds_rubble(rng, (0, -.2), (depth, z), .24), out, [], 1.7, .014), 'stone', (.0, .035))
        ps = [u0 + sg * .2, u0 + sg * tr * n * .5, xe + sg * .1, xe + sg * land - sg * .06]
        hs = [z / n, z * .5, z, z]
        for x, h in zip(ps, hs):
            pole(g, (x, h - .15, depth - .02), (x, h + .95, depth - .02), .032, .028, 8, .01, 'pole', .4)
        for f in (.9, .45):
            for (xa, ha), (xb, hb) in zip(zip(ps[:-1], hs[:-1]), zip(ps[1:], hs[1:])):
                pole(g, (xa, ha + f, depth + .015), (xb, hb + f, depth + .015), .026, .022, 8, .015, 'pole', .4)


def logs(g, W, H, D, r=(.045, .085)):
    """Stack of split firewood; frame: x along, y up, z towards us. Front face at z = 0."""
    rng = g.rng
    y, row = 0., 0
    while y < H:
        x = rng.uniform(0, .05)
        rr = rng.uniform(*r)
        hi = H * (1 - .12 * rng.random())
        while x < W - .04:
            q = rng.uniform(*r)
            n = int(rng.integers(5, 8))
            a = np.sort(np.linspace(0, 2 * math.pi, n, False) + rng.uniform(-.35, .35, n))
            if rng.random() < .55:                                    # split wedge
                a = np.sort(np.concatenate([rng.uniform(0, 6) + np.array([0, .5, 1.0, 1.6])]))
                P2 = np.column_stack([np.cos(a), np.sin(a)]) * q * 1.35
                P2 = np.concatenate([P2, [-P2.mean(0) * .55]])
                P2 -= P2.mean(0)
                n = len(P2)
            else:
                P2 = np.column_stack([np.cos(a), np.sin(a)]) * q
            c = np.array([x + q, y + q * .85 + rng.uniform(-.008, .008)])
            z0, z1 = rng.uniform(-.03, .03), -D * rng.uniform(.93, 1.0)
            P = np.concatenate([np.column_stack([P2 + c, np.full(n, z0)]), np.column_stack([P2 + c, np.full(n, z1)])])
            i = np.arange(n)
            v = rng.random()
            g.add(P, i[None], 'endgrain', rnd=v)
            g.add(P, np.stack([i, i + n, (i + 1) % n + n, (i + 1) % n], 1), 'bark' if rng.random() < .5 else 'pole', rnd=v)
            x += q * 1.92
        y += rr * 1.62
        row += 1
    box(g, (W / 2, H * .42, -D * .55), (W * .96, H * .8, D * .6), 'soot')


def ivy(g, base, up, out, W, H, n=9, dens=105, size=(.045, .10), seed=0, fmap=None, inside=None):
    """Ivy on a wall. Local frame: x along, y up, z out. Stems wander up, leaves crowd round them."""
    rng = g.rng
    C, N = [], []
    for k in range(n):
        x, y = rng.uniform(0, W), 0.
        pts = []
        top = H * rng.uniform(.35, 1.0)
        dx = rng.normal(0, .3)
        while y < top:
            pts.append((x, y))
            dx = dx * .85 + rng.normal(0, .28)
            x += dx * .12
            y += rng.uniform(.06, .16)
        if len(pts) < 4:
            continue
        P = np.array(pts)
        P[:, 0] = np.clip(P[:, 0], .04 + .05 * noise(P, 3., k), W - .04)
        z = .035 + .02 * noise(P + k, 2., k)
        Q = np.column_stack([P, z])
        ok = inside(Q) if inside is not None else np.ones(len(Q), bool)    # stems stay on the wall and out of the windows
        i0 = 0
        for i in range(len(Q) + 1):
            if i == len(Q) or not ok[i]:
                if i - i0 > 2:
                    q = Q[i0:i]
                    tube(g, fmap(q) if fmap else q, np.linspace(.014, .004, len(Q))[i0:i], 5, 'bark')
                i0 = i + 1
        for j in range(int(len(P) * 2.2)):                            # side shoots
            c = P[rng.integers(0, len(P))]
            a = rng.uniform(-.4, 3.5)
            L = rng.gamma(2., .16)
            m = int(dens * L / 6) + 2
            t = rng.random(m) * L
            q = c + np.column_stack([np.cos(a) * t, np.sin(a) * t]) + rng.normal(0, .055, (m, 2))
            C.append(np.column_stack([q, rng.uniform(.04, .13, m)]))
    if not C:
        return
    C = np.concatenate(C)
    C = C[C[:, 1] > .02]
    if inside is not None:
        C = C[inside(C)]
    N = np.column_stack([rng.normal(0, .35, len(C)), rng.normal(.25, .3, len(C)), np.ones(len(C))])
    if fmap:
        e = 1e-3
        A = fmap(C)
        N = (fmap(C + np.array([e, 0, 0])) - A) * N[:, :1] / e + (fmap(C + np.array([0, e, 0])) - A) * N[:, 1:2] / e + (fmap(C + np.array([0, 0, e])) - A) * N[:, 2:] / e
        C = A
    leaves(g, C, N, rng.uniform(*size, len(C)), 'ivy')


def warp(g, amp=.045, seed=0, lean=(0, 0)):
    """Old houses are nowhere straight: one slow deformation for everything."""
    for i, P in enumerate(g.P):
        q = P + seed * 13.7
        z = np.clip(P[:, 2:3] / 4, 0, 1.6)
        d = np.column_stack([noise(q, .33, seed + 1), noise(q, .33, seed + 2), noise(q, .30, seed + 3) * .8]) * amp * np.clip(z + .15, 0, 1)
        P = P + d
        P[:, 0] += P[:, 2] * lean[0]
        P[:, 1] += P[:, 2] * lean[1]
        g.P[i] = P


def warp_pts(p, amp, seed, lean):
    class T:
        pass
    t = T()
    t.P = [np.atleast_2d(np.asarray(p, float))]
    warp(t, amp, seed, lean)
    return t.P[0]


# ================================================================================================
# the models
# ================================================================================================
def W(u, z, w=.82, h=1.08, **k):
    return ('win', u, z, w, h, k)


def m_farm(g, S):
    """The biggest house: two floors, wing-wide kitchen chimney, a pentice over the door."""
    block(g, S, w=10.4, d=6.8, h=4.9, pitch=37, ov=.34, og=.18, sag=.15, size=.25, gutter='zinc', wall='stone', slate='slate_old',
          open={'F': [('door', 4.0, 1.05, 2.0), W(1.6, 1.0, .9, 1.1), W(6.4, 1.0, .9, 1.1), W(8.8, 1.0, .9, 1.1), W(1.6, 3.2, .8, 1.0), W(4.0, 3.2, .8, 1.0), W(6.4, 3.2, .8, 1.0), W(8.8, 3.2, .8, 1.0)],
                'R': [W(2.0, 1.0), W(4.8, 1.0), W(3.4, 5.3, .6, .7, bars=(2, 2))], 'L': [W(3.4, 1.0), W(2.2, 3.2), W(4.6, 3.2)], 'B': [W(2.2, 1.0), W(7.5, 1.0, .6, .7), W(4.4, 3.2), W(8.2, 3.2)]},
          chim=((-4.6, .0, 6.7, 8.9, .95, 1.15, 'pots'), (4.65, .0, 6.7, 8.6, .82, .95, 'pots')), ivy={'L': (3.6, 3.0, 6.4, 15), 'F': (4.8, 1.0, 4.6, 4)})
    pipe(g, [(5.05, -3.72, 4.62), (5.05, -3.66, 4.4), (5.02, -3.47, 4.1), (5.02, -3.47, .85)])
    rng = g.rng
    with g.at((-1.2, -3.4, 0)):                                       # pentice: two brackets and a few slates
        for q in (-.85, .85):
            plank(g, (q, .05, 2.42), (q, -.85, 2.42), .09, .10, (0, 0, 1), 'beam', .004, .3, .01)
            plank(g, (q, .02, 1.85), (q, -.62, 2.36), .07, .08, (0, 0, 1), 'beam', .004, .3, .01)
        with g.at((-1.1, -1.0, 2.42), np.array([[1, 0, 0], [0, .92, -.39], [0, .39, .92]])):
            slates(g, [(0, 0), (2.2, 0), (2.2, 1.12), (0, 1.12)], 'slate', size=(.2, .42), expo=(.22, .2), h0=.012)
            for q in np.arange(.1, 1.1, .2):
                plank(g, (0, q, -.012), (2.2, q, -.012), .19, .022, (0, 0, 1), 'board', .003, .8, .003)


def m_croft(g, S):
    """The plain house of the village: one floor and a loft, a fat chimney on each gable, ivy."""
    block(g, S, w=8.8, d=5.4, h=3.0, pitch=39, sag=.12, size=.25, wall='stone', slate='slate_old', moss=1.25,
          open={'F': [('door', 4.2, .95, 2.0, dict(lintel='stone')), W(1.9, .95, .85, 1.0), W(6.7, .95, .85, 1.0)], 'R': [W(3.6, 1.0, .75, .9), W(2.7, 3.35, .6, .7, bars=(2, 2))], 'L': [W(2.7, 3.35, .6, .7, bars=(2, 2))],
                'B': [W(2.2, 1.0, .7, .8), W(6.2, 1.0, .7, .8)]},
          chim=((-3.85, .0, 4.6, 6.35, .82, .98, 'pots'), (3.85, .0, 4.6, 6.15, .78, .92, 'pots')), ivy={'L': (.1, 4.2, 4.6, 18), 'B': (5.6, 3.0, 2.9, 8)})


def m_long(g, S):
    """Longhouse: dwelling and a lower byre under one line."""
    block(g, S, x=-2.2, w=8.0, d=5.6, h=3.35, pitch=38, sag=.13, size=.25, wall='stone_warm', slate='slate', moss=.9,
          open={'F': [('door', 5.4, .95, 2.0, dict(lintel='wood')), W(1.6, .95, .85, 1.0), W(3.6, .95, .85, 1.0)], 'L': [W(1.8, 1.0, .75, .9), W(2.8, 3.6, .6, .7, bars=(2, 2))], 'R': [], 'B': [W(2.0, 1.0, .7, .8), W(5.6, 1.0, .7, .8)]},
          chim=((-3.4, .0, 5.0, 6.75, .84, 1.0, 'pots'), (3.3, .0, 5.0, 6.6, .8, .8, 'pot')))
    block(g, S, x=4.3, y=.15, w=5.4, d=5.0, h=2.45, pitch=38, sag=.16, size=.27, wall='stone_dark', slate='slate_old', moss=1.6, skip='L', weights=2,
          open={'F': [('door', 2.6, 1.5, 2.0, dict(two=True, lintel='wood')), W(4.5, 1.1, .5, .45, shut=False, bars=(2, 1))], 'R': [('hatch', 2.5, 2.5, 1.0, 1.0)], 'B': [W(2.6, 1.1, .5, .45, shut=False, bars=(2, 1))]}, ivy={'R': (2.4, 2.6, 3.0, 9)})


def m_house(g, S):
    """Upright house of two floors, chimneys on both gables."""
    block(g, S, w=8.2, d=5.8, h=4.75, pitch=38, sag=.10, size=.25, wall='stone', slate='slate', moss=.8, gutter='zinc',
          open={'F': [('door', 4.1, 1.0, 2.0), W(1.7, .95, .85, 1.1), W(6.5, .95, .85, 1.1), W(1.7, 3.1, .8, 1.0), W(4.1, 3.1, .8, 1.0), W(6.5, 3.1, .8, 1.0)], 'R': [W(1.8, 1.0), W(2.9, 5.0, .55, .65, bars=(2, 2))], 'L': [W(3.6, 3.1), W(2.9, 5.0, .55, .65, bars=(2, 2))],
                'B': [W(2.0, 1.0, .7, .9), W(5.2, 3.1), W(6.6, 1.0, .7, .9)]},
          chim=((-3.55, .0, 6.4, 8.3, .82, 1.0, 'pots'), (3.55, .0, 6.4, 8.1, .8, .95, 'pots')), ivy={'R': (2.9, 2.8, 5.6, 14)})


def m_barn(g, S):
    """Long: stone byre below, boarded hay loft above, house at one end."""
    block(g, S, w=12.6, d=6.4, h=4.3, pitch=35, ov=.36, og=.22, sag=.24, up=2.75, size=.27, wall='stone_dark', slate='slate_old', moss=1.5, weights=5,
          open={'F': [('door', 2.4, 1.9, 2.05, dict(two=True, lintel='wood')), W(5.0, 1.15, .6, .55, shut=False, bars=(2, 1)), ('door', 7.0, 1.0, 1.95, dict(lintel='wood')), W(9.4, 1.0, .7, .8), W(11.2, 1.0, .7, .8), ('hatch', 4.6, 3.0, 1.2, 1.0), W(10.2, 3.15, .6, .7, lintel=None, jamb=False)],
                'R': [W(2.0, 1.0, .7, .85), W(4.4, 1.0, .7, .85), W(3.2, 3.2, .7, .85, lintel=None, jamb=False)], 'L': [('hatch', 3.2, 2.9, 1.5, 1.6)], 'B': [W(3.0, 1.2, .5, .5, shut=False), W(8.0, 1.2, .5, .5, shut=False)]},
          chim=((5.7, .0, 5.2, 7.3, .85, 1.0, 'pots'),))


def m_tall(g, S):
    """Narrow three-floor house under a pointed hip roof."""
    block(g, S, w=5.6, d=5.4, h=6.3, pitch=40, roof='gable', ov=.28, og=.16, sag=.05, size=.26, plaster=.0, wall='stone', slate='slate',
          open={'F': [('door', 1.5, .95, 2.0, dict(light=False)), W(3.9, 1.05), W(1.5, 3.1), W(3.9, 3.1), W(2.75, 5.05, .7, .85)], 'R': [W(2.7, 1.1), W(1.6, 3.1), W(3.8, 3.1), W(2.7, 5.05, .7, .85)],
                'B': [W(2.8, 3.1), W(2.8, 5.05, .7, .85)], 'L': [W(1.7, 3.1), W(3.7, 5.05, .7, .85)]}, chim=((2.3, .0, 7.7, 9.7, .75, .95, 'pots'),), ivy={'L': (.2, 3.4, 6.4, 16)})


def m_ell(g, S):
    """Two wings, one lower than the other."""
    block(g, S, w=9.4, d=6.0, h=4.7, pitch=37, sag=.14, size=.25, wall='stone_warm', gutter='zinc',
          open={'F': [('door', 2.1, 1.0, 2.0), W(4.0, 1.0), W(1.2, 3.1), W(3.4, 3.1)], 'L': [W(1.7, 1.0), W(4.2, 1.0), W(3.0, 3.1), W(3.0, 5.0, .5, .6, bars=(1, 2))], 'R': [W(3.0, 1.0), W(3.0, 3.1)], 'B': [W(2.0, 1.0), W(5.0, 3.1), W(7.5, 1.0)]},
          chim=((-4.15, .0, 6.0, 8.1, .84, 1.05, 'pots'), (4.1, 0, 6.0, 7.9, .8, .9, 'pots')))
    block(g, S, x=2.6, y=-4.6, rot=-90, w=4.6, d=4.2, h=3.0, pitch=40, sag=.08, size=.25, wall='stone_warm', skip='L',
          open={'R': [W(2.1, 1.0), W(2.1, 3.1, .6, .7, bars=(1, 2))], 'F': [('door', 3.0, .95, 2.0, dict(lintel='wood'))], 'B': [W(2.2, 1.0)]})


def m_halfhip(g, S):
    """Plastered, half-hipped, with an outside stair."""
    c = block(g, S, w=8.2, d=6.4, h=4.9, pitch=39, roof='gable', ov=.32, og=.18, sag=.12, plaster=.0, wall='stone_warm', slate='slate_old',
              open={'F': [('door', 1.4, 1.0, 2.0, dict(lintel='wood')), W(4.0, 1.0), W(6.6, 1.0), ('door', 6.95, .95, 1.95, dict(z=2.62, step=False)), W(4.6, 3.2), W(1.9, 3.2)],
                    'R': [W(1.9, 1.0), W(4.9, 1.0), W(1.9, 3.2), W(4.9, 3.2), W(3.2, 5.3, .6, .7)], 'L': [W(3.2, 1.0), W(2.0, 3.2), W(4.6, 3.2), W(3.2, 5.3, .6, .7)], 'B': [W(2.0, 3.2), W(6.0, 3.2)]},
              chim=((-1.6, .9, 6.6, 8.9, .85, .8, 'pots'),))
    stair_out(g, c, 'F', 2.55, 6.4, 2.6)


def m_cottage(g, S):
    """One floor, deep roof, lean-to for wood."""
    c = block(g, S, w=7.0, d=5.4, h=2.55, pitch=42, sag=.15, size=.26, wall='stone', slate='slate_old', moss=1.6, ov=.4,
              open={'F': [('door', 3.4, .95, 2.0, dict(lintel='wood')), W(1.5, .95, .75, .85), W(5.5, .95, .75, .85)], 'R': [W(2.7, 2.9, .65, .75)], 'L': [W(1.6, .95, .7, .8), W(2.7, 2.9, .6, .7)], 'B': [W(4.0, 1.0, .6, .7)]},
              chim=((-3.0, .0, 4.0, 5.9, .85, 1.0, 'pots'),), ivy={'F': (4.6, 2.3, 2.5, 7)})
    lean_to(g, 3.5, 0, 2.3, 4.6, 2.3, 1.75)


def lean_to(g, x, y, w, d, hi, lo, wood=True, mat='slate_old', rot=0):
    """Open shed against a wall that looks to +x at x: posts, a small roof, firewood inside."""
    rng = g.rng
    with g.at((x, y, 0), rotz(rot)):
        ys = np.linspace(-d / 2 + .12, d / 2 - .12, max(2, int(d / 1.9) + 1))
        for q in ys:
            pole(g, (w - .12, q, -.15), (w - .12, q, lo - .05), .062, .055, 9, .015, 'pole')
            pole(g, (.0, q, hi - .06), (w + .22, q, lo - .06 - .22 * (hi - lo) / w), .05, .045, 8, .012, 'pole')
        pole(g, (w - .12, -d / 2 - .15, lo - .13), (w - .12, d / 2 + .15, lo - .13), .055, .05, 9, .01, 'pole')
        a = math.atan2(hi - lo, w)
        L = math.hypot(hi - lo, w) + .30
        ca, sa = math.cos(a), math.sin(a)
        with g.at((w + .24 * ca, -d / 2 - .2, lo - .24 * sa + .02), np.array([[0, -ca, sa], [1, 0, 0], [0, sa, ca]])):
            q = [(0, 0), (d + .4, 0), (d + .4, L - .02), (0, L - .02)]
            slates(g, q, mat, h0=.012)
            y_ = .02
            while y_ < L - .05:
                b = min(rng.uniform(.16, .26), L - y_)
                plank(g, (0, y_ + b / 2, -.012), (d + .4, y_ + b / 2, -.012), b - .012, .022, (0, 0, 1), 'board', .004, .8, .003)
                y_ += b
            n = int(d * L * 14)
            P = rng.uniform((0, 0), (d + .4, L), (n, 2))
            P = P[fbm(P + x, .9, 3, 3) > -.02]
            blobs(g, np.column_stack([P, np.full(len(P), .05)]), np.tile([0, 0, 1.], (len(P), 1)), rng.gamma(2.2, .017, len(P)).clip(.012, .12), 'moss')
        if wood:
            with g.at((w - .28, -d / 2 + .25, .06), np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]])):
                logs(g, d - .5, lo - .35, .5)


def m_stable(g, S):
    """Small timber-topped stable with a wide door in the gable."""
    c = block(g, S, w=7.4, d=6.0, h=3.5, pitch=39, ov=.40, og=.55, sag=.18, up=2.2, size=.27, wall='stone_dark', slate='slate_old', moss=1.3, weights=3,
              open={'R': [('door', 3.0, 2.0, 2.05, dict(two=True, lintel='wood', jamb=True)), ('hatch', 3.0, 3.2, 1.2, 1.3)], 'F': [W(1.8, 1.0, .55, .5, shut=False, bars=(2, 1)), W(5.2, 1.0, .55, .5, shut=False, bars=(2, 1))], 'B': [W(3.6, 1.0, .55, .5, shut=False)], 'L': [W(3.0, 2.9, .6, .7, lintel=None, jamb=False)]})
    plank(g, (3.4, 0, 5.05), (4.75, 0, 5.05), .14, .16, (0, 0, 1), 'beam')
    tube(g, [(4.62, 0, 4.95), (4.62, 0, 4.7)], .008, 6, 'iron')


def m_twin(g, S):
    """Two houses that lean on each other, ridges at different heights."""
    block(g, S, x=-3.1, w=6.0, d=6.6, h=5.0, pitch=36, sag=.12, og=.12, size=.27, plaster=.0, gutter='zinc',
          open={'F': [('door', 1.5, .95, 2.0), W(3.6, 1.0), W(1.5, 3.25), W(3.6, 3.25)], 'L': [W(2.0, 1.0), W(4.6, 3.2), W(3.3, 5.5, .6, .7, bars=(1, 2))], 'B': [W(1.6, 1.0), W(4.0, 3.2)]}, chim=((-2.5, .0, 6.2, 8.2, .8, 1.0, 'pots'),))
    block(g, S, x=2.75, y=.35, w=5.8, d=6.0, h=3.9, pitch=39, sag=.14, og=.3, size=.26, wall='stone_warm', skip='L', slate='slate_old',
          open={'F': [('door', 3.9, .95, 2.0, dict(lintel='wood')), W(1.7, 1.0), W(1.7, 2.75, .7, .8), W(3.9, 2.75, .7, .8)], 'R': [W(1.7, 1.0), W(4.2, 1.0), W(3.0, 3.6, .7, .8)], 'B': [W(1.6, 1.0), W(4.0, 2.8, .7, .8)]}, chim=((2.4, .0, 5.2, 7.2, .8, .95, 'pots'),), ivy={'R': (.2, 2.6, 4.6, 12)})


def m_shed(g, S):
    m_oven(g, S, False)


def m_oven(g, S, dome=True):
    """The village bakehouse: tiny, big chimney, round oven at the back."""
    block(g, S, w=4.6, d=4.0, h=2.4, pitch=40, sag=.07, size=.25, slate='slate_old', wall='stone', moss=1.3,
          open={'F': [('door', 1.6, 1.0, 2.0), W(3.5, 1.05, .6, .6, shut=False)], 'R': [W(2.0, 1.1, .6, .6)]}, chim=((-1.2, .5, 3.3, 5.6, .95, .8),))
    if not dome:
        return
    rng = g.rng
    n, R0 = 0, 1.25
    f = lambda P: np.column_stack([-2.3 - np.cos(P[:, 0] / R0) * (R0 + P[:, 2]) * np.cos(np.clip(P[:, 1] - 1.0, 0, 1.2) / 1.25), .1 + np.sin(P[:, 0] / R0) * (R0 + P[:, 2]) * np.cos(np.clip(P[:, 1] - 1.0, 0, 1.2) / 1.25), np.minimum(P[:, 1], 1.0) + (R0 * .75 + P[:, 2]) * np.sin(np.clip(P[:, 1] - 1.0, 0, 1.2) / 1.25)])
    ww = R0 * 1.62
    out = [(-ww, -.2), (ww, -.2), (ww, 2.2), (-ww, 2.2)]
    backing(g, out, [], 'mortar', -.05, fmap=f, step=.2)
    stones(g, cells(rng, seeds_rubble(rng, (-ww, -.2), (ww, 2.2), .24), out, [], 1.6, .014), 'stone', (.0, .03), base=-.10, fmap=f)


def m_chapel(g, S):
    """Little chapel with an open bell gable."""
    c = block(g, S, w=8.0, d=5.2, h=3.7, pitch=46, sag=.08, size=.27, plaster=.0, wall='stone', og=.14, ov=.28, ivy={'B': (4.6, 3.2, 3.6, 10)},
              open={'R': [('door', 2.6, 1.25, 2.25, dict(two=True)), W(2.6, 3.7, .7, .7, shut=False, bars=(2, 2))], 'F': [W(2.0, 1.4, .55, 1.25, shut=False, bars=(1, 4)), W(5.4, 1.4, .55, 1.25, shut=False, bars=(1, 4))], 'B': [W(2.6, 1.4, .55, 1.25, shut=False, bars=(1, 4))]})
    rng = g.rng
    x = 3.62
    for s in (-1, 1):                                                # two piers, a cap, a small bell
        z = 6.0
        while z < 7.85:
            h = rng.uniform(.2, .3)
            rock(g, (x, s * .52, z + h / 2), (.5, .34, h - .012), 'quoin', r=.12, amp=.07)
            z += h
    rock(g, (x, 0, 8.03), (.58, 1.5, .2), 'quoin', r=.12, amp=.05)
    for s in (-1, 1):
        rock(g, (x, s * .38, 8.33), (.74, .92, .06), 'slate', R=rotx(-s * 38), r=.3, amp=.2)
    box(g, (x, 0, 5.85), (.5, 1.38, .5), 'mortar')
    for k in range(4):
        rock(g, (x, (k - 1.5) * .36, 5.95), (.54, .34, .2), 'quoin', r=.14, amp=.08)
    prof = [(0, .03), (.05, .10), (.12, .15), (.26, .175), (.36, .20), (.42, .245), (.43, .22)]
    tube(g, [(x, 0, 7.72 - z) for z, r in prof], [r for z, r in prof], 18, 'iron')
    plank(g, (x, -.4, 7.74), (x, .4, 7.74), .1, .1, (0, 0, 1), 'beam')


def m_dormer(g, S):
    """Broad farmhouse with a roof window and a porch on posts."""
    c = block(g, S, w=8.6, d=7.6, h=3.6, pitch=43, ov=.55, og=.45, sag=.17, size=.25, wall='stone', plaster=.0, gutter='zinc',
              open={'F': [('door', 4.3, 1.05, 2.0), W(1.7, 1.0), W(6.9, 1.0)], 'R': [W(2.2, 1.0), W(5.4, 1.0), W(2.6, 3.7), W(5.0, 3.7)], 'L': [W(3.8, 1.0), W(3.8, 3.8)], 'B': [W(2.0, 1.0), W(6.4, 1.0)]},
              chim=((-3.75, .0, 6.0, 8.1, .9, 1.1, 'pots'), (3.75, .0, 6.0, 7.9, .8, .95, 'pots')), ivy={'L': (.2, 3.0, 5.4, 14)})
    block(g, S, x=1.9, y=-2.2, rot=-90, z0=4.0, w=2.6, d=1.9, h=1.35, pitch=40, sag=.03, ov=.22, og=.22, up=0., wall=None, quoins=False, skip='L', rafters=0, moss=.6,
          open={'R': [W(.95, .32, .85, .85, lintel=None, jamb=False, inner='frame')]})
    lean = dict(x=0, y=0)
    with g.at((0, -3.8, 0), rotz(-90)):                              # porch
        rng = g.rng
        for q in (-1.15, 1.15):
            plank(g, (1.55, q, 0), (1.55, q, 2.25), .13, .13, (1, 0, 0), 'beam', .008, .4, .012)
            plank(g, (1.55, q * .98, 1.75), (1.55, q * .55, 2.22), .07, .09, (1, 0, 0), 'beam', .004, .4, .008)
        plank(g, (1.55, -1.4, 2.3), (1.55, 1.4, 2.3), .14, .13, (1, 0, 0), 'beam', .006, .4, .012)
        with g.at((1.9, -1.5, 2.24), np.array([[0, -.94, .342], [1, 0, 0], [0, .342, .94]])):
            slates(g, [(0, 0), (3.0, 0), (3.0, 2.0), (0, 2.0)], 'slate', h0=.012)
            for q in np.arange(.08, 2.0, .2):
                plank(g, (0, q, -.012), (3.0, q, -.012), .19, .022, (0, 0, 1), 'board', .003, .8, .003)
        rock(g, (.95, 0, .05), (1.7, 2.6, .16), 'quoin', r=.1, amp=.04)


MODELS = dict(croft=m_croft, long=m_long, house=m_house, farm=m_farm, barn=m_barn, tall=m_tall, ell=m_ell, halfhip=m_halfhip, cottage=m_cottage, stable=m_stable, twin=m_twin, oven=m_oven, shed=m_shed, chapel=m_chapel, dormer=m_dormer)
SEEDS = dict(croft=31, long=32, house=33, farm=11, barn=12, tall=13, ell=14, halfhip=15, cottage=16, stable=17, twin=18, oven=19, shed=22, chapel=20, dormer=21)


COARSE = 1.
FAR = ('barn', 'stable', 'twin', 'halfhip', 'tall', 'ell', 'dormer', 'chapel', 'long')      # never nearer than 20 m to the camera


def make(name):
    """Numbers only: (packed mesh, shutters)."""
    global COARSE
    COARSE = 1.22 if name in FAR else 1.
    g, S = Geo(SEEDS[name]), []
    MODELS[name](g, S)
    sd, rng = SEEDS[name], np.random.default_rng(SEEDS[name] + 100)
    lean = tuple(rng.normal(0, .006, 2))
    warp(g, .05, sd, lean)
    for s in S:
        s['at'] = warp_pts(s['at'], .05, sd, lean)[0]
    return g.pack(), S


def shutter_leaf(w, h, kind, seed):
    """Closed leaf: hinge at the origin, leaf along +x, z up, outside towards -y."""
    g = Geo(seed)
    rng = g.rng
    n = max(2, int(round(w / .13)))
    x = 0.
    ws = rng.uniform(.8, 1.2, n)
    ws = ws / ws.sum() * w
    for q in ws:
        plank(g, (x + q / 2, 0, rng.uniform(0, .008)), (x + q / 2, 0, h - rng.uniform(0, .008)), q - .005, .024, (0, -1, 0), 'painted', .002, .4, .004)
        x += q
    for z in (h * .17, h * .83):                                      # ledges inside, iron straps outside
        plank(g, (.03, .022, z), (w - .02, .022, z), .08, .02, (0, 1, 0), 'painted', .002, .5, .004)
        box(g, (w * .36, -.016, z), (w * .72, .006, .032), 'iron', chamfer=.002)
        tube(g, [(0, -.014, z - .035), (0, -.014, z + .035)], .009, 7, 'iron')
        for t in (.1, .35, .6):
            box(g, (w * t, -.021, z), (.014, .006, .014), 'nail', chamfer=.003)
    if kind:
        plank(g, (.05, .022, h * .2), (w - .04, .022, h * .8), .07, .02, (0, 1, 0), 'painted', .002, .5, .004)
    return g.pack()
