"""Grey clay pictures of the head, straight from the distance field. Two steps:
  py/bin/python face/clay.py us                      -> out/face/us_clay.npz
  tools/b light face/clay.py -- us front,q34,side,below 640"""
import os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np


def sculpt(who, fine, faces=("calm",)):
    import shape, muscles
    h = shape.head(who); r = shape.mesh(h, fine, 1.0 if fine < .7 else 2.2, 4 if fine < .7 else 2); os.makedirs(f"{HERE}/out/face", exist_ok=True); eyes = shape.to_world([[shape.EX, 0, 0], [-shape.EX, 0, 0]], int(who == "stranger"))
    F = muscles.fields(r["sym"], h.a); V = {f"v_{n}": (r["v"] + sum((w * F[k] for k, w in muscles.FACES[n].items()), 0 * r["v"])).astype("f4") for n in faces}
    np.savez(f"{HERE}/out/face/{who}_clay.npz", f=r["f"].astype("i4"), eyes=eyes, **V)


VIEWS = dict(front=(0, 0, .6, 24), q34=(38, 0, .6, 24), side=(90, 0, .6, 26), below=(0, -38, .6, 24), cup=(0, -8, .235, 70), cupq=(18, -25, .235, 70), above=(0, 40, .6, 24), left=(-38, 5, .6, 24), eye=(12, 0, .30, 11), mouth=(20, -8, .30, 13), nose=(30, -25, .3, 12), back=(150, 10, .6, 26), ear=(80, 5, .5, 14))
AIM = dict(eye=(.03, 0, 0), mouth=(0, 0, -.068), nose=(0, 0, -.04), ear=(0, -.08, -.007), cup=(0, 0, -.03), cupq=(0, 0, -.03))


def show(who, views, size, tag=""):
    import bpy, look, math, mathutils
    look.empty(); look.setup((size, size), 24); d = np.load(f"{HERE}/out/face/{who}_clay.npz"); s = bpy.context.scene
    faces = [k[2:] for k in d.files if k.startswith("v_")]; me = bpy.data.meshes.new("skin"); me.from_pydata((d["v_" + faces[0]] / 1000).tolist(), [], d["f"].tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); o = bpy.data.objects.new("skin", me); s.collection.objects.link(o)
    m = bpy.data.materials.new("clay"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .40, .38, 1); b.inputs["Roughness"].default_value = .55; me.materials.append(m)
    for e in d["eyes"]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.012, location=(e / 1000).tolist()); q = bpy.context.object; bpy.ops.object.shade_smooth(); mm = m.copy(); mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.7, .7, .7, 1); mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .15; q.data.materials.append(mm)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.0059, location=((e + [0, 7.0, 0]) / 1000).tolist()); q = bpy.context.object; mm = m.copy(); mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.05, .04, .03, 1); q.data.materials.append(mm)
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .55, .6, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35
    cam = look.camera()

    def light(p, size, e, col=(1, 1, 1)):
        l = bpy.data.lights.new("l", "AREA"); l.size = size; l.energy = e; l.color = col; q = bpy.data.objects.new("l", l); s.collection.objects.link(q); q.location = p; q.rotation_euler = (mathutils.Vector((0, 0, -.03)) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler()
    light((-.9, .8, .7), .35, 22); light((1.0, .5, .0), .8, 4); light((.3, -1, .6), .4, 14)
    for face, v in [(a, b) for a in faces for b in views]:
        me.vertices.foreach_set("co", (d["v_" + face] / 1000).ravel()); me.update()
        yaw, pitch, dist, fov = VIEWS[v]; a, b = math.radians(yaw), math.radians(pitch); t = mathutils.Vector(AIM.get(v, (0, -.03 if v != "back" else -.06, -.01 if v not in ("side", "back") else 0)))
        p = t + dist * mathutils.Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))); cam.location = p; cam.rotation_mode = "XYZ"; cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov)
        look.shoot(f"out/face/tmp_{who}_{face}_{v}.jpg")
    os.system(f"cd {HERE}; mkdir -p look/face; py/bin/python face/sheet.py look/face/clay_{who}{tag}.jpg " + " ".join(f"out/face/tmp_{who}_{f}_{v}.jpg" for f in faces for v in views))


if __name__ == "__main__":
    if "bpy" in sys.modules or "--python-exit-code" in sys.argv:
        import look
        a = look.args(); show(a[0], a[1].split(","), int(a[2]) if len(a) > 2 else 640, a[3] if len(a) > 3 else "")
    else:
        sculpt(sys.argv[1], float(sys.argv[2]), sys.argv[3].split(","))
