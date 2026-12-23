"""The beards in the gap we climb down through (8.6 to 9.9 s). They hang from the black slab on our right; our face pushes the threads aside, they slip past and swing back.
    python plants/veil.py            works out how every thread gives way, once, and writes tex/plants_veil.npz (system Python, on the farm; again whenever walk_gap.npz or take/path.py change)
    python plants/veil.py thin       only chooses again which strands are left out so that the giants' heads can be seen (again when hero or under move)
In Blender plants.api does the rest: scatter() hangs them up, time(t, eye) moves them. A pure function of film time and eye: every point is shown as it was when its light left it."""
import math, os, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT / "src"), str(ROOT)):
    if q not in sys.path: sys.path.append(q)
from plants import beard
FILE, GAP = ROOT / "tex" / "plants_veil.npz", ROOT / "tex" / "walk_gap.npz"; C = 4.0; K = 9          # K: joints per thread
T0, T1, HZ = 8.0, 14.0, 60; STEP = 4          # the time that is worked out, pictures kept per second, steps in between
LEAST = 1.2                                    # picture points (1920 wide, 90 degrees)
AREA = (-1.75, 3.57, 5.7, 11.2)               # here the walk builder's rock stands instead of the lead's
def inside(x, y): return (x > AREA[0]) & (x < AREA[1]) & (y > AREA[2]) & (y < AREA[3])

def hang():
    """All threads of the gap in the world: points, points per thread, radius, depth of each point, thread of each point; beads and drops with thread and depth; the wood of every knot."""
    at = np.load(GAP)["beard/at"].astype(float); P, N, R, S, W, BE, DR, wood, lock, tuft = [], [], [], [], [], [], [], [], [], []; n0 = l0 = 0; made = {}
    for j, (x, y, z, turn, size, kind) in enumerate(at):
        kind = int(kind) % len(beard.TUFTS); b = made.setdefault(kind, beard.tuft(kind, beard.NEAR)); c, s = math.cos(turn), math.sin(turn); put = lambda p: np.stack([x + size * (c * p[:, 0] - s * p[:, 1]), y + size * (s * p[:, 0] + c * p[:, 1]), z + size * p[:, 2]], 1); p, cnt, rad = b["strands"]; n = len(cnt); thin = .75 + .25 * size
        P.append(put(p)); N.append(cnt); R.append(rad * thin); S.append(b["depth"] * size); W.append(n0 + np.repeat(np.arange(n), cnt)); lock.append(l0 + b["lock"]); tuft.append(np.full(n, j))
        for out, k in ((BE, "beads"), (DR, "drops")): q, r = b[k]; i, d = b["on"][k]; out.append((put(q), r * thin, n0 + i, d * size))
        M = b["wood"]; wood.append((put(np.asarray(M.v, float)), M, j)); n0 += n; l0 += int(b["lock"].max()) + 1
    cat = lambda q: [np.concatenate(v) for v in zip(*q)]; h = dict(p=np.concatenate(P), n=np.concatenate(N), r=np.concatenate(R), s=np.concatenate(S), w=np.concatenate(W), beads=cat(BE), drops=cat(DR), wood=wood, lock=np.concatenate(lock), tuft=np.concatenate(tuft), at=at)
    strands(h)
    # real hair is uneven: a few cords among fine threads, some thicker on one stretch; and what the wind brought stays caught in it: seeds, and lint of broken hairs
    q, sz, w, d = h["drops"]; r = np.random.default_rng(42); wet = .5 + .5 * np.sin(d * 5.3 + 2.1 * np.sin(h["lock"][w] * 1.7) + h["lock"][w] * 2.9); ok = r.random(len(sz)) < .10 + .62 * wet ** 2; h["drops"] = [q[ok], np.exp(r.normal(math.log(.00046), .42, ok.sum())).clip(.0002, .0014), w[ok], d[ok]]          # few and small: they must not read as beads or snow (the lead, 16:18)
    r = np.random.default_rng(41); n = len(h["n"]); one = np.exp(r.normal(0, .28, n)) * np.where(r.random(n) < .07, r.uniform(1.7, 2.6, n), 1); h["r"] *= one[h["w"]] * (1 + .22 * np.sin(h["s"] * 9 + h["w"] * 2.4)); e = np.cumsum(h["n"]); L = h["s"][e - 1]
    def spot(w, d): q = d + 1e4 * w; s = h["s"] + 1e4 * h["w"]; return np.stack([np.interp(q, s, h["p"][:, a]) for a in range(3)], 1)
    m = 2600; w = r.integers(0, n, m); d = L[w] * r.uniform(.08, .97, m) ** .8; sz = np.exp(r.normal(math.log(.00115), .34, m)).clip(.0006, .0026); h["seeds"] = [spot(w, d) + r.normal(0, .0006, (m, 3)), sz, w, d]
    m = 1500; w = r.integers(0, n, m); a = L[w] * r.uniform(.05, .92, m); ln = r.uniform(.02, .085, m); c = 7; u = np.linspace(0, 1, c)[None]; way_ = r.normal(0, 1, (m, 3)) * [1, 1, .9]; way_ /= np.linalg.norm(way_, axis=1, keepdims=True); bend = np.cross(way_, r.normal(0, 1, (m, 3))); q = spot(w, a)[:, None] + (way_[:, None] * (u[..., None] - .4) + bend[:, None] * (.45 * np.sin(u * 2.6 + .3)[..., None] - .2) + np.array([0, 0, -.30]) * (u[..., None] ** 2)) * ln[:, None, None]
    h["lint"] = [q.reshape(-1, 3), np.full(m, c), (r.uniform(.00013, .00026, m)[:, None] * np.interp(u, [0, .2, .8, 1], [.5, 1, 1, .4])).ravel(), np.repeat(w, c), np.repeat(a, c)]; return h
