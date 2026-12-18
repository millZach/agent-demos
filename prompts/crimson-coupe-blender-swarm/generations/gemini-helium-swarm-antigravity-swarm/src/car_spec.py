"""Single Source of Truth dimensional spec & spline evaluator for the crimson mid-engine coupe.

Pure Python (no bpy dependency) so all part builders, shader setups, camera calibrators,
and local validators import identical millimeter-accurate canonical coordinates.

Canonical Coordinate System (meters):
    +X = Right (passenger)
    -X = Left  (driver, faces camera in hero, side, and rear-3/4 views)
    +Y = Forward (nose)
    -Y = Rear    (tail)
     Y = 0.0     Wheelbase midpoint
    +Z = Up
     Z = 0.0     Studio floor (tire contact patch)
"""

from __future__ import annotations

import json
import math
import os
from typing import Iterable, Sequence

# ---------------------------------------------------------------------------
# Official & Cross-Validated Core Dimensions (meters)
# ---------------------------------------------------------------------------
LENGTH = 4.392           # R2: front splitter trimmed ~20mm to match ref_view2_side silhouette
NOMINAL_LENGTH = 4.412
WIDTH = 1.895
HALF_WIDTH = 0.9475
HEIGHT = 1.249           # R2: +24mm domed mid-roof crown (matches ref front/rear/side arch)
ROOF_Z = 1.249
NOMINAL_HEIGHT = 1.225

WHEELBASE = 2.575
FRONT_OVERHANG = 0.980   # R2: trimmed 20mm from 1.000
REAR_OVERHANG = 0.837

FRONT_AXLE_Y = WHEELBASE * 0.5       # +1.2875
REAR_AXLE_Y = -WHEELBASE * 0.5       # -1.2875

Y_FRONT = FRONT_AXLE_Y + FRONT_OVERHANG   # +2.2675 (carbon splitter leading tip)
Y_REAR = REAR_AXLE_Y - REAR_OVERHANG      # -2.1245 (rear bumper/diffuser envelope)

NOSE_BODY_Y = 2.255          # painted crimson front nose leading edge
TAIL_BODY_Y = -2.075         # painted crimson rear bumper trailing edge (center)
DUCKTAIL_Y = -1.985          # ducktail spoiler trailing lip
DUCKTAIL_TIP_Z = 0.905

GROUND_CLEARANCE = 0.118     # rocker / carbon skirt bottom edge
SPLITTER_Z = 0.102           # front carbon splitter bottom edge
NOSE_TIP_Z = 0.295           # painted nose prow apex Z
UNDERBODY_Z = 0.125          # flat sealed underbody chassis pan

ROOF_HALF_WIDTH = 0.505      # roof glass/canopy outer half-width (~1.01 m)
MIRROR_HALF_WIDTH = 0.990    # wing mirror outer tip (~1.98 m total)

# ---------------------------------------------------------------------------
# Wheels, Tires, Brakes & Wheel-Arch Cutouts (meters)
# ---------------------------------------------------------------------------
TIRE_RADIUS = 0.348          # R2: +8mm front / +9mm rear for tight ~29-30mm arch fill
TIRE_RADIUS_FRONT = 0.348
TIRE_RADIUS_REAR = 0.352
TIRE_WIDTH_FRONT = 0.245
TIRE_WIDTH_REAR = 0.295

RIM_RADIUS = 0.289           # 20-inch outer rim lip flange (preserves 0.830 rim/tire ratio)
RIM_RADIUS_FRONT = 0.289
RIM_RADIUS_REAR = 0.289
RIM_WIDTH_FRONT = 0.228
RIM_WIDTH_REAR = 0.278

ROTOR_RADIUS_FRONT = 0.212   # ~73% of inner rim diameter
ROTOR_RADIUS_REAR = 0.204

TRACK_HALF_FRONT = 0.790     # tire outer X = 0.9125 (tucked ~15 mm inside front fender)
TRACK_HALF_REAR = 0.795      # tire outer X = 0.9425 (flush inside rear haunch 0.9475)

FRONT_ARCH_RADIUS = 0.378    # ~30 mm fender arch gap above 0.348m front tire (lip Z=0.726)
REAR_ARCH_RADIUS = 0.382     # ~30 mm fender arch gap above 0.352m rear tire (lip Z=0.734)
ARCH_LIP_THICKNESS = 0.025   # rolled inward fender return flange thickness

