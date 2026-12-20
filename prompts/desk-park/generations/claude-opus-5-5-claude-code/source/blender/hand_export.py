"""Finish the hand for the game: subdivide, split skin and nail materials, export GLB.

Run on work/hand_rig.blend. Texture baking is done by hand_skin.py; this script
only attaches whatever textures already exist in game/assets.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

NAIL = 10
scene = bpy.context.scene
hand = bpy.data.objects["hand"]
arm = bpy.data.objects["hand_rig"]
me = hand.data

# one material: nails are painted into the textures, which gives them a smooth outline
skin = bpy.data.materials.new("skin")
skin.use_nodes = True
sb = skin.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.80, 0.58, 0.47, 1)
sb.inputs["Roughness"].default_value = 0.48
me.materials.clear()
me.materials.append(skin)
fs = me.attributes[".sculpt_face_set"]
nail_flag = me.attributes.new("is_nail_face", "INT", "FACE")
for poly, d in zip(me.polygons, fs.data):
    poly.material_index = 0
    nail_flag.data[poly.index].value = 1 if d.value == NAIL else 0

# one more level of subdivision; weights and UVs interpolate
sub = hand.modifiers.new("sub", "SUBSURF")
sub.levels = 1
sub.render_levels = 1
sub.subdivision_type = "CATMULL_CLARK"
sub.uv_smooth = "PRESERVE_BOUNDARIES"
# the armature modifier must come after subdivision for the bake below
names = [m.name for m in hand.modifiers]
lib.activate(hand)
while hand.modifiers[0].name != "sub":
    bpy.ops.object.modifier_move_up(modifier="sub")
bpy.ops.object.modifier_apply(modifier="sub")
for p in hand.data.polygons:
    p.use_smooth = True
print("HAND_VERTS", len(hand.data.vertices), "mods", [m.type for m in hand.modifiers])

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.WORK, "hand_final.blend"))

# --- numbers the game's finger solver needs ---------------------------------
import json  # noqa: E402

import numpy as np  # noqa: E402

fingers = {}
me = hand.data
co = np.array([v.co[:] for v in me.vertices])
for name in ("thumb", "index", "middle", "ring", "pinky"):
    b3 = arm.data.bones[f"{name}3"]
    inv = np.array(b3.matrix_local.inverted())
    local = co @ inv[:3, :3].T + inv[:3, 3]
    gidx = hand.vertex_groups[f"{name}3"].index
    w = np.zeros(len(me.vertices))
    for v in me.vertices:
        for g in v.groups:
            if g.group == gidx:
                w[v.index] = g.weight
    L3 = b3.length
    sel = (w > 0.5) & (local[:, 1] > 0.4 * L3) & (local[:, 1] < 0.8 * L3)
    pad_depth = float(np.percentile(local[sel, 2], 96))  # palm side is +Z in bone space
    back_depth = float(-np.percentile(local[sel, 2], 4))
    half_width = float(np.percentile(np.abs(local[sel, 0]), 96))
    fingers[name] = {
        "lengths": [round(arm.data.bones[f"{name}{i}"].length, 5) for i in (1, 2, 3)],
        "padDepth": round(pad_depth, 5), "backDepth": round(back_depth, 5), "halfWidth": round(half_width, 5),
        "padAlong": 0.58,
    }
json.dump({"fingers": fingers}, open(os.path.join(lib.GAME_ASSETS, "hand.json"), "w"), indent=1)
print("HAND_JSON", json.dumps(fingers["index"]))

# --- sleeve: ribbed cuff at the wrist and a loose sleeve running back up the arm -------------
import math  # noqa: E402

import bmesh  # noqa: E402


def arm_section(y):
    """Centre and half-sizes of the arm's cross-section at a given y (hand space)."""
    yy = max(y, co[:, 1].min() + 0.006)
    sel = np.abs(co[:, 1] - yy) < 0.005
    xs, zs = co[sel, 0], co[sel, 2]
    return (xs.max() + xs.min()) / 2, (zs.max() + zs.min()) / 2, (xs.max() - xs.min()) / 2, (zs.max() - zs.min()) / 2


def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


Y_LIP, Y_CUFF, Y_BODY, Y_END = -0.013, -0.058, -0.068, -0.50
rows = []  # (y, offset from the skin, part)
for i in range(6):
    a = i / 5 * math.pi / 2
    rows.append((Y_LIP - 0.0045 * math.sin(a), 0.0006 + 0.0046 * (1 - math.cos(a)) , 0))
