"""Our face in the cup as the film sees it, without roof and hands (light job). CUP=try takes face/cup_try.py instead of eye/cup.py.
  tools/b light face/cupeye.py -- 3354,3380,3398 tag [spp] [width]      -> look/face/cup_<tag>_<frame>.jpg and a sheet of the eyes"""
import os, sys
H = "/root/work/wideopen"; sys.path[:0] = [H + "/src", H + "/eye", H + "/face"]
import types, bpy, numpy as np, look, parts, path as way
a = look.args(); T = [int(x) for x in a[0].split(",")]; tag = a[1]; spp = int(a[2]) if len(a) > 2 else 32; w = int(a[3]) if len(a) > 3 else 1280
p = H + "/eye/cup.py"; cup = types.ModuleType("cup"); cup.__file__ = p; sys.modules["cup"] = cup; exec(compile(open(H + "/face/cup_try.py" if os.environ.get("CUP") == "try" else p, encoding="utf8").read(), p, "exec"), cup.__dict__); cup.THUMBS = False
get = parts.get
def only(n):
    if n == "maloca": raise LookupError(n)
    return get(n)
cup.loose = lambda *k: print("without", k)
cup.parts = type("P", (), dict(get=staticmethod(only)))
look.RANGE = (min(T), max(T)); look.empty(); sc = look.setup((w, w * 9 // 16), spp); wd = bpy.data.worlds.new("n"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[1].default_value = 0; cam = look.camera(); h = cup.build("final"); made = []
for f in T:
    cup.animate(h, f, f); way.key(cam, f, f)
    sc.frame_set(f); o = f"{H}/look/face/cup_{tag}_{f}.jpg"; look.shoot(o); made.append(o)
print(f"memory {look.memory():.2f} GB")
