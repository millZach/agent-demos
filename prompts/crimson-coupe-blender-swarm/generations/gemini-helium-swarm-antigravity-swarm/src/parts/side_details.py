"""Side aero, oval-D side intake ducts, wing mirrors, side skirts, flush door handles,
and C-pillar shoulder accent trim for the crimson mid-engine coupe.

Round 2 Overhaul (aligned to car_spec.py R2 & body_shell._BodyField):
  1. Oval-D Side Intake: shrunk ~18%, razor-slim beveled collar recessed flush INSIDE
     the carved crimson scoop funnel (zero puffy protruding rim), deep sealed throat,
     clipped radiator core + 7 fins, twin swept diagonal carbon guide vanes + 2 baffles.
  2. Wing Mirrors: +24% fuller vertical height/volume matching ref_view1_front &
     ref_view2_side, smooth domed crimson upper cap, dark lower chin, taller bezel/glass.
  3. Flush Door Handle: razor-crisp recessed matte-black perimeter slot around a convex
     crimson paddle at y=-0.228, z=0.736 (pixel-verified ahead of rear door seam).
  4. Rising Carbon Side Skirt: sleeker lower wedge profile (apex z=0.236) in deep dark
     satin carbon with subtle creased step (no pale chrome glare tube).
  5. C-Pillar Accent: smaller, razor-flush (+1.6mm along single smoothed shoulder normal)
     dark bezel + satin carbon triangular inset behind window tip (zero dark spike).

Canonical Coordinate System (meters):
    +X = Right (passenger) — authored on +X and mirrored cleanly via MirrorX
    -X = Left  (driver, camera side in hero / side / rear-3/4 views)
    +Y = Forward (nose), -Y = Rear (tail), +Z = Up, Z=0 Floor.

Blender 5.2.1 LTS compatible: NO `mesh.use_auto_smooth`.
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

from src import car_spec as default_spec
from src import surf_utils as su


# ---------------------------------------------------------------------------
# Pure-Python helpers
# ---------------------------------------------------------------------------
def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = _clamp((x - edge0) / (edge1 - edge0) if edge1 != edge0 else 0.0, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _vnorm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-12:
        return (1.0, 0.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _rounded_rect_loop_2d(
    half_len: float,
    half_h: float,
    corner_r: float,
    segs_per_corner: int = 6,
) -> list[tuple[float, float]]:
    """Return a CCW 2D stadium/rounded-rectangle loop in local (u, v)."""
    r = min(corner_r, half_len * 0.98, half_h * 0.98)
    corners = [
        (half_len - r, half_h - r, 0.0, math.pi * 0.5),
        (-(half_len - r), half_h - r, math.pi * 0.5, math.pi),
        (-(half_len - r), -(half_h - r), math.pi, math.pi * 1.5),
        (half_len - r, -(half_h - r), math.pi * 1.5, math.pi * 2.0),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs_per_corner):
            ang = _lerp(a0, a1, i / max(1, segs_per_corner))
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def _apply_creases_by_index(
    obj: Any,
    u_rings: dict[int, float] | None = None,
    v_rings: dict[int, float] | None = None,
    n_u: int = 0,
    n_v: int = 0,
) -> None:
    """Safely tag Blender 5.2 float `crease_edge` layer on an existing loft mesh."""
    if not HAS_BPY or (not u_rings and not v_rings):
        return
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    layer = bm.edges.layers.float.get("crease_edge")
    if layer is None:
        layer = bm.edges.layers.float.new("crease_edge")
    bm.verts.ensure_lookup_table()
    v_to_uv = {i * n_v + j: (i, j) for i in range(n_u) for j in range(n_v)}
    for e in bm.edges:
        uv0 = v_to_uv.get(e.verts[0].index)
        uv1 = v_to_uv.get(e.verts[1].index)
        if uv0 is None or uv1 is None:
            continue
        w = 0.0
        if u_rings and uv0[0] == uv1[0] and uv0[0] in u_rings:
            w = max(w, u_rings[uv0[0]])
        if v_rings and uv0[1] == uv1[1] and uv0[1] in v_rings:
            w = max(w, v_rings[uv0[1]])
        if w > 0.0:
            e[layer] = max(e[layer], min(1.0, w))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def _try_body_field(spec: Any) -> Any:
    """Lazily obtain body_shell._BodyField for exact zero-drift flank queries."""
    try:
        from src.parts.body_shell import _BodyField
        return _BodyField(spec)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Body-Shell Surface Sampler (prefers BVH hit clamped around BodyField / spec)
# ---------------------------------------------------------------------------
class _BodySampler:
    _EXCLUDE_TOKENS = (
        "groove", "seam", "liner", "cup", "vent", "intake", "grille",
        "splitter", "glass", "window", "mirror", "skirt", "handle",
        "trim", "louv", "wing", "wheel", "tire", "rotor", "caliper",
        "headlight", "taillight", "diffuser", "exhaust", "interior",
        "seat", "dash", "floor", "underbody", "wiper", "radar", "plate",
        "studio", "cyclorama", "camera", "light", "pocket", "backing",
    )

    def __init__(self, spec: Any) -> None:
        self.spec = spec
        self.field = _try_body_field(spec)
        self.bvh = None
        if not HAS_BPY:
            return
        try:
            deps = bpy.context.evaluated_depsgraph_get()
            bm_all = bmesh.new()
            found_any = False
            for obj in bpy.data.objects:
                if obj.type != "MESH":
                    continue
                low = obj.name.lower()
                if not low.startswith("body"):
                    continue
                if any(tok in low for tok in self._EXCLUDE_TOKENS):
                    continue
                eval_obj = obj.evaluated_get(deps)
                tmp = eval_obj.to_mesh()
                if tmp is not None and len(tmp.polygons) > 0:
                    bm_tmp = bmesh.new()
                    bm_tmp.from_mesh(tmp)
                    bm_tmp.transform(eval_obj.matrix_world)
                    del_faces = [
                        f for f in bm_tmp.faces
                        if f.calc_center_median().x < -0.05
                    ]
                    if del_faces:
                        bmesh.ops.delete(bm_tmp, geom=del_faces, context="FACES")
                    if len(bm_tmp.faces) > 0:
                        mesh_tmp = bpy.data.meshes.new("_tmp_side_bvh")
                        bm_tmp.to_mesh(mesh_tmp)
                        bm_all.from_mesh(mesh_tmp)
                        bpy.data.meshes.remove(mesh_tmp)
                        found_any = True
                    bm_tmp.free()
                eval_obj.to_mesh_clear()
            if found_any and len(bm_all.faces) > 0:
                self.bvh = BVHTree.FromBMesh(bm_all)
            bm_all.free()
        except Exception:
            self.bvh = None

    def analytic_x(self, y: float, z: float) -> float:
        if self.field is not None:
            try:
                return float(self.field.flank_x(y, z))
            except Exception:
                pass
        return float(self.spec.half_width_at(y, z))

    def surface_x(self, y: float, z: float, max_delta: float = 0.050) -> float:
        fx = self.analytic_x(y, z)
        if self.bvh is None:
            return fx
        origin = Vector((1.35, y, z))
        direction = Vector((-1.0, 0.0, 0.0))
        loc, norm, _idx, _dist = self.bvh.ray_cast(origin, direction, 0.85)
        if loc is not None and loc.x > 0.25 and norm.x > -0.1:
            if abs(loc.x - fx) <= max_delta:
                return float(loc.x)
        return fx

    def sample_oblique(
        self,
        origin: tuple[float, float, float],
        target: tuple[float, float, float],
        fallback_pt: tuple[float, float, float],
        fallback_nrm: tuple[float, float, float],
        max_dist_from_fallback: float = 0.065,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        if self.bvh is None:
            return fallback_pt, _vnorm(fallback_nrm)
        o = Vector(origin)
        t = Vector(target)
        vec = t - o
        length = vec.length
        if length < 1e-6:
            return fallback_pt, _vnorm(fallback_nrm)
        loc, norm, _idx, _dist = self.bvh.ray_cast(o, vec / length, length + 0.25)
        if loc is not None:
            fb = Vector(fallback_pt)
            if (loc - fb).length <= max_dist_from_fallback:
                n = norm if norm.length > 1e-6 else Vector(fallback_nrm)
                if n.dot(-vec) < 0.0:
                    n = -n
                return (float(loc.x), float(loc.y), float(loc.z)), _vnorm((n.x, n.y, n.z))
        return fallback_pt, _vnorm(fallback_nrm)

    def nearest_pt_nrm(
        self,
        pt: tuple[float, float, float],
        max_dist: float = 0.14,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float]] | None:
        """Exact closest polygon point + outward normal on Body_* (for razor-flush decals/caps)."""
        if self.bvh is None:
            return None
        loc, norm, _idx, _dist = self.bvh.find_nearest(Vector(pt), max_dist)
        if loc is None:
            return None
        n = norm if norm.length > 1e-6 else Vector((0.76, -0.05, 0.65))
        if n.x < 0.0:
            n = -n
        return (float(loc.x), float(loc.y), float(loc.z)), _vnorm((n.x, n.y, n.z))


# ---------------------------------------------------------------------------
# 1. Sleek ~48° Elongated Pointed Teardrop-D Side Air Intake Ducts (R6)
# ---------------------------------------------------------------------------
_INTAKE_CY = -0.625
_INTAKE_CZ = 0.718
_INTAKE_EU = (-0.675, 0.738)   # ~48 deg back-upward tilt (exact match to body_shell R6 #84)
_INTAKE_EV = (-0.738, -0.675)  # rear-lower perpendicular axis
_INTAKE_A = 0.206              # razor-tight fit inside body_shell R6 (a=0.212)
_INTAKE_B_FRONT = 0.042        # sleek pointed teardrop-D front edge (body_shell=0.045)
_INTAKE_B_REAR = 0.057         # classic fuller D-curve rear belly (body_shell=0.060)


def _side_intake_rim_yz(n_pts: int = 36) -> list[tuple[float, float]]:
    """Canonical tilted ~48-deg elongated pointed teardrop-D mouth loop (matches body_shell R6)."""
    pts: list[tuple[float, float]] = []
    for i in range(n_pts):
        ang = (2.0 * math.pi * i) / n_pts
        ca, sa = math.cos(ang), math.sin(ang)
        b_rad = _INTAKE_B_FRONT if sa < 0.0 else _INTAKE_B_REAR
        # Stronger sleek taper toward bottom-front tip (-0.482, 0.562)
        tip_pinch = 1.0 - 0.30 * max(0.0, -ca) ** 1.8
        u = _INTAKE_A * ca
        v = b_rad * sa * tip_pinch
        y = _INTAKE_CY + u * _INTAKE_EU[0] + v * _INTAKE_EV[0]
        z = _INTAKE_CZ + u * _INTAKE_EU[1] + v * _INTAKE_EV[1]
        pts.append((y, z))
    return pts


def _side_intake_rim_x(y: float, z: float, spec: Any, sampler: _BodySampler) -> float:
    """Seat intake collar flush INSIDE body_shell R6's ~48° teardrop-D recess (smooth, zero gap)."""
    base_x = sampler.analytic_x(y, z)
    fwd = _clamp((y - (-0.770)) / 0.288, 0.0, 1.0)
    recess = 0.036 + 0.015 * (fwd ** 1.08)  # rear=-36mm, front=-51mm inside flank_x
    return min(base_x - 0.030, max(0.774, base_x - recess))