for i in range(1, 15):
    t = i / 14
    rows.append((Y_LIP - 0.0045 + (Y_CUFF - Y_LIP + 0.0045) * t, 0.0052 - 0.0007 * math.sin(t * math.pi), 0))
for i in range(1, 6):
    t = i / 5
    rows.append((Y_CUFF + (Y_BODY - Y_CUFF) * t, 0.0052 + 0.0095 * sstep(0, 1, t), 1))
for i in range(1, 76):
    t = i / 75
    rows.append((Y_BODY + (Y_END - Y_BODY) * t, 0.0147 + 0.016 * sstep(0, 0.5, t), 1))
SEG = 80
sbm = bmesh.new()
suv = sbm.loops.layers.uv.new("UVMap")
ring_verts, ring_v = [], []
dist = 0.0
prev_y = rows[0][0]
for y, off, part in rows:
    cx, cz, rx, rz = arm_section(y)
    grow = 1.0 + 0.9 * sstep(-0.09, -0.5, y)  # the arm thickens toward the elbow
    rx, rz = rx * grow, rz * grow
    dist += abs(y - prev_y)
    prev_y = y
    along = max(0.0, Y_BODY - y)
    ring = []
    for k in range(SEG):
        th = 2 * math.pi * k / SEG
        fold = 0.0
        if part == 1 and along > 0:
            amp = 0.0030 * math.exp(-along / 0.07) + 0.0011
            q = along / 0.034 + 1.5 * math.sin(th * 2 + 1.3) + 0.8 * math.sin(th * 3 - 0.7) + 0.6 * math.sin(along * 19)
            fold = amp * (0.7 * math.sin(2 * math.pi * q) + 0.3 * math.sin(th * 4 + along * 33) * math.sin(along * 23 + 1.0))
            fold *= sstep(0, 0.012, along)
        sag = -0.006 * sstep(0, 0.1, along)
        r_x, r_z = rx + off + fold, rz + off + fold
        ring.append(sbm.verts.new((cx + r_x * math.cos(th), y, cz + sag + r_z * math.sin(th))))
    ring_verts.append(ring)
    ring_v.append(dist)
for j in range(len(rows) - 1):
    part = rows[j + 1][2]
    for k in range(SEG):
        k2 = (k + 1) % SEG
        f = sbm.faces.new((ring_verts[j][k], ring_verts[j][k2], ring_verts[j + 1][k2], ring_verts[j + 1][k]))
        f.smooth = True
        f.material_index = part
        uvs = ((k / SEG, ring_v[j]), ((k + 1) / SEG, ring_v[j]), ((k + 1) / SEG, ring_v[j + 1]), (k / SEG, ring_v[j + 1]))
        for lp, (uu, vv) in zip(f.loops, uvs):
            lp[suv].uv = (uu, vv / 0.2)  # v: one unit per 20 cm, about one trip round the arm
bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
sme = bpy.data.meshes.new("sleeve")
sbm.to_mesh(sme)
sbm.free()
for nm, colr in (("sleeve_cuff", (0.05, 0.055, 0.065)), ("sleeve_body", (0.05, 0.055, 0.065))):
    m = bpy.data.materials.new(nm)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colr, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    sme.materials.append(m)
sleeve = bpy.data.objects.new("sleeve", sme)
scene.collection.objects.link(sleeve)
g = sleeve.vertex_groups.new(name="forearm")
g.add(list(range(len(sme.vertices))), 1.0, "REPLACE")
lib.activate(hand)
sleeve.select_set(True)
bpy.ops.object.join()
print("SLEEVE joined; mesh now", len(hand.data.vertices), "verts", [m.name for m in hand.data.materials])

hand.name = "hand_mesh"  # a bone is already called "hand"; glTF node names must not clash
lib.activate(hand)
arm.select_set(True)
out = os.path.join(lib.GAME_ASSETS, "hand.glb")
bpy.ops.export_scene.gltf(
    filepath=out,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=False,
    export_skins=True,
    export_animations=False,
    export_tangents=True,
    export_materials="EXPORT",
    export_image_format="NONE",
)
print("EXPORTED", out, os.path.getsize(out))
