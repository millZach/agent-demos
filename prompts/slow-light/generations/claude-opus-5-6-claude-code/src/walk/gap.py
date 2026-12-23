"""The gap in the ledge: a corner of the edge has broken out along two old joints, and the blocks that fell lie below it as four big steps. System Python, through walk/build.py gap [--px 2].
Writes tex/walk_gap.npz (rock, the ledge's top around it, pebbles, places for hanging beards) and tex/walk_gap_h.npz (heights, which route.cut hands to everyone: feet, plants, floor).
The rock that still stands is the lead's own wall (land/cliffs.py), point for point, so it joins at the borders."""
import inspect, math, time
import numpy as np, cv2
from numba import njit, prange
import carve as C, skins as K, route as R, crust as CR
from skins import S, M, N, fbm, fbm3, smooth, mix, BONE, WET
from noise import p3
BOX = (-2.25, 4.05, 5.75, 11.25, -6.62, .44)
FEET = np.array([(.50, 5.10), (.51, 6.43), (.80, 7.10), (.78, 7.74), (1.06, 8.33), (.98, 8.98), (1.23, 9.60), (1.12, 10.49), (1.13, 11.9)])          # where our feet go (take/path.py PLANT)
TREAD = [(6.95, 0.0), (7.80, -1.22), (8.62, -2.62), (9.45, -4.02), (10.25, -5.22)]
# fallen blocks: name, middle x, y, top z, half sizes across, along, up, turn, tip forward, tip sideways (degrees), top of the block in the bed table (metres above the floor), number
BLOCKS = [("step2", .93, 8.17, -2.62, .96, .57, .84, 7, -2.0, 1.5, 4.92, 11), ("step3", .80, 8.96, -4.02, 1.10, .63, .82, -9, -1.5, -2.0, 3.70, 12), ("step4", 1.28, 9.79, -5.22, .86, .56, .66, 13, -3.0, 2.0, 2.48, 13),
          ("left high", -1.18, 7.98, -2.10, .60, .74, 1.20, 21, 5, 13, 3.70, 14), ("left mid", -.92, 9.06, -4.45, .68, .56, .80, -24, -6, -9, 4.92, 15), ("left low", -.52, 10.12, -5.42, .44, .36, .36, 37, 8, 5, 2.48, 16), ("lean", 2.78, 9.30, -3.25, .72, .17, 1.45, 9, 17, -4, 4.90, 17), ("right low", 3.30, 10.05, -5.25, .52, .46, .52, -31, -9, 12, 3.70, 18),
          ("black jam", -.22, 7.42, -.80, .56, .40, .155, 16, 4, 23, 6.00, 19), ("black foot", 2.42, 10.28, -5.50, .60, .50, .165, 28, -15, 9, 6.00, 20), ("black bit", 1.62, 8.02, -2.36, .27, .33, .145, -34, 9, -14, 6.00, 21), ("far", -1.70, 10.35, -5.62, .34, .40, .30, 12, 4, -8, 1.30, 22)]
TONGUE = np.array([(2.95, 7.35), (3.10, 8.45), (2.72, 8.93), (2.05, 9.10), (1.50, 9.16), (1.15, 9.07), (1.05, 8.80), (1.32, 8.32), (1.40, 7.92), (1.48, 7.50), (1.95, 7.22)])                              # the slab of black rock that hangs over the gap on our right
RT = None
# ---------------------------------------------------------------- the wall as the lead made it
def lead_wall():
    import cliffs as W
    src = inspect.getsource(W.wall); old = "        b = min(b + 3, len(Q) - 1); q, n, ss, rm"; assert src.count(old) == 1, "land/cliffs.py wall() has changed"
    src = src.replace(old, "        b = min(b + 3, len(Q) - 1)\n        if np.hypot(Q[a:b + 1, 0] - .9, Q[a:b + 1, 1] - 8.2).min() > 4.5: continue\n        q, n, ss, rm"); ns = dict(W.__dict__); exec(src, ns)
    return ns["wall"](S.LIP, 0.0, 6.0, 1.0, 77, lambda x, y: S.ledge(x, y), RT=W.ledge_table(), dip=False, back=1.9, lean=.06, facets=.02, lid=lambda x, y: S.ledge_top(x, y, np.maximum(S.ledge(x, y), 0)), full=True)
def wall_table(zs):
    """How far the wall stands out from the edge line, its colour and frost, by height and place along the edge."""
    f = K.ROOT / "out" / "walk" / f"wall_{len(zs)}_{zs[0]:.2f}.npz"
    if f.exists(): z = np.load(f); return z["w"], z["o"], z["c"], z["f"]
    W, O, Cc, F = [], [], [], []
    for P, c, fr, nr in lead_wall():
        P, c, fr = P[:nr].astype(float), c[:nr], fr[:nr]; q = S.near(P[..., 0], P[..., 1], S.LIP); out = q[..., 0] * q[..., 2]; w = q[..., 1].mean(0)
        for j in range(P.shape[1]): z = np.maximum.accumulate(P[:, j, 2]) + 1e-6 * np.arange(nr); W.append(w[j]); O.append(np.interp(zs, z, out[:, j])); Cc.append(np.stack([np.interp(zs, z, c[:, j, a]) for a in range(3)], -1)); F.append(np.interp(zs, z, fr[:, j]))
    i = np.argsort(W); W = np.array(W)[i]; k = np.r_[True, np.diff(W) > 1e-5]; r = W[k], np.array(O)[i][k].T.astype("f4"), np.array(Cc)[i][k].transpose(1, 0, 2).astype("f4"), np.array(F)[i][k].T.astype("f4"); f.parent.mkdir(parents=True, exist_ok=True); np.savez(f, w=r[0], o=r[1], c=r[2], f=r[3]); return r
def beds():
    import cliffs as W
    return W.ledge_table()                                                                      # borders above the floor, kind, how far it stands out, hard or not
