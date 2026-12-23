"""The listener's head and halo, sculpted in the head's own frame: centimetres, origin midway between the eyes, x right, y ahead, z up.
    python alien/head.py [out.jpg] [cell] [face|all]      quick look"""
from kit import *
from scipy.spatial import cKDTree
import hashlib

# ---------- the cage: 11 rings from crown to muzzle, 9 points each from the front midline round the right side to the back ----------
CAGE = np.array([
 [(0,-7.4,17.6)]*9,
 [(0,-3.6,16.6),(1.6,-3.8,16.6),(3.1,-4.7,16.6),(4.3,-6.2,16.6),(4.7,-8.0,16.6),(4.5,-9.8,16.6),(3.6,-11.5,16.6),(2.0,-12.4,16.6),(0,-12.7,16.6)],
 [(0,.1,13.6),(1.9,-.2,13.6),(4.0,-1.4,13.6),(5.9,-3.5,13.6),(7.2,-6.1,13.5),(7.6,-8.8,13.5),(6.4,-12.6,13.5),(3.7,-15.0,13.5),(0,-15.7,13.5)],
 [(0,2.6,9.6),(1.9,2.3,9.6),(4.4,1.1,9.5),(7.1,-1.1,9.4),(9.0,-4.0,9.2),(9.4,-7.4,9.1),(8.1,-12.2,9.1),(4.7,-16.0,9.1),(0,-17.0,9.1)],
 [(0,4.2,5.2),(1.6,3.9,5.2),(3.8,2.4,5.1),(7.2,.5,4.9),(9.7,-2.6,4.6),(10.1,-6.4,4.4),(8.9,-11.6,4.3),(5.1,-15.3,4.3),(0,-16.5,4.3)],
 [(0,5.8,.6),(1.5,5.4,.5),(3.2,2.9,.2),(7.0,.3,-.2),(10.1,-2.8,-.8),(10.4,-6.6,-1.2),(8.6,-11.3,-1.6),(4.8,-14.0,-2.0),(0,-14.9,-2.0)],
 [(0,8.0,-4.4),(1.4,7.6,-4.6),(2.8,5.2,-5.0),(5.2,1.8,-5.8),(8.3,-1.5,-6.0),(8.6,-5.0,-7.2),(7.0,-7.6,-9.8),(3.8,-7.4,-11.6),(0,-6.8,-12.2)],
 [(0,10.4,-8.2),(1.4,10.0,-8.4),(2.5,8.3,-9.2),(3.3,5.9,-10.4),(4.0,3.6,-11.7),(4.3,1.4,-13.2),(3.8,-.2,-15.0),(2.3,-.6,-16.2),(0,-.7,-16.6)],
 [(0,12.3,-11.0),(1.5,11.9,-11.2),(2.6,10.7,-12.0),(3.1,9.2,-13.3),(3.2,7.8,-14.8),(2.9,6.6,-16.3),(2.2,5.8,-17.5),(1.2,5.4,-18.2),(0,5.3,-18.4)],
 [(0,13.2,-13.4),(1.3,12.9,-13.6),(2.1,12.2,-14.2),(2.4,11.4,-15.1),(2.35,10.7,-16.2),(2.0,10.1,-17.2),(1.4,9.7,-18.0),(.8,9.5,-18.5),(0,9.4,-18.6)],
 [(0,12.6,-15.8)]*9], float)
for _i, _k in ((6, .97), (7, .87), (8, .76), (9, .70)): CAGE[_i, :, 0] *= _k                                  # a slim muzzle
EYE_R = 2.5; EYE = A(7.4, -1.9, 0.0); LID = .36; TOE = 13
E_AX = axes(z=(0, .05, 1), y=(math.sin(math.radians(TOE)), math.cos(math.radians(TOE)), -.05))      # eye frame rows: outward, forward, up
E_AX = np.stack([np.cross(E_AX[1], E_AX[2]), E_AX[1], E_AX[2]])
HUB = A(11.8, -5.2, -1.0)                                                   # ear opening
M = A(-1, 1, 1)
def flip(p): return np.asarray(p, float) * M

def base_surface(nu=420, nv=300):
    """Smooth surface through the cage, both halves, passing cleanly through the two poles."""
    n = 16; full = np.concatenate([CAGE, CAGE[:, 7:0:-1] * M], 1)                                  # 16 meridians
    opp = np.roll(full, 8, 1); ext = np.concatenate([opp[3:0:-1], full, opp[-2:-5:-1]])            # each meridian carries on down the far side
    w = np.linalg.norm(np.diff(ext, axis=0), axis=2).mean(1) ** .75; t = np.r_[0, np.cumsum(w)]; a, b = t[3], t[3 + len(CAGE) - 1]
    S = make_interp_spline(t, ext, k=3)(np.linspace(a, b, nv)); per = np.concatenate([S, S[:, :1]], 1)
    return make_interp_spline(np.arange(n + 1), per, k=3, axis=1, bc_type="periodic")(np.linspace(0, n, nu, endpoint=False))   # nv x nu x 3
def base_field():
    key = hashlib.md5(CAGE.tobytes()).hexdigest()[:10]; f = CACHE / f"base_{key}.npz"; lo, hi, h = A(-14, -21, -23), A(14, 18, 24), .3
    if f.exists(): c = np.load(f)["c"]
    else:
        for old in CACHE.glob("base_*.npz"): old.unlink()
        S = base_surface(); du, dv = np.roll(S, -1, 1) - np.roll(S, 1, 1), np.gradient(S, axis=0); N = unit(np.cross(du, dv)); C = S.mean((0, 1)); N *= np.sign((N * (S - C)).sum(-1).mean()); q = slice(2, -2); Pt, Nr = S[q].reshape(-1, 3), N[q].reshape(-1, 3); tree = cKDTree(Pt)
        def fn(P): d, i = tree.query(P, workers=8); s = ((P - Pt[i]) * Nr[i]).sum(1); return np.where(d < .5, s, np.sign(s) * d)
        c = Grid(fn, lo, hi, h).c; np.savez(f, c=c)
    g = Grid.__new__(Grid); g.lo, g.h, g.c = lo, h, c; return g

