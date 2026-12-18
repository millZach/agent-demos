"""Visible interior cabin & mid-engine bay detail for the crimson mid-engine coupe.

Canonical coordinates (meters):
    +X = Right (passenger), -X = Left (driver, LHD)
    +Y = Forward (nose),    -Y = Rear (tail),  Y = 0.0 wheelbase midpoint
    +Z = Up,                 Z = 0.0 studio floor

Blender 5.2.1 LTS compatible: NO `mesh.use_auto_smooth`. Uses smooth polygon
shading + Subdivision Surface / edge creases via `src.surf_utils`.

Required interface:
    build(collection, mats, spec) -> list[bpy.types.Object]
"""

from __future__ import annotations

import math
from typing import Any, Sequence

from src import surf_utils


# ---------------------------------------------------------------------------
# Small pure-Python math helpers
# ---------------------------------------------------------------------------
def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(
    a: Sequence[float],
    b: Sequence[float],
    t: float,
) -> tuple[float, float, float]:
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _beltline_curve_sorted(spec: Any) -> list[tuple[float, float]]:
    return sorted(((p[1], p[2]) for p in spec.BELTLINE_CTRL_PTS), key=lambda q: q[0])


def _beltline_x_sorted(spec: Any) -> list[tuple[float, float]]:
    return sorted(((p[1], p[0]) for p in spec.BELTLINE_CTRL_PTS), key=lambda q: q[0])


def _roof_edge_x_sorted(spec: Any) -> list[tuple[float, float]]:
    return sorted(((p[1], p[0]) for p in spec.ROOF_EDGE_PTS), key=lambda q: q[0])


def _roof_edge_z_sorted(spec: Any) -> list[tuple[float, float]]:
    return sorted(((p[1], p[2]) for p in spec.ROOF_EDGE_PTS), key=lambda q: q[0])


def _side_win_lower_x_z(spec: Any, y: float) -> tuple[float, float]:
    pts = sorted(spec.SIDE_WINDOW_LOWER_PTS, key=lambda p: p[1])
    xs = [(p[1], p[0]) for p in pts]
    zs = [(p[1], p[2]) for p in pts]
    return (spec.eval_curve_1d(xs, y), spec.eval_curve_1d(zs, y))


def _side_win_upper_x_z(spec: Any, y: float) -> tuple[float, float]:
    pts = sorted(spec.SIDE_WINDOW_UPPER_PTS, key=lambda p: p[1])
    xs = [(p[1], p[0]) for p in pts]
    zs = [(p[1], p[2]) for p in pts]
    return (spec.eval_curve_1d(xs, y), spec.eval_curve_1d(zs, y))


def _make_box_loft(
    name: str,
    center: Sequence[float],
    size: Sequence[float],
    mat: Any,
    collection: Any,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    rot_z_deg: float = 0.0,
    subsurf: int = 1,
    mirror_x: bool = False,
    taper_top_x: float = 1.0,
    taper_top_y: float = 1.0,
    creases: float = 0.72,
) -> Any:
    """Create a smooth rounded quad box via loft_sections with optional taper/rotation."""
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    rx = math.radians(rot_x_deg)
    ry = math.radians(rot_y_deg)
    rz = math.radians(rot_z_deg)
    cxr, sxr = math.cos(rx), math.sin(rx)
    cyr, syr = math.cos(ry), math.sin(ry)
    czr, szr = math.cos(rz), math.sin(rz)

    def _xform(x: float, y: float, z: float) -> tuple[float, float, float]:
        # Rotate X -> Y -> Z then translate
        y1 = y * cxr - z * sxr
        z1 = y * sxr + z * cxr
        x2 = x * cyr + z1 * syr
        z2 = -x * syr + z1 * cyr
        x3 = x2 * czr - y1 * szr
        y3 = x2 * szr + y1 * czr
        return (center[0] + x3, center[1] + y3, center[2] + z2)

    sections = []
    for k, zf in enumerate((-1.0, -0.35, 0.35, 1.0)):
        tf = 0.5 * (zf + 1.0)
        sx = _lerp(1.0, taper_top_x, tf)
        sy = _lerp(1.0, taper_top_y, tf)
        z = zf * hz
        # 8-point chamfered loop gives cleaner Subsurf rounding than 4-point box
        w = hx * sx
        d = hy * sy
        cw = w * 0.78
        cd = d * 0.78
        ring = [
            _xform(-cw, -d, z),
            _xform(cw, -d, z),
            _xform(w, -cd, z),
            _xform(w, cd, z),
            _xform(cw, d, z),
            _xform(-cw, d, z),
            _xform(-w, cd, z),
            _xform(-w, -cd, z),
        ]
        sections.append(ring)

    cr = [("u", 0, creases), ("u", 3, creases)] if creases > 0.0 else None
    return surf_utils.loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=False,
        closed_v=True,
        subsurf=subsurf,
        creases=cr,
        mirror_x=mirror_x,
        collection=collection,
        cap_ends=True,
    )