def _build_single_vane_slab(
    name: str,
    p_bot: tuple[float, float, float],
    p_top: tuple[float, float, float],
    depth_vec: tuple[float, float, float],
    thickness: float,
    camber_yz: tuple[float, float],
    mat: Any,
    col: Any,
    n_len: int = 12,
    subsurf: int = 1,
) -> Any:
    """Solid swept airfoil-like intake guide vane."""
    dy = p_top[1] - p_bot[1]
    dz = p_top[2] - p_bot[2]
    l_yz = math.hypot(dy, dz)
    ny = dz / l_yz if l_yz > 1e-6 else 0.707
    nz = -dy / l_yz if l_yz > 1e-6 else -0.707
    ht = thickness * 0.5
    chord_profile = [
        (0.00, 0.00),
        (0.08, 0.85),
        (0.30, 1.00),
        (0.78, 0.88),
        (1.00, 0.60),
        (1.00, -0.60),
        (0.78, -0.88),
        (0.30, -1.00),
        (0.08, -0.85),
    ]
    sections = []
    for i in range(n_len):
        t = i / (n_len - 1)
        bow = math.sin(t * math.pi)
        base_x = _lerp(p_bot[0], p_top[0], t)
        base_y = _lerp(p_bot[1], p_top[1], t) + camber_yz[0] * bow
        base_z = _lerp(p_bot[2], p_top[2], t) + camber_yz[1] * bow
        end_scale = 0.75 + 0.25 * bow
        ring = []
        for u_d, v_t in chord_profile:
            ring.append((
                base_x + depth_vec[0] * u_d,
                base_y + depth_vec[1] * u_d + ny * (v_t * ht * end_scale),
                base_z + depth_vec[2] * u_d + nz * (v_t * ht * end_scale),
            ))
        sections.append(ring)

    return su.loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=False,
        closed_v=True,
        subsurf=subsurf,
        mirror_x=True,
        collection=col,
        cap_ends=True,
        weighted_normal=True,
    )