# ---------- halo: two rayed half-discs. Everything about its outline and dish is a function of angle and distance from the ear opening ----------
class Halo:
    def __init__(s, side):
        s.side = side; L = side < 0; s.hub = HUB * A(side, 1, 1)
        s.ang = np.radians([97, 73, 45, 21, -2, -28, -57, -94] if L else [95, 71, 42, 11, -22, -56, -93]); rng = np.random.default_rng(5 if L else 9)
        c, a, b = (A(-HUB[0], 2.6 - HUB[2]), 48.8, 33.6) if L else (A(-HUB[0], -1.0 - HUB[2]), 46.2, 31.8); D = np.stack([np.cos(s.ang), np.sin(s.ang)], 1); u, v = D / A(a, b), -c / A(a, b); uu, uv, vv = (u * u).sum(1), (u * v).sum(1), (v * v).sum() - 1; s.R = (-uv + np.sqrt(uv ** 2 - uu * vv)) / uu * rng.uniform(.975, 1.03, len(s.ang)); s.R[-1] *= .84; s.R[-2] *= .97; s.bow = rng.uniform(-.8, 1.0, len(s.ang)); s.tip = rng.uniform(.2, 1.5, len(s.ang)); s.n = len(s.ang); s.aP = np.argsort(s.ang); s.torn = s.n - 3 if L else -9; s._outline()
    def _outline(s):
        """Signed distance to the outline on a 2-D table: x = away from the head, z = up, from the ear opening."""
        import cv2; th = np.linspace(s.ang.min() - .05, s.ang.max() + .03, 2400); o = s.aP; a, R = s.ang[o], s.R[o]; base = PchipInterpolator(a, R, extrapolate=True)(th); i = np.clip(np.searchsorted(a, th) - 1, 0, s.n - 2); u = np.clip((th - a[i]) / (a[i + 1] - a[i]), 0, 1); w = (a[i + 1] - a[i]) * base
        rng = np.random.default_rng(3 + s.side); skew = rng.uniform(.9, 1.12, s.n); uu = u ** skew[i]; small = .16 * np.sin(th * 31 + 1) * np.sin(th * 19) + .10 * np.sin(th * 71); wide = np.clip(w / 16, .5, 1.1)
        calm = 1 - .42 * np.clip(.73 * np.sin(th) - .68 * np.cos(th) * s.side, 0, 1); r = base + .8 - rng.uniform(2.2, 3.7, s.n)[i] * np.sin(np.pi * uu) ** 1.5 * wide * calm * np.where(i == s.torn, .1, 1) + small * 1.1 + rng.uniform(.2, 1.3, s.n)[i + (u > .5)] * np.exp(-(np.minimum(u, 1 - u) * w / 1.0) ** 2)                 # skin hangs in shallow bows between the ray tips; shallower at the upper left, where the sag of the skin adds to it as the sun sees it
        t2 = np.linspace(0, .24, 60)[1:]; r = np.r_[r, r[-1] * (1 - .20 * (t2 / .24) ** 1.7)]; th2 = np.r_[th, th[-1] + t2]; zz = r * np.sin(th2); inner = lambda z: -11.15 + (2.5 * smooth(19, 45, z) + .28 * np.sin(z * .23 + 1.3 * s.side) * smooth(15, 24, z)); poly = np.stack([np.maximum(r * np.cos(th2), inner(zz)), zz], 1); down = np.linspace(poly[-1, 1], 24, 40)[1:]; poly = np.concatenate([poly, np.stack([inner(down), down], 1)]); r = r[:len(th)]; poly = np.concatenate([poly, A([-11.15, 24], [-10.9, 18.5], [-8, 14], [-6, -10], [-5.4, -18], [-4.6, -24])])          # inner edge runs down inside the head
        L_ = s.side < 0; s.g0, s.gh = A(-13, -42), .1; W, H = 590, 840; sc = 8; im = np.zeros((H, W), np.uint8); cv2.fillPoly(im, [np.round((poly - s.g0) / s.gh * sc).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=3)
        im = cv2.GaussianBlur(im, (0, 0), 6); im = ((im > 127) * 255).astype(np.uint8)
        if s.side < 0:                                                                                   # the old tear, between the second and third rays: about 12 cm deep, 11 cm wide at the edge, so that it outlives the soft edge of the shadow
            c = (s.ang[1] + s.ang[2]) / 2 - .01; R = np.interp(c, th, r); d, nrm = A(math.cos(c), math.sin(c)), A(-math.sin(c), math.cos(c)); k = np.linspace(0, 1, 60); deep = 12.2
            half = .5 + 7.9 * k ** 1.15; mid = .7 * np.sin(k * 4.6) * (1 - k * .4); q = d[None] * (R - deep + deep * 1.5 * k)[:, None]; l = q + nrm[None] * (mid + half * 1.12 - .5 * np.sin(np.pi * k))[:, None]; r_ = q + nrm[None] * (mid - half * .88 + .3 * np.sin(k * 15))[:, None]
            s.tear = np.concatenate([l, r_[::-1]]); cv2.fillPoly(im, [np.round((s.tear - s.g0) / s.gh * sc).astype(np.int32)], 0, lineType=cv2.LINE_AA, shift=3); s.tear_mid = q + nrm[None] * mid[:, None]
        for j, f, deep, wd, bend in ((3, .62, 3.4, .75, .3), (5, .35, 2.3, .6, -.3), (0, .5, 1.7, .5, .2)) if L_ else ((0, .55, 2.5, .65, -.3), (2, .3, 3.5, .8, .35), (4, .6, 2.1, .55, .2)):      # small old nicks in the edge
            c = lerp(s.ang[j], s.ang[j + 1], f); R_ = np.interp(c, th, r); d, nrm = A(math.cos(c), math.sin(c)), A(-math.sin(c), math.cos(c)); k = np.linspace(0, 1, 24); q = d[None] * (R_ - deep + (deep + 2) * k)[:, None] + nrm[None] * (bend * deep * .3 * np.sin(k * 3))[:, None]; h = nrm[None] * (.10 + wd * k ** 1.2)[:, None]; cv2.fillPoly(im, [np.round((np.concatenate([q + h, (q - h)[::-1]]) - s.g0) / s.gh * sc).astype(np.int32)], 0, lineType=cv2.LINE_AA, shift=3)
        im = cv2.GaussianBlur(im, (0, 0), 3); ins = cv2.distanceTransform((im > 127).astype(np.uint8), cv2.DIST_L2, 5); out = cv2.distanceTransform((im <= 127).astype(np.uint8), cv2.DIST_L2, 5); sd = (out - ins) * s.gh; sd = cv2.GaussianBlur(sd.astype(np.float32), (0, 0), 1.6); s.sd = spline_filter(sd.T, order=3, output=np.float32, mode="mirror")     # [x, z]
    def polar(s, P): x = (P[:, 0] - s.hub[0]) * s.side; z = P[:, 2] - s.hub[2]; return x, z, np.hypot(x, z), np.arctan2(z, x)
    def ray_u(s, th):
        """Position between rays: whole numbers are rays, counted from the lowest angle up."""
        a = s.ang[s.aP]; return np.interp(th, np.r_[a[0] - .30, a, a[-1] + .26], np.arange(-1, s.n + 1))          # carries on a little past the first and last ray, so the free margins are folded too
    def outer(s, th): return smooth(math.pi, 2.3, np.abs(th))                        # 0 straight inwards, where the count of rays starts over: nothing may depend on the ray there
    def dish(s, x, z, r, th):
        """How far ahead of the ear opening the middle of the skin lies."""
        q = np.clip(r / 36, 0, 1.15); u = s.ray_u(th); i = np.clip(np.floor(u).astype(int), 0, s.n - 2); f = u - i; hump = np.sin(np.pi * f) ** 2 * np.where(i == s.torn, .5, 1)          # both shoulders of the tear stand at full height
        side = np.cos(th); lean = lerp(-1.4 if s.side < 0 else -3.0, 1.6, smooth(-.2, .9, side)); y = -2.6 * np.sin(np.clip(q, 0, 1) * np.pi * .9) + lean * q ** 1.6 + 2.6 * q ** 3 * smooth(-.1, .7, side)
        b = s.bow[s.aP]; tp = s.tip[s.aP]; g = smooth(0, 1, f); y = y + s.outer(th) * (lerp(b[i], b[i + 1], g) * np.sin(np.clip(q, 0, 1) * np.pi) + lerp(tp[i], tp[i + 1], g) * smooth(.75, 1.1, q))
        e = np.clip(-s.inside(x, z), 0, 9); y = y + s.outer(th) * smooth(.6, .85, q) * smooth(3.4, 0, e) * (.55 * np.sin(th * 13.3 + s.side) + .45 * np.sin(th * 29.7 + 2.1 * s.side) + .25)
        return y - hump * (.5 + 1.5 * smooth(.2, 1, q)) * smooth(.08, .4, q)                                 # skin sags back between the rays
    def skin(s, x, z, r, th):
        """Middle of the skin, its slope factors, and how far the front and back faces lie from it: rays, fine folds, thick root."""
        e = .15; g = s.dish(x, z, r, th); gx = (s.dish(x + e, z, np.hypot(x + e, z), np.arctan2(z, x + e)) - g) / e; gz = (s.dish(x, z + e, np.hypot(x, z + e), np.arctan2(z + e, x)) - g) / e
        k = 1 / np.sqrt(1 + np.clip(gx * gx + gz * gz, 0, 6)); q = np.clip(r / 36, 0, 1.1); u = s.ray_u(th); f = u - np.round(u); a = s.ang[s.aP]; i = np.clip(np.round(u).astype(int), 0, s.n - 1); gap = np.gradient(a)[i]; off = f * gap * r                      # distance along the skin from the nearest ray
        w = lerp(.75, .26, q ** .8); ridge = np.exp(-(off / w) ** 2) * (u > -.5) * (u < s.n - .5); ridge = np.maximum(ridge, smooth(1.72, 2.0, np.abs(th)) * smooth(15, 9, r)); front, back = .11 + ridge * w * .62, .11 + ridge * w * .95
        n = 8; fan = u * n + .55 * np.sin(u * 5.1 + 1.7) + .35 * np.sin(q * 9 + u * 3); fold = np.abs(np.sin(np.pi * fan)) ** .8; amp = .15 * smooth(.05, .25, q) * (1 - .8 * smooth(.3, .95, q)) * (1 - .8 * ridge) * s.outer(th); fold = (fold - .6) * amp        # fine folds running in to the ear
        root = smooth(9, 2.5, r) * .22; return g, gx, gz, k, front + root + fold, back + root - fold
    def field(s, P):
        """Signed distance to the halo skin, only used where it grows out of the head, and the distance from the ear opening."""
        x, z, r, th = s.polar(P); g, gx, gz, k, front, back = s.skin(x, z, r, th); h = (P[:, 1] - s.hub[1] - g) * k; d = np.where(h > 0, h - front, -h - back); return smax(d, s.inside(x, z), .28), r
    def inside(s, x, z): return bs2(x, z, s.sd, s.g0[0], s.g0[1], s.gh)
    def rim(s, th):
        """Distance from the ear opening to the edge in direction th."""
        k = np.arange(3, 48, .06); d = s.inside((np.cos(th)[:, None] * k).ravel(), (np.sin(th)[:, None] * k).ravel()).reshape(len(th), -1); i = np.maximum(np.argmax(d > 0, 1), 1); j = np.arange(len(th)); a, b = d[j, i - 1], d[j, i]; return k[i - 1] + (k[1] - k[0]) * a / (a - b)
    def sheet(s, h=.35, r0=4.2):
        """The halo half as one closed thin sheet, its lines running along the rays. h = spacing at the rim.
        Returns points (head frame), quads, and for each point (ray coordinate 0..n-1, distance from the ear 0..1 of the rim, front 1 / back 0, distance from the ear in cm)."""
        t = np.radians(np.linspace(-124, 152, 24000)); R = s.rim(t); R = np.minimum(R, np.interp(t, t, R)); L = np.hypot(np.gradient(R), R * np.gradient(t)); vis = lerp(.35, 1, smooth(math.radians(-112), math.radians(-98), t) * smooth(math.radians(133), math.radians(118), t)); c = np.cumsum(np.maximum(L / h, np.gradient(t) / math.radians(h * 1.5)) * vis); n = int(c[-1]); th = np.interp(np.linspace(c[0], c[-1], n), c, t); R = np.interp(th, t, R)
        m = int(44 / h / 1.5); g = np.r_[np.linspace(0, 1, m, endpoint=False), 1]; tail = A(.02, .07, .15, .27, .45)[::-1]; r = np.concatenate([r0 + (R - .45 - r0)[:, None] * g[None], R[:, None] - tail[None, 1:], R[:, None]], 1); m = r.shape[1]; T = np.repeat(th[:, None], m, 1); x, z = r * np.cos(T), r * np.sin(T); f = lambda q: q.ravel()
        mid, gx, gz, k, front, back = s.skin(f(x), f(z), f(r), f(T)); e = np.clip(-s.inside(f(x), f(z)), 0, None); hem = .05 * np.exp(-((e - .38) / .2) ** 2); w = .17; round_ = np.sqrt(np.clip(1 - (1 - np.clip(e / w, 0, 1)) ** 2, 0, 1)); round_ = np.where(np.arange(len(e)) % m == m - 1, 0, round_); N = np.stack([-gx, np.ones_like(gx), -gz], 1) * k[:, None]; C = np.stack([f(x), mid, f(z)], 1); c = (front - back) / 2; half = (front + back) / 2 + hem
        F_, B_ = C + N * (c + half * round_)[:, None], C + N * (c - half * round_)[:, None]; i = np.arange(n * m).reshape(n, m); j = i + n * m; j[:, -1] = i[:, -1]; q = lambda a: np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); strip = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1)
        Q = np.concatenate([q(i), q(j)[:, ::-1], strip(j[:, 0], i[:, 0]), strip(i[0], j[0]), strip(j[-1], i[-1])]); V = np.concatenate([F_, B_]); uv = np.stack([np.tile(s.ray_u(f(T)), 2), np.tile(f(r / R[:, None]), 2), np.r_[np.ones(n * m), np.zeros(n * m)], np.tile(f(r), 2)], 1); used = np.zeros(len(V), bool); used[Q.ravel()] = True; re = np.cumsum(used) - 1; V, uv, Q = V[used], uv[used], re[Q]; V = V * A(s.side, 1, 1) + s.hub; Q = Q if s.side > 0 else Q[:, ::-1]; return V, Q, uv

