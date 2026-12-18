"""Front fascia module for the crimson mid-engine coupe (Blender 5.2.1 LTS).

Builds millimeter-accurate front bumper inserts aligned directly to `body_shell.py`
(#18) and `src/car_spec.py`:
  1. Central wide trapezoidal lower grille:
     - Beveled matte-black perimeter surround frame seating flush in body opening
     - Deep dark sealed radiator backing + fine geometric diamond mesh grille
     - 4 crisp horizontal thin louver slats + 2 subtle vertical structural dividers
     - 2 symmetrical circular black radar/sensor pods on upper-mid louver row
     - 1 asymmetric tiny circular aux sensor/tow-eye bezel near top-right in
       front view (driver side, -X, matching ref_view1_front.jpg & ref_hero_3q_front.jpg)
  2. Twin sculpted side bumper aero intakes:
     - Beveled dark perimeter collar + sealed recessed backing + fine diamond mesh
     - Iconic sculpted gloss-black triangular aero winglet/shield insert with
       flush parking sensor ring & outer vertical air-curtain slot ribs
     - Sleek tapered horizontal lower aero splitter vane
  3. Full-width satin-carbon front splitter lip:
     - Multi-tiered blade (raised gentle center arch + flat outer wings)
     - Upper stepped shelf tucked beneath the crimson lower chin beam
     - Recessed dark under-chin air channel + twin tiny vertical center support pins
     - Subtle upturned outer corner endplates & lower front-tire aero spats

Canonical axes: +X Right (passenger), -X Left (driver), +Y Front, -Y Rear, +Z Up, Z=0 Floor.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

from src import surf_utils as su

try:
    import bpy
    import bmesh
    HAS_BPY = True
except ImportError:
    bpy = None
    bmesh = None
    HAS_BPY = False


# ---------------------------------------------------------------------------
# Elliptical Front Bumper Datum (matched to body_shell.py #18 & car_spec.py)
# ---------------------------------------------------------------------------
# (abs_x, y_front_body) ordered ascending abs_x
_BUMPER_PROW_PTS: list[tuple[float, float]] = [
    (0.000, 2.265),
    (0.180, 2.261),
    (0.320, 2.251),
    (0.445, 2.238),
    (0.545, 2.220),
    (0.675, 2.152),
    (0.795, 2.040),
    (0.865, 1.930),
    (0.905, 1.805),
]

# Center grille opening bounds synced to Round 6 body_shell.py (#84: +15mm wider!)
CG_Z_BOT = 0.205
CG_Z_TOP = 0.372
CG_HW_BOT = 0.400
CG_HW_TOP = 0.460
CG_CORNER_R = 0.026

# Side bumper intake opening bounds synced to Round 6 body_shell.py (#84)
SI_Z_BOT = 0.210
SI_Z_TOP = 0.382


def _chin_wave_z(abs_x: float) -> float:
    """Subtle upward wave along lower crimson chin bar matching body_shell.py:752."""
    # Map abs_x approximately onto body_shell column lat in [0, 1]
    lat = max(0.0, min(1.0, abs_x / 0.90))
    return 0.016 * _smoothstep_local(0.28, 0.68, lat) + 0.008 * _smoothstep_local(0.68, 0.96, lat)


def _smoothstep_local(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


_BODY_FIELD_CACHE: dict[int, Any] = {}


def _get_body_field(spec: Any) -> Any:
    key = id(spec)
    if key not in _BODY_FIELD_CACHE:
        try:
            from src.parts import body_shell as _bs
            _BODY_FIELD_CACHE[key] = _bs._BodyField(spec)
        except Exception:
            _BODY_FIELD_CACHE[key] = None
    return _BODY_FIELD_CACHE[key]


def _prow_y(abs_x: float, z: float, spec: Any) -> float:
    """Front outer painted bumper Y coordinate matched identically to body_shell.py."""
    bf = _get_body_field(spec)
    if bf is not None:
        return float(bf.front_nose_y(abs(abs_x), z))
    ax = max(0.0, abs(abs_x))
    x_norm = max(0.0, min(1.05, ax / 0.905))
    y_base = spec.NOSE_BODY_Y - 0.340 * (x_norm ** 2.45) - 0.155 * (x_norm ** 5.2)
    if z < 0.395:
        t_low = (0.395 - z) / 0.270
        dy_vert = -0.022 * (t_low ** 1.7) - 0.024 * _smoothstep_local(0.182, 0.135, z)
        dz = (z - 0.398) / 0.025
        dy_vert += 0.010 * math.exp(-dz * dz)
    else:
        t_up = max(0.0, min(1.5, (z - 0.395) / 0.24))
        dy_vert = -0.155 * (t_up ** 1.52)
    dy_vert *= (1.0 - 0.22 * _smoothstep_local(0.65, 0.90, x_norm))
    return y_base + dy_vert


def _cg_half_w(z: float) -> float:
    """Center grille half-width at Z (tapers slightly narrower toward bottom)."""
    t = max(0.0, min(1.0, (z - CG_Z_BOT) / (CG_Z_TOP - CG_Z_BOT)))
    return CG_HW_BOT + (CG_HW_TOP - CG_HW_BOT) * t


def _rounded_trapezoid_half_loop(
    z_bot: float,
    z_top: float,
    hw_bot: float,
    hw_top: float,
    r: float = 0.024,
    n_arc: int = 6,
) -> list[tuple[float, float]]:
    """Return right-half (+X) perimeter (x, z) from top-center -> outer -> bottom-center."""
    pts: list[tuple[float, float]] = []
    # Top-center to top-right tangent
    n_top = 10
    for i in range(n_top):
        t = i / n_top
        pts.append((t * (hw_top - r), z_top))
    # Top-right rounded corner
    cx_t, cz_t = hw_top - r, z_top - r
    # Compute outer edge slant angle
    dx = hw_top - hw_bot
    dz = z_top - z_bot
    slant_ang = math.atan2(dx, dz)  # angle from vertical
    # Tangent normal on top is (0, 1) -> angle pi/2; outer edge normal is (cos(slant), -sin(slant))
    ang_start = math.pi * 0.5
    ang_end = -slant_ang
    for i in range(n_arc + 1):
        a = ang_start + (ang_end - ang_start) * (i / n_arc)
        pts.append((cx_t + r * math.cos(a), cz_t + r * math.sin(a)))
    # Slanted outer edge down to bottom-right rounded corner
    cx_b, cz_b = hw_bot - r, z_bot + r
    ang_b_start = -slant_ang
    ang_b_end = -math.pi * 0.5
    for i in range(1, n_arc + 1):
        a = ang_b_start + (ang_b_end - ang_b_start) * (i / n_arc)
        pts.append((cx_b + r * math.cos(a), cz_b + r * math.sin(a)))
    # Bottom-right tangent back to bottom-center
    n_bot = 10
    for i in range(1, n_bot + 1):
        t = 1.0 - (i / n_bot)
        pts.append((t * (hw_bot - r), z_bot))
    return pts


def _round_polygon_2d(
    verts: Sequence[tuple[float, float]],
    radii: Sequence[float],
    n_arc: int = 5,
) -> list[tuple[float, float]]:
    """Round corners of a closed 2D CCW/CW polygon."""
    m = len(verts)
    out: list[tuple[float, float]] = []
    for i in range(m):
        p_prev = verts[(i - 1) % m]
        p_cur = verts[i]
        p_next = verts[(i + 1) % m]
        v1 = (p_prev[0] - p_cur[0], p_prev[1] - p_cur[1])
        v2 = (p_next[0] - p_cur[0], p_next[1] - p_cur[1])
        l1 = math.hypot(v1[0], v1[1])
        l2 = math.hypot(v2[0], v2[1])
        if l1 < 1e-6 or l2 < 1e-6:
            out.append(p_cur)
            continue
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        rad = min(radii[i], l1 * 0.42, l2 * 0.42)
        a_pt = (p_cur[0] + u1[0] * rad, p_cur[1] + u1[1] * rad)
        b_pt = (p_cur[0] + u2[0] * rad, p_cur[1] + u2[1] * rad)
        # Quadratic Bezier corner blend
        for k in range(n_arc + 1):
            t = k / n_arc
            omt = 1.0 - t
            px = omt * omt * a_pt[0] + 2.0 * omt * t * p_cur[0] + t * t * b_pt[0]
            pz = omt * omt * a_pt[1] + 2.0 * omt * t * p_cur[1] + t * t * b_pt[1]
            out.append((px, pz))
    return out


def _side_intake_loop_2d(inset: float = 0.0) -> list[tuple[float, float]]:
    """Right-side (+X) front bumper side intake contour matching R6 body_shell (#84)."""
    raw = [
        (0.490 + inset, 0.215 + inset),   # inner bottom (gentler fang #84)
        (0.506 + inset, 0.292),           # soft curve along teardrop fang
        (0.556 + inset, 0.376 - inset),   # inner top (#84)
        (0.684, 0.391 - inset),           # rising organic upper sweep
        (0.772 - inset, 0.398 - inset),   # rounded upper-outer peak under headlight
        (0.846 - inset, 0.312),           # softer organic outer curving flank
        (0.862 - inset, 0.232 + inset),   # rounder lower-outer corner matching chin wave (#89)
        (0.680, 0.220 + inset),           # lower sill midpoint
    ]
    radii = [0.028, 0.052, 0.034, 0.058, 0.052, 0.070, 0.046, 0.068]
    return _round_polygon_2d(raw, radii, n_arc=6)


def _side_intake_bounds_x(z: float) -> tuple[float, float]:
    """Return (x_inner, x_outer) of the right-side intake at height z (#84)."""
    t = max(0.0, min(1.0, (z - SI_Z_BOT) / (SI_Z_TOP + 0.018 - SI_Z_BOT)))
    x_in = 0.490 + (0.556 - 0.490) * (t ** 0.85) + 0.008 * math.sin(t * math.pi)
    x_out = 0.868 + (0.798 - 0.868) * (t ** 1.30) + 0.012 * math.sin(t * math.pi)
    return (x_in, x_out)


def _make_closed_box_strip(
    name: str,
    curve_pts: Sequence[tuple[float, float, float]],
    height: float,
    depth: float,
    mat: Any,
    collection: Any,
    mirror_x: bool = True,
    tilt_deg: float = 0.0,
    subsurf: int = 1,
    bevel_front: float = 0.0014,
) -> Any:
    """Loft a watertight beveled louver blade or vane along a horizontal 3D curve."""
    hh = height * 0.5
    tilt = math.radians(tilt_deg)
    sin_t, cos_t = math.sin(tilt), math.cos(tilt)
    sections = []
    for (x, y, z) in curve_pts:
        # Cross-section in local (Y, Z) around leading edge (y, z) going backward (-Y)
        b_f = min(bevel_front, hh * 0.65)
        loop = [
            (x, y, z + hh - b_f),
            (x, y - b_f, z + hh),
            (x, y - depth * cos_t, z + hh + depth * sin_t),
            (x, y - depth * cos_t, z - hh + depth * sin_t),
            (x, y - b_f, z - hh),
            (x, y, z - hh + b_f),
        ]
        sections.append(loop)
    # Keep X=0 exact when mirrored
    creases = [("v", idx, 0.72) for idx in (0, 1, 4, 5)] if subsurf > 0 else None
    return su.loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=False,
        closed_v=True,
        subsurf=subsurf,
        creases=creases,
        mirror_x=mirror_x,
        collection=collection,
        cap_ends=True,
        recalc_normals=True,
    )


