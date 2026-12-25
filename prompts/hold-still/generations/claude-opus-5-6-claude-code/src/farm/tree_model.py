"""tree_model.py   (blender -b -P tree_model.py) writes our own General Sherman Tree of today, trunk and crown, as one Blender file with everything inside: out/models/general-sherman-tree.blend"""
import bpy, os, math, time
S = "/root/work/holdstill/share/"; O = "/root/work/holdstill/out/models"; os.makedirs(O, exist_ok=True); t0 = time.time()
bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene; sc.name = "General Sherman Tree"
for f, names in (("trunk_today", ["trunk_today"]), ("green_crown_today_dense", ["green_crown_today"])):
    with bpy.data.libraries.load(S + f + ".blend") as (a, b): print(f, a.collections); b.collections = [c for c in a.collections if c in names]
    for c in b.collections: sc.collection.children.link(c); print(c.name, len(c.all_objects))
# the trunk of the film has 1.7 million points; fewer keep the file under 100 MB
import sys
K = dict(x.split("=") for x in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])); r = float(K.get("trunk", .30))
if r < 1:
    o = bpy.data.objects["trunk"]; o.data = o.data.copy() if o.data.users > 1 else o.data; n0 = len(o.data.vertices); m = o.modifiers.new("fewer", "DECIMATE"); m.ratio = r; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); d = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.remove(m); o.data = d; print("trunk", n0, "->", len(d.vertices), "points", [x.name if x else None for x in d.materials])
for i in bpy.data.images:
    i.filepath = bpy.path.abspath(i.filepath)
    h = "/root/work/holdstill/half/" + os.path.basename(i.filepath)
    h = h if os.path.exists(h) else h[:-4] + ".jpg"
    if os.path.exists(h): i.filepath = h; i.reload()      # height pictures at half size, still 16 bit (Blender would write them as 32 bit)
    elif max(i.size) > 2048: i.scale(i.size[0] // 2, i.size[1] // 2)
    if i.filepath.lower().endswith(".png") and not i.is_float and i.colorspace_settings.name == "sRGB":      # colour pictures as JPEG when they are packed again, heights stay as they are
        i.file_format = "JPEG"
    i.pack(); print("picture", i.name, tuple(i.size), round(sum(k.packed_file.size for k in i.packed_files) / 1e6, 1), "MB")
    i.filepath = "//" + os.path.basename(i.filepath)
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; n = w.node_tree.nodes; n.clear(); s = n.new("ShaderNodeTexSky"); g = n.new("ShaderNodeBackground"); q = n.new("ShaderNodeOutputWorld"); g.inputs[1].default_value = .18; w.node_tree.links.new(s.outputs[0], g.inputs[0]); w.node_tree.links.new(g.outputs[0], q.inputs[0])
try: s.sun_disc = False; s.sun_elevation = math.radians(42); s.sun_rotation = math.radians(200)
except Exception as e: print(e)
L = bpy.data.lights.new("Sun", "SUN"); L.energy = 3.5; L.angle = math.radians(.6); L.color = (1, .95, .87); l = bpy.data.objects.new("Sun", L); l.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(l)
C = bpy.data.cameras.new("Camera"); C.lens = 30; c = bpy.data.objects.new("Camera", C); sc.collection.objects.link(c); a = math.radians(-60); c.location = (95 * math.cos(a), 95 * math.sin(a), 30)
import mathutils; c.rotation_euler = (mathutils.Vector((0, 0, 41)) - c.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = c; C.clip_end = 1000
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 1080, 1350; sc.view_settings.view_transform = "AgX"
for t in bpy.data.texts: bpy.data.texts.remove(t)
bpy.ops.outliner.orphans_purge(do_recursive=True); [print("mesh", m.name, len(m.vertices), "points", len(m.polygons), "faces", [(a.name, a.data_type, a.domain) for a in m.attributes]) for m in sorted(bpy.data.meshes, key=lambda m: -len(m.vertices))[:12]]; p = O + "/general-sherman-tree.blend"; bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print("saved", round(os.path.getsize(p) / 1e6, 1), "MB", round(time.time() - t0), "s", [o.name for o in sc.objects])
