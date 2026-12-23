"""The dandelion seeds in the air.  python src/meadow_burst.py  (venv, about 2 minutes on 8 threads)
python src/meadow_burst.py thin  only decides again which seeds are left out in front of the robot (seconds). KEEP=570 in front leaves the pictures before frame 570 exactly as they are.
Reads cache/motion.npz and cache/camera.npz. Writes cache/burst_heads.npz (when every seed ball lets go), cache/burst/<frame>.npz (the seeds of that frame) and cache/seeds_on_robot.npz.
A seed has a falling speed of 0.3 m/s, so it takes up the speed of the air in 0.03 s: what moves the cloud is the air, which the body drags along, then the wind and its swirls."""
import numpy as np, os, sys, time, json
from multiprocessing import get_context
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain, wind, skeleton as S, meadow_field as field, meadow_geo as geo
THIN = int(os.environ.get("THIN", 1)); CACHE = os.environ.get("GRASS_CACHE", "/work/grass/cache"); FPS = 30.0; F0, F1 = 545, int(os.environ.get("LAST", 1440)); VT, TAU = .30, .031
CAPS = [("pelvis", "chest", .115), ("chest", "neck", .135), ("neck", "head", .075), ("head", None, .095)] + [(a + k, b + k if b else None, r) for k in ("_R", "_L") for a, b, r in (("thigh", "shin", .070), ("shin", "foot", .050), ("foot", "toes", .045), ("toes", None, .040), ("upperarm", "forearm", .050), ("forearm", "hand", .044), ("hand", "middle2", .042))]
END = dict(head=(0, 0, .12), toes_R=(0, .07, 0), toes_L=(0, .07, 0))

def capsules(M):
    A = np.stack([M[:, S.INDEX[a], :, 3] for a, b, r in CAPS], 1); B = np.stack([M[:, S.INDEX[b], :, 3] if b else M[:, S.INDEX[a], :, 3] + M[:, S.INDEX[a], :, :3] @ np.array(END[a]) for a, b, r in CAPS], 1); return A, B, np.array([r for *_, r in CAPS])
def nearest(p, a, b):
    d = b - a; u = np.clip(((p[:, None] - a[None]) * d[None]).sum(-1) / np.maximum((d * d).sum(-1), 1e-9)[None], 0, 1); q = a[None] + d[None] * u[..., None]; return q, u, np.linalg.norm(p[:, None] - q, axis=-1)

class Swirl:
    """Divergence-free eddies: waves whose motion is across their own direction, carried along by the wind."""
    def __init__(s, seed, n, L0, L1): g = np.random.default_rng(seed); k = geo.unit(g.normal(0, 1, (n, 3))) * (2 * np.pi / np.exp(g.uniform(np.log(L0), np.log(L1), n)))[:, None]; s.k = k; s.a = geo.unit(np.cross(k, g.normal(0, 1, (n, 3)))) * np.sqrt(2.0 / n); s.p = g.uniform(0, 6.283, n); s.w = g.normal(0, 1.3, n)
    def __call__(s, p, t, drift): return np.cos((p - np.array(drift) * t) @ s.k.T + s.p + s.w * t) @ s.a * 1.0

def blasts():
    """Every time the body hits the ground it drives the air out from under it: (frame, x, y, z, strength), from the film's own list of hits."""
    E = [e for e in json.load(open(os.environ.get("EVENTS", "/work/grass/cache/events.json"))) if 18.95 < e["t"] < 22.0 and e["kind"] in ("hit", "trip")]; out = []; heavy = dict(chest=.45, pelvis=.45, head=.25, thigh=.30, upperarm=.12)
    while E:
        t = E[0]["t"]; c = [e for e in E if e["t"] < t + .16]; E = E[len(c):]; w = np.array([.15 + heavy.get(e["part"].split("_")[0], 0) + .05 * min(e["speed"], 8) for e in c]); s = min(w.max() + .22 * (w.sum() - w.max()), 1.15)
        if s > .40: p = (np.array([[e["x"], e["y"], e["z"]] for e in c]) * w[:, None]).sum(0) / w.sum(); out.append((np.average([e["t"] for e in c], weights=w) * FPS, *p, s))
    return np.array(out)

