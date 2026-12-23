"""Does the skin of the giants flicker? Follows every point on the moving skin (tests/flicker.py follows places that stand still, a walking giant is left out there).
  python tests/skin.py out/prev1/B/png out/prev1/C/png --film ../prev1 [--who hero under] [--from 305 --to 426] [--jobs 6] [--sheet look/take/skin.jpg]
--film: the folder the pictures were made from, because the giants have to stand exactly as in the pictures (without it: this one). Needs 0123.png and beside it 0123.npz, as finish/run.py writes them.
flicker = up, down, up (or down, up, down) in three steps one after the other, the smallest of the three, in steps of 0..255, over blocks of 8 x 8 points of the small picture (960 wide). A shadow that slides over the skin goes up and down only once and does not count. Above 1.5 an attentive viewer sees it, above 3 everyone.
jump = this picture minus the mean of the one before and the one after: also finds a single wrong picture, but every moving shadow as well. So look at the sheet before you believe a number.
"rest" is everything that is not a giant, measured as if it stood still (plants in the wind drop out). The fluttering shadow of a small flyer on the ground counts there, about 10 steps: that is real movement.
About 2 seconds a picture and job; --step 4 takes every fourth."""
import argparse, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2
HERE = pathlib.Path(__file__).resolve().parent; B = 8; ALL = "hero under left bank calf over1 over2 west".split()
sys.path.insert(0, str(HERE)); import flicker as T
_g, G = {}, None
def giants(film):
    global G
    if G is None:
        r = pathlib.Path(film).resolve(); sys.path[:0] = [str(r), str(r / "src"), str(r / "take")]; from giant import api
        from concurrent.futures import ThreadPoolExecutor
        G = api; G._pool = ThreadPoolExecutor(2)
    return G
def stand(film, n, i, eye):
    """All points of skin and fans of one giant as the picture i shows them. The two near giants are followed on the medium body: it moves the same and is nine times faster."""
    A = giants(film); g = _g.get(n) or _g.setdefault(n, A.Giant(n, body="mid", look="a") if A.LEVEL[n][0] == "near" else A.Giant(n)); m = G.moments(g, (i - 1) / 30, eye); return np.concatenate([g.shape(m)] + [g.ear(q, m) for q in g.ears]).astype(np.float32)
