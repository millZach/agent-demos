"""cloth_probe.py -- <blend> <out dir> <frame:x0,y0,x1,y1[:f-number[:focus m]];...> <variant,...> : patches of a 2560x1440 picture, again and again with one thing changed
variants (they add up): asis (film's own lens), stop (given f-number), creases, weave"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cy = sc.cycles; out = a[1]; os.makedirs(out, exist_ok=True)
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
r = sc.render; cy.device = 'GPU'; bpy.context.preferences.filepaths.texture_cache_directory = '/root/work/alice/cache/tx'; r.use_texture_cache = True; r.use_auto_generate_texture_cache = True; cy.texture_limit_render = 'OFF'
r.resolution_x, r.resolution_y = 2560, 1440; r.use_border = r.use_crop_to_border = True
cy.samples = 192; cy.adaptive_threshold = .015; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'; cy.denoising_quality = 'HIGH'
r.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'; sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 3800
sys.path.insert(0, '/root/work/alice/src/film'); import cloth
cam = sc.camera.data; lens = {}
for l in cam.animation_data.action.layers:
    for st in l.strips:
        for cb in st.channelbags:
            for fc in cb.fcurves:
                if fc.data_path in ('dof.aperture_fstop', 'dof.focus_distance'): lens[fc.data_path] = fc
S = [x.split(':') for x in a[2].split(';')]
for w in a[3].split(','):
    if w == 'creases': cloth.creases()
    if w == 'weave': cloth.weave()
    if w[0] == 'x': cloth.tune(*[float(v) for v in w[1:].split('_')])      # x2.5_1.5 = creases 2.5 times, relief 1.5 times
    if w[0] == 'k': cloth.skin(*[float(v) for v in w[1:].split('_')])      # k1.5_45_.45_.3 = 1.5 skin fields a millimetre, 45 micrometres deep, shine .45, lines tinted .3
    for s in S:
        f = int(s[0]); x0, y0, x1, y1 = map(int, s[1].split(',')); r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 2560, x1 / 2560, 1 - y1 / 1440, 1 - y0 / 1440
        for q, path in ((2, 'dof.aperture_fstop'), (3, 'dof.focus_distance')):
            lens[path].mute = w != 'asis' and len(s) > q
        sc.frame_set(f); sc.view_settings.exposure = float(os.environ.get('EV', '1.4'))
        if w != 'asis' and len(s) > 2: cam.dof.aperture_fstop = float(s[2])
        if w != 'asis' and len(s) > 3: cam.dof.focus_distance = float(s[3])
        t = time.time(); r.filepath = f'{out}/{f:05d}_{x0}_{w}.png'; bpy.ops.render.render(write_still=True); print('PROBE', f, w, 'f/%.1f' % cam.dof.aperture_fstop, 'focus %.2f' % cam.dof.focus_distance, round(time.time() - t, 1), flush=True)
sys.stdout.flush(); os._exit(0)
