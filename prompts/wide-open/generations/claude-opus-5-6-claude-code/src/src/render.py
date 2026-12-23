"""Renders film frames of one part. Runs in Blender on the farm:
  tools/b src/render.py -- space 1720-1780:2 --res 1280x720 --spp 32 --out out/space            pictures for looking (jpg)
  tools/b src/render.py -- space 1720-1780 --final                                              2560x1440, raw light (exr), motion blur
  tools/b src/render.py -- worlds 3300-3380:2 --film --out out/rough2/worlds                    FILM frames (src/film.py): each shows the part at its own, maybe fractional, time


The part is a folder with a scene.py that has:
  build(q)              makes or loads everything once. q is "rough" or "final". Returns whatever the other two need.
  animate(S, f0, f1)    writes keyframes for film frames f0 to f1 (60 a second, t = f / 60), including the camera (look.key_camera). Single frames far apart
                        in one run: it is called once for each group of frames.
  update(S, f)          optional: what cannot be keyed. Called before each frame. Assign only values that changed.
look.RANGE = (first, last film frame of this run) is set before build(), so build() can load only what this stretch shows.
Frames that exist already are skipped, so a stopped job can simply run again. Until the black bars open only what they leave free is rendered."""
import argparse, math, os, sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy
import builtins, re
import look, parts

_say, FAKE = builtins.print, []                                      # a builder's stand-in must never get into the film unnoticed: what a part prints is read here


def _listen(*x, **k):
    t = " ".join(map(str, x))
    if re.search(r"stand.?in\b|traceback|\bno gas\b|\bmissing\b", t, re.I):
        FAKE.append(t.replace("\n", " ")[:200])
    _say(*x, **k)


builtins.print = _listen

p = argparse.ArgumentParser(); p.add_argument("part"); p.add_argument("frames"); p.add_argument("--res", default="1280x720"); p.add_argument("--spp", type=int, default=32)
p.add_argument("--out"); p.add_argument("--final", action="store_true"); p.add_argument("--exr", action="store_true"); p.add_argument("--blur", action="store_true"); p.add_argument("--shutter", type=float, default=.5, help="part of a film frame the shutter stays open"); p.add_argument("--q"); p.add_argument("--force", action="store_true"); p.add_argument("--whole", action="store_true", help="also what the black bars hide"); p.add_argument("--film", action="store_true", help="the frames are film frames")
a = p.parse_args(look.args())
frames = []
for bit in a.frames.split(","):
    r, _, step = bit.partition(":"); lo, _, hi = r.partition("-"); frames += range(int(lo), int(hi or lo) + 1, int(step or 1))
if a.final:
    a.res = "2560x1440" if a.res == "1280x720" else a.res; a.exr = a.blur = True; a.spp = 64 if a.spp == 32 else a.spp
q = a.q or ("final" if a.final else "rough"); out = a.out or f"out/{'final' if a.final else 'rough'}/{a.part}"; out = out if out.startswith("/") else f"{look.HERE}/{out}"; os.makedirs(out, exist_ok=True)
ext = "exr" if a.exr else "jpg"; todo = [f for f in frames if a.force or not os.path.exists(f"{out}/{f:04d}.{ext}")]
if not todo:
    print("nothing to do"); sys.exit(0)
t0 = time.time(); look.empty(); res = tuple(int(x) for x in a.res.split("x")); own, speed = {f: float(f) for f in todo}, {f: 1.0 for f in todo}
if a.film:                                                           # what the part's own clock says at a film frame, and how fast it runs there (the shutter stays open for half a film frame)
    import film
    for f in todo:
        own[f], speed[f] = film.own(a.part, f), film.rate(f)
look.RANGE = (math.floor(min(own.values())), math.ceil(max(own.values()))); part = parts.get(a.part, "scene")
S = part.build(q); s = look.setup(res, a.spp, blur=a.blur, exr=a.exr); groups = []; look.SHOTS = sorted(own.values())
for u in sorted(own.values()):
    lo, hi = math.floor(u), math.ceil(u)
    if groups and lo - groups[-1][1] <= 40:
        groups[-1][1] = hi
    else:
        groups.append([lo, hi])
for lo, hi in groups:
    part.animate(S, lo, hi)
if max(todo) < 1488 and not a.whole and res[0] * 9 == res[1] * 16:                 # behind the bars nothing is seen before 24.8 s; a margin stays for the glow
    r = s.render; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x = 0, 1; bar = (1 - 16 / 9 / 2.39) / 2 - .012; r.border_min_y, r.border_max_y = bar, 1 - bar
builtins.print = _say
for x in FAKE:
    print("NOT REAL:", x, flush=True)
if FAKE and a.final and os.environ.get("LOOSE") != "1":
    print("STOPPED: the final takes no stand-ins (LOOSE=1 lets them pass)", flush=True); sys.exit(5)
print(f"LOADED {time.time() - t0:.1f} s, memory {look.memory():.1f} GB, now {look.memory('VmRSS'):.1f}", flush=True)
for f in todo:
    t1 = time.time()
    if hasattr(part, "update"):
        part.update(S, own[f])
    s.cycles.seed = f                                                # fresh grain every frame: what the denoiser leaves melts together at 60 a second instead of standing still like dirt on a window
    if abs(s.render.motion_blur_shutter - a.shutter * speed[f]) > .002:
        s.render.motion_blur_shutter = a.shutter * speed[f]
    i = math.floor(own[f]); s.frame_set(i, subframe=own[f] - i); tmp = f"{out}/.{f:04d}.{os.getpid()}.{ext}"; s.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f"{out}/{f:04d}.{ext}")
    print(f"FRAME {f}{f' (own {own[f]:.2f})' if a.film else ''} {time.time() - t1:.1f} s, memory {look.memory():.1f} GB, now {look.memory('VmRSS'):.1f}", flush=True)
print(f"ALL DONE {len(todo)} frames in {time.time() - t0:.0f} s", flush=True)
