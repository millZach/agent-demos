"""Swept-back dual-DRL teardrop headlight assemblies (Blender 5.2.1 LTS).

Mirrored cleanly across X=0 and aligned directly to `body_shell.py` (#18)
and `src/car_spec.py`:
  - Bounds: abs_x=[0.655, 0.868], z=[0.535, 0.768], y~[1.495, 1.965]
  - Flush doubly-curved crystal-clear polycarbonate outer lens (`glass_lens_clear`,
    single-surface sheet matched to `studio-shaders` LightPath arch glass)
  - Crisp thin glossy-black perimeter gasket seal + stepped dark inner bucket
    (`trim_gloss_black` + `grille_matte_black`) sealing tightly to fender pocket
  - Twin iconic glowing cool-white J-hook LED DRL blades (`drl_white`) with
    sharp outer upward flick matching ref_view1_front.jpg & ref_hero_3q_front.jpg
  - Central compact projector lens optic with chamfered chrome-trimmed shroud
    (`projector_chrome` + clear dark glass dome) nestled between the DRL blades
  - 3 tiny recessed lower auxiliary mini-projector dots beneath the lower DRL blade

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
# Parametric Swept-Back Teardrop Fender Surface Patch (+X side)
# R9: Upper/outer crown y=1.48..1.82 100% locked to R7/R8 (+1.2mm flush!);
# lower-inner almond tip tucked strictly behind/above R9 Body_FrontBumper (#107)
# so ZERO black triangle pokes beneath the lip & ZERO red bridge crosses lens!
# ---------------------------------------------------------------------------
_INNER_EDGE_CTRL: list[tuple[float, float, float]] = [
    (0.654, 1.936, 0.574),
    (0.660, 1.912, 0.586),
    (0.668, 1.882, 0.598),
    (0.681, 1.820, 0.622),
    (0.707, 1.720, 0.661),
    (0.732, 1.620, 0.698),
    (0.756, 1.538, 0.723),
    (0.767, 1.478, 0.740),
]

# Outer edge (fender arch crest shoulder, v=1): upper 100% locked to R7/R8, clean tucked tip
_OUTER_EDGE_CTRL: list[tuple[float, float, float]] = [
    (0.680, 1.928, 0.576),
    (0.708, 1.898, 0.578),
    (0.742, 1.864, 0.580),
    (0.806, 1.811, 0.585),
    (0.836, 1.719, 0.608),
    (0.845, 1.618, 0.664),
    (0.842, 1.542, 0.701),
    (0.840, 1.481, 0.724),
]

_BF_CACHE: dict[int, Any] = {}


def _get_bf(spec: Any) -> Any:
    k = id(spec)
    if k not in _BF_CACHE:
        try:
            from src.parts import body_shell as _bs
            _BF_CACHE[k] = _bs._BodyField(spec)
        except Exception:
            _BF_CACHE[k] = None
    return _BF_CACHE[k]


def _vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vscale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _vcross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vnorm(a, fallback=(0.45, 0.62, 0.64)):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if l < 1e-9:
        return fallback
    return (a[0] / l, a[1] / l, a[2] / l)


def _eval_edge(ctrl: Sequence[tuple[float, float, float]], u: float, spec: Any) -> tuple[float, float, float]:
    p = spec.eval_spline(ctrl, max(0.0, min(1.0, u)), closed=False)
    return (float(p[0]), float(p[1]), float(p[2]))


def _lens_point_and_normal(u: float, v: float, spec: Any) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Evaluate outer polycarbonate lens point and outward unit normal at (u, v) in [0, 1]^2."""
    u_c = max(0.0, min(1.0, u))
    v_c = max(0.0, min(1.0, v))
    p_in = _eval_edge(_INNER_EDGE_CTRL, u_c, spec)
    p_out = _eval_edge(_OUTER_EDGE_CTRL, u_c, spec)

    # Slight rounded endcaps in Y/Z at nose (u=0) and upper brow (u=1)
    # Cross-section base blend
    base = (
        p_in[0] + (p_out[0] - p_in[0]) * v_c,
        p_in[1] + (p_out[1] - p_in[1]) * v_c,
        p_in[2] + (p_out[2] - p_in[2]) * v_c,
    )

    # Approximate outward fender normal via finite differences
    eps = 0.015
    u0, u1 = max(0.0, u_c - eps), min(1.0, u_c + eps)
    pu0 = _eval_edge(_INNER_EDGE_CTRL, u0, spec)
    pu1 = _eval_edge(_INNER_EDGE_CTRL, u1, spec)
    qo0 = _eval_edge(_OUTER_EDGE_CTRL, u0, spec)
    qo1 = _eval_edge(_OUTER_EDGE_CTRL, u1, spec)
    p_u_prev = _vadd(_vscale(pu0, 1.0 - v_c), _vscale(qo0, v_c))
    p_u_next = _vadd(_vscale(pu1, 1.0 - v_c), _vscale(qo1, v_c))
    du_vec = _vsub(p_u_next, p_u_prev)
    dv_vec = _vsub(p_out, p_in)
    n_vec = _vnorm(_vcross(dv_vec, du_vec))
    # Guarantee outward (+X, +Y, +Z) orientation
    if n_vec[0] * 0.45 + n_vec[1] * 0.55 + n_vec[2] * 0.70 < 0.0:
        n_vec = (-n_vec[0], -n_vec[1], -n_vec[2])

    # Pure flush lens surface strictly hugging TRUE R7/R9 Body_FrontFender (ZERO protrusion!)
    env_u = math.sin(u_c * math.pi) ** 0.65
    env_v = math.sin(v_c * math.pi)
    dome = -0.0015 * env_u * env_v
    pt = _vadd(base, _vscale(n_vec, dome))

    # Guarantee lower-inner nose never pokes forward through Body_FrontBumper (#104/#107)
    if u_c < 0.35:
        bf = _get_bf(spec)
        if bf is not None:
            y_bump = float(bf.front_nose_y(abs(pt[0]), pt[2]))
            if pt[1] > y_bump - 0.008:
                pt = (pt[0], y_bump - 0.008, pt[2])
    return pt, n_vec


