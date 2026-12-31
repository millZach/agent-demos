"""Distance pictures of the rough film (riders, trunks, ground), so that spray behind a rider stays behind her.
blender -b -P depth9.py -- FIRST LAST OUT [STEP]      frame numbers count from 0; writes metres as .npy"""
import bpy, sys, os, numpy as np, time
a = sys.argv[sys.argv.index("--") + 1:]; F0, F1, OUT = int(a[0]), int(a[1]), a[2]; STEP = int(a[3]) if len(a) > 3 else 1; SIZE = a[4] if len(a) > 4 else "1280x704"
sys.argv = ["x", "--", "--frames", "1-1", "--size", SIZE, "--spp", "1", "--out", "/tmp/none", "--open", "--cpu"]; os.environ["FPS"] = "48"
ns = {"__name__": "layout_scene", "__file__": "/root/collie/work/scene.py"}; sys.path.insert(0, "/root/collie/work")
exec(compile(open("/root/collie/work/scene.py").read(), "scene.py", "exec"), ns); sc = ns["sc"]; os.makedirs(OUT, exist_ok=True)
for o in bpy.data.objects:
    if o.name.startswith(("Drops", "Ferns", "Fern", "Bracken", "Salal", "Huckleberry", "Low plants", "Far ferns", "Open ", "Clods", "Litter", "Sticks", "Young", "Slim boughs", "Boughs", "Snout fur")): o.hide_render = True
c = sc.cycles; c.samples = 1; c.use_denoising = False; c.max_bounces = 0; c.pixel_filter_type = "BOX"; c.filter_width = .01; sc.render.use_motion_blur = False
vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_combined = True; im = sc.render.image_settings
try: im.media_type = "MULTI_LAYER_IMAGE"
except Exception as e: print("no media type", e)
im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"
import OpenImageIO as oiio
t0 = time.time(); n = 0
for i in range(F0, F1 + 1, STEP):
    ns["state"](i); fn = "/tmp/depth_%d.exr" % os.getpid(); sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
    f = oiio.ImageInput.open(fn); best = None; k = 0
    while f.seek_subimage(k, 0):
        s = f.spec(); ch = [j for j, x in enumerate(s.channelnames) if "Depth" in x or x.endswith(".Z") or x == "Z"]
        if ch: best = f.read_image(k, 0, ch[0], ch[0] + 1, "float")
        k += 1
    names = f.spec().channelnames; f.close(); assert best is not None, names; best = np.asarray(best).reshape(s.height, s.width); np.save("%s/%04d.npy" % (OUT, i), np.minimum(best, 500).astype(np.float32)); n += 1
    if n == 1: print("FIRST", best.shape, float(best.min()), float(np.median(best)), names, flush=True)
print("DEPTH %d pictures, %.2f s each" % (n, (time.time() - t0) / n))
