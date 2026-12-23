"""Which light gives which picture colour (AgX as in src/look.py). Blender, processor only, 3 s: tools/b none ... or blender -b -P worlds/viewlut.py -- out.npy"""
import sys
import bpy, numpy as np
s = bpy.context.scene; v = s.view_settings; s.display_settings.display_device = "sRGB"; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0; v.gamma = 1
g = np.linspace(.2, 4.0, 48); R, G, B = np.meshgrid(g, g, g, indexing="ij"); n = 48 ** 3; W = 384; H = n // W; im = bpy.data.images.new("x", W, H, float_buffer=True, is_data=False); im.colorspace_settings.name = "Linear Rec.709"
px = np.stack([R.ravel(), G.ravel(), B.ravel(), np.ones(n)], 1).astype(np.float32); im.pixels.foreach_set(px.ravel()); im.update(); s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_depth = "16"; out = sys.argv[sys.argv.index("--") + 1]; im.save_render(out + ".png", scene=s); np.save(out, px[:, :3].reshape(H, W, 3)[::-1])