SHOW, LEAVE, WIDE = (578, 609), .86, .06            # frames in which the body must be seen (the first two somersaults), share of the seeds in front of it whose whole path is set aside, how far round the body (m)
ASIDE = (.18, .30, .45, .60, .80, 1.05)              # metres to the left or right: one of the smallest that leave the body free; so the cloud keeps its seeds
BACK = (602, 624)                                   # over these frames they ease back onto their own path, like air that closes behind the body
CLOSE, STAY = 2.5, 4                                # seeds within CLOSE metres of the body count at once; those nearer to the phone only if they stay on its silhouette for STAY frames
def in_front(P, f, A, B, R, cam):
    """Which of the points P are nearer to the phone than the body and cover it in frame f, and how far in front of it they are."""
    to = lambda X: (X - cam["pos"][f]) @ cam["R"][f]; q = to(P.astype(float)); d = -q[:, 2]; ok = d > .05; x = q[:, :2] / np.maximum(d, .05)[:, None]; gap = np.full(len(P), np.inf)
    for a, b, r in zip(to(A[f]), to(B[f]), R):
        da, db = -a[2], -b[2]
        if min(da, db) < .2: continue
        a2, b2 = a[:2] / da, b[:2] / db; e = b2 - a2; u = np.clip(((x - a2) @ e) / max(e @ e, 1e-12), 0, 1); dep = da + (db - da) * u; on = ok & (d < dep) & (np.hypot(*(x - a2 - u[:, None] * e).T) < (r + WIDE) / dep); gap[on] = np.minimum(gap[on], (dep - d)[on])
    return gap < np.inf, gap
def covering(f, A, B, R, cam):
    z = np.load(f"{ALL}/{f:04d}.npz"); k = z["fly"]; on, gap = in_front(z["p"][k], f, A, B, R, cam); return z["id"][k][on], gap[on]

NP = int(os.environ.get("NP", 8))                 # seeds never touch each other, so the crowd is split over this many processes
ALL = os.environ.get("BURST_ALL", "/work/grass/meadow/burst_all")      # the whole crowd, before any are left out
OUT = CACHE + "/burst_new"    # the finished run takes the place of cache/burst in one move, so nobody renders half of each

