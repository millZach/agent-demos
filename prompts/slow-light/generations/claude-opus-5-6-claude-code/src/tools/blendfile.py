"""The scene as a Blender file for whoever wants to open it: exactly what one frame of the film is rendered from, with every picture packed inside and the walk of the eye as camera keys.
  python tools/blend.py --who lead --need-gb 16 --sec 1200 tools/blendfile.py -- --t 2.7 --out out/blend/slow_light_opening.blend
  ... --check out/blend/slow_light_opening.blend --pic out/blend/check.png        opens it again in a fresh Blender and renders a small picture of it
Only the moment --t is posed: in this world every thing is seen at its own time, and that is worked out by take/film.py for each frame. The text "read me" inside the file says so."""
import argparse, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import bpy
p = argparse.ArgumentParser(); p.add_argument("--t", type=float, default=2.7); p.add_argument("--out", default="out/blend/slow_light.blend"); p.add_argument("--w", type=int, default=1920); p.add_argument("--samples", type=int, default=64); p.add_argument("--air", default="out/air/film"); p.add_argument("--only", nargs="*"); p.add_argument("--px", type=float, default=1.0); p.add_argument("--check"); p.add_argument("--pic", default="out/blend/check.png"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:]); t0 = time.time(); say = lambda *q: print(f"[blendfile {time.time() - t0:5.1f} s]", *q, flush=True)
README = """SLOW LIGHT
A world where light travels at 4 metres a second.

This file holds one moment of the film, posed exactly as it was rendered. Press F12 for the picture.
The camera carries the whole walk (frames 1 to 750, 30 a second). The rest of the world is posed for one frame only,
because every thing here is seen at its own time: what is 20 metres away is seen as it was 5 seconds ago, and its shadow
and its image in the water have their own delays. take/film.py works that out for every frame.

To render any frame, unpack the scripts, tex and assets next to each other and run, from their folder
(the first line makes the tables of the mist and is needed only once):
  python take/mist.py --out out/air/film
  blender -b --python-exit-code 3 --python take/film.py -- --frames 82 --w 1920 --samples 64 --blur --air out/air/film --out out/mine
  python finish/run.py out/mine out/mine/png --w 1920 --air none
"""
if a.check:
    bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(a.check).resolve()), load_ui=False); import look; sc = bpy.context.scene; lost = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file and not i.packed_files]; say("opened,", len(bpy.data.objects), "objects,", f"{sum(len(m.vertices) for m in bpy.data.meshes) / 1e6:.1f} million points; pictures outside the file:", lost or "none")
    p_ = bpy.context.preferences.addons["cycles"].preferences; import os
    if os.environ.get("SL_DEVICE") == "GPU": import card; card.take() if os.environ.get("SL_CARD") == "late" else card.pick(); sc.cycles.device = "GPU"
    sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.cycles.samples = 24; im = sc.render.image_settings
    if hasattr(im, "media_type"): im.media_type = "IMAGE"
    im.file_format = "PNG"; im.color_depth = "8"; sc.render.filepath = str(pathlib.Path(a.pic).resolve()); bpy.ops.render.render(write_still=True); say("picture", a.pic); sys.exit()
import film
F = film.Film(a.w, a.samples, [q for q in (a.only or film.PARTS)], a.px, air=a.air if a.air != "none" else None, span=(a.t, a.t)); bad = getattr(F, "failed", None)
if bad: raise SystemExit("a part of the scene failed: " + ", ".join(bad))
F.blur(); F.set_time(a.t); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 750; film.say("posed")
# the camera's keys count from 0 (frame = 30 x seconds); the scene stands at this moment
n = packed = 0
for im in bpy.data.images:
    if im.source == "VIEWER" or im.type in ("RENDER_RESULT", "COMPOSITING") or im.packed_file or not im.has_data and im.source == "GENERATED" and not im.is_dirty: continue
    try: im.pack(); n += 1; packed += sum(q.packed_file.size for q in im.packed_files if q.packed_file)
    except RuntimeError as e: say("could not pack", im.name, e)
say(n, f"pictures packed, {packed / 1e6:.0f} MB")
im = sc.render.image_settings
if hasattr(im, "media_type"): im.media_type = "IMAGE"
im.file_format = "PNG"; im.color_depth = "16"; sc.render.filepath = "//slow_light_"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [q.identifier for q in type(sc.view_settings).bl_rna.properties["look"].enum_items] else sc.view_settings.look
t = bpy.data.texts.new("read me"); t.write(README)
for s in bpy.data.screens:                                                         # opens as seen through the eye, in plain grey, so that it opens on an ordinary computer
    for area in s.areas:
        for sp in area.spaces:
            if sp.type == "VIEW_3D": sp.shading.type = "SOLID"; sp.region_3d.view_perspective = "CAMERA"; sp.overlay.show_overlays = False
f = pathlib.Path(a.out).resolve(); f.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True, copy=True); say(f, f"{f.stat().st_size / 1e6:.0f} MB, {len(bpy.data.objects)} objects, {sum(len(m.vertices) for m in bpy.data.meshes) / 1e6:.1f} million points")
