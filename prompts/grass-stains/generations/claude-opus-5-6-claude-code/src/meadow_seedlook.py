"""The flying seeds alone against the low sun: left the old hair, right the new one; rows are the three levels of detail at the distances where they are used. LIGHT=1 job."""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow, meadow_geo as geo
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; meadow.light(sc, view=True); g = np.random.default_rng(1)
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; cpu = "--cpu" in sys.argv; sc.cycles.device = "CPU" if cpu else "GPU"; sc.cycles.samples = 40 if cpu else 96; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.cycles.max_bounces = 6; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.lens = 26; cam.data.clip_start = .02
view = Vector((.10, .93, -.36)).normalized(); cam.matrix_world = view.to_track_quat("-Z", "Y").to_matrix().to_4x4(); R = np.array(cam.matrix_world)[:3, :3]
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -14), rotation=(math.radians(-22), 0, 0)); m = bpy.data.materials.new("grass"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.10, .15, .03, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1; bpy.context.object.data.materials.append(m)
H = [meadow.hair_mat("a", 1.0, .50), meadow.hair_mat("b", 2.6, .72), meadow.hair_mat("c", 5.0, .85)]
for col, hm in enumerate(H):
    for lod, (d, n) in enumerate(((.9, 5), (2.2, 14), (5.5, 60))):
        S = [meadow.to_hair(geo.flying_seed(v, lod), "s", hm) for v in range(4)]
        for i in range(n):
            u = (col + g.uniform(.1, .9)) / 3 - .5; v = .5 - (lod + g.uniform(.15, .85)) / 3; q = R @ np.array([u * d * 36 / 26, v * d * 20.25 / 26, -d]); o = bpy.data.objects.new("s", S[i % 4]); a = Vector((g.normal(0, .5), g.normal(0, .5), 1)).normalized(); o.matrix_world = Matrix.Translation(q) @ a.to_track_quat("Z", "Y").to_matrix().to_4x4(); sc.collection.objects.link(o)
sc.render.filepath = os.path.abspath("seedlook.png"); bpy.ops.render.render(write_still=True)
