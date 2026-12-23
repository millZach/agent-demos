"""Which thing costs the processor time of a picture?   gpu blender -b --factory-startup -t 12 -P lead/evaltime.py -- room 6330,6338 [q final]
Loads as the final does, moves the clock as the shutter does and lists how long every modifier worked (Blender's own numbers) and how long the whole scene took."""
import math, os, sys, time, collections
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))); import bpy, look, parts, film
a = look.args(); name, FR = a[0], [int(x) for x in a[1].split(",")]; q = a[2] if len(a) > 2 else "final"; O = [film.own(name, f) for f in FR]
look.empty(); look.RANGE = (math.floor(min(O)), math.ceil(max(O))); part = parts.get(name, "scene"); S = part.build(q); s = look.setup((2560, 1440), 64, blur=True, exr=True); look.SHOTS = O; part.animate(S, *look.RANGE); print(f"LOADED, memory {look.memory():.1f} GB", flush=True)
for f, own in zip(FR, O):
    if hasattr(part, "update"): part.update(S, own)
    for d in (0, -.25, .25, 0):
        u = own + d; i = math.floor(u); t = time.time(); s.frame_set(i, subframe=u - i); t1 = time.time() - t; dg = bpy.context.evaluated_depsgraph_get(); rows = collections.Counter(); n = {}
        for o in s.objects:
            e = o.evaluated_get(dg)
            for m in e.modifiers: rows[f"{o.name} / {m.name} ({m.type})"] += m.execution_time
        t = time.time(); k = sum(1 for _ in dg.object_instances); t2 = time.time() - t
        print(f"FRAME {f} {d:+.2f}: whole scene {t1:.1f} s, {k} instances listed in {t2:.1f} s; modifiers together {sum(rows.values()):.1f} s: " + "; ".join(f"{x} {v:.2f}" for x, v in rows.most_common(9)), flush=True)
    t = time.time(); s.render.filepath = "/tmp/evaltime.exr"; s.cycles.samples = 1; s.render.resolution_percentage = 25; bpy.ops.render.render(); print(f"FRAME {f}: a render with 1 sample at a quarter of the size, so nearly only getting ready: {time.time() - t:.1f} s", flush=True); s.render.use_motion_blur = False; t = time.time(); bpy.ops.render.render(); print(f"FRAME {f}: the same without blur: {time.time() - t:.1f} s", flush=True); s.render.use_motion_blur = True
print("EVAL DONE", flush=True)
