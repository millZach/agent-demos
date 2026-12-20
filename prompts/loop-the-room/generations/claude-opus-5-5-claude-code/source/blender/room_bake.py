"""Works out the light that fills the room, and writes the room's meshes for the game.

run (after room_build.py): blender -b work/room.blend --python blender/room_bake.py -- [--size 4096] [--spp 256] [--no-bake]
then: python blender/room_pack.py

work/room_light.npy  light on every surface without its own colour: the sky, and every bounce. The sun's direct light is left out,
                     because the game draws that itself so that cars can throw shadows. 1.0 is a white surface giving back 1.0.
work/room_env.npy    the room seen from its middle, for reflections
work/room_geo.npz    positions, normals, photo and light map coordinates and colour, per surface
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORK = os.path.join(ROOT, "work")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d: int(ARGS[ARGS.index(k) + 1]) if k in ARGS else d  # noqa: E731
SIZE, SPP = opt("--size", 4096), opt("--spp", 256)
sc = bpy.context.scene
obs = [o for o in sc.objects if o.type == "MESH"]


def write_geometry():
    out = {}
    for ob in obs:
        me = ob.data
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("loops", tri)
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        no = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", no)
        uv = []
        for k in ("UVMap", "light"):
            a = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[k].uv.foreach_get("vector", a)
            uv.append(a.reshape(-1, 2))
        c = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Color"].data.foreach_get("color", c)
        co, no = co.reshape(-1, 3)[vi], no.reshape(-1, 3)
        rows = np.hstack([np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1), np.stack([no[:, 0], no[:, 2], -no[:, 1]], 1), *uv, c.reshape(-1, 4)[:, :3]]).astype(np.float32)
        key = np.round(rows * np.array([400] * 3 + [500] * 3 + [8000] * 2 + [16000] * 2 + [255] * 3)).astype(np.int64)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        out[f"{ob.name}_v"], out[f"{ob.name}_i"] = rows[first], back.reshape(-1)[tri].astype(np.uint32)
        print(f"  {ob.name:10s} {len(first):7d} points {len(tri) // 3:7d} triangles")
    np.savez(os.path.join(WORK, "room_geo.npz"), **out)
    print("room", sum(len(v) for k, v in out.items() if k.endswith("_v")), "points", sum(len(v) // 3 for k, v in out.items() if k.endswith("_i")), "triangles")


write_geometry()
if "--no-bake" in ARGS:
    sys.exit()

pr = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    pr.compute_device_type = kind
    pr.get_devices()
    for dev in pr.devices:
        dev.use = dev.type == kind
    if any(dev.use for dev in pr.devices):
        sc.cycles.device = "GPU"
        break
print("cycles on", sc.cycles.device)
sc.render.engine = "CYCLES"
sc.cycles.use_adaptive_sampling = False
sc.cycles.sample_clamp_indirect = 4.0
suns = [o for o in sc.objects if o.type == "LIGHT" and o.data.type == "SUN"]
skies = [o for o in sc.objects if o.type == "LIGHT" and o.data.type == "AREA"]
world = sc.world.node_tree.nodes["Background"].inputs[1]
sky_level = world.default_value

# the room as a picture all round, before the surfaces are changed for the bake
cam = bpy.data.objects.new("pano", bpy.data.cameras.new("pano"))
sc.collection.objects.link(cam)
cam.data.type, cam.data.panorama_type = "PANO", "EQUIRECTANGULAR"
cam.location, cam.rotation_euler = Vector((0, -15, 24)), (math.radians(90), 0, 0)  # looks along game -z
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1024, 512, 100
sc.cycles.samples, sc.cycles.use_denoising = 256, True
sc.render.image_settings.file_format, sc.render.image_settings.color_depth = "OPEN_EXR", "32"
sc.render.filepath = os.path.join(WORK, "room_env.exr")
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(sc.render.filepath)
px = np.empty(1024 * 512 * 4, np.float32)
img.pixels.foreach_get(px)
np.save(os.path.join(WORK, "room_env.npy"), px.reshape(512, 1024, 4)[::-1, :, :3])

light = bpy.data.images.new("light", SIZE, SIZE, alpha=False, float_buffer=True, is_data=True)
for o in sc.objects:
    o.select_set(o.type == "MESH")
bpy.context.view_layer.objects.active = obs[0]
for ob in obs:
    ob.data.uv_layers.active = ob.data.uv_layers["light"]
    nt = ob.data.materials[0].node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0
    for ln in list(b.inputs["Normal"].links):  # the weave is too fine for the light map and would only turn into noise
        nt.links.remove(ln)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = light
    for n in nt.nodes:
        n.select = False
    t.select = True
    nt.nodes.active = t
sc.cycles.samples = SPP
sc.render.bake.margin, sc.render.bake.use_clear = 6, True


def bake(passes):
    t0 = time.time()
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, margin=6, use_clear=True)
    a = np.empty(SIZE * SIZE * 4, np.float32)
    light.pixels.foreach_get(a)
    print("baked", passes, f"{time.time() - t0:.0f} s")
    return a.reshape(SIZE, SIZE, 4)[::-1, :, :3].copy()


for s in suns:
    s.hide_render = True
total = bake({"DIRECT", "INDIRECT"})
for s in suns:
    s.hide_render = False
for s in skies:
    s.hide_render = True
world.default_value = 0.0
total += bake({"INDIRECT"})
np.save(os.path.join(WORK, "room_light.npy"), total.astype(np.float16))
print("light: middle", np.round(np.median(total[total.max(2) > 0.01], axis=0), 3), "brightest", total.max())
