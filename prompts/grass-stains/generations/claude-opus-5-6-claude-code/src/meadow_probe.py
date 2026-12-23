import bpy, numpy as np, math, os
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices()
for d in P.devices: d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
w = bpy.data.worlds.new("w"); sc.world = w; nt = w.node_tree
sky = nt.nodes.new("ShaderNodeTexSky")
print([ (p.identifier, getattr(sky, p.identifier)) for p in sky.bl_rna.properties if p.identifier not in ("rna_type","color_mapping","texture_mapping","inputs","outputs","internal_links","parent","dimensions")])
print([i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items])
print("view", [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items])
bg = [n for n in nt.nodes if n.type == "BACKGROUND"][0]; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1
sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(9); sky.sun_rotation = math.radians(20); sky.altitude = 120
s = np.array([math.sin(math.radians(20)) * math.cos(math.radians(9)), math.cos(math.radians(20)) * math.cos(math.radians(9)), math.sin(math.radians(9))])
import mathutils
m = bpy.data.meshes.new("p"); q = mathutils.Vector(s).to_track_quat("Z", "Y")
m.from_pydata([q @ mathutils.Vector(v) for v in ((-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0))], [], [(0,1,2,3)]); o = bpy.data.objects.new("p", m); sc.collection.objects.link(o)
mt = bpy.data.materials.new("d"); mt.use_nodes = True; nn = mt.node_tree; nn.nodes.clear(); df = nn.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (1,1,1,1); ou = nn.nodes.new("ShaderNodeOutputMaterial"); nn.links.new(df.outputs[0], ou.inputs[0]); m.materials.append(mt)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"; sc.cycles.use_denoising = False
def px(name, x, y, n):
    sc.render.resolution_x, sc.render.resolution_y = x, y; sc.render.resolution_percentage = 100; sc.cycles.samples = n
    sc.render.filepath = os.path.abspath("probe_" + name + ".exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); a = np.array(im.pixels[:]).reshape(y, x, 4)[..., :3]; return a
for aer in (1.0, 2.0, 3.0):
    sky.aerosol_density = aer
    c.type = "PERSP"; co.location = mathutils.Vector(s) * 3; co.rotation_euler = mathutils.Vector(s).to_track_quat("Z", "Y").to_euler(); o.hide_render = False
    r = []
    for disc in (True, False):
        sky.sun_disc = disc; r.append(px("plane", 16, 16, 1024).mean((0, 1)) * math.pi)
    print("aerosol", aer, "E sun", (r[0] - r[1]).round(3), "E sky", r[1].round(3))
    o.hide_render = True; c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; co.location = (0, 0, 0); co.rotation_euler = (math.pi / 2, 0, 0)
    a = px("pano", 720, 360, 4)       # centre = +Y
    i = np.unravel_index(a.sum(-1).argmax(), a.shape[:2]); print("brightest az", (i[1] + .5) / 2 - 180, "el", (i[0] + .5) / 2 - 90, a[i])
    for az, el in ((20, 2), (20, 9), (20, 14), (20, 30), (60, 5), (110, 5), (-160, 5), (-160, 20), (-160, 45), (0, 88)):
        print("   az", az, "el", el, a[int((el + 90) * 2), int((az + 180) * 2)].round(3))
