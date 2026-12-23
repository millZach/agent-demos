"""no card needed: are balls and keyed parts exactly where the data says at shutter open / middle / close? blender -b --factory-startup -t 2 -P check_balls.py"""
import bpy, sys, math, time, numpy as np
sys.path[:0] = ['/root/work/ball', __import__('os').path.dirname(__import__('os').path.abspath(__file__))]; import geo, machine, balls
from mathutils import Quaternion, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; O = machine.build(); B = balls.make_balls(8193); FK = '/root/work/ball/machine/fake/'; machine.key_film(O, FK + 'rigid.npz'); Z = np.load(FK + 'rigid.npz')
def snap(f, s):
    sc.frame_set(f, subframe=s) if s >= 0 else sc.frame_set(f - 1, subframe=1 + s); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for i in dg.object_instances:
        if i.is_instance and i.parent and i.parent.original == B: out[i.persistent_id[1]] = (np.array(i.matrix_world), i.object.data.name)
    return out
bad = 0
for f in (10, 45, 46, 50, 58, 70, 89):
    d = np.load(FK + f'balls/{f:05d}.npy'); balls.load_frame(B, FK + f'balls/{f:05d}.npy'); S = [snap(f, s) for s in (-.25, 0, .25)]; al = d[:, 29] > .5; whole = (d[:, [7, 15, 23]] >= .9999).all(1); want = {}
    for i in np.where(al)[0]: want.update({3 * i: 0} if whole[i] else {3 * i + 1: 1, 3 * i + 2: 2})
    same = set(S[0]) == set(S[1]) == set(S[2]) == set(want) and all(S[0][k][1] == S[2][k][1] == 'B_' + ('full', 'outer', 'inner')[want[k]] for k in want if k in S[0]); eM = 0.
    for k in range(3):
        for key, part in want.items():
            if key not in S[k]: continue
            r = d[key // 3, k * 8:k * 8 + 8]; M = np.array(Matrix.Translation(r[:3].tolist()) @ Quaternion(r[3:7].tolist()).to_matrix().to_4x4()); 
            if part == 2: M = M @ np.diag([1, 1, max(r[7], balls.H_MIN), 1])
            eM = max(eM, np.abs(S[k][key][0] - M).max())
    e = 0.
    for k, s in enumerate((-.25, 0, .25)):
        sc.frame_set(f, subframe=s) if s >= 0 else sc.frame_set(f - 1, subframe=1 + s); a = {(n, p, i): v for n, p, i, v in machine._channels(*(Z[q][f, k] for q in ('arm', 'gate', 'slats', 'wheels', 'bow', 'cover')))}
        for (n, p, i), v in a.items(): e = max(e, abs((O[n].data.shape_keys.key_blocks['bow'].value if p == 'value' else getattr(O[n], p)[i]) - v))
    print(f'frame {f}: {int(al.sum())} balls, {len(S[1])} copies, copies the same in the whole shutter: {same}, largest ball matrix error {eM:.1e}, largest part error {e:.1e}'); bad += (not same) or eM > 2e-3 or e > 1e-4
o, i, u = (bpy.data.meshes['B_' + n] for n in ('outer', 'inner', 'full'))
def rim(me): return max(np.abs(np.array(c.vector) - np.array(me.vertices[l.vertex_index].co) / geo.BALL_R).max() for l, c in zip(me.loops, me.corner_normals))
print('largest difference between a normal and the true sphere normal:', ['%.1e' % rim(m) for m in (o, i, u)])
d = np.zeros((8193, 30), np.float32); rng = np.random.default_rng(0); p = rng.uniform(-.15, .15, (8193, 3)) + (0, 0, 1)
for k in range(3): d[:, k * 8:k * 8 + 3] = p; d[:, k * 8 + 3] = 1; d[:, k * 8 + 7] = .5
d[:, 24] = 1; d[:, 25] = 1; d[:, 29] = 1; t = time.time(); balls.load_frame(B, d); t1 = time.time(); n = len(snap(300, 0)); print(f'8193 split balls: load {t1 - t:.2f} s, evaluate {time.time() - t1:.2f} s, {n} copies')
import resource; print('memory %.2f GB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)); print('RESULT', 'BAD' if bad else 'ok')