def run():
    t0 = time.time(); g = np.random.default_rng(77); M = np.load(CACHE + "/motion.npz")["M"].astype(float); cam = np.load(CACHE + "/camera.npz"); A, B, R = capsules(M); VA, VB = np.gradient(A, axis=0) * FPS, np.gradient(B, axis=0) * FPS
    L = field.clock_layers(); tip = []; bend = .42; [geo.clockstem(s, bend=bend, tip=tip) for s in range(field.CLOCKS)]; tp = np.array([t[0][0] for t in tip])[L.shape]; c, q = np.cos(L.yaw), np.sin(L.yaw); X = np.stack([c * L.mir * tp[:, 0] - q * tp[:, 1], q * L.mir * tp[:, 0] + c * tp[:, 1]], -1) * L.size[:, None]
    H = np.stack([L.x + X[:, 0], L.y + X[:, 1], L.z + L.gx * X[:, 0] + L.gy * X[:, 1] + tp[:, 2] * L.hs], -1); full = np.where(L.bare < .035, 0, np.where(L.bare < .10, .22, np.where(L.bare < .22, .55, 1.0))); n = len(H)
    # which balls are hit, when, how hard and by what
    when, left, hv = np.full(n, 1e9), np.ones(n), np.zeros((n, 3)); hard = np.zeros(n); near = np.nonzero((np.abs(H[:, 0]) < 3.2) & (H[:, 1] > 50) & (H[:, 1] < 90))[0]; fr = cam["friend"]; BL = blasts(); print("blasts at", [(int(b[0]), round(float(b[2]), 1), round(float(b[4]), 2)) for b in BL])
    for f in range(F0, F1):
        lo, hi = np.minimum(A[f], B[f]).min(0) - .9, np.maximum(A[f], B[f]).max(0) + .9; k = near[((H[near] > lo) & (H[near] < hi)).all(1) & ((when[near] > 1e8) | (f - when[near] < 9))]      # the closest moment counts, not the first
        if len(k):
            q, u, d = nearest(H[k], A[f], B[f]); v = VA[f][None] * (1 - u[..., None]) + VB[f][None] * u[..., None]; sp = np.linalg.norm(v, axis=-1); gap = d - R[None] - .024; e = np.where(gap < 0, 1.0, np.clip(1 - gap / (.40 + .42 * field.ss(sp, 3.0, 6.0)), 0, 1) ** (1.3 - .7 * field.ss(sp, 3.0, 6.0)) * .92 * np.clip((sp - 1.0) / 2.6, 0, 1)) * (1 - np.exp(-(sp + .25) / 1.5)); j = e.argmax(1); i = np.arange(len(k)); s = e[i, j]; hit = (s > .12) & (s > hard[k] + .02)
            kk = k[hit]; when[kk] = f; hard[kk] = s[hit]; out = (H[kk] - q[i, j][hit]); hv[kk] = v[i, j][hit] * .8 + geo.unit(out) * (sp[i, j][hit] * .35)[:, None]
        for bf, bx, by, bz, bs in BL[(BL[:, 0] >= f) & (BL[:, 0] < f + 1)]:
            k = near[when[near] > 1e8]; d = np.hypot(H[k, 0] - bx, (H[k, 1] - by) * 1.08); e = bs * field.ss(d, 1.35, .35) * g.uniform(.55, 1.15, len(k)); kk = k[e > .30]; e = e[e > .30]; when[kk] = bf + np.hypot(H[kk, 0] - bx, H[kk, 1] - by) / 9.0 * FPS; hard[kk] = np.clip(e * 1.7, 0, 1); o = H[kk] - (bx, by, bz - .3); hv[kk] = geo.unit(o) * 3 * e[:, None]
        if f > 560:                                # the friend's legs wade through as well
            w = near[(np.hypot(H[near, 0] - fr[f, 0], H[near, 1] - fr[f, 1]) < .17) & (when[near] > 1e8)]
            if len(w): vv = (fr[f] - fr[f - 1])[:3] * FPS; sp = np.hypot(*vv[:2]); w = w[g.uniform(0, 1, len(w)) < .25 + .3 * min(sp, 2)]; when[w] = f; hard[w] = .25 + .2 * min(sp, 2.0); hv[w] = vv * .7
    left[:] = np.where(when < 1e8, np.clip(1 - hard * g.uniform(.85, 1.25, n), 0, 1), 1); left[left < .10] = 0
    CV = {n: cam[n].astype(float) for n in ("pos", "R")}; hid, hid1 = np.zeros(n, bool), np.zeros(n, bool); left0 = left.copy()
    for f in range(578, 656, 2):                   # heads that hide the body: the ones of the whole fall give their seeds to the burst, only those of the first somersaults are drawn barer
        k = near[(when[near] > f) | (left[near] > .1)]; k = k[in_front(H[k], f, A, B, R, CV)[0]]; hid[k] = True
        if f < SHOW[1]: hid1[k] = True
    pick = hid & (g.uniform(0, 1, n) < .90); old = pick & (when > 1e8); left[pick & ~old] *= .25; barer = pick & (hid1 | (when < 570)); print(int(hid1.sum()), "standing heads in front of the body,", int((barer & ~old).sum()), "stripped further by the fall", flush=True)
    # the wind takes some from the rest of the belt, more in a gust; upwind of the camera, so they drift through the picture to the end
    free = np.nonzero((when > 1e8) & ~old & (full > .5) & (np.abs(H[:, 0]) < 10) & (H[:, 1] > 60) & (H[:, 1] < 84))[0]; slow = []
    for f in range(F0, F1, 3): u = wind.speed(H[free, 0], H[free, 1], f / FPS); mist = .050 * field.ss(f, 566, 606) * (1 - field.ss(f, 700, 960)) * field.ss(H[free, 1], 62, 66); p = 3 / FPS * (.010 + .055 * np.clip((u - 2.6) / 4, 0, 1.5) + mist); h = free[g.uniform(0, 1, len(free)) < p]; slow.append(np.stack([np.full(len(h), f), h], -1))
    slow = np.concatenate(slow).astype(int)
    # list of seeds: which ball, start frame, place on the ball, first velocity
    per = geo.CLOCK_LOD[0][0]; ball, start, sv = [], [], []
    for i in np.nonzero(when < 1e8)[0]: m = int(per * full[i] * (1 - left[i]) * .50); ball.append(np.full(m, i)); start.append(when[i] + np.minimum(g.exponential(1.1 + 5 * (1 - hard[i]), m), 40)); sv.append(np.full(m, hard[i]))
    burst = sum(map(len, ball)); m = g.integers(2, 12, len(slow)); ball.append(np.repeat(slow[:, 1], m)); start.append(np.repeat(slow[:, 0], m) + g.uniform(0, 6, m.sum())); sv.append(np.repeat(np.where((slow[:, 0] > 566) & (slow[:, 0] < 960), .55 * field.ss(slow[:, 0], 566, 606) * (1 - field.ss(slow[:, 0], 760, 960)), 0), m) * g.uniform(.15, 1, m.sum())); ball, start, sv = map(np.concatenate, (ball, start, sv))
    if THIN > 1: q = np.arange(0, len(ball), THIN); ball, start, sv = ball[q], start[q], sv[q]
    N = len(ball); hit = hard[ball] > 0
    d = geo.unit(g.normal(0, 1, (N, 3)) + (0, 0, .35)); P = H[ball] + d * .019; V = hv[ball] * np.where(hit, g.uniform(.25, 1.0, N), 0)[:, None] + d * (.25 + .9 * sv)[:, None] + g.normal(0, .5, (N, 3)) * sv[:, None]; ax = d.copy(); spin = g.uniform(0, 6.283, N); rate = g.normal(0, 1.6, N); vt = VT * g.uniform(.75, 1.3, N); wob = g.uniform(0, 6.283, (N, 2)); fq = g.uniform(.5, 1.4, N)
    print(f"{int((when < 1e8).sum())} balls hit, {burst} seeds in the burst, {N - burst} blown off by the wind later; {time.time() - t0:.0f} s", flush=True); os.makedirs(ALL, exist_ok=True); [os.remove(f"{ALL}/{x}") for x in os.listdir(ALL)]; np.savez(ALL + "/heads.npz", frame=np.where(old & hid1, 0, when), left=np.where(old & hid1, 0, np.where(barer, left, left0)))
    lean = g.normal(0, .17, (N, 2)); omega = geo.unit(g.normal(0, 1, (N, 3))) * g.uniform(5, 19, N)[:, None]
    A0 = dict(P=P, V=V, ax=ax, spin=spin, rate=rate, vt=vt, wob=wob, fq=fq, start=start, sv=sv, lean=lean, omega=omega, tall=field.tall(P[:, 0], P[:, 1])); mid = (A + B) / 2; vm = (VA + VB) / 2
    with get_context("fork").Pool(NP) as pool:
        C = sum(pool.starmap(fly, [(k, {n: v[k::NP] for n, v in A0.items()}, mid, vm, R, BL) for k in range(NP)]))
        pool.map(merge, range(F0, F1), chunksize=20)
    for f in range(570, F1, 30): print(f"  {f / FPS:5.1f} s: flying {C[f - F0, 0]}, in the grass {C[f - F0, 1]}")
    np.save(CACHE + "/burst_count.npy", C); thin(); os.environ.get("DRY") or on_robot(M, np.random.default_rng(78)); print("done", round(time.time() - t0), "s")

