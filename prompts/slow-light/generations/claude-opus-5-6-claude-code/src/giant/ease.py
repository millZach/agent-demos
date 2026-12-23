"""Does anything start or stop like a knee jerk?   python giant/ease.py hero,under 0-14 [top=16] [limit=4] [out=ease]      (farm, processor only)
For every film picture the parts as our eye sees them, each at the own time its light left it: the turn of the head, the neck (where the head sits, and its middle), the ears against the head, how wide the fans are spread, the jaw, chest, loins and the four feet.
A push = a stretch in which the speed changes one way. For each: speed before and after, how long the change takes, the pull at the end of the part in m/s2 (9.8 = a falling stone; a calm heavy body stays under about 3), and how much its speed in the picture changes, in points per picture.
Prints one line of summary per part and the hardest pushes that are inside the picture; keeps the curves in giant/cache/<out>.npz."""
import os, pathlib, sys
for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[k] = "1"
import numpy as np, multiprocessing as mp
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
from giant import api as G, views as V
if os.environ.get("SL_TAKE"): sys.path[:0] = [str(ROOT / os.environ["SL_TAKE"] / q) for q in ("take", "src")]          # another path of the eye: SL_TAKE=take/next
import path
FPS = 30; KIND = "shadow" if "kind=shadow" in sys.argv else "seen"          # kind=shadow: what the shadow on the ground shows; the pull is that of the animal, the points in the picture are those of its shadow
def log(R):
    """Turn of each 3 x 3 as axis x angle, radians."""
    c = np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1); a = np.arccos(c); v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1); s = 2 * np.sin(a); return v * np.where(np.abs(s) > 1e-7, a / np.where(np.abs(s) > 1e-7, s, 1), .5)[..., None]
def times(job):
    g, f = GG[job[0]], job[1]; t = (f - 1) / FPS; T = G.moments(g, t, np.asarray(path.eye(t)[0], float), KIND); return [float((T.cage[r] * k).sum()) for r, k in g._at] + [float(np.mean(g.near(g.ears[q]["V"][::7], T))) for q in "LR"]
def watch(n, F, pool):
    """Speeds of every part of one animal between the pictures F: dict name -> (speed vectors, lever in metres, places, kind)."""
    g = GG[n]; names = g.bones; own = np.array(pool.map(times, [(n, f) for f in F], chunksize=8)); H = g._names + ["earL", "earR"]; tau = {b: own[:, i] for i, b in enumerate(H)}
    def frame(b, te):
        i, f = g.mv.when(te); A = g.mv.M.reshape(g.mv.T, g.mv.n, 12)[:, names.index(b)]; m = (A[i] * (1 - f)[:, None] + A[i + 1] * f[:, None]).reshape(-1, 3, 4).astype(float); u, s, v = np.linalg.svd(m[:, :, :3]); return m, u @ v
    m, R = {}, {}
    for b in H: m[b], R[b] = frame(b, tau[b])
    P = lambda b: np.einsum("tij,j->ti", m[b][:, :, :3], g._mid0[b]) + m[b][:, :, 3]; lin = lambda b: np.diff(P(b), axis=0) * FPS; turn = lambda Q: log(Q[1:] @ np.swapaxes(Q[:-1], 1, 2)) * FPS; rel = lambda b: np.swapaxes(R["head"], 1, 2) @ R[b]; k = g.size; out = {}
    out["head turns"] = turn(R["head"]), g._long["head"] * k, P("head"), "deg"; out["neck, top"] = lin("neck8"), 1, P("neck8"), "m"; out["neck, middle"] = lin("neck4"), 1, P("neck4"), "m"; out["jaw"] = turn(rel("jaw")), g._long["jaw"] * k, P("jaw"), "deg"
    for q in "LR":
        e = g.ears[q]; out[f"ear {q} turns"] = turn(rel("ear" + q)), float(e["l"].max()) * k, np.einsum("tij,j->ti", m["ear" + q][:, :, :3], e["V"].mean(0)) + m["ear" + q][:, :, 3], "deg"
        i, f = g.mv.when(tau["ear" + q]); d = np.asarray(g.mv.drive("fan" + q, i, f), float) * np.ones(len(F)); w = np.abs(e["an"] - np.radians(24)); far = float(w.max()) * .62; out[f"fan {q} opens"] = np.column_stack([-np.diff(d) * far * FPS, 0 * d[1:], 0 * d[1:]]), float(e["l"][w.argmax()]) * k, out[f"ear {q} turns"][2], "deg"
    out["chest"] = lin("chest"), 1, P("chest"), "m"; out["loins"] = lin("loin"), 1, P("loin"), "m"
    for q in ("FL", "FR", "HL", "HR"): out["foot " + q] = lin("foot" + q), 1, P("foot" + q), "m"
    return out, tau