def _rot_pt_around(
    pt: Sequence[float],
    pivot: Sequence[float],
    rot_x_deg: float,
) -> tuple[float, float, float]:
    rad = math.radians(rot_x_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    dx = pt[0] - pivot[0]
    dy = pt[1] - pivot[1]
    dz = pt[2] - pivot[2]
    return (pivot[0] + dx, pivot[1] + dy * ca - dz * sa, pivot[2] + dy * sa + dz * ca)


# ---------------------------------------------------------------------------
# 1. Sealed Cabin Tub, Firewall, Door Cards, Pillar Liners, Headliner & Bulkhead
# ---------------------------------------------------------------------------
def _build_cabin_enclosure(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_leather = mats["interior_leather_dark"]
    mat_matte = mats["grille_matte_black"]
    mat_silver = mats["interior_trim_silver"]

    # Half-tub lofted across Y (X >= 0 mirrored across X=0).
    # Outer edge tucked comfortably inside rocker/beltline and front/rear wheel arches.
    tub_y_stations = [
        (-0.74, 0.56, 0.23, 0.50, 0.58),
        (-0.62, 0.65, 0.215, 0.42, 0.68),
        (-0.42, 0.70, 0.205, 0.34, 0.72),
        (-0.15, 0.72, 0.205, 0.33, 0.73),
        (0.20, 0.72, 0.205, 0.33, 0.73),
        (0.50, 0.70, 0.205, 0.36, 0.71),
        (0.72, 0.66, 0.220, 0.46, 0.66),
        (0.86, 0.61, 0.245, 0.58, 0.60),
    ]
    tub_sections = []
    for y, x_sill, z_fl, z_wall, x_top in tub_y_stations:
        # Center floor -> footwell edge -> inner rocker step -> upper inner sill wall
        sec = [
            (0.0, y, z_fl + 0.015),
            (0.14, y, z_fl),
            (x_sill * 0.68, y, z_fl),
            (x_sill * 0.90, y, z_fl + 0.035),
            (x_sill, y, z_fl + 0.105),
            (x_top, y, z_wall),
        ]
        tub_sections.append(sec)
    objs.append(
        surf_utils.loft_sections(
            "int_floor_tub",
            tub_sections,
            mat=mat_leather,
            subsurf=1,
            creases=[("v", 2, 0.45), ("v", 5, 0.6)],
            mirror_x=True,
            collection=collection,
            solidify=0.020,
        )
    )

    # Front firewall sealing cabin ahead of dash (prevents wheel-well / nose light leak)
    fw_sections = []
    for z in (0.20, 0.42, 0.64, 0.815, 0.860):
        hw = 0.61 if z < 0.76 else 0.66
        y_fw = 0.855 - 0.04 * max(0.0, (z - 0.60) / 0.26)
        fw_sections.append([
            (0.0, y_fw, z),
            (hw * 0.45, y_fw - 0.015, z),
            (hw * 0.85, y_fw - 0.038, z),
            (hw, y_fw - 0.055, z),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_firewall_front",
            fw_sections,
            mat=mat_matte,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            solidify=0.025,
        )
    )

    # Sculpted inner door cards (tucked ~30 mm inside beltline and ~25 mm below side glass lower edge)
    door_ys = [-0.60, -0.40, -0.16, 0.10, 0.36, 0.58, 0.76]
    door_sections = []
    for y in door_ys:
        wx, wz = _side_win_lower_x_z(spec, y)
        # Keep top roll strictly below lower glass edge and inboard of outer skin
        x_top = wx - 0.038
        z_top = wz - 0.022
        x_mid = x_top - 0.028
        z_mid = _lerp(0.32, z_top, 0.56)
        x_arm = x_top - 0.088
        z_arm = _lerp(0.32, z_top, 0.42)
        x_bot = min(0.71, x_top - 0.045)
        z_bot = 0.255
        # Soft sweep near ends so door card merges smoothly into dash/bulkhead
        end_taper = _smoothstep(-0.62, -0.42, y) * (1.0 - _smoothstep(0.55, 0.78, y))
        arm_in = 0.068 * end_taper
        door_sections.append([
            (x_bot, y, z_bot),
            (x_mid - arm_in * 0.35, y, z_bot + 0.16),
            (x_arm + (0.068 - arm_in), y, z_arm),
            (x_mid - arm_in * 0.42, y, z_mid),
            (x_top - 0.012, y, z_top - 0.045),
            (x_top + 0.008, y, z_top),
            (x_top + 0.026, y, z_top - 0.012),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_door_cards",
            door_sections,
            mat=mat_leather,
            subsurf=1,
            creases=[("v", 2, 0.45), ("v", 5, 0.55)],
            mirror_x=True,
            collection=collection,
        )
    )

    # Subtle satin silver door trim accent spears along door cards
    spear_pts = []
    for y in (-0.34, -0.14, 0.12, 0.36, 0.54):
        wx, wz = _side_win_lower_x_z(spec, y)
        spear_pts.append((wx - 0.078, y, wz - 0.155 + 0.015 * ((y + 0.1) * 0.5)))
    objs.append(
        surf_utils.make_tube_along_path(
            "int_door_trim_spears",
            surf_utils.spline_resample(spear_pts, 14),
            radius=0.007,
            segments=8,
            mat=mat_silver,
            mirror_x=True,
            collection=collection,
            subsurf=1,
        )
    )

    # Dark curved roof headliner tucked cleanly ~28-32 mm below exterior roof dome
    rx_curve = _roof_edge_x_sorted(spec)
    rz_curve = _roof_edge_z_sorted(spec)
    hl_ys = [-0.79, -0.62, -0.40, -0.16, 0.10, 0.30, 0.45]
    hl_sections = []
    for y in hl_ys:
        zc = spec.roof_z(y) - 0.032 if y <= 0.44 else spec.windshield_z(y) - 0.034
        xe = spec.eval_curve_1d(rx_curve, y) - 0.030
        ze = spec.eval_curve_1d(rz_curve, y) - 0.034
        if y > 0.42:
            # Slight downward header bevel meeting windshield upper frit
            zc -= 0.008
            ze -= 0.008
        # Build 6-point cross-section from X=0 out to side roof rail
        sec = []
        for s in range(6):
            u = s / 5.0
            x = xe * u
            # Smooth arch matching roof crown
            z = zc + (ze - zc) * (u * u * 0.90 + 0.10 * u)
            sec.append((x, y, z))
        hl_sections.append(sec)
    objs.append(
        surf_utils.loft_sections(
            "int_headliner",
            hl_sections,
            mat=mat_matte,
            subsurf=1,
            creases=[("u", 0, 0.55), ("u", 6, 0.55)],
            mirror_x=True,
            collection=collection,
            solidify=0.014,
        )
    )

    # Inner A-pillar trim (tucked inside side window front/upper frame)
    a_pts = [
        (0.708, 0.775, 0.880),
        (0.640, 0.650, 0.960),
        (0.578, 0.525, 1.035),
        (0.506, 0.400, 1.095),
        (0.458, 0.340, 1.132),
    ]
    a_sections = []
    for px, py, pz in surf_utils.spline_resample(a_pts, 9):
        a_sections.append([
            (px - 0.016, py - 0.022, pz - 0.014),
            (px + 0.014, py - 0.006, pz + 0.008),
            (px + 0.006, py + 0.026, pz + 0.014),
            (px - 0.020, py + 0.008, pz - 0.008),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_pillar_a_trim",
            a_sections,
            mat=mat_matte,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Inner B-pillar trim (aligned strictly behind exterior B-pillar line)
    bt = spec.B_PILLAR_TOP_POS
    bb = spec.B_PILLAR_BOT_POS
    b_sections = []
    for i in range(6):
        t = i / 5.0
        px = _lerp(bb[0], bt[0], t) - 0.030
        py = _lerp(bb[1], bt[1], t)
        pz = _lerp(bb[2], bt[2], t)
        hw_y = _lerp(0.030, 0.024, t)
        b_sections.append([
            (px - 0.018, py - hw_y, pz),
            (px + 0.012, py - hw_y, pz),
            (px + 0.012, py + hw_y, pz),
            (px - 0.018, py + hw_y, pz),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_pillar_b_trim",
            b_sections,
            mat=mat_matte,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Inner C-pillar sail liners behind rear quarter window tip (y=-0.62 to -0.82)
    c_sections = []
    for i, t in enumerate((0.0, 0.35, 0.70, 1.0)):
        y_f = _lerp(-0.62, -0.78, t)
        y_b = _lerp(-0.80, -0.86, t)
        z = _lerp(0.905, 1.125, t)
        x_out = _lerp(0.680, 0.410, t)
        x_in = _lerp(0.455, 0.365, t)
        c_sections.append([
            (x_in, y_f, z),
            (x_out, y_f, z),
            (x_out - 0.025, y_b, z),
            (x_in - 0.015, y_b, z),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_pillar_c_trim",
            c_sections,
            mat=mat_matte,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Lower Rear Cabin Bulkhead wall (solid below Z=0.964 so daylight pass-through
    # window reads as a sleek horizontal trapezoid tightly framed around headrests & mirror!)
    bh_sections = []
    for z, y_c, hw_out in (
        (0.215, -0.60, 0.65),
        (0.420, -0.64, 0.69),
        (0.640, -0.68, 0.70),
        (0.840, -0.72, 0.68),
        (0.964, -0.748, 0.625),
    ):
        bh_sections.append([
            (0.0, y_c, z),
            (hw_out * 0.35, y_c, z),
            (hw_out * 0.68, y_c + 0.018, z),
            (hw_out, y_c + 0.048, z),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_bulkhead_rear_lower",
            bh_sections,
            mat=mat_leather,
            subsurf=1,
            creases=[("u", 4, 0.65)],
            mirror_x=True,
            collection=collection,
            solidify=0.030,
        )
    )

    # Rear bulkhead upper side cheeks framing the OPEN horizontal-trapezoid pass-through window
    # (Aperture spans |X| <= 0.455 at Z=0.960 tapering to |X| <= 0.402 at Z=1.124)
    cheek_sections = []
    for z, x_in, x_out, y_c in (
        (0.960, 0.455, 0.630, -0.748),
        (1.016, 0.440, 0.568, -0.766),
        (1.072, 0.422, 0.495, -0.785),
        (1.124, 0.400, 0.422, -0.802),
    ):
        cheek_sections.append([
            (x_in, y_c - 0.012, z),
            (x_out, y_c + 0.015, z),
            (x_out, y_c - 0.025, z),
            (x_in, y_c - 0.038, z),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_bulkhead_rear_cheeks",
            cheek_sections,
            mat=mat_matte,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Thin dark perimeter bezel around the open rear cabin pass-through window
    bezel_pts = [
        (0.0, -0.750, 0.964),
        (0.24, -0.750, 0.964),
        (0.450, -0.748, 0.968),
        (0.432, -0.769, 1.040),
        (0.398, -0.794, 1.116),
        (0.20, -0.798, 1.122),
        (0.0, -0.798, 1.124),
    ]
    objs.append(
        surf_utils.make_tube_along_path(
            "int_rear_window_bezel",
            surf_utils.spline_resample(bezel_pts, 18),
            radius=0.012,
            segments=8,
            mat=mat_matte,
            mirror_x=True,
            collection=collection,
            subsurf=1,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# 2. LHD Sculpted Dashboard, Driver Instrument Binnacle & Center Console
# ---------------------------------------------------------------------------
def _build_dashboard_and_console(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_leather = mats["interior_leather_dark"]
    mat_silver = mats["interior_trim_silver"]
    mat_matte = mats["grille_matte_black"]
    mat_gloss = mats["roof_gloss_black"]

    steer_x = float(spec.BBOXES["interior_cabin"]["steering_side_x"])  # -0.335 (LHD)

    # Continuous full-width asymmetric LHD dashboard pad (NO mirror_x so left binnacle is unique!)
    xs = [
        -0.69, -0.62, -0.54, -0.45, -0.39, -0.335, -0.28, -0.22,
        -0.14, -0.05, 0.05, 0.16, 0.28, 0.40, 0.52, 0.61, 0.69,
    ]

    # Cross-section stations along Y: front cowl lip -> mid deck -> brow ridge -> lower fascia
    v_fracs = [
        (0.865, 0.808),   # 0: front base tucked below windshield cowl
        (0.770, 0.848),   # 1: forward upper deck (+10mm)
        (0.665, 0.870),   # 2: peak deck crest (+12mm)
        (0.575, 0.860),   # 3: brow crest facing cabin (+12mm)
        (0.520, 0.785),   # 4: upper vertical instrument face
        (0.555, 0.680),   # 5: lower vertical fascia
        (0.660, 0.588),   # 6: under-dash knee roll
    ]
    dash_sections = []
    for x in xs:
        ax = abs(x)
        # Planform wrap rearward into outer door cards
        wrap_y = -0.058 * (ax / 0.69) ** 2.1
        # Gentle crown higher at center & lower slightly toward passenger corners
        crown_z = -0.015 * (ax / 0.69) ** 2.2
        # Broad smooth rounded driver instrument binnacle arch centered at steer_x (-0.335)
        dist_b = (x - steer_x) / 0.235
        binn_env = math.exp(-dist_b * dist_b * 1.15) if abs(dist_b) < 2.2 else 0.0

        # Ensure cowl lip always sits comfortably below windshield glass
        sec = []
        for idx, (y0, z0) in enumerate(v_fracs):
            y = y0 + wrap_y
            z = z0 + crown_z
            if idx == 1:
                z += 0.044 * binn_env
            elif idx == 2:
                z += 0.072 * binn_env
                y -= 0.022 * binn_env
            elif idx == 3:
                z += 0.068 * binn_env
                y -= 0.050 * binn_env
            elif idx == 4:
                # Deep recessed gauge face pocket right beneath binnacle brow
                y += 0.068 * binn_env
                z += 0.024 * binn_env
            elif idx == 5:
                y += 0.025 * binn_env
            sec.append((x, y, z))
        dash_sections.append(sec)

    objs.append(
        surf_utils.loft_sections(
            "int_dashboard_upper",
            dash_sections,
            mat=mat_leather,
            subsurf=2,
            creases=[("v", 3, 0.42), ("v", 6, 0.50)],
            mirror_x=False,
            collection=collection,
            solidify=0.018,
        )
    )

    # Recessed digital instrument cluster bezel & dark TFT glass inside raised LHD binnacle
    objs.append(
        _make_box_loft(
            "int_cluster_backing",
            center=(steer_x, 0.592, 0.826),
            size=(0.255, 0.026, 0.095),
            mat=mat_matte,
            collection=collection,
            rot_x_deg=-14.0,
            subsurf=1,
            taper_top_x=0.86,
        )
    )
    objs.append(
        _make_box_loft(
            "int_cluster_screen",
            center=(steer_x, 0.580, 0.826),
            size=(0.228, 0.012, 0.076),
            mat=mat_gloss,
            collection=collection,
            rot_x_deg=-14.0,
            subsurf=1,
            taper_top_x=0.88,
        )
    )
    objs.append(
        _make_box_loft(
            "int_cluster_trim_lip",
            center=(steer_x, 0.575, 0.786),
            size=(0.236, 0.010, 0.008),
            mat=mat_silver,
            collection=collection,
            rot_x_deg=-14.0,
            subsurf=1,
        )
    )

    # Horizontal dash brushed satin-silver blade accent (spans across mid fascia)
    blade_pts = []
    for x in (-0.61, -0.50, -0.18, 0.0, 0.24, 0.48, 0.61):
        ax = abs(x)
        wy = -0.056 * (ax / 0.69) ** 2.1
        # Dip around center infotainment and driver pod
        if abs(x - steer_x) < 0.14:
            continue
        blade_pts.append((x, 0.532 + wy, 0.718 - 0.012 * (ax / 0.69) ** 2))
    # Split cleanly into passenger blade and driver outer vent blade
    pass_pts = [p for p in blade_pts if p[0] > -0.20]
    driv_pts = [p for p in blade_pts if p[0] < -0.46]
    objs.append(
        surf_utils.make_tube_along_path(
            "int_dash_trim_pass",
            surf_utils.spline_resample(pass_pts, 14),
            radius=0.0065,
            segments=8,
            mat=mat_silver,
            collection=collection,
            subsurf=1,
        )
    )
    objs.append(
        surf_utils.make_tube_along_path(
            "int_dash_trim_driv",
            driv_pts,
            radius=0.0065,
            segments=8,
            mat=mat_silver,
            collection=collection,
            subsurf=1,
        )
    )

    # Subtle floating center infotainment bezel + gloss-black glass screen
    objs.append(
        _make_box_loft(
            "int_center_display_bezel",
            center=(0.0, 0.538, 0.785),
            size=(0.228, 0.022, 0.132),
            mat=mat_silver,
            collection=collection,
            rot_x_deg=-16.0,
            subsurf=1,
        )
    )
    objs.append(
        _make_box_loft(
            "int_center_display_screen",
            center=(0.0, 0.526, 0.786),
            size=(0.214, 0.010, 0.118),
            mat=mat_gloss,
            collection=collection,
            rot_x_deg=-16.0,
            subsurf=1,
        )
    )

    # Central console tunnel spanning rear bulkhead -> lower dashboard waterfall
    con_stations = [
        (-0.58, 0.094, 0.545, 0.220),
        (-0.32, 0.090, 0.560, 0.220),
        (-0.05, 0.086, 0.558, 0.220),
        (0.20, 0.086, 0.575, 0.220),
        (0.42, 0.104, 0.620, 0.220),
        (0.56, 0.118, 0.700, 0.235),
        (0.68, 0.124, 0.695, 0.250),
    ]
    con_sections = []
    for y, hw, z_top, z_bot in con_stations:
        con_sections.append([
            (0.0, y, z_top),
            (hw * 0.78, y, z_top - 0.008),
            (hw, y, z_top - 0.055),
            (hw * 1.18, y, z_bot + 0.090),
            (hw * 1.32, y, z_bot),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_center_console",
            con_sections,
            mat=mat_leather,
            subsurf=1,
            creases=[("v", 1, 0.45), ("v", 4, 0.5)],
            mirror_x=True,
            collection=collection,
            solidify=0.014,
        )
    )

    # Satin silver side console rails
    rail_pts = [(-0.078, -0.05, 0.564), (-0.078, 0.20, 0.580), (-0.090, 0.42, 0.625), (-0.100, 0.54, 0.690)]
    objs.append(
        surf_utils.make_tube_along_path(
            "int_console_silver_rails",
            surf_utils.spline_resample(rail_pts, 12),
            radius=0.0055,
            segments=8,
            mat=mat_silver,
            mirror_x=True,
            collection=collection,
            subsurf=1,
        )
    )

    # Compact gear shifter stalk & metallic knob on center tunnel
    objs.append(
        surf_utils.make_tube_along_path(
            "int_shifter_stalk",
            [(0.0, 0.24, 0.565), (0.0, 0.228, 0.665)],
            radius=[0.013, 0.008],
            segments=12,
            mat=mat_matte,
            collection=collection,
            subsurf=1,
        )
    )
    objs.append(
        _make_box_loft(
            "int_shifter_knob",
            center=(0.0, 0.225, 0.680),
            size=(0.042, 0.046, 0.044),
            mat=mat_silver,
            collection=collection,
            subsurf=2,
            taper_top_x=0.82,
            taper_top_y=0.82,
            creases=0.0,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# 3. Sport Steering Wheel (LEFT / -X side!)
# ---------------------------------------------------------------------------
def _build_steering_wheel(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_leather = mats["interior_leather_dark"]
    mat_silver = mats["interior_trim_silver"]
    mat_matte = mats["grille_matte_black"]

    steer_x = float(spec.BBOXES["interior_cabin"]["steering_side_x"])  # -0.335
    # Center raised +18mm & -15mm back so top rim & 12-o'clock marker clearly peek above binnacle
    # in view1_front, hero_3q_front, view2_side & view4_3q_rear!
    center = (steer_x, 0.440, 0.813)
    tilt_deg = 21.0   # tilts top of rim forward (+Y), wheel faces driver (-Y, +Z)
    rad_main = 0.172  # 344 mm outer grip centerline diameter

    def _wheel_pt(ang: float, r_x: float, r_z: float, y_off: float = 0.0) -> tuple[float, float, float]:
        # Local rim lies in XZ plane centered at origin; normal is -Y before tilt
        lx = math.cos(ang) * r_x
        lz = math.sin(ang) * r_z
        p = (center[0] + lx, center[1] + y_off, center[2] + lz)
        return _rot_pt_around(p, center, -tilt_deg)

    # Rim path: circular with subtle D-shape flat bottom + ergonomic thumb swells at 10/2
    n_rim = 64
    rim_pts = []
    rim_radii = []
    for i in range(n_rim):
        ang = (2.0 * math.pi * i) / n_rim
        sz = math.sin(ang)
        rx = rad_main
        rz = rad_main
        # Subtle flat bottom around 6 o'clock (ang = 3*pi/2 -> sz < -0.78)
        if sz < -0.72:
            flat = (-0.72 - sz) / 0.28
            rz = rad_main * (1.0 - 0.095 * flat * flat)
        # Subtle oval top slightly wider feel
        rim_pts.append(_wheel_pt(ang, rx, rz, 0.0))
        # Chunky contoured sport rim with thumb bumps near 2 o'clock (0.48 rad) & 10 o'clock (pi-0.48)
        bump_r = math.exp(-((ang - 0.48) / 0.24) ** 2)
        bump_l = math.exp(-((ang - (math.pi - 0.48)) / 0.24) ** 2)
        rim_radii.append(0.0195 + 0.0035 * (bump_r + bump_l))

    objs.append(
        surf_utils.make_tube_along_path(
            "int_steering_rim",
            rim_pts,
            radius=rim_radii,
            segments=16,
            mat=mat_leather,
            closed=True,
            collection=collection,
            subsurf=1,
        )
    )

    # Iconic 12-o'clock thin brushed-silver center marker stripe (clearly seen in ref_view1_front.jpg!)
    stripe_pts = []
    for k in range(9):
        ang = math.pi * 0.5 + ((k - 4) / 4.0) * 0.058
        stripe_pts.append(_wheel_pt(ang, rad_main, rad_main, 0.0))
    objs.append(
        surf_utils.make_tube_along_path(
            "int_steering_12oclock_marker",
            stripe_pts,
            radius=0.0212,
            segments=16,
            mat=mat_silver,
            closed=False,
            cap_ends=False,
            collection=collection,
            subsurf=1,
        )
    )

    # Central circular airbag boss + brushed silver trim ring (unbranded)
    boss_pts = [
        _rot_pt_around((center[0], center[1] + 0.042, center[2]), center, -tilt_deg),
        _rot_pt_around((center[0], center[1] + 0.010, center[2]), center, -tilt_deg),
        _rot_pt_around((center[0], center[1] - 0.024, center[2]), center, -tilt_deg),
        _rot_pt_around((center[0], center[1] - 0.036, center[2]), center, -tilt_deg),
    ]
    objs.append(
        surf_utils.make_tube_along_path(
            "int_steering_boss",
            boss_pts,
            radius=[0.044, 0.068, 0.062, 0.042],
            segments=24,
            mat=mat_leather,
            cap_ends=True,
            collection=collection,
            subsurf=1,
        )
    )

    ring_pts = [_wheel_pt((2.0 * math.pi * k) / 28, 0.046, 0.046, -0.033) for k in range(28)]
    objs.append(
        surf_utils.make_tube_along_path(
            "int_steering_boss_ring",
            ring_pts,
            radius=0.0042,
            segments=8,
            mat=mat_silver,
            closed=True,
            collection=collection,
            subsurf=0,
        )
    )

    # 3 sculpted spokes (left 9 o'clock, right 3 o'clock, split/tapered bottom 6 o'clock)
    spoke_specs = [
        ("L", math.pi, 0.056, rad_main - 0.008, 0.020),
        ("R", 0.0, 0.056, rad_main - 0.008, 0.020),
        ("B", math.pi * 1.5, 0.052, rad_main * 0.905 - 0.006, 0.019),
    ]
    for tag, ang, r0, r1, r_base in spoke_specs:
        p0 = _wheel_pt(ang, r0, r0, 0.004)
        pm = _wheel_pt(ang, _lerp(r0, r1, 0.55), _lerp(r0, r1, 0.55), 0.006)
        p1 = _wheel_pt(ang, r1, r1, 0.001)
        objs.append(
            surf_utils.make_tube_along_path(
                f"int_steering_spoke_{tag}",
                [p0, pm, p1],
                radius=[r_base, r_base * 0.85, r_base * 0.68],
                segments=10,
                mat=mat_leather,
                collection=collection,
                subsurf=1,
                scale_y=0.55,
            )
        )
        # Subtle satin silver inlay along each spoke face
        s0 = _wheel_pt(ang, r0 + 0.012, r0 + 0.012, -0.008)
        s1 = _wheel_pt(ang, r1 - 0.010, r1 - 0.010, -0.008)
        objs.append(
            surf_utils.make_tube_along_path(
                f"int_steering_spoke_trim_{tag}",
                [s0, s1],
                radius=[0.0085, 0.006],
                segments=8,
                mat=mat_silver,
                collection=collection,
                subsurf=0,
                scale_y=0.45,
            )
        )

    # Shift paddles tucked behind 9 & 3 spokes
    for tag, side in (("L", -1.0), ("R", 1.0)):
        px = center[0] + side * 0.108
        objs.append(
            _make_box_loft(
                f"int_steering_paddle_{tag}",
                center=_rot_pt_around((px, center[1] + 0.036, center[2] + 0.016), center, -tilt_deg),
                size=(0.022, 0.008, 0.092),
                mat=mat_silver,
                collection=collection,
                rot_x_deg=-tilt_deg,
                subsurf=1,
                taper_top_x=0.80,
            )
        )

    # Tapered steering column shroud into dashboard binnacle
    col_start = _rot_pt_around((center[0], center[1] + 0.045, center[2]), center, -tilt_deg)
    col_end = _rot_pt_around((center[0], center[1] + 0.235, center[2]), center, -tilt_deg)
    objs.append(
        surf_utils.make_tube_along_path(
            "int_steering_column",
            [col_start, col_end],
            radius=[0.056, 0.072],
            segments=16,
            mat=mat_matte,
            collection=collection,
            subsurf=1,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# 4. Twin Sculpted Sport Bucket Seats
# ---------------------------------------------------------------------------
def _build_bucket_seats(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_leather = mats["interior_leather_dark"]
    mat_carbon = mats["carbon_satin"]
    mat_matte = mats["grille_matte_black"]

    # Nudged ~25mm closer inward (0.305 -> 0.280) so both tapered headrests tightly bracket
    # the rear-view mirror inside view1_front & view3_rear! Slimmed lower bolsters clear console cleanly.
    seat_x = 0.280

    recline_rad = math.radians(14.0)
    hip_y = -0.075
    hip_z = 0.330

    profile_rows = [
        # (s_along_back, half_w, back_thick, front_center, bolster_fwd, bolster_w_frac)
        (0.00, 0.186, 0.060, 0.045, 0.070, 0.72),
        (0.14, 0.186, 0.062, 0.040, 0.092, 0.70),
        (0.30, 0.184, 0.060, 0.036, 0.088, 0.68),
        (0.46, 0.204, 0.058, 0.034, 0.082, 0.66),
        (0.58, 0.202, 0.056, 0.034, 0.068, 0.64),
        (0.66, 0.136, 0.052, 0.038, 0.036, 0.62),  # shoulder -> neck taper
        (0.72, 0.100, 0.048, 0.046, 0.018, 0.58),  # headrest base
        (0.77, 0.094, 0.044, 0.044, 0.014, 0.54),  # headrest mid
        (0.805, 0.082, 0.036, 0.036, 0.008, 0.50), # headrest top crown (scaled to Z=1.132 m)
    ]

    # Scale s so headrest top lands cleanly at Z = 1.132 m (~69 mm below R2 headliner!)
    s_scale = (1.132 - hip_z) / (0.805 * math.cos(recline_rad))

    def _back_pt(lx: float, ly_fwd: float, s_raw: float) -> tuple[float, float, float]:
        s = s_raw * s_scale
        # Backrest reclines toward -Y as s grows
        cy = hip_y - s * math.sin(recline_rad)
        cz = hip_z + s * math.cos(recline_rad)
        # ly_fwd points forward/slightly up perpendicular to backrest
        return (
            seat_x + lx,
            cy + ly_fwd * math.cos(recline_rad),
            cz + ly_fwd * math.sin(recline_rad),
        )

    back_sections = []
    for s_raw, hw, bt, fc, bf, bwf in profile_rows:
        # 12-point closed cross-section: flat/curved carbon-feel back, sculpted cupped front bolsters
        ring = [
            _back_pt(-hw * 0.45, -bt, s_raw),
            _back_pt(0.0, -bt * 1.06, s_raw),
            _back_pt(hw * 0.45, -bt, s_raw),
            _back_pt(hw * 0.88, -bt * 0.62, s_raw),
            _back_pt(hw, 0.0, s_raw),
            _back_pt(hw * 0.94, bf * 0.86, s_raw),
            _back_pt(hw * bwf, fc + bf, s_raw),       # right bolster crest
            _back_pt(hw * 0.36, fc, s_raw),           # right cushion crease
            _back_pt(0.0, fc - 0.006, s_raw),         # center spine channel
            _back_pt(-hw * 0.36, fc, s_raw),          # left cushion crease
            _back_pt(-hw * bwf, fc + bf, s_raw),      # left bolster crest
            _back_pt(-hw * 0.94, bf * 0.86, s_raw),
            _back_pt(-hw, 0.0, s_raw),
            _back_pt(-hw * 0.88, -bt * 0.62, s_raw),
        ]
        back_sections.append(ring)

    objs.append(
        surf_utils.loft_sections(
            "int_seat_backrests",
            back_sections,
            mat=mat_leather,
            closed_v=True,
            subsurf=2,
            creases=[("u", 8, 0.38)],
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Rear hard-shell satin carbon backing plate (visible from rear 3/4 angles)
    shell_sections = []
    for s_raw, hw, bt, _fc, _bf, _bwf in profile_rows[:-1]:
        w = hw * 0.88
        shell_sections.append([
            _back_pt(-w, -bt - 0.004, s_raw),
            _back_pt(-w * 0.45, -bt - 0.011, s_raw),
            _back_pt(0.0, -bt - 0.014, s_raw),
            _back_pt(w * 0.45, -bt - 0.011, s_raw),
            _back_pt(w, -bt - 0.004, s_raw),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_seat_rear_shells",
            shell_sections,
            mat=mat_carbon,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            solidify=0.008,
        )
    )

    # Sculpted bucket seat bottom cushion with raised thigh bolsters
    cush_sections = []
    for t, y, hw, z_ctr, bol_z in (
        (0.0, -0.12, 0.186, 0.295, 0.095),
        (0.35, 0.06, 0.190, 0.312, 0.105),
        (0.70, 0.22, 0.188, 0.338, 0.098),
        (1.0, 0.36, 0.178, 0.355, 0.068),
    ):
        cush_sections.append([
            (seat_x - hw, y, z_ctr - 0.055),
            (seat_x + hw, y, z_ctr - 0.055),
            (seat_x + hw * 0.96, y, z_ctr + bol_z * 0.72),
            (seat_x + hw * 0.72, y, z_ctr + bol_z),
            (seat_x + hw * 0.40, y, z_ctr),
            (seat_x, y, z_ctr - 0.008),
            (seat_x - hw * 0.40, y, z_ctr),
            (seat_x - hw * 0.72, y, z_ctr + bol_z),
            (seat_x - hw * 0.96, y, z_ctr + bol_z * 0.72),
        ])
    objs.append(
        surf_utils.loft_sections(
            "int_seat_cushions",
            cush_sections,
            mat=mat_leather,
            closed_v=True,
            subsurf=2,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Subtle dark recessed harness slot accents below headrests (matches sporty racing seats)
    for tag, side_off in (("L", -0.064), ("R", 0.064)):
        objs.append(
            _make_box_loft(
                f"int_seat_harness_trim_{tag}",
                center=_back_pt(side_off, 0.036, 0.62),
                size=(0.042, 0.020, 0.062),
                mat=mat_matte,
                collection=collection,
                rot_x_deg=14.0,
                subsurf=1,
                mirror_x=True,
                taper_top_x=0.88,
            )
        )

    return objs


# ---------------------------------------------------------------------------
# 5. Interior Rear-View Mirror (prominent in ref_view1_front & ref_view3_rear!)
# ---------------------------------------------------------------------------
def _build_rearview_mirror(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_matte = mats["grille_matte_black"]
    mat_mirror = mats["mirror_glass"]

    # Header frit mount pod flush below windshield upper edge
    objs.append(
        _make_box_loft(
            "int_rvm_mount",
            center=(0.0, 0.488, 1.138),
            size=(0.082, 0.048, 0.032),
            mat=mat_matte,
            collection=collection,
            rot_x_deg=-28.0,
            subsurf=1,
            taper_top_x=1.22,
        )
    )

    # Short sleek angled stalk connecting header mount to mirror shell
    objs.append(
        surf_utils.make_tube_along_path(
            "int_rvm_stalk",
            [(0.0, 0.482, 1.132), (0.0, 0.456, 1.106)],
            radius=[0.013, 0.011],
            segments=10,
            mat=mat_matte,
            collection=collection,
            subsurf=1,
        )
    )

    # Wide sleek rounded-trapezoid housing (matches exact width/height in front & rear views!)
    objs.append(
        _make_box_loft(
            "int_rvm_housing",
            center=(0.0, 0.442, 1.098),
            size=(0.206, 0.040, 0.052),
            mat=mat_matte,
            collection=collection,
            subsurf=2,
            taper_top_x=1.10,
            taper_top_y=0.92,
            creases=0.58,
        )
    )

    # Recessed silver mirror face oriented rearward (-Y) inside housing bezel
    objs.append(
        _make_box_loft(
            "int_rvm_glass",
            center=(0.0, 0.422, 1.098),
            size=(0.190, 0.006, 0.042),
            mat=mat_mirror,
            collection=collection,
            subsurf=1,
            taper_top_x=1.08,
            creases=0.65,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# 6. Mid-Engine Bay Trough, V6 Intake Plenum & Carbon Ribs
# ---------------------------------------------------------------------------
def _build_mid_engine_bay(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_eng = mats["engine_bay_dark"]
    mat_carbon = mats["carbon_satin"]
    mat_silver = mats["interior_trim_silver"]
    mat_matte = mats["grille_matte_black"]

    # Sealed dark metallic engine bay trough strictly between rear wheel wells (|X| <= 0.42)
    # and below the horizontal rear-window pass-through sightline (<= Z 0.895).
    bay_ys = [
        (-1.61, 0.345, 0.872, 0.62),
        (-1.42, 0.378, 0.882, 0.56),
        (-1.18, 0.400, 0.885, 0.54),
        (-0.92, 0.410, 0.888, 0.55),
        (-0.74, 0.418, 0.892, 0.58),
    ]
    bay_sections = []
    for y, hw, z_top, z_bot in bay_ys:
        bay_sections.append([
            (0.0, y, z_bot),
            (hw * 0.62, y, z_bot),
            (hw * 0.88, y, z_bot + 0.12),
            (hw, y, z_top),
            (hw + 0.028, y, z_top + 0.010),
        ])
    objs.append(
        surf_utils.loft_sections(
            "eng_bay_trough",
            bay_sections,
            mat=mat_eng,
            subsurf=1,
            creases=[("v", 1, 0.45), ("v", 3, 0.65)],
            mirror_x=True,
            collection=collection,
            solidify=0.018,
        )
    )

    # Rear vertical bulkhead closing back end of engine bay trough
    objs.append(
        _make_box_loft(
            "eng_bay_rear_wall",
            center=(0.0, -1.605, 0.76),
            size=(0.74, 0.035, 0.28),
            mat=mat_matte,
            collection=collection,
            subsurf=1,
            taper_top_x=0.95,
        )
    )

    # Slim dark inner gasket lip along rear engine glass trailing edge (seen in ref_view3_rear.jpg)
    lip_pts = [(0.0, -1.59, 0.900), (0.20, -1.588, 0.900), (0.340, -1.575, 0.904)]
    objs.append(
        surf_utils.make_tube_along_path(
            "eng_rear_glass_lip",
            surf_utils.spline_resample(lip_pts, 10),
            radius=0.010,
            segments=8,
            mat=mat_matte,
            mirror_x=True,
            collection=collection,
            subsurf=1,
        )
    )

    # Satin carbon angled side shrouds flanking central V6 plenum
    shroud_sections = []
    for y, x_in, x_out, z_in, z_out in (
        (-1.54, 0.210, 0.348, 0.745, 0.875),
        (-1.32, 0.228, 0.378, 0.768, 0.880),
        (-1.06, 0.232, 0.398, 0.790, 0.882),
        (-0.82, 0.220, 0.405, 0.808, 0.884),
    ):
        shroud_sections.append([
            (x_in, y, z_in),
            (x_in + 0.035, y, z_in + 0.042),
            (x_out, y, z_out),
        ])
    objs.append(
        surf_utils.loft_sections(
            "eng_bay_side_shrouds",
            shroud_sections,
            mat=mat_carbon,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            solidify=0.010,
        )
    )

    # Central sculpted V6 intake plenum cover (stays <= Z=0.845 so NEVER blocks rear pass-through sightline!)
    plenum_stations = [
        (-1.48, 0.165, 0.720, 0.610),
        (-1.30, 0.205, 0.760, 0.610),
        (-1.12, 0.215, 0.798, 0.615),
        (-0.94, 0.208, 0.828, 0.625),
        (-0.80, 0.175, 0.838, 0.635),
    ]
    plenum_sections = []
    for y, hw, z_top, z_bot in plenum_stations:
        plenum_sections.append([
            (0.0, y, z_top + 0.008),
            (hw * 0.45, y, z_top + 0.004),
            (hw * 0.85, y, z_top - 0.016),
            (hw, y, z_top - 0.052),
            (hw * 0.92, y, z_bot),
        ])
    objs.append(
        surf_utils.loft_sections(
            "eng_v6_plenum",
            plenum_sections,
            mat=mat_eng,
            subsurf=2,
            creases=[("v", 2, 0.55)],
            mirror_x=True,
            collection=collection,
            solidify=0.014,
        )
    )

    # 3 paired longitudinal carbon cooling ribs across plenum crown
    for idx, rx in enumerate((0.042, 0.096, 0.148)):
        rib_pts = [
            (rx, -1.44, 0.735 - idx * 0.006),
            (rx, -1.24, 0.785 - idx * 0.006),
            (rx, -1.02, 0.824 - idx * 0.006),
            (rx, -0.84, 0.842 - idx * 0.006),
        ]
        objs.append(
            surf_utils.make_tube_along_path(
                f"eng_plenum_carbon_rib_{idx}",
                surf_utils.spline_resample(rib_pts, 12),
                radius=0.011,
                segments=8,
                mat=mat_carbon,
                mirror_x=True,
                collection=collection,
                subsurf=1,
                scale_y=0.62,
            )
        )

    # Subtle silver metallic V6 intake runners (3 per bank) arching between plenum & side covers
    for k, ry in enumerate((-1.32, -1.14, -0.96)):
        z_in = _lerp(0.750, 0.818, k / 2.0)
        runner_pts = [
            (0.165, ry, z_in),
            (0.215, ry, z_in + 0.018),
            (0.255, ry, z_in - 0.008),
            (0.275, ry, z_in - 0.060),
        ]
        objs.append(
            surf_utils.make_tube_along_path(
                f"eng_intake_runner_{k}",
                surf_utils.spline_resample(runner_pts, 10),
                radius=0.019,
                segments=12,
                mat=mat_silver,
                mirror_x=True,
                collection=collection,
                subsurf=1,
            )
        )

    # Sleek brushed-silver transverse engine-bay strut brace near rear glass base
    brace_pts = [(0.0, -1.39, 0.805), (0.18, -1.37, 0.818), (0.355, -1.33, 0.858)]
    objs.append(
        surf_utils.make_tube_along_path(
            "eng_strut_brace",
            surf_utils.spline_resample(brace_pts, 10),
            radius=0.011,
            segments=10,
            mat=mat_silver,
            mirror_x=True,
            collection=collection,
            subsurf=1,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------
def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build complete visible LHD interior cabin & mid-engine bay detail."""
    objs: list[Any] = []
    objs.extend(_build_cabin_enclosure(collection, mats, spec))
    objs.extend(_build_dashboard_and_console(collection, mats, spec))
    objs.extend(_build_steering_wheel(collection, mats, spec))
    objs.extend(_build_bucket_seats(collection, mats, spec))
    objs.extend(_build_rearview_mirror(collection, mats, spec))
    objs.extend(_build_mid_engine_bay(collection, mats, spec))
    return objs
