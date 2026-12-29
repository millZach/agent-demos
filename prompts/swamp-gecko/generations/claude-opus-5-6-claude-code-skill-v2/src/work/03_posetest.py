"""Bend every joint hard and look. args: tag poses(comma) [tex]"""
import sys, pickle; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np, rig, math
a = args(); tag = a[0]; wipe()
if 'final' in a:
    bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/final/gecko.blend'); ro = bpy.data.objects['GeckoRig']; ob = bpy.data.objects['Gecko']; ro.animation_data_clear()
    for o in list(bpy.data.objects):
        if o not in (ro, ob): bpy.data.objects.remove(o)
else:
    D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); ob = mesh_from('low', D['V'], D['F']); ob.data.materials.append(clay('lowm', (.42, .55, .36)))
    for k, c in dict(eye=(.62, .30, .05), lid=(.62, .58, .35), tong=(.75, .25, .3), mout=(.35, .08, .12)).items(): ob.data.materials.append(clay(k, c, .3))
    mi = dict(eye=1, lid=2, ton=3, mou=4)
    for p, f in zip(ob.data.polygons, D['FPART']): p.material_index = mi.get(f[:3], 0)
    ro = rig.build(ob, D)
O_ = bpy.data.objects
sc = studio(res=(860, 660), samples=16); R = math.radians; PB = ro.pose.bones
def rot(n, x=0, y=0, z=0): PB[n].rotation_mode = 'XYZ'; PB[n].rotation_euler = (R(x), R(y), R(z))
def loc(n, x=0, y=0, z=0):                       # world-space offset
    PB[n].location = (ro.data.bones[n].matrix_local.to_3x3().inverted() @ Vector((x, y, z)))
def clear():
    for b in PB: b.rotation_euler = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
def rest(): pass
def mouth(): rot('jaw', 34)
def blink():
    for s in 'LR': rot(f'lid_up.{s}', BL[0]); rot(f'lid_low.{s}', BL[1])
BL = (80, -38)
def half():
    for s in 'LR': rot(f'lid_up.{s}', 30); rot(f'lid_low.{s}', -14); rot(f'eye.{s}', 0, 0, 15)
def turn(): rot('neck', 0, 0, 22); rot('head', 0, 0, 26); rot('chest', 0, 0, 12)
def nod(): rot('neck', 20); rot('head', 20)
def up(): rot('neck', -22); rot('head', -18); rot('jaw', 14)
def crouch(): loc('hips', 0, 0, -.022); rot('hips', 6); rot('chest', -8)
def reach(): loc('ik_hand.L', .02, -.10, .10); rot('ik_hand.L', -35); loc('ik_foot.R', 0, .07, .03); rot('ik_foot.R', 40)
def armup(): loc('ik_hand.L', .07, -.02, .15); loc('ik_foot.L', .05, .0, .10)
def tailc():
    for i in range(1, 7): rot(f'tail.{i:02d}', 0 if i % 2 else 6, 0, 26)
def tailu():
    for i in range(1, 7): rot(f'tail.{i:02d}', -22)
def bend(): rot('hips', 0, 0, -10); rot('spine', 0, 0, 20); rot('chest', 0, 0, 20); rot('neck', 0, 0, 12)
def toes():
    for s in 'LR':
        for t in range(1, 5): rot(f'finger{t}.{s}', 45); rot(f'toe{t}.{s}', -30)
CAM = dict(rest=(38, 16), mouth=(20, 2, (0, -.36, .25), 1.35, 80), mouthside=(75, 5, (0, -.33, .25), 1.5, 80), blink=(14, 10, (0, -.36, .29), 1.3, 80), half=(14, 10, (0, -.36, .29), 1.3, 80), turn=(20, 30), nod=(70, 8), up=(50, 5), crouch=(38, 10),
    reach=(50, 14), armup=(40, 8), armupb=(130, 20), tailc=(150, 40), tailu=(100, 12), bend=(10, 60), toes=(35, 25), eyein=(-20, 14, (.05, -.42, .35), .5, 90), eyetop=(40, 40, (.09, -.36, .36), .6, 80), blinkin=(-12, 14, (.06, -.42, .35), .6, 85), under=(30, -35, (0, 0, .2), 2.6), hipgap=(150, 40, (.12, .2, .18), .9, 70), chin=(-12, -8, (0, -.52, .22), .42, 90), chinlow=(15, -30, (0, -.52, .22), .5, 90), blinkside=(80, 15, (.05, -.36, .3), 1.1, 80))
print('axes', {n: [round(v, 2) for v in ro.data.bones[n].matrix_local.to_3x3().col[0]] for n in ('jaw', 'lid_up.L', 'lid_up.R', 'hand.L', 'finger2.L', 'tail.03')})
FN = dict(mouthside=mouth, armupb=armup, blinkside=blink, chin=rest, chinlow=rest, eyein=rest, eyetop=rest, blinkin=blink, under=rest, hipgap=tailc)
for n in a[1].split(','):
    if 'ground' in O_: O_['ground'].hide_render = n == 'under'
    clear(); (FN.get(n) or globals()[n])(); bpy.context.view_layer.update(); shoot(f'{ROOT}/renders/{tag}_{n}.png', *CAM[n])
if 'rest' in a[1]:                                 # IK must not move the rest pose
    clear(); bpy.context.view_layer.update(); print('rest drift mm', max((b.matrix.translation - ro.data.bones[b.name].matrix_local.translation).length for b in PB) * 1000, max((b.tail - ro.data.bones[b.name].tail_local).length for b in PB) * 1000)
