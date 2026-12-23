"""The black plate that has slid out on our right and hangs over the way down. We pass its broken side at arm's length (8.6 to 9.4 s).
Thin beds lie on each other. Each is cut by two sets of straight joints into blocks; the blocks beyond the edge are gone, so flat faces meet at sharp corners and the beds end in small steps. Over that: flat facets, shell-shaped chips along the edges, a few straight cracks.
System Python, on the farm:  python walk/plate.py [px] [--keep]      a draft for looking: out/walk/walk_gapn.npz (the released gap with the new plate). --keep puts it into tex/walk_gap.npz."""
import math, sys, time
import numpy as np, cv2
from numba import njit, prange
import carve as C, skins as K
from skins import S, M, N, fbm, fbm3, smooth, mix, BONE
BOX = (.86, 3.26, 7.06, 9.36, -.74, .10)
EDGE = np.array([(2.95, 7.35), (3.10, 8.45), (2.72, 8.93), (2.05, 9.10), (1.50, 9.16), (1.15, 9.07), (1.05, 8.80), (1.32, 8.32), (1.40, 7.92), (1.48, 7.50), (1.95, 7.22)])                              # its outline from above; the corner at (1.05, 8.80) comes past our face
BEDS = np.array([.015, .011, .030, .056, .010, .014, .009, .024, .049, .012, .017, .038, .023, .030]); LIM = .03; PACK = np.array([0, 1, 2, 2, 3, 3, 3, 4, 4, 5, 5, 6, 6, 6])               # beds that broke together share their joints
def top(x, y): return -.030 - .096 * ((x - 2.9) * -.64 + (y - 7.4) * .77)
U_, V_ = np.array([-.949, -.314]), np.array([.05, .9987])                                             # the two sets of joints: along the side we pass, and across it
@njit(cache=True, fastmath=True)
def _h(i, j, k, s): n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 40503); n = (n ^ (n >> 13)) * 1274126177; n = (n ^ (n >> 16)) * 668265263; return (n ^ (n >> 15)) & 0x3fffffff
@njit(cache=True, fastmath=True)
def facet(x, y, z, s, b, high, lean):
    """Flat pieces, each with its own height and lean, that meet in sharp steps."""
    i0, j0, k0 = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); d1 = d2 = 1e9; v1 = v2 = 0.0
    for i in range(i0 - 1, i0 + 2):
        for j in range(j0 - 1, j0 + 2):
            for k in range(k0 - 1, k0 + 2):
                h = _h(i, j, k, s); a, c, e = x - i - (h & 1023) / 1023.0, y - j - ((h >> 10) & 1023) / 1023.0, z - k - ((h >> 20) & 1023) / 1023.0; d = a * a + c * c + e * e
                if d >= d2: continue
                g = _h(i, j, k, s + 17); v = high * ((g & 1023) / 511.5 - 1) + lean * ((((g >> 10) & 1023) / 511.5 - 1) * (a + .6 * c) + (((g >> 20) & 1023) / 511.5 - 1) * (e - .4 * c))
                if d < d1: d2, v2, d1, v1 = d1, v1, d, v
                else: d2, v2 = d, v
    w = math.sqrt(d2) - math.sqrt(d1)
    if w < b: a = .5 * (1 - w / b); return v1 * (1 - a) + v2 * a
    return v1
