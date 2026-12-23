"""txcache.py -- <blend> ... : makes the on-demand texture files (.tx) for every picture used by the files, once, on the processor"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; D = '/root/work/alice/cache/tx'; os.makedirs(D, exist_ok=True)
fp = bpy.context.preferences.filepaths; print('PATHS', [p for p in dir(fp) if 'tex' in p or 'cache' in p])
for b in a:
    t = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(b)); sc = bpy.context.scene; fp = bpy.context.preferences.filepaths
    for n in ('texture_cache_directory', 'texture_cache_path'):
        if hasattr(fp, n): setattr(fp, n, D)
    sc.render.engine = 'CYCLES'; sc.render.use_texture_cache = True
    print('PACKED', [i.name for i in bpy.data.images if i.packed_file][:20], 'of', len(bpy.data.images))
    for m in (bpy.ops.image, bpy.ops.render, bpy.ops.scene):
        if 'generate_texture_cache' in dir(m):
            print('OP', m, m.generate_texture_cache.get_rna_type().description, [p.identifier for p in m.generate_texture_cache.get_rna_type().properties]); print(m.generate_texture_cache())
    print('DONE', b, round(time.time() - t, 1), 's', len(os.listdir(D)), 'files', round(sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(D) for f in fs) / 1e9, 2), 'GB', flush=True)
sys.stdout.flush(); os._exit(0)
