import math
import numpy as np
from mathutils import Vector, Matrix
import jlib as J
from jlib import Asset, board, sweep, lathe, fret, fielded, bez, arc, ogee
from parts import *

rot = lambda d, ax='Z': Matrix.Rotation(math.radians(d), 3, ax)


def shelfedge(p, x0, x1, y, z, t, mat):
    front(p, x0, x1, y, z, [(0, 0), (.003, 0)] + arc(.003, t * .25, t * .25, -90, 90, 6) + [(.002, t * .5)] + arc(.003, t * .75, t * .25, -90, 90, 6) + [(0, t)], mat)


def corn(p, w, y, z, h, pr, mat, kind=0, dent=True, dark=None):
    """cornice cut flush at the sides so that bays stand side by side; dentils under it. y = face it stands on"""
    if dent:
        dh = .024; board(p, -w / 2, w / 2, y - .003, y + .02, z, z + dh + .008, 'x', mat, .0008); dentils(p, -w / 2 + .004, w / 2 - .004, y - .003, z + .004, mat, h=dh - .002); z += dh + .008; h -= dh + .008; y -= .016; pr -= .016
        board(p, -w / 2, w / 2, y, y + .036, z, z + h, 'x', mat, .0005)
    front(p, -w / 2, w / 2, y, z, cornice_prof(pr, h, kind), mat, step=.14)


def bay(A, w, d, h, mat, dmat, shelves, plinth=.12, pil=('flute', .062), frieze=.10, ck=0, z0=None, carcase_only=False, top_clear=None, sh_front=.014, base=True, ch=.105, cp=.052):
    """open bookcase bay"""
    p = A.body; t = .024; fy = -d; pw = pil[1]; ztop = h - ch - frieze; zb = plinth if z0 is None else z0
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, fy + .0185, -.0005, 0 if z0 is None else z0, h - .012, 'z', mat, .0012, step=.14)
    back(p, -w / 2 + t, w / 2 - t, zb - .01, h - ch - .01, -.014, .013, dmat, 5)
    # inner uprights behind the pilasters keep the reveal deep
    for s in (-1, 1): a, b = sorted((s * (w / 2 - t - .0003), s * (w / 2 - pw))); board(p, a, b, fy + .019, -.0145, zb, ztop, 'z', dmat, .0008, step=.12)
    for s in (-1, 1):
        a, b = sorted((s * w / 2, s * (w / 2 - pw)))
        if pil[0] == 'flute': fluted(p, a, b, fy, zb + .03, ztop - .03, mat, 4)
        elif pil[0] == 'panel':
            board(p, a, b, fy + .004, fy + .0186, zb, ztop, 'z', mat, .0012); board(p, a, a + .013, fy, fy + .0041, zb + .03, ztop - .03, 'z', mat, .001); board(p, b - .013, b, fy, fy + .0041, zb + .03, ztop - .03, 'z', mat, .001)
            sweep(p, loop(a + .013, b - .013, zb + .06, ztop - .06, fy), stick('ovolo', .007, .0045), mat, FRONT, closed=True, caps=False)
        else: board(p, a, b, fy, fy + .0186, zb, ztop, 'z', mat, .0012); front(p, a + .02, a + .0201, fy, zb, [(0, 0), (.001, 0), (0, .001)], mat) if 0 else None
        if pil[0] == 'reed':
            for k in range(5): c = a + pw * (.18 + .16 * k); sweep(p, [(c, fy, zb + .05), (c, fy, ztop - .05)], [(-.0042, -.001)] + [(-.0042 * math.cos(math.radians(q)), .0036 * math.sin(math.radians(q))) for q in range(0, 181, 22)] + [(.0042, -.001)], mat, FRONT)
        for zz, up in ((zb, False), (ztop - .032, True)):
            board(p, a, b, fy - .0002, fy + .018, zz + (.0005 if up else 0), zz + .0315, 'z', mat, .0006); capbase(p, a, b, fy, zz, mat, up, .032, .010, flush=s)
    # frieze, cornice
    board(p, -w / 2, w / 2, fy - .002, fy + .0186, ztop + .0003, h - ch + .0001, 'x', mat, .001)
    front(p, -w / 2, w / 2, fy - .002, ztop + .0003, [(0, 0), (.0045, 0)] + arc(.0045, .004, .004, -90, 90, 6) + [(0, .009)], mat)
    corn(p, w, fy - .002, h - ch, ch, cp, mat, ck)
    board(p, -w / 2, w / 2, fy - .012, -.0005, h - .012, h - .0002, 'x', dmat, .0006); board(p, -w / 2 + t, w / 2 - t, fy + .02, -.0145, ztop - .004, ztop + .012, 'x', dmat, .0008)
    if base:
        board(p, -w / 2, w / 2, fy - .004, fy + .02, 0, plinth, 'x', mat, .001); front(p, -w / 2, w / 2, fy - .004, 0, base_prof(.013, plinth), mat)
        board(p, -w / 2 + t, w / 2 - t, fy + .0205, -.0145, plinth - .022, plinth - .001, 'x', dmat, .0008, step=.09)
    xi = w / 2 - pw - .0004; th = .021
    zs = list(shelves)
    if base: A.shelf(plinth - .001, -xi + .005, xi - .005, fy + .012, -.018, (zs[0] if zs else ztop) - plinth - .012)
    for i, z in enumerate(zs):
        yf = fy + sh_front + .006; sg = .0025 if i % 2 else .0015
        board(p, -xi, xi, yf, -.0146, z, z + th, 'x', dmat if 0 else mat, .0008, sag=sg, step=.085); shelfedge(p, -xi, xi, yf + .0002, z - .0012, th, mat)
        for s in (-1, 1): a, b = sorted((s * xi, s * (xi - .012))); board(p, a, b, yf + .02, -.02, z - .016, z - .0002, 'y', dmat, .001)
        nx = zs[i + 1] if i < len(zs) - 1 else ztop - .004
        A.shelf(z + th - sg * .7, -xi + .004, xi - .004, yf, -.018, nx - z - th - .012)
    return xi, ztop, fy


