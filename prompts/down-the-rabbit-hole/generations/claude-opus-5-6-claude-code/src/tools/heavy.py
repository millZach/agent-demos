"""heavy.py <blend> [n] : the heaviest meshes and pictures of a file, and how much each asset family carries"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); n = int(a[1]) if len(a) > 1 else 30
L = sorted(((len(m.loops) - 2 * len(m.polygons), m.name, len(m.uv_layers) + len(m.color_attributes), len(m.vertices)) for m in bpy.data.meshes), reverse=True); print('meshes', len(L), 'tris', sum(x[0] for x in L) / 1e6)
for x in L[:n]: print(f'{x[0] / 1e3:8.0f}k  {x[1]}  uv/col {x[2]}')
fam = {}
for x in L: fam[x[1][:7]] = fam.get(x[1][:7], 0) + x[0]
print({k: round(v / 1e6, 2) for k, v in sorted(fam.items(), key=lambda q: -q[1])[:16]})
P = sorted(((min(1, (2048 / max(i.size[0], i.size[1], 1)) ** 2) * i.size[0] * i.size[1] / 1e6 * (4 if i.is_float else 1), i.name, tuple(i.size), i.is_float, i.depth) for i in bpy.data.images if i.users), reverse=True)
print('pictures', len(P), 'Mpx', round(sum(p[0] for p in P)), 'float', sum(p[3] for p in P)); [print(p) for p in P[:8]]; sys.stdout.flush(); os._exit(0)
