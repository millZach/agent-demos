"""Where the dust, droplets and crumbs of cabin/air.py float, so that none of them ever touches her, her hair, the wire, the bubble, the water ball or the room.   tools/b cpu cabin/specks.py   -> out/cabin/air.npz"""
import bpy, sys, os, math, time, importlib.util
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path[:0] = [os.environ["PLANCK"] + "/lead", os.environ["PLANCK"] + "/cabin"]
from world import *
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import air, water
t0_ = time.time(); s = importlib.util.spec_from_file_location("room_place", f"{ROOT}/room/place.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); _, ring, _ = giant(); o = m.dust(ring); n = len(o.data.points); P = np.empty(n * 3, np.float32); o.data.attributes["position"].data.foreach_get("vector", P); P = P.reshape(-1, 3).astype(float); R = np.empty(n, np.float32); o.data.attributes["radius"].data.foreach_get("value", R)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
load("girl"); girl = [o for o in bpy.data.objects]; load("cabin"); room = [o for o in bpy.data.objects if o not in girl]; dg = bpy.context.evaluated_depsgraph_get()
def trees(os_): return [(BVHTree.FromObject(o, dg), o.matrix_world.inverted(), o.name) for o in os_ if o.type == "MESH" and len(o.data.polygons)]
TG, TC = trees(girl), trees(room); hair = [o for o in girl if o.type == "CURVES"]; H = []
for o in hair: k = len(o.data.points); c = np.empty(k * 3, np.float32); o.data.attributes["position"].data.foreach_get("vector", c); M = np.array(o.matrix_world); H.append(c.reshape(-1, 3)[::23].astype(float) @ M[:3, :3].T + M[:3, 3])
H = np.concatenate(H); H = H[:: max(1, len(H) // 150000)]; kd = KDTree(len(H)); [kd.insert(p, i) for i, p in enumerate(H)]; kd.balance(); print("her: %d meshes, %d hair points; room: %d meshes; %.1f s" % (len(TG), len(H), len(TC), time.time() - t0_))
def crosses(T, a, b):
    d = b - a; L = d.length
    return any(t.ray_cast(M @ a, (M.to_3x3() @ d).normalized(), L * 1.02)[0] is not None for t, M, _ in T) if L > 1e-9 else False
def dist(T, p): return min((t.find_nearest(M @ p, .08)[3] or 1.) for t, M, _ in T)
TIMES = (18., 21., 23., 25., 28.4); TW = (21., 22.5, 24., 26., 28.4)
def ball_at(t): return water.C0 + water.DRIFT * (min(max(t, 21.2), 28.) - water.REST)
def free(p, k, gap_her, gap_room=0., foam=True):
    """does a speck of group k that starts at p stay clear of everything? (p, its group's middle comes from the whole group)"""
    a, b = Vector(p[0]), Vector(p[-1])
    if crosses(TC, a, b) or crosses(TG, a, b): return False
    for q in p:
        q = Vector(q)
        if q.length < BUBBLE_R + .004 + gap_her * .4 or any((q - ball_at(t)).length < .037 * 1.5 + .001 for t in (21., 24.6, 28.3)): return False
        if kd.find(q)[2] < gap_her + .004 or dist(TG, q) < gap_her: return False
        if gap_room and dist(TC, q) < gap_room: return False
    return True
g = np.random.default_rng(31); N = 8; OUT = dict(groups=N)
def sort(nm, P, r, gap, room_gap=0.):
    k = g.integers(0, N, len(P)); W = np.stack([np.concatenate([air.where(P[k == i], i, t) for i in range(N)]) for t in TIMES]); order = np.concatenate([np.flatnonzero(k == i) for i in range(N)]); ok = np.zeros(len(P), bool); ok[order] = [free(W[:, j], 0, gap, room_gap) for j in range(len(P))]; return ok, k
ok, k = sort("dust", P, R, .005); OUT.update(stay=P[~ok], stay_r=R[~ok]); P, R, k = P[ok], R[ok], k[ok]; OUT.update(dust=P, dust_r=R, dust_k=k); print("dust: %d drift, %d stay; %.1f s" % (len(P), len(OUT["stay"]), time.time() - t0_))
def pick(nm, make, want, gap, room_gap=0., rad=None, apart=0.):
    P = make(want * 6); r = rad(len(P)); ok, k = sort(nm, P, r, gap, room_gap); j = []
    for i in np.flatnonzero(ok):
        if all(np.linalg.norm(P[i] - P[q]) > apart + r[i] + r[q] for q in j): j.append(i)
        if len(j) == want: break
    OUT.update({nm: P[j], nm + "_r": r[j], nm + "_k": k[j]}); print("%s: %d, %.2f to %.2f mm thick; %.1f s" % (nm, len(j), 2e3 * r[j].min(), 2e3 * r[j].max(), time.time() - t0_))
def shell_(n):
    d = g.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; q = d * g.uniform(.062, .30, n)[:, None]; v = np.array(VIEW); s = np.maximum(q @ v, 0); q = q[(np.linalg.norm(q - s[:, None] * v, axis=1) > .025) & (q[:, 1] > -.27)]; return q
pick("near", shell_, 110, .012, .01, lambda n: g.lognormal(-9.15, .50, n).clip(4e-5, 4e-4));
BEADS = np.array([(-.1236, -.0826, -.0743, 2, 1.25), (-.1451, -.0383, -.0644, 1, .90), (-.1367, -.0424, -.0530, 1, .70), (-.1463, -.0719, -.0585, 1, 1.45), (-.2088, -.0012, -.0894, 0, 1.10), (-.1845, -.0495, -.0760, 3, .80), (-.2179, -.0087, -.0909, 7, 1.30)])          # x y z, group, radius in mm. Searched for: always in front of something dark (over a pale wall a small drop is only a dark dot), with the planet in sight, so that each has its glint
W = np.stack([np.stack([air.where(BEADS[BEADS[:, 3] == k][:, :3], int(k), t)[(BEADS[BEADS[:, 3] == k][:, :3] == b[:3]).all(1).argmax()] for b, k in zip(BEADS, BEADS[:, 3])]) for t in TIMES]); print("beads clear of everything:", [free(W[:, j], 0, .016, .010) for j in range(len(BEADS))]); OUT.update(drop=BEADS[:, :3], drop_r=BEADS[:, 4] * 1e-3, drop_k=BEADS[:, 3].astype(int))
pick("crumb", lambda n: np.stack([g.uniform(-1.24, -.72, n), g.uniform(.95, 2.35, n), g.uniform(-.04, .34, n)], 1), 34, .02, .010, lambda n: g.lognormal(-7.35, .42, n).clip(3e-4, 1.6e-3), .01)
F_ = f"{ROOT}/out/cabin/air"; np.savez(F_ + "_.npz", **OUT); os.replace(F_ + "_.npz", F_ + ".npz"); print("saved, %.1f s" % (time.time() - t0_))