def bay_a():
    A = Asset('lib_bay_a'); bay(A, 1.1, .275, 2.4, 'mahog', 'mahogd', [.52, .87, 1.20, 1.50, 1.77, 2.0][:5], pil=('flute', .066)); A.note = 'open mahogany bay with fluted pilasters and dentil cornice; ends cut flush so bays tile'; return A


def string(p, x0, x1, z0, z1, y, w=.0032, mat='string'):
    """boxwood line let into a flat front: four mitred strips, 0.2 mm proud so that it never fights the face"""
    from mathutils import Vector
    far = (9., 9., 9., 9.); o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; i = [(x0 + w, z0 + w), (x1 - w, z0 + w), (x1 - w, z1 - w), (x0 + w, z1 - w)]
    V = [(a, y - .0002, b) for a, b in o + i]; F = [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]; UV = []
    for k in range(4): L = (x1 - x0) if k % 2 == 0 else (z1 - z0); u = J.R.random() * 5 if 0 else k * 1.7; UV += [(u, 0), (u + L, 0), (u + L - w, w), (u + w, w)]
    p.add(V, [(0, -1, 0)] * 8, F, UV, [far] * 16, mat, (.5, .5, .5, 0.))


def boxdoors(A, x0, x1, z0, z1, y, mat, dmat, st=('ogee', .013, .009), field=.035, h_angle=(0, 0), knobs=0):
    m = (x0 + x1) / 2; H = z1 - z0
    for suf, hx, sg, W, ang in (('door_l', x0, 1, m - x0, h_angle[0]), ('door_r', x1, -1, x1 - m, h_angle[1])):
        q = A.part(suf, (hx, y, z0), rot(ang), 'z', 'hinge left, opens with negative z rotation' if sg > 0 else 'hinge right, opens with positive z rotation')
        a, b = (.0012, W - .0008) if sg > 0 else (-W + .0008, -.0012)
        frame(q, a, b, .0012, H - .0012, 0, .021, .058, [(.0012, .068), (H - .062, H - .0012)], mat, 'mahogp' if mat == 'mahog' else mat, st, field, .006, peg=False)
        string(q, a + .118, b - .118, .128, H - .122, .003)
        board(q, a + .054, b - .054, .015, .019, .064, H - .058, 'z', dmat, .0005)
        kx = b - .029 if sg > 0 else a + .029; escutcheon(q, kx, 0, H * .56, 'brassp', knobs, 1.35); knob(q, kx, 0, H * .56 + .062, .0125, 'brass', 0, 14)
        if sg > 0: board(q, W - .0055, W + .0055, -.0035, .0002, .004, H - .004, 'z', mat, .0018)
        for z in (.09, H - .09): butt(q, 0, -.0025, z, .055)


