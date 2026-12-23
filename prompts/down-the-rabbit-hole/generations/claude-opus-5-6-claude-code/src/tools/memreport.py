"""memreport.py -- <film.blend>: how much memory pictures and meshes take, by asset family"""
import bpy, sys, collections, os
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[sys.argv.index('--') + 1]))
fam = lambda i: os.path.basename(i.library.filepath) if i.library else 'film'
I = collections.Counter(); M = collections.Counter(); T = collections.Counter(); big = []
for im in bpy.data.images:
    if im.source != 'FILE': continue
    w, h = im.size
    b = w * h * (4 if not im.is_float else 16); I[fam(im)] += b; big.append((b, f'{w}x{h}', fam(im), bpy.path.abspath(im.filepath, library=im.library)))
for me in bpy.data.meshes: M[fam(me)] += len(me.vertices); T[fam(me)] += sum(1 for _ in ()) + len(me.loops) - 2 * len(me.polygons)
print('PICTURES MB', {k: round(v / 1e6) for k, v in I.most_common()}, 'total', round(sum(I.values()) / 1e6))
print('TRIANGLES thousands', {k: round(v / 1e3) for k, v in T.most_common()}, 'total', round(sum(T.values()) / 1e3))
for b, s, f, p in sorted(big, reverse=True)[:45]: print(f'{b / 1e6:7.0f} MB {s:>11} {f:16} {p.replace("/root/work/alice/", "")}')
import resource; print('RAM now MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
