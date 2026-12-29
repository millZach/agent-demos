"""Assembles the character: mesh, material, skeleton, controls, walk loop -> final/gecko.blend + final/gecko.glb"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math; from mathutils import Vector, Matrix, Quaternion, Euler
from lib_bl import *; import skin, gecko_sdf as S
W = '/path/to/gecko/work/'; OUT = '/path/to/gecko/final/'
reset(); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; sc.render.fps = 30; sc.unit_settings.system = 'METRIC'
ob, d = mesh_from_npz(W + 'mesh.npz', 'Gecko'); set_uv(ob, W + 'uv.npz')
ob.data.materials.append(gecko_material(W + 'gecko_basecolor.jpg', W + 'gecko_normal.jpg', W + 'gecko_orm.jpg', 'Gecko_Skin'))
# ------------------------------------------------ skeleton
B = skin.bones(); arm = bpy.data.armatures.new('GeckoRig'); rig = bpy.data.objects.new('GeckoRig', arm); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); eb = arm.edit_bones; F = S.eye_frame()
for n, (h, t, p) in B.items():
    b = eb.new(n); b.head, b.tail = Vector(h), Vector(t); b.parent = eb.get(p) if p else None; b.use_deform = True
    m = -1 if n.endswith('.R') else 1; z = (0, 0, 1)
    if n.startswith(('eye', 'lid')): u = F[:, 2] if n.startswith('lid') else np.array([0, 0, 1]); z = (u[0] * m, u[1], u[2])
    if n == 'belly': z = (0, -1, 0)
    if n.startswith(('thigh', 'shin', 'upper_arm', 'forearm')): z = (0, -1, 0) if n.startswith(('forearm', 'shin')) else (0, 0, 1)
    b.align_roll(Vector(z))
def ctrl(n, h, t, p='root', roll=None):
    b = eb.new(n); b.head, b.tail = Vector(h), Vector(t); b.parent = eb.get(p); b.use_deform = False
    if roll is not None: b.roll = roll
LEGS = [('F', x, 'upper_arm', 'forearm', 'hand', 'fingers', 'chest') for x in 'LR'] + [('H', x, 'thigh', 'shin', 'foot', 'toes', 'hips') for x in 'LR']
for k, x, a, b, c, t, par in LEGS:
    e = eb[f'{c}.{x}']; ctrl(f'ctrl_{c}.{x}', e.head, e.tail, 'root', e.roll); A_, K, C_ = eb[f'{a}.{x}'].head, eb[f'{a}.{x}'].tail, eb[f'{b}.{x}'].tail
    out = (K - (A_ + C_) / 2).normalized(); p = K + out * .16; ctrl(f'pole_{c}.{x}', p, p + Vector((0, 0, .03)), 'root')
bpy.ops.object.mode_set(mode='POSE')
def pole_angle(bb, ik, pole):
    ax = (bb.tail_local - bb.head_local).normalized(); X = bb.matrix_local.to_3x3().col[0]; pr = (ik.tail_local - bb.head_local).cross(pole - bb.head_local).cross(ax)
    return -math.atan2(X.cross(pr).dot(ax), X.dot(pr))
for k, x, a, b, c, t, par in LEGS:
    pb = rig.pose.bones[f'{b}.{x}']; q = pb.constraints.new('IK'); q.target = rig; q.subtarget = f'ctrl_{c}.{x}'; q.pole_target = rig; q.pole_subtarget = f'pole_{c}.{x}'; q.chain_count = 2; q.use_stretch = False
    q.pole_angle = pole_angle(arm.bones[f'{a}.{x}'], arm.bones[f'{b}.{x}'], arm.bones[f'pole_{c}.{x}'].head_local)
    r = rig.pose.bones[f'{c}.{x}'].constraints.new('COPY_ROTATION'); r.target = rig; r.subtarget = f'ctrl_{c}.{x}'
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION' if pb.name.startswith('ctrl_') else 'XYZ'
bpy.context.view_layer.update()
for k, x, a, b, c, t, par in LEGS:                     # the constraints must leave the rest pose untouched
    for n in (a, b, c): e = (rig.pose.bones[f'{n}.{x}'].tail - arm.bones[f'{n}.{x}'].tail_local).length; assert e < 2e-3, (n, x, e)
print('IK rest pose holds')
# skin
names, WT = skin.weights()
for i, n in enumerate(names):
    g = ob.vertex_groups.new(name=n)
    for v in np.where(WT[:, i] > 0)[0]: g.add([int(v)], float(WT[v, i]), 'REPLACE')
ob.parent = rig; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = rig
# control widgets and bone groups
wc = bpy.data.collections.new('Widgets'); sc.collection.children.link(wc); wc.hide_render = True
def widget(name, pts, edges): me = bpy.data.meshes.new(name); me.from_pydata(pts, edges, []); o = bpy.data.objects.new(name, me); wc.objects.link(o); return o
cr = [(math.cos(a) * .9, .5 + math.sin(a) * .9, 0) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]; wf = widget('WGT_foot', cr, [(i, (i + 1) % 24) for i in range(24)])
wp = widget('WGT_pole', [(-.4, 0, 0), (.4, 0, 0), (0, -.4, 0), (0, .4, 0), (0, 0, -.4), (0, 0, .4)], [(0, 1), (2, 3), (4, 5)])
cc, cd, cl = arm.collections.new('Foot controls (IK)'), arm.collections.new('Body, head, tail'), arm.collections.new('Leg bones (driven)')
for b in arm.bones:
    (cc if b.name.startswith(('ctrl_', 'pole_')) else cl if b.name.startswith(('upper_arm', 'forearm', 'hand', 'thigh', 'shin', 'foot')) else cd).assign(b)
    if b.name.startswith('ctrl_'): rig.pose.bones[b.name].custom_shape = wf; b.color.palette = 'THEME03'
    if b.name.startswith('pole_'): rig.pose.bones[b.name].custom_shape = wp; b.color.palette = 'THEME04'
bpy.context.view_layer.layer_collection.children['Widgets'].exclude = True; arm.display_type = 'OCTAHEDRAL'; rig.show_in_front = True
# ------------------------------------------------ walk loop
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walk.py')).read())
make_walk(rig, LEGS)
bpy.ops.object.mode_set(mode='OBJECT')
# ------------------------------------------------ save and export
studio(); g = bpy.data.objects['ground']; cam = new_cam(); cam_look(cam, *VIEWS['q']); cycles(64, (1280, 960)); bpy.data.objects['Cam'].name = 'PreviewCam'
pc = bpy.data.collections.new('Preview (not exported)'); sc.collection.children.link(pc)
for o in list(sc.collection.objects):
    if o not in (rig, ob): pc.objects.link(o); sc.collection.objects.unlink(o)
for i in bpy.data.images:
    if i.source == 'FILE': i.pack()
sc.frame_start, sc.frame_end = 0, FRAMES - 1; sc.frame_set(0)
# export covers one extra frame (identical to the first) so the clip closes on itself
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.frame_end = FRAMES
bpy.ops.export_scene.gltf(filepath=OUT + 'gecko.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=True, export_animation_mode='ACTIONS', export_def_bones=True, export_force_sampling=True,
    export_frame_range=False, export_anim_slide_to_zero=True, export_optimize_animation_size=True, export_skins=True, export_all_influences=False, export_morph=False, export_image_format='AUTO', export_cameras=False, export_lights=False, export_extras=False, export_tangents=True)
for scr in bpy.data.screens:                           # opens textured, framed on the character
    for ar in scr.areas:
        if ar.type == 'VIEW_3D':
            sp = ar.spaces.active; sp.shading.type = 'MATERIAL'; r3 = sp.region_3d; r3.view_perspective = 'PERSP'; r3.view_location = (0, .03, .18); r3.view_distance = 1.9; r3.view_rotation = Euler((math.radians(72), 0, math.radians(-38)), 'XYZ').to_quaternion()
rig.show_in_front = False; cl.is_visible = False
sc.frame_end = FRAMES - 1; bpy.ops.wm.save_as_mainfile(filepath=OUT + 'gecko.blend', compress=True); print('SAVED', os.path.getsize(OUT + 'gecko.glb'), os.path.getsize(OUT + 'gecko.blend'))
