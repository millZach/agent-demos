"""The rock band at the edge of our ledge, right of the gap (under the horns): beds of very different height, each broken in its own way. Used by land/cliffs.py.
s: metres along the edge, K: metres above the floor. The top edge and the lid behind it stay as cliffs.py makes them."""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
import shape as S, noise as N
fbm, fbm3, smooth, FLOOR, TOP = N.fbm2, N.fbm3, S.smooth, S.FLOOR, 6.0
BEGIN, FINE = 110.8, 119.5                                                  # from here on the new face; from here on the film sees it
c3 = lambda *v: np.array(v)
#        lower edge, name, colour, second colour
BEDS = [(-9.0, "deep", c3(.40, .345, .28), c3(.33, .28, .235)), (1.25, "soft", c3(.33, .25, .185), c3(.23, .145, .105)), (2.44, "brown", c3(.265, .195, .172), c3(.33, .235, .185)), (3.34, "clay", c3(.17, .12, .092), c3(.22, .15, .11)),
        (3.50, "pale", c3(.53, .452, .36), c3(.46, .38, .295)), (5.12, "slabs", c3(.40, .262, .152), c3(.47, .355, .235)), (5.60, "grey", c3(.33, .295, .258), c3(.40, .35, .295))]
SLIP = 139.25                                                               # here a block of the pale bed has slipped forward; it is a stone of its own (see fallen)
HOLES = [("pale", 127.2, 128.55, 4.62, .74), ("brown", 133.15, 134.6, 9.0, .66), ("slabs", 143.5, 144.65, 9.0, .52), ("pale", SLIP - 1.10, SLIP + 1.12, 9.0, .58)]      # blocks that are gone: bed, from, to, up to which height, how deep
MASTER = [(114.2, .05), (121.6, -.09), (130.35, .10), (137.4, -.04), (146.9, .12), (155.0, -.07), (163.5, .06), (176.0, .1), (190.0, -.05), (214.0, .08), (243.0, 0.0)]      # the few joints that run through several beds
def dip(s): return .028 * (np.clip(s, 112, 158) - 134) + .32 * fbm(s, 0 * s, 11., 3, 801)      # the beds climb a little towards the far end, so they are not parallel to the edge
KIND = dict(deep=(.6, 2.2, 1.4, 0, .1, .3), soft=(.3, 1.1, 1.4, .1, .2, .1), brown=(.30, 1.75, 1.7, .17, .13, .22), clay=(.5, 2.0, 1.0, 0, .3, .1), pale=(.42, 3.1, 1.45, 0, .09, .30), slabs=(.16, 1.05, 1.9, -.05, .16, .12), grey=(.22, 1.3, 1.7, .08, .2, .1))      # joints of each bed: least distance, how much more, how rarely, lean, how much the lean varies, how many stand open
def _set(name): return _joints(40 + _bed(name), *KIND[name], special=[(a, le, .9) for a, le in MASTER] if name in ("brown", "pale", "slabs") else ())
def _bed(n): return next(i for i, b in enumerate(BEDS) if b[1] == n)
def _joints(seed, lo, span, power, lean, wild, open_, special=()):
    """Joint positions along one bed. Returns place, lean, how open, how far its corners are worn."""
    r = np.random.default_rng(seed); s, out = 106.0, []
    while s < 284: out.append([s, r.normal(lean, wild) if r.random() > .16 else r.normal(lean, .02) + r.choice([-.42, .36]), float(r.random() < open_) * r.uniform(.5, 1), r.random(), 1.0]); s += lo + span * r.random() ** power
    for a, le, op in special: out = [q for q in out if abs(q[0] - a) > .34] + [[a, le, op, .75, 1.0]]
    for n, a, b, *_ in HOLES:
        if seed == 40 + _bed(n): out = [q for q in out if q[0] < a - .30 or q[0] > b + .30] + [[a, 0.0, 0.0, .3, 0.0], [b, 0.0, 0.0, .3, 0.0]]
    o = np.array(sorted(out)); gap = np.minimum(np.diff(o[:, 0], prepend=o[0, 0] - 1), np.diff(o[:, 0], append=o[-1, 0] + 1)); o[:, 1] = np.clip(o[:, 1], -.45 * gap, .45 * gap); return o