# ---------- the head ----------
class Head:
    def __init__(s):
        s.stub = Tube([(0, -9.2, -3), (0, -10.3, -12.5), (0, -11.7, -21)], (0, 1, 0), [6.2, 5.65, 4.7], [6.4, 6.2, 5.0], b0=[5.9, 5.55, 4.7], e=2.1, m=24, caps=(3, 2)); s.base = s.base0 = base_field();       # where the neck comes in: a sleeve that sinks into the neck below
        s.halo = [Halo(1), Halo(-1)]; import numba; n = numba.get_num_threads(); numba.set_num_threads(1); s._plan(); numba.set_num_threads(n)          # thousands of tiny calls: one thread is far quicker
    # places on the bare face, given as seen from the front or from the side
    def _hit(s, start, step, n=260):
        k = np.linspace(0, 1, n); L = start[:, None] + step[:, None] * k[None, :, None]; d = s.base(L.reshape(-1, 3)).reshape(len(start), n); i = np.argmax(d < 0, 1); i = np.maximum(i, 1); r = np.arange(len(start)); a, b = d[r, i - 1], d[r, i]; t = np.clip(a / np.where(a == b, 1, a - b), 0, 1); return L[r, i - 1] + (L[r, i] - L[r, i - 1]) * t[:, None]
    def front(s, xz): xz = np.atleast_2d(np.asarray(xz, float)); n = len(xz); return s._hit(np.stack([xz[:, 0], np.full(n, 17.), xz[:, 1]], 1), np.repeat(A(0, -26, 0)[None], n, 0))
    def top(s, xy): xy = np.atleast_2d(np.asarray(xy, float)); n = len(xy); return s._hit(np.stack([xy[:, 0], xy[:, 1], np.full(n, 23.)], 1), np.repeat(A(0, 0, -22.)[None], n, 0))
    def side(s, yz): yz = np.atleast_2d(np.asarray(yz, float)); n = len(yz); return s._hit(np.stack([np.full(n, 13.5), yz[:, 0], yz[:, 1]], 1), np.repeat(A(-13.4, 0, 0)[None], n, 0))
    def _plan(s):
        """Lines and landmarks of the face, right side; the left is mirrored with small differences. First bone, then skin on top of it."""
        s.crest = np.r_[s.front([(1.0, 10.2), (2.5, 8.3), (4.6, 6.7), (6.9, 5.4), (8.7, 3.7)]), s.side([(-3.6, 1.7), (-5.2, .0)])]
        s.cheek = np.r_[s.front([(3.7, -5.6), (5.4, -5.1), (7.4, -4.6)]), s.side([(-2.6, -3.6), (-4.6, -2.0)])]
        s.jaw = s.side([(8.4, -17.2), (4.4, -15.9), (.4, -14.2), (-3.4, -11.6), (-5.8, -7.4), (-6.4, -3.6)])
        s.keel = np.r_[s.front([(.0, 9.4), (.10, 11.6), (-.05, 13.4)]), s.top([(.08, -1.8), (-.05, -4.6), (.0, -7.6), (.05, -10.4)])]; s.gut = np.r_[s.front([(1.5, 9.6), (1.75, 11.8), (1.9, 13.4)]), s.top([(2.0, -2.8), (2.2, -5.6), (2.2, -9.0)])]
        s.knob = [(A(3.35, 0, 10.6), A(2.0, 2.6, 2.1), .62), (A(4.9, 0, 12.6), A(1.7, 2.6, 1.6), .34), (A(2.2, 0, 14.4), A(1.5, 2.4, 1.5), .30)]; s.muscle = np.r_[s.side([(-2.2, 5.2), (-2.4, 8.4), (-3.6, 11.6)]), s.top([(4.4, -7.0), (3.9, -10.0)])]
        s.ridge = s.front([(1.15, 8.6), (1.25, 5.0), (1.3, 1.0), (1.25, -4.0), (1.05, -7.4), (.80, -9.6)]); base, s.base0 = s.base, s.base; s.base = lambda P: s.form(P, open=False)
        s.pit_at = [A(.06, .165, .285, .345, .455, .515, .61, .665, .765, .815, .90), A(.04, .16, .235, .355, .415, .53, .585, .675, .73, .84, .89)]; s.pits = []
        for sd, t in zip((1, -1), s.pit_at): C, _ = curve(s.ridge * A(sd, 1, 1), 200); C = C + A(.10 * sd, 0, 0) + A(1, 0, 0) * (.13 * np.sin(np.linspace(0, 31, 200) + sd) + .08 * np.sin(np.linspace(0, 83, 200)))[:, None]; s.pits.append(np.stack([np.interp(t, np.linspace(0, 1, 200), C[:, i]) for i in range(3)], 1))
        s.pit_r = [A(.15, .24, .19, .33, .27, .35, .24, .31, .20, .25, .15), A(.19, .16, .29, .23, .35, .25, .33, .21, .28, .17, .20)]; s._feelers()
        s.nos = s.front([(.62, -9.7), (1.12, -10.6), (1.38, -11.8), (1.22, -13.1)]); s.split = s.front([(1.22, -13.0), (1.02, -13.9), (.66, -14.9), (.26, -15.8), (.06, -16.5)])          # nostril slits, and the split of the upper lip that runs up into them
        s.folds = [(np.r_[s.front([(1.85, -13.6), (2.5, -11.4)]), s.side([(3.6, -8.8), (.2, -6.9), (-3.0, -4.7), (-5.0, -2.6)])], .20), (np.r_[s.front([(1.85, -15.3)]), s.side([(6.6, -13.4), (3.2, -11.7), (-.6, -9.4), (-3.9, -6.4), (-5.6, -3.4)])], .22), (s.side([(7.2, -16.0), (3.4, -14.2), (-.4, -12.0), (-3.8, -9.0), (-6.0, -5.0)]), .16)]
        s.lidf = [(np.r_[s.front([(4.5, 1.0), (5.7, 2.35), (7.3, 2.85), (9.0, 2.2)]), s.side([(-2.1, 1.0), (-3.3, -.5), (-3.9, -1.7)])], .26, 1.0), (np.r_[s.front([(4.0, 2.0), (5.3, 3.6), (7.2, 4.15), (9.0, 3.3)]), s.side([(-2.6, 2.2), (-3.9, 1.7), (-5.0, 1.6)])], .20, 1.2), (np.r_[s.front([(4.7, -1.8), (6.0, -3.0), (7.6, -3.3), (9.1, -2.7)]), s.side([(-2.6, -2.0)])], -.10, .7)]
        s.scars = [(s.front([(-2.7, 10.9), (-3.5, 8.9), (-4.3, 7.0), (-5.5, 5.3)]), .10), (s.front([(4.5, -5.2), (4.0, -7.1), (3.1, -8.8)]), .085), (s.front([(-1.7, 3.4), (-.9, 2.3), (.2, 1.6)]), .07), (s.side([(-1.6, 12.8), (-3.6, 13.2), (-5.4, 12.4)]), .08)]          # not mirrored
        s.fine = [s.front(q) for q in ([(.75, 12.6), (.70, 10.8), (.85, 9.0)], [(1.7, 12.2), (1.55, 10.2), (1.95, 8.2)], [(2.0, 6.9), (1.95, 5.2), (2.15, 3.4)], [(2.6, 5.5), (2.55, 4.0), (2.75, 2.4)], [(2.2, -1.0), (2.75, -3.0), (2.75, -5.4)], [(2.9, -1.4), (3.55, -3.2), (3.7, -5.0)], [(4.8, -6.6), (3.9, -8.4), (2.9, -9.9)], [(6.3, -5.9), (5.0, -7.9), (3.7, -9.7)])] + [s.side(q) for q in ([(-3.9, -.1), (-5.0, .9), (-6.0, 2.2)], [(-4.0, -.8), (-5.3, -.8), (-6.5, -.3)], [(-3.9, -1.5), (-5.1, -2.4), (-6.1, -3.8)], [(1.6, -7.8), (-1.0, -6.0), (-3.6, -4.0)], [(2.6, -12.9), (-.8, -10.8), (-3.8, -7.8)], [(-2.0, 6.6), (-3.8, 8.6), (-6.2, 9.4)], [(-1.2, 9.9), (-3.4, 11.2), (-6.6, 11.6)])]
        s.furrow = [(s.front([(.9, 8.0), (2.3, 8.75), (4.1, 8.5), (6.2, 7.3)]), .085), (s.front([(1.0, 9.5), (2.2, 10.0), (3.9, 9.7)]), .06), (s.front([(2.7, 11.9), (4.0, 11.9), (5.2, 11.1)]), .05)]
        s.temple = [s.side([(-4.6, 1.6), (-3.4, 5.4), (-3.4, 9.0), (-4.2, 12.4)]), s.side([(-5.6, 1.8), (-5.8, 6.2), (-6.2, 10.6), (-7.0, 14.0)])]; s.base = base
    def _feelers(s):
        """Where the forty feelers stand: root, direction, length, bend and thickness. The two sides are not mirror images."""
        rng = np.random.default_rng(21); s.feel = []; fr = lambda *q: s.front(q); sd_ = lambda *q: s.side(q)
        rows = [(fr((1.35, -14.2), (1.65, -15.1), (1.85, -13.9), (1.95, -15.7)), (.8, .7, -.25), (7, 10)), (sd_((9.2, -13.2), (8.4, -15.2), (7.3, -12.2), (6.5, -14.3), (5.1, -11.2), (4.2, -13.3), (2.8, -10.0)), (1, .42, -.22), (11, 18)), (sd_((.6, -6.2), (-1.7, -8.4)), (1, .35, -.1), (6, 9)), (fr((3.0, 7.7), (4.7, 7.0), (6.3, 6.1), (7.8, 4.8)), (.35, .85, .75), (7, 12)), (sd_((-3.2, 3.6)), (1, .5, .6), (6, 8)), (fr((.7, -18.1), (1.3, -17.7)), (.3, .7, -.9), (4, 6))]
        for sd in (1, -1):
            for R, d, (a, b) in rows:
                for p in R: q = p + rng.normal(0, .22, 3) * A(0, 1, 1); s.feel.append(dict(root=q, sd=sd, dir=unit(unit(d) + rng.normal(0, .16, 3)) * A(sd, 1, 1), len=rng.uniform(a, b), bend=rng.uniform(.10, .34), r=rng.uniform(.036, .055), bump=rng.uniform(.75, 1.15) * (.72 if b < 11 else 1)))
        for q, r in zip(s.feel, snap(s.base, np.array([q['root'] for q in s.feel]))): q['root'] = r * A(q.pop('sd'), 1, 1)
    def eye_frame(s, P, side): X = E_AX * (M if side < 0 else 1); l = (P - EYE * A(side, 1, 1)) @ X.T; r = np.linalg.norm(l, axis=1); return l, r, np.degrees(np.arctan2(l[:, 0], l[:, 1])), np.degrees(np.arcsin(np.clip(l[:, 2] / np.maximum(r, 1e-6), -1, 1)))
    def lid_edges(s, az):
        """Upper and lower lid edge, degrees above the middle of the eye, from inner corner (-58) to outer corner (55)."""
        t = np.clip((az + 58) / 113, 0, 1); return t, lerp(-10, -11, t) + 31 * np.sin(np.pi * t ** .86) ** .74, lerp(-11, -12, t) - 13.5 * np.sin(np.pi * t ** 1.15) ** .75
    def form(s, P, open=True):
        """Bone and big soft shapes: brow crest, temple, cheekbone, hollow of the cheek, jaw, lips, sockets."""
        d = s.base0(P)
        for sd in (1, -1):
            F = A(sd, 1, 1)
            stroke(d, P, s.crest * F, [1.4, 2.0, 2.3, 2.3, 2.0, 1.8, 1.4], [0, .16, .44, .66, .66, .45, .15]); stroke(d, P, s.cheek * F, [1.0, 1.5, 1.8, 1.8, 1.4], [0, .42, .78, .78, .3])
            un = 1 + .10 * sd; stroke(d, P, s.gut * F, [.7, 1.0, 1.1, 1.2, 1.2, 1.0], np.array([.05, -.26, -.36, -.38, -.30, -.05]) * un); stroke(d, P, s.muscle * F, [.8, 1.0, 1.0, .9, .8], np.array([.06, .26, .34, .30, .05]) / un)
            for c, r, h in s.knob: q = P - c * F; near_ = P[:, 1] > -6.5; d -= h * (un if h > .4 else 2 - un) * near_ * np.exp(-(q[:, 0] / r[0]) ** 2 - (q[:, 2] / r[2]) ** 2) * smooth(-6.5, -3, P[:, 1])
            d += .55 * np.exp(-(((P - A(9.4, -5.8, 7.2) * F) / A(4.0, 3.6, 3.6)) ** 2).sum(1)) + .75 * np.exp(-(((P - A(5.6, .8, -9.4) * F) / A(3.4, 3.6, 2.4)) ** 2).sum(1))          # temple, hollow of the cheek
            stroke(d, P, s.jaw * F, [1.0, 1.3, 1.5, 1.8, 1.9, 1.5], [.1, .3, .4, .55, .5, .15]); stroke(d, P, s.ridge * F * A(1.2, 1, 1), [.8, .75, .7, .7, .75, .7], [0, .07, .15, .16, .13, .03])
            d = smin(d, ellip(P, A(.98, 11.0, -15.1) * F, (1.12, 1.55, 2.1), axes(z=A(.16 * sd, .2, 1), y=(.2 * sd, 1, -.2))), 1.7)                                                          # lip lobes
        lip = Tube([(-1.9, 8.6, -16.7), (-1.1, 10.1, -17.45), (0, 10.7, -17.7), (1.1, 10.1, -17.45), (1.9, 8.6, -16.7)], (0, 0, 1), [.50, .62, .66, .62, .50], [.55, .62, .64, .62, .55], m=24); d = smin(d, lip(P), .9); d = smin(d, ellip(P, (0, 8.8, -18.1), (1.15, 1.6, 1.0)), 1.2)
        d = smin(d, s.stub(P), 4.5); stroke(d, P, s.keel, [.7, .9, 1.0, 1.05, 1.05, 1.0, .8], [.02, .26, .46, .56, .55, .42, .1])
        for sd in (1, -1):
            m = ((P - EYE * A(sd, 1, 1)) ** 2).sum(1) < 64
            if m.any(): l, r, az, el = s.eye_frame(P[m], sd); D = smax(d[m], -ellip(l, (-.3, EYE_R + 1.6, .0), (3.8, 2.2, 3.0)), 3.0); d[m] = smin(D, ellip(l, (0, 0, .1), (EYE_R + LID + .3, EYE_R + LID, EYE_R + LID + .12)), 1.5)
        return d
    def field(s, P, halo=True):
        d = s.form(P); form = d.copy()
        for sd in (1, -1):
            F = A(sd, 1, 1); wob = 1 + .06 * sd; near_ = np.abs(P[:, 0] - 7 * sd) < 14
            for L, h in s.folds: stroke(d, P, L * F, np.r_[.6, np.full(len(L) - 2, 1.35), 1.0], np.r_[.03, np.full(len(L) - 2, h), .1] * wob, "fold", side=(0, .2, 1))
            for L, h, r in s.lidf: stroke(d, P, L * F * A(1, 1, 1), np.r_[.5, np.full(len(L) - 2, r), .8], abs(h) * (np.r_[.08, np.ones(len(L) - 4), .8, .4, 0] if h > 0 else np.r_[.15, np.ones(len(L) - 3), .6, .1]), "fold", side=(0, 0, 1 if h > 0 else -1))
            for i, (L, h) in enumerate(s.furrow): stroke(d, P, L * F + A(0, 0, .16 * sd * (1 - i)), [.5, .8, .8, .5][:len(L)] if len(L) == 4 else [.5, .7, .5], np.r_[.02, np.full(len(L) - 2, h), .02], "fold", side=(0, .3, 1))
            for L in s.temple: stroke(d, P, L * F, [.9, 1.3, 1.3, 1.0], [.14, .12, .07, 0], "soft")
            for j, L in enumerate(s.fine): stroke(d, P, L * F + A(0, 0, .12 * math.sin(j * 2.1 + sd)), [.4, .62, .4], [.02, .075 * (1 + .3 * math.sin(j * 1.7 + 2 * sd)), .02], "fold", side=(.4 * sd, 0, 1))
            m = ((P - EYE * F) ** 2).sum(1) < 30
            if m.any():
                l, r, az, el = s.eye_frame(P[m], sd); D = d[m]; t, up, lo = s.lid_edges(az); deg = math.pi / 180 * EYE_R; above, below = (el - up) * deg, (lo - el) * deg; fr = smooth(-.3, .8, l[:, 1]) * smooth(4.4, 3.2, r); wide = smooth(-80, -52, az) * smooth(78, 48, az)
                line = lambda q, w: smooth(-.02, .16, q) * np.exp(-np.maximum(q, 0) / w) - .8 * np.exp(-((q + .02) / .085) ** 2)                                                      # a soft crease with a low swelling beside it, no jumps
                for at, h in ((.36, .05), (.74, .035)): D -= fr * wide * h * line(above - at * (1 + .1 * np.sin(az * .07 + sd)), .3)                                                # fine lines on the lid
                for at, h in ((.5, .06), (.98, .05)): D -= fr * wide * h * line(below - at * (1 + .15 * np.sin(az * .06)), .5)
                floor = EYE_R + 4.6 * (smooth(-52, -76, az) + smooth(49, 72, az)); ends = np.maximum(np.maximum(-57 - az, az - 54), 0) * deg; hole = np.maximum(np.maximum(smax(above, below, .2) + .45 * ends + .5 * np.clip(r - 3.6, 0, None) * np.maximum(smooth(-46, -58, az), smooth(44, 56, az)), np.maximum(floor - r, -l[:, 1])), r - EYE_R - 2.6); D = smax(D, -hole, .20); d[m] = smax(D, EYE_R + .06 - r, .05)      # towards both corners the floor of the slit climbs to the skin
            for c, r in zip(s.pits[0 if sd > 0 else 1], s.pit_r[0 if sd > 0 else 1]):                                       # sensing pits: small oval dents, each a little different
                m = np.abs(P[:, 2] - c[2]) < 1.0
                if m.any(): e = (P[m] - c) / A(r * .85, r * 1.2, r * 1.25); q = np.sqrt((e * e).sum(1)); d[m] += r * .75 * np.clip(1 - q * q, 0, 1) ** 1.2 - r * .09 * np.exp(-((q - 1.2) / .4) ** 2)
            stroke(d, P, s.nos * F + A(.36 * sd, 0, 0), .62, .20, taper=.25); stroke(d, P, s.split * F, [.5, .75, .85, .8, .6], [0, -.16, -.26, -.24, -.12]); stroke(d, P, s.split * F, [.22, .30, .34, .34, .3], [-.12, -.32, -.42, -.42, -.3], "line"); stroke(d, P, s.split * F + A(.55 * sd, 0, 0), [.6, .9, .9, .8, .5], [0, .14, .20, .15, 0]); n = s.nos * F; mid = (n[1] + n[2]) / 2; ax = unit(n[3] - n[0]); inn = unit(A(-.3 * sd, -1, .4)); bow = A(.16 * sd, 0, 0)
            hole = Tube([mid - inn * .8, mid, mid + inn * 1.6, mid + inn * 3.2], ax, [.12, .10, .20, .3], [1.55, 1.55, 1.1, .6], m=12); q = P - bow * (1 - (((P - mid) @ ax) / 1.7) ** 2).clip(0, 1)[:, None]; d = smax(d, -hole(q), .18)      # nostril slit, slightly bowed
        for L, w in s.scars: stroke(d, P, L, w * 3.2, [0, .035, .035, 0] if len(L) == 4 else [0, .035, 0]); stroke(d, P, L, w * 1.5, [0, -.075, -.075, 0] if len(L) == 4 else [0, -.075, 0])
        ax = np.abs(P[:, 0]); zm = np.interp(ax, [0, .35, .8, 1.4, 2.0, 2.6, 3.2, 4], [-16.25, -16.5, -16.70, -16.80, -16.84, -16.80, -16.66, -16.4])                                                        # mouth line: a small notch in the middle, corners turned up
        slot = np.maximum(np.abs(P[:, 2] - zm) - .10 * smooth(7.6, 9.6, P[:, 1]), 7.6 - P[:, 1]); d = smax(d, -slot, .3)
        stroke(d, P, [(0, 12.9, -15.6), (0, 12.6, -16.2), (0, 12.1, -16.9)], [.3, .5, .6], [0, -.12, -.22])
        for q in s.feel:                                                                   # each feeler stands in its own small bump
            v = P - q['root']; m = (np.abs(v) < .7).all(1)
            if m.any(): e = np.linalg.norm(v[m], axis=1) / (.24 * q['bump']); d[m] -= .11 * q['bump'] * np.exp(-e * e) - .03 * np.exp(-((e - 1.7) / .5) ** 2)
        if halo:
            for H in s.halo:
                m = (P[:, 0] - H.hub[0]) * H.side > -12.2
                if not m.any(): continue
                e, r = H.field(P[m]); near_ = smooth(1.3, .5, form[m]) * smooth(6, 9, r); e = e + lerp(lerp(-.045, .045, smooth(4.3, 6.8, r)) + .6 * smooth(6.4, 7.9, r), .10, near_); e = smax(e, np.minimum(r - 7.7, form[m] - .8), .4); d[m] = sminv(d[m], e, .5 + 2.6 * smooth(9, 1, r))      # only the root and a low ridge where the sheet leaves the skull
            for sd in (1, -1): F = A(sd, 1, 1); d = smax(d, -Tube([HUB * F + A(1.2 * sd, 3.0, .5), HUB * F + A(.2 * sd, .8, .1), HUB * F + A(-1.6 * sd, -1.4, -.4), HUB * F + A(-4.0 * sd, -2.4, -.8)], (.25 * sd, 0, 1), [.6, .36, .36, .4], [2.0, 1.55, 1.1, .7], m=16)(P), .9); stroke(d, P, [HUB * F + A(-.6 * sd, 1.5, 2.3), HUB * F + A(-.5 * sd, 1.9, .6), HUB * F + A(-.4 * sd, 1.7, -1.4), HUB * F + A(-.8 * sd, 1.2, -2.8)], .95, [.05, .34, .3, .05])      # ear opening
        return d
    def small(s):
        """Places with small shapes that need the finest cells, and how far around each: pits, feeler bumps, nostrils, mouth, lids."""
        x = np.linspace(-3.3, 3.3, 60); zm = np.interp(np.abs(x), [0, .35, .8, 1.4, 2.0, 2.6, 3.2, 4], [-16.25, -16.5, -16.70, -16.80, -16.84, -16.80, -16.66, -16.4]); L = [(np.concatenate(s.pits), .75), (np.array([q["root"] for q in s.feel]), .55), (s.front(np.stack([x, zm], 1)), .55), (np.stack([np.zeros(20), np.linspace(13.3, 12.6, 20), np.linspace(-13, -16.5, 20)], 1), .6)] + [(curve(q, 60)[0], .3) for q, _ in s.scars]
        for sd in (1, -1): L += [(curve(s.nos * A(sd, 1, 1), 30)[0], .7), (curve(s.split * A(sd, 1, 1), 30)[0], .6)] + [(curve(q[0] * A(sd, 1, 1), 60)[0], .55) for q in s.lidf] + [(curve(q[0] * A(sd, 1, 1), 90)[0], .42) for q in s.folds]
        return [(cKDTree(P), r) for P, r in L]
    def cell(s, P):
        """Cell size wanted at P for the fine head: .06 cm where there are small shapes, .12 on the muzzle, round the eyes and at the ear root, .24 elsewhere."""
        if not hasattr(s, "_tiny"): s._tiny = s.small()
        R = np.abs(P[:, 0]); e = np.linalg.norm(np.stack([R, P[:, 1], P[:, 2]], 1) - EYE, axis=1); r = np.hypot(R - HUB[0], P[:, 2] - HUB[2]); c = np.full(len(P), .24); c[(P[:, 1] > 7) | (e < 6)] = .12; c[(r < 8.6) & (np.abs(P[:, 1] + 4) < 5)] = .12; c[e < 3.9] = .06; near = np.where(c > .06)[0]
        for t, rad in s._tiny: near = near[c[near] > .06]; c[near[np.isfinite(t.query(P[near], distance_upper_bound=rad + .12, workers=8)[0])]] = .06
        return c
    def mesh(s, h=.2, size=None): return mesh(s.field, A(-23, -24, -27), A(23, 19, 25), h, size=size, lmax=5, say="head")

