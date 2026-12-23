"""Shared Blender setup: the renderer, the colours, the one camera. Every picture of this film goes through setup() so that all places match.

  import sys; sys.path.insert(0, "/root/work/beats/src")
  import look, zoom
  look.empty(); look.setup(res=(1280, 720), spp=48)
  cam = look.camera(); look.aim(cam, zoom.view(6.5, unit=1e-3))        # the film's camera at 6.5 s in a scene built in millimetres
  look.window(size=...)                                                 # the window light, same direction at every scale
  look.shoot("look/skin/a.jpg")
"""
import math, os, sys, time
import bpy, mathutils
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zoom

HERE = "/root/work/beats"
RANGE = None          # (first, last) film frame of this run; src/render.py sets it before build()
SHOTS = None          # every film frame this run takes a picture of; set before animate()


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup(res=(1280, 720), spp=48, blur=False, exr=False, denoise=True, alpha=True):
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    print("device:", [d.name for d in p.devices if d.use]); c.device = "GPU"
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; c.adaptive_min_samples = min(spp, 24)
    c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 32; c.volume_bounces = 0
    c.sample_clamp_indirect = 6; c.blur_glossy = .6; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True; c.seed = 7
    s.render.use_persistent_data = True; s.render.threads_mode = "FIXED"; s.render.threads = int(os.environ.get("THREADS", 12))
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; s.render.fps = 60; s.render.film_transparent = alpha; c.film_transparent_glass = False
    s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .5
    v = s.view_settings; s.display_settings.display_device = "sRGB"; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0; v.gamma = 1
    f = s.render.image_settings
    if exr:
        f.file_format = "OPEN_EXR"; f.color_depth = "16"; f.exr_codec = "DWAA"; f.color_mode = "RGBA"
    else:
        f.file_format = "JPEG"; f.quality = 93; f.color_mode = "RGB"
    return s


def camera(name="Camera"):
    d = bpy.data.cameras.new(name); d.sensor_width = 36; d.clip_start = 1e-4; d.clip_end = 1e6; o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; o.rotation_mode = "QUATERNION"; return o


def aim(cam, v):
    """v: what zoom.view(t, unit) gives."""
    m = mathutils.Matrix(np.asarray(v["m"]).tolist()); cam.location = m.to_translation(); q = m.to_quaternion()
    if cam.rotation_quaternion.dot(q) < 0:
        q = -q
    cam.rotation_quaternion = q; cam.data.lens = v["lens"]; d = cam.data.dof; d.use_dof = True; d.focus_distance = v["focus"]; d.aperture_fstop = v["fstop"]


def key_camera(cam, path, f0, f1):
    """Writes the camera for film frames f0 to f1 (and one either side, for the blur). path(t) gives the same dict as zoom.view."""
    rows = []
    for f in range(f0 - 1, f1 + 2):
        aim(cam, path(max(f, 0) / 60)); d = cam.data; rows.append([*cam.location, *cam.rotation_quaternion, d.lens, d.dof.focus_distance, d.dof.aperture_fstop])
    r = np.array(rows); keys(cam, "location", f0 - 1, r[:, :3]); keys(cam, "rotation_quaternion", f0 - 1, r[:, 3:7]); keys(cam.data, "lens", f0 - 1, r[:, 7])
    keys(cam.data, "dof.focus_distance", f0 - 1, r[:, 8]); keys(cam.data, "dof.aperture_fstop", f0 - 1, r[:, 9])


def window(distance, size=None, strength=1.0, fill=.18, cool=(.86, .94, 1.0), warm=(1.0, .82, .66), name="Window"):
    """The window: one large soft lamp from the film's fixed side (zoom.KEY), and a dim warm room as the world. distance and size in Blender units.
    size: default 1.0 times the distance, which is a big soft window (about 53 degrees). strength 1 lights a white wall that faces it to about 1.0."""
    size = size or distance; d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size = size; d.size_y = size * 1.25; d.color = cool
    d.energy = strength * math.pi * math.pi * distance * distance * 1.0; o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    k = mathutils.Vector(zoom.KEY.tolist()); o.location = k * distance; o.rotation_euler = k.to_track_quat("Z", "Y").to_euler()
    w = bpy.data.worlds.new("Room"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*warm, 1); w.node_tree.nodes["Background"].inputs[1].default_value = fill * strength; return o


def keys(owner, path, f0, values, index=-1):
    """Many keyframes at once, far quicker than keyframe_insert. owner: the data-block that has the animation (an object, a material's or world's node_tree,
    a lamp, a mesh's shape_keys, ...). path: as in drivers, 'location' or 'nodes["Blue"].outputs[0].default_value' or 'pose.bones["arm"].rotation_quaternion'.
    values: one per film frame from f0 on, or one row of numbers per frame for a vector (index left at -1)."""
    v = np.asarray(values, float); n = len(v); a = owner.animation_data_create()
    if not a.action:
        a.action = bpy.data.actions.new(owner.name)
    f = np.arange(f0, f0 + n, dtype=float)
    for i, col in enumerate(v.T if v.ndim == 2 else [v]):
        c = a.action.fcurve_ensure_for_datablock(owner, path, index=i if v.ndim == 2 else max(index, 0)); m = len(c.keyframe_points); old = np.empty(m * 2); c.keyframe_points.foreach_get("co", old); old = old.reshape(m, 2)
        old = old[(old[:, 0] < f0 - .5) | (old[:, 0] > f0 + n - .5)]; co = np.vstack([old, np.stack([f, col], 1)]); co = co[np.argsort(co[:, 0])]
        c.keyframe_points.clear(); c.keyframe_points.add(len(co)); c.keyframe_points.foreach_set("co", co.ravel()); c.keyframe_points.foreach_set("interpolation", np.ones(len(co), int)); c.update()


def shoot(path, frame=None):
    s = bpy.context.scene; t = time.time(); path = path if path.startswith("/") else f"{HERE}/{path}"; os.makedirs(os.path.dirname(path), exist_ok=True)
    if frame is not None:
        s.frame_set(frame)
    s.render.filepath = path; bpy.ops.render.render(write_still=True)
    print(f"PICTURE {path} {time.time() - t:.1f} s, memory {memory():.1f} GB", flush=True)


def memory(what="VmHWM"):
    """GB: the highest so far. memory("VmRSS") is what it holds right now."""
    for l in open("/proc/self/status"):
        if l.startswith(what):
            return int(l.split()[1]) / 1048576
    return 0


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def append(path, collection):
    """Brings a collection from an asset file into the scene and returns it."""
    path = path if path.startswith("/") else f"{HERE}/{path}"
    with bpy.data.libraries.load(path, link=False) as (a, b):
        b.collections = [collection]
    c = b.collections[0]; bpy.context.scene.collection.children.link(c); return c


def noise(p, seed=0):
    """Smooth value noise that is the same in every run (Blender's own noise_vector is not). p: (n, 3) array. About -1 to 1."""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * u * (u * (u * 6 - 15) + 10); out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); out += w * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out
