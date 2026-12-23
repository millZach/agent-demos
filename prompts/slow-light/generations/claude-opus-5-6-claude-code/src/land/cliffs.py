"""Rock walls. Every place where a hard bed breaks off gets its own wall: a sheet that follows the edge, made of drums of rock split into blocks,
with soft seams eaten back between them.   python land/cliffs.py --px 1.0   writes tex/mesh_walls_<px>.npz"""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import argparse, math, sys, time
import numpy as np
from numba import njit, prange
from scipy.ndimage import gaussian_filter1d
import contourpy
import shape as S, noise as N, mesh as M, world, keep
from rockwall import rockwall
import band
fbm, fbm3, smooth, FLOOR, F = N.fbm2, N.fbm3, S.smooth, S.FLOOR, 960.0
@njit(cache=True)
def rnd(i, j, s): return N.h2(i, j, s) / 4294967296.0
@njit(parallel=True, cache=True)
def stone(s, k, RZ, RU, RF, seed, size):
    """How far the rock sticks out at place s along the wall and height k (metres), its block number, and how close the nearest crack is (0 at the crack)."""
    o = np.empty((s.size, 4), np.float32); n = len(RU)
    for q in prange(s.size):
        i = 0; lo, hi = 0, n
        while hi - lo > 1:
            m = (lo + hi) // 2
            if RZ[m] <= k[q]: lo = m
            else: hi = m
        i = lo; th = RZ[i + 1] - RZ[i]; f = min(1.0, max(0.0, (k[q] - RZ[i]) / th)); out = RU[i] * size; idn, crack = 0.0, 1.0
        if RF[i]:
            for lev in range(3):
                parts = 1 if lev == 0 else (2 if lev == 1 else 4); band = min(int(f * parts), parts - 1); L = max(.35, th / parts * (1.1 + 3.4 * rnd(i, band, seed + lev) ** 1.5)) ; amp = (.055, .034, .022)[lev] * L * size; u = s[q] / L + rnd(i, band + 11, seed + 3 + lev) * 9; c = int(math.floor(u)); w = u - c; cut0 = .62 * (rnd(c * 7 + i, band, seed + 5 + lev) - .5); cut1 = .62 * (rnd((c + 1) * 7 + i, band, seed + 5 + lev) - .5)
                if w < cut0: c -= 1; w += 1; cut1 = cut0; cut0 = .62 * (rnd(c * 7 + i, band, seed + 5 + lev) - .5)
                elif w > 1 + cut1: c += 1; w -= 1; cut0 = cut1; cut1 = .62 * (rnd((c + 1) * 7 + i, band, seed + 5 + lev) - .5)
                r = rnd(c, i * 31 + band, seed + 9 + lev); t = rnd(c, i * 31 + band, seed + 13 + lev) - .5; fb = f * parts - band; e = min(w - cut0, 1 + cut1 - w) * L; out += amp * (2 * (r - .5) + 2.4 * t * (w - .5) + .7 * (rnd(c, i * 31 + band, seed + 17 + lev) - .5) * (fb - .5) * 2)
                if r < (.07, .10, .12)[lev]: out -= amp * 3.2 * (.4 + .6 * f)
                g = math.exp(-(e / (.016 * L + .02)) ** 2); out -= g * amp * .9; vb = min(fb, 1 - fb) * th / parts; out -= math.exp(-(vb / (.014 * L + .015)) ** 2) * amp * (.0, .45, .5)[lev]
                if lev == 0: idn = r
                crack = min(crack, e / L)
            top = max(0.0, (f - .93) / .07); out -= top * top * .05 * th * size; bot = max(0.0, (.05 - f) / .05); out -= bot * bot * .035 * th * size
        o[q, 0], o[q, 1], o[q, 2], o[q, 3] = out, idn, crack, i
    return o
