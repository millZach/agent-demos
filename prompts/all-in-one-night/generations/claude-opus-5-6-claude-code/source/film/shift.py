"""shift(what, frames): everything of one linked-in part happens `frames` pictures later. The source file is not touched.
from shift import everything, shift
    before = everything(); c = bring("star.blend", "STAR"); shift(everything() - before, 240)         # safest: all datablocks that came with the part
    shift(c, 240)                                                                                   # or the collection itself: everything it uses is found
Moves: keyframes of all actions (every layer, strip and slot) with their handles, curve modifiers, baked curves, NLA strips, drivers that use the frame, Scene Time nodes, mesh caches (pc2, mdd), Alembic files, picture sequences, flame sequences, Build and Wave modifiers, Action constraints, particle systems.
Stops with an error where a shift would be wrong without a new bake (physics caches, simulation zones). Shift a part once, with whole pictures; before the first frame_set."""
import bpy, re
FPS = 60
GROUPS = [k for k in dir(bpy.data) if isinstance(getattr(bpy.data, k), bpy.types.bpy_prop_collection)]
def everything(): return {i for k in GROUPS for i in getattr(bpy.data, k) if isinstance(i, bpy.types.ID)}
def reach(roots):
    """the datablocks and all they use, directly or not"""
    uses = {}
    for i, users in bpy.data.user_map().items():
        for u in users: uses.setdefault(u, set()).add(i)
    seen, todo = set(), list(roots)
    while todo:
        i = todo.pop()
        if i in seen: continue
        seen.add(i); todo += list(uses.get(i, ())); a = getattr(i, "animation_data", None); todo += [a.action] if a and a.action else []; t = getattr(i, "node_tree", None); a = getattr(t, "animation_data", None) if t else None; todo += [a.action] if a and a.action else []
        if isinstance(i, bpy.types.Collection): todo += list(i.all_objects)
        k = getattr(i, "shape_keys", None); todo += [k] if k else []
    return seen
def _curve(f, N):
    k = f.keyframe_points; n = len(k)
    if n:
        import numpy as np
        for p in ("co", "handle_left", "handle_right"): v = np.zeros(2 * n, np.float32); k.foreach_get(p, v); v[0::2] += N; k.foreach_set(p, v)
    s = getattr(f, "sampled_points", None)
    if s:
        for p in s: p.co[0] += N
    for m in f.modifiers:
        if m.use_restricted_range: m.frame_start += N; m.frame_end += N
        if m.type == "NOISE": m.offset += N
        elif m.type == "STEPPED": m.frame_offset += N; m.frame_start += N * m.use_frame_start; m.frame_end += N * m.use_frame_end
        elif m.type == "GENERATOR" and m.mode == "POLYNOMIAL" and m.poly_order == 1: m.coefficients[0] -= m.coefficients[1] * N
        elif m.type == "FNGENERATOR": m.phase_offset -= m.phase_multiplier * N
        elif m.type == "ENVELOPE":
            for p in m.control_points: p.frame += N
        elif m.type != "CYCLES": raise RuntimeError(f"shift: curve modifier {m.type} on {f.data_path}")
    f.update()
def _after(t, out, N):
    """output minus N for everything that hangs on it"""
    L = [l.to_socket for l in out.links]
    if not L: return 0
    q = t.nodes.new("ShaderNodeMath"); q.operation = "SUBTRACT"; q.inputs[1].default_value = N; q.label = "later"; q.parent = out.node.parent
    for s in L: t.links.new(q.outputs[0], s)          # replaces the old link
    t.links.new(out, q.inputs[0]); return 1
