import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts, eyes, os
look.empty(); look.RANGE = (330, 330); os.environ["ONLY"] = "maloca,river"; p = parts.get("room", "scene"); S = p.build("rough"); s = look.setup((960, 540), 32, exr=True); p.animate(S, 330, 330); s.frame_set(330); o = "/root/work/wideopen/out/tone/room"; os.makedirs(o, exist_ok=True); s.render.filepath = o + "/0330.exr"; bpy.ops.render.render(write_still=True)
f = s.render.image_settings; f.file_format = "PNG"; f.color_depth = "8"; f.color_mode = "RGB"; s.render.dither_intensity = 0; bpy.data.images["Render Result"].save_render(o + "/0330.png", scene=s); print("saved both")
