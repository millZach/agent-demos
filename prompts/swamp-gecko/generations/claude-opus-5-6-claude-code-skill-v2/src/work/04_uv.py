"""Seams, unwrap, density and packing. Writes work/uv.npz (per-loop UVs in face order) and a layout picture."""
import sys, pickle; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np, bmesh
D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); V, F, TAG, FP = D['V'], D['F'], D['TAG'], D['FPART']; wipe(); TR = D['TAILRING0']
def island(f, p):
    if p != 'body':
        return p if p != 'tuck' else 'tuck' + ('L' if V[f[0]][0] > 0 else 'R')
    t = [TAG[i] for i in f]; limb = [x for x in t if x[0][:3] in ('arm', 'leg')]
    if limb:
        nm = limb[0][0]; sole = lambda x: (x[1] == 'palm' and x[2][0] in 'bs') or (x[1] == 'toe' and x[2][2] in (3, 4, 5))
        ti = {x[2][2] for x in limb if x[1] == 'toe'}                          # toe sides are strips of their own, so neighbouring toes never crowd each other
        if ti and (ti <= {2, 3} or ti <= {0, 5}): return nm + '_web'
        if len(limb) == len(f) and all(sole(x) for x in limb): return nm + '_sole'
        if all(x[1] in ('palm', 'toe') or (x[1] == 'leg' and x[2][0] == 4) for x in limb) and any(x[1] != 'leg' for x in limb): return nm + '_foot'
        return nm
    r = [x[1] for x in t if x[0] == 'skin' and isinstance(x[1], int)]
    if any(x[0] in ('lip', 'socket') for x in t) or min(r) < 8: return 'head'
    return 'tail' if min(r) >= TR + 1 else 'torso'
ISL = [island(f, p) for f, p in zip(F, FP)]
ob = mesh_from('low', V, F); me = ob.data; bpy.context.view_layer.objects.active = ob; ob.select_set(True)
edge = {frozenset(e.vertices): e for e in me.edges}; owner = {}
for f, i in zip(F, ISL):
    for a, b in zip(f, f[1:] + f[:1]): owner.setdefault(frozenset((a, b)), set()).add(i)
cut = {k for k, o in owner.items() if len(o) > 1}
isbot = lambda i: TAG[i][0] == 'skin' and ((isinstance(TAG[i][1], int) and TAG[i][1] >= 0 and TAG[i][2] == 12) or (TAG[i][1] == -1 and TAG[i][2] in ((4, 3), (5, 3)) or (TAG[i][1] == -1 and TAG[i][2] == (3, 3) and i in D['LOW'])))
isbot2 = lambda i: isbot(i) or (TAG[i][0] == 'lip' and TAG[i][1] == 'b' and TAG[i][2] == 8)
for k in owner:
    a, b = tuple(k)
    if isbot2(a) and isbot2(b): cut.add(k)
nb = {}
for k in owner: a, b = tuple(k); nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
for nm in ('armL', 'armR', 'legL', 'legR'):                         # one seam up the back inside of each leg
    col = 10
    v = next(i for i, t in enumerate(TAG) if t[0] == nm and t[1] == 'palm' and t[2] == ('b', col)); seen = {v}
    seq = [lambda t: t[1] == 'palm' and t[2] == ('t', col)] + [lambda t, l=l: t[1] == 'leg' and t[2] == (l, col) for l in (4, 3, 2, 1, 0)] + [lambda t: t[1] == 'leg' and t[2][0] == -1]
    for q in seq:
        n = [i for i in nb[v] if TAG[i][0] == nm and i not in seen and q(TAG[i])]
        if n: cut.add(frozenset((v, n[0]))); v = n[0]; seen.add(v)
    n = [i for i in nb[v] if TAG[i][0] == 'skin'][0]; cut.add(frozenset((v, n)))
for p in ('U', 'D'):                                                 # lids: free edges at both ends already, nothing to cut
    pass
for k, e in edge.items(): e.use_seam = k in cut
# tongue: cut round the sides
for k, e in edge.items():
    a, b = tuple(k)
    if TAG[a][0] == TAG[b][0] == 'tongue' and TAG[a][2] == TAG[b][2] and TAG[a][2] in (2, 6): e.use_seam = True
    if TAG[a][0] == TAG[b][0] == 'tongue' and TAG[a][1] == TAG[b][1] == 0: e.use_seam = True
    if TAG[a][0] == TAG[b][0] == 'tongue' and TAG[a][1] == TAG[b][1] == 6 and TAG[a][2] in (2, 3, 4, 5, 6) and TAG[b][2] in (2, 3, 4, 5, 6): e.use_seam = True
