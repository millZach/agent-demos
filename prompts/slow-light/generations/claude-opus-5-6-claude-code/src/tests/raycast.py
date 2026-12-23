# Can one render light every distance with its own sun? Raycast node: does it give a hit flag from any point in any direction?
import bpy, math, sys
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 8; sc.render.threads_mode = "FIXED"; sc.render.threads = 6; sc.render.resolution_x, sc.render.resolution_y = 640, 300
bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object
for i in range(9): bpy.ops.mesh.primitive_cylinder_add(radius=.4, depth=4, location=(-16 + 4 * i, 0, 2))
m = bpy.data.materials.new("t"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
N = lambda t: nt.nodes.new(t)
rc = N("ShaderNodeRaycast"); print("IN", [(s.name, s.type) for s in rc.inputs]); print("OUT", [(s.name, s.type) for s in rc.outputs]); print("PROPS", [p for p in rc.bl_rna.properties.keys() if p not in bpy.types.ShaderNode.bl_rna.properties])
geo, sep, mp, comb, em, o = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange"), N("ShaderNodeCombineXYZ"), N("ShaderNodeEmission"), N("ShaderNodeOutputMaterial")
mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value, mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = -18, 18, math.radians(60), math.radians(8)   # sun height falls from left to right
s, c = N("ShaderNodeMath"), N("ShaderNodeMath"); s.operation, c.operation = "SINE", "COSINE"
nt.links.new(geo.outputs["Position"], sep.inputs[0]); nt.links.new(sep.outputs[0], mp.inputs["Value"])
for n in (s, c): nt.links.new(mp.outputs[0], n.inputs[0])
nt.links.new(c.outputs[0], comb.inputs[1]); nt.links.new(s.outputs[0], comb.inputs[2])
nt.links.new(geo.outputs["Position"], rc.inputs["Position"]); nt.links.new(comb.outputs[0], rc.inputs["Direction"]); rc.inputs["Length"].default_value = 500
inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; nt.links.new(rc.outputs[0], inv.inputs[1]); nt.links.new(inv.outputs[0], em.inputs["Strength"]); nt.links.new(em.outputs[0], o.inputs[0]); g.data.materials.append(m)
bpy.ops.object.camera_add(location=(0, -30, 26), rotation=(math.radians(50), 0, 0)); sc.camera = bpy.context.object; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