def _uv_depth(u: float, v: float, depth: float, spec: Any) -> tuple[float, float, float]:
    """Point offset inward along local normal by `depth` meters (positive = deeper inside housing)."""
    pt, n_vec = _lens_point_and_normal(u, v, spec)
    return _vadd(pt, _vscale(n_vec, -depth))


def _perimeter_uv_loop(n_side: int = 16, n_cap: int = 6) -> list[tuple[float, float]]:
    """Closed CCW loop of (u, v) coordinates with gently rounded nose & top corners."""
    pts: list[tuple[float, float]] = []
    # Inner edge u: 0.03 -> 0.96, v=0
    for i in range(n_side):
        u = 0.03 + 0.93 * (i / n_side)
        pts.append((u, 0.0))
    # Top rounded brow arc u~0.96..1.00..0.95, v: 0 -> 1
    for i in range(n_cap + 1):
        t = i / n_cap
        ang = math.pi * (1.0 - t)
        v = 0.5 + 0.5 * math.cos(ang)
        u = 0.96 + 0.04 * math.sin(ang)
        pts.append((u, v))
    # Outer edge u: 0.95 -> 0.05, v=1
    for i in range(1, n_side + 1):
        u = 0.95 - 0.90 * (i / n_side)
        pts.append((u, 1.0))
    # Nose rounded tip arc u~0.05..0.00..0.03, v: 1 -> 0
    for i in range(1, n_cap):
        t = i / n_cap
        ang = math.pi * t
        v = 0.5 + 0.5 * math.cos(ang)
        u = 0.04 - 0.04 * math.sin(ang)
        pts.append((u, v))
    return pts


