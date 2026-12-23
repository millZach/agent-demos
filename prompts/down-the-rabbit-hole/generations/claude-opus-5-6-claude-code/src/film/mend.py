"""Corrections found while the finished frames were checked, for files that are already built. build.py makes the first three itself from now on.
blender -b -P src/film/mend.py -- <in.blend> <out.blend> [--fade]
  or, for the haze table: python mend.py -- <in_glow.npz> <out_glow.npz> [--woken: the slow wake is in it already] [--shift <file written by a run on the whole film with --shift>]
  the watch leaves the picture instead of vanishing in the air, the porcelain lamp stays in the leaves, burnt-out lamps far below grow small instead of vanishing
  --fade: her hands and her dress come and go while they are out of the picture, but their shadows are in it. here they grow transparent and solid over some frames, so no
          shadow jumps. only for the frames of FADE (the transparent shadows cost time), rendered from copies of the sections."""
import sys, os, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as tl
a = sys.argv[sys.argv.index('--') + 1:]; src, dst = a[:2]
if src.endswith('.npz'):      # rows 7 to 52 are the 46 lamps of the rain
    z = np.load(src); d = {k: z[k] for k in z.files}; E = d['E'].copy(); i_ = np.arange(tl.N + 1)
    for r in range(46):
        w = np.nonzero(E[7 + r])[0]; s0 = int(w[0]) - 1; x = np.clip((i_ - s0) / 12, 0, 1); old = x * x * (3 - 2 * x)
        if '--woken' not in a: E[7 + r] *= np.where(old > 0, tl.wake(f'R{r:02d}', s0) / np.maximum(old, 1e-9), 0.0); print(f'R{r:02d}', s0, end='; ')
    if '--shift' in a and 'inside' not in d:      # the same moves as the lamps themselves, written by the run on the whole film
        S = np.load(a[a.index('--shift') + 1]); Q = d['P'].copy()
        for r in range(46):
            if f'R{r:02d}' in S.files: q = S[f'R{r:02d}']; j = q[0].astype(int); Q[7 + r, j, 0] += q[1]; Q[7 + r, j, 1] += q[2]
        d['P'] = Q; d['inside'] = np.array(1)
    d['E'] = E.astype(np.float32); np.savez_compressed(dst, **d); print('SAVED', dst); sys.exit()
import bpy, kit
from mathutils import Quaternion, Vector
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; log = []
DRS = ('DRS_apron', 'DRS_bib', 'DRS_bodice', 'DRS_boot_L', 'DRS_boot_R', 'DRS_petti', 'DRS_skirt', 'DRS_stocking_shin_L', 'DRS_stocking_shin_R')
FADE = [(('HND_hand_L', 'HND_hand_R', 'SLV_take_jar_L', 'SLV_take_jar_R'), 378, 400, 'in'), (('HND_hand_L', 'SLV_take_jar_L'), 640, 668, 'out'), (('HND_hand_R', 'SLV_take_jar_R'), 712, 719, 'out'),
        (('HND_hand_L', 'HND_hand_R', 'SLV_rest_L', 'SLV_rest_R'), 720, 750, 'in'), (DRS, 714, 744, 'in'), (tuple(n + '_F' for n in DRS), 1710, 1746, 'in'), (tuple(n + '_F' for n in DRS), 1980, 2010, 'out'), (tuple(n + '_D' for n in DRS), 1980, 2010, 'in'), (('HND_hand_L', 'HND_hand_R', 'SLV_drift_L', 'SLV_drift_R'), 1734, 1770, 'in')]


def curve(idb, path, i=None): return next((f for f in kit.fcurves(idb) if f.data_path == path and (i is None or f.array_index == i)), None)
def read(fc): v = np.empty(2 * len(fc.keyframe_points), np.float32); fc.keyframe_points.foreach_get('co', v); return np.rint(v[0::2]).astype(int), v[1::2].astype(float)
def rewrite(idb, path, fr, val, i=None, interp=1):
    fc = curve(idb, path, i)
    if fc: kit.fcurves(idb).remove(fc)
    return kit.key(idb, path, fr, val, i, interp)


o = bpy.data.objects.get('CLK_pocketwatch_W_ROOT')
if o and 'mended' not in o:
    k, n, m = tl.WATCH_OUT; L = [read(curve(o, 'location', i)) for i in range(3)]; fr = L[0][0]; cam = sc.camera; up = np.zeros((len(fr), 3))
    for j, f in enumerate(fr):
        if f >= k: q = Quaternion([curve(cam, 'rotation_quaternion', i).evaluate(f) for i in range(4)]); up[j] = (q @ Vector((0, 1, 0)))[:]
    w = m * tl.ease((fr - k) / n)
    for i in range(3): rewrite(o, 'location', fr, L[i][1] + up[:, i] * w, i)
    o['mended'] = 1; log.append(('watch', len(fr), int(fr[0]), int(fr[-1])))
