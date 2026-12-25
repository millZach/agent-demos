"""is the new foil fit for the moving film? blender -b --factory-startup -P src/trunk_foilup.py      seconds to build at several heights, points under the soil, points in the bark, triangle count, memory. No card."""
import sys, os, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import trunk_foil2 as T, ground, resource
T.FILM = os.path.abspath("out/foil_fin.npz"); D = np.load(T.FILM); last = None
for u, s in ((0., .5), (0., 1.), (.25, 1.), (.5, 1.), (.52, 1.), (.75, 1.), (.98, 1.), (1., 1.)):
    t = time.time(); o = T.film(u, s); n = len(o.data.vertices); X = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); g = X[:, 2] - ground.height(X[:, 0], X[:, 1]); r = np.hypot(X[:, 0], X[:, 1]); step = "" if last is None else f"step to the one before: middle {np.median(np.linalg.norm(X - last, axis=1)):.3f} largest {np.linalg.norm(X - last, axis=1).max():.3f} m"; last = X
    print(f"UP {u} spread {s}: {time.time() - t:.1f} s, height {g.min():.3f} to {g.max():.2f} m, radius {r.min():.2f} to {r.max():.2f}, finite {np.isfinite(X).all()}, {step}", flush=True)
print("memory GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2))
