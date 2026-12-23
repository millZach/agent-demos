"""Where the memory goes: tools/b light people/memtest.py -- frame [seats] [skip,skip]     skip: h_ hair, c_ clothes, head, tex, eye ..."""
import sys, os; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts, resource
a = look.args(); f = int(a[0]); seats = tuple(int(x) for x in a[1].split(",")) if len(a) > 1 else (2, 3, 4, 5, 6, 7, 8, 9); skip = a[2].split(",") if len(a) > 2 else []
rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e9; peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
look.empty(); look.RANGE = (f, f); print("MEM start %.2f" % rss()); people = parts.get("people"); h = people.load("final", seats=seats); print("MEM loaded %.2f" % rss()); people.animate(h, f, f); print("MEM keyed %.2f" % rss())
for (k, ph), o in h["sets"].items():
    for n, x in o.items():
        if any(n.startswith(s) for s in skip):
            x.hide_render = True; x.hide_viewport = True
if "tex" in skip:
    for i in bpy.data.images: i.scale(8, 8)
print("MEM images", [(i.name, i.size[0], i.is_float, i.depth) for i in bpy.data.images][:8], len(bpy.data.images)); look.setup((480, 270), 4); c = look.camera(); c.location = (0, 0, .8); c.rotation_euler = (1.5, 0, 0)
L = bpy.data.lights.new("s", "SUN"); bpy.context.scene.collection.objects.link(bpy.data.objects.new("s", L)); look.shoot("out/mem/t.jpg", f); print("MEM rendered, now %.2f peak %.2f skipped %s" % (rss(), peak(), skip), flush=True)
