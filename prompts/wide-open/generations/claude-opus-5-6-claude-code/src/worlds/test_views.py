"""All views the petals can show: one small picture each -> look/worlds/views/<world>_<k>.jpg (then: python worlds/viewsheet.py)"""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, wkit, scene, numpy as np
from mathutils import Matrix
A = look.args(); which = [int(x) for x in A[0].split(",")]; look.empty(); bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.color = (0, 0, 0); f = 2600; W = {}
for n in which:
    W[n] = scene.load_world(n, "rough"); wkit.put(n, W[n]["col"])
s = look.setup((400, 300), 24); cam = look.camera(); cam.data.lens = 18 / math.tan(math.radians(58) / 2)
for n in which:
    W[n]["animate"](f, f)
    for k, v in enumerate(W[n]["views"]):
        m = wkit.at(n, v) @ Matrix.Rotation(math.pi / 2, 4, "X"); cam.location = m.to_translation(); cam.rotation_quaternion = m.to_quaternion(); look.shoot(f"look/worlds/views/{n}_{k:02d}.jpg", f)
