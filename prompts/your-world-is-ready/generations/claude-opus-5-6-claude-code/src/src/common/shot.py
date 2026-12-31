"""Draws any place of the film at any second.

    cd /root/worlds
    ./W -m 6 -t 4 src/common/shot.py kitchen 9.0                      960x540, 48 samples
    ./W -m 6 -t 4 src/common/shot.py kitchen 9.0 1280x720 96
    ./W -m 6 -t 4 src/common/shot.py kitchen 9.0 2560x1440 128 crop=.3,.6,.4,.7      only this piece (left,right,bottom,top), full sharpness
    ./W -m 9 -t 6 src/common/shot.py kitchen 9.0 2560x1440 512 q=still exr           final still: jpg in out, exr in raw
more words: blur (motion blur, needs keys), clay (everything grey, to judge form and light), name=xyz (file name), thr=.01 (noise limit),
            cam=die (camera of a flat place), f=2.8 (lens opening, needs focus=<metres>), save (keeps the .blend in cache/<name>),
            clip (picture for the next maker's laptop: 5 % wider, linear, to cache/clips/<name>/f<frame>.exr), clip=6.75 (the same, that second also as cache/clips/<name>.exr for all others)
several seconds in one job: city 5.0,6.75,7.4 ...

The place lives in src/<name>/scene.py: def load(sc, t, q="draft")
"""
import importlib
import os
import sys
import time

import bpy

from common import film, look


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for t in a[1].split(","):
        one([a[0], t] + a[2:])


def one(a):
    name, t = a[0], float(a[1])
    size, samples, crop, opt = (960, 540), 48, None, {}
    for w in a[2:]:
        if "=" in w:
            k, v = w.split("=", 1)
            opt[k] = v
        elif "x" in w and w[0].isdigit():
            size = tuple(int(x) for x in w.split("x"))
        elif w.isdigit():
            samples = int(w)
        else:
            opt[w] = True
    if "crop" in opt:
        crop = tuple(float(x) for x in opt["crop"].split(","))
    q = opt.get("q", "draft")
    t0 = time.time()
    sc = look.fresh()
    mod = importlib.import_module(f"{name}.scene")
    got = mod.load(sc, t, q)
    camera = opt.get("cam") or getattr(mod, "CAMERA", name)
    if callable(camera):
        camera = camera(t)
    ob = look.camera(sc, camera, t)
    if "clip" in opt:
        ob.data.lens = film.LENS / film.OVER
    if isinstance(got, dict):                                     # a place may say how its lens is set: {"fstop": 4, "focus": 1.2}
        opt = {**{k: v for k, v in got.items()}, **opt}
    fstop, focus = opt.get("f") or opt.get("fstop"), opt.get("focus")
    if fstop and focus:
        ob.data.dof.use_dof = True
        ob.data.dof.aperture_fstop, ob.data.dof.focus_distance = float(fstop), float(focus)
    if "clay" in opt:
        m = bpy.data.materials.new("CLAY")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6
        sc.view_layers[0].material_override = m
    print(f"BUILT {name} in {time.time() - t0:.0f} s", flush=True)
    if "save" in opt:
        os.makedirs(f"/root/worlds/cache/{name}", exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=f"/root/worlds/cache/{name}/shot.blend", compress=True)
    label = opt.get("name") or f"t{t:05.2f}_{size[0]}" + ("_crop" if crop else "") + ("_clay" if "clay" in opt else "") + ("_clip" if "clip" in opt else "")
    out = f"/root/worlds/out/{name}/{label}"
    look.shoot(sc, out, size, samples, float(opt.get("thr", .02 if q == "draft" else .008)), False, "blur" in opt, crop, True, 95)
    if "exr" in opt:
        os.makedirs(f"/root/worlds/raw/{name}", exist_ok=True)
        s = sc.render.image_settings
        if hasattr(s, "media_type"):
            s.media_type = "IMAGE"
        s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
        bpy.data.images["Render Result"].save_render(f"/root/worlds/raw/{name}/{label}.exr", scene=sc)
    if "clip" in opt:
        s = sc.render.image_settings
        if hasattr(s, "media_type"):
            s.media_type = "IMAGE"
        s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
        d = "/root/worlds/cache/clips"
        os.makedirs(f"{d}/{name}", exist_ok=True)
        to = [f"{d}/{name}/f{film.frame(t % film.END):05d}.exr"] + ([f"{d}/{name}.exr"] if opt["clip"] == "main" or opt["clip"] is not True and abs(float(opt["clip"]) - t) < .01 else [])
        for p in to:                                              # under another name first: somebody may be reading
            bpy.data.images["Render Result"].save_render(p + ".part.exr", scene=sc)
            os.replace(p + ".part.exr", p)
        print("CLIP", *to, flush=True)
    try:
        import resource
        print(f"PEAK {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB, all {time.time() - t0:.0f} s", flush=True)
    except ImportError:
        pass


main()
