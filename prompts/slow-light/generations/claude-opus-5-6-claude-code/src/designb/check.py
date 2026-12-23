"""Numbers about the movement: feet that carry must not slide, legs must reach, nothing may jerk, and a moment must not depend on which moments were asked before.
  python designb/check.py [walk|feed ...]"""
import pathlib, sys, time, math
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "giant")]
import gait
from reacher import Reacher
R = Reacher(); b = R.rig.b; names = list(b); hills = lambda x, y: .10 * math.sin(x * .55 + 1) + .09 * math.sin(y * .43) + .05 * math.sin(x * 1.3 + y * 1.1)
WAY = gait.Way([(0, 0), (3, 12), (0, 26), (-9, 40)], hills, 1.0, 8.0)
def run(kind, T): f = dict(feed=gait.feed, graze=gait.graze, lift=gait.lift).get(kind) or (lambda R, t: gait.walk(R, t, WAY)); return [f(R, t) for t in T]
def test(kind, t0=0.0, t1=22.0, fps=40):
    [gait.feed(R, 0), gait.walk(R, 0, WAY)]; T = np.arange(t0, t1, 1 / fps); a = time.time(); Q = run(kind, T); print(f"--- {kind}: {1000 * (time.time() - a) / len(T):.1f} ms a pose; bones missing: {[n for n in names if n not in Q[0].D]}")
    for q in gait.FEET:
        k = b["foot" + q]["tail"]; tip = b["toes" + q]["tail"]; m = np.sign(k[0]); pts = [k, tip - (0, 0, .13), tip + (.2, -.15, -.13), tip + (-.2, -.15, -.13)]; W = np.array([[p.world(p.at("toes" + q, x)[None])[0] for x in pts] for p in Q]); r = np.array([p.soft["reach"][q] for p in Q]); down = np.array([p.soft["down"][q] for p in Q]); e = np.flatnonzero(np.diff(np.r_[0, down.astype(int), 0])); w = w2 = 0
        for i, j in zip(e[::2], e[1::2]):
            i2 = i + int(.24 * fps) if i or kind == "walk" else i                                  # toes are still coming down in the first quarter second
            if j - i2 > 3: d = (W[i2:j] - W[(i2 + j) // 2])[:, 1:]; d[int(len(d) * .85):, 1:] = 0        # the toe tip carries to the last; the ball beside it only while the toes lie flat
            if j - i2 > 3: w = max(w, float(np.linalg.norm(d[..., :2], axis=2).max())); w2 = max(w2, float(np.abs(d[..., 2]).max()))
        print(f"  {q}: on the ground {100 * down.mean():.0f} %, slides {100 * w:.2f} cm, rises {100 * w2:.2f} cm, reach {r.min():.3f} to {r.max():.3f}")
    P = np.array([[p.world(p.at(n, x)[None])[0] for n in names for x in (b[n]["head"], b[n]["tail"] + (0, 0, .1))] for p in Q]); v = np.diff(P, axis=0) * fps; ac = np.linalg.norm(np.diff(v, axis=0) * fps, axis=2); je = np.linalg.norm(np.diff(np.diff(v, axis=0) * fps, axis=0) * fps, axis=2); lab = [f"{n}{e}" for n in names for e in ("", "+")]
    print("  strongest pushes (m/s2):", ", ".join(f"{lab[i]} {ac[:, i].max():.1f} at {T[ac[:, i].argmax()]:.2f}" for i in np.argsort(-ac.max(0))[:9])); print("  jerk (m/s3):", ", ".join(f"{lab[i]} {je[:, i].max():.0f} at {T[je[:, i].argmax()]:.2f}" for i in np.argsort(-je.max(0))[:9]))
    sp = np.linalg.norm(v, axis=2); print(f"  slowest moment of head {sp[:, lab.index('head')].min() * 100:.1f} cm/s, chest {sp[:, lab.index('chest')].min() * 100:.1f}, tail tip {sp[:, lab.index('tail4+')].min() * 100:.1f}; neck stretched {min(p.soft['stretch'] for p in Q):.3f} to {max(p.soft['stretch'] for p in Q):.3f}")
    r = np.random.default_rng(1); t = r.uniform(-16, 30, 6); A = [np.array([p.D[n] for n in names]) for p in run(kind, t)]; gait._movers.clear(); B = [np.array([p.D[n] for n in names]) for p in run(kind, t[::-1])][::-1]; print(f"  same moment asked in another order: differs by {max(np.abs(a - c).max() for a, c in zip(A, B)):.1e}"); return Q
if __name__ == "__main__":
    for k in sys.argv[1:] or ["walk", "feed"]: test(k, *((-8.0, 6.0) if k == "lift" else (0.0, 14.0)))
