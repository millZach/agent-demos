"""tools/b eye/bake_window.py      The view out of the cup at the first jump, as a picture for the depth of the great pupil: assets/eye_window.exr.
Run again whenever roof, face, sky or surface in cup.py change (20 s)."""
import sys, os, json, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import bpy, look, numpy as np, mathutils
look.empty(); import scene as E, path as way, cup as K
S = E.build("final"); s = look.setup((1280, 1280), 96, exr=True); f = 3145; E.animate(S, f, f); s.frame_set(f)
for n in ("eye_drop_0", "eye_drop_1", "eye_drop_2", "eye_specks", "eye_shafts", "eye_cup_threads", "eye_cup_opals", "eye_cup_petals"):
    bpy.data.objects[n].hide_render = True                                   # all these float before the window in the great pupil too (cup.well_copy); in the picture they would be there twice. The first golden drop starts to fall at 3145
at = np.array(way.cup(way.JUMP1)["m"])[:3, 3] - K.CUP; half = K.RB * K.WIN; d = bpy.data.cameras.new("bake"); d.sensor_width = 36; d.lens = 18 * -at[2] / half; d.clip_start = .004; o = bpy.data.objects.new("bake", d); s.collection.objects.link(o); s.camera = o
o.location = K.CUP + [0, 0, at[2]]; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = mathutils.Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, -1))).to_quaternion(); d.dof.use_dof = False
s.render.filepath = f"{look.HERE}/assets/eye_window.exr"; bpy.ops.render.render(write_still=True); json.dump(dict(half=half), open(f"{look.HERE}/assets/eye_window.json", "w")); print("BAKED, camera", at, "half", half)