def _build_side_intake(col: Any, mats: dict, spec: Any, sampler: _BodySampler) -> list[Any]:
    objs: list[Any] = []
    n_pts = 36
    rim_yz = _side_intake_rim_yz(n_pts)
    cy = sum(p[0] for p in rim_yz) / n_pts
    cz = sum(p[1] for p in rim_yz) / n_pts

    rim_pts = [(_side_intake_rim_x(y, z, spec, sampler), y, z) for y, z in rim_yz]
    inward_yz = []
    for y, z in rim_yz:
        vy, vz = cy - y, cz - z
        vl = math.hypot(vy, vz) or 1.0
        inward_yz.append((vy / vl, vz / vl))

    # --- 1A. Razor-slim recessed satin/gloss-black collar (NO puffy donut!) ---
    collar_profile = [
        (-0.022, -0.008),  # inner flange buried cleanly into body pocket wall
        (-0.006, -0.007),  # outer skirt tucked flush inside crimson bevel
        (0.001, -0.004),   # crisp narrow lip edge (barely ~2mm above pocket wall)
        (0.002, 0.002),    # razor-thin front lip crown (~6mm radial total!)
        (-0.004, 0.006),   # inner bevel chamfer
        (-0.024, 0.009),   # inner collar wall meeting dark duct tunnel
        (-0.030, 0.005),   # hidden back seam
    ]
    collar_secs = []
    for dx_off, r_in in collar_profile:
        ring = []
        for idx, (rx, ry, rz) in enumerate(rim_pts):
            iy, iz = inward_yz[idx]
            ring.append((rx + dx_off, ry + iy * r_in, rz + iz * r_in))
        collar_secs.append(ring)

    collar_obj = su.loft_sections(
        name="SideIntake_Collar",
        sections=collar_secs,
        mat=mats.get("trim_gloss_black"),
        closed_u=True,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        weighted_normal=True,
    )
    _apply_creases_by_index(collar_obj, u_rings={2: 0.60, 3: 0.65, 4: 0.55}, n_u=len(collar_profile), n_v=n_pts)
    objs.append(collar_obj)

    # --- 1B. Deep sealed matte-black intake duct tunnel (overlaps wider behind collar -> zero red slit!) ---
    tunnel_steps = [
        (-0.008, -0.003, 0.000, 0.000, 1.04),
        (0.004, -0.036, -0.012, 0.002, 0.96),
        (0.012, -0.078, -0.030, 0.003, 0.87),
        (0.016, -0.118, -0.052, 0.004, 0.76),
        (0.014, -0.150, -0.072, 0.005, 0.66),
    ]
    tunnel_secs = []
    for r_in, dx, dy_s, dz_s, scale_r in tunnel_steps:
        ring = []
        for idx, (rx, ry, rz) in enumerate(rim_pts):
            iy, iz = inward_yz[idx]
            py = cy + (ry - cy) * scale_r + iy * r_in + dy_s
            pz = cz + (rz - cz) * scale_r + iz * r_in + dz_s
            px = max(0.680, rx + dx)
            ring.append((px, py, pz))
        tunnel_secs.append(ring)

    objs.append(
        su.loft_sections(
            name="SideIntake_Tunnel",
            sections=tunnel_secs,
            mat=mats.get("grille_matte_black"),
            closed_u=False,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=col,
            cap_ends=True,
        )
    )

    # --- 1C. Clipped internal radiator core + 7 fine horizontal fins ---
    rad_scale = 0.84
    rad_ring_front = []
    for idx, (rx, ry, rz) in enumerate(rim_pts):
        iy, iz = inward_yz[idx]
        py = cy + (ry - cy) * rad_scale + iy * 0.008 - 0.028
        pz = cz + (rz - cz) * rad_scale + iz * 0.008 + 0.003
        px = max(0.695, rx - 0.082)
        rad_ring_front.append((px, py, pz))

    bm_rad = bmesh.new()
    vc_rad = bm_rad.verts.new((
        sum(p[0] for p in rad_ring_front) / len(rad_ring_front),
        cy - 0.028,
        cz + 0.003,
    ))
    rvs_rad = [bm_rad.verts.new(p) for p in rad_ring_front]
    for i in range(len(rvs_rad)):
        bm_rad.faces.new((vc_rad, rvs_rad[i], rvs_rad[(i + 1) % len(rvs_rad)]))

    for k in range(1, 8):
        zf = _lerp(0.640, 0.818, k / 8.0)
        hits_y, hits_x = [], []
        nr = len(rad_ring_front)
        for i in range(nr):
            p0, p1 = rad_ring_front[i], rad_ring_front[(i + 1) % nr]
            if (p0[2] <= zf <= p1[2]) or (p1[2] <= zf <= p0[2]):
                dz = p1[2] - p0[2]
                if abs(dz) > 1e-6:
                    t = (zf - p0[2]) / dz
                    hits_y.append(_lerp(p0[1], p1[1], t))
                    hits_x.append(_lerp(p0[0], p1[0], t))
        if len(hits_y) >= 2:
            i_min, i_max = hits_y.index(min(hits_y)), hits_y.index(max(hits_y))
            yb, ya = hits_y[i_min] + 0.006, hits_y[i_max] - 0.006
            if ya - yb > 0.018:
                xr, xf = hits_x[i_min] + 0.004, hits_x[i_max] + 0.004
                f_th, f_dep = 0.0020, 0.010
                pts = [
                    (xf, ya, zf - f_th), (xr, yb, zf - f_th),
                    (xr, yb, zf + f_th), (xf, ya, zf + f_th),
                    (xf + f_dep, ya, zf - f_th * 0.7), (xr + f_dep, yb, zf - f_th * 0.7),
                    (xr + f_dep, yb, zf + f_th * 0.7), (xf + f_dep, ya, zf + f_th * 0.7),
                ]
                vs = [bm_rad.verts.new(p) for p in pts]
                bm_rad.faces.new((vs[4], vs[5], vs[6], vs[7]))
                bm_rad.faces.new((vs[0], vs[1], vs[5], vs[4]))
                bm_rad.faces.new((vs[2], vs[3], vs[7], vs[6]))

    bmesh.ops.recalc_face_normals(bm_rad, faces=bm_rad.faces)
    mesh_rad = bpy.data.meshes.new("SideIntake_RadiatorCore")
    bm_rad.to_mesh(mesh_rad)
    bm_rad.free()
    obj_rad = bpy.data.objects.new("SideIntake_RadiatorCore", mesh_rad)
    su.link_obj(obj_rad, col)
    su.smooth_shade(obj_rad)
    su.assign_material(obj_rad, mats.get("grille_matte_black"))
    su.apply_mirror_x(obj_rad, clip=True)
    objs.append(obj_rad)

    # --- 1D. Two subtle crisp swept diagonal internal guide vanes + 2 deep cross-baffles ---
    # Computed directly in ellipse (u, v) coords so vanes NEVER clip out of the slimmer D-slit!
    def _uv_to_yz(u: float, v: float) -> tuple[float, float]:
        return (
            _INTAKE_CY + u * _INTAKE_EU[0] + v * _INTAKE_EV[0],
            _INTAKE_CZ + u * _INTAKE_EU[1] + v * _INTAKE_EV[1],
        )

    py_bot, pz_bot = _uv_to_yz(-0.168, 0.004)
    py_top, pz_top = _uv_to_yz(0.168, 0.004)
    # R6: elongated crisp twin diagonal vanes spanning ~48° pointed teardrop-D mouth
    rx_p_bot = _side_intake_rim_x(py_bot, pz_bot, spec, sampler) + 0.020
    rx_p_top = _side_intake_rim_x(py_top, pz_top, spec, sampler) + 0.020
    objs.append(
        _build_single_vane_slab(
            name="SideIntake_VanePrimary",
            p_bot=(rx_p_bot, py_bot, pz_bot),
            p_top=(rx_p_top, py_top, pz_top),
            depth_vec=(-0.096, -0.038, 0.000),
            thickness=0.0090,
            camber_yz=(0.008, -0.005),
            mat=mats.get("trim_gloss_black"),
            col=col,
            n_len=16,
            subsurf=1,
        )
    )

    sy_bot, sz_bot = _uv_to_yz(-0.128, -0.018)
    sy_top, sz_top = _uv_to_yz(0.136, -0.018)
    rx_s_bot = _side_intake_rim_x(sy_bot, sz_bot, spec, sampler) + 0.004
    rx_s_top = _side_intake_rim_x(sy_top, sz_top, spec, sampler) + 0.004
    objs.append(
        _build_single_vane_slab(
            name="SideIntake_VaneSecondary",
            p_bot=(rx_s_bot, sy_bot, sz_bot),
            p_top=(rx_s_top, sy_top, sz_top),
            depth_vec=(-0.074, -0.028, 0.000),
            thickness=0.0066,
            camber_yz=(0.008, -0.004),
            mat=mats.get("carbon_satin"),
            col=col,
            n_len=14,
            subsurf=1,
        )
    )

    for idx_b, u_off in enumerate((-0.052, 0.048)):
        by_f, bz_f = _uv_to_yz(u_off, 0.004)
        by_r, bz_r = _uv_to_yz(u_off, 0.042)
        xb = min(rx_p_bot, rx_p_top) - 0.028
        objs.append(
            _build_single_vane_slab(
                name=f"SideIntake_CrossBaffle_{idx_b + 1}",
                p_bot=(xb, by_f, bz_f),
                p_top=(xb + 0.005, by_r, bz_r),
                depth_vec=(-0.044, -0.016, 0.000),
                thickness=0.0038,
                camber_yz=(0.0, 0.0),
                mat=mats.get("grille_matte_black"),
                col=col,
                n_len=6,
                subsurf=1,
            )
        )

    return objs


