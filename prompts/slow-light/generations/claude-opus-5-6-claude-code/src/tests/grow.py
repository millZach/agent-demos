"""How much memory does the renderer take by itself, with almost nothing in the scene?   python tools/blend.py --gpu tests/grow.py -- [--points 0] [--steps cube denoise pos linked] """
import argparse, os, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src")]
import bpy, numpy as np, look, memwatch, moments, shot
p = argparse.ArgumentParser(); p.add_argument("--steps", nargs="*", default=["plain", "denoise", "shot", "linked", "slow"]); p.add_argument("--w", type=int, default=1920); p.add_argument("--grid", type=int, default=0, help="also a grid of this many points a side"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
memwatch.start(.15); sc = look.start(); look.sun(); look.sky(); g = look.ground(30); look.camera((0, -7, 2.5), (0, 0, .8), 45); bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1)); c = bpy.context.object; sc.render.use_persistent_data = True
if a.grid: bpy.ops.mesh.primitive_grid_add(x_subdivisions=a.grid, y_subdivisions=a.grid, size=20, location=(0, 12, .1))
def draw(n):
    m = memwatch.gb(); t = time.time(); sc.render.resolution_x, sc.render.resolution_y = a.w, a.w * 9 // 16; sc.cycles.samples = 16; sc.render.filepath = f"/dev/shm/grow_{os.getpid()}.png"; sc.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); print(f"RESULT {n}: {m:.2f} -> {memwatch.gb():.2f} GB, {time.time() - t:.1f} s", flush=True)
for n in a.steps:
    if n == "plain": sc.cycles.use_denoising = False
    if n == "denoise": sc.cycles.use_denoising = True
    if n == "shot": bpy.context.view_layer.use_pass_position = True
    if n == "linked": moments.link(seen=[c])
    if n == "slow": import slowlight as SL; m, k, out = SL.material("test"); g.data.materials.clear(); g.data.materials.append(m)
    if n == "nospread": sc.cycles.debug_use_spatial_splits = False
    draw(n)
