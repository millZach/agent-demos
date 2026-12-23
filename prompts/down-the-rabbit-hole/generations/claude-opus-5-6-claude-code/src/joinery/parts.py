"""Joiner's vocabulary built on jlib: frames, doors, cornices, knobs, hinges, keyholes, tubes, carving designs."""
import math
import numpy as np
from mathutils import Vector, Matrix
import jlib as J
from jlib import board, sweep, lathe, fret, fielded, carve, arc, ogee, bez

FRONT = (0, -1, 0)


def loop(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


# ------------------------------------------------------------ mouldings, s<0 runs into the opening, t=0 is the frame face
def stick(kind, w, dep):
    if kind == 'ovolo':
        a = [(-(.0016 + (w - .0016) * math.sin(math.radians(k))), -.0018 - (dep - .0036) * (1 - math.cos(math.radians(k)))) for k in range(0, 91, 15)]
        return [(.0005, -dep), (.0005, -.0004), (-.0016, -.0004)] + a + [(-w, -dep)]
    if kind == 'ogee':
        return [(.0005, -dep), (.0005, -.0004), (-.0016, -.0004)] + ogee((-.0018, -.0020), (-w, -dep + .0014), 9, False) + [(-w, -dep)]
    if kind == 'bead':
        r = min(w * .28, .004); b = [(-r + r * math.cos(math.radians(k)), -r * .3 + r * math.sin(math.radians(k))) for k in range(0, 181, 22)]
        return [(.0005, -dep), (.0005, -r * .4)] + b + [(-2 * r, -r * 1.1)] + [(-2 * r - (w - 2 * r) * math.sin(math.radians(k)), -r * 1.1 - (dep - r * 1.3) * (1 - math.cos(math.radians(k)))) for k in range(0, 91, 18)] + [(-w, -dep)]
    if kind == 'plain':
        return [(.0005, -dep), (.0005, 0), (-w, -dep * .85), (-w, -dep)]


def bolection(w, h, dep):
    """stands proud of the frame, falls to the panel"""
    a = [(.012, -.0002), (.012, .003)] + [(.012 - .004 + .004 * math.cos(math.radians(k)), .003 + .004 * math.sin(math.radians(k))) for k in range(0, 91, 30)]
    b = ogee((.004, h * .75), (-w * .35, h), 7, False) + arc(-w * .5, h - .003, .0032, 90, 180, 4)
    return a + b + ogee((-w * .5 - .0035, h - .005), (-w, -dep + .001), 8, False) + [(-w, -dep)]


def cornice_prof(p, h, kind=0):
    """projection p, height h; from bottom to top, exterior on +s"""
    if kind == 0:   # astragal, cavetto, fillet, ogee cyma, fillet
        a = [(0, 0), (.004, 0)] + arc(.004, h * .05, h * .05, -90, 90, 6) + [(.003, h * .115)]
        cav = [(.003 + (p * .42) * (1 - math.cos(math.radians(k))), h * .13 + h * .27 * math.sin(math.radians(k))) for k in range(0, 91, 11)]
        o = [(p * .5, h * .40), (p * .5, h * .455)] + ogee((p * .52, h * .47), (p * .97, h * .88), 12, True) + [(p, h * .88), (p, h), (0, h)]
        return a + cav + o
    if kind == 1:   # ovolo, corona, cyma
        a = [(0, 0), (p * .08, 0), (p * .08, h * .08)] + [(p * .10 + p * .22 * math.sin(math.radians(k)), h * .10 + h * .2 * (1 - math.cos(math.radians(k)))) for k in range(0, 91, 11)]
        return a + [(p * .34, h * .31), (p * .60, h * .33), (p * .60, h * .55), (p * .64, h * .56)] + ogee((p * .65, h * .58), (p * .97, h * .90), 12, True) + [(p, h * .90), (p, h), (0, h)]
    if kind == 2:   # small: cavetto and bead
        return [(0, 0), (.002, 0)] + [(.002 + (p - .008) * (1 - math.cos(math.radians(k))), .002 + (h * .6) * math.sin(math.radians(k))) for k in range(0, 91, 11)] + [(p - .004, h * .62)] + arc(p - h * .16, h * .82, h * .16, -80, 80, 6) + [(p - .006, h), (0, h)]


def base_prof(p, h):  # plinth with ogee top
    return [(0, 0), (p, 0), (p, h * .66), (p * .92, h * .67)] + arc(p * .92 - h * .045, h * .72, h * .045, -80, 80, 5) + ogee((p * .75, h * .775), (.002, h), 9, True) + [(0, h)]


def three(p, w, d, z, P, mat, y0=0., closedback=False, **k):
    """moulding round front and both returns of a body w wide and d deep"""
    sweep(p, [(-w / 2, y0, z), (-w / 2, -d, z), (w / 2, -d, z), (w / 2, y0, z)], P, mat, (0, 0, 1), **k)


def front(p, x0, x1, y, z, P, mat, **k): sweep(p, [(x0, y, z), (x1, y, z)], P, mat, (0, 0, 1), **k)


# ------------------------------------------------------------ frames and panels
def frame(p, x0, x1, z0, z1, y, t, sw, rails, mat, pmat, st=('ovolo', .012, .010), field=.045, rise=.006, muntins=(), pan='field', wob=0., peg=True, bv=.0012):
    """frame and panel. y = front face, t = thickness, sw = stile width, rails = [(z0,z1),...] bottom to top.
    muntins = [(row, x0, x1)]. Returns openings [(x0,x1,z0,z1)]"""
    g = .0002
    board(p, x0, x0 + sw, y, y + t, z0, z1, 'z', mat, bv, wob=wob); board(p, x1 - sw, x1, y, y + t, z0, z1, 'z', mat, bv, wob=wob)
    for a, b in rails: board(p, x0 + sw + g, x1 - sw - g, y + .0003, y + t, a, b, 'x', mat, bv * .5, wob=wob)
    ops = []
    for i in range(len(rails) - 1):
        a, b = rails[i][1], rails[i + 1][0]; ms = [(m[1], m[2]) for m in muntins if m[0] == i]; xs = [x0 + sw] + [v for m in ms for v in m] + [x1 - sw]
        for m in ms: board(p, m[0], m[1], y + .0004, y + t, a + g, b - g, 'z', mat, bv * .5, wob=wob)
        for k in range(0, len(xs), 2): ops.append((xs[k], xs[k + 1], a, b))
    k, w, dep = st
    for o in ops:
        if pan is None: continue
        P = bolection(w, .008, dep) if k == 'bolection' else stick(k, w, dep)
        sweep(p, loop(*o, y), P, mat, FRONT, closed=True, caps=False)
        q = w - .0012
        if pan == 'field': fielded(p, o[0] + q, o[1] - q, o[2] + q, o[3] - q, y + dep, pmat, field, min(rise, dep - .001) if k != 'bolection' else rise)
        elif pan == 'flat': fielded(p, o[0] + q, o[1] - q, o[2] + q, o[3] - q, y + dep, pmat, flat=1)
    if peg:
        for a, b in rails:
            for x in (x0 + sw * .55, x1 - sw * .55):
                for z in ((a + b) / 2,) if b - a < .06 else (a + (b - a) * .27, b - (b - a) * .27):
                    pegdot(p, x + J.R.uniform(-.002, .002), y, z, .0032, mat)
    return ops


def pegdot(p, x, y, z, r, mat):
    lathe(p, [(0, .0), (r, 0), (r, .0008), (r * .7, .0013), (0, .0015)], mat, (x, y + .0002, z), FRONT, 8, e=.0002)


def back(p, x0, x1, z0, z1, y, t, mat, n, vert=True, gap=.0012):
    """boarded back of random widths with open joints"""
    a, b = (x0, x1) if vert else (z0, z1)
    c = [a] + sorted(a + (b - a) * (i + J.R.uniform(-.18, .18)) / n for i in range(1, n)) + [b]
    for i in range(n):
        yo = J.R.uniform(0, .0012)
        if vert: board(p, c[i] + gap / 2, c[i + 1] - gap / 2, y + yo, y + t, z0, z1, 'z', mat, .001, step=.12)
        else: board(p, x0, x1, y + yo, y + t, c[i] + gap / 2, c[i + 1] - gap / 2, 'x', mat, .001, step=.12)
    st = J.R.getstate()  # hidden tongue across each joint: no light through, and the random sequence is left as it was
    for q in c[1:-1]:
        if vert: board(p, q - .005, q + .005, y + .4 * t, y + .7 * t, z0 + .001, z1 - .001, 'z', mat, .0003, step=9, bid=J.newbid())
        else: board(p, x0 + .001, x1 - .001, y + .4 * t, y + .7 * t, q - .005, q + .005, 'x', mat, .0003, step=9, bid=J.newbid())
    J.R.setstate(st)


# ------------------------------------------------------------ ironmongery and turned bits
def tube(p, pts, r, mat, seg=8, taper=None, caps=True):
    pts = [Vector(q) for q in pts]; n = len(pts); V = []; N = []; F = []; UV = []; E = []
    T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    u = T[0].orthogonal().normalized(); ln = 0
    for i in range(n):
        u = (u - T[i] * u.dot(T[i])).normalized(); v = T[i].cross(u); rr = r * (taper[i] if taper else 1)
        if i: ln += (pts[i] - pts[i - 1]).length
        for k in range(seg + 1):
            a = 6.28318 * k / seg; d = u * math.cos(a) + v * math.sin(a); V.append(pts[i] + d * rr); N.append(d)
    m = seg + 1
    for i in range(n - 1):
        for k in range(seg):
            f = (i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k); F.append(f)
            for q in f: UV.append((q // m * .01, (q % m) * .002)); E.append((J.FAR,) * 4)
    if caps:
        for i, s in ((0, -1), (n - 1, 1)):
            o = len(V); d = T[i] * s; V.append(pts[i] + d * r * .35 * (taper[i] if taper else 1)); N.append(d)
            for k in range(seg):
                f = (o, i * m + k, i * m + k + 1) if s > 0 else (o, i * m + k + 1, i * m + k); F.append(f)
                for q in f: UV.append((0, 0)); E.append((J.FAR,) * 4)
    F, UV, E = J.orient(V, N, F, UV, E)
    p.add(V, N, F, UV, E, mat)


def knob(p, x, y, z, r, mat='knob', style=0, seg=20):
    P = {0: [(0, 0), (r * .62, 0), (r * .62, r * .12), (r * .40, r * .28), (r * .36, r * .55), (r * .55, r * .75), (r * .92, r * .98), (r, r * 1.22), (r * .93, r * 1.48), (r * .66, r * 1.66), (r * .3, r * 1.74), (0, r * 1.76)],
         1: [(0, 0), (r * .8, 0), (r * .8, r * .10), (r * .3, r * .2), (r * .27, r * .7), (r * .45, r * .85), (r * .85, r * 1.05), (r, r * 1.35), (r * .85, r * 1.7), (r * .4, r * 1.92), (0, r * 1.96)],
         2: [(0, 0), (r * .5, 0), (r * .45, r * .5), (r * .9, r * .62), (r, r * .75), (r, r * .9), (r * .8, r * 1.0), (r * .75, r * .96), (r * .3, r * 1.02), (0, r * 1.05)]}[style]
    lathe(p, P, mat, (x, y, z), FRONT, seg)


def keyhole(r=.0032, l=.010):
    a = [(r * math.cos(math.radians(k)), r * math.sin(math.radians(k))) for k in range(-55, 236, 24)]
    return a + [(-r * .62, -l), (r * .62, -l)]


def escutcheon(p, x, y, z, mat='brass', kind=0, s=1.):
    if kind == 0:  # shield
        o = [(0, .021)] + bez((.004, .018), (.013, .020), (.014, .010), (.0125, .003), 6) + bez((.0125, .003), (.012, -.008), (.006, -.015), (0, -.022), 7)
        o = o + [(-a, b) for a, b in o[::-1][1:-1]]
    elif kind == 1:  # oval
        o = [(.0105 * math.cos(k * .3927), .018 * math.sin(k * .3927) - .002) for k in range(16)]
    else:  # pierced rococo-like outline with cusps
        o = []
        for k in range(48):
            a = k * 6.28318 / 48; r = 1 + .16 * math.cos(6 * a) + .06 * math.cos(12 * a); o.append((.013 * r * math.cos(a), .022 * r * math.sin(a) - .002))
    o = [(a * s, b * s) for a, b in o]; h = [(a * s, b * s) for a, b in keyhole()]
    fret(p, o, .0012, mat, [h], (x, y - .0012, z), grid=0, bv=.0004, back=False)
    fret(p, [(a * 1.25, b * 1.15) for a, b in h], .0003, 'black', [], (x, y - .0003, z), grid=0, bv=.0001, back=False)
    for k in (1, -1): lathe(p, [(0, 0), (.0016, 0), (.0013, .0007), (0, .0011)], mat, (x, y - .0012, z + k * .0165 * s - .001), FRONT, 7, e=.0002)


def butt(p, x, y, z, h, mat='brass', r=.0042):
    """hinge knuckle at a hinge line"""
    n = 5; g = h / n
    for i in range(n): lathe(p, [(0, .0002), (r * .85, .0002), (r, .0006), (r, g - .0006), (r * .85, g - .0002), (0, g - .0002)], mat, (x, y, z - h / 2 + i * g), (0, 0, 1), 9, e=.0002)
    for s in (-1, 1): lathe(p, [(0, 0), (r * .9, 0), (r * .9, .001), (r * .5, .002), (r * .55, .0035), (0, .005)], mat, (x, y, z + s * h / 2), (0, 0, s), 9, e=.0002)


def straphinge(p, x, y, z, L, mat='iron', s=1, h=.028):
    """hand-forged strap with a spear end. x = hinge line, runs along s"""
    o = [(0, -h / 2), (L * .72, -h * .30), (L * .78, -h * .26), (L * .86, -h * .52), (L, 0), (L * .86, h * .52), (L * .78, h * .26), (L * .72, h * .30), (0, h / 2)]
    fret(p, [(a * s, b + .0006 * math.sin(a * 60)) for a, b in o], .0026, mat, [], (x, y - .0026, z), grid=0, bv=.0008, back=False)
    for f in (.12, .38, .64): lathe(p, [(0, 0), (.0042, 0), (.0038, .0012), (.002, .0022), (0, .0025)], mat, (x + s * L * f, y - .0026, z + J.R.uniform(-.001, .001)), FRONT, 8, e=.0003)
    butt(p, x, y - .003, z, h * 1.25, mat, .005)


def cup(p, x, y, z, w=.042, hgt=.030, out=.024, mat='brass'):
    """cup pull: quarter shell with a flat flange"""
    A, Bn = 16, 7
    for sc, sg in ((1, 1), (.91, -1)):
        V = []; N = []; F = []; UV = []; E = []
        for i in range(A + 1):
            a = math.pi * i / A
            for j in range(Bn + 1):
                b = math.pi / 2 * j / Bn; q = (w * math.cos(a), -out * math.sin(a) * math.cos(b), hgt * math.sin(a) * math.sin(b))
                V.append((x + q[0] * sc, y + q[1] * sc, z + q[2] * sc)); n = Vector((q[0] / w ** 2, q[1] / out ** 2, q[2] / hgt ** 2)) * sg
                N.append(n if n.length > 0 else Vector((1, 0, 0)))
        for i in range(A):
            for j in range(Bn):
                f = (i * (Bn + 1) + j, (i + 1) * (Bn + 1) + j, (i + 1) * (Bn + 1) + j + 1, i * (Bn + 1) + j + 1); F.append(f)
                for k in f: UV.append((k * .001, 0)); E.append((0 if j == 0 and k % (Bn + 1) == 0 else .02, J.FAR, J.FAR, J.FAR))
        F, UV, E = J.orient(V, N, F, UV, E); p.add(V, N, F, UV, E, mat)
    # rolled lip along the opening and the flange
    tube(p, [(x + w * .955 * math.cos(math.pi * i / 16), y - out * .955 * math.sin(math.pi * i / 16), z) for i in range(17)], .0013, mat, 6)
    fl = [((w + .006) * math.cos(math.pi * i / 18), -.0 + (hgt + .006) * math.sin(math.pi * i / 18)) for i in range(19)]
    fret(p, fl, .0012, mat, [], (x, y - .0012, z), grid=0, bv=.0004, back=False)
    for s in (-1, 1): lathe(p, [(0, 0), (.0024, 0), (.002, .001), (0, .0015)], mat, (x + s * (w + .0018), y - .0012, z + .004), FRONT, 7, e=.0002)


def bail(p, x, y, z, w=.034, mat='brass', plate=True):
    """swan-neck drop handle with two roses"""
    for s in (-1, 1):
        lathe(p, [(0, 0), (.011, 0), (.011, .001), (.0085, .0026), (.0045, .0032), (.0042, .008), (.0052, .0095), (.0045, .012), (0, .0135)], mat, (x + s * w, y, z), FRONT, 14, e=.0003)
    pts = []
    for i in range(25):
        a = i / 24; u = (a * 2 - 1); d = .026 * (1 - abs(u) ** 2.6) + .0035 * math.sin(abs(u) * 6.28)
        pts.append((x + w * u, y - .008 - .006 * (1 - abs(u) ** 3), z - d))
    tube(p, pts, .0027, mat, 8, [.8 + .75 * math.exp(-((i - 12) / 3.2) ** 2) for i in range(25)])


def nail(p, x, y, z, r=.0035, mat='iron', axis=FRONT):
    lathe(p, [(0, 0), (r, 0), (r * .85, r * .22), (0, r * .4)], mat, (x, y, z), axis, 7, e=.0002)


def dovetails(p, x, y0, y1, z0, z1, mat): pass


# ------------------------------------------------------------ carving designs. distance fields in metres, positive inside
def grid(w, h, res=.0012):
    nx = int(round(w / res)) + 1; ny = int(round(h / res)) + 1
    return np.meshgrid(np.linspace(0, w, nx), np.linspace(0, h, ny))


def circ(X, Z, cx, cz, r): return r - np.hypot(X - cx, Z - cz)
def ring(X, Z, cx, cz, r, w): return w / 2 - np.abs(np.hypot(X - cx, Z - cz) - r)
def box(X, Z, x0, x1, z0, z1): return np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z))


def stroke(X, Z, pts, ws):
    """tapering band along a polyline"""
    pts = np.asarray(pts, float); ws = np.broadcast_to(np.asarray(ws, float), (len(pts),)); D = np.full(X.shape, -1.)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = b - a; L = max(d @ d, 1e-12); m = max(ws[i], ws[i + 1]) / 2 + .008
        x0, x1 = min(a[0], b[0]) - m, max(a[0], b[0]) + m; z0, z1 = min(a[1], b[1]) - m, max(a[1], b[1]) + m
        i0, i1 = np.searchsorted(X[0], [x0, x1]); j0, j1 = np.searchsorted(Z[:, 0], [z0, z1])
        if i0 >= i1 or j0 >= j1: continue
        x = X[j0:j1, i0:i1]; z = Z[j0:j1, i0:i1]; t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / L, 0, 1)
        q = (ws[i] + (ws[i + 1] - ws[i]) * t) / 2 - np.hypot(x - a[0] - d[0] * t, z - a[1] - d[1] * t)
        D[j0:j1, i0:i1] = np.maximum(D[j0:j1, i0:i1], q)
    return D