def bay_b():
    A = Asset('lib_bay_b'); w = 1.25; p = A.body; zl = .80; d0 = .325
    xi, ztop, fy = bay(A, w, .275, 2.4, 'mahog', 'mahogd', [1.18, 1.50, 1.80, 2.04][:3], z0=zl, pil=('panel', .072), base=False, frieze=.12)
    A.shelves = [dict(s) for s in A.shelves]; A.shelf(zl, -xi + .005, xi - .005, -.262, -.018, 1.18 - zl - .012)
    # lower case
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - .024))); board(p, a, b, -d0 + .02, -.0005, 0, zl - .03, 'z', 'mahog', .0012)
    board(p, -w / 2, w / 2, -d0 - .016, -.0005, zl - .03, zl, 'x', 'mahog', .001, step=.10); front(p, -w / 2, w / 2, -d0 - .0155, zl - .0295, [(0, 0), (.001, 0)] + ogee((.001, .001), (.010, .013), 7, True) + arc(.008, .0215, .0065, -80, 90, 7) + [(0, .029)], 'mahog')
    front(p, -w / 2, w / 2, -d0, zl - .056, cornice_prof(.014, .026, 2), 'mahog')
    fo = .062; z0 = .125; z1 = zl - .062
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - fo))); board(p, a, b, -d0, -d0 + .0202, .1, zl - .03, 'z', 'mahog', .0012)
    board(p, -w / 2 + fo, w / 2 - fo, -d0 + .0004, -d0 + .02, z1, zl - .03, 'x', 'mahog', .0008); board(p, -w / 2 + fo, w / 2 - fo, -d0 + .0004, -d0 + .02, .1, z0, 'x', 'mahog', .0008)
    board(p, -w / 2 + .024, w / 2 - .024, -d0 + .021, -.0145, z0 - .02, z0, 'x', 'mahogd', .0008); back(p, -w / 2 + .024, w / 2 - .024, .1, zl - .03, -.014, .013, 'mahogd', 5)
    board(p, -w / 2, w / 2, -d0 - .003, -d0 + .02, 0, .115, 'x', 'mahog', .001); front(p, -w / 2, w / 2, -d0 - .003, 0, base_prof(.014, .115), 'mahog')
    boxdoors(A, -w / 2 + fo, w / 2 - fo, z0, z1, -d0 - .0005, 'mahog', 'mahogd', knobs=2)
    A.note = 'mahogany bay, panelled cupboard below 0.80, open shelves above'; return A


def bay_c():
    A = Asset('lib_bay_c'); w = 1.0
    xi, ztop, fy = bay(A, w, .28, 2.4, 'walnut', 'walnutd', [.60, 1.0, 1.34, 1.64, 1.9], plinth=.17, pil=('reed', .056), ck=1, frieze=.075, ch=.125, cp=.058); p = A.body
    # carved-looking fret frieze and a small keystone bracket each side
    n = 9; W = w - .02
    for i in range(n):
        c = -W / 2 + W * (i + .5) / n; o = quatre(c, ztop + .043, .030, 4, 0, .5, 40); hol = quatre(c, ztop + .043, .021, 4, 0, .5, 32); fret(p, o, .003, 'walnut', [hol], (0, fy - .0048, 0), bv=.0008, grid=0, back=False)
        if i: x = c - W / n / 2; fret(p, [(x - .022, ztop + .043), (x, ztop + .030), (x + .022, ztop + .043), (x, ztop + .056)], .003, 'walnut', [], (0, fy - .0048, 0), bv=.0008, grid=0, back=False)
    A.note = 'walnut bay, reeded pilasters, fret frieze, tall bottom tier for folios'; return A


