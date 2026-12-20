"""Build the fingerboard: deck, two trucks, four wheels, hardware. Exports game/assets/board.glb.

Blender space: nose +Y, up +Z, wheels touch z = 0, origin under the deck centre.
All sizes in metres, taken from a real 96 mm fingerboard.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

L, W, T = 0.096, 0.029, 0.0018  # deck length, width, thickness
WHEEL_R, WHEEL_W = 0.00375, 0.0046
DECK_BOTTOM = 0.0098  # height of the deck underside at the trucks
DECK_TOP = DECK_BOTTOM + T
TRUCK_Y = 0.0246  # truck centres
KICK_Y0, KICK_R, KICK_ANG = 0.0300, 0.012, math.radians(22.0)
END_R, END_N = 0.0165, 2.25  # rounded nose and tail
CONCAVE = 0.0008
WHEEL_X = 0.0118
AXLE_DY = 0.0012  # axle sits a little outboard of the baseplate centre

scene = lib.reset_scene()
MATS = {}


def mat(name, color, rough=0.5, metal=0.0):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        MATS[name] = m
    return MATS[name]


mat("grip", (0.02, 0.02, 0.02), 0.95)
mat("deck_bottom", (0.75, 0.56, 0.35), 0.45)
mat("ply", (0.80, 0.63, 0.42), 0.6)
mat("truck_metal", (0.78, 0.78, 0.80), 0.32, 1.0)
mat("steel", (0.55, 0.55, 0.57), 0.28, 1.0)
mat("bushing", (0.70, 0.08, 0.06), 0.55)
mat("wheel", (0.92, 0.90, 0.84), 0.38)
mat("bearing", (0.12, 0.12, 0.13), 0.35, 1.0)
mat("screw_slot", (0.01, 0.01, 0.01), 0.8)


def half_width(y):
    a = abs(y)
    ye = L / 2 - END_R
    if a <= ye:
        return W / 2
    q = min(1.0, (a - ye) / END_R)
    return (W / 2) * max(0.0, 1 - q**END_N) ** (1 / END_N)


def kick_rise(y):
    d = max(0.0, abs(y) - KICK_Y0)
    s = math.tan(KICK_ANG)
    d1 = KICK_R * s
    return d * d / (2 * KICK_R) if d < d1 else d1 * d1 / (2 * KICK_R) + (d - d1) * s


def top_z(x, y):
    """Height of the deck's top surface above DECK_TOP."""
    hw = max(half_width(y), 1e-5)
    xn = max(-1.0, min(1.0, x / (W / 2)))
    fade = 1.0 - 0.55 * min(1.0, max(0.0, abs(y) - KICK_Y0) / 0.018)
    return kick_rise(y) + CONCAVE * fade * xn * xn * (hw / (W / 2))


