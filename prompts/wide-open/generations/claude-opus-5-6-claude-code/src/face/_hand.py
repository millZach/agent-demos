import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy, mathutils, numpy as np, look, eyes, parts, api, manbody
t = 58.9; f = round(t * 60); look.RANGE = (f, f); look.empty(); s = look.setup((1000, 750), 48); cam = look.camera(); h = api.load("final", "stranger"); parts.get("river").light(None, f, f); api.animate(h, f, f); s.frame_set(f); made = []
o = h["body"]["late"]["o"]["handR"]; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); V = np.array([v.co for v in e.data.vertices]); A = mathutils.Vector(V.mean(0)) - mathutils.Vector((0, 0, .06)); P = mathutils.Vector(np.array(eyes.eye(t)["m"])[:3, 3]); cam.location = P; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (A - P).to_track_quat("-Z", "Y"); cam.data.angle = math.radians(16); cam.data.dof.use_dof = False
print("HAND", V.min(0), V.max(0), "points", len(V), "normal check", [round(float(sum((p.normal @ (mathutils.Vector(p.center) - mathutils.Vector(V.mean(0)))) > 0 for p in list(e.data.polygons)[::7]) / (len(e.data.polygons) // 7 + 1)), 2)], [m.name for m in o.data.materials], o.data.has_custom_normals)
def go(n):
    p = f"{HERE}/out/face/hand_{n}.jpg"; look.shoot(p); made.append(p)
go("base"); os.system(f"cd {HERE}; mkdir -p look/face; cp out/face/hand_base.jpg look/face/hand.jpg")