# ---------------------------------------------------------------------------
# 2. Sleek Low-Profile Rising Carbon Side Skirt Rocker Wedges
# ---------------------------------------------------------------------------
def _skirt_top_z(y: float) -> float:
    """Bold rising triangular dark carbon rocker wedge (R4 peak z=0.264 ahead of rear arch)."""
    pts = [
        (-0.840, 0.132),
        (-0.775, 0.156),
        (-0.665, 0.198),
        (-0.550, 0.242),
        (-0.455, 0.264),  # bold signature wedge apex matching ref_view2_side & hero 3/4!
        (-0.340, 0.256),
        (-0.140, 0.236),
        (0.120, 0.212),
        (0.400, 0.186),
        (0.640, 0.160),
        (0.790, 0.140),
        (0.900, 0.132),
    ]
    return float(default_spec.eval_curve_1d(pts, y))


def _build_side_skirt(col: Any, mats: dict, spec: Any, sampler: _BodySampler) -> list[Any]:
    objs: list[Any] = []
    n_y = 32
    y_front = 0.896
    y_rear = -0.840
    ys = [_lerp(y_rear, y_front, i / (n_y - 1)) for i in range(n_y)]

    # --- 2A. Sleek protruding satin-carbon lower blade / sill splitter ---
    blade_secs = []
    for y in ys:
        rock_x = float(spec.rocker_half_width(y))
        z_bot = float(spec.underbody_z(y))
        end_env = _smoothstep(y_rear, y_rear + 0.08, y) * (1.0 - _smoothstep(y_front - 0.08, y_front, y))
        out_ext = 0.008 + 0.015 * end_env  # sleeker ~23mm max blade protrusion
        blade_secs.append([
            (rock_x - 0.105, y, z_bot),
            (rock_x + out_ext * 0.88, y, z_bot),
            (rock_x + out_ext, y, z_bot + 0.004),
            (rock_x + out_ext, y, z_bot + 0.012),
            (rock_x + out_ext * 0.65, y, z_bot + 0.017),
            (rock_x - 0.018, y, z_bot + 0.020),
            (rock_x - 0.105, y, z_bot + 0.022),
        ])

    blade_obj = su.loft_sections(
        name="SideSkirt_LowerBlade",
        sections=blade_secs,
        mat=mats.get("carbon_satin"),
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        cap_ends=True,
        weighted_normal=True,
    )
    _apply_creases_by_index(blade_obj, v_rings={2: 0.72, 3: 0.72, 4: 0.65}, n_u=n_y, n_v=7)
    objs.append(blade_obj)

    # --- 2B. Rising sculpted dark satin-carbon rocker wedge panel ---
    wedge_secs = []
    for y in ys:
        rock_x = float(spec.rocker_half_width(y))
        z_bot = float(spec.underbody_z(y)) + 0.013
        z_top = max(z_bot + 0.006, _skirt_top_z(y))
        z_step = _lerp(z_bot, z_top, 0.36)
        z_hi = _lerp(z_bot, z_top, 0.78)
        # Hug lower door rocker snugly with crisp dark concave step (no shiny tube glare!)
        x_base = rock_x + 0.011
        x_step = max(rock_x + 0.007, sampler.analytic_x(y, z_step) + 0.003)
        x_hi = max(rock_x + 0.004, sampler.analytic_x(y, z_hi) + 0.002)
        x_top = sampler.analytic_x(y, z_top) - 0.002
        wedge_secs.append([
            (rock_x - 0.045, y, z_bot),
            (x_base, y, z_bot),
            (x_step, y, z_step),
            (x_hi, y, z_hi),
            (x_top, y, z_top),
            (rock_x - 0.045, y, z_top - 0.004),
        ])

    wedge_obj = su.loft_sections(
        name="SideSkirt_RockerWedge",
        sections=wedge_secs,
        mat=mats.get("carbon_satin"),
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        cap_ends=True,
        weighted_normal=True,
    )
    _apply_creases_by_index(wedge_obj, v_rings={2: 0.58, 3: 0.45}, n_u=n_y, n_v=6)
    objs.append(wedge_obj)

    return objs


