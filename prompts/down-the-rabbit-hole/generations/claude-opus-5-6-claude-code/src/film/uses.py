"""bl uses.py -- <film.blend> <list.txt> : every outside file the film needs (cloth, rabbit, textures, linked models), one path a line; says what is missing"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); s = set()
for c in bpy.data.cache_files: s.add(bpy.path.abspath(c.filepath))
for l in bpy.data.libraries: s.add(bpy.path.abspath(l.filepath))
for i in bpy.data.images:
    if i.source in ('FILE', 'SEQUENCE', 'TILED') and i.filepath and not i.packed_file: s.add(bpy.path.abspath(i.filepath, library=i.library))
for f in bpy.data.fonts:
    if f.filepath not in ('', '<builtin>'): s.add(bpy.path.abspath(f.filepath, library=f.library))
s = sorted(os.path.normpath(x) for x in s); miss = [x for x in s if not os.path.exists(x)]; root = '/root/work/alice/'
open(a[1], 'w').write('\n'.join(x[len(root):] if x.startswith(root) else x for x in s) + '\n')
size = {}
for x in s:
    if os.path.exists(x): k = '/'.join(x.replace(root, '').split('/')[:2]); size[k] = size.get(k, 0) + os.path.getsize(x)
print('USES', len(s), 'files,', round(sum(size.values()) / 1e6), 'MB; missing', len(miss), miss[:10]); print('USES by folder', {k: round(v / 1e6) for k, v in sorted(size.items(), key=lambda q: -q[1])[:24]}); print('USES outside the project', [x for x in s if not x.startswith(root)][:10])
