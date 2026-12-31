"""Many pictures in one job (the line at the gate is long). Same view as common/box.py.
./W -m 4 -t 4 src/wallb/pics.py giant:at=0,1:w=1000:s=48 giant:at=0,1:w=2400:s=64:crop=.3,.6,.3,.7:name=head ...
crop = left,right,bottom,top in parts of the ROOM. clay, seed=, mirror, t=19.9, q=draft|still, front, exr (keeps the EXR in raw/wallb)"""
import importlib
import resource
import sys
import time

import bpy
import numpy as np

from common import film, look
from common.card import card
from common.box import FRONT, H, PX, PZ, W, copper, put

TIME = dict(walrus=20.3, pangolin=20.3)                                     # these two stand at the edge of the picture before that
AT = dict(giant="0,1", sloth="-1,1", plant="1,1", tortoise="1,-1", walrus="-2,1", pangolin="2,1")
def check(coll):
    """nothing of a room may leave its box"""
    bad = 0
    for ob in coll.objects:
        d = ob.data
        if d is None or ob.type == "LIGHT":
            continue
        pts = d.vertices if ob.type == "MESH" else d.points
        a = np.empty(len(pts) * 3, "f4")
        pts.foreach_get("co" if ob.type == "MESH" else "position", a)
        M, o2 = ob.matrix_basis.copy(), ob
        while o2.parent:
            M = o2.parent.matrix_basis @ o2.matrix_parent_inverse @ M
            o2 = o2.parent
        M = np.array(M)
        a = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lo, hi = a.min(0), a.max(0)
        if lo[0] < -2.13 or hi[0] > 2.13 or lo[2] < -1.2 or hi[2] > 1.2 or lo[1] < 0 or not np.isfinite(a).all():
            bad += 1
            print(f"   OUT OF THE BOX: {coll.name} / {ob.name}  x {lo[0]:.2f}..{hi[0]:.2f}  y {lo[1]:.2f}..{hi[1]:.2f}  z {lo[2]:.2f}..{hi[2]:.2f}", flush=True)
    print("   box: all inside" if not bad else f"   box: {bad} objects leave it", flush=True)


todo, scenes = [], {}


def flush():
    """all pictures of all rooms in one turn of the card (seconds each)"""
    if not todo:
        return
    import os
    with card():
        for sc, path, size, samples, crop, thr, clay, aim, exr in todo:
            t0 = time.time()
            r, c, s = sc.render, sc.cycles, sc.render.image_settings
            if hasattr(s, "media_type"):
                s.media_type = "IMAGE"
            sc.camera.matrix_world = aim
            sc.view_layers[0].material_override = CLAY() if clay else None
            r.resolution_x, r.resolution_y = size
            c.samples, c.adaptive_threshold = samples, thr
            r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop
            bpy.ops.render.render(scene=sc.name)
            s.file_format, s.color_mode, s.quality = "JPEG", "RGB", 94
            tmp = f"{path}.{os.getpid()}.jpg"
            bpy.data.images["Render Result"].save_render(tmp, scene=sc)
            os.replace(tmp, path + ".jpg")
            s.file_format, s.color_depth = "OPEN_EXR", "16"
            tmp = f"/root/worlds/cache/wallb/{os.getpid()}.exr"
            bpy.data.images["Render Result"].save_render(tmp, scene=sc)
            im = bpy.data.images.load(tmp)
            a = np.empty(im.size[0] * im.size[1] * 4, "f4"); im.pixels.foreach_get(a)
            a = a.reshape(-1, 4)[:, :3] @ np.array((.2126, .7152, .0722), "f4")
            bpy.data.images.remove(im)
            if exr:
                os.makedirs("/root/worlds/raw/wallb", exist_ok=True)
                os.replace(tmp, f"/root/worlds/raw/wallb/{os.path.basename(path)}.exr")
            else:
                os.remove(tmp)
            print(f"SHOT {os.path.basename(path)} {time.time() - t0:.1f} s   light: mean {a.mean():.3f}, part above .02: {(a > .02).mean():.2f}", flush=True)
    todo.clear()


def CLAY():
    m = bpy.data.materials.get("CLAY") or bpy.data.materials.new("CLAY")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1)
    return m


first = look.fresh()
for spec in sys.argv[sys.argv.index("--") + 1:]:
    try:
        w = spec.split(":")
        room = w[0]
        o = dict(x.split("=", 1) if "=" in x else (x, "1") for x in w[1:])
        t, seed, q = float(o.get("t", TIME.get(room, 19.9))), int(o.get("seed", 0)), o.get("q", "draft")
        i, j = (int(x) for x in o.get("at", AT.get(room, "0,1")).split(","))
        key = (room, seed, q, t, i, j, "mirror" in o)
        t0 = time.time()
        if key not in scenes:
            sc = scenes[key] = bpy.data.scenes.new(f"{room} {len(scenes)}")
            look.settings(sc)
            mod = importlib.import_module(f"wallb.room_{room}")
            room_ = mod.build(t, q, seed)
            check(room_)
            put(sc, room_, i, j, "mirror" in o)
            copper(sc, i, j)
            print(f"BUILT {room} {time.time() - t0:.1f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB", flush=True)
        sc = scenes[key]
        ob = look.camera(sc, "wall", t, "CAM " + sc.name)
        d = -ob.matrix_world.translation.y + FRONT
        cx, cz = 0, 0
        if "front" in o:
            look.aim(ob, (i * PX, FRONT - 3.3, j * PZ), (i * PX, 0, j * PZ)); d = 3.3; cx, cz = i * PX, j * PZ
        full = d * 2 * film.HALF
        wide = int(o.get("w", 1000))
        size = int(wide * full / W); size = (size, size * 9 // 16)
        c = [float(x) for x in o.get("crop", "-.012,1.012,-.02,1.02").split(",")]
        x0, x1 = i * PX - W / 2 + c[0] * W, i * PX - W / 2 + c[1] * W
        z0, z1 = j * PZ - H / 2 + c[2] * H, j * PZ - H / 2 + c[3] * H
        crop = [max(0, min(1, v)) for v in ((x0 - cx) / full + .5, (x1 - cx) / full + .5, (z0 - cz) / (full * 9 / 16) + .5, (z1 - cz) / (full * 9 / 16) + .5)]
        todo.append((sc, f"/root/worlds/out/wallb/{o.get('name', room)}", size, int(o.get("s", 48)), crop, .02 if q == "draft" else .008, "clay" in o, ob.matrix_world.copy(), "exr" in o))
    except Exception:
        import traceback
        traceback.print_exc()
        print("FAILED", spec, flush=True)
flush()
