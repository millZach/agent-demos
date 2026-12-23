import look, bpy, math, numpy as np, world, pathlib
sc = look.start(); look.sky(); sc.view_settings.view_transform = "Raw"; sc.cycles.use_denoising = False
S = np.load(look.ROOT / "tex" / "sky_front.npy"); H, W = S.shape[:2]
for name, az, el in (("at the sun", 180 + world.SUN_AZ, 30), ("ahead", 0, 20), ("right", 90, 20), ("left", -90, 20), ("behind right", 155, 30), ("ahead right", 25, 30)):
    a, e = math.radians(az), math.radians(el); d = (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)); c = look.camera((0, 0, 0), d, 200)
    sc.render.resolution_x = sc.render.resolution_y = 16; sc.render.resolution_percentage = 100; sc.cycles.samples = 4; sc.render.image_settings.file_format = "OPEN_EXR"; p = look.ROOT / "tests" / "dir.exr"; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(p), check_existing=False); v = np.array(im.pixels[:]).reshape(-1, 4)[:, :3].mean(0); azz = (az + 180) % 360 - 180; want = S[int((90 - el) / 180 * H), int((azz + 180) / 360 * W) % W]
    print(f"{name:13s} Blender {np.round(v, 4)}  wanted {np.round(want, 4)}"); bpy.data.images.remove(im)
