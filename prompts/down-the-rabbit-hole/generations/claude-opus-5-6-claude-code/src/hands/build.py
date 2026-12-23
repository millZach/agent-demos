"""Assemble assets/hands.blend: two hands, sleeves, one rig, the clips.   bl build.py [--clips a,b] [--out file]"""
import bpy, sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion as mo, mats
from mathutils import Matrix, Vector
W = '/root/work/alice/cache/hands/'; ROOT = '/root/work/alice/'
argv = sys.argv[sys.argv.index('--') + 1:]
opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
clips = opt('--clips'); clips = clips.split(',') if clips else list(mo.CLIPS)
outp = opt('--out', ROOT + 'assets/hands.blend'); t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
sc = bpy.context.scene; sc.render.fps = 60
a = np.load(W + 'low.npz'); H = mo.Hand(a)
col = bpy.data.collections.new('HND_alice'); sc.collection.children.link(col)
eye = bpy.data.objects.new('HND_eye', None); eye.empty_display_size = .03; col.objects.link(eye)

# the rest place of each hand: palms down in front of her
PL = {'R': np.array([[-1, 0, 0, -.16], [0, -1, 0, -.36], [0, 0, 1, -.10], [0, 0, 0, 1.]])}; MX = np.diag([-1., 1, 1, 1])


def place(side, v):
    p = v @ PL['R'][:3, :3].T + PL['R'][:3, 3]; return p if side == 'R' else p * [-1, 1, 1]


# ---- rig
arm = bpy.data.armatures.new('HND_rig'); rig = bpy.data.objects.new('HND_rig', arm); col.objects.link(rig); rig.parent = eye
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); REST = {}
for side in 'RL':
    for i, nm in enumerate(H.names):
        M = PL['R'] @ H.rest[i]
        if side == 'L': M = MX @ M @ MX
        b = arm.edit_bones.new(nm + '.' + side); ln = max(np.linalg.norm(H.T[i] - H.H[i]), .008)
        b.head = Vector(M[:3, 3]); b.tail = Vector(M[:3, 3] + M[:3, 1] * ln); b.align_roll(Vector(M[:3, 2])); REST[nm + '.' + side] = M
        if H.par[i] >= 0: b.parent = arm.edit_bones[H.names[H.par[i]] + '.' + side]
bpy.ops.object.mode_set(mode='OBJECT')
err = max(np.abs(np.array(arm.bones[k].matrix_local) - m).max() for k, m in REST.items()); print('rest frame error %.2e' % err)
arm.display_type = 'STICK'
for p in rig.pose.bones: p.rotation_mode = 'QUATERNION'


def attr(me, name, x):
    t = 'FLOAT_VECTOR' if x.ndim == 2 else 'FLOAT'; at = me.attributes.new(name, t, 'POINT'); at.data.foreach_set('vector' if x.ndim == 2 else 'value', x.astype(np.float32).ravel())


def mesh(name, v, faces, side):
    me = bpy.data.meshes.new(name); f = [list(q)[::-1] for q in faces] if side == 'L' else [list(q) for q in faces]
    me.from_pydata(place(side, v).tolist(), [], f); o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = eye
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return o


def bind(o, WT, side):
    for i, nm in enumerate(H.names):
        w = WT[:, i]; idx = np.where(w > .001)[0]
        if not len(idx): continue
        g = o.vertex_groups.new(name=nm + '.' + side); q = np.round(w[idx] * 4000).astype(int); od = np.argsort(q); q = q[od]; idx = idx[od]; cut = np.r_[0, np.flatnonzero(np.diff(q)) + 1, len(q)]
        for lo, hi in zip(cut[:-1], cut[1:]):
            if q[lo]: g.add(idx[lo:hi].tolist(), q[lo] / 4000, 'REPLACE')
    m = o.modifiers.new('HND_rig', 'ARMATURE'); m.object = rig; m.use_deform_preserve_volume = True


def sm_(x, a, b): return smst((x - a) / (b - a))


