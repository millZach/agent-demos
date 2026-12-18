"""Blender 5.2.1 LTS Class-A automotive geometry & surfacing utilities.

CRITICAL BLENDER 5.2 COMPATIBILITY:
- `mesh.use_auto_smooth` does NOT exist in Blender 4.1+/5.2.
- All smooth shading uses `mesh.polygons.foreach_set("use_smooth", [True] * n)` +
  `sharp_edge` boolean attribute / `crease_edge` float attribute + Subsurf / WeightedNormal.
- Safe to `import` outside Blender (e.g. for `py_compile` and pure-Python spline resampling).
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

try:
    import bpy
    import bmesh
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    HAS_BPY = True
except ImportError:
    bpy = None
    bmesh = None
    Matrix = None
    Vector = None
    BVHTree = None
    HAS_BPY = False


def _require_bpy() -> None:
    if not HAS_BPY:
        raise RuntimeError("This function requires Blender (bpy/bmesh/mathutils).")


# ---------------------------------------------------------------------------
# Pure-Python Vector & Spline Helpers (available inside & outside Blender)
# ---------------------------------------------------------------------------
def _vsub(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vadd(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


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


def _vlen(a: Sequence[float]) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _vnorm(a: Sequence[float], fallback: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> tuple[float, float, float]:
    l = _vlen(a)
    if l < 1e-12:
        return fallback
    return (a[0] / l, a[1] / l, a[2] / l)


def _catmull_rom_pt(
    p0: Sequence[float],
    p1: Sequence[float],
    p2: Sequence[float],
    p3: Sequence[float],
    u: float,
) -> tuple[float, float, float]:
    u2 = u * u
    u3 = u2 * u
    out = []
    for d in range(3):
        out.append(
            0.5
            * (
                (2.0 * p1[d])
                + (-p0[d] + p2[d]) * u
                + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * u2
                + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * u3
            )
        )
    return (out[0], out[1], out[2])


def spline_resample(pts: Sequence[Sequence[float]], n: int, closed: bool = False) -> list[tuple[float, float, float]]:
    """Arc-length resampled smooth Catmull-Rom curve through 3D points."""
    pts3 = [(float(p[0]), float(p[1]), float(p[2])) for p in pts]
    m = len(pts3)
    if m == 0 or n <= 0:
        return []
    if m == 1 or n == 1:
        return [pts3[0]] * n
    if m == 2 and not closed:
        return [
            _vadd(_vscale(pts3[0], 1.0 - i / (n - 1)), _vscale(pts3[1], i / (n - 1)))
            for i in range(n)
        ]

    # Oversample for near-exact arc-length parameterization
    segs = m if closed else (m - 1)
    samples_per_seg = max(12, int(math.ceil((n * 6) / max(1, segs))))
    dense: list[tuple[float, float, float]] = []
    for i in range(segs):
        if closed:
            p0 = pts3[(i - 1) % m]
            p1 = pts3[i]
            p2 = pts3[(i + 1) % m]
            p3 = pts3[(i + 2) % m]
        else:
            p1 = pts3[i]
            p2 = pts3[i + 1]
            p0 = pts3[i - 1] if i > 0 else _vsub(_vscale(p1, 2.0), p2)
            p3 = pts3[i + 2] if (i + 2) < m else _vsub(_vscale(p2, 2.0), p1)
        limit = samples_per_seg if (closed or i < segs - 1) else samples_per_seg + 1
        for k in range(limit):
            u = k / samples_per_seg
            dense.append(_catmull_rom_pt(p0, p1, p2, p3, u))

    if closed:
        dense.append(dense[0])

    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + _vlen(_vsub(dense[i], dense[i - 1])))
    total = cum[-1]
    if total < 1e-12:
        return [pts3[0]] * n

    out: list[tuple[float, float, float]] = []
    denom = float(n) if closed else float(n - 1)
    j = 0
    for k in range(n):
        target = (k / denom) * total
        while j + 1 < len(cum) and cum[j + 1] < target:
            j += 1
        if j + 1 >= len(cum):
            out.append(dense[-1])
        else:
            span = cum[j + 1] - cum[j]
            frac = (target - cum[j]) / span if span > 1e-12 else 0.0
            a, b = dense[j], dense[j + 1]
            out.append((a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac, a[2] + (b[2] - a[2]) * frac))
    return out


def offset_curve_by_normal(
    pts: Sequence[Sequence[float]],
    offset: float,
    up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
    closed: bool = False,
) -> list[tuple[float, float, float]]:
    """Offset a 3D curve outward along a consistent binormal perpendicular to up_hint."""
    n = len(pts)
    out = []
    for i in range(n):
        if closed:
            prev_p = pts[(i - 1) % n]
            next_p = pts[(i + 1) % n]
        else:
            prev_p = pts[max(0, i - 1)]
            next_p = pts[min(n - 1, i + 1)]
        tan = _vnorm(_vsub(next_p, prev_p), (0.0, 1.0, 0.0))
        side = _vnorm(_vcross(tan, up_hint), (1.0, 0.0, 0.0))
        out.append(_vadd(pts[i], _vscale(side, offset)))
    return out


# ---------------------------------------------------------------------------
# Blender Collection / Object / Material Helpers
# ---------------------------------------------------------------------------
def ensure_collection(name: str, parent: Any = None) -> Any:
    _require_bpy()
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj: Any, collection: Any = None) -> Any:
    _require_bpy()
    target = collection if collection is not None else bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def assign_material(obj: Any, mat: Any) -> None:
    _require_bpy()
    if mat is None or obj is None or obj.data is None:
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def smooth_shade(obj: Any) -> None:
    """Blender 5.2-safe smooth shading across all polygons (no mesh.use_auto_smooth)."""
    _require_bpy()
    mesh = obj.data
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n)
    mesh.update()


def set_sharp_edges_by_angle(obj: Any, angle_deg: float = 38.0) -> None:
    """Mark edges sharper than angle_deg using Blender 5.2 `sharp_edge` attribute."""
    _require_bpy()
    mesh = obj.data
    thresh = math.radians(angle_deg)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    sharp_flags = [False] * len(bm.edges)
    for idx, e in enumerate(bm.edges):
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) >= thresh:
                sharp_flags[idx] = True
                e.smooth = False
        elif len(e.link_faces) == 1:
            e.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    attr = mesh.attributes.get("sharp_edge")
    if attr is None:
        attr = mesh.attributes.new(name="sharp_edge", type="BOOLEAN", domain="EDGE")
    if len(attr.data) == len(sharp_flags):
        attr.data.foreach_set("value", sharp_flags)
    mesh.update()


def recalc_normals_outward(obj: Any) -> None:
    _require_bpy()
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


# ---------------------------------------------------------------------------
# Modifiers (Subsurf, Mirror, WeightedNormal, Bevel, Solidify, Boolean)
# ---------------------------------------------------------------------------
def add_subsurf(obj: Any, levels: int = 2, render_levels: int | None = None) -> Any:
    _require_bpy()
    if levels <= 0 and (render_levels is None or render_levels <= 0):
        return None
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels if render_levels is not None else levels
    mod.boundary_smooth = "PRESERVE_CORNERS"
    mod.uv_smooth = "PRESERVE_BOUNDARIES"
    return mod


def apply_mirror_x(
    obj: Any,
    merge_threshold: float = 0.0005,
    clip: bool = True,
    use_bisect: bool = False,
) -> Any:
    """Attach a clean X-axis Mirror modifier (zero center seam pinching with clipping)."""
    _require_bpy()
    mod = obj.modifiers.new(name="MirrorX", type="MIRROR")
    mod.use_axis[0] = True
    mod.use_axis[1] = False
    mod.use_axis[2] = False
    mod.use_clip = clip
    mod.use_mirror_merge = True
    mod.merge_threshold = merge_threshold
    if use_bisect:
        mod.use_bisect_axis[0] = True
    return mod


def add_weighted_normal(obj: Any, weight: int = 50, keep_sharp: bool = True) -> Any:
    """Attach WeightedNormal modifier (safe on Blender 5.2, ensures smooth shading first)."""
    _require_bpy()
    smooth_shade(obj)
    mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.weight = weight
    mod.keep_sharp = keep_sharp
    mod.mode = "FACE_AREA"
    return mod


def add_bevel(
    obj: Any,
    width: float = 0.003,
    segments: int = 2,
    angle_limit_deg: float = 30.0,
    use_clamp_overlap: bool = True,
) -> Any:
    _require_bpy()
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_limit_deg)
    mod.use_clamp_overlap = use_clamp_overlap
    mod.harden_normals = False
    return mod


def add_solidify(obj: Any, thickness: float = 0.004, offset: float = -1.0, even_offset: bool = True) -> Any:
    _require_bpy()
    mod = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    mod.use_even_offset = even_offset
    mod.use_rim = True
    return mod


def add_bool_cut(
    target_obj: Any,
    cutter_obj: Any,
    operation: str = "DIFFERENCE",
    apply_mod: bool = False,
) -> Any:
    _require_bpy()
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    if apply_mod:
        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = target_obj.evaluated_get(deps)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj)
        old_mesh = target_obj.data
        target_obj.modifiers.remove(mod)
        target_obj.data = new_mesh
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        return None
    return mod


# ---------------------------------------------------------------------------
# Core Mesh Builders
# ---------------------------------------------------------------------------
def make_mesh_object(
    name: str,
    verts: Sequence[Sequence[float]],
    faces: Sequence[Sequence[int]],
    mat: Any = None,
    collection: Any = None,
    smooth: bool = True,
    recalc_normals: bool = True,
) -> Any:
    _require_bpy()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(float(c) for c in v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, collection)
    if recalc_normals and len(faces) > 0:
        recalc_normals_outward(obj)
    if smooth:
        smooth_shade(obj)
    assign_material(obj, mat)
    return obj


def _apply_crease_specs(bm: Any, n_u: int, n_v: int, closed_u: bool, closed_v: bool, creases: Any) -> None:
    """Apply Subsurf edge creases via Blender 5.2 `crease_edge` float bmesh layer."""
    if not creases:
        return
    layer = bm.edges.layers.float.get("crease_edge")
    if layer is None:
        layer = bm.edges.layers.float.new("crease_edge")

    bm.verts.ensure_lookup_table()
    # Map vertex index -> (u, v)
    v_to_uv = {i * n_v + j: (i, j) for i in range(n_u) for j in range(n_v)}

    # Support list of tuples: ("u", idx, weight) or ("v", idx, weight)
    # OR dict {idx: weight} treated as u-section rings
    rules: list[tuple[str, int, float]] = []
    if isinstance(creases, dict):
        for k, w in creases.items():
            if isinstance(k, tuple) and len(k) == 2:
                rules.append((str(k[0]), int(k[1]), float(w)))
            else:
                rules.append(("u", int(k), float(w)))
    else:
        for item in creases:
            if len(item) == 3:
                rules.append((str(item[0]), int(item[1]), float(item[2])))
            elif len(item) == 2:
                rules.append(("u", int(item[0]), float(item[1])))

    u_rules = {idx: w for axis, idx, w in rules if axis.lower() == "u"}
    v_rules = {idx: w for axis, idx, w in rules if axis.lower() == "v"}

    for e in bm.edges:
        uv0 = v_to_uv.get(e.verts[0].index)
        uv1 = v_to_uv.get(e.verts[1].index)
        if uv0 is None or uv1 is None:
            continue
        w = 0.0
        if uv0[0] == uv1[0] and uv0[0] in u_rules:
            w = max(w, u_rules[uv0[0]])
        if uv0[1] == uv1[1] and uv0[1] in v_rules:
            w = max(w, v_rules[uv0[1]])
        if w > 0.0:
            e[layer] = max(e[layer], min(1.0, w))


def loft_sections(
    name: str,
    sections: Sequence[Sequence[Sequence[float]]],
    mat: Any = None,
    closed_u: bool = False,
    closed_v: bool = False,
    subsurf: int = 2,
    creases: Any = None,
    mirror_x: bool = True,
    collection: Any = None,
    cap_ends: bool = False,
    recalc_normals: bool = True,
    weighted_normal: bool = False,
    sharp_angle: float | None = None,
    merge_threshold: float = 0.0005,
    solidify: float = 0.0,
) -> Any:
    """Loft a clean quad-dominant Class-A surface across ordered 3D cross-section loops.

    Args:
        name: Object & mesh name.
        sections: Sequence of U sections, each containing V 3D points (all same V count).
        mat: Blender Material (or None).
        closed_u: Wrap last section back to first section.
        closed_v: Wrap last point of each section back to first point.
        subsurf: Subdivision Surface level (0 disables modifier).
        creases: Optional edge crease rules, e.g. [("u", 0, 0.8), ("v", 5, 0.65)] or {0: 0.9}.
        mirror_x: Add clean X-axis Mirror modifier with clipping & seam merge.
        collection: Target bpy collection (defaults to scene collection).
        cap_ends: Cap start/end loops when closed_v and not closed_u.
        recalc_normals: Run outward face normal recalculation.
        weighted_normal: Add WeightedNormal modifier (applied after smooth shading).
        sharp_angle: Optional angle (deg) to tag Blender 5.2 `sharp_edge` attributes.
        solidify: Optional panel thickness (meters) if > 0.
    """
    _require_bpy()
    n_u = len(sections)
    if n_u < 2:
        raise ValueError(f"loft_sections({name!r}): need >= 2 sections, got {n_u}")
    n_v = len(sections[0])
    if n_v < 2:
        raise ValueError(f"loft_sections({name!r}): need >= 2 points per section, got {n_v}")
    for i, sec in enumerate(sections):
        if len(sec) != n_v:
            raise ValueError(
                f"loft_sections({name!r}): section {i} has {len(sec)} points, expected {n_v}"
            )

    bm = bmesh.new()
    grid_verts = []
    for sec in sections:
        row = [bm.verts.new((float(p[0]), float(p[1]), float(p[2]))) for p in sec]
        grid_verts.append(row)
    bm.verts.index_update()

    u_max = n_u if closed_u else (n_u - 1)
    v_max = n_v if closed_v else (n_v - 1)
    for i in range(u_max):
        i1 = (i + 1) % n_u
        for j in range(v_max):
            j1 = (j + 1) % n_v
            v00 = grid_verts[i][j]
            v10 = grid_verts[i1][j]
            v11 = grid_verts[i1][j1]
            v01 = grid_verts[i][j1]
            try:
                bm.faces.new((v00, v10, v11, v01))
            except ValueError:
                pass

    if cap_ends and closed_v and not closed_u and n_v >= 3:
        try:
            bm.faces.new(list(reversed(grid_verts[0])))
        except ValueError:
            pass
        try:
            bm.faces.new(grid_verts[-1])
        except ValueError:
            pass

    if creases:
        _apply_crease_specs(bm, n_u, n_v, closed_u, closed_v, creases)

    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, collection)
    smooth_shade(obj)
    assign_material(obj, mat)

    if sharp_angle is not None:
        set_sharp_edges_by_angle(obj, sharp_angle)

    # Modifier stack order matters: Mirror -> Solidify -> Subsurf -> WeightedNormal
    if mirror_x:
        apply_mirror_x(obj, merge_threshold=merge_threshold, clip=True)
    if solidify > 0.0:
        add_solidify(obj, thickness=solidify, offset=-1.0)
    if subsurf > 0:
        add_subsurf(obj, levels=subsurf, render_levels=subsurf)
    if weighted_normal:
        add_weighted_normal(obj, keep_sharp=True)

    return obj


def make_strip_ribbon(
    name: str,
    curve_a: Sequence[Sequence[float]],
    curve_b: Sequence[Sequence[float]],
    mat: Any = None,
    thickness: float = 0.0,
    subsurf: int = 1,
    mirror_x: bool = True,
    collection: Any = None,
) -> Any:
    """Build a smooth quad strip connecting two matched 3D curves."""
    return loft_sections(
        name=name,
        sections=[curve_a, curve_b],
        mat=mat,
        closed_u=False,
        closed_v=False,
        subsurf=subsurf,
        mirror_x=mirror_x,
        collection=collection,
        solidify=thickness,
    )


def _parallel_transport_frames(
    pts: Sequence[tuple[float, float, float]],
    closed: bool = False,
) -> list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]:
    """Compute twist-free Bishop frames (tangent, normal, binormal) along a 3D curve."""
    n = len(pts)
    tangents = []
    for i in range(n):
        if closed:
            p_prev = pts[(i - 1) % n]
            p_next = pts[(i + 1) % n]
        else:
            p_prev = pts[max(0, i - 1)]
            p_next = pts[min(n - 1, i + 1)]
        tangents.append(_vnorm(_vsub(p_next, p_prev), (0.0, 1.0, 0.0)))

    t0 = tangents[0]
    ref = (0.0, 0.0, 1.0) if abs(t0[2]) < 0.85 else (1.0, 0.0, 0.0)
    n0 = _vnorm(_vcross(t0, ref))
    b0 = _vnorm(_vcross(t0, n0))
    frames = [(t0, n0, b0)]

    for i in range(1, n):
        t_prev, n_prev, _ = frames[-1]
        t_cur = tangents[i]
        proj = _vsub(n_prev, _vscale(t_cur, _vdot(n_prev, t_cur)))
        if _vlen(proj) < 1e-6:
            alt = (1.0, 0.0, 0.0) if abs(t_cur[0]) < 0.85 else (0.0, 1.0, 0.0)
            proj = _vcross(t_cur, alt)
        n_cur = _vnorm(proj)
        b_cur = _vnorm(_vcross(t_cur, n_cur))
        frames.append((t_cur, n_cur, b_cur))
    return frames


def make_tube_along_path(
    name: str,
    path_pts: Sequence[Sequence[float]],
    radius: float | Sequence[float],
    segments: int = 16,
    mat: Any = None,
    closed: bool = False,
    cap_ends: bool = True,
    mirror_x: bool = False,
    collection: Any = None,
    subsurf: int = 0,
    scale_y: float = 1.0,
) -> Any:
    """Sweep a smooth circular or oval cross-section along a 3D path (twist-free)."""
    _require_bpy()
    pts = [(float(p[0]), float(p[1]), float(p[2])) for p in path_pts]
    n = len(pts)
    frames = _parallel_transport_frames(pts, closed=closed)
    radii = [float(radius)] * n if isinstance(radius, (int, float)) else [float(r) for r in radius]
    sections = []
    for i, (t, nr, bn) in enumerate(frames):
        r = radii[min(i, len(radii) - 1)]
        p = pts[i]
        ring = []
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            ca = math.cos(ang) * r
            sa = math.sin(ang) * r * scale_y
            ring.append(_vadd(p, _vadd(_vscale(nr, ca), _vscale(bn, sa))))
        sections.append(ring)

    return loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=closed,
        closed_v=True,
        subsurf=subsurf,
        mirror_x=mirror_x,
        collection=collection,
        cap_ends=(cap_ends and not closed),
    )


def make_panel_groove(
    name: str,
    path_pts: Sequence[Sequence[float]],
    width: float = 0.0045,
    depth: float = 0.005,
    mat: Any = None,
    collection: Any = None,
    mirror_x: bool = True,
    normal_hint: Sequence[float] | None = None,
    subsurf: int = 0,
) -> Any:
    """Create a crisp recessed U-channel dark shutline ribbon along a panel seam curve."""
    _require_bpy()
    pts = [(float(p[0]), float(p[1]), float(p[2])) for p in path_pts]
    frames = _parallel_transport_frames(pts, closed=False)
    hw = width * 0.5
    sections = []
    for i, (t, n_vec, b_vec) in enumerate(frames):
        p = pts[i]
        if normal_hint is not None:
            nh = _vnorm(normal_hint, (1.0, 0.0, 0.0))
        else:
            # Approximate outward body normal from (x, 0, 0.35*(z-0.45)) for automotive shells
            nh = _vnorm((p[0] if abs(p[0]) > 0.08 else 0.0, 0.0, max(0.05, p[2] - 0.35)), (1.0, 0.0, 0.0))
        side = _vnorm(_vcross(t, nh), b_vec)
        # Ensure normal points inward for groove depth
        inward = _vscale(nh, -depth)
        lip_l = _vadd(p, _vscale(side, -hw))
        bot_l = _vadd(_vadd(p, _vscale(side, -hw * 0.6)), inward)
        bot_r = _vadd(_vadd(p, _vscale(side, hw * 0.6)), inward)
        lip_r = _vadd(p, _vscale(side, hw))
        sections.append([lip_l, bot_l, bot_r, lip_r])

    return loft_sections(
        name=name,
        sections=sections,
        mat=mat,
        closed_u=False,
        closed_v=False,
        subsurf=subsurf,
        mirror_x=mirror_x,
        collection=collection,
        recalc_normals=False,
    )


def project_onto_surface(
    obj_or_pts: Any,
    target_obj: Any,
    max_dist: float = 0.20,
    offset: float = 0.0,
) -> Any:
    """Project vertices of a Blender object (or list of 3D points) onto target_obj surface.

    When passed a bpy.types.Object, modifies its mesh vertices in place and returns the object.
    When passed a sequence of 3D points, returns a new list of projected (x, y, z) tuples.
    """
    _require_bpy()
    deps = bpy.context.evaluated_depsgraph_get()
    eval_target = target_obj.evaluated_get(deps)
    mw = eval_target.matrix_world
    mwi = mw.inverted()

    bm = bmesh.new()
    bm.from_mesh(eval_target.to_mesh())
    bm.transform(mw)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    eval_target.to_mesh_clear()

    def _proj(pt: Sequence[float]) -> tuple[float, float, float]:
        vec = Vector((float(pt[0]), float(pt[1]), float(pt[2])))
        loc, norm, _idx, dist = bvh.find_nearest(vec, max_dist)
        if loc is None:
            return (float(pt[0]), float(pt[1]), float(pt[2]))
        res = loc + norm * offset
        return (float(res.x), float(res.y), float(res.z))

    if hasattr(obj_or_pts, "data") and hasattr(obj_or_pts, "matrix_world"):
        obj = obj_or_pts
        omw = obj.matrix_world
        omwi = omw.inverted()
        for v in obj.data.vertices:
            wp = omw @ v.co
            np_ = _proj((wp.x, wp.y, wp.z))
            v.co = omwi @ Vector(np_)
        obj.data.update()
        return obj

    return [_proj(p) for p in obj_or_pts]


if __name__ == "__main__":
    # Pure-Python self-test for spline_resample & offset_curve_by_normal
    pts = [(0.0, 0.0, 0.0), (0.5, 1.0, 0.2), (0.8, 2.0, 0.5)]
    res = spline_resample(pts, 11)
    assert len(res) == 11
    off = offset_curve_by_normal(res, 0.05)
    assert len(off) == 11
    print("surf_utils pure-Python self-test PASSED (HAS_BPY=", HAS_BPY, ")")