def _make_cylinder_pod(
    name: str,
    center: tuple[float, float, float],
    outer_r: float,
    inner_r: float,
    depth: float,
    mat_housing: Any,
    mat_face: Any,
    collection: Any,
    yaw_rad: float = 0.0,
    segments: int = 24,
    mirror_x: bool = True,
    hollow: bool = False,
) -> list[Any]:
    """Build a crisp cylindrical radar pod or recessed tow-eye/sensor bezel."""
    cx, cy, cz = center
    sy, cyaw = math.sin(yaw_rad), math.cos(yaw_rad)

    def _pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        # Local +Y points outward forward; yaw rotates around +Z outward for +X bumper curve
        rx = lx * cyaw + ly * sy
        ry = -lx * sy + ly * cyaw
        return (cx + rx, cy + ry, cz + lz)

    objs: list[Any] = []
    # Outer beveled collar sleeve
    y_stations = [
        (-depth, outer_r * 1.04),
        (-0.005, outer_r),
        (-0.001, outer_r * 0.94),
        (0.0, inner_r),
    ]
    if hollow:
        y_stations.extend([
            (-0.003, inner_r * 0.92),
            (-depth * 0.78, inner_r * 0.88),
        ])
    sections = []
    for ly, rad in y_stations:
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            ring.append(_pt(rad * math.cos(ang), ly, rad * math.sin(ang)))
        sections.append(ring)

    sleeve = su.loft_sections(
        name=f"{name}_Housing",
        sections=sections,
        mat=mat_housing,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("u", 1, 0.75), ("u", 2, 0.75)],
        mirror_x=mirror_x,
        collection=collection,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(sleeve)

    # Inner cap / glossy convex radar lens dome (or dark recessed bore back)
    if hollow:
        cap_secs = []
        for ly, rad in [(-depth * 0.78, inner_r * 0.86), (-depth * 0.80, 0.0015)]:
            ring = []
            for s in range(segments):
                ang = 2.0 * math.pi * s / segments
                ring.append(_pt(rad * math.cos(ang), ly, rad * math.sin(ang)))
            cap_secs.append(ring)
    else:
        dome_bulge = max(0.0025, inner_r * 0.14)
        cap_secs = []
        for frac, ly in [(0.02, dome_bulge), (0.50, dome_bulge * 0.78), (0.88, dome_bulge * 0.30), (1.00, 0.0005)]:
            rad = inner_r * frac
            ring = []
            for s in range(segments):
                ang = 2.0 * math.pi * s / segments
                ring.append(_pt(rad * math.cos(ang), ly, rad * math.sin(ang)))
            cap_secs.append(ring)
        # Back close edge to make lens solid
        ring_back = [_pt(inner_r * math.cos(2.0 * math.pi * s / segments), -0.004, inner_r * math.sin(2.0 * math.pi * s / segments)) for s in range(segments)]
        cap_secs.append(ring_back)

    face = su.loft_sections(
        name=f"{name}_Face",
        sections=cap_secs,
        mat=mat_face,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=mirror_x,
        collection=collection,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(face)
    return objs


def _make_diamond_mesh_panel(
    name: str,
    x_min_fn,
    x_max_fn,
    z_min: float,
    z_max: float,
    y_fn,
    mat: Any,
    collection: Any,
    pitch: float = 0.015,
    bar_w: float = 0.0020,
    bar_d: float = 0.0045,
    mirror_x: bool = True,
) -> Any:
    """Build crisp 3D diagonal diamond radiator mesh bars inside a clipped 2D (x, z) boundary."""
    if not HAS_BPY:
        return None
    bm = bmesh.new()
    span_z = z_max - z_min
    # Estimate global X extent
    xs_sample = []
    for k in range(11):
        z = z_min + span_z * (k / 10.0)
        xs_sample.extend([x_min_fn(z), x_max_fn(z)])
    x_lo = min(xs_sample)
    x_hi = max(xs_sample)
    hw = bar_w * 0.5
    hd = bar_d * 0.5

    def _add_bar(p0: tuple[float, float], p1: tuple[float, float]) -> None:
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dz)
        if length < 0.006:
            return
        nx, nz = -dz / length * hw, dx / length * hw
        n_seg = max(2, int(math.ceil(length / 0.06)))
        rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            x = p0[0] + dx * t
            z = p0[1] + dz * t
            y = y_fn(x, z)
            v0 = bm.verts.new((x - nx, y + hd, z - nz))
            v1 = bm.verts.new((x + nx, y + hd, z + nz))
            v2 = bm.verts.new((x + nx, y - hd, z + nz))
            v3 = bm.verts.new((x - nx, y - hd, z - nz))
            rings.append((v0, v1, v2, v3))
        for s in range(n_seg):
            a, b = rings[s], rings[s + 1]
            for k in range(4):
                k1 = (k + 1) % 4
                try:
                    bm.faces.new((a[k], b[k], b[k1], a[k1]))
                except ValueError:
                    pass

    # Two diagonal families (+1 and -1 slope in X-Z) clipped numerically via fine scan
    step_z = 0.004
    for sign in (1.0, -1.0):
        c_min = x_lo - span_z - pitch
        c_max = x_hi + span_z + pitch
        c = c_min
        while c <= c_max:
            pts_in: list[tuple[float, float]] = []
            z = z_min
            while z <= z_max + 1e-5:
                zc = min(z, z_max)
                x = c + sign * (zc - z_min)
                xl = x_min_fn(zc)
                xr = x_max_fn(zc)
                if xl <= x <= xr:
                    pts_in.append((x, zc))
                else:
                    if len(pts_in) >= 2:
                        _add_bar(pts_in[0], pts_in[-1])
                    pts_in = []
                z += step_z
            if len(pts_in) >= 2:
                _add_bar(pts_in[0], pts_in[-1])
            c += pitch

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    su.link_obj(obj, collection)
    su.smooth_shade(obj)
    su.assign_material(obj, mat)
    if mirror_x:
        su.apply_mirror_x(obj, merge_threshold=0.0005, clip=True)
    return obj