def _blocks(J, s, k, mid):
    """In which block a point lies, and how far it is to the joints left and right."""
    at = lambda j: J[j, 0] + J[j, 1] * (k - mid) + J[j, 4] * .10 * fbm(k + 3.7 * j, 0 * k + j, .55, 3, 820); i = np.clip(np.searchsorted(J[:, 0], s) - 1, 1, len(J) - 3)
    for _ in range(2): i = i - (s < at(i)) + (s >= at(i + 1)); i = np.clip(i, 1, len(J) - 3)
    return i, s - at(i), at(i + 1) - s
def _worn(dl, dr, Rs, db, dt, Rk):
    """How much is worn off a block near its edges: quarter rounds that run together at the corners."""
    X = np.clip(1 - np.minimum(dl, dr) / Rs, 0, 1); Z = np.clip(1 - np.minimum(db, dt) / Rk, 0, 1); q = X * X + Z * Z; R = (X * X * Rs + Z * Z * Rk) / (q + 1e-9); return R * (1 - np.sqrt(1 - np.minimum(q, 1) * .985))
def face(SS, K, edge):
    """How far the rock stands out (metres), its colour and how fresh it is. edge: how far out the old top edge stands at each column."""
    from rockwall import facets
    s1 = SS[0]; step = max(np.median(np.diff(s1)), 1e-3); ref = gaussian_filter1d(edge, max(1.0, 1.3 / step), mode="nearest"); sh = K.shape; k = K - dip(s1)[None]; o = np.zeros(sh); c = np.zeros(sh + (3,)); fresh = np.zeros(sh); dark = np.zeros(sh); ds = np.zeros(sh); dk = np.zeros(sh); dc = np.gradient(s1); dr_ = (K[-1] - K[0]) / (sh[0] - 1); EPS = .004; near_ref = gaussian_filter1d(edge, max(.8, .16 / step), mode="nearest")
    kb = np.stack([b[0] + (.17 if b[1] in ("pale", "clay", "brown") else .11) * fbm(s1, 0 * s1, 2.3, 4, 810 + i) for i, b in enumerate(BEDS)] + [np.full(len(s1), 99.)]); J = _set("pale"); g = np.random.default_rng(55); lost = np.where(g.random(len(J)) < .42, -g.uniform(.10, .62, len(J)), g.uniform(-.06, .05, len(J))); hole = HOLES[2]; kb[5] += lost[np.clip(np.searchsorted(J[:, 0], s1) - 1, 0, len(J) - 1)] * (np.abs(s1 - SLIP) > 1.1) + .16 * fbm(s1, 0 * s1, .8, 4, 819) - .30 * ((s1 > hole[1]) & (s1 < hole[2])); black = TOP - np.clip(.31 + .42 * fbm(s1, 0 * s1, 2.1, 4, 818), .19, .47); bed = np.sum([k >= kb[i][None] for i in range(1, len(BEDS))], 0); w1 = fbm(SS, K, .33, 4, 830); w2 = fbm(SS, K, .11, 3, 831)
    lam = fbm(k, .05 * SS, .10, 4, 832)                                           # thin layers inside the beds
    for b, (_, name, c0, c1) in enumerate(BEDS):
        on = bed == b
        if not on.any(): continue
        s, q = SS[on], k[on]; col_ = np.broadcast_to(np.arange(sh[1])[None], sh)[on]; lo, hi = kb[b][col_], np.minimum(kb[b + 1], black - dip(s1))[col_]; db, dt = q - lo, np.maximum(hi - q, 0); mid = .5 * (BEDS[b][0] + (BEDS[b + 1][0] if b + 1 < len(BEDS) else 6.2)); base = ref[col_] + .34 * fbm(s, 0 * s, 6.5, 2, 840 + b); g = np.random.default_rng(900 + b)
        J = _set(name)
        i, dl, dr = _blocks(J, s, q, mid); wide = np.diff(J[:, 0], append=J[-1, 0] + 1)[i]; cs = J[i, 0] + .5 * wide; n = len(J); d_c, d_r = dc[col_], dr_[col_]; sx = np.where((dl < d_c) & (dl <= dr), EPS - dl, np.where(dr < d_c, dr - EPS, 0)); dl, dr, s = dl + sx, dr - sx, s + sx; sz = np.where((db < d_r) & (db <= dt), EPS - db, np.where(dt < d_r, dt - EPS, 0)); db, dt, q = db + sz, dt - sz, q + sz; tab = lambda f: f(size=n)[i]; u01 = tab(g.random); u02 = tab(g.random); near = np.minimum(dl, dr); left = dl < dr; op = np.where(left, J[i, 2], J[i + 1, 2]); wr = np.where(left, J[i, 3], J[i + 1, 3]); nw = 1 + 2.2 * np.clip(w1[on], -.3, .5)
        if name == "pale":
            a = np.clip(tab(g.normal) * .055, -.11, .11); m = np.clip(.105 + .075 * tab(g.normal), -.05, .27); out = base + .03 + a + m * (s - cs) + .022 * tab(g.normal) * (q - mid); Rs, Rk = (.030 + .115 * wr ** 2.2 + .05 * op) * nw, (.05 + .10 * u02) * nw
            f1, q1, e1 = facets(s + .10 * w1[on], q, .95, 851); brk = smooth((fbm(s, q, 2.3, 3, 852) + .02) / .16); f2, q2, _ = facets(s, q + .05 * w1[on], .30, 853); out += brk * (.075 * f1 + .020 * f2) + .045 * fbm(s, q, 1.5, 3, 854) + .016 * w1[on] + .007 * w2[on] + .012 * lam[on] * smooth((fbm(s, q, 1.7, 3, 855) + .05) / .15)
            has, hgt, slo, big = tab(g.random) < .62, .24 + .52 * tab(g.random), .16 * (tab(g.random) - .5), tab(g.random); back = np.where(big < .40, -(.14 + .75 * big), .16 * (big - .7)); e = q - (lo + hgt * (hi - lo) + slo * (s - cs) + .10 * w1[on]); more = np.where(has & (sz == 0) & (np.abs(e) < d_r), np.where(e >= 0, EPS - e, -EPS - e), 0); e, q, sz = e + more, q + more, sz + more; Rh = .025 + .05 * u01; X = np.clip(1 - np.abs(e) / Rh, 0, 1); out += np.where(has, np.where(e > 0, back, 0) - Rh * (1 - np.sqrt(1 - .98 * X * X)), 0)
            th_, sd = (.45 + .75 * tab(g.random)) * np.sign(tab(g.random) - .5), .30 * (tab(g.random) - .5); e2 = (s - cs - sd * wide) * np.cos(th_) + (q - mid) * np.sin(th_) + .16 * w1[on]; cut2 = tab(g.random) < .48; out += np.where(cut2, np.where(e2 > 0, 1, -1) * (.018 + .05 * u02) + .05 * e2 * (u01 - .4) - .03 * np.exp(-(e2 / .02) ** 2), 0)
            tone = (1 + .20 * (u01 - .5) + .10 * (q1 - .5) * brk + .16 * lam[on]) * (1 - .40 * has * np.exp(-(e / .022) ** 2)) * (1 - .35 * cut2 * np.exp(-(e2 / .022) ** 2)) * np.where(has & (e > 0) & (big < .40), .93, 1.0)
        elif name in ("slabs", "grey"):
            z = q + .05 * fbm(s, 0 * s, .9, 3, 856); L = np.cumsum(g.uniform(.045, .17, 60)) + BEDS[b][0] - 1.2; l = np.searchsorted(L, z); T1, T2 = g.random((n, 62)), g.random((n, 62)); t1, t2 = T1[i, np.clip(l, 0, 61)], T2[i, np.clip(l, 0, 61)]; dv = np.minimum(z - L[np.clip(l - 1, 0, 59)], L[np.clip(l, 0, 59)] - z)
            out = base - (.07 if name == "slabs" else .04) + .20 * (t1 - .5) + .14 * (u01 - .5) - .24 * (u02 < .22) + .20 * (t2 - .5) * (s - cs) + .030 * w1[on] + .012 * w2[on]; Rs, Rk = (.02 + .05 * wr) * nw, np.full(len(s), .035); out -= .035 * np.exp(-(dv / .014) ** 2); tone = (.82 + .42 * t2) * (1 - .30 * np.exp(-(dv / .016) ** 2))
        elif name == "brown":
            z = q + .07 * fbm(s, 0 * s, 1.6, 3, 857); L = np.array([2.0, 2.44, 2.62, 3.01, 3.12, 3.6]); l = np.clip(np.searchsorted(L, z), 1, 5); T1 = g.random((n, 6)); t1 = T1[i, l]; dv = np.minimum(z - L[l - 1], L[l] - z); a = np.clip(tab(g.normal) * .07, -.14, .14); m = np.clip(.07 + .11 * tab(g.normal), -.16, .30); f1, q1, _ = facets(s, q, .42, 858)
            out = base + .13 + a + m * (s - cs) + .07 * (t1 - .5) + .055 * f1 + .030 * w1[on] + .010 * w2[on] - .03 * np.exp(-(dv / .018) ** 2); Rs, Rk = (.03 + .09 * wr ** 1.5 + .04 * op) * nw, (.04 + .08 * u02) * nw; tone = (.84 + .34 * t1) * (1 + .18 * (q1 - .5)) * (1 - .25 * np.exp(-(dv / .02) ** 2))
        elif name == "clay": out = base - .24 + .10 * w1[on] + .03 * w2[on]; Rs, Rk = np.full(len(s), .01), np.full(len(s), .03); tone = 1 + .5 * w1[on]
        elif name == "soft":
            v = np.clip(1 - (q - lo) / 1.19, 0, 1); f1, q1, _ = facets(s, q, .24, 859); out = base - .12 + .55 * v ** 1.3 + .035 * f1 + .06 * w1[on] + .05 * lam[on]; Rs, Rk = np.full(len(s), .03), np.full(len(s), .04); tone = 1 + .30 * (q1 - .5) + .8 * lam[on]
        else: f1, q1, _ = facets(s, q, .7, 860); out = base + .44 + .10 * (u01 - .5) + .07 * f1 + .04 * w1[on]; Rs, Rk = (.05 + .1 * wr) * nw, (.05 + .1 * u02) * nw; tone = 1 + .2 * (q1 - .5)
        out -= _worn(dl, dr, np.maximum(Rs, .012), db, dt, np.maximum(Rk, .012)) + op * (.10 + .16 * wr) * np.exp(-(near / (.018 + .022 * op)) ** 2); fr = np.zeros(len(s))
        if name in ("pale", "brown"):                                               # corners broken away along a flat plane
            for e in range(2):
                P = [g.random(n)[i] for _ in range(5)]; du = np.where(P[0] < .5, dl, dr); dv = np.where(P[1] < .5, db, dt); t = 1 - du / (.12 + .50 * P[2] ** 1.6) - dv / (.12 + .55 * P[3] ** 1.6) + .35 * w1[on]; has = P[4] < (.40 if name == "pale" else .30); out -= has * np.where(t > 0, .030 + (.10 + .20 * P[2] * P[3]) * np.maximum(t, 0), 0); fr = np.maximum(fr, has * smooth(t / .06))
        for nn_, a, _, up, d in HOLES:
            if nn_ != name: continue
            e = up + .26 * fbm(s, 0 * s, .60, 3, 870) - q; inn = i == np.abs(J[:, 0] - a).argmin(); more = np.where(inn & (sz == 0) & (np.abs(e) < d_r), np.where(e >= 0, e - EPS, e + EPS), 0); q, sz, e = q + more, sz + more, e - more; f1, _, _ = facets(s, q, .40, 872); inn &= e > 0; out = np.where(inn, np.maximum(base - d, -.80) + .12 * f1 + .06 * w1[on] + .10 * np.exp(-np.maximum(q - lo, 0) / .12), out); fr = np.where(inn, .9, fr); op = np.where(inn, 0, op)
        mixc = smooth((fbm(s, 3 * q, 1.3, 4, 861 + b) + .05) / .22)[:, None]; o[on] = out; c[on] = (c0 * (1 - mixc) + c1 * mixc) * np.clip(tone, .5, 1.5)[:, None]; fresh[on] = fr * .8; dark[on] = np.maximum((.30 + .45 * op) * np.exp(-(near / .022) ** 2), .45 * np.exp(-(np.minimum(db, dt) / .025) ** 2)) * (name != "clay"); ds[on] = sx; dk[on] = sz
    # hollows worn into the lower half of the pale bed
    g = np.random.default_rng(77)
    for _ in range(34):
        a, z, wa, wz, d = g.uniform(112, 200), 3.62 + .95 * g.random() ** 1.7, g.uniform(.09, .30), g.uniform(.06, .17), g.uniform(.05, .15)
        if any(p - .3 < a < q_ + .3 for _, p, q_, *_ in HOLES): continue
        e = 1 - ((SS - a) / wa) ** 2 - ((k - z) / np.where(k > z, wz * .75, wz * 1.35)) ** 2 + .8 * w1; h = smooth(e / .55) * (bed == _bed("pale")); o -= d * h; dark = np.maximum(dark, .15 * h)
    # the thin black bed on top: its upper edge is the old one
    top = K >= black[None]; g = np.random.default_rng(31); J = _joints(31, .14, 1.25, 1.7, .05, .22, .3); i, dl, dr = _blocks(J, SS[top], K[top], 5.8); n = len(J); near = np.minimum(dl, dr); db = K[top] - np.broadcast_to(black[None], sh)[top]; f1, q1, _ = facets(SS[top], K[top], .17, 875); col_ = np.broadcast_to(np.arange(sh[1])[None], sh)[top]; free = 1 - smooth((K[top] - (TOP - .085)) / .075)
    d_c, d_r = dc[col_], dr_[col_]; sx = np.where((dl < d_c) & (dl <= dr), EPS - dl, np.where(dr < d_c, dr - EPS, 0)) * free; dl, dr = dl + sx, dr - sx; sz = np.where(db < d_r, EPS - db, 0) * free; db = db + sz; ds[top], dk[top] = sx, sz; near = np.minimum(dl, dr); lay = np.searchsorted([5.63, 5.74, 5.87], K[top] + .16 * fbm(SS[top], 0 * SS[top], .8, 3, 876)); tl = g.random((n, 4))[i, lay]
    out = near_ref[col_] * free + edge[col_] * (1 - free) + free * (.03 + .14 * (tl - .5) + .08 * (g.random(n)[i] - .5) + .22 * (g.random(n)[i] - .5) * (SS[top] - J[i, 0]) + .012 * f1 + .03 * w1[top] - _worn(dl, dr, np.full(len(dl), .03), db, 9 + 0 * db, np.full(len(dl), .04)) - .05 * J[i, 2] * np.exp(-(near / .03) ** 2)); o[top] = out; tn = .75 + .75 * g.random(n)[i] ** 2 + .3 * (q1 - .5); c[top] = c3(.075, .060, .064) * tn[:, None]; fresh[top] = 0; dark[top] = .4 * np.exp(-(near / .025) ** 2)
    # weather: rain has drawn dark streaks down from the upper edge of the pale bed, rust under the partings, dust lies where it can
    run = fbm3(np.stack([SS.ravel(), 0 * SS.ravel(), .13 * K.ravel()], -1), .42, 4, 880, .6).reshape(sh); pale = bed == _bed("pale"); down = np.clip((kb[_bed("slabs")][None] - k) / 1.5, 0, 1); st = smooth((run - .03) / .20) * (1 - .75 * down) * pale * ~top; c = c * (1 - .60 * st)[..., None] * (1 - st[..., None] * c3(0, .02, .03)); ru = smooth((-run - .06) / .22) * (pale | (bed == _bed("brown"))) * ~top; c = c * (1 - ru[..., None] * .34 * c3(.10, .45, .75))
    c = c * (1 - fresh[..., None] * .75) + fresh[..., None] * .75 * np.where((bed == _bed("brown"))[..., None], c3(.36, .265, .215), c3(.60, .475, .345)) * (1 + .5 * w1)[..., None]; c = c * (1 - np.clip(dark, 0, .8))[..., None] * (1 + .20 * w1 + .12 * w2)[..., None]; calm = 1 - smooth((K - (TOP - .085)) / .075); return np.maximum(o, -.86), np.clip(c, .012, .8), ds * calm, dk * calm
