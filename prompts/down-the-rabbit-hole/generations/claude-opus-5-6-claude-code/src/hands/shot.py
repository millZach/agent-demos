"""Pictures of the hands.  shot.py out.png --clip rest --frame 60 --light lamp|sky|soft [--cam eye|x,y,z,tx,ty,tz] [--lens 28] [--res 960x540] [--spp 48] [--frames 1,60,120 (strip)] [--jar] [--file f]"""
import bpy, sys, os, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(argv[0]); opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(opt('--file', 'assets/hands.blend'))); sc = bpy.context.scene
clip = opt('--clip', 'rest'); rig = bpy.data.objects['HND_rig']; rig.animation_data.action = bpy.data.actions['HND_' + clip]; jar = bpy.data.objects['HND_jar_target']
if '--jar' in argv:
    if 'HND_%s__jar' % clip in bpy.data.actions: jar.animation_data_create().action = bpy.data.actions['HND_%s__jar' % clip]
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.041, depth=.105, location=(0, 0, .0525)); j = bpy.context.object; j.parent = jar
    bv = j.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 4; bpy.ops.object.shade_smooth_by_angle()
    m = bpy.data.materials.new('J'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.45, .42, .36, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .25; j.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=.05, location=(0, -.0416, .055), rotation=(math.pi / 2, 0, 0)); q = bpy.context.object; q.parent = jar
    m = bpy.data.materials.new('Q'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.62, .55, .42, 1); q.data.materials.append(m)
ST = [bpy.data.objects['HND_sleeve_' + x] for x in 'RL']; SLV = {}; mb = bpy.data.materials.new('BLUE'); mb.use_nodes = True; pb = mb.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (.012, .076, .5, 1); pb.inputs['Roughness'].default_value = .86; pb.inputs['Sheen Weight'].default_value = .18
for x in ST: x.data.materials[0] = mb
if os.path.exists('assets/sleeves.blend'):
    with bpy.data.libraries.load(os.path.abspath('assets/sleeves.blend')) as (a_, b_): b_.objects = [x for x in a_.objects if x.startswith('SLV_') and x[-2:] in ('_R', '_L')]
    for x in b_.objects:
        if x: sc.collection.objects.link(x); x.hide_render = True; SLV.setdefault(x.name[4:-2], []).append(x)


def dress(cl):
    real = SLV.get(cl, []) if '--standin' not in argv else []
    for v_ in SLV.values():
        for x in v_: x.hide_render = x not in real
    for x in ST: x.hide_render = x.hide_viewport = bool(real)


dress(clip)
if '--nopress' in argv:
    for x in 'RL': bpy.data.objects['HND_hand_' + x].data.shape_keys.key_blocks['press'].mute = True
if '--clay' in argv:
    k_ = bpy.data.materials.new('CLAY'); k_.use_nodes = True; k_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.5, .5, .5, 1)
    for x in 'RL':
        for i in range(2): bpy.data.objects['HND_hand_' + x].data.materials[i] = k_
W, H = map(int, opt('--res', '960x540').split('x')); lens = float(opt('--lens', '28')); light = opt('--light', 'lamp'); cam = opt('--cam', 'eye')
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = lens; c.clip_start = .005
if cam == 'eye': co.rotation_euler = (math.pi / 2 + math.radians(float(opt('--pitch', '0'))), 0, math.pi)
else:
    p = list(map(float, cam.split(','))); co.location = p[:3]; co.rotation_euler = (Vector(p[3:]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler()


def lamp(loc, size, w, col):
    l = bpy.data.lights.new('l', 'POINT'); l.shadow_soft_size = size; l.energy = w; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; sc.collection.objects.link(o)


wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']
L = opt('--at'); L = tuple(map(float, L.split(','))) if L else (-.42, -.62, .28)
if light == 'lamp': bg.inputs[0].default_value = (.010, .011, .014, 1); lamp(L, .018, float(opt('--watt', '9')), (1., .68, .38)); lamp((.9, -1.0, .5), .05, 3., (1., .66, .36))
elif light == 'sky':
    bg.inputs[0].default_value = (.05, .06, .075, 1); bpy.ops.mesh.primitive_circle_add(vertices=64, radius=float(opt('--hole', '1.1')), fill_type='NGON', location=(0, -3.2, .35), rotation=(math.pi / 2, 0, 0)); s = bpy.context.object
    m = bpy.data.materials.new('S'); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.80, .90, 1., 1); e.inputs[1].default_value = float(opt('--sky', '9')); nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); s.data.materials.append(m)
