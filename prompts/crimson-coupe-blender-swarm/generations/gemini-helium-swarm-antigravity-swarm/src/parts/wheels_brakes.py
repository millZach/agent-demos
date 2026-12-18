"""Wheels, tires, cross-drilled brake rotors, canary-yellow calipers, arch liners, and underbody pan.

Round 2 sculpted forged-wheel polish:
- Unified 10-ring sculpted concave hub bowl with deep 5-petal clover scallops and
  REAL 3D recessed lug-bolt pockets (eliminating flat pentagon & floating O-ring artifacts).
- Seamless forged 5-twin-spoke Y-split geometry with wider machined bright faces (13.6mm mid-arm),
  8-point beveled profile, softer liquid-aluminum creases (0.56), Subsurf 2, and tucked root fillet
  (eliminating pinched Y-crotch step seams).
- Bolder cross-drilled perforation arcs (14 x 4 = 56 dark recessed holes) + floating hat bobbins.
- Sculpted monoblock canary-yellow calipers with crisp shoulder creases and realistic pad-bridge
  slot/hardware (front 3 o'clock -Y, rear 9 o'clock +Y + compact dark rear EPB at 2:30).
- Auto-synced parametrically to spec.WHEEL_SPEC / spec.WHEEL_CENTERS / spec.UNDERBODY_Z.

Required interface:
    build(collection, mats, spec) -> list[bpy.types.Object]
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import bpy
import bmesh

from src import surf_utils


# ---------------------------------------------------------------------------
# Internal Geometry Utilities (Blender 5.2 safe, outward normals, no auto_smooth)
# ---------------------------------------------------------------------------
def _create_wheel_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat: Any,
    collection: Any,
    subsurf: int = 0,
    sharp_angle: float | None = None,
    weighted_normal: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    surf_utils.link_obj(obj, collection)
    surf_utils.smooth_shade(obj)
    surf_utils.assign_material(obj, mat)

    if sharp_angle is not None:
        surf_utils.set_sharp_edges_by_angle(obj, sharp_angle)
    if subsurf > 0:
        surf_utils.add_subsurf(obj, levels=subsurf, render_levels=subsurf)
    if weighted_normal:
        surf_utils.add_weighted_normal(obj, weight=50, keep_sharp=True)
    return obj


def _revolve_profile_x(
    name: str,
    profile_xr: Sequence[tuple[float, float]],
    segments: int,
    sx_sign: float,
    center_xyz: tuple[float, float, float],
    mat: Any,
    collection: Any,
    closed_profile: bool = True,
    flatten_floor: bool = False,
    tread_groove_fn: Any = None,
    crease_indices: Sequence[tuple[int, float]] | None = None,
    subsurf: int = 0,
    sharp_angle: float | None = None,
    weighted_normal: bool = False,
) -> bpy.types.Object:
    """Revolve an (lx, r) profile around the axle X axis at center_xyz."""
    cx, cy, cz = center_xyz
    bm = bmesh.new()
    n_p = len(profile_xr)
    rings: list[list[bmesh.types.BMVert]] = []

    for s in range(segments):
        theta = (2.0 * math.pi * s) / segments
        ct = math.cos(theta)
        st = math.sin(theta)
        row: list[bmesh.types.BMVert] = []
        for pi, (lx, r) in enumerate(profile_xr):
            rr = r
            xx = lx
            if tread_groove_fn is not None:
                dr, dx = tread_groove_fn(pi, lx, r, theta)
                rr += dr
                xx += dx
            # theta=0 -> -Y (3 o'clock from -X), theta=90 -> +Z (12 o'clock)
            ly = -rr * ct
            lz = rr * st
            wx = cx + sx_sign * xx
            wy = cy + ly
            wz = cz + lz
            if flatten_floor and wz < 0.0040:
                crush = max(0.0, 0.0040 - wz)
                wz = 0.0
                bulge_sign = 1.0 if lx >= 0.0 else -1.0
                edge_frac = min(1.0, abs(lx) / 0.12)
                wx += sx_sign * bulge_sign * crush * 0.45 * edge_frac
            row.append(bm.verts.new((wx, wy, wz)))
        rings.append(row)

    bm.verts.index_update()
    p_max = n_p if closed_profile else (n_p - 1)
    for s in range(segments):
        s1 = (s + 1) % segments
        for pi in range(p_max):
            p1 = (pi + 1) % n_p
            v00 = rings[s][pi]
            v10 = rings[s1][pi]
            v11 = rings[s1][p1]
            v01 = rings[s][p1]
            try:
                bm.faces.new((v00, v10, v11, v01))
            except ValueError:
                pass

    if crease_indices:
        layer = bm.edges.layers.float.get("crease_edge")
        if layer is None:
            layer = bm.edges.layers.float.new("crease_edge")
        crease_map = {idx: w for idx, w in crease_indices}
        for s in range(segments):
            s1 = (s + 1) % segments
            for pi, w in crease_map.items():
                if 0 <= pi < n_p:
                    e = bm.edges.get((rings[s][pi], rings[s1][pi]))
                    if e is not None:
                        e[layer] = max(e[layer], w)

    return _create_wheel_mesh_obj(
        name=name,
        bm=bm,
        mat=mat,
        collection=collection,
        subsurf=subsurf,
        sharp_angle=sharp_angle,
        weighted_normal=weighted_normal,
    )


def _add_local_cyl_to_bm(
    bm: bmesh.types.BMesh,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    lx0: float,
    lx1: float,
    ly_c: float,
    lz_c: float,
    radius: float,
    segments: int = 12,
    cap_front: bool = True,
    cap_back: bool = True,
) -> None:
    cx, cy, cz = center_xyz
    r0: list[bmesh.types.BMVert] = []
    r1: list[bmesh.types.BMVert] = []
    for s in range(segments):
        a = (2.0 * math.pi * s) / segments
        dy = math.cos(a) * radius
        dz = math.sin(a) * radius
        r0.append(bm.verts.new((cx + sx_sign * lx0, cy + ly_c + dy, cz + lz_c + dz)))
        r1.append(bm.verts.new((cx + sx_sign * lx1, cy + ly_c + dy, cz + lz_c + dz)))
    for s in range(segments):
        s1 = (s + 1) % segments
        try:
            bm.faces.new((r0[s], r0[s1], r1[s1], r1[s]))
        except ValueError:
            pass
    if cap_back:
        try:
            bm.faces.new(list(reversed(r0)))
        except ValueError:
            pass
    if cap_front:
        try:
            bm.faces.new(r1)
        except ValueError:
            pass


def _add_annulus_to_bm(
    bm: bmesh.types.BMesh,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    lx0: float,
    lx1: float,
    ly_c: float,
    lz_c: float,
    r_inner: float,
    r_outer: float,
    segments: int = 18,
) -> None:
    cx, cy, cz = center_xyz
    v_in0, v_in1, v_out0, v_out1 = [], [], [], []
    for s in range(segments):
        a = (2.0 * math.pi * s) / segments
        ca, sa = math.cos(a), math.sin(a)
        v_in0.append(bm.verts.new((cx + sx_sign * lx0, cy + ly_c + ca * r_inner, cz + lz_c + sa * r_inner)))
        v_in1.append(bm.verts.new((cx + sx_sign * lx1, cy + ly_c + ca * r_inner, cz + lz_c + sa * r_inner)))
        v_out0.append(bm.verts.new((cx + sx_sign * lx0, cy + ly_c + ca * r_outer, cz + lz_c + sa * r_outer)))
        v_out1.append(bm.verts.new((cx + sx_sign * lx1, cy + ly_c + ca * r_outer, cz + lz_c + sa * r_outer)))
    for s in range(segments):
        s1 = (s + 1) % segments
        for quad in (
            (v_out0[s], v_out0[s1], v_out1[s1], v_out1[s]),
            (v_in0[s1], v_in0[s], v_in1[s], v_in1[s1]),
            (v_out1[s], v_out1[s1], v_in1[s1], v_in1[s]),
            (v_in0[s], v_in0[s1], v_out0[s1], v_out0[s]),
        ):
            try:
                bm.faces.new(quad)
            except ValueError:
                pass


# ---------------------------------------------------------------------------
# 1. Low-Profile Performance Tire (with 4 crisp circumferential grooves & contact patch)
# ---------------------------------------------------------------------------
def _build_tire(
    tag: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    tire_r: float,
    tire_w: float,
    rim_r: float,
    rim_w: float,
    is_rear: bool,
    mat: Any,
    collection: Any,
) -> bpy.types.Object:
    hw = tire_w * 0.5
    rhw = rim_w * 0.5
    sw_h = max(0.042, tire_r - rim_r)

    bead_r = rim_r - 0.005
    bead_x = rhw - 0.008

    tread_hw = hw * (0.87 if is_rear else 0.85)
    g_fracs = (-0.60, -0.20, 0.20, 0.60)
    g_half_w = 0.0072 if is_rear else 0.0058
    g_depth = 0.0095 if is_rear else 0.0085

    def _sidewall_half(sign: float) -> list[tuple[float, float]]:
        return [
            (sign * (rhw - 0.014), bead_r - 0.004),
            (sign * (rhw + 0.001), rim_r - 0.002),
            # Molded rim-protector ridge hugging outside silver rim flange
            (sign * (rhw + 0.0085), rim_r + 0.0055),
            (sign * (rhw + 0.0072), rim_r + 0.0105),
            (sign * (rhw + 0.0038), rim_r + sw_h * 0.28),
            (sign * (hw - 0.0004), rim_r + sw_h * 0.50),
            (sign * (hw - 0.0015), rim_r + sw_h * 0.70),
            (sign * (hw - 0.0068), rim_r + sw_h * 0.86),
            (sign * (tread_hw + 0.011), tire_r - 0.0065),
            (sign * (tread_hw + 0.004), tire_r - 0.0020),
            (sign * tread_hw, tire_r - 0.0004),
        ]

    tread_pts: list[tuple[float, float]] = []
    groove_centers = [f * tread_hw for f in g_fracs]
    cur_x = -tread_hw
    for gc in groove_centers:
        gl = gc - g_half_w
        gr = gc + g_half_w
        for frac in (0.25, 0.65, 1.0):
            xx = cur_x + (gl - cur_x) * frac
            crown = -0.0016 * (xx / tread_hw) ** 2
            tread_pts.append((xx, tire_r + crown))
        crown_c = -0.0016 * (gc / tread_hw) ** 2
        tread_pts.append((gl + g_half_w * 0.24, tire_r + crown_c - g_depth))
        tread_pts.append((gr - g_half_w * 0.24, tire_r + crown_c - g_depth))
        tread_pts.append((gr, tire_r + crown_c))
        cur_x = gr
    for frac in (0.35, 0.75):
        xx = cur_x + (tread_hw - cur_x) * frac
        crown = -0.0016 * (xx / tread_hw) ** 2
        tread_pts.append((xx, tire_r + crown))

    profile = (
        _sidewall_half(-1.0)
        + tread_pts
        + list(reversed(_sidewall_half(1.0)))
        + [(bead_x, bead_r - 0.008), (0.0, bead_r - 0.012), (-bead_x, bead_r - 0.008)]
    )

    outer_groove_abs = abs(groove_centers[-1]) + g_half_w

    def _tread_relief(pi: int, lx: float, r: float, theta: float) -> tuple[float, float]:
        if r < tire_r - 0.0050:
            return (0.0, 0.0)
        if abs(lx) > outer_groove_abs and abs(lx) <= tread_hw + 0.003:
            phase = 60.0 * theta + (10.0 if lx > 0.0 else -10.0) * abs(lx)
            s = math.sin(phase)
            if s > 0.86:
                return (-0.0026 * ((s - 0.86) / 0.14), 0.0)
        return (0.0, 0.0)

    return _revolve_profile_x(
        name=f"Tire_{tag}",
        profile_xr=profile,
        segments=96,
        sx_sign=sx_sign,
        center_xyz=center_xyz,
        mat=mat,
        collection=collection,
        closed_profile=True,
        flatten_floor=True,
        tread_groove_fn=_tread_relief,
        subsurf=0,
        sharp_angle=44.0,
    )


# ---------------------------------------------------------------------------
# 2. Machined Outer Rim Lip + Dark Gunmetal Inner Barrel + 6-o'clock Valve Stem
# ---------------------------------------------------------------------------
def _build_rim_and_barrel(
    tag: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    rim_r: float,
    rim_w: float,
    mat_silver: Any,
    mat_barrel: Any,
    collection: Any,
) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []
    rhw = rim_w * 0.5
    lip_x = rhw - 0.003

    r_lip_out = rim_r
    r_lip_ch = rim_r * 0.966
    r_shelf_top = rim_r * 0.935
    r_shelf_back = rim_r * 0.892
    lip_profile = [
        (lip_x - 0.036, r_shelf_back - 0.006),
        (lip_x - 0.036, r_shelf_back + 0.002),
        (lip_x - 0.015, r_shelf_top - 0.002),
        (lip_x - 0.007, r_shelf_top + 0.002),
        (lip_x - 0.0008, r_lip_ch),
        (lip_x, r_lip_out - 0.0018),
        (lip_x - 0.0028, r_lip_out),
        (lip_x - 0.012, r_lip_out - 0.001),
        (lip_x - 0.017, r_lip_out - 0.007),
        (lip_x - 0.030, r_shelf_top - 0.003),
        (lip_x - 0.044, r_shelf_back - 0.002),
    ]
    objs.append(
        _revolve_profile_x(
            name=f"RimLip_{tag}",
            profile_xr=lip_profile,
            segments=96,
            sx_sign=sx_sign,
            center_xyz=center_xyz,
            mat=mat_silver,
            collection=collection,
            closed_profile=True,
            subsurf=0,
            sharp_angle=34.0,
            weighted_normal=True,
        )
    )

    barrel_profile = [
        (-rhw + 0.004, r_lip_out - 0.002),
        (-rhw + 0.013, r_lip_out - 0.003),
        (-rhw + 0.018, r_shelf_back - 0.002),
        (-rhw + 0.048, r_shelf_back - 0.011),
        (lip_x - 0.056, r_shelf_back - 0.011),
        (lip_x - 0.032, r_shelf_back - 0.004),
        (lip_x - 0.030, r_shelf_back + 0.002),
        (lip_x - 0.056, r_shelf_back - 0.004),
        (-rhw + 0.048, r_shelf_back - 0.004),
        (-rhw + 0.015, r_shelf_back + 0.004),
        (-rhw + 0.004, r_lip_out - 0.009),
    ]
    objs.append(
        _revolve_profile_x(
            name=f"RimBarrel_{tag}",
            profile_xr=barrel_profile,
            segments=80,
            sx_sign=sx_sign,
            center_xyz=center_xyz,
            mat=mat_barrel,
            collection=collection,
            closed_profile=True,
            subsurf=0,
            sharp_angle=38.0,
        )
    )

    cx, cy, cz = center_xyz
    bm_v = bmesh.new()
    stem_lx = lip_x - 0.022
    r_base = r_shelf_top - 0.004
    r_tip = r_shelf_top - 0.022
    segs = 10
    ring_b, ring_t = [], []
    for s in range(segs):
        a = (2.0 * math.pi * s) / segs
        dx = math.cos(a) * 0.0045
        dy = math.sin(a) * 0.0045
        ring_b.append(bm_v.verts.new((cx + sx_sign * (stem_lx + dx), cy + dy, cz - r_base)))
        ring_t.append(bm_v.verts.new((cx + sx_sign * (stem_lx + dx * 0.72), cy + dy * 0.72, cz - r_tip)))
    for s in range(segs):
        s1 = (s + 1) % segs
        bm_v.faces.new((ring_b[s], ring_b[s1], ring_t[s1], ring_t[s]))
    bm_v.faces.new(ring_t)
    bm_v.faces.new(list(reversed(ring_b)))
    objs.append(_create_wheel_mesh_obj(f"ValveStem_{tag}", bm_v, mat_silver, collection, sharp_angle=45.0))

    return objs


# ---------------------------------------------------------------------------
# 3. Seamless Forged 5-Twin-Spoke Y-Split Face + Real 3D Lug Pockets + Center Cap
# ---------------------------------------------------------------------------
def _spoke_concavity_x(r: float, r_hub: float, r_tip: float, x_hub: float, x_tip: float, is_rear: bool) -> float:
    u = max(0.0, min(1.0, (r - r_hub) / max(1e-5, r_tip - r_hub)))
    exp = 1.55 if is_rear else 1.38
    return x_hub + (x_tip - x_hub) * (0.28 * u + 0.72 * (u ** exp))


def _add_chamfered_beam_loft(
    bm: bmesh.types.BMesh,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    spine_pts: Sequence[tuple[float, float, float, float, float, float]],
    closed_spine: bool = False,
    cap_start: bool = True,
    cap_end: bool = True,
    crease_weight: float = 0.56,
) -> None:
    """Loft a smooth 8-point softly beveled machined forged spoke section along a 3D spine.

    Each spine entry is (lx_front, ly, lz, w_front_half, w_back_half, depth_x).
    """
    n = len(spine_pts)
    if n < 2:
        return
    cx, cy, cz = center_xyz
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(n):
        lx_f, ly, lz, wf, wb, dep = spine_pts[i]
        p_prev = spine_pts[(i - 1) % n] if closed_spine else spine_pts[max(0, i - 1)]
        p_next = spine_pts[(i + 1) % n] if closed_spine else spine_pts[min(n - 1, i + 1)]
        ty = p_next[1] - p_prev[1]
        tz = p_next[2] - p_prev[2]
        tlen = math.hypot(ty, tz)
        if tlen < 1e-7:
            ny, nz = 0.0, 1.0
        else:
            ny, nz = -tz / tlen, ty / tlen

        ch_w = min(0.0018, wf * 0.25)
        ch_x = min(0.0020, dep * 0.10)
        lx_b = lx_f - dep
        mid_x = 0.52 * lx_f + 0.48 * lx_b
        mid_w = 0.45 * wf + 0.55 * wb
        # 8-point liquid-machined trapezoidal cross-section (CCW around spine)
        prof = [
            (lx_f, -wf + ch_w),        # 0: front left flat edge
            (lx_f - ch_x, -wf),        # 1: front left bevel
            (mid_x, -mid_w),           # 2: sculpted side wall mid
            (lx_b, -wb),               # 3: back left
            (lx_b, wb),                # 4: back right
            (mid_x, mid_w),            # 5: sculpted side wall mid
            (lx_f - ch_x, wf),         # 6: front right bevel
            (lx_f, wf - ch_w),         # 7: front right flat edge
        ]
        ring = [
            bm.verts.new((cx + sx_sign * xloc, cy + ly + ny * off, cz + lz + nz * off))
            for xloc, off in prof
        ]
        rings.append(ring)

    segs_u = n if closed_spine else (n - 1)
    for i in range(segs_u):
        i1 = (i + 1) % n
        for k in range(8):
            k1 = (k + 1) % 8
            try:
                bm.faces.new((rings[i][k], rings[i1][k], rings[i1][k1], rings[i][k1]))
            except ValueError:
                pass

    if not closed_spine:
        if cap_start:
            try:
                bm.faces.new(list(reversed(rings[0])))
            except ValueError:
                pass
        if cap_end:
            try:
                bm.faces.new(rings[-1])
            except ValueError:
                pass

    if crease_weight > 0.0:
        layer = bm.edges.layers.float.get("crease_edge")
        if layer is None:
            layer = bm.edges.layers.float.new("crease_edge")
        for i in range(segs_u):
            i1 = (i + 1) % n
            for k in (0, 3, 4, 7):
                e = bm.edges.get((rings[i][k], rings[i1][k]))
                if e is not None:
                    e[layer] = max(e[layer], crease_weight)


def _build_y_spoke_face(
    tag: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    rim_r: float,
    rim_w: float,
    is_rear: bool,
    mat_silver: Any,
    mat_barrel: Any,
    mat_hat: Any,
    mat_steel: Any,
    collection: Any,
) -> tuple[list[bpy.types.Object], tuple[float, float, float, float]]:
    objs: list[bpy.types.Object] = []
    rhw = rim_w * 0.5
    lip_x = rhw - 0.003

    r_cap = rim_r * 0.140       # crisp unbranded satin gunmetal cap (matches ref ratio 0.141!)
    r_lug = rim_r * 0.228       # 5-lug bolt circle (0.0659 m)
    r_hub_min = rim_r * 0.288   # crisp unbroken scallop rim right outside lug pockets (0.0832 m)
    r_hub_max = rim_r * 0.365   # muscular raised Y-bridge lobe sweeping seamlessly up into V!
    r_tip = rim_r * 0.942       # solid fusion into silver rim lip shelf

    x_tip = lip_x - 0.005
    concavity = 0.066 if is_rear else 0.033
    x_hub = x_tip - concavity

    lug_angles_deg = (54.0, 126.0, 198.0, 270.0, 342.0)
    lug_centers = [
        (-r_lug * math.cos(math.radians(d)), r_lug * math.sin(math.radians(d)))
        for d in lug_angles_deg
    ]

    # --- A. Sculpted 5-Petal Clover Hub Bowl WITH REAL 3D Depressed Lug Pockets ---
    bm_hub = bmesh.new()
    n_ang = 120
    n_rad = 10
    cx, cy, cz = center_xyz
    hub_depth = 0.029 if is_rear else 0.030

    front_grid: list[list[bmesh.types.BMVert]] = []
    cap_seat_ring: list[bmesh.types.BMVert] = []
    back_outer_ring: list[bmesh.types.BMVert] = []
    back_inner_ring: list[bmesh.types.BMVert] = []

    for i in range(n_ang):
        theta = (2.0 * math.pi * i) / n_ang
        # Deep 5-petal clover scallop: peaks at Y-bridges (90, 162, 234, 306, 18), dips over lug bolts!
        lobe = 0.5 + 0.5 * math.sin(5.0 * theta)
        r_out = r_hub_min + (r_hub_max - r_hub_min) * (lobe ** 1.85)
        ct, st = math.cos(theta), math.sin(theta)
        ly_u, lz_u = -ct, st

        # Slight recessed bevel seat lip around center cap
        x_cap_rim = x_hub - 0.0042
        cap_seat_ring.append(
            bm_hub.verts.new((cx + sx_sign * (x_cap_rim - 0.007), cy + ly_u * (r_cap - 0.0008), cz + lz_u * (r_cap - 0.0008)))
        )

        row_f: list[bmesh.types.BMVert] = []
        for ri in range(n_rad + 1):
            fr = ri / n_rad
            rr = (r_cap + 0.0014) + (r_out - (r_cap + 0.0014)) * fr
            ly = ly_u * rr
            lz = lz_u * rr

            # Base curved dish profile sweeping gently from cap bore out into spoke concavity
            lx_base = _spoke_concavity_x(rr, r_hub_min, r_tip, x_hub, x_tip, is_rear)
            if rr < r_hub_min:
                u_in = (rr - r_cap) / max(1e-5, r_hub_min - r_cap)
                lx_base = x_hub - 0.0042 + 0.0048 * (u_in ** 0.72) + 0.0022 * lobe * u_in

            # Carve real 3D recessed lug-bolt cup directly into hub bowl (zero floating O-ring!)
            dip = 0.0
            for ly_l, lz_l in lug_centers:
                d = math.hypot(ly - ly_l, lz - lz_l)
                if d < 0.0152:
                    # Crisp circular pocket chamfer fully enclosed inside hub bowl
                    if d <= 0.0105:
                        dip = max(dip, 0.0155)
                    else:
                        u_p = 1.0 - (d - 0.0105) / 0.0047
                        dip = max(dip, 0.0155 * (u_p * u_p * (3.0 - 2.0 * u_p)))
            row_f.append(bm_hub.verts.new((cx + sx_sign * (lx_base - dip), cy + ly, cz + lz)))
        front_grid.append(row_f)

        x_outer_edge = _spoke_concavity_x(r_out, r_hub_min, r_tip, x_hub, x_tip, is_rear)
        back_outer_ring.append(
            bm_hub.verts.new((cx + sx_sign * (x_outer_edge - 0.028), cy + ly_u * (r_out - 0.004), cz + lz_u * (r_out - 0.004)))
        )
        back_inner_ring.append(
            bm_hub.verts.new((cx + sx_sign * (x_hub - hub_depth), cy + ly_u * (r_cap - 0.001), cz + lz_u * (r_cap - 0.001)))
        )

    for i in range(n_ang):
        i1 = (i + 1) % n_ang
        try:
            bm_hub.faces.new((cap_seat_ring[i], cap_seat_ring[i1], front_grid[i1][0], front_grid[i][0]))
        except ValueError:
            pass
        for ri in range(n_rad):
            try:
                bm_hub.faces.new((front_grid[i][ri], front_grid[i1][ri], front_grid[i1][ri + 1], front_grid[i][ri + 1]))
            except ValueError:
                pass
        for a, b in (
            ([r[-1] for r in front_grid], back_outer_ring),
            (back_outer_ring, back_inner_ring),
            (back_inner_ring, cap_seat_ring),
        ):
            try:
                bm_hub.faces.new((a[i], a[i1], b[i1], b[i]))
            except ValueError:
                pass

    objs.append(
        _create_wheel_mesh_obj(
            name=f"WheelHub_{tag}",
            bm=bm_hub,
            mat=mat_silver,
            collection=collection,
            subsurf=1,
            sharp_angle=None,
            weighted_normal=False,
        )
    )

    # --- B. Seamless Forged 5-Twin-Spoke Y-Split Pairs (10 razor-crisp arms!) ---
    bm_spokes = bmesh.new()
    bridge_angles_deg = (90.0, 162.0, 234.0, 306.0, 18.0)
    r_crotch = rim_r * 0.376
    r_root_start = rim_r * 0.242  # tucked deep inside sculpted 5-petal hub lobe!

    for b_deg in bridge_angles_deg:
        for side in (-1.0, 1.0):
            spine: list[tuple[float, float, float, float, float, float]] = []
            steps = 18
            for k in range(steps + 1):
                t = k / steps
                r = r_root_start + (r_tip - r_root_start) * t
                if r <= r_crotch:
                    u_root = (r - r_root_start) / max(1e-5, r_crotch - r_root_start)
                    # Smooth muscular tuning-fork root curve sweeping out from shared Y stem
                    ang_off = side * (2.2 + 5.2 * (u_root ** 1.32))
                else:
                    u_arm = (r - r_crotch) / max(1e-5, r_tip - r_crotch)
                    ang_off = side * (7.4 + 10.6 * (u_arm ** 0.78))
                ang = math.radians(b_deg + ang_off)
                ly = -r * math.cos(ang)
                lz = r * math.sin(ang)
                lx_f = _spoke_concavity_x(r, r_hub_min, r_tip, x_hub, x_tip, is_rear)
                # Smoothly tuck root front slightly flush with hub lobe (zero step bump!)
                if r < r_crotch + 0.012:
                    u_blend = max(0.0, 1.0 - (r - r_root_start) / (r_crotch + 0.012 - r_root_start))
                    lx_f += 0.0014 * (1.0 - u_blend) * u_blend * 4.0

                # Refined forged width: 13.6 mm mid-arm -> 20 mm rim flare / 22 mm muscular Y-root!
                flare_rim = 0.0028 * max(0.0, (t - 0.83) / 0.17) ** 1.5
                flare_root = 0.0046 * max(0.0, (0.36 - t) / 0.36) ** 1.35
                wf = 0.0068 + flare_rim + flare_root
                wb = wf + 0.0056 + 0.0022 * (1.0 - t)
                dep = 0.023 + 0.008 * (1.0 - t)
                spine.append((lx_f, ly, lz, wf, wb, dep))

            _add_chamfered_beam_loft(
                bm_spokes,
                center_xyz,
                sx_sign,
                spine,
                closed_spine=False,
                cap_start=True,
                cap_end=True,
                crease_weight=0.56,
            )

        # Seamless recessed U-crotch web tucked 1.2mm behind arm faces & tapered at ends (no step!)
        b_rad = math.radians(b_deg)
        u_spine: list[tuple[float, float, float, float, float, float]] = []
        for s_idx in range(11):
            u = (s_idx / 10.0) * 2.0 - 1.0
            ang = b_rad + math.radians(u * 7.2)
            r = r_root_start + (r_crotch - r_root_start) * (0.50 + 0.50 * (u * u))
            ly = -r * math.cos(ang)
            lz = r * math.sin(ang)
            lx_f = _spoke_concavity_x(r, r_hub_min, r_tip, x_hub, x_tip, is_rear) - 0.0012
            taper_end = max(0.35, 1.0 - 0.65 * (u * u))
            wf = 0.0064 * taper_end + 0.0025
            wb = wf + 0.0065
            dep = 0.0265
            u_spine.append((lx_f, ly, lz, wf, wb, dep))
        _add_chamfered_beam_loft(
            bm_spokes,
            center_xyz,
            sx_sign,
            u_spine,
            closed_spine=False,
            cap_start=True,
            cap_end=True,
            crease_weight=0.45,
        )

    objs.append(
        _create_wheel_mesh_obj(
            name=f"WheelSpokes_{tag}",
            bm=bm_spokes,
            mat=mat_silver,
            collection=collection,
            subsurf=2,
            sharp_angle=None,
            weighted_normal=False,
        )
    )

    # --- C. Unbranded Satin Gunmetal Center Cap (slightly domed, crisp chamfered bore!) ---
    bm_cap = bmesh.new()
    cap_x_back = x_hub - 0.012
    cap_x_front = x_hub - 0.0040
    _add_local_cyl_to_bm(
        bm_cap, center_xyz, sx_sign, cap_x_back, cap_x_front, 0.0, 0.0, r_cap - 0.0004, segments=40
    )
    objs.append(
        _create_wheel_mesh_obj(
            name=f"CenterCap_{tag}",
            bm=bm_cap,
            mat=mat_silver,
            collection=collection,
            sharp_angle=38.0,
        )
    )

    # --- D. Dark Recessed Lug Cup Liners (strictly INSIDE 3D hub pockets!) + Hex Bolts ---
    bm_pockets = bmesh.new()
    bm_bolts = bmesh.new()
    for ly, lz in lug_centers:
        x_surf = _spoke_concavity_x(r_lug, r_hub_min, r_tip, x_hub, x_tip, is_rear)
        # Cup liner sits deep INSIDE the carved hub recess (never proud O-ring!)
        _add_annulus_to_bm(
            bm_pockets,
            center_xyz,
            sx_sign,
            x_surf - 0.019,
            x_surf - 0.0082,
            ly,
            lz,
            r_inner=0.0086,
            r_outer=0.0122,
            segments=18,
        )
        _add_local_cyl_to_bm(
            bm_pockets,
            center_xyz,
            sx_sign,
            x_surf - 0.022,
            x_surf - 0.0152,
            ly,
            lz,
            radius=0.0120,
            segments=16,
        )
        # Crisp steel hex flange lug bolt tucked deeply inside dark well
        _add_local_cyl_to_bm(
            bm_bolts,
            center_xyz,
            sx_sign,
            x_surf - 0.0155,
            x_surf - 0.0052,
            ly,
            lz,
            radius=0.0076,
            segments=6,
        )

    objs.append(
        _create_wheel_mesh_obj(f"LugPockets_{tag}", bm_pockets, mat_hat, collection, sharp_angle=35.0)
    )
    objs.append(
        _create_wheel_mesh_obj(f"LugBolts_{tag}", bm_bolts, mat_steel, collection, sharp_angle=35.0)
    )

    return objs, (x_hub, x_tip, r_hub_min, r_tip)


# ---------------------------------------------------------------------------
# 4. Cross-Drilled Ventilated Steel Brake Rotor + Two-Piece Hat + Bobbins
# ---------------------------------------------------------------------------
def _build_brake_rotor(
    tag: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    rotor_r: float,
    rotor_face_x: float,
    is_rear: bool,
    mat_steel: Any,
    mat_hat: Any,
    mat_holes: Any,
    collection: Any,
) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []
    r_hat = rotor_r * 0.565
    r_inner_disc = r_hat + 0.002
    disc_thick = 0.028 if is_rear else 0.032
    f_thick = 0.010 if is_rear else 0.011
    x_out = rotor_face_x
    x_in = rotor_face_x - disc_thick

    rotor_prof = [
        (x_out, r_inner_disc),
        (x_out, rotor_r - 0.002),
        (x_out - 0.0015, rotor_r),
        (x_out - f_thick, rotor_r),
        (x_out - f_thick, rotor_r - 0.014),
        (x_in + f_thick, rotor_r - 0.014),
        (x_in + f_thick, rotor_r),
        (x_in + 0.0015, rotor_r),
        (x_in, rotor_r - 0.002),
        (x_in, r_inner_disc),
    ]
    objs.append(
        _revolve_profile_x(
            name=f"BrakeRotor_{tag}",
            profile_xr=rotor_prof,
            segments=72,
            sx_sign=sx_sign,
            center_xyz=center_xyz,
            mat=mat_steel,
            collection=collection,
            closed_profile=True,
            subsurf=0,
            sharp_angle=35.0,
            weighted_normal=True,
        )
    )

    hat_prof = [
        (x_in - 0.002, 0.032),
        (x_out + 0.014, 0.032),
        (x_out + 0.014, r_hat * 0.60),
        (x_out + 0.004, r_hat * 0.72),
        (x_out + 0.001, r_hat * 0.78),
        (x_out - 0.002, r_hat + 0.006),
        (x_out - 0.010, r_hat + 0.006),
        (x_in + 0.002, r_hat * 0.76),
        (x_in - 0.002, r_hat * 0.68),
    ]
    objs.append(
        _revolve_profile_x(
            name=f"BrakeHat_{tag}",
            profile_xr=hat_prof,
            segments=60,
            sx_sign=sx_sign,
            center_xyz=center_xyz,
            mat=mat_hat,
            collection=collection,
            closed_profile=True,
            subsurf=0,
            sharp_angle=36.0,
        )
    )

    bm_det = bmesh.new()
    # 10 crisp floating rotor mounting bobbins around hat outer perimeter
    n_bob = 10
    r_bob = r_hat + 0.002
    for i in range(n_bob):
        a = (2.0 * math.pi * i) / n_bob
        ly = -r_bob * math.cos(a)
        lz = r_bob * math.sin(a)
        _add_local_cyl_to_bm(
            bm_det, center_xyz, sx_sign, x_out - 0.003, x_out + 0.0018, ly, lz, radius=0.0046, segments=10
        )

    # 14 swept curved radial arcs x 4 bold dark cross-drilled holes = 56 crisp perforations!
    n_arcs = 14
    n_holes = 4
    r_h0 = r_inner_disc + 0.014
    r_h1 = rotor_r - 0.011
    hole_r = 0.0035 if is_rear else 0.0038
    for ai in range(n_arcs):
        base_deg = (360.0 * ai) / n_arcs
        for hi in range(n_holes):
            u = hi / max(1, n_holes - 1)
            rr = r_h0 + (r_h1 - r_h0) * u
            sweep_deg = 13.0 * (u ** 1.15)
            ang = math.radians(base_deg + sweep_deg)
            ly = -rr * math.cos(ang)
            lz = rr * math.sin(ang)
            _add_local_cyl_to_bm(
                bm_det,
                center_xyz,
                sx_sign,
                x_out - 0.0002,
                x_out + 0.0009,
                ly,
                lz,
                radius=hole_r,
                segments=10,
                cap_back=False,
                cap_front=True,
            )
    objs.append(
        _create_wheel_mesh_obj(f"BrakeHoles_{tag}", bm_det, mat_holes, collection, sharp_angle=None)
    )

    return objs


# ---------------------------------------------------------------------------
# 5. Sculpted Monoblock Canary-Yellow 6-Piston Brake Caliper (+ Rear Dark EPB)
# ---------------------------------------------------------------------------
def _build_caliper(
    name: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    angle_center_deg: float,
    half_span_deg: float,
    r_in: float,
    r_out: float,
    rotor_face_x: float,
    disc_thick: float,
    outboard_pad: float,
    mat_caliper: Any,
    mat_dark: Any,
    collection: Any,
    add_details: bool = True,
) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []
    cx, cy, cz = center_xyz
    bm = bmesh.new()

    x_out_face = rotor_face_x + outboard_pad
    x_in_face = rotor_face_x - disc_thick - 0.018
    x_mid_out = rotor_face_x + 0.003
    x_mid_in = rotor_face_x - disc_thick - 0.003
    r_hi = r_out
    r_bridge = r_hi - 0.011

    stations = 22
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(stations + 1):
        u = (i / stations) * 2.0 - 1.0
        ang = math.radians(angle_center_deg + u * half_span_deg)
        ct, st = math.cos(ang), math.sin(ang)
        ly_u, lz_u = -ct, st

        end_taper = math.sqrt(max(0.08, 1.0 - 0.88 * (u ** 4)))
        piston_ripple = 0.0028 * math.cos(u * math.pi * 2.5) ** 2 if add_details else 0.0
        r_lo = r_in + (1.0 - end_taper) * 0.012
        r_hi_s = r_hi - (1.0 - end_taper) * 0.007 + piston_ripple
        xo = x_out_face - (1.0 - end_taper) * 0.008 + piston_ripple * 0.85
        xi = x_in_face + (1.0 - end_taper) * 0.007

        prof_xr = [
            (x_mid_out, r_lo),
            (xo - 0.005, r_lo + 0.002),
            (xo, r_lo + 0.012),
            (xo, r_hi_s - 0.012),
            (xo - 0.006, r_hi_s),
            (x_mid_out - 0.002, r_hi_s + 0.005),
            (x_mid_in + 0.002, r_hi_s + 0.005),
            (xi + 0.006, r_hi_s),
            (xi, r_hi_s - 0.012),
            (xi, r_lo + 0.012),
            (xi + 0.005, r_lo + 0.002),
            (x_mid_in, r_lo),
            (x_mid_in, r_bridge),
            (x_mid_out, r_bridge),
        ]
        rings.append([bm.verts.new((cx + sx_sign * px, cy + ly_u * pr, cz + lz_u * pr)) for px, pr in prof_xr])

    n_prof = len(rings[0])
    for i in range(stations):
        for k in range(n_prof):
            k1 = (k + 1) % n_prof
            try:
                bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k1], rings[i][k1]))
            except ValueError:
                pass
    try:
        bm.faces.new(list(reversed(rings[0])))
    except ValueError:
        pass
    try:
        bm.faces.new(rings[-1])
    except ValueError:
        pass

    # Crisp machined outer shoulder creases so yellow catches sharp monoblock highlights!
    layer = bm.edges.layers.float.get("crease_edge")
    if layer is None:
        layer = bm.edges.layers.float.new("crease_edge")
    for i in range(stations):
        for k in (2, 3, 4, 7, 8):
            e = bm.edges.get((rings[i][k], rings[i + 1][k]))
            if e is not None:
                e[layer] = 0.58

    objs.append(
        _create_wheel_mesh_obj(
            name=name,
            bm=bm,
            mat=mat_caliper,
            collection=collection,
            subsurf=1,
            sharp_angle=None,
            weighted_normal=False,
        )
    )

    if add_details:
        # Realistic unbranded monoblock pad-bridge slot bar + twin guide bosses + upper bleed nipple
        bm_hw = bmesh.new()
        r_mid = 0.50 * (r_in + r_out) + 0.002
        slot_r0 = r_mid - 0.0038
        slot_r1 = r_mid + 0.0038
        slot_x0 = x_out_face - 0.0025
        slot_x1 = x_out_face + 0.0018
        slot_steps = 8
        s_rings: list[list[bmesh.types.BMVert]] = []
        for si in range(slot_steps + 1):
            us = (si / slot_steps) * 2.0 - 1.0
            ang = math.radians(angle_center_deg + us * (half_span_deg * 0.44))
            ct, st = math.cos(ang), math.sin(ang)
            ly_u, lz_u = -ct, st
            s_rings.append([
                bm_hw.verts.new((cx + sx_sign * slot_x0, cy + ly_u * slot_r0, cz + lz_u * slot_r0)),
                bm_hw.verts.new((cx + sx_sign * slot_x1, cy + ly_u * slot_r0, cz + lz_u * slot_r0)),
                bm_hw.verts.new((cx + sx_sign * slot_x1, cy + ly_u * slot_r1, cz + lz_u * slot_r1)),
                bm_hw.verts.new((cx + sx_sign * slot_x0, cy + ly_u * slot_r1, cz + lz_u * slot_r1)),
            ])
        for si in range(slot_steps):
            for k in range(4):
                k1 = (k + 1) % 4
                bm_hw.faces.new((s_rings[si][k], s_rings[si + 1][k], s_rings[si + 1][k1], s_rings[si][k1]))
        bm_hw.faces.new(list(reversed(s_rings[0])))
        bm_hw.faces.new(s_rings[-1])

        # Upper/lower retaining pin bosses flanking center bridge
        for u_pin in (-0.58, 0.58):
            ang = math.radians(angle_center_deg + u_pin * half_span_deg)
            _add_local_cyl_to_bm(
                bm_hw, center_xyz, sx_sign,
                x_out_face - 0.004, x_out_face + 0.0020,
                -(r_mid + 0.008) * math.cos(ang), (r_mid + 0.008) * math.sin(ang),
                radius=0.0044, segments=10,
            )
        # Upper bleed nipple cap
        a_bleed = math.radians(angle_center_deg + (0.64 if angle_center_deg < 90.0 else -0.64) * half_span_deg)
        _add_local_cyl_to_bm(
            bm_hw, center_xyz, sx_sign,
            x_out_face - 0.012, x_out_face - 0.001,
            -(r_out - 0.003) * math.cos(a_bleed), (r_out - 0.003) * math.sin(a_bleed),
            radius=0.0040, segments=8,
        )
        objs.append(
            _create_wheel_mesh_obj(f"{name}_Hardware", bm_hw, mat_dark, collection, sharp_angle=35.0)
        )

    return objs


# ---------------------------------------------------------------------------
# 6. Complete Dark Matte Wheel-Arch Inner Liners (Zero Light Leaks!)
# ---------------------------------------------------------------------------
def _build_arch_liner(
    tag: str,
    center_xyz: tuple[float, float, float],
    sx_sign: float,
    arch_r: float,
    tire_r: float,
    inner_wall_x: float,
    spec: Any,
    mat_matte: Any,
    collection: Any,
) -> bpy.types.Object:
    cx, cy, cz = center_xyz
    bm = bmesh.new()

    r_liner = max(tire_r + 0.018, arch_r - 0.004)
    z_floor = spec.UNDERBODY_Z
    n_arc = 42
    ang_start = -38.0
    ang_end = 218.0

    def _safe_outer_x(wy: float, wz: float) -> float:
        hw_body = spec.half_width_at(wy, max(z_floor, wz))
        return max(inner_wall_x + 0.06, hw_body - 0.036)

    outer_ring: list[bmesh.types.BMVert] = []
    inner_ring: list[bmesh.types.BMVert] = []
    arc_pts_yz: list[tuple[float, float]] = []
    for i in range(n_arc + 1):
        a = math.radians(ang_start + (ang_end - ang_start) * (i / n_arc))
        wy = cy - r_liner * math.cos(a)
        wz = max(z_floor, cz + r_liner * math.sin(a))
        arc_pts_yz.append((wy, wz))

    for wy, wz in arc_pts_yz:
        ox = _safe_outer_x(wy, wz)
        outer_ring.append(bm.verts.new((sx_sign * ox, wy, wz)))
        inner_ring.append(bm.verts.new((sx_sign * inner_wall_x, wy, wz)))

    for i in range(n_arc):
        try:
            bm.faces.new((outer_ring[i], outer_ring[i + 1], inner_ring[i + 1], inner_ring[i]))
        except ValueError:
            pass

    bottom_center = bm.verts.new((sx_sign * inner_wall_x, cy, z_floor))
    for i in range(n_arc):
        try:
            bm.faces.new((inner_ring[i], inner_ring[i + 1], bottom_center))
        except ValueError:
            pass
    try:
        bm.faces.new((inner_ring[-1], inner_ring[0], bottom_center))
    except ValueError:
        pass

    obj = _create_wheel_mesh_obj(
        name=f"ArchLiner_{tag}",
        bm=bm,
        mat=mat_matte,
        collection=collection,
        sharp_angle=45.0,
    )
    surf_utils.add_solidify(obj, thickness=0.008, offset=1.0)
    return obj


# ---------------------------------------------------------------------------
# 7. Full Sealed Flat Underbody Chassis Pan + Grille/Diffuser Light Blockers
# ---------------------------------------------------------------------------
def _build_underbody_pan(
    spec: Any,
    mat_matte: Any,
    collection: Any,
) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []

    y_stations = [
        -1.74, -1.68, -1.56, -1.42, -1.2875, -1.14, -0.98,
        -0.88, -0.68, -0.35, 0.0, 0.35, 0.68, 0.88,
        0.98, 1.14, 1.2875, 1.42, 1.56, 1.68, 1.82, 1.96, 2.06,
    ]
    inner_front = 0.548
    inner_rear = 0.525

    def _pan_hw(y: float) -> float:
        hw_rock = spec.rocker_half_width(y) - 0.048
        if y < -0.84:
            if y <= -0.92:
                return min(hw_rock, inner_rear)
            return min(hw_rock, inner_rear + 0.14)
        if 0.84 < y < 1.72:
            if 0.92 <= y <= 1.64:
                return min(hw_rock, inner_front)
            return min(hw_rock, inner_front + 0.14)
        return max(0.28, hw_rock)

    sections_bot: list[list[tuple[float, float, float]]] = []
    for y in y_stations:
        hw = _pan_hw(y)
        zb = spec.underbody_z(y) + 0.012
        # Sweep rear belly edge smoothly upward into Rear_Diffuser_Floor (zero diving-board poke!)
        if y < -1.56:
            t_up = min(1.0, (-1.56 - y) / 0.18)
            zb += 0.045 * (t_up ** 1.35)
        sections_bot.append([
            (0.0, y, zb),
            (hw * 0.42, y, zb),
            (hw * 0.46, y, zb + 0.008),
            (hw * 0.90, y, zb + 0.008),
            (hw, y, zb + 0.028),
        ])

    objs.append(
        surf_utils.loft_sections(
            name="UnderbodyPan",
            sections=sections_bot,
            mat=mat_matte,
            closed_u=False,
            closed_v=False,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            solidify=0.022,
            sharp_angle=45.0,
        )
    )

    bm_blk = bmesh.new()
    front_y = 1.88
    bm_blk.faces.new((
        bm_blk.verts.new((-0.56, front_y, 0.125)),
        bm_blk.verts.new((0.56, front_y, 0.125)),
        bm_blk.verts.new((0.56, front_y, 0.50)),
        bm_blk.verts.new((-0.56, front_y, 0.50)),
    ))
    rear_y = -1.68
    bm_blk.faces.new((
        bm_blk.verts.new((-0.50, rear_y, 0.165)),
        bm_blk.verts.new((0.50, rear_y, 0.165)),
        bm_blk.verts.new((0.50, rear_y, 0.56)),
        bm_blk.verts.new((-0.50, rear_y, 0.56)),
    ))
    bm_blk.faces.new((
        bm_blk.verts.new((-0.62, 1.72, 0.128)),
        bm_blk.verts.new((0.62, 1.72, 0.128)),
        bm_blk.verts.new((0.56, 2.06, 0.122)),
        bm_blk.verts.new((-0.56, 2.06, 0.122)),
    ))

    blocker_obj = _create_wheel_mesh_obj(
        name="UnderbodyLightBlockers",
        bm=bm_blk,
        mat=mat_matte,
        collection=collection,
        sharp_angle=45.0,
    )
    surf_utils.add_solidify(blocker_obj, thickness=0.012, offset=0.0)
    objs.append(blocker_obj)

    return objs


# ---------------------------------------------------------------------------
# Public Builder Entrypoint
# ---------------------------------------------------------------------------
def build(collection: Any, mats: dict[str, Any], spec: Any) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []

    mat_silver = mats["wheel_alloy_silver"]
    mat_barrel = mats["wheel_barrel_dark"]
    mat_tire = mats["tire_rubber"]
    mat_rotor = mats["brake_rotor_steel"]
    mat_hat = mats["brake_hat_dark"]
    mat_caliper = mats["brake_caliper_yellow"]
    mat_matte = mats["grille_matte_black"]

    corners = (
        ("FL", "front", -1.0),
        ("FR", "front", 1.0),
        ("RL", "rear", -1.0),
        ("RR", "rear", 1.0),
    )

    for tag, axle_key, sx_sign in corners:
        ws = spec.WHEEL_SPEC[axle_key]
        is_rear = axle_key == "rear"
        cx, cy, cz = spec.WHEEL_CENTERS[tag]
        tire_r = ws["tire_radius"]
        tire_w = ws["tire_width"]
        rim_r = ws["rim_radius"]
        rim_w = ws["rim_width"]
        rotor_r = ws["rotor_radius"]
        arch_r = ws["arch_radius"]
        cal_deg = ws["caliper_angle_side_deg"]

        objs.append(
            _build_tire(tag, (cx, cy, cz), sx_sign, tire_r, tire_w, rim_r, rim_w, is_rear, mat_tire, collection)
        )

        objs.extend(
            _build_rim_and_barrel(tag, (cx, cy, cz), sx_sign, rim_r, rim_w, mat_silver, mat_barrel, collection)
        )

        face_objs, (x_hub, x_tip, r_hub_min, r_tip) = _build_y_spoke_face(
            tag, (cx, cy, cz), sx_sign, rim_r, rim_w, is_rear,
            mat_silver, mat_barrel, mat_hat, mat_rotor, collection,
        )
        objs.extend(face_objs)

        disc_thick = 0.028 if is_rear else 0.032
        rotor_face_x = 0.028 if is_rear else 0.029
        outboard_pad = 0.021 if is_rear else 0.023
        for r_chk in (0.140, 0.175, 0.205):
            spoke_f_chk = _spoke_concavity_x(r_chk, r_hub_min, r_tip, x_hub, x_tip, is_rear)
            t_chk = max(0.0, min(1.0, (r_chk - rim_r * 0.242) / (r_tip - rim_r * 0.242)))
            dep_chk = 0.023 + 0.008 * (1.0 - t_chk)
            spoke_b_chk = spoke_f_chk - dep_chk
            cal_out_chk = rotor_face_x + outboard_pad
            if cal_out_chk > spoke_b_chk - 0.004:
                rotor_face_x -= cal_out_chk - (spoke_b_chk - 0.004)
                print(f"[wheels_brakes] info {tag}: pulled rotor inboard to {rotor_face_x:.4f} m for r={r_chk:.3f} clearance")

        objs.extend(
            _build_brake_rotor(
                tag, (cx, cy, cz), sx_sign, rotor_r, rotor_face_x, is_rear,
                mat_rotor, mat_hat, mat_matte, collection,
            )
        )

        cal_r_in = 0.140 if is_rear else 0.138
        cal_r_out = rotor_r + (0.015 if is_rear else 0.016)
        cal_half_span = 39.5 if is_rear else 41.5
        objs.extend(
            _build_caliper(
                name=f"BrakeCaliper_{tag}",
                center_xyz=(cx, cy, cz),
                sx_sign=sx_sign,
                angle_center_deg=cal_deg,
                half_span_deg=cal_half_span,
                r_in=cal_r_in,
                r_out=cal_r_out,
                rotor_face_x=rotor_face_x,
                disc_thick=disc_thick,
                outboard_pad=outboard_pad,
                mat_caliper=mat_caliper,
                mat_dark=mat_hat,
                collection=collection,
                add_details=True,
            )
        )

        if is_rear:
            objs.extend(
                _build_caliper(
                    name=f"RearEPB_{tag}",
                    center_xyz=(cx, cy, cz),
                    sx_sign=sx_sign,
                    angle_center_deg=14.0,
                    half_span_deg=14.0,
                    r_in=0.148,
                    r_out=rotor_r + 0.014,
                    rotor_face_x=rotor_face_x,
                    disc_thick=disc_thick,
                    outboard_pad=0.016,
                    mat_caliper=mat_hat,
                    mat_dark=mat_matte,
                    collection=collection,
                    add_details=False,
                )
            )

        inner_wall_x = 0.525 if is_rear else 0.548
        objs.append(
            _build_arch_liner(tag, (cx, cy, cz), sx_sign, arch_r, tire_r, inner_wall_x, spec, mat_matte, collection)
        )

    objs.extend(_build_underbody_pan(spec, mat_matte, collection))
    return objs
