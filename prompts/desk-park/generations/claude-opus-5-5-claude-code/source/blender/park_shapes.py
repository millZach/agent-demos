"""Building blocks for a fingerboard park: shapes that know how they are painted and lit.

Every face of a shape belongs to a chart: one flat (or unrolled) sheet with coordinates in metres, kept in the
UV layer "panel" and the face attribute "chart". park_build.py packs the charts into a texture atlas and
park_paint.py paints each one at true size, so a new layout needs no hand-made UVs.

Positions are written as the game sees them: x across the desk, z toward the player, h up.
Blender's own axes are (x, -z, h), which P() takes care of.

Park pieces are built in their own frame (u forward as x, w across as z, floor at 0) inside `with placed(y, at, turn):`,
which then stands them on their surface, turned. turn 0: u to +x. 90: u to -z. 180: u to -x. 270: u to +z.
"""
import contextlib
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

CHARTS = {}  # id -> {"piece", "part", "kind", "edges", ...}; id 0 is a face nobody sees
SOLID = []  # things the board can stand on or run into
RAILS = []
GROUPS = {"ramps": [], "scenery": [], "bulbs": [], "screen": [], "lamp_bulb": []}  # what ends up in which mesh


def P(x, z, h=0.0):
    return Vector((x, -z, h))


FRAME = {"turn": 0.0}  # how the piece being built is turned, kept with its charts for the painter


