"""Render frames of film.blend.
shoot.py -- <film.blend> <out dir> <frames: 12,40-60x2 or 8.5s,15s> [--res 1280x720] [--spp 64] [--png] [--noblur] [--thr 0.02]
Writes linear half-float EXR (colour + depth) or, with --png, an AgX picture for looking at.
"""
import bpy, sys, os, math, time
argv = sys.argv[sys.argv.index('--') + 1:]
blend, out, spec = argv[:3]


def opt(n, d=None): return argv[argv.index(n) + 1] if n in argv else d


bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene; cy = sc.cycles
if '--asbuilt' not in argv: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import repair; repair.apply()
W, H = map(int, opt('--res', '1280x720').split('x')); sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
cy.texture_limit_render = opt('--tex', cy.texture_limit_render); cy.samples = int(opt('--spp', '64')); cy.adaptive_threshold = float(opt('--thr', '0.02')); sc.render.use_motion_blur = '--noblur' not in argv
TX = '/root/work/alice/cache/tx'
if '--notx' not in argv and os.path.isdir(TX):      # texture tiles on demand, at the resolution the picture needs: less memory, cleaner filtering
    bpy.context.preferences.filepaths.texture_cache_directory = TX; sc.render.use_texture_cache = True; sc.render.use_auto_generate_texture_cache = True; cy.texture_limit_render = opt('--tex', 'OFF')
gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'
sc.render.use_persistent_data = '--persist' in argv      # keeps what has not moved from one frame to the next
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'; cy.denoising_quality = 'HIGH'
for o in opt('--hide', '').split(','):
    if o and o in bpy.data.collections: bpy.data.collections[o].hide_render = True
frames = []
for part in spec.split(','):
    if part.endswith('s'): frames.append(int(round(float(part[:-1]) * sc.render.fps)))
    elif '-' in part:
        a, b = part.split('-'); st = 1
        if 'x' in b: b, st = b.split('x')
        frames += list(range(int(a), int(b) + 1, int(st)))
    else: frames.append(int(part))
os.makedirs(out, exist_ok=True); png = '--png' in argv; im = sc.render.image_settings
vl = bpy.context.view_layer; vl.use_pass_mist = not png; vl.use_pass_z = not png      # two readings of the distance: averaged, and from the first ray (clean behind glass)
if png:
    im.file_format = 'PNG'; im.color_depth = '8'; sc.view_settings.view_transform = 'AgX'
    sc.view_settings.use_white_balance = True
else:
    im.media_type = 'MULTI_LAYER_IMAGE' if hasattr(im, 'media_type') else im.media_type; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
for f in frames:
    dst = f'{out}/{f:05d}.' + ('png' if png else 'exr')
    if '--keep' in argv and os.path.exists(dst) and os.path.getsize(dst) > 1000: continue
    t0 = time.time(); sc.frame_set(f)
    if png:
        t = f / sc.render.fps; import numpy as np
        sc.view_settings.white_balance_temperature = float(np.interp(t, [2.5, 6], [6500, 4300])); sc.view_settings.exposure = float(opt('--exp', str(np.interp(t, [0, 2, 5, 13, 16, 29, 31, 35, 37], [-1.6, -1.0, 0.8, 0.8, 0.9, 0.9, 1.6, 1.6, 1.2]))))
        try: sc.view_settings.look = 'AgX - Medium High Contrast'
        except Exception: pass
    sc.render.filepath = dst[:-4] + '.part.' + dst[-3:]; bpy.ops.render.render(write_still=True); os.replace(sc.render.filepath, dst)
    print(f'FRAME {f} t={f / sc.render.fps:.2f} {time.time() - t0:.1f}s', flush=True)
sys.stdout.flush(); os._exit(0)     # Blender 5.2.1 sometimes aborts while freeing memory at exit, after everything is saved
