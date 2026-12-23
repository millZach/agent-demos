"""Why did a picture of `eye` depend on its run? All three places are built, then single things are hidden: blender -b ... -P eye/_why.py"""
import math, os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts, film
def read(p):
    i = bpy.data.images.load(p); a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], -1)[::-1, :, 2::-1] * 255; bpy.data.images.remove(i); return a.copy()
F = [5060, 5330, 5420]; own = {f: film.own("eye", f) for f in F}; look.empty(); look.RANGE = (math.floor(own[F[0]]), math.ceil(own[F[-1]])); E = parts.get("eye", "scene"); S = E.build("rough"); s = look.setup((640, 360), 16, blur=False); look.SHOTS = sorted(own.values())
for f in F:
    E.animate(S, math.floor(own[f]), math.ceil(own[f]))
os.makedirs("out/alone/eye/why", exist_ok=True); M = S["mine"]; base = {}; big = lambda n: [o for o in M[n] if o.type != "LIGHT"]; lamp = lambda n: [o for o in M[n] if o.type == "LIGHT"]
def pic(f, name, hide=(), world=None):
    E.update(S, own[f])
    for objs in M.values():
        for o in objs:
            o.hide_render = False
    for o in hide:
        o.hide_render = True
    s.world = world or S["sky"]; u = own[f]; s.cycles.seed = f; s.frame_set(math.floor(u), subframe=u % 1); p = f"/root/work/wideopen/out/alone/eye/why/{f}_{name}.png"; s.render.image_settings.file_format = "PNG"; s.render.filepath = p; bpy.ops.render.render(write_still=True)
    a = read(p); base.setdefault(f, a); d = a - base[f]; print(f"WHY {f} {name}: mean B G R against the first {np.round(d.mean((0, 1)), 2)}, face {np.round(d[90:270, 200:440].mean((0, 1)), 2)}, difference {np.abs(d).mean():.2f}", flush=True)
g, c, p = M["great"], M["cup"], M["pour"]
for name, hide in (("all", []), ("nogreat", g), ("nopour", p), ("cuponly", g + p), ("nogreatlamps", lamp("great")), ("nopourlamps", lamp("pour")), ("nolamps", lamp("great") + lamp("pour")), ("nobodies", big("great") + big("pour"))):
    pic(5330, name, hide)
for name, hide, w in (("all", [], None), ("nocup", c, None), ("nocupnight", c, S["night"]), ("night", [], S["night"]), ("pouronly", g + c, S["night"])):
    pic(5420, name, hide, w)
print("lamps", {n: [o.name for o in lamp(n)] for n in M}, "sky", S["sky"].name)