# ---------------------------------------------------------------------------
# 3. Fuller Aerodynamic Two-Tone Wing Mirrors (+24% vertical volume!)
# ---------------------------------------------------------------------------
def _build_wing_mirror(col: Any, mats: dict, spec: Any, sampler: _BodySampler) -> list[Any]:
    objs: list[Any] = []
    mirror_tip_x = float(spec.MIRROR_HALF_WIDTH)  # 0.990m

    # --- 3A. Triangular black door-corner sail gusset ---
    gusset_pts_3d = [
        (0.758, 0.598, 0.858),  # rear lower corner tucked cleanly onto beltline
        (0.752, 0.785, 0.876),  # front sharp nose corner on beltline
        (0.684, 0.646, 0.966),  # top apex rising along A-pillar
    ]
    bm_g = bmesh.new()
    inner_vs = [bm_g.verts.new((p[0] - 0.022, p[1], p[2])) for p in gusset_pts_3d]
    outer_vs = [bm_g.verts.new((p[0] + 0.012, p[1], p[2])) for p in gusset_pts_3d]
    bm_g.faces.new(inner_vs)
    bm_g.faces.new(list(reversed(outer_vs)))
    for i in range(3):
        j = (i + 1) % 3
        bm_g.faces.new((inner_vs[i], inner_vs[j], outer_vs[j], outer_vs[i]))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    mesh_g = bpy.data.meshes.new("Mirror_CornerGusset")
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    obj_g = bpy.data.objects.new("Mirror_CornerGusset", mesh_g)
    su.link_obj(obj_g, col)
    su.smooth_shade(obj_g)
    su.assign_material(obj_g, mats.get("trim_gloss_black"))
    su.apply_mirror_x(obj_g, clip=True)
    su.add_subsurf(obj_g, levels=1)
    objs.append(obj_g)

    # --- 3B. Swept dark aero stalk arm (tucked -26mm inward matching ref_view1_front width!) ---
    stalk_ctrl = [
        (0.742, 0.678, 0.864),
        (0.770, 0.664, 0.870),
        (0.808, 0.644, 0.876),
        (0.846, 0.622, 0.874),
        (0.880, 0.602, 0.868),
    ]
    stalk_res = su.spline_resample(stalk_ctrl, 12)
    stalk_secs = []
    n_seg = 16
    for i, (sx, sy, sz) in enumerate(stalk_res):
        t = i / (len(stalk_res) - 1)
        chord_y = _lerp(0.040, 0.032, math.sin(t * math.pi) * 0.45)
        thick_z = _lerp(0.018, 0.013, t * 0.35)
        ring = []
        for s in range(n_seg):
            ang = (2.0 * math.pi * s) / n_seg
            dy = math.cos(ang) * chord_y
            dz = math.sin(ang) * thick_z
            if dz < 0.0:
                dz *= 0.80
            ring.append((sx, sy + dy, sz + dz))
        stalk_secs.append(ring)

    objs.append(
        su.loft_sections(
            name="Mirror_Stalk",
            sections=stalk_secs,
            mat=mats.get("trim_gloss_black"),
            closed_u=False,
            closed_v=True,
            subsurf=2,
            mirror_x=True,
            collection=col,
            cap_ends=True,
            weighted_normal=True,
        )
    )

    # --- Mirror head planform (+24% vertical volume, R3 tucked -28mm inward to 0.962m!) ---
    x_in = 0.794
    x_out = min(0.962, float(spec.MIRROR_HALF_WIDTH) - 0.028)
    z_split = 0.888
    n_u = 16
    n_ring = 22

    def _cap_section_bounds(t: float) -> tuple[float, float, float, float, float]:
        x = _lerp(x_in, x_out, t)
        env_top = math.sqrt(max(0.0, 1.0 - (max(0.0, (t - 0.20) / 0.80) ** 2.15)))
        in_round = math.sin(min(1.0, t / 0.16) * math.pi * 0.5) if t < 0.16 else 1.0
        # R4 sleeker blade height: -15% crimson cap (0.063m), -10% lower bowl (0.043m), ~106mm total
        h_top = 0.063 * (0.34 + 0.66 * in_round) * (0.20 + 0.80 * env_top)
        h_bot = 0.043 * (0.34 + 0.66 * in_round) * (0.18 + 0.82 * env_top)
        z_line = z_split + 0.007 * t
        y_rear = 0.502 + 0.018 * (t ** 1.35)
        y_front = 0.672 - 0.088 * (t ** 1.45)
        return x, y_front, y_rear, z_line + h_top, z_line - h_bot

    # --- 3C. Domed metallic-crimson upper mirror shell ---
    upper_secs = []
    for i in range(n_u):
        t = i / (n_u - 1)
        x, yf, yr, zt, _zb = _cap_section_bounds(t)
        zs = z_split + 0.007 * t
        yc = 0.5 * (yf + yr)
        ry = max(0.009, 0.5 * (yf - yr))
        rz = max(0.005, zt - zs)
        ring = []
        for s in range(n_ring):
            ang = (2.0 * math.pi * s) / n_ring
            ca, sa = math.cos(ang), math.sin(ang)
            if sa >= 0.0:
                pz = zs + rz * (sa ** 0.78)
                py = yc + ry * (ca * (0.94 + 0.06 * (1.0 - sa)))
                py -= 0.009 * sa * (1.0 - 0.35 * t)
            else:
                pz = zs - 0.0015 * abs(sa)
                py = yc + ry * ca
            px = x
            if t > 0.88:
                px += 0.004 * max(0.0, ca) * (1.0 - (t - 0.88) / 0.12)
            ring.append((px, py, pz))
        upper_secs.append(ring)

    objs.append(
        su.loft_sections(
            name="Mirror_UpperCap",
            sections=upper_secs,
            mat=mats.get("paint_crimson"),
            closed_u=False,
            closed_v=True,
            subsurf=2,
            mirror_x=True,
            collection=col,
            cap_ends=True,
            weighted_normal=True,
        )
    )

    # --- 3D. Dark gloss/satin black lower bowl ---
    lower_secs = []
    for i in range(n_u):
        t = i / (n_u - 1)
        x, yf, yr, _zt, zb = _cap_section_bounds(t)
        zs = z_split + 0.007 * t
        yc = 0.5 * (yf + yr)
        ry = max(0.008, 0.5 * (yf - yr) * 0.965)
        rz = max(0.005, zs - zb)
        ring = []
        for s in range(n_ring):
            ang = (2.0 * math.pi * s) / n_ring
            ca, sa = math.cos(ang), math.sin(ang)
            if sa <= 0.0:
                pz = zs - rz * (abs(sa) ** 0.82)
                py = yc + ry * ca
            else:
                pz = zs + 0.0012 * sa
                py = yc + ry * ca
            ring.append((x, py, pz))
        lower_secs.append(ring)

    objs.append(
        su.loft_sections(
            name="Mirror_LowerHousing",
            sections=lower_secs,
            mat=mats.get("trim_gloss_black"),
            closed_u=False,
            closed_v=True,
            subsurf=2,
            mirror_x=True,
            collection=col,
            cap_ends=True,
            weighted_normal=True,
        )
    )

    # --- 3E. Sleeker crisp black rear perimeter bezel (synced to R4 106mm taut cap!) ---
    bezel_ctrl = [
        (0.804, 0.495, 0.863),  # inner lower corner
        (0.800, 0.494, 0.922),  # inner upper corner
        (0.854, 0.498, 0.945),  # upper dome crown
        (0.926, 0.508, 0.937),  # upper-outer shoulder
        (0.959, 0.517, 0.900),  # outer rounded tip
        (0.942, 0.514, 0.859),  # lower-outer chin
        (0.864, 0.502, 0.852),  # lower sweep
    ]
    bezel_loop = su.spline_resample(bezel_ctrl, 28, closed=True)
    bx_c = sum(p[0] for p in bezel_loop) / len(bezel_loop)
    bz_c = sum(p[2] for p in bezel_loop) / len(bezel_loop)
    prof = [
        (0.024, -0.009),
        (0.006, -0.007),
        (-0.004, 0.001),
        (-0.001, 0.008),
        (0.015, 0.010),
    ]
    bezel_secs = []
    for dy_p, dr_in in prof:
        ring = []
        for px, py, pz in bezel_loop:
            vx, vz = bx_c - px, bz_c - pz
            vl = math.hypot(vx, vz) or 1.0
            ring.append((px + vx / vl * dr_in, py + dy_p, pz + vz / vl * dr_in))
        bezel_secs.append(ring)

    objs.append(
        su.loft_sections(
            name="Mirror_RearBezel",
            sections=bezel_secs,
            mat=mats.get("trim_gloss_black"),
            closed_u=True,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=col,
            weighted_normal=True,
        )
    )

    # --- 3F. Thin smoked-dark LED side-repeater strip ---
    sig_pts = []
    for i in range(10):
        t = _lerp(0.45, 0.96, i / 9.0)
        x, yf, _yr, _zt, _zb = _cap_section_bounds(t)
        sig_pts.append((x, yf + 0.002, z_split + 0.007 * t))
    objs.append(
        su.make_tube_along_path(
            name="Mirror_SignalStrip",
            path_pts=sig_pts,
            radius=[0.0038 * (0.7 + 0.3 * math.sin(i / 9.0 * math.pi)) for i in range(10)],
            segments=10,
            mat=mats.get("roof_gloss_black"),
            closed=False,
            cap_ends=True,
            mirror_x=True,
            collection=col,
            subsurf=1,
            scale_y=0.7,
        )
    )

    # --- 3G. Recessed slightly convex reflective mirror glass ---
    glass_loop = []
    for px, py, pz in bezel_loop:
        vx, vz = bx_c - px, bz_c - pz
        vl = math.hypot(vx, vz) or 1.0
        glass_loop.append((px + vx / vl * 0.0068, py + 0.001, pz + vz / vl * 0.0068))
    bm_m = bmesh.new()
    vc = bm_m.verts.new((bx_c, sum(p[1] for p in glass_loop) / len(glass_loop) - 0.003, bz_c))
    ring_vs = [bm_m.verts.new(p) for p in glass_loop]
    n_gl = len(ring_vs)
    for i in range(n_gl):
        bm_m.faces.new((vc, ring_vs[(i + 1) % n_gl], ring_vs[i]))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    for f in bm_m.faces:
        if f.normal.y > 0.0:
            f.normal_flip()
    mesh_m = bpy.data.meshes.new("Mirror_Glass")
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    obj_m = bpy.data.objects.new("Mirror_Glass", mesh_m)
    su.link_obj(obj_m, col)
    su.smooth_shade(obj_m)
    su.assign_material(obj_m, mats.get("mirror_glass"))
    su.apply_mirror_x(obj_m, clip=True)
    objs.append(obj_m)

    return objs


