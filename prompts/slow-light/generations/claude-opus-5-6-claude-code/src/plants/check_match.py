"""Numbers instead of eyes: the average colour of a kind at every level, and lamp light against slow light on both sides of 100 m.
python tools/blend.py --who plants plants/check_match.py -- knee tall clencher ..."""
import sys, pathlib, math; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from plants.stage import *
from plants import api
import world, OpenImageIO as I
sc = look.start(); look.sun(); look.sky(); look.ground(3000, -6); g = bpy.data.objects["ground"]; g.visible_camera = False; sc.render.film_transparent = True; sc.view_settings.view_transform = "Raw"; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"; sc.render.image_settings.color_mode = "RGBA"; out = pathlib.Path(__file__).parent / "cache" / "match.exr"
sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 420, 140, 40; sc.render.filepath = str(out); H = dict(knee=.5, tall=7, clencher=.1, horn=1.6, trembler=.3, tuner=.5, jack=.25, litter=.05, scribe=1.6, bob=-1.4); GAP = dict(knee=.95, tall=4.2, clencher=.55, horn=1.5, trembler=1.4, tuner=1.1, jack=1.0, litter=.6, scribe=4.2, bob=.9); NV = dict(knee=17, tall=7, clencher=8, horn=6, trembler=3, tuner=3, jack=4, litter=12, scribe=6, bob=8)
def measure(kind, level, dist, o=1):
    c = api.load(kind, level, .22)[f"{kind}_{level}"]; [q.shape_key_clear() for q in c.all_objects if q.type == "MESH" and q.data.shape_keys]; n = NV[kind]; V = np.arange(n); x = (V - (n - 1) / 2) * GAP[kind]; turn = SUNWARD if kind in ("knee", "tall") else 0.0; st = api.STEPS.get((kind, level)) if level != "near" else None; pick = V * len(st) + int(np.abs(np.array(st) - o).argmin()) if st else V; p = api.points("m", np.stack([x, 0 * x + dist, 0 * x - 6], 1), np.stack([0 * x, 0 * x, 0 * x + turn], 1), 0 * x + 1, pick, (V * .618) % 1, 0 * x, c); w = n * GAP[kind] * 1.08; cam = look.camera(tuple(world.EYE), (0, dist, H[kind] - 6), 36 * dist / w); cam.data.sensor_width = 36; bpy.ops.render.render(write_still=True)
    i = I.ImageInput.open(str(out)); s = i.spec(); a = np.array(i.read_image(0, 0, 0, 4, "float")).reshape(s.height, s.width, 4); i.close(); bpy.data.objects.remove(p); bpy.data.objects.remove(cam); al = a[..., 3].sum(); return a[..., :3].reshape(-1, 3).sum(0) / al, al / a[..., 3].size
for kind in args():
    first = None
    for level, dist in (("near", 60), ("half", 60), ("mid", 60), ("mid", 130), ("far", 130)):
        if f"{kind}_{level}" not in api.load(kind, level, .22): continue
        c, cover = measure(kind, level, dist); first = c if first is None else first; print(f"{kind:9s} {level:5s} at {dist:3d} m   colour {c[0]:.4f} {c[1]:.4f} {c[2]:.4f}   against the near one {c[0] / first[0]:.2f} {c[1] / first[1]:.2f} {c[2] / first[2]:.2f}   cover {cover:.3f}", flush=True)
out.unlink(missing_ok=True)
