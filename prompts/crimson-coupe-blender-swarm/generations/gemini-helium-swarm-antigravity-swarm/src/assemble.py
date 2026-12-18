"""Headless Blender 5.2.1 LTS assembly and Cycles OPTIX renderer.

Usage:
    /usr/bin/blender --background --python src/assemble.py -- \
        --out-dir renders/round_01 --round 1 --views all --res 1280x720 --samples 64
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

# Ensure repository root (parent of src/) is importable regardless of cwd.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

PART_MODULES = [
    ("body_shell", "src.parts.body_shell"),
    ("front_fascia", "src.parts.front_fascia"),
    ("headlights", "src.parts.headlights"),
    ("greenhouse", "src.parts.greenhouse"),
    ("side_details", "src.parts.side_details"),
    ("rear_fascia", "src.parts.rear_fascia"),
    ("taillights", "src.parts.taillights"),
    ("wheels_brakes", "src.parts.wheels_brakes"),
    ("interior", "src.parts.interior"),
]

CANONICAL_VIEWS = [
    "hero_3q_front",
    "view1_front",
    "view2_side",
    "view3_rear",
    "view4_3q_rear",
]


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Assemble and render car replica.")
    parser.add_argument("--out-dir", type=str, required=True, help="Output directory")
    parser.add_argument("--round", type=int, default=1, help="Round number")
    parser.add_argument(
        "--views",
        type=str,
        default="all",
        help="Comma-separated camera names or 'all'",
    )
    parser.add_argument(
        "--res",
        type=str,
        default="1280x720",
        help="Render resolution WxH (e.g. 1280x720, 1920x1080)",
    )
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples")
    parser.add_argument(
        "--save-blend",
        nargs="?",
        const="AUTO",
        default="AUTO",
        help="Save .blend file (default: AUTO -> car_round_NN.blend)",
    )
    parser.add_argument(
        "--no-save-blend",
        action="store_true",
        help="Disable saving .blend file",
    )
    parser.add_argument(
        "--closeup",
        nargs="?",
        const="all",
        default=None,
        help="Render diagnostic closeups: 'all' or comma-separated preset names",
    )
    parser.add_argument(
        "--no-masks",
        action="store_true",
        help="Skip silhouette mask pass",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build scene, save stats/blend, skip rendering",
    )
    return parser.parse_args(argv)


def parse_resolution(res_str: str) -> tuple[int, int]:
    parts = res_str.lower().replace(" ", "").split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid --res value: {res_str!r} (expected WxH)")
    w, h = int(parts[0]), int(parts[1])
    if w <= 0 or h <= 0:
        raise ValueError(f"Resolution must be positive: {w}x{h}")
    return w, h


def get_or_create_collection(
    name: str, parent: bpy.types.Collection | None = None
) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def configure_color_management_defaults(scene: bpy.types.Scene) -> None:
    scene.display_settings.display_device = "sRGB"
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    for look in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def ensure_agx_view_transform(scene: bpy.types.Scene) -> None:
    try:
        if scene.view_settings.view_transform != "AgX":
            scene.view_settings.view_transform = "AgX"
    except Exception:
        pass


def configure_cycles_optix(
    scene: bpy.types.Scene, width: int, height: int, samples: int
) -> dict[str, Any]:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True

    info: dict[str, Any] = {
        "engine": "CYCLES",
        "compute_device_type": "CPU",
        "enabled_devices": [],
        "denoiser": "NONE",
        "denoising_input_passes": None,
        "res": [width, height],
        "samples": samples,
    }

    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_selected = False
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            if hasattr(prefs, "refresh_devices"):
                prefs.refresh_devices()
            else:
                prefs.get_devices()
            matching = [d for d in prefs.devices if d.type == dev_type]
            if matching:
                for d in prefs.devices:
                    d.use = d.type == dev_type
                scene.cycles.device = "GPU"
                info["compute_device_type"] = dev_type
                info["enabled_devices"] = [d.name for d in matching]
                device_selected = True
                break
        except Exception as exc:
            print(f"[assemble] Warning: failed to init {dev_type}: {exc}")

    if not device_selected:
        scene.cycles.device = "CPU"
        info["compute_device_type"] = "CPU"
        info["enabled_devices"] = ["CPU"]

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.01 if samples >= 128 else 0.015
    scene.cycles.adaptive_min_samples = min(16, max(4, samples // 4))

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_direct = 0.0
    scene.cycles.sample_clamp_indirect = 10.0

    # Denoising setup with safe fallbacks for Blender 5.2.
    scene.cycles.use_denoising = True
    denoiser_choices = ["OPTIX", "OPENIMAGEDENOISE"] if device_selected else ["OPENIMAGEDENOISE"]
    for den in denoiser_choices:
        try:
            scene.cycles.denoiser = den
            info["denoiser"] = den
            break
        except Exception:
            continue

    for passes in ("RGB_ALBEDO_NORMAL", "RGB_ALBEDO", "RGB"):
        try:
            scene.cycles.denoising_input_passes = passes
            info["denoising_input_passes"] = passes
            break
        except Exception:
            continue

    return info


def collect_meshes_recursive(col: bpy.types.Collection) -> list[bpy.types.Object]:
    seen: set[int] = set()
    meshes: list[bpy.types.Object] = []

    def _walk(c: bpy.types.Collection) -> None:
        for obj in c.objects:
            if obj.type == "MESH" and obj.as_pointer() not in seen:
                seen.add(obj.as_pointer())
                meshes.append(obj)
        for child in c.children:
            _walk(child)

    _walk(col)
    return meshes


def compute_collection_geometry_stats(
    col: bpy.types.Collection,
) -> dict[str, Any]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    meshes = collect_meshes_recursive(col)
    total_verts = 0
    total_polys = 0
    bb_min = Vector((float("inf"), float("inf"), float("inf")))
    bb_max = Vector((float("-inf"), float("-inf"), float("-inf")))
    has_geom = False

    for obj in meshes:
        if obj.hide_render:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        temp_mesh = None
        try:
            temp_mesh = eval_obj.to_mesh()
            if temp_mesh is not None and len(temp_mesh.vertices) > 0:
                total_verts += len(temp_mesh.vertices)
                total_polys += len(temp_mesh.polygons)
                has_geom = True
                mat_world = obj.matrix_world
                for v in temp_mesh.vertices:
                    wc = mat_world @ v.co
                    if wc.x < bb_min.x:
                        bb_min.x = wc.x
                    if wc.y < bb_min.y:
                        bb_min.y = wc.y
                    if wc.z < bb_min.z:
                        bb_min.z = wc.z
                    if wc.x > bb_max.x:
                        bb_max.x = wc.x
                    if wc.y > bb_max.y:
                        bb_max.y = wc.y
                    if wc.z > bb_max.z:
                        bb_max.z = wc.z
        except Exception as exc:
            print(f"[assemble] Warning: stats failed for {obj.name}: {exc}")
        finally:
            if temp_mesh is not None:
                eval_obj.to_mesh_clear()

    all_objs = set()

    def _walk_objs(c: bpy.types.Collection) -> None:
        for o in c.objects:
            all_objs.add(o.as_pointer())
        for child in c.children:
            _walk_objs(child)

    _walk_objs(col)

    if not has_geom:
        return {
            "object_count": len(all_objs),
            "mesh_count": len(meshes),
            "vertex_count": 0,
            "polygon_count": 0,
            "bbox_min": None,
            "bbox_max": None,
            "bbox_size": None,
        }

    size = bb_max - bb_min
    return {
        "object_count": len(all_objs),
        "mesh_count": len(meshes),
        "vertex_count": total_verts,
        "polygon_count": total_polys,
        "bbox_min": [round(bb_min.x, 5), round(bb_min.y, 5), round(bb_min.z, 5)],
        "bbox_max": [round(bb_max.x, 5), round(bb_max.y, 5), round(bb_max.z, 5)],
        "bbox_size": [round(size.x, 5), round(size.y, 5), round(size.z, 5)],
    }


def make_aimed_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    col.objects.link(cam_obj)
    cam_obj.location = Vector(location)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def build_closeup_cameras(
    spec: Any, col: bpy.types.Collection, bbox: dict[str, Any]
) -> dict[str, bpy.types.Object]:
    """Create diagnostic closeup cameras derived from spec with safe bbox fallbacks."""
    bb_min = bbox.get("bbox_min") or [-0.9475, -2.206, 0.0]
    bb_max = bbox.get("bbox_max") or [0.9475, 2.206, 1.225]
    y_front = getattr(spec, "Y_FRONT", bb_max[1])
    y_rear = getattr(spec, "Y_REAR", bb_min[1])
    front_axle_y = getattr(spec, "FRONT_AXLE_Y", 1.2875)
    rear_axle_y = getattr(spec, "REAR_AXLE_Y", -1.2875)
    tire_r = getattr(spec, "TIRE_RADIUS", 0.34)
    half_w = getattr(spec, "HALF_WIDTH", 0.9475)
    roof_z = getattr(spec, "ROOF_Z", bb_max[2])

    presets = {
        "headlight": (
            (-half_w - 0.85, y_front + 0.95, 0.92),
            (-half_w * 0.68, y_front - 0.45, 0.62),
            70.0,
        ),
        "taillight": (
            (-half_w - 0.95, y_rear - 0.95, 0.95),
            (-half_w * 0.65, y_rear + 0.15, 0.72),
            70.0,
        ),
        "wheel_front": (
            (-half_w - 1.35, front_axle_y + 0.10, tire_r + 0.05),
            (-half_w * 0.88, front_axle_y, tire_r),
            85.0,
        ),
        "wheel_rear": (
            (-half_w - 1.35, rear_axle_y - 0.10, tire_r + 0.05),
            (-half_w * 0.88, rear_axle_y, tire_r),
            85.0,
        ),
        "side_intake": (
            (-half_w - 1.50, rear_axle_y + 1.05, 0.88),
            (-half_w * 0.88, rear_axle_y + 0.65, 0.68),
            75.0,
        ),
        "c_pillar_louvers": (
            (-half_w - 0.95, rear_axle_y - 0.45, roof_z + 0.35),
            (-half_w * 0.42, rear_axle_y + 0.35, roof_z - 0.22),
            70.0,
        ),
        "diffuser": (
            (-0.75, y_rear - 1.85, 0.50),
            (0.0, y_rear + 0.08, 0.32),
            60.0,
        ),
        "interior": (
            (-0.65, front_axle_y + 1.05, roof_z + 0.15),
            (-0.20, 0.10, 0.78),
            55.0,
        ),
    }

    cams: dict[str, bpy.types.Object] = {}
    for name, (loc, tgt, lens) in presets.items():
        cams[name] = make_aimed_camera(f"closeup_{name}", loc, tgt, lens, col)
    return cams


def render_silhouette_masks(
    scene: bpy.types.Scene,
    view_cameras: list[tuple[str, bpy.types.Object]],
    studio_col: bpy.types.Collection,
    out_dir: Path,
    width: int,
    height: int,
) -> dict[str, float]:
    """Render pixel-exact car silhouette alpha masks with Studio hidden."""
    mask_timings: dict[str, float] = {}
    view_layer = scene.view_layers[0]

    # Save state.
    prev_studio_hide = studio_col.hide_render
    prev_film_transp = scene.render.film_transparent
    prev_samples = scene.cycles.samples
    prev_adaptive = scene.cycles.use_adaptive_sampling
    prev_denoise = scene.cycles.use_denoising
    prev_bounces = scene.cycles.max_bounces
    prev_diff = scene.cycles.diffuse_bounces
    prev_glossy = scene.cycles.glossy_bounces
    prev_trans = scene.cycles.transmission_bounces
    prev_transp_max = scene.cycles.transparent_max_bounces
    prev_override = view_layer.material_override
    prev_color_mode = scene.render.image_settings.color_mode
    prev_world = scene.world

    # Also hide any direct studio light/mesh accidentally placed outside studio_col.
    extra_hidden: list[bpy.types.Object] = []
    for obj in scene.objects:
        if obj.type == "LIGHT" and not obj.hide_render:
            obj.hide_render = True
            extra_hidden.append(obj)

    mask_mat = bpy.data.materials.new("__silhouette_mask_mat")
    if mask_mat.node_tree is None:
        mask_mat.use_nodes = True
    nt = mask_mat.node_tree
    nt.nodes.clear()
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])

    try:
        studio_col.hide_render = True
        scene.render.film_transparent = True
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = 1
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 0
        scene.cycles.diffuse_bounces = 0
        scene.cycles.glossy_bounces = 0
        scene.cycles.transmission_bounces = 0
        scene.cycles.transparent_max_bounces = 0
        scene.world = None
        view_layer.material_override = mask_mat

        for name, cam in view_cameras:
            t0 = time.perf_counter()
            scene.camera = cam
            out_path = out_dir / f"mask_{name}.png"
            scene.render.filepath = str(out_path)
            bpy.ops.render.render(write_still=True)
            mask_timings[name] = round(time.perf_counter() - t0, 3)
            print(f"[assemble] Mask {name} -> {out_path.name} ({mask_timings[name]:.2f}s)")
    finally:
        studio_col.hide_render = prev_studio_hide
        for obj in extra_hidden:
            obj.hide_render = False
        scene.render.film_transparent = prev_film_transp
        scene.cycles.samples = prev_samples
        scene.cycles.use_adaptive_sampling = prev_adaptive
        scene.cycles.use_denoising = prev_denoise
        scene.cycles.max_bounces = prev_bounces
        scene.cycles.diffuse_bounces = prev_diff
        scene.cycles.glossy_bounces = prev_glossy
        scene.cycles.transmission_bounces = prev_trans
        scene.cycles.transparent_max_bounces = prev_transp_max
        view_layer.material_override = prev_override
        scene.render.image_settings.color_mode = prev_color_mode
        scene.world = prev_world
        bpy.data.materials.remove(mask_mat, do_unlink=True)

    return mask_timings


def main() -> int:
    t_total_start = time.perf_counter()
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = parse_resolution(args.res)

    stats: dict[str, Any] = {
        "round": args.round,
        "blender_version": bpy.app.version_string,
        "out_dir": str(out_dir),
        "modules": {},
        "errors": [],
        "cycles": {},
        "car_stats": {},
        "render_timings": {},
        "mask_timings": {},
        "closeup_timings": {},
        "blend_file": None,
        "total_seconds": 0.0,
    }

    def record_error(stage: str, tb: str) -> None:
        print(f"\n=== ERROR [{stage}] ===\n{tb}=== END ERROR ===\n", flush=True)
        stats["errors"].append({"stage": stage, "traceback": tb})

    print(
        f"[assemble] Round {args.round} | Blender {bpy.app.version_string} | "
        f"res={width}x{height} | samples={args.samples} | out={out_dir}",
        flush=True,
    )

    scene = reset_scene()
    configure_color_management_defaults(scene)

    car_root = get_or_create_collection("Car")
    studio_col = get_or_create_collection("Studio")
    cameras_col = get_or_create_collection("Cameras")

    # 1. Core spec
    spec = None
    try:
        spec = importlib.import_module("src.car_spec")
        stats["modules"]["car_spec"] = {"status": "ok"}
    except Exception:
        tb = traceback.format_exc()
        stats["modules"]["car_spec"] = {"status": "error", "error": tb}
        record_error("src.car_spec", tb)

    # 2. Materials
    mats: dict[str, Any] = {}
    try:
        materials_mod = importlib.import_module("src.materials")
        mats = materials_mod.build_materials()
        if not isinstance(mats, dict):
            raise TypeError(f"build_materials() returned {type(mats)}, expected dict")
        stats["modules"]["materials"] = {
            "status": "ok",
            "material_count": len(mats),
            "material_keys": sorted(mats.keys()),
        }
        print(f"[assemble] Loaded {len(mats)} materials.", flush=True)
    except Exception:
        tb = traceback.format_exc()
        stats["modules"]["materials"] = {"status": "error", "error": tb}
        record_error("src.materials", tb)

    # 3. Studio environment
    try:
        studio_mod = importlib.import_module("src.studio_env")
        t0 = time.perf_counter()
        studio_mod.build_studio(studio_col, mats, spec)
        ensure_agx_view_transform(scene)
        stats["modules"]["studio_env"] = {
            "status": "ok",
            "build_seconds": round(time.perf_counter() - t0, 3),
        }
        print("[assemble] Built studio environment.", flush=True)
    except Exception:
        tb = traceback.format_exc()
        stats["modules"]["studio_env"] = {"status": "error", "error": tb}
        record_error("src.studio_env", tb)

    # 4. Cameras
    cameras: dict[str, bpy.types.Object] = {}
    try:
        cameras_mod = importlib.import_module("src.cameras")
        t0 = time.perf_counter()
        cameras = cameras_mod.build_cameras(cameras_col, spec)
        if not isinstance(cameras, dict) or not cameras:
            raise RuntimeError(f"build_cameras() returned empty/invalid: {cameras!r}")
        stats["modules"]["cameras"] = {
            "status": "ok",
            "camera_names": sorted(cameras.keys()),
            "build_seconds": round(time.perf_counter() - t0, 3),
        }
        print(f"[assemble] Built cameras: {list(cameras.keys())}", flush=True)
    except Exception:
        tb = traceback.format_exc()
        stats["modules"]["cameras"] = {"status": "error", "error": tb}
        record_error("src.cameras", tb)

    # 5. All 9 car part modules
    for short_name, mod_path in PART_MODULES:
        part_col = get_or_create_collection(f"Car_{short_name}", parent=car_root)
        t0 = time.perf_counter()
        try:
            mod = importlib.import_module(mod_path)
            if not hasattr(mod, "build"):
                raise AttributeError(f"{mod_path} missing required build(collection, mats, spec)")
            result = mod.build(part_col, mats, spec)
            elapsed = round(time.perf_counter() - t0, 3)
            gstats = compute_collection_geometry_stats(part_col)
            stats["modules"][short_name] = {
                "status": "ok",
                "build_seconds": elapsed,
                "returned_count": len(result) if isinstance(result, (list, tuple)) else 0,
                **gstats,
            }
            print(
                f"[assemble] Built {short_name}: "
                f"{gstats['mesh_count']} meshes, {gstats['vertex_count']} verts "
                f"({elapsed:.2f}s)",
                flush=True,
            )
        except Exception:
            tb = traceback.format_exc()
            stats["modules"][short_name] = {
                "status": "error",
                "build_seconds": round(time.perf_counter() - t0, 3),
                "error": tb,
            }
            record_error(mod_path, tb)

    # 6. Aggregate car stats + sanity checks
    bpy.context.view_layer.update()
    car_stats = compute_collection_geometry_stats(car_root)
    stats["car_stats"] = car_stats
    print(
        f"[assemble] TOTAL CAR: objects={car_stats['object_count']} "
        f"meshes={car_stats['mesh_count']} verts={car_stats['vertex_count']} "
        f"polys={car_stats['polygon_count']}",
        flush=True,
    )
    print(
        f"[assemble] BBOX min={car_stats['bbox_min']} max={car_stats['bbox_max']} "
        f"size={car_stats['bbox_size']}",
        flush=True,
    )

    # 7. Configure Cycles OPTIX
    ensure_agx_view_transform(scene)
    cycles_info = configure_cycles_optix(scene, width, height, args.samples)
    stats["cycles"] = cycles_info
    stats["color_management"] = {
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": round(float(scene.view_settings.exposure), 4),
    }
    print(
        f"[assemble] Cycles: {cycles_info['compute_device_type']} "
        f"{cycles_info['enabled_devices']} | denoiser={cycles_info['denoiser']} "
        f"({cycles_info['denoising_input_passes']}) | AgX={scene.view_settings.look}",
        flush=True,
    )

    # Determine views to render
    if args.views.strip().lower() == "all":
        requested_views = [v for v in CANONICAL_VIEWS if v in cameras]
        for extra in sorted(cameras.keys()):
            if extra not in requested_views:
                requested_views.append(extra)
    else:
        requested_views = [v.strip() for v in args.views.split(",") if v.strip()]

    if requested_views and requested_views[0] in cameras:
        scene.camera = cameras[requested_views[0]]

    # 8. Save .blend file BEFORE silhouette mask overrides
    if not args.no_save_blend and args.save_blend:
        if args.save_blend == "AUTO":
            blend_path = out_dir / f"car_round_{args.round:02d}.blend"
        else:
            blend_path = Path(args.save_blend)
            if not blend_path.is_absolute():
                blend_path = out_dir / blend_path
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        stats["blend_file"] = str(blend_path)
        print(f"[assemble] Saved blend: {blend_path}", flush=True)

    # 9. Render beauty views
    exit_code = 0
    if not args.dry_run:
        if not cameras:
            record_error("render", "No cameras available; cannot render.")
            exit_code = 2
        else:
            valid_cam_pairs: list[tuple[str, bpy.types.Object]] = []
            for vname in requested_views:
                cam = cameras.get(vname)
                if cam is None:
                    record_error("render", f"Requested camera {vname!r} not found in {list(cameras.keys())}")
                    continue
                valid_cam_pairs.append((vname, cam))

            for vname, cam in valid_cam_pairs:
                t0 = time.perf_counter()
                scene.camera = cam
                out_path = out_dir / f"{vname}.png"
                scene.render.filepath = str(out_path)
                print(f"[assemble] Rendering {vname} -> {out_path.name} ...", flush=True)
                try:
                    bpy.ops.render.render(write_still=True)
                    dt = round(time.perf_counter() - t0, 3)
                    stats["render_timings"][vname] = dt
                    print(f"[assemble] Rendered {vname} in {dt:.2f}s", flush=True)
                except Exception:
                    tb = traceback.format_exc()
                    record_error(f"render:{vname}", tb)

            # 10. Optional closeup renders
            if args.closeup:
                closeup_col = get_or_create_collection("CloseupCameras")
                closeups = build_closeup_cameras(spec, closeup_col, car_stats)
                if args.closeup.strip().lower() == "all":
                    chosen = list(closeups.keys())
                else:
                    chosen = [c.strip() for c in args.closeup.split(",") if c.strip()]
                for cname in chosen:
                    ccam = closeups.get(cname)
                    if ccam is None:
                        continue
                    t0 = time.perf_counter()
                    scene.camera = ccam
                    cpath = out_dir / f"closeup_{cname}.png"
                    scene.render.filepath = str(cpath)
                    try:
                        bpy.ops.render.render(write_still=True)
                        dt = round(time.perf_counter() - t0, 3)
                        stats["closeup_timings"][cname] = dt
                        print(f"[assemble] Closeup {cname} in {dt:.2f}s", flush=True)
                    except Exception:
                        tb = traceback.format_exc()
                        record_error(f"closeup:{cname}", tb)

            # 11. Pixel-exact silhouette masks for compare_refs.py
            if not args.no_masks and valid_cam_pairs:
                try:
                    stats["mask_timings"] = render_silhouette_masks(
                        scene, valid_cam_pairs, studio_col, out_dir, width, height
                    )
                except Exception:
                    tb = traceback.format_exc()
                    record_error("silhouette_masks", tb)

    stats["total_seconds"] = round(time.perf_counter() - t_total_start, 3)
    stats_path = out_dir / "build_stats.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(
        f"[assemble] DONE in {stats['total_seconds']:.2f}s | "
        f"errors={len(stats['errors'])} | stats={stats_path}",
        flush=True,
    )
    if stats["errors"]:
        failed_stages = [e["stage"] for e in stats["errors"]]
        print(f"[assemble] FAILED STAGES: {failed_stages}", flush=True)
    return exit_code


if __name__ == "__main__":
    code = main()
    if code != 0:
        sys.exit(code)
