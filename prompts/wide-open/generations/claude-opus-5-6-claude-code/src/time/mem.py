"""How much memory and time one piece takes, in a fresh Blender:  blender -b ... -P time/mem.py -- parts frame [lit]     lit = emission of our materials counts as lamps (the old way)"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
import bpy, look, tm_path, scene
a = look.args(); f = int(a[1]); R = lambda: "/".join(f"{int(l.split()[1]) / 1048576:.2f}" for l in open("/proc/self/status") if l.startswith(("VmHWM", "VmRSS")))
look.empty(); look.RANGE = (f, f + 1); t = time.time(); S = scene.build("final", None if a[0] == "all" else a[0].split(",")); b = R(); tb = time.time() - t
if "lit" in a:
    for m in bpy.data.materials: m.cycles.emission_sampling = "AUTO"
s = look.setup((2560, 1440) if 'big' in a else (1280, 720), 64 if 'big' in a else 16, blur='blur' in a, exr='big' in a); cam = look.camera(); scene.animate(S, f, f, cam='blur' in a); s.frame_set(f); ('blur' in a) or look.aim(cam, tm_path.path(f / 60)); r = []
for w in a[2:]:
    if w.startswith("only="):
        for o in list(bpy.context.scene.objects):
            if o.name.startswith("time_us") and o.type not in ("EMPTY", "LIGHT") and not any(o.name.endswith(x) for x in w[5:].split("+")): bpy.data.objects.remove(o)
if "still" in a:
    for o in bpy.context.scene.objects:
        if o.name.startswith(("time_rope", "time_branch", "time_core")): o.cycles.use_deform_motion = False
if "stiller" in a:
    for o in bpy.context.scene.objects: o.cycles.use_motion_blur = False
if "nodof" in a: cam.data.dof.use_dof = False
if "noise" in a: s.cycles.use_denoising = False
for i in range(2): t = time.time(); s.render.filepath = "/tmp/time_mem.png"; bpy.ops.render.render(write_still=False); r.append(time.time() - t)
print(f"MEM {' '.join(a):22s} built {tb:4.1f} s {b} GB   rendered {r[0]:5.1f} s, again {r[1]:5.1f} s   {R()} GB", flush=True)
