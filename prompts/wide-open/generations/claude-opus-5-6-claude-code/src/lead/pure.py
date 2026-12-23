"""Everything Blender holds for some film frames, in numbers, no picture: is a picture a pure function of its own time, or does it depend on the other frames of its run?  (space/pure_cmp.py compares two such files; the same as space/pure.py, for any part)
  blender -b --factory-startup -t 2 -P lead/pure.py -- PART RUN DUMP OUT.pkl [final]        RUN = film frames of the run (1740-1800:2,2240), DUMP = those to write down (or "all")"""
import sys, math, pickle, collections, time, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts, film
def numbers(s):
    F = []
    for b in s.split(","): r, _, st = b.partition(":"); lo, _, hi = r.partition("-"); F += range(int(lo), int(hi or lo) + 1, int(st or 1))
    return F
w = sys.argv[sys.argv.index("--") + 1:]; part = w.pop(0); F = numbers(w[0]); D = F if w[1] == "all" else numbers(w[1]); q = w[3] if len(w) > 3 else "rough"; t0 = time.time()
look.empty(); own = {f: film.own(part, f) for f in F}; look.RANGE = (math.floor(min(own.values())), math.ceil(max(own.values()))); p = parts.get(part, "scene"); S = p.build(q); s = look.setup((640, 360), 16, blur=False, exr=False); look.SHOTS = sorted(own.values()); G = []
for u in sorted(own.values()):          # as in src/render.py
    lo, hi = math.floor(u), math.ceil(u)
    if G and lo - G[-1][1] <= 40: G[-1][1] = hi
    else: G.append([lo, hi])
for g in G: p.animate(S, *g)
print(f"LOADED {time.time() - t0:.0f} s", flush=True)


def owners():
    user = {o.data.shape_keys: "keys of " + o.name for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
    for k in ("objects", "lights", "cameras", "materials", "worlds", "node_groups", "meshes", "shape_keys", "scenes", "armatures", "curves", "pointclouds"):
        for o in getattr(bpy.data, k, ()):
            yield k, o, user.get(o, o.name)
            if getattr(o, "node_tree", None): yield k + " nodes", o.node_tree, o.name


def static():
    r = {}
    for k, o, name in owners():
        t = o if k == "node_groups" else o if k.endswith("nodes") else None
        if t is None: continue
        nm = f"{k}|{name}"
        for n in t.nodes:
            for side in (n.inputs, n.outputs if n.type in ("VALUE", "RGB") else ()):
                for i, x in enumerate(side):
                    v = getattr(x, "default_value", None)
                    if v is None or (side is n.inputs and x.is_linked): continue
                    if hasattr(v, "name"): v = v.name
                    r[nm, n.name, i, side is n.inputs] = tuple(round(float(y), 6) for y in v) if hasattr(v, "__len__") and not isinstance(v, str) else v if isinstance(v, (str, bool)) else round(float(v), 6)
    return r


def moving(u):
    r = {}
    for k, o, name in owners():
        a = getattr(o, "animation_data", None); a = a.action if a else None
        if not a: continue
        for l in a.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for c in b.fcurves: r[k, name, c.data_path, c.array_index] = c.evaluate(u)
    return r


def snap(u):
    i = math.floor(u); s.frame_set(i, subframe=u - i); dg = bpy.context.evaluated_depsgraph_get(); r = dict(own=u, lamps={}, things={}, copies=collections.defaultdict(list), eye=np.array(s.camera.evaluated_get(dg).matrix_world))
    for x in dg.object_instances:
        o = x.object
        if x.is_instance: r["copies"][x.parent.original.name if x.parent else "?", o.original.name].append((*x.persistent_id[:3], *np.array(x.matrix_world)[:3].ravel(), max(o.dimensions))); continue
        if o.original.hide_render or not x.show_self: continue
        M = np.array(x.matrix_world)
        if o.type == "LIGHT": r["lamps"][o.original.name] = (o.data.type, float(o.data.energy), *o.data.color, *M.ravel(), getattr(o.data, "shadow_soft_size", 0), o.light_linking.receiver_collection.name if o.light_linking and o.light_linking.receiver_collection else "everything"); continue
        if o.type in ("EMPTY", "CAMERA"): continue
        d = {}
        try: g = o.evaluated_geometry()
        except Exception: g = None
        for kind in ("mesh", "pointcloud", "curves"):
            m = getattr(g, kind, None); at = m.attributes.get("position") if m is not None else None
            if at is None or not len(at.data): continue
            v = np.empty(len(at.data) * 3, np.float32); at.data.foreach_get("vector", v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; d[kind] = (len(v), v.min(0), v.max(0), v[:: max(1, len(v) // 20000)].astype(np.float32))
            if kind == "pointcloud" and "radius" in m.attributes: y = np.empty(len(at.data), np.float32); m.attributes["radius"].data.foreach_get("value", y); d["radius"] = (len(y), y.min(), y.max(), y[:: max(1, len(y) // 20000)])
        r["things"][o.original.name] = d
    r["copies"] = {k: np.array(sorted(v), np.float64) for k, v in r["copies"].items()}; r["moving"] = moving(u); return r


R = {}
for f in D:
    if hasattr(p, "update"): p.update(S, own[f])
    h = .25 * film.rate(f); R[f] = [snap(own[f] + k) for k in (-h, 0, h)]; R[f][1]["static"] = static(); R[f][1]["scene"] = {k: str(getattr(s.cycles, k)) for k in dir(s.cycles) if not k.startswith("_") and not callable(getattr(s.cycles, k, None))}; print("DUMP", f, f"{time.time() - t0:.0f} s", flush=True)
os.makedirs(os.path.dirname(w[2]), exist_ok=True); pickle.dump(R, open(w[2], "wb")); print("PURE DONE", w[2], flush=True)
