"""The room around the desk, rendered once as a 360 degree light map (game/assets/tex/room.hdr).

Blender space matches the game with Z up: desk top at z = 0, the player sits at -Y, the board
runs along X. The game reads it as x = X, y = Z, z = -Y.
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

scene = lib.reset_scene()
TEX = os.path.join(lib.GAME_ASSETS, "tex")
os.makedirs(TEX, exist_ok=True)
import random  # noqa: E402

random.seed(11)


def mat(name, color, rough=0.6, emit=0.0, metal=0.0, emit_color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*(emit_color or color), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def box(name, lo, hi, material):
    cx, cy, cz = [(a + b) / 2 for a, b in zip(lo, hi)]
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (abs(hi[0] - lo[0]), abs(hi[1] - lo[1]), abs(hi[2] - lo[2]))
    ob.data.materials.append(material)
    return ob


X0, X1, Y0, Y1, Z0, Z1 = -2.1, 2.5, -2.7, 1.7, -0.74, 1.96
wall = mat("wall", (0.80, 0.77, 0.71), 0.85)
ceil = mat("ceiling", (0.88, 0.87, 0.84), 0.9)
floor = mat("floor", (0.33, 0.22, 0.13), 0.55)
wood = mat("deskwood", (0.42, 0.26, 0.13), 0.45)
dark = mat("dark", (0.05, 0.05, 0.055), 0.4)
white = mat("white", (0.85, 0.85, 0.85), 0.5)
sky = mat("sky", (0.62, 0.78, 1.0), 1.0, emit=11.0)
sky2 = mat("sky2", (0.75, 0.85, 1.0), 1.0, emit=7.0)

T = 0.1
box("floor", (X0, Y0, Z0 - T), (X1, Y1, Z0), floor)
box("ceiling", (X0, Y0, Z1), (X1, Y1, Z1 + T), ceil)
box("wall_right", (X1, Y0, Z0), (X1 + T, Y1, Z1), wall)
box("wall_back", (X0, Y0 - T, Z0), (X1, Y0, Z1), wall)
# left wall with a tall window (the main light)
WY0, WY1, WZ0, WZ1 = -0.9, 1.3, 0.12, 1.55
box("wl_low", (X0 - T, Y0, Z0), (X0, Y1, WZ0), wall)
box("wl_high", (X0 - T, Y0, WZ1), (X0, Y1, Z1), wall)
box("wl_a", (X0 - T, Y0, WZ0), (X0, WY0, WZ1), wall)
box("wl_b", (X0 - T, WY1, WZ0), (X0, Y1, WZ1), wall)
box("win_left", (X0 - T - 0.02, WY0, WZ0), (X0 - T, WY1, WZ1), sky)
for yb in (WY0 + (WY1 - WY0) / 3, WY0 + 2 * (WY1 - WY0) / 3):
    box("mullion", (X0 - 0.06, yb - 0.02, WZ0), (X0, yb + 0.02, WZ1), white)
box("transom", (X0 - 0.06, WY0, 1.05), (X0, WY1, 1.09), white)
box("sill", (X0 - 0.02, WY0 - 0.05, WZ0 - 0.04), (X0 + 0.14, WY1 + 0.05, WZ0), white)
# far wall with a smaller window on the left and shelves on the right
FX0, FX1, FZ0, FZ1 = -1.75, -0.55, 0.2, 1.45
box("wf_low", (X0, Y1, Z0), (X1, Y1 + T, FZ0), wall)
box("wf_high", (X0, Y1, FZ1), (X1, Y1 + T, Z1), wall)
box("wf_a", (X0, Y1, FZ0), (FX0, Y1 + T, FZ1), wall)
box("wf_b", (FX1, Y1, FZ0), (X1, Y1 + T, FZ1), wall)
box("win_far", (FX0, Y1 + T, FZ0), (FX1, Y1 + T + 0.02, FZ1), sky2)
box("far_mullion", (-1.17, Y1 - 0.04, FZ0), (-1.13, Y1, FZ1), white)
box("far_sill", (FX0 - 0.05, Y1 - 0.14, FZ0 - 0.04), (FX1 + 0.05, Y1, FZ0), white)

# desk, seen from just above its surface
box("desk", (-1.25, -0.72, -0.045), (1.25, 0.72, -0.004), wood)
for lx in (-1.18, 1.14):
    for ly in (-0.66, 0.62):
        box("leg", (lx, ly, Z0), (lx + 0.05, ly + 0.05, -0.045), dark)

# shelves with books
shelfm = mat("shelf", (0.30, 0.19, 0.10), 0.5)
for sz in (0.42, 0.80, 1.18):
    box("shelf", (0.15, Y1 - 0.26, sz), (2.2, Y1, sz + 0.03), shelfm)
    x = 0.2
    while x < 2.1:
        w = random.uniform(0.02, 0.055)
        h = random.uniform(0.19, 0.30)
        if random.random() < 0.12:
            x += random.uniform(0.05, 0.2)
            continue
        c = random.choice([(0.55, 0.12, 0.08), (0.10, 0.25, 0.40), (0.85, 0.78, 0.62), (0.15, 0.35, 0.22), (0.75, 0.45, 0.10),
                           (0.08, 0.08, 0.1), (0.6, 0.6, 0.62), (0.45, 0.2, 0.4), (0.9, 0.88, 0.82)])
        box("book", (x, Y1 - 0.2, sz + 0.03), (x + w, Y1 - 0.03, sz + 0.03 + h), mat("bk", c, 0.6))
        x += w + 0.003

# things on and around the desk, far enough back to read as background
screen = mat("screen", (0.25, 0.32, 0.42), 0.2, emit=1.6)
box("monitor", (0.25, 0.50, 0.12), (0.95, 0.53, 0.52), dark)
box("monitor_screen", (0.27, 0.495, 0.14), (0.93, 0.50, 0.50), screen)
box("monitor_stand", (0.55, 0.50, 0.0), (0.65, 0.56, 0.13), dark)
box("monitor_foot", (0.45, 0.42, 0.0), (0.75, 0.60, 0.012), dark)
lampm = mat("lamp", (0.12, 0.12, 0.13), 0.35, metal=1.0)
box("lamp_base", (-0.86, 0.42, 0.0), (-0.70, 0.58, 0.02), lampm)
box("lamp_pole", (-0.79, 0.49, 0.02), (-0.77, 0.51, 0.46), lampm)
box("lamp_arm", (-0.79, 0.30, 0.44), (-0.77, 0.51, 0.46), lampm)
box("lamp_head", (-0.84, 0.20, 0.40), (-0.72, 0.32, 0.45), lampm)
box("lamp_glow", (-0.82, 0.22, 0.395), (-0.74, 0.30, 0.40), mat("bulb", (1.0, 0.78, 0.5), 1.0, emit=30.0))
mug = mat("mug", (0.82, 0.80, 0.74), 0.25)
bpy.ops.mesh.primitive_cylinder_add(radius=0.042, depth=0.095, location=(1.02, 0.18, 0.0475))
bpy.context.active_object.data.materials.append(mug)
pot = mat("pot", (0.55, 0.28, 0.16), 0.7)
leaf = mat("leaf", (0.10, 0.30, 0.10), 0.5)
bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.12, location=(-1.02, 0.50, 0.06))
bpy.context.active_object.data.materials.append(pot)
for i in range(9):
    bpy.ops.mesh.primitive_ico_sphere_add(
        radius=random.uniform(0.05, 0.09),
        location=(-1.02 + random.uniform(-0.1, 0.1), 0.50 + random.uniform(-0.1, 0.1), 0.2 + random.uniform(0, 0.2)),
    )
    bpy.context.active_object.data.materials.append(leaf)
# picture frames on the right wall, a rug, a chair back behind the player
for (y, z, w, h, c) in ((-0.6, 0.75, 0.5, 0.7, (0.75, 0.35, 0.18)), (0.3, 0.9, 0.42, 0.42, (0.2, 0.35, 0.5)), (0.95, 0.7, 0.3, 0.45, (0.85, 0.8, 0.7))):
    box("frame", (X1 - 0.03, y, z), (X1, y + w, z + h), dark)
    box("art", (X1 - 0.035, y + 0.03, z + 0.03), (X1 - 0.03, y + w - 0.03, z + h - 0.03), mat("art", c, 0.7))
box("rug", (-1.2, -2.3, Z0), (1.4, -0.9, Z0 + 0.012), mat("rug", (0.42, 0.16, 0.12), 0.95))
box("door", (0.9, Y0, Z0), (1.8, Y0 + 0.04, 1.3), mat("door", (0.62, 0.55, 0.45), 0.5))

# sunlight through the left window, for warm patches on the floor and far wall
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 3.5
sun.angle = math.radians(2.0)
sun.color = (1.0, 0.93, 0.82)
sun_ob = bpy.data.objects.new("sun", sun)
scene.collection.objects.link(sun_ob)
SUN_TO = (-0.62, 0.36, 0.70)  # direction toward the sun, Blender space
sun_ob.location = (0, 0, 3)
lib.look_at(sun_ob, (-SUN_TO[0], -SUN_TO[1], 3 - SUN_TO[2]))
lib.set_world_color(scene, (0.02, 0.02, 0.02), 1.0)

cam_data = bpy.data.cameras.new("pano")
cam_data.type = "PANO"
cam_data.panorama_type = "EQUIRECTANGULAR"
cam = bpy.data.objects.new("pano", cam_data)
scene.collection.objects.link(cam)
cam.location = (0.0, -0.05, 0.06)
cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)  # image centre looks along +X, as three.js expects
cam_data.clip_start = 0.01
scene.camera = cam

lib.use_gpu_cycles(scene, samples=int(os.environ.get("ENV_SAMPLES", "160")))
scene.cycles.max_bounces = 6
scene.render.resolution_x = 2048
scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "HDR"
scene.render.filepath = os.path.join(TEX, "room.hdr")
bpy.ops.render.render(write_still=True)
# a small ordinary picture of the same thing, to look at
scene.render.resolution_percentage = 50
scene.cycles.samples = 48
scene.view_settings.view_transform = "Filmic" if "Filmic" in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = os.path.join(lib.CHECKS, "room_preview.jpg")
bpy.ops.render.render(write_still=True)

manifest_path = os.path.join(TEX, "manifest.json")
manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
manifest["env"] = {
    "file": "room.hdr", "intensity": 1.0, "background": 1.0,
    "sunDir": [SUN_TO[0], SUN_TO[2], -SUN_TO[1]], "sunColor": "#fff0dc", "sunIntensity": 3.0,
}
json.dump(manifest, open(manifest_path, "w"), indent=1)
print("ENV_DONE", os.path.getsize(os.path.join(TEX, "room.hdr")))
