"""The film's own view (AgX) as a table, so that galaxy/draw.py can show finished-looking pictures without Blender.   tools/b cpu galaxy/lut.py   -> out/galaxy/lut.npz"""
import bpy, numpy as np, os; bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; N, LO, HI = 48, -12., 7.; ROOT = "."; os.makedirs(f"{ROOT}/out/galaxy", exist_ok=True); v = 2. ** np.linspace(LO, HI, N); v[0] = 0.
b, g, r = np.meshgrid(v, v, v, indexing="ij"); px = np.stack([r, g, b, np.ones_like(r)], -1).reshape(N, N * N, 4).astype(np.float32); im = bpy.data.images.new("t", N * N, N, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(px.ravel()); im.update(); out = {}
for k, look in (("medium", "AgX - Medium High Contrast"), ("high", "AgX - High Contrast")):
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; s = sc.render.image_settings; s.file_format = "OPEN_EXR"; s.file_format = "PNG"; s.color_mode = "RGB"; s.color_depth = "16"; f = f"{ROOT}/out/galaxy/_lut_{k}.png"; im.save_render(f, scene=sc)
    j = bpy.data.images.load(f); j.colorspace_settings.name = "Non-Color"; q = np.empty(N * N * N * 4, np.float32); j.pixels.foreach_get(q); out[k] = q.reshape(N, N, N, 4)[..., :3]; os.remove(f)
np.savez(f"{ROOT}/out/galaxy/lut.npz", lo=LO, hi=HI, **out); i = np.argmin(abs(v - .18)); print("grey .18 ->", out["medium"][i, i, i], "black", out["medium"][0, 0, 0], "white", out["medium"][-1, -1, -1])
