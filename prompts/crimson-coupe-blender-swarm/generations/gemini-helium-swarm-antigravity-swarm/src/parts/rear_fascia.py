"""Rear fascia: sunken corner brake vents, flush arched diffuser, 4 strakes, dark plate & dual exhausts (Round 2).

Zero-drift synced directly to `body_shell._BodyField` (`rear_bumper_y`, `diffuser_arch_z`)
and `car_spec.py` Round 2 coordinates:
- Twin vertical outer corner brake-cooling vents (30% narrower, matte-black bezel & 5 recessed slats,
  sunk deeply INSIDE body_shell's x=[0.704,0.814], z=[0.440,0.650] opening — ZERO protrusion!).
- Sweeping arched gloss-black rear diffuser upper surround hugging body_shell.diffuser_arch_z flush.
- Twin slanted gloss-black divider pillars separating center plate alcove from exhaust mesh bays.
- Recessed diamond-relief perforated dark exhaust bay & lower-center mesh grilles.
- Blank solid deep metallic-crimson rectangular center plate panel (`paint_crimson_dark`, ZERO text).
- Twin circular rear parking sensors & center tucked rear-view camera housing.
- Horizontal satin-carbon cross-beam shelf, curved sealed venturi floor pan & 4 vertical carbon strake fins.
- Dual chunky circular brushed-titanium exhaust tips (~120mm OD, 16mm chamfered rim) with hollow soot interiors.

Canonical axes (meters): +X Right, -X Left, +Y Front, -Y Rear, +Z Up, Z=0 Floor.
Blender 5.2.1 LTS safe: NO mesh.use_auto_smooth.
"""

from __future__ import annotations

import math
from typing import Any

try:
    import bpy
    HAS_BPY = True
except ImportError:
    bpy = None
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


def _arch_outer_z(f: Any, ax: float) -> float:
    if f is not None:
        return f.diffuser_arch_z(ax)
    pts = [
        (0.000, 0.478), (0.180, 0.477), (0.320, 0.470), (0.460, 0.452),
        (0.560, 0.418), (0.655, 0.380), (0.735, 0.330), (0.778, 0.272),
        (0.794, 0.214), (0.802, 0.165),
    ]
    if ax <= pts[0][0]:
        return pts[0][1]
    if ax >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        if x0 <= ax <= x1:
            return z0 + (z1 - z0) * ((ax - x0) / (x1 - x0))
    return pts[-1][1]


def _arch_inner_z(f: Any, ax: float) -> float:
    """Upper inner cavity lip directly below the sculpted gloss-black diffuser arch brow."""
    band = 0.036 - 0.008 * _smoothstep(0.55, 0.78, ax)
    return max(0.220, _arch_outer_z(f, ax) - band)


def _corner_vent_bounds_at_z(z: float) -> tuple[float, float] | None:
    """Exact Round 6 body_shell.py skewed-sine corner vent (#78/#84): ~14% fuller lower belly."""
    if z < 0.390 or z > 0.644:
        return None
    tz_v = _clamp((z - 0.390) / (0.644 - 0.390), 0.0, 1.0)
    tz_skew = tz_v ** 0.78
    belly = math.sin(tz_skew * math.pi)
    v_in = 0.790 - 0.118 * (belly ** 0.68)
    v_out = 0.806 + 0.032 * (belly ** 0.64)
    return (v_in, v_out)