WHEEL_CENTERS: dict[str, tuple[float, float, float]] = {
    "FL": (-TRACK_HALF_FRONT, FRONT_AXLE_Y, TIRE_RADIUS_FRONT),
    "FR": (TRACK_HALF_FRONT, FRONT_AXLE_Y, TIRE_RADIUS_FRONT),
    "RL": (-TRACK_HALF_REAR, REAR_AXLE_Y, TIRE_RADIUS_REAR),
    "RR": (TRACK_HALF_REAR, REAR_AXLE_Y, TIRE_RADIUS_REAR),
}

WHEEL_SPEC = {
    "front": {
        "axle_y": FRONT_AXLE_Y,
        "track_half": TRACK_HALF_FRONT,
        "tire_radius": TIRE_RADIUS_FRONT,
        "tire_width": TIRE_WIDTH_FRONT,
        "rim_radius": RIM_RADIUS_FRONT,
        "rim_width": RIM_WIDTH_FRONT,
        "rotor_radius": ROTOR_RADIUS_FRONT,
        "arch_radius": FRONT_ARCH_RADIUS,
        "arch_top_z": TIRE_RADIUS_FRONT + FRONT_ARCH_RADIUS,
        "caliper_angle_side_deg": 0.0,   # rearward side (-Y) of front rotor
        "caliper_y_sign": -1,
    },
    "rear": {
        "axle_y": REAR_AXLE_Y,
        "track_half": TRACK_HALF_REAR,
        "tire_radius": TIRE_RADIUS_REAR,
        "tire_width": TIRE_WIDTH_REAR,
        "rim_radius": RIM_RADIUS_REAR,
        "rim_width": RIM_WIDTH_REAR,
        "rotor_radius": ROTOR_RADIUS_REAR,
        "arch_radius": REAR_ARCH_RADIUS,
        "arch_top_z": TIRE_RADIUS_REAR + REAR_ARCH_RADIUS,
        "caliper_angle_side_deg": 180.0, # forward side (+Y) of rear rotor
        "caliper_y_sign": 1,
    },
}

# ---------------------------------------------------------------------------
# Longitudinal Profile Control Points (ordered -Y tail -> +Y nose)
# ---------------------------------------------------------------------------
# Overall vehicle centerline top silhouette (diffuser/bumper -> ducktail -> rear glass
# -> roof crown -> windshield -> hood deck -> nose tip)
TOP_CENTER_PROFILE: list[tuple[float, float]] = [
    (-2.1245, 0.480),
    (-2.075, 0.680),
    (-2.020, 0.835),
    (-1.985, 0.905),
    (-1.820, 0.896),
    (-1.620, 0.928),
    (-1.400, 1.005),
    (-1.150, 1.088),
    (-0.900, 1.162),
    (-0.820, 1.178),
    (-0.620, 1.213),
    (-0.380, 1.236),
    (-0.100, 1.249),
    (0.160, 1.242),
    (0.360, 1.226),
    (0.440, 1.214),
    (0.600, 1.128),
    (0.790, 1.002),
    (0.970, 0.880),
    (1.150, 0.842),
    (1.400, 0.785),
    (1.650, 0.718),
    (1.880, 0.635),
    (2.055, 0.552),
    (2.190, 0.452),
    (2.255, 0.330),
]

# Painted front hood center curve (cowl -> nose lip)
HOOD_CENTER_PTS: list[tuple[float, float]] = [
    (0.970, 0.878),
    (1.120, 0.845),
    (1.2875, 0.812),
    (1.480, 0.766),
    (1.680, 0.708),
    (1.880, 0.632),
    (2.055, 0.546),
    (2.180, 0.455),
    (2.255, 0.330),
]

# Outer fender crest & haunch crown curve (tail -> rear haunch -> upper door -> front fender -> nose)
FENDER_CREST_PTS: list[tuple[float, float]] = [
    (-2.065, 0.735),
    (-1.970, 0.875),
    (-1.820, 0.912),
    (-1.600, 0.955),
    (-1.350, 0.998),
    (-1.120, 1.008),
    (-0.900, 0.985),
    (-0.720, 0.935),
    (-0.500, 0.885),
    (-0.200, 0.845),
    (0.150, 0.822),
    (0.500, 0.820),
    (0.790, 0.835),
    (1.020, 0.862),
    (1.240, 0.874),
    (1.420, 0.858),
    (1.600, 0.808),
    (1.780, 0.730),
    (1.960, 0.625),
    (2.120, 0.495),
    (2.210, 0.370),
]

