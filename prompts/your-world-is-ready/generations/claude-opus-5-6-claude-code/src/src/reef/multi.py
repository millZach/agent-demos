"""Several pictures in one job (the gate is often crowded). Same words as common/shot.py, joined with ":".
    ./W -m 4 -t 3 src/reef/multi.py 16.7:1280x720:48 16.7:2560x1440:64:crop=.1,.4,0,.4:name=eye 18.2:1280x720:48:exr"""
import importlib
import os
import sys
import time

import bpy

from common import film, look, move
from reef import scene


def main():
    last = None
    for job in sys.argv[sys.argv.index("--") + 1:]:
        if job.startswith("after="):                              # after=log,log: builders that stand before us in the line must be done
            t0 = time.time()
            for f in job[6:].split(","):
                f = f"/root/worlds/cache/reef/{f}.log"
                while os.path.exists(f) and time.time() - t0 < 400 and "W done" not in open(f).read():
                    time.sleep(1)
            continue
        w = job.split(":")
        t, size, samples, crop, o = float(w[0]), (960, 540), 48, None, {}
        for k in w[1:]:
            if "=" in k:
                a, b = k.split("=", 1); o[a] = b
            elif "x" in k and k[0].isdigit():
                size = tuple(int(q) for q in k.split("x"))
            elif k.isdigit():
                samples = int(k)
            else:
                o[k] = True
        if "crop" in o:
            crop = tuple(float(q) for q in o["crop"].split(","))
        q = o.get("q", "draft")
        try:
            if last != (t, q):
                t0 = time.time()
                sc = look.fresh()
                move.begin(t)
                got = scene.load(sc, t, q)
                ob = look.camera(sc, "reef", t)
                if got:
                    ob.data.dof.use_dof = True
                    ob.data.dof.aperture_fstop, ob.data.dof.focus_distance = got["fstop"], got["focus"]
                print(f"BUILT {t} in {time.time() - t0:.0f} s", flush=True)
                last = (t, q)
            if "look" in o:                                       # look=x,y,z,ax,ay,az,lens: a camera of my own for checking
                v = [float(k) for k in o["look"].split(",")]
                look.aim(ob, v[:3], v[3:6]); ob.data.lens = v[6]; ob.data.dof.use_dof = False
                last = None
            sc.view_layers[0].material_override = None
            if "clay" in o:
                m = bpy.data.materials.new("CLAY"); m.use_nodes = True
                sc.view_layers[0].material_override = m
            name = o.get("name") or f"t{t:05.2f}_{size[0]}" + ("_crop" if crop else "")
            look.shoot(sc, f"/root/worlds/out/reef/{name}", size, samples, float(o.get("thr", .02 if q == "draft" else .008)), False, False, crop, True, 95)
            if "exr" in o:
                s = sc.render.image_settings
                s.media_type = "IMAGE"
                s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
                bpy.data.images["Render Result"].save_render(f"/root/worlds/raw/reef/{name}.exr", scene=sc)
        except Exception:
            import traceback
            traceback.print_exc()
            last = None
    import resource
    print(f"PEAK {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB", flush=True)


main()