def _build_corner_vents(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Twin narrow stealth matte-black vertical corner brake vents sunk DEEPLY inside body_shell."""
    objs: list[Any] = []
    mat_matte = mats.get("grille_matte_black")
    mat_slat = mats.get("carbon_satin") or mat_matte

    # Closed perimeter loop matching body_shell R6 skewed-sine teardrop x=[0.672,0.838], z=[0.390,0.644]
    n_half = 20
    loop_xz: list[tuple[float, float]] = []
    for k in range(n_half):
        t = k / float(n_half)
        z = 0.642 - t * (0.642 - 0.392)
        bnds = _corner_vent_bounds_at_z(z)
        ax = bnds[0] if bnds else 0.790
        loop_xz.append((ax, z))
    for k in range(n_half):
        t = k / float(n_half)
        z = 0.392 + t * (0.642 - 0.392)
        bnds = _corner_vent_bounds_at_z(z)
        ax = bnds[1] if bnds else 0.806
        loop_xz.append((ax, z))

    n_loop = len(loop_xz)
    cx = sum(p[0] for p in loop_xz) / n_loop
    cz = sum(p[1] for p in loop_xz) / n_loop

    # 1. Slim sunken matte-black inner liner bezel collar strictly INSIDE body_shell opening (+10mm..+95mm +Y)
    bezel_secs = []
    for (ax, z) in loop_xz:
        ys = _rear_bumper_y(f, ax, z, spec)
        ox, oz = ax - cx, z - cz
        ol = max(1e-6, math.hypot(ox, oz))
        nx, nz = ox / ol, oz / ol
        # Sits 10mm INSIDE rear_bumper_y so it NEVER protrudes past body corner in side or 3/4 view!
        bezel_secs.append([
            (ax + nx * 0.002, ys + 0.022, z + nz * 0.002),
            (ax - nx * 0.005, ys + 0.010, z - nz * 0.005),
            (ax - nx * 0.008, ys + 0.028, z - nz * 0.008),
            (ax - nx * 0.010, ys + 0.095, z - nz * 0.010),
            (ax + nx * 0.002, ys + 0.095, z + nz * 0.002),
        ])

    objs.append(
        surf_utils.loft_sections(
            name="Rear_CornerVent_Bezel",
            sections=bezel_secs,
            mat=mat_matte,
            closed_u=True,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
        )
    )

    # 2. Deep watertight matte-black backing tub recessed behind slats (+96mm)
    back_verts = []
    back_faces = []
    for (ax, z) in loop_xz:
        ix = cx + (ax - cx) * 0.94
        iz = cz + (z - cz) * 0.94
        ys = _rear_bumper_y(f, ix, iz, spec)
        back_verts.append((ix, ys + 0.026, iz))
        back_verts.append((ix, ys + 0.098, iz))
    for i in range(n_loop):
        j = (i + 1) % n_loop
        back_faces.append((i * 2, j * 2, j * 2 + 1, i * 2 + 1))
    c_idx = len(back_verts)
    back_verts.append((cx, _rear_bumper_y(f, cx, cz, spec) + 0.102, cz))
    for i in range(n_loop):
        j = (i + 1) % n_loop
        back_faces.append((i * 2 + 1, j * 2 + 1, c_idx))
    back_obj = surf_utils.make_mesh_object(
        name="Rear_CornerVent_Backing",
        verts=back_verts,
        faces=back_faces,
        mat=mat_matte,
        collection=collection,
    )
    surf_utils.apply_mirror_x(back_obj, clip=False)
    objs.append(back_obj)

    # 3. 5 crisp deeply-recessed matte-black horizontal slats clipped strictly INSIDE opening
    slat_zs = [0.425, 0.460, 0.496, 0.532, 0.568, 0.606]
    all_verts: list[tuple[float, float, float]] = []
    all_faces: list[tuple[int, ...]] = []
    for z_slat in slat_zs:
        bnds = _corner_vent_bounds_at_z(z_slat)
        if bnds is None:
            continue
        x0 = bnds[0] + 0.002
        x1 = bnds[1] - 0.002
        if x1 <= x0 + 0.015:
            continue
        n_s = 8
        base_idx = len(all_verts)
        for k in range(n_s):
            t = k / (n_s - 1)
            ax = x0 + (x1 - x0) * t
            ys = _rear_bumper_y(f, ax, z_slat, spec)
            y_lead = ys + 0.026
            y_trail = ys + 0.082
            thick = 0.0044
            drop = 0.006
            all_verts.extend([
                (ax, y_lead, z_slat + thick),
                (ax, y_lead, z_slat - thick),
                (ax, y_trail, z_slat - thick + drop),
                (ax, y_trail, z_slat + thick + drop),
            ])
        for k in range(n_s - 1):
            a = base_idx + k * 4
            b = base_idx + (k + 1) * 4
            for side in range(4):
                s1 = (side + 1) % 4
                all_faces.append((a + side, b + side, b + s1, a + s1))
        all_faces.append((base_idx + 3, base_idx + 2, base_idx + 1, base_idx + 0))
        end_b = base_idx + (n_s - 1) * 4
        all_faces.append((end_b + 0, end_b + 1, end_b + 2, end_b + 3))

    slat_obj = surf_utils.make_mesh_object(
        name="Rear_CornerVent_Slats",
        verts=all_verts,
        faces=all_faces,
        mat=mat_slat,
        collection=collection,
    )
    surf_utils.apply_mirror_x(slat_obj, clip=False)
    surf_utils.add_subsurf(slat_obj, levels=1)
    objs.append(slat_obj)

    return objs


def _build_diffuser_arch_and_dividers(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Sweeping arched gloss-black upper surround flush with body_shell.diffuser_arch_z & twin dividers."""
    objs: list[Any] = []
    mat_gloss = mats.get("trim_gloss_black")

    # Trace body_shell R5 exact arch contour (0.492 apex!) down smoothly inside tucked lower cheek
    n_u = 42
    arch_samples: list[tuple[float, float, float, float]] = []
    for i in range(n_u):
        t = i / (n_u - 1)
        if t <= 0.86:
            st = t / 0.86
            xo = 0.788 * (st ** 0.85)
            zo = _arch_outer_z(f, xo)
        else:
            st = (t - 0.86) / 0.14
            xo = 0.788 - 0.036 * st
            zo = 0.214 - 0.088 * st
        band = 0.035 - 0.009 * _smoothstep(0.66, 0.79, xo)
        if t <= 0.72:
            elbow = _smoothstep(0.58, 0.72, t)
            xi = xo - 0.036 * elbow
            zi = max(0.220, zo - band * (1.0 - 0.55 * elbow))
        else:
            st2 = (t - 0.72) / 0.28
            # Slimmer sleek outer descending arch legs (~25mm wide, matching ref_view3_rear.jpg #77!)
            leg_w = 0.036 - 0.011 * st2
            xi = xo - leg_w
            zi = 0.348 - 0.222 * st2
        if i == 0:
            xo = xi = 0.0
        arch_samples.append((xo, zo, xi, zi))

    sections = []
    for i, (xo, zo, xi, zi) in enumerate(arch_samples):
        yo = _rear_bumper_y(f, xo, zo, spec)
        yi = _rear_bumper_y(f, xi, zi, spec)
        # Flush with bumper opening (NEVER jutting rearward past body_shell!)
        y_back = max(yo, yi) + 0.115
        y_front_o = yo + 0.004
        y_front_i = yi + 0.006
        xm = 0.0 if i == 0 else xo * 0.35 + xi * 0.65
        zm = zo * 0.35 + zi * 0.65

        sections.append([
            (xo, y_back, zo),
            (xo, y_front_o + 0.016, zo + 0.002),
            (xo * 0.88 + xi * 0.12, y_front_o + 0.001, zo * 0.86 + zi * 0.14),
            (xm, y_front_i - 0.001, zm),
            (xi, y_front_i + 0.012, zi),
            (xi, y_back, zi),
        ])

    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_ArchFrame",
            sections=sections,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("v", 2, 0.42), ("v", 3, 0.45)],
            mirror_x=True,
            collection=collection,
            cap_ends=False,
            weighted_normal=True,
        )
    )

    # Twin slanted gloss-black divider pillars reaching R5 +14mm higher diffuser arch (0.492!)
    pillar_ctrl = [
        (0.302, 0.454, 0.017),
        (0.296, 0.408, 0.014),
        (0.293, 0.350, 0.013),
        (0.292, 0.288, 0.014),
        (0.296, 0.222, 0.017),
    ]
    p_secs = []
    for i in range(18):
        px, pz, hw = spec.eval_spline(pillar_ctrl, i / 17.0, closed=False)
        ys = _rear_bumper_y(f, px, pz, spec)
        y_f = ys + 0.008
        y_b = ys + 0.095
        p_secs.append([
            (px - hw, y_b, pz),
            (px - hw, y_f + 0.012, pz),
            (px - hw * 0.65, y_f, pz),
            (px + hw * 0.65, y_f, pz),
            (px + hw, y_f + 0.012, pz),
            (px + hw, y_b, pz),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_Dividers",
            sections=p_secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # Outer glossy shoulder wings behind parking sensors (closes corner seamlessly)
    wing_secs = []
    for i in range(12):
        ax = 0.642 + (i / 11.0) * (0.752 - 0.642)
        zt = _arch_inner_z(f, min(ax, 0.78)) + 0.012
        zb = 0.232
        if zt <= zb + 0.01:
            zt = zb + 0.012
        ys = _rear_bumper_y(f, ax, 0.5 * (zt + zb), spec) + 0.056
        wing_secs.append([
            (ax, ys + 0.065, zt),
            (ax, ys, zt),
            (ax, ys, zb),
            (ax, ys + 0.065, zb),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_Outer_Wings",
            sections=wing_secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )
    return objs


def _build_exhaust_mesh_and_backing(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Recessed dark backing wall + real diamond-relief perforated mesh grilles across diffuser bays."""
    objs: list[Any] = []
    mat_grille = mats.get("grille_matte_black")

    n_x = 28
    n_z = 8
    grid_secs = []
    for i in range(n_x):
        ax = (i / (n_x - 1)) * 0.755
        zt = _arch_inner_z(f, ax) + 0.016
        zb = 0.214
        col = []
        for j in range(n_z):
            z = zb + (zt - zb) * (j / (n_z - 1))
            ys = _rear_bumper_y(f, ax, z, spec) + 0.056
            col.append((ax, ys, z))
        grid_secs.append(col)

    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_Mesh_Backing",
            sections=grid_secs,
            mat=mat_grille,
            closed_u=False,
            closed_v=False,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            solidify=0.012,
        )
    )

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    pitch = 0.019
    rib_w = 0.0022
    rib_d = 0.0065

    def _inside_visible_mesh(ax: float, z: float) -> bool:
        zt = _arch_inner_z(f, ax)
        if ax < 0.0 or ax > 0.680 or z < 0.232 or z > zt - 0.004:
            return False
        if ax < 0.274 and z > 0.289:
            return False
        if math.hypot(ax - 0.498, z - 0.322) < 0.045:
            return False
        return True

    def _emit_ribbon(seg: list[tuple[float, float]], slope: float) -> None:
        nx, nz = -slope, 1.0
        nl = math.hypot(nx, nz)
        nx, nz = (nx / nl) * rib_w, (nz / nl) * rib_w
        base = len(verts)
        for ax, z in seg:
            yf = _rear_bumper_y(f, ax, z, spec) + 0.048
            verts.append((ax - nx, yf, z - nz))
            verts.append((ax + nx, yf, z + nz))
            verts.append((ax + nx, yf + rib_d, z + nz))
            verts.append((ax - nx, yf + rib_d, z - nz))
        for m in range(len(seg) - 1):
            a = base + m * 4
            b = base + (m + 1) * 4
            faces.append((a + 0, b + 0, b + 1, a + 1))
            faces.append((a + 1, b + 1, b + 2, a + 2))
            faces.append((a + 3, b + 3, b + 0, a + 0))

    for slope in (0.62, -0.62):
        for k in range(-28, 38):
            c = k * pitch
            pts_seg: list[tuple[float, float]] = []
            for s_i in range(60):
                ax = s_i * (0.69 / 59.0)
                z = slope * ax + c
                if _inside_visible_mesh(ax, z):
                    pts_seg.append((ax, z))
                else:
                    if len(pts_seg) >= 2:
                        _emit_ribbon(pts_seg, slope)
                    pts_seg = []
            if len(pts_seg) >= 2:
                _emit_ribbon(pts_seg, slope)

    if verts and faces:
        mesh_obj = surf_utils.make_mesh_object(
            name="Rear_Diffuser_Mesh_Relief",
            verts=verts,
            faces=faces,
            mat=mat_grille,
            collection=collection,
            recalc_normals=False,
        )
        surf_utils.apply_mirror_x(mesh_obj, clip=False)
        objs.append(mesh_obj)

    return objs


def _build_blank_plate_panel(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Blank solid deep metallic-crimson rectangular center alcove panel (`paint_crimson_dark`, ZERO text)."""
    objs: list[Any] = []
    # Slightly warmer shaded metallic-crimson recessed center plate matching ref_view3_rear.jpg (#77)
    mat_plate = mats.get("paint_crimson") or mats.get("paint_crimson_dark")
    mat_gloss = mats.get("trim_gloss_black")

    pp = spec.BBOXES["rear_plate_panel"]
    pw = pp["abs_x"][1]        # 0.258m half-width
    z_bot = pp["z"][0] + 0.015 # 0.310m (centered vertically inside R5 +14mm higher arch!)
    z_top = pp["z"][1] + 0.013 # 0.428m

    # 1. Deep recessed dark bezel backing plate strictly BEHIND crimson plate
    hx_b, zb_b, zt_b = pw + 0.020, z_bot - 0.015, z_top + 0.015
    back_secs = []
    for i in range(14):
        ax = (i / 13.0) * hx_b
        col = []
        for j in range(6):
            z = zb_b + (zt_b - zb_b) * (j / 5.0)
            col.append((ax, _rear_bumper_y(f, ax, z, spec) + 0.036, z))
        back_secs.append(col)
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Plate_Bezel_Back",
            sections=back_secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=False,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            solidify=0.024,
        )
    )

    # 1b. Hollow dark perimeter bezel frame framing top, bottom & outer edge
    def _add_rim_bar(name: str, x0: float, x1: float, z0: float, z1: float, y_off: float, n_u: int = 12) -> Any:
        secs = []
        for i in range(n_u):
            ax = x0 + (x1 - x0) * (i / (n_u - 1))
            yf = _rear_bumper_y(f, ax, 0.5 * (z0 + z1), spec) + y_off
            yb = yf + 0.044
            secs.append([(ax, yb, z1), (ax, yf, z1), (ax, yf, z0), (ax, yb, z0)])
        return surf_utils.loft_sections(
            name=name,
            sections=secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
        )

    objs.append(_add_rim_bar("Rear_Plate_Rim_Top", 0.0, hx_b, z_top + 0.001, zt_b, y_off=0.012))
    objs.append(_add_rim_bar("Rear_Plate_Rim_Bot", 0.0, hx_b, zb_b, z_bot - 0.001, y_off=0.012))
    side_secs = []
    for j in range(10):
        z = zb_b + (zt_b - zb_b) * (j / 9.0)
        yf = _rear_bumper_y(f, pw + 0.008, z, spec) + 0.012
        yb = yf + 0.044
        side_secs.append([(pw + 0.001, yb, z), (pw + 0.001, yf, z), (hx_b, yf, z), (hx_b, yb, z)])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Plate_Rim_Side",
            sections=side_secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    # 2. Blank solid deep metallic-crimson rectangular center panel (recessed +10mm behind bezel rim!)
    r_c = 0.008
    plate_secs = []
    for i in range(14):
        ax = (i / 13.0) * pw
        corner_inset = 0.0
        if ax > pw - r_c:
            dx = ax - (pw - r_c)
            corner_inset = r_c - math.sqrt(max(0.0, r_c * r_c - dx * dx))
        zb_l = z_bot + corner_inset
        zt_l = z_top - corner_inset
        edge_drop = 0.004 * _smoothstep(pw - 0.012, pw, ax)
        col = []
        for j in range(8):
            v = j / 7.0
            z = zb_l + (zt_l - zb_l) * v
            z_drop = 0.003 * max(_smoothstep(0.14, 0.0, v), _smoothstep(0.86, 1.0, v))
            # Tucked +16mm behind rear_bumper_y -> natural shaded crimson alcove matching ref!
            col.append((ax, _rear_bumper_y(f, ax, z, spec) + 0.016 + edge_drop + z_drop, z))
        plate_secs.append(col)

    objs.append(
        surf_utils.loft_sections(
            name="Rear_Plate_Panel_Crimson",
            sections=plate_secs,
            mat=mat_plate,
            closed_u=False,
            closed_v=False,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            solidify=0.012,
        )
    )
    return objs


def _build_crossbeam_undertray_and_strakes(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Horizontal satin-carbon cross-beam, sealed curved venturi floor & 4 sculpted aero strake fins."""
    objs: list[Any] = []
    mat_carbon = mats.get("carbon_satin") or mats.get("trim_gloss_black")
    mat_gloss = mats.get("trim_gloss_black")

    # 1. Horizontal sculpted protruding cross-beam shelf flush with lower rear bumper
    beam_secs = []
    for i in range(32):
        t = i / 31.0
        ax = t * 0.722
        z_top = 0.236 - 0.004 * (t ** 2.0)
        z_bot = 0.211 - 0.003 * (t ** 2.0)
        corner_tuck = 0.018 * (max(0.0, (t - 0.76) / 0.24) ** 2.0)
        yf = _rear_bumper_y(f, ax, 0.5 * (z_top + z_bot), spec) + 0.006 + corner_tuck
        yb = yf + 0.135
        beam_secs.append([
            (ax, yb, z_top),
            (ax, yf + 0.010, z_top),
            (ax, yf, z_top - 0.005),
            (ax, yf, z_bot + 0.005),
            (ax, yf + 0.010, z_bot),
            (ax, yb, z_bot),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_CrossBeam",
            sections=beam_secs,
            mat=mat_carbon,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            creases=[("v", 2, 0.50), ("v", 3, 0.50)],
            mirror_x=True,
            collection=collection,
            cap_ends=False,
            weighted_normal=True,
        )
    )

    # Small blank unbranded lower center trapezoidal lip accent beneath cross-beam
    tab_secs = []
    for i in range(6):
        ax = (i / 5.0) * 0.068
        yf = _rear_bumper_y(f, ax, 0.208, spec) + 0.004
        tab_secs.append([
            (ax, yf + 0.045, 0.214),
            (ax, yf + 0.002, 0.214),
            (ax, yf + 0.006, 0.203),
            (ax, yf + 0.045, 0.203),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_Center_Lip",
            sections=tab_secs,
            mat=mat_gloss,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
        )
    )

    # 2. Sealed curved lower diffuser apron / venturi floor pan sweeping forward to chassis pan
    floor_secs = []
    y_stations = [
        (0.024, 0.214),
        (0.090, 0.186),
        (0.185, 0.156),
        (0.320, 0.134),
        (0.490, spec.UNDERBODY_Z),
    ]
    for i in range(22):
        t = i / 21.0
        ax = t * 0.708
        y0 = _rear_bumper_y(f, ax, 0.212, spec)
        col = []
        for dy_f, z_f in y_stations:
            tunnel_up = 0.010 * (1.0 - t * t) * _smoothstep(0.04, 0.22, dy_f)
            col.append((ax, y0 + dy_f, z_f + tunnel_up))
        floor_secs.append(col)

    objs.append(
        surf_utils.loft_sections(
            name="Rear_Diffuser_Floor",
            sections=floor_secs,
            mat=mat_carbon,
            closed_u=False,
            closed_v=False,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            solidify=0.010,
        )
    )

    # 3. EXACTLY 4 Sculpted Vertical Aero Strake Fins (2 inner + 2 outer mirrored across X=0)
    strake_configs = [
        ("Rear_Diffuser_Strake_Inner", 0.296, 0.138, 0.226, 0.390),
        ("Rear_Diffuser_Strake_Outer", 0.592, 0.146, 0.222, 0.340),
    ]
    for name, cx, z_low, z_high, length_y in strake_configs:
        y_rear = _rear_bumper_y(f, cx, z_high, spec) + 0.014
        fin_secs = []
        for k in range(12):
            t = k / 11.0
            y = y_rear + t * length_y
            if t < 0.28:
                st = t / 0.28
                zb = z_low + 0.060 * ((1.0 - st) ** 2.0)
            elif t < 0.74:
                zb = z_low + 0.004 * ((t - 0.28) / 0.46)
            else:
                st = (t - 0.74) / 0.26
                zb = z_low + 0.004 + (spec.UNDERBODY_Z - z_low) * (st * st)
            zt = max(zb + 0.014, z_high - 0.072 * (t ** 0.75))
            # Slightly fuller rounded fin thickness catches subtle satin-carbon bevel light
            hw = 0.0058 + 0.0045 * (math.sin(math.pi * _clamp(t, 0.0, 1.0)) ** 0.6)
            hw_bot = hw * 0.74
            fin_secs.append([
                (cx - hw, y, zt),
                (cx + hw, y, zt),
                (cx + hw_bot, y, zb + 0.007),
                (cx, y, zb),
                (cx - hw_bot, y, zb + 0.007),
            ])
        objs.append(
            surf_utils.loft_sections(
                name=name,
                sections=fin_secs,
                mat=mat_carbon,
                closed_u=False,
                closed_v=True,
                subsurf=1,
                creases=[("u", 0, 0.42), ("v", 3, 0.35)],
                mirror_x=True,
                collection=collection,
                cap_ends=True,
                weighted_normal=True,
            )
        )
    return objs


def _build_exhaust_tips(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Dual chunky circular brushed-titanium exhaust tips (~120mm OD, thick chamfered rims) + hollow soot."""
    objs: list[Any] = []
    mat_ti = mats.get("exhaust_titanium")
    mat_soot = mats.get("exhaust_soot")
    mat_collar = mats.get("grille_matte_black")

    cx = 0.498
    cz = 0.322
    r_out = 0.062
    r_in = 0.044

    # Bring brushed-titanium exhaust tips ~10mm cleaner into view4_3q_rear (#77)
    y_exit = _rear_bumper_y(f, cx, cz, spec) - 0.006
    yaw = math.radians(4.0)
    cy_w, sy_w = math.cos(yaw), math.sin(yaw)

    def _xform(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        slash = -0.005 * (lz / r_out)
        ry = ly + slash
        return (
            cx + lx * cy_w + ry * sy_w,
            y_exit + ry * cy_w - lx * sy_w,
            cz + lz,
        )

    n_seg = 48
    ti_prof = [
        (r_out, 0.140),
        (r_out, 0.016),
        (r_out - 0.0020, 0.005),
        (r_out - 0.0058, -0.001),
        (0.5 * (r_out + r_in), -0.003),
        (r_in + 0.0042, -0.001),
        (r_in + 0.0010, 0.006),
        (r_in, 0.020),
        (r_in - 0.001, 0.070),
    ]
    ti_secs = [
        [_xform(math.cos(2.0 * math.pi * s / n_seg) * r, ly, math.sin(2.0 * math.pi * s / n_seg) * r)
         for s in range(n_seg)]
        for r, ly in ti_prof
    ]
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Exhaust_Tip_Titanium",
            sections=ti_secs,
            mat=mat_ti,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
            weighted_normal=True,
        )
    )

    soot_prof = [
        (r_in - 0.0008, 0.044),
        (r_in - 0.0015, 0.095),
        (r_in - 0.0025, 0.165),
        (0.0008, 0.170),
    ]
    soot_secs = [
        [_xform(math.cos(2.0 * math.pi * s / n_seg) * r, ly, math.sin(2.0 * math.pi * s / n_seg) * r)
         for s in range(n_seg)]
        for r, ly in soot_prof
    ]
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Exhaust_Soot_Interior",
            sections=soot_secs,
            mat=mat_soot,
            closed_u=False,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
        )
    )

    col_prof = [(r_out + 0.008, 0.044), (r_out + 0.008, 0.068), (r_out - 0.002, 0.068), (r_out - 0.002, 0.044)]
    col_secs = [
        [_xform(math.cos(2.0 * math.pi * s / 36) * r, ly, math.sin(2.0 * math.pi * s / 36) * r)
         for s in range(36)]
        for r, ly in col_prof
    ]
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Exhaust_Mesh_Collar",
            sections=col_secs,
            mat=mat_collar,
            closed_u=True,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
        )
    )
    return objs