# Roof centerline dome curve (R2: +24mm rounder convex arch matching ref front/rear/side)
ROOF_CENTER_PTS: list[tuple[float, float]] = [
    (-0.820, 1.178),
    (-0.620, 1.213),
    (-0.380, 1.236),
    (-0.100, 1.249),
    (0.160, 1.242),
    (0.350, 1.226),
    (0.440, 1.214),
]

# Roof rail outer edge (stronger transverse crown camber: ~73mm drop from center apex)
ROOF_EDGE_PTS: list[tuple[float, float, float]] = [
    (0.420, -0.820, 1.126),
    (0.460, -0.600, 1.154),
    (0.492, -0.350, 1.171),
    (0.505, -0.100, 1.176),
    (0.498, 0.160, 1.169),
    (0.478, 0.380, 1.155),
    (0.462, 0.440, 1.148),
]

# Windshield centerline slope (cowl base -> header)
WINDSHIELD_CENTER_PTS: list[tuple[float, float]] = [
    (0.440, 1.214),
    (0.560, 1.148),
    (0.700, 1.060),
    (0.840, 0.968),
    (0.970, 0.880),
]

# Rear engine hatch glass centerline slope (R2: slightly fuller fastback profile)
REAR_GLASS_CENTER_PTS: list[tuple[float, float]] = [
    (-1.620, 0.928),
    (-1.420, 0.996),
    (-1.220, 1.064),
    (-1.020, 1.126),
    (-0.820, 1.178),
]

# Rear painted deck & ducktail curve (tail lip -> rear glass base)
DECK_CENTER_PTS: list[tuple[float, float]] = [
    (-2.020, 0.835),
    (-1.985, 0.905),
    (-1.910, 0.900),
    (-1.780, 0.896),
    (-1.620, 0.920),
]

# Lower chassis / sill / bumper chin profile (tail -> nose)
UNDERBODY_Z_PTS: list[tuple[float, float]] = [
    (-2.1245, 0.165),
    (-2.010, 0.138),
    (-1.850, 0.128),
    (-1.660, 0.128),
    (-0.910, 0.122),
    (0.000, 0.118),
    (0.910, 0.118),
    (1.660, 0.120),
    (1.880, 0.115),
    (2.110, 0.106),
    (2.2675, 0.102),
]

# Planform outer half-width at shoulder height (R2: fuller rear outer bumper wrap, trimmed nose)
PLANFORM_WIDTH_PTS: list[tuple[float, float]] = [
    (-2.1245, 0.620),
    (-2.060, 0.790),
    (-1.970, 0.878),
    (-1.820, 0.922),
    (-1.650, 0.940),
    (-1.480, 0.945),
    (-1.2875, 0.9475),
    (-1.080, 0.944),
    (-0.900, 0.934),
    (-0.720, 0.918),
    (-0.540, 0.900),
    (-0.350, 0.892),
    (-0.100, 0.890),
    (0.150, 0.892),
    (0.400, 0.896),
    (0.650, 0.903),
    (0.900, 0.916),
    (1.100, 0.924),
    (1.2875, 0.928),
    (1.490, 0.924),
    (1.680, 0.912),
    (1.860, 0.875),
    (2.015, 0.800),
    (2.140, 0.675),
    (2.225, 0.505),
    (2.2675, 0.330),
]

# Rocker/lower-skirt half-width (R2: fuller rear corner wrap enclosing diffuser/vents)
ROCKER_WIDTH_PTS: list[tuple[float, float]] = [
    (-2.1245, 0.590),
    (-1.980, 0.835),
    (-1.720, 0.898),
    (-1.2875, 0.912),
    (-0.900, 0.890),
    (-0.620, 0.858),
    (-0.200, 0.838),
    (0.300, 0.838),
    (0.700, 0.848),
    (0.950, 0.862),
    (1.2875, 0.890),
    (1.700, 0.862),
    (1.955, 0.770),
    (2.135, 0.640),
    (2.2675, 0.320),
]

