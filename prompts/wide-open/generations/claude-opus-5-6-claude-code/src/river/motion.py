"""Does it move well?  Renders a run of film frames with a still camera, then reports how much each frame differs from the one before and the one before that.
  tools/b light river/motion.py -- 5.0 24 -14/2/40 [step] [bare] [tiles]      bare = without the stand-in room, tiles = keep a sheet of all pictures; start second, number of frames, yaw/pitch/degrees wide, frames between pictures
Flicker shows as |f2 - 2 f1 + f0| much larger than |f1 - f0|. Writes a strip: one column of the picture through time (left to right)."""
import os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/river"]
import bpy
import numpy as np
import look, eyes, api, stage
a = look.args(); t0, n = float(a[0]), int(a[1]); yw, pt, fv = (float(x) for x in a[2].split("/")); st = int(a[3]) if len(a) > 3 and a[3].isdigit() else 1; TAG = f"{t0:04.1f}"
look.empty(); look.setup((960, 400), 40); None if 'bare' in a else stage.build(False); f0 = round(t0 * 60); f1 = f0 + n * st; look.RANGE = (f0, f1); h = api.load("final"); api.light(h, f0, f1); api.animate(h, f0, f1); cam = look.camera()
look.aim(cam, dict(m=eyes.matrix(np.array([0, .05, .82]), yw, pt), hfov=fv, focus=40, fstop=8)); P = []
for i in range(n):
    p = f"look/river/mo_{TAG}_{i:03d}.jpg"; look.shoot(p, f0 + i * st); im = bpy.data.images.load(f"{look.HERE}/{p}"); v = np.empty(len(im.pixels), "f4"); im.pixels.foreach_get(v); P.append(v.reshape(400, 960, 4)[::-1, :, :3].copy()); bpy.data.images.remove(im)
P = np.array(P); d1 = np.abs(np.diff(P, axis=0)); d2 = np.abs(P[2:] - 2 * P[1:-1] + P[:-2])
for nm, r in (("sky", slice(60, 130)), ("trees", slice(130, 200)), ("water", slice(200, 270))):
    print(f"MOTION {nm}: step {d1[:, r].mean() * 255:.2f}, jitter {d2[:, r].mean() * 255:.2f}, worst step {d1[:, r].mean((1, 2, 3)).max() * 255:.2f}, brightness {np.round(P[:, r].mean((1, 2, 3))[[0, n // 2, -1]], 4)}")
x = np.concatenate([P[:, :, c] .transpose(1, 0, 2).repeat(max(1, 480 // n), 1) for c in (330, 620)], 1); im = bpy.data.images.new("s", x.shape[1], x.shape[0]); q = np.ones((*x.shape[:2], 4), "f4"); q[..., :3] = x[::-1]; im.pixels.foreach_set(q.ravel()); im.filepath_raw = f"{look.HERE}/look/river/strip_{TAG}.png"; im.file_format = "PNG"; im.save()
if 'tiles' in a:
    c = 4; T = P[:n // c * c, 60:270, 160:800]; T = np.concatenate([np.concatenate(list(T[k:k + c]), 1) for k in range(0, len(T), c)], 0); im = bpy.data.images.new("t", T.shape[1], T.shape[0]); q = np.ones((*T.shape[:2], 4), "f4"); q[..., :3] = T[::-1]; im.pixels.foreach_set(q.ravel()); im.filepath_raw = f"{look.HERE}/look/river/tiles_{TAG}.jpg"; im.file_format = "JPEG"; im.save()
for i in range(n):
    os.remove(f"{look.HERE}/look/river/mo_{TAG}_{i:03d}.jpg")
