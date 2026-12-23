"""Where every giant is in the picture (1920 x 1080), each as late as its light. Numbers and a drawing, no Blender.
  python giant/views.py [t=0,2.7,5,7,9,12] [out=views]     -> look/giant/<out>.jpg
  python giant/views.py find=bank                          every place for one that stands, judged from 0 to 9 s"""
import os, math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
import cv2
from giant import api as G
if os.environ.get("SL_TAKE"): sys.path[:0] = [str(ROOT / os.environ["SL_TAKE"] / q) for q in ("take", "src")]          # another path of the eye: SL_TAKE=take/next
import path
W, HH = 1920, 1080
def project(P, t):
    M = path.matrix(t); q = (np.asarray(P, float) - M[:3, 3]) @ M[:3, :3]; z = -q[:, 2]; ok = z > .3; z = np.where(ok, z, 1); return np.where(ok, W / 2 + W / 2 * q[:, 0] / z, -9999), np.where(ok, HH / 2 - W / 2 * q[:, 1] / z, -9999), np.where(ok, z, -1)
def hidden(P, t, n=26):
    """Is the ground in the way?"""
    E = np.asarray(path.eye(t)[0], float); s = np.linspace(.03, .97, n)[None, :, None]; Q = E + (P[:, None] - E) * s; return (G.ground(Q[..., 0], Q[..., 1]) > Q[..., 2] + .05).any(1)
class All:
    def __init__(s, names=None): s.g = {n: G.load(n, light=True, make=False) for n in names or G.cast.GIANTS}; z = G._file(G.CACHE / "body_far.npz"); s.F = z["F"]; m = [str(q) for q in z["masks"]]; k = z["mask"].astype(int); s.headneck = (k[:, m.index("head")] + k[:, m.index("neck")] + k[:, m.index("lips")] + k[:, m.index("bare")]) > 140
    def at(s, n, t):
        """World points of body and ears as seen at film time t."""
        g = s.g[n]; T = G.moments(g, t, path.eye(t)[0], "seen"); return g.shape(T), np.concatenate([g.ear(q, T) for q in "LR"]), T
def pool(): a = np.linspace(0, 2 * np.pi, 60); return np.stack([4 + 4.6 * np.cos(a), 34.6 + 4.8 * np.sin(a), 0 * a - 6.0], 1)
def picture(A, t, back=None):
    im = np.full((HH, W, 3), 235, np.uint8) if back is None else back; col = dict(hero=(40, 90, 220), under=(160, 60, 160), left=(60, 150, 60), bank=(200, 120, 20), calf=(30, 170, 220), over1=(120, 120, 120), over2=(150, 100, 60), west=(90, 60, 160)); rows = []
    x, y, z = project(pool(), t); cv2.polylines(im, [np.stack([x, y], 1).astype(np.int32)], True, (170, 120, 40), 2)
    for n in sorted(A.g, key=lambda n: -np.linalg.norm(np.array(A.g[n].mv.place[0, :2]))):
        V, E, T = A.at(n, t); P = np.concatenate([V, E]); x, y, z = project(P, t); v = z > .3; h = hidden(P[::9], t).mean(); q = A.F; x0, y0, _ = project(V, t); d = np.stack([x0, y0], 1)
        for f in q[(z[:len(V)][q] > .3).all(1)]: cv2.fillConvexPoly(im, d[f].astype(np.int32), col[n])
        inn = v & (x > 0) & (x < W) & (y > 0) & (y < HH); D = np.linalg.norm(P.mean(0) - path.eye(t)[0]); rows.append(f"  {n:6} " + (f"x {x[v].min():6.0f} to {x[v].max():6.0f}, y {y[v].min():6.0f} to {y[v].max():6.0f}" if v.any() else "behind us") + f", {D:5.1f} m away, {100 * inn.mean():3.0f} % of it in the picture, {100 * h:3.0f} % behind the ground, own time {np.median(T.cage):6.1f}")
        if inn.any(): cv2.putText(im, n, (int(np.clip(x[inn].mean(), 5, W - 90)), int(np.clip(y[inn].min() - 8, 24, HH - 5))), 0, .8, col[n], 2, cv2.LINE_AA)
    cv2.putText(im, f"{t:g} s", (20, 50), 0, 1.4, (20, 20, 20), 3, cv2.LINE_AA); return im, rows