def blocks(a, ok, n): H, W = a.shape[0] // B * B, a.shape[1] // B * B; return np.where(ok, a, 0)[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)) / np.maximum(n, 1)
def measure(f, P, m, move, slack):
    """f: four pictures, the second is the one the points come from. move[k]: how far each point has gone in the world by picture k."""
    S, K = [], []
    for q, d in zip(f, move):
        X = P + d; x, y, inn = T.see(q, X.astype("f4"), False); S.append(cv2.remap(q["I"], x, y, cv2.INTER_LINEAR)); K.append(m & inn & (np.linalg.norm(cv2.remap(q["pos"], x, y, cv2.INTER_NEAREST) - X, axis=-1) < .012 * np.linalg.norm(X - q["eye"], axis=-1) + .02 + slack))
    ok = cv2.erode(np.all(K, 0).astype("u1"), np.ones((3, 3), "u1")) > 0; H, W = (s // B * B for s in ok.shape); n = ok[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)); good = n > B * B * .6
    if good.sum() < 6: return None
    A = np.stack([blocks(s, ok, n) for s in S]); q = np.diff(A, axis=0); z = np.where(good & (q[0] * q[1] < 0) & (q[1] * q[2] < 0), np.abs(q).min(0), 0); e = np.where(good, np.abs(A[1] - (A[0] + A[2]) / 2), 0); w = np.array([s[ok].mean() for s in S]); wq = np.diff(w); j = np.unravel_index(np.argmax(z), z.shape); k = np.unravel_index(np.argmax(e), e.shape)
    return dict(blocks=int(good.sum()), part=float(ok.sum() / max(m.sum(), 1)), f99=float(np.percentile(z[good], 99)), worst=float(z.max()), at=(int(j[1] * B + 4), int(j[0] * B + 4)), n15=int((z > 1.5).sum()), n3=int((z > 3).sum()), jump=float(e.max()), jat=(int(k[1] * B + 4), int(k[0] * B + 4)), whole=float(np.abs(w[1] - (w[0] + w[2]) / 2)), zig=float(np.abs(wq).min() if wq[0] * wq[1] < 0 and wq[1] * wq[2] < 0 else 0))
def run(a):
    from scipy.spatial import cKDTree
    cv2.setNumThreads(1); d, F, who, film = a; out, pics, V = [], {}, {}
    for i in F:
        for old in [k for k in pics if k < i - 1]: del pics[old]
        for old in [k for k in V if k[1] < i - 1]: del V[old]
        for k in range(i - 1, i + 3):
            if k not in pics: pics[k] = T.load(d, k)
        f = [pics[k] for k in range(i - 1, i + 3)]
        if any(q is None for q in f): continue
        c = f[1]; P = c["pos"]; seen = ~c["sky"]; dist = np.linalg.norm(P - c["eye"], axis=-1); any_ = np.zeros_like(seen)
        for n in [n for n in who if n != "rest"]:
            for k in range(i - 1, i + 3):
                if (n, k) not in V: V[n, k] = stand(film, n, k, pics[k]["eye"])
            v = V[n, i]; _, _, ok = T.see(c, v, False)
            if ok.sum() < 50: continue
            lo, hi = v.min(0) - .1, v.max(0) + .1; box = seen & ((P > lo) & (P < hi)).all(-1)
            if box.sum() < 60: continue
            r = np.flatnonzero(ok); tree = cKDTree(v[r]); gap = float(np.median(tree.query(v[r[::max(1, len(r) // 500)]], k=2)[0][:, 1])); D, J = np.full(seen.shape, 99.0), np.zeros(seen.shape, int); D[box], J[box] = tree.query(P[box]); J = r[J]; on = box & (D < 1.6 * gap + .004 * dist); any_ |= box & (D < .3)
            q = measure(f, P, on, [V[n, k][J] - v[J] for k in range(i - 1, i + 3)], 1.6 * gap)
            if q:
                x, y = q["at"]; p = P[y, x]; w = J[y, x]; q["way"] = [tuple(float(s[0, 0]) for s in T.see(g, (p + V[n, k][w] - v[w])[None, None].astype("f4"), False)[:2]) for g, k in zip(f, range(i - 1, i + 3))]; out.append((n, str(d), i, q))
        if "rest" in who:
            q = measure(f, P, seen & ~any_, [np.zeros(3, "f4")] * 4, 0)
            if q: x, y = q["at"]; q["way"] = [tuple(float(s[0, 0]) for s in T.see(g, P[y, x][None, None], False)[:2]) for g in f]; out.append(("rest", str(d), i, q))
    return out
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("dirs", nargs="+"); a.add_argument("--film", default=str(HERE.parent)); a.add_argument("--who", nargs="*", default=[*ALL, "rest"]); a.add_argument("--from", dest="a", type=int, default=1); a.add_argument("--to", type=int, default=750); a.add_argument("--step", type=int, default=1); a.add_argument("--jobs", type=int, default=6); a.add_argument("--sheet"); a = a.parse_args(); jobs = []
    for d in map(pathlib.Path, a.dirs):
        F = sorted(int(q.stem) for q in d.glob("[0-9]*.npz") if a.a <= int(q.stem) <= a.to); has = set(F); F = [i for i in F[::a.step] if {i - 1, i, i + 1, i + 2} <= has]; jobs += [(d, F[k:k + 12], a.who, a.film) for k in range(0, len(F), 12)]
    if not jobs: sys.exit("no four pictures in a row to compare")
    with ProcessPoolExecutor(a.jobs) as ex: R = [r for q in ex.map(run, jobs) for r in q]
    print(f"{len({(r[1], r[2]) for r in R})} pictures compared with their neighbours\n{'':6s} pictures  blocks   99 of 100 below   worst flicker           pictures with blocks above 1.5 / 3    whole animal: flicker, jump")
    for n in a.who:
        r = [q for q in R if q[0] == n]
        if not r: print(f"{n:6s} not in these pictures, or too small to follow"); continue
        w = max(r, key=lambda q: q[3]["worst"]); print(f"{n:6s} {len(r):5d} {np.median([q[3]['blocks'] for q in r]):9.0f} {np.median([q[3]['f99'] for q in r]):12.2f} {w[3]['worst']:15.2f} (picture {w[2]}) {sum(q[3]['n15'] > 0 for q in r):12d} / {sum(q[3]['n3'] > 0 for q in r):d} {max(q[3]['zig'] for q in r):28.2f}, {max(q[3]['whole'] for q in r):.2f}")
    bad = []
    for r in sorted(R, key=lambda r: -r[3]["worst"]):                       # the same place in neighbouring pictures only once
        if all(r[0] != b[0] or abs(r[2] - b[2]) > 6 for b in bad): bad.append(r)
        if len(bad) == 14: break
    print("worst places (giant, picture, flicker, column and row of the 1920 picture):"); [print(f"  {r[0]:6s} {r[2]:4d}  {r[3]['worst']:5.2f}  {2 * r[3]['at'][0]:5d} {2 * r[3]['at'][1]:4d}   {r[3]['n15']} blocks above 1.5") for r in bad]
    if a.sheet:
        rows = []
        for r in bad[:8]:
            t = []
            for k, (x, y) in zip(range(r[2] - 1, r[2] + 3), r[3]["way"]): p = cv2.imread(str(pathlib.Path(r[1]) / f"{k:04d}.png")); s = p.shape[1] / 960; X, Y = int(np.clip(x * s, 120, p.shape[1] - 120)), int(np.clip(y * s, 70, p.shape[0] - 70)); q = cv2.resize(p[Y - 70:Y + 70, X - 120:X + 120], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); cv2.rectangle(q, (222, 122), (258, 158), (255, 255, 0), 1); t.append(q)
            cv2.putText(t[0], f"{r[0]} {r[2]}  {r[3]['worst']:.1f}", (8, 24), 0, .65, (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.hstack(t))
        pathlib.Path(a.sheet).parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(a.sheet, np.vstack(rows), [1, 90])
