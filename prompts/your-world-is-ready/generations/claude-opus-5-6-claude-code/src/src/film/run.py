"""run.py: draws many pictures of one place in a row. The place is built once and then only moved (common/move.py).

    cd /root/worlds
    ./W -m 8 -t 4 src/film/run.py moth 10.8 15.2 960x540 48 fps=30 q=move from=move1 jpg mp4
          -> raw/move1/moth/f#####.exr   (or .jpg), numbers of the film's own 60 pictures a second; with mp4 also out/moth/move1.mp4
    ./W -m 8 -t 4 src/film/run.py moth 14.2 14.2 480x270 16 same      the test every place has to pass: is a picture the same, whatever was drawn before it?

words: fps=60, q=still|draft|move, blur=.5 (0 = none), wide (5 % more at every side, w#####.exr, for the next maker's laptop), both (f and w), thr=.03, new (draws again what is there),
       keep (what does not change stays on the card between two pictures: much quicker for places with many things. First prove it: 'same keep' must say YES, and pictures must equal those without keep),
       at=1095-1113:6,1117-1129 (these pictures instead of the whole stretch: numbers of the 60 a second, :6 = every sixth; for looking at a hand-over),
       piece=1/3 (only this part of the pictures, for several jobs side by side), raw (no noise removal), mp4=<seconds per second of film, 1 = real speed, 4 = four times slower>, sound=<file>,
       shrink (only with wide: draws the wide pictures smaller and smaller, as the next maker's screen gets smaller in the film: film.wide(); a good half of the pixels),
       main (only the main place at the card, for pictures of more than 45 seconds: beside another job one of them would take longer than the 118 s a small place allows),
       side (only for the square: it may also use the small and the third place at the card, in turns under 70 s; rules in common/card.py)
A folder remembers with which settings its pictures were drawn (recipe_*.json: size, samples, thr, q, blur and the environment variables our code reads). A job with other settings stops
with code 7 instead of mixing two looks in one clip; the word mix allows it (raw/try never asks).
Pictures that are there already are skipped. After about 100 pictures a job ends by itself with code 0 and says "MORE": start it again (long runs of Blender have gone wrong before).
"""
import glob
import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

import bpy
import numpy as np

from common import film, look, move
from common.card import card

LIMIT = 110
TURN = (70, 240)                              # seconds of one turn at the card: second place, main place


def place(name, t, q, on_film):
    sc = look.fresh()
    mod = importlib.import_module(f"{name}.scene")
    move.begin(t, on_film)
    got = mod.load(sc, t, q)
    if "keep" in sys.argv:
        sc.render.use_persistent_data = True
    return sc, mod, got if isinstance(got, dict) else {}


def camera(sc, mod, name, t, got, wide):
    c = getattr(mod, "CAMERA", name)
    if callable(c):
        c = c(t)
    ob = look.camera(sc, c, t)
    if wide:
        ob.data.lens = film.LENS / film.OVER
    val = lambda k: got[k](t) if callable(got.get(k)) else got.get(k)
    f, d = val("fstop"), val("focus")
    if f and d:
        ob.data.dof.use_dof = True
        ob.data.dof.aperture_fstop, ob.data.dof.focus_distance = float(f), float(d)
    return ob


def camera_keys(sc, mod, name, n, got, wide):
    """three keys around the picture; before and after lie on the same smooth way"""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    ob = bpy.data.objects.get("CAM")
    if ob is not None:
        ob.animation_data_clear()
        ob.data.animation_data_clear()
    for k in (n - 1, n + 1, n):
        ob = camera(sc, mod, name, k / film.FPS, got, wide)
        ob.rotation_mode = "QUATERNION"
        p, q, _ = ob.matrix_world.decompose()
        ob.location, ob.rotation_quaternion = p, q
        ob.keyframe_insert("location", frame=k)
        ob.keyframe_insert("rotation_quaternion", frame=k)
        ob.data.keyframe_insert("lens", frame=k)
        if ob.data.dof.use_dof:
            ob.data.dof.keyframe_insert("focus_distance", frame=k)
    move._straight(ob)                                                     # Blender in the background does not hear the wish LINEAR above
    move._straight(ob.data)
    return ob