def foot(s, Q, n):
    """Down to which height the face has to be made at each place: a little below the ground in front of it."""
    g = np.minimum(S.height(Q[:, 0] + n[:, 0] * .35, Q[:, 1] + n[:, 1] * .35, back=1.0), S.height(Q[:, 0] + n[:, 0] * .8, Q[:, 1] + n[:, 1] * .8, back=1.0)); st = max(np.median(np.diff(s)), 1e-3); w = max(3, int(1.2 / st)); return np.clip(gaussian_filter1d(minimum_filter1d(g, 2 * w + 1, mode="nearest"), w, mode="nearest") - FLOOR - .30, -1.0, 4.4)
def stone(g, a, nv, nu, frame, mid, b, crisp=14.0, cuts=(1.08, 1.42)):
    """A broken block: a box with half sides a, its faces a little askew, nine more planes cutting its corners. frame: its three axes, mid: where it lies, b: which bed it comes from (9: the black one)."""
    from mesh import normals
    v, u = np.meshgrid(np.linspace(-.5 * math.pi, .5 * math.pi, nv), np.linspace(0, 2 * math.pi, nu), indexing="ij"); D = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], -1); N_ = np.concatenate([np.eye(3), -np.eye(3), g.normal(size=(9, 3))]) + np.r_[g.normal(size=(6, 3)) * (.13 if crisp < 20 else .05), np.zeros((9, 3))]; N_ /= np.linalg.norm(N_, axis=1)[:, None]; h = np.r_[np.ones(6), g.uniform(*cuts, 9)]
    w = 1 / np.maximum(np.einsum("...c,kc->...k", D, N_) / h, 1e-3); r = -np.log(np.exp(-crisp * w).sum(-1) + 1e-300) / crisp; X = D * np.clip(r, .3, 1.6)[..., None]; far = 9 * g.random(3); X = X * (1 + .10 * fbm3((X * 1.7 + far).reshape(-1, 3), .9, 4, 890).reshape(nv, nu))[..., None] * a; X = X + D * (.045 * fbm3((X + far).reshape(-1, 3), .30, 4, 892).reshape(nv, nu) * min(1, a[0] / .4))[..., None]; X[:, -1] = X[:, 0]; hgt = X[..., 2]
    lay = fbm(hgt, .05 * X[..., 0] + far[0], .10, 4, 832); X = X @ frame + mid; n = normals(X); c0 = c3(.085, .068, .070) if b == 9 else BEDS[b][2] * .5 + BEDS[b][3] * .5; c = c0 * .92 * (1 + .30 * (g.random() - .5) * (crisp < 20)) * (1 + .5 * fbm3((X * 1.0).reshape(-1, 3), .25, 4, 891).reshape(nv, nu) + .14 * lay)[..., None]
    turn = lambda q: np.ascontiguousarray(np.swapaxes(q, 0, 1)[::-1], "f4"); return turn(X), turn(np.clip(c, .02, .75)), np.zeros((nu, nv), "f4")          # rows go round the stone, columns from pole to pole: programs that walk along the last row of every wall piece (plants/place.py) must find a line there, not one point
