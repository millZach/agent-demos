"""What is seen through the window in one look: roofs, trees and a sky, from a third floor.

run: blender -b --factory-startup --python blender/park_view.py -- A [--quick]
Writes work/park_<look>_view.npy: linear light on the curved screen that park_build.py put outside the window (VIEW: degrees across, and up).
"""
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json  # noqa: E402

import lib  # noqa: E402
from park_lights import LIGHTS, VIEWS, sky_light  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
KEY, QUICK = next(a for a in ARGS if not a.startswith("--")), "--quick" in ARGS
V = VIEWS[KEY]
plan = json.load(open(os.path.join(lib.WORK, "park_charts.json")))["view"]
lib.reset_scene()
scene = bpy.context.scene
rng = np.random.default_rng(21)
EYE = 8.2  # metres above the street
t0 = time.time()


def srgb(c):
    c = c.lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]


def mat(name, colour, rough=0.8, glow=0.0, noise=0.0, scale=1.0, leaf=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = glow
    if noise:
        t, r, g = (nt.nodes.new(f"ShaderNode{k}") for k in ("TexNoise", "ValToRGB", "TexCoord"))
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = scale, 6
        r.color_ramp.elements[0].color = (*[c * (1 - noise) for c in colour], 1)
        r.color_ramp.elements[1].color = (*[min(1, c * (1 + noise * 0.6)) for c in colour], 1)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
        nt.links.new(g.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    if leaf:
        b.inputs["Transmission Weight"].default_value = 0.0
        tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
        tr.inputs["Color"].default_value = (*[min(1, c * 1.9) for c in colour], 1)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = 0.45
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


walls = [mat(f"wall{k}", srgb(c), 0.9, noise=0.18, scale=0.6) for k, c in enumerate(V["walls"])]
roofs = [mat(f"roof{k}", srgb(c), 0.75, noise=0.35, scale=2.2) for k, c in enumerate(V["roofs"])]
trim, pane = mat("trim", srgb("#e9e4d8"), 0.6), mat("pane", (0.03, 0.04, 0.05), 0.08)
lit = [mat(f"lit{k}", srgb(c), 0.5, glow=V["glow"] * g) for k, (c, g) in enumerate((("#ffb866", 1.0), ("#ffd9a0", 1.5), ("#ff9a4a", 0.7), ("#bcd4ff", 0.8)))]
brick = mat("brick", srgb("#7d4a36"), 0.9, noise=0.3, scale=3)
street = mat("street", srgb("#4c4a48"), 0.35 if KEY == "B" else 0.8, noise=0.25, scale=0.3)
bark = mat("bark", srgb("#4a3a2c"), 0.9)
leaves = [mat(f"leaf{k}", srgb(c), 0.5, leaf=True) for k, c in enumerate(V["leaves"])]
metal = mat("metal", srgb("#55585c"), 0.5)


class Build:
    """Boxes and roofs collected into one mesh."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, m, at):
        f = self.bm.faces.new([self.bm.verts.new(at @ Vector(p)) for p in pts])
        f.material_index = self.slot(m)

    def box(self, x0, x1, y0, y1, z0, z1, m, at, front=None):
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            self.face([c[i] for i in f], m, at)

    def done(self, name):
        me = bpy.data.meshes.new(name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        return ob


def house(at, w, d, floors, wall, roof, detail=True):
    """at: its front foot's middle, +y away from us. Front face towards -y."""
    b = Build()
    fh = 3.0
    h = floors * fh + 0.5
    b.box(-w / 2, w / 2, 0, d, 0, h, wall, at)
    flat = rng.random() < 0.25
    rise = 0.5 if flat else w * float(rng.uniform(0.26, 0.42))
    if flat:
        b.box(-w / 2 - 0.15, w / 2 + 0.15, -0.15, d, h, h + 0.45, trim, at)
    elif rng.random() < 0.5:  # gable to the street
        o = 0.35
        b.face([(-w / 2, 0, h), (w / 2, 0, h), (0, 0, h + rise)], wall, at)
        b.face([(-w / 2 - o, -o, h - 0.2), (0, -o, h + rise), (0, d, h + rise), (-w / 2 - o, d, h - 0.2)], roof, at)
        b.face([(w / 2 + o, -o, h - 0.2), (0, -o, h + rise), (0, d, h + rise), (w / 2 + o, d, h - 0.2)], roof, at)
    else:  # ridge along it
        o = 0.4
        b.face([(-w / 2 - 0.1, -o, h - 0.2), (w / 2 + 0.1, -o, h - 0.2), (w / 2 + 0.1, d / 2, h + rise), (-w / 2 - 0.1, d / 2, h + rise)], roof, at)
        b.face([(-w / 2 - 0.1, d, h - 0.2), (w / 2 + 0.1, d, h - 0.2), (w / 2 + 0.1, d / 2, h + rise), (-w / 2 - 0.1, d / 2, h + rise)], roof, at)
        for s in (-1, 1):
            b.face([(s * w / 2, 0, h), (s * w / 2, d, h), (s * w / 2, d / 2, h + rise)], wall, at)
        if detail and rng.random() < 0.7:  # a dormer
            x = float(rng.uniform(-w / 4, w / 4))
            b.box(x - 0.8, x + 0.8, 0.9, 3, h + 0.2, h + 1.7, wall, at)
            b.box(x - 1.0, x + 1.0, 0.7, 3, h + 1.7, h + 1.85, roof, at)
            b.box(x - 0.5, x + 0.5, 0.86, 0.95, h + 0.45, h + 1.5, lit[0] if rng.random() < V["lit"] * 1.4 else pane, at)
    n = max(2, int(w / 2.1))
    for f in range(floors):
        for k in range(n):
            x = (k + 0.5) / n * w - w / 2
            z = f * fh + 1.0
            on = rng.random() < V["lit"]
            b.box(x - 0.62, x + 0.62, -0.05, 0.05, z - 0.1, z + 1.65, trim, at)
            m = lit[int(rng.choice(4, p=[0.45, 0.3, 0.2, 0.05]))] if on else pane
            for s in (-1, 1):
                b.box(x + (0.03 if s > 0 else -0.52), x + (0.52 if s > 0 else -0.03), -0.075, 0.0, z, z + 1.55, m, at)
            if detail and rng.random() < 0.16:
                b.box(x - 0.95, x + 0.95, -0.8, 0, z - 0.25, z - 0.1, metal, at)
                for q in np.linspace(-0.93, 0.93, 11):
                    b.box(x + q - 0.015, x + q + 0.015, -0.8, -0.77, z - 0.1, z + 0.75, metal, at)
                b.box(x - 0.95, x + 0.95, -0.82, -0.76, z + 0.75, z + 0.80, metal, at)
    for _ in range(int(rng.integers(1, 3))):
        x, y = float(rng.uniform(-w / 3, w / 3)), float(rng.uniform(d * 0.3, d * 0.6))
        b.box(x - 0.35, x + 0.35, y - 0.3, y + 0.3, h, h + rise + 0.9, brick, at)
        for q in (-0.17, 0.17):
            b.box(x + q - 0.1, x + q + 0.1, y - 0.1, y + 0.1, h + rise + 0.9, h + rise + 1.25, roofs[0], at)
    if detail and rng.random() < 0.6:
        x = float(rng.uniform(-w / 3, w / 3))
        b.box(x - 0.02, x + 0.02, d * 0.5, d * 0.5 + 0.04, h + rise * 0.6, h + rise + 2.2, metal, at)
        for q in range(4):
            b.box(x - 0.5 + q * 0.06, x + 0.5 - q * 0.06, d * 0.5, d * 0.5 + 0.03, h + rise + 1.4 + q * 0.2, h + rise + 1.43 + q * 0.2, metal, at)
    return b.done("house")


def polar(az, r, z=0.0):
    """Degrees from straight out of the window, metres away; the street is EYE below."""
    a = math.radians(az)
    return Matrix.Translation((r * math.sin(a), r * math.cos(a), z - EYE)) @ Matrix.Rotation(-a, 4, "Z")


ob = Build()
ob.face([(-400, -20, -EYE), (400, -20, -EYE), (400, 400, -EYE), (-400, 400, -EYE)], street, Matrix())
ob.done("street")
# three rings of houses round the square below the window, the far ones denser and higher
for ring, (r, gap, floors, step) in enumerate(((24, 0.6, (2, 5), 1), (44, 0.4, (3, 6), 1), (70, 0.5, (4, 8), 1))):
    az = -97.0 + ring * 4
    while az < 95:
        w = float(rng.uniform(6.5, 11.5)) * (1 + 0.25 * ring)
        wide = math.degrees(w / r)
        rr = r * float(rng.uniform(0.96, 1.08))
        if ring == 0 and (abs(az + wide / 2 + 18) < 8 or abs(az + wide / 2 - 41) < 6):  # two streets open the view
            az += wide * 0.8
            continue
        house(polar(az + wide / 2, rr), w, float(rng.uniform(8, 12)), int(rng.integers(*floors)), walls[int(rng.integers(0, len(walls)))], roofs[int(rng.integers(0, len(roofs)))], detail=ring < 2)
        az += wide + gap * (0 if rng.random() < 0.6 else 3)
# the town behind: plain blocks, a few towers, a steeple, hills
far = Build()
for _ in range(150):
    az, r = float(rng.uniform(-88, 88)), float(rng.uniform(105, 260))
    tall = float(rng.uniform(12, 26)) * (2.4 if rng.random() < 0.14 else 1.0)
    w = float(rng.uniform(9, 22))
    at = polar(az, r)
    far.box(-w / 2, w / 2, 0, w, 0, tall, walls[int(rng.integers(0, len(walls)))], at)
    n, f = int(w / 2.6), int(tall / 3.1)
    for i in range(n):
        for j in range(f):
            m = lit[int(rng.integers(0, 4))] if rng.random() < V["lit"] * 1.2 else pane
            x, z = (i + 0.5) / n * w - w / 2, j * 3.1 + 1.0
            far.face([(x - 0.7, -0.05, z), (x + 0.7, -0.05, z), (x + 0.7, -0.05, z + 1.7), (x - 0.7, -0.05, z + 1.7)], m, at)
at = polar(57, 78)
far.box(-3, 3, 0, 6, 0, 26, walls[1], at)
for a, b in (((-3.3, -0.3), (3.3, -0.3)), ((3.3, -0.3), (3.3, 6.3)), ((3.3, 6.3), (-3.3, 6.3)), ((-3.3, 6.3), (-3.3, -0.3))):
    far.face([(*a, 26), (*b, 26), (0, 3, 41)], roofs[-1], at)
far.box(-1.3, 1.3, -0.1, 0, 19, 21.6, lit[1] if V["lit"] > 0.02 else trim, at)
at = polar(-63, 60)  # a water tower
far.box(-0.2, 0.2, 2.4, 2.8, 0, 20, metal, at)
far.box(-2.0, 2.0, 0.6, 4.6, 19, 23.5, roofs[1], at)
for sx, sy in ((-1.8, 0.8), (1.8, 0.8), (-1.8, 4.4), (1.8, 4.4)):
    far.box(sx - 0.12, sx + 0.12, sy - 0.12, sy + 0.12, 0, 19, metal, at)
far.done("town")
hill = mat("hill", srgb(V["hill"]), 1.0)
h = Build()
az = np.linspace(-100, 100, 90)
top = [12 + 16 * math.sin(a * 0.045 + 1) + 7 * math.sin(a * 0.13) + 2 * math.sin(a * 0.5) for a in az]
for a, b, ha, hb in zip(az[:-1], az[1:], top[:-1], top[1:]):
    pa, pb = math.radians(a), math.radians(b)
    h.face([(340 * math.sin(pa), 340 * math.cos(pa), -EYE), (340 * math.sin(pb), 340 * math.cos(pb), -EYE), (340 * math.sin(pb), 340 * math.cos(pb), hb), (340 * math.sin(pa), 340 * math.cos(pa), ha)], hill, Matrix())
h.done("hills")


# ---------------------------------------------------------------- trees, and a branch close to the glass
def leaf_cloud(name, centres, count, size, seed, aspect=0.55):
    """Leaves as bent quads, thrown into balls. centres: (x, y, z, radius)."""
    r = np.random.default_rng(seed)
    pick = r.choice(len(centres), count, p=np.array([c[3] ** 2 for c in centres]) / sum(c[3] ** 2 for c in centres))
    c = np.array(centres)[pick]
    d = r.normal(size=(count, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = c[:, :3] + d * (c[:, 3:] * r.uniform(0.55, 1.05, (count, 1)))
    a = r.normal(size=(count, 3)) + np.array([0, 0, -0.5])
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, d + r.normal(0, 0.6, (count, 3)))
    b /= np.maximum(1e-6, np.linalg.norm(b, axis=1, keepdims=True))
    s = size * r.uniform(0.6, 1.2, (count, 1))
    q = np.stack([p, p + a * s * 0.45 + b * s * aspect / 2, p + a * s, p + a * s * 0.45 - b * s * aspect / 2], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(q.tolist(), [], np.arange(count * 4).reshape(-1, 4).tolist())
    for m in leaves:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", r.integers(0, len(leaves), count).astype(np.int32))
    me.update()
    return me


kinds = []
for k in range(3):
    r = np.random.default_rng(40 + k)
    balls = [(0, 0, 4.6, 1.9)] + [(float(r.normal(0, 1.3)), float(r.normal(0, 1.3)), float(r.uniform(3.2, 6.4)), float(r.uniform(0.9, 1.6))) for _ in range(9)]
    kinds.append(leaf_cloud(f"tree{k}", balls, 5000 if QUICK else 15000, 0.26, k))
for az, r, s in ((-74, 15, 1.05), (-58, 19, 1.2), (-40, 17, 0.9), (-29, 20, 1.1), (8, 18, 1.0), (30, 19, 1.15), (47, 20, 1.0), (61, 16, 1.15), (72, 18, 1.25), (82, 14, 1.1), (-84, 12, 1.1), (19, 38, 1.3), (-14, 36, 1.4)):
    ob = bpy.data.objects.new("tree", kinds[int(rng.integers(0, 3))])
    scene.collection.objects.link(ob)
    ob.matrix_world = polar(az, r) @ Matrix.Rotation(float(rng.uniform(0, 6.28)), 4, "Z") @ Matrix.Scale(s * 1.15, 4)
    bpy.ops.mesh.primitive_cone_add(radius1=0.22 * s, radius2=0.10 * s, depth=4.4 * s, location=(polar(az, r) @ Matrix.Translation((0, 0, 2.2 * s))).translation)
    bpy.context.active_object.data.materials.append(bark)
for side, (az0, r0, up) in enumerate(((66, 4.4, 1.35), (-70, 4.8, 1.5))):  # boughs that hang into the picture from both sides
    way = 1 if az0 > 0 else -1
    balls = []
    for k in range(11):
        t = k / 10
        m = polar(az0 + way * (14 - 24 * t), r0 * (1 - 0.1 * t))
        balls.append((*m.translation[:2], up - 0.75 * t * t + 0.16 * math.sin(k * 2.1), 0.34 - 0.14 * t))
    ob = bpy.data.objects.new("bough", leaf_cloud(f"bough{side}", balls, 620 if side == 0 else 520, 0.17, 70 + side, 0.5))
    scene.collection.objects.link(ob)
    for a, b in zip(balls[:-1], balls[1:]):
        pa, pb = Vector(a[:3]), Vector(b[:3])
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=(pb - pa).length, location=(pa + pb) / 2)
        o = bpy.context.active_object
        o.rotation_euler = (pb - pa).to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(bark)

# ---------------------------------------------------------------- the light outside
if V["lamps"]:
    glow = mat("street_lamp", srgb("#ffb060"), glow=V["lamps"])
    for az, r in ((-66, 13), (-35, 14), (-18, 30), (4, 13), (27, 14), (41, 27), (54, 13), (70, 12), (80, 17), (-80, 18), (-50, 33)):
        m = polar(az, r)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, segments=16, ring_count=8, location=(m @ Matrix.Translation((0, 0, 4.6))).translation)
        bpy.context.active_object.data.materials.append(glow)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=4.5, location=(m @ Matrix.Translation((0, 0, 2.25))).translation)
        bpy.context.active_object.data.materials.append(metal)
        data = bpy.data.lights.new("lamp", "POINT")
        data.energy, data.color, data.shadow_soft_size = V["lamps"] * 3.2, srgb("#ffa850"), 0.2
        o = bpy.data.objects.new("lamp", data)
        o.location = (m @ Matrix.Translation((0, -0.5, 4.3))).translation
        scene.collection.objects.link(o)
if V["sun"]:
    data = bpy.data.lights.new("sun", "SUN")
    data.energy, data.color, data.angle = V["sun"] * math.pi, srgb(V["sun_colour"]), 0.01
    o = bpy.data.objects.new("sun", data)
    s = V["sun_at"]  # towards the sun: x, up, z of the game
    o.rotation_euler = Vector((s[0], -s[2], s[1])).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(o)

h_, w_ = 1024, 2048
u, v = np.meshgrid((np.arange(w_) + 0.5) / w_, (np.arange(h_) + 0.5) / h_)
th, el = -(u - 0.5) * 2 * math.pi, (0.5 - v) * math.pi
img = bpy.data.images.new("sky", w_, h_, alpha=False, float_buffer=True, is_data=True)
px = np.ones((h_, w_, 4), np.float32)
px[:, :, :3] = sky_light(KEY, np.degrees(np.arctan2(np.cos(th) * np.cos(el), np.sin(th) * np.cos(el))), np.degrees(el))[::-1]
img.pixels.foreach_set(px.ravel())
img.update()
world = bpy.data.worlds.new("world")
world.use_nodes = True
nt = world.node_tree
tex = nt.nodes.new("ShaderNodeTexEnvironment")
tex.image = img
nt.links.new(tex.outputs["Color"], nt.nodes["Background"].inputs["Color"])
scene.world = world

# ---------------------------------------------------------------- air between here and there, added after the render from the depth
lib.use_gpu_cycles(scene, samples=40 if QUICK else 220)
scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 6, 3
scene.cycles.sample_clamp_indirect = 3.0
scene.view_settings.view_transform = "Standard"
cam = bpy.data.cameras.new("cam")
cam.type = "PANO"
cam.panorama_type = "CENTRAL_CYLINDRICAL"
a0, a1 = (math.radians(x) for x in plan["az"])
cam.central_cylindrical_range_u_min, cam.central_cylindrical_range_u_max = a0, a1
cam.central_cylindrical_range_v_min, cam.central_cylindrical_range_v_max = (math.tan(math.radians(x)) for x in plan["el"])
cam.central_cylindrical_radius = 1.0
cam.clip_start, cam.clip_end = 0.05, 2000
o = bpy.data.objects.new("cam", cam)
o.rotation_euler = (math.pi / 2, 0, 0)
scene.collection.objects.link(o)
scene.camera = o
tall = math.tan(math.radians(plan["el"][1])) - math.tan(math.radians(plan["el"][0]))
W = 1280 if QUICK else 2560
H = int(round(W * tall / (a1 - a0) / 4)) * 4
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W, H, 100
s = scene.render.image_settings
s.file_format = "OPEN_EXR"
s.color_depth = "32"


def shoot(path):
    s.file_format = "OPEN_EXR"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    got = np.empty(W * H * im.channels, np.float32)
    im.pixels.foreach_get(got)
    bpy.data.images.remove(im)
    os.remove(path)
    return got.reshape(H, W, -1)[::-1, :, :3]


out = os.path.join(lib.WORK, f"park_{KEY}_view")
pic = shoot(out + ".exr")
# distance once more, as a picture: everything glows with how far away it is
if V["haze"]:
    far_m = bpy.data.materials.new("far")
    far_m.use_nodes = True
    nt = far_m.node_tree
    nt.nodes.clear()
    em, geo, ln, dv, po = (nt.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeOutputMaterial"))
    ln.operation = "LENGTH"
    dv.operation, dv.inputs[1].default_value = "DIVIDE", 400.0
    nt.links.new(geo.outputs["Position"], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], dv.inputs[0])
    nt.links.new(dv.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], po.inputs["Surface"])
    scene.view_layers[0].material_override = far_m
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    for l in [q for q in scene.objects if q.type == "LIGHT"]:
        l.hide_render = True
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 16, False, 0
    d = shoot(out + "_d.exr")[:, :, 0] * 400
    az = np.degrees(np.linspace(a0, a1, W))[None] * np.ones((H, 1))
    air = sky_light(KEY, az, np.full((H, W), 2.5))
    k = np.where(d > 0.5, 1 - np.exp(-d / V["haze"]), 0)[..., None].astype(np.float32)
    pic = pic * (1 - k) + air * k * V["haze_light"]
np.save(out + ".npy", pic.astype(np.float16))
print("VIEW_DONE", KEY, W, H, f"{time.time() - t0:.0f} s", "mean", pic.mean((0, 1)), "p99.9", np.percentile(pic.max(2), 99.9))