def glazed():
    A = Asset('lib_glazed'); w = 1.2; p = A.body; zl = .72; d0 = .335; d1 = .285; h = 2.4; t = .024; fo = .05
    # upper case
    for s in (-1, 1):
        a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, -d1 + .022, -.0005, zl, h - .012, 'z', 'mahog', .0012, step=.14); a, b = sorted((s * w / 2, s * (w / 2 - fo))); board(p, a, b, -d1 + .001, -d1 + .0215, zl, 2.20, 'z', 'mahog', .0012)
    back(p, -w / 2 + t, w / 2 - t, zl, 2.24, -.014, .013, 'mahogd', 5); ch = .13
    board(p, -w / 2, w / 2, -d1, -d1 + .0215, 2.175, h - ch, 'x', 'mahog', .001); corn(p, w, -d1, h - ch, ch, .06, 'mahog', 1); board(p, -w / 2, w / 2, -d1 - .012, -.0005, h - .012, h - .0002, 'x', 'mahogd', .0006)
    board(p, -w / 2 + t, w / 2 - t, -d1 + .022, -.0145, 2.175, 2.19, 'x', 'mahogd', .0008); board(p, -w / 2 + fo, w / 2 - fo, -d1 + .001, -d1 + .0215, zl, zl + .022, 'x', 'mahog', .0008)
    x = w / 2 - t - .0004; zs = [1.10, 1.43, 1.75]; A.shelf(zl + .001, -w / 2 + fo + .01, w / 2 - fo - .01, -d1 + .045, -.018, zs[0] - zl - .012)
    for i, z in enumerate(zs):
        board(p, -x, x, -d1 + .045, -.0146, z, z + .02, 'x', 'mahogd', .001, sag=.002, step=.085); shelfedge(p, -x, x, -d1 + .0452, z - .001, .02, 'mahog'); A.shelf(z + .0185, -x + .03, x - .03, -d1 + .046, -.018, (zs + [2.175])[i + 1] - z - .032)
    # glazed doors
    x0, x1 = -w / 2 + fo, w / 2 - fo; z0, z1 = zl + .024, 2.173; H = z1 - z0; sw = .044
    for suf, hx, sg, ang in (('door_l', x0, 1, 0), ('door_r', x1, -1, 0)):
        W = (x1 - x0) / 2; q = A.part(suf, (hx, -d1 - .0005, z0), rot(ang), 'z', 'glazed; glass is the child object'); a, b = (.0012, W - .0008) if sg > 0 else (-W + .0008, -.0012)
        frame(q, a, b, .0012, H - .0012, 0, .021, sw, [(.0012, .056), (H - .050, H - .0012)], 'mahog', None, pan=None, peg=False)
        ox0, ox1, oz0, oz1 = a + sw, b - sw, .056, H - .050; sweep(q, loop(ox0, ox1, oz0, oz1, 0), stick('ovolo', .008, .010), 'mahog', FRONT, closed=True, caps=False)
        # thirteen-pane astragal pattern
        cx, cz = (ox0 + ox1) / 2, (oz0 + oz1) / 2; hw = (ox1 - ox0) / 2; hh = (oz1 - oz0) / 2; u = hw * .56; v = hh * .30; v2 = hh * .62
        seg = [((-u, -v), (-u, v)), ((u, -v), (u, v)), ((-u, v), (0, v2)), ((u, v), (0, v2)), ((-u, -v), (0, -v2)), ((u, -v), (0, -v2)), ((0, v2), (0, hh)), ((0, -v2), (0, -hh)), ((-u, v), (-hw, v2)), ((u, v), (hw, v2)), ((-u, -v), (-hw, -v2)), ((u, -v), (hw, -v2)), ((-u, v * .0), (-hw, 0)), ((u, 0), (hw, 0)), ((0, v2 * 1.0), (-hw, hh)), ((0, v2 * 1.0), (hw, hh)), ((0, -v2), (-hw, -hh)), ((0, -v2), (hw, -hh))]
        r = .0062; P = [(-r, -.012), (-r, -.004), (-r * .85, -.0034)] + [(-r * .72 * math.cos(math.radians(k)), -.0036 + .0062 * math.sin(math.radians(k))) for k in range(0, 181, 20)] + [(r * .85, -.0034), (r, -.004), (r, -.012)]
        for i, (m, n) in enumerate(seg): yy = .0042 + .00012 * (i % 5); sweep(q, [(cx + m[0], yy, cz + m[1]), (cx + n[0], yy, cz + n[1])], P, 'mahog', FRONT, caps=False, step=.2)
        escutcheon(q, b - sw / 2 if sg > 0 else a + sw / 2, 0, H * .44, 'brassp', 1, .8)
        if sg > 0: board(q, W - .005, W + .005, -.0035, .0002, .004, H - .004, 'z', 'mahog', .0018)
        for z in (.12, H * .5, H - .12): butt(q, 0, -.0025, z, .055)
        g = A.part(suf + '_glass', q.origin, q.rot, None); g.up = q; panes(g, (ox0, ox1, oz0, oz1), [((cx + m[0], cz + m[1]), (cx + n[0], cz + n[1])) for m, n in seg], .0105)
    # lower case with two long drawers
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, -d0 + .02, -.0005, 0, zl - .03, 'z', 'mahog', .0012); a, b = sorted((s * w / 2, s * (w / 2 - .03))); board(p, a, b, -d0, -d0 + .0202, .1, zl - .03, 'z', 'mahog', .0012)
    board(p, -w / 2, w / 2, -d0 - .014, -.0005, zl - .03, zl, 'x', 'mahog', .001); front(p, -w / 2, w / 2, -d0 - .0135, zl - .0295, [(0, 0), (.001, 0)] + ogee((.001, .001), (.010, .013), 7, True) + arc(.008, .0215, .0065, -80, 90, 7) + [(0, .029)], 'mahog')
    board(p, -w / 2, w / 2, -d0 - .003, -d0 + .02, 0, .115, 'x', 'mahog', .001); front(p, -w / 2, w / 2, -d0 - .003, 0, base_prof(.014, .115), 'mahog'); back(p, -w / 2 + t, w / 2 - t, .1, zl - .03, -.014, .013, 'mahogd', 4)
    Z = [.13, .40, zl - .045]
    for z in Z: board(p, -w / 2 + .03, w / 2 - .03, -d0 + .0004, -.0145, z - .016, z, 'x', 'mahog', .0008)
    for i in range(2):
        drawer(A, 'drawer_%d' % i, -w / 2 + .031, w / 2 - .031, Z[i] + .001, Z[i + 1] - .017, -d0, 'mahog', .28, 'bail', dy=0)
    A.note = 'astragal glazed doors over two drawers'; return A


