"""The big mass of her hair, falling apart into strands as real hair does. Head space, units as in shape.py (.96 mm).
The 570 thin locks of the approved hairdo lie fixed in hairdo.npz. From them, step by step finer:
  bundles   the thin locks of each big one gather in three to five round bundles that turn slowly about themselves (they used to lie side by side like a ribbon)
  strands   each lock falls apart into four strands of about 10 to 90 hairs that stick together, each with its own waves, its own length and its own bend at the end; some change over to another lock and cross the others
  tips      towards its end a strand parts again into two or three; its hairs end one after the other over the last five centimetres, whatever the length of the lock
  hairs     some keep only roughly to their strand, some leave altogether"""
import os
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as gf
import hair as H, paint, place, shape
from shape import EX
ss, unit = paint.ss, H.unit
# pull: how far the locks gather in bundles. turn: how much a bundle twists (radians). tight: how close the hairs of a strand swim at its end. loose: share of hairs that keep only roughly to their strand. fly: single hairs that leave.
# over: share of strands that cross to another lock. weave, wave: slow and quick waves of the strands (units). bend: how far the ends of the strands part. split: the same for their tips. wide: thickness of the locks. thin: how unequal the strands are in length (units)
LOOKS = dict(a=dict(pull=.55, turn=.9, tight=.70, loose=.13, fly=.035, over=.08, weave=1.7, wave=.8, bend=8., split=2.4, wide=1.0, thin=15., fill=.105, short=900),
             b=dict(pull=.74, turn=1.3, tight=.82, loose=.09, fly=.030, over=.12, weave=2.4, wave=.7, bend=11., split=3.0, wide=.85, thin=18., fill=.085, short=380),
             c=dict(pull=.62, turn=1.1, tight=.74, loose=.12, fly=.055, over=.14, weave=2.8, wave=1.8, bend=14., split=3.8, wide=1.05, thin=20., fill=.100, short=1300))
LOOK = os.environ.get("HAIR_LOOK", "b")          # the lead chose b on 23 December
MORE, NP, M = 46., 60, 4          # a lock goes on so far past its old end (only few hairs get there), points along it, strands in it


def frames(Q, r):
    """two directions across each lock that turn with it and never flip"""
    T = unit(np.gradient(Q, axis=1)); u = unit(np.cross(T[:, 0], r.normal(size=(len(Q), 3)))); E = np.zeros_like(Q)
    for i in range(Q.shape[1]): u = unit(u - T[:, i] * (u * T[:, i]).sum(1)[:, None]); E[:, i] = u
    return E, np.cross(T, E)


def before_eyes(P, eyes=(-1, 1), wide=19., high=12.5):
    """hairs that would hang before one of her eyes, seen from the film's camera on its whole way (it backs away on one line)"""
    bad = np.zeros(len(P), bool)
    for far in (.6, 1., 1.6):
        c = H.BUBBLE + (H.EYE - H.BUBBLE) * far; k = (c[1] - 12.) / np.maximum(c[1] - P[..., 1], 1e-3); q = c + (P - c) * k[..., None]
        for s in eyes: bad |= ((P[..., 1] > 12.) & (np.abs(q[..., 0] - s * EX) < wide) & (np.abs(q[..., 2]) < high)).any(1)
    return bad


PLANET = unit(np.array([-.36, -1, .20]))          # where the planet stands (world.PLANET_DIR, room). It is 31 degrees wide, so only what is close to her skin throws a shadow with an edge


