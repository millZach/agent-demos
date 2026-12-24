"""Draws any piece of any place. On the machine:

  tools/b src/render.py -- <place> <from s> <to s> [fps=60] [size=2560x1440] [spp=128] [every=1] [piece=1/4] [out=folder] [view=jpg] [layer=all|front|back] [blur=.5] [other=things for your build]

<place> = a folder with place.py in it (core -> core/place.py), or folder/file (sketch/core). place.py has
  PLACE = "core"                  which entry of path.PLACES it follows
  def build(st, **kw): ...        makes everything this piece can see (st = src/stage.py). kw = the extra key=value words
  def update(st, f): ...          optional: called before each frame, for things that must be rebuilt
  EXPOSURE = 0.                   stops, a number or a function of t; SPP, BOUNCES, KEEP = True (keep data between frames: faster, but look for white or hollow copies)
view=jpg writes finished-looking pictures to look/<folder>/<place>_<frame>.jpg. Without it: half-float EXR, light as exposed, see-through where nothing is, to out/<place>/<frame>.exr. Frames that are there already are skipped.
AFTER='sc.cycles.use_light_tree = False' before the command changes a setting for a test, after everything is built."""
import bpy, importlib.util, os, sys, time
SEEN = set()
if os.environ.get("SEEN"): sys.addaudithook(lambda e, x: e == "open" and isinstance(x[0], str) and SEEN.add(os.path.abspath(x[0])))          # which files does this place read? (lead/save.sh)
bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
import path, stage
a = sys.argv[sys.argv.index("--") + 1:]; name, t0, t1 = a[0], float(a[1]), float(a[2]); kw = dict(x.split("=", 1) for x in a[3:]); pop = lambda k, d: kw.pop(k, d)
fps, (W, H), every, view, layer = int(pop("fps", 60)), map(int, pop("size", "2560x1440").split("x")), int(pop("every", 1)), pop("view", ""), pop("layer", "all"); piece = pop("piece", "1/1").split("/"); blur = float(pop("blur", .5)); spp = pop("spp", None); out = pop("out", None)
f = f"{ROOT}/{name}/place.py" if os.path.isdir(f"{ROOT}/{name}") else f"{ROOT}/{name}.py"; sys.path[:0] = [os.path.dirname(f), f"{ROOT}/lead"]; sp = importlib.util.spec_from_file_location(name.replace("/", "_"), f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
tag = name.replace("/", "_"); folder = name.split("/")[0]; out = out or (f"{ROOT}/look/{folder}" if view else f"{ROOT}/out/{tag}" + ("" if layer == "all" else "_" + layer)); out = out if out.startswith("/") else f"{ROOT}/{out}"; os.makedirs(out, exist_ok=True); file = lambda f: f"{out}/{tag}_{f:05d}.{view}" if view else f"{out}/{f:05d}.exr"
fr = [f for f in range(round(t0 * fps), max(round(t1 * fps), round(t0 * fps) + 1)) if f % every == 0] or [round(t0 * fps)]; i, n = int(piece[0]) - 1, int(piece[1]); fr = fr[len(fr) * i // n:len(fr) * (i + 1) // n]; fr = [f for f in fr if view or not os.path.exists(file(f))]
if not fr: print("nothing left to draw"); sys.exit(0)
t_ = time.time(); sc = setup(W, H, int(spp or getattr(m, "SPP", 128)), 0., getattr(m, "BOUNCES", 12)); st = stage.Stage(m.PLACE, fr, fps, (W, H), blur); st.camera(layer); m.build(st, **kw); r = sc.render; exec(os.environ.get("AFTER", "")); r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur; r.motion_blur_position = "CENTER"; r.use_persistent_data = bool(getattr(m, "KEEP", False)); r.film_transparent = not view
ex = getattr(m, "EXPOSURE", 0.); ex = ex if callable(ex) else (lambda t, v=ex: v)
im = r.image_settings
if view: im.file_format = "PNG" if view == "png" else "JPEG"; im.quality = 92
else: im.file_format = "OPEN_EXR"; im.color_mode, im.color_depth, im.exr_codec = "RGBA", "16", "DWAA"
print(f"{tag}: {len(fr)} frames, {fr[0]} to {fr[-1]}, built in {time.time() - t_:.1f} s", flush=True)
for f in fr:
    t = f / fps; t_ = time.time(); sc.frame_set(f); hasattr(m, "update") and m.update(st, f)
    if view: v = sc.view_settings; v.exposure = ex(t); v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = path.warm(t), path.tint(t); v.look = "AgX - High Contrast" if path.crisp(t) > .5 else "AgX - Medium High Contrast"
    else: sc.cycles.film_exposure = 2 ** ex(t)
    r.filepath = file(f) if view else file(f)[:-4] + f"_{os.getpid()}_part.exr"; bpy.ops.render.render(write_still=True)
    if not view: os.replace(r.filepath, file(f))
    print(f"FRAME {f} t {t:.2f} {time.time() - t_:.1f} s", flush=True)
if SEEN:
    SEEN |= {os.path.abspath(bpy.path.abspath(x.filepath)) for q in (bpy.data.images, bpy.data.libraries, bpy.data.fonts) for x in q if x.filepath}
    with open(f"{ROOT}/out/log/seen_{tag}.txt", "a") as q: q.write("".join(x + "\n" for x in sorted(SEEN) if x.startswith(ROOT) and os.path.isfile(x)))
