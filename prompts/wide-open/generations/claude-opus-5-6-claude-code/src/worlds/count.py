"""Where the points and the memory go: tools/b light worlds/count.py -- 1,2,3   (worlds to build; f = flower)"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, collections, importlib
A = look.args(); look.empty(); look.RANGE = (2580, 2580)
for n in A[0].split(","):
    m0 = look.memory(); (importlib.import_module("flower").build() if n == "f" else importlib.import_module(f"world{n}").build("final")); print(f"WORLD {n}: memory {m0:.2f} -> {look.memory():.2f} GB")
    L = []
    for me in bpy.data.meshes:
        if me.get("seen"): continue
        me["seen"] = 1; k = len(me.shape_keys.key_blocks) if me.shape_keys else 1; L.append((len(me.vertices) * k, len(me.vertices), k, me.name))
    for c in bpy.data.hair_curves:
        if not c.get("seen"): c["seen"] = 1; L.append((len(c.points), len(c.points), 0, "hair " + c.name))
    L.sort(reverse=True); print("  points", sum(x[1] for x in L), "with shapes", sum(x[0] for x in L)); [print("   ", x) for x in L[:16]]
for i in sorted(bpy.data.images, key=lambda i: -i.size[0] * i.size[1])[:14]: print("  image", i.name, tuple(i.size), i.depth, i.is_float)