# ---------------------------------------------------------------------------
# Section 1: Central Wide Trapezoidal Lower Grille
# ---------------------------------------------------------------------------
def _build_center_grille(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_matte = mats.get("grille_matte_black")
    mat_gloss = mats.get("trim_gloss_black")

    # 1a. Outer matte-black perimeter surround frame (sits flush inside crimson opening)
    half_loop = _rounded_trapezoid_half_loop(CG_Z_BOT, CG_Z_TOP, CG_HW_BOT, CG_HW_TOP, r=CG_CORNER_R, n_arc=6)
    sections = []
    n_p = len(half_loop)
    for i, (px, pz) in enumerate(half_loop):
        # Compute outward 2D normal in (X, Z) plane
        p_prev = half_loop[max(0, i - 1)]
        p_next = half_loop[min(n_p - 1, i + 1)]
        tx, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        if i == 0:
            nx, nz = 0.0, 1.0
        elif i == n_p - 1:
            nx, nz = 0.0, -1.0
        else:
            tlen = max(1e-6, math.hypot(tx, tz))
            # Going clockwise (+X top -> outer -> bottom), outward normal is (-tz, tx)
            nx, nz = -tz / tlen, tx / tlen
            # Flip safety check (pointing away from center (0, mid_z))
            if nx * px + nz * (pz - 0.298) < 0.0:
                nx, nz = -nx, -nz

        def _fp(dn: float, dy: float) -> tuple[float, float, float]:
            xx = 0.0 if (i == 0 or i == n_p - 1) else max(0.0, px + nx * dn)
            zz = pz + nz * dn
            yy = _prow_y(xx, zz, spec) + dy
            return (xx, yy, zz)

        # Beveled U-profile extending behind crimson lip to backing depth
        sections.append([
            _fp(0.012, -0.020),
            _fp(0.008, -0.010),
            _fp(0.000, -0.010),
            _fp(-0.007, -0.016),
            _fp(-0.010, -0.042),
            _fp(-0.012, -0.088),
            _fp(0.012, -0.088),
        ])

    frame_obj = su.loft_sections(
        name="FrontGrille_Frame",
        sections=sections,
        mat=mat_matte,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.7), ("v", 2, 0.75), ("v", 3, 0.7)],
        mirror_x=True,
        collection=collection,
        cap_ends=False,
        recalc_normals=True,
    )
    objs.append(frame_obj)

    # 1b. Solid recessed dark radiator backing plate (seals nose completely against light leak)
    n_x, n_z = 16, 8
    back_secs = []
    for iz in range(n_z):
        tz = iz / (n_z - 1)
        z = (CG_Z_BOT - 0.022) + (CG_Z_TOP - CG_Z_BOT + 0.044) * tz
        hw = _cg_half_w(z) + 0.025
        row = []
        for ix in range(n_x):
            x = hw * (ix / (n_x - 1))
            y = _prow_y(x, z, spec) - 0.090
            row.append((x, y, z))
        back_secs.append(row)
    backing_obj = su.loft_sections(
        name="FrontGrille_RadiatorBacking",
        sections=back_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        solidify=0.008,
    )
    objs.append(backing_obj)

    # 1c. Fine recessed diamond radiator mesh behind slats
    mesh_obj = _make_diamond_mesh_panel(
        name="FrontGrille_Mesh",
        x_min_fn=lambda z: 0.0,
        x_max_fn=lambda z: _cg_half_w(z) - 0.003,
        z_min=CG_Z_BOT + 0.003,
        z_max=CG_Z_TOP - 0.003,
        y_fn=lambda x, z: _prow_y(x, z, spec) - 0.078,
        mat=mat_matte,
        collection=collection,
        pitch=0.014,
        bar_w=0.0020,
        bar_d=0.0040,
        mirror_x=True,
    )
    if mesh_obj is not None:
        objs.append(mesh_obj)

    # 1d. 4 crisp horizontal louver slats (pulled +5mm forward for crisp studio readability)
    slat_zs = [0.326, 0.291, 0.256, 0.223]
    for idx, zs in enumerate(slat_zs):
        hw = _cg_half_w(zs) - 0.004
        n_pts = 14
        curve = []
        for i in range(n_pts):
            x = hw * (i / (n_pts - 1))
            y = _prow_y(x, zs, spec) - 0.030
            curve.append((x, y, zs))
        slat = _make_closed_box_strip(
            name=f"FrontGrille_Slat_{idx+1}",
            curve_pts=curve,
            height=0.0060 if idx == 0 else 0.0054,
            depth=0.044,
            mat=mat_matte,
            collection=collection,
            mirror_x=True,
            tilt_deg=2.5,
            subsurf=1,
            bevel_front=0.0020,
        )
        objs.append(slat)

    # 1e. 2 subtle vertical structural dividers at X = ±0.118 m (scaled with wider R6 grille)
    div_x = 0.118
    div_secs = []
    for iz in range(8):
        z = (CG_Z_BOT + 0.002) + (CG_Z_TOP - CG_Z_BOT - 0.004) * (iz / 7.0)
        y = _prow_y(div_x, z, spec) - 0.039
        hw = 0.0034
        div_secs.append([
            (div_x - hw, y, z),
            (div_x + hw, y, z),
            (div_x + hw, y - 0.038, z),
            (div_x - hw, y - 0.038, z),
        ])
    div_obj = su.loft_sections(
        name="FrontGrille_VerticalDivider",
        sections=div_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 0, 0.7), ("v", 1, 0.7)],
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(div_obj)

    # 1f. TWO symmetrical stealth matte-black radar/sensor pods on Slat 1 (X = ±0.352, Z = 0.326)
    pod_x = 0.352
    pod_z = 0.326
    pod_y = _prow_y(pod_x, pod_z, spec) - 0.023
    slope_dy_dx = (_prow_y(pod_x + 0.01, pod_z, spec) - _prow_y(pod_x - 0.01, pod_z, spec)) / 0.02
    pod_yaw = math.atan(-slope_dy_dx)
    objs.extend(
        _make_cylinder_pod(
            name="FrontGrille_RadarPod",
            center=(pod_x, pod_y, pod_z),
            outer_r=0.0210,
            inner_r=0.0168,
            depth=0.048,
            mat_housing=mat_matte,
            mat_face=mat_matte,
            collection=collection,
            yaw_rad=pod_yaw,
            segments=24,
            mirror_x=True,
            hollow=False,
        )
    )

    # 1g. Tiny circular aux sensor/tow-eye bezel on CAR'S LEFT (-X, viewer top-right in front view!)
    aux_x = -0.406
    aux_z = 0.349
    aux_y = _prow_y(abs(aux_x), aux_z, spec) - 0.030
    aux_slope = (_prow_y(abs(aux_x) + 0.01, aux_z, spec) - _prow_y(abs(aux_x) - 0.01, aux_z, spec)) / 0.02
    aux_yaw = -math.atan(-aux_slope)
    objs.extend(
        _make_cylinder_pod(
            name="FrontGrille_AuxSensorBezel",
            center=(aux_x, aux_y, aux_z),
            outer_r=0.0160,
            inner_r=0.0102,
            depth=0.042,
            mat_housing=mat_matte,
            mat_face=mat_matte,
            collection=collection,
            yaw_rad=aux_yaw,
            segments=20,
            mirror_x=False,
            hollow=True,
        )
    )

    return objs


