"""Crops of any place at the size of the finished film, for looking closely without a card:
  tools/b tools/crop.py -- skin name 300:.05,.05,.25,.30@2560*64 301:... [--blur]      frame[:x0,y0,x1,y1 in parts of the picture, y down][@width of the full picture][*samples]  -> look/crop/<name>_<i>_<frame>.jpg
Everything as in src/render.py: same build, same camera, same seed."""
import os, re, sys, time; sys.path[:0] = ["/root/work/beats/src", "/root/work/beats"]
import bpy, look, parts, zoom
A = look.args(); blur = "--blur" in A; A = [x for x in A if x != "--blur"]; place, name = A[:2]; shots = []
for a in A[2:]:
    m = re.match(r"(\d+)(?::([\d.,]+))?(?:@(\d+))?(?:\*(\d+))?$", a); shots.append((int(m[1]), [float(x) for x in m[2].split(",")] if m[2] else None, int(m[3] or 1280), int(m[4] or 32)))
t = time.time(); look.empty(); fr = sorted({s[0] for s in shots}); look.RANGE = (fr[0], fr[-1]); look.SHOTS = fr; part = parts.get(place, "scene"); S = part.build("final"); s = look.setup((1280, 720), 32, blur=blur); has = lambda n: n in vars(part._m); cam = bpy.context.scene.camera or look.camera(); unit = part.UNIT
path = lambda t: zoom.view(t, unit, part.opening(t) if has("opening") else zoom.OPEN, part.focus(t) if has("focus") else None); os.makedirs(f"{look.HERE}/look/crop", exist_ok=True); print(f"LOADED {time.time() - t:.0f} s", flush=True)
for i, (f, c, w, n) in enumerate(shots):
    part.animate(S, f, f); look.key_camera(cam, path, f, f); far = zoom.distance(f / 60) / unit; cam.data.clip_start = far * 1e-3; cam.data.clip_end = max(far * 1e4, 1e4); r = s.render; r.resolution_x, r.resolution_y = w, w * 9 // 16; s.cycles.samples = n; r.use_border = r.use_crop_to_border = bool(c)
    if c: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c[0], c[2], 1 - c[3], 1 - c[1]
    if has("update"): part.update(S, f)
    if has("exposure"): s.view_settings.exposure = __import__("math").log2(max(part.exposure(f / 60), 1e-6))
    s.cycles.seed = f; look.shoot(f"look/crop/{name}_{i}_{f:04d}.jpg", f)