def shift(what, frames):
    N = int(frames); assert N == frames, "whole pictures only"; one = isinstance(what, bpy.types.ID); ids = reach([what]) if one or not isinstance(what, set) else set(what); C = {}
    if one is False and not isinstance(what, set): ids = reach(list(what))
    if not N: return C
    def add(k, n=1): C[k] = C.get(k, 0) + n
    trees = {i.node_tree: i for i in ids if getattr(i, "node_tree", None) and not isinstance(i, bpy.types.NodeTree)}; hold = list(ids) + list(trees); acts = {i for i in ids if isinstance(i, bpy.types.Action)}; strips = set()
    for i in hold:
        a = getattr(i, "animation_data", None)
        if not a: continue
        if a.action: acts.add(a.action)
        for t in a.nla_tracks:
            for s in t.strips:
                L = s.frame_end - s.frame_start
                if N > 0: s.frame_end += N; s.frame_start += N
                else: s.frame_start += N; s.frame_end = s.frame_start + L
                strips.add(s.action); add("nla strips")
        for d in a.drivers:
            r = d.driver; e = r.expression; names = [v.name for v in r.variables if any("frame_current" in (x.data_path or "") for x in v.targets)]
            if r.type != "SCRIPTED":
                if names: raise RuntimeError(f"shift: driver without expression on {i.name} {d.data_path}")
                continue
            new = re.sub(r"\b(?:bpy\.context\.scene\.|scene\.|C\.scene\.)?frame_current(?:_final)?\b", lambda m: f"({m.group(0)}-{N})", e); new = re.sub(r"(?<![\w.])frame(?!\w)", f"(frame-{N})", new)
            for v in names: new = re.sub(rf"(?<![\w.]){re.escape(v)}(?!\w)", f"({v}-{N})", new)
            if new != e: r.expression = new; add("drivers")
    for a in acts - strips:
        for l in a.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for f in b.fcurves: _curve(f, N); add("curves")
        if a.use_frame_range: a.frame_start += N; a.frame_end += N
        for m in a.pose_markers: m.frame += N
    for t in list(trees) + [i for i in ids if isinstance(i, bpy.types.NodeTree)]:
        for n in list(t.nodes):
            if n.bl_idname == "GeometryNodeInputSceneTime": add("scene time", _after(t, n.outputs["Seconds"], N / FPS) + _after(t, n.outputs["Frame"], N))
            elif n.type == "ATTRIBUTE" and getattr(n, "attribute_type", "") == "VIEW_LAYER" and "frame_current" in n.attribute_name: add("scene time", sum(_after(t, o, N) for o in n.outputs))
            elif n.bl_idname == "GeometryNodeSimulationInput": raise RuntimeError(f"shift: simulation zone in {t.name}, bake it again at the new time")
            if hasattr(n, "image_user") and getattr(n, "image", None) and n.image.source in ("SEQUENCE", "MOVIE"): n.image_user.frame_start += N; add("picture sequences")
    for i in ids:
        if isinstance(i, bpy.types.Volume) and i.is_sequence: i.frame_start += N; add("flame sequences")
        elif isinstance(i, bpy.types.CacheFile): i.frame_offset += N; add("alembic")
        elif isinstance(i, bpy.types.ParticleSettings): i.frame_start += N; i.frame_end += N; add("particles")
        elif isinstance(i, bpy.types.Object):
            for m in i.modifiers:
                if m.type == "MESH_CACHE" and m.play_mode == "SCENE": m.frame_start += N * (m.frame_scale if m.time_mode == "FRAME" else 1); add("mesh caches")
                elif m.type == "BUILD": m.frame_start += N; add("build")
                elif m.type == "WAVE": m.time_offset += N; add("wave")
                elif m.type in ("CLOTH", "SOFT_BODY", "DYNAMIC_PAINT") or (m.type == "FLUID" and m.fluid_type == "DOMAIN"): raise RuntimeError(f"shift: {i.name} has a physics cache ({m.type}), bake it to a file first")
            for c in list(i.constraints) + [c for b in (i.pose.bones if i.pose else ()) for c in b.constraints]:
                if c.type == "ACTION": c.frame_start += N; c.frame_end += N; add("action constraints")
    return C
