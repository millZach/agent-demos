"""Paints her skin into the UV maps of the head, everything measured in centimetres on the real surface.
py/bin/python person/tex.py [size]  -> person/out/tex/{face,back}_{colour.png, height.exr(16 bit png), gloss.png}
colour: soft albedo (sRGB png). height: 16-bit, .5 = 0, full range +-.05 cm. gloss png: R roughness, G wet film, B thinness/lip mask"""
import os, sys, time
import numba as nb, numpy as np, cv2
import ictface, pose
from scipy.interpolate import CubicSpline
nb.set_num_threads(4)
LM = [1225, 1888, 1052, 367, 1719, 1722, 2199, 1447, 966, 3661, 4390, 3927, 3924, 2608, 3272, 4088, 3443, 268, 493, 1914, 2044, 1401, 3615, 4240, 4114, 2734, 2509, 978, 4527, 4942, 4857, 1140, 2075, 1147, 4269, 3360, 1507, 1542, 1537, 1528, 1518, 1511, 3742, 3751, 3756, 3721, 3725, 3732, 5708, 5695, 2081, 0, 4275, 6200, 6213, 6346, 6461, 5518, 5957, 5841, 5702, 5711, 5533, 6216, 6207, 6470, 5517, 5966]


@nb.njit(parallel=True, fastmath=True)
def raster(uv, tris, tuv, P, N, S):
    """per texel: position, normal, mask"""
    pos = np.zeros((S, S, 3), np.float32); nor = np.zeros((S, S, 3), np.float32); ok = np.zeros((S, S), np.uint8)
    for t in nb.prange(len(tris)):
        a, b, c = uv[tuv[t, 0]] * S - .5, uv[tuv[t, 1]] * S - .5, uv[tuv[t, 2]] * S - .5; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9:
            continue
        for y in range(max(0, int(min(a[1], b[1], c[1])) - 1), min(S, int(max(a[1], b[1], c[1])) + 3)):
            for x in range(max(0, int(min(a[0], b[0], c[0])) - 1), min(S, int(max(a[0], b[0], c[0])) + 3)):
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d; e = 1.2 / max(abs(d) ** .5, 1)
                if u < -e or v < -e or u + v > 1 + e:
                    continue
                w = 1 - u - v; ok[y, x] = 1
                for i in range(3):
                    pos[y, x, i] = P[tris[t, 0], i] * w + P[tris[t, 1], i] * u + P[tris[t, 2], i] * v; nor[y, x, i] = N[tris[t, 0], i] * w + N[tris[t, 1], i] * u + N[tris[t, 2], i] * v
    return pos, nor, ok


@nb.njit(inline="always")
def h3(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF; return (h ^ (h >> 15)) & 0xFFFFFFFF


@nb.njit(inline="always")
def r3(i, j, k, s):
    return h3(i, j, k, s) / 4294967295.0


@nb.njit(parallel=True, fastmath=True)
def noise(P, f, octv, seed):
    """fractal value noise, about -1 to 1. f: waves per cm (x, y, z)"""
    n = P.shape[0]; o = np.empty(n, np.float32)
    for q in nb.prange(n):
        a = 0.; g = 1.; m = 0.; fx, fy, fz = P[q, 0] * f[0], P[q, 1] * f[1], P[q, 2] * f[2]
        for k in range(octv):
            x, y, z = fx + 17.3 * k + 100, fy + 9.1 * k + 100, fz + 31.7 * k + 100; i, j, l = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); x -= i; y -= j; z -= l; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z); s = 0.
            for d in range(8):
                dx, dy, dz = d & 1, (d >> 1) & 1, d >> 2; s += (x if dx else 1 - x) * (y if dy else 1 - y) * (z if dz else 1 - z) * r3(i + dx, j + dy, l + dz, seed + k)
            a += g * (s * 2 - 1); m += g; g *= .55; fx *= 2.03; fy *= 2.03; fz *= 2.03
        o[q] = a / m * 1.6
    return o


