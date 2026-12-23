"""A stand-in for the view straight up at 27.6 s (raw light), to judge the eyelids on."""
import sys; sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, look, eyes, parts
look.empty(); s = look.setup((1280, 720), 24, exr=True); parts.get("river", "stage").build(); parts.get("river").light(None, 1656, 1656); c = look.camera(); look.aim(c, eyes.eye(27.6))
bpy.ops.mesh.primitive_uv_sphere_add(radius=.6, location=(0, 0, 9.5)); m = bpy.data.materials.new("sky"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .74, .40, 1); m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6; bpy.context.object.data.materials.append(m)
look.shoot("out/lidbase.exr", 1656)
