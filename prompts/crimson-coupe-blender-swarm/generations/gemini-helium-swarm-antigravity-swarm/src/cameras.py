"""Calibrated 5-view studio camera rig matching all 5 reference photographs.

Round 2 Calibration (derived directly from Round 1 overlay_round_01.png &
least-squares wheel/roof projection fit against all 5 reference images):
- Fixed canonical metric coordinates (do NOT zoom out when spec raises ROOF_Z!)
- hero_3q_front: az=38 deg, 60mm, d=7.55m -> matches ref FL=(0.500,0.829), RL=(0.830,0.713), roof=0.257
- view4_3q_rear: az=142 deg, 70mm, d=8.80m -> fixes +66.5px right shift & aligns FL=(0.168,0.728), RL=(0.514,0.830)
- view1_front / view2_side / view3_rear: tightened slightly for 1.00x height/width match
"""

from __future__ import annotations

import math
import bpy
from mathutils import Vector


def _link_to(collection: bpy.types.Collection, obj: bpy.types.Object) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)


def _spec_float(spec, attr: str, default: float) -> float:
    if spec is None:
        return default
    val = getattr(spec, attr, None)
    if val is None and isinstance(spec, dict):
        val = spec.get(attr)
    return float(val) if val is not None else default


def _make_camera(
    collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float,
    clip_start: float = 0.05,
    clip_end: float = 200.0,
) -> bpy.types.Object:
    cdata = bpy.data.cameras.new(name=name)
    cdata.type = "PERSP"
    cdata.sensor_fit = "HORIZONTAL"
    cdata.sensor_width = 36.0
    cdata.lens = lens_mm
    cdata.clip_start = clip_start
    cdata.clip_end = clip_end
    cdata.dof.use_dof = False

    obj = bpy.data.objects.new(name=name, object_data=cdata)
    obj.location = Vector(location)
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    _link_to(collection, obj)
    return obj


def build_cameras(collection: bpy.types.Collection, spec=None) -> dict[str, bpy.types.Object]:
    """Create and return the 5 calibrated studio cameras."""
    y_front = _spec_float(spec, "Y_FRONT", 2.2675)
    y_rear = _spec_float(spec, "Y_REAR", -2.1245)
    y_mid = 0.5 * (y_front + y_rear)

    cams: dict[str, bpy.types.Object] = {}

    # 1. Hero Front-Left 3/4 (R7 polish: tiny ~1.2% zoom in, others locked at 0-3px!)
    az_hero = math.radians(38.0)
    d_hero = 7.39
    cams["hero_3q_front"] = _make_camera(
        collection,
        "Cam_hero_3q_front",
        location=(
            -d_hero * math.sin(az_hero),
            y_mid + d_hero * math.cos(az_hero),
            0.88,
        ),
        target=(0.130, y_mid + 0.154, 0.640),
        lens_mm=60.0,
    )

    # 2. Dead-On Front (+Y looking toward -Y, ~1% zoom in & ~2px down)
    cams["view1_front"] = _make_camera(
        collection,
        "Cam_view1_front",
        location=(0.0, y_mid + 19.0, 0.68),
        target=(0.0, y_mid, 0.721),
        lens_mm=180.0,
    )

    # 3. Dead-On Left Side Profile (-X looking toward +X, tiny zoom ~1.5% closer)
    cams["view2_side"] = _make_camera(
        collection,
        "Cam_view2_side",
        location=(-24.6, y_mid, 0.64),
        target=(0.0, y_mid, 0.754),
        lens_mm=180.0,
    )

    # 4. Dead-On Rear (-Y looking toward +Y, zoom ~1% closer per R3 scale_h=0.979)
    cams["view3_rear"] = _make_camera(
        collection,
        "Cam_view3_rear",
        location=(0.0, y_mid - 19.1, 0.68),
        target=(0.0, y_mid, 0.709),
        lens_mm=180.0,
    )

    # 5. Rear-Left 3/4 (shift car ~6px right back to dead-center!)
    az_r3q = math.radians(139.5)
    d_r3q = 8.90
    cams["view4_3q_rear"] = _make_camera(
        collection,
        "Cam_view4_3q_rear",
        location=(
            -d_r3q * math.sin(az_r3q),
            y_mid + d_r3q * math.cos(az_r3q),
            1.00,
        ),
        target=(0.168, y_mid - 0.174, 0.630),
        lens_mm=70.0,
    )

    return cams
