"""Greenhouse, gloss-black roof canopy, glazing, 4-slot C-pillar louvers, rear engine glass & wipers.

Canonical coordinate system (meters):
    +X = Right (passenger), -X = Left (driver)
    +Y = Forward (nose),    -Y = Rear (tail)
     Y = 0.0 Wheelbase midpoint
    +Z = Up, Z = 0.0 Studio floor

Materials consumed from `mats`:
    'roof_gloss_black', 'glass_windshield', 'glass_rear_engine',
    'carbon_satin', 'grille_matte_black', 'wiper_rubber'.

Blender 5.2.1 LTS safe: NO `mesh.use_auto_smooth`. Uses smooth polygon shading,
Subsurf, clean quad edge flow, `crease_edge`, and MirrorX clipping.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence

try:
    import bmesh
    import bpy
    from mathutils import Vector
    HAS_BPY = True
except ImportError:
    bmesh = None
    bpy = None
    Vector = None
    HAS_BPY = False

from src import surf_utils as su


# ---------------------------------------------------------------------------
# Small pure-Python math helpers
# ---------------------------------------------------------------------------
def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _vadd(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vsub(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vscale(a: Sequence[float], s: float) -> tuple[float, float, float]:
    return (a[0] * s, a[1] * s, a[2] * s)


def _vcross(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vdot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vnorm(
    a: Sequence[float],
    fallback: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> tuple[float, float, float]:
    length = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if length < 1e-12:
        return fallback
    return (a[0] / length, a[1] / length, a[2] / length)


def _orient_sheet_normals(
    obj: Any,
    desired_dir_fn: Callable[[tuple[float, float, float]], tuple[float, float, float]],
) -> None:
    """Guarantee consistent outward normals on open single-sheet surfaces."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    if len(bm.faces) > 0:
        vote = 0.0
        for f in bm.faces:
            c = f.calc_center_median()
            d = desired_dir_fn((c.x, c.y, c.z))
            vote += f.normal.x * d[0] + f.normal.y * d[1] + f.normal.z * d[2]
        if vote < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def _add_creases_on_range(
    obj: Any,
    pred: Callable[[Any], bool],
    weight: float = 0.85,
) -> None:
    """Set Blender 5.2 float `crease_edge` bmesh attribute on matching edges."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    layer = bm.edges.layers.float.get("crease_edge")
    if layer is None:
        layer = bm.edges.layers.float.new("crease_edge")
    for e in bm.edges:
        if pred(e):
            e[layer] = max(e[layer], weight)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def _project_to_half_unit_rect(sx: float, sy: float) -> tuple[float, float]:
    """Ray-project an interior point (sx in [0,1], sy in [0,1]) from (0, 0.5) to the outer boundary.

    Guarantees full coverage of corners (1.0, 0.0) and (1.0, 1.0) with untwisted radial quads.
    """
    dx = sx
    dy = sy - 0.5
    tx = (1.0 / dx) if dx > 1e-9 else 1e9
    ty = (0.5 / abs(dy)) if abs(dy) > 1e-9 else 1e9
    t_hit = min(tx, ty)
    return (_clamp(dx * t_hit, 0.0, 1.0), _clamp(0.5 + dy * t_hit, 0.0, 1.0))


def _rounded_half_trap_point(
    t: float,
    x_half_top: float,
    x_half_bot: float,
    y_top: float,
    y_bot: float,
    r_top: float,
    r_bot: float,
) -> tuple[float, float]:
    """Sample a C1 rounded-corner half-trapezoid (right half X >= 0) from top-center -> bot-center.

    Returns (x, y) in normalized planar space where y_top > y_bot (e.g. +Y forward / top of glass).
    Path goes clockwise on (+X, Y):
        (0, y_top) -> top edge -> top-right arc -> right edge -> bot-right arc -> bot edge -> (0, y_bot)
    """
    # Compute corner arc centers and tangent angles
    dy = y_top - y_bot
    dx = x_half_bot - x_half_top
    seg_len = math.hypot(dx, dy)
    # Outward unit normal of slanted right edge (pointing +X and slightly +/-Y)
    edge_tx, edge_ty = dx / seg_len, -dy / seg_len  # moving downward from top to bot
    nx, ny = -edge_ty, edge_tx  # perpendicular to the right (+X)

    # Top straight segment end X
    # Angle between top edge (+1, 0) and slanted right edge (edge_tx, edge_ty)
    ang_top = math.atan2(-edge_ty, edge_tx)  # positive angle descending from horizontal
    half_top_tan = r_top / math.tan(0.5 * (math.pi - ang_top))
    tx_top = max(0.02, x_half_top - half_top_tan)

    # Bottom straight segment end X
    ang_bot = math.atan2(edge_ty, -edge_tx)  # angle descending toward -X
    # Simpler exact fillet offset: intersect line y = y_top - r with offset side line
    cx_top = x_half_top - (r_top / max(0.15, nx)) - (ny * r_top / max(0.15, nx)) * 0.0
    # Use clean geometric corner center via miter offset from both lines
    # Top line: y = y_top, inward normal (0, -1). Offset: y = y_top - r_top.
    # Side line: (x - x_half_top)*nx + (y - y_top)*ny = 0, inward normal (-nx, -ny).
    # Solve: (x - x_half_top)*nx + (-r_top)*ny = -r_top
    cy_top = y_top - r_top
    cx_top = x_half_top + (ny - 1.0) * r_top / max(0.15, nx)
    cy_bot = y_bot + r_bot
    # Bot line: y = y_bot, inward (0, +1). Side line at bot: (x - x_half_bot)*nx + (y - y_bot)*ny = -r_bot
    cx_bot = x_half_bot + (-ny - 1.0) * r_bot / max(0.15, nx)

    cx_top = max(0.01, cx_top)
    cx_bot = max(0.01, cx_bot)

    side_ang = math.atan2(ny, nx)  # outward angle of slanted right edge
    a_top_start = math.pi * 0.5
    a_top_end = side_ang
    a_bot_start = side_ang
    a_bot_end = -math.pi * 0.5

    # Build piecewise polyline (dense) then sample at arc-length fraction t
    pts: list[tuple[float, float]] = []
    # Top straight
    for k in range(10):
        pts.append((_lerp(0.0, cx_top, k / 10.0), y_top))
    # Top-right arc
    for k in range(11):
        a = _lerp(a_top_start, a_top_end, k / 10.0)
        pts.append((cx_top + r_top * math.cos(a), cy_top + r_top * math.sin(a)))
    # Slanted right side
    sx0, sy0 = cx_top + r_top * math.cos(a_top_end), cy_top + r_top * math.sin(a_top_end)
    sx1, sy1 = cx_bot + r_bot * math.cos(a_bot_start), cy_bot + r_bot * math.sin(a_bot_start)
    for k in range(1, 12):
        pts.append((_lerp(sx0, sx1, k / 12.0), _lerp(sy0, sy1, k / 12.0)))
    # Bot-right arc
    for k in range(11):
        a = _lerp(a_bot_start, a_bot_end, k / 10.0)
        pts.append((cx_bot + r_bot * math.cos(a), cy_bot + r_bot * math.sin(a)))
    # Bottom straight
    for k in range(1, 11):
        pts.append((_lerp(cx_bot, 0.0, k / 10.0), y_bot))

    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    target = _clamp(t, 0.0, 1.0) * cum[-1]
    for i in range(1, len(cum)):
        if cum[i] >= target:
            span = cum[i] - cum[i - 1]
            f = (target - cum[i - 1]) / span if span > 1e-12 else 0.0
            return (_lerp(pts[i - 1][0], pts[i][0], f), _lerp(pts[i - 1][1], pts[i][1], f))
    return pts[-1]


# ---------------------------------------------------------------------------
# Parametric Greenhouse Surface Evaluators (Single Source of Truth inside part)
# ---------------------------------------------------------------------------
class _GreenhouseSurf:
    """Coherent parametric coordinate functions derived straight from `car_spec`."""

    def __init__(self, spec: Any) -> None:
        self.spec = spec
        self.roof_edge_pts = list(spec.ROOF_EDGE_PTS)
        self.roof_edge_y = sorted([(p[1], p[0], p[2]) for p in self.roof_edge_pts], key=lambda q: q[0])
        self.roof_edge_x_curve = [(p[0], p[1]) for p in self.roof_edge_y]
        self.roof_edge_z_curve = [(p[0], p[2]) for p in self.roof_edge_y]

        # Side window splines ordered rear tip (u=0) -> front A-pillar corner (u=1)
        self.sw_upper_ctrl = list(spec.SIDE_WINDOW_UPPER_PTS)
        self.sw_lower_ctrl = list(spec.SIDE_WINDOW_LOWER_PTS)

        # Roof longitudinal span
        self.y_roof_rear = -0.820
        self.y_roof_front = 0.440

        # Windshield longitudinal centerline span
        self.y_ws_top = 0.440
        self.y_ws_bot = 0.970

        # Rear engine hatch glass span
        self.y_rg_top = -0.822
        self.y_rg_bot = -1.622

        # Rear glass / roof ditch inner seam X edge (matches ROOF_EDGE_PTS[-0.820] = 0.420)
        self.rg_inner_x_pts = [
            (-1.622, 0.352),
            (-1.420, 0.376),
            (-1.220, 0.395),
            (-1.020, 0.410),
            (-0.822, 0.420),
        ]
        # C-pillar black louver pod outer edge X (R2: sleeker flush profile inside cpillar_accent & rear haunch)
        self.louver_outer_x_pts = [
            (-1.622, 0.402),
            (-1.480, 0.442),
            (-1.280, 0.486),
            (-1.060, 0.526),
            (-0.822, 0.548),
        ]
        # C-pillar louver pod outer edge Z drop relative to centerline rear glass curve
        # R3: slightly raised shoulder (90mm->24mm drop) matching fastback lift & body_shell R3 shoulder handshake
        self.louver_outer_drop_pts = [
            (-1.622, 0.024),
            (-1.480, 0.036),
            (-1.280, 0.058),
            (-1.060, 0.075),
            (-0.822, 0.090),
        ]

    def fastback_lift(self, y: float) -> float:
        """R4: smooth dome + fastback lift matching overlay_round_03.png cyan roof (+11..+18mm, 0mm at cowl/deck)."""
        pts = [
            (-1.622, 0.000),
            (-1.350, 0.006),
            (-1.050, 0.015),
            (-0.820, 0.018),
            (-0.480, 0.016),
            (-0.100, 0.014),
            (0.440, 0.011),
            (0.970, 0.000),
        ]
        return self.spec.eval_curve_1d(pts, _clamp(y, -1.622, 0.970))

    def rg_top_drop(self) -> float:
        return max(
            0.020,
            (self.spec.rear_glass_z(self.y_rg_top) + self.fastback_lift(self.y_rg_top))
            - self.roof_edge_xz(self.y_roof_rear)[1],
        )

    # --- Roof dome crown ---
    def roof_edge_xz(self, y: float) -> tuple[float, float]:
        yc = _clamp(y, self.y_roof_rear, self.y_roof_front)
        ex = self.spec.eval_curve_1d(self.roof_edge_x_curve, yc)
        ez = self.spec.eval_curve_1d(self.roof_edge_z_curve, yc) + self.fastback_lift(yc)
        return (ex, ez)

    def roof_crown_point(self, y: float, s: float) -> tuple[float, float, float]:
        """Point on central gloss-black roof dome; s in [0 (centerline), 1 (ditch seam)]."""
        ex, ez = self.roof_edge_xz(y)
        zc = self.spec.roof_z(y) + self.fastback_lift(y)
        x = ex * s
        # R2/R3: rounder liquid-glass elliptical dome arch (flat horizontal tangent at x=0 -> G2 across MirrorX!)
        drop = (zc - ez) * (0.86 * s * s + 0.14 * (s ** 4))
        return (x, y, zc - drop)

    # --- Windshield parametric surface ---
    def ws_point(self, sx: float, sy: float) -> tuple[float, float, float]:
        """Point on wrap-around curved windshield.

        sx in [0 (centerline), 1 (outer edge meeting A-pillar)]
        sy in [0 (header edge), 1 (lower cowl base)]
        """
        # Header (sy=0): matches roof leading edge curve smoothly (R4: inherits +11mm roof lift!)
        hdr_x_max, hdr_z_edge = self.roof_edge_xz(self.y_roof_front)
        hdr_x_max -= 0.004
        hdr_y = self.y_ws_top - 0.036 * (sx * sx)
        hdr_z_ctr = self.spec.windshield_z(self.y_ws_top) + self.fastback_lift(self.y_ws_top)
        hdr_z = hdr_z_ctr - (hdr_z_ctr - (hdr_z_edge - 0.003)) * (0.86 * sx * sx + 0.14 * (sx ** 4))
        hdr_x = hdr_x_max * sx

        # Cowl base (sy=1): strong forward-center convex wrap-around matching blueprint TOP!
        base_x_max = 0.706
        base_y = self.y_ws_bot - 0.165 * (sx ** 1.85)
        base_z_ctr = self.spec.windshield_z(self.y_ws_bot)
        base_z = base_z_ctr + 0.008 * (sx * sx) - 0.006 * (sx ** 4)
        base_x = base_x_max * sx

        # Smooth longitudinal transition (slightly convex outward bow for silky glass highlight)
        y_lin = _lerp(hdr_y, base_y, sy)
        # Centerline follows exact spec.windshield_z profile + smooth sy->0 lift from header to cowl
        y_cl = _clamp(_lerp(self.y_ws_top, self.y_ws_bot, sy), self.y_ws_top, self.y_ws_bot)
        z_spec = self.spec.windshield_z(y_cl) + self.fastback_lift(self.y_ws_top) * (1.0 - sy)
        z_lin_ctr = _lerp(hdr_z_ctr, base_z_ctr, sy)
        z_sag = z_spec - z_lin_ctr

        # Blend width smoothly (slight inward waist near middle for sleek wraparound)
        x = _lerp(hdr_x, base_x, sy ** 0.96)
        # Extra gentle wrap-around camber in Y & Z
        bow_v = math.sin(math.pi * sy)
        y = y_lin + 0.014 * bow_v * (1.0 - 0.65 * sx * sx)
        z = _lerp(hdr_z, base_z, sy) + z_sag * (1.0 - 0.45 * sx * sx) + 0.009 * bow_v * (1.0 - sx * sx)
        if sx < 1e-7:
            x = 0.0
        return (x, y, z)

    def ws_normal(self, sx: float, sy: float) -> tuple[float, float, float]:
        eps = 0.005
        p0 = self.ws_point(max(0.0, sx - eps), sy)
        p1 = self.ws_point(min(1.0, sx + eps), sy)
        q0 = self.ws_point(sx, max(0.0, sy - eps))
        q1 = self.ws_point(sx, min(1.0, sy + eps))
        tx = _vsub(p1, p0)
        ty = _vsub(q1, q0)
        # ty points downward/forward, tx points +X -> tx x ty points inward or outward
        n = _vnorm(_vcross(ty, tx), (0.0, 0.55, 0.83))
        if n[2] < 0.0:
            n = _vscale(n, -1.0)
        return n

    # --- Rear engine hatch glass parametric surface ---
    def rg_outer_x(self, y: float) -> float:
        return self.spec.eval_curve_1d(self.rg_inner_x_pts, _clamp(y, self.y_rg_bot, self.y_rg_top))

    def rg_louver_outer_x(self, y: float) -> float:
        return self.spec.eval_curve_1d(self.louver_outer_x_pts, _clamp(y, self.y_rg_bot, self.y_rg_top))

    def rg_louver_outer_drop(self, y: float) -> float:
        return self.spec.eval_curve_1d(self.louver_outer_drop_pts, _clamp(y, self.y_rg_bot, self.y_rg_top))

    def rg_point(self, sx: float, sy: float, seam_inset: float = 0.003) -> tuple[float, float, float]:
        """Point on slanted trapezoidal rear engine glass.

        sx in [0 (centerline), 1 (outer hatch edge next to louver pod)]
        sy in [0 (roof trailing edge y=-0.822), 1 (rear deck edge y=-1.622)]
        """
        y_center = _lerp(self.y_rg_top, self.y_rg_bot, sy)
        # Slight convex backward bow at top & bottom matching blueprint TOP view
        bow_y = -0.022 * (sx * sx) * (1.0 - sy) + 0.014 * (sx * sx) * sy
        y = y_center + bow_y
        y_cl = _clamp(y, self.y_rg_bot, self.y_rg_top)

        hw = max(0.05, self.rg_outer_x(y_cl) - seam_inset)
        x = hw * sx

        zc = self.spec.rear_glass_z(_clamp(y_center, self.y_rg_bot, self.y_rg_top)) + self.fastback_lift(y_center)
        # R3: dynamically match lifted roof dome camber at top edge, tapering smoothly to deck edge
        top_drop = self.rg_top_drop()
        bot_drop = 0.024
        edge_drop = _lerp(top_drop, bot_drop, sy)
        z = zc - edge_drop * (0.86 * sx * sx + 0.14 * (sx ** 4))
        if sx < 1e-7:
            x = 0.0
        return (x, y, z)

    def rg_normal(self, sx: float, sy: float) -> tuple[float, float, float]:
        eps = 0.005
        p0 = self.rg_point(max(0.0, sx - eps), sy)
        p1 = self.rg_point(min(1.0, sx + eps), sy)
        q0 = self.rg_point(sx, max(0.0, sy - eps))
        q1 = self.rg_point(sx, min(1.0, sy + eps))
        tx = _vsub(p1, p0)
        ty = _vsub(q1, q0)
        n = _vnorm(_vcross(tx, ty), (0.0, -0.28, 0.96))
        if n[2] < 0.0:
            n = _vscale(n, -1.0)
        return n

    # --- Side window teardrop parametric surface ---
    def sw_upper(self, u: float) -> tuple[float, float, float]:
        return self.spec.eval_spline(self.sw_upper_ctrl, _clamp(u, 0.0, 1.0), closed=False)

    def sw_lower(self, u: float) -> tuple[float, float, float]:
        return self.spec.eval_spline(self.sw_lower_ctrl, _clamp(u, 0.0, 1.0), closed=False)

    def sw_point(self, u: float, v: float, extra_out: float = 0.0) -> tuple[float, float, float]:
        """Point on curved right (+X) teardrop side window.

        u in [0 (rear acute tip y=-0.760), 1 (front A-pillar corner y=+0.790)]
        v in [0 (lower beltline sill), 1 (upper cant-rail arch)]
        """
        pb = self.sw_lower(u)
        pt = self.sw_upper(u)
        px = _lerp(pb[0], pt[0], v)
        py = _lerp(pb[1], pt[1], v)
        pz = _lerp(pb[2], pt[2], v)
        # Convex automotive tempered glass tumblehome bow (peaks mid-height, tapers at sharp ends)
        u_c = _clamp(u, 0.0, 1.0)
        v_c = _clamp(v, 0.0, 1.0)
        u_env = math.sin(math.pi * u_c)
        v_env = math.sin(math.pi * v_c)
        bulge = 0.015 * u_env * v_env + extra_out
        # R4: lift rear acute window tip +15mm & slightly lift lower rear quarter sill (overlay_round_03.png!)
        rear_t = max(0.0, 1.0 - u_c / 0.36)
        tip_lift = 0.015 * (rear_t ** 1.65)
        sill_lift = 0.007 * math.sin(math.pi * min(1.0, u_c / 0.36)) * (1.0 - v_c)
        return (px + bulge, py, pz + bulge * 0.22 + tip_lift + sill_lift)

    def sw_normal(self, u: float, v: float) -> tuple[float, float, float]:
        eps = 0.01
        p0 = self.sw_point(max(0.0, u - eps), v)
        p1 = self.sw_point(min(1.0, u + eps), v)
        q0 = self.sw_point(u, max(0.0, v - eps))
        q1 = self.sw_point(u, min(1.0, v + eps))
        tu = _vsub(p1, p0)
        tv = _vsub(q1, q0)
        n = _vnorm(_vcross(tu, tv), (0.86, 0.0, 0.50))
        if n[0] < 0.0:
            n = _vscale(n, -1.0)
        return n


# ---------------------------------------------------------------------------
# Component Builders
# ---------------------------------------------------------------------------
def _build_roof_crown(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Continuous liquid-smooth gloss-black roof dome + recessed ditch seam."""
    objs: list[Any] = []
    n_y = 26
    n_s = 12
    sections = []
    for i in range(n_y):
        ty = i / (n_y - 1)
        y = _lerp(gs.y_roof_rear, gs.y_roof_front, ty)
        # Very subtle curved front header sweep & trailing rear edge matching glass edges
        row = []
        for j in range(n_s):
            s = j / (n_s - 1)
            px, py, pz = gs.roof_crown_point(y, s)
            # Match front header curve (sy=0 of ws) & rear edge curve (sy=0 of rg)
            dy_front = -0.036 * (s * s)
            dy_rear = -0.022 * (s * s)
            py_curved = y + _lerp(dy_rear, dy_front, ty)
            if j == 0:
                px = 0.0
            row.append((px, py_curved, pz))
        sections.append(row)

    # Slight downward lip return along outer ditch edge (j = n_s-1) so roof panel has real edge depth
    ext_sections = []
    for row in sections:
        p_last = row[-1]
        p_lip = (p_last[0] - 0.002, p_last[1], p_last[2] - 0.014)
        ext_sections.append(row + [p_lip])

    roof = su.loft_sections(
        "GH_RoofCrown",
        ext_sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=False,
        subsurf=2,
        creases=[("u", 0, 0.72), ("u", n_y - 1, 0.72), ("v", n_s - 1, 0.78)],
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0008,
    )
    _orient_sheet_normals(roof, lambda p: (0.25 * p[0], 0.0, 1.0))
    objs.append(roof)

    # Dark recessed longitudinal roof ditch seams separating crown from cant-rails
    ditch_pts = []
    for i in range(n_y):
        ty = i / (n_y - 1)
        y = _lerp(gs.y_roof_rear, gs.y_roof_front, ty)
        px, _, pz = gs.roof_crown_point(y, 1.0)
        dy_front = -0.036
        dy_rear = -0.022
        py = y + _lerp(dy_rear, dy_front, ty)
        ditch_pts.append((px + 0.002, py, pz - 0.002))
    objs.append(
        su.make_panel_groove(
            "GH_RoofDitchSeam",
            ditch_pts,
            width=0.007,
            depth=0.008,
            mat=mats["grille_matte_black"],
            collection=col,
            mirror_x=True,
            normal_hint=(0.45, 0.0, 0.89),
        )
    )

    # Subtle dark transverse rear roof header seam (between roof trailing edge & rear hatch glass)
    hdr_seam_pts = []
    for j in range(13):
        s = j / 12.0
        px, py, pz = gs.roof_crown_point(gs.y_roof_rear, s)
        py_c = gs.y_roof_rear - 0.022 * (s * s)
        hdr_seam_pts.append((0.0 if j == 0 else px, py_c - 0.001, pz - 0.0015))
    objs.append(
        su.make_panel_groove(
            "GH_RoofRearHeaderSeam",
            hdr_seam_pts,
            width=0.006,
            depth=0.007,
            mat=mats["grille_matte_black"],
            collection=col,
            mirror_x=True,
            normal_hint=(0.0, -0.30, 0.95),
        )
    )
    return objs


