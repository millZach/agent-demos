"""The stranger where he sits, through the film's own camera and light.
  tools/b light face/manshots.py -- 3.9,4.2,4.5 960x540 32 tag [side,head,clay]
side = also from a free place in front of him; head = a close view of his head; clay = grey, no maps"""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy, mathutils
import numpy as np
import look, eyes, parts

a = look.args(); times = [float(x) for x in a[0].split(",")]; res = tuple(int(x) for x in a[1].split("x")); spp = int(a[2]); tag = a[3]; extra = a[4].split(",") if len(a) > 4 else []; made = []
import api, manbody
for t in times:
    f = round(t * 60); look.RANGE = (f, f); look.empty(); s = look.setup(res, spp); cam = look.camera(); h = api.load("final", "stranger"); parts.get("river").light(None, f, f); api.animate(h, f, f)
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0)); m = bpy.data.materials.new("floor"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.20, .13, .075, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7; bpy.context.object.data.materials.append(m)
    if "dark" in extra:                                                       # no sun: which light does it?
        [setattr(o.data, "energy", 0) for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]; [print("LIGHT", o.name, o.data.type, o.data.energy, o.data.color[:], flush=True) for o in bpy.data.objects if o.type == "LIGHT"]
    if "clay" in extra:
        c = bpy.data.materials.new("clay"); c.use_nodes = True; c.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1); bpy.context.view_layer.material_override = c
    s.frame_set(f); M = manbody.frame(t); H = mathutils.Vector(M[:3, 3])
    for v in ["film"] + [x for x in extra if x not in ("clay", "dark")]:
        if v == "film":
            look.aim(cam, eyes.eye(t))
        else:
            fw = mathutils.Vector(M[:3, 1]); fw.z = 0; fw.normalize(); r = mathutils.Vector((fw.y, -fw.x, 0)); P, A, fov = dict(side=(H + fw * 1.9 + r * .7 + mathutils.Vector((0, 0, .1)), H + mathutils.Vector((0, 0, -.32)), 42), head=(H + fw * .85 + r * .22, H + mathutils.Vector((0, 0, -.03)), 24), back=(H - fw * 1.9 + r * .9 + mathutils.Vector((0, 0, .3)), H + mathutils.Vector((0, 0, -.32)), 42))[v]
            cam.location = P; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (A - P).to_track_quat("-Z", "Y"); cam.data.angle = math.radians(fov); cam.data.dof.use_dof = False
        p = f"out/face/man_{v}_{t}{tag}.jpg"; look.shoot(p); made.append(p); cam.data.dof.use_dof = True
os.system(f"cd {HERE}; mkdir -p look/face; py/bin/python face/sheet.py look/face/man{tag}.jpg {' '.join(made)}")