def strands(h):
    """Wet threads draw together: every lock leaves its knot loose, closes to a cord within a hand's breadth and runs out in a point, with air between it and the next. A few threads go their own way."""
    Q, L = joints(h); lock = h["lock"]; many = np.bincount(lock).astype(float); mid = np.stack([np.stack([np.bincount(lock, Q[:, k, a]) / many for a in (0, 1)], 1) for k in range(K)], 1); r = np.random.default_rng(43); own = np.where(r.random(len(L)) < .07, r.uniform(.6, 1.0, len(L)), r.uniform(.8, 1.2, len(L)) * r.uniform(.24, .46, len(many))[lock])
    w = h["w"]; f = np.clip(h["s"] / L[w], 0, 1); x = f * (K - 1); i = np.minimum(x.astype(int), K - 2); g = (x - i)[:, None]; c = mid[lock[w], i] * (1 - g) + mid[lock[w], i + 1] * g; u = np.clip(h["s"] / .13, 0, 1); u = u * u * (3 - 2 * u); tight = own[w] * (1 - .55 * f ** 2); v = lock[w]
    turn = (r.uniform(.25, .95, len(many)) * r.choice([-1, 1], len(many)))[v] * 6.283 * np.maximum(h["s"] - .10, 0) + r.normal(0, .5, len(L))[w] * h["s"]; o = (h["p"][:, :2] - c) * ((1 - u) + u * tight)[:, None]; cs, sn = np.cos(turn), np.sin(turn); n1 = beard.n1          # they wind round each other, and the strand itself is never quite straight
    bend = np.stack([n1(h["s"] * 5.2 + v * 7.31, 811, 3), n1(h["s"] * 4.6 + v * 3.77, 812, 3)], 1) * (.011 * np.clip(h["s"] / .5, 0, 1))[:, None]; h["p"][:, :2] = c + bend + np.stack([cs * o[:, 0] - sn * o[:, 1], sn * o[:, 0] + cs * o[:, 1]], 1)
    h["tone"] = np.clip(r.beta(1.1, 2.0, len(many))[lock] * .85 + r.normal(0, .13, len(L)), 0, 1)          # 0 silver .. 1 old and brown
def joints(h):
    """K places along every thread at rest, and its length."""
    n = h["n"]; e = np.cumsum(n); L = h["s"][e - 1]; Q = np.empty((len(n), K, 3)); f = np.linspace(0, 1, K)[None] * L[:, None]; s = h["s"] + 1e4 * h["w"]; q = f + 1e4 * np.arange(len(n))[:, None]
    for a in range(3): Q[..., a] = np.interp(q.ravel(), s, h["p"][:, a]).reshape(q.shape)
    return Q, L

# ---------------------------------------------------------------- giving way
def way():
    """Eyes, and the direction we look and lean, on the fine time grid."""
    sys.path.append(str(ROOT / "take")); import path
    t = np.arange(T0 - .5, T1 + 1e-9, 1 / (HZ * STEP)); E = np.array([path.eye(x)[0] for x in t]); y = np.array([[path.eye(x)[1], path.eye(x)[2]] for x in t[::STEP]]); yaw, tilt = (np.radians(np.interp(t, t[::STEP], y[:, k])) for k in (0, 1)); return t, E, yaw, tilt