def broken(us, zs, seed, amp=.10, lo=.32, hi=1.05, ends=(-2.3, 11.3)):
    """A freshly broken face seen from the front: beds and blocks that stand out or are gone (metres, + is out), with open cracks between."""
    r = np.random.default_rng(seed); Z, kind, _, hard = beds(); e, h = [], []
    for a, b, k in zip(Z[:-1], Z[1:], hard):
        cut = [a] + ([a + (b - a) * r.uniform(.32, .68)] if k and b - a > .55 else []) + [b]
        for p, q in zip(cut[:-1], cut[1:]): e.append(p); h.append(k)
    e = np.array(e + [Z[-1] + 1]) - 6.0; U, V = np.meshgrid(us, zs); u, v = U + .030 * fbm(U, V, .30, 4, seed + 1), V + .022 * fbm(U, V, .55, 3, seed + 2) + .006 * fbm(U, V, .09, 3, seed + 3); L = np.clip(np.searchsorted(e, v) - 1, 0, len(h) - 1); o = np.zeros(U.shape)
    for i in range(len(h)):
        m = L == i; r = np.random.default_rng([seed, i])
        if not m.any(): continue
        g = [ends[0] - r.uniform(.1, .8)]
        while g[-1] < ends[1] + .1: g.append(g[-1] + r.uniform(lo, hi))
        g = np.array(g); j = np.clip(np.searchsorted(g, u[m]) - 1, 0, len(g) - 2); base = r.normal(0, amp * .55, len(g)) - (.085 if not h[i] else 0) - (r.random(len(g)) < .14) * amp * 1.3; t = r.normal(0, .10, len(g)); mid = (g[j] + g[j + 1]) / 2; d = np.minimum(u[m] - g[j], g[j + 1] - u[m]); dz = np.minimum(v[m] - e[L[m]], e[L[m] + 1] - v[m]); open_ = r.uniform(.2, 1, len(g))[j]; o[m] = base[j] + t[j] * (u[m] - mid) - .045 * open_ * np.exp(-(d / .012) ** 2) - .022 * np.exp(-(dz / .010) ** 2) - .016 * np.exp(-(np.minimum(d, dz) / .030) ** 2)
    return cv2.GaussianBlur(o.astype("f4"), (0, 0), max(.0052 / (zs[1] - zs[0]), .45)).astype(float)
@njit(parallel=True, cache=True, fastmath=True)
def _insitu(d, xs, ys, zs, out, ci, cf, O, top, yb, xr, xl, yf, xr2, t1):
    for k in prange(len(zs)):
        z = zs[k]
        for j in range(len(ys)):
            for i in range(len(xs)):
                c = ci[j, i]; o = O[k, c] * (1 - cf[j, i]) + O[k, c + 1] * cf[j, i]; a = min(o - out[j, i], top[j, i] - z); rock = max(yb[k, i] - ys[j], xs[i] - xr[k, j], xl[k, j] - xs[i]); low = min(t1[j, i] - z, max(yf[k, i] - ys[j], xs[i] - xr2[k, j])); d[k, j, i] = min(a, max(rock, low))
@njit(parallel=True, cache=True, fastmath=True)
def _block(d, who, o, dx, c, T, h, sh, cn, cd, rec, amp, lam, sd, idn):
    """One broken block: a leaning box with soft beds eaten back, corners gone, sides broken in steps."""
    nz, ny, nx = d.shape; r = math.sqrt(h[0] ** 2 + h[1] ** 2 + h[2] ** 2) + .05; lo = [max(0, int((c[a] - r - o[a]) / dx)) for a in range(3)]; hi = [min(n, int((c[a] + r - o[a]) / dx) + 2) for a, n in enumerate((nx, ny, nz))]; nr = len(rec)
    for k in prange(lo[2], hi[2]):
        for j in range(lo[1], hi[1]):
            for i in range(lo[0], hi[0]):
                x, y, z = o[0] + i * dx - c[0], o[1] + j * dx - c[1], o[2] + k * dx - c[2]; u, v, w = T[0, 0] * x + T[0, 1] * y + T[0, 2] * z, T[1, 0] * x + T[1, 1] * y + T[1, 2] * z, T[2, 0] * x + T[2, 1] * y + T[2, 2] * z
                e0, e1, e2 = h[0] - abs(u + sh[0] * v + sh[1] * w), h[1] - abs(v + sh[2] * w), h[2] - abs(w); m = min(e0, e1, e2)
                if m < -.08 or m <= d[k, j, i] - .08: continue
                n = p3(u / .46 + sd, v / .46, w / .17, 7) + .5 * p3(u / .20 + sd, v / .20, w / .08, 8); n = .65 * math.floor(n * 3.4 + .5) / 3.4 + .35 * n; q = (w + h[2]) / (2 * h[2]) * (nr - 1); a = min(max(int(q), 0), nr - 2); b = q - a; s = rec[a] * (1 - b) + rec[a + 1] * b - amp * n; t = p3(u / .60 + sd, v / .60, sd * .37, 9) + .4 * p3(u / .22 + sd, v / .22, sd * .7, 10); t = (.8 * math.floor(t * 3 + .5) / 3 + .2 * t) * lam
                m = min(e0 - s, e1 - s, e2 + t)
                for q_ in range(len(cd)): m = min(m, cd[q_] - (cn[q_, 0] * u + cn[q_, 1] * v + cn[q_, 2] * w) - .5 * amp * n)
                if m > d[k, j, i]: d[k, j, i] = m; who[k, j, i] = idn
def turn(yaw, tip, side):
    a, b, c = (math.radians(v) for v in (yaw, tip, side)); Z = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]); Y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]]); return (Z.T @ X @ Y).T                        # world to block
def put(V, who, c, T, h, seed, idn, k0, amp=.030, lam=.030, cuts=4):
    r = np.random.default_rng(900 + seed); n = r.normal(size=(cuts, 3)); n /= np.linalg.norm(n, axis=1, keepdims=True); d = np.abs(n) @ np.array(h) * r.uniform(.66, .92, cuts); Z, _, _, hard = beds(); w = np.linspace(k0 - 2 * h[2], k0, 160); i = np.clip(np.searchsorted(Z, w) - 1, 0, len(hard) - 1); rec = np.where(hard[i] > 0, 0.0, .055) + .012 * np.sin(w * 31 + seed); rec = np.convolve(np.pad(rec, 2, mode="edge"), np.ones(5) / 5, "valid") if h[2] > .2 else rec * .2
    _block(V.d, who, np.array(V.o), V.dx, np.asarray(c, float), T, np.array(h, float), r.normal(0, .06, 3), n, d, rec, amp, lam, float(seed) * 1.37, idn)
