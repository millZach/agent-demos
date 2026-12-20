"""Check renders for the rigged hand. Run on work/hand_rig.blend (or hand_final.blend).

usage: blender -b <blend> --python hand_check.py -- <mode> <out.png>
  joints : rest pose, see-through skin with joint markers, top and side views
  pose   : fingerboard pose, three views, plain skin
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
mode, out = argv[0], argv[1]
scene = bpy.context.scene
hand = bpy.data.objects["hand"]
arm = bpy.data.objects["hand_rig"]

# degrees of flexion per bone for the classic two-finger stance
POSE = {
    "index1": 38, "index2": 28, "index3": 12,
    "middle1": 30, "middle2": 34, "middle3": 14,
    "ring0": 6, "ring1": 68, "ring2": 92, "ring3": 55,
    "pinky0": 10, "pinky1": 72, "pinky2": 88, "pinky3": 55,
    "thumb1": 14, "thumb2": 18, "thumb3": 22,
}
if len(argv) > 2:
    POSE = json.loads(argv[2])


def skin_mat(alpha=1.0):
    mat = bpy.data.materials.new("skin_check")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.78, 0.55, 0.45, 1)
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Subsurface Weight"].default_value = 1.0 if alpha == 1.0 else 0.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    b.inputs["Subsurface Scale"].default_value = 0.004
    b.inputs["Alpha"].default_value = alpha
    return mat


def marker(pos, r, color):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=pos, segments=12, ring_count=8)
    ob = bpy.context.active_object
    m = bpy.data.materials.new("mk")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = 3.0
    ob.data.materials.append(m)
    return ob


def stick(a, b, r, color):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=8, location=(a + b) / 2)
    ob = bpy.context.active_object
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new("st")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Emission Color"].default_value = (*color, 1)
    bs.inputs["Emission Strength"].default_value = 3.0
    ob.data.materials.append(m)
    return ob


lib.set_world_color(scene, (0.5, 0.5, 0.52), 1.0)
lib.use_gpu_cycles(scene, samples=32)
hand.data.materials.clear()

if mode == "joints":
    hand.data.materials.append(skin_mat(alpha=0.35))
    extra = []
    for b in arm.data.bones:
        h, t = arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local
        extra.append(marker(h, 0.0022, (1, 0.05, 0.05)))
        extra.append(stick(h, t, 0.0008, (0.05, 0.2, 1)))
    # top view (looking down on the back of the hand) and side view, one frame
    group = [hand] + extra
    side = []
    for ob in group:
        c = ob.copy()
        scene.collection.objects.link(c)
        c.parent = None
        c.matrix_world = Matrix.Translation((0.2, 0, 0)) @ Matrix.Rotation(lib.deg(90), 4, "Y") @ ob.matrix_world
        side.append(c)
    lib.add_area_light(scene, (0.1, 0.0, 1.0), (0.1, 0.06, 0), 30, 1.0)
    lib.add_camera(scene, (0.1, 0.065, 2.0), (0.1, 0.065, 0), ortho_scale=0.40)
    scene.camera.rotation_euler = (0, 0, 0)
    lib.render_still(scene, out, 1400, 1100)
else:
    hand.data.materials.append(skin_mat())
    for name, flex in POSE.items():
        pb = arm.pose.bones[name]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (lib.deg(flex), 0, 0)
    bpy.context.view_layer.update()
    # three copies: top, front-left three-quarter, side
    views = [
        Matrix.Identity(4),
        Matrix.Rotation(lib.deg(-62), 4, "X") @ Matrix.Rotation(lib.deg(35), 4, "Z"),
        Matrix.Rotation(lib.deg(-80), 4, "X") @ Matrix.Rotation(lib.deg(-90), 4, "Z"),
    ]
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(hand.evaluated_get(dg), depsgraph=dg)
    for i, m in enumerate(views):
        ob = bpy.data.objects.new(f"view{i}", baked)
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(((i - 1) * 0.24, 0, 0)) @ m @ Matrix.Translation((0, -0.07, 0))
    hand.hide_render = True
    lib.add_area_light(scene, (0.2, -0.3, 0.8), (0, 0, 0), 55, 0.6)
    lib.add_area_light(scene, (-0.5, 0.4, 0.3), (0, 0, 0), 12, 0.8, (0.8, 0.9, 1.0))
    lib.add_camera(scene, (0, 0, 2.0), (0, 0, 0), ortho_scale=0.74)
    scene.camera.rotation_euler = (0, 0, 0)
    lib.render_still(scene, out, 1700, 720)