def rnd(D, soft): t = np.clip(D / soft, 0, 1); return np.sqrt(1 - (1 - t) ** 2)


def spiral(cx, cz, r0, r1, a0, turns, n=40):
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + turns * 6.28318 * i / n), cz + (r0 + (r1 - r0) * i / n) * math.sin(a0 + turns * 6.28318 * i / n)) for i in range(n + 1)]


def leaf(X, Z, a, ang, L, w, bend=0., vein=.0022):
    """gouge-cut leaf: raised body with a central vein; returns relief 0..1"""
    n = 12; pts = []; x, z = a; an = ang
    for i in range(n + 1): pts.append((x, z)); x += L / n * math.cos(an); z += L / n * math.sin(an); an += bend / n
    ws = [w * (math.sin(math.pi * min(1, (i / n) * .92 + .08)) ** .75) for i in range(n + 1)]
    D = stroke(X, Z, pts, ws); v = stroke(X, Z, pts[:-2], [vein * (1 - .6 * i / n) for i in range(n - 1)])
    return rnd(D, w * .30) - .55 * rnd(v, vein * .5) * (D > 0)


def ground(X, Z, amp=.0004):
    """punched ground between the carving"""
    s = .0042; i = np.floor(X / s + .5 * (np.floor(Z / s) % 2)); return amp * np.sin(X / s * 6.283 + 3 * np.sin(Z * 90)) * np.sin(Z / s * 6.283 + 2 * np.sin(X * 80))