def bake():
    import time as clock
    t0 = clock.time(); h = hang(); Q, L = joints(h); n = len(L); t, E, yaw, tilt = way(); dt = t[1] - t[0]; print(f"{len(h['at'])} knots, {n} threads, {len(h['p'])} points, {len(h['beads'][0])} beads, {len(h['drops'][0])} drops", flush=True)
    d = np.min([np.hypot(Q[:, 0, 0] - e[0], Q[:, 0, 1] - e[1]) for e in E[::24]], 0); live = np.flatnonzero(d < 1.15); q, l = Q[live], L[live]; m = len(live); lock = np.unique(h["lock"][live], return_inverse=True)[1]; nl = np.bincount(lock).astype(float); print(f"{m} of them within reach, {len(nl)} locks", flush=True)
    top = q[:, :1]; seg = l / (K - 1); hangs = top - np.array([0, 0, 1.0]) * (np.arange(K)[None, :, None] * seg[:, None, None]); off = q - hangs          # a thread hangs straight in the sum, its own curl is added to what comes out
    X = hangs.copy(); V = np.zeros_like(X); keep = []; g = np.array([0, 0, -9.8]); tail = np.linspace(0, 1, K)[None, :, None]
    for i, ti in enumerate(t):
        V += dt * g; V *= math.exp(-2.2 * dt) / (1 + .35 * dt * np.linalg.norm(V, axis=-1, keepdims=True)); X0 = X.copy(); X = X + V * dt; X[:, 0] = top[:, 0]
        fw = np.array([math.sin(yaw[i]) * math.cos(tilt[i]), math.cos(yaw[i]) * math.cos(tilt[i]), -math.sin(tilt[i])]); up = np.array([math.sin(yaw[i]) * math.sin(tilt[i]), math.cos(yaw[i]) * math.sin(tilt[i]), math.cos(tilt[i])]); e = E[i]; flat = np.array([math.sin(yaw[i]), math.cos(yaw[i]), 0]); side = np.array([flat[1], -flat[0], 0])
        # our head: round the eyes, tapering to the muzzle ahead and below; neck and trunk behind
        for a, b, ra, rb in ((e - .16 * fw + .02 * up, e + .04 * fw - .02 * up, .27, .235), (e + .04 * fw - .06 * up, e + .34 * fw - .20 * up, .20, .10), (e - .30 * flat + [0, 0, -.35], e - .42 * flat + [0, 0, -1.75], .24, .40)):
            Y = X + off; ab = b - a; u = np.clip(((Y - a) @ ab) / (ab @ ab), 0, 1); c = a + u[..., None] * ab; r = ra + (rb - ra) * u; w = Y - c; dist = np.linalg.norm(w, axis=-1); hit = dist < r
            if hit.any():
                s = w[hit] @ side; s = np.sign(s) * np.maximum(np.abs(s), .02); way_ = .45 * w[hit] / np.maximum(dist[hit], 1e-4)[:, None] + side * (s / .10).clip(-1, 1)[:, None]; way_ /= np.linalg.norm(way_, axis=1, keepdims=True); X[hit] += way_ * (r[hit] - dist[hit])[:, None] * .5          # it slides off to the nearer side, half of the way in every step
        for _ in range(7):                                              # threads do not stretch
            for k in range(1, K): v = X[:, k] - X[:, k - 1]; r = np.linalg.norm(v, axis=1); v *= ((r - seg) / np.maximum(r, 1e-6) * (1 if k == 1 else .5))[:, None]; X[:, k] -= v; X[:, k - 1] += v * (k > 1)
        U = X - hangs; mean = np.stack([np.stack([np.bincount(lock, U[:, k, a]) for a in range(3)], -1) for k in range(K)], 1) / nl[:, None, None]; U = U + (mean[lock] - U) * (.012 * tail)         # wet threads cling to their lock
        X = hangs + U; V = (X - X0) / dt; V[:, 0] = 0; V *= np.minimum(1, 5.0 / np.maximum(np.linalg.norm(V, axis=-1, keepdims=True), 1e-6))
        if ti >= T0 - 1e-9 and i % STEP == 0: keep.append((X - hangs).astype("f2"))
        if i % 480 == 0: print(f"  {ti:5.2f} s  most {np.abs(U).max():.2f} m, moving {int((np.abs(U).max((1, 2)) > .01).sum())}   {clock.time() - t0:.0f} s", flush=True)
    U = np.array(keep); k = np.abs(U).max((0, 2, 3)) > .004; U = U[:, k]; np.savez_compressed(FILE.with_suffix(".part.npz"), who=live[k].astype("i4"), u=U, eye=E[::STEP].astype("f4"), t=np.array([T0, HZ]), threads=n, length=L.astype("f4")); os.replace(FILE.with_suffix(".part.npz"), FILE); print(f"{FILE.name}: {k.sum()} threads move, {len(U)} pictures, {FILE.stat().st_size / 2**20:.0f} MB, {clock.time() - t0:.0f} s")