def merge(f):
    z = [np.load(f"{ALL}/p{k}_{f:04d}.npz") for k in range(NP)]; np.savez(f"{ALL}/{f:04d}.npz", **{n: np.concatenate([q[n] for q in z]) for n in z[0].files}); [os.remove(f"{ALL}/p{k}_{f:04d}.npz") for k in range(NP)]

def moved(p, dx):
    """The same path beside the old one, at the same height over the ground."""
    q = p.astype(float); q[:, 0] += dx; q[:, 2] += terrain.height(q[:, 0], q[:, 1]) - terrain.height(p[:, 0].astype(float), q[:, 1]); return q

def ease(f): return 1 - float(field.ss(f, *BACK))
def size(ids): return .75 + .65 * (ids * .5698402910 % 1)                     # everyone a little different, or they would line up along the body's edge

def without(f, drop, ids, dx):
    z = np.load(f"{ALL}/{f:04d}.npz"); d = {n: z[n] for n in z.files}
    if len(ids) and ease(f) > 0: i = np.searchsorted(ids, d["id"]).clip(0, len(ids) - 1); k = np.nonzero(ids[i] == d["id"])[0]; d["p"][k] = moved(d["p"][k], dx[i[k]] * ease(f)).astype(np.float32)
    keep = ~np.isin(d["id"], drop); np.savez(f"{OUT}/{f:04d}.npz", **{n: a[keep] for n, a in d.items()})