def eyeballs():
    """Stand-in balls for the grey looks."""
    import scipy.spatial as sp; i = np.arange(9000) + .5; z = 1 - 2 * i / 9000; p = math.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); S = np.stack([r * np.cos(p), r * np.sin(p), z], 1); T = sp.ConvexHull(S).simplices; n = np.cross(S[T[:, 1]] - S[T[:, 0]], S[T[:, 2]] - S[T[:, 0]]); f = (n * S[T].mean(1)).sum(1) < 0; T[f] = T[f][:, ::-1]; out = []
    for sd in (1, -1):
        X = E_AX * (M if sd < 0 else 1); l = S @ X.T; iris = l[:, 1] > math.cos(math.radians(40)); pup = (np.abs(l[:, 0]) < .36) & (np.abs(l[:, 2]) < .11) & (l[:, 1] > 0); c = np.full((len(S), 3), .16); c[iris] = (.22, .13, .07); c[pup] = .01; out.append((S * EYE_R + EYE * A(sd, 1, 1), T, c))
    return out
CLAY = (.36, .33, .30)
def look(V, Q, path, W=760, extra=(), views=None):
    S = Scene([(V, Q, CLAY)] + eyeballs() + list(extra), ndir=60); pics, lab = [], []
    for n, e, t, f, sun in views or VIEWS: pics.append(S.view(persp(e, t, f), W, W, sun=sun, bg=(.05, .06, .09))); lab.append(n)
    sheet(path, pics, 3, lab)
