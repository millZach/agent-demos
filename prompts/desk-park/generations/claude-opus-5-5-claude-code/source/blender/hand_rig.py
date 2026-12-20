"""Build the rigged right hand from the CC0 base mesh.

Steps: reorient (fingers +Y, back of hand +Z, wrist at origin), find the joints
from the sculpt face sets, build the armature, skin it, save work/hand_rig.blend.

Bone convention (what the game relies on): every bone's local +X rotation is
flexion (curl toward the palm), local Z points to the palm side, local Y runs
along the bone.
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

FINGERS = {  # face sets from knuckle to tip
    "thumb": [23, 22, 21],
    "index": [19, 16, 3],
    "middle": [18, 15, 4],
    "ring": [17, 14, 5],
    "pinky": [13, 12, 11],
}
PALM, NAIL = 24, 10

# Hand-tuned corrections (metres, in final hand space) found by looking at posed renders.
MCP_BACK = {"index": 0.016, "middle": 0.014, "ring": 0.011, "pinky": 0.008}  # knuckle sits behind the web
MCP_UP = 0.003
WRIST_Y_RAW = 0.012  # raw -Z coordinate of the wrist crease, see checks/hand_joints.json

scene = lib.reset_scene()
src = lib.append_object(lib.BUNDLE, "Hand  - Realistic")
src.location = (0, 0, 0)

# --- level-1 mesh ----------------------------------------------------------
for m in src.modifiers:
    if m.type == "MULTIRES":
        m.levels = m.total_levels
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(src.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
me.name = "hand"
hand = bpy.data.objects.new("hand", me)
scene.collection.objects.link(hand)
bpy.data.objects.remove(src)

# fingers -Z -> +Y, back of hand -Y -> +Z (proper rotation, keeps it a right hand)
REORIENT = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
me.transform(REORIENT)
me.update()

# --- face sets -------------------------------------------------------------
fs_attr = me.attributes[".sculpt_face_set"]
face_set = np.array([d.value for d in fs_attr.data], dtype=np.int32)

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# give each nail face the finger it sits on
set_to_finger = {s: f for f, sets in FINGERS.items() for s in sets}
face_finger = [set_to_finger.get(int(s)) for s in face_set]
changed = True
while changed:
    changed = False
    for f in bm.faces:
        if face_set[f.index] == NAIL and face_finger[f.index] is None:
            for e in f.edges:
                for nf in e.link_faces:
                    if face_finger[nf.index] is not None:
                        face_finger[f.index] = face_finger[nf.index]
                        changed = True
                        break
                if face_finger[f.index]:
                    break


def boundary(a, b):
    """Centroid of the edge loop shared by face sets a and b."""
    vs = set()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            s = {int(face_set[e.link_faces[0].index]), int(face_set[e.link_faces[1].index])}
            if s == {a, b}:
                vs.update(v.index for v in e.verts)
    if not vs:
        raise RuntimeError(f"no boundary between {a} and {b}")
    return sum((bm.verts[i].co for i in vs), Vector()) / len(vs)


def finger_verts(name):
    out = set()
    for f in bm.faces:
        if face_finger[f.index] == name:
            out.update(v.index for v in f.verts)
    return out


joints = {}
for name, (s1, s2, s3) in FINGERS.items():
    a = boundary(s1, PALM)
    b = boundary(s1, s2)
    c = boundary(s2, s3)
    axis = (c - b).normalized()
    tip_v = max((bm.verts[i].co for i in finger_verts(name)), key=lambda co: (co - c).dot(axis))
    tip = c + axis * (tip_v - c).dot(axis)
    joints[name] = [a, b, c, tip]

# wrist: put the origin at the wrist crease
wrist = Vector((0.0, WRIST_Y_RAW, 0.0))
ring_slice = [v.co for v in bm.verts if abs(v.co.y - WRIST_Y_RAW) < 0.006]
wrist.x = sum(c.x for c in ring_slice) / len(ring_slice)
wrist.z = sum(c.z for c in ring_slice) / len(ring_slice)
shift = Matrix.Translation(-wrist)
bm.transform(shift)
for name in joints:
    joints[name] = [shift @ p for p in joints[name]]

# knuckles sit behind and slightly above the web boundary
for name, back in MCP_BACK.items():
    a, b = joints[name][0], joints[name][1]
    joints[name][0] = a - (b - a).normalized() * back + Vector((0, 0, MCP_UP))

# thumb base joint (CMC) sits near the wrist on the thumb side, well behind the thenar boundary
t_cmc_loop, t_mcp = joints["thumb"][0], joints["thumb"][1]
thumb_cmc = Vector((t_cmc_loop.x * 0.55, 0.022, t_cmc_loop.z * 0.6 - 0.004))
joints["thumb"] = [thumb_cmc, t_mcp, joints["thumb"][2], joints["thumb"][3]]

bm.normal_update()
nail_normals = {}
for name in FINGERS:
    n = Vector()
    for f in bm.faces:
        if face_set[f.index] == NAIL and face_finger[f.index] == name:
            n += f.normal * f.calc_area()
    nail_normals[name] = n.normalized()

bm.to_mesh(me)
me.update()
ymin = min(v.co.y for v in me.vertices)

# --- armature --------------------------------------------------------------
arm_data = bpy.data.armatures.new("hand_rig")
arm = bpy.data.objects.new("hand_rig", arm_data)
scene.collection.objects.link(arm)
lib.activate(arm)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def add_bone(name, head, tail, parent, palmar):
    b = eb.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = eb[parent]
        b.use_connect = False
    d = (Vector(tail) - Vector(head)).normalized()
    p = Vector(palmar) - d * Vector(palmar).dot(d)
    b.align_roll(p.normalized())
    return b


DOWN = Vector((0, 0, -1))
add_bone("forearm", (0, ymin + 0.004, 0), (0, 0, 0), None, DOWN)
mid_mcp = joints["middle"][0]
add_bone("hand", (0, 0, 0), mid_mcp * 0.6, "forearm", DOWN)

flex_axes = {}
for name, (a, b, c, tip) in joints.items():
    # hinge axis: square to the finger and to its nail, so each finger curls in its own plane
    d_all = (tip - a).normalized()
    n = nail_normals[name]
    f = n.cross(d_all).normalized()
    flex_axes[name] = f
    parent = "hand"
    if name in ("ring", "pinky"):
        base = Vector((a.x * 0.55, 0.012, a.z * 0.5))
        add_bone(f"{name}0", base, a, "hand", DOWN)
        parent = f"{name}0"
    for i, (h, t) in enumerate(((a, b), (b, c), (c, tip)), start=1):
        d = (t - h).normalized()
        add_bone(f"{name}{i}", h, t, parent, f.cross(d))
        parent = f"{name}{i}"

bpy.ops.object.mode_set(mode="OBJECT")

# --- skin: bone heat, then cleanup ------------------------------------------
lib.activate(hand)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")

bone_names = [b.name for b in arm_data.bones]
gi = {g.name: g.index for g in hand.vertex_groups}
nv = len(me.vertices)
W = np.zeros((nv, len(bone_names)), dtype=np.float64)
for v in me.vertices:
    for g in v.groups:
        gname = hand.vertex_groups[g.group].name
        if gname in bone_names:
            W[v.index, bone_names.index(gname)] = g.weight

# which finger does each vertex belong to (None = palm / forearm)
vert_finger = [None] * nv
for poly in me.polygons:
    fn = face_finger[poly.index]
    if fn:
        for vi in poly.vertices:
            vert_finger[vi] = fn


def bones_of(finger):
    return [i for i, n in enumerate(bone_names) if n.startswith(finger)]


# a vertex on one finger must not follow another finger
for vi, fn in enumerate(vert_finger):
    if fn:
        for other in FINGERS:
            if other != fn:
                W[vi, bones_of(other)] = 0.0

# light smoothing along the surface, keeps joints from creasing
nbrs = [[] for _ in range(nv)]
for e in me.edges:
    a, b = e.vertices
    nbrs[a].append(b)
    nbrs[b].append(a)
for _ in range(2):
    W2 = W.copy()
    for vi in range(nv):
        if nbrs[vi]:
            W2[vi] = 0.5 * W[vi] + 0.5 * W[nbrs[vi]].mean(axis=0)
    W = W2
    for vi, fn in enumerate(vert_finger):
        if fn:
            for other in FINGERS:
                if other != fn:
                    W[vi, bones_of(other)] = 0.0

# keep the four strongest, normalise
for vi in range(nv):
    row = W[vi]
    if np.count_nonzero(row) > 4:
        row[np.argsort(row)[:-4]] = 0.0
    s = row.sum()
    W[vi] = row / s if s > 1e-8 else row
    if s <= 1e-8:
        W[vi, bone_names.index("hand")] = 1.0

for g in list(hand.vertex_groups):
    hand.vertex_groups.remove(g)
groups = [hand.vertex_groups.new(name=n) for n in bone_names]
for vi in range(nv):
    for bi in np.nonzero(W[vi] > 1e-4)[0]:
        groups[bi].add([vi], float(W[vi, bi]), "REPLACE")

for p in me.polygons:
    p.use_smooth = True

# --- UV layout: back and palm sides as separate islands, visible fingers get the most texels ----
SEG_OF_SET = {s: i for sets in FINGERS.values() for i, s in enumerate(sets)}
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.normal_update()
region, dorsal = [], []
for f in bm.faces:
    fn = face_finger[f.index]
    if fn:
        seg = SEG_OF_SET.get(int(face_set[f.index]), 2)
        d = (joints[fn][seg + 1] - joints[fn][seg]).normalized()
        palmar = flex_axes[fn].cross(d)
        region.append(fn)
        dorsal.append(f.normal.dot(palmar) < 0)
    else:
        c = f.calc_center_median()
        region.append("forearm" if c.y < -0.012 else "palm")
        dorsal.append(f.normal.z > 0)
for _ in range(3):  # tidy the border between the two sides
    new_d = list(dorsal)
    for f in bm.faces:
        same = [nf.index for e in f.edges for nf in e.link_faces if nf is not f and region[nf.index] == region[f.index]]
        if same:
            votes = sum(1 for i in same if dorsal[i])
            if votes == 0:
                new_d[f.index] = False
            elif votes == len(same):
                new_d[f.index] = True
    dorsal = new_d
label = [(region[i], dorsal[i]) for i in range(len(bm.faces))]
for e in bm.edges:
    e.seam = len(e.link_faces) == 2 and label[e.link_faces[0].index] != label[e.link_faces[1].index]
bm.to_mesh(me)
bm.free()

lib.activate(hand)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
try:
    bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0.0)
    unwrap_method = "MINIMUM_STRETCH"
except Exception:  # noqa: BLE001 - older builds
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    unwrap_method = "ANGLE_BASED"
bpy.ops.object.mode_set(mode="OBJECT")

PRIORITY = {("index", True): 6.0, ("middle", True): 6.0, ("thumb", True): 3.0, ("ring", True): 1.3, ("pinky", True): 1.3,
            ("palm", True): 1.8, ("palm", False): 0.6, ("forearm", True): 0.35, ("forearm", False): 0.35}
uvl = me.uv_layers.active.data
uv = np.array([d.uv[:] for d in uvl], dtype=np.float64)
# islands = connected faces with the same label
parent = list(range(len(me.polygons)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


bm = bmesh.new()
bm.from_mesh(me)
for e in bm.edges:
    if len(e.link_faces) == 2 and not e.seam:
        a, b = find(e.link_faces[0].index), find(e.link_faces[1].index)
        if a != b:
            parent[a] = b
bm.free()
islands = {}
for poly in me.polygons:
    islands.setdefault(find(poly.index), []).append(poly)
rects = []
for root, polys in islands.items():
    loops = np.array([li for p in polys for li in p.loop_indices])
    pts = uv[loops]
    c = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    rot = np.array([vt[1], vt[0]])  # long axis becomes vertical
    q = (pts - c) @ rot.T
    area3d = sum(p.area for p in polys)
    area_uv = 0.0
    for p in polys:
        lp = uv[list(p.loop_indices)]
        x, y = lp[:, 0], lp[:, 1]
        area_uv += 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    prio = PRIORITY.get(label[polys[0].index], 0.8)
    q *= np.sqrt(prio * area3d / max(area_uv, 1e-12))
    q -= q.min(axis=0)
    rects.append({"loops": loops, "q": q, "w": q[:, 0].max(), "h": q[:, 1].max(), "label": label[polys[0].index]})
rects.sort(key=lambda r: -r["h"])
total = sum(r["w"] * r["h"] for r in rects)
best = None
for k in np.linspace(0.9, 1.8, 19):
    width = np.sqrt(total) * k
    pad = width * 0.008
    x = y = row_h = 0.0
    place = []
    for r in rects:
        if x + r["w"] + pad > width and x > 0:
            x, y, row_h = 0.0, y + row_h + pad, 0.0
        place.append((x + pad, y + pad))
        x += r["w"] + pad
        row_h = max(row_h, r["h"])
    size = max(width + pad, y + row_h + 2 * pad)
    if best is None or size < best[0]:
        best = (size, place)
size, place = best
for r, (px, py) in zip(rects, place):
    uv[r["loops"]] = (r["q"] + (px, py)) / size
for i, d in enumerate(uvl):
    d.uv = uv[i]
# per-finger id on faces, for later scripts
fid = me.attributes.new("finger_id", "INT", "FACE")
order = [None, "thumb", "index", "middle", "ring", "pinky"]
for poly in me.polygons:
    fid.data[poly.index].value = order.index(face_finger[poly.index])
uv_report = [(r["label"][0], "back" if r["label"][1] else "palm", round(float(r["w"] / size), 3), round(float(r["h"] / size), 3)) for r in rects]
print("UV", unwrap_method, "islands", len(rects), "fill", round(float(total / size**2), 3))

# --- record ----------------------------------------------------------------
info = {
    "joints": {k: [list(map(lambda x: round(x, 5), p)) for p in v] for k, v in joints.items()},
    "flex_axes": {k: [round(x, 4) for x in v] for k, v in flex_axes.items()},
    "nail_normals": {k: [round(x, 4) for x in v] for k, v in nail_normals.items()},
    "bbox": [[round(x, 4) for x in b] for b in lib.world_bbox(hand)],
    "verts": nv,
    "uv_islands": uv_report,
    "bones": bone_names,
}
json.dump(info, open(os.path.join(lib.CHECKS, "hand_joints.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.WORK, "hand_rig.blend"))
print("HAND_RIG_SAVED verts", nv, "bones", len(bone_names))
