"""Compares ways of leaving seeds out in front of the robot, in numbers, from the whole crowd of the last run (meadow_burst.py keeps it).  python src/meadow_thin.py
hidden = share of the body's outline covered by seeds in front of it; cloud = area the seeds cover in the picture, in thousandths of it, by distance from the phone. "then" = as in the cache now."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow_burst as B
from multiprocessing import get_context
M = np.load(B.CACHE + "/motion.npz")["M"].astype(float); c = np.load(B.CACHE + "/camera.npz"); cam = {n: c[n].astype(float) for n in ("pos", "R")}; body = B.capsules(M); FR = (585, 594, 600, 606, 617, 628, 640); HF = .5 * 36 / 25 
def row(name, drop=None, new=False):
    s = f"{name:34s}"; t = ""
    for f in FR:
        z = np.load(f"{B.OUT if new else B.ALL}/{f:04d}.npz"); k = z["fly"]; k = k if new else k & (np.isin(z["id"], np.load(f"{B.CACHE}/burst/{f:04d}.npz")["id"]) if drop is None else ~np.isin(z["id"], drop)); p = z["p"][k].astype(float); q = (p - cam["pos"][f]) @ cam["R"][f]; d = -q[:, 2]; x = q[:, :2] / np.maximum(d, .05)[:, None]; v = (d > .15) & (np.abs(x[:, 0]) < .65) & (np.abs(x[:, 1]) < .366); a = np.pi * (.0075 / np.maximum(d, .15)) ** 2
        A, C, R = (e[f] if e.ndim > 1 else e for e in body); g = np.stack(np.meshgrid(np.linspace(-.65, .65, 651), np.linspace(-.366, .366, 367)), -1).reshape(-1, 2); far = np.concatenate([g, np.ones((len(g), 1))], 1); far[:, 2] = -1; pts = cam["pos"][f] + far * 60 @ cam["R"][f].T      # outline of the body, as points far behind it
        save = B.WIDE; B.WIDE = 0; o = pts_in(A, C, R, g, f).mean() * 1.3 * .732; on = B.in_front(p, f, *body, cam)[0]; B.WIDE = save; s += f" {f}: {100 * (1 - np.exp(-a[on].sum() / max(o, 1e-9))):4.0f} %"; e = 1000 * np.array([a[v & (d >= lo) & (d < hi)].sum() for lo, hi in ((0, 2), (2, 5), (5, 99))]) / (1.3 * .732)
        if f in (606, 617, 640): t += f"  {f}: {e[0]:5.1f} {e[1]:5.1f} {e[2]:5.1f} ({int(v.sum())})"
    print("hidden", s, "| cloud under 2 m, 2-5 m, further", t, flush=True)
def pts_in(A, C, R, g, f):
    h = np.zeros(len(g), bool)
    for a, b, r in zip((A - cam["pos"][f]) @ cam["R"][f], (C - cam["pos"][f]) @ cam["R"][f], R):
        da, db = -a[2], -b[2]
        if min(da, db) < .2: continue
        a2, b2 = a[:2] / da, b[:2] / db; e = b2 - a2; u = np.clip(((g - a2) @ e) / max(e @ e, 1e-12), 0, 1); h |= np.hypot(*(g - a2 - u[:, None] * e).T) < r / (da + (db - da) * u)
    return h
if __name__ == "__main__":
    row("nobody left out", np.zeros(0, int)); row("then")
    row("new, set aside", None, True)      # after DRY=1 python src/meadow_burst.py thin