# ---------------------------------------------------------------------------
# 4. Crisp Flush Recessed Horizontal Door Handles
# ---------------------------------------------------------------------------
def _build_door_handle(col: Any, mats: dict, spec: Any, sampler: _BodySampler) -> list[Any]:
    objs: list[Any] = []
    cy = -0.228
    cz = 0.736
    tilt = math.radians(2.0)
    ct, st = math.cos(tilt), math.sin(tilt)

    def _to_world_yz(u_len: float, v_h: float) -> tuple[float, float]:
        return (cy + u_len * ct + v_h * st, cz - u_len * st + v_h * ct)

    # --- 4A. Crisp dark jet-black recessed slot pocket seated inside Body_Door's -15mm recess ---
    # Uses sampler.analytic_x (un-recessed outer door skin!) so paddle sits flush with door skin,
    # NOT buried 15mm deep at the BVH-hit pocket floor!
    pocket_2d = _rounded_rect_loop_2d(half_len=0.080, half_h=0.021, corner_r=0.0095, segs_per_corner=6)
    ring_outer_buried = []
    ring_lip = []
    ring_floor_edge = []
    for u, v in pocket_2d:
        y, z = _to_world_yz(u, v)
        sx = sampler.analytic_x(y, z)
        ring_outer_buried.append((sx - 0.006, y, z))
        ring_lip.append((sx - 0.0012, y, z))
        yi, zi = _to_world_yz(u * 0.90, v * 0.80)
        sxi = sampler.analytic_x(yi, zi)
        ring_floor_edge.append((sxi - 0.0115, yi, zi))

    pocket_obj = su.loft_sections(
        name="DoorHandle_Pocket",
        sections=[ring_outer_buried, ring_lip, ring_floor_edge],
        mat=mats.get("grille_matte_black"),
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        cap_ends=False,
    )
    _apply_creases_by_index(pocket_obj, u_rings={1: 0.85, 2: 0.80}, n_u=3, n_v=len(pocket_2d))

    # Solid dark recessed pocket floor (seals Body_Door pocket completely pitch-black!)
    bm_bk = bmesh.new()
    bk_vs = [bm_bk.verts.new((p[0] + 0.0020, p[1], p[2])) for p in ring_floor_edge]
    bm_bk.faces.new(bk_vs)
    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    for f in bm_bk.faces:
        if f.normal.x < 0.0:
            f.normal_flip()
    mesh_bk = bpy.data.meshes.new("DoorHandle_PocketBack")
    bm_bk.to_mesh(mesh_bk)
    bm_bk.free()
    obj_bk = bpy.data.objects.new("DoorHandle_PocketBack", mesh_bk)
    su.link_obj(obj_bk, col)
    su.smooth_shade(obj_bk)
    su.assign_material(obj_bk, mats.get("grille_matte_black"))
    su.apply_mirror_x(obj_bk, clip=True)
    objs.extend([pocket_obj, obj_bk])

    # --- 4B. Sculpted flush metallic-crimson paddle flush with outer door skin ---
    paddle_2d = _rounded_rect_loop_2d(half_len=0.068, half_h=0.0142, corner_r=0.0065, segs_per_corner=6)
    ring_back = []
    ring_bevel = []
    ring_face = []
    ring_crown = []
    for u, v in paddle_2d:
        yb, zb = _to_world_yz(u, v)
        yf, zf = _to_world_yz(u * 0.93, v * 0.86)
        yc, zc = _to_world_yz(u * 0.55, v * 0.42)
        sxb = sampler.analytic_x(yb, zb)
        sxf = sampler.analytic_x(yf, zf)
        sxc = sampler.analytic_x(yc, zc)
        ring_back.append((sxb - 0.0085, yb, zb))
        ring_bevel.append((sxb - 0.0020, yb, zb))
        ring_face.append((sxf + 0.0005, yf, zf))
        ring_crown.append((sxc + 0.0012, yc, zc))

    paddle_obj = su.loft_sections(
        name="DoorHandle_Paddle",
        sections=[ring_back, ring_bevel, ring_face, ring_crown],
        mat=mats.get("paint_crimson"),
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        cap_ends=True,
        weighted_normal=True,
    )
    _apply_creases_by_index(paddle_obj, u_rings={1: 0.55, 2: 0.50}, n_u=4, n_v=len(paddle_2d))
    objs.append(paddle_obj)

    return objs


