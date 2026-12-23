"""What lies behind the windows of the two outer rings, once, as panoramas for `time` (the worlds themselves are not loaded there), and one small soft panorama of each world for the light that comes through the skin of the petals (time and worlds):
WORLDS_SMALL=1 tools/b worlds/panorama.py -> tex/worlds/pano.exr, soft.exr, pano.json (all worlds loaded, about 5 GB)
Run again when the outer ring stands elsewhere (bloom.py), its windows are aimed elsewhere (scene.aim_petals, SEEN) or its worlds change."""
import sys, os, json, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import numpy as np, bpy, look, scene
W, H, OUT = 1280, 640, "/root/work/wideopen/tex/worlds/pano"
look.empty(); look.RANGE = (2508, 2510); S = scene.build("final"); s = look.setup((W, H), 48, blur=False, exr=True); scene.animate(S, 2508, 2510); s.frame_set(2509)
P = sorted([p for p in S.F.petals if p["ring"] < 2], key=lambda p: (p["ring"], p["i"])); d = bpy.data.cameras.new("round"); d.type = "PANO"; d.panorama_type = "EQUIRECTANGULAR"; d.clip_end = 20000; o = bpy.data.objects.new("round", d); s.collection.objects.link(o); s.camera = o; o.rotation_euler = (math.pi / 2, 0, 0)
A = np.zeros((H * len(P), W, 4), np.float32); J = {}
for k, p in enumerate(P):
    b = p["ob"]; o.location = list(b["w_o"]); s.render.filepath = f"/tmp/worlds_pano{k}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath); a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); A[k * H:(k + 1) * H] = a.reshape(H, W, 4); bpy.data.images.remove(im); os.remove(s.render.filepath)
    J[f"{p['ring']}_{p['i']}"] = dict({q: [float(x) for x in b[q]] for q in ("w_e", "w_k", "w_r", "w_o", "w_q")}, w_p=[float(k), float(len(P)), 0.0]); print("panorama", p["ring"], p["i"], flush=True)
for p in S.F.petals:                                        # the inner rings are not windows yet in `time`, but the light of their worlds shines through them
    if 2 <= p["ring"] < 6: J[f"{p['ring']}_{p['i']}"] = {q: [float(x) for x in p["ob"][q]] for q in ("w_e", "w_k", "w_r", "w_o", "w_q")}
w, h = 256, 128; B = np.zeros((h * 7, w, 4), np.float32); s.render.resolution_x, s.render.resolution_y = w, h
for n in range(1, 8):
    V = [v for i, v in enumerate(S.W[n]["views"]) if i not in scene.SKIP.get(n, ())]; o.location = scene.wkit.at(n, V[0]).to_translation(); s.render.filepath = f"/tmp/worlds_soft{n}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(s.render.filepath); a = np.clip(a.reshape(h, w, 4), 0, 6); k = np.exp(-.5 * (np.arange(-15, 16) / 5) ** 2); k /= k.sum()
    a = np.apply_along_axis(lambda x: np.convolve(np.concatenate([x[-15:], x, x[:15]]), k, "valid"), 1, a); a = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 15, mode="edge"), k, "valid"), 0, a); B[(n - 1) * h:n * h] = a; print("soft", n, a[..., :3].mean((0, 1)).round(2), flush=True)
B[..., 3] = 1; im = bpy.data.images.new("soft", w, h * 7, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(B.ravel()); im.file_format = "OPEN_EXR"; im.filepath_raw = os.path.dirname(OUT) + "/soft.exr"; im.save()
A[..., 3] = 1; A[..., :3] = np.clip(A[..., :3], 0, 60); os.makedirs(os.path.dirname(OUT), exist_ok=True); im = bpy.data.images.new("pano", W, H * len(P), float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(A.ravel()); im.file_format = "OPEN_EXR"; im.filepath_raw = OUT + ".exr"; im.save(); json.dump(J, open(OUT + ".json", "w"))
s.render.image_settings.file_format = "JPEG"; t = A[::3, ::3, :3]; t = np.clip(t / (1 + t), 0, 1) ** (1 / 2.2); im = bpy.data.images.new("look", t.shape[1], t.shape[0]); im.pixels.foreach_set(np.dstack([t, np.ones(t.shape[:2])]).astype(np.float32).ravel()); im.file_format = "JPEG"; im.filepath_raw = "/root/work/wideopen/look/worlds/pano.jpg"; im.save(); print("PANORAMAS DONE", f"{look.memory():.1f} GB")
