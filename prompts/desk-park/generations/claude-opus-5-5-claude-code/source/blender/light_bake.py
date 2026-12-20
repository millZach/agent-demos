"""Bakes the light of one look: everything except the direct light of the key lights, and the shadows of the keys apart from it.

run (after park_paint.py and park_view.py): blender -b --factory-startup --python blender/light_bake.py -- A [--quick] [--no-bake] [--no-pano]
then: python blender/light_pack.py A   (turns the raw pictures into what the game loads)

Writes work/park_<look>_light.npy (radiosity without surface colour, 1.0 is white paper in full light), work/park_<look>_key.npy (how much of
its key lamp each point sees past everything that stands still, 0..1), work/park_<look>_env.npy (the room as seen from the middle of the park,
for reflections and for lighting the hand), work/park_<look>_far.npy (the room without the park, for the background) and work/park_<look>_truth.npy,
a Cycles picture from the game camera to compare with.

The light map is the sum of: all the room's lights, direct and bounced, the bounces of the keys, and what each key throws onto the tops that
belong to the other one.
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json  # noqa: E402

import lib  # noqa: E402
from park_lights import LIGHTS, ROOM, VIEWS  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["A"]
KEY = next(a for a in ARGS if not a.startswith("--"))
QUICK = "--quick" in ARGS
L = LIGHTS[KEY]
plan = json.load(open(os.path.join(lib.WORK, "park_charts.json")))
geo = np.load(os.path.join(lib.WORK, "park_geo.npz"))
LW, LH = plan["light"]
KW, KH = (LW * 4 // 3, LH * 4 // 3) if not QUICK else (LW, LH)  # the shadows of the keys, a little finer
WALL_Z = plan["wall_z"]
lib.reset_scene()
scene = bpy.context.scene
OUT = os.environ.get("PARK_OUT", lib.GAME_ASSETS)
art = json.load(open(os.path.join(OUT, f"park_{KEY}.json")))
sys.path.insert(0, lib.ROOT)


def P(x, z, h=0.0):
    return Vector((x, -z, h))


def srgb(c):
    c = c.lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]


# ---------------------------------------------------------------- materials
GLOW = []  # (emission strength socket, value, "room") so lights can be switched for the two bakes


def material(name, colour=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, image=None, glow=0.0, glow_image=None, uv="atlas"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for img, slot in ((image, "Base Color"), (glow_image, "Emission Color")):
        if img:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            u = nt.nodes.new("ShaderNodeUVMap")
            u.uv_map = uv
            nt.links.new(u.outputs["UV"], t.inputs["Vector"])
            nt.links.new(t.outputs["Color"], b.inputs[slot])
    if glow:
        if not glow_image:
            b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1) if image is None else b.inputs["Base Color"].default_value
        b.inputs["Emission Strength"].default_value = glow
        GLOW.append((b.inputs["Emission Strength"], glow))
    return m


def picture(path):
    return bpy.data.images.load(os.path.join(lib.WORK, path))


def picture_from(name, rgb):
    """rgb: (h, w, 3) floats in linear light, row 0 at the top."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = rgb[::-1]
    img.pixels.foreach_set(px.ravel())
    img.update()
    return img