# Greenhouse roof/canopy outer half-width (rear glass base -> roof crown -> A-pillar base)
ROOF_WIDTH_PTS: list[tuple[float, float]] = [
    (-1.620, 0.365),
    (-1.350, 0.435),
    (-1.050, 0.485),
    (-0.820, 0.508),
    (-0.550, 0.515),
    (-0.100, 0.512),
    (0.300, 0.495),
    (0.440, 0.482),
    (0.700, 0.590),
    (0.960, 0.715),
]

# Beltline outer 3D curve (+X side, ordered from front A-pillar base to rear ducktail corner)
BELTLINE_CTRL_PTS: list[tuple[float, float, float]] = [
    (0.720, 0.910, 0.868),
    (0.785, 0.700, 0.858),
    (0.820, 0.420, 0.840),
    (0.818, 0.120, 0.838),
    (0.810, -0.180, 0.860),
    (0.790, -0.450, 0.902),
    (0.745, -0.680, 0.946),
    (0.725, -0.820, 0.968),
    (0.780, -1.080, 0.985),
    (0.825, -1.350, 0.982),
    (0.835, -1.620, 0.948),
    (0.805, -1.860, 0.905),
    (0.740, -1.980, 0.880),
]

# Rocker lower 3D curve (+X side, ordered from front arch bottom to rear arch bottom)
ROCKER_CTRL_PTS: list[tuple[float, float, float]] = [
    (0.848, 0.905, 0.118),
    (0.842, 0.650, 0.118),
    (0.838, 0.300, 0.118),
    (0.838, 0.000, 0.118),
    (0.842, -0.320, 0.120),
    (0.858, -0.620, 0.122),
    (0.890, -0.905, 0.124),
]

# Side window teardrop curves (+X side, ordered rear tip -> front A-pillar corner)
SIDE_WINDOW_UPPER_PTS: list[tuple[float, float, float]] = [
    (0.708, -0.760, 0.972),
    (0.618, -0.580, 1.085),
    (0.555, -0.350, 1.148),
    (0.530, -0.100, 1.158),
    (0.525, 0.150, 1.142),
    (0.545, 0.380, 1.102),
    (0.620, 0.600, 1.010),
    (0.742, 0.790, 0.888),
]

SIDE_WINDOW_LOWER_PTS: list[tuple[float, float, float]] = [
    (0.708, -0.760, 0.972),
    (0.745, -0.540, 0.916),
    (0.778, -0.260, 0.878),
    (0.790, 0.040, 0.856),
    (0.792, 0.340, 0.858),
    (0.778, 0.620, 0.872),
    (0.742, 0.790, 0.888),
]

B_PILLAR_TOP_POS = (0.535, -0.180, 1.156)   # +X side (mirror for -X)
B_PILLAR_BOT_POS = (0.778, -0.250, 0.878)

