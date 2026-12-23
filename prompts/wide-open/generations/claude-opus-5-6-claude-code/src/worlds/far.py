"""Lighter copies of the people of folk/ for worlds that are only seen small, through a petal. Same movement (16 phases), same colours, about a sixth of the points, every fourth hair but thicker.
One of them costs about 250 MB while rendering, a light one about 40."""
import re, time
import numpy as np
import bpy

HAIR = 4


def coords(key, n):
    a = np.empty(n * 3, np.float32); key.data.foreach_get("co", a); return a.reshape(n, 3)


def kind_of_points(me):
    """The material each point belongs to: skin and the cloth lying on it must not be mixed up."""
    n = len(me.vertices); f = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", f); t = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", t); v = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", v); m = np.zeros(n, np.int32); m[v] = np.repeat(f, t); return m


def thin(me):
    """Points in the same small box become one (boxes of 13 mm on the body, 5 mm on the face, 3 mm on eyes and teeth). Gives the new mesh and, for each of its points, the number of the old point it is."""
    n = len(me.vertices); P = coords(me.shape_keys.key_blocks[0], n); A = kind_of_points(me); names = [m.name for m in me.materials]; size = np.array([.003 if re.search("eye|teeth|mouth", x) else .005 if re.search("head|face", x) else .013 for x in names])[A]
    if not any(re.search("head|face", x) for x in names):
        size[(A == 1)] = .005                               # the second material is the head (folk/fasset.py)
    c = np.floor(P / size[:, None]).astype(np.int64) + 4000; key = ((c[:, 0] * 10007 + c[:, 1]) * 10007 + c[:, 2]) * 64 + A; mid = ((c - 4000 + .5) * size[:, None]); far = ((P - mid) ** 2).sum(1); order = np.lexsort((far, key)); first = np.r_[True, key[order][1:] != key[order][:-1]]; idx = order[first]; to = np.empty(n, np.int64); to[order] = np.cumsum(first) - 1
    nl = len(me.loops); lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv); nf = len(me.polygons); ls, lt, mi = [np.empty(nf, np.int32) for _ in range(3)]; me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); me.polygons.foreach_get("material_index", mi); uv = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(nl, 2)
    T, M = [], []                                           # corners of triangles
    for a, b, c_ in ((0, 1, 2), (0, 2, 3)):
        ok = lt > c_; T.append(np.stack([ls[ok] + a, ls[ok] + b, ls[ok] + c_], 1)); M.append(mi[ok])
    T, M = np.concatenate(T), np.concatenate(M); V = to[lv[T]]; ok = (V[:, 0] != V[:, 1]) & (V[:, 1] != V[:, 2]) & (V[:, 0] != V[:, 2]); T, M, V = T[ok], M[ok], V[ok]; s_ = np.sort(V, 1); _, u = np.unique(s_[:, 0] * n * n + s_[:, 1] * n + s_[:, 2], return_index=True); T, M, V = T[u], M[u], V[u]
    new = bpy.data.meshes.new(me.name + "_far"); new.vertices.add(len(idx)); new.vertices.foreach_set("co", P[idx].ravel()); new.loops.add(V.size); new.loops.foreach_set("vertex_index", V.ravel().astype(np.int32)); new.polygons.add(len(V)); new.polygons.foreach_set("loop_start", np.arange(0, V.size, 3, dtype=np.int32)); new.polygons.foreach_set("material_index", M); new.polygons.foreach_set("use_smooth", np.ones(len(V), bool)); new.update(calc_edges=True)
    for m in me.materials:
        new.materials.append(m)
    pu = np.zeros((n, 2), np.float32); pu[lv] = uv; own, its = uv[T], pu[idx[V]]; near = (np.abs(own - its).max(-1) < .03)[..., None]; new.uv_layers.new(name=me.uv_layers[0].name).data.foreach_set("uv", np.where(near, its, own).ravel())      # the corner has moved to another point: its colour too, unless there is a seam between
    for a in me.attributes:
        if a.domain == "POINT" and a.name in ("rest", "Cd", "ang"):
            w, f = {"FLOAT_VECTOR": (3, "vector"), "FLOAT_COLOR": (4, "color"), "FLOAT": (1, "value")}[a.data_type]; x = np.empty(n * w, np.float32); a.data.foreach_get(f, x); new.attributes.new(a.name, a.data_type, "POINT").data.foreach_set(f, x.reshape(n, w)[idx].ravel())
    return new, idx


def lighten(objects):
    """objects = everything in the far worlds. Changes the people among them, lets the heavy data go."""
    t0, seen, hairs, n = time.time(), {}, {}, 0
    for o in list(objects):
        if o.type != "MESH" or "folk" not in o or not o.data.shape_keys:
            continue
        me = o.data; key = re.sub(r"\.\d\d\d$", "", me.name)
        if key not in seen:
            seen[key] = thin(me); print(f"thin {key} {len(seen[key][1])} points, {time.time() - t0:.1f} s", flush=True)
        new, idx = seen[key]; new = new.copy() if new.users else new; names = [k.name for k in me.shape_keys.key_blocks]; K = [coords(k, len(me.vertices))[idx] for k in me.shape_keys.key_blocks]; o.data = new; n += 1
        for name, c in zip(names, K):
            k = o.shape_key_add(name=name, from_mix=False); k.data.foreach_set("co", c.ravel()); k.value = 0
        new.vertices.foreach_set("co", K[0].ravel())
        for h in o.children:
            if h.type == "CURVES":
                if h.data not in hairs:
                    c = h.data.copy(); m = len(c.curves); c.remove_curves(indices=[i for i in range(m) if i % HAIR]); print(f"hair {m} -> {len(c.curves)}, {time.time() - t0:.1f} s", flush=True); r = np.empty(len(c.points), np.float32); c.attributes["radius"].data.foreach_get("value", r); c.attributes["radius"].data.foreach_set("value", r * HAIR ** .6); hairs[h.data] = c
                h.data = hairs[h.data]
    for c in [c for c in bpy.data.collections if c.name.startswith("folk_")]:             # what folk/ keeps to copy from
        for o in list(c.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    for L in (bpy.data.meshes, bpy.data.hair_curves):
        for d in [d for d in L if d.name.startswith("folk_") and not d.users]:
            L.remove(d)
    print(f"far people: {n} lightened in {time.time() - t0:.1f} s")