def _build_sensors_and_camera(collection: Any, mats: dict, f: Any, spec: Any) -> list[Any]:
    """Tiny circular outer rear parking sensors + center tucked rear-view camera housing."""
    objs: list[Any] = []
    mat_dark = mats.get("grille_matte_black")

    sx, sz = 0.678, 0.320
    sy = _rear_bumper_y(f, sx, sz, spec) + 0.018
    r_outer, r_inner = 0.0095, 0.0065
    s_secs = [
        [(sx + math.cos(2.0 * math.pi * k / 18) * r, sy + dy, sz + math.sin(2.0 * math.pi * k / 18) * r)
         for k in range(18)]
        for r, dy in [(r_outer, 0.008), (r_outer, -0.001), (r_inner, -0.002), (r_inner, 0.002), (0.002, 0.0025)]
    ]
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Parking_Sensors",
            sections=s_secs,
            mat=mat_dark,
            closed_u=False,
            closed_v=True,
            subsurf=0,
            mirror_x=True,
            collection=collection,
            cap_ends=True,
        )
    )

    cam_y = _rear_bumper_y(f, 0.0, 0.452, spec) + 0.012
    cam_secs = []
    for k in range(5):
        t = k / 4.0
        ax = t * 0.015
        scale = math.sqrt(max(0.15, 1.0 - t * t * 0.65))
        cam_secs.append([
            (ax, cam_y + 0.024, 0.462),
            (ax, cam_y - 0.004 * scale, 0.462),
            (ax, cam_y - 0.005 * scale, 0.447),
            (ax, cam_y + 0.024, 0.447),
        ])
    objs.append(
        surf_utils.loft_sections(
            name="Rear_Camera_Housing",
            sections=cam_secs,
            mat=mat_dark,
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=collection,
            cap_ends=False,
        )
    )
    return objs


def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build complete Round 2 rear fascia assembly (zero-drift synced to body_shell._BodyField)."""
    f = _get_field(spec)
    objs: list[Any] = []
    objs.extend(_build_corner_vents(collection, mats, f, spec))
    objs.extend(_build_diffuser_arch_and_dividers(collection, mats, f, spec))
    objs.extend(_build_exhaust_mesh_and_backing(collection, mats, f, spec))
    objs.extend(_build_blank_plate_panel(collection, mats, f, spec))
    objs.extend(_build_crossbeam_undertray_and_strakes(collection, mats, f, spec))
    objs.extend(_build_exhaust_tips(collection, mats, f, spec))
    objs.extend(_build_sensors_and_camera(collection, mats, f, spec))
    return objs
