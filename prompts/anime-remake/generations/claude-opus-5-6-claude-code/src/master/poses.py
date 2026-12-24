"""poses.py - test poses and hand poses, turning bones about world axes at rest"""
from kit import *
import json


def rest(rig):
    for b in rig.pose.bones:
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
    bpy.context.view_layer.update()


def turn(rig, bone, axis, deg):
    """turn a bone about a direction given in the rest pose of the figure (armature space); adds to what is there"""
    b = rig.pose.bones[bone]
    b.rotation_mode = 'QUATERNION'
    ax = rig.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector(axis)
    b.rotation_quaternion = b.rotation_quaternion @ Quaternion(ax.normalized(), math.radians(deg))


def hand_axes(rig, sd):
    B = rig.data.bones
    w = B['hand_' + sd].head_local
    f = (B['middle_01_' + sd].head_local - w).normalized()
    l = B['index_01_' + sd].head_local - B['pinky_01_' + sd].head_local
    l = (l - f * l.dot(f)).normalized()
    n = f.cross(l).normalized()
    t = B['middle_03_' + sd].tail_local - B['middle_01_' + sd].head_local
    if t.dot(n) > 0:
        n = -n
    return f, l, n          # forward, towards the index finger, out of the back


def bend_axis(rig, bone, n):
    b = rig.data.bones[bone]
    d = (b.tail_local - b.head_local).normalized()
    return n.cross(d).normalized()       # turning about it by + brings the finger ... see curl()


HANDS = {   # degrees of curl per joint (minus = stretched), spread, thumb
    'palm': dict(index=(-20, -14, -8), middle=(-22, -18, -10), ring=(-22, -18, -10), pinky=(-20, -14, -8), thumb=(-12, -8, -4), spread=4),
    'fist': dict(index=(62, 78, 45), middle=(62, 78, 45), ring=(62, 78, 45), pinky=(60, 76, 45), thumb=(28, 36, 30), spread=-3),
    'two': dict(index=(-20, -14, -8), middle=(-22, -18, -10), ring=(62, 78, 45), pinky=(60, 76, 45), thumb=(28, 40, 30), spread=0),
    'relaxed': dict(index=(2, 4, 2), middle=(6, 6, 4), ring=(9, 8, 5), pinky=(10, 8, 5), thumb=(2, 4, 2), spread=0),
}


def hand_pose(rig, name, sides='lr'):
    out = {}
    for sd in sides:
        f, l, n = hand_axes(rig, sd)
        h = HANDS[name]
        for fn in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for j, a in enumerate(h[fn]):
                bn = f'{fn}_0{j + 1}_{sd}'
                b = rig.data.bones[bn]
                d = (b.tail_local - b.head_local).normalized()
                q = n if fn != 'thumb' else (n * .45 + l * .9).normalized()
                ax = d.cross(-q).normalized()             # + turns the tip towards the palm
                turn(rig, bn, ax, a)
                if j == 0 and fn != 'thumb':
                    k = {'index': 1, 'middle': .3, 'ring': -.4, 'pinky': -1.1}[fn]
                    ax2 = d.cross(l).normalized()
                    turn(rig, bn, ax2, k * h['spread'])
                out[bn] = [round(x, 5) for x in rig.pose.bones[bn].rotation_quaternion]
    return out


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def aim(rig, bone, to):
    """point a bone along a world direction"""
    bpy.context.view_layer.update()
    b = rig.pose.bones[bone]
    d = (b.tail - b.head).normalized()
    q = d.rotation_difference(Vector(to).normalized())
    M = b.matrix.copy()
    R = Matrix.Translation(b.head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-b.head)
    b.matrix = R @ M
    bpy.context.view_layer.update()


def apply(rig, name):
    rest(rig)
    if name in HANDS:
        hand_pose(rig, name)
        if name == 'palm':
            aim(rig, 'upperarm_l', (.45, -.55, -.70))
            aim(rig, 'lowerarm_l', (-.15, -.95, .10))
            # palm towards the camera, fingers up
            bpy.context.view_layer.update()
            f, l, n = hand_axes(rig, 'l')
            b = rig.pose.bones['hand_l']
            D = (b.matrix.to_3x3() @ rig.data.bones['hand_l'].matrix_local.to_3x3().inverted())
            f1, n1 = (D @ f).normalized(), (D @ n).normalized()
            A = Matrix((f1, n1, f1.cross(n1))).transposed()
            f2 = Vector((.10, -.45, .88)).normalized()
            n2 = Vector((0, .90, .40))
            n2 = (n2 - f2 * n2.dot(f2)).normalized()
            C = Matrix((f2, n2, f2.cross(n2))).transposed()
            Q = (C @ A.inverted()).to_4x4()
            b.matrix = Matrix.Translation(b.head) @ Q @ Matrix.Translation(-b.head) @ b.matrix
    elif name == 'guard':
        for s, x in (('l', 1), ('r', -1)):
            aim(rig, 'upperarm_' + s, (.5 * x, -.45, -.7))
            aim(rig, 'lowerarm_' + s, (-.25 * x, -.75, .55))
        aim(rig, 'thigh_l', (.35, -.35, -.85))
        aim(rig, 'calf_l', (.10, .15, -1))
        aim(rig, 'thigh_r', (-.35, .10, -.9))
        aim(rig, 'calf_r', (-.05, .30, -1))
    elif name == 'armup':
        aim(rig, 'clavicle_l', (.75, 0, .55))
        aim(rig, 'upperarm_l', (.25, -.05, 1))
        aim(rig, 'lowerarm_l', (.02, -.08, 1))
    elif name == 'crouch':
        for s, x in (('l', 1), ('r', -1)):
            aim(rig, 'thigh_' + s, (.55 * x, -.75, -.25))
            aim(rig, 'calf_' + s, (0, .25, -1))
        rig.pose.bones['Root'].location = rig.data.bones['Root'].matrix_local.to_3x3().inverted() @ Vector((0, 0, -.40))
        aim(rig, 'spine_02', (0, -.35, 1))
    elif name == 'kick':
        aim(rig, 'thigh_l', (.25, -.9, .30))
        aim(rig, 'calf_l', (.1, -.95, .25))
        aim(rig, 'spine_02', (0, .25, 1))
    bpy.context.view_layer.update()
