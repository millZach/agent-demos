"""Writes down every lamp of every world as it stands in its own world: tools/b worlds/lamps.py -> worlds/lamps.json (also prints how much of it would reach the other worlds)."""
import sys, json, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, parts, scene, wkit
from mathutils import Vector
look.empty(); look.RANGE = (2560, 2560); S = scene.build("final"); scene.animate(S, 2560, 2560); bpy.context.scene.frame_set(2560); bpy.context.view_layer.update(); J = {}
for n, H in list(S.W.items()) + [(0, dict(col=S.F.col))]:
    P = Vector(wkit.PLACE[n]); L = []
    for o in H["col"].all_objects:
        if o.type != "LIGHT": continue
        l = o.data; m = o.matrix_world; own = o.light_linking.receiver_collection; e = dict(name=o.name, type=l.type, energy=l.energy, color=list(l.color), size=getattr(l, "shadow_soft_size", getattr(l, "size", 0)), spot=[l.spot_size, l.spot_blend] if l.type == "SPOT" else None, matrix=[list(r) for r in m], shadow=l.use_shadow, people=own is not H["col"]); L.append(e)
        if e["people"]: continue
        for k, Q in wkit.PLACE.items():
            if k == n or k > 7: continue
            v = Vector(Q) - m.translation; r = v.length; E = l.energy / (4 * math.pi * r * r); c = math.degrees(v.angle(-(m.to_3x3().col[2]))) if l.type == "SPOT" else 0
            if E > .05 and (l.type != "SPOT" or c < math.degrees(l.spot_size) / 2): print(f"LEAK {o.name} of world {n} into world {k}: {E:.2f} (a sun is 3 to 9), {l.type}, angle {c:.0f}, colour {[round(x, 2) for x in l.color]}", flush=True)
    J[n] = L
json.dump(J, open("/root/work/wideopen/look/worlds/lamps.json", "w")); print("LAMPS DONE", {n: len(v) for n, v in J.items()})
