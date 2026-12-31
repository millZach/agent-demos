"""opens a model fresh and takes its picture: ./W -m 6 -t 4 look_model.py /full/path/cat.blend cat.jpg plinth=.3 aim=x,y,z from=x,y,z lens=70 light=x,y,z watts=40"""
import sys
import time
import bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
o = dict(w.split("=", 1) for w in a[2:])
v = lambda k, d: Vector([float(x) for x in o.get(k, d).split(",")])
bpy.ops.wm.open_mainfile(filepath=a[0])                             # nothing of ours is loaded: only what is in the file
sc = bpy.context.scene
print("SCENE", sc.name, "objects", len(sc.objects), "IMAGES", [(i.name, i.filepath, bool(i.packed_file)) for i in bpy.data.images], "LIBS", len(bpy.data.libraries), "FONTS", len(bpy.data.fonts), "TEXTS", len(bpy.data.texts), "ACTIONS", len(bpy.data.actions))
for k in [k for k in o if k.startswith("turn")]:                     # turn=name,degrees : an object turned round X, to see whether it can be moved
    n, g = o[k].rsplit(",", 1); bpy.data.objects[n].rotation_euler.x += float(g) * 3.14159265 / 180
def gray(name, c):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (c, c, c, 1); b.inputs["Roughness"].default_value = .7
    return m
h = float(o.get("plinth", 0))
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -h)); bpy.context.object.data.materials.append(gray("floor", .30))
if h:
    x0, x1, y0, y1 = (float(x) for x in o["box"].split(","))
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, -h / 2)); c = bpy.context.object; c.scale = (x1 - x0, y1 - y0, h); c.data.materials.append(gray("box", .38))
def aim(ob, p, at): ob.location = p; ob.rotation_euler = (at - p).to_track_quat("-Z", "Y").to_euler()
L = bpy.data.lights.new("lamp", "AREA"); L.size, L.energy, L.color = float(o.get("size", .8)), float(o.get("watts", 40)), (1, .93, .84)
l = bpy.data.objects.new("lamp", L); sc.collection.objects.link(l); aim(l, v("light", "1.2,-1.2,1.4"), v("aim", "0,0,.12"))
C = bpy.data.cameras.new("cam"); C.lens = float(o.get("lens", 70)); cam = bpy.data.objects.new("cam", C); sc.collection.objects.link(cam); aim(cam, v("from", "1.1,-1.0,.45"), v("aim", "0,0,.12")); sc.camera = cam
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .055, .065, 1)
sc.render.engine, sc.cycles.device = "CYCLES", "CPU"                # factory settings, only the processor
sc.cycles.use_denoising, sc.cycles.denoiser, sc.cycles.denoising_use_gpu = True, "OPENIMAGEDENOISE", False
sc.render.threads_mode, sc.render.threads = "FIXED", 4
r = sc.render; r.resolution_x = r.resolution_y = int(o.get("px", 1000)); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = a[1]
sc.cycles.samples, sc.cycles.adaptive_threshold = int(o.get("samples", 256)), .01
t0 = time.time()
bpy.ops.render.render(write_still=True)
print("SECONDS", round(time.time() - t0), "DEVICE", sc.cycles.device)
print("PICTURE", a[1], flush=True)
