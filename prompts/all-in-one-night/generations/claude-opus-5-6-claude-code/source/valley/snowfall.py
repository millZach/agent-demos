"""falling snow that stays still in the world while a box of it follows the camera. One mesh, so motion blur is cheap. Writes snowfall.blend, collection SNOWFALL"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
rg = np.random.default_rng(5); s = clean(); C = coll("SNOWFALL"); n = 9000; L = np.array([26.0, 26.0, 20.0])
me = bpy.data.meshes.new("flakes"); me.vertices.add(n); me.vertices.foreach_set("co", (rg.random((n, 3)) * L).astype(np.float32).ravel())
v = np.stack([rg.normal(.28, .10, n), rg.normal(.08, .10, n), -rg.uniform(.55, 1.15, n)], 1); sw = np.stack([rg.uniform(.05, .22, n), rg.uniform(.5, 1.6, n), rg.uniform(0, 6.28, n)], 1); sz = rg.lognormal(np.log(.0028), .33, n)
for nm, ty, da, k in (("vel", "FLOAT_VECTOR", v, "vector"), ("sway", "FLOAT_VECTOR", sw, "vector"), ("size", "FLOAT", sz, "value")): me.attributes.new(nm, ty, "POINT").data.foreach_set(k, da.astype(np.float32).ravel())
o = bpy.data.objects.new("flakes", me); C.objects.link(o); g = bpy.data.node_groups.new("snowfall", "GeometryNodeTree"); I = g.interface
I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
q = lambda t, **k: (lambda x: [setattr(x, a, b) for a, b in k.items()] and x or x)(g.nodes.new(t)); K = g.links.new; gi, go = q("NodeGroupInput"), q("NodeGroupOutput")
def vm(op, a, b=None, c=None):
    x = q("ShaderNodeVectorMath", operation=op)
    for i, y in enumerate((a, b, c)):
        if y is None: continue
        if isinstance(y, bpy.types.NodeSocket): K(y, x.inputs[3] if op == "SCALE" and i == 1 else x.inputs[i])
        elif op == "SCALE" and i == 1: x.inputs[3].default_value = y
        else: x.inputs[i].default_value = y
    return x.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT") else x.outputs[0]
def m(op, a, b=0.0, c=0.0):
    x = q("ShaderNodeMath", operation=op)
    for i, y in enumerate((a, b, c)):
        if isinstance(y, bpy.types.NodeSocket): K(y, x.inputs[i])
        else: x.inputs[i].default_value = y
    return x.outputs[0]
def at(nm, ty): x = q("GeometryNodeInputNamedAttribute"); x.data_type = ty; x.inputs["Name"].default_value = nm; return x.outputs["Attribute"]
E = bpy.data.objects.new("snow follows", None); C.objects.link(E); cam_ = q("GeometryNodeObjectInfo"); cam_.inputs["Object"].default_value = E; cam_.transform_space = "ORIGINAL"; cam = type("x", (), dict(outputs=[cam_.outputs["Location"]])); t = q("GeometryNodeInputSceneTime").outputs["Seconds"]; sep = q("ShaderNodeSeparateXYZ"); K(at("sway", "FLOAT_VECTOR"), sep.inputs[0])
ph = m("ADD", m("MULTIPLY", t, sep.outputs[1]), sep.outputs[2]); sx = q("ShaderNodeCombineXYZ"); K(m("MULTIPLY", m("SINE", ph), sep.outputs[0]), sx.inputs[0]); K(m("MULTIPLY", m("COSINE", m("MULTIPLY", ph, .83)), sep.outputs[0]), sx.inputs[1])
w = vm("ADD", vm("ADD", q("GeometryNodeInputPosition").outputs[0], vm("SCALE", at("vel", "FLOAT_VECTOR"), t)), sx.outputs[0]); rel = vm("WRAP", vm("SUBTRACT", w, cam.outputs[0]), tuple(L / 2), tuple(-L / 2)); sp = q("GeometryNodeSetPosition"); K(gi.outputs[0], sp.inputs["Geometry"]); K(vm("ADD", rel, cam.outputs[0]), sp.inputs["Position"])
cap = q("GeometryNodeCaptureAttribute"); 
e = vm("ABSOLUTE", vm("DIVIDE", rel, tuple(L / 2))); se = q("ShaderNodeSeparateXYZ"); K(e, se.inputs[0]); mx = m("MAXIMUM", m("MAXIMUM", se.outputs[0], se.outputs[1]), se.outputs[2])
def mr(v, a, b, c, d): x = q("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); K(v, x.inputs[0]); [setattr(x.inputs[i + 1], "default_value", y) for i, y in enumerate((a, b, c, d))]; return x.outputs[0]
size = m("MULTIPLY", m("MULTIPLY", at("size", "FLOAT"), mr(mx, .84, .98, 1.0, 0.0)), mr(vm("LENGTH", rel), .7, 1.5, 0.0, 1.0)); st = q("GeometryNodeStoreNamedAttribute", data_type="FLOAT"); st.inputs["Name"].default_value = "now"; K(gi.outputs[0], st.inputs["Geometry"]); K(size, st.inputs["Value"]); K(st.outputs[0], sp.inputs["Geometry"])
ico = q("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 1.0; ico.inputs["Subdivisions"].default_value = 1; io = q("GeometryNodeInstanceOnPoints"); K(sp.outputs[0], io.inputs["Points"]); K(ico.outputs[0], io.inputs["Instance"]); K(at("now", "FLOAT"), io.inputs["Scale"]); r = q("FunctionNodeRandomValue", data_type="FLOAT_VECTOR"); r.inputs[1].default_value = (6.28, 6.28, 6.28); K(r.outputs[0], io.inputs["Rotation"])
rz = q("GeometryNodeRealizeInstances"); K(io.outputs[0], rz.inputs[0]); sm = q("GeometryNodeSetMaterial"); n_ = N("flake"); sm.inputs["Material"].default_value = n_.out(n_("AddShader", None, i0=n_("BsdfDiffuse", None, Color=(.75, .8, .88)), i1=n_("BsdfTranslucent", None, Color=(.5, .55, .62)))); K(rz.outputs[0], sm.inputs[0]); K(sm.outputs[0], go.inputs[0])
mo = o.modifiers.new("snow", "NODES"); mo.node_group = g
for f in range(-1, NF + 1): E.location = camera(f)[0]; E.keyframe_insert('location', frame=f)
bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/valley/sf_new.blend"); os.replace("sf_new.blend", "snowfall.blend"); print("saved snowfall")
