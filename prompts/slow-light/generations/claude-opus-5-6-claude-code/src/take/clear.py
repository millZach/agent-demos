"""How near does our eye pass to the still things: rock, slab, stones, plants, hanging threads? For a new way of the eye, next to an older one.  System Python, on the farm:
  python take/clear.py [other root with an older take/path.py, e.g. ../prev5] [--from 5 --to 21]"""
import argparse, pathlib, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np
from scipy.spatial import cKDTree
R = pathlib.Path(__file__).resolve().parent.parent; a = argparse.ArgumentParser(); a.add_argument("old", nargs="?"); a.add_argument("--from", dest="t0", type=float, default=5.0); a.add_argument("--to", dest="t1", type=float, default=21.0); a = a.parse_args()
def load(root):
    for m in ("path", "plan", "hand_arms", "world"): sys.modules.pop(m, None)
    sys.path[:0] = [str(root / "take"), str(root / "src")]; import path; m = sys.modules.pop("path"); sys.modules.pop("plan", None); sys.path[:2] = []; return m
ways = {"new": load(R)}
if a.old: ways["old"] = load((R / a.old).resolve() if not pathlib.Path(a.old).is_absolute() else pathlib.Path(a.old))
T = np.arange(a.t0, a.t1 + 1e-6, 1 / 60); E = {k: np.array([m.eye(t)[0] for t in T]) for k, m in ways.items()}; box0, box1 = np.min([e.min(0) for e in E.values()], 0) - 3, np.max([e.max(0) for e in E.values()], 0) + 3
def say(name, P, note=""):
    P = np.asarray(P, float).reshape(-1, 3); P = P[((P > box0) & (P < box1)).all(1)]
    if not len(P): return
    K = cKDTree(P); o = []
    for k, e in E.items(): d, i = K.query(e); j = d.argmin(); o.append(f"{k} {d[j]:.2f} m at {T[j]:.2f} s ({', '.join(f'{v:.2f}' for v in P[i[j]] - e[j])})")
    if min(float(q.split()[1]) for q in o) < 1.5: print(f"{name:34s} {len(P):8d} points  " + "   ".join(o) + note)
for f in sorted((R / "tex").glob("walk_*.npz")):
    try: z = np.load(f, allow_pickle=False)
    except Exception as e: print(f.name, e); continue
    for k in z.files:
        try: v = z[k]
        except Exception: continue
        if v.ndim == 2 and v.shape[1] == 3 and v.dtype.kind == "f" and len(v) > 3: say(f"{f.stem}/{k}", v)
z = np.load(R / "tex" / "plants.npz")
for k in sorted(q[:-3] for q in z.files if q.endswith("_at")):
    P = z[k + "_at"].astype(float)
    if P.ndim != 2 or P.shape[1] < 2: continue
    s = z[k + "_size"].astype(float) if k + "_size" in z.files else np.ones(len(P)); d = {}
    for n, e in E.items(): q = np.linalg.norm(P[:, None, :2] - e[None, ::6, :2], axis=2); i, j = np.unravel_index(q.argmin(), q.shape); d[n] = f"{n} {q[i, j]:.2f} m beside us at {T[::6][j]:.1f} s, size {s[i]:.2f}, eye {e[::6][j, 2] - P[i, 2]:.2f} m above its foot"
    if any(float(v.split()[1]) < 1.2 for v in d.values()): print(f"plant {k:14s} {len(P):6d}  " + "   ".join(d.values()))
