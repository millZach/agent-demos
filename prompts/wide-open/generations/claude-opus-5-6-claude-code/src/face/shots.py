"""Test pictures.  tools/b light face/shots.py -- us cup calm,wide,grin 1280x720 48 [tag] [built]
views: cup = from inside the cup, up; port = portrait at 1.1 m; q34, side, eye, mouth, skin, seat = as we see the stranger
faces: a name from muscles.FACES, or a film time such as 56.3"""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy, mathutils
import numpy as np
import look

FACES = dict(sculpt={}, calm=dict(close=.97, smile_r=.17, smile_l=.12, squint=.10, brow_r=.06), curious=dict(close=.9, brow_r=.14, brow_l=.05, smile_r=.14, smile_l=.10, squint=.08), wide=dict(close=.35, wide=1, brow_r=.75, brow_l=.62, jaw=.35), grin=dict(smile_r=1.0, smile_l=.86, teeth=.72, jaw=.14, brow_r=.25, brow_l=.2, squint=.18), laugh=dict(smile_r=1.08, smile_l=1.0, teeth=.8, jaw=1.0, squint=.45, brow_r=.1), drink=dict(close=.1, pucker=.7, jaw=.45, down=.5, smile_r=.25, smile_l=.25), nervous=dict(close=1, press=.45, smile_r=.5, smile_l=.2, worry=.7, brow_r=.6, brow_l=.5))


def lamp(name, p, to, size, e, col):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = p; o.rotation_euler = (mathutils.Vector(to) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o


def world(col, s):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s


def glow(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s; o = n.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m


def roof():
    """stand-in for the maloca seen from the cup: bright round hole, rafters, thatch"""
    s = bpy.context.scene.collection; z = 7.4; bpy.ops.mesh.primitive_circle_add(vertices=64, radius=.9, fill_type="NGON", location=(0, 0, z + .4)); bpy.context.object.data.materials.append(glow("hole", (1, .86, .62), 26))
    m = bpy.data.materials.new("wood"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.16, .075, .035, 1); b.inputs["Roughness"].default_value = .6; t = m.copy(); t.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.20, .12, .055, 1)
    bpy.ops.mesh.primitive_cone_add(vertices=56, radius1=8.6, radius2=.8, depth=6.2, end_fill_type="NOTHING", location=(0, 0, z - 2.95)); bpy.context.object.data.materials.append(t)
    for k in range(28):
        a = 2 * math.pi * k / 28; p, q = mathutils.Vector((.75 * math.cos(a), .75 * math.sin(a), z)), mathutils.Vector((8.2 * math.cos(a), 8.2 * math.sin(a), z - 6.2)); bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.075, depth=(p - q).length, location=(p + q) / 2, rotation=(p - q).to_track_quat("Z", "Y").to_euler()); bpy.context.object.data.materials.append(m)


HEADCUP = mathutils.Matrix(((-1, 0, 0, 0), (0, 0, 1, .016), (0, -1, 0, .232), (0, 0, 0, 1)))        # the face looks down (-z), its crown is at the top of the picture (+y)


def main():
    a = look.args(); who, views, faces = a[0], a[1].split(","), a[2].split(","); res = tuple(int(x) for x in (a[3] if len(a) > 3 else "960x540").split("x")); spp = int(a[4]) if len(a) > 4 else 32; tag = a[5] if len(a) > 5 else ""
    import api, acting
    look.empty(); h = api.load("final", who); s = look.setup(res, spp); cam = look.camera(); cam.rotation_mode = "XYZ"; made = []
    for v in views:
        for o in [o for o in s.collection.objects if o.type == "LIGHT"] + [o for o in s.collection.objects if o.type == "MESH"]:
            bpy.data.objects.remove(o)
        s.render.resolution_x, s.render.resolution_y = res
        if v.startswith("cup"):
            roof(); world((1.0, .62, .34), .10); lamp("brew", (-.045, .05, -.012), (0, 0, 1), .10, .30, (1, .80, .54)); lamp("hands", (-.35, -.30, .12), (0, 0, .24), .4, 1.6, (1, .84, .68)); lamp("floor", (.5, .25, -.1), (0, 0, .24), .5, 1.7, (1, .76, .52)); lamp("sky", (.7, .9, 1.4), (0, 0, .25), .7, 11, (1, .84, .62)); lamp("sky2", (-.8, .5, 1.3), (0, 0, .25), .7, 6, (.95, .86, .80)); api.place(h, HEADCUP); cam.location = (0, 0, 0); cam.rotation_euler = (math.pi, 0, 0); cam.rotation_euler = mathutils.Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1))).to_euler(); cam.rotation_euler = mathutils.Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, -1))).to_euler(); cam.data.angle = math.radians(70)
            cam.data.dof.use_dof = True; cam.data.dof.focus_distance = .215; cam.data.dof.aperture_fstop = 9; gaze = None
            if v == "cupeye":
                cam.data.angle = math.radians(20); cam.rotation_euler = (mathutils.Vector((.0315, .016, .222))).to_track_quat("-Z", "Y").to_euler()
            if v == "cupmouth":
                cam.data.angle = math.radians(24); cam.rotation_euler = (mathutils.Vector((0, -.055, .205))).to_track_quat("-Z", "Y").to_euler()
        else:
            world((.55, .62, .75), .30); api.place(h, mathutils.Matrix.Identity(4)); V = dict(port=(0, 0, 1.15, 16, (0, 0, -.02)), q34=(40, 0, 1.15, 16, (0, -.02, -.02)), side=(88, 0, 1.2, 18, (0, -.05, -.02)), eye=(8, 0, .55, 7, (.031, 0, 0)), mouth=(12, 0, .55, 8.5, (0, .02, -.068)), skin=(32, 0, .5, 9, (.03, .02, -.03)), seat=(12, 4, 1.05, 34, (0, 0, -.06)))[v]
            y, p, d, fov, at = V; y, p = math.radians(y), math.radians(p); at = mathutils.Vector(at); P = at + d * mathutils.Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); cam.location = P; cam.rotation_euler = (at - P).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov) ; cam.data.dof.use_dof = False; gaze = tuple(P)
            lamp("key", (-.9, 1.0, .7), (0, 0, -.03), .6, 26, (1, .93, .84)); lamp("fill", (1.3, .7, .1), (0, 0, -.03), 1.2, 7, (.8, .88, 1)); lamp("rim", (.6, -1.1, .7), (0, -.05, 0), .4, 9, (1, .85, .65)); lamp("rim2", (-.8, -1.0, .4), (0, -.05, 0), .4, 5, (1, .85, .65))
        for f in faces:
            val = FACES[f] if f in FACES else acting.face(who, float(f)); api.pose(h, val, gaze)
            if v.startswith("cup") and f not in FACES:
                api.place(h, np.array(HEADCUP) @ acting.tip(float(f)))
            p = f"out/face/shot_{who}_{v}_{f}{tag}.jpg"; look.shoot(p); made.append(p)
    os.system(f"cd {HERE}; mkdir -p look/face; py/bin/python face/sheet.py look/face/{who}{tag}.jpg {' '.join(made)}")


main()