def handcut(H, X, Z, a=.0004):
    r = J.R.random() * 6
    return H + a * (np.sin(X * 61 + r) * np.sin(Z * 47 + r * 2) + .5 * np.sin(X * 143 + 1.7 * r) * np.sin(Z * 121))


def lunettes(w, h, n, dep=.005):
    X, Z = grid(w, h); H = np.zeros_like(X); cw = w / n
    for k in range(n):
        cx = (k + .5) * cw + J.R.uniform(-.0015, .0015); r = min(cw * .47, h * .86); cz = h * .05
        H = np.maximum(H, rnd(ring(X, Z, cx, cz, r, .008), .003)); H = np.maximum(H, .9 * rnd(ring(X, Z, cx, cz, r - .0135, .0055), .0026))
        ri = r - .022
        for a in np.linspace(12, 168, 7): H = np.maximum(H, leaf(X, Z, (cx + ri * .20 * math.cos(math.radians(a)), cz + ri * .20 * math.sin(math.radians(a))), math.radians(a), ri * .82, ri * .30))
        H = np.maximum(H, rnd(circ(X, Z, cx, cz, ri * .22), .004)); c2 = (k + 1) * cw
        if k < n - 1:
            for a in (55, 90, 125): H = np.maximum(H, leaf(X, Z, (c2, h * .42), math.radians(a), h * .46, .016, (90 - a) * -.01))
            H = np.maximum(H, leaf(X, Z, (c2, h * .4), math.radians(-90), h * .34, .012))
    b = rnd(np.minimum(Z, h - Z) * -1 + .005, .002); H = np.maximum(H, b)
    H = H * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def guilloche(w, h, n, dep=.0045):
    X, Z = grid(w, h); cw = w / n; A = np.full(X.shape, 0.); z0 = h / 2; am = h * .30; bw = h * .17
    xs = np.linspace(-cw, w + cw, 40 * (n + 2)); f1 = [(x, z0 + am * math.sin(math.pi * x / cw)) for x in xs]; f2 = [(x, z0 - am * math.sin(math.pi * x / cw)) for x in xs]
    d1, d2 = stroke(X, Z, f1, bw), stroke(X, Z, f2, bw); over = np.floor(X / cw + .5) % 2 == 0
    top = lambda d: rnd(d, .0026) - .45 * rnd(bw * .16 - np.abs(d - bw / 2 + 0) + .0, .0014) * (d > 0)
    a, b = top(d1), top(d2); H = np.where(over, np.where(d1 > -.0014, a, b), np.where(d2 > -.0014, b, a)); H = np.maximum(H, 0)
    for k in range(n):
        cx = (k + .5) * cw; r = am * .55
        for a in range(8): H = np.maximum(H, .95 * leaf(X, Z, (cx + r * .15 * math.cos(a * .785), z0 + r * .15 * math.sin(a * .785)), a * .785, r * .85, r * .52, 0, .0015))
        H = np.maximum(H, rnd(circ(X, Z, cx, z0, r * .24), .003))
    e = rnd(.0045 - np.minimum(Z, h - Z), .002); H = np.maximum(H, e); H = H * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def sscroll(w, h, dep=.006):
    """tall panel with one big S scroll, leafy ends and berries (after a chest of 1630 to 1700)"""
    X, Z = grid(w, h); H = np.zeros_like(X); r = w * .27; c1 = (w * .56, h - r - w * .10); c2 = (w * .44, r + w * .10)
    up = spiral(*c1, r * .16, r, math.radians(200), 1.75, 60); p1 = up[-1]; dn = spiral(*c2, r * .16, r, math.radians(20), 1.75, 60); p2 = dn[-1]
    t1 = np.array(up[-1]) - np.array(up[-2]); t1 /= np.linalg.norm(t1); t2 = np.array(dn[-1]) - np.array(dn[-2]); t2 /= np.linalg.norm(t2); L = np.linalg.norm(np.array(p1) - np.array(p2)) * .45
    mid = bez(p1, tuple(np.array(p1) + t1 * L), tuple(np.array(p2) + t2 * L), p2, 30); path = up + mid[1:] + dn[::-1][1:]
    n = len(path); ws = [w * (.045 + .045 * math.sin(math.pi * i / (n - 1))) for i in range(n)]; D = stroke(X, Z, path, ws)
    H = rnd(D, .0045); cut = stroke(X, Z, path, [v * .30 for v in ws]); H -= .5 * rnd(cut, .002)
    for c, s in ((c1, 1), (c2, -1)):
        for a in range(7):
            q = math.radians(a * 51 + 20 * s); H = np.maximum(H, leaf(X, Z, (c[0] + r * 1.12 * math.cos(q), c[1] + r * 1.12 * math.sin(q)), q + s * .7, w * .17, w * .075, s * .9))
        H = np.maximum(H, rnd(circ(X, Z, *c, r * .24), .006))
    for (x, z, a, b) in ((.12, .5, 80, 1.4), (.88, .5, 260, 1.4), (.14, .78, 120, -1.2), (.86, .22, 300, -1.2), (.12, .30, 200, 1.), (.88, .70, 20, 1.), (.5, .04, 90, 0), (.5, .96, 270, 0)):
        H = np.maximum(H, leaf(X, Z, (x * w, z * h), math.radians(a), w * .24, w * .085, b))
    for k in range(16):
        x, z = J.R.uniform(.08, .92) * w, J.R.uniform(.05, .95) * h; i, j = int(z / h * (X.shape[0] - 1)), int(x / w * (X.shape[1] - 1))
        if D[max(0, i - 6):i + 6, max(0, j - 6):j + 6].max() < -.0 and H[max(0, i - 7):i + 7, max(0, j - 7):j + 7].max() < .05: H = np.maximum(H, rnd(circ(X, Z, x, z, .006), .005))
    H = np.clip(H, 0, 1) * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def arcade(w, h, dep=.007):
    """panel with a round arch on pillars and a flowering stem (after a chest of about 1650)"""
    X, Z = grid(w, h); H = np.zeros_like(X); cx = w / 2; pw = w * .15; spring = h * .60; r = w / 2 - pw * .45
    for x in (pw * .62, w - pw * .62):
        H = np.maximum(H, rnd(box(X, Z, x - pw * .42, x + pw * .42, h * .07, spring), .003))
        for q in (-.2, 0, .2): H -= .5 * rnd(stroke(X, Z, [(x + q * pw, h * .11), (x + q * pw, spring - .03)], pw * .12), .002) * (H > .5)
        for z, t in ((h * .045, .012), (spring - .004, .014), (h * .085, .006)): H = np.maximum(H, 1.12 * rnd(box(X, Z, x - pw * .56, x + pw * .56, z - t / 2, z + t / 2), .003))
    up = Z > spring + .002
    arch = np.maximum(rnd(ring(X, Z, cx, spring, r - .006, .010), .003), .95 * rnd(ring(X, Z, cx, spring, r * .66, .007), .003)) * up
    for a in np.linspace(9, 171, 11): arch = np.maximum(arch, leaf(X, Z, (cx + r * .71 * math.cos(math.radians(a)), spring + r * .71 * math.sin(math.radians(a))), math.radians(a), r * .20, r * .17, 0, .0016) * up)
    H = np.maximum(H, arch)
    for s in (0, 1):
        x = pw * .3 if s == 0 else w - pw * .3; sg = 1 if s == 0 else -1; o_ = (0 if s == 0 else w) + sg * .010
        for a, L in ((-12, .30), (-45, .25), (-78, .30)): H = np.maximum(H, leaf(X, Z, (o_, h - .010), math.radians(a if s == 0 else 180 - a), w * L, w * .085, .25 * sg * (1 if a > -45 else -1 if a < -45 else 0)))
    # the stem
    stem = [(cx + .004 * math.sin(z * 30), z) for z in np.linspace(h * .06, spring + r * .20, 24)]; H = np.maximum(H, rnd(stroke(X, Z, stem, .0085), .004))
    for (z, a, L, b) in ((.10, 20, .30, 1.7), (.235, 12, .32, 1.9), (.385, 15, .30, 1.9), (.52, 30, .22, 1.3)):
        for s in (1, -1): H = np.maximum(H, leaf(X, Z, (cx, h * z), math.radians(a if s > 0 else 180 - a), w * L, w * .105, b * s))
    fz = spring + r * .27
    for a in range(9): H = np.maximum(H, leaf(X, Z, (cx, fz), math.radians(a * 40 + 90), r * .30, r * .19, 0, .0016))
    H = np.maximum(H, 1.1 * rnd(circ(X, Z, cx, fz, r * .085), .006)); q = h * .31
    for a in range(6): H = np.maximum(H, .95 * leaf(X, Z, (cx, q), math.radians(a * 60 + 30), w * .085, w * .055, 0, .0014))
    H = np.clip(H, 0, 1.15) * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def lozenge(w, h, dep=.006):
    X, Z = grid(w, h); cx, cz = w / 2, h / 2; q = .5 - (np.abs(X - cx) / (w * .92) + np.abs(Z - cz) / (h * .92)); k = q * min(w, h) * .8
    H = rnd(.0055 - np.abs(k - .008), .0025); H = np.maximum(H, .9 * rnd(.0035 - np.abs(k - .021), .002)); r = w * .21
    for a in range(12): H = np.maximum(H, leaf(X, Z, (cx + r * .2 * math.cos(a * .5236), cz + r * .2 * math.sin(a * .5236)), a * .5236, r * .86, r * .42, 0, .0018))
    H = np.maximum(H, rnd(circ(X, Z, cx, cz, r * .24), .007)); H = np.maximum(H, rnd(ring(X, Z, cx, cz, r * 1.18, .006), .003))
    for s in (1, -1):
        H = np.maximum(H, leaf(X, Z, (cx, cz + s * r * 1.25), math.radians(90 * s), h * .17, w * .11))
        for t in (1, -1):
            H = np.maximum(H, leaf(X, Z, (cx + t * w * .46, cz + s * h * .46), math.radians(90 + 90 * t if 0 else (180 if t > 0 else 0) + s * t * 50), w * .24, w * .10, .5 * s * t))
            H = np.maximum(H, leaf(X, Z, (cx + t * w * .47, cz + s * h * .43), math.radians(-90 * s), h * .20, w * .07, -.35 * s * t))
            H = np.maximum(H, leaf(X, Z, (cx + t * w * .43, cz + s * h * .475), math.radians(180 if t > 0 else 0), w * .28, w * .07, .3 * s * t))
    H = np.clip(H, 0, 1) * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def linenfold(w, h, dep=.010, folds=3):
    X, Z = grid(w, h); u = X / w; f = u * folds; c = np.abs((f % 1) - .5) * 2
    P = .12 + .88 * np.maximum(np.maximum(np.sqrt(np.clip(1 - (c / .17) ** 2, 0, 1)), .80 * np.sqrt(np.clip(1 - ((c - .40) / .13) ** 2, 0, 1))), .55 * np.sqrt(np.clip(1 - ((c - .74) / .14) ** 2, 0, 1)))
    ed = .030 + .020 * np.cos(f * 2 * math.pi) * -1; m = np.minimum(Z - ed, h - ed - Z); H = P * rnd(m, .004) * (m > 0)
    H = np.maximum(H, .16 * rnd(np.minimum(np.minimum(X, w - X) - .004, np.minimum(Z, h - Z) - .006) , .004)); H *= rnd(np.minimum(X, w - X) - .003, .006)
    pin = np.abs(np.sin(X * 6.283 / .011)); H -= .10 * ((m > .004) & (m < .0085)) * (pin > .5)
    return handcut(H * dep, X, Z, .0002)


