"""Looks at the cup, the hands and the head from the room:  tools/b light eye/outside.py -- t width spp"""
import os, sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import look, bpy, scene, path as way, numpy as np
a = look.args(); t, w, spp = float(a[0]), int(a[1]), int(a[2]); f = round(t * 60); look.empty(); S = scene.build("final"); look.setup((w, w * 9 // 16), spp); scene.animate(S, f, f); bpy.context.scene.frame_set(f)
cam = S["cam"]; cam.animation_data_clear(); cam.data.animation_data_clear(); C = way.CUP
for n, p, to, up, fov in (("above", (0, -.02, .42), (0, 0, 0), (0, 1, 0), 60), ("front", (.10, .75, .22), (0, -.02, .12), (0, 0, 1), 50), ("side", (.70, .15, .12), (0, -.02, .10), (0, 0, 1), 50)):
    p = C + np.array(p); look.aim(cam, dict(m=way.frame_matrix(p, C + np.array(to) - p, up), hfov=fov, focus=.5, fstop=60)); look.shoot(f"look/eye/out_{n}.jpg")
for o in bpy.data.objects:
    if "hands" in o.name or "thread" in o.name:
        print(o.name, o.type, [round(x, 3) for x in o.location], [round(x, 3) for x in o.dimensions])
