"""Does any plant float or sink?  python plants/check_ground.py [tex/plants.npz]     measures the foot of every plant against the very triangle of land that is drawn under it. System Python, no Blender.
Positive gaps: the foot is above the ground. Every plant is meant to stand a little in the ground."""
import sys, pathlib, time, numpy as np
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); t0 = time.time(); P = np.load(ROOT / (sys.argv[1] if len(sys.argv) > 1 else "tex/plants.npz")); from plants.drawn import Drawn; D = Drawn(); print(f"meshes read, {time.time() - t0:.0f} s", flush=True)
for lo, hi in ((0, 75), (75, 1e9)):
    print(f"--- plants {'within' if lo == 0 else 'beyond'} 75 m")
    for kind in ("knee", "tall", "clencher", "trembler", "tuner", "jack", "scribe", "horn", "litter"):
        a = P[kind + "_at"].astype(float); r = np.hypot(a[:, 0], a[:, 1]); m = (r >= lo) & (r < hi) & (np.hypot(a[:, 0] - 4, a[:, 1] - 35) > 7.75); a, r = a[m], r[m]
        if not len(a): continue
        z, on = D(a[:, 0], a[:, 1], True); ok = z > -1e8; gap = a[ok, 2] - z[ok]; size = P[kind + "_size"][m][ok]; i, j = np.argmax(gap), np.argmin(gap); q = a[ok]
        print(f"{kind:9} {len(a):6}  on no ground {int((~ok).sum()):3}   highest foot {gap[i]:+.3f} m at {np.round(q[i], 1)}   deepest {gap[j]:+.3f} m at {np.round(q[j], 1)} (size {size[j]:.2f})   half of them at {np.median(gap):+.3f}   above ground by more than 2 cm: {int((gap > .02).sum())}   deeper than 15 cm: {int((gap < -.15).sum())}")
z = np.load(ROOT / "tex" / "mesh_water_1.npz"); import shapely
polys = [shapely.make_valid(shapely.Polygon(np.concatenate([z[k][:, 0, :2], z[k][::-1, -1, :2]]))) for k in z.files if k[:5] == "river" and k != "rivers"]; c = np.concatenate([z[k].reshape(-1, 3) for k in z.files if k[:5] == "river" and k != "rivers"]); T = cKDTree(c[:, :2]); F = cKDTree(np.concatenate([z[k] for k in z.files if k[:5] == "sheet" and z[k].ndim == 2])[:, :2]); wet = {}
for kind in ("knee", "tall", "clencher", "litter", "tuner", "jack", "trembler", "scribe", "horn"): a = P[kind + "_at"]; inside = np.any([shapely.contains_xy(p, a[:, 0], a[:, 1]) for p in polys], 0); d, j = T.query(a[:, :2]); wet[kind] = (int((inside & (a[:, 2] < c[j, 2] - .02)).sum()), int((F.query(a[:, :2])[0] < 1.5).sum()))
print("in the river, within 1.5 m of a fall:", wet, f"{time.time() - t0:.0f} s")
