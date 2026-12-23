"""Pictures of the light alone: a grey ball, a white card, an oat-coloured ball and the bare hill."""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow, terrain
from mathutils import Vector
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices()
for d in P.devices: d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
meadow.light(sc)
def mat(n, c, r=.8):
    m = bpy.data.materials.new(n); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
xs = np.linspace(-60, 60, 241); ys = np.linspace(-20, 200, 441); X, Y = np.meshgrid(xs, ys); Z = terrain.height(X, Y); n = len(xs)
m = bpy.data.meshes.new("g"); f = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(len(ys)-1) for i in range(n-1)]
m.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], f); m.materials.append(mat("g", (.06, .10, .02))); o = bpy.data.objects.new("g", m); sc.collection.objects.link(o)
for x, c in ((-.6, (.18, .18, .18)), (0, (.8, .8, .8)), (.6, (.55, .42, .27))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.22, segments=48, ring_count=24, location=(x, 2.0, terrain.height(x, 2.0) + .9)); bpy.context.object.data.shade_smooth(); bpy.context.object.data.materials.append(mat("b", c))
c = bpy.data.cameras.new("c"); c.sensor_width = 36; c.lens = 26; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
def shot(name, p, t):
    co.location = p; co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.abspath(name); sc.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
h = float(terrain.height(0, 2.0))
shot("light_down.jpg", (-.4, -1.4, 1.5), (0.2, 3, .2)); shot("light_up.jpg", (.3, 4.4, h + .5), (0, 0, h + 1.3)); shot("light_side.jpg", (-3, 2, h + 1.2), (0, 2.3, h + 1)); shot("light_sky.jpg", (0, 0, 1.6), (.3, 1, 2.05))
