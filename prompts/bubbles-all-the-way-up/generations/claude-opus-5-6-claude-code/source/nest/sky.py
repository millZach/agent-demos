"""nest: what stands round the foam (the lead's cabin, window, giant planet and lamps, exactly as the place foam uses them), as one all-round picture seen from the foam's middle. Then the large bubbles mirror the same things as the small ones.
  tools/b nest/sky.py -- [size=4096] [spp=96]     -> out/nest/sky.exr, axes of the place (the picture's middle looks to +x, as Blender's Environment Texture wants it)"""
import bpy, os, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = os.environ.get("PLANCK", "."); sys.path[:0] = [f"{ROOT}/src", f"{ROOT}/lead", f"{ROOT}/foam"]
from foam import *
from move import PLACE as INTO
kw = dict(x.split("=") for x in sys.argv[sys.argv.index("--") + 1:]); W = int(kw.get("size", 4096)); t0 = time.time()
sc = setup(W, W // 2, int(kw.get("spp", 96)), 0., bounces=8); giant(); surroundings(.35, .25); bpy.context.view_layer.update(); T = Matrix([list(map(float, r)) for r in INTO])
for o in [o for o in bpy.data.objects if o.parent is None]: o.matrix_world = T @ o.matrix_world
c = bpy.data.cameras.new("all"); o = bpy.data.objects.new("all", c); sc.collection.objects.link(o); sc.camera = o; c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; c.clip_start = 1e-3; c.clip_end = 1e6; o.rotation_euler = (math.radians(90), 0, math.radians(-90))
s = sc.render.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGB"; s.color_depth = "16"; s.exr_codec = "DWAA"; sc.render.filepath = f"{ROOT}/out/nest/sky.exr"; print("scene", round(time.time() - t0, 1), "s", flush=True); bpy.ops.render.render(write_still=True)
import numpy as np, OpenImageIO as I; x = I.ImageBuf(sc.render.filepath).get_pixels(I.FLOAT)[:, :, :3]; h, w = x.shape[:2]; l = x.mean(2); print("sky", x.shape, "mean", x.mean((0, 1)).round(4), "most", l.max().round(2), "99 %", np.percentile(l, 99).round(3)); d = T.to_3x3() @ PLANET_DIR; u, v = .5 - math.atan2(d.y, d.x) / 2 / math.pi, .5 - math.asin(d.z / d.length) / math.pi; print("the planet should stand at", round(u * w), round(v * h), "and is there:", x[int(v * h), int(u * w)].round(3), "directions of the place: planet", [round(q, 3) for q in d], "sun", [round(q, 3) for q in T.to_3x3() @ SUN_DIR])
sc.view_settings.exposure = 4.4; s.file_format = "JPEG"; s.color_mode = "RGB"; bpy.data.images["Render Result"].save_render(f"{ROOT}/look/nest/sky.jpg", scene=sc)
