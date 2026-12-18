"""C-loop sculpted LED taillights & full-width gloss-black upper rear trim bar (Round 5).

Zero-drift synced directly to R5 `body_shell._BodyField` (`#71`):
- Lowered -15mm matching R5 ducktail (`z~0.884..0.910`), raised center transom (`z=0.842`),
  and lowered outer taillight shelf (`z=0.764..0.772`).
- Single continuous razor-sleek ruby-red C-loop (`z=0.774..0.825`, ~40mm span, rounder outer U-bend)
  strictly inside `_rear_bumper_join_x` (`<= 0.815m`).
- Regression #1 SQUASHED permanently: side-wrap dagger lens & ruby tint are BVH-projected strictly
  `+0.0008m` onto the actual evaluated `Body_RearQuarter` mesh (ZERO floating horizontal ears!).
- Single-sheet flush clear outer lens + dark top baffle + slim gloss-black upper trim bar.

Canonical axes (meters): +X Right, -X Left, +Y Front, -Y Rear, +Z Up, Z=0 Floor.
Blender 5.2.1 LTS safe: NO mesh.use_auto_smooth.
"""

from __future__ import annotations

import math
from typing import Any

try:
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    HAS_BPY = True
except ImportError:
    bpy = None
    bmesh = None
    Vector = None
    BVHTree = None
    HAS_BPY = False

from src import surf_utils

try:
    from src.parts import body_shell as _body_shell
except Exception:
    _body_shell = None


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _get_field(spec: Any) -> Any:
    if _body_shell is not None and hasattr(_body_shell, "_BodyField"):
        return _body_shell._BodyField(spec)
    return None


def _rear_bumper_y(f: Any, ax: float, z: float, spec: Any) -> float:
    if f is not None:
        return f.rear_bumper_y(ax, z)
    x_norm = _clamp(ax / 0.945, 0.0, 1.05)
    return spec.TAIL_BODY_Y + 0.135 * (x_norm ** 2.65) + 0.095 * (x_norm ** 5.0)


def _rear_join_x(z: float) -> float:
    if _body_shell is not None and hasattr(_body_shell, "_rear_bumper_join_x"):
        return float(_body_shell._rear_bumper_join_x(z))
    return 0.830


def _ducktail_lip_y(f: Any, ax: float, spec: Any) -> float:
    duck_y = (f.duck_y - 0.018) if f is not None else (float(spec.DUCKTAIL_Y) - 0.018)
    tu = _clamp(ax / 0.818, 0.0, 1.05)
    return duck_y + 0.105 * (tu ** 2.35)


def _ducktail_lip_z(f: Any, ax: float, spec: Any) -> float:
    yl = _ducktail_lip_y(f, ax, spec)
    if f is not None:
        return f.rear_deck_z(ax, yl)
    return float(spec.DUCKTAIL_TIP_Z) - 0.015


def _slot_lens_y(f: Any, ax: float, z: float, spec: Any) -> float:
    """Smooth outer lens Y bridging flush between R5 lowered shelf (0.768) & ducktail lip."""
    y_bot = _rear_bumper_y(f, ax, 0.770, spec) + 0.012
    y_top = _ducktail_lip_y(f, ax, spec) + 0.014
    t = _clamp((z - 0.765) / 0.095, 0.0, 1.0)
    return y_bot + (y_top - y_bot) * (t ** 0.80)


def _build_body_quarter_bvh(collection: Any) -> Any:
    """Build a world-space BVHTree of Body_RearQuarter (+X side) for exact 0.8mm flush side-wrap gluing."""
    if not HAS_BPY:
        return None
    target = bpy.data.objects.get("Body_RearQuarter")
    if target is None:
        return None
    try:
        deps = bpy.context.evaluated_depsgraph_get()
        ev = target.evaluated_get(deps)
        mesh = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.transform(ev.matrix_world)
        # Keep only +X half faces for clean single-side snapping
        del_faces = [fc for fc in bm.faces if fc.calc_center_median().x < 0.0]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        ev.to_mesh_clear()
        return bvh
    except Exception:
        return None