def tries(f, ids, A, B, R, cam):
    """For every seed and every step aside: does it cover the body in frame f?"""
    z = np.load(f"{ALL}/{f:04d}.npz"); k = np.nonzero(np.isin(z["id"], ids) & z["fly"])[0]; i = np.searchsorted(ids, z["id"][k]); p = z["p"][k]; out = np.zeros((len(ids), 2 * len(ASIDE)), np.int16)
    for n, a in enumerate(ASIDE):
        for m, sg in enumerate((1, -1)): out[i, 2 * n + m] = in_front(moved(p, sg * a * ease(f) * size(z["id"][k])), f, A, B, R, cam)[0]
    return out

def aside(pool, ids, cam, body, show=None):
    """How far each of these seeds is set aside; the few that stay in the way whatever one does are left out."""
    T = sum(pool.starmap(tries, [(f, ids, *body, cam) for f in range(*(show or SHOW))])).astype(float); n = np.arange(2 * len(ASIDE)); first = (ids * .7548776662 % 1 < .5).astype(int); more = ids * .8191725134 % 1; r = np.arange(len(ids))
    a = (T + .01 * (n // 2) + .001 * (n % 2 == first[:, None])).argmin(1)
    for share in (.65, .30): b = np.minimum(a + 2, 2 * len(ASIDE) - 2 + a % 2); a = np.where((more < share) & (T[r, b] < T[r, a] + .5), b, a)      # two thirds go a step further, a third two
    return np.repeat(ASIDE, 2)[a] * size(ids) * np.where(a % 2, -1, 1), T[r, a] >= 3

def choose(pool, cam, body, show=None, leave=None, close=None, stay=None):
    """The seeds to leave out: chosen once per seed, so that none comes or goes during the film."""
    show, leave, close, stay = show or SHOW, LEAVE if leave is None else leave, CLOSE if close is None else close, stay or STAY
    c = pool.starmap(covering, [(f, *body, cam) for f in range(*show)]); i, gap = np.concatenate([a for a, b in c]), np.concatenate([b for a, b in c]); near = np.unique(i[gap < close]); far, m = np.unique(i[gap >= close], return_counts=True); front = np.union1d(near, far[m >= stay])
    return front[(front * .6180339887 % 1) < leave], front

def thin():
    M = np.load(CACHE + "/motion.npz")["M"].astype(float); c = np.load(CACHE + "/camera.npz"); cam = {n: c[n].astype(float) for n in ("pos", "R")}; keep = int(os.environ.get("KEEP", 0)); os.makedirs(OUT, exist_ok=True); [os.remove(f"{OUT}/{x}") for x in os.listdir(OUT)]
    with get_context("fork").Pool(NP) as pool:
        body = capsules(M); drop, front = choose(pool, cam, body); gone = np.zeros(0, int)
        if keep:                                   # what already flew before that frame stays as it was: left out if it was, there if it was
            was, now = set(), set()
            for f in range(F0, keep): now |= set(np.load(f"{ALL}/{f:04d}.npz")["id"].tolist()); was |= set(np.load(f"{CACHE}/burst/{f:04d}.npz")["id"].tolist())
            drop = np.setdiff1d(drop, list(now)).astype(int); gone = np.array(sorted(now - was), int); print(len(now), "seeds already fly before frame", keep, "and", len(now - was), "of them stay left out")
        dx, stuck = aside(pool, drop, cam, body); gone = np.union1d(gone, drop[stuck]).astype(int); pool.starmap(without, [(f, gone, drop, dx) for f in range(F0, F1)], chunksize=20); print(len(front), "seeds pass in front of the body,", len(drop), f"set aside, by {np.median(np.abs(dx)):.2f} m in the middle and {np.percentile(np.abs(dx), 95):.2f} m at most for 95 %;", len(gone), "left out")
    for f in range(F0, keep):
        a, b = np.load(f"{OUT}/{f:04d}.npz"), np.load(f"{CACHE}/burst/{f:04d}.npz"); assert all(np.array_equal(a[n], b[n]) for n in b.files), f"frame {f} would change"
    h = np.load(ALL + "/heads.npz")
    if keep: o = np.load(CACHE + "/burst_heads.npz"); e = (h["frame"] < keep) | (o["frame"] < keep); assert np.array_equal(h["frame"], o["frame"]) and np.array_equal(h["left"][e], o["left"][e]), "standing heads would change"; print("frames before", keep, "are the same to the last digit; standing heads drawn fuller than before:", int((h["left"] > o["left"]).sum()))
    if os.environ.get("DRY"): print("nothing written"); return
    np.savez(CACHE + "/burst_heads.npz", frame=h["frame"], left=h["left"]); swap()

def fly(part, s0, mid, vm, R, BL):
    """One part of the crowd, frame by frame."""
    g = np.random.default_rng(900 + part); P, V, ax, spin, rate, vt, wob, fq, start, sv, lean, omega, tall = (s0[n] for n in ("P", "V", "ax", "spin", "rate", "vt", "wob", "fq", "start", "sv", "lean", "omega", "tall")); N = len(P)
    big, small = Swirl(1, 14, .9, 3.0), Swirl(2, 16, .22, .8); state = np.zeros(N, np.int8)      # 0 on the ball, 1 flying, 2 caught in the grass, 3 gone, 4 slipping down between the blades
    rest = g.uniform(.05, .26, N) * tall; grab = g.uniform(0, 1, N); loft = g.uniform(.1, 1.7, N) ** 1.3; sink = g.uniform(0, 1, N) < .55; puff = []; parts = [0, 1, 3, 4, 5, 8, 11, 12, 15]; count = []
    for f in range(F0, F1):
        t = f / FPS; state[(state == 0) & (start <= f)] = 1
        if f < 700:
            for c in parts:
                s = np.linalg.norm(vm[f, c])
                if s > .8: puff.append((f, *mid[f, c], *(vm[f, c] * .60 + np.array([0, 0, .20 * s])), R[c]))
        k = np.nonzero(state == 1)[0]; p = P[k]; gz = terrain.height(p[:, 0], p[:, 1]); h = p[:, 2] - gz; e = .1; sx = (terrain.height(p[:, 0] + e, p[:, 1]) - terrain.height(p[:, 0] - e, p[:, 1])) / (2 * e)
        prof = .11 + .40 * field.ss(h, .18, 1.6) + .32 * field.ss(h, 1.4, 3.4) + .22 * field.ss(t, 40.5, 43.5); w = wind.wind(p[:, 0], p[:, 1], t) * prof[:, None]; air = np.concatenate([w, (sx * w[:, 0] - .455 * w[:, 1])[:, None]], 1); u = np.linalg.norm(w, axis=1)
        drift = (0, -1.5, .7); air += big(p, t, drift) * (.22 + .24 * u)[:, None] + small(p, t, drift) * (.13 + .15 * u)[:, None]
        age = np.maximum(f - start[k], 0) / FPS; stir = np.exp(-age / 1.5) * sv[k]; air += (small(p * .8, t * 1.4, drift) * 1.7 + big(p, t, drift) * 1.2) * stir[:, None]; air[:, 2] += 1.15 * np.exp(-age / 1.05) * sv[k] * loft[k] + .12 * np.exp(-age / 6.0)
        for bf, bx, by, bz, bs in BL[(BL[:, 0] <= f) & (BL[:, 0] > f - 45)]:      # the blast: a jet up and outwards that opens like a flower and dies in half a second
            a = (f - bf) / FPS; Q = p - (bx, by - .5 * a, bz); q = np.hypot(Q[:, 0], Q[:, 1]); y = np.nonzero((q < 3.2) & (age < 1.6))[0]; q = q[y]; wide = .50 + 1.5 * a; push = bs * np.exp(-a / .30) * (.35 + .65 * loft[k[y]]); ring = q / wide
            air[y, 2] += push * 7.2 * np.exp(-ring ** 2); out = push * 4.6 * ring * np.exp(-ring ** 2 * .8) / np.maximum(q, .05); air[y, 0] += Q[y, 0] * out; air[y, 1] += Q[y, 1] * out - push * .9
        if puff:
            puff = [q for q in puff if f - q[0] < 40]; Q = np.array(puff)
            if len(Q):
                a = (f - Q[:, 0]) / FPS; cen = Q[:, 1:4] + Q[:, 4:7] * (.30 * (1 - np.exp(-a / .30)))[:, None]; r = Q[:, 7] + .16 + .75 * a; amp = np.exp(-a / .50) * ((Q[:, 7] + .13) / r) ** .7; y = np.nonzero(age < 3)[0]
                for b in range(0, len(y), 8000): z = y[b:b + 8000]; w2 = np.exp(-(((p[z, None] - cen[None]) ** 2).sum(-1)) / r[None] ** 2) * amp[None]; tot = w2.sum(1); air[z] += (w2 @ Q[:, 4:7]) / np.maximum(1, tot / .85)[:, None]
        fall = np.zeros((len(k), 3)); fall[:, 2] = -vt[k]; goal = air + fall; v = V[k]; dt = 1 / FPS; ex = np.exp(-dt / TAU); P[k] = p + goal * dt + (v - goal) * TAU * (1 - ex); V[k] = goal + (v - goal) * ex
        # the parachute stays above the seed, tilted by the air, swinging a little
        want = np.stack([lean[k, 0] + .13 * np.sin(fq[k] * 6.283 * t + wob[k, 0]), lean[k, 1] + .13 * np.sin(fq[k] * 5.1 * t + wob[k, 1]), np.ones(len(k))], -1); want[:, :2] += .16 * (air[:, :2] - V[k][:, :2]) + .10 * small(p, t, drift)[:, :2]; calm = np.clip(sv[k] * 2.5, 0, 1) * np.exp(-age / .55); ax[k] = geo.unit(ax[k] + np.cross(omega[k], ax[k]) * (calm * dt)[:, None]); m = 1 - np.exp(-dt / (.12 + 1.6 * calm))[:, None]; ax[k] = geo.unit(ax[k] + (geo.unit(want) - ax[k]) * m); spin[k] += rate[k] * dt * (1 + 4 * stir)
        # low seeds catch in the grass; a gust shakes them free again
        h = P[k, 2] - terrain.height(P[k, 0], P[k, 1]); low = h < rest[k]; stop = low & (g.uniform(0, 1, len(k)) < .045) | (h < .02); s = k[stop]; state[s] = np.where(sink[s], 4, 2); lift = (h < .02); P[k[lift], 2] += (.02 - h[lift])
        r = np.nonzero(state == 2)[0]
        if len(r): u2 = wind.speed(P[r, 0], P[r, 1], t); go = r[g.uniform(0, 1, len(r)) < (.035 + 1.7 * field.ss(u2, 2.9, 6.0) * (grab[r] < .8)) / FPS]; state[go] = 1; V[go] = 0; P[go, 2] += .02; rest[go] *= .8
        r = np.nonzero(state == 4)[0]
        if len(r): V[r] += (np.array([0, 0, -.30]) - V[r]) * (1 - np.exp(-dt / .12)); P[r] += V[r] * dt; state[r[P[r, 2] < terrain.height(P[r, 0], P[r, 1]) - .015]] = 3
        state[(P[:, 1] < 6) | (np.abs(P[:, 0]) > 26)] = 3; o = np.nonzero((state == 1) | (state == 2) | (state == 4))[0]
        x = geo.unit(np.cross(ax[o], np.stack([np.cos(spin[o]), np.sin(spin[o]), .01 + 0 * spin[o]], -1))); np.savez(f"{ALL}/p{part}_{f:04d}.npz", id=(o * NP + part).astype(np.int32), p=P[o].astype(np.float32), a=ax[o].astype(np.float16), x=x.astype(np.float16), fly=state[o] == 1)
        count.append(((state == 1).sum(), (state == 2).sum()))
    return np.array(count)

def swap():
    import shutil
    a = CACHE + "/burst"; b = CACHE + "/burst_old"; shutil.rmtree(b, ignore_errors=True)
    if os.path.exists(a): os.rename(a, b)
    os.rename(OUT, a); shutil.rmtree(b, ignore_errors=True)

def on_robot(M, g):
    """About 250 seeds on the body: they come while it tumbles and lies in the cloud, on whatever faces up and out."""
    A, B, R = capsules(M[:1] * 0 + S.rest()[None]); w = dict(chest=78, head=44, pelvis=26, thigh=34, upperarm=30, forearm=20, shin=8, foot=2, neck=4, hand=6, toes=0); out = []
    for i, (a, b, r) in enumerate(CAPS):
        n = int(round(w[a.split("_")[0]] * (.5 if a[-2:] in ("_R", "_L") else 1))); L = (B[0, i] - A[0, i]); q = S.INDEX[a]
        for _ in range(n):
            f = int(np.clip(578 + g.gamma(2.0, 16), 578, 900)); best = None
            for _ in range(14):
                u = g.uniform(.05, .95); d = geo.unit(g.normal(0, 1, 3)); ax = geo.unit(L); d = geo.unit(d - (d @ ax) * ax * (a != "head")); up = (M[max(f, 660), q, :, :3] @ d)[2] + g.normal(0, .45)
                if best is None or up > best[0]: best = (up, u, d)
            out.append((q, *(L * best[1] + best[2] * r), *best[2], f, g.uniform(0, 6.283), g.uniform(.2, 1.0)))
    o = np.array(out); np.savez(CACHE + "/seeds_on_robot.npz", part=o[:, 0].astype(np.int32), pos=o[:, 1:4].astype(np.float32), normal=o[:, 4:7].astype(np.float32), frame=o[:, 7].astype(np.int32), spin=o[:, 8].astype(np.float32), tilt=o[:, 9].astype(np.float32)); print(len(o), "seeds on the robot")

if __name__ == "__main__": thin() if sys.argv[1:] == ["thin"] else run()
