"""Small copies of the people of folk/ for the great vine: different people, each in three moments of the jump, clothes and hair and all, thinned to a few thousand points.
  tools/b light time/bake_folk.py -- [people ...]      writes assets/time/folk_<who>.blend : objects tf_<who>_<moment> (body and clothes) and tf_<who>_<moment>_hair
Up is +y, the front looks to +z, the origin is behind the waist: that is how scatter() in tm_vine.py puts things on a strand."""
import sys, os, time, faulthandler; faulthandler.dump_traceback_later(25, repeat=True)
sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, look, numpy as np
from mathutils import Matrix
WHO = ["yara_jump", "kito_jump", "mila_jump", "rosa_jump", "ama_jump", "beni_jump", "opa_open"]
MOMENTS, STRANDS = (1, 6, 11), 1500
CELL = {0: .016, 1: .008, 2: .005, 3: .006, 4: .006}          # metres between points: skin, head, eyes, teeth, tongue; clothes .014
M = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((0, .10, -.90))


def thin(me, name):
    """The same mesh with fewer points: of all points in one little cube (of one material) the one nearest their middle stays. Colours and drawing stay as they are. (The Decimate modifier takes minutes for one of these.)"""
    n, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); get = lambda c, a, k, t=np.float32: (lambda q: (c.foreach_get(a, q), q.reshape(-1, k) if k > 1 else q)[1])(np.empty(len(c) * k, t)); V = get(me.vertices, "co", 3); L = get(me.loops, "vertex_index", 1, np.int32); S0 = get(me.polygons, "loop_start", 1, np.int32); N0 = get(me.polygons, "loop_total", 1, np.int32); K = get(me.polygons, "material_index", 1, np.int32); assert (N0 == 4).all(), np.bincount(N0)
    F = L[S0[:, None] + np.arange(4)]; UV = get(me.uv_layers[0].uv, "vector", 2)[S0[:, None] + np.arange(4)]; vm = np.zeros(n, int); vm[F.ravel()] = np.repeat(K, 4); size = np.array([CELL.get(int(k), .014) for k in range(max(K) + 1)])[vm]
    q = np.floor(V / size[:, None]).astype(np.int64); q -= q.min(0); m = q.max(0) + 1; _, inv = np.unique(((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2]) * 64 + vm, return_inverse=True); inv = inv.reshape(-1); c = np.bincount(inv); mid = np.stack([np.bincount(inv, V[:, j]) / c for j in range(3)], 1); o = np.lexsort((((V - mid[inv]) ** 2).sum(1), inv)); keep = o[np.r_[0, np.cumsum(c)[:-1]]]
    G = inv[F]; ok = (G[:, 0] != G[:, 2]) & (G[:, 1] != G[:, 3]); i = np.nonzero(ok)[0]; z = np.sort(G[i], 1); z[:, 1:][z[:, 1:] == z[:, :-1]] = -1; _, a = np.unique(np.sort(z, 1), axis=0, return_index=True); i = np.sort(i[a]); G, UV, K = G[i], UV[i], K[i]; own = G != np.roll(G, 1, 1); own[own.sum(1) < 3] = False; use = own.any(1); G, UV, K, own = G[use], UV[use], K[use], own[use]; tot = own.sum(1)
    w = bpy.data.meshes.new(name); w.vertices.add(len(keep)); w.vertices.foreach_set("co", V[keep].ravel()); w.loops.add(int(tot.sum())); w.loops.foreach_set("vertex_index", G[own].astype(np.int32)); w.polygons.add(len(tot)); w.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(tot)[:-1]].astype(np.int32)); w.polygons.foreach_set("material_index", K.astype(np.int32)); w.polygons.foreach_set("use_smooth", np.ones(len(tot), bool))
    for x in me.materials: w.materials.append(x)
    w.update(calc_edges=True); w.uv_layers.new(name=me.uv_layers[0].name).uv.foreach_set("vector", UV[own].ravel())
    for at in me.attributes:
        if at.domain == "POINT" and at.data_type in ("FLOAT", "FLOAT_VECTOR", "FLOAT_COLOR") and at.name != "position" and not at.name.startswith("."): p, d = {"FLOAT": ("value", 1), "FLOAT_VECTOR": ("vector", 3), "FLOAT_COLOR": ("color", 4)}[at.data_type]; w.attributes.new(at.name, at.data_type, "POINT").data.foreach_set(p, get(at.data, p, d)[keep].ravel())
    bad = w.validate(verbose=True); assert not bad, "mesh was not clean"; return w


