"""The same movement, calmer: a big movement of head, neck or ear starts and stops like a heavy body, not like a knee jerk (the director's direction of 22 Dec).

    python giant/calm.py [path=take/next]      (farm, processor)      designb/moves/<name>.npz -> giant/cache/calm/<name>.npz; then ALWAYS: python giant/leaf.py (the strip hangs from the lips)

Head, neck, body and eyes of these stretches are made again by design B's own generator (designb/moves.py, used, not changed) with longer times; all other moments are copied from its files. The ears are taken from its files and swing evenly from one place to the next.
The files of design B stay as they are. giant/api.py takes the calm ones as soon as they are there (SL_OLD=1 in front of a command: the old ones). Feet, breath, chewing and all steps stay the same.
All seconds below are film seconds as WE SEE it. The own times behind them follow from the way of the light and of our eye, so run it again when the path of the eye changes."""
import multiprocessing as mp, os, pathlib, sys
for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[k] = "2"
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; ARG = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x); os.environ.setdefault("SL_TAKE", ARG.get("path", ".")); sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
os.environ["SL_OLD"] = "1"
from giant import api as G
if os.environ.get("SL_TAKE"): sys.path[:0] = [str(ROOT / os.environ["SL_TAKE"] / q) for q in ("take", "src")]          # another path of the eye: SL_TAKE=take/next
import path
sys.path[:0] = [str(ROOT / "designb")]; import inspect, moves as B
# The hero lowers its head to us, `under` turns its head to us: begun and ended at these seconds.
WAY = dict(hero=(6.5, 9.6), under=(10.7, 12.3)); WAY.update({n: tuple(float(x) for x in ARG[n].split("-")) for n in WAY if n in ARG})          # to try others: hero=6.6-9.6
# When the runner has gone past, the hero is startled, and `under` a little. We see only their shadows then (15.5 to 18 s, 19 s). Own times between which that is made again; own times at which the hero begins to lift its head and has it up.
START = dict(hero=(11.3, 17.5), under=(13.3, 17.5)); ALARM = tuple(float(x) for x in ARG.get("alarm", "11.95-14.3").split("-")); RISE = float(ARG.get("rise", .2))
def heavy(t, up=.13, down=.50):
    """The start of an animal that weighs ten tons. Design B's jolt, just as high and half way at the same moment, but it comes evenly over about a second (before: a third of one), the ears first, and goes as calmly."""
    r = RISE + 5.5 * up; t += r / 2 - .18; return .85 * B.ease(t / r) * (1 - B.ease((t - .9 * r) / (2.2 * down + .3)))
# Ears: (second, own time whose place it takes; None: its old place at that second). Between two of them one even swing.
EARS = dict(hero=dict(L=[[(.9, None), (3.0, None)], [(5.7, None), (7.0, 2.2), (9.4, None)], [(13.85, None), (15.15, None), (16.65, None)]], R=[[(4.6, None), (6.3, None)]]),
            under=dict(L=[[(-.3, None), (.9, -4.5), (2.1, None)], [(4.6, None), (5.8, 2.0), (7.0, None)], [(8.4, None), (9.5, 7.0), (10.7, None)], [(10.75, None), (12.35, None)]], R=[[(-.6, None), (1.0, None)], [(3.9, None), (4.9, .5), (6.0, None)], [(11.5, None), (12.4, 11.0), (13.5, None)]]))
SOFT = .15                                            # everything else the ears do, and the ears of the other animals: evened out over this many seconds (sigma), so that no start or stop is shorter than .35 s
SEEN = np.arange(-1.5, 26.01, 1 / 30)
def even(u, v0=0.0, v1=0.0):
    """0 to 1 as evenly as it goes (least jerk); v0, v1: speed at the ends, for a movement that is taken over running."""
    a, b, c = np.linalg.solve([[1, 1, 1], [3, 4, 5], [6, 12, 20]], [1 - v0, v1 - v0, 0]); u = np.clip(u, 0, 1); return v0 * u + a * u ** 3 + b * u ** 4 + c * u ** 5