def panes(g, b, segs, y):
    """old glass: every pane sits at its own slight angle in the putty"""
    x0, x1, z0, z1 = b; pts = [Vector(p) for p in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; ed = [(0, 1), (1, 2), (2, 3), (3, 0)]
    for m, n in segs: ed.append((len(pts), len(pts) + 1)); pts += [Vector(m), Vector(n)]
    r = J.geometry.delaunay_2d_cdt(pts, ed, [], 1, 1e-4); vv, tris = r[0], [tuple(f) for f in r[2]]; S = np.array([(m, n) for m, n in segs])
    def onbar(a, c):
        q = (vv[a] + vv[c]) / 2; A = S[:, 0]; d = S[:, 1] - A; k = np.clip(((q.x - A[:, 0]) * d[:, 0] + (q.y - A[:, 1]) * d[:, 1]) / (d ** 2).sum(1), 0, 1); return np.hypot(A[:, 0] + d[:, 0] * k - q.x, A[:, 1] + d[:, 1] * k - q.y).min() < 6e-4
    par = list(range(len(tris))); own = {}
    def f_(i):
        while par[i] != i: i = par[i]
        return i
    for i, t in enumerate(tris):
        for a, c in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (min(a, c), max(a, c))
            if k in own and not onbar(a, c): par[f_(i)] = f_(own[k])
            own.setdefault(k, i)
    grp = {}
    for i, t in enumerate(tris): grp.setdefault(f_(i), []).append(t)
    for ts in grp.values():
        tx, tz = J.R.gauss(0, .011), J.R.gauss(0, .011); V = []; F = []; UV = []; E = []; bnd = {}
        for t in ts:
            for a, c in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): k = (min(a, c), max(a, c)); bnd[k] = bnd.get(k, 0) + 1
        B = [(vv[a], vv[c]) for (a, c), n in bnd.items() if n == 1]; P = [v for t in ts for v in t]
        c = sum((vv[i] for i in P), Vector((0, 0))) / len(P); hub = len(V); V.append((c.x, y, c.y))
        inr = min((J.geometry.intersect_point_line(c, a, b_)[0].to_2d() - c).length for a, b_ in B)
        for a, b_ in B:   # fan from the middle: dirt gathers along the bars
            i = len(V); V += [(a.x, y, a.y), (b_.x, y, b_.y)]; F.append((hub, i, i + 1) if (a - c).cross(b_ - c) > 0 else (hub, i + 1, i)); UV += [(0, 0)] * 3; E += [(inr, J.FAR, J.FAR, J.FAR), (0, J.FAR, J.FAR, J.FAR), (0, J.FAR, J.FAR, J.FAR)]
        g.add(V, [(tx, -1, tz)] * len(V), F, UV, E, 'glass')


def drawer(A, suf, x0, x1, z0, z1, y, mat, depth, pull='bail', dy=0., bead=True, dmat='mahogd'):
    c = (x0 + x1) / 2; W = (x1 - x0) / 2 - .001; H = z1 - z0 - .0015; q = A.part(suf, (c, y - dy, z0), rot(J.R.uniform(-.08, .08)), '-y', 'slides out to %.2f' % (depth * .85))
    board(q, -W, W, 0, .02, .0006, H, 'x', 'mahogp' if mat == 'mahog' else mat, .001, step=.12); string(q, -W + .016, W - .016, .0166, H - .016, 0)
    if bead: sweep(q, loop(-W, W, .0006, H, 0), [(0, -.004), (0, .0012), (-.0008, .0024), (-.0019, .0028), (-.003, .0024), (-.0038, .0012), (-.0038, -.004)], mat, FRONT, closed=True, caps=False)
    for s in (-1, 1): a, b = sorted((s * (W - .002), s * (W - .012))); board(q, a, b, .0202, depth, .002, H - .01, 'y', dmat, .0008)
    board(q, -W + .012, W - .012, .0202, depth, .004, .009, 'x', dmat, .0006); board(q, -W + .012, W - .012, depth - .01, depth, .009, H - .01, 'x', dmat, .0006)
    for s in (-1, 1):
        if pull == 'bail': bail(q, s * W * .58, 0, H * .56, .036)
        elif pull == 'cup': cup(q, s * W * .56, 0, H * .42, .040, .026, .022)
    escutcheon(q, 0, 0, H * (.62 if pull == 'bail' else .5), 'brassp', 2 if pull == 'bail' else 1, 1.3 if H > .15 else .85)
    return q