@nb.njit(parallel=True, fastmath=True)
def cells(P, c, seed):
    """Worley: nearest and second distance in cell units, two random numbers of the nearest cell"""
    n = P.shape[0]; o = np.empty((n, 4), np.float32)
    for q in nb.prange(n):
        x, y, z = P[q, 0] / c + 100, P[q, 1] / c + 100, P[q, 2] / c + 100; i, j, l = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); a = b = 9.; r = t = 0.
        for di in range(-1, 2):
            for dj in range(-1, 2):
                for dl in range(-1, 2):
                    u, v, w = i + di, j + dj, l + dl; e = (u + r3(u, v, w, seed) - x) ** 2 + (v + r3(u, v, w, seed + 1) - y) ** 2 + (w + r3(u, v, w, seed + 2) - z) ** 2
                    if e < a:
                        b = a; a = e; r = r3(u, v, w, seed + 3); t = r3(u, v, w, seed + 4)
                    elif e < b:
                        b = e
        o[q, 0] = a ** .5; o[q, 1] = b ** .5; o[q, 2] = r; o[q, 3] = t
    return o


def S(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def blob(P, c, r):
    r = np.broadcast_to(np.asarray(r, float), 3); return np.exp(-(((P - c) / r) ** 2).sum(1)).astype(np.float32)


def outline(pts, closed, n=400):
    p = np.asarray(pts, float); p = np.vstack([p, p[:1]]) if closed else p; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return CubicSpline(t, p, bc_type="periodic" if closed else "natural")(np.linspace(0, t[-1], n))


def signed(poly, P, box=(-4.5, 4.5, -7, 6), k=100):
    """signed distance (cm, inside positive) to a polygon in the front view"""
    x0, x1, y0, y1 = box; im = np.zeros((int((y1 - y0) * k), int((x1 - x0) * k)), np.uint8); cv2.fillPoly(im, [np.round((poly[:, :2] - [x0, y0]) * k).astype(np.int32)], 1); d = (cv2.distanceTransform(im, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - im, cv2.DIST_L2, 5)) / k
    from scipy.ndimage import map_coordinates
    return map_coordinates(d.astype(np.float32), [np.clip((P[:, 1] - y0) * k, 0, d.shape[0] - 1), np.clip((P[:, 0] - x0) * k, 0, d.shape[1] - 1)], order=1)


def paint(P, N, v, freckles=True, cav=0.):
    """P: points on the neutral head in cm. Returns linear colour, height in cm, roughness, wet film, lip mask. cav: how much darker and duller the pores are (only for her own maps; the skin builder makes real pores and takes the colour without them)"""
    L = v[LM]; n = len(P); X, Y, Z = P.T; C = np.empty((n, 3), np.float32); C[:] = (.585, .372, .285); front = S(-1, 4, Z)
    # the two pigments: m = melanin (0 none), b = blood
    n1, n2, n3, n4 = noise(P, (.35,) * 3, 3, 1), noise(P, (1.1,) * 3, 3, 11), noise(P, (4.,) * 3, 3, 21), noise(P, (14.,) * 3, 2, 31); b = .16 * n1 + .16 * n2 + .13 * n3 + .05 * n4; m = .10 * noise(P, (.5,) * 3, 3, 41) + .07 * noise(P, (3.,) * 3, 3, 51) + .04 * noise(P, (18.,) * 3, 2, 55)
    for s in (-1, 1):
        ck = np.array([s * 4.6, .3 + .25 * s, 8.0]); brk = 1 + .55 * n2 + .45 * n3; b += .62 * blob(P, ck, (2.1, 1.7, 2.6)) * brk + .30 * blob(P, ck + [s * 1.2, 1.0, -1.2], (2., 1.2, 2.2)) * brk                    # cheeks
        out, inn = L[36 if s < 0 else 45], L[39 if s < 0 else 42]; mid = (out + inn) / 2
        b += .34 * blob(P, mid + [0, .0, 0], (1.9, .75, 1.6)) + .28 * blob(P, inn, (.55, .5, .8)); m += .16 * blob(P, mid + [-.35 * s, -1.0, 0], (1.5, .5, 1.6)) + .10 * blob(P, mid + [0, .8, 0], (1.7, .5, 1.6))    # lids and the shadow under the eye
        w = L[31 if s < 0 else 35]; b += .62 * blob(P, w + [s * .55, .15, -.4], (.55, .75, .9)); b += .75 * S(6.2, 7.6, s * X) * S(-2.8, .0, Y) * S(5.8, 3.6, Y) * S(4.5, 1.5, Z)                            # wings of the nose, ears
    tip = L[30]; b += .58 * blob(P, tip, (1.15, .95, 1.3)) + .18 * blob(P, L[28], (.7, 1.6, 1.)) + .30 * blob(P, L[8] + [0, 1.0, .4], (1.5, 1.0, 1.4)); b -= .20 * blob(P, L[27] + [0, 3.2, 0], (4., 2.4, 3)); m += .13 * blob(P, L[27] + [0, 3.2, 0], (5., 2.6, 4))
    b -= .12 * blob(P, L[51] + [0, .6, 0], (2.2, .7, 1.4)); blue = sum(blob(P, (L[39 if s < 0 else 42] + [.7 * s, -.85, -.2]), (1.0, .42, 1.1)) for s in (-1, 1)); neck = S(-8.2, -11.5, Y - .35 * Z + 2); m += .12 * neck; b += .10 * neck
    # fine red threads of vessels on cheeks and wings
    wv = P + .12 * np.stack([noise(P, (3.,) * 3, 2, 61), noise(P, (3.,) * 3, 2, 62), noise(P, (3.,) * 3, 2, 63)], 1); vs = np.abs(noise(wv, (2.6,) * 3, 2, 64)); th = S(.045, .0, vs) * S(.05, .5, noise(P, (.9,) * 3, 2, 65)); zone = sum(blob(P, np.array([s * 3.9, -.2, 8.6]), (1.9, 1.4, 2)) + blob(P, L[31 if s < 0 else 35] + [s * .5, .1, 0], (.6, .6, .8)) for s in (-1, 1)); b += .30 * th * np.clip(zone, 0, 1)
    # freckles: three sizes, in clusters, thick on nose and cheeks, thinner on forehead, chin, neck, trunk
    fz = np.clip(1.0 * sum(blob(P, np.array([s * 3.9, .8, 8.2]), (2.9, 1.7, 3.2)) for s in (-1, 1)) + .95 * blob(P, L[29], (1.6, 1.7, 2.)) + .42 * blob(P, L[27] + [0, 2.8, 0], (4.4, 2.3, 4)) + .22 * front * S(-7.5, -5, Y) + .20 * S(-13, -15, Y) + .05, 0, 1.1)
    fz = fz * np.clip(.75 + .75 * noise(P, (.8,) * 3, 2, 71) + .35 * noise(P, (2.4,) * 3, 2, 72), 0, 1.6); jag = np.stack([noise(P, (13.,) * 3, 3, s) for s in (73, 74, 75)], 1); fr = np.zeros(n, np.float32)
    for size, seed, much, dark, warp in ((.17, 81, .78, .80, .036), (.24, 91, .70, .72, .050), (.40, 101, .52, .50, .085), (.10, 111, .70, .40, .018), (.21, 117, .55, .55, .050), (.66, 127, .40, .34, .15)):
        c = cells(P + jag * warp, size, seed); rad = .10 + .38 * c[:, 3] ** 2.2; have = S(0, .12, fz * much - c[:, 2]); fr = 1 - (1 - fr) * (1 - have * dark * (.18 + .82 * ((c[:, 2] * 7919) % 1) ** 1.3) * S(rad * 1.75, rad * .05, c[:, 0]))
    lipo = outline(L[48:60], True); lipi = outline(L[60:68], True); ld = signed(lipo, P); fro = S(6.5, 8.5, Z); lj = ld + .035 * noise(P, (4., 4., 4.), 3, 121); lip = S(-.07, .10, lj) * fro; fr *= 1 - .8 * lip
    moles = [((-5.9, -3.0, 7.0), .11, .9), ((1.55, -1.9, 11.0), .07, .75), ((3.3, 5.6, 9.3), .08, .7), ((-2.3, -5.2, 9.2), .06, .7), ((5.6, -1.2, 7.4), .10, .8), ((-4.4, -11.8, 2.0), .13, .85), ((2.2, -13.2, 3.4), .10, .8)]; mo = np.zeros(n, np.float32); hm = np.zeros(n, np.float32)
    for c, r, d in moles:
        q = v[:9409][np.argmin(((v[:9409] - c) ** 2).sum(1))]; e = np.linalg.norm(P - q, axis=1) * (1 + .12 * jag[:, 0]); mo = np.maximum(mo, d * S(r * 1.15, r * .6, e)); hm += .018 * S(r, 0, e)
    fr = fr * freckles; mo = mo * freckles
    m = m + 1.05 * fr + 1.05 * mo; b = np.clip(np.where(b > .15, .15 + (b - .15) * .60, b), -.25, .9); m = np.clip(m, -.2, 3)
    C *= np.exp(-b[:, None] * np.array([.10, .62, .50], np.float32)) * np.exp(-m[:, None] * np.array([.42, .78, 1.12], np.float32)); C *= 1 - blue[:, None] * np.array([.20, .10, .03], np.float32)
    # lips: darker and redder, paler at the border, fine vertical folds
    la = noise(P, (9., 1.6, 3.), 3, 131); lc = np.array([.47, .185, .165], np.float32) * (1 + .13 * la[:, None] + .10 * n3[:, None]) * np.exp(-.22 * fr[:, None]); lk = (lip * (.80 + .12 * n2))[:, None]; C = C * (1 - lk) + lc * lk
    # brows: a soft shadow of short hairs under the skin
    for s in (0, 1):
        q = outline(L[17:22] if s == 0 else L[22:27], False, 60); d = np.min(np.stack([(X - a[0]) ** 2 + (Y - a[1]) ** 2 for a in q[::3]]), 0) ** .5; C *= 1 - (.32 * S(.52, .05, d) * fro)[:, None]
    import hair; sm_ = S(-.2, 2.2, hair.line(P)) * hair.front(P) * (P[:, 1] > -5) * ~hair.ears(P) * ~((P[:, 1] < .9) & (P[:, 2] > -1.5)); C *= 1 - (.58 * sm_)[:, None]                             # the scalp in the shade of wet hair
    # ---- relief in cm
    H = np.zeros(n, np.float32); oily = np.clip(blob(P, L[30] + [0, .8, 0], (1.6, 2.2, 2)) + .8 * blob(P, L[27] + [0, 3, 0], (3.2, 2.4, 3)) + .5 * blob(P, L[8] + [0, 1., 0], (1.4, 1, 1.4)), 0, 1); ckz = sum(blob(P, np.array([s * 3.2, 0, 9.]), (2.2, 2.2, 2.5)) for s in (-1, 1)); pz = np.clip(.35 + .9 * oily + .8 * ckz, 0, 1.3) * (1 - lip)
    hole = np.zeros(n, np.float32)
    for size, seed, dep in ((.052, 201, .0042), (.075, 211, .0062), (.038, 221, .0022)):
        c = cells(P, size, seed); r = .22 + .22 * c[:, 3]; pk = pz * S(.25, .55, c[:, 2] + .3 * pz) * S(r, r * .2, c[:, 0]) * (.5 + .5 * c[:, 3]); H -= dep * pk; hole = hole + dep / .0062 * pk
    wp = P + .02 * jag; c = cells(wp * np.array([1, 1.25, 1], np.float32), .085, 231); H -= .0022 * S(.16, .0, c[:, 1] - c[:, 0]) * (1 - lip); c = cells(wp, .040, 241); H -= .0009 * S(.2, .0, c[:, 1] - c[:, 0]); H += .0016 * noise(P, (22.,) * 3, 3, 251) + .0050 * noise(P, (4.5,) * 3, 3, 252) + .005 * noise(P, (1.3,) * 3, 2, 253) * (1 - lip)

    def folds(u, k, sharp, seed, wander=.5):
        """thin furrows: valleys of a wave of u (cm) with k per cm"""
        q = u * k + wander * noise(P, (.9,) * 3, 2, seed); q = np.abs(q - np.round(q)) * 2; return S(sharp, 0, q)
    for s in (-1, 1):                                          # round the eye: fans at the outer corner, fine curved lines below
        out, inn = L[36 if s < 0 else 45], L[39 if s < 0 else 42]; q = P - out; r = np.hypot(q[:, 0] * s, q[:, 1]) + .2; an = np.arctan2(q[:, 1], q[:, 0] * s + .4); br = np.clip(.5 + .9 * noise(P, (1.6,) * 3, 2, 261 + s), 0, 1)
        H -= .0105 * folds(an, 2.6, .20, 265 + s, .30) * S(.25, .8, r) * S(3.0, 1.2, r) * S(1.15, .5, np.abs(an + .12)) * br * front
        mid = (out + inn) / 2; e = np.hypot((X - mid[0]) / 1.75, (Y - mid[1] - .55) / 1.35); under = S(.95, 1.15, e) * S(1.9, 1.35, e) * S(.35, -.25, Y - mid[1]) * front; H -= .0060 * folds(e * 1.5 + .16 * n2, 3.3, .24, 271 + s, .35) * under * (.45 + .55 * br); H -= .0016 * folds(X * s + .5 * Y + .05 * n3, 5.5, .34, 275 + s, 2.2) * under * np.clip(.4 + 1.2 * noise(P, (3.,) * 3, 2, 277 + s), 0, 1)
        lid = S(1.0, .7, e) * S(.35, .7, Y - mid[1]) * front; H -= .0032 * folds(Y - .1 * X * s, 11., .3, 281 + s, .8) * lid
    fh = S(4.9, 6.2, Y) * S(11, 9., Y) * S(5.8, 3.5, np.abs(X)) * front; H -= .0085 * folds(Y + .035 * X * X * .3, .95, .11, 291, .30) * fh * np.clip(.55 + .8 * noise(P, (.5,) * 3, 2, 292), 0, 1); H -= .0032 * folds(Y, 4.2, .18, 293, .9) * fh * np.clip(noise(P, (.8,) * 3, 2, 294), 0, 1)
    H -= .009 * S(.05, .0, np.abs(X - .55 - .10 * (Y - 4.6) - .05 * n2)) * S(3.6, 4.3, Y) * S(5.9, 5.0, Y) * front; H -= .006 * S(.045, 0, np.abs(X + .45 + .12 * (Y - 4.5))) * S(3.8, 4.3, Y) * S(5.4, 4.8, Y) * front                          # between the brows
    nk = S(-8.0, -9.6, Y - .30 * Z + 2); H -= .012 * folds(Y - .28 * Z + .10 * n1, .42, .07, 301, .35) * nk; H -= .0040 * folds(Y - .3 * Z, 3.2, .22, 303, 1.) * nk * br
    H -= .0080 * folds(X * (1 + .05 * (Y - L[62, 1])) + .06 * n3, 6.5, .30, 311, .8) * lip * (.4 + .6 * np.clip(.5 + la, 0, 1)); H += .010 * S(.10, 0, np.abs(ld + .02)) * fro * .6; H += hm
    sc = P - np.array([-3.1, 6.9, 9.3]); sd = np.abs(sc[:, 1] - .35 * sc[:, 0] + .04 * n3); scar = S(.05, .0, sd) * S(.62, .35, np.abs(sc[:, 0])) * front; H -= .007 * scar; C = C * (1 - .30 * scar[:, None]) + .30 * scar[:, None] * np.array([.68, .50, .42], np.float32)
    # ---- shine
    R = .44 - .11 * oily + .06 * noise(P, (1.4,) * 3, 3, 401) + .04 * n4 - .12 * lip; drop = noise(P * np.array([1.9, .42, 1.2], np.float32), (1.,) * 3, 3, 411); W = S(-.12, .22, drop + .30 * oily + .25 * ckz + .15 * front - .08) * (.55 + .45 * S(-.3, .5, n2)); W = np.maximum(W, .75 * lip); W = np.maximum(W, sum(.9 * S(.30, .02, np.abs(np.hypot((X - (L[a, 0] + L[b_, 0]) / 2) / 1.30, (Y - (L[a, 1] + L[b_, 1]) / 2) / .55) - 1)) * front for a, b_ in ((36, 39), (42, 45))))
    import os; from scipy.spatial import cKDTree; tf = f"{ictface.HERE}/out/trail.npy"
    if os.path.exists(tf):                                     # the thin wet way of the drop that ran down
        pa = np.load(tf); d, i = cKDTree(pa).query(P, distance_upper_bound=.25); i = np.minimum(i, len(pa) - 1); u = i / len(pa); wd = .055 + .040 * u + .012 * np.sin(u * 40); k = np.where(np.isfinite(d), S(wd * 1.25, wd * .8, np.where(np.isfinite(d), d, 9)), 0) * S(0, .12, u) * (.55 + .45 * S(-.35, .1, n2 + .5 * u)); W = np.maximum(W, .98 * k); R = R - .20 * k; C = C * (1 - .15 * k)[:, None]; H = H + .0055 * k
    # inside of the ears: rim, inner fold with its fork, hollow
    s_ = np.sign(X); ear = S(.15, .7, np.abs(X) - np.interp(Y, [-3, 0, 2, 4], [6.0, 6.6, 7.0, 7.4])) * S(-2.4, -1.6, Y) * S(3.6, 3.0, Y) * S(-1.6, -1.0, Z) * S(2.6, 1.9, Z)
    if ear.max() > 0:
        a, b_ = (Z - .35 + .16 * (Y - 1)) / 1.25, (Y - 1.0) / 2.1; r = np.hypot(a, b_) + .03 * n3; th = np.arctan2(b_, -a); back = S(-1.9, -1.2, th) * S(2.5, 1.9, th); fold = np.exp(-((r - .60) / .085) ** 2) * back; fork = np.exp(-((r - .60 + .55 * (th - 1.0)) / .07) ** 2) * S(.9, 1.2, th) * S(1.9, 1.6, th); groove = np.exp(-((r - .78) / .06) ** 2) * back; hollow = S(.48, .18, np.hypot(a + .02, b_ + .16))
        flap = np.exp(-(((a + .62 * -1) / .20) ** 2 + ((b_ + .20) / .20) ** 2)); H = H + ear * (.080 * flap + .060 * fold + .040 * fork - .050 * groove - .060 * hollow); C = C * (1 - ear * (.36 * groove + .66 * hollow))[:, None] * np.stack([np.ones(n), 1 - .10 * ear * hollow, 1 - .10 * ear * hollow], 1)
    under_hair = S(-.45, .45, hair.line(P)) * hair.front(P) * (P[:, 1] > -5) * ~hair.ears(P); W = W * (1 - .92 * under_hair); R = R + .16 * under_hair              # the window's shine on wet skin between the roots read as grey hair
    if cav:
        hole = np.clip(hole, 0, 1); C = C * (1 - cav * hole[:, None] * np.float32([.8, 1., 1.05])); R = R + .35 * cav * hole
    return np.clip(C, .004, .9), H, np.clip(R, .2, .7), np.clip(W, 0, 1), lip


def run(name, lo, hi, size, v):
    d = ictface.data(); st = np.concatenate([[0], np.cumsum(d["count"])]); tr, tu = [], []
    for i in range(lo, hi):
        f, u = d["loops"][st[i]:st[i + 1]], d["uvloops"][st[i]:st[i + 1]]
        for k in range(1, len(f) - 1):
            tr.append((f[0], f[k], f[k + 1])); tu.append((u[0], u[k], u[k + 1]))
    tr, tu = np.array(tr, np.int32), np.array(tu, np.int32); uv = d["uv"].astype(np.float64); print(name, "uv", uv[tu].min((0, 1)), uv[tu].max((0, 1))); uv = uv - np.floor(uv[tu].min((0, 1)) + 1e-4); N = pose.normals(v, np.vstack([pose.tri(0, 11144)])); t = time.time()
    P, Nn, ok = raster(uv, tr, tu, v.astype(np.float64), N, size); k = ok > 0; out = np.zeros((size, size, 8), np.float32); idx = np.flatnonzero(k.ravel()); print("texels", len(idx), f"{time.time() - t:.0f} s", flush=True); PP = P.reshape(-1, 3)[idx]; NN = Nn.reshape(-1, 3)[idx]; res = np.zeros((size * size, 8), np.float32)
    for a in range(0, len(idx), 3000000):
        s = slice(a, a + 3000000); C, H, R, W, lip = paint(PP[s], NN[s], v, cav=.38); res[idx[s]] = np.column_stack([C, H, R, W, lip, np.ones(len(C))])
    res = res.reshape(size, size, 8); q = f"{ictface.HERE}/out/tex"; os.makedirs(q, exist_ok=True); bad = (~k).astype(np.uint8)
    for _ in range(6):                                          # bleed over the borders of the map
        kk = 1 - bad; w = cv2.blur(kk.astype(np.float32), (5, 5)); f = cv2.blur(res * kk[..., None], (5, 5)) / np.maximum(w, 1e-6)[..., None]; g = (bad > 0) & (w > 0); res[g] = f[g]; bad[g] = 0
    res = res[::-1]; C = res[..., :3]; sr = np.where(C <= .0031308, C * 12.92, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - .055); cv2.imwrite(f"{q}/{name}_colour.png", (np.clip(sr, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]); H = res[..., 3]; print("height range", H[res[..., 7] > 0].min(), H.max())
    cv2.imwrite(f"{q}/{name}_height.png", (np.clip(H / .1 + .5, 0, 1) * 65535).astype(np.uint16)); g = np.clip(res[..., [4, 5, 6]], 0, 1); cv2.imwrite(f"{q}/{name}_gloss.png", (g * 255 + .5).astype(np.uint8)[..., ::-1]); s = 1024; os.makedirs("/root/work/beats/look/person", exist_ok=True)
    cv2.imwrite(f"/root/work/beats/look/person/tex_{name}.jpg", np.hstack([cv2.resize((np.clip(sr, 0, 1) * 255).astype(np.uint8)[..., ::-1], (s, s), interpolation=cv2.INTER_AREA), cv2.cvtColor((np.clip(cv2.resize(H, (s, s), interpolation=cv2.INTER_AREA) / .03 + .6, 0, 1) * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), cv2.resize((g * 255).astype(np.uint8), (s, s))])); print(name, f"{time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    z = int(sys.argv[1]) if len(sys.argv) > 1 else 2048; v = ictface.mix(pose.ids(), {}).astype(float); run("face", 0, 9230, z, v); run("back", 9230, 11144, z // 2, v)