# ---------------------------------------------------------------------------
# Exact Component Bounding Boxes (canonical meters, abs_x = half-side symmetric)
# ---------------------------------------------------------------------------
BBOXES: dict[str, dict] = {
    "headlight": {
        "abs_x": (0.515, 0.855),
        "y": (1.340, 1.985),
        "z": (0.435, 0.725),
    },
    "hood_vent": {
        "abs_x": (0.300, 0.610),
        "y": (1.060, 1.620),
        "z": (0.715, 0.845),
    },
    "center_grille": {
        "abs_x": (0.000, 0.470),
        "y": (2.100, 2.268),
        "z": (0.155, 0.360),
    },
    "front_radar_pods": {
        "center_abs_x": 0.285,
        "y": 2.225,
        "z": 0.282,
        "radius": 0.024,
        "aux_sensor_x": 0.390,   # small circular bezel near top-right in ref_view1_front.jpg
        "aux_sensor_z": 0.338,
        "aux_sensor_radius": 0.015,
    },
    "front_side_intake": {
        "abs_x": (0.460, 0.815),
        "y": (1.920, 2.220),
        "z": (0.150, 0.375),
    },
    "front_splitter": {
        "abs_x": (0.000, 0.895),
        "y": (1.730, 2.2675),
        "z": (0.102, 0.148),
    },
    "windshield": {
        "abs_x": (0.000, 0.720),
        "y": (0.420, 0.985),
        "z": (0.875, 1.214),
    },
    "roof_canopy": {
        "abs_x": (0.000, 0.565),
        "y": (-0.820, 0.440),
        "z": (1.126, 1.249),
    },
    "rear_glass": {
        "abs_x": (0.000, 0.445),
        "y": (-1.620, -0.800),
        "z": (0.928, 1.178),
    },
    "cpillar_louvers": {
        "abs_x": (0.415, 0.565),
        "y": (-1.500, -0.860),
        "z": (0.955, 1.172),
        "slots": 4,
    },
    "side_window": {
        "abs_x": (0.510, 0.792),
        "y": (-0.760, 0.790),
        "z": (0.856, 1.158),
    },
    "side_intake": {
        "abs_x": (0.745, 0.920),
        "y": (-0.850, -0.440),
        "z": (0.585, 0.920),
    },
    "side_skirt": {
        "abs_x": (0.740, 0.915),
        "y": (-0.905, 0.905),
        "z": (0.118, 0.305),
    },
    "door_handle": {
        "abs_x": (0.835, 0.892),
        "y": (-0.475, -0.325),
        "z": (0.770, 0.808),
    },
    "wing_mirror": {
        "abs_x": (0.760, MIRROR_HALF_WIDTH),
        "y": (0.490, 0.690),
        "z": (0.825, 0.945),
    },
    "cpillar_accent": {
        "abs_x": (0.640, 0.720),
        "y": (-0.935, -0.805),
        "z": (0.960, 1.030),
    },
    "ducktail": {
        "abs_x": (0.000, 0.820),
        "y": (-2.015, -1.780),
        "z": (0.865, 0.912),
    },
    "upper_rear_trim_bar": {
        "abs_x": (0.000, 0.560),
        "y": (-2.035, -1.965),
        "z": (0.830, 0.862),
    },
    "taillight": {
        "abs_x": (0.325, 0.855),
        "y": (-2.025, -1.775),
        "z": (0.710, 0.852),
    },
    "rear_corner_vent": {
        "abs_x": (0.680, 0.835),
        "y": (-2.045, -1.915),
        "z": (0.390, 0.640),
    },
    "rear_diffuser": {
        "abs_x": (0.000, 0.820),
        "y": (-2.105, -1.930),
        "z": (0.118, 0.472),
        "strake_abs_x": (0.180, 0.565),
    },
    "exhaust_tip": {
        "center_abs_x": 0.460,
        "y_exit": -2.068,
        "y_inner": -1.920,
        "center_z": 0.305,
        "outer_radius": 0.058,
        "inner_radius": 0.044,
    },
    "rear_plate_panel": {
        "abs_x": (0.000, 0.258),
        "y": (-2.072, -2.040),
        "z": (0.295, 0.415),
    },
    "interior_cabin": {
        "abs_x": (0.000, 0.680),
        "y": (-0.600, 0.860),
        "z": (0.240, 1.120),
        "seat_center_abs_x": 0.335,
        "steering_side_x": -0.335,   # LHD (driver on left -X, matching ref_view1_front/hero!)
    },
}

# ---------------------------------------------------------------------------
# Pure-Python Spline & Lookup Helpers
# ---------------------------------------------------------------------------
def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def eval_spline(pts: Sequence[Sequence[float]], t: float, closed: bool = False) -> tuple[float, ...]:
    """Evaluate a Catmull-Rom spline through N-D control points for t in [0, 1]."""
    n = len(pts)
    if n == 0:
        raise ValueError("eval_spline requires at least one point")
    dim = len(pts[0])
    if n == 1:
        return tuple(float(c) for c in pts[0])
    if closed:
        tt = (t % 1.0) * n
        i = int(math.floor(tt)) % n
        u = tt - math.floor(tt)
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
    else:
        t_c = _clamp(t, 0.0, 1.0)
        tt = t_c * (n - 1)
        i = min(int(math.floor(tt)), n - 2)
        u = tt - i
        p1 = pts[i]
        p2 = pts[i + 1]
        p0 = pts[i - 1] if i > 0 else [2.0 * p1[d] - p2[d] for d in range(dim)]
        p3 = pts[i + 2] if (i + 2) < n else [2.0 * p2[d] - p1[d] for d in range(dim)]

    u2 = u * u
    u3 = u2 * u
    out = []
    for d in range(dim):
        v = 0.5 * (
            (2.0 * p1[d])
            + (-p0[d] + p2[d]) * u
            + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * u2
            + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * u3
        )
        out.append(float(v))
    return tuple(out)


