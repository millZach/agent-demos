"""The everyday things in the park that are ridden: a closed laptop, a keyboard, a ruler on erasers, a taut cable.

Each is built in its own frame like the pieces in park_shapes.py. Where a thing has detail finer than a wheel (gaps between keys),
a plain block stands in for it in the height map.
"""
import math

import bmesh
import bpy

from park_shapes import GROUPS, P, SOLID, box, finish, layers, new_chart, note_edges, note_rail, placed, rod, towards


def stand_in(name, w, d, h, u0=0.0):
    """Only in the height map."""
    return box(name, u0 + w / 2, 0, w, d, 0.0, h, bevel=0.0, group="proxy")


def rounded(w, d, r, n=6):
    """Outline of a rectangle with round corners, from (0, -d/2) to (w, d/2), as (u, w) points with the length along it."""
    pts = []
    for cx, cy, a0 in ((w - r, d / 2 - r, 0), (r, d / 2 - r, 90), (r, -d / 2 + r, 180), (w - r, -d / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def shell(name, outline, rings, top_chart, rim_chart, bevel, solid=False):
    """A flat thing with round corners. rings: (inset, height) from the bottom up; the last one is closed with a lid."""
    bm = bmesh.new()
    cu = sum(p[0] for p in outline) / len(outline)
    us, ws = [p[0] for p in outline], [p[1] for p in outline]
    half_u, half_w = (max(us) - min(us)) / 2, (max(ws) - min(ws)) / 2
    loops = []
    for inset, h in rings:
        ku, kw = 1 - inset / half_u, 1 - inset / half_w
        loops.append([bm.verts.new(P(cu + (u - cu) * ku, w * kw, h)) for u, w in outline])
    n = len(outline)
    faces = []
    for a, b in zip(loops[:-1], loops[1:]):
        for k in range(n):
            faces.append((bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])), k))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    run = [0.0]
    for p, q in zip(outline, outline[1:] + outline[:1]):
        run.append(run[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    uv, at = layers(me)
    u0, w0 = min(us), min(ws)
    for i, poly in enumerate(me.polygons):
        lid = i == len(me.polygons) - 1
        at.data[poly.index].value = top_chart if lid else rim_chart
        k = None if lid else i % n
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            co = me.vertices[vi].co
            if lid:
                uv.data[li].uv = (co.x - u0, -co.y - w0)
            else:
                at_k = vi % n
                uv.data[li].uv = (run[k + 1] if at_k == (k + 1) % n else run[k], co.z)
    note_edges(me)
    return finish(ob, bevel, solid, segments=2)


def laptop(name, y, at, turn, width, profile, **_):
    length, h = profile[2][0], profile[2][1]
    with placed(y, at, turn):
        stand_in(name, length, width, h)
        out = rounded(length, width, 0.011)
        rim = new_chart(name, "rim", "flat", surface="alu_rim")
        under = new_chart(name, "base", "flat", surface="alu_rim")
        shell(name + "_lid", out, [(0.0012, 0.0098), (0.0, 0.0108), (0.0, h)], new_chart(name, "top", "flat", surface="laptop"), rim, 0.0009)
        shell(name + "_base", out, [(0.008, 0.0016), (0.0, 0.0050), (0.0, 0.0094)], 0, under, 0.0)  # its top is hidden by the lid
        for u in (0.03, length - 0.03):
            for w in (-width / 2 + 0.025, width / 2 - 0.025):
                box(f"{name}_foot", u, w, 0.016, 0.008, 0.0, 0.0018, bevel=0.0, solid=False, surface="rubber", piece=name + "_foot")


# rows of the keyboard: (width in keys, what is printed on it)
KEYS = [
    [(1, "esc"), *[(1, f"F{k}") for k in range(1, 13)], (1, "prt"), (1, "ins"), (1, "del"), (1, "~")],
    [(1, c) for c in "'1234567890-+"] + [(2, "back"), (1, "home"), (1, "up")],
    [(1.5, "tab")] + [(1, c) for c in "QWERTYUIOP:/"] + [(1.5, "&"), (1, "end"), (1, "dn")],
    [(1.75, "caps")] + [(1, c) for c in "ASDFGHJKL-'"] + [(2.25, "enter"), (1, "+"), (1, "-")],
    [(2.25, "shift")] + [(1, c) for c in "ZXCVBNM.!?"] + [(1.75, "shift"), (1, "1"), (1, "^"), (1, "2")],
    [(1.25, "ctrl"), (1.25, "fn"), (1.25, "alt"), (6.25, ""), (1.25, "alt"), (1.25, "fn"), (1.5, "ctrl"), (1, "<"), (1, "v"), (1, ">")],
]


def keyboard(name, y, at, turn, width, profile, **_):
    length, h = profile[2][0], profile[2][1]
    frame, bed = 0.0050, h - 0.0052
    with placed(y, at, turn):
        stand_in(name, length, width, h)
        rim = new_chart(name, "rim", "flat", surface="key_rim")
        out = rounded(length, width, 0.006, 4)
        keys = []
        pu, pw = (length - 2 * frame) / 17, (width - 2 * frame) / 6
        top = new_chart(name, "top", "flat", surface="keyboard", keys=keys)
        shell(name + "_tray", out, [(0.001, 0.0), (0.0, 0.002), (0.0, h - 0.0006), (frame - 0.0006, h - 0.0006), (frame, bed)], top, rim, 0.0)
        tray = GROUPS["ramps"][-1]
        me = tray.data  # the flat frame and the bed lie on the picture of the whole keyboard
        uv, ch = layers(me)
        for poly in me.polygons:
            if abs(poly.normal.z) > 0.9 and poly.center.z > 0.001 or poly.center.z > h - 0.0035 and abs(poly.normal.z) > 0.02:
                ch.data[poly.index].value = top
                for li in poly.loop_indices:
                    co = me.vertices[me.loops[li].vertex_index].co
                    uv.data[li].uv = (co.x, -co.y + width / 2)
        bm = bmesh.new()
        for r, row in enumerate(KEYS):
            u = frame
            for n, label in row:
                u0, u1, w0, w1 = u + 0.0009, u + n * pu - 0.0009, -width / 2 + frame + r * pw + 0.0008, -width / 2 + frame + (r + 1) * pw - 0.0008
                keys.append([round(v, 5) for v in (u0, w0 + width / 2, u1, w1 + width / 2)] + [label])
                low = [bm.verts.new(P(a, b, bed)) for a, b in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
                i = 0.0012
                mid = [bm.verts.new(P(a, b, h - 0.0006)) for a, b in ((u0 + i * 0.6, w0 + i * 0.6), (u1 - i * 0.6, w0 + i * 0.6), (u1 - i * 0.6, w1 - i * 0.6), (u0 + i * 0.6, w1 - i * 0.6))]
                high = [bm.verts.new(P(a, b, h)) for a, b in ((u0 + i, w0 + i), (u1 - i, w0 + i), (u1 - i, w1 - i), (u0 + i, w1 - i))]
                for a, b in ((low, mid), (mid, high)):
                    for k in range(4):
                        bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
                bm.faces.new(high)
                u += n * pu
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_keys")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name + "_keys", me)
        bpy.context.scene.collection.objects.link(ob)
        uv, ch = layers(me)
        for poly in me.polygons:
            ch.data[poly.index].value = top
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (co.x, -co.y + width / 2)
        finish(ob, 0.0, False)
        for poly in me.polygons:
            poly.use_smooth = abs(poly.normal.z) < 0.99 and abs(poly.normal.z) > 0.3


def ruler(name, y, a, b, floor, height, width=0.014, **_):
    """A wooden ruler lying on three erasers, as a ledge."""
    turn, n = towards(a, b)
    thick = 0.0030
    with placed(y + floor, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), turn):
        box(name, 0, 0, n, width, height - thick, height, bevel=0.0005, surface="ruler")
        for k, u in enumerate((-0.118, 0.006, 0.112)):
            box(f"{name}_eraser{k}", u, 0, 0.034, width - 0.0012, 0.0, height - thick, bevel=0.0011, segments=3, solid=False, surface="eraser", piece=f"eraser_{k}")
    note_rail(a, b, y + floor + height, y + floor + height, "ledge")


def cable(name, y, a, b, top_a, top_b, ground, radius=0.0022, **_):
    """A braided cable pulled tight between two posts, with the plugs still on it."""
    turn, n = towards(a, b)
    rod(name, (*a, y + top_a - radius), (*b, y + top_b - radius), radius, sides=16, solid=True, surface="cable")
    d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
    for k, (end, s) in enumerate(((a, 1), (b, -1))):
        at = lambda t: (end[0] + d[0] * t * s, end[1] + d[1] * t * s)  # noqa: B023,E731
        h = y + top_a - radius
        rod(f"{name}_plug{k}", (*at(0.004), h), (*at(0.026), h), radius + 0.00012, sides=16, surface="plug")
        rod(f"{name}_metal{k}", (*at(0.0), h), (*at(0.004), h), radius * 0.9, sides=16, surface="steel")
        rod(f"{name}_post{k}", (*at(0.010), y), (*at(0.010), h), 0.0020, sides=12, surface="steel")
        box(f"{name}_foot{k}", *at(0.010), 0.016, 0.024, y, y + 0.0009, rot=turn, bevel=0.0, solid=False, surface="steel", piece=f"{name}_foot{k}")
    note_rail(a, b, y + top_a, y + top_b, "rail")


GROUPS.setdefault("proxy", [])
__all__ = ["laptop", "keyboard", "ruler", "cable", "SOLID"]
