"""join.py : models/lake_islands_sky.blend + models/moon_dragon.blend -> share/env.blend (they are one file in the film; split here to stay under 100 MB each)
blender -b -P env/join.py -- <models folder> <share folder>"""
import bpy, sys
M, S = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=M + '/lake_islands_sky.blend')
with bpy.data.libraries.load(M + '/moon_dragon.blend') as (a, b):
    b.objects = a.objects
for o in b.objects:
    c = 'ENV_skeleton' if o.name.startswith('sk_') else 'ENV_moon'
    if c not in bpy.data.collections:
        bpy.data.collections['ENV'].children.link(bpy.data.collections.new(c))
    bpy.data.collections[c].objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=S + '/env.blend', compress=True)
print('joined', len(bpy.data.objects), 'objects')