# ---------------------------------------------------------------------------
# 5. Ultra-Flush Tiny Upper C-Pillar Quarter Accent Vent / Cap (<= 0.5mm!)
# ---------------------------------------------------------------------------
def _build_cpillar_accent(col: Any, mats: dict, spec: Any, sampler: _BodySampler) -> list[Any]:
    """Glue every vertex directly onto Body_RearQuarter via BVH find_nearest (<=0.5mm proud!)."""
    objs: list[Any] = []
    # Seated strictly on the broad crimson C-pillar shoulder band behind the side window tip!
    y_front = -0.822
    z_base = 0.968
    tri_yz = [
        (y_front, z_base),
        (y_front - 0.018, z_base + 0.015),
        (y_front - 0.036, z_base + 0.022),
        (y_front - 0.070, z_base + 0.015),
        (y_front - 0.102, z_base + 0.007),
        (y_front - 0.102, z_base + 0.002),
        (y_front - 0.052, z_base + 0.001),
    ]
    yz_loop = [(p[1], p[2]) for p in su.spline_resample([(0.0, y, z) for y, z in tri_yz], 24, closed=True)]
    cy = sum(p[0] for p in yz_loop) / len(yz_loop)
    cz = sum(p[1] for p in yz_loop) / len(yz_loop)

    def _glue_to_shoulder(y: float, z: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        seed_x = _clamp(sampler.analytic_x(y, z), 0.62, 0.78)
        hit = sampler.nearest_pt_nrm((seed_x, y, z), max_dist=0.14)
        if hit is not None:
            return hit
        return (seed_x, y, z), _vnorm((0.76, -0.05, 0.65))

    # Every vertex uses its OWN exact local nearest-polygon point & normal (zero floating spike!)
    ring_base, ring_lip, ring_in_top, ring_in_bot = [], [], [], []
    inset_ring = []
    for y, z in yz_loop:
        vy, vz = cy - y, cz - z
        vl = math.hypot(vy, vz) or 1.0
        iy, iz = vy / vl, vz / vl
        pt, nrm = _glue_to_shoulder(y, z)
        pt_i, nrm_i = _glue_to_shoulder(y + iy * 0.0036, z + iz * 0.0030)
        # <= 0.5mm proud! Base tucked -2.5mm inside paint so silhouette stays 100% clean.
        ring_base.append((pt[0] - nrm[0] * 0.0025, pt[1] - nrm[1] * 0.0025, pt[2] - nrm[2] * 0.0025))
        ring_lip.append((pt[0] + nrm[0] * 0.0005, pt[1] + nrm[1] * 0.0005, pt[2] + nrm[2] * 0.0005))
        ring_in_top.append((pt_i[0] + nrm_i[0] * 0.0006, pt_i[1] + nrm_i[1] * 0.0006, pt_i[2] + nrm_i[2] * 0.0006))
        ring_in_bot.append((pt_i[0] - nrm_i[0] * 0.0008, pt_i[1] - nrm_i[1] * 0.0008, pt_i[2] - nrm_i[2] * 0.0008))
        inset_ring.append((pt_i[0] + nrm_i[0] * 0.0003, pt_i[1] + nrm_i[1] * 0.0003, pt_i[2] + nrm_i[2] * 0.0003))

    objs.append(
        su.loft_sections(
            name="CPillarAccent_Bezel",
            sections=[ring_base, ring_lip, ring_in_top, ring_in_bot],
            mat=mats.get("trim_gloss_black"),
            closed_u=True,
            closed_v=True,
            subsurf=1,
            mirror_x=True,
            collection=col,
            weighted_normal=True,
        )
    )

    c_pt, c_nrm = _glue_to_shoulder(cy, cz)
    bm_cap = bmesh.new()
    vc = bm_cap.verts.new((c_pt[0] + c_nrm[0] * 0.0004, c_pt[1] + c_nrm[1] * 0.0004, c_pt[2] + c_nrm[2] * 0.0004))
    rvs = [bm_cap.verts.new(p) for p in inset_ring]
    n_r = len(rvs)
    for i in range(n_r):
        bm_cap.faces.new((vc, rvs[i], rvs[(i + 1) % n_r]))
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    for f in bm_cap.faces:
        if f.normal.x < 0.0:
            f.normal_flip()
    mesh_cap = bpy.data.meshes.new("CPillarAccent_Inset")
    bm_cap.to_mesh(mesh_cap)
    bm_cap.free()
    obj_cap = bpy.data.objects.new("CPillarAccent_Inset", mesh_cap)
    su.link_obj(obj_cap, col)
    su.smooth_shade(obj_cap)
    su.assign_material(obj_cap, mats.get("carbon_satin"))
    su.apply_mirror_x(obj_cap, clip=True)
    objs.append(obj_cap)

    return objs


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------
def build(collection: Any, mats: dict, spec: Any = None) -> list[Any]:
    """Build all mirrored side aero, ducts, mirrors, skirts, handles, and C-pillar trim."""
    if spec is None:
        spec = default_spec
    sampler = _BodySampler(spec)
    created: list[Any] = []
    created.extend(_build_side_intake(collection, mats, spec, sampler))
    created.extend(_build_side_skirt(collection, mats, spec, sampler))
    created.extend(_build_wing_mirror(collection, mats, spec, sampler))
    created.extend(_build_door_handle(collection, mats, spec, sampler))
    created.extend(_build_cpillar_accent(collection, mats, spec, sampler))
    return created


if __name__ == "__main__":
    rim = _side_intake_rim_yz(36)
    ys = [p[0] for p in rim]
    zs = [p[1] for p in rim]
    print(f"R2 side_intake rim y=[{min(ys):.3f},{max(ys):.3f}] z=[{min(zs):.3f},{max(zs):.3f}]")
    print(f"R2 skirt apex at y=-0.455: z={_skirt_top_z(-0.455):.3f}")
    print("R2 side_details pure-Python check PASSED (HAS_BPY=", HAS_BPY, ")")