# ---------------------------------------------------------------- in Blender
ROOMY = (8.9, 9.8); HIDE = .30; LOOSE = .10          # in every picture between these times the strands cover at most this much of the heads of the two giants (the lead, 16:32: two thirds of each must be seen)
def thin_out():
    """After bake(): takes strands out, about half of them in patches, then the ones that hide the giants' faces most, until both heads can be seen through the rest. Adds "on" to tex/plants_veil.npz."""
    import cv2, time as clock
    from plants import outline as O
    t0 = clock.time(); V = Threads(); V.on[:] = 1; lock = V.h["lock"]; m = int(lock.max()) + 1; many = np.bincount(lock); top = np.stack([np.bincount(lock, V.Q[:, 0, a]) / many for a in range(3)], 1); r = np.random.default_rng(44)
    a = np.arctan2(top[:, 1] - 8.6, top[:, 0] - 1.6); run = np.hypot(top[:, 0] - 1.6, top[:, 1] - 8.6) + 1.3 * a; patch = np.sin(run * 21 + 1.3) + .7 * np.sin(run * 47 + 4.0) + r.normal(0, .55, m); keep = patch > np.quantile(patch, .46)          # half of them, in patches a few hands wide
    single = r.random(len(lock)) < LOOSE; who = np.where(single, m + np.arange(len(lock)), lock); keep = np.concatenate([keep, np.ones(len(lock), bool)])          # one thread in ten hangs by itself and stays: a loose veil where a strand is gone
    T = np.arange(ROOMY[0], ROOMY[1] + 1e-6, 1 / 30); n = np.array(V.count); end = np.cumsum(n); last = np.zeros(end[-1], bool); last[end - 1] = True; own = np.concatenate([who[V.h["w"]], who[V.h["lint"][3]]]); S = []          # S: per picture and head, one small mask for every strand
    heads = {k: O.heads(T, k) for k in ("hero", "under")}
    for j, t in enumerate(T):
        cam = O.camera(t); q, rad = next(V.place(t, cam[0])); c = O.onto(q, cam); k = 2 * 960 * rad / np.maximum(c[:, 2], .02); ok = (c[:, 2] > .03) & (k > 0); i = np.arange(len(q) - 1); seg = i[~last[:-1] & ok[:-1] & ok[1:]]
        for name, H in heads.items():
            y, x = np.nonzero(H[j])
            if len(x) < 50: continue
            x0, x1, y0, y1 = x.min() * O.K, (x.max() + 1) * O.K, y.min() * O.K, (y.max() + 1) * O.K; g = seg[(np.minimum(c[seg, 0], c[seg + 1, 0]) < x1) & (np.maximum(c[seg, 0], c[seg + 1, 0]) > x0) & (np.minimum(c[seg, 1], c[seg + 1, 1]) < y1) & (np.maximum(c[seg, 1], c[seg + 1, 1]) > y0)]
            if not len(g): continue
            face = cv2.resize(H[j][y0 // O.K:y1 // O.K, x0 // O.K:x1 // O.K], (x1 - x0, y1 - y0)) > 99; M = {}
            for b in g: im = M.setdefault(int(own[b]), np.zeros(face.shape, np.uint8)); cv2.line(im, (int((c[b, 0] - x0) * 16), int((c[b, 1] - y0) * 16)), (int((c[b + 1, 0] - x0) * 16), int((c[b + 1, 1] - y0) * 16)), 255, max(1, int(round((k[b] + k[b + 1]) / 2))), cv2.LINE_AA, 4)
            ids = np.array(sorted(M)); S.append((name, float(t), ids, np.stack([(M[b][face] > 100) for b in ids])))
    cover = lambda s: float(s[3][keep[s[2]]].any(0).mean()) if keep[s[2]].any() else 0.0; before = {k: max((float(s[3].any(0).mean()) for s in S if s[0] == k), default=0) for k in heads}; half = int(keep[:m].sum()); gone = 0
    while True:
        bad = [(cover(s), s) for s in S]; bad = [(v, s) for v, s in bad if v > HIDE]
        if not bad: break
        cost = np.zeros(len(keep))
        for v, s in bad: q = keep[s[2]]; A = s[3][q]; alone = A & (A.sum(0) == 1); np.add.at(cost, s[2][q], (v - HIDE) * (alone.mean(1) * 3 + A.mean(1)))
        keep[int(np.argmax(cost))] = False; gone += 1
    z = {k: v for k, v in np.load(FILE).items()}; z["on"] = keep[who]; np.savez_compressed(FILE.with_suffix(".part.npz"), **z); os.replace(FILE.with_suffix(".part.npz"), FILE)
    print(f"{m} strands, {half} left after thinning in patches, {gone} strands and single threads more taken out for the faces: {int(keep[:m].sum())} strands, {int((keep[who] & single & ~keep[lock]).sum())} single threads between them, {int(keep[who].sum())} of {len(lock)} threads. Most of a head that is hidden in any picture from {ROOMY[0]} to {ROOMY[1]} s:", {k: f"{before[k]:.2f} -> {max((cover(s) for s in S if s[0] == k), default=0):.2f}" for k in heads}, f"{clock.time() - t0:.0f} s")
def curve(U, w, i, g):
    """Between the joints a thread bends smoothly (Catmull-Rom), it has no corners."""
    a, b, c, d = U[w, np.maximum(i - 1, 0)], U[w, i], U[w, i + 1], U[w, np.minimum(i + 2, K - 1)]; return b + .5 * g * ((c - a) + g * ((2 * a - 5 * b + 4 * c - d) + g * (3 * (b - c) + d - a)))
class Threads:
    """Where every thread, bead, drop and seed of the gap is at a moment, without Blender."""
    def __init__(s):
        s.h = h = hang(); s.Q, s.L = joints(h); n = len(s.L); s.has = FILE.exists(); s.on = np.ones(n)
        if s.has:
            z = np.load(FILE)
            if int(z["threads"]) != n: print("beards: tex/plants_veil.npz belongs to another gap, they only sway. Run: python plants/veil.py"); s.has = False
            else: s.row = np.full(n, -1); s.row[z["who"]] = np.arange(len(z["who"])); s.u = z["u"]; s.t0, s.hz = z["t"]; s.on = z["on"].astype(float) if "on" in z.files else s.on          # on: strands that were taken out so that the giants' heads can be seen (thin_out)
        l = h["lint"]; r = np.random.default_rng(12); s.ph = r.uniform(0, 6.283, (int(h["lock"].max()) + 1, 4))[h["lock"]] + r.normal(0, .35, (n, 4)); s.sets = [(np.concatenate([h["p"], l[0]]), np.concatenate([h["r"], l[2]]), np.concatenate([h["w"], l[3]]), np.concatenate([h["s"], l[4]]))] + [h[k] for k in ("beads", "drops", "seeds")]; s.rank = r.random(n); s.thin = np.maximum(np.bincount(h["w"], h["r"]) / h["n"], .00016); s.own = [r.random(len(q[0])) if i in (1, 2) else None for i, q in enumerate(s.sets)]; s.count = [int(v) for v in np.concatenate([h["n"], l[1]])]
    def shift(s, t, eye):
        """How far every joint of every thread is from its place at rest, as seen at film time t."""
        Q = s.Q; te = t - np.linalg.norm(Q - np.asarray(eye, float), axis=-1) / C; f = np.linspace(0, 1, K)[None]; d = f * s.L[:, None]; a = s.ph[:, None]; gust = .55 + .45 * np.sin(.41 * te + Q[:, :1, 0] * .5 - Q[:, :1, 1] * .7)
        x = np.sin(1.9 * te + a[..., 0] - .8 * d) + .5 * np.sin(3.3 * te + a[..., 1] - 1.3 * d); y = np.sin(1.6 * te + a[..., 2] - .8 * d) + .5 * np.sin(2.9 * te + a[..., 3] - 1.3 * d); near = np.clip((13 - np.linalg.norm(Q[:, :1] - np.asarray(eye, float), axis=-1)) / 4, 0, 1); amp = .010 * d ** 1.2 * gust * near; U = np.stack([amp * x, amp * y - .5 * amp, 0 * x], -1)          # the light air; it dies away with distance, where it could not be seen
        if s.has:
            k = np.flatnonzero(s.row >= 0); j = s.row[k]; u = np.clip((te[k] - s.t0) * s.hz, 0, len(s.u) - 1.001); i = u.astype(int); g = (u - i)[..., None]; n = np.arange(K)[None]; U[k] += s.u[i, j[:, None], n] * (1 - g) + s.u[i + 1, j[:, None], n] * g
        return U
    def place(s, t, eye):
        """For threads, beads, drops and seeds in turn: points and radii."""
        U = s.shift(t, eye); far = np.linalg.norm(s.Q + U - np.asarray(eye, float), axis=-1); point = LEAST / 2 / 960; whole = np.mean(far ** -4.0, 1) ** -.25          # half a hair's least width in the picture, for one metre; how near a thread comes, taken as a whole
        for (p, r, w, d), own in zip(s.sets, s.own):
            f = np.clip(d / s.L[w] * (K - 1), 0, K - 1.0001); i = f.astype(int); g = f - i; q = (p + curve(U, w, i, g[:, None])).astype("f4"); low = np.maximum(point * (far[w, i] * (1 - g) + far[w, i + 1] * g), 1e-6)
            # nothing thinner than LEAST picture points: far threads grow thicker and fewer, each one fading out slowly at its own distance, so that the whole stays as dense as it is
            many = np.minimum(1.25 * np.minimum(s.thin[w] / (point * whole[w]), 1), 1.25); keep = np.clip((many - s.rank[w]) / (.18 * np.minimum(many, 1)), 0, 1) * s.on[w]
            if own is not None: keep = keep * 0          # no beads and no drops: close to the eye they read as snow across the giants' faces (the lead, 16:32)
            yield q, (np.maximum(r, low) * keep).astype("f4")
class Veil(Threads):
    """The same in Blender."""
    def __init__(s, night=.22):
        import bpy
        from plants import api, geo
        super().__init__(); h = s.h; n = len(s.L); s.last = None
        c = api.load("tuft", "near", night)["tuft_near"]; find = lambda end: next(o for o in c.all_objects if o.name.split(".")[0].endswith(end)).material_slots
        thread, drop, wood = find("_threads")[0].material, find("_drops")[0].material, find("_wood")[0].material
        H = bpy.data.hair_curves.new("veil threads"); H.add_curves(s.count); H.materials.append(thread); H.attributes.new("up", "FLOAT", "POINT").data.foreach_set("value", np.concatenate([h["s"] / s.L[h["w"]], np.full(len(h["lint"][0]), .5)]).astype("f4")); H.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.concatenate([h["tone"][h["w"]], h["tone"][h["lint"][3]]]).astype("f4")); s.o = [bpy.data.objects.new("veil threads", H)]
        for name, m in (("beads", api._finished("creeper", night)), ("drops", drop), ("seeds", wood)): D = bpy.data.pointclouds.new("veil " + name); D.resize(len(h[name][0])); D.materials.append(m); s.o.append(bpy.data.objects.new("veil " + name, D))
        for v, M, j in h["wood"]: o = bpy.data.objects.new(f"veil knot {j}", geo.to_blender(M, f"veil knot {j}", [wood, thread], uv=False)); a = h["at"][j]; o.location, o.rotation_euler, o.scale = a[:3], (0, 0, a[3]), (a[4],) * 3; s.o.append(o)
        [bpy.context.collection.objects.link(o) for o in s.o]; s.pose(0.0, (0, 0, 2.8)); print(f"beards in the gap: {int(s.on.sum())} of {n} threads" + (f", {len(s.u[0])} give way to our face" if s.has else ", none give way"))
    def pose(s, t, eye):
        key = (float(t), *(float(q) for q in eye))
        if key == s.last: return
        s.last = key
        for o, (q, rad) in zip(s.o, s.place(t, eye)):
            D = o.data
            if o.type == "CURVES": D.position_data.foreach_set("vector", q.ravel()); D.points.foreach_set("radius", rad)
            else: D.points.foreach_set("co", q.ravel()); D.points.foreach_set("radius", rad)
            D.update_tag(); o.update_tag()
if __name__ == "__main__": sys.argv[1:] == ["thin"] or bake(); thin_out()
