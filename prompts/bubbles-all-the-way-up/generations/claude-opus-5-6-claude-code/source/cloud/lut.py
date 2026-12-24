"""The film's own view (AgX, Medium High Contrast, no white balance) as a table, so that our program can write finished-looking pictures itself.   tools/b cpu cloud/lut.py   -> out/cloud/agx.png (65 x 65*65, 16 bit)
Entry i along each colour = 2 ** (-13 + 20 * i / 64) - 2 ** -13"""
import bpy, os, numpy as np
from world import ROOT
bpy.ops.wm.read_factory_settings(use_empty=True); n = 65; v = 2. ** (-13 + 20 * np.arange(n) / 64) - 2. ** -13; b, g, r = np.meshgrid(v, v, v, indexing="ij"); a = np.stack([r, g, b, np.ones_like(r)], -1).reshape(n * n, n, 4)[::-1].astype(np.float32)
im = bpy.data.images.new("lut", n, n * n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(a.ravel()); sc = bpy.context.scene; s = sc.view_settings; s.view_transform = "AgX"; s.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "16"; os.makedirs(f"{ROOT}/out/cloud", exist_ok=True); im.save_render(f"{ROOT}/out/cloud/agx.png", scene=sc); print("written", v[0], v[-1])