def scrollband(w, h, n, dep=.0045):
    """running vitruvian scroll with leaves"""
    X, Z = grid(w, h); H = np.zeros_like(X); cw = w / n
    for k in range(-1, n + 1):
        cx = (k + .5) * cw; s = 1 if k % 2 == 0 else -1; r = h * .29; sp = spiral(cx, h / 2, r * .2, r, 0 if s > 0 else math.pi, 1.6 * s, 36)
        a, b = np.array(sp[-1]), np.array(sp[-2]); t = (a - b) / np.linalg.norm(a - b); nx = (cx + cw - r * .7, h / 2 + s * r * .75)
        pth = sp + bez(sp[-1], tuple(a + t * cw * .35), (nx[0] - cw * .3, nx[1] + s * h * .02), nx, 12)[1:]; H = np.maximum(H, rnd(stroke(X, Z, pth, h * .115), .0034) - .4 * rnd(stroke(X, Z, pth, h * .03), .0014))
        H = np.maximum(H, rnd(circ(X, Z, cx, h / 2, r * .28), .004))
        for a in (40, 90, 140): H = np.maximum(H, leaf(X, Z, (cx + cw * .5, h / 2 - s * h * .02), math.radians(-a * s), h * .44, h * .17, .3)); H = np.maximum(H, leaf(X, Z, (cx + cw * .5, h / 2 + s * h * .06), math.radians(a * s), h * .36, h * .15, -.3))
    H = np.maximum(H, rnd(.004 - np.minimum(Z, h - Z), .002)); H = np.clip(H, 0, 1) * dep + (H < .05) * ground(X, Z); return handcut(H, X, Z)