def recipe(d, src, kinds, ext, o, size, samples, thr, q, blur):
    """on 12-30 a restart without MOTH_ROOM=real drew 52 pictures of the test room into the middle of the real clip"""
    if src == "try":
        return
    names = set()
    for f in glob.glob("/root/worlds/src/*/*.py"):
        names |= set(re.findall(r"environ(?:\.get\(|\[)[\"']([A-Z_0-9]+)", open(f, errors="replace").read()))
    names -= {"OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "NUMBA_CACHE_DIR", "W_FIRST", "PATH", "HOME"}
    now = {"size": f"{size[0]}x{size[1]}", "samples": samples, "thr": thr, "q": q, "blur": blur, "raw": "raw" in o, **{k: os.environ[k] for k in sorted(names) if k in os.environ}}
    for x in kinds:
        p = f"{d}/recipe_{x}{ext[1:]}.json"
        if os.path.exists(p) and "mix" not in o:
            old = json.load(open(p))
            diff = [f"{k}: there {old.get(k, 'not set')}, now {now.get(k, 'not set')}" for k in sorted(set(old) | set(now)) if old.get(k) != now.get(k)]
            if diff:
                print(f"OTHER SETTINGS than the pictures in {d} have, nothing drawn ({'; '.join(diff)}). Correct the call, take another from=, or add the word mix.", flush=True)
                sys.stdout.flush()
                os._exit(7)
        else:
            with open(f"{p}.{os.getpid()}", "w") as f:
                json.dump(now, f)
            os.replace(f"{p}.{os.getpid()}", p)


def opening(sc, name, t, wide):
    """the reef behind its opening in the wall, after 18.75 s: only the opening is drawn, everything round it stays black (join.py lays it behind the wall's hole)"""
    r = sc.render
    r.use_border = r.use_crop_to_border = False
    if name != "reef" or wide or t < 18.76:
        return
    k = film.BOX / 2 / ((film.distance("reef", t) - film.FRONT) * film.HALF)          # half the opening against half the picture, both 16:9
    x, y = (min(1.0, k * 1.012 + 6 / v) for v in (r.resolution_x, r.resolution_y))
    r.use_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .5 - x / 2, .5 + x / 2, .5 - y / 2, .5 + y / 2


def draw(sc, path, size, samples, thr, blur, jpg, small):
    r, c, s = sc.render, sc.cycles, sc.render.image_settings
    r.resolution_x, r.resolution_y = size
    c.samples, c.adaptive_threshold = samples, thr
    r.use_motion_blur, r.motion_blur_shutter, r.motion_blur_position = blur > 0, blur or .5, "CENTER"
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    if jpg:
        s.file_format, s.color_mode, s.quality = "JPEG", "RGB", 93
    else:
        s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGBA" if os.environ.get("WALL_HOLE") else "RGB", "DWAA"
    ext = ".jpg" if jpg else ".exr"
    r.filepath = f"{path}.{os.getpid()}{ext}"
    with card(small=small):
        bpy.ops.render.render(write_still=True)
    os.replace(r.filepath, path + ext)


def second_machine(src, o):
    """g4/claims.py when this round is also being drawn on the second machine (g4/list/<round>.json is there), else nothing. Every picture then has one owner: who makes its folder in g4/claims first"""
    if "new" in o or os.getenv("G4_HERE") or not any(os.path.exists(f"/root/worlds/g4/list/{x}.json") for x in (src, src.removesuffix("_real"))):
        return None
    try:
        s = importlib.util.spec_from_file_location("g4_claims", "/root/worlds/g4/claims.py")
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    except Exception as e:
        print(f"g4/claims.py cannot be used ({e}), drawing without it", flush=True)


def ours(g, src, name, kinds, n):
    """may this job draw picture n? A trouble with the list is never a reason not to draw"""
    try:
        me = f"slow_{os.getpid()}"
        g.beat(me)
        return any([g.claim(src, name, x, n, me) for x in kinds])
    except Exception as e:
        print(f"list of the second machine: {e}", flush=True)
        return True


def done(g, src, name, kinds, n):
    for x in kinds:
        shutil.rmtree(f"{g.G}/claims/{src}/{name}/{x}{n:05d}", ignore_errors=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    name, t0, t1 = a[0], float(a[1]), float(a[2])
    size, samples, o = (960, 540), 48, {}
    for w in a[3:]:
        if "=" in w:
            k, v = w.split("=", 1)
            o[k] = v
        elif "x" in w and w[0].isdigit():
            size = tuple(int(x) for x in w.split("x"))
        elif w.isdigit():
            samples = int(w)
        else:
            o[w] = True
    fps, q, blur, thr = int(o.get("fps", 60)), o.get("q", "draft"), float(o.get("blur", .5)), float(o.get("thr", .03))
    every = film.FPS // fps
    src, jpg = o.get("from", "try"), "jpg" in o
    if name == "wall" and not jpg:
        os.environ.setdefault("WALL_HOLE", "1")                          # the reef's opening is a hole with alpha 0, join.py puts the living reef in
    d = f"/root/worlds/raw/{src}/{name}"
    os.makedirs(d, exist_ok=True)
    small = size[0] * size[1] * samples <= 2560 * 1440 * 130 and (name != "city" or "side" in o) and not (name == "wall" and t1 > 20.07 and size[0] >= 1280) and "main" not in o          # the wall from 20.1 s on has so many rooms that it needs more than 8 GB of the card: only the main place, in turns of 4 minutes
    turns = (50 if name == "city" else TURN[0]) if small else TURN[1]                          # the square beside others: its last picture has to be done after 70 s
    move.WIDE[0] = size[0]
    if "same" in o:
        return same(name, t0, q, size, samples, blur, small)
    ns = [n for n in range(round(t0 * film.FPS), round(t1 * film.FPS) + 1) if n % every == 0]
    if "at" in o:                                                        # chosen pictures instead of a whole stretch, numbers of the 60 a second: at=1095-1113:6,1117-1129
        ns = sorted({n for r in o["at"].split(",") for n in (lambda q, s: range(q[0], q[-1] + 1, s))([int(v) for v in r.split(":")[0].split("-")], int((r.split(":") + ["1"])[1]))})
    i, k = (int(x) for x in o.get("piece", "1/1").split("/"))
    mine = ns[len(ns) * (i - 1) // k:len(ns) * i // k]
    kinds = ["f", "w"] if "both" in o else ["w"] if "wide" in o else ["f"]
    ext = ".jpg" if jpg else ".exr"
    recipe(d, src, kinds, ext, o, size, samples, thr, q, blur)
    todo = [n for n in mine if "new" in o or any(not os.path.exists(f"{d}/{x}{n % film.FRAMES:05d}{ext}") for x in kinds)]
    g4 = None if jpg else second_machine(src, o)
    if g4 and todo:                                                      # what the second machine holds right now is not worth building the place for
        todo = [n for n in todo if any(not g4.fresh(f"{g4.G}/claims/{src}/{name}/{x}{n % film.FRAMES:05d}") for x in kinds)]
    if todo:
        s0 = time.time()
        sc, mod, got = place(name, todo[0] / film.FPS, q, True)
        if "raw" in o:
            sc.cycles.use_denoising = False
        move.keys(todo[0] - 1, todo[:LIMIT][-1] + 1, film.FPS, sc)
        print(f"BUILT {name} in {time.time() - s0:.0f} s: {move.says()}", flush=True)
        j, now, left = 0, todo[:LIMIT], 0
        while j < len(now):
            with card(small=small):                                      # one turn at the card: as many pictures as fit
                turn = time.time()
                longest = 0
                while j < len(now) and (j == 0 or time.time() - turn < turns) and (not small or not longest or time.time() - turn + 1.25 * longest < 112):      # small places: card.py ends a job after 118 s, so no picture begins that would not be done by then
                    n = now[j]
                    if "new" not in o and all(os.path.exists(f"{d}/{x}{n % film.FRAMES:05d}{ext}") for x in kinds) or g4 and not ours(g4, src, name, kinds, n % film.FRAMES):
                        j += 1                                           # somebody else has drawn it meanwhile, or is drawing it
                        left += 1
                        continue
                    s1 = time.time()
                    t = n / film.FPS
                    move.step(t, blur, film.FPS)
                    s2 = time.time()
                    for x in kinds:
                        camera_keys(sc, mod, name, n, got, x == "w")
                        sc.frame_set(n)
                        sz = size if x == "f" else tuple(int(round(v * film.OVER / 2)) * 2 for v in size)
                        if x == "w" and "shrink" in o and size[0] * 9 == size[1] * 16:          # in steps of 32 x 18, so that the shape stays exactly 16:9 and nothing trembles at the edges
                            m = min(sz[0] // 32, max(8, int(np.ceil(sz[0] * film.wide(name, t) / 32 - 1e-6))))
                            sz = (32 * m, 18 * m)
                        r = sc.render
                        r.resolution_x, r.resolution_y = sz
                        opening(sc, name, t, x == "w")
                        draw(sc, f"{d}/{x}{n % film.FRAMES:05d}", sz, samples, thr, blur, jpg, small)
                    if g4:
                        done(g4, src, name, kinds, n % film.FRAMES)
                    longest = max(longest, time.time() - s1)
                    if j < 3 or j % 20 == 0:
                        print(f"PICTURE {n} second {t:.2f}: moved in {s2 - s1:.1f} s, drawn in {time.time() - s2:.1f} s", flush=True)
                    j += 1
        print(f"DREW {len(now) - left} pictures in {time.time() - s0:.0f} s" + (f", {left} came from somebody else meanwhile" if left else ""), flush=True)
        if len(todo) > LIMIT:
            print("MORE to draw: start me again", flush=True)
            return
    if "mp4" in o:
        slow = 1 if o["mp4"] is True else float(o["mp4"])
        out = f"/root/worlds/out/{name}/{src}" + ("" if slow == 1 else f"_slow{slow:g}") + ".mp4"
        lst = f"{d}/list_{os.getpid()}.txt"
        have = [n for n in ns if os.path.exists(f"{d}/{kinds[0]}{n % film.FRAMES:05d}{ext}")]
        with open(lst, "w") as f:
            f.writelines(f"file '{d}/{kinds[0]}{n % film.FRAMES:05d}{ext}'\nduration {slow / fps:.6f}\n" for n in have)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst]
        if "sound" in o:
            cmd += ["-ss", str(t0), "-t", str(t1 - t0), "-i", o["sound"], "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-r", str(fps), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".part.mp4"]
        subprocess.run(cmd, check=True)
        os.replace(out + ".part.mp4", out)
        os.remove(lst)
        print(f"FILM {out}: {len(have)} of {len(ns)} pictures", flush=True)


def pixels(p):
    import OpenImageIO as oiio
    i = oiio.ImageInput.open(p)
    a = np.asarray(i.read_image(0, 0, 0, 3, oiio.FLOAT), np.float32).reshape(i.spec().height, i.spec().width, 3)
    i.close()
    return a


def same(name, t, q, size, samples, blur, small):
    """draws second t fresh, then other seconds, then t again: both must be the same picture"""
    n = round(t * film.FPS)
    sc, mod, got = place(name, t, q, True)
    sc.cycles.use_denoising = False
    move.keys(n - 91, n + 31, film.FPS, sc)
    d = f"/root/worlds/raw/same/{name}"
    os.makedirs(d, exist_ok=True)
    with card(small=small):
        for m, tag in [(n, "first"), (n - 90, "x"), (n - 31, "x"), (n + 30, "x"), (n, "again")]:
            move.step(m / film.FPS, blur, film.FPS)
            camera_keys(sc, mod, name, m, got, False)
            sc.frame_set(m)
            draw(sc, f"{d}/{tag}", size, samples, 0.0, blur, False, small)
    a, b = pixels(f"{d}/first.exr"), pixels(f"{d}/again.exr")
    e = np.abs(np.clip(a, 0, 4) - np.clip(b, 0, 4)).max(2)
    bad = e > .02
    y, x = np.nonzero(bad)
    where = f" between x {x.min()}-{x.max()}, y {y.min()}-{y.max()}" if len(x) else ""
    print(f"SAME {name} {t}: {'YES' if bad.mean() < .002 else 'NO'}, {bad.mean() * 100:.2f} % of the picture differs{where}, largest {e.max():.2f}   ({d}/first.exr, again.exr)", flush=True)


main()