# ---------------------------------------------------------------------------
# Section 2: Twin Sculpted Side Bumper Aero Intakes
# ---------------------------------------------------------------------------
def _build_side_intakes(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_matte = mats.get("grille_matte_black")
    mat_gloss = mats.get("trim_gloss_black")

    # 2a. Beveled dark perimeter surround collar hugging #18 opening
    loop = _side_intake_loop_2d(inset=0.0)
    n_p = len(loop)
    cx_mid = sum(p[0] for p in loop) / n_p
    cz_mid = sum(p[1] for p in loop) / n_p
    sections = []
    for i, (px, pz) in enumerate(loop):
        p_prev = loop[(i - 1) % n_p]
        p_next = loop[(i + 1) % n_p]
        tx, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tlen = max(1e-6, math.hypot(tx, tz))
        nx, nz = -tz / tlen, tx / tlen
        if nx * (px - cx_mid) + nz * (pz - cz_mid) < 0.0:
            nx, nz = -nx, -nz

        def _sp(dn: float, dy: float) -> tuple[float, float, float]:
            xx = px + nx * dn
            zz = pz + nz * dn
            yy = _prow_y(xx, zz, spec) + dy
            return (xx, yy, zz)

        sections.append([
            _sp(0.008, -0.024),
            _sp(0.004, -0.011),
            _sp(-0.002, -0.011),
            _sp(-0.009, -0.020),
            _sp(-0.012, -0.056),
            _sp(-0.012, -0.095),
            _sp(0.008, -0.095),
        ])

    collar = su.loft_sections(
        name="SideIntake_Collar",
        sections=sections,
        mat=mat_matte,
        closed_u=True,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.7), ("v", 2, 0.75)],
        mirror_x=True,
        collection=collection,
        recalc_normals=True,
    )
    objs.append(collar)

    # 2b. Deep recessed dark radiator backing cup (seals corner behind tire air curtain)
    b_secs = []
    for iz in range(8):
        z = (SI_Z_BOT - 0.020) + (SI_Z_TOP - SI_Z_BOT + 0.040) * (iz / 7.0)
        x_in, x_out = _side_intake_bounds_x(z)
        x_in -= 0.025
        x_out += 0.025
        row = []
        for ix in range(10):
            x = x_in + (x_out - x_in) * (ix / 9.0)
            y = _prow_y(x, z, spec) - 0.092
            row.append((x, y, z))
        b_secs.append(row)
    back = su.loft_sections(
        name="SideIntake_Backing",
        sections=b_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        solidify=0.008,
    )
    objs.append(back)

    # 2c. Fine diamond radiator mesh across the whole intake bay
    mesh_obj = _make_diamond_mesh_panel(
        name="SideIntake_Mesh",
        x_min_fn=lambda z: _side_intake_bounds_x(z)[0] + 0.004,
        x_max_fn=lambda z: _side_intake_bounds_x(z)[1] - 0.004,
        z_min=SI_Z_BOT + 0.004,
        z_max=SI_Z_TOP - 0.004,
        y_fn=lambda x, z: _prow_y(x, z, spec) - 0.076,
        mat=mat_matte,
        collection=collection,
        pitch=0.013,
        bar_w=0.0020,
        bar_d=0.0040,
        mirror_x=True,
    )
    if mesh_obj is not None:
        objs.append(mesh_obj)

    # 2d. Iconic Sculpted Dark Contoured Triangular Aero Winglet / Corner Insert
    n_u, n_v = 10, 8
    front_grid = []
    back_grid = []
    for iu in range(n_u):
        u = iu / (n_u - 1)
        z = 0.222 + (0.384 - 0.222) * u
        if z >= 0.260:
            tu = (z - 0.260) / (0.384 - 0.260)
            x_in = 0.676 + (0.768 - 0.676) * tu + 0.006 * math.sin(tu * math.pi)
        else:
            td = (0.260 - z) / (0.260 - 0.222)
            x_in = 0.676 + 0.032 * (td ** 1.4)
        x_out = 0.844 - (0.844 - 0.782) * (u ** 1.15)
        f_row = []
        b_row = []
        for iv in range(n_v):
            v = iv / (n_v - 1)
            x = x_in + (x_out - x_in) * v
            y_surf = _prow_y(x, z, spec)
            ridge = (1.0 - v) ** 1.4
            belly = math.sin(v * math.pi) * 0.005
            nose_boost = 0.010 * math.exp(-((z - 0.262) / 0.028) ** 2) * (1.0 - v)
            y_f = y_surf - 0.028 + 0.012 * ridge + belly + nose_boost - 0.014 * (v ** 1.8)
            y_b = y_surf - 0.076
            f_row.append((x, y_f, z))
            b_row.append((x, y_b, z))
        front_grid.append(f_row)
        back_grid.append(b_row)

    # Assemble watertight closed shell around the triangular winglet
    bm_w = bmesh.new()
    fg_v = [[bm_w.verts.new(p) for p in row] for row in front_grid]
    bg_v = [[bm_w.verts.new(p) for p in row] for row in back_grid]
    for iu in range(n_u - 1):
        for iv in range(n_v - 1):
            bm_w.faces.new((fg_v[iu][iv], fg_v[iu][iv + 1], fg_v[iu + 1][iv + 1], fg_v[iu + 1][iv]))
            bm_w.faces.new((bg_v[iu][iv], bg_v[iu + 1][iv], bg_v[iu + 1][iv + 1], bg_v[iu][iv + 1]))
    # Stitch all 4 perimeter walls cleanly
    for iv in range(n_v - 1):
        bm_w.faces.new((fg_v[0][iv], bg_v[0][iv], bg_v[0][iv + 1], fg_v[0][iv + 1]))
        bm_w.faces.new((fg_v[-1][iv], fg_v[-1][iv + 1], bg_v[-1][iv + 1], bg_v[-1][iv]))
    for iu in range(n_u - 1):
        bm_w.faces.new((fg_v[iu][0], fg_v[iu + 1][0], bg_v[iu + 1][0], bg_v[iu][0]))
        bm_w.faces.new((fg_v[iu][-1], bg_v[iu][-1], bg_v[iu + 1][-1], fg_v[iu + 1][-1]))
    # Sharp crease on inner-front diagonal bevel ridge
    crease_layer = bm_w.edges.layers.float.new("crease_edge")
    edge_set = set()
    for iu in range(n_u - 1):
        edge_set.add((fg_v[iu][0], fg_v[iu + 1][0]))
        edge_set.add((fg_v[iu][-1], fg_v[iu + 1][-1]))
    for e in bm_w.edges:
        if (e.verts[0], e.verts[1]) in edge_set or (e.verts[1], e.verts[0]) in edge_set:
            e[crease_layer] = 0.80
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    mw = bpy.data.meshes.new("SideIntake_AeroWinglet")
    bm_w.to_mesh(mw)
    bm_w.free()
    wing_obj = bpy.data.objects.new("SideIntake_AeroWinglet", mw)
    su.link_obj(wing_obj, collection)
    su.smooth_shade(wing_obj)
    su.assign_material(wing_obj, mat_gloss)
    su.apply_mirror_x(wing_obj, merge_threshold=0.0005, clip=True)
    su.add_subsurf(wing_obj, levels=1, render_levels=2)
    objs.append(wing_obj)

    # 2e. Subtle tiny flush stealth parking sensor ring on triangular winglet face
    s_x, s_z = 0.772, 0.320
    s_y = _prow_y(s_x, s_z, spec) - 0.031
    s_slope = (_prow_y(s_x + 0.01, s_z, spec) - _prow_y(s_x - 0.01, s_z, spec)) / 0.02
    s_yaw = math.atan(-s_slope)
    objs.extend(
        _make_cylinder_pod(
            name="SideIntake_WingletSensor",
            center=(s_x, s_y, s_z),
            outer_r=0.0090,
            inner_r=0.0068,
            depth=0.012,
            mat_housing=mat_matte,
            mat_face=mat_matte,
            collection=collection,
            yaw_rad=s_yaw,
            segments=16,
            mirror_x=True,
            hollow=False,
        )
    )

    # 2f. Subtle outer vertical air-curtain slot inner horizontal guide ribs
    for ridx, zr in enumerate((0.264, 0.298, 0.332)):
        _, x_out = _side_intake_bounds_x(zr)
        curve = [
            (x_out - 0.045, _prow_y(x_out - 0.045, zr, spec) - 0.046, zr),
            (x_out - 0.005, _prow_y(x_out - 0.005, zr, spec) - 0.046, zr),
        ]
        objs.append(
            _make_closed_box_strip(
                name=f"SideIntake_CurtainRib_{ridx+1}",
                curve_pts=curve,
                height=0.0040,
                depth=0.032,
                mat=mat_matte,
                collection=collection,
                mirror_x=True,
                subsurf=0,
                bevel_front=0.0010,
            )
        )

    # 2g. Sleek Tapered Horizontal Lower Aero Guide Vane (synced inner edge 0.492)
    n_vane = 12
    vane_curve = []
    for i in range(n_vane):
        t = i / (n_vane - 1)
        x = 0.492 + (0.695 - 0.492) * t
        z = 0.249 + 0.012 * (t ** 1.15)
        y = _prow_y(x, z, spec) - 0.024 + 0.006 * math.sin(t * math.pi)
        vane_curve.append((x, y, z))
    vane = _make_closed_box_strip(
        name="SideIntake_HorizontalVane",
        curve_pts=vane_curve,
        height=0.011,
        depth=0.062,
        mat=mat_gloss,
        collection=collection,
        mirror_x=True,
        tilt_deg=-2.5,
        subsurf=1,
        bevel_front=0.0030,
    )
    objs.append(vane)

    # 2h. Lower outer tapered sculpted chin ledge beneath horizontal vane inside side intake
    low_curve = []
    for i in range(10):
        t = i / 9.0
        x = 0.678 + (0.858 - 0.678) * t
        z = 0.228 + _chin_wave_z(x) * 0.15 - 0.004 * t
        y = _prow_y(x, z, spec) - 0.026
        low_curve.append((x, y, z))
    low_shelf = _make_closed_box_strip(
        name="SideIntake_LowerShelf",
        curve_pts=low_curve,
        height=0.010,
        depth=0.050,
        mat=mat_gloss,
        collection=collection,
        mirror_x=True,
        subsurf=1,
        bevel_front=0.0025,
    )
    objs.append(low_shelf)

    return objs


