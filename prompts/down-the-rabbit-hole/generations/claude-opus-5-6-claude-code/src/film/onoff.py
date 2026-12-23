"""How much does the picture jump when something is switched on or off out of sight? The same frame, once with it and once without it.
onoff.py -- <section.blend> <out dir> <frame:name:pattern+pattern,frame:name:pattern,...>   (patterns of object names, such as LMP_*_H1)"""
import bpy, sys, os, fnmatch
argv = sys.argv[sys.argv.index('--') + 1:]; blend, out, spec = argv[:3]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene; cy = sc.cycles; vl = bpy.context.view_layer
sc.render.resolution_x, sc.render.resolution_y = 640, 360; cy.samples = 160; cy.adaptive_threshold = 0.01; sc.render.use_motion_blur = False
TX = '/root/work/alice/cache/tx'; bpy.context.preferences.filepaths.texture_cache_directory = TX; sc.render.use_texture_cache = True; sc.render.use_auto_generate_texture_cache = True; cy.texture_limit_render = 'OFF'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
cy.device = 'GPU'; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True
im = sc.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'; os.makedirs(out, exist_ok=True)


def free(o):
    ad = o.animation_data
    if not ad or not ad.action: return
    for la in ad.action.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in list(cb.fcurves):
                    if fc.data_path in ('hide_render', 'hide_viewport'): cb.fcurves.remove(fc)


for part in spec.split(','):
    f, tags, pat = part.split(':'); f = int(f); O = [o for o in sc.objects if any(fnmatch.fnmatchcase(o.name, t) for t in pat.split('+'))]
    if all(os.path.exists(f'{out}/{f:05d}_{tags}_{s_}.exr') for s_ in ('on', 'off')): continue
    for o in O:
        if o.animation_data and o.animation_data.action: o.animation_data.action = o.animation_data.action.copy()
        free(o)
    for state in ('on', 'off'):
        for o in O: o.hide_render = state == 'off'; o.hide_viewport = False
        sc.frame_set(f); sc.render.filepath = f'{out}/{f:05d}_{tags}_{state}.exr'; bpy.ops.render.render(write_still=True); print('ONOFF', f, tags, state, [o.name for o in O], flush=True)
sys.stdout.flush(); os._exit(0)