# ---------------------------------------------------------------- the park, as the game draws it
def load(name, mat, mask=None, layer="atlas"):
    pos, nor, uv0, uv1 = (geo[f"{name}_{k}"] for k in ("pos", "nor", "uv0", "uv1"))
    if mask is not None:
        pos, nor, uv0, uv1 = pos[mask], nor[mask], uv0[mask], uv1[mask]
    n = len(pos)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], 1).astype(np.float32).ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(n // 3)
    me.polygons.foreach_set("loop_start", np.arange(0, n, 3, dtype=np.int32))
    for nm, uv in (("atlas", uv0), ("light", uv1)):
        l = me.uv_layers.new(name=nm)
        l.uv.foreach_set("vector", np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype(np.float32).ravel())
    me.update()
    me.validate()
    me.shade_smooth()
    me.normals_split_custom_set(np.stack([nor[:, 0], -nor[:, 2], nor[:, 1]], 1).tolist())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


img_ramps, img_set = (picture(f"park_{KEY}_{n}.png") for n in ("ramps", "set"))
mean = lambda n: art["tops"][n]["mean"] if n != "desk" or not art.get("mat") else art["mat"]["mean"]  # noqa: E731
park = {
    "ramps": load("ramps", material("ramps", rough=0.45, image=img_ramps)),
    **{n: load(n, material(n, mean(n), 0.45)) for n in plan["tops"]},
    "scenery": load("scenery", material("scenery", rough=0.45, image=img_set)),
}
bulbs = load("bulbs", material("bulbs", srgb(L["bulb_colour"]), glow=L["bulbs"])) if L["bulbs"] else load("bulbs", material("bulbs", (0.8, 0.75, 0.62), 0.3))
lamp_bulb = load("lamp_bulb", material("lamp_bulb", (0.9, 0.85, 0.75), 0.4))
view_px = np.load(os.path.join(lib.WORK, f"park_{KEY}_view.npy")).astype(np.float32)
view = load("view", material("view", (0, 0, 0), glow=L["view"], glow_image=picture_from("view", np.minimum(view_px, 12.0))))
view.visible_diffuse = view.visible_shadow = False  # looked at and reflected; the lamp in the window does the lighting
things = [*park.values(), bulbs, lamp_bulb]


# ---------------------------------------------------------------- the room around it. Seen only as a blurred background and in reflections.
def block(name, x, z, h, mat, turn=0.0, see=True):
    """x, z, h: (from, to) pairs in game axes."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=P(sum(x) / 2, sum(z) / 2, sum(h) / 2))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (abs(x[1] - x[0]), abs(z[1] - z[0]), abs(h[1] - h[0]))
    ob.rotation_euler = (0, 0, math.radians(turn))
    ob.data.materials.append(mat)
    ob.visible_camera = see
    return ob


def soft_block(*a, r=0.06, **k):
    ob = block(*a, **k)
    lib.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = ob.modifiers.new("b", "BEVEL")
    m.width, m.segments = r, 4
    bpy.ops.object.shade_smooth()
    return ob


def ball(x, z, h, r, mat, squash=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=16, location=P(x, z, h))
    ob = bpy.context.active_object
    ob.scale = squash
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def pole(x, z, h0, h1, r, mat, r1=None):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r1 is None else r1, depth=h1 - h0, vertices=32, location=P(x, z, (h0 + h1) / 2))
    ob = bpy.context.active_object
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


(X0, X1), (Z0, Z1), (H0, H1) = ROOM["x"], ROOM["z"], ROOM["h"]
T = 0.1
WIN = {"z": (-0.30, 1.55), "h": (-0.66, 1.55)}  # tall doors to a balcony in the left wall
rng = np.random.default_rng(4)


def outside():
    """What the balcony doors on the left look at: the part of the same town that has no sun or moon in it, the other way round."""
    W, H = view_px.shape[1], view_px.shape[0]
    (a0, a1), (e0, e1) = plan["view"]["az"], plan["view"]["el"]
    u = lambda az: int((az - a0) / (a1 - a0) * W)  # noqa: E731
    v = lambda el: int((math.tan(math.radians(e1)) - math.tan(math.radians(el))) / (math.tan(math.radians(e1)) - math.tan(math.radians(e0))) * H)  # noqa: E731
    half = (2, 80) if VIEWS[KEY]["sun_at"][0] < 0 else (-80, -2)
    return np.minimum(view_px[v(30):v(-14), u(half[0]):u(half[1])][:, ::-1], 12.0) * L["view"]


def build_room():
    wall_c = srgb(L["walls"])
    wall = material("room_wall", wall_c, 0.9)
    white = material("white", (0.75, 0.74, 0.71), 0.6)
    boards = material("boards", srgb(L["floor"]), 0.45)
    dark = material("dark", (0.02, 0.02, 0.022), 0.5)
    wood = material("wood", srgb("#b08a5a"), 0.5)
    block("floor", (X0, X1), (Z0, Z1), (H0 - T, H0), boards)
    block("ceiling", (X0, X1), (Z0, Z1), (H1, H1 + T), white)
    (px0, px1), (ph0, ph1) = plan["window"]["x"], plan["window"]["h"]
    for x, h in (((X0, px0 - 0.03), (H0, H1)), ((px1 + 0.03, X1), (H0, H1)), ((px0 - 0.03, px1 + 0.03), (H0, ph0 - 0.03)), ((px0 - 0.03, px1 + 0.03), (ph1 + 0.03, H1))):
        block("wall_window", x, (Z0 - T, Z0), h, wall)
    block("wall_right", (X1, X1 + T), (Z0, Z1), (H0, H1), wall)
    block("wall_front", (X0, X1), (Z1, Z1 + T), (H0, H1), wall)
    (wz0, wz1), (wh0, wh1) = WIN["z"], WIN["h"]
    for z, h in (((Z0, wz0), (H0, H1)), ((wz1, Z1), (H0, H1)), ((wz0, wz1), (H0, wh0)), ((wz0, wz1), (wh1, H1))):
        block("wall_left", (X0 - T, X0), z, h, wall)
    for z in (wz0, (wz0 + wz1) / 2 - 0.02, wz1 - 0.04):
        block("frame", (X0 - 0.06, X0 - 0.02), (z, z + 0.04), (wh0, wh1), white)
    block("frame", (X0 - 0.06, X0 - 0.02), (wz0, wz1), (wh1 - 0.04, wh1), white)
    block("frame", (X0 - 0.06, X0 - 0.02), (wz0, wz1), (wh0, wh0 + 0.05), white)
    for k in range(9):  # railing of the balcony
        block("rail", (X0 - 0.55, X0 - 0.53), (wz0 - 0.2 + k * 0.28, wz0 - 0.185 + k * 0.28), (H0, 0.10), dark)
    block("rail", (X0 - 0.56, X0 - 0.52), (wz0 - 0.3, wz1 + 0.5), (0.09, 0.12), dark)
    curtain = material("curtain", srgb(L["curtain"]), 0.9)
    for z0, n in ((wz0 - 0.10, 5), (wz1 - 0.16, 6)):
        for k in range(n):
            pole(X0 + 0.07 + 0.018 * (k % 2), z0 + k * 0.052, H0 + 0.02, wh1 + 0.10, 0.034, curtain)

    # what the window looks at
    out = picture_from("outside", outside())
    view = material("outside", glow=1.0, glow_image=out, uv="UVMap")
    bpy.ops.mesh.primitive_plane_add(size=1, location=P(-5.2, 0.6, 0.25))
    ob = bpy.context.active_object
    ob.scale = (7.0, 3.9, 1)
    ob.rotation_euler = (math.radians(90), 0, math.radians(90))
    ob.data.materials.append(view)
    ob.visible_diffuse = False  # the lamps below do the lighting, this is only looked at and reflected

    # floor things: low, because the game camera looks down and sees the room from the knees to the desk
    rug = material("rug", srgb(L["rug"][0]), 0.95)
    rug2 = material("rug2", srgb(L["rug"][1]), 0.95)
    block("rug", (-1.9, 0.5), (0.95, 2.6), (H0, H0 + 0.012), rug)
    for k in range(6):
        block("rug_band", (-1.9 + 0.1, 0.5 - 0.1), (1.05 + k * 0.26, 1.13 + k * 0.26), (H0, H0 + 0.014), rug2)
    duvet, pillow = material("duvet", srgb(L["bed"][0]), 0.95), material("pillow", srgb(L["bed"][1]), 0.95)
    block("bed_frame", (1.85, 3.35), (1.15, 3.15), (H0, H0 + 0.26), wood)
    soft_block("mattress", (1.87, 3.33), (1.17, 3.13), (H0 + 0.24, H0 + 0.44), duvet, r=0.07)
    soft_block("throw", (1.83, 3.36), (1.35, 1.95), (H0 + 0.30, H0 + 0.47), material("throw", srgb(L["bed"][2]), 0.95), r=0.07)
    soft_block("pillow", (2.05, 2.55), (2.65, 3.05), (H0 + 0.44, H0 + 0.60), pillow, r=0.07)
    soft_block("pillow", (2.65, 3.15), (2.65, 3.05), (H0 + 0.44, H0 + 0.60), pillow, r=0.07)
    bean = material("bean", srgb(L["bean"]), 0.85)
    ball(-1.15, 2.35, H0 + 0.26, 0.42, bean, (1, 1, 0.72))
    ball(-1.15, 2.60, H0 + 0.46, 0.30, bean, (1, 0.7, 0.9))
    # open shelf on the right wall, full of colour
    shelf = material("shelf", (0.62, 0.60, 0.56), 0.6)
    for h in (H0 + 0.02, -0.40, -0.06, 0.28, 0.62):
        block("shelf", (X1 - 0.30, X1 - 0.01), (-0.40, 0.95), (h, h + 0.025), shelf)
    for z in (-0.42, 0.26, 0.95):
        block("shelf", (X1 - 0.30, X1 - 0.01), (z, z + 0.025), (H0, 0.66), shelf)
    shades = [material(f"book{k}", srgb(c), 0.6) for k, c in enumerate(L["books"])]
    for h in (H0 + 0.045, -0.375, -0.035, 0.305):
        z = -0.39
        while z < 0.90:
            w = float(rng.uniform(0.018, 0.05))
            if rng.random() < 0.10:
                z += float(rng.uniform(0.05, 0.14))
                continue
            if not 0.235 < z + w < 0.29:
                block("book", (X1 - 0.24, X1 - 0.05 - float(rng.uniform(0, 0.03))), (z, z + w - 0.002), (h, h + float(rng.uniform(0.17, 0.27))), shades[int(rng.integers(0, len(shades)))])
            z += w
    # boards leaning on the wall, a crate, shoes, a plant, a speaker
    for k, (x, c) in enumerate(((-0.30, 0), (-0.02, 2), (0.28, 4))):
        d = soft_block("board", (x - 0.10, x + 0.10), (Z1 - 0.20, Z1 - 0.18), (H0 + 0.02, H0 + 0.80), shades[c], r=0.009)
        d.rotation_euler = (math.radians(9), 0, 0)
        for hh in (0.16, 0.62):
            for s in (-0.085, 0.085):
                ball(x + s, Z1 - 0.27 + 0.10 * (hh - 0.4), H0 + hh, 0.027, white)
    block("crate", (0.62, 0.98), (2.75, 3.10), (H0, H0 + 0.30), material("crate", srgb(L["bean"]), 0.6))
    for dx in (0.0, 0.13):
        soft_block("shoe", (-0.62 + dx, -0.53 + dx), (1.55, 1.83), (H0 + 0.012, H0 + 0.09), dark if KEY != "A" else shades[1], r=0.03)
        block("sole", (-0.625 + dx, -0.525 + dx), (1.545, 1.835), (H0 + 0.012, H0 + 0.04), white)
    leaf = material("plant", srgb("#3f6b3a"), 0.5)
    pole(-1.95, 1.95, H0, H0 + 0.34, 0.17, material("planter", srgb(L["rug"][1]), 0.5), 0.20)
    for k in range(46):
        a, e, ln = rng.uniform(0, 6.28), rng.uniform(0.35, 1.45), rng.uniform(0.35, 0.95)
        b = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        c = P(-1.95, 1.95, H0 + 0.32) + b * ln
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, segments=10, ring_count=6, location=c)
        o = bpy.context.active_object
        o.scale = (1.0, 0.42, 0.10)
        o.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), a)
        o.data.materials.append(leaf)
    soft_block("amp", (-2.2, -1.72), (2.72, 3.1), (H0, H0 + 0.46), dark, r=0.02)
    block("amp_cloth", (-2.16, -1.76), (2.712, 2.72), (H0 + 0.05, H0 + 0.36), material("cloth", (0.16, 0.14, 0.11), 0.95))
    # prints on the far walls, from the same artwork
    cells, n = plan["cells"], plan["scenery"]
    art = material("art", rough=0.6, image=img_set, uv="UVMap")

    def print_at(cell, w, loc, rot):
        x, y, cw, chh = cells[cell]["rect"]
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
        o = bpy.context.active_object
        o.scale = (w, w * chh / cw, 1)
        o.rotation_euler = rot
        for li, (u, v) in enumerate(((0, 1), (1, 1), (1, 0), (0, 0))):
            o.data.uv_layers.active.data[li].uv = ((x + u * cw) / n, 1 - (y + v * chh) / n)
        o.data.materials.append(art)

    for cell, w, x, h in (("poster_7", 0.46, 1.35, 0.55), ("poster_0", 0.42, -0.75, 0.42), ("poster_6", 0.34, 2.1, 0.5), ("poster_4", 0.34, -1.3, 0.62)):
        print_at(cell, w, P(x, Z1 - 0.006, h), (math.radians(90), 0, math.radians(180)))
    for cell, w, z, h in (("poster_3", 0.60, 1.65, 0.45), ("poster_5", 0.44, 2.45, 0.40)):
        print_at(cell, w, P(X1 - 0.006, z, h), (math.radians(90), 0, math.radians(-90)))

    # small lights the room has of its own
    if L["hall"]:
        block("hall", (0.40, 0.46), (Z1 - 0.02, Z1 - 0.012), (H0, 1.25), material("hall", srgb("#ffb066"), glow=L["hall"]))
    if L["room_string"]:
        glow = material("string", srgb("#ffbe78"), glow=L["room_string"])
        for k in range(26):  # along the foot of the bed and up the shelf
            t = k / 25
            ball(1.83 + 0.02 * math.sin(k), 1.18 + 1.9 * t, H0 + 0.30 + 0.035 * math.sin(k * 1.9), 0.011, glow)
        for k in range(16):
            ball(X1 - 0.31, -0.38 + k * 0.085, -0.05 - 0.05 * abs(math.sin(k * 0.6)), 0.010, glow)
    if L["led"]:
        ball(-1.80, 2.70, H0 + 0.41, 0.010, material("led", srgb("#ff3a22"), glow=L["led"]))


build_room()


# ---------------------------------------------------------------- lamps
lamps = {"room": [], "key": []}


def area(where, target, w, h, colour, radiance, group="room"):
    """A glowing rectangle of a given radiance that the camera does not see."""
    data = bpy.data.lights.new("area", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = w, h
    data.energy = radiance * math.pi * w * h  # Lambertian: power = pi * area * radiance
    data.color = srgb(colour)
    ob = bpy.data.objects.new("area", data)
    scene.collection.objects.link(ob)
    ob.location = P(*where)
    lib.look_at(ob, P(*target))
    ob.visible_camera = False
    ob.visible_glossy = False
    lamps[group].append(ob)


def spot(k, group):
    data = bpy.data.lights.new("spot", "SPOT")
    data.energy = k["cd"] * 4 * math.pi
    data.color = srgb(k["colour"])
    data.spot_size, data.spot_blend = 2 * k["angle"], k["penumbra"]
    data.shadow_soft_size = k.get("size", 0.02)
    ob = bpy.data.objects.new("spot", data)
    scene.collection.objects.link(ob)
    ob.location = P(k["pos"][0], k["pos"][2], k["pos"][1])
    lib.look_at(ob, P(k["target"][0], k["target"][2], k["target"][1]))
    ob.visible_glossy = False
    lamps[group].append(ob)


for a in L["areas"]:
    area(**a)
for k in L["spots"]:
    spot(k, "room")
for k in L["keys"]:
    if k["cd"]:
        spot(k, "key")
lib.set_world_color(scene, (0.0, 0.0, 0.0), 0.0)


def switch(room, key, only=None):
    """only: the number of the one key lamp that stays on."""
    for s, v in GLOW:
        s.default_value = v if room else 0.0
    for o in lamps["room"]:
        o.hide_render = not room
    for i, o in enumerate(lamps["key"]):
        o.hide_render = not key or only is not None and i != only


lib.use_gpu_cycles(scene, samples=64)
scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 8, 5
scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
scene.cycles.sample_clamp_indirect = 4.0
scene.view_settings.view_transform = "Standard"
t0 = time.time()

# ---------------------------------------------------------------- the light map
def bake(w, h, passes, spp, what):
    """One bake of everything that stands still: (h, w, 3), row 0 at the top."""
    img = bpy.data.images.new("light", w, h, alpha=False, float_buffer=True, is_data=True)
    for ob in park.values():
        nt = ob.data.materials[0].node_tree
        t = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeTexImage")
        t.name, t.image = "bake", img
        for n in nt.nodes:
            n.select = False
        nt.nodes.active = t
        t.select = True
        ob.data.uv_layers.active = ob.data.uv_layers["light"]
    scene.cycles.samples = spp
    for ob in park.values():
        lib.activate(ob)
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes)
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    print("BAKED", what, w, h, spp, f"{time.time() - t0:.0f} s", flush=True)
    return px.reshape(h, w, 4)[::-1, :, :3]


def region(w, h):
    """1 where a point of the light map belongs to the table and the second lamp, 0 for the desk and the sill. A pixel round each piece is in too."""
    out = np.zeros((h, w), np.uint8)
    for n in park:
        tri = geo[f"{n}_uv1"].reshape(-1, 3, 2) * np.array([w, h]) - 0.5
        mid = geo[f"{n}_pos"].reshape(-1, 3, 3)[:, :, 0].mean(1) > plan["hop"]
        for t in tri[mid]:
            x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - 1, 0)
            x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 2, (w, h))
            y, x = np.ogrid[y0:y1, x0:x1]
            turn = np.sign((t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])) or 1
            inside = np.ones((y1 - y0, x1 - x0), bool)
            for i in range(3):
                (ax, ay), (bx, by) = t[i], t[(i + 1) % 3]
                long = max(1e-6, math.hypot(bx - ax, by - ay))
                inside &= ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) * turn / long > -1.3
            out[y0:y1, x0:x1] |= inside
    return out


if "--no-bake" not in ARGS:
    scene.render.bake.margin = 4
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = False
    scene.cycles.use_adaptive_sampling = False
    switch(True, False)
    total = bake(LW, LH, {"DIRECT", "INDIRECT"}, 96 if QUICK else 640, "room")
    if lamps["key"]:
        switch(False, True)
        total = total + bake(LW, LH, {"INDIRECT"}, 48 if QUICK else 300, "key bounces")
        seen = None
        two = len(lamps["key"]) > 1
        zone, fine = (region(LW, LH)[..., None], region(KW, KH)) if two else (0, 0)
        for i, o in enumerate(lamps["key"]):
            switch(False, True, i)
            lit = bake(KW, KH, {"DIRECT"}, 24 if QUICK else 96, f"key {i}")
            o.data.use_shadow = False
            free = bake(KW, KH, {"DIRECT"}, 8 if QUICK else 24, f"key {i} without shadows")
            o.data.use_shadow = True
            a, b = lit.max(2), free.max(2)
            part = np.where(b > b.max() * 2e-4, np.clip(a / np.maximum(b, 1e-9), 0, 1), 1.0)
            seen = part if seen is None else np.where(fine == i, part, seen)
            if two:  # its light on the other lamp's ground is never live
                small = lit if lit.shape[:2] == (LH, LW) else bake(LW, LH, {"DIRECT"}, 64, f"key {i} for the other side")
                total = total + small * (zone != i)
        np.save(os.path.join(lib.WORK, f"park_{KEY}_key.npy"), (seen * 255 + 0.5).astype(np.uint8))
    np.save(os.path.join(lib.WORK, f"park_{KEY}_light.npy"), total.astype(np.float16))
    print("LIGHT mean", total.mean((0, 1)), "p99.9", np.percentile(total.max(2), 99.9))

# ---------------------------------------------------------------- the room as a picture, twice, and one from the game camera
scene.cycles.use_adaptive_sampling = True
switch(True, True)


def pano(path, w, h, spp):
    cam_data = bpy.data.cameras.new("pano")
    cam_data.type = "PANO"
    cam_data.panorama_type = "EQUIRECTANGULAR"
    ob = bpy.data.objects.new("pano", cam_data)
    scene.collection.objects.link(ob)
    ob.location = P(ROOM["eye"][0], ROOM["eye"][2], ROOM["eye"][1])
    ob.rotation_euler = (math.pi / 2, 0, -math.pi / 2)  # image centre looks along +X, as three.js expects
    cam_data.clip_start = 0.005
    scene.camera = ob
    shoot(path, w, h, spp)


def shoot(path, w, h, spp):
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    scene.cycles.samples = spp
    s = scene.render.image_settings
    s.file_format = "OPEN_EXR"
    s.color_depth = "16"
    scene.render.filepath = path + ".exr"
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path + ".exr")
    im.colorspace_settings.name = "Non-Color"
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    np.save(path + ".npy", px.reshape(h, w, im.channels)[::-1, :, :3].astype(np.float16))
    bpy.data.images.remove(im)
    os.remove(path + ".exr")
    print("SHOT", os.path.basename(path), f"{time.time() - t0:.0f} s", flush=True)


if "--no-pano" not in ARGS:
    pano(os.path.join(lib.WORK, f"park_{KEY}_env"), 512, 256, 64 if QUICK else 512)
    for o in things:
        o.visible_camera = False
    pano(os.path.join(lib.WORK, f"park_{KEY}_far"), 2048, 1024, 48 if QUICK else 256)
    for o in things:
        o.visible_camera = True
    cam = lib.add_camera(scene, P(1.12, 0.34, 0.19), P(0.60, 0.12, 0.085))
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(38)
    shoot(os.path.join(lib.WORK, f"park_{KEY}_truth"), 1266, 585, 48 if QUICK else 128)
print("LIGHT_DONE", KEY, f"{time.time() - t0:.0f} s")
