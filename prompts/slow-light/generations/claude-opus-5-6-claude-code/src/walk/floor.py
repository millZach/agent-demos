"""The clay floor along our way, from the foot of the ledge to the pool, as fine as our own eyes see it when we walk there. System Python, through walk/build.py. Writes tex/walk_floor.npz.
The big shapes and colours are the lead's own (land/shape.py, land/mesh.py), so nothing jumps at the edges; close to the way the photo cracks give way to clay plates cut as real shape."""
import math, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
from numba import njit, prange
import skins as K, route as R, carve as C, plan
from skins import S, M, N, fbm, smooth, mix, BONE, WET
Y0, Y1, SIDE = 8.6, 28.3, 9.6
_w = S.spline([(1.30, 7.5)] + [p for p in plan.WAY if p[1] >= 10.4] + [(3.10, 30.4)]); way = lambda y: np.interp(y, _w[:, 1], _w[:, 0])
# ---------------------------------------------------------------- marks of small feet
def small_feet(seed=71):
    """x, y, heading, size, depth, kind: 0 our own kind (long, three toes), 1 a hopper's pair of hind feet, 2 its little front feet, 3 a runner on two toes."""
    r = np.random.default_rng(seed); o = []; T = S.TRAILS[0]; seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(T, axis=0).T))])
    for k in range(9):                                                                                              # people went to the pool and back, in single file, some of it long ago
        off, back, age, s = r.normal(0, .34), r.random() < .45, r.uniform(.45, 1.0), r.uniform(0, 1)
        while s < seg[-1]:
            x, y = np.interp(s, seg, T[:, 0]), np.interp(s, seg, T[:, 1]); a = math.atan2(np.interp(s + .2, seg, T[:, 0]) - np.interp(s - .2, seg, T[:, 0]), np.interp(s + .2, seg, T[:, 1]) - np.interp(s - .2, seg, T[:, 1])); side = .11 * (1 if len(o) % 2 else -1); w = off + side + .25 * math.sin(s * .5 + k); o.append((x + w * math.cos(a), y - w * math.sin(a), a + (math.pi if back else 0) + r.normal(0, .10) + side * .8, r.uniform(.24, .29), .017 * age * r.uniform(.6, 1.2), 0)); s += r.uniform(.70, .92)
    for k in range(11):                                                                                              # hoppers and small runners crossing from cover to cover
        y = r.uniform(11, 28); x = way(y) + r.choice([-1, 1]) * r.uniform(5, 9); a = math.atan2(way(y) - x, r.uniform(-3, 3)) + r.normal(0, .3); hop = k % 3 != 2; z = r.uniform(.050, .085); d = 0
        for i in range(70):
            a += r.normal(0, .07) + .02 * math.sin(i * .3 + k); st = r.uniform(.24, .55) if hop else r.uniform(.17, .22); x += math.sin(a) * st; y += math.cos(a) * st; c, s_ = math.cos(a), math.sin(a)
            if hop: [o.append((x + w * c, y - w * s_, a + w * 1.5, z, .010, 1)) for w in (-.045, .045)]; [o.append((x + w * c - .11 * s_, y - w * s_ - .11 * c, a, z * .5, .006, 2)) for w in (-.018, .02)]
            else: w = .035 if i % 2 else -.035; o.append((x + w * c, y - w * s_, a, z * .9, .009, 3))
    return np.array(o)
