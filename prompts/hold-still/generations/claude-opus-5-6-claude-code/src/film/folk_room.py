"""makes room in the row of 1913: smallest shifts (to the side, in depth) so that no horse, leg or stirrup touches a neighbour.  FOLK_NEW=1 blender -b -P src/folk_room.py -- out/n1913.blend"""
import bpy, sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, folk_1913 as F
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(a[0]) as (x, y): y.collections = ["folk_1913"]
at, X, Y, p, lens = F.frame(); f = 2560 * lens / 36; SOLID = ("horse", "breeches", "legging", "shoes", "gloves"); THIN = ("stirrup", "saddle", "gauntlet", "shirt", "rein", "bridle"); P = {}
for k in range(1, 10):
    V, Q, n, S = [], [], 0, []
    for o in bpy.data.collections[f"folk_1913_{k}"].all_objects:
        t = o.name.split(f"folk13_{k}_")[-1].split(".")[0].rstrip("0123456789")
        if o.type != "MESH" or t not in SOLID + THIN: continue
        v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); V.append(v); q = [[i + n for i in g.vertices] for g in o.data.polygons]; Q += q; S += [t in SOLID] * len(q); n += len(v)
    V = np.concatenate(V).astype(float); P[k] = V, BVHTree.FromPolygons(V.tolist(), Q), np.array(S), np.r_[V[::11]]
print("pieces ready", flush=True)
def gap(i, j, oi, oj, stop=-9.):
    """smallest distance between i and j when both are shifted; below 0 = inside"""
    g = 9.
    for a_, b_, d in ((i, j, oi - oj), (j, i, oj - oi)):
        V, T, S, W = P[a_][3], P[b_][1], P[b_][2], P[b_][0]; q = V + d; lo, hi = W.min(0) - .05, W.max(0) + .05; q = q[((q > lo) & (q < hi)).all(1)]
        for p_ in q[:: 1 if len(q) < 9000 else 2]:
            c, n, ix, e = T.find_nearest(p_, .2)
            if c is None: continue
            s = (p_ - np.array(c)) @ np.array(n); e = -e if s < 0 and S[ix] and e < .15 else e
            if e < g: g = e
            if g < stop: return g
    return g
off = {5: np.zeros(3)}
for order in ((4, 3, 2, 1), (6, 7, 8, 9)):
    for k in order:
        s = -1 if k < 5 else 1; nb = [j for j in off if abs(j - k) <= 2]; g0 = gap(k, k - s, np.zeros(3) + off[k - s] * 0, off[k - s] * 0); base = off[k - s] * [1, 1, 0]; best = None; C = []
        for dx in np.arange(-.36, .61, .04):
            for dy in np.arange(-.70, .71, .10): x_ = X * (base @ X + s * dx) + Y * dy; C.append((abs(x_ @ X) * 1.6 + .35 * abs(dy) + .5 * max(0, abs(dy) - .5), x_))
        for c, x_ in sorted(C, key=lambda z: z[0]):
            if min(gap(k, j, x_, off[j], .02) for j in nb) >= .02: best = x_; break
        if best is None: print(k, "no place found"); best = base
        off[k] = best; q = F.R[k]; D = q["d"]; x0 = (q["x"] - 1215) * 1.085 / f * D; D1 = D + best @ Y; print(f"{k}: nearest before {g0 * 100:.0f} cm, moved {best @ X:+.2f} to the right {best @ Y:+.2f} back -> x={1215 + (x0 + best @ X) / D1 * f / 1.085:.0f}, d={D1:.2f}", flush=True)