@njit(parallel=True, cache=True)
def _above(d, zs):
    """Height of the highest solid cell in each column, between cells."""
    nz, ny, nx = d.shape; H = np.full((ny, nx), -9.0, np.float32)
    for j in prange(ny):
        for i in range(nx):
            for k in range(nz - 2, -1, -1):
                if d[k, j, i] > 0: a, b = d[k, j, i], d[k + 1, j, i]; H[j, i] = zs[k] + (zs[1] - zs[0]) * (a / (a - b) if b < 0 else 1); break
    return H
@njit(parallel=True, cache=True)
def _ball(H, r, sign):
    """Rolls a ball of r cells over a height picture (from above: sign 1 raises, -1 lowers)."""
    ny, nx = H.shape; o = np.empty_like(H); n = int(r); B = np.empty((2 * n + 1, 2 * n + 1), np.float32)
    for a in range(2 * n + 1):
        for b in range(2 * n + 1): e = r * r - (a - n) ** 2 - (b - n) ** 2; B[a, b] = math.sqrt(e) if e >= 0 else -1
    for j in prange(ny):
        for i in range(nx):
            m = -1e9
            for a in range(2 * n + 1):
                jj = min(max(j + a - n, 0), ny - 1)
                for b in range(2 * n + 1):
                    if B[a, b] < 0: continue
                    v = sign * H[jj, min(max(i + b - n, 0), nx - 1)] + B[a, b]
                    if v > m: m = v
            o[j, i] = sign * (m - r)
    return o
def fillet(H, r, dx): return _ball(_ball(H, r / dx, 1.0) / dx * dx, r / dx, -1.0)
@njit(parallel=True, cache=True, fastmath=True)
def _fill(d, who, zs, F, H, idn):
    for k in prange(len(zs)):
        for j in range(d.shape[1]):
            for i in range(d.shape[2]):
                if F[j, i] > H[j, i] + .004 and zs[k] > H[j, i] - .03: v = F[j, i] - zs[k]; 
                else: continue
                if v > d[k, j, i]: d[k, j, i] = v; who[k, j, i] = idn
@njit(parallel=True, cache=True, fastmath=True)
def _under(d, who, zs, F, idn):
    """The floor goes on under what hangs over it."""
    for k in prange(len(zs)):
        for j in range(d.shape[1]):
            for i in range(d.shape[2]):
                v = F[j, i] - zs[k]
                if v > d[k, j, i]: d[k, j, i] = v; who[k, j, i] = idn
@njit(parallel=True, cache=True, fastmath=True)
def _slab(d, who, zs, e, zt, zb, amp, xs, ys, idn):
    for k in prange(len(zs)):
        z = zs[k]
        for j in range(len(ys)):
            for i in range(len(xs)):
                if e[j, i] < -.12 or z > zt[j, i] + .1 or z < zb[j, i] - .1: continue
                n = p3(xs[i] / .34, ys[j] / .34, z / .12, 21) + .5 * p3(xs[i] / .13, ys[j] / .13, z / .05, 22); n = .6 * math.floor(n * 3 + .5) / 3 + .4 * n; f = (zt[j, i] - z) / max(zt[j, i] - zb[j, i], .05); m = min(e[j, i] - amp * n - .05 * max(f - .55, 0.0) / .45, zt[j, i] - z, z - zb[j, i])
                if m > d[k, j, i]: d[k, j, i] = m; who[k, j, i] = idn
@njit(parallel=True, cache=True, fastmath=True)
def _rough(d, who, xs, ys, zs, top, calm, dirt):
    """Fine shape of every broken face, none on the ledge's own top, little where feet have worn it."""
    for k in prange(len(zs)):
        z = zs[k]
        for j in range(len(ys)):
            for i in range(len(xs)):
                a = d[k, j, i]
                if a > .05 or a < -.05: continue
                f = min(max((top[j, i] - z - .02) / .08, 0.0), 1.0) if who[k, j, i] == 0 else 1.0
                if f == 0: continue
                x, y = xs[i], ys[j]; s = .45 if who[k, j, i] == dirt else 1.0; c = calm[j, i]; d[k, j, i] = a + f * s * (.0130 * p3(x / .21, y / .21, z / .13, 31) * (1 - .6 * c) + .0065 * p3(x / .075, y / .075, z / .05, 32) * (1 - .8 * c) + .0032 * p3(x / .030, y / .030, z / .022, 33) * (1 - .85 * c))
@njit(parallel=True, cache=True, fastmath=True)
def _soften(d, lim):
    """Rounds off what is smaller than a cell, so edges do not come out as stairs."""
    nz, ny, nx = d.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx): d[k, j, i] = min(max(d[k, j, i], -lim), lim)
    for k in prange(nz):
        for j in range(ny):
            p = d[k, j, 0]
            for i in range(1, nx - 1): q = d[k, j, i]; d[k, j, i] = .25 * p + .5 * q + .25 * d[k, j, i + 1]; p = q
        for i in range(nx):
            p = d[k, 0, i]
            for j in range(1, ny - 1): q = d[k, j, i]; d[k, j, i] = .25 * p + .5 * q + .25 * d[k, j + 1, i]; p = q
    for j in prange(ny):
        for i in range(nx):
            p = d[0, j, i]
            for k in range(1, nz - 1): q = d[k, j, i]; d[k, j, i] = .25 * p + .5 * q + .25 * d[k + 1, j, i]; p = q
def inside(poly, X, Y, V):
    """Metres inside an outline seen from above."""
    m = np.zeros(X.shape, "u1"); cv2.fillPoly(m, [np.round((poly - [V.x[0], V.y[0]]) / V.dx).astype("i4")], 1); a, b = cv2.distanceTransform(m, cv2.DIST_L2, 5), cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); return cv2.GaussianBlur((a - b).astype("f4"), (0, 0), 1.5) * V.dx
