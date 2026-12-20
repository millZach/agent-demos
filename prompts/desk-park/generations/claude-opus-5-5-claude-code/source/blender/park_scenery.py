"""The things on the desk around the park: what somebody who loves fingerboarding would have lying about.

dress_park() puts them in a row on the window board behind the sill and the table. The chase camera comes back to z = -0.98 there,
so between the end of the riding (z = -0.84) and there nothing is taller than a pencil, and everything that stands is behind z = -0.995.
Colours and prints are not set here: every face names a cell ("enamel_mug", "cover_1"), and park_paint.py fills the cells per look.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from park_shapes import GROUPS, P, box, finish, lathe, rod

CELLS = {}  # name -> (width mm, height mm) of a print, or None for a plain swatch
rng = np.random.default_rng(11)


def art_layers(me):
    uv = me.uv_layers.get("art") or me.uv_layers.new(name="art")
    at = me.attributes.get("cell") or me.attributes.new("cell", "INT", "FACE")
    return uv, at


def cell_id(name, size=None):
    if name not in CELLS:
        CELLS[name] = size
    return list(CELLS).index(name)


def swatch(ob, name, where=None):
    """Give all faces (or those where(poly) picks) one plain material."""
    uv, at = art_layers(ob.data)
    cid = cell_id(name)
    for poly in ob.data.polygons:
        if where and not where(poly):
            continue
        at.data[poly.index].value = cid
        for li in poly.loop_indices:
            uv.data[li].uv = (0.5, 0.5)
    return ob


def printed(ob, name, size, where, fn):
    """Put a print on some faces. size in mm; fn(co) -> (0..1 across, 0..1 down)."""
    me = ob.data
    uv, at = art_layers(me)
    cid = cell_id(name, size)
    for poly in me.polygons:
        if not where(poly):
            continue
        at.data[poly.index].value = cid
        for li in poly.loop_indices:
            uv.data[li].uv = fn(me.vertices[me.loops[li].vertex_index].co)
    return ob


def mesh_object(name, bm, group="scenery"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return finish(ob, 0.0, False, group=group)


def tilt(ob, matrix):
    ob.matrix_world = matrix
    return ob


def outward(p):
    """Positive when a face of a turned shape looks away from its axis."""
    return p.normal.x * p.center.x + p.normal.y * p.center.y


def card(name, x, z, h, w, d, thick, cell, rot=0.0, side="paper", bevel=0.0):
    """A flat printed thing lying down: top printed, edges plain."""
    ob = box(name, x, z, w, d, h, h + thick, rot=rot, bevel=bevel, solid=False, group="scenery")
    swatch(ob, side)
    return printed(ob, cell, (w * 1000, d * 1000), lambda p: p.normal.z > 0.9, lambda co: (co.x / w + 0.5, 0.5 - co.y / d))


def wall_print(name, x, h, w, t, cell, rot, wall_z, lift=0.0006):
    """A print taped to the wall, h is its middle."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((sx * w / 2, 0, sh * t / 2)) for sx, sh in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = P(x, wall_z + lift, h)
    ob.rotation_euler = (0, math.radians(rot), 0)
    GROUPS["scenery"].append(ob)
    return printed(ob, cell, (w * 1000, t * 1000), lambda p: True, lambda co: (co.x / w + 0.5, 0.5 - co.z / t))


def wheel(x, z, h, cell, lean=None, turn=0.0, r=0.0039, w=0.0054):
    ob = lathe("spare_wheel", 0, 0, 0, [(r * 0.42, 0), (r * 0.82, 0), (r, w * 0.2), (r, w * 0.8), (r * 0.82, w), (r * 0.42, w), (r * 0.40, w * 0.6), (r * 0.40, w * 0.4)], segs=18)
    swatch(ob, cell)
    m = Matrix.Rotation(math.radians(turn), 4, "Z")
    if lean:
        m = m @ Matrix.Rotation(math.radians(lean), 4, "X")
        h += r * abs(math.sin(math.radians(lean)))
    return tilt(ob, Matrix.Translation(P(x, z, h)) @ m)