def eval_curve_1d(pts_xv: Sequence[tuple[float, float]], x: float) -> float:
    """Evaluate a monotone cubic Hermite (Fritsch-Carlson) curve sorted by ascending x."""
    n = len(pts_xv)
    if n == 0:
        raise ValueError("eval_curve_1d requires at least one point")
    if n == 1:
        return float(pts_xv[0][1])
    if x <= pts_xv[0][0]:
        return float(pts_xv[0][1])
    if x >= pts_xv[-1][0]:
        return float(pts_xv[-1][1])

    # Compute secant slopes
    hs = [pts_xv[i + 1][0] - pts_xv[i][0] for i in range(n - 1)]
    ds = [(pts_xv[i + 1][1] - pts_xv[i][1]) / hs[i] if hs[i] != 0.0 else 0.0 for i in range(n - 1)]

    # Tangents with Fritsch-Carlson monotonicity clamp (zero overshoot!)
    m = [0.0] * n
    m[0] = ds[0]
    m[-1] = ds[-1]
    for i in range(1, n - 1):
        if ds[i - 1] * ds[i] <= 0.0:
            m[i] = 0.0
        else:
            m[i] = 0.5 * (ds[i - 1] + ds[i])

    for i in range(n - 1):
        if ds[i] == 0.0:
            m[i] = 0.0
            m[i + 1] = 0.0
        else:
            a = m[i] / ds[i]
            b = m[i + 1] / ds[i]
            s = a * a + b * b
            if s > 9.0:
                tau = 3.0 / math.sqrt(s)
                m[i] = tau * a * ds[i]
                m[i + 1] = tau * b * ds[i]

    # Locate segment
    lo, hi = 0, n - 2
    while lo <= hi:
        mid = (lo + hi) // 2
        if pts_xv[mid][0] <= x <= pts_xv[mid + 1][0]:
            lo = mid
            break
        elif x < pts_xv[mid][0]:
            hi = mid - 1
        else:
            lo = mid + 1
    i = max(0, min(n - 2, lo))
    h = hs[i]
    if h == 0.0:
        return float(pts_xv[i][1])
    t = (x - pts_xv[i][0]) / h
    t2 = t * t
    t3 = t2 * t
    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2
    return float(h00 * pts_xv[i][1] + h10 * h * m[i] + h01 * pts_xv[i + 1][1] + h11 * h * m[i + 1])


def center_z_top(y: float) -> float:
    """Overall vehicle centerline Z height from rear tail (Y_REAR) to nose (Y_FRONT)."""
    return eval_curve_1d(TOP_CENTER_PROFILE, y)


def hood_z(y: float) -> float:
    """Painted front hood centerline Z height (cowl y=0.97 to nose y=2.27)."""
    return eval_curve_1d(HOOD_CENTER_PTS, y)


def roof_z(y: float) -> float:
    """Roof dome centerline Z height (rear canopy edge y=-0.82 to header y=0.44)."""
    return eval_curve_1d(ROOF_CENTER_PTS, y)


def windshield_z(y: float) -> float:
    """Windshield centerline Z height (header y=0.44 to cowl y=0.97)."""
    pts_asc = sorted(WINDSHIELD_CENTER_PTS, key=lambda p: p[0])
    return eval_curve_1d(pts_asc, y)


def rear_glass_z(y: float) -> float:
    """Rear engine glass centerline Z height (y=-1.62 to y=-0.82)."""
    return eval_curve_1d(REAR_GLASS_CENTER_PTS, y)


def deck_z(y: float) -> float:
    """Rear deck / ducktail centerline Z height (y=-2.02 to y=-1.62)."""
    return eval_curve_1d(DECK_CENTER_PTS, y)


def fender_crest_z(y: float) -> float:
    """Outer front fender / waist / rear haunch crest Z height along the full car."""
    return eval_curve_1d(FENDER_CREST_PTS, y)


def underbody_z(y: float) -> float:
    """Lower rocker / splitter / underbody chassis Z height."""
    return eval_curve_1d(UNDERBODY_Z_PTS, y)


def planform_half_width(y: float) -> float:
    """Maximum body outer half-width at Y (excluding mirrors)."""
    return eval_curve_1d(PLANFORM_WIDTH_PTS, y)