def to_feet(x, y): return np.min([np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]) for a, b in zip(FEET[:-1], FEET[1:]) for t in [np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)]], 0)
# ---------------------------------------------------------------- putting it together
XBAND = (-1.80, 3.62); YEND = 11.08; BACK = 6.93                                                    # our rock runs from here to here along the edge, and out to here; where the back of the notch stands
def notch(x, y, s=None):
    """Metres into the notch, seen from above (positive where the ledge has broken away)."""
    s = S.ledge(x, y) if s is None else s; return np.minimum(np.minimum(s + .45, y - BACK), 2.25 + .18 * (y - 6.9) - x)
def flake(X, Y, L, seed, high): b = N.blocks2(X, Y, L, seed, .9, .35, .8); return high * (b[..., 2] - .5) + .10 * L * (((b[..., 2] * 7.13) % 1 - .5) * (X - b[..., 0]) + ((b[..., 2] * 13.7) % 1 - .5) * (Y - b[..., 1])) / L - .5 * high * np.exp(-(b[..., 3] / .012) ** 2)
def wedge(H, X, Y, V, high, slope, step=.16):
    """Dirt and crumbs that collect at the foot of every riser: from the foot outwards it falls at a steady slope."""
    from scipy.ndimage import distance_transform_edt
    big = cv2.dilate(H, np.ones((5, 5), "u1")); r_ = int(.11 / V.dx) * 2 + 1; foot = ((big - H) > step) & (H - cv2.erode(H, np.ones((r_, r_), "u1")) < .13);                  # only where there is room to lie, not on the little ledges of a wall
    D, (J, I) = distance_transform_edt(~foot, return_indices=True); return np.where(D * V.dx < .8, H[J, I] + high[J, I] - slope * D * V.dx, -9).astype("f4")
def small_rocks(V, who, H, X, Y, seed=5):
    """What broke off with the big blocks: hand to chest sized pieces, most of them against the risers and at the sides, none where feet go."""
    r = np.random.default_rng(seed); feet = to_feet(X, Y); foot = cv2.dilate(H, np.ones((9, 9), "u1")) - H > .22; D = cv2.distanceTransform(1 - foot.astype("u1"), cv2.DIST_L2, 5) * V.dx; at = H > -8; out = []; full = np.zeros(X.shape, "u1"); s = S.ledge(X, Y)
    for n, lo, hi, reach, clear in ((34, .20, .40, .40, .62), (90, .10, .20, .26, .42), (150, .055, .10, .20, .34)):
        w = at * (s < -.2) * (np.exp(-(D / reach) ** 2) + .10 * (H < -5.6)) * smooth((feet - clear) / .15) * (Y < YEND - .5) * (X > XBAND[0] + .35) * (X < XBAND[1] - .35) * np.clip(.5 + 1.6 * fbm(X, Y, .7, 3, 71), .05, 2); w[:20] = 0; c = np.cumsum(w.ravel())
        for q in np.searchsorted(c, r.random(n) * c[-1]):
            j, i = divmod(int(q), X.shape[1])
            if full[j, i]: continue
            a = r.uniform(lo, hi) * .5; h = np.array([a, a * r.uniform(.6, .95), a * r.uniform(.35, .75)]); k = int(a / V.dx); box = H[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1]; z = float(np.percentile(box, 62)); 
            if z - H[j, i] > a: continue
            T = turn(r.uniform(0, 360), r.normal(0, 15), r.normal(0, 15)); idn = 30 + len(out); black = r.random() < .22; k0 = 5.95 if black else r.choice([4.85, 3.60, 2.40, 1.20, 5.60]); out.append((X[j, i], Y[j, i], z + h[2] * r.uniform(.45, .85), k0, h, T, idn)); put(V, who, out[-1][:3], T, h, 300 + len(out), idn, k0, amp=.10 * a, lam=.12 * a, cuts=5); cv2.circle(full, (i, j), int(1.1 * a / V.dx), 1, -1)
    return out
def in_place(V, X, Y):
    """The rock that still stands, in any box: the lead's own wall, the back and the right side of the notch, and the first step, which is the top of the hard pale bed."""
    q = S.near(X, Y, S.LIP); out, w = (q[..., 0] * q[..., 2]).astype(float), q[..., 1].astype(float); s = -out; ws, O, Cw, Fw = wall_table(V.z); k = np.interp(w, ws, np.arange(len(ws))); ci = np.minimum(k.astype(int), len(ws) - 2); cf = k - ci; one = lambda v: np.array([v])
    top = np.where(CR.within(X, Y, .02), CR.pick("z", X, Y), S.ledge_top(X, Y, np.maximum(s, 0))); shift = float((min(1.6, .035 * 6 + .08) * fbm(one(.9), one(7.8), 46., 4, 311) + .10 * fbm(one(.9), one(7.8), 7., 3, 312))[0]); zb = V.z + shift
    yb = BACK + .02 + broken(V.x, zb, 41, .10); xr = 2.27 + .18 * (V.y[None] - 6.9) - broken(V.y, zb, 42, .10); xl = np.full_like(xr, -99.0); yf = 7.84 + .25 * (V.x[None] - .9) + broken(V.x, zb, 43, .11); xr2 = 1.86 + .10 * (V.y[None] - 7.8) - broken(V.y, zb, 44, .10)
    feet = to_feet(X, Y); t1 = -1.115 + flake(X, Y, .62, 51, .055) + flake(X, Y, .21, 52, .022) + .02 * fbm(X, Y, .5, 4, 53) - .105 * np.exp(-(feet / .40) ** 2); _insitu(V.d, V.x, V.y, V.z, out, ci.astype("i4"), cf, O.astype(float), top, yb, xr, xl, yf, xr2, t1); return dict(out=out, s=s, ci=ci, cf=cf, O=O, Cw=Cw, Fw=Fw, top=top, shift=shift, feet=feet)
