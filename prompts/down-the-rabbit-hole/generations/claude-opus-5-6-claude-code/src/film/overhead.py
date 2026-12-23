"""overhead.py -- <blend> <first frame> : what one frame costs besides the light itself (1 sample), as is and with the visibility curves taken out"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cy = sc.cycles; f0 = int(a[1])
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
cy.device = 'GPU'; bpy.context.preferences.filepaths.texture_cache_directory = '/root/work/alice/cache/tx'; sc.render.use_texture_cache = True; cy.texture_limit_render = 'OFF'
sc.render.resolution_x, sc.render.resolution_y = 640, 360; cy.samples = 1; cy.use_denoising = False; sc.render.filepath = '/root/work/alice/tmp/ovh.png'; sc.render.image_settings.file_format = 'PNG'
def run(tag, n=4):
    for i in range(n):
        t = time.time(); sc.frame_set(f0 + i); t1 = time.time(); bpy.ops.render.render(write_still=False); print(f'OVH {tag} frame {f0 + i}: set {t1 - t:.2f} render {time.time() - t1:.2f}', flush=True)
def curves(o):
    ad = o.animation_data
    if not ad or not ad.action: return None
    for s in ad.action.layers[0].strips:
        cb = s.channelbag(ad.action_slot)
        if cb: return cb.fcurves
    return None
run('as is'); n = m = 0
for o in list(sc.objects):
    fc = curves(o)
    if not fc: continue
    for c in list(fc):
        if c.data_path == 'hide_render':
            on = c.evaluate(f0); same = all(c.evaluate(f0 + k) == on for k in range(5)); m += 1
            if same: fc.remove(c); n += 1; 
            if same and o.hide_render != bool(on): o.hide_render = bool(on)
print('OVH removed', n, 'of', m); run('no visibility curves', 5); sys.stdout.flush(); os._exit(0)
