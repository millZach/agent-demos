"""Reads the heights of the real ground, with all its cracks, from straight above, so that small animals stand on it and not in it. Inside Blender, on the farm:
  python tools/blend.py --gpu --who air air/bake.py -- [ledge] [floor] [pool] [from=<project folder>]
from: the project folder whose land is read (the film's own, released one). Writes air/cache/ground_<name>.npz here. Run it again whenever the land or the walk builder's pieces change."""
import pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent; words = sys.argv[sys.argv.index("--") + 1:]; ROOT = pathlib.Path(next((w[5:] for w in words if w.startswith("from=")), HERE.parent)); sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "land"), str(ROOT / "walk")]
import bpy, numpy as np
import look, world, shot
AREAS = dict(ledge=(-4.6, 2.6, 5.0, 9.4, .004, 8.0, -1.0), floor=(-7.0, 9.0, 9.0, 27.0, .010, 8.0, -4.2), pool=(-1.6, 24.0, 8.4, 33.0, .006, 8.0, -4.2))       # x0, y0, x1, y1, spacing, camera height, ignore everything above
want = [w for w in words if "=" not in w] or list(AREAS)
t0 = time.time(); sc = look.start(); look.sun(); look.sky(); shot.land(1, ["near", "ledge", "stones"])
try: import api as walk; walk.load(("pool", "floor", "gap")); print("walk pieces in", walk.__file__)
except Exception as e: print("no walk pieces:", str(e)[:100])
print(f"land {time.time() - t0:.0f} s", flush=True); (HERE / "cache").mkdir(exist_ok=True); (HERE.parent / "out" / "flyers").mkdir(parents=True, exist_ok=True)
sc.render.use_motion_blur = False; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 0
for n in want:
    x0, y0, x1, y1, dx, top, clip = AREAS[n]; w, h = int(round((x1 - x0) / dx)), int(round((y1 - y0) / dx)); c = look.camera(((x0 + x1) / 2, (y0 + y1) / 2, top), ((x0 + x1) / 2, (y0 + y1) / 2, top - 1)); c.rotation_euler = (0, 0, 0); c.data.type = "ORTHO"; c.data.ortho_scale = max(x1 - x0, y1 - y0); c.data.sensor_fit = "HORIZONTAL" if w >= h else "VERTICAL"; c.data.clip_start = .01; c.data.clip_end = 60
    vl = bpy.context.view_layer; vl.use_pass_position = True; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.cycles.samples = 1; im = r.image_settings; im.media_type = "MULTI_LAYER_IMAGE"; im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; f = HERE.parent / "out" / "flyers" / f"bake_{n}.exr"; r.filepath = str(f); bpy.ops.render.render(write_still=True); _, P = shot.unpack(f); f.unlink(); Z = P[::-1, :, 2].astype("f4"); Z[np.abs(P[::-1]).sum(-1) < 1e-6] = 0
    ex, ey = np.abs(P[::-1, :, 0] - (x0 + (np.arange(w) + .5) * dx)[None]).max(), np.abs(P[::-1, :, 1] - (y0 + (np.arange(h) + .5) * dx)[:, None]).max(); lo, hi = float(np.nanmin(Z)), float(np.nanmax(Z)); s = 1e-4; base = round((lo + hi) / 2, 3); np.savez_compressed(HERE / "cache" / f"ground_{n}.npz", z=np.clip(np.rint((Z - base) / s), -32768, 32767).astype("i2"), scale=s, base=base, x0=x0 + dx / 2, y0=y0 + dx / 2, dx=dx); print(f"{n}: {w} x {h}, heights {lo:.2f} to {hi:.2f}, places off by at most {ex:.4f} {ey:.4f} m, {time.time() - t0:.0f} s", flush=True)