LOW = -.43                                                                                           # above this the rock is made again twice as fine: the broken edge and the ledge's top are close to our eyes and in the sun
def edge_part(px):
    """The upper forty centimetres of the break and the strip of ledge around it."""
    dx = .004 * px; V = C.Volume(-1.86, 3.68, 6.20, 9.92, -.47, .22, dx); X, Y = V.grid(); who = np.zeros(V.d.shape, "i2"); M_ = in_place(V, X, Y); s, top, feet = M_["s"], M_["top"], M_["feet"]; _rough(V.d, who, V.x, V.y, V.z, top, np.exp(-(feet / .24) ** 2), 29); _soften(V.d, .03); P, Q = V.skin(); nt, band, keepit = around(X, Y, s, dx)
    P, Q, _ = C.only(P, Q, cut(P, Q, V, s, nt, top, keepit) & (P[Q, 2].min(1) > LOW - .012)); n = C.normals(P, Q); d = paint(P, n, V, who, dict(X=X, Y=Y, s=s, top=top, feet=feet, F=np.full(X.shape, -9.0), look=None, nt=nt, ci=M_["ci"], cf=M_["cf"], out=M_["out"]), M_["O"], M_["Cw"], M_["Fw"], {}, M_["shift"], Q); return split(P, Q, d, "lip", "edge")
def around(X, Y, s, dx):
    """Metres into the notch, metres from it on the ledge, and which part of the ledge's top is ours."""
    nt = notch(X, Y, s); band = cv2.distanceTransform((nt < 0).astype("u1"), cv2.DIST_L2, 5) * dx + .10 * fbm(X, Y, .5, 3, 69); return nt, band, (band < .10) | ((s < .14) & (X > XBAND[0]) & (X < XBAND[1]))          # further in lies walk/crust.py's skin
def cut(P, Q, V, s, nt, top, keepit):
    m = (P[Q[:, 0]] + P[Q[:, 2]]) * .5; i, j = ((m[:, 0] - V.x[0]) / V.dx).round().astype(int).clip(0, len(V.x) - 1), ((m[:, 1] - V.y[0]) / V.dx).round().astype(int).clip(0, len(V.y) - 1); on = (s[j, i] > 0) & (nt[j, i] < .02) & (m[:, 2] > top[j, i] - .06); return np.where(on, keepit[j, i], (m[:, 0] > XBAND[0]) & (m[:, 0] < XBAND[1])) & (m[:, 1] < YEND) & (m[:, 2] > -6.55)
def split(P, Q, d, rock, ground):
    up = d.pop("up"); tq = up[Q].min(1) > .5; o = {}
    for name, sel in ((rock, ~tq), (ground, tq)):
        if sel.any(): p, f, u = C.only(P, Q, sel); o[name] = {"co": p, "face": f} | {k: v[u] for k, v in d.items() if k != "co"}
    return o
@njit(parallel=True, cache=True, fastmath=True)
def _plate(d, xs, ys, zs, e, zt, zb, edge, off):
    """A broken plate of thin beds: every bed ends at its own place along the ragged side, with an open crack between them."""
    nl = len(off)
    for k in prange(len(zs)):
        z = zs[k]
        for j in range(len(ys)):
            for i in range(len(xs)):
                t = zt[j, i] - z; b = z - zb[j, i]
                if e[j, i] < -.12 or t < -.03 or b < -.03: d[k, j, i] = -.03; continue
                x, y = xs[i], ys[j]
                if e[j, i] < .16:
                    w = t + .010 * p3(x / .32, y / .32, z / .3, 41) + .003 * p3(x / .05, y / .05, z / .05, 42); l = 0
                    while l < nl - 1 and w > edge[l + 1]: l += 1
                    dl = min(w - edge[l], edge[l + 1] - w); n = p3(x / .26 + l * 3.1, y / .26, l * 1.7, 43); n = .75 * math.floor(n * 4 + .5) / 4 + .25 * n; a = e[j, i] - off[l] - .040 * n - .012 * p3(x / .070 + l * 1.3, y / .070, l * .7, 44) - .004 * p3(x / .020, y / .020, z / .012, 45) - .010 * math.exp(-(dl / .0032) ** 2)
                else: a = 1.0
                d[k, j, i] = min(max(min(a, t, b), -.03), .03)
from scipy.ndimage import gaussian_filter
def slab_part(px):
    """The black plate that has slid out on our right and hangs over the way down. We pass its corner at arm's length."""
    dx = .003 * px; V = C.Volume(.86, 3.26, 7.06, 9.36, -.74, .10, dx); X, Y = V.grid(); r = np.random.default_rng(77); bare, up, chip, gone = S.lip_rock(X, Y, .3 + 0 * X, True); lay = plate_top(X, Y); e = inside(TONGUE, X, Y, V) + .034 * fbm(X, Y, .45, 4, 65) + .014 * fbm(X, Y, .10, 4, 66); zt = lay + .75 * up + .012 - .020 * smooth((.05 - e) / .05) * (.5 + fbm(X, Y, .2, 3, 70)); under = flake(X, Y, .34, 68, .050) + flake(X, Y, .12, 71, .018) + .018 * fbm(X, Y, .7, 4, 67) + .004 * fbm(X, Y, .05, 4, 72); zb = lay - .335 + under
    th = r.uniform(.010, .055, 14); edge = np.concatenate([[-.1], np.cumsum(th) - .03]); edge = np.append(edge[edge < .40], 9.0); off = r.normal(0, .020, len(edge) - 1) - .012 * (np.arange(len(edge) - 1) % 3 == 1); off[0] = .010; _plate(V.d, V.x, V.y, V.z, e.astype(float), zt.astype(float), zb.astype(float), edge, off); V.d[:] = gaussian_filter(V.d, .8, mode="nearest"); P, Q = V.skin();                 # thin spikes go, edges stay
    n = C.normals(P, Q); x, y, z = P.T; at = lambda A: S._pick(np.asarray(A, "f4"), x, y, V.x[0], V.y[0], dx, cv2.INTER_LINEAR).astype(float)
    f1, f2, f3, f4 = fbm3(P, .45, 5, 711), fbm3(P, .11, 5, 712, .6), fbm3(P, .028, 4, 713, .6), fbm3(P, .009, 3, 714, .6); t = at(zt) - z; side = 1 - smooth((n[:, 2] - .45) / .25) * smooth((.09 - t) / .04); P = P + n * (side * (.0016 * f3 + .0008 * f4))[:, None]; l = np.clip(np.searchsorted(edge, t + .010 * fbm3(P, .32, 4, 41)) - 1, 0, len(off) - 1); tone = np.random.default_rng(78).uniform(-.5, .5, len(off))[l]; col = np.array([.046, .038, .038]) * (1 + .34 * f1 + .30 * f2 + .22 * f3 + .5 * tone)[:, None]
    rust = smooth((f2 + .7 * f1 - .13) / .16); col = mix(col, np.array([.115, .058, .034]) * (1 + .4 * f3)[:, None], rust * .45); hol = hollow(P, n, Q, 6) / dx; col = mix(col, col * 1.7, smooth((-hol - .30) / 1.2) * .55); col = mix(col, col * .42, smooth((hol - .25) / 1.0) * .8); dusty = smooth((n[:, 2] - .55) / .3) * smooth(.40 + 1.3 * f2 + .4 * f1); col = mix(col, BONE * .60 * (1 + .15 * f3)[:, None], dusty * .75 * side); salt = np.exp(-((f1 + .35 * f2 - .16) / .020) ** 2) * (n[:, 2] < .4); col = mix(col, np.array([.33, .30, .26]), salt * .35)
    lc = np.array([.47, .385, .295]); g = 1 - side; damp = smooth((-n[:, 2] - .3) / .4) * smooth(.4 + 1.2 * f1) * .35; one = np.ones(len(P)); return {"slab": dict(co=P, face=Q, col=np.clip(mix(col, lc, g), .003, .85), wet=damp, bare=one, chip=at(chip) * g, own=one, mine=side, rocky=one)}, (V, e, lay)