def inv(A): R = np.linalg.inv(A[..., :3]); return np.concatenate([R, -(R @ A[..., 3:])], -1)
def mul(A, B): return np.concatenate([A[..., :3] @ B[..., :3], A[..., :3] @ B[..., 3:] + A[..., 3:]], -1)
def pure(R): u, _, v = np.linalg.svd(R); return u @ v
def quat(R):
    """Unit quaternions of (n, 3, 3), signs in line."""
    q = np.empty((len(R), 4)); K = np.empty((len(R), 4, 4)); m = R; K[:, 0] = np.stack([m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 2, 1] - m[:, 1, 2]], 1); K[:, 1] = np.stack([m[:, 0, 1] + m[:, 1, 0], m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2], m[:, 1, 2] + m[:, 2, 1], m[:, 0, 2] - m[:, 2, 0]], 1); K[:, 2] = np.stack([m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1], m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1], m[:, 1, 0] - m[:, 0, 1]], 1); K[:, 3] = np.stack([m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1], m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], 1); q = np.linalg.eigh(K / 3)[1][:, :, -1]
    for i in range(1, len(q)): q[i] *= -1 if q[i] @ q[i - 1] < 0 else 1
    return q
def turn(q):
    x, y, z, w = (q / np.linalg.norm(q, axis=1, keepdims=True)).T; return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
def slerp(p, q, u): d = float(p @ q); q = q if d >= 0 else -q; a = np.arccos(min(abs(d), 1.0)); return np.outer(1 - u, p) + np.outer(u, q) if a < 1e-4 else (np.outer(np.sin((1 - u) * a), p) + np.outer(np.sin(u * a), q)) / np.sin(a)
def moment(job): n, t = job; g = GG[n]; T = G.moments(g, t, np.asarray(path.eye(t)[0], float), "seen"); return [float(T.cage[g._h].mean())] + [float(np.mean(g.near(g.ears[q]["V"][::7], T))) for q in "LR"]
def slower(n, a, e, own):
    """Design B's generator with the big movement of this animal laid between its own times a and e, and shaped so that it is even in the seconds we see (its own time runs up to twice as fast while we walk towards it)."""
    t0, t1 = WAY[n]; m = float(ARG.get("mix", .5)); B.__dict__["as_seen"] = lambda x: (1 - m) * B.ease(x) + m * B.ease((float(np.interp(a + min(max(x, 0.0), 1.0) * (e - a), own, SEEN)) - t0) / (t1 - t0))
    f, swap = dict(hero=("hero_state", [("te, c0, c1, .10, (-.05, .50))", "te, c0, c1, .10, (-.05, .50), curve=as_seen)"), ('C.HERO["alarm"][0] - .15, C.HERO["alarm"][1] + .25, .05, curve=glide)', f"{ALARM[0]}, {ALARM[1]}, .05, curve=ease)")]), under=("under_state", [("ease((te - 8.7) / 1.7)", f"as_seen((te - {a}) / {e - a})")]))[n]; q = inspect.getsource(B.__dict__[f])
    for old, new in swap: assert q.count(old) == 1, "designb/moves.py has changed"; q = q.replace(old, new)
    exec(q, B.__dict__); B.__dict__["jolt"] = heavy
    if n == "hero": B.C.HERO["lower"] = (a, e)