def mapchest():
    A = Asset('lib_drawers'); w, d, h = 1.17, .375, .9; p = A.body; t = .024
    for s in (-1, 1):
        xo = s * w / 2
        a, b = sorted((xo, xo - s * t)); board(p, a, b, -d, -d + .06, .02, h - .026, 'z', 'mahog', .0014); board(p, a, b, -.06, -.0005, .02, h - .026, 'z', 'mahog', .0014)
        a2, b2 = sorted((xo - s * .0005, xo - s * t)); board(p, a2, b2, -d + .0602, -.0602, .06, .16, 'y', 'mahog', .001); board(p, a2, b2, -d + .0602, -.0602, h - .10, h - .026, 'y', 'mahog', .001); a2, b2 = sorted((xo - s * .008, xo - s * .02)); board(p, a2, b2, -d + .055, -.055, .15, h - .09, 'z', 'mahog', .0008)
    back(p, -w / 2 + t, w / 2 - t, .02, h - .03, -.012, .011, 'mahogd', 5)
    board(p, -w / 2 - .013, w / 2 + .013, -d - .015, -.0005, h - .024, h, 'x', 'mahog', .0012, step=.10); sweep(p, [(-w / 2 - .0125, 0, h - .0238), (-w / 2 - .0125, -d - .0145, h - .0238), (w / 2 + .0125, -d - .0145, h - .0238), (w / 2 + .0125, 0, h - .0238)], [(-.002, 0), (-.008, 0)][::-1] + ogee((-.002, .001), (.0015, .010), 7, True) + arc(-.004, .0165, .0065, -50, 90, 7) + [(-.008, .0236)], 'mahog')
    three(p, w, d, h - .044, cornice_prof(.012, .0198, 2), 'mahog')
    three(p, w, d, 0, base_prof(.014, .085), 'mahog'); board(p, -w / 2, w / 2, -d + .0005, -d + .02, 0, .084, 'x', 'mahog', .001)
    n = 6; za, zb = .088, h - .046; g = .012; c = (zb - za + g) / n
    for i in range(n + 1): z = za + i * c - g; board(p, -w / 2 + t, w / 2 - t, -d + .0006, -.0125, max(z, .07), z + g, 'x', 'mahog', .0009)
    for i in range(n): drawer(A, 'drawer_%d' % i, -w / 2 + t + .0005, w / 2 - t - .0005, za + i * c + .0008, za + (i + 1) * c - g - .0008, -d, 'mahog', .33, 'cup', dy=(.012 if i == 3 else J.R.uniform(-.0005, .001)))
    A.shelf(h, -.57, .57, -d, -.012, .4); A.note = 'six-drawer map chest, brass cup pulls, one drawer 12 mm out'; return A