def plate_top(x, y): return -.030 - .096 * ((x - 2.9) * -.64 + (y - 7.4) * .77)
def build(px=1.0, draft=None):
    from scipy.ndimage import binary_dilation
    import floor as FL
    t0 = time.time(); say = lambda m: print(f"  {m}, {time.time() - t0:.0f} s", flush=True); dx = .008 * px; R.GAP = False; R.FINE = True; V = C.Volume(*BOX, dx); X, Y = V.grid(); who = np.zeros(V.d.shape, "i2"); say(f"box {V.d.shape}")
    M_ = in_place(V, X, Y); out, s, ci, cf, O, Cw, Fw, top, shift, feet = (M_[k] for k in ("out", "s", "ci", "cf", "O", "Cw", "Fw", "top", "shift", "feet")); say("rock in place")
    info = {}
    for n, x, y, z, a, b, c, yaw, tip, side, k0, num in BLOCKS: T = turn(yaw, tip, side); h = np.array([a, b, c]); at = np.array([x, y, z]) - T.T @ np.array([0, 0, c]); put(V, who, at, T, h, num, num, k0, amp=.016 if c < .2 else .034, lam=.016 if c < .2 else .034, cuts=5 if c < .2 else 4); info[num] = (at, T, h, k0)
    say("big blocks"); H = _above(V.d, V.z)
    for p in small_rocks(V, who, H, X, Y): info[p[6]] = (np.array(p[:3]), p[5], p[4], p[3])
    say(f"{len(info)} blocks in all"); G, Fe = FL.broad(), FL.small_feet(); fl, look = FL.surface(X, Y, G, Fe); keep_floor = np.maximum(smooth((Y - 10.55) / .5), np.maximum(smooth((XBAND[0] + .40 - X) / .3), smooth((X - XBAND[1] + .40) / .3))); rough_ = flake(X, Y, .10, 61, .012) + .010 * fbm(X, Y, .22, 4, 62) + .004 * fbm(X, Y, .05, 3, 63)
    H = _above(V.d, V.z); H0 = np.maximum(H, -7.0); high = (.055 + .16 * smooth((feet - .30) / .45) * np.clip(.55 + 1.3 * fbm(X, Y, .6, 3, 64), .1, 1.6)).astype("f4"); D1 = wedge(H0, X, Y, V, high, .62); worn = -.03 * np.exp(-(feet / .45) ** 2); F = np.maximum(fl + (rough_ + worn) * (1 - keep_floor), np.where(D1 > -8, D1 + rough_, -9)); F = np.where(s > -.06, np.where(notch(X, Y, s) > .0, D1 + rough_, -9), F); F = F.astype("f4"); _fill(V.d, who, V.z, F, H0.astype("f4"), 29); _under(V.d, who, V.z, np.where(s < .0, fl, -9).astype("f4"), 29); say("dirt")
    H1 = _above(V.d, V.z)
    _rough(V.d, who, V.x, V.y, V.z, top, np.exp(-(feet / .24) ** 2), 29); _soften(V.d, .05); P, Qd = V.skin(); say(f"skin {len(Qd) / 1e6:.2f} M squares")
    nt, band, topkeep = around(X, Y, s, dx); side_ = (X > XBAND[0]) & (X < XBAND[1]); good = cut(P, Qd, V, s, nt, top, topkeep) & ((P[Qd, 2].min(1) < LOW) | (who_at(P, C.normals(P, Qd), V, who)[Qd[:, 0]] > 0)); P, Qd, _ = C.only(P, Qd, good); n = C.normals(P, Qd); say("cut to size")
    d = paint(P, n, V, who, dict(X=X, Y=Y, s=s, top=top, feet=feet, F=F, look=look, nt=nt, ci=ci, cf=cf, out=out), O, Cw, Fw, info, shift, Qd); say("painted")
    parts = split(P, Qd, dict(d), "rock", "ground"); parts |= edge_part(px); say("the broken edge"); import plate; parts |= plate.slab_part(px); say("the slab that hangs over"); parts |= CR.patch(XBAND); say("the skin of clay")
    at0 = (min(BOX[0], CR.BOX[0]) - .04, CR.BOX[2] - .04); cx, cy = np.meshgrid(np.arange(at0[0], max(BOX[1], CR.BOX[1]) + .06, .04), np.arange(at0[1], BOX[3], .04)); sc = S.ledge(cx, cy); nc = notch(cx, cy, sc); clear = np.where(sc > .02, (nc > -.02) | CR.covered(cx, cy, XBAND), (cx > XBAND[0] + .05) & (cx < XBAND[1] - .05) & (cy > BOX[2]) & (cy < YEND - .06)); swept = clear & ((nc > -.02) | (sc < .02) | (CR.pick("clay", cx, cy) < .5))
    more = pebbles(P, n, who_at(P, n, V, who), H1, V, feet, X, Y, s); more |= beards(); draft = px > 1.5 if draft is None else draft; K.keep.savez(K.ROOT / ("out/walk/gapd_h.npz" if draft else "tex/walk_gap_h.npz"), h=H1.astype("f4"), at=np.array([V.x[0], V.y[0], dx]), own=((nt > -.02) | (s < 0)) & side_ & (Y < YEND)); more |= {"cover": clear, "swept": swept, "cover_at": np.array([at0[0], at0[1], .04])}
    if draft: K.keep.savez(K.ROOT / "out/walk/walk_gapd.npz", **{f"{a}/{b}": K.small(b, v) for a, q_ in parts.items() for b, v in q_.items()}, **more)                       # a draft stays in my own folder: peek.py ... parts=gapd
    else: K.pack("gap", parts, more)
    say("gap done")
    for (x, y), nm in zip(FEET[2:], ("R tread 1", "L tread 1", "R tread 2", "L tread 3", "R tread 4", "L floor", "R floor")):
        if y < BOX[3]: print(f"    foot {nm} at ({x}, {y}): ground {S._pick(H1, np.array([x]), np.array([y]), V.x[0], V.y[0], dx, cv2.INTER_LINEAR)[0]:.2f}")
