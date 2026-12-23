"""Only the sky (no water, clouds or star points), on the processor: is it the room's sky at the join?   blender -b --factory-startup -t 4 -P space/skytest.py -- OUT WIDTH FRAME...      with "room" as first frame: the room's own world with our camera"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]
import bpy, mathutils, numpy as np
import look, parts, spsky, sppath as P
A = look.args(); out, W = A[0], int(A[1]); F = [a for a in A[2:]]
look.empty(); cam = look.camera(); s = look.setup((W, W * 9 // 16), 12); s.cycles.device = "CPU"; s.cycles.denoising_use_gpu = False; s.render.threads = 4; s.render.use_persistent_data = False; ours = None
for f in F:
    who, n = (f[0], int(f[1:])) if f[0] == "r" else ("s", int(f)); e = P.eye(n / 60); t0 = time.time()
    m = mathutils.Matrix(e["m"].tolist()); cam.location = (0, 0, 0); cam.rotation_quaternion = m.to_quaternion(); cam.data.lens = 18 / np.tan(np.radians(e["hfov"]) / 2)
    if who == "r":
        env = parts.get("river", "env"); s.world = env.world(); g = bpy.data.node_groups[env.env().name] if hasattr(env.env(), "name") else None; S = parts.get("river", "sky").state(n / 60); print("room world inputs", [x.name for x in g.nodes][:40] if g else None)
        for k, v in S.items():
            q = g.nodes.get(k) if g else None
            if q is None: continue
            o = q.outputs[0]
            if q.type == "COMBXYZ":
                for i in range(3): q.inputs[i].default_value = v[i]
            elif hasattr(o.default_value, "__len__"): o.default_value = (*v, 1)[:len(o.default_value)]
            else: o.default_value = v
    else:
        if ours is None: spsky.world(); ours = s.world
        s.world = ours; spsky.dome_sharp(W); g = spsky.clock_group()
        for k, v in (("t", n / 60), ("F", spsky.flow(n / 60)), ("up", 0.0), ("drop", 1 - spsky.smooth(31.0, 32.0, n / 60)), ("join", 1 - spsky.smooth(*spsky.BLOOM, n / 60))): g.nodes[k].outputs[0].default_value = v
    s.render.filepath = f"/root/work/wideopen/{out}/{f}.jpg"; bpy.ops.render.render(write_still=True); print("sky", f, round(time.time() - t0, 1), "s", flush=True)
