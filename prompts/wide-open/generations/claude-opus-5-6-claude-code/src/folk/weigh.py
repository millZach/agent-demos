"""tools/b light folk/weigh.py -- who_kind ...     what the card and the program need with 0, 1, 2 ... of them (motion blur on), GB"""
import sys, math, time, subprocess, resource, os; sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, numpy as np, look, clock, parts
A = sys.argv[sys.argv.index("--") + 1:]; look.empty(); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; F = parts.get("folk"); col = bpy.data.collections.new("c"); bpy.context.scene.collection.children.link(col); s = look.setup((960, 540), 8, blur=not os.environ.get('STILL')); cam = look.camera(); cam.location = (0, 8, 1); cam.rotation_mode = "XYZ"; cam.rotation_euler = (math.pi / 2, 0, math.pi)
def card():
    r = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout; return sum(int(l.split(",")[1]) for l in r.splitlines() if l.split(",")[0].strip() == str(os.getpid())) / 1024
rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096 / 2 ** 30
for i in range(len(A) + 1):
    if i:
        k = A[i - 1]; F._m.CAST[f"x{i}"] = k; o = F.person(f"x{i}" + ("_" + k.split("_")[0] if k.startswith("us") else ""), col, i, kind=k.split("_")[1]); o.location = ((i - 2) * 1.7, 0, 0)
        if os.environ.get("BALD"):
            [bpy.data.objects.remove(h) for h in list(o.children)]; [bpy.data.hair_curves.remove(c) for c in list(bpy.data.hair_curves)]
        if os.environ.get("PLAIN"):
            [bpy.data.images.remove(im) for im in list(bpy.data.images) if im.name.startswith("folk_")]
        F.person_keys(o, np.arange(98, 104), np.arange(98, 104) / 60, .1)
    t = time.time(); look.shoot("look/folk/_w.jpg", 100); print("WEIGH", i, "people: card %.2f GB, program %.2f GB, %.1f s" % (card(), rss(), time.time() - t), flush=True)