def smst(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ---- skin and nails, one mesh per hand
v = a['v'] * .001; WT = a['WTS'].astype(float); ns = len(v)
down = -(v @ H.ax); WL = np.zeros((ns, len(H.names))); WL[:, 3:] = WT[:, 2:]; k = smst((down - .075) / .04); WL[:, 2] = WT[:, 1] * (1 - k); WL[:, 1] = WT[:, 1] * k; WL /= WL.sum(1, keepdims=True)
V = [v]; Fc = a['f'].tolist(); Wt = [WL]; NT = [np.zeros(ns)]; NU = [np.zeros(ns)]; nf = []; off = ns
for d in mo.DIG:
    nv = a['nail_%s_v' % d] * .001; w = np.zeros((len(nv), len(H.names))); w[:, H.ch[d][-1]] = 1
    V.append(nv); Wt.append(w); NT.append(a['nail_%s_t' % d]); NU.append(a['nail_%s_u' % d]); nf += (a['nail_%s_f' % d] + off).tolist(); off += len(nv)
V = np.vstack(V); Wt = np.vstack(Wt); pad = lambda x: np.r_[x, np.zeros(len(V) - ns)]
np.savez(W + 'bind.npz', v=V, w=Wt, ns=ns)
nm_path = W + 'x'; import hashlib; tex = ROOT + 'tex/HND_skin/HND_height_%s.png' % hashlib.md5(a['uv'].tobytes()).hexdigest()[:8]; print('height map', tex, os.path.exists(tex))
MS, MN, MC = mats.skin(tex), mats.nail(), mats.cotton(); rs = np.random.default_rng(3)
OB = {}
for side in 'RL':
    o = mesh('HND_hand_' + side, V, Fc + nf, side); me = o.data; me.materials.append(MS); me.materials.append(MN)
    mi = np.zeros(len(me.polygons), np.int32); mi[len(Fc):] = 1; me.polygons.foreach_set('material_index', mi)
    uv = me.uv_layers.new(name='UVMap'); u = a['uv'].reshape(-1, 3, 2)
    if side == 'L': u = u[:, ::-1]
    full = np.zeros((len(me.loops), 2), np.float32); full[:len(Fc) * 3] = u.reshape(-1, 2); uv.data.foreach_set('uv', full.ravel())
    attr(me, 'rest', V * 1000 + (0 if side == 'R' else np.array([310., 40, 0])))
    for key in ('pink', 'palm', 'crease', 'knuckle', 'tip', 'fold', 'bed'): attr(me, key, pad(a[key]))
    attr(me, 'vein', pad(a['vein' if side == 'R' else 'veinL'])); mo_ = np.zeros(len(V)); mo_[ns:ns + len(a['nail_thumb_v'])] = 1; attr(me, 'moon', mo_); attr(me, 'nail_t', np.concatenate(NT)); attr(me, 'nail_u', np.concatenate(NU))
    gz = np.zeros(len(V)); ea = np.zeros(len(V))
    if False:                                                     # a healing graze beside the middle knuckle
        c = H.H[H.ch['ring'][1]] + np.array([-.004, .004, .009]); gz = np.exp(-(((V - c) / [.0050, .0030, .008]) ** 2).sum(1))
    for d, s in ((('index', .9), ('ring', .55), ('thumb', .7)) if side == 'R' else (('middle', .8), ('little', .5))):
        ea[H.ch[d][-1] == Wt.argmax(1)] = np.where(np.arange(len(V)) < ns, .22 * s * np.r_[a['fold'], np.zeros(len(V) - ns)], s)[H.ch[d][-1] == Wt.argmax(1)]
    attr(me, 'graze', gz); attr(me, 'earth', ea); bind(o, Wt, side); OB['hand_' + side] = o
    pb = rig.pose.bones['Hand.' + side]; pb['press'] = 0.                 # pads flatten on the jar: a shape key that follows this bone property
    g_ = np.load(W + 'grip.npz'); dv = np.zeros_like(V); dv[:ns] = g_['press' + side] if len(g_['press' + side]) == ns else 0
    o.shape_key_add(name='Basis'); sk = o.shape_key_add(name='press'); sk.data.foreach_set('co', place(side, V + dv).astype(np.float32).ravel()); dr = sk.driver_add('value').driver; dr.type = 'AVERAGE'
    va = dr.variables.new(); va.type = 'SINGLE_PROP'; va.targets[0].id = rig; va.targets[0].data_path = 'pose.bones["Hand.%s"]["press"]' % side

# ---- sleeves
import sleeve
for side in 'RL':
    sl = sleeve.make(H, side, W)
    o = mesh('HND_sleeve_' + side, sl['v'], sl['f'], side); me = o.data; me.materials.append(MC)
    uv = me.uv_layers.new(name='UVMap'); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); uv.data.foreach_set('uv', sl['uv'][li].astype(np.float32).ravel())
    attr(me, 'soil', sl['soil']); bind(o, sl['w'], side); OB['sleeve_' + side] = o
    if len(sl.get('keys', [])):
        o.shape_key_add(name='Basis')
        for i, dv in enumerate(sl['keys']):
            sk = o.shape_key_add(name='flutter_%d' % i); sk.slider_min = -3; sk.slider_max = 3; sk.data.foreach_set('co', place(side, sl['v'] + dv).astype(np.float32).ravel())
        ks = me.shape_keys; act = bpy.data.actions.new('HND_sleeve_flutter_' + side); act.use_fake_user = True; ks.animation_data_create().action = act
        amp = sl['amp']; N = 360
        for i in range(len(sl['keys'])):
            t = np.arange(0, N + 1, 3); y = amp[i] * mo.noise(t / 60, 400 + 7 * i + (side == 'L') * 90, N / 60, (.5, .9, 1.7, 2.9), (1, .7, .45, .2))
            ks.key_blocks[i + 1].driver_remove('value'); fc = act.fcurve_ensure_for_datablock(ks, 'key_blocks["flutter_%d"].value' % i)
            fc.keyframe_points.add(len(t)); fc.keyframe_points.foreach_set('co', np.column_stack([t + 1, y]).astype(np.float32).ravel()); fc.modifiers.new('CYCLES'); fc.update()