# ---------------------------------------------------------------------------
# Section 3: Full-Width Front Satin-Carbon Splitter Lip
# ---------------------------------------------------------------------------
def _splitter_lead_xy(t: float, spec: Any = None) -> tuple[float, float]:
    """Leading edge (abs_x, y) of carbon splitter trimmed flush to R2 Y_FRONT=2.2675, abs_x<=0.895."""
    xs = [0.000, 0.200, 0.380, 0.500, 0.650, 0.780, 0.855, 0.895]
    pts: list[tuple[float, float]] = []
    for ax in xs:
        if spec is not None:
            # Proud ~26mm center -> ~14mm outer corner matching ref_hero_3q_front.jpg
            proud = 0.026 - 0.012 * (ax / 0.895)
            y = _prow_y(ax, 0.182, spec) + proud
        else:
            x_norm = ax / 0.905
            y = 2.2675 - 0.340 * (x_norm ** 2.45) - 0.155 * (x_norm ** 5.2)
        pts.append((ax, y))
    pts.append((0.895, 1.6900))
    return _catmull_2d(pts, t)


def _catmull_2d(pts: Sequence[tuple[float, float]], t: float) -> tuple[float, float]:
    t_c = max(0.0, min(1.0, t))
    n = len(pts)
    tt = t_c * (n - 1)
    i = min(int(math.floor(tt)), n - 2)
    u = tt - i
    p1, p2 = pts[i], pts[i + 1]
    p0 = pts[i - 1] if i > 0 else (2.0 * p1[0] - p2[0], 2.0 * p1[1] - p2[1])
    p3 = pts[i + 2] if i + 2 < n else (2.0 * p2[0] - p1[0], 2.0 * p2[1] - p1[1])
    u2, u3 = u * u, u * u * u
    x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3)
    y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)
    return (x, y)


