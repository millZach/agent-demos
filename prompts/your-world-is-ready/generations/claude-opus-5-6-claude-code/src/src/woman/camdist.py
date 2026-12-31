"""nearest distance from the camera to her hair, shoulder and hood, every tenth of a second:  ./W -p -m 1 -t 1 src/woman/camdist.py"""
import sys, os
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.spatial import cKDTree
from common import film
from woman import env
def pts(k):
    o = {}
    h = f"{env.CACHE}/hoodie_{k}.npz"
    if os.path.exists(h): o["hoodie"] = np.load(h)["v"][::3]
    p = f"{env.CACHE}/head_{k}.npz"
    if os.path.exists(p): o["head"] = np.load(p)["v"][::3]
    p = f"{env.CACHE}/hair_{k}.npz"
    if os.path.exists(p):
        d = np.load(p); o["hair"] = np.concatenate([d[n].reshape(-1, 3)[::7] for n in d.files if d[n].ndim == 3 and d[n].shape[-1] == 3 and n in ("scalp", "knot", "curls", "stray", "baby")])
    return o
from woman import scene_key
C = {}
for t in np.arange(5, 10.01, .1):
    k = scene_key.key(t)
    if k not in C: C[k] = {n: cKDTree(q) for n, q in pts(k).items()}
    p, l, _ = film.cam("kitchen", t); f = (l - p) / np.linalg.norm(l - p); s = []
    for n, tr in C[k].items():
        d, i = tr.query(p); q = tr.data[i] - p; s.append(f"{n} {d * 100:5.1f} cm ({"ahead" if q @ f > 0 else "behind"})")
    print(f"{t:5.2f} {k:5s} cam {np.round(p, 3)}  " + "  ".join(s))
