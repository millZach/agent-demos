"""Painted one-piece figures of the pilot (any age) and Dot, for the porcelain and clay worlds.
Each figure is a list of (colour, distance) parts; colour is stored per vertex as the attribute 'paint'."""
import os, hashlib
from kit import *
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
L = lambda a, b, k: a + (b - a) * k
C = dict(skin='#E2A07A', flush='#CF6A4C', hat='#D9971F', coat='#F06A12', brow='#6A3B22', tache='#7A4526', white='#F4EEE2', grey='#E6E0D4', black='#0B0D10', teal='#12908B', amber='#F0A030', brass='#C08A35', red='#E23A22', navy='#263349', boot='#3A2418', gum='#1FA39C', iris='#4E7F80')

def paint_mesh(name, parts, lo, hi, voxel, material, parent=None, k=.035, soft=.010, key=None, bare=None):
    """parts(p) -> [(colour name, distance)]. bare: mix towards plain glaze white, 0..1"""
    f = None if key is None else os.path.join(CACHE, hashlib.md5(repr((key, voxel, k, soft, VERSION)).encode()).hexdigest() + '.npz')
    if f and os.path.exists(f): z = np.load(f); v, q, col = z['v'], z['q'], z['c']; o = mesh(name, v, q, material, parent=parent)
    else:
        def fn(p):
            d = None
            for _, e in parts(p): d = e if d is None else U(d, e, k)
            return d
        o = sculpt(name, fn, lo, hi, voxel, material, parent); n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); q = np.empty(len(o.data.polygons) * 4, np.int32); o.data.polygons.foreach_get('vertices', q); q = q.reshape(-1, 4)
        col = np.zeros((n, 4), np.float32)
        for s in range(0, n, 200000):
            P = parts(v[s:s + 200000]); D = np.stack([e for _, e in P], 1); w = np.exp(-np.clip((D - D.min(1, keepdims=True)) / soft, 0, 40)); w /= w.sum(1, keepdims=True); col[s:s + 200000] = w @ np.array([hexc(C[c]) for c, _ in P], np.float32)
        if f: np.savez(f, v=v, q=q, c=col)
    if bare is not None: col = col * (1 - bare) + np.array(hexc('#F3EEE4'), np.float32) * bare
    at = o.data.attributes.new('paint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.float32(col).ravel()); return o
VERSION = 4

KN = [0, .16, .34, .60, 1.]  # baby, kid, teenager, the pilot now, very old
def par(a, *v): return float(np.interp(a, KN, v))
def ridges(p, scale, amp, ang=0): return amp * np.abs(np.sin((p[:, 0] * math.cos(ang) + p[:, 2] * math.sin(ang)) * scale))

def person(p, a, lidk=.45, look=(0., 0.), mouth=0., arms=None, full=False, bodyscale=1., brow=0., gum=True):
    """Bust of the pilot at age a. Faces -y, head centre at the origin, adult head about one unit in radius."""
    m = p.copy(); m[:, 0] = np.abs(m[:, 0]); P = []
    cr = (par(a, .95, .86, .76, .82, .78), par(a, .90, .86, .82, .90, .88), par(a, .84, .88, .94, 1.04, 1.02)); jz, jr = par(a, -.36, -.48, -.66, -.62, -.70), par(a, .66, .56, .47, .60, .48)
    d = U(ellipsoid(p, (0, .08, .16), cr), ellipsoid(p, (0, -.10, jz), (jr, jr * .98, jr * par(a, .80, .95, 1.05, 1.1, 1.15))), .35)
    ck = par(a, .34, .27, .16, .27, .20); d = U(d, sphere(m, (par(a, .42, .40, .36, .42, .40), -.56, -.34), ck), .25)
    ez, ex, er = par(a, .02, .06, .12, .14, .10), par(a, .36, .34, .32, .345, .33), par(a, .215, .20, .185, .205, .17); d = S(d, sphere(m, (ex, -.98, ez), er * 1.05), .18)
    nl, nr = par(a, .06, .12, .30, .44, .54), par(a, .115, .14, .155, .265, .29); nz = par(a, -.20, -.20, -.22, -.28, -.40)
    nose = U(capsule(p, (0, -.80, .14), (0, -.90 - nl * .75, nz + .06), .10, nr * .80), sphere(p, (0, -.90 - nl, nz), nr), .14); nose = U(nose, ellipsoid(m, (nr * .78, -.84 - nl * .80, nz - .06), (nr * .50, nr * .62, nr * .46)), .07)
    ear = par(a, .20, .25, .28, .30, .42); e = S(ellipsoid(m, (cr[0] * .98, .10, -.06), (.12, ear * .72, ear)), ellipsoid(m, (cr[0] * .98 + .12, .02, -.06), (.10, ear * .45, ear * .66)), .05); d = U(d, e, .07)
    if a > .75: w = (a - .75) * 4; d = d + .016 * w * np.sin(p[:, 2] * 34 + 3 * np.abs(p[:, 0])) * ((p[:, 2] > .2) | (np.abs(p[:, 0]) > .5))  # wrinkles
    mo = par(a, .10, .10, .05, .0, .0) + mouth; mz = par(a, -.56, -.60, -.66, -.78, -.84)
    if mo > .01: d = S(d, ellipsoid(p, (0, -.86, mz), (.12 + mo * .6, .34, .035 + mo)), .05)
    d = U(d, capsule(p, (0, .10, -.7), (0, .16, par(a, -1.0, -1.25, -1.6, -1.55, -1.5)), par(a, .34, .30, .28, .42, .36)), .20); P += [('skin', U(d, nose, .10)), ('flush', nose + .03)]
    # eyes: a glazed ball, iris, pupil, a heavy lid
    lo = V(look[0], 0, look[1]); c = V(ex, -.70, ez)
    for s in (-1, 1):
        q = p - V(s * ex, -.70, ez); r = np.linalg.norm(q, axis=1); P.append(('white', r - er)); ax = V(look[0], -1, look[1]); ax = ax / np.linalg.norm(ax); along = q @ ax; off = np.linalg.norm(q - along[:, None] * ax, axis=1); front = along > 0; pr = par(a, .62, .56, .50, .46, .44)
        P.append(('iris', np.where(front, np.maximum(r - er * 1.04, off - er * pr), 9))); P.append(('black', np.where(front, np.maximum(r - er * 1.075, off - er * pr * .58), 9)))
        lk = par(a, -.35, -.2, .05, 0, .2) + lidk; cut = -(q[:, 2] - er * (1 - 2 * np.clip(lk, 0, 1)) + .25 * q[:, 1] * 0); P.append(('skin', np.maximum(np.maximum(r - er * 1.17, -(r - er * .9)), cut))); P.append(('skin', np.maximum(r - er * 1.13, q[:, 2] + er * .62)))
    bt = par(a, .0, .030, .055, .085, .10)
    if bt > .01: P.append(('brow' if a < .8 else 'grey', capsule(m, (.12, -.93, ez + .27 + brow), (ex + .26, -.70, ez + .31 + brow * .8 + par(a, 0, .05, .02, .0, -.05)), bt, bt * .6) - ridges(p, 48, .010, .5)))
    mt = par(a, 0, 0, .22, 1., 1.)
    if mt > .05:  # sculpted mustache, strand by strand
        y0 = -.98; t = U(capsule(m, (.07, y0 - .10, nz - .24), (.40 * (.5 + .5 * mt), y0 + .06, nz - .36), .13 * mt + .015, .13 * mt + .012), capsule(m, (.40 * (.5 + .5 * mt), y0 + .06, nz - .36), (.92 * (.45 + .55 * mt), y0 + .34, nz - .40 + .04), .13 * mt + .012, .02), .05); P.append(('tache' if a < .8 else 'grey', t - ridges(m, 30, .014 * mt, 1.0)))
    bd = max(0., (a - .72) / .28)
    if bd > .02: b = U(ellipsoid(p, (0, -.48, -.95), (.62, .46, .46)), capsule(p, (0, -.62, -1.15), (0, -.72, -1.25 - 1.35 * bd), .46 * bd + .1, .07), .25); P.append(('grey', b - ridges(p, 22, .020, .12)))
    # beanie with a ribbed cuff
    hx, hy = cr[0] * 1.06, cr[1] * 1.08; hb = par(a, .70, .72, .74, .80, .80) - .16 * p[:, 1]; ang = np.arctan2(p[:, 1] - .08, p[:, 0]); zz = p[:, 2] - hb; dome = ellipsoid(np.stack([p[:, 0], p[:, 1], zz], 1), (0, .12, 0), (hx, hy, par(a, .50, .60, .76, .70, .66))); dome = I(dome - .018 * np.abs(np.sin(ang * 18)), -zz, .03)
    q = np.stack([p[:, 0], p[:, 1] - .08, zz], 1); rr = np.hypot(q[:, 0] / hx, q[:, 1] / hy) - 1.; cuff = np.hypot(np.maximum(np.abs(rr * .9) - .02, 0), np.maximum(np.abs(q[:, 2]) - .13, 0)) - .075 - .020 * np.abs(np.sin(ang * 22)); P += [('hat', U(dome, cuff, .04))]
    # swaddle, then a puffer jacket that grows with him
    bw, bz = par(a, .70, .74, .86, 1.28, 1.04) * bodyscale, par(a, -1.28, -1.50, -1.95, -2.05, -1.95); bh = par(a, .72, .80, .95, 1.05, .95); b = ellipsoid(p, (0, .18, bz), (bw, bw * .74, bh)); seg = .030 * np.abs(np.sin((p[:, 2] - bz) * 7.2)) ** .5; b = b - seg * bodyscale
    if arms is None: b = U(b, U(sphere(m, (bw * .86, .15, bz + .25), .40 * bw), capsule(m, (bw * .95, .12, bz + .1), (bw * .98, -.02, bz - .70), .34 * bw, .28 * bw), .1) - seg * .8, .06)
    else:
        for A, hand in arms:
            t = None
            for (u, v, r0, r1) in A: e = capsule(p, u, v, r0, r1); t = e if t is None else U(t, e, .05)
            b = U(b, t - seg * .6, .05); P.append(('skin', hand(p)))
    P.append(('coat', b)); n = U(torus(p, (0, .12, bz + bh * .88), par(a, .40, .42, .44, .60, .52), par(a, .10, .12, .14, .22, .18)), torus(p, (0, .12, bz + bh * .80), par(a, .46, .46, .50, .70, .60), .12), .08); P.append(('white', n - .022 * vnoise(p * 7, 3)))
    if mouth > .15: P.append(('black', ellipsoid(p, (0, -.46, mz), (.13 + mo * .58, .18, .05 + mo * .95))))
    if a < .10 and gum: P += [('gum', U(torus(p, (0, -1.06, -.56), .105, .030, 1), ellipsoid(p, (0, -.98, -.56), (.17, .05, .12)), .03))]
    if full:  # legs and boots for the clay city
        for s in (-1, 1): P += [('navy', capsule(p, (s * .46, .2, bz - .75), (s * .50, .15, bz - 1.95), .42, .34)), ('boot', U(capsule(p, (s * .50, .15, bz - 2.05), (s * .52, .12, bz - 2.35), .37, .40), ellipsoid(p, (s * .54, -.22, bz - 2.45), (.40, .66, .30)), .12))]
    return P

def pointing(side, up=.12, bz=-2.05):
    """One arm out to the side with a pointing finger; the other fist on the hip. side: -1 the viewer's left, 1 right"""
    s = side; sh = (s * 1.02, .12, bz + .50); el = (s * 1.75, -.22, bz + .56 + up); wr = (s * 2.45, -.34, bz + .70 + up * 2)
    def hand(p): c = V(*wr) + V(s * .22, -.03, .03); d = ellipsoid(p, c, (.25, .22, .23)); d = U(d, capsule(p, c + V(s * .12, -.02, .10), c + V(s * .66, -.05, .16), .095, .080), .05); d = U(d, capsule(p, c + V(0, -.08, .12), c + V(s * .10, -.16, .34), .085, .070), .05); [None for _ in ()]; return d
    o = -s; h2 = (o * .98, -.55, bz - .42)
    return [([(sh, el, .46, .38), (el, wr, .38, .27)], hand), ([((o * 1.02, .12, bz + .45), (o * 1.62, -.05, bz - .22), .46, .37), ((o * 1.62, -.05, bz - .22), h2, .37, .26)], lambda p: sphere(p, (o * .86, -.66, bz - .46), .24))]

def dot(p, look=(0., 0.), lid=.35, arms=None, legs=False):
    """Dot in one piece. Unit radius, faces -y."""
    r = np.linalg.norm(p, axis=1); sh = r - 1.; sh = S(sh, np.hypot(np.abs(sh), p[:, 2] + .42) - .022, .02); P = [('teal', sh)]; e = p - V(0, -.80, .12); rr = np.hypot(e[:, 0], e[:, 2]); P.append(('black', np.hypot(np.maximum(np.abs(rr - .60) - .05, 0), np.maximum(np.abs(e[:, 1]) - .20, 0)) - .045)); P.append(('brass', torus(p, (0, -1.02, .12), .56, .028, 1)))
    disc = ellipsoid(p, (0, -.74, .12), (.56, .30, .56)); off = np.hypot(e[:, 0] - look[0], e[:, 2] - look[1]); P += [('amber', disc), ('black', np.maximum(disc - .020, off - .24)), ('white', sphere(p, (look[0] - .10, -1.035, .12 + look[1] + .11), .045))]
    cut = e[:, 2] - .56 * (1 - 2 * lid); li = np.maximum(ellipsoid(p, (0, -.74, .12), (.66, .44, .66)), -cut); P.append(('teal', li)); wz = .56 * (1 - 2 * lid); w = math.sqrt(max(.01, .62 ** 2 - wz ** 2)); P.append(('brass', np.maximum(np.maximum(np.abs(cut) - .022, ellipsoid(p, (0, -.74, .12), (.68, .46, .68))), -(e[:, 1] + .1) - 9)))
    P += [('black', capsule(p, (0, 0, .95), (.06, .02, 1.42), .035, .022)), ('red', sphere(p, (.07, .02, 1.50), .085))]
    for s in (-1, 1): P.append(('black', capsule(p, (s * .92, 0, -.05), (s * 1.10, 0, -.05), .20, .17)))
    for A, tip, dr in arms or []:
        pts = bez(A, 9); t = None
        for u, v in zip(pts, pts[1:]): d = capsule(p, u, v, .075); t = d if t is None else np.minimum(t, d)
        P.append(('black', t)); tip, dr = np.array(tip, float), np.array(dr, float) / np.linalg.norm(dr); s1 = np.cross(dr, [0, 1., .2]); s1 /= np.linalg.norm(s1); s2 = np.cross(dr, s1); P.append(('brass', sphere(p, tip, .12)))
        for i in range(3): a = i / 3 * TAU + .6; o = s1 * math.cos(a) + s2 * math.sin(a); P.append(('black', U(capsule(p, tip + o * .05, tip + dr * .16 + o * .16, .050), capsule(p, tip + dr * .16 + o * .16, tip + dr * .36 + o * .05, .050, .040), .02)))
    return P
def dot_point(side): s = side; return [([(s * 1.05, 0, -.05), (s * 1.45, -.25, -.02), (s * 1.95, -.35, .18)], (s * 2.02, -.36, .20), (s, -.06, .12)), ([(-s * 1.05, 0, -.05), (-s * 1.45, -.2, -.45), (-s * 1.15, -.65, -.72)], (-s * 1.12, -.70, -.74), (s * .5, -.6, -.2))]

def compact(side, up=.12, bz=-2.05):
    """Points sideways with the elbow tucked in, so a crowd can stand close without arms crossing."""
    s = side; o = -s; sh, el, wr = (s * 1.02, .10, bz + .50), (s * 1.50, -.30, bz + .25 + up * .5), (s * 1.62, -.62, bz + 1.02 + up)
    def hand(p): c = V(*wr) + V(s * .12, -.03, .12); d = ellipsoid(p, c, (.25, .22, .23)); d = U(d, capsule(p, c + V(s * .10, -.02, .08), c + V(s * .58, -.04, .14), .105, .085), .05); return U(d, capsule(p, c + V(0, -.06, .12), c + V(s * .04, -.12, .36), .085, .070), .05)
    return [([(sh, el, .46, .38), (el, wr, .38, .27)], hand), ([((o * 1.02, .12, bz + .45), (o * 1.18, .02, bz - .25), .46, .36), ((o * 1.18, .02, bz - .25), (o * 1.12, -.18, bz - .80), .36, .26)], lambda p: sphere(p, (o * 1.10, -.22, bz - 1.02), .23))]
def dot_compact(side): s = side; return [([(s * 1.05, 0, -.05), (s * 1.34, -.30, .02), (s * 1.42, -.55, .42)], (s * 1.46, -.58, .48), (s, -.10, .14)), ([(-s * 1.05, 0, -.05), (-s * 1.28, -.25, -.45), (-s * 1.0, -.65, -.72)], (-s * .97, -.70, -.74), (s * .5, -.6, -.2))]
def dot_rest(): return [([(s * 1.05, 0, -.05), (s * 1.30, -.15, -.42), (s * 1.14, -.50, -.74)], (s * 1.12, -.54, -.78), (-s * .25, -.6, -.35)) for s in (-1, 1)]

def arms_rest(bz=-2.05): return [([((s * 1.02, .12, bz + .45), (s * 1.30, .05, bz - .25), .46, .36), ((s * 1.30, .05, bz - .25), (s * 1.26, -.12, bz - .95), .36, .28)], lambda p, s=s: U(sphere(p, (s * 1.25, -.16, bz - 1.20), .23), capsule(p, (s * 1.18, -.30, bz - 1.16), (s * 1.12, -.38, bz - 1.32), .08, .07), .05)) for s in (-1, 1)]
def man_rest(p): return person(p, .60, .02, (.42, -.06), .0, arms_rest(), True)
def dot_bead(p, q, look=(-.20, .04), lid=.14):
    """Dot on the way to being a bead: the eye closes down to a small dark hole and everything else is drawn inside. q 0..1"""
    e = 1 - .60 * q; r = np.linalg.norm(p, axis=1); sh = r - 1.; sh = S(sh, np.hypot(np.abs(sh), p[:, 2] + .42) - .022 * (1 - q), .02 * (1 - q) + .001); c = V(0, -.80 - .10 * q, .12); o = p - c; rr = np.hypot(o[:, 0], o[:, 2]); sh = S(sh, np.maximum(rr - .28, p[:, 1] + .3), .04) if q > .97 else sh
    P = [('teal', sh)]; k = 1 - .75 * q; P.append(('black', np.hypot(np.maximum(np.abs(rr - .60 * e) - .05 * k, 0), np.maximum(np.abs(o[:, 1]) - .20 * k, 0)) - .045 * k)); lk = (look[0] * e, look[1] * e); w = .56 * e
    if q < .97:
        disc = ellipsoid(p, (0, -.74 - .10 * q, .12), (w, .30 * (1 - .4 * q), w)); off = np.hypot(o[:, 0] - lk[0], o[:, 2] - lk[1]); P += [('brass', torus(p, (0, -1.02 + .04 * q, .12), w, .028 * k, 1)), ('amber', disc), ('black', np.maximum(disc - .020, off - (.24 + .30 * q) * e))]
        if q < .5: P.append(('white', sphere(p, (lk[0] - .10 * e, -1.035 + .02 * q, .12 + lk[1] + .11 * e), .045 * e)))
        z0 = w * (1 - 2 * lid * (1 - q)); P.append(('teal', np.maximum(ellipsoid(p, (0, -.74 - .10 * q, .12), (w * 1.17, .44 * (1 - .4 * q), w * 1.17)), z0 - o[:, 2])))
    else: P.append(('black', np.maximum(rr - .27, np.maximum(r - .93, p[:, 1] + .3))))
    if q < .9:
        g = 1 - q; P += [('black', capsule(p, (0, 0, .95), (.06 * g, .02, .95 + .47 * g), .035 * g + .006, .022 * g + .004)), ('red', sphere(p, (.07 * g, .02, .95 + .55 * g), .085 * g + .005))]
        for s in (-1, 1): P.append(('black', capsule(p, (s * .92, 0, -.05), (s * (.96 + .14 * g), 0, -.05), .20 * g + .01, .17 * g + .01)))
        hub = [V(s * .96, 0, -.05) for s in (-1, 1)]
        for (A, tip, dr), h in zip(dot_rest(), hub):
            A2 = [tuple(h + (np.array(a_) - h) * g) for a_ in A]; t2 = h + (np.array(tip) - h) * g; pts = bez(A2, 9); t = None
            for u, v in zip(pts, pts[1:]): d = capsule(p, u, v, .075 * g + .004); t = d if t is None else np.minimum(t, d)
            P.append(('black', t)); dr = np.array(dr, float) / np.linalg.norm(dr); s1 = np.cross(dr, [0, 1., .2]); s1 /= np.linalg.norm(s1); s2 = np.cross(dr, s1); P.append(('brass', sphere(p, t2, .12 * g + .004)))
            for i in range(3): a = i / 3 * TAU + .6; o_ = (s1 * math.cos(a) + s2 * math.sin(a)) * g; P.append(('black', U(capsule(p, t2 + o_ * .05, t2 + dr * .16 * g + o_ * .16, .050 * g + .003), capsule(p, t2 + dr * .16 * g + o_ * .16, t2 + dr * .36 * g + o_ * .05, .050 * g + .003, .040 * g + .003), .02)))
    return P