def crosses(P, v, low=5., near=12.):
    """hairs that hang before her forehead, brows or eyes in the film's camera (on its whole way), or so close before them (`near`) that the planet draws their shadow there. The director saw them as "weird streaks on her forehead". The clean part begins `low` units below the hairline"""
    a = paint.angle(v); clean = (v[:, 2] - np.interp(a, *paint.LINE) < -low) & (v[:, 2] > -14) & (a < 74); at_ = (v[:, 1] > -45) & (np.abs(v[:, 0]) < 84) & (v[:, 2] > -34) & (v[:, 2] < 95); S, clean = v[at_], clean[at_]; bad = np.zeros(len(P), bool); mid = np.array([0, 20., 25.]); o0 = place.back(np.zeros((1, 3)))[0]; L = unit(place.back(PLANET[None])[0] - o0); s1 = unit(np.cross(L, [0, 0, 1.])); s2 = np.cross(s1, L); w = .6 * np.tan(np.radians(15.5))
    near_ = np.flatnonzero(((P[..., 1] > -35) & (np.abs(P[..., 0]) < 110) & (P[..., 2] > -40) & (P[..., 2] < 125)).any(1)); m = 5; pts = P.shape[1]; t = np.linspace(0, pts - 1, (pts - 1) * m + 1)[2:]; i = np.minimum(t.astype(int), pts - 2); q = (t - i)[None, :, None]
    eyes_ = [H.BUBBLE + (H.EYE - H.BUBBLE) * k for k in (.6, 1., 1.6)]; views = [(c, unit(mid - c)) for c in eyes_] + [(None, -unit(L + s1 * x + s2 * y)) for x, y in ((0, 0), (w, 0), (-w, 0), (0, w), (0, -w))]
    for c, n in views:
        e1 = unit(np.cross(n, [0, 0, 1.])); e2 = np.cross(e1, n)

        def see(X):
            if c is None: return X @ e1, X @ e2, X @ n
            d = X - c; z = d @ n; k = ((mid - c) @ n) / z; return d @ e1 * k, d @ e2 * k, z
        x, y, z = see(S); x0, y0 = x.min(), y.min(); g = .8; nx, ny = int((x.max() - x0) / g) + 2, int((y.max() - y0) / g) + 2; j = np.argsort(-z); cell = ((x[j] - x0) / g).astype(int) * ny + ((y[j] - y0) / g).astype(int); lab, dep = np.zeros(nx * ny, bool), np.full(nx * ny, -1e9); lab[cell] = clean[j]; dep[cell] = z[j]
        for part in np.array_split(near_, max(1, len(near_) // 6000)):
            F = P[part][:, i] * (1 - q) + P[part][:, i + 1] * q; x, y, z = see(F); u, w_ = np.floor((x - x0) / g).astype(int), np.floor((y - y0) / g).astype(int); ok = (u >= 0) & (u < nx) & (w_ >= 0) & (w_ < ny); k = np.where(ok, u * ny + w_, 0); gap = dep[k] - z; hit = ok & lab[k] & (gap > .3)
            if c is None: hit &= gap < near
            bad[part] |= hit.any(1)
    return bad


# the strands before her face (hair.wisps draws them), moved so that none hangs before an eye or the forehead: beside her cheeks and temples
STRANDS = list(H.STRANDS); STRANDS[0] = ([(-50, -18, 68), (-67, 8, 54), (-70, 28, 26), (-66, 34, -4), (-60, 38, -28), (-62, 40, -50), (-74, 36, -64), (-85, 30, -86), (-77, 26, -108), (-62, 28, -120)], 46, 1.0); STRANDS = [STRANDS[k] for k in (0, 1, 3, 4, 6)]          # three more used to hang before her forehead: they looked like scratches


def wisps(v, f, N, seed=12):
    """the hand-drawn strands before her forehead, temples and cheeks: each one falls apart into two to four fine ones that cling together, with a pointed end each and own lengths; a few hairs swim beside them. And the single hairs of hair.py"""
    from scipy.interpolate import CubicSpline
    old = H.by_hand(v, f, N); r = np.random.default_rng(seed + 500); t = np.linspace(0, 1, 40); P, tone = [old["P"][-70:]], [old["tone"][-70:]]
    for way, n, wd in STRANDS:
        way = np.array(way, float); x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; c = CubicSpline(x, way); m = max(2, round(n / 13)); part = r.choice(m, n, p=(lambda q: q / q.sum())(r.gamma(1.6, 1., m) + .25)); T = unit(c(np.linspace(0, x[-1], 40), 1)); u = unit(np.cross(T[0], r.normal(size=3))); E = []
        for q in T: u = unit(u - q * (u @ q)); E.append(u)
        E1 = np.array(E); E2 = np.cross(T, E1); long_ = np.r_[1., r.uniform(.68, .97, m - 1)]; a0, w0, f0 = r.uniform(0, 6.283, m), wd * r.uniform(.7, 2.7, m), r.uniform(2.2, 5.2, m); far = r.normal(size=(m, 2)) * r.uniform(1.0, 4.2, m)[:, None]; tint = r.normal(0, .10, m)
        for k in range(n):
            j = part[k]; free = r.random() < .24; e = long_[j] - r.exponential(.045) - (r.random() < .22) * r.uniform(0, .38); e = max(e, .3); s = t * e; y = s * 39; i0 = np.minimum(y.astype(int), 38); q = (y - i0)[:, None]; e1, e2 = (A[i0] * (1 - q) + A[i0 + 1] * q for A in (E1, E2)); a = a0[j] + 1.2 * s; g = w0[j] * (.35 + .65 * np.sin(f0[j] * s + a0[j]) ** 2) * ss(0, .18, s); end = np.clip((s - long_[j] + .45) / .5, 0, 1.2) ** 1.8
            rho = wd * (.16 * np.sqrt((part == j).sum()) + .08) * np.sqrt(r.random()) * (1.25 - .80 * ss(.35, 1., s / long_[j])) * (1 + .45 * np.sin(f0[j] * 1.7 * s + 2.1 * a0[j])) + (free * wd * r.uniform(.8, 3.4)) * ss(.05, .5, s); b = r.uniform(0, 6.283) + 2.0 * s; own = (.26 + .7 * free) * np.sin(r.uniform(5, 11) * s + r.uniform(0, 6.283)) * ss(0, .2, s)
            P.append((c(s * x[-1]) + e1 * (g * np.cos(a) + rho * np.cos(b) + own + far[j, 0] * end)[:, None] + e2 * (g * np.sin(a) + rho * np.sin(b) + own * .6 + far[j, 1] * end)[:, None])[None]); tone.append([np.clip(.46 + tint[j] + .09 * r.normal() + (r.random() < .06) * .28, 0, 1)])
    P, tone = np.concatenate(P), np.concatenate(tone); root = cKDTree(v).query(P[:, 0])[1]; P = P + (v[root] - N[root] * .6 - P[:, 0])[:, None] * (1 - ss(0, .16, t))[None, :, None]; P[:, 1:] = H.push(P[:, 1:], .8); high = P[:, 0, 2] - np.interp(paint.angle(P[:, 0]), *paint.LINE); keep = ~before_eyes(P) & ~crosses(P, v, near=30.) & (high > 10); rr = .035 * r.uniform(.82, 1.18, len(P))[:, None] * (1 - .50 * ss(.30, 1.0, t) - .22 * ss(.93, 1.0, t))[None]
    print(f"strands before her face: {keep.sum()} of {len(keep)} hairs", flush=True); return dict(P=P[keep], r=rr[keep], tone=tone[keep])


def parting(P):
    """how far these places lie from the line where her hair is parted (on her left, from the hairline back over the top)"""
    return P[..., 0] + 15 + .10 * (P[..., 1] + 20)


def kink(P):
    """the sharpest bend of every hair, degrees"""
    a = unit(np.diff(P, axis=1)); return np.degrees(np.arccos(np.clip((a[:, 1:] * a[:, :-1]).sum(2), -1, 1))).max(1)


EASE = {3: (.22, .55)}          # big locks whose end hooks back on itself: how much of that bend their thin locks keep (from, to). Lock 3, behind her left ear, looked like a small flag


def longer(P, fi, r):
    """the locks with even steps, going on past their old end on the bend they had there and a little of their own"""
    K, pts = P.shape[:2]; P = P.copy()
    for k, (lo, hi) in EASE.items():
        I = np.flatnonzero(fi == k); D = np.diff(P[I], axis=1); L = np.linalg.norm(D, axis=2); D = unit(D); d = D[:, 0]; keep = r.uniform(lo, hi, len(I))
        for i in range(1, pts - 1):
            c = np.cross(D[:, i - 1], D[:, i]); sn = np.linalg.norm(c, axis=1); a = np.arctan2(sn, (D[:, i - 1] * D[:, i]).sum(1)) * (1 - (1 - keep) * ss(.45, .65, i / (pts - 1))); w = c / np.maximum(sn, 1e-9)[:, None]; d = unit(d * np.cos(a)[:, None] + np.cross(w, d) * np.sin(a)[:, None] + w * ((w * d).sum(1) * (1 - np.cos(a)))[:, None]); P[I, i + 1] = P[I, i] + d * L[:, i][:, None]
    x = np.concatenate([np.zeros((K, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); la = x[:, -1]; n = 12; st = MORE / n; d = unit(P[:, -1] - P[:, -4]); kap = (d - unit(P[:, -10] - P[:, -13])) / (la * 9 / (pts - 1))[:, None]; kap *= np.minimum(1, (1 / 34.) / np.maximum(np.linalg.norm(kap, axis=1), 1e-9))[:, None]
    own = np.cross(d, unit(r.normal(size=(K, 3)))) / r.uniform(60, 200, K)[:, None]; q = P[:, -1]; E, X = [P], [x]
    for i in range(1, n + 1): d = unit(d + (kap * .85 + own * i / n) * st); q = q + d * st; E.append(q[:, None]); X.append((la + st * i)[:, None])
    E, X = np.concatenate(E, 1), np.concatenate(X, 1); Q = np.stack([np.stack([np.interp(np.linspace(0, X[l, -1], NP), X[l], E[l, :, c]) for c in range(3)], 1) for l in range(K)]); Q[:, 1:] = gf(Q, .8, axis=1, mode="nearest")[:, 1:]; return Q, la


def at(A, l, x):
    """row l of A at the (broken) step x"""
    x = np.clip(x, 0, A.shape[1] - 1.001); i = x.astype(int); m = (x - i)[..., None]; return A[l, i] * (1 - m) + A[l, i + 1] * m


def bundles(Q, la, fi, r, o):
    """locks of one big lock that lie close together gather round one of them, on all sides of it"""
    h = (la + MORE) / (NP - 1); out = Q.copy(); more = np.zeros(len(Q)); E1, E2 = frames(Q, r); T = unit(np.gradient(Q, axis=1))
    for k in range(int(fi.max()) + 1):
        I = np.flatnonzero(fi == k); mid = at(Q, I, np.minimum(.6 * np.median(la[I]), la[I]) / h[I]); g = r.integers(3, 6); c = mid[H.spread(mid, g)]
        for _ in range(6): w = np.linalg.norm(mid[:, None] - c[None], axis=2).argmin(1); c = np.array([mid[w == i].mean(0) if (w == i).any() else c[i] for i in range(g)])
        for i in range(g):
            J = I[w == i]
            more[J] = r.normal(-4, 17)                                                    # how much longer or shorter this bundle is than the hairdo says
            if len(J) < 2: continue
            far = np.linalg.norm(mid[w == i] - c[i], axis=1) + 99. * (la[J] < .75 * la[J].max()); m0 = J[far.argmin()]; turn = r.choice([-1, 1]) * r.uniform(.4, 1.3) * o["turn"]
            for l in J[J != m0]:
                run = np.arange(NP) * h[l]; x = run / h[m0]; m1 = np.full(NP, m0); C, t, e1, e2 = (at(A, m1, x) for A in (Q, T, E1, E2)); t = unit(t); D = Q[l] - C; a = turn * ss(20, 210, run)[:, None]; D = D * np.cos(a) + np.cross(t, D) * np.sin(a) + t * (t * D).sum(1)[:, None] * (1 - np.cos(a)); g_ = (np.clip(o["pull"] * r.uniform(.65, 1.3), 0, .92) * ss(25, 130, run))[:, None]; b = r.uniform(0, 6.283); rho = np.sqrt(r.random()) * 5.5 * o["wide"]
                out[l] = Q[l] * (1 - ss(0, 40, run))[:, None] + (C + D * (1 - g_) + (e1 * np.cos(b) + e2 * np.sin(b)) * (rho * ss(20, 90, run))[:, None]) * ss(0, 40, run)[:, None]
    out[:, 1:] = gf(out, 1.0, axis=1, mode="nearest")[:, 1:]; return out, more


def floating(v, f, N, dens, n=78000, seed=3, look=None):
    o = LOOKS[look or LOOK]; h_ = np.load(H.DO); fi = h_["fi"].astype(int); r = np.random.default_rng(seed + 100); LN = lambda q: q[:, 2] - np.interp(paint.angle(q), *paint.LINE)
    rimv = LN(v) + 2.5 * paint.noise(v * .13, 61, 2); top = ss(18, 40, v[:, 2]) * ss(-125, -85, v[:, 1]); dens = dens * (.10 * ss(-4, 0, rimv) + .22 * ss(-2, 6, rimv) + .30 * ss(0, 12, rimv) + .38 * ss(4, 20, rimv)) * (1 - .88 * top * np.exp(-(parting(v) / 1.0) ** 2)) + 1e-9
    Q, la = longer(h_["P"].astype(float), fi, r); G = Q[:, 0].copy(); K, F = len(Q), int(fi.max()) + 1; Q, own = bundles(Q, la, fi, r, o); E1, E2 = frames(Q, r); st = (la + MORE) / (NP - 1); run = np.arange(NP)[None] * st[:, None]; s = run / la[:, None]
    # the middle line of every strand
    U = lambda a, b: r.uniform(a, b, (K, M)); share = r.gamma(1.3, 1., (K, M)) + .10; share /= share.sum(1)[:, None]; end = (la - 3 + own.clip(-34, 24) + 6 * r.normal(size=F)[fi] + 13 * r.normal(size=K))[:, None] + o["thin"] * r.normal(size=(K, M)); end = np.clip(end, .42 * la[:, None], la[:, None] + MORE - 3)
    lw = o["wide"] * (1.0 + 2.6 * r.random(K) ** 1.5); sq = r.uniform(.6, 1.0, K); an, rd, tw = U(0, 6.283), np.sqrt(U(0, 1)), r.uniform(-1.8, 1.8, K)[:, None] + r.normal(0, .8, (K, M)); wa, wb, w1, w2 = o["wave"] * U(.2, 1.2), o["weave"] * U(.2, 1.6), U(34, 74), U(95, 210); q = [U(0, 6.283) for _ in range(4)]; bd = r.normal(size=(K, M, 3)) * (o["bend"] * r.gamma(1.6, .6, (K, M)))[..., None]; X = lambda A: A[..., None]
    R_ = run[:, None]; S_ = s[:, None]; rad = X(rd * lw[:, None]) * (.85 + 1.0 * S_ ** 2) + X(rd) * 2.8 * np.exp(-R_ / 70.); a = X(an) + X(tw) * S_; hold, slow = ss(12, 70, R_), ss(25, 120, R_)
    sx = rad * np.cos(a) + X(wa) * hold * np.sin(R_ / X(w1) * 6.283 + X(q[0])) + X(wb) * slow * np.sin(R_ / X(w2) * 6.283 + X(q[1])); sy = (rad * np.sin(a) + X(wa) * hold * np.sin(R_ / X(w1) * 5.47 + X(q[2]))) * X(np.repeat(sq[:, None], M, 1)) + X(wb) * slow * np.sin(R_ / X(w2) * 5.1 + X(q[3]))
    C = Q[:, None] + E1[:, None] * X(sx) + E2[:, None] * X(sy) + bd[:, :, None] * X(np.clip((R_ - X(end) + 85) / 110., 0, 1.3) ** 1.8)
    # some strands cross to another lock near by
    mid = at(Q, np.arange(K), .5 * la / st); near = cKDTree(mid).query(mid, k=7)[1]; cl, cj = np.nonzero(r.random((K, M)) < o["over"] * (1 + 1.2 * (ss(-50, -10, G[:, 1]) * ss(10, 35, G[:, 2]))[:, None])); to = near[cl, r.integers(2, 7, len(cl))]; tj = r.integers(0, M, len(cl)); x0 = r.uniform(.12, .5, len(cl)); mx = ss(x0[:, None], (x0 + r.uniform(.25, .45, len(cl)))[:, None], s[cl]); other = np.stack([at(C[to, tj], np.arange(len(cl)), run[cl, i] / st[to]) for i in range(NP)], 1); C[cl, cj] = C[cl, cj] * (1 - mx[..., None]) + other * mx[..., None]
    # single hairs
    R, ri = H.sample(v, f, dens, n, r); a = cKDTree(G).query(R + r.normal(0, 1.2, R.shape))[1]; j = (r.random(n)[:, None] > np.cumsum(share, 1)[a]).sum(1).clip(0, M - 1); lj = a * M + j; CC = C.reshape(K * M, NP, 3); count = np.bincount(lj, minlength=K * M)[lj]; u = r.random(n); fly = u < o["fly"]; loose = (r.random(n) < o["loose"]) & ~fly; free = loose | fly; tip = sb = r.normal(size=(K * M, 3, 3)) * (o["split"] * r.gamma(1.6, .6, (K * M, 3)))[..., None]; tip = sb[lj, r.integers(0, 3, n)]
    L = la[a]; e_ = end[a, j]; cut = e_ - r.exponential(9., n) - np.where(r.random(n) < .24, r.uniform(0, .5, n) * L, 0) + np.where(r.random(n) < .05, r.uniform(4, 34, n), 0) + free * r.normal(0, 12, n); cut = np.clip(cut, .24 * L, L + MORE - .5); pts = 42; t = np.linspace(0, 1, pts); O = R - G[a]; pd = parting(R); side = np.stack([1 + 0 * pd, .1 + 0 * pd, 0 * pd], 1); side -= (side * N[ri]).sum(1)[:, None] * N[ri]; side = unit(side) * (np.sign(pd) * 3.4 * np.exp(-np.abs(pd) / 7.) * ss(18, 40, R[:, 2]) * ss(-125, -85, R[:, 1]))[:, None]; ws = o["fill"] * np.sqrt(count) * r.uniform(.75, 1.35, K * M)[lj]
    an, lan, p1, p2 = r.uniform(0, 6.283, (4, n)); rd, lrd = np.sqrt(r.random((2, n))); tw = r.normal(0, 1.5, n); w3, w4 = r.normal(size=(2, n, 3)); f1, f2 = r.uniform(1.0, 2.4, n), r.uniform(3.0, 6.5, n); away = unit(unit(R - [0, -60., 14.]) * .5 + r.normal(size=(n, 3))) * (fly * (5 + r.gamma(2., 7., n)))[:, None]; f0 = r.uniform(.12, .75, n); out = np.zeros((n, pts, 3))
    for i in range(pts):
        run = t[i] * cut; x = run / st[a]; s = run / L; close = ss(1, 24, run)[:, None]; A, e1, e2 = (at(B, a, x) for B in (Q, E1, E2)); tp = (ws * (1.35 - (1.35 - (1 - o["tight"]) * .9) * ss(.2 * e_, e_, run)) + .05) * rd; k = (free * .85 * ss(.05, .45, s))[:, None]; lg = lw[a] * 1.6 * lrd * (.9 + 1.1 * s ** 2)
        p = at(CC, lj, x) + (e1 * np.cos(an + tw * s)[:, None] + e2 * np.sin(an + tw * s)[:, None]) * tp[:, None]; p = p * (1 - k) + (A + e1 * (lg * np.cos(lan + tw * .7 * s))[:, None] + e2 * (lg * np.sin(lan + tw * .7 * s) * sq[a])[:, None]) * k + tip * (np.clip((run - e_ + 48) / 60., 0, 1.3) ** 1.7 * np.where(free, .4, 1.))[:, None]
        out[:, i] = (A + O) * (1 - close) + p * close + w3 * ((np.sin(f1 * 3.1 * s + p1) - np.sin(p1)) * np.where(fly, 5.5, np.where(loose, 2.2, .45)) * ss(0, .4, s))[:, None] + w4 * ((np.sin(f2 * 3.1 * s + p2) - np.sin(p2)) * np.where(free, .7, .22) * ss(0, .3, s))[:, None] + away * (np.clip((s - f0) / (1.05 - f0), 0, 1.2) ** 1.7)[:, None] + side * (ss(0, 11, run) * (1 - ss(40, 130, run)))[:, None]
    # a few short fine ones that have only just grown stand off from the head
    q = o["short"]; rim = LN(R); w = np.exp(-((rim - 1.) / 6.) ** 2) * ss(-60, -20, R[:, 1]) * ss(-20, 10, R[:, 2]); w = r.choice(n, q, replace=False, p=.72 * w / w.sum() + .28 / n); l_ = 9 + r.gamma(2.2, 10., q); d = unit(N[ri[w]] * r.uniform(.25, .95, q)[:, None] + unit(out[w, 8] - out[w, 0]) * r.uniform(.2, 1., q)[:, None] + r.normal(0, .34, (q, 3))); b = np.cross(d, unit(r.normal(size=(q, 3)))) / r.uniform(18, 80, q)[:, None]; p = R[w]
    for i in range(1, pts): d = unit(d + b * (l_ / (pts - 1))[:, None]); p = p + d * (l_ / (pts - 1))[:, None]; out[w, i] = p
    new = np.zeros(n, bool); new[w] = True; far = ss(45, 95, t[None] * cut[:, None])[..., None] * ~new[:, None, None]; out = out * (1 - far) + H.keep_clear(out.reshape(-1, 3)).reshape(out.shape) * far; out = H.push(out, .9)
    for _ in range(3):                                                                                                                                  # a hair that was pushed aside must not have a kink
        k = np.flatnonzero(kink(out) > 40.); q = out[k]; q[:, 1:-1] = .5 * q[:, 1:-1] + .25 * (q[:, :-2] + q[:, 2:]); out[k] = H.push(q, .9)
    deep = (shape.at(out[:, 2:].reshape(-1, 3), shape.tab()).reshape(n, -1) < 0) & (np.abs(out[:, 2:, 0]) < 95) & (out[:, 2:, 1] > -180) & (out[:, 2:, 1] < 55) & (out[:, 2:, 2] > -180) & (out[:, 2:, 2] < 130); out[:, 0] = R - N[ri] * .8; before = crosses(out, v); keep = ~before_eyes(out) & ~deep.any(1) & (kink(out) < 95.) & ~before
    odd = r.random(n); tone = np.clip(.40 + .085 * r.normal(size=n) + .125 * r.normal(size=K * M)[lj] + .080 * r.normal(size=K)[a] + .065 * r.normal(size=F)[fi[a]] + np.where(odd < .045, .34, np.where(odd > .955, -.18, 0.)) + .20 * np.exp(-np.maximum(rim, 0) / 7.), 0, 1)
    rr = .0365 * (np.exp(r.normal(0, .13, n)).clip(.75, 1.35) * (.62 + .38 * ss(-4, 14, LN(R))) * np.where(new, .60, 1.))[:, None] * (1 - .50 * ss(.30, 1.0, t) - .22 * ss(.93, 1.0, t))[None]          # 70 thousandths of a millimetre where it grows, half of that at the end
    print(f"hair: {keep.sum()} of {n} hairs, the others would hang before her eyes or her forehead ({before.sum()}), go under her skin or have a kink", flush=True); return dict(P=out[keep], r=rr[keep], tone=tone[keep]), Q

def across(sets, v, most=35., least=2.):
    """single hairs that lie across all others at the upper edge of her forehead, seen from the film's camera: close to her they read as scratches. sets: hairs in head units, one array for each kind; gives one mask for each. A hair goes when it runs more than `most` degrees off the way its neighbours lie over more than `least` units"""
    from scipy.ndimage import gaussian_filter
    from scipy.spatial import cKDTree
    c = H.EYE; mid = np.array([0, 20., 60.]); n = unit(mid - c); e1 = unit(np.cross(n, [0, 0, 1.])); e2 = np.cross(e1, n); t = cKDTree(v[(v[:, 1] > -60) & (v[:, 2] > -10)]); g = 1.5; m = 140; D = []
    for P in sets:
        near = np.flatnonzero(((P[..., 1] > -45) & (np.abs(P[..., 0]) < 80) & (P[..., 2] > -5) & (P[..., 2] < 75)).any(1)); k = 6; q = np.arange(k) / k; F = P[near]; F = (F[:, :-1, None] + (F[:, 1:] - F[:, :-1])[:, :, None] * q[None, None, :, None]).reshape(len(near), -1, 3)
        z = (F - c) @ n; f = ((mid - c) @ n) / z; X = np.stack([(F - c) @ e1 * f, (F - c) @ e2 * f], -1); d = np.diff(X, axis=1); X = X[:, :-1]; F = F[:, :-1]; l = np.linalg.norm(d, axis=2); th = 2 * np.arctan2(d[..., 1], d[..., 0]); h = F[..., 2] - np.interp(paint.angle(F.reshape(-1, 3)), *paint.LINE).reshape(F.shape[:2]); on = (h > -14) & (h < 6) & (F[..., 1] > -40)
        far = np.full(on.shape, 99.); far[on] = t.query(F[on], distance_upper_bound=12, workers=8)[0]; on &= far < 9; i = np.clip(((X / g) + m / 2).astype(int), 0, m - 1); D.append((near, i[..., 0] * m + i[..., 1], l * on, th))
    C, S, W = (gaussian_filter(sum(np.bincount(i.ravel(), (l * w(th)).ravel(), m * m) for _, i, l, th in D).reshape(m, m), 1.6).ravel() for w in (np.cos, np.sin, np.ones_like)); way = np.arctan2(S, C); clear = np.hypot(C, S) / np.maximum(W, 1e-9); out = []
    for P, (near, i, l, th) in zip(sets, D):
        off = np.degrees(np.abs((th - way[i] + np.pi) % (2 * np.pi) - np.pi)) / 2; b = np.zeros(len(P), bool); b[near] = (l * (off > most) * (clear[i] > .45)).sum(1) > least; out.append(b)
    return out


def wool(P, gap=.0015, file=None):
    """which hairs (n, m, 3 in room metres) come nearer than gap to her sweater out/girl/knit.npz, measured at every millimetre along the hair and not only at its points (they are 8 mm apart); None without a sweater"""
    import os
    from scipy.spatial import cKDTree
    file = file or os.environ.get("PLANCK", ".") + "/out/girl/knit.npz"
    if not os.path.exists(file): return None
    k = np.load(file); V = np.concatenate([k[a] for a in k.files if a.endswith("_v") and k[a].ndim == 2 and k[a].shape[1] == 3]).astype(float); t = cKDTree(V[::2]); P = P.astype(float); bad = np.zeros(len(P), bool)
    near = np.flatnonzero((t.query(P.reshape(-1, 3), distance_upper_bound=.012, workers=8)[0].reshape(P.shape[:2]) < .012).any(1))
    if len(near):
        q = P[near]; n = int(np.ceil(np.linalg.norm(np.diff(q, axis=1), axis=2).max() / .001)); u = np.arange(n) / n; f = (q[:, :-1, None] + (q[:, 1:] - q[:, :-1])[:, :, None] * u[None, None, :, None]).reshape(len(q), -1, 3)
        bad[near] = (t.query(f.reshape(-1, 3), distance_upper_bound=gap, workers=8)[0].reshape(f.shape[:2]) < gap).any(1)
    return bad