def niche():
    A = Asset('lib_arch'); w, h = 1.0, 2.4; p = A.body; m = 'walnut'; dk = 'walnutd'; yf = -.31; r = .345; sp = 1.80; zb = .16; ch = .105; ztop = h - ch
    arch = [(-r, zb), (r, zb)] + [(r * math.cos(math.radians(a)), sp + r * math.sin(math.radians(a))) for a in range(0, 181, 6)]
    # face: two uprights, spandrel board with the arch cut
    pw = w / 2 - r
    for s in (-1, 1): a, b = sorted((s * w / 2, s * r)); board(p, a, b, yf + .004, yf + .024, zb, sp - .0002, 'z', m, .001, step=.14)
    o = [(-w / 2, sp), (-r, sp)] + arch[2:][::-1][1:] + [(w / 2, sp), (w / 2, ztop), (-w / 2, ztop)]; fret(p, o, .02, m, [], (0, yf + .004, 0), bv=.001, grid=.05)
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - .022))); board(p, a, b, yf + .0245, -.0005, 0, h - .012, 'z', m, .0012)
    # panelled pilasters, imposts, archivolt, keystone
    for s in (-1, 1):
        a, b = sorted((s * (w / 2 - .012), s * (r + .028))); fluted(p, a, b, yf - .010, zb + .03, sp - .062, m, 5, .0145); capbase(p, a, b, yf - .010, zb, m, False, .032, .009); board(p, a, b, yf - .0102, yf + .004, zb, zb + .03, 'z', m, .0006)
        a, b = sorted((s * w / 2, s * r)); board(p, a, b, yf - .0102, yf + .0041, sp - .061, sp - .001, 'x', m, .001); front(p, a, b, yf - .010, sp - .058, cornice_prof(.024, .057, 0), m)
    AP = [(0, -.02), (0, .006)] + [(.0035 - .0035 * math.cos(math.radians(k)), .006 + .004 * math.sin(math.radians(k))) for k in range(0, 181, 30)] + [(.0085, .007)] + ogee((.009, .007), (.036, .0165), 9, False) + arc(.042, .016, .0045, 120, 0, 5) + [(.0465, -.02)]
    pts = [(r * math.cos(math.radians(a)), yf + .004, sp + r * math.sin(math.radians(a))) for a in np.linspace(0, 180, 41)]; sweep(p, pts, AP, m, FRONT, smooth=True, caps=False)
    ky = [(-.020, r - .012), (.020, r - .012), (.034, r + .085), (-.034, r + .085)]; fret(p, [(a, sp + b) for a, b in ky], .034, m, [], (0, yf - .024, 0), bv=.0025, grid=0); fret(p, [(a * .62, sp + r + .036 + (b - r - .036) * .74) for a, b in ky], .006, m, [], (0, yf - .029, 0), bv=.003, grid=0)
    # curved back of staves and shell head
    D = .262; y0 = yf + .024; n = 14
    for i in range(n):
        a0, a1 = math.pi * i / n + .002, math.pi * (i + 1) / n - .002
        surf(p, lambda u, v, a0=a0, a1=a1: (r * math.cos(a0 + (a1 - a0) * u), y0 + D * math.sin(a0 + (a1 - a0) * u), zb + (sp - zb) * v), 3, 12, dk, 'v')
    N = 15
    def sh(u, v):
        a = math.pi * u; t = v * math.pi / 2; rib = abs(math.sin(a * N / 2 + math.pi / 2 * ((N + 1) % 2))); k = 1 - .055 * (1 - rib ** .8) * min(1, v * 2.2); rr = r * k
        return (rr * math.cos(a) * math.sin(t), y0 + D * math.cos(t) * k, sp + rr * math.sin(a) * math.sin(t))
    surf(p, sh, 120, 18, m, 'v', cav=lambda u, v: max(0, 1 - 4 * abs(math.sin(math.pi * u * N / 2 + math.pi / 2 * ((N + 1) % 2)))) * .0 + (1 if v < .08 else 0))
    lathe(p, [(0, 0), (.05, 0), (.05, .004), (.040, .012), (.042, .017), (.026, .024), (0, .028)], m, (0, y0 + D - .012, sp + .008), FRONT, 24)
    pl = lambda y1, k=1.: [(r * k * math.cos(math.radians(a)), D * k * math.sin(math.radians(a))) for a in range(0, 181, 8)]
    for z in (zb - .02, .72, 1.26, sp - .012):
        if z > sp - .02: continue
        o = pl(0, .996); y1 = y0 + .012
        if z > zb: o = [(r * .995, 0), (r * .97, -0.0)] + [(.18 * math.cos(math.radians(a)) + 0, -.0 + (-.022 if 1 else 0) * math.sin(math.radians(a))) for a in range(0, 181, 20)] + [(-r * .97, 0)] + pl(0, .995)[::-1][:]
        o = J.clean([(a, b) for a, b in o]); fret(p, o, .02, m if z > zb else dk, [], (0, y1, z + .02), U=(1, 0, 0), W=(0, 1, 0), bv=.0022, grid=.06)
        A.shelf(z + .02, -.25, .25, y0 + .012, y0 + .16, ({zb - .02: .72, .72: 1.26}.get(z, sp + .17)) - z - .035)
    board(p, -w / 2 + .022, w / 2 - .022, -.012, -.001, zb, ztop, 'z', dk, .001)
    front(p, -w / 2, w / 2, yf + .004, ztop - .012, [(0, 0), (.005, 0)] + arc(.005, .0045, .0045, -90, 90, 6) + [(0, .010)], m); corn(p, w, yf + .004, ztop, ch, .056, m, 0); board(p, -w / 2, w / 2, yf - .01, -.0005, h - .012, h - .0002, 'x', dk, .0006)
    board(p, -w / 2, w / 2, yf, yf + .024, 0, zb, 'x', m, .001); front(p, -w / 2, w / 2, yf, 0, base_prof(.014, zb), m)
    A.note = 'round-backed niche with a shell head; the shelves are half-round: y_back is given for the full x range, the middle is 0.25 deep'; return A


def ladder():
    A = Asset('lib_ladder'); A.kind = 'leaning'; p = A.body; h = 2.6; w0, w1 = .235, .175; m = 'mahog'
    hw = lambda z: w0 + (w1 - w0) * z / h
    for s in (-1, 1):
        o = [(-.036, 0), (.036, 0), (.036, h - .09)] + bez((.036, h - .09), (.036, h - .03), (.024, h), (0, h), 7)[1:] + bez((0, h), (-.024, h), (-.036, h - .03), (-.036, h - .09), 7)[1:]
        lean = math.atan2((w0 - w1), h) * s
        fret(p, o, .024, m, [], (s * w0 - .012, -.045, 0), U=(0, -1, 0), W=(-math.sin(lean), 0, math.cos(lean)), grain='w', bv=.004, grid=.09)
    for i in range(8):
        z = .29 * (i + 1); x = hw(z) - .009; dz = .009 - .0008 * i
        board(p, -x, x, -.092, -.004, z - .022, z, 'x', m, .0045, dish=dz, step=.03, wob=.0003); board(p, -x + .001, x - .001, -.022, -.008, z - .075, z - .0222, 'x', m, .002)
        for s in (-1, 1): pegdot(p, 0, 0, 0, .001, m) if 0 else lathe(p, [(0, 0), (.0045, 0), (.004, .0012), (0, .0018)], 'brass', (s * (hw(z) + .0125), -.05, z - .011), (s, 0, 0), 8, e=.0003)
    for s in (-1, 1):  # hooks over the rail and iron feet
        x = s * hw(h - .15); tube(p, [(x, -.012, h - .20), (x, .012, h - .19), (x, .020, h - .13)] + [(x, .044 - .024 * math.cos(a), h - .10 + .024 * math.sin(a)) for a in np.linspace(.2, 3.3, 10)], .0048, 'brass', 8)
        board(p, s * w0 - .0135, s * w0 + .0135, -.083, -.007, 0, .035, 'x', 'brass', .0015)
    A.note = 'treads every 0.29 m, worn hollow; upright as modelled, lean it by rotating about x at the feet; brass hooks at 2.5'; return A


