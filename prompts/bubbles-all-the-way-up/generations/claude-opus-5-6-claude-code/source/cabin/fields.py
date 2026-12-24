"""How the soft things of the cabin can bend, worked out once for cabin/life.py.   tools/b cpu cabin/fields.py   -> out/cabin/life.npz

Every key is "object|signal" and holds how far each point of the object goes when that signal is 1 (metres). The signals themselves are made in life.py.
The bed (blanket, fringe, pillow, sleeping bag, flap, straps, buckles, rabbit) moves by ONE field of space, which dies away towards wall and shelf: what did not touch before cannot touch now."""
import bpy, sys, os, math, time
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path[:0] = [os.environ["PLANCK"] + "/lead", os.environ["PLANCK"] + "/cabin"]
from world import *
import numpy as np
from mathutils.bvhtree import BVHTree
from shapes import on, aim, turn, X0, X1, Y1
TAU = 2 * math.pi; t0_ = time.time(); load("cabin"); O = bpy.data.objects; OUT = {}
step = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def co(o): n = len(o.data.vertices); c = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", c); M = np.array(o.matrix_world); return c.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
def parts(o):
    """which loose part each point belongs to (number of its first point)"""
    n = len(o.data.vertices); e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); lab = np.arange(n)
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all(): return lab
        lab = new
def give(o, sig, D):
    if np.abs(D).max() > 1e-6: OUT[f"{o.name}|{sig}"] = D.astype(np.float32)
def loose(o, sel):
    """parts of o whose middle passes sel -> mask of points"""
    c, l = co(o), parts(o); u, i = np.unique(l, return_inverse=True); k = np.bincount(i); mid = np.stack([np.bincount(i, c[:, a]) / k for a in range(3)], 1); return sel(mid, k)[i]

# ------------------------------------------------------------------ the bed
bed = ["blanket", "soft.fringe", "pillow", "sleeping bag", "bag flap", "bag flap lining"] + [o.name for o in O if o.name.startswith("toy.")]; near = lambda m, k: (m[:, 0] < -.85) & (m[:, 0] > X0 + .050) & (m[:, 1] > 1.2) & (m[:, 1] < 2.9) & (m[:, 2] < -.02) & (m[:, 2] > -.85)
mixed = {n: loose(O[n], near) for n in ("soft.strap olive", "fittings.worn steel", "fittings.steel")}; print("buckles, straps:", {k: int(v.sum()) for k, v in mixed.items()})
V, F, n = [], [], 0
for o in O:
    if o.type != "MESH" or o.name in bed or o.name in ("bulb",) or o.name.startswith(("pencil", "crumpled", "drifting")): continue
    c = co(o); ok = (c[:, 0] < -.70) & (c[:, 1] > .1) & (c[:, 1] < 3.05) & (c[:, 2] > -1.1) & (c[:, 2] < .45)
    if o.name in mixed: ok &= ~mixed[o.name]
    if not ok.any(): continue
    me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); t = t[ok[t].any(1)]; V.append(c); F.append(t + n); n += len(c)
V, F = np.concatenate(V), np.concatenate(F); u, i = np.unique(F, return_inverse=True); wall = BVHTree.FromPolygons(V[u].tolist(), i.reshape(-1, 3).tolist(), all_triangles=True); print("still things round the bed: %d triangles, %.1f s" % (len(F), time.time() - t0_))
away = lambda P: np.array([wall.find_nearest(p)[3] for p in P])
def breath(P):
    """the field: two slow waves running along the bed, more where the blanket hangs free. (4, n, 3) + the hanging end"""
    y, z = P[:, 1], P[:, 2]; m = step(away(P), .003, .075)[:, None]; a = TAU / 1.10 * y + .3; b = TAU / .78 * (.50 * y + .87 * z) + 1.; d1, d2 = np.array([.0052, .0004, .0014]), np.array([.0036, .0012, -.0009]); w = (step(1.30 - y, 0, .95) ** 1.2)[:, None]
    return [("bed1", m * np.sin(a)[:, None] * d1), ("bed2", m * np.cos(a)[:, None] * d1), ("bed3", m * np.sin(b)[:, None] * d2), ("bed4", m * np.cos(b)[:, None] * d2), ("hang", m * w * np.array([.016, -.003, .007]))]
