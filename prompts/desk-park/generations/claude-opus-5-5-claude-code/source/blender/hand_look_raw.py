"""Look at the untouched base hand: four views in one frame, coloured by sculpt face set.

Also writes a report of the face sets (id, face count, centroid) so the rig
script can find the finger segments.
"""
import colorsys
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

scene = lib.reset_scene()
hand = lib.append_object(lib.BUNDLE, "Hand  - Realistic")
hand.location = (0, 0, 0)
lib.activate(hand)
me = hand.data

# --- face set report -------------------------------------------------------
report = [f"verts={len(me.vertices)} polys={len(me.polygons)}"]
fs = me.attributes.get(".sculpt_face_set")
report.append(f"all attrs={[(a.name, a.domain, a.data_type) for a in me.attributes]}")
sets = {}
if fs:
    for poly, val in zip(me.polygons, fs.data):
        sets.setdefault(val.value, []).append(poly)
    for sid, polys in sorted(sets.items()):
        c = sum((p.center for p in polys), Vector()) / len(polys)
        mn = Vector((min(p.center.x for p in polys), min(p.center.y for p in polys), min(p.center.z for p in polys)))
        mx = Vector((max(p.center.x for p in polys), max(p.center.y for p in polys), max(p.center.z for p in polys)))
        report.append(
            f"set {sid}: faces={len(polys)} centroid=({c.x:.4f},{c.y:.4f},{c.z:.4f})"
            f" min=({mn.x:.4f},{mn.y:.4f},{mn.z:.4f}) max=({mx.x:.4f},{mx.y:.4f},{mx.z:.4f})"
        )
mn, mx = lib.world_bbox(hand)
report.append(f"bbox {tuple(round(v, 4) for v in mn)} .. {tuple(round(v, 4) for v in mx)}")
open(os.path.join(lib.CHECKS, "hand_facesets.txt"), "w", encoding="utf-8").write("\n".join(report))

# --- colour by face set ----------------------------------------------------
col = me.color_attributes.new("fs_col", "FLOAT_COLOR", "CORNER")
ids = sorted(sets)
for sid, polys in sets.items():
    h = (ids.index(sid) * 0.381966) % 1.0
    rgb = colorsys.hsv_to_rgb(h, 0.65, 0.9)
    for p in polys:
        for li in p.loop_indices:
            col.data[li].color = (*rgb, 1.0)

mat = bpy.data.materials.new("fs")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
attr = nt.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "fs_col"
nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.6
me.materials.clear()
me.materials.append(mat)

# wire overlay so the topology is readable
wire = hand.modifiers.new("wire", "WIREFRAME")
wire.thickness = 0.0006
wire.use_replace = False
wire.material_offset = 1
wmat = bpy.data.materials.new("wire")
wmat.use_nodes = True
wmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
me.materials.append(wmat)

# --- four views side by side ----------------------------------------------
centre = (mn + mx) / 2
size = max((mx - mn))
views = [0, 90, 180, 270]
for i, ang in enumerate(views):
    if i == 0:
        ob = hand
    else:
        ob = hand.copy()
        scene.collection.objects.link(ob)
    rot = Matrix.Rotation(lib.deg(ang), 4, "Z")
    offset = Matrix.Translation(Vector(((i - 1.5) * size * 0.75, 0, 0)))
    ob.matrix_world = offset @ rot @ Matrix.Translation(-centre)

lib.set_world_color(scene, (0.35, 0.35, 0.37), 1.0)
lib.add_area_light(scene, (0.3, -1.0, 0.8), (0, 0, 0), 60, 1.0)
lib.add_camera(scene, (0, -3, 0), (0, 0, 0), ortho_scale=size * 3.1)
lib.use_gpu_cycles(scene, samples=24)
lib.render_still(scene, os.path.join(lib.CHECKS, "hand_raw_views.png"), 1600, 620)
