"""Several pictures of single rooms in one job (the line at the gate is long). Every word is one picture:
    ./W -m 4 -t 4 src/wall/view.py heron:19.9:-1,0:1280:64[:seed=2,front,mirror,name=x,crop=.2/.6/.3/.8,q=still,exr,clay,who=wallb]
room, second, grid place, width of the room in points, samples, more. crop = left/right/bottom/top in parts of the room."""
import importlib
import os
import shutil
import sys
import time
import traceback

import bpy

from common import box, film, look


def one(word):
    a = word.split(":")
    room, t, (i, j), wide, samples = a[0], float(a[1]), (int(v) for v in a[2].split(",")), int(a[3]), int(a[4])
    o = dict((w.split("=", 1) + [True])[:2] for w in a[5].split(",")) if len(a) > 5 else {}
    who, q, t0 = o.get("who", "wall"), o.get("q", "draft"), time.time()
    sc = look.fresh()
    mod = importlib.import_module(f"{who}.room_{room}")
    from wall import scene
    coll, seed = mod.build(t, q, int(o.get("seed", 0))), int(o.get("seed", 0))
    if "plain" not in o:                                            # with the brightness it has in the wall
        scene.gain(coll, scene.factor(room, seed))
        scene.tidy(coll, room)
    box.put(sc, coll, i, j, "mirror" in o)
    if who == "wall" or "frame" in o:
        try:
            from wall import frame
            frame.around(sc, i, j, scene.mean(room, seed))
        except ImportError:
            box.copper(sc, i, j)
    else:
        box.copper(sc, i, j)
    ob = look.camera(sc, "wall", t)
    if "front" in o:
        look.aim(ob, (i * box.PX, box.FRONT - 3.3, j * box.PZ), (i * box.PX, 0, j * box.PZ))
        d, cx, cz = 3.3, i * box.PX, j * box.PZ
    else:
        d, cx, cz = -ob.matrix_world.translation.y + box.FRONT, 0, 0
    full = d * 2 * film.HALF
    size = int(wide * full / box.W)
    size = (size, size * 9 // 16)
    x0, x1, z0, z1 = (float(v) for v in o.get("crop", "0/1/0/1").split("/"))
    X = lambda f: i * box.PX - box.PX / 2 - .04 + f * (box.PX + .08)
    Y = lambda f: j * box.PZ - box.PZ / 2 - .04 + f * (box.PZ + .08)
    crop = [max(0, min(1, v)) for v in ((X(x0) - cx) / full + .5, (X(x1) - cx) / full + .5, (Y(z0) - cz) / (full * 9 / 16) + .5, (Y(z1) - cz) / (full * 9 / 16) + .5)]
    if "clay" in o:
        m = bpy.data.materials.new("CLAY")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1)
        sc.view_layers[0].material_override = m
    print(f"BUILT {room} in {time.time() - t0:.0f} s", flush=True)
    label = o.get("name") or f"{room}_{wide}"
    look.shoot(sc, f"/root/worlds/out/wall/{label}", size, samples, .02 if q == "draft" else .008, "exr" in o, False, crop, True, 94)
    if "exr" in o:                                                  # large files live in raw
        os.makedirs("/root/worlds/raw/wall", exist_ok=True)
        shutil.move(f"/root/worlds/out/wall/{label}.exr", f"/root/worlds/raw/wall/{label}.exr")


for w in sys.argv[sys.argv.index("--") + 1:]:
    try:
        one(w)
    except Exception:
        traceback.print_exc()
