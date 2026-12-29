"""renders final/gecko.blend: look_rig.py <mode> ; walk = strip of the loop, poses = rig stress poses"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math; from mathutils import Vector, Matrix; from lib_bl import *
W = '/path/to/gecko/work/'; a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath='/path/to/gecko/final/gecko.blend'); sc = bpy.context.scene; cam = sc.camera; rig = bpy.data.objects['GeckoRig']; cycles(14, (480, 400)); ps = []
VIEWS['wq'] = ((-1.75, -2.2, .85), (0, .03, .18), 66); VIEWS['wside'] = ((-3.2, .08, .35), (0, .09, .19), 66); VIEWS['wback'] = ((-.9, 2.7, 1.2), (0, .05, .16), 66); VIEWS['wfront'] = ((0, -3.0, .5), (0, -.2, .2), 92)
VIEWS['wface'] = ((-.55, -1.7, .42), (0, -.38, .25), 105)
if len(a) > 3: cycles(20, (640, 520))
if a[0] == 'walk':
    for v in a[1].split(','):
        for f in [int(x) for x in a[2].split(',')]: sc.frame_set(f); cam_look(cam, *VIEWS[v]); p = f'{W}w_{v}_{f}.png'; shot(p); ps.append(p)
    montage(ps, W + 'walk_look.png', len(a[2].split(',')))
else:
    rig.data.pose_position = 'POSE'; rig.animation_data.action = None; P = rig.pose.bones
    def clear():
        for b in P: b.matrix_basis = Matrix()
    R = math.radians
    def blink():
        for x in 'LR': P[f'lid_up.{x}'].rotation_euler.x = R(-50) ; P[f'lid_lo.{x}'].rotation_euler.x = R(28)
    def roar(): P['jaw'].rotation_euler.x = R(-26); P['head'].rotation_euler.x = R(10); P['tongue_2'].rotation_euler.x = R(12); P['tongue_3'].rotation_euler.x = R(18)
    def curl():
        for i in range(1, 8): P[f'tail_{i}'].rotation_euler = (R(9), 0, R(22))
        P['spine'].rotation_euler.z = R(14); P['chest'].rotation_euler.z = R(12); P['neck'].rotation_euler.z = R(14); P['head'].rotation_euler.z = R(12)
    def crouch(): P['hips'].location = P['hips'].bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -.022))
    def tall(): P['hips'].location = P['hips'].bone.matrix_local.to_3x3().inverted() @ Vector((.02, -.02, .045))
    def step(): P['ctrl_hand.L'].location = P['ctrl_hand.L'].bone.matrix_local.to_3x3().inverted() @ Vector((.02, -.06, .07)); P['ctrl_foot.R'].location = P['ctrl_foot.R'].bone.matrix_local.to_3x3().inverted() @ Vector((-.02, .06, .05))
    T = {'rest': (lambda: 0, 'wq'), 'blink': (blink, 'head'), 'roar': (roar, 'head'), 'roar_in': (roar, 'mouthin'), 'curl': (curl, 'top'), 'tall': (tall, 'wq'), 'crouch': (crouch, 'wside'), 'step': (step, 'wq')}; VIEWS['mouthin'] = ((0, -1.5, .40), (0, -.36, .27), 100)
    for n in (a[1].split(',') if len(a) > 1 else T):
        clear(); T[n][0](); bpy.context.view_layer.update(); cam_look(cam, *VIEWS[T[n][1]]); p = f'{W}p_{n}.png'; shot(p); ps.append(p)
    montage(ps, W + 'pose_look.png', 4)
