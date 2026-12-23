"""probe.py -- <blend> <frame> <x0,y0,x1,y1 of a 2560x1440 picture> <out dir> : the same patch again and again with one thing changed"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cy = sc.cycles; f = int(a[1]); x0, y0, x1, y1 = map(int, a[2].split(',')); out = a[3]; os.makedirs(out, exist_ok=True)
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
r = sc.render; cy.device = 'GPU'; bpy.context.preferences.filepaths.texture_cache_directory = '/root/work/alice/cache/tx'; r.use_texture_cache = True; cy.texture_limit_render = 'OFF'
r.resolution_x, r.resolution_y = 2560, 1440; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 2560, x1 / 2560, 1 - y1 / 1440, 1 - y0 / 1440
cy.samples = 128; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; r.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.3; sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 3700; sc.frame_set(f)
def shot(n): t = time.time(); r.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True); print('PROBE', n, round(time.time() - t, 1), flush=True)
want = a[4].split(',') if len(a) > 4 else ['asis', 'notx', 'noblur', 'nodenoise', 'nofill', 'nobump', 'nocast']
L = [o for o in sc.objects if o.type == 'LIGHT']
if 'asis' in want: shot('asis')
if 'notx' in want: r.use_texture_cache = False; cy.texture_limit_render = '2048'; shot('notx'); r.use_texture_cache = True; cy.texture_limit_render = 'OFF'
if 'pack' in want:         # the skin's height map outside the texture cache
    for im in list(bpy.data.images):
        if im.name.startswith('HND_height'):
            print('PACK before', im.name, im.library, im.packed_file is not None, flush=True)
            loc = bpy.data.images.load(bpy.path.abspath(im.filepath, library=im.library)); loc.colorspace_settings.name = 'Non-Color'; loc.pack(); im.user_remap(loc); print('PACK after', loc.users, im.users, flush=True)
    shot('pack')
if 'noblur' in want: r.use_motion_blur = False; shot('noblur'); r.use_motion_blur = True
if 'nodenoise' in want: cy.use_denoising = False; cy.samples = 512; shot('nodenoise'); cy.use_denoising = True; cy.samples = 128
if 'nofill' in want: o = bpy.data.objects['fill']; o.hide_render = True; o.animation_data and o.animation_data_clear(); shot('nofill'); o.hide_render = False
if 'nocast' in want:         # lamps cast no shadow of themselves
    n = 0
    for o in bpy.data.objects:
        if o.name.startswith('LMP_') and o.type == 'MESH' and o.library is None: o.visible_shadow = False; n += 1
    print('lamp parts', n); shot('nocast')
if 'nobump' in want:
    for m in bpy.data.materials:
        if m.name.startswith('HND') and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == 'BUMP': nd.inputs['Strength'].default_value = 0; [m.node_tree.links.remove(l) for l in list(nd.inputs['Strength'].links)]
                if nd.type == 'OUTPUT_MATERIAL': [m.node_tree.links.remove(l) for l in list(nd.inputs['Displacement'].links)]
    shot('nobump')
sys.stdout.flush(); os._exit(0)
