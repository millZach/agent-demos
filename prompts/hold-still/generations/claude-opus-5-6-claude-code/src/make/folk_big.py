"""one model large in brown clay under a photo-like view. args: out glb yaw_deg [skip object name parts,comma] """
import bpy, sys, os, math, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=a[1]); bpy.context.view_layer.update()
skip = a[3].split(",") if len(a) > 3 else []
S.render.engine = "CYCLES"; S.cycles.samples = 24; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); S.cycles.device = "GPU"
for d in p.devices: d.use = d.type == "OPTIX"
m = bpy.data.materials.new("b"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.12, .06, .035, 1); b.inputs["Roughness"].default_value = .5
dg = bpy.context.evaluated_depsgraph_get(); P = []; col = bpy.data.collections.new("c")
for o in list(bpy.data.objects):
    if o.type == "ARMATURE": print("ARM", o.name, len(o.data.bones), [x.name for x in o.data.bones][:60])
    if o.type != "MESH" or "Icos" in o.name or any(k in o.name for k in skip): continue
    e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); n = bpy.data.objects.new("x", me); me.materials.clear(); me.materials.append(m); me.polygons.foreach_set("material_index", [0] * len(me.polygons)); me.shade_smooth(); col.objects.link(n); P += [v.co for v in me.vertices]; print("M", o.name, len(me.polygons), sum(len(q.vertices) == 4 for q in me.polygons))
lo = [min(q[i] for q in P) for i in range(3)]; hi = [max(q[i] for q in P) for i in range(3)]; s = 2.3 / (hi[2] - lo[2]); c = mathutils.Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
for j, r in enumerate((float(a[2]), float(a[2]) + 65, float(a[2]) + 180)):
    i = bpy.data.objects.new("i", None); i.instance_type = "COLLECTION"; i.instance_collection = col; M = mathutils.Matrix.Translation(((j - 1) * 2.3, 0, 0)) @ mathutils.Matrix.Rotation(math.radians(r), 4, "Z") @ mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-c); i.matrix_world = M; S.collection.objects.link(i)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.8, .85, .9, 1); l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = 3; l.data.angle = .3; l.rotation_euler = (.7, .3, .4); S.collection.objects.link(l)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.location = (0, -15, 1.75); cam.rotation_euler = (math.radians(87.7), 0, 0); cam.data.lens = 72; S.render.resolution_x = 1900; S.render.resolution_y = 660; S.view_settings.exposure = .6
S.render.image_settings.file_format = "JPEG"; S.render.filepath = os.path.abspath(a[0]); bpy.ops.render.render(write_still=True)