def _splitter_z_base(abs_x: float) -> float:
    """Subtle arched center rise (matching ref_view1_front.jpg) dropping to 0.102m outer wings."""
    # Center section slightly arched ~9mm higher across |x| < 0.40, dropping smoothly to 0.102 outer
    t = max(0.0, min(1.0, (abs_x - 0.34) / 0.16))
    smooth = t * t * (3.0 - 2.0 * t)
    return 0.111 * (1.0 - smooth) + 0.102 * smooth


def _build_front_splitter(collection: Any, mats: dict, spec: Any) -> list[Any]:
    objs: list[Any] = []
    mat_carbon = mats.get("carbon_satin")
    mat_matte = mats.get("grille_matte_black")

    # 3a. Main Full-Width Lower Carbon Splitter Blade (extends back to wheel-arch front edge)
    n_u = 28
    sections = []
    for iu in range(n_u):
        t = iu / (n_u - 1)
        lx, ly = _splitter_lead_xy(t, spec)
        # Keep x=0 strictly at 0.0 for mirror seam cleanliness
        if iu == 0:
            lx = 0.0
        # Slight upward curve at front nose vs slight drop right ahead of front tire (v2_front_side.png)
        zb = _splitter_z_base(lx)
        if t > 0.80:
            wt = (t - 0.80) / 0.20
            zb = zb - 0.002 * wt
        thick = 0.0155
        # Rear edge tucks cleanly back under bumper floor pan & into front wheel-arch corner
        # On front arch (y = 1.6655 at axle height), keep safe rear overlap under floor (y=1.69..1.73)
        rx = lx * 0.90 if t < 0.72 else min(lx, 0.895)
        ry = max(1.695, ly - (0.34 if t < 0.65 else 0.14))
        if t > 0.85:
            ry = 1.695
        # Slight upward edge flare only at very outer tip (last 2 stations)
        flare_z = 0.0
        if t > 0.84:
            ft = (t - 0.84) / 0.16
            flare_z = 0.006 * ft * ft

        # Crisp beveled airfoil leading lip cross-section
        sections.append([
            (lx, ly - 0.006, zb + flare_z),
            (lx, ly, zb + 0.004 + flare_z),
            (lx, ly, zb + thick - 0.003 + flare_z),
            (lx, ly - 0.008, zb + thick + flare_z),
            (lx - 0.008 * t, ly - 0.065, zb + thick + 0.004),
            (rx, ry, zb + thick + 0.006),
            (rx, ry, zb + 0.002),
        ])

    blade = su.loft_sections(
        name="FrontSplitter_MainBlade",
        sections=sections,
        mat=mat_carbon,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 0, 0.7), ("v", 1, 0.8), ("v", 2, 0.8), ("v", 3, 0.65)],
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(blade)

    # 3b. Upper Stepped Splitter Deck / Shelf (lowered 5mm so zero protrusion under side intakes)
    shelf_secs = []
    for iu in range(24):
        t = iu / 23.0
        lx, ly = _splitter_lead_xy(t * 0.86, spec)
        if iu == 0:
            lx = 0.0
        zb = _splitter_z_base(lx) + 0.0155
        y_f = ly - 0.028
        y_b = max(1.78, y_f - 0.14)
        shelf_secs.append([
            (lx, y_f - 0.005, zb),
            (lx, y_f, zb + 0.003),
            (lx, y_f, zb + 0.011),
            (lx, y_f - 0.008, zb + 0.0135),
            (lx * 0.94, y_b, zb + 0.014),
            (lx * 0.94, y_b, zb),
        ])
    shelf = su.loft_sections(
        name="FrontSplitter_UpperShelf",
        sections=shelf_secs,
        mat=mat_carbon,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.75), ("v", 2, 0.75)],
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(shelf)

    # 3c. Dark Recessed Under-Chin Backing Channel (clamped strictly inside front bumper
    # width t*0.68 so ZERO black rectangle clips out the fender corner ahead of the tire!)
    chin_secs = []
    for iu in range(18):
        t = iu / 17.0
        lx, ly = _splitter_lead_xy(t * 0.68, spec)
        if iu == 0:
            lx = 0.0
        y_wall = ly - 0.088
        chin_secs.append([
            (lx, y_wall, 0.116),
            (lx, y_wall, 0.172),
        ])
    chin_wall = su.loft_sections(
        name="FrontSplitter_UnderChinSeal",
        sections=chin_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=False,
        subsurf=0,
        mirror_x=True,
        collection=collection,
        solidify=0.008,
    )
    objs.append(chin_wall)

    # 3d. Two tiny vertical splitter support strut pins visible in v1_center_grille.png (X = ±0.165)
    pin_x = 0.165
    pin_y = _prow_y(pin_x, 0.172, spec) - 0.022
    pin_secs = []
    for z in (0.126, 0.176):
        pin_secs.append([
            (pin_x - 0.0052, pin_y + 0.005, z),
            (pin_x + 0.0052, pin_y + 0.005, z),
            (pin_x + 0.0052, pin_y - 0.012, z),
            (pin_x - 0.0052, pin_y - 0.012, z),
        ])
    pins = su.loft_sections(
        name="FrontSplitter_CenterPins",
        sections=pin_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(pins)

    # 3e. Sleeker Low-Profile Outer Carbon Corner Endplate (fixed R3 vertical chimney tab!)
    ep_secs = []
    ep_raw = [
        (0.842, 0.104, 0.118),
        (0.874, 0.103, 0.123),
        (0.892, 0.102, 0.128),
        (0.897, 0.101, 0.131),
    ]
    ep_pts = [
        (ex, _prow_y(ex, 0.172, spec) + 0.016, z0, z1)
        for (ex, z0, z1) in ep_raw
    ]
    ep_pts.append((0.896, 1.692, 0.100, 0.125))
    for (ex, ey, z0, z1) in ep_pts:
        ep_secs.append([
            (ex - 0.005, ey, z0),
            (ex + 0.002, ey, z0 + 0.002),
            (ex + 0.002, ey, z1 - 0.002),
            (ex - 0.002, ey, z1),
            (ex - 0.005, ey, z1 - 0.004),
        ])
    endplate = su.loft_sections(
        name="FrontSplitter_Endplate",
        sections=ep_secs,
        mat=mat_carbon,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.72), ("v", 2, 0.72)],
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(endplate)

    # 3f. Small lower front-tire aero spat tucked cleanly beneath bumper sill
    spat_secs = []
    for sy, sz0 in [(1.725, 0.104), (1.695, 0.097), (1.672, 0.096)]:
        spat_secs.append([
            (0.765, sy, sz0),
            (0.868, sy, sz0),
            (0.868, sy, 0.116),
            (0.765, sy, 0.116),
        ])
    spat = su.loft_sections(
        name="FrontSplitter_TireSpat",
        sections=spat_secs,
        mat=mat_matte,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(spat)

    return objs


def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build complete front fascia (center grille, side intakes, carbon splitter)."""
    objs: list[Any] = []
    objs.extend(_build_center_grille(collection, mats, spec))
    objs.extend(_build_side_intakes(collection, mats, spec))
    objs.extend(_build_front_splitter(collection, mats, spec))
    return objs
