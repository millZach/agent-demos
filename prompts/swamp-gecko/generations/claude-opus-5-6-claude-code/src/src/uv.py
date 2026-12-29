import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh; from lib_bl import *
W = '/path/to/gecko/work/'
reset(); ob, d = mesh_from_npz(W + 'mesh.npz'); me = ob.data; seams = {(min(a, b), max(a, b)) for a, b in d['seams'].tolist()}
for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in seams
me.uv_layers.new(name='UVMap'); bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', margin=.004); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
# islands -> per-part density
F = [list(p.vertices) for p in me.polygons]; e2 = {}; par = list(range(len(F)))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for i, f in enumerate(F):
    for a, b in zip(f, f[1:] + f[:1]):
        k = (min(a, b), max(a, b))
        if k in seams: continue
        if k in e2: par[find(i)] = find(e2[k])
        else: e2[k] = i
isl = {}
for i in range(len(F)): isl.setdefault(find(i), []).append(i)
uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); fp = d['fpart']; P = d['P']
dens = {'head': 1.28, 'jaw': 1.28, 'eye': 1.55, 'lid': 1.25, 'mouth': .5, 'lip': 1.1, 'tongue': .8, 'legf': .95, 'legh': .95, 'torso': 1.0, 'tail': 1.05}
rep = []
for k, fs in isl.items():
    parts = [str(fp[i]) for i in fs]; main = max(set(parts), key=parts.count); s = next(v for q, v in dens.items() if main.startswith(q))
    cz = np.mean([P[F[i]].mean(0)[2] for i in fs])
    if main.startswith('leg') and cz < .016: s = .72; main += '(sole)'
    li = np.concatenate([np.arange(me.polygons[i].loop_start, me.polygons[i].loop_start + me.polygons[i].loop_total) for i in fs]); c = uv[li].mean(0); uv[li] = c + (uv[li] - c) * s; rep.append((main, len(fs)))
me.uv_layers[0].data.foreach_set('uv', uv.ravel()); print('ISLANDS', len(isl), rep)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0035, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
me.uv_layers[0].data.foreach_get('uv', x := np.zeros(len(me.loops) * 2)); uv = x.reshape(-1, 2)
me.calc_tangents(uvmap='UVMap'); me.calc_loop_triangles(); n = len(me.loops)
T = np.zeros(n * 3); me.loops.foreach_get('tangent', T); B = np.zeros(n); me.loops.foreach_get('bitangent_sign', B); N = np.zeros(n * 3); me.loops.foreach_get('normal', N); VI = np.zeros(n, int); me.loops.foreach_get('vertex_index', VI)
tl = np.array([t.loops[:] for t in me.loop_triangles]); tp = np.array([t.polygon_index for t in me.loop_triangles])
a = uv[tl]; ar = .5 * np.abs(np.cross(np.c_[a[:, 1] - a[:, 0], np.zeros(len(a))], np.c_[a[:, 2] - a[:, 0], np.zeros(len(a))])[:, 2]); sg = np.cross(np.c_[a[:, 1] - a[:, 0], np.zeros(len(a))], np.c_[a[:, 2] - a[:, 0], np.zeros(len(a))])[:, 2]
q = P[VI[tl]]; A3 = .5 * np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
print('UV fill %.3f  area %.3f m2  flipped uv tris %d  zero-area %d  range %s %s' % (ar.sum(), A3.sum(), (sg < 0).sum(), (ar < 1e-9).sum(), uv.min(0), uv.max(0)))
np.savez(W + 'uv.npz', uv=uv, T=T.reshape(-1, 3), B=B, N=N.reshape(-1, 3), vi=VI, tl=tl, tp=tp)
from PIL import Image, ImageDraw
im = Image.new('RGB', (1024, 1024), 'white'); dr = ImageDraw.Draw(im); cols = {'head': '#4a7', 'jaw': '#7a4', 'tail': '#a74', 'torso': '#47a', 'eye': '#fa3', 'lid': '#c5c', 'mouth': '#e66', 'lip': '#c33', 'tongue': '#f8a', 'legf': '#68c', 'legh': '#48b'}
for t, p in zip(tl, tp): dr.polygon([(u * 1024, (1 - v) * 1024) for u, v in uv[t]], fill=next(c for k, c in cols.items() if str(fp[p]).startswith(k)), outline='#333')
im.save(W + 'uv.png')