@njit(parallel=True, cache=True, fastmath=True)
def _fill(d, xs, ys, zs, zt, zb, edge, mid, D, lean, groove, dx):
    """Beds on top of each other. D[l]: metres inside bed l seen from above."""
    nl = len(edge) - 1
    for k in prange(len(zs)):
        z = zs[k]
        for j in range(len(ys)):
            for i in range(len(xs)):
                t = zt[j, i] - z; b = z - zb[j, i]
                if t < -LIM or b < -LIM: d[k, j, i] = -LIM; continue
                l = 0
                while l < nl - 1 and t > edge[l + 1]: l += 1
                a = D[l, j, i]; q = t - edge[l]; p = edge[l + 1] - t
                if a > -LIM: a += lean[l, j, i] * (mid[l] - t)
                up = D[l - 1, j, i] if l > 0 else -1.0; dn = D[l + 1, j, i] if l < nl - 1 else -1.0; flat = False; ls = l
                if a > 0:
                    m = a; e = q if up <= 0 else math.sqrt(q * q + up * up)
                    if e < m: m = e; flat = True
                    e = p if dn <= 0 else math.sqrt(p * p + dn * dn)
                    if e < m: m = e; flat = True
                else:
                    m = -a
                    if l > 0:
                        e = max(q, 0.0) if up > 0 else math.sqrt(q * q + up * up)
                        if e < m: m = e; flat = up > 0; ls = l - 1
                    e = max(p, 0.0) if dn > 0 else math.sqrt(p * p + dn * dn)
                    if e < m: m = e; flat = dn > 0; ls = min(l + 1, nl - 1)
                    m = -m
                if t < 0: m = min(t, m) if a > 0 else m
                g = 0.0
                if l > 0 and up > -.02: g = groove[l, j, i] * math.exp(-(q / .0030) ** 2)
                if l < nl - 1 and dn > -.02: g = max(g, groove[l + 1, j, i] * math.exp(-(p / .0030) ** 2))
                if abs(m) < LIM and D[0, j, i] < 9:
                    x, y = xs[i], ys[j]
                    if flat and ls < 3 and t < edge[3] + .006: m -= .30 * facet(x / .07, y / .07, .5 + ls, 8, .04, .0010, .0030)          # the old top: flat
                    else: f = facet(x / .105, y / .105, t / .058 + 7.31 * PACK[ls], 5, .015, .0012, .0105) + facet(x / .036 + 3.1 * ls, y / .036, t / .024, 6, .04, .0006, .0046) + facet(x / .0135, y / .0135, t / .0105, 7, .10, .0002, .0015); m -= f * (.35 if flat else 1.0) + g * (0 if flat else 1)
                d[k, j, i] = min(max(min(m, b), -LIM), LIM)
@njit(parallel=True, cache=True, fastmath=True)
def _chips(d, o, dx, zt, c, r, at, reach, t0, t1):
    """Shell-shaped pieces that have jumped off the edge of a bed at the places `at`; the other beds stay whole."""
    nz, ny, nx = d.shape
    for k in prange(nz):
        z = o[2] + k * dx
        for q in range(len(r)):
            w = reach[q]
            if abs(z - at[q, 2]) >= w: continue
            j0, j1, i0, i1 = max(0, int((at[q, 1] - w - o[1]) / dx)), min(ny, int((at[q, 1] + w - o[1]) / dx) + 2), max(0, int((at[q, 0] - w - o[0]) / dx)), min(nx, int((at[q, 0] + w - o[0]) / dx) + 2)
            for j in range(j0, j1):
                y = o[1] + j * dx
                for i in range(i0, i1):
                    x = o[0] + i * dx; t = zt[j, i] - z
                    if t < t0[q] - .003 or t > t1[q] or (x - at[q, 0]) ** 2 + (y - at[q, 1]) ** 2 + (z - at[q, 2]) ** 2 > w * w: continue
                    v = math.sqrt((x - c[q, 0]) ** 2 + (y - c[q, 1]) ** 2 + (z - c[q, 2]) ** 2) - r[q]
                    if v < d[k, j, i]: d[k, j, i] = max(v, -LIM)
@njit(parallel=True, cache=True, fastmath=True)
def _cracks(d, xs, ys, zs, zt, e, n, c, lean, t0, t1, w, deep):
    for k in prange(len(zs)):
        for j in range(len(ys)):
            for i in range(len(xs)):
                if d[k, j, i] <= -.01 or e[j, i] > .5: continue
                t = zt[j, i] - zs[k]
                for q in range(len(c)):
                    if t < t0[q] - .004 or t > t1[q]: continue
                    h = w[q] * (1 - max(e[j, i], 0.0) / deep[q]) * min(1.0, (t1[q] - t) / .02)
                    if h <= .0005: continue
                    v = abs(n[q, 0] * xs[i] + n[q, 1] * ys[j] - c[q] + lean[q] * t) - h
                    if v < d[k, j, i]: d[k, j, i] = v