def rocker_half_width(y: float) -> float:
    """Lower rocker/sill half-width at Y."""
    return eval_curve_1d(ROCKER_WIDTH_PTS, y)


def roof_half_width(y: float) -> float:
    """Greenhouse roof / pillar outer half-width at Y."""
    return eval_curve_1d(ROOF_WIDTH_PTS, y)


def beltline_xyz(t: float) -> tuple[float, float, float]:
    """Point (+X side) along beltline shoulder for t in [0, 1] (front A-pillar -> rear ducktail)."""
    p = eval_spline(BELTLINE_CTRL_PTS, t, closed=False)
    return (p[0], p[1], p[2])


def rocker_xyz(t: float) -> tuple[float, float, float]:
    """Point (+X side) along lower rocker edge for t in [0, 1] (front arch -> rear arch)."""
    p = eval_spline(ROCKER_CTRL_PTS, t, closed=False)
    return (p[0], p[1], p[2])


def half_width_at(y: float, z: float) -> float:
    """Approximate sculpted body outer half-width (+X) at canonical (y, z).

    Models the full coupe section: tucked lower rocker -> wide muscular fender/haunch bulge ->
    gentle waist/door scallop -> greenhouse tumblehome taper to roof edge.
    """
    y_c = _clamp(y, Y_REAR, Y_FRONT)
    z_bot = underbody_z(y_c)
    z_top = center_z_top(y_c)
    z_fend = fender_crest_z(y_c)
    if z <= z_bot:
        return max(0.0, rocker_half_width(y_c) - 0.04)
    if z >= max(z_top, z_fend) + 0.005:
        return 0.0

    hw_max = planform_half_width(y_c)
    hw_rock = rocker_half_width(y_c)
    z_shld = min(z_fend - 0.06, 0.78)
    z_mid = 0.50 * (z_bot + max(z_bot + 0.25, z_shld))

    # Below shoulder: smooth rocker-to-fender swell
    if z <= z_shld:
        u = _clamp((z - z_bot) / max(0.08, z_shld - z_bot), 0.0, 1.0)
        # Belly curve (peaks around 60% height, matching sculptural coupe flank)
        bulge = math.sin(u * math.pi * 0.62)
        hw = hw_rock + (hw_max - hw_rock) * (0.25 * u + 0.75 * bulge)
        # Mild sculpted mid-door diagonal waist scallop between y=-0.52 and y=+0.70
        if -0.56 < y_c < 0.72:
            door_env = _smoothstep(-0.56, -0.35, y_c) * (1.0 - _smoothstep(0.45, 0.72, y_c))
            scallop_z_center = 0.50 - 0.14 * _clamp((y_c + 0.45) / 1.10, 0.0, 1.0)
            dz = (z - scallop_z_center) / 0.16
            inward = 0.052 * door_env * math.exp(-dz * dz)
            hw -= inward
        return max(0.0, hw)

    # Above shoulder (greenhouse tumblehome or front fender crown roll-off)
    if -1.62 <= y_c <= 0.97:
        hw_roof = roof_half_width(y_c)
        z_belt = eval_curve_1d(
            [(p[1], p[2]) for p in sorted(BELTLINE_CTRL_PTS, key=lambda q: q[1])],
            y_c,
        )
        if z <= z_belt:
            u = _clamp((z - z_shld) / max(0.06, z_belt - z_shld), 0.0, 1.0)
            return hw_max * (1.0 - 0.14 * (u * u))
        u_gh = _clamp((z - z_belt) / max(0.06, z_top - z_belt), 0.0, 1.0)
        # Smooth inward tumblehome curving over roof rail
        hw_base = hw_max * 0.86
        hw = hw_base + (hw_roof - hw_base) * (u_gh ** 0.78)
        # Soft crown roll at very top edge
        if u_gh > 0.85:
            t_top = (u_gh - 0.85) / 0.15
            hw *= math.sqrt(max(0.0, 1.0 - 0.75 * t_top * t_top))
        return max(0.0, hw)

    # Nose / tail upper shoulder roll-in
    z_peak = max(z_shld + 0.04, max(z_top, z_fend))
    u = _clamp((z - z_shld) / max(0.04, z_peak - z_shld), 0.0, 1.0)
    return max(0.0, hw_max * math.sqrt(max(0.0, 1.0 - 0.72 * u * u)))