def pushes(v, floor):
    """Stretches in which the speed vector v changes one way: (first, last, hardest, change)."""
    a = np.diff(v, axis=0) * FPS; b = np.pad(a, ((1, 1), (0, 0)), mode="edge"); a = (b[:-2] + 2 * b[1:-1] + b[2:]) / 4; s = np.linalg.norm(a, axis=1); used = np.zeros(len(s), bool); out = []
    for i in np.argsort(-s):
        if s[i] < floor: break
        if used[i]: continue
        d = a[i] / s[i]; p = a @ d; i0 = i1 = i
        while i0 > 0 and p[i0 - 1] > .25 * s[i] and not used[i0 - 1]: i0 -= 1
        while i1 < len(s) - 1 and p[i1 + 1] > .25 * s[i] and not used[i1 + 1]: i1 += 1
        used[i0:i1 + 1] = True; out.append((i0, i1, i, s[i]))
    return out
if __name__ == "__main__":
    who, span = sys.argv[1].split(","), sys.argv[2]; a = dict(top="16", limit="4", out="ease", part="", by="pull"); a.update(x.split("=", 1) for x in sys.argv[3:]); t0, t1 = (float(q) for q in span.split("-")); F = list(range(int(round(t0 * FPS)) + 1, int(round(t1 * FPS)) + 3)); GG = {n: G.load(n, light=True, make=False) for n in who}; keep = {}
    for n, g in GG.items():
        X, W, w = g.cage; g._names = ["loin", "chest"] + [f"neck{i}" for i in range(1, 9)] + ["head", "jaw", "footFL", "footFR", "footHL", "footHR"]; g._at = []; g._mid0 = {}; g._long = {}
        for b in g._names:
            k = (w * (W == g.bones.index(b))).sum(1); r = np.flatnonzero(k > .5 * k.max()); q = k[r] / k[r].sum(); g._at.append((r, q)); g._mid0[b] = q @ X[r]; g._long[b] = float(np.linalg.norm(X[r] - g.b["poll"], axis=1).max())
    with mp.get_context("fork").Pool(8) as pool: every = {n: watch(n, F, pool) for n in who}
    rows = []; E = np.array([path.eye((f - 1) / FPS)[0] for f in F], float)
    for n, (out, tau) in every.items():
        print(f"\n{n}: part, fastest, hardest pull at its end, pushes over {a['limit']} m/s2 (inside the picture)")
        for k, (v, L, P, kind) in out.items():
            if KIND == "shadow": from giant.try_smooth import L as SUN; d = np.asarray(SUN, float); P = P + d * ((-5.9 - P[:, 2:3]) / d[2])
            u = np.degrees(v) if kind == "deg" else v; s = np.linalg.norm(u, axis=1); see = np.array([[q[0] for q in V.project(P[i][None], (F[i] - 1) / FPS)] for i in range(len(F))]); inn = (see[:, 2] > .3) & (see[:, 0] > -60) & (see[:, 0] < 1980) & (see[:, 1] > -60) & (see[:, 1] < 1140); keep[f"{n} {k}"] = u; keep[f"{n} {k} in"] = inn; D = np.linalg.norm(P - E, axis=1); c = 0; hard = 0
            for i0, i1, i, m in pushes(v, .4 / L):
                j = min(i + 1, len(F) - 1); vis = inn[max(i0, 0):i1 + 3].mean() > .5; hard = max(hard, m * L if vis else 0); c += vis and m * L > float(a["limit"])
                if vis: rows.append((m * L, n, k, F[i + 1], F[i0 + 1], F[i1 + 1], s[i0], s[min(i1 + 1, len(s) - 1)], (i1 - i0 + 1) / FPS, np.linalg.norm(v[min(i1 + 1, len(v) - 1)] - v[i0]) * L * 960 / D[j] / FPS, kind, tau.get({"head turns": "head", "neck, top": "neck8", "neck, middle": "neck4"}.get(k, ("ear" + k.split()[1]) if k[:3] in ("ear", "fan") else "foot" + k[5:] if k[:4] == "foot" else {"loins": "loin"}.get(k, k)), tau["head"])[j], see[j], float(np.gradient(tau["chest"])[max(j - 3, 0):j + 4].mean() * FPS)))
            print(f"  {k:13} {s[inn[1:]].max() if inn[1:].any() else 0:6.1f} {'deg/s' if kind == 'deg' else 'm/s  '}  {hard:5.1f} m/s2  {int(c):3d}")
    rows.sort(key=lambda r: -r[0]); print("\nhardest inside the picture: pull m/s2 | who, part | second, pictures | speed before > after, in how long | change in the picture, points per picture | own time, its pace | place")
    rows = [r for r in rows if r[9] > .5 and any(q in r[2] for q in a["part"].split(","))][:int(a["top"])]
    if a["by"] == "time": rows.sort(key=lambda r: (r[1], r[3]))
    for r in rows: print(f"{r[0]:5.1f} | {r[1]:5} {r[2]:12} | {(r[3] - 1) / FPS:5.2f} s, {r[4]}-{r[5]} | {r[6]:6.1f} > {r[7]:6.1f} {'deg/s' if r[10] == 'deg' else 'm/s'} in {r[8]:.2f} s | {r[9]:5.1f} | {r[11]:6.2f} x{r[13]:4.2f} | {r[12][0]:.0f},{r[12][1]:.0f}")
    np.savez_compressed(G.CACHE / f"{a['out']}.npz", F=np.array(F), **{k.replace(" ", "_").replace(",", ""): v for k, v in keep.items()})
