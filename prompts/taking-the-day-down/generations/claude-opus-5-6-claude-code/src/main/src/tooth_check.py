"""Does the silk lie over the tooth, and is the tooth in it? Straight down onto every part of the tooth, in refined pictures.   SHOT=race FLY=whole python tooth_check.py <film> <picture> [...]     (or: raw=<movement> <film second> ..., refined here)"""
import sys, os, json, numpy as np, warp as wp
from layout import DATA
import packed, tooth
from sheet import faces
wp.config.quiet = True; wp.init()


@wp.kernel
def down(m: wp.uint64, p: wp.array(dtype=wp.vec3), o: wp.array(dtype=float)):
    i = wp.tid(); q = p[i]; r = wp.mesh_query_ray(m, wp.vec3(q[0], q[1], q[2] + 400.), wp.vec3(0., 0., -1.), 1000.)
    if r.result: o[i] = q[2] + 400. - r.t
    else: o[i] = -1e4


V = np.load(f'{DATA}/rocks_horn.npz')['V']; V = V[V[:, 2] > 1108][::7].astype(np.float32); P = wp.array(V, dtype=wp.vec3, device='cpu'); o = wp.zeros(len(V), dtype=float, device='cpu')
f = sys.argv[1]
for k in sys.argv[2:]:
    p = f'{DATA}/film_{f}/x_{int(k):04d}.npy'; X = packed.load(p).astype(np.float32); m = np.hypot(X[..., 0] - tooth.TOP[0], X[..., 1] - tooth.TOP[1]) < 90; j, i = np.nonzero(m)
    if not len(j): print(k, 'no cloth near the tooth'); continue
    X = X[max(j.min() - 2, 0):j.max() + 3, max(i.min() - 2, 0):i.max() + 3]; g = wp.Mesh(points=wp.array(np.ascontiguousarray(X).reshape(-1, 3), dtype=wp.vec3, device='cpu'), indices=wp.array(faces(*X.shape[:2]), dtype=int, device='cpu')); wp.launch(down, len(V), [g.id, P, o], device='cpu'); z = o.numpy(); on = z > -9e3; d = (z - V[:, 2])[on]
    print(f'{int(k):4d}  {16.4 + (int(k) - 1) / 30:6.2f} s  cloth over {on.mean():4.0%} of the tooth; lowest {d.min() if len(d) else 0:6.1f} m above it, pierced in {(d < 0).mean() if len(d) else 0:4.0%}; top of the cloth within 3 m of the tooth {X[np.hypot(X[..., 0] - tooth.TOP[0], X[..., 1] - tooth.TOP[1]) < 3][:, 2].max(initial=0) - tooth.TOP[2]:6.1f} m over its top')
