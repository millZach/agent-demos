"""Rock walls seen from a distance: massive stone split by upright joints of very different spacing, a few uneven partings, hollows with arched roofs,
faces broken into flat facets, a crest that has lost blocks. One sheet per wall, one point per picture pixel."""
import math
import numpy as np
from numba import njit, prange
from scipy.ndimage import gaussian_filter1d
import shape as S, noise as N, mesh as M, world, thin as TH
fbm, fbm3, smooth, FLOOR, F = N.fbm2, N.fbm3, S.smooth, S.FLOOR, 960.0
@njit(cache=True)
def rnd(i, j, s): return N.h2(i, j, s) / 4294967296.0
@njit(parallel=True, cache=True)
def joints(s, k, L, seed, wild=.86):
    """Upright cracks: how far each column stands out (in units of L), how open the crack beside it is (0..1), a number per column, and the distance to the crack in units of L."""
    o = np.empty((s.size, 4), np.float32)
    for q in prange(s.size):
        u = s[q] / L; c = int(math.floor(u)); e = [(wild * (rnd(c + j, 1, seed) - .5) + .16 * k[q] / L * (rnd(c + j, 2, seed) - .5)) + c + j for j in (-1, 0, 1, 2)]
        i = 0
        while i < 2 and u > e[i + 1]: i += 1
        a, b = u - e[i], e[i + 1] - u; w = max(e[i + 1] - e[i], .05); n = c - 1 + i; r, t = rnd(n, 3, seed), rnd(n, 5, seed) - .5; x = (a / w - .5)
        d0, d1 = rnd(n, 4, seed) ** 2.5, rnd(n + 1, 4, seed) ** 2.5; g = max(d0 * math.exp(-(a / (.03 + .05 * d0)) ** 2), d1 * math.exp(-(b / (.03 + .05 * d1)) ** 2))
        o[q, 0] = min(w, 1.3) * (.26 * (r - .5) + .34 * t * x - .20 * x * x); o[q, 1] = g; o[q, 2] = rnd(n, 6, seed); o[q, 3] = min(a, b)
    return o
@njit(parallel=True, cache=True)
def hollows(s, k, U, seed):
    """Places where the foot of the wall has been eaten back under an arch. 0..1"""
    o = np.zeros(s.size, np.float32); A = 2.6 * U
    for q in prange(s.size):
        c = int(math.floor(s[q] / A)); m = 0.0
        for i in (c - 1, c, c + 1):
            if rnd(i, 1, seed) > .34: continue
            w, h = U * (.35 + 1.0 * rnd(i, 2, seed)), U * (.22 + .62 * rnd(i, 3, seed) ** 1.5); x = (s[q] - (i + .2 + .6 * rnd(i, 4, seed)) * A) / w; y = (k[q] - .04 * U) / h; m = max(m, 1 - abs(x) ** 2.4 - max(y, 0.0) ** 2.0)
        o[q] = min(1.0, max(0.0, m * 2.2))
    return o
def facets(s, k, L, seed):
    """Broken faces: cells about L across, each its own flat plane tipped its own way (in units of L); a number per cell; how close its crack is."""
    b = N.blocks2(s, 1.25 * k, L, seed, .95, .35, .8); u, v, q, e = (b[..., i] for i in range(4)); return .34 * (q - .5) + .62 * (((q * 7.13) % 1) - .5) * (s - u) / L + .50 * (((q * 13.7) % 1) - .5) * (1.25 * k - v) / L, q, e / L
def outline(P, H, px, tol):
    """The edge as jointed rock breaks: straight pieces with corners. Returns points one picture pixel apart, the way along, the way out."""
    from cliffs import simplify, walk
    r = np.hypot(*P.T); Q = simplify(P, tol * np.clip(.7 + .6 * fbm(P[:, 0], P[:, 1], 90., 2, 301), .3, 1.4) + .0009 * r); r = np.hypot(*Q.T)
    if len(Q) < 2 or np.hypot(*np.diff(Q, axis=0).T).sum() < max(4 * px, .5 * H): return None
    return walk(np.array(Q), np.maximum(r / F * px, .012))