SEAM = {k: bool(e.use_seam) for k, e in edge.items()}; del edge
me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, iterations=60, margin=.002)
bpy.ops.object.mode_set(mode='OBJECT')
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2).astype(float); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
ls = np.array([p.loop_start for p in me.polygons]); fl = [np.arange(p.loop_start, p.loop_start + p.loop_total) for p in me.polygons]
print('order kept', all(tuple(lv[l]) == tuple(f) for l, f in zip(fl, F)))
# islands by connectivity across non-seam edges
par = list(range(len(F))); 
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
ef = {}
for k, f in enumerate(F):
    for a, b in zip(f, f[1:] + f[:1]): ef.setdefault(frozenset((a, b)), []).append(k)
for k, fs in ef.items():
    if not SEAM[k] and len(fs) == 2: par[find(fs[0])] = find(fs[1])
groups = {}
for k in range(len(F)): groups.setdefault(find(k), []).append(k)
print('islands', len(groups), sorted((ISL[g[0]], len(g)) for g in groups.values()))
def area3(f): q = V[list(f)]; return sum(np.linalg.norm(np.cross(q[i] - q[0], q[i + 1] - q[0])) / 2 for i in range(1, len(f) - 1))
def area2(l): q = uv[l]; return sum(abs(np.cross(np.r_[q[i] - q[0], 0], np.r_[q[i + 1] - q[0], 0])[2]) / 2 for i in range(1, len(l) - 1))
DENS = dict(head=1.18, torso=.92, tail=.95, mouth=.42, tuck=.35, eye=1.35, lid=.9, tongue=.8)
mir = []
for g in groups.values():
    n = ISL[g[0]]; L_ = np.concatenate([fl[k] for k in g])
    if n[:3] == 'eye':                                             # flat disc looking down the gaze, so the iris paints as circles
        for k in g:
            for l, i in zip(fl[k], F[k]): uv[l] = np.array(TAG[i][2]) * (1 if n == 'eyeL' else 1) * .0785 * 1.35
    sg = sum(np.sign(np.cross(np.r_[uv[fl[k][1]] - uv[fl[k][0]], 0], np.r_[uv[fl[k][2]] - uv[fl[k][0]], 0])[2]) for k in g)
    if sg < 0: uv[L_, 0] *= -1; mir.append(n)
    d = next((v for k, v in DENS.items() if n.startswith(k)), .6 if 'sole' in n else 1.0 if 'foot' in n else .8 if 'web' in n else 1.0)
    uv[L_] *= d * np.sqrt(sum(area3(F[k]) for k in g) / sum(area2(fl[k]) for k in g))
    st = np.array([area2(fl[k]) / area3(F[k]) for k in g if area3(F[k]) > 1e-9]) / d ** 2; print(f'{n:10s} stretch 5..95% {np.percentile(st, 5):.2f} {np.percentile(st, 95):.2f}')
print('mirrored', mir); uv *= .5
me.uv_layers[0].uv.foreach_set('vector', uv.astype(np.float32).ravel())
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.0035, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2)
print('uv range', uv.min(0), uv.max(0), 'used', round(sum(area2(l) for l in fl), 3), 'texels per metre at 2048', round(2048 * np.sqrt(sum(area2(l) for l in fl) / sum(area3(f) for f in F))))
seam = np.array([SEAM[frozenset((a, b))] for f in F for a, b in zip(f, f[1:] + f[:1])])
np.savez(f'{ROOT}/work/uv.npz', uv=uv, seam=seam); pickle.dump(ISL, open(f'{ROOT}/work/isl.pkl', 'wb'))
from PIL import Image, ImageDraw
im = Image.new('RGB', (1400, 1400), (30, 32, 34)); dr = ImageDraw.Draw(im); import zlib
for l, n in zip(fl, ISL):
    h = zlib.crc32(n.encode()); c = (90 + h % 150, 90 + (h >> 8) % 150, 90 + (h >> 16) % 150); dr.polygon([(float(x) * 1400, float(1 - y) * 1400) for x, y in uv[l]], fill=c, outline=(20, 20, 20))
im.save(f'{ROOT}/renders/uv.png')
