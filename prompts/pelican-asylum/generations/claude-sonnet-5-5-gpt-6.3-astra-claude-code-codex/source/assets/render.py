"""Cycles settings, cameras, and the film finish (bloom, halation, lens fringe, vignette, grain)."""

import struct
import time
import zlib

import bpy
import numpy as np
from mathutils import Vector


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def setup(width, height, samples, threshold=0.012, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):           # CUDA only if the host does not expose OptiX
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == kind
        if any(d.use for d in prefs.devices):
            print('DEVICE %s: %s' % (kind, ', '.join(d.name for d in prefs.devices if d.use)), flush=True)
            break
    else:
        raise RuntimeError('no GPU render device: refusing to render on the CPU')
    c = sc.cycles
    c.device = 'GPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = threshold
    c.adaptive_min_samples = min(32, samples)
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = True
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 8, 4, 4
    c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 6, 1, 24
    c.sample_clamp_indirect = 6.0
    c.use_light_tree = True
    sc.cycles_curves.shape = 'THICK'
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    r.use_persistent_data = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = exposure
    w = sc.world or bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.006, 0.009, 0.014, 1.0)
    bg.inputs['Strength'].default_value = 1.0


def camera(pos, target, lens=45.0, fstop=2.8, focus=None, roll=0.0, name='cam'):
    cam = bpy.data.cameras.new(name)
    cam.lens, cam.sensor_width = lens, 36.0
    cam.clip_start = 0.02
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = pos
    q = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y')
    e = q.to_euler()
    ob.rotation_euler = e
    if roll:
        ob.rotation_mode = 'QUATERNION'
        from mathutils import Quaternion
        ob.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)
    if fstop:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = fstop
        cam.dof.aperture_blades = 7
        f = Vector(focus if focus is not None else target) - Vector(pos)
        fwd = (Vector(target) - Vector(pos)).normalized()
        cam.dof.focus_distance = f.dot(fwd)
    bpy.context.scene.camera = ob
    return ob


def render(path):
    """Render the current camera to a linear half-float EXR (path ends .exr). Returns seconds."""
    sc = bpy.context.scene
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.exr_codec = 'OPEN_EXR', 'RGB', '16', 'DWAA'
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t


def develop(exr, png, exposure):
    """Apply the view transform to a linear EXR. Renders nothing, so a still can be re-exposed."""
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = exposure
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth = 'PNG', 'RGB', '16'
    img = bpy.data.images.load(exr)
    img.save_render(png, scene=sc)
    bpy.data.images.remove(img)


# ---------------------------------------------------------------- finish

def _box(a, r, axis):
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, r):
    if r < 1:
        return a
    for _ in range(3):
        a = _box(_box(a, r, 0), r, 1)
    return a


def _radial(ch, k):
    h, w = ch.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x = np.clip((x - w / 2) * k + w / 2, 0, w - 1.001)
    y = np.clip((y - h / 2) * k + h / 2, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    return ((ch[y0, x0] * (1 - fx) + ch[y0, x0 + 1] * fx) * (1 - fy)
            + (ch[y0 + 1, x0] * (1 - fx) + ch[y0 + 1, x0 + 1] * fx) * fy)


def write_png(path, rgb8):
    h, w, _ = rgb8.shape
    raw = b''.join(b'\x00' + rgb8[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def finish(src, dst, seed=0, grain=0.016, bloom=0.5, vignette=0.30, fringe=0.0011):
    img = bpy.data.images.load(src)
    img.colorspace_settings.name = 'Non-Color'
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    a = px.reshape(h, w, 4)[::-1, :, :3].copy()
    lin = a ** 2.2
    bright = np.maximum(lin - 0.45, 0)
    s = w / 1280.0
    glow = blur(bright, int(3 * s)) * 0.5 + blur(bright, int(12 * s)) * 0.35 + blur(bright, int(40 * s)) * 0.35
    lin = lin + glow * bloom * np.array([1.0, 0.92, 0.85], np.float32)
    halo = blur(bright.mean(axis=2, keepdims=True), int(6 * s))
    lin = lin + halo * np.array([0.09, 0.022, 0.004], np.float32) * bloom * 2
    out = np.clip(lin, 0, 1) ** (1 / 2.2)
    if fringe:
        out[..., 0] = _radial(out[..., 0], 1 - fringe)
        out[..., 2] = _radial(out[..., 2], 1 + fringe)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((x - w / 2) / (w / 2)) ** 2 * 0.62 + ((y - h / 2) / (h / 2)) ** 2 * 0.38
    out *= (1 - vignette * np.clip(r2, 0, 1.3) ** 1.35)[..., None]
    lum = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    shadow = np.clip(1 - lum * 2.4, 0, 1)[..., None]
    out += shadow * np.array([-0.004, 0.004, 0.007], np.float32)
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((h, w)).astype(np.float32)
    n = (n + np.roll(n, 1, 0) * 0.45 + np.roll(n, 1, 1) * 0.45) / 1.18
    chroma = rng.standard_normal((h, w, 3)).astype(np.float32) * 0.25
    out += (n[..., None] + chroma) * grain * (1.0 - 0.65 * lum[..., None])
    out8 = (np.clip(out, 0, 1) * 255 + rng.random((h, w, 1))).astype(np.uint8)
    write_png(dst, out8)
