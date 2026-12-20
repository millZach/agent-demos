"""Builds the bedroom and the track as real objects: rounded edges, photographed surfaces, sun through two windows.

run: blender -b --factory-startup --python blender/room_build.py -- [--views] [--only a,b]
Needs work/track.json (node tools/export_track.mjs) and work/polyhaven (tools/get_textures.py).
Writes work/room.blend. --views also renders checks/room-<view>.jpg, small pictures from where the game camera would be.

Game axes are x along the back wall, y up, z into the room. Blender is (x, -z, y). Units are the game's, about 3.5 cm.
Every mesh belongs to one surface (SURF). Its first UV layer is for the photographed surface, the second for the light map.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORK, CHECKS, TEX = (os.path.join(ROOT, *p) for p in (("work",), ("checks",), ("work", "polyhaven")))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
random.seed(11)
TR = json.load(open(os.path.join(WORK, "track.json")))
X0, X1, Z0, Z1, H = -158.0, 158.0, -102.0, 116.0, 125.0
WINDOWS = [(66.0, 130.0, 46.0, 102.0), (-44.0, 20.0, 46.0, 102.0)]  # x from, x to, y from, y to, in the back wall
SUN = Vector((-88, -73, 112)).normalized()  # the way the light travels, game axes

# surface: photo folder, size of one tile in units, light map weight, roughness if there is no photo, tint by vertex colour
SURF = {
    "floor": ("laminate_floor_02", 62, 1.0), "wall": ("beige_wall_001", 60, 0.34), "ceiling": (None, 60, 0.16),
    "oak": ("oak_veneer_01", 34, 0.9), "white": (None, 40, 0.5), "linen": ("rough_linen", 16, 0.8), "curtain": ("rough_linen", 16, 0.6), "cotton": ("cotton_jersey", 14, 0.6),
    "wool": ("wool_boucle", 20, 0.6), "rug": ("dirty_carpet", 5, 1.0), "denim": ("denim_fabric", 22, 0.8), "paper": (None, 20, 0.75),
    "paint": (None, 20, 1.9), "plastic": (None, 20, 1.5), "metal": (None, 20, 0.7), "track": (None, 1, 1.7), "track_side": (None, 1, 1.1),
}
ROUGH = {"ceiling": 0.95, "white": 0.45, "paper": 0.85, "paint": 0.5, "plastic": 0.35, "metal": 0.25, "track": 0.42, "track_side": 0.42}
parts = {k: [] for k in SURF}


def P(x, y, z):
    return Vector((x, -z, y))


def lin(c):
    c = c.lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


def keep(bm, surf, colour="#ffffff", smooth=True, name=None, sharp=38):
    """Turns a bmesh in Blender axes into an object of one surface with one colour."""
    me = bpy.data.meshes.new(name or surf)
    if smooth:
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
                e.smooth = False
    bm.to_mesh(me)
    bm.free()
    c = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    col = (*lin(colour), 1.0) if isinstance(colour, str) else (*colour, 1.0)
    c.data.foreach_set("color", np.tile(np.array(col, np.float32), len(me.loops)))
    ob = bpy.data.objects.new(name or surf, me)
    bpy.context.scene.collection.objects.link(ob)
    parts[surf].append(ob)
    return ob


def box(surf, x, y, z, colour="#ffffff", r=0.25, seg=2, turn=(0, 0, 0), pivot=None):
    """x, y, z: (from, to) in game axes. r: edge rounding. turn: degrees about game x, y, z."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    size = (abs(x[1] - x[0]), abs(z[1] - z[0]), abs(y[1] - y[0]))
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    r = min(r, min(size) * 0.45)
    if r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect="EDGES")
    c = P(sum(x) / 2, sum(y) / 2, sum(z) / 2)
    m = Matrix.Rotation(math.radians(turn[0]), 4, "X") @ Matrix.Rotation(math.radians(turn[1]), 4, "Z") @ Matrix.Rotation(math.radians(-turn[2]), 4, "Y")
    at = Matrix.Translation(c) @ m if pivot is None else Matrix.Translation(P(*pivot)) @ m @ Matrix.Translation(c - P(*pivot))
    bmesh.ops.transform(bm, matrix=at, verts=bm.verts)
    return keep(bm, surf, colour)


def lathe(surf, profile, at, colour="#ffffff", n=40, tilt=(0, 0)):
    """profile: (radius, height) pairs from the bottom up, turned about a standing axis at (x, y, z)."""
    bm = bmesh.new()
    rings = []
    for r, h in profile:
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(k / n * math.tau), max(r, 1e-4) * math.sin(k / n * math.tau), h)) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    m = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return keep(bm, surf, colour)