@contextlib.contextmanager
def placed(y, at, turn):
    """Everything made inside is built at the origin and then stands at height y, at (x, z), turned."""
    before = {id(o) for g in GROUPS.values() for o in g}
    FRAME["turn"] = turn
    yield
    FRAME["turn"] = 0.0
    m = Matrix.Translation(P(at[0], at[1], y)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for g in GROUPS.values():
        for o in g:
            if id(o) not in before:
                o.matrix_basis = m @ o.matrix_basis


def new_chart(piece, part, kind, **more):
    cid = len(CHARTS) + 1
    CHARTS[cid] = {"piece": piece, "part": part, "kind": kind, "edges": [], "turn": FRAME["turn"], **more}
    return cid


def finish(ob, bevel=0.0012, solid=True, segments=2, group="ramps"):
    for p in ob.data.polygons:
        p.use_smooth = True
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
    wn = ob.modifiers.new("normals", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    if solid:
        SOLID.append(ob)
    if group:
        GROUPS[group].append(ob)
    return ob


def layers(me):
    uv = me.uv_layers.get("panel") or me.uv_layers.new(name="panel")
    at = me.attributes.get("chart") or me.attributes.new("chart", "INT", "FACE")
    return uv, at


def chart_faces(ob, classify):
    """classify(poly, centre) -> (chart id, fn(co) -> (s, t)) or None for a face nobody sees. co is in object space."""
    me = ob.data
    uv, at = layers(me)
    for poly in me.polygons:
        got = classify(poly)
        cid, fn = got if got else (0, None)
        at.data[poly.index].value = cid
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = fn(co) if fn else (0.0, 0.0)
    note_edges(me)


def note_edges(me, sharp=math.radians(30)):
    """Write down, chart by chart, where the sharp edges run: outside corners get knocked and chipped, inside ones collect dust."""
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv["panel"]
    at = bm.faces.layers.int["chart"]
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        f0, f1 = e.link_faces
        if f0[at] == 0 and f1[at] == 0:
            continue
        if e.calc_face_angle(0.0) < sharp:
            continue
        kind = "out" if e.is_convex else "in"
        if f0[at] == 0 or f1[at] == 0:
            kind = "foot"  # where a piece meets the floor
        for f in (f0, f1):
            if f[at] == 0:
                continue
            ends = []
            for loop in f.loops:
                if loop.vert in e.verts:
                    ends.append(tuple(round(c, 6) for c in loop[uv].uv))
            if len(ends) == 2:
                CHARTS[f[at]]["edges"].append([*ends[0], *ends[1], kind])
    bm.free()


# ---------------------------------------------------------------- shapes
def box(name, x, z, w, d, h0, h1, rot=0.0, bevel=0.0012, solid=True, segments=2, group="ramps", surface="paint", piece=None, sides=None):
    """w along x, d along z, from height h0 to h1, turned rot degrees about the vertical."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=P(x, z, (h0 + h1) / 2))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (w, d, h1 - h0)
    ob.rotation_euler = (0, 0, math.radians(rot))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if group == "ramps":
        ids = {}

        def classify(poly):
            n = poly.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            pos = n[axis] > 0
            part = {0: ("right" if pos else "left"), 1: ("back" if pos else "front"), 2: ("top" if pos else "under")}[axis]
            if part == "under" or (sides and part not in sides):
                return None
            if part not in ids:
                ids[part] = new_chart(piece or name, part, "flat", surface=surface)
            if axis == 2:
                return ids[part], lambda co: (co.x + w / 2, d / 2 - co.y)
            if axis == 1:
                return ids[part], lambda co: (co.x + w / 2, co.z + (h1 - h0) / 2)
            return ids[part], lambda co: (co.y + d / 2, co.z + (h1 - h0) / 2)

        chart_faces(ob, classify)
    return finish(ob, bevel, solid, segments, group)


def rod(name, a, b, radius, sides=24, solid=False, group="ramps", surface="steel", piece=None):
    """Cylinder from point a to point b (game coordinates x, z, h)."""
    pa, pb = P(*a), P(*b)
    d = pb - pa
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=d.length, location=(pa + pb) / 2)
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if group == "ramps":
        cid = new_chart(piece or name, "round", "round", surface=surface)
        half = d.length / 2
        me = ob.data
        uv, at = layers(me)
        for poly in me.polygons:
            at.data[poly.index].value = cid
            cap = abs(poly.normal.z) > 0.9
            mid = math.atan2(poly.center.y, poly.center.x)
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                ang = math.atan2(co.y, co.x)
                if not cap and ang - mid > math.pi:
                    ang -= 2 * math.pi
                if not cap and ang - mid < -math.pi:
                    ang += 2 * math.pi
                uv.data[li].uv = (co.z + half, (ang + math.pi) * radius)
    return finish(ob, 0.0, solid, group=group)


def prism(name, profile, width, solid=True, bevel=0.0008, group="ramps", surface="paint", sides=None):
    """A side profile [(run, height), ...] pushed across from -width/2 to width/2, in the piece's own frame.
    The whole surface the board rides is one chart, unrolled along the run; each side is another."""
    x0, sx, z0, z1 = 0.0, 1, -width / 2, width / 2
    bm = bmesh.new()
    a = [bm.verts.new(P(x0 + sx * u, z0, h)) for u, h in profile]
    b = [bm.verts.new(P(x0 + sx * u, z1, h)) for u, h in profile]
    n = len(profile)
    bm.faces.new(a)
    bm.faces.new(b)
    for k in range(n):
        bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # walk round the outline from one end of the underside to the other, adding up the length
    under = [k for k in range(n) if abs(profile[k][1]) < 1e-9 and abs(profile[(k + 1) % n][1]) < 1e-9]
    ends = (under[0], (under[0] + 1) % n)
    # always from the low run to the high one, so that s on the sheet goes forward like u on the piece
    way = 1 if profile[ends[1]][0] < profile[ends[0]][0] else -1
    start = ends[1] if way > 0 else ends[0]
    run, along = 0.0, {start: 0.0}
    for i in range(1, n):
        p, q = profile[(start + way * (i - 1)) % n], profile[(start + way * i) % n]
        run += math.hypot(q[0] - p[0], q[1] - p[1])
        along[(start + way * i) % n] = run
    top = new_chart(name, "ride", "unrolled", surface=surface, length=run, width=z1 - z0, bends=[round(along[k], 5) for k in along],
                    profile=[[round(along[k], 5), profile[k][0], profile[k][1]] for k in sorted(along, key=along.get)])
    front = new_chart(name, "front", "side", surface=sides or surface)
    back = new_chart(name, "back", "side", surface=sides or surface)
    zmid = -(z0 + z1) / 2
    uv, at = layers(me)
    for poly in me.polygons:
        if abs(poly.normal.y) > 0.9:
            cid = back if poly.center.y > zmid else front
            fn = lambda co: ((co.x - x0) * sx, co.z)  # noqa: E731
        elif poly.normal.z < -0.9:
            cid, fn = 0, None
        else:
            cid, fn = top, None
        at.data[poly.index].value = cid
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            co = me.vertices[vi].co
            if cid == top:
                uv.data[li].uv = (along[vi % n], -co.y - z0)
            else:
                uv.data[li].uv = fn(co) if fn else (0.0, 0.0)
    note_edges(me)
    return finish(ob, bevel, solid, group=group)


def slab(name, low, high, h, solid=True, bevel=0.0006, surface="paint"):
    """A pyramid with a flat top, standing round the origin. low, high: half sizes (u, w) of the foot and the top."""
    corners = lambda q: [(-q[0], -q[1]), (q[0], -q[1]), (q[0], q[1]), (-q[0], q[1])]  # noqa: E731
    bm = bmesh.new()
    lowv = [bm.verts.new(P(x, z, 0.0)) for x, z in corners(low)]
    topv = [bm.verts.new(P(x, z, h)) for x, z in corners(high)]
    bm.faces.new(topv)
    bm.faces.new(lowv[::-1])
    for k in range(4):
        bm.faces.new((lowv[k], lowv[(k + 1) % 4], topv[(k + 1) % 4], topv[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)

    def classify(poly):
        nrm = poly.normal
        if nrm.z < -0.9:
            return None
        if nrm.z > 0.98:
            return new_chart(name, "top", "flat", surface=surface), lambda co: (co.x, -co.y)
        flat = Vector((nrm.x, nrm.y, 0)).normalized()
        across = Vector((-flat.y, flat.x, 0))
        up = nrm.cross(across).normalized()
        if up.z < 0:
            up = -up
        side = ("right" if flat.x > 0 else "left") if abs(flat.x) > abs(flat.y) else ("back" if flat.y > 0 else "front")
        o = poly.center.copy()
        return new_chart(name, side, "flat", surface=surface), lambda co: ((co - o).dot(across), (co - o).dot(up))

    chart_faces(ob, classify)
    return finish(ob, bevel, solid)


def lathe(name, x, z, h, profile, segs=56, solid=False, group="scenery"):
    """profile: closed loop of (radius, height) turned about the vertical axis."""
    bm = bmesh.new()
    rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), y)) for r, y in profile])
    n = len(profile)
    for k in range(segs):
        a, b = rings[k], rings[(k + 1) % segs]
        for i in range(n):
            j = (i + 1) % n
            if profile[i][0] < 1e-7 and profile[j][0] < 1e-7:
                continue
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = P(x, z, h)
    return finish(ob, 0.0, solid, group=group)


def join(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    for o in parts[1:]:
        if o in SOLID:
            SOLID.remove(o)
        for g in GROUPS.values():
            if o in g:
                g.remove(o)
    # modifiers differ between parts, so make them real before joining
    for o in parts:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


# ---------------------------------------------------------------- park pieces, as layout_big.py names them
LIP = 0.0005  # the bent sheet of a quarter pipe or bank is this thick where it meets the floor


def note_rail(a, b, ya, yb, kind):
    """What the board grinds: the ends drawn in 6 mm, as greybox.py does it."""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    k = 0.006 / n
    p = lambda t: [round(a[0] + (b[0] - a[0]) * t, 4), round(a[1] + (b[1] - a[1]) * t, 4)]  # noqa: E731
    RAILS.append({"a": p(k), "b": p(1 - k), "ya": round(ya + (yb - ya) * k, 5), "yb": round(yb - (yb - ya) * k, 5), "y": round(max(ya, yb), 5), "kind": kind})


def towards(a, b):
    """The turn that points u from a to b, and how far it is."""
    return math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])), math.hypot(b[0] - a[0], b[1] - a[1])


def rail(name, y, a, b, top_a, top_b, surface, ground, radius=0.0022, posts=3, **_):
    """Round bar from a to b, its top at top_a and top_b above y. Posts (how many, or how far along each stands) go down to whatever ground(x, z) says is there."""
    rod(name, (*a, y + top_a - radius), (*b, y + top_b - radius), radius, sides=16, solid=True, surface=surface)
    turn, n = towards(a, b)
    side = (math.sin(math.radians(turn)), math.cos(math.radians(turn)))
    for k, t in enumerate([0.07 + 0.86 * k / (posts - 1) for k in range(posts)] if isinstance(posts, int) else [at / n for at in posts]):
        x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        floor = min(ground(x + s * side[0] * 0.007, z + s * side[1] * 0.007) for s in (-1, 1))
        top = y + top_a + (top_b - top_a) * t - radius
        rod(f"{name}_post{k}", (x, z, floor), (x, z, top), radius * 0.8, sides=10, surface=surface)
        box(f"{name}_foot{k}", x, z, 0.012, 0.016, floor, floor + 0.0009, rot=turn, bevel=0.0, solid=False, surface=surface)
    note_rail(a, b, y + top_a, y + top_b, "rail")


def curb(name, y, a, b, floor, height, width=0.014, surface="concrete", edge="edge_steel", **_):
    """A narrow beam with steel edges: the trucks sit on it, the wheels hang either side."""
    turn, n = towards(a, b)
    with placed(y + floor, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), turn):
        box(name, 0, 0, n, width, 0.0, height, bevel=0.0007, surface=surface)
        if edge:
            for k, dz in enumerate((-width / 2 + 0.0008, width / 2 - 0.0008)):
                box(f"{name}_edge{k}", 0, dz, n + 0.0004, 0.0022, height - 0.0022, height + 0.0002, bevel=0.0003, solid=False, surface=edge)
    note_rail(a, b, y + floor + height, y + floor + height, "ledge")


def hubba(name, y, a, b, top_a, top_b, width=0.014, deck=0.0, deck_at=0.0, surface="concrete", **_):
    """A ledge that slopes down beside stairs. The first deck_at metres of it stand on something deck high."""
    turn, n = towards(a, b)
    with placed(y, a, turn):
        prism(name, [(0.0, deck), (0.0, top_a), (n, top_b), (n, 0.0), (deck_at, 0.0), (deck_at, deck)], width, bevel=0.0007, surface=surface)
        slope = math.atan2(top_a - top_b, n)
        for k, dz in enumerate((-width / 2 + 0.0008, width / 2 - 0.0008)):
            ob = box(f"{name}_edge{k}", 0, 0, math.hypot(n, top_a - top_b) + 0.0004, 0.0022, 0, 0.0024, bevel=0.0003, solid=False, surface="edge_steel")
            ob.matrix_basis = Matrix.Translation(P(n / 2, dz, (top_a + top_b) / 2 - 0.0010)) @ Matrix.Rotation(slope, 4, "Y")
    note_rail(a, b, y + top_a, y + top_b, "ledge")


def quarter(name, y, at, turn, width, radius=0.13, angle=50, deck=0.086, back_h=0.105, **_):
    """Quarter pipe with a steel coping, a deck behind it and a board at the back."""
    qa = math.radians(angle)
    q_run, q_h = radius * math.sin(qa), radius * (1 - math.cos(qa))
    arc = [(radius * math.sin(qa * k / 20), radius * (1 - math.cos(qa * k / 20)) + LIP) for k in range(21)]
    with placed(y, at, turn):
        prism(name, [(-0.015, 0.0), (0.0, LIP)] + arc[1:] + [(q_run + deck, q_h + LIP), (q_run + deck, 0.0)], width)
        lip = q_run + 0.001
        rod(f"{name}_coping", (lip, -width / 2 + 0.002, q_h - 0.0004), (lip, width / 2 - 0.002, q_h - 0.0004), 0.0016, sides=12, surface="coping")
        box(f"{name}_back", q_run + deck + 0.002, 0, 0.004, width, 0.0, back_h, bevel=0.0006, piece=f"{name}_back")
    t = math.radians(turn)
    c, s = math.cos(t), math.sin(t)
    ends = [(at[0] + q_run * c + w * s, at[1] - q_run * s + w * c) for w in (-width / 2, width / 2)]
    note_rail(*ends, y + q_h + 0.0012, y + q_h + 0.0012, "coping")


def stairs(name, y, at, turn, width, steps, rise, run, **_):
    top = steps * rise
    outline = [(0.0, 0.0), (0.0, top)]
    for k in range(1, steps):
        outline += [(k * run, top - (k - 1) * rise), (k * run, top - k * rise)]
    outline += [(steps * run, rise), (steps * run, 0.0)]
    with placed(y, at, turn):
        prism(name, outline[::-1], width, bevel=0.0005)


def bridge(name, a, b, width, ha, hb, start, thick=0.003, **_):
    """A sheet of hardboard from the edge of one table down to another. It shows from `start` metres on, where the desk ends."""
    turn, n = towards(a, b)
    at = lambda u: ha + (hb - ha) * u / n  # noqa: E731
    with placed(0.0, a, turn):
        box(name, 0, 0, 1, width, 0, thick, bevel=0.0, surface="hardboard")  # reshaped below: a sheared box
        ob = GROUPS["ramps"][-1]
        me = ob.data
        uv = me.uv_layers["panel"]
        for v in me.vertices:
            u = start if v.co.x < 0 else n
            v.co.x, v.co.z = u, at(u) - (0.0 if v.co.z > 0 else thick)
        ob.location = (0, 0, 0)
        slant = math.hypot(1, (hb - ha) / n)
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                s, t = uv.data[li].uv
                if abs(poly.normal.x) < 0.7:
                    uv.data[li].uv = ((co.x - start) * slant, t)
        me.update()
        for c in CHARTS.values():
            if c["piece"] == name:
                c["edges"] = []
        note_edges(me)


# ---------------------------------------------------------------- from Blender to flat arrays
def evaluated(ob, dg):
    """Triangles of an object as it is drawn, in game axes: position, normal, panel uv, light uv, chart (per corner)."""
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    nt, nl, nv = len(me.loop_triangles), len(me.loops), len(me.vertices)
    tl, tp = np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    me.loop_triangles.foreach_get("loops", tl)
    me.loop_triangles.foreach_get("polygon_index", tp)
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(nv * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    no = np.empty(nl * 3, np.float32)
    me.corner_normals.foreach_get("vector", no)
    no = no.reshape(-1, 3)
    mw = np.array(ob.matrix_world, np.float32)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    no = no @ np.linalg.inv(mw[:3, :3]).astype(np.float32)
    no /= np.maximum(1e-9, np.linalg.norm(no, axis=1, keepdims=True))

    def uv_of(layer):
        out = np.zeros(nl * 2, np.float32)
        l = me.uv_layers.get(layer)
        if l:
            l.uv.foreach_get("vector", out)
        return out.reshape(-1, 2)

    def face_int(attr):
        out = np.zeros(len(me.polygons), np.int32)
        a = me.attributes.get(attr)
        if a:
            a.data.foreach_get("value", out)
        return out

    swap = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)  # noqa: E731
    got = {
        "pos": swap(co[lv[tl]]), "nor": swap(no[tl]), "panel": uv_of("panel")[tl], "art": uv_of("art")[tl], "light": uv_of("light")[tl],
        "chart": np.repeat(face_int("chart")[tp], 3), "loops": tl.copy(), "poly": tp.copy(),
    }
    ev.to_mesh_clear()
    return got