# ---- clips
jar = bpy.data.objects.new('HND_jar_target', None); jar.empty_display_type = 'ARROWS'; jar.empty_display_size = .04; col.objects.link(jar); jar.parent = eye; jar.rotation_mode = 'QUATERNION'
info = []


def q_of(B): return np.array(Matrix(B[:3, :3].tolist()).to_quaternion())


def write(act, idb, path, idx, t, y, group):
    fc = act.fcurve_ensure_for_datablock(idb, path, index=idx, group_name=group); fc.keyframe_points.add(len(t))
    fc.keyframe_points.foreach_set('co', np.column_stack([t, y]).astype(np.float32).ravel()); fc.keyframe_points.foreach_set('interpolation', np.ones(len(t), np.int32)); fc.update()


for name in clips:
    r = {**mo.CLIPS, **mo.TEST}[name](); tracks = r[:2]; act = bpy.data.actions.new('HND_' + name); act.use_fake_user = True; rig.animation_data_create().action = act
    for side, tr in zip('RL', tracks):
        n = len(tr); Q = np.zeros((n, len(H.names), 4)); Lc = np.zeros((n, 3)); D = np.diag([-1., 1, 1, 1])
        for i, p in enumerate(tr):
            M, B = H.pose(p)
            root = np.linalg.inv(PL['R'] @ H.rest[0]) @ M[0]; B[0] = root
            for j, b in enumerate(B): Q[i, j] = q_of(b)
            Lc[i] = root[:3, 3]
        if side == 'L': Q[:, :, 2:] *= -1; Lc[:, 0] *= -1
        for i in range(1, n): s = (Q[i] * Q[i - 1]).sum(1) < 0; Q[i][s] *= -1
        loop = name in ('rest', 'drift'); t = np.arange(1, n + 1 + loop)
        for j, nm in enumerate(H.names):
            for c in range(4): y = Q[:, j, c]; write(act, rig, 'pose.bones["%s.%s"].rotation_quaternion' % (nm, side), c, t, np.r_[y, y[:1]] if loop else y, nm + '.' + side)
        pv = np.array([p.get('press', 0.) for p in tr]); pv = np.r_[pv, pv[:1]] if loop else pv; write(act, rig, 'pose.bones["Hand.%s"]["press"]' % side, 0, t if np.ptp(pv) else t[:1], pv if np.ptp(pv) else pv[:1], 'Hand.' + side)
        for c in range(3): y = Lc[:, c]; write(act, rig, 'pose.bones["UpperArm.%s"].location' % side, c, t, np.r_[y, y[:1]] if loop else y, 'UpperArm.' + side)
    info.append(dict(name='HND_' + name, frames=[1, len(tracks[0])], loop=name in ('rest', 'drift')))
    if len(r) > 2 and r[2] is not None:
        ja = bpy.data.actions.new('HND_%s__jar' % name); ja.use_fake_user = True; jar.animation_data_create().action = ja; M = r[2]; q = np.array([q_of(m) for m in M]); t = np.arange(1, len(M) + 1)
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        for c in range(4): write(ja, jar, 'rotation_quaternion', c, t, q[:, c], 'jar')
        for c in range(3): write(ja, jar, 'location', c, t, np.array([m[c, 3] for m in M]), 'jar')
        info.append(dict(name=ja.name, on='HND_jar_target', frames=[1, len(M)], notes=r[3] if len(r) > 3 else {}))
    print('clip', name, '%.0f s' % (time.time() - t0))