def sheet(surf, f, nu, nv, colour="#ffffff", thick=0.0):
    """A cloth: f(u, v) gives a point in game axes for u, v in 0..1."""
    bm = bmesh.new()
    g = [[bm.verts.new(P(*f(i / nu, j / nv))) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if thick:
        bmesh.ops.solidify(bm, geom=bm.faces[:] + bm.edges[:] + bm.verts[:], thickness=thick)
    return keep(bm, surf, colour, sharp=80)


def puff(surf, x, y, z, colour, wrinkle=0.5, freq=0.12, squash=2.6, n=22, seed=0.0):
    """A stuffed thing such as a pillow or mattress: a rounded block with creases."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True)
    hx, hy, hz = abs(x[1] - x[0]) / 2, abs(z[1] - z[0]) / 2, abs(y[1] - y[0]) / 2
    for v in bm.verts:
        a, b, c = v.co
        k = (1 - abs(a) ** (squash * 2.4)) ** 0.5 * (1 - abs(b) ** (squash * 2.4)) ** 0.5 if abs(a) < 1 and abs(b) < 1 else 0
        q = Vector((a * hx, b * hy, c * hz * (0.32 + 0.68 * k)))
        w = noise.noise(Vector((q.x * freq + seed, q.y * freq, q.z * freq))) + 0.5 * noise.noise(Vector((q.x * freq * 2.3, q.y * freq * 2.3 + seed, 7)))
        q += v.co.normalized() * w * wrinkle
        v.co = q
    bmesh.ops.transform(bm, matrix=Matrix.Translation(P(sum(x) / 2, sum(y) / 2, sum(z) / 2)), verts=bm.verts)
    return keep(bm, surf, colour, sharp=80)


def book(x, y, z, colour, spine="-x"):
    """A hardback: boards, rounded spine, and a block of pages set back from the edges. spine: the side that faces out."""
    t = 0.32
    sx = spine[1] == "x"
    s = -1 if spine[0] == "-" else 1
    lo, hi = (x, z) if sx else (z, x)  # lo: depth axis, hi: thickness axis
    d0, d1 = (lo[0], lo[1]) if s < 0 else (lo[1], lo[0])

    def b(dep, thk, yy, surf, col, r):
        a = sorted(dep)
        return box(surf, a if sx else thk, yy, thk if sx else a, col, r, 2)

    b((d0 + s * -0.1, d1), (hi[0], hi[0] + t), y, "paper", colour, 0.1)
    b((d0 + s * -0.1, d1), (hi[1] - t, hi[1]), y, "paper", colour, 0.1)
    b((d0, d0 - s * 0.7), hi, y, "paper", colour, 0.28)
    b((d0 - s * 0.4, d1 + s * 0.5), (hi[0] + t * 0.8, hi[1] - t * 0.8), (y[0] + 0.3, y[1] - 0.35), "paper", "#efe6cf", 0.04)
    if hi[1] - hi[0] > 1.6:
        for yy in (y[0] + (y[1] - y[0]) * 0.16, y[0] + (y[1] - y[0]) * 0.8):
            b((d0 + s * 0.02, d0 - s * 0.3), (hi[0] + 0.15, hi[1] - 0.15), (yy, yy + 0.45), "paper", "#d9b65c", 0.05)


# ---------------------------------------------------------------- the room itself
def shell():
    box("floor", (X0, X1), (-4, 0), (Z0, Z1), r=0)
    box("ceiling", (X0 - 8, X1 + 8), (H, H + 4), (Z0 - 8, Z1 + 8), "#f3efe6", r=0)
    blue = "#8fb3c4"
    T = 8.0
    xs = sorted({X0 - T, X1 + T, *(v for w in WINDOWS for v in w[:2])})
    for a, b in zip(xs, xs[1:]):
        w = next((w for w in WINDOWS if w[0] == a and w[1] == b), None)
        for lo, hi in ([(0, H)] if not w else [(0, w[2]), (w[3], H)]):
            box("wall", (a, b), (lo, hi), (Z0 - T, Z0), blue, r=0)
    box("wall", (X0 - T, X1 + T), (0, H), (Z1, Z1 + T), blue, r=0)
    box("wall", (X0 - T, X0), (0, H), (Z0, Z1), blue, r=0)
    box("wall", (X1, X1 + T), (0, H), (Z0, Z1), blue, r=0)
    w = "#f4f1ea"
    for (a, b), (c, d) in (((X0, X1), (Z0, Z0 + 0.9)), ((X0, X1), (Z1 - 0.9, Z1)), ((X0, X0 + 0.9), (Z0, Z1)), ((X1 - 0.9, X1), (Z0, Z1))):
        box("white", (a, b), (0, 5.2), (c, d), w, 0.2)
        grow = lambda p, q, e: (p - e if p > min(X0, Z0) + 1 else p, q + e if q < max(X1, Z1) - 1 else q)  # noqa: E731
        box("white", grow(a, b, 0.5) if b - a < 2 else (a, b), (5.0, 6.2), grow(c, d, 0.5) if d - c < 2 else (c, d), w, 0.35, 3)
        box("white", (a, b), (H - 3, H), (c, d), w, 0.6, 3)
    for x0, x1, y0, y1 in WINDOWS:
        for x in ((x0 - 4, x0 + 0.2), (x1 - 0.2, x1 + 4)):
            box("white", x, (y0 - 1, y1 + 4), (Z0 - 0.2, Z0 + 1.1), w, 0.35, 3)
        box("white", (x0 - 4, x1 + 4), (y1, y1 + 4.4), (Z0 - 0.2, Z0 + 1.3), w, 0.35, 3)
        box("white", (x0 - 5.5, x1 + 5.5), (y0 - 1.6, y0 + 0.2), (Z0 - 7, Z0 + 4.6), w, 0.5, 4)
        box("white", (x0 - 4, x1 + 4), (y0 - 5, y0 - 1.5), (Z0 - 0.2, Z0 + 0.9), w, 0.3, 3)
        mx, my = (x0 + x1) / 2, y0 + (y1 - y0) * 0.5
        for a, b in ((x0, mx), (mx, x1)):  # two sashes, each with its own bars
            for x in ((a, a + 2.2), (b - 2.2, b)):
                box("white", x, (y0, y1), (Z0 - 5.6, Z0 - 3.4), w, 0.35, 3)
            for y in ((y0, y0 + 2.6), (y1 - 2.2, y1), (my - 0.6, my + 0.6)):
                box("white", (a, b), y, (Z0 - 5.4, Z0 - 3.6), w, 0.3, 3)
        lathe("metal", [(0.7, -1.4), (0.9, -1.2), (0.9, 1.2), (0.7, 1.4)], (mx, y0 + 12, Z0 - 2.9), "#c9a45c", 20)
        lathe("metal", [(0.8, 0), (0.8, x1 - x0 + 34)], (x0 - 17, y1 + 9, Z0 + 5), "#6b5b46", 20, (0, 90))
        for e in (x0 - 17.6, x1 + 17.6):
            lathe("metal", [(0.1, -1.6), (1.2, -1), (1.6, 0), (1.2, 1), (0.1, 1.6)], (e, y1 + 9, Z0 + 5), "#6b5b46", 20)
        for c0, c1, ph in ((x0 - 16, x0 + 1, 0.0), (x1 - 1, x1 + 16, 2.0)):  # curtains, drawn back
            bottom = 33 if x0 < 50 else 7
            sheet("curtain", lambda u, v, c0=c0, c1=c1, ph=ph, bottom=bottom: (
                c0 + (c1 - c0) * u + 0.5 * math.sin(v * 3 + ph), y1 + 8.6 - (y1 + 8.6 - bottom) * v,
                Z0 + 4.8 + (1.25 + 0.55 * v) * math.sin(u * math.tau * 5.5 + ph + 0.5 * math.sin(v * 2.2)) + 0.5 * math.sin(u * 47 + v * 3)), 96, 12, "#f2ecdf")
    # door in the front wall
    box("white", (48, 92), (0, 94), (Z1 - 0.8, Z1), w, 0.3)
    for x in ((45, 49), (91, 95)):
        box("white", x, (0, 97), (Z1 - 1.8, Z1), w, 0.4, 3)
    box("white", (45, 95), (93, 97.5), (Z1 - 1.9, Z1), w, 0.4, 3)
    for y in ((8, 42), (50, 86)):
        for x in ((53, 68), (72, 87)):
            box("white", x, y, (Z1 - 1.25, Z1 - 0.5), w, 0.55, 3)
    lathe("metal", [(0.1, 0), (1.5, 0.1), (1.6, 0.5), (0.7, 0.8), (0.7, 1.8), (1.9, 2.6), (2.0, 3.6), (1.2, 4.4), (0.1, 4.6)], (52.5, 45, Z1 - 0.6), "#c9a45c", 32, (90, 0))
    # round rug with a thick edge
    rings = [(46, "#34466f"), (39.5, "#e9dfc8"), (37, "#b5483a"), (27, "#e9dfc8"), (24.6, "#34466f"), (13, "#d9a441")]
    for k, (r, c) in enumerate(rings):
        inner = rings[k + 1][0] if k + 1 < len(rings) else 0
        prof = [(r, 0), (r + 0.1, 0.14), (r - 0.12, 0.29), (inner, 0.3)] if k == 0 else [(r, 0.3), (inner, 0.3)]
        bm = bmesh.new()
        n = 128
        rs = [[bm.verts.new((max(a, 0.01) * math.cos(i / n * math.tau), max(a, 0.01) * math.sin(i / n * math.tau), h)) for i in range(n)] for a, h in prof]
        for a, b in zip(rs, rs[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.translate(bm, vec=P(-30, 0, 26), verts=bm.verts)
        keep(bm, "rug", c)


def desk():
    box("oak", (-105, 51), (27.4, 29.5), (-100.5, -66), "#ffffff", 0.45, 4)
    box("white", (-102, -70), (1.4, 27.4), (-98, -68.4), "#eef0ee", 0.3)
    box("white", (-101, -71), (0, 1.6), (-97, -70), "#d9dbd8", 0.2)
    for k in range(3):
        y = 2.6 + k * 8.3
        box("white", (-101, -71), (y, y + 7.7), (-68.5, -67.2), "#f6f7f4", 0.35, 3)
        lathe("metal", [(0.5, 0), (0.45, 0.7), (1.05, 1.2), (1.15, 1.7), (0.7, 2.1), (0.05, 2.2)], (-86, y + 3.9, -67.3), "#c9a45c", 28, (90, 0))
    for x in (43, 47.6):
        pass
    for z in (-97, -71.5):
        lathe("white", [(1.5, 0), (1.5, 0.6), (1.35, 1), (2.1, 23), (2.2, 27.5)], (46, 0, z), "#f6f7f4", 28)
    box("white", (-70, 48), (22.6, 27.5), (-98, -96.8), "#f6f7f4", 0.2)
    box("white", (-70, 45), (23.4, 27.5), (-70.6, -69.6), "#f6f7f4", 0.2)
    # a stack of books lying down, beside the start
    y = 29.5
    for c, w, h, d, t in (("#9c2f28", 23, 3.7, 12.6, 1.5), ("#27506b", 21, 3.1, 12.0, -2.5), ("#d8c79c", 21.5, 2.7, 12.2, 1.0), ("#3f6b4a", 18, 3.3, 11.4, -4.0)):
        cx, cz = -60, -93.2
        for yy in ((y, y + 0.34), (y + h - 0.34, y + h)):
            box("paper", (cx - w / 2, cx + w / 2), yy, (cz - d / 2, cz + d / 2), c, 0.1, 2, (0, t, 0))
        box("paper", (cx - w / 2 + 0.5, cx + w / 2 - 0.5), (y + 0.3, y + h - 0.3), (cz - d / 2 + 0.3, cz + d / 2 - 0.5), "#efe6cf", 0.04, 1, (0, t, 0), (cx, y, cz))
        box("paper", (cx - w / 2, cx + w / 2), (y, y + h), (cz + d / 2 - 0.75, cz + d / 2), c, 0.35, 3, (0, t, 0), (cx, y, cz))
        y += h
    # pencil pot, lamp, mug
    lathe("plastic", [(3.7, 0), (3.9, 0.2), (4.1, 9.6), (4.0, 10), (3.7, 10), (3.5, 1)], (27, 29.5, -94.5), "#e9e7e1", 48)
    for c, a, b, dx, dz in (("#d9a521", 9, 5, 1.2, 0.6), ("#b3372c", -11, 2, -1.4, 0.2), ("#3d7a41", 4, -9, 0.4, -1.5), ("#2d58a8", -5, -6, -0.6, -0.9), ("#d9a521", 2, 10, 0, 1.6)):
        lathe("paint", [(0.5, 0), (0.5, 16.4)], (27 + dx, 31, -94.5 + dz), c, 6, (b, a))
        lathe("paint", [(0.5, 16.4), (0.14, 18)], (27 + dx, 31, -94.5 + dz), "#e3c08e", 6, (b, a))
    lathe("metal", [(5.2, 0), (5.3, 0.5), (5.0, 0.95), (1.0, 1.3), (0.5, 1.6), (0.45, 25)], (-14, 29.5, -95), "#b8bcc0", 48)
    lathe("paint", [(7.6, 0), (7.7, 0.15), (3.0, 8.4), (2.7, 8.5), (2.6, 8.3), (7.4, 0.1)], (-14, 51, -93), "#b5392d", 56, (12, 0))
    lathe("plastic", [(2.6, 0), (3.1, 0.3), (3.2, 6.8), (3.0, 7.0), (2.85, 6.7), (2.8, 0.7)], (38, 29.5, -93), "#e8e4da", 48)


def bookcase():
    c = "#ffffff"
    for z in ((-30, -28.6), (9.3, 10.7), (48.6, 50)):
        box("oak", (138, 157), (0, 100), z, c, 0.2)
    box("oak", (156, 157.5), (0, 100), (-30, 50), c, 0)
    for s in range(5):
        box("oak", (138.2, 157), (s * 22 + 1.2, s * 22 + 2.8) if s < 4 else (98.6, 100.2), (-30, 50), c, 0.2)
    shades = ["#8e3129", "#2b5570", "#d8caa4", "#41684a", "#c39a3a", "#5d4776", "#b3683a", "#3a4650", "#6f8f96", "#7a2f45", "#ded8c8"]
    for s in range(4):
        for a, b in ((-28, 9), (11, 48)):
            z = a + random.uniform(0, 1)
            stop = b - random.choice((0, 0, 6, 12))
            while z < stop - 2:
                w, h = random.uniform(1.5, 4.2), random.uniform(11.5, 17.5)
                book((139.6 + random.uniform(0, 1.6), 152 + random.uniform(0, 2)), (s * 22 + 2.8, s * 22 + 2.8 + h), (z, min(z + w, b)), random.choice(shades), "-x")
                z += w + 0.06
    lathe("paint", [(3.4, 0), (4.6, 1), (5.2, 4), (3.2, 9), (2.2, 10.4), (2.6, 12)], (148, 100.2, 34), "#4f7a83", 48)


def bed():
    box("oak", (-157, -110), (4, 12), (9, 113), "#ffffff", 0.5, 3)
    box("oak", (-157.4, -109.6), (0, 37), (112, 115), "#ffffff", 0.7, 4)
    for x in (-155, -112):
        box("oak", (x - 1.5, x + 1.5), (0, 5), (10, 13), "#ffffff", 0.3)
    puff("cotton", (-156, -111), (10.5, 20), (10, 112), "#f1eee6", 0.25, 0.1, 5)

    def duvet(u, v):
        x, z = -156.5 + 49.5 * u, 10.5 + 74 * v
        over = max(0, (x + 110.8) / 3.8)  # hangs over the side of the bed
        top = 21.2 + 1.5 * noise.noise(Vector((x * 0.07, z * 0.06, 1))) + 0.8 * noise.noise(Vector((x * 0.19, z * 0.16, 5))) + 0.35 * noise.noise(Vector((x * 0.5, z * 0.4, 9)))
        fold = 0.9 * noise.noise(Vector((z * 0.22, 3, 2)))
        return (min(x, -110.8) + min(over, 1) * 1.6 + fold * min(1, over), top - max(0, over) ** 1.4 * 1.0 - (over > 0) * over * 8.5, z)

    sheet("linen", duvet, 84, 92, "#5d7fa6")
    sheet("cotton", lambda u, v: (-156.5 + 47.5 * u, 23.0 + 1.3 * noise.noise(Vector((u * 4, v * 2, 3))) + 1.0 * math.sin(v * math.pi) - (max(0, u - 0.955) * 60) ** 1.2 * 0.6, 81 + 9 * v), 70, 10, "#f6f3ec")

    def throw(u, v):
        x, z = -156.5 + 51.5 * u, 14 + 22 * v + 1.2 * math.sin(u * 5)
        over = max(0, (x + 110.2) / 5.2)
        top = 23.4 + 1.0 * noise.noise(Vector((x * 0.1, z * 0.12, 21))) + 0.5 * noise.noise(Vector((x * 0.3, z * 0.3, 4)))
        return (min(x, -110.2) + min(over, 1) * 2.4, top - over * 11, z)

    sheet("wool", throw, 84, 26, "#ffffff")
    puff("cotton", (-155, -134.5), (20.5, 30), (93, 110), "#f6f3ec", 0.5, 0.16, 1.6, 24, 2.0)
    puff("cotton", (-132.5, -112), (20.5, 30), (93.5, 110.5), "#f6f3ec", 0.5, 0.16, 1.6, 24, 9.0)


def toys():
    def block(x, z, s, c, t, y=0.0):
        box("oak", (x - s / 2, x + s / 2), (y, y + s), (z - s / 2, z + s / 2), "#f0dcc0", 0.35, 4, (0, t, 0))
        for k, (dx, dy, dz) in enumerate(((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0))):  # a painted panel let into each face
            e, d = s * 0.39, s / 2
            f = lambda q: (-e, e) if q == 0 else (q * d - 0.06, q * d + 0.06)  # noqa: E731
            gx, gy, gz = f(dx), f(dy), f(dz)
            box("paint", (x + gx[0], x + gx[1]), (y + s / 2 + gy[0], y + s / 2 + gy[1]), (z + gz[0], z + gz[1]), c, 0.03, 1, (0, t, 0), (x, y, z))

    for a in ((61, 9, 8, "#b5392d", 17), (49.6, 14, 8, "#d9a521", -12), (55.6, 11.4, 8, "#2d58a8", 34, 8), (-60, 30, 7, "#3d7a41", 28), (-52, 37, 7, "#b5392d", 6), (101, 30, 7, "#d9a521", 22), (40, 99, 9, "#2d58a8", 12), (52, 102, 9, "#3d7a41", -22)):
        block(*a)
    # a ball of sewn panels: six colours
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=40, radius=11)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(P(-5, 11, 94)) @ Matrix.Rotation(0.5, 4, "X") @ Matrix.Rotation(0.4, 4, "Y"), verts=bm.verts)
    ob = keep(bm, "plastic", "#ffffff")
    cols, c = [lin(h) for h in ("#b5392d", "#efe9dc", "#2d58a8", "#efe9dc", "#d9a521", "#efe9dc")], ob.data.color_attributes["Color"]
    back = (Matrix.Translation(P(-5, 11, 94)) @ Matrix.Rotation(0.5, 4, "X") @ Matrix.Rotation(0.4, 4, "Y")).inverted()
    for p in ob.data.polygons:
        q = back @ p.center
        k = cols[int((math.atan2(q.y, q.x) / math.tau % 1) * 6) % 6] if abs(q.z) < 10.4 else cols[1]
        for li in p.loop_indices:
            c.data[li].color = (*k, 1)
    for x, z, col, t in ((-30, 46, "#d9a521", 20), (97, 12, "#b5392d", 64), (60, 57, "#3d7a41", -24), (-14, 42, "#2d58a8", 75)):  # crayons
        bm = bmesh.new()
        prof = [(1.0, -6), (1.15, -5.8), (1.15, 4), (0.95, 4.2), (0.35, 6.2), (0.05, 6.3)]
        rs = [[bm.verts.new((r * math.cos(i / 28 * math.tau), r * math.sin(i / 28 * math.tau), h)) for i in range(28)] for r, h in prof]
        for a, b in zip(rs, rs[1:]):
            for i in range(28):
                bm.faces.new((a[i], a[(i + 1) % 28], b[(i + 1) % 28], b[i]))
        bm.faces.new(rs[0][::-1])
        bmesh.ops.transform(bm, matrix=Matrix.Translation(P(x, 1.15, z)) @ Matrix.Rotation(math.radians(t), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"), verts=bm.verts)
        keep(bm, "paint", col)
    # toy chest
    box("oak", (95, 130), (1, 21), (91, 113), "#ffffff", 0.5, 3)
    box("oak", (94, 131), (21, 23), (90, 114), "#ffffff", 0.6, 4)
    for x in (97, 128):
        box("metal", (x - 1, x + 1), (18.5, 23.2), (89.6, 90.3), "#8d7a58", 0.15)
    # the stool the cat sits on
    cat = TR["tags"]["cat"]
    i = int(cat / TR["step"])
    cx, cz = TR["P"][i][0] + 0.5, TR["P"][i][2] + 25
    lathe("denim", [(10.8, 0.6), (11.5, 1.2), (11.7, 2.4), (11.4, 3.5), (10.2, 4.15), (0.1, 4.4)], (cx, 0, cz), "#ffffff", 72)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        lathe("oak", [(0.8, 0), (1.0, 0.8)], (cx + 8 * math.cos(a), 0, cz + 8 * math.sin(a)), "#ffffff", 20)


# ---------------------------------------------------------------- the track: one moulded section swept along the circuit
def track():
    n, st, W = len(TR["P"]), TR["step"], TR["half"]
    Pn, T, U, R = (np.array(TR[k]) for k in "PTUR")
    L = n * st
    delta = lambda a, b: (a - b + L / 2) % L - L / 2  # noqa: E731
    lip = np.array([0.0 if TR["open"][i] or TR["cross"][i] else 1.0 for i in range(n)])
    for _ in range(2):
        s = (np.roll(lip, 2) + lip + np.roll(lip, -2)) / 3
        lip = np.where(np.array(TR["cross"]) == 1, lip, s)
    drop = np.array([0.03 if TR["cross"][i] and abs(delta(i * st, TR["tags"]["crossB"])) < 7 else 0.0 for i in range(n)])
    # half of the moulding from the middle out: (sideways, up, how much the wall height scales it)
    top = [(0, 0, 0), (W * 0.33, 0, 0), (W * 0.66, 0, 0), (W - 0.2, 0, 0)]
    wall = [(W - 0.2, 0, 0), (W - 0.07, 0.04, 1), (W, 0.16, 1), (W + 0.01, 0.52, 1), (W + 0.05, 0.61, 1), (W + 0.14, 0.65, 1), (W + 0.23, 0.61, 1), (W + 0.28, 0.52, 1), (W + 0.28, -0.22, 0), (W + 0.22, -0.32, 0), (W + 0.1, -0.36, 0), (0, -0.36, 0)]
    both = {"track": [(-x, y, k) for x, y, k in top[:0:-1]] + top, "right": wall, "left": [(-x, y, k) for x, y, k in wall]}
    run = [i for i in range(n) if i % 2 == 0 or any(TR[k][(i + e) % n] for k in ('loop', 'gap', 'cross') for e in (-1, 0, 1))]  # every half unit only where it matters
    for name, prof in both.items():
        surf = "track" if name == "track" else "track_side"
        bm = bmesh.new()
        uv, lu = bm.loops.layers.uv.new("UVMap"), bm.loops.layers.uv.new("light")
        d = np.concatenate([[0], np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:])])])
        rows = []
        for i in run:
            o = Pn[i] - U[i] * drop[i]
            rows.append([bm.verts.new(P(*(o + R[i] * x + U[i] * (y * (lip[i] if k else 1))))) for x, y, k in prof])
        chunk = 92  # samples in one piece of light map
        place = {i: q for q, i in enumerate(run)}
        for q0, i in enumerate(run):
            j = run[(q0 + 1) % len(run)]
            if TR["gap"][i]:
                continue
            for k in range(len(prof) - 1):
                a, b = rows[place[i]], rows[place[j]]
                q = (a[k], a[k + 1], b[k + 1], b[k])
                f = bm.faces.new(q if name != "left" else q[::-1])
                f.smooth = True
                for lp in f.loops:
                    far = lp.vert in (b[k], b[k + 1])
                    kk = k if lp.vert in (a[k], b[k]) else k + 1
                    s = i + ((j - i) % n if far else 0)
                    across = (prof[kk][0] + W) / (2 * W) if surf == "track" else 0.02
                    lp[uv].uv = (across, s * st / 24)
                    lp[lu].uv = ((i // chunk) * 40 + d[kk], (s - (i // chunk) * chunk) * st)
        keep(bm, surf, "#ffffff", smooth=True, sharp=70, name=f"track_{name}")
    ends = [(i, 1) for i in range(n) if TR["gap"][i] and not TR["gap"][i - 1]] + [(i, -1) for i in range(n) if TR["gap"][i - 1] and not TR["gap"][i]]
    del ends
    # joints under the track, legs with a foot and a clamp, the loop's stand, the crossing plate
    blue, yellow, red = "#1c4fb0", "#e0ab1c", "#c23a2c"

    def on_track(i, x, y, z, colour, r=0.12):
        ob = box("plastic", x, y, z, colour, r)
        m = Matrix((R[i], U[i], -T[i])).transposed()
        swap = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # game to Blender
        ob.data.transform((Matrix.Translation(P(*Pn[i])) @ (swap @ m @ swap.inverted()).to_4x4()))
        return ob

    def clear(i):
        p = Pn[i]
        for j in range(0, n, 4):
            if abs(delta(i * st, j * st)) >= 12 and Pn[j][1] < p[1] - 1 and math.hypot(Pn[j][0] - p[0], Pn[j][2] - p[2]) < W + 1.8:
                return False
        return True

    s = 6.0
    while s < L:
        i = int(s / st) % n
        s += 24
        p = Pn[i]
        if TR["gap"][i] or TR["loop"][i]:
            continue
        on_track(i, (-W - 0.5, W + 0.5), (-0.72, -0.34), (-1.1, 1.1), blue)
        for e in (-1, 1):
            on_track(i, tuple(sorted((e * (W + 0.27), e * (W + 0.55)))), (-0.7, 0.1), (-1.1, 1.1), blue, 0.08)
        desk_top = -106 < p[0] < 53 and p[2] < -65
        if p[1] > 2.2 and not desk_top and clear(i):
            h = p[1] - 0.7
            lathe("plastic", [(2.6, 0), (2.7, 0.15), (2.5, 0.45), (1.0, 0.8), (0.75, 1.4), (0.6, 3)], (p[0], 0, p[2]), yellow, 40)
            lathe("plastic", [(0.52, 1), (0.52, h - 0.9), (0.9, h - 0.5), (0.95, h)], (p[0], 0, p[2]), blue, 28)
    i = int(TR["tags"]["loopTop"] / st)
    lx, lz = Pn[i][0], Pn[i][2]
    for k in (-1, 1):
        lathe("plastic", [(3.4, 0), (3.5, 0.2), (3.2, 0.6), (1.2, 1.1), (0.9, 2)], (lx, 0, lz + k * 11), yellow, 44)
        lathe("plastic", [(0.6, 1.4), (0.6, 26.2), (0.75, 26.5), (0.75, 27.2), (0.5, 27.4)], (lx, 0, lz + k * 11), blue, 32)
    box("plastic", (lx - 0.45, lx + 0.45), (25.9, 26.9), (lz - 11, lz + 11), blue, 0.2, 3)
    box("plastic", (lx - 1.0, lx + 1.0), (25.15, 26.0), (lz - 4.6, lz + 4.6), blue, 0.2, 3)
    c = Pn[int(TR["tags"]["crossA"] / st)]
    box("plastic", (c[0] - 6.7, c[0] + 6.7), (c[1] - 0.8, c[1] - 0.39), (c[2] - 6.7, c[2] + 6.7), blue, 0.15)
    for a in (-1, 1):
        for b in (-1, 1):
            lathe("plastic", [(0.85, 0), (0.85, 0.4), (0.5, 0.8), (0.45, 4.6), (0.6, 4.8)], (c[0] + a * 5.8, c[1] - 0.4, c[2] + b * 5.8), yellow, 24)
            lathe("plastic", [(0.85 * math.cos(t * math.pi / 14), 0.85 * math.sin(t * math.pi / 14)) for t in range(-7, 8)], (c[0] + a * 5.8, c[1] + 5.0, c[2] + b * 5.8), red, 24)


# ---------------------------------------------------------------- surfaces
def track_picture():
    """Orange plastic: five runs of shallow grooves, a joint and a mould mark every 24 units, scuffs along the way cars go."""
    w, h = 512, 2048
    rng = np.random.default_rng(5)
    u = np.linspace(0, 1, w)[None, :].repeat(h, 0)
    base = np.ones((h, w, 3)) * np.array(lin("#ff5a06"))
    rough = np.full((h, w), 0.40)
    height = np.zeros((h, w))
    for k in range(1, 6):
        d = np.abs(u - k / 6)
        height -= np.exp(-(d / 0.0045) ** 2)
        base *= (1 - 0.34 * np.exp(-(d / 0.0050) ** 2))[..., None]
    v = np.linspace(0, 1, h)[:, None].repeat(w, 1)
    seam = np.exp(-(np.minimum(v, 1 - v) / 0.0011) ** 2)
    height -= 1.6 * seam
    base *= (1 - 0.6 * seam)[..., None]
    scuff = np.zeros((h, w))
    for _ in range(900):  # fine scratches, nearly along the track
        x, y, ln, tilt, a = rng.uniform(0.02, 0.98) * w, rng.uniform(0, h), rng.uniform(40, 520), rng.normal(0, 0.02), rng.uniform(0.1, 0.6) ** 2
        t = np.arange(int(ln))
        scuff[(y + t).astype(int) % h, np.clip(x + tilt * t, 0, w - 1).astype(int)] += a
    k = np.array([0.25, 0.5, 0.25])
    scuff = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, scuff)
    scuff = np.clip(scuff, 0, 1)
    base = base * (1 - 0.35 * scuff[..., None]) + np.array(lin("#ffb88a")) * (0.35 * scuff[..., None])
    low = np.zeros((h, w))
    for f, a in ((4, 0.5), (11, 0.3), (29, 0.2)):  # faint handling marks, seamless along the track
        ph = rng.uniform(0, 6.28, 6)
        low += a * np.sin(u * f + ph[0] + 1.4 * np.sin(v * math.tau * 3 + ph[1])) * np.sin(v * math.tau * round(f * 0.8) + ph[2] + 1.2 * np.sin(u * f * 0.7 + ph[3]))
    rough = np.clip(rough + 0.07 * low + 0.28 * scuff, 0.2, 0.9)
    base *= (1 + 0.025 * low)[..., None]
    height -= 0.18 * scuff
    gy, gx = np.gradient(height)
    nrm = np.dstack([-gx * 0.9, gy * 0.9, np.ones_like(gx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    out = {}
    for name, a, data in (("color", np.where(base <= 0.0031308, base * 12.92, 1.055 * np.clip(base, 1e-6, 1) ** (1 / 2.4) - 0.055), False), ("rough", np.dstack([rough] * 3), True), ("normal", nrm * 0.5 + 0.5, True)):
        img = bpy.data.images.new(f"track_{name}", w, h, alpha=False, is_data=data)
        px = np.ones((h, w, 4), np.float32)
        px[..., :3] = np.clip(a, 0, 1)
        img.pixels.foreach_set(px.ravel())
        img.filepath_raw = os.path.join(WORK, f"track_{name}.png")
        img.file_format = "PNG"
        img.save()
        out[name] = img
    return out


def material(surf):
    m = bpy.data.materials.new(surf)
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    folder = SURF[surf][0]
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Color"
    b.inputs["Roughness"].default_value = ROUGH.get(surf, 0.6)
    b.inputs["Metallic"].default_value = 1.0 if surf == "metal" else 0.0
    files = {k: os.path.join(TEX, folder, f"{k}.jpg") for k in ("color", "rough", "normal")} if folder else {}
    made = track_picture() if surf == "track" else {}

    def photo(k):
        if k not in made and not os.path.exists(files.get(k, "")):
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = made[k] if k in made else bpy.data.images.load(files[k], check_existing=True)
        if k != "color":
            t.image.colorspace_settings.name = "Non-Color"
        u = nt.nodes.new("ShaderNodeUVMap")
        u.uv_map = "UVMap"
        nt.links.new(u.outputs[0], t.inputs[0])
        return t.outputs["Color"]

    c = photo("color")
    if surf == "track_side":
        b.inputs["Base Color"].default_value = (*lin("#ff5a06"), 1)
    elif c is None:
        nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    else:
        src = c
        if surf in ("wall", "linen", "curtain", "cotton", "rug"):  # photographed weave, our own colour: the photo is turned grey about its own middle
            px = np.array(bpy.data.images.load(files["color"], check_existing=True).pixels[:], np.float32).reshape(-1, 4)
            g = float(np.mean(px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)))
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            dv = nt.nodes.new("ShaderNodeMath")
            dv.operation = "DIVIDE"
            dv.inputs[1].default_value = max(0.02, g ** 2.2)
            nt.links.new(c, bw.inputs[0])
            nt.links.new(bw.outputs[0], dv.inputs[0])
            src = dv.outputs[0]
            m["grey"] = g
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1
        nt.links.new(src, mul.inputs[6])
        nt.links.new(col.outputs["Color"], mul.inputs[7])
        nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    r = photo("rough")
    if r:
        nt.links.new(r, b.inputs["Roughness"])
    k = photo("normal")
    if k:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "UVMap"
        nt.links.new(k, nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def join():
    """One object per surface. Photo coordinates come from where each face is in the room and which way it looks."""
    out = {}
    for surf, obs in parts.items():
        if not obs:
            continue
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in obs:
            if "UVMap" not in o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
            if "light" not in o.data.uv_layers:
                o.data.uv_layers.new(name="light")
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = surf
        if not surf.startswith("track"):
            size, me = SURF[surf][1], ob.data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            uv = np.empty((len(me.loops), 2), np.float32)
            for p in me.polygons:
                a = [abs(v) for v in p.normal]
                k = a.index(max(a))
                ax = ((1, 2), (0, 2), (0, 1))[k]
                for li in p.loop_indices:
                    q = co[me.loops[li].vertex_index]
                    uv[li] = (q[ax[0]] / size, q[ax[1]] / size)
            me.uv_layers["UVMap"].uv.foreach_set("vector", uv.ravel())
        ob.data.materials.clear()
        ob.data.materials.append(material(surf))
        out[surf] = ob
    return out


def light_uv(obs):
    """Lays every surface out flat on one light map, sized by real area times its weight."""
    for surf, ob in obs.items():
        me = ob.data
        me.uv_layers.active = me.uv_layers["light"]
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        if not surf.startswith("track"):
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers["light"].uv.foreach_get("vector", uv)
        uv = uv.reshape(-1, 2)
        flat = real = 0.0
        for p in me.polygons:
            q = uv[list(p.loop_indices)]
            x, y = q[:, 0], q[:, 1]
            flat += abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2
            real += p.area
        uv *= math.sqrt(real / max(flat, 1e-9)) * SURF[surf][2] / 100
        me.uv_layers["light"].uv.foreach_set("vector", uv.ravel())
        print(f"  {surf:10s} {len(me.polygons):7d} faces, area {real:9.0f}")
    for ob in obs.values():
        ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0009, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    # the packer can run a little past the edge, so bring the whole sheet back to just inside 0..1
    sheets = {}
    for k, ob in obs.items():
        uv = np.empty(len(ob.data.loops) * 2, np.float32)
        ob.data.uv_layers["light"].uv.foreach_get("vector", uv)
        sheets[k] = uv
    lo, hi = min(v.min() for v in sheets.values()), max(v.max() for v in sheets.values())
    print(f"packed sheet ran from {lo:.4f} to {hi:.4f}")
    for k, uv in sheets.items():
        obs[k].data.uv_layers["light"].uv.foreach_set("vector", 0.0008 + (uv - lo) / (hi - lo) * 0.9984)
    used = 0.0
    for ob in obs.values():
        uv = np.empty(len(ob.data.loops) * 2, np.float32)
        ob.data.uv_layers["light"].uv.foreach_get("vector", uv)
        uv = uv.reshape(-1, 2)
        assert uv.min() > -0.001 and uv.max() < 1.001, (ob.name, uv.min(), uv.max())
        for p in ob.data.polygons:
            q = uv[list(p.loop_indices)]
            used += abs(float(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1)))) / 2
    print(f"light map in use: {used:.0%}")


def lights():
    """Sun through the windows, and a patch of sky in each window."""
    sc = bpy.context.scene
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle, d.color = 11.0, math.radians(0.9), lin("#ffe2b8")
    s = bpy.data.objects.new("sun", d)
    s.rotation_euler = P(*SUN).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(s)
    for k, (x0, x1, y0, y1) in enumerate(WINDOWS):
        a = bpy.data.lights.new(f"sky{k}", "AREA")
        a.shape, a.size, a.size_y = "RECTANGLE", x1 - x0, y1 - y0
        a.color = lin("#cfe2ff")
        a.energy = 8.0 * math.pi * a.size * a.size_y
        o = bpy.data.objects.new(f"sky{k}", a)
        o.location = P((x0 + x1) / 2, (y0 + y1) / 2, Z0 - 9)
        o.rotation_euler = P(0, -0.12, 1).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        sc.collection.objects.link(o)
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*lin("#bcd8ff"), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 4.0
    sc.world = w


def cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        pr.compute_device_type = kind
        pr.get_devices()
        for dev in pr.devices:
            dev.use = dev.type == kind
        if any(dev.use for dev in pr.devices):
            sc.cycles.device = "GPU"
            break
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = samples, True, True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 8, 6
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 6.0
    print("cycles on", sc.cycles.device)


VIEWS = {  # place on the track, or a point and a target
    "start": ("start", -16), "jump": ("gapStart", -18), "loop": ("loopBoost", -6), "shark": ("shark", -24), "cross": ("crossA", -22), "cat": ("cat", -24),
    "wide": ((140, 92, 108), (-30, 12, -20)),
}


def views():
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end, cam.data.sensor_fit = 900, "VERTICAL"
    cam.data.angle = math.radians(60)
    sc.render.resolution_x, sc.render.resolution_y = 1120, 630
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = 1.15
    sc.render.image_settings.file_format = "JPEG"
    n, st = len(TR["P"]), TR["step"]
    for name, v in VIEWS.items():
        if isinstance(v[0], str):
            i = int((TR["tags"][v[0]] + v[1]) / st) % n
            j = (i + int(20 / st)) % n
            eye = Vector(TR["P"][i]) + Vector(TR["U"][i]) * 4.3
            aim = Vector(TR["P"][j]) + Vector(TR["U"][j])
        else:
            eye, aim = Vector(v[0]), Vector(v[1])
        cam.location = P(*eye)
        cam.rotation_euler = (P(*aim) - P(*eye)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(CHECKS, f"room-{name}.jpg")
        bpy.ops.render.render(write_still=True)
        print("picture", name)


bpy.ops.wm.read_factory_settings(use_empty=True)
for make in (shell, desk, bookcase, bed, toys, track):
    make()
obs = join()
light_uv(obs)
lights()
cycles(96)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "room.blend"))
print("triangles", sum(len(p.vertices) - 2 for o in obs.values() for p in o.data.polygons))
if "--views" in ARGS:
    views()
