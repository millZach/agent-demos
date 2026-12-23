"""Looking at the rabbit.  blg src/rabbit/view.py -- <mode> <out dir> <frames a,b-cxd> [--spp n] [--res WxH] [--cam back|side|front|film] [--file rabbit] [--crop half-width half-height] [--exp x]
look : close pictures in plain lamplight, camera moves with the animal
film : the real shot (film_t12_2160_2399.blend), a window of the 2560x1440 picture that follows the animal (or --full)"""
import bpy, sys, os, time, json, math
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view as wcv
R = '/root/work/alice'; a = sys.argv[sys.argv.index('--') + 1:]; mode, out, spec = a[:3]; opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
fr = []
for p in spec.split(','):
    if '-' in p: x, y = p.split('-'); y, st = (y.split('x') + ['1'])[:2]; fr += range(int(x), int(y) + 1, int(st))
    else: fr.append(int(p))
F = f'{R}/assets/' + opt('--file', 'rabbit') + '.blend'; os.makedirs(out, exist_ok=True); dbg = np.load(f'{R}/cache/rabbit/' + ('test_body' if 'test' in F else 'body') + '_dbg.npz'); PEL = dbg['pel']
W, H = map(int, opt('--res', '640x640').split('x')); spp = int(opt('--spp', 48))
if mode == 'film': bpy.ops.wm.open_mainfile(filepath=R + '/build/sec/' + opt('--sec', 'film_t16_2160_2399') + '.blend')
if mode == 'film':
    for o in list(bpy.data.objects):
        if o.name.startswith('RBT_'): bpy.data.objects.remove(o)
else: bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; sc.render.fps = 60
with bpy.data.libraries.load(F) as (s, d): d.collections = ['RBT_rabbit']
C = d.collections[0]; sc.collection.children.link(C)
pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
for q in pf.devices: q.use = q.type == 'OPTIX'
cy.device = 'GPU'; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'
if mode == 'film':
    e = bpy.data.objects.new('RBT_at_passage', None); sc.collection.objects.link(e); e.matrix_world = bpy.data.objects['I_ERT_passage'].matrix_world
    for o in C.objects:
        if o.parent is None: o.parent = e
    if 'passer' in bpy.data.objects: bpy.data.objects['passer'].hide_render = True; bpy.data.objects['passer'].animation_data_clear()
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2560, 1440, 100; sc.render.use_motion_blur = '--noblur' not in a
    TX = R + '/cache/tx'; bpy.context.preferences.filepaths.texture_cache_directory = TX; sc.render.use_texture_cache = True; sc.render.use_auto_generate_texture_cache = True; cy.texture_limit_render = 'OFF'
    sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 4300; sc.view_settings.exposure = float(opt('--exp', 1.2))
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
else:
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.use_motion_blur = '--blur' in a; sc.view_settings.exposure = float(opt('--exp', 0)); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .30, .33, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .25
    if '--corner' not in a and 'RBT_corner' in bpy.data.objects: bpy.data.objects['RBT_corner'].hide_render = True
    me = bpy.data.meshes.new('fl'); Z = np.load(R + '/cache/rabbit/floor.npz'); xs, ys, HH = Z['xs'][::2], Z['ys'][::2], Z['H'][::2, ::2]; X, Y = np.meshgrid(xs, ys); n, m = len(xs), len(ys); i = np.arange(n - 1)[None] + np.arange(m - 1)[:, None] * n; i = i.ravel(); me.from_pydata(np.stack([X, Y, HH], -1).reshape(-1, 3).tolist(), [], np.stack([i, i + 1, i + n + 1, i + n], 1).tolist()); fo = bpy.data.objects.new('fl', me); sc.collection.objects.link(fo)
    mt = bpy.data.materials.new('fl'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .085, .07, 1); ck = mt.node_tree.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 10; tc = mt.node_tree.nodes.new('ShaderNodeTexCoord'); mt.node_tree.links.new(tc.outputs['Object'], ck.inputs[0]); ck.inputs[1].default_value = (.13, .11, .09, 1); ck.inputs[2].default_value = (.08, .07, .06, 1); mt.node_tree.links.new(ck.outputs[0], mt.node_tree.nodes['Principled BSDF'].inputs[0]); me.materials.append(mt)
    lamps = []
    for dx, dy, dz, p in ((-.5, 1.3, 1.9, 30), (.3, -1.3, 1.9, 34)): l = bpy.data.lights.new('l', 'POINT'); l.energy = p; l.color = (1, .72, .45); l.shadow_soft_size = .05; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); lamps.append((o, Vector((dx, dy, dz))))
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
CAMS = dict(back=((-.05, -2.6, .62), 68), side=((-2.6, -.15, .40), 68), front=((.9, 2.3, .5), 66), quarter=((-1.5, -2.1, .55), 68), close=((-.25, -1.2, .52), 62), rq=((1.3, -1.6, .5), 100), ql=((-1.0, -2.2, .6), 100), bk=((-.05, -2.6, .60), 105), sd=((-2.6, -.1, .40), 105), film=((-.25, -11., .95), 380))
LM = float(opt('--lamp', 1)); lo = bpy.data.objects['RBT_lantern__light']
if LM != 1:
    for fc in lo.data.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points: k.co[1] *= LM
for o in bpy.data.objects:
    if mode == 'film' and o.type == 'LIGHT' and o.data: print('LIGHT', o.name, round(o.data.energy, 2), round(o.data.shadow_soft_size, 3))
cs = opt('--cam', 'back').split(',')
for f in fr:
    sc.frame_set(f); p = PEL[min(max(f - 2220, 0), len(PEL) - 1)]
    for c in (cs if mode != 'film' else ['film']):
        t0 = time.time()
        if mode == 'film':
            if '--sharp' in a:
                dd = sc.camera.data; dd.dof.focus_object = None; dd.animation_data and [dd.animation_data.drivers.remove(q) for q in list(dd.animation_data.drivers)]
                if dd.animation_data: dd.animation_data.action = None
                dd.dof.focus_distance = (bpy.data.objects['I_ERT_passage'].matrix_world @ Vector((p[0], p[1], .35)) - sc.camera.matrix_world.translation).length
            if '--full' not in a:
                M = bpy.data.objects['I_ERT_passage'].matrix_world; hw, hh = W / 2 / 2560, H / 2 / 1440; q = wcv(sc, sc.camera, M @ Vector((p[0], p[1], .30))); cx = round(min(max(q.x, hw), 1 - hw) * 2560) / 2560; cyy = round(min(max(q.y, hh), 1 - hh) * 1440) / 1440
                if opt('--fix'): cx, cyy = [float(z) for z in opt('--fix').split(',')]
                sc.render.use_border = True; sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = cx - hw, cx + hw, cyy - hh, cyy + hh
        else:
            v, lens = CAMS[c]; g = Vector((p[0], p[1], 0)); cam.location = g + Vector(v); d = g + Vector((0, 0, .31)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens * float(opt('--zoom', 1)); cd.sensor_width = 36
            for o, q in lamps: o.location = g + q
        fn = f'{out}/{f:05d}' + ('' if len(cs) == 1 else '_' + c) + '.png'; sc.render.filepath = fn; bpy.ops.render.render(write_still=True); print('FRAME', f, c, round(time.time() - t0, 1), flush=True)
sys.stdout.flush(); os._exit(0)