R = [o for o in sc.objects if re.match(r'LMP_\w+_R\d\d_ROOT$', o.name)]
for o in R:
    tag = o.name[-8:-5]; parts = [p for p in sc.objects if p.name.endswith('_' + tag)]
    if 'mended' in o or not parts: continue
    if tag == tl.REST['tag']:
        k, b = tl.REST['at'], tl.REST['until']; fr = np.arange(read(curve(o, 'location', 0))[0][0], b + 2); late = np.maximum(fr - k, 0); u = tl.settle(int(late.max()) + 1)[late]; pos = np.array([[curve(o, 'location', i).evaluate(min(f, k)) for i in range(3)] for f in fr]); pos[:, 2] -= .012 * u
        q = [Quaternion([curve(o, 'rotation_quaternion', i).evaluate(min(f, k)) for i in range(4)]) for f in fr]; q = [(Quaternion((0.4, -0.9, 0.0), 0.10 * v) @ x) if f >= k else x for f, v, x in zip(fr, u, q)]
        for i in range(3): kit.fcurves(o).remove(curve(o, 'location', i))
        for i in range(4): kit.fcurves(o).remove(curve(o, 'rotation_quaternion', i))
        kit.key_pose(o, fr, pos, np.array([x[:] for x in q])); o['mended'] = 1
        for p in parts:
            for path in ('hide_render',):
                f_, v = read(curve(p, path)); s = int(f_[np.nonzero(v < .5)[0][0]]); rewrite(p, path, [0, s, b], [1, 0, 1], interp=0)
        log.append(('rest', tag, k, b, [round(x, 3) for x in pos[-1]]))
    elif int(tag[1:]) % 2:
        f_, v = read(curve(parts[0], 'hide_render')); off = [int(x) for x, y, z in zip(f_[1:], v[1:], v[:-1]) if y > .5 and z < .5]
        if off: fr = np.arange(tl.N + 1); [rewrite(o, 'scale', fr, tl.shrink(off[-1]), i) for i in range(3)]; o['mended'] = 1; log.append((tag, off[-1]))
for li in [o for o in sc.objects if o.type == 'LIGHT' and re.match(r'LMP_\w+__light_R\d\d$', o.name)]:      # the lamps of the rain wake over a second instead of a fifth
    tag = li.name[-3:]; f_, v = read(curve(li, 'hide_render')); on = np.nonzero(v < .5)[0]
    if 'woken' in li or not len(on): continue
    s0 = int(f_[on[0]]); i_ = np.arange(tl.N + 1); x = np.clip((i_ - s0) / 12, 0, 1); old = x * x * (3 - 2 * x); new = tl.wake(tag, s0); fac = np.where(old > 0, new / np.maximum(old, 1e-9), 0.0); li['woken'] = 1
    fr, e = read(curve(li.data, 'energy')); rewrite(li.data, 'energy', fr, e * fac[np.clip(fr, 0, tl.N)]); fl = next((p for p in sc.objects if p.name.endswith('__flame_' + tag)), None)
    if fl:
        if curve(fl, '["power"]'): fr, e = read(curve(fl, '["power"]')); rewrite(fl, '["power"]', fr, e * fac[np.clip(fr, 0, tl.N)])
        sk = fl.data.shape_keys; c_ = curve(sk, 'key_blocks["low"].value') if sk else None
        if c_: fr, e = read(c_); rewrite(sk, 'key_blocks["low"].value', fr, np.clip(1 - (1 - e) * fac[np.clip(fr, 0, tl.N)], 0, 1))
    log.append(('wake', tag, s0))
shift = {}
for o in [o for o in sc.objects if re.match(r'LMP_\w+_R\d\d_ROOT$', o.name)]:      # lamps of the rain fall through the openings of the library floors, not through their edges
    if 'inside' in o: continue
    L = [read(curve(o, 'location', i)) for i in range(3)]; fr = L[0][0]; x, y, z = (l[1] for l in L); tag = o.name[-8:-5]
    k = tl.inside(np.hypot(x, y), z); shift[tag] = (fr, x * (k - 1), y * (k - 1)); o['inside'] = 1
    for i, v in ((0, x * k), (1, y * k)): rewrite(o, 'location', fr, v, i)
    m = np.hypot(shift[tag][1], shift[tag][2]); m = np.where(z > -40.5, m, 0)
    if m.max() > .02: log.append(('inside', tag, round(float(m.max()), 2), int(fr[m.argmax()])))
if '--shift' in a: np.savez(a[a.index('--shift') + 1], **{t_: np.stack(v) for t_, v in shift.items()})
if '--fade' in a:
    A, B = sc.frame_start, sc.frame_end; G = {}
    for names, f0, f1, way in FADE:
        if f1 < A or f0 > B: continue
        for nm in names:
            for o in [x for x in sc.objects if x.name == nm or x.name.startswith(nm + '.')]: G.setdefault(o.name, []).append((f0, f1, way))
    done = set()
    for nm, W in G.items():
        o = bpy.data.objects[nm]; fr = np.arange(A - 1, B + 2); g = np.zeros(len(fr))
        for f0, f1, way in W: u = tl.ease((fr - f0) / (f1 - f0)); g = np.where((fr >= f0) & (fr <= f1), 1 - u if way == 'in' else u, g)
        o['gone'] = 0.0; kit.key(o, '["gone"]', fr, g)
        for sl in o.material_slots:
            m = sl.material
            if not m or m.name in done: continue
            nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); s = out.inputs['Surface'].links[0].from_socket; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'gone'
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(at.outputs['Fac'], mx.inputs[0]); nt.links.new(s, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); m.use_transparent_shadow = True; done.add(m.name)
        log.append(('fade', nm, W))
    print('FADES in', len(done), 'materials', sorted(done))
print('MENDED', log); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst) + '.tmp.blend', compress='--compress' in a); os.replace(os.path.abspath(dst) + '.tmp.blend', dst); print('SAVED', dst); sys.stdout.flush(); os._exit(0)
