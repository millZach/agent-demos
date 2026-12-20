"""Takes the grain out of the light map with Blender's own denoiser. run (after room_bake.py): blender -b --factory-startup --python blender/room_denoise.py
Reads work/room_light.npy, writes work/room_light_clean.npy. Empty parts of the map are first filled from their neighbours, so edges stay clean."""
import os

import bpy
import numpy as np

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work")
a = np.load(os.path.join(WORK, "room_light.npy")).astype(np.float32)
n = a.shape[0]
lit = a.max(2) > 0.004
# fill: average down to small copies, then take the nearest size that has something in it
levels, c, w = [], a * lit[..., None], lit.astype(np.float32)
while c.shape[0] > 8:
    levels.append((c, w))
    c, w = (x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum((1, 3)) for x in (c, w[..., None] if w.ndim == 2 else w))
    w = w[..., 0]


def twice(x):  # double the size without showing the squares
    p = np.pad(x, ((1, 1), (1, 1), (0, 0)), "edge")
    h = x.shape[0] * 2
    i = (np.arange(h) + 0.5) / 2 + 0.5
    a, f = np.floor(i).astype(int), (i - np.floor(i)).astype(np.float32)
    p = p[a] * (1 - f)[:, None, None] + p[a + 1] * f[:, None, None]
    return p[:, a] * (1 - f)[None, :, None] + p[:, a + 1] * f[None, :, None]


fill = (c / np.maximum(w, 1e-6)[..., None])
for c, w in levels[::-1]:
    fill = np.where(w[..., None] > 0, c / np.maximum(w, 1e-6)[..., None], twice(fill))
img = bpy.data.images.new("light", n, n, alpha=False, float_buffer=True, is_data=True)
px = np.ones((n, n, 4), np.float32)
px[..., :3] = fill[::-1]
img.pixels.foreach_set(px.ravel())
img.filepath_raw, img.file_format = os.path.join(WORK, "light_raw.exr"), "OPEN_EXR"
img.save()
img = bpy.data.images.load(img.filepath_raw)
img.colorspace_settings.name = "Non-Color"
sc = bpy.context.scene
sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(sc.camera)
g = bpy.data.node_groups.new("clean", "CompositorNodeTree")
sc.compositing_node_group = g
g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
i, d, o = g.nodes.new("CompositorNodeImage"), g.nodes.new("CompositorNodeDenoise"), g.nodes.new("NodeGroupOutput")
i.image = img
for s in d.inputs:
    if s.name == "HDR":
        s.default_value = True
g.links.new(i.outputs[0], d.inputs[0])
g.links.new(d.outputs[0], o.inputs[0])
sc.render.resolution_x = sc.render.resolution_y = n
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format, sc.render.image_settings.color_depth = "OPEN_EXR", "32"
sc.render.use_compositing = True
sc.view_settings.view_transform = "Raw"
sc.render.filepath = os.path.join(WORK, "light_clean.exr")
bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(sc.render.filepath)
r.colorspace_settings.name = "Non-Color"
px = np.empty(n * n * 4, np.float32)
r.pixels.foreach_get(px)
out = px.reshape(n, n, 4)[::-1, :, :3]
print("before", np.median(fill[lit]), "after", np.median(out[lit]), "grain", float(np.abs(fill[1:] - fill[:-1])[lit[1:]].mean()), "to", float(np.abs(out[1:] - out[:-1])[lit[1:]].mean()))
np.save(os.path.join(WORK, "room_light_clean.npy"), out.astype(np.float16))
