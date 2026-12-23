"""Test pictures of parts of Time, several sets in one go (one wait in the queue).
  tools/b light time/shots.py -- "ribbon,sky|2100,2130|960x540|24|name" "all|2064-2235:4|960x540|20|film/p1" ...
Each set: parts (or all = what those frames need), film frames ('free x y z tx ty tz fov frame' = another camera; a-b:step), size, samples, name in look/time."""
import sys, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
try: sys.path.append("/root/work/wideopen/worlds"); import bloom
except ImportError:          # `worlds` is still building it (our way from 2390 on): pictures before that do not need it
    import types; bloom = types.ModuleType("bloom"); bloom.COME = (1e9, 1e9); bloom.light = lambda t: __import__("collections").defaultdict(lambda: 1.0); sys.modules["bloom"] = bloom; print("no worlds/bloom.py here: only frames before 2390 are right", flush=True)
import look, eyes, scene, tm_path
import numpy as np, math, time
def small():
    """Smaller sky pictures: with them everything fits a light slot (under 2 GB)."""
    import bpy
    for i in list(bpy.data.images):
        if i.name.startswith("dome"): i.filepath = look.HERE + "/space/tex/dome_small.png"; i.reload()
        elif i.name.startswith("sky"): i.scale(1536, 768)


for spec in look.args():
    parts, fr, size, spp, tag = spec.split("|"); W, H = map(int, size.split("x")); todo = []
    for v in fr.split(","):
        if v.startswith("who"):      # who n [distance] [fov]: a portrait of one of the ten, from the side we see it from, at the moment we see it
            import tm_us; q = v.split(); n = int(q[1]); D, fv = float(q[2]) if len(q) > 2 else 3.2, float(q[3]) if len(q) > 3 else 40; t, c = tm_us.SEEN[n]; h_ = np.load(f"{look.HERE}/assets/time/person_{n}.npz"); a_ = 0.0; p = tm_us.place(tm_us.KEY[n] / (tm_us.N - 1))[0] - tm_path.US; p = np.array([p[0] * math.cos(a_) - p[1] * math.sin(a_), p[0] * math.sin(a_) + p[1] * math.cos(a_), p[2] + float(h_["eye"][:, 2].mean()) * (.60 if D > 1.6 else 1.0)]) + tm_path.US; d = c - p; d /= np.linalg.norm(d); v = "free " + " ".join(f"{x:.3f}" for x in [*(p + d * D), *p, fv, round(t * 60)])
        if v.startswith("free"): todo.append(v)
        elif "-" in v: a, b = v.split("-"); b, _, st = b.partition(":"); todo += list(range(int(a), int(b) + 1, int(st or 1)))
        else: todo.append(float(v) if "." in v else int(v))
    F = [f if isinstance(f, (int, float)) else int(float(f.split()[-1])) for f in todo]; t0 = time.time(); look.empty(); look.RANGE = (int(min(F)), math.ceil(max(F)))
    try: S_ = scene.build("rough", None if parts == "all" else parts.split(",")); small(); s = look.setup((W, H), int(spp)); cam = look.camera(); print(f"built {tag} {time.time() - t0:.1f} s, memory {look.memory():.1f} GB", flush=True)
    except Exception:
        import traceback; traceback.print_exc(); continue
    if len(todo) > 24: scene.animate(S_, int(min(F)), math.ceil(max(F)), cam=False)
    for i, v in enumerate(todo):
        f = F[i]
        if isinstance(v, (int, float)): e = tm_path.path(f / 60); n = f"{f}"
        else: q = [float(x) for x in v.split()[1:]]; p, to = np.array(q[:3]), np.array(q[3:6]); d = to - p; e = dict(m=eyes.matrix(p, math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))), hfov=q[6], focus=None); n = f"free{i}_{f}"
        if len(todo) <= 24: scene.animate(S_, int(f), math.ceil(f), cam=False)
        scene.update(S_, f)
        s.frame_set(int(f), subframe=f % 1); look.aim(cam, e); look.shoot(f"look/time/{tag}_{n}.jpg")
    print(f"done {tag}, memory {look.memory():.1f} GB", flush=True)
