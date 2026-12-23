"""Does Cycles blur a mesh by its own 'velocity' attribute? Left: still. Middle: velocity attribute. Right: point cloud with velocity. Row 2: alpha + emission quad with velocity."""
import bpy, sys, numpy as np, look
sc = look.start(); look.sun(); look.sky()
sc.render.fps = 30; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
def disc(name, x, z, vel=None, mat=None):
    n = 24; a = np.linspace(0, 2*np.pi, n, endpoint=False); v = np.stack([x + .1*np.cos(a), 0*a, z + .1*np.sin(a)], 1).astype("f4"); me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(range(n))])
    if vel: at = me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.tile(np.array(vel, "f4"), (n, 1)).ravel())
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
m = bpy.data.materials.new("e"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, .5, .1, 1); t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .4; o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
disc("still", -.8, .4, None, m); disc("vel", 0, .4, (12, 0, 0), m); disc("vel z", .8, .4, (0, 0, 12), m)
pc = bpy.data.pointclouds.new("pc"); pc.resize(3); pc.attributes["position"].data.foreach_set("vector", np.array([[-.8, 0, -.3], [0, 0, -.3], [.8, 0, -.3]], "f4").ravel()); r = pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.array([.1, .1, .1], "f4")); v = pc.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); v.data.foreach_set("vector", np.array([[0, 0, 0], [12, 0, 0], [0, 0, 12]], "f4").ravel()); po = bpy.data.objects.new("pc", pc); bpy.context.collection.objects.link(po); pc.materials.append(m)
look.camera((0, -3, 0), (0, 0, 0), 50); look.shoot("look/air/t_blur.jpg", 640, 400, 64)
print([n for n in dir(bpy.types) if "Raycast" in n]); print(sorted(p.identifier for p in po.data.bl_rna.properties)[:40]); print([p.identifier for p in bpy.types.Object.bl_rna.properties if "visible" in p.identifier or "motion" in p.identifier]); c = po.cycles; print([p.identifier for p in c.bl_rna.properties])
