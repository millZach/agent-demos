import sys; sys.path.insert(0, "/root/work/wideopen/src")
import bpy, look, eyes, clock
look.empty(); s = look.setup((640, 360), 16)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.ops.mesh.primitive_uv_sphere_add(radius=.12, location=(0, 3.7, .85)); bpy.ops.mesh.primitive_cylinder_add(radius=.058, depth=.07, location=(0, .245, .54))
w = bpy.data.worlds.new("W"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .6, .8, 1)
d = bpy.data.lights.new("Sun", "SUN"); d.energy = 3; o = bpy.data.objects.new("Sun", d); s.collection.objects.link(o); o.rotation_euler = (1.4, 0, 0)
cam = look.camera(); look.aim(cam, eyes.eye(5.0)); look.shoot("look/lead/smoke_5.jpg"); look.aim(cam, eyes.eye(0)); look.shoot("look/lead/smoke_0.jpg")
