"""The first frames of the next part (eye) with my golden veil in front: only to look at the join at frame 2943. Changes nothing in eye/.
  tools/b light worlds2/w2join.py -- 2943-2956 --res 480x270 --spp 16 [--out look/worlds2/ej]"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import argparse
p = argparse.ArgumentParser(); p.add_argument("frames"); p.add_argument("--res", default="480x270"); p.add_argument("--spp", type=int, default=16); p.add_argument("--out", default="look/worlds2/ej")
import bpy, look, parts
a = p.parse_args(look.args()); fr = []
for b in a.frames.split(","):
    r, _, st = b.partition(":"); lo, _, hi = r.partition("-"); fr += range(int(lo), int(hi or lo) + 1, int(st or 1))
look.empty(); look.RANGE = (min(fr), max(fr)); E = parts.get("eye", "scene"); S = E.build("rough"); s = look.setup(tuple(map(int, a.res.split("x"))), a.spp, blur=True); E.animate(S, min(fr), max(fr))                # (eye/scene.py hangs my veil on its camera itself)
for f in fr:
    getattr(E, "update", lambda *x: 0)(S, f); look.shoot(f"{a.out}{f}.jpg", f)
print(f"JOIN {len(fr)} pictures, memory {look.memory():.1f} GB")
