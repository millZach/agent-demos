"""Shared helpers for the headless Blender asset scripts (Blender 5.2)."""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BUNDLE = os.path.join(
    ROOT, "vendor", "human-base-meshes", "human-base-meshes-bundle-v1.4.1", "human_base_meshes_bundle.blend"
)
WORK = os.path.join(ROOT, "work")
CHECKS = os.path.join(ROOT, "checks")
GAME_ASSETS = os.path.join(ROOT, "game", "assets")
for _d in (WORK, CHECKS, GAME_ASSETS):
    os.makedirs(_d, exist_ok=True)


def reset_scene():
    """Empty file with no objects, metric units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def append_object(blend_path, name):
    """Append one object (by exact name) from another .blend and link it to the scene."""
    with bpy.data.libraries.load(blend_path, link=False) as (src, dst):
        if name not in src.objects:
            raise KeyError(f"{name!r} not in {blend_path}; have e.g. {[n for n in src.objects if 'and' in n]}")
        dst.objects = [name]
    ob = dst.objects[0]
    bpy.context.scene.collection.objects.link(ob)
    return ob


def activate(ob):
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        if o is not None:
            o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def use_gpu_cycles(scene, samples=48, denoise=True):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            got = False
            for d in prefs.devices:
                d.use = d.type == kind
                got = got or d.use
            if got:
                scene.cycles.device = "GPU"
                break
        except Exception as exc:  # noqa: BLE001 - fall back to CPU
            print("GPU setup failed for", kind, exc)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = denoise
    scene.cycles.use_adaptive_sampling = True
    print("CYCLES_DEVICE", scene.cycles.device, prefs.compute_device_type)


def look_at(ob, target):
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera(scene, location, target, lens=50.0, ortho_scale=None):
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(location)
    look_at(cam, target)
    if ortho_scale:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.lens = lens
    cam_data.clip_start = 0.001
    cam_data.clip_end = 100.0
    scene.camera = cam
    return cam


def add_area_light(scene, location, target, power, size, color=(1, 1, 1)):
    data = bpy.data.lights.new("area", "AREA")
    data.energy = power
    data.size = size
    data.color = color
    ob = bpy.data.objects.new("area", data)
    scene.collection.objects.link(ob)
    ob.location = Vector(location)
    look_at(ob, target)
    return ob


def set_world_color(scene, color=(0.05, 0.05, 0.05), strength=1.0):
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1.0)
    bg.inputs[1].default_value = strength
    scene.world = world
    return world


def render_still(scene, path, width=1024, height=768):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def world_bbox(ob):
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def deg(a):
    return math.radians(a)