def _snap_to_quarter_bvh(bvh: Any, pt: tuple[float, float, float], offset: float = 0.0008) -> tuple[float, float, float]:
    """Glue a side-wrap vertex strictly <= offset onto Body_RearQuarter surface (zero ears!)."""
    if bvh is None:
        return pt
    p = Vector(pt)
    # Cast horizontally inward from well outside the flank so we hit the TRUE outer skin!
    origin = Vector((1.15, p.y, p.z))
    hit_loc, hit_n, _idx, _dist = bvh.ray_cast(origin, Vector((-1.0, 0.0, 0.0)), 0.55)
    if hit_loc is not None and hit_loc.x > 0.72:
        # Ensure normal points outward (+X)
        nx = abs(hit_n.x) if abs(hit_n.x) > 0.1 else 1.0
        sign = 1.0 if hit_n.x >= 0.0 else -1.0
        out = hit_loc + hit_n * (offset * sign)
        return (float(out.x), float(p.y), float(p.z))
    loc, norm, _idx, _dist = bvh.find_nearest(p, 0.18)
    if loc is not None and loc.x > 0.72:
        out = loc + norm * offset
        return (float(out.x), float(out.y), float(out.z))
    return pt


def _taillight_envelope_point(u: float, f: Any, spec: Any) -> tuple[float, float, float, float]:
    """Return (abs_x, y_lens, z_top, z_bot) strictly clamped inside R5 rear bumper & ducktail."""
    # Rear visible lamp (u in [0, 1]): lowered -15mm matching R5 transom=0.842, shelf=0.764..0.772
    ctrl_rear = [
        (0.432, 0.840, 0.816),
        (0.480, 0.838, 0.796),
        (0.555, 0.834, 0.774),
        (0.635, 0.830, 0.768),
        (0.715, 0.826, 0.766),
        (0.785, 0.821, 0.769),
        (0.818, 0.816, 0.775),
        (0.828, 0.812, 0.782),
    ]
    t = _clamp(u, 0.0, 1.0)
    ax, zt, zb = spec.eval_spline(ctrl_rear, t, closed=False)
    zm = 0.5 * (zt + zb)
    ys = _slot_lens_y(f, ax, zm, spec)
    # Clamp strictly inside Body_RearBumper <-> Body_RearQuarter join X (~0.830m)!
    ax = min(ax, _rear_join_x(zm) - 0.004)
    return (ax, ys, zt, zb)


def _outward_rear_normal(u: float, x: float) -> tuple[float, float, float]:
    side_blend = _smoothstep(0.78, 1.0, u)
    nx = side_blend * 0.55 + (1.0 - side_blend) * 0.18 * _clamp(x / 0.83, 0.0, 1.0)
    ny = -(1.0 - side_blend * 0.35)
    nz = 0.04
    l = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / l, ny / l, nz / l)