def who_at(P, n, V, who): i, j, k = (((P[:, a] - n[:, a] * .7 * V.dx - V.o[a]) / V.dx).round().astype(int).clip(0, len(g) - 1) for a, g in enumerate((V.x, V.y, V.z))); return who[k, j, i]
def hollow(P, n, Q, rounds=8):
    """How far a point lies in a corner (positive) or on an edge (negative), over a few centimetres."""
    N_ = len(P); cnt = np.bincount(Q.ravel(), minlength=N_) + 1e-9; A = P.astype(float).copy()
    for _ in range(rounds): c = A[Q].mean(1); A = np.stack([np.bincount(Q.ravel(), np.repeat(c[:, a], 4), N_) / cnt for a in range(3)], -1)
    return ((A - P) * n).sum(1)
def paint(P, n, V, who, g, O, Cw, Fw, info, shift, Q):
    """Colours and wetness of every point, and which of the two materials it takes (up = 1: ground, 0: rock)."""
    from scipy.ndimage import map_coordinates
    x, y, z = P.T; dx = V.dx; at = lambda A: S._pick(np.asarray(A, "f4"), x, y, V.x[0], V.y[0], dx, cv2.INTER_LINEAR).astype(float); idn = who_at(P, n, V, who); own = idn == 0; s, top, feet, F = at(g["s"]), at(g["top"]), at(g["feet"]), np.where(g["F"] > -8, g["F"], -7); f1, f2, f3, f4 = fbm3(P, .9, 5, 701), fbm3(P, .22, 5, 702, .6), fbm3(P, .06, 4, 703, .6), fbm3(P, .30, 4, 704, .6); lam = fbm3(P * np.array([.22, .22, 1.0]), .045, 4, 705, .6); flat = smooth((n[:, 2] - .55) / .30)
    Z, kind, _, hard = beds(); K_ = z + 6 + shift; tint = np.zeros(len(P))
    for num, (c, T, h, k0) in info.items():
        m = idn == num
        if m.any(): K_[m] = k0 - (h[2] - (P[m] - c) @ T[2]); tint[m] = (num * .377) % 1 - .5
    i = np.clip(np.searchsorted(Z, K_ + .035 * f2 + .012 * f3) - 1, 0, len(hard) - 1); col = M.KIND[np.asarray(kind)[i]] * (1 + .16 * f1 + .16 * f2 + .13 * lam + .10 * f3 + .22 * tint)[:, None]; soft = np.asarray(hard)[i] < 1; col = np.where(soft[:, None], mix(col, BONE, .20 + .35 * smooth((f1 + .1) / .4)), col)
    kz, kw = (z - V.z[0]) / dx, at(g["ci"] + g["cf"]); smp = lambda A: map_coordinates(A, [kz, kw], order=1, mode="nearest"); nat = own * smooth((.075 - (smp(O) - at(g["out"]))) / .04) * (z < top - .02); old = np.stack([smp(Cw[..., a]) for a in range(3)], -1); fresh = own * (1 - nat)
    col = mix(col, M.RUST * (.9 + .5 * f2)[:, None], fresh * smooth((f1 + .5 * f4 - .06) / .22) * .42 * (n[:, 2] < .6)); col = mix(col, M.PLUM * 1.7, fresh * smooth((-f1 + .4 * f4 - .10) / .22) * .40 * (n[:, 2] < .6)); col = mix(col, old, nat)
    # water that seeps out under the soft seams and runs down the old joint
    run = fbm3(P * np.array([1, 1, .10]), .26, 5, 706, .6) + .5 * fbm3(P * np.array([1, 1, .10]), .07, 4, 707, .6); damp = np.zeros(len(P))
    for zs_, a in ((-1.05, .8), (-2.28, 1.0), (-3.50, .9), (-4.68, .7)): t = zs_ - shift - z; damp = np.maximum(damp, a * (t > -.03) * np.exp(-np.clip(t, 0, 9) / .75) * smooth((run - .05 + .10 * np.exp(-np.clip(t, 0, 9) / .10)) / .16))
    damp = damp * (own | (idn == 29)) * (n[:, 2] < .75) * (1 - .6 * nat); col = mix(col, col * np.array([.40, .385, .39]), damp * .9); line = np.exp(-((damp - .22) / .09) ** 2) * own * (n[:, 2] < .7); col = mix(col, BONE * 1.15, line * .28)
    # dirt in the corners, dust on what lies flat, a dark polish where feet have always gone
    hol = hollow(P, n, Q); deep = smooth((hol / dx - .30) / 1.1); edge = smooth((-hol / dx - .35) / 1.0); col = mix(col, col * np.array([.50, .45, .42]), deep * .75 * (idn != 29)); col = mix(col, col * 1.18, edge * .5 * (idn != 29)); dust = flat * smooth(.42 + 1.1 * f2 + .5 * f1 + .5 * deep) * smooth((feet - .16) / .28); col = mix(col, BONE * .72 * (1 + .14 * f3)[:, None], dust * .66 * (idn != 29))
    walk = np.exp(-(feet / .23) ** 2) * smooth((n[:, 2] - .35) / .3) * smooth(.75 + .9 * f2); lipwear = np.exp(-(feet / .30) ** 2) * edge * (n[:, 2] > .1); walk = np.maximum(walk, lipwear * .8); col = mix(col, col * np.array([.44, .41, .395]), walk * .88 * (idn != 29))
    ground = idn == 29; look = g["look"] or {k_: np.zeros(g["X"].shape + ((3,) if k_ == "col" else ()), "f4") for k_ in ("col", "frost", "wet", "rubble", "own")}; kf = ground * np.maximum(smooth((y - 10.35) / .65), np.maximum(smooth((XBAND[0] + .40 - x) / .3), smooth((x - XBAND[1] + .40) / .3))); dirt = mix(BONE * .50, M.PALE * .72, smooth(.40 + .9 * f2 + .5 * f1)) * (1 + .14 * f3)[:, None]; dirt = mix(dirt, dirt * np.array([.62, .585, .56]), np.exp(-(feet / .30) ** 2) * .8); lc = np.stack([at(look["col"][..., a]) for a in range(3)], -1); col = np.where(ground[:, None], mix(dirt, lc, kf), col)
    shade = smooth((-3.1 - z) / 1.2) * smooth((feet - .55) / .45) * np.maximum(smooth((.25 - x) / .5), smooth((x - 2.0) / .5)) * smooth((8.9 + .9 * f1 - y) / 1.0 + .5); frost = shade * smooth((n[:, 2] - .35) / .3) * smooth((f2 + .6 * f1 + .02) / .20) * .60 * (1 - damp); frost = np.where(ground, frost * (1 - kf) + at(look["frost"]) * kf, frost + nat * smp(Fw)); wet = np.where(ground, at(look["wet"]) * kf + .5 * damp, .85 * damp)
    # the ledge's own top: clay skin or bare bed, from walk/crust.py
    lid = own & (s > 0) & (z > top - .05) & (n[:, 2] > .35) & (at(g["nt"]) < .03); lap = lambda k: CR.pick(k, x, y); col = np.where(lid[:, None], lap("col"), col); mix1 = lambda a, b: np.where(lid, a, np.where(ground, b * kf, 0.0))
    out = dict(co=P, col=np.clip(col, .004, .85), wet=np.where(lid, lap("wet"), wet).clip(0, 1), frost=np.where(lid, lap("frost"), frost).clip(0, 1), rubble=mix1(lap("rubble"), at(look["rubble"])), bare=np.where(lid, lap("bare"), 0), chip=np.where(lid, lap("chip"), 0), own=mix1(1.0 + 0 * x, at(look["own"])), mine=np.where(ground, 1 - kf, 0), polish=np.where(lid | ground, 0, walk), up=(lid | ground) * 1.0); return out
