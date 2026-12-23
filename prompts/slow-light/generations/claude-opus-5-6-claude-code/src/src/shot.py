"""Builds and renders one moment of the film and saves the raw light for finish/finish.py.
  python tools/blend.py --gpu --who lead src/shot.py -- --out out/still1.npz [--w 1920] [--samples 128] [--px 1] [--no plants,giants,...]"""
import argparse, math, pathlib, sys, time
import bpy, numpy as np
import look, world, land_scene, water, scatter
NIGHT = .22
def view(eye, yaw, tilt, roll=0.0, lens=18.0):
    y, t = math.radians(yaw), math.radians(tilt); c = look.camera(tuple(eye), (eye[0] + math.sin(y) * math.cos(t), eye[1] + math.cos(y) * math.cos(t), eye[2] - math.sin(t))); c.data.sensor_width = 36; c.data.lens = lens; c.rotation_euler.rotate_axis("Z", math.radians(roll)); return c
def land(px, what=None):
    """what: only these parts, for close-ups that do not see the rest."""
    all_ = ("far", "near", "ledge", "walls", "mountains", "rest"); land_scene.load(px, [w for w in all_ if not what or w in what], night=NIGHT); water.stars()
    if not what or "water" in what: water.load(px, night=NIGHT)
    if not what or "stones" in what: scatter.stones(NIGHT)
def unpack(f):
    """The light and the place of every pixel from Blender's file, where each layer is its own part."""
    import OpenImageIO as I
    i = I.ImageInput.open(str(f)); n = 0; got = {}
    while i.seek_subimage(n, 0):
        s = i.spec(); name = s.channelnames[0].split(".")[-2]; got[name] = np.array(i.read_image(n, 0, 0, 3, "float")).reshape(s.height, s.width, 3) if name in ("Combined", "Position") else None; n += 1
    i.close(); return got["Combined"], got["Position"]
def rays(c, w, h):
    """The direction every pixel looks in."""
    M = np.array(c.matrix_world.to_3x3()); u, v = np.meshgrid((np.arange(w) + .5) / w - .5, .5 - (np.arange(h) + .5) / h); k = c.data.sensor_width / c.data.lens; d = np.stack([u * k, v * k * h / w, -np.ones_like(u)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); return d @ M.T
def render(out, w, h, samples, eye, t=0.0, crop=None, ev=-.05):
    """Renders to linear light with the place of every pixel, and packs it into one file."""
    sc = bpy.context.scene; vl = bpy.context.view_layer; vl.use_pass_position = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.cycles.samples = samples; im = sc.render.image_settings; sc.render.use_border = sc.render.use_crop_to_border = bool(crop); x0, y0, x1, y1 = crop or (0, 0, w, h); sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0 / w, x1 / w, 1 - y1 / h, 1 - y0 / h
    if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; f = pathlib.Path(out).with_suffix(".exr").resolve(); f.parent.mkdir(parents=True, exist_ok=True); sc.render.filepath = str(f); t0 = time.time(); bpy.ops.render.render(write_still=True); print(f"rendered in {time.time() - t0:.0f} s")
    rgb, pos = unpack(f)
    d = rays(sc.camera, w, h)[y0:y1, x0:x1][:rgb.shape[0], :rgb.shape[1]]; np.savez(out, rgb=rgb.astype("f2"), pos=pos.astype("f4"), dirs=d.astype("f2"), eye=np.array(eye, "f4"), time=t, ev=ev); f.unlink(); print("raw", out, rgb.shape, "largest", float(rgb.max()))
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--out", default="out/test.npz"); a.add_argument("--w", type=int, default=1920); a.add_argument("--samples", type=int, default=64); a.add_argument("--px", type=float, default=1.0); a.add_argument("--yaw", type=float, default=0); a.add_argument("--tilt", type=float, default=7.5); a.add_argument("--crop", type=int, nargs=4); a.add_argument("--what", nargs="*"); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    look.start(); look.sun(); look.sky(); land(a.px, a.what); view(world.EYE, a.yaw, a.tilt); render(a.out, a.w, a.w * 9 // 16, a.samples, world.EYE, crop=a.crop)
