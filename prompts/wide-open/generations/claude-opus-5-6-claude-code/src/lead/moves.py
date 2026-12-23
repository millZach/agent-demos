"""moves.py -- <part> <film frame> [...]      processor only:  nice blender -b --factory-startup -t 8 -P lead/moves.py -- room 1520 1580
How far does each thing move on the picture (2560 wide) while the shutter is open (half a film frame)? Points in view only: median, 90 %, 99 %, by object. Shows what the final's motion blur smears."""
import sys, time, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, math, numpy as np, look, parts, film
w = sys.argv[sys.argv.index("--") + 1:]; part = w[0]; F = [int(x) for x in w[1:]]; U = {f: film.own(part, f) for f in F}
look.empty(); look.RANGE = (math.floor(min(U.values())), math.ceil(max(U.values()))); p = parts.get(part, "scene"); S = p.build("final"); s = look.setup((2560, 1440), 64, blur=True, exr=True); look.SHOTS = sorted(U.values()); G = []
for u in sorted(U.values()):
    lo, hi = math.floor(u), math.ceil(u)
    if G and lo - G[-1][1] <= 40: G[-1][1] = hi
    else: G.append([lo, hi])
for lo, hi in G: p.animate(S, lo, hi)


def co(d):
    at = d.attributes.get("position") if d is not None else None
    if at is None or not len(at.data): return None
    v = np.empty(len(at.data) * 3, np.float32); at.data.foreach_get("vector", v); return v.reshape(-1, 3).astype(float)


def snap(u):
    i = math.floor(u); s.frame_set(i, subframe=u - i); dg = bpy.context.evaluated_depsgraph_get(); r = {}; ins = collections.defaultdict(dict)
    for i in dg.object_instances:
        if i.is_instance: ins[i.parent.original.name if i.parent else "?", i.object.original.name][tuple(i.persistent_id)] = np.array(i.matrix_world)[:3, 3]
    for o in s.objects:
        if o.hide_render or o.type not in ("MESH", "POINTCLOUD", "CURVES", "CURVE"): continue
        e = o.evaluated_get(dg)
        try: g = e.evaluated_geometry()
        except Exception: continue
        m = np.array(e.matrix_world)
        for kind in ("mesh", "pointcloud", "curves"):
            c = co(getattr(g, kind, None))
            if c is not None: r[o.name, kind] = c @ m[:3, :3].T + m[:3, 3]
    c = s.camera.evaluated_get(dg); M = np.linalg.inv(np.array(c.matrix_world)); k = c.data.lens / c.data.sensor_width * 2560; return r, ins, (M, k)


def pix(x, cam):
    M, k = cam; q = x @ M[:3, :3].T + M[:3, 3]; z = np.maximum(-q[:, 2], 1e-6); return np.stack([q[:, 0] / z * k, q[:, 1] / z * k], 1), (-q[:, 2] > .02) & (np.abs(q[:, 0] / z * k) < 1280) & (np.abs(q[:, 1] / z * k) < 720)


for f in F:
    if hasattr(p, "update"): p.update(S, U[f])
    h = .25 * film.rate(f); (A, IA, ca), (B, IB, cb) = snap(U[f] - h), snap(U[f] + h); L = []
    for k in A:
        if k not in B or len(A[k]) != len(B[k]): L.append((9e9, f"{k}: {len(A[k])} points become {len(B.get(k, []))}")); continue
        a, ia = pix(A[k], ca); b, ib = pix(B[k], cb); v = ia & ib
        if v.sum() < 3: continue
        d = np.linalg.norm(a - b, axis=1)[v]; q = np.percentile(d, (50, 90, 99)); L.append((q[1], f"{k[0]} ({k[1]}): {v.sum()} points in view move {q[0]:.1f} / {q[1]:.1f} / {q[2]:.1f} px"))
    for k in IA:
        both = [q for q in IA[k] if q in IB.get(k, {})]
        if len(both) < 3: continue
        a, ia = pix(np.array([IA[k][q] for q in both]), ca); b, ib = pix(np.array([IB[k][q] for q in both]), cb); v = ia & ib
        if v.sum() < 3: continue
        d = np.linalg.norm(a - b, axis=1)[v]; q = np.percentile(d, (50, 90, 99)); L.append((q[1], f"{k[0]} > {k[1]} (copies): {v.sum()} in view of {len(both)} (first {len(IA[k])}, last {len(IB[k])}) move {q[0]:.1f} / {q[1]:.1f} / {q[2]:.1f} px"))
    print(f"== {part} film {f} (own {U[f]:.2f}): median / 90 % / 99 %, the camera's turning is in it", flush=True)
    for q, t in sorted(L, reverse=True)[:45]: print("  ", t, flush=True)
print("MOVES DONE", flush=True)