def pebbles(P, n, idn, H1, V, feet, X, Y, s, seed=8):
    """Crumbs and small stones on the dirt and in the corners of the steps."""
    r = np.random.default_rng(seed); f = to_feet(P[:, 0], P[:, 1]); g = fbm(P[:, 0], P[:, 1], .45, 4, 81); w = (n[:, 2] > .70) * (P[:, 2] < -.9) * np.where(idn == 29, 1.0, .10) * (.06 + smooth((f - .20) / .35)) * smooth((g + .20) / .35); w *= P[:, 1] < YEND - .05; c = np.cumsum(w); m = 7000; i = np.searchsorted(c, r.random(m) * c[-1]); q = P[i]; sz = np.where(r.random(m) < .72, (.004 ** -1.5 + r.random(m) * (.014 ** -1.5 - .004 ** -1.5)) ** (-1 / 1.5), (.012 ** -1.5 + r.random(m) * (.060 ** -1.5 - .012 ** -1.5)) ** (-1 / 1.5)); ok = (sz < .02) | (f[i] > .24); q, sz = q[ok], sz[ok]; m = len(sz); pxl = sz / 2.0 * 960; lod = np.where(pxl > 26, 0, np.where(pxl > 8, 1, 2))
    return {"grit/co": (q + np.stack([0 * sz, 0 * sz, sz * r.uniform(-.05, .15, m)], -1)).astype("f4"), "grit/rot": np.stack([np.where(r.random(m) < .2, r.uniform(.5, 1.5, m), r.normal(0, .25, m)), r.normal(0, .25, m), r.uniform(0, 6.283, m)], -1).astype("f4"), "grit/scale": (sz[:, None] * .5 * np.stack([np.ones(m), r.uniform(.7, 1.1, m), r.uniform(.55, 1.05, m)], -1)).astype("f4"), "grit/kind": r.integers(0, 12, m).astype("i4"), "grit/lod": lod.astype("i4"), "grit/pale": (r.random(m) < .62).astype("i4")}
def beards(seed=9):
    """Where the hanging plants grow: along the lower edge of the slab on our right, thickest at the corner that comes past our face, and a few under the black bed of the right side. x, y, z, turn, size, kind."""
    r = np.random.default_rng(seed); o = []; L = TONGUE[[9, 8, 7, 6, 5, 4, 3]]; mid = TONGUE.mean(0); lz = lambda x, y: float(plate_top(x, y))
    for a, b in zip(L[:-1], L[1:]):
        d = b - a; l = float(np.hypot(*d)); nn = np.array([d[1], -d[0]]) / l; nn = nn if nn @ (a - mid) > 0 else -nn
        for t in np.arange(.03, l, .062): p = a + d * t / l + r.normal(0, .012, 2); near_ = math.exp(-((p[0] - 1.05) ** 2 + (p[1] - 8.80) ** 2) / .30 ** 2); p = p - nn * .035; o.append((p[0], p[1], lz(*p) - r.uniform(.20, .33), math.atan2(nn[1], nn[0]) - math.pi / 2 + r.normal(0, .25), r.uniform(.60, .95) + .35 * near_, r.integers(0, 12)))
    for y in np.arange(7.05, 8.25, .13): o.append((2.27 + .18 * (y - 6.9) - .02, y, -.36 + r.uniform(-.03, .05), math.pi - math.pi / 2 + r.normal(0, .25), r.uniform(.55, .95), r.integers(0, 12)))
    return {"beard/at": np.array(o, "f4")}
if __name__ == "__main__":
    import sys
    build(float(sys.argv[1]) if len(sys.argv) > 1 else 1.0)