def rosette(w, dep=.006, n=8):
    X, Z = grid(w, w, .0008); H = np.zeros_like(X); c = w / 2; r = w * .44
    for a in range(n): H = np.maximum(H, leaf(X, Z, (c + r * .2 * math.cos(a * 6.283 / n), c + r * .2 * math.sin(a * 6.283 / n)), a * 6.283 / n, r * .8, r * 4.2 / n * .8, 0, .0014))
    H = np.maximum(H, 1.1 * rnd(circ(X, Z, c, c, r * .25), r * .2)); H = np.maximum(H, rnd(ring(X, Z, c, c, r * 1.02, w * .05), .002)); return handcut(H * dep, X, Z, .0002)


def gadroon(w, h, n, dep=.012):
    X, Z = grid(w, h); u = (X / w * n + .55 * (Z / h - .5)) % 1; c = np.abs(u - .5) * 2; H = np.sqrt(np.clip(1 - c ** 2.4, 0, 1)) * np.clip(np.sin(np.clip(Z / h, 0, 1) * math.pi) ** .55, 0, 1)
    return handcut(H * dep, X, Z, .0002)


def surf(p, f, nu, nv, mat, grain='u', E=None, bid=None, cav=None):
    """smooth sheet from f(u,v) with u,v in 0..1; normals from differences"""
    V = []; N = []; F = []; UV = []; EE = []; uo, vo = J.R.random() * 7, J.R.random() * 7; e = 1e-4; C = []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu, j / nv; a = Vector(f(u, v)); du = Vector(f(u + e, v)) - Vector(f(u - e, v)); dv = Vector(f(u, v + e)) - Vector(f(u, v - e)); n = du.cross(dv)
            V.append(a); N.append(n.normalized() if n.length > 1e-14 else Vector(FRONT)); C.append(cav(u, v) if cav else 0)
    Lu = sum((V[i * (nv + 1) + nv // 2] - V[(i - 1) * (nv + 1) + nv // 2]).length for i in range(1, nu + 1)); Lv = sum((V[nu // 2 * (nv + 1) + j] - V[nu // 2 * (nv + 1) + j - 1]).length for j in range(1, nv + 1))
    for i in range(nu):
        for j in range(nv):
            q = (i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1); F.append(q)
            for k in q:
                a, b = divmod(k, nv + 1); a = a / nu * Lu; b = b / nv * Lv; UV.append((a + uo, b + vo) if grain == 'u' else (b + uo, a + vo)); EE.append((E(k // (nv + 1) / nu, (k % (nv + 1)) / nv) if E else J.FAR, J.FAR, J.FAR, J.FAR))
    p.add(V, N, F, UV, EE, mat, bid, C)


VERT = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))   # swaps x and z for upright carved strips


def fluted(p, x0, x1, y, z0, z1, mat, n=5, t=.018, margin=.010):
    """pilaster shaft with stopped flutes: plain ends, fluted middle"""
    w = x1 - x0; f = (w - 2 * margin) / n; g = f * .36; r = g
    P = [(x0, -t), (x0, 0)]
    for i in range(n):
        c = x0 + margin + f * (i + .5); P += [(c + g * math.cos(math.radians(a)), g * .85 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    P += [(x1, 0), (x1, -t)]; b = J.newbid()
    e = .05; board(p, x0, x1, y, y + t, z0, z0 + e, 'z', mat, .0008, bid=b); board(p, x0, x1, y, y + t, z1 - e, z1, 'z', mat, .0008, bid=b)
    sweep(p, [(0, y, z0 + e), (0, y, z1 - e)], P, mat, FRONT, bid=b, gap=0)


def capbase(p, x0, x1, y, z, mat, up=True, h=.035, pr=.012, flush=0):
    """moulded cap or base on a pilaster"""
    P = [(0, 0), (.003, 0)] + arc(.003, h * .16, h * .16, -90, 90, 6) + [(.002, h * .34)] + ogee((.003, h * .36), (pr * .8, h * .74), 7, True) + [(pr, h * .76), (pr, h), (0, h)]
    if not up: P = [(a, h - b) for a, b in P][::-1]
    c = (x0 + x1) / 2; w = (x1 - x0) / 2; sweep(p, ([(c - w, y + .016, z)] if flush >= 0 else []) + [(c - w, y, z), (c + w, y, z)] + ([(c + w, y + .016, z)] if flush <= 0 else []), P, mat)


def dentils(p, x0, x1, y, z, mat, w=.016, h=.020, d=.012, gap=.010):
    n = int((x1 - x0 + gap) / (w + gap)); s = (x1 - x0 - n * w) / max(1, n - 1)
    for i in range(n): a = x0 + i * (w + s) + J.R.uniform(-.0004, .0004); board(p, a, a + w, y - d, y + .001, z, z + h, 'z', mat, .0009, skip='+y')


def quatre(cx, cz, r, n=4, a0=0., k=.52, m=48):
    """outline of n overlapping lobes"""
    c = r * k; q = r * (1 - k); o = []
    for i in range(m):
        t = i * 6.28318 / m; best = .02 * r
        for j in range(n):
            d = t - a0 - j * 6.28318 / n; s = q * q - (c * math.sin(d)) ** 2
            if s > 0: best = max(best, c * math.cos(d) + math.sqrt(s))
        o.append((cx + best * math.cos(t), cz + best * math.sin(t)))
    return o


def lancet(cx, z0, w, h, cusp=True, n=9):
    """pointed light with a cusped head"""
    r = w; zs = z0 + h - w * .866; o = [(cx - w / 2, z0), (cx + w / 2, z0)]
    R_ = [(cx - w / 2 + r * math.cos(math.radians(a)), zs + r * math.sin(math.radians(a))) for a in np.linspace(0, 60, n)]
    if cusp: R_ = [(x - w * .17 * math.exp(-((i / (n - 1) - .42) / .13) ** 2), z - w * .05 * math.exp(-((i / (n - 1) - .42) / .13) ** 2)) for i, (x, z) in enumerate(R_)]
    return o + R_ + [(2 * cx - x, z) for x, z in R_[::-1][1:]]


def acanthus(w, h, dep=.008, lobes=5):
    """leaf hanging down a corbel, root at the top"""
    X, Z = grid(w, h); H = np.zeros_like(X); c = w / 2; Z2 = Z
    for i in range(lobes):
        z = h * (.06 + .80 * i / lobes); s = math.sin(math.pi * (.30 + .60 * i / lobes)) ** .8
        for t in (1, -1):
            H = np.maximum(H, leaf(X, Z2, (c + t * w * .04, z), math.radians(90 - t * 30), w * .60 * s, h * .115, -t * .95, .0028)); H = np.maximum(H, .8 * leaf(X, Z2, (c + t * w * .10, z + h * .055), math.radians(90 - t * 12), w * .42 * s, h * .07, -t * .8, .002))
    H = np.maximum(H, leaf(X, Z2, (c, h * .70), math.radians(90), h * .27, w * .24, 0, .003)); H = np.maximum(H, 1.12 * rnd(stroke(X, Z2, [(c, 0), (c, h * .75), (c, h * .95)], [w * .13, w * .07, w * .02]), .004))
    H = np.clip(H, 0, 1.12)[::-1] * dep; return handcut(H, X, Z)


def oncurve(path):
    """map (x, y, z) of a flat relief on to a curve given as (out, height), z = arc length"""
    P = np.asarray(path, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); T = np.gradient(P, L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)

    def f(V, N):
        z = V[:, 2]; o = np.interp(z, L, P[:, 0]); h = np.interp(z, L, P[:, 1]); tx = np.interp(z, L, T[:, 0]); tz = np.interp(z, L, T[:, 1]); q = np.hypot(tx, tz); tx /= q; tz /= q
        no, nz = tz, -tx; r = -V[:, 1]
        W = np.stack([V[:, 0], -(o + no * r), h + nz * r], 1); M = np.stack([N[:, 0], -(no * -N[:, 1] + tx * N[:, 2]), nz * -N[:, 1] + tz * N[:, 2]], 1); return W, M
    return f, float(L[-1])
