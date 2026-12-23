"""Never tell Blender what it already knows. Assigning a flag (hide_render, visible_...), a link or an object's data makes Blender send the whole scene to the card again, even if the value was the same: seconds for every picture.
    put(o, "hide_render", False)     assigns only if it differs; True if it did
    place(o, matrix)                 the same for where an object stands
    for_pictures_only()              once, before the first picture: Blender keeps a second worked-out copy of everything for a window nobody looks at, and brings it up to date again and again. This takes all shapes out of that copy, the pictures still have them
    Still(o)                         an object to hand to code that switches it on and off for every picture: everything passes through, only hide_render and hide_viewport are swallowed
What is not in the picture is parked far below the land instead of hidden."""
import numpy as np
from mathutils import Matrix
AWAY = Matrix.Translation((0, 0, -900)); HOME = Matrix()
def put(o, name, v):
    if getattr(o, name) == v: return False
    setattr(o, name, v); return True
def place(o, m):
    if (np.abs(np.subtract(o.matrix_world, m)) < 1e-7).all(): return False
    o.matrix_world = m; return True
def park(objs, away=True): return sum(place(o, AWAY if away else HOME) for o in objs)
def for_pictures_only():
    import bpy
    n = 0
    for o in bpy.data.objects: n += o.type in ("MESH", "CURVES", "POINTCLOUD", "VOLUME") and put(o, "hide_viewport", True)
    bpy.context.view_layer.update(); return n
class Still:
    def __init__(s, o): object.__setattr__(s, "o", o)
    def __getattr__(s, k): return getattr(object.__getattribute__(s, "o"), k)
    def __setattr__(s, k, v):
        if k not in ("hide_render", "hide_viewport"): setattr(s.o, k, v)
class Falls:
    """What src/water.py's show() does, but every fall keeps its one cloud of points: a drop that is not there has no size. (A new cloud for each picture sends the whole scene again.)"""
    def __init__(s): s.o = {}
    def set(s, t, E):
        import bpy, math, water, world
        F = water._falls["data"]; E = np.asarray(E, float)
        for i in range(int(F["falls"])):
            A = F[f"at{i}"]; P, r, tone = water.fall_at(F, i, t - math.hypot(A[0] - E[0], A[1] - E[1]) / world.C + 400.0); n = len(F[f"life{i}"]); name = f"fall{i}"; o = s.o.get(i)
            if o is None:
                pc = bpy.data.pointclouds.new(name); pc.resize(n); [pc.attributes.get(k) or pc.attributes.new(k, "FLOAT", "POINT") for k in ("radius", "tone")]; pc.materials.append(water._falls["mat"]); o = bpy.data.objects.get(name)
                if o: old = o.data; o.data = pc; bpy.data.pointclouds.remove(old)
                else: o = bpy.data.objects.new(name, pc); bpy.context.collection.objects.link(o); o.visible_diffuse = False
                s.o[i] = o
            pc = o.data; n = len(pc.points); X = np.empty((n, 3), "f4"); X[:len(P)] = P; X[len(P):] = P[0] if len(P) else A; pc.attributes["position"].data.foreach_set("vector", X.ravel()); full = lambda v: np.concatenate([v, np.zeros(n - len(v))]).astype("f4"); pc.attributes["radius"].data.foreach_set("value", full(r)); pc.attributes["tone"].data.foreach_set("value", full(tone)); pc.update_tag()
        for m in bpy.data.materials:
            if m.node_tree and "Water Time" in m.node_tree.nodes:
                N = m.node_tree.nodes; N["Water Time"].outputs[0].default_value = t
                for i in range(3): N["Water Eye"].inputs[i].default_value = E[i]
