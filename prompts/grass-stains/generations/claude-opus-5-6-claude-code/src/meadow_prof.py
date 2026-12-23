"""Where memory and time go: draws one small picture for growing sets of parts and prints the process's memory after each. Arguments: frame, then sets like grass  clocks  valley  grass+clocks+valley"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow, meadow_field as field
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; f = int(A[0]); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices()
for d in P.devices: d.use = d.type == "OPTIX"
r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.samples = 1; c.use_denoising = False; r.use_persistent_data = False; r.resolution_x, r.resolution_y = 640, 360
mem = lambda: [int(l.split()[1]) / 1e6 for l in open("/proc/self/status") if l.startswith(("VmRSS", "RssAnon", "RssFile", "RssShmem"))]
meadow.light(sc); cam = field.rough_camera(meadow.CACHE); cd = bpy.data.cameras.new("c"); cd.lens = 26; cd.clip_end = 30000; co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co; co.location = cam[0][f]; co.rotation_euler = Vector(cam[1][f]).to_track_quat("-Z", "Y").to_euler()
def draw(n): t = time.time(); bpy.ops.render.render(); print(f"PROF {n}: {time.time() - t:.1f} s, memory rss/anon/file/shm {['%.2f' % m for m in mem()]}", flush=True)
draw("sky only"); draw("sky only again")
meadow.build(sc, cam, [f], "final", ("grass", "clocks", "valley")); meadow.update(f); print("PROF built", ["%.2f" % m for m in mem()], flush=True); L = [o for o in bpy.data.objects if o.name in bpy.data.collections["meadow"].objects]
for o in L: o.hide_render = True
for g in (("ground",), ("valley_land", "hedge", "tree", "hawthorn", "fence", "houses"), ("patch0", "patch1", "patch2", "patch3"), ("tuft", "litter", "tussock", "herb"), ("heads", "flower", "crumb"), ("clockstem", "clock", "clockgroup", "clockgroup_heads", "burst")):
    for o in L:
        if o.name.split(".")[0] in g: o.hide_render = False
    draw("+ " + " ".join(g))
draw("all again")
