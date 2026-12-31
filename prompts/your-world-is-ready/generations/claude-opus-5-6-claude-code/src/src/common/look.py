"""One look for the whole film. Every world uses this, nobody changes the colour settings.

    import bpy
    from common import look, film
    sc = look.fresh()                       # empty scene, Cycles on the card, AgX
    cam = look.camera(sc, "kitchen", 9.0)   # camera of the film at that second
    look.shoot(sc, "/root/worlds/out/kitchen/try1", size=(1280, 720), samples=64)

shoot() takes the card by itself, writes <path>.jpg for looking and, with exr=True, <path>.exr (linear) to keep.
"""
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

from common import film
from common.card import card

HEAVY = ("src/city/", "shot.py city", " city ")               # measured 12-29: the square takes 8.9 GB of card memory, the moth 7.4, all others under 5.5


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    settings(sc)
    return sc


def settings(sc):
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "GPU"
    c.use_adaptive_sampling = True
    c.use_animated_seed = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "ACCURATE"
    c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 12, 4, 6
    c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 12, 1, 40
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 10
    c.blur_glossy = .5
    r = sc.render
    r.use_persistent_data = False
    r.film_transparent = False
    r.use_motion_blur = False
    r.motion_blur_shutter = .5
    r.fps = film.FPS
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_file_extension = True
    r.use_overwrite = True
    v = sc.view_settings
    v.view_transform = "AgX"
    v.look = "AgX - Medium High Contrast"
    v.exposure, v.gamma = 0, 1
    sc.display_settings.display_device = "sRGB"
    sc.unit_settings.system = "METRIC"


def aim(ob, pos, look, up=(0, 0, 1)):
    pos, look = Vector(pos), Vector(look)
    z = (pos - look).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    ob.matrix_world = Matrix(((x.x, y.x, z.x, pos.x), (x.y, y.y, z.y, pos.y), (x.z, y.z, z.z, pos.z), (0, 0, 0, 1)))


def camera(sc, world, t, name="CAM"):
    """camera of a room or street world ("city", "kitchen", "moth", "reef", "wall") or of a flat place ("die", "big", "wafer", "block", "pixel")"""
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        sc.collection.objects.link(ob)
    d = ob.data
    d.sensor_width, d.sensor_fit, d.lens = film.SENSOR, "HORIZONTAL", film.LENS
    if world in film.ANCHOR and world != "room":
        pos, at, lens, up = film.plane(world, t)
        aim(ob, pos, at, up)
        dist = film.view(world, t) / 2 / film.HALF
    else:
        pos, at, lens = film.cam(world, t)
        aim(ob, pos, at)
        dist = float(sum((a - b) ** 2 for a, b in zip(pos, at)) ** .5)
    d.lens = lens
    d.clip_start, d.clip_end = dist / 200, dist * 2000
    sc.camera = ob
    return ob


def _holds():
    try:
        return sum(int(l.split()[1]) for l in open("/proc/self/status") if l.startswith(("RssAnon", "HugetlbPages"))) / 2**20      # part of the memory lies in large pages since 12-30 03:00
    except (OSError, IndexError):
        return 0.0


def shoot(sc, path, size=(1280, 720), samples=64, threshold=.02, exr=False, blur=False, crop=None, jpg=True, quality=92, small=None):
    """crop = (left, right, bottom, top) in parts of the picture: draws only that piece, at full sharpness.
    small: None = decides by itself whether the second place at the card may be used (under 2 minutes, under 8 GB of card memory)"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r, c = sc.render, sc.cycles
    r.resolution_x, r.resolution_y = size
    c.samples, c.adaptive_threshold = samples, threshold
    r.use_motion_blur = blur
    r.use_border = r.use_crop_to_border = crop is not None
    if crop:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop
    s = r.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    if exr:
        s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGB", "DWAA"
        r.filepath = path + ".exr"
    t0 = time.time()
    if small is None:                                         # measured 12-29: 2560x1440 with 200 samples takes 17 to 31 s
        part = (crop[1] - crop[0]) * (crop[3] - crop[2]) if crop else 1
        heavy = any(w in " ".join(sys.argv) for w in HEAVY)   # places that need more than 8 GB on the card
        small = size[0] * size[1] * part * samples <= 2560 * 1440 * 260 and _holds() < 6 and not heavy
    with card(small=small):
        bpy.ops.render.render(write_still=exr)
    if jpg:
        s.file_format, s.color_mode, s.quality = "JPEG", "RGB", quality
        tmp = f"{path}.{os.getpid()}.jpg"
        bpy.data.images["Render Result"].save_render(tmp, scene=sc)
        os.replace(tmp, path + ".jpg")
    print(f"SHOT {path} {size[0]}x{size[1]} {samples} samples, {time.time() - t0:.0f} s with waiting", flush=True)
