"""Preserve deltoid volume by distributing roll down the long axis of the arm.

The solved wrist, fingertips, elbow hinge and all existing control transforms are
preserved. Each new deform helper shares the upper-arm pivot and rest frame.
"""

import math

import bpy
from mathutils import Quaternion, Vector

COUNT = 6


def helper(side, i):
    return f"UpperArm.Roll.{i + 1:02d}{side}"


def install(rig, scene):
    skin = next(
        o for o in scene.objects if o.type == "MESH" and "seamless skin" in o.name
    )
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    for side in (".R", ".L"):
        root = bones["UpperArm" + side]
        for i in range(COUNT):
            b = bones.new(helper(side, i))
            b.head, b.tail, b.roll = root.head, root.tail, root.roll
            b.parent = root
            b.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    for side in (".R", ".L"):
        original = rig.data.bones["UpperArm" + side]
        source = skin.vertex_groups[original.name]
        layers = []
        for i in range(COUNT):
            name = helper(side, i)
            rig.data.bones[name].hide = True
            layers.append(skin.vertex_groups.new(name=name))
        layers.append(source)
        todo = []
        axis = (original.tail_local - original.head_local).normalized()
        for v in skin.data.vertices:
            weight = next((g.weight for g in v.groups if g.group == source.index), 0)
            if weight < 1e-6:
                continue
            t = (v.co - original.head_local).dot(axis)
            # Keep the shoulder socket round, and give the elbow its
            # entire solved roll just before the two-bone hinge zone.
            u = min(1, max(0, (t - 0.049) / 0.18))
            if u >= 1:
                continue
            coord = u * COUNT
            j = min(COUNT - 1, int(coord))
            todo.append((v.index, weight, j, coord - j))
        source.remove([i for i, *_ in todo])
        for i, w, j, f in todo:
            layers[j].add([i], w * (1 - f), "REPLACE")
            if f > 0:
                layers[j + 1].add([i], w * f, "REPLACE")
    # Limit the final fairing pass to the shoulder join. The armature
    # alone still drives the elbow, wrist creases and fingertip surfaces.
    mask = skin.vertex_groups.new(name="Deltoid finish")
    pivots = [rig.data.bones["UpperArm." + s].head_local for s in "RL"]
    for vert in skin.data.vertices:
        radius = min((vert.co - p).length for p in pivots)
        if radius >= 0.132:
            continue
        u = max(0, min(1, (0.132 - radius) / 0.061))
        lateral = max(0, min(1, (abs(vert.co.x) - 0.094) / 0.036))
        w = u * u * (3 - 2 * u) * lateral * lateral * (3 - 2 * lateral)
        if w > 0.0001:
            mask.add([vert.index], w, "REPLACE")
    smooth = skin.modifiers.new("Deltoid   /   finish", type="SMOOTH")
    smooth.vertex_group = mask.name
    smooth.factor = 0.68
    smooth.iterations = 5
    bpy.context.view_layer.update()


def drive(p, side, arm, shoulder, rest, continuous):
    clavicle = p.world["Clavicle" + side]
    direction = arm.normalized()
    swing = (clavicle @ rest).rotation_difference(direction) @ clavicle
    delta = shoulder @ swing.inverted()
    tangent = Vector((delta.x, delta.y, delta.z))
    angle = 2 * math.atan2(direction.dot(tangent), delta.w)
    prev = continuous.get(side, 0.0)
    angle = prev + math.remainder(angle - prev, math.tau)
    continuous[side] = angle
    bias = math.radians(6.0 if side == ".L" else -6.0)
    base = 0.16 * angle + bias
    for i in range(COUNT):
        spin = base + (angle - base) * i / COUNT
        p.set(helper(side, i), Quaternion(direction, spin) @ swing)
