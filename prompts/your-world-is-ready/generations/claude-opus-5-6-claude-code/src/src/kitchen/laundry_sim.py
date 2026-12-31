"""Hangs the washing on the chair, one piece after the other: ./W -m 3 -t 4 src/kitchen/laundry_sim.py -> cache/kitchen/laundry.npz (about a minute)
shirt and sock are sewn from two panels, so sleeves are tubes and the back of the chair stands inside the shirt."""
import sys
import time

sys.path.insert(0, "/root/worlds/src")
import bpy
import numpy as np

from kitchen import kit, laundry
from kitchen.kit import *

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
kit.begin(sc)
V, F = join(laundry.chair_parts())
ch = mesh("chair", V, F)
hard = [ch, box("ground", (-2, -2, -.1), (2, 2, 0), None, 0)]
for o in hard:
    o.modifiers.new("C", "COLLISION")
    o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = .004, 18, .6


def grid(x0, x1, y0, y1, step, cut):
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    x, y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1))
    P = np.stack([x, y], -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    k = (i * (nx + 1) + j).ravel()
    F = np.stack([k, k + 1, k + nx + 2, k + nx + 1], -1)
    c = P[F].mean(1)
    F = F[cut(c[:, 0], c[:, 1])]
    u = np.unique(F)
    m = np.zeros(len(P), int)
    m[u] = np.arange(len(u))
    return P[u], m[F]


def border(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    return np.unique(u[c == 1])


def sewn(P, F, open_):
    """two panels, sewn together at the border except where it is open. index of the second panel, all faces, panel of every face"""
    b = border(F)
    b = b[~open_(P[b, 0], P[b, 1])]
    n = len(P)
    m = np.arange(n) + n
    m[b] = b
    new = np.full(2 * n, -1)
    used = np.unique(np.r_[np.arange(n), m])
    new[used] = np.arange(len(used))
    m = new[m]
    return m, np.vstack([F, m[F][:, ::-1]]), np.r_[np.zeros(len(F), int), np.ones(len(F), int)], len(used), b


def run(name, X, Fc, mass, stiff, bend, frames, friction=12):
    ob = mesh(name, X, Fc, None, True)
    m = ob.modifiers.new("CL", "CLOTH")
    s = m.settings
    s.quality, s.mass, s.time_scale = 8, mass, 1.0
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness, s.bending_damping = stiff * .4, bend, .5
    s.air_damping = 1.5
    c = m.collision_settings
    c.collision_quality, c.distance_min, c.use_self_collision, c.self_distance_min, c.self_friction = 4, .0035, True, .0028, friction
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    Y = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", Y)
    Y = Y.reshape(-1, 3)
    e.to_mesh_clear()
    bpy.data.objects.remove(ob)
    o = mesh(name + "_still", Y, Fc)                                    # the next piece falls on this one
    o.modifiers.new("C", "COLLISION")
    o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = .004, 25, .6
    print(name, len(Y), "lowest", Y[:, 2].min().round(3), "highest", Y[:, 2].max().round(3), f"{time.time() - t0:.0f} s", flush=True)
    return Y


out = {}
t0 = time.time()
rs = np.random.RandomState(4)
ONLY_SOCK = 'sock' in sys.argv                                          # the shirt stays as it is
if not ONLY_SOCK:
    # ---------------- jeans, thrown on the seat
    P, Fc = grid(-.22, .22, -.49, .49, .014, lambda x, y: (np.abs(x) > .012 + .03 * (y < .1)) & (np.abs(x) < .21 - .05 * (y < .2)) & (y < .2) | (np.abs(x) < .20) & (y >= .2))
    X = np.c_[P * .86, .10 * fbm(np.c_[P * 4.5, np.zeros(len(P))], 2, 5)]
    c, s = math.cos(.5), math.sin(.5)
    X = np.c_[X[:, 0] * c - X[:, 1] * s, (X[:, 0] * s + X[:, 1] * c) * .8 - .10, X[:, 2] + .60]
    Y = run("jeans", X, Fc, .8, 35, 4.0, 45)
    out.update(jeans_v=Y, jeans_f=Fc.astype(np.int32), jeans_uv=P.astype(np.float32), jeans_t=np.float32(.0018))
    # ---------------- shirt: u across, v down from the shoulders. The front looks away from the seat (+y), the back of the chair is inside
    BW, SL, SW, LEN = .25, .50, .1625, .60
    P, F1 = grid(-BW - SL, BW + SL, 0, LEN, .0125, lambda u, v: (np.abs(u) < BW) | (v < SW))
    m2, F2, side, n, sewed = sewn(P, F1, lambda u, v: (v < 1e-6) & (np.abs(u) < .073) | (v > LEN - 1e-6) | (np.abs(u) > BW + SL - 1e-6))
    u, v = P.T
    au = np.abs(u)
    d = np.minimum(np.where(au < BW, np.where(v > SW, BW - au, 9), 9), np.where(au > BW - .03, np.minimum(v, SW - v), v))
    d = np.where((au < .073) & (v < .10), np.maximum(d, .10), d)
    half = np.where(au < BW, .085, .040) * np.sqrt(np.clip(d / .07, 0, 1))
    half[sewed] = 0
    z = .955 - np.maximum(au - .07, 0) * .30 - v
    mid = .205 + 0 * u
    yf, yb = mid + half * .85, mid - half * 1.25
    zb = z.copy()
    low = zb < .505                                                         # the back panel lies on the seat
    yb = np.where(low, yb - (.505 - zb), yb)
    zb = np.where(low, .505 + .012 * np.sin(u * 40), zb)
    X = np.zeros((n, 3))
    X[m2] = np.c_[u, yb, zb]
    X[:len(P)] = np.c_[u, yf, z]
    X[:, 1] += .010 * fbm(X * 7, 2, 3)
    # the side seams of the lower half go down outside the seat
    hv, hf = sweep(smoothpath([(-.205, .212, .846), (-.09, .234, .888), (0, .240, .898), (.09, .234, .888), (.205, .212, .846)], 6), .030, 14)      # only while it falls: otherwise the bow of the chair slips out through the neck
    rail = mesh("rail", hv, hf)
    rail.modifiers.new("C", "COLLISION")
    rail.collision.thickness_outer, rail.collision.cloth_friction, rail.collision.damping = .003, 30, .6
    Y = run("shirt", X, F2, .25, 15, 1.1, 80)
    bpy.data.objects.remove(rail)
    uv = np.zeros((n, 2))
    uv[m2], uv[:len(P)] = np.c_[u, v], np.c_[u, v]
    out.update(shirt_v=Y, shirt_f=F2.astype(np.int32), shirt_uv=uv.astype(np.float32), shirt_t=np.float32(.0009), shirt_side=side)
    neck = np.where((v < 1e-6) & (au < .0755))[0]
    neck = neck[np.argsort(u[neck])]
    out["shirt_neck"] = np.r_[neck, m2[neck][::-1][1:-1]]                    # once round: front from right to left, back again
else:
    d = np.load(CACHE + "/laundry.npz")
    out = {k: d[k] for k in d.files}
    Y = out["shirt_v"]
    o = mesh("shirt_still", Y, out["shirt_f"])
    o.modifiers.new("C", "COLLISION")
# ---------------- a sock over the shoulder near the table
P, F1 = grid(-.040, .100, -.18, .14, .010, lambda x, y: (x < .040) | (y < -.10))
m2, F2, side, n, sewed = sewn(P, F1, lambda x, y: y > .14 - 1e-6)
h = np.full(len(P), .010)
h[sewed] = 0
o = bpy.data.objects["shirt_still"]
o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = .004, 80, .9
near = Y[np.abs(Y[:, 0] - .125) < .04]
top, ridge = near[:, 2].max(), near[near[:, 2] > near[:, 2].max() - .012][:, 1].mean()
X = np.zeros((n, 3))
for idx, sg in ((m2, -1), (np.arange(len(P)), 1)):
    X[idx] = np.c_[.105 + P[:, 0], ridge - (P[:, 1] + .040), top + .020 + sg * h]        # its middle over the ridge of the shoulder
Y2 = run("sock", X, F2, .3, 12, .35, 45, 40)
uv = np.zeros((n, 2))
uv[m2], uv[:len(P)] = P, P
out.update(sock_v=Y2, sock_f=F2.astype(np.int32), sock_uv=uv.astype(np.float32), sock_t=np.float32(.0018))
np.savez_compressed(CACHE + "/laundry.npz", **out)