for side in 'RL': OB['sleeve_' + side].hide_render = OB['sleeve_' + side].hide_viewport = True     # the real sleeves are SLV_*
rig.animation_data.action = bpy.data.actions['HND_rest' if 'rest' in clips else 'HND_' + clips[0]]
sc.frame_set(1); sc.frame_end = 420
tris = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in OB.items()}; print('tris', tris)
for im in bpy.data.images:                                      # packed: the on-demand texture cache reads outside pictures too coarsely under the skin
    if im.filepath and im.source == 'FILE' and not im.packed_file: im.pack(); print('packed', im.name, im.size[:], im.colorspace_settings.name, im.packed_file is not None)
os.makedirs(os.path.dirname(outp), exist_ok=True); tmp = outp + '.tmp.blend'; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True); os.replace(tmp, outp)
print('saved', outp, '%.1f MB  %.0f s' % (os.path.getsize(outp) / 1e6, time.time() - t0))
if outp.endswith('assets/hands.blend'):
    js = [dict(name='HND_alice', kind='character part', w=.6, d=.6, h=.6, tris=sum(tris.values()), tris_by_object={'HND_' + k: x for k, x in tris.items()},
               bones=[nm + '.' + sd for sd in 'RL' for nm in H.names], arm=dict(upper_arm_m=mo.LU, forearm_m=mo.LF, chain='UpperArm > Forearm_up (upper half, half the twist) > Forearm_lo (follows the wrist twist) > Hand', cuff_edge='at the wrist crease = head of Hand', wrist_mm=[41, 32], stand_in_sleeves_hidden=['HND_sleeve_R', 'HND_sleeve_L']),
               frame='eye at world origin, gaze along -Y, Z up, her right hand at -X; parent HND_eye to the camera (gaze -Y). 60 fps',
               objects=['HND_eye (parent empty)', 'HND_rig (one armature, both arms, bones .R/.L)', 'HND_hand_R', 'HND_hand_L', 'HND_sleeve_R', 'HND_sleeve_L', 'HND_jar_target (origin = jar bottom centre, label side = its -Y)'],
               actions=info + [dict(name='HND_sleeve_flutter_R / _L', on='shape keys of the sleeves', loop=True, frames=[1, 361])],
               moving=[dict(object='HND_rig', axis='-', note='assign one of the actions'), dict(object='HND_jar_target', axis='-', note='assign HND_take_jar__jar together with HND_take_jar')],
               note='every clip is written in gaze space: for reach_up tilt the camera and HND_eye up together')]
    json.dump(js, open(ROOT + 'assets/hands.json', 'w'), indent=1)