if __name__ == "__main__":
    a = dict(t="0,2.7,5,7,9,12", out="views", find=""); a.update(x.split("=", 1) for x in sys.argv[1:]); A = All()
    if a["find"]:
        n = a["find"]; TT = np.arange(0, 9.01, .5); hero = []; g = A.g[n]; base = g.cage_at(np.zeros(len(g.cage[0]))); x0, y0, z0, h0 = g.mv.place[g.mv.when(0.0)[0]]; w = math.radians(h0); loc = (base - (x0, y0, z0)) @ np.array([[math.cos(w), math.sin(w), 0], [-math.sin(w), math.cos(w), 0], [0, 0, 1]])      # at its own time 0, in its own space: right, ahead, up
        for t in TT: V, E, _ = A.at("hero", t); x, y, z = project(np.concatenate([V[A.headneck], E]), t); hero.append(np.stack([x, y], 1)[::5])
        from scipy.spatial import cKDTree
        trees = [cKDTree(h) for h in hero]; out = []
        for h in (float(v) for v in a.get("heads", "104,-76,80,-100,125,-55").split(",")):
            c, s = math.cos(math.radians(h)), math.sin(math.radians(h)); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]).T
            for X in np.arange(4, 30, 2.0):
                for Y in np.arange(48, 80, 2.0):
                    foot = np.array([(X + r * c + f * s, Y - r * s + f * c) for r, f in ((-.8, 1.66), (.8, 1.66), (-.76, -1.64), (.76, -1.64))]); gz = np.array([G.ground(*q) for q in foot]); P = loc[::7] @ R.T + (X, Y, gz.mean()); d = []; box = None
                    for t, T in zip(TT, trees):
                        x, y, z = project(P, t); d.append(T.query(np.stack([x, y], 1))[0].min())
                        if abs(t - 2.5) < .01: box = (x.min(), x.max(), y.min(), y.max())
                    out.append((min(d), np.ptp(gz), h, X, Y, box, TT[int(np.argmin(d))]))
        good = [o for o in out if o[1] < .35 and 850 < (o[5][0] + o[5][1]) / 2 < 1080]; good.sort(key=lambda o: -o[0]); print("nearest to the hero's head and neck (points), unevenness of the ground, heading, x, y, box at 2.5 s, worst moment")
        for o in good[:40]: print(f"{o[0]:6.0f} {o[1]:5.2f}  {o[2]:5.0f}  ({o[3]:.0f}, {o[4]:.0f})  x {o[5][0]:.0f} to {o[5][1]:.0f}, y {o[5][2]:.0f} to {o[5][3]:.0f}   {o[6]:.1f} s")
        sys.exit()
    if a.get("pairs"):                                      # who comes close to whom in the picture, over time
        from scipy.spatial import cKDTree
        for t in np.arange(float(a.get("from", 0)), float(a.get("to", 14)), .5):
            Q = {}
            for n in A.g:
                V, E, _ = A.at(n, t); P = np.concatenate([V, E]); x, y, z = project(P, t); k = (z > .3) & (x > -200) & (x < W + 200) & (y > -200) & (y < HH + 200)
                if k.sum() > 40 and hidden(P[k][::25], t).mean() < .97: Q[n] = np.stack([x[k], y[k]], 1)[::2]
                if n == "hero": x, y, z = project(np.concatenate([V[A.headneck], E]), t); k = z > .3; Q["hero's head"] = np.stack([x, y], 1)[k] if k.any() else np.full((1, 2), -9e3)
            N = list(Q); o = [(cKDTree(Q[m]).query(Q[n])[0].min(), n, m) for i, n in enumerate(N) for m in N[i + 1:] if {n, m} != {"hero", "hero's head"}]; print(f"{t:5.1f} s  " + "  ".join(f"{n}-{m} {d:.0f}" for d, n, m in sorted(o) if d < (150 if "head" in n + m else 45)), flush=True)
        sys.exit()
    ims = []
    for t in (float(v) for v in a["t"].split(",")):
        f = ROOT / "look" / "design" / f"hide_s1_{t:g}.jpg"; b = cv2.imread(str(f)) if f.exists() and a.get("over") else None; im, rows = picture(A, t, b); print(f"{t:g} s"); print("\n".join(rows)); V, E, _ = A.at("hero", t); hx, hy, _ = project(np.concatenate([V[A.headneck], E]), t); H = np.stack([hx, hy], 1)[::3]
        for n in A.g:
            if n == "hero": continue
            V, E, _ = A.at(n, t); x, y, z = project(np.concatenate([V, E]), t); k = z > .3
            if k.any(): d = np.sqrt(((np.stack([x[k], y[k]], 1)[::4][:, None] - H[None]) ** 2).sum(2)).min(); print(f"     {n} comes within {d:.0f} points of the hero's head and neck") if d < 260 else None
        ims.append(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA))
    ims += [np.full_like(ims[0], 255)] * (-len(ims) % 2); cv2.imwrite(str(ROOT / "look" / "giant" / f"{a['out']}.jpg"), np.vstack([np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]), [1, 90])
