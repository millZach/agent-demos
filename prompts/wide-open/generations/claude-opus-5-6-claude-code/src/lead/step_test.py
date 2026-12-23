"""What makes one step of light: builds a part as the final does, draws film pictures small, some of them again with single things held.
  tools/b lead/step_test.py -- time 2801,2802 OUTDIR 1280x720 base,nosuns,noday,neither
Prints how long each picture took and the mean light of nine fields, so that the cause shows in the numbers."""
import math, os, sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np
import look, parts, film
part_, fr, out, res, kinds = look.args()[:5]; F = [int(x) for x in fr.split(",")]; os.makedirs(out, exist_ok=True); look.empty()
own = {f: film.own(part_, f) for f in F}; look.RANGE = (math.floor(min(own.values())), math.ceil(max(own.values()))); part = parts.get(part_, "scene"); S = part.build("final"); s = look.setup(tuple(int(x) for x in res.split("x")), 64, blur=True, exr=True); look.SHOTS = sorted(own.values())
part.animate(S, *look.RANGE); fl = S["bud"]["flower"]; curves = lambda d: [c for l in d.animation_data.action.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
SUNS = [c for o in fl.suns for c in curves(o.data) if c.data_path == "energy"]; DAY = [c for c in curves(fl.air) if '"day"' in c.data_path]; print("curves", len(SUNS), len(DAY), [round(c.evaluate(own[F[-1]]), 6) for c in SUNS + DAY], flush=True)
keep = {id(c): [tuple(k.co) for k in c.keyframe_points] for c in SUNS + DAY}


def hold(cs, v):
    for c in cs:
        for k, (x, y) in zip(c.keyframe_points, keep[id(c)]): k.co = (x, y if v is None else v * (y if callable(v) else 1))
        c.update()


for kind in kinds.split(","):
    hold(SUNS, 0.0 if kind in ("nosuns", "neither") else None); hold(DAY, 0.0 if kind in ("noday", "neither") else None)
    for f in F:
        if kind != "base" and f == F[0]: continue
        t1 = time.time()
        if hasattr(part, "update"): part.update(S, own[f])
        s.cycles.seed = f; s.render.motion_blur_shutter = .5 * film.rate(f); i = math.floor(own[f]); s.frame_set(i, subframe=own[f] - i); p = f"{out}/{f}_{kind}.exr"; s.render.filepath = p; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p); a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], -1)[::-1, :, :3]; H, W = a.shape[:2]; bpy.data.images.remove(im)
        print(f"SEE {f} {kind:8s} {time.time() - t1:5.1f} s  mean {a.mean():.5f}  fields " + " ".join(f"{a[y * H // 3:(y + 1) * H // 3, x * W // 3:(x + 1) * W // 3].mean():.4f}" for y in range(3) for x in range(3)), flush=True)