def pose(j): P = B.pose(*j); return P.matrices(B.NAMES), B.soft(P)
def calm(n, own):
    """The new movement of one animal. own: (seconds, 3) own times of head, left and right ear at the film seconds SEEN."""
    g = GG[n]; z = dict(np.load(G.MOVES / f"{n}.npz", allow_pickle=True)); names = [str(b) for b in z["bones"]]; te = z["te"].astype(float); M = z["M"].astype(float); at = names.index; drives = [str(k) for k in z["drive_names"]]; D = z["drive"].astype(np.float32).copy(); b = g.b; new = M.copy(); src = M; say = []
    when = lambda k: np.interp(te, own[:, k], SEEN, left=-99, right=99); mine = lambda k, t: float(np.interp(t, SEEN, own[:, k]))          # the second at which an own time is seen; the own time seen at a second
    # ---- head, neck, body
    if n in WAY:
        a, e = (round(mine(0, t), 2) for t in WAY[n]); slower(n, a, e, own[:, 0]); s0, s1 = START[n]; late = (te > s0) & (te < s1); r = np.flatnonzero((te > a - 3.0) & (te < e + .5) | late)
        with mp.get_context("fork").Pool(8) as pool: Q = pool.map(pose, [(n, round(float(te[i]) * 30) / 30) for i in r], chunksize=4)
        assert names == list(B.NAMES); new[r] = np.array([q[0] for q in Q]); D[r] = np.array([q[1] for q in Q]); w = np.where(late, np.clip(s1 - te, 0, 1), 1.0); w = w * w * (3 - 2 * w); new = M + (new - M) * w[:, None, None, None]; D = (z["drive"] + (D - z["drive"]) * w[:, None]).astype(np.float32); src = np.where(late[:, None, None, None], new, M)          # the last second of it runs over into the old movement
        d = np.abs(new - M).max((1, 2, 3)); k = np.flatnonzero((d > 1e-4) & ~late); say.append(f"the way of the head from {WAY[n][0]} to {WAY[n][1]} s = own {a} to {e}; differs from the old movement between own {te[k[0]]:.2f} and {te[k[-1]]:.2f}, seen {np.interp(te[k[0]], own[:, 0], SEEN):.2f} to {np.interp(te[k[-1]], own[:, 0], SEEN):.2f} s")
    # ---- ears
    for j, s in enumerate("LR"):
        E = mul(inv(src[:, at("head")]), src[:, at("ear" + s)]); q = quat(pure(E[:, :, :3])); root = b["ear"] * ((-1, 1)[j], 1, 1); o = E[:, :, :3] @ root + E[:, :, 3]; fan = drives.index("fan" + s); d = D[:, fan].astype(float); ts = when(1 + j); q2, o2, d2 = q.copy(), o.copy(), d.copy(); get = lambda X, t: np.array([np.interp(t, te, c) for c in np.atleast_2d(X.T)])
        pace = np.clip(np.interp(te, own[1:, 1 + j], np.diff(own[:, 1 + j]) * 30), .8, 2.3); w = np.exp(-.5 * ((te[:, None] - te[None]) / (SOFT * pace)[:, None]) ** 2); w[np.abs(te[:, None] - te[None]) > 1.5] = 0; w /= w.sum(1, keepdims=True); q2, o2, d2 = w @ q, w @ o, w @ d; b0 = q2.copy(), o2.copy(), d2.copy()
        for swing in EARS.get(n, {}).get(s, ()):
            K = [(t, [get(X, mine(1 + j, t)) for X in b0] if v is None else [get(X, v) for X in (q, o, d)]) for t, v in swing]; K = [(t, (k / np.linalg.norm(k), o_, d_)) for t, (k, o_, d_) in K]
            for (t0, A), (t1, E_) in zip(K[:-1], K[1:]): r = np.flatnonzero((ts > t0) & (ts <= t1)); u = even((ts[r] - t0) / (t1 - t0)); q2[r] = slerp(A[0], E_[0], u); o2[r] = np.outer(1 - u, A[1]) + np.outer(u, E_[1]); d2[r] = A[2][0] * (1 - u) + E_[2][0] * u
        R = turn(q2); new[:, at("ear" + s)] = mul(new[:, at("head")], np.concatenate([R, (o2 - R @ root)[:, :, None]], -1)); D[:, fan] = d2
    z["M"], z["drive"] = new.astype(np.float32), D; d = G.CACHE / ARG.get("out", "calm"); d.mkdir(exist_ok=True); np.savez(d / f"{n}.npz", **z); print(f"{n}: " + ("; ".join(say) or "ears evened out"), flush=True)
if __name__ == "__main__":
    who = [n for n in G.cast.GIANTS if n in ARG.get("who", ",".join(G.cast.GIANTS)).split(",")]; GG = {n: G.load(n, light=True, make=False) for n in who}
    for g in GG.values():
        X, W, w = g.cage; k = (w * (W == g.bones.index("head"))).sum(1); g._h = np.flatnonzero(k > .5 * k.max())
    jobs = [(n, t) for n in who for t in SEEN]
    with mp.get_context("fork").Pool(8) as pool: own = np.array(pool.map(moment, jobs, chunksize=20)).reshape(len(who), len(SEEN), 3)
    for n, o in zip(who, own): calm(n, np.maximum.accumulate(o + 1e-9 * np.arange(len(o))[:, None], 0))
