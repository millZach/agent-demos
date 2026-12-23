"""Pictures of my worlds, several in one go (waiting for a card takes longer than drawing):
  tools/b light worlds2/shots.py -- 4:abc 6:gh --res 960x540 --spp 32 [--t 47.3] [--q final] [--tag _x]      t = seconds; +0.2 = after we enter that world"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import argparse, importlib, time, traceback
p = argparse.ArgumentParser(); p.add_argument("what", nargs="+"); p.add_argument("--res", default="960x540"); p.add_argument("--spp", type=int, default=32); p.add_argument("--t", default="+0.05"); p.add_argument("--q", default="final"); p.add_argument("--tag", default=""); p.add_argument("--blur", action="store_true")
import bpy, look
from kit import *
import api, beings
a = p.parse_args(look.args()); bad = 0
for job in a.what:
    n, views = job.split(":"); n = int(n); t0 = time.time()
    try:
        look.empty(); beings._down.clear(); H = api.build(n, a.q); W = H["W"]; s = look.setup(tuple(map(int, a.res.split("x"))), a.spp, blur=a.blur); cam = look.camera(); mod = importlib.import_module(f"w{n}")
        for o in W.gates:
            wkit.aim_window(o, wkit.jump(wkit.pose(H["path"][-1], *H["exit"]), wkit.pose((0, 900, 0))))        # leads to nothing for now
        for i, t in enumerate(a.t.split(",")):
            f = round((way.ENTER[n] / 60 + float(t) if t[0] in "+-" else float(t)) * 60); api.animate(H, n, f, f)
            if not i: print(f"BUILT {n} in {time.time() - t0:.1f} s, points {points(W.c) + sum(points(c) for c in bpy.data.collections if c.name.startswith(W.id + '_'))}, memory {look.memory():.2f} GB", flush=True)
            if "*" in views:                                    # all places the petals can look from, on one sheet
                s.render.resolution_x, s.render.resolution_y = 480, 360; k = len(H["views"]); sheet = np.zeros((360 * math.ceil(k / 4), 480 * 4, 4), np.float32)
                for j, v in enumerate(H["views"]):
                    look.aim(cam, dict(m=np.array(v @ mathutils.Matrix.Rotation(math.pi / 2, 4, "X")), hfov=58)); look.shoot(f"worlds2/_data/v{j}.jpg", f); im = bpy.data.images.load(f"{HERE}/worlds2/_data/v{j}.jpg", check_existing=False); px = np.array(im.pixels[:], np.float32).reshape(360, 480, 4); r0 = sheet.shape[0] - 360 * (j // 4 + 1); sheet[r0:r0 + 360, 480 * (j % 4):480 * (j % 4) + 480] = px
                im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0]); im.pixels.foreach_set(sheet.ravel()); im.filepath_raw = f"{HERE}/look/worlds2/w{n}views{a.tag}.jpg"; im.file_format = "JPEG"; im.save(); s.render.resolution_x, s.render.resolution_y = map(int, a.res.split("x"))
            for v in views.replace("*", ""):
                pos, to, fov = mod.VIEWS[v]; d = np.array([0, 0, W.eye]); look.aim(cam, look_from(np.array(pos) - d, np.array(to) - d, fov)); look.shoot(f"look/worlds2/w{n}{v}{a.tag}{i or ''}.jpg", f)
    except Exception:
        traceback.print_exc(); bad = 1
sys.exit(bad)
