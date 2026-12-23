"""Renders film frames of one place, with the film's own camera. Runs in Blender on the farm:
  tools/b src/render.py -- blood 600-780:4 --res 1280x720 --spp 32                pictures for looking (jpg) in out/rough/blood
  tools/b src/render.py -- blood 600-780 --final                                   2560x1440, raw light with alpha (exr), motion blur, in out/final/blood
  tools/b src/render.py -- blood 600-780:2 --exr --blur --res 1280x720 --spp 24 --out out/r1/blood     for a moving test (src/film.py joins and finishes exr files)
A place is a folder with a scene.py that has:
  UNIT                  metres per Blender unit (all of the film's camera follows from it)
  build(q)              makes or loads everything once, q is "rough" or "final". Returns whatever the others need.
  animate(S, f0, f1)    writes keyframes for film frames f0 to f1 (60 a second, t = f / 60). NOT the camera, that is keyed here. Frames far apart in one run: called once for each group.
  update(S, f)          optional: what cannot be keyed, called before each frame. Assign only values that changed.
  opening(t), focus(t)  optional: radius of the lens opening / distance (default zoom.OPEN), and focus distance in METRES from the camera (default: the target)
  SPP                   optional: samples for the final, if this place needs more than 64
  exposure(t)           optional: factor on the light of the finished picture, for judging only; src/film.py reads it too
look.RANGE = (first, last film frame of this run) is set before build(), so build() can load only what this stretch shows. Existing frames are skipped (--force does them again).
Where nothing is, the picture stays transparent: that is how an opening shows the next place (src/film.py lays the places over each other)."""
import argparse, os, sys, time
sys.path[:0] = ["/root/work/beats/src", "/root/work/beats"]
import bpy
import look, parts, zoom

p = argparse.ArgumentParser(); p.add_argument("part"); p.add_argument("frames"); p.add_argument("--res", default="1280x720"); p.add_argument("--spp", type=int, default=32)
p.add_argument("--out"); p.add_argument("--final", action="store_true"); p.add_argument("--exr", action="store_true"); p.add_argument("--blur", action="store_true"); p.add_argument("--q"); p.add_argument("--force", action="store_true"); p.add_argument("--file", default="scene")
p.add_argument("--png", action="store_true"); a = p.parse_args(look.args()); frames = []
for bit in a.frames.split(","):
    r, _, step = bit.partition(":"); lo, _, hi = r.partition("-"); frames += range(int(lo), int(hi or lo) + 1, int(step or 1))
if a.final:
    a.res = "2560x1440" if a.res == "1280x720" else a.res; a.exr = a.blur = True; a.spp = 64 if a.spp == 32 else a.spp
q = a.q or ("final" if a.final else "rough"); out = a.out or f"out/{'final' if a.final else 'rough'}/{a.part}"; out = out if out.startswith("/") else f"{look.HERE}/{out}"; os.makedirs(out, exist_ok=True)
ext = "exr" if a.exr else "png" if a.png else "jpg"; todo = [f for f in frames if a.force or not os.path.exists(f"{out}/{f:04d}.{ext}")]
if not todo:
    print("nothing to do"); sys.exit(0)
t0 = time.time(); look.empty(); res = tuple(int(x) for x in a.res.split("x")); look.RANGE = (min(todo), max(todo)); look.SHOTS = sorted(todo); part = parts.get(a.part, a.file); S = part.build(q); s = look.setup(res, max(a.spp, vars(part._m).get("SPP", 0)) if a.final else a.spp, blur=a.blur, exr=a.exr)
if a.png:
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
has = lambda n: n in vars(part._m)
cam = bpy.context.scene.camera or look.camera(); unit = part.UNIT; path = lambda t: zoom.view(t, unit, part.opening(t) if has("opening") else zoom.OPEN, part.focus(t) if has("focus") else None); groups = []
for f in look.SHOTS:
    if groups and f - groups[-1][1] <= 40:
        groups[-1][1] = f
    else:
        groups.append([f, f])
for lo, hi in groups:
    part.animate(S, lo, hi); look.key_camera(cam, path, lo, hi)
print(f"LOADED {time.time() - t0:.1f} s, memory {look.memory():.1f} GB, now {look.memory('VmRSS'):.1f}", flush=True)
for f in todo:
    t1 = time.time(); far = zoom.distance(f / 60) / unit; cam.data.clip_start = far * 1e-3; cam.data.clip_end = max(far * 1e4, 1e4)          # from this frame alone: a picture must not depend on the run it is drawn in
    if has("update"):
        part.update(S, f)
    if has("exposure") and not a.exr:
        s.view_settings.exposure = __import__("math").log2(max(part.exposure(f / 60), 1e-6))
    s.cycles.seed = f + int(os.environ.get("SEED_ADD", 0)); s.frame_set(f); tmp = f"{out}/.{f:04d}.{os.getpid()}.{ext}"; s.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f"{out}/{f:04d}.{ext}")
    print(f"FRAME {f} {time.time() - t1:.1f} s, memory {look.memory():.1f} GB, now {look.memory('VmRSS'):.1f}", flush=True)
print(f"ALL DONE {len(todo)} frames in {time.time() - t0:.0f} s", flush=True)
