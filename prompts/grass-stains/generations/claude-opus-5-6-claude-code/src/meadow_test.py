"""Pictures of the meadow. blender -b ... -P src/meadow_test.py -- --shots 60 1320 --size 1280x720 --spp 64 [--parts grass,clocks,valley] [--cam "x,y,h,tx,ty,th"] [--man] [--name a]"""
import bpy, sys, os, math, time, argparse, resource, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow, meadow_field as field, terrain
from mathutils import Vector
p = argparse.ArgumentParser(); p.add_argument("--shots", type=int, nargs="+", default=[60]); p.add_argument("--size", default="1280x720"); p.add_argument("--spp", type=int, default=64); p.add_argument("--parts", default="grass,clocks,valley"); p.add_argument("--cam", nargs="*", default=[]); p.add_argument("--man", action="store_true"); p.add_argument("--name", default="m"); p.add_argument("--q", default="final"); p.add_argument("--lens", type=float, default=26); p.add_argument("--crop", default=""); p.add_argument("--noden", action="store_true"); p.add_argument("--png", action="store_true"); p.add_argument("--dry", action="store_true")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:]); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices()
for d in P.devices: d.use = d.type == "OPTIX"
r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.samples = a.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = not a.noden; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; r.use_persistent_data = True
c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 8; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = False; sc.cycles_curves.shape = "RIBBONS"
r.resolution_x, r.resolution_y = map(int, a.size.split("x")); r.image_settings.file_format = "PNG" if a.png else "JPEG"; r.image_settings.quality = 93
if a.crop: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = map(float, a.crop.split(","))
meadow.light(sc); cam = field.rough_camera(meadow.CACHE); cams = []
for s in a.cam:
    x, y, h, tx, ty, th = map(float, s.split(",")); q = np.array([x, y, float(terrain.height(x, y)) + h]); v = np.array([tx, ty, float(terrain.height(tx, ty)) + th]) - q; cams.append((q, v / np.linalg.norm(v)))
if cams:
    for f, (q, v) in zip(a.shots, cams): cam[0][f], cam[1][f] = q, v
meadow.build(sc, cam, a.shots, a.q, a.parts.split(","))
if a.man:                                          # grey stand-in, 1.45 m
    m = bpy.data.materials.new("man"); m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .4, .27, 1); M = np.load(meadow.CACHE + "/motion.npz")["M"][a.shots[0]] if os.path.exists(meadow.CACHE + "/motion.npz") else None; bpy.ops.mesh.primitive_uv_sphere_add(radius=1); o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(m); q = M[1, :, 3] if M is not None else (.35, .45, float(terrain.height(.35, .45)) + .75); o.location = q; o.scale = (.15, .12, .70)
cd = bpy.data.cameras.new("c"); cd.sensor_width = 36; cd.lens = a.lens; cd.clip_start = .02; cd.dof.use_dof = True; cd.dof.aperture_fstop = 7.8; cd.dof.focus_distance = 3.0; cd.clip_end = 30000; co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co
for i, f in enumerate(a.shots):
  try:
    t = time.time(); meadow.update(f); t1 = time.time(); co.location = cam[0][f]; co.rotation_euler = Vector(cam[1][f]).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.abspath(f"{a.name}_{f:04d}"); bpy.context.view_layer.update() if a.dry else bpy.ops.render.render(write_still=True)
    if a.dry: dg = bpy.context.evaluated_depsgraph_get(); print("instances", sum(1 for i in dg.object_instances if i.is_instance))
    print(f"frame {f}: update {t1 - t:.1f} s, picture {time.time() - t1:.1f} s, {meadow.G.get('seen')} plants in view, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB", flush=True)
  except Exception:
    import traceback; traceback.print_exc()
if not a.dry:                                      # where the time goes: the same picture with one sample
    c.samples = 1; c.use_denoising = False; f = a.shots[-1]; t = time.time(); meadow.update(f); t1 = time.time(); sc.render.filepath = os.path.abspath(f"{a.name}_one"); bpy.ops.render.render(write_still=False); print(f"one sample: update {t1 - t:.1f} s, picture {time.time() - t1:.1f} s", flush=True)
