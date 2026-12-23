"""shutter.py -- <part> <a> <b> [step] [film]      processor only, no card:  blender -b --factory-startup -t 6 -P lead/shutter.py -- space 1776 2241 5
With "film" at the end the numbers are FILM frames: the shutter opens exactly as in the film, between the part's own frames where the film walks slowly.
What changes inside the open shutter (-.25 to +.25 of a frame) in a way that Blender's blur cannot follow:
  number changes      points or vertices come and go while the shutter is open (no blur then, and the danger of the next one)
  WRONG PAIRS         the same number, but others: Blender pairs them by number and drags them across the picture. Streaks, and minutes a frame
Looks at meshes, point clouds, curves and at every instance. Angles are seen from our eyes. A copy that starts its loop again counts only when it is larger than a pixel at one end (.03 degrees)."""
import sys, time, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, math, numpy as np, look, parts, film
w = sys.argv[sys.argv.index("--") + 1:]; FILM = "film" in w; w = [x for x in w if x != "film"]; part, a, b = w[0], int(w[1]), int(w[2]); step = int(w[3]) if len(w) > 3 else 5
F = list(range(a, b + 1, step)); U = {f: film.own(part, f) if FILM else float(f) for f in F}; H = {f: .25 * (film.rate(f) if FILM else 1) for f in F}; lo, hi = math.floor(min(U.values())), math.ceil(max(U.values()))
look.empty(); look.RANGE = (lo, hi); t0 = time.time(); p = parts.get(part, "scene"); S = p.build("final"); s = look.setup((2560, 1440), 64, blur=True, exr=True); look.SHOTS = sorted(film.own(part, f) for f in range(a, b + 1)) if FILM else [float(f) for f in range(a, b + 1)]; p.animate(S, lo, hi); print(f"LOADED {time.time() - t0:.0f} s", flush=True)


def co(d):
    at = d.attributes.get("position") if d is not None else None
    if at is None or not len(at.data): return None
    v = np.empty(len(at.data) * 3, np.float32); at.data.foreach_get("vector", v); return v.reshape(-1, 3)


def snap(u):
    i = math.floor(u); s.frame_set(i, subframe=u - i); dg = bpy.context.evaluated_depsgraph_get(); r = {}; ins = collections.defaultdict(dict)
    for i in dg.object_instances:
        if i.is_instance: ins[i.parent.original.name if i.parent else "?", i.object.original.name][tuple(i.persistent_id)] = np.array(i.matrix_world); dims[i.object.original.name] = max(i.object.dimensions)
    for o in s.objects:
        if o.hide_render or o.type not in ("MESH", "POINTCLOUD", "CURVES", "CURVE") or not (o.modifiers or o.type != "MESH" or (o.data.shape_keys is not None)): continue
        e = o.evaluated_get(dg)
        try: g = e.evaluated_geometry()
        except Exception: continue
        m = np.array(e.matrix_world)
        for kind in ("mesh", "pointcloud", "curves"):
            c = co(getattr(g, kind, None))
            if c is not None: r[o.name, kind] = c @ m[:3, :3].T + m[:3, 3]
    return r, ins, np.array(s.camera.evaluated_get(dg).matrix_world)[:3, 3]


def angle(x, y, ca, cb):
    u, v = x - ca, y - cb; n = np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1); return np.degrees(np.arccos(np.clip((u * v).sum(1) / np.maximum(n, 1e-12), -1, 1)))


if hasattr(p, "update"): upd = p.update
else: upd = None
found = collections.defaultdict(list); dims = {}
for f in F:
    if upd: upd(S, U[f])
    (A, IA, ca), (B, IB, cb) = snap(U[f] - H[f]), snap(U[f] + H[f])
    for k in A:
        if k not in B: found[k, "is gone at the end of the shutter"].append((f, len(A[k]), 0)); continue
        x, y = A[k], B[k]
        if len(x) != len(y): found[k, "number changes"].append((f, len(x), len(y) - len(x))); continue
        g = angle(x, y, ca, cb); n = int((g > 25).sum())
        if n: found[k, "WRONG PAIRS?"].append((f, len(x), n))
    for k in IA:
        x, y = IA[k], IB.get(k, {}); both = [q for q in x if q in y]
        if len(both) != len(x) or len(x) != len(y): found[k, "instances come or go"].append((f, len(x), len(y) - len(x)))
        if both:
            MX, MY = np.array([x[q] for q in both]), np.array([y[q] for q in both]); X, Y = MX[:, :3, 3], MY[:, :3, 3]; big = [np.degrees(np.abs(np.linalg.det(M[:, :3, :3])) ** (1 / 3) * dims[k[1]] / np.maximum(np.linalg.norm(C - c, axis=1), .02)) for M, C, c in ((MX, X, ca), (MY, Y, cb))]; n = int(((angle(X, Y, ca, cb) > 25) & (np.maximum(*big) > .03)).sum())
            if n: found[k, "WRONG PAIRS? (instances)"].append((f, len(both), n))
for (k, what), v in sorted(found.items(), key=lambda q: (q[0][1], str(q[0][0]))):
    big = max(v, key=lambda q: abs(q[2])); print(f"FOUND {part} {what}: {' '.join(map(str, k))}: in {len(v)} of {len(F)} frames ({v[0][0]} to {v[-1][0]}), most at {big[0]}: {big[2]} of {big[1]}", flush=True)
print(f"SHUTTER DONE {part} {a} to {b}: {len(F)} frames, {time.time() - t0:.0f} s", flush=True)
