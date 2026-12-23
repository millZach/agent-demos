"""Why are stars black in the full scene? One change at a time."""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]
import bpy, look
look.empty(); look.RANGE = (1925, 1926)
import scene
S = scene.build("rough"); s = look.setup((640, 360), 24); scene.animate(S, 1925, 1926); s.frame_set(1925); O = bpy.data.objects
def shot(n): look.shoot(f"look/space/probe_{n}.jpg")
shot("0_all"); s.cycles.use_denoising = False; shot("1_nodenoise"); s.camera.data.dof.use_dof = False; shot("2_nodof")
O["space clouds"].hide_render = True; shot("3_noclouds"); O["space river"].hide_render = True; shot("4_noriver"); s.cycles.use_light_tree = False; shot("5_notree")
s.cycles.transparent_max_bounces = 32; s.cycles.max_bounces = 8; shot("6_bounces")
for n in ("band", "banks"): O["space stars " + n].hide_render = True
shot("7_streamonly")
import numpy as np
d = bpy.context.evaluated_depsgraph_get(); e = O["space stars banks"].evaluated_get(d).data; print("points", len(e.points), [a.name for a in e.attributes], list(e.materials))
for k in ("pow", "radius", "col"):
    a = e.attributes.get(k)
    if a: v = np.empty(len(e.points) * (4 if k == "col" else 1), np.float32); a.data.foreach_get("color" if k == "col" else "value", v); print(k, a.data_type, a.domain, v.min(), np.median(v), v.max())
