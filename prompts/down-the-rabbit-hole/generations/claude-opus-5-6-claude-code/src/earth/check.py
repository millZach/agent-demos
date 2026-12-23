"""Open the delivered file from another folder and check it. bl check.py"""
import bpy, os, sys
os.chdir('/tmp')
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/earth.blend')
bad = [(i.name, i.filepath) for i in bpy.data.images if i.source == 'FILE' and (not i.filepath.startswith('/root/work/alice/tex/') or not os.path.exists(i.filepath))]
print('IMAGES', len(bpy.data.images), 'BAD', bad)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load('/root/work/alice/assets/earth.blend', link=False) as (a, b):
    b.collections = list(a.collections)
bad = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not os.path.exists(bpy.path.abspath(i.filepath))]
print('APPENDED', len(bpy.data.collections), 'collections, images', len(bpy.data.images), 'BAD', bad)