def _make_drl_blade(
    name: str,
    uv_ctrl: Sequence[tuple[float, float]],
    width_u: float,
    thickness: float,
    depth_front: float,
    mat_led: Any,
    mat_shroud: Any,
    collection: Any,
    spec: Any,
    n_samples: int = 20,
) -> list[Any]:
    """Build a crisp chamfered glowing LED DRL lightguide blade + recessed dark trough."""
    objs: list[Any] = []
    # Resample UV curve smoothly via Catmull-Rom
    uv3 = [(p[0], p[1], 0.0) for p in uv_ctrl]
    uv_dense = su.spline_resample(uv3, n_samples, closed=False)

    sections = []
    shroud_secs = []
    for i, (u, v, _) in enumerate(uv_dense):
        t = i / max(1, n_samples - 1)
        # Clean crisp uniform ribbon thickness (subtle soft end rounding, never wire-thin!)
        taper = 0.85 + 0.15 * math.sin(min(1.0, max(0.0, t)) * math.pi) ** 0.30
        hw_u = width_u * 0.5 * taper
        pt_c, n_c = _lens_point_and_normal(u, v, spec)
        # Compute local tangent in U direction on the lens surface for blade height axis
        du_eps = 0.008
        pt_up, _ = _lens_point_and_normal(min(1.0, u + du_eps), v, spec)
        pt_dn, _ = _lens_point_and_normal(max(0.0, u - du_eps), v, spec)
        h_dir = _vnorm(_vsub(pt_up, pt_dn), (0.0, -0.8, 0.6))
        # Make h_dir perpendicular to surface normal n_c
        dot_hn = h_dir[0] * n_c[0] + h_dir[1] * n_c[1] + h_dir[2] * n_c[2]
        h_dir = _vnorm(_vsub(h_dir, _vscale(n_c, dot_hn)), h_dir)

        c_front = _vadd(pt_c, _vscale(n_c, -depth_front))
        c_back = _vadd(pt_c, _vscale(n_c, -(depth_front + thickness)))
        hh = hw_u
        chamf = hh * 0.30
        sections.append([
            _vadd(c_front, _vscale(h_dir, -hh + chamf)),
            _vadd(_vadd(c_front, _vscale(n_c, -0.0020)), _vscale(h_dir, -hh)),
            _vadd(c_back, _vscale(h_dir, -hh)),
            _vadd(c_back, _vscale(h_dir, hh)),
            _vadd(_vadd(c_front, _vscale(n_c, -0.0020)), _vscale(h_dir, hh)),
            _vadd(c_front, _vscale(h_dir, hh - chamf)),
        ])

        # Dark backing diffuser shroud right behind blade for ultra-crisp edge contrast
        sh_f = _vadd(pt_c, _vscale(n_c, -(depth_front + 0.003)))
        sh_b = _vadd(pt_c, _vscale(n_c, -(depth_front + thickness + 0.008)))
        sh_h = hh * 1.45
        shroud_secs.append([
            _vadd(sh_f, _vscale(h_dir, -sh_h)),
            _vadd(sh_b, _vscale(h_dir, -sh_h)),
            _vadd(sh_b, _vscale(h_dir, sh_h)),
            _vadd(sh_f, _vscale(h_dir, sh_h)),
        ])

    blade_obj = su.loft_sections(
        name=name,
        sections=sections,
        mat=mat_led,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 0, 0.55), ("v", 5, 0.55)],
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(blade_obj)

    shroud_obj = su.loft_sections(
        name=f"{name}_Shroud",
        sections=shroud_secs,
        mat=mat_shroud,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )
    objs.append(shroud_obj)
    return objs