@njit(parallel=True, cache=True)
def joints(s, k, L, seed):
    """Upright cracks that split the whole wall into columns: how far each column stands out, how deep the crack beside it is, and a number per column."""
    o = np.empty((s.size, 3), np.float32)
    for q in prange(s.size):
        u = s[q] / L; c = int(math.floor(u)); w = u - c; c0 = .7 * (rnd(c, 1, seed) - .5); c1 = .7 * (rnd(c + 1, 1, seed) - .5); c0 += .10 * k[q] / L * (rnd(c, 2, seed) - .5); c1 += .10 * k[q] / L * (rnd(c + 1, 2, seed) - .5)
        if w < c0: c -= 1; w += 1; c1 = c0; c0 = .7 * (rnd(c, 1, seed) - .5)
        elif w > 1 + c1: c += 1; w -= 1; c0 = c1; c1 = .7 * (rnd(c + 1, 1, seed) - .5)
        r = rnd(c, 3, seed); a, b = (w - c0) * L, (1 + c1 - w) * L; d0, d1 = rnd(c, 4, seed), rnd(c + 1, 4, seed); g = max(d0 ** 2.2 * math.exp(-(a / (.05 * L * d0 + .04)) ** 2), d1 ** 2.2 * math.exp(-(b / (.05 * L * d1 + .04)) ** 2)); x = (w - .5 * (c0 + c1 + 1)); o[q, 0] = L * (.20 * (r - .5) + .30 * (rnd(c, 5, seed) - .5) * x - .16 * x * x); o[q, 1] = g * L * .24; o[q, 2] = rnd(c, 6, seed)
    return o
def simplify(P, tol):
    """Straighten a line into facets, as jointed rock breaks (Douglas-Peucker)."""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; L = np.hypot(*d); v = P[a + 1:b] - P[a]; h = np.abs(v[:, 0] * d[1] - v[:, 1] * d[0]) / L if L > 1e-6 else np.hypot(v[:, 0], v[:, 1]); t = tol if np.isscalar(tol) else tol[a + 1:b]; j = int(np.argmax(h / t))
        if (h / t)[j] > 1: j += a + 1; keep[j] = True; todo += [(a, j), (j, b)]
    return P[keep]
def walk(P, step):
    """Even steps along a line; step may change with distance from us."""
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); st = np.interp(np.arange(0, L[-1], step.min()), L, step); s = np.arange(0, L[-1], step.min()); c = np.concatenate([[0], np.cumsum(step.min() / st[:-1])]) if len(s) > 1 else np.zeros(1); u = np.interp(np.arange(0, c[-1], 1.0), c, s); return np.stack([np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])], 1), u
def lines(level, az, rr, E, minlen):
    out = []
    for q in contourpy.contour_generator(z=E, corner_mask=False).lines(level):
        A, R = np.interp(q[:, 0], np.arange(len(az)), az), np.exp(np.interp(q[:, 1], np.arange(len(rr)), np.log(rr))); P = np.stack([np.sin(A) * R, np.cos(A) * R], 1)
        if len(P) > 3 and np.hypot(*np.diff(P, axis=0).T).sum() > minlen: out.append(P)
    return out
