"""Thousands of copies as one object: points that carry their own turn, size and choice of shape. Inside Blender."""
import bpy, numpy as np
import slowlight as SL
def _group():
    if "Copies" in bpy.data.node_groups: return bpy.data.node_groups["Copies"]
    g = bpy.data.node_groups.new("Copies", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Shapes", in_out="INPUT", socket_type="NodeSocketCollection"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes.new; L = g.links.new
    i, o, ci, ip = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeCollectionInfo"), N("GeometryNodeInstanceOnPoints"); ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; ip.inputs["Pick Instance"].default_value = True
    def at(name, kind): n = N("GeometryNodeInputNamedAttribute"); n.data_type = kind; n.inputs["Name"].default_value = name; return n.outputs[0]
    e = N("FunctionNodeEulerToRotation"); L(at("rot", "FLOAT_VECTOR"), e.inputs[0]); L(i.outputs[0], ip.inputs["Points"]); L(i.outputs[1], ci.inputs[0]); L(ci.outputs[0], ip.inputs["Instance"]); L(at("pick", "INT"), ip.inputs["Instance Index"]); L(e.outputs[0], ip.inputs["Rotation"]); L(at("size", "FLOAT_VECTOR"), ip.inputs["Scale"]); L(ip.outputs[0], o.inputs[0]); return g
def shapes(name, objs):
    """A hidden collection of shapes, in order."""
    c = bpy.data.collections.new(name); [c.objects.link(o) for o in objs]; return c
def mesh(name, v, f, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.ascontiguousarray(v, "f4").ravel()); k = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, "i4").ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype="i4")); me.polygons.foreach_set("use_smooth", np.full(len(f), smooth)); me.update(); me.validate(); me.materials.append(mat); return bpy.data.objects.new(name, me)
def copies(name, co, rot, size, pick, coll):
    me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.ascontiguousarray(co, "f4").ravel())
    for n, t, v, k in (("rot", "FLOAT_VECTOR", rot, "vector"), ("size", "FLOAT_VECTOR", size, "vector"), ("pick", "INT", pick, "value")): me.attributes.new(n, t, "POINT").data.foreach_set(k, np.ascontiguousarray(v, "i4" if t == "INT" else "f4").ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); m = o.modifiers.new("copies", "NODES"); m.node_group = _group(); key = next(s.identifier for s in m.node_group.interface.items_tree if s.name == "Shapes"); getattr(m.properties.inputs, key).value = coll; return o
def stones(night=.05, keep=1.0):
    import ground
    z = np.load(SL.DATA / "stones.npz"); p = np.load(SL.DATA / "stone_places.npz"); mats = [ground.rock("stone dark", "dark", .8, macro=(.105, .088, .086, 1), night=night, far=True), ground.rock("stone pale", "pale", .9, macro=(.40, .33, .265, 1), night=night, far=True)]; out = []
    for w, m in enumerate(mats):
        for lod in range(3):
            q = (p["lod"] == lod) & (p["pale"] == bool(w))
            if not q.any(): continue
            c = shapes(f"stones {w}{lod}", [mesh(f"stone{w}{lod}_{i:02d}", z[f"v{i}_{lod}"], z[f"f{i}_{lod}"], m) for i in range(12)]); out.append(copies(f"stones{w}{lod}", p["co"][q], p["rot"][q], p["scale"][q], p["kind"][q], c))
    return out