def _build_side_rail_and_a_pillar(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Sleek continuous gloss-black A-pillar + roof cant rail + rear corner sail bridge."""
    objs: list[Any] = []
    n_u = 36
    sections = []

    # Parameter t in [0, 1] moves from rear tip behind side window (-0.822) forward to A-pillar base (+0.85)
    for i in range(n_u):
        t = i / (n_u - 1)
        # Split smoothly: t in [0.0..0.10] rear sail bridge -> [0.10..0.68] cant rail above window -> [0.68..1.0] A-pillar down to cowl
        if t <= 0.12:
            # R8: exact 0.000mm flush tangent join onto GH_CPillarLouverPod front face (y=-0.844, ty=0.0!)
            # Kills overhanging comma hook & vertical saddle step seen in r7_side_sail.png!
            f = t / 0.12
            y_ditch = _lerp(gs.y_roof_rear, -0.760, f)
            ex, ez = gs.roof_edge_xz(_clamp(y_ditch, gs.y_roof_rear, gs.y_roof_front))
            ty_r = _clamp((y_ditch - gs.y_roof_rear) / (gs.y_roof_front - gs.y_roof_rear), 0.0, 1.0)
            dy_c = _lerp(-0.022, -0.036, ty_r)
            p_in_top = (ex + 0.004, y_ditch + dy_c, ez)
            z_pod_outer = gs.rg_point(1.0, 0.0, seam_inset=0.0)[2] - (gs.rg_louver_outer_drop(gs.y_rg_top) - gs.rg_top_drop())
            p_sw_rear = gs.sw_point(0.0, 1.0, extra_out=0.003)
            sf = _smoothstep(0.0, 1.0, f)
            p_out_win = (
                _lerp(0.548, p_sw_rear[0], sf),
                _lerp(-0.844, p_sw_rear[1], f),
                _lerp(z_pod_outer + 0.001, p_sw_rear[2] + 0.003, sf),
            )
            mid_lift = _lerp(0.000, 0.005, sf)
            ret_drop = _lerp(0.008, 0.006, sf)
        elif t <= 0.68:
            # Cant rail hugging strictly ABOVE/OUTSIDE side window upper edge (u: 0 -> 0.72)
            f = (t - 0.12) / 0.56
            u_sw = f * 0.72
            p_sw_top = gs.sw_point(u_sw, 1.0, extra_out=0.003)
            p_out_win = (p_sw_top[0], p_sw_top[1], p_sw_top[2] + 0.003)
            y_ditch = _lerp(-0.760, gs.y_roof_front, f)
            ex, ez = gs.roof_edge_xz(y_ditch)
            ty_r = (y_ditch - gs.y_roof_rear) / (gs.y_roof_front - gs.y_roof_rear)
            dy_c = _lerp(-0.022, -0.036, ty_r)
            p_in_top = (ex + 0.004, y_ditch + dy_c, ez)
            mid_lift = _lerp(0.008, 0.013, _smoothstep(0.0, 0.35, f))
            ret_drop = _lerp(0.009, 0.018, _smoothstep(0.0, 0.30, f))
        else:
            # Sleek A-pillar dropping cleanly between windshield outer edge (sy: 0 -> 1) and side window front edge (u_sw: 0.72 -> 1.0)
            f = (t - 0.68) / 0.32
            p_ws = gs.ws_point(1.0, f)
            p_in_top = (p_ws[0] + 0.006, p_ws[1], p_ws[2] + 0.003)
            u_sw = _lerp(0.72, 1.0, f)
            p_sw = gs.sw_point(u_sw, 1.0, extra_out=0.005)
            # Extend slightly past A-pillar base to tuck solidly into front fender/door corner
            p_out_win = (
                p_sw[0] + 0.018 * (f ** 1.3),
                p_sw[1] + 0.065 * (f ** 1.8),
                p_sw[2] - 0.026 * (f ** 1.8),
            )
            mid_lift = 0.018 * (1.0 - 0.25 * f)
            ret_drop = 0.022

        # Build smooth closed rounded cross-section (inner edge -> outer crown -> window lip -> inner wall return -> inner flange)
        in_x, in_y, in_z = p_in_top
        ow_x, ow_y, ow_z = p_out_win
        mid_x = _lerp(in_x, ow_x, 0.50) + mid_lift * 0.62
        mid_y = _lerp(in_y, ow_y, 0.50) + (mid_lift * 0.28 if t > 0.68 else 0.0)
        mid_z = _lerp(in_z, ow_z, 0.50) + mid_lift * 0.76

        # Inner crown shoulder (closer to ditch seam / windshield)
        q1 = (
            _lerp(in_x, mid_x, 0.45) + 0.004,
            _lerp(in_y, mid_y, 0.45) + (0.003 if t > 0.68 else 0.0),
            _lerp(in_z, mid_z, 0.45) + 0.005,
        )
        # Outer crown shoulder (just above side window rubber lip)
        q2 = (
            _lerp(mid_x, ow_x, 0.55) + 0.006,
            _lerp(mid_y, ow_y, 0.55),
            _lerp(mid_z, ow_z, 0.55) + 0.004,
        )
        # Window recess lip & snug inner backing (zero overhang into quarter glass!)
        lip_win = (ow_x - 0.002, ow_y, ow_z - (0.002 if t < 0.28 else 0.005))
        inner_bot = (ow_x - _lerp(0.014, 0.036, _smoothstep(0.10, 0.35, t)), ow_y - (0.014 if t > 0.68 else 0.0), ow_z - ret_drop)
        inner_top = (in_x - 0.004, in_y - (0.010 if t > 0.68 else 0.0), in_z - max(0.014, ret_drop))

        sections.append([inner_top, p_in_top, q1, (mid_x, mid_y, mid_z), q2, p_out_win, lip_win, inner_bot])

    rail = su.loft_sections(
        "GH_SideRailAPillar",
        sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=True,
        subsurf=2,
        creases=[("v", 1, 0.65), ("v", 5, 0.68)],
        mirror_x=True,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(rail)
    return objs


def _build_cpillar_louver_pods(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Build sloped gloss-black C-pillar sail pods with TRUE 3D recessed 4-slot louvers + vanes."""
    objs: list[Any] = []

    def pod_surface_pt(ty: float, s: float, drop: float = 0.0) -> tuple[float, float, float]:
        """Point on C-pillar sail pod. ty in [0 (front y=-0.822), 1 (rear y=-1.622)], s in [0 (inner), 1 (outer)]."""
        y_c = _lerp(gs.y_rg_top, gs.y_rg_bot, ty)
        # Subtle forward-slant on the louver zone matching ref_blueprint.jpg TOP view
        # Inner edge follows roof rear edge curve at ty=0, outer edge pulls slightly forward (+Y)
        y_slant = 0.022 * s * _smoothstep(0.0, 0.15, ty) * (1.0 - _smoothstep(0.84, 1.0, ty))
        y_in = y_c - 0.022 * (1.0 - ty) + 0.014 * ty
        y = y_in + y_slant
        y_cl = _clamp(y_c, gs.y_rg_bot, gs.y_rg_top)

        x_in = gs.rg_outer_x(y_cl) + 0.002
        x_out = gs.rg_louver_outer_x(y_cl)
        x = _lerp(x_in, x_out, s)

        z_in = gs.rg_point(1.0, ty, seam_inset=0.0)[2] + 0.001
        d_total = gs.rg_louver_outer_drop(y_cl)
        top_edge_drop = gs.rg_top_drop()
        bot_edge_drop = 0.024
        d_rel = max(0.016, d_total - _lerp(top_edge_drop, bot_edge_drop, ty))
        # Smooth convex buttress roll flush with fastback slope dropping gently onto crimson rear quarter
        z = z_in - d_rel * (0.42 * s + 0.58 * (s ** 1.75)) - drop
        return (x, y, z)

    # 1. Outer base sail housing (continuous manifold skin + deep recessed floor in the 4 louver bays)
    # Parameterize U along ty with sharp crisp transitions at the 4 slot boundaries!
    # 4 vent slots + 3 raised crossbars + front header + rear tail cap
    slot_bounds = [
        (0.090, 0.235),
        (0.295, 0.440),
        (0.500, 0.645),
        (0.705, 0.845),
    ]

    # Build clean U station list (ty, recess_depth_factor) with tight double-loop bevels at slot edges
    u_stations: list[tuple[float, float]] = [
        (0.000, 0.0),
        (0.045, 0.0),
        (0.082, 0.0),
    ]
    for k, (t0, t1) in enumerate(slot_bounds):
        u_stations.append((t0 - 0.002, 0.0))
        u_stations.append((t0 + 0.008, 1.0))
        u_stations.append((0.5 * (t0 + t1), 1.0))
        u_stations.append((t1 - 0.008, 1.0))
        u_stations.append((t1 + 0.002, 0.0))
        if k < len(slot_bounds) - 1:
            u_stations.append((0.5 * (t1 + slot_bounds[k + 1][0]), 0.0))
    u_stations.extend([(0.895, 0.0), (0.955, 0.0), (1.000, 0.0)])

    # V cross-section across width: inner tucked flange -> inner bezel rail -> slot band (recessed when d=1) -> outer bezel rail -> outer skirt tucked into crimson body
    v_specs = [
        (0.00, 0.028, 0.0),    # inner vertical return down below glass seam (hidden)
        (0.00, 0.001, 0.0),    # inner top lip facing rear glass
        (0.14, 0.000, 0.0),    # inner bezel rail edge
        (0.19, 0.000, 1.0),    # inner slot wall bottom
        (0.50, 0.000, 1.0),    # mid slot floor
        (0.79, 0.000, 1.0),    # outer slot wall bottom
        (0.84, 0.000, 0.0),    # outer bezel rail edge
        (1.00, 0.002, 0.0),    # outer rounded shoulder
        (1.03, 0.056, 0.0),    # R4: deeper outer skirt seated airtight into crimson quarter (zero gap!)
        (0.52, 0.068, 0.0),    # solid underside closure (zero light leak!)
    ]

    recess_depth = 0.024
    sections = []
    for ty, d_fac in u_stations:
        ring = []
        for s_raw, base_drop, slot_mask in v_specs:
            # Blend slight inward shift on outer flange for smooth skirt seating
            s = _clamp(s_raw, 0.0, 1.0)
            pt = pod_surface_pt(ty, s, drop=base_drop + recess_depth * d_fac * slot_mask)
            if s_raw > 1.0:
                pt = (pt[0] + (s_raw - 1.0) * 0.10, pt[1], pt[2])
            ring.append(pt)
        sections.append(ring)

    pod = su.loft_sections(
        "GH_CPillarLouverPod",
        sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.80), ("v", 2, 0.88), ("v", 6, 0.88), ("v", 7, 0.65)],
        mirror_x=True,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(pod)

    # 1b. R8: Flush convex gloss-black triangular fairing bridging smoothly across y=-0.76..-1.04
    # sealing the tiny grey sky sliver & dark cavern beneath GH_CPillarLouverPod front corner!
    p_sw_tip = gs.sw_point(0.0, 1.0, extra_out=0.002)
    p_pod_front = pod_surface_pt(0.0, 0.99, drop=0.001)
    sail_sections = []
    n_sail = 16
    for i in range(n_sail):
        f = i / (n_sail - 1)
        if f <= 0.38:
            ff = f / 0.38
            sf = _smoothstep(0.0, 1.0, ff)
            top_pt = (
                _lerp(p_sw_tip[0], p_pod_front[0], sf),
                _lerp(p_sw_tip[1], p_pod_front[1], ff),
                _lerp(p_sw_tip[2] + 0.002, p_pod_front[2], sf),
            )
            # Lower edge hugs straight back into raised crimson C-pillar shoulder (#93: z~1.047 at y=-0.84)
            bot_pt = (
                _lerp(p_sw_tip[0] - 0.006, p_pod_front[0] + 0.012, sf),
                top_pt[1],
                _lerp(p_sw_tip[2] - 0.018, p_pod_front[2] - 0.095, sf),
            )
        else:
            ff = (f - 0.38) / 0.62
            p_pod = pod_surface_pt(_lerp(0.0, 0.28, ff), 0.99, drop=0.002)
            top_pt = p_pod
            bot_pt = (
                p_pod[0] + 0.010 * (1.0 - 0.6 * ff),
                p_pod[1],
                p_pod[2] - _lerp(0.095, 0.042, ff),
            )
        mid_pt = (
            _lerp(top_pt[0], bot_pt[0], 0.50) + 0.002,
            top_pt[1],
            _lerp(top_pt[2], bot_pt[2], 0.48),
        )
        sail_sections.append([
            (top_pt[0] - 0.024, top_pt[1] + 0.002, top_pt[2] - 0.004),
            top_pt,
            mid_pt,
            bot_pt,
            (bot_pt[0] - 0.028, bot_pt[1], bot_pt[2] + 0.004),
        ])

    sail = su.loft_sections(
        "GH_CPillarSailBridge",
        sail_sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=True,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(sail)

    # 2. Matte-black recessed louver backing plates + deep dark cooling vanes inside each of the 4 slots!
    # (R2: removed redundant overlapping GH_LouverDivider_* bars that caused sawtooth glare ridges!)
    for slot_idx, (t0, t1) in enumerate(slot_bounds):
        # Matte-black recessed floor (4mm above pod floor so zero Z-fighting!)
        p_in0 = pod_surface_pt(t0 + 0.005, 0.18, drop=recess_depth - 0.004)
        p_in1 = pod_surface_pt(t1 - 0.005, 0.18, drop=recess_depth - 0.004)
        p_out0 = pod_surface_pt(t0 + 0.005, 0.80, drop=recess_depth - 0.004)
        p_out1 = pod_surface_pt(t1 - 0.005, 0.80, drop=recess_depth - 0.004)
        back = su.loft_sections(
            f"GH_LouverBacking_{slot_idx + 1}",
            [[p_in0, p_out0], [p_in1, p_out1]],
            mat=mats["grille_matte_black"],
            closed_u=False,
            closed_v=False,
            subsurf=0,
            mirror_x=True,
            collection=col,
            recalc_normals=False,
        )
        _orient_sheet_normals(back, lambda p: (0.45, -0.25, 0.85))
        objs.append(back)

        # Two crisp deeply-recessed slanted matte-black cooling vanes per bay (clean dark contrast, zero white sparkle!)
        for v_i, frac in enumerate((0.35, 0.68)):
            tv = _lerp(t0, t1, frac)
            va_in = pod_surface_pt(tv - 0.010, 0.18, drop=0.010)
            va_out = pod_surface_pt(tv - 0.010, 0.80, drop=0.010)
            vb_in = pod_surface_pt(tv + 0.014, 0.18, drop=recess_depth - 0.005)
            vb_out = pod_surface_pt(tv + 0.014, 0.80, drop=recess_depth - 0.005)
            vane = su.make_strip_ribbon(
                f"GH_LouverVane_{slot_idx + 1}_{v_i + 1}",
                [va_in, va_out],
                [vb_in, vb_out],
                mat=mats["grille_matte_black"],
                thickness=0.0025,
                subsurf=0,
                mirror_x=True,
                collection=col,
            )
            objs.append(vane)

    return objs


def _build_windshield(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Single-sheet curved wrap-around laminated windshield + recessed ceramic frit + cowl trough."""
    objs: list[Any] = []
    n_y = 22
    n_x = 18

    # 1. Outer continuous curved glass sheet (ZERO break between clear glass and black frit -> liquid reflections!)
    ws_sections = []
    for i in range(n_y):
        sy = i / (n_y - 1)
        row = []
        for j in range(n_x):
            sx = j / (n_x - 1)
            row.append(gs.ws_point(sx, sy))
        ws_sections.append(row)

    ws_glass = su.loft_sections(
        "GH_WindshieldGlass",
        ws_sections,
        mat=mats["glass_windshield"],
        closed_u=False,
        closed_v=False,
        subsurf=2,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0008,
    )
    _orient_sheet_normals(ws_glass, lambda p: (0.20 * p[0], 0.55, 0.83))
    objs.append(ws_glass)

    # 2. Gloss-black ceramic frit border tucked 1.6mm BEHIND outer glass surface (includes top-center sensor drop pad!)
    n_loop = 48
    inner_pts = []
    outer_pts = []
    for k in range(n_loop):
        t = k / (n_loop - 1)
        # Inner clear aperture in normalized (sx, sy) with rounded corners
        # y_norm in [0 (header), 1 (cowl)]; reuse rounded half-trap with y_top=1.0 -> y_bot=0.0
        xn, yn = _rounded_half_trap_point(
            t,
            x_half_top=0.925,   # top header right edge (sx)
            x_half_bot=0.935,   # lower cowl right edge (sx)
            y_top=0.938,        # leave ~3.5cm top frit band
            y_bot=0.105,        # leave ~6.0cm bottom cowl frit band
            r_top=0.085,
            r_bot=0.065,
        )
        # Top-center camera/mirror sensor drop pad (matches crop_front_windshield.png!)
        if yn > 0.85 and xn < 0.24:
            pad_env = 1.0 - _smoothstep(0.14, 0.22, xn)
            yn = min(yn, _lerp(0.938, 0.795, pad_env))

        sx_in = _clamp(xn, 0.0, 0.995)
        sy_in = _clamp(1.0 - yn, 0.0, 1.0)

        if k == 0:
            sx_in, sy_in_c, sx_out, sy_out = 0.0, sy_in, 0.0, 0.0
        elif k == n_loop - 1:
            sx_in, sy_in_c, sx_out, sy_out = 0.0, sy_in, 0.0, 1.0
        else:
            sy_in_c = sy_in
            sx_out, sy_out = _project_to_half_unit_rect(sx_in, sy_in)

        p_in = gs.ws_point(sx_in, sy_in_c)
        n_in = gs.ws_normal(sx_in, sy_in_c)
        p_out = gs.ws_point(sx_out, sy_out)
        n_out = gs.ws_normal(sx_out, sy_out)
        inner_pts.append(_vsub(p_in, _vscale(n_in, 0.0030)))
        outer_pts.append(_vsub(p_out, _vscale(n_out, 0.0030)))

    frit_sections = []
    for k in range(n_loop):
        p_i = inner_pts[k]
        p_o = outer_pts[k]
        p_m = _vscale(_vadd(p_i, p_o), 0.5)
        frit_sections.append([p_i, p_m, p_o])

    ws_frit = su.loft_sections(
        "GH_WindshieldFrit",
        frit_sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0005,
    )
    _orient_sheet_normals(ws_frit, lambda p: (0.20 * p[0], 0.55, 0.83))
    objs.append(ws_frit)

    # 3. Sealed matte-black lower cowl trough closing the base of the windshield under hood trailing lip
    n_cowl = 20
    cowl_sections = []
    for j in range(n_cowl):
        sx = j / (n_cowl - 1)
        px, py, pz = gs.ws_point(sx, 1.0)
        if j == 0:
            px = 0.0
        # Sweep forward under hood base with realistic trough depression
        row = [
            (px, py - 0.015, pz - 0.006),
            (px, py + 0.010, pz - 0.022),
            (px, py + 0.052, pz - 0.026),
            (px, py + 0.088, pz - 0.008),
            (px, py + 0.115, pz - 0.016),
        ]
        cowl_sections.append(row)

    cowl = su.loft_sections(
        "GH_WindshieldCowl",
        cowl_sections,
        mat=mats["grille_matte_black"],
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0008,
    )
    _orient_sheet_normals(cowl, lambda p: (0.0, 0.2, 0.98))
    objs.append(cowl)

    return objs


def _build_wiper_assembly(
    name: str,
    col: Any,
    mats: dict,
    gs: _GreenhouseSurf,
    pivot_x: float,
    blade_x_start: float,
    blade_x_end: float,
    blade_sy_start: float,
    blade_sy_end: float,
) -> list[Any]:
    """Build one realistic curved low-profile aero wiper arm + spoiler blade hugging the windshield."""
    objs: list[Any] = []

    def ws_pt_from_x_sy(x_signed: float, sy: float, off_n: float) -> tuple[float, float, float]:
        sx = _clamp(abs(x_signed) / 0.706, 0.0, 0.96)
        p = gs.ws_point(sx, sy)
        n = gs.ws_normal(sx, sy)
        px = p[0] if x_signed >= 0.0 else -p[0]
        nx = n[0] if x_signed >= 0.0 else -n[0]
        return (px + nx * off_n, p[1] + n[1] * off_n, p[2] + n[2] * off_n)

    # 1. Curved aero beam blade with center spoiler ridge
    n_b = 18
    blade_sections = []
    for i in range(n_b):
        t = i / (n_b - 1)
        x = _lerp(blade_x_start, blade_x_end, t)
        sy = _lerp(blade_sy_start, blade_sy_end, t)
        # Blade slightly higher at center clip, tapering down at tips
        env = 0.65 + 0.35 * math.sin(math.pi * t)
        p_bot = ws_pt_from_x_sy(x, sy + 0.008, 0.0025)
        p_top = ws_pt_from_x_sy(x, sy - 0.005 * env, 0.011 * env + 0.003)
        p_bk = ws_pt_from_x_sy(x, sy - 0.009 * env, 0.005)
        p_ft = ws_pt_from_x_sy(x, sy + 0.008, 0.0085 * env + 0.002)
        blade_sections.append([p_bot, p_ft, p_top, p_bk])

    blade = su.loft_sections(
        f"{name}_Blade",
        blade_sections,
        mat=mats["wiper_rubber"],
        closed_u=False,
        closed_v=True,
        subsurf=1,
        mirror_x=False,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(blade)

    # 2. Tapered wiper arm sweeping from cowl pivot boss to mid-blade clip block
    clip_x = _lerp(blade_x_start, blade_x_end, 0.42)
    clip_sy = _lerp(blade_sy_start, blade_sy_end, 0.42)
    arm_pts = []
    arm_radii = []
    for i in range(10):
        t = i / 9.0
        ax = _lerp(pivot_x, clip_x, t)
        asy = _lerp(0.992, clip_sy, t ** 0.82)
        off = _lerp(0.012, 0.020, math.sin(math.pi * t * 0.72))
        arm_pts.append(ws_pt_from_x_sy(ax, asy, off))
        arm_radii.append(_lerp(0.0095, 0.0055, t))

    arm = su.make_tube_along_path(
        f"{name}_Arm",
        arm_pts,
        radius=arm_radii,
        segments=8,
        mat=mats["wiper_rubber"],
        closed=False,
        cap_ends=True,
        mirror_x=False,
        collection=col,
        subsurf=0,
        scale_y=0.65,
    )
    objs.append(arm)

    # 3. Sculpted pivot cap seated cleanly into cowl trough
    p_piv0 = ws_pt_from_x_sy(pivot_x, 0.996, -0.008)
    p_piv1 = ws_pt_from_x_sy(pivot_x, 0.994, 0.018)
    pivot_cap = su.make_tube_along_path(
        f"{name}_Pivot",
        [p_piv0, p_piv1],
        radius=[0.016, 0.012],
        segments=12,
        mat=mats["wiper_rubber"],
        closed=False,
        cap_ends=True,
        mirror_x=False,
        collection=col,
    )
    objs.append(pivot_cap)
    return objs


def _build_wipers(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Twin LHD tandem aero wipers matching ref_view1_front.jpg and ref_hero_3q_front.jpg."""
    objs: list[Any] = []
    # Passenger (+X, left side of ref_view1_front.jpg): tucked lower along cowl edge
    objs.extend(
        _build_wiper_assembly(
            "GH_Wiper_R",
            col,
            mats,
            gs,
            pivot_x=0.585,
            blade_x_start=0.635,
            blade_x_end=0.145,
            blade_sy_start=0.974,
            blade_sy_end=0.968,
        )
    )
    # Driver (-X, right side of ref_view1_front.jpg): tucked cleanly along cowl
    objs.extend(
        _build_wiper_assembly(
            "GH_Wiper_L",
            col,
            mats,
            gs,
            pivot_x=0.055,
            blade_x_start=0.115,
            blade_x_end=-0.505,
            blade_sy_start=0.964,
            blade_sy_end=0.972,
        )
    )
    return objs


def _build_side_windows_and_bpillar(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Teardrop curved side glass + flush slightly-slanted gloss-black B-pillar + perimeter rubber trim."""
    objs: list[Any] = []

    # 1. Single continuous curved teardrop side window glass sheet (mirrored cleanly L/R)
    n_u = 34
    n_v = 14
    sw_sections = []
    for i in range(n_u):
        u = i / (n_u - 1)
        row = []
        for j in range(n_v):
            v = j / (n_v - 1)
            row.append(gs.sw_point(u, v))
        sw_sections.append(row)

    sw_glass = su.loft_sections(
        "GH_SideWindowGlass",
        sw_sections,
        mat=mats["glass_windshield"],
        closed_u=False,
        closed_v=False,
        subsurf=2,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
    )
    _orient_sheet_normals(sw_glass, lambda p: (1.0, 0.0, 0.35))
    objs.append(sw_glass)

    # 2. Flush sculpted gloss-black B-pillar divider!
    # Pixel-measured ratio in ref_view2_side.jpg: ~64% door glass : 7% B-pillar : 29% rear quarter glass.
    # On SIDE_WINDOW_CTRL (u=0 rear tip -0.76 -> u=1 front corner +0.79):
    # Rear quarter glass occupies u in [0.00, 0.29], B-pillar occupies u in [0.29, 0.36], door glass [0.36, 1.00].
    # Slight realistic ~3 deg rearward rake at top!
    n_bp_u = 6
    n_bp_v = 14
    bp_sections = []
    for j in range(n_bp_v):
        v = j / (n_bp_v - 1)
        # R3: shifted ~22mm forward (+u) & raked slightly rearward at top matching ref_view2_side.jpg!
        u0 = _lerp(0.312, 0.302, v)  # rear edge of B-pillar (faces quarter window)
        u1 = _lerp(0.376, 0.362, v)  # front edge of B-pillar (faces door window)
        row_out = []
        row_in = []
        for i in range(n_bp_u):
            fu = i / (n_bp_u - 1)
            u = _lerp(u0, u1, fu)
            p = gs.sw_point(u, v)
            n = gs.sw_normal(u, v)
            # Ultra-flush outer face +1.5mm proud of glass with gentle crown, solid inner return -12mm inside glass
            camber = 0.0012 * math.sin(math.pi * fu)
            row_out.append(_vadd(p, _vscale(n, 0.0015 + camber)))
            row_in.append(_vsub(p, _vscale(n, 0.012)))
        bp_sections.append(row_out + list(reversed(row_in)))

    bpillar = su.loft_sections(
        "GH_BPillar",
        bp_sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 0, 0.85), ("v", n_bp_u - 1, 0.85)],
        mirror_x=True,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(bpillar)

    # 3. Upper & lower perimeter rubber/gloss-black seals framing the entire teardrop window cleanly
    upper_pts = [gs.sw_point(i / 29.0, 1.0, extra_out=0.0015) for i in range(30)]
    objs.append(
        su.make_tube_along_path(
            "GH_SideWindowUpperTrim",
            upper_pts,
            radius=[0.0022 + 0.0050 * math.sin(math.pi * i / 29.0) for i in range(30)],
            segments=8,
            mat=mats["wiper_rubber"],
            closed=False,
            cap_ends=True,
            mirror_x=True,
            collection=col,
        )
    )

    lower_pts = [gs.sw_point(i / 29.0, 0.0, extra_out=0.003) for i in range(30)]
    # Lower weatherstrip beltline sill seal (sits crisply between side glass and crimson door top!)
    sill_sections = []
    for i, p in enumerate(lower_pts):
        n = gs.sw_normal(i / 29.0, 0.0)
        p_top_out = _vadd(p, _vscale(n, 0.004))
        p_bot_out = (p_top_out[0] + 0.004, p_top_out[1], p_top_out[2] - 0.014)
        p_bot_in = (p[0] - 0.018, p[1], p[2] - 0.016)
        p_top_in = (p[0] - 0.016, p[1], p[2] + 0.004)
        sill_sections.append([p_top_in, p_top_out, p_bot_out, p_bot_in])

    sill = su.loft_sections(
        "GH_SideWindowSillSeal",
        sill_sections,
        mat=mats["wiper_rubber"],
        closed_u=False,
        closed_v=True,
        subsurf=1,
        creases=[("v", 1, 0.72), ("v", 2, 0.65)],
        mirror_x=True,
        collection=col,
        cap_ends=True,
        recalc_normals=True,
    )
    objs.append(sill)

    return objs


def _build_rear_engine_glass(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Slanted trapezoidal rear engine bay glass + recessed wide rounded-trapezoid black frit frame."""
    objs: list[Any] = []
    n_y = 20
    n_x = 14

    # 1. Outer continuous curved glass sheet (ZERO break between clear pane and black frit -> liquid reflections!)
    rg_sections = []
    for i in range(n_y):
        sy = i / (n_y - 1)
        row = []
        for j in range(n_x):
            sx = j / (n_x - 1)
            row.append(gs.rg_point(sx, sy, seam_inset=0.003))
        rg_sections.append(row)

    rg_glass = su.loft_sections(
        "GH_RearEngineGlass",
        rg_sections,
        mat=mats["glass_rear_engine"],
        closed_u=False,
        closed_v=False,
        subsurf=2,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0008,
    )
    _orient_sheet_normals(rg_glass, lambda p: (0.15 * p[0], -0.28, 0.95))
    objs.append(rg_glass)

    # 2. Gloss-black ceramic frit border tucked 1.6mm BEHIND outer glass surface
    # Exact proportions from crop_rear_glass.png:
    # clear viewing aperture = rounded reverse trapezoid (~65% wide at top, ~56% wide at bottom,
    # ~11% slim top frit, ~21% wider bottom frit!)
    n_loop = 48
    inner_pts = []
    outer_pts = []
    for k in range(n_loop):
        t = k / (n_loop - 1)
        xn, yn = _rounded_half_trap_point(
            t,
            x_half_top=0.695,   # top translucent width ratio of outer hatch
            x_half_bot=0.605,   # bottom translucent width ratio (tapers smoothly inward!)
            y_top=0.875,        # ~12.5% top frit band
            y_bot=0.220,        # ~22% bottom frit band
            r_top=0.095,
            r_bot=0.080,
        )
        sx_in = _clamp(xn, 0.0, 0.99)
        sy_in = _clamp(1.0 - yn, 0.0, 1.0)

        if k == 0:
            sx_in, sx_out, sy_out = 0.0, 0.0, 0.0
        elif k == n_loop - 1:
            sx_in, sx_out, sy_out = 0.0, 0.0, 1.0
        else:
            sx_out, sy_out = _project_to_half_unit_rect(sx_in, sy_in)

        p_in = gs.rg_point(sx_in, sy_in, seam_inset=0.003)
        n_in = gs.rg_normal(sx_in, sy_in)
        p_out = gs.rg_point(sx_out, sy_out, seam_inset=0.003)
        n_out = gs.rg_normal(sx_out, sy_out)
        inner_pts.append(_vsub(p_in, _vscale(n_in, 0.0030)))
        outer_pts.append(_vsub(p_out, _vscale(n_out, 0.0030)))

    frit_sections = []
    for k in range(n_loop):
        p_i = inner_pts[k]
        p_o = outer_pts[k]
        p_m = _vscale(_vadd(p_i, p_o), 0.5)
        frit_sections.append([p_i, p_m, p_o])

    rg_frit = su.loft_sections(
        "GH_RearEngineGlassFrit",
        frit_sections,
        mat=mats["roof_gloss_black"],
        closed_u=False,
        closed_v=False,
        subsurf=1,
        mirror_x=True,
        collection=col,
        recalc_normals=False,
        merge_threshold=0.0005,
    )
    _orient_sheet_normals(rg_frit, lambda p: (0.15 * p[0], -0.28, 0.95))
    objs.append(rg_frit)

    # 3. Recessed matte-black perimeter hatch channel seam (sides + bottom trailing edge)
    side_pts = [gs.rg_point(1.0, i / 19.0, seam_inset=0.001) for i in range(20)]
    side_pts = [(p[0], p[1], p[2] - 0.0015) for p in side_pts]
    objs.append(
        su.make_panel_groove(
            "GH_RearHatchSideSeam",
            side_pts,
            width=0.006,
            depth=0.008,
            mat=mats["grille_matte_black"],
            collection=col,
            mirror_x=True,
            normal_hint=(0.18, -0.28, 0.94),
        )
    )
    bot_pts = [gs.rg_point(j / 12.0, 1.0, seam_inset=0.002) for j in range(13)]
    bot_pts = [(0.0 if j == 0 else p[0], p[1] - 0.002, p[2] - 0.002) for j, p in enumerate(bot_pts)]
    objs.append(
        su.make_panel_groove(
            "GH_RearHatchBotSeam",
            bot_pts,
            width=0.008,
            depth=0.010,
            mat=mats["grille_matte_black"],
            collection=col,
            mirror_x=True,
            normal_hint=(0.0, -0.35, 0.94),
        )
    )
    return objs


def _build_interior_header_flanges(col: Any, mats: dict, gs: _GreenhouseSurf) -> list[Any]:
    """Subtle dark inner structural headliner trim behind roof edges to prevent daylight leaks."""
    objs: list[Any] = []
    # Front roof header inner trim bar (tucked 22mm below roof/windshield top seam)
    front_secs = []
    for j in range(11):
        s = j / 10.0
        px, py, pz = gs.ws_point(s, 0.0)
        if j == 0:
            px = 0.0
        front_secs.append([
            (px, py - 0.055, pz - 0.022),
            (px, py - 0.008, pz - 0.018),
            (px, py - 0.008, pz - 0.004),
        ])
    objs.append(
        su.loft_sections(
            "GH_FrontHeaderInnerTrim",
            front_secs,
            mat=mats["grille_matte_black"],
            closed_u=False,
            closed_v=False,
            subsurf=1,
            mirror_x=True,
            collection=col,
            recalc_normals=False,
        )
    )

    # Rear roof header inner trim bar (tucked below rear glass trailing edge seam)
    rear_secs = []
    for j in range(11):
        s = j / 10.0
        px, py, pz = gs.rg_point(s, 0.0, seam_inset=0.0)
        if j == 0:
            px = 0.0
        rear_secs.append([
            (px, py + 0.055, pz - 0.022),
            (px, py + 0.006, pz - 0.018),
            (px, py + 0.006, pz - 0.004),
        ])
    objs.append(
        su.loft_sections(
            "GH_RearHeaderInnerTrim",
            rear_secs,
            mat=mats["grille_matte_black"],
            closed_u=False,
            closed_v=False,
            subsurf=1,
            mirror_x=True,
            collection=col,
            recalc_normals=False,
        )
    )
    return objs


# ---------------------------------------------------------------------------
# Required Public Entrypoint
# ---------------------------------------------------------------------------
def build(collection: Any, mats: dict, spec: Any) -> list[Any]:
    """Build the complete greenhouse, gloss-black canopy, glazing, louvers & wipers."""
    if not HAS_BPY:
        raise RuntimeError("greenhouse.build() requires Blender (bpy/bmesh).")

    gs = _GreenhouseSurf(spec)
    created: list[Any] = []
    created.extend(_build_roof_crown(collection, mats, gs))
    created.extend(_build_side_rail_and_a_pillar(collection, mats, gs))
    created.extend(_build_cpillar_louver_pods(collection, mats, gs))
    created.extend(_build_windshield(collection, mats, gs))
    created.extend(_build_wipers(collection, mats, gs))
    created.extend(_build_side_windows_and_bpillar(collection, mats, gs))
    created.extend(_build_rear_engine_glass(collection, mats, gs))
    created.extend(_build_interior_header_flanges(collection, mats, gs))
    return created
