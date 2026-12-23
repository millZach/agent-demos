"""The brew with several strengths of the roof's lamp, in the whole room:  tools/b maloca/cuptest.py -- 0,4182 900,1600,2600"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts

a = look.args(); F = [int(x) for x in a[0].split(",")]; W = [float(x) for x in a[1].split(",")]
look.empty(); look.RANGE = (min(F), max(F)); part = parts.get("room", "scene"); S = part.build("final"); s = look.setup((1280, 720), 32)
for f in F: part.animate(S, f, f)
l = bpy.data.objects["maloca_roof_light"].data; l.animation_data_clear()
for f in F:
    if hasattr(part, "update"): part.update(S, f)
    s.frame_set(f)
    for w in W:
        l.energy = w; look.shoot(f"look/maloca/cup_{f}_{int(w)}.jpg")