# Pieces that have fallen: metres along the edge, out from it, size, which bed (9: the black one). None lies on a plant, and none between 129.4 and 133.3, where the runner comes through.
FALLEN = [(127.7, 0.75, 0.78, 4), (128.7, 1.35, 0.52, 4), (127.66, 1.64, 0.36, 4), (126.61, 1.08, 0.3, 4), (129.0, 0.55, 0.26, 4), (134.1, 0.7, 0.5, 2), (134.66, 1.18, 0.34, 2), (138.4, 1.05, 0.4, 4),
          (140.6, 0.75, 0.56, 4), (141.44, 1.44, 0.3, 4), (140.12, 1.42, 0.24, 4), (144.0, 0.6, 0.42, 5), (144.9, 1.15, 0.3, 4), (143.2, 1.0, 0.22, 5), (145.39, 0.94, 0.34, 4), (148.7, 0.38, 0.46, 4),
          (150.2, 1.2, 0.26, 4), (124.08, 0.05, 0.44, 4), (123.1, 1.3, 0.27, 2), (123.43, 2.29, 0.2, 4), (121.9, 0.8, 0.33, 2), (136.2, 0.7, 0.28, 2), (137.45, 1.38, 0.18, 4), (128.76, 0.2, 0.09, 5),
          (126.5, 0.17, 0.21, 2), (133.65, 0.64, 0.09, 9), (141.49, 0.51, 0.21, 4), (122.54, 0.94, 0.22, 2), (135.39, 1.21, 0.16, 9), (140.7, 0.22, 0.19, 9), (137.1, 0.17, 0.18, 5), (128.98, 0.13, 0.15, 4),
          (122.4, 1.25, 0.21, 2), (144.04, 1.05, 0.14, 5), (138.52, 0.22, 0.22, 5), (142.01, 1.23, 0.18, 5), (128.36, 0.56, 0.13, 9), (144.33, 0.46, 0.1, 4), (135.38, 0.41, 0.18, 9), (150.34, 0.23, 0.21, 9),
          (122.73, 0.2, 0.08, 9), (139.0, 0.99, 0.08, 9), (147.17, 0.45, 0.13, 9), (128.63, 0.22, 0.14, 2), (127.08, 2.09, 0.13, 4), (148.42, 0.64, 0.18, 9), (122.55, 0.15, 0.08, 4), (149.32, 0.15, 0.17, 5),
          (142.28, 0.54, 0.17, 9), (127.17, 0.2, 0.08, 4), (122.7, 0.05, 0.08, 9), (128.56, 1.0, 0.12, 4), (142.59, 1.47, 0.13, 4), (142.6, 0.9, 0.34, 9), (135.6, 1.1, 0.3, 9), (123.8, 1.2, 0.36, 9)]