else: bg.inputs[0].default_value = (.55, .57, .6, 1); lamp((-.5, .1, .7), .15, 9., (1, .95, .88))
DISC = []


def film(name):
    """light like the film has at that clip; gaze frame, her left is +X"""
    for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    for o in DISC: o.hide_render = name != 'reach'
    B = lambda *q: setattr(bg.inputs[0], 'default_value', (*q, 1)); warm = (1., .66, .36)
    if name == 'reach':                                            # bright sky at the top of the shaft, brown light back from the earth walls
        B(.050, .036, .024)
        if not DISC:
            bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.0, fill_type='NGON', location=(.25, -3.6, .75), rotation=(math.pi / 2, 0, 0)); s = bpy.context.object; DISC.append(s)
            m = bpy.data.materials.new('S'); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.80, .90, 1., 1); e.inputs[1].default_value = 14; nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); s.data.materials.append(m)
        lamp((-.7, .25, .5), .30, 5., (1., .74, .50))
    elif name == 'jar': B(.012, .012, .014); lamp((.52, -.22, .16), .015, 9., warm); lamp((-.45, .10, .15), .05, 2.6, warm)
    elif name == 'rest': B(.012, .012, .015); lamp((.55, -.45, -.62), .02, 7., warm); lamp((.30, .25, .30), .05, 11., warm); lamp((-1.0, -.7, -.9), .02, 5., warm)
    elif name == 'drift': B(.030, .042, .070); lamp((.5, -.9, .9), .25, 16., (.55, .72, 1.)); lamp((-.9, -.5, -.3), .05, 3., (1., .70, .42))
    elif name == 'back': B(.030, .030, .034); lamp((.42, -.62, .30), .05, 11., warm); lamp((-.6, .1, .6), .2, 6., (1., .85, .7))
    elif name == 'brace': B(.014, .012, .012); lamp((.15, -1.15, .10), .03, 17., warm); lamp((-.6, .1, .4), .10, 2., warm)


sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = int(opt('--spp', '48')); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--ev', '0')); sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'
if '--views' in argv:                                            # name@clip@frame@x,y,z,tx,ty,tz@lens ; ...   several pictures from one start
    for q in opt('--views').split(';'):
        nm, cl, f, cm, ln, *fl = q.split('@'); film(fl[0]) if fl else None; rig.animation_data.action = bpy.data.actions['HND_' + cl]
        if 'HND_%s__jar' % cl in bpy.data.actions: jar.animation_data_create().action = bpy.data.actions['HND_%s__jar' % cl]
        dress(cl)
        for x in jar.children: x.hide_render = cl != 'take_jar'
        sc.frame_set(int(f)); c.lens = float(ln)
        if cm.startswith('eye'): co.location = (0, 0, 0); co.rotation_euler = (math.pi / 2 + math.radians(float(cm[3:] or 0)), 0, math.pi)
        else:
            p = list(map(float, cm.split(','))); co.location = p[:3]; co.rotation_euler = (Vector(p[3:]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler()
        t = time.time(); sc.render.filepath = os.path.join(out, nm + '.png'); bpy.ops.render.render(write_still=True); print('SHOT', nm, '%.1f s' % (time.time() - t), flush=True)
    sys.exit()
fr = [int(x) for x in opt('--frames', opt('--frame', '1')).split(',')]
if '--dof' in argv: c.dof.use_dof = True; c.dof.focus_distance = float(opt('--dof')); c.dof.aperture_fstop = 5.6
for i, f in enumerate(fr):
    t = time.time(); sc.frame_set(f); sc.render.filepath = out if len(fr) == 1 else out[:-4] + '_%03d.png' % f; bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, '%.1f s' % (time.time() - t))
if len(fr) > 1:
    import numpy as np
    A = []
    for f in fr:
        p = out[:-4] + '_%03d.png' % f; im = bpy.data.images.load(p); x = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(x); A.append(x.reshape(H, W, 4)); os.remove(p)
    nc = int(opt('--cols', str(min(3, len(A))))); rows = []
    while len(A) % nc: A.append(np.zeros_like(A[0]))
    for i in range(0, len(A), nc): rows.append(np.concatenate(A[i:i + nc], 1))
    S = np.concatenate(rows[::-1], 0); im = bpy.data.images.new('s', S.shape[1], S.shape[0]); im.pixels.foreach_set(S.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save(); print('STRIP', out)