@njit(parallel=True, cache=True, fastmath=True)
def _blur(d, w):
    """A light rounding, so edges do not come out as stairs."""
    nz, ny, nx = d.shape; a = 1 - 2 * w
    for k in prange(nz):
        for j in range(ny):
            p = d[k, j, 0]
            for i in range(1, nx - 1): q = d[k, j, i]; d[k, j, i] = w * p + a * q + w * d[k, j, i + 1]; p = q
        for i in range(nx):
            p = d[k, 0, i]
            for j in range(1, ny - 1): q = d[k, j, i]; d[k, j, i] = w * p + a * q + w * d[k, j + 1, i]; p = q
    for j in prange(ny):
        for i in range(nx):
            p = d[0, j, i]
            for k in range(1, nz - 1): q = d[k, j, i]; d[k, j, i] = w * p + a * q + w * d[k + 1, j, i]; p = q
def outline(X, Y, dx, poly=EDGE):
    """Metres inside the outline, exact, on any grid of points."""
    d = np.full(X.shape, 1e9); m = np.zeros(X.shape, bool)
    for a, b in zip(poly, np.roll(poly, -1, 0)): t = np.clip(((X - a[0]) * (b - a)[0] + (Y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.hypot(X - a[0] - t * (b - a)[0], Y - a[1] - t * (b - a)[1])); up = (a[1] > Y) != (b[1] > Y); m ^= up & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.where(m, d, -d)
def blocks(V, seed=21):
    """For every bed: metres inside it, the lean of its sides, a number per block, and which sides are old joints with a dark coat."""
    from concurrent.futures import ThreadPoolExecutor
    from scipy.ndimage import distance_transform_edt
    s = 3; f = V.dx / s; xs = V.x[0] + np.arange((len(V.x) - 1) * s + 1) * f; ys = V.y[0] + np.arange((len(V.y) - 1) * s + 1) * f; X, Y = np.meshgrid(xs, ys); p0 = EDGE[6]; u = (X - p0[0]) * U_[0] + (Y - p0[1]) * U_[1]; v = (X - p0[0]) * V_[0] + (Y - p0[1]) * V_[1]; E = outline(X, Y, f)
    ma = np.array([.004, -.062, -.112, -.29, -.55, -.93, -1.4, -1.9]); mb = np.array([.31, .02, -.21, -.47, -.66, -.98, -1.25, -1.6])                                                                             # joints that go through all beds
    def cells(l):
        g = PACK[l]; r, own = np.random.default_rng([seed, g]), np.random.default_rng([seed, 100 + l]); th = BEDS[l]; tp = BEDS[PACK == g].sum()
        if l < 2: q = N.blocks2(X, Y, (.62, .46)[l], 90 + l, .95, .3, .75)[..., 2]; v_, who = np.unique(q, return_inverse=True); who = who.reshape(q.shape); m = len(v_)          # the top loses big flat plates
        else:
            def lines(big, lo, hi, a, b):
                o = [b]
                while o[-1] > a: o.append(o[-1] - np.clip(big * tp, lo, hi) * r.uniform(.5, 1.7))
                return o
            la = np.sort(np.r_[ma + r.normal(0, .003, len(ma)), lines(1.5, .055, .16, -2.1, .10)]); lb = np.sort(np.r_[mb + r.normal(0, .003, len(mb)), lines(2.6, .10, .32, -1.9, .45)]); la, lb = (o[np.r_[True, np.diff(o) > .022]] for o in (la, lb)); ia = np.searchsorted(la, u + r.normal(0, .035) * (v + .7)); ib = np.searchsorted(lb, v + r.normal(0, .05) * (u + .3)); n = len(la) + 1; who = ib * n + ia; m = n * (len(lb) + 1)
        cnt = np.bincount(who.ravel(), minlength=m) + 1e-9; ec = np.bincount(who.ravel(), E.ravel(), m) / cnt; thin = .010 * (tp < .035)
        if l < 2: there = (r.random(m) < (.55, .93)[l]) & (ec > (.16, .02)[l])
        else: there = (ec > -.002 + thin - np.clip(r.normal(0, .012), -.016, .016) + r.normal(0, .009, m)) & ~(r.random(m) < np.where(ec < .07, .20, 0)); there &= ~(own.random(m) < np.where(ec < .05, .13, 0))
        return there[who] & (E > (-.020 + .6 * thin if l > 1 else (.075, .030)[l]) + r.normal(0, .005) + abs(own.normal(0, .003))), who, r.normal(.04, .15, m).clip(-.32, .40), r.random(m) < .30
    def far(a): return cv2.distanceTransform(a, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    def finish(l):
        mask, who, lean, coat = got[l]; a = mask.astype("u1"); dd = (far(a) - far(1 - a)) * f; dd = cv2.GaussianBlur(dd - np.sign(dd) * .5 * f, (0, 0), 1.2)[::s, ::s]; w, mc = who[::s, ::s], mask[::s, ::s]; J, I = distance_transform_edt(~mc, return_distances=False, return_indices=True); w = w[J, I]; return np.clip(dd, -.2, 1).astype("f4"), lean[w].astype("f4"), w.astype("i4") + 1000 * l, coat[w]
    with ThreadPoolExecutor(8) as T:
        got = [list(q) for q in T.map(cells, range(len(BEDS)))]
        for l in range(2, len(BEDS)):
            q, lab, st, _ = cv2.connectedComponentsWithStats(got[l][0].astype("u1"), connectivity=4); got[l][0] = lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
        got[1][0] &= got[2][0]; got[0][0] &= got[1][0]; o = list(T.map(finish, range(len(BEDS))))
    return *(np.stack([q[k] for q in o]) for k in range(4)), E[::s, ::s]
def shape(px=1.0, seed=21):
    t0 = time.time(); say = lambda m: print(f"    plate: {m}, {time.time() - t0:.0f} s", flush=True); dx = .003 * px; V = C.Volume(*BOX, dx); X, Y = V.grid(); r = np.random.default_rng(seed + 5); D, LEAN, WHO, COAT, E = blocks(V, seed); say("blocks"); edge = np.concatenate([[0], np.cumsum(BEDS)]); zt = top(X, Y) + .0010 * fbm(X, Y, .12, 4, 84)
    import gap as G
    zb = top(X, Y) - edge[-1] + G.flake(X, Y, .33, 68, .030) + G.flake(X, Y, .11, 71, .010); gr = np.stack([np.clip(r.uniform(.002, .010) + .010 * fbm(X, Y, .16, 3, 300 + l), .0005, .02) * (1.5 if l and PACK[l] != PACK[l - 1] else .45) for l in range(len(BEDS))]).astype("f4"); mid = np.array([np.average(.5 * (edge[:-1] + edge[1:])[PACK == g], weights=BEDS[PACK == g]) for g in PACK]); _fill(V.d, V.x, V.y, V.z, zt, zb, edge, mid, D, LEAN, gr, dx); say("beds")
    # chips: along the upper and lower edges of the beds, most where we pass
    c, R, A, W, T0, T1 = [], [], [], [], [], []
    for l in range(1, len(BEDS)):
        gy, gx = np.gradient(cv2.GaussianBlur(D[l], (0, 0), 2.0)); on = np.argwhere(np.abs(D[l]) < .6 * dx); near = np.exp(-((V.x[on[:, 1]] - 1.2) / .5) ** 2) + .15; p = near / near.sum(); m = int(70 if BEDS[l] > .02 else 34)
        for j, i in on[r.choice(len(on), m, p=p)]:
            g = np.array([gx[j, i], gy[j, i]]); g = -g / (np.linalg.norm(g) + 1e-9); down = r.random() < .45; t = edge[l + 1] if down else edge[l]; a = math.radians(r.uniform(12, 62)); s = -1.0 if down else 1.0; rad = math.exp(r.uniform(math.log(.07), math.log(.60))); deep = min(r.uniform(.10, .34) * BEDS[l], .010); other = l + 1 if down else l - 1
            if 0 <= other < len(BEDS) and D[other][j, i] > -.006: continue
            turn = r.normal(0, .35); g = np.array([g[0] * math.cos(turn) - g[1] * math.sin(turn), g[0] * math.sin(turn) + g[1] * math.cos(turn)]); q = np.array([V.x[i], V.y[j], zt[j, i] - t]); c.append(q + np.array([g[0] * math.cos(a), g[1] * math.cos(a), s * math.sin(a)]) * (rad - deep)); R.append(rad); A.append(q); W.append(1.25 * math.sqrt(2 * rad * deep)); T0.append(edge[l]); T1.append(edge[l + 1])
    _chips(V.d, np.array(V.o), dx, zt, np.array(c), np.array(R), np.array(A), np.array(W), np.array(T0), np.array(T1)); say(f"{len(c)} chips"); _blur(V.d, .13)
    # straight cracks from the side inwards, through several beds
    nq = 15; ang = r.normal(0, .16, nq); n = np.stack([V_[0] * np.cos(ang) - V_[1] * np.sin(ang), V_[0] * np.sin(ang) + V_[1] * np.cos(ang)], -1); y = np.concatenate([r.uniform(7.55, 8.85, nq - 4), r.uniform(8.9, 9.05, 4)]); x = np.interp(y, [7.5, 7.92, 8.32, 8.80, 9.07], [1.48, 1.40, 1.32, 1.05, 1.15]); n[-4:] = np.stack([np.cos(ang[-4:]), np.sin(ang[-4:])], -1); x[-4:] = r.uniform(1.25, 2.4, 4); cc = n[:, 0] * x + n[:, 1] * y; i0 = r.integers(1, 9, nq); i1 = np.minimum(i0 + r.integers(2, 7, nq), len(BEDS)); T0 = np.where(i0 < 4, -.01, edge[i0]); _cracks(V.d, V.x, V.y, V.z, zt, E, n, cc, r.normal(0, .16, nq), T0, edge[i1], r.uniform(.0018, .0036, nq), r.uniform(.08, .45, nq)); say("cracks")
    P, Q = V.skin(); P, Q = one_piece(P, Q); say(f"skin {len(P) / 1e6:.2f} M points"); return V, P, Q, dict(D=D, WHO=WHO, COAT=COAT, E=E, edge=edge, zt=zt, zb=zb)
def one_piece(P, Q):
    """Drops crumbs that hang in the air."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    a, b = np.concatenate([Q[:, 0], Q[:, 1]]), np.concatenate([Q[:, 2], Q[:, 3]]); a, b = np.concatenate([a, Q[:, 0]]), np.concatenate([b, Q[:, 1]]); _, lab = connected_components(coo_matrix((np.ones(len(a), "i1"), (a, b)), shape=(len(P), len(P))), directed=False); return C.only(P, Q, lab[Q[:, 0]] == np.bincount(lab).argmax())[:2]
FRESH = np.array([.168, .134, .112])
def slab_part(px=1.0):
    from scipy.ndimage import map_coordinates
    V, P, Q, g = shape(px); n = C.normals(P, Q); dx = V.dx; x, y, z = P.T; at = lambda A, o=cv2.INTER_LINEAR: S._pick(np.asarray(A, "f4"), x, y, V.x[0], V.y[0], dx, o).astype(float); edge = g["edge"]; t = at(g["zt"]) - z; l = np.clip(np.searchsorted(edge, t + n[:, 2] * -.0015) - 1, 0, len(BEDS) - 1); i, j = ((x - V.x[0]) / dx + .5).astype(int).clip(0, len(V.x) - 1), ((y - V.y[0]) / dx + .5).astype(int).clip(0, len(V.y) - 1); who, coat = g["WHO"][l, j, i], g["COAT"][l, j, i]; rnd = lambda k: (who * 7919 + k * 104729) % 1000 / 999.0
    f1, f2, f3, f4 = fbm3(P, .45, 5, 711), fbm3(P, .11, 5, 712, .6), fbm3(P, .028, 4, 713, .6), fbm3(P, .009, 3, 714, .6); rb = np.random.default_rng(78); tone = rb.uniform(-1, 1, len(BEDS)); hue = rb.random(len(BEDS)); E = at(g["E"]); lid = smooth((n[:, 2] - .80) / .12) * (t < edge[2] + .006) * smooth((E + .002) / .012)
    bed = FRESH * (1 + .20 * tone)[:, None] * np.where((hue > .72)[:, None], np.array([1.10, .94, .80]), np.where((hue < .25)[:, None], np.array([.90, 1.0, 1.10]), 1.0)); col = bed[l] * (1 + .10 * (rnd(1) - .5) * 2 + .10 * f1 + .14 * f2 + .14 * f3 + .06 * f4)[:, None]
    dl = np.minimum(t - edge[l], edge[l + 1] - t); rust = np.exp(-np.clip(dl, 0, 1) / .0045) * smooth(.45 + 1.4 * f2 + .5 * f1); col = mix(col, np.array([.150, .082, .050]) * (1 + .25 * f3)[:, None], rust * .42); stain = smooth((f1 + .5 * f2 - .16) / .10); col = mix(col, col * np.array([.82, .66, .54]), stain * .55)
    side = np.abs(n[:, 2]) < .55; dark = np.clip(coat * smooth((.55 - np.abs(n[:, 2])) / .2) * smooth(.80 + 1.3 * f3 + 1.0 * f2) + (n[:, 2] < -.6) * (rnd(2) < .5) * .8, 0, 1); col = mix(col, np.array([.046, .037, .035]) * (1 + .25 * f2 + .20 * f3)[:, None], dark * .92)
    hol = C_hollow(P, n, Q, 5) / dx; deep, ridge = smooth((hol - .22) / .9), smooth((-hol - .30) / .9); col = mix(col, col * np.array([.40, .36, .34]), deep * .80); col = mix(col, col * 1.28, ridge * .55); ledge = smooth((n[:, 2] - .62) / .25) * (1 - lid); col = mix(col, BONE * .56 * (1 + .16 * f3)[:, None], ledge * smooth(.40 + 1.3 * f2 + .9 * deep - .5 * ridge) * .62)
    steps = np.exp(-(np.minimum(np.abs(at(g["D"][0])), np.abs(at(g["D"][1]))) / .006) ** 2); chip = lid * np.clip(steps * smooth(.5 + 1.2 * f2) + .5 * ridge, 0, 1); lc = np.array([.47, .385, .295]); one = np.ones(len(P)); col = np.clip(mix(col, lc, lid), .003, .85)
    return {"slab": dict(co=P, face=Q, col=col, wet=0 * one, bare=one, chip=chip, own=one, mine=1 - lid, rocky=one, fresh=np.clip(1 - dark, 0, 1))}
def C_hollow(P, n, Q, rounds):
    import gap as G
    return G.hollow(P, n, Q, rounds)
def swap(px=1.0, keep=False):
    """Puts a new plate into the finished gap without building the rest again."""
    t = time.time(); new = slab_part(px); parts, more = K.full("gap"); parts["slab"] = new["slab"]
    if keep: K.pack("gap", parts, more)
    else:
        import slim, keep as KP
        q, (a, b, _) = slim.part(new["slab"], .003 * px, t0=6.0); z = np.load(K.ROOT / "tex" / "walk_gap.npz"); out = {k: z[k] for k in z.files if not k.startswith("slab/")} | {f"slab/{k}": K.small(k, v) for k, v in q.items() if k in ("co", "face", "tri", "col") or np.max(v) > .004}; KP.savez(K.ROOT / "out" / "walk" / "walk_gapn.npz", **out); print(f"slab {a} to {b} points")
    print(f"plate done, {time.time() - t:.0f} s")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; swap(float(a[0]) if a else 1.0, "--keep" in sys.argv)