for k in look.args() or WHO:
    f = f"{look.HERE}/assets/folk_{k}.blend"
    if not os.path.exists(f): print("BENCH not there:", k); continue
    t0 = time.time(); look.empty()
    with bpy.data.libraries.load(f, link=False) as (a, b): b.collections = [c for c in a.collections if c == "folk_" + k]
    C = b.collections[0]; sc = bpy.context.scene; sc.collection.children.link(C); body = next(o for o in C.objects if o.type == "MESH"); hair = [o for o in C.objects if o.type == "CURVES"]; K = body.data.shape_keys; out = set(); print(f'BENCH {k} loaded {time.time() - t0:.1f} s', flush=True)
    for h in hair:
        if h.parent is None: h.parent = body
    if K.animation_data: K.animation_data_clear()
    for p in MOMENTS:
        for q in K.key_blocks[1:] if not K.key_blocks[0].name.startswith("p") else K.key_blocks:
            if q.name.startswith("p"): q.value = 1.0 if q.name == f"p{p}" else 0.0
        for h in hair:
            m = h.modifiers.get("swing")
            if m:
                ids = [s.identifier for s in m.node_group.interface.items_tree if s.in_out == "INPUT" and s.name[0] == "w"]
                for i, w in enumerate(ids): setattr(getattr(m.properties.inputs, w), "value", 1.0 if i == p else 0.0)
                h.update_tag()
        body.location = (0, 0, 0); body.rotation_euler = (0, 0, 0); body.scale = (1, 1, 1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); n0 = len(me.vertices); o = bpy.data.objects.new(f"tf_{k}_{p}", me)
        o.data = me = thin(me, f"tf_{k}_{p}")
        me.transform(M); out.add(o); nh = 0
        P, R, mats = [], [], []; N = 6
        for h in hair:
            e = h.evaluated_get(dg); cu = e.data; npt = len(cu.points); nc = len(cu.curves)
            if not nc: continue
            pos = np.empty(npt * 3, np.float32); cu.attributes["position"].data.foreach_get("vector", pos); pos = pos.reshape(-1, 3); rad = np.full(npt, .0004, np.float32)
            if "radius" in cu.attributes: cu.attributes["radius"].data.foreach_get("value", rad)
            off = np.empty(nc + 1, np.int32); cu.curve_offset_data.foreach_get("value", off); mw = np.array(body.matrix_world.inverted() @ h.matrix_world); share = max(1, int(np.ceil(nc / (STRANDS / len(hair))))); ids = np.arange(0, nc, share); at = off[ids][:, None] + np.round(np.linspace(0, 1, N)[None] * (off[ids + 1] - off[ids] - 1)[:, None]).astype(int)
            q = pos[at.ravel()] @ mw[:3, :3].T + mw[:3, 3]; q = np.c_[q, np.ones(len(q))] @ np.array(M).T; P.append(q[:, :3]); R.append(np.maximum(rad[at.ravel()], .0002) * share ** .62); mats.append(h.data.materials[0] if h.data.materials else None)
        if P:
            c = bpy.data.hair_curves.new(f"tf_{k}_{p}_hair"); V = np.concatenate(P).astype(np.float32); c.add_curves([N] * (len(V) // N)); c.points.foreach_set("position", V.ravel()); c.points.foreach_set("radius", np.concatenate(R).astype(np.float32)); c.materials.append(mats[0]); hh = bpy.data.objects.new(f"tf_{k}_{p}_hair", c); out.add(hh); nh = len(V) // N
        if p == MOMENTS[0]: v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); print(f"BENCH {k}: {n0} to {len(me.vertices)} points, {nh} strands, box {np.round(v.min(0), 2)} {np.round(v.max(0), 2)}, materials {[m.name for m in me.materials]}, attributes {[a.name for a in me.attributes][:12]}", flush=True)
    os.makedirs(f"{look.HERE}/assets/time", exist_ok=True); bpy.data.libraries.write(f"{look.HERE}/assets/time/folk_{k}.blend", out, compress=True); print(f"BENCH {k} {time.time() - t0:.0f} s, {os.path.getsize(f'{look.HERE}/assets/time/folk_{k}.blend') / 1e6:.1f} MB, memory {look.memory():.1f} GB", flush=True)
