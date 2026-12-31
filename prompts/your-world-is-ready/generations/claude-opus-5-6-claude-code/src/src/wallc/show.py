"""Several looks in one job (the line at the gate is long).
    ./W -m 5 -t 4 src/wallc/show.py mole snail:1600:128 stick:3200:96:crop=.3,.6,.2,.7:name=x hermit:t=20.6:seed=2:mirror
room[:width of the room in points][:samples][:at=i,j][:t=][:seed=][:crop=left,right,bottom,top in parts of the room][:name=][:hide=NAME,NAME][:keeplamp=name][:mirror][:clay][:front][:q=still][:exr][:thr=]
Pictures: out/wallc/<room>[_name].jpg"""
import importlib
import resource
import sys
import time

import bpy

from common import film, look
from common.box import FRONT, H, PX, PZ, W, copper, put

AT = dict(mole=(-1, -1), mushrooms=(-2, 0), snail=(2, 0), hermit=(-2, -1), stick=(2, -1))


def one(spec):
    w = spec.split(":")
    room, num, opt = w[0], [], {}
    for x in w[1:]:
        if "=" in x:
            opt.update([x.split("=", 1)])
        elif x.isdigit():
            num.append(int(x))
        else:
            opt[x] = True
    wide, samples = (num + [960, 48][len(num):])[:2]
    i, j = (int(v) for v in opt["at"].split(",")) if "at" in opt else AT[room]
    t, q = float(opt.get("t", 19.9)), opt.get("q", "draft")
    t0 = time.time()
    sc = look.fresh()
    mod = importlib.import_module(f"wallc.room_{room}")
    col = mod.build(t, q, int(opt.get("seed", 0)))
    for o in list(col.all_objects):
        if "hide" in opt and any(o.name.startswith(k) for k in opt["hide"].split(",")):
            o.hide_render = True
        if "keeplamp" in opt and o.type == "LIGHT" and not o.name.startswith(opt["keeplamp"]):
            o.hide_render = True
    put(sc, col, i, j, "mirror" in opt)
    copper(sc, i, j)
    ob = look.camera(sc, "wall", t)
    d, cx, cz = -ob.matrix_world.translation.y + FRONT, 0, 0
    if "front" in opt:
        look.aim(ob, (i * PX, FRONT - 3.3, j * PZ), (i * PX, 0, j * PZ))
        d, cx, cz = 3.3, i * PX, j * PZ
    grow = 1 if "front" in opt or "film" in opt else 1.7            # the same view, only with more round it, so that rooms at the edge are whole
    ob.data.lens = ob.data.lens / grow
    full = d * 2 * film.HALF * grow
    size = int(wide * full / W)
    size = (size, size * 9 // 16)
    a, b, e, f = (float(v) for v in opt["crop"].split(",")) if "crop" in opt else (-.012, 1.012, -.02, 1.02)
    x0, x1 = i * PX - W / 2 + a * W, i * PX - W / 2 + b * W
    z0, z1 = j * PZ - H / 2 + e * H, j * PZ - H / 2 + f * H
    crop = [max(0, min(1, v)) for v in ((x0 - cx) / full + .5, (x1 - cx) / full + .5, (z0 - cz) / (full * 9 / 16) + .5, (z1 - cz) / (full * 9 / 16) + .5)]
    if "clay" in opt:
        m = bpy.data.materials.new("CLAY")
        m.use_nodes = True
        sc.view_layers[0].material_override = m
    n = sum(len(o.data.vertices) for o in col.all_objects if o.type == "MESH")
    lamps = [o.name for o in col.all_objects if o.type == "LIGHT"]
    print(f"BUILT {room} in {time.time() - t0:.0f} s, {n / 1e6:.2f} M points, lamps {lamps}, holds {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB", flush=True)
    path = f"/root/worlds/{{}}/wallc/{room}" + (f"_{opt['name']}" if "name" in opt else "")
    look.shoot(sc, path.format("out"), size, samples, float(opt.get("thr", .02 if q == "draft" else .008)), False, False, crop, True, 94)
    im = bpy.data.images["Render Result"]
    s = sc.render.image_settings
    if "exr" in opt:
        s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
        im.save_render(path.format("raw") + ".exr", scene=sc)


if __name__ == "__main__":
    for a in sys.argv[sys.argv.index("--") + 1:]:
        try:
            one(a)
        except Exception:                                              # one broken room must not cost the others their turn
            import traceback
            traceback.print_exc()