def fallen(P, L, avoid=None):
    """Broken blocks on the slope below, each a grid of points around a many-sided stone. P: the edge, L: metres along it."""
    from mesh import normals
    g = np.random.default_rng(12); at = FALLEN; out = []
    for s, d, size, b in at:
        p = np.array([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]); q = np.array([np.interp(s + .4, L, P[:, 0]), np.interp(s + .4, L, P[:, 1])]) - p; q /= np.linalg.norm(q); m = np.array([-q[1], q[0]]); m = m if S.ledge(*(p + m)[:, None])[0] < 0 else -m; p = p + m * (.45 + d); a = size * np.array([.5, .5 * g.uniform(.6, .95), .5 * g.uniform(.45, .8)]) * 1.15
        if avoid is not None and len(avoid) and np.hypot(*(avoid[:, :2] - p).T).min() < .55 * size + .16: continue
        nv, nu = (30, 46) if size > .3 else (16, 24) if size > .17 else (10, 15); Z = S.height(np.array([p[0], p[0] + .3, p[0]]), np.array([p[1], p[1], p[1] + .3]), back=1.0); nz = np.array([-(Z[1] - Z[0]) / .3, -(Z[2] - Z[0]) / .3, 1]); nz /= np.linalg.norm(nz); nz = nz + g.normal(size=3) * .16; nz /= np.linalg.norm(nz); t1 = np.cross(nz, [math.cos(q0 := g.uniform(0, 6.28)), math.sin(q0), 0]); t1 /= np.linalg.norm(t1); out.append(stone(g, a, nv, nu, np.stack([t1, np.cross(nz, t1), nz]), np.array([p[0], p[1], Z[0]]) + nz * a[2] * g.uniform(.42, .78), b))
    # the block that has slipped forward: it has slid down on the clay under it, stands turned and leans out
    p = np.array([np.interp(SLIP, L, P[:, 0]), np.interp(SLIP, L, P[:, 1])]); q = np.array([np.interp(SLIP + .8, L, P[:, 0]), np.interp(SLIP + .8, L, P[:, 1])]) - np.array([np.interp(SLIP - .8, L, P[:, 0]), np.interp(SLIP - .8, L, P[:, 1])]); q /= np.linalg.norm(q); m = np.array([-q[1], q[0]]); m = m if S.ledge(*(p + m)[:, None])[0] < 0 else -m; t1, up, no = np.r_[q, 0.0], c3(0, 0, 1.0), np.r_[m, 0.0]
    a1, a2, a3 = math.radians(-8.0), math.radians(6.5), math.radians(7.0); t1, up = t1 * math.cos(a1) + up * math.sin(a1), up * math.cos(a1) - t1 * math.sin(a1); up, no = up * math.cos(a2) + no * math.sin(a2), no * math.cos(a2) - up * math.sin(a2); t1, no = t1 * math.cos(a3) + no * math.sin(a3), no * math.cos(a3) - t1 * math.sin(a3)
    k0 = 4.02 + float(dip(np.array([SLIP]))[0]); out.append(stone(np.random.default_rng(5), c3(.96, .45, .80), 76, 170, np.stack([t1 * np.sign(np.dot(np.cross(t1, no), up)), no, up]), np.r_[p + m * .20, FLOOR + k0], 4, crisp=30.0, cuts=(1.26, 1.60)))
    return out
