"""Pictures of the whole wall in one job: ./W -m 8 -t 4 src/wall/wall_shots.py 19.9:1280x720:48:w199 20.6:1280x720:48:w206[:crop=a/b/c/d,q=still,exr]"""
import sys
import time
import traceback

import bpy

from common import look
from wall import scene

for w in sys.argv[sys.argv.index("--") + 1:]:
    try:
        a = w.split(":")
        t, size, n, name = float(a[0]), tuple(int(v) for v in a[1].split("x")), int(a[2]), a[3]
        o = dict((x.split("=", 1) + [True])[:2] for x in a[4].split(",")) if len(a) > 4 else {}
        t0 = time.time()
        sc = look.fresh()
        q = o.get("q", "draft")
        scene.load(sc, t, q)
        look.camera(sc, "wall", t)
        crop = tuple(float(v) for v in o["crop"].split("/")) if "crop" in o else None
        print(f"BUILT wall {t} in {time.time() - t0:.0f} s, {len(sc.collection.all_objects)} objects", flush=True)
        look.shoot(sc, f"/root/worlds/out/wall/{name}", size, n, .02 if q == "draft" else .008, False, False, crop, True, 95)
        if "exr" in o:
            s = sc.render.image_settings
            if hasattr(s, "media_type"):
                s.media_type = "IMAGE"
            s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
            bpy.data.images["Render Result"].save_render(f"/root/worlds/raw/wall/{name}.exr", scene=sc)
    except Exception:
        traceback.print_exc()
