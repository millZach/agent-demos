"""Does the scene at a film frame depend on which other frames are in the run? No card, no picture: writes down everything that shapes the picture and compares.
  nice -n 10 blender -b --factory-startup -t 4 -P time/state.py -- <name> 2500 2530 ...        one run with these film frames -> /tmp/time_state/<name>_<frame>.pkl
  py/bin/python time/state.py compare <name> <name> ...                                         the last name is the run with all frames"""
import sys, pickle, os, math
D = "/tmp/time_state"; os.makedirs(D, exist_ok=True)
if "compare" in sys.argv:
    import numpy as np
    N = sys.argv[sys.argv.index("compare") + 1:]; ALL = N.pop(); bad = 0
    for n in N:
        for p in sorted(f for f in os.listdir(D) if f.startswith(n + "_")):
            f = p[len(n) + 1:-4]; q = f"{D}/{ALL}_{f}.pkl"
            if not os.path.exists(q): continue
            a, b = pickle.load(open(f"{D}/{p}", "rb")), pickle.load(open(q, "rb")); out = []
            for k in sorted(set(a) | set(b)):
                x, y = a.get(k), b.get(k)
                if x is None or y is None: 
                    v = np.ravel(x if y is None else y)
                    if k.startswith("mesh ") and "time_flight" not in k: size = float(np.linalg.norm(v[4:7] - v[1:4])); out.append((size, f"only {'alone' if y is None else 'together'}: {k}, {size:.4f} m large, {np.linalg.norm(v[7:10] - np.ravel(b['camera']).reshape(4, 4)[:3, 3]):.0f} m away"))      # time_flight is a line that is never drawn
                    elif k.startswith(("lamp ", "copies ")): out.append((1e9, f"only {'alone' if y is None else 'together'}: {k} {np.round(v[:4], 4)}"))
                    continue
                x, y = np.ravel(x), np.ravel(y)
                if x.shape != y.shape: out.append((1e8, f"{k}: {x.shape} against {y.shape}")); continue
                e = float(np.abs(x - y).max()) if len(x) else 0; z = max(1.0, float(np.abs(x).max()) if len(x) else 1)
                if e / z > 2e-5: out.append((e / z, f"{k}: {np.round(x[:4], 4)} against {np.round(y[:4], 4)}, largest {e:.4g}"))
            out.sort(reverse=True); bad += len(out); print(f"film {f}: {len(a)} values, {len(out)} differ"); [print("   ", t[:230]) for _, t in out[:12]]
    print("ALL THE SAME" if not bad else "LOOK"); sys.exit()
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts, film
a = look.args(); name, F = a[0], [int(x) for x in a[1:]]; own = {f: film.own("time", f) for f in F}; look.empty(); look.RANGE = (math.floor(min(own.values())), math.ceil(max(own.values()))); part = parts.get("time", "scene"); S = part.build("rough"); s = look.setup((640, 360), 16); look.SHOTS = sorted(own.values()); G = []
for u in sorted(own.values()):          # as src/render.py does it
    lo, hi = math.floor(u), math.ceil(u)
    if G and lo - G[-1][1] <= 40: G[-1][1] = hi
    else: G.append([lo, hi])
for lo, hi in G: part.animate(S, lo, hi)
print("groups", G, flush=True)


def tree(k, t, R):
    for n in t.nodes:
        for i, x in list(enumerate(n.inputs)) + ([(100, n.outputs[0])] if n.type in ("VALUE", "RGB") else []):
            v = getattr(x, "default_value", None)
            if isinstance(v, (int, float)): R[f"{k} {n.name} {i}"] = np.array([float(v)])
            elif v is not None and not isinstance(v, str) and hasattr(v, "__len__"): R[f"{k} {n.name} {i}"] = np.array(list(v), float)


for f in F:
    part.update(S, own[f]); i = math.floor(own[f]); s.frame_set(i, subframe=own[f] - i); d = bpy.context.evaluated_depsgraph_get(); R = {}; I = {}; c = s.cycles
    R["bounces"] = np.array([c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces]); cam = s.camera.evaluated_get(d); R["camera"] = np.array(cam.matrix_world); R["lens"] = np.array([cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop])
    for x in d.object_instances:
        o = x.object
        if x.is_instance: I.setdefault((x.parent.name, o.name), []).append(np.array(x.matrix_world)); continue
        if o.type == "LIGHT":
            if o.data.energy > 0: R[f"lamp {o.name}"] = np.r_[o.data.energy, np.array(o.matrix_world).ravel()]
            continue
        if o.type != "MESH" or not x.show_self: continue
        m = np.array(o.matrix_world); n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; size = float(np.linalg.norm(np.ptp(v, 0))) if n else 0.0
        if size < .003: continue
        k = f"mesh {o.name}"; R[k] = np.r_[n, v.min(0), v.max(0), v.mean(0), (v * v).mean(0) ** .5, v[::max(1, n // 50)].ravel()]
        for p in o.keys():
            q = o[p]
            if isinstance(q, (int, float)): R[f"prop {o.name} {p}"] = np.array([float(q)])
            elif hasattr(q, "to_list"):
                q = q.to_list()
                if q and isinstance(q[0], (int, float)): R[f"prop {o.name} {p}"] = np.array(q, float)
        for q in o.material_slots:
            if q.material and q.material.node_tree and f"~{q.material.name}" not in R: R[f"~{q.material.name}"] = np.zeros(1); tree(f"~material {q.material.name}", q.material.evaluated_get(d).node_tree, R)
    for (p, o), M in I.items():
        M = np.array(M); M = M[np.linalg.norm(M[:, :3, 0], axis=1) > .001]
        if len(M): R[f"copies {p} of {o}"] = np.r_[len(M), M.mean(0).ravel(), M.std(0).ravel()]
    tree("world", s.world.evaluated_get(d).node_tree, R); pickle.dump(R, open(f"{D}/{name}_{f}.pkl", "wb")); print(f"film {f} own {own[f]:.2f}: {len(R)} values", flush=True)