def _make_projector_unit(
    name: str,
    center: tuple[float, float, float],
    bezel_r: float,
    lens_r: float,
    depth: float,
    mat_bezel: Any,
    mat_dark: Any,
    mat_lens: Any,
    collection: Any,
    segments: int = 20,
    hex_shroud: bool = False,
    dome_scale: float = 0.25,
) -> list[Any]:
    """Compact dark smoked projector lens optic aimed cleanly forward (+Y)."""
    cx, cy, cz = center
    objs: list[Any] = []

    shroud_secs = []
    n_seg = 12 if hex_shroud else segments
    for ly, rad in [(-depth, bezel_r * 1.10), (-0.004, bezel_r * 1.02), (0.002, bezel_r * 0.94), (-0.002, lens_r * 1.02), (-depth * 0.6, lens_r * 0.95)]:
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            if hex_shroud:
                r_mod = rad * (0.94 + 0.07 * math.cos(4.0 * ang))
                sx = r_mod * 1.08 * math.cos(ang)
                sz = r_mod * 0.86 * math.sin(ang)
            else:
                sx = rad * math.cos(ang)
                sz = rad * math.sin(ang)
            ring.append((cx + sx, cy + ly, cz + sz))
        shroud_secs.append(ring)

    objs.append(
        su.loft_sections(
            name=f"{name}_Bezel",
            sections=shroud_secs,
            mat=mat_bezel,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("u", 2, 0.72)],
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    bowl_secs = []
    for ly, rad in [(-depth * 0.65, lens_r * 0.92), (-depth * 0.70, 0.0015)]:
        ring = [
            (cx + rad * math.cos(2.0 * math.pi * s / segments), cy + ly, cz + rad * math.sin(2.0 * math.pi * s / segments))
            for s in range(segments)
        ]
        bowl_secs.append(ring)
    objs.append(
        su.loft_sections(
            name=f"{name}_Bowl",
            sections=bowl_secs,
            mat=mat_dark,
            closed_u=False,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    dome_secs = []
    dome_h = max(0.002, lens_r * dome_scale)
    for frac, y_off in [(0.02, dome_h), (0.45, dome_h * 0.82), (0.78, dome_h * 0.48), (0.98, 0.0005), (1.00, -0.002)]:
        rad = lens_r * frac
        ring = [
            (cx + rad * math.cos(2.0 * math.pi * s / segments), cy + y_off, cz + rad * math.sin(2.0 * math.pi * s / segments))
            for s in range(segments)
        ]
        dome_secs.append(ring)
    objs.append(
        su.loft_sections(
            name=f"{name}_LensDome",
            sections=dome_secs,
            mat=mat_lens,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )
    return objs


def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build left & right swept-back dual-DRL teardrop headlight assemblies."""
    objs: list[Any] = []
    mat_glass = mats.get("glass_lens_clear")
    mat_drl = mats.get("drl_white")
    mat_chrome = mats.get("projector_chrome")
    mat_titanium = mats.get("interior_trim_silver", mats.get("wheel_barrel_dark"))
    mat_gloss = mats.get("trim_gloss_black")
    mat_matte = mats.get("grille_matte_black")
    mat_gunmetal = mats.get("wheel_barrel_dark", mat_gloss)

    # 1. Flush doubly-curved crystal-clear polycarbonate outer lens (single surface for LightPath glass)
    n_u, n_v = 26, 14
    lens_secs = []
    for iu in range(n_u):
        u = iu / (n_u - 1)
        row = []
        for iv in range(n_v):
            v = iv / (n_v - 1)
            # Gentle tip rounding without pinching full-width DRL ends
            tip_scale = math.sin(max(0.012, min(0.988, u)) * math.pi) ** 0.10
            ve = 0.5 + (v - 0.5) * tip_scale
            pt, _ = _lens_point_and_normal(u, ve, spec)
            row.append(pt)
        lens_secs.append(row)

    lens_obj = su.loft_sections(
        name="Headlight_OuterLens",
        sections=lens_secs,
        mat=mat_glass,
        closed_u=False,
        closed_v=False,
        subsurf=2,
        mirror_x=True,
        collection=collection,
        solidify=0.0,
    )
    objs.append(lens_obj)

    # 2. Matte-black flush perimeter gasket + continuous deep vertical shroud wall
    # (seals crimson fender recess walls completely WITHOUT raising the bucket floor!)
    perim_uv = _perimeter_uv_loop(n_side=16, n_cap=6)
    gasket_secs = []
    for (u, v) in perim_uv:
        pt, n_vec = _lens_point_and_normal(u, v, spec)
        pc, _ = _lens_point_and_normal(0.5, 0.5, spec)
        out_dir = _vsub(pt, pc)
        d_on = out_dir[0] * n_vec[0] + out_dir[1] * n_vec[1] + out_dir[2] * n_vec[2]
        out_dir = _vnorm(_vsub(out_dir, _vscale(n_vec, d_on)), (0.0, 0.0, 1.0))

        w_in = 0.005 + 0.0025 * v

        def _gp(dout: float, dnorm: float) -> tuple[float, float, float]:
            return _vadd(_vadd(pt, _vscale(out_dir, dout)), _vscale(n_vec, dnorm))

        # Ultra-flush razor-thin perimeter seal (<= +0.0mm above crimson fender crown!)
        gasket_secs.append([
            _gp(0.002, -0.022),
            _gp(0.000, -0.006),
            _gp(-0.001, -0.0020),
            _gp(-0.003, -0.0015),
            _gp(-w_in, -0.006),
            _gp(-w_in * 1.08, -0.022),
            _gp(-w_in * 1.08, -0.032),
            _gp(0.003, -0.032),
        ])

    gasket_obj = su.loft_sections(
        name="Headlight_GasketBezel",
        sections=gasket_secs,
        mat=mat_matte,
        closed_u=True,
        closed_v=True,
        subsurf=1,
        creases=[("v", 2, 0.72), ("v", 3, 0.72)],
        mirror_x=True,
        collection=collection,
        recalc_normals=True,
    )
    objs.append(gasket_obj)

    # 3. Medium Satin Titanium-Grey Stepped Interior Housing (`interior_trim_silver` #89)
    # Midway between R5 bright white-silver & R6 pitch-dark gunmetal!
    bucket_secs = []
    for iu in range(20):
        u = 0.01 + 0.98 * (iu / 19.0)
        row = []
        for iv in range(12):
            v = 0.01 + 0.98 * (iv / 11.0)
            depth = 0.028
            if 0.36 <= u <= 0.72 and 0.14 <= v <= 0.86:
                depth = 0.036
            if u < 0.24:
                depth = 0.026
            if v < 0.06 or u > 0.90:
                depth = min(depth, 0.012)
            row.append(_uv_depth(u, v, depth, spec))
        bucket_secs.append(row)

    bucket_obj = su.loft_sections(
        name="Headlight_InnerBucket",
        sections=bucket_secs,
        mat=mat_titanium,
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        solidify=0.006,
    )
    objs.append(bucket_obj)

    # 4. Medium Satin Titanium-Grey Sculpted Reflector Terraces
    shelf_secs = []
    for iv in range(12):
        v = 0.06 + 0.86 * (iv / 11.0)
        u_mid = 0.25 + 0.24 * v
        p0 = _uv_depth(u_mid - 0.020, v, 0.016, spec)
        p1 = _uv_depth(u_mid + 0.024, v, 0.021, spec)
        p2 = _uv_depth(u_mid + 0.024, v, 0.034, spec)
        p3 = _uv_depth(u_mid - 0.020, v, 0.034, spec)
        shelf_secs.append([p0, p1, p2, p3])
    objs.append(
        su.loft_sections(
            name="Headlight_DividerBaffle",
            sections=shelf_secs,
            mat=mat_titanium,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("v", 0, 0.65), ("v", 1, 0.55)],
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    ubrow_secs = []
    for iv in range(12):
        v = 0.06 + 0.84 * (iv / 11.0)
        u_mid = 0.66 + 0.24 * v
        ubrow_secs.append([
            _uv_depth(u_mid - 0.030, v, 0.017, spec),
            _uv_depth(u_mid + 0.018, v, 0.022, spec),
            _uv_depth(u_mid + 0.018, v, 0.034, spec),
            _uv_depth(u_mid - 0.030, v, 0.034, spec),
        ])
    objs.append(
        su.loft_sections(
            name="Headlight_UpperReflector",
            sections=ubrow_secs,
            mat=mat_titanium,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("v", 0, 0.60)],
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # 5. Bold Smooth Parallel White LED DRL Blades — 100% unobstructed above R9 bumper lip
    # (u shifted smoothly for tucked R9 tip: identical world Z=0.602..0.604 & 0.697..0.701!)
    lower_drl_uv = [
        (0.240, 0.110),
        (0.305, 0.295),
        (0.370, 0.500),
        (0.435, 0.705),
        (0.495, 0.865),
    ]
    objs.extend(
        _make_drl_blade(
            name="Headlight_DRL_Lower",
            uv_ctrl=lower_drl_uv,
            width_u=0.0185,
            thickness=0.009,
            depth_front=0.006,
            mat_led=mat_drl,
            mat_shroud=mat_gunmetal,
            collection=collection,
            spec=spec,
            n_samples=22,
        )
    )

    upper_drl_uv = [
        (0.735, 0.105),
        (0.770, 0.290),
        (0.805, 0.500),
        (0.838, 0.695),
        (0.865, 0.835),
    ]
    objs.extend(
        _make_drl_blade(
            name="Headlight_DRL_Upper",
            uv_ctrl=upper_drl_uv,
            width_u=0.0170,
            thickness=0.009,
            depth_front=0.006,
            mat_led=mat_drl,
            mat_shroud=mat_gunmetal,
            collection=collection,
            spec=spec,
            n_samples=20,
        )
    )

    # 6. Subtle Smoked Gunmetal Central Projector Shroud (centered cleanly between DRL blades)
    main_center = _uv_depth(0.610, 0.470, 0.024, spec)
    objs.extend(
        _make_projector_unit(
            name="Headlight_MainProjector",
            center=main_center,
            bezel_r=0.032,
            lens_r=0.020,
            depth=0.018,
            mat_bezel=mat_gunmetal,
            mat_dark=mat_matte,
            mat_lens=mat_gloss,
            collection=collection,
            segments=20,
            hex_shroud=True,
            dome_scale=0.14,
        )
    )

    # 7. Subtle Lower Auxiliary Mini-Optics tucked cleanly inside R9 lower pocket
    aux_specs = [
        (0.110, 0.300),
        (0.160, 0.520),
        (0.220, 0.720),
    ]
    for idx, (au, av) in enumerate(aux_specs):
        ac = _uv_depth(au, av, 0.020, spec)
        objs.extend(
            _make_projector_unit(
                name=f"Headlight_AuxOptic_{idx+1}",
                center=ac,
                bezel_r=0.0105,
                lens_r=0.0068,
                depth=0.012,
                mat_bezel=mat_gunmetal,
                mat_dark=mat_matte,
                mat_lens=mat_gloss,
                collection=collection,
                segments=14,
                hex_shroud=False,
                dome_scale=0.14,
            )
        )

    return objs