def new_object(name, bm, materials, parent=None, origin=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in materials:
        me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if origin != (0, 0, 0):
        me.transform(Matrix.Translation(-Vector(origin)))
        ob.location = origin
    if parent:
        ob.parent = parent
    return ob


def align(p0, p1):
    """Matrix placing a Z-aligned primitive of unit depth between p0 and p1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation((p0 + p1) / 2) @ rot, d.length


def cyl(bm, p0, p1, r0, r1=None, segs=24, mat_i=0):
    m, depth = align(p0, p1)
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r0 if r1 is None else r1,
        depth=depth, matrix=m,
    )
    faces = {f for v in res["verts"] for f in v.link_faces}
    for f in faces:
        f.material_index = mat_i
        f.smooth = len(f.verts) == 4 and segs > 8


def box(bm, centre, size, mat_i=0, rot=None):
    m = Matrix.Translation(centre) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat_i


board = bpy.data.objects.new("board", None)
scene.collection.objects.link(board)

# --- deck ------------------------------------------------------------------
NX, NY = 18, 132
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
rows = []
for j in range(NY + 1):
    s = -1 + 2 * j / NY
    y = (L / 2) * math.copysign(1 - (1 - abs(s)) ** 1.5, s) * 0.9997
    hw = half_width(y)
    row = []
    for i in range(NX + 1):
        x = (-1 + 2 * i / NX) * hw
        row.append(bm.verts.new((x, y, DECK_TOP + top_z(x, y))))
    rows.append(row)
for j in range(NY):
    for i in range(NX):
        f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        f.smooth = True
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / W + 0.5, lp.vert.co.y / L + 0.5)
bm.normal_update()
deck = new_object("deck", bm, ["grip", "deck_bottom", "ply"], board)
sol = deck.modifiers.new("solid", "SOLIDIFY")
sol.thickness = T
sol.offset = -1.0
sol.use_even_offset = True
sol.material_offset = 1
sol.material_offset_rim = 2
bev = deck.modifiers.new("bevel", "BEVEL")
bev.width = 0.00042
bev.segments = 3
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(50)
lib.activate(deck)
bpy.ops.object.modifier_apply(modifier="solid")
bpy.ops.object.modifier_apply(modifier="bevel")

# rim: its own material and a UV that runs 0..1 through the thickness (for the ply stripes)
me = deck.data
uvl = me.uv_layers["UVMap"].data
for p in me.polygons:
    p.use_smooth = True
    if abs(p.normal.z) < 0.8:
        p.material_index = 2
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            v = 1.0 + (co.z - (DECK_TOP + top_z(co.x, co.y))) / T
            u = (math.atan2(co.y, co.x * 3.0) / (2 * math.pi) + 0.5) * 6.0
            uvl[li].uv = (u, max(0.0, min(1.0, v)))
    elif p.normal.z > 0:
        p.material_index = 0
    else:
        p.material_index = 1

# --- hardware on the deck: eight screws ------------------------------------
bm = bmesh.new()
screw_pos = []
for ty in (TRUCK_Y, -TRUCK_Y):
    for sx in (-0.0026, 0.0026):
        for sy in (-0.0033, 0.0033):
            x, y = sx, ty + sy
            z = DECK_TOP + top_z(x, y)
            screw_pos.append((x, y))
            cyl(bm, (x, y, z - 0.0002), (x, y, z + 0.00012), 0.00092, 0.00088, 20, 0)
            ang = (x * 7919 + y * 104729) % math.pi  # each screw stops at its own angle
            for k in (0, 1):
                box(bm, (x, y, z + 0.00012), (0.00125, 0.00022, 0.00006), 1, Matrix.Rotation(ang + k * math.pi / 2, 4, "Z"))
            # nut under the baseplate
            zb = DECK_BOTTOM - 0.0011
            cyl(bm, (x, y, zb - 0.0009), (x, y, zb), 0.00105, None, 6, 0)
            cyl(bm, (x, y, zb - 0.00125), (x, y, zb - 0.0009), 0.00042, None, 10, 0)
new_object("hardware", bm, ["steel", "screw_slot"], board)

# --- trucks ----------------------------------------------------------------


def build_truck(name, y0, out):
    """out = +1 when the pivot points to +Y (front truck), -1 for the rear."""
    def P(x, y, z):
        return (x, y0 + out * y, DECK_BOTTOM + z)

    bm = bmesh.new()
    # baseplate with a pivot cup housing and a kingpin boss
    box(bm, P(0, 0, -0.00055), (0.0092, 0.0128, 0.0011), 0)
    cyl(bm, P(0, 0.0044, -0.0011), P(0, 0.0048, -0.0027), 0.0019, 0.0015, 20, 0)
    cyl(bm, P(0, -0.0024, -0.0011), P(0, -0.0029, -0.0021), 0.0021, 0.0018, 20, 0)
    for sx in (-1, 1):  # side ribs
        box(bm, P(sx * 0.0036, 0.0008, -0.0014), (0.0009, 0.0086, 0.0009), 0)
    base = new_object(f"{name}_base", bm, ["truck_metal"], board)

    bm = bmesh.new()
    k0, k1 = Vector(P(0, -0.0027, -0.0020)), Vector(P(0, -0.0046, -0.0066))
    kd = (k1 - k0).normalized()
    axle = Vector(P(0, AXLE_DY, -(DECK_BOTTOM - WHEEL_R)))
    seat = k0 + kd * 0.0024
    # hanger: seat ring around the kingpin, body down to the axle housing, pivot arm up to the cup
    cyl(bm, seat - kd * 0.00055, seat + kd * 0.00055, 0.0023, None, 24, 0)
    cyl(bm, seat, axle, 0.0020, 0.0017, 20, 0)
    cyl(bm, axle + Vector((0, out * 0.0002, 0.0004)), Vector(P(0, 0.0046, -0.0024)), 0.0015, 0.0008, 16, 0)
    for sx in (-1, 1):
        cyl(bm, axle, axle + Vector((sx * 0.0088, 0, 0)), 0.00185, 0.0012, 20, 0)
        # axle, washer and nut
        cyl(bm, axle + Vector((sx * 0.0086, 0, 0)), axle + Vector((sx * 0.0153, 0, 0)), 0.00056, None, 12, 1)
        cyl(bm, axle + Vector((sx * 0.0142, 0, 0)), axle + Vector((sx * 0.01505, 0, 0)), 0.00125, None, 6, 1)
    # kingpin, bushings, nut
    cyl(bm, k0 - kd * 0.0006, k1 + kd * 0.0006, 0.00062, None, 12, 1)
    cyl(bm, k0 + kd * 0.0001, seat - kd * 0.00058, 0.00195, 0.0021, 20, 2)
    cyl(bm, seat + kd * 0.00058, k1 - kd * 0.0011, 0.0020, 0.0016, 20, 2)
    cyl(bm, k1 - kd * 0.0011, k1 - kd * 0.0009, 0.0019, None, 20, 1)
    cyl(bm, k1 - kd * 0.0009, k1, 0.0014, None, 6, 1)
    hanger = new_object(f"{name}_hanger", bm, ["truck_metal", "steel", "bushing"], board, tuple(axle))
    return axle


def build_wheel(name, centre, side):
    """Lathed wheel around the X axis. side = +1 outer face points to +X."""
    w, r = WHEEL_W, WHEEL_R
    prof = [  # (x along axle, radius, material of the band that starts here)
        (-w / 2 + 0.0006, 0.00062, 1), (-w / 2 + 0.0006, 0.00185, 0), (-w / 2 + 0.00015, 0.0021, 0),
        (-w / 2, 0.0023, 0), (-w / 2, r - 0.0010, 0), (-w / 2 + 0.00012, r - 0.00055, 0),
        (-w / 2 + 0.00045, r - 0.00018, 0), (-w / 2 + 0.0010, r, 0), (w / 2 - 0.0010, r, 0),
        (w / 2 - 0.00045, r - 0.00018, 0), (w / 2 - 0.00012, r - 0.00055, 0), (w / 2, r - 0.0010, 0),
        (w / 2, 0.0023, 0), (w / 2 - 0.00015, 0.0021, 0), (w / 2 - 0.0006, 0.00185, 1), (w / 2 - 0.0006, 0.00062, 0),
    ]
    segs = 40
    bm = bmesh.new()
    rings = []
    for x, rad, _ in prof:
        rings.append([
            bm.verts.new((x * side, rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs)))
            for k in range(segs)
        ])
    for a in range(len(prof) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            quad = (rings[a][k], rings[a][k2], rings[a + 1][k2], rings[a + 1][k])
            f = bm.faces.new(quad if side > 0 else quad[::-1])
            f.material_index = prof[a][2]
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_object(name, bm, ["wheel", "bearing"], board)  # mesh is already centred on its axle
    ob.location = centre
    return ob


axles = {}
for name, y0, out in (("truck_f", TRUCK_Y, 1), ("truck_r", -TRUCK_Y, -1)):
    axle = build_truck(name, y0, out)
    axles[name] = [round(c, 5) for c in axle]
    for sx, tag in ((-1, "l"), (1, "r")):
        build_wheel(f"wheel_{name[-1]}{tag}", axle + Vector((sx * WHEEL_X, 0, 0)), sx)

# --- numbers the game needs --------------------------------------------------
info = {
    "length": L, "width": W, "thickness": T, "deckTop": DECK_TOP, "deckBottom": DECK_BOTTOM,
    "truckY": TRUCK_Y, "kickStart": KICK_Y0, "kickAngleDeg": 22.0, "kickRadius": KICK_R,
    "wheelRadius": WHEEL_R, "wheelX": WHEEL_X, "axles": axles, "concave": CONCAVE,
    "noseTipRise": round(kick_rise(L / 2), 5),
}
json.dump(info, open(os.path.join(lib.GAME_ASSETS, "board.json"), "w"), indent=1)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.WORK, "board.blend"))
for o in scene.objects:
    o.select_set(True)
out = os.path.join(lib.GAME_ASSETS, "board.glb")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
    export_tangents=True, export_materials="EXPORT", export_image_format="NONE", export_animations=False,
)
print("EXPORTED", out, os.path.getsize(out), "tris", sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"))

# --- check render: three views -----------------------------------------------
if "--render" in sys.argv:
    lib.set_world_color(scene, (0.55, 0.56, 0.6), 1.0)
    lib.use_gpu_cycles(scene, samples=48)
    views = [
        Matrix.Rotation(lib.deg(-55), 4, "X") @ Matrix.Rotation(lib.deg(40), 4, "Z"),
        Matrix.Rotation(lib.deg(-88), 4, "X") @ Matrix.Rotation(lib.deg(90), 4, "Z"),
        Matrix.Rotation(lib.deg(-125), 4, "X") @ Matrix.Rotation(lib.deg(-35), 4, "Z"),
    ]
    board.matrix_world = Matrix.Translation((-0.115, 0, 0)) @ views[0]
    for i, m in enumerate(views[1:], start=1):
        dup = {}
        for o in [board] + list(board.children):
            c = o.copy()
            scene.collection.objects.link(c)
            dup[o] = c
        for o, c in dup.items():
            if o.parent in dup:
                c.parent = dup[o.parent]
        dup[board].matrix_world = Matrix.Translation(((i - 1) * 0.115, 0, 0)) @ m
    lib.add_area_light(scene, (0.15, -0.2, 0.6), (0, 0, 0), 14, 0.5)
    lib.add_area_light(scene, (-0.3, 0.3, 0.3), (0, 0, 0), 5, 0.6)
    lib.add_camera(scene, (0, 0, 2.0), (0, 0, 0), ortho_scale=0.36)
    scene.camera.rotation_euler = (0, 0, 0)
    lib.render_still(scene, os.path.join(lib.CHECKS, "board_views.png"), 1700, 620)
