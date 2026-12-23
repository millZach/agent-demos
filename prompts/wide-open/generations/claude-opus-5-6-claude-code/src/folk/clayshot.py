"""Grey picture of a row of meshes. tools/b light folk/clayshot.py -- in.npz out.jpg [turn] [per row] [width px]"""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/folk"]
import bpy, numpy as np, look, mathutils
from fmats import mesh
a = look.args(); d = np.load(a[0]); look.empty(); turn = math.radians(float(a[2]) if len(a) > 2 else 0); per = int(a[3]) if len(a) > 3 else 6; wpx = int(a[4]) if len(a) > 4 else 1800; C = bpy.context.scene.collection
def clay(n, c, r=.6):
    m = bpy.data.materials.new(n); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
ms = [clay("a", (.50, .36, .28)), clay("b", (.62, .58, .5), .8), clay("c", (.25, .32, .42), .8), clay("d", (.5, .2, .15), .8), clay("e", (.05, .04, .04), .4)]; n = sum(q.startswith("v") for q in d.files); rows = math.ceil(n / per); DX, DZ = 1.45, 2.75
for i in range(n):
    o = mesh(f"o{i}", d[f"v{i}"], d[f"f{i}"], None, ms, d[f"k{i}"][d[f"f{i}"][:, 0]]); C.objects.link(o); o.location = ((i % per) * -DX, 0, -(i // per) * DZ); o.rotation_euler = (0, 0, turn); q = bpy.data.objects.new("f", bpy.data.meshes.new("f")); v = np.array([[-.6, -.6, 0], [.6, -.6, 0], [.6, .6, 0], [-.6, .6, 0]], float); f = mesh(f"g{i}", v, np.array([[0, 1, 2, 3]]), None, [clay("g", (.32, .34, .36))], smooth=False); C.objects.link(f); f.location = o.location
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .62, .72, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55; l = bpy.data.lights.new("s", "SUN"); l.energy = 3.4; l.angle = .03; s = bpy.data.objects.new("s", l); C.objects.link(s); s.rotation_euler = (math.radians(50), 0, math.radians(150))
W, H = per * DX, rows * DZ; look.setup((wpx, int(wpx * H / W)), 24); c = look.camera(); mid = mathutils.Vector((-(per - 1) * DX / 2, 0, 1.12 - (rows - 1) * DZ / 2)); c.location = mid + mathutils.Vector((0, 14, .8)); c.rotation_quaternion = (mid - c.location).to_track_quat("-Z", "Y"); c.data.sensor_fit = "HORIZONTAL"; c.data.lens = 36 / (W / 14.0); look.shoot(a[1])