def wall(P, base, top, px, seed, outward, size=1.0, RT=None, dip=True, back=5.0, lean=.09, facets=.035, lid=None, soft=0.0, full=False, bands=False, only=None):
    """One wall along the line P. base, top: raw rock heights above the floor. outward: function giving E, to know which way is downhill."""
    RT = RT or (S.RZ, S.RK, S.RU, S.RF); H = top - base; r = np.hypot(*P.T); Q = simplify(P, facets * H * np.clip(.6 + .4 * fbm(P[:, 0], P[:, 1], 90., 2, 301), .3, 1) + .0022 * r); 
    if np.hypot(*np.diff(Q, axis=0).T).sum() < .8 * H: return []
    r = np.hypot(*Q.T); Q, s = walk(np.array(Q), np.maximum(r / F * px, .012)); 
    if len(Q) < 12: return []
    r = np.hypot(*Q.T); T = np.gradient(gaussian_filter1d(Q, max(1.0, .05 * H / np.median(r / F * px)), axis=0, mode="nearest"), axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; nn = np.stack([T[:, 1], -T[:, 0]], 1); h = max(.5, .02 * H); e = outward(Q[::7, 0] + nn[::7, 0] * h, Q[::7, 1] + nn[::7, 1] * h) - outward(Q[::7, 0] - nn[::7, 0] * h, Q[::7, 1] - nn[::7, 1] * h)
    if np.median(e) > 0: nn = -nn
    if bands: s0, Q0, n0 = s, Q, nn; same_ = np.searchsorted(s0, band.FINE); c = np.concatenate([[0], np.cumsum(np.where((s0 > band.FINE) & (s0 < 182), 1.4, 1.0)[:-1])]); s = np.interp(np.arange(0, c[-1] + 1e-9, 1.0), c, s0); Q = np.stack([np.interp(s, s0, Q[:, j]) for j in (0, 1)], 1); nn = np.stack([np.interp(s, s0, nn[:, j]) for j in (0, 1)], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); s[:same_], Q[:same_], nn[:same_] = s0[:same_], Q0[:same_], n0[:same_]; r = np.hypot(*Q.T)      # closer points where the film sees the band
    out = []; cut = [0]; 
    while cut[-1] < len(Q) - 1:                                                                   # pieces of about the same distance, so each gets the detail it needs
        a = cut[-1]; lim = np.flatnonzero((r[a:] > r[a] * 1.5) | (r[a:] < r[a] / 1.5)); cut.append(a + max(8, lim[0]) if len(lim) else len(Q) - 1); cut[-1] = min(cut[-1], len(Q) - 1)
    for i_, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        if only is not None and i_ not in only: continue
        b = min(b + 3, len(Q) - 1); q, n, ss, rm = Q[a:b + 1], nn[a:b + 1], s[a:b + 1], np.median(r[a:b + 1]); dz = max(rm / F * px, .012 if lid is None else .006); nz = max(6, int(H / dz / (9 if lid is not None and rm < 16 and not full else 1))); zz = np.linspace(base - .10 * H - .4, top, nz); K, SS = np.meshgrid(zz, ss, indexing="ij"); mine = bands and ss[-1] > band.BEGIN
        if mine and band.FINE - 2 < ss[len(ss) // 2] < 182: lo_ = band.foot(ss, q, n); nz = max(24, int((top - np.median(lo_)) / dz * 1.35)); K = lo_[None] + (top - lo_)[None] * np.linspace(0, 1, nz)[:, None]; SS = np.broadcast_to(ss[None], K.shape)      # no points far below the ground
        X, Y = np.broadcast_to(q[:, 0], K.shape), np.broadcast_to(q[:, 1], K.shape)
        dd = S.dip_at(X[0], Y[0]) if dip else np.zeros(X.shape[1]); wob = min(1.6, .035 * H + .08) * fbm(X, Y, 40. + H, 4, 311) + .10 * fbm(X, Y, 7., 3, 312); st = stone(SS.ravel(), (K + wob).ravel(), RT[0], RT[2], RT[3], seed, size).reshape(K.shape + (4,)); W = np.stack([X, Y, K], -1).reshape(-1, 3)
        rim = np.zeros(X.shape[1]) if lid is not None else .22 * H * smooth((fbm(X[0], Y[0], 1.1 * H + 4, 4, 318) - .06) / .30); j1 = joints(SS.ravel() + .10 * H * fbm3(W, .5 * H + 1, 3, 319), (K - base).ravel(), max(1.6, .36 * H), seed + 40).reshape(K.shape + (3,)); j2 = joints(SS.ravel() + .04 * H * fbm3(W, .2 * H + 1, 3, 320), (K - base).ravel(), max(.7, .11 * H), seed + 41).reshape(K.shape + (3,)); rim = rim * (.4 + .6 * np.round(j2[-1, :, 2] * 3) / 3); rim = rim + (0 if lid is not None else np.minimum(1.9, .16 * H) * smooth((8.5 - S.near(X[0], Y[0], S.RIVER)[..., 0]) / 3)); K = np.minimum(K, top - rim)
        flute = fbm3(W, .55 * H + 2, 5, 313, .5, .30).reshape(K.shape); rough = fbm3(W, .9 + .07 * H, 6, 314, .62, 1.3).reshape(K.shape); fall = smooth((fbm3(W, .8 * H + 3, 4, 321, .5, .5).reshape(K.shape) - .16) / .12); part = fbm(X, Y, .9 * H + 5, 3, 322); o = .35 + st[..., 0] * (.45 + .55 * smooth((part + .3) / .5)) + size * (.12 * H * flute + (.10 + .020 * H) * rough + .9 * j1[..., 0] - j1[..., 1] + .55 * j2[..., 0] - .5 * j2[..., 1] - .045 * H * fall) - lean * (K - base) + .02 * H + H * .10 * soft * (np.asarray(RT[3])[st[..., 3].astype(int)] < 1) * -1.0
        if mine: w_ = smooth((ss - band.BEGIN) / 1.6); o2, c2, ds, dk = band.face(SS, K, o[-1]); o = o * (1 - w_) + o2 * w_; K = K + dk * w_; T_ = np.gradient(q, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); X, Y = X + T_[:, 0] * ds * w_, Y + T_[:, 1] * ds * w_
        P3 = np.stack([X + n[:, 0] * o, Y + n[:, 1] * o, FLOOR + K - dd], -1); m = max(4, int(min(back, 60 * dz) / dz / 2)) if lid is None else max(8, int(back / (dz * max(1.0, .30 * rm)))); w = (np.arange(1, m + 1) / m) ** (1.5 if lid is None else 1.0) * back; edge = P3[-1]; cap = np.stack([edge[None, :, 0] - n[None, :, 0] * w[:, None], edge[None, :, 1] - n[None, :, 1] * w[:, None], edge[None, :, 2] + .05 * np.minimum(w, 1.5)[:, None] + .04 * fbm(X[:1] + w[:, None], Y[:1], 3., 3, 315) - .10 * np.maximum(w - back * .55, 0)[:, None]], -1)
        if lid is not None: grow = np.clip((K - base) / H, 0, 1) ** 3; P3[..., 2] += grow * lid(P3[-1, :, 0], P3[-1, :, 1]); cap[..., 2] = lid(cap[..., 0], cap[..., 1]) + .012 - .10 * smooth((w[:, None] - back * .5) / (back * .5))
        P3 = np.concatenate([P3, cap]); nz2 = M.normals(P3); face = np.concatenate([np.ones(K.shape), np.zeros(cap.shape[:2])]); g = lambda v, c: np.concatenate([v, np.broadcast_to(c, cap.shape[:2] + v.shape[2:])])
        kind = np.asarray(RT[1])[st[..., 3].astype(int)]; c = M.KIND[kind] * (1 + .08 * (st[..., 1] - .5) + .12 * (j1[..., 2] - .5) + .16 * rough + .12 * flute)[..., None]; c = np.where((np.asarray(RT[3])[st[..., 3].astype(int)] < 1)[..., None], M.mix(c, M.BONE, .25 + .45 * smooth((part + .1) / .4)), c); scar = (st[..., 1] < .10) & (np.asarray(RT[3])[st[..., 3].astype(int)] > 0); c = np.where(scar[..., None], c * 1.14, c); c = c * (1 - .30 * np.clip(j1[..., 1] / (.05 * H), 0, 1))[..., None]; c = M.mix(c, M.PALE, fall * .35)
        run = fbm3(W, 3. + .06 * H, 5, 316, .55, .07).reshape(K.shape); below = np.clip((top - K) / (.6 * H + 2), 0, 1); c = M.mix(c, M.PLUM * 1.5, smooth((run - .02) / .5) * .62 * (1 - .5 * below)); c = M.mix(c, M.RUST, smooth((-run - .10) / .5) * .40); topc = M.BONE * (1 + .15 * fbm(X[-1:], Y[-1:], 5., 4, 317))[..., None]
        if mine: c = c * (1 - w_)[None, :, None] + c2 * w_[None, :, None]
        c = c if lid is not None else M.mix(c, c * .42, smooth((13 - S.near(X[0], Y[0], S.RIVER)[..., 0] + 4 * fbm(X[0], K[:, :], 6., 3, 323)) / 5) * .85); c = np.concatenate([c, np.broadcast_to(topc, cap.shape)]); th = world.seen_sun(P3.reshape(-1, 3)).reshape(face.shape); fr = smooth((9 - th) / 6) * smooth((nz2[..., 2] - .25) / .35) * .92; c = M.mix(c, c * .6, smooth((th - 6) / 6) * smooth((19 - th) / 6) * .45 * (1 - .5 * face)); out.append((P3.astype("f4"), np.clip(c, .01, .85).astype("f4"), fr.astype("f4")) + ((K.shape[0],) if lid is not None else ()))
    return out
LEDGE = ([(1.3, 0, 1), (.22, 2, 0), (.95, 0, 1), (.42, 2, 0), (.8, 1, 1), (.16, 3, 0), (1.05, 0, 1), (.12, 3, 0), (.62, 1, 1), (.34, 2, 1)])
def ledge_table():
    z, K, U, W = [0.0], [], [], []
    for h, k, hard in LEDGE: z.append(z[-1] + h); K.append(k); U.append(.06 if hard else -.24); W.append(hard)
    z = np.array(z); return z * 6.0 / z[-1], np.array(K), np.array(U), np.array(W)
def low(x, y): return S.E_at(x, y) + S.dip_at(x, y)
def edges():
    """The lines along which each hard bed breaks off, read once and shared."""
    az = np.radians(np.arange(-68, 68, .08)); rr = np.geomspace(95, 3300, 2600); A, R = np.meshgrid(az, rr); X, Y = np.sin(A) * R, np.cos(A) * R; K = S.K_at(X, Y); return [(i, lo, hi, lines(e0, az, rr, K, 1.2 * (hi - lo))) for i, e0, lo, hi in S.WALLS]
ONLY = None                                                                 # for quick looks: only these pieces of the wall at our ledge
def one(job):
    """One piece of work: (kind, ...). Runs in its own process."""
    if job[0] == "bed": _, i, j, lo, hi, P, px = job; return rockwall(P, lo, hi, px, 400 + 37 * i + j, low, S.BEDS[i][2])
    if job[0] == "pillar":                                                                    # pillars are walls that close on themselves, with their soft beds eaten to a waist
        _, (px0, py0, top, R, sd), px = job; foot = float(np.interp(low(np.array([px0]), np.array([py0]))[0], S.TE, S.TZ)) - 4; q = np.linspace(0, 2 * math.pi, 220) + math.atan2(py0, px0); rr2 = R * (1 + .46 * fbm(np.cos(q) * 1.2 + 9 * sd, np.sin(q) * 1.2, 1.5, 4, 330)); P = np.stack([px0 + np.cos(q) * rr2, py0 + np.sin(q) * rr2 * (.72 + .5 * ((sd * .37) % 1))], 1); P[-1] = P[0]
        return rockwall(P, foot, float(top), px, 900 + sd, lambda x, y: -np.hypot(x - px0, y - py0), 6 if top > 60 else 5, back=R * .62, lean=.03 + .035 * ((sd * .61) % 1), unit=.95 * R, tol=.10 * R, round_=R, soft=.13)
    _, px, face = job; RT = ledge_table(); return wall(S.LIP, 0.0, 6.0, px, 77, lambda x, y: S.ledge(x, y), RT=RT, dip=False, back=1.9, lean=.06, facets=.02, lid=lambda x, y: S.ledge_top(x, y, np.maximum(S.ledge(x, y), 0)), full=face, bands=True, only=ONLY)
if __name__ == "__main__":
    import concurrent.futures as cf, multiprocessing as mp
    ap = argparse.ArgumentParser(); ap.add_argument("--px", type=float, default=2.5); ap.add_argument("--face", action="store_true", help="also give the wall under our own feet its full detail (for the climb down)"); a = ap.parse_args(); t = time.time(); jobs = [("ledge", a.px, a.face)]
    for i, lo, hi, q in edges(): q.sort(key=lambda P: -len(P)); jobs += [("bed", i, j, lo, hi, P, a.px) for j, P in enumerate(q)]; print(f"bed {i}: {hi - lo:.0f} m high, {len(q)} edges", flush=True)
    jobs += [("pillar", p, a.px) for p in S.PILLARS]; n = int(os.environ.get("SL_WALL_JOBS", 10 if (os.cpu_count() or 8) > 64 else 1))
    if n > 1:
        with cf.ProcessPoolExecutor(n, mp_context=mp.get_context("spawn")) as ex: got = list(ex.map(one, jobs, chunksize=1))
    else: got = [one(j) for j in jobs]
    pieces = [p for g in got for p in g]
    f = S.ROOT / "tex" / f"mesh_walls_{a.px:g}.npz"; lids = [p for p in pieces if len(p) > 3]; pieces = [p[:3] if len(p) < 4 else (p[0][:p[3] + 1], p[1][:p[3] + 1], p[2][:p[3] + 1]) for p in pieces] + band.fallen(S.LIP, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(S.LIP, axis=0).T))])); keep.savez(f, n=len(pieces), nl=len(lids), **{f"lid{j}": p[0][p[3]:] for j, p in enumerate(lids)}, **{f"{k}{j}": p[q] for j, p in enumerate(pieces) for q, k in enumerate(("co", "col", "frost"))}); print(f"{f.name}: {len(pieces)} pieces, {sum(p[0].shape[0] * p[0].shape[1] for p in pieces)} points, {f.stat().st_size / 2**20:.0f} MB, {time.time() - t:.0f} s")