def truck(x, z, h, turn=0.0, flip=False):
    """A spare truck: baseplate, kingpin, hanger and axle."""
    bm = bmesh.new()
    cube = lambda at, s: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*s, 1)))  # noqa: E731
    turn90 = Matrix.Rotation(math.pi / 2, 4, "Y")
    cube((0, 0, 0.0007), (0.0105, 0.0165, 0.0014))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0027, radius2=0.0021, depth=0.0045, matrix=Matrix.Translation((0, 0.001, 0.0036)))
    cube((0, -0.0012, 0.0062), (0.0155, 0.0042, 0.0032))
    for rad, length in ((0.0019, 0.018), (0.0007, 0.030)):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=rad, radius2=rad, depth=length, matrix=Matrix.Translation((0, -0.0012, 0.0070)) @ turn90)
    ob = mesh_object("spare_truck", bm)
    swatch(ob, "raw_metal")
    m = Matrix.Translation(P(x, z, h)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    if flip:
        m = m @ Matrix.Translation((0, 0, 0.006)) @ Matrix.Rotation(math.radians(100), 4, "Y")
    return tilt(ob, m)


def deck(name, cell, matrix, length=0.096, width=0.029, thick=0.0016):
    """A spare deck: popsicle outline, nose and tail bent, graphic side up. Long along local Y."""
    n, cols = 30, 6
    bm = bmesh.new()
    r = width / 2
    rows = []
    for side in (0, 1):
        grid = []
        for i in range(n + 1):
            y = -length / 2 + length * (0.5 - 0.5 * math.cos(math.pi * i / n))
            end = max(0.0, abs(y) - (length / 2 - r))
            half = math.sqrt(max(0.0, r * r - end * end)) if end > 0 else r
            z = -0.36 * max(0.0, abs(y) - 0.030) + (0.0 if side == 0 else thick)  # upside down: nose and tail point down
            grid.append([bm.verts.new((half * (2 * k / cols - 1), y, z + 0.0005 * (2 * k / cols - 1) ** 2)) for k in range(cols + 1)])
        rows.append(grid)
    for side, grid in enumerate(rows):
        for i in range(n):
            for k in range(cols):
                f = (grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k])
                bm.faces.new(f if side else f[::-1])
    for i in range(n):
        for k in (0, cols):
            bm.faces.new((rows[0][i][k], rows[0][i + 1][k], rows[1][i + 1][k], rows[1][i][k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    ob = mesh_object(name, bm)
    swatch(ob, "ply_edge")
    swatch(ob, "grip_black", lambda p: p.normal.z < -0.7)
    printed(ob, cell, (width * 1000, length * 1000), lambda p: p.normal.z > 0.7, lambda co: (co.x / width + 0.5, 0.5 - co.y / length))
    return tilt(ob, matrix)


def ring(name, x, z, h, r_in, r_out, height, cell, core="card_brown", lean=None, turn=0.0):
    """A roll of tape lying flat, or leaning."""
    ob = lathe(name, 0, 0, 0, [(r_in, 0), (r_out, 0), (r_out, height), (r_in, height)], segs=40)
    swatch(ob, cell)
    swatch(ob, core, lambda p: abs(p.normal.z) < 0.5 and outward(p) < 0)
    m = Matrix.Translation(P(x, z, h)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    if lean:
        m = m @ Matrix.Rotation(math.radians(lean), 4, "X")
    return tilt(ob, m)


def stick(name, a, b, cells, sides=14):
    """A pen, marker or screwdriver made of sections. a, b: (x, z, h) ends; cells: [(end 0..1, radius or (from, to), cell)]."""
    va, vb = P(*a), P(*b)
    d = vb - va
    bm = bmesh.new()
    tags = bm.faces.layers.int.new("tag")
    last, start = None, 0.0
    for k, (end, rad, _) in enumerate(cells):
        r0, r1 = rad if isinstance(rad, tuple) else (rad, rad)
        for t, rr in ((start, r0), (end, r1)):
            vs = [bm.verts.new((rr * math.cos(2 * math.pi * i / sides), rr * math.sin(2 * math.pi * i / sides), t * d.length)) for i in range(sides)]
            if last is None:
                bm.faces.new(vs[::-1])[tags] = k
            else:
                for i in range(sides):
                    bm.faces.new((last[i], last[(i + 1) % sides], vs[(i + 1) % sides], vs[i]))[tags] = k
            last = vs
        start = end
    bm.faces.new(last)[tags] = len(cells) - 1
    tag = [f[tags] for f in bm.faces]
    ob = mesh_object(name, bm)
    for k, (_, _, cell) in enumerate(cells):
        swatch(ob, cell, lambda p, k=k: tag[p.index] == k)
    return tilt(ob, Matrix.Translation(va) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())


def succulent(x, z, r_pot, h_pot, size, leaves=34):
    pot = lathe("pot", x, z, 0, [(0, 0), (r_pot * 0.80, 0), (r_pot * 0.86, 0.002), (r_pot, h_pot), (r_pot * 0.90, h_pot), (r_pot * 0.88, h_pot - 0.006), (0, h_pot - 0.006)], segs=40)
    swatch(pot, "pot_glaze")
    swatch(pot, "soil", lambda p: p.normal.z > 0.9 and 0.005 < p.center.z < h_pot - 0.003)
    bm = bmesh.new()
    for i in range(leaves):
        t = i / leaves
        lift = math.radians(12 + 66 * t ** 0.8)
        L = size * (1.0 - 0.62 * t)
        W = L * 0.46
        rows, under = [], []
        for j in range(6):
            s = j / 5
            wide = W * 0.06 if j == 5 else W * (math.sin(math.pi * min(1, s * 0.86 + 0.10)) ** 0.75) * (1 - 0.10 * s)
            bend = 0.28 * L * s * s
            fat = 0.10 * W * math.sin(math.pi * min(1, 0.1 + s))
            rows.append([(L * s, wide * k / 2, bend + (0.10 * W if k else -0.06 * W)) for k in (-1, 0, 1)])
            under.append([(px, py * 0.9, pz - fat) for px, py, pz in rows[-1]])
        m = Matrix.Translation(P(x, z, h_pot - 0.005 + 0.010 * t)) @ Matrix.Rotation(i * 2.39996, 4, "Z") @ Matrix.Rotation(-lift, 4, "Y")
        top = [[bm.verts.new(m @ Vector(c)) for c in row] for row in rows]
        bot = [[bm.verts.new(m @ Vector(c)) for c in row] for row in under]
        for j in range(5):
            for k in range(2):
                bm.faces.new((top[j][k], top[j + 1][k], top[j + 1][k + 1], top[j][k + 1]))
                bm.faces.new((bot[j][k], bot[j][k + 1], bot[j + 1][k + 1], bot[j + 1][k]))
    me = bpy.data.meshes.new("succulent")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("succulent", me)
    bpy.context.scene.collection.objects.link(ob)
    finish(ob, 0.0, False, group="scenery")
    uv, at = art_layers(me)
    cid = cell_id("leaf", (30, 30))  # across the print: root to tip. down: outer leaves to the heart
    for p in me.polygons:
        at.data[p.index].value = cid
        j = (p.index % 20) // 4
        mid = p.center
        ends = sorted(p.loop_indices, key=lambda li: (me.vertices[me.loops[li].vertex_index].co - P(x, z, h_pot)).length)
        for li in p.loop_indices:
            uv.data[li].uv = (0.08 + 0.84 * ((j + (1 if li in ends[2:] else 0)) / 5), 0.1 + 0.8 * ((p.index // 20) / leaves))
        del mid
    return ob


def headphones(x, z, turn):
    """Lying flat on the desk, cups down, band towards the wall."""
    base = Matrix.Translation(P(x, z, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for s in (-1, 1):
        lean = Matrix.Rotation(math.radians(6 * s), 4, "Y")
        cup = lathe("phones_cup", 0, 0, 0, [(0, 0.004), (0.026, 0.004), (0.030, 0), (0.038, 0), (0.041, 0.006), (0.041, 0.014), (0.037, 0.016), (0.037, 0.026), (0.030, 0.032), (0, 0.034)], segs=36)
        swatch(cup, "phones_shell")
        swatch(cup, "phones_pad", lambda p: p.center.z <= 0.0155)
        tilt(cup, base @ Matrix.Translation((s * 0.062, 0, 0.002)) @ lean)
        badge = lathe("phones_badge", 0, 0, 0, [(0, 0), (0.017, 0), (0.016, 0.0012), (0, 0.0012)], segs=28)
        swatch(badge, "phones_badge")
        tilt(badge, base @ Matrix.Translation((s * 0.062, 0, 0.002)) @ lean @ Matrix.Translation((0, 0, 0.0330)))
    bm = bmesh.new()
    last = None
    for i in range(33):
        a = math.pi * i / 32
        c = Vector((0.073 * math.cos(a), 0.020 + 0.098 * math.sin(a), 0.021))
        out = Vector((math.cos(a), math.sin(a), 0))
        wide = 4 < i < 28
        half, thick = (0.0125, 0.0035) if wide else (0.007, 0.002)
        loop = [bm.verts.new(base @ (c + out * thick * p + Vector((0, 0, half * q)))) for p, q in ((-1, -0.9), (1, -1), (1.5, 0), (1, 1), (-1, 0.9))]
        if last:
            for k in range(5):
                bm.faces.new((last[k], last[(k + 1) % 5], loop[(k + 1) % 5], loop[k]))
        else:
            bm.faces.new(loop)
        last = loop
    bm.faces.new(last)
    swatch(mesh_object("phones_band", bm), "phones_band")


def camcorder(x, z, turn):
    """A small tape camera with a fat wide lens, the kind skate videos were shot on. No real model, no name."""
    base = Matrix.Translation(P(x, z, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")

    def part(w, d, h0, h1, ox, oy, cell, bevel=0.003):
        ob = box("cam_part", 0, 0, w, d, h0, h1, bevel=bevel, solid=False, group="scenery")
        swatch(ob, cell)
        return tilt(ob, base @ Matrix.Translation((ox, oy, (h0 + h1) / 2)))

    body = part(0.112, 0.050, 0.004, 0.066, 0, 0, "cam_grey", 0.006)
    printed(body, "cam_side", (112, 62), lambda p: p.normal.y < -0.9, lambda co: (co.x / 0.112 + 0.5, 0.5 - co.z / 0.062))
    part(0.080, 0.036, 0.0, 0.005, 0, 0, "cam_black", 0.001)
    part(0.074, 0.010, 0.012, 0.060, -0.012, 0.028, "cam_black")
    part(0.060, 0.020, 0.064, 0.077, 0.006, 0.0, "cam_black")
    for prof, off, cell in (
        ([(0, 0), (0.021, 0), (0.021, 0.022), (0.029, 0.026), (0.030, 0.044), (0.027, 0.044), (0.025, 0.040), (0, 0.038)], 0.054, "cam_black"),
        ([(0, 0), (0.024, 0), (0.019, 0.008), (0.010, 0.0125), (0, 0.0135)], 0.091, "cam_glass"),
    ):
        tilt(swatch(lathe("cam_lens", 0, 0, 0, prof, segs=32), cell), base @ Matrix.Translation((off, 0.0, 0.036)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    eye = swatch(lathe("cam_eye", 0, 0, 0, [(0, 0), (0.010, 0), (0.012, 0.022), (0.009, 0.022), (0, 0.018)], segs=20), "cam_black")
    tilt(eye, base @ Matrix.Translation((-0.050, 0.0, 0.070)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))


def ball(radius, cell, group="scenery", u=12, v=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=radius)
    ob = mesh_object("ball", bm, group=group)
    return swatch(ob, cell)


def toy(x, z, turn, h0=0.0):
    """A little vinyl ghost that lives on the monitor stand."""
    body = lathe("toy", 0, 0, 0, [(0, 0), (0.0125, 0), (0.0145, 0.002), (0.0135, 0.010), (0.0125, 0.020), (0.0115, 0.028), (0.0085, 0.034), (0.0045, 0.0368), (0, 0.0375)], segs=32)
    base = Matrix.Translation(P(x, z, h0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    tilt(swatch(body, "toy_body"), base)
    for s in (-1, 1):
        tilt(ball(0.0021, "toy_dark"), base @ Matrix.Translation((s * 0.0042, -0.0112, 0.0245)))
        tilt(ball(0.0030, "toy_body"), base @ Matrix.Translation((s * 0.0138, -0.002, 0.0150)))


def cable(name, points, r, cell, sides=5):
    """points: list of Vectors (Blender axes)."""
    bm = bmesh.new()
    last = None
    for i, p in enumerate(points):
        d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        m = d.to_track_quat("Z", "Y").to_matrix()
        loop = [bm.verts.new(p + m @ Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), 0))) for k in range(sides)]
        if last:
            for k in range(sides):
                bm.faces.new((last[k], last[(k + 1) % sides], loop[(k + 1) % sides], loop[k]))
        last = loop
    return swatch(mesh_object(name, bm), cell)


def smooth_path(pts, step=0.006):
    """Catmull-Rom through (x, z, h) points, as Blender vectors every few millimetres."""
    p = [np.array(q, float) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        n = max(2, int(np.linalg.norm(p[i + 1] - p[i]) / step))
        for k in range(n):
            t = k / n
            q = 0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3)
            out.append(P(q[0], q[1], max(q[2], 0.0006)))
    out.append(P(*pts[-1]))
    return out


# ---------------------------------------------------------------- things for the window board
def wrapped(ob, name, size, h0, h1, where, turn=0.0):
    """A label round something turned on a lathe. size in mm, h0 and h1 its lower and upper edge in the thing's own heights."""
    me = ob.data
    uv, at = art_layers(me)
    cid = cell_id(name, size)
    for poly in me.polygons:
        if not where(poly):
            continue
        at.data[poly.index].value = cid
        mid = math.atan2(poly.center.y, poly.center.x)
        base = ((mid + turn) / (2 * math.pi)) % 1.0
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            d = math.atan2(co.y, co.x) - mid
            d = (d + math.pi) % (2 * math.pi) - math.pi
            uv.data[li].uv = (min(1, max(0, base + d / (2 * math.pi))), min(1, max(0, (h1 - co.z) / (h1 - h0))))
    return ob


def spray_can(x, z, h, label, cap, turn=0.0, tall=0.150):
    r = 0.0255
    ob = lathe("spray_can", x, z, h, [(0, 0), (r - 0.002, 0), (r, 0.002), (r, 0.004), (r - 0.0006, 0.006), (r - 0.0006, tall - 0.028), (r, tall - 0.026), (r, tall - 0.023), (r * 0.82, tall - 0.013), (r * 0.5, tall - 0.009), (0, tall - 0.009)], segs=40)
    swatch(ob, "raw_metal")
    wrapped(ob, label, (160, 116), 0.006, tall - 0.028, lambda p: abs(p.normal.z) < 0.2 and 0.006 < p.center.z < tall - 0.028, turn)
    swatch(lathe("spray_cap", x, z, h + tall - 0.0165, [(0, 0), (r * 0.74, 0), (r * 0.74, 0.015), (r * 0.66, 0.0185), (0, 0.0185)], segs=32), cap)


def pot(x, z, h, r, tall, cell, saucer=True):
    if saucer:
        swatch(lathe("saucer", x, z, h, [(0, 0), (r * 0.95, 0), (r * 1.12, 0.006), (r * 1.06, 0.006), (r * 0.9, 0.002), (0, 0.002)], segs=36), cell)
        h += 0.002
    ob = lathe("pot", x, z, h, [(0, 0), (r * 0.76, 0), (r * 0.80, 0.002), (r * 0.95, tall * 0.80), (r * 1.02, tall * 0.80), (r * 1.04, tall), (r * 0.92, tall), (r * 0.90, tall - 0.008), (0, tall - 0.008)], segs=40)
    swatch(ob, cell)
    swatch(ob, "soil", lambda p: p.normal.z > 0.9 and p.center.z < tall - 0.004 and math.hypot(p.center.x, p.center.y) < r * 0.8)
    return h + tall - 0.008


def leaf_mesh(name, cards, cell, group="scenery"):
    """Leaves as little folded sheets with two sides. cards: list of rows of points, each row (left, middle, right)."""
    bm = bmesh.new()
    tag = bm.faces.layers.int.new("row")
    total = []
    for rows in cards:
        for flip in (0, 1):
            vs = [[bm.verts.new(c + (Vector((0, 0, -0.0003)) if flip else Vector())) for c in row] for row in rows]
            for j in range(len(rows) - 1):
                for k in range(2):
                    f = (vs[j][k], vs[j + 1][k], vs[j + 1][k + 1], vs[j][k + 1])
                    bm.faces.new(f[::-1] if flip else f)[tag] = len(total)
                    total.append((j / (len(rows) - 1), (j + 1) / (len(rows) - 1), k))
    tags = [f[tag] for f in bm.faces]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    finish(ob, 0.0, False, group=group)
    uv, at = art_layers(me)
    cid = cell_id(cell, (30, 30))
    for poly in me.polygons:
        at.data[poly.index].value = cid
        a, b, k = total[tags[poly.index]]
        near = poly.loop_indices
        order = [(a, k * 0.5), (b, k * 0.5), (b, k * 0.5 + 0.5), (a, k * 0.5 + 0.5)]
        idx = {}
        vs = [me.loops[li].vertex_index for li in near]
        lowest = min(range(4), key=lambda i: vs[i])  # the first corner made is the one at (a, k)
        for i in range(4):
            q = (i - lowest) % 4
            idx[near[i]] = q
        flip = vs[(lowest + 1) % 4] < vs[(lowest + 3) % 4]
        for li, q in idx.items():
            q = q if not flip else (4 - q) % 4
            t, w = order[q]
            uv.data[li].uv = (0.05 + 0.9 * t, 0.06 + 0.88 * w)
    return ob


def blade(root, way, length, width, droop, up=Vector((0, 0, 1)), n=6, fold=0.18, tip=0.04, belly=0.45):
    """One leaf: rows of three points from the root outwards. droop: how far it bends down at the end, per length."""
    way = way.normalized()
    side = way.cross(up)
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    top = side.cross(way).normalized()
    rows = []
    for j in range(n + 1):
        t = j / n
        w = width * max(tip, math.sin(math.pi * (t ** (math.log(0.5) / math.log(belly)))) ** 0.8) / 2
        mid = root + way * (length * t) + Vector((0, 0, -1)) * (droop * length * t * t)
        rows.append([mid - side * w + top * (w * fold), mid, mid + side * w + top * (w * fold)])
    return rows


def snake_plant(x, z, h, count=11, tall=0.20, r=0.022):
    cards = []
    for k in range(count):
        a, d = k * 2.39996, r * math.sqrt((k + 0.4) / count)
        lean = 0.10 + 0.22 * d / r
        L = tall * float(rng.uniform(0.6, 1.0))
        cards.append(blade(P(x, z, h) + Vector((math.cos(a) * d, math.sin(a) * d, 0)), Vector((math.cos(a) * lean, math.sin(a) * lean * 0.5, 1)), L, 0.022, 0.0, up=Vector((math.cos(a), math.sin(a), 0.2)), n=8, fold=0.35, tip=0.03, belly=0.35))
    leaf_mesh("snake_plant", cards, "leaf_band")


def rubber_plant(x, z, h, tall=0.42, leaves=13, size=0.15, away=0.0):
    """A stem with big leaves. away: the direction (radians, game axes) the leaves keep clear of by leaning the other way."""
    stem = [P(x + 0.012 * math.sin(t * 5), z, h + tall * t) for t in np.linspace(0, 1, 12)]
    cable("stem", stem, 0.0035, "stem", sides=7)
    cards = []
    for k in range(leaves):
        t = 0.22 + 0.76 * k / (leaves - 1)
        a = k * 2.2 + 0.4
        lift = 0.25 + 0.9 * t
        way = Vector((math.cos(a), max(-0.25, math.sin(a)), lift))
        cards.append(blade(stem[int(t * 11)], way, size * (1.1 - 0.45 * t), size * 0.48, 0.28 * (1 - t) + 0.08, n=7, fold=0.22, tip=0.02, belly=0.5))
    leaf_mesh("rubber_plant", cards, "leaf_big")


def vine(points, size=0.026, every=0.020, seed=3):
    """A trailing stem with heart-shaped leaves on both sides."""
    r = np.random.default_rng(seed)
    path = smooth_path(points, 0.004)
    cable("vine_stem", path[::2], 0.0009, "stem", sides=4)
    cards, run, side = [], 0.0, 1
    for a, b in zip(path[:-1], path[1:]):
        run += (b - a).length
        if run < every:
            continue
        run = 0.0
        side = -side
        d = (b - a).normalized()
        out = Vector((-1, 0.0, 0)) if abs(d.z) > 0.6 else Vector((0, -1, 0))  # towards the room: -y in Blender
        way = out * side * 0.9 + d * 0.35 + Vector((0, -0.55, 0.15)) + Vector(r.normal(0, 0.18, 3))
        s = size * float(r.uniform(0.6, 1.15))
        cards.append(blade(b, way, s, s * 0.86, 0.35, up=Vector((0, -0.6, 0.8)), n=5, fold=0.25, tip=0.05, belly=0.32))
    leaf_mesh("vine", cards, "leaf")


def cactus(x, z, h, r, tall, ribs=11, cell="cactus"):
    bm = bmesh.new()
    rings, segs = 12, ribs * 4
    grid = []
    for i in range(rings + 1):
        t = i / rings
        y = tall * t
        rr = r * (math.sin(math.pi * min(1, 0.22 + 0.78 * t)) ** 0.55 if t < 1 else 0.02)
        rr = r * max(0.02, (1 - max(0, (t - 0.55) / 0.45) ** 2.4)) * (0.82 + 0.18 * min(1, t * 4))
        grid.append([bm.verts.new((rr * (1 + 0.10 * math.cos(ribs * 2 * math.pi * k / segs)) * math.cos(2 * math.pi * k / segs), rr * (1 + 0.10 * math.cos(ribs * 2 * math.pi * k / segs)) * math.sin(2 * math.pi * k / segs), y)) for k in range(segs)])
    for i in range(rings):
        for k in range(segs):
            bm.faces.new((grid[i][k], grid[i][(k + 1) % segs], grid[i + 1][(k + 1) % segs], grid[i + 1][k]))
    bm.faces.new(grid[-1])
    ob = mesh_object("cactus", bm)
    me = ob.data
    uv, at = art_layers(me)
    cid = cell_id(cell, (40, 40))
    for poly in me.polygons:
        at.data[poly.index].value = cid
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            a = (math.atan2(poly.center.y, poly.center.x) * ribs / (2 * math.pi)) % 1
            ac = (math.atan2(co.y, co.x) * ribs / (2 * math.pi)) % 1
            ac = ac - 1 if ac - a > 0.5 else ac + 1 if a - ac > 0.5 else ac
            uv.data[li].uv = (min(0.98, max(0.02, ac)), min(0.98, max(0.02, 1 - co.z / tall)))
    return tilt(ob, Matrix.Translation(P(x, z, h)))


def radio(x, z, h, turn):
    base = Matrix.Translation(P(x, z, h)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    ob = box("radio", 0, 0, 0.190, 0.058, 0.004, 0.112, bevel=0.006, segments=3, solid=False, group="scenery")
    swatch(ob, "radio_shell")
    printed(ob, "radio_front", (190, 108), lambda p: p.normal.y < -0.9, lambda co: (co.x / 0.190 + 0.5, 0.5 - co.z / 0.108))
    tilt(ob, base @ Matrix.Translation((0, 0, 0.058)))
    for s in (-1, 1):
        f = box("radio_foot", 0, 0, 0.02, 0.04, 0, 0.004, bevel=0, solid=False, group="scenery")
        tilt(swatch(f, "black_plastic"), base @ Matrix.Translation((s * 0.07, 0, 0.002)))
    hd = [base @ Vector((0.085 * math.cos(a), 0, 0.110 + 0.030 * math.sin(a))) for a in np.linspace(0, math.pi, 16)]
    cable("radio_handle", hd, 0.0032, "lamp_steel", sides=8)
    cable("radio_aerial", [base @ Vector((0.082, 0.02, 0.112)), base @ Vector((0.16, 0.022, 0.33))], 0.0012, "lamp_steel", sides=6)


def trophy(x, z, h):
    swatch(lathe("trophy_foot", x, z, h, [(0, 0), (0.021, 0), (0.021, 0.018), (0.017, 0.021), (0, 0.021)], segs=32), "black_plastic")
    swatch(lathe("trophy_cup", x, z, h + 0.021, [(0, 0), (0.012, 0), (0.004, 0.006), (0.0035, 0.024), (0.010, 0.030), (0.020, 0.046), (0.023, 0.070), (0.0215, 0.070), (0.018, 0.046), (0.008, 0.032), (0, 0.032)], segs=36), "gold")
    for s in (-1, 1):
        cable("trophy_ear", [P(x + s * (0.021 + 0.013 * math.sin(a)), z, h + 0.021 + 0.050 + 0.014 * math.cos(a)) for a in np.linspace(0, math.pi, 10)], 0.0014, "gold", sides=6)


def leaning(name, x, z, h, w, t, cell, lean=14, turn=0.0, side="paper", thick=0.0006):
    """A photo or postcard standing against the window."""
    ob = box(name, 0, 0, w, thick, 0, t, bevel=0, solid=False, group="scenery")
    swatch(ob, side)
    printed(ob, cell, (w * 1000, t * 1000), lambda p: p.normal.y < -0.9, lambda co: (co.x / w + 0.5, 0.5 - co.z / t))
    return tilt(ob, Matrix.Translation(P(x, z, h)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "X") @ Matrix.Translation((0, 0, t / 2)))


def lamp(head, aim, arms, bulb_group="lamp_bulb"):
    """A lamp head pointing at aim, held by arms: lists of (x, z, h) points. head, aim: (x, h, z)."""
    d = (P(aim[0], aim[2], aim[1]) - P(head[0], head[2], head[1])).normalized()
    face = Matrix.Translation(P(head[0], head[2], head[1])) @ (-d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    shade = lathe("lamp_shade", 0, 0, 0, [(0.020, 0.074), (0.026, 0.070), (0.040, 0.040), (0.062, 0.0), (0.060, 0.0), (0.038, 0.039), (0.024, 0.068), (0.020, 0.071)])
    swatch(shade, "lamp_enamel")
    swatch(shade, "lamp_inside", lambda p: outward(p) < 0)
    tilt(shade, face)
    tilt(swatch(lathe("lamp_neck", 0, 0, 0, [(0, 0.066), (0.021, 0.066), (0.021, 0.085), (0.012, 0.094), (0, 0.094)], segs=24), "lamp_enamel"), face)
    tilt(swatch(lathe("lamp_bulb", 0, 0, 0, [(0, 0.016), (0.012, 0.019), (0.018, 0.028), (0.014, 0.042), (0, 0.050)], segs=24, group=bulb_group), "lamp_bulb"), face)
    neck = face @ Vector((0, 0, 0.09))
    pts = [P(a[0], a[1], a[2]) for a in arms] + [neck]
    for a, b in zip(pts[:-1], pts[1:]):
        for s in (-1, 1):
            off = Vector((s * 0.006, 0, 0))
            cable("lamp_arm", [a + off, b + off], 0.0035, "lamp_steel", sides=10)
    for q in pts[1:-1]:
        tilt(swatch(lathe("lamp_knob", 0, 0, 0, [(0, -0.013), (0.010, -0.013), (0.010, 0.013), (0, 0.013)], segs=20), "lamp_enamel"), Matrix.Translation(q) @ Matrix.Rotation(math.pi / 2, 4, "Y"))


# ---------------------------------------------------------------- the window
def window(win, wall_z):
    """Frame, sashes and the board in front of them. win: {"x": (from, to), "h": (from, to), "glass": z, "panes": sashes}."""
    (x0, x1), (h0, h1), g, n = win["x"], win["h"], win["glass"], win["panes"]
    bar = lambda nm, a, b, c, d, lo, hi, bev=0.003, cell="window_paint": swatch(box(nm, (a + b) / 2, (c + d) / 2, b - a, d - c, lo, hi, bevel=bev, solid=False, group="scenery"), cell)  # noqa: E731
    front, back = g + 0.030, g - 0.034
    bar("frame_low", x0 - 0.02, x1 + 0.02, back, front + 0.012, h0 - 0.02, h0 + 0.018)
    bar("frame_top", x0 - 0.02, x1 + 0.02, back, front + 0.012, h1 - 0.030, h1 + 0.02)
    step = (x1 - x0) / n
    for k in range(n + 1):
        x = x0 + k * step
        w = 0.026 if 0 < k < n else 0.030
        bar("mullion", x - w, x + w, back, front + 0.008, h0, h1)
    for k in range(n):
        a, b = x0 + k * step + 0.026, x0 + (k + 1) * step - 0.026
        bar("sash_low", a, b, g - 0.018, front, h0 + 0.018, h0 + 0.060, 0.004)
        bar("sash_high", a, b, g - 0.018, front, h1 - 0.075, h1 - 0.030, 0.004)
        for x, w in ((a + 0.016, 0.016), (b - 0.016, 0.016)):
            bar("stile", x - w, x + w, g - 0.018, front, h0 + 0.018, h1 - 0.030, 0.004)
        bar("muntin", (a + b) / 2 - 0.0085, (a + b) / 2 + 0.0085, g - 0.010, g + 0.018, h0 + 0.05, h1 - 0.07, 0.003)
        for t in (0.335, 0.665):
            h = h0 + (h1 - h0) * t
            bar("muntin", a + 0.02, b - 0.02, g - 0.010, g + 0.0175, h - 0.0085, h + 0.0085, 0.003)
        # the catch
        if k % 2 == 0:
            swatch(box("catch", b + 0.008, front + 0.004, 0.018, 0.010, h0 + 0.36, h0 + 0.42, bevel=0.002, solid=False, group="scenery"), "brass")
            tilt(swatch(box("catch_arm", 0, 0, 0.010, 0.010, 0, 0.085, bevel=0.003, solid=False, group="scenery"), "brass"), Matrix.Translation(P(b + 0.008, front + 0.014, h0 + 0.40)) @ Matrix.Rotation(math.radians(72), 4, "Y"))


def glass(win):
    """One sheet behind the sashes: what sticks to it is a picture that repeats every half metre (u, v in metres)."""
    (x0, x1), (h0, h1), g = win["x"], win["h"], win["glass"] + 0.002
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(P(x, g, h)) for x, h in ((x0, h0), (x1, h0), (x1, h1), (x0, h1))])
    me = bpy.data.meshes.new("glass")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("glass", me)
    bpy.context.scene.collection.objects.link(ob)
    GROUPS["glass"] = [ob]


# ---------------------------------------------------------------- everything around the park
def dress_park(win, wall_z, lamps, board_h):
    """All that is not ridden. board_h: height of the window board. Returns the little lights: [{"pos": [x, h, z], "r": radius}]."""
    H = board_h
    cell_id("wall")
    window(win, wall_z)
    glass(win)

    lamp(lamps[0]["head"], lamps[0]["aim"], [(0.56, -1.075, 0.98), (0.47, -0.52, 1.10)])
    swatch(box("lamp_clamp", 0.56, -1.072, 0.040, 0.034, 0.94, 1.00, bevel=0.004, solid=False, group="scenery"), "lamp_enamel")
    lamp(lamps[1]["head"], lamps[1]["aim"], [(2.80, -0.34, 1.00), (2.42, -0.24, 1.08)])
    swatch(rod("lamp_pole", (2.80, -0.34, -0.74), (2.80, -0.34, 1.00), 0.0085, sides=16, group="scenery"), "lamp_enamel")
    swatch(lathe("lamp_foot", 2.80, -0.34, -0.76, [(0, 0), (0.13, 0), (0.13, 0.014), (0.02, 0.024), (0, 0.024)], segs=40), "lamp_enamel")

    back = win["glass"] + 0.072  # middle of what stands on the board: in front of the sashes, behind where the camera goes
    # --- left end: a big plant, zines with a cactus on them
    rubber_plant(-1.56, back + 0.015, pot(-1.56, back + 0.015, H, 0.060, 0.105, "pot_glaze"), tall=0.46)
    snake_plant(-1.335, back, pot(-1.335, back, H, 0.040, 0.066, "pot_b"), tall=0.22)
    h = H
    for k, (dx, rot, th) in enumerate([(0, 1, 0.016), (0.004, -3, 0.011), (-0.003, 2, 0.019), (0.002, -1, 0.009)]):
        ob = box(f"book{k}", -1.105 + dx, back + 0.002, 0.168, 0.084, h, h + th - 0.0002, rot=rot, bevel=0.0008, solid=False, group="scenery")
        swatch(ob, "pages")
        swatch(ob, f"spine_{k}", lambda p: p.normal.y < -0.9 or abs(p.normal.z) > 0.9)
        if k == 3:
            printed(ob, "cover_4", (168, 84), lambda p: p.normal.z > 0.9, lambda co: (co.x / 0.168 + 0.5, 0.5 - co.y / 0.084))
        h += th
    cactus(-1.128, back, pot(-1.128, back, h, 0.026, 0.036, "pot_c", saucer=False), 0.022, 0.044)

    # --- a mug of pens and brushes, spray cans, photos leaning on the window
    mx = -0.845
    mug = lathe("pen_mug", mx, back, H, [(0, 0), (0.033, 0), (0.036, 0.004), (0.036, 0.086), (0.0338, 0.086), (0.0338, 0.008), (0, 0.008)], segs=40)
    swatch(mug, "enamel_mug")
    for k, (dx, dz, lx, lz, L, c) in enumerate([(0.012, 0.006, 0.020, 0.004, 0.150, "pen_a"), (-0.014, 0.004, -0.024, 0.002, 0.142, "pen_b"), (0.004, -0.012, 0.006, -0.010, 0.172, "wood_light"),
                                                (-0.004, 0.012, -0.010, 0.010, 0.135, "pen_c"), (0.016, -0.006, 0.030, -0.006, 0.128, "pen_d"), (-0.010, -0.008, -0.016, -0.008, 0.160, "paint_b")]):
        stick(f"mug_pen{k}", (mx + dx, back + dz, H + 0.010), (mx + dx + lx, back + dz + lz, H + L), [(0.78, 0.0036, c), (0.98, (0.0042, 0.0038), c), (1.0, 0.002, c)], sides=10)
    for x, label, cap, turn in ((-0.655, "can_0", "paint_a", 2.0), (-0.590, "can_1", "paint_b", 1.3), (0.965, "can_2", "paint_c", 1.8)):
        spray_can(x, back + 0.004, H, label, cap, turn)
    for k, (x, turn, lean) in enumerate(((-0.435, 4, 13), (-0.345, -5, 17), (1.485, 3, 12), (1.590, -4, 16))):
        leaning(f"photo{k}", x, win["glass"] + 0.068 + 0.004 * k % 0.01, H, 0.072, 0.086, f"photo_{k}", lean=lean, turn=turn)
    toy(-0.245, back + 0.004, -8, H)

    # --- over the stairs: plants, a trophy
    succulent_on(-0.060, back, H, 0.034, 0.046, 0.050)
    snake_plant(0.130, back, pot(0.130, back, H, 0.033, 0.056, "pot_b"), tall=0.17, r=0.018)
    trophy(0.300, back, H)
    cactus(0.425, back, pot(0.425, back, H, 0.030, 0.042, "pot_c"), 0.019, 0.082, ribs=9)
    radio(0.745, back - 0.004, H, -2)

    # --- over the table: a vine that hangs down the wall, the camera that films it all, tins
    camcorder_on(1.335, back - 0.006, H, 168)
    top = pot(1.790, back + 0.004, H, 0.046, 0.070, "pot_glaze")
    x, z = 1.790, back + 0.004
    edge = wall_z + 0.072
    for k, (dx, low, sway) in enumerate(((-0.12, -0.035, 0.03), (0.02, 0.045, -0.04), (0.15, -0.06, 0.02), (0.26, 0.06, 0.05), (-0.24, 0.07, -0.02))):
        vine([(x + dx * 0.1, z, top), (x + dx * 0.35, z + 0.018, top + 0.035), (x + dx * 0.7, edge - 0.02, H + 0.028), (x + dx, edge + 0.004, H - 0.004), (x + dx + sway, edge + 0.002, H - 0.06), (x + dx + sway * 0.4, edge - 0.004, low)], seed=k + 3)
    tx = 2.190
    for k, (r, hh, c) in enumerate(((0.037, 0.044, "tin_side"), (0.035, 0.040, "tape_b"), (0.030, 0.030, "tin_side"))):
        y = H + sum((0.044, 0.040, 0.030)[:k])
        swatch(lathe(f"tin{k}", tx + 0.002 * k, back, y, [(0, 0), (r - 0.001, 0), (r, 0.001), (r, hh - 0.001), (r + 0.001, hh - 0.0005), (r - 0.001, hh), (0, hh)], segs=44), c)
    rubber_plant(2.520, back + 0.006, pot(2.520, back + 0.006, H, 0.048, 0.085, "pot_b"), tall=0.40, leaves=11)
    swatch(lathe("coffee_mug", 2.335, back, H, [(0, 0), (0.032, 0), (0.037, 0.006), (0.039, 0.030), (0.039, 0.080), (0.0368, 0.080), (0.0368, 0.012), (0, 0.010)], segs=44), "coffee_mug")

    # --- low things in front of them, none higher than 11 mm: what a session leaves behind
    L = H + 0.0002
    for k, (ax, az, rot, c) in enumerate([(-0.90, -0.930, 14, "paint_a"), (-0.76, -0.905, -6, "paint_b"), (0.86, -0.915, 10, "paint_c"), (0.20, -0.925, -9, "paint_a")]):
        r = math.radians(rot)
        stick(f"paint_pen{k}", (ax, az, L + 0.0052), (ax + 0.118 * math.cos(r), az - 0.118 * math.sin(r), L + 0.0052), [(0.62, 0.0050, "pen_white"), (0.66, 0.0052, c), (0.98, 0.0052, c), (1.0, 0.0042, c)])
    card("sticker_sheet_a", -0.500, -0.925, L, 0.092, 0.066, 0.0004, "sheet_a", rot=-9)
    card("sticker_sheet_b", 0.565, -0.935, L, 0.092, 0.066, 0.0004, "sheet_b", rot=12)
    swatch(box("wax", -0.205, -0.915, 0.030, 0.019, L, L + 0.0085, rot=-22, bevel=0.0022, solid=False, segments=3, group="scenery"), "wax")
    ring("tape_a", -1.215, -0.950, L, 0.0205, 0.0300, 0.0110, "tape_a")
    for k in range(26):  # spare wheels, trucks and screws in two small heaps
        cx = (-0.020, 0.420)[k % 2]
        wheel(cx + float(rng.normal(0, 0.032)), -0.930 + float(rng.uniform(-0.030, 0.030)), L, f"wheel_{'abcd'[k % 4]}", lean=90 if k % 5 == 0 else None, turn=float(rng.uniform(0, 360)))
    for dx, dz, t in ((0.060, -0.905, 24), (-0.085, -0.950, -40), (0.480, -0.905, 70)):
        truck(dx, dz, L, t)
    for k in range(14):
        x, z, a = 0.10 + float(rng.uniform(0, 0.09)), -0.955 + float(rng.uniform(0, 0.05)), float(rng.uniform(0, 6.28))
        stick(f"screw{k}", (x, z, L + 0.0011), (x + 0.0042 * math.cos(a), z + 0.0042 * math.sin(a), L + 0.0007), [(0.2, 0.0011, "raw_metal"), (1.0, 0.0005, "raw_metal")], sides=6)
    # on the strip behind the table
    card("zine_a", 1.400, -0.945, 0.0002, 0.150, 0.110, 0.0030, "cover_4", rot=-7, side="pages")
    for k, (x, rot) in enumerate(((2.40, 12), (1.700, -15))):
        card(f"deck_card{k}", x, -0.935, 0.0002, 0.029, 0.096, 0.0018, f"deck_{k}", rot=70 + rot, side="ply_edge")
    for k, (ax, az, rot, c) in enumerate([(1.52, -0.915, 8, "paint_c"), (2.30, -0.985, -4, "paint_b")]):
        r = math.radians(rot)
        stick(f"paint_pen_t{k}", (ax, az, 0.0054), (ax + 0.118 * math.cos(r), az - 0.118 * math.sin(r), 0.0054), [(0.62, 0.0050, "pen_white"), (0.66, 0.0052, c), (0.98, 0.0052, c), (1.0, 0.0042, c)])
    ring("tape_d", 2.315, -0.930, 0.0002, 0.0205, 0.0290, 0.0110, "tape_c")

    # --- prints on the wall: left and right of the window, and low behind the table, where the camera looks
    for k, (x, h, w, t, rot) in enumerate([
        (-1.96, 0.46, 0.150, 0.215, -2), (-2.16, 0.36, 0.105, 0.075, 3), (-1.86, 0.24, 0.070, 0.070, -5), (1.40, 0.065, 0.130, 0.093, 2), (3.02, 0.24, 0.100, 0.146, -3),
        (2.115, 0.075, 0.110, 0.080, -2), (2.500, 0.070, 0.080, 0.115, 4), (3.25, 0.42, 0.170, 0.235, -1), (2.320, 0.085, 0.080, 0.080, 5),
    ]):
        lift = 0.0046 if -0.1 < h < 0.15 and x > 1.2 else 0.0006
        wall_print(f"print{k}", x, h, w, t, f"poster_{k}", rot, wall_z, lift=lift)
        for s in (-1, 1):
            tab = wall_print(f"tab{k}{s}", x + s * w * 0.44, h + t * 0.47, 0.022, 0.010, "poster_0", rot + s * 38, wall_z, lift=lift + 0.0004)
            swatch(tab, "tape_tab")

    # --- little lights: swags across the window, a string under the edge of the sill, one lying along the window board
    lights = []
    (x0, x1), n = win["x"], win["panes"]
    step = (x1 - x0) / n
    for k in range(n):
        a, b = x0 + k * step, x0 + (k + 1) * step
        sag, hp = (0.15, 0.20, 0.16)[k % 3], win["h"][0] + 0.30
        pts = [P(a + (b - a) * t, win["glass"] + 0.047, hp - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 26)]
        cable("fairy_cable_wall", pts, 0.0006, "black_plastic", sides=4)
        lights += [(p + Vector((0, -0.003, -0.004)), 0.0034) for p in pts[1:-1:2]]
    for a, b in ((-1.13, -0.965), (-0.695, 0.275), (0.585, 1.135)):  # stays under the stone edge, out of reach of the wheels
        m = max(2, int((b - a) / 0.045))
        pts = [P(a + (b - a) * k / (m * 2), -0.4612, 0.1445 - 0.0022 * (k % 2)) for k in range(m * 2 + 1)]
        cable("fairy_cable_edge", pts, 0.00035, "copper", sides=4)
        lights += [(p + Vector((0, 0, -0.0016)), 0.0017) for p in pts[1::2]]
    lying = [(-1.45, -0.990), (-1.22, -0.992), (-1.03, -0.965), (-0.80, -0.985), (-0.60, -0.975), (-0.40, -0.982), (-0.16, -0.985), (0.04, -0.990), (0.24, -0.975), (0.48, -0.990), (0.72, -0.975), (0.95, -0.988), (1.12, -0.985)]
    path = smooth_path([(x, z, H + 0.0022) for x, z in lying], 0.005)
    cable("fairy_cable_board", path[::2], 0.00035, "copper", sides=4)
    run = 0.0
    for a, b in zip(path[:-1], path[1:]):
        run += (b - a).length
        if run > 0.052:
            run = 0.0
            lights.append((b + Vector((0, 0, 0.0012)), 0.0019))
    for p, r in lights:
        ob = ball(r, "fairy", group="bulbs", u=8, v=6)
        ob.location = p
    return [{"pos": [round(p.x, 4), round(p.z, 4), round(-p.y, 4)], "r": r} for p, r in lights]


def succulent_on(x, z, h, r_pot, h_pot, size):
    before = {id(o) for o in GROUPS["scenery"]}
    succulent(x, z, r_pot, h_pot, size)
    raise_new(before, h)


def camcorder_on(x, z, h, turn):
    before = {id(o) for o in GROUPS["scenery"]}
    camcorder(x, z, turn)
    raise_new(before, h)


def raise_new(before, h):
    for o in GROUPS["scenery"]:
        if id(o) not in before:
            o.matrix_basis = Matrix.Translation((0, 0, h)) @ o.matrix_basis
