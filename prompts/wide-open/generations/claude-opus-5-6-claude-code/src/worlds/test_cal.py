import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, wkit as kit, numpy as np
look.empty(); s = look.setup((64, 36), 64, exr=True); cam = look.camera(); bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.color = (0, 0, 0)
bpy.ops.mesh.primitive_plane_add(size=20); o = bpy.context.object; m, nt, b = kit.surface("g", (.5, .5, .5), 1, Specular_IOR_Level=0.0); o.data.materials.append(m)
cam.location = (0, 0, 5); cam.rotation_quaternion = (1, 0, 0, 0)
def val(n):
    s.render.filepath = f"/root/work/wideopen/look/worlds/test/{n}.exr"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(s.render.filepath, check_existing=False); return np.array(i.pixels[:]).reshape(-1, 4)[:, :3].mean()
l = bpy.data.lights.new("s", "SUN"); l.energy = 4; q = bpy.data.objects.new("s", l); s.collection.objects.link(q); a = val("sun"); bpy.data.objects.remove(q)
kit.sun(0, s.collection, 0, 90, 4.0, color=(1, 1, 1)); b_ = val("spot"); print("CAL sun", a, "spot", b_, "SUN_CAL should be", a / b_)
o.animation_data_create(); kit.keys(o, "location", [1, 2, 3], np.array([[0, 0, 0], [1, 2, 3], [2, 4, 6]])); o["w_c"] = [0.0, 0.0, 0.0]; kit.keys(o, '["w_c"]', [1, 3], np.array([[0, 0, 0], [1, 2, 4]])); s.frame_set(2); print("KEYS", o.location[:], o["w_c"][:])
kit.keys(nt, 'nodes["Principled BSDF"].inputs[2].default_value', [1, 3], [0, 1]); s.frame_set(2); print("NODE", b.inputs[2].default_value)