def wheel_arch_gap(y: float, z: float) -> tuple[float, str]:
    """Return (signed_radial_distance, axle_name) to nearest wheel-arch cutout edge.

    Negative values are INSIDE the wheel arch cutout opening; positive values are on body metal.
    """
    df = math.hypot(y - FRONT_AXLE_Y, z - TIRE_RADIUS_FRONT) - FRONT_ARCH_RADIUS
    dr = math.hypot(y - REAR_AXLE_Y, z - TIRE_RADIUS_REAR) - REAR_ARCH_RADIUS
    if df <= dr:
        return (df, "front")
    return (dr, "rear")


def wheel_arch_mask(y: float, z: float, margin: float = 0.0) -> bool:
    """True when canonical (y, z) lies inside the front or rear wheel-arch cutout."""
    df = math.hypot(y - FRONT_AXLE_Y, z - TIRE_RADIUS_FRONT)
    if df < (FRONT_ARCH_RADIUS + margin) and z >= -0.05:
        return True
    dr = math.hypot(y - REAR_AXLE_Y, z - TIRE_RADIUS_REAR)
    if dr < (REAR_ARCH_RADIUS + margin) and z >= -0.05:
        return True
    return False


def load_measurements() -> dict:
    """Load the raw JSON measurements archive from spec/measurements.json."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.normpath(os.path.join(here, "..", "spec", "measurements.json"))
    with open(path, "r", encoding="utf-8") as fp:
        return json.load(fp)


def summary_dict() -> dict:
    """Return a compact dictionary of core constants for logging and build_stats.json."""
    return {
        "LENGTH": LENGTH,
        "WIDTH": WIDTH,
        "HALF_WIDTH": HALF_WIDTH,
        "HEIGHT": HEIGHT,
        "ROOF_Z": ROOF_Z,
        "WHEELBASE": WHEELBASE,
        "FRONT_OVERHANG": FRONT_OVERHANG,
        "REAR_OVERHANG": REAR_OVERHANG,
        "FRONT_AXLE_Y": FRONT_AXLE_Y,
        "REAR_AXLE_Y": REAR_AXLE_Y,
        "Y_FRONT": Y_FRONT,
        "Y_REAR": Y_REAR,
        "TIRE_RADIUS": TIRE_RADIUS,
        "TIRE_RADIUS_FRONT": TIRE_RADIUS_FRONT,
        "TIRE_RADIUS_REAR": TIRE_RADIUS_REAR,
        "RIM_RADIUS": RIM_RADIUS,
        "TRACK_HALF_FRONT": TRACK_HALF_FRONT,
        "TRACK_HALF_REAR": TRACK_HALF_REAR,
        "GROUND_CLEARANCE": GROUND_CLEARANCE,
        "SPLITTER_Z": SPLITTER_Z,
    }


if __name__ == "__main__":
    # Quick standalone sanity verification (pure Python, no bpy required)
    assert abs((Y_FRONT - Y_REAR) - LENGTH) < 1e-6, "Length mismatch"
    assert abs((FRONT_AXLE_Y - REAR_AXLE_Y) - WHEELBASE) < 1e-6, "Wheelbase mismatch"
    assert abs(center_z_top(-0.100) - ROOF_Z) < 1e-3, f"Roof peak mismatch: {center_z_top(-0.100)}"
    assert wheel_arch_mask(FRONT_AXLE_Y, 0.40) is True
    assert wheel_arch_mask(0.0, 0.40) is False
    print("car_spec self-test PASSED:", summary_dict())
    print("Sample half_width_at(y=0.0, z=0.50):", round(half_width_at(0.0, 0.50), 4))
    print("Sample half_width_at(y=-1.2875, z=0.55):", round(half_width_at(-1.2875, 0.55), 4))
    print("Sample half_width_at(y=1.2875, z=0.55):", round(half_width_at(1.2875, 0.55), 4))
    print("Sample half_width_at(y=2.20, z=0.35):", round(half_width_at(2.20, 0.35), 4))
    print("Sample beltline(0.5):", tuple(round(v, 4) for v in beltline_xyz(0.5)))
    print("Sample rocker(0.5):", tuple(round(v, 4) for v in rocker_xyz(0.5)))