def rail():
    A = Asset('lib_rail'); p = A.body; z = .06; y = -.075; r = .0125
    n = 14; tube(p, [(-.6 + 1.2 * i / n, y - .0008 * math.sin(math.pi * i / n), z) for i in range(n + 1)], r, 'brass', 20, caps=False)
    for x in (-.45, .45):
        lathe(p, [(0, 0), (.031, 0), (.031, .003), (.028, .0055), (.022, .007), (.021, .010), (.012, .014), (.0085, .022), (.0075, .040), (.010, .048), (.0085, .052), (.0085, .060), (0, .062)], 'brass', (x, -.0005, z), FRONT, 24)
        lathe(p, [(r, -.013), (r + .004, -.013), (r + .0055, -.011), (r + .004, -.008), (r + .0035, .008), (r + .0055, .011), (r + .004, .013), (r, .013)], 'brass', (x, y, z), (1, 0, 0), 24)
        for k in range(3): a = k * 2.0944 + 1.57; lathe(p, [(0, 0), (.0035, 0), (.0028, .0014), (0, .0019)], 'brass', (x + .025 * math.cos(a), -.0065, z + .025 * math.sin(a)), FRONT, 8, e=.0003)
    A.note = 'tube centre z=0.06, y=-0.075, ends open so lengths join'; return A


def ringedge():
    """edge of a balcony ring in short lengths: dentilled fascia with small scrolled brackets under it and a panelled underside"""
    A = Asset('lib_ringedge'); p = A.body; w = .30; d = .20; h = .066; m = 'mahog'; y = -d
    board(p, -w / 2, w / 2, y + .010, y + .032, .012, h, 'x', m, .0012)                                    # fascia
    front(p, -w / 2, w / 2, y + .010, .012, [(0, 0), (.004, 0)] + arc(.004, .005, .005, -90, 90, 6) + [(.002, .0105)] + ogee((.002, .011), (.010, .021), 6, True) + [(.010, .023), (0, .023)], m)
    dentils(p, -w / 2 + .005, w / 2 - .005, y + .010, .038, m, w=.015, h=.022, d=.010, gap=.010)
    for a, b in ((y + .030, y + .050), (-.022, -.002)): board(p, -w / 2, w / 2, a, b, .004, .026, 'x', m, .0014)      # frame of the underside
    for x in (-w / 2, 0): board(p, x - .0 if x else x, x + .020, y + .0502, -.0222, .0045, .026, 'y', m, .0014)
    for a, b in ((-w / 2 + .0202, -.0002), (.0202, w / 2)): board(p, a, b, y + .0504, -.0224, .013, .022, 'y', 'mahogp', .0010)
    for x in (-w / 4 + .01, w / 4 + .01):                                                                   # brackets hanging under the fascia
        o = [(0, .012), (0, -.030)] + bez((0, -.030), (.014, -.034), (.012, -.012), (.030, -.010), 7)[1:] + bez((.030, -.010), (.046, -.008), (.050, .000), (.052, .012), 6)[1:]
        fret(p, o, .024, m, [], (x - .012, y + .068, 0), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.0016, grid=0)
    A.note = 'balcony edge, 0.30 m lengths that close the gap between walkway and cornice. Origin: back, bottom of the soffit, centre; front at y=-0.20. For a walkway edge of radius r and top zt: wall_mw(a, r + 0.185, zt - 0.113), one every 0.30 m of 2 pi r, x scale 2 pi r / n / 0.30'
    return A


ALL = dict(lib_ringedge=ringedge, lib_bay_a=bay_a, lib_bay_b=bay_b, lib_bay_c=bay_c, lib_glazed=glazed, lib_arch=niche, lib_drawers=mapchest, lib_ladder=ladder, lib_rail=rail)