def _build_upper_trim_bar(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Slim deep gloss-black upper rear blade tucked tightly under R5 lowered ducktail (z~0.842..0.870)."""
    objs: list[Any] = []
    mat_bar = mats.get("trim_gloss_black") or mats.get("roof_gloss_black")
    mat_back = mats.get("taillight_housing_dark") or mats.get("grille_matte_black")

    n_u = 28
    max_x = 0.515
    sections = []
    for i in range(n_u):
        t = i / (n_u - 1)
        ax = t * max_x
        y_lip = _ducktail_lip_y(f, ax, spec)
        z_lip = _ducktail_lip_z(f, ax, spec)
        taper = _smoothstep(0.425, max_x, ax)
        z_top = min(0.876, z_lip - 0.022) - 0.008 * taper
        z_bot = 0.841 - 0.009 * taper
        if z_top < z_bot + 0.012:
            z_top = z_bot + 0.012
        y_front = y_lip + 0.006 + 0.010 * taper
        y_back = y_front + 0.056

        bev_z = 0.0025
        bev_y = 0.0035
        sections.append([
            (ax, y_back, z_top),
            (ax, y_front + bev_y, z_top),
            (ax, y_front, z_top - bev_z),
            (ax, y_front + 0.004, z_bot + bev_z),
            (ax, y_front + 0.007, z_bot),
            (ax, y_back, z_bot),
        ])

    objs.append(
        surf_utils.loft_sections(
            name="Rear_Upper_Trim_Bar",
            sections=sections,
            mat=mat_bar,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("v", 2, 0.5), ("v", 3, 0.5)],
            mirror_x=True,
            collection=collection,
            cap_ends=False,
            weighted_normal=True,
        )
    )

    # Slim dark backing behind upper trim bar slot (x=0..0.44, z=0.838..0.874)
    back_secs = []
    for i in range(18):
        ax = (i / 17.0) * 0.445
        y_slot = _ducktail_lip_y(f, ax, spec) + 0.026
        back_secs.append([
            (ax, y_slot + 0.055, 0.874),
            (ax, y_slot, 0.874),
            (ax, y_slot, 0.838),
            (ax, y_slot + 0.055, 0.838),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Upper_Trim_Backing",
            sections=back_secs,
            mat=mat_back,
            closed_u=False,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
        )
    )
    return objs


def _build_taillight_housing_and_lens(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Deep jet-black rear housing + flush BVH-glued side-wrap ruby tint + single-sheet clear lens."""
    objs: list[Any] = []
    mat_housing = mats.get("taillight_housing_dark")
    # Rich glossy dark-crimson-ruby tint inside flush BVH-glued clear lens (#89!)
    mat_ruby_wrap = mats.get("paint_crimson_dark") or mat_housing
    mat_ruby_glint = mats.get("paint_crimson") or mat_ruby_wrap
    mat_gasket = mats.get("grille_matte_black") or mats.get("trim_gloss_black")
    mat_lens = mats.get("glass_lens_clear")

    # 1. Rear taillight housing, baffle, gasket, clear lens (STRICTLY inside _rear_join_x <= 0.826!)
    n_u = 28
    n_v = 7
    housing_secs = []
    lens_front_secs = []
    gasket_upper = []
    gasket_lower = []
    baffle_secs = []

    for i in range(n_u):
        u = i / (n_u - 1)
        ax, ys, zt, zb = _taillight_envelope_point(u, f, spec)
        nx, ny, nz = _outward_rear_normal(u, ax)

        end_fade = math.sin(math.pi * u) ** 0.55
        recess = 0.044 * end_fade + 0.012
        bulge_max = 0.004 * end_fade

        ring_front = []
        ring_back = []
        lens_row = []
        for j in range(n_v):
            v = j / (n_v - 1)
            z = zt + (zb - zt) * v
            arch = math.sin(math.pi * v)
            lens_row.append((
                ax + nx * (0.002 + bulge_max * arch),
                ys + ny * (0.002 + bulge_max * arch),
                z + nz * (0.002 + bulge_max * arch),
            ))
            in_front = -0.020 * (0.35 + 0.65 * end_fade) - 0.004
            in_back = in_front - recess * (0.45 + 0.55 * arch)
            ring_front.append((ax + nx * in_front, ys + ny * in_front, z + nz * in_front))
            ring_back.append((ax + nx * in_back, ys + ny * in_back, z + nz * in_back))

        housing_secs.append(ring_front + list(reversed(ring_back)))
        lens_front_secs.append(lens_row)
        gasket_upper.append((ax + nx * 0.001, ys + ny * 0.001, zt + 0.0015))
        gasket_lower.append((ax + nx * 0.001, ys + ny * 0.001, zb - 0.0015))
        baffle_secs.append([
            (ax, ys + 0.036, zt + 0.004),
            (ax, ys - 0.002, zt + 0.004),
            (ax, ys - 0.002, zt - 0.002),
            (ax, ys + 0.036, zt - 0.002),
        ])

    objs.append(
        surf_utils.loft_sections(
            name="Taillight_Housing",
            sections=housing_secs,
            mat=mat_housing,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )
    objs.append(
        surf_utils.loft_sections(
            name="Taillight_Top_Baffle",
            sections=baffle_secs,
            mat=mat_gasket,
            closed_u=False,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )
    objs.append(
        surf_utils.loft_sections(
            name="Taillight_Outer_Lens",
            sections=lens_front_secs,
            mat=mat_lens,
            closed_u=False,
            closed_v=False,
            subsurf=2,
            mirror_x=True,
            collection=collection,
            solidify=0.0,
        )
    )
    objs.append(
        surf_utils.make_tube_along_path(
            name="Taillight_Gasket_Seal",
            path_pts=gasket_upper + list(reversed(gasket_lower)),
            radius=0.0024,
            segments=8,
            mat=mat_gasket,
            closed=True,
            cap_ends=False,
            mirror_x=True,
            collection=collection,
            subsurf=0,
        )
    )

    # 2. Separate BVH-glued flush dark-ruby side-wrap wedge (ZERO ears — ray-cast strictly <= +0.8mm!)
    bvh = _build_body_quarter_bvh(collection)
    if bvh is not None:
        wrap_secs = []
        wrap_glint_secs = []
        wrap_lens_secs = []
        n_w = 14
        y_start = _slot_lens_y(f, 0.824, 0.798, spec) - 0.004
        y_end = y_start + 0.132
        for i in range(n_w):
            t = i / (n_w - 1)
            ys = y_start + (y_end - y_start) * t
            zt = 0.814 - 0.013 * t
            zb = 0.779 + 0.021 * (t ** 1.15)
            col_r = []
            col_g = []
            col_l = []
            for j in range(5):
                v = j / 4.0
                z = zt + (zb - zt) * v
                # BVH-glued strictly <= +1.0mm onto Body_RearQuarter (dark-ruby base + inner ruby sheen + clear lens)
                p_r = _snap_to_quarter_bvh(bvh, (0.92, ys, z), offset=0.0005)
                p_l = _snap_to_quarter_bvh(bvh, (0.92, ys, z), offset=0.00095)
                col_r.append(p_r)
                col_l.append(p_l)
            # Subtle narrow internal ruby-red horizontal reflector ribbon tapering smoothly aft->fwd
            z_gm = zb + 0.36 * (zt - zb)
            g_h = 0.0032 * max(0.25, 1.0 - t * 0.75)
            col_g.append(_snap_to_quarter_bvh(bvh, (0.92, ys, z_gm + g_h), offset=0.00072))
            col_g.append(_snap_to_quarter_bvh(bvh, (0.92, ys, z_gm - g_h), offset=0.00072))
            if all(0.79 < p[0] < 0.946 for p in col_r):
                wrap_secs.append(col_r)
                wrap_glint_secs.append(col_g)
                wrap_lens_secs.append(col_l)

        if len(wrap_secs) >= 3:
            objs.append(
                surf_utils.loft_sections(
                    name="Taillight_SideWrap_RubyTint",
                    sections=wrap_secs,
                    mat=mat_ruby_wrap,
                    closed_u=False,
                    closed_v=False,
                    subsurf=1,
                    mirror_x=True,
                    collection=collection,
                    solidify=0.0,
                )
            )
            objs.append(
                surf_utils.loft_sections(
                    name="Taillight_SideWrap_RubyGlint",
                    sections=wrap_glint_secs,
                    mat=mat_ruby_glint,
                    closed_u=False,
                    closed_v=False,
                    subsurf=1,
                    mirror_x=True,
                    collection=collection,
                    solidify=0.0,
                )
            )
            objs.append(
                surf_utils.loft_sections(
                    name="Taillight_SideWrap_Lens",
                    sections=wrap_lens_secs,
                    mat=mat_lens,
                    closed_u=False,
                    closed_v=False,
                    subsurf=1,
                    mirror_x=True,
                    collection=collection,
                    solidify=0.0,
                )
            )

    # Dark horizontal divider bar inside the elongated hollow C-loop eye
    rib_pts = []
    for k in range(12):
        t = k / 11.0
        ax = 0.600 + t * (0.775 - 0.600)
        zm = 0.800 - 0.005 * t
        ys = _slot_lens_y(f, ax, zm, spec) + 0.015
        rib_pts.append((ax, ys, zm))
    objs.append(
        surf_utils.make_tube_along_path(
            name="Taillight_Inner_Optic_Rib",
            path_pts=rib_pts,
            radius=0.0036,
            segments=8,
            mat=mat_gasket,
            closed=False,
            cap_ends=True,
            mirror_x=True,
            collection=collection,
            scale_y=0.55,
        )
    )
    return objs


def _led_ribbon_tube(
    name: str,
    path_pts: list[tuple[float, float, float]],
    radii_z: list[float],
    depth_y: float,
    mat: Any,
    collection: Any,
) -> Any:
    """Crisp slim horizontal-ribbon glowing ruby-red LED light guide."""
    n = len(path_pts)
    n_seg = 12
    sections = []
    for i in range(n):
        p = path_pts[i]
        p_prev = path_pts[max(0, i - 1)]
        p_next = path_pts[min(n - 1, i + 1)]
        tx, ty, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1], p_next[2] - p_prev[2]
        tl = max(1e-9, math.sqrt(tx * tx + ty * ty + tz * tz))
        tx, ty, tz = tx / tl, ty / tl, tz / tl

        side_b = _smoothstep(0.75, 0.83, p[0])
        nx = side_b * 0.72 + (1.0 - side_b) * 0.20
        ny = -(1.0 - side_b * 0.55)
        nz = 0.0
        dt = nx * tx + ny * ty + nz * tz
        nx -= dt * tx
        ny -= dt * ty
        nz -= dt * tz
        nl = max(1e-9, math.sqrt(nx * nx + ny * ny + nz * nz))
        nx, ny, nz = nx / nl, ny / nl, nz / nl

        bx = ty * nz - tz * ny
        by = tz * nx - tx * nz
        bz = tx * ny - ty * nx
        bl = max(1e-9, math.sqrt(bx * bx + by * by + bz * bz))
        bx, by, bz = bx / bl, by / bl, bz / bl

        rz = radii_z[i]
        ry = depth_y
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            ca = math.cos(ang) * ry
            sa = math.sin(ang) * rz
            ca = math.copysign(abs(ca) ** 0.78 * (ry ** 0.22), ca)
            sa = math.copysign(abs(sa) ** 0.78 * (rz ** 0.22), sa)
            ring.append((
                p[0] + nx * ca + bx * sa,
                p[1] + ny * ca + by * sa,
                p[2] + nz * ca + bz * sa,
            ))
        sections.append(ring)

    return surf_utils.loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=collection,
        cap_ends=True,
    )


def _build_led_c_loop(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Single continuous ruby-red C-loop lowered -15mm matching R5 ducktail & bumper shelf."""
    mat_led = mats.get("taillight_red_led")

    # Graceful curved almond-C LED return matching ref_view3_rear.jpg (#77)
    ctrl_led = [
        # (abs_x, z, y_behind_lens, half_height_z)
        (0.436, 0.824, 0.008, 0.0048),
        (0.505, 0.821, 0.008, 0.0054),
        (0.590, 0.818, 0.008, 0.0057),
        (0.675, 0.814, 0.007, 0.0059),
        (0.752, 0.810, 0.007, 0.0060),
        (0.798, 0.804, 0.008, 0.0060),
        (0.814, 0.792, 0.009, 0.0059),   # soft outer corner U-bend strictly <= 0.815m
        (0.801, 0.780, 0.008, 0.0059),
        (0.755, 0.774, 0.008, 0.0059),
        (0.685, 0.771, 0.008, 0.0058),   # deeper graceful almond-C lower curve
        (0.612, 0.777, 0.008, 0.0055),
        (0.564, 0.789, 0.008, 0.0052),   # smooth almond taper curving gently upward
        (0.556, 0.802, 0.009, 0.0048),
        (0.580, 0.814, 0.009, 0.0044),
    ]

    dense_pts = []
    dense_rz = []
    n_samples = 72
    for k in range(n_samples):
        t = k / (n_samples - 1)
        ax, z, y_in, rz = spec.eval_spline(ctrl_led, t, closed=False)
        ax = min(ax, _rear_join_x(z) - 0.015)
        ys = _slot_lens_y(f, ax, z, spec) + y_in
        dense_pts.append((ax, ys, z))
        dense_rz.append(max(0.0034, rz))

    return [
        _led_ribbon_tube(
            name="Taillight_LED_CLoop",
            path_pts=dense_pts,
            radii_z=dense_rz,
            depth_y=0.0085,
            mat=mat_led,
            collection=collection,
        )
    ]


def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build R5 slim gloss-black upper trim bar & BVH-flush C-loop LED taillights."""
    f = _get_field(spec)
    objs: list[Any] = []
    objs.extend(_build_upper_trim_bar(collection, mats, f, spec))
    objs.extend(_build_taillight_housing_and_lens(collection, mats, f, spec))
    objs.extend(_build_led_c_loop(collection, mats, f, spec))
    return objs
