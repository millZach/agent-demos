"""Stage 1 of the skin textures: bake rest-pose helper maps of the hand into UV space.

Run on work/hand_final.blend. Writes work/skin_maps.npz with, per texel:
  pos (xyz, metres, hand space as in Blender: fingers +Y, back of hand +Z),
  nrm (unit normal), nail (0..1), cover (0/1).
Everything later (colour, wrinkles, veins) is computed from these in numpy.
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

RES = int(os.environ.get("SKIN_RES", "2048"))
scene = bpy.context.scene
hand = bpy.data.objects["hand"]
arm = bpy.data.objects["hand_rig"]
me = hand.data
for m in hand.modifiers:
    m.show_viewport = False
    m.show_render = False

# nail flag as a face-corner colour so it can be baked
flag = me.attributes["is_nail_face"]
col = me.color_attributes.new("is_nail", "FLOAT_COLOR", "CORNER")
for p in me.polygons:
    v = float(flag.data[p.index].value)
    for li in p.loop_indices:
        col.data[li].color = (v, v, v, 1.0)

bake = bpy.data.materials.new("bake")
bake.use_nodes = True
nt = bake.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
emit = nt.nodes.new("ShaderNodeEmission")
geo = nt.nodes.new("ShaderNodeNewGeometry")
attr = nt.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "is_nail"
tex = nt.nodes.new("ShaderNodeTexImage")
nt.links.new(emit.outputs[0], out.inputs["Surface"])
saved = list(me.materials)
me.materials.clear()
me.materials.append(bake)

lib.use_gpu_cycles(scene, samples=1, denoise=False)
scene.render.bake.use_clear = True
lib.activate(hand)


def bake_to_array(socket, margin, name):
    img = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=True, is_data=True)
    tex.image = img
    nt.nodes.active = tex
    for l in list(emit.inputs["Color"].links):
        nt.links.remove(l)
    if socket is None:
        emit.inputs["Color"].default_value = (1, 1, 1, 1)
    else:
        nt.links.new(socket, emit.inputs["Color"])
    scene.render.bake.margin = margin
    bpy.ops.object.bake(type="EMIT")
    arr = np.empty(RES * RES * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(RES, RES, 4)


cover = bake_to_array(None, 0, "cover")[:, :, 0] > 0.5
pos = bake_to_array(geo.outputs["Position"], 16, "pos")[:, :, :3]
nrm = bake_to_array(geo.outputs["Normal"], 16, "nrm")[:, :, :3]
nail = bake_to_array(attr.outputs["Color"], 16, "nail")[:, :, 0]

# bones: head, tail and axes in hand space, for the masks
bones = {}
for b in arm.data.bones:
    m = b.matrix_local
    bones[b.name] = {
        "head": list(b.head_local), "tail": list(b.tail_local),
        "x": list(m.col[0][:3]), "y": list(m.col[1][:3]), "z": list(m.col[2][:3]), "len": b.length,
    }
import json  # noqa: E402

np.savez_compressed(os.path.join(lib.WORK, "skin_maps.npz"), pos=pos, nrm=nrm, nail=nail, cover=cover)
json.dump(bones, open(os.path.join(lib.WORK, "skin_bones.json"), "w"))
print("MAPS", RES, "coverage", round(float(cover.mean()), 3), "nail texels", int((nail > 0.5).sum()))

# preview: position as colour so the UV islands can be read
prev = np.zeros((RES, RES, 4), dtype=np.float32)
p = pos.copy()
p[:, :, 0] = (p[:, :, 0] + 0.1) / 0.16
p[:, :, 1] = (p[:, :, 1] + 0.09) / 0.29
p[:, :, 2] = (p[:, :, 2] + 0.04) / 0.07
prev[:, :, :3] = np.clip(p, 0, 1) * cover[:, :, None]
prev[:, :, 0] = np.where(nail > 0.5, 1.0, prev[:, :, 0])
prev[:, :, 3] = 1.0
small = prev[::4, ::4]
img = bpy.data.images.new("prev", small.shape[1], small.shape[0], alpha=True)
img.pixels.foreach_set(small.ravel())
img.filepath_raw = os.path.join(lib.CHECKS, "skin_uv_preview.png")
img.file_format = "PNG"
img.save()