def room(q, n, bk, outward, base, inset=0.0):
    """How far the top may reach back at each place before it comes out on the other side of a narrow nose or a small butte. inset: how far both faces lean in at the top."""
    from scipy.ndimage import minimum_filter1d
    w = np.linspace(.12, 1.35, 12) * bk; x, y = q[:, 0][:, None] - n[:, 0][:, None] * w, q[:, 1][:, None] - n[:, 1][:, None] * w; k = outward(x, y); e0 = np.median(outward(q[:, 0], q[:, 1])); gone = k < e0; first = np.where(gone.any(1), w[np.argmax(gone, 1)], 1.35 * bk / .5); m = max(3, len(q) // 40); return gaussian_filter1d(minimum_filter1d(np.minimum(np.maximum(.5 * first - inset, .12 * bk), bk), 2 * m + 1, mode="nearest"), m, mode="nearest")
def rockwall(P, base, top, px, seed, outward, kind=6, back=None, lean=.07, unit=None, tol=None, round_=0.0, soft=0.0, dip=True):
    """One wall along the line P, from raw rock height base to top. unit: spacing of the main joints. round_: this line closes on itself (a pillar) of about that radius."""
    H = top - base; U = unit or S.joint(H); got = outline(P, H, px, tol or .05 * U)
    if got is None or np.hypot(*np.diff(got[0], axis=0).T).sum() < .8 * U or len(got[0]) < 12: return []
    Q, s = got; r = np.hypot(*Q.T); T = np.gradient(gaussian_filter1d(Q, max(1.0, .07 * U / np.median(r / F * px)), axis=0, mode="nearest"), axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; nn = np.stack([T[:, 1], -T[:, 0]], 1); h = max(.5, .02 * H); e = outward(Q[::7, 0] + nn[::7, 0] * h, Q[::7, 1] + nn[::7, 1] * h) - outward(Q[::7, 0] - nn[::7, 0] * h, Q[::7, 1] - nn[::7, 1] * h); nn = -nn if np.median(e) > 0 else nn
    R = np.random.default_rng(seed); np_ = int(np.clip(1.4 * H / U + 1.5, 2, 9)); part = [(base + H * z, U * R.uniform(.012, .040), U * R.uniform(.02, .075), U * R.uniform(-.02, .055), R.random(), R.uniform(0, 1e3)) for z in np.sort((np.arange(np_) + R.uniform(.1, .9, np_)) / np_ * .86 + .07)]
    out, cut = [], [0]
    while cut[-1] < len(Q) - 1: a = cut[-1]; lim = np.flatnonzero((r[a:] > r[a] * 1.5) | (r[a:] < r[a] / 1.5)); cut.append(min(a + max(8, lim[0]) if len(lim) else len(Q) - 1, len(Q) - 1))
    for a, b in zip(cut[:-1], cut[1:]):
        b = min(b + 3, len(Q) - 1); q, n, ss, rm = Q[a:b + 1], nn[a:b + 1], s[a:b + 1], np.median(r[a:b + 1])
        if H / rm * F < 3.5: continue                                                          # a bed three pixels high is only a thin line that sticks out
        dz = max(rm / F * px, .02) * .85; nz = max(8, int(1.1 * H / dz)); deep = max(4.5, .22 * H); zz = np.concatenate([np.linspace(base - deep, base - .08 * H - .5, max(3, int(deep / (4 * dz))), endpoint=False), np.linspace(base - .08 * H - .5, top, nz)]); K, SS = np.meshgrid(zz, ss, indexing="ij"); sh = K.shape; X, Y = np.broadcast_to(q[:, 0], sh), np.broadcast_to(q[:, 1], sh); W = np.stack([X, Y, K], -1).reshape(-1, 3); fl = lambda v: v.reshape(sh)
        w1 = fl(fbm3(W, .8 * U + 1, 3, 319 + seed % 7)); w2 = fl(fbm3(W, .22 * U + .5, 4, 320)); jt = lambda L, sd, am: joints((SS + am * U * w1).ravel(), (K - base).ravel(), L, sd).reshape(sh + (4,)); j1, j2, j3 = jt(1.05 * U, seed + 40, .20), jt(.40 * U, seed + 41, .10), jt(.14 * U, seed + 42, .05)
        # the crest: some columns have lost their tops, others only their edges
        lost = np.where(j1[-1, :, 2] < .20, (.12 + 1.1 * j1[-1, :, 2]) * U, 0) * (0 if round_ else 1) + .20 * U * smooth((fbm(X[0], Y[0], 1.3 * U + 3, 4, 318) - .02) / .35) * (.25 + .75 * np.round(j2[-1, :, 2] * 4) / 4) + .05 * U * j3[-1, :, 2]; river = S.near(X[0], Y[0], S.RIVER)[..., 0]; lost = lost * smooth((river - 9) / 9) + np.minimum(1.2, .10 * U) * smooth((9 - river) / 3); lost = np.minimum(lost, .5 * H); crest = top - lost; K = np.minimum(K, crest)
        wav = K + .07 * U * fbm(SS, 0 * SS + seed, 2.6 * U, 3, 331) + .018 * U * fbm(SS, 0 * SS + seed, .5 * U, 3, 332); o = 0 * K; seam = 0 * K
        for z, t, d, sb, tone, ph in part: m = smooth((fbm(SS + ph, 0 * SS, 3.2 * U, 3, 333) + .22) / .30); g = np.exp(-((wav - z) / t) ** 2) * m; o -= d * g; seam = np.maximum(seam, g); o -= sb * m * smooth((wav - z) / (.5 * t))
        thin = smooth((fbm(SS, 4 * K, 2.2 * U, 3, 334) - .10) / .25); bed = (wav / (.055 * U)) % 1; o += thin * .016 * U * (np.abs(bed - .5) * 2 - .5) * (1 + .6 * w2)
        hol = fl(hollows((SS + .12 * U * w2).ravel(), (K - base).ravel(), U, seed + 50)); f1, q1, e1 = facets(SS + .05 * U * w1, K + .04 * U * w2, .30 * U, seed + 60); f2, q2, e2 = facets(SS, K, .105 * U, seed + 61); f3, _, _ = facets(SS, K, .040 * U, seed + 62); brk = .30 + .95 * smooth((w1 + .12) / .35); fine_ = fl(fbm3(W, .05 * U + .3, 4, 335, .6))
        mild = .72 + .28 * smooth((H - 16) / 40); o += mild * U * (1.15 * 1.05 * j1[..., 0] + .95 * .40 * j2[..., 0] + .9 * .14 * j3[..., 0]) - U * (.20 * j1[..., 1] + .085 * j2[..., 1] + .030 * j3[..., 1]) + brk * mild * U * (.30 * f1 + .105 * f2 + .040 * f3) - .075 * U * hol + U * (.055 * w1 + .030 * w2 + .012 * fine_) + .03 * U - lean * (K - base) + .10 * U * np.exp(-np.maximum(K - base, -.08 * H) / (.12 * H))
        if soft: o -= soft * round_ * np.interp(K, S.SOFT_Z, S.SOFT_V)
        rel = (K - base) / H; body = np.where((rel > .35) & (rel < .75), o, np.nan); body = np.nan_to_num(np.nanmedian(body, 0), nan=0.0); up = smooth((rel - .72) / .08); o = o * (1 - up) + np.minimum(o, body - lean * (K - base - .55 * H) + .20 + (.05 if round_ else .03) * U) * up      # the top never stands out over the face like a roof
        Rr = U * (.035 + .09 * smooth((fbm(SS, 0 * SS, .8 * U, 3, 336) + .2) / .5)); t = np.clip((K - (crest - Rr)) / Rr, 0, 1); o -= Rr * (1 - np.sqrt(1 - .97 * t * t))
        if round_: far_in = -.70 * np.maximum(((q - P.mean(0)) * n).sum(1), .2 * round_); o = far_in + .05 * U * np.logaddexp(0, (o - far_in) / (.05 * U))      # a deep crack in a thin pillar must not come out on its other side as a blade
        dd = S.dip_at(X[0], Y[0]) if dip else np.zeros(sh[1]); P3 = np.stack([X + n[:, 0] * o, Y + n[:, 1] * o, FLOOR + K - dd], -1)
        # the top: from the broken crest back up to the level of the bench behind it
        high = rm > 900                                                                          # the great wall: its tops climb with the ground behind them
        bk = back or max(4.6, .0068 * rm + .05 * U, 1.3 * S.behind(H) + (3.5 if rm > 700 else 1.0)); m = max(5, int(bk / dz / (1.6 if FLOOR + top < 6 else 3.5))); edge = P3[-1]; mid = P.mean(0) - edge[:, :2]; far_ = np.hypot(*mid.T) + 1e-6; bk = .98 * far_ if round_ else np.full(sh[1], bk) if back else np.minimum(room(q, n, bk, outward, base, lean * H + (.15 if rm > 900 else .03) * U), np.where((FLOOR + top > 14 + np.median(dd)) & (rm < 900), 3.0 + .003 * rm + 1.5 * gaussian_filter1d(top - crest, 4, mode='nearest'), 1e9)); inn = -mid / far_[:, None] if round_ else n; w = (np.arange(1, m + 1) / m)[:, None] ** 1.3 * bk[None]; rise = np.broadcast_to((top - crest) * 1.0, (m, sh[1])) * smooth(w / (.62 * bk)); rub = .05 * U * smooth((top - crest) / (.05 * U)) * fbm(X[:1] + w, Y[:1] + .3 * w, .16 * U, 3, 337); cap = np.stack([edge[None, :, 0] - inn[None, :, 0] * w, edge[None, :, 1] - inn[None, :, 1] * w, edge[None, :, 2] + rise + rub + .04 * np.minimum(w, 1.5) + .05 * fbm(X[:1] + w, Y[:1], 3., 3, 315) - .16 * np.maximum(w - bk * .7, 0) * (1 if back else 0)], -1)
        above = FLOOR + top - float(np.median(dd)) > 14 and not back and not high                # seen from below only: the top closes behind lost blocks and then falls away unseen
        if above: cap[..., 2] -= .55 * np.maximum(w - .74 * bk[None], 0)
        if not back and not above and not high:
            real = S.height(cap[..., 0], cap[..., 1], back="top"); there = real > cap[..., 2] - max(2.5, .12 * H); first = np.where(there.any(0), np.argmax(there, 0), 0); row = np.arange(m)[:, None]; gone = ~there & (row > first[None]); last = np.where(there.any(0), np.where(gone.any(0), np.argmax(gone, 0) - 1, m - 1), max(1, m // 6)); over = np.maximum(row - last[None], 0); keep_ = np.minimum(row, last[None]); cap = np.take_along_axis(cap, np.broadcast_to(keep_[..., None], cap.shape), 0); real = np.take_along_axis(real, np.broadcast_to(keep_, real.shape), 0); w = np.take_along_axis(w, keep_, 0); cap[..., 2] -= np.minimum(over, 3) / 3 * min(4.0, .3 * H)      # where the rock behind the edge ends (a narrow nose), the top ends too and goes down behind it
            zp = cap[..., 2]; zt = np.minimum(real + .10 + .0004 * rm, zp + .25 * H); ok = smooth((zt - zp + 3.0) / 1.5) * smooth(w / (.55 * bk[None])) * (over == 0); cap[..., 2] = zp * (1 - ok) + zt * ok - .5 * smooth((w / bk[None] - .93) / .07)      # runs out into the real ground behind the edge
        if not back and high:                                                                              # runs out into the real ground behind the edge, as steeply as that climbs
            crest_z = cap[..., 2].copy(); real = S.height(cap[..., 0], cap[..., 1], back="top"); there = real > crest_z - max(2.5, .12 * H); first = np.where(there.any(0), np.argmax(there, 0), 0); row = np.arange(m)[:, None]; gone = ~there & (row > first[None]); last = np.where(there.any(0), np.where(gone.any(0), np.argmax(gone, 0) - 1, m - 1), max(1, m // 6)); over = np.maximum(row - last[None], 0); keep_ = np.minimum(row, last[None]); cap = np.take_along_axis(cap, np.broadcast_to(keep_[..., None], cap.shape), 0); real = np.take_along_axis(real, np.broadcast_to(keep_, real.shape), 0); w = np.take_along_axis(w, keep_, 0); cap[..., 2] -= np.minimum(over, 3) / 3 * min(4.0, .3 * H)      # where the rock behind the edge ends (a narrow nose), the top ends too and goes down behind it
            zp = cap[..., 2]; zt = np.minimum(real + .10 + .0004 * rm, zp + .25 * H + 1.25 * w); ok = smooth((zt - zp + 3.0) / 1.5) * smooth(w / (.45 * bk[None])) * (over == 0); z_ = zp * (1 - ok) + zt * ok - .5 * smooth((w / bk[None] - .93) / .07)
            sight = max(0.0, (FLOOR + top - float(np.median(dd)) - 2.8) / rm)                         # a top above our eyes is only seen where the ground behind it climbs faster than we look up; elsewhere it falls away, so that no slab shows against the sky
            if sight > .045: seen_ = smooth((zt - (edge[None, :, 2] + sight * w) + .3) / 1.2); z_ = z_ * seen_ + (zp - .55 * np.maximum(w - 2.5 - .002 * rm - 1.5 * gaussian_filter1d(top - crest, 4, mode='nearest')[None], 0)) * (1 - seen_)
            cap[..., 2] = z_
        # colour: beds shade into each other, rain has stained the face from the top down, broken places are fresh
        c0, c1 = M.KIND[kind] * (np.array([.98, 1.12, 1.36]) if kind == 6 else .90 if kind == 4 else 1.0), M.KIND[{6: 3, 5: 1, 4: 0, 2: 3, 0: 6}.get(kind, 0)]; lay = fbm(wav, 0 * wav + 7.7 * seed, .34 * U + .4, 4, 338); c = M.mix(np.broadcast_to(c0, sh + (3,)), c1, smooth((lay - .02) / .4) * .55); c = M.mix(c, M.BONE, smooth((-lay - .10) / .4) * .30); c = c * (1 + .20 * fbm(wav * 5, 0 * wav + 3.1 * seed, .30 * U + .4, 3, 339) + .10 * (j1[..., 2] - .5) + .16 * (j2[..., 2] - .5) + .16 * (q1 - .5) * brk + .10 * (q2 - .5) * brk + .10 * w2)[..., None]
        run = fl(fbm3(np.stack([W[:, 0], W[:, 1], W[:, 2] * .10], -1), .13 * U + .5, 4, 316, .6)) + .35 * fl(fbm3(np.stack([W[:, 0], W[:, 1], W[:, 2] * .05], -1), .9 * U, 3, 317)); fade = np.clip(1.15 - (crest - K) / (.95 * H), 0, 1); c = M.mix(c, M.PLUM * 1.7, smooth((run - .02) / .30) * fade * .72 * (1 - .7 * hol)); c = M.mix(c, M.RUST * 1.2, smooth((-run - .10) / .4) * .30); fresh = np.maximum(.8 * hol * smooth(w1 + .4), smooth(lost / (.10 * U) - .6) * smooth(1 - (crest - K) / (.5 * U))); c = M.mix(c, (M.PALE * .35 + c0 * .75), np.clip(fresh, 0, 1) * .5); c = c * (1 - .42 * np.clip(seam, 0, 1))[..., None] * (1 - .55 * np.clip(j1[..., 1] + .7 * j2[..., 1], 0, 1))[..., None]; c = M.mix(c, M.BONE * .92, smooth(1 - (K - base) / (.10 * H + .4)) * .45)
        c = M.mix(c, c * np.array([.36, .37, .40]), smooth((22 + 9 * fbm(X, K, 7., 3, 323) - river) / 9) * .92); topc = np.broadcast_to(M.BONE * .94, cap.shape) * (1 + .22 * fbm(X[:1] + w, Y[:1], 4., 4, 317))[..., None]; c = np.concatenate([c, M.mix(topc, c[-1:], .35)]); P3 = np.concatenate([P3, cap]); nv = M.normals(P3); th = world.seen_sun(P3.reshape(-1, 3)).reshape(P3.shape[:2]); fr = M.cold(P3[..., 0], P3[..., 1], th) * smooth((nv[..., 2] - .22) / .35) * .92; face = np.concatenate([np.ones(sh), np.zeros(cap.shape[:2])]); c = M.mix(c, c * .62, M.damp(th) * (1 - .55 * face)); j = TH.pick(TH.seen(P3).any(0) & TH.facing(q, n)); out.append((P3[:, j].astype("f4"), np.clip(c[:, j], .01, .85).astype("f4"), fr[:, j].astype("f4")))      # the back of a pillar only throws its shadow
    return out