for n in bed:
    for s, D in breath(co(O[n])): give(O[n], s, D)
for n, k in mixed.items():
    c = co(O[n])
    for s, D in breath(c[k]): E = np.zeros_like(c); E[k] = D; give(O[n], s, E)
# the loose ends of the straps swing on their own: 26 sections of 12 points, the first one at the buckle
o = O["soft.strap olive"]; c, l = co(o), parts(o); tails = [q for q in np.unique(l[mixed[o.name]]) if 300 <= (l == q).sum() <= 330]; print("loose strap ends:", len(tails), [int((l == q).sum()) for q in np.unique(l[mixed[o.name]])])
for i, q in enumerate(tails):
    k = np.flatnonzero(l == q); u = np.clip((k - k[0]) // 12, 0, 25) / 25.; w = (u ** 1.7)[:, None]; E = np.zeros_like(c); E[k] = w * np.array([.0060, .0012, .0018]); give(o, f"tail{i % 4}", E + (OUT.get(f"{o.name}|tail{i % 4}", 0))); E = np.zeros_like(c); E[k] = w * np.array([.0010, .0052, .0014]) * (1 if i % 2 else -1); give(o, f"tail{(i + 2) % 4}", E + (OUT.get(f"{o.name}|tail{(i + 2) % 4}", 0)))
# the rabbit is held by the strap across its belly: head and ears nod, the strap stays where it is
TM = aim((X0 + .228, 1.575, -.165), (.30, -.25, 1)) @ turn("z", 212); inv = np.linalg.inv(TM); R3 = TM[:3, :3]
for n in bed:
    if not n.startswith("toy."): continue
    P = co(O[n]) @ inv[:3, :3].T + inv[:3, 3]; h = step(P[:, 2], .082, .150)[:, None]; e = np.clip((P[:, 2] - .176) / .095, 0, 1.2)[:, None] ** 1.35; q = P - (0, 0, .105)
    give(O[n], "nod", math.radians(2.0) * h * np.cross((1, 0, 0), q) @ R3.T); give(O[n], "tilt", math.radians(1.7) * h * np.cross((0, 1, .5), q) @ R3.T)
    for s, side in (("ear1", P[:, 0] < 0), ("ear2", P[:, 0] >= 0)): give(O[n], s, (e * side[:, None] * np.array([.0018, .0062, .0])) @ R3.T)

# ------------------------------------------------------------------ the plant: every leaf turns about the foot of its own stalk, the vines sway
PP = np.array([.90, 2.86, -.66]); grow = np.array([-.34, -1., .30]); grow /= np.linalg.norm(grow); NL = [22, 19, 16, 14, 13, 11, 9, 7, 6, 5, 12, 17]; lo, so = O["fittings.leaf"], O["fittings.stem"]; L, S = co(lo), co(so); assert len(L) == 198 * sum(NL) and len(S) == 632 * 12 + 50 * sum(NL); g = np.random.default_rng(3); K = 9; DL, DS = np.zeros((K,) + L.shape), np.zeros((K,) + S.shape); at = 0; i = 0; hang = []
for v, m in enumerate(NL):
    at += 632
    for _ in range(m):
        k = np.arange(at, at + 50); at += 50; j = np.arange(i * 198, (i + 1) * 198); i += 1; foot = S[k[:6]].mean(0); root = L[j[5]]; tip = L[j[-6]]; hang.append(np.linalg.norm(root - S[k[42:48]].mean(0))); y = tip - foot; ln = np.linalg.norm(y); y /= ln; a1 = np.cross(y, g.normal(size=3)); a1 /= np.linalg.norm(a1); a2 = np.cross(y, a1); mid = L[j].reshape(18, 11, 3); ax = mid[-4, 5] - mid[0, 5]; ax /= np.linalg.norm(ax); u = np.clip(np.repeat(np.arange(8), 6) / 7., 0, 1); u = np.append(u, [0., 1.])[:, None]; soft = g.uniform(.75, 1.35)
        for q, w1, w2, w3 in zip(g.choice(K, 4, replace=False), (1., .75, .5, .35), (.4, .8, .5, .5), (.6, 1., .8, .4)):
            r = np.array([w1, w2]) * g.choice([-1, 1], 2) * soft * math.radians(1.45); ax_ = a1 * r[0] + a2 * r[1]; DL[q][j] += np.cross(ax_, L[j] - foot) + math.radians(2.6) * w3 * soft * g.choice([-1, 1]) * np.cross(ax, L[j] - root) * np.repeat(np.linspace(.15, 1, 18), 11)[:, None]; DS[q][k] += u * np.cross(ax_, S[k] - foot)
print("leaves: %d, root to stalk at most %.2f mm" % (i, 1e3 * max(hang)))
for q in range(K): give(lo, f"leaf{q}", DL[q]); give(so, f"leaf{q}", DS[q])
for o, P in ((lo, L), (so, S)):
    r = np.linalg.norm(P - PP, axis=1); w = (step(r, .06, 1.5) ** 1.1)[:, None]; [give(o, s, w * np.array(d)) for s, d in (("vine1", (.012, .0, .003)), ("vine2", (.0, .003, .012)), ("vine3", (.003, .009, -.003)))]

# ------------------------------------------------------------------ the drawings: the corner without tape lifts, the sheet bellies out a little
SHEETS = {1: (.297, .21, 1.13, .50, 3, (1, 1), .9), 2: (.21, .297, 1.46, .36, -4, (0, 0), .15), 3: (.297, .21, 1.80, .60, 2, (1, 0), .7), 4: (.297, .21, 1.86, .27, -3, (0, 1), .5), 5: (.21, .297, 2.16, .46, 5, (1, 0), .6), 6: (.18, .15, 1.17, .24, -7, (1, 1), .7), 7: (.297, .21, 2.61, .655, 4, (0, 1), .35)}
for k, (w, h, a, b, deg, (cx, cy), c) in SHEETS.items():
    o = O[f"drawing {k}"]; m = on("L", a, b, .0012, deg); u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 34), indexing="ij"); x, y = (u - .5) * w, (v - .5) * h; s = np.maximum(0, .085 - (np.abs((cx - .5) * w - x) + np.abs((cy - .5) * h - y)) * .72); D = np.stack([-np.sign(cx - .5) * s ** 2 * 3, -np.sign(cy - .5) * s ** 2 * 3, s ** 2 * 130 * .085], -1).reshape(-1, 3); z = ((co(o) - m[:3, 3]) @ m[:3, :3])[:884, 2]; far = np.argmax(z * (np.abs(D[:, 2]) > 1e-4)); assert len(o.data.vertices) == 1768
    print("drawing %d: free corner stands %.1f mm off the wall, expected %.1f" % (k, 1e3 * z[far], 1e3 * c * D[:, 2].max())); lift = np.concatenate([D, D]) @ m[:3, :3].T; give(o, "lift", lift * (.016 / np.linalg.norm(lift, axis=1).max())); B = np.zeros_like(D); B[:, 2] = (.0032 * np.sin(np.pi * u) * np.sin(np.pi * v) * (1 + .5 * (u - .5) * (1 if cx else -1) + .5 * (v - .5) * (1 if cy else -1))).ravel(); give(o, "belly", np.concatenate([B, B]) @ m[:3, :3].T)
    OUT[f"rest|{k}"] = np.array([c * D[:, 2].max() / .016 * .016])

# ------------------------------------------------------------------ the sock bends a little at its heel
for o in O:
    if o.name.startswith("drifting"): n = len(o.data.vertices); c = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3).astype(float); w = np.clip(-(c[:, 2] - .02) / .09, 0, 1.5)[:, None] ** 1.5; give(o, "sock", w * np.array([.0055, .0022, .0])); up = np.clip((c[:, 2] - .02) / .08, 0, 1.5)[:, None] ** 1.5; give(o, "cuff", up * np.array([-.003, .004, .0]))
F_ = f"{ROOT}/out/cabin/life"; np.savez(F_ + "_.npz", **OUT); os.replace(F_ + "_.npz", F_ + ".npz"); print("%d fields, %.1f MB, %.1f s" % (len(OUT), sum(v.nbytes for v in OUT.values()) / 1e6, time.time() - t0_))