KEY = (-.8, .55, .75)
VIEWS = [("front, from 90 cm", (0, 90, 0), (0, 0, 0), 62, KEY), ("three-quarter", (112, 128, 8), (0, 0, -1), 33, KEY), ("side", (170, 0, -2), (0, 0, -1), 33, KEY), ("face", (0, 90, -1), (0, 0, -1), 28, KEY), ("face 3/4", (74, 92, 6), (0, 2, -1), 21, KEY), ("face side", (120, 6, -2), (0, 1, -1), 21, KEY)]
if __name__ == "__main__":
    import sys; out = sys.argv[1] if len(sys.argv) > 1 else "look/alien/_head.jpg"; h = float(sys.argv[2]) if len(sys.argv) > 2 else .25; face = len(sys.argv) > 3 and sys.argv[3] == "face"
    t = time.time(); H = Head(); fine = lambda P: np.where((np.linalg.norm(P - EYE * np.sign(P[:, :1] + 1e-9) ** A(1, 0, 0), axis=1) < 4.2) | (P[:, 1] > 9), h / 2, h); V, Q = H.mesh(h / 2, size=fine); look(V, Q, out, views=VIEWS[3:] if face else None, extra=[(*q.sheet(.4)[:2], CLAY) for q in H.halo]); print(f"{time.time() - t:.0f} s")
