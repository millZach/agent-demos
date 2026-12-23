"""What stands above the cup, seen from the brew without the brew:  tools/b light eye/air.py -- width spp fov [nohead]"""
import os, sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import look, bpy, scene, path as way, numpy as np, mathutils
a = look.args(); w, spp, fov = int(a[0]), int(a[1]), float(a[2]); look.empty(); S = scene.build("final"); look.setup((w, w * 9 // 16), spp); scene.animate(S, 3354, 3354); bpy.context.scene.frame_set(3354)
h = S["parts"]["cup"]
for o in bpy.data.objects:
    if o.name.startswith(("eye_cup_surface", "eye_specks", "eye_shafts", "eye_bubble", "eye_s_hands")) or ("nohead" in a and o.name.startswith(("eye_s_", "eye_face"))) or ("nohalo" in a and o.name == "eye_halo"):
        o.hide_render = True
print([ (c.name, len(c.all_objects)) for c in bpy.context.scene.collection.children])
cam = S["cam"]; cam.animation_data_clear(); cam.data.animation_data_clear(); m = way.frame_matrix(way.CUP + np.array([0, 0, .02]), (0, 0, 1), (0, 1, 0)); look.aim(cam, dict(m=m, hfov=fov, focus=5, fstop=40)); look.shoot("look/eye/air_%s.jpg" % ("_".join(a[2:])))