@njit(parallel=True, cache=True)
def _feet(x, y, T, n, o, x0, y0, cell, W, H):
    r = np.zeros((x.size, 2), np.float32)
    for q in prange(x.size):
        a, b = int(math.floor((x[q] - x0) / cell)), int(math.floor((y[q] - y0) / cell)); z = 0.0; m = 0.0
        if a < 0 or b < 0 or a >= W or b >= H: continue
        for j in range(max(b - 1, 0), min(b + 2, H)):
            for i in range(max(a - 1, 0), min(a + 2, W)):
                for p in range(n[j * W + i], n[j * W + i + 1]):
                    X, Y, g, s, dep, kd = T[o[p]]; dx, dy = x[q] - X, y[q] - Y; u, v = (dx * math.sin(g) + dy * math.cos(g)) / s, (dx * math.cos(g) - dy * math.sin(g)) / s
                    if u * u + v * v > 1.1: continue
                    e = 9.0
                    if kd == 0: parts = ((-.30, .0, .16, .105), (.02, .0, .19, .135), (.30, -.135, .20, .042), (.36, .0, .22, .046), (.29, .135, .19, .042))
                    elif kd == 1: parts = ((-.12, .0, .34, .10), (.24, -.12, .22, .055), (.30, .0, .24, .06), (.24, .12, .22, .055), (.24, .12, .22, .055))
                    elif kd == 2: parts = ((.0, .0, .24, .16), (.24, -.13, .16, .06), (.28, .0, .17, .06), (.24, .13, .16, .06), (.24, .13, .16, .06))
                    else: parts = ((-.10, .0, .18, .11), (.22, -.10, .30, .07), (.22, .10, .30, .07), (.22, .10, .30, .07), (.22, .10, .30, .07))
                    for cu, cv, ru, rv in parts: d = math.sqrt(((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2); e = min(e, d)
                    t = min(max((1.12 - e) / .45, 0.0), 1.0); t = t * t * (3 - 2 * t); ridge = math.exp(-((e - 1.45) / .28) ** 2); z += -dep * t + .30 * dep * ridge; m = max(m, t)
        r[q, 0], r[q, 1] = z, m
    return r
# The giants' feet (giant/cast_new.py FOOT): one front foot of size 1, metres from the middle of the ankle; the hind one is .92 of it. A broad pad and four short toes close together: across, from, to, turned out (degrees), width
TOES = np.array([(-.375, .05, .52, -10, .32), (-.145, .10, .67, -3, .37), (.145, .10, .67, 3, .37), (.375, .05, .52, 10, .32)]); BALL, PRESS, HIND = .22, .05, .92; REACH = 1.0
OLD = [(-3.35, 12.55, 71, .97, .033, .16, .55), (-5.70, 14.05, 84, .92, .026, .13, .70), (-1.25, 21.10, 298, 1.0, .019, .11, .85), (-7.10, 11.40, 40, .95, .015, .10, 1.0)]          # from long ago: ball of the foot, heading, size, depth, how damp, how far gone (1: you guess it)
_s = {}
def steps():
    """The footprints, two tables with one row each: x, y of the ankle's middle, heading (radians), size, depth, damp (1 wet, 0 dry), how far gone, own time the foot lands, own time it leaves.
    First those that are there all the time, then those the second giant makes while we look, in the order of time. From designb/moves/prints.json."""
    if not _s:
        import json
        J = json.load(open(K.ROOT / "designb" / "moves" / "prints.json")); size = dict(hero=1.0, under=.97); row = lambda x, y, a, k, dep, wet, gone, t0, t1: (x - BALL * k * math.sin(a), y - BALL * k * math.cos(a), a, k, dep, wet, gone, t0, t1); near = lambda x, y, lim: abs(x - float(way(y))) < lim and Y0 + 1.2 < y < Y1 - 1.2; still = [row(x, y, math.radians(a), k, dep, wet, gone, -1e3, 1e3) for x, y, a, k, dep, wet, gone in OLD]; live = []
        for f, x, y, a, t0, t1 in J["hero"]:
            k = HIND if f[0] == "H" else 1.0
            if near(x, y, 9.4) and t0 < 10: still.append(row(x, y, math.radians(a), k, PRESS * k * (.75 if t1 < -100 else 1.05), .34 if t1 < -100 else .62, .40 if t1 < -100 else .12, t0, t1))
        for f, x, y, a, t0, t1 in J["under"]:
            k = size["under"] * (HIND if f[0] == "H" else 1.0)
            if near(x, y, 8.4) and 0 < t0 < 18: live.append(row(x, y, math.radians(a), k, PRESS * k + .006, 1.0, 0.0, t0, t1))
        _s["still"], _s["live"] = np.array(still), np.array(sorted(live, key=lambda q: q[7]))
    return _s["still"], _s["live"]
@njit(parallel=True, cache=True, fastmath=True)
def _foot(x, y, w1, w2, T, J, TO):
    """Later rows press over earlier ones. Height, darkness, distance from the outline (1 on it, .55 m to the unit), angle, dampness, number."""
    r = np.zeros((x.size, 6), np.float32)
    for q in prange(x.size):
        z = 0.0; dark = 0.0; be = 9.0; bg = 0.0; bd = 0.0; bk = 0.0
        for p in range(len(T)):
            X, Y, h, k, dep, wet, gone = T[p, 0], T[p, 1], T[p, 2], T[p, 3], T[p, 4], T[p, 5], T[p, 6]; dx, dy = x[q] - X, y[q] - Y
            if dx * dx + dy * dy > (1.30 * k) ** 2: continue
            sh, ch = math.sin(h), math.cos(h); wob = 1 + 1.6 * gone; f = (dx * sh + dy * ch) / k + wob * w2[q]; a = (dx * ch - dy * sh) / k + wob * w1[q]; d0 = (math.sqrt((a / .44) ** 2 + ((f + .05) / .43) ** 2) - 1) * .43; d1 = 9.0; d2 = 9.0; pe = 9.0; tp = 9.0
            for i in range(len(TO)):
                an = TO[i, 3] * .017453293; sx, cx = math.sin(an), math.cos(an); R = TO[i, 4] * .5; L = (TO[i, 2] - TO[i, 1]) / cx; px, pf = a - TO[i, 0], f - TO[i, 1]; al = px * sx + pf * cx; t = min(max(al, 0.0), L - R); dd = math.sqrt((px - t * sx) ** 2 + (pf - t * cx) ** 2) - R
                if dd < d1: d2 = d1; d1 = dd; pe = abs(px * cx - pf * sx) / R; tp = L - al
                elif dd < d2: d2 = dd
            d = min(d0, d1); t = min(max((.006 - d) / (.030 + .085 * gone), 0.0), 1.0); pit = t * t * (3 - 2 * t); t = min(max((f - .22) / .16, 0.0), 1.0); toe = t * t * (3 - 2 * t); g = math.atan2(a, f); sq = .5 + .5 * math.cos(g - 6.283 * J[p, 0] + .9 * math.sin(2 * g + 6.283 * J[p, 1])); t = min(max((f - .28) / .30, 0.0), 1.0); front = t * t * (3 - 2 * t)
            web = toe * math.exp(-((d2 - d1) / (.034 + .03 * gone)) ** 2) if d2 < .06 else 0.0; sole = 1 - .26 * toe * min(pe, 1.0) ** 2 - web * (.86 - .30 * gone) - .24 * math.exp(-((f - .325) / .030) ** 2) * (1 - .4 * gone); t = min(max((-f - .10) / .3, 0.0), 1.0); sole += .14 * t
            t = min(max((.085 - tp) / .030, 0.0), 1.0) * min(max((.88 - pe) / .16, 0.0), 1.0); deep = dep * sole + .024 * t * (1 - gone) * min(dep / .05, 1.0); rim = dep * (.14 + .36 * sq + .46 * front) * (1 - .45 * gone) * math.exp(-((d - .040 - .025 * gone) / (.030 + .045 * gone + .012 * sq)) ** 2)
            z = z * (1 - pit) - deep * pit + rim * (1 - pit); dark = max(dark * (1 - .6 * pit), wet * pit * (1 - .40 * web)); e = 1 + d / .55
            if wet > .05 and e < be: be = e; bg = g; bd = wet; bk = p
        r[q, 0] = z; r[q, 1] = dark; r[q, 2] = be; r[q, 3] = bg; r[q, 4] = bd; r[q, 5] = bk
    return r
def giants(x, y, T=None):
    T = steps()[0] if T is None else T; J = np.array([np.random.default_rng(int(abs(q[0]) * 1000) * 7919 + int(abs(q[1]) * 1000)).random(2) for q in T]); w = [(.036 * fbm(x + a, y, .46, 4, 961 + i) + .018 * fbm(x + a, y, .11, 4, 963 + i) + .007 * fbm(x + a, y, .032, 3, 965 + i)).ravel().astype(float) for i, a in enumerate((0, 31))]; return _foot(np.ravel(x).astype(float), np.ravel(y).astype(float), *w, T[:, :7].copy(), J, TOES).reshape(np.shape(x) + (6,))
_h = {}
def herd(x, y):
    """The footprints outside our strip, height and darkness: the land's own round hollows (src/cast.py tracks()), but where these stood for older giants the real way of the first giant from the left, and that of the second one past the pool."""
    if not _h:
        import json
        T = S.TRACKS; a, b = T[:, 0], T[:, 1]; gone = ((a > -30.5) & (a < -5) & (b > 13.5) & (b < 23.2)) | ((a > 8.5) & (a < 30.5) & (b > 11.5) & (b < 22)); J = json.load(open(K.ROOT / "designb" / "moves" / "prints.json")); rows = []
        for name, k0, wet, old in (("hero", 1.0, .34, .40), ("under", .97, .45, .05)):
            for f, x_, y_, h, t0, t1 in J[name]:
                k = k0 * (HIND if f[0] == "H" else 1.0); h = math.radians(h)
                if (name == "hero" and t0 < -100 and -30.5 < x_ < -5) or (name == "under" and t0 < 0 and y_ < 47 and math.hypot(x_ - 4, y_ - 35) > 8.9 and not 21.2 < y_ < 26.8): rows.append((x_ - BALL * k * math.sin(h), y_ - BALL * k * math.cos(h), h, k, PRESS * k * (1.05 if name == "under" else .80), wet, old, t0, t1))
        _h.update(T=T[~gone], gone=T[gone], far=np.array(rows), b=S._bins(T[~gone], -160.0, 0.0, 2.0, 160, 80))          # all at once: several threads ask at the same time
    x, y = np.asarray(x, float), np.asarray(y, float); r = S._prints(x.ravel(), y.ravel(), _h["T"], *_h["b"], -160.0, 0.0, 2.0, 160, 80).reshape(x.shape + (2,)).astype(float); q = giants(x, y, _h["far"]); return np.stack([r[..., 0] + q[..., 0], np.maximum(r[..., 1], q[..., 1])], -1)
AREAS = [(-32.0, -7.6, 12.4, 24.4), (8.6, 31.6, 10.4, 23.0), (10.4, 15.0, 26.0, 48.0)]          # where the land differs by that: left, right, beside the pool (the second giant's way between y 21.2 and 26.8 stays free: there the runner tears the clay open)
def land_fix(dx=.0125):
    """tex/walk_near.npz: what to add to the land's own mesh there so that it carries the right footprints: height, colour (a factor) and wetness on a grid."""
    o = {}; land = S.prints
    for n, (x0, x1, y0, y1) in enumerate(AREAS):
        got = []; X, Y = np.meshgrid(np.arange(x0, x1, dx), np.arange(y0, y1, dx))
        for f in (land, herd):
            S.prints = f
            try: h, d = S.height(X, Y, True, back=2.0); P = np.stack([X, Y, h], -1); c, _, w = M.dress(P, M.normals(P), d); got.append((h, c, w))
            finally: S.prints = land
        (h0, c0, w0), (h1, c1, w1) = got; e = np.minimum(np.minimum(np.arange(X.shape[1]), np.arange(X.shape[1])[::-1])[None], np.minimum(np.arange(X.shape[0]), np.arange(X.shape[0])[::-1])[:, None]) * dx; e = smooth(e / .3); dz, ratio, dw = (h1 - h0) * e, 1 + (c1 / np.maximum(c0, 1e-4) - 1) * e[..., None], (w1 - w0) * e
        o |= {f"{n}/at": np.array([x0, y0, dx]), f"{n}/dz": dz.astype("f2"), f"{n}/col": ratio.astype("f2"), f"{n}/wet": dw.astype("f2")}; print(f"  land {n}: {X.shape}, height {dz.min() * 100:.1f} to {dz.max() * 100:.1f} cm, changed on {100 * (np.abs(dz) > .002).mean():.1f} %", flush=True)
    f = K.ROOT / "tex" / "walk_near.npz"; K.keep.savez(f, **o); print(f"  {f.name} {f.stat().st_size / 2 ** 20:.1f} MB, {len(_h['gone'])} old hollows gone, {len(_h['far'])} real prints instead")
def binned(f, x, y, T, cell): T = T.astype(float); W, H = int(40 / cell), int(40 / cell); T = T[(T[:, 0] > -20 + cell) & (T[:, 0] < 20 - cell) & (T[:, 1] > cell) & (T[:, 1] < 40 - cell)]; n, o = S._bins(T[:, :7] if T.shape[1] >= 7 else np.c_[T, np.zeros((len(T), 7 - T.shape[1]))], -20.0, 0.0, cell, W, H); return f(np.ravel(x).astype(float), np.ravel(y).astype(float), T, n, o, -20.0, 0.0, cell, W, H).reshape(np.shape(x) + (-1,))
# ---------------------------------------------------------------- the ground
def broad(dx=.04):
    """What changes slowly: worked out on a coarse grid, without the footprints."""
    x, y = np.meshgrid(np.arange(-13, 16.5, dx), np.arange(Y0 - 1, Y1 + 1.5, dx)); keep_, lead, flags = S.prints, S.trail, (R.GAP, R.TRAIL); S.prints = lambda a, b: np.zeros(np.shape(a) + (2,), "f4"); R.GAP, R.TRAIL = False, True
    try: h, d = S.height(x, y, True, loose=False); S.trail = lambda a, b: R.worn(a, b, lead(a, b)); P = np.stack([x, y, h], -1); up = np.zeros_like(P); up[..., 2] = 1; c, fr, wet = M.dress(P, up, d); rb, _ = M.rubble(x, y, d); tr = S.trail(x, y)
    finally: S.prints, S.trail, (R.GAP, R.TRAIL) = keep_, lead, flags
    r = np.hypot(x - 4, y - 35) - S.pool_r(x, y); c = mix(c, BONE * .92, smooth((3.6 - np.abs(r)) / .6)); return dict(x0=x[0, 0], y0=y[0, 0], dx=dx, h=h, col=c, frost=fr, wet=wet, rubble=rb, trail=tr, ledge=d["ledge"])
def pick(G, k, x, y, mode=cv2.INTER_CUBIC): return S._pick(G[k], x, y, G["x0"], G["y0"], G["dx"], mode).astype(float)
def surface(x, y, G, F, T=None):
    """Height and looks of the floor at any points. T: which footprints of the giants (steps()); without it those that are always there."""
    L = np.abs(x - way(y)); s = pick(G, "ledge", x, y); r = np.hypot(x - 4, y - 35); own = smooth((SIDE - 1.2 - L) / 3.6) * smooth((-s - 1.5) / 1.2) * smooth((r - 7.9) / 1.3); ownp = smooth((SIDE - .3 - L) / 1.8) * smooth((-s - 1.5) / 1.2) * smooth((r - 7.9) / 1.3); tr, rb = pick(G, "trail", x, y).clip(0, 1), pick(G, "rubble", x, y).clip(0, 1); base = pick(G, "h", x, y)
    f1, f2, f3, f4 = fbm(x, y, 1.7, 4, 901), fbm(x, y, .32, 5, 902), fbm(x, y, .07, 4, 903, .6), fbm(x, y, 3.6, 4, 904); z, deep, tone, silt, rim = S.clay(x + 37.3, y - 11.9); A = giants(x, y, T).astype(float); P = A[..., :2] * ownp[..., None] + herd(x, y) * (1 - ownp[..., None]); f = binned(_feet, x, y, F, .5); e, g, dk = A[..., 2], A[..., 3], A[..., 4]
    # trodden: plates crushed small and pressed flat, cracks full of dust
    worn = tr * (.80 + .5 * f1).clip(0, 1); verge = np.exp(-((tr - .30) / .20) ** 2) * smooth((L - .3) / .5) * smooth((3.0 - L) / 1.0); drift = smooth((f4 - .10) / .28) * (1 - worn * .6); b = N.blocks2(x + .02 * f2, y + .02 * f3, .085, 905, .95, .7); crumb = worn * smooth((f1 + .25) / .4) * ((b[..., 2] - .5) * .009 - .006 * np.exp(-(b[..., 3] / .004) ** 2)); inside = smooth((1.02 - e) / .10) * smooth((dk - .10) / .15); ring = smooth((e - .99) / .07) * smooth((1.44 + .9 * f2 - e) / .26) * smooth((dk - .15) / .3)
    plate = z * (1 - .70 * worn) * (1 - .82 * drift) * (1 - inside); h = plate + crumb + .010 * drift * f1 + .0016 * f3
    # giant feet: the clay around breaks into tipped slabs, the floor of the print is squeezed smooth mud with folds
    q = N.blocks2(x + .05 * f2, y + .05 * f3, .20, 906, .95, .4, .82); lean = ((q[..., 2] * 7.13) % 1 - .5) * (x - q[..., 0]) + ((q[..., 2] * 13.7) % 1 - .5) * (y - q[..., 1]); slab = ring * (.016 * (1.5 - e).clip(0, 1) + .034 * (q[..., 2] - .40) + .26 * lean - .028 * np.exp(-(q[..., 3] / .007) ** 2)); old = smooth((.66 - dk) / .25); q = N.blocks2(x + .03 * f2, y + .03 * f3, .115, 908, .95, .3, .9); mudcrack = np.exp(-(q[..., 3] / .0035) ** 2) * inside * old
    fold = inside * (dk * (.007 * f2 + .0055 * f3) + old * (.004 * (q[..., 2] - .5) - .010 * mudcrack))
    h = own * (h + f[..., 0] * (1 - inside) * (1 - .6 * drift)) + ownp * (slab + fold)
    zz = base + P[..., 0] * smooth((r - S.pool_r(x, y) - .6) / .8) + h
    c = np.stack([pick(G | {"q": G["col"][..., i]}, "q", x, y, cv2.INTER_LINEAR) for i in range(3)], -1); t = (1 + own * (.13 * tone + .10 * rim * (1 - worn) + .09 * f2 + .05 * f3))[..., None]; k = c * t; k = mix(k, M.PALE * 1.0, own * np.clip(drift * .42 + silt * .20 * (1 - worn), 0, .6)); k = mix(k, k * np.array([.66, .62, .60]), own * smooth((fbm(x, y, 7.5, 5, 907) - .12) / .14) * .5); k = mix(k, k * np.array([.24, .205, .18]), own * deep * (1 - .75 * worn) * (1 - .8 * drift) * (1 - inside) * .9)
    broken = np.clip(np.maximum(P[..., 1], .62 * ownp * ring * smooth((f2 + 2 * lean + .10) / .16)), 0, 1); k = mix(k, k * WET * .88, broken); k = mix(k, k * .42, ownp * mudcrack * .8); k = mix(k, M.PALE * .95, ownp * inside * old * smooth((f2 + .05) / .25) * .45); k = mix(k, k * np.array([.70, .665, .64]), own * worn * (.62 + .5 * f2) * (1 - inside)); k = mix(k, M.PALE * 1.04, own * verge * smooth(.35 + 1.5 * f2) * .42); k = mix(k, k * np.array([.66, .62, .60]), own * f[..., 1] * .70 * (1 - inside)); wet = np.maximum(pick(G, "wet", x, y).clip(0, 1), broken * np.where(dk > .45, .95, .55) * smooth((.98 - e) / .10 + .35))
    return zz, dict(col=np.clip(k, .01, .85), frost=pick(G, "frost", x, y).clip(0, 1), wet=wet, rubble=rb * (1 - .35 * own), own=own, bare=0 * own, chip=0 * own)
def grid(px):
    lat = lambda L: np.sqrt(L * L + 3.2 ** 2) / 960 * 1.9 * px; u = K.spread(-SIDE, SIDE, lat); y = np.arange(Y0, Y1, .0064 * px); X, Y = np.meshgrid(u, y); return X + way(y)[:, None], Y
def live(X, Y, Z, d, q, U, Lv, St, G, F, R_, file):
    """tex/walk_prints.npz: the floor where the second giant will step, as it lies before, and what every step changes in it. The outermost two rows of squares lie a little lower, under the still floor, so no crack can open. And the outlines in which water rises after the foot has gone."""
    P, f, u = C.only(np.stack([X, Y, Z - .0025 * ~U], -1).reshape(-1, 3), q, np.ones(len(q), bool)); x, y = P[:, 0].astype(float), P[:, 1].astype(float); at = lambda A: A.reshape(Z.size, *A.shape[2:])[u].astype("f4"); keep = ("col", "frost", "wet", "rubble", "own"); o = {"p/co": P.astype("f4"), "p/face": f.astype("i4"), **{f"p/{k}": at(d[k]) for k in keep}}; z, c, w = at(Z).astype(float), at(d["col"]).astype(float), at(d["wet"]).astype(float); rows = []
    for n, p in enumerate(Lv):
        r = at(R_(p)); i = np.flatnonzero(r < REACH); zz, k = surface(x[i][None], y[i][None], G, F, np.concatenate([St, Lv[:n + 1]])); m = smooth((REACH - r[i]) / .12); dz, dc, dw = (zz[0] - z[i]) * m, (k["col"][0] - c[i]) * m[:, None], (k["wet"][0] - w[i]) * m; e = giants(x[i][None], y[i][None], p[None])[0]
        rim, pit = (e[:, 2] > 1.10) & (e[:, 2] < 1.35), e[:, 2] < .93; z[i] += dz; c[i] += dc; w[i] += dw; lo = float(np.percentile(z[i][pit], 4)); hi = min(lo + .034, float(np.percentile(z[i][rim], 8)) - .012, float(np.percentile(z[i][pit], 62))); a = np.linspace(0, 2 * math.pi, 73)[:-1]; t = np.linspace(.2, .9, 200); u_, v_ = np.sin(a)[:, None] * t, np.cos(a)[:, None] * t; s, co = math.sin(p[2]), math.cos(p[2]); wx, wy = p[0] + p[3] * (u_ * co + v_ * s), p[1] + p[3] * (v_ * co - u_ * s); en = giants(wx, wy, p[None])[..., 2]; k_ = np.minimum((en < 1.02).cumprod(1).sum(1), 199); ring = np.stack([wx[np.arange(72), k_], wy[np.arange(72), k_], 0 * a], -1)
        o |= {f"s{n}/i": i.astype("i4"), f"s{n}/z": dz.astype("f4"), f"s{n}/c": dc.astype("f2"), f"s{n}/w": dw.astype("f2"), f"s{n}/ring": ring.astype("f4")}; rows.append((p[0] + .1 * p[3] * s, p[1] + .1 * p[3] * co, p[7], p[8], lo, hi)); print(f"    step {n}: ball ({p[0] + BALL * p[3] * s:.2f}, {p[1] + BALL * p[3] * co:.2f}), {len(i)} points, {dz.min() * 100:.1f} to {dz.max() * 100:.1f} cm, water from {lo:.3f} to {hi:.3f}", flush=True)
    o["steps"] = np.array(rows, "f4"); K.keep.savez(file, **o); print(f"    walk_prints: {len(P)} points in {len(Lv)} steps")
def grit(G, F, seed=33):
    """Small stones: sorted into the ring borders, kicked to the sides of the trail, a few everywhere."""
    r = np.random.default_rng(seed); o = []
    for lo, hi, n, side in ((.005, .013, 60000, 3.6), (.011, .034, 24000, 5.5), (.03, .085, 5000, 8.5)):
        y = r.uniform(Y0 + .5, Y1, n); L = side * np.sign(r.uniform(-1, 1, n)) * r.random(n) ** .8; x = way(y) + L; tr, rb, s = pick(G, "trail", x, y), pick(G, "rubble", x, y), pick(G, "ledge", x, y); g1 = fbm(x, y, 1.1, 4, 911); edge = np.exp(-((tr - .35) / .22) ** 2); w = .06 + .75 * rb.clip(0, 1) + .35 * edge * smooth((g1 + .1) / .3) + .8 * smooth((g1 - .16) / .12); w *= (1 - .85 * tr.clip(0, 1)) * (s < -.7) * (np.hypot(x - 4, y - 35) > 7.8); k = r.random(n) < w.clip(0, 1) * .55; x, y = x[k], y[k]; o.append(np.stack([x, y, (lo ** -1.5 + r.random(len(x)) * (hi ** -1.5 - lo ** -1.5)) ** (-1 / 1.5)], -1))
    o = np.concatenate(o); St, Lv = steps(); e = giants(o[:, 0][None], o[:, 1][None], np.concatenate([St, Lv]))[0, :, 2]; o = o[e > 1.12]; x, y, s = o.T; n = len(x); z = surface(x[None], y[None], G, F)[0][0]; dist = np.hypot(x - way(y), 3.0); pxl = s / dist * 960; lod = np.where(pxl > 26, 0, np.where(pxl > 8, 1, 2)); rot = np.stack([np.where(r.random(n) < .18, r.uniform(.5, 1.5, n), r.normal(0, .2, n)), r.normal(0, .2, n), r.uniform(0, 6.283, n)], -1); sc = s[:, None] * .5 * np.stack([np.ones(n), r.uniform(.72, 1.1, n), r.uniform(.6, 1.05, n)], -1)
    return {"grit/co": np.stack([x, y, z + s * r.uniform(-.08, .12, n)], -1).astype("f4"), "grit/rot": rot.astype("f4"), "grit/scale": sc.astype("f4"), "grit/kind": r.integers(0, 12, n).astype("i4"), "grit/lod": lod.astype("i4"), "grit/pale": (r.random(n) < np.where(s < .015, .5, .24)).astype("i4")}
def build(px=1.0, draft=False):
    t = time.time(); say = lambda s: print(f"  {s}, {time.time() - t:.0f} s", flush=True); import gap as GA; x0, x1 = GA.XBAND; R.GAP = R.TRAIL = False; G = broad(); say(f"broad shapes {G['h'].shape}"); F = small_feet(); X, Y = grid(px); St, Lv = steps(); say(f"{X.shape[0]} x {X.shape[1]} points, {len(F)} small prints, {len(St)} of giants that stay and {len(Lv)} that come"); R_ = lambda p: np.hypot(X - p[0] - .10 * p[3] * math.sin(p[2]), Y - p[1] - .10 * p[3] * math.cos(p[2])) / p[3]; grow = lambda m, n: cv2.dilate(m.astype("u1"), np.ones((2 * n + 1,) * 2, "u1")) > 0; U = np.zeros(X.shape, bool)
    for p in Lv: U |= R_(p) < REACH
    cuts = np.array_split(np.arange(X.shape[0]), 24)
    with ThreadPoolExecutor(3) as T: got = list(T.map(lambda i: surface(X[i], Y[i], G, F), cuts))
    Z = np.concatenate([g[0] for g in got]); d = {k: np.concatenate([g[1][k] for g in got]) for k in got[0][1]}; say("surface"); ok = (pick(G, "ledge", X, Y) < -1.25) & (np.hypot(X - 4, Y - 35) > 7.68) & ~((X > x0 + .03) & (X < x1 - .03) & (Y < GA.YEND - .03)); cx, cy = np.meshgrid(np.arange(-13, 16.5, .05), np.arange(Y0 - 1, Y1 + 1.5, .05)); L = np.abs(cx - way(cy)); cover = (L < SIDE - .10) & (cy > Y0 + .10) & (cy < Y1 - .1) & (pick(G, "ledge", cx, cy) < -1.35) & (np.hypot(cx - 4, cy - 35) > 7.75)
    all4 = lambda m: m[:-1, :-1] & m[:-1, 1:] & m[1:, 1:] & m[1:, :-1]; i = np.arange(Z.size, dtype="i4").reshape(Z.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1); full = all4(ok); U &= ok; live(X, Y, Z, d, q[full & all4(grow(U, 2) & ok)], U, Lv, St, G, F, R_, K.ROOT / ("out/walk/walk_printsn.npz" if draft or px > 1.5 else "tex/walk_prints.npz")); say("prints that come"); d["hold"] = (grow(U, 1) & ~(cv2.erode(U.astype("u1"), np.ones((3, 3), "u1")) > 0)).astype("f4"); q = q[full & ~all4(U)]; P, q, u = C.only(np.stack([X, Y, Z], -1).reshape(-1, 3), q, np.ones(len(q), bool)); g = grit(G, F); say(f"{len(g['grit/co'])} grains"); K.pack("floorn" if draft or px > 1.5 else "floor", {"floor": dict(co=P, face=q, **{k: v.reshape(Z.size, *v.shape[2:])[u] for k, v in d.items()})}, {"cover": cover, "cover_at": np.array([-13, Y0 - 1, .05]), **g}); say("floor done")
if __name__ == "__main__":                                            # python walk/floor.py          a draft in out/walk/ (view.py --draft floor prints);  --keep puts that draft into tex/
    import shutil, sys
    if "--keep" in sys.argv: [shutil.copy(K.ROOT / "out" / "walk" / f"walk_{n}n.npz", K.ROOT / "tex" / f"new_{n}.npz").replace(K.ROOT / "tex" / f"walk_{n}.npz") for n in ("floor", "prints")]; shutil.copy(K.ROOT / "out" / "walk" / "full_floorn.npz", K.ROOT / "out" / "walk" / "full_floor.npz"); print("kept")
    elif "--land" in sys.argv: R.GAP = R.TRAIL = False; land_fix()          # the footprints outside our strip: tex/walk_near.npz
    else: build(1.0, True)
